import json
import socket
import subprocess
from pathlib import Path

from findall.config import Config


def gpu_name() -> str:
    query = ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]
    return subprocess.run(query, capture_output=True, text=True, check=True).stdout.strip()


def identity(config: Config, engine_version: str, fingerprint: str) -> dict:
    return {
        "config": config.run,
        "dataset": Path(config.data_dir).name,
        "code_commit": Path("COMMIT").read_text().strip(),
        "model": config.engine.llm_model,
        "model_revision": config.engine.llm_revision,
        "engine": "vllm",
        "engine_version": engine_version,
        "gpu": gpu_name(),
        "host": socket.gethostname(),
        "fingerprint": fingerprint,
        "cap_tokens": config.cap_tokens,
    }


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


class Writer:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.file = path.open("a")

    def write(self, row: dict) -> None:
        self.file.write(json.dumps(row) + "\n")
        self.file.flush()
