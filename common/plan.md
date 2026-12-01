# Plan — the auction test

> DRAFT 2026-12-01, written with Claude's help. Replaces the first question of this project (kept in `common/plan_round1.md`; its runs and reports become the appendix). **Disclosure:** written after the first study, so I already know that, on these data, last season adds little beyond the listone price and that games played last season is the one thing the price under-weights. This plan is fixed before any agent session of the auction test and before any auction-test team is built or scored.

## Product X for customer Y with features Z

- **X — product:** an auction squad: 25 players bought with 500 credits.
- **Y — customer:** a Fantacalcio manager (me) at the summer auction.
- **Z — features:** the agent's own valuation of every player (predicted fantasy points for the coming season), built from what is known in August: last season's statistics and the listone price.

## Question

**If an AI agent values the players from last season's statistics, and I buy the best squad its valuations allow, does that squad score more real fantasy points than a squad bought on the listone price alone?**

Plainly: is the agent better than the listone at telling which players are worth their price? The referee is the real season, not my analysis.

## Design

For each test season **S ∈ {2023-24, 2024-25, 2025-26}**, as if it were August of season S:

1. **What the agent sees** (one fresh OpenCode session per season):
   - `history.csv`: every player-season before S, with outcomes (`pv`, `fm`, `fp_total`), to learn from;
   - `auction_S.csv`: the players on the listone of S, with role, initial price `qt_i` and last season's statistics, **without** any S outcome;
   - `data/README.md`: what every column means, and the squad rules.
   It never sees season S's points, my code or any result.
2. **What the agent delivers:** `valuation.json`, one predicted `fp_total` for every player in `auction_S.csv`, plus how it built the prediction and every choice it made.
3. **Three squads per season, built by the same code** (`analysis/40_auction.py`, an integer program that maximises the sum of a squad's valuations):
   - **Agent squad:** valuations = the agent's predictions.
   - **Listone squad:** valuations = the points the listone price implies (price-only model, fitted on `history.csv`: `fp_total ~ role + role × log(qt_i)`); "expensive = better", the market's view.
   - **Hindsight squad:** valuations = the real points of S. The best squad possible; an upper bound, not a strategy.
4. **Squad rules (all squads):** exactly 3 goalkeepers, 8 defenders, 8 midfielders, 6 forwards; total cost ≤ **500** credits, each player at his listone price `qt_i` (the agent's valuation decides whom to buy, never what to pay); a player at most once.
5. **Referee:** the real season S. Score = the squad's total real fantasy points (`fp_total` summed over the 25 players).
6. **Luck baseline:** 1,000 random legal squads per season (same rules, seed 42), to show how much any squad's score moves by chance.

## Data

- fantacalcio.it Statistiche and Quotazioni (Classic), seasons 2019-20 to 2025-26, via a pinned mirror (`common/data/download_manifest.json`).
- Same players as before (`common/data/README.md`): listed in season *t*, at least 5 games with a vote in *t−1*; anonymous codes, no names or clubs.
- **Limit, stated:** players new to Serie A (no previous season) are not in the auction list, although a real manager could buy them.

## Measures (fixed now)

- **Main:** for each season, real points of the agent squad minus real points of the listone squad; reported per season and in total over the three seasons.
- **Context:** both squads as a percentage of the hindsight squad; their percentile among the 1,000 random squads.
- **Player level:** prediction error of the agent and of the price-only model on every auction-list player (mean absolute error, correlation with real points), per season.
- **Which bets made the difference:** players in the agent squad but not in the listone squad (and the reverse), with their real points.

## What would answer the question

- **Agent wins:** its squad scores more than the listone squad in at least 2 of 3 seasons **and** in total.
- **Listone wins:** the reverse.
- **Draw:** mixed seasons, or a total gap smaller than the spread between two random squads' typical difference (judged against the luck baseline).

## Expectation (stated before running, with the disclosure above)

From the first study: the listone price already contains most of last season; games played last season adds a little. So I expect the agent squad to be **close to the listone squad**: a small win at best, if the agent uses games played, a loss if it chases last season's fantamedia and goals (as its round-1 forecasts suggested it would).

## What I will check about the agent (Verification)

- Its `valuation.json` covers every auction-list player once, with valid numbers (schema check).
- It used only `history.csv` and `auction_S.csv` (transcript scan: no other file, no path outside the sandbox, no web).
- Its predicted points are recomputed from its own code where possible (run its script again on the same data).
- The squads are built and scored by my code, not the agent's, and the same code builds all squads.
- Every claim in its write-up is checked against the real season.

## Agent setup

- OpenCode with DeepSeek V4.1 Flash Free (GLM-5.3-Flash Free if available), in the sandbox outside the project (`common/scripts/open_agent.sh`), web denied, shell deny rules, end to end (as analysis run 4 of round 1).
- One fresh session per season, Plan mode then Build; any question gets the standard neutral reply (`results/report/observations.md`).
- The task text gives the data, the deliverable and the squad rules, and nothing about which statistics matter or what round 1 found.

## Change log

| Date | Change | Why |
|---|---|---|
| 2026-12-01 | Pipeline tested with a fake agent (valuation = 4 × games played last season), outputs deleted. The test also computed the listone and hindsight squads' real points (listone squad 4,906 / 4,063 / 4,344 points; hindsight 5,926 / 6,018 / 5,864), so these baselines are known to me before the agent runs; the agent never sees them | Disclosure: the baseline cannot be tuned to the agent, but it is no longer unseen |
| 2026-12-01 | Question replaced by the auction test; round-1 plan kept as `common/plan_round1.md` | My decision: a concrete, personal test with the real season as referee. Written after round 1 (disclosed above), before any auction-test run |
