"""Recompute the report's pass-count and cache-transfer comparisons.

Run: python -m thinkfast.cost_checks --output paper/figures/cost-checks.json
The cache summary comes from python -m thinkfast.paper_figures.
"""

import argparse
import json
from pathlib import Path

from thinkfast.breakdown import STRETCHES
from thinkfast.paper_audit import RESULTS, records

BM25_RUNS = (
    "match_c1_search_bm25",
    "rec_r1_search_bm25",
    "rec_r2_search_bm25",
    "rec_r3_search_bm25",
    "match_c32_search_bm25",
)


def decode_totals(name):
    """Sum measured work over decode-only passes serving reasoning-enabled requests."""
    wanted = {r["request_id"] for r in records(RESULTS / f"{name}_on.steps.jsonl")}
    selected = {}
    passes = writers = context = 0
    seconds = 0.0
    for p in records(RESULTS / f"{name}.passes.jsonl.gz"):
        selected.update((int(k), v in wanted) for k, v in p["new"].items())
        rows = p["requests"]
        if not rows or rows[0][3] == 0 or not selected[rows[0][0]]:
            continue
        if any(r[3] == 0 for r in rows):
            continue
        assert all(selected[r[0]] for r in rows)
        passes += 1
        writers += len(rows)
        context += sum(row[2] for row in rows)
        seconds += sum(p["gpu"].get(k, 0) for k in STRETCHES[1:])
    return {
        "passes": passes,
        "writer_rows": writers,
        "context_tokens": context,
        "gpu_s": seconds,
    }


def cache_predictions(cache, scan):
    """Transfer a scan fit and an ungrouped cost per token to grouped scans."""
    fixed, slope = scan["calibrated_intercept_s_and_s_per_token"]
    baseline = cache["cache1_jevcache_g1_1"]
    rate = baseline["gpu_s"] / baseline["computed_tokens"]
    result = {}
    for name, row in cache.items():
        tokens = row["computed_tokens"]
        passes = round(tokens / row["tokens_per_pass"])
        result[name] = {
            "group": row["group"],
            "repeat": row["repeat"],
            "measured_gpu_s": row["gpu_s"],
            "passes": passes,
            "computed_tokens": tokens,
            "predicted_gpu_s_ungrouped_token_rate": rate * tokens,
            "predicted_gpu_s_full_scan_affine": fixed * passes + slope * tokens,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(Path("docs/analysis/paper-audit.json").read_text())
    cache = json.loads(Path("paper/figures/cache-summary.json").read_text())
    result = {
        "bm25_decode": {name: decode_totals(name) for name in BM25_RUNS},
        "cache_transfer": cache_predictions(cache, audit["scans"]["rec_jev"]),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
