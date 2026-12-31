# Gameplay update

Working plan for the parallel tracks. It is folded into PLAN.md and README.md and deleted after the merge. Each track owns the functions listed under it. Where a track needs something from another, the names below are fixed.

## A. Roles, threat and potions (rules)

Owns `combat.js`, `party.js`, `supplies.js`, `dungeons.js`, `simulate.js`, `playback.js`, `balance.test.js`, `combat.fixture.json`, the `classes` table in `items.js`, and the threat and cooldown marks in `battle()` and `gauges()` of `main.js`.

- Every class has a role: tank (warrior, paladin), healer (shaman), damage (ranger, mage, rogue). `classes[i].duty` is `'tank' | 'healer' | 'damage'`. The existing `role` stays as the description of the skill.
- Tanks have clearly more health and armor and deal little damage. Damage dealers hit clearly harder and die fast when attacked. The healer is fragile and keeps the tank up.
- Threat is a number that builds up during a wave, `m.threat`. Damage dealt and healing done add to it. Tanks multiply theirs, and the warrior's guard is a real taunt. The enemy attacks whoever has the most threat, and another member has to exceed the leader by a margin to pull it away. Sweeps still hit everybody. Threat starts anew each wave, with the tank in front.
- `s.fight.focus` is the index of the member the enemy will attack next. The cards show each member's role, a threat bar and who is targeted.
- The three offers always cover all three roles. A refill after a hire favors a role the party lacks. A player can still hire any mix.
- Potions have a cooldown in rounds instead of the limit of one per kind and wave. Drinking starts it for that member. Automatic drinking also has its own cooldown for the whole party, so it saves one member at a time and playing by hand is better. Camps clear cooldowns. `thirsty(m, slot)` stays the one test for whether a member may drink now, and `drink(s, i, m)` and `personal(s, i, slot)` keep their signatures. `cooldown(m)` returns the rounds left.
- The balance targets in PLAN.md hold for a party with one of each role. A party without a tank does clearly worse but can win. So does one without a healer. Every class is worth hiring within its role.

## B. Crafting and selling

Owns `cast`, `finish` and `recipe` in `crafts.js`, `shop` and `list` in `town.js`, and `cookbook`, `store`, the selling half of `exchange`, `inspect`, `compare` and the `#progress` bar in `main.js`.

- Craft all, with the number it will make. The whole batch takes the time of one craft. Every item rolls for its own skill point at the skill reached so far. `s.cast = { id, start, end, qty }`, where a missing `qty` means 1. Action name `castall`.
- The opening bid and buyout follow the quantity: twice the quantity, twice the price. Prices the player typed keep their price per unit. An All button fills in everything held.
- Merchants buy a whole stack as well as one.
- Every item tooltip shows what a merchant pays and what it is worth at auction. For something craftable it also shows what the materials are worth.

## C. Enchanting, hearthstone and retreat

Owns the item tables in `items.js` (except `classes`), `loot.js`, `saves.js`, `shelves` in `town.js`, `art.js`, `assets/icons`, `models/icons*.py`, `items.test.js`, and new functions `disenchant` in `crafts.js` and `retreat` in `combat.js`.

- Five enchanting materials, one per rank, that come only from disenchanting. No merchant, auction or monster offers them. Every rune, sigil and seal needs them. Staves and wands do not, so an enchanter can always practice.
- Disenchanting destroys a piece of equipment in the backpack. It needs the Enchanting profession and takes time. Better gear gives better and more materials but needs a higher Enchanting skill. It raises the skill by the same colors as recipes. `s.cast = { id, start, end, salvage: true }`, and `finish` hands such a cast to a function of its own. Action name `disenchant`, panel `disenchant` at the runic altar.
- The hearthstone: `goods.hearthstone`, a consumable without a slot. The auction house sells one at a time for a lot of money. Enchanting makes it near the end of the Master rank.
- `retreat(s, now)` works only at a camp, uses up one hearthstone from the backpack and starts a cooldown of 30 minutes of real time in `s.hearth`. The party goes home with gear, supplies, coins and loot. Gear is damaged as after a victory. The dungeon does not count as cleared. `s.report.fled` is true. Action name `retreat`, with a button at the camp that shows the count or the time left.

## D. Clicking recruits and choosing who drinks

Owns `portal.js`, `battle.js`, `world.js`, `gear()` in `main.js`, and the potion tiles in `battle()`.

- In the portal hall every recruit has a nameplate and can be clicked, model or name, to open the equipment panel. Slots and backpack are there at once. Moving between recruits takes one click.
- A shared potion no longer goes to the neediest by itself. Clicking it selects it, members who can drink light up, and a click on a card or a model gives it to them. Clicking the potion again, Escape or a right click cancels. Works at camp and in fights, with the keyboard too. State `giving` in `main.js`, action name `give` with the member's index.

## E. Sound and music

Owns the new `audio.js`, `assets/audio`, `tools/shoot.mjs` and the sound part of the settings in `guide`.

- `audio.js` watches by itself: clicks through `data-a`, fights through `live.show` in `playback.js`, places through `view.current` in `scene.js`. `main.js` only imports it and calls `sound(name)` where an outcome cannot be seen from outside.
- Recorded CC0 sounds and music, credited in `assets/THIRD-PARTY.txt`. Every place has music and ambience of its own, with separate pieces for fights, bosses, victory and defeat.
- Volumes for music and effects and a mute button, stored apart from the save.

## F. Performance

Owns `renderer.js`, `scene.js`, `models.js`, `load.js`, `figures.js`, `wardrobe.js`, `gear.js`, `creatures.js`, `effects.js`, `moves.js`, `halls.js`, `areas/`, `engine.js`, `market.js`, and in `world.js` the frame loop, `build`, `sync` and `paintCards`. Track D only touches input and picking in `world.js`.

- Measure first, then fix what costs the most: frame time, draw calls, triangles, shader passes, garbage per frame, stalls when a scene is built or a fight starts, memory that is not freed, time to the first picture, and download size.
- The picture stays the same at the High setting. Lower settings and Automatic may give up more.
- The rules give the same results for the same seed.
- In `main.js` it may only change `render`, `draw`, `heading`, `save` and the timers, in small edits, because every other track works in that file. In `battle.js` and `portal.js` it reports costs instead of editing.

## G. Class hall, spells and talents

Starts from tracks B and D and takes in track A before it touches combat. Owns the new `spells.js`, `talents.js` and `mastery.js` with their tests, the class hall, the spell book, and the spell part of `combat.js` after track A is merged.

- **Class hall.** A sixth place in the navigation, like the Professions Hall. Three wings: Vanguard (warrior, paladin), Mystic (mage, shaman) and Shadow (ranger, rogue). A trainer for each class offers spells and talents.
- **Class level.** Each class has a level of its own in the save, apart from the level of a recruit. It rises as recruits of that class fight, for every enemy the party beats, won or lost.
- **Spells.** Learned from the trainer for coins once the class level is high enough. They stay learned.
- **Spell book.** A button in the header opens it. One tab per class with a grid of icons, empty at first. Hovering or focusing one explains it.
- **Loadout.** Each recruit takes a number of learned spells that grows with the recruit's level, set in the equipment panel. Recruits use them on their own in the order of their slots, when they can pay for them and it helps. A new hire starts with the last loadout of the class.
- **Resources.** Casters spend mana. Warriors build rage by attacking and being hit. Rogues start with full energy that refills quickly.
- **Talents.** One tree per class, open at its trainer. Every class level gives a point. Spending one costs a modest sum, and a reset is free but does not return the coins.
- A player without spells and talents can still win as the balance targets say. Spells and talents are a clear but bounded advantage.

## For every track

- `node --test` passes on every branch. New rules get tests.
- Old saves keep working.
- The look follows VISUALS.md.
