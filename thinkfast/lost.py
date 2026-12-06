"""How far each listed match got with the agent, and how its answers compare with the scans'.

python -m thinkfast.lost --agents rec_r1 rec_r2 rec_r3 --scans rec_jev rec_qwen \
    --figure docs/figures/recall-lost.svg

A listed match falls in the first group that holds it. Recorded matches are split by
whether any text of the article body was shown to the agent before the step that recorded
it (steps are logged in the order they ran, sub-agents included). Matches not recorded are:
body text shown; only the id or title shown (a search's first lines, shell output such as
grep -l or head -1); returned by a search below the lines shown and never shown; or never
returned or shown. Body text counts as shown when the first 60 characters of one of the
article's lines appear in shell output; only lines of at least 60 characters that no other
article has are used.

The scans are compared with the agent at the same number of answers: on each query the
scan answers as many articles as the agent did, its highest-scored first (ties broken by
article id). The first scan named is also applied to the articles the agent's searches
returned, and joined with the agent's answers.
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
LISTING = 50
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
    """Per query: ids returned by searches; ids shown, apart from shell outputs listing more
    than LISTING ids; ids shown only in such listings; all shell output in order; and for
    each recorded id the number of shell outputs shown before it was recorded."""
    found = defaultdict(
        lambda: {
            "returned": set(),
            "shown": set(),
            "listed": set(),
            "text": [],
            "recorded_at": {},
        }
    )
    for step in data.read_rows(RESULTS / f"{name}.steps.jsonl"):
        query = found[step["query_id"]]
        hits = list(step.get("hits", []))
        query["returned"].update(hits)
        query["shown"].update(hits[:SHOWN])
        if step.get("action") == "bash":
            query["text"].append(step.get("shown") or "")
            ids = set(ID.findall(step.get("shown") or ""))
            query["listed" if len(ids) > LISTING else "shown"].update(ids)
        for doc in step.get("matched", []):
            query["recorded_at"].setdefault(doc, len(query["text"]))
    return found


def shares(name: str, gold: dict, body: dict) -> np.ndarray:
    """Mean over queries of the share of listed matches in each group, and last, the share
    shown only by id or title whose id appeared only in long listings."""
    queries = seen(name)
    per_query = []
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        query, counts = queries[row["query_id"]], np.zeros(len(GROUPS) + 1)
        text = "\n".join(query["text"])
        for match in gold[row["query_id"]]:
            if match in row["matches"]:
                before = "\n".join(query["text"][: query["recorded_at"][match]])
                group = 0 if any(start in before for start in body[match]) else 1
            elif any(start in text for start in body[match]):
                group = 2
            elif match in query["shown"] | query["listed"]:
                group = 3
                counts[-1] += match not in query["shown"]
            else:
                group = 4 if match in query["returned"] else 5
            counts[group] += 1
        per_query.append(counts / len(gold[row["query_id"]]))
    return np.mean(per_query, axis=0)


def scan(name: str) -> tuple[dict, dict]:
    """A scan's answers at p_yes >= 0.5, and its articles per query, best first."""
    yes, scores = defaultdict(set), defaultdict(list)
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        scores[row["query_id"]].append((row["p_yes"], row["doc_id"]))
        if row["p_yes"] >= 0.5:
            yes[row["query_id"]].add(row["doc_id"])
    ranked = {q: [doc for _, doc in sorted(s, reverse=True)] for q, s in scores.items()}
    return yes, ranked


def compare(name: str, gold: dict, scans: list[tuple[dict, dict]]) -> list[dict]:
    """Per search: the agent's answers and recall, each scan's recall at the same number
    of answers, and how the agent's answers combine with the first scan's."""
    returned = seen(name)
    (yes, ranked), out = scans[0], []
    for row in data.read_rows(RESULTS / f"{name}.jsonl"):
        q, mine = row["query_id"], set(row["matches"])
        if not gold[q]:
            continue
        listed, k = gold[q], len(mine)
        kept = returned[q]["returned"] & yes[q]
        joined = kept | mine
        out.append(
            {
                "query": q,
                "answers": k,
                "agent": score.recall(mine, listed),
                "scans": [score.recall(set(r[q][:k]), listed) for _, r in scans],
                "only_agent": len((mine - yes[q]) & listed) / len(listed),
                "full_or_agent": score.recall(yes[q] | mine, listed),
                "on_returned": score.recall(kept, listed),
                "joined": score.recall(joined, listed),
                "joined_answers": len(joined),
                "scan_at_joined": score.recall(set(ranked[q][: len(joined)]), listed),
            }
        )
    return out


def interval(rows: list[dict], scan_index: int) -> tuple[float, float, float]:
    """Mean scan-minus-agent recall difference and its 95% interval over queries, each
    query's difference first averaged over the repeats."""
    by_query = defaultdict(list)
    for row in rows:
        by_query[row["query"]].append(row["scans"][scan_index] - row["agent"])
    diffs = np.array([np.mean(d) for d in by_query.values()])
    half = 1.96 * diffs.std(ddof=1) / np.sqrt(len(diffs))
    return diffs.mean(), diffs.mean() - half, diffs.mean() + half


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


def percent(value: float) -> str:
    return f"{100 * value:.1f}%"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", nargs="+", required=True)
    parser.add_argument("--scans", nargs="*", default=[])
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    queries = data.read_rows(CRUMB / "queries.jsonl")
    gold = {q["query_id"]: set(q["gold"]) for q in queries}
    strong = {
        q["query_id"]: {doc for doc, grade in q["gold"].items() if grade == 2}
        for q in queries
    }
    body = probes(gold)
    cells = [
        (setup, label, thinking)
        for setup, label in SETUPS.items()
        for thinking in reversed(THINKING)
    ]
    rows, lines = [], []
    for setup, label, thinking in cells:
        repeats = [
            shares(f"{run}_{setup}_{thinking}", gold, body) for run in args.agents
        ]
        values = 100 * np.mean(repeats, axis=0)
        each = " / ".join(f"{100 * r[:2].sum():.1f}" for r in repeats)
        lines.append([label, thinking, *(f"{v:.1f}%" for v in values), each])
        rows.append((f"{label}, reasoning {thinking}", values[: len(GROUPS)]))
    print("## How far each listed match got\n")
    table(
        [
            "Setup",
            "Thinking",
            *GROUPS,
            f"of which the id appeared only in outputs listing over {LISTING} ids",
            "recorded, each repeat",
        ],
        lines,
    )
    if args.figure:
        figure(rows, args.figure)
    if not args.scans:
        return
    scans = [scan(name) for name in args.scans]
    print("## The scans' answers at p_yes >= 0.5\n")
    for name, (yes, ranked) in zip(args.scans, scans, strict=True):
        counts = np.array([len(yes[q]) for q in ranked])
        print(
            f"{name}: {counts.mean():.1f} articles per query (median "
            f"{np.median(counts):.0f}, most {counts.max():,}); recall "
            f"{percent(np.mean([score.recall(yes[q], gold[q]) for q in ranked]))}"
        )
    print()
    compared = {
        cell: [
            row
            for run in args.agents
            for row in compare(f"{run}_{cell[0]}_{cell[2]}", gold, scans)
        ]
        for cell in cells
    }
    lines = []
    for (_, label, thinking), found in compared.items():
        line = [
            label,
            thinking,
            f"{np.mean([r['answers'] for r in found]):.1f}",
            str(sum(r["answers"] == 0 for r in found)),
            percent(np.mean([r["agent"] for r in found])),
        ]
        for i in range(len(scans)):
            mean, low, high = interval(found, i)
            line += [
                percent(np.mean([r["scans"][i] for r in found])),
                f"{100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})",
            ]
        lines.append(line)
    print("## Recall at the same number of answers\n")
    print(
        f"Searches pooled over {len(args.agents)} repeats of 100 queries. Intervals: "
        "95%, over queries, of the scan's recall minus the agent's.\n"
    )
    table(
        [
            "Setup",
            "Thinking",
            "Agent's answers per query",
            "Searches with no answer",
            "Agent",
            *(
                column
                for name in args.scans
                for column in (name, f"{name} minus agent, points")
            ),
        ],
        lines,
    )
    lines = []
    for setup, label, thinking in cells:
        found = [
            row
            for run in args.agents
            for row in compare(f"{run}_{setup}_{thinking}", strong, scans)
        ]
        lines.append(
            [
                label,
                thinking,
                percent(np.mean([r["agent"] for r in found])),
                *(
                    percent(np.mean([r["scans"][i] for r in found]))
                    for i in range(len(scans))
                ),
            ]
        )
    print("## The same, counting only matches of grade 2\n")
    table(["Setup", "Thinking", "Agent", *args.scans], lines)
    lines = []
    for (_, label, thinking), found in compared.items():
        lines.append(
            [
                label,
                thinking,
                percent(np.mean([r["only_agent"] for r in found])),
                percent(np.mean([r["full_or_agent"] for r in found])),
                percent(np.mean([r["on_returned"] for r in found])),
                percent(np.mean([r["joined"] for r in found])),
                f"{np.mean([r['joined_answers'] for r in found]):.1f}",
                percent(np.mean([r["scan_at_joined"] for r in found])),
            ]
        )
    first = args.scans[0]
    print(f"## The agent's answers beside {first}'s\n")
    table(
        [
            "Setup",
            "Thinking",
            f"Listed matches the agent records and {first} rejects",
            f"{first} or agent",
            f"{first} on articles the searches returned",
            "Agent, or scan on returned",
            "Answers per query, agent or scan on returned",
            f"{first} alone, at that number of answers",
        ],
        lines,
    )


if __name__ == "__main__":
    main()
