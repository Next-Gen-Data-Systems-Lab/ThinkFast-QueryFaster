import numpy as np


def k_eq(cost_s: float, retrieval_s: float, s_doc: float) -> int:
    return max(int((cost_s - retrieval_s) / s_doc), 0)


def scan_recall_at_cost(
    final_recall: float, cost_s: float, corpus_size: int, s_doc: float
) -> float:
    return min(1.0, cost_s / (corpus_size * s_doc)) * final_recall


def step_cost_s(
    prefill_tokens: np.ndarray,
    decoded_tokens: np.ndarray,
    tool_s: np.ndarray,
    prefill_s_per_token: float,
    decode_s_per_token: float,
) -> np.ndarray:
    return prefill_tokens * prefill_s_per_token + decoded_tokens * decode_s_per_token + tool_s
