import asyncio
import json
import math
import time
from collections.abc import Callable
from pathlib import Path

import httpx
import numpy as np

URL = "http://localhost:8000"
EMBED_URL = "http://localhost:8001/v1/embeddings"
EMBED_MODEL = "Qwen/Qwen3-Embedding-8B"
QUESTION = 'Does this article match the query "{query}"?'
SAMPLING = {
    False: {
        "temperature": 0.7,
        "top_p": 0.8,
        "top_k": 20,
        "max_completion_tokens": 8192,
    },
    True: {
        "temperature": 1.0,
        "top_p": 0.95,
        "top_k": 20,
        "max_completion_tokens": 8192,
    },
}
TOTALS = (
    "request_queue_time_seconds_sum",
    "request_prefill_time_seconds_sum",
    "request_decode_time_seconds_sum",
    "request_prefill_time_seconds_count",
    "prompt_tokens_total",
    "generation_tokens_total",
    "prefix_cache_hits_total",
    "prefix_cache_queries_total",
    "num_preemptions_total",
)


def connect() -> httpx.AsyncClient:
    """Idle connections are dropped before vLLM's 5 s keep-alive closes them, or a request
    sent on one the server just closed fails with a ReadError the server never logs."""
    limits = httpx.Limits(
        max_connections=None, max_keepalive_connections=None, keepalive_expiry=2.0
    )
    transport = httpx.AsyncHTTPTransport(retries=3, limits=limits)
    return httpx.AsyncClient(base_url=URL, timeout=600, transport=transport)


async def post(client: httpx.AsyncClient, path: str, body: dict) -> tuple[dict, float]:
    started = time.perf_counter()
    response = await client.post(path, json=body)
    response.raise_for_status()
    return response.json(), time.perf_counter() - started


def parse_action(content: str) -> dict:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {}


def stage_seconds(metrics: dict) -> dict:
    return {
        "wait_s": (metrics["queue_time_ms"] or 0) / 1000,
        "prefill_s": (metrics["time_to_first_token_ms"] or 0) / 1000,
        "decode_s": (metrics["generation_time_ms"] or 0) / 1000,
    }


async def chat(
    client: httpx.AsyncClient,
    model: str,
    messages: list[dict],
    schema: dict,
    thinking: bool,
    cache_salt: str,
) -> dict:
    body = {
        "model": model,
        "messages": messages,
        **SAMPLING[thinking],
        "chat_template_kwargs": {"enable_thinking": thinking},
        "cache_salt": cache_salt,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "action", "schema": schema},
        },
    }
    started = time.time()
    result, request_s = await post(client, "/v1/chat/completions", body)
    choice, usage = result["choices"][0], result["usage"]
    return {
        "request_id": result["id"],
        "started": started,
        "content": choice["message"]["content"] or "",
        "reasoning": choice["message"].get("reasoning") or "",
        "cut": choice["finish_reason"] == "length",
        "request_s": request_s,
        **stage_seconds(result["metrics"]),
        "prompt_tokens": usage["prompt_tokens"],
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        or 0,
        "completion_tokens": usage["completion_tokens"],
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get(
            "reasoning_tokens"
        )
        or 0,
    }


async def embed(client: httpx.AsyncClient, texts: list[str]) -> np.ndarray:
    """One unit-length vector per text, from the embedding server."""
    body = {"model": EMBED_MODEL, "input": texts}
    result, _ = await post(client, EMBED_URL, body)
    rows = sorted(result["data"], key=lambda row: row["index"])
    vectors = np.array([row["embedding"] for row in rows], dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


async def systemone(
    client: httpx.AsyncClient, model: str, article: str, question: str
) -> dict:
    body = {
        "model": model,
        "state": article,
        "questions": {"q": {"type": "noul", "instructions": question}},
    }
    result, request_s = await post(client, "/v1/systemone", body)
    return {
        "request_id": result.get("id"),
        "p_yes": result["answers"]["q"]["noul"],
        "request_s": request_s,
        "prompt_tokens": result["usage"]["input_tokens"],
    }


def load_jev_head(directory: Path) -> dict:
    head = json.loads((directory / "adapter_vllm" / "decision_head.json").read_text())
    calibration = json.loads((directory / "calibration.json").read_text())
    start, end = head["slots"]["ranges"]["noul"]
    return {
        "token_ids": head["verbalizer_ids"][start:end],
        "bias": head["bias"][start:end],
        "temperature": calibration["per_kind"]["noul"],
    }


def jev_p_yes(logprobs: dict[str, float], head: dict) -> float:
    no, yes = (
        (logprobs[f"token_id:{token_id}"] + bias) / head["temperature"]
        for token_id, bias in zip(head["token_ids"], head["bias"], strict=True)
    )
    return 1 / (1 + math.exp(no - yes))


async def jev(
    client: httpx.AsyncClient,
    head: dict,
    article: str,
    question: str,
    encode: Callable[[str], list[int]] | None = None,
    cache_salt: str | None = None,
) -> dict:
    """JEV-9B's probability of yes. With `encode`, the prompt is sent as JEV-9B's own
    token ids, for a server whose tokenizer is another model's; with `cache_salt`, it
    shares cached prompts only with requests carrying the same salt."""
    prompt = (
        f"[kind] noul\n[state] {article}\n[question] {question}\n"
        "[options]\nfalse\ntrue\n[decision]:"
    )
    body = {
        "model": "jev-decision",
        "prompt": encode(prompt) if encode else prompt,
        "max_tokens": 1,
        "temperature": 1.0,
        "logprobs": 2,
        "allowed_token_ids": head["token_ids"],
        "add_special_tokens": False,
        "return_tokens_as_token_ids": True,
        **({"cache_salt": cache_salt} if cache_salt else {}),
    }
    result, request_s = await post(client, "/v1/completions", body)
    usage = result["usage"]
    return {
        "request_id": result["id"],
        "p_yes": jev_p_yes(result["choices"][0]["logprobs"]["top_logprobs"][0], head),
        "request_s": request_s,
        **stage_seconds(result["metrics"]),
        "prompt_tokens": usage["prompt_tokens"],
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        or 0,
    }


async def reset_cache(client: httpx.AsyncClient) -> None:
    """Empty the server's prefix cache. vLLM refuses while blocks are held, so retry."""
    for _ in range(10):
        result, _ = await post(client, "/reset_prefix_cache", {})
        if result["success"]:
            return
        await asyncio.sleep(1)
    raise RuntimeError("the prefix cache could not be emptied")


def parse_totals(metrics_text: str) -> dict[str, float]:
    totals = dict.fromkeys(TOTALS, 0.0)
    for line in metrics_text.splitlines():
        name = line.partition("{")[0].removeprefix("vllm:")
        if name in totals:
            totals[name] += float(line.rsplit(" ", 1)[1])
    return totals


async def totals(client: httpx.AsyncClient) -> dict[str, float]:
    response = await client.get("/metrics")
    response.raise_for_status()
    return parse_totals(response.text)
