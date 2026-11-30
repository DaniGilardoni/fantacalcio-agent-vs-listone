# Churn diagnosis: an AI agent vs my own analysis

20595 Business Analytics (Bocconi), individual AI project. Course brief: [`common/brief/Individual-AI-Project-Brief.pdf`](common/brief/Individual-AI-Project-Brief.pdf).

## 1. What this project is

**Question:** among telecom customers who look low-risk (long tenure), which *combinations* of services are associated with a churn rate clearly above that group's baseline, even though each service on its own is not? Observational data, so the results are associations, not causes.
**Product X for customer Y with features Z:** a churn diagnosis report (X) for the telco's retention manager, who has budget for one campaign (Y), showing service combinations with unusually high churn among low-risk customers (Z).
**Design:** two sides answer the same question on the same cleaned data. An AI agent in OpenCode gets only the task and the data, in several fresh sessions and with both free models; I write my own analysis independently. Both write the same JSON format, a comparison lines them up, and a report explains every difference and every agent mistake.

## 2. Where to read, in order

| # | File | What it contains |
|---|---|---|
| 1 | [`common/plan.md`](common/plan.md) | Question, X/Y/Z, low-risk definition, theory, test, what would prove me wrong |
| 2 | [`results/report/why_different.md`](results/report/why_different.md) | Each difference between the agent and me, explained |
| 3 | [`results/report/mistakes.md`](results/report/mistakes.md) | Where the agent went wrong, how I found out, why, what it implies |
| 4 | [`results/comparison/comparison.csv`](results/comparison/comparison.csv) | Combination-by-combination comparison of both sides (with `small_cell` flag) |
| 5 | The web app (`webapp/`, section 4) | All of the above, browsable, with charts |

## 3. Folder map

```
├── README.md          this file
├── common/            SHARED BASE: plan, config, output schema, brief, data, cleaning scripts
│   ├── plan.md        the plan (read first)
│   ├── config.toml    every fixed choice: tenure cutoff, min cell size, seed, model names
│   ├── schema.json    the findings format both sides must output
│   ├── task_template.md  the agent's task text, filled into agent/task.md by common/scripts/sync_agent.py
│   ├── brief/         the course brief
│   ├── data/          raw/ (as downloaded, never edited), derived/ (clean.csv), README.md (data dictionary)
│   └── scripts/       00_download.py, 01_clean.py, sync_agent.py (fill agent/, collect runs), open_agent.sh, lib/
├── agent/             AI AGENT SIDE: OpenCode is opened here; it sees only this folder
│   ├── AGENTS.md      the agent's standing rules
│   ├── task.md        the exact task (same text for every session)
│   ├── data/          copy of the clean data + data README
│   ├── workspace/     where the OpenCode agent writes code and findings.json
│   └── opencode.json  OpenCode settings: no access outside agent/
├── analysis/          MY ANALYSIS SIDE: 10_low_risk_group.py → 20_combinations.py → 30_export.py
├── results/           SHARED RESULTS
│   ├── agent/         one folder per agent run: run_<timestamp>_<model>/
│   ├── analysis/      my findings.json, tables, figures
│   ├── comparison/    compare.py → comparison.csv / .json, run_variation.csv
│   └── report/        mistakes.md, why_different.md
├── logs/              run logs (JSONL, one per run; not committed)
└── webapp/            REACT RESULTS VIEWER (read-only; never computes anything)
```

**Isolation:** the agent can see only its rules, its task, the cleaned data and its own workspace, never my analysis code or my results. Opening OpenCode in `agent/` is not enough on its own: OpenCode treats the whole git repository as its workspace. So it is started through `common/scripts/open_agent.sh`, which stops git discovery at `agent/`, and `agent/opencode.json` denies access to any path outside the folder.

## 4. To only view the results

No Python needed. Install [Node.js](https://nodejs.org) (≥ 18), then:

```bash
cd webapp
npm install
npm run dev        # open the printed http://localhost address
```

The results are already committed as aggregates in `webapp/public/data/`.

## 5. To re-run everything

**Prerequisites:** [uv](https://docs.astral.sh/uv/), Node.js, [OpenCode](https://opencode.ai/download) (free models need no account or key); optionally [Ollama](https://ollama.com) (`ollama pull gpt-oss:20b`) as a local fallback model inside OpenCode.

**Configure:** every fixed choice is in `common/config.toml`. Scripts refuse to run while a value they need is still `TODO`.

**Run, from the project root, in this order:**

```bash
uv sync                                                    # Python environment

uv run python common/scripts/00_download.py                # 1. download raw CSV (Hugging Face)
uv run python common/scripts/01_clean.py                   # 2. drop customerID, fix types -> clean.csv
uv run python common/scripts/sync_agent.py prepare                        # 3. fill agent/ with clean data + task

# 4. agent in OpenCode: one fresh session per run, repeat for each run / model
sh common/scripts/open_agent.sh   # OpenCode sandboxed in agent/; /models -> GLM-5.3-Flash Free; "Do the task in task.md."
                                  # at the end: /export -> workspace/session.md, then quit
uv run python common/scripts/sync_agent.py collect --model "GLM-5.3-Flash Free"

# 4b. experiments declared in common/plan.md
#   E1: more fresh sessions on the same task (as step 4), with DeepSeek and GLM
#   E3: the clarified task, then back to the main task
uv run python common/scripts/sync_agent.py prepare --variant clarified
sh common/scripts/open_agent.sh                                   # fresh session, DeepSeek V4.1 Flash Free
uv run python common/scripts/sync_agent.py collect --model "DeepSeek V4.1 Flash Free" --variant clarified
uv run python common/scripts/sync_agent.py prepare               # restore the main task

uv run python analysis/10_low_risk_group.py                # 5. my analysis
uv run python analysis/20_combinations.py
uv run python analysis/30_export.py

uv run python results/comparison/compare.py                # 6. compare the two sides
uv run python webapp/scripts/export_data.py                # 7. export aggregates for the app
cd webapp && npm install && npm run dev                    # 8. view
```

## 6. Models and versions used

Filled in per OpenCode session (also in each `results/agent/<run>/run_meta.json`).

| Run ID | Model (as shown in OpenCode `/models`) | Date | Task | Notes |
|---|---|---|---|---|
| `run_20261129T124603Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free (GLM-5.3-Flash Free failed twice first) | 2026-11-29 | main | run 1; Build mode |
| `run_20261129T144742Z_DeepSeek-V4.1-Flash-Free` | DeepSeek V4.1 Flash Free | 2026-11-29 | main | E1; Build mode |
| `run_20261129T150129Z_DeepSeek-V4.1-Flash-Free_clarified` | DeepSeek V4.1 Flash Free | 2026-11-29 | clarified | E3 run A; Build mode |
| `run_20261130T170601Z_DeepSeek-V4.1-Flash-Free_clarified` | DeepSeek V4.1 Flash Free | 2026-11-30 | clarified | E3 run B; Build mode |

Not run: GLM-5.3-Flash Free (unavailable or capped on both days); Gemini through Google AI Studio (API calls failed with 503/429, then dropped); GPT-OSS through Ollama (needs 16 GB, laptop has 8 GB).

## 7. Privacy note

- The data are **fictional** (IBM sample data, CC-BY-4.0); `customerID` is dropped in the first cleaning step, before any model sees the data.
- Only the models approved by the course brief touch the data: GLM-5.3-Flash Free and DeepSeek V4.1 Flash Free inside OpenCode, with GPT-OSS run locally through Ollama as fallback.
- No API keys are needed; `.env` is gitignored in case one is ever added.
- Raw data, the cleaned data and run logs are not committed; `results/` and the web app hold aggregates only. The agent transcripts originally contained a few raw rows printed by the agent (mistake M03); they were replaced by a marker before submission.
