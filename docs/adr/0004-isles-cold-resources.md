# Isles pays cold isles in deer and fur

Deer and fur are terrain-gated in the stock XML (deer: tundra forest only; fur: tundra or snow forest), so on an archipelago where most isles are temperate they simply have no legal ground - which is why neither appeared. Isles now treats cold ground as a resource endowment: any isle holding tundra or snow earns a pair of deer and a pair of fur on its cold tiles, with forest planted when the resource requires one (the terrain itself is never changed). Warm isles get neither; their absence there is natural scarcity, not a bug, and is exactly the competitiveness compensation the cold isle receives for its harsh climate. Fur moved out of the warm-luxury balance pass into this cold pass - it can never seed on warm ground, so the luxury pass was only producing futile attempts and log noise.

## Considered options

- Feature planting alone (the luxury pass mechanism): rejected - it cannot fix a terrain gate; furs would still be absent on warm maps.
- Converting warm ground to tundra to host furs: rejected - unnatural biomes, and it erases the climate compensation this decision is about.
- Guaranteeing deer and fur on every map: rejected - a map without cold isles cannot host them naturally; scarcity by climate is the point.
- Absolute deer-and-fur pairs on every cold isle regardless of size: rejected - a two-tundra-tile islet physically fits one pair; fur (the tradeable luxury) takes priority, deer needs a fitting isle (enough tundra beside the fur pair).

## Consequences

- The preview stub now models terrain bands and per-type terrain/feature gates read from the stock CIV4BonusInfos.xml; its checks require deer/fur pairs exactly where the ground mix allows, and treat incense (desert-gated, no deserts modelled) the same way.
- Unmodelled bonus types (minerals, seafood on land) can never pass the stub's canHaveBonus; a permissive fall-through there once let seafood extras occupy tundra and silently crowd out deer.
