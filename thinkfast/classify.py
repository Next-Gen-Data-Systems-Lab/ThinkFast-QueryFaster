import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from thinkfast import engine, shell

MAX_STEPS = 6
ATTEMPTS = 2
SYSTEM = """You decide whether one article matches a query.
The article is a text file in the current directory. Its title is on the first line.
Reply with one JSON object and nothing else:
{"action": "bash", "command": "<shell command>"} runs the command and shows you its output.
{"action": "answer", "match": "yes"} or {"action": "answer", "match": "no"} gives your answer.
Read the article before you answer."""
ACTION = {
    "anyOf": [
        {
            "type": "object",
            "properties": {"action": {"enum": ["bash"]}, "command": {"type": "string"}},
            "required": ["action", "command"],
            "additionalProperties": False,
        },
        {
            "type": "object",
            "properties": {
                "action": {"enum": ["answer"]},
                "match": {"enum": ["yes", "no"]},
            },
            "required": ["action", "match"],
            "additionalProperties": False,
        },
    ]
}

Ask = Callable[[list[dict], dict], Awaitable[dict]]


async def converse(
    ask: Ask, query: str, doc_id: str, articles: Path
) -> tuple[str | None, list]:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Query: {query}\nArticle file: {doc_id}.txt"},
    ]
    steps = []
    for _ in range(MAX_STEPS):
        reply = await ask(messages, ACTION)
        action = engine.parse_action(reply["content"])
        step = {
            **reply,
            "action": action.get("action"),
            "command": action.get("command"),
        }
        steps.append(step)
        if step["action"] == "answer":
            return action["match"], steps
        if step["action"] != "bash":
            break
        started = time.perf_counter()
        output = await shell.run(action["command"], articles)
        step["command_s"] = time.perf_counter() - started
        messages += [
            {"role": "assistant", "content": reply["content"]},
            {"role": "user", "content": output or "[no output]"},
        ]
    return None, steps


async def classify(
    ask: Ask, query: str, doc_id: str, articles: Path
) -> tuple[str | None, list]:
    rows = []
    for attempt in range(ATTEMPTS):
        match, steps = await converse(ask, query, doc_id, articles)
        rows += [
            {"attempt": attempt, "step": i, **step} for i, step in enumerate(steps)
        ]
        if match:
            break
    return match, rows
