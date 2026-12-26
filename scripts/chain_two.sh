#!/bin/bash
# evidence/spike/chains.sh once more for the two variants on the IDoFT list that it left out: with and without the suspect, 5 times each.
# In a container without network, freezegun at 92d61b3 mounted read-only at /p:
#   docker run --rm --network none -v <freezegun>:/p:ro -v "$PWD/scripts:/s:ro" shrug-py312 bash /s/chain_two.sh
cd /p || exit 1
export PYTHONDONTWRITEBYTECODE=1
U=tests/test_utils.py; M=tests/test_datetimes.py::test_min_and_max
run() { python -m pytest -q --timeout 5 -p no:cacheprovider --no-header --tb=no -rf "$@" 2>&1; }
one() { # target, args...
  T=$1; shift; w=0; o=0
  for _ in 1 2 3 4 5; do
    run "$@" | grep -qF "FAILED $T" && w=$((w + 1))
    run "$@" --deselect $U | grep -qF "FAILED $T" && o=$((o + 1))
  done
  echo "$T | with $w/5 | without $o/5 | $*"
}
for v in ImportError TypeError; do
  t="tests/test_errors.py::test_ignore_errors_in_start[$v]"
  one "$t" $U $M "$t"
  one "$t" $U "$t"
done
