#!/bin/bash
# Full invariant matrix for the Isles generator: every size, seed and
# team mix the checker verifies, one verdict. All 13 cases run inside
# a single container - docker spin-up is ~0.4s, which dominated the
# old one-container-per-case loop.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

if ! command -v docker >/dev/null 2>&1; then
	echo "battery: docker not found" >&2
	exit 2
fi

docker run --rm -i -v "$PWD/maps:/maps:ro,z" -v "$PWD/tools:/tools:ro,z" python:2.7 python2 - <<'EOF'
import subprocess
import sys

CASES = [
	("standard", 6, 6, s) for s in range(1, 10)
] + [
	("huge", 18, 18, 1), ("huge", 18, 18, 3),
	("duel", 2, 2, 4), ("tiny", 2, 2, 9), ("large", 12, 6, 5),
]

failed = 0
for size, players, teams, seed in CASES:
	label = "%s seed %d" % (size, seed)
	if teams != players:
		label = "%s %dp/%dt seed %d" % (size, players, teams, seed)
	cmd = ["python", "/tools/preview.py",
		"--size", size, "--players", str(players),
		"--teams", str(teams), "--seed", str(seed),
		"--quiet", "--check"]
	proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT)
	out = proc.communicate()[0]
	if "check: PASS" in out:
		print "ok   %s" % label
	else:
		print "FAIL %s" % label
		for line in out.splitlines():
			if line.startswith("FAIL:") or line.startswith("WARN:"):
				print line
		failed = failed + 1

print "battery: %s (%d cases)" % ("FAIL" if failed else "PASS", len(CASES))
sys.exit(1 if failed else 0)
EOF
