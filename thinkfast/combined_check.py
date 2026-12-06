"""Test the paper's combined agent cost equation on runs it was not fitted on.

python -m thinkfast.combined_check --output docs/analysis/2026-12-03-combined-check.json

Each pass's GPU time is predicted from its rows: a row writing a token costs
f/n + a + c*K (n rows in its pass, K tokens of context), a row reading input g per
token. The writing terms come from decode-only passes of the shell's repeat 1 with
reasoning; g is what that run's GPU time leaves after them, per computed input token.
A query's measured time is exact at admission 1, where every pass serves one query.
Elsewhere breakdown.split shares each pass's measured time among its rows; its terms
are Equation 3's, so per-query error there is agreement with that split, not a test.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from thinkfast import breakdown, data
from thinkfast.run import RESULTS

CALIBRATION = ("rec_r1", "search")
HELD_OUT = [
    *((f"rec_r{r}", s) for r in (1, 2, 3) for s in breakdown.SETUPS),
    ("match_c1", "search_bm25"),
    ("match_c32", "search_bm25"),
]


def modes(run: str, setup: str) -> dict[str, dict]:
    """One server's passes and rows, split by thinking mode."""
    passes, rows, names = breakdown.load(RESULTS / f"{run}_{setup}.passes.jsonl.gz")
    work = passes["gpu"][:, 1:].sum(axis=1)
    found = {}
    for thinking in breakdown.THINKING:
        steps = data.read_rows(RESULTS / f"{run}_{setup}_{thinking}.steps.jsonl")
        if not steps:
            continue
        query = {s["request_id"]: s["query_id"] for s in steps}
        ids = {q: i for i, q in enumerate(dict.fromkeys(query.values()))}
        of_number = np.array(
            [ids.get(query.get(names[n]), -1) for n in range(len(names))]
        )
        of_query = of_number[rows["number"]]
        keep = of_query >= 0
        used = np.bincount(rows["of_pass"][keep], minlength=len(work)) > 0
        others = np.bincount(rows["of_pass"][~keep], minlength=len(work))
        assert not others[used].any(), "thinking modes share a pass"
        found[thinking] = {
            "work": work[used],
            "of_pass": (np.cumsum(used) - 1)[rows["of_pass"][keep]],
            "writing": rows["written"][keep] > 0,
            "tokens": rows["tokens"][keep],
            "context": rows["start"][keep],
            "query": of_query[keep],
        }
    return found


def decode_only(r: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Passes in which every row writes: their seconds, writers and summed context."""
    count = len(r["work"])
    rows = np.bincount(r["of_pass"], minlength=count)
    writers = np.bincount(r["of_pass"], r["writing"], count)
    context = np.bincount(r["of_pass"], r["writing"] * r["context"], count)
    only = (rows > 0) & (writers == rows)
    return r["work"][only], writers[only], context[only]


def fits(r: dict) -> dict[str, tuple[float, float, float]]:
    """Writing terms (fixed per pass, per writer, per context token) of each model."""
    work, writers, context = decode_only(r)
    f, a = np.linalg.lstsq(np.column_stack([np.ones_like(work), writers]), work)[0]
    return {
        "equation 3": tuple(breakdown.writing_cost(work, writers, context)),
        "fixed and writers": (f, a, 0.0),
        "per decode row": (0.0, work.sum() / writers.sum(), 0.0),
    }


def charges(r: dict, writing: tuple[float, float, float], g: float) -> np.ndarray:
    """Each row's predicted seconds."""
    f, a, c = writing
    n = np.bincount(r["of_pass"])[r["of_pass"]]
    return np.where(r["writing"], f / n + a + c * r["context"], g * r["tokens"])


def leftover(r: dict, writing: tuple[float, float, float]) -> float:
    """Seconds per computed input token that the writing terms leave unexplained."""
    read = (r["tokens"] * ~r["writing"]).sum()
    return (r["work"].sum() - charges(r, writing, 0.0).sum()) / read


def measured(r: dict) -> np.ndarray:
    """Each row's share of its pass's measured seconds."""
    cost = breakdown.writing_cost(*decode_only(r))
    shared, own = breakdown.split(
        r["work"], r["of_pass"], r["writing"], r["tokens"], r["context"], cost
    )
    return shared + own


def errors(r: dict, predicted: np.ndarray, truth: np.ndarray) -> dict:
    count, work = len(r["work"]), r["work"]
    per_pass = np.bincount(r["of_pass"], predicted, count)
    reads = np.bincount(r["of_pass"], ~r["writing"], count) > 0
    writes = np.bincount(r["of_pass"], r["writing"], count) > 0
    kinds = {
        "decode": writes & ~reads,
        "prefill": reads & ~writes,
        "mixed": reads & writes,
    }
    busy = work > 0
    off = abs(per_pass - work)[busy] / work[busy]
    want, got = np.bincount(r["query"], truth), np.bincount(r["query"], predicted)
    return {
        "queries": len(want),
        "measured_s_per_query": work.sum() / len(want),
        "total_error": per_pass.sum() / work.sum() - 1,
        "query_mean_absolute_s": float(np.mean(abs(got - want))),
        "query_absolute_share": float(abs(got - want).sum() / want.sum()),
        "query_median_absolute_share": float(np.median(abs(got - want) / want)),
        "query_largest_absolute_share": float(np.max(abs(got - want) / want)),
        **{
            f"{kind}_pass_median_absolute_share": float(np.median(off[passes[busy]]))
            if passes[busy].any()
            else None
            for kind, passes in kinds.items()
        },
        **{
            f"{kind}_share_of_time": float(work[passes].sum() / work.sum())
            for kind, passes in kinds.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    loaded = {}
    for run, setup in HELD_OUT:
        print(f"Reading {run}_{setup}", flush=True)
        loaded[run, setup] = modes(run, setup)
    calibration = loaded[CALIBRATION]["on"]
    models = fits(calibration)
    g = {
        model: {s: leftover(loaded["rec_r1", s]["on"], w) for s in breakdown.SETUPS}
        for model, w in models.items()
    }
    result = {"writing_terms_s": models, "g_s_per_token": g, "runs": {}}
    for (run, setup), both in loaded.items():
        for thinking, r in both.items():
            truth = measured(r)
            assert np.isclose(truth.sum(), r["work"].sum())
            result["runs"][f"{run}_{setup}_{thinking}"] = {
                model: {
                    source: errors(r, charges(r, w, g[model][s]), truth)
                    for source, s in (("shell g", "search"), ("setup g", setup))
                }
                for model, w in models.items()
            }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    header = f"{'run':34s} {'model':18s} {'GPU-s/q':>8s} {'total':>7s} {'query |err|':>11s} {'median':>7s} {'largest':>8s}"
    print(header)
    for name, models_out in result["runs"].items():
        for model, by_source in models_out.items():
            e = by_source["setup g"]
            print(
                f"{name:34s} {model:18s} {e['measured_s_per_query']:8.2f} "
                f"{100 * e['total_error']:+6.1f}% {100 * e['query_absolute_share']:10.1f}% "
                f"{100 * e['query_median_absolute_share']:6.1f}% {100 * e['query_largest_absolute_share']:7.1f}%"
            )


if __name__ == "__main__":
    main()
