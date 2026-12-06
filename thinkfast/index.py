"""BM25 and vector search over the collection, one entry per whole article."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import NamedTuple

import bm25s
import numpy as np

EMBED_BATCH = 64
EMBED_REQUESTS = 8
QUERY_PREFIX = (
    "Instruct: Given a web search query, retrieve relevant passages that answer "
    "the query\nQuery:"
)

Embed = Callable[[list[str]], Awaitable[np.ndarray]]


class Article(NamedTuple):
    doc_id: str
    title: str
    text: str


def articles(docs: dict[str, str]) -> list[Article]:
    """Every article whole, as it is in the collection."""
    return [
        Article(doc_id, text.split("\n", 1)[0].removeprefix("# "), text)
        for doc_id, text in docs.items()
    ]


def best(scores: np.ndarray, k: int) -> list[int]:
    """Positions of the k highest scores, highest first."""
    k = max(1, min(k, len(scores)))
    top = np.argpartition(-scores, k - 1)[:k]
    return top[np.argsort(-scores[top], kind="stable")].tolist()


def listing(entries: list[Article], scores: np.ndarray, order: list[int]) -> list[str]:
    return [
        f"{scores[i]:.4f}\t{entries[i].doc_id}.txt\t{entries[i].title}" for i in order
    ]


def judged_listing(
    entries: list[Article], order: list[int], chance: dict[str, float]
) -> list[str]:
    """One line per article, most probable match first; ties keep the ranked order."""
    ranked = sorted(order, key=lambda i: -chance[entries[i].doc_id])
    return [
        f"{chance[entries[i].doc_id]:.3f}\t{entries[i].doc_id}.txt\t{entries[i].title}"
        for i in ranked
    ]


class Bm25:
    def __init__(self, entries: list[Article]) -> None:
        self.ranker = bm25s.BM25()
        tokens = bm25s.tokenize([e.text for e in entries], show_progress=False)
        self.ranker.index(tokens, show_progress=False)
        self.size = len(entries)

    async def scores(self, query: str) -> np.ndarray:
        tokens = bm25s.tokenize(query, show_progress=False)
        found, scores = self.ranker.retrieve(tokens, k=self.size, show_progress=False)
        ranked = np.zeros(self.size, dtype=np.float32)
        ranked[found[0]] = scores[0]
        return ranked


class Vectors:
    def __init__(self, vectors: np.ndarray, embed: Embed) -> None:
        self.vectors, self.embed = vectors, embed

    async def scores(self, query: str) -> np.ndarray:
        return self.vectors @ (await self.embed([f"{QUERY_PREFIX}{query}"]))[0]


async def embed_all(entries: list[Article], embed: Embed) -> np.ndarray:
    texts = [e.text for e in entries]
    batches = [texts[i : i + EMBED_BATCH] for i in range(0, len(texts), EMBED_BATCH)]
    limit = asyncio.Semaphore(EMBED_REQUESTS)

    async def one(batch: list[str]) -> np.ndarray:
        async with limit:
            return await embed(batch)

    return np.concatenate(await asyncio.gather(*(one(b) for b in batches)))
