# civ4-maps

Map-generation scripts for Civilization IV: Beyond the Sword, developed in this repo and deployed into the game for testing.

## Language

**Map script**:
A Python file in **PublicMaps** that generates a map; the filename is its name in the in-game map list.
_Avoid_: map (that is the generated terrain, not the script)

**PublicMaps**:
The game directory whose **map scripts** the in-game map list reads from; the **deploy** target. The base Beyond the Sword directory, not a mod's copy.
_Avoid_: mod PublicMaps (AdvCiv's copy is not what the map list reads)

**Deploy**:
A one-way copy of this repo's **map scripts** into **PublicMaps**. The game directory is never a source of edits; changes made there are copied back into the repo by hand.
_Avoid_: install, sync (implies two-way)

**Variant**:
A **map script** derived from another by editing. Each variant is its own file; versioning lives in git history, not filename suffixes.
_Avoid_: version, _2 / Gemini / Bonus suffix churn

**Reference**:
An unmodified stock Firaxis **map script** kept in `maps/` only for diffing against its **variants**.
_Avoid_: original (overloaded with TectonicsGeminiOriginal)
