"""The engine's own record of each forward pass, from its server log.

vLLM writes one line per pass when started with --enable-logging-iteration-details.
"""

import re
from calendar import timegm
from pathlib import Path
from time import strptime

import numpy as np

LOGS = Path("logs")
LINE = re.compile(
    r"INFO (\d\d-\d\d \d\d:\d\d:\d\d) .*Iteration\(\d+\): (\d+) context requests, "
    r"(\d+) context tokens, (\d+) generation requests, (\d+) generation tokens, "
    r"iteration elapsed time: ([\d.]+) ms"
)
FIELDS = ("reading", "read_tokens", "writing", "written_tokens")


def passes(lines: list[str], year: int) -> dict[str, np.ndarray]:
    """Per pass: when it ended, the requests and tokens it read and wrote, the wait for it.

    The engine queues the next pass before it waits for this one, so the wait it logs
    is shorter than the pass. The log's clock has whole seconds; the passes of one
    second are spread over it in order, in proportion to their waits.
    """
    found = [match.groups() for match in map(LINE.search, lines) if match]
    second = np.array(
        [
            timegm(strptime(f"{year}-{stamp}", "%Y-%m-%d %H:%M:%S"))
            for stamp, *_ in found
        ],
        dtype=float,
    )
    waited = np.array([float(row[-1]) for row in found]) / 1000
    _, start, group = np.unique(second, return_index=True, return_inverse=True)
    done = np.cumsum(waited)
    within = done - (done[start] - waited[start])[group]
    counts = np.array([row[1:5] for row in found], dtype=float).reshape(-1, 4)
    return {
        "time": second + within / np.maximum(np.bincount(group, waited)[group], 1.0),
        "waited": waited,
        **dict(zip(FIELDS, counts.T, strict=True)),
    }
