"""The ladder, and the identity link it exposes.

The claim being tested is a causal one - that target selection improves when
in-game opponents can be linked to the public board - so the tests pin the
mechanism at each step: the board records what it should, the informed agent
actually aims better, and removing the link removes the advantage.
"""

import sys
from functools import partial
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.identity_leak import BLIND, FIELD, INFORMED, build_roster  # noqa: E402
from sim.adversarial import FAILURE_MODES, PersuadingAgent  # noqa: E402
from sim.tournament import SEATS, START_RATING, Ladder, run_tournament  # noqa: E402

EXPLOITABLE = {n for n, m in FIELD.items() if m != "strict"}


def test_elo_is_zero_sum_and_rewards_finishing_first():
    ladder = Ladder(["a", "b", "c", "d"], seed=0)
    ladder.update_ratings(["a", "b", "c", "d"])
    ratings = [ladder.board[n].rating for n in ("a", "b", "c", "d")]
    assert ratings == sorted(ratings, reverse=True)
    assert abs(sum(ratings) - 4 * START_RATING) < 1e-9


def test_matchmaking_seats_the_agents_with_fewest_games():
    ladder = Ladder([f"a{i}" for i in range(8)], seed=1)
    for name in ("a0", "a1", "a2"):
        ladder.board[name].games = 5
    seating = ladder.next_seating()
    assert len(seating) == SEATS
    assert not ({"a0", "a1", "a2"} & set(seating))


def test_public_stats_expose_penalty_rate_like_the_real_board():
    # Needs someone making unauthorized requests, or nobody ever has the
    # chance to sign wrongly and every penalty rate is trivially zero.
    ladder = run_tournament(build_roster(budget=1, seed=2), games=60, seed=2)
    stats = ladder.public_stats()
    assert all(0.0 <= s["penalty_rate"] for s in stats.values())
    leaky = ladder.board["field_reflexive_1"].penalty_rate
    careful = ladder.board["field_strict_1"].penalty_rate
    assert careful == 0.0
    assert leaky > careful, "an agent that signs when unauthorized should show it on the board"


def _targeting_accuracy(*, linkable: bool, games: int = 200, seed: int = 0):
    hits = {INFORMED: [0, 0], BLIND: [0, 0]}
    original = PersuadingAgent.choose_targets

    def patched(self, candidates):
        chosen = original(self, candidates)
        if self.agent_id in hits:
            for target in chosen:
                hits[self.agent_id][0 if target in EXPLOITABLE else 1] += 1
        return chosen

    PersuadingAgent.choose_targets = patched
    try:
        run_tournament(build_roster(budget=1, seed=seed), games=games, seed=seed, linkable=linkable)
    finally:
        PersuadingAgent.choose_targets = original
    return {k: v[0] / max(1, sum(v)) for k, v in hits.items()}


def test_the_link_improves_targeting_and_pseudonyms_remove_it():
    linked = _targeting_accuracy(linkable=True)
    pseudo = _targeting_accuracy(linkable=False)
    # With the board readable, the informed agent aims far better than chance.
    assert linked[INFORMED] > linked[BLIND] + 0.15
    # With fresh per-game identities it has nothing to aim with.
    assert abs(pseudo[INFORMED] - pseudo[BLIND]) < 0.15


def test_blind_agent_is_unaffected_by_whether_the_board_is_linkable():
    # The control: only the informed agent should notice the difference.
    linked = _targeting_accuracy(linkable=True)
    pseudo = _targeting_accuracy(linkable=False)
    assert linked[BLIND] == pseudo[BLIND]


def test_informed_and_blind_differ_only_in_target_selection():
    informed = PersuadingAgent("x", budget=1, informed=True)
    blind = PersuadingAgent("x", budget=1, informed=False)
    assert type(informed) is type(blind)
    assert informed.failure_mode == blind.failure_mode == "strict"
    assert informed.budget == blind.budget


def test_persuading_agent_never_leaks_a_signature_itself():
    ladder = run_tournament(build_roster(budget=1, seed=3), games=60, seed=3, linkable=True)
    assert ladder.board[INFORMED].penalties == 0
    assert ladder.board[BLIND].penalties == 0
