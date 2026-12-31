"""Renders the pictures of spells and talents and packs them into assets/icons.

    tools/blender.sh models/icons_spells.py

The things they show are in icons_magic.py. Finished renders stay in
models/out/icons_spells. To render some again: ONLY=jeer,gash WSLENV=ONLY tools/...
"""

import os, time
import numpy as np
import gear_kit as kit
import icons_studio as studio
from icons_magic import PICTURES

SIZE, ACROSS = 128, 8
here = os.path.dirname(os.path.abspath(__file__))
to = os.path.join(here, "..", "assets", "icons")
only = [k for k in os.environ.get("ONLY", "").split(",") if k]
order = list(PICTURES)
# Backdrops lean toward the class, fifteen pictures each. The last two are neutral.
TINTS = [(1.25, 0.74, 0.56), (0.7, 1.05, 1.0), (0.86, 1.1, 0.6), (1.2, 0.98, 0.6), (0.72, 0.86, 1.3), (0.98, 0.78, 1.12), (1.0, 0.9, 0.78)]

studio.studio(SIZE * 3, 48)
tiles = []
for n, id in enumerate(order):
    cache = os.path.join(studio.OUT, id + ".npy")
    if not os.path.exists(cache) or id in only:
        start = time.time()
        studio.clear()
        kit.S.look = "fine"
        make, (turn, lean, roll) = PICTURES[id]
        studio.pose(make(), (turn, lean, roll, 1.0, 0.5), 0.94)
        np.save(cache, studio.shoot().astype(np.float16))
        print(n, id, round(time.time() - start, 1), flush=True)
    shot = np.load(cache).astype(np.float32)
    tiles.append(studio.develop(shot, TINTS[n // 15], n + 400, SIZE, light=1.35))
per = ACROSS * ACROSS
for i in range(0, len(tiles), per):
    sheet = np.zeros((SIZE * ACROSS, SIZE * ACROSS, 3))
    for k, tile in enumerate(tiles[i : i + per]):
        y, x = divmod(k, ACROSS)
        sheet[y * SIZE : (y + 1) * SIZE, x * SIZE : (x + 1) * SIZE] = tile
    path = os.path.join(to, f"spells{i // per}.webp")
    studio.save(sheet, path, 86)
    print(path, os.path.getsize(path))
with open(os.path.join(to, "spells.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("// Written by models/icons_spells.py. The place of each picture, 64 to a file.\nexport const order =\n  '" + " ".join(order) + "'.split(' ')\n")
print(len(tiles), "pictures")
