#!/bin/bash
# in container: for each of the 14 tests: with / without the suspect, 5 times each
cd /p; export PYTHONDONTWRITEBYTECODE=1
U=tests/test_utils.py; M=tests/test_datetimes.py::test_min_and_max
run(){ python -m pytest -q --timeout 5 -p no:cacheprovider --no-header --tb=no -rf "$@" 2>&1; }
one(){ # target, args...
  T=$1; shift; w=0; o=0; d=0
  for i in 1 2 3 4 5; do run "$@" | grep -q "^FAILED $T\b" && w=$((w+1)); run "$@" --deselect $U | grep -q "^FAILED $T\b" && o=$((o+1)); done
  echo "$T | with $w/5 | without $o/5 | $*"
}
C=tests/test_class_import.py; D=tests/test_datetimes.py
one $M $U $M
one $C::test_import_after_start $U $C::test_import_after_start
for t in $C::test_can_ignore_email_module $C::test_fake_uses_real_when_ignored $D::test_context_manager $D::test_nested_context_manager $D::test_nested_context_manager_with_tz_offsets $D::test_simple_api $D::test_time_localtime $D::test_time_ns tests/test_uuid.py::test_uuid1_future tests/test_warnings.py::test_ignore_warnings_in_start tests/test_warnings.py::test_ignore_warnings_in_stop; do one $t $U $M $t; one $t $U $t; done
P=tests/test_uuid.py::test_uuid1_past; F=tests/test_uuid.py::test_uuid1_future
one $P $U $M $F $P; one $P $U $M $P
