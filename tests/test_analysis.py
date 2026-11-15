import numpy as np
import pytest

from findall import analysis, costs
from findall.data import Query, r_bucket, sample_eval_queries
from findall.report import stop_steps, structural_tokens


def test_f1():
    assert analysis.f1(3, 4, 6) == pytest.approx(0.6)
    assert analysis.f1(0, 0, 5) == 0.0


def test_tail_estimate_plug_in_and_pooled():
    sampled = np.array([0, 2])
    assert analysis.tail_false_positives(sampled, 10, pooled=False).tolist() == [0, 20]
    assert analysis.tail_false_positives(sampled, 10, pooled=True).tolist() == [10, 10]


def test_macro_f1():
    tp, fp, n_gold = np.array([2, 1]), np.array([0, 1]), np.array([2, 2])
    assert analysis.macro_f1(tp, fp, n_gold) == pytest.approx((1.0 + 0.5) / 2)


def test_best_threshold_trades_recall_for_precision():
    gold = [np.array([0.9, 0.6])]
    exact_negatives = [np.array([0.7, 0.7, 0.7])]
    no_tail = [np.array([])]
    assert analysis.best_threshold(gold, exact_negatives, no_tail, 0, pooled_tail=True) == 0.9


def test_best_threshold_counts_weighted_tail():
    gold = [np.array([0.9, 0.6])]
    tail = [np.array([0.7])]
    none = [np.array([])]
    assert analysis.best_threshold(gold, none, tail, 0.1, pooled_tail=True) == 0.6
    assert analysis.best_threshold(gold, none, tail, 10, pooled_tail=True) == 0.9


def test_permutation_test_detects_a_consistent_difference():
    rng = np.random.default_rng(0)
    assert analysis.permutation_p(np.full(20, 0.1), 2000, rng) < 0.01
    assert analysis.permutation_p(np.array([0.1, -0.1] * 10), 2000, rng) > 0.5


def test_benjamini_hochberg():
    rejected = analysis.benjamini_hochberg(np.array([0.001, 0.04, 0.03, 0.5]), 0.05)
    assert rejected.tolist() == [True, False, False, False]
    rejected = analysis.benjamini_hochberg(np.array([0.001, 0.02, 0.03, 0.5]), 0.05)
    assert rejected.tolist() == [True, True, True, False]


def test_status():
    assert analysis.status(0.2, True, 0.1, 0.1) == "supported"
    assert analysis.status(-0.05, True, -0.08, 0.1) == "refuted"
    assert analysis.status(0.0, False, -0.05, 0.1) == "no worse"
    assert analysis.status(0.0, False, -0.2, 0.1) == "not shown"
    assert analysis.status(0.0, False, -0.05, 0.0) == "not shown"


def test_crossover_interpolates_in_log_n():
    sizes, deltas = np.array([100, 1000, 10000]), np.array([-0.1, 0.1, 0.4])
    assert analysis.crossover(sizes, deltas) == pytest.approx(10**2.5)
    assert analysis.crossover(sizes, np.array([0.1, 0.2, 0.3])) is None


def test_k_eq_and_partial_scan():
    assert costs.k_eq(cost_s=7.5, retrieval_s=0.4, s_doc=0.071) == 100
    assert costs.k_eq(cost_s=0.1, retrieval_s=0.4, s_doc=0.071) == 0
    assert costs.scan_recall_at_cost(0.8, cost_s=35.5, corpus_size=1000, s_doc=0.071) == 0.4
    assert costs.scan_recall_at_cost(0.8, cost_s=500, corpus_size=1000, s_doc=0.071) == 0.8


def test_structural_tokens_counts_only_new_text():
    steps = [
        {"prompt_tokens": 100, "completion_tokens": 10, "compacted": False},
        {"prompt_tokens": 610, "completion_tokens": 20, "compacted": False},
        {"prompt_tokens": 250, "completion_tokens": 5, "compacted": True},
    ]
    assert structural_tokens(steps).tolist() == [100, 500, 150]


def test_last_mark_is_never_before_self_stop():
    summary = {"self_stop_step": 4, "last_find_step": 2, "n_steps": 15}
    assert stop_steps(summary) == {"self_stop": 4, "last_mark": 4, "harness_end": 14}


def test_stratified_sample_keeps_proportions_and_halves():
    def query(i: int, domain: str, n_gold: int) -> Query:
        gold = {f"d{j}": 2 for j in range(n_gold)}
        return Query(f"q{i:03d}", "text", "eval", "", domain, "_", gold)

    pool = [query(i, "films", 1) for i in range(60)] + [
        query(i, "books", 12) for i in range(60, 100)
    ]
    sampled = sample_eval_queries(pool, 10, np.random.default_rng(0))
    assert [q.domain for q in sampled].count("films") == 6
    assert sorted(q.half for q in sampled).count("A") == 5
    assert [r_bucket(n) for n in (1, 2, 3, 9, 10, 20)] == [0, 0, 1, 1, 2, 2]
