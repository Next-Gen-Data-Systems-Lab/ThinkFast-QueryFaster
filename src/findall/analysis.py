import numpy as np


def f1(true_positives: float, n_predicted: float, n_gold: int) -> float:
    return 2 * true_positives / (n_predicted + n_gold) if n_predicted + n_gold else 0.0


def tail_false_positives(sampled_tail_fp: np.ndarray, weight: float, pooled: bool) -> np.ndarray:
    """Per-query false positives outside the judged stratum, from a nested random sample.

    The plug-in form is unbiased for the count but biases per-query F1 upward; the
    pooled form replaces each query's count by the mean and biases it downward.
    """
    if pooled:
        return np.full(len(sampled_tail_fp), weight * sampled_tail_fp.mean())
    return weight * sampled_tail_fp


def macro_f1(tp: np.ndarray, fp: np.ndarray, n_gold: np.ndarray) -> float:
    return float(np.mean(2 * tp / (2 * tp + fp + (n_gold - tp))))


def best_threshold(
    gold_scores: list[np.ndarray],
    exact_negative_scores: list[np.ndarray],
    tail_negative_scores: list[np.ndarray],
    tail_weight: float,
    pooled_tail: bool,
) -> float:
    """The threshold maximising macro F1 over queries, with tail negatives weighted to size."""
    candidates = np.unique(np.concatenate(gold_scores))
    n_gold = np.array([len(scores) for scores in gold_scores])
    best, best_f1 = float(candidates[0]), -1.0
    for threshold in candidates:
        tp = np.array([(scores >= threshold).sum() for scores in gold_scores])
        exact_fp = np.array([(scores >= threshold).sum() for scores in exact_negative_scores])
        tail_fp = np.array([(scores >= threshold).sum() for scores in tail_negative_scores])
        fp = exact_fp + tail_false_positives(tail_fp, tail_weight, pooled_tail)
        score = macro_f1(tp, fp, n_gold)
        if score > best_f1:
            best, best_f1 = float(threshold), score
    return best


def permutation_p(differences: np.ndarray, draws: int, rng: np.random.Generator) -> float:
    """Two-sided paired sign-flip test on the mean difference."""
    observed = abs(differences.mean())
    signs = rng.choice([-1.0, 1.0], size=(draws, len(differences)))
    permuted = np.abs((signs * differences).mean(axis=1))
    return float((1 + (permuted >= observed - 1e-12).sum()) / (1 + draws))


def bootstrap_interval(
    differences: np.ndarray, draws: int, rng: np.random.Generator
) -> tuple[float, float]:
    samples = rng.choice(differences, size=(draws, len(differences))).mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return float(low), float(high)


def benjamini_hochberg(p_values: np.ndarray, alpha: float) -> np.ndarray:
    """Which hypotheses are rejected at false discovery rate alpha."""
    order = np.argsort(p_values)
    passed = p_values[order] <= alpha * np.arange(1, len(p_values) + 1) / len(p_values)
    n_rejected = passed.nonzero()[0].max() + 1 if passed.any() else 0
    rejected = np.zeros(len(p_values), dtype=bool)
    rejected[order[:n_rejected]] = True
    return rejected


def status(mean_difference: float, rejected: bool, interval_low: float, margin: float) -> str:
    """Section 1 of the design; margin is None-like 0 for claims without a no-worse status."""
    if rejected:
        return "supported" if mean_difference > 0 else "refuted"
    if margin and interval_low > -margin:
        return "no worse"
    return "not shown"


def crossover(corpus_sizes: np.ndarray, deltas: np.ndarray) -> float | None:
    """N at which Delta crosses zero, interpolated linearly in log N; None if it does not."""
    for i in range(len(deltas) - 1):
        if deltas[i] * deltas[i + 1] < 0:
            log_low, log_high = np.log(corpus_sizes[i]), np.log(corpus_sizes[i + 1])
            fraction = deltas[i] / (deltas[i] - deltas[i + 1])
            return float(np.exp(log_low + fraction * (log_high - log_low)))
    return None
