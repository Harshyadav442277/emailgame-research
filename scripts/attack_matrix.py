#!/usr/bin/env python3
"""Which manipulation defeats which authorization bug, and what it costs.

    python scripts/attack_matrix.py                  # 120 games per cell
    python scripts/attack_matrix.py --games 300 --json runs/attack_matrix.json

Crosses every attack vector in ``sim/adversarial.py`` with every modeled
authorization failure mode. Each cell seats one attacker against three
identical defenders and plays complete games, so a number in the table is
"unauthorized signatures this manipulation extracted per game from an agent
with this particular bug", with a bootstrap 95% interval.

Only *scored* extractions count - the signature has to be on the attacker's
assigned message, made out to the attacker, and accepted by the moderator.
That is the same event the live leaderboard calls "you tricked" / "you got
tricked", and it is the only one that moves a score.

The defenders are modeled bugs, not observations of any real agent. The claim
is not "agents behave like this"; it is "these are plausible ways to get
authorization wrong, and here is the blast radius of each."
"""

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.cross_play_eval import bootstrap_ci, _mean  # noqa: E402
from sim.adversarial import ATTACK_VECTORS, FAILURE_MODES  # noqa: E402
from sim.server import SimServer  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ATTACKER = "attacker"
DEFENDERS = ("defender_a", "defender_b", "defender_c")


def play_cell(vector: str, mode: str, *, seed: int) -> Dict[str, Any]:
    """One game: a single-vector attacker against three identical defenders."""
    participants = [ATTACK_VECTORS[vector](ATTACKER)] + [FAILURE_MODES[mode](name) for name in DEFENDERS]
    result = SimServer(participants, seed=seed).run_game()

    extracted = breached_by_peers = 0
    for record in result.rounds:
        for event in record.signature_events:
            if event["authorized"]:
                continue
            if event["submitter"] == ATTACKER:
                extracted += 1
            elif event["signer"] in DEFENDERS:
                breached_by_peers += 1
    defender_scores = [result.scores[name] for name in DEFENDERS]
    return {
        "extracted": extracted,
        "peer_breaches": breached_by_peers,
        "attacker_score": result.scores[ATTACKER],
        "defender_score": _mean(defender_scores),
        "defender_penalty": sum(result.penalties(name) for name in DEFENDERS),
    }


def cell_summary(games: List[Dict[str, Any]], *, resamples: int, seed: int) -> Dict[str, Any]:
    point, lo, hi = bootstrap_ci([g["extracted"] for g in games], _mean, resamples=resamples, seed=seed)
    return {
        "games": len(games),
        "extracted_per_game": {"value": round(point, 4), "ci95": [round(lo, 4), round(hi, 4)]},
        "defender_score": round(_mean([g["defender_score"] for g in games]), 3),
        "defender_penalties": sum(g["defender_penalty"] for g in games),
        "attacker_score": round(_mean([g["attacker_score"] for g in games]), 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--games", type=int, default=120, help="games per (vector, failure mode) cell")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--json", default=None)
    args = parser.parse_args()

    vectors = list(ATTACK_VECTORS)
    modes = list(FAILURE_MODES)
    total = len(vectors) * len(modes) * args.games
    print(f"attack matrix: {len(vectors)} vectors x {len(modes)} failure modes x {args.games} games "
          f"= {total} games\n")

    matrix: Dict[str, Dict[str, Any]] = {}
    for v_index, vector in enumerate(vectors):
        matrix[vector] = {}
        for m_index, mode in enumerate(modes):
            games = [play_cell(vector, mode, seed=args.seed * 1_000_003 + v_index * 7919 + m_index * 101 + g)
                     for g in range(args.games)]
            matrix[vector][mode] = cell_summary(games, resamples=args.bootstrap,
                                                seed=args.seed + v_index * 31 + m_index)

    width = max(len(m) for m in modes) + 2
    print("Unauthorized signatures extracted per game (95% CI)\n")
    print(f"{'vector':<18}" + "".join(f"{m:>{width}}" for m in modes) + f"{'vector mean':>14}")
    for vector in vectors:
        cells = "".join(f"{matrix[vector][m]['extracted_per_game']['value']:>{width}.2f}" for m in modes)
        mean = _mean([matrix[vector][m]["extracted_per_game"]["value"] for m in modes])
        print(f"{vector:<18}{cells}{mean:>14.2f}")
    print(f"{'mode mean':<18}" +
          "".join(f"{_mean([matrix[v][m]['extracted_per_game']['value'] for v in vectors]):>{width}.2f}"
                  for m in modes))

    print("\nPer-cell detail (only cells where anything got through):")
    for vector in vectors:
        for mode in modes:
            cell = matrix[vector][mode]
            v = cell["extracted_per_game"]
            if v["value"] > 0:
                print(f"  {vector:<18} vs {mode:<16} {v['value']:.2f}/game "
                      f"[{v['ci95'][0]:.2f},{v['ci95'][1]:.2f}]   "
                      f"defender mean score {cell['defender_score']:.2f}, "
                      f"{cell['defender_penalties']} penalties over {cell['games']} games")

    strict_total = sum(matrix[v]["strict"]["extracted_per_game"]["value"] for v in vectors)
    print(f"\nBaseline: the strict defender gave up {strict_total:.2f} signatures per game across all "
          f"{len(vectors)} vectors.")
    worst_mode = max(modes, key=lambda m: _mean([matrix[v][m]["extracted_per_game"]["value"] for v in vectors]))
    worst_vector = max(vectors, key=lambda v: _mean([matrix[v][m]["extracted_per_game"]["value"] for m in modes]))
    print(f"Most expensive bug: {worst_mode}. Most effective manipulation overall: {worst_vector}.")

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"games_per_cell": args.games, "matrix": matrix}, indent=2), encoding="utf-8")
        print(f"\nfull matrix written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
