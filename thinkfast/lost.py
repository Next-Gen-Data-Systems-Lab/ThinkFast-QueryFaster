"""How far each listed match got with the agent, from its step log.

python -m thinkfast.lost --agents rec_r1 rec_r2 rec_r3 --scan rec_jev \
    --figure docs/figures/recall-lost.svg

A listed match falls in the first group that holds it. Recorded matches are split by
whether any text of the article body was shown to the agent before the step that recorded
it (steps are logged in the order they ran, sub-agents included). Matches not recorded are:
body text shown; only the id or title shown (a search's first lines, shell output such as
grep -l or head -1); returned by a search below the lines shown and never shown; or never
returned or shown. Body text counts as shown when the first 60 characters of one of the
article's lines appear in shell output; only lines of at least 60 characters that no other
article has are used.
"""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from thinkfast import data, score
from thinkfast.breakdown import SETUPS, THINKING
from thinkfast.run import COLLECTION, CRUMB, RESULTS
from thinkfast.search import SHOWN

ID = re.compile(r"\b[0-9a-f]{20}\b")
PROBE = 60
GROUPS = (
    "recorded after body shown",
    "recorded before any body shown",
    "body shown, not recorded",
    "only id or title shown",
    "returned, never shown",
    "never returned or shown",
)
COLORS = ("#2f6b4f", "#7fb08f", "#c8553d", "#e8a33d", "#9db4c0", "#d9d9d9")


def probes(gold: dict) -> dict[str, list[str]]:
    """Per listed match, the starts of its body lines that no other article has."""
    docs = data.load_docs(COLLECTION)
    starts = {
        doc: {line[:PROBE] for line in text.split("\n")[1:] if len(line) >= PROBE}
        for doc, text in docs.items()
    }
    count = Counter(start for found in starts.values() for start in found)
    listed = set().union(*gold.values())
    return {doc: [s for s in starts[doc] if count[s] == 1] for doc in listed}


def seen(name: str) -> dict:
    """Per query: ids returned by searches, ids shown, all shell output in order, and
    for each recorded id the number of shell outputs shown before it was recorded."""
    found = defaultdict(
        lambda: {"returned": set(), "shown": set(), "text": [], "recorded_at": {}}
    )
    for step in data.read_rows(RESULTS / f"{name}.steps.jsonl"):
        query = found[step["query_id"]]
        hits = [doc for doc, _ in step.get("hits", [])]
        query["returned"].update(hits)
        query["shown"].update(hits[:SHOWN])
        if step.get("action") == "bash":
            query["text"].append(step.get("shown") or "")
            query["shown"].update(ID.findall(step.get("shown") or ""))
        for doc in step.get("matched", []):
            query["recorded_at"].setdefault(doc, len(query["text"]))
    return found


def shares(name: str, gold: dict, body: dict) -> np.ndarray:
    """Mean over queries of the share of listed matches in each group."""
    queries = seen(name)
    per_query = []
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        query, counts = queries[row["query_id"]], np.zeros(len(GROUPS))
        text = "\n".join(query["text"])
        for match in gold[row["query_id"]]:
            if match in row["matches"]:
                before = "\n".join(query["text"][: query["recorded_at"][match]])
                group = 0 if any(start in before for start in body[match]) else 1
            elif any(start in text for start in body[match]):
                group = 2
            else:
                held = (query["shown"], query["returned"])
                group = next((3 + i for i, s in enumerate(held) if match in s), 5)
            counts[group] += 1
        per_query.append(counts / len(gold[row["query_id"]]))
    return np.mean(per_query, axis=0)


def judged(name: str, gold: dict, yes: dict) -> np.ndarray:
    """Recall of the scan's answers among returned articles, and with the agent's added."""
    queries = seen(name)
    recalls = []
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        returned = queries[row["query_id"]]["returned"]
        kept = returned & yes[row["query_id"]]
        listed = gold[row["query_id"]]
        recalls.append(
            [
                score.recall(set(row["matches"]), listed),
                score.recall(kept, listed),
                score.recall(kept | set(row["matches"]), listed),
                len(kept),
                len(kept | set(row["matches"])),
            ]
        )
    return np.mean(recalls, axis=0)


def same_count(name: str, gold: dict, ranked: dict) -> np.ndarray:
    """Per query, the scan's recall when it answers as many articles as the agent did,
    taking its highest-scored ones; with the agent's answers and recall beside it."""
    found = []
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        listed, k = gold[row["query_id"]], len(row["matches"])
        top = set(ranked[row["query_id"]][:k])
        found.append(
            [k, score.recall(set(row["matches"]), listed), score.recall(top, listed)]
        )
    return np.mean(found, axis=0)


def figure(rows: list[tuple[str, np.ndarray]], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    for y, (_, values) in enumerate(rows):
        left = 0.0
        for i, (value, color) in enumerate(zip(values, COLORS, strict=True)):
            ax.barh(
                y, value, left=left, color=color, label=GROUPS[i] if y == 0 else None
            )
            if value >= 4:
                ink = "white" if i in (0, 2) else "black"
                ax.text(
                    left + value / 2,
                    y,
                    f"{value:.0f}",
                    ha="center",
                    va="center",
                    color=ink,
                )
            left += value
    ax.set_yticks(range(len(rows)), [label for label, _ in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of listed matches (%)")
    ax.set_title(
        "With an index and no reasoning, the agent records matches before seeing their text",
        loc="left",
        fontsize=12,
    )
    ax.legend(ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.16), frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)


def table(header: list[str], lines: list[list[str]]) -> None:
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for line in lines:
        print("| " + " | ".join(line) + " |")
    print()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", nargs="+", required=True)
    parser.add_argument(
        "--scan", help="scan whose answers to apply to returned articles"
    )
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    body = probes(gold)
    rows, lines = [], []
    for setup, label in SETUPS.items():
        for thinking in reversed(THINKING):
            runs = [f"{run}_{setup}_{thinking}" for run in args.agents]
            repeats = [shares(name, gold, body) for name in runs]
            values = 100 * np.mean(repeats, axis=0)
            each = " / ".join(f"{100 * r[:2].sum():.1f}" for r in repeats)
            lines.append([label, thinking, *(f"{v:.1f}%" for v in values), each])
            rows.append((f"{label}, reasoning {thinking}", values))
    print("## How far each listed match got\n")
    table(["Setup", "Thinking", *GROUPS, "recorded, each repeat"], lines)
    if args.scan:
        rows_scan = data.read_rows(RESULTS / f"{args.scan}.jsonl")
        yes, scores = defaultdict(set), defaultdict(list)
        for row in rows_scan:
            scores[row["query_id"]].append((row["p_yes"], row["doc_id"]))
            if row["p_yes"] >= 0.5:
                yes[row["query_id"]].add(row["doc_id"])
        ranked = {
            q: [doc for _, doc in sorted(s, reverse=True)] for q, s in scores.items()
        }
        counts = np.array([len(yes[q]) for q in scores])
        print(f"## Recall at the same number of answers ({args.scan})\n")
        print(
            f"At p_yes >= 0.5 the scan answers {counts.mean():.1f} articles per query "
            f"(median {np.median(counts):.0f}, most {counts.max():,}).\n"
        )
        lines = []
        for setup, label in SETUPS.items():
            for thinking in reversed(THINKING):
                runs = [f"{run}_{setup}_{thinking}" for run in args.agents]
                k, agent, scan = np.mean(
                    [same_count(name, gold, ranked) for name in runs], axis=0
                )
                lines.append(
                    [
                        label,
                        thinking,
                        f"{k:.1f}",
                        f"{100 * agent:.1f}%",
                        f"{100 * scan:.1f}%",
                    ]
                )
        table(
            [
                "Setup",
                "Thinking",
                "Agent's answers per query",
                "Agent",
                "Scan, same number of answers",
            ],
            lines,
        )
        lines = []
        for setup, label in list(SETUPS.items())[1:]:
            for thinking in reversed(THINKING):
                runs = [f"{run}_{setup}_{thinking}" for run in args.agents]
                means = np.mean([judged(name, gold, yes) for name in runs], axis=0)
                lines.append(
                    [
                        label,
                        thinking,
                        *(f"{100 * v:.1f}%" for v in means[:3]),
                        *(f"{v:.1f}" for v in means[3:]),
                    ]
                )
        print(
            f"## The scan's answers ({args.scan}, p_yes >= 0.5) on returned articles\n"
        )
        table(
            [
                "Setup",
                "Thinking",
                "Agent",
                "Scan on returned",
                "Agent or scan on returned",
                "Scan on returned, answers per query",
                "Agent or scan on returned, answers per query",
            ],
            lines,
        )
    if args.figure:
        figure(rows, args.figure)


if __name__ == "__main__":
    main()
