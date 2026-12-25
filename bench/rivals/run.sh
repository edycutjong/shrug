#!/bin/bash
# The two rival methods on one case, in the case's own image, without network.
#   bench/rivals/run.sh <case> <image> <how many failing tests> [wheel folder for detect-test-pollution]
here=$(cd "$(dirname "$0")/.." && pwd)
name=$1 image=$2 most=$3 wheels=${4:-}
d() { docker ${SHRUG_DOCKER:---context colima} run --rm --label shrug --network none -v "$here:/bench:ro" "$@"; }
# the image keeps the project in /p
d -w /p -e PYTHONDONTWRITEBYTECODE=1 "$image" python /bench/rivals/shorten.py "$name" "$most" | tee "$here/logs/ddmin-$name.log"
if [ -n "$wheels" ]; then
  d -w /p -e PYTHONDONTWRITEBYTECODE=1 -v "$wheels:/wheels:ro" "$image" \
    sh -c 'pip install -q --no-deps --no-index /wheels/*.whl >/dev/null 2>&1; python /bench/rivals/dtp.py "$0" "$1"' "$name" "$most" \
    | tee "$here/logs/dtp-$name.log"
fi
