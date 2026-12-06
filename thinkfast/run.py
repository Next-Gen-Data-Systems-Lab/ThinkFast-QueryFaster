import argparse
import asyncio
import hashlib
import os
import shutil
import threading
import time
from collections import defaultdict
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
SCANS = ("rec_jev", "practice2_jev")
JUDGE_REQUESTS = 32
CHECK_PAIRS = 1000
CHECK_TOLERANCE = 0.05
GROSS_CHANGE = 0.3
RETRIEVED = 500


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
        }
        | {
            __name__: {
                k: v
                for k, v in globals().items()
                if k.isupper() and isinstance(v, int | float | str | tuple | dict)
            }
        },
        "agent": search.setup(args.indexes, args.rerank)
        if args.command == "search"
        else None,
        "candidates_sha256": hashlib.sha256(args.candidates.read_bytes()).hexdigest()
        if getattr(args, "candidates", None)
        else None,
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
    args: argparse.Namespace, client: httpx.AsyncClient, entries: list[index.Article]
) -> tuple[dict, dict]:
    """The search indexes this run gives the agent, and what building them took."""
    built, started = {}, time.perf_counter()
    if "bm25" in args.indexes:
        built["bm25"] = index.Bm25(entries).scores
    if "vector" in args.indexes:
        embed = partial(engine.embed, client)
        if not VECTORS.exists():
            VECTORS.parent.mkdir(exist_ok=True)
            np.save(VECTORS, await index.embed_all(entries, embed))
        vectors = np.load(VECTORS)
        assert len(vectors) == len(entries)
        built["vector"] = index.Vectors(vectors, embed).scores
    return built, {"articles": len(entries), "index_s": time.perf_counter() - started}


def scanned() -> dict[tuple[str, str], tuple[float, int]]:
    """JEV-9B's probability and prompt tokens for every (query, article) its scans judged."""
    found = {}
    for name in SCANS:
        rows = data.read_rows(RESULTS / f"{name}.jsonl")
        if not rows:
            raise SystemExit(f"results/{name}.jsonl is missing")
        for row in rows:
            found[row["query_id"], row["doc_id"]] = (row["p_yes"], row["prompt_tokens"])
    return found


def judges(
    client: httpx.AsyncClient, docs: dict[str, str], scan: dict, salt: str
) -> Callable:
    """JEV-9B judging articles for a query on the agent's server, through its adapter, at
    most JUDGE_REQUESTS at a time and with its own cache salt. Prompts go as JEV-9B's own
    token ids, since the server tokenizes for the agent. Each judgement carries the scan's
    probability for the same pair; a change above GROSS_CHANGE stops the run."""
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(JEV / "tokenizer.json"))
    head = engine.load_jev_head(JEV)
    limit = asyncio.Semaphore(JUDGE_REQUESTS)

    def encode(text: str) -> list[int]:
        return tokenizer.encode(text, add_special_tokens=False).ids

    async def one(query: dict, doc_id: str) -> dict:
        question = engine.QUESTION.format(query=query["text"])
        async with limit:
            found = await engine.jev(client, head, docs[doc_id], question, encode, salt)
        if (query["query_id"], doc_id) in scan:
            found["scan"], found["scan_tokens"] = scan[query["query_id"], doc_id]
            if abs(found["p_yes"] - found["scan"]) > GROSS_CHANGE:
                raise SystemExit(
                    f"JEV-9B disagrees with its scan: {query} {doc_id} {found}"
                )
        return found

    async def judge(query: dict, doc_ids: list[str]) -> dict[str, dict]:
        found = await asyncio.gather(*(one(query, d) for d in doc_ids))
        return dict(zip(doc_ids, found, strict=True))

    return judge


async def check_judge(judge: Callable, name: str) -> None:
    """Re-score CHECK_PAIRS pairs of the JEV-9B scan through this server, all at once so
    batches are large, and stop unless every pair has the scan's prompt tokens and a
    probability within CHECK_TOLERANCE of the scan's. The pairs are every 2,000th of the
    scan and each query's five highest-scored articles."""
    texts = {
        q["query_id"]: q["text"] for q in data.read_rows(COLLECTION / "queries.jsonl")
    }
    scan = data.read_rows(RESULTS / "rec_jev.jsonl")
    by_query = defaultdict(list)
    for row in scan:
        by_query[row["query_id"]].append(row)
    pairs = defaultdict(set)
    for row in scan[::2000]:
        pairs[row["query_id"]].add(row["doc_id"])
    for query_id, rows in by_query.items():
        for row in sorted(rows, key=lambda r: -r["p_yes"])[:5]:
            pairs[query_id].add(row["doc_id"])
    found = await asyncio.gather(
        *(judge({"query_id": q, "text": texts[q]}, sorted(d)) for q, d in pairs.items())
    )
    judged = [
        (q, d, r)
        for (q, _), now in zip(pairs.items(), found, strict=True)
        for d, r in now.items()
    ]
    out = data.Rows(RESULTS / f"{name}.check.jsonl")
    for query_id, doc_id, row in judged:
        out.write({"query_id": query_id, "doc_id": doc_id, **row})
    worst = max(abs(r["p_yes"] - r["scan"]) for _, _, r in judged)
    tokens = sum(r["prompt_tokens"] == r["scan_tokens"] for _, _, r in judged)
    print(
        f"judge check: {len(judged)} pairs, largest change {worst:.4f}, {tokens} same tokens"
    )
    if len(judged) != CHECK_PAIRS or tokens != CHECK_PAIRS or worst > CHECK_TOLERANCE:
        raise SystemExit("JEV-9B on this server does not reproduce its scan")


async def run_search(args: argparse.Namespace) -> None:
    """The search agent: one conversation per query over the whole collection."""
    path = RESULTS / f"{args.name}.jsonl"
    done = {row["query_id"] for row in data.read_rows(path)}
    queries = data.load_queries(COLLECTION, args.split, args.queries)
    docs = data.load_docs(COLLECTION)
    entries = index.articles(docs)
    articles = article_files()
    rows, steps = data.Rows(path), data.Rows(RESULTS / f"{args.name}.steps.jsonl")
    limit = asyncio.Semaphore(args.concurrency)
    async with engine.connect() as client:
        ask = chat(client, args)
        built, building = await rankers(args, client, entries)
        judge = None
        if args.rerank:
            scan = scanned()
            await check_judge(
                judges(client, docs, scan, f"{args.name}_check"), args.name
            )
            judge = judges(client, docs, scan, args.name)

        async def one(query: dict) -> None:
            work = (WORK / args.name / query["query_id"]).resolve()
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            async with limit:
                started = time.perf_counter()
                result, step_rows = await search.run(
                    ask,
                    query["text"],
                    articles,
                    work,
                    entries,
                    built,
                    partial(judge, query) if judge else None,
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


def sample_gpu() -> tuple[list[tuple[float, float]], threading.Event]:
    """(time, utilisation %) of the job's GPU from NVML every 20 ms, until the event is set."""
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
    return samples, stop


async def run_retrieve(args: argparse.Namespace) -> None:
    """Each query's first RETRIEVED articles under BM25 and under the vector index, as the
    agents' tools rank them; and what building and
    ranking took, with GPU busy time from NVML. Every BM25 query, then every vector one."""
    samples, stop = sample_gpu()
    queries = data.load_queries(COLLECTION, args.split, args.queries)
    entries = index.articles(data.load_docs(COLLECTION))
    ranked = {q["query_id"]: {"query_id": q["query_id"]} for q in queries}
    totals = {}
    async with engine.connect() as client:

        async def phase(name: str, work: Awaitable) -> object:
            started = time.perf_counter()
            result = await work
            ended = time.perf_counter()
            totals[f"{name}_s"] = ended - started
            totals[f"{name}_gpu_busy_s"] = busy_seconds(samples, started, ended)
            return result

        async def build_bm25() -> Callable:
            return index.Bm25(entries).scores

        async def build_vectors() -> Callable:
            embed = partial(engine.embed, client)
            vectors = await index.embed_all(entries, embed)
            return index.Vectors(vectors, embed).scores

        async def rank_all(name: str, rank: Callable) -> None:
            for query in queries:
                started = time.perf_counter()
                scores = await rank(query["text"])
                order = index.best(scores, RETRIEVED)
                row = ranked[query["query_id"]]
                row[name] = [entries[i].doc_id for i in order]
                row[f"{name}_s"] = time.perf_counter() - started

        for name, build in (("bm25", build_bm25), ("vector", build_vectors)):
            rank = await phase(f"{name}_build", build())
            await phase(f"{name}_queries", rank_all(name, rank))
    stop.set()
    path = RESULTS / f"{args.name}.jsonl"
    partial_path = path.with_suffix(".partial")
    partial_path.unlink(missing_ok=True)
    rows = data.Rows(partial_path)
    for row in ranked.values():
        rows.write(row)
    rows.file.close()
    os.replace(partial_path, path)
    data.Rows(RESULTS / f"{args.name}.runs.jsonl").write(
        {"queries": len(queries), "articles": len(entries), **totals}
    )


async def run_embed(args: argparse.Namespace) -> None:
    """What the vector index costs: embedding the collection, then each search query the
    agents issued, one at a time as in a search step. GPU busy time comes from NVML."""
    samples, stop = sample_gpu()
    entries = index.articles(data.load_docs(COLLECTION))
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
                index.embed_all(entries, embed),
                repeat=repeat,
                articles=len(entries),
            )

        async def each(rank: Callable) -> None:
            for query in queries:
                await rank(query)

        rank = index.Vectors(vectors, embed).scores
        await phase("queries", each(rank), queries=len(queries))
    stop.set()


def select(
    args: argparse.Namespace,
) -> tuple[list[dict], dict[str, str], dict[str, list[str]]]:
    """The queries, the articles, and the articles each query is judged on: its
    retriever's first args.k candidates, or every article."""
    docs = data.load_docs(COLLECTION)
    if args.docs:
        docs = {doc_id: docs[doc_id] for doc_id in args.docs.read_text().split()}
    queries = data.load_queries(COLLECTION, args.split, args.queries)
    if not args.candidates:
        return queries, docs, {q["query_id"]: list(docs) for q in queries}
    lists = data.read_rows(args.candidates)
    ranked = {r["query_id"]: r[args.retriever] for r in lists}
    assert len(ranked) == len(lists), "a query is listed twice"
    assert all(len(ranked[q["query_id"]]) >= args.k for q in queries)
    return (
        queries,
        docs,
        {q["query_id"]: ranked[q["query_id"]][: args.k] for q in queries},
    )


def pending(
    group: list[dict], doc_ids: list[str], done: set[tuple[str, str]]
) -> dict[str, list[dict]]:
    """Per article, the group's queries it has not yet been judged for."""
    waiting = {d: [q for q in group if (q["query_id"], d) not in done] for d in doc_ids}
    return {d: queries for d, queries in waiting.items() if queries}


async def sweep(
    args: argparse.Namespace,
    client: httpx.AsyncClient,
    queries: list[dict],
    articles_of: dict[str, list[str]],
    one: Callable[[dict, str], Awaitable[dict]],
) -> None:
    """Run `one` for every (query, article) not yet in the results, args.group queries at a
    time; a group is judged on its first query's articles. Within a group each article is judged for its first query, then for the others
    at once, so their prompts can take the article from the cache. At most args.concurrency
    articles and as many requests are in flight.

    With args.fresh_cache the server's prefix cache is emptied after each group, as a
    collection too large for the cache would leave it, and the run stops if a group of one
    query took anything from the cache or a larger group took nothing."""
    path = RESULTS / f"{args.name}.jsonl"
    done = {(row["query_id"], row["doc_id"]) for row in data.read_rows(path)}
    rows, runs = data.Rows(path), data.Rows(RESULTS / f"{args.name}.runs.jsonl")
    requests = asyncio.Semaphore(args.concurrency)
    articles = asyncio.Semaphore(args.concurrency)
    measured = args.model != "kev"

    async def bounded(query: dict, doc_id: str) -> None:
        async with requests:
            row = await one(query, doc_id)
        rows.write({"query_id": query["query_id"], "doc_id": doc_id, **row})

    async def article(doc_id: str, waiting: list[dict]) -> None:
        async with articles:
            await bounded(waiting[0], doc_id)
            await asyncio.gather(*(bounded(q, doc_id) for q in waiting[1:]))

    for start in range(0, len(queries), args.group):
        group = queries[start : start + args.group]
        todo = pending(group, articles_of[group[0]["query_id"]], done)
        if not todo:
            continue
        before = await engine.totals(client) if measured else {}
        started = time.perf_counter()
        await asyncio.gather(*(article(d, waiting) for d, waiting in todo.items()))
        seconds = time.perf_counter() - started
        after = await engine.totals(client) if measured else {}
        runs.write(
            {
                "query_ids": [q["query_id"] for q in group],
                "articles": len(todo),
                "pairs": sum(map(len, todo.values())),
                "group": args.group,
                "concurrency": args.concurrency,
                "seconds": seconds,
                **{name: after[name] - before[name] for name in after},
            }
        )
        print(
            f"{args.name} queries {start + 1}-{start + len(group)} "
            f"{len(todo)} articles {seconds:.1f} s",
            flush=True,
        )
        if args.fresh_cache:
            hits = after["prefix_cache_hits_total"] - before["prefix_cache_hits_total"]
            if (hits > 0) != (len(group) > 1):
                raise SystemExit(f"{hits:.0f} cached tokens for {len(group)} queries")
            await engine.reset_cache(client)


async def run_classify(args: argparse.Namespace) -> None:
    """The agent model judging one given article per conversation, for the speed ratio."""
    queries, _, articles_of = select(args)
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

        await sweep(args, client, queries, articles_of, one)


async def run_decide(args: argparse.Namespace) -> None:
    queries, docs, articles_of = select(args)
    async with engine.connect() as client:
        if args.model == "jev":
            decide = partial(engine.jev, client, engine.load_jev_head(JEV))
        else:
            decide = partial(engine.systemone, client, MODELS[args.model])

        async def one(query: dict, doc_id: str) -> dict:
            return await decide(
                docs[doc_id], engine.QUESTION.format(query=query["text"])
            )

        await sweep(args, client, queries, articles_of, one)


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
        hits = set(step.get("hits", []))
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
            sub.add_argument(
                "--rerank",
                action="store_true",
                help="JEV-9B reranks the vector index's results (served as a LoRA "
                "adapter on the agent's server)",
            )
        else:
            sub.add_argument("--docs", type=Path)
            sub.add_argument(
                "--fresh-cache",
                action="store_true",
                help="empty the server's prefix cache after each group (the server needs "
                "VLLM_SERVER_DEV_MODE=1)",
            )
            sub.add_argument(
                "--group",
                type=int,
                default=1,
                help="queries judged together per article, so the cache can reuse it",
            )
            sub.add_argument(
                "--candidates",
                type=Path,
                help="judge only each query's retrieved articles, from a retrieve run",
            )
            sub.add_argument("--retriever", choices=("bm25", "vector"))
            sub.add_argument(
                "--k", type=int, help="retrieved articles judged per query"
            )
    retrieve_parser = commands.add_parser("retrieve")
    retrieve_parser.add_argument("--name", required=True)
    retrieve_parser.add_argument("--split", choices=("dev", "eval"), required=True)
    retrieve_parser.add_argument("--queries", type=int, required=True)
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
        "retrieve": run_retrieve,
    }
    if args.command == "build":
        data.build(CRUMB, COLLECTION)
    elif args.command == "report":
        report(args)
    else:
        if getattr(args, "candidates", None) and not (
            args.retriever and args.k and args.group == 1 and not args.docs
        ):
            parser.error("--candidates needs --retriever, --k, --group 1 and no --docs")
        if args.command in ("search", "classify") and not shell.BWRAP:
            parser.error("bubblewrap (bwrap) is needed to run the agent's commands")
        data.Rows(RESULTS / f"{args.name}.settings.jsonl").write(settings(args))
        asyncio.run(runners[args.command](args))


if __name__ == "__main__":
    main()
