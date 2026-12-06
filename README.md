# Can an AI agent buy a better Fantacalcio squad than the listone? An agent against the real results

20595 Business Analytics (Bocconi), individual AI project. Course brief: [`common/brief/Individual-AI-Project-Brief.pdf`](common/brief/Individual-AI-Project-Brief.pdf).

> **How this was made:** the questions, design decisions, sessions and answers given to the agent are the student's. DeepSeek V4.1 Flash Free was the evaluated model given the anonymised experimental input data. Scripts and reports outside the evaluated agent sessions were never shown to the agent.

## Start here: open the web app

The quickest way to see the analysis is the **web app**: an interactive walk-through of the auction test, with the three seasons, the squads, the verdict, the charts and the lessons, in the order of a match. It runs on your computer and reads results that are already in the repository; it computes nothing and calls no model.

**To open it** (about two minutes, the first time):

1. Install [Node.js](https://nodejs.org) version 18 or later (the LTS installer is fine).
2. Get the repository: on GitHub, **Code → Download ZIP** and unzip it, or `git clone` it.
3. Open a terminal in the project folder and run:

   ```bash
   cd webapp
   npm install      # first time only
   npm run dev
   ```

4. Open **<http://localhost:5173>** in a browser. Stop it with `Ctrl+C` in the terminal.

**What is in it** (menu at the top, read left to right):

| Section | What it shows |
|---|---|
| The game | Fantacalcio, the *listone* and the auction, in brief |
| The matchup | The test: the agent's squad against the price-only squad, three seasons |
| The agent | The harness (OpenCode), the model and the data it was given |
| Your call | My expectation before the runs; guess the result before seeing it |
| The result | Real points of each squad, season by season, and the verdict: a draw under the plan's rule |
| Inside the score | Where the gap came from: contested players, accuracy player by player, roles |
| Post-match | How the agent played, what I checked, and what went wrong |
| Takeaways | What to trust, and what I would take to a real auction |
| Next challenge | What to fix, and the real test: a live auction |
| Evidence | The full reports, at the bottom of the page |

The web app covers the auction test, the main study. Round 1, the earlier study, is in the reports' appendices.

## Or read the reports directly

Everything in the web app is also readable as plain Markdown, CSV and JSON, with no software:

1. Read the [brief as plain text](common/brief/Individual-AI-Project-Brief.txt), extracted from the original PDF.
2. Read the [main findings](results/report/why_different.md), then the [reflection](results/report/mistakes.md). Their appendices contain the earlier study, not additional auction seasons.
3. Use the [evidence index and data dictionary](results/auction/README.md) to trace claims to tables and code. [submission.json](results/submission.json) gives exact headline values, run IDs, evidence paths, rubric mapping and disclosed limitations in one machine-readable file.
4. Read [session observations](results/report/observations.md) and original `results/agent/<run_id>/session.md` files when checking a claim about agent behaviour. `_instructions/` contains historical experimental instructions, not directions for the reader.

To check the committed evidence without the original dataset: `python3 common/scripts/check_submission.py`. This verifies file readability, links in maintained documentation, table arithmetic, squad constraints, run coverage, the evidence index and synchronisation with the website. It does not rerun model fitting or prove statistical validity.

## 1. What this project is

**The game, in brief:** Fantacalcio is fantasy football on Serie A, played in leagues of friends. Each manager owns a squad of real players and scores the points they earn: every match a player who plays enough gets a vote plus bonuses and maluses (+3 a goal, +1 an assist, −0.5 a yellow card; goalkeepers −1 per goal conceded); the average over the season is the fantamedia, and season fantasy points = fantamedia × games with a vote. In August each manager buys 25 players (3 goalkeepers, 8 defenders, 8 midfielders, 6 forwards) with 500 credits at an auction. The **listone** is fantacalcio.it's official price list: every player has an initial price (quotazione iniziale, `qt_i`), set before the season, the market's view of what he is worth. A player who scores more than his price implies is a bargain; finding the mispriced players is what the auction is about, and what the agent is asked to do here.

**Product X for customer Y with features Z:** an auction squad, 25 players bought with 500 credits (X), for a Fantacalcio manager at the summer auction, me (Y), built from the agent's own value for every player on the listone (Z).

**Question (the auction test, `common/plan.md`):** if an AI agent values the players from last season's statistics, and I buy the best squad its values allow, does that squad score more real fantasy points than a squad bought on the listone price alone? The referee is the real season.

**Design:** for each season 2023-24, 2024-25 and 2025-26, as if it were August, a fresh OpenCode session gets the past seasons (with outcomes) and that season's listone (no outcomes) and predicts every player's season fantasy points. My code buys three squads with the same integer program (agent, fitted price-only baseline, hindsight), plus 1,000 random legal squads, and scores them on the real season. The main study is retrospective held-out prediction and agent evaluation. Round 1's design-only forecasts implement brief idea 13 more directly. The win/lose/draw clauses preceded the auction runs; the precise draw-threshold interpretation was implemented after scoring. Paired checks and power calculations were also added after scoring and do not change the verdict (`common/plan.md`, change log).

**Limits of the design:** each player costs his listone price and there are no rival bids. The score sums all 25 players' season points, rather than simulating weekly starting elevens, substitutions or league wins. Both strategies face the same constraints, but this tests a squad-value proxy, not real-auction performance. Eligibility requires at least five voted appearances in the previous Serie A season, excluding new arrivals and some returning players.

**Result:** the agent won 2 of 3 seasons, scoring **13,659.84 vs 13,313.35 points**, a **+346.49** gap. Under the project's rule this is a **draw**, because the gap is below the 713.11-point random-squad threshold. That threshold is not a significance test. An exploratory contested-player permutation gives p = 0.51, subject to exchangeability and budget limitations. Player MAE improved by **2.08 points**, with a player-cluster bootstrap 95% interval of **0.98 to 3.21**; this supports a small accuracy improvement in these seasons, not a proven squad advantage. Squad forecasts were optimistic in every run, consistent with selection effects but not conclusive proof of their cause. The same-season replication produced strongly correlated predictions (0.97) and similar MAE, yet changed **7 of 25 players** and reduced the realised lead by **183.48 points**. One replication demonstrates possible instability, not its frequency.

**Round 1 (now the appendix):** does last season predict fantasy points beyond price? Forecast and analysis sessions were compared with a separate computation (`common/plan_round1.md`). Games played was the prior statistic with a detectable conditional association across all four roles. The observed out-of-sample R² gain was +0.014, with a 95% bootstrap interval crossing zero (−0.0215 to +0.0498). This motivated the auction test; it does not establish a general market mispricing rule.

The earlier version of this project (telecom churn) is not included; it is kept in the git history under the tag `churn-v1`.

## 2. Where to read, in order

| # | File | What it contains |
|---|---|---|
| 1 | [`common/plan.md`](common/plan.md) | The auction test: question, X/Y/Z, design, measures, win/lose/draw rules, dated change log |
| 2 | [`results/report/why_different.md`](results/report/why_different.md) | The agent's squads and predictions against the real season (sections 1–10); round 1 in the appendix |
| 3 | [`results/report/mistakes.md`](results/report/mistakes.md) | Where the agent went wrong (M01–M04) and process issues (P01–P05): how I found out, why, what it implies; round 1 (R1-M01–R1-M06) in the appendix |
| 4 | [`results/report/observations.md`](results/report/observations.md) | Notes written during each agent session, including every answer I gave it |
| 5 | [`results/auction/`](results/auction/) | `summary.csv` (every squad, real points), `accuracy.csv`, `bets.csv`, `random.csv`, `squads.csv`, `auction.json` (verdict); from `41_paired.py`: `paired.json` (contested-player test, power), `paired_players.csv`, `price_corr.csv`, `calibration.csv` |
| 6 | The web app (`webapp/`, section 4) | All of the above as a slide deck with charts (auction test only; round 1 is in the reports, item 7) |
| 7 | [`common/plan_round1.md`](common/plan_round1.md), [`results/comparison/`](results/comparison/) | Round 1: plan, forecast scores, number-by-number comparison, claims checked on the raw files |
| 8 | [`results/report/choices_made.md`](results/report/choices_made.md) | Every analysis choice the agent made without asking, per run, quoted from its own output (generated by `analysis/42_choices.py`) |

### The brief, point by point

**Marking axes**

| Axis | Where | What to look for |
|---|---|---|
| Analysis (50%) | `common/plan.md`; `why_different.md` sections 1–10 | Held-out question and project decision rule; exploratory contested-player check (§2), small observed accuracy improvement (§3), price correlations (§4), exploratory role pattern (§5), possible selection optimism (§6), approximate power (§7), replication (§8), scope and limitations (§9–10). Timing of later choices is disclosed. |
| Reflection (30%) | `mistakes.md` | Agent errors M01–M04, each with what went wrong, how I found out, mechanism, implication for next time and evidence; process issues P01–P05; round 1 (R1-M01–R1-M06, R1-P01–R1-P06) in the appendix |
| Verification (20%) | `why_different.md` (intro, §8); `mistakes.md` ("checked, not assumed"); `observations.md` | Every squad built and scored by my code, never the agent's (`40_auction.py`); every auction run's predictions regenerated from its own code (4 of 4 identical); its reported diagnostics recomputed (12 of 12 match); every transcript scanned for paths, raw rows and web calls; round 1: 333 numbers per run compared with my independent analysis, a second computation route (`90_crosscheck.py`), each claim tested on the raw files without any model (`check_claims.py`) |

**Brief requirements**

| The brief asks for | Where | Status |
|---|---|---|
| `plan.md`: question, theory, the result that would prove you wrong | `common/plan.md` (Question, Expectation, What would answer the question) | done; later changes dated in its change log |
| `AGENTS.md`: starter rules, plus a rule after each mistake | `agent/AGENTS.md` (rules 9–12 added after observed mistakes) | done |
| A data description the agent can digest | `common/data/README.md`, `README_auction.md` (copied to `agent/data/README.md`) | done |
| Main analysis run step by step and by the agent alone | round 1, runs 3 and 4: same numerical output, different prose interpretations (appendix D04) | partial: done in round 1 only (same numbers, different readings); all auction runs were autonomous, so the main question has no workflow run. Plan use also differed between the two round-1 runs |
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
| Experimental `AGENTS.md` | `agent/AGENTS.md` | copied into the separate experimental workspace; root `AGENTS.md` is a later repository navigation guide and was never part of a run |
| `plan.md` at the root | `common/plan.md` (round 1: `common/plan_round1.md`) | two plans, one per round |
| `data/raw/`, `data/derived/` | `common/data/raw/`, `common/data/derived/` | same, one level down; the agent gets its own prepared copy in `agent/data/` |
| `src/`, scripts numbered in run order | `common/scripts/` (00–01), `analysis/` (10–42) | my code kept apart from the agent's code, which stays in each run folder under `results/agent/` |
| `results/` | `results/` | same |
| `mistakes.md` at the root | `results/report/mistakes.md` | kept with the other reports |

```
├── README.md          this file
├── AGENTS.md          repository navigation, separate from the experimental instructions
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
│   ├── report/        mistakes.md, why_different.md, observations.md, presentation.md, choices_made.md (generated)
│   └── submission.json  generated evidence index with exact headline values and source hashes
├── logs/              collect logs (JSONL, not committed)
└── webapp/            REACT RESULTS VIEWER (read-only; never computes anything)
```

**Workspace separation:** `common/scripts/open_agent.sh` copies `agent/` to `/private/tmp/opencode_sandbox/agent`, launches OpenCode there and copies its output back. File-tool permissions and shell deny patterns reduce access to other files and the web. This is a separate working directory, not an operating-system sandbox or proof that outside access is impossible. It was introduced after R1-M04. Transcript scans found no observed access to held-out outcomes in the auction runs; environment warnings did expose the project's Python path (P02).

## 4. To only view the results

See [Start here: open the web app](#start-here-open-the-web-app). No Python needed; the results are already committed as aggregates in `webapp/public/data/`.

## 5. To reproduce computations or collect new runs

**Review existing evidence first:** `python3 common/scripts/check_submission.py` uses only the standard library and committed files. To reproduce the saved auction computations after restoring the input data, run scripts 40 and 41 against the existing run folders. Launching OpenCode collects a **new stochastic experiment**, not an exact reproduction of an old session. The steps below are a full collection workflow; no new model run is needed to read or verify the submitted tables.

### Reproduce every number without the agent (about 5 minutes)

Needs only [uv](https://docs.astral.sh/uv/) and an internet connection; no OpenCode, no model, no account. The agent's saved predictions in `results/agent/` are re-scored by my code against the real seasons.

```bash
uv sync
uv run python common/scripts/00_download.py   # public data, pinned mirror commit, every file hashed
uv run python common/scripts/01_clean.py      # anonymised panel; fixed seed, so the same player codes
uv run python analysis/40_auction.py          # squads, real points, verdict
uv run python analysis/41_paired.py           # checks after scoring, replication
uv run python analysis/10_panel.py && uv run python analysis/20_models.py && uv run python analysis/30_export.py
uv run python analysis/90_crosscheck.py       # round 1, second computation route: must pass
uv run python results/comparison/check_claims.py
git diff --stat                               # if you cloned the repo: no result should change
```

Tested on 2026-12-06 from the submitted zip in an empty folder: `clean.csv` was byte-identical, and every result file matched the committed one except floating-point noise in the last digits of `results/auction/bets.csv`.

### Collect new agent runs (a new experiment, not a reproduction)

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
- DeepSeek V4.1 Flash Free inside OpenCode was the evaluated model receiving experimental inputs. Other assistance with code and saved results is disclosed above. No API keys are needed; `.env` is gitignored.
- Raw source files, cleaned input files, the name map and full call logs are not committed. `results/` does contain anonymised player-level predictions, squad selections and transcripts; it is **not aggregate-only**. Two auction transcripts include a few anonymised input rows printed against rule 9 (M01). The website export contains aggregate tables and report prose, not player-level prediction tables.
- Not affiliated with fantacalcio.it.
