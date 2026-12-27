# Design log

Session-by-session record of what changed, which knobs were twiddled, and how it was verified. Newest first. Git history holds the diffs; this file holds the knobs, the numbers, and the reasoning.

## 2026-12-26 — Isles option, outposts, preview harness

1. **Repo + pipeline**: created `civ4-maps`, agent scaffold (GitHub tracker, labels, glossary), imported map variants, `check.sh` (python:2.7 syntax gate), `deploy.sh` (rsync into base `PublicMaps`, no `--delete`). Gotchas baked in: docker mounts need `:z` (SELinux), rsync needs `-r`.
2. **Preview harness** (`preview.sh` → `tools/preview.py`): runs `generatePlotTypes()` against a stubbed Civ4 interface, ASCII output, invariant checks. CLI: `--size duel|tiny|small|standard|large|huge`, `--players` (teams defaults to players), `--seed`, `--check`, `--landmass` (default 8 = Isles). Stub must inject the exe's names (`true`, `false`, `NiTextOut`).
3. **Isles option** (landmass index 8, "Isles" entry): exactly one island per team, min size `surface/200` (10/21/51 tiny/standard/huge), 3-ocean-tile shore separation, stepped auto-relax of the minimum only. Stock Islands option (index 4) restored to original behaviour.
   - Knobs: `ISLES_SEPARATION = 3`; per-island target factor `10 + dice(6)` (× minSize/10).
   - Teams rationale: solo games are one-civ teams, so "one island per team" = one island per civ; teammates share.
4. **Spread**: best-candidate seeding (each seed farthest from all placed) — closest centroid pair went 8.6–13.3 → 19–21 tiles on standard. Seeded the wrap-aware spread metric after catching a seam-straddling island faking a clump.
5. **Shape variety**: per-island growth axis (8 directions) + elongation `0.5 + dice(6)·0.5` + coastline wobble (1/12 postpone). Tile budgets unchanged — fairness lives in the size, not the silhouette.
6. **Outposts**: small islands (3–4 tiles, one city max, flat) scattered between mains, three attempted per two mains, pruned below 2 tiles. `addBonusType` intercepts BONUS_FISH/CLAM/CRAB: first seafood type processed claims a shallows plot for any outpost without a bonus.
   - Knobs: outpost target `3 + dice(2)`; count `mains + mains/2`; prune `< 2`.
7. **Verification each step**: preview `--check` at 4/6/12/18 civs across duel→huge (island count == teams, mains ≥ minimum, separation ≥ 3, no sub-2-tile outposts). Bonus presence not harness-checkable — verified in game via worldbuilder.
8. **Bugs hit on the way**: docker mount empty without `:z`; rsync skipping dirs without `-r`; a list rebinding (`frontier = []`) orphaned growth queues and silently shrank islands while checks passed against the relaxed floor (fixed with in-place clear; checker still can't distinguish "hit 21" from "relaxed to 8 then hit 8").
9. **Retro outcomes**: `docs/game-environment.md` (verified facts + rule: verify game claims against shipped scripts, e.g. Boreal/Terra proving the exe injects `true`/`false`), game logging on (`LoggingEnabled = 1` in `~/Documents/My Games/Beyond the Sword/CivilizationIV.ini`), preview input validation, pre-commit syntax gate via `core.hooksPath`.
