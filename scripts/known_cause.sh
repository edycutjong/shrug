#!/bin/bash
# One agent, a small ticket, and a test suite in an order that fails for a reason the team has met before.
#   known_cause.sh <session> <claude|cursor> <model> <on|off> <seed of the order>      on, off: with or without Meko
# Needs SHRUG_PROJECT_DIR (a clone of the project) and, with Meko, SHRUG_DATAPACK.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
export SHRUG_WORK=${SHRUG_WORK:-$HOME/.cache/shrug/sessions} SHRUG_MEKO_LOG=$here/evidence/meko-calls.jsonl
export PATH=$here/.venv/bin:$PATH SHRUG_ASK=0 SHRUG_SEED=$5 AGENT_RULE=$here/integrations/agent-rule.md AGENT_MEKO=1
[ "$4" = on ] || export AGENT_MEKO=0 SHRUG_MEKO=off
mkdir -p "$SHRUG_WORK/facts"
"$here/scripts/agent_session.sh" "$1" "$2" "$3" "$SHRUG_PROJECT_DIR" "${BASE:-92d61b3}" "$here/data/tickets/known-cause.txt"
"$here/scripts/session_facts.py" "$SHRUG_WORK/$1" > "$SHRUG_WORK/facts/$1.facts.json"
