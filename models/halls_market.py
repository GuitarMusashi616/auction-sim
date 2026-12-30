"""The market square: one stall on the cobbles, a village and mountains behind it."""

from halls_kit import *
from halls_pieces import *

MATERIALS.update(
    {
        "stripe": ("cloth", "2f6652", 0.9, 0, {"side": 2}),
        "canvas": ("cloth", "d9c096", 0.9, 0, {"side": 2}),
        "apple": ("none", "a3241f", 0.38, 0),
        "pear": ("none", "a3a23a", 0.45, 0),
        "orange": ("none", "c87a28", 0.55, 0),
        "cabbage": ("none", "6f8f4a", 0.65, 0),
        "bread": ("stone", "b57a3e", 0.85, 0),
        "cheese": ("none", "d9a844", 0.5, 0),
        "glass": ("none", "c4ddd8", 0.06, 0, {"clear": 0.16}),
        "health": ("none", "b3202c", 0.12, 0, {"glow": 0.6, "shine": "a01020"}),
        "mana": ("none", "2b59b8", 0.12, 0, {"glow": 0.6, "shine": "1c48b0"}),
        "elixir": ("none", "2f8a5c", 0.12, 0, {"glow": 0.6, "shine": "1f8048"}),
        "tonic": ("none", "8a3f8f", 0.12, 0, {"glow": 0.6, "shine": "702878"}),
    }
)
b = Build("Market")
TOP = 1.092


def rise(x, z):
    """Height of the ground. Flat around the stall, rolling behind the wall."""
    far = np.clip((-z - 5.5) / 14, 0, 1)
    side = np.clip((np.abs(x) - 6) / 12, 0, 1)
    k = np.maximum(far, side * 0.6)
    k = k * k * (3 - 2 * k)
    return k * (0.25 + 0.75 * np.sin(x * 0.16 + 0.8) + 0.4 * np.sin(x * 0.37 - z * 0.21) + 0.075 * np.abs(x)) - 0.02


def land(x0, x1, z0, z1, nx, nz, material, lift=0.0, tint=None):
    def f(u, v):
        x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * v
        return x, rise(x, z) + lift, z

    b.sheet(f, nx, nz, material, (1, 1), tint)
    p, n, _, *more = b.parts[-1]
    dense = 0.24 if material == "meadow" else 0.42
    uv = p[:, [0, 2]] * dense
    b.parts[-1] = (p, n, (uv - np.floor(uv.min(0))) / 16, *more)


patch = lambda u, v: 1 + 0.22 * np.sin(u * 23 + v * 9) * np.sin(v * 17 - u * 5)
land(-15, 15, -5.0, 7.5, 40, 16, "turf", -0.012, patch)
land(-30, 30, -34, -5.0, 60, 32, "meadow", -0.012, patch)
# The cobbled square and the lane that leaves through the wall.
b.sheet(lambda u, v: ((5.6 + 0.35 * np.sin(u * tau * 5) + 0.2 * np.sin(u * tau * 11 + 1)) * v * np.cos(u * tau), 0.012 - 0.03 * v**6, (5.2 + 0.3 * np.sin(u * tau * 4)) * v * np.sin(u * tau) + 0.4), 48, 8, "cobbles", (1, 1), lambda u, v: 1.05 - 0.3 * v**5)
p, n, _, *more = b.parts[-1]
b.parts[-1] = (p, n, (p[:, [0, 2]] * 0.42 + 3) / 16, *more)


def lane(u, v):
    z = -3.6 - 20 * v
    x = 0.3 + 1.6 * np.sin(v * 4.2) + 3.2 * v + (u - 0.5) * (1.9 - 0.5 * v)
    return x, rise(x, z) + 0.022 - 0.05 * np.abs(u - 0.5) ** 2 * 4, z


b.sheet(lane, 6, 40, "cobbles", (1, 1), lambda u, v: 0.95 + 0 * u)
p, n, _, *more = b.parts[-1]
b.parts[-1] = (p, n, (p[:, [0, 2]] * 0.42 + (3, 11)) / 16, *more)

# Dry stone wall with a gap for the lane, capped with upright stones.
for x0, x1 in ((-9.5, -0.95), (1.55, 9.5)):
    masonry(b, x0, x1, -0.05, 0.62, -3.6, 0.42, ["stone", "warm", "rock", "stone"], low=0.15, high=0.24, wide=(0.22, 0.52), wear=0.022)
    x = x0
    while x < x1 - 0.1:
        w = float(rng.uniform(0.16, 0.3))
        b.block(x + w / 2, 0.71, -3.6, w * 0.95, float(rng.uniform(0.17, 0.24)), 0.46, str(rng.choice(["stone", "warm", "rock"])), bevel=0.03, wear=0.025, spin=turn(z=float(rng.normal(0, 0.08))))
        x += w
for x in (-0.95, 1.55):
    b.block(x, 0.5, -3.6, 0.42, 1.06, 0.5, "warm", bevel=0.04, wear=0.02, seg=0.3)
    b.block(x, 1.09, -3.6, 0.54, 0.13, 0.62, "stone", bevel=0.04, wear=0.02)
for i in range(120):
    s = rng.choice([-1, 1])
    x = float(rng.uniform(1.7, 9) * s) if i % 3 else float(rng.uniform(5.2, 8) * s)
    z = -3.3 + float(abs(rng.normal(0, 0.14))) if i % 3 else float(rng.uniform(-3, 3))
    b.grass(x, 0, z, float(rng.uniform(0.14, 0.3)), 6)
for i in range(110):
    x, z = float(rng.uniform(-10, 10)), float(rng.uniform(-10, -4.1))
    if abs(x - 0.9) > 1.3:
        b.grass(x, float(rise(np.array(x), np.array(z))), z, float(rng.uniform(0.22, 0.42)), 5)

# Trees: a few large ones frame the stall, smaller ones step into the distance.
for x, z, h, s, leaf, n in ((-5.9, -7.6, 6.2, 2.5, "leaf", 190), (6.6, -8.2, 6.6, 2.6, "leaf", 190), (-10.2, -9.5, 7.0, 3.0, "autumn", 150), (11.2, -10, 6.8, 2.9, "leaf", 150), (-8.2, -20.5, 5.2, 2.3, "autumn", 100), (3.4, -23, 5.0, 2.2, "leaf", 100), (-2.9, -21, 3.6, 1.6, "leaf", 80), (9, -23, 6.2, 2.8, "leaf", 90), (-14.5, -17, 7, 3.2, "leaf", 90), (16, -18, 7, 3.2, "autumn", 90)):
    b.tree(x, float(rise(np.array(x), np.array(z))), z, h, s, leaf, n, 0.95 + s * 0.12)
for i in range(26):
    x, z = float(rng.uniform(-28, 28)), float(rng.uniform(-32, -24))
    y, h = float(rise(np.array(x), np.array(z))), float(rng.uniform(4, 7))
    b.tube([(x, y - 0.2, z), (x, y + h * 0.5, z)], 0.14, "bark", 5)
    for j in range(22):
        t = j / 22
        r = (1 - t) * h * 0.27 + 0.1
        a = j * 2.4
        p = np.array([x + math.cos(a) * r * 0.55, y + h * (0.16 + 0.8 * t), z + math.sin(a) * r * 0.55])
        way = np.array([math.cos(a), 0.45, math.sin(a)])
        b.card(p, way / np.linalg.norm(way), r * 1.7 + 0.35, "pine", np.array([x, y + h * 0.4, z]), h * 0.4)
# Bushes along the wall.
for x, z in ((-4.3, -4.3), (-6.9, -4.4), (3.6, -4.4), (5.6, -4.3), (8.2, -4.5)):
    mid = np.array([x, 0.35, z])
    for i in range(26):
        way = rng.normal(size=3)
        way[1] = abs(way[1])
        way /= np.linalg.norm(way)
        b.card(mid + way * (0.62, 0.42, 0.45), way, 0.55, "leaf", mid, 0.7)


def house(x, z, w, d, h, spin, roof="tile", tower=False):
    """A half-timbered house: stone foot, framed plaster, a deep roof and a chimney."""
    y = float(rise(np.array(x), np.array(z))) - 0.15
    with b.at(x, y, z, spin=turn(y=spin)):
        b.block(0, 0.4, 0, w * 1.03, 0.9, d * 1.03, "stone", bevel=0.04, seg=0.9)
        b.block(0, h / 2 + 0.4, 0, w, h, d, "plaster", bevel=0.02, seg=0.7)
        peak = w * 0.72
        n = 6
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            for f in (-1, 1):
                b.block(0, 0.4 + h + peak * (t0 + t1) / 2 * 0.98, f * (d / 2 - 0.05), w * (1 - (t0 + t1) / 2), peak / n, 0.1, "plaster", bevel=0.004)
        for f in (-1, 1):
            face = d / 2 + 0.02
            for u in np.linspace(-0.5, 0.5, 5):
                b.block(u * w * 0.96, 0.4 + h / 2, f * face, 0.13, h, 0.08, "walnut", bevel=0.01)
            for v in (0.86, 0.4 + h * 0.52, 0.4 + h):
                b.block(0, v, f * face, w * 1.02, 0.14, 0.09, "walnut", bevel=0.01)
            for k in (-1, 1):
                b.beam((k * w * 0.46, 0.9, f * face), (k * w * 0.26, 0.4 + h * 0.5, f * face), 0.1, 0.07, "walnut", bevel=0.01)
                b.beam((k * w * 0.52, 0.4 + h - 0.05, f * (face + 0.12)), (0, 0.4 + h + peak, f * (face + 0.12)), 0.16, 0.12, "walnut", bevel=0.015)
                b.block(k * w * 0.24, 0.4 + h * 0.76, f * (face + 0.01), w * 0.19, h * 0.3, 0.07, "shutter", bevel=0.004)
                b.block(k * w * 0.24, 0.4 + h * 0.59, f * (face + 0.05), w * 0.27, 0.07, 0.14, "walnut", bevel=0.01)
            b.block(0, 0.4 + h + peak * 0.36, f * face, 0.42, 0.55, 0.08, "shutter", bevel=0.004)
            b.block(0, 0.95, f * face, 0.75, 1.6, 0.09, "oak", bevel=0.02)
        long = math.hypot(w * 0.6, peak * 1.2)
        for k in (-1, 1):
            a = math.atan2(peak, w / 2)
            rows = 7
            for i in range(rows):
                t = (i + 0.5) / rows
                cx, cy = k * (w * 0.6) * t, 0.4 + h + peak - peak * 1.2 * t
                b.block(cx, cy + 0.12, 0, long / rows * 1.22, 0.09, d * 1.18, roof, bevel=0.02, spin=turn(z=-k * a) @ turn(z=k * 0.07), seg=0.5, tone=0.14, wear=0.02)
        b.block(0, 0.4 + h + peak + 0.13, 0, 0.26, 0.16, d * 1.2, roof, bevel=0.05)
        b.block(w * 0.28, 0.4 + h + peak * 0.95, -d * 0.2, 0.55, peak * 1.1, 0.55, "stone", bevel=0.04, wear=0.02)
        b.block(w * 0.28, 0.4 + h + peak * 1.5, -d * 0.2, 0.68, 0.14, 0.68, "warm", bevel=0.03)


house(-5.6, -16.0, 3.0, 3.4, 2.0, 0.55)
house(5.9, -17.5, 3.2, 3.6, 2.1, -0.45, "thatch")
house(11.8, -17.5, 3.2, 3.8, 2.2, -0.8)
house(-11.0, -15.5, 3.2, 3.8, 2.3, 0.9, "thatch")
house(-1.6, -25.0, 3.0, 3.4, 2.0, 0.25)
house(2.2, -28.5, 3.0, 3.4, 2.0, -0.2)
# A chapel tower over the roofs.
tx, tz = -4.4, -30.0
ty = float(rise(np.array(tx), np.array(tz)))
b.block(tx, ty + 3.4, tz, 2.0, 7, 2.0, "warm", bevel=0.05, seg=0.9)
for h in (2.4, 4.8, 6.8):
    b.block(tx, ty + h, tz, 2.2, 0.18, 2.2, "stone", bevel=0.04)
b.block(tx, ty + 5.8, tz + 1.0, 0.6, 1.1, 0.1, "soot", bevel=0.01)
b.lathe(tx, ty + 6.9, tz, [(1.72, 0), (1.5, 0.35), (0.62, 2.2), (0.001, 4.0)], "slate", 4, spin=turn(y=math.pi / 4), sharp=10)

# Mountains in three ranges: folded ridges that fall away from a jagged crest.
def crag(x, z, seed):
    total, size, step = 0.0, 1.0, 0.045
    for octave in range(5):
        a = np.sin(x * step + seed * (octave + 1) + 1.3 * np.sin(z * step * 1.7 + seed))
        c = np.sin(x * step * 0.61 - z * step * 1.3 + seed * 2.7)
        total = total + size * (1 - np.abs(a * 0.6 + c * 0.4)) ** 1.6
        size, step = size * 0.52, step * 2.13
    return total / 1.9


for dist, high, seed, wide, nx in ((48, 9.5, 1.0, 60, 90), (66, 15, 4.3, 80, 90), (88, 22, 8.1, 105, 90)):
    def range_(u, v, dist=dist, high=high, seed=seed, wide=wide):
        x = (u - 0.5) * wide * 2
        z = -dist + 11 - 22 * v
        crest = np.clip(1 - np.abs(v - 0.62) * 2.0, 0, 1)
        return x, high * (crest**0.8 * 0.35 + crest * crag(x, z, seed) * 0.95) - 1.5, z

    b.sheet(range_, nx, 12, "peak", (1, 1), lambda u, v: 1 + 0 * u)
    p, n, _, *more = b.parts[-1]
    uv = p[:, [0, 1]] * 0.045
    b.parts[-1] = (p, n, (uv - np.floor(uv.min(0))) / 16, *more)

# The stall -----------------------------------------------------------------
for i in range(4):
    b.block(0, TOP - 0.035, 0.6 + i * 0.215, 4.5 + float(rng.uniform(-0.04, 0.04)), 0.07, 0.212, "oak", bevel=0.01, seg=0.22, wear=0.004, tone=0.1)
for i in range(18):
    b.block(-2.05 + i * 0.241, 0.5, 1.26, 0.235, 0.94, 0.04, "gray", bevel=0.006, seg=0.4, tone=0.22, wear=0.003)
b.block(0, 0.5, 1.22, 4.3, 0.96, 0.03, "beam", seg=0.5)
b.block(0, 1.0, 1.24, 4.36, 0.12, 0.08, "beam", bevel=0.012, seg=0.4)
for y in (0.12, 0.92):
    b.block(0, y, 1.29, 4.34, 0.11, 0.05, "beam", bevel=0.014, seg=0.4)
for k in (-1, 0, 1):
    b.block(k * 2.12, 0.5, 1.27, 0.12, 1.02, 0.09, "beam", bevel=0.018)
for k in (-1, 1):
    b.beam((k * 1.98, 0.2, 1.3), (k * 0.14, 0.84, 1.3), 0.09, 0.035, "beam", bevel=0.01)
    # Four posts, braces and a sill on each side.
    for z, h in ((1.12, 2.86), (-1.3, 3.18)):
        b.block(k * 2.24, h / 2, z, 0.14, h, 0.14, "beam", bevel=0.022, seg=0.35, wear=0.006)
        b.block(k * 2.24, 0.07, z, 0.27, 0.14, 0.27, "stone", bevel=0.03, wear=0.01)
    b.beam((k * 2.24, 2.86, 1.2), (k * 2.24, 3.2, -1.42), 0.11, 0.12, "beam", bevel=0.018, wear=0.005)
    b.beam((k * 2.24, 2.35, 1.06), (k * 2.24, 2.94, 0.4), 0.08, 0.08, "beam", bevel=0.014)
    b.beam((k * 2.2, 2.36, 1.12), (k * 1.6, 2.84, 1.12), 0.08, 0.08, "beam", bevel=0.014)
    b.block(k * 2.24, 1.03, -0.1, 0.09, 0.09, 2.3, "beam", bevel=0.014)
    for i in range(4):
        b.block(k * 2.27, 0.2 + i * 0.22, -0.1, 0.03, 0.2, 2.3, "gray", bevel=0.006, seg=0.5, tone=0.18)
for y, z in ((2.88, 1.14), (3.2, -1.32)):
    b.block(0, y, z, 4.9, 0.12, 0.12, "beam", bevel=0.02, seg=0.4, wear=0.005)
for i in range(4):
    b.block(0, 0.25 + 0.24 * i, -1.36, 4.4, 0.22, 0.035, "gray", bevel=0.007, seg=0.5, tone=0.2, wear=0.004)

# Awning: separate strips that sag between the rails and end in scallops.
strips = 14
for i in range(strips):
    x0 = -2.62 + 5.24 * i / strips
    w = 5.24 / strips
    cloth = "stripe" if i % 2 else "canvas"

    def awning(u, v, x0=x0):
        sag = -0.07 * np.sin(v * math.pi) + 0.012 * np.sin((x0 + u * w) * 5.1 + v * 3)
        return x0 + u * w, 3.33 - 0.46 * v + sag, -1.5 + 2.95 * v

    b.sheet(awning, 3, 12, cloth, (w, 3), lambda u, v: 1 - 0.12 * np.cos(u * tau) + 0.05 * np.sin(v * 9))

    def drop(u, v, x0=x0):
        s = 2 * u - 1
        long = 0.1 + 0.19 * np.sqrt(np.clip(1 - (s * 0.98) ** 2, 0, 1))
        return x0 + u * w, 2.868 + 0.012 * np.sin((x0 + u * w) * 5.1 + 3) - long * v, 1.45 + 0.03 * np.sin(x0 * 7 + v * 2) * v + 0.02 * v

    b.sheet(drop, 8, 3, cloth, (w, 0.3), lambda u, v: 1.02 - 0.16 * v)
    edge = [tuple(float(t) for t in drop(np.array(u), np.array(1.0))) for u in np.linspace(0, 1, 9)]
    b.tube(edge, 0.0085, "gilt", 5)
b.tube([(-2.62, 2.872, 1.452), (2.62, 2.872, 1.452)], 0.016, "canvas", 6)


def crate(x, y, z, w, d, h, spin=0.0):
    with b.at(x, y, z, spin=turn(y=spin)):
        for f in (-1, 1):
            for i in range(2):
                b.block(0, h * (0.27 + 0.5 * i), f * d / 2, w, h * 0.42, 0.02, "gray", bevel=0.005, tone=0.2, wear=0.002)
            for i in range(2):
                b.block(f * w / 2, h * (0.27 + 0.5 * i), 0, 0.02, h * 0.42, d - 0.02, "gray", bevel=0.005, tone=0.2, wear=0.002)
            for k in (-1, 1):
                b.block(k * (w / 2 - 0.02), h / 2, f * (d / 2 - 0.02), 0.035, h, 0.035, "beam", bevel=0.006)
        b.block(0, 0.02, 0, w - 0.03, 0.03, d - 0.03, "gray")


def heap(x, y, z, w, d, r, kinds, count, hill=0.12):
    """Fruit that settles on the pieces already there."""
    placed = []
    for i in range(count):
        q = np.array([rng.uniform(-w / 2, w / 2), rng.uniform(-d / 2, d / 2)])
        size = r * float(rng.uniform(0.86, 1.12))
        level = 0.0
        for u, v, t, s in placed:
            gap = (size + s) ** 2 - (q[0] - u) ** 2 - (q[1] - v) ** 2
            if gap > 0:
                level = max(level, t + math.sqrt(gap) * 0.8)
        limit = hill * (1 - (2 * q[0] / w) ** 2 * 0.7) * (1 - (2 * q[1] / d) ** 2 * 0.7)
        if level > limit + 0.02:
            continue
        placed.append((q[0], q[1], level, size))
        kind = kinds[i % len(kinds)]
        tip = turn(float(rng.normal(0, 0.5)), 0, float(rng.normal(0, 0.5)))
        with b.at(x + q[0], y + level + size, z + q[1], spin=tip):
            body = [(0.001, -0.8), (0.3, -0.92), (0.72, -0.68), (0.97, -0.12), (0.92, 0.38), (0.58, 0.78), (0.24, 0.84), (0.001, 0.68)]
            if kind == "pear":
                body = [(0.001, -0.9), (0.4, -0.92), (0.82, -0.6), (0.92, -0.2), (0.7, 0.3), (0.42, 0.75), (0.3, 1.1), (0.001, 1.2)]
            b.lathe(0, 0, 0, [(u * size, v * size) for u, v in body], kind, 11, sharp=80, tone=0.18)
            b.tube([(0, size * 0.66, 0), (size * 0.1, size * 1.15, 0)], size * 0.05, "bark", 4)


crate(0, TOP, 1.0, 0.86, 0.46, 0.17)
heap(0, TOP + 0.07, 1.0, 0.76, 0.38, 0.058, ["apple", "apple", "orange", "apple", "pear"], 900, 0.26)
for k in (-1, 1):
    barrel(b, k * 3.0, 0, -0.95, 0.4, 1.0, "gray", 0.4 + k)
    barrel(b, k * 1.7, 0, -0.95, 0.36, 0.9, "oak", 0.9 + k)
    crate(k * 1.7, 0.88, -0.95, 0.62, 0.5, 0.18, k * 0.1)
heap(-1.7, 0.95, -0.95, 0.52, 0.42, 0.095, ["cabbage"], 60, 0.16)
heap(1.7, 0.95, -0.95, 0.52, 0.42, 0.06, ["orange", "pear"], 140, 0.14)


def bottle(x, z, r, fill, tall=False):
    h = r * (3.7 if tall else 2.7)
    shape = [(0.001, 0.003), (r * 0.62, 0), (r * 0.93, r * 0.28), (r, r * 0.8), (r * 0.84, r * 1.3), (r * 0.42, r * 1.72), (r * 0.29, r * 1.95), (r * 0.28, h * 0.92), (r * 0.42, h * 0.94), (r * 0.42, h), (r * 0.26, h)]
    level = [(u * 0.9, v * 0.97 + 0.004) for u, v in shape if v < r * 1.4]
    b.lathe(x, TOP, z, [*level, (0.001, level[-1][1])], fill, 16)
    b.lathe(x, TOP, z, shape, "glass", 16)
    b.lathe(x, TOP + h - 0.01, z, [(r * 0.27, 0), (r * 0.32, 0.03), (0.001, 0.032)], "sack", 9)
    b.lathe(x, TOP + r * 1.9, z, [(r * 0.33, -0.006), (r * 0.36, 0), (r * 0.33, 0.006)], "gilt", 10)


for k in (-1, 1):
    for i, fill in enumerate(("health", "elixir", "mana", "tonic")):
        x = k * 1.2 + (i - 1.5) * 0.215
        bottle(x, 1.2 - 0.17 * (i % 2), 0.075 if i % 2 == 0 else 0.066, fill, i == 3)
    candelabra(b, k * 1.98, TOP, 0.98, "iron", 1.0, k * 0.25)
# Bread and cheese to one side of the fruit, whetstones and straps to the other.
b.block(-0.72, TOP + 0.012, 0.78, 0.42, 0.024, 0.24, "honey", bevel=0.008, spin=turn(y=0.1))
for i in range(2):
    with b.at(-0.79 + i * 0.13, TOP + 0.065, 0.78, spin=turn(y=0.5 + i * 0.4)):
        b.tube([(-0.12, 0, 0), (-0.08, 0, 0), (0.0, 0.008, 0), (0.08, 0, 0), (0.12, 0, 0)], [0.012, 0.042, 0.054, 0.042, 0.012], "bread", 12, smooth=2, flat=0.95)
b.lathe(0.68, TOP, 0.76, [(0.001, 0), (0.12, 0), (0.125, 0.02), (0.125, 0.075), (0.115, 0.085), (0.001, 0.086)], "cheese", 28)
b.block(0.93, TOP + 0.02, 0.8, 0.17, 0.04, 0.06, "slate", bevel=0.007, spin=turn(y=0.3))
# Sacks and baskets on the ground beside the stall.
for x, z, r, h in ((-2.95, 0.55, 0.28, 0.6), (-3.45, 0.2, 0.25, 0.5), (3.05, 0.5, 0.27, 0.56)):
    b.lathe(x, 0, z, [(0.001, 0), (r * 0.9, 0), (r * 1.05, h * 0.15), (r * 1.06, h * 0.5), (r * 0.94, h * 0.85), (r * 0.98, h * 0.95), (r * 0.9, h), (r * 0.82, h * 0.93), (r * 0.8, h * 0.8)], "sack", 28, twist=lambda a, y: 1 + 0.035 * np.sin(a * 7 + y * 5) + 0.02 * np.sin(a * 13 - y * 9))
    heap(x, h * 0.72, z, r * 1.25, r * 1.25, 0.045, ["pear" if x > 0 else "bread"], 90, 0.09)

sun((-0.62, 0.72, 0.62), "fff0d2", 4.2, soft=0.03)
for k in (-1, 1):
    lamp(k * 1.98, 1.72, 1.08, "ffab5c", 0.5, 1.6, live=True, flame=True)
complete("halls_market", [b], eyes(1.704, 5.64), ("9fc4f2", 0.95), 1.0)
