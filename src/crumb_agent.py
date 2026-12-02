"""Where an agent's GPU time goes when it decides every article of a collection.

CRUMB study (plan: aysha branch, docs/design/2026-11-20-research-plan.md, cut down
on Nov 28 to 20 results and 10 settings queries, thinking on for 5). For each
query, every one of the 10,000 articles gets its own decision:

  scan    Qwen3.5-9B as a decision model: one prompt per article, P(yes) read
          from one generated token (the reference; same prompt as src.arms.classify).
  tool    an agent: one conversation per article. It gets the query and the
          article's file path, and each reply is forced (structured outputs) to be
          {"action": "bash", "command": ...} or {"action": "answer", "match": ...}.
          The program runs the command and returns its output.
  inline  the same agent with the article already in its first prompt, so tool
          overhead and multi-step reading can be told apart.
  calib   timing runs that measure the formula's coefficients on this engine:
          new and cached prefill per token, decode per token, fixed per request.

No answer in 6 replies restarts the conversation once (sampled); after that the
article counts as no. Every attempt counts toward its time. With thinking on, each
reply is two engine calls: free reasoning up to </think>, then the JSON answer.
These run in groups of --think-group conversations, so the answer call finds the
reasoning call's prompt still in the prefix cache.

Conversations of one query run in lockstep rounds: every live conversation's
next reply is one engine call, then all its commands run in parallel threads.
Cost is the query's wall time on the GPU, model loading excluded.

Writes, under --results:
  crumb_<tag>.jsonl          one row per (system, query), as metrics.flatten
  crumb_<tag>.rounds.jsonl   one row per engine call: tokens and seconds
  crumb_<tag>.convs.jsonl.gz one row per conversation (agents only)
  crumb_<tag>.calib.jsonl    the timing runs
  crumb_<tag>.scores.jsonl   per-article P(yes) of the scan

    python -m src.crumb_agent --model mock --modes calib,scan,tool,inline \\
        --max-queries 2 --max-docs 200 --tag smoke        # offline, no GPU
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import json
import math
import os
import random
import re
import subprocess
import time
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from . import data as D
from . import metrics as M

MAX_STEPS = 6           # replies per attempt
ATTEMPTS = 2            # the second one sampled
REPLY_TOKENS = 256      # JSON reply cap
THINK_TOKENS = 2048     # reasoning cap per reply, thinking on
OUTPUT_CHARS = 32_000   # command output shown to the agent (a 7,500-token article fits)
COMMAND_TIMEOUT = 10
RETRY_TEMPERATURE = 0.7
THINK_TEMPERATURE, THINK_TOP_P = 0.6, 0.95   # Qwen's settings for thinking mode

SYSTEM = (
    "You decide whether one Wikipedia article matches a search request. The article "
    "is a Markdown file in the current directory, and you can run shell commands to "
    "read it.\n\n"
    "Reply with exactly one JSON object, either\n"
    '  {"action": "bash", "command": "<a shell command>"}   to run a command and see '
    "its output, or\n"
    '  {"action": "answer", "match": "yes"}   or   {"action": "answer", "match": "no"}\n'
    "to give your decision. You have at most 6 replies for this article."
)
TOOL_USER = "Search request: {query}\nArticle file: {path}"
INLINE_USER = "Search request: {query}\nArticle file: {path}\n\nThe article:\n\n{text}"
SCHEMA = {
    "anyOf": [
        {"type": "object",
         "properties": {"action": {"const": "bash"}, "command": {"type": "string"}},
         "required": ["action", "command"], "additionalProperties": False},
        {"type": "object",
         "properties": {"action": {"const": "answer"}, "match": {"enum": ["yes", "no"]}},
         "required": ["action", "match"], "additionalProperties": False},
    ]
}


# --------------------------------------------------------------------------
# Engines
# --------------------------------------------------------------------------

@dataclass
class Out:
    text: str
    prompt_tokens: int
    cached_tokens: int
    out_tokens: int
    finish: str
    queue_s: float = float("nan")      # engine-reported, indicative only
    prefill_s: float = float("nan")
    decode_s: float = float("nan")
    p_yes: float = float("nan")


class VllmEngine:
    def __init__(self, model: str, max_num_seqs: int, max_num_batched_tokens: int,
                 max_model_len: int, seed: int = 0):
        from vllm import LLM

        t0 = time.perf_counter()
        self.llm = LLM(model=model, max_num_seqs=max_num_seqs,
                       max_num_batched_tokens=max_num_batched_tokens,
                       max_model_len=max_model_len, gpu_memory_utilization=0.9,
                       seed=seed, enable_prefix_caching=True, disable_log_stats=False,
                       language_model_only=True, logprobs_mode="processed_logprobs")
        self.load_s = time.perf_counter() - t0
        self.tok = self.llm.get_tokenizer()
        self.max_model_len = max_model_len
        self.name = model
        import vllm
        self.version = vllm.__version__

    def reset_cache(self):
        """Empty the prefix cache, so no system or query reuses another's prompts."""
        self.llm.reset_prefix_cache()

    def render(self, messages: list[dict], thinking: bool) -> str:
        return self.tok.apply_chat_template(messages, tokenize=False,
                                            add_generation_prompt=True,
                                            enable_thinking=thinking)

    def count(self, text: str) -> int:
        return len(self.tok.encode(text, add_special_tokens=False))

    def label_ids(self) -> list[int]:
        from types import SimpleNamespace
        from .arms.classify import DecisionModel
        return DecisionModel._label_ids(SimpleNamespace(tok=self.tok))

    def generate(self, prompts: list[str], params: list[dict]) -> list[Out]:
        from vllm import SamplingParams
        from vllm.sampling_params import StructuredOutputsParams
        from .arms.classify import DecisionModel

        sps = []
        for p in params:
            kw = {k: v for k, v in p.items() if k != "json"}
            if p.get("json"):
                kw["structured_outputs"] = StructuredOutputsParams(json=p["json"])
            sps.append(SamplingParams(**kw))
        outs = self.llm.generate(prompts, sps, use_tqdm=False)
        res = []
        for o in outs:
            c = o.outputs[0]
            m = getattr(o, "metrics", None)
            q = getattr(m, "queued_ts", 0.0) or 0.0
            s = getattr(m, "scheduled_ts", 0.0) or 0.0
            f = getattr(m, "first_token_ts", 0.0) or 0.0
            last = getattr(m, "last_token_ts", 0.0) or 0.0
            lp = c.logprobs[0] if c.logprobs else None
            res.append(Out(c.text, len(o.prompt_token_ids), o.num_cached_tokens or 0,
                           len(c.token_ids), c.finish_reason or "",
                           s - q if q and s else float("nan"),
                           f - s if s and f else float("nan"),
                           last - f if f and last else float("nan"),
                           DecisionModel._prob_yes(lp) if lp is not None else float("nan")))
        return res


class MockEngine:
    """Lexical stand-in for offline smoke tests. Never reported."""

    def __init__(self, max_model_len: int = 32768, **_):
        self.max_model_len, self.load_s, self.name, self.version = max_model_len, 0.0, "mock", "mock"
        self._seen: set[str] = set()

    def reset_cache(self):
        self._seen.clear()

    def render(self, messages, thinking):
        body = "".join(f"<{m['role']}>{m['content']}\n" for m in messages)
        return body + ("<assistant><think>\n" if thinking else "<assistant><think></think>")

    def count(self, text):
        return max(1, len(text) // 4)

    def label_ids(self):
        return []

    def generate(self, prompts, params):
        res = []
        for prompt, p in zip(prompts, params):
            cached = sum(self.count(x) for x in self._seen if prompt.startswith(x))
            self._seen.add(prompt)
            found = re.search(r"Search request: (.*)", prompt)
            request = found.group(1) if found else ""
            words = {w for w in request.lower().split() if len(w) > 3}
            if p.get("stop"):
                text = "The article should be checked against the request."
            elif p.get("json"):
                if "The article:" in prompt or "Exit code" in prompt:
                    tail = prompt.rsplit("Search request:", 1)[-1]
                    hit = len(words & set(tail.lower().split())) >= max(1, len(words) // 2)
                    text = json.dumps({"action": "answer", "match": "yes" if hit else "no"})
                else:
                    path = re.search(r"Article file: (\S+)", prompt).group(1)
                    text = json.dumps({"action": "bash", "command": f"cat {path}"})
            else:
                text = "yes"
            n = self.count(prompt)
            res.append(Out(text, n, min(cached, n), self.count(text), "stop",
                           p_yes=float(len(words & set(prompt.lower().split())) / max(1, len(words)))))
        time.sleep(0.0002 * len(prompts))
        return res


def build(model: str, **kw):
    return MockEngine(**kw) if model == "mock" else VllmEngine(model, **kw)


# --------------------------------------------------------------------------
# Rows
# --------------------------------------------------------------------------

class Log:
    def __init__(self, results: Path, tag: str):
        self.stem = results / f"crumb_{tag}"
        results.mkdir(parents=True, exist_ok=True)

    def append(self, suffix: str, rows: list[dict]):
        path = Path(f"{self.stem}{suffix}")
        opener = gzip.open if suffix.endswith(".gz") else open
        with opener(path, "at") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")

    def done(self) -> set[tuple]:
        path = Path(f"{self.stem}.jsonl")
        if not path.exists():
            return set()
        return {(r["system"], r["query_id"]) for r in map(json.loads, path.open())}


def round_row(base: dict, phase: str, outs: list[Out], seconds: float, **extra) -> dict:
    def total(attr):
        xs = [getattr(o, attr) for o in outs]
        xs = [x for x in xs if not math.isnan(x)]
        return sum(xs) if xs else None
    return {**base, "phase": phase, "requests": len(outs),
            "prompt_tokens": sum(o.prompt_tokens for o in outs),
            "cached_tokens": sum(o.cached_tokens for o in outs),
            "out_tokens": sum(o.out_tokens for o in outs),
            "engine_s": seconds, "queue_s_sum": total("queue_s"),
            "prefill_s_sum": total("prefill_s"), "decode_s_sum": total("decode_s"), **extra}


# --------------------------------------------------------------------------
# Calibration: the formula's coefficients on this engine
# --------------------------------------------------------------------------

def calibrate(engine, docs: list, log: Log, base: dict, n: int = 1000):
    """Prefill at four lengths (new, then the same prompts again, cached), and decode
    at three lengths. Each run is one engine call over n prompts. Prefill runs write
    8 tokens: on Qwen3.5 (a hybrid model) vLLM 0.32 kept no reusable prefix for a
    request that ended in its prefill step, so 1-token runs measured no cache."""
    rng = random.Random(1)
    pool = [d.text for d in docs if engine.count(d.text) >= 6000] or [d.text for d in docs]
    rows = []

    def run(kind, prompts, max_tokens, **extra):
        params = [{"max_tokens": max_tokens, "temperature": 0.0,
                   "ignore_eos": max_tokens > 1} for _ in prompts]
        t0 = time.perf_counter()
        outs = engine.generate(prompts, params)
        r = round_row({**base, "system": "calib"}, kind, outs, time.perf_counter() - t0, **extra)
        rows.append(r)
        print(f"[calib] {kind:8s} {extra} {r['engine_s']:.2f}s prompt={r['prompt_tokens']} "
              f"cached={r['cached_tokens']} out={r['out_tokens']}", flush=True)

    # Warm-up, not recorded.
    engine.generate(["warm up " + pool[0][:2000]] * 32, [{"max_tokens": 4}] * 32)
    for chars in (500, 2000, 8000, 24000):
        prompts = [f"[{i}:{rng.random():.9f}] " + rng.choice(pool)[:chars] for i in range(n)]
        engine.reset_cache()
        run("prefill", prompts, 8, chars=chars)
        run("cached", prompts, 8, chars=chars)
    for length in (32, 128, 512):
        engine.reset_cache()
        prompts = [f"[{i}:{rng.random():.9f}] " + rng.choice(pool)[:500] for i in range(n)]
        run("decode", prompts, length, out_len=length)
    log.append(".calib.jsonl", rows)


# --------------------------------------------------------------------------
# Scan (reference)
# --------------------------------------------------------------------------

def scan(engine, query, docs: list, log: Log, base: dict, threshold: float = 0.5):
    from .arms.classify import PROMPT
    prompts = [engine.render([{"role": "user", "content": PROMPT.format(query=query.text, doc=d.text)}],
                             thinking=False) for d in docs]
    ids = engine.label_ids()
    params = [{"max_tokens": 1, "temperature": 0.0, "logprobs": 20,
               **({"allowed_token_ids": ids} if ids else {})} for _ in prompts]
    t0 = time.perf_counter()
    outs = engine.generate(prompts, params)
    seconds = time.perf_counter() - t0
    scores = {d.id: o.p_yes for d, o in zip(docs, outs)}
    rr = round_row({**base, "system": "scan", "query_id": query.id}, "scan", outs, seconds)
    log.append(".rounds.jsonl", [rr])
    log.append(".scores.jsonl", [{"arm": "classify", "dataset": "crumb", "query_id": query.id,
                                  "corpus_size": len(docs), "gold": sorted(query.gold),
                                  "scores": scores}])
    result = M.ArmResult(arm="classify", query_id=query.id,
                         predicted={d for d, s in scores.items() if s >= threshold},
                         scores=scores, timing={"total": seconds, "engine": seconds},
                         counts={"docs_scored": len(docs), "requests": len(docs),
                                 "prompt_tokens": rr["prompt_tokens"],
                                 "cached_tokens": rr["cached_tokens"],
                                 "out_tokens": rr["out_tokens"]})
    return result


# --------------------------------------------------------------------------
# Agent: one conversation per article
# --------------------------------------------------------------------------

@dataclass
class Conv:
    doc: object
    path: str
    messages: list = field(default_factory=list)
    attempt: int = 1
    steps: int = 0              # replies in this attempt
    replies: int = 0            # replies in all attempts
    commands: int = 0
    bad: int = 0                # replies that were cut or not JSON
    answer: str | None = None
    stop: str = ""
    prompt_tokens: int = 0
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    reply_tokens: int = 0
    requests: int = 0
    command_s: float = 0.0
    first_command: str = ""


def start(c: Conv, query_text: str, inline: bool):
    user = (INLINE_USER.format(query=query_text, path=c.path, text=c.doc.text) if inline
            else TOOL_USER.format(query=query_text, path=c.path))
    c.messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    c.steps = 0


def parse(text: str) -> dict | None:
    try:
        r = json.loads(text)
    except Exception:
        return None
    if r.get("action") == "answer" and r.get("match") in ("yes", "no"):
        return r
    if r.get("action") == "bash" and isinstance(r.get("command"), str):
        return r
    return None


def run_command(command: str, workdir: Path) -> tuple[str, float]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(["bash", "-c", "ulimit -t 10 -f 20000 -v 4000000; " + command],
                           cwd=workdir, capture_output=True, timeout=COMMAND_TIMEOUT,
                           env={"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "HOME": str(workdir)})
        out = (p.stdout + p.stderr).decode("utf-8", "replace")
        code = p.returncode
    except subprocess.TimeoutExpired:
        out, code = f"(timed out after {COMMAND_TIMEOUT} s)", 124
    if len(out) > OUTPUT_CHARS:
        out = out[:OUTPUT_CHARS] + f"\n(output cut at {OUTPUT_CHARS} characters)"
    return f"Exit code {code}. Output:\n{out}", time.perf_counter() - t0


def agent(engine, query, docs: list, log: Log, base: dict, workdir: Path,
          inline: bool, thinking: bool, threads: int = 32, seed: int = 0,
          think_group: int = 0):
    system = base["system"]
    convs = [Conv(d, f"articles/{d.id}.md") for d in docs]
    for c in convs:
        start(c, query.text, inline)
    live, rounds, rnd = list(convs), [], 0
    rbase = {**base, "query_id": query.id}
    pool = cf.ThreadPoolExecutor(threads)
    t_query = time.perf_counter()
    while live:
        rnd += 1
        prompts, keep = [], []
        for c in live:
            prompt = engine.render(c.messages, thinking)
            budget = REPLY_TOKENS + (THINK_TOKENS if thinking else 0) + 16
            if engine.count(prompt) + budget > engine.max_model_len:
                c.answer, c.stop = "no", "context"
                continue
            prompts.append(prompt)
            keep.append(c)
        live = keep
        if not live:
            break

        def sampled(c):
            if c.attempt == 1 and not thinking:
                return {"temperature": 0.0}
            t = THINK_TEMPERATURE if thinking else RETRY_TEMPERATURE
            return {"temperature": t, "top_p": THINK_TOP_P if thinking else 1.0,
                    "seed": seed * 1_000_003 + zlib.crc32(c.doc.id.encode()) % 1_000_003 + 7919 * c.replies}

        # With thinking, each group's answer call follows its reasoning call at once,
        # so the reasoning prompt is still in the prefix cache. One group over all
        # 10,000 conversations evicts it first (crumbthink, Nov 28).
        size = think_group if thinking and think_group else len(live)
        outs, reply_rows, engine_s = [None] * len(live), [], 0.0
        for g0 in range(0, len(live), size):
            idx = list(range(g0, min(g0 + size, len(live))))
            if thinking:
                params = [{"max_tokens": THINK_TOKENS, "stop": ["</think>"], **sampled(live[i])}
                          for i in idx]
                t0 = time.perf_counter()
                th = engine.generate([prompts[i] for i in idx], params)
                rounds.append(round_row(rbase, "think", th, time.perf_counter() - t0,
                                        round=rnd, group=g0 // size))
                for i, o in zip(idx, th):
                    c = live[i]
                    c.prompt_tokens += o.prompt_tokens
                    c.cached_tokens += o.cached_tokens
                    c.reasoning_tokens += o.out_tokens
                    c.requests += 1
                    close = "</think>\n\n" if o.finish == "stop" else "\n</think>\n\n"
                    prompts[i] = prompts[i] + o.text + close
            params = [{"max_tokens": REPLY_TOKENS, "json": SCHEMA, **sampled(live[i])} for i in idx]
            t0 = time.perf_counter()
            got = engine.generate([prompts[i] for i in idx], params)
            dt = time.perf_counter() - t0
            engine_s += dt
            for i, o in zip(idx, got):
                outs[i] = o
            reply_rows.append((got, dt, g0 // size))

        jobs = []
        for c, o in zip(live, outs):
            c.prompt_tokens += o.prompt_tokens
            c.cached_tokens += o.cached_tokens
            c.reply_tokens += o.out_tokens
            c.requests += 1
            c.steps += 1
            c.replies += 1
            reply = parse(o.text)
            c.messages.append({"role": "assistant", "content": o.text})
            if reply is None:
                c.bad += 1
                c.messages.append({"role": "user", "content":
                                   "Your reply was cut off or was not valid. Reply with one JSON object."})
            elif reply["action"] == "answer":
                c.answer, c.stop = reply["match"], "answer"
            else:
                c.commands += 1
                c.first_command = c.first_command or reply["command"][:200]
                jobs.append((c, reply["command"]))
        t0 = time.perf_counter()
        for (c, _), (text, secs) in zip(jobs, pool.map(lambda j: run_command(j[1], workdir), jobs)):
            c.command_s += secs
            c.messages.append({"role": "user", "content": text})
        command_s = time.perf_counter() - t0
        # The round's commands go on its last reply row, so sums over rows stay right.
        for got, dt, g in reply_rows[:-1]:
            rounds.append(round_row(rbase, "reply", got, dt, round=rnd, group=g,
                                    command_s=0.0, commands=0))
        got, dt, g = reply_rows[-1]
        rounds.append(round_row(rbase, "reply", got, dt, round=rnd, group=g,
                                command_s=command_s, commands=len(jobs)))

        nxt = []
        for c in live:
            if c.answer is not None:
                continue
            if c.steps >= MAX_STEPS:
                if c.attempt < ATTEMPTS:
                    c.attempt += 1
                    start(c, query.text, inline)
                else:
                    c.answer, c.stop = "no", "steps"
                    continue
            nxt.append(c)
        live = nxt
        print(f"[{system}] {query.id} round {rnd}: {len(outs)} replies, {len(jobs)} commands, "
              f"engine {engine_s:.1f}s, commands {command_s:.1f}s, {len(live)} left", flush=True)
    wall = time.perf_counter() - t_query
    pool.shutdown()

    log.append(".rounds.jsonl", rounds)
    log.append(".convs.jsonl.gz", [{
        "system": system, "query_id": query.id, "doc_id": c.doc.id,
        "match": c.doc.id in query.gold, "answer": c.answer, "stop": c.stop,
        "attempts": c.attempt, "replies": c.replies, "commands": c.commands, "bad": c.bad,
        "requests": c.requests, "prompt_tokens": c.prompt_tokens, "cached_tokens": c.cached_tokens,
        "reasoning_tokens": c.reasoning_tokens, "reply_tokens": c.reply_tokens,
        "command_s": round(c.command_s, 4), "first_command": c.first_command} for c in convs])
    engine_total = sum(r["engine_s"] for r in rounds)
    command_total = sum(r.get("command_s", 0.0) for r in rounds)
    yes = {c.doc.id for c in convs if c.answer == "yes"}

    def tot(key):
        return float(sum(getattr(c, key) for c in convs))
    return M.ArmResult(
        arm=system, query_id=query.id, predicted=yes,
        scores={c.doc.id: float(c.answer == "yes") for c in convs},
        timing={"total": wall, "engine": engine_total, "commands": command_total},
        counts={"docs_scored": len(convs), "rounds": rnd, "requests": tot("requests"),
                "replies": tot("replies"), "commands": tot("commands"), "bad_replies": tot("bad"),
                "prompt_tokens": tot("prompt_tokens"), "cached_tokens": tot("cached_tokens"),
                "reasoning_tokens": tot("reasoning_tokens"), "reply_tokens": tot("reply_tokens"),
                "restarted": float(sum(c.attempt > 1 for c in convs)),
                "stopped_steps": float(sum(c.stop == "steps" for c in convs)),
                "stopped_context": float(sum(c.stop == "context" for c in convs))})


# --------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="Qwen/Qwen3.5-9B")
    p.add_argument("--dataset", default="crumb")
    p.add_argument("--modes", default="calib,scan,tool,inline",
                   help="calib, scan, tool, inline, tool_think, inline_think")
    p.add_argument("--max-queries", type=int, default=0)
    p.add_argument("--think-queries", type=int, default=5,
                   help="thinking modes run on the first N results queries")
    p.add_argument("--max-docs", type=int, default=0, help="smoke tests only")
    p.add_argument("--max-num-seqs", type=int, default=256)
    p.add_argument("--max-num-batched-tokens", type=int, default=32768)
    p.add_argument("--max-model-len", type=int, default=32768)
    p.add_argument("--threads", type=int, default=32)
    p.add_argument("--think-group", type=int, default=512,
                   help="thinking modes: conversations per reasoning-then-answer group "
                        "(0 = all at once, as in crumbthink on Nov 28)")
    p.add_argument("--tag", default="agentcost")
    p.add_argument("--results", default="results")
    p.add_argument("--workdir", default="")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)

    corpus = D.load(args.dataset)
    docs = corpus.docs[: args.max_docs] if args.max_docs else corpus.docs
    keep = {d.id for d in docs}
    roles = D.crumb_roles()
    queries = [D.Query(q.id, q.text, q.gold & keep) for q in corpus.queries]
    # Results queries first, so the thinking subset is the first N of them.
    queries.sort(key=lambda q: roles.get(q.id) != "results")
    if args.max_queries:
        queries = queries[: args.max_queries]
    think_ids = set([q.id for q in queries if roles.get(q.id) == "results"][: args.think_queries])

    workdir = Path(args.workdir or Path(os.environ.get("_CONDOR_SCRATCH_DIR", "/tmp")) / "crumb_work")
    (workdir / "articles").mkdir(parents=True, exist_ok=True)
    for d in docs:
        (workdir / "articles" / f"{d.id}.md").write_text(d.text)

    engine = build(args.model, max_num_seqs=args.max_num_seqs,
                   max_num_batched_tokens=args.max_num_batched_tokens,
                   max_model_len=args.max_model_len, seed=args.seed)
    log = Log(Path(args.results), args.tag)
    done = log.done()
    base = {"dataset": corpus.name, "model": engine.name, "vllm": engine.version,
            "gpu": gpu_name(), "max_num_seqs": args.max_num_seqs,
            "max_num_batched_tokens": args.max_num_batched_tokens,
            "corpus_size": len(docs), "fingerprint": D.fingerprint(corpus),
            "load_s": engine.load_s}
    print(f"[crumb] {len(docs)} articles, {len(queries)} queries, modes {args.modes}, "
          f"engine ready in {engine.load_s:.0f}s on {base['gpu']}", flush=True)

    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    if "calib" in modes and not Path(f"{log.stem}.calib.jsonl").exists():
        calibrate(engine, docs, log, base)
    for mode in modes:
        if mode == "calib":
            continue
        thinking = mode.endswith("_think")
        system = "scan" if mode == "scan" else f"agent_{mode}"
        for q in queries:
            if (system, q.id) in done or (thinking and q.id not in think_ids):
                continue
            row_base = {**base, "system": system, "thinking": thinking,
                        "role": roles.get(q.id, "")}
            engine.reset_cache()
            if mode == "scan":
                r = scan(engine, q, docs, log, row_base)
            else:
                r = agent(engine, q, docs, log, row_base, workdir,
                          inline=mode.startswith("inline"), thinking=thinking,
                          threads=args.threads, seed=args.seed, think_group=args.think_group)
            row = {**row_base, **M.flatten(r, q.gold)}
            log.append(".jsonl", [row])
            print(f"[crumb] {system:18s} {q.id} R={row.get('recall', 0):.2f} "
                  f"P={row.get('precision', 0):.2f} {r.timing['total']:.0f}s", flush=True)


def gpu_name() -> str:
    try:
        import torch
        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


if __name__ == "__main__":
    main()
