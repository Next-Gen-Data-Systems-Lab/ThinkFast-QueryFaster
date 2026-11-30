"""BM25 and vector search over the collection, one entry per chunk of an article."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import NamedTuple

import bm25s
import numpy as np

CHUNK_CHARS = 2000
EMBED_BATCH = 64
EMBED_REQUESTS = 8
QUERY_PREFIX = (
    "Instruct: Given a web search query, retrieve relevant passages that answer "
    "the query\nQuery:"
)

Embed = Callable[[list[str]], Awaitable[np.ndarray]]


class Chunk(NamedTuple):
    doc_id: str
    line: int
    title: str
    text: str


def chunks(docs: dict[str, str]) -> list[Chunk]:
    """Each article as runs of whole lines of at most CHUNK_CHARS; no text is dropped."""
    out = []
    for doc_id, article in docs.items():
        lines = article.split("\n")
        title = lines[0].removeprefix("# ")
        start, size = 0, 0
        for number, line in enumerate(lines):
            if size and size + len(line) > CHUNK_CHARS:
                out.append(_chunk(doc_id, title, lines, start, number))
                start, size = number, 0
            size += len(line) + 1
        out.append(_chunk(doc_id, title, lines, start, len(lines)))
    return out


def _chunk(doc_id: str, title: str, lines: list[str], start: int, end: int) -> Chunk:
    text = "\n".join(lines[start:end])
    return Chunk(doc_id, start + 1, title, text if start == 0 else f"{title}\n{text}")


def best(scores: np.ndarray, k: int) -> list[int]:
    """Positions of the k highest scores, highest first."""
    k = max(1, min(k, len(scores)))
    top = np.argpartition(-scores, k - 1)[:k]
    return top[np.argsort(-scores[top], kind="stable")].tolist()


def listing(entries: list[Chunk], scores: np.ndarray, order: list[int]) -> list[str]:
    return [
        f"{scores[i]:.4f}\t{entries[i].doc_id}.txt:{entries[i].line}\t{entries[i].title}"
        for i in order
    ]


class Bm25:
    def __init__(self, entries: list[Chunk]) -> None:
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


async def embed_chunks(entries: list[Chunk], embed: Embed) -> np.ndarray:
    texts = [e.text for e in entries]
    batches = [texts[i : i + EMBED_BATCH] for i in range(0, len(texts), EMBED_BATCH)]
    limit = asyncio.Semaphore(EMBED_REQUESTS)

    async def one(batch: list[str]) -> np.ndarray:
        async with limit:
            return await embed(batch)

    return np.concatenate(await asyncio.gather(*(one(b) for b in batches)))
