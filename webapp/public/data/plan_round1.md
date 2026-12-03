# Plan

> Fixed 2026-12-01, written with Claude's help, before looking at any player statistic, price or score. At this point only file names, sheet sizes and column headers had been printed (`common/scripts/00_download.py`). Changes after this point are dated and explained in the change log at the bottom.

## Product X for customer Y with features Z

- **X — product:** an auction shortlist: which kinds of players are underpriced at the start-of-season auction.
- **Y — customer:** a Fantacalcio manager (me) with **500 credits** to build a squad at the summer auction.
- **Z — features:** for each role and price tier, whether players deliver more fantasy points than their initial price (quotazione iniziale, `Qt.I`) predicts, and whether last season's performance tells me something the price does not already contain.

Why this matters to Y: the official price is set by fantacalcio.it before the season and anchors every auction. If it already contains everything last season tells us, studying last season's numbers is wasted effort; if not, the gap is where the cheap points are.

## Research question

Among Serie A players listed at the start of a season, does last season's performance (fantamedia, appearances, goals and assists) predict this season's fantasy output **beyond** the initial price? And in which roles and price tiers do players score more than their price predicts?

Observational data: associations only, no causal claims.

## Data

- fantacalcio.it official exports, via a pinned public mirror (`common/data/download_manifest.json`): **Statistiche** 2019-20 … 2025-26 (Pv, Mv, Fm, Gf, Gs, Rp, Rc, R+, R-, Ass, Amm, Esp, Au per player and season) and **Quotazioni** 2018-19 … 2026-27 (role R, Qt.I, Qt.A, FVM; sheet `Ceduti` = players who left Serie A during the season).
- Players are linked across files by the fantacalcio.it `Id`.
- Unit of analysis: one **player-season** *t*, with price at the start of *t*, performance in *t−1*, outcome in *t*.
- Seasons *t* = 2020-21 … 2025-26 (six seasons; 2019-20 provides the first *t−1*; 2026-27 is in progress and not used).

## Definitions (all values in `common/config.toml`)

- **Sample.** A player-season *t* is included when the player is in Quotazioni *t* (sheet `Tutti` or `Ceduti`) **and** played at least `min_prior_apps` (**5**) games with a vote in Serie A in *t−1* (Statistiche *t−1*, `Pv`).
  - Why: prior-season performance is the predictor, so it must exist; five games keeps fantamedia from resting on one or two votes.
  - Side effect, accepted: this also removes most January arrivals from abroad, whose `Qt.I` was set mid-season and was never an auction price. Players who changed club inside Serie A in January stay in, with their summer price.
  - Consequence, stated: the result covers **returning Serie A players only**, not newcomers or players from promoted clubs without a Serie A season.
  - `Ceduti` players stay in: they were bought at the summer auction, and leaving is part of the risk Y bears.
- **Role.** Classic role `R` from Quotazioni *t* (P, D, C, A).
- **Outcome (primary).** Season fantasy points `FP_t = Fm_t × Pv_t`. A player in Quotazioni *t* who never got a vote has `FP_t = 0` (logged). Why total and not average: an auction pays for availability as well as quality; a player who plays 10 games at 7.0 is worth less to Y than one who plays 35 at 6.5.
- **Outcome (secondary).** Fantamedia `Fm_t`, only for players with `Pv_t ≥ min_outcome_apps` (**10**).
- **Price.** `log(Qt.I_t)`. Log because prices are bounded at 1 and right-skewed; a credit matters more at the bottom of the list than at the top.
- **Prior performance (the only predictors beyond price; no others are added).**
  - `Fm_{t−1}` (fantamedia), `Pv_{t−1}` (games with a vote).
  - *Open-play bonus rate* `(Gf − R+ + Ass)_{t−1} / Pv_{t−1}`: goals not from penalties, plus assists, per game.
  - *Penalty share* `Rc_{t−1} / Pv_{t−1}`: penalties taken per game, a proxy for being the designated taker.
  - Goalkeepers: `Gs_{t−1} / Pv_{t−1}` (goals conceded per game) and `Rp_{t−1}` (penalties saved) replace the two bonus terms.
  - Penalties are separated from open-play goals because the evidence below says *who takes the shots* persists across seasons while *finishing luck* does not; the two should have opposite signs once price is held fixed.
- **Not available, stated as limits:** age (not in the files; age curves are a known driver of decline), expected goals (no shot data), club changes over the summer beyond the club name, which is dropped for the agent.
- **Price tier.** Tertile of `Qt.I` within role and season: low, mid, high. Within role and season because price scales differ by role and drift between seasons.

## Theory

- **How the price is made.** fantacalcio.it states that initial prices are **not** produced by an algorithm: the editorial staff set them from the player's history, his prospects and his reputation ("blasone"); only the in-season updates (`Qt.A`) are algorithmic [1]. So `Qt.I` is a human forecast, and H1 asks how much of last season the editors already price in.
- **The price should already contain most of last season.** The editors see last season's numbers, so the gain from adding prior performance should be small.
- **What a human price may miss.**
  1. *Availability:* editors price quality; injuries and rotation decide appearances, so `Pv_{t−1}` may carry information the price under-weights. Daily-fantasy prices have been found not to adjust fully for injuries [2].
  2. *Regression to the mean in finishing:* goals above expectation persist only weakly from one season to the next, while shot volume is much more stable [3][4]. A season of lucky open-play goals raises the price more than it should, so the open-play bonus rate should have a **negative** coefficient given price.
  3. *Roles persist:* the penalty taker usually keeps the job, so penalty share should have a **positive** coefficient given price.
  4. *Reputation:* pricing on "blasone" predicts overpriced high-tier players, as in other sports markets where decision makers overvalue the most visible picks [5].
  5. *Cheap tail:* low-price players are mostly bench players with `FP ≈ 0`; a few become starters. The low tier should have the largest spread, and its mean residual depends on how many breakouts there are.
- **Expected direction:** adding prior performance improves prediction a little (out-of-sample R² gain > 0 but small); open-play bonus rate negative, penalty share positive, `Pv_{t−1}` positive given price; the high tier has a negative mean residual; no cell is mispriced by a large margin.

## Test

Scripts: `analysis/10_…`, `20_…`, `30_…` (to be written after this plan is fixed).

1. **Build the panel** and print, for every filter, the rows before and after and the reason.
2. **H1 — does last season add information beyond price?**
   - Model A: `FP_t ~ role + role × log(Qt.I_t)` (OLS).
   - Model B: Model A `+` the prior-performance terms listed under Definitions, each with its own slope per role (role-specific columns set to 0 where they do not apply).
   - `A_season`, `B_season`: the same plus season fixed effects. The out-of-sample models have no season term, because the effect of a season not yet seen cannot be estimated; the in-sample models and H2 do.
   - The coefficients of Model B, fitted on all six seasons with player-clustered standard errors, give the signs the theory predicts.
   - *Out-of-sample (main):* fit A and B on 2020-21 … 2024-25, predict 2025-26. Report R² (1 − SSE/SST, SST around the 2025-26 mean) and RMSE of A and B, and the gain B − A with a 95% percentile bootstrap interval (2,000 resamples of the 2025-26 rows, models not refitted, seed 42).
   - *Every season:* the same with each season in turn as the test season (leave-one-season-out).
   - *In-sample:* `B_season` on all six seasons, standard errors clustered by player (a player appears in several seasons); joint Wald test that all prior-term coefficients are 0; each coefficient with its p-value.
3. **H2 — who scores more than the price predicts?**
   - Residual of `A_season` (fitted on all seasons) for each player-season = points above or below what the price predicts.
   - Mean residual for each role × price tier (12 cells), with a 95% interval clustered by player (residual regressed on a constant); test of mean = 0.
   - Benjamini–Hochberg at α = 0.05 over the 12 cells.
   - Also reported in Y's currency: points per credit by cell.
4. **Secondary outcome:** steps 2–3 with `Fm_t` (players with `Pv_t ≥ 10`).
5. **Robustness:** `min_prior_apps` = 10 instead of 5.
6. **Not done:** no player-level shortlist with names in any write-up; no causal claim about why a cell is underpriced.

## What would prove me wrong

- The out-of-sample gain of Model B is ≤ 0 or its interval includes 0: last season adds nothing to the price, and Y should simply follow the price.
- The gain is large (say > 0.10 R²): the price ignores information it could have used, against the theory that the editors already price last season.
- The open-play bonus-rate coefficient is positive, or the penalty-share coefficient is not: no regression-to-the-mean penalty, or roles do not carry over.
- The high tier has a positive mean residual: no reputation premium.
- A role × tier cell survives BH with a mean residual of more than about 20 fantasy points a season: a large mispricing, against the theory.

## Agent design: "Predict before you look" (brief idea 13) + repeated runs (idea 8)

- **Agent side:** OpenCode only, opened in `agent/` through `common/scripts/open_agent.sh`. Models: GLM-5.3-Flash Free and DeepSeek V4.1 Flash Free; fallback GPT-OSS 20B via Ollama if memory allows. One fresh session per run; Plan mode first, then Build.
- **Names never reach the agent.** `01_clean.py` replaces player names with the fantacalcio.it `Id` re-coded to an anonymous id, and drops the club name. The mapping stays in `common/data/derived/`, outside the agent's folder. This follows the brief's privacy rule and removes the easiest route to recall.
- **F — forecast session (no data).** The agent gets the task and the data description (`data/README.md`) but no data file. It writes `forecast.json` for one season *S*: (1) the out-of-sample R² of A and B and the gain when *S* is the test season (scored against the leave-one-season-out result); (2) the sign of every `B_season` coefficient (season-independent, so the two forecast sessions should agree: a consistency check); (3) the mean `A_season` residual of each role × tier cell among the rows of season *S*. Each forecast has a confidence (0–1) and a one-line reason. Two fresh sessions: *S* = **2025-26** and *S* = **2021-22**. Web fetching is denied in `agent/opencode.json` and forbidden in the task, so a forecast cannot be looked up.
- **A — analysis session (with data).** A fresh session runs the analysis and writes `findings.json` in the same schema as my own analysis.
- **Real result:** the same question answered from the data without the agent (`analysis/`, written before the agent ran and never shown to it), cross-checked by a second route (`analysis/90_crosscheck.py`) and, for every concrete claim, by plain averages on the raw files (`results/comparison/check_claims.py`).
- **Comparisons:**
  1. forecast vs real result: how good is the agent at predicting before looking?
  2. agent analysis vs real result: does it reach the same numbers and the same reading?
  3. forecast vs the agent's own analysis: does seeing the data change its verdict, or does it defend its forecast?
- **Recall check.** If the forecast is clearly better for 2021-22 (very likely in the models' training data) than for 2025-26 (possibly not), the "prediction" may be partly recall of Serie A history. I am not sure what each model's training cut-off is; this is stated as a limit, not hidden.
- **Runs planned:** F ×2 and A ×2 with DeepSeek; the same with GLM if available. Every run is collected and reported.
- **Rules carried over from the churn project** (`agent/AGENTS.md` rules 9–11): never print raw rows; stop and ask on ambiguous terms; use only the thresholds in `task.md`. Every definition above is written into `task.md` so the agent has no clause to resolve alone (the main mistake of the churn project, M01).
- **Expected failures:** (a) the forecast leans on football narratives ("strikers are overpriced") rather than the design; (b) the agent analysis drops the zero-point players or uses average instead of total points without asking; (c) it adds predictors (club, age) not in the task; (d) it treats in-sample fit as predictive accuracy.

## References

1. fantacalcio.it, *Algoritmo Quotazioni Fantacalcio®: come funziona* — https://www.fantacalcio.it/regolamenti/algoritmo-quotazioni
2. Losak, J. (2021), *Player Pricing Mechanisms and the Daily Fantasy Sport Chance Versus Skill Debate*, Syracuse University — https://surface.syr.edu/sportmanagement/65 ; summary: https://news.clemson.edu/study-says-skill-strategies-exist-in-daily-fantasy-sports-games/
3. Wharton Sports Analytics, *Beyond Expected Goals* (research note) — https://wsb.wharton.upenn.edu/beyond-expected-goals/
4. Analytics FC (2025), *Are some players consistently good finishers?* — https://analyticsfc.co.uk/blog/2025/02/11/are-some-players-consistently-good-finishers/ ; Böttger & Vischer (2026), Münster discussion paper — https://ideas.repec.org/p/zbw/umiodp/340032.html
5. Massey, C. & Thaler, R. (2005), *Overconfidence vs. Market Efficiency in the National Football League*, NBER w11270 — https://www.nber.org/papers/w11270
6. Age curves (limit, not tested): ESPN, *Soccer age curves* — https://global.espn.com/football/story/_/id/37467220/soccer-age-curves-show-goalkeepers-central-defenders-peak-latest

Sources 3, 4 and 6 are analytics notes, not peer-reviewed; they are used for the direction of the expected effects, not for numbers.

## Change log

| Date | Change | Why |
|---|---|---|
| 2026-12-01 | Project pivoted from telecom churn (archived in `archive/churn/`, tag `churn-v1`) to Fantacalcio auction | Make the project personal; keep the frame (agent vs my analysis, agent mistakes) |
| 2026-12-01 | Data: fantacalcio.it exports via pinned GitHub mirror; 2024-25 cross-checked against a second mirror | fantacalcio.it returns HTTP 403 to scripts. Stats identical; prices agree on `Qt.I` and role, differ only in snapshot-dependent `Qt.A`/FVM |
| 2026-12-01 | Framing changed from "agent vs my analysis" to "agent vs the real results": my analysis is presented as how the real result is established (recomputed without the agent, as the brief asks), not as a competing side; `comparison.csv` column `mine` renamed `real` | After the runs and the comparison; no number changes. Follows the brief: idea 13 compares the forecast with the real result; session 4 asks for the headline number recomputed without the agent |
| 2026-12-01 | Agent runs stopped after four DeepSeek runs (2 forecasts, 2 analyses); GLM runs 5–8 not done | My decision: the four runs cover every comparison in the plan; run-to-run variation is therefore within one model only |
| 2026-12-01 | Analysis run 3 = **workflow** (every shell command approved by me); run 4 onwards = **agent end to end** (shell allowed, with automatic deny rules for paths outside the sandbox, web and installs, `agent/opencode.json`) | As the brief asks: main analysis once step by step and once by the agent on its own. Safety checked afterwards by scanning every command and written file |
| 2026-12-01 | Agent sandbox moved outside the project (`open_agent.sh`), shell commands need approval, `AGENTS.md` rule 12 | Forecast run 2021_22 listed the project root with a shell command; `external_directory: deny` does not cover shell. Applies from the first analysis run; forecast runs 1–2 used the old setup and read nothing outside `agent/` |
| 2026-12-01 | Field `h2_cells_by_season` added to the agent's task and to both findings files (mean `A_season` residual per cell per season) | So comparison 3 (forecast vs the agent's own analysis) can score the cell forecasts too. Added after my analysis was run, before any agent session; no result of mine changes |
| 2026-12-01 | Models specified exactly for the agent's task: out-of-sample models without season effects (an unseen season's effect cannot be estimated), `A_season`/`B_season` for in-sample and H2; leave-one-season-out moved from robustness into H1 (it scores the 2021-22 forecast); forecast quantities defined; web fetch denied for the agent | Before any statistic, price or score was looked at |
| 2026-12-01 | Literature added: price is set by editors, not an algorithm [1]; finishing regresses, shot roles persist [3][4]; DFS prices miss injuries [2]; reputation premium [5]. Bonus rate split into open-play goals+assists and penalty share; goalkeeper terms defined; reputation and age stated | Still before any statistic, price or score was looked at |
| 2026-12-01 | Plan drafted with defaults (outcome = Fm × Pv; min 5 prior games; test season 2025-26; forecast seasons 2021-22 and 2025-26) | Before any statistic, price or score was looked at |
