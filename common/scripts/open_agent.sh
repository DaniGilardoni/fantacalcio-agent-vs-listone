#!/bin/sh
# Open OpenCode sandboxed in agent/.
#
# OpenCode treats the whole git repository as its workspace, not only the folder it is opened in.
# The project root is a git repo, so opening OpenCode in agent/ would still let the agent read
# analysis/ and results/. GIT_CEILING_DIRECTORIES stops git discovery at agent/, so OpenCode's
# workspace is agent/ only; agent/opencode.json additionally denies any path outside it.
#
# Usage, from anywhere:  sh common/scripts/open_agent.sh
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT/agent" || exit 1
GIT_CEILING_DIRECTORIES="$ROOT" exec opencode "$@"
