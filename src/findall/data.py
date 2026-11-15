import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx
import numpy as np
import polars as pl
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from findall.config import Build

CRUMB = "jfkback/crumb"
TASK = "set_operation_entity_retrieval"
QUEST_URL = "https://storage.googleapis.com/gresearch/quest/{split}.jsonl"
NOT_IN_BASE = np.iinfo(np.int32).max
R_BUCKET_EDGES = (2, 9)


@dataclass(frozen=True)
class Query:
    query_id: str
    text: str
    split: str
    half: str
    domain: str
    template: str
    gold: dict[str, int]


@dataclass(frozen=True)
class Corpus:
    doc_ids: list[str]
    texts: list[str]
    n_tokens: np.ndarray
    base_rank: np.ndarray
    tokenizer: Tokenizer

    def position(self) -> dict[str, int]:
        return {doc_id: i for i, doc_id in enumerate(self.doc_ids)}


def load_queries(data_dir: Path, split: str) -> list[Query]:
    lines = (data_dir / "queries.jsonl").read_text().splitlines()
    queries = [Query(**json.loads(line)) for line in lines]
    return [q for q in queries if q.split == split]


def load_corpus(data_dir: Path, cap_tokens: int) -> Corpus:
    docs = pl.read_parquet(data_dir / "docs.parquet")
    tokenizer = Tokenizer.from_file(str(data_dir / "tokenizer.json"))
    texts, n_tokens = [], []
    for text, encoding in zip(
        docs["text"],
        tokenizer.encode_batch(docs["text"].to_list(), add_special_tokens=False),
        strict=True,
    ):
        kept = min(len(encoding.ids), cap_tokens)
        texts.append(text[: encoding.offsets[kept - 1][1]] if kept else "")
        n_tokens.append(kept)
    return Corpus(
        doc_ids=docs["doc_id"].to_list(),
        texts=texts,
        n_tokens=np.array(n_tokens),
        base_rank=docs["base_rank"].to_numpy(),
        tokenizer=tokenizer,
    )


def count_tokens(corpus: Corpus, text: str) -> int:
    return len(corpus.tokenizer.encode(text, add_special_tokens=False).ids)


def head(corpus: Corpus, doc_index: int, n_tokens: int) -> str:
    text = corpus.texts[doc_index]
    if n_tokens >= corpus.n_tokens[doc_index]:
        return text
    offsets = corpus.tokenizer.encode(text, add_special_tokens=False).offsets
    return text[: offsets[n_tokens - 1][1]] if n_tokens else ""


def title(corpus: Corpus, doc_index: int) -> str:
    return corpus.texts[doc_index].split("\n", 1)[0].lstrip("# ")


def corpus_mask(corpus: Corpus, query: Query, corpus_size: int) -> np.ndarray:
    is_gold = np.array([doc_id in query.gold for doc_id in corpus.doc_ids])
    return (corpus.base_rank < corpus_size) | is_gold


def fingerprint(corpus: Corpus, queries: list[Query]) -> str:
    digest = hashlib.sha256()
    for doc_id, rank in zip(corpus.doc_ids, corpus.base_rank, strict=True):
        digest.update(f"{doc_id}:{rank};".encode())
    for query in sorted(queries, key=lambda q: q.query_id):
        digest.update(f"{query.query_id}:{sorted(query.gold.items())};".encode())
    return digest.hexdigest()[:16]


def r_bucket(n_gold: int) -> int:
    return sum(n_gold > edge for edge in R_BUCKET_EDGES)


def sample_eval_queries(queries: list[Query], n: int, rng: np.random.Generator) -> list[Query]:
    """Proportional stratified sample by (domain, R bucket), split into halves A and B."""
    strata: dict[tuple[str, int], list[Query]] = {}
    for query in sorted(queries, key=lambda q: q.query_id):
        strata.setdefault((query.domain, r_bucket(len(query.gold))), []).append(query)
    quotas = {key: n * len(members) / len(queries) for key, members in strata.items()}
    counts = {key: int(quota) for key, quota in quotas.items()}
    by_remainder = sorted(quotas, key=lambda key: quotas[key] - counts[key], reverse=True)
    for key in by_remainder[: n - sum(counts.values())]:
        counts[key] += 1
    sampled = []
    for key in sorted(strata):
        chosen = rng.choice(len(strata[key]), size=counts[key], replace=False)
        sampled += [strata[key][i] for i in sorted(chosen)]
    halves = rng.permutation(len(sampled)) % 2
    return [
        Query(**{**asdict(query), "half": "AB"[half]})
        for query, half in zip(sampled, halves, strict=True)
    ]


def _crumb_file(name: str, revision: str) -> Path:
    return Path(hf_hub_download(CRUMB, f"{TASK}/{name}", repo_type="dataset", revision=revision))


def _read_queries(path: Path, split: str) -> list[Query]:
    queries = []
    for line in path.read_text().splitlines():
        row = json.loads(line)
        meta = json.loads(row["metadata"])
        gold = {q["id"]: q["label"] for q in row["full_document_qrels"] if q["label"] >= 1}
        if gold:
            queries.append(
                Query(
                    query_id=row["query_id"],
                    text=row["query_content"],
                    split=split,
                    half="",
                    domain=meta["domain"],
                    template=meta["template"],
                    gold=gold,
                )
            )
    return queries


def _original_queries(path: Path) -> set[str]:
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return {json.loads(row["metadata"])["original_query"] for row in rows}


def _quest_answer_titles(original_queries: set[str]) -> set[str]:
    titles: set[str] = set()
    for split in ("train", "val", "test"):
        response = httpx.get(QUEST_URL.format(split=split), timeout=120)
        response.raise_for_status()
        for line in response.text.splitlines():
            row = json.loads(line)
            if row["original_query"] in original_queries:
                titles.update(row["docs"])
    return titles


def build(config: Build, data_dir: Path) -> None:
    rng = np.random.default_rng(config.seed)
    dev_path = _crumb_file("val/query_labels.jsonl", config.revision)
    eval_path = _crumb_file("eval/query_labels.jsonl", config.revision)
    dev = _read_queries(dev_path, "dev")
    pool = _read_queries(eval_path, "eval")
    queries = dev + sample_eval_queries(pool, config.eval_queries, rng)
    gold_ids = {doc_id for query in dev + pool for doc_id in query.gold}
    kept_gold = {doc_id for query in queries for doc_id in query.gold}
    answer_titles = _quest_answer_titles(_original_queries(dev_path) | _original_queries(eval_path))

    corpus_path = _crumb_file("full_document_corpus.jsonl", config.revision)
    eligible: set[str] = set()
    with corpus_path.open() as lines:
        for line in lines:
            row = json.loads(line)
            title = json.loads(row["metadata"])["title"]
            if row["document_id"] not in gold_ids and title not in answer_titles:
                eligible.add(row["document_id"])
    base = rng.permutation(sorted(eligible))[: config.base_size]
    base_rank = {doc_id: rank for rank, doc_id in enumerate(base)}

    rows = []
    written: set[str] = set()
    with corpus_path.open() as lines:
        for line in lines:
            row = json.loads(line)
            doc_id = row["document_id"]
            if (doc_id in base_rank or doc_id in kept_gold) and doc_id not in written:
                written.add(doc_id)
                rows.append(
                    {
                        "doc_id": doc_id,
                        "text": row["document_content"],
                        "base_rank": base_rank.get(doc_id, NOT_IN_BASE),
                    }
                )
    rows.sort(key=lambda row: row["doc_id"])

    data_dir.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema_overrides={"base_rank": pl.Int32}).write_parquet(
        data_dir / "docs.parquet"
    )
    (data_dir / "queries.jsonl").write_text(
        "".join(json.dumps(asdict(query)) + "\n" for query in queries)
    )
    Tokenizer.from_pretrained(config.tokenizer).save(str(data_dir / "tokenizer.json"))
