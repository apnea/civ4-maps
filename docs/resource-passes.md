# Adding a resource or placement pass

Checklist for a new pass in `maps/TectonicsIsles.py` (luxury balance, cold resources, minerals, goody huts followed this order). Work top to bottom; each step has caught a real bug at least once.

1. **Hook and gate.** Use the stock hook the exe calls (`addBonusType` per type, `addGoodies` after bonuses) and gate on `getCustomMapOption(0) == 8`. Decide whether the type skips the random extras pass (balanced types do).
2. **XML ground truth.** Read the type's block in the base install's `Assets/XML/Terrain/CIV4BonusInfos.xml` / `CIV4ImprovementInfos.xml` / `CIV4FeatureInfos.xml`: terrain, feature, hills/flat, `iMinLatitude`/`iMaxLatitude`. The exe's `canHaveBonus`/`canPlaceGoodyAt` enforce these, so the pass can rely on them and must not fight them (it cannot plant a missing terrain, only features).
3. **Stub gates.** Mirror every gate the pass relies on in `tools/preview.py` (`BONUS_IDS` id, `canHaveBonus` branch, plus any `PlotStub` attribute the pass reads). **Stub-only attributes must never be called from the game script** - verify each `CyPlot`/`CyMap` method name against shipped scripts (e.g. `isHills()` is confirmed in BTS's `CvRandomEventInterface.py`; `hill` exists only on the stub and raises `AttributeError` in game).
4. **Checker.** Add preview assertions: what the pass guarantees (pairs, presence, per-isle endowment) FAILs when violated; what is mere scarcity (ground missing, tiny map) is a note. Prefer pair-or-nothing for tradeable luxuries; singles are fine for yield/production resources.
5. **Competition.** New passes compete with older ones for tiles: order candidates (prefer the ground only this pass can use; leave shared ground to passes that need it - fur leaves hills to silver, luxuries place flat-first so wine leaves gold's plains hills).

6. **Stale candidate lists.** A pass that seeds several types from candidate lists built once at its start must recheck `getBonusType(-1) == -1` when popping: the lists go stale as earlier types in the same pass take tiles, and `setBonusType` silently overwrites the earlier bonus (this bug left a lone spices where wine landed on spices' pair-mate).
6. **Battery.** `tools/battery.sh` must pass, and the pass needs a checker line reporting its numbers (e.g. "outpost goody huts: X/Y placed") so the engineering log has a number to record.
