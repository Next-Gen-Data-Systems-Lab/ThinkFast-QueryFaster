from dataclasses import dataclass
from pathlib import Path

import bm25s
import numpy as np
import Stemmer
import torch

from findall.config import Rank
from findall.data import Corpus


@dataclass(frozen=True)
class Index:
    bm25: bm25s.BM25
    doc_embeddings: torch.Tensor


def _tokens(texts: list[str]) -> list[list[str]]:
    return bm25s.tokenize(
        texts,
        stopwords="en",
        stemmer=Stemmer.Stemmer("english"),
        return_ids=False,
        show_progress=False,
    )


def save_index(
    corpus: Corpus, doc_embeddings: np.ndarray, k1: float, b: float, index_dir: Path
) -> None:
    bm25 = bm25s.BM25(k1=k1, b=b)
    bm25.index(_tokens(corpus.texts), show_progress=False)
    bm25.save(index_dir / "bm25", show_progress=False)
    np.save(index_dir / "doc_embeddings.npy", doc_embeddings.astype(np.float16))


def load_index(index_dir: Path) -> Index:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    embeddings = np.load(index_dir / "doc_embeddings.npy").astype(np.float32)
    return Index(
        bm25=bm25s.BM25.load(index_dir / "bm25", show_progress=False),
        doc_embeddings=torch.from_numpy(embeddings).to(device),
    )


def _positions(scores: np.ndarray) -> np.ndarray:
    positions = np.empty(len(scores), dtype=np.int64)
    positions[np.argsort(-scores, kind="stable")] = np.arange(len(scores))
    return positions


def ranking(
    index: Index, text: str, embedding: np.ndarray, mask: np.ndarray, config: Rank
) -> np.ndarray:
    """Document indices inside the mask, best first."""
    members = np.flatnonzero(mask)
    query = torch.from_numpy(embedding).to(index.doc_embeddings.device)
    dense = (index.doc_embeddings @ query).cpu().numpy()[members]
    sparse = index.bm25.get_scores(_tokens([text])[0])[members]
    if config.fusion == "dense":
        fused = dense
    elif config.fusion == "bm25":
        fused = sparse
    elif config.fusion == "rrf":
        fused = 1 / (config.rrf_constant + _positions(dense)) + 1 / (
            config.rrf_constant + _positions(sparse)
        )
    else:
        raise ValueError(f"unknown fusion {config.fusion!r}")
    return members[np.argsort(-fused, kind="stable")]
