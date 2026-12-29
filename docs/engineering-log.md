# Engineering log

Knobs (old→new), verification numbers, bugs and their lessons, retro outcomes. Newest first. The user-facing journal is `LOG.md`; decisions live in `docs/adr/`.

## 2026-12-29 — in-game verification complete

- All open verify items closed in game: dropdown restored after restart, Isles/wet defaults, mineral/luxury/cold-resource endowments, outpost huts, tundra rim isles, sutures/faults/arcs visuals, seafood near ice, AdvCiv XML parity. gamelog: no script failures. No open verify items remain.

## 2026-12-29 — retro round 3 follow-through

- Battery restructured: all 14 cases run inside ONE container (was 13 containers). Measured: bare docker spin ≈ 0.4s/invocation; old battery 7.3s (~70% spinup); new battery 2.1s. Labels: the 12p/6t case prints as "large 12p/6t seed 5".
- py24lint: `DEBUG` in maps/*.py now flagged (proven: probe file caught).
- check.sh: LOG.md section headers dated in the future now fail the gate (proven: 2026-12-30 header caught, today 2026-12-29). First version silently mis-compared because `grep -o` output kept the `## ` prefix — always verify a new guard actually fires on a planted violation.
- resource-passes.md step 6: stale candidate lists within a multi-type pass (recheck bonus == -1 on pop) — the wine-over-spices overwrite lesson moved into the checklist.
- gamelog's first in-game catch handled same round (isHills AttributeError).

## 2026-12-28 (night) — tectonic character: sutures, faults, arcs

- Three Isles-only passes for the "still boring, missing tectonics" report: (1) `islesSutures` — multi-lobe isles draw a hills/peaks ridge along each lobe seam (strongest mid-seam, flanking hills at 1-in-3), the collision-mountain look; (2) `islesFaults` — 1-3 fault lines per main isle, 4-9 steps, per-tile roll: 1/10 interior lake (staysConnected-guarded), 3/10 peak, 3/10 hill; (3) `sowArcs` — 0-2 volcanic arcs of 2-6 single-tile islets in open ocean, separation-checked at each islet, exempt from seafood/huts/endowment (scenic exploration targets).
- Arc islets flow through the existing machinery: island[] ids above numIslands+numOutposts, `sizes` list extended on demand, flat heights via the outpost flatten loop, checker counts them as 1-tile components (new "plus N single-tile arc islets" line; the settle-size FAIL now applies only to 2+ tile outposts - arcs are exempt by design).
- Checker: lone-copy messages name the isle id; absent-luxury FAIL replaced (again) - freeCap heuristic false-FAILED tiny maps because coordination deliberately stops at 4 copies per main, leaving unused cap-room; restored spendable = min(placeable, totalCap/6) with totalCap now MAIN-ONLY (outpost capacity is probabilistic rule-4 territory).
- Coordinates + areas now debuggable: PlotStub stores x/y and exposes getX/get getY (used by cross-phase placement debugging; kept as useful harness surface).
- Battery 13/13. Huge seed 1: silver on the tundra isle, metals on every main, deer/fur on cold isles, 27 outposts + 1 arc islet.
- Lessons: (1) the coordination pass's candidate lists go stale within the pass - later types popped tiles earlier types had just seeded and overwrote them (wine over spices); any multi-type pass over shared candidate lists must recheck bonus == -1 on pop; (2) editing CRLF files with python3 read/write silently converts to LF - use the edit tool (caught by cat -A); (3) grep -q under set -o pipefail reads a matched pipeline as failure - battery.sh used case-matching instead.

## 2026-12-28 (night) — retro round 2 + goody huts

- Retro round 2 adopted: `docs/resource-passes.md` checklist (stub gates + real-API verification, XML ground truth, checker assertions, tile competition, battery — pointed from AGENTS.md); gamelog stale-session semantics documented (a still-open pre-fix session appends old-source failures — restart before judging); shellcheck wired into check.sh host-side (SC2164 `|| exit` on battery's cd; SC2035 `./*.sh` glob form) — findings were battery.sh's `grep -q`-under-pipefail and wrong-dir `cd`, both already fixed, now lint-guarded.
- Outpost huts: `addGoodies()` per CvMapScriptInterface.py contract (no args; `allowDefaultImpl` first = stock goodies still happen; BTS huts are `IMPROVEMENT_GOODY_HUT`, not the vanilla feature). Hut ground: grass/plains/desert/tundra flats, bonus-free preferred, bonused fallback (bonuses and improvements coexist). Checker line "outpost goody huts: X/Y placed" FAILs on any unserved.
- Stub API growth in `PlotStub`: `improvement` state, `get/setImprovementType`, `canHaveFeature`, `getPlotType` (first preview run crashed on the missing getter — the stub API surface grows reactively; resource-passes.md step 3 now front-loads it).
- Lesson: `python3` read/write silently converts CRLF to LF - edit CRLF files with the edit tool, not a script (caught by `cat -A` mid-round).

## 2026-12-28 (late) — outpost goody huts + option defaults

- Option defaults: landmass `0` (Earthlike 70%) → `8` (Isles); aridity `1` (normal) → `2` (wet). Preview harness `--aridity` default mirrored to 2 so previews represent the in-game default.
- `addGoodies()` (stock hook, no args, verified in CvMapScriptInterface.py): default impl first, then every outpost isle seeded with `IMPROVEMENT_GOODY_HUT` - BTS carries huts as improvements, not features (vanilla's FEATURE_GOODY_HUT does not exist in BTS XML). Hut ground per BTS XML: grass/plains/desert/tundra flats, not water/hills/peaks. Bonus-free tiles preferred, bonused tiles as fallback - bonuses and improvements coexist (camp-on-deer precedent), so a fully bonused islet still gets its hut.
- **First real gamelog catch**: in-game PythonErr.log showed `AttributeError: 'CyPlot' object has no attribute 'hill'` repeated - the cold pass's hill-last sort called `p.hill`, a stub-only attribute; the real API is `CyPlot.isHills()` (verified in BTS's CvRandomEventInterface.py on loopPlot). Every cold-isle sort raised, breaking the bonus phase in-game while previews passed (the stub defines `.hill`). Fixed: `p.isHills()` in all three sorts; stub gained `isHills()`/`isPeak()` methods.
- Lesson (recorded in game-environment.md): stub-only attributes must never be called from the game script; verify CyPlot API names against shipped scripts. The gamelog scanner converts this bug class from "user notices odd map" to "named AttributeError at line N". Second lesson: stub API drift surfaces as AttributeError only in game - when adding stub plot attributes, also add their API methods.
- Defaults gotcha: `getCustomMapOptionDefault` returns indices into the option's value list (Isles = 8 of 9; wet = 2 of 4).
- Verified: battery 13/13 (huts reported per case via new checker line "outpost goody huts: X/Y placed", FAIL on any unserved); std seed 7: 10/10.

## 2026-12-28 (night) — retro: final-gate tooling

- Retro findings adopted: (1) `tools/gamelog.py` scans the game's PythonErr/PythonDbg logs for script failures, bookmarked per byte under `~/.local/state` so each run reports only new entries (`--all` scans history) — the dropdown failure had been sitting in PythonErr.log ("Failed to load python module TectonicsIsles") with nothing reading it; (2) `tools/battery.sh` runs the whole invariant matrix (standard seeds 1-9, huge seeds 1+3, duel, tiny, 12p/6t - 13 cases, one verdict) - ad-hoc preview loops had drifted, and the silver regression survived until a later round happened to re-run standard seed 4; (3) game-environment.md gained pointers for the bonus-gate XML (base install Assets/XML/Terrain/CIV4BonusInfos.xml; the BTS CustomAssets copy is a decoy) and CvMapGeneratorUtil.py's location (base Civ4 Assets/Python, not BTS's).
- battery.sh bug lesson: `grep -q` under `set -o pipefail` fails the pipeline when printf gets SIGPIPE - a matched check read as FAIL. Use `case "$out" in *"check: PASS"*)`. Second bug: `cd "$(dirname "$0")"` landed in tools/, so ./preview.sh didn't exist - cd to the repo root.
- Not adopted (recorded for later): checker-phase try/except to separate checker crashes from map failures; py24lint multi-line-ternary blind spot (documented in its docstring).

## 2026-12-28 (evening) — broken dropdown: 2.4 syntax in game script

- In-game report: after deploy, TectonicsIsles showed no custom-option dropdown (no map-variant chooser); other scripts fine. Root cause: four Python 2.5+ conditional expressions (`x if ... else y`, added in the sort keys of the cold/minerals rounds) - the game's Python 2.4 raises SyntaxError compiling the whole file, the exe silently falls back to a default map with no custom options. check.sh compiles with 2.7, which parses 2.5+ syntax fine: the documented blind spot, now bitten.
- Fixed the four sites with explicit `rank` assignment (semantics identical); `tools/py24lint.py` added and wired into check.sh inside the container - greps maps/*.py for conditional expressions, `except ... as`, `with`, bytes literals, `0o` octal, dict/set comprehensions, non-ASCII (each previously a separate in-game failure or near-miss).
- Verification round caught a real regression introduced by the syntax fix round's debugging: silver dropped to 0 everywhere. Debug prints in the silver pass showed legal=0 on the rim isle - the cold pass's fur sort (snow-first, no hill consideration) had consumed the 2 guaranteed hill tiles silver is hill-locked to. Combined sort now: hills-last primary, snow-first secondary. Silver 2 on the rim isle restored; full battery PASS.
- deploy.sh: added comment documenting the deliberate absence of --times (fresh destination mtimes invalidate stale .pyc from earlier script versions).
- Lesson: "parses under 2.7" is not a 2.4 guarantee; every new syntax form must be 2.4-era. The lint encodes the known list - extend it whenever a new construct is tempted.

## 2026-12-28 (night) — in-game report: starved polar isle

- In-game huge/10-player report: northern isle had dye only, no gold/silver/gems/stone/marble, no tundra despite ice on the shore. XML ground truth (base Assets CIV4BonusInfos.xml): gold = plains/desert hills, silver = tundra/snow hills, gems = jungle-on-grass hills, stone = plains/desert (hill or flat), marble = plains/tundra/snow (hill or flat); wine carries lat 20-50, ivory 0-40, spices 0-60, deer 30-90 in the XML (exe canHaveBonus bounds these).
- Climate: `ClimateGenerator.getLatitudeAtPlot` now amplifies Isles latitude by a fifth (`lat + lat/5`, cap 90) - rim isles come out tundra/snow instead of plains-next-to-pack-ice; temperate band mostly unchanged (60 deg amplified to 72 is the tundra onset). This is what makes deer/fur/silver ground exist where the rim seeded.
- `islesBalanceMinerals(iBonusType)` over gold/silver/gems + stone/marble: per main isle, top up own singles and seed a pair when the group is absent (metals interchangeable - one pair satisfies the group; stone and marble seeded independently on their own ground). Best-effort: singles kept, no undo - a lone gold still carries the forge boost. Mains only. Extras skipped for these types like the luxuries.
- `islesLuxuryCoordination()` fires after the last luxury type (pending-list trigger in `addBonusType`, `ISLES_LUX_PENDING` sentinel -1 refire guard): every main isle topped to >= 4 luxury copies within the tiles/3 cap, absent types in shuffled order, partial pairs undone.
- Tile-competition fixes, all found via checker FAILs or debug prints:
  - Cold pass now sorts candidate lists hills-last (fur snow-first, then non-hills) - deer/fur were consuming the hill tiles that hill-locked silver needs.
  - Luxury scans sort flat-first for the same reason (wine is hill-legal and was squatting on gold's plains hills on seeds 2/6).
  - Hill guarantee in `shapeIslands`: every main isle ends with >= 2 PLOT_HILLS tiles (applied after createMap so the 20% peak roll cannot eat them; pre-createMap height nudges sometimes became peaks and left flat polar isles with no forge ground at all).
- Stub: hills/peaks modelled (`PlotStub.hill/peak`, peaks host nothing), five mineral gates added. Lesson: when gates became explicit, the stub's old permissive `return True` fall-through let seafood extras occupy land - fall-through is now False.
- Verified: standard seeds 1-9, huge seeds 1+3, duel, tiny, large 12p/6t all PASS. Huge seed 1: gold 26 on 14 isles, silver on the tundra-hill isle, gems 6, stone 34 / marble 36 on 17/18 mains, deer/fur on 4-5 cold isles. Seed 4 rim map: silver 2 on the 19-tundra isle (0 hills -> 2 guaranteed -> silver pair).
- In-game verify items: exe canHaveBonus MinLatitude/MaxLatitude enforcement (script relies on it to block implausible forced placements); AdvCiv bonus XML parity.

## 2026-12-28 (night) — cold resources (deer, fur)

- Complaint: deer and fur never appeared. XML ground truth (base Assets CIV4BonusInfos.xml): deer = tundra + forest only; fur = tundra/snow + forest; also wine = plains, incense = desert, dye/sugar/ivory = jungle-on-grass, silk = forest-on-grass/plains, spices = forest/jungle-on-grass/plains. Warm archipelago isles therefore have no legal ground for deer/fur at all.
- `islesBalanceCold(iBonusType)`: for each isle with tundra/snow tiles, seed a pair of the cold resource on its cold ground (forest planted via `islesForceFeature`, terrain never changed); skips isles without room for a full pair. Fur runs before deer (XML order) and prefers snow tiles, leaving tundra to deer; deer's scan ignores snow entirely.
- Fur removed from ISLES_LUXURIES into ISLES_COLD (it can never seed on warm ground).
- Preview stub now models terrain by latitude band (rim tundra, extreme snow, warm middle grass + plains sprinkles, no desert) and faithful per-type terrain/feature gates in canHaveBonus.
- Bugs caught by the checker:
  - Seafood extras landed on tundra LAND tiles: the stub's old permissive fall-through (`return True`) leaked once gates became explicit. Land fall-through is now False; this was silently crowding out deer on polar isles.
  - Map-level deer expectation refined: deer required only where a cold isle has tundra + min(snow, 2) >= 4 tiles; otherwise fur (tradeable luxury) taking the ground is natural (note, not FAIL).
  - Absent-luxury arithmetic: exempt types whose ground < 4 tiles map-wide (incense on desert-less maps, wine on plains-less tiny maps); spendable = min(placeable, totalCap/6) — each seeded type costs ~6 capacity units. Tiny maps now note drops instead of false-FAILing.
  - Rule 4 outpost seeding pre-checks 2 free plots so partial pairs stopped creating lone copies.
- Verified: standard seeds 1-9 PASS (rim maps carry fur+deer pairs, e.g. seed 1: fur 2, deer 2 on the tundra isle); huge 18-team seeds 1+3 PASS (fur 10/14 copies on 5/7 cold isles); duel/tiny/large PASS with honest scarcity notes; seafood intact.
- In-game verify items: real ClimateGenerator tundra coverage on rim isles (stub assumes full rim rows are tundra); deer/fur canHaveBonus under AdvCiv XML (mod may differ from base).

## 2026-12-28 (night) — sub-polar rim and polar outposts

- Question from playtesting: poles showed no climactic adherence. Verified: climate code runs stock (latitude terrain bands + stock `FeatureGenerator` ice), but Isles excluded seeds/lobes/outposts from the top/bottom eighth of the map, so polar biomes never had land to act on. Preview also cannot show terrain/features at all.
- Sub-polar rim: on ~1 in 3 maps (`polarRim`, dice 3) one main island may seed in `h/16 < y <= h/8` or `7h/8 <= y < 15h/16` (~67-79 lat); claimed via `polarIsland` id; its lobes may follow into the rim. Outposts: ~1 in 6 attempts may draw from the rim (`polar` roll per attempt).
- Hard floor added during verification: growth (`growOne`) and isthmus bridges (`bridgeComponents`) refuse tiles in the extreme `y <= h/16` / `>= 15h/16` rows - first battery run showed land at ~87 lat, i.e. the ice-locked wrap rows (100% FEATURE_ICE on wrap-x maps, impassable to ships).
- Preview prints `land latitude span` (poleward-most land, degrees from equator) for landmass 8. No new PASS/FAIL rules; all existing invariants unchanged and enforced.
- Verified: standard seeds 1-9 PASS, spans 69-76 deg (rim isles visible, e.g. seed 4 at ~73-76); duel/tiny/large-teams PASS; huge PASS at ~77-78 deg. In-game verify item: seafood hook near ice (stub cannot model FEATURE_ICE blocking `canHaveBonus` for fish/crab/clam shallows).

## 2026-12-28 (evening) — luxury balance pass

- Complaint: luxury spread uneven, dye absent entirely, single copies untradeable. Causes: exe default placer shares by area size (small isles get none); variant's random extras scattered lone copies; feature-gated types (dye needs forest/jungle) can have no legal plot on a feature-poor map.
- `islesBalanceLuxury(iBonusType)` runs after the default placer for the 8 happy luxuries (ids resolved via `islesLuxuryTypes()`, unknown ids skipped): rule 1 double every lone copy (cap-exempt); rule 2 seed types on < 2 main hosts (3 hosts if absent, clamped to mains count); rule 3 empty mains earn a pair, 1-in-4 per type; rule 4 luxury-less outposts earn a pair, 1-in-10 per type; final rescan doubles any new singles. Feature fallback: plant forest, else jungle, restore original on failure.
- Isles luxuries skip the random extras pass entirely (they caused the uneven sprinkling and saturate small isles); non-luxury types keep extras.
- Luxury capacity per isle: `tiles/3`, minimum 2 (one pair). Rule 1 outranks the cap. Went tiles/4 first: starved rule 2 at standard (ivory dropped on seed 4) — raised to /3.
- Checker: preview stub gained areas (flood-fill labels), features (`setFeatureType`/`getFeatureType`, dye gated on a feature like real XML) and per-area capacity math. FAIL on absent types below map capacity (`totalCap/4` supportable types), FAIL lone copies that still have a legal second plot, WARN stuck ones, note empty mains. Tiny/duel report dropped types as notes (scarcity, not bugs).
- Verified: standard seeds 1-7 all 8 types carried, 0 empty mains, PASS; huge 18-team seeds 1,3 PASS (seafood intact 31/31, 32/32); duel/tiny seeds PASS with scarcity notes. Sample (standard seed 3): every type doubled per hosting isle, e.g. dye 8 copies on 4 isles, silk 12 on 6.
- Lesson: python2 rejects UTF-8 punctuation in source without an encoding line — an em dash in a docstring is a SyntaxError; check.sh caught it.
- Not yet verified in game: real exe `canHaveBonus` interplay with the planted features (esp. dye latitude/terrain rules) needs an in-game generation pass.

## 2026-12-28 (later) — organic shapes, height-field relief

- Follow-up to the varied Isles round: shapes still too similar to each other; missing the stock script's merged-plate look and height gradients.
- Lobe records replace the per-island axis arrays: each island now carries 1-4 lobes (`lobeSeeds[n] = [[x, y, ax, ay, elong], ...]`), each with its own axis and elongation `0.5+dice(8)*0.6`. Big islands (target ≥ 1.7x floor) roll 2-4 lobes, others 1-3. Lobe offsets `2+dice(2+preferred/4)` tiles from the main seed, claimable-checked, pole band respected; unlplaceable lobes are skipped.
- `growthWeight` takes the max weight over a tile's nearest lobes instead of one island axis.
- `connectLobes`/`bridgeComponents`: after growth, the smallest unfused component walks a claimable water path (BFS with parents) to the largest — deterministic isthmus, keeps one landmass per island id.
- Relief: `coastDistance` multi-source BFS per island; height `7 + d*rugged/2 + dice(3)`, rugged 0-3 per island; peaks `1/(14-d)` on inland tiles when rugged ≥ 2; islands ≥ 1.5x floor roll a 1-in-4 interior lake attempt (6 draws, `staysConnected`-checked, `heightMap = 0`). Outposts flattened to 7.
- Bug: `ISLES_OUTPOST_SEEDS.append(self.seeds[nid-1])` — with lobes, seeds[] holds several entries per island, so that index handed out main-island lobe coords as outpost seeds; huge maps served 10-13/27-32 and the checker caught it. Fixed with `self.outpostSeed[nid]` stored at sow time.
- Verified: standard seeds 1-7 PASS (sizes 21-50, floor 21; capacity 6-9 slots; closest centroids 7.8-11.1), huge seeds 1-3 PASS (seafood 31/31, 27/27, 32/32 after the fix), duel/tiny/large-teams PASS. Visual: chains, crescents, ragged blobs, inland `h/^` cores.

## 2026-12-28 — varied Isles

- Knobs: island target roll `10+dice(6)` → `10+dice(12)` (1.0–2.2x floor); elongation `0.5+dice(6)*0.5` → `0.5+dice(8)*0.6`, islands with elong ≥ 3.0 add a spur of `minSize*dice(4)/10`; wobble 1/12 → 1/9; seeding tries 40 → 25 with early accept at 80% of preferred spacing; outpost target `3+dice(2)` → `2+dice(5)`, count `mains+mains/2` → `+dice(1+mains/3)`; relief peaks 1/25 → 1/(16+dice(18)), hills 1/3 → 1/(2+dice(3)), rolled per island; nibble tries per island `sizes/3`, floor = target, connectivity-checked.
- Placement: capacity `tiles/minSize` capped at 2; shuffled teams zip shuffled slots; stacking fallback when capacity < teams. Start spacing inside a shared island is the exe's `startingPlotRange` via `CvMapGeneratorUtil.findStartingPlot` (verified in base Assets).
- Verified (all PASS, separation ≥ 4, seafood full, no relaxations): standard 6-team seeds 1–7: sizes 21–44 (floor 21), shared-capable 0–3 islands, closest centroids 8.7–11.8; huge 18-team seeds 1–3: sizes 51–107 (floor 51), 3–5 shared-capable, capacity 21–23 slots; duel 2-team seeds 1–6: sizes 10–21, 0–1 shared-capable; tiny 2-team, large 12p/6t PASS.
- Lesson: a dice-driven count computed in two places diverges (sowOutposts vs growOutposts rolled different values) — store the roll once (`self.numOutposts`). Caught by review before running.
- Preview now reports `capacity: N team slots for T teams (S islands shared-capable)` and FAILs when capacity < teams (stacking would follow). mains == teams is still asserted: seeds are never pruned and separation forbids merging.
- Not yet verified in game: shared-island start spacing and the relaxed-floor interplay need one in-game generation pass before calling the design done.

## 2026-12-27 (midday) — retro #2 outcomes

- Pre-commit hook now runs `bash -n` over `*.sh` before `check.sh` — would have caught the shipped broken `deploy.sh`.
- Preview warns when the published island minimum is below the intended `surface/200` (surfaces silent relaxations, which masked the frontier bug).
- Preview stubs the bonus phase: `PlotStub` (water/bonus state, `canHaveBonus` proxy = water only), `getInfoTypeForString` returns stub ids; after generation it invokes `addBonusType` for FISH/CLAM/CRAB and FAILs if any `ISLES_OUTPOST_SEEDS` entry lacks an adjacent bonus within radius 2. Outpost seafood is now locally verified (9/9 standard, 27/27 at 18 civs); which *specific* resource appears in game is still the exe's call (terrain/latitude eligibility beyond the water-only proxy).
- Stub lesson: `CyPythonMgr().allowDefaultImpl()` is attribute-then-call; the `Dummy` needed `__getattr__` as well as `__call__`.

## 2026-12-29 (afternoon) — Corridors option in TectonicsPlus

- New landmass option 9 "Corridors": Lakes plate counts (`1 + teams*3`
  continents, `teams-1` sea plates, hotspots 1600). Pipeline knobs are
  the file's inherited Gemini tuning; the corridor behaviour comes from
  four passes after `createMap`:
  - `demoteNoise` — every pipeline peak (collision massifs, fault
    ridges, hotspots) becomes hills, so the only impassable tiles are
    the deliberate walls. Without this the walkable graph fragments
    into ~1900 pockets and "corridor" means nothing.
  - `drawWalls` — seam tiles (land of plate A with an 8-neighbour of
    land plate B over land; both boundary rows) become peaks, except
    1-2 dice-picked pass sites per seam pair (Chebyshev spacing ≥ 4);
    pass sites and their cross-seam facing peaks are forced flat.
  - `connectRegions` — label walkable components; for each pocket,
    BFS over land (peaks count as ground) to any other component and
    clear the path's peaks into a 1-wide gate. Guarantees: one
    walkable component per landmass.
  - region-fair seating + pass endowment: `corridorsStartingPlot`
    (plate regions ≥ floor seat one team, surplus capped at 2/region),
    `corridorsPassBonus` (BONUS_HORSE flat grass/plains/tundra, else
    BONUS_IRON — XML gates verified in base-install CIV4BonusInfos.xml:
    horse `bHills 0`, grass/plains/tundra; iron all terrains both
    slopes), `corridorsGoodies` (hut on unserved passes).
- Checker (`--landmass 9`): reachability (one walkable component per
  landmass — counts distinct components, not tiles: first version
  counted tiles and false-FAILed 2126), seating capacity, pass
  walkable/served, mean detour ratio (graph hops / straight-line
  distance between region reps). Stub `canHaveBonus` models horse/iron
  (ids 215/216; strategic excluded from the luxury set).
- Tuning knob: passes per seam `wanted = 1 + dice(2)` in `drawWalls`.
- Water dial (map option 3, Corridors only; default Medium): sea-plate
  growth scaling in the corridors `sowSeeds` override — plate count is
  a weak lever (uplift spreads land over the sea floor), so the dial
  scales sea `plateSize` (the per-step growth probability) instead, and
  the corridors `neighbour` override rolls 20 (base: 10) so scaled
  sizes keep headroom above the roll cap. Factors: Low 0.0 (sea plates
  stay seed dots), Medium 0.4, High 3.0. Verified water share
  (standard, seeds 1-5): Low 27%, Medium 31% (target: Lakes' 30%),
  High 59%. Pitfalls hit: plateSize saturates at the 10-roll cap
  (factor 3 did nothing); Python 2 integer division made `1/5` and
  `2/3` both 0 (Low and Medium generated identical maps); the
  `max(1, size)` clamp put a 29% floor under Low.
- Constraint dial (map option 2, Corridors only; default Medium):
  Low = `1 + teams` continents, passCap 3; Medium = `1 + teams*3`,
  passCap 2; High = `1 + teams*5`, passCap 1. First throw (teams*2 /
  teams*4) moved mean detour only 1.66→1.89; widened throw gives
  Low 1.24 (27 passes, 6-9 mains) → Medium 1.78 (82, ~18) → High 2.23
  (116, ~22) over standard seeds 1-5. Dial is monotonic in detour and
  pass density. Battery covers Low (seed 2) and High (seed 4).
- Verified: battery 23/23 (14 Isles + 9 Corridors), extended 21/21
  (standard seeds 6-20, huge 18t/10t, mixed team counts). Detour
  1.16-2.08 across seeds; duel lowest (small map), large 8p highest.
- Bugs the trials caught: checker sealed-count counted tiles instead
  of components; `connectRegions` BFS matched its own pocket's tiles
  (opened 1 pass per round, stuck at 14 sealed comps) — fixed with
  `compOf[k] != c`. (`232223a`)

## 2026-12-29 (late morning) — FracturedIsles (REMOVED)

**Removed same day** (`24703b8`): the approach was proved by local
trials but the fork (a 3700-line copy of TectonicsIsles) was judged not
worth maintaining; kept from the session: the deerFits legality-probe
checker fix and two checklist additions. History below kept as record.

- New script `maps/FracturedIsles.py` (landmass option 9, default): the
  stock plate simulation builds the layout (1 land plate per team,
  `numSeaPlates = teams*6-1`, hotspots 300; base class already carries
  the Gemini terrain tuning), then fairness passes repair the outcome:
  polar-row strip (`y <= h/16` or `>= h*15/16` → ocean), separation
  enforcement (sweeps of shore-trim + relabel until clean, cap 6; rounds
  0-2 connectivity-safe trims, 3+ cut through; stubborn islands deleted
  by `pruneScenery`), floor repair (grow every below-threshold island to
  its next `min(2, size/minSize)` slot; else sow a fresh island at the
  deepest multi-source-BFS water spot; else relax floor 20% steps to 8),
  outposts, peak cap (demote peaks above `size/4` to hills), 2-hill
  guarantee. Isles endowment stack (seafood, goodies, luxuries,
  minerals, cold) reused; gates widened to options 8/9; findStartingPlot
  routes option 9 to `islesStartingPlot`.
- Checker (`tools/preview.py`): Isles invariants run for FracturedIsles
  option 9; island count is informational (capacity is the invariant);
  new `peak load` metric (worst main peaks/tiles). `deerFits` now probes
  bonus-free, legal-or-forceable tundra instead of raw tile counts —
  plate maps have thin 6-tile cold bands that default placements occupy;
  the raw model false-FAILed seed 19.
- Battery: `tools/battery.sh` cases now carry script+landmass; 28 cases
  (14 Isles + 14 Fractured). Extended ad-hoc matrix: 29 more Fractured
  cases (seeds 10-29, 12-18p huge, 3p/2t duel) — all PASS.
- Bugs found by trials:
  - Land raised into the ice-locked polar rows by the sim → stripped.
  - Seed 1 standard: a 31-tile main was 54% peaks (Gemini createMap
    rolls) → 25% peak cap pass.
  - huge 18t seed 3: capacity 17/18 — a 46-tile isle one tile short of
    a seat; growth starved in the crowded strait; fixed by growing all
    below-threshold islands per round + systematic (BFS) fresh-island
    seeding replacing 40 random tries.
  - huge 12p seed 5: separation breach — an aggressive cut split an
    island into pieces violating each other; fixed by label→enforce
    sweeps until `separationClean()` (cap 6) + prune deleting any
    persisting violator regardless of size.
  - standard seed 19: cold isle without deer — checker model vs tile
    competition (see above); checker fixed, script pass was correct.
- Commit `e851202`; in-game verification still pending.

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
