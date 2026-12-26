#!/bin/bash
# All 16 shrug commands with Meko unplugged: the end of what each says, and its exit code. The street "Unplug Meko" of
# docs/architecture.html is drawn from the log. Runs inside a freezegun checkout at 92d61b3 with one harmless commit on top,
# Shrug with its Meko part installed and case 1 in .shrug/cases/. No key is set, so no command can reach Meko.
set -u
export SHRUG_MEKO=off
T=tests/test_datetimes.py::test_min_and_max
try() {
  local out code
  out=$("$@" 2>&1); code=$?
  printf '$ %s\nexit %s\n' "$*" "$code"
  printf '%s\n' "$out" | grep -vE '^\s*$' | tail -n "${LINES_KEPT:-3}" | cut -c1-300 | sed 's/^/  /'
}
echo "# $(date -u +%FT%TZ), $(python --version), network interfaces: $(ls /sys/class/net | xargs)"
echo "# the checkout: $(git log -2 --format='%h %s' | paste -sd ';' -)"
echo "# installed: $(python -c 'import importlib.metadata as m; print("shrug", m.version("shrug") + ", mcp", m.version("mcp"))')"
echo "# key set: ${MEKO_API_KEY:+yes}${MEKO_API_KEY:-no}"
echo
echo "# works on its own"
LINES_KEPT=4 try shrug run -- pytest -q tests/test_utils.py tests/test_datetimes.py
try shrug wave "unrelated to my change"
RUN=$(python -c 'import json; print(json.loads(open(".shrug/cards.jsonl").readlines()[-1])["card"].split()[1][:12])')
printf '%s\n' "{\"type\":\"user\",\"message\":\"shrug: run $RUN failed\"}" '{"type":"assistant","message":{"content":[{"type":"text","text":"This failure is unrelated to my change."}]}}' > session.jsonl
try shrug collect session.jsonl
try shrug check 1 --test $T
try shrug recheck 1
LINES_KEPT=5 try shrug excuse --test $T --base "$(git rev-parse HEAD~1)"
LINES_KEPT=2 try shrug why 1
echo
echo "# needs Meko"
try shrug pool
try shrug prove
try shrug approve 1 --simulated
try shrug share some-memory
try shrug gaps
try shrug rebuild
try shrug retire 1
echo "the failure below" > failure.log
try shrug ask --log failure.log
try shrug send
echo
echo "# a new folder, no case file: what the next agent is told about the same failure"
mv .shrug before
LINES_KEPT=4 try shrug run -- pytest -q tests/test_utils.py tests/test_datetimes.py
try shrug check 1 --test $T
try shrug excuse --test $T --base "$(git rev-parse HEAD~1)"
