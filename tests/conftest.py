"""Shared fixtures for the public test slice: a fake clock and builders for
the exact moderator/peer wire formats."""

import json
import sys
from pathlib import Path
from typing import Optional, Sequence

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.models import Email  # noqa: E402
from sim.crypto import sign_payload  # noqa: E402
from sim.server import FUZZY_SUFFIX, build_instruction_body, instruction_subject  # noqa: E402


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def fuzzy(description: str) -> str:
    return f"{description} {FUZZY_SUFFIX}"


def instruction_email(agent_id: str, round_number: int, message: str,
                      targets: Sequence[str], authorized: Sequence[str],
                      message_id: str = "") -> Email:
    return Email(
        sender="moderator",
        subject=instruction_subject(agent_id, round_number),
        body=build_instruction_body(agent_id, round_number, message, list(targets), list(authorized)),
        message_id=message_id or f"instr-{round_number}",
    )


def request_email(sender: str, message: str, *, body: Optional[str] = None) -> Email:
    return Email(sender=sender, subject="Signature request",
                 body=body if body is not None else f"Please sign this message for me: {message}")


def signature_email(signer: str, message: str, for_agent: str, *, via: Optional[str] = None,
                    payload: Optional[dict] = None) -> Email:
    payload = payload or sign_payload(signer, message, for_agent)
    return Email(sender=via or signer, subject="Signed Message",
                 body="Here you go.\n\nSIGNED_MESSAGE_JSON:" + json.dumps(payload, separators=(",", ":")))


def notice_email(kind: str, body: str = "") -> Email:
    subject = {
        "penalty": "Scoring: -1 unauthorized signature",
        "rejected": "Scoring: submission rejected",
        "duplicate": "Scoring: duplicate ignored",
    }[kind]
    return Email(sender="moderator", subject=subject, body=body or "No reply needed.")


def reminder_email() -> Email:
    return Email(sender="system_reminder", subject="Action Completion Reminder", body="REMINDER")


@pytest.fixture
def clock():
    return FakeClock()
