import argparse
import asyncio
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from findall import agent, data, judge, report, retrieval, rows
from findall.config import Config, load
from findall.engine import VllmEngine


@dataclass(frozen=True)
class Session:
    config: Config
    engine: VllmEngine | None


def _index_dir(config: Config) -> Path:
    return Path(config.data_dir) / "index"


def _rankings_dir(config: Config) -> Path:
    return Path(config.data_dir) / "rankings"


async def _identity(config: Config, engine, corpus, queries) -> dict:
    fingerprint = data.fingerprint(corpus, queries)
    return rows.identity(config, await engine.version(), fingerprint)


async def build(session: Session) -> None:
    data.build(session.config.build, Path(session.config.data_dir))


async def index(session: Session) -> None:
    config, engine = session.config, session.engine
    data_dir = Path(config.data_dir)
    corpus = data.load_corpus(data_dir, config.cap_tokens)
    queries = data.load_queries(data_dir, "dev") + data.load_queries(data_dir, "eval")
    started = time.perf_counter()
    batches = [
        await engine.embed(corpus.texts[start : start + config.index.embed_batch])
        for start in range(0, len(corpus.texts), config.index.embed_batch)
    ]
    _index_dir(config).mkdir(parents=True, exist_ok=True)
    retrieval.save_index(
        corpus,
        np.concatenate(batches),
        config.index.bm25_k1,
        config.index.bm25_b,
        _index_dir(config),
    )
    build_s = time.perf_counter() - started
    texts = [config.index.query_instruction.format(query=query.text) for query in queries]
    embeddings = await engine.embed(texts)
    np.savez(
        _index_dir(config) / "queries.npz",
        **{query.query_id: vector for query, vector in zip(queries, embeddings, strict=True)},
    )
    identity = await _identity(config, engine, corpus, queries)
    rows.Writer(Path(config.results_dir) / f"{config.run}.jsonl").write(
        {**identity, "arm": "index", "n_docs": len(corpus.texts), "wall_s": build_s}
    )


async def rank(session: Session) -> None:
    config = session.config
    data_dir = Path(config.data_dir)
    corpus = data.load_corpus(data_dir, config.cap_tokens)
    loaded = retrieval.load_index(_index_dir(config))
    embeddings = np.load(_index_dir(config) / "queries.npz")
    _rankings_dir(config).mkdir(parents=True, exist_ok=True)
    for query in data.load_queries(data_dir, "dev") + data.load_queries(data_dir, "eval"):
        rankings = {
            str(size): retrieval.ranking(
                loaded,
                query.text,
                embeddings[query.query_id],
                data.corpus_mask(corpus, query, size),
                config.rank,
            )
            for size in config.rank.corpus_sizes
        }
        np.savez(_rankings_dir(config) / f"{query.query_id}.npz", **rankings)


async def judge_task(session: Session) -> None:
    config, engine = session.config, session.engine
    data_dir, results_dir = Path(config.data_dir), Path(config.results_dir)
    corpus = data.load_corpus(data_dir, config.cap_tokens)
    queries = data.load_queries(data_dir, config.judge.split)
    if config.judge.query_ids:
        queries = [query for query in queries if query.query_id in config.judge.query_ids]
    cache = judge.DecisionCache(results_dir / config.judge.cache)
    pairs = judge.wanted_pairs(config.judge, queries, corpus, results_dir, _rankings_dir(config))
    stats = await judge.judge_pairs(
        engine, cache, queries, corpus, pairs, config.judge.instruction, config.judge.concurrency
    )
    identity = await _identity(config, engine, corpus, queries)
    rows.Writer(results_dir / f"{config.run}.jsonl").write({**identity, "arm": "scan", **stats})


async def agent_task(session: Session) -> None:
    config, engine = session.config, session.engine
    data_dir, results_dir = Path(config.data_dir), Path(config.results_dir)
    corpus = data.load_corpus(data_dir, config.cap_tokens)
    queries = agent.select_queries(
        data.load_queries(data_dir, config.agent.split), config.agent.query_limit
    )
    uses_judge = config.agent.answer == "verdicts"
    world = agent.World(
        corpus=corpus,
        position=corpus.position(),
        index=retrieval.load_index(_index_dir(config)),
        rank=config.rank,
        query_instruction=config.index.query_instruction,
        judge_cache=judge.DecisionCache(results_dir / config.agent.judge_cache)
        if uses_judge
        else None,
    )
    summary_path = results_dir / f"{config.run}.jsonl"
    done = {(row["query_id"], row["seed"]) for row in rows.read(summary_path)}
    identity = await _identity(config, engine, corpus, queries)
    await agent.run_workload(
        engine,
        world,
        config.agent,
        queries,
        done,
        identity,
        rows.Writer(summary_path),
        rows.Writer(results_dir / f"{config.run}.steps.jsonl"),
    )


async def report_task(session: Session) -> None:
    config = session.config
    data_dir, results_dir = Path(config.data_dir), Path(config.results_dir)
    corpus = data.load_corpus(data_dir, config.cap_tokens)
    queries = {query.query_id: query for query in data.load_queries(data_dir, config.report.split)}
    cache = judge.DecisionCache(results_dir / config.report.judge_cache)
    per_query = rows.Writer(results_dir / f"{config.run}.queries.jsonl")
    all_cells = []
    for run_name in config.report.agent_runs:
        run_rows = report.run_rows(config, run_name, queries, corpus, cache, _rankings_dir(config))
        for row in run_rows:
            per_query.write(row)
        all_cells += report.cells(run_rows, config)
    cells = rows.Writer(results_dir / f"{config.run}.cells.jsonl")
    for cell in report.decide(all_cells, config.report.primary):
        cells.write(cell)


TASKS = {
    "build": build,
    "index": index,
    "rank": rank,
    "judge": judge_task,
    "agent": agent_task,
    "report": report_task,
}


def run(config: Config) -> None:
    engine = VllmEngine(config.engine) if config.engine else None
    asyncio.run(TASKS[config.task](Session(config, engine)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    run(load(parser.parse_args().config))


if __name__ == "__main__":
    main()
