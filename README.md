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

- `TectonicsIsles.py` — forked from the brilliant Tectonics.py by
  Laurent Di Cesare: a ninth landmass option, **Isles** which is a
  varied archipelago kept apart until Optics/Astronomy. Island sizes
  and shapes roll widely around a fair per-team floor, and islands
  big enough seat a second team; small one-city outpost islands
  (guaranteed seafood) sit in between. Every main isle is endowed
  with forge metals, stone or marble, and tradeable luxury pairs,
  and cold isles get deer and fur — the stock Islands option stays
  stock.
- Earlier forks of the stock Tectonics script by Laurent Di Cesare,
  predating the repo. All share his plate-tectonic core; each varies
  one knob:

  - `Tectonics_2.py` — two-line change: triple the continental plates
    and nearly double the sea plates. Smaller landmasses, more islands.
  - `TectonicsGemini.py` — terrain tuned for more mountains: subduction
    fires sooner and uplifts harder, fault lines triple, peaks erode
    and downgrade less. The intent is delineated regions walled by
    ranges, forcing unit movement into corridors between them.
  - `TectonicsGeminiBonus.py` — Gemini plus an `addBonusType` hook that
    over-densifies resources (roughly one extra per 300 plots). The
    intent is faster games: no growth stalls waiting on a bonus.
- `FracturedIsles.py` — the plate simulation builds the world (organic
  silhouettes, Gemini collision mountains) and Isles fairness
  techniques repair the outcome: separation enforced by trimming and
  relabelling until every channel is 3+ ocean tiles, floors grown or
  fresh islands sown until every team has a seat (one or two per
  island), peaks capped at a quarter of each main, polar ice rows
  stripped, and the full Isles endowment (seafood outposts, goody
  huts, luxury/mineral/cold balance). Default landmass option
  "Fractured Isles"; the Isles and stock options keep their behaviour.

To play, copy any `maps/*.py` into your Beyond the Sword `PublicMaps`
directory and pick it in the custom game screen. Works under mods
(tested with AdvCiv).
