# Ember Exchange implementation

The static app uses browser ES modules. The [player guide](README.md) describes the gameplay loop and save format.

- `main.js` handles navigation, dialogue, render timers, local saves and input.
- `core.js` and `market.js` simulate the wholesale market and supply the seeded random generator.
- `town.js` manages retail lots, copper balances, daily events and merchant counters.
- `items.js` derives every good from tables: rarity, slots, classes, weapon types, stats, value and ingredients. `forge` adds other versions of a kind, such as plain or found gear.
- `crafts.js` defines professions, recipe levels and fees, timed crafts, progression, stations and repairs.
- `combat.js` owns recruitment, equipment rules, member stats, consumables and round-by-round combat.
- `art.js` draws one illustration per kind of item and colors it by rank.
- `world.js` builds and animates the scenes. `models.js` holds the shared mesh primitives and `wardrobe.js` the gear worn by characters.
- `economy.test.js` exercises wholesale behavior. `halls.test.js` covers player transactions, rank progression and dungeon outcomes. `items.test.js` checks item balance, class coverage, equipment conservation and combat stats.

Run `node --test` before merging to main. GitHub Pages serves the repository root.

## Campaign rules

The core loop: craft or buy gear, hire a party for one dungeon run, risk everything you equipped, and bring back materials for the next craft. Dungeons are a source of materials, not income.

### Rarity

Common (white), uncommon (green), rare (blue), epic (purple), legendary (orange). Rarity scales stats and value, and colors the item's border and name everywhere.

- Dungeon gear is common or uncommon and very rarely better. Each step up is about ten times rarer than the last.
- Crafted goods start at uncommon. They are mostly rare by the middle ranks and epic or legendary at Expert and Master. Costlier recipes within a rank are rarer.
- The auction house stocks materials plus rare, epic and legendary goods. It never stocks common or uncommon equipment or consumables. Merchants sell common starter goods. Players may list anything except junk.

### Classes

| Class | Armor | Weapons | Mana | Role |
| --- | --- | --- | --- | --- |
| Orc warrior | Mail and plate | Sword, axe | No | Draws attacks |
| Dwarf paladin | Mail and plate | Sword, mace | Yes | Shields allies |
| Elf ranger | Leather | Bow, gun | Yes | Ranged critical hits |
| Gnome rogue | Leather | Dagger, sword | No | Dodge and poison |
| Human mage | Cloth | Staff, wand | Yes | Burst spells |
| Troll shaman | Cloth | Staff, mace | Yes | Heals allies |

Classes can only equip their own armor and weapon types. Cloaks, goggles and trinkets fit everyone.

### Professions

| Profession | Makes |
| --- | --- |
| Cooking | Meals |
| Blacksmithing | Swords, axes, maces, daggers and mail or plate for head, chest and wrists |
| Engineering | Guns, goggles and trinkets. No body armor |
| Tailoring | Cloth for head, chest and wrists, and cloaks |
| Alchemy | Health and mana potions |
| Enchanting | Staves, wands and enchants bound to one slot |
| Leatherworking | Leather for head, chest and wrists, and bows |

Every class can fill every slot at every rank from some profession.

### Stats

Gear slots are weapon, head, chest, wrist, back and trinket. Weapon, chest and wrist each take one enchant made for that slot, and only while the slot is filled.

- Stats are attack, health, armor, critical chance, dodge and mana. Weapon enchants can add fire, frost (weakens enemy attacks) or poison (stacking damage over time).
- Mail and plate favor health and armor, leather favors critical chance and dodge, cloth favors attack and mana.
- Weapon types have distinct profiles. Swords are steady and parry, axes swing widely and crit, maces add armor, daggers crit and boost poison. No item may be both cheaper and at least as good in every stat as another item for the same class and slot.

### Dungeon runs

- A contract covers one run of one dungeon. The party leaves when the run ends. Offers are stored per dungeon and listed lowest, middle and highest level from top to bottom. A hired slot refills at the same level tier.
- Offers can be rerolled three times. Each use costs more, prices scale steeply by dungeon, and the count resets after a victory.
- A run is three waves and a boss. The party does not heal between waves. At the camp after each wave the player can feed the party to restore health. Better meals also buff the next fight.
- Health potions restore health and mana potions restore mana. The party packs both before entering. Members drink automatically when low, and the player can use one at any time during a fight.
- Loot is only awarded on victory. A wipe destroys all equipped gear, packed supplies and loot. After a victory all worn gear, including that of fallen members, returns damaged and needs paid repair before reuse.
- Victory coins roughly cover repairs plus a recipe. Hiring costs more than the coins return. The profit is in materials, especially the rare reagents that are scarce and expensive at auction.

### Balance targets

`balance.test.js` checks these with seeded simulations for every dungeon. The recommended kit grows by dungeon, from weapon, chest and head in the first to every slot with enchants from the third onward. Kits include a meal per camp and packed potions.

| Party | Win rate |
| --- | --- |
| Highest tier, full recommended kit and supplies | 65–85% |
| Middle tier, same kit | 20–45% |
| Lowest tier, same kit | 3–20% |
| Lowest tier, kit one rank better | 45–75% |
| Highest tier, common gear and no supplies | Under 5% |
| Any tier without gear | 0% |

Losing parties fall at different points. Across underpowered parties, no single wave accounts for more than 60% of wipes.

## Real-time rendering

The game maintains a single WebGL canvas. The interface calls `display` in `world.js` after state changes. The renderer only rebuilds the room when the active location, workshop stations, party composition or enemy changes. It projects nameplates from world coordinates and raycasts against the underlying meshes. `geometry.js` restores Blender object pivots after Meshopt decoding. Run `node --test` to verify the compressed mesh bounds and the gameplay tests together.
