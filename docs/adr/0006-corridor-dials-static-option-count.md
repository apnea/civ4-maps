# Corridor dials use a static option count, inert on other landmasses

TectonicsPlus declares four custom map options: landmass, climate, and
two Corridors-only dials (Constraint, Water). The dials are visible on
every landmass but only read by the Corridors generator; the dialogue
count never varies at runtime.

## Problem

The dials should only exist while Corridors is the selected landmass.
The obvious implementation - `getNumCustomMapOptions` returning 2 or 4
depending on `getCustomMapOption(0)` - breaks the dialogue: after a
selection change the exe re-renders, re-queries every hook, and passes
**-1** (unset) for options whose value it has not pinned yet, so the
count collapses to the non-Corridors value mid-dialogue, the Water row
(index 3) disappears, and bindings shift under the user's selections,
which then revert to defaults (verified with a file-logging debug build
of every hook query, 2026-12-29; see `docs/game-environment.md`).

## Decision

Static option count of 4. Constraint and Water stay visible but inert
on other landmasses; both are prefixed "Corridor" so the scoping is
visible to the player, and only `voronoiCorridorsMap` reads options 2
and 3.

## Considered options

- Dynamic count keyed on the landmass: rejected - desyncs bindings as
  described above; observed in game.
- `getNumHiddenCustomMapOptions` (Boreal/Highlands pattern) with a
  dynamic hidden count: rejected - same re-query hazard as the dynamic
  count; hidden semantics for this case are unverified in game.
- Merging Constraint and Water into one combined preset dropdown to fit
  a static count of 3: rejected - the dials are independent knobs
  (constraint scales the wall network, water scales the sea share);
  presets would drop nine combinations to three.

## Consequences

- Other landmasses render two inert dropdowns. Cosmetic only; no
  generator besides Corridors reads options 2 and 3.
- Any future Corridors-only option extends the same pattern: declare it
  always, prefix its name, ignore it elsewhere.
- The preview harness passes all four options (`--constraint`,
  `--water`); its option list must stay in sync with the script's
  declared count.
