#!/bin/bash
# The steps of .github/workflows/ci.yml in Linux containers, for when hosted CI is not available. Works on the committed files.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 1
DOCKER=${DOCKER:-docker}
code=0
for v in 3.10 3.12 3.14; do
  if git archive HEAD | $DOCKER run --rm -i --label shrug "ghcr.io/astral-sh/uv:python$v-bookworm" bash -c '
    set -e; mkdir /w; cd /w; tar x; uv sync --locked -q; uv run ruff format --check .; uv run ruff check .; uv run mypy; uv run pytest'
  then echo "== python $v: pass"; else echo "== python $v: FAIL"; code=1; fi
done
if git archive HEAD | $DOCKER run --rm -i --label shrug node:22-bookworm bash -c '
  set -e; mkdir /w; cd /w; tar x; cd web; corepack enable; export COREPACK_ENABLE_DOWNLOAD_PROMPT=0
  pnpm install --frozen-lockfile --silent; pnpm lint; pnpm typecheck; pnpm test; pnpm build'
then echo "== web: pass"; else echo "== web: FAIL"; code=1; fi
exit $code
