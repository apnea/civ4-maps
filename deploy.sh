#!/bin/bash
# Deploy maps/ into the game's PublicMaps directory. One-way: the repo is
# the source of truth, the game directory is never edited directly.
# Runs check.sh first; nothing copies while any script fails to parse.
# No --delete: only scripts named in maps/ are overwritten, everything
# else already in PublicMaps (stock scripts, worldbuilder saves) stays.
set -euo pipefail
cd "$(dirname "$0")"

# NB: the default is assigned separately because an apostrophe inside
# a ${VAR:-word} expansion word breaks bash's quote pairing.
DEFAULT_PUBMAPS="$HOME/.wine/drive_c/Program Files (x86)/Firaxis Games/Sid Meier's Civilization 4/Beyond the Sword/PublicMaps"
PUBMAPS="${CIV4_PUBLICMAPS:-$DEFAULT_PUBMAPS}"

./check.sh

# No --times: fresh destination mtimes invalidate any stale .pyc the
# game compiled from an earlier version of the script.
rsync -r -v maps/ "$PUBMAPS/"
