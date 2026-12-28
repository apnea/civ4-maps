# Session log

One section per session; one entry per turn: time, request, what was done, commit. Newest first. Knobs, verification numbers and bug history live in `docs/engineering-log.md`; diffs in git.

## 2026-12-28 (evening: retro + dropdown; afternoon: minerals, deer, rim)

- 19:00 — **Request:** make Isles the default landmass type and wet the default aridity. **Done:** `getCustomMapOptionDefault` now returns Isles (8) / wet (2); preview harness `--aridity` mirrored to 2. Battery PASS. The post-deploy gamelog run caught its first real bug: `AttributeError: 'CyPlot' object has no attribute 'hill'` — a stub-only attribute called from the game script's cold pass; fixed to the real `isHills()` API and redeployed (`731f1c8`).
- 18:35 — **Retro.** Adopted: `tools/gamelog.py` (scans the game's Python logs since last check — the dropdown failure had been sitting in PythonErr.log unread), `tools/battery.sh` (13-case invariant matrix, one verdict — ad-hoc loops had drifted), navigation pointers in game-environment.md (bonus-gate XML path + decoy CustomAssets copy; CvMapGeneratorUtil lives in base Assets). Two battery.sh bugs fixed pre-commit (grep -q under pipefail; cd to tools/). Deferred: checker crash wrapping, lint multi-line ternary blind spot. (`ebbddb8`)
- 18:25 — **In-game report:** after deploy, TectonicsIsles has no map-variant dropdown. **Root cause:** four Python 2.5+ conditional expressions in the script (sort keys from the minerals/cold rounds); the game's Python 2.4 fails to compile the whole file and the exe falls back to a default map with no custom options — 2.7-based check.sh couldn't see it. **Done:** ternaries replaced with 2.4-safe assignment; `tools/py24lint.py` added to check.sh to reject the whole 2.5+/2.7-only syntax class at commit time; caught + fixed a silver-regression the re-verification exposed (fur sort was eating silver's hill tiles); deploy.sh documents its no---times .pyc invalidation. Deployed copy verified clean — restart the game to load it (`c69c6ab`).
- 18:12 — **In-game report (huge/10 players):** northern isle with dye only, no forge metals/stone/marble, no tundra despite pack ice. **Done:** Isles climate amplifies latitude ~20% (rim isles now genuinely tundra/snow); mineral endowment pass gives every main isle forge-metal and stone/marble pairs on fitting ground; luxury coordination tops any main isle to >= 4 copies; flat-first placement so wine never steals gold's hills, cold pass keeps off silver's hills; hill guarantee (>= 2 hill tiles per main); stub models hills/peaks + all gates. All batteries PASS (`2af43d9`); ADR 0005 + logs same day.
- 17:37 — **Report:** no deer or fur anywhere; cold isles should get them on tundra as climate compensation. **Done:** cold-isle pass — isles with tundra/snow earn deer and fur pairs on their cold ground (forest planted on demand, terrain untouched); fur moved from the luxury pass; stub gained XML-faithful terrain/feature gates; fixed a stub leak where seafood extras occupied tundra and crowded out deer; checker requires cold pairs exactly where ground allows. All batteries PASS (`b24a2be`); ADR 0004 + logs same day.
- 17:08 — **Question:** poles show poor climactic adherence — correct? **Answer:** yes but by design: seeds excluded the pole bands so polar biomes never had land; climate code itself is stock. **Done (approved both fixes):** sub-polar rim — ~1 in 3 maps seeds one tundra-edged main isle (~67-79 lat), outposts may use the rim ~1 in 6 attempts; extreme ice-locked rows stay forbidden for all land (growth + bridge guards added after first battery showed land at ~87 lat); preview prints land latitude span. All batteries PASS (`ae6b0b2`).
- 16:15 — **Report:** luxury distribution uneven, dye completely absent, single copies untradeable. **Done:** Isles skips random extras for the 8 happy luxuries and runs a balance pass: doubles every lone copy, seeds types onto 2+ main isles (planting forest/jungle when a type has no legal plot), tops up empty mains and outposts, tiles/3 per-isle luxury cap. Checker judges absence against map capacity. All batteries PASS (`9d6d618`); ADR 0003 + logs in next commit.
- 14:40 — **Report:** islands still too similar in shape; missing the stock Islands realism. **Done:** islands now grow from 1-4 merging lobes (isthmus bridge if unfused), relief is a coast-distance height field with per-island ruggedness and rare interior lakes; caught + fixed an outpost-seed indexing bug the seafood check exposed on huge maps. (`addfc7b`)
- 13:50 — **Request:** Isles is boring — predictable island shapes, sizes, placement, and the strict one-civ-per-island rule; relax it and vary the islands like stock Islands, without unbalancing play. **Done:** size roll widened to 1.0–2.2x floor, coastal nibbling + spurs + per-island relief for shapes, looser seed spread, outposts 2–6 tiles; sharing added: island capacity (tiles/minSize, cap 2) seats a second team on big islands only. Approved choices: max 2 teams per island, 1.0–2.2x size spread. Verified standard/duel/tiny/huge batteries, all PASS (`abfc8ce`); docs in next commit.

## 2026-12-27

- 10:15 — **Request:** friendlier preview CLI (map size by name, no teams for solo). **Done:** `--size duel…huge`, `--teams` optional (defaults to players), clear misuse errors. (`8876e3d`)
- 10:30 — **Request:** new `TXT_KEY_MAP_SCRIPT_ISLES` entry should invoke the strict generation; stock Islands back to original. **Done:** ninth landmass option "Isles" (index 8), stock Islands option and its `isolatedStarts` placement restored; docs amended. (`33138a9`)
- 10:50 — **Request:** more shape variety, same tile counts for fairness. **Done:** per-island growth axis + elongation + coastline wobble. Caught a sizing regression mid-way (relaxed floor masked it) and fixed. (`92dd284`)
- 11:08 — **Request:** small outpost islands between the mains, one city max, must grow (seafood). **Done:** outposts + guaranteed Fish/Clam/Crab hook in `addBonusType`. (`2602d18`)
- 11:28 — **Request:** smaller and more outposts. **Done:** 3–4 tiles, three attempted per two mains. (`1bf2b84`)
- 11:35 — **Request:** session record file. **Done:** design log created, AGENTS.md rule added. (`24f67a4`)
- 11:45 — **Request:** split the design log (journal vs engineering). **Done:** this file + `docs/engineering-log.md`.
- 11:55 — **Request:** brief player-facing README. **Done:** `README.md` (what Isles offers, install, works with AdvCiv). (`7a1f8c7`)
- 12:00 — **Correction:** README should present the repo as a framework for iterating on map designs; TectonicsIsles is one outcome. **Done:** README rewritten around the loop. (`645409f`)
- 12:10 — **Correction:** README should explain the check system itself — Python 2.7 in Docker as proxy for the game's 2.4 — not a vague parenthetical. **Done:** loop steps rewritten around the container gate. (`ffacdd3`)
- 12:20 — **Request:** document that this is Linux-designed, and the full dependency list (wine path beyond Docker). **Done:** Platform section in README; `deploy.sh` target now overridable via `CIV4_PUBLICMAPS`. First version broke bash (apostrophe in expansion default), commit amended with fix + verification.
- 12:30 — **Request:** retro #2. **Done:** bash `-n` gate added to pre-commit hook; preview WARNs when the island minimum got relaxed; harness stubs the bonus phase and now asserts outpost seafood locally (9/9, 27/27).

## 2026-12-26 (late)

- 22:55 — **Request:** retro. **Done:** `docs/game-environment.md`, game logging on, preview input validation, pre-commit gate. (`01fe82c`–`214ba3f`)
- 23:15 — **Request:** spread the islands, they're clumped. **Done:** best-candidate seeding + wrap-aware spread metric; closest pair 8.6–13.3 → 19–21 tiles. (`06a8d5d`)
- 23:30 — **Report:** crash on `--teams 1`, island hugging the east edge. **Done:** spread metric guards single island; first seed centered with jitter. (`89172f9`)

## 2026-12-26

- 18:20 — **Request:** repo for Civ4 map scripts, iterating via wine prefix. **Done:** plan agreed; repo `~/src/civ4-maps`, session moved there.
- 18:25 — Setup skill run: GitHub tracker (`apnea/civ4-maps`), triage labels, agent file. (`73722df`)
- 18:35 — **Grill:** repo scope, layout, deploy target (base `PublicMaps`, verified in-game), sync direction, no worldbuilder saves. (`ac6f42f`, `6225316`)
- 18:45 — **Grill:** strict one-island-per-team, teams share, separation 3, scaled minimum, `TectonicsIsles.py`, preview harness. **Done:** imported maps, `check.sh`/`deploy.sh`, harness, Isles generator + placement, glossary, ADR. (`1ef2418`–`8a2a015`)
