# Ember Exchange

[Play on GitHub Pages](https://guitarmusashi616.github.io/auction-sim/)

A single-player fantasy trading and crafting game with six destinations with real-time 3D scenes. It needs a browser with WebGL 2 and runs on computers and phones. Tablets get the computer version. Serve this directory with `python3 -m http.server 8080`. Run `node --test` with Node 22 or later. The main branch publishes through GitHub Pages.

## Getting started

- Drag to orbit the camera, scroll to zoom, and double-click empty space to reset. Travel with keys 1 through 6. Right-click or press Escape to clear a selection or step back. Select a character or station by clicking the model or its name.

- Click a character to talk. Start with two professions. The Forge Hall teaches Cooking, Blacksmithing, Engineering and Leatherworking. The Arcane Hall teaches Tailoring, Alchemy and Enchanting. Any two of the seven professions can be your starting pair.
- You start with 1 gold (100 silver). Buy the stew recipe from Pippa and get grain and wild herb at the auction house. Ivy sells empty bottles for Alchemy in Market Square. Each potion takes one bottle. Click the workshop cauldron to cook. Only learned recipes appear at stations.
- Each rank offers four to eight paid recipes. Two are available immediately and the rest unlock over the next 30 skill points. Starred masterworks cost the most and are the strongest. From Journeyman they need a rare reagent, but you can always train without them. Orange always gives one skill point, yellow has an 85% chance, green has a 50% chance and gray gives no points.
- Train Apprentice at 50 skill for 25 silver, Journeyman at 100 for 75 silver, Expert at 150 for 2 gold and Master at 200 for 5 gold. The trainer reveals each rank’s recipes after training.
- Every four completed crafts or new dungeon tier unlocks a profession slot, up to all seven, using the higher of those two totals.
- Craft all makes as many as your ingredients allow in the time of one craft. Every item rolls for its own skill point.
- Press B to open your backpack and S to open the spell book.
- Border colors show rarity: white common, green uncommon, blue rare, purple epic and orange legendary.
- Hover or focus an item for details, what a merchant pays, its auction value and the cost of its materials. Click its tile to buy or sell one at a merchant, or sell the whole stack. Caravan work at the counter pays eight silver once per market tick.
- The auction house stocks materials and rare or better goods. You can list anything except junk. Auction tiles show the price of one unit. Choose an item, set a quantity and buy. The order fills from the cheapest units first and splits lots when needed. You can also bid on whole lots. When you sell, the opening bid and buyout follow the quantity.

## Phones

- Tap an item to see its details, with a button to buy, sell, equip, pack or repair it. The sheet stays open, so several units take one tap each. Tap beside it or swipe it down to close it.
- At the auction and in fights a tap acts at once. Hold an item there to see its details. Tap a card in a fight to read about threat, shields and spells.
- Drag with one finger to turn the camera, pinch to zoom and double-tap to reset.
- The back button or gesture of the phone closes what is open, one step at a time, and then leaves the page.

## Enchanting and the hearthstone

Enchanters disenchant gear at the runic altar. It destroys the item, takes a few seconds, raises the skill and leaves essences, which every rune, sigil and seal needs. Nobody sells essences and no monster drops them. Better gear needs more skill and leaves more and better essences.

A hearthstone brings a party home from any camp with its gear, supplies, coins and loot. The gear needs repair, the dungeon does not count as cleared, and the next stone works after 30 minutes. The auction house sells one at a time for several gold, and enchanters make them at skill 230.

## Classes

- Every class has a level of its own, up to 20. It grows with each enemy beaten while a recruit of the class is in the party, even if the run fails later.
- Trainers in the Class Hall teach seven spells for each class, with three ranks. The Vanguard wing has the warrior and paladin, Mystic the mage and shaman, and Shadow the ranger and rogue. The spell book shows what you have learned.
- Give spells to a recruit in the equipment panel. Slots open at recruit levels 1, 8, 15, 25 and 31. In a fight, recruits use the first spell that is ready and helps, every other turn at most.
- Warriors pay with rage, which grows when they attack or are hit. Rogues start with full energy that returns quickly. The others use mana.
- Each class level gives a talent point for the tree at the trainer. Points cost a little more each time. A reset is free, but the coins stay spent.

## Dungeons

Every kill earns coins and materials. In Cinder Chasm, three champions cost 9 silver and the opening imp pays 48 silver. Use the drops to practice your professions and outfit the next party.

1. **Choose** a dungeon. The list shows mercenary levels and the recommended gear. A victory unlocks the next one.
2. **Recruit** up to three mercenaries for one run. The top offer is the cheapest and lowest level, the bottom one the most expensive and highest. New offers cover a tank, a healer and damage. Each dungeon keeps its own offers and party. Three rerolls get more expensive each time and come back after a victory there. Dismissing returns gear but not the fee.
3. **Equip** them. Click a recruit in the portal hall to change their gear and spells. Each class uses its own armor and weapon types. Weapon, chest and wrist each take an enchant while filled. Tarn sells common starter gear for every class.
4. **Pack** up to eight shared meals and potions. Use Party → Equip to reserve one health potion per recruit and one mana potion per caster.
5. **Fight** three waves and a boss. Fallen members stay down for the rest of the run.

Entering leads through the portal. Click or press a key to skip the walk. In a round, each hero attacks in turn and then the enemy strikes. The speed button plays rounds up to three times faster. If your system asks for reduced motion, the camera stays still and flashes are left out.

There is a camp after each wave, and nobody heals for free. One meal per camp restores health to everyone, and meals above common also raise attack in the next fight. Health and mana potions work at camp and in fights. Click a potion under a recruit to use their own dose, or click a shared potion and then the member who should drink it. Click the potion again, press Escape or right click to cancel. Potions refill missing points up to the current maximum. After any potion a member waits four rounds, and a camp ends the wait. Auto potions draw from personal slots first, save one member at a time and then pause for five rounds, so handing them out yourself works better.

Enemies attack whoever has the most threat. Damage and healing build it up, and tanks build it five times as fast. The bar on each card shows how close a member is to becoming the target. A warrior can taunt an enemy back.

| Class | Role | Skill |
| --- | --- | --- |
| Orc warrior | Tank | Taunts enemies and shrugs off part of each hit |
| Dwarf paladin | Tank | Shields whoever is under attack |
| Troll shaman | Healer | Heals the weakest ally |
| Elf ranger | Damage | Aimed shots with a high critical chance |
| Human mage | Damage | Spells that ignore armor |
| Gnome rogue | Damage | Dodges and poisons |

Tanks have much more health and armor and hit weakly. Damage dealers hit hard and fall quickly when attacked.

Paladins, shamans, rangers and mages spend mana on their skill and hit weakly without it. Armor reduces hits and dodge avoids them. Critical hits deal double damage. Fire adds damage, frost weakens enemy hits and poison builds up over a few rounds. Each enemy has a trait, such as armor, poison or attacks on the whole party, and its strength varies from run to run.

**Victory** brings home coins, materials, leftover supplies and all worn gear. That gear is damaged and must be repaired at Tarn’s counter or your forge before you can use or sell it. Repairs cost a share of the item’s value, and blacksmiths pay 10% to 30% less. Bosses drop crystals and the rare reagents that cost far more at auction. Dropped gear is mostly common.

**Defeat** destroys worn gear, enchants and supplies. You keep all coins and loot from defeated enemies, and caravan work always pays for a new start. Reloading the page resumes a run where it was.

## Economy and saves

Wholesale NPCs gather, produce and trade in silver. Each wholesale silver maps to a retail reference price of 10 copper before demand, discounts and markups. Additional goods use reference prices. The retail market uses copper, with 100 copper per silver and 100 silver per gold. Rival counts influence the probability of being outbid. Direct purchases and buyouts are immediate. Direct purchases skip lots holding your bid. Player listings sell to simulated buyers whose offers depend on value and demand. Unsold lots and losing bids return on settlement.

Menu sliders control transaction speed and the target number of lots. At 1× the market ticks every 30 seconds and bids and listings settle after two ticks. Empty shelves refill gradually over 10 minutes for materials, 15 for rare goods, 30 for crystals, epic and legendary goods, and two hours for reagents, which sell at more than twice their value. Higher volume adds supply gradually. The game processes up to 30 simulated minutes on return.

The campaign uses the browser key `ember-exchange-v3`. Saves from before the dungeon rework keep their party, gear and prepared supplies, and any fight in progress is called off. Saves from older versions stay in the browser untouched and are not imported. There is no account or cloud sync.

## Sound

Music and sounds start with the first click or key. The menu has separate volumes for music and effects, and the speaker button beside your coins mutes everything. The choice is stored apart from the save, under `ember-exchange-sound`.

`sounds.js` says which sound belongs to which move, item, monster and place, and `audio.js` plays them. Loops carry 0.25 seconds of overlap at both ends, and `time` in `sounds.js` is the exact length of one pass. Everything is CC0 and listed in [THIRD-PARTY.txt](assets/THIRD-PARTY.txt). Keep `assets/audio` under 14 MB.

## Graphics

`combat.js` works out a whole round at once and lists what happened. `playback.js` turns that list into a timeline, `battle.js` stages it, `moves.js` holds the attacks and `effects.js` the particles and light.

The checked-in game runs directly from the repository. Blender and npm are only needed when changing the models or rebuilding the graphics bundle. Run `npm ci` and `npm run build` to bundle Three.js and Meshopt into `assets/engine.js`. License notices are in [THIRD-PARTY.txt](assets/THIRD-PARTY.txt).

The [Blender sources](models/) need Blender 5.3 and Node. `tools/blender.sh models/<name>.py` runs one in a fresh background Blender, compresses the result and copies it into `assets/`.

- `halls_surfaces.py` paints the tiling surfaces that every hall shares. It reads CC0 scans from Poly Haven, 1K JPG, named like `dark_wood_diff_1k.jpg`, in the folder `textures` under `EMBERFALL_SOURCES`. The list is at the top of the script.
- `halls_auction.py`, `halls_guild.py`, `halls_workshop.py`, `halls_market.py`, `halls_gate.py`, `halls_classes.py` and `halls_stations.py` build the places. `halls_kit.py` and `halls_pieces.py` hold the shapes they are made of. Cycles bakes the light into the vertices, so a graphics card helps.
- `people.py` makes the heroes and the townsfolk: `KEEP=1 tools/blender.sh models/people.py && models/people_pack.sh`. It reshapes the CC0 bodies listed in [THIRD-PARTY.txt](assets/THIRD-PARTY.txt), which belong in the folders `bodies` and `clips` under `EMBERFALL_SOURCES`. `people_faces.py` says who they are, `people_wear.py` sews their clothes and `people_clips.py` moves them. A full run takes about half an hour. `WHO=orc,elf` builds only some of them. `people_split.mjs` cuts the packed people into a file for each person and each paint.
- `gear.py` models weapons and everything worn: `tools/blender.sh models/gear.py 1536`. [icons.py](models/icons.py) renders the same models into the sheets in `assets/icons`. Its first lines explain how to refresh the list of items. [icons_spells.py](models/icons_spells.py) does the same for spells and talents.

Style, conventions and interfaces are in [VISUALS.md](VISUALS.md). `node tools/shoot.mjs script.mjs` opens the game in headless Chromium for screenshots.

The browser places the models, adds flames, lamps, sky and people, and draws the picture in `renderer.js`. The menu has a graphics setting. Automatic starts at the highest level and settles within a few seconds on slow computers. It never goes back up by itself. The choice is stored apart from the save, under `ember-exchange-graphics`.
