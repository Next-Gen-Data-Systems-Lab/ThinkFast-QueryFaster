"""Generate the report's vector figures and cache summary from local experiments.

Run: python -m thinkfast.paper_figures
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from thinkfast.breakdown import STRETCHES
from thinkfast.paper_audit import RESULTS, records
from thinkfast.precision import mean_precision

OUTPUT = Path("paper/figures")
BLUE, ORANGE, GREEN, PURPLE = "#23658a", "#bd5520", "#34866a", "#846397"


def save(fig, name):
    fig.savefig(OUTPUT / (name + ".pdf"))
    plt.close(fig)


AGENTS = {"Shell": BLUE, "BM25": ORANGE, "Vector": GREEN, "Both": PURPLE}
GROUPED = "Grouped JEV scan (estimate)"
GPU = {
    "Writing reasoning (decode)": ("reasoning",),
    "Writing the action (decode)": ("action",),
    "Reading input (prefill)": (
        "instructions",
        "earlier conversation",
        "own last reply",
        "tool output",
    ),
}


def number(v, unit=""):
    digits = 0 if v >= 100 else 1 if v >= 1 else 2
    return f"{v:,.{digits}f}{unit}"


def bars(ax, labels, values, colors, unit=""):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, color=colors, height=0.62)
    for yi, v in zip(y, values):
        ax.text(v, yi, f" {number(v, unit)}", va="center")
    ax.set(yticks=y, yticklabels=labels, xlim=(0, max(values) * 1.3), xticks=[])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def agent_means(comparison):
    fig, axes = plt.subplots(2, 1, figsize=(3.35, 2.6), layout="constrained")
    for ax, key, scale, unit, title in (
        (axes[0], "gpu_s_per_query", 1, "", "(a) GPU-seconds per query"),
        (axes[1], "recall", 100, "%", "(b) Recall"),
    ):
        values = [scale * comparison["agents"][a][0][key] for a in AGENTS]
        bars(ax, list(AGENTS), values, list(AGENTS.values()), unit)
        ax.set_title(title, loc="left")
    save(fig, "agent-means")


ACTIVITY_COLORS = {
    "Writing reasoning (decode)": BLUE,
    "Writing the action (decode)": "#7fb0cc",
    "Reading input (prefill)": GREEN,
    "Other": "#c9ced2",
}


def engine_time(profile):
    fig, ax = plt.subplots(figsize=(3.35, 1.9), layout="constrained")
    parts = GPU | {"Other": ("discarded reply", "after the last token")}
    y = np.arange(len(AGENTS))[::-1]
    top = 0
    for yi, agent in zip(y, AGENTS):
        gpu = profile[agent][0]["gpu_s"]
        widths = {n: sum(gpu[k] for k in ks) for n, ks in parts.items()}
        total = sum(widths.values())
        left = 0
        for name, width in widths.items():
            ax.barh(yi, width, left=left, color=ACTIVITY_COLORS[name], height=0.6)
            if width > 0.1 * total:
                ax.text(
                    left + width / 2,
                    yi,
                    number(width),
                    ha="center",
                    va="center",
                    fontsize=7,
                    color="white",
                )
            left += width
        ax.text(total, yi, f" {number(total)}", va="center", fontsize=7)
        top = max(top, total)
    ax.set(
        yticks=y,
        yticklabels=list(AGENTS),
        xlim=(0, top * 1.15),
        xticks=[],
        xlabel="GPU-seconds per search",
    )
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.legend(
        handles=[Patch(color=c, label=n) for n, c in ACTIVITY_COLORS.items()],
        frameon=False,
        loc="outside lower center",
        ncols=2,
        fontsize=7,
    )
    save(fig, "engine-time")


def search_tradeoff(comparison, cache, precision):
    fig, axes = plt.subplots(
        1, 3, figsize=(7.0, 2.1), sharey=True, layout="constrained"
    )
    judges, agents, n = (
        comparison["judges"],
        comparison["agents"],
        comparison["queries"],
    )
    runs = {"JEV scan": judges["jev full scan"], "Qwen scan": judges["qwen full scan"]}
    runs |= {f"{a} agent": agents[a][0] for a in AGENTS}
    saving = (
        cache["cache1_jevcache_g100_1"]["gpu_s"] / cache["cache1_jevcache_g1_1"]["gpu_s"]
    )
    names = ["JEV scan", GROUPED, *list(runs)[1:]]
    colors = ["#404850"] * 3 + list(AGENTS.values())
    for ax, unit, label, value in (
        (axes[0], "", "Total GPU-seconds", lambda p: n * runs[p]["gpu_s_per_query"]),
        (axes[1], "%", "Recall", lambda p: 100 * runs[p]["recall"]),
        (axes[2], "%", "Precision", precision.get),
    ):
        values = [value(p) for p in runs]
        grouped = values[0] * (saving if ax is axes[0] else 1)
        bars(ax, names, [values[0], grouped, *values[1:]], colors, unit)
        ax.patches[1].set(facecolor="white", edgecolor=colors[1], hatch="////")
        ax.set(xlabel=label)
    save(fig, "search-tradeoff")


def cache_runs():
    comparison = {}
    baseline = {
        (r["query_id"], r["doc_id"]): r["p_yes"]
        for r in records(RESULTS / "cache1_jevcache_g1_1.jsonl")
    }
    prefixes = (
        "cache1_jevcache_",
        "flight1_jevcache_flight_",
        "flight2_jevcache_flight64_",
    )
    for prefix in prefixes:
        for path in sorted(RESULTS.glob(f"{prefix}*.passes.jsonl.gz")):
            name = path.name.removesuffix(".passes.jsonl.gz")
            rows = {
                (r["query_id"], r["doc_id"]): r["p_yes"]
                for r in records(RESULTS / f"{name}.jsonl")
            }
            assert len(rows) == 100_000
            assert rows.keys() == baseline.keys()
            differences = [abs(score - baseline[pair]) for pair, score in rows.items()]
            totals = list(records(RESULTS / f"{name}.runs.jsonl"))
            pairs = sum(r["pairs"] for r in totals)
            prompt = sum(r["prompt_tokens_total"] for r in totals)
            cached = sum(r["prefix_cache_hits_total"] for r in totals)
            queries = {q for row in totals for q in row["query_ids"]}
            assert pairs == len(rows) and len(queries) == 100
            assert all(row["articles"] == 1_000 for row in totals)
            passes = tokens = requests = 0
            gpu_s = 0.0
            for step in records(path):
                if step["requests"]:
                    passes += 1
                    tokens += sum(r[1] for r in step["requests"])
                    requests += len(step["requests"])
                gpu_s += sum(step["gpu"].get(k, 0) for k in STRETCHES[1:])
            assert tokens == prompt - cached
            comparison[name] = {
                "group": totals[0]["group"],
                "concurrency": totals[0]["concurrency"],
                "pairs": pairs,
                "gpu_s": gpu_s,
                "timed_groups_s": sum(r["seconds"] for r in totals),
                "cache_hit_pct": 100 * cached / prompt,
                "computed_tokens": tokens,
                "passes": passes,
                "tokens_per_pass": tokens / passes,
                "requests_per_pass": requests / passes,
                "gpu_us_per_computed_token": 1e6 * gpu_s / tokens,
                "mean_abs_score_change_vs_g1_r1": float(np.mean(differences)),
                "max_abs_score_change_vs_g1_r1": max(differences),
                "threshold_flips_vs_g1_r1": sum(
                    (p >= 0.5) != (baseline[pair] >= 0.5) for pair, p in rows.items()
                ),
            }
    return comparison


def cache_cost(comparison):
    fig, ax = plt.subplots(figsize=(3.35, 1.3), layout="constrained")
    groups = (1, 10, 100)
    runs = [
        [
            r
            for name, r in comparison.items()
            if name.startswith("cache1_") and name.endswith("_1") and r["group"] == g
        ]
        for g in groups
    ]
    labels = [
        f"Groups of {g} ({rs[0]['computed_tokens'] / 1e6:.1f}M tokens)"
        for g, rs in zip(groups, runs)
    ]
    bars(ax, labels, [rs[0]["gpu_s"] for rs in runs], BLUE)
    ax.set(xlabel="JEV GPU-seconds")
    save(fig, "scan-prefix-cache")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full-runs-only",
        action="store_true",
        help="skip regenerating the cache figure and data",
    )
    args = parser.parse_args()
    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": "#e4e7e9",
            "grid.linewidth": 0.6,
            "pdf.fonttype": 42,
        }
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    comparison = json.loads((OUTPUT / "search-comparison.json").read_text())
    agent_means(comparison)
    engine_time(json.loads((OUTPUT / "agent-profile.json").read_text()))
    summary = OUTPUT / "cache-summary.json"
    if not args.full_runs_only:
        cache = cache_runs()
        cache_cost(cache)
        summary.write_text(json.dumps(cache, indent=2) + "\n")
    search_tradeoff(comparison, json.loads(summary.read_text()), mean_precision())


if __name__ == "__main__":
    main()
