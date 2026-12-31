# How the game looks and how to extend it

Style, conventions and interfaces for everything visual. Visual code never changes prices, stats, odds, damage, loot, saves or the order of `rand(s)` calls.

## Style

Hand-painted realism with heroic proportions, closest to a modern World of Warcraft cinematic model.

- Big readable shapes first, then medium, then small. Broad shoulders, large hands, boots and weapons, natural faces with real bone structure.
- Paint light into the color map: darker toward the feet and in folds, lighter on top planes and worn edges, with a slight hue shift from warm light to cool shade. `models/paint.py` does the base work. Add hand-placed detail such as seams, stitching, rivets, trim, scars and dirt.
- Believable materials. Steel is steel, leather creases, cloth folds and hangs. Moderate saturation. One accent color per character.
- Avoid the generic fantasy look: no spikes on everything, no glowing runes on everything, no oversized gems, no purple and teal glow, no gold filigree everywhere. Every part has a job.
- Avoid the toy look: no plain primitives, no perfect spheres or tubes as body parts, no uniform thickness, no flat color.

## Conventions

- Meters. In Blender Z is up and characters face -Y, which becomes +Z in the game. Feet at the origin.
- `tools/blender.sh models/<name>.py [texture size]` runs a script in a fresh Blender, compresses the result and copies it to `assets/`. Previews go to `models/out/<name>/`, which git ignores. Commit the Python source and the compressed file.
- `models/paint.py` has `surface`, `bake`, `preview`, `skeleton`, `body` and `publish`.
- CC0 sources sit in `~/.cache/emberfall`: Blender Studio's human base meshes (`bodies/`) and Quaternius' Universal Animation Library 1 and 2 (`clips/`). CC0 textures from Poly Haven or ambientCG may be added there, a few files at a time, with a generic client name. No Mixamo and nothing with another license.
- `node tools/shoot.mjs script.mjs` opens the game in headless Chromium for screenshots. It renders in software, so frame times there mean nothing.
- Download budgets after compression: people 7 MB, gear 3 MB, icons 2.5 MB, each dungeon's monsters 2.5 MB, each area 2.5 MB, halls 5.5 MB, spell pictures 0.3 MB. Triangles: a person 15,000, a monster 15,000, a boss 30,000, an area 250,000.
- Skinned meshes use at most 4 weights a vertex and one material per character where possible.

## Interfaces

**Clips.** `actor.js` lists every clip with its length and its moment of contact. Clips keep exactly those lengths, because the fight schedules hits by them. Loops must start and end on the same pose. `fall` holds its last frame, lying down.

**People** (`figures.js`). `figure(def, { x, y, z, size, phase, root })` returns `{ rig, height, play, settle, mixer, sockets, grasp, parts, bones, hideHair, hideBeard }`. `grasp` is the socket of the hand that holds the weapon, the left one for bows. `hideHair()` hides all hair and `hideHair(y)` only what lies above y in the head socket. `hideBeard(y)` does the same for beard and brows. The definition is `[face, outfit, dye, tool, gear, finish]` from `outfitFor` in `wardrobe.js` or from the list in `halls.js`. `rig` is a group with the feet at its origin, facing +Z. `play` and `settle` come from `animate`. A person of size 1 stands 1.85 m tall, dwarves 1.45, gnomes 1.15, orcs and trolls 2.05.

**Files of people.** `files(def)` lists what drawing a person needs. Load it, and `gear` for heroes, before calling `figure`.

**Clicking.** `interactive(rig, selector, height)` ties a model to a button and places that button as its nameplate. In fights and camps, `answer` in `battle.js` ties figures to the buttons on their cards. A model reacts only while its button exists.

**Sockets.** Empty nodes on the skeleton, each a place to attach gear:

| Name | Place | Axes |
| --- | --- | --- |
| `hand_r`, `hand_l` | center of the closed grip | +Y along the shaft toward the blade, +Z toward the cutting edge or target |
| `head` | center of the skull | +Y up, +Z out of the face |
| `back` | between the shoulder blades | +Y up, +Z toward the chest |
| `wrist_r`, `wrist_l` | middle of the forearm | +Y toward the elbow, +Z out |
| `belt` | left hip | +Y up, +Z out |
| `chest` | center of the breastbone, on the armor | +Y up, +Z out |

Sockets carry scale. Gear is modeled for a head 0.20 wide, 0.25 deep and 0.27 tall, a forearm 0.10 thick and shoulders 0.50 apart, and each race's sockets scale it to fit.

**Gear** (`wardrobe.js`, `gear.js`). `dress(person, gear)` attaches weapon, headgear, back piece, bracers, trinket and enchant glows to the sockets. The chest armor itself is part of the body model.

**Monsters** (`creatures.js`). `assets/creatures/<dungeon>.glb` holds four nodes, `foe<kind>`, each with its own armature, and clips named `foe<kind>|idle`, `attack`, `special`, `hurt`, `dodge` and `fall`. `kind` is the number from `dungeons.js` that sets strength and trait. Names are in `creatures.js`.

**Areas** (`areas/<dungeon>.js`). `needs` lists files to load, such as `areas/0`. `build()` adds the place to `stage`, including fog, background, lights and moving parts through `updates`. The floor is flat at y = 0 for x from -4.6 to 4.6 and z from -1.7 to 2.2. People stand on `spots` from `arenas.js`. The camera sits near (0.1, 2.1, 7.6), looks at (-0.3, 1.15, -0.4) with a 34 degree view, moves up to 1.7 m closer and 1 m sideways, and the player can turn it about 28 degrees either way. Nothing may block that view. Bosses are up to 3 m tall. One shadow-casting directional light and at most four point lights.

**Camera and veil.** A scene sets `view.camera = { eye, look, fov }` and `view.veil` from 0 to 1.

**Phones.** On phones only, `framing.js` takes over when the screen is narrower than 6:5 or lower than 500 pixels. A place sets `view.arrange(tall)`, which moves people closer together for an upright screen and sets `view.shot = { eye, look, cast, head, roof }`. The cast lists `{ at, wide, low, high }` for everyone who has to be visible, in meters. The eye stays where it is. The focal length and the shift of the lens follow from the space that header, bar, docks, cards and panels leave free, measured only when they change. `view.camera.lens = { free, longer }` lets a directed scene return to the middle or come closer.

**Light and glow.** The renderer works in HDR with bloom starting at 1. Only emissive surfaces brighter than that glow. `stage.environment` is always set, so metal has something to reflect.

## Where things are

| Part | Files |
| --- | --- |
| People | `figures.js`, `actor.js`, `models/people*.py` |
| Gear and icons | `wardrobe.js`, `gear.js`, `art.js`, `models/gear*.py`, `models/icons*.py` |
| Monsters | `creatures.js`, `models/creatures_*.py` |
| Dungeon areas | `arenas.js`, `areas/`, `models/area_*.py` |
| Fights and portal | `playback.js`, `battle.js`, `moves.js`, `charms.js`, `effects.js`, `portal.js` |
| Halls and renderer | `halls.js`, `world.js`, `framing.js`, `renderer.js`, `scene.js`, `load.js`, `models.js`, `models/halls*.py` |
| Phones | `device.js`, `pace.js`, `fold.js` |

## Renderer

- New scenes compile in the background while the last picture stays. Effects that only some moves use belong in `warmers` in `effects.js`. Shader errors show only on `127.0.0.1`.
- `renderer.js` draws the scene in HDR, then occlusion, bloom, AgX tone mapping and the grade. Colors reach the screen darker and less saturated than their hex values suggest, so judge them in the game.
- A scene may set `view.look = { exposure, bloom, saturation, contrast, vignette }`, each 1 by default.
- `stage.environment` holds the room's reflections. `stage.environment = surround('hall' | 'forge' | 'arcane' | 'day' | 'night')`, or pass `{ top, side, floor, lamps }`. `stage.environmentIntensity` starts at 0.5.
- Light units: a key light of 1.5 to 3, point lights of 2 to 10 at 2 to 6 meters. Emission of 1 is a lit surface, 2 to 4 glows softly and above 6 burns.
- Any light with `castShadow` gets its map size from the graphics setting. `shadow.radius` scales the softness.
- See-through and cut-out materials take no occlusion. Set `userData.airy` on other meshes to leave them out.
- `share('halls_surfaces')` in `load.js` names a file that every scene waits for. Files in `needs` load on arrival and are freed on leaving. Pass anything else made for one scene to `own()` in `scene.js`.

## Phones

- `renderer.js` has levels of its own for phones. Automatic follows `pace.js`, which only knows frame times and is tested with made-up phones. It mostly changes how much of the target is drawn, so use `target.viewport` instead of the size of the target in shaders.
- `fold.js` joins the pieces of a hall after the scene is built. Set `userData.moves` on a piece that moves. Halos, flames and the dark patches under people are drawn together, and follow their originals.
- At most four point lights remain, the strongest ones.
- Pictures are reduced on loading and leave main memory once they are on the graphics card. Files of people are freed when they were not needed for a while, so ask `loaded()` for them each time instead of holding on to their pictures.
- `tools/count.mjs` counts draw calls, triangles, passes and memory of a frame.
