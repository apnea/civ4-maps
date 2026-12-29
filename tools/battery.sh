#!/bin/bash
# Full invariant matrix for the Isles and FracturedIsles generators:
# every size, seed and team mix the checker verifies, one verdict. All
# cases run inside a single container - docker spin-up is ~0.4s, which
# dominated the old one-container-per-case loop.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

if ! command -v docker >/dev/null 2>&1; then
	echo "battery: docker not found" >&2
	exit 2
fi

docker run --rm -i -v "$PWD/maps:/maps:ro,z" -v "$PWD/tools:/tools:ro,z" python:2.7 python2 - <<'EOF'
import subprocess
import sys

# (script, landmass, size, players, teams, seed)
CASES = [
	("TectonicsIsles", 8, "standard", 6, 6, s) for s in range(1, 10)
] + [
	("TectonicsIsles", 8, "huge", 18, 18, 1),
	("TectonicsIsles", 8, "huge", 18, 18, 3),
	("TectonicsIsles", 8, "duel", 2, 2, 4),
	("TectonicsIsles", 8, "tiny", 2, 2, 9),
	("TectonicsIsles", 8, "large", 12, 6, 5),
] + [
	("FracturedIsles", 9, "standard", 6, 6, s) for s in range(1, 10)
] + [
	("FracturedIsles", 9, "huge", 18, 18, 1),
	("FracturedIsles", 9, "huge", 18, 18, 3),
	("FracturedIsles", 9, "duel", 2, 2, 4),
	("FracturedIsles", 9, "tiny", 2, 2, 9),
	("FracturedIsles", 9, "large", 12, 6, 5),
]

failed = 0
for script, landmass, size, players, teams, seed in CASES:
	label = "%s %s seed %d" % (script, size, seed)
	if teams != players:
		label = "%s %s %dp/%dt seed %d" % (script, size, players, teams, seed)
	cmd = ["python", "/tools/preview.py",
		"--script", script, "--landmass", str(landmass),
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
