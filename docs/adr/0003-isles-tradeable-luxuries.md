# Isles balances luxuries for trade after placement

On Isles maps the exe's default bonus placer shares each luxury by area size, so small islands get none, and the variant's random extras pass scattered lone copies map-wide - the uneven spread and the vanished Dye came from these. Isles now skips the random extras for the eight happy luxuries (Dye, Incense, Silk, Spices, Wine, Sugar, Fur, Ivory; unknown ids in a mod are skipped) and runs a per-type balance pass after the default placer: any isle holding a lone copy gets a second (a lone luxury cannot be traded away without losing its happiness), a type hosted by fewer than two main isles is seeded onto more, empty main isles earn a pair at 1-in-4 per type, luxury-less outposts earn a trade-station pair at 1-in-10, and when a type has no legal plot anywhere (feature-gated types on feature-poor maps) the pass plants a forest or jungle to create one, restoring the original feature on failure. Seeding respects a luxury capacity of tiles/3 per isle (minimum one pair) so tiny maps drop types by scarcity rather than drowning in luxuries.

## Considered options

- Keep default placer plus random extras: rejected - that produced the complaint.
- Replace the exe placer wholesale for all bonus types: rejected - rewrites seafood and monetary placement that already work, and hides stock behaviour for the other landmass options.
- Identical luxury sets on every isle: rejected - kills the trade economy Isles is built around.
- Absolute no-type-dropped guarantee on every map size: rejected - a duel map physically cannot carry eight types twice; scarcity there is honest, and the checker judges absence against map capacity.

## Consequences

- The balance pass runs inside `addBonusType`, once per luxury type in XML order; it can only coordinate within a type, so cross-type totals are governed by the capacity cap rather than exact bookkeeping.
- The preview stub models areas, features and a dye-like feature gate, and fails on absent types, fixable lone copies and mains without luxuries; tiny maps report dropped types as notes.
