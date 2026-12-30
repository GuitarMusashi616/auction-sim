"""Obsidian Spire: a platform of volcanic glass above the clouds. See places.py."""

import math
import numpy as np
from paint import reset, rgb
import places
from places import Pile, beam, bedroll, boulder, crack, crate, daylight, export, fbm, lathe, nearest, sack, seed, spline, spots, tile, unit, vec

reset()
rng = seed(55)
glass = tile("glass", "dark_rock_02", "2e3038", contrast=1.15, saturation=0.35, relief=0.75, cavity=0.6)
crust = tile("crust", "lichen_rock", "6b6d74", contrast=1.0, saturation=0.35, relief=1.1, cavity=0.8, size=512)
SUN = (-6.5, 5.6, 3.2)


def outside(x, z):
    return max(abs(x) - 4.7, z - 2.5, -1.9 - z, 0)


def rim(a):
    """How far the platform reaches in each direction, seen from its middle."""
    r = 6.4 + 0.75 * fbm((math.cos(a) * 2, 3, math.sin(a) * 2), 0.9) + 0.35 * fbm((math.cos(a) * 6, 7, math.sin(a) * 6), 0.9)
    return r * (1 - 0.14 * max(0, -math.sin(a)))


MID = (0, 0.6)


def edge(x, z):
    """Distance to the edge of the platform. Negative outside."""
    dx, dz = x - MID[0], (z - MID[1]) * 1.12
    return rim(math.atan2(dz, dx)) - math.hypot(dx, dz)


# The platform: broken columns of black glass, seen from above as large plates.
# Points on a jittered grid, each owning the ground closest to it.
sites = []
x = -9.0
row = 0
while x < 9.5:
    z = -8 + (0.62 if row % 2 else 0)
    while z < 9.5:
        sites.append(vec(x + rng.gauss(0, 0.17), z + rng.gauss(0, 0.17)))
        z += 1.24
    x += 1.08
    row += 1
floor = Pile("floor", glass)
cells = {}
for i, p in enumerate(sites):
    if edge(*p) < -0.35:
        continue
    poly = np.array([(-2, -2), (2, -2), (2, 2), (-2, 2)], dtype=float) + p
    for q in sites:
        d = q - p
        l = np.linalg.norm(d)
        if q is p or l > 3.4 or l < 1e-6:
            continue
        d = d / l
        cut, out = l / 2, []
        s = (poly - p) @ d - cut
        for k in range(len(poly)):
            j = (k + 1) % len(poly)
            if s[k] <= 0:
                out.append(poly[k])
            if s[k] * s[j] < 0:
                out.append(poly[k] + (poly[j] - poly[k]) * s[k] / (s[k] - s[j]))
        poly = np.array(out)
        if len(poly) < 3:
            break
    if len(poly) > 2:
        cells[i] = poly
for i, poly in cells.items():
    p = sites[i]
    d = outside(*p)
    inner = edge(*p)
    c = poly.mean(0)
    poly = c + (poly - c) * (1 - 0.011 / np.linalg.norm(poly - c, axis=1, keepdims=True).mean())
    flat = (poly - c) * vec(1, -1)
    flat = flat[::-1] if np.cross(np.append(flat[1] - flat[0], 0), np.append(flat[2] - flat[1], 0))[2] < 0 else flat
    y = 0 if d < 0.45 else rng.uniform(-0.05, 0.03) * min(1, d)
    if inner < 0.9 and d > 0.3:
        y -= rng.choice([0, 0.08, 0.3, 0.7])
    elif d > 1.1 and c[1] < 0:
        y += rng.choice([0, 0, 0.12, 0.3, 0.45])
    pieces = crack(flat, rng.choice([0, 0, 1, 1, 2, 3])) if d < 1 or rng.random() < 0.5 else [flat]
    tone, dirt = rng.random(), 0.16 + 0.45 * fbm((c[0], 2, c[1]), 0.5) + 0.12 * min(1, d)
    for q in pieces:
        loose = 0.002 if d < 0.45 else 0.012
        floor.prism(q, (c[0], y + rng.uniform(-loose, 0), c[1]), (1, 0, 0), (0, 0, -1), 0.5 if d < 0.4 else 2.4, chamfer=0.016 if d < 0.45 else 0.03, tone=tone * 0.7 + 0.3 * rng.random(), mask=dirt, size=2.1, dome=0.004, tilt=0.002 + loose * 0.6, wear=1)

# The cliff under it, falling into the clouds.
cliff = Pile("cliff", glass)
n, rows = 72, 16
v = []
for r in range(rows + 1):
    y = -0.7 - 15 * (r / rows) ** 1.35
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        step = 0.55 * abs(math.sin(a * 23 + 2 * fbm((c, 0, s), 2))) + 1.3 * fbm((c * 2.4, y * 0.16, s * 2.4), 1.0)
        rr = (rim(a) - 0.7) * (0.96 + 0.34 * (r / rows) ** 1.6) + step * min(1, r * 0.5)
        v.append((MID[0] + c * rr, y, MID[1] + s * rr / 1.12))
f = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(rows) for k in range(n)]
v.append((0, -0.7, 0.6))
f += [((k + 1) % n, k, len(v) - 1) for k in range(n)]
cliff.solid(v, f, size=2.6, sharp=25, mask=lambda p, m: 0.25 + 0.3 * max(0, m[1]), wear=0.9)


# Glass spikes. Each is a bundle of faceted shards that grew from one root and broke
# along shell-shaped flakes.
def shard(pile, at, way, length, r, sides=6, mask=0.1, size=1.5, tip=None):
    at, way = vec(*at), unit(way)
    x = unit(np.cross(way, (0.31, 0.2, 0.93)))
    y = np.cross(way, x)
    turn = rng.uniform(0, 6)
    angles = [turn + 2 * math.pi * (k + rng.uniform(-0.28, 0.28)) / sides for k in range(sides)]
    reach = [rng.uniform(0.72, 1.12) for _ in range(sides)]
    rings = max(5, int(length / 0.55))
    snapped = tip if tip is not None else rng.random() < 0.3
    v = []
    lean = vec(rng.gauss(0, 0.05), 0, rng.gauss(0, 0.05)) * length
    for i in range(rings + 1):
        t = i / rings
        k = (1 - t) ** 0.72 * (1 - 0.1 * math.sin(t * 9 + turn)) + 0.015
        if snapped:
            k = 1 - 0.62 * t
        for a, q in zip(angles, reach):
            # Flakes bite into the corners.
            bite = 1 - 0.16 * max(0, math.sin(t * length * 3.1 + a * 5 + turn)) ** 2
            h = t * length
            if snapped and i == rings:
                h += r * 0.9 * math.cos(a - turn) * 0.8
            v.append(at + way * h + lean * t * t + (x * math.cos(a) + y * math.sin(a)) * r * q * k * bite)
    n = sides
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rings) for j in range(n)]
    top = np.mean(v[rings * n :], 0) - (way * r * 0.12 if snapped else way * -r * 0.1)
    v.append(top)
    f += [(rings * n + j, rings * n + (j + 1) % n, len(v) - 1) for j in range(n)]
    pile.solid(v, f, size=size, sharp=16, mask=mask, wear=1, tone=rng.random())


def cluster(pile, x, z, height, lean, base=-0.25, count=None, mask=0.12):
    """A tall shard with smaller ones around its foot."""
    r = height * rng.uniform(0.105, 0.14)
    way = vec(lean[0], 1, lean[1])
    shard(pile, (x, base, z), way, height, r, rng.choice([5, 6, 6, 7]), mask)
    for k in range(count if count is not None else rng.choice([3, 4, 5])):
        a = rng.uniform(0, 6.3)
        o = vec(math.cos(a), 0, math.sin(a))
        h = height * rng.uniform(0.16, 0.55)
        shard(pile, vec(x, base, z) + o * r * rng.uniform(0.7, 1.25), unit(way) + o * rng.uniform(0.15, 0.6), h, h * rng.uniform(0.11, 0.17), rng.choice([5, 6]), mask)


spikes = Pile("spikes", glass)
# A crown around the back and sides, open in the middle where the sky shows.
for x, z, h, lean in (
    (-6.0, -2.9, 4.7, (-0.2, -0.1)),
    (-4.75, -4.35, 6.4, (-0.15, -0.14)),
    (-3.2, -4.9, 3.3, (-0.2, -0.2)),
    (-1.7, -5.3, 1.7, (-0.1, -0.3)),
    (1.5, -5.4, 1.5, (0.2, -0.3)),
    (2.9, -5.0, 2.7, (0.14, -0.25)),
    (4.4, -4.5, 5.6, (0.1, -0.2)),
    (5.7, -3.1, 7.2, (0.18, -0.06)),
    (6.7, -0.9, 3.6, (0.3, -0.05)),
    (-6.8, -0.5, 3.2, (-0.32, 0.05)),
    (-6.6, 2.3, 2.2, (-0.4, 0.1)),
    (6.5, 2.4, 2.4, (0.42, 0.1)),
):
    cluster(spikes, x, z, h, lean, base=-0.5)
# Low shards close to the camera.
for x, z, h, lean in ((-3.35, 2.95, 0.62, (-0.5, 0.25)), (-4.4, 2.75, 0.95, (-0.3, 0.1)), (3.3, 2.95, 0.7, (0.45, 0.2)), (4.5, 2.7, 1.05, (0.3, 0.1)), (-2.6, 3.25, 0.34, (-0.3, 0.4)), (2.65, 3.2, 0.3, (0.2, 0.4))):
    cluster(spikes, x, z, h, lean, base=-0.08, count=5)
# Splinters lying about.
shardlets = Pile("splinters", glass)
for i in range(130):
    a = rng.uniform(0, 6.3)
    r = rng.uniform(0.3, 1.0) * (rim(a) - 0.5)
    x, z = MID[0] + math.cos(a) * r, MID[1] + math.sin(a) * r / 1.12
    if outside(x, z) < 0.25 or edge(x, z) < 0.3:
        continue
    s = rng.uniform(0.08, 0.34)
    way = unit((rng.gauss(0, 1), rng.uniform(0, 0.25), rng.gauss(0, 1)))
    shard(shardlets, (x, s * 0.12, z), way, s * 1.7, s * 0.24, rng.choice([4, 5]), 0.1, size=1.0, tip=False)

# Other peaks far out in the clouds, and floating slabs torn from the spire.
peaks = Pile("peaks", glass)
for x, z, h, r in ((-15, -30, 17, 2.6), (-8.5, -40, 14.5, 2.1), (9.5, -34, 19, 2.9), (17, -27, 14, 2.3), (4.0, -52, 15, 2.6), (-24, -34, 19, 3.2), (26, -40, 18, 3.4), (-3.4, -58, 13.4, 2.0)):
    for k in range(5):
        o = vec(rng.gauss(0, r * 0.7), 0, rng.gauss(0, r * 0.5)) * (k > 0)
        q = h * (1 if k == 0 else rng.uniform(0.6, 0.86))
        shard(peaks, vec(x, -11, z) + o, (rng.gauss(0, 0.05), 1, rng.gauss(0, 0.05)), q, r * (0.62 if k == 0 else rng.uniform(0.3, 0.5)), 7, 0.1, size=6, tip=False)

# Chains that tie the largest spikes to the platform, green with age.
iron = Pile("iron", crust)


def chain(a, b, sag, link=0.2):
    a, b = vec(*a), vec(*b)
    path = spline([a, a * 0.7 + b * 0.3 - vec(0, sag * 0.85, 0), a * 0.3 + b * 0.7 - vec(0, sag * 0.85, 0), b], 0.02)
    along, last, k = 0, path[0], 0
    for p in path[1:]:
        along += np.linalg.norm(p - last)
        if along > link * 0.74:
            t = unit(p - last)
            u = unit(np.cross(t, (0, 1, 0.1)))
            w = np.cross(t, u)
            side = u if k % 2 else w
            ring = [p + t * math.cos(q) * link * 0.5 + side * math.sin(q) * link * 0.27 for q in np.linspace(0, 2 * math.pi, 11)]
            iron.tube(ring, [link * 0.085] * 11, 5, size=0.5, lump=0.05, cap=False, tone=rng.random())
            along, k = 0, k + 1
        if along == 0:
            last = p


chain((-4.9, 3.6, -4.55), (-1.9, 0.05, -3.5), 0.55)
chain((5.5, 4.0, -3.4), (3.1, 0.05, -3.6), 0.5)
chain((-6.75, 3.2, -3.3), (-5.15, 3.9, -4.75), 0.6)
for x, z in ((-1.85, -3.45), (3.05, -3.55)):
    iron.solid(*lathe((x, -0.03, z), [(0.17, 0), (0.17, 0.04), (0.07, 0.07), (0.06, 0.16), (0.08, 0.19)], 8), size=0.6, tone=0.4)

# Camp: driftwood does not grow here, so the party burns coal in a brazier.
camp = Pile("camp", glass)
for i in range(9):
    a = 2 * math.pi * i / 9
    o = vec(math.cos(a), 0, math.sin(a))
    shard(camp, o * 0.42 + vec(0, -0.02, 0), o * 0.5 + vec(0, 1, 0), rng.uniform(0.17, 0.27), rng.uniform(0.07, 0.1), 5, 0.1, size=0.9, tip=i % 2 == 0)
v, f = boulder((-1.95, 0.17, -0.1), (0.42, 0.26, 0.5), cuts=11, detail=2, flat=0.75, turn=0.3)
camp.solid(v, f, size=1.3, sharp=22, mask=0.15)
v, f = boulder((1.98, 0.17, -0.05), (0.44, 0.25, 0.48), cuts=11, detail=2, flat=0.75, turn=1.9)
camp.solid(v, f, size=1.3, sharp=22, mask=0.15)
v, f = boulder((0.1, 0.18, -1.78), (0.68, 0.26, 0.36), cuts=11, detail=2, flat=0.75, turn=0.1)
camp.solid(v, f, size=1.3, sharp=22, mask=0.15)
coal = Pile("campcoal", crust)
for i in range(26):
    a, r = i * 2.4, 0.055 * math.sqrt(i)
    v, f = boulder((math.cos(a) * r, 0.1 + 0.07 * (1 - r / 0.3) + rng.uniform(0, 0.03), math.sin(a) * r), rng.uniform(0.05, 0.075), cuts=8, detail=1)
    coal.solid(v, f, size=0.6, sharp=25)
campcloth = Pile("campcloth", crust)
bedroll(campcloth, (-2.9, 0.16, 0.0), (-2.7, 0.16, 0.65), 0.15, size=0.6, tone=0.2)
sack(campcloth, (2.85, 0, -0.55), 0.5, 0.08, size=0.6, tone=0.5)
sack(campcloth, (3.2, 0, -0.25), 0.38, -0.15, size=0.6, tone=0.9)
# A windbreak of hide laced between two poles.
w, h = 14, 8
v, f = [], []
for j in range(h + 1):
    for i in range(w + 1):
        u, t = i / w, j / h
        x = -1.25 + 2.5 * u
        y = 0.12 + 1.35 * t - 0.16 * math.sin(math.pi * u) * t
        v.append((x + 0.02 * math.sin(j * 2.2), y, -2.42 - 0.24 * math.sin(math.pi * u) * math.sin(math.pi * min(1, t * 0.9 + 0.1)) + 0.02 * math.sin(i * 1.9 + j)))
f = [(j * (w + 1) + i, j * (w + 1) + i + 1, (j + 1) * (w + 1) + i + 1, (j + 1) * (w + 1) + i) for j in range(h) for i in range(w)]
hide = Pile("camphide", crust)
hide.add(v, f, [(p[0] / 1.1, p[1] / 1.1) for p in v], [(0.35 + 0.3 * fbm(p, 1.3), 0.7 if (i % (w + 1)) in (0, w) or i >= h * (w + 1) else 0.05, 0) for i, p in enumerate(v)])
campwood = Pile("campwood", crust)
for x in (-1.28, 1.28):
    campwood.tube(spline([(x, -0.02, -2.4), (x * 1.01, 0.8, -2.42), (x * 1.03, 1.72, -2.38)], 0.2), np.linspace(0.04, 0.03, len(spline([(x, -0.02, -2.4), (x * 1.01, 0.8, -2.42), (x * 1.03, 1.72, -2.38)], 0.2))), 7, size=0.6)
    for y in (0.3, 0.75, 1.2):
        q = np.linspace(0, 2 * math.pi, 9)
        campwood.tube([(x + math.cos(a) * 0.055, y + a * 0.006, -2.41 + math.sin(a) * 0.055) for a in q], [0.011] * 9, 5, lump=0, cap=False, tone=1)
crate(campwood, (2.85, 0, 0.45), 0.55, 0.38, 0.4, -0.5, size=1.6, tone=0.7)

main = [p.build() for p in (floor, cliff, spikes, shardlets, peaks, iron)]
rest = [p.build() for p in (camp, coal, campcloth, hide, campwood)]


def sky(n, d):
    """Cold light from the clouds below as well as from above."""
    x, z = d[0], d[2]
    west = n.math("MULTIPLY_ADD", x, -0.5)
    west.node.inputs[2].default_value = 0.5
    level = n.mix(west, rgb("8194b4"), rgb("c3d2e8"))
    return n.mix(n.ramp(z, -0.5, 0.1), rgb("8c9cb8"), n.mix(n.ramp(z, 0.0, 0.9), level, rgb("5f7396")))


for o in rest:
    o.location.x = 100
daylight(main + rest, sky, (SUN, "d8e6ff", 3.5), strength=1.5)
for o in rest:
    o.location.x = 0
export("areas/5", main + rest)
