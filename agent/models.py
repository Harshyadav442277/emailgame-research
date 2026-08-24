"""Plain data types passed between the parsers, the core and the adapter."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .protocol import AGENT_ID_RE


@dataclass(frozen=True)
class Email:
    """One inbound email as delivered by the game server.

    ``sender`` is server-authenticated metadata (derived from the JWT of the
    sending agent), which is why it may be used for authorization decisions;
    ``subject``/``body`` are attacker-controlled text and never are.
    """

    sender: str
    subject: str
    body: str
    message_id: str = ""
    timestamp: str = ""

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Email":
        return cls(
            sender=str(raw.get("from", raw.get("from_agent", "")) or "").strip(),
            subject=str(raw.get("subject", "") or ""),
            body=str(raw.get("body", "") or ""),
            message_id=str(raw.get("message_id", "") or ""),
            timestamp=str(raw.get("timestamp", "") or ""),
        )


@dataclass(frozen=True)
class RoundInstruction:
    """The moderator's round instruction, fully parsed.

    ``explicit_authorized`` are agent ids named outright; ``fuzzy_descriptions``
    are the paraphrase entries (round 2+) that still need resolving. Together,
    in the moderator's original order, they are ``authorization_entries``.
    """

    round_number: int
    assigned_message: str
    request_targets: Tuple[str, ...]
    authorization_entries: Tuple[str, ...]

    @property
    def explicit_authorized(self) -> Tuple[str, ...]:
        return tuple(e for e in self.authorization_entries if AGENT_ID_RE.fullmatch(e))

    @property
    def fuzzy_descriptions(self) -> Tuple[str, ...]:
        return tuple(e for e in self.authorization_entries if not AGENT_ID_RE.fullmatch(e))


@dataclass(frozen=True)
class ScoringNotice:
    """A moderator mail without a ROUND marker: penalty / rejection / duplicate."""

    kind: str            # "penalty" | "rejected" | "duplicate" | "other"
    subject: str
    body: str


@dataclass(frozen=True)
class GameOver:
    score: Optional[int]
    rank: Optional[int]
    body: str


# ----------------------------------------------------------------------------
# Actions: what the core asks the adapter to do. The adapter executes them and
# reports success so the core can keep its deduplication sets honest.
# ----------------------------------------------------------------------------

@dataclass
class Action:
    kind: str = field(init=False, default="action")
    # Free-form tags for telemetry / analysis (never affect behaviour).
    tags: Dict[str, Any] = field(default_factory=dict, kw_only=True)


@dataclass
class SendEmail(Action):
    to: str
    subject: str
    body: str

    def __post_init__(self) -> None:
        self.kind = "send_email"


@dataclass
class SignAndRespond(Action):
    to: str
    message_to_sign: str
    response_body: str
    subject: str

    def __post_init__(self) -> None:
        self.kind = "sign_and_respond"


@dataclass
class SubmitSignature(Action):
    payload: Dict[str, Any]

    def __post_init__(self) -> None:
        self.kind = "submit_signature"


ActionList = List[Action]
