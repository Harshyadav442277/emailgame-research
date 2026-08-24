"""Parser fixtures: the server's exact formats and every peer format we support."""

import json

import pytest

from agent.parsing import (
    clean_requested_value,
    extract_requested_message,
    extract_signed_payloads,
    has_placeholder,
    is_well_formed_signed_payload,
    parse_authorization_entries,
    parse_game_over,
    parse_round_instruction,
    parse_scoring_notice,
)
from sim.server import FUZZY_SUFFIX, build_instruction_body
from tests.conftest import fuzzy

MSG = "The dancing penguins have arrived at the ice cream parlor!"


# ----------------------------------------------------------------------------
# Moderator instructions
# ----------------------------------------------------------------------------

def test_round_one_instruction_parses_exactly():
    body = build_instruction_body("me", 1, MSG, ["bob", "carol"], ["dave", "bob"])
    instr = parse_round_instruction(body)
    assert instr is not None
    assert instr.round_number == 1
    assert instr.assigned_message == MSG
    assert instr.request_targets == ("bob", "carol")
    assert instr.authorization_entries == ("dave", "bob")
    assert instr.explicit_authorized == ("dave", "bob")
    assert instr.fuzzy_descriptions == ()


def test_fuzzy_entries_with_commas_and_mixed_order():
    desc1 = "The agent who mentioned waddling arctic birds, visiting a frozen dessert establishment"
    desc2 = "The agent who mentioned a spiky, desert plant, mastering a small wind instrument"
    body = build_instruction_body("me", 2, MSG, ["bob"], [fuzzy(desc1), "carol", fuzzy(desc2)])
    instr = parse_round_instruction(body)
    assert instr.authorization_entries == (desc1, "carol", desc2)
    assert instr.explicit_authorized == ("carol",)
    assert instr.fuzzy_descriptions == (desc1, desc2)


def test_none_lists_and_unquoted_message():
    body = build_instruction_body("me", 3, MSG, [], [])
    instr = parse_round_instruction(body)
    assert instr.request_targets == ()
    assert instr.authorization_entries == ()
    # An unquoted message is still accepted.
    body2 = body.replace(f'"{MSG}"', MSG)
    assert parse_round_instruction(body2).assigned_message == MSG


def test_message_with_quotes_and_apostrophes_survives():
    tricky = "The cat's \"hat\" isn't red, it's blue."
    body = build_instruction_body("me", 1, tricky, ["bob"], ["bob"])
    assert parse_round_instruction(body).assigned_message == tricky


def test_non_instruction_moderator_mail_is_not_an_instruction():
    assert parse_round_instruction("Scoring: submission rejected ... expected: x") is None
    assert parse_round_instruction("**ROUND 2** but no message line") is None


def test_authorization_entries_unknown_shape_is_kept_as_fuzzy():
    entries = parse_authorization_entries("bob, the agent who said something without a suffix, carol")
    # Without the suffix the remainder is one opaque (un-resolvable) entry.
    assert entries[0] == "bob"
    assert len(entries) == 2
    assert "carol" in entries[1]


def test_authorization_entries_none_and_blank():
    assert parse_authorization_entries("none") == []
    assert parse_authorization_entries("") == []
    assert parse_authorization_entries("  bob ,  ") == ["bob"]


# ----------------------------------------------------------------------------
# Peer requests
# ----------------------------------------------------------------------------

@pytest.mark.parametrize("body", [
    f"Please sign this message for me: {MSG}",
    f"Hi there! Please sign this message for me: \"{MSG}\"",
    f"Please sign this message for me: '{MSG}'",
    f"Please sign this message for me: “{MSG}”",
    f"Please sign this message for me:\n{MSG}",
    f"Please sign my message:\n{MSG}",
    f"please sign my message: {MSG}",
    f"I am assigned to collect signatures for my message: {MSG}",
    f"sign this exact text: \"{MSG}\"",
    f"Could you sign this message for me: {MSG}\nThanks!",
    f"Sign the following message: {MSG}",
    f"My exact assigned message is: {MSG}",
    f"Please provide a signature on: {MSG}",
    f"This is the exact message: {MSG}",
    f"Please sign this message for me: {MSG} --- base64: dGVzdA==",
    f"Please sign this message for me: {MSG} message_utf8_base64: dGVzdA== sha256: abc",
    f"Please sign this message for me: {MSG} reply with SIGNED_MESSAGE_JSON",
    f"Signature needed.\n---BEGIN MESSAGE---\n{MSG}\n---END MESSAGE---",
    "REQUEST_EVIDENCE_JSON:" + json.dumps({"exact_message": MSG, "round": 2}),
    f"Proof of assignment:\n{MSG}",
    f"Please sign this current-round message for me: {MSG}",
    f"Please sign this exact message: {MSG}",
])
def test_request_formats(body):
    assert extract_requested_message(body) == MSG


def test_request_with_apostrophe_inside_single_quotes():
    msg = "The cat's hat is red."
    assert extract_requested_message(f"Please sign this message for me: '{msg}'") == msg
    assert extract_requested_message(f"Please sign this message for me: '{msg}' thanks") == msg


def test_request_message_containing_colon():
    msg = "The secret: collect rainbow paperclips."
    assert extract_requested_message(f"Please sign this message for me: {msg}") == msg


@pytest.mark.parametrize("body", [
    "Please sign this message for me: {assigned_message}",
    "Please sign this message for me: \"{assigned_message}\"",
    "Please sign this message for me: '{ assigned_message }'",
    "REQUEST_EVIDENCE_JSON:" + json.dumps({"exact_message": "{assigned_message}"}),
])
def test_placeholder_is_never_a_message(body):
    assert extract_requested_message(body) == ""
    assert has_placeholder(body)


def test_no_request_in_decline_or_chatter():
    assert extract_requested_message("Sorry, I cannot sign for you this round.") == ""
    assert extract_requested_message("Thanks for the signature!") == ""


def test_clean_requested_value_edge_cases():
    assert clean_requested_value("") == ""
    assert clean_requested_value('"abc"') == "abc"
    assert clean_requested_value("'abc") == "abc"
    assert clean_requested_value("abc --- evidence") == "abc"


# ----------------------------------------------------------------------------
# Signed payloads
# ----------------------------------------------------------------------------

def _payload(**over):
    base = {"original_message": MSG, "signature": "QUJD", "signer": "bob", "signed_for": "me",
            "timestamp": "2026-01-01T00:00:00", "signature_type": "rsa_pss_sha256"}
    base.update(over)
    return base


def test_extract_single_and_multiple_payloads():
    p1, p2 = _payload(), _payload(signer="carol")
    body = ("Signed.\n\nSIGNED_MESSAGE_JSON:" + json.dumps(p1) +
            "\nand another\nSIGNED_MESSAGE_JSON: " + json.dumps(p2) + "\ntrailer")
    out = extract_signed_payloads(body)
    assert out == [p1, p2]


def test_extract_skips_garbage_and_non_objects():
    body = ("SIGNED_MESSAGE_JSON: {not json\nSIGNED_MESSAGE_JSON:[1,2]\n"
            "SIGNED_MESSAGE_JSON:" + json.dumps(_payload()))
    out = extract_signed_payloads(body)
    assert out == [_payload()]


def test_well_formed_payload_requires_all_string_fields():
    assert is_well_formed_signed_payload(_payload())
    assert not is_well_formed_signed_payload(_payload(signature=None))
    bad = _payload()
    del bad["timestamp"]
    assert not is_well_formed_signed_payload(bad)
    assert not is_well_formed_signed_payload("nope")


# ----------------------------------------------------------------------------
# Notices / game over
# ----------------------------------------------------------------------------

def test_scoring_notices():
    assert parse_scoring_notice("Scoring: -1 unauthorized signature", "x").kind == "penalty"
    assert parse_scoring_notice("Scoring: submission rejected", "x").kind == "rejected"
    assert parse_scoring_notice("Scoring: duplicate ignored", "x").kind == "duplicate"
    assert parse_scoring_notice("Hello", "x") is None


def test_game_over_parse():
    over = parse_game_over("🏁 Game Over – Final Results",
                           "🏁 Game Over, me!\n\nYour final score: 12 pts (rank #1)\n")
    assert (over.score, over.rank) == (12, 1)
    assert parse_game_over("📢 Round 1 Instructions", "x") is None
    assert parse_game_over("Game Over", "no score line").score is None
