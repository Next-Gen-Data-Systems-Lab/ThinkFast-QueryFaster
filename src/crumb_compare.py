"""Offline analysis of the CRUMB agent-cost study (src.crumb_agent, Kev, JEV).

  1. Totals      recall, precision, F1 and seconds per query for every system, on
                 the 20 results queries. Scans also at the threshold that maximises
                 mean F1 on the 10 settings queries.
  2. Formula     coefficients from the calibration runs of each job:
                     engine seconds = a * new prompt tokens + a_c * cached prompt tokens
                                    + b * written tokens + h * requests
                 An agent query's time is predicted as the sum of that over its engine
                 calls plus its command seconds, and checked against its measured wall
                 time. No agent run is used to set the coefficients. A second check
                 fits them on the settings queries' engine calls and predicts the
                 results queries.
  3. Breakdown   each term's share of the agent's time.
  4. Best case   the cheapest possible agent decision under the formula: read the
                 article once, write the shortest answer (inline), or one command
                 and the answer (tool).
  5. Speed ratio agent seconds per article / decision-model seconds per article.

    python -m src.crumb_compare --agent-tags crumbq35,crumbtool,crumbthink,crumbthink2

crumbthink2 reruns the thinking agent in groups of 512 conversations, so its answer
call reuses the reasoning call's cached prompt; it is reported as
agent_tool_think_crumbthink2.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import data as D

THRESHOLDS = [1e-8, 1e-6, 1e-4, 1e-3, 0.01, 0.05] + [round(x, 2) for x in np.arange(0.1, 1.0, 0.1)] + [0.95, 0.99]


def read(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.open()] if path.exists() else []


def prf(pred: set, gold: set) -> tuple[float, float, float]:
    tp = len(pred & gold)
    r = tp / len(gold) if gold else 0.0
    p = tp / len(pred) if pred else 0.0
    return r, p, (2 * p * r / (p + r) if p + r else 0.0)


def tuned(scores: dict[str, dict], golds: dict[str, set], roles: dict[str, str]) -> dict:
    """Threshold with the best mean F1 on settings queries, applied to results queries."""
    def mean_f1(t, role):
        xs = [prf({d for d, s in scores[q].items() if s >= t}, golds[q])[2]
              for q in scores if roles.get(q) == role]
        return float(np.mean(xs)) if xs else float("nan")
    if not any(roles.get(q) == "settings" for q in scores):
        return {}
    best = max(THRESHOLDS, key=lambda t: mean_f1(t, "settings"))
    rows = [prf({d for d, s in scores[q].items() if s >= best}, golds[q])
            for q in scores if roles.get(q) == "results"]
    return {"threshold": best, "recall": float(np.mean([r[0] for r in rows])),
            "precision": float(np.mean([r[1] for r in rows])),
            "f1": float(np.mean([r[2] for r in rows]))}


def scores_file(path: Path) -> dict[str, dict]:
    return {r["query_id"]: r["scores"] for r in read(path)}


def coefficients(calib: list[dict]) -> dict:
    """a, a_c, b, h by least squares over the calibration calls."""
    X, y = [], []
    for r in calib:
        new = r["prompt_tokens"] - r["cached_tokens"]
        X.append([new, r["cached_tokens"], r["out_tokens"], r["requests"]])
        y.append(r["engine_s"])
    X, y = np.array(X, float), np.array(y, float)
    measured = X[:, 1].sum() > 0
    if not measured:
        # No cache hit in the calibration: a_c is not identified. Cached tokens are
        # then counted as free, so the prediction is a lower bound on that term.
        X = X[:, [0, 2, 3]]
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    coef = list(coef) if measured else [coef[0], 0.0, coef[1], coef[2]]
    a, a_c, b, h = (float(c) for c in coef)
    return {"a": a, "a_c": a_c, "b": b, "h": h, "a_c_measured": bool(measured),
            "calib_median_error": float(np.median(np.abs(pred - y) / y))}


def engine_terms(rounds: list[dict], c: dict) -> dict:
    new = sum(r["prompt_tokens"] - r["cached_tokens"] for r in rounds)
    cached = sum(r["cached_tokens"] for r in rounds)
    out = sum(r["out_tokens"] for r in rounds)
    req = sum(r["requests"] for r in rounds)
    return {"new_prefill": c["a"] * new, "cached_prefill": c["a_c"] * cached,
            "decode": c["b"] * out, "per_request": c["h"] * req,
            "commands": sum(r.get("command_s") or 0.0 for r in rounds)}


def fit_rounds(rounds: list[dict]) -> dict:
    X = [[r["prompt_tokens"] - r["cached_tokens"], r["cached_tokens"], r["out_tokens"], r["requests"]]
         for r in rounds]
    coef, *_ = np.linalg.lstsq(np.array(X, float), np.array([r["engine_s"] for r in rounds]), rcond=None)
    return dict(zip(("a", "a_c", "b", "h"), (float(x) for x in coef)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", default="results")
    p.add_argument("--agent-tags", default="crumbq35,crumbtool,crumbthink,crumbthink2")
    p.add_argument("--kev-tag", default="kev9b")
    p.add_argument("--jev-tag", default="jev9b")
    p.add_argument("--out", default="results/crumb_compare.json")
    args = p.parse_args(argv)
    res = Path(args.results)
    roles = D.crumb_roles()
    golds = {f"crb_{q['id']}": set(q["gold"])
             for q in json.loads((D.crumb_dir() / "queries.json").read_text())}

    totals, per_article, report = {}, {}, {"coefficients": {}, "formula": {}, "breakdown": {},
                                            "best_case": {}, "speed_ratio": {}}

    def add_total(name, rows, scores=None):
        rows = [r for r in rows if roles.get(r["query_id"]) == "results"]
        if not rows:
            return
        n_docs = rows[0].get("corpus_size") or 10_000
        secs = float(np.mean([r.get("t_total", r.get("wall_s")) for r in rows]))
        totals[name] = {"queries": len(rows), "recall": float(np.mean([r["recall"] for r in rows])),
                        "precision": float(np.mean([r["precision"] for r in rows])),
                        "f1": float(np.mean([r["f1"] for r in rows])),
                        "s_per_query": secs, "s_per_article": secs / n_docs}
        if scores:
            totals[name]["tuned"] = tuned(scores, golds, roles)
        per_article[name] = secs / n_docs

    # Kev and JEV (their own jobs; t_total is seconds per query, packed shares one pass).
    for mode in ("separate", "packed"):
        stem = res / f"crumb_{args.kev_tag}_{mode}"
        add_total(f"kev_{mode}", read(Path(f"{stem}.jsonl")), scores_file(Path(f"{stem}.scores.jsonl")))
    stem = res / f"crumb_{args.jev_tag}_separate"
    add_total("jev", read(Path(f"{stem}.jsonl")), scores_file(Path(f"{stem}.scores.jsonl")))

    for tag in [t for t in args.agent_tags.split(",") if t]:
        stem = res / f"crumb_{tag}"
        rows, rounds = read(Path(f"{stem}.jsonl")), read(Path(f"{stem}.rounds.jsonl"))
        calib = read(Path(f"{stem}.calib.jsonl"))
        if not rows:
            continue
        c = coefficients(calib) if calib else None
        if c:
            report["coefficients"][tag] = {**c, "gpu": rows[0].get("gpu")}
        for system in sorted({r["system"] for r in rows}):
            srows = [r for r in rows if r["system"] == system]
            # A system run again under another tag (crumbthink2) keeps both rows.
            name = system if system not in totals else f"{system}_{tag}"
            add_total(name, srows, scores_file(Path(f"{stem}.scores.jsonl")) if system == "scan" else None)
            if system == "scan" or not c:
                continue
            # Formula check: calibration coefficients, every agent query.
            errs, parts = [], []
            for r in srows:
                rr = [x for x in rounds if x["system"] == system and x["query_id"] == r["query_id"]]
                terms = engine_terms(rr, c)
                pred = sum(terms.values())
                errs.append(abs(pred - r["t_total"]) / r["t_total"])
                parts.append({k: v / r["t_total"] for k, v in terms.items()})
            # Fitted on settings queries' engine calls, predicting results queries.
            fit = [x for x in rounds if x["system"] == system and roles.get(x["query_id"]) == "settings"]
            ferrs = []
            if len(fit) >= 4:
                fc = fit_rounds(fit)
                for r in srows:
                    if roles.get(r["query_id"]) != "results":
                        continue
                    rr = [x for x in rounds if x["system"] == system and x["query_id"] == r["query_id"]]
                    pred = sum(engine_terms(rr, fc).values())
                    ferrs.append(abs(pred - r["t_total"]) / r["t_total"])
            sys_rounds = [x for x in rounds if x["system"] == system]
            report["formula"][name] = {
                "median_error_calibrated": float(np.median(errs)),
                "median_error_fitted_on_settings": float(np.median(ferrs)) if ferrs else None,
                "passes_25pct": bool(np.median(errs) <= 0.25), "queries": len(errs),
                "cached_share": sum(x["cached_tokens"] for x in sys_rounds)
                                / max(1, sum(x["prompt_tokens"] for x in sys_rounds))}
            report["breakdown"][name] = {k: float(np.mean([x[k] for x in parts])) for k in parts[0]}
            report["breakdown"][name]["unexplained"] = 1 - sum(report["breakdown"][name].values())
        # Best case from measured token counts of this job's agents.
        if c:
            for system in ("agent_inline", "agent_tool"):
                first = [x for x in rounds if x["system"] == system and x.get("round") == 1 and x["phase"] == "reply"]
                if not first:
                    continue
                prompt = sum(x["prompt_tokens"] for x in first) / sum(x["requests"] for x in first)
                written = sum(x["out_tokens"] for x in first) / sum(x["requests"] for x in first)
                if system == "agent_inline":
                    best = c["a"] * prompt + c["b"] * written + c["h"]
                else:
                    article = float(np.mean([d for d in _article_tokens()]))
                    # Two calls: the prompt, then the same prompt cached plus the article.
                    best = (c["a"] * (prompt + article) + c["a_c"] * prompt
                            + c["b"] * (written + 10) + 2 * c["h"])
                report["best_case"][system] = {"s_per_article": best, "prompt_tokens": prompt,
                                               "written_tokens": written, "job": tag}

    for agent in [k for k in per_article if k.startswith("agent")]:
        report["speed_ratio"][agent] = {d: per_article[agent] / per_article[d]
                                        for d in per_article if not d.startswith("agent")}
    for k, v in report["best_case"].items():
        v["ratio_to_scan"] = v["s_per_article"] / per_article["scan"] if "scan" in per_article else None
    report["totals"] = totals

    print(f"{'system':20s} {'R':>5s} {'P':>5s} {'F1':>5s} {'s/query':>9s} {'ms/article':>10s}  tuned F1")
    for k, v in totals.items():
        t = v.get("tuned") or {}
        print(f"{k:20s} {v['recall']:5.2f} {v['precision']:5.2f} {v['f1']:5.2f} "
              f"{v['s_per_query']:9.1f} {1000 * v['s_per_article']:10.2f}  "
              + (f"{t['f1']:.2f} at t={t['threshold']:g}" if t else ""))
    for section in ("coefficients", "formula", "breakdown", "best_case", "speed_ratio"):
        print(f"\n{section}:")
        for k, v in report[section].items():
            print(f"  {k}: " + ", ".join(f"{a}={b:.3g}" if isinstance(b, float) else f"{a}={b}"
                                         for a, b in v.items()))
    Path(args.out).write_text(json.dumps(report, indent=1))
    print(f"\nwrote {args.out}")


def _article_tokens() -> list[int]:
    import gzip
    with gzip.open(D.crumb_dir() / "docs.jsonl.gz", "rt") as fh:
        return [json.loads(l)["tokens"] for l in fh]


if __name__ == "__main__":
    main()
