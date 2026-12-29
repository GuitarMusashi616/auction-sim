# Ember Exchange implementation

The static app uses browser ES modules. The [player guide](README.md) describes the gameplay loop and save format.

- `main.js` handles navigation, dialogue, render timers, local saves and input.
- `core.js` and `market.js` simulate the wholesale market and supply the seeded random generator.
- `town.js` manages retail lots, copper balances, daily events and merchant counters.
- `crafts.js` defines products, recipes, timed crafts, progression, stations and repairs.
- `combat.js` owns recruitment, equipment, consumables and round-by-round combat.
- `economy.test.js` exercises wholesale behavior. `halls.test.js` covers player transactions, rank progression and dungeon outcomes.

Run `node --test` before merging to main. GitHub Pages serves the repository root.
