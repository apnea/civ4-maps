# Engineering log

Knobs (old→new), verification numbers, bugs and their lessons, retro outcomes. Newest first. The user-facing journal is `LOG.md`; decisions live in `docs/adr/`.

## 2026-12-27 (midday) — retro #2 outcomes

- Pre-commit hook now runs `bash -n` over `*.sh` before `check.sh` — would have caught the shipped broken `deploy.sh`.
- Preview warns when the published island minimum is below the intended `surface/200` (surfaces silent relaxations, which masked the frontier bug).
- Preview stubs the bonus phase: `PlotStub` (water/bonus state, `canHaveBonus` proxy = water only), `getInfoTypeForString` returns stub ids; after generation it invokes `addBonusType` for FISH/CLAM/CRAB and FAILs if any `ISLES_OUTPOST_SEEDS` entry lacks an adjacent bonus within radius 2. Outpost seafood is now locally verified (9/9 standard, 27/27 at 18 civs); which *specific* resource appears in game is still the exe's call (terrain/latitude eligibility beyond the water-only proxy).
- Stub lesson: `CyPythonMgr().allowDefaultImpl()` is attribute-then-call; the `Dummy` needed `__getattr__` as well as `__call__`.

## 2026-12-27 (morning) — CLI, option split, shapes, outposts

- CLI: `--width/--height` → `--size duel|tiny|small|standard|large|huge` (BTS grids 56×36 … 128×80); `--teams` now optional, defaults to `--players`.
- Isles moved to landmass index 8; stock Islands (index 4) restored: plate params `numContinents = numPlayers`, `numSeaPlates = numPlayers*6-1`, `hotspotsFrequency = 300`, `isolatedStarts = True` placement.
- Shape character per island: growth axis (8 compass dirs), elongation `0.5 + dice(6)·0.5`, wobble 1/12 claim postponement. Sizes unchanged: 21–31 standard, 51–76 huge.
- Outposts: target `5 + dice(5)` → `3 + dice(2)`; count `mains` → `mains + mains/2`; prune `< 4` → `< 2`. Flat terrain (no hills/peaks).
- Seafood guarantee: `addBonusType` intercepts FISH/CLAM/CRAB for landmass 8; first type processed claims a radius-2 water plot per outpost without any bonus; default placer + extras unaffected.
- Verified: 6 mains + 9 outposts (standard, seed 7); 18 + 27 (seed 3, zero prunes at new sizes); 12 + 18 huge; 4 + 6 duel. All invariants PASS.

## 2026-12-26 (late) — retro, spread, single-island fixes

- Retro outcomes: `docs/game-environment.md` (verified facts; rule: check shipped scripts before claiming game behaviour), `LoggingEnabled = 1`, preview validates `players >= teams`, pre-commit syntax gate via `core.hooksPath tools/hooks`.
- Spread: best-candidate seeding, preferred spacing `int(sqrt(surface/numIslands))`, early-accept keeps randomness. Closest centroid pair 8.6–13.3 → 19.0–21.2; 18-team closest 10.2–10.6.
- Bugs and lessons:
  - Docker `-v` mount empty on Fedora without `:z` relabel; rsync skips directory sources without `-r`. Both caught by end-to-end verification, not by review.
  - Preview `--teams 18 --players 6` false-failed: harness now hard-errors on players < teams and prints the player→team mapping.
  - `centroidSpread` gave bogus centroids for seam-straddling islands; wrap-shift each island before averaging.

## 2026-12-26 — Isles build

- Invariants (enforced by generator, re-checked by harness on the output map): one island per team, each ≥ `surface/200` (10/21/51), shore separation ≥ 3 ocean tiles, per-island target `minSize * (10 + dice(6))/10`.
- Known checker blind spot: the harness verifies against the generator's *published* (possibly relaxed) floor, so it cannot distinguish "hit 21" from "relaxed to 8 then hit 8". A relaxation warning is a possible future improvement.
- Bugs and lessons:
  - `frontier = []` inside `growOne` rebound the local and orphaned queued tiles — islands froze short and the relax loop masked it as smaller targets. Fixed with `del frontier[:]`. Caught by noticing island sizes drop, not by the checker.
  - Wrong theory shipped: stock `true`/`false` looked like undefined names (NameError → silent exe fallback), but Boreal.py/Terra.py prove the exe injects them. Recorded in `docs/game-environment.md`.
- Bugs and lessons:
  - `./deploy.sh | tail -2` swallowed deploy.sh's exit code — the pipeline masked a broken script while the pre-commit hook's output looked like deploy output. Gate on bare commands or `set -o pipefail`.
  - An apostrophe inside a `${VAR:-word}` default (`Sid Meier's`) breaks bash quote pairing: bash hunts the matching quote to EOF (parse error at the expansion line). Fix: assign the default to its own variable first.
- Pipeline gotchas: container mounts need `:z` on SELinux (Fedora); rsync needs `-r` for directory sources; `canHaveBonus(type, False)` + `setBonusType` is the bonus placement pattern.
