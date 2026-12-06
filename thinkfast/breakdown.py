"""Where a search agent's GPU time and elapsed time go, by what the agent is doing.

python -m thinkfast.breakdown --agents rec_r1 rec_r2 rec_r3 --scans rec_jev rec_qwen \
    --classify rec --cutoff-from practice2 \
    --levels match_c1_jev match_c12_jev match_c1:search_bm25 match_c32:search_bm25

Every forward pass comes from the engine's own records (thinkfast/passes.py), joined to
the agent's steps by request id. A pass's GPU time is split among the requests in it:
each takes an equal share of what a pass costs whatever is in it, a request writing a
token adds its own cost, and the requests reading input share the rest by their tokens.

The fixed time makes a token's cost depend on how many requests share its pass, and a
run ends with few searches left. "At full load" re-rates the fixed share to the sharing
the run had while as many searches were live as it runs at once.
"""

import argparse
import gzip
import json
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

import numpy as np

from thinkfast import data, roofline, score
from thinkfast.run import CRUMB, RESULTS

SETUPS = {
    "search": "Shell",
    "search_bm25": "BM25",
    "search_vector": "Vector",
    "search_both": "Both",
}
THINKING = ("off", "on")
YES = 0.5
STRETCHES = ("between", "prepare", "forward", "wait", "logits", "mask", "sample")
LOOP = ("schedule", "launch", "mask", "sample", "update")
READS = ("instructions", "earlier conversation", "own last reply", "tool output")
WRITES = ("reasoning", "action", "discarded reply", "after the last token")
ACTIVITIES = (*READS, *WRITES)
REASONING, ACTION, DISCARDED, AFTER = range(len(READS), len(ACTIVITIES))
ELAPSED = (
    *("tools", "server, before the first pass", "reading its input"),
    *ACTIVITIES[REASONING:AFTER],
    *("held up by others' reading", "rest"),
)
ACTIONS = ("bash", "search", "match", "agent", "finish", "answer", None)
EVERYONE, WRITERS, READERS = (True, True), (True, False), (False, True)
# vLLM replays a recorded CUDA graph only for a pass of up to 512 tokens
# (CompilationConfig.max_cudagraph_capture_size).
SIZES = (1, 257, 513, 1025, 2049, 4097, 8193)


def load(path: Path) -> tuple[dict, dict, dict[int, str]]:
    """The pass records as arrays: per pass, and per request in a pass (row)."""
    passes, rows, names = [], [], {}
    with gzip.open(path, "rt") as lines:
        for i, line in enumerate(lines):
            record = json.loads(line)
            assert record["pass"] == i, f"{path} holds more than one server's passes"
            names.update((int(n), name) for n, name in record["new"].items())
            gpu = [record["gpu"].get(stretch, 0.0) for stretch in STRETCHES]
            loop = [record["cpu"].get(part, 0.0) for part in LOOP]
            passes.append([record["time"], record["done"], *gpu, *loop])
            rows += [(i, *row[:4], row[4] is False) for row in record["requests"]]
    passes, rows = np.array(passes), np.array(rows, dtype=np.int64).reshape(-1, 6)
    fields = ("of_pass", "number", "tokens", "start", "written", "free")
    gpu, loop = np.split(passes[:, 2:], [len(STRETCHES)], axis=1)
    return (
        {"time": passes[:, 0], "done": passes[:, 1], "gpu": gpu, "loop": loop},
        dict(zip(fields, rows.T, strict=True)),
        names,
    )


def writing_cost(
    work: np.ndarray, writers: np.ndarray, context: np.ndarray
) -> np.ndarray:
    """Seconds of a pass that only writes: fixed, per request, per token of context."""
    terms = np.column_stack([np.ones_like(work), writers, context])
    return np.linalg.lstsq(terms, work, rcond=None)[0]


def sums(work: np.ndarray, context: np.ndarray) -> tuple[np.ndarray, ...]:
    """What a line of work against context is fitted from, once summed over passes."""
    return work, context, context**2, work * context


def line(
    passes: float, work: float, context: float, squares: float, products: float
) -> tuple[float, float]:
    """The least-squares line through passes, from their sums: seconds with no context,
    and seconds per token of context."""
    slope = (passes * products - work * context) / (passes * squares - context**2)
    return (work - slope * context) / passes, slope


def interval(values: np.ndarray) -> np.ndarray:
    """The 95% interval of the mean, resampling the values."""
    draws = np.random.default_rng(0).choice(values, (10_000, len(values)))
    return np.quantile(draws.mean(axis=1), [0.025, 0.975])


def by_size(
    tokens: np.ndarray, work: np.ndarray, launch: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Passes grouped by the tokens in them: which groups, and each one's passes, tokens,
    seconds, typical seconds and typical launch seconds."""
    group = np.digitize(tokens, SIZES) - 1
    groups = np.unique(group)
    sums = [
        [(group == g).sum(), tokens[group == g].sum(), work[group == g].sum()]
        + [np.median(work[group == g]), np.median(launch[group == g])]
        for g in groups
    ]
    return groups, np.array(sums)


def split(
    work: np.ndarray,
    of_pass: np.ndarray,
    writing: np.ndarray,
    tokens: np.ndarray,
    context: np.ndarray,
    cost: np.ndarray,
    fixed_to: tuple[bool, bool] = EVERYONE,
) -> tuple[np.ndarray, np.ndarray]:
    """Each row's part of its pass's GPU seconds: its share of the fixed time, and its own.

    fixed_to: whether writing rows and reading rows share the pass's fixed time. Where
    nobody in a pass would, everybody does. Whatever a pass takes beyond what its writers
    alone would have goes to its readers.
    """
    fixed, per_request, per_context = cost
    count = len(work)
    pays = np.where(writing, *fixed_to)
    pays |= np.bincount(of_pass, pays, count)[of_pass] == 0
    shared = fixed * pays / np.bincount(of_pass, pays, count)[of_pass]
    own = writing * (per_request + per_context * context)
    left = np.maximum(work - np.bincount(of_pass, shared + own, count), 0)
    read = np.bincount(of_pass, tokens * ~writing, count)
    own = own + ~writing * tokens * (left / np.maximum(read, 1))[of_pass]
    scale = work[of_pass] / np.bincount(of_pass, shared + own, count)[of_pass]
    return shared * scale, own * scale


def kinds(
    start: np.ndarray,
    tokens: np.ndarray,
    written: np.ndarray,
    free: np.ndarray,
    before: np.ndarray,
    reply: np.ndarray,
    completion: np.ndarray,
    kept: np.ndarray,
) -> np.ndarray:
    """Each row's tokens under each activity.

    before: prompt tokens of the conversation's previous step, 0 at its first step.
    reply: tokens of the previous step's reply as it comes back in the prompt.
    completion: tokens the row's own step wrote. kept: whether that reply was carried out.
    A reading row covers prompt positions start to start + tokens: those below `before`
    were computed in an earlier step, the next `reply` are the last reply, and the rest
    is new input. A writing row is one token, named by the token its pass samples; the
    row that feeds the last token samples nothing that is used.
    """
    found = np.zeros((len(start), len(ACTIVITIES)))
    reading, stop = written == 0, start + tokens
    earlier = np.clip(np.minimum(stop, before) - start, 0, None)
    own = np.clip(np.minimum(stop, before + reply) - np.maximum(start, before), 0, None)
    new = tokens - earlier - own
    found[:, 0] = reading * (before == 0) * new
    found[:, 1] = reading * earlier
    found[:, 2] = reading * own
    found[:, 3] = reading * (before > 0) * new
    after = written == completion
    writes = ~reading & ~after
    found[:, REASONING] = writes & kept & (free == 1)
    found[:, ACTION] = writes & kept & (free == 0)
    found[:, DISCARDED] = writes & ~kept
    found[:, AFTER] = ~reading & after
    return found


def elapsed(
    of_pass: np.ndarray, number: np.ndarray, time: np.ndarray, done: np.ndarray
) -> np.ndarray:
    """Seconds each row kept its request waiting: from the result of the request's
    previous pass, or from the scheduling of its first, to the result of this pass."""
    order = np.argsort(number, kind="stable")
    ends = done[of_pass[order]]
    first = np.r_[True, number[order][1:] != number[order][:-1]]
    waited = np.empty(len(order))
    waited[order] = ends - np.where(first, time[of_pass[order]], np.r_[0.0, ends[:-1]])
    return waited


def held_up(
    waited: np.ndarray,
    work: np.ndarray,
    of_pass: np.ndarray,
    writing: np.ndarray,
    context: np.ndarray,
    cost: np.ndarray,
) -> np.ndarray:
    """Seconds of a writing row's wait that its pass spent on other requests' input:
    what the pass took beyond what its writers alone would have, at most the whole wait."""
    count = len(work)
    writers = np.bincount(of_pass, writing, count)
    alone = cost[0] + cost[1] * writers
    alone += cost[2] * np.bincount(of_pass, writing * context, count)
    extra = np.maximum(work - alone, 0) * (np.bincount(of_pass, ~writing, count) > 0)
    return writing * np.minimum(waited, extra[of_pass])


def steps_of(run: str, setup: str) -> list[dict]:
    """A stage's steps, each with the step before it in its conversation."""
    found = []
    for thinking in THINKING:
        last = {}
        name = f"{run}_{setup}_{thinking}"
        for step in data.read_rows(RESULTS / f"{name}.steps.jsonl"):
            key = (step["query_id"], *map(step.get, ("doc_id", "attempt", "agent")))
            found.append({**step, "thinking": thinking, "before": last.get(key, {})})
            last[key] = step
    return found


def per_step(steps: list[dict]) -> dict[str, np.ndarray]:
    befores = [step["before"] for step in steps]
    before = np.array([b.get("prompt_tokens", 0) for b in befores])
    prompt = np.array([step["prompt_tokens"] for step in steps])
    replies = [
        b.get("completion_tokens", 0) - b.get("reasoning_tokens", 0) for b in befores
    ]
    units = [(step["query_id"], step.get("doc_id")) for step in steps]
    queries = {unit: i for i, unit in enumerate(dict.fromkeys(units))}
    return {
        "run": np.array([THINKING.index(step["thinking"]) for step in steps]),
        "query": np.array([queries[unit] for unit in units]),
        "sub": np.array([step.get("agent", 0) > 0 for step in steps]),
        "before": before,
        "reply": np.minimum(replies, prompt - before),
        "prompt": prompt,
        "completion": np.array([step["completion_tokens"] for step in steps]),
        "cached": np.array([step["cached_tokens"] for step in steps]),
        "action": np.array([ACTIONS.index(step.get("action")) for step in steps]),
        "tool": np.array([ACTIONS.index(b.get("action")) for b in befores]),
        "started": np.array([step["started"] for step in steps]),
        "request_s": np.array([step["request_s"] for step in steps]),
        "command_s": np.array([step.get("command_s", 0.0) for step in steps]),
    }


def stage(run: str, setup: str) -> tuple[list[dict], dict]:
    """One server's two runs, thinking off then on: each run's sums, and the checks."""
    passes, rows, names = load(RESULTS / f"{run}_{setup}.passes.jsonl.gz")
    steps = steps_of(run, setup)
    step = per_step(steps)
    ids = {s["request_id"]: i for i, s in enumerate(steps)}
    of_step = np.array([ids[names[n]] for n in range(len(names))])[rows["number"]]
    count, of_pass, writing = len(passes["time"]), rows["of_pass"], rows["written"] > 0
    work = passes["gpu"][:, 1:].sum(axis=1)
    sharing = np.bincount(of_pass, minlength=count)
    writers = np.bincount(of_pass, writing, count)
    context = np.bincount(of_pass, writing * rows["start"], count)
    busy, only_writes = sharing > 0, (sharing > 0) & (writers == sharing)
    wrote = work[only_writes], writers[only_writes], context[only_writes]
    cost = writing_cost(*wrote)
    part = (work, of_pass, writing, rows["tokens"], rows["start"], cost)
    shared, own = split(*part)
    tokens = kinds(
        rows["start"],
        rows["tokens"],
        rows["written"],
        rows["free"],
        step["before"][of_step],
        step["reply"][of_step],
        step["completion"][of_step],
        step["action"][of_step] != ACTIONS.index(None),
    )
    share = tokens / tokens.sum(axis=1, keepdims=True)
    waited = elapsed(of_pass, rows["number"], passes["time"], passes["done"])
    waited[tokens[:, AFTER] > 0] = 0
    held = held_up(waited, work, of_pass, writing, rows["start"], cost)
    first_pass = np.full(len(steps), np.inf)
    np.minimum.at(first_pass, of_step, passes["time"][of_pass])
    row_run = step["run"][of_step]
    run_of = np.zeros(count, dtype=int)
    run_of[of_pass] = row_run
    follows = np.r_[False, run_of[busy][1:] == run_of[busy][:-1]]
    idle = np.zeros(count)
    idle[busy] = passes["gpu"][busy, 0] * follows
    ends = step["started"] + step["request_s"] + step["command_s"]
    carried = cost[2] * rows["start"] / (cost[1] + cost[2] * rows["start"])
    kept = step["action"] != ACTIONS.index(None)
    by_query = {thinking: defaultdict(list) for thinking in THINKING}
    for s in steps:
        by_query[s["thinking"]][s["query_id"]].append(s)
    runs = []
    for r, thinking in enumerate(THINKING):
        mine, mine_steps = row_run == r, step["run"] == r
        if not mine_steps.any():
            runs.append({})
            continue
        name = f"{run}_{setup}_{thinking}"
        searches = data.read_rows(RESULTS / f"{name}.jsonl")
        at_once = data.read_rows(RESULTS / f"{name}.runs.jsonl")[0]["concurrency"]
        last = np.zeros(len(searches))
        np.maximum.at(last, step["query"][mine_steps], ends[mine_steps])
        full = busy & (run_of == r) & (passes["done"] < np.sort(last)[-at_once])
        level = sharing[full].sum() / full.sum()
        rated = (own + shared * sharing[of_pass] / level)[:, None] * share
        reads = [
            ((a + b)[mine, None] * share[mine, : len(READS)]).sum()
            / (a + b)[mine].sum()
            for a, b in (split(*part, who) for who in (EVERYONE, WRITERS, READERS))
        ]
        runs.append(
            {
                "queries": len(searches),
                "at_once": at_once,
                "searches": searches,
                "seconds": sum(search["seconds"] for search in searches),
                "tools": step["command_s"][mine_steps].sum(),
                "before": (first_pass - step["started"])[mine_steps].sum(),
                "wall": ((waited - held)[mine, None] * share[mine]).sum(axis=0),
                "held": held[mine].sum(),
                "as_run": (shared + own)[mine].sum(),
                "gpu": rated[mine].sum(axis=0),
                "per_search": np.bincount(
                    step["query"][of_step][mine], rated[mine].sum(axis=1)
                )[np.unique(step["query"][mine_steps])],
                "sharing": level,
                "price": np.array(
                    [
                        (shared * sharing[of_pass])[mine & writing].sum() / level,
                        (own * (1 - carried))[mine & writing].sum(),
                        (own * carried)[mine & writing].sum(),
                        (mine & writing).sum(),
                    ]
                ),
                "context": rows["start"][mine & writing].sum(),
                "lengths": step["completion"][mine_steps & kept],
                "returned": {
                    query: {doc for s in group for doc in s.get("hits", [])}
                    for query, group in by_query[thinking].items()
                },
                "replies": np.array(
                    [
                        (step["action"][mine_steps] == ACTIONS.index(None)).sum(),
                        mine_steps.sum(),
                    ]
                ),
                "idle": idle[full].sum() / work[full].sum(),
                "tokens": tokens[mine].sum(axis=0),
                "cached": step["cached"][mine_steps].sum(),
                "prompt": step["prompt"][mine_steps].sum(),
                "sub": rated[mine & step["sub"][of_step]].sum(),
                "of_tool": np.bincount(
                    step["tool"][of_step][mine], rated[mine, 3], len(ACTIONS)
                ),
                "of_action": np.bincount(
                    step["action"][of_step][mine], rated[mine, ACTION], len(ACTIONS)
                ),
                "reads": " / ".join(f"{share_:.1%}" for share_ in reads),
            }
        )
    kinds_of_pass = {"only writing": only_writes, "with reading": busy & ~only_writes}
    checks = {
        "cost": cost,
        "wrote": wrote,
        "by_writers": np.column_stack(
            [
                np.bincount(wrote[1].astype(int), column, 33)
                for column in (None, *sums(*wrote[::2]))
            ]
        ),
        "counts": np.array([busy.sum(), len(names), len(of_pass)]),
        "masked": (writing & (rows["free"] == 0)).sum(),
        "gpu": {
            kind: passes["gpu"][some].sum(axis=0)
            for kind, some in kinds_of_pass.items()
        },
        "loop": {
            kind: np.r_[some.sum(), passes["loop"][some].sum(axis=0)]
            for kind, some in kinds_of_pass.items()
        },
    }
    return runs, checks


def scanned_queries(runs: list[dict]) -> set[str]:
    """The queries a scan's run records cover: one per record, or a group per record."""
    return {q for run in runs for q in run.get("query_ids") or [run["query_id"]]}


def scan(name: str) -> dict:
    passes, rows, names = load(RESULTS / f"{name}.passes.jsonl.gz")
    queries = data.read_rows(RESULTS / f"{name}.runs.jsonl")
    held = np.unique(rows["of_pass"])
    tokens = np.bincount(rows["of_pass"], rows["tokens"])[held]
    work = passes["gpu"][held, 1:].sum(axis=1)
    return {
        "queries": len(scanned_queries(queries)),
        "at_once": queries[0]["concurrency"],
        "elapsed": sum(query["seconds"] for query in queries),
        "articles": sum(query.get("pairs", query["articles"]) for query in queries),
        "seconds": passes["gpu"][:, 1:].sum(),
        "idle": passes["gpu"][1:, 0].sum(),
        "tokens": rows["tokens"].sum(),
        "sharing": len(rows["of_pass"]) / len(held),
        "sizes": by_size(tokens, work, passes["loop"][held, LOOP.index("launch")]),
        "line": np.polyfit(tokens[tokens >= SIZES[-3]], work[tokens >= SIZES[-3]], 1),
        "counts": np.array([len(held), len(names), len(rows["of_pass"])]),
        "gpu": passes["gpu"].sum(axis=0),
        "loop": np.r_[len(held), passes["loop"].sum(axis=0)],
    }


def answered(
    name: str, gold: dict[str, set[str]], cutoff: float
) -> tuple[float, float]:
    """A scan's recall and articles answered per query, saying yes from `cutoff` up."""
    yes = defaultdict(set)
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        if row["p_yes"] >= cutoff:
            yes[row["query_id"]].add(row["doc_id"])
    queries = scanned_queries(data.read_rows(RESULTS / f"{name}.runs.jsonl"))
    found = np.mean([score.recall(yes[q], gold[q]) for q in queries])
    return found, np.mean([len(yes[q]) for q in queries])


def practice_cutoff(name: str, gold: dict[str, set[str]]) -> float:
    rows = data.read_rows(RESULTS / f"{name}.jsonl")
    listed = [row["p_yes"] for row in rows if row["doc_id"] in gold[row["query_id"]]]
    return score.cutoff(np.array(listed))


def table(header: list[str], lines: list[list]) -> None:
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for line in lines:
        print("| " + " | ".join(map(str, line)) + " |")
    print()


def spread(values: list[float], digits: int) -> str:
    return f"{np.mean(values):.{digits}f} ({min(values):.{digits}f}-{max(values):.{digits}f})"


def percent(part: float, whole: float = 1.0) -> str:
    return f"{100 * part / whole:.1f}%"


def error(cost: np.ndarray, wrote: tuple) -> tuple[float, float]:
    """How far a writing cost is from passes that only write: typically, and in total."""
    work, writers, context = wrote
    predicted = cost[0] + cost[1] * writers + cost[2] * context
    return np.median(np.abs(predicted / work - 1)), predicted.sum() / work.sum() - 1


def mean(runs: list[dict], value: Callable[[dict], np.ndarray]) -> np.ndarray:
    return np.mean([value(run) for run in runs], axis=0)


def per_query(runs: list[dict], field: str) -> list[float]:
    return [np.sum(run[field]) / run["queries"] for run in runs]


def over_setups(cells: dict, thinking: str) -> list[dict]:
    return [run for cell, runs in cells.items() if cell[1] == thinking for run in runs]


def of_elapsed(run: dict) -> np.ndarray:
    wall = run["wall"]
    named = [run["tools"], run["before"], wall[: len(READS)].sum()]
    named += [*wall[REASONING:AFTER], run["held"]]
    return np.array([*named, run["seconds"] - sum(named)]) / run["seconds"]


def levels(names: list[str], scans: dict[str, dict], stages: dict) -> None:
    """Scans and thinking agents run at several numbers of requests at a time."""
    scans = scans | {name: scan(name) for name in names if ":" not in name}
    scans = dict(sorted(scans.items(), key=lambda item: item[1]["at_once"]))
    added = {tuple(name.split(":")) for name in names if ":" in name}
    setups = {setup for _, setup in added}
    agents = defaultdict(list)
    for run, setup in sorted(set(stages) | added):
        if setup in setups:
            runs, checks = stages.get((run, setup)) or stage(run, setup)
            agents[runs[1]["at_once"], SETUPS[setup]].append((runs[1], checks))

    print("## The same number of requests at a time\n")
    lines = []
    for name, s in scans.items():
        passes = s["counts"][0]
        lines.append([name, s["at_once"], f"{s['seconds'] / s['queries']:.1f}"])
        lines[-1] += [f"{s['sharing']:.1f}", f"{s['tokens'] / passes:,.0f}"]
        lines[-1] += [f"{1000 * s['seconds'] / passes:.1f}"]
        lines[-1] += [f"{s['elapsed'] / s['queries']:.0f}"]
    for (at_once, setup), found in sorted(agents.items()):
        runs = [run for run, _ in found]
        each = [run["gpu"].sum() / run["queries"] for run in runs]
        lines.append([f"{setup} on, {len(runs)} run(s)", at_once, spread(each, 1)])
        lines[-1] += [f"{np.mean([run['sharing'] for run in runs]):.1f}", "", ""]
        lines[-1] += [
            f"{np.mean([run['seconds'] / run['queries'] for run in runs]):.0f}"
        ]
    table(
        ["Run", "Requests at a time", "GPU-s per query", "Requests per pass"]
        + ["Tokens per pass", "GPU ms per pass", "Elapsed s per query"],
        lines,
    )

    print("## The thinking agent's writing, by the requests at a time\n")
    lines = []
    for (at_once, setup), found in sorted(agents.items()):
        runs = [run for run, _ in found]
        *parts, written = sum(run["price"] for run in runs)
        queries = sum(run["queries"] for run in runs)
        reading = sum(run["gpu"][: len(READS)].sum() for run in runs)
        low, high = interval(np.concatenate([run["per_search"] for run in runs]))
        alone, per_context = line(*sum(checks["by_writers"][1] for _, checks in found))
        lines.append([setup, at_once, f"{written / queries:,.0f}"])
        lines[-1] += [f"{1000 * sum(parts) / written:.3f}"]
        lines[-1] += [f"{sum(run['context'] for run in runs) / written:,.0f}"]
        lines[-1] += [f"{reading / queries:.1f}"]
        lines[-1] += [f"{sum(run['as_run'] for run in runs) / queries:.1f}"]
        lines[-1] += [f"{low:.1f}-{high:.1f}"]
        lines[-1] += [f"{1000 * alone:.2f}", f"{1e9 * per_context:.2f}"]
    table(
        ["Setup", "Requests at a time", "Tokens written per query"]
        + ["GPU ms per written token at full load", "Context per written token"]
        + ["GPU-s per query on reading", "GPU-s per query, as run"]
        + ["GPU-s per query at full load, 95% interval of the mean over searches"]
        + ["A pass with one writing request: ms with no context"]
        + ["ns per context token"],
        lines,
    )

    print("## A scan's passes, by the tokens in them\n")
    lines = []
    for name, s in scans.items():
        groups, sums = s["sizes"]
        for g, (passes, tokens, seconds, work, launch) in zip(
            groups, sums, strict=True
        ):
            lines.append([name, f"{SIZES[g]:,}-{SIZES[g + 1] - 1:,}", f"{passes:,.0f}"])
            lines[-1] += [percent(passes, sums[:, 0].sum())]
            lines[-1] += [percent(seconds, sums[:, 2].sum())]
            # With passes back to back, launching one waits for the one before.
            alone = f"{1000 * launch:.1f}" if s["at_once"] == 1 else ""
            lines[-1] += [f"{1000 * work:.1f}", alone]
            lines[-1] += [f"{1e6 * seconds / tokens:.1f}"]
    table(
        ["Run", "Tokens in the pass", "Passes", "Share of passes", "Share of GPU time"]
        + ["GPU ms per pass, median", "Launch ms, median, one request at a time"]
        + ["GPU microseconds per token"],
        lines,
    )
    for name, s in scans.items():
        per_token, fixed = s["line"]
        print(
            f"{name}, passes of {SIZES[-3]:,} tokens or more: {1000 * fixed:.1f} ms"
            f" and {1e6 * per_token:.1f} microseconds per token"
        )
    print()


def gpu_by_activity(cells: dict, agents: list[str]) -> None:
    print("## GPU time per query, by what the agent is doing\n")
    lines = []
    for cell, runs in cells.items():
        shares = mean(runs, lambda run: run["gpu"] / run["gpu"].sum())
        lines.append([*cell, spread(per_query(runs, "as_run"), 1)])
        lines[-1] += [spread(per_query(runs, "gpu"), 1), *map(percent, shares)]
        lines[-1] += [f"{mean(runs, lambda run: run['sharing']):.1f}"]
        lines[-1] += [percent(mean(runs, lambda run: run["idle"]))]
    table(
        ["Setup", "Thinking", "GPU-s per query, as run"]
        + ["GPU-s per query, at full load", *ACTIVITIES]
        + ["Requests per pass at full load", "GPU idle at full load"],
        lines,
    )

    print("## Discarded replies, each repeat\n")
    table(
        ["Setup", "Thinking", *agents],
        [
            [*cell, *(percent(run["gpu"][DISCARDED], run["gpu"].sum()) for run in runs)]
            for cell, runs in cells.items()
        ],
    )
    for thinking in THINKING:
        discarded, replies = sum(run["replies"] for run in over_setups(cells, thinking))
        print(f"Thinking {thinking}: {discarded:,} of {replies:,} replies discarded")
    print()


def elapsed_by_activity(cells: dict) -> None:
    print("## Elapsed time per query, by what the agent is doing\n")
    lines = []
    for cell, runs in cells.items():
        lines.append([*cell, spread(per_query(runs, "seconds"), 0)])
        lines[-1] += map(percent, mean(runs, of_elapsed))
    table(["Setup", "Thinking", "Seconds per query", *ELAPSED], lines)


def accounts(cells: dict) -> None:
    print("## Three accounts of a search, over all setups\n")

    def of_tokens(run: dict) -> np.ndarray:
        read, written = np.split(run["tokens"], [len(READS)])
        parts = np.array([run["cached"], read.sum(), written.sum()])
        return parts / parts.sum()

    def of_gpu(run: dict) -> np.ndarray:
        gpu = run["gpu"]
        return np.array([gpu[: len(READS)].sum(), *gpu[REASONING:]]) / gpu.sum()

    for account, shares, parts in (
        ("tokens", of_tokens, ["cached", "read", "written"]),
        ("GPU time at full load", of_gpu, ["reading", *WRITES]),
        ("elapsed time", of_elapsed, ELAPSED),
    ):
        table(
            [f"Thinking, by {account}", *parts],
            [
                [thinking, *map(percent, mean(over_setups(cells, thinking), shares))]
                for thinking in THINKING
            ],
        )


def token_costs(cells: dict) -> None:
    print("## What a token costs\n")
    lines = [["prompt, before the first pass"], ["cached input, no pass"]]
    lines += [[activity] for activity in ACTIVITIES]
    fields = ("queries", "tokens", "gpu", "wall", "prompt", "cached", "before")
    for thinking in THINKING:
        runs = over_setups(cells, thinking)
        queries, tokens, gpu, wall, prompt, cached, before = (
            sum(run[field] for run in runs) for field in fields
        )
        lines[0] += [f"{prompt / queries:,.0f}", "", f"{1000 * before / prompt:.4f}"]
        lines[1] += [f"{cached / queries:,.0f}", "0", ""]
        for a, line in enumerate(lines[2:]):
            each = [1000 * s[a] / tokens[a] if tokens[a] else 0 for s in (gpu, wall)]
            line += [f"{tokens[a] / queries:,.0f}", *(f"{ms:.3f}" for ms in each)]
    header = ("Tokens per query", "GPU ms per token at full load")
    header += ("Elapsed ms per token",)
    table(
        ["Activity", *(f"{h}, thinking {t}" for t in THINKING for h in header)], lines
    )


def by_tool(cells: dict) -> None:
    print("## GPU time by tool, at full load\n")
    names = ["bash", "search", "match", "sub-agent", "finish", "discarded reply"]

    def parts(run: dict) -> np.ndarray:
        came_back = run["of_tool"][[0, 1, 2, 3, ACTIONS.index(None)]]
        parts = [*came_back, *run["of_action"][:5], run["sub"]]
        return np.array(parts) / run["gpu"].sum()

    table(
        ["Setup", "Thinking"]
        + [f"read what came back: {name}" for name in (*names[:4], names[5])]
        + [f"write: {name}" for name in names[:5]]
        + ["all work inside sub-agents"],
        [[*cell, *map(percent, mean(runs, parts))] for cell, runs in cells.items()],
    )


def against_scan(cells: dict, scans: dict, gold: dict, cutoff_from: str) -> None:
    print("## Agent against scan\n")
    lines = []
    for name, s in scans.items():
        found, answers = answered(name, gold, YES)
        each = s["seconds"] / s["queries"]
        lines.append([name, f"{each:.1f}", f"{each:.1f}"])
        lines[-1] += [f"{1000 * s['seconds'] / s['articles']:.2f}"]
        lines[-1] += [f"{s['tokens'] / s['queries']:,.0f}", f"{s['sharing']:.1f}"]
        lines[-1] += [percent(s["idle"], s["seconds"])]
        lines[-1] += [f"{found:.3f}", f"{answers:.1f}"]

    def recall(run: dict) -> float:
        found = [(set(s["matches"]), gold[s["query_id"]]) for s in run["searches"]]
        return np.mean([score.recall(matches, listed) for matches, listed in found])

    def matches(run: dict) -> float:
        return np.mean([len(search["matches"]) for search in run["searches"]])

    for cell, runs in cells.items():
        lines.append([" ".join(cell), f"{np.mean(per_query(runs, 'as_run')):.1f}"])
        lines[-1] += [f"{np.mean(per_query(runs, 'gpu')):.1f}", ""]
        lines[-1] += [f"{np.mean(per_query(runs, 'tokens')):,.0f}"]
        lines[-1] += [f"{mean(runs, lambda run: run['sharing']):.1f}"]
        lines[-1] += [percent(mean(runs, lambda run: run["idle"]))]
        lines[-1] += [spread([recall(run) for run in runs], 3)]
        lines[-1] += [f"{mean(runs, matches):.1f}"]
    table(
        ["Run", "GPU-s per query, as run", "GPU-s per query, at full load"]
        + ["GPU ms per article", "Tokens computed per query", "Requests per pass"]
        + ["GPU idle at full load", "Recall", "Articles answered per query"],
        lines,
    )

    print("## Scans at the cut-off that keeps 95% of the practice queries' matches\n")
    lines = []
    for name in scans:
        cutoff = practice_cutoff(f"{cutoff_from}_{name.split('_')[-1]}", gold)
        found, answers = answered(name, gold, cutoff)
        lines.append([name, f"{cutoff:.4f}", f"{found:.3f}", f"{answers:.0f}"])
    table(["Run", "Cut-off", "Recall", "Articles answered per query"], lines)


def one_article(name: str) -> None:
    print("## One article at a time\n")
    lines = []
    for thinking, run in zip(THINKING, stage(name, "classify")[0], strict=True):
        articles, gpu, tokens = run["queries"], run["gpu"], run["tokens"]
        lines.append([thinking, f"{1000 * run['as_run'] / articles:.1f}"])
        lines[-1] += [f"{1000 * gpu.sum() / articles:.1f}"]
        lines[-1] += [percent(part, gpu.sum()) for part in gpu]
        lines[-1] += [f"{run['sharing']:.1f}", f"{tokens.sum() / articles:,.0f}"]
        lines[-1] += [f"{tokens[REASONING:AFTER].sum() / articles:,.0f}"]
    table(
        ["Thinking", "GPU ms per article, as run", "GPU ms per article, at full load"]
        + [*ACTIVITIES, "Requests per pass at full load"]
        + ["Tokens computed per article", "Tokens written per article"],
        lines,
    )


def inside_passes(stages: dict, scans: dict) -> None:
    checks = [found for _, found in stages.values()]

    def over_stages(field: str) -> dict[str, np.ndarray]:
        return {
            f"agent, passes {kind}": sum(found[field][kind] for found in checks)
            for kind in ("only writing", "with reading")
        } | {name: s[field] for name, s in scans.items()}

    print("## Inside a pass\n")
    lines = []
    for name, (_, *work) in over_stages("gpu").items():
        lines.append([name, f"{sum(work):.0f}"])
        lines[-1] += [percent(part, sum(work)) for part in work]
    table(["Passes", "GPU-s", *STRETCHES[1:]], lines)

    print("## The engine loop, microseconds per pass\n")
    table(
        ["Passes", "Number", *LOOP],
        [
            [name, f"{number:,.0f}", *(f"{1e6 * part / number:,.0f}" for part in parts)]
            for name, (number, *parts) in over_stages("loop").items()
        ],
    )
    masked = sum(found["masked"] for found in checks)
    built = sum(
        found["loop"][kind][1 + LOOP.index("mask")]
        for found in checks
        for kind in found["loop"]
    )
    print(
        f"Building a reply-format mask: {1e6 * built / masked:.1f} "
        "microseconds per held token\n"
    )

    print("## Passes that only write, by the requests in them\n")
    by_writers = sum(found["by_writers"] for found in checks)
    lines = []
    for n, (passes, work, context, *rest) in enumerate(by_writers):
        if passes:
            fixed, per_context = line(passes, work, context, *rest)
            lines.append([n, f"{passes:,.0f}", f"{1000 * work / passes:.2f}"])
            lines[-1] += [f"{1000 * work / passes / n:.2f}"]
            lines[-1] += [f"{context / passes / n:,.0f}"]
            lines[-1] += [f"{1000 * fixed:.2f}", f"{1e9 * per_context:.2f}"]
    table(
        ["Requests", "Passes", "GPU ms per pass", "GPU ms per token"]
        + ["Context per request", "Line through these passes: ms with no context"]
        + ["ns per token of the pass's context"],
        lines,
    )


def written_tokens(cells: dict) -> None:
    print("## What a written token's GPU time is made of, at full load\n")
    lines = []
    for thinking in THINKING:
        runs = over_setups(cells, thinking)
        *parts, written = sum(run["price"] for run in runs)
        lines.append([thinking, f"{1000 * sum(parts) / written:.3f}"])
        lines[-1] += [
            f"{1000 * part / written:.3f} ({percent(part, sum(parts))})"
            for part in parts
        ]
        lines[-1] += [f"{sum(run['context'] for run in runs) / written:,.0f}"]
    table(
        ["Thinking", "GPU ms per written token", "share of the pass floor"]
        + ["per request", "its own context", "Context per written token"],
        lines,
    )

    print("## Replies\n")
    lines = []
    for thinking in THINKING:
        runs = over_setups(cells, thinking)
        lengths = np.concatenate([run["lengths"] for run in runs])
        queries = sum(run["queries"] for run in runs)
        requests = sum(run["replies"][1] for run in runs)
        written = sum(run["price"][3] for run in runs)
        lines.append(
            [thinking, f"{requests / queries:.1f}", f"{written / requests:.0f}"]
        )
        lines[-1] += [f"{q:,.0f}" for q in np.quantile(lengths, [0.5, 0.99, 0.999, 1])]
    table(
        ["Thinking", "Requests per query", "Tokens written per reply"]
        + [f"Kept replies' tokens, {q}" for q in ("median", "99%", "99.9%", "longest")],
        lines,
    )


def index_searches(cells: dict, gold: dict) -> None:
    print("## What the agent's index searches return\n")

    def returned(run: dict) -> np.ndarray:
        sets = [run["returned"].get(s["query_id"], set()) for s in run["searches"]]
        listed = [gold[s["query_id"]] for s in run["searches"]]
        covered = [score.recall(a, b) for a, b in zip(sets, listed, strict=True)]
        return np.array([np.mean(covered), np.mean([len(a) for a in sets])])

    lines = []
    for cell, runs in cells.items():
        covered, articles = mean(runs, returned)
        if articles:
            lines.append([*cell, f"{covered:.3f}", f"{articles:.0f}"])
    table(
        ["Setup", "Thinking", "Recall of everything returned", "Articles returned"],
        lines,
    )
    searches = next(iter(cells.values()))[0]["searches"]
    listed = np.mean([len(gold[search["query_id"]]) for search in searches])
    print(f"Listed matches per query: {listed:.2f}\n")


def bounds(stages: dict, scans: dict) -> None:
    print("## Hardware bounds and counts\n")
    weights = roofline.WEIGHTS / roofline.BANDWIDTH
    context = roofline.KV_BYTES / roofline.BANDWIDTH
    token = roofline.READ_FLOPS / roofline.PEAK
    scores = roofline.WEIGHT_BYTES * roofline.PARAMETERS["output scores"]
    print(f"Reading the weights once: {1000 * weights:.2f} ms")
    print(f"Reading one context token's keys and values: {1e9 * context:.2f} ns")
    print(f"Computing one read token: {1e6 * token:.2f} microseconds")
    print(
        "Reading the output-score weights once: "
        f"{1000 * scores / roofline.BANDWIDTH:.2f} ms"
    )
    print(
        "Tokens whose arithmetic takes as long as reading the weights: "
        f"{weights / token:.0f}"
    )
    passes, requests, rows = sum(checks["counts"] for _, checks in stages.values())
    print(
        f"Agent runs: {passes:,} passes with requests, {requests:,} requests, "
        f"{rows:,} rows"
    )
    for name, s in scans.items():
        passes, requests, _ = s["counts"]
        print(f"{name}: {passes:,} passes with requests, {requests:,} requests")
    print()


def split_checks(stages: dict, agents: list[str]) -> None:
    print("## Checks of the split\n")
    lines = []
    for (run, setup), (runs, checks) in stages.items():
        other = agents[(agents.index(run) + 1) % len(agents)]
        fixed, per_request, per_context = checks["cost"]
        own, _ = error(checks["cost"], checks["wrote"])
        typical, total = error(stages[other, setup][1]["cost"], checks["wrote"])
        reads = zip(THINKING, runs, strict=True)
        lines.append([run, SETUPS[setup], f"{1000 * fixed:.2f}"])
        lines[-1] += [f"{1000 * per_request:.3f}", f"{1e9 * per_context:.2f}"]
        lines[-1] += [f"{own:.1%}", f"{other}: {typical:.1%}, total {total:+.1%}"]
        lines[-1] += ["; ".join(f"{t} {r['reads']}" for t, r in reads)]
    table(
        ["Run", "Setup", "Fixed ms per pass", "ms per writing request"]
        + ["ns per context token", "Typical error on its own writing passes"]
        + ["Error with another repeat's constants"]
        + ["Reading share as run, fixed time on all / writers / readers"],
        lines,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", nargs="+", required=True)
    parser.add_argument("--scans", nargs="*", default=[])
    parser.add_argument("--classify", help="run whose one-article stage to add")
    parser.add_argument(
        "--cutoff-from", help="practice run that sets the scans' cut-offs"
    )
    parser.add_argument(
        "--levels",
        nargs="*",
        default=[],
        help="scans (name) and agent servers (run:setup) run at other numbers at a time",
    )
    args = parser.parse_args()
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    stages = {
        (run, setup): stage(run, setup) for run in args.agents for setup in SETUPS
    }
    scans = {name: scan(name) for name in args.scans}
    cells = {
        (SETUPS[setup], thinking): [stages[run, setup][0][t] for run in args.agents]
        for setup in SETUPS
        for t, thinking in enumerate(THINKING)
    }
    gpu_by_activity(cells, args.agents)
    elapsed_by_activity(cells)
    accounts(cells)
    token_costs(cells)
    by_tool(cells)
    against_scan(cells, scans, gold, args.cutoff_from)
    if args.levels:
        levels(args.levels, scans, stages)
    if args.classify:
        one_article(args.classify)
    inside_passes(stages, scans)
    written_tokens(cells)
    index_searches(cells, gold)
    bounds(stages, scans)
    split_checks(stages, args.agents)


if __name__ == "__main__":
    main()
