#!/bin/bash
# Deploy maps/ into the game's PublicMaps directory. One-way: the repo is
# the source of truth, the game directory is never edited directly.
# Runs check.sh first; nothing copies while any script fails to parse.
# No --delete: only scripts named in maps/ are overwritten, everything
# else already in PublicMaps (stock scripts, worldbuilder saves) stays.
set -euo pipefail
cd "$(dirname "$0")"

PUBMAPS="$HOME/.wine/drive_c/Program Files (x86)/Firaxis Games/Sid Meier's Civilization 4/Beyond the Sword/PublicMaps"

./check.sh

rsync -r -v maps/ "$PUBMAPS/"
