"""Precision of each plan's answers, from a relevance judgment of every returned article.

python -m thinkfast.precision
"""

from collections import Counter, defaultdict
from pathlib import Path

from thinkfast import data
from thinkfast.paper_audit import records
from thinkfast.run import CRUMB, RESULTS
from thinkfast.same_count import AGENTS, SCANS

JUDGED = Path("docs/analysis/2026-12-05-judged-answers.jsonl")


def answers() -> dict[str, dict[str, set[str]]]:
    plans = {}
    for label, name in SCANS.items():
        found = defaultdict(set)
        for r in records(RESULTS / f"{name}.jsonl"):
            found[r["query_id"]]
            if r["p_yes"] >= 0.5:
                found[r["query_id"]].add(r["doc_id"])
        plans[f"{label} scan"] = found
    for label, name in AGENTS.items():
        plans[f"{label} agent"] = {
            r["query_id"]: set(r["matches"])
            for r in data.read_rows(RESULTS / f"{name}_on.jsonl")
        }
    return plans


def share(hits: dict[str, int], sizes: dict[str, int]) -> tuple[float, float]:
    """Mean over queries with answers, and pooled over all answers."""
    each = [hits[q] / sizes[q] for q in sizes if sizes[q]]
    return 100 * sum(each) / len(each), 100 * sum(hits.values()) / sum(sizes.values())


def labels() -> tuple[dict[str, set[str]], dict[tuple[str, str], str]]:
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    verdict = {
        (r["query_id"], r["doc_id"]): r["verdict"] for r in data.read_rows(JUDGED)
    }
    return gold, verdict


def mean_precision() -> dict[str, float]:
    """Percent of each plan's answers that are listed or judged yes, averaged over queries."""
    gold, verdict = labels()
    return {
        plan: share(
            {
                q: sum(d in gold[q] or verdict[q, d] == "yes" for d in found)
                for q, found in got.items()
            },
            {q: len(found) for q, found in got.items()},
        )[0]
        for plan, got in answers().items()
    }


def main() -> None:
    gold, verdict = labels()
    plans = answers()
    queries = list(plans["JEV scan"])

    on_listed = Counter(v for (q, d), v in verdict.items() if d in gold[q])
    on_unlisted = Counter(v for (q, d), v in verdict.items() if d not in gold[q])
    print("verdicts on listed matches:", dict(on_listed))
    print("verdicts on unlisted answers:", dict(on_unlisted))

    kinds = {
        "listed": lambda q, d: d in gold[q],
        "judged yes": lambda q, d: verdict[q, d] == "yes",
        "listed or judged yes": lambda q, d: d in gold[q] or verdict[q, d] == "yes",
        "listed or not judged no": lambda q, d: d in gold[q] or verdict[q, d] != "no",
    }
    found = {
        q: gold[q] | {d for (p, d), v in verdict.items() if p == q and v == "yes"}
        for q in queries
    }
    print(
        f"matches per query: listed {sum(len(gold[q]) for q in queries) / len(queries):.1f}, "
        f"listed or judged yes {sum(len(found[q]) for q in queries) / len(queries):.1f}"
    )
    header = "  ".join(f"{k:>26s}" for k in kinds)
    print(f"\n{'plan':13s} {'answers':>7s}  {header}  {'correct/q':>9s}  {'recall, enlarged set':>20s}")
    for plan, got in plans.items():
        sizes = {q: len(got[q]) for q in queries}
        cells = []
        for test in kinds.values():
            hits = {q: sum(test(q, d) for d in got[q]) for q in queries}
            mean, pooled = share(hits, sizes)
            cells.append(f"{mean:5.1f}% mean {pooled:5.1f}% pooled")
        correct = sum(
            kinds["listed or judged yes"](q, d) for q in queries for d in got[q]
        )
        recall = sum(len(got[q] & found[q]) / len(found[q]) for q in queries)
        print(
            f"{plan:13s} {sum(sizes.values()) / len(queries):7.2f}  "
            + "  ".join(cells)
            + f"  {correct / len(queries):9.2f}  {100 * recall / len(queries):19.1f}%"
        )


if __name__ == "__main__":
    main()
