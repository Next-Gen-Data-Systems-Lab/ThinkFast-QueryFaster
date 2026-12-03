import argparse
import asyncio
import hashlib
import os
import shutil
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from functools import partial
from itertools import pairwise
from pathlib import Path

import httpx
import numpy as np

from thinkfast import classify, data, engine, index, score, search, shell

CRUMB = Path("data/crumb")
COLLECTION = Path("data/collection")
RESULTS = Path("results")
ARTICLES = Path("articles")
WORK = Path("work")
VECTORS = Path("index/vectors.npy")
JEV = Path("JEV-9B")
MODELS = {"qwen": "Qwen/Qwen3.5-9B", "kev": "kev-latest"}


def settings(args: argparse.Namespace) -> dict:
    """What a write-up needs to describe a run: arguments, prompts, limits, job, data."""
    docs = (COLLECTION / "docs.parquet").read_bytes()
    return {
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "args": {
            k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()
        },
        "job": {k: v for k, v in os.environ.items() if k.startswith("JOB_")},
        "collection_sha256": hashlib.sha256(docs).hexdigest(),
        "constants": {
            module.__name__: {k: v for k, v in vars(module).items() if k.isupper()}
            for module in (classify, data, engine, index, score, search, shell)
        },
        "agent": search.setup(args.indexes) if args.command == "search" else None,
    }


def article_files() -> Path:
    articles = ARTICLES.resolve()
    if not articles.exists():
        data.write_articles(data.load_docs(COLLECTION), articles)
    return articles


def chat(client: httpx.AsyncClient, args: argparse.Namespace) -> Callable:
    return partial(
        engine.chat,
        client,
        MODELS["qwen"],
        thinking=args.thinking,
        cache_salt=args.name,
    )


async def rankers(
    args: argparse.Namespace, client: httpx.AsyncClient, entries: list[index.Chunk]
) -> tuple[dict, dict]:
    """The search indexes this run gives the agent, and what building them took."""
    built, started = {}, time.perf_counter()
    if "bm25" in args.indexes:
        built["bm25"] = index.Bm25(entries).scores
    if "vector" in args.indexes:
        embed = partial(engine.embed, client)
        if not VECTORS.exists():
            VECTORS.parent.mkdir(exist_ok=True)
            np.save(VECTORS, await index.embed_chunks(entries, embed))
        vectors = np.load(VECTORS)
        assert len(vectors) == len(entries)
        built["vector"] = index.Vectors(vectors, embed).scores
    return built, {"chunks": len(entries), "index_s": time.perf_counter() - started}


async def run_search(args: argparse.Namespace) -> None:
    """The search agent: one conversation per query over the whole collection."""
    path = RESULTS / f"{args.name}.jsonl"
    done = {row["query_id"] for row in data.read_rows(path)}
    queries = data.load_queries(COLLECTION, args.split, args.queries)
    entries = index.chunks(data.load_docs(COLLECTION))
    articles = article_files()
    rows, steps = data.Rows(path), data.Rows(RESULTS / f"{args.name}.steps.jsonl")
    limit = asyncio.Semaphore(args.concurrency)
    async with engine.connect() as client:
        ask = chat(client, args)
        built, building = await rankers(args, client, entries)

        async def one(query: dict) -> None:
            work = (WORK / args.name / query["query_id"]).resolve()
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            async with limit:
                started = time.perf_counter()
                result, step_rows = await search.run(
                    ask, query["text"], articles, work, entries, built
                )
                seconds = time.perf_counter() - started
            for i, row in enumerate(step_rows):
                steps.write({"query_id": query["query_id"], "step": i, **row})
            rows.write({"query_id": query["query_id"], **result, "seconds": seconds})
            print(
                f"{args.name} {query['query_id']} {result['end']} {seconds:.1f} s",
                flush=True,
            )

        before = await engine.totals(client)
        started = time.perf_counter()
        await asyncio.gather(*(one(q) for q in queries if q["query_id"] not in done))
        after = await engine.totals(client)
    data.Rows(RESULTS / f"{args.name}.runs.jsonl").write(
        {
            "concurrency": args.concurrency,
            "seconds": time.perf_counter() - started,
            **building,
            **{name: after[name] - before[name] for name in after},
        }
    )


def busy_seconds(samples: list[tuple[float, float]], start: float, end: float) -> float:
    """GPU busy seconds between start and end, from (time, utilisation %) samples: each
    sample's utilisation holds until the next one."""
    busy = 0.0
    for (t, used), (t_next, _) in pairwise(samples):
        overlap = min(t_next, end) - max(t, start)
        busy += max(overlap, 0.0) * used / 100
    return busy


async def run_embed(args: argparse.Namespace) -> None:
    """What the vector index costs: embedding the collection, then each search query the
    agents issued, one at a time as in a search step. GPU busy time comes from NVML."""
    import threading

    import pynvml

    pynvml.nvmlInit()
    device = pynvml.nvmlDeviceGetHandleByIndex(int(os.environ["CUDA_VISIBLE_DEVICES"]))
    samples, stop = [], threading.Event()

    def poll() -> None:
        while not stop.is_set():
            used = pynvml.nvmlDeviceGetUtilizationRates(device).gpu
            samples.append((time.perf_counter(), float(used)))
            stop.wait(0.02)

    threading.Thread(target=poll, daemon=True).start()
    entries = index.chunks(data.load_docs(COLLECTION))
    queries = [row["query"] for row in data.read_rows(args.search_queries)]
    rows = data.Rows(RESULTS / f"{args.name}.jsonl")
    metrics = httpx.AsyncClient(
        base_url=engine.EMBED_URL.removesuffix("/v1/embeddings")
    )
    async with engine.connect() as client, metrics:
        embed = partial(engine.embed, client)

        async def phase(name: str, work: Awaitable, **fields) -> object:
            before, started = await engine.totals(metrics), time.perf_counter()
            result = await work
            ended, after = time.perf_counter(), await engine.totals(metrics)
            await asyncio.sleep(0.1)
            rows.write(
                {
                    "phase": name,
                    **fields,
                    "seconds": ended - started,
                    "gpu_busy_s": busy_seconds(samples, started, ended),
                    **{k: after[k] - before[k] for k in after},
                }
            )
            return result

        for repeat in range(args.repeats):
            vectors = await phase(
                "collection",
                index.embed_chunks(entries, embed),
                repeat=repeat,
                chunks=len(entries),
            )

        async def each(rank: Callable) -> None:
            for query in queries:
                await rank(query)

        rank = index.Vectors(vectors, embed).scores
        await phase("queries", each(rank), queries=len(queries))
    stop.set()


def select(args: argparse.Namespace) -> tuple[list[dict], dict[str, str]]:
    docs = data.load_docs(COLLECTION)
    if args.docs:
        docs = {doc_id: docs[doc_id] for doc_id in args.docs.read_text().split()}
    return data.load_queries(COLLECTION, args.split, args.queries), docs


async def sweep(
    args: argparse.Namespace,
    client: httpx.AsyncClient,
    queries: list[dict],
    doc_ids: list[str],
    one: Callable[[dict, str], Awaitable[dict]],
) -> None:
    """Run `one` for every (query, article) not yet in the results, one query at a time."""
    path = RESULTS / f"{args.name}.jsonl"
    done = {(row["query_id"], row["doc_id"]) for row in data.read_rows(path)}
    rows, runs = data.Rows(path), data.Rows(RESULTS / f"{args.name}.runs.jsonl")
    limit = asyncio.Semaphore(args.concurrency)
    measured = args.model != "kev"

    async def bounded(query: dict, doc_id: str) -> None:
        async with limit:
            row = await one(query, doc_id)
        rows.write({"query_id": query["query_id"], "doc_id": doc_id, **row})

    for query in queries:
        pending = [d for d in doc_ids if (query["query_id"], d) not in done]
        before = await engine.totals(client) if measured else {}
        started = time.perf_counter()
        await asyncio.gather(*(bounded(query, doc_id) for doc_id in pending))
        seconds = time.perf_counter() - started
        after = await engine.totals(client) if measured else {}
        runs.write(
            {
                "query_id": query["query_id"],
                "articles": len(pending),
                "concurrency": args.concurrency,
                "seconds": seconds,
                **{name: after[name] - before[name] for name in after},
            }
        )
        print(
            f"{args.name} {query['query_id']} {len(pending)} articles {seconds:.1f} s",
            flush=True,
        )


async def run_classify(args: argparse.Namespace) -> None:
    """The agent model judging one given article per conversation, for the speed ratio."""
    queries, docs = select(args)
    articles = article_files()
    steps = data.Rows(RESULTS / f"{args.name}.steps.jsonl")
    async with engine.connect() as client:
        ask = chat(client, args)

        async def one(query: dict, doc_id: str) -> dict:
            started = time.perf_counter()
            match, step_rows = await classify.classify(
                ask, query["text"], doc_id, articles
            )
            for row in step_rows:
                steps.write({"query_id": query["query_id"], "doc_id": doc_id, **row})
            return {"match": match, "seconds": time.perf_counter() - started}

        await sweep(args, client, queries, list(docs), one)


async def run_decide(args: argparse.Namespace) -> None:
    queries, docs = select(args)
    async with engine.connect() as client:
        if args.model == "jev":
            decide = partial(engine.jev, client, engine.load_jev_head(JEV))
        else:
            decide = partial(engine.systemone, client, MODELS[args.model])

        async def one(query: dict, doc_id: str) -> dict:
            return await decide(
                docs[doc_id], engine.QUESTION.format(query=query["text"])
            )

        await sweep(args, client, queries, list(docs), one)


def report(args: argparse.Namespace) -> None:
    """Per query: recall on the listed matches and the number of yes answers.

    For an agent with search indexes, also the recall of everything its searches returned.
    """
    gold = {
        q["query_id"]: set(q["gold"]) for q in data.read_rows(CRUMB / "queries.jsonl")
    }
    rows = data.read_rows(RESULTS / f"{args.name}.jsonl")
    returned: dict[str, set[str]] = {}
    for step in data.read_rows(RESULTS / f"{args.name}.steps.jsonl"):
        hits = {doc_id for doc_id, _ in step.get("hits", [])}
        returned.setdefault(step["query_id"], set()).update(hits)
    if "matches" in rows[0]:
        answered = {row["query_id"]: set(row["matches"]) for row in rows}
        collection = frozenset(data.load_docs(COLLECTION))
        judged = dict.fromkeys(answered, collection)
    else:
        cutoff = 0.0
        if "p_yes" in rows[0]:
            practice = data.read_rows(RESULTS / f"{args.cutoff_from}.jsonl")
            scores = [
                r["p_yes"] for r in practice if r["doc_id"] in gold[r["query_id"]]
            ]
            cutoff = score.cutoff(np.array(scores))
            print(f"cut-off: {cutoff:.4f}")
        answered, judged = {}, {}
        for row in rows:
            judged.setdefault(row["query_id"], set()).add(row["doc_id"])
            if row.get("match") == "yes" or row.get("p_yes", -1) >= cutoff:
                answered.setdefault(row["query_id"], set()).add(row["doc_id"])
    for query_id, doc_ids in judged.items():
        listed = gold[query_id] & doc_ids
        yes = answered.get(query_id, set())
        line = f"{query_id} recall {score.recall(yes, listed):.3f} yes {len(yes)}"
        if returned.get(query_id):
            line += f" returned {score.recall(returned[query_id], listed):.3f}"
        print(line)


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    report_parser = commands.add_parser("report")
    report_parser.add_argument("--name", required=True)
    report_parser.add_argument(
        "--cutoff-from", help="practice run that sets a decision model's cut-off"
    )
    for command in ("search", "classify", "decide"):
        sub = commands.add_parser(command)
        sub.add_argument("--name", required=True)
        sub.add_argument("--split", choices=("dev", "eval"), required=True)
        sub.add_argument("--queries", type=int, required=True)
        sub.add_argument("--concurrency", type=int, required=True)
        if command == "decide":
            sub.add_argument("--model", choices=("qwen", "jev", "kev"), required=True)
        else:
            sub.add_argument("--thinking", action="store_true")
            sub.set_defaults(model="qwen")
        if command == "search":
            sub.add_argument("--indexes", nargs="*", choices=search.INDEXES, default=[])
        else:
            sub.add_argument("--docs", type=Path)
    embed_parser = commands.add_parser("embed")
    embed_parser.add_argument("--name", required=True)
    embed_parser.add_argument("--search-queries", type=Path, required=True)
    embed_parser.add_argument("--repeats", type=int, required=True)
    embed_parser.set_defaults(indexes=["vector"])
    args = parser.parse_args()
    runners = {
        "search": run_search,
        "classify": run_classify,
        "decide": run_decide,
        "embed": run_embed,
    }
    if args.command == "build":
        data.build(CRUMB, COLLECTION)
    elif args.command == "report":
        report(args)
    else:
        if args.command in ("search", "classify") and not shell.BWRAP:
            parser.error("bubblewrap (bwrap) is needed to run the agent's commands")
        data.Rows(RESULTS / f"{args.name}.settings.jsonl").write(settings(args))
        asyncio.run(runners[args.command](args))


if __name__ == "__main__":
    main()
