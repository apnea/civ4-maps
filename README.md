# civ4-maps

A workspace for iterating on Civilization IV: Beyond the Sword map
scripts: edit outside the game, check without launching it, deploy in
one command, then verify in game.

## The loop

1. Edit a script in `maps/` (Civ4 embeds Python 2.4; nothing here
   needs anything newer).
2. `./preview.sh --size standard --players 6 --check` — renders the
   generated map as ASCII in seconds, no game launch, with
   map-specific invariant checks.
3. `./deploy.sh` — syntax-gates every script and copies `maps/` into
   the game's `PublicMaps` directory. The game directory is a deploy
   target, never a workspace.
4. Launch the game, generate the map, look at it, commit.

`docs/engineering-log.md` records knobs and verification numbers,
`docs/game-environment.md` the verified facts about the game's Python,
`docs/adr/` the design decisions.

## Maps so far

- `TectonicsIsles.py` — a ninth landmass option, **Isles**: one island
  per civilization, kept apart until Astronomy, with small one-city
  outpost islands (guaranteed seafood) in between. The stock Islands
  option stays stock.
- Earlier forks of the stock Tectonics script from before the repo
  existed.

To play, copy any `maps/*.py` into your Beyond the Sword `PublicMaps`
directory and pick it in the custom game screen. Works under mods
(tested with AdvCiv).
