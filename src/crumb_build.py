"""Build the CRUMB collection for the agent-cost study (data/crumb/).

CRUMB (jfkback/crumb) task `set_operation_entity_retrieval`: film and book queries
built from Wikipedia categories with AND, OR and NOT (from QUEST), each with its
matching Wikipedia articles. The design follows Ayesha's builder (aysha branch,
commit 39e080f), cut down to one 10,000-article collection:

  queries     all 47 validation queries ("dev") and 100 evaluation queries ("eval"),
              sampled with seed 839, proportional to (domain, answer-set size).
              Of those, 20 eval queries are the results set and 10 dev queries the
              settings set, drawn the same way; the rest are kept for later.
  collection  every article matching any of the 147 queries, plus random articles
              up to 10,000. A random article is never one that matches any CRUMB
              query or is a QUEST answer, so fewer unlabelled matches slip in.
  length      every article is cut to its first 7,500 Qwen3.5 tokens, a little
              under Kev's trained 7,552, and every system reads the same text.

Needs network access and the `tokenizers` package, so it runs locally:

    pip install tokenizers
    python -m src.crumb_build            # writes data/crumb/
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

CRUMB = "jfkback/crumb"
REVISION = "fba1e85a7e7204ac161ce1781f7b6709d9782733"
TASK = "set_operation_entity_retrieval"
TOKENIZER = "Qwen/Qwen3.5-9B"
TOKENIZER_REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
QUEST_URL = "https://storage.googleapis.com/gresearch/quest/{split}.jsonl"
SEED = 839
N_DOCS = 10_000
CAP_TOKENS = 7_500
N_EVAL, N_RESULTS, N_SETTINGS = 100, 20, 10
R_EDGES = (2, 9)


def fetch(url: str, dest: Path) -> Path:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"[crumb] downloading {url}", flush=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(dest)
    return dest


def crumb_file(name: str, cache: Path) -> Path:
    url = f"https://huggingface.co/datasets/{CRUMB}/resolve/{REVISION}/{TASK}/{name}"
    return fetch(url, cache / REVISION[:8] / name)


def read_queries(path: Path, split: str) -> list[dict]:
    out = []
    for line in path.read_text().splitlines():
        row = json.loads(line)
        meta = json.loads(row["metadata"])
        gold = {q["id"]: q["label"] for q in row["full_document_qrels"] if q["label"] >= 1}
        if gold:
            out.append({"id": row["query_id"], "text": row["query_content"], "split": split,
                        "domain": meta["domain"], "template": meta["template"],
                        "original": meta["original_query"], "gold": gold})
    return out


def stratified(queries: list[dict], n: int, rng: np.random.Generator) -> list[dict]:
    """Sample n queries in proportion to (domain, answer-set size bucket)."""
    strata: dict[tuple, list[dict]] = {}
    for q in sorted(queries, key=lambda q: q["id"]):
        bucket = sum(len(q["gold"]) > e for e in R_EDGES)
        strata.setdefault((q["domain"], bucket), []).append(q)
    quotas = {k: n * len(v) / len(queries) for k, v in strata.items()}
    counts = {k: int(x) for k, x in quotas.items()}
    for k in sorted(quotas, key=lambda k: quotas[k] - counts[k], reverse=True)[: n - sum(counts.values())]:
        counts[k] += 1
    out = []
    for k in sorted(strata):
        chosen = rng.choice(len(strata[k]), size=counts[k], replace=False)
        out += [strata[k][i] for i in sorted(chosen)]
    return out


def quest_answers(originals: set[str], cache: Path) -> set[str]:
    titles: set[str] = set()
    for split in ("train", "val", "test"):
        path = fetch(QUEST_URL.format(split=split), cache / "quest" / f"{split}.jsonl")
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row["original_query"] in originals:
                titles.update(row["docs"])
    return titles


def title_of(text: str) -> str:
    first = text.split("\n", 1)[0]
    return first[2:].strip() if first.startswith("# ") else first.strip()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="data/crumb")
    p.add_argument("--cache", default=str(Path.home() / ".cache" / "crumb_build"))
    args = p.parse_args(argv)
    from tokenizers import Tokenizer

    out, cache = Path(args.out), Path(args.cache)
    tok_path = fetch(f"https://huggingface.co/{TOKENIZER}/resolve/{TOKENIZER_REVISION}/tokenizer.json",
                     cache / "tokenizer" / TOKENIZER_REVISION[:8] / "tokenizer.json")
    tok = Tokenizer.from_file(str(tok_path))

    rng = np.random.default_rng(SEED)
    dev_path, eval_path = crumb_file("val/query_labels.jsonl", cache), crumb_file("eval/query_labels.jsonl", cache)
    dev, pool = read_queries(dev_path, "dev"), read_queries(eval_path, "eval")
    evals = stratified(pool, N_EVAL, rng)
    results = {q["id"] for q in stratified(evals, N_RESULTS, rng)}
    settings = {q["id"] for q in stratified(dev, N_SETTINGS, rng)}
    queries = dev + evals
    for q in queries:
        q["role"] = "results" if q["id"] in results else "settings" if q["id"] in settings else "spare"

    any_gold = {d for q in dev + pool for d in q["gold"]}
    kept_gold = {d for q in queries for d in q["gold"]}
    answers = quest_answers({q["original"] for q in dev + pool}, cache)

    corpus = crumb_file("full_document_corpus.jsonl", cache)
    eligible, seen = [], set()
    with corpus.open() as fh:
        for line in fh:
            row = json.loads(line)
            did = row["document_id"]
            if did in seen:
                continue
            seen.add(did)
            meta = json.loads(row.get("metadata") or "{}")
            title = meta.get("title") or title_of(row["document_content"])
            if did not in any_gold and title not in answers:
                eligible.append(did)
    missing = kept_gold - seen
    if missing:
        raise SystemExit(f"{len(missing)} matching articles are not in the corpus")
    filler = set(rng.permutation(sorted(eligible))[: N_DOCS - len(kept_gold)].tolist())

    docs, written, cut = [], set(), 0
    with corpus.open() as fh:
        for line in fh:
            row = json.loads(line)
            did, text = row["document_id"], row["document_content"]
            if did in written or (did not in kept_gold and did not in filler):
                continue
            written.add(did)
            enc = tok.encode(text, add_special_tokens=False)
            tokens = len(enc.ids)
            if tokens > CAP_TOKENS:
                text = text[: enc.offsets[CAP_TOKENS - 1][1]]
                cut += 1
            docs.append({"id": did, "text": text, "tokens": min(tokens, CAP_TOKENS),
                         "full_tokens": tokens, "match": did in kept_gold})
    docs.sort(key=lambda d: d["id"])
    assert len(docs) == N_DOCS, len(docs)

    out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / "docs.jsonl.gz", "wt") as fh:
        for d in docs:
            fh.write(json.dumps(d) + "\n")
    (out / "queries.json").write_text(json.dumps(queries, indent=1))
    h = hashlib.sha256()
    for d in docs:
        h.update(d["id"].encode())
        h.update(hashlib.sha256(d["text"].encode()).digest())
    toks = np.array([d["tokens"] for d in docs])
    gold_toks = np.array([d["tokens"] for d in docs if d["match"]])
    meta = {"crumb_revision": REVISION, "tokenizer": TOKENIZER,
            "tokenizer_revision": TOKENIZER_REVISION, "seed": SEED, "cap_tokens": CAP_TOKENS,
            "docs": len(docs), "matching_docs": len(kept_gold), "filler_docs": len(filler),
            "cut_docs": cut, "eligible_filler": len(eligible), "quest_answers": len(answers),
            "queries": {r: sum(q["role"] == r for q in queries) for r in ("results", "settings", "spare")},
            "tokens_mean": float(toks.mean()), "tokens_median": float(np.median(toks)),
            "tokens_total": int(toks.sum()), "matching_tokens_median": float(np.median(gold_toks)),
            "text_sha256": h.hexdigest()[:16]}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
