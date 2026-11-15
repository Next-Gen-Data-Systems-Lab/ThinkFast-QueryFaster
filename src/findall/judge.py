import asyncio
import time
from pathlib import Path

import numpy as np

from findall import rows
from findall.config import Judge
from findall.data import Corpus, Query

QUESTIONS_PER_REQUEST = 64


class DecisionCache:
    def __init__(self, path: Path) -> None:
        self.p_yes = {(row["query_id"], row["doc_id"]): row["p_yes"] for row in rows.read(path)}
        self.writer = rows.Writer(path)

    def get(self, query_id: str, doc_id: str) -> float | None:
        return self.p_yes.get((query_id, doc_id))

    def add(self, query_id: str, doc_id: str, p_yes: float, label_mass: float) -> None:
        self.p_yes[(query_id, doc_id)] = p_yes
        self.writer.write(
            {"query_id": query_id, "doc_id": doc_id, "p_yes": p_yes, "label_mass": label_mass}
        )


def wanted_pairs(
    config: Judge, queries: list[Query], corpus: Corpus, results_dir: Path, rankings_dir: Path
) -> set[tuple[str, int]]:
    position = corpus.position()
    pairs: set[tuple[str, int]] = set()
    for query in queries:
        doc_indices: set[int] = set()
        if config.gold:
            doc_indices.update(position[doc_id] for doc_id in query.gold)
        if config.base_size:
            doc_indices.update(np.flatnonzero(corpus.base_rank < config.base_size).tolist())
        if config.top_k:
            ranked = np.load(rankings_dir / f"{query.query_id}.npz")[str(config.top_corpus_size)]
            doc_indices.update(ranked[: config.top_k].tolist())
        pairs.update((query.query_id, i) for i in doc_indices)
    query_ids = {query.query_id for query in queries}
    for run in config.returned_from:
        for step in rows.read(results_dir / f"{run}.steps.jsonl"):
            if step["query_id"] in query_ids:
                pairs.update((step["query_id"], position[d]) for d in step["returned"])
    return pairs


async def judge_pairs(
    engine,
    cache: DecisionCache,
    queries: list[Query],
    corpus: Corpus,
    pairs: set[tuple[str, int]],
    instruction: str,
    concurrency: int,
) -> dict:
    """Judge every pair not yet cached, sharing one request per document."""
    by_id = {query.query_id: query for query in queries}
    by_doc: dict[int, list[str]] = {}
    for query_id, doc_index in sorted(pairs):
        if cache.get(query_id, corpus.doc_ids[doc_index]) is None:
            by_doc.setdefault(doc_index, []).append(query_id)
    requests = [
        (doc_index, query_ids[start : start + QUESTIONS_PER_REQUEST])
        for doc_index, query_ids in by_doc.items()
        for start in range(0, len(query_ids), QUESTIONS_PER_REQUEST)
    ]
    limit = asyncio.Semaphore(concurrency)
    input_tokens = 0

    async def decide(doc_index: int, query_ids: list[str]) -> None:
        nonlocal input_tokens
        questions = [instruction.format(query=by_id[query_id].text) for query_id in query_ids]
        async with limit:
            decisions = await engine.decide(corpus.texts[doc_index], questions)
        input_tokens += decisions.input_tokens
        for query_id, p_yes, mass in zip(
            query_ids, decisions.p_yes, decisions.label_mass, strict=True
        ):
            cache.add(query_id, corpus.doc_ids[doc_index], p_yes, mass)

    started = time.perf_counter()
    await asyncio.gather(*(decide(doc_index, query_ids) for doc_index, query_ids in requests))
    return {
        "n_docs_scored": sum(len(query_ids) for _, query_ids in requests),
        "n_requests": len(requests),
        "input_tokens": input_tokens,
        "wall_s": time.perf_counter() - started,
    }
