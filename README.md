# Can an AI agent buy a better Fantacalcio squad than the listone? An agent against the real results

20595 Business Analytics (Bocconi), individual AI project. Course brief: [`common/brief/Individual-AI-Project-Brief.pdf`](common/brief/Individual-AI-Project-Brief.pdf).

> **How this was made:** the scripts and the drafts of the reports were written with the help of Claude (Anthropic), outside the agent sessions. The questions, the design decisions, the agent sessions and the answers I gave the agent are mine. Only DeepSeek V4.1 Flash Free, approved by the brief, saw the data.

## 1. What this project is

**The game, in brief:** Fantacalcio is fantasy football on Serie A, played in leagues of friends. Each manager owns a squad of real players and scores the points they earn: every match a player who plays enough gets a vote plus bonuses and maluses (+3 a goal, +1 an assist, −0.5 a yellow card; goalkeepers −1 per goal conceded); the average over the season is the fantamedia, and season fantasy points = fantamedia × games with a vote. In August each manager buys 25 players (3 goalkeepers, 8 defenders, 8 midfielders, 6 forwards) with 500 credits at an auction. The **listone** is fantacalcio.it's official price list: every player has an initial price (quotazione iniziale, `qt_i`), set before the season, the market's view of what he is worth. A player who scores more than his price implies is a bargain; finding the mispriced players is what the auction is about, and what the agent is asked to do here.

**Product X for customer Y with features Z:** an auction squad, 25 players bought with 500 credits (X), for a Fantacalcio manager at the summer auction, me (Y), built from the agent's own value for every player on the listone (Z).

**Question (the auction test, `common/plan.md`):** if an AI agent values the players from last season's statistics, and I buy the best squad its values allow, does that squad score more real fantasy points than a squad bought on the listone price alone? The referee is the real season.

**Design (brief idea 13, "predict before you look", plus "agent vs the real results"):** for each season 2023-24, 2024-25 and 2025-26, as if it were August, a fresh OpenCode session gets the past seasons (with outcomes) and that season's listone (no outcomes) and predicts every player's season fantasy points. My code then buys three squads with the same integer program (agent squad, listone squad from a price-only model, hindsight squad), plus 1,000 random legal squads, and scores them on the real season. The win, lose and draw rules were fixed in the plan before any run; paired checks and a power calculation were added after scoring, as checks that never change the verdict (`analysis/41_paired.py`, plan change log).

**Limits of the design, stated:** the auction is simplified: every player costs exactly his listone price and no rival managers bid prices up. Both squads face the same prices, so the comparison between them is fair, but how the agent would do in a real auction, where prices rise above `qt_i`, is not tested. Players new to Serie A (no previous season) are not on the auction list, although a real manager could buy them.

**Result:** the agent's squad beat the listone squad in 2 of 3 seasons and by +346 points in total (13,660 vs 13,313), but two random squads usually differ by 713 points over three seasons, so under the plan's rule it is a **draw**. A tighter check on the 74 players the two squads do not share agrees (p = 0.51). Player by player, the agent is slightly but really closer to the real points than the price: 2.1 points per player (p = 0.0002), under 4% of the error. Three seasons could only have detected an edge of about 11% at squad level, so the draw means "no large edge", not "no edge". The agent overrated its own squad every season (the optimiser's curse), and each session designed a different model. A fresh session on 2025-26 (replication, not scored) wrote a different model but gave valuations correlated 0.97 with the first and equally accurate; its squad shared 18 of 25 players and still beat the listone squad.

**Round 1 (now the appendix):** the first question of this project, does last season predict fantasy points beyond the price, answered by forecast and analysis sessions and recomputed without the agent (`common/plan_round1.md`). Its finding (only games played last season is under-priced; last season adds +0.014 of R² out of sample) is the background the auction test was planned on.

The earlier version of this project (telecom churn) is archived in [`archive/churn/`](archive/churn/) and tagged `churn-v1`.

## 2. Where to read, in order

| # | File | What it contains |
|---|---|---|
| 1 | [`common/plan.md`](common/plan.md) | The auction test: question, X/Y/Z, design, measures, win/lose/draw rules, dated change log |
| 2 | [`results/report/why_different.md`](results/report/why_different.md) | The agent's squads and predictions against the real season (sections 1–10); round 1 in the appendix |
| 3 | [`results/report/mistakes.md`](results/report/mistakes.md) | Where the agent went wrong (M01–M03) and process issues (P01–P05): how I found out, why, what it implies; round 1 (R1-M01–R1-M06) in the appendix |
| 4 | [`results/report/observations.md`](results/report/observations.md) | Notes written during each agent session, including every answer I gave it |
| 5 | [`results/auction/`](results/auction/) | `summary.csv` (every squad, real points), `accuracy.csv`, `bets.csv`, `random.csv`, `squads.csv`, `auction.json` (verdict); from `41_paired.py`: `paired.json` (contested-player test, power), `paired_players.csv`, `price_corr.csv`, `calibration.csv` |
| 6 | The web app (`webapp/`, section 4) | All of the above as a slide deck with charts (auction test only; round 1 is in the reports, item 7) |
| 7 | [`common/plan_round1.md`](common/plan_round1.md), [`results/comparison/`](results/comparison/) | Round 1: plan, forecast scores, number-by-number comparison, claims checked on the raw files |
| 8 | [`results/report/choices_made.md`](results/report/choices_made.md) | Every analysis choice the agent made without asking, per run, quoted from its own output (generated by `analysis/42_choices.py`) |

### The brief, point by point

**Marking axes**

| Axis | Where | What to look for |
|---|---|---|
| Analysis (50%) | `common/plan.md`; `why_different.md` sections 1–10 | Question and decision rule fixed before any run; verdict applied as written (draw); then what the draw means: luck on the contested players (§2), a real but small edge per player (§3), why it is small (§4), a post-hoc pattern tested and rejected (§5), the optimiser's curse (§6), what three seasons could detect (§7), the replication (§8), the overall answer and what was not tested (§9), next steps (§10) |
| Reflection (30%) | `mistakes.md` | Agent errors M01–M03, each with what went wrong, how I found out, mechanism, implication for next time and evidence; process issues P01–P05; round 1 (R1-M01–R1-M06, R1-P01–R1-P06) in the appendix |
| Verification (20%) | `why_different.md` (intro, §8); `mistakes.md` ("checked, not assumed"); `observations.md` | Every squad built and scored by my code, never the agent's (`40_auction.py`); every auction run's predictions regenerated from its own code (4 of 4 identical); its reported diagnostics recomputed (12 of 12 match); every transcript scanned for paths, raw rows and web calls; round 1: 333 numbers per run compared with my independent analysis, a second computation route (`90_crosscheck.py`), each claim tested on the raw files without any model (`check_claims.py`) |

**Brief requirements**

| The brief asks for | Where | Status |
|---|---|---|
| `plan.md`: question, theory, the result that would prove you wrong | `common/plan.md` (Question, Expectation, What would answer the question) | done; later changes dated in its change log |
| `AGENTS.md`: starter rules, plus a rule after each mistake | `agent/AGENTS.md` (rules 9–12 added after observed mistakes) | done |
| A data description the agent can digest | `common/data/README.md`, `README_auction.md` (copied to `agent/data/README.md`) | done |
| Main analysis run step by step and by the agent alone | round 1, runs 3 and 4 (identical numbers) | done in round 1; all auction runs were by the agent alone (`why_different.md` §9, "What was not tested") |
| A list of the choices the agent made without asking | `results/report/choices_made.md` | done |
| Headline number recomputed without the agent | `analysis/40_auction.py` (auction); `analysis/10–30` (round 1) | done |
| The same question re-run in a fresh session, differences explained | auction run A4 (`why_different.md` §8, `mistakes.md` M03); round 1 runs 3–4 and forecasts 1–2 | done; the other free model (GLM-5.3-Flash Free) was not available, so one model only |
| `mistakes.md` complete | `results/report/mistakes.md` | done |
| Model and version recorded for every output | section 6 below; `run_meta.json` in each run folder | done |
| Only approved models; no personal data | section 7 below | done: DeepSeek V4.1 Flash Free only; players anonymised before any model saw the data |
| Plan mode first, then Build | `mistakes.md` R1-P02, P01 | not met in round-1 run 4 and the auction runs (OpenCode started in Build); disclosed |

## 3. Folder map

**The brief's suggested layout, and where each part is here:**

| Brief layout | This project | Why it differs |
|---|---|---|
| `AGENTS.md` at the root | `agent/AGENTS.md` | the agent works in a sandbox copy of `agent/` and sees nothing else, so it cannot reach my results (added after R1-M04) |
| `plan.md` at the root | `common/plan.md` (round 1: `common/plan_round1.md`) | two plans, one per round |
| `data/raw/`, `data/derived/` | `common/data/raw/`, `common/data/derived/` | same, one level down; the agent gets its own prepared copy in `agent/data/` |
| `src/`, scripts numbered in run order | `common/scripts/` (00–01), `analysis/` (10–42) | my code kept apart from the agent's code, which stays in each run folder under `results/agent/` |
| `results/` | `results/` | same |
| `mistakes.md` at the root | `results/report/mistakes.md` | kept with the other reports |

```
├── README.md          this file
├── common/            SHARED BASE
│   ├── plan.md        the plan of the auction test (read first); plan_round1.md: round 1
│   ├── config.toml    every fixed choice: seasons, minimum games, tiers, seed, models
│   ├── valuation_schema.json / schema.json / forecast_schema.json   output formats: auction, round-1 analysis, round-1 forecast
│   ├── task_auction_template.md / task_template.md / task_forecast_template.md   the agent's tasks
│   ├── brief/         the course brief
│   ├── data/          raw/ (as downloaded, never edited, not committed), derived/ (clean.csv, id_map.csv, not committed),
│   │                  README.md (data dictionary), download_manifest.json, cleaning_log.json
│   └── scripts/       00_download.py, 01_clean.py, sync_agent.py, open_agent.sh, lib/
├── agent/             AI AGENT SIDE: copied into a sandbox outside the project before every session
│   ├── AGENTS.md      the agent's standing rules (12; rules 9–12 added after observed mistakes)
│   ├── task.md        the task of the next session (written by sync_agent.py)
│   ├── data/          auction: history.csv + auction.csv + README (not committed); round 1: clean data or README only
│   ├── workspace/     where the agent writes code and its output
│   └── opencode.json  OpenCode permissions: no outside paths, no web, shell deny rules
├── analysis/          SCORED WITHOUT THE AGENT: 40_auction.py (squads, verdict), 41_paired.py (paired checks, power, replication), 42_choices.py (the agent's choices); round 1: 10_panel.py → 20_models.py → 30_export.py, 90_crosscheck.py
├── results/
│   ├── agent/         one folder per agent run (output, transcript, the instructions it had, run_meta.json)
│   ├── auction/       the auction test: squads, real points, accuracy, bets, random squads, verdict
│   ├── analysis/      round 1: the real result (findings.json, tables, figures)
│   ├── comparison/    round 1: compare.py, check_claims.py and their outputs
│   └── report/        mistakes.md, why_different.md, observations.md, presentation.md, choices_made.md (generated)
├── archive/churn/     the previous project (telecom churn), unchanged
├── logs/              collect logs (JSONL, not committed)
└── webapp/            REACT RESULTS VIEWER (read-only; never computes anything)
```

**Isolation:** the agent sees only its rules, its task, the anonymised data (analysis sessions) and its workspace, never the real result. `common/scripts/open_agent.sh` copies `agent/` to `/private/tmp/opencode_sandbox/agent`, runs OpenCode there, and copies the workspace back on exit; `agent/opencode.json` denies outside paths, web fetching and shell commands that point outside the sandbox. This was tightened after a forecast run listed the project root (mistake R1-M04). Every transcript was scanned afterwards for any path outside the sandbox.

## 4. To only view the results

No Python needed. Install [Node.js](https://nodejs.org) (≥ 18), then:

```bash
cd webapp
npm install
npm run dev        # open the printed http://localhost address
```

The results are already committed as aggregates in `webapp/public/data/`.

## 5. To re-run everything

**Prerequisites:** [uv](https://docs.astral.sh/uv/), Node.js, [OpenCode](https://opencode.ai/download) (free models need no account or key).

**Run, from the project root, in this order:**

```bash
uv sync                                                    # Python environment

uv run python common/scripts/00_download.py                # 1. fantacalcio.it exports via pinned mirror, hashed, cross-checked
uv run python common/scripts/01_clean.py                   # 2. player-season panel, anonymised -> clean.csv

# 3. auction test: one fresh agent session per season (agent end to end; Plan, then Build)
uv run python common/scripts/sync_agent.py prepare --variant auction --season 2023_24
sh common/scripts/open_agent.sh   # /models -> DeepSeek V4.1 Flash Free; "Do the task in task.md."
                                  # at the end: /export -> workspace/session.md, then quit OpenCode
uv run python common/scripts/sync_agent.py collect --variant auction --season 2023_24 --model "DeepSeek V4.1 Flash Free"
#    repeat for 2024_25 and 2025_26
uv run python analysis/40_auction.py                       # squads, real points, verdict (first run per season is scored)
uv run python analysis/41_paired.py                        # checks after scoring: contested players, per player, power, replication
uv run python analysis/42_choices.py                       # the choices each run made without asking -> results/report/choices_made.md

# Round 1 (appendix): the real result, recomputed without the agent
uv run python analysis/10_panel.py
uv run python analysis/20_models.py
uv run python analysis/30_export.py
uv run python analysis/90_crosscheck.py                    # second route, must pass

# Round 1: forecast sessions first (no data), one fresh session each
uv run python common/scripts/sync_agent.py prepare --variant forecast --season 2025_26
sh common/scripts/open_agent.sh   # /models -> DeepSeek V4.1 Flash Free; Plan mode; "Do the task in task.md."
                                  # at the end: /export -> workspace/session.md, then quit OpenCode
uv run python common/scripts/sync_agent.py collect --variant forecast --season 2025_26 --model "DeepSeek V4.1 Flash Free"
#    repeat with --season 2021_22

# Round 1: analysis sessions (with data)
uv run python common/scripts/sync_agent.py prepare
sh common/scripts/open_agent.sh
uv run python common/scripts/sync_agent.py collect --model "DeepSeek V4.1 Flash Free"

uv run python results/comparison/compare.py                # round 1: compare
uv run python results/comparison/check_claims.py           #    every claim checked on the raw files, no model
uv run python webapp/scripts/export_data.py                # export aggregates for the app
cd webapp && npm install && npm run dev                    # view
```

Any question the agent asks during a session gets the standard reply recorded in `results/report/observations.md`, so no run receives information another run did not.

## 6. Models and versions used

| Run (`results/agent/`) | Model (as shown in OpenCode `/models`) | Date | Session | Notes |
|---|---|---|---|---|
| `run_20261201T150353Z_DeepSeek-V4.1-Flash-Free_forecast_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2025-26 | Plan then Build; asked 3 questions (R1-M03) |
| `run_20261201T153320Z_DeepSeek-V4.1-Flash-Free_forecast_2021_22` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2021-22 | listed the project root (R1-M04); sandbox added after this run |
| `run_20261201T212758Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | workflow: every shell command approved |
| `run_20261201T214848Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | agent end to end; Build only (no Plan) |
| `run_20261201T224601Z_DeepSeek-V4.1-Flash-Free_auction_2023_24` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2023-24 (A1) | agent end to end; Build only; printed raw rows (M01) |
| `run_20261201T225344Z_DeepSeek-V4.1-Flash-Free_auction_2024_25` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2024-25 (A2) | agent end to end; Build only |
| `run_20261201T230251Z_DeepSeek-V4.1-Flash-Free_auction_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2025-26 (A3) | agent end to end; Build only; printed raw rows (M01) |
| `run_20261203T163352Z_DeepSeek-V4.1-Flash-Free_auction_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-03 | auction 2025-26 again (A4, replication) | agent end to end; Build only; not scored in the verdict |

OpenCode 1.19.6. Rows 1–4 are round 1.

## 7. Data and privacy

- **Source:** official fantacalcio.it Excel exports (Statistiche and Quotazioni, Classic game), seasons 2019-20 to 2025-26, downloaded from a public GitHub mirror at a pinned commit because fantacalcio.it serves them only to logged-in users. Every file is hashed in `common/data/download_manifest.json`; the 2024-25 files were cross-checked against a second, independent mirror.
- **Anonymised before any model sees them:** player names and clubs are dropped and each player becomes a random code; the code-to-name map stays in `common/data/derived/`, outside the agent's folder, and is never committed.
- Only the free models approved by the brief touched the data (DeepSeek V4.1 Flash Free inside OpenCode). No API keys are needed; `.env` is gitignored.
- Raw data, the cleaned data, the name map and run logs are not committed; `results/` and the web app hold aggregates only. Every transcript was scanned by script; two auction runs printed a few anonymised raw rows with `head` (M01), none outside the sandbox.
- Not affiliated with fantacalcio.it.
