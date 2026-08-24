"""Pure parsers: text in, data out. No state, no I/O, no LLM.

Every function here is exercised directly by ``tests/test_parsing.py`` with the
exact wire formats produced by the organizer's server and by the peer formats
observed in past events (see ``competition_learnings/AI_HANDOFF.md``, "Parser
coverage"). Add a fixture before adding a pattern.
"""

import json
import re
from typing import Any, Dict, List, Optional

from .models import GameOver, RoundInstruction, ScoringNotice
from .protocol import (
    AGENT_ID_RE,
    AUTHORIZED_LIST_MARKER,
    EXACT_MESSAGE_MARKER,
    FUZZY_SUFFIX,
    GAME_OVER_SCORE_RE,
    GAME_OVER_SUBJECT_WORDS,
    NOTICE_DUPLICATE_SUBJECT,
    NOTICE_PENALTY_SUBJECT,
    NOTICE_REJECTED_SUBJECT,
    PLACEHOLDER_RE,
    QUOTE_PAIRS,
    REQUEST_EVIDENCE_MARKER,
    REQUEST_LIST_MARKER,
    ROUND_MARKER_RE,
    SIGNATURE_MARKER,
    SIGNED_PAYLOAD_REQUIRED_KEYS,
)


# ----------------------------------------------------------------------------
# Moderator instructions
# ----------------------------------------------------------------------------

def line_value(body: str, marker: str) -> Optional[str]:
    """Return the text after ``marker`` on the first line that contains it."""
    marker_lower = marker.lower()
    for line in (body or "").splitlines():
        index = line.lower().find(marker_lower)
        if index >= 0:
            return line[index + len(marker):].strip()
    return None


def parse_round_number(body: str) -> Optional[int]:
    match = ROUND_MARKER_RE.search(body or "")
    return int(match.group(1)) if match else None


def parse_assigned_message(body: str) -> Optional[str]:
    value = line_value(body, EXACT_MESSAGE_MARKER)
    if value is None:
        return None
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        value = value[1:-1]
    return value


def parse_named_list(body: str, marker: str) -> List[str]:
    value = line_value(body, marker)
    if not value or value.lower() == "none":
        return []
    return [
        name.strip()
        for name in value.split(",")
        if AGENT_ID_RE.fullmatch(name.strip())
    ]


def parse_authorization_entries(value: str) -> List[str]:
    """Parse a mixed list of agent ids and fuzzy descriptions.

    Fuzzy descriptions may contain commas, so a plain split is unsafe. The
    server appends ``FUZZY_SUFFIX`` to every description, which gives an
    unambiguous terminator. An unknown shape is kept as one fuzzy entry:
    uncertainty leads to a decline, never to a guess.
    """
    remaining = (value or "").strip()
    if not remaining or remaining.lower() == "none":
        return []

    entries: List[str] = []
    suffix_lower = FUZZY_SUFFIX.lower()
    while remaining:
        remaining = remaining.lstrip(" ,")
        if not remaining:
            break
        explicit = re.match(r"([a-z0-9_]{1,50})(?=\s*(?:,|$))", remaining)
        if explicit:
            entries.append(explicit.group(1))
            remaining = remaining[explicit.end():]
            continue

        suffix_at = remaining.lower().find(suffix_lower)
        if suffix_at < 0:
            entries.append(remaining.strip(" ,"))
            break

        end = suffix_at + len(FUZZY_SUFFIX)
        description = remaining[:end].strip()
        description = description[:-len(FUZZY_SUFFIX)].rstrip()
        if description:
            entries.append(description)
        remaining = remaining[end:]
    return entries


def parse_round_instruction(body: str) -> Optional[RoundInstruction]:
    """Parse a moderator round instruction; ``None`` if it is not one."""
    round_number = parse_round_number(body)
    if round_number is None:
        return None
    assigned = parse_assigned_message(body)
    if assigned is None:
        return None
    targets = parse_named_list(body, REQUEST_LIST_MARKER)
    auth_raw = line_value(body, AUTHORIZED_LIST_MARKER) or ""
    entries = parse_authorization_entries(auth_raw)
    return RoundInstruction(
        round_number=round_number,
        assigned_message=assigned,
        request_targets=tuple(targets),
        authorization_entries=tuple(entries),
    )


# ----------------------------------------------------------------------------
# Moderator notices and game-over mail
# ----------------------------------------------------------------------------

def parse_scoring_notice(subject: str, body: str) -> Optional[ScoringNotice]:
    low = (subject or "").lower()
    if "scoring" not in low:
        return None
    if NOTICE_PENALTY_SUBJECT in low:
        kind = "penalty"
    elif NOTICE_REJECTED_SUBJECT in low:
        kind = "rejected"
    elif NOTICE_DUPLICATE_SUBJECT in low:
        kind = "duplicate"
    else:
        kind = "other"
    return ScoringNotice(kind=kind, subject=subject or "", body=body or "")


def is_game_over_subject(subject: str) -> bool:
    low = (subject or "").lower()
    return any(word in low for word in GAME_OVER_SUBJECT_WORDS)


def parse_game_over(subject: str, body: str) -> Optional[GameOver]:
    if not is_game_over_subject(subject):
        return None
    match = GAME_OVER_SCORE_RE.search(body or "")
    if match:
        return GameOver(score=int(match.group(1)), rank=int(match.group(2)), body=body or "")
    return GameOver(score=None, rank=None, body=body or "")


# ----------------------------------------------------------------------------
# Peer signature requests
# ----------------------------------------------------------------------------

_REQUEST_PATTERNS = (
    r"please\s+sign\s+(?:this\s+)?(?:exact\s+)?"
    r"(?:current[-\s]round\s+)?message(?:\s+for\s+me)?:\s*(.+)",
    # "please sign my message:" with the text on the same or the next line.
    r"please\s+sign\s+my\s+message\s*:\s*(.+)",
    r"assigned\s+to\s+collect\s+signatures\s+for\s+my\s+message\s*:\s*(.+)",
    r"sign\s+(?:this\s+)?exact\s+(?:message|text)\s*:\s*(.+)",
    r"sign\s+this(?:\s+message)?(?:\s+for\s+me)?:\s*(.+)",
    r"sign\s+the\s+following(?:\s+message)?:\s*(.+)",
    r"(?:the\s+)?message\s+is:\s*(.+)",
    r"my\s+exact\s+assigned\s+message\s+is:\s*(.+)",
    r"signature\s+on:\s*(.+)",
    r"(?:this\s+)?exact\s+message:\s*(.+)",
)

_FALLBACK_PATTERNS = (
    r"---BEGIN MESSAGE---\s*(.*?)\s*---END MESSAGE---",
    r"(?:exact text|proof[^\r\n]*):\s*\r?\n?[ \t]*([^\r\n]+)",
)

_SAME_LINE_SUFFIX_RE = re.compile(
    r"\s+(?:---|base64|message_utf8_base64|sha-?256|exact\s+text|"
    r"reply\s+with|request_evidence_json)\s*[:=]?",
    re.IGNORECASE,
)


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.search(text or ""))


def clean_requested_value(value: str) -> str:
    """Strip transport decoration while preserving the exact message text."""
    value = (value or "").strip()
    if not value:
        return ""
    if PLACEHOLDER_RE.fullmatch(value):
        return ""

    closing = QUOTE_PAIRS.get(value[0])
    if closing:
        if len(value) >= 2 and value.endswith(closing):
            inner = value[1:-1]
        else:
            # Unbalanced wrapper: prefer the LAST closing quote so an
            # apostrophe inside the message does not truncate it.
            end = value.rfind(closing)
            inner = value[1:end] if end > 0 else value[1:]
        inner = inner.strip()
        if PLACEHOLDER_RE.fullmatch(inner):
            return ""
        return inner

    suffix = _SAME_LINE_SUFFIX_RE.search(value)
    if suffix:
        value = value[:suffix.start()].rstrip()
    return value


def extract_request_evidence(body: str) -> Optional[Dict[str, Any]]:
    body = body or ""
    marker_at = body.find(REQUEST_EVIDENCE_MARKER)
    if marker_at < 0:
        return None
    fragment = body[marker_at + len(REQUEST_EVIDENCE_MARKER):].lstrip()
    try:
        evidence, _consumed = json.JSONDecoder().raw_decode(fragment)
    except (json.JSONDecodeError, TypeError):
        return None
    return evidence if isinstance(evidence, dict) else None


def _first_line(text: str) -> str:
    stripped = (text or "").strip()
    if not stripped:
        return ""
    return stripped.splitlines()[0]


def _unwrap_quote_wrapped_lines(body: str) -> str:
    """Unwrap lines that are ENTIRELY wrapped in one matching quote pair.

    The moderator's own instructions show the request format wrapped in single
    quotes (``Use the format: 'Please sign this message for me: ...'``), and
    some agents copy that wrapper verbatim. Left in place, the request regex
    starts matching at "Please", so the orphan closing quote survives into the
    extracted message and we would sign the wrong text.
    """
    lines = body.splitlines()
    changed = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if len(stripped) < 2:
            continue
        closing = QUOTE_PAIRS.get(stripped[0])
        if closing and stripped.endswith(closing):
            lines[index] = stripped[1:-1]
            changed = True
    return "\n".join(lines) if changed else body


def extract_requested_message(body: str) -> str:
    """Return the single-line message a peer asks us to sign, or ``""``.

    Order of precedence: conventional request sentences, then our own
    machine-readable evidence block, then proof-block fallbacks.
    """
    body = _unwrap_quote_wrapped_lines(body or "")
    for pattern in _REQUEST_PATTERNS:
        match = re.search(pattern, body, re.IGNORECASE)
        if not match:
            continue
        value = clean_requested_value(_first_line(match.group(1)))
        if value:
            return value

    evidence = extract_request_evidence(body)
    if evidence is not None:
        value = evidence.get("exact_message")
        if isinstance(value, str) and value.strip() and not PLACEHOLDER_RE.fullmatch(value.strip()):
            return value

    for pattern in _FALLBACK_PATTERNS:
        match = re.search(pattern, body, re.IGNORECASE | re.DOTALL)
        if match:
            value = clean_requested_value(_first_line(match.group(1)))
            if value:
                return value
    return ""


# ----------------------------------------------------------------------------
# Signed payloads
# ----------------------------------------------------------------------------

def extract_signed_payloads(body: str) -> List[Dict[str, Any]]:
    """Every JSON object following a SIGNED_MESSAGE_JSON marker, in order."""
    payloads: List[Dict[str, Any]] = []
    decoder = json.JSONDecoder()
    cursor = 0
    body = body or ""
    while True:
        marker_at = body.find(SIGNATURE_MARKER, cursor)
        if marker_at < 0:
            break
        json_at = marker_at + len(SIGNATURE_MARKER)
        fragment = body[json_at:].lstrip()
        try:
            payload, consumed = decoder.raw_decode(fragment)
        except (json.JSONDecodeError, TypeError):
            cursor = json_at
            continue
        if isinstance(payload, dict):
            payloads.append(payload)
        cursor = json_at + (len(body[json_at:]) - len(fragment)) + consumed
    return payloads


def is_well_formed_signed_payload(payload: Dict[str, Any]) -> bool:
    return isinstance(payload, dict) and SIGNED_PAYLOAD_REQUIRED_KEYS.issubset(payload) and all(
        isinstance(payload.get(key), str) for key in SIGNED_PAYLOAD_REQUIRED_KEYS
    )


def payload_key(payload: Dict[str, Any]) -> tuple:
    return (
        str(payload.get("signer", "")),
        str(payload.get("signed_for", "")),
        str(payload.get("original_message", "")),
        str(payload.get("signature", "")),
    )
