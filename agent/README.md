# Agent side

An AI agent in OpenCode gets **only** the task and, in analysis sessions, the cleaned data. Two kinds of session: a *forecast* session (no data file; the agent predicts the results from the design) and an *analysis* session (the agent writes Python, runs it, and reports its findings).

| | |
|---|---|
| Interface | OpenCode, opened **in this folder** |
| Models | GLM-5.3-Flash Free; DeepSeek V4.1 Flash Free; fallback GPT-OSS 20B via Ollama |
| One run | one fresh OpenCode session |

## Isolation

OpenCode's workspace is this folder only. It contains the agent's rules (`AGENTS.md`), the task (`task.md`), a copy of the cleaned data (`data/`) and an empty `workspace/`. Nothing else from the project is placed here. `task.md` states the question and the output format only.

(This README is kept neutral on purpose: the agent can read it.)

## Files

| File | Purpose |
|---|---|
| `AGENTS.md` | Standing rules, loaded by OpenCode at the start of every session |
| `task.md` | Exact task text; filled by a script outside this folder |
| `data/` | `clean.csv` + data README (copied in by a script outside this folder; not committed) |
| `workspace/` | Where the agent writes its code, tables and `findings.json` (cleared after each collect) |
| `opencode.json` | OpenCode settings for this folder: access to paths outside it and web fetching are denied; shell commands run without approval, except those blocked by deny rules (paths outside this folder, downloads, installs) |

## Run it (from the project root)

```bash
# forecast session (no data): one season at a time, fresh session each
uv run python common/scripts/sync_agent.py prepare --variant forecast --season 2025_26
#   ... run OpenCode as below, prompt "Do the task in task.md." ...
uv run python common/scripts/sync_agent.py collect --variant forecast --season 2025_26 --model "DeepSeek V4.1 Flash Free"

# analysis session (with data)
uv run python common/scripts/sync_agent.py prepare

sh common/scripts/open_agent.sh   # opens OpenCode in agent/, limited to this folder
#   /models -> GLM-5.3-Flash Free   (or DeepSeek V4.1 Flash Free)
#   Plan mode first. Prompt: "Do the task in task.md."  Switch to Build when the plan is clear.
#   Approve each tool call only if you can say what it does.
#   At the end: /export, save as workspace/session.md. Then quit OpenCode.
uv run python common/scripts/sync_agent.py collect --model "GLM-5.3-Flash Free"
```

Repeat with a fresh session for each run. Each collected run keeps the agent's code, tables, `findings.json` or `forecast.json`, the transcript, a snapshot of the instructions it had (`_instructions/`) and `run_meta.json` (exact model, time, schema validation).
