#!/bin/bash
# dk.sh <project-dir> <image> <cmd...> : run in a container, no network, project read-only
S=$(cd "$(dirname "$0")" && pwd); P=$1; I=$2; shift 2
exec docker run --rm --label shrug --network none -v "$S:/s:ro" -v "$PWD/out:/out" -v "$P:/p:ro" -w /p "$I" "$@"
