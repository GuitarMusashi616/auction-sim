"""What the pictures of spells and talents show. Everything is a thing one could hold or
stand next to. Items face -Y with +Z up and are scaled to fill the frame."""

import math, random
import numpy as np
from mathutils import Vector
from gear_kit import *
from gear_weapons import WEAPONS, ash, brass, bright, bronze, dark, emberglow, golden, hide, ice, iron, ivory, steel, walnut
from gear_worn import CHESTS, WORN, cloth, silk
from icons_goods import SINGLES, bowl, broth, chunks, cork, food, leaf, scatter, stone_

import bpy

# Helpers -----------------------------------------------------------------
gore = lambda: mat("wet", "9c1818", shade="3a0406", light="f07a5c")
moss = lambda: mat("cloth", "5f8f35", shade="1f3d14", light="b9d86a")
water = lambda: mat("wet", "3f9fc8", shade="12405f", light="e8fbff", glow="2a7fa8", power=0.35)
venom = lambda: mat("wet", "7fb52c", shade="2c4a08", light="e6ff9a", glow="5f9a14", power=0.5)
sun = lambda power=2.0: mat("gold", "ffd06a", light="fff4c8", glow="ffb03a", power=power)
rock = lambda c="77727a", **k: mat("stone", c, **k)
char = lambda: mat("stone", "2b2422", light="6f625c")
rope = lambda: cloth("b89a63", "twill", 0.012)
smoke = lambda c="8a8d94": mat("cloth", c, shade="34363d", light="d9dce2")


def held(parts, roll=0, at=(0, 0, 0), size=1.0, turned=-75, lean=0):
    """A weapon with its flat to the viewer, rolled in the picture plane."""
    move(parts, turn=(0, 0, turned))
    return move(parts, at, (lean, roll, 0), size)


def card(shape, thick, m, at=(0, 0, 0), turn=(0, 0, 0), **k):
    """A cut sheet from (x, z) points, facing the viewer."""
    got = move(plate([(-x, z) for x, z in shape], thick, m, **k), turn=(0, 0, 90))
    return move(got, at, turn)


def disc(r, count=36, squash=1.0):
    return [(r * math.cos(a), r * squash * math.sin(a)) for a in np.linspace(0, TAU, count, endpoint=False)]


def loop(r, thick, m, at=(0, 0, 0), turn=(0, 0, 0), count=40, seg=10, squash=1.0):
    got = tube([(x, 0, z) for x, z in disc(r, count, squash)], [thick], m, seg, closed=True, smooth=False)
    return move(got, at, turn)


def drop(r, m, at=(0, 0, 0), turn=(0, 0, 0), long=2.6):
    got = lathe([(0.001, -r), (r * 0.6, -r * 0.8), (r, -r * 0.1), (r * 0.82, r * 0.6), (r * 0.35, r * (long - 1.1)), (0.002, r * (long - 0.4))], m, 20, smooth=22, sharp=80)
    return move(got, at, turn)


def tongue(points, r, m):
    """A lick of flame or a wisp along a line."""
    return tube(points, [r * 0.3, r, r * 0.8, r * 0.35, 0.002], m, 14, steps=26, sharp=80)


def blaze(size=1.0, at=(0, 0, 0), seed=1, power=2.4):
    """A small fire: hot tongues in front of darker ones."""
    rng = random.Random(seed)
    red, orange, core = (mat("stone", c, glow=g, power=p * power) for c, g, p in (("c23a10", "d83208", 0.7), ("ff7a1f", "ff6a10", 1.0), ("ffd070", "ffb840", 1.5)))
    out = []
    for i, (m, tall, wide, y) in enumerate([(red, 0.62, 0.1, 0.06), (red, 0.5, 0.09, 0.05), (red, 0.44, 0.08, 0.05), (orange, 0.5, 0.085, 0.0), (orange, 0.38, 0.07, 0.0), (orange, 0.34, 0.065, 0.0), (core, 0.3, 0.06, -0.06), (core, 0.2, 0.045, -0.06)]):
        x = (0, -0.13, 0.14, 0.03, -0.09, 0.1, -0.01, 0.06)[i]
        s = rng.choice((-1, 1)) * 0.05
        out += tongue([(x * 0.6, y, -0.04), (x, y, tall * 0.25), (x + s, y, tall * 0.6), (x * 0.8 - s * 0.6, y, tall)], wide, m)
    return move(out, at, size=size)


def arrow(m_head=None, head="leaf", long=0.9, tones=("c9b79a", "8c2f22"), r=0.012):
    """Points up. The nock is at the bottom."""
    m_head = m_head or steel()
    out = tube([(0, 0, -long / 2), (0, 0, long / 2)], [r], ash(), 10, steps=8)
    z = long / 2
    if head == "leaf":
        out += card([(0.0, 0.17), (0.035, 0.07), (0.028, 0.015), (0, 0), (-0.028, 0.015), (-0.035, 0.07)], 0.012, m_head, (0, 0, z - 0.02), dome=0.008, bevel=0.003)
    if head == "barb":
        half = [(0.0, 0.2), (0.03, 0.11), (0.075, -0.03), (0.04, 0.012), (0.02, 0.03)]
        out += card(half + [(-x, y) for x, y in reversed(half[1:])], 0.014, m_head, (0, 0, z - 0.02), dome=0.01, bevel=0.003)
        for k in (-1, 1):
            out += tube([(k * 0.01, 0, z - 0.08), (k * 0.045, 0, z - 0.13)], [0.007, 0.001], m_head, 6)
    out += lathe([(r * 1.3, z - 0.05), (r * 1.5, z - 0.03), (r * 1.4, z + 0.03), (r * 0.6, z + 0.05)], bronze(), 12)
    for i, a in enumerate((0, 120, 240)):
        vane = card([(0.008, 0.0), (0.055, -0.035), (0.055, 0.12), (0.008, 0.2)], 0.004, cloth(tones[i % 2], "twill", 0.007), bevel=0.001)
        out += move(vane, (0, 0, -long / 2 + 0.03), (0, 0, a + 20))
    return out + lathe([(r * 1.2, -long / 2 - 0.01), (r * 1.35, -long / 2 + 0.02), (r, -long / 2 + 0.03)], ivory(), 10)


def tome(cover, w=0.5, h=0.62, d=0.15, trim=None, clasp=True):
    """A closed book standing up, its cover to the viewer."""
    trim = trim or brass()
    out = card([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.03, cover, (0, -d / 2, 0), bevel=0.008)
    out += card([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.03, cover, (0, d / 2, 0), bevel=0.008)
    out += card([(-w / 2 + 0.02, -h / 2 + 0.02), (w / 2 - 0.02, -h / 2 + 0.02), (w / 2 - 0.02, h / 2 - 0.02), (-w / 2 + 0.02, h / 2 - 0.02)], d - 0.02, mat("cloth", "d9c79a", pattern="grain", size=0.006))
    out += tube([(-w / 2, 0, -h / 2), (-w / 2, 0, h / 2)], [(d / 2 + 0.01, 0.045)], cover, 14, side=(0, 1, 0))
    for z in (-0.2, 0.0, 0.2):
        out += tube([(-w / 2 - 0.004, 0, z - 0.012), (-w / 2 - 0.004, 0, z + 0.012)], [(d / 2 + 0.016, 0.052)], cover, 14, side=(0, 1, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            corner = [(0, 0), (0.12, 0), (0.1, 0.03), (0.03, 0.1), (0, 0.12)]
            out += card([(sx * (w / 2 + 0.006 - x), sz * (h / 2 + 0.006 - z)) for x, z in corner], 0.036, trim, (0, -d / 2 - 0.003, 0), bevel=0.005)
    if clasp:
        for z in (-0.13, 0.13):
            out += card([(0.12, z - 0.022), (w / 2 + 0.02, z - 0.022), (w / 2 + 0.02, z + 0.022), (0.12, z + 0.022), (0.09, z)], 0.02, trim, (0, -d / 2 - 0.018, 0), bevel=0.004)
    return out


def buckler(r, m, rim_=None, boss=None, planks=0):
    """A round shield that faces the viewer."""
    rim_, boss = rim_ or iron(), boss or iron()
    out = move(lathe([(r, -0.02), (r * 0.98, 0.01), (r * 0.6, 0.055), (0.001, 0.075)], m, 48, sharp=70), turn=(90, 0, 0))
    out += loop(r, 0.022, rim_)
    out += move(lathe([(r * 0.3, 0.05), (r * 0.29, 0.085), (r * 0.18, 0.14), (0.001, 0.16)], boss, 28, sharp=60), turn=(90, 0, 0))
    for i in range(10):
        a = TAU * i / 10
        out += rivet((math.cos(a) * r * 0.88, -0.03, math.sin(a) * r * 0.88), 0.016, boss, (0, -1, 0))
    for i in range(planks):
        x = r * (2 * (i + 1) / (planks + 1) - 1)
        z = math.sqrt(max(0, 1 - (x / r) ** 2)) * r * 0.94
        dip = lambda t: -0.013 - 0.062 * max(0, 1 - ((x / r) ** 2 + (t / r) ** 2)) ** 0.7
        out += tube([(x, dip(t), t) for t in np.linspace(-z, z, 9)], [0.0055], char(), 6)
    return out


def heater(m, trim, wide=0.5, tall=0.66, bulge=0.09):
    """A pointed shield that faces the viewer."""
    def edge(v):
        return wide / 2 * (1 if v < 0.42 else math.sqrt(max(0, 1 - ((v - 0.42) / 0.58) ** 1.9)))

    def place(u, v):
        x = (2 * u - 1) * max(0.004, edge(v))
        return (x, bulge * ((2 * x / wide) ** 2) - 0.02, tall * (0.5 - v))

    out = right_way(shell(place, 30, 30, 0.024, m, sharp=70, wide=wide, high=tall))
    line = [(place(0, v)) for v in np.linspace(0, 1, 22)] + [(place(1, v)) for v in np.linspace(1, 0, 22)[1:]]
    top = [place(u, 0) for u in np.linspace(1, 0, 14)[1:-1]]
    return out + tube(line + top, [0.02], trim, 10, closed=True, smooth=False), place


def sole(m, trim, high=0.3, fur=None):
    """A soft boot seen from the side, its toe to the left."""
    rings = []
    line = [(-0.34, -0.23, 0.03, 0.03), (-0.3, -0.2, 0.075, 0.07), (-0.2, -0.185, 0.09, 0.085), (-0.08, -0.15, 0.09, 0.12), (0.02, -0.08, 0.092, 0.15), (0.06, 0.02, 0.09, 0.115), (0.065, 0.14, 0.095, 0.11), (0.06, high, 0.11, 0.125)]
    for i, (x, z, deep, tall) in enumerate(line):
        t = min(1, i / 5) * math.pi / 2
        a = np.linspace(0, TAU, 28, endpoint=False)
        off = np.sin(a) * tall
        rings.append(np.stack([x - off * math.sin(t) * 1.0 * (1 if i > 2 else 0.4), np.cos(a) * deep, z + off * math.cos(t) + (0.0 if i < 5 else 0)], 1))
    out = right_way(refine(loft(rings, m, True, 80), 1))
    out += card([(-0.35, -0.235), (-0.33, -0.22), (0.1, -0.22), (0.12, -0.24), (0.1, -0.262), (-0.32, -0.262)], 0.12, trim, bevel=0.012)
    for z in (0.0, 0.1):
        out += tube([(0.063 + 0.108 * math.cos(a), 0.093 * math.sin(a), z + 0.02 * math.cos(a)) for a in np.linspace(0, TAU, 26, endpoint=False)], [(0.009, 0.013)], trim, 8, closed=True, smooth=False)
    if fur:
        for i in range(34):
            a = TAU * i / 34
            p = (0.06 + 0.115 * math.cos(a), 0.105 * math.sin(a), high)
            out += tube([p, (p[0] * 1.12, p[1] * 1.3, high + 0.02), (p[0] * 1.2 + 0.01, p[1] * 1.5, high - 0.05)], [0.016, 0.014, 0.002], fur, 6)
    return out


def wick(tall=0.34, r=0.075, lit=True, m=None):
    m = m or mat("wet", "e6d3a6", shade="9a7a48", light="fffbe8")
    out = lathe([(r * 1.1, -tall / 2), (r, -tall / 2 + 0.03), (r, tall / 2 - 0.02), (r * 1.06, tall / 2), (r * 0.7, tall / 2 - 0.025), (0.001, tall / 2 - 0.03)], m, 30, sharp=60)
    for i, (a, d) in enumerate(((3.6, 0.15), (4.4, 0.22), (5.3, 0.11), (5.9, 0.17))):
        p = (math.cos(a) * r, math.sin(a) * r)
        out += tube([(p[0] * 0.95, p[1] * 0.95, tall / 2), (p[0] * 1.06, p[1] * 1.06, tall / 2 - d * 0.5), (p[0] * 1.06, p[1] * 1.06, tall / 2 - d)], [0.012, 0.012, 0.019], m, 8)
    out += tube([(0, 0, tall / 2 - 0.04), (0.004, 0, tall / 2 + 0.02), (0.012, 0, tall / 2 + 0.045)], [0.007], char(), 6)
    if lit:
        out += drop(0.045, mat("stone", "ffca66", glow="ffb43c", power=5), (0.01, 0, tall / 2 + 0.085), long=3.2)
        out += drop(0.026, mat("stone", "fff2c8", glow="ffe6a0", power=7), (0.01, -0.03, tall / 2 + 0.075), long=2.8)
    return out


def glow_orb(r, color, core, power=2.0, at=(0, 0, 0)):
    return ball(r, mat("gem", color, light=core, glow=color, power=power), at, 32)


def spark(at, r, m, points=4, turn=0):
    shape = []
    for i in range(points * 2):
        a = TAU * i / (points * 2) + math.radians(turn)
        q = r if i % 2 == 0 else r * 0.26
        shape.append((q * math.sin(a), q * math.cos(a)))
    return card(shape, 0.012, m, at, dome=0.012, bevel=0.002)


def pages(w=0.36, h=0.46):
    """An open book lying toward the viewer."""
    leafs = mat("cloth", "e4d3a8", shade="8a6f42", light="fff6dc")
    ink = mat("cloth", "3a2a20")
    out = []
    for k in (-1, 1):
        arch = lambda u: 0.05 * math.sin(math.pi * min(1, u * 1.1 + 0.08)) ** 0.8
        out += right_way(shell(lambda u, v: (k * (0.004 + w * u), -arch(u) - 0.02, h * (0.5 - v)), 18, 4, 0.03, leafs, sharp=80))
        for i in range(9):
            z = h * (0.38 - i * 0.092)
            end = 0.88 if i % 4 != 3 else 0.55
            out += tube([(k * (0.004 + w * u), -arch(u) - 0.023, z) for u in np.linspace(0.12, end, 8)], [0.0052], ink, 5, smooth=False)
    out += card([(-w - 0.03, -h / 2 - 0.025), (w + 0.03, -h / 2 - 0.025), (w + 0.03, h / 2 + 0.025), (-w - 0.03, h / 2 + 0.025)], 0.03, hide("5a2620"), (0, 0.035, 0), bevel=0.008)
    return out


def jag(points, r, m):
    """A bolt of lightning along sharp points."""
    return tube(points, [r * 0.5, r, r * 0.8, 0.002], m, 5, steps=len(points), smooth=False, sharp=5)


# Orc warrior -------------------------------------------------------------
def jeer():
    line = [(-0.33, 0, 0.16), (-0.22, 0, -0.07), (0.0, 0, -0.16), (0.2, 0, -0.02), (0.27, 0, 0.2)]
    out = tube(line, [0.028, 0.045, 0.075, 0.11, 0.15], ivory(), 26, steps=50, rough=0.012)
    p = curve(line, 50)
    for i, m in ((3, brass()), (17, bronze()), (32, brass()), (48, golden())):
        way = p[min(i + 1, 49)] - p[i - 1]
        r = np.interp(i / 49, np.linspace(0, 1, 5), [0.028, 0.045, 0.075, 0.11, 0.15])
        ring = lathe([(r * 1.02, -0.022), (r * 1.1, -0.018), (r * 1.13, 0), (r * 1.1, 0.018), (r * 1.02, 0.022)], m, 26)
        for o in ring:
            o.data.transform(Vector(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
        out += move(ring, tuple(p[i]))
    mouth = ball(0.142, char(), (0.285, 0, 0.21), 24, (1, 1, 0.12))
    out += move(mouth, turn=(0, 0, 0))
    return out + tube([(-0.2, -0.03, -0.09), (-0.12, -0.06, 0.14), (0.05, -0.05, 0.22), (0.2, -0.08, 0.02)], [0.011], hide("6b2f22"), 8)


def gash():
    out = held(WEAPONS["axe"](1), 42, (-0.22, 0, -0.26), 1.0)
    pts = np.vstack([np.array([v.co for v in o.data.vertices]) for o in out])
    # Blood runs along the edge and falls from its lowest corner.
    head = pts[pts[:, 2] > pts[:, 2].max() - 0.42]
    left = head[np.argmin(head[:, 0])]
    for i, (x, z, r) in enumerate(((0.0, -0.07, 0.03), (0.035, -0.22, 0.036), (0.07, 0.0, 0.022), (-0.06, -0.16, 0.022))):
        out += drop(r, gore(), (left[0] + x - 0.04, left[1] - 0.05, left[2] + z - 0.06), long=3.2)
    return out + move(lathe([(0.001, 0.012), (0.09, 0.008), (0.12, -0.01), (0.001, -0.012)], gore(), 28), (left[0] - 0.02, -0.05, left[2] - 0.5), (0, 0, 0), (1, 0.6, 1))


def brace():
    out, place = heater(mat("steel", "7f8894", light="dfe8ee"), iron(), 0.56, 0.7, 0.1)
    out += tube([(0, -0.035, 0.32), (0, -0.045, 0), (0, -0.03, -0.31)], [(0.035, 0.02)], iron(), 10)
    out += tube([(-0.26, 0.06, 0.08), (0, -0.05, 0.08), (0.26, 0.06, 0.08)], [(0.02, 0.035)], iron(), 10, side=(0, 1, 0))
    for x, z in ((-0.17, 0.24), (0.17, 0.24), (-0.17, -0.06), (0.17, -0.06), (0, 0.08)):
        out += rivet((x, 0.1 * (2 * x / 0.56) ** 2 - 0.045 - (0.03 if not x else 0), z), 0.025, bronze(), (0, -1, 0))
    return out


def hobble():
    out = []
    for x, a in ((-0.2, 20), (0.2, -25)):
        out += move(lathe([(0.13, -0.05), (0.155, -0.045), (0.155, 0.045), (0.13, 0.05), (0.118, 0.03), (0.118, -0.03)], iron(), 30), (x, 0, -0.12), (62, 0, a))
        out += move(card([(-0.03, -0.06), (0.03, -0.06), (0.03, 0.06), (-0.03, 0.06)], 0.05, dark(), bevel=0.008), (x, -0.15, -0.16), (0, 0, 0))
    out += chain([(-0.17, -0.02, 0.03), (-0.1, 0, 0.2), (0.0, 0, 0.27), (0.1, 0, 0.2), (0.17, -0.02, 0.03)], 0.014, steel(), 0.062)
    return out


def knock():
    out = WORN["helm"](1)
    pts = np.vstack([np.array([v.co for v in o.data.vertices]) for o in out])
    mid, span = (pts.min(0) + pts.max(0)) / 2, np.ptp(pts, axis=0).max()
    move(out, tuple(-mid / span * 0.62), (0, 0, 0), 0.62 / span)
    move(out, (-0.03, 0, -0.08), (0, 14, -30))
    out += held(WEAPONS["mace"](1), -118, (0.44, -0.1, 0.02), 0.62)
    for x, z, r, a in ((0.02, 0.33, 0.12, 10), (-0.16, 0.3, 0.07, 30), (0.2, 0.36, 0.06, 0)):
        out += spark((x, -0.16, z), r, sun(3), 5, a)
    return out


def warcry():
    out = lathe([(0.27, -0.15), (0.285, -0.1), (0.25, 0.02), (0.285, 0.13), (0.27, 0.17)], mat("wood", "7a2f22", light="d8794a"), 40, smooth=20)
    skin = mat("leather", "d9bd8c", shade="8a6238", light="fff0cf")
    out += lathe([(0.285, 0.13), (0.29, 0.17), (0.27, 0.19), (0.001, 0.182)], skin, 40, sharp=60)
    for i in range(12):
        a, b = TAU * i / 12, TAU * (i + 0.5) / 12
        for c in (a, a + TAU / 12):
            out += tube([(math.cos(b) * 0.296, math.sin(b) * 0.296, 0.12), (math.cos((b + c) / 2) * 0.275, math.sin((b + c) / 2) * 0.275, 0.0), (math.cos(c) * 0.296, math.sin(c) * 0.296, -0.11)], [0.008], rope(), 6)
    for z in (0.13, -0.12):
        out += tube([(math.cos(a) * 0.294, math.sin(a) * 0.294, z) for a in np.linspace(0, TAU, 40, endpoint=False)], [0.015], hide("4a2a1b"), 8, closed=True, smooth=False)
    for k in (-1, 1):
        out += tube([(k * 0.36, -0.2, 0.42), (k * 0.03, -0.06, 0.23)], [0.016, 0.019], ash(), 10) + ball(0.045, hide("8a5a38"), (k * 0.03, -0.06, 0.235), 16)
    return out


def finish():
    out = held(WEAPONS["sword"](2), 188, (0, -0.02, 0.4), 0.8)
    block = stone_((0, 0.03, -0.36), 0.32, rock("6f6a70", light="c9c2bc"), 5, (1.15, 0.9, 0.55))
    crack = [x for a in (-1, 1) for x in tube([(0.0, -0.2, -0.22), (a * 0.09, -0.27, -0.3), (a * 0.07, -0.29, -0.38), (a * 0.16, -0.27, -0.45)], [0.011, 0.009, 0.007, 0.002], char(), 6, smooth=False)]
    chips = [x for i in range(7) for x in stone_((0.33 * math.sin(i * 2.1), -0.2, -0.2 + 0.05 * (i % 3)), 0.035, rock("8a858a"), i + 3)]
    return out + block + crack + chips


def hide_talent():
    out = []
    tones = (("6b4a30", "c99a6a"), ("7d5534", "dcae7c"), ("93643c", "ecc08c"))
    for i, (c, l) in enumerate(tones):
        w, h = 0.36 - i * 0.055, 0.3 - i * 0.03
        shape = curve([(-w, -h), (-w * 0.55, -h * 1.08), (0, -h * 0.97), (w * 0.6, -h * 1.09), (w, -h), (w * 1.03, 0), (w, h), (w * 0.4, h * 1.05), (0, h * 0.98), (-w * 0.5, h * 1.06), (-w, h), (-w * 1.04, 0)], 70, True)
        out += card(shape, 0.05, mat("leather", c, light=l), (0.03 * i - 0.03, -0.055 * i, 0.03 * i - 0.03), (0, i * 5 - 5, 0), bevel=0.016)
    for i in range(5):
        for j in range(4):
            out += rivet((-0.18 + i * 0.1 + 0.02 * j, -0.145, -0.14 + j * 0.11), 0.019, iron(), (0, -1, 0))
    return out


def fist():
    """A clenched mitten of plates."""
    m, back = steel(), mat("leather", "4a2f20")
    out = []
    for i in range(4):
        x = -0.165 + i * 0.105
        z = 0.03 * math.sin((i + 0.6) * 0.9)
        out += tube([(x, 0.06, 0.13 + z), (x, -0.1, 0.17 + z), (x, -0.19, 0.08 + z), (x, -0.17, -0.06 + z), (x, -0.04, -0.09 + z)], [(0.05, 0.05), (0.058, 0.058), (0.056, 0.056), (0.053, 0.053), (0.045, 0.045)], back, 14)
        out += move(ball(0.064, m, (0, 0, 0), 16, (0.86, 0.75, 1)), (x, -0.13, 0.165 + z))
        out += move(ball(0.06, m, (0, 0, 0), 16, (0.88, 0.6, 1.15)), (x, -0.205, 0.03 + z))
        out += rivet((x, -0.185, 0.2 + z), 0.026, golden(), (0, -0.8, 0.6), 1.2)
    out += tube([(-0.2, 0.0, -0.1), (-0.13, -0.18, -0.13), (0.03, -0.235, -0.09)], [(0.062, 0.06), (0.064, 0.06), (0.045, 0.042)], back, 14)
    out += tube([(-0.17, -0.12, -0.135), (-0.05, -0.23, -0.115)], [(0.06, 0.045), (0.05, 0.036)], m, 14)
    out += tube([(0, 0.05, 0.1), (0, 0.05, -0.12), (0, 0.05, -0.36)], [(0.225, 0.13), (0.19, 0.12), (0.25, 0.16)], m, 28, sharp=60)
    for z, w in ((-0.2, 0.205), (-0.33, 0.25)):
        out += tube([(math.cos(a) * w, 0.05 + math.sin(a) * w * 0.64, z) for a in np.linspace(0, TAU, 34, endpoint=False)], [0.014], golden(), 8, closed=True, smooth=False)
    return out


def voice():
    out = move(lathe([(0.03, -0.42), (0.045, -0.4), (0.032, -0.36), (0.04, -0.2), (0.07, 0.0), (0.13, 0.17), (0.25, 0.3), (0.262, 0.31), (0.24, 0.315), (0.11, 0.18), (0.05, 0.05), (0.001, 0.04)], brass(), 44, smooth=60, sharp=70), turn=(38, 52, 0))
    rings = [move(lathe([(r * 0.98, -0.014), (r * 1.12, -0.01), (r * 1.12, 0.01), (r * 0.98, 0.014)], golden(), 30), (0, 0, z)) for z, r in ((-0.3, 0.036), (-0.1, 0.055), (0.08, 0.092))]
    for r in rings:
        out += move(r, turn=(38, 52, 0))
    return out


def boil():
    out = lathe([(0.001, -0.26), (0.16, -0.25), (0.27, -0.13), (0.29, 0.0), (0.25, 0.1), (0.235, 0.13), (0.275, 0.16), (0.275, 0.18), (0.235, 0.17), (0.22, 0.12)], iron(), 44, smooth=40, sharp=60)
    out += broth("b5281a", "ff9a6a", 0.235, 0.12, glow="d83a14", power=0.8)
    for x, y, rng in scatter(11, 0.18, 4):
        out += ball(0.02 + 0.03 * rng.random(), mat("wet", "c8331c", light="ffc09a", glow="e0401a", power=0.9), (x, y, 0.13), 14, (1, 1, 0.75))
    for k in (-1, 1):
        out += loop(0.06, 0.013, iron(), (k * 0.3, 0, 0.08), (0, 0, 60))
    for i in range(3):
        x = -0.13 + i * 0.13
        out += tongue([(x, 0, 0.18), (x + 0.05, 0, 0.27), (x - 0.03, 0, 0.36), (x + 0.03, 0, 0.45)], 0.025, smoke("c99a90"))
    return out + blaze(0.42, (0, -0.02, -0.42), 3)


def scars():
    out = CHESTS["plate"](1)
    pts = np.vstack([np.array([v.co for v in o.data.vertices]) for o in out])
    mid, span = (pts.min(0) + pts.max(0)) / 2, np.ptp(pts, axis=0).max()
    move(out, tuple(-mid / span * 0.8), (0, 0, 0), 0.8 / span)
    front = (pts.min(0)[1] - mid[1]) / span * 0.8
    for i in range(3):
        x = -0.1 + i * 0.09
        line = [(x + 0.09, front + 0.03, 0.2), (x, front - 0.004, 0.02), (x - 0.07, front + 0.035, -0.17)]
        out += tube(line, [(0.003, 0.004), (0.02, 0.014), (0.003, 0.004)], char(), 10)
        out += tube([(a + 0.017, b - 0.002, c) for a, b, c in line], [(0.002, 0.003), (0.007, 0.01), (0.002, 0.003)], bright(), 8)
    return out


def edge():
    teeth_f, teeth_b = [(0.12, -0.05)], [(0.12, 0.045), (0.5, 0.05), (0.8, 0.03), (0.95, -0.02)]
    body = blade([(0.12, -0.05), (0.5, -0.06), (0.8, -0.05), (0.95, -0.02)], teeth_b, 0.016, steel(), bright(), single=True, fuller=0.4)
    saw = [x for i in range(8) for x in plate([(-0.045, 0.2 + i * 0.08), (-0.115, 0.215 + i * 0.08), (-0.05, 0.275 + i * 0.08)], 0.012, bright(), 0.003)]
    guard = tube([(0, -0.1, 0.12), (0, 0, 0.1), (0, 0.1, 0.12)], [(0.02, 0.018)], dark(), 10)
    return held(body + saw + guard + grip(-0.1, 0.09, 0.024, hide("5a2620"), dark()), 42) + drop(0.028, gore(), (-0.16, -0.05, 0.05)) + drop(0.02, gore(), (-0.05, -0.05, -0.12))


def unbroken():
    out = buckler(0.36, mat("wood", "8a5a33", light="e0ac72"), iron(), dark(), 4)
    crack = [(-0.12, -0.03, 0.34), (-0.05, -0.065, 0.2), (-0.13, -0.075, 0.09), (-0.02, -0.17, -0.02), (-0.09, -0.08, -0.14), (0.03, -0.05, -0.32)]
    out += tube(crack, [0.014, 0.016, 0.012, 0.004], char(), 6, smooth=False, steps=6)
    for z, a in ((0.2, 12), (-0.17, -10)):
        band = tube([(-0.15, -0.055, 0), (0, -0.085, 0), (0.13, -0.06, 0)], [(0.012, 0.034)], steel(), 10, side=(0, 1, 0))
        for x in (-0.12, 0.1):
            band += rivet((x, -0.078, 0), 0.016, golden(), (0, -1, 0))
        out += move(band, (-0.05, 0, z), (0, a, 0))
    return out


def drill():
    wood = mat("wood", "a5743f", light="f0cf98")
    body = blade([(0.12, -0.045), (0.7, -0.045), (0.85, -0.03), (0.9, 0)], [(0.12, 0.045), (0.7, 0.045), (0.85, 0.03), (0.9, 0)], 0.026, wood, fuller=0.0)
    guard = tube([(0, -0.13, 0.11), (0, 0.13, 0.11)], [(0.03, 0.022)], wood, 10, power=4)
    sword = body + guard + grip(-0.12, 0.09, 0.026, rope()) + lathe([(0.03, -0.16), (0.038, -0.14), (0.028, -0.115)], wood, 14)
    for z in (0.35, 0.52, 0.66):
        sword += tube([(-0.02, -0.055, z), (-0.03, -0.01, z + 0.03)], [0.007, 0.002], walnut(), 6)
    twin = copy(sword)
    return held(sword, 45, (-0.3, 0.02, -0.3), 0.9) + held(twin, -45, (0.3, -0.08, -0.3), 0.9)


# Troll shaman ------------------------------------------------------------
def stream():
    clay = mat("stone", "a8623c", light="f0b888", shade="4a2010")
    jug = lathe([(0.001, -0.2), (0.12, -0.2), (0.2, -0.08), (0.21, 0.04), (0.13, 0.16), (0.09, 0.22), (0.12, 0.27), (0.1, 0.27), (0.07, 0.2)], clay, 40, smooth=40, sharp=60)
    for z, r in ((0.06, 0.212), (-0.05, 0.212), (0.13, 0.16)):
        jug += tube([(math.cos(a) * r, math.sin(a) * r, z + 0.012 * math.sin(a * 8)) for a in np.linspace(0, TAU, 60, endpoint=False)], [0.011], mat("stone", "3d6a78", light="a8d8e0"), 6, closed=True, smooth=False)
    jug += tube([(0.1, 0, 0.23), (0.26, 0, 0.2), (0.27, 0, 0.02), (0.19, 0, -0.05)], [0.022], clay, 10)
    move(jug, (0.12, 0, 0.18), (0, -112, 0))
    flow = tube([(-0.14, 0, 0.09), (-0.24, 0, 0.04), (-0.27, 0, -0.12), (-0.24, 0, -0.34)], [(0.06, 0.05), (0.05, 0.045), (0.042, 0.04), (0.06, 0.05)], water(), 18, twist=200, ridges=3)
    pool = lathe([(0.001, -0.34), (0.2, -0.345), (0.24, -0.37), (0.001, -0.38)], water(), 36, sharp=80)
    out = jug + flow + move(pool, (-0.18, 0, 0))
    for i in range(6):
        out += drop(0.018, water(), (-0.24 + 0.2 * math.cos(i * 1.1), -0.12, -0.27 + 0.05 * (i % 3)), long=2.2)
    return out + move(leaf(0.16, 0.05, moss()), (0.02, -0.14, -0.33), (60, 40, 0))


def lash():
    coil_ = [(0.32, 0, -0.32), (0.16, 0, -0.12), (0.2, -0.03, 0.14), (0.0, -0.05, 0.27), (-0.2, -0.03, 0.12), (-0.13, 0, -0.09), (0.03, 0.02, -0.03), (0.02, 0.0, 0.1), (-0.07, -0.02, 0.08)]
    line = curve(coil_, 60)
    cord = tube(line[9:], [0.034, 0.03, 0.024, 0.016, 0.004], mat("stone", "ff7a2a", shade="5a1406", light="ffd890", glow="ff5a12", power=2.2), 12, smooth=False, rough=0.25)
    handle = tube(line[:12], [0.038, 0.034, 0.036], hide("4a2618"), 14, smooth=False, ridges=5)
    out = cord + handle + ball(0.05, bronze(), tuple(line[0]), 16)
    for i in range(14, 58, 6):
        p = line[i]
        out += tongue([tuple(p), (p[0] + 0.015, p[1] - 0.02, p[2] + 0.05), (p[0] - 0.012, p[1] - 0.02, p[2] + 0.12)], 0.018, mat("stone", "ffb347", glow="ff8a20", power=3))
    return out


def bark():
    b_ = mat("wood", "5d4430", shade="22140c", light="b8906a")
    out = []
    for i in range(7):
        x = -0.27 + i * 0.09
        h = 0.34 - 0.035 * abs(i - 3) + 0.03 * (i % 2)
        got = tube([(x, 0.25 * x * x * 4 * 0.4, -h), (x + 0.012 * (-1) ** i, 0.4 * x * x - 0.03, 0), (x, 0.4 * x * x, h)], [(0.045, 0.03), (0.055, 0.05), (0.04, 0.03)], b_, 14, steps=26, power=2.6)
        out += crumple(got, 0.03, 14, i)
    for x, z, a in ((-0.17, 0.12, 20), (0.12, -0.1, -30), (0.03, 0.22, 60)):
        for k in range(4):
            out += move(leaf(0.13, 0.045, moss(), 0.4), (x, -0.06, z), (30, a + k * 70, 0))
    return out + move(ball(0.05, char(), squash=(1, 0.3, 1.4)), (0.02, -0.075, 0.03))


def rain():
    c = smoke("a9b0bd")
    out = []
    for x, z, r in ((-0.2, 0.15, 0.13), (-0.05, 0.24, 0.17), (0.13, 0.2, 0.15), (0.25, 0.12, 0.1), (0.03, 0.12, 0.16), (-0.12, 0.1, 0.13), (0.15, 0.09, 0.12)):
        out += ball(r, c, (x, 0.02 * (x > 0), z), 30, (1.05, 0.8, 0.85), rough=0.03, freq=9)
    warm = mat("wet", "8fcf6a", shade="2c5a24", light="f4ffd0", glow="7fbf4a", power=0.9)
    for i, (x, z) in enumerate(((-0.24, -0.1), (-0.1, -0.03), (0.05, -0.12), (0.19, -0.05), (-0.17, -0.3), (-0.01, -0.33), (0.13, -0.27), (0.27, -0.24))):
        out += drop(0.036, warm, (x, -0.04, z), (0, 8, 0), 3.2)
    return out


def hex_():
    sack = cloth("a88a5a", "weave", 0.014)
    body = tube([(0, 0, -0.16), (0, -0.01, 0.0), (0, 0, 0.13)], [(0.09, 0.06), (0.12, 0.08), (0.075, 0.055)], sack, 24)
    body += ball(0.115, sack, (0, -0.01, 0.23), 26, (1, 0.85, 1.05))
    for k in (-1, 1):
        body += tube([(k * 0.08, 0, 0.08), (k * 0.2, -0.02, 0.11), (k * 0.29, -0.02, 0.15)], [0.045, 0.04, 0.045], sack, 16)
        body += tube([(k * 0.05, 0, -0.13), (k * 0.09, -0.01, -0.25), (k * 0.11, -0.03, -0.36)], [0.05, 0.043, 0.05], sack, 16)
        for r in range(2):
            x, s = k * 0.043, 0.024 * (1 if r else -1)
            body += tube([(x - s, -0.112, 0.25 - 0.024), (x + s, -0.112, 0.25 + 0.024)], [0.0065], mat("cloth", "2a1614"), 6)
    body += tube([(-0.05, -0.1, 0.17), (0, -0.105, 0.16), (0.05, -0.1, 0.17)], [0.006], mat("cloth", "2a1614"), 6)
    for i in range(3):
        body += tube([(-0.018 + 0.045 * i, -0.105, 0.177), (-0.022 + 0.022 * i, -0.105, 0.15)], [0.005], mat("cloth", "2a1614"), 5)
    body += tube([(math.cos(a) * 0.09, math.sin(a) * 0.075, 0.12) for a in np.linspace(0, TAU, 24, endpoint=False)], [0.014], mat("cloth", "8c2f22"), 8, closed=True, smooth=False)
    for x, z, dx, dz, c in ((0.02, 0.03, 0.2, 0.1, "d9523a"), (-0.05, -0.05, -0.22, 0.06, "3f9fc8"), (0.03, 0.32, 0.08, 0.17, "e8c860")):
        body += tube([(x, -0.07, z), (x + dx, -0.24, z + dz)], [0.006], bright(), 8) + ball(0.028, mat("gem", c), (x + dx, -0.24, z + dz), 14)
    return move(body, turn=(0, 9, 0))


def spring():
    out = []
    for row in range(3):
        for i in range(12):
            a = TAU * (i + 0.5 * (row % 2)) / 12
            got = card([(-0.078, -0.052), (0.078, -0.052), (0.078, 0.052), (-0.078, 0.052)], 0.09, rock("8a858a", light="d8d2c8"), bevel=0.014)
            out += move(crumple(got, 0.008, 9, i + row), (0.29 * math.sin(a), -0.29 * math.cos(a), -0.2 + row * 0.112), (0, 0, math.degrees(a)))
    out += lathe([(0.001, 0.045), (0.2, 0.046), (0.25, 0.04), (0.25, 0.0)], water(), 40, sharp=80)
    for r in (0.07, 0.13, 0.19):
        out += tube([(math.cos(a) * r, math.sin(a) * r, 0.05) for a in np.linspace(0, TAU, 40, endpoint=False)], [0.006], mat("wet", "c8f0ff", glow="8fd8f0", power=1.2), 6, closed=True, smooth=False)
    for i in range(5):
        a = i * 1.26
        out += drop(0.022, water(), (0.09 * math.cos(a), 0.09 * math.sin(a), 0.16 + 0.05 * (i % 3)), long=2.6)
    for a, s in ((0.6, 1), (2.5, 0.8), (4.0, 1.1)):
        for k in range(4):
            out += move(leaf(0.14 * s, 0.04, moss(), 0.6), (0.33 * math.cos(a), -0.33 * abs(math.sin(a)), -0.1), (40, k * 45 - 70, 0))
    return out


def tide():
    m = water()
    crest = mat("wet", "e8fbff", light="ffffff", glow="b8e8f8", power=0.7)
    out = []
    for i in range(6):
        s = 1 - i * 0.12
        line = [(0.36, 0.05, -0.28), (0.02 + 0.02 * i, 0.03, -0.26 + 0.03 * i), (-0.27 * s, 0, -0.06), (-0.2 * s, 0, 0.23 * s), (0.06 * s, -0.02, 0.31 * s), (0.22 * s, -0.04, 0.17 * s), (0.15 * s, -0.05, 0.03)]
        got = tube(line, [(0.05, 0.05), (0.07, 0.07), (0.06, 0.06), (0.035, 0.035), (0.003, 0.003)], m if i % 2 == 0 else crest if i == 5 else m, 16, steps=60)
        out += move(got, (0, -0.02 * i, 0))
    for i in range(12):
        a = 0.2 + i * 0.22
        out += ball(0.016 + 0.012 * (i % 3), crest, (0.26 * math.cos(a) + 0.06, -0.11, 0.3 * math.sin(a) + 0.06), 12)
    return out


def herbs():
    out = bowl(rock("9a948c", light="e8e2d4"), 0.25, 0.22)
    out += lathe([(0.12, -0.22), (0.15, -0.25), (0.15, -0.27), (0.001, -0.27)], rock("9a948c"), 30)
    out += move(tube([(0, 0, -0.1), (0, 0, 0.1), (0, 0, 0.3)], [0.05, 0.032, 0.042], rock("c9c2b4"), 18), (0.06, 0, 0.06), (0, 32, 0))
    rng = random.Random(4)
    for i in range(15):
        x, y = rng.uniform(-0.18, 0.12), rng.uniform(-0.17, 0.1)
        out += move(leaf(rng.uniform(0.13, 0.22), 0.045, moss(), 0.4), (x, y, 0.0), (rng.uniform(10, 50), rng.uniform(-60, 45), 0))
    for x, z in ((-0.2, 0.17), (-0.11, 0.25), (-0.27, 0.08)):
        for k in range(5):
            out += move(leaf(0.055, 0.022, mat("silk", "d8b13c", light="fff2b0"), 0.3), (x, -0.12, z), (55, k * 72, 0))
        out += ball(0.016, hide("6b3a18"), (x, -0.14, z), 10)
    return out


def pool():
    out = lathe([(0.001, -0.1), (0.32, -0.1), (0.36, -0.04), (0.34, 0.0), (0.31, -0.01), (0.001, -0.012)], rock("6d6a72", light="c4c0c4"), 44, sharp=60)
    out += lathe([(0.001, 0.0), (0.315, 0.0), (0.32, -0.02)], water(), 44, sharp=80)
    for x, y, r, a in ((-0.12, -0.08, 0.13, 40), (0.14, 0.06, 0.11, 200), (0.1, -0.17, 0.08, 120)):
        pad = [(0, 0)] + [(r * math.cos(math.radians(a + t)), r * math.sin(math.radians(a + t))) for t in np.linspace(18, 342, 26)]
        got = make([(px, py, 0.01 + 0.012 * (math.hypot(px, py) / r) ** 2) for px, py in pad], [(0, i, i + 1) for i in range(1, 26)], moss(), 80)
        out += move(got, (x, y, 0.0))
    for ring, (count, long, tilt) in enumerate(((8, 0.17, 62), (7, 0.15, 40), (5, 0.12, 18))):
        for k in range(count):
            out += move(move(leaf(long, 0.045, silk("f0d8dc", shade="b86a80", light="ffffff"), -0.3), turn=(tilt, 0, 0)), (-0.12, -0.08, 0.02), (0, 0, 360 * k / count + ring * 20))
    return out + ball(0.03, sun(1), (-0.12, -0.08, 0.06), 14)


def roots():
    m = mat("wood", "7a5636", shade="2c1a0e", light="d8ab74")
    out = crumple(tube([(0, 0, 0.36), (0.02, 0, 0.2), (0, 0, 0.05)], [0.1, 0.12, 0.15], m, 20, steps=22), 0.02, 12)
    rng = random.Random(7)
    for i in range(9):
        a = TAU * i / 9 + 0.2
        x, y = math.cos(a), math.sin(a)
        r = rng.uniform(0.2, 0.34)
        line = [(x * 0.06, y * 0.06, 0.12), (x * r * 0.55, y * r * 0.4, -0.05), (x * r + rng.uniform(-0.05, 0.05), y * r * 0.5, -0.2), (x * r * 1.2, y * r * 0.5, -rng.uniform(0.3, 0.42))]
        out += crumple(tube(line, [0.07, 0.045, 0.026, 0.004], m, 12, steps=26), 0.012, 16, i)
        out += tube([line[2], (line[2][0] + 0.07, line[2][1], -0.27), (line[2][0] + 0.06, line[2][1], -0.36)], [0.014, 0.009, 0.001], m, 7)
    for k in range(5):
        out += move(leaf(0.17, 0.05, moss(), 0.5), (0.02, -0.03, 0.34), (25, k * 60 - 120, 0))
    return out


def quiet():
    return sole(hide("7d5a3a"), hide("3f2a1c"), 0.24, mat("bone", "d8cbb0", light="fffaf0"))


def soothe():
    linen = cloth("e2d6bc", "weave", 0.01, shade="8a7a5c", light="ffffff")
    roll = [(0.03 + 0.022 * t, 0) for t in range(8)]
    spiral = [((0.02 + 0.0175 * a / TAU * 1.0) * math.cos(a), (0.02 + 0.0175 * a / TAU) * math.sin(a)) for a in np.linspace(0, TAU * 8.5, 170)]
    verts, faces = [], []
    for x, z in spiral:
        verts += [(x, -0.13, z), (x, 0.13, z)]
    for i in range(len(spiral) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    out = make(verts, faces, linen, 80)
    end = spiral[-1]
    out += tube([(0, 0, end[1] - 0.0) if False else (end[0], 0, end[1]), (end[0] + 0.02, 0, -0.17), (0.3, 0, -0.2), (0.42, 0, -0.17)], [(0.13, 0.006)], linen, 8, side=(0, 1, 0), steps=30)
    core = move(lathe([(0.163, -0.125), (0.163, 0.125)], linen, 36), turn=(90, 0, 0))
    herb = [x for k in range(4) for x in move(leaf(0.16, 0.05, moss(), 0.4), (-0.18, -0.16, -0.14), (30, k * 40 - 90, 0))]
    salve = move(lathe([(0.001, -0.06), (0.08, -0.06), (0.09, 0.0), (0.085, 0.03), (0.075, 0.03), (0.07, 0.01), (0.001, 0.012)], mat("stone", "3d6a78", light="b8e0e8"), 24), (0.22, -0.2, -0.12))
    return out + core + herb + salve + move(ball(0.06, mat("wet", "d8c878", light="fffbd0"), squash=(1, 1, 0.4)), (0.22, -0.2, -0.1))


def coals():
    out = lathe([(0.001, -0.14), (0.14, -0.13), (0.28, -0.02), (0.33, 0.06), (0.35, 0.07), (0.35, 0.09), (0.31, 0.085), (0.25, 0.0), (0.001, -0.02)], iron(), 44, sharp=50)
    for i in range(3):
        a = TAU * i / 3 + 0.5
        out += tube([(0.17 * math.cos(a), 0.17 * math.sin(a), -0.1), (0.2 * math.cos(a), 0.2 * math.sin(a), -0.24), (0.28 * math.cos(a), 0.28 * math.sin(a), -0.32)], [0.026, 0.02, 0.026], iron(), 10)
    hot = mat("stone", "d8401a", shade="1c0a06", light="ffb070", glow="ff4a10", power=1.8)
    for i, (x, y, rng) in enumerate(scatter(20, 0.26, 3)):
        out += stone_((x, y, 0.06 + 0.07 * (1 - math.hypot(x, y) / 0.27)), 0.07, hot if i % 3 else char(), i + 4)
    return out + blaze(0.32, (0.02, 0.02, 0.13), 5, 1.6)


def elders():
    m = mat("wood", "7a4a2a", shade="2a140a", light="d89a62")
    pale, blue = mat("wood", "dccba0", light="fffbe8"), mat("wood", "3d7a88", light="9ad8e0")

    def place(u, v):
        a = math.pi * (0.06 + 0.88 * u)
        w = 0.25 * math.sin(math.pi * min(1, 0.2 + 0.72 * v)) ** 0.6
        return (-math.cos(a) * w, -0.2 * math.sin(a) * (0.8 + 0.2 * math.sin(math.pi * v)), 0.38 - 0.76 * v)

    out = right_way(shell(place, 34, 34, 0.03, m, sharp=70))
    for k in (-1, 1):
        out += tube([(k * 0.03, -0.215, 0.14), (k * 0.11, -0.2, 0.18), (k * 0.2, -0.13, 0.13)], [0.02, 0.032, 0.012], blue, 12)
        out += move(ball(0.05, pale, squash=(1.25, 0.5, 0.75)), (k * 0.1, -0.175, 0.08), (0, k * -8, k * 28))
        out += move(ball(0.022, char(), squash=(1, 0.5, 1)), (k * 0.1, -0.205, 0.08))
        for i in range(3):
            out += tube([(k * 0.07, -0.19, -0.06 - 0.04 * i), (k * 0.17, -0.13, -0.03 - 0.045 * i)], [0.011, 0.007], pale, 8)
        out += horn([(k * 0.05, -0.18, -0.19), (k * 0.09, -0.26, -0.18), (k * 0.1, -0.27, -0.07)], 0.026, ivory(), 3)
    out += tube([(0, -0.2, 0.16), (0, -0.25, 0.02), (0, -0.23, -0.02)], [(0.026, 0.02), (0.045, 0.035), (0.05, 0.02)], m, 14)
    out += tube([(-0.09, -0.185, -0.17), (0, -0.215, -0.2), (0.09, -0.185, -0.17)], [0.012, 0.022, 0.012], char(), 10)
    for i in range(7):
        a = math.radians(-60 + i * 20)
        c = ("8c2f22", "dccba0", "3d7a88")[i % 3]
        out += move(leaf(0.26, 0.04, cloth(c, "twill", 0.009), 0.0), (0.14 * math.sin(a), 0.01, 0.3), (0, math.degrees(a), 0))
    return out


def river():
    wood, wet = mat("wood", "8a5c36", light="e8b880"), mat("wood", "5a3a24", light="b88a60")
    out = []
    for y in (-0.09, 0.09):
        for r in (0.3, 0.2):
            out += tube([(x, y, z) for x, z in disc(r, 44)], [(0.022, 0.03)], wood, 8, closed=True, smooth=False, side=(0, 1, 0))
        for i in range(4):
            a = math.pi * i / 4
            out += tube([(-0.3 * math.cos(a), y, -0.3 * math.sin(a)), (0.3 * math.cos(a), y, 0.3 * math.sin(a))], [(0.018, 0.022)], wood, 8, power=4)
    for i in range(12):
        a = TAU * i / 12
        out += move(card([(-0.05, -0.008), (0.05, -0.008), (0.05, 0.008), (-0.05, 0.008)], 0.24, wet, bevel=0.003), (0.32 * math.cos(a), 0, 0.32 * math.sin(a)), (0, -math.degrees(a), 0))
    out += tube([(0, -0.18, 0), (0, 0.18, 0)], [0.045], iron(), 16)
    foam = mat("wet", "e8fbff", light="ffffff", glow="b8e8f8", power=0.6)
    for y in (-0.16, -0.08, 0.0, 0.08):
        out += tube([(-0.46, y, 0.33), (-0.36, y, 0.32), (-0.31, y, 0.12), (-0.33, y, -0.2), (-0.2, y, -0.34), (0.1, y - 0.02, -0.37), (0.46, y, -0.36)], [(0.045, 0.02), (0.045, 0.03), (0.045, 0.035), (0.05, 0.05), (0.055, 0.05), (0.05, 0.04)], water(), 12, steps=50, ridges=5, side=(0, 1, 0))
    for i in range(9):
        out += ball(0.016 + 0.012 * (i % 3), foam, (-0.38 + 0.075 * i, -0.2, -0.3 + 0.04 * math.sin(i * 2)), 12)
    return out


# Elf ranger --------------------------------------------------------------
def barb():
    out = held(arrow(steel(), "barb"), 0, size=1.0, turned=8)
    move(out, turn=(0, 42, 0))
    return out + drop(0.026, gore(), (0.28, -0.05, 0.22)) + drop(0.018, gore(), (0.2, -0.05, 0.13))


def mark():
    out = buckler(0.33, mat("wood", "d9c69a", light="fff8e0"), rope(), mat("wood", "a52a20", light="f08a70"), 5)
    ring = mat("wood", "a52a20", light="f0806a")
    for r, y in ((0.2, -0.082),):
        out += tube([(x, y + 0.022, z) for x, z in disc(r, 50)], [(0.028, 0.02)], ring, 10, closed=True, smooth=False)
    got = arrow(golden(), "leaf", 0.6)
    return out + move(got, (0.17, -0.27, 0.19), (118, 0, 34), 0.85)


def twin():
    a, b = arrow(steel(), "leaf"), arrow(steel(), "leaf", tones=("c9b79a", "3f6a48"))
    return move(a, (0, 0.03, 0), (0, 32, 0)) + move(b, (0, -0.03, 0), (0, -32, 0))


def snare():
    out = []
    for k, tilt in ((1, 42), (-1, -42)):
        arc = [(0.3 * math.cos(a), 0, 0.3 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 30)]
        jaw = tube(arc, [(0.016, 0.03)], iron(), 8, smooth=False, side=(0, 1, 0))
        for a in np.linspace(0.3, math.pi - 0.3, 9):
            p = np.array((0.29 * math.cos(a), 0, 0.29 * math.sin(a)))
            jaw += tube([tuple(p), tuple(p + (0, k * 0.09, 0.02))], [0.024, 0.001], steel(), 8)
        out += move(jaw, (0, 0, -0.1), (tilt, 0, 0))
    out += lathe([(0.001, -0.1), (0.11, -0.1), (0.12, -0.085), (0.001, -0.078)], bronze(), 26)
    out += tube([(-0.42, 0, -0.12), (0.42, 0, -0.12)], [(0.035, 0.012)], dark(), 8, side=(0, 1, 0))
    for k in (-1, 1):
        out += tube([(k * 0.32, 0, -0.1), (k * 0.4, 0, -0.03), (k * 0.33, 0, 0.02)], [(0.035, 0.009)], steel(), 8, side=(0, 1, 0))
    out += chain([(0.36, -0.05, -0.13), (0.3, -0.25, -0.17), (0.05, -0.33, -0.17), (-0.2, -0.3, -0.18)], 0.01, iron(), 0.045)
    for x, y, a in ((-0.3, -0.25, 40), (0.22, 0.2, -50), (-0.1, 0.25, 10)):
        out += move(leaf(0.17, 0.05, mat("cloth", "a86a2c", shade="4a2410", light="f0b86a")), (x, y, -0.13), (75, 0, a))
    return out


def breath():
    vane = cloth("e8e2d2", "twill", 0.008, shade="7a7466", light="ffffff")
    out = []
    spine = curve([(-0.16, 0, -0.42), (-0.05, 0, -0.12), (0.04, 0, 0.15), (0.2, 0, 0.42)], 60)
    out += tube(spine, [0.011, 0.009, 0.003], ivory(), 8, smooth=False)
    for i in range(12, 59):
        t = (i - 12) / 47
        w = 0.15 * math.sin(math.pi * (0.1 + 0.86 * t)) ** 0.7
        for k in (-1, 1):
            if (i * 7 + k) % 23 == 0:
                continue
            p = spine[i]
            m = vane if t < 0.72 else cloth("6d5236", "twill", 0.008, light="c9a878")
            out += tube([tuple(p), (p[0] + k * w * 0.6 + 0.03, -0.01 * k, p[2] + 0.05), (p[0] + k * w + 0.05, -0.03, p[2] + 0.11)], [(0.013, 0.003), (0.012, 0.003), (0.003, 0.002)], m, 6, side=(0, 0, 1), steps=8)
    for i in range(3):
        x = -0.24 + i * 0.03
        out += tongue([(x - 0.06, 0.05, -0.1 + i * 0.13), (x + 0.12, 0.05, -0.06 + i * 0.14), (x + 0.3 + 0.05 * i, 0.05, -0.12 + i * 0.13)], 0.012, smoke("c4d4d8"))
    return out


def leaves():
    out = []
    rng = random.Random(9)
    for ring, (count, r, size) in enumerate(((13, 0.27, 0.24), (10, 0.18, 0.2))):
        for i in range(count):
            a = TAU * i / count + ring * 0.3
            c = rng.choice(["5f8f35", "3f6f2c", "7fa53c", "b88a2c"])
            m = mat("cloth", c, shade="1c3410", light="d8ea8a")
            got = move(leaf(size, size * 0.3, m, 0.35, 0.25), turn=(0, 0, rng.uniform(-30, 30)))
            out += move(got, (r * math.sin(a) * 0.7, -0.05 * ring, r * math.cos(a) * 0.7), (rng.uniform(-10, 20), math.degrees(a) + 35, 0))
    out += ball(0.12, char(), (0, 0.06, 0), 20, (1, 0.3, 1))
    for k in (-1, 1):
        out += move(ball(0.024, mat("gem", "e8c84a", glow="d8a820", power=2.2), squash=(1.3, 0.6, 0.8)), (k * 0.05, -0.0, 0.015), (0, k * -12, 0))
        out += ball(0.009, char(), (k * 0.05, -0.02, 0.015), 8)
    return out


def seeker():
    wood = mat("wood", "9a2a22", shade="3a0808", light="f08a70")
    half = [(0, -0.3), (0.17, -0.13), (0.29, 0.06), (0.25, 0.22), (0.12, 0.26), (0, 0.14)]
    shape = curve(half + [(-x, z) for x, z in reversed(half[1:-1])], 70, True)
    out = card(shape, 0.14, wood, bevel=0.05, dome=0.03)
    out += tube([(x * 0.99, -0.045, z) for x, z in shape], [0.013], golden(), 8, closed=True, smooth=False)
    shot = move(arrow(golden(), "leaf", 1.05), (0, 0, 0), (0, 0, 20))
    out += move(shot, (0.02, -0.03, 0.0), (28, 52, 0))
    for i in range(6):
        out += stone_((0.24 + 0.05 * (i % 3), -0.16, 0.12 + 0.05 * i), 0.018, wood, i + 2)
    return out


def eye():
    out = []
    turn_ = (0, 62, -28)
    for z0, z1, r, m in ((-0.42, -0.12, 0.075, brass()), (-0.14, 0.16, 0.095, hide("5a2a1e")), (0.12, 0.42, 0.12, brass())):
        got = lathe([(r * 0.9, z0), (r, z0 + 0.012), (r, z1 - 0.012), (r * 0.9, z1), (r * 0.8, z1 - 0.004), (r * 0.78, z1 - 0.05)], m, 36)
        got += [x for z in (z0 + 0.02, z1 - 0.02) for x in lathe([(r, z - 0.014), (r * 1.09, z - 0.01), (r * 1.09, z + 0.01), (r, z + 0.014)], golden(), 36)]
        out += got
    out += ball(0.098, mat("gem", "8fc4d8", shade="1c3a4a", light="f8ffff"), (0, 0, 0.4), 26, (1, 1, 0.22))
    return move(out, turn=(62, 0, -48))


def string():
    out = []
    for z in (-0.24, 0.24):
        out += lathe([(0.001, z - 0.03), (0.2, z - 0.03), (0.215, z), (0.2, z + 0.03), (0.001, z + 0.03)], ash(), 32)
    out += lathe([(0.05, -0.22), (0.05, 0.22)], walnut(), 16)
    flaxen = cloth("e0cfa0", "twill", 0.01, light="fffbe0")
    for layer, r in enumerate((0.13, 0.15)):
        n_ = 17
        for i in range(n_):
            z = -0.195 + 0.39 * i / (n_ - 1)
            out += tube([(math.cos(a) * r, math.sin(a) * r, z + (0.012 if layer else -0.012) * math.sin(a / 1)) for a in np.linspace(0, TAU, 30, endpoint=False)], [0.0125], flaxen, 7, closed=True, smooth=False)
    out += tube([(0.14, -0.06, 0.1), (0.26, -0.16, 0.0), (0.3, -0.16, -0.2), (0.2, -0.2, -0.34), (0.05, -0.22, -0.3)], [0.0125], flaxen, 8)
    return move(out, turn=(0, 24, 0))


def quiver():
    m = hide("7a4526")
    body = tube([(0, 0, -0.4), (0, 0, -0.1), (0, 0, 0.16)], [(0.085, 0.07), (0.115, 0.095), (0.14, 0.115)], m, 30, sharp=60)
    for z, w in ((-0.36, 0.09), (-0.1, 0.118), (0.14, 0.142)):
        body += tube([(math.cos(a) * w, math.sin(a) * w * 0.83, z) for a in np.linspace(0, TAU, 36, endpoint=False)], [(0.012, 0.022)], hide("3f2417"), 8, closed=True, smooth=False)
    body += ball(0.12, char(), (0, 0, 0.16), 20, (1, 0.8, 0.1))
    for i, (x, y, l) in enumerate(((-0.08, 0.02, 0.2), (-0.03, -0.05, 0.26), (0.03, 0.03, 0.29), (0.07, -0.04, 0.22), (0.0, 0.05, 0.22), (-0.06, -0.04, 0.17))):
        got = arrow(steel(), "none", 0.7, (("c9b79a", "8c2f22"), ("e8e2d2", "3f6a48"))[i % 2])
        move(got, turn=(180, 0, i * 25))
        body += move(got, (x, y, l - 0.16), (0, x * 60, 0))
    body += tube([(0.13, 0, 0.12), (0.27, 0.02, 0.0), (0.22, 0.02, -0.25), (0.08, 0, -0.33)], [(0.022, 0.007)], hide("4a2a1b"), 8, side=(0, 1, 0))
    return move(body, turn=(0, 24, 0))


def padded():
    return sole(hide("4f5a34"), hide("33261a"), 0.36)


def heads():
    out = []
    for a, m, y in ((-34, dark(), 0.05), (34, bronze(), 0.02), (0, bright(), -0.05)):
        half = [(0.0, 0.4), (0.045, 0.24), (0.14, -0.02), (0.075, 0.05), (0.035, 0.07), (0.035, -0.12)]
        got = card(half + [(-x, z) for x, z in reversed(half[1:])], 0.03, m, dome=0.022, bevel=0.007)
        for k in (-1, 1):
            got += tube([(k * 0.02, 0, -0.02), (k * 0.09, -0.01, -0.09), (k * 0.1, -0.01, 0.0)], [0.014, 0.011, 0.001], m, 8)
        got += [x for i in range(5) for x in tube([(math.cos(b) * 0.042, math.sin(b) * 0.026, -0.12 - i * 0.017) for b in np.linspace(0, TAU, 18, endpoint=False)], [0.01], rope(), 6, closed=True, smooth=False)]
        got += tube([(0, 0, -0.1), (0, 0, -0.34)], [0.024], ash(), 12)
        out += move(got, (0, y, -0.03), (0, a, 0))
    return out


def patience():
    frame = brass()
    out = []
    for z in (-0.36, 0.36):
        out += lathe([(0.001, z - 0.03), (0.2, z - 0.03), (0.22, z - 0.012), (0.22, z + 0.012), (0.2, z + 0.03), (0.001, z + 0.03)], walnut(), 32)
    for i in range(3):
        a = TAU * i / 3 + 0.5
        out += tube([(0.18 * math.cos(a), 0.18 * math.sin(a), z) for z in (-0.34, -0.2, 0, 0.2, 0.34)], [0.022, 0.014, 0.022, 0.014, 0.022], frame, 10)
    sand = mat("stone", "dca858", shade="7a4a1c", light="fff0c0", glow="a86a20", power=0.25)
    out += lathe([(0.001, -0.33), (0.135, -0.33), (0.13, -0.26), (0.06, -0.19), (0.001, -0.15)], sand, 28)
    out += lathe([(0.001, 0.03), (0.05, 0.08), (0.11, 0.16), (0.09, 0.165), (0.001, 0.13)], sand, 28)
    out += tube([(0, 0, 0.04), (0, 0, -0.18)], [0.007], sand, 6)
    out += lathe([(0.14, -0.335), (0.15, -0.24), (0.1, -0.1), (0.02, -0.01), (0.02, 0.01), (0.1, 0.1), (0.15, 0.24), (0.14, 0.335)], glass("dcecf0"), 36, smooth=40, sharp=80)
    return move(out, turn=(0, 14, 0))


def oneshot():
    out = held(arrow(golden(), "leaf", 1.0, ("f0e8d0", "f0e8d0"), 0.014), 0, turned=5)
    out += tube([(0.07, 0, 0.47), (0.0, -0.05, 0.42), (-0.07, 0, 0.36)], [0.004], golden(), 6)
    out += loop(0.16, 0.02, brass(), (0, -0.01, 0.12), (68, 0, 0))
    out += loop(0.21, 0.012, golden(), (0, -0.01, 0.12), (62, 18, 0))
    out += ball(0.05, sun(4), (0, 0, 0.6), 16, (0.5, 0.5, 0.9))
    for x, z, r in ((0.12, 0.6, 0.06), (-0.11, 0.5, 0.045)):
        out += spark((x, -0.03, z), r, sun(4))
    return move(out, turn=(0, 38, 0))


def pack():
    out = []
    beads = [(0.3 * math.cos(a), 0.0, 0.16 + 0.34 * math.sin(a)) for a in np.linspace(math.radians(192), math.radians(348), 15)]
    top = [(0.3 * math.cos(a), 0.03, 0.16 + 0.24 * math.sin(a)) for a in np.linspace(math.radians(-12), math.radians(192), 30)]
    out += tube(beads + top, [0.011], hide("3f2417"), 8, closed=True, smooth=False)
    for i, p in enumerate(beads):
        if i % 2:
            d = np.array(p) - (0, 0, 0.16)
            d = d / np.linalg.norm(d)
            size = 0.17 + 0.09 * math.sin(math.pi * i / 14)
            q = np.array(p)
            out += horn([tuple(q), tuple(q + d * size * 0.6 + (0.02, -0.02, 0)), tuple(q + d * size + (0.045, -0.02, 0))], 0.036, ivory(), 2)
            out += tube([(p[0], p[1] - 0.0, p[2] + 0.02), tuple(q + d * 0.03)], [0.035], bronze(), 12)
        else:
            out += ball(0.03, mat("wood", ("8c2f22", "3d6a78")[i // 2 % 2]), p, 14)
    return out


# Dwarf paladin -----------------------------------------------------------
def rebuke():
    paper = mat("cloth", "e0cc9c", shade="8a6a3c", light="fff8dc")
    ink = mat("cloth", "3a2618")
    out = right_way(shell(lambda u, v: (0.24 * (2 * u - 1), 0.02 * math.sin(v * 7) - 0.01, 0.3 - 0.58 * v), 12, 24, 0.008, paper, sharp=80))
    for z in (0.32, -0.3):
        out += tube([(-0.27, 0.0, z), (0.27, 0.0, z)], [0.05], paper, 20)
        for k in (-1, 1):
            out += tube([(k * 0.27, 0, z), (k * 0.33, 0, z)], [0.03], walnut(), 14) + ball(0.036, golden(), (k * 0.34, 0, z), 14)
    for i in range(6):
        z = 0.2 - i * 0.06
        out += tube([(-0.17, -0.032 + 0.0, z), (0.17 if i % 3 else 0.05, -0.032, z)], [0.0075], ink, 6)
    wax = crumple(move(lathe([(0.001, 0.045), (0.07, 0.045), (0.08, 0.04), (0.1, 0.03), (0.11, 0.0), (0.001, 0.0)], mat("wet", "a81c1c", shade="4a0406", light="ff9a80"), 30), turn=(90, 0, 0)), 0.012, 12)
    out += move(wax, (0.08, -0.03, -0.2)) + spark((0.08, -0.08, -0.2), 0.06, mat("wet", "c83028", light="ffb8a0"), 4)
    for k in (-1, 1):
        out += tube([(0.08, -0.03, -0.24), (0.08 + k * 0.05, -0.03, -0.42)], [(0.026, 0.005)], silk("a81c1c"), 8, side=(1, 0, 0))
    return move(out, turn=(0, -8, 0))


def prayer():
    out = move(wick(0.36, 0.085), (0.1, 0.05, 0.0))
    out += move(lathe([(0.001, -0.21), (0.17, -0.21), (0.19, -0.18), (0.12, -0.17), (0.001, -0.17)], brass(), 32), (0.1, 0.05, 0))
    line = curve([(-0.32, -0.12, -0.17), (-0.3, -0.05, 0.05), (-0.17, -0.05, 0.16), (-0.08, -0.1, 0.02), (-0.13, -0.18, -0.15), (0.08, -0.24, -0.2), (0.28, -0.2, -0.19), (0.05, -0.32, -0.21), (-0.2, -0.26, -0.21)], 32, True)
    for i, p in enumerate(line):
        out += ball(0.029 if i % 8 else 0.042, mat("wood", "6b2f1e", light="e09a70") if i % 8 else golden(), tuple(p), 14)
    return out


def vow():
    stone = rock("938d88", light="ece6da")
    shape = [(-0.26, -0.36), (0.26, -0.36), (0.27, 0.16)] + [(0.27 * math.cos(a), 0.16 + 0.2 * math.sin(a)) for a in np.linspace(0.15, math.pi - 0.15, 14)] + [(-0.27, 0.16)]
    out = crumple(card(shape, 0.13, stone, bevel=0.025), 0.006, 14)
    cut = mat("stone", "3a3634", light="6f6862")
    for i in range(5):
        z = 0.08 - i * 0.09
        x = -0.17
        while x < 0.14:
            w = 0.05 + 0.045 * ((i * 3 + int(x * 40)) % 3)
            out += tube([(x, -0.068, z), (min(0.18, x + w), -0.068, z)], [(0.012, 0.006)], cut, 6)
            x += w + 0.035
    out += tube([(x * 0.62, -0.069, 0.2 + z * 0.62) for x, z in disc(0.14, 26)], [0.008], golden(), 6, closed=True, smooth=False)
    out += [q for k in range(6) for q in tube([(0, -0.069, 0.2), (0.075 * math.cos(k * TAU / 6), -0.069, 0.2 + 0.075 * math.sin(k * TAU / 6))], [0.007], golden(), 6)]
    out += card([(-0.34, -0.44), (0.34, -0.44), (0.32, -0.35), (-0.32, -0.35)], 0.24, stone, bevel=0.02)
    return move(out, turn=(0, 0, -18))


def toll():
    out = lathe([(0.3, -0.3), (0.31, -0.27), (0.26, -0.2), (0.2, -0.03), (0.17, 0.12), (0.12, 0.2), (0.001, 0.23), (0.001, 0.2), (0.1, 0.17), (0.15, 0.1), (0.18, -0.05), (0.24, -0.22), (0.28, -0.29)], bronze(), 52, smooth=80, sharp=60)
    for z, r in ((-0.24, 0.287), (-0.17, 0.247), (0.09, 0.177)):
        out += lathe([(r, z - 0.01), (r + 0.012, z), (r, z + 0.01)], golden(), 52)
    out += tube([(0, 0, 0.1), (0.03, -0.03, -0.24)], [0.016], iron(), 10) + ball(0.065, iron(), (0.035, -0.035, -0.31), 22)
    out += loop(0.06, 0.02, bronze(), (0, 0, 0.27))
    move(out, turn=(0, -20, 0))
    out += tube([(-0.32, 0.0, 0.36), (0.12, 0.0, 0.36)], [0.035], walnut(), 14)
    for i in range(2):
        a = np.linspace(math.radians(-25), math.radians(20), 14)
        r = 0.42 + i * 0.07
        out += tube([(r * math.cos(b) - 0.04, 0, r * math.sin(b) - 0.08) for b in a], [0.002, 0.011, 0.002], sun(1.6), 7, smooth=False)
    return out


def hallow():
    out = []
    slab_ = rock("6f6a72", light="bdb6b8")
    for i in range(9):
        a = TAU * i / 9
        shape = [(0.18 * math.cos(a), 0.18 * math.sin(a)), (0.38 * math.cos(a), 0.38 * math.sin(a)), (0.4 * math.cos(a + 0.33), 0.4 * math.sin(a + 0.33)), (0.38 * math.cos(a + 0.66), 0.38 * math.sin(a + 0.66)), (0.18 * math.cos(a + 0.66), 0.18 * math.sin(a + 0.66))]
        out += move(card(shape, 0.08, slab_, bevel=0.014), (0, 0, 0), (0, 0, 0))
    hot = mat("gold", "ffd87a", light="fffbe0", glow="ffb640", power=3)
    out += tube([(x, -0.04, z) for x, z in disc(0.165, 40)], [0.02], hot, 8, closed=True, smooth=False)
    out += tube([(x, -0.03, z) for x, z in disc(0.41, 60)], [0.014], hot, 8, closed=True, smooth=False)
    out += ball(0.075, hot, (0, -0.03, 0), 20, (1, 0.4, 1))
    for i in range(9):
        a = TAU * i / 9 - 0.02
        out += tube([(0.19 * math.cos(a), -0.02, 0.19 * math.sin(a)), (0.4 * math.cos(a), -0.02, 0.4 * math.sin(a))], [0.012, 0.008], hot, 6)
    move(out, turn=(-52, 0, 0))
    for i in range(7):
        x = -0.27 + i * 0.09
        out += tongue([(x, -0.05, 0.02), (x + 0.01, -0.05, 0.14), (x, -0.05, 0.24 + 0.08 * (i % 2))], 0.014, sun(2.4))
    return out


def shelter():
    out, _ = heater(mat("steel", "c9b070", shade="5a3c14", light="fff0c0"), golden(), 0.42, 0.52)
    out += move(ball(0.06, sun(2.5), (0, 0, 0), 20, (1, 0.4, 1)), (0, -0.05, 0.06))
    for i in range(8):
        a = TAU * i / 8
        out += tube([(0.08 * math.cos(a), -0.04, 0.06 + 0.08 * math.sin(a)), (0.14 * math.cos(a), -0.025, 0.06 + 0.14 * math.sin(a))], [0.012, 0.004], sun(2), 6)
    for k in (-1, 1):
        small, _ = heater(mat("steel", "9aa4ae", light="f0f8ff"), brass(), 0.3, 0.38)
        out += move(small, (k * 0.25, 0.12, -0.1), (0, k * 14, k * -18))
    arc = [(0.44 * math.cos(a), 0, 0.42 * math.sin(a) - 0.02) for a in np.linspace(0.12, math.pi - 0.12, 40)]
    return out + tube(arc, [0.004, 0.017, 0.004], sun(1.8), 8, smooth=False)


def grace():
    out = lathe([(0.001, -0.36), (0.16, -0.36), (0.17, -0.34), (0.08, -0.3), (0.035, -0.24), (0.06, -0.19), (0.035, -0.14), (0.05, -0.09), (0.16, -0.02), (0.21, 0.1), (0.225, 0.19), (0.21, 0.19), (0.19, 0.1), (0.12, 0.02), (0.001, 0.0)], golden(), 48, sharp=55)
    out += lathe([(0.001, 0.145), (0.2, 0.145), (0.2, 0.12)], mat("wet", "ffe08a", light="ffffff", glow="ffc850", power=2.2), 40, sharp=80)
    for i in range(6):
        a = TAU * i / 6 + 0.26
        out += move(gem(0.026, mat("gem", ("a81c2c", "2c5f9c")[i % 2], light="ffd8d8"), 1.0, 8), (0.198 * math.cos(a), 0.198 * math.sin(a), 0.07))
    for i in range(5):
        x = -0.12 + i * 0.06
        out += tongue([(x, 0, 0.16), (x + 0.02, 0, 0.26), (x - 0.01, 0, 0.36 + 0.05 * (i % 2))], 0.018, sun(2.6))
    return out


def plate_talent():
    return CHESTS["plate"](2)


def faith():
    return move(pages(), turn=(-38, 0, 0)) + move(tube([(0, -0.1, 0.26), (0.02, -0.12, 0.0), (0.03, -0.1, -0.26), (0.05, -0.06, -0.38)], [(0.014, 0.004)], silk("a81c1c"), 8), turn=(-38, 0, 0))


def oath():
    gold = golden()
    out = loop(0.24, 0.045, gold, (0, 0, -0.1), (12, 0, 24), 60, 18)
    top = lathe([(0.15, 0), (0.165, 0.02), (0.165, 0.06), (0.14, 0.075), (0.001, 0.07)], gold, 40)
    face_ = [q for k in range(8) for q in tube([(0.045 * math.cos(k * TAU / 8), 0.045 * math.sin(k * TAU / 8), 0.078), (0.11 * math.cos(k * TAU / 8), 0.11 * math.sin(k * TAU / 8), 0.076)], [0.012, 0.005], mat("gold", "8a5a1c"), 6)]
    face_ += ball(0.036, mat("gold", "8a5a1c"), (0, 0, 0.076), 14, (1, 1, 0.4))
    out += move(top + face_, (0, -0.03, 0.17), (38, 0, 0))
    for k in (-1, 1):
        out += tube([(k * 0.2, -0.0, 0.05), (k * 0.17, -0.02, 0.14), (k * 0.1, -0.02, 0.19)], [0.05, 0.055, 0.05], gold, 16)
    return out


def candle():
    out = wick(0.42, 0.1)
    out += lathe([(0.001, -0.27), (0.22, -0.27), (0.25, -0.24), (0.25, -0.215), (0.2, -0.235), (0.12, -0.235), (0.12, -0.19), (0.105, -0.19)], brass(), 40)
    return out + loop(0.06, 0.016, brass(), (0.3, 0, -0.22), (80, 0, 0))


def anvil():
    return SINGLES["anvil"](0)


def judge():
    gold = golden()
    out = lathe([(0.001, -0.4), (0.15, -0.4), (0.16, -0.37), (0.05, -0.33), (0.025, -0.25), (0.02, 0.2), (0.035, 0.24), (0.02, 0.28), (0.03, 0.33), (0.001, 0.37)], gold, 28)
    out += tube([(-0.34, 0, 0.3), (-0.17, 0, 0.27), (0, 0, 0.25), (0.17, 0, 0.21), (0.34, 0, 0.16)], [0.012, 0.018, 0.024, 0.018, 0.012], gold, 10)
    for x, top in ((-0.33, 0.29), (0.33, 0.155)):
        for a in (0.5, 2.6, 4.7):
            out += tube([(x, 0, top), (x + 0.12 * math.cos(a), 0.1 * math.sin(a), top - 0.3)], [0.005], brass(), 5)
        out += move(lathe([(0.001, -0.055), (0.07, -0.045), (0.13, 0.0), (0.137, 0.004), (0.12, 0.004), (0.06, -0.03), (0.001, -0.04)], gold, 30), (x, 0, top - 0.3))
    out += move(ball(0.055, sun(1.4), squash=(1, 1, 0.8)), (-0.33, 0, 0.0))
    return out + stone_((0.33, 0, -0.12), 0.065, rock("55525a"), 3)


def bulwark():
    out = []
    rng = random.Random(3)
    for row in range(4):
        for i in range(-2, 3):
            x = i * 0.18 + (0.09 if row % 2 else 0)
            if abs(x) > 0.38:
                continue
            got = card([(-0.085, -0.075), (0.085, -0.075), (0.085, 0.075), (-0.085, 0.075)], 0.24, rock(rng.choice(["8a8580", "9a938a", "78747a"]), light="e0d8cc"), bevel=0.016)
            out += move(crumple(got, 0.007, 9, i + row * 3), (x, rng.uniform(-0.01, 0.01), -0.33 + row * 0.155))
    for i in (-1, 0, 1):
        got = card([(-0.085, -0.07), (0.085, -0.07), (0.085, 0.07), (-0.085, 0.07)], 0.24, rock("9a938a", light="ece4d8"), bevel=0.018)
        out += move(crumple(got, 0.007, 9, i), (i * 0.27, 0, 0.29))
    red = cloth("8c2420", "weave", 0.01, light="e07a60")
    out += right_way(shell(lambda u, v: (0.1 * (2 * u - 1), -0.135 - 0.01 * math.sin(u * 9 + v * 5), 0.2 - (0.34 + 0.08 * (1 - abs(2 * u - 1))) * v), 12, 14, 0.008, red, sharp=80))
    return move(out + spark((0, -0.155, 0.02), 0.07, golden(), 8), turn=(0, 0, -24))


def roof():
    out = card([(-0.24, -0.3), (0.24, -0.3), (0.24, 0.05), (0, 0.27), (-0.24, 0.05)], 0.4, mat("stone", "d8c8a0", light="fff6dc"), bevel=0.012)
    for k in (-1, 1):
        for row in range(5):
            for i in range(6):
                t = row / 5
                tile_ = card([(-0.045, 0), (0.045, 0), (0.045, 0.1), (-0.045, 0.1)], 0.022, mat("stone", ("a8482c", "94402a", "b85a38")[(i + row) % 3], light="f0a07a"), bevel=0.006)
                move(tile_, turn=(0, 0, 90))
                move(tile_, (0, -0.25 + i * 0.1 + 0.03 * (row % 2) - 0.02, 0), (0, 0, 0))
                out += move(tile_, (k * (0.33 - 0.29 * t), 0, -0.01 + 0.29 * t), (0, -k * 47, 0))
    out += card([(-0.07, -0.3), (0.07, -0.3), (0.07, -0.1), (0, -0.04), (-0.07, -0.1)], 0.42, mat("stone", "ffcf7a", glow="ff9a34", power=1.6), bevel=0.004)
    out += loop(0.05, 0.012, walnut(), (0, -0.205, 0.08)) + ball(0.045, mat("stone", "ffcf7a", glow="ff9a34", power=1.6), (0, -0.2, 0.08), 16, (1, 0.3, 1))
    return move(out, turn=(12, 0, -28))


# Human mage --------------------------------------------------------------
def cinder():
    core = mat("stone", "ff9a3a", shade="8a1c06", light="fff0b0", glow="ff7a18", power=2.6)
    out = crumple(ball(0.17, core, (-0.14, -0.04, -0.14), 36), 0.02, 9)
    out += crumple(ball(0.2, mat("stone", "a82a0a", glow="c83408", power=1.2), (-0.12, 0.05, -0.12), 30), 0.03, 7)
    red, orange, pale = (mat("stone", c, glow=g, power=p) for c, g, p in (("c23a10", "d83208", 1.6), ("ff7a1f", "ff6a10", 2.4), ("ffd070", "ffb840", 3.4)))
    rng = random.Random(6)
    for i in range(17):
        a = math.radians(45 + rng.uniform(-70, 70))
        off = rng.uniform(-0.15, 0.15)
        s = np.array((-0.12 - off * 0.7, rng.uniform(-0.09, 0.09), -0.12 + off * 0.7))
        l = rng.uniform(0.32, 0.68) * (1 - abs(off) * 2.5)
        w = rng.uniform(-0.06, 0.06)
        out += tongue([tuple(s), tuple(s + (l * 0.35 + w, 0, l * 0.35 - w)), tuple(s + (l * 0.7 - w, 0, l * 0.7 + w)), tuple(s + (l, 0, l))], 0.06, (red, orange, pale)[i % 3])
    return out


def lance():
    m = ice()
    out = shard([(-0.36, 0, -0.36), (0.4, 0, 0.4)], 0.085, m, 6, 4)
    for t, l, r, k in ((0.2, 0.17, 0.035, 1), (0.32, 0.2, 0.04, -1), (0.45, 0.14, 0.03, 1), (0.12, 0.15, 0.03, -1), (0.55, 0.1, 0.022, -1)):
        p = np.array((-0.36 + 0.76 * t, -0.03, -0.36 + 0.76 * t))
        out += shard([tuple(p), tuple(p + (l * (0.75 if k > 0 else -0.25), -0.05, l * (-0.25 if k > 0 else 0.75)))], r, m, 5, int(t * 40))
    for i in range(8):
        a = i * 2.4
        out += shard([(0.3 * math.cos(a), -0.1, 0.3 * math.sin(a)), (0.3 * math.cos(a) + 0.03, -0.1, 0.3 * math.sin(a) + 0.04)], 0.014, m, 5, i)
    return out


def rime():
    out = WORN["cuffs"](1)
    pts = np.vstack([np.array([v.co for v in o.data.vertices]) for o in out])
    mid, span = (pts.min(0) + pts.max(0)) / 2, np.ptp(pts, axis=0).max()
    move(out, tuple(-mid / span * 0.62), (0, 0, 0), 0.62 / span)
    rng = random.Random(2)
    for i in range(24):
        a = rng.uniform(math.pi, TAU)
        z = rng.uniform(-0.28, 0.26)
        r = 0.17
        p = np.array((r * math.cos(a), r * math.sin(a), z))
        d = np.array((math.cos(a), math.sin(a), rng.uniform(0.2, 0.9)))
        out += shard([tuple(p), tuple(p + d * rng.uniform(0.07, 0.17))], rng.uniform(0.02, 0.04), ice(), 5, i)
    return out


def meteor(size, at, seed):
    rng = random.Random(seed)
    hot = mat("stone", "ff8a3a", shade="5a1406", light="fff0b0", glow="ff6a18", power=2)
    out = stone_((0, 0, 0), 0.13, mat("stone", "4a3a4a", light="d0a8c0", glow="ff5a1a", power=0.25), seed, (1, 0.9, 0.9))
    for i in range(8):
        off = rng.uniform(-0.1, 0.1)
        l = rng.uniform(0.28, 0.6)
        out += tongue([(off * 0.7, 0.03, 0.02 - off * 0.7), (l * 0.4, 0.03, l * 0.45), (l * 0.8, 0.03, l * 0.9)], 0.045, hot if i % 2 else mat("stone", "ffd890", glow="ffb850", power=3))
    out += stone_((-0.02, -0.03, -0.02), 0.1, hot, seed + 3)
    return move(out, at, size=size)


def stars():
    return meteor(1.0, (-0.16, -0.05, -0.14), 3) + meteor(0.72, (0.18, 0.0, -0.2), 5) + meteor(0.6, (-0.2, 0.05, 0.22), 8)


def freeze():
    box = [(-0.27, -0.3), (0.25, -0.32), (0.28, 0.24), (0.05, 0.33), (-0.24, 0.27)]
    out = crumple(card(box, 0.34, glass("a8dcf0"), bevel=0.05), 0.012, 6)
    inner = held(WEAPONS["sword"](1), 35, (-0.13, 0, -0.17), 0.5)
    out += inner
    for i in range(9):
        a = i * 0.7
        out += shard([(0.3 * math.cos(a), -0.08, -0.33), (0.36 * math.cos(a), -0.16, -0.2 + 0.05 * (i % 3))], 0.045, ice(), 5, i + 2)
    out += move(ball(0.22, mat("cloth", "eaf6fc", shade="8ab4cc", light="ffffff"), squash=(1.1, 0.75, 0.2), rough=0.02, freq=10), (0.02, 0, 0.3), (0, -6, 0))
    return out


def clear():
    out = ball(0.24, mat("gem", "7fc4e0", shade="163a5a", light="ffffff", glow="4a9ac8", power=0.5), (0, 0, 0.08), 48)
    out += move(ball(0.07, mat("stone", "ffffff", glow="d8f4ff", power=2.5), squash=(1, 0.2, 0.7)), (-0.08, -0.215, 0.18), (0, -30, -20))
    out += lathe([(0.1, -0.1), (0.15, -0.14), (0.16, -0.17), (0.08, -0.21), (0.07, -0.25), (0.18, -0.31), (0.2, -0.34), (0.001, -0.35)], bronze(), 40, sharp=50)
    for i in range(3):
        a = TAU * i / 3 + 0.52
        out += tube([(0.14 * math.cos(a), 0.14 * math.sin(a), -0.16), (0.25 * math.cos(a), 0.25 * math.sin(a), -0.05), (0.225 * math.cos(a), 0.225 * math.sin(a), 0.07)], [0.024, 0.02, 0.012], bronze(), 10)
    return out


def comet():
    rng = random.Random(12)
    body = mat("stone", "3a3038", light="b89aa8", glow="ff5a1a", power=0.35)
    out = stone_((-0.13, -0.06, -0.15), 0.25, body, 6, (1, 0.9, 0.95))
    for i in range(7):
        a = rng.uniform(0, TAU)
        out += stone_((-0.13 + 0.17 * math.cos(a), -0.2, -0.15 + 0.17 * math.sin(a)), 0.055, mat("stone", "ff8a3a", glow="ff6a18", power=2.4), i + 2)
    for i in range(22):
        off = rng.uniform(-0.24, 0.24)
        l = rng.uniform(0.35, 0.75) * (1 - abs(off) * 1.4)
        s = np.array((-0.12 - off * 0.7, 0.08, -0.13 + off * 0.7))
        c, g, p = (("5a8ad8", "3a6ae0", 1.6), ("a8d0ff", "7ab0ff", 2.4), ("ff9a4a", "ff7a20", 2.2))[i % 3]
        out += tongue([tuple(s), tuple(s + (l * 0.4, 0, l * 0.42)), tuple(s + (l * 0.8, 0, l * 0.78)), tuple(s + (l, 0, l))], 0.055, mat("stone", c, glow=g, power=p))
    return out


def study():
    out = []
    for i, (c, w, d, a) in enumerate((("6b2323", 0.62, 0.13, 4), ("2f4569", 0.55, 0.11, -8), ("5a4a24", 0.58, 0.14, 10), ("33594a", 0.46, 0.1, -4))):
        z = (-0.3, -0.17, -0.035, 0.09)[i]
        got = tome(hide(c), 0.44, w, d, golden() if i % 2 else brass(), False)
        # Lay it down with the spine to the viewer.
        move(got, turn=(0, 90, 0))
        move(got, turn=(90, 0, 0))
        move(got, turn=(0, 0, 0))
        out += move(got, (0, 0, z), (0, 0, a))
    out += move(wick(0.18, 0.04), (0.12, 0, 0.24)) + move(lathe([(0.001, 0.14), (0.09, 0.14), (0.1, 0.155), (0.001, 0.16)], brass(), 26), (0.12, 0, 0))
    return out


def vessel():
    prof = [(0.001, -0.36), (0.12, -0.36), (0.2, -0.27), (0.21, -0.12), (0.14, 0.04), (0.06, 0.14), (0.055, 0.28), (0.08, 0.3), (0.08, 0.33)]
    out = lathe([(r * 0.93, z) for r, z in prof[:5]] + [(0.05, 0.12), (0.001, 0.12)], mat("wet", "2f6fd0", shade="0c1f5a", light="b8e0ff", glow="2a62d8", power=0.9), 40, smooth=30, sharp=80)
    out += lathe(prof, glass("cfe4ff"), 40, smooth=40, sharp=80)
    for a in range(4):
        b = TAU * a / 4 + 0.4
        out += tube([(0.13 * math.cos(b), 0.13 * math.sin(b), -0.355), (0.215 * math.cos(b), 0.215 * math.sin(b), -0.2), (0.17 * math.cos(b), 0.17 * math.sin(b), 0.0), (0.066 * math.cos(b), 0.066 * math.sin(b), 0.14)], [0.014], brass(), 8)
    for z, r in ((0.14, 0.066), (-0.35, 0.14)):
        out += tube([(math.cos(a) * r, math.sin(a) * r, z) for a in np.linspace(0, TAU, 30, endpoint=False)], [0.015], brass(), 8, closed=True, smooth=False)
    return out + cork(0.32, 0.055) + move(gem(0.035, mat("gem", "6ab0f0", glow="3a80e0", power=0.8), 1.2), (0, -0.075, 0.14))


def kindling():
    out = []
    rng = random.Random(5)
    for i in range(13):
        a = i * 2.4
        r = 0.075 * math.sqrt(i / 2)
        x, y = r * math.cos(a) * 0.8, r * math.sin(a) * 0.8
        out += crumple(tube([(x * 1.2, y, -0.34), (x * 0.8, y * 0.8, -0.05), (x * 1.6 + rng.uniform(-0.03, 0.03), y, 0.12 + rng.uniform(0, 0.09))], [0.034, 0.03, 0.026], mat("wood", rng.choice(["7a5230", "8f6238", "5d3f26"]), light="e8c08a"), 9, steps=12, sharp=30), 0.008, 14, i)
    out += [x for i in range(4) for x in tube([(math.cos(a) * 0.185, math.sin(a) * 0.175, -0.12 + i * 0.024) for a in np.linspace(0, TAU, 30, endpoint=False)], [0.013], rope(), 7, closed=True, smooth=False)]
    return out + blaze(0.62, (0.0, -0.03, 0.12), 2, 1.8)


def hush():
    out = move(wick(0.3, 0.075, False), (-0.1, 0.02, -0.2))
    out += move(lathe([(0.001, -0.36), (0.17, -0.36), (0.18, -0.33), (0.1, -0.33), (0.001, -0.33)], bronze(), 30), (-0.1, 0.02, 0))
    out += move(lathe([(0.085, 0.0), (0.095, 0.004), (0.06, 0.09), (0.02, 0.17), (0.012, 0.2), (0.001, 0.205)], brass(), 30), (-0.1, 0.02, 0.06), (0, 8, 0))
    out += tube([(-0.05, 0.0, 0.17), (0.1, -0.04, 0.12), (0.34, -0.08, 0.02)], [0.014, 0.011, 0.014], brass(), 10) + loop(0.035, 0.011, brass(), (0.37, -0.085, 0.0))
    for i in range(3):
        x = -0.17 + i * 0.07
        out += tongue([(x, 0.05, 0.12), (x - 0.05, 0.05, 0.24), (x + 0.04, 0.05, 0.34), (x - 0.01, 0.05, 0.46)], 0.026, smoke("9aa0b0"))
    return out


def focus():
    out = loop(0.22, 0.03, brass(), (-0.08, 0, 0.1), count=60)
    out += ball(0.21, glass("e8f4ff"), (-0.08, 0, 0.1), 40, (1, 0.14, 1))
    out += tube([(0.08, 0, -0.06), (0.16, 0, -0.14)], [0.026], brass(), 12)
    out += tube([(0.15, 0, -0.13), (0.24, 0, -0.22), (0.35, 0, -0.33)], [0.032, 0.042, 0.034], walnut(), 16)
    out += ball(0.065, mat("stone", "ffcf6a", glow="ff9a2a", power=5), (-0.11, 0.06, 0.07), 20, (1, 0.3, 1))
    for i in range(6):
        a = TAU * i / 6 + 0.3
        out += tube([(-0.11 + 0.08 * math.cos(a), 0.05, 0.07 + 0.08 * math.sin(a)), (-0.11 + 0.15 * math.cos(a), 0.05, 0.07 + 0.15 * math.sin(a))], [0.01, 0.002], sun(4), 6)
    paper = mat("cloth", "d8c08a", shade="7a5a2c", light="fff0c8")
    return out + move(card([(-0.3, -0.26), (0.26, -0.3), (0.3, 0.22), (-0.27, 0.28)], 0.01, paper, bevel=0.002), (-0.06, 0.16, 0.02))


def frost():
    out = []
    for i, (x, l, r) in enumerate(((-0.29, 0.34, 0.05), (-0.17, 0.54, 0.066), (-0.03, 0.72, 0.075), (0.12, 0.5, 0.062), (0.23, 0.62, 0.062), (0.33, 0.3, 0.045))):
        out += shard([(x, 0.02 * (-1) ** i, 0.34), (x + 0.01, 0.01, 0.34 - l)], r, ice(), 7, i + 3)
    out += move(ball(0.2, mat("cloth", "eef8ff", shade="8ab0cc", light="ffffff"), squash=(1.95, 0.75, 0.42), rough=0.03, freq=9), (0.02, 0, 0.36))
    return out


def overload():
    out = ball(0.17, mat("gem", "7a6ae8", shade="1c1250", light="f0e8ff", glow="5a48e0", power=1.4), (0, 0, 0.08), 40)
    for i in range(3):
        a = TAU * i / 3 + 0.5
        out += tube([(0.03 * math.cos(a), 0.03 * math.sin(a), -0.2), (0.17 * math.cos(a), 0.17 * math.sin(a), -0.08), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.1), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.26)], [0.03, 0.03, 0.024, 0.004], walnut(), 12)
    out += tube([(0, 0, -0.44), (0, 0, -0.17)], [0.04, 0.045], walnut(), 16)
    hot = mat("stone", "e8f0ff", glow="b8c8ff", power=5)
    for pts in ([(0.1, -0.12, 0.16), (0.2, -0.1, 0.2), (0.21, -0.1, 0.3), (0.36, -0.08, 0.36)], [(-0.1, -0.12, 0.14), (-0.22, -0.1, 0.12), (-0.26, -0.1, 0.24), (-0.4, -0.08, 0.22)], [(0.1, -0.13, 0.0), (0.22, -0.1, -0.04), (0.26, -0.1, -0.14), (0.38, -0.08, -0.12)], [(-0.02, -0.12, 0.2), (0.03, -0.1, 0.32), (-0.05, -0.1, 0.38), (0.0, -0.08, 0.5)], [(-0.1, -0.13, 0.02), (-0.2, -0.12, -0.08), (-0.18, -0.1, -0.17), (-0.32, -0.08, -0.24)]):
        out += jag(pts, 0.018, hot)
    out += tube([(-0.07, -0.155, 0.17), (-0.02, -0.172, 0.1), (-0.06, -0.165, 0.04), (0.03, -0.165, -0.03)], [0.01, 0.012, 0.004], hot, 5, smooth=False, steps=4)
    return out


def script():
    glassy = mat("gem", "22303f", light="a8c8e0")
    out = lathe([(0.001, -0.36), (0.18, -0.36), (0.2, -0.33), (0.19, -0.2), (0.11, -0.13), (0.1, -0.08), (0.13, -0.07), (0.13, -0.05), (0.09, -0.05)], glassy, 8, sharp=20)
    out += lathe([(0.105, -0.1), (0.12, -0.095), (0.12, -0.08), (0.105, -0.075)], brass(), 24) + ball(0.09, char(), (0, 0, -0.06), 16, (1, 1, 0.15))
    move(out, (0.1, 0, 0))
    vane = cloth("d8e4ea", "twill", 0.008, shade="4a6a80", light="ffffff")
    spine = curve([(0.09, -0.02, -0.12), (0.0, -0.03, 0.12), (-0.13, -0.03, 0.3), (-0.33, -0.02, 0.44)], 50)
    out += tube(spine, [0.012, 0.009, 0.003], ivory(), 8, smooth=False)
    for i in range(17, 49):
        t = (i - 17) / 32
        w = 0.12 * math.sin(math.pi * (0.15 + 0.8 * t)) ** 0.7
        p = spine[i]
        for k in (-1, 1):
            out += tube([tuple(p), (p[0] + k * w * 0.55 - 0.03, p[1], p[2] + k * w * 0.35 + 0.02), (p[0] + k * w * 0.8 - 0.08, p[1] - 0.02, p[2] + k * w * 0.55 + 0.03)], [(0.013, 0.003), (0.012, 0.003), (0.003, 0.002)], vane, 6, side=(0, 0, 1), steps=8)
    return out


# Gnome rogue -------------------------------------------------------------
def cuts():
    a, b = WEAPONS["dagger"](1), WEAPONS["dagger"](1)
    return held(a, 40, (-0.13, 0.03, -0.15)) + held(b, -40, (0.13, -0.05, -0.15), turned=75)


def fester():
    out = held(WEAPONS["dagger"](2), 222, (0.12, 0, 0.14), 1.1)
    for x, z, r in ((-0.14, -0.13, 0.035), (-0.03, -0.09, 0.028), (-0.2, -0.33, 0.03), (0.03, -0.02, 0.022)):
        out += drop(r, venom(), (x, -0.06, z), long=3.2)
    out += move(lathe([(0.001, 0.01), (0.1, 0.006), (0.13, -0.01), (0.001, -0.012)], venom(), 28), (-0.19, 0, -0.42))
    return out


def low():
    m = hide("4a2f22")
    out = tube([(0.24, 0, -0.32), (0.08, 0, -0.1), (-0.02, 0, 0.04), (-0.16, 0, 0.22)], [0.036, 0.04, 0.062, 0.12], m, 24, steps=34, sharp=70)
    out += ball(0.12, m, (-0.17, 0, 0.235), 26, (1, 1, 1.05))
    seam = curve([(0.05, -0.05, -0.05), (-0.06, -0.09, 0.08), (-0.16, -0.125, 0.22), (-0.21, -0.1, 0.31)], 14)
    out += [x for p in seam for x in tube([(p[0] - 0.02, p[1] + 0.003, p[2] - 0.016), (p[0] + 0.02, p[1] + 0.003, p[2] + 0.016)], [0.006], rope(), 6)]
    out += [x for i in range(9) for x in move(tube([(math.cos(a) * 0.046, math.sin(a) * 0.046, 0) for a in np.linspace(0, TAU, 20, endpoint=False)], [0.012], hide("7a4526"), 6, closed=True, smooth=False), (0.21 - i * 0.017, 0, -0.28 + i * 0.024), (0, -36, 0))]
    out += tube([(0.25, 0, -0.32), (0.36, 0, -0.28), (0.36, 0, -0.12), (0.24, 0, -0.18)], [0.011], hide("7a4526"), 8)
    for x, z, r, a in ((-0.34, 0.28, 0.085, 0), (-0.28, 0.42, 0.06, 25), (-0.36, 0.13, 0.045, 10)):
        out += spark((x, -0.05, z), r, sun(3), 5, a)
    return out


def smoke_():
    out = ball(0.15, mat("stone", "3a3a42", light="a8a8b8"), (0.0, -0.12, -0.2), 34)
    out += move(loop(0.152, 0.013, brass()), (0, -0.12, -0.2), (70, 0, 20))
    out += lathe([(0.045, -0.07), (0.05, -0.03), (0.035, -0.02)], brass(), 18, at=(0, -0.12, 0.0))
    out += tube([(0, -0.12, -0.03), (0.03, -0.14, 0.06), (0.1, -0.15, 0.09)], [0.011], rope(), 7) + ball(0.026, sun(6), (0.11, -0.155, 0.1), 12)
    for i, (x, z, r) in enumerate(((-0.24, -0.16, 0.13), (0.25, -0.18, 0.12), (-0.18, 0.03, 0.15), (0.18, 0.05, 0.14), (0.0, 0.13, 0.17), (-0.13, 0.25, 0.12), (0.13, 0.27, 0.11), (-0.01, 0.36, 0.1))):
        out += ball(r, smoke("5f6470"), (x, 0.1, z), 28, (1.05, 0.8, 0.95), rough=0.045, freq=9)
    return out


def seam():
    out = scales(lambda u, v: (0.34 * (2 * u - 1), 0.08 * (2 * u - 1) ** 2, 0.34 - 0.68 * v), 5, 6, (0.155, 0.17), steel(), 0.012, 0.5)
    out += card([(-0.33, -0.33), (0.33, -0.33), (0.33, 0.33), (-0.33, 0.33)], 0.02, hide("3a2418"), (0, 0.07, 0))
    out += move(ball(0.075, char(), squash=(0.45, 0.3, 1.0)), (-0.04, -0.035, -0.02), (0, 30, 0))
    pin = tube([(0, 0, -0.02), (0, 0, 0.3)], [0.004, 0.017], bright(), 10) + lathe([(0.02, 0.29), (0.034, 0.3), (0.034, 0.31), (0.02, 0.32)], brass(), 16) + tube([(0, 0, 0.31), (0, 0, 0.42), (0, 0, 0.55)], [0.026, 0.042, 0.03], mat("wood", "7a2a20", light="e08a6a"), 16)
    return out + move(pin, (-0.04, -0.06, -0.02), (38, 42, 0))


def rush():
    out = drop(0.2, mat("gem", "c0182a", shade="4a0010", light="ffb0a0", glow="b01020", power=0.7), (0, 0, -0.08), long=2.9)
    out += move(ball(0.05, mat("stone", "ffe8e0", glow="ffc8b8", power=1.6), squash=(0.55, 0.2, 1.2)), (-0.085, -0.175, -0.03), (0, 24, -20))
    for k in (-1, 1):
        for i in range(3):
            x = k * (0.25 + 0.06 * i)
            z = 0.12 - i * 0.12
            out += tongue([(k * 0.13, 0.05, z - 0.18), (x, 0.03, z - 0.08), (x + k * 0.02, 0.0, z + 0.13)], 0.026, mat("stone", "e03a2a", glow="e02a18", power=1.8))
    return out


def throat():
    body = move(blade([(0.0, -0.03), (0.25, -0.09), (0.5, -0.08), (0.62, 0.02)], [(0.0, 0.03), (0.25, 0.02), (0.5, 0.05), (0.62, 0.03)], 0.018, steel(), bright(), single=True, fuller=0.3), (0, 0, 0))
    handle = tube([(0, 0, 0.02), (0, 0.03, -0.2), (0, -0.02, -0.42)], [(0.02, 0.034), (0.022, 0.04), (0.018, 0.03)], ivory(), 14)
    pin = [x for z, y in ((-0.02, 0.0), (-0.36, 0.0)) for x in rivet((-0.02, y, z), 0.016, brass())]
    move(body, turn=(24, 0, 0))
    out = held(body + handle + pin, 50, (-0.05, 0, -0.06), 1.0)
    out += tube([(-0.12, -0.06, 0.18), (0.06, -0.06, 0.27), (0.25, -0.06, 0.25)], [(0.003, 0.003), (0.02, 0.01), (0.003, 0.003)], gore(), 10)
    return out + drop(0.03, gore(), (0.05, -0.07, 0.14), long=3.2) + drop(0.022, gore(), (0.15, -0.07, 0.08), long=3)


def whet():
    slab_ = crumple(card([(-0.34, -0.09), (0.34, -0.09), (0.34, 0.07), (-0.34, 0.07)], 0.2, rock("7d828a", light="d8dce0"), bevel=0.016), 0.005, 14)
    out = move(slab_, (0, 0, -0.16)) + card([(-0.4, -0.13), (0.4, -0.13), (0.4, -0.02), (-0.4, -0.02)], 0.3, walnut(), (0, 0, -0.2), bevel=0.014)
    out += held(WEAPONS["dagger"](1), 72, (-0.24, -0.02, 0.02), 1.05)
    for i in range(9):
        a = math.radians(20 + i * 17)
        r = 0.12 + 0.06 * (i % 3)
        out += tube([(0.16 + 0.05 * math.cos(a), -0.1, 0.05 + 0.05 * math.sin(a)), (0.16 + r * math.cos(a), -0.12, 0.05 + r * math.sin(a))], [0.007, 0.001], sun(5), 6)
    return out


def vial():
    out = []
    prof = [(0.001, -0.3), (0.075, -0.3), (0.09, -0.27), (0.09, 0.05), (0.04, 0.12), (0.038, 0.2), (0.055, 0.215), (0.055, 0.235)]
    for x, a, fill, y in ((-0.13, -14, venom(), 0.04), (0.12, 12, mat("wet", "9a3ab0", shade="2c0a3a", light="f0b0ff", glow="8a2aa8", power=0.6), -0.05)):
        got = lathe([(0.001, -0.29), (0.08, -0.285), (0.082, 0.0), (0.001, 0.0)], fill, 28)
        got += lathe(prof, glass("e0f0e8"), 28, sharp=60) + cork(0.225, 0.042)
        got += [q for i in range(3) for q in tube([(math.cos(b) * 0.045, math.sin(b) * 0.045, 0.14 + i * 0.018) for b in np.linspace(0, TAU, 22, endpoint=False)], [0.0085], rope(), 6, closed=True, smooth=False)]
        got += [q for i in range(4) for q in ball(0.012 + 0.005 * (i % 2), mat("wet", "f0ffd0", glow="d0f0a0", power=0.6), (0.03 * math.cos(i * 2), -0.07, -0.2 + 0.05 * i), 10)]
        out += move(got, (x, y, 0), (0, a, 0))
    return out


def wind():
    leather = hide("7a3a26")
    shape = lambda s: [(0.0, -0.26 * s), (0.13 * s, -0.2 * s), (0.2 * s, 0.0), (0.15 * s, 0.17 * s), (0.04 * s, 0.24 * s), (-0.04 * s, 0.24 * s), (-0.15 * s, 0.17 * s), (-0.2 * s, 0.0), (-0.13 * s, -0.2 * s)]
    out = []
    for y, tilt in ((-0.11, 9), (0.11, -9)):
        got = card(curve(shape(1.1), 60, True), 0.035, ash(), bevel=0.01)
        got += tube([(0, 0, 0.24), (0, 0, 0.44)], [(0.032, 0.02), (0.042, 0.024)], ash(), 12)
        out += move(got, (0, y, 0), (tilt, 0, 0))
    for i in range(5):
        s = 1.02 - 0.05 * (i % 2)
        out += move(card(curve(shape(s), 60, True), 0.034, leather, bevel=0.015), (0, -0.08 + i * 0.04, 0), (9 - i * 4.5, 0, 0))
    out += lathe([(0.055, -0.26), (0.03, -0.33), (0.02, -0.45), (0.028, -0.46)], brass(), 20)
    for a in np.linspace(0, TAU, 14, endpoint=False):
        out += rivet((0.185 * math.cos(a), -0.135 + 0.02 * math.sin(a), 0.2 * math.sin(a) - 0.01), 0.013, brass(), (0, -1, 0))
    move(out, turn=(0, 0, -38))
    move(out, (0.06, 0, 0.06), (0, 40, 0))
    for k in (-1, 0, 1):
        out += tongue([(-0.27, 0, -0.29), (-0.33 + 0.05 * k, 0, -0.36 - 0.05 * k), (-0.42 + 0.1 * k, 0, -0.42 - 0.1 * k)], 0.014, smoke("c4d8dc"))
    return out


def shade():
    m = mat("silk", "2c2a38", shade="08070e", light="8a88a8")

    def place(u, v):
        x = 2 * u - 1
        top, low = 0.13 + 0.06 * abs(x) ** 1.5, -0.13 + 0.12 * abs(x) ** 2.2
        nose = -0.06 * math.exp(-((x / 0.14) ** 2)) * (1 if v > 0.4 else 0.5)
        z = top + (low - top) * v - 0.05 * math.exp(-((x / 0.12) ** 2)) * v
        return (0.38 * x, -0.12 + 0.24 * x * x + nose, z)

    out = right_way(shell(place, 46, 16, 0.014, m, sharp=70))
    for k in (-1, 1):
        cx = 0.5 + k * 0.2
        ring = [(cx + 0.088 * math.cos(a), 0.4 + 0.17 * math.sin(a) + k * 0.05 * math.cos(a) * -1) for a in np.linspace(0, TAU, 30, endpoint=False)]
        pts = [np.array(place(u, v)) + (0, -0.006, 0) for u, v in ring]
        mid = np.mean(pts, 0)
        out += make([mid, *pts], [(0, 1 + i, 1 + (i + 1) % 30) for i in range(30)], char(), 80)
        out += tube([tuple(p) for p in pts], [0.009], mat("steel", "6f7486", light="d8dcf0"), 7, closed=True, smooth=False)
        out += tube([(k * 0.37, 0.1, 0.12), (k * 0.45, 0.16, 0.0), (k * 0.38, 0.12, -0.16), (k * 0.44, 0.1, -0.32)], [(0.03, 0.006), (0.026, 0.005), (0.03, 0.005), (0.012, 0.004)], silk("6b1c24"), 8)
    return out


def twist():
    return held(WEAPONS["dagger"](3), 222, (0.1, 0, 0.1), 1.05) + [x for i in range(2) for x in tube([((0.17 + 0.07 * i) * math.cos(a) - 0.1, 0.06 * math.sin(a), -0.1 - 0.06 * i + 0.055 * math.sin(a)) for a in np.linspace(-2.6, 0.9, 26)], [0.002, 0.013, 0.004], mat("wet", "d8402c", glow="c02a18", power=1), 8, smooth=False)]


def brew():
    out = lathe([(0.001, -0.18), (0.15, -0.17), (0.23, -0.06), (0.22, 0.06), (0.16, 0.12), (0.2, 0.15), (0.17, 0.155), (0.14, 0.11)], bronze(), 40, smooth=40, sharp=60)
    out += move(broth("6a9a24", "e0ff9a", 0.155, 0.11, glow="5a8a14", power=0.8), (0, 0, 0))
    for x, y, rng in scatter(8, 0.12, 6):
        out += ball(0.018 + 0.028 * rng.random(), venom(), (x, y, 0.13), 14, (1, 1, 0.85))
    out += tube([(-0.17, 0, 0.12), (-0.2, 0, 0.33), (0, 0, 0.42), (0.2, 0, 0.33), (0.17, 0, 0.12)], [0.013], iron(), 8)
    for i, a in enumerate((3.6, 4.6, 5.6)):
        out += drop(0.026, venom(), (0.21 * math.cos(a), 0.21 * math.sin(a), 0.02 - 0.05 * i), long=3.4)
    for i in range(3):
        x = -0.08 + i * 0.08
        out += tongue([(x, 0, 0.16), (x - 0.04, 0, 0.24), (x + 0.03, 0, 0.31)], 0.02, smoke("9ab07a"))
    return out + blaze(0.34, (0, -0.02, -0.33), 8, 1.6)


def leech():
    m = mat("wet", "a81820", shade="3a0408", light="ff8a78")
    gold = golden()

    def place(u, v):
        x, z = 2 * u - 1, 1 - 2 * v
        w = 0.29 * max(0.02, 1 - abs(z * 0.985) ** (2.6 if z < 0 else 4)) ** 0.5
        return (x * w, -0.17 * math.cos(x * 1.35) * (1 - 0.35 * z * z) - 0.04 * math.exp(-(x / 0.16) ** 2 - ((z + 0.02) / 0.3) ** 2), z * 0.36)

    out = right_way(shell(place, 40, 40, 0.018, m, sharp=70))
    for k in (-1, 1):
        eye_ = [(0.5 + k * (0.2 + 0.1 * math.cos(a)), 0.36 + 0.055 * math.sin(a) - 0.05 * math.cos(a)) for a in np.linspace(0, TAU, 24, endpoint=False)]
        pts = [np.array(place(u, v)) + (0, -0.005, 0) for u, v in eye_]
        out += make([np.mean(pts, 0), *pts], [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)], char(), 80)
        out += tube([tuple(np.array(place(0.5 + k * u, v)) + (0, -0.012, 0)) for u, v in ((0.06, 0.28), (0.2, 0.2), (0.36, 0.24))], [0.008, 0.022, 0.006], gold, 10)
        out += horn([(k * 0.2, -0.06, 0.28), (k * 0.27, -0.09, 0.38), (k * 0.25, -0.12, 0.47)], 0.04, ivory(), 3)
    grin = [(0.5 + 0.29 * math.sin(t), 0.66 - 0.0 + 0.13 * (1 - (t / 1.3) ** 2)) for t in np.linspace(-1.3, 1.3, 22)]
    lips = [(0.5 + 0.29 * math.sin(t), 0.64 + 0.03 * (1 - (t / 1.3) ** 2)) for t in np.linspace(1.3, -1.3, 22)]
    pts = [np.array(place(u, v)) + (0, -0.006, 0) for u, v in grin + lips]
    n_ = len(grin)
    out += make(pts, [(i, i + 1, 2 * n_ - 2 - i, 2 * n_ - 1 - i) for i in range(n_ - 1)], char(), 80)
    for i in range(2, n_ - 2, 2):
        a, b = pts[2 * n_ - 1 - i], pts[i]
        out += tube([tuple(a + (0, -0.008, 0)), tuple(a + (b - a) * 0.75 + (0, -0.01, 0))], [(0.017, 0.01), (0.008, 0.006)], ivory(), 8, side=(1, 0, 0))
    out += tube([tuple(p + (0, -0.006, 0)) for p in pts], [0.009], gold, 8, closed=True, smooth=False)
    return move(out, turn=(0, 0, -12))


def nimble():
    out = []
    bone, pit = mat("bone", "ece0c4", shade="8a7450", light="ffffff"), mat("cloth", "1c1418")
    spots = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 5: [(-1, -1), (-1, 1), (0, 0), (1, 1), (1, -1)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
    for at, turn_, faces in (((-0.15, 0.03, -0.1), (0, 0, 24), (5, 6, 3)), ((0.17, -0.06, 0.06), (22, -30, -28), (6, 2, 1))):
        s = 0.15
        die = card([(-s, -s), (s, -s), (s, s), (-s, s)], 2 * s, bone, bevel=0.035)
        for f, n_ in enumerate(faces):
            for a, b in spots[n_]:
                p = (a * 0.075, b * 0.075)
                at_ = ((p[0], -s - 0.001, p[1]), (p[0], p[1], s + 0.001), (s + 0.001, p[0], p[1]))[f]
                sq = ((1, 0.25, 1), (1, 1, 0.25), (0.25, 1, 1))[f]
                die += ball(0.026, pit, at_, 14, sq)
        out += move(die, at, turn_)
    for x, y, a in ((-0.3, -0.2, 10), (0.08, -0.26, -8), (0.3, -0.12, 14)):
        out += move(lathe([(0.001, -0.012), (0.075, -0.012), (0.082, 0), (0.075, 0.012), (0.06, 0.007), (0.001, 0.008)], golden(), 30), (x, y, -0.25), (a, 0, 0))
    return out


# Extras for the interface ------------------------------------------------
def spellbook():
    out = tome(hide("5a2030"), 0.52, 0.66, 0.17, golden())
    out += loop(0.12, 0.014, golden(), (-0.02, -0.105, 0.0)) + move(gem(0.06, mat("gem", "4fb8d8", shade="1a4a8a", light="f0ffff", glow="2a8ab8", power=0.8), 1.2), (-0.02, -0.11, 0))
    for i in range(8):
        a = TAU * i / 8
        out += tube([(-0.02 + 0.13 * math.cos(a), -0.103, 0.13 * math.sin(a)), (-0.02 + 0.18 * math.cos(a), -0.102, 0.18 * math.sin(a))], [0.01, 0.003], golden(), 6)
    out += tube([(0.1, 0.0, -0.31), (0.12, -0.02, -0.4), (0.09, -0.02, -0.46)], [(0.022, 0.005)], silk("a81c1c"), 8)
    return move(out, turn=(8, 6, 28))


def academy():
    out = held(WEAPONS["sword"](1), 40, (-0.26, 0.08, -0.3), 0.82) + held(WEAPONS["staff"](2), -40, (0.05, 0.12, -0.07), 0.56)
    shield_, _ = heater(mat("steel", "7a3028", light="e08a6a"), golden(), 0.4, 0.48)
    return out + move(shield_ + spark((0, -0.05, 0.05), 0.12, golden(), 8), (0, -0.06, -0.02))


# Id, maker, tilt of the camera and how far the item is turned.
PICTURES = {
    "jeer": (jeer, (0, 8, 0)), "gash": (gash, (-14, 8, 6)), "brace": (brace, (-24, 6, 6)), "hobble": (hobble, (0, 14, 0)), "knock": (knock, (0, 6, 0)), "warcry": (warcry, (0, 26, -6)), "finish": (finish, (0, 8, 0)),
    "hide": (hide_talent, (-18, 8, 0)), "hands": (fist, (-28, 8, 8)), "voice": (voice, (0, 0, 0)), "boil": (boil, (0, 20, 0)), "scars": (scars, (-18, 4, 4)), "edge": (edge, (0, 0, 0)), "unbroken": (unbroken, (-22, 8, 8)), "drill": (drill, (0, 0, 0)),
    "stream": (stream, (0, 12, 0)), "lash": (lash, (0, 6, 0)), "bark": (bark, (-16, 6, 8)), "rain": (rain, (0, 4, 0)), "hex": (hex_, (-14, 4, 0)), "spring": (spring, (0, 34, 0)), "tide": (tide, (0, 6, 0)),
    "herbs": (herbs, (0, 24, 0)), "pool": (pool, (0, 40, 0)), "roots": (roots, (0, 4, 0)), "quiet": (quiet, (-24, 12, 0)), "soothe": (soothe, (-22, 22, 0)), "coals": (coals, (0, 24, 0)), "elders": (elders, (-20, 4, 0)), "river": (river, (-24, 8, 0)),
    "barb": (barb, (0, 0, 0)), "mark": (mark, (-18, 6, 0)), "twin": (twin, (0, 0, 0)), "snare": (snare, (-14, 34, 0)), "breath": (breath, (0, 0, 0)), "leaves": (leaves, (0, 0, 0)), "seeker": (seeker, (-10, 6, 0)),
    "eye": (eye, (0, 0, 0)), "string": (string, (0, 16, 0)), "quiver": (quiver, (0, 8, 0)), "padded": (padded, (-24, 12, 0)), "heads": (heads, (-12, 0, 0)), "patience": (patience, (-10, 8, 0)), "oneshot": (oneshot, (0, 0, 0)), "pack": (pack, (0, 4, 0)),
    "rebuke": (rebuke, (-14, 6, 0)), "prayer": (prayer, (0, 20, 0)), "vow": (vow, (0, 10, 0)), "toll": (toll, (0, -6, 0)), "hallow": (hallow, (0, 0, 0)), "shelter": (shelter, (0, 4, 0)), "grace": (grace, (0, 16, 0)),
    "plate": (plate_talent, (-24, 8, 6)), "faith": (faith, (-14, 8, 0)), "oath": (oath, (-10, 8, 0)), "candle": (candle, (0, 16, 0)), "anvil": (anvil, (-24, 16, 0)), "judge": (judge, (0, 8, 0)), "bulwark": (bulwark, (0, 10, 0)), "wing": (roof, (0, 6, 0)),
    "cinder": (cinder, (0, 0, 0)), "lance": (lance, (0, 0, 0)), "rime": (rime, (-14, 10, 34)), "stars": (stars, (0, 0, 0)), "freeze": (freeze, (-20, 12, 0)), "clear": (clear, (0, 8, 0)), "comet": (comet, (0, 0, 0)),
    "study": (study, (-20, 14, 0)), "vessel": (vessel, (0, 8, 12)), "kindling": (kindling, (0, 10, 8)), "hush": (hush, (0, 10, 0)), "focus": (focus, (-12, 6, 0)), "frost": (frost, (0, 0, 0)), "overload": (overload, (0, 0, 0)), "script": (script, (0, 12, 0)),
    "cuts": (cuts, (0, 0, 0)), "fester": (fester, (0, 0, 0)), "low": (low, (0, 0, 0)), "smoke": (smoke_, (0, 0, 0)), "seam": (seam, (-14, 0, 0)), "rush": (rush, (0, 0, 0)), "throat": (throat, (0, 0, 0)),
    "whet": (whet, (0, 18, 0)), "vial": (vial, (0, 8, 0)), "wind": (wind, (0, 0, 0)), "shade": (shade, (-16, 6, 0)), "twist": (twist, (0, 0, 0)), "brew": (brew, (0, 22, 0)), "leech": (leech, (-10, 4, 0)), "nimble": (nimble, (0, 24, 0)),
    "spellbook": (spellbook, (0, 0, 0)), "academy": (academy, (0, 0, 0)),
}
