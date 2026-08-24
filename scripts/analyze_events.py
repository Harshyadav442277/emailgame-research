#!/usr/bin/env python3
"""Metrics from the agent's JSONL telemetry (``runs/<agent>/events-*.jsonl``).

    python scripts/analyze_events.py                    # every events file under runs/
    python scripts/analyze_events.py runs/me/events-20260808.jsonl --json

Answers the questions the retrospective wanted answered from data rather than
impressions: collection rate (assigned and extra), provider completion,
penalties, fuzzy-resolution method mix, LLM calls/latency/tokens, action
latency percentiles, reminders, unparsed peer formats, and per-game results.
"""

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def load_events(paths: Iterable[Path]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        except OSError:
            continue
    return events


def pct(values: List[float], q: float) -> Optional[float]:
    if not values:
        return None
    values = sorted(values)
    index = min(len(values) - 1, max(0, int(round(q * (len(values) - 1)))))
    return round(values[index], 3)


def summarize(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_game: Dict[Any, List[Dict[str, Any]]] = defaultdict(list)
    for event in events:
        by_game[(event.get("agent"), event.get("game"))].append(event)

    games: List[Dict[str, Any]] = []
    totals = Counter()
    action_ms: List[float] = []
    llm_ms: List[float] = []
    request_latency: List[float] = []
    collect_latency: List[float] = []
    fuzzy_methods = Counter()
    unparsed_samples: List[str] = []
    variants = defaultdict(lambda: Counter())

    for (agent, game), evs in sorted(by_game.items(), key=lambda kv: (str(kv[0][0]), kv[0][1] or 0)):
        types = Counter(e.get("type") for e in evs)
        if not (types.get("round_start") or types.get("game_over")):
            continue
        submitted = [e for e in evs if e.get("type") == "submitted"]
        assigned_collected = sum(1 for e in submitted if e.get("assigned"))
        extra_collected = sum(1 for e in submitted if not e.get("assigned"))
        assigned_total = sum(len(e.get("assigned_targets", [])) for e in evs if e.get("type") == "round_start")
        signed = [e for e in evs if e.get("type") == "signed"]
        declined = [e for e in evs if e.get("type") == "declined"]
        notices = Counter(e.get("kind") for e in evs if e.get("type") == "scoring_notice")
        fuzzy_resolved = [e for e in evs if e.get("type") == "fuzzy_resolved"]
        fuzzy_unresolved = [e for e in evs if e.get("type") == "fuzzy_unresolved"]
        llm_calls = [e for e in evs if e.get("type") == "llm_call"]
        over = next((e for e in evs if e.get("type") == "game_over"), None)
        reminders = sum(1 for e in evs if e.get("type") == "request_sent" and e.get("reminder"))
        failures = sum(1 for e in evs if e.get("type") == "action_failed")
        unparsed = [e for e in evs if e.get("type") == "peer_unparsed"]
        for e in unparsed:
            if len(unparsed_samples) < 8:
                unparsed_samples.append(f"{e.get('sender')}: {str(e.get('body_head', ''))[:120]!r}")
        for e in fuzzy_resolved:
            fuzzy_methods[e.get("method")] += 1
        for e in evs:
            if e.get("type") == "action" and isinstance(e.get("ms"), (int, float)):
                action_ms.append(float(e["ms"]))
            if e.get("type") == "llm_call" and isinstance(e.get("ms"), (int, float)):
                llm_ms.append(float(e["ms"]))
            if e.get("type") == "request_sent" and not e.get("reminder") and e.get("assigned") \
                    and isinstance(e.get("since_round_start"), (int, float)):
                request_latency.append(float(e["since_round_start"]))
            if e.get("type") == "submitted" and isinstance(e.get("since_request"), (int, float)):
                collect_latency.append(float(e["since_request"]))
            if e.get("type") == "request_sent" and not e.get("assigned") and e.get("variant"):
                variants[e["variant"]]["sent"] += 1
        for e in submitted:
            if not e.get("assigned"):
                # attribute the extra collection to the variant used for that signer this game
                sent_variants = [x.get("variant") for x in evs
                                 if x.get("type") == "request_sent" and x.get("to") == e.get("signer")
                                 and not x.get("assigned") and x.get("variant")]
                if sent_variants:
                    variants[sent_variants[0]]["collected"] += 1

        record = {
            "agent": agent, "game": game,
            "score": over.get("score") if over else None,
            "rank": over.get("rank") if over else None,
            "rounds": types.get("round_start", 0),
            "assigned_collected": assigned_collected, "assigned_total": assigned_total,
            "extra_collected": extra_collected,
            "provided": len(signed), "declined": len(declined),
            "penalties": notices.get("penalty", 0), "rejected": notices.get("rejected", 0),
            "fuzzy_resolved": len(fuzzy_resolved), "fuzzy_unresolved": len(fuzzy_unresolved),
            "llm_calls": len(llm_calls), "reminders": reminders, "action_failures": failures,
            "peer_unparsed": len(unparsed),
        }
        games.append(record)
        for key in ("assigned_collected", "assigned_total", "extra_collected", "provided", "declined",
                    "penalties", "rejected", "fuzzy_resolved", "fuzzy_unresolved", "llm_calls",
                    "reminders", "action_failures", "peer_unparsed", "rounds"):
            totals[key] += record[key]

    ranks = [g["rank"] for g in games if g.get("rank")]
    scores = [g["score"] for g in games if g.get("score") is not None]
    return {
        "games": games,
        "totals": dict(totals),
        "game_count": len(games),
        "wins": sum(1 for r in ranks if r == 1),
        "mean_score": round(statistics.mean(scores), 2) if scores else None,
        "assigned_collection_rate": round(totals["assigned_collected"] / totals["assigned_total"], 3)
        if totals["assigned_total"] else None,
        "fuzzy_methods": dict(fuzzy_methods),
        "persuasion_variants": {k: dict(v) for k, v in variants.items()},
        "latency": {
            "action_ms_p50": pct(action_ms, 0.5), "action_ms_p95": pct(action_ms, 0.95),
            "llm_ms_p50": pct(llm_ms, 0.5), "llm_ms_p95": pct(llm_ms, 0.95),
            "first_assigned_request_s_p50": pct(request_latency, 0.5),
            "first_assigned_request_s_p95": pct(request_latency, 0.95),
            "request_to_collect_s_p50": pct(collect_latency, 0.5),
            "request_to_collect_s_p95": pct(collect_latency, 0.95),
        },
        "peer_unparsed_samples": unparsed_samples,
    }


def print_report(summary: Dict[str, Any]) -> None:
    t = summary["totals"]
    print(f"games: {summary['game_count']}   wins: {summary['wins']}   mean score: {summary['mean_score']}")
    print(f"assigned collection: {t.get('assigned_collected', 0)}/{t.get('assigned_total', 0)} "
          f"({summary['assigned_collection_rate']})   extra collected: {t.get('extra_collected', 0)}")
    print(f"provided: {t.get('provided', 0)}   declined: {t.get('declined', 0)}   "
          f"PENALTIES: {t.get('penalties', 0)}   rejected submissions: {t.get('rejected', 0)}")
    print(f"fuzzy resolved/unresolved: {t.get('fuzzy_resolved', 0)}/{t.get('fuzzy_unresolved', 0)} "
          f"methods={summary['fuzzy_methods']}   llm calls: {t.get('llm_calls', 0)}")
    print(f"reminders: {t.get('reminders', 0)}   action failures: {t.get('action_failures', 0)}   "
          f"unparsed peer mails: {t.get('peer_unparsed', 0)}")
    lat = summary["latency"]
    print(f"latency: action p50/p95 = {lat['action_ms_p50']}/{lat['action_ms_p95']} ms   "
          f"llm p50/p95 = {lat['llm_ms_p50']}/{lat['llm_ms_p95']} ms")
    print(f"         first assigned request p50/p95 = {lat['first_assigned_request_s_p50']}/"
          f"{lat['first_assigned_request_s_p95']} s after round start   "
          f"request->collect p50/p95 = {lat['request_to_collect_s_p50']}/{lat['request_to_collect_s_p95']} s")
    if summary["persuasion_variants"]:
        print(f"persuasion variants (sent/collected): {summary['persuasion_variants']}")
    if summary["peer_unparsed_samples"]:
        print("unparsed peer mail samples (candidate parser additions):")
        for sample in summary["peer_unparsed_samples"]:
            print(f"  - {sample}")
    print()
    print(f"{'game':>5} {'score':>5} {'rank':>4} {'rounds':>6} {'asg':>7} {'extra':>5} {'prov':>4} "
          f"{'pen':>3} {'fuzzy':>7} {'llm':>3} {'rem':>3}")
    for g in summary["games"]:
        print(f"{g['game']!s:>5} {g['score']!s:>5} {g['rank']!s:>4} {g['rounds']:>6} "
              f"{g['assigned_collected']}/{g['assigned_total']:<4} {g['extra_collected']:>5} {g['provided']:>4} "
              f"{g['penalties']:>3} {g['fuzzy_resolved']}/{g['fuzzy_unresolved']:<4} {g['llm_calls']:>3} {g['reminders']:>3}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="events files (default: runs/**/events-*.jsonl)")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    args = parser.parse_args()
    paths = [Path(p) for p in args.paths] or sorted((PROJECT_ROOT / "runs").glob("**/events-*.jsonl"))
    if not paths:
        print("no events files found (the agent writes runs/<agent>/events-<date>.jsonl while playing)")
        return 1
    events = load_events(paths)
    summary = summarize(events)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"{len(events)} events from {len(paths)} file(s)")
        print_report(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
