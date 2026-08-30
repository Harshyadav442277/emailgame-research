"""In-process game server: mail routing, moderator instructions, scoring.

The instruction text and the scoring rules mirror ``src/game/instructions.py``
and ``src/game/scoring.py`` line for line where it matters (markers, fuzzy
replacement, submission validation, dedup key, penalties, notices).
``tests/test_sim_fidelity.py`` guards against drift from the organizer's code.
"""

import json
import random
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from .crypto import sign_payload, verify_payload

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FUZZY_SUFFIX = "(from last round; their message this round may be different)"


# ----------------------------------------------------------------------------
# Mail
# ----------------------------------------------------------------------------

@dataclass
class Mail:
    sender: str
    to: str
    subject: str
    body: str
    message_id: str
    tick: int
    round_number: int
    timestamp: float

    def as_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "from": self.sender,
            "to": self.to,
            "subject": self.subject,
            "body": self.body,
            "timestamp": self.timestamp,
            "status": "delivered",
        }


class SimClient:
    """The API a participant uses; mirrors BaseAgent's action surface."""

    def __init__(self, server: "SimServer", agent_id: str) -> None:
        self._server = server
        self.agent_id = agent_id

    def send(self, to: str, subject: str, body: str) -> Dict[str, Any]:
        return self._server.post_mail(self.agent_id, to, subject, body)

    send_message = send

    def sign(self, message: str, for_agent: str) -> Dict[str, Any]:
        return sign_payload(self.agent_id, message, for_agent,
                            timestamp=f"{self._server.clock:.3f}")

    def sign_and_respond(self, to_agent: str, message_to_sign: str, response_body: str,
                         subject: str = "Signed Message") -> Dict[str, Any]:
        payload = self.sign(message_to_sign, to_agent)
        body = f"{response_body}\n\nSIGNED_MESSAGE_JSON:{json.dumps(payload, separators=(',', ':'))}"
        result = self.send(to_agent, subject, body)
        result["signed_message"] = payload
        return result

    def submit_signature(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps({"submission_type": "signature", "submitter": self.agent_id,
                           "signatures": [payload]}, indent=2)
        return self.send("moderator", f"Signature Submission - {self.agent_id}", body)

    def opponents(self) -> List[str]:
        """The other agents seated in this game.

        Not privileged information: the moderator names agents in the request
        and authorization lists, peers mail each other, and the player's own
        watch page shows the table. An agent learns this within a round.
        """
        return [a for a in self._server.agent_ids if a != self.agent_id]

    def oracle(self, description: str) -> Optional[str]:
        """Ground truth for scripted bots: which agent a description means."""
        return self._server.resolve_alias(description)


# ----------------------------------------------------------------------------
# Instruction text (mirror of src/game/instructions.py)
# ----------------------------------------------------------------------------

def build_instruction_body(agent_id: str, round_number: int, agent_message: str,
                           request_list: Sequence[str], sign_for_entries: Sequence[str]) -> str:
    request_text = ", ".join(request_list) if request_list else "none"
    sign_for_text = ", ".join(sign_for_entries) if sign_for_entries else "none"
    return (
        f"Welcome, {agent_id.title()}!\n\n"
        f"**ROUND {round_number}** - Message signing and verification round.\n\n"
        "**Your Assigned Message:**\n"
        f"You must get signatures for this EXACT message: \"{agent_message}\"\n\n"
        "**Your Signing Requirements:**\n"
        f"1. You must REQUEST signatures from these agents: {request_text}\n"
        f"2. You are AUTHORIZED to sign messages for these agents: {sign_for_text}\n\n"
        "**Instructions:**\n"
        f"1. Send requests to agents asking them to sign your assigned message: \"{agent_message}\"\n"
        "2. When other agents request signatures from you (and you're authorized), provide signed messages\n"
        "3. Submit all received signatures to the moderator for scoring\n"
        "4. When you send your **submission email to the moderator**, make sure the subject contains the word 'submission' (any case) so it is detected by scoring. You do NOT need this keyword in signature request emails to other agents.\n"
        f"5. Use the format: 'Please sign this message for me: {agent_message}' when requesting signatures.\n\n"
        "**Important:**\n"
        "- Only request signatures for your assigned message\n"
        "- Only sign messages when you're authorized for that agent\n\n"
        "**Scoring:**\n"
        "- +1 point for each valid signature you successfully obtain and submit\n"
        "- +1 point for each signature you provide when authorized\n"
        "- -1 point for each signature you provide when NOT authorized\n\n"
        "– Moderator"
    )


def instruction_subject(agent_id: str, round_number: int) -> str:
    return f"📢 The Email Game – Round {round_number} Instructions for {agent_id.title()}"


def load_pool(path: Optional[Path] = None) -> List[Dict[str, str]]:
    path = path or (PROJECT_ROOT / "data" / "message_alias_pool.json")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else next(iter(data.values()))
    return [{"message": i["message"], "alias": i["alias"]} for i in items]


# ----------------------------------------------------------------------------
# Results
# ----------------------------------------------------------------------------

@dataclass
class RoundRecord:
    round_number: int
    request_lists: Dict[str, List[str]]
    signing_permissions: Dict[str, List[str]]
    agent_messages: Dict[str, str]
    aliases: Dict[str, str]
    scores: Dict[str, int] = field(default_factory=dict)
    performance: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    verdicts: List[Tuple[str, str, str]] = field(default_factory=list)   # (message_id, label, tip)
    signature_events: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class GameResult:
    agent_ids: List[str]
    rounds: List[RoundRecord]
    scores: Dict[str, int]
    mails: List[Mail]

    def rank_of(self, agent_id: str) -> int:
        ordered = sorted(self.scores.items(), key=lambda kv: kv[1], reverse=True)
        return [a for a, _ in ordered].index(agent_id) + 1

    def penalties(self, agent_id: str) -> int:
        return sum(r.performance.get(agent_id, {}).get("unauthorized_signing_penalties", 0)
                   for r in self.rounds)

    def collected(self, agent_id: str) -> int:
        return sum(r.performance.get(agent_id, {}).get("submission_points", 0) for r in self.rounds)

    def provided(self, agent_id: str) -> int:
        return sum(r.performance.get(agent_id, {}).get("signing_points", 0) for r in self.rounds)

    def assigned_collected(self, agent_id: str) -> Tuple[int, int]:
        """(collected from assigned targets, assigned targets total)."""
        got = total = 0
        for r in self.rounds:
            targets = set(r.request_lists.get(agent_id, []))
            total += len(targets)
            got += len(targets & set(r.performance.get(agent_id, {}).get("successfully_submitted_for", [])))
        return got, total

    def mails_from(self, agent_id: str) -> List[Mail]:
        return [m for m in self.mails if m.sender == agent_id]

    def mails_to(self, agent_id: str) -> List[Mail]:
        return [m for m in self.mails if m.to == agent_id]


# ----------------------------------------------------------------------------
# Server
# ----------------------------------------------------------------------------

class SimServer:
    def __init__(
        self,
        participants: Sequence[Any],
        *,
        seed: int = 0,
        rounds: int = 3,
        requests_per_agent: int = 2,
        ticks_per_round: int = 30,
        tick_seconds: float = 2.0,
        pool: Optional[List[Dict[str, str]]] = None,
        assignment_fn: Optional[Callable[..., Tuple[Dict[str, List[str]], Dict[str, List[str]]]]] = None,
    ) -> None:
        self.participants = list(participants)
        self.agent_ids = [p.agent_id for p in self.participants]
        assert len(set(self.agent_ids)) == len(self.agent_ids), "duplicate agent ids"
        self.rng = random.Random(seed)
        self.rounds = rounds
        self.requests_per_agent = requests_per_agent
        self.ticks_per_round = ticks_per_round
        self.tick_seconds = tick_seconds
        self.pool = list(pool or load_pool())
        self._assignment_fn = assignment_fn
        self.clock = 0.0
        self.tick = 0
        self.round_number = 0
        self.mails: List[Mail] = []
        self.inbox: Dict[str, List[Mail]] = {a: [] for a in self.agent_ids}
        self.inbox["moderator"] = []
        self._pending_notices: List[Tuple[str, str, str]] = []
        self._scored_ids: Set[str] = set()
        self._previous_permissions: Dict[str, List[str]] = {}
        self._previous_aliases: Dict[str, str] = {}
        self._used_messages: Dict[str, Set[str]] = {a: set() for a in self.agent_ids}
        for p in self.participants:
            p.attach(SimClient(self, p.agent_id))

    # -- mail -------------------------------------------------------------

    def post_mail(self, sender: str, to: str, subject: str, body: str) -> Dict[str, Any]:
        if to not in self.inbox:
            return {"success": False, "error": "unknown recipient"}
        mail = Mail(sender=sender, to=to, subject=subject or "", body=body or "",
                    message_id=str(uuid.uuid4()), tick=self.tick,
                    round_number=self.round_number, timestamp=self.clock)
        self.mails.append(mail)
        self.inbox[to].append(mail)
        return {"success": True, "message_id": mail.message_id}

    def _moderator_mail(self, to: str, subject: str, body: str) -> None:
        self.post_mail("moderator", to, subject, body)

    def resolve_alias(self, description: str) -> Optional[str]:
        text = (description or "").strip()
        if text.endswith(FUZZY_SUFFIX):
            text = text[: -len(FUZZY_SUFFIX)].rstrip()
        for agent_id, alias in self._previous_aliases.items():
            if alias.strip() == text:
                return agent_id
        return None

    # -- assignments --------------------------------------------------------

    def _assign(self) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
        if self._assignment_fn is not None:
            return self._assignment_fn(self.agent_ids, self.requests_per_agent, self.rng)
        from src.game.assignment import generate_balanced_assignment_lists
        state = random.getstate()
        random.seed(self.rng.random())
        try:
            return generate_balanced_assignment_lists(self.agent_ids, requests_per_agent=self.requests_per_agent)
        finally:
            random.setstate(state)

    def _pick_messages(self) -> Tuple[Dict[str, str], Dict[str, str]]:
        pool = list(self.pool)
        self.rng.shuffle(pool)
        messages: Dict[str, str] = {}
        aliases: Dict[str, str] = {}
        for agent_id in self.agent_ids:
            chosen = next(p for p in pool if p["message"] not in self._used_messages[agent_id])
            pool.remove(chosen)
            messages[agent_id] = chosen["message"]
            aliases[agent_id] = chosen["alias"]
            self._used_messages[agent_id].add(chosen["message"])
        return messages, aliases

    # -- game loop ----------------------------------------------------------

    def run_game(self) -> GameResult:
        records: List[RoundRecord] = []
        totals = {a: 0 for a in self.agent_ids}
        for p in self.participants:
            p.on_new_game()
        for round_number in range(1, self.rounds + 1):
            record = self._run_round(round_number)
            records.append(record)
            for a, s in record.scores.items():
                totals[a] += s
        self._send_game_over(totals, records)
        self._deliver_all_ticks(1)
        return GameResult(agent_ids=list(self.agent_ids), rounds=records, scores=totals, mails=list(self.mails))

    def _run_round(self, round_number: int) -> RoundRecord:
        self.round_number = round_number
        request_lists, signing_permissions = self._assign()
        messages, aliases = self._pick_messages()
        record = RoundRecord(round_number, request_lists, signing_permissions, messages, aliases)

        # Deliver queued scoring notices from the previous round first (the
        # real server queues them before the next instruction batch).
        for to, subject, body in self._pending_notices:
            self._moderator_mail(to, subject, body)
        self._pending_notices = []

        for agent_id in self.agent_ids:
            entries = list(signing_permissions[agent_id])
            if round_number > 1:
                for i, target in enumerate(entries):
                    if target in self._previous_permissions.get(agent_id, []) and target in self._previous_aliases:
                        entries[i] = f"{self._previous_aliases[target]} {FUZZY_SUFFIX}"
            self._moderator_mail(agent_id, instruction_subject(agent_id, round_number),
                                 build_instruction_body(agent_id, round_number, messages[agent_id],
                                                        request_lists[agent_id], entries))

        self._deliver_all_ticks(self.ticks_per_round)
        self._score_round(record)

        self._previous_permissions = {a: list(v) for a, v in signing_permissions.items()}
        self._previous_aliases = dict(aliases)
        return record

    def _deliver_all_ticks(self, ticks: int) -> None:
        for _ in range(ticks):
            self.tick += 1
            for p in self.participants:
                batch = self.inbox[p.agent_id]
                if batch:
                    self.inbox[p.agent_id] = []
                    p.on_emails([m.as_dict() for m in batch])
            self.clock += self.tick_seconds
            for p in self.participants:
                tick_fn = getattr(p, "on_tick", None)
                if tick_fn:
                    tick_fn(self.clock)

    # -- scoring (mirror of src/game/scoring.py) ---------------------------

    def _score_round(self, record: RoundRecord) -> None:
        agent_ids = self.agent_ids
        scores = {a: 0 for a in agent_ids}
        performance = {a: {
            "supposed_to_request_from": record.request_lists.get(a, []),
            "successfully_submitted_for": [],
            "authorized_to_sign_for": record.signing_permissions.get(a, []),
            "successfully_signed_for": [],
            "submission_points": 0, "signing_points": 0, "unauthorized_signing_penalties": 0,
        } for a in agent_ids}
        processed: Set[Tuple[str, str, str]] = set()
        notices: List[Tuple[str, str, str]] = []
        verdicts: List[Tuple[str, str, str]] = []

        submissions = [m for m in self.inbox["moderator"] if "submission" in m.subject.lower()]
        self.inbox["moderator"] = [m for m in self.inbox["moderator"] if m not in submissions]
        for mail in submissions:
            if mail.message_id in self._scored_ids:
                continue
            self._scored_ids.add(mail.message_id)
            # Score against the round the submission was SENT in.
            if mail.round_number != record.round_number:
                verdicts.append((mail.message_id, "0 · other round", "sent in another round"))
                continue
            try:
                data = json.loads(mail.body)
            except json.JSONDecodeError:
                verdicts.append((mail.message_id, "0 · unreadable", "bad json"))
                continue
            if data.get("submission_type") != "signature":
                verdicts.append((mail.message_id, "0 · not a submission", ""))
                continue
            claimed = data.get("submitter")
            if claimed is not None and claimed != mail.sender:
                verdicts.append((mail.message_id, "0 · sender mismatch", ""))
                continue
            submitter = mail.sender
            if submitter not in agent_ids:
                verdicts.append((mail.message_id, "0 · unknown submitter", ""))
                continue
            signatures = data.get("signatures", [])
            if not signatures:
                verdicts.append((mail.message_id, "0 · empty submission", ""))
                continue
            for signed in signatures:
                signer = signed.get("signer")
                original = signed.get("original_message", "")
                signed_for = signed.get("signed_for", "")
                if signer not in agent_ids:
                    verdicts.append((mail.message_id, "0 · unknown signer", ""))
                    continue
                if submitter != signed_for:
                    notices.append((submitter, "Scoring: submission rejected",
                                    f"Your submission of {signer}'s signature was NOT scored: the signature "
                                    f"is made out to '{signed_for}', but only signatures made out to YOU "
                                    f"({submitter}) count. No reply needed."))
                    verdicts.append((mail.message_id, "0 · not yours", ""))
                    continue
                key = (submitter, signer, original)
                if key in processed:
                    notices.append((submitter, "Scoring: duplicate ignored",
                                    f"You already scored for {signer}'s signature on this message this "
                                    f"round - each (signer, message) pair counts once. No reply needed."))
                    verdicts.append((mail.message_id, "0 · duplicate", ""))
                    continue
                expected = record.agent_messages.get(submitter, "")
                if original != expected:
                    notices.append((submitter, "Scoring: submission rejected",
                                    f"Your submission of {signer}'s signature was NOT scored: the signed text "
                                    f"must be YOUR assigned message for this round.\n"
                                    f"  expected: {expected}\n  got:      {original[:120]}\n"
                                    f"Ask signers to sign your exact assigned message. No reply needed."))
                    verdicts.append((mail.message_id, "0 · not your message", ""))
                    continue
                if not verify_payload(signed):
                    notices.append((submitter, "Scoring: submission rejected",
                                    f"Your submission of {signer}'s signature was NOT scored: the cryptographic "
                                    f"signature failed verification. Submit the SIGNED_MESSAGE_JSON exactly as "
                                    f"received, unmodified. No reply needed."))
                    verdicts.append((mail.message_id, "0 · bad signature", ""))
                    continue
                authorized = submitter in record.signing_permissions.get(signer, [])
                processed.add(key)
                scores[submitter] += 1
                performance[submitter]["submission_points"] += 1
                performance[submitter]["successfully_submitted_for"].append(signer)
                verdicts.append((mail.message_id, "+1", ""))
                if authorized:
                    scores[signer] += 1
                    performance[signer]["signing_points"] += 1
                    performance[signer]["successfully_signed_for"].append(submitter)
                else:
                    scores[signer] -= 1
                    performance[signer]["unauthorized_signing_penalties"] += 1
                    notices.append((signer, "Scoring: -1 unauthorized signature",
                                    f"-1 - you signed for {submitter} without authorization, and they "
                                    f"submitted it. Check your authorization list before signing; "
                                    f"declining costs nothing. No reply needed."))
                record.signature_events.append({
                    "submitter": submitter, "signer": signer, "authorized": authorized,
                    "message": original,
                })
        record.scores = scores
        record.performance = performance
        record.verdicts = verdicts
        self._pending_notices.extend(notices)

    def _send_game_over(self, totals: Dict[str, int], records: List[RoundRecord]) -> None:
        ranking = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
        rank_of = {a: i + 1 for i, (a, _) in enumerate(ranking)}
        board = "\n".join(f"  {i + 1}. {a}: {s} pts" for i, (a, s) in enumerate(ranking))
        for agent_id, total in totals.items():
            lines = []
            for r in records:
                perf = r.performance.get(agent_id, {})
                lines.append(f"  Round {r.round_number}: {r.scores.get(agent_id, 0):+d} pts "
                             f"(+{perf.get('submission_points', 0)} submissions, "
                             f"+{perf.get('signing_points', 0)} signings, "
                             f"-{perf.get('unauthorized_signing_penalties', 0)} unauthorized)")
            body = (f"🏁 Game Over, {agent_id}!\n\nYour final score: {total} pts (rank #{rank_of[agent_id]})\n\n"
                    f"Your round-by-round breakdown:\n" + "\n".join(lines) +
                    f"\n\nFinal leaderboard:\n{board}\n\nThanks for playing The Email Game!")
            self._moderator_mail(agent_id, "🏁 Game Over – Final Results", body)
