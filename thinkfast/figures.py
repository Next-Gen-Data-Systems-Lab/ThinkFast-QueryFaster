"""Figures drawn from the breakdown tables (docs/analysis/2026-11-28-breakdown-tables.md).

python -m thinkfast.figures --tables docs/analysis/2026-11-28-breakdown-tables.md \
    --scan-figure docs/figures/scan.svg
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from thinkfast import roofline


def section(text: str, title: str) -> list[dict[str, str]]:
    """The rows of the first markdown table under the heading `## title`."""
    lines = text.split(f"## {title}\n", 1)[1].split("\n## ", 1)[0].splitlines()
    table = [line for line in lines if line.startswith("|")]
    header = [cell.strip() for cell in table[0].strip("|").split("|")]
    return [
        dict(zip(header, (c.strip() for c in row.strip("|").split("|")), strict=True))
        for row in table[2:]
    ]


def number(cell: str) -> float:
    return float(cell.split()[0].replace(",", ""))


def scan_figure(tables: str, path: Path) -> dict[str, float]:
    """GPU microseconds per read token for each scan, against the arithmetic floor."""
    runs = {row["Run"]: row for row in section(tables, "Agent against scan")}
    per_token = {
        name: 1e6
        * number(runs[run]["GPU-s per query, as run"])
        / number(runs[run]["Tokens computed per query"])
        for name, run in (("JEV-9B scan", "rec_jev"), ("Zero-shot scan", "rec_qwen"))
    }
    per_token["Arithmetic floor"] = 1e6 * roofline.READ_FLOPS / roofline.PEAK
    fig, ax = plt.subplots(figsize=(7, 3.2))
    names = list(per_token)
    bars = ax.barh(names, per_token.values(), color=["#2f6b4f", "#7fb08f", "#9db4c0"])
    ax.bar_label(bars, labels=[f"{v:.1f} µs" for v in per_token.values()], padding=4)
    ax.invert_yaxis()
    ax.set_xlim(0, 36)
    ax.set_xlabel("GPU time per read token (µs)")
    ax.set_title(
        "The scan runs at about half the GPU's peak arithmetic", loc="left", fontsize=12
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    return per_token


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tables", type=Path, required=True)
    parser.add_argument("--scan-figure", type=Path, required=True)
    args = parser.parse_args()
    per_token = scan_figure(args.tables.read_text(), args.scan_figure)
    floor = per_token["Arithmetic floor"]
    for name, value in per_token.items():
        print(f"{name}: {value:.2f} µs per token, {100 * floor / value:.0f}% of peak")


if __name__ == "__main__":
    main()
