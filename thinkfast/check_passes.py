"""Checks pass records against what vLLM and the client recorded on their own.

python -m thinkfast.check_passes <year> <run>:<stage> ...
"""

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from thinkfast import trace
from thinkfast.run import RESULTS

STRETCHES = ("between", "prepare", "forward", "wait", "logits", "mask", "sample")
CPU = ("schedule", "launch", "mask", "sample", "update", "accept")


def rows(path: Path) -> list[dict]:
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as lines:
        return [json.loads(line) for line in lines]


def verdict(name: str, ok: bool, detail: str) -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


def quantiles(values) -> str:
    q = np.quantile(np.asarray(values, dtype=float), [0.5, 0.9, 0.99, 1.0])
    return "median {:.4g}  p90 {:.4g}  p99 {:.4g}  max {:.4g}".format(*q)


def by_request(passes: list[dict]) -> dict[str, list[tuple[dict, list]]]:
    """Each API response id's rows, in pass order, with the pass they are in."""
    names, found = {}, defaultdict(list)
    for record in passes:
        names.update({int(number): name for number, name in record["new"].items()})
        for row in record["requests"]:
            found[names[row[0]]].append((record, row))
    return found


def structure(passes: list[dict]) -> None:
    numbers = [p["pass"] for p in passes]
    verdict(
        "pass numbers are 0..n-1",
        numbers == list(range(len(passes))),
        f"{len(passes)} passes",
    )
    worked = [p for p in passes if p["requests"]]
    missing = [
        p["pass"] for p in worked[1:] if not set(STRETCHES) - {"mask"} <= set(p["gpu"])
    ]
    verdict(
        "every pass with tokens has every GPU stretch",
        not missing,
        f"{len(worked)} with tokens, {len(missing)} missing one, first {missing[:5]}",
    )
    negative = sum(
        value < 0 for p in passes for value in [*p["gpu"].values(), *p["cpu"].values()]
    )
    order = sum(p["done"] < p["time"] for p in passes)
    verdict(
        "no negative time",
        negative == 0 and order == 0,
        f"{negative} values, {order} passes",
    )


def engine_log(passes: list[dict], log: Path, year: int) -> None:
    """vLLM's own per-pass counts against the records' rows."""
    logged = trace.passes(log.read_text().splitlines(), year)
    ours = np.array(
        [
            [
                sum(row[3] == 0 for row in p["requests"]),
                sum(row[1] for row in p["requests"] if row[3] == 0),
                sum(row[3] > 0 for row in p["requests"]),
                sum(row[1] for row in p["requests"] if row[3] > 0),
            ]
            for p in passes
            if p["requests"]
        ]
    )
    theirs = np.column_stack([logged[name] for name in trace.FIELDS])
    theirs = theirs[theirs.sum(axis=1) > 0]
    same_totals = len(ours) == len(theirs) and (ours.sum(0) == theirs.sum(0)).all()
    verdict(
        "totals match vLLM's pass log",
        bool(same_totals),
        f"passes {len(ours)} vs {len(theirs)}; reading requests, read tokens, writing "
        f"requests, written tokens {ours.sum(0).tolist()} vs {theirs.sum(0).astype(int).tolist()}",
    )
    if len(ours) == len(theirs):
        differ = int((ours != theirs).any(axis=1).sum())
        verdict(
            "each pass matches vLLM's pass log", differ == 0, f"{differ} passes differ"
        )


def requests(passes: list[dict], steps: list[dict], label: str) -> None:
    """Each client request against the passes that carried it."""
    found = by_request(passes)
    steps = [step for step in steps if "request_id" in step]
    joined = [step for step in steps if step["request_id"] in found]
    verdict(
        f"{label}: every request is in the passes",
        len(joined) == len(steps),
        f"{len(joined)} of {len(steps)}",
    )
    cached = read = written = 0
    spare, reasoned, late = [], [], []
    for step in joined:
        mine = found[step["request_id"]]
        reading = [row for _, row in mine if row[3] == 0]
        writing = [(record, row) for record, row in mine if row[3] > 0]
        cached += reading[0][2] == step.get("cached_tokens", reading[0][2])
        read += sum(row[1] for row in reading) == step["prompt_tokens"] - reading[0][2]
        tokens = step.get("completion_tokens", 1)
        extra = len(writing) - (tokens - 1)
        written += extra >= 0
        spare.append(extra)
        if "reasoning_tokens" in step:
            sampled = [mine[len(reading) - 1], *writing][:tokens]
            free = sum(row[4] is False for _, row in sampled)
            reasoned.append(free - step["reasoning_tokens"])
        if extra >= 0 and "decode_s" in step:
            last = [mine[len(reading) - 1], *writing][tokens - 1][0]
            late.append(
                last["done"] - mine[0][0]["time"] - step["prefill_s"] - step["decode_s"]
            )
    n = len(joined)
    verdict(
        f"{label}: first pass starts at the cached prefix",
        cached == n,
        f"{cached} of {n}",
    )
    verdict(f"{label}: tokens read add up to the prompt", read == n, f"{read} of {n}")
    verdict(
        f"{label}: one writing pass per further token",
        written == n,
        f"{written} of {n}; passes beyond that: {quantiles(spare)}",
    )
    if reasoned:
        print(
            f"      {label}: unformatted tokens minus reasoning tokens: {quantiles(reasoned)}  min {min(reasoned)}"
        )
    if late:
        print(
            f"      {label}: request time by passes minus vLLM's own, seconds: {quantiles(np.abs(late))}"
        )


def gpu_time(passes: list[dict]) -> None:
    worked = [p for p in passes if p["gpu"]]
    queue = sum(sum(p["gpu"].values()) for p in worked[1:])
    wall = worked[-1]["done"] - worked[0]["done"]
    verdict(
        "GPU stretches add up to the time between the first and last pass",
        abs(queue / wall - 1) < 0.01,
        f"{queue:.2f} s of stretches, {wall:.2f} s of clock, ratio {queue / wall:.4f}",
    )
    own = [sum(v for k, v in p["gpu"].items() if k != "between") for p in worked]
    seen = [p["done"] - p["time"] for p in worked]
    over = sum(o > s + 0.002 for o, s in zip(own, seen, strict=True))
    verdict(
        "a pass's GPU time fits between its schedule and its output",
        over == 0,
        f"{over} of {len(worked)} exceed by 2 ms",
    )
    cpu_over = sum(
        sum(p["cpu"].values()) - p["cpu"].get("accept", 0)
        > p["done"] - p["time"] + p["cpu"]["update"] + 0.002
        for p in passes
    )
    verdict(
        "a pass's engine-loop time fits in the pass",
        cpu_over == 0,
        f"{cpu_over} of {len(passes)}",
    )
    total = sum(sum(p["gpu"].values()) for p in worked)
    print(
        "      share of GPU-queue time: "
        + "  ".join(
            f"{name} {sum(p['gpu'].get(name, 0) for p in worked) / total:.1%}"
            for name in STRETCHES
        )
    )
    loop = sum(sum(v for k, v in p["cpu"].items() if k != "accept") for p in passes)
    print(
        f"      engine-loop seconds per GPU-queue second: {loop / total:.3f}; "
        + "  ".join(
            f"{name} {sum(p['cpu'].get(name, 0) for p in passes) / len(passes) * 1e6:.0f} us/pass"
            for name in CPU
        )
    )


def main() -> None:
    year = int(sys.argv[1])
    for target in sys.argv[2:]:
        run, stage = target.split(":")
        print(f"\n{run} {stage}")
        passes = rows(RESULTS / f"{run}_{stage}.passes.jsonl.gz")
        structure(passes)
        log = (
            trace.LOGS
            / f"{run}_{stage}_{'jev' if stage == 'jev' else 'qwen'}_server.log"
        )
        if "Iteration(" in log.read_text():
            engine_log(passes, log, year)
        if stage in ("jev", "qwen"):
            requests(passes, rows(RESULTS / f"{run}_{stage}.jsonl"), "scan")
        else:
            for thinking in ("off", "on"):
                steps = rows(RESULTS / f"{run}_{stage}_{thinking}.steps.jsonl")
                requests(passes, steps, f"reasoning {thinking}")
        gpu_time(passes)


if __name__ == "__main__":
    main()
