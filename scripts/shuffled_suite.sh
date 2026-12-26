#!/bin/bash
# Our own test suite in a shuffled file order, under Shrug itself, once for each seed. A random failure in a
# tool about random failures should be found by us first.
# Usage: scripts/shuffled_suite.sh FIRST-SEED LAST-SEED [results.tsv]    (needs `shrug` and pytest on the PATH)
# One line per run: seed, exit code, pytest's last line. Exit 1 if any run failed.
set -u
cd "$(dirname "$0")/.." || exit 1
unset MEKO_API_KEY SHRUG_DATAPACK                 # never send anything from here
export SHRUG_MEKO_ENV="$PWD/.shrug/no-meko.env"   # a file that does not exist
out=${3:-.shrug/shuffled.tsv}
mkdir -p "$(dirname "$out")"
code=0
log=$(mktemp)
for seed in $(seq "$1" "$2"); do
  SHRUG_SEED=$seed shrug run --shuffle -- python -m pytest -p no:cacheprovider >"$log" 2>&1
  c=$?
  printf '%s\t%s\t%s\n' "$seed" "$c" "$(grep -E '(passed|failed).* in [0-9]' "$log" | tail -1)" | tee -a "$out"
  if [ "$c" != 0 ]; then code=1; cat "$log"; fi
done
rm -f "$log"
exit $code
