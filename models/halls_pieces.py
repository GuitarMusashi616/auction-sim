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
