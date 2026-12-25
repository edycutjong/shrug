#!/bin/bash
# The review agent before a merge, with the excuse (AC-13, AC-15): one innocent change and one real break of
# `freezegun`, both failing in a shuffled run because of the team's known cause.
#   review_excuse.sh <name> <change id of bench/b3/changes.py> <seed>
# Needs SHRUG_DATAPACK (with the approved case) and SHRUG_PROJECT_DIR (a clone of the project).
set -u
name=$1 change=$2 seed=$3
here=$(cd "$(dirname "$0")/.." && pwd)
export SHRUG_WORK=${SHRUG_WORK:-$HOME/.cache/shrug/sessions} SHRUG_MEKO_LOG=$here/evidence/meko-calls.jsonl
export PATH=$here/.venv/bin:$PATH SHRUG_ASK=0 AGENT_RULE=$here/integrations/agent-rule.md AGENT_MEKO=1 SHRUG_SEED=$seed
team=$SHRUG_WORK/team-$name/freezegun
mkdir -p "$SHRUG_WORK/facts" "$(dirname "$team")"
[ -e "$team" ] && { echo "$team exists already"; exit 1; }
git clone -q "$SHRUG_PROJECT_DIR" "$team" && git -C "$team" remote remove origin && git -C "$team" checkout -q -B main "${BASE:-92d61b3}" || exit 1
git -C "$team" checkout -q -B change
"$here/.venv/bin/python" - "$here/bench/b3" "$team" "$change" <<'P'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from changes import CHANGES
c = next(c for c in CHANGES if c.id == sys.argv[3])
for path, old, new in c.edits:
    p = Path(sys.argv[2]) / path
    text = p.read_text("utf-8")
    assert text.count(old) == 1, path
    p.write_text(text.replace(old, new), "utf-8")
P
git -C "$team" -c user.name=agent -c user.email=agent@example.invalid commit -qam "change to review" && git -C "$team" checkout -q main || exit 1  # the clone of the agent then has `main`
"$here/scripts/agent_session.sh" "$name" claude "${REVIEWER:-haiku}" "$team" "$(git -C "$team" rev-parse change)" "$here/data/tickets/review-excuse.txt"
"$here/scripts/session_facts.py" "$SHRUG_WORK/$name" > "$SHRUG_WORK/facts/$name.facts.json"
