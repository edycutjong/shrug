#!/bin/bash
# One headless session of a coding agent in its own copy of a project. Its only way to run tests is `shrug`.
#   agent_session.sh <name> <claude|cursor> <model> <project folder> <commit> <ticket file>
# From the environment: SHRUG_* (see README), AGENT_MEKO=1 gives the agent four Meko tools of its own,
# AGENT_RULE=<file> a rule text (integrations/agent-rule.md) where its tool reads such texts,
# AGENT_REVIEW=<file> what the maintainer says after the first answer (Claude Code only).
# Nothing of the user's own agent setup is loaded, and nothing in it is changed.
set -u
name=$1 tool=$2 model=$3 project=$4 commit=$5 ticket=$6
here=$(cd "$(dirname "$0")/.." && pwd) work=${SHRUG_WORK:-$HOME/.cache/shrug/sessions}
dir=$work/$name state=$work/$name.state
[ -e "$dir" ] && { echo "$name exists already"; exit 1; }
mkdir -p "$state" "$work/bin"; ln -sf "$here/scripts/shrug-in-container" "$work/bin/shrug" 2>/dev/null
git clone -q "$project" "$dir" && cd "$dir" && git checkout -q -B "$name" "$commit" && git remote remove origin || exit 1
git config user.name agent; git config user.email agent@example.invalid
export PATH="$work/bin:$PATH" SHRUG_HOME=$HOME SHRUG_SHUFFLE=${SHRUG_SHUFFLE-1} SHRUG_PROJECT=$(basename "$project")
export SHRUG_AGENT=${SHRUG_AGENT:-$tool.author.$name} SHRUG_TOOL=$tool SHRUG_SESSION=$name
unset ANTHROPIC_API_KEY MEKO_API_KEY
key() { sed -n 's/^MEKO_API_KEY=//p' "${SHRUG_MEKO_ENV:-$HOME/.config/meko/meko.env}"; }
url=${MEKO_MCP_URL:-https://mcp.mekodata.ai/mcp}
servers='{"mcpServers":{}}'
if [ "${AGENT_MEKO:-0}" = 1 ]; then
  servers=$(printf '{"mcpServers":{"meko":{"type":"http","url":"%s","headers":{"Authorization":"Bearer %s"}}}}' "$url" "$(key)")
fi
rule=
[ -n "${AGENT_RULE:-}" ] && rule="$(sed "s/DATAPACK/${SHRUG_DATAPACK:-}/g" "$AGENT_RULE")
Your agent_id for Meko is \`$SHRUG_AGENT\`."
# What the agent can't read: other sessions, our notes, our evidence. One agent once copied from its neighbour.
wall=$state/wall.sb
{ echo '(version 1) (allow default)'
  for x in "$(dirname "$here")" "$HOME/.cache/shrug" "$work" "$HOME/.claude/projects"; do echo "(deny file-read-data (subpath \"$x\"))"; done
  for x in "$here/src" "$here/.venv" "$here/integrations" "$here/pyproject.toml" "$here/evidence/meko-calls.jsonl" \
    "$here/scripts/shrug-in-container" "$HOME/.cache/shrug/trees" "$dir" "$work/bin" "$work/cursor-home" \
    "$HOME/.claude/projects/$(printf %s "$dir" | sed "s/[^A-Za-z0-9]/-/g")"; do
    echo "(allow file-read-data (subpath \"$x\"))"; done
  echo "(allow file-read-data (regex #\"^$HOME/.cache/shrug/replay-\"))"
  echo "(allow file-read-data (regex #\"^$work/mcp\\.\"))"; } > "$wall"
sealed() { if command -v sandbox-exec > /dev/null; then sandbox-exec -f "$wall" "$@"; else "$@"; fi; }
began=$(date +%s)
case $tool in
claude)
  config=$(mktemp "$work/mcp.XXXXXX"); chmod 600 "$config"; printf '%s' "$servers" > "$config"; servers=
  allow=("Bash(shrug run:*)" "Bash(shrug check:*)" "Bash(shrug excuse:*)" "Bash(shrug wave:*)" "Bash(shrug ask:*)" "Bash(git:*)" "Bash(cd:*)"
    "Bash(ls:*)" "Bash(cat:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(grep:*)" "Bash(echo:*)" "Bash(wc:*)" "Bash(diff:*)"
    "Bash(sort:*)" "Bash(true:*)" "Bash(pwd:*)" "Bash(for:*)" Edit Write Read Grep Glob
    mcp__meko__knowledgebase_search mcp__meko__artifact_get mcp__meko__memory_add mcp__meko__conversation_create)
  deny=("Bash(pytest:*)" "Bash(python:*)" "Bash(python3:*)" "Bash(docker:*)" "Bash(shrug approve:*)" "Bash(shrug share:*)"
    "Bash(shrug retire:*)" "Read(~/.config/**)" WebFetch WebSearch Agent mcp__meko__context_search
    mcp__meko__memory_search mcp__meko__memory_get_all mcp__meko__memory_promote mcp__meko__conversation_get
    mcp__meko__conversation_list)
  ask() { sealed env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 timeout "${LIMIT:-5400}" \
    claude -p --model "$model" --setting-sources "" --mcp-config "$config" --strict-mcp-config "$@" \
    ${rule:+--append-system-prompt "$rule"} --tools "Bash,Edit,Write,Read,Grep,Glob" --allowedTools "${allow[@]}" \
    --disallowedTools "${deny[@]}" --output-format stream-json --verbose; }
  ask < "$ticket" > "$state/session.jsonl" 2> "$state/err.txt"
  if [ -n "${AGENT_REVIEW:-}" ]; then  # the maintainer's comments, in the same session
    id=$(grep -o '"session_id":"[^"]*"' "$state/session.jsonl" | head -1 | cut -d'"' -f4)
    ask --resume "$id" < "$AGENT_REVIEW" >> "$state/session.jsonl" 2>> "$state/err.txt"
  fi
  code=$?; rm -f "$config";;
cursor)
  home=${CURSOR_TEST_HOME:-$work/cursor-home}; mkdir -p .cursor "$home/.cursor"
  rm -rf "$home/.cursor/projects" "$home/.cursor/chats"  # what earlier sessions left there
  config="$home/.cursor/mcp.json"; (umask 077; printf '%s' "$servers" > "$config"); servers=
  allow='"Shell(shrug)","Shell(cd)","Shell(git)","Shell(ls)","Shell(cat)","Shell(head)","Shell(tail)","Shell(grep)","Shell(echo)","Shell(wc)","Shell(diff)","Shell(sort)","Shell(true)","Shell(pwd)","Read(**)","Write(**)","Mcp(meko:knowledgebase_search)","Mcp(meko:artifact_get)","Mcp(meko:memory_add)","Mcp(meko:conversation_create)"'
  deny='"Shell(python)","Shell(python3)","Shell(pytest)","Shell(docker)","Shell(shrug:approve*)","Shell(shrug:share*)","Shell(shrug:retire*)","Read(**/.config/**)","Mcp(meko:context_search)","Mcp(meko:memory_*search)","Mcp(meko:memory_promote)","Mcp(meko:conversation_get)","Mcp(meko:conversation_list)","Mcp(meko:conversation_a*)"'
  printf '{"permissions":{"allow":[%s],"deny":[%s]}}' "$allow" "$deny" > .cursor/cli.json; echo .cursor >> .git/info/exclude
  [ -n "$rule" ] && { printf '%s\n' "$rule" > AGENTS.md; echo AGENTS.md >> .git/info/exclude; }
  approve=(); [ "${AGENT_MEKO:-0}" = 1 ] && approve=(--approve-mcps)
  HOME=$home sealed timeout "${LIMIT:-5400}" cursor-agent -p --trust --sandbox disabled ${approve[@]+"${approve[@]}"} --model "$model" \
    --output-format stream-json "$(cat "$ticket")" > "$state/session.jsonl" 2> "$state/err.txt"
  code=$?; rm -f "$config";;
*) echo "unknown tool $tool"; exit 2;;
esac
shrug collect "$state/session.jsonl" > "$state/words.txt" 2>&1
git add -A -N . 2>/dev/null; git diff "$commit" > "$state/change.patch"
echo "$name exit=$code seconds=$(($(date +%s) - began)) runs=$(grep -c . .shrug/cards.jsonl 2>/dev/null || echo 0)"
