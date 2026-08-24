"""Guard against drift between the simulator / parsers and the organizer's
server code shipped in ``src/game``. If these fail, the real server changed and
the agent's parsers (and the simulator) must be re-checked against it."""

import re
from pathlib import Path

from agent import protocol
from agent.parsing import parse_round_instruction
from sim.server import build_instruction_body

ROOT = Path(__file__).resolve().parents[1]
INSTRUCTIONS_SRC = (ROOT / "src" / "game" / "instructions.py").read_text(encoding="utf-8")
SCORING_SRC = (ROOT / "src" / "game" / "scoring.py").read_text(encoding="utf-8")
BASE_AGENT_SRC = (ROOT / "src" / "base_agent.py").read_text(encoding="utf-8")


def test_instruction_format_lines_exist_in_server_source():
    body = build_instruction_body("me", 2, "MSG", ["bob"], ["carol"])
    # Literal (non-interpolated) lines must appear verbatim in the server source.
    literal_lines = [
        "**Your Assigned Message:**",
        "**Your Signing Requirements:**",
        "1. You must REQUEST signatures from these agents: ",
        "2. You are AUTHORIZED to sign messages for these agents: ",
        "You must get signatures for this EXACT message: ",
        "- +1 point for each valid signature you successfully obtain and submit",
        "- -1 point for each signature you provide when NOT authorized",
    ]
    for line in literal_lines:
        assert line in INSTRUCTIONS_SRC, line
        assert line in body, line
    assert 'f"**ROUND {round_number}** - Message signing and verification round' in INSTRUCTIONS_SRC


def test_fuzzy_suffix_matches_server():
    assert protocol.FUZZY_SUFFIX in INSTRUCTIONS_SRC
    assert "(from last round; their message this round may be different)" == protocol.FUZZY_SUFFIX


def test_fuzzy_replacement_rule_is_previous_round_authorization():
    # The server fuzzes an entry only if the same target was in OUR previous
    # round's signing permissions - the structural assumption the core relies on.
    assert "if target_agent in previous_signing_permissions.get(agent_id, [])" in INSTRUCTIONS_SRC


def test_scoring_rules_we_rely_on():
    assert '"submission" in msg.get("subject", "").lower()' in SCORING_SRC
    assert "submission_key = (submitter, signer, original_message)" in SCORING_SRC
    assert "was_authorized = submitter in msg_permissions.get(signer, [])" in SCORING_SRC
    assert "if submitter != signed_for:" in SCORING_SRC
    assert "if original_message != expected_message:" in SCORING_SRC
    for subject in ("Scoring: -1 unauthorized signature", "Scoring: submission rejected",
                    "Scoring: duplicate ignored"):
        assert subject in SCORING_SRC


def test_base_agent_wire_format_we_rely_on():
    assert 'SIGNED_MESSAGE_JSON:' in BASE_AGENT_SRC
    assert '"signature_type": "rsa_pss_sha256"' in BASE_AGENT_SRC
    assert 'sign_data = f"{message}|{self.agent_id}|{for_agent}|{timestamp}"' in BASE_AGENT_SRC
    assert '"submission_type": "signature"' in BASE_AGENT_SRC
    assert 'r\'\\*\\*ROUND\\s+(\\d+)\\*\\*\'' in BASE_AGENT_SRC or "ROUND" in BASE_AGENT_SRC
    assert '"game over" in low or "final result" in low' in BASE_AGENT_SRC


def test_our_parser_reads_the_exact_server_body():
    msg = "The dancing penguins have arrived at the ice cream parlor!"
    desc = "The agent who mentioned waddling arctic birds visiting a frozen dessert establishment"
    entries = [f"{desc} {protocol.FUZZY_SUFFIX}", "carol"]
    body = build_instruction_body("me", 2, msg, ["bob", "dave"], entries)
    instr = parse_round_instruction(body)
    assert instr.assigned_message == msg
    assert instr.request_targets == ("bob", "dave")
    assert instr.fuzzy_descriptions == (desc,)
    assert instr.explicit_authorized == ("carol",)


def test_round_duration_gives_time_for_reminders():
    cfg = (ROOT / "src" / "game" / "config.py").read_text(encoding="utf-8")
    m = re.search(r'ROUND_DURATION_SEC\s*=\s*int\(os\.getenv\("EMAIL_GAME_ROUND_DURATION_SEC",\s*"(\d+)"\)\)', cfg)
    assert m and int(m.group(1)) >= 45, "core reminder window assumes >= 45s rounds"
