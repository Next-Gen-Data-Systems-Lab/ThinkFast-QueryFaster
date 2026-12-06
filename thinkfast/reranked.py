"""The vector agent with and without JEV-9B reranking: recall, answers, and the
language-model GPU time each run's passes took, the judge's requests included.

python -m thinkfast.reranked --runs rr_r1_search_vector_jev rr_r2_search_vector_jev \
    rr_ctl_search_vector_lora --output docs/analysis/<date>-reranked.json

A run's GPU time is every pass serving its agent or judge requests. The judge's part is
its rows' share of those passes under breakdown.split. The check before each run is
left out: its requests belong to neither.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from thinkfast import breakdown, data
from thinkfast.run import CRUMB, RESULTS

SHOWN = 10


def gpu(name: str) -> dict[str, dict]:
    """Per thinking mode that was run: GPU seconds of its passes, and the judge's share."""
    passes, rows, names = breakdown.load(RESULTS / f"{name}.passes.jsonl.gz")
    work = passes["gpu"][:, 1:].sum(axis=1)
    found = {}
    for thinking in breakdown.THINKING:
        steps = data.read_rows(RESULTS / f"{name}_{thinking}.steps.jsonl")
        if not steps:
            continue
        agent = {s["request_id"] for s in steps}
        judge = {v["request_id"] for s in steps for v in s.get("judged", {}).values()}
        kind = np.array(
            [
                1 if names[n] in agent else 2 if names[n] in judge else 0
                for n in range(len(names))
            ]
        )[rows["number"]]
        mine = kind > 0
        used = np.bincount(rows["of_pass"][mine], minlength=len(work)) > 0
        others = np.bincount(rows["of_pass"][~mine], minlength=len(work))
        assert not others[used].any(), "a pass mixes this run with other requests"
        of_pass = (np.cumsum(used) - 1)[rows["of_pass"][mine]]
        writing = rows["written"][mine] > 0
        r = {"work": work[used], "of_pass": of_pass, "writing": writing}
        count = len(r["work"])
        only = np.bincount(of_pass, writing, count) == np.bincount(
            of_pass, minlength=count
        )
        cost = breakdown.writing_cost(
            r["work"][only],
            np.bincount(of_pass, writing, count)[only],
            np.bincount(of_pass, writing * rows["start"][mine], count)[only],
        )
        shared, own = breakdown.split(
            r["work"], of_pass, writing, rows["tokens"][mine], rows["start"][mine], cost
        )
        found[thinking] = {
            "gpu_s": float(r["work"].sum()),
            "judge_gpu_s": float((shared + own)[kind[mine] == 2].sum()),
            "judge_requests": len(judge),
        }
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    result = {}
    for name in args.runs:
        spent = gpu(name)
        for thinking, cost in spent.items():
            answers = data.read_rows(RESULTS / f"{name}_{thinking}.jsonl")
            recall = [
                len(set(a["matches"]) & gold[a["query_id"]]) / len(gold[a["query_id"]])
                for a in answers
            ]
            first = [
                len(set(a["matches"][:SHOWN]) & gold[a["query_id"]])
                / len(gold[a["query_id"]])
                for a in answers
            ]
            queries = len(answers)
            result[f"{name}_{thinking}"] = {
                "queries": queries,
                "recall": float(np.mean(recall)),
                f"recall_first_{SHOWN}": float(np.mean(first)),
                "answers_per_query": float(
                    np.mean([len(a["matches"]) for a in answers])
                ),
                "gpu_s_per_query": cost["gpu_s"] / queries,
                "judge_gpu_s_per_query": cost["judge_gpu_s"] / queries,
                "judge_requests_per_query": cost["judge_requests"] / queries,
            }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for name, r in result.items():
        print(
            f"{name:34s} recall {100 * r['recall']:5.1f}  first {SHOWN} {100 * r[f'recall_first_{SHOWN}']:5.1f}  "
            f"answers {r['answers_per_query']:5.1f}  GPU-s/q {r['gpu_s_per_query']:6.2f}  "
            f"judge {r['judge_gpu_s_per_query']:5.2f}"
        )


if __name__ == "__main__":
    main()
