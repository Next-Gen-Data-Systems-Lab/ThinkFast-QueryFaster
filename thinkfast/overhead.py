"""What the pass records cost: passes per second with them on and off, at equal batch size.

python -m thinkfast.overhead <year> <stage> <run with records>,... <run without>,...

Counted from vLLM's own pass log, in the clock seconds that held only writing passes.
"""

import sys
from collections import defaultdict

import numpy as np

from thinkfast import trace
from thinkfast.breakdown import table

LEAST = 8


def per_second(log: dict) -> dict[int, list[int]]:
    """Passes in each clock second that held only writing passes, by their mean size."""
    second = np.floor(log["time"]).astype(int)
    found = defaultdict(list)
    for s in np.unique(second):
        inside = second == s
        if not log["reading"][inside].any():
            found[round(float(log["writing"][inside].mean()))].append(int(inside.sum()))
    return found


def main() -> None:
    year, stage = int(sys.argv[1]), sys.argv[2]
    rates = []
    for runs in sys.argv[3:5]:
        rates.append(defaultdict(list))
        for run in runs.split(","):
            log = trace.LOGS / f"{run}_{stage}_qwen_server.log"
            passes = trace.passes(log.read_text().splitlines(), year)
            for size, counts in per_second(passes).items():
                rates[-1][size] += counts
    on, off = rates
    sizes = [
        s for s in sorted(set(on) & set(off)) if min(len(on[s]), len(off[s])) >= LEAST
    ]
    change = [np.mean(on[s]) / np.mean(off[s]) - 1 for s in sizes]
    table(
        ["Requests per pass", "Passes per second, on", "off", "Seconds, on", "off"]
        + ["Change"],
        [
            [s, f"{np.mean(on[s]):.1f}", f"{np.mean(off[s]):.1f}"]
            + [len(on[s]), len(off[s]), f"{c:+.2%}"]
            for s, c in zip(sizes, change, strict=True)
        ],
    )
    weights = [min(len(on[s]), len(off[s])) for s in sizes]
    print(f"weighted mean change: {np.average(change, weights=weights):+.2%}")


if __name__ == "__main__":
    main()
