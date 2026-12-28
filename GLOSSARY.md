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

**Team**:
One or more civilizations that share a starting island. The Isles **variant** gives every **team** an island with room for at least the **minimum island size** per team; teammates never share with opponents, but a big island may seat a second **team**.
_Avoid_: player (a team may hold several)

**Island**:
A connected landmass produced by a **map script**. On the Isles **variant**: at most two **teams** per **island**, each team's share at least the **minimum island size**; a second team only fits where twice the minimum grew.
_Avoid_: continent, landmass (the game UI's option name, not the output)

**Capacity**:
How many **teams** an **island** can seat: tiles divided by the **minimum island size**, capped at 2. Islands below one unit are **outposts**, never starts.
_Avoid_: slots (placement code term), size (that is tiles, not teams)

**Separation**:
The guaranteed water gap between island shores, in ocean tiles: wide enough that pre-Astronomy galleys cannot cross and early culture borders never touch.
_Avoid_: distance, gap

**Minimum island size**:
The smallest **island** a **team** can receive; scales with map surface so bigger maps give bigger islands.
_Avoid_: target size (targets sit above this floor)

**Outpost**:
A small island (one city at most) scattered between the **islands** of an Isles map, carrying a seafood bonus so its city can grow; never a start.
_Avoid_: island (that term is reserved for the per-team mains), rock, speck

**Isles**:
The landmass option — and the **variant** named after it — that gives every **team** at least its **minimum island size** of land with **separation**, on **islands** of deliberately varied size and shape, seating at most two **teams** per island by **capacity**. Stock Islands keeps stock behaviour everywhere.
_Avoid_: Islands (the stock option; the strict one is Isles)
