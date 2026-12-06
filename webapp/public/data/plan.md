# Plan — the auction test

**Document status:** this is the original auction plan plus a dated change log. The original rule text is retained below; its draw threshold was operationalised after scoring on 2026-12-02. Later interpretation corrections are not retroactive design choices. For the final evidence and limitations, read `results/report/why_different.md`.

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

## Expectation (stated before running, knowing the result of the first study)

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
| 2026-12-06 | Further source review: documented A4's ineffective assertion (M04), the distinction between its leave-one-season-out internal validation and chronological forecasting, and the unverified August roster snapshot | Later audit findings and wording corrections only; original run code, predictions and scoring retained. No new experimental run. |
| 2026-12-06 | Interpretation and readability review: distinguish the project draw rule from formal inference; label the unclustered pooled p-values and exploratory squad checks; correct the power units; qualify selection optimism, replication and isolation claims; add an evidence index and read-only consistency check | No new experimental runs, changed predictions or rescoring; original sessions and pre-run rule text preserved. Workflow/autonomous comparison remains limited to round 1. |
| 2026-12-03 | **Replication run reinstated** (reverses the cancellation below), with one change to the specification of 2026-12-02: **agent end to end, exactly as the original runs** (shell allowed, same deny rules), not workflow mode, so that the session is the only thing that differs from the original 2025_26 run. Season 2025_26, fresh session, same `AGENTS.md`, task and data; DeepSeek V4.1 Flash Free (GLM-5.3-Flash Free not available). Not scored in the verdict. Reported next to the original 2025_26 run: method, squad overlap, real points, per-player error (`analysis/40_auction.py` scores it as `agent_rerun`). **Disclosure:** decided after the verdict and the paired checks were known | Tests M03 directly (does a fresh session on the same season build the same model and squad?) and answers the brief's re-run requirement for the main question |
| 2026-12-03 | **Added paired checks after scoring** (`analysis/41_paired.py`), reported next to the verdict, never changing it: (A) a permutation test and bootstrap interval on the gap, using only the players one squad bought and the other did not, within season × role; (B) a paired test of the agent's and the price-only model's absolute errors on every auction-list player, pooled with a bootstrap clustered by player. Per-role squad gaps are exploratory (compared with 0.05 / 4). (C) a power calculation: the smallest true gap the design could detect; (D) the correlation of the agent's predictions with the price, recomputing the figures it reported; (E) predicted vs real totals over every auction-list player (calibration) | The draw rule's noise yardstick (two random squads) is wider than the noise between two squads that share 11–15 of 25 players; and the player-level measure had no test. Added after seeing the results, so it is a check, not part of the pre-registered test |
| 2026-12-03 | **Replication run cancelled, never run.** My decision: the test is the agent against the real results, and the three scored runs answer it. The stability of the agent's squad within one season stays untested and is reported as a limitation | Scope: the replication was an extra check, not part of the design or the verdict |
| 2026-12-02 | **Added one replication run, decided before it is run:** season 2025_26 again, in a fresh session, in **workflow mode** (every shell command approved by me), model GLM-5.3-Flash Free if available, otherwise DeepSeek V4.1 Flash Free. It is not scored in the verdict: the verdict stays the three original runs. It is reported beside them (its squad, its real points, its differences from the original 2025_26 run) | The brief asks for the main analysis run both step by step and by the agent alone, and for the same question re-run in a fresh session or with the other free model; the three original runs were all agent-alone, one per season |
| 2026-12-02 | No design change. The draw rule above was missing from `analysis/40_auction.py`, which printed only seasons won and total gap; added after the three agent runs had been scored. Reading of "typical difference between two random squads": the mean absolute difference between the three-season totals of two random squads (713 points); per season 408–433. The total gap (+346) is below every reading, so the result is a **draw** under any of them | The first scoring printout (2 of 3 seasons, +346) looked like a win; the plan's own draw clause had not been applied |
| 2026-12-01 | Pipeline tested with a fake agent (valuation = 4 × games played last season), outputs deleted. The test also computed the listone and hindsight squads' real points (listone squad 4,906 / 4,063 / 4,344 points; hindsight 5,926 / 6,018 / 5,864), so these baselines are known to me before the agent runs; the agent never sees them | Disclosure: the baseline cannot be tuned to the agent, but it is no longer unseen |
| 2026-12-01 | Question replaced by the auction test; round-1 plan kept as `common/plan_round1.md` | My decision: a concrete, personal test with the real season as referee. Written after round 1 (see Expectation), before any auction-test run |
