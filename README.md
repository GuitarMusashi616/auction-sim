# Ember Exchange

[Play on GitHub Pages](https://guitarmusashi616.github.io/auction-sim/)

A single-player fantasy trading and crafting game with six illustrated locations. Serve this directory with `python3 -m http.server 8080`. Run `node --test` with Node 22 or later. The main branch publishes through GitHub Pages.

## Getting started

- Click a character to talk. Start with two professions. Pippa teaches cooking and Brom teaches blacksmithing. Tailoring is in the second wing.
- Visit Ivy for grain and wild herb. Click the workshop cauldron to make stew. Return to Pippa at level 2 to train Apprentice and buy the next recipe.
- Every four completed crafts or new dungeon tier unlocks a profession slot, using the higher of those two totals. Alchemy and enchanting open at three slots.
- Press B to open your backpack. Prepare one meal and two potions before combat. Food buffs the entire party. Health potions trigger when someone falls below 55% health. Mana adds damage to the next attack.
- A party holds three mercenaries. Equip each with a weapon, armor and a rune. Fallen mercenaries leave damaged gear. Repair it at Tarn’s counter or at your forge. Each fight awards loot immediately, even if the party later falls.
- Work a day at the guild if short on funds. Auction settlement and restocking happen when advancing the day. Crafting and combat run in real time.

## Economy and saves

Wholesale NPCs gather, produce and trade in silver. Their prices and outstanding demand inform daily retail lots. Additional goods use reference prices. The retail market uses copper, with 100 copper per silver and 100 silver per gold. Rival counts influence the probability of being outbid. Buyouts are immediate. Player listings sell to simulated buyers whose offers depend on value and demand. Unsold lots and losing bids return at dawn.

The new campaign uses the browser key `ember-exchange-v2`. The original save is untouched and is not imported. There is no account or cloud sync.
