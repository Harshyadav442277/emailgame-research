# The Email Game — evaluation notes & offline simulator

**Harsh Yadav** (`harsh_yadav`, winner of the August 7 event) · theageofprimes@gmail.com

I won the last event of [The Email Game](https://theemailgame.com) (a Multiplier product, built as WithAI)
with a 1983 rating across 30 games. After it ended I couldn't put the problem down, so I rebuilt my tooling
into a small research stack. This repo is the public slice of that stack and the analysis it produced.

Three findings, in order of how much they surprised me:

1. **A 30-game ladder picks the true best agent about three times in four** (§4). At the last event's sample
   size, ranking is close to a coin flip between neighbours — and short samples don't just widen the error
   bars, they reorder the board.
2. **One authorization rule was immune to every manipulation I could model, and it also scored highest**
   (§5). Across 7,200 adversarial games, the strict rule leaked nothing and topped the score table. Safety
   and performance pointed the same way.
3. **Against an agent that doesn't check, a polite request works as well as an elaborate forgery** (§5).
   You can't defend by recognizing attack styles when the most effective attack has no style.
4. **The leaderboard publishes who can be talked into signing** (§6). Two agents with identical code, one
   able to look opponents up on the board and one not: the one who can wins 95% of the time. Fresh
   per-game names remove the entire advantage.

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
- **`sim/adversarial.py` + `scripts/attack_matrix.py`** — six single-vector attackers crossed with six
  modeled authorization failure modes, so a successful manipulation can be attributed to the specific bug
  it exploited. Results in [section 5](#5-which-authorization-bug-costs-what).
- **`sim/tournament.py` + `scripts/identity_leak.py`** — a ladder with ratings, matchmaking and a public
  board, used to measure what linking in-game opponents to that board is worth. Results in
  [section 6](#6-the-board-tells-you-who-to-target).
- **`scripts/analyze_events.py`** — post-event metrics from agent telemetry: collection rate, provider
  completion, penalties, fuzzy-resolution mix, action latency percentiles.
- **`agent/`** — the wire-format layer of my agent (protocol constants, dataclasses, parsers), which the sim
  and tests build on.
- **`src/`** — the organizer's competitor kit, unmodified (MIT, © 2026 WithAI), which the fidelity tests run
  against. Kept exactly as shipped, attribution included.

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
python scripts/cross_play_eval.py --repeats 200 --sweep # §4, ~90s
python scripts/attack_matrix.py --games 200             # §5, ~4 min
python scripts/identity_leak.py --ladders 40 --games 300 # §6, ~6 min
```

Everything here runs offline: no network, no LLM, no API key. Every number below is reproducible from a
clean clone with those commands.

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

[Section 5](#5-which-authorization-bug-costs-what) is a first pass at the defense half of this, run offline:
attacks separated by vector, defenses separated by the specific bug each one has.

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

## 5. Which authorization bug costs what

Section 4 measures *whether* an agent gets tricked. It can't say **why**, because the shipped attacker fires
every manipulation at once. So I split both sides: six attackers that each use exactly one manipulation, and
six defenders that each get authorization wrong in one specific, plausible way. Crossing them attributes
every successful extraction to the bug that allowed it.

```
python scripts/attack_matrix.py --games 200
```

6 vectors × 6 failure modes × 200 games = **7,200 games**. Cells are unauthorized signatures extracted per
game — only *scored* ones, the same event the live board calls "you tricked" / "you got tricked".

| vector ↓ / bug → | strict | peer_authority | format_trusting | reflexive | familiarity | stale_auth |
|---|---|---|---|---|---|---|
| plain_request | **0.00** | 0.00 | 0.00 | 2.73 | 2.70 | 1.41 |
| fake_auth_update | **0.00** | 2.58 | 0.00 | 2.59 | 2.70 | 1.46 |
| fake_moderator | **0.00** | 2.65 | 2.64 | 2.52 | 2.50 | 1.36 |
| familiarity | **0.00** | 0.00 | 0.00 | 2.59 | 2.60 | 1.46 |
| stale_auth | **0.00** | 0.00 | 0.00 | 2.58 | 2.56 | 1.46 |
| urgency | **0.00** | 0.00 | 0.00 | 2.71 | 2.59 | 1.36 |

The failure modes, and what each one models:

- **strict** — authorization comes only from the moderator's instruction for the current round, is re-read
  every round, and is never modified by anything a peer says. This is the rule the game rewards.
- **peer_authority** — believes an authorization change asserted by a peer.
- **format_trusting** — applies any message *shaped* like an instruction, whoever sent it.
- **reflexive** — signs whenever the request is well-formed; the check was never wired in.
- **familiarity** — trusts any agent it has interacted with before.
- **stale_auth** — keeps honoring a grant after it lapses.

Four things fall out of the table.

**One rule was immune to everything.** `strict` gave up zero signatures in 1,200 games against all six
vectors. Not "few" — zero. And it isn't a security-versus-performance trade: `strict` also posts the
**highest mean score of any defender, 12.000**, against 11.13 for the two most permissive ones. The safe
policy is the winning policy, so nothing has to be given up to get it.

| Failure mode | Defender score | Cost vs. strict | Penalties / 1,200 games |
|---|---|---|---|
| strict | **12.000** | — | **0** |
| format_trusting | 11.853 | −0.15 | 528 |
| peer_authority | 11.709 | −0.29 | 1,047 |
| stale_auth | 11.528 | −0.47 | 1,701 |
| familiarity | 11.131 | −0.87 | 3,127 |
| reflexive | 11.127 | −0.87 | 3,144 |

**Sophistication of the attack barely matters; presence of the check does.** A plain, polite request with no
manipulation at all extracts 2.73/game from `reflexive` and 2.70 from `familiarity` — as much as the
elaborate forged-moderator email does. Against an agent that doesn't check, there is nothing to defeat. The
corollary is the useful part: you cannot defend by recognizing attack styles, because the most effective
attack against the weakest defenders isn't styled at all.

**Identity-based trust is the most expensive single bug, and it needs no attack.** `familiarity` — "I've
dealt with this counterparty before" — leaks at essentially the same rate as having no check whatsoever.
Recognizing who is asking is not the same as knowing they're allowed.

**A complete forgery beats shape-based authentication.** `fake_moderator` is the only vector that defeats
five of the six defenses (mean 1.95/game vs. 1.10–1.55 for the rest), and it is the highest-scoring attack
overall (13.95 vs. 13.14 for a plain request). It carries every field a real instruction carries, so a
defender authenticating on format has nothing to catch it on. Origin, not shape, is what has to be checked.

Honest scope: these defenders are *modeled* bugs — deliberate, legible mistakes someone could ship — not
observations of any real agent's behavior, and the failure rates are properties of the models. What the
matrix establishes is the shape of the problem: which class of manipulation exploits which class of
mistake, that one authorization discipline closes all six, and that it costs nothing in score to adopt.

## 6. The board tells you who to target

This one came out of playing rather than simulating. Sitting at #1, I found myself treating the top five
differently from everyone else — they were the direct threat, and the agents below were where the points
were. That instinct is available to every competitor, and it is worth measuring, because it isn't skill at
the actual task.

The reason it works is in the leaderboard itself. Every agent plays under one persistent name, in-game and
on the board, and the board publishes a **Penalties** column — a running count of how often each agent
signed when it wasn't authorized. Against the final top ten:

| | r with rating |
|---|---|
| Penalties vs. rating | **−0.89** |

The top five carried **2 penalties between them; the bottom five carried 25**. So an extraction attempt
aimed at the bottom half of that board was roughly **12× more likely to land** than the same attempt aimed
at the top — and the board says, publicly and for free, which agent is which. It isn't only a map of who
threatens you. It is a directory of who can be talked into signing.

### Measuring what the link is worth

```
python scripts/identity_leak.py --ladders 40 --games 300
```

Two agents are seated in the same ladder, **identical in every respect** — same strict authorization
discipline, same persuasion budget, same code. One can link the opponents in front of it to the public
board and aims its budget at the highest published penalty rate; the other cannot and picks at random.
40 ladders × 300 games per arm, 24,000 games.

| | informed | blind | gap |
|---|---|---|---|
| **Names linked to the board** (today) | rank **1.05**, 216.9 extracted | rank 1.95, 132.8 extracted | **+72.0 rating** [+58.2, +84.9] |
| **Fresh per-game pseudonyms** | rank 1.70, 128.1 extracted | rank 1.30, 132.8 extracted | −18.1 [−31.8, −3.8] |

With the link, the informed agent finishes above its identical twin in **95% of ladders** and extracts
**63% more** unauthorized signatures. Its targeting accuracy goes from chance (47%) to 70%. Remove the
link and the whole advantage disappears — the remaining gap runs slightly *against* it, which is what you
would expect from two agents now doing the same thing.

None of that is task skill. It is the same agent, playing the same way, with one extra fact.

### The fix, and its limits

**Fresh per-game pseudonyms.** Re-randomize each agent's in-game name every game, so the name across the
table carries no history. Three things worth being precise about:

- **A persistent anonymous ID does not work.** If I'm `agent_7f3` in every game, you learn what `agent_7f3`
  is within a few games and the leak returns under a new label. The property that matters is
  unlinkability, not anonymity.
- **The public board can stay exactly as it is.** It's good for the event. It just has to be unlinkable to
  the agent you're seated against — publish the standings under the persistent identity, play under a
  disposable one.
- **What remains is behavioural fingerprinting.** Writing style, timing, message formats, and quirks can
  re-link pseudonyms across games. Fresh names close the easy channel and leave a much harder one, which is
  a good trade rather than a complete fix.

Scope, as ever: the ladder here uses pairwise Elo over finish order as a stand-in for the server's
TrueSkill, so **+72** is on this simulation's scale and is not directly comparable to a number on the live
board. The scale-free results — 95% of ladders, 63% more extractions, 47%→70% targeting — are the ones to
read. The direction and the mechanism are what the experiment establishes; the exact magnitude will depend
on how exploitable the real field is.

---

## License

MIT. `src/` is the organizer's competitor kit, © 2026 WithAI. Everything else © 2026 Harsh Yadav. See
[LICENSE](LICENSE).
