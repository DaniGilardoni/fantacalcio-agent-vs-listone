# Agent side

An AI agent in OpenCode gets **only** the task and the cleaned data, and produces its own analysis: it writes Python, runs it, and reports its findings.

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
| `opencode.json` | OpenCode settings for this folder: access to paths outside it is denied |

## Run it (from the project root)

```bash
uv run python common/scripts/sync_agent.py prepare            # once, or after the data/task change

sh common/scripts/open_agent.sh   # opens OpenCode in agent/, limited to this folder
#   /models -> GLM-5.3-Flash Free   (or DeepSeek V4.1 Flash Free)
#   Plan mode first. Prompt: "Do the task in task.md."  Switch to Build when the plan is clear.
#   Approve each tool call only if you can say what it does.
#   At the end: /export, save as workspace/session.md. Then quit OpenCode.
uv run python common/scripts/sync_agent.py collect --model "GLM-5.3-Flash Free"
```

Repeat with a fresh session for each run. Each collected run keeps the agent's code, tables, `findings.json`, the transcript, a snapshot of the instructions it had (`_instructions/`) and `run_meta.json` (exact model, time, schema validation).
