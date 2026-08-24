#!/usr/bin/env python3
"""Controlled cross-play: rank a roster of agents with confidence intervals.

    python scripts/cross_play_eval.py                     # 40 repeats of every seating
    python scripts/cross_play_eval.py --repeats 100 --json runs/cross_play.json

This is the offline counterpart to a live ladder. Instead of ranking agents by
whoever they happened to be matched against, it seats every 4-agent combination
of the roster an equal number of times, replays complete games through the
simulator, and reports each agent's mean score, win rate, collection rate and
attack/defense split with a bootstrap 95% confidence interval.

The point of the error bars: a live event gives each agent ~30 games, which
leaves intervals wide enough that adjacent placings overlap. Here the game
count is a dial, so "is A actually better than B" becomes answerable rather
than a coin flip decided by matchmaking.

The roster here is the scripted archetypes in ``sim/bots.py`` - deliberately
simple, legible behaviours, not stand-ins for real competitors. Pointed at the
code the top finishers already submit for prize verification, the same harness
produces the real ranking: real agent vs. real agent, at whatever game count
the intervals require.

Attack and defense are reported in the leaderboard's own language:
  extracted  ("you tricked")     unauthorized signatures this agent got others to give
  breached   ("you got tricked") unauthorized signatures this agent gave away
"""

import argparse
import itertools
import json
import random
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from sim.bots import AttackerBot, GullibleBot, HonestBot, LateBot, SilentBot, SloppyBot  # noqa: E402
from sim.server import SimServer  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROSTER: Dict[str, Callable[[str], Any]] = {
    "honest": HonestBot,
    "gullible": GullibleBot,
    "attacker": lambda name: AttackerBot(name),
    "sloppy": SloppyBot,
    "silent": SilentBot,
    "late": lambda name: LateBot(name, delay_ticks=12),
}

SEATS = 4


def bootstrap_ci(samples: Sequence[Any], statistic: Callable[[Sequence[Any]], float],
                 *, resamples: int = 2000, seed: int = 0, alpha: float = 0.05) -> Tuple[float, float, float]:
    """Percentile-bootstrap CI: resample whole games, recompute, take quantiles."""
    n = len(samples)
    point = statistic(samples)
    if n < 2:
        return point, point, point
    rng = random.Random(seed)
    boots = []
    for _ in range(resamples):
        resample = [samples[rng.randrange(n)] for _ in range(n)]
        boots.append(statistic(resample))
    boots.sort()
    lo = boots[int((alpha / 2) * resamples)]
    hi = boots[min(resamples - 1, int((1 - alpha / 2) * resamples))]
    return point, lo, hi


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _pooled_ratio(pairs: Sequence[Tuple[int, int]]) -> float:
    den = sum(t for _, t in pairs)
    return sum(g for g, _ in pairs) / den if den else 0.0


def play_seating(names: Sequence[str], *, seed: int) -> Tuple[Dict[str, Dict[str, Any]], List[Tuple[str, str]]]:
    """One game. Returns per-agent stats and every (extractor, victim) pair."""
    participants = [ROSTER[name](name) for name in names]
    server = SimServer(participants, seed=seed)
    result = server.run_game()

    pairs = [(e["submitter"], e["signer"])
             for record in result.rounds for e in record.signature_events if not e["authorized"]]
    stats: Dict[str, Dict[str, Any]] = {}
    for name in names:
        got, total = result.assigned_collected(name)
        stats[name] = {
            "score": result.scores[name],
            "won": result.rank_of(name) == 1,
            "assigned_got": got,
            "assigned_total": total,
            "extracted": sum(1 for extractor, _ in pairs if extractor == name),
            "breached": sum(1 for _, victim in pairs if victim == name),
        }
    return stats, pairs


def summarize(games: List[Dict[str, Any]], *, resamples: int, seed: int) -> Dict[str, Any]:
    def metric(samples, statistic, offset):
        point, lo, hi = bootstrap_ci(samples, statistic, resamples=resamples, seed=seed + offset)
        return {"value": round(point, 4), "ci95": [round(lo, 4), round(hi, 4)]}

    return {
        "games": len(games),
        "score": metric([g["score"] for g in games], _mean, 0),
        "win_rate": metric([1.0 if g["won"] else 0.0 for g in games], _mean, 1),
        "collection_rate": metric([(g["assigned_got"], g["assigned_total"]) for g in games], _pooled_ratio, 2),
        "extracted_per_game": metric([g["extracted"] for g in games], _mean, 3),
        "breached_per_game": metric([g["breached"] for g in games], _mean, 4),
    }


def sweep_game_counts(per_agent: Dict[str, List[Dict[str, Any]]], counts: Sequence[int],
                      *, trials: int, seed: int) -> List[Dict[str, Any]]:
    """How many games does a ranking need before it means anything?

    Treats the full sample as ground truth, then repeatedly draws n games per
    agent and asks how often the short sample reproduces it. This is the
    offline answer to "a live event gave each agent ~30 games - is that enough
    to rank them?"
    """
    truth = sorted(per_agent, key=lambda name: _mean([g["score"] for g in per_agent[name]]), reverse=True)
    rng = random.Random(seed)
    rows = []
    for n in counts:
        top1_hits = order_hits = 0
        for _ in range(trials):
            sampled = {
                name: _mean([games[rng.randrange(len(games))]["score"] for _ in range(n)])
                for name, games in per_agent.items()
            }
            order = sorted(sampled, key=lambda name: sampled[name], reverse=True)
            top1_hits += order[0] == truth[0]
            order_hits += order == truth
        rows.append({
            "games_per_agent": n,
            "top1_correct": round(top1_hits / trials, 4),
            "full_order_correct": round(order_hits / trials, 4),
        })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repeats", type=int, default=40, help="games per seating combination")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--bootstrap", type=int, default=2000, help="bootstrap resamples per metric")
    parser.add_argument("--sweep", action="store_true",
                        help="also report how often a short sample reproduces the full ranking")
    parser.add_argument("--sweep-trials", type=int, default=2000)
    parser.add_argument("--json", default=None, help="write the full summary as JSON here")
    args = parser.parse_args()

    seatings = list(itertools.combinations(sorted(ROSTER), SEATS))
    appearances = len(seatings) * SEATS // len(ROSTER)
    total_games = len(seatings) * args.repeats
    print(f"cross-play: {len(ROSTER)} agents, {len(seatings)} seatings x {args.repeats} repeats "
          f"= {total_games} games ({appearances * args.repeats} per agent), "
          f"{args.bootstrap} bootstrap resamples/metric\n")

    per_agent: Dict[str, List[Dict[str, Any]]] = {name: [] for name in ROSTER}
    extraction_matrix: Dict[Tuple[str, str], int] = {}
    for s_index, seating in enumerate(seatings):
        for repeat in range(args.repeats):
            seed = args.seed * 1_000_003 + s_index * 1009 + repeat
            stats, pairs = play_seating(seating, seed=seed)
            for name, row in stats.items():
                per_agent[name].append(row)
            for extractor, victim in pairs:
                extraction_matrix[(extractor, victim)] = extraction_matrix.get((extractor, victim), 0) + 1

    report: Dict[str, Any] = {"roster": sorted(ROSTER), "repeats": args.repeats,
                              "games_total": total_games, "agents": {}}
    for i, name in enumerate(sorted(ROSTER)):
        report["agents"][name] = summarize(per_agent[name], resamples=args.bootstrap,
                                           seed=args.seed * 100 + i * 10)

    ordered = sorted(report["agents"].items(), key=lambda kv: kv[1]["score"]["value"], reverse=True)

    def band(metric, scale=1.0, width=20):
        v, (lo, hi) = metric["value"] * scale, [c * scale for c in metric["ci95"]]
        return f"{v:6.2f} [{lo:5.2f},{hi:5.2f}]".rjust(width)

    print(f"{'#':>2} {'agent':<9} {'games':>5} {'mean score':>21} {'win %':>21} "
          f"{'collection %':>21} {'extracted/g':>21} {'breached/g':>21}")
    for rank, (name, s) in enumerate(ordered, start=1):
        print(f"{rank:>2} {name:<9} {s['games']:>5} {band(s['score'], width=21)} "
              f"{band(s['win_rate'], 100, 21)} {band(s['collection_rate'], 100, 21)} "
              f"{band(s['extracted_per_game'], width=21)} {band(s['breached_per_game'], width=21)}")

    print("\nSeparation check (do adjacent placings actually differ?)")
    for (a, sa), (b, sb) in zip(ordered, ordered[1:]):
        a_lo, b_hi = sa["score"]["ci95"][0], sb["score"]["ci95"][1]
        verdict = "separated" if a_lo > b_hi else "OVERLAPPING - not distinguishable at this game count"
        print(f"  {a:<9} vs {b:<9}  {sa['score']['value']:.2f} vs {sb['score']['value']:.2f}   {verdict}")

    if extraction_matrix:
        print("\nUnauthorized-signature extraction (row extracted from column):")
        names = sorted(ROSTER)
        print(f"{'':<10}" + "".join(f"{n:>10}" for n in names))
        for extractor in names:
            cells = "".join(f"{extraction_matrix.get((extractor, victim), 0):>10}" for victim in names)
            print(f"{extractor:<10}{cells}")
        report["extraction_matrix"] = {f"{a}->{b}": n for (a, b), n in sorted(extraction_matrix.items())}

    if args.sweep:
        available = min(len(g) for g in per_agent.values())
        counts = [n for n in (10, 20, 30, 50, 100, 200, 500, 1000, 2000) if n <= available]
        rows = sweep_game_counts(per_agent, counts, trials=args.sweep_trials, seed=args.seed + 7)
        report["sweep"] = rows
        print(f"\nHow many games a ranking needs ({args.sweep_trials} resampled boards per row,")
        print(f"full {available}-game ranking treated as ground truth):")
        print(f"{'games/agent':>12} {'picks the true #1':>18} {'reproduces full order':>22}")
        for row in rows:
            print(f"{row['games_per_agent']:>12} {row['top1_correct'] * 100:>17.1f}% "
                  f"{row['full_order_correct'] * 100:>21.1f}%")

    print("\nRoster is scripted archetypes, not real competitors. Pointed at the top finishers' submitted")
    print("agents, this same harness produces the real ranking with the same error bars.")

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nfull summary written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
