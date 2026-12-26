#!/bin/bash
# Runs a test command in a container without network. Shrug puts it in front of every test command:
#   export SHRUG_RUNNER=/path/to/container-runner.sh SHRUG_IMAGE=<image with the project's test requirements>
# The project is copied into the container, so tests can't change your files. Only the folder with Shrug's
# result file is shared. None of your variables goes in, but a .env file in the project does.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
io=$(dirname "$SHRUG_RESULTS")
args=(--rm --label shrug --network none
  -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/shrug -e PYTEST_PLUGINS=shrug.plugin
  -e "SHRUG_RESULTS=/io/$(basename "$SHRUG_RESULTS")"
  -v "$PWD:/src:ro" -v "$io:/io" -v "$here/src:/shrug:ro")
[ -n "${SHRUG_REPLAY:-}" ] && args+=(-e "SHRUG_REPLAY=/io/$(basename "$SHRUG_REPLAY")")
# Set by `shrug run --shuffle`, and may be empty: what PYTEST_ADDOPTS was before, for the plugin to hand back.
[ -n "${SHRUG_ADDOPTS_WAS+set}" ] && args+=(-e "SHRUG_ADDOPTS_WAS=$SHRUG_ADDOPTS_WAS")
for name in PYTEST_ADDOPTS PYTHONHASHSEED TZ FAKETIME; do
  [ -n "${!name:-}" ] && args+=(-e "$name=${!name}")
done
exec docker ${SHRUG_DOCKER:-} run "${args[@]}" "$SHRUG_IMAGE" \
  sh -c 'rm -rf /p && mkdir /p && cd /src && tar cf - --exclude=./.git --exclude=./.shrug . | tar xf - -C /p && cd /p && exec "$@"' sh "$@"
