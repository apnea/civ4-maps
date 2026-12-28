# Game environment facts

Verified facts about Civ4: Beyond the Sword's Python environment and this machine's setup. The game binary cannot be inspected directly, so these were established against primary sources; re-verify the same way before contradicting any of them, and record new facts here.

## How to verify

The game's Python is not stock Python: behaviour claims made from the language alone or from forum lore will be wrong. Check shipped, known-working scripts in the game's `PublicMaps` (Boreal.py, Terra.py, Equal_Islands_V2_beta.py are exercised by real players) and this repo's preview harness. State the evidence alongside the claim.

## Facts

- **Injected names**: the exe injects `true`, `false`, and `NiTextOut` into every map script's namespace. Proof: Boreal.py line 58 (`return false` in a top-level callback) and Terra.py lines 101–102 (module-level dict built from `false`) — shipped scripts that demonstrably run.
- **findStartingPlot contract**: the exe calls it once per player with `argsList = [playerID]` and expects a plot number back; it may call again after a start is already set (Team_Battleground.py guards that case). Team-aware placement groups players via `gc.getPlayer(i).getTeam()` and `countCivTeamsAlive()`.
- **Map list source**: with `Mod = Mods/AdvCiv` loaded, the in-game custom-game map list reads the base BTS `PublicMaps` directory, not the mod's copy (verified in-game; AdvCiv ships its own `PublicMaps` that the list ignores).
- **Python version**: 2.4 (`python24.dll`, `CvGameCoreDLL/Python24`). No python2 exists on this Fedora host; run script tooling through the `python:2.7` container. 2.7 parses a superset of 2.4 syntax, so local checks can pass what 2.4 rejects — in-game verification stays the final gate. Known 2.5+ traps: conditional expressions (`x if c else y`), `except ... as ...`, `with`, bytes literals, `0o` octal, dict/set comprehensions. `tools/py24lint.py` (run by `check.sh`) greps for them; a script 2.4 cannot compile loads as nothing in the game - it appears in the map list but shows no custom-option dropdown and generates a bland default map.
- **Silent failures**: map-generation errors leave no log unless `LoggingEnabled = 1` in `CivilizationIV.ini` (`My Documents/My Games/Beyond the Sword/`). With logging off, a broken map script just produces a bland default-looking map. With it on, `Logs/PythonErr.log` records map-script load failures and tracebacks, append-only, no timestamps — `tools/gamelog.py` scans the bytes appended since its last check (bookmark under `~/.local/state`); `--all` scans history.
- **Preview stub duties**: the harness must supply the injected names (`true`, `false`, `NiTextOut`) and `CyMap`/`CyGlobalContext`/`CyTranslator`/`CyPythonMgr`, which all come from the exe's star-imported `CvPythonExtensions`.
- **Bonus gates**: the terrain/feature/hills/flat/latitude gates for every bonus live in the base install's `Assets/XML/Terrain/CIV4BonusInfos.xml`. The `CustomAssets` copy under Beyond the Sword is not what PublicMaps scripts read. Grep per `<Type>BONUS_...</Type>` block.
- **CvMapGeneratorUtil.py**: lives in the base Civ4 `Assets/Python`, not Beyond the Sword's `Assets/Python` (which has no such file). It holds `findStartingPlot`, `FeatureGenerator` (ice/jungle/forest placement) and `getAreas`.
- **Wine layout**: game at `.wine/drive_c/Program Files (x86)/Firaxis Games/Sid Meier's Civilization 4/Beyond the Sword/`; user files at `.wine/drive_c/users/pete/My Documents/My Games/Beyond the Sword/`; launcher `~/.local/mybin/civ.sh` (loads the AdvCiv mod).
