#!/bin/bash
# Preview a map script without launching the game: runs tools/preview.py
# in the python:2.7 container. Prints the map as ASCII and checks the
# Isles invariants with --check. Same flags as tools/preview.py, e.g.:
#   ./preview.sh --teams 6 --seed 7 --check
set -euo pipefail
cd "$(dirname "$0")"

docker run --rm -i -v "$PWD:/w:z" -w /w python:2.7 \
	python tools/preview.py "$@"
