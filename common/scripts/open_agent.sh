#!/bin/sh
# Open OpenCode on a sandbox copy of agent/, outside the project.
#
# Why: in the forecast run of 2026-12-01 (season 2021_22) the agent's first shell command listed the
# project root, outside agent/. `external_directory: deny` in opencode.json covers OpenCode's file
# tools, not shell commands. So the agent now runs in a copy of agent/ that has no project folders
# around it, and AGENTS.md rule 12 forbids looking outside the folder. Shell approval behaviour
# comes from agent/opencode.json (currently allow with deny patterns; workflow run 3 used ask).
# This is directory separation, not an operating-system sandbox.
#
# Flow: agent/ -> $SANDBOX (fresh copy) -> OpenCode runs there -> on exit, $SANDBOX/workspace/ is
# copied back into agent/workspace/ for sync_agent.py collect.
#
# Usage, from anywhere:  sh common/scripts/open_agent.sh
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SANDBOX="${AGENT_SANDBOX:-/private/tmp/opencode_sandbox/agent}"

rm -rf "$(dirname "$SANDBOX")"
mkdir -p "$SANDBOX"
cp -R "$ROOT/agent/." "$SANDBOX/"
echo "Sandbox: $SANDBOX (copy of agent/). OpenCode starts there."

trap 'true' INT          # Ctrl+C quits OpenCode but not this script, so the copy-back still runs
cd "$SANDBOX" || exit 1
GIT_CEILING_DIRECTORIES="$(dirname "$SANDBOX")" opencode "$@"

mkdir -p "$ROOT/agent/workspace"
cp -R "$SANDBOX/workspace/." "$ROOT/agent/workspace/"
echo "Copied $SANDBOX/workspace/ back to agent/workspace/:"
ls -A "$ROOT/agent/workspace"
