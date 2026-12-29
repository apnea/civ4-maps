# civ4-maps

A workspace for iterating on Civilization IV: Beyond the Sword map
scripts: edit outside the game, check without launching it, deploy in
one command, then verify in game.

## The loop

1. Edit a script in `maps/`. The game embeds Python 2.4, so scripts
   must stay 2.4-clean.
2. `./preview.sh --size standard --players 6 --check` — runs the
   script's generator against a stubbed Civ4 interface and renders the
   map as ASCII in seconds. This, and every syntax check, runs Python
   inside a Docker container: Python 2.7 stands in for the game's 2.4,
   close enough to catch real syntax errors without installing an
   ancient interpreter. Docker is the only dependency.
3. `./deploy.sh` — runs that syntax gate, then copies `maps/` into the
   game's `PublicMaps` directory. The game directory is a deploy
   target, never a workspace.
4. Launch the game, generate the map, look at it, commit. A few 2.4
   quirks only surface in game, which is what step 4 is for.

## Platform

Built on Linux with the game installed through Wine. Dependencies:

- **Docker** — the syntax gate and previewer run Python 2.7 in a
  container as a stand-in for the game's Python 2.4.
- **bash + rsync** — for `deploy.sh`.
- **A Wine-installed game** — `deploy.sh` copies into the default
  prefix's `PublicMaps`; point it anywhere else (a Windows install
  path, for example) with `CIV4_PUBLICMAPS=/path/to/PublicMaps`.

Windows is untested: the Docker-based steps should work under Docker
Desktop or WSL2, with paths adjusted accordingly.

`docs/engineering-log.md` records knobs and verification numbers,
`docs/game-environment.md` the verified facts about the game's Python,
`docs/adr/` the design decisions.

## Maps so far

- `TectonicsPlus.py` — forked from the brilliant Tectonics.py by
  Laurent Di Cesare: a ninth landmass option, **Isles** which is a
  varied archipelago kept apart until Optics/Astronomy. Island sizes
  and shapes roll widely around a fair per-team floor, and islands
  big enough seat a second team; small one-city outpost islands
  (guaranteed seafood) sit in between. Every main isle is endowed
  with forge metals, stone or marble, and tradeable luxury pairs,
  and cold isles get deer and fur — the stock Islands option stays
  stock. The tenth option, **Corridors**, is a Lakes-style land map
  whose continental plate seams are walled by ridges of peaks, with
  1-2 punched passes per seam — constrained unit movement, measured
  by the preview checker (reachability, detour ratio). Teams seat
  one per walled region; every pass carries a strategic bonus or a
  goody hut. A **Corridor Constraint** dial (Low/Medium/High, third
  map option) scales the network: Low = few walls, wide-open terrain
  (mean detour ~1.2); High = dense wall grid, one gate per seam
  (~2.2); Medium in between (~1.8). A **Corridor Water** dial
  (Low/Medium/High) sets the share of the map under water — Medium
  aims at Lakes' 30%; both dials show only when Corridors is the
  selected landmass, which is also the default.
- Earlier forks of the stock Tectonics script by Laurent Di Cesare,
  predating the repo. All share his plate-tectonic core; each varies
  one knob:

  - `TectonicsGemini.py` — terrain tuned for more mountains: subduction
    fires sooner and uplifts harder, fault lines triple, peaks erode
    and downgrade less. The intent is delineated regions walled by
    ranges, forcing unit movement into corridors between them.
  - `TectonicsGeminiBonus.py` — Gemini plus an `addBonusType` hook that
    over-densifies resources (roughly one extra per 300 plots). The
    intent is faster games: no growth stalls waiting on a bonus.

To play, copy any `maps/*.py` into your Beyond the Sword `PublicMaps`
directory and pick it in the custom game screen. Works under mods
(tested with AdvCiv).
