import asyncio
import json
import time
from collections import deque
from dataclasses import dataclass, field
from itertools import count

import numpy as np

from findall import data, retrieval, rows
from findall.config import Agent, Rank
from findall.data import Corpus, Query
from findall.engine import Reply, ToolCall
from findall.judge import DecisionCache, judge_pairs

NUDGE = "Budget remains. Search differently for matches you may have missed."
FINISH_NOT_ALONE = "finish must be the only call in its step; it was ignored."
# The chat template renders this user turn as a tool response, which keeps earlier reasoning.
NO_TOOL_CALL = "<tool_response>\nReply with a tool call.\n</tool_response>"
MAX_CONSECUTIVE_MALFORMED = 3
FILLER_SEED_OFFSET = 1_000_000


def _tool(name: str, description: str, properties: dict) -> dict:
    parameters = {"type": "object", "properties": properties, "required": list(properties)}
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": parameters},
    }


SEARCH = _tool(
    "search",
    "Search the collection. Returns documents not shown to you before.",
    {"query": {"type": "string"}},
)
MARK = _tool(
    "mark_relevant",
    "Record documents that satisfy the request. Marks are final.",
    {"ids": {"type": "array", "items": {"type": "string"}}},
)
READ = _tool("read", "Return the full text of a document.", {"id": {"type": "string"}})
FINISH = _tool("finish", "Call alone when every matching document has been found.", {})


def tools_for(config: Agent) -> list[dict]:
    tools = [SEARCH]
    if config.answer == "marks":
        tools.append(MARK)
    if config.read_tool:
        tools.append(READ)
    if config.answer != "final_message":
        tools.append(FINISH)
    return tools


@dataclass(frozen=True)
class World:
    corpus: Corpus
    position: dict[str, int]
    index: retrieval.Index
    rank: Rank
    query_instruction: str
    judge_cache: DecisionCache | None


@dataclass
class RunState:
    members: np.ndarray
    messages: list[dict]
    shown: set[int] = field(default_factory=set)
    searches: list[str] = field(default_factory=list)
    answer: list[str] = field(default_factory=list)
    step_budget: int = 0
    self_stop_step: int | None = None
    steps_without_find: int = 0
    consecutive_malformed: int = 0
    last_step_start: int = 2


def _arguments(call: ToolCall, required: dict[str, type]) -> dict | None:
    try:
        arguments = json.loads(call.arguments)
    except json.JSONDecodeError:
        return None
    if not isinstance(arguments, dict):
        return None
    if any(not isinstance(arguments.get(key), kind) for key, kind in required.items()):
        return None
    return arguments


def _assistant_message(reply: Reply) -> dict:
    return {
        "role": "assistant",
        "content": reply.content,
        "reasoning": reply.reasoning,
        "tool_calls": [
            {
                "id": call.call_id,
                "type": "function",
                "function": {"name": call.name, "arguments": call.arguments},
            }
            for call in reply.tool_calls
        ],
    }


def memory_block(world: World, state: RunState, config: Agent) -> str:
    searches = "; ".join(json.dumps(text) for text in state.searches)
    not_kept = len(state.shown) - len(state.answer)
    for with_titles in (True, False):
        kept = "\n".join(
            f"[{doc_id}] {data.title(world.corpus, world.position[doc_id])}"
            if with_titles
            else doc_id
            for doc_id in state.answer
        )
        block = (
            "Earlier results were cleared to save space.\n"
            f"Documents kept so far ({len(state.answer)}):\n{kept}\n"
            f"Documents seen and not kept: {not_kept}\n"
            f"Searches so far: {searches}"
        )
        if data.count_tokens(world.corpus, block) <= config.step_result_tokens:
            break
    return block


def compact(world: World, state: RunState, config: Agent) -> None:
    latest_step = state.messages[state.last_step_start :]
    memory = {"role": "user", "content": memory_block(world, state, config)}
    state.messages = state.messages[:2] + [memory] + latest_step
    state.last_step_start = 3


async def _verdicts(
    engine, world: World, query: Query, doc_indices: list[int], config: Agent
) -> list[bool]:
    pairs = {(query.query_id, i) for i in doc_indices}
    await judge_pairs(
        engine,
        world.judge_cache,
        [query],
        world.corpus,
        pairs,
        config.judge_instruction,
        concurrency=max(len(pairs), 1),
    )
    return [
        world.judge_cache.get(query.query_id, world.corpus.doc_ids[i]) >= config.judge_threshold
        for i in doc_indices
    ]


async def _search(
    engine, world: World, state: RunState, config: Agent, query: Query, text: str, step: dict
) -> str:
    embedding = await engine.embed([world.query_instruction.format(query=text)])
    mask = np.zeros(len(world.corpus.doc_ids), dtype=bool)
    mask[state.members] = True
    ranked = retrieval.ranking(world.index, text, embedding[0], mask, world.rank)
    returned: list[int] = []
    for doc_index in ranked:
        if len(returned) == config.results_per_search:
            break
        if config.unseen_only and doc_index in state.shown:
            continue
        cost = min(int(world.corpus.n_tokens[doc_index]), config.result_tokens)
        if cost > state.step_budget:
            break
        state.step_budget -= cost
        returned.append(int(doc_index))
    state.searches.append(text)
    state.shown.update(returned)
    step["searches"].append(text)
    step["returned"] += [world.corpus.doc_ids[i] for i in returned]

    lines = [f"Returned {len(returned)} documents."]
    if config.answer == "verdicts":
        matches = await _verdicts(engine, world, query, returned, config)
        for doc_index, is_match in zip(returned, matches, strict=True):
            doc_id = world.corpus.doc_ids[doc_index]
            verdict = "match" if is_match else "no match"
            lines.append(f"[{doc_id}] {data.title(world.corpus, doc_index)} | {verdict}")
            if is_match and doc_id not in state.answer:
                state.answer.append(doc_id)
                step["found"].append(doc_id)
    else:
        for doc_index in returned:
            if config.result_tokens >= world.corpus.n_tokens[doc_index]:
                step["read"].append(world.corpus.doc_ids[doc_index])
            excerpt = data.head(world.corpus, doc_index, config.result_tokens)
            lines.append(f"[{world.corpus.doc_ids[doc_index]}]\n{excerpt}")
    return "\n\n".join(lines)


def _mark(world: World, state: RunState, ids: list, step: dict) -> str:
    shown_ids = {world.corpus.doc_ids[i] for i in state.shown}
    known = [doc_id for doc_id in ids if doc_id in shown_ids]
    for doc_id in known:
        if doc_id not in state.answer:
            state.answer.append(doc_id)
            step["found"].append(doc_id)
    return f"Marked {len(known)} of {len(ids)}; the rest were not shown to you."


def _read(world: World, state: RunState, doc_id: str, step: dict) -> str:
    doc_index = world.position.get(doc_id)
    if doc_index is None or doc_index not in state.shown:
        return "That document was not shown to you."
    cost = int(world.corpus.n_tokens[doc_index])
    if cost > state.step_budget:
        return "No room left in this step; read it in the next one."
    state.step_budget -= cost
    step["read"].append(doc_id)
    return world.corpus.texts[doc_index]


async def _handle(
    engine,
    world: World,
    state: RunState,
    config: Agent,
    query: Query,
    call: ToolCall,
    alone: bool,
    step: dict,
) -> str | None:
    """The tool response, or None when the call is malformed."""
    offered = {tool["function"]["name"] for tool in tools_for(config)}
    if call.name not in offered:
        return None
    if call.name == "search":
        arguments = _arguments(call, {"query": str})
        if arguments is None:
            return None
        return await _search(engine, world, state, config, query, arguments["query"], step)
    if call.name == "mark_relevant":
        arguments = _arguments(call, {"ids": list})
        return None if arguments is None else _mark(world, state, arguments["ids"], step)
    if call.name == "read":
        arguments = _arguments(call, {"id": str})
        return None if arguments is None else _read(world, state, arguments["id"], step)
    if not alone:
        return FINISH_NOT_ALONE
    step["finish"] = True
    return NUDGE if config.nudge else "Finished."


def _stop_reason(state: RunState, config: Agent, step: dict) -> str | None:
    if state.consecutive_malformed == MAX_CONSECUTIVE_MALFORMED:
        return "malformed"
    if step["finish"] and not config.nudge:
        return "finish"
    if state.self_stop_step is None:
        return None
    if state.steps_without_find >= config.stall_steps:
        return "stall"
    if len(state.shown) == len(state.members):
        return "exhausted"
    return None


async def run_agent(
    engine, world: World, config: Agent, query: Query, seed: int, filler: bool, steps: rows.Writer
) -> dict:
    members = np.flatnonzero(data.corpus_mask(world.corpus, query, config.corpus_size))
    state = RunState(
        members=members,
        messages=[
            {"role": "system", "content": config.system_prompt},
            {"role": "user", "content": query.text},
        ],
    )
    run_key = f"{query.query_id}:{seed}:{time.time_ns()}"
    tools = tools_for(config)
    stop_reason = "step_cap"
    prompt_tokens = 0
    step_rows: list[dict] = []

    for step_number in range(config.step_cap):
        compacted = False
        if prompt_tokens > config.prompt_token_limit:
            if not config.compact:
                stop_reason = "context_limit"
                break
            compact(world, state, config)
            compacted = True
        started = time.time()
        reply = await engine.chat(state.messages, tools, config, seed)
        replied = time.time()
        step = {
            "run_key": run_key,
            "query_id": query.query_id,
            "seed": seed,
            "filler": filler,
            "step": step_number,
            "t_start": started,
            "prompt_tokens": reply.prompt_tokens,
            "cached_tokens": reply.cached_tokens,
            "completion_tokens": reply.completion_tokens,
            "cut": reply.cut,
            "compacted": compacted,
            "malformed": False,
            "finish": False,
            "searches": [],
            "returned": [],
            "read": [],
            "found": [],
        }
        state.last_step_start = len(state.messages)
        state.messages.append(_assistant_message(reply))
        state.step_budget = config.step_result_tokens

        if not reply.tool_calls and config.answer == "final_message":
            shown_ids = [world.corpus.doc_ids[i] for i in sorted(state.shown)]
            step["found"] = [doc_id for doc_id in shown_ids if doc_id in reply.content]
            state.answer = step["found"]
            stop_reason = "final_message"
        elif not reply.tool_calls:
            step["malformed"] = True
            state.messages.append({"role": "user", "content": NO_TOOL_CALL})
        result_tokens = 0
        for call in reply.tool_calls:
            alone = len(reply.tool_calls) == 1
            response = await _handle(engine, world, state, config, query, call, alone, step)
            if response is None:
                step["malformed"] = True
                response = f"Malformed call to {call.name}; check the arguments."
            result_tokens += data.count_tokens(world.corpus, response)
            state.messages.append(
                {"role": "tool", "tool_call_id": call.call_id, "content": response}
            )

        step["t_end"] = time.time()
        step["tool_s"] = step["t_end"] - replied
        steps.write(step)
        step_rows.append(step)
        prompt_tokens = reply.prompt_tokens + reply.completion_tokens + result_tokens

        state.consecutive_malformed = state.consecutive_malformed + 1 if step["malformed"] else 0
        state.steps_without_find = 0 if step["found"] else state.steps_without_find + 1
        if step["finish"] and state.self_stop_step is None:
            state.self_stop_step = step_number
            state.steps_without_find = 0
        if stop_reason == "final_message":
            break
        reason = _stop_reason(state, config, step)
        if reason is not None:
            stop_reason = reason
            break

    return summarize(step_rows, query, config, stop_reason, state, run_key)


def summarize(
    steps: list[dict], query: Query, config: Agent, stop_reason: str, state: RunState, run_key: str
) -> dict:
    found_steps = [step["step"] for step in steps if step["found"]]
    returned = {doc_id for step in steps for doc_id in step["returned"]}
    true_positives = sum(doc_id in query.gold for doc_id in state.answer)
    precision = true_positives / len(state.answer) if state.answer else 0.0
    recall = true_positives / len(query.gold)
    return {
        "run_key": run_key,
        "arm": config.arm,
        "corpus_size": config.corpus_size,
        "query_id": query.query_id,
        "seed": steps[0]["seed"],
        "thinking": config.thinking,
        "slots": config.slots,
        "n_gold": len(query.gold),
        "n_predicted": len(state.answer),
        "tp": true_positives,
        "recall": recall,
        "precision": precision,
        "f1": 2 * true_positives / (len(state.answer) + len(query.gold)),
        "predicted": state.answer,
        "n_gold_seen": sum(doc_id in returned for doc_id in query.gold),
        "stop_reason": stop_reason,
        "called_finish": state.self_stop_step is not None,
        "self_stop_step": len(steps) - 1 if state.self_stop_step is None else state.self_stop_step,
        "last_find_step": max(found_steps, default=0),
        "n_steps": len(steps),
        "max_steps": config.step_cap,
        "n_llm_calls": len(steps),
        "n_parse_failures": sum(step["malformed"] for step in steps),
        "n_cut_replies": sum(step["cut"] for step in steps),
        "n_compactions": sum(step["compacted"] for step in steps),
        "wall_s": steps[-1]["t_end"] - steps[0]["t_start"],
    }


def select_queries(queries: list[Query], limit: int) -> list[Query]:
    if not limit:
        return queries
    return [query for query in queries if query.half in ("A", "")][:limit]


async def run_workload(
    engine,
    world: World,
    config: Agent,
    queries: list[Query],
    done: set[tuple[str, int]],
    identity: dict,
    summaries: rows.Writer,
    steps: rows.Writer,
) -> None:
    """Closed loop of config.slots runs, padded with filler runs so it stays full."""
    registered = deque(
        (query, seed)
        for seed in config.seeds
        for query in queries
        if (query.query_id, seed) not in done
    )
    if not registered:
        return
    fillers = (
        (query, seed + FILLER_SEED_OFFSET * lap)
        for lap in count(1)
        for seed in config.seeds
        for query in queries
    )
    remaining = len(registered)
    finished = asyncio.Event()
    pad = config.slots > 1

    async def worker() -> None:
        nonlocal remaining
        while registered or (pad and not finished.is_set()):
            is_filler = not registered
            query, seed = next(fillers) if is_filler else registered.popleft()
            summary = await run_agent(engine, world, config, query, seed, is_filler, steps)
            if is_filler:
                continue
            summaries.write({**identity, **summary})
            remaining -= 1
            if remaining == 0:
                finished.set()

    workers = [asyncio.create_task(worker()) for _ in range(config.slots)]
    waiter = asyncio.create_task(finished.wait())
    await asyncio.wait([waiter, *workers], return_when=asyncio.FIRST_EXCEPTION)
    for task in workers:
        if task.done() and task.exception() is not None:
            raise task.exception()
        task.cancel()
    await asyncio.gather(*workers, return_exceptions=True)
