# Isles endows minerals per isle and pushes its climate poleward

Playtesting on a huge 10-player map found a northern isle with one luxury (dye), no forge metals, no stone or marble, and - despite pack ice on its shore - no tundra: stock Tectonics' climate bands paint rim latitudes plains, not arctic ground, and none of the hill-gated or construction resources were covered by a balance pass, so small isles depended entirely on the default placer's per-area share. Three changes, Isles-only: the climate model amplifies latitude by a fifth (a rim isle at 67 deg comes out tundra/snow, which is also the ground its deer/fur/silver compensation needs); a mineral pass gives every main isle a forge-metal pair (gold, silver or gems - whichever ground fits, silver on the cold isles) and a stone-or-marble pair; and a luxury coordination pass tops up any main isle left with fewer than four luxury copies. Warm luxuries place on flat tiles first so wine does not squat on the hills gold needs, and the cold pass keeps deer/fur off hills for the same reason. Feature planting never changes terrain, and the exe's own canHaveBonus latitude ranges (wine 20-50, ivory 0-40, spices 0-60, deer 30-90) bound what the passes can force.

## Considered options

- Rely on the default placer for minerals: rejected - per-area shares starve small isles, which was the complaint.
- Global terrain-scarcity honesty for metals like fur: rejected - every hill can host some metal (gems take planted jungle on grass hills), so an isle with hills but no metals is always a bug, not scarcity.
- Pair-or-nothing for minerals: rejected - a lone gold still carries the forge boost; pairs are the luxury rule because happiness copies must be tradeable.
- Colder map by shifting the whole tropical band: rejected - multiplying latitude keeps the equator untouched and only widens the cold end.

## Consequences

- The preview stub models hills, peaks and all five mineral gates; its checks require every main isle to hold metals (where it has hills), stone/marble (where ground allows) and at least one luxury pair, with the coordination pass aiming at four copies.
- Mineral singles are intended (no lone-copy rule applies to them); luxury singles remain taken back or fixed.
- Cold isles on maps where the rim rolled keep their compensation chain: tundra ground brings deer, fur and now silver.
