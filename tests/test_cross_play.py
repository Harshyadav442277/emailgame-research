"""The evaluation harness's own statistics, pinned.

A ranking is only worth publishing if the interval around it is honest, so the
bootstrap and the game-count sweep are tested like any other component.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.cross_play_eval import (  # noqa: E402
    ROSTER,
    SEATS,
    _mean,
    _pooled_ratio,
    bootstrap_ci,
    play_seating,
    sweep_game_counts,
)


def test_bootstrap_ci_brackets_the_point_estimate():
    samples = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    point, lo, hi = bootstrap_ci(samples, _mean, resamples=500, seed=1)
    assert point == 5.5
    assert lo < point < hi


def test_bootstrap_ci_narrows_as_the_sample_grows():
    def width(n):
        _, lo, hi = bootstrap_ci([i % 7 for i in range(n)], _mean, resamples=500, seed=2)
        return hi - lo

    assert width(1000) < width(40)


def test_bootstrap_ci_of_a_constant_sample_has_zero_width():
    point, lo, hi = bootstrap_ci([3.0] * 50, _mean, resamples=200, seed=3)
    assert (point, lo, hi) == (3.0, 3.0, 3.0)


def test_pooled_ratio_weights_by_denominator():
    # 1/1 and 0/99 is 1% collected overall, not the 50% a mean-of-ratios gives.
    assert _pooled_ratio([(1, 1), (0, 99)]) == 0.01


def test_play_seating_is_deterministic_for_a_seed():
    names = sorted(ROSTER)[:SEATS]
    first, _ = play_seating(names, seed=99)
    second, _ = play_seating(names, seed=99)
    assert first == second


def test_play_seating_pairs_are_only_unauthorized_signatures():
    # gullible signs for anyone, attacker asks everyone: the pair list must
    # name the extractor first and the agent who gave the signature second.
    stats, pairs = play_seating(["attacker", "gullible", "honest", "silent"], seed=7)
    assert pairs, "expected the attacker to extract at least one unauthorized signature"
    assert all(extractor == "attacker" and victim == "gullible" for extractor, victim in pairs)
    assert stats["attacker"]["extracted"] == len(pairs)
    assert stats["gullible"]["breached"] == len(pairs)
    assert stats["honest"]["breached"] == 0


def test_sweep_recovers_the_truth_more_often_with_more_games():
    per_agent = {
        "strong": [{"score": 12 + (i % 5)} for i in range(400)],
        "weak": [{"score": 10 + (i % 5)} for i in range(400)],
    }
    rows = {r["games_per_agent"]: r for r in
            sweep_game_counts(per_agent, [5, 200], trials=300, seed=4)}
    assert rows[5]["top1_correct"] < rows[200]["top1_correct"]
    assert rows[200]["top1_correct"] > 0.95
