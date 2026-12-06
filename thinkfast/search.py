import time
from collections.abc import Awaitable, Callable
from pathlib import Path

import numpy as np

from thinkfast import engine, index, shell

MAX_STEPS = 250
MAX_CONTEXT_TOKENS = 220_000
SHOWN = 20
INDEXES = {
    "bm25": "BM25 keyword ranking",
    "vector": "ranking by embedding similarity",
}
TOOLS = f"""The current directory holds one text file per article, named <id>.txt, with the title on the first line. The files are read-only.
You have a shell with the standard Unix tools, ripgrep (rg) and Python. You may write files in the directory $WORK. There is no internet access.
Reply with one JSON object and nothing else:
{{"action": "bash", "command": "<shell command>"}} runs the command and shows you its output. Long output is cut, and a command is stopped after {shell.SECONDS} seconds.
{{"action": "match", "ids": ["<id>"]}} records articles that match the query. Only recorded articles count as found. Matches recorded before the search ends are kept."""
SEARCH = f"""{{{{"action": "search", "index": "<index>", "query": "<text>", "k": <number>}}}} ranks every article against the query and returns the k best. Articles ranked below k are not returned. The result is saved in $WORK, best first, one line per article: score, file, title. The first {SHOWN} lines are shown. Indexes: {{indexes}}."""
RERANK = """With the vector index, a decision model then judges each of the k articles against the query you were given, and each line gives the probability that the article matches in place of the score, most probable first."""
AGENT = """{"action": "agent", "task": "<instructions>"} starts a sub-agent with the same tools and a fresh conversation. It knows only what you write in the task, can record matches, and sends you a report when it is done.
{"action": "finish"} ends the search once you have recorded every match.
Search however you think best.
Missing a match is worse than running one more command."""
SUB_AGENT = """{"action": "finish", "report": "<what you found>"} ends your task and sends the report to the agent that gave it to you."""
CUT = "[your reply was cut off at the length limit and was not carried out; send a shorter one]"
TEXT = {"type": "string"}

Ask = Callable[[list[dict], dict], Awaitable[dict]]
Scores = Callable[[str], Awaitable[np.ndarray]]
Judge = Callable[[list[str]], Awaitable[dict[str, dict]]]


def form(action: str, **fields: dict) -> dict:
    return {
        "type": "object",
        "properties": {"action": {"enum": [action]}, **fields},
        "required": ["action", *fields],
        "additionalProperties": False,
    }


def setup(indexes: list[str], rerank: bool = False) -> dict:
    """The prompts and reply forms of an agent and its sub-agents, given its search indexes
    and whether a decision model reranks the vector index's results."""
    tools, shared = (
        [TOOLS],
        [
            form("bash", command=TEXT),
            form("match", ids={"type": "array", "items": TEXT, "minItems": 1}),
        ],
    )
    if indexes:
        names = ", ".join(f"{name} ({INDEXES[name]})" for name in indexes)
        tools.append(SEARCH.format(indexes=names))
        if rerank and "vector" in indexes:
            tools.append(RERANK)
        search = form(
            "search", index={"enum": indexes}, query=TEXT, k={"type": "integer"}
        )
        shared.append(search)
    tools = "\n".join(tools)
    return {
        "system": "You find every article in a collection that matches a query.\n"
        f"{tools}\n{AGENT}",
        "sub_system": "You are a sub-agent helping to find every article in a collection "
        f"that matches a query. Carry out the task you are given.\n{tools}\n{SUB_AGENT}",
        "action": {"anyOf": [*shared, form("agent", task=TEXT), form("finish")]},
        "sub_action": {"anyOf": [*shared, form("finish", report=TEXT)]},
    }


async def run(
    ask: Ask,
    query: str,
    articles: Path,
    work: Path,
    entries: list[index.Article],
    rankers: dict[str, Scores],
    judge: Judge | None = None,
) -> tuple[dict, list]:
    """One search. Ends at finish, the step limit or a full context.

    Sub-agents share the matches and the step limit; each has its own conversation.
    With a judge, the vector index's results are reranked by it, each article judged once
    per search.
    """
    agent_setup = setup(list(rankers), judge is not None)
    doc_ids = {entry.doc_id for entry in entries}
    judged: dict[str, dict] = {}
    matches: list[str] = []
    steps: list[dict] = []
    sub_agents = searches = 0

    async def converse(
        system: str, schema: dict, task: str, agent: int
    ) -> tuple[str, str]:
        nonlocal sub_agents, searches
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": task},
        ]
        while len(steps) < MAX_STEPS:
            reply = await ask(messages, schema)
            action = engine.parse_action(reply["content"])
            step = {"agent": agent, **action, **reply}
            steps.append(step)
            kind = action.get("action")
            started = time.perf_counter()
            if kind == "bash":
                output = await shell.run(action["command"], articles, work)
                feedback = output or "[no output]"
                step["command_s"] = time.perf_counter() - started
            elif kind == "search":
                scores = await rankers[action["index"]](action["query"])
                order = index.best(scores, action["k"])
                if judge and action["index"] == "vector":
                    found = [entries[i].doc_id for i in order]
                    new = [doc for doc in found if doc not in judged]
                    judging = time.perf_counter()
                    judged.update(await judge(new))
                    step["judge_s"] = time.perf_counter() - judging
                    step["judged"] = {doc: judged[doc] for doc in new}
                    chances = {doc: judged[doc]["p_yes"] for doc in found}
                    lines = index.judged_listing(entries, order, chances)
                else:
                    lines = index.listing(entries, scores, order)
                searches += 1
                saved = work / f"search_{searches}.tsv"
                saved.write_text("\n".join(lines) + "\n")
                step["command_s"] = (
                    time.perf_counter() - started - step.get("judge_s", 0.0)
                )
                step["hits"] = [entries[i].doc_id for i in order]
                feedback = "\n".join(
                    [
                        f"{len(lines)} articles saved to $WORK/{saved.name}",
                        *lines[:SHOWN],
                    ]
                )
            elif kind == "match":
                ids = [i.removesuffix(".txt") for i in action["ids"]]
                step["matched"] = [
                    i for i in dict.fromkeys(ids) if i in doc_ids and i not in matches
                ]
                step["unknown"] = sum(i not in doc_ids for i in ids)
                matches.extend(step["matched"])
                feedback = (
                    f"Recorded {len(step['matched'])}. {len(matches)} matches so far."
                )
                if step["unknown"]:
                    feedback += f" {step['unknown']} ids are not in the collection."
            elif kind == "agent":
                sub_agents += 1
                end, report = await converse(
                    agent_setup["sub_system"],
                    agent_setup["sub_action"],
                    action["task"],
                    sub_agents,
                )
                step["sub_agent_end"] = end
                report = report or f"[the sub-agent ended without a report: {end}]"
                feedback = f"{report}\n[{len(matches)} matches recorded so far]"
            elif kind == "finish":
                return "finish", action.get("report", "")
            else:
                feedback = CUT
            step["shown"] = feedback
            if reply["prompt_tokens"] + reply["completion_tokens"] > MAX_CONTEXT_TOKENS:
                return "context", ""
            messages += [
                {"role": "assistant", "content": reply["content"]},
                {"role": "user", "content": feedback},
            ]
        return "steps", ""

    end, _ = await converse(
        agent_setup["system"], agent_setup["action"], f"Query: {query}", 0
    )
    result = {
        "matches": matches,
        "end": end,
        "steps": len(steps),
        "sub_agents": sub_agents,
        "searches": searches,
    }
    return result, steps
