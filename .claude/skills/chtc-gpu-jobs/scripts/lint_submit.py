#!/usr/bin/env python3
"""Check an HTCondor submit file for mistakes that waste a GPU job.

    python lint_submit.py jobs/scan.sub
    python lint_submit.py jobs/scan.sub --gpu 'A100$' --output results/myrun.jsonl

Errors (exit 1) are things that break or silently corrupt a run. Warnings are
things to look at. Run it from the project root. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def lint(text: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    settings: dict[str, str] = {}

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # A trailing comment is kept as part of the value by condor_submit.
        if re.search(r"\s#", line) and "=" in line:
            errors.append(f"line {n}: trailing '#' comment becomes part of the value; "
                          f"move it to its own line: {line!r}")
        if re.search(r"<[^<>]+>", line):
            errors.append(f"line {n}: unfilled template placeholder: {line!r}")
        m = re.match(r"^(\+?[A-Za-z_][\w.]*)\s*=\s*(.*)$", line)
        if m:
            settings[m.group(1).lower()] = m.group(2).strip()

    tif = settings.get("transfer_input_files", "")
    for item in (x.strip() for x in tif.split(",")):
        if item.endswith("/"):
            errors.append(f"transfer_input_files has {item!r}: a trailing slash copies "
                          f"only the folder's contents, so the package is missing in the "
                          f"job. Write {item.rstrip('/')!r}.")

    if settings.get("container_image") and \
            settings.get("docker_override_entrypoint", "").lower() != "true":
        warnings.append("container job without 'docker_override_entrypoint = true': if "
                        "the image's entrypoint starts a server, the job script is "
                        "passed to it as an argument and never runs. Check the image.")

    if settings.get("request_gpus"):
        if settings.get("+wantgpulab", "").lower() != "true":
            warnings.append("GPU job without '+WantGPULab = true': it will not match "
                            "GPU Lab machines.")
        if "+gpujoblength" not in settings:
            warnings.append("GPU job without '+GPUJobLength' (short = 12 h, medium = "
                            "24 h, long = 7 days).")
        reqs = settings.get("requirements", "") + text
        if "GPUs_DeviceName" not in reqs:
            warnings.append("no constraint on GPUs_DeviceName: the job can land on any "
                            "GPU model, so its timings are not comparable with others.")
        if "MIG" not in reqs:
            warnings.append("MIG slices are not excluded: the job may get part of a GPU.")

    wtto = settings.get("when_to_transfer_output", "")
    if wtto.upper() != "ON_EXIT_OR_EVICT":
        warnings.append(f"when_to_transfer_output = {wtto or '(unset)'}: partial results "
                        f"are lost on eviction. Use ON_EXIT_OR_EVICT.")

    exe = settings.get("executable", "")
    if exe and "$(" not in exe and "<" not in exe and not Path(exe).exists():
        warnings.append(f"executable {exe!r} not found relative to the current "
                        f"directory (run this from the project root).")

    return errors, warnings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("submit_file")
    p.add_argument("--gpu", help="GPU device regex the job will be submitted with")
    p.add_argument("--output", action="append", default=[],
                   help="a results file this run will write; repeatable. Flags a "
                        "collision with an existing file.")
    args = p.parse_args(argv)

    path = Path(args.submit_file)
    if not path.exists():
        print(f"ERROR: {path} not found", file=sys.stderr)
        return 2
    errors, warnings = lint(path.read_text())

    for out in args.output:
        if Path(out).exists():
            errors.append(f"output collision: {out} already exists. A run that resumes "
                          f"or overwrites it mixes or destroys an earlier result. Pick a "
                          f"new run name, or confirm this is a deliberate resume of the "
                          f"same configuration. Check the access point's copy too.")

    if args.gpu is not None:
        if "|" in args.gpu:
            warnings.append(f"GPU={args.gpu!r} matches more than one device model: the "
                            f"job may land on any of them, so its timings are comparable "
                            f"with none.")
        elif not args.gpu.rstrip(")").endswith("$"):
            warnings.append(f"GPU={args.gpu!r} is not anchored with '$': it also matches "
                            f"longer device names (variants of the card).")

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if not errors and not warnings:
        print(f"OK: {path}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
