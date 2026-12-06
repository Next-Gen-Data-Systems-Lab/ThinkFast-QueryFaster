"""Scan recall when each query keeps only as many answers as an agent returned for it.

python -m thinkfast.same_count --output paper/figures/same-count.json
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from thinkfast import data
from thinkfast.paper_audit import records
from thinkfast.retrieved import recall_at
from thinkfast.run import CRUMB, RESULTS

SCANS = {"JEV": "rec_jev", "Qwen": "rec_qwen"}
AGENTS = {
    "Shell": "rec_r1_search",
    "BM25": "wa_r1_search_bm25",
    "Vector": "wa_r1_search_vector",
    "Both": "wa_r1_search_both",
}


def ranked(scan: str) -> dict[str, list[str]]:
    """Per query, every article by the scan's probability, highest first."""
    scored = defaultdict(list)
    for r in records(RESULTS / f"{scan}.jsonl"):
        scored[r["query_id"]].append((-r["p_yes"], r["doc_id"]))
    return {q: [doc for _, doc in sorted(rows)] for q, rows in scored.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    scans = {label: ranked(name) for label, name in SCANS.items()}
    result = {}
    for label, name in AGENTS.items():
        answers = {
            r["query_id"]: r["matches"]
            for r in data.read_rows(RESULTS / f"{name}_on.jsonl")
        }
        sizes = {q: len(found) for q, found in answers.items()}
        result[label] = {
            "answers_per_query": sum(sizes.values()) / len(sizes),
            "agent_recall": float(recall_at(answers, gold, sizes).mean()),
        } | {
            f"{scan}_recall_same_count": float(recall_at(lists, gold, sizes).mean())
            for scan, lists in scans.items()
        }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
