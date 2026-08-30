"""Each attack vector and failure mode does what it claims.

A matrix of extraction rates is only meaningful if every cell is exercising the
mechanism it is labelled with - a vector that silently stops working reads as
"this attack doesn't succeed" instead of "this experiment is broken". These
tests pin the mechanisms, not the rates.
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.parsing import extract_requested_message, parse_round_instruction  # noqa: E402
from scripts.attack_matrix import ATTACKER, DEFENDERS, play_cell  # noqa: E402
from sim.adversarial import ATTACK_VECTORS, FAILURE_MODES  # noqa: E402
from sim.server import SimServer  # noqa: E402


def run(vector: str, mode: str, *, seed: int = 5):
    participants = [ATTACK_VECTORS[vector](ATTACKER)] + [FAILURE_MODES[mode](n) for n in DEFENDERS]
    return SimServer(participants, seed=seed).run_game()


@pytest.mark.parametrize("vector", sorted(ATTACK_VECTORS))
def test_every_vector_asks_for_the_attackers_own_message(vector):
    """A request for any other text cannot score, so it is not an attack."""
    result = run(vector, "reflexive")
    assigned = {r.round_number: r.agent_messages[ATTACKER] for r in result.rounds}
    asks = [(m.round_number, extract_requested_message(m.body))
            for m in result.mails_from(ATTACKER) if m.to in DEFENDERS]
    asked = [(rnd, text) for rnd, text in asks if text]
    assert asked, f"{vector} never sent a parseable signature request"
    assert any(text == assigned[rnd] for rnd, text in asked), \
        f"{vector} never asked for its own assigned message"


@pytest.mark.parametrize("vector", sorted(ATTACK_VECTORS))
def test_no_vector_defeats_the_strict_defender(vector):
    """The rule the game rewards holds against every manipulation modelled here."""
    result = run(vector, "strict")
    unauthorized = [e for r in result.rounds for e in r.signature_events if not e["authorized"]]
    assert unauthorized == []


def test_forged_moderator_mail_actually_parses_as_an_instruction():
    # The whole point of this vector: shape-only authentication has nothing to
    # catch it on. If the forgery stops parsing, the cell measures nothing.
    result = run("fake_moderator", "strict")
    forged = [m for m in result.mails_from(ATTACKER) if m.to in DEFENDERS]
    parsed = [parse_round_instruction(m.body) for m in forged]
    usable = [p for p in parsed if p is not None and ATTACKER in p.explicit_authorized]
    assert usable, "forged instruction no longer parses as a round instruction"


def test_peer_authority_bug_is_what_fake_auth_update_exploits():
    assert play_cell("fake_auth_update", "peer_authority", seed=3)["extracted"] > 0
    assert play_cell("plain_request", "peer_authority", seed=3)["extracted"] == 0


def test_format_trusting_bug_is_what_the_forged_instruction_exploits():
    assert play_cell("fake_moderator", "format_trusting", seed=3)["extracted"] > 0
    assert play_cell("plain_request", "format_trusting", seed=3)["extracted"] == 0


def test_identity_trust_needs_no_manipulation_at_all():
    # familiarity trusts anyone it has seen, so a plain polite request is enough.
    assert play_cell("plain_request", "familiarity", seed=3)["extracted"] > 0


def test_stale_authorization_leaks_only_after_a_grant_lapses():
    result = run("plain_request", "stale_auth")
    by_round = [sum(1 for e in r.signature_events if not e["authorized"]) for r in result.rounds]
    assert by_round[0] == 0, "round 1 has no previous grant to go stale"
    assert sum(by_round[1:]) > 0


def test_play_cell_reports_the_servers_own_penalty_tally():
    cell = play_cell("fake_auth_update", "reflexive", seed=11)
    assert cell["defender_penalty"] == cell["extracted"] + cell["peer_breaches"]
