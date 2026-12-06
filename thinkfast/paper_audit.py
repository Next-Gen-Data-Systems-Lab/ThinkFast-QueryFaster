"""Recompute paper evidence and test frozen models against raw GPU pass durations.

Run: python -m thinkfast.paper_audit --output docs/analysis/paper-audit.json
This reads local artifacts only; it never starts a model or submits a job.
"""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

from thinkfast.breakdown import SETUPS, STRETCHES

RESULTS = Path("results")


def records(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as source:
        for line in source:
            yield json.loads(line)


def agent(name):
    steps = {s["request_id"]: s for s in records(RESULTS / f"{name}_on.steps.jsonl")}
    answers = list(records(RESULTS / f"{name}_on.jsonl"))
    numbers, x, y = {}, [], []
    gpu, read, written, selected, mixed = 0.0, 0, 0, 0, 0
    stage_counts = Counter()
    for p in records(RESULTS / f"{name}.passes.jsonl.gz"):
        numbers.update((int(k), v in steps) for k, v in p["new"].items())
        rows = p["requests"]
        if not rows or not any(numbers[r[0]] for r in rows):
            continue
        assert all(numbers[r[0]] for r in rows), "thinking modes share a pass"
        work = sum(p["gpu"].get(k, 0) for k in STRETCHES[1:])
        gpu += work
        selected += 1
        for k in STRETCHES[1:]:
            stage_counts[k] += p["gpu"].get(k, 0)
        read += sum(r[1] for r in rows if r[3] == 0)
        written += sum(r[1] for r in rows if r[3] > 0)
        if all(r[3] > 0 for r in rows):
            x.append((1, len(rows), sum(r[2] for r in rows) / 1000))
            y.append(work)
        else:
            mixed += 1
    assert read == sum(s["prompt_tokens"] - s["cached_tokens"] for s in steps.values())
    # Writer rows include the extra pass after a reply and exclude the token
    # sampled by its last prefill pass; retain this distinction in the report.
    summary = {
        "queries": len(answers),
        "requests": len(steps),
        "passes": selected,
        "gpu_s_per_query": gpu / len(answers),
        "computed_input_tokens": read,
        "writer_rows": written,
        "mixed_or_prefill_passes": mixed,
        "completion_tokens": sum(s["completion_tokens"] for s in steps.values()),
        "prompt_tokens": sum(s["prompt_tokens"] for s in steps.values()),
        "cached_tokens": sum(s["cached_tokens"] for s in steps.values()),
        "mean_latency_s": np.mean([a["seconds"] for a in answers]),
        "ends": dict(Counter(a["end"] for a in answers)),
        "preemptions": sum(
            r.get("num_preemptions_total", 0)
            for r in records(RESULTS / f"{name}_on.runs.jsonl")
        ),
    }
    return summary, np.array(x), np.array(y)


def prediction(x, y, coefficients):
    predicted = x @ coefficients
    return {
        "median_absolute_percentage_error": float(np.median(abs(predicted - y) / y)),
        "total_relative_error": float(predicted.sum() / y.sum() - 1),
        "passes": len(y),
    }


def scan(name):
    x, y, cached = [], [], 0
    for r in records(RESULTS / f"{name}.runs.jsonl"):
        cached += r.get("prefix_cache_hits_total", 0)
    for p in records(RESULTS / f"{name}.passes.jsonl.gz"):
        if p["requests"]:
            x.append((1, sum(r[1] for r in p["requests"])))
            y.append(sum(p["gpu"].get(k, 0) for k in STRETCHES[1:]))
    x, y = np.array(x), np.array(y)
    result = {
        "gpu_s": float(y.sum()),
        "passes": len(y),
        "computed_tokens": int(x[:, 1].sum()),
        "cached_tokens": cached,
    }
    if name in ("rec_jev", "rec_qwen"):
        # Each scan serves queries sequentially. Request ids identify the
        # first 50 complete queries, so calibration and test never share a pass.
        order = [r["query_id"] for r in records(RESULTS / f"{name}.runs.jsonl")]
        calibration = set(order[:50])
        ids = {
            r["request_id"]
            for r in records(RESULTS / f"{name}.jsonl")
            if r["query_id"] in calibration
        }
        numbers, groups = {}, []
        for p in records(RESULTS / f"{name}.passes.jsonl.gz"):
            numbers.update((int(k), v in ids) for k, v in p["new"].items())
            if p["requests"]:
                labels = {numbers[r[0]] for r in p["requests"]}
                assert len(labels) == 1, "scan calibration and test share a pass"
                groups.append(labels.pop())
        train = np.array(groups) & (x[:, 1] >= 2049)
        test = ~np.array(groups)
        coef = np.linalg.lstsq(x[train], y[train], rcond=None)[0]
        result["calibrated_intercept_s_and_s_per_token"] = coef.tolist()
        result["heldout_all_pass_sizes"] = prediction(x[test], y[test], coef)
        result["heldout_large_passes"] = prediction(
            x[test & (x[:, 1] >= 2049)], y[test & (x[:, 1] >= 2049)], coef
        )
        rate = y[train].sum() / x[train, 1].sum()
        result["token_only_heldout"] = prediction(x[test, 1:2], y[test], [rate])
    return result


def quality():
    gold = {
        q["query_id"]: set(q["gold"]) for q in records(Path("data/crumb/queries.jsonl"))
    }
    output = {}
    for setup in SETUPS:
        per_query = {}
        repeats = []
        for repeat in range(1, 4):
            rows = list(records(RESULTS / f"rec_r{repeat}_{setup}_on.jsonl"))
            recalls = []
            for row in rows:
                q = row["query_id"]
                value = len(set(row["matches"]) & gold[q]) / len(gold[q])
                per_query.setdefault(q, []).append(value)
                recalls.append(value)
            repeats.append(float(np.mean(recalls)))
        values = np.array([np.mean(v) for v in per_query.values()])
        draws = (
            np.random.default_rng(0).choice(values, (10000, len(values))).mean(axis=1)
        )
        output[setup] = {
            "recall_by_repeat": repeats,
            "macro_recall": float(values.mean()),
            "query_bootstrap_95": np.quantile(draws, [0.025, 0.975]).tolist(),
        }
    return output


def inventory():
    found = []
    for path in sorted(RESULTS.glob("*.settings.jsonl")):
        settings = list(records(path))
        name = path.name.removesuffix(".settings.jsonl")
        stage = name.removesuffix("_on").removesuffix("_off")
        traces = [
            str(p)
            for base in dict.fromkeys((name, stage))
            for suffix in (".passes.jsonl.gz", ".passes.jsonl")
            if (p := RESULTS / (base + suffix)).exists()
        ]
        found.append(
            {
                "file": str(path),
                "settings_records": len(settings),
                "args": [s["args"] for s in settings],
                "collection_hashes": sorted({s["collection_sha256"] for s in settings}),
                "pass_traces": traces,
            }
        )
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = {
        "inventory": inventory(),
        "agents": {},
        "scans": {},
        "frozen_decode_tests": {},
    }
    collection = Path("data/collection/docs.parquet")
    output["local_collection_sha256"] = hashlib.sha256(
        collection.read_bytes()
    ).hexdigest()
    queries = list(records(Path("data/collection/queries.jsonl")))
    output["query_splits"] = dict(Counter(q["split"] for q in queries))
    splits = {
        k: {q["query_id"] for q in queries if q["split"] == k} for k in ("dev", "eval")
    }
    assert not splits["dev"] & splits["eval"]
    arrays = {}
    names = [f"rec_r{r}_{setup}" for r in range(1, 4) for setup in SETUPS]
    names += ["match_c1_search_bm25", "match_c32_search_bm25"]
    for name in names:
        print(f"Reading {name}", flush=True)
        summary, x, y = agent(name)
        output["agents"][name] = summary
        arrays[name] = (x, y)
    calibration = "rec_r1_search"
    tx, ty = arrays[calibration]
    coefficients = np.linalg.lstsq(tx, ty, rcond=None)[0]
    output["decode_calibration"] = {
        "run": calibration,
        "coefficients_s_for_1_n_context_in_1000_tokens": coefficients.tolist(),
    }
    for name, (x, y) in arrays.items():
        output["frozen_decode_tests"][name] = prediction(x, y, coefficients)
        # A decode-token-only baseline is the same as time proportional to n.
        rate = ty.sum() / tx[:, 1].sum()
        output["frozen_decode_tests"][name]["token_only"] = prediction(
            x[:, 1:2], y, [rate]
        )
    for name in ["rec_jev", "rec_qwen", "match_c1_jev", "match_c12_jev"] + [
        f"cache1_jevcache_g{g}_{r}" for g in (1, 10, 100) for r in (1, 2)
    ]:
        print(f"Reading {name}", flush=True)
        output["scans"][name] = scan(name)
    output["quality"] = quality()
    output["embedding"] = list(records(RESULTS / "emb1_embed.jsonl"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(f"Wrote {args.output}", flush=True)


if __name__ == "__main__":
    main()
