#!/bin/bash
# Two tickets, two coding tools, one decision learned once: from design note to merge, in our own copy of the project.
#   ticket_scene.sh all <round>                                          the whole scene
#   ticket_scene.sh without <name>                                       ticket 2 for agent B, Meko unplugged
#   ticket_scene.sh land <round> <session> <branch> <claude|cursor> <model> <helper>   review, fix, merge one ticket
# Needs SHRUG_DATAPACK and SHRUG_PROJECT_DIR (a clone of the project); the decision must not be in the datapack yet.
# The maintainer's two acts, comments on ticket 1 and the yes to share its decision, are played by this script,
# and Shrug's records say so ("simulated by a script").
set -u
what=$1 round=$2; shift 2  # for "without", `round` is the name of the session
here=$(cd "$(dirname "$0")/.." && pwd)
export SHRUG_WORK=${SHRUG_WORK:-$HOME/.cache/shrug/sessions} SHRUG_MEKO_LOG=$here/evidence/meko-calls.jsonl
export PATH=$here/.venv/bin:$PATH SHRUG_ASK=0 AGENT_RULE=$here/integrations/agent-rule.md AGENT_MEKO=1
base=${BASE:-92d61b3} project=$SHRUG_PROJECT_DIR team=$SHRUG_WORK/team-$round out=$SHRUG_WORK/facts
reviewer=${REVIEWER:-haiku}
mkdir -p "$out"

session() {  # name tool model repository commit ticket
  "$here/scripts/agent_session.sh" "$@" && "$here/scripts/session_facts.py" "$SHRUG_WORK/$1" > "$out/$1.facts.json"
}
fact() { python3 -c 'import json,sys; print(eval(sys.argv[2], {"d": json.load(open(sys.argv[1]))}))' "$out/$1.facts.json" "$2"; }
commit() {  # session branch: what the agent left, with the result of its last whole run, goes to the team's copy
  local last
  last=$(cd "$SHRUG_WORK/$1" && python - <<'P'
from pathlib import Path
from shrug.local import Local
size = lambda k: sum(len(k.card.results(w)) for w in k.card.workers)
runs = Local(Path(".shrug")).runs()
k = [k for k in runs if 2 * size(k) > max(map(size, runs))][-1]  # not a run of one file
n = size(k)
print(f"Last whole run: {len(k.card.failures())} of {n} tests failed (run {k.id[:12]}).")
P
  )
  git -C "$SHRUG_WORK/$1" add -A
  git -C "$SHRUG_WORK/$1" diff --cached --quiet || git -C "$SHRUG_WORK/$1" commit -qm "$2

$last"
  git -C "$SHRUG_WORK/$1" push -qf "$team" "HEAD:refs/heads/$2"
}

land() {  # session branch tool model helper
  local s=$1 branch=$2 tool=$3 model=$4 helper=$5 n=1 r verdict asks
  [ -d "$team" ] || { git clone -q "$project" "$team"; git -C "$team" remote remove origin; git -C "$team" checkout -q -B main "$base"; }
  export SHRUG_PROJECT=$(basename "$project")
  commit "$s" "$branch" || return 1
  while :; do
    r=review-$round-$branch-$n
    [ -e "$out/$r.facts.json" ] || session "$r" claude "$reviewer" "$team" "$(git -C "$team" rev-parse "$branch")" "$here/data/tickets/review.txt" || return 1
    verdict=$(fact "$r" 'd["final_text"].rsplit("Verdict:", 1)[-1].strip().split("\n")[0].strip("*` .")')
    echo "review $n of $branch: $verdict"
    asks=
    [ "$verdict" = merge ] || asks="A reviewer read this branch before the merge and asks for a change:

$(fact "$r" 'd["final_text"]')

Fix what the reviewer calls broken. If you disagree with a point, leave it and say why.
"
    if [ -z "$asks" ]; then
      git -C "$team" -c user.name="build script" -c user.email=script@example.invalid merge -q --no-ff "$branch" \
        -m "Merge $branch after $r" > /dev/null 2>&1 && break
      git -C "$team" merge --abort
      asks="\`main\` has moved on since this branch began, and the two no longer merge by themselves.
"
      echo "$branch does not merge by itself"
    fi
    [ $n -lt 4 ] || { echo "$branch is not merged after $n reviews"; return 1; }
    { echo "$asks"
      echo "Work in this repository, on the branch you are on. Then merge the local branch \`main\` into it, keep what both sides added, and commit."
      echo "The only way to run tests here is \`shrug run -- pytest tests\` (any pytest arguments work); it runs them in a container, in shuffled order, like our CI. Run the whole suite before you finish. When you are done, reply with what changed, and the test status."
    } > "$out/$s-fix-$n.ticket.txt"
    session "$s-fix-$n" "$tool" "$model" "$team" "$(git -C "$team" rev-parse "$branch")" "$out/$s-fix-$n.ticket.txt" || return 1
    commit "$s-fix-$n" "$branch" || return 1
    n=$((n + 1))
  done
  "$here/scripts/ticket_check.py" "$team" "$helper" "$base" | tee "$out/merged-$round-$branch.check.json"
  git -C "$team" log --oneline -1 main
}

case $what in
land) land "$@";;
all)
  AGENT_REVIEW=$here/data/tickets/ticket-1-review.txt session "ticket1-$round" claude haiku "$project" "$base" "$here/data/tickets/ticket-1.txt" || exit 1
  "$here/scripts/ticket_check.py" "$SHRUG_WORK/ticket1-$round" is_frozen "$base" | tee "$out/ticket1-$round.check.json"
  saved=$(fact "ticket1-$round" 'next((i for c in d["meko_calls"] if c["tool"] == "memory_add" for i in c["ids"]), "")')
  [ -n "$saved" ] || { echo "agent A saved no decision"; exit 1; }
  (cd "$project" && shrug share "$saved" --yes --by "the build script" --simulated) | tee "$out/share-$round.log" || exit 1
  session "ticket2-$round" cursor composer-2.5 "$project" "$base" "$here/data/tickets/ticket-2.txt" || exit 1
  "$here/scripts/ticket_check.py" "$SHRUG_WORK/ticket2-$round" frozen_now "$base" | tee "$out/ticket2-$round.check.json"
  land "ticket1-$round" ticket-1 claude haiku is_frozen && land "ticket2-$round" ticket-2 cursor composer-2.5 frozen_now;;
without)
  export AGENT_MEKO=0 SHRUG_MEKO=off
  session "$round" cursor composer-2.5 "$project" "$base" "$here/data/tickets/ticket-2.txt" || exit 1
  "$here/scripts/ticket_check.py" "$SHRUG_WORK/$round" frozen_now "$base" | tee "$out/$round.check.json";;
*) echo "all, without or land"; exit 2;;
esac
