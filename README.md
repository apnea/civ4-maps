# civ4-maps

Map scripts for Civilization IV: Beyond the Sword, built to play as islands
locked away from your neighbours until Astronomy.

## TectonicsIsles

A map script offering a ninth landmass option, **Isles**, alongside the
stock choices:

- **One island per civilization** (or per team, if you play team games) —
  no shared starts, no stranded civs on barren rocks.
- **Islands spaced apart** by at least three ocean tiles, so nobody can
  reach you before Astronomy.
- **Outpost islands** scattered in between: tiny one-city bases with a
  guaranteed seafood bonus, worth grabbing as you expand by sea.
- Fair starts: every main island gets the same minimum size, scaled with
  map size (bigger maps, bigger islands).

The stock **Islands** option is still there, untouched.

## Install

Copy `maps/TectonicsIsles.py` into your Beyond the Sword `PublicMaps`
directory, e.g.

    .../Sid Meier's Civilization 4/Beyond the Sword/PublicMaps/

Then pick **TectonicsIsles** as the map script and **Isles** as the
landmass type in custom game. Works with mods (tested with AdvCiv).

## Development

Scripts live in `maps/` with a local previewer and syntax gate — see
`AGENTS.md` and `docs/engineering-log.md` if you want to tinker.
