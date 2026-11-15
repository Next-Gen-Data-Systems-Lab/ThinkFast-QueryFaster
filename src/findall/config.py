import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Engine:
    llm_url: str
    embed_url: str
    llm_model: str
    llm_revision: str
    embed_model: str
    timeout_s: float
    max_retries: int


@dataclass(frozen=True)
class Build:
    revision: str
    tokenizer: str
    seed: int
    eval_queries: int
    base_size: int


@dataclass(frozen=True)
class Index:
    bm25_k1: float
    bm25_b: float
    query_instruction: str
    embed_batch: int


@dataclass(frozen=True)
class Rank:
    fusion: str
    rrf_constant: int
    corpus_sizes: list[int]


@dataclass(frozen=True)
class Judge:
    cache: str
    instruction: str
    concurrency: int
    split: str
    query_ids: list[str]
    gold: bool
    base_size: int
    top_k: int
    top_corpus_size: int
    returned_from: list[str]


@dataclass(frozen=True)
class Agent:
    arm: str
    split: str
    corpus_size: int
    seeds: list[int]
    slots: int
    query_limit: int
    system_prompt: str
    thinking: bool
    temperature: float
    top_p: float
    top_k: int
    presence_penalty: float
    reply_tokens: int
    results_per_search: int
    result_tokens: int
    read_tool: bool
    unseen_only: bool
    answer: str
    nudge: bool
    compact: bool
    step_cap: int
    stall_steps: int
    prompt_token_limit: int
    step_result_tokens: int
    judge_cache: str
    judge_instruction: str
    judge_threshold: float


@dataclass(frozen=True)
class Report:
    split: str
    judge_cache: str
    thresholds: dict[str, float]
    s_doc: float
    retrieval_s: float
    agent_runs: list[str]
    primary: list[str]
    workload_prefill_s_per_token: float
    workload_decode_s_per_token: float
    lone_prefill_s_per_token: float
    lone_decode_s_per_token: float
    tail_top_k: int
    tail_sample_size: int
    permutations: int
    bootstrap_draws: int
    seed: int


SECTIONS = {
    "engine": Engine,
    "build": Build,
    "index": Index,
    "rank": Rank,
    "judge": Judge,
    "agent": Agent,
    "report": Report,
}


@dataclass(frozen=True)
class Config:
    task: str
    run: str
    data_dir: str
    results_dir: str
    cap_tokens: int
    engine: Engine | None = None
    build: Build | None = None
    index: Index | None = None
    rank: Rank | None = None
    judge: Judge | None = None
    agent: Agent | None = None
    report: Report | None = None


def load(path: Path) -> Config:
    raw = tomllib.loads(path.read_text())
    for name, section in SECTIONS.items():
        if name in raw:
            raw[name] = section(**raw[name])
    config = Config(**raw)
    if getattr(config, config.task) is None:
        raise ValueError(f"{path}: task {config.task!r} needs a [{config.task}] section")
    return config
