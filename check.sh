#!/bin/bash
# Syntax-check every script in maps/ with Python 2 in a container.
# Civ4 embeds Python 2.4 (python24.dll); python:2.7's parser accepts a
# superset of 2.4 syntax, so this catches real syntax errors but could
# let 2.5+/2.7-only constructs through - tools/py24lint.py covers
# those (a rejected map script loads as nothing in the game: no
# custom-option dropdown, bland default map).
set -euo pipefail
cd "$(dirname "$0")"

# Shell lint (host-side, best effort: skips when shellcheck is absent).
if command -v shellcheck >/dev/null 2>&1; then
	shellcheck ./*.sh tools/*.sh
	echo "shellcheck: clean"
else
	echo "shellcheck not found, skipping shell lint" >&2
fi

# Journal section dates cannot be in the future (the date +%F rule,
# enforced - this exact error shipped once).
today=$(date +%F)
future=""
while read -r d; do
	if [ -n "$d" ] && [ "$d" \> "$today" ]; then
		future="$future $d"
	fi
done < <(grep -hoE '^## [0-9]{4}-[0-9]{2}-[0-9]{2}' LOG.md 2>/dev/null | cut -d ' ' -f 2)
if [ -n "$future" ]; then
	echo "check: LOG.md section date(s) in the future:$future (today: $today)" >&2
	exit 1
fi

docker run --rm -i -v "$PWD/maps:/maps:ro,z" -v "$PWD/tools:/tools:ro,z" python:2.7 python2 - <<'EOF'
import glob
import py_compile
import sys

failed = False
for path in sorted(glob.glob('/maps/*.py')):
    try:
        py_compile.compile(path, cfile='/dev/null', doraise=True)
        print('ok  %s' % path)
    except py_compile.PyCompileError as err:
        failed = True
        print(err)

sys.exit(1 if failed else 0)
EOF
docker run --rm -i -v "$PWD/maps:/maps:ro,z" -v "$PWD/tools:/tools:ro,z" python:2.7 python /tools/py24lint.py
echo "check: all map scripts parse"
