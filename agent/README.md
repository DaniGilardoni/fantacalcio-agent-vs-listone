# Agent side

An AI agent in OpenCode receives its rules, task, data description and the input files prepared for that task. There are three variants: *forecast* (design-only prediction, no dataset), *analysis* (fixed statistical analysis of `clean.csv`) and *auction* (predict player values using `history.csv` and `auction.csv`). This is the prospective workspace guide, not the report of any completed run.

| | |
|---|---|
| Interface | OpenCode, launched in a separate copy of this folder by `common/scripts/open_agent.sh` |
| Models | GLM-5.3-Flash Free; DeepSeek V4.1 Flash Free; fallback GPT-OSS 20B via Ollama |
| One run | one fresh OpenCode session |

## Isolation

The launch script copies this folder to a separate working directory. It contains the rules (`AGENTS.md`), task (`task.md`), prepared inputs (`data/`) and output workspace (`workspace/`). Other project folders are not copied. Permissions and shell deny patterns are configured in `opencode.json`; a separate directory is not an operating-system sandbox.

(This README is kept neutral on purpose: the agent can read it.)

## Files

| File | Purpose |
|---|---|
| `AGENTS.md` | Standing rules, loaded by OpenCode at the start of every session |
| `task.md` | Exact task text; filled by a script outside this folder |
| `data/` | Prepared inputs and README: `clean.csv` for analysis; `history.csv` + `auction.csv` for auction; README only for forecast. Inputs are not committed. |
| `workspace/` | Code, tables and the task's output: `findings.json`, `forecast.json` or `valuation.json` |
| `opencode.json` | OpenCode settings for this folder: access to paths outside it and web fetching are denied; shell commands run without approval, except those blocked by deny rules (paths outside this folder, downloads, installs) |

## Run it (from the project root)

```bash
# forecast session (no data): one season at a time, fresh session each
uv run python common/scripts/sync_agent.py prepare --variant forecast --season 2025_26
#   ... run OpenCode as below, prompt "Do the task in task.md." ...
uv run python common/scripts/sync_agent.py collect --variant forecast --season 2025_26 --model "DeepSeek V4.1 Flash Free"

# analysis session (with data)
uv run python common/scripts/sync_agent.py prepare

# alternatively, auction valuation for one target season
uv run python common/scripts/sync_agent.py prepare --variant auction --season 2025_26

sh common/scripts/open_agent.sh   # opens OpenCode in the separate copy of agent/
#   /models -> GLM-5.3-Flash Free   (or DeepSeek V4.1 Flash Free)
#   Plan mode first. Prompt: "Do the task in task.md."  Switch to Build when the plan is clear.
#   In a workflow run, configure shell approval before starting; the current autonomous setup uses allow plus deny patterns.
#   At the end: /export, save as workspace/session.md. Then quit OpenCode.
uv run python common/scripts/sync_agent.py collect --model "GLM-5.3-Flash Free"
# For the auction variant, collect with the same --variant auction --season 2025_26 flags and the actual model name.
```

Repeat with a fresh session for each run. Each collected run keeps the agent's code, tables, `findings.json` or `forecast.json`, the transcript, a snapshot of the instructions it had (`_instructions/`) and `run_meta.json` (exact model, time, schema validation).
