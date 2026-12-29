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

# Unit tests first: canned grids for the corridor helpers fail fast,
# before the full generator matrix runs.
proc = subprocess.Popen(["python", "/tools/test_corridors.py"],
	stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
out = proc.communicate()[0]
print out.rstrip()
if "test_corridors: PASS" not in out:
	print "battery: unit tests failed"
	sys.exit(1)

# (script, landmass, size, players, teams, seed, constraint)
# constraint: Corridors only (0 low, 1 medium, 2 high); Isles ignores it.
CASES = [
	("TectonicsPlus", 8, "standard", 6, 6, s, 1) for s in range(1, 10)
] + [
	("TectonicsPlus", 8, "huge", 18, 18, 1, 1),
	("TectonicsPlus", 8, "huge", 18, 18, 3, 1),
	("TectonicsPlus", 8, "duel", 2, 2, 4, 1),
	("TectonicsPlus", 8, "tiny", 2, 2, 9, 1),
	("TectonicsPlus", 8, "large", 12, 6, 5, 1),
] + [
	("TectonicsPlus", 9, "standard", 6, 6, s, 1) for s in range(1, 6)
] + [
	("TectonicsPlus", 9, "huge", 18, 18, 1, 1),
	("TectonicsPlus", 9, "duel", 2, 2, 4, 1),
	("TectonicsPlus", 9, "tiny", 2, 2, 9, 1),
	("TectonicsPlus", 9, "large", 12, 6, 5, 1),
	("TectonicsPlus", 9, "standard", 6, 6, 2, 0),
	("TectonicsPlus", 9, "standard", 6, 6, 4, 2),
]

failed = 0
for script, landmass, size, players, teams, seed, constraint in CASES:
	label = "%s %s seed %d" % (script, size, seed)
	if teams != players:
		label = "%s %s %dp/%dt seed %d" % (script, size, players, teams, seed)
	if landmass == 9 and constraint != 1:
		label += " constraint %d" % constraint
	cmd = ["python", "/tools/preview.py",
		"--script", script, "--landmass", str(landmass),
		"--size", size, "--players", str(players),
		"--teams", str(teams), "--seed", str(seed),
		"--constraint", str(constraint),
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
