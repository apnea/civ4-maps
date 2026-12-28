# Isles generation enforces one island per team, not placement

> Superseded in part by [0002](0002-isles-varied-islands.md): the generation-side enforcement and the guarantees below stay, but islands are no longer strictly one per team; big ones may seat a second team.

Stock Tectonics' Islands option approximates the island count (plate count is blended with map surface) and plates merge during the simulation, while its placement step only prefers empty islands — so civs can share islands, islands can be too small to live on, and nothing guarantees ocean separation. TectonicsIsles adds an **Isles** landmass option whose generator grows one island per team to a map-scaled minimum with a hard shore-to-shore water separation, and places one team per island; the stock Islands option keeps its original generation and placement. Guaranteeing the invariant during generation was chosen over patching placement afterwards because placement cannot undo merged or undersized islands once the map exists.

## Considered options

- Placement-only fix (stock generator, stricter `findStartingPlot`): rejected — placement cannot fix merged plates or undersized islands after generation.
- Full dedicated archipelago generator replacing the script: rejected — the other landmass options would lose stock tectonic behaviour.

## Consequences

- Island shapes are controlled by growth rounds rather than the plate simulation, so the Isles option does not produce tectonic mountain chains; hills and peaks are sprinkled by dice instead.
- The generator's final minimum size is shared with placement through a module global, so generator and placement can never disagree about how small an island may be.
