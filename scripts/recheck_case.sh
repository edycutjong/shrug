#!/bin/bash
# Does a proven cause still hold in the project it came from? No key, no Meko.
#   recheck_case.sh <case file> <git address of the project> [commit]        default: the newest commit of its main branch
# Exit 0: it still holds. Exit 5: it no longer holds, so a maintainer should withdraw it (`shrug retire <case>`).
# Anything else: no verdict, and nothing is said about the cause.
# The withdrawal is never automatic: this only says when it is due.
set -euo pipefail
case_file=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
number=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["number"])' "$case_file")
work=$(mktemp -d "${SHRUG_TMP:-${TMPDIR:-/tmp}}/shrug-recheck.XXXXXX"); trap 'rm -rf "$work"' EXIT
git clone -q "$2" "$work/project"; cd "$work/project"
mkdir -p .shrug/cases; cp "$case_file" ".shrug/cases/case-$number.json"
shrug recheck "$number" ${3:+--on "$3"}
