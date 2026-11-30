import json
from pathlib import Path

import polars as pl

SIZE = 10_000


def build(crumb: Path, out: Path) -> None:
    docs = pl.read_parquet(crumb / "docs.parquet")
    queries = read_rows(crumb / "queries.jsonl")
    gold = {doc_id for query in queries for doc_id in query["gold"]}
    keep = docs.filter(
        pl.col("doc_id").is_in(gold) | (pl.col("base_rank") < SIZE - len(gold))
    )
    assert keep.height == SIZE
    out.mkdir(parents=True, exist_ok=True)
    keep.select("doc_id", "text").sort("doc_id").write_parquet(out / "docs.parquet")
    with (out / "queries.jsonl").open("w") as f:
        for query in queries:
            f.write(
                json.dumps({key: query[key] for key in ("query_id", "text", "split")})
                + "\n"
            )


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return [json.loads(line) for line in f]


class Rows:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(exist_ok=True)
        self.file = path.open("a")

    def write(self, row: dict) -> None:
        self.file.write(json.dumps(row) + "\n")
        self.file.flush()


def load_docs(collection: Path) -> dict[str, str]:
    docs = pl.read_parquet(collection / "docs.parquet")
    return dict(zip(docs["doc_id"], docs["text"], strict=True))


def load_queries(collection: Path, split: str, limit: int) -> list[dict]:
    return [q for q in read_rows(collection / "queries.jsonl") if q["split"] == split][
        :limit
    ]


def write_articles(docs: dict[str, str], directory: Path) -> None:
    directory.mkdir(parents=True)
    for doc_id, text in docs.items():
        path = directory / f"{doc_id}.txt"
        path.write_text(text)
        path.chmod(0o444)
    directory.chmod(0o555)
