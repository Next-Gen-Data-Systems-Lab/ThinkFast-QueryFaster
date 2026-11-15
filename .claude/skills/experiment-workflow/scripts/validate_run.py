#!/usr/bin/env python3
"""Sanity-check a results JSONL before any number from it is believed.

    python validate_run.py results/myrun.jsonl
    python validate_run.py results/myrun.jsonl --expect-queries 30 --expect-gpu 'A100$'
    python validate_run.py results/*.jsonl --group-by dataset,arm,corpus_size

The file holds one JSON object per line, one per (arm, configuration, query).
The script checks that the file is complete and internally consistent, and
prints the diagnostics a quality score hides: why agents stopped, how many
replies were unusable, and retrieval coverage against selection.

Row fields it looks for. All are optional: a check is skipped when its fields
are absent, so adapt the names below (or the implementation) as needed.

  identity     arm, dataset, corpus_size, config, query_id
  run          gpu, host, model, model_revision, engine, engine_version,
               code_commit, fingerprint (hash of the corpus used)
  quality      n_gold, tp, n_predicted, recall, precision, f1
  cost         wall_s, n_docs_scored, docs_per_sec, peak_gpu_mb
  agent        stop_reason, n_steps, max_steps, n_llm_calls,
               n_parse_failures, n_cut_replies, n_truncated_prompts,
               n_gold_seen, bad_replies (list of raw unusable replies)

An arm is treated as an agent if its name contains "agent", and as an
exhaustive scan if it contains "scan".

Exit code 1 means the file is not safe to use as it is. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_GROUP = "dataset,arm,corpus_size,config"
# One value expected per file; more than one means runs were mixed.
DEFAULT_UNIFORM = "gpu,model,model_revision,engine,engine_version,code_commit"


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return statistics.fmean(xs) if xs else None


def fmt(x, nd=3):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def order(key):
    return tuple((0, v, "") if isinstance(v, (int, float)) and not isinstance(v, bool)
                 else (1, 0, str(v)) for v in key)


def load(path: Path):
    rows, bad = [], 0
    with path.open() as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                bad += 1
    return rows, bad


def check(path: Path, args) -> bool:
    problems: list[str] = []     # the file is unsafe: exit 1
    checks: list[str] = []       # look before reporting; does not fail
    notes: list[str] = []

    rows, bad = load(path)
    print(f"\n=== {path}  ({len(rows)} rows) ===")
    if bad:
        problems.append(f"{bad} line(s) are not JSON objects (a job killed mid-write, "
                        f"or two jobs writing one file)")
    if not rows:
        print("  PROBLEM: no rows")
        return False

    # ---- run identity -----------------------------------------------------
    uniform = [k for k in args.uniform.split(",") if k]
    ident = {}
    for key in uniform:
        vals = Counter(json.dumps(r.get(key)) for r in rows if key in r)
        if len(vals) > 1:
            problems.append(f"{key} is not uniform: {dict(vals)} - rows from different "
                            f"runs or set-ups are mixed in one file")
        elif len(vals) == 1:
            ident[key] = json.loads(next(iter(vals)))
        else:
            notes.append(f"no '{key}' field: this run cannot be traced to its {key}")
    print(f"  run: {ident}")
    hosts = sorted({str(r.get("host")) for r in rows if r.get("host")})
    if hosts:
        print(f"  hosts ({len(hosts)}): {', '.join(hosts[:4])}{' ...' if len(hosts) > 4 else ''}")

    if args.expect_gpu:
        off = sorted({str(r.get("gpu")) for r in rows
                      if not re.search(args.expect_gpu, str(r.get("gpu")))})
        if off:
            problems.append(f"GPU {off} does not match --expect-gpu {args.expect_gpu!r}: "
                            f"timings are not comparable with the baseline")

    fps = defaultdict(set)
    for r in rows:
        if "fingerprint" in r:
            fps[(str(r.get("dataset")), r.get("corpus_size"))].add(r["fingerprint"])
    if fps:
        for (ds, n), s in sorted(fps.items(), key=lambda kv: order(kv[0])):
            if len(s) > 1:
                problems.append(f"{ds} at N={n} has {len(s)} corpus fingerprints "
                                f"{sorted(s)}: rows come from different corpora")
        print("  fingerprints: " + ", ".join(
            f"{ds}@{n}={'/'.join(sorted(s))}"
            for (ds, n), s in sorted(fps.items(), key=lambda kv: order(kv[0]))))
    else:
        notes.append("no 'fingerprint' field: cannot confirm these rows used the same "
                     "corpus as the run they are compared with")

    # ---- completeness and headline numbers per group ----------------------
    gkeys = [k for k in args.group_by.split(",") if k and any(k in r for r in rows)]
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r.get(k) for k in gkeys)].append(r)

    head = "".join(f"{k[:16]:<18}" for k in gkeys)
    print(f"\n  {head}{'rows':>6}{'qry':>5}{'recall':>8}{'prec':>8}{'f1':>8}{'s/query':>10}")
    for key in sorted(groups, key=order):
        g = groups[key]
        qids = [r.get("query_id") for r in g]
        nq = len(set(qids))
        dup = len(qids) - nq
        cells = "".join(f"{fmt(v)[:16]:<18}" for v in key)
        print(f"  {cells}{len(g):>6}{nq:>5}{fmt(mean(r.get('recall') for r in g)):>8}"
              f"{fmt(mean(r.get('precision') for r in g)):>8}"
              f"{fmt(mean(r.get('f1') for r in g)):>8}"
              f"{fmt(mean(r.get('wall_s') for r in g), 1):>10}")
        where = " ".join(f"{k}={v}" for k, v in zip(gkeys, key))
        if dup:
            problems.append(f"{where}: {dup} duplicate query row(s). Intended repeats "
                            f"need their own field in --group-by; otherwise a run name "
                            f"was reused across configurations")
        if args.expect_queries and nq != args.expect_queries:
            problems.append(f"{where}: {nq} queries, expected {args.expect_queries} "
                            f"(evicted or killed job?)")
        zero_gold = sum(1 for r in g if r.get("n_gold") == 0)
        if zero_gold:
            problems.append(f"{where}: {zero_gold} row(s) with an empty gold set; recall "
                            f"is undefined there")
        nothing = sum(1 for r in g if r.get("n_predicted") == 0)
        if nothing:
            notes.append(f"{where}: {nothing}/{len(g)} queries returned no documents")
        arm = str(g[0].get("arm", ""))
        n = g[0].get("corpus_size")
        if "scan" in arm and isinstance(n, (int, float)):
            short = [r for r in g if isinstance(r.get("n_docs_scored"), (int, float))
                     and r["n_docs_scored"] < n]
            if short:
                problems.append(f"{where}: {len(short)} scan row(s) scored fewer than N "
                                f"documents, so the scan was not exhaustive")

    if any(r.get("peak_gpu_mb") for r in rows):
        notes.append("peak_gpu_mb: an inference engine usually reserves a fixed share of "
                     "the card up front, so peak allocation shows the reservation, not "
                     "what the workload needs")

    # ---- agent diagnostics -------------------------------------------------
    agents = [r for r in rows if "agent" in str(r.get("arm", ""))]
    if agents:
        print(f"\n  agent rows: {len(agents)}")
        if any("stop_reason" in r for r in agents):
            reasons = Counter(str(r.get("stop_reason", "(missing)")) for r in agents)
            print(f"  stop reasons: {dict(reasons)}")
        else:
            checks.append("agent rows carry no stop_reason: a run that ended on a "
                          "malformed reply cannot be told from one that chose to stop")
        capped = [r for r in agents if r.get("max_steps")]
        if capped:
            at_limit = sum(1 for r in capped if (r.get("n_steps") or 0) >= r["max_steps"])
            print(f"  ended at the step limit: {at_limit}/{len(capped)}; mean steps "
                  f"{fmt(mean(r.get('n_steps') for r in capped), 1)}")
            if at_limit > len(capped) / 2:
                checks.append(f"{at_limit}/{len(capped)} agent runs ended at the step "
                              f"limit, not by the agent's choice: quality and time here "
                              f"are set by the limit")
        calls = sum(r.get("n_llm_calls", 0) or 0 for r in agents)
        for key, label in (("n_parse_failures", "unparsable replies"),
                           ("n_cut_replies", "replies cut at the token limit"),
                           ("n_truncated_prompts", "prompts cut to fit the context")):
            if not any(key in r for r in agents):
                notes.append(f"no '{key}' field on agent rows: {label} are not counted")
                continue
            tot = sum(r.get(key, 0) or 0 for r in agents)
            if tot:
                share = f" ({100 * tot / calls:.1f}% of model calls)" if calls else ""
                print(f"  {label}: {int(tot)}{share}")
                if calls and tot / calls > 0.05:
                    # Unparsable replies lose work; cut ones are handled by a
                    # rule, which then shapes the result.
                    (problems if key == "n_parse_failures" else checks).append(
                        f"{label}: {int(tot)} of {int(calls)} model calls (>5%). Read "
                        f"them: the result partly reflects how they were handled")
        with_bad = [r for r in agents if r.get("bad_replies")]
        if with_bad:
            print(f"  queries with unusable replies recorded: {len(with_bad)}")
            for r in with_bad[: args.show_bad]:
                text = str(r["bad_replies"][0]).replace("\n", " ")[:300]
                print(f"    [{r.get('query_id')}] {text}")

        seen = [(r["n_gold_seen"], r["n_gold"], r.get("tp", 0)) for r in agents
                if isinstance(r.get("n_gold_seen"), (int, float)) and r.get("n_gold")]
        if seen:
            cov = statistics.fmean(s / g for s, g, _ in seen)
            kept = [t / s for s, _, t in seen if s]
            print(f"  coverage  (relevant seen / relevant):      {cov:.2f}")
            if kept:
                print(f"  selection (relevant kept / relevant seen): "
                      f"{statistics.fmean(kept):.2f}")
            print("  -> low coverage is a retrieval or stopping problem; low selection "
                  "is the model's judgment")
        else:
            checks.append("no n_gold_seen on agent rows: retrieval coverage and "
                          "selection cannot be separated for this run")

    ok = not problems
    for n in notes:
        print(f"  note: {n}")
    for c in checks:
        print(f"  CHECK: {c}")
    for p in problems:
        print(f"  PROBLEM: {p}")
    if not ok:
        print("  NOT SAFE TO USE as is")
    elif checks:
        print("  USABLE, with the CHECK items above stated wherever these numbers appear")
    else:
        print("  OK - now read raw model outputs in the job log before reporting")
    return ok


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", help="results JSONL files, one row per query")
    p.add_argument("--expect-queries", type=int, default=0,
                   help="queries each group should have, per the design")
    p.add_argument("--expect-gpu", default="",
                   help="regular expression the rows' gpu must match: the device the "
                        "design and its baseline use")
    p.add_argument("--group-by", default=DEFAULT_GROUP,
                   help=f"fields that define one configuration (default: {DEFAULT_GROUP})")
    p.add_argument("--uniform", default=DEFAULT_UNIFORM,
                   help=f"fields that must have one value per file (default: {DEFAULT_UNIFORM})")
    p.add_argument("--show-bad", type=int, default=2,
                   help="how many unusable agent replies to print")
    args = p.parse_args(argv)

    ok = True
    for f in args.files:
        path = Path(f)
        if not path.exists():
            print(f"PROBLEM: {path} not found")
            ok = False
            continue
        ok = check(path, args) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
