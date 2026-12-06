"""How each agent setup searches, and where its GPU time goes under the frozen agent model.

python -m thinkfast.agent_profile --output paper/figures/agent-profile.json
"""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from thinkfast import breakdown, combined_check, data
from thinkfast.run import RESULTS

SETUPS = {
    "Shell": [(f"rec_r{r}", "search") for r in (1, 2, 3)],
    "BM25": [(f"wa_r{r}", "search_bm25") for r in (1, 2, 3)],
    "Vector": [(f"wa_r{r}", "search_vector") for r in (1, 2, 3)],
    "Both": [(f"wa_r{r}", "search_both") for r in (1, 2, 3)],
}
CALIBRATION = Path("docs/analysis/2026-12-03-combined-check.json")


def program(command: str) -> str:
    words = command.split()
    return {"rg": "grep"}.get(words[0], words[0]) if words else ""


def behaviour(steps: list[dict], queries: list[dict]) -> dict:
    n = len(queries)
    actions = Counter(s.get("action") for s in steps)
    commands = Counter(
        program(s["command"]) for s in steps if s.get("action") == "bash"
    )
    indexes = Counter(s["index"] for s in steps if s.get("action") == "search")
    shell = sum(commands.values())
    last = {}
    for s in steps:
        if str(s["agent"]) == "0":
            last[s["query_id"]] = int(s["prompt_tokens"])
    written = sum(int(s["completion_tokens"]) for s in steps)
    return {
        "replies_per_query": len(steps) / n,
        "commands_per_query": shell / n,
        "searches_per_query": sum(indexes.values()) / n,
        "vector_share_of_searches": indexes["vector"] / max(sum(indexes.values()), 1),
        "mean_k": float(
            np.mean([int(s["k"]) for s in steps if s.get("action") == "search"] or [0])
        ),
        "grep_share_of_commands": commands["grep"] / shell,
        "cat_share_of_commands": commands["cat"] / shell,
        "queries_with_sub_agents": sum(q["sub_agents"] > 0 for q in queries) / n,
        "sub_agent_reply_share": sum(str(s["agent"]) != "0" for s in steps)
        / len(steps),
        "match_actions_per_query": actions["match"] / n,
        "tokens_written_per_query": written / n,
        "reasoning_share_of_written": sum(int(s["reasoning_tokens"]) for s in steps)
        / written,
        "final_conversation_tokens": float(np.mean(list(last.values()))),
    }


def cost_terms(
    trace: dict, writing: tuple[float, float, float], g: float, n: int
) -> dict:
    f, a, c = writing
    write = trace["writing"]
    rows = np.bincount(trace["of_pass"])[trace["of_pass"]]
    return {
        "measured_gpu_s_per_query": float(trace["work"].sum()) / n,
        "input_s": float(g * trace["tokens"][~write].sum()) / n,
        "fixed_share_s": float((f / rows[write]).sum()) / n,
        "per_request_s": float(a * write.sum()) / n,
        "context_s": float(c * trace["context"][write].sum()) / n,
        "computed_input_tokens_per_query": float(trace["tokens"][~write].sum()) / n,
        "decode_rows_per_query": float(write.sum()) / n,
        "requests_per_decode_pass_row": float(rows[write].mean()),
        "context_per_generated_token": float(trace["context"][write].mean()),
    }


def engine_time(run: str, setup: str, steps: list[dict]) -> dict:
    """Elapsed and GPU seconds per search, by what the agent is doing."""
    runs, checks = breakdown.stage(run, setup)
    found = runs[breakdown.THINKING.index("on")]
    decode_passes = checks["gpu"]["only writing"][1:]
    n = found["queries"]
    elapsed = breakdown.of_elapsed(found) * found["seconds"] / n
    gpu = found["gpu"] / found["gpu"].sum() * found["as_run"] / n
    tool = {
        action: sum(s.get("command_s", 0.0) for s in steps if s.get("action") == action)
        / n
        for action in ("bash", "search")
    }
    return {
        "elapsed_s": dict(zip(breakdown.ELAPSED, elapsed.tolist()))
        | {"shell commands": tool["bash"], "index retrieval": tool["search"]},
        "gpu_s": dict(zip(breakdown.ACTIVITIES, gpu.tolist())),
        "decode_pass_share": dict(
            zip(breakdown.STRETCHES[1:], (decode_passes / decode_passes.sum()).tolist())
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    calibration = json.loads(CALIBRATION.read_text())
    writing = tuple(calibration["writing_terms_s"]["equation 3"])
    g = calibration["g_s_per_token"]["equation 3"]["search"]
    result = {}
    for label, runs in SETUPS.items():
        result[label] = []
        for run, setup in runs:
            name = f"{run}_{setup}"
            print(f"Reading {name}", flush=True)
            queries = data.read_rows(RESULTS / f"{name}_on.jsonl")
            steps = data.read_rows(RESULTS / f"{name}_on.steps.jsonl")
            trace = combined_check.modes(run, setup)["on"]
            result[label].append(
                {"run": name}
                | behaviour(steps, queries)
                | cost_terms(trace, writing, g, len(queries))
                | engine_time(run, setup, steps)
            )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    keys = [k for k, v in result["Shell"][0].items() if isinstance(v, float)]
    print(f"{'':34s}" + "".join(f"{label:>12s}" for label in result))
    for key in keys:
        means = [np.mean([r[key] for r in result[label]]) for label in result]
        print(f"{key:34s}" + "".join(f"{m:12.3f}" for m in means))


if __name__ == "__main__":
    main()
