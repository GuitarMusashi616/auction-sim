"""Ashen Cathedral: the nave after the fire. See places.py."""

import math
import numpy as np
from paint import reset, rgb
from places import Pile, beam, bedroll, boulder, chip, courses, crack, crate, daylight, export, extrude, fbm, kettle, lathe, nearest, sack, seed, spline, spots, swatch, tile, unit, vec

reset()
rng = seed(44)
stone = tile("stone", "rock_08", "82807f", contrast=1.2, saturation=0.3, relief=1.0, cavity=0.9)
ash = tile("ash", "burned_ground_01", "96969a", contrast=0.7, saturation=0.2, relief=0.8, cavity=0.5, strokes=8, size=512)
char = tile("char", "rough_wood", "332d2c", contrast=1.3, saturation=0.4, relief=1.3, cavity=1.0, size=512)
SUN = (4.6, 7.4, -9.0)
BAYS = (-3.6, -7.0, -10.4)
WIDE = 4.3
END = -15.2


def outside(x, z):
    return max(abs(x) - 4.7, z - 2.5, -1.9 - z, 0)


def drift(x, z):
    """Ash banked against the walls and piers."""
    d = outside(x, z)
    h = -0.03 + 0.03 * fbm((x, 0, z), 0.8) * min(1, d)
    h += 0.2 * min(1, max(0, d - 0.6) * 0.3) * max(0, 0.45 + fbm((x, 4, z), 0.5))
    for k in (-1, 1):
        for b in BAYS:
            h += 0.16 * math.exp(-(((x - k * WIDE) / 0.95) ** 2 + ((z - b) / 0.95) ** 2)) * min(1, d * 2)
    h += 0.75 * math.exp(-(((x + 1.0) / 2.3) ** 2 + ((z + 9.4) / 1.5) ** 2))
    return h


# Floor: large squares with a dark border, cracked by falling timbers.
floor = Pile("floor", stone)
size = 1.12
for j in range(-15, 9):
    for i in range(-8, 9):
        cx, cz = i * size, j * size + 0.3
        if cz > 9 or cz < END:
            continue
        lane = abs(i) == 2
        d = outside(cx, cz)
        parts = [((cx, cz), size, size)]
        if lane:
            parts = [((cx + a, cz + b), size / 2, size / 2) for a in (-size / 4, size / 4) for b in (-size / 4, size / 4)]
        for (px, pz), w, h in parts:
            j2 = lambda: rng.uniform(-0.006, 0.006)
            g = 0.011
            poly = [(-w / 2 + g + j2(), -h / 2 + g + j2()), (w / 2 - g + j2(), -h / 2 + g + j2()), (w / 2 - g + j2(), h / 2 - g + j2()), (-w / 2 + g + j2(), h / 2 - g + j2())]
            broken = rng.random() < (0.3 if d < 0.1 else 0.45)
            pieces = crack(chip(poly, 0.18, 0.07), rng.choice([1, 1, 2, 3])) if broken else [np.array(poly)]
            base = 0.12 if lane and (int(px * 8) + int(pz * 8)) % 2 else rng.uniform(0.35, 1)
            soot = 0.44 + 0.62 * fbm((px, 8, pz), 0.42) + min(0.35, d * 0.07)
            for p in pieces:
                loose = 0.002 if d < 0.1 else (0.02 if broken else 0.006)
                floor.prism(p, (px, rng.uniform(-loose, loose * 0.3), pz), (1, 0, 0), (0, 0, -1), 0.12, chamfer=0.011, tone=base + rng.uniform(-0.06, 0.06), mask=soot, size=1.7, dome=0.002, tilt=0.0015 + loose * 0.5)
dust = Pile("dust", ash)
even = lambda a, b, s: list(np.arange(a, b + 0.001, s))
dust.grid(even(-11, 11, 0.25), even(END, 3.4, 0.25) + even(4, 12, 1), drift, size=1.8)

walls = Pile("walls", stone)
core = Pile("core", stone)


def wall(a, b, base, height, standing=lambda u, y: True, soot=0.1, course=(0.42, 0.55), length=(0.7, 1.3), rough=0.008, openings=()):
    """Openings are (middle, half width, bottom, springing), along the wall. Stones are
    cut to fit them, and smoke has blackened the wall above."""
    a, b = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
    ux = unit(b - a)
    n = np.cross(ux, (0, 1, 0))
    for p in courses(np.linalg.norm(b - a), height, course, length, 0.007):
        lo, hi, y0, y1 = p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()
        y = (y0 + y1) / 2 + base
        pieces = [(lo, hi)]
        for mid, w, low, spring in openings:
            if y < low:
                continue
            half = w
            if y > spring:
                r = w * 1.25
                if y - spring >= r:
                    continue
                half = math.sqrt(r * r - (y - spring) ** 2) - (r - w)
                if half <= 0:
                    continue
            cut = []
            for l, h in pieces:
                cut += [(l, min(h, mid - half)), (max(l, mid + half), h)]
            pieces = [(l, h) for l, h in cut if h - l > 0.05]
        for l, h in pieces:
            c = vec((l + h) / 2, (y0 + y1) / 2)
            if not standing(c[0], y):
                continue
            edge = not all(standing(c[0] + dx, y + dy) for dx, dy in ((0.6, 0), (-0.6, 0), (0, 0.5), (0, -0.4)))
            w, t = (h - l) / 2, (y1 - y0) / 2
            o = a + ux * c[0] + vec(0, y, 0) + n * rng.gauss(0, rough)
            # A dark sheet behind the joints keeps the sky from shining through.
            back = [o - n * 0.11 + ux * i + vec(0, j, 0) for i, j in ((-w - 0.015, -t - 0.015), (w + 0.015, -t - 0.015), (w + 0.015, t + 0.015), (-w - 0.015, t + 0.015))]
            core.add(back, [(0, 1, 2, 3)], [(0, 0)] * 4, [(0.1, 0, 0)] * 4)
            smoke = sum(math.exp(-((c[0] - mid) / (ww * 1.1)) ** 2) * max(0, 1 - (y - spring - ww) / 3.2) for mid, ww, low, spring in openings if y > spring)
            tone = min(1, max(0, 0.72 + rng.gauss(0, 0.13) - 0.85 * smoke + 0.4 * fbm(o, 0.35)))
            walls.prism(chip([(-w, -t), (w, -t), (w, t), (-w, t)], 0.5 if edge else 0.07, 0.12 if edge else 0.04), o, ux, (0, 1, 0), 0.75 if edge else 0.14, chamfer=0.026 if edge else 0.013, tone=tone, mask=soot + 0.2 * fbm(o, 0.5), size=1.7, tilt=0.02 if edge else 0.003, dome=0.004)


# Pointed arches. An arch is two arcs whose centers lie on the springing line.
def pointed(w, sharp=1.25, n=10):
    """Half width w. Returns points from the left springing over the top."""
    r = w * sharp
    c = r - w
    top = math.acos(c / r)
    left = [(c - r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, top, n)]
    return left + [(-x, y) for x, y in left[-2::-1]]


def arch(pile, place, w, depth, thick, sharp=1.25, n=9, gone=lambda i, k: False, size=1.5, soot=0.1):
    """Stones of an arch. Place turns arch coordinates and depth into the scene."""
    a, b = pointed(w, sharp, n), pointed(w + thick, sharp * w / (w + thick) + thick / (w + thick), n)
    k = len(a) - 1
    for i in range(k):
        if gone(i, k):
            continue
        q = np.array([a[i], b[i], b[i + 1], a[i + 1]])
        c = q.mean(0)
        q = c + (q - c) * 0.985
        at, ux, uy = place(c)
        pile.solid(*extrude((q - c)[::-1] if np.cross(q[1] - q[0], q[2] - q[1]) < 0 else q - c, at, ux, uy, depth, 0.022), size=size, mask=soot, wear=1.0)


# End wall with three tall windows. Each has a stone frame, mullions and glass that
# mostly fell out.
windows = [(0, 1.25, 1.75, 3.9), (-3.25, 0.8, 1.95, 3.1), (3.25, 0.8, 1.95, 3.1)]


def inside(x, y, grow=0.0):
    for cx, w, low, tall in windows:
        w += grow
        if abs(x - cx) < w and low - grow < y < low + tall:
            return True
        r = w * 1.25
        yy = y - low - tall
        if yy >= 0 and math.hypot(abs(x - cx) + r - w, yy) < r:
            return True
    return False


ends = (-7.5, END), (7.5, END)
wall(*ends, 0, 8.6, openings=[(cx + 7.5, w + 0.14, low, low + tall) for cx, w, low, tall in windows])
glass = Pile("glass", stone)
lead = Pile("lead", char)
for cx, w, low, tall in windows:
    flat = lambda at, x=cx, y=low + tall, z=END + 0.12: (lambda c: ((x + c[0], y + c[1], at), (1, 0, 0), (0, 1, 0)))
    arch(walls, flat(END + 0.14), w, 0.55, 0.3, n=8, size=1.4)
    arch(walls, flat(END - 0.12), w * 0.86, 0.3, w * 0.13, n=7, size=1.4)
    for s in (-1, 1):
        y = low
        while y < low + tall - 0.02:
            h = min(rng.uniform(0.5, 0.7), low + tall - y)
            walls.solid(*beam((cx + s * (w + 0.15), y + 0.004, END - 0.12), (cx + s * (w + 0.15), y + h - 0.004, END - 0.12), 0.3, 0.52, up=(0, 0, 1), rings=1, chew=0.025, sides=2), size=1.4)
            walls.solid(*beam((cx + s * w * 0.93, y, END - 0.25), (cx + s * w * 0.93, y + h, END - 0.25), w * 0.13, 0.28, up=(0, 0, 1), rings=1, chew=0.03, sides=1), size=1.4)
            y += h
    walls.solid(*beam((cx - w - 0.42, low - 0.1, END), (cx + w + 0.42, low - 0.1, END), 0.75, 0.2, rings=3, chew=0.05, sides=2), size=1.4, mask=0.5)
    # Mullions with small arches above them, some snapped off.
    lights = 3 if w > 1 else 2
    step = 2 * w * 0.88 / lights
    for i in range(1, lights):
        x = cx - w * 0.88 + i * step
        cut = 1.5 if (cx > 0 and i == 1) else 99
        y = low
        while y < min(low + tall + 0.1, low + cut):
            walls.solid(*beam((x, y, END - 0.25), (x, y + 0.78, END - 0.25), 0.1, 0.22, up=(0, 0, 1), rings=1, chew=0.05, sides=1), size=1.4)
            y += 0.78
    for i in range(lights):
        x = cx - w * 0.88 + (i + 0.5) * step
        if cx > 0:
            continue
        arch(walls, flat(END - 0.16, x, low + tall - 0.35), step / 2 - 0.05, 0.2, 0.08, n=5, size=1.4)
    # Tracery: a ring in the head of the window.
    rr = w * 0.36
    ring = [(cx + math.cos(a) * rr, low + tall + w * 0.62 + math.sin(a) * rr, END - 0.25) for a in np.linspace(0, 2 * math.pi, 17)]
    if cx <= 0:
        walls.tube(ring, [0.055] * 17, 6, size=1.4, lump=0.05, cap=False)
    # Leading and shards. Panes that remain sit along the edges and higher up.
    pane = step / 2
    rows = int((tall + w * 1.1) / 0.42)
    for r in range(rows):
        y = low + r * 0.42
        lead.solid(*beam((cx - w * 0.9, y, END - 0.27), (cx + w * 0.9, y + rng.uniform(-0.02, 0.02), END - 0.27), 0.025, 0.025, rings=2, chew=0.3, sides=1), size=0.8) if inside(cx + w * 0.6, y + 0.2) and rng.random() < 0.75 else None
        for c in range(lights * 2):
            x = cx - w * 0.88 + (c + 0.5) * pane
            if not inside(x + pane / 2, y + 0.42, -0.05) or not inside(x - pane / 2, y + 0.42, -0.05):
                continue
            stay = 0.34 + 0.2 * (c in (0, lights * 2 - 1)) + 0.3 * (y - low) / tall
            if rng.random() > stay:
                continue
            poly = [(-pane / 2, 0), (pane / 2, 0), (pane / 2, 0.42), (-pane / 2, 0.42)]
            for piece in crack(poly, rng.choice([0, 1, 1, 2])):
                if rng.random() < 0.82:
                    glass.prism(piece, (x, y, END - 0.28), (1, 0, 0), (0, 1, 0), 0.01, chamfer=0.004, tone=rng.random(), wear=0)
# Wall behind the frames so no light leaks around them.
core.prism([(-9, 0), (9, 0), (9, 1.7), (-9, 1.7)], (0, 0, END - 0.1), (1, 0, 0), (0, 1, 0), 0.8, wear=0, tone=0.1)

# Piers of clustered columns.
piers = Pile("piers", stone)


def pier(x, z, height, broken=False):
    """A cluster of shafts, cut in drums like the real thing."""
    def lobes(a, h):
        """Eight round shafts around a core, four of them thicker."""
        best = 0.76
        for i in range(8):
            r, d = (0.27, 0.86) if i % 2 == 0 else (0.17, 0.84)
            q = (a - i * math.pi / 4 + math.pi) % (2 * math.pi) - math.pi
            if abs(q) < 1 and abs(d * math.sin(q)) < r:
                best = max(best, d * math.cos(q) + math.sqrt(r * r - (d * math.sin(q)) ** 2))
        return best

    soot = 0.2
    piers.solid(*lathe((x, 0, z), [(0.98, 0), (0.98, 0.26), (0.92, 0.32)], 8, turn=math.pi / 8), size=1.6, mask=0.55, sharp=30)
    piers.solid(*lathe((x, 0.32, z), [(0.8, 0), (0.83, 0.07), (0.78, 0.15), (0.68, 0.2), (0.72, 0.27), (0.63, 0.34)], 48, lobes), size=1.6, mask=0.35, sharp=60)
    y = 0.66
    while y < height - 0.05:
        h = min(rng.uniform(0.75, 1.1), height - y)
        last = broken and y + h >= height - 0.05
        q = [(0.55, 0.0), (0.565, 0.015), (0.565, h - 0.015), (0.55, h - 0.004)]
        v, f = lathe((x, y, z), q, 48, lobes)
        for i in range(len(v)):
            v[i] += vec(*(0.02 * fbm(v[i] + k * 9, 1.5) for k in range(3)))
        if last:
            top = v[:, 1] > y + h * 0.4
            v[top, 1] += np.array([0.55 * fbm(p * vec(1, 0, 1), 1.6) for p in v[top]]) - 0.1
        piers.solid(v, f, size=1.6, mask=soot + 0.25 * max(0, 1 - y), sharp=70, tone=0.45 + 0.35 * rng.random(), wear=0.8)
        y += h
    if broken:
        return
    piers.solid(*lathe((x, height, z), [(0.56, 0), (0.62, 0.04), (0.57, 0.09), (0.6, 0.2), (0.72, 0.36), (0.86, 0.46), (0.86, 0.5)], 48, lobes), size=1.6, sharp=50)
    # Carved leaves on the capital.
    for i in range(12):
        a = 2 * math.pi * i / 12
        o = vec(math.cos(a), 0, math.sin(a))
        c = vec(x, height, z) + o * 0.63
        piers.tube(spline([c + vec(0, 0.1, 0), c + o * 0.05 + vec(0, 0.26, 0), c + o * 0.17 + vec(0, 0.36, 0), c + o * 0.2 + vec(0, 0.3, 0)], 0.08), np.linspace(0.075, 0.03, len(spline([c + vec(0, 0.1, 0), c + o * 0.05 + vec(0, 0.26, 0), c + o * 0.17 + vec(0, 0.36, 0), c + o * 0.2 + vec(0, 0.3, 0)], 0.08))), 6, size=1.2, tone=0.8, lump=0.1)
    piers.solid(*lathe((x, height + 0.5, z), [(0.98, 0), (1.0, 0.05), (1.0, 0.14)], 8, turn=math.pi / 8), size=1.6, sharp=30)


TOP = 4.1
for k in (-1, 1):
    for i, z in enumerate(BAYS):
        lost = k == 1 and i == 1
        pier(k * WIDE, z, 2.0 if lost else TOP, lost)
# A fallen drum beside the broken pier, and its capital.
for (x, y, z), way, r, l in (((2.9, 0.4, -6.6), (0.75, 0.05, 0.65), 0.5, 0.95), ((5.4, 0.42, -5.2), (0.3, 0.1, 1), 0.5, 0.8)):
    v, f = lathe((0, 0, 0), [(r, 0), (r * 1.03, 0.03), (r * 1.03, l - 0.03), (r, l)], 32, lambda a, h: 1 + 0.17 * abs(math.cos(2 * a)) ** 3)
    t = unit(way)
    sx = unit(np.cross((0, 1, 0), t))
    sy = np.cross(t, sx)
    v = np.array([vec(x, y, z) + sx * p[0] + sy * p[2] + t * (p[1] - l / 2) for p in v])
    piers.solid(v, f, size=1.6, mask=0.4, sharp=50)

# Arcades between the piers, along the nave, and the wall above them.
SPAN = 3.4
for k in (-1, 1):
    # One more bay toward the camera, so the row does not simply end.
    for i in range(2):
        z0, z1 = BAYS[i], BAYS[i + 1]
        if k == 1:
            gone = (lambda i, n: i > 5) if i == 0 else (lambda i, n: i < 9)
        else:
            gone = lambda i, n: False
        ux = vec(0, 0, 1 * -k)
        mid = (z0 + z1) / 2
        face = lambda c, k=k, mid=mid, ux=ux: ((k * (WIDE - 0.36), TOP + 0.6 + c[1], mid + ux[2] * c[0]), ux, (0, 1, 0))
        g = (lambda i, n, gone=gone: gone(n - 1 - i, n)) if k == 1 else gone
        arch(walls, face, SPAN / 2 - 0.55, 0.72, 0.4, 1.12, 8, g, soot=0.05)
high = lambda k: (lambda u, y: True)
for k in (-1, 1):
    a, b = ((-WIDE + 0.3, BAYS[0] + 0.8), (-WIDE + 0.3, END)) if k < 0 else ((WIDE - 0.3, END), (WIDE - 0.3, BAYS[0] + 0.8))

    def up(u, y, k=k):
        z = BAYS[0] + 0.8 - u if k < 0 else END + u
        for i in range(-1, 3):
            mid = BAYS[0] - SPAN * (i + 0.5)
            w = SPAN / 2 - 0.12
            if abs(z - mid) < w and math.hypot(abs(z - mid) + w * 0.12, y - TOP - 0.6) < w * 1.12:
                return False
        if k > 0 and z > -10.3:
            return y < 4.9 + 1.4 * max(0, (-8.9 - z)) and z < -9
        return y < 8.4 + 0.5 * fbm((z, y, k), 0.8)

    wall(a, b, TOP + 0.62, 4.0, up)

# Aisle walls. A framed window stands in every bay, and on the right the wall is down.
for k in (-1, 1):
    z0, z1 = BAYS[0] + 6, END
    a, b = ((-7.6, z0), (-7.6, z1)) if k < 0 else ((7.6, z1), (7.6, z0))
    along = lambda z, k=k, z0=z0, z1=z1: z0 - z if k < 0 else z - z1
    mids = [BAYS[0] + 3.4 - SPAN * (i + 0.5) for i in range(4)]
    stands = (lambda u, y: True) if k < 0 else (lambda u, y: not -9.0 < END + u < -4.2 or y < 1.5 + 0.5 * fbm((END + u, 0, 3), 1.2) + 0.9 * abs(END + u + 6.8))
    wall(a, b, 0, 7.2, stands, course=(0.46, 0.58), length=(0.8, 1.5), openings=[(along(m), 0.62, 1.75, 4.1) for m in mids])
    ux = vec(0, 0, -k * -1.0) if k < 0 else vec(0, 0, 1)
    ux = vec(0, 0, -1) if k < 0 else vec(0, 0, 1)
    for m in mids:
        if not stands(along(m), 3.0):
            continue
        face = lambda c, k=k, m=m, ux=ux: ((k * 7.52, 4.1 + c[1], m + ux[2] * c[0]), ux, (0, 1, 0))
        arch(walls, face, 0.5, 0.4, 0.24, n=7, size=1.4)
        for q in (-1, 1):
            y = 1.75
            while y < 4.09:
                h = min(rng.uniform(0.45, 0.65), 4.1 - y)
                walls.solid(*beam((k * 7.68, y - 0.004, m + q * 0.65), (k * 7.68, y + h + 0.004, m + q * 0.65), 0.34, 0.36, up=(1, 0, 0), rings=1, chew=0.03, sides=1), size=1.4)
                y += h
        walls.solid(*beam((k * 7.58, 1.5, m - 0.85), (k * 7.58, 1.5, m + 0.85), 0.44, 0.5, rings=2, chew=0.05, sides=2), size=1.4, mask=0.5)
        walls.solid(*beam((k * 7.78, 1.75, m), (k * 7.78, 4.6, m), 0.09, 0.16, up=(1, 0, 0), rings=3, chew=0.06, sides=1), size=1.4)
# Vault ribs that still spring from the left piers toward the hole in the roof.
for i, z in enumerate(BAYS):
    for to in ((0.4, 7.6, z), (-0.6, 7.9, z - 1.7), (-0.6, 7.9, z + 1.7)):
        path = spline([(-WIDE + 0.5, TOP + 0.6, z), (-WIDE + 0.9, TOP + 2.0, z + (to[2] - z) * 0.2), (-2.4, 6.9, z + (to[2] - z) * 0.6), to], 0.3)
        cut = len(path) - (6 if to[2] != z else [3, 8, 0][i])
        walls.tube(path[:cut], [0.15] * cut, 6, size=1.4, lump=0.12, tone=0.6)

# Roof timbers. Some still hang in place, the rest came down.
timber = Pile("timber", char)
for x0, z0, x1, z1, y0, y1 in ((-4.6, -5.3, 4.6, -5.3, 8.2, 8.1), (-4.6, -8.8, 1.4, -8.8, 8.2, 7.6)):
    timber.solid(*beam((x0, y0, z0), (x1, y1, z1), 0.3, 0.38, rings=12, chew=0.16), size=1.1, mask=0.05)
fallen = [
    ((-4.0, 5.6, -8.2), (1.0, 0.25, -5.6), 0.34, 0.4),
    ((3.6, 4.5, -11.4), (0.4, 0.2, -7.4), 0.32, 0.36),
    ((-2.6, 0.32, -9.9), (2.2, 0.72, -8.4), 0.3, 0.34),
    ((5.9, 3.3, -8.2), (3.7, 0.1, -4.6), 0.28, 0.32),
    ((-0.9, 3.0, -10.6), (-2.0, 0.1, -7.2), 0.2, 0.24),
    ((-6.9, 3.4, -4.7), (-5.0, 0.1, -2.7), 0.24, 0.28),
    ((1.5, 0.2, -6.1), (4.3, 0.28, -3.6), 0.2, 0.22),
]
for a, b, w, h in fallen:
    timber.solid(*beam(a, b, w, h, rings=int(np.linalg.norm(vec(*a) - vec(*b)) * 3), chew=0.17, taper=rng.uniform(0.6, 0.85)), size=1.1, mask=0.12)
    # Splintered end.
    t = unit(vec(*b) - vec(*a))
    for _ in range(5):
        o = vec(*a) + vec(rng.gauss(0, w * 0.22), rng.gauss(0, h * 0.22), rng.gauss(0, w * 0.22))
        timber.tube([o + t * 0.2, o - t * rng.uniform(0.05, 0.15), o - t * rng.uniform(0.2, 0.45)], [0.05, 0.035, 0.004], 5, size=1.1, tone=0.9)

# Pews in two rows, burned, toppled and smashed.
pews = Pile("pews", char)


def pew(x, z, turn=0.0, roll=0.0, pitch=0.0, burn=0.0, lift=0.0, width=2.1):
    """Boards placed in the bench's own frame. Burn is the share that is gone."""
    c, s = math.cos(turn), math.sin(turn)
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)

    def put(px, py, pz):
        px, py = px * cr - py * sr, px * sr + py * cr
        py, pz = py * cp - pz * sp, py * sp + pz * cp
        return (x + px * c + pz * s, lift + py, z - px * s + pz * c)

    def board(a, b, w, h, up=(0, 1, 0), rings=6):
        o = vec(*put(0, 0, 0))
        n = vec(*put(*up)) - o
        end = 1 - burn * rng.uniform(0.2, 1)
        b = tuple(np.array(a) + (np.array(b) - np.array(a)) * end) if burn and rng.random() < 0.7 else b
        pews.solid(*beam(put(*a), put(*b), w, h, up=n, rings=rings, chew=0.09 + 0.1 * burn), size=1.2, mask=0.16)

    w = width / 2
    for k in range(3):
        board((-w, 0.43, 0.24 - k * 0.15), (w, 0.43, 0.24 - k * 0.15), 0.14, 0.045)
    for k in range(3):
        board((-w, 0.58 + k * 0.17, -0.2 - k * 0.025), (w, 0.58 + k * 0.17, -0.2 - k * 0.025), 0.035, 0.155)
    board((-w, 1.02, -0.27), (w, 1.02, -0.27), 0.09, 0.06)
    for k in (-1, 1):
        if burn > 0.5 and k > 0:
            continue
        # Ends cut from one plank, with a rounded shoulder.
        prof = [(-0.33, 0), (0.33, 0), (0.33, 0.36), (0.29, 0.5), (0.1, 0.58), (-0.08, 0.78), (-0.14, 1.06), (-0.26, 1.12), (-0.33, 1.05)]
        v, f = [], []
        for off in (0, 0.075):
            v += [put(k * w - 0.037 + off, py, pz) for pz, py in prof]
        n = len(prof)
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        pews.solid(v, f, size=1.2, mask=0.12, sharp=40)


pew(-2.35, -3.3, 0.16)
pew(-2.5, -4.6, -0.08, burn=0.5)
pew(-2.2, -5.8, 0.3, roll=0.1, burn=0.25, lift=-0.05)
pew(2.35, -3.0, -0.3, burn=0.35)
pew(2.7, -4.35, 0.35, pitch=-1.35, lift=0.3)
pew(-6.0, -1.0, 0.55, burn=0.3)
pew(6.3, -1.6, -0.5, pitch=1.5, lift=0.34, burn=0.2)
pew(-5.9, 1.6, 0.9, burn=0.6)

# The altar on its steps, and candle stands beside it.
for k in range(3):
    y = 0.17 * k
    for i in range(5):
        x = (i - 2) * (1.15 - k * 0.12)
        w = 1.15 - k * 0.12
        walls.solid(*beam((x - w / 2 + 0.005, y + 0.085, -12.0 - k * 0.38 - 0.7), (x + w / 2 - 0.005, y + 0.085, -12.0 - k * 0.38 - 0.7), 1.4, 0.168, rings=1, chew=0.03, sides=2), size=1.6, mask=0.45)
altar = Pile("altar", stone)
altar.solid(*beam((-0.95, 0.88, -13.2), (0.95, 0.88, -13.2), 0.72, 0.74, rings=3, chew=0.02), size=1.6, mask=0.25)
altar.solid(*beam((-1.15, 1.3, -13.2), (1.15, 1.3, -13.2), 0.92, 0.14, rings=3, chew=0.05), size=1.6, mask=0.6)

iron = Pile("iron", char)


def stand(x, z, tall, tilt=0.0):
    up = lambda h, r=0: (x + tilt * h + r, h, z)
    for a in (0.5, 2.6, 4.7):
        iron.tube(spline([up(0.22), (x + math.cos(a) * 0.12, 0.16, z + math.sin(a) * 0.12), (x + math.cos(a) * 0.27, 0.02, z + math.sin(a) * 0.27)], 0.08), [0.022] * len(spline([up(0.22), (x + math.cos(a) * 0.12, 0.16, z + math.sin(a) * 0.12), (x + math.cos(a) * 0.27, 0.02, z + math.sin(a) * 0.27)], 0.08)), 6, lump=0.05, size=0.7)
    iron.solid(*lathe((x, 0.18, z), [(0.03, 0), (0.024, tall * 0.45), (0.045, tall * 0.48), (0.045, tall * 0.52), (0.022, tall * 0.55), (0.02, tall - 0.2), (0.06, tall - 0.12), (0.2, tall - 0.04), (0.22, tall), (0.19, tall + 0.015)], 12), size=0.7, sharp=35)


stand(-3.15, -1.98, 1.35)
stand(3.35, -2.05, 1.35)
stand(-1.75, -13.0, 1.5)
stand(1.75, -13.0, 1.5)
# A chandelier that came down with its chain.
hoop = [(0.9 + math.cos(a) * 0.62, 0.2 + 0.13 * math.cos(a + 0.6) + 0.1, -4.6 + math.sin(a) * 0.62) for a in np.linspace(0, 2 * math.pi, 25)]
iron.tube(hoop, [0.03] * 25, 6, lump=0.05, size=0.7, cap=False)
for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
    p = vec(0.9 + math.cos(a) * 0.62, 0.3 + 0.13 * math.cos(a + 0.6), -4.6 + math.sin(a) * 0.62)
    iron.solid(*lathe(p, [(0.02, 0), (0.075, 0.05), (0.08, 0.07)], 8), size=0.7)
    iron.tube([p, vec(0.95, 0.62, -4.7)], [0.012, 0.012], 5, lump=0, size=0.7)

# Rubble below the hole in the roof and around the broken pier.
rubble = Pile("rubble", stone)


def lump(x, z, s):
    if outside(x, z) < s + 0.05:
        return
    y = max(0, drift(x, z))
    if rng.random() < 0.6:
        d = unit((rng.gauss(0, 1), rng.gauss(0, 0.3), rng.gauss(0, 1)))
        c = vec(x, y + s * 0.3, z)
        rubble.solid(*beam(c - d * s * 0.7, c + d * s * 0.7, s, s * 0.75, rings=2, chew=0.15, sides=2), size=1.4, mask=0.45)
    else:
        rubble.solid(*boulder((x, y + s * 0.2, z), s * 0.7, cuts=11, detail=2, flat=0.75), size=1.4, mask=0.45, sharp=30)


for cx, cz, n, w, big in ((-0.8, -9.3, 46, 2.4, 0.42), (4.6, -6.6, 30, 1.3, 0.4), (6.6, -6.6, 16, 1.0, 0.4), (-6.3, -5.6, 10, 0.9, 0.25), (3.6, -2.7, 12, 1.0, 0.16), (-3.9, -2.6, 9, 0.8, 0.14), (-3.2, 3.1, 9, 1.0, 0.15), (3.4, 3.1, 10, 1.0, 0.18), (0.4, -3.2, 9, 1.5, 0.12)):
    for i in range(n):
        lump(cx + rng.gauss(0, w * 0.5), cz + rng.gauss(0, w * 0.4), rng.uniform(big * 0.25, big))
# Charred splinters close to the camera frame the picture.
for a, b, w in (((-4.4, 0.5, 2.5), (-1.7, 0.1, 2.95), 0.24), ((-3.4, 0.1, 2.5), (-2.2, 0.42, 3.1), 0.13), ((4.6, 0.75, 2.6), (1.9, 0.1, 2.85), 0.22), ((3.2, 0.08, 2.5), (2.5, 0.36, 3.1), 0.12)):
    timber.solid(*beam(a, b, w, w * 1.1, rings=9, chew=0.2, taper=0.75), size=1.1, mask=0.14)

# Embers still glow under the fallen beams. The game draws these.
coals = []
for i in range(230):
    a, b, w, h = fallen[rng.randrange(5)]
    t = rng.uniform(0.55, 1)
    p = vec(*a) + (vec(*b) - vec(*a)) * t
    x, z = p[0] + rng.gauss(0, 0.3), p[2] + rng.gauss(0, 0.3)
    if outside(x, z) > 0.1:
        coals.append((vec(x, max(0.02, drift(x, z) + 0.02), z), unit((rng.gauss(0, 0.3), 1, rng.gauss(0, 0.3))), rng.uniform(0.5, 1.3)))
coal = Pile("coal", ash)
v, f = boulder((0, 0, 0), 0.05, cuts=8, detail=1, flat=0.6, turn=0)
coal.solid(v, f, size=1, sharp=20)

# Camp: a fire of pew boards inside a ring of tiles.
camp = Pile("camp", stone)
for i in range(9):
    a = 2 * math.pi * i / 9 + rng.uniform(-0.1, 0.1)
    c, t = vec(math.cos(a) * 0.44, 0.07, math.sin(a) * 0.42), vec(-math.sin(a), 0, math.cos(a))
    camp.solid(*beam(c - t * rng.uniform(0.1, 0.14), c + t * rng.uniform(0.1, 0.14), 0.13, rng.uniform(0.12, 0.17), up=(math.cos(a) * 0.3, 1, math.sin(a) * 0.3), rings=1, chew=0.14, sides=2), size=0.9, mask=0.2)
campwood = Pile("campwood", char)
for i in range(6):
    a = i * 1.07 + 0.2
    o = vec(math.cos(a), 0, math.sin(a))
    campwood.solid(*beam(o * 0.33 + vec(0, 0.04, 0), o * -0.03 + vec(0, 0.34, 0), 0.09, 0.035, rings=3, chew=0.18, sides=2), size=1.0, mask=0)
keep = pews
pews = campwood
pew(-1.95, -0.15, 1.35, width=1.5)
pew(2.0, 0.0, -1.35, width=1.5, burn=0.1)
pews = keep
camp.solid(*beam((-0.65, 0.2, -1.75), (0.6, 0.2, -1.8), 0.46, 0.4, rings=3, chew=0.07), size=1.4, mask=0.35)
campcloth = Pile("campcloth", stone)
bedroll(campcloth, (-2.95, 0.17, -0.7), (-2.65, 0.17, -1.3), 0.16, size=0.6, tone=0.15)
bedroll(campcloth, (-2.95, 0.45, -0.75), (-2.65, 0.45, -1.25), 0.13, size=0.6, tone=0.7)
sack(campcloth, (2.9, 0, -0.75), 0.48, 0.08, size=0.6, tone=0.45)
campiron = Pile("campiron", char)
# A censer and a stack of plate saved from the altar, and a lantern.
campiron.solid(*lathe((2.55, 0, -1.15), [(0.1, 0), (0.11, 0.02), (0.035, 0.05), (0.03, 0.14), (0.13, 0.22), (0.16, 0.32), (0.1, 0.42), (0.03, 0.5), (0.01, 0.56)], 14), size=0.7, tone=0.8)
campiron.solid(*lathe((0.25, 0.4, -1.78), [(0.07, 0), (0.075, 0.015), (0.02, 0.04), (0.02, 0.13), (0.06, 0.17), (0.085, 0.28), (0.08, 0.285), (0.05, 0.19)], 14), size=0.7, tone=0.9)

main = [p.build() for p in (floor, dust, walls, core, piers, timber, pews, altar, iron, rubble, lead)]
panes = glass.build()
small = coal.build()
rest = [p.build() for p in (camp, campwood, campcloth, campiron)]


def sky(n, d):
    """Smoke lit by a low amber sun behind the end wall."""
    y, z = d[1], d[2]
    north = n.math("MULTIPLY_ADD", y, 0.5)
    north.node.inputs[2].default_value = 0.5
    warm = n.mix(north, rgb("8791ab"), rgb("ffc894"))
    high = n.math("POWER", n.math("MAXIMUM", z, 0.0), 0.7)
    return n.mix(n.ramp(z, -0.08, 0.02), rgb("453d38"), n.mix(high, warm, rgb("9fabc6")))


for o in rest:
    o.location.x = 100
panes.hide_render = True
daylight(main + rest, sky, (SUN, "ffc07a", 6.0), lamps=[(-3.15, 1.75, -1.98, "ff9a4a", 60, 0.12), (3.35, 1.75, -2.05, "ff9a4a", 60, 0.12)], strength=1.7)
for o in (panes, small):
    c = o.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", [1.0] * len(c.data) * 4)
for o in rest:
    o.location.x = 0
points = [spots("at_coals", coals, nearest(main[:2], coals, 0.03))]
export("areas/4", main + [panes, small] + rest + points)
