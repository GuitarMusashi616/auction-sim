"""Renders every item picture and packs them into assets/icons.

    node -e "import('./items.js').then(({goods}) => console.log(JSON.stringify(Object.entries(goods).map(([id, g]) => [id, g.kind || id, g.rank || 0, g.rarity, !!g.masterwork]))))" > models/icons.json
    tools/blender.sh models/icons.py

Finished renders stay in models/out/icons, so a second run only repeats the last
step. To render some kinds again: ONLY=sword,axe WSLENV=ONLY tools/blender.sh ...
"""

import json, os, time
import numpy as np
import gear_kit as kit
import icons_studio as studio
from gear_weapons import WEAPONS
from gear_worn import CHESTS, WORN
from icons_goods import GOODS, SINGLES

SIZE, ACROSS = 128, 8
MAKE = {**WEAPONS, **WORN, **CHESTS, **GOODS, **SINGLES}
here = os.path.dirname(os.path.abspath(__file__))
to = os.path.join(here, "..", "assets", "icons")
os.makedirs(to, exist_ok=True)
with open(os.path.join(here, "icons.json"), encoding="utf-8") as f:
    items = json.load(f)
known = {row[0] for row in items}
for extra in ("bottle", "bank", "castle", "anvil", "stall", "portal", "bag"):
    if extra not in known:
        items.append([extra, extra, 0, 0, False])
# Kinds stay together, so one window needs few files.
order = list(MAKE)
items.sort(key=lambda row: (order.index(row[1]), row[2]))
only = [k for k in os.environ.get("ONLY", "").split(",") if k]
# Backdrops lean toward the rarity. Only the two best also light the air.
TINTS = [(1.0, 0.86, 0.7), (0.78, 1.0, 0.72), (0.68, 0.86, 1.15), (0.92, 0.7, 1.2), (1.2, 0.74, 0.42)]
HALOS = [None, None, None, (0.06, 0.026, 0.1), (0.14, 0.055, 0.012)]
LOOKS = {"common": "worn", "uncommon": "sturdy"}

studio.studio(SIZE * 3, 64)
tiles = []
for n, (id, kind, rank, rarity, masterwork) in enumerate(items):
    cache = os.path.join(studio.OUT, id + ".npy")
    if not os.path.exists(cache) or kind in only:
        start = time.time()
        studio.clear()
        kit.S.look = LOOKS.get(id.split("_")[-1], "fine")
        parts = MAKE[kind](rank)
        studio.pose(parts, studio.POSES[kind])
        np.save(cache, studio.shoot().astype(np.float16))
        print(n, id, round(time.time() - start, 1), flush=True)
    shot = np.load(cache).astype(np.float32)
    tiles.append(studio.develop(shot, TINTS[rarity], n, SIZE, halo=HALOS[rarity], shine=1.0 if masterwork else 0.0))
per = ACROSS * ACROSS
total = 0
for i in range(0, len(tiles), per):
    sheet = np.zeros((SIZE * ACROSS, SIZE * ACROSS, 3))
    for k, tile in enumerate(tiles[i : i + per]):
        y, x = divmod(k, ACROSS)
        sheet[y * SIZE : (y + 1) * SIZE, x * SIZE : (x + 1) * SIZE] = tile
    path = os.path.join(to, f"{i // per}.webp")
    studio.save(sheet, path, 86)
    total += os.path.getsize(path)
with open(os.path.join(to, "index.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("// Written by models/icons.py. The place of each picture, 64 to a file.\nexport const across = 8\nexport const order =\n  '" + " ".join(row[0] for row in items) + "'.split(' ')\n")
print(len(tiles), "pictures", total, "bytes")
