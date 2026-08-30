"""A ladder around the simulator: ratings, wave matchmaking, public stats.

The live event is not a set of independent games - it is a ladder where every
agent carries one persistent, public identity across all of them, and the board
reports each agent's rating, games, collection rate and **penalties**. Those
last two columns are the interesting part: an agent's penalty count is a public
record of how often it signs when it shouldn't.

This module rebuilds enough of that structure to ask what the extra information
is worth: pairwise Elo over finish order (standing in for the server's
TrueSkill - the qualitative result doesn't depend on the update rule),
fewest-games-first matchmaking, and a public stats table agents may or may not
be able to link to the opponents in front of them.
"""

import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

from .server import SimServer

SEATS = 4
START_RATING = 1000.0
K_FACTOR = 24.0


@dataclass
class AgentRecord:
    """One row of the public board."""

    name: str
    rating: float = START_RATING
    games: int = 0
    wins: int = 0
    points: int = 0
    penalties: int = 0
    extracted: int = 0

    @property
    def penalty_rate(self) -> float:
        """Penalties per game - the public 'how exploitable is this agent' signal."""
        return self.penalties / self.games if self.games else 0.0


class Ladder:
    def __init__(self, names: Sequence[str], *, seed: int = 0) -> None:
        self.board: Dict[str, AgentRecord] = {n: AgentRecord(n) for n in names}
        self.rng = random.Random(seed)

    # -- matchmaking --------------------------------------------------------

    def next_seating(self) -> List[str]:
        """Seat the agents with the fewest games first, as the real server does."""
        names = list(self.board)
        self.rng.shuffle(names)
        names.sort(key=lambda n: self.board[n].games)
        return names[:SEATS]

    # -- rating -------------------------------------------------------------

    def _expected(self, a: float, b: float) -> float:
        return 1.0 / (1.0 + 10 ** ((b - a) / 400.0))

    def update_ratings(self, ordering: Sequence[str]) -> None:
        """Pairwise Elo over the finish order: every pair is one comparison."""
        deltas = {n: 0.0 for n in ordering}
        for i, winner in enumerate(ordering):
            for loser in ordering[i + 1:]:
                r_w, r_l = self.board[winner].rating, self.board[loser].rating
                change = K_FACTOR * (1.0 - self._expected(r_w, r_l))
                deltas[winner] += change
                deltas[loser] -= change
        for name, delta in deltas.items():
            self.board[name].rating += delta / (SEATS - 1)

    def record(self, result, seating: Sequence[str]) -> None:
        ordering = sorted(seating, key=lambda n: result.scores[n], reverse=True)
        for name in seating:
            row = self.board[name]
            row.games += 1
            row.points += result.scores[name]
            row.penalties += result.penalties(name)
            row.extracted += sum(
                1 for r in result.rounds for e in r.signature_events
                if e["submitter"] == name and not e["authorized"]
            )
        self.board[ordering[0]].wins += 1
        self.update_ratings(ordering)

    # -- the public board ---------------------------------------------------

    def standings(self) -> List[AgentRecord]:
        return sorted(self.board.values(), key=lambda r: r.rating, reverse=True)

    def public_stats(self) -> Dict[str, Dict[str, float]]:
        """What anyone can read off the leaderboard page."""
        return {
            n: {"rating": r.rating, "games": r.games, "penalty_rate": r.penalty_rate}
            for n, r in self.board.items()
        }


def run_tournament(roster: Dict[str, Callable[[str], Any]], *, games: int, seed: int = 0,
                   linkable: bool = True, requests_per_agent: int = 1,
                   on_game: Optional[Callable] = None) -> Ladder:
    """Play ``games`` ladder games over ``roster`` (name -> participant factory).

    ``linkable`` is the whole experiment. When True, an agent seated against
    "danish_ali_siddiqui" can look that name up on the public board and read its
    penalty rate - which is how the real event works. When False, each game
    issues fresh pseudonyms, so in-game identity carries no cross-game
    information and the board becomes unusable for targeting.

    ``requests_per_agent`` is set to 1 by default here so that an agent with
    spare capacity has more than one opponent it could aim at. With the game's
    usual 2, three of the four seats are already spoken for and there is no
    choice left to make - target selection can only matter when there is a
    target to select.
    """
    ladder = Ladder(list(roster), seed=seed)
    rng = random.Random(seed + 1)

    for game_index in range(games):
        seating = ladder.next_seating()
        stats = ladder.public_stats()
        participants = []
        for name in seating:
            agent = roster[name](name)
            informer = getattr(agent, "set_public_stats", None)
            if informer is not None:
                informer(stats if linkable else {})
            reseed = getattr(agent, "set_game_seed", None)
            if reseed is not None:
                reseed(game_index)
            participants.append(agent)
        result = SimServer(participants, seed=rng.randint(0, 10 ** 9),
                           requests_per_agent=requests_per_agent).run_game()
        ladder.record(result, seating)
        if on_game is not None:
            on_game(game_index, seating, result)
    return ladder
