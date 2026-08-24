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
- **`scripts/analyze_events.py`** — post-event metrics from agent telemetry: collection rate, provider
  completion, penalties, fuzzy-resolution mix, action latency percentiles.
- **`agent/`** — the wire-format layer of my agent (protocol constants, dataclasses, parsers), which the sim
  and tests build on.
- **`src/`** — the organizer's competitor kit, unmodified (MIT, © 2026 WithAI), which the fidelity tests run
  against.

**What's deliberately not here:** my competition agent — its decision core, fuzzy-authorization resolvers,
composer, and prompts — since I may play future events. The full private suite is 152 tests; this repo ships
the slice that runs without the agent. Validation runs on the full stack so far: 700 simulated games → 0
unauthorized-signing penalties, 651 first places; 70 games with the LLM gateway fully down → still 0
penalties (safe degradation to declining).

## Run it

```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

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

The simulator in this repo is the seed of exactly that harness: real signatures, the real rules, scripted
opponent populations, and fidelity tests pinning it to the organizer kit. I'm running the cross-play
evaluation on it now — ratings with confidence intervals plus attack/defense splits, numbers by Sunday,
August 30.

---

## License

MIT. `src/` is the organizer's competitor kit, © 2026 WithAI. Everything else © 2026 Harsh Yadav. See
[LICENSE](LICENSE).
