# Ember Exchange implementation

The static app uses browser ES modules. The [player guide](README.md) describes the gameplay loop and save format.

- `main.js` handles navigation, dialogue, render timers, local saves and input.
- `patch.js` redraws panels by changing only what differs, so focus, scroll position, typed values and clicks survive. `main.js` saves in quiet moments and whenever the page is hidden.
- `core.js` and `market.js` simulate the wholesale market and supply the seeded random generator.
- `town.js` manages retail lots, copper balances, daily events, caravan work and merchant counters.
- `items.js` derives every good from tables: rarity, slots, classes, weapon types, stats, value and ingredients. `forge` adds other versions of a kind, such as plain or found gear.
- `crafts.js` defines professions, recipe levels and fees, timed crafts, progression, stations and repairs.
- `dungeons.js` holds the tables for dungeons, enemies, waves and mercenary tiers. Balance changes belong here.
- `party.js` covers offers, hiring, rerolls, equipment rules and member stats. `supplies.js` covers the belt, meals and potions, and `loot.js` the drops.
- `combat.js` plays a run round by round, from entering to victory or defeat.
- `touch.js` holds what fingers use: the item sheet, holding, and the back button of a phone. [MOBILE.md](MOBILE.md) has the decisions.
- `giving.js` keeps track of the potion that waits for someone to drink it.
- `spells.js` and `talents.js` hold the tables of the classes. `mastery.js` covers class levels, learning and loadouts, `casting.js` spells in fights, `charms.js` how they look and `school.js` their panels.
- `sounds.js` says what is heard when, and `audio.js` plays it.
- `saves.js` updates older saves.
- `art.js` finds an item's picture in the sheets under `assets/icons`.
- `combat.js` works out a round at once. `playback.js` turns it into a timeline, and `battle.js` stages it. Nothing in the scene can change a result.
- `world.js` runs the camera, input and loading, and `renderer.js` draws. [VISUALS.md](VISUALS.md) covers the art style, the model tools and the interfaces between the visual modules.
- `economy.test.js` exercises wholesale behavior. `halls.test.js` covers player transactions and rank progression. `items.test.js` checks item balance, class coverage and combat stats. `dungeons.test.js` covers contracts, supplies, outcomes, conservation of coins and items, reloads and save migration. `combat.test.js` compares seeded runs with recorded results and checks that playback ends where the rules did. After an intended balance change, record them again with `RECORD=1 node --test combat.test.js`, and runs with spells with `RECORD=1 node --test casting.test.js`. `modules.test.js` checks the imports of the browser modules. `balance.test.js` checks win rates and run costs with the seeded runs in `simulate.js`.

Run `node --test` before merging to main. GitHub Pages serves the repository root.

## Campaign rules

Start with one gold. Craft or buy gear, hire a party for one run, and use coins and materials from defeated enemies to practice professions and outfit the next party.

### Rarity

Common (white), uncommon (green), rare (blue), epic (purple), legendary (orange). Rarity scales stats and value, and colors the item's border and name everywhere.

- Dungeon gear is common or uncommon and very rarely better. Each step up is about ten times rarer than the last, from 90% common to 0.01% legendary. Higher dungeons drop higher ranks with the same odds.
- Crafted goods start at uncommon. They are mostly rare by the middle ranks and epic or legendary at Expert and Master. Costlier recipes within a rank are rarer.
- Essences come only from disenchanting. An item's average yield is always worth less than the item.
- The auction house stocks materials plus rare, epic and legendary goods. It never stocks common or uncommon equipment or consumables. Merchants sell starter goods and empty potion bottles. Monster drops are excluded from merchant stock. Players may list anything except junk.

### Classes

| Class | Armor | Weapons | Mana | Role |
| --- | --- | --- | --- | --- |
| Orc warrior | Mail and plate | Sword, axe | Rage | Tank, taunts |
| Dwarf paladin | Mail and plate | Sword, mace | Yes | Tank, shields allies |
| Elf ranger | Leather | Bow, gun | Yes | Damage, critical hits |
| Gnome rogue | Leather | Dagger, sword | Energy | Damage, dodge and poison |
| Human mage | Cloth | Staff, wand | Yes | Damage, burst spells |
| Troll shaman | Cloth | Staff, mace | Yes | Healer |

Classes can only equip their own armor and weapon types. Cloaks, goggles and trinkets fit everyone.

Roles multiply the final stats:

| Role | Health | Armor | Attack | Threat |
| --- | --- | --- | --- | --- |
| Tank | 2 | 1.8 | 0.6 | 5 |
| Healer | 0.85 | 1 | 0.8 | 1 |
| Damage | 0.65 | 1 | 1.3 | 1 |

The enemy attacks the member with the most threat and turns to another at the end of a round, once that one exceeds the target by 20%. Healing and shields cause a fifth of the threat of damage. The warrior taunts when no tank is the target, at most every four rounds.

### Professions

| Profession | Makes |
| --- | --- |
| Cooking | Meals |
| Blacksmithing | Swords, axes, maces, daggers and mail or plate for head, chest and wrists |
| Engineering | Guns, goggles and trinkets. No body armor |
| Tailoring | Cloth for head, chest and wrists, and cloaks |
| Alchemy | Health and mana potions |
| Enchanting | Staves, wands, enchants bound to one slot and the hearthstone |
| Leatherworking | Leather for head, chest and wrists, and bows |

Every class can fill every slot at every rank from some profession.

### Stats

Gear slots are weapon, head, chest, wrist, back and trinket. Weapon, chest and wrist each take one enchant made for that slot, and only while the slot is filled.

- Stats are attack, health, armor, critical chance, dodge and mana. Weapon enchants can add fire, frost (weakens enemy attacks) or poison (stacking damage over time).
- Mail and plate favor health and armor, leather favors critical chance and dodge, cloth favors attack and mana.
- Weapon types have distinct profiles. Swords are steady and parry, axes swing widely and crit, maces add armor, daggers crit and boost poison. No item may be both cheaper and at least as good in every stat as another item for the same class and slot.

### Dungeon runs

- A contract covers one run of one dungeon. The party leaves when the run ends. Every dungeon keeps its own offers and its own party, so switching neither rerolls offers nor loses anyone. Offers are listed lowest, middle and highest level from top to bottom, at 15%, 40% and 100% of the dungeon's fee. A hired slot refills at the same level tier, mostly with a role the party lacks.
- Offers can be rerolled three times per dungeon, for 10%, 30% and 80% of its fee. The count resets after a victory in that dungeon.
- A run is three waves and a boss with a camp after each wave. The party does not heal between waves. One meal per camp restores health to everyone, and meals above common add 5% attack per step of rarity to the next fight.
- The shared belt holds eight supplies. Each recruit can also equip a personal health potion and casters can equip a mana potion. Personal doses are used first and restore missing points up to the maximum. Members drink automatically when low unless the player turns that off. Any potion makes a member wait four rounds. Automatic drinking serves one member and then waits five rounds.
- Every kill pays coins and loot, even on a wipe. A wipe destroys equipped gear and supplies. After a victory all worn gear, including that of fallen members, returns damaged. Repairs cost 13% of its value, less 10% to 30% for blacksmiths.
- The first enemy pays 40% of the dungeon purse and each remaining enemy pays 20%. The first kill should cover three champions and their recommended crafted loadouts at reference prices. Cinder Chasm uses actual opening auction prices for this check. Reagents sell at auction for more than twice their value.
- Enemy strength varies by 30% to 60% from the average, so the same party does not always win. Enemies grow stronger after ten rounds, which ends every fight.

### Balance targets

`balance.test.js` checks these with seeded simulations for every dungeon, for a party with one of each role and no spells or talents. The recommended kit grows by dungeon, from weapon, chest and head in the first to every slot with enchants from the third onward. Its ranks are Novice, Apprentice, Apprentice, Journeyman, Expert and Master. Kits include a meal per camp and five potions.

| Party | Win rate |
| --- | --- |
| Highest tier, full recommended kit and supplies | 65–85% |
| Middle tier, same kit | 20–45% |
| Lowest tier, same kit | 3–20% |
| Lowest tier, kit one rank better (Master masterworks in the last dungeon) | 45–75% |
| Highest tier, common gear and no supplies | Under 5% |
| Any tier without gear | 0% |
| Highest tier without a tank | 8–50% |
| Highest tier without a healer | 40–65% |

Spells and talents at a typical class level add 10 to 20 points for the highest tier on average, up to 33 for the middle and 35 for the lowest, and no learned party wins more than 95%. No single spell gains 15 points or more. Every talent point changes something a player can see.

Losing parties fall at different points. Across underpowered parties, no single wave accounts for more than 60% of wipes.

## Real-time rendering

The game maintains a single WebGL canvas. The interface calls `display` in `world.js` after state changes. The renderer only rebuilds the room when the active location, workshop stations, party composition, enemy or camp changes. It projects nameplates from world coordinates and raycasts against the underlying meshes. Each place loads its own files and frees them on leaving.
