from pathlib import Path

import numpy as np

from findall import analysis, costs, rows
from findall.config import Config
from findall.data import Corpus, Query, corpus_mask
from findall.judge import DecisionCache

WARM_UP_S = 60
STOPS = ("self_stop", "last_mark", "harness_end")
NO_WORSE_MARGIN = 0.10
ALPHA = 0.05


def uncached_tokens(steps: list[dict]) -> np.ndarray:
    return np.array([step["prompt_tokens"] - step["cached_tokens"] for step in steps])


def structural_tokens(steps: list[dict]) -> np.ndarray:
    """Tokens new to the prompt at each step, as an ideal prefix cache would see them."""
    new = [steps[0]["prompt_tokens"]]
    for previous, step in zip(steps, steps[1:], strict=False):
        carried = (
            steps[0]["prompt_tokens"]
            if step["compacted"]
            else (previous["prompt_tokens"] + previous["completion_tokens"])
        )
        new.append(max(step["prompt_tokens"] - carried, 0))
    return np.array(new)


def _modelled(
    steps: list[dict], tokens: np.ndarray, prefill_s: float, decode_s: float
) -> np.ndarray:
    decoded = np.array([step["completion_tokens"] for step in steps])
    tool_s = np.array([step["tool_s"] for step in steps])
    return costs.step_cost_s(tokens, decoded, tool_s, prefill_s, decode_s)


def step_costs(
    all_steps: list[dict], config: Config, slots: int
) -> dict[str, dict[str, np.ndarray]]:
    """Per run_key, the GPU-seconds of each step in every regime the run supports."""
    report = config.report
    by_run: dict[str, list[dict]] = {}
    for step in sorted(all_steps, key=lambda step: (step["run_key"], step["step"])):
        by_run.setdefault(step["run_key"], []).append(step)
    if slots == 1:
        measured = {
            key: np.array([step["t_end"] - step["t_start"] for step in steps])
            for key, steps in by_run.items()
        }
        return {key: {"lone": cost} for key, cost in measured.items()}

    weights = {
        key: _modelled(
            steps,
            uncached_tokens(steps),
            report.workload_prefill_s_per_token,
            report.workload_decode_s_per_token,
        )
        for key, steps in by_run.items()
    }
    steady_from = min(step["t_start"] for step in all_steps) + WARM_UP_S
    loop_end = max(step["t_end"] for step in all_steps)
    steady_weight = sum(
        weight
        for key, steps in by_run.items()
        for step, weight in zip(steps, weights[key], strict=True)
        if step["t_start"] >= steady_from
    )
    scale = (loop_end - steady_from) / steady_weight if steady_weight else 1.0
    return {
        key: {
            "workload": weights[key] * scale,
            "lone": _modelled(
                steps,
                structural_tokens(steps),
                report.lone_prefill_s_per_token,
                report.lone_decode_s_per_token,
            ),
        }
        for key, steps in by_run.items()
    }


def stop_steps(summary: dict) -> dict[str, int]:
    return {
        "self_stop": summary["self_stop_step"],
        "last_mark": max(summary["self_stop_step"], summary["last_find_step"]),
        "harness_end": summary["n_steps"] - 1,
    }


def scan_counts(
    query: Query,
    corpus: Corpus,
    cache: DecisionCache,
    ranked: np.ndarray,
    corpus_size: int,
    threshold: float,
    config: Config,
) -> dict:
    """True and false positives of the full scan; the tail is sampled when not fully judged."""
    members = np.flatnonzero(corpus_mask(corpus, query, corpus_size))
    is_gold = np.array([corpus.doc_ids[i] in query.gold for i in members])
    scores = [cache.get(query.query_id, corpus.doc_ids[i]) for i in members]
    tp = sum(score >= threshold for score, gold in zip(scores, is_gold, strict=True) if gold)
    if all(score is not None for score in scores):
        fp = sum(
            score >= threshold for score, gold in zip(scores, is_gold, strict=True) if not gold
        )
        return {"tp": tp, "exact_fp": fp, "sampled_tail_fp": 0, "tail_weight": 0.0}

    top = set(ranked[: config.report.tail_top_k].tolist())
    in_sample = corpus.base_rank[members] < config.report.tail_sample_size
    exact_fp = sampled_fp = n_tail = n_sampled = 0
    for i, score, gold, sampled in zip(members, scores, is_gold, in_sample, strict=True):
        if gold:
            continue
        if i in top:
            exact_fp += score >= threshold
            continue
        n_tail += 1
        if sampled:
            n_sampled += 1
            sampled_fp += score >= threshold
    return {
        "tp": tp,
        "exact_fp": int(exact_fp),
        "sampled_tail_fp": int(sampled_fp),
        "tail_weight": n_tail / n_sampled,
    }


def cascade_recall(
    query: Query,
    corpus: Corpus,
    cache: DecisionCache,
    ranked: np.ndarray,
    depth: int,
    threshold: float,
) -> float:
    top = [corpus.doc_ids[i] for i in ranked[:depth]]
    hits = sum(
        cache.get(query.query_id, doc_id) >= threshold for doc_id in top if doc_id in query.gold
    )
    return hits / len(query.gold)


def run_rows(
    config: Config,
    run: str,
    queries: dict[str, Query],
    corpus: Corpus,
    cache: DecisionCache,
    rankings_dir: Path,
) -> list[dict]:
    """One row per (query, seed, regime) comparing the agent with the scan and the cascade."""
    report = config.report
    results_dir = Path(config.results_dir)
    summaries = rows.read(results_dir / f"{run}.jsonl")
    all_steps = rows.read(results_dir / f"{run}.steps.jsonl")
    step_cost = step_costs(all_steps, config, summaries[0]["slots"])
    steps_by_run: dict[str, list[dict]] = {}
    for step in sorted(all_steps, key=lambda step: step["step"]):
        steps_by_run.setdefault(step["run_key"], []).append(step)

    out = []
    for summary in summaries:
        query = queries[summary["query_id"]]
        size = summary["corpus_size"]
        threshold = report.thresholds[str(size)]
        ranked = np.load(rankings_dir / f"{query.query_id}.npz")[str(size)]
        scan = scan_counts(query, corpus, cache, ranked, size, threshold, config)
        scan_recall = scan["tp"] / len(query.gold)
        steps = steps_by_run[summary["run_key"]]
        for regime, per_step in step_cost[summary["run_key"]].items():
            row = {
                "run": run,
                "query_id": query.query_id,
                "seed": summary["seed"],
                "regime": regime,
                "corpus_size": size,
                "scan_recall": scan_recall,
                **{f"scan_{key}": value for key, value in scan.items()},
            }
            for stop, last_step in stop_steps(summary).items():
                upto = [step for step in steps if step["step"] <= last_step]
                found = {doc_id for step in upto for doc_id in step["found"]}
                returned = {doc_id for step in upto for doc_id in step["returned"]}
                tp = sum(doc_id in query.gold for doc_id in found)
                cost_s = float(per_step[: last_step + 1].sum())
                depth = costs.k_eq(cost_s, report.retrieval_s, report.s_doc)
                row |= {
                    f"{stop}_cost_s": cost_s,
                    f"{stop}_recall": tp / len(query.gold),
                    f"{stop}_f1": analysis.f1(tp, len(found), len(query.gold)),
                    f"{stop}_k_eq": depth,
                    f"{stop}_cascade_recall": cascade_recall(
                        query, corpus, cache, ranked, depth, threshold
                    ),
                    f"{stop}_never_returned": sum(d not in returned for d in query.gold)
                    / len(query.gold),
                    f"{stop}_returned_not_found": sum(
                        d in returned and d not in found for d in query.gold
                    )
                    / len(query.gold),
                }
            row["delta"] = row["self_stop_recall"] - costs.scan_recall_at_cost(
                scan_recall, row["self_stop_cost_s"], size, report.s_doc
            )
            out.append(row)
    return out


def per_query_mean(run_rows_: list[dict], regime: str, column: str) -> dict[str, float]:
    values: dict[str, list[float]] = {}
    for row in run_rows_:
        if row["regime"] == regime:
            values.setdefault(row["query_id"], []).append(row[column])
    return {query_id: float(np.mean(seeds)) for query_id, seeds in values.items()}


def cells(run_rows_: list[dict], config: Config) -> list[dict]:
    """Every claim cell this run supports, as per-query paired differences."""
    run = run_rows_[0]["run"]
    out = []
    for regime in sorted({row["regime"] for row in run_rows_}):

        def column(name: str, regime: str = regime) -> np.ndarray:
            means = per_query_mean(run_rows_, regime, name)
            return np.array([means[query_id] for query_id in sorted(means)])

        differences = {
            "c1_recall": column("scan_recall") - column("harness_end_recall"),
            "c2_delta": column("delta"),
            "c4_coverage": column("self_stop_never_returned")
            - column("self_stop_returned_not_found"),
        }
        for stop in STOPS[:2]:
            differences[f"c3_{stop}"] = column(f"{stop}_cascade_recall") - column(f"{stop}_recall")
        rng = np.random.default_rng(config.report.seed)
        for name, difference in differences.items():
            low, high = analysis.bootstrap_interval(difference, config.report.bootstrap_draws, rng)
            out.append(
                {
                    "cell": f"{name}:{run}:{regime}",
                    "n": len(difference),
                    "mean": float(difference.mean()),
                    "low": low,
                    "high": high,
                    "p": analysis.permutation_p(difference, config.report.permutations, rng),
                    "margin": NO_WORSE_MARGIN if name.startswith("c3") else 0.0,
                }
            )
    return out


def decide(all_cells: list[dict], primary: list[str]) -> list[dict]:
    family = [cell for cell in all_cells if cell["cell"] in primary]
    missing = set(primary) - {cell["cell"] for cell in family}
    if missing:
        raise ValueError(f"primary cells not computed: {sorted(missing)}")
    rejected = analysis.benjamini_hochberg(np.array([cell["p"] for cell in family]), ALPHA)
    return [
        {
            **cell,
            "status": analysis.status(cell["mean"], bool(is_rejected), cell["low"], cell["margin"]),
        }
        for cell, is_rejected in zip(family, rejected, strict=True)
    ]
