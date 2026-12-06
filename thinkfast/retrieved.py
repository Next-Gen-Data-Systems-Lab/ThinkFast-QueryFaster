"""Retrieval, then judging, against the full scans and the agents.

python -m thinkfast.retrieved --run ret1 --stage retrieved --scans rec_jev rec_qwen \
    --agents rec_r1 rec_r2 rec_r3 --output docs/analysis/<date>-retrieved.json

Recall counts every listed match of a query. The main comparison gives each system, per
query, as many articles as the agent setup listed for it, so the agents keep every answer
their GPU time paid for. A judged system's articles are taken by probability with the
retriever's order breaking ties, a retriever's by its ranking. Cutting every system to
its first 10 (an agent's in the order it recorded them) is kept for reference only: it
charges the agents for work done after their 10th answer. Every judging run is set beside what the full scan's probabilities
predict for the same candidates: recall, and GPU time at the scan's rate per token. The
estimate uses only the full scans (their prompt tokens for each candidate, and their GPU
seconds per token), never the judging run's own records, so it exists for every K.
Retrieval and judging run as separate stages; their latencies are measured apart and
their sum is reported as a staged estimate.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from thinkfast import breakdown, data
from thinkfast.run import CRUMB, RESULTS

KS = (50, 100, 200, 500)
RETRIEVERS = ("bm25", "vector")
SHOWN = 10
YES = 0.5
CLOSE = 0.05


def judged(candidates: list[str], p: dict[str, float]) -> list[str]:
    """Candidates by probability, highest first; the sort keeps retrieval order for ties."""
    return sorted(candidates, key=lambda d: -p[d])


def recall_at(
    lists: dict[str, list[str]],
    gold: dict[str, set[str]],
    sizes: dict[str, int | None],
) -> np.ndarray:
    """Per query, in the order of `sizes`, the share of its listed matches among the
    first sizes[q] of its list (all of it for None)."""
    return np.array(
        [len(set(lists[q][: sizes[q]]) & gold[q]) / len(gold[q]) for q in sizes]
    )


def precision_at(
    lists: dict[str, list[str]], gold: dict[str, set[str]], sizes: dict[str, int]
) -> float:
    """Of the articles listed, the share that are listed matches, over every query's
    articles together; a lower bound, since unlisted articles may match too."""
    shown = [lists[q][: sizes[q]] for q in lists]
    hits = sum(len(set(s) & gold[q]) for q, s in zip(lists, shown, strict=True))
    return hits / max(sum(map(len, shown)), 1)


def paired(diff: np.ndarray) -> list[float]:
    """Mean of per-query differences and its 95% interval."""
    low, high = breakdown.interval(diff)
    return [float(diff.mean()), float(low), float(high)]


def agreement(rows: list[dict], scan: dict[tuple[str, str], tuple[float, int]]) -> dict:
    """A judging run's probabilities against the full scan's (probability, prompt tokens),
    pair by pair."""
    pairs = [(r, scan[r["query_id"], r["doc_id"]]) for r in rows]
    change = np.array([abs(r["p_yes"] - p) for r, (p, _) in pairs])
    flips = [abs(p - YES) for r, (p, _) in pairs if (r["p_yes"] >= YES) != (p >= YES)]
    return {
        "pairs": len(pairs),
        "same_prompt_tokens": sum(r["prompt_tokens"] == n for r, (_, n) in pairs),
        "largest_change": float(change.max()),
        "mean_change": float(change.mean()),
        "over_tolerance": int((change > CLOSE).sum()),
        "decisions_flipped": len(flips),
        "flipped_far_from_cutoff": sum(f > CLOSE for f in flips),
        "cached_tokens": sum(r.get("cached_tokens", 0) for r in rows),
    }


def cost(name: str) -> dict:
    """GPU time, latency and tokens per query of a judging run."""
    found = breakdown.scan(name)
    queries = found["queries"]
    return {
        "queries": queries,
        "gpu_s_per_query": found["seconds"] / queries,
        "latency_s_per_query": found["elapsed"] / queries,
        "tokens_per_article": found["tokens"] / found["articles"],
        "passes": int(found["counts"][0]),
        "requests_per_pass": found["sharing"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument(
        "--scans", nargs="+", required=True, help="full scans, *_jev or *_qwen"
    )
    parser.add_argument(
        "--rate-from",
        nargs="+",
        required=True,
        help="full scans with pass records, *_jev or *_qwen, for GPU seconds per token",
    )
    parser.add_argument("--agents", nargs="*", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    retrieved = {
        r["query_id"]: r for r in data.read_rows(RESULTS / f"{args.run}_retrieve.jsonl")
    }
    queries = list(retrieved)
    retrievers = [r for r in RETRIEVERS if r in retrieved[queries[0]]]
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    gold = {q: gold[q] for q in queries}

    sizes = {f"top {SHOWN}": dict.fromkeys(queries, SHOWN)}
    agents = {}
    for setup, label in breakdown.SETUPS.items():
        answers = [
            {
                r["query_id"]: r["matches"]
                for r in data.read_rows(RESULTS / f"{a}_{setup}_on.jsonl")
            }
            for a in args.agents
        ]
        if not answers:
            continue
        sizes[f"as {label}"] = {
            q: round(np.mean([len(a[q]) for a in answers])) for q in queries
        }
        agents[label] = {
            budget: np.mean([recall_at(a, gold, n) for a in answers], axis=0)
            for budget, n in (
                (f"top {SHOWN}", sizes[f"top {SHOWN}"]),
                (f"as {label}", dict.fromkeys(queries)),
            )
        }
        # Each repeat's own capped list size per query: a ranked system cut to the
        # same count as that repeat, then averaged over repeats like the agent.
        agents[label]["capped sizes"] = [
            {q: min(len(a[q]), SHOWN) for q in queries} for a in answers
        ]
        agents[label]["returned"] = {
            f"top {SHOWN}": np.mean(
                [min(len(a[q]), SHOWN) for a in answers for q in queries]
            ),
            "uncapped": np.mean([len(a[q]) for a in answers for q in queries]),
        }

    rates = {}
    for name in args.rate_from:
        whole = breakdown.scan(name)
        rates[name.rsplit("_", 1)[1]] = whole["seconds"] / whole["tokens"]
    systems, costs, checks, at_cutoff, sources, estimates = {}, {}, {}, {}, {}, {}
    for retriever in retrievers:
        systems[f"{retriever} alone"] = {q: retrieved[q][retriever] for q in queries}
    for scan_name in args.scans:
        judge = scan_name.rsplit("_", 1)[1]
        scan, p_scan = {}, {q: {} for q in queries}
        for r in data.read_rows(RESULTS / f"{scan_name}.jsonl"):
            if r["query_id"] in p_scan:
                scan[r["query_id"], r["doc_id"]] = (r["p_yes"], r["prompt_tokens"])
                p_scan[r["query_id"]][r["doc_id"]] = r["p_yes"]
        systems[f"{judge} full scan"] = {
            q: judged(list(p_scan[q]), p_scan[q]) for q in queries
        }
        at_cutoff[f"{judge} full scan"] = {
            q: {d for d, p in p_scan[q].items() if p >= YES} for q in queries
        }
        for retriever in retrievers:
            measured_k = [
                k
                for k in KS
                if (
                    RESULTS / f"{args.run}_{args.stage}_{judge}_{retriever}_k{k}.jsonl"
                ).exists()
            ]
            for k in KS:
                label = f"{retriever} top {k} then {judge}"
                candidates = {q: retrieved[q][retriever][:k] for q in queries}
                systems[f"{label} (from scan)"] = {
                    q: judged(candidates[q], p_scan[q]) for q in queries
                }
                at_cutoff[f"{label} (from scan)"] = {
                    q: {d for d in candidates[q] if p_scan[q][d] >= YES}
                    for q in queries
                }
                if judge in rates:
                    tokens = sum(scan[q, d][1] for q in queries for d in candidates[q])
                    estimates[label] = rates[judge] * tokens / len(queries)
                source = k if k in measured_k else max(measured_k, default=0)
                if source < k:
                    continue
                name = f"{args.run}_{args.stage}_{judge}_{retriever}_k{source}"
                sources[label] = name
                rows = data.read_rows(RESULTS / f"{name}.jsonl")
                p_run = {q: {} for q in queries}
                for r in rows:
                    p_run[r["query_id"]][r["doc_id"]] = r["p_yes"]
                systems[label] = {q: judged(candidates[q], p_run[q]) for q in queries}
                at_cutoff[label] = {
                    q: {d for d in candidates[q] if p_run[q][d] >= YES} for q in queries
                }
                if source == k:
                    costs[label] = cost(name) | {
                        "estimated_gpu_s_per_query": estimates[label]
                    }
                    checks[label] = agreement(rows, scan)

    result = {
        "queries": len(queries),
        "sizes": {b: float(np.mean(list(n.values()))) for b, n in sizes.items()},
        "recall": {},
        "returned per query": {},
        "precision against listed matches": {},
        "against agents": {},
        "against full scans": {},
        "at 0.5": {},
        "judged from": sources,
    }
    scans = [s for s in systems if s.endswith("full scan")]
    for system, lists in systems.items():
        result["recall"][system] = {
            budget: float(recall_at(lists, gold, n).mean())
            for budget, n in sizes.items()
        }
        result["returned per query"][system] = {
            budget: float(np.mean([min(n[q], len(lists[q])) for q in queries]))
            for budget, n in sizes.items()
        }
        result["precision against listed matches"][system] = {
            budget: precision_at(lists, gold, n) for budget, n in sizes.items()
        }
        for label, agent in agents.items():
            same = np.mean(
                [recall_at(lists, gold, n) for n in agent["capped sizes"]], axis=0
            )
            result["against agents"].setdefault(system, {})[label] = {
                **{
                    budget: paired(
                        recall_at(lists, gold, sizes[budget]) - agent[budget]
                    )
                    for budget in (f"top {SHOWN}", f"as {label}")
                },
                f"same count as capped {label}": paired(same - agent[f"top {SHOWN}"]),
            }
        for scan in scans:
            result["against full scans"].setdefault(system, {})[scan] = {
                budget: paired(
                    recall_at(lists, gold, n) - recall_at(systems[scan], gold, n)
                )
                for budget, n in sizes.items()
            }
    for system, yes in at_cutoff.items():
        result["at 0.5"][system] = {
            "recall": float(
                np.mean([len(yes[q] & gold[q]) / len(gold[q]) for q in queries])
            ),
            "articles_per_query": float(np.mean([len(yes[q]) for q in queries])),
        }
    result["agents"] = {
        label: {
            "recall at top 10": float(a[f"top {SHOWN}"].mean()),
            "recall uncapped": float(a[f"as {label}"].mean()),
            "returned per query": {k: float(v) for k, v in a["returned"].items()},
        }
        for label, a in agents.items()
    }
    result["candidate recall"] = {
        f"{retriever} top {k}": float(
            recall_at(
                {q: retrieved[q][retriever] for q in queries},
                gold,
                dict.fromkeys(queries, k),
            ).mean()
        )
        for retriever in retrievers
        for k in KS
    }
    for label, c in costs.items():
        retriever = label.split()[0]
        c["retrieval_s_per_query"] = float(
            np.mean([retrieved[q][f"{retriever}_s"] for q in queries])
        )
        c["staged_latency_s_per_query"] = (
            c["retrieval_s_per_query"] + c["latency_s_per_query"]
        )
    result["costs"] = costs
    result["estimated GPU-s per query, from the full scans"] = estimates
    result["probability checks"] = checks
    result["retrieval per query"] = [
        {k: v / built["queries"] for k, v in built.items() if k.endswith("_s")}
        for built in data.read_rows(RESULTS / f"{args.run}_retrieve.runs.jsonl")
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for system, by_budget in result["recall"].items():
        line = "  ".join(f"{b} {100 * v:5.1f}" for b, v in by_budget.items())
        extra = ""
        if system in costs:
            c = costs[system]
            extra = f"  GPU-s/q {c['gpu_s_per_query']:.2f} (estimated {c['estimated_gpu_s_per_query']:.2f})  latency {c['latency_s_per_query']:.1f} s"
        elif system in estimates:
            extra = f"  estimated GPU-s/q {estimates[system]:.2f}"
        print(f"{system:36s} {line}{extra}")


if __name__ == "__main__":
    main()
