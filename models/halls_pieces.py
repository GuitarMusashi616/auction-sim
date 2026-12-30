"""Furnishings that several halls share. Each takes the Build to add to."""

import math

import numpy as np
from halls_kit import MATERIALS, mark, noise, rng, tau, turn

MATERIALS.update(
    {
        "flame": ("none", "ffb964", 0.5, 0, {"glow": 5, "shine": "ff9a3c"}),
        "lamp": ("none", "ffd08a", 0.4, 0, {"glow": 3.2, "shine": "ffae52"}),
        "ember": ("none", "ff7a2c", 0.8, 0, {"glow": 3, "shine": "ff5a14"}),
    }
)


def candle(b, x, y, z, h=0.16, r=0.022, live=True):
    drip = rng.uniform(0, 6)
    b.lathe(x, y, z, [(r * 1.5, 0), (r * 1.25, 0.012), (r * 1.02, 0.03), (r, h * 0.9), (r * 1.06, h), (r * 0.55, h - 0.004), (0.001, h - 0.008)], "wax", 10, twist=lambda a, k: 1 + 0.07 * np.sin(a * 3 + drip))
    for i in range(2):
        a = rng.uniform(0, tau)
        k = h * rng.uniform(0.35, 0.7)
        b.tube([(x + r * math.cos(a), y + h, z + r * math.sin(a)), (x + r * 1.12 * math.cos(a), y + h - k / 2, z + r * 1.12 * math.sin(a)), (x + r * 1.1 * math.cos(a), y + h - k, z + r * 1.1 * math.sin(a))], [0.004, 0.005, 0.007], "wax", 5)
    b.tube([(x, y + h - 0.008, z), (x + 0.002, y + h + 0.014, z)], 0.0025, "ink", 4)
    if live:
        mark("candle", x, y + h + 0.032, z)


def candlestick(b, x, y, z, tall=0.2, wax=0.15, metal="brass"):
    b.lathe(x, y, z, [(0.001, 0), (0.075, 0), (0.078, 0.01), (0.06, 0.022), (0.024, 0.034), (0.014, 0.06), (0.026, 0.075), (0.013, 0.09), (0.012, tall * 0.7), (0.024, tall * 0.76), (0.013, tall * 0.82), (0.016, tall * 0.94), (0.05, tall * 0.96), (0.054, tall + 0.008), (0.03, tall), (0.001, tall)], metal, 16)
    candle(b, x, y + tall, z, wax)


def candelabra(b, x, y, z, metal="brass", size=1.0, turned=0.0):
    with b.at(x, y, z, spin=turn(y=turned), scale=size):
        b.lathe(0, 0, 0, [(0.001, 0), (0.1, 0), (0.105, 0.012), (0.085, 0.026), (0.035, 0.045), (0.018, 0.075), (0.034, 0.1), (0.016, 0.125), (0.014, 0.25), (0.03, 0.27), (0.016, 0.29), (0.016, 0.33), (0.001, 0.335)], metal, 16)
        for k in (-1, 1):
            b.tube([(0, 0.24, 0), (k * 0.07, 0.2, 0), (k * 0.15, 0.22, 0), (k * 0.165, 0.29, 0)], [0.011, 0.01, 0.009, 0.01], metal, 7, smooth=3)
            b.tube([(k * 0.07, 0.2, 0), (k * 0.1, 0.24, 0), (k * 0.075, 0.262, 0), (k * 0.06, 0.24, 0)], [0.006, 0.006, 0.005, 0.004], metal, 6, smooth=3)
    for k in (-1, 0, 1):
        lift = 0.33 if k == 0 else 0.29
        c, s = math.cos(turned), math.sin(turned)
        px, pz = x + k * 0.165 * size * c, z - k * 0.165 * size * s
        b.lathe(px, y + lift * size, pz, [(0.012, 0), (0.042, 0.006), (0.046, 0.016), (0.028, 0.01), (0.001, 0.01)], metal, 12)
        candle(b, px, y + (lift + 0.01) * size, pz, (0.13 if k else 0.16) * size)


def lantern(b, x, y, z, drop=0.6, size=1.0, metal="iron"):
    """A six-sided lamp. Y is the middle of the glass, drop the length of the chain."""
    with b.at(x, y, z, scale=size):
        ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, tau, 7)[:-1] + 0.52]
        b.lathe(0, 0, 0, [(0.001, -0.25), (0.012, -0.245), (0.02, -0.225), (0.045, -0.21), (0.12, -0.185), (0.135, -0.165), (0.135, -0.15), (0.1, -0.148), (0.001, -0.148)], metal, 6, sharp=20)
        b.lathe(0, 0, 0, [(0.12, 0.148), (0.165, 0.15), (0.17, 0.165), (0.12, 0.2), (0.06, 0.265), (0.05, 0.29), (0.062, 0.3), (0.045, 0.318), (0.012, 0.33), (0.001, 0.332)], metal, 6, sharp=20)
        for c, s in ring:
            b.tube([(0.118 * c, -0.155, 0.118 * s), (0.142 * c, 0.155, 0.142 * s)], 0.0085, metal, 5)
        for h, r in ((-0.05, 0.126), (0.055, 0.134)):
            for (c, s), (u, v) in zip(ring, ring[1:] + ring[:1]):
                b.tube([(r * c, h, r * s), (r * u, h, r * v)], 0.0045, metal, 4)
        b.lathe(0, 0, 0, [(0.105, -0.146), (0.126, 0.146)], "lamp", 6, sharp=20)
        b.tube([(math.sin(t) * 0.035, 0.36 - math.cos(t) * 0.035, 0) for t in np.linspace(0, tau, 11)], 0.007, metal, 5, closed=True)
        h, i = 0.4, 0
        while h < drop / size:
            long = [(0.016 * math.sin(t) * (1 if i % 2 else 0), h + 0.034 * -math.cos(t), 0.016 * math.sin(t) * (0 if i % 2 else 1)) for t in np.linspace(0, tau, 9)]
            b.tube(long, 0.005, metal, 4, closed=True)
            h += 0.056
            i += 1
    mark("halo", x, y, z + 0.16 * size, size=1.5 * size, color="ff9a3a", power=0.3)


def coin(b, x, y, z, r=0.03, metal="gold", spin=None):
    b.lathe(x, y, z, [(r, 0), (r * 1.03, 0.006), (r * 0.86, 0.007), (r * 0.8, 0.005), (0.001, 0.0056)], metal, 11, spin=spin, tone=0.18)


def stack(b, x, y, z, n, r=0.03, metal="gold"):
    """Coins piled by a careful hand: a few layers modeled as one, the top one loose."""
    rows = []
    for i in range(n):
        h = i * 0.008
        rows += [(r * 1.03, h), (r * 0.98, h + 0.0078)]
    lean = rng.uniform(-0.05, 0.05, 2)
    b.lathe(x, y, z, rows, metal, 10, spin=turn(lean[0], 0, lean[1]), tone=0.14)
    coin(b, x + rng.uniform(-0.004, 0.004), y + n * 0.008, z + rng.uniform(-0.004, 0.004), r, metal, turn(lean[0], 0, lean[1]))


def hoard(b, x, y, z, w, d, piles, scatter=8, metal="gold"):
    spots = []
    for _ in range(300):
        if len(spots) == piles:
            break
        p = rng.uniform(-1, 1, 2) * (w / 2, d / 2)
        if all(np.hypot(*(p - q)) > 0.066 for q in spots):
            spots.append(p)
            stack(b, x + p[0], y, z + p[1], int(rng.integers(3, 15)), metal=metal)
    for _ in range(scatter):
        p = rng.uniform(-1, 1, 2) * (w * 0.62, d * 0.62)
        if all(np.hypot(*(p - q)) > 0.06 for q in spots):
            spots.append(p)
            coin(b, x + p[0], y, z + p[1], metal=metal)


def ingot(b, x, y, z, spin=0.0, w=0.21, h=0.055, d=0.085):
    b.block(x, y + h / 2, z, w, h, d, "gold", bevel=0.007, spin=turn(y=spin), bend=lambda p: p * np.stack([1 - (p[:, 1] / h + 0.5) * 0.12, np.ones(len(p)), 1 - (p[:, 1] / h + 0.5) * 0.26], 1), wear=0.0015, tone=0.1, seg=0.3)


def book(b, x, y, z, w=0.26, h=0.055, d=0.19, cover="hide", spin=0.0, upright=False):
    """Lies flat with the spine toward the camera, or stands with the spine out."""
    with b.at(x, y, z, spin=turn(y=spin) @ (turn(z=math.pi / 2) if upright else np.eye(3))):
        o = h / 2 if not upright else 0
        b.block(0, o, -0.004, w * 0.965, h * 0.78, d * 0.95, "paper", bevel=0.002, tone=0.04)
        for k in (-1, 1):
            b.block(0, o + k * h * 0.44, 0, w, h * 0.12, d, cover, bevel=0.003, tone=0.08)
        b.hoop(0, o, d / 2 - 0.002, h * 0.44, [(0.0, -w / 2), (0.004, -w / 2), (0.004, w / 2), (0.0, w / 2)], cover, 6, spin=np.array([[0, 0, 1.0], [0, 1, 0], [1, 0, 0]]) @ turn(z=-math.pi / 2))
        for t in (-0.32, 0.32):
            b.hoop(t * w, o, d / 2 - 0.002, h * 0.44 + 0.004, [(0.0, -0.006), (0.003, -0.006), (0.003, 0.006), (0.0, 0.006)], "brass", 6, spin=np.array([[0, 0, 1.0], [0, 1, 0], [1, 0, 0]]) @ turn(z=-math.pi / 2))


def scroll(b, x, y, z, w=0.26, r=0.02, spin=0.0):
    with b.at(x, y + r, z, spin=turn(y=spin)):
        b.tube([(-w / 2, 0, 0), (w / 2, 0, 0)], r, "paper", 10)
        b.tube([(-0.012, 0, 0), (0.012, 0, 0)], r * 1.12, "red", 10)


def stud(b, x, y, z, r=0.016, metal="iron", way="z"):
    spin = turn(x=math.pi / 2) if way == "z" else None
    b.lathe(x, y, z, [(r, 0), (r * 0.9, r * 0.35), (r * 0.5, r * 0.68), (0.001, r * 0.78)], metal, 8, spin=spin, sharp=80)


def barrel(b, x, y, z, r=0.36, h=0.94, wood="oak", spin=0.0):
    staves = 16
    swell = lambda t: r * (0.86 + 0.14 * np.sin(np.pi * np.clip(t, 0, 1)))
    with b.at(x, y, z, spin=turn(y=spin)):
        for i in range(staves):
            a = tau * i / staves
            wide = tau * r / staves * 1.0

            def bend(p, a=a):
                t = p[:, 1] / h + 0.5
                rad = swell(t) + p[:, 2]
                th = a + p[:, 0] / r
                return np.stack([rad * np.sin(th), p[:, 1] + h / 2, rad * np.cos(th)], 1)

            b.block(0, 0, 0, wide, h, 0.045, wood, bevel=0.006, seg=0.16, bend=bend, tone=0.2, wear=0.002)
        for t in (0.07, 0.24, 0.76, 0.93):
            k = float(swell(t)) + 0.024
            b.lathe(0, h * t, 0, [(k, -0.026), (k + 0.007, -0.024), (k + 0.007, 0.024), (k, 0.026)], "iron", 24)
        for t, s in ((0.965, 1), (0.03, -1)):
            b.lathe(0, h * t, 0, [(float(swell(t)) * 0.99, 0), (0.001, 0.0)][:: s], wood, 20)


def curtain(b, x, y, z, w, h, material="red", folds=5, trim=True, tail=0.0, seed=0.0, depth=0.03, spin=None):
    """Hanging cloth. X and y are the middle of its top edge. Tail is the length of a
    point at the bottom."""

    def fall(u, v, off=0.0):
        s = u - 0.5
        drop = h + tail * (1 - np.abs(s) * 2)
        wave = np.sin(u * tau * folds + seed) + 0.4 * np.sin(u * tau * folds * 2.1 + seed * 2)
        swing = depth * wave * (0.45 + 0.55 * v) + 0.012 * noise(np.stack([u * 3, v * 3, u * 0 + seed], -1))
        return s * w * (1 - 0.03 * np.sin(v * math.pi)), -v * drop, swing + off

    shade = lambda u, v: 1 + 0.32 * np.sin(u * tau * folds + seed) - 0.16 * v
    with b.at(x, y, z, spin=spin):
        b.sheet(fall, folds * 8, 10, material, (w, h), shade)
        if trim:
            for u0, u1 in ((0.0, 0.055), (0.945, 1.0)):
                b.sheet(lambda u, v: fall(u0 + (u1 - u0) * u, v, 0.006), 2, 10, "gilt", (0.06, h), lambda u, v: shade(u0 + (u1 - u0) * u, v))
            edge = 0.07 / h

            def hem(u, v):
                return fall(u, 1 - edge + edge * v, 0.006)

            b.sheet(hem, folds * 8, 1, "gilt", (w, 0.07), lambda u, v: shade(u, v))
    return fall


def emblem(b, x, y, z, r, metal="gold", rays=12, forge=True, spin=None):
    """The hammer and sun of the exchange, as worked metal."""
    with b.at(x, y, z, spin=spin):
        b.lathe(0, 0, 0, [(r * 0.36, 0), (r * 0.42, 0.012), (r * 0.36, 0.022), (r * 0.3, 0.014), (0.001, 0.02)], metal, 24, spin=turn(x=math.pi / 2))
        for i in range(rays):
            a = tau * i / rays
            long = r if i % 2 == 0 else r * 0.78
            p, q = r * 0.5, long
            b.beam((p * math.sin(a), p * math.cos(a), 0.008), (q * math.sin(a), q * math.cos(a), 0.008), r * 0.12, 0.014, metal, bevel=0.004, bend=lambda t, l=q - p: t * np.stack([1 - (t[:, 1] / l + 0.5) * 0.8, np.ones(len(t)), np.ones(len(t))], 1), tone=0.06)


def post(b, x, z, h, w=0.24, base=0.0, wood="oak"):
    """A timber with a plinth, chamfered shaft, necking and capital."""
    b.block(x, base + 0.09, z, w * 1.5, 0.18, w * 1.5, wood, bevel=0.02)
    b.block(x, base + 0.21, z, w * 1.28, 0.07, w * 1.28, "honey", bevel=0.024)
    b.block(x, base + h / 2, z, w, h - 0.3, w, wood, bevel=w * 0.16, seg=0.5, wear=0.004, edge=0.12)
    b.block(x, base + h - 0.3, z, w * 1.22, 0.05, w * 1.22, "honey", bevel=0.018)
    b.block(x, base + h - 0.14, z, w * 1.3, 0.2, w * 1.3, wood, bevel=0.03)
    b.block(x, base + h - 0.03, z, w * 1.56, 0.06, w * 1.56, "honey", bevel=0.02)


def masonry(b, x0, x1, y0, y1, z, depth, stones, holes=(), low=0.32, high=0.46, wear=0.01, spin=None, wide=(0.5, 0.95)):
    """Coursed stone. A hole takes the bottom and top of a course and returns the span
    of x that it needs, or None."""
    y = y0
    while y < y1 - 0.02:
        h = min(float(rng.uniform(low, high)), y1 - y)
        if y1 - y - h < 0.12:
            h = y1 - y
        spans = [(x0, x1)]
        for hole in holes:
            cut = hole(y, y + h)
            if cut:
                spans = [s for a, c in spans for s in ((a, min(c, cut[0])), (max(a, cut[1]), c)) if s[1] - s[0] > 0.03]
        for a, c in spans:
            x = a
            while x < c - 0.01:
                w = float(rng.uniform(*wide))
                if c - x - w < 0.22:
                    w = c - x
                with b.at(spin=spin) if spin is not None else b.at():
                    b.block(x + w / 2, y + h / 2, z + rng.uniform(-0.012, 0.012), w - 0.012, h - 0.012, depth, str(rng.choice(stones)), bevel=0.02, wear=wear, seg=0.5, tone=0.16)
                x += w
        y += h


def round_hole(x, y, r):
    def cut(low, high):
        near = max(0, low - y, y - high)
        if near >= r:
            return None
        w = math.sqrt(r * r - near * near)
        return x - w, x + w

    return cut


def arch_hole(x, sill, spring, r):
    def cut(low, high):
        if high <= sill or low >= spring + r:
            return None
        w = r if low <= spring else math.sqrt(max(0, r * r - (low - spring) ** 2))
        return x - w, x + w

    return cut


def pane(b, x, y, z, r, low, material, n=20, spin=None):
    """An arched sheet of leaded glass. The game draws the leads from its coordinates."""
    edge = [(-r, low), (r, low)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, math.pi, n)]
    with b.at(x, y, z, spin=spin):
        pts = [(0, 0, 0)] + [(px, py, 0) for px, py in edge]
        uv = [(px + 2, py + 4) for px, py, _ in pts]
        quads = [(0, i, i + 1, i + 1) for i in range(1, len(edge))] + [(0, len(edge), 1, 1)]
        b.add(pts, [(0, 0, 1)] * len(pts), uv, quads, material)


def lancet(b, x, y, z, r, tall, stones="stone", glass="daylight", spin=None):
    """A round-headed window: splayed stone, a sill, a mullion and iron bars. Y is the
    sill and tall the height from there to the spring of the arch."""
    with b.at(x, y, z, spin=spin):
        k = 0
        for s in (-1, 1):
            h = 0
            while h < tall - 0.01:
                step = min(tall - h, 0.36)
                b.block(s * (r + (0.12 if k % 2 else 0.15)), h + step / 2, 0, 0.24 if k % 2 else 0.3, step - 0.008, 0.42, stones, bevel=0.02, wear=0.006, seg=0.6)
                h += step
                k += 1
        b.arch(0, tall, 0, r, 0.27, 0.42, stones, n=11, key=0.06, keystone="pale")
        b.block(0, -0.06, 0.06, 2 * r + 0.75, 0.13, 0.58, "pale", bevel=0.025, wear=0.006)
        b.hoop(0, tall, -0.06, r - 0.055, [(0, -0.03), (0.06, -0.05), (0.06, 0.05), (0, 0.03)], "iron", 20)
        for s in (-1, 1):
            b.block(s * (r - 0.03), tall / 2, -0.06, 0.055, tall, 0.07, "iron", bevel=0.01)
        b.block(0, (tall + r) / 2, -0.05, 0.06, tall + r, 0.08, "iron", bevel=0.014)
        for h in np.arange(0.35, tall + 0.1, 0.62):
            b.block(0, h, -0.045, 2 * r, 0.035, 0.05, "iron", bevel=0.008)
        pane(b, 0, tall, -0.09, r, -tall, glass)


def standard(b, x, y, z, w=1.15, h=2.2, material="red", seed=0.0, spin=None, rod=True):
    """A guild banner on its pole. Y is the pole."""
    with b.at(x, y, z, spin=spin):
        if rod:
            b.tube([(-w * 0.6, 0, 0), (w * 0.6, 0, 0)], 0.024, "honey", 9)
            for k in (-1, 1):
                b.lathe(k * w * 0.6, 0, 0, [(0.026, 0), (0.04, 0.01), (0.03, 0.03), (0.045, 0.05), (0.03, 0.085), (0.001, 0.1)], "brass", 12, spin=turn(z=-k * math.pi / 2))
                b.tube([(k * w * 0.5, 0.02, 0), (0, 0.22, -0.02)], 0.007, "gilt", 5)
        for i in range(7):
            u = (i - 3) / 3 * w * 0.44
            b.tube([(u + 0.0, 0.03 * -math.cos(t) - 0.004, 0.032 * math.sin(t)) for t in np.linspace(0, tau, 9)], 0.012, "gilt", 5, closed=True)
        curtain(b, 0, -0.03, 0, w, h - 0.35, material, folds=3, tail=0.36, seed=seed, depth=0.026)
        emblem(b, 0, -h * 0.42, 0.05, w * 0.27, "gilt", rays=12)
        # A hammer under the sun.
        b.block(0, -h * 0.42 - w * 0.5, 0.048, 0.035, w * 0.36, 0.012, "gilt", bevel=0.004)
        b.block(0, -h * 0.42 - w * 0.36, 0.05, w * 0.24, w * 0.1, 0.016, "gilt", bevel=0.005)


def rug(b, x, y, z, r, field="wine", inner="red"):
    """A round woven rug with a sun in the middle."""
    lift = [0.0]

    def ring(r0, r1, material, waves=0.0, count=0):
        lift[0] += 0.0012
        k = lift[0]
        f = lambda u, v: ((r0 + (r1 - r0) * v) * np.cos(u * tau), k + 0 * u, (r0 + (r1 - r0) * v) * np.sin(u * tau))
        b.sheet(f, 56, max(1, round((r1 - r0) / 0.3)), material, (1, 1), lambda u, v: 1 + 0.07 * np.sin(u * 60 + v * 5))
        # The weave runs straight across the whole rug.
        p, n, _, *more = b.parts[-1]
        weave = p[:, [0, 2]] * 2.2
        b.parts[-1] = (p, n, (weave - np.floor(weave.min(0))) / 16, *more)

    with b.at(x, y, z):
        lift[0] = 0.011
        ring(0.0, r, field)
        ring(r * 0.93, r * 0.965, "gilt")
        ring(r * 0.0, r * 0.8, inner)
        ring(r * 0.785, r * 0.81, "gilt")
        ring(0.0, r * 0.35, field)
        ring(r * 0.335, r * 0.36, "gilt")
        k = lift[0] + 0.0012
        for i in range(24):
            a = tau * i / 24
            tip = r * (0.72 if i % 2 else 0.6)
            p = [(q * math.cos(a + d), k, q * math.sin(a + d)) for q, d in ((r * 0.35, -0.085), (r * 0.35, 0.085), (tip, 0.0))]
            b.add(p, [(0, 1, 0)] * 3, [(0, 0), (0.3, 0), (0.15, 1)], [(0, 1, 2, 2)], "gilt", rng.uniform(0.8, 1.1))
            c = (math.cos(a) * r * 0.87, math.sin(a) * r * 0.87)
            s = r * 0.035
            d = [(c[0] + s * math.cos(a + t), k, c[1] + s * math.sin(a + t)) for t in (0, tau / 4, tau / 2, 3 * tau / 4)]
            b.add(d, [(0, 1, 0)] * 4, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [(0, 1, 2, 3)], "gilt")
        for i in range(8):
            a = tau * i / 8
            p = [(q * math.cos(a + t), k, q * math.sin(a + t)) for q, t in ((r * 0.06, -0.8), (r * 0.06, 0.8), (r * 0.27, 0.0))]
            b.add(p, [(0, 1, 0)] * 3, [(0, 0), (0.2, 0), (0.1, 0.6)], [(0, 1, 2, 2)], "gilt")


def brazier(b, x, z, size=1.0):
    """An iron fire bowl on three legs."""
    with b.at(x, 0, z, scale=size):
        b.lathe(0, 0, 0, [(0.001, 0.62), (0.06, 0.62), (0.16, 0.66), (0.25, 0.74), (0.29, 0.83), (0.31, 0.87), (0.33, 0.875), (0.33, 0.9), (0.3, 0.9), (0.27, 0.84), (0.001, 0.8)], "iron", 22)
        for y in (0.79,):
            b.lathe(0, y, 0, [(0.277, -0.012), (0.292, -0.008), (0.292, 0.008), (0.28, 0.012)], "brass", 22)
        for i in range(3):
            a = tau * i / 3 + 0.5
            c, s = math.cos(a), math.sin(a)
            b.tube([(0.27 * c, 0.86, 0.27 * s), (0.2 * c, 0.58, 0.2 * s), (0.13 * c, 0.36, 0.13 * s), (0.22 * c, 0.12, 0.22 * s), (0.31 * c, 0.015, 0.31 * s)], [0.02, 0.022, 0.018, 0.02, 0.028], "iron", 7, smooth=3)
        b.tube([(0.13 * math.cos(t), 0.36, 0.13 * math.sin(t)) for t in np.linspace(0, tau, 17)], 0.012, "brass", 6, closed=True)
        for i in range(14):
            a, r = rng.uniform(0, tau), 0.24 * math.sqrt(rng.uniform(0, 1))
            b.rock(r * math.cos(a), 0.87, r * math.sin(a), 0.11, 0.08, 0.1, "ember" if i % 3 else "soot", detail=2, cuts=3)
        for i in range(3):
            a = tau * i / 3
            mark("fire", 0.08 * math.cos(a), 1.02 + 0.05 * (i == 0), 0.08 * math.sin(a), size=(2.3 if i else 2.8) * size)


MATERIALS.update(
    {
        "daylight": ("none", "0c0d12", 0.15, 0, {"glow": 1.0, "shine": "86b4ea", "pane": 1}),
        "dusk": ("none", "0c0d12", 0.15, 0, {"glow": 0.8, "shine": "6f9fdc", "pane": 1}),
        "stained": ("none", "0c0d12", 0.15, 0, {"glow": 0.62, "shine": "4f9dff", "pane": 2, "tinted": 0}),
        "stained2": ("none", "0c0d12", 0.15, 0, {"glow": 0.6, "shine": "2446b8", "pane": 2, "tinted": 1}),
        "stained3": ("none", "0c0d12", 0.15, 0, {"glow": 1.0, "shine": "ffd08a", "pane": 2, "tinted": 2}),
    }
)
