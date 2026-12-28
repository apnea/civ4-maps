#!/bin/bash
# Full invariant matrix for the Isles generator: every size, seed and
# team mix the checker verifies, one verdict. Ad-hoc preview loops
# drift - some rounds skip huge or the teams mix - so this is the
# standard gate before declaring a design change done.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

fail=0
run() {
	local size=$1 players=$2 teams=$3 seed=$4 label=$5
	local out
	out=$(./preview.sh --size "$size" --players "$players" \
		--teams "$teams" --seed "$seed" --quiet --check 2>&1)
	case "$out" in
		*"check: PASS"*)
			echo "ok   $label"
			;;
		*)
			echo "FAIL $label"
			printf '%s\n' "$out" | grep -E "^(FAIL|WARN):" || true
			fail=1
			;;
	esac
}

for s in 1 2 3 4 5 6 7 8 9; do
	run standard 6 6 "$s" "standard seed $s"
done
run huge 18 18 1 "huge 18-team seed 1"
run huge 18 18 3 "huge 18-team seed 3"
run duel 2 2 4 "duel seed 4"
run tiny 2 2 9 "tiny seed 9"
run large 12 6 5 "large 12p/6t seed 5"

if [ "$fail" != "0" ]; then
	echo "battery: FAIL"
	exit 1
fi
echo "battery: PASS (13 cases)"
