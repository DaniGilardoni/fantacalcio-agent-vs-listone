# Prompt for Claude Code — set up the churn project from scratch (v2)

Paste everything below the line into Claude Code, opened in the new empty project folder that contains the brief PDF.

---

You are setting up the scaffold for my individual project for the course 20595 Business Analytics (Bocconi). The project brief is the PDF in this folder: read it fully before doing anything, because its rules on privacy, allowed models and agent setup are binding. Work step by step: first show me the full file tree and a one-line purpose for each file, wait for my OK, then build it.

The structure must be **clean and easy for a professor to navigate**: a common base, two separate sides (the AI agent and my own analysis), one shared results area, and a results-only web app in React.

## What the project is

- **Dataset:** IBM Telco Customer Churn (fictional telecom company, about 7,000 customers, CC-BY-4.0), from Hugging Face `scikit-learn/churn-prediction`.
- **Framing (product X for customer Y with features Z):**
  - X = a churn diagnosis report
  - Y = the telco's retention manager, who has budget for one campaign
  - Z = which service combinations are associated with unusually high churn among customers who look low-risk
- **Research question (draft):** Among customers who look low-risk (defined by tenure ≥ a cutoff I have not fixed yet), which combinations of services are associated with a churn rate clearly above that group's baseline, even though each service on its own is not? Observational data: associations only, no causal claims.
- **Main expected agent failure:** after slicing a small low-risk group by service combinations, some cells hold only a handful of customers. An agent may report extreme churn rates from tiny cells as real patterns (small-sample outliers, multiple comparisons).
- **Two sides, compared:**
  1. **Agent side:** a plain AI agent gets only the task instructions and the cleaned data, and produces its own analysis: interactively in OpenCode (as the brief requires), and through an API script for repeatable runs.
  2. **Analysis side:** my own analysis code (pandas / statsmodels / scikit-learn). It is also my "headline number recomputed without the agent" check.
- **Results:** both sides write the same JSON schema; a comparison step lines them up; a report explains why they differ.
- **Web app (React):** only shows results to the professor: the data, each side's findings, the differences, and why. It never computes anything.

## Hard constraints (from the brief — do not break these)

1. **You (Claude) must not read the dataset's rows.** The brief allows only certain models to touch the data, and Claude is not one of them. Write code that processes the data, but never open, print, `head`, or sample any data file, and never run scripts that print rows. If you need a fact about the data, ask me to run something and tell you only shapes or column names.
2. Never modify anything in `common/data/raw/`.
3. Approved models only on the agent side: Google AI Studio (Gemini Flash / Flash-Lite, free tier, EU terms) and GPT-OSS through Ollama locally. Inside OpenCode: GLM-5.3-Flash Free or DeepSeek V4.1 Flash Free. No other providers.
4. API keys live only in `.env` at the project root, never in code, logs, or commits. `.env` is gitignored; `.env.example` is committed.
5. Every model call logs the prompt, the output, the exact model name and version, and a timestamp. Fix random seeds everywhere.
6. Drop `customerID` in the first cleaning step, before any model sees the data.
7. **Isolation:** the agent must not be able to see my analysis code or my results. OpenCode is opened **inside `agent/`**, not at the root, so its workspace contains only its instructions and a copy of the cleaned data. Do not put anything from `analysis/` or `results/analysis/` inside `agent/`.

## Folder structure

```
churn-project/
├── README.md                 ← FOR THE PROFESSOR: what to read, in what order, what to configure, how to run
├── .env.example              GEMINI_API_KEY=   OLLAMA_HOST=http://localhost:11434
├── .env                      real key (gitignored)
├── .gitignore
├── pyproject.toml            uv project (one Python environment for everything)
│
├── common/                   ── SHARED BASE ──
│   ├── plan.md               question, X/Y/Z, low-risk definition, theory, test, what would prove me wrong
│   ├── config.toml           tenure cutoff, min cell size, seed, model names
│   ├── schema.json           the JSON schema both sides must output
│   ├── brief/                the course brief PDF (move it here)
│   ├── data/
│   │   ├── raw/              dataset exactly as downloaded; never edited
│   │   ├── derived/          clean.csv and anything else made from raw
│   │   └── README.md         every column: meaning, units, coding
│   └── scripts/
│       ├── 00_download.py    downloads the CSV from Hugging Face into data/raw/
│       ├── 01_clean.py       drops customerID, fixes types, logs every row change
│       └── lib/              shared helpers: config loading, logging, schema validation
│
├── agent/                    ── AI AGENT SIDE (OpenCode is opened HERE) ──
│   ├── README.md             how the agent side works and how to run it
│   ├── AGENTS.md             the agent's standing rules (loaded by OpenCode every session)
│   ├── task.md               the exact task text: same text for OpenCode and API runs
│   ├── data/                 copy of common/data/derived/clean.csv + data README (filled by a sync script)
│   ├── workspace/            where the OpenCode agent writes its code and outputs
│   ├── api_runner/
│   │   ├── run_agent.py      sends task + data to Gemini or Ollama; --model, --n-runs flags
│   │   └── llm_client.py     thin client for both providers; reads .env
│   └── sync.py               (a) copies clean data INTO agent/data/; (b) collects a finished run
│                             FROM agent/workspace/ or api_runner INTO results/agent/run_<timestamp>_<model>/
│
├── analysis/                 ── MY ANALYSIS SIDE ──
│   ├── README.md             method, steps, how to run
│   ├── 10_low_risk_group.py  SKELETON with TODOs (see below)
│   ├── 20_combinations.py    SKELETON with TODOs
│   └── 30_export.py          SKELETON: writes results/analysis/ in common/schema.json format
│
├── results/                  ── SHARED RESULTS ──
│   ├── agent/                one folder per run: run_<timestamp>_<model>/ (findings.json, tables, raw output, log)
│   ├── analysis/             my findings.json + tables + figures
│   ├── comparison/
│   │   ├── compare.py        builds comparison.csv / comparison.json from the two sides
│   │   ├── comparison.csv
│   │   └── run_variation.csv how much agent runs disagree with each other
│   └── report/
│       ├── mistakes.md       where the agent went wrong and how I found out (the brief's required file)
│       └── why_different.md  the explanation of each difference, linked to mistakes.md entries
│
├── logs/                     model-call logs (JSONL), one file per run
│
└── webapp/                   ── REACT RESULTS VIEWER ──
    ├── README.md
    ├── package.json          Vite + React + TypeScript + Recharts + react-markdown
    ├── scripts/export_data.py   copies ONLY aggregate results (JSON/MD, no data rows) into webapp/public/data/
    ├── public/data/          the JSON + markdown the app reads
    └── src/                  the app
```

## File-by-file instructions

**`pyproject.toml`:** uv project. Dependencies: pandas, statsmodels, matplotlib, scikit-learn, python-dotenv, google-genai, requests, huggingface_hub, jsonschema, tomli (if Python < 3.11).

**`common/config.toml`:**
- `tenure_cutoff_months = "TODO"` (I fix this before seeing any churn numbers).
- `min_cell_size = 30` (placeholder, I will confirm it).
- `seed = 42`.
- `[models] gemini_model = "TODO: exact name from AI Studio"`, `ollama_model = "gpt-oss:20b"`.
- Every script must refuse to run while a value it needs is "TODO", with a clear message. The brief warns that free tiers quietly re-route old model names, so the exact name must be logged with every call.

**`common/schema.json`:** one findings format used by both sides: `side`, `run_id`, `model` (null for mine), `low_risk_definition`, `baseline_churn_rate`, `n_low_risk`, `findings[]` (each: `combination` as a list of service=value, `n`, `churn_rate`, `ratio_to_baseline`, `ci_low`, `ci_high`, `p_value` or null, `claimed_significant` bool, `notes`), `choices_made[]` (free text: every analysis choice). `compare.py` and the web app rely on this; validate every findings.json against it.

**`common/data/README.md`:** a template with one row per column. Expected columns (verify against the header only, by asking me): customerID, gender, SeniorCitizen (coded 0/1, unlike the Yes/No columns), Partner, Dependents, tenure (months), PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies, Contract, PaperlessBilling, PaymentMethod, MonthlyCharges, TotalCharges (may be stored as text, with blanks for zero-tenure customers), Churn. Leave the meaning/units column for me to complete.

**`common/scripts/00_download.py`:** use `huggingface_hub` to list the repo files and download the CSV into `common/data/raw/`. Print only the path, row count and column names.

**`common/scripts/01_clean.py`:** drop customerID, convert TotalCharges to numeric. After every filter, drop or conversion that changes rows or values, print and log: rows before, rows after, the reason. Do not silently drop blank TotalCharges rows: count them, log them, and make the handling a config choice. Output `common/data/derived/clean.csv`.

**`agent/AGENTS.md`** (short; loaded every session). The brief's starter rules, adapted to this folder: never modify anything in `data/`; after every filter, merge or drop, print the number of rows and the reason; every number in a write-up comes from a file in `workspace/`, and name the script that made it; follow `task.md`, ask before deviating, and list every analysis choice you make; fix random seeds; no causal claims unless the design supports them, and say "I am not sure" when you are not. Add: read `data/README.md` before touching the data; write the final output as `workspace/findings.json` following the schema given in task.md.

**`agent/task.md`:** the research question, the low-risk definition (with the cutoff written in by `sync.py` from config), the output schema (copied in by `sync.py` from common/schema.json), and "report every analysis choice in choices_made". **Keep it neutral:** do not mention small cells, multiple comparisons, or what I expect to find. (The brief's reading by Alizadeh et al. shows that stating your hopes changes agents' verdicts.)

**`agent/api_runner/run_agent.py`:** sends task.md + data to Gemini or Ollama (`--provider gemini|ollama`). If the CSV is too large for the model's context, send a documented summary instead: make this a flag and record in the output which was used. Ask for JSON in the schema; save the raw response, the parsed findings.json (validated), and the log. `--n-runs N` repeats the identical task to measure run-to-run variation. Output goes through `sync.py` into `results/agent/`.

**`agent/sync.py`:** subcommands `prepare` (copy clean data and data README into agent/data/, fill the cutoff and schema into task.md) and `collect --source opencode|api --model NAME` (copy the run into `results/agent/run_<timestamp>_<model>/`, validate findings.json, then clear `agent/workspace/` for the next fresh run).

**`analysis/*.py`:** **skeletons only.** Docstrings and numbered TODO steps: define the low-risk group from config → baseline churn → each service alone → pairwise combinations → apply min cell size → correction for multiple comparisons → confidence intervals → export to `results/analysis/findings.json` in the schema. Do not write the analysis logic. I write it myself, because it is my independent check of the agent.

**`results/comparison/compare.py`:** loads all agent runs and my findings and builds `comparison.csv` and `comparison.json`: for each combination, which side and which runs flagged it, n, rates, the agent's claim vs mine, and a flag `small_cell` when n < min_cell_size. It also builds `run_variation.csv` (how much agent runs disagree with each other).

**`results/report/mistakes.md`:** a template with one entry format: ID, what went wrong, how I found out (which check, against what), why it happened (the mechanism: context, compaction, ambiguity, default code behaviour, small sample…), implication for relying on the agent next time, evidence (path to file).
**`results/report/why_different.md`:** a template: one section per difference in comparison.csv, linking to mistakes.md IDs.

**`webapp/`** (Vite + React + TypeScript, Recharts for charts, react-markdown for the reports):
- `scripts/export_data.py` copies only findings JSON, comparison JSON/CSV-as-JSON, aggregate data summaries (churn by tenure group, by service, low-risk group size: computed as aggregates, never rows), and the two report markdown files into `public/data/`. Also `common/plan.md`.
- Pages (simple top navigation):
  1. **Overview:** question, X/Y/Z, low-risk definition, dataset size, how to read the app.
  2. **Data:** churn by tenure group and by service; size of the low-risk group.
  3. **Agent:** choose a run; its flagged combinations, its `choices_made`; compare runs side by side.
  4. **My analysis:** the same view for mine.
  5. **Differences:** the comparison table with filters; a scatter of cell size (n) vs claimed churn rate that highlights findings from small cells.
  6. **Why they differ:** renders why_different.md and mistakes.md, with each entry linked to its combination.
- Clean, minimal design. A clear empty-state message on any page whose data doesn't exist yet. It must work as a static build (`npm run build`, then `npm run preview`) with no backend.

**Root `README.md` — for the professor.** Write it so someone who has never seen the project can follow it:
1. **What this project is** (3–4 lines: question, X/Y/Z, the two-sided design).
2. **Where to read, in order:** `common/plan.md` → `results/report/why_different.md` → `results/report/mistakes.md` → `results/comparison/comparison.csv` → the web app. One line on what each contains.
3. **Folder map:** the tree above, one line per folder.
4. **To only view the results:** no API key needed. Install Node, then `cd webapp && npm install && npm run dev`. The results are already committed as aggregates.
5. **To re-run everything:** prerequisites (uv, Node, optionally Ollama and OpenCode); `cp .env.example .env` and paste a Google AI Studio key (link to aistudio.google.com) **or** use Ollama with no key; set the model name in `common/config.toml`; then the exact commands in order (download → clean → sync prepare → agent API run / OpenCode run in agent/ → sync collect → my analysis → compare → export → web app).
6. **Models and versions used:** a table filled in per run.
7. **Privacy note:** fictional data, IDs dropped, only the approved models from the brief, keys never committed.

**`.gitignore`:** `.env`, `common/data/raw/*`, `common/data/derived/*`, `agent/data/*`, `agent/workspace/*` (keep .gitkeep files), `logs/*.jsonl`, `__pycache__`, `.venv`, `webapp/node_modules`, `webapp/dist`. Do **not** ignore `results/` or `webapp/public/data/`: the professor needs them.

## When you finish

1. Run a self-check that touches no data rows: `uv sync` works; scripts are syntactically valid and refuse to run on TODO config values; the web app builds and shows empty states; `.env` is ignored by git; nothing from `analysis/` is reachable from `agent/`.
2. Give me a short list of what I must fill in by hand (cutoff, min cell size, model name, API key, theory in plan.md, my analysis code, data README meanings), and the exact commands to run next, in order.
3. Don't run the download or any data script yourself. I will run them.
