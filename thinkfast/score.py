import numpy as np

TARGET_RECALL = 0.95


def recall(predicted: set[str], gold: set[str]) -> float:
    return len(predicted & gold) / len(gold)


def cutoff(gold_scores: np.ndarray) -> float:
    """The highest cut-off that still says yes to TARGET_RECALL of the listed matches."""
    ranked = np.sort(gold_scores)
    return float(ranked[int((1 - TARGET_RECALL) * len(ranked))])
