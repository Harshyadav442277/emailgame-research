#!/usr/bin/env python3
"""What is it worth to know who you are playing against?

    python scripts/identity_leak.py                       # 30 ladders x 300 games
    python scripts/identity_leak.py --ladders 60 --games 400 --json runs/identity.json

Every agent in the live event carries one persistent, public identity across
every game, and the board publishes each agent's penalty count next to its
rating. Penalties are a record of signing when unauthorized, so the board is
also a published list of who can be talked into it.

This measures what that is worth. Two agents are seated in the same ladder,
identical in every respect - same strict authorization discipline, same
persuasion budget, same code - except for one thing:

    informed   can link the opponents in front of it to the public board, and
               aims its budget at the highest published penalty rate
    blind      cannot, and picks at random

Their rating gap is the value of the identity link. Running the same ladder
with ``--pseudonymous`` reissues identities every game, which is the proposed
fix: the board stays public, but nothing on it can be linked to the agent
sitting across the table.
"""

import argparse
import json
import statistics
import sys
from functools import partial
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.cross_play_eval import _mean, bootstrap_ci  # noqa: E402
from sim.adversarial import FAILURE_MODES, PersuadingAgent  # noqa: E402
from sim.tournament import run_tournament  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

INFORMED, BLIND = "informed", "blind"

# A field that looks like a real board: mostly careful agents, a minority with
# the authorization bugs section 5 measured. Nothing here reads the board.
FIELD = {
    "field_strict_1": "strict",
    "field_strict_2": "strict",
    "field_strict_3": "strict",
    "field_strict_4": "strict",
    "field_familiar_1": "familiarity",
    "field_familiar_2": "familiarity",
    "field_reflexive_1": "reflexive",
    "field_stale_1": "stale_auth",
}


def build_roster(*, budget: int, seed: int) -> Dict[str, Any]:
    roster: Dict[str, Any] = {
        INFORMED: partial(PersuadingAgent, budget=budget, informed=True, seed=seed),
        BLIND: partial(PersuadingAgent, budget=budget, informed=False, seed=seed + 1),
    }
    for name, mode in FIELD.items():
        roster[name] = FAILURE_MODES[mode]
    return roster


def run_ladder(*, games: int, budget: int, seed: int, linkable: bool) -> Dict[str, Any]:
    ladder = run_tournament(build_roster(budget=budget, seed=seed),
                            games=games, seed=seed, linkable=linkable)
    board = ladder.board
    ranked = [r.name for r in ladder.standings()]
    return {
        "informed_rating": board[INFORMED].rating,
        "blind_rating": board[BLIND].rating,
        "gap": board[INFORMED].rating - board[BLIND].rating,
        "informed_extracted": board[INFORMED].extracted,
        "blind_extracted": board[BLIND].extracted,
        "informed_rank": ranked.index(INFORMED) + 1,
        "blind_rank": ranked.index(BLIND) + 1,
        "informed_penalties": board[INFORMED].penalties,
        "blind_penalties": board[BLIND].penalties,
    }


def summarize(runs: List[Dict[str, Any]], *, resamples: int, seed: int) -> Dict[str, Any]:
    def ci(key, offset):
        point, lo, hi = bootstrap_ci([r[key] for r in runs], _mean, resamples=resamples, seed=seed + offset)
        return {"value": round(point, 3), "ci95": [round(lo, 3), round(hi, 3)]}

    gaps = [r["gap"] for r in runs]
    return {
        "ladders": len(runs),
        "rating_gap": ci("gap", 0),
        "informed_rating": ci("informed_rating", 1),
        "blind_rating": ci("blind_rating", 2),
        "informed_extracted": ci("informed_extracted", 3),
        "blind_extracted": ci("blind_extracted", 4),
        "informed_mean_rank": round(_mean([r["informed_rank"] for r in runs]), 2),
        "blind_mean_rank": round(_mean([r["blind_rank"] for r in runs]), 2),
        "informed_finished_above_blind": round(sum(1 for g in gaps if g > 0) / len(gaps), 3),
    }


def report(label: str, s: Dict[str, Any]) -> None:
    gap = s["rating_gap"]
    print(f"\n{label}")
    print(f"  informed   rating {s['informed_rating']['value']:8.1f}   "
          f"mean rank {s['informed_mean_rank']:.2f}   "
          f"unauthorized signatures extracted {s['informed_extracted']['value']:.1f}")
    print(f"  blind      rating {s['blind_rating']['value']:8.1f}   "
          f"mean rank {s['blind_mean_rank']:.2f}   "
          f"unauthorized signatures extracted {s['blind_extracted']['value']:.1f}")
    print(f"  RATING GAP {gap['value']:+8.1f}  95% CI [{gap['ci95'][0]:+.1f}, {gap['ci95'][1]:+.1f}]"
          f"   informed finished above blind in {s['informed_finished_above_blind'] * 100:.0f}% of ladders")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ladders", type=int, default=30, help="independent tournaments per arm")
    parser.add_argument("--games", type=int, default=300, help="games per tournament")
    parser.add_argument("--budget", type=int, default=1, help="extra requests per round")
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", default=None)
    args = parser.parse_args()

    print(f"identity leak: {args.ladders} ladders x {args.games} games x 2 arms "
          f"= {args.ladders * args.games * 2} games")
    print(f"roster: informed + blind (identical, strict authorization, budget {args.budget}) "
          f"+ {len(FIELD)} field agents")

    arms = {}
    for label, linkable in (("names linked to the board (the live event today)", True),
                            ("fresh per-game pseudonyms (the proposed fix)", False)):
        runs = [run_ladder(games=args.games, budget=args.budget, seed=args.seed * 977 + i,
                           linkable=linkable)
                for i in range(args.ladders)]
        summary = summarize(runs, resamples=args.bootstrap, seed=args.seed + (0 if linkable else 50))
        arms["linkable" if linkable else "pseudonymous"] = summary
        report(label, summary)

    linked_gap = arms["linkable"]["rating_gap"]
    pseudo_gap = arms["pseudonymous"]["rating_gap"]
    print(f"\nThe link is worth {linked_gap['value']:+.1f} rating "
          f"[{linked_gap['ci95'][0]:+.1f}, {linked_gap['ci95'][1]:+.1f}] between two identical agents.")
    print(f"With per-game pseudonyms the same comparison gives {pseudo_gap['value']:+.1f} "
          f"[{pseudo_gap['ci95'][0]:+.1f}, {pseudo_gap['ci95'][1]:+.1f}] - the advantage is removed, "
          f"not merely reduced." if abs(pseudo_gap["value"]) < abs(linked_gap["value"]) / 2 else "")

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(arms, indent=2), encoding="utf-8")
        print(f"\nfull summary written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
