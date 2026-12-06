"""How long each agent's shell commands and index searches take.

python -m thinkfast.tool_time --output paper/figures/tool-time.json
"""

import argparse
import json
from pathlib import Path

import numpy as np

from thinkfast import data
from thinkfast.agent_profile import SETUPS, program
from thinkfast.run import RESULTS

SLOW = 1.0
PROGRAMS = ("grep", "cat", "head")


def tool_time(steps: list[dict], queries: list[dict]) -> dict:
    n = len(queries)
    shell = [s for s in steps if s.get("action") == "bash"]
    took = np.array([s["command_s"] for s in shell])
    names = np.array([program(s["command"]) for s in shell])
    searches = {
        index: np.array(
            [
                s["command_s"]
                for s in steps
                if s.get("action") == "search" and s["index"] == index
            ]
        )
        for index in ("bm25", "vector")
    }
    return {
        "elapsed_s_per_query": sum(q["seconds"] for q in queries) / n,
        "model_s_per_query": sum(s["request_s"] for s in steps) / n,
        "shell_s_per_query": took.sum() / n,
        "search_s_per_query": {i: t.sum() / n for i, t in searches.items()},
        "median_command_ms": {
            p: 1e3 * float(np.median(took[names == p])) for p in PROGRAMS
        },
        "median_search_ms": {
            i: 1e3 * float(np.median(t)) for i, t in searches.items() if len(t)
        },
        "slow_share_of_commands": float((took >= SLOW).mean()),
        "slow_share_of_shell_time": took[took >= SLOW].sum() / took.sum(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {}
    for label, runs in SETUPS.items():
        name = "{}_{}".format(*runs[0])
        result[label] = {"run": name} | tool_time(
            data.read_rows(RESULTS / f"{name}_on.steps.jsonl"),
            data.read_rows(RESULTS / f"{name}_on.jsonl"),
        )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
