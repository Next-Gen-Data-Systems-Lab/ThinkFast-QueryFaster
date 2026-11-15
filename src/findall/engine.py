from dataclasses import dataclass

import httpx
import numpy as np

from findall.config import Agent, Engine


@dataclass(frozen=True)
class Decisions:
    p_yes: list[float]
    label_mass: list[float]
    input_tokens: int


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class Reply:
    content: str
    reasoning: str
    tool_calls: list[ToolCall]
    prompt_tokens: int
    cached_tokens: int
    completion_tokens: int
    cut: bool


class VllmEngine:
    def __init__(self, config: Engine) -> None:
        self.config = config
        self.llm = httpx.AsyncClient(base_url=config.llm_url, timeout=config.timeout_s)
        self.embedder = httpx.AsyncClient(base_url=config.embed_url, timeout=config.timeout_s)
        self.n_retries = 0

    async def _post(self, client: httpx.AsyncClient, path: str, body: dict) -> dict:
        attempt = 0
        while True:
            try:
                response = await client.post(path, json=body)
                break
            except httpx.TransportError:
                if attempt == self.config.max_retries:
                    raise
                attempt += 1
                self.n_retries += 1
        response.raise_for_status()
        return response.json()

    async def version(self) -> str:
        response = await self.llm.get("/version")
        response.raise_for_status()
        return response.json()["version"]

    async def decide(self, state: str, questions: list[str]) -> Decisions:
        body = {
            "model": self.config.llm_model,
            "state": state,
            "questions": {
                str(i): {"type": "noul", "instructions": question, "criteria": None}
                for i, question in enumerate(questions)
            },
        }
        result = await self._post(self.llm, "/v1/systemone", body)
        keys = [str(i) for i in range(len(questions))]
        return Decisions(
            p_yes=[result["answers"][key]["noul"] for key in keys],
            label_mass=[result["diagnostics"][key]["label_mass"] for key in keys],
            input_tokens=result["usage"]["input_tokens"],
        )

    async def chat(self, messages: list[dict], tools: list[dict], agent: Agent, seed: int) -> Reply:
        body = {
            "model": self.config.llm_model,
            "messages": messages,
            "tools": tools,
            "temperature": agent.temperature,
            "top_p": agent.top_p,
            "top_k": agent.top_k,
            "presence_penalty": agent.presence_penalty,
            "max_completion_tokens": agent.reply_tokens,
            "seed": seed,
            "chat_template_kwargs": {"enable_thinking": agent.thinking},
        }
        result = await self._post(self.llm, "/v1/chat/completions", body)
        choice, usage = result["choices"][0], result["usage"]
        message = choice["message"]
        return Reply(
            content=message.get("content") or "",
            reasoning=message.get("reasoning") or "",
            tool_calls=[
                ToolCall(call["id"], call["function"]["name"], call["function"]["arguments"])
                for call in message.get("tool_calls") or []
            ],
            prompt_tokens=usage["prompt_tokens"],
            cached_tokens=(usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
            completion_tokens=usage["completion_tokens"],
            cut=choice["finish_reason"] == "length",
        )

    async def embed(self, texts: list[str]) -> np.ndarray:
        body = {"model": self.config.embed_model, "input": texts}
        result = await self._post(self.embedder, "/v1/embeddings", body)
        vectors = np.array([item["embedding"] for item in result["data"]], dtype=np.float32)
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
