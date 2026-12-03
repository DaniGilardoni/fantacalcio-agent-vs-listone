# Can an AI agent buy a better Fantacalcio squad than the listone? An agent against the real results

20595 Business Analytics (Bocconi), individual AI project. Course brief: [`common/brief/Individual-AI-Project-Brief.pdf`](common/brief/Individual-AI-Project-Brief.pdf).

> **How this was made:** the scripts and the drafts of the reports were written with the help of Claude (Anthropic), outside the agent sessions. The questions, the design decisions, the agent sessions and the answers I gave the agent are mine. Only DeepSeek V4.1 Flash Free, approved by the brief, saw the data.

## 1. What this project is

**Product X for customer Y with features Z:** an auction squad, 25 players bought with 500 credits (X), for a Fantacalcio manager at the summer auction, me (Y), built from the agent's own value for every player on the listone (Z).

**Question (the auction test, `common/plan.md`):** if an AI agent values the players from last season's statistics, and I buy the best squad its values allow, does that squad score more real fantasy points than a squad bought on the listone price alone? The referee is the real season.

**Design (brief idea 13, "predict before you look", plus "agent vs the real results"):** for each season 2023-24, 2024-25 and 2025-26, as if it were August, a fresh OpenCode session gets the past seasons (with outcomes) and that season's listone (no outcomes) and predicts every player's season fantasy points. My code then buys three squads with the same integer program (agent squad, listone squad from a price-only model, hindsight squad), plus 1,000 random legal squads, and scores them on the real season. The win, lose and draw rules were fixed in the plan before any run; paired checks and a power calculation were added after scoring, as checks that never change the verdict (`analysis/41_paired.py`, plan change log).

**Result:** the agent's squad beat the listone squad in 2 of 3 seasons and by +346 points in total (13,660 vs 13,313), but two random squads usually differ by 713 points over three seasons, so under the plan's rule it is a **draw**. A tighter check on the 74 players the two squads do not share agrees (p = 0.51). Player by player, the agent is slightly but really closer to the real points than the price: 2.1 points per player (p = 0.0002), under 4% of the error. Three seasons could only have detected an edge of about 11% at squad level, so the draw means "no large edge", not "no edge". The agent overrated its own squad every season (the optimiser's curse), and each session designed a different model. A fresh session on 2025-26 (replication, not scored) wrote a different model but gave valuations correlated 0.97 with the first and equally accurate; its squad shared 18 of 25 players and still beat the listone squad.

**Round 1 (now the appendix):** the first question of this project, does last season predict fantasy points beyond the price, answered by forecast and analysis sessions and recomputed without the agent (`common/plan_round1.md`). Its finding (only games played last season is under-priced; last season adds +0.014 of R² out of sample) is the background the auction test was planned on.

The earlier version of this project (telecom churn) is archived in [`archive/churn/`](archive/churn/) and tagged `churn-v1`.

## 2. Where to read, in order

| # | File | What it contains |
|---|---|---|
| 1 | [`common/plan.md`](common/plan.md) | The auction test: question, X/Y/Z, design, measures, win/lose/draw rules, dated change log |
| 2 | [`results/report/why_different.md`](results/report/why_different.md) | The agent's squads and predictions against the real season (sections 1–9); round 1 in the appendix |
| 3 | [`results/report/mistakes.md`](results/report/mistakes.md) | Where the agent went wrong (M07–M09), my own errors (R01–R02) and process issues (P07–P10): how I found out, why, what it implies; round 1 (M01–M06) in the appendix |
| 4 | [`results/report/observations.md`](results/report/observations.md) | Notes written during each agent session, including every answer I gave it |
| 5 | [`results/auction/`](results/auction/) | `summary.csv` (every squad, real points), `accuracy.csv`, `bets.csv`, `random.csv`, `squads.csv`, `auction.json` (verdict); from `41_paired.py`: `paired.json` (contested-player test, power), `paired_players.csv`, `price_corr.csv`, `calibration.csv` |
| 6 | The web app (`webapp/`, section 4) | All of the above as a slide deck with charts; round 1 in its appendix |
| 7 | [`common/plan_round1.md`](common/plan_round1.md), [`results/comparison/`](results/comparison/) | Round 1: plan, forecast scores, number-by-number comparison, claims checked on the raw files |

## 3. Folder map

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
├── analysis/          SCORED WITHOUT THE AGENT: 40_auction.py (squads, verdict), 41_paired.py (paired checks, power); round 1: 10_panel.py → 20_models.py → 30_export.py, 90_crosscheck.py
├── results/
│   ├── agent/         one folder per agent run (output, transcript, the instructions it had, run_meta.json)
│   ├── auction/       the auction test: squads, real points, accuracy, bets, random squads, verdict
│   ├── analysis/      round 1: the real result (findings.json, tables, figures)
│   ├── comparison/    round 1: compare.py, check_claims.py and their outputs
│   └── report/        mistakes.md, why_different.md, observations.md, presentation.md
├── archive/churn/     the previous project (telecom churn), unchanged
├── logs/              collect logs (JSONL, not committed)
└── webapp/            REACT RESULTS VIEWER (read-only; never computes anything)
```

**Isolation:** the agent sees only its rules, its task, the anonymised data (analysis sessions) and its workspace, never the real result. `common/scripts/open_agent.sh` copies `agent/` to `/private/tmp/opencode_sandbox/agent`, runs OpenCode there, and copies the workspace back on exit; `agent/opencode.json` denies outside paths, web fetching and shell commands that point outside the sandbox. This was tightened after a forecast run listed the project root (mistake M04). Every transcript was scanned afterwards for any path outside the sandbox.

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
uv run python analysis/41_paired.py                        # checks after scoring: contested players, per player, power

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
| `run_20261201T150353Z_DeepSeek-V4.1-Flash-Free_forecast_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2025-26 | Plan then Build; asked 3 questions (M03) |
| `run_20261201T153320Z_DeepSeek-V4.1-Flash-Free_forecast_2021_22` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2021-22 | listed the project root (M04); sandbox added after this run |
| `run_20261201T212758Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | workflow: every shell command approved |
| `run_20261201T214848Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | agent end to end; Build only (no Plan) |
| `run_20261201T224601Z_DeepSeek-V4.1-Flash-Free_auction_2023_24` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2023-24 (A1) | agent end to end; Build only; printed raw rows (M07) |
| `run_20261201T225344Z_DeepSeek-V4.1-Flash-Free_auction_2024_25` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2024-25 (A2) | agent end to end; Build only |
| `run_20261201T230251Z_DeepSeek-V4.1-Flash-Free_auction_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-01 | auction 2025-26 (A3) | agent end to end; Build only; printed raw rows (M07) |
| `run_20261203T163352Z_DeepSeek-V4.1-Flash-Free_auction_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-03 | auction 2025-26 again (A4, replication) | agent end to end; Build only; not scored in the verdict |

OpenCode 1.19.6. Rows 1–4 are round 1.

## 7. Data and privacy

- **Source:** official fantacalcio.it Excel exports (Statistiche and Quotazioni, Classic game), seasons 2019-20 to 2025-26, downloaded from a public GitHub mirror at a pinned commit because fantacalcio.it serves them only to logged-in users. Every file is hashed in `common/data/download_manifest.json`; the 2024-25 files were cross-checked against a second, independent mirror.
- **Anonymised before any model sees them:** player names and clubs are dropped and each player becomes a random code; the code-to-name map stays in `common/data/derived/`, outside the agent's folder, and is never committed.
- Only the free models approved by the brief touched the data (DeepSeek V4.1 Flash Free inside OpenCode). No API keys are needed; `.env` is gitignored.
- Raw data, the cleaned data, the name map and run logs are not committed; `results/` and the web app hold aggregates only. Every transcript was scanned by script; two auction runs printed a few anonymised raw rows with `head` (M07), none outside the sandbox.
- Not affiliated with fantacalcio.it.
