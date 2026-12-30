"""Thornkeep: the courtyard of a castle that briars have split open. See places.py."""

import math
import numpy as np
from paint import reset, rgb
import places
from places import Pile, beam, bedroll, boulder, chip, courses, crack, crate, daylight, export, extrude, fbm, kettle, lathe, nearest, sack, seed, spline, spots, tile, unit, vec

reset()
rng = seed(31)
stone = tile("stone", "rock_08", "857f70", contrast=1.25, saturation=0.75, relief=1.1, cavity=0.9)
ground = tile("ground", "forrest_ground_01", "5a5a31", contrast=1.1, saturation=1.15, relief=0.9, cavity=0.8, strokes=9, size=512)
bark = tile("bark", "bark_willow_02", "5c4238", contrast=1.15, saturation=0.8, relief=1.2, cavity=1.0, strokes=5, size=512)
SUN = (-7.5, 3.9, 2.2)

# How far a point lies outside the flat fighting ground.
def outside(x, z):
    return max(abs(x) - 4.7, z - 2.5, -1.9 - z, 0)


def earth(x, z):
    d = outside(x, z)
    h = -0.035 + 0.05 * fbm((x, 0, z), 0.55) * min(1, 0.25 + d)
    h += min(0.32, max(0, d - 1.2) * 0.055)
    # Heaps where the wall came down and along the foot of the walls.
    h += 0.95 * math.exp(-(((x + 1.4) / 2.1) ** 2 + ((z + 7.1) / 1.5) ** 2))
    far = max(0, -8 - z, abs(x) - 10)
    h += min(1.3, far * 0.05) + min(0.9, far * 0.07) * fbm((x, 1, z), 0.09)
    return h


# Paving. Rows of uneven slabs, some split, some sunk or lost to the moss.
floor = Pile("floor", stone)
z = 9.6
while z > -6.6:
    d = rng.uniform(0.62, 1.05)
    x = -9 + rng.uniform(-0.6, 0)
    while x < 9:
        w = rng.uniform(0.7, 1.5)
        cx, cz = x + w / 2, z - d / 2
        far = outside(cx, cz)
        lost = 0.0 if far < 0.35 else min(0.75, 0.1 + far * 0.15 + 0.3 * fbm((cx, 3, cz), 0.5))
        if rng.random() > lost:
            j = lambda: rng.uniform(-0.03, 0.03)
            poly = [(-w / 2 + 0.018 + j(), -d / 2 + 0.018 + j()), (w / 2 - 0.018 + j(), -d / 2 + 0.018 + j()), (w / 2 - 0.018 + j(), d / 2 - 0.018 + j()), (-w / 2 + 0.018 + j(), d / 2 - 0.018 + j())]
            pieces = crack(chip(poly, 0.2, 0.06), rng.choice([0, 0, 0, 1, 1, 2, 3])) if rng.random() < 0.8 else [np.array(poly)]
            tone, moss = rng.random(), 0.44 + 0.5 * fbm((cx, 9, cz), 0.4) + min(0.4, far * 0.07)
            for p in pieces:
                loose = 0.004 if far < 0.1 else min(0.045, 0.01 + far * 0.012)
                y = rng.uniform(-loose, loose * 0.4) + max(0, earth(cx, cz) + 0.03) * (far > 0.1)
                floor.prism(p, (cx, y, cz), (1, 0, 0), (0, 0, -1), 0.14, chamfer=0.017, tone=tone * 0.8 + rng.random() * 0.2, mask=moss, size=1.5, dome=0.003, tilt=0.002 + loose * 0.4)
        x += w
    z -= d
soil = Pile("soil", ground)
even = lambda a, b, s: list(np.arange(a, b + 0.001, s))
soil.grid(even(-40, -12, 4) + even(-10, 10, 0.25) + even(12, 40, 4), even(-54, -12, 3.5) + even(-10.5, 4, 0.25) + even(5, 26, 1.5), earth, size=2.2)

# Masonry. Every stone is a real block; walls take a function that says which are
# still standing.
walls = Pile("walls", stone)


def wall(a, b, base, height, standing=lambda u, y: True, thick=0.9, moss=0.2, big=1.0, back=False):
    a, b = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
    ux = unit(b - a)
    length = np.linalg.norm(b - a)
    n = np.cross(ux, (0, 1, 0))
    for p in courses(length, height, (0.3 * big, 0.44 * big), (0.42 * big, 1.0 * big)):
        c = p.mean(0)
        if not standing(c[0], c[1] + base):
            continue
        edge = not all(standing(c[0] + dx, c[1] + base + dy) for dx, dy in ((0.5, 0), (-0.5, 0), (0, 0.45)))
        out = rng.gauss(0, 0.014) + (0.03 if rng.random() < 0.08 else 0)
        o = a + ux * c[0] + vec(0, base + c[1], 0) + n * out
        green = moss + 0.25 * fbm((o[0], o[1], o[2]), 0.8) + 0.35 * max(0, 1 - (c[1]) / 1.1) * (base < 0.5)
        q = chip(p - c, 0.7 if edge else 0.12, 0.13 if edge else 0.05)
        walls.prism(q, o, ux, (0, 1, 0), thick if edge else 0.16, chamfer=0.028 if edge else 0.02, mask=green, size=1.25, tilt=0.03 if edge else 0.008, dome=0.012)
        if edge:
            # Broken stones show their tops and backs.
            w, h = np.ptp(q[:, 0]) / 2, np.ptp(q[:, 1]) / 2
            walls.prism(chip([(-w, 0), (w, 0), (w, thick), (-w, thick)], 0.5, 0.12), o + vec(0, h, 0), ux, -n, 0.05, chamfer=0.02, mask=green + 0.3, size=1.25)


def merlons(a, b, y, skip=lambda u: False, big=1.0):
    a, b = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
    ux = unit(b - a)
    n = np.cross(ux, (0, 1, 0))
    length = np.linalg.norm(b - a)
    u = 0.2
    # A projecting course under the battlements.
    x = 0.0
    while x < length:
        w = rng.uniform(0.6, 1.0)
        if not skip(x + w / 2):
            walls.solid(*beam(a + ux * (x + 0.01) + vec(0, y - 0.08, 0) + n * -0.3, a + ux * (x + w - 0.01) + vec(0, y - 0.08, 0) + n * -0.3, 0.9, 0.17, rings=1, chew=0.05, sides=1), size=1.25, mask=0.35)
        x += w
    while u + 0.8 * big < length:
        if not skip(u + 0.4) and rng.random() > 0.1:
            tall = 0.72 * big * rng.choice([1, 1, 1, 0.62])
            c = a + ux * (u + 0.4 * big) + n * -0.25
            for k in range(2):
                h = tall / 2
                t = 0.4 * big + rng.uniform(-0.03, 0.02)
                walls.solid(*beam(c + vec(0, y + k * h, 0), c + vec(0, y + (k + 1) * h - 0.012, 0), 0.62, t * 2, up=n, rings=1, chew=0.06, sides=1), size=1.25, mask=0.25 + 0.3 * k)
        u += 1.42 * big


# The great breach, left of the middle, and the gate behind the enemy.
def back(u, y):
    x = u - 11.5
    ragged = 0.3 * fbm((x, y, 4), 1.3) + 0.12 * math.floor((x * 3.1) % 2)
    breach = abs(x + 1.45) - (0.75 + 0.42 * max(0, y - 0.35) + ragged)
    arch = abs(x - 4.0) < 1.32 and y < 2.0 or math.hypot(x - 4.0, (y - 1.9) * 0.86) < 1.34
    return breach > 0 and not arch and y < 3.3


wall((-11.5, -7), (11.5, -7), 0, 3.35, back)
merlons((-11.5, -7), (11.5, -7), 3.4, lambda u: abs(u - 11.5 + 1.45) < 2.7)
core = Pile("core", stone)
for x0, x1 in ((-11.5, -3.6), (0.75, 2.75), (5.25, 11.5)):
    core.prism([(x0, 0), (x1, 0), (x1, 3.3 if x0 != 0.75 else 2.3), (x0, 3.3 if x0 != -11.5 else 3.0)], (0, 0, -7.06), (1, 0, 0), (0, 1, 0), 0.8, wear=0, tone=0.1)
# Gate arch, with its passage and a portcullis stuck half way.
for i in range(13):
    a0, a1 = math.pi * i / 13, math.pi * (i + 1) / 13
    r0, r1 = 1.02, 1.52 if i != 6 else 1.66
    p = np.array([(math.cos(a) * r, 1.86 + math.sin(a) * r * 1.12) for a, r in ((a0 + 0.008, r0), (a0 + 0.008, r1), (a1 - 0.008, r1), (a1 - 0.008, r0))])
    c = p.mean(0)
    walls.prism(p - c, (4 + c[0], c[1], -6.86 if i != 6 else -6.8), (1, 0, 0), (0, 1, 0), 1.6, chamfer=0.03, size=1.2, mask=0.15, wear=1.2)
for s in (-1, 1):
    y = 0.0
    while y < 1.8:
        h = min(rng.uniform(0.34, 0.5), 1.86 - y)
        w = rng.uniform(0.38, 0.56)
        x = 4 + s * (1.02 + w / 2)
        walls.prism([(-w / 2, 0.008), (w / 2, 0.008), (w / 2, h - 0.008), (-w / 2, h - 0.008)], (x, y, -6.86), (1, 0, 0), (0, 1, 0), 1.6, chamfer=0.03, size=1.2, mask=0.55 - y * 0.2)
        y += h
iron = Pile("iron", bark)
for i in range(6):
    x = 4 - 0.85 + i * 0.34
    iron.solid(*beam((x, 1.32 - 0.05 * (i % 2), -7.35), (x + 0.02, 3.0, -7.35), 0.065, 0.05, rings=3, chew=0.12, sides=1), size=0.7, tone=0.3)
    iron.solid(*lathe((x, 1.12 - 0.05 * (i % 2), -7.35), [(0.004, 0), (0.05, 0.14), (0.045, 0.22)], 4), size=0.7, tone=0.3)
for y in (1.5, 1.86, 2.22, 2.58):
    iron.solid(*beam((3.05, y, -7.33), (4.95, y + 0.02, -7.33), 0.05, 0.07, rings=3, chew=0.1, sides=1), size=0.7, tone=0.4)

# Side walls, low on the left so the evening sun comes in.
wall((-8.6, 2.5), (-8.6, -7), 0, 2.6, lambda u, y: y < 0.55 + 0.016 * u * u + 0.4 * fbm((u, y, 1), 0.9) + (1.4 if u > 8 else 0), moss=0.4)
wall((8.8, -7), (8.8, 4.5), 0, 3.6, lambda u, y: y < 3.5 - 0.03 * u * u + 0.4 * fbm((u, y, 2), 0.9), moss=0.3)
merlons((8.8, -7), (8.8, 4.5), 3.4, lambda u: u > 1.2)
core.prism([(0, 0), (4, 0), (4, 1.2), (2, 2.3), (0, 2.9)], (8.86, 0, -7), (0, 0, 1), (0, 1, 0), 0.8, wear=0, tone=0.1)


# Round tower on the right corner and a square keep in the haze.
def tower(x, z, r, height, big, standing=lambda a, y: True, moss=0.15):
    y = 0.0
    while y < height:
        h = rng.uniform(0.32, 0.44) * big
        n = int(2 * math.pi * r / (0.75 * big))
        turn = rng.random()
        for i in range(n):
            a = 2 * math.pi * (i + turn) / n
            # Only the half that can be seen.
            if math.cos(a - math.atan2(6 - z, -x)) < -0.15 or not standing(a, y):
                continue
            w = 2 * r * math.sin(math.pi / n) - 0.022
            d = vec(math.cos(a), 0, math.sin(a))
            ux = vec(math.sin(a), 0, -math.cos(a))
            walls.prism(chip([(-w / 2, 0), (w / 2, 0), (w / 2, h - 0.02), (-w / 2, h - 0.02)], 0.12, 0.06 * big), vec(x, y, z) + d * (r + rng.gauss(0, 0.012 * big)), ux, (0, 1, 0), 0.16, chamfer=0.022 * big, size=1.3 * big, mask=moss + 0.3 * fbm((a * r, y, 0), 0.5), dome=0.01)
        y += h


slit = lambda a, y: not (abs((a - 1.9 + math.pi) % (2 * math.pi) - math.pi) < 0.14 and 3.4 < y < 4.5)
tower(8.1, -8.6, 1.9, 6.6, 1.15, slit)
core.solid(*lathe((8.1, 0, -8.6), [(1.8, 0), (1.8, 6.4)], 20), wear=0, tone=0.1)
walls.solid(*lathe((8.1, 6.5, -8.6), [(1.9, 0), (2.15, 0.2), (2.2, 0.45), (2.05, 0.5)], 24), size=1.3, mask=0.3)
for i in range(11):
    a = 2 * math.pi * i / 11
    c = vec(8.1 + math.cos(a) * 1.95, 0, -8.6 + math.sin(a) * 1.95)
    if i != 4:
        walls.solid(*beam(c + vec(0, 6.95, 0), c + vec(0, 7.65 - 0.3 * (i % 3 == 0), 0), 0.35, 0.62, up=(math.cos(a), 0, math.sin(a)), rings=1, chew=0.06, sides=1), size=1.3, mask=0.3)

keep = Pile("keep", stone)


def far(x, z, w, h, d, low):
    """A distant tower with coarse stones."""
    for (ax, az), (bx, bz) in (((-w, d), (w, d)), ((w, d), (w, -d)), ((-w, -d), (-w, d))):
        a, b = vec(x + ax, low, z + az), vec(x + bx, low, z + bz)
        ux = unit(b - a)
        length = np.linalg.norm(b - a)
        n = np.cross(ux, (0, 1, 0))
        for p in courses(length, h, (0.6, 0.85), (0.9, 1.9), 0.02):
            c = p.mean(0)
            window = abs(c[0] - length / 2) < 0.45 and any(abs(c[1] - q) < 0.5 for q in (h * 0.55, h * 0.8))
            if not window:
                keep.prism(p - c, a + ux * c[0] + vec(0, c[1], 0) + n * rng.gauss(0, 0.03), ux, (0, 1, 0), 0.3, chamfer=0.05, size=3, mask=0.1)
        for k in range(int(length // 1.5) + 1):
            c = a + ux * (0.5 + k * 1.5) + n * 0.1
            if c.dot(ux) < b.dot(ux):
                keep.solid(*beam(c + vec(0, h - 0.4, 0), c + vec(0, h + 1.0, 0), 0.7, 0.95, up=n, rings=1, chew=0.04, sides=1), size=3, mask=0.1)


# (x, z, half width, height, half depth, spire). The breach frames the tallest.
castle = [(-10.6, -24, 2.0, 5.2, 2.0, 0), (-5.9, -44, 1.0, 5.4, 1.0, 2.9), (-4.6, -44.5, 1.2, 3.5, 0.9, 0), (-3.1, -44, 0.75, 4.4, 0.75, 2.2), (6.9, -28, 1.7, 5.8, 1.7, 0), (-17, -20, 1.7, 6.5, 1.7, 0), (16, -21, 2.2, 7.5, 2.2, 0), (11.5, -27, 3.2, 5, 1.5, 0)]
for x, z, w, h, d, spire in castle:
    low = earth(x, z) - 0.6
    far(x, z, w, h + 1.0, d, low)
    core.solid([(x + a * w * 0.95, low + y, z + b * d * 0.93) for y in (0, h + 0.8) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6), (3, 2, 1, 0)], wear=0, tone=0.1)
    if spire:
        keep.solid(*lathe((x, low + h + 1.0, z), [(w * 1.15, 0), (w * 1.05, spire * 0.06), (w * 0.52, spire * 0.45), (0.05, spire)], 8, turn=0.39), size=3, tone=0.05, mask=0.2, sharp=20)

# Two broken piers of a lost gallery, and a well.
def pier(x, z, h, w=0.74):
    walls.solid(*beam((x, 0, z), (x, 0.3, z), w * 1.42, w * 1.42, up=(0, 0, 1), rings=1, chew=0.05, sides=2), size=1.3, mask=0.6)
    walls.solid(*beam((x, 0.3, z), (x, 0.42, z), w * 1.2, w * 1.2, up=(0, 0, 1), rings=1, chew=0.05, sides=2), size=1.3, mask=0.5)
    y = 0.42
    while y < h:
        q = rng.uniform(0.36, 0.5)
        last = y + q >= h
        walls.solid(*beam((x + rng.gauss(0, 0.008), y + 0.006, z), (x + rng.gauss(0, 0.008), y + q - 0.006, z), w * rng.uniform(0.98, 1.02), w * rng.uniform(0.98, 1.02), up=(0.03, 0, 1), rings=2, chew=0.09 if last else 0.04, sides=3), size=1.3, mask=0.35 - 0.1 * y + 0.3 * last)
        y += q
    return y


top = pier(-5.7, -4.3, 3.3)
pier(6.15, -4.0, 1.9)
pier(-6.6, 1.0, 1.0)
# The first arch still reaches out of the left pier.
for i in range(5):
    a0, a1 = math.pi - i * 0.2, math.pi - (i + 1) * 0.2
    r0, r1 = 1.75, 2.2
    p = np.array([(math.cos(a) * r, math.sin(a) * r * 1.1) for a, r in ((a1 + 0.006, r0), (a1 + 0.006, r1), (a0 - 0.006, r1), (a0 - 0.006, r0))][::-1])
    c = p.mean(0)
    q = chip(p - c, 0.6 if i == 4 else 0.1, 0.12)
    walls.solid(*extrude(q, (-3.72 + c[0], top + c[1] - 0.05, -3.98), (1, 0, 0), (0, 1, 0), 0.64), size=1.2, mask=0.2 + 0.05 * i, wear=1.2)
for k in range(3):
    r = 0.86
    for i in range(11):
        a0 = 2 * math.pi * (i + k * 0.5) / 11
        if k == 2 and i in (2, 3, 7):
            continue
        p0, p1 = a0 + 0.015, a0 + 2 * math.pi / 11 - 0.015
        y = 0.27 * k
        ring = [(math.cos(p0) * r, math.sin(p0) * r), (math.cos(p1) * r, math.sin(p1) * r), (math.cos(p1) * 0.6, math.sin(p1) * 0.6), (math.cos(p0) * 0.6, math.sin(p0) * 0.6)]
        walls.solid([(6.9 + a, yy, -1.9 + b) for yy in (y, y + 0.262) for a, b in ring], [(1, 0, 4, 5)[::-1], (2, 1, 5, 6)[::-1], (3, 2, 6, 7)[::-1], (0, 3, 7, 4)[::-1], (7, 6, 5, 4)], size=1.2, mask=0.55 - 0.1 * k)
core.solid(*lathe((6.9, 0, -1.9), [(0.61, 0), (0.61, 0.3)], 14), wear=0, tone=0)

# Fallen stones: large ones at the breach, smaller ones along the walls.
rubble = Pile("rubble", stone)


def fallen(x, z, s, lift=0.3):
    if outside(x, z) < s * 1.1 + 0.05:
        return
    if rng.random() < 0.55:
        d = unit((rng.gauss(0, 1), rng.gauss(0, 0.35), rng.gauss(0, 1)))
        c = vec(x, max(0, earth(x, z)) + s * lift, z)
        rubble.solid(*beam(c - d * s * 0.75, c + d * s * 0.75, s * 0.95, s * 0.75, rings=2, chew=0.16, sides=2), size=1.2, mask=0.4)
    else:
        rubble.solid(*boulder((x, max(0, earth(x, z)) + s * lift * 0.7, z), s * 0.72, cuts=11, detail=2, flat=0.75), size=1.2, mask=0.4, sharp=30)


for i in range(58):
    a, r = rng.uniform(0, 6.3), abs(rng.gauss(0, 1))
    fallen(-1.45 + math.cos(a) * r * 1.9, -6.0 + math.sin(a) * r * 1.1, rng.uniform(0.18, 0.5))
for cx, cz, n, w in ((-5.2, -3.6, 14, 0.9), (6.0, -3.2, 14, 0.9), (-7.8, -0.4, 22, 1.8), (7.9, 1.0, 16, 1.4), (-3.3, 4.4, 6, 0.6), (3.4, 4.5, 8, 0.7), (2.2, -6.2, 9, 0.8)):
    for i in range(n):
        fallen(cx + rng.gauss(0, w * 0.6), cz + rng.gauss(0, w * 0.55), rng.uniform(0.08, 0.3))

# Briars. Each trunk is a rope of two or three stems that throws off thinner ones.
briar, thorn = Pile("briar", bark), Pile("thorns", bark)
leaves, blooms = [], []


def stem(points, r0, r1, sides, tone, thorns=1.0, foliage=0.0, end=0.0):
    n = len(points)
    radii = np.linspace(r0, r1, n) * np.array([1 + 0.1 * math.sin(i * 0.9 + tone * 9) for i in range(n)])
    if end:
        radii[-6:] *= np.linspace(1, 0.35, 6)
    briar.tube(points, radii, sides, size=0.62, tone=tone, mask=0.0, lump=0.16)
    t = np.gradient(points, axis=0)
    since = 0
    for i in range(2, n - 1):
        since += np.linalg.norm(points[i] - points[i - 1])
        d = unit(t[i])
        out = unit(np.cross(d, unit([rng.gauss(0, 1) for _ in range(3)])))
        if since > (0.2 + radii[i] * 0.9) / thorns:
            since = 0
            size = 0.075 + radii[i] * 0.85
            base = points[i] + out * radii[i] * 0.8
            hook = [base, base + out * size * 0.5 + d * size * 0.12, base + out * size * 0.92 + d * size * 0.42]
            thorn.tube(hook, [size * 0.17, size * 0.09, size * 0.012], 5, size=0.8, tone=0.95, lump=0, cap=False)
        if rng.random() < foliage:
            up = unit(out + vec(0, 0.5, 0.25))
            where = points[i] + out * (radii[i] + 0.02)
            leaves.append((where, up, rng.uniform(0.5, 1.0)))
            if rng.random() < 0.1:
                blooms.append((where + up * 0.08, unit(up + vec(-0.3, 0.1, 0.7)), rng.uniform(0.7, 1.15)))


def trunk(points, r, strands=3, shoots=5, foliage=0.35, reach=1.0):
    path = spline(points, 0.13)
    n = len(path)
    t = np.gradient(path, axis=0)
    side = np.array([unit(np.cross(unit(d), (0.2, 0.4, 1))) for d in t])
    up = np.array([np.cross(unit(d), s) for d, s in zip(t, side)])
    turn, tone = rng.uniform(0, 6), rng.random()
    thin = np.linspace(1, 0.42, n)
    for k in range(strands):
        a = turn + 2 * math.pi * k / strands + np.arange(n) * 0.13 * 0.95
        off = (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up) * (r * 0.62 * thin)[:, None]
        big = r * (0.72 if k == 0 else 0.5)
        stem(path + off, big, big * 0.38, 9 if k == 0 else 7, tone * 0.7 + 0.1 * k, thorns=0.9, foliage=foliage * 0.4, end=1)
    for _ in range(shoots):
        i = rng.randrange(int(n * 0.25), n - 2)
        d = unit(unit(t[i]) * 0.6 + vec(rng.gauss(0, 0.8), rng.uniform(-0.2, 0.9), rng.gauss(0.15, 0.6)))
        p, pts = path[i].copy(), [path[i].copy()]
        length = rng.uniform(0.8, 2.0) * reach
        for q in range(4):
            d = unit(d + vec(rng.gauss(0, 0.4), rng.gauss(-0.12, 0.3), rng.gauss(0, 0.35)))
            p = p + d * length / 4
            p[1] = max(p[1], 0.1)
            # Shoots stay clear of the fight.
            if abs(p[0]) < 5 and p[2] > -2.6 and p[1] < 3.0:
                p[2] = -2.6 if points[0][2] < 0 else p[2]
            pts.append(p.copy())
        rr = r * rng.uniform(0.16, 0.3)
        stem(spline(pts, 0.11), rr, rr * 0.35, 6, rng.random(), thorns=1.3, foliage=foliage, end=1)


# Out of the breach, over the wall and across the yard.
trunk([(-1.9, 0.3, -9.2), (-2.1, 1.3, -7.6), (-2.9, 2.8, -6.6), (-4.4, 3.9, -6.3), (-6.2, 3.6, -5.9), (-7.4, 2.2, -5.4), (-8.0, 0.8, -4.7)], 0.36, 3, 9)
trunk([(-0.9, 0.2, -9.4), (-0.7, 1.4, -7.7), (0.2, 3.0, -6.9), (1.7, 4.0, -6.6), (3.2, 4.3, -6.4), (5.0, 3.6, -5.9), (6.1, 2.5, -4.7), (6.6, 1.2, -4.1)], 0.33, 3, 9)
trunk([(-1.4, 0.2, -8.6), (-1.5, 0.9, -7.2), (-1.0, 0.95, -6.0), (0.1, 0.42, -5.0), (1.3, 0.2, -4.6), (2.4, 0.5, -4.7), (3.2, 0.25, -5.2)], 0.24, 3, 7, 0.45)
trunk([(-1.8, 0.4, -8.4), (-2.3, 1.1, -6.9), (-2.9, 0.8, -5.6), (-3.9, 0.25, -4.7), (-4.8, 0.65, -4.0), (-5.6, 1.6, -3.85), (-6.1, 2.6, -4.2), (-5.7, 3.5, -4.7), (-4.9, 3.9, -4.4)], 0.23, 2, 7, 0.45)
trunk([(-1.3, 0.8, -8.8), (-1.2, 2.4, -7.8), (-1.6, 3.9, -7.3), (-2.4, 5.0, -7.2), (-3.6, 5.6, -7.4), (-4.6, 5.1, -7.7)], 0.2, 2, 6, 0.4)
trunk([(-0.6, 0.8, -9), (-0.3, 2.6, -8), (0.3, 4.2, -7.6), (1.2, 5.3, -7.7), (2.3, 5.5, -8), (3.0, 4.9, -8.3)], 0.17, 2, 5, 0.4)
trunk([(7.9, 0, -5.8), (7.2, 1.4, -5.6), (6.9, 2.9, -6.3), (7.1, 4.4, -6.9), (7.9, 5.6, -6.7), (8.9, 6.6, -6.8)], 0.2, 2, 6, 0.4)
# A long arm over the left side of the picture.
trunk([(-7.6, 0, 1.6), (-7.3, 1.7, 1.9), (-6.4, 3.1, 1.7), (-5.0, 3.6, 1.5), (-3.9, 3.45, 1.35), (-2.9, 3.35, 1.1), (-2.1, 3.0, 0.9)], 0.13, 2, 8, 0.8, 0.45)
trunk([(8.0, 0, 2.6), (7.6, 1.2, 2.2), (7.8, 2.3, 1.2), (8.3, 3.0, 0)], 0.16, 2, 5, 0.5, 0.8)
# Runners low along the near edge.
trunk([(-5.2, 0.1, 2.7), (-4.0, 0.36, 2.95), (-3.0, 0.1, 2.8), (-2.2, 0.26, 3.0), (-1.5, 0.05, 3.1), (-0.9, 0.0, 3.5)], 0.085, 2, 7, 0.6, 0.3)
trunk([(5.4, 0.1, 2.8), (4.2, 0.4, 2.9), (3.2, 0.12, 2.8), (2.5, 0.24, 3.0), (1.9, 0.0, 3.3)], 0.085, 2, 7, 0.6, 0.3)

# Ivy over the walls and moss-green tufts between the stones.
for cx, cy, w, h, n in ((-9.6, 2.6, 1.7, 0.9, 120), (-6.6, 3.2, 1.8, 0.4, 70), (1.6, 3.0, 0.9, 0.5, 60), (6.9, 1.7, 1.0, 1.2, 110), (5.0, 3.3, 1.2, 0.3, 50), (-4.2, 1.0, 0.5, 0.9, 40)):
    for i in range(n):
        x, y = cx + rng.gauss(0, w * 0.5), cy + rng.gauss(0, h * 0.5)
        if 0.05 < y < 3.7 and back(x + 11.5, min(y, 3.2)):
            leaves.append((vec(x, y, -6.93), unit((rng.gauss(0, 0.25), 0.25, 1)), rng.uniform(0.55, 1.0)))
grass = []
while len(grass) < 1500:
    x, z = rng.uniform(-9, 9), rng.uniform(-6.6, 5.6)
    d = outside(x, z)
    if rng.random() > min(1, 0.03 + d * 0.26) * (0.45 + fbm((x, 5, z), 0.6)):
        continue
    if 3 < z and abs(x) < 1.6 and d > 0:
        continue
    y = max(earth(x, z), -0.035)
    small = 0.45 if d < 0.1 else min(1.25, 0.6 + d * 0.22)
    grass.append((vec(x, y, z), unit((rng.gauss(0, 0.12), 1, rng.gauss(0, 0.12))), small * rng.uniform(0.7, 1.25)))
petals = []
for i in range(190):
    x, z = rng.gauss(-0.6, 3.0), rng.uniform(-5.5, 3.4)
    petals.append((vec(x, max(0.012, earth(x, z) + 0.06), z), unit((rng.gauss(0, 0.2), 1, rng.gauss(0, 0.2))), rng.uniform(0.6, 1.2)))


# Small shapes that the game copies.
def leaf(pile, at, along, up, w, h, tone, bend=0.25):
    along, up = unit(along), unit(up)
    side = np.cross(along, up)
    at = vec(*at)
    a = at + along * h * 0.42 - up * h * bend * 0.15
    tip = at + along * h - up * h * bend
    v = [at, a + side * w / 2 + up * w * 0.16, a - side * w / 2 + up * w * 0.16, a, tip]
    uv = [(0.1, 0.1)] * 5
    m = [(tone, 0, 0), (tone, 0.7, 0), (tone, 0.7, 0), (tone, 0.2, 0), (tone, 1, 0)]
    pile.add(v, [(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2)][::1], uv, m)


sprig = Pile("sprig", ground)
for i in range(8):
    a = i * 2.4
    d = vec(math.cos(a), 0.35 + 0.1 * (i % 3), math.sin(a))
    leaf(sprig, d * 0.02 + vec(0, 0.02 * i / 3, 0), d, vec(-math.cos(a) * 0.5, 1, -math.sin(a) * 0.5), 0.115 + 0.02 * (i % 2), 0.17 + 0.03 * (i % 3), i / 8, 0.35)
tuft = Pile("tuft", ground)
for i in range(9):
    a, r = i * 2.4, 0.03 + 0.01 * (i % 4)
    h, w = 0.12 + 0.05 * (i % 3), 0.011
    out = vec(math.cos(a), 0, math.sin(a))
    side = vec(-out[2], 0, out[0])
    b = out * r
    m1, m2 = b + vec(0, h * 0.55, 0) + out * h * 0.16, b + vec(0, h, 0) + out * h * 0.5
    tuft.add([b - side * w, b + side * w, m1 - side * w * 0.8, m1 + side * w * 0.8, m2], [(0, 1, 3, 2), (2, 3, 4)], [(0.2, 0.2)] * 5, [(i / 9, 0, 0)] * 2 + [(i / 9, 0.5, 0)] * 2 + [(i / 9, 1, 0)])
rose = Pile("rose", ground)
for ring, (n, tilt, s) in enumerate(((5, 0.35, 0.075), (4, 0.8, 0.06), (3, 1.2, 0.045))):
    for i in range(n):
        a = 2 * math.pi * i / n + ring * 0.7
        o = vec(math.cos(a), 0, math.sin(a))
        side = vec(-o[2], 0, o[0])
        d = o * math.cos(tilt) + vec(0, math.sin(tilt), 0)
        b = o * 0.008 + vec(0, 0.012 * ring, 0)
        up = unit(np.cross(side, d))
        up = up if up[1] > 0 else -up
        m, e = b + d * s * 0.55, b + d * s + up * s * 0.05
        rose.add([b, m - side * s * 0.62, m + side * s * 0.62, m - up * s * 0.12, e - side * s * 0.36, e + side * s * 0.36], [(0, 3, 1), (0, 2, 3), (1, 3, 4), (3, 5, 4), (3, 2, 5)], [(0.3, 0.3)] * 6, [(ring / 3, 0, 0), (ring / 3, 0.6, 0), (ring / 3, 0.6, 0), (ring / 3, 0.2, 0), (ring / 3, 1, 0), (ring / 3, 1, 0)])

# Camp, around spots.camp but kept at the origin so that the game can place it.
camp = Pile("camp", stone)
for i in range(10):
    a = 2 * math.pi * i / 10 + rng.uniform(-0.1, 0.1)
    camp.solid(*boulder((math.cos(a) * 0.43, 0.06, math.sin(a) * 0.4), rng.uniform(0.1, 0.14), cuts=10, detail=1, flat=0.8), size=0.8, mask=0.1)
campwood = Pile("campwood", bark)
for i in range(5):
    a = i * 1.31 + 0.3
    o = vec(math.cos(a), 0, math.sin(a))
    campwood.tube(spline([o * 0.3 + vec(0, 0.05, 0), o * 0.14 + vec(0, 0.15, 0), o * -0.02 + vec(0, 0.32, 0)], 0.09), np.linspace(0.05, 0.035, len(spline([o * 0.3 + vec(0, 0.05, 0), o * 0.14 + vec(0, 0.15, 0), o * -0.02 + vec(0, 0.32, 0)], 0.09))), 7, size=0.5, lump=0.25, mask=0.8)
# Seats: a fallen lintel, a stump of briar and a block.
camp.solid(*beam((-2.25, 0.17, -0.75), (-1.6, 0.18, 0.55), 0.42, 0.34, rings=4, chew=0.12), size=1.1, mask=0.35)
camp.solid(*beam((1.85, 0.16, 0.55), (2.1, 0.17, -0.6), 0.44, 0.33, rings=4, chew=0.12), size=1.1, mask=0.35)
log = spline([(-0.75, 0.2, -1.72), (0, 0.21, -1.8), (0.8, 0.19, -1.68)], 0.12)
campwood.tube(log, np.full(len(log), 0.2) + np.array([0.02 * math.sin(i) for i in range(len(log))]), 11, size=0.7, lump=0.2)
# Supplies: a pot over the fire on three briar poles, sacks, a bedroll and a crate.
for i in range(3):
    a = 0.5 + i * 2.1
    foot, top3 = vec(math.cos(a) * 0.62, 0, math.sin(a) * 0.62), vec(-math.cos(a) * 0.05, 1.42, -math.sin(a) * 0.05)
    pole = spline([foot, foot * 0.55 + top3 * 0.45 + vec(0.02, 0, 0.02), top3], 0.2)
    campwood.tube(pole, np.linspace(0.032, 0.024, len(pole)), 6, size=0.5, lump=0.3)
campiron = Pile("campiron", bark)
kettle(campiron, (0, 0.72, 0), 0.17, size=0.5, tone=0.4)
campiron.tube([(-0.15, 0.94, 0), (-0.1, 1.08, 0), (0, 1.14, 0), (0.1, 1.08, 0), (0.15, 0.94, 0)], [0.009] * 5, 5, lump=0)
campiron.tube([(0, 1.13, 0), (0.004, 1.25, 0), (0, 1.38, 0)], [0.008] * 3, 5, lump=0)
campcloth = Pile("campcloth", stone)
sack(campcloth, (-2.75, 0, -0.45), 0.5, 0.1, size=0.6, tone=0.5)
sack(campcloth, (-2.5, 0, -1.0), 0.42, -0.12, size=0.6, tone=0.9)
bedroll(campcloth, (2.5, 0.16, -0.95), (3.05, 0.16, -0.45), 0.15, size=0.6, tone=0.2)
crate(campwood, (2.75, 0, 0.25), 0.62, 0.42, 0.44, 0.5, size=2.4, tone=0.7)

solids = [p.build() for p in (floor, soil, walls, core, keep, rubble, briar, thorn, iron)]
parts = [p.build() for p in (sprig, tuft, rose)]
rest = [p.build() for p in (camp, campwood, campiron, campcloth)]


def sky(n, d):
    """Peach at the horizon, strongest in the west, blue violet above."""
    x, y, z = d[0], d[1], d[2]
    west = n.math("MULTIPLY_ADD", x, -0.5)
    west.node.inputs[2].default_value = 0.5
    high = n.math("POWER", n.math("MAXIMUM", z, 0.0), 0.55)
    low = n.mix(west, rgb("9a8aa6"), rgb("ffb27a"))
    return n.mix(n.ramp(z, -0.08, 0.02), rgb("4d4a34"), n.mix(high, low, rgb("6f92e6")))


# The camp is set aside so that its shapes neither shade nor catch the yard.
for o in rest:
    o.location.x = 100
daylight(solids + rest, sky, (SUN, "ffc68a", 4.2), strength=1.35)
for o in parts:
    c = o.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", [1.0] * len(c.data) * 4)
for o in rest:
    o.location.x = 0
lit = [solids[i] for i in (0, 1, 2, 5, 6)]
points = [spots(name, p, nearest(lit, p, r)) for name, p, r in (("at_leaves", leaves, 0.1), ("at_blooms", blooms, 0.1), ("at_grass", grass, 0.06), ("at_petals", petals, 0.03))]
print("leaves", len(leaves), "blooms", len(blooms))
export("areas/3", solids + parts + rest + points)
