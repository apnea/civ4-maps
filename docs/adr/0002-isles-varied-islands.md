# Isles varies island sizes and may seat two teams per island

The first Isles build made every island interchangeable: exactly one per team, target between 1.0x and 1.6x the minimum island size, seeds spread near-evenly. Playtesting found the maps predictable. Isles now rolls each island's target between 1.0x and 2.2x the floor, stretches some islands with peninsular spurs, nibbles others into bays, and lets placement share: an island's **capacity** is tiles / minimum size capped at 2, shuffled teams fill shuffled slots, so only genuinely large islands (at least 2x the floor) host a second team. The guarantees that keep Isles fair are unchanged: every team's island holds at least the minimum per team, shore **separation** stays at 3+ ocean tiles, and starts inside a shared island are spaced by the exe's `startingPlotRange` (via `CvMapGeneratorUtil.findStartingPlot`).

This partially supersedes [0001](0001-isles-one-island-per-team.md): its generation-side enforcement stays, its one-island-per-team invariant does not.

## Considered options

- Keep strict one-team islands, vary only shapes: rejected - the interchangeable per-team islands were the main complaint.
- Capacity cap of 3 teams: rejected - three civs on one island boxes someone in on standard maps.
- A separate landmass option for strict vs varied Isles: rejected - two code paths to maintain; the strict behaviour lives in git history.
- Wider 1.0x-3.0x size roll: rejected - the smallest island's team would start too far behind.

## Consequences

- A main island count equal to the team count no longer implies solo placement; the preview reports capacity versus teams instead of assuming one island each.
- Islands grow from 1-4 lobes that merge during growth (unfused lobes are joined by a claimable water-path isthmus), so silhouettes echo the stock script's merged plates rather than single seeded blobs; relief is a coast-distance height field scaled by a per-island ruggedness roll, not a dice sprinkle.
- Nibbling regenerates shorelines after growth, so coastal silhouettes are no longer a pure record of the growth axis.
- The absolute pole exclusion was later softened (2026-12-28): on roughly one map in three a single island may seed into a sub-polar rim (~67-79 lat) and outposts may use it rarely, so some maps get tundra-edged isles; the extreme ice-locked rows stay forbidden for all land.
