# Does last season beat the listone? An AI agent against the real results

20595 Business Analytics (Bocconi), individual AI project. Course brief: [`common/brief/Individual-AI-Project-Brief.pdf`](common/brief/Individual-AI-Project-Brief.pdf).

## 1. What this project is

**Product X for customer Y with features Z:** an auction shortlist (X) for a Fantacalcio manager with 500 credits, me (Y), showing which roles and price tiers score more fantasy points than their initial price predicts, and whether last season's statistics add anything the price does not already contain (Z).

**Question:** among Serie A players listed at the start of a season, does last season's performance predict this season's fantasy points beyond the initial price (`Qt.I`)? In which role and price tier do players score more, or fewer, points than the price predicts? Observational data: associations only.

**Design (brief idea 13, "predict before you look", with repeated runs from idea 8):**
1. **Forecast:** fresh OpenCode sessions get the design and the data description, no data and no web, and forecast the results for 2025-26 and 2021-22.
2. **Analysis:** fresh sessions get the anonymised data and an exact specification; one run approved step by step (workflow), one working on its own (agent).
3. **The real result:** the same question answered from the data without the agent (the brief's "headline number recomputed without the agent"), cross-checked by a second route and, claim by claim, by plain averages on the raw files.

The comparison scores the forecasts against the real results, checks the agent's analysis number by number against the real result, tests every concrete claim directly on the data, and tests whether the forecasts look like recall of past seasons.

**Results in one line each:** the price explains about a fifth of a season's points and last season adds +0.014 of R² out of sample (interval includes zero); only games played last season is under-priced; no role × price tier is mispriced after correction. The agent's analysis reproduced the real result on all 288 point estimates in both runs; its forecasts got the direction right and the sizes and predictors wrong; its written interpretation was wrong in one run and right in the other.

The earlier version of this project (telecom churn) is archived in [`archive/churn/`](archive/churn/) and tagged `churn-v1`.

## 2. Where to read, in order

| # | File | What it contains |
|---|---|---|
| 1 | [`common/plan.md`](common/plan.md) | Question, X/Y/Z, definitions, theory, test, what would prove me wrong, agent design, dated change log |
| 2 | [`results/report/why_different.md`](results/report/why_different.md) | How the agent's forecasts, numbers and claims compare with the real results, and why they differ |
| 3 | [`results/report/mistakes.md`](results/report/mistakes.md) | Where the agent went wrong, how I found out, why, what it implies; what went right; process issues |
| 4 | [`results/report/observations.md`](results/report/observations.md) | Notes written during each agent session, including every answer I gave it |
| 5 | [`results/comparison/`](results/comparison/) | `forecast_scores.csv`, `forecast_detail.csv`, `comparison.csv`, `run_variation.csv`, `recall_check.csv`, and `claims_check.csv`: every claim tested directly on the raw files, without any model |
| 6 | The web app (`webapp/`, section 4) | All of the above as a slide deck with charts |

## 3. Folder map

```
├── README.md          this file
├── common/            SHARED BASE
│   ├── plan.md        the plan (read first)
│   ├── config.toml    every fixed choice: seasons, minimum games, tiers, seed, models
│   ├── schema.json / forecast_schema.json   output formats for the analysis and the forecast
│   ├── task_template.md / task_forecast_template.md   the agent's two tasks
│   ├── brief/         the course brief
│   ├── data/          raw/ (as downloaded, never edited, not committed), derived/ (clean.csv, id_map.csv, not committed),
│   │                  README.md (data dictionary), download_manifest.json, cleaning_log.json
│   └── scripts/       00_download.py, 01_clean.py, sync_agent.py, open_agent.sh, lib/
├── agent/             AI AGENT SIDE: copied into a sandbox outside the project before every session
│   ├── AGENTS.md      the agent's standing rules (12; rules 9–12 added after observed mistakes)
│   ├── task.md        the task of the next session (written by sync_agent.py)
│   ├── data/          anonymised clean data + data README (not committed); README only for forecasts
│   ├── workspace/     where the agent writes code and its output
│   └── opencode.json  OpenCode permissions: no outside paths, no web, shell deny rules
├── analysis/          THE REAL RESULT, recomputed without the agent: 10_panel.py → 20_models.py → 30_export.py, 90_crosscheck.py
├── results/
│   ├── agent/         one folder per agent run (output, transcript, the instructions it had, run_meta.json)
│   ├── analysis/      the real result: findings.json, tables, figures
│   ├── comparison/    compare.py and its outputs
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

# 3. the real result, recomputed without the agent
uv run python analysis/10_panel.py
uv run python analysis/20_models.py
uv run python analysis/30_export.py
uv run python analysis/90_crosscheck.py                    # second route, must pass

# 4. agent: forecast sessions first (no data), one fresh session each
uv run python common/scripts/sync_agent.py prepare --variant forecast --season 2025_26
sh common/scripts/open_agent.sh   # /models -> DeepSeek V4.1 Flash Free; Plan mode; "Do the task in task.md."
                                  # at the end: /export -> workspace/session.md, then quit OpenCode
uv run python common/scripts/sync_agent.py collect --variant forecast --season 2025_26 --model "DeepSeek V4.1 Flash Free"
#    repeat with --season 2021_22

# 5. agent: analysis sessions (with data)
uv run python common/scripts/sync_agent.py prepare
sh common/scripts/open_agent.sh
uv run python common/scripts/sync_agent.py collect --model "DeepSeek V4.1 Flash Free"

uv run python results/comparison/compare.py                # 6. compare
uv run python results/comparison/check_claims.py           #    every claim checked on the raw files, no model
uv run python webapp/scripts/export_data.py                # 7. export aggregates for the app
cd webapp && npm install && npm run dev                    # 8. view
```

Any question the agent asks during a session gets the standard reply recorded in `results/report/observations.md`, so no run receives information another run did not.

## 6. Models and versions used

| Run (`results/agent/`) | Model (as shown in OpenCode `/models`) | Date | Session | Notes |
|---|---|---|---|---|
| `run_20261201T150353Z_DeepSeek-V4.1-Flash-Free_forecast_2025_26` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2025-26 | Plan then Build; asked 3 questions (M03) |
| `run_20261201T153320Z_DeepSeek-V4.1-Flash-Free_forecast_2021_22` | DeepSeek V4.1 Flash Free | 2026-12-01 | forecast 2021-22 | listed the project root (M04); sandbox added after this run |
| `run_20261201T212758Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | workflow: every shell command approved |
| `run_20261201T214848Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-12-01 | analysis | agent end to end; Build only (no Plan) |

OpenCode 1.19.6. Not run: GLM-5.3-Flash Free (stopped after four runs, my decision; see `common/plan.md`).

## 7. Data and privacy

- **Source:** official fantacalcio.it Excel exports (Statistiche and Quotazioni, Classic game), seasons 2019-20 to 2025-26, downloaded from a public GitHub mirror at a pinned commit because fantacalcio.it serves them only to logged-in users. Every file is hashed in `common/data/download_manifest.json`; the 2024-25 files were cross-checked against a second, independent mirror.
- **Anonymised before any model sees them:** player names and clubs are dropped and each player becomes a random code; the code-to-name map stays in `common/data/derived/`, outside the agent's folder, and is never committed.
- Only the free models approved by the brief touched the data (DeepSeek V4.1 Flash Free inside OpenCode). No API keys are needed; `.env` is gitignored.
- Raw data, the cleaned data, the name map and run logs are not committed; `results/` and the web app hold aggregates only. No agent run printed raw data rows (checked by script over every transcript).
- Not affiliated with fantacalcio.it.
