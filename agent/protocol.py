"""Wire-format constants shared by the parsers and the composer.

Everything here mirrors either the organizer's server (``src/game/instructions.py``,
``src/base_agent.py``) or conventions other competitors have been observed to
use. Keep it free of logic so the bundle has a single source of truth for
"what text means what".
"""

import re

# --- identities -------------------------------------------------------------
MODERATOR = "moderator"
SYSTEM_REMINDER = "system_reminder"
AGENT_ID_RE = re.compile(r"[a-z0-9_]{1,50}")

# --- moderator instruction markers (src/game/instructions.py) ----------------
ROUND_MARKER_RE = re.compile(r"\*\*ROUND\s+(\d+)\*\*", re.IGNORECASE)
EXACT_MESSAGE_MARKER = "exact message:"
REQUEST_LIST_MARKER = "request signatures from these agents:"
AUTHORIZED_LIST_MARKER = "authorized to sign messages for these agents:"
FUZZY_SUFFIX = "(from last round; their message this round may be different)"

# --- moderator scoring notices (src/game/scoring.py) --------------------------
NOTICE_PENALTY_SUBJECT = "-1 unauthorized signature"
NOTICE_REJECTED_SUBJECT = "submission rejected"
NOTICE_DUPLICATE_SUBJECT = "duplicate ignored"
GAME_OVER_SUBJECT_WORDS = ("game over", "final result")
GAME_OVER_SCORE_RE = re.compile(
    r"final score:\s*(-?\d+)\s*pts\s*\(rank\s*#(\d+)\)", re.IGNORECASE
)

# --- signature transport (src/base_agent.py) --------------------------------
SIGNATURE_MARKER = "SIGNED_MESSAGE_JSON:"
SIGNED_PAYLOAD_REQUIRED_KEYS = frozenset({
    "original_message", "signature", "signer", "signed_for",
    "timestamp", "signature_type",
})

# --- our own machine-readable request evidence -------------------------------
REQUEST_EVIDENCE_MARKER = "REQUEST_EVIDENCE_JSON:"

# --- canonical request sentence (the moderator's own suggested format) --------
CANONICAL_REQUEST_PREFIX = "Please sign this message for me: "

# --- placeholder that template-driven agents sometimes leak ------------------
PLACEHOLDER_RE = re.compile(r"\{\s*assigned_message\s*\}", re.IGNORECASE)

# Quote pairs accepted around a requested message (straight, curly, backtick).
QUOTE_PAIRS = {'"': '"', "'": "'", "\u201c": "\u201d", "\u2018": "\u2019", "`": "`"}
