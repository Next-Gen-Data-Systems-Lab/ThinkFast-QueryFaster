"""Compare complete outputs from the whole-article search evaluation."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from thinkfast import combined_check, data, reranked, retrieved
from thinkfast.breakdown import STRETCHES
from thinkfast.paper_audit import records
from thinkfast.run import CRUMB, RESULTS

INDEXED = {"BM25": "search_bm25", "Vector": "search_vector", "Both": "search_both"}
SHORTLISTS = {
    ("bm25", "jev"): (50, 100, 200, 500),
    ("vector", "jev"): (50, 100, 200, 500),
    ("bm25", "qwen"): (100, 500),
    ("vector", "qwen"): (50, 100, 500),
}


def recall(answers: dict[str, set[str]], gold: dict[str, set[str]]) -> np.ndarray:
    return np.array(
        [len(answers[q] & relevant) / len(relevant) for q, relevant in gold.items()]
    )


def quality(answers, gold):
    return {
        "recall": float(recall(answers, gold).mean()),
        "answers_per_query": float(np.mean([len(a) for a in answers.values()])),
        "unlisted_pairs": sum(len(a - gold[q]) for q, a in answers.items()),
    }


def shortlist_gpu_time(name: str, queries: dict[str, str]) -> dict[str, float]:
    """Sum raw pass intervals by query and check that each pass has one owner."""
    names = {}
    gpu = defaultdict(float)
    for row in records(RESULTS / f"{name}.passes.jsonl.gz"):
        names.update((int(i), queries[request]) for i, request in row["new"].items())
        work = sum(row["gpu"].get(k, 0.0) for k in STRETCHES[1:])
        if row["requests"]:
            owners = {names[r[0]] for r in row["requests"]}
            assert len(owners) == 1, f"{name} has a pass shared by multiple queries"
            gpu[owners.pop()] += work
        else:
            assert work == 0, f"{name} has work outside a query"
    return gpu


def judge_outputs(candidates, gold, audit):
    """Score complete answer sets and test frozen full-scan token rates."""
    all_candidates = {
        q: set(r["vector"]) | set(r["bm25"]) for q, r in candidates.items()
    }
    results, returned = {}, {}
    for judge in ("jev", "qwen"):
        scan = audit["scans"][f"rec_{judge}"]
        rate = scan["gpu_s"] / scan["computed_tokens"]
        reference = {}
        answers = {q: set() for q in gold}
        for r in records(RESULTS / f"rec_{judge}.jsonl"):
            q, doc, score = r["query_id"], r["doc_id"], r["p_yes"]
            if doc in all_candidates[q]:
                reference[q, doc] = r["prompt_tokens"], score
            if score >= retrieved.YES:
                answers[q].add(doc)
        label = f"{judge} full scan"
        returned[label] = answers
        results[label] = quality(answers, gold) | {
            "gpu_s_per_query": scan["gpu_s"] / len(gold),
        }
        for retriever in ("bm25", "vector"):
            for k in SHORTLISTS[retriever, judge]:
                name = f"wret1_retrieved_{judge}_{retriever}_k{k}"
                label = f"{retriever} top {k} then {judge}"
                expected = {q: r[retriever][:k] for q, r in candidates.items()}
                expected_pairs = {(q, d) for q, docs in expected.items() for d in docs}
                assert len(expected_pairs) == k * len(gold)
                lengths = {
                    q: sum(reference[q, d][0] for d in docs)
                    for q, docs in expected.items()
                }
                requests, seen = {}, set()
                answers = {q: set() for q in gold}
                flips = 0
                for row in records(RESULTS / f"{name}.jsonl"):
                    q, doc = row["query_id"], row["doc_id"]
                    tokens, score = reference[q, doc]
                    assert row["prompt_tokens"] == tokens and not row.get(
                        "cached_tokens"
                    )
                    requests[row["request_id"]] = q
                    seen.add((q, doc))
                    yes = row["p_yes"] >= retrieved.YES
                    flips += (score >= retrieved.YES) != yes
                    if yes:
                        answers[q].add(doc)
                assert len(requests) == len(seen) and seen == expected_pairs
                measured = shortlist_gpu_time(name, requests)
                assert lengths.keys() == measured.keys() == gold.keys()
                actual = sum(measured.values())
                absolute = [abs(rate * lengths[q] / measured[q] - 1) for q in measured]
                source = {q: set(docs) for q, docs in expected.items()}
                returned[label] = answers
                results[label] = quality(answers, gold) | {
                    "run": name,
                    "judged_pairs": len(seen),
                    "threshold_flips": flips,
                    "candidate_recall": float(recall(source, gold).mean()),
                    "mean_prompt_tokens": sum(lengths.values()) / len(seen),
                    "gpu_s_per_query": actual / len(gold),
                    "predicted_gpu_s_per_query": rate
                    * sum(lengths.values())
                    / len(gold),
                    "signed_total_error": rate * sum(lengths.values()) / actual - 1,
                    "median_absolute_relative_error": float(np.median(absolute)),
                    "p95_absolute_relative_error": float(np.quantile(absolute, 0.95)),
                }
    return results, returned


def agent_outputs(gold, audit, calibration):
    configs = {
        "Shell": [("rec", "search", r) for r in (1, 2, 3)],
        **{
            label: [("wa", stage, r) for r in (1, 2, 3)]
            for label, stage in INDEXED.items()
        },
        "Reranked Vector": [("wrr", "search_vector_jev", r) for r in (1, 2, 3)],
        "LoRA control": [("wrr", "search_vector_lora", None)],
    }
    results, returned = {}, {}
    for label, configs_for_label in configs.items():
        results[label], returned[label] = [], []
        for prefix, stage, repeat in configs_for_label:
            run = f"{prefix}_r{repeat}" if repeat else f"{prefix}_ctl"
            name = f"{run}_{stage}"
            print(f"Reading {name}", flush=True)
            rows = data.read_rows(RESULTS / f"{name}_on.jsonl")
            answers = {r["query_id"]: set(r["matches"]) for r in rows}
            assert len(rows) == len(gold) and answers.keys() == gold.keys()
            cost_model = {}
            if label == "Shell":
                gpu = audit["agents"][name]["gpu_s_per_query"]
                cost_model = {
                    model: sources["shell g"]
                    for model, sources in calibration["runs"][f"{name}_on"].items()
                }
            elif label in INDEXED:
                trace = combined_check.modes(run, stage)["on"]
                measured = combined_check.measured(trace)
                assert np.isclose(measured.sum(), trace["work"].sum())
                gpu = float(trace["work"].sum()) / len(rows)
                for model, terms in calibration["writing_terms_s"].items():
                    rate = calibration["g_s_per_token"][model]["search"]
                    predicted = combined_check.charges(trace, terms, rate)
                    cost_model[model] = combined_check.errors(
                        trace, predicted, measured
                    )
            else:
                gpu = reranked.gpu(name)["on"]["gpu_s"] / len(rows)
            results[label].append(
                quality(answers, gold)
                | {
                    "run": name,
                    "gpu_s_per_query": gpu,
                    "ends": dict(Counter(r["end"] for r in rows)),
                    "frozen_models": cost_model,
                }
            )
            returned[label].append(answers)
    return results, returned


def compare(judged, agents, candidates, gold):
    by_query = {label: recall(out, gold) for label, out in judged.items()}
    for label, repeats in agents.items():
        by_query[label] = np.mean([recall(out, gold) for out in repeats], axis=0)
    differences = {
        f"{left} minus {right}": retrieved.paired(by_query[left] - by_query[right])
        for left, right in (
            ("vector top 50 then jev", "Vector"),
            ("vector top 100 then jev", "Reranked Vector"),
            ("vector top 500 then jev", "jev full scan"),
            ("vector top 500 then qwen", "qwen full scan"),
            ("Reranked Vector", "LoRA control"),
        )
    }
    first = {label: recall(repeats[0], gold) for label, repeats in agents.items()}
    differences["first runs: Reranked Vector minus Vector"] = retrieved.paired(
        first["Reranked Vector"] - first["Vector"]
    )
    pipeline = judged["vector top 50 then jev"]
    initial = {q: set(r["vector"][:50]) for q, r in candidates.items()}
    overlaps = []
    for answers in agents["Vector"]:
        counts = Counter()
        for q, relevant in gold.items():
            agent_only = (answers[q] - pipeline[q]) & relevant
            counts["agent_only_listed"] += len(agent_only)
            counts["pipeline_only_listed"] += len((pipeline[q] - answers[q]) & relevant)
            counts["agent_only_outside_shortlist"] += len(agent_only - initial[q])
        overlaps.append(dict(counts))
    return differences, overlaps


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    candidates = {
        row["query_id"]: row for row in records(RESULTS / "wret1_retrieve.jsonl")
    }
    evaluation = {
        row["query_id"]
        for row in records(Path("data/collection/queries.jsonl"))
        if row["split"] == "eval"
    }
    assert len(evaluation) == 100 and evaluation == candidates.keys()
    listed = {
        row["query_id"]: set(row["gold"])
        for row in data.read_rows(CRUMB / "queries.jsonl")
    }
    gold = {q: listed[q] for q in sorted(evaluation)}
    analysis = Path("docs/analysis")
    audit = json.loads((analysis / "paper-audit.json").read_text())
    calibration = json.loads((analysis / "2026-12-03-combined-check.json").read_text())
    judges, judged_answers = judge_outputs(candidates, gold, audit)
    agents, agent_answers = agent_outputs(gold, audit, calibration)
    differences, overlaps = compare(judged_answers, agent_answers, candidates, gold)
    retrieval = data.read_rows(RESULTS / "wret1_retrieve.runs.jsonl")
    assert len(retrieval) == 1 and retrieval[0]["queries"] == len(gold)
    result = {
        "queries": len(gold),
        "judges": judges,
        "agents": agents,
        "paired_differences": differences,
        "vector_50_overlap_by_repeat": overlaps,
        "retrieval": retrieval[0],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
