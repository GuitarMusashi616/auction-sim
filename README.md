# Ember Exchange

[Play on GitHub Pages](https://guitarmusashi616.github.io/auction-sim/)

A single-player fantasy trading and crafting game with five destinations with real-time 3D scenes. Use a desktop browser with WebGL 2 enabled. Serve this directory with `python3 -m http.server 8080`. Run `node --test` with Node 22 or later. The main branch publishes through GitHub Pages.

## Getting started

- Drag to orbit the camera, scroll to zoom, and double-click empty space to reset. Travel with keys 1 through 5. Right-click or press Escape to clear a selection or step back. Select a character or station by clicking the model or its name.

- Click a character to talk. Start with two professions. The Forge Hall teaches Cooking, Blacksmithing, Engineering and Leatherworking. The Arcane Hall teaches Tailoring, Alchemy and Enchanting. Any two of the seven professions can be your starting pair.
- You start with 25 silver. Buy the stew recipe from Pippa and visit Ivy for grain and wild herb. Click the workshop cauldron to cook. Only learned recipes appear at stations.
- Each rank offers four to eight paid recipes. Two are available immediately and the rest unlock over the next 30 skill points. Starred masterworks cost the most and are the strongest. From Journeyman they need a rare reagent, but you can always train without them. Orange always gives one skill point, yellow has an 85% chance, green has a 50% chance and gray gives no points.
- Train Apprentice at 50 skill for 25 silver, Journeyman at 100 for 75 silver, Expert at 150 for 2 gold and Master at 200 for 5 gold. The trainer reveals each rank’s recipes after training.
- Every four completed crafts or new dungeon tier unlocks a profession slot, up to six, using the higher of those two totals.
- Press B to open your backpack. Prepare one meal and two potions before combat. Food buffs the entire party. Health potions trigger when someone falls below 55% health. Mana adds damage to the next attack.
- Border colors show rarity: white common, green uncommon, blue rare, purple epic and orange legendary.
- A party holds three mercenaries. Recruits start unarmed, and each class uses its own armor and weapon types. Select Equip to fill six slots. Weapon, chest and wrist each take an enchant while filled, and removing the item returns both. Tarn sells common starter gear for every class.
- Armor reduces hits and dodge avoids them. Critical hits deal double damage. Fire adds damage, frost weakens enemy hits and poison builds up each round. Casters spend mana for stronger attacks. Axes and guns swing widely while swords stay steady.
- Fallen mercenaries leave damaged gear. Repair it at Tarn’s counter or at your forge. Each fight awards loot immediately, even if the party later falls.
- Hover or focus an item for details. Click its tile to buy or sell one at a merchant. Caravan work at the counter pays eight silver once per market tick.
- The auction house stocks materials and rare or better goods. You can list anything except junk. Auction tiles show the price of one unit. Choose an item, set a quantity and buy. The order fills from the cheapest units first and splits lots when needed. You can also bid on whole lots.

## Economy and saves

Wholesale NPCs gather, produce and trade in silver. Their prices and outstanding demand inform retail lots. Additional goods use reference prices. The retail market uses copper, with 100 copper per silver and 100 silver per gold. Rival counts influence the probability of being outbid. Direct purchases and buyouts are immediate. Direct purchases skip lots holding your bid. Player listings sell to simulated buyers whose offers depend on value and demand. Unsold lots and losing bids return on settlement.

Menu sliders control transaction speed and the target number of lots. At 1× the market ticks every 30 seconds and bids and listings settle after two ticks. Empty shelves refill gradually over 10 minutes for materials, 15 for rare goods, 30 for crystals, epic and legendary goods, and 60 for reagents. Higher volume adds supply gradually. The game processes up to 30 simulated minutes on return.

The campaign uses the browser key `ember-exchange-v3`. Older saves stay in the browser untouched and are not imported. There is no account or cloud sync.

## Graphics

The checked-in game runs directly from the repository. Blender and npm are only needed when changing the models or rebuilding the graphics bundle. Run `npm ci` and `npm run build` to bundle Three.js and Meshopt into `assets/engine.js`. License notices are in [THIRD-PARTY.txt](assets/THIRD-PARTY.txt).

The [Blender sources](models/) generate four mesh libraries. Use a fresh background Blender 5.3 process for each script. They clear the current scene. Copy the Python sources into an empty working directory and run the following there, with Blender on your path.

```sh
for kit in actors halls props decor; do
  blender --background --factory-startup --python-exit-code 1 --python "$kit.py"
  npx --yes @gltf-transform/cli@4.5.1 meshopt "$kit.glb" "$kit.compressed.glb"
done
```

Each script outputs an editable Blender file and a GLB. Copy the compressed files into `assets/` under the original kit names, for example `actors.glb`. The scripts also work through Blender MCP's execute_blender_code tool when the working directory contains the five Python files. Use the Color attribute to see vertex paint in Blender. The web renderer assembles and animates the parts at runtime.
