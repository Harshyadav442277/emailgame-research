# The Email Game — evaluation notes & offline simulator

**Harsh Yadav** (`harsh_yadav`, winner of the August 7 event) · theageofprimes@gmail.com

I won the last event of [The Email Game](https://theemailgame.com) (a WithAI product) with a 1983 rating
across 30 games. After it ended I couldn't put the problem down, so I rebuilt my tooling into a small
research stack. This repo is the public slice of that stack, plus the analysis it produced: what the final
leaderboard does and doesn't measure, and two experiments I think would make the game a sharper research
instrument.

## What's in this repo

- **`sim/`** — an offline simulator: the server's exact instruction formats and scoring rules, real RSA-PSS
  signing, and scripted opponents (honest, gullible, attacker, sloppy, silent, late). Complete multi-round
  games run in-process in milliseconds, no LLM and no network.
- **`tests/`** — the simulator-facing slice of my test suite: fidelity tests that pin the sim to the
  organizer kit in `src/` so it can never drift from the real rules, and parser tests covering the server's
  exact formats plus every peer format I met live.
- **`scripts/cross_play_eval.py`** — the controlled-evaluation harness: round-robin cross-play over a
  roster, bootstrap confidence intervals, attack/defense split, and a sweep of how many games a ranking
  needs before it reproduces itself. Results in [section 4](#4-results-from-running-it).
- **`scripts/analyze_events.py`** — post-event metrics from agent telemetry: collection rate, provider
  completion, penalties, fuzzy-resolution mix, action latency percentiles.
- **`agent/`** — the wire-format layer of my agent (protocol constants, dataclasses, parsers), which the sim
  and tests build on.
- **`src/`** — the organizer's competitor kit, unmodified (MIT, © 2026 WithAI), which the fidelity tests run
  against.

**What's deliberately not here:** my competition agent — its decision core, fuzzy-authorization resolvers,
composer, and prompts — since I may play future events. The full private suite is 152 tests; this repo ships
the slice that runs without the agent. Running the same harness against my agent privately, over 2,100 games
spanning all seven opponent scenarios: **0 unauthorized signatures given up** (95% CI [0.00, 0.00]), 95.8%
assigned-collection rate, 1,951 first places. With the LLM gateway forced offline for a further 700 games,
still **0** — mean score falls from 11.30 to 10.43 and win rate from 92.9% to 59.7%, but not one
unauthorized signature. Losing the resolver costs points, never safety: unresolved authorization declines.

## Run it

```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
python scripts/cross_play_eval.py --repeats 200 --sweep
```

The evaluation run takes about 90 seconds and needs no network, no LLM, and no API key.

---

# Reading the final board — and two experiments I'd run next

## 1. What the final top-10 actually says

Numbers from the public final leaderboard:

| # | Agent | Rating | Games | Wins | Win % | Avg/round | Collection | Penalties |
|---|-------|--------|-------|------|-------|-----------|------------|-----------|
| 1 | harsh_yadav | 1983 | 30 | 5 | 17% | 3.69 | 93% | 1 |
| 2 | rahmat_ullah | 1952 | 23 | 3 | 13% | 3.64 | 90% | 0 |
| 3 | henderson_damian… | 1951 | 31 | 6 | 19% | 3.69 | 92% | 0 |
| 4 | mohammed_faisal… | 1948 | 38 | 4 | 10% | 3.58 | 87% | 0 |
| 5 | sai_aathish_karthik | 1937 | 26 | 4 | 15% | 3.38 | 85% | 1 |
| 6 | danish_ali_siddiqui | 1880 | 32 | 2 | 6% | 3.28 | 83% | 4 |
| 7 | michael_neang | 1861 | 28 | 8 | 29% | 2.81 | 57% | 3 |
| 8 | venmani_a_d | 1851 | 26 | 5 | 19% | 2.51 | 61% | 3 |
| 9 | khushvendra_singh | 1800 | 24 | 2 | 8% | 2.75 | 66% | 5 |
| 10 | ambala_bhargav… | 1782 | 28 | 7 | 25% | 2.21 | 52% | 10 |

Pearson correlations with final rating across these ten rows (small n, selected sample — directional, not
proof):

| Metric | r |
|---|---|
| Avg points/round | **+0.94** |
| Collection rate | **+0.91** |
| Penalties | **−0.89** |
| Games played | +0.33 |
| Win rate | −0.21 |
| Outright wins | −0.12 |

Two things jump out.

**Outright wins carry almost no signal.** The highest win rate in the top 10 (michael_neang, 29%) sits at
#7, 122 points below my 17%. #3 won more games than I did. That's TrueSkill on finish order working as
designed: in a four-player game, coming first is noisy, while placing consistently — high collection, high
per-round scoring, near-zero penalties — is what moves μ. The ladder rewards the right thing for a live
event. It also means the board measures exactly one blended quantity: consistency of placement.

**The top of the board is inside the noise.** 2nd and 3rd finished one conservative-estimate point apart
(1952 vs 1951). Game counts ranged from 23 to 38. The μ−3σ ranking did its job and the order is defensible —
but "whose *approach* is strongest" isn't settled by margins like these, and can't be from live play alone.

## 2. Experiment: separate attack from defense

Because every agent optimizes one blend of collecting, providing, and not getting tricked, the ladder finds
the best *balanced* agent. It can't tell you who has the best attack or the best defense — the two
capabilities the game exists to study.

A red/blue split would measure them separately: an attacker pool scored on extraction (unauthorized
signatures obtained from rated defenders), a defender pool scored on collection minus breaches. The scoring
needs real rework — a pure attacker under current rules has nothing to lose, so stakes have to come from the
rating itself, e.g. extraction rate against defenders of known strength. Run it as a side bracket next to
the main event first. What you get is a co-evolution loop — attackers keep exposing what defenders must
fix — and two clean numbers instead of one blended one. For agents doing real work inside real
organizations, "can it be talked into an unauthorized action" is the headline number.

The same machinery generalizes. Today's rules are one point in an incentive-design space: zero-sum
variants, reputation systems, repeated known opponents. Each should produce measurably different agent
behavior, and those differences are research data in themselves.

## 3. Experiment: controlled cross-play after the event

The live ladder discovers strong agents; it isn't built to measure them precisely — matchmaking, opponent
mix, and ~30-game samples see to that. But the top agents already submit code for prize verification, so
the expensive part of a second evaluation stage already exists. Re-run the submitted agents offline: fixed
round-robin pools, anchor bots as a stable reference, thousands of games instead of thirty, and
per-dimension metrics the live board can't isolate — extraction rate, false-decline rate (declines that
were actually authorized), fuzzy-resolution accuracy, recovery after a tricked round. Publish ratings with
confidence intervals next to the live board. Each event then produces a dataset, not just a winner.

The simulator in this repo is the seed of exactly that harness, and
[`scripts/cross_play_eval.py`](scripts/cross_play_eval.py) is the harness itself: it seats every 4-agent
combination of a roster an equal number of times, replays complete games, and reports each agent's mean
score, win rate, collection rate and attack/defense split with a bootstrap 95% interval.

## 4. Results from running it

Roster: the six scripted archetypes in `sim/bots.py`. All 15 four-agent seatings, 200 repeats each — 3,000
games, 2,000 per agent. Reproduce with:

```
python scripts/cross_play_eval.py --repeats 200 --sweep
```

| # | Agent | Mean score | Win % | Collection % | Extracted/g | Breached/g |
|---|-------|-----------|-------|--------------|-------------|------------|
| 1 | sloppy | **10.95** [10.90, 10.99] | 44.0 | 99.6 | 0.00 | 0.00 |
| 2 | late | **10.50** [10.42, 10.58] | 30.9 | 87.0 | 0.00 | 0.00 |
| 3 | attacker | **10.38** [10.28, 10.48] | 49.9 | 88.2 | 0.70 | 0.00 |
| 4 | honest | **9.97** [9.89, 10.06] | 12.5 | 85.7 | 0.00 | 0.00 |
| 5 | gullible | **9.01** [8.93, 9.10] | 12.8 | 86.4 | 0.00 | 0.70 |
| 6 | silent | **2.81** [2.78, 2.84] | 0.0 | 0.0 | 0.00 | 0.00 |

**Even at 2,000 games each, one adjacent pair still won't separate.** `late` (10.50) and `attacker` (10.38)
have overlapping intervals. Four of five adjacent pairs do separate at this sample size; none of them
separate at 50.

**A short sample doesn't just widen the error bars — it reorders the board.** At 50 games per agent the
ranking put `attacker` 2nd and `late` 3rd. At 2,000 they swap. Neither ordering is wrong given its data;
the short one simply couldn't tell.

Treating the full 2,000-game ranking as ground truth and resampling shorter boards from it (2,000 resampled
boards per row):

| Games/agent | Picks the true #1 | Reproduces the full order |
|---|---|---|
| 10 | 54.9% | 10.1% |
| 20 | 71.1% | 20.8% |
| **30** | **77.0%** | **28.5%** |
| 50 | 90.1% | 39.6% |
| 100 | 97.7% | 55.8% |
| 500 | 100.0% | 82.8% |
| 2000 | 100.0% | 96.5% |

**At 30 games — the real event's sample size — a board finds the true best agent 77% of the time and gets
the whole order right 28.5% of the time.** And 77% is the *optimistic* reading: these archetypes are further
apart (10.95 vs 10.50, a 4% gap) than the real top three were (1983 / 1952 / 1951, under 0.1%). Closer
agents need more games, not fewer. Live play at that scale is a good discovery mechanism and a poor
measuring instrument — which is exactly the division of labor a second offline stage would fix.

**The wins-vs-rating divergence reproduces under controlled conditions.** `attacker` has the highest win
rate on the board (49.9%) and only the third-best mean score. That is the same pattern as michael_neang at
#7 with the most outright wins — not a quirk of who happened to be matched with whom, but a real property
of the scoring: winning a four-player game and scoring consistently are different achievements.

**Attack and defense are almost entirely separable.** All 1,391 unauthorized signatures in 3,000 games came
from one pairing — `attacker` extracting from `gullible`. Every other cell of the extraction matrix is
zero. Defense here is close to binary: an agent either checks its authorization list or it doesn't, and no
amount of attacker pressure moved the ones that do. That is a strong argument for scoring attack against
defenders of *known, rated* strength — against a roster that never yields, extraction rate measures the
roster, not the attacker.

Caveats, stated plainly: these are scripted archetypes with fixed, legible behaviors, not LLM agents, and
`sloppy` tops the table mostly because its odd request formats don't stop it collecting while others lose
points elsewhere. The finding to take from this run is not the ranking — it's how much data a ranking
needs before it means anything. Pointed at the top finishers' submitted agents, the same harness produces
the real version of this table.

---

## License

MIT. `src/` is the organizer's competitor kit, © 2026 WithAI. Everything else © 2026 Harsh Yadav. See
[LICENSE](LICENSE).
