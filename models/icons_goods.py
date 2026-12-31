"""Food, potions, enchants, materials and places. These exist only as pictures, so
they use as many triangles as they like. Fronts look to -Y and +Z is up."""

import math, random
import numpy as np
from gear_kit import *
from gear_weapons import brass, bright, bronze, dark, golden, hide, iron, ivory, steel
from gear_worn import cloth, facing, on, right_way, round_, silk, star

import bpy


def food(c, shade=None, light=None, **k):
    return mat("food", c, shade=shade, light=light, **k)


def crust(c="c07a35"):
    return food(c, shade="5a2810", light="f0c078")


def scatter(count, wide, seed=1, deep=None):
    """Evenly spread places in a circle."""
    rng = random.Random(seed)
    for i in range(count):
        r = math.sqrt((i + 0.5) / count) * wide
        a = i * 2.39996 + rng.uniform(-0.25, 0.25)
        yield math.cos(a) * r, math.sin(a) * r * (deep or 1), rng


def leaf(long, wide, m, bend=0.25, fold=0.2, thick=0.003):
    """A leaf from the origin along +Z, its face to -Y."""

    def place(u, v):
        w = wide * math.sin(math.pi * v**0.75) * (1 - 0.15 * v) + 0.001
        x = (2 * u - 1) * w
        ribs = 0.05 * wide * math.sin(v * 40 + abs(2 * u - 1) * 5)
        return (x, -bend * long * v**2 + abs(2 * u - 1) * w * fold + ribs, long * v)

    return right_way(shell(place, 11, 18, thick, m, sharp=70)) + tube([(0, -bend * long * t**2 - 0.002, long * t) for t in np.linspace(0, 0.95, 8)], [wide * 0.07, wide * 0.02], m, 6)


# Food
def slashes(places, m, r=0.03):
    # Sunk into the crust, so only a soft ridge shows.
    low = lambda p: (p[0], p[1], p[2] - 0.003)
    return [x for a, b, c in places for x in tube([low(a), low(b), low(c)], [(0.002, 0.002), (r, r * 0.35), (0.002, 0.002)], m, 10, side=(1, 0, 0))]


def dough(points, r, m, rough=0.012, seg=30, flat=0.8):
    return crumple(tube(points, [(r * 0.25, r * 0.2), (r * 0.8, r * flat * 0.8), (r, r * flat), (r, r * flat), (r * 0.8, r * flat * 0.8), (r * 0.25, r * 0.2)], m, seg, steps=30, side=(0, 1, 0), sharp=80), rough, 9)


def loaf(rank):
    crumb = food("efd19a", shade="b07a3c", light="fff2cf")
    if rank == 0:
        out = dough([(-0.3, 0, 0), (0, 0, 0.02), (0.3, 0, 0)], 0.17, crust("a8662c"))
        out += slashes([((-0.18 + i * 0.14, -0.1, 0.1), (-0.12 + i * 0.14, -0.02, 0.155), (-0.06 + i * 0.14, 0.08, 0.13)) for i in range(3)], crumb)
        seeds = []
        for x, y, rng in scatter(70, 0.25, 4, 0.42):
            z = 0.14 * math.sqrt(max(0, 1 - (x / 0.31) ** 2 - (y / 0.17) ** 2))
            seeds += ball(0.0115, food(rng.choice(["e8d5a0", "3a2a1c", "d9b870"])), (x, y - 0.012, z + 0.012), 6, (1.5, 0.8, 0.6))
        return out + seeds
    if rank == 1:
        # Round, floured, scored with a cross.
        out = crumple(lathe([(0.02, -0.12), (0.2, -0.115), (0.265, -0.05), (0.25, 0.05), (0.16, 0.13), (0.01, 0.155)], food("8c5526", shade="42200e", light="dcb27c"), 40, smooth=26, sharp=80), 0.012, 8)
        cut = [((-0.2, 0, 0.1), (0, 0, 0.165), (0.2, 0, 0.1)), ((0, -0.2, 0.1), (0.01, 0, 0.165), (0, 0.2, 0.1))]
        cuts = [x for a, b, c in cut for x in tube([a, b, c], [(0.004, 0.004), (0.026, 0.014), (0.004, 0.004)], crumb, 10)]
        ear = lathe([(0.0, 0), (0.012, 0.012), (0.009, 0.045), (0.0, 0.055)], food("e2b04a"), 8)
        ears = [x for i in range(6) for s in (-1, 1) for x in move(copy(ear), (0.25 - i * 0.038, -0.22 + i * 0.006, -0.105 + i * 0.012), (0, -60 + s * 24, 0), 1.3)]
        for o in ear:
            bpy.data.objects.remove(o)
        return out + cuts + ears + tube([(0.36, -0.22, -0.13), (0.05, -0.2, -0.05)], [0.0055], food("c79a3c"), 6)
    if rank == 2:
        glaze = mat("wet", "c9772a", shade="6b2f0e", light="ffd68a")
        out = []
        for k in range(3):
            pts = [(-0.34 + 0.68 * t, 0.082 * math.sin(t * 13 + k * TAU / 3) * (1 - 0.6 * abs(2 * t - 1) ** 3), 0.05 * math.cos(2 * (t * 13 + k * TAU / 3)) * (1 - abs(2 * t - 1) ** 3)) for t in np.linspace(0, 1, 34)]
            out += crumple(tube(pts, [0.03, 0.075, 0.09, 0.09, 0.075, 0.03], glaze, 18, steps=70, smooth=True, sharp=80), 0.004, 20)
        return out
    if rank == 3:
        out = crumple(lathe([(0.02, -0.13), (0.22, -0.12), (0.285, -0.04), (0.26, 0.08), (0.15, 0.165), (0.01, 0.185)], crust("b46a2a"), 44, smooth=26, sharp=80), 0.01, 8)
        # Wheat ears scored into the top.
        marks = []
        for i in range(7):
            t = i / 6
            for s in (-1, 1):
                x, y = -0.13 + 0.26 * t, 0.0
                h = lambda a, b: 0.178 * math.sqrt(max(0.02, 1 - (a * a + b * b) / 0.082)) + 0.012
                b = (x + 0.05, s * 0.075)
                marks += tube([(x, y, h(x, y)), ((x + b[0]) / 2, b[1] * 0.6, h((x + b[0]) / 2, b[1] * 0.6)), (*b, h(*b))], [(0.004, 0.003), (0.0155, 0.008), (0.003, 0.003)], crumb, 8)
        return out + marks + tube([(-0.2, 0, 0.13), (0, 0, 0.192), (0.18, 0, 0.145)], [(0.004, 0.004), (0.012, 0.007), (0.004, 0.004)], crumb, 8)
    # Brioche in a fluted tin with a golden top and sugar pearls.
    tin = round_([(0.17, -0.15), (0.21, -0.04), (0.265, 0.05)], 1, 1, fold=lambda u, t: 0.012 * math.sin(u * TAU * 16))
    out = shell(tin, 96, 6, 0.008, bronze(), True, sharp=70)
    glaze = mat("wet", "dc8a2c", shade="7a340e", light="ffe09a", glow="8a3a08", power=0.25)
    for i in range(8):
        a = TAU * i / 8
        out += crumple(ball(0.112, glaze, (math.cos(a) * 0.155, math.sin(a) * 0.155, 0.075), 18, (1, 1, 0.95)), 0.005, 14)
    out += crumple(ball(0.15, glaze, (0, 0, 0.14), 24, (1, 1, 0.92)), 0.006, 12)
    for x, y, rng in scatter(26, 0.13, 3):
        out += ball(0.0095, food("fff6e0"), (x, y - 0.02, 0.14 + 0.138 * math.sqrt(max(0, 1 - (x * x + y * y) / 0.0225)) + 0.004), 6)
    return out


def bowl(m, wide=0.3, tall=0.2, foot=None, lip=None):
    out = lathe([(0.001, -tall), (wide * 0.42, -tall), (wide * 0.44, -tall * 0.9), (wide * 0.8, -tall * 0.55), (wide * 0.98, -0.02), (wide * 1.02, 0.02), (wide * 0.96, 0.025), (wide * 0.9, -0.03)], m, 48, smooth=30, sharp=60)
    if lip:
        out += tube([(math.cos(a) * wide * 1.0, math.sin(a) * wide * 1.0, 0.02) for a in np.linspace(0, TAU, 48, endpoint=False)], [0.0125], lip, 10, closed=True, smooth=False)
    return out


def chunks(count, wide, z, colors, r=0.045, seed=2, squash=(1, 1, 0.7)):
    out = []
    for i, (x, y, rng) in enumerate(scatter(count, wide, seed)):
        got = crumple(ball(r * rng.uniform(0.8, 1.15), food(colors[i % len(colors)]), seg=12, squash=squash), r * 0.2, 1.2 / r)
        out += move(got, (x, y, z + rng.uniform(-0.01, 0.01)), (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 180)))
    return out


def broth(c, light, wide, z=-0.02, **k):
    return crumple(lathe([(wide, z), (wide * 0.6, z + 0.006), (0.001, z + 0.008)], mat("wet", c, light=light, **k), 40, sharp=80), 0.006, 14)


def sprigs(count, wide, z, c="5f8f35", size=0.06, seed=5):
    m = mat("cloth", c, shade="1f3d14", light="b9d86a")
    out = []
    for x, y, rng in scatter(count, wide, seed):
        out += move(leaf(size, size * 0.3, m, 0.3), (x, y, z), (rng.uniform(50, 80), 0, rng.uniform(0, 360)))
    return out


def spoon(m, at=(0.12, 0.05, 0.02), turn=(-8, 38, 0)):
    out = tube([(0, 0, -0.06), (0, 0.006, 0.1), (0, 0, 0.28), (0, -0.012, 0.36)], [(0.012, 0.007), (0.01, 0.007), (0.013, 0.007), (0.02, 0.008)], m, 10, steps=18)
    return move(out, at, turn)


def stew(rank):
    if rank == 0:
        return bowl(mat("wood", "8a5a33", stretch=(1, 1, 5)), 0.3, 0.19) + broth("8a4a1e", "d9944a", 0.275) + chunks(13, 0.2, 0.0, ["d9a050", "a85a28", "e0c070", "c9602a"], 0.05) + sprigs(5, 0.17, 0.035) + spoon(mat("wood", "a5743f"))
    if rank == 1:
        clay = mat("stone", "a2593a", shade="451c12", light="e0a27a")
        band = lathe([(0.255, -0.1), (0.285, -0.075), (0.285, -0.06), (0.27, -0.05)], mat("stone", "e0cba0"), 48)
        return bowl(clay, 0.3, 0.22) + band + broth("b87838", "f0c888", 0.275) + chunks(8, 0.19, 0.005, ["9a5a35", "a86a42"], 0.062) + chunks(8, 0.2, 0.012, ["e88a2c", "f0dca8"], 0.036, 9, (1, 1, 1)) + sprigs(6, 0.18, 0.035, "4f8a3a") + both(tube([(-0.29, 0, -0.02), (-0.36, 0, -0.03), (-0.35, 0, -0.1), (-0.27, 0, -0.11)], [0.018], clay, 10))
    if rank == 2:
        pot = lathe([(0.001, -0.24), (0.16, -0.235), (0.27, -0.16), (0.295, -0.06), (0.255, 0.01), (0.275, 0.035), (0.25, 0.035), (0.235, -0.02)], iron(), 48, smooth=34, sharp=60)
        handle = tube([(-0.28, 0, 0.0), (-0.3, 0.02, 0.16), (-0.13, 0.04, 0.32), (0.13, 0.04, 0.32), (0.3, 0.02, 0.16), (0.28, 0, 0.0)], [0.011], iron(), 10, steps=40)
        feet = around(ball(0.035, iron(), (0.15, 0, -0.25), 12, (1, 1, 1.3)), 3, 30)
        return pot + handle + feet + broth("a82a12", "ff8a3a", 0.245) + chunks(12, 0.18, 0.004, ["d8321c", "e8a02c", "c9281a", "7fa832"], 0.046) + [x for i in range(3) for x in tube([(-0.12 + i * 0.1, -0.08 + i * 0.04, 0.035), (-0.06 + i * 0.1, -0.1 + i * 0.04, 0.06), (0.01 + i * 0.09, -0.06 + i * 0.04, 0.04)], [0.004, 0.022, 0.026, 0.018, 0.003], mat("wet", ["d3200f", "e87a14", "d3200f"][i]), 10)]
    if rank == 3:
        silver = mat("steel", "c9d0d8", shade="4d5566")
        return bowl(silver, 0.31, 0.19, lip=golden()) + lathe([(0.15, -0.24), (0.14, -0.22), (0.07, -0.2), (0.13, -0.18)], golden(), 36) + both(tube([(-0.3, 0, 0.0), (-0.38, 0, 0.05), (-0.41, 0, -0.03), (-0.33, 0, -0.1), (-0.26, 0, -0.1)], [0.016, 0.014, 0.016], golden(), 10)) + broth("7a2f1c", "d9803a", 0.285) + chunks(11, 0.2, 0.004, ["8a3a20", "e0a848", "6a2a1a", "f0d890"], 0.055) + sprigs(8, 0.19, 0.04, "6a9a3a") + chunks(9, 0.2, 0.035, ["a01830"], 0.019, 11, (1, 1, 1))
    night = mat("stone", "2f3148", shade="0d0d1a", light="8890c0")
    fire = mat("wet", "ff8a1f", light="ffe08a", glow="ff6a10", power=1.3)
    stars = [x for i, (a, b, r) in enumerate([(-0.12, -0.06, 0.05), (0.09, -0.11, 0.04), (0.02, 0.07, 0.045), (-0.03, -0.17, 0.03), (0.17, 0.02, 0.035)]) for x in move(star(r, food("fff0b8", glow="ffd060", power=1.0), 5, 0.016, 0.45), (a, b, 0.012), (0, 90, i * 31))]
    return bowl(night, 0.3, 0.2, lip=golden()) + broth("d8541a", "ffc04a", 0.275, glow="ff5a10", power=0.5) + chunks(9, 0.19, 0.0, ["b8381a", "e88a2a", "8a2414"], 0.05) + stars + around(move(facing(star(0.026, golden(), 5, 0.006, 0.45)), (0, -0.258, -0.09), (-32, 0, 0)), 9)


def pie_dish(m, wide=0.3, tall=0.09, fluted=22):
    at = round_([(wide * 0.8, -tall), (wide * 0.92, -tall * 0.4), (wide, 0.012)], 1, 1, fold=lambda u, t: 0.011 * t * math.sin(u * TAU * fluted))
    return shell(at, fluted * 6, 6, 0.012, m, True, sharp=70) + lathe([(0.001, -tall), (wide * 0.8, -tall), (wide * 0.78, -tall + 0.01)], m, 40)


def crimp(m, wide=0.3, count=30, z=0.015):
    return [x for i in range(count) for x in crumple(ball(0.027, m, (math.cos(TAU * i / count) * wide * 0.98, math.sin(TAU * i / count) * wide * 0.98, z), 10, (1.15, 1.15, 0.85)), 0.004, 30)]


def berries(places, c, light, r=0.032):
    return [x for i, (a, b, z) in enumerate(places) for x in ball(r * (0.9 + 0.2 * ((i * 7) % 5) / 4), mat("wet", c, light=light), (a, b, z), 14)]


def tart(rank):
    pastry = crust("d09040")
    if rank == 0:
        fill = crumple(lathe([(0.28, -0.005), (0.18, 0.012), (0.001, 0.02)], food("d9c070", shade="8a7a2a", light="fff0b0"), 40, sharp=80), 0.008, 16)
        return pie_dish(pastry) + crimp(pastry) + fill + sprigs(15, 0.24, 0.018, "5a8a30", 0.085) + chunks(9, 0.2, 0.02, ["f0e6c8", "e6d8a8"], 0.026, 7)
    if rank == 1:
        # Oat lattice over honey.
        honey = broth("d8861c", "ffd86a", 0.28, 0.0)
        strips = []
        for i in range(5):
            y = -0.2 + i * 0.1
            w = math.sqrt(0.28**2 - y * y)
            for k in range(2):
                pts = [((-w + 2 * w * t), y, 0.026 + 0.012 * math.cos((-w + 2 * w * t + 0.2) / 0.1 * math.pi + math.pi * (i + k))) for t in np.linspace(0, 1, 26)]
                strips += move(crumple(tube(pts, [(0.03, 0.01)], pastry, 10, smooth=False, side=(0, 1, 0), power=3), 0.003, 30), turn=(0, 0, 90 * k))
        oats = [x for a, b, rng in scatter(30, 0.25, 8) for x in ball(0.012, food("f3e2b4"), (a, b, 0.047), 6, (1.5, 0.9, 0.45))]
        return pie_dish(mat("stone", "4d6f86", light="b4d4e4")) + crimp(pastry) + honey + strips + oats
    if rank == 2:
        # Apple slices laid in rings.
        flesh, skin = food("f2d58a", shade="b98a30", light="fff6cc"), mat("wet", "c02a1c", light="ff9a6a")
        out = pie_dish(pastry) + crimp(pastry) + broth("c98a2a", "ffe08a", 0.28, 0.0)
        for r, count, s in ((0.215, 15, 1.0), (0.12, 9, 0.88), (0.035, 4, 0.7)):
            for i in range(count):
                a = 360 * i / count
                arc = [(math.cos(t) * 0.062 * s, 0, math.sin(t) * 0.06 * s) for t in np.linspace(-0.25, math.pi + 0.25, 12)]
                body = plate([(p[0], p[2]) for p in arc], 0.02, flesh, 0.004)
                rind = tube([(0, p[0], p[2]) for p in arc], [(0.0115, 0.004)], skin, 6, smooth=False)
                out += move(body + rind, (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0.005), (0, 38, a))
        return out
    if rank == 3:
        # Closed pie with pastry leaves and steam cuts.
        lid = crumple(lathe([(0.29, 0.01), (0.26, 0.05), (0.16, 0.09), (0.001, 0.105)], crust("c8803a"), 48, smooth=20, sharp=80), 0.007, 10)
        h = lambda r: 0.105 * math.sqrt(max(0, 1 - (r / 0.31) ** 2)) + 0.004
        pale = crust("e2aa58")
        deco = []
        for i in range(8):
            a = 360 * i / 8
            deco += move(leaf(0.13, 0.036, pale, -0.12, 0.15, 0.009), (math.cos(math.radians(a)) * 0.055, math.sin(math.radians(a)) * 0.055, h(0.055) + 0.012), (90 + 17, 0, a - 90 + 180))
        nuts = berries([(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.125) for a in np.linspace(0, TAU, 5, endpoint=False)], "8f1f24", "ff9a8a", 0.024)
        pumpkins = [x for i in range(8) for x in ball(0.026, mat("wet", "d8701c", light="ffc06a"), (math.cos(TAU * (i + 0.5) / 8) * 0.215, math.sin(TAU * (i + 0.5) / 8) * 0.215, h(0.215) + 0.012), 12, (1, 1, 0.8))]
        return pie_dish(bronze()) + crimp(pale) + lid + deco + nuts + pumpkins
    # Solstice tart: a pastry sun over dark berries.
    out = pie_dish(golden()) + crimp(pastry)
    rng = random.Random(2)
    out += broth("5a1230", "d04a70", 0.28, 0.0) + berries([(x, y, 0.02) for x, y, _ in scatter(58, 0.25, 6)], "6a1636", "ff8ab0", 0.027)
    gold = food("f0b23c", shade="a05a10", light="fff2b0", glow="e08a10", power=0.35)
    out += crumple(lathe([(0.105, 0.03), (0.105, 0.05), (0.08, 0.066), (0.001, 0.072)], gold, 36, sharp=80), 0.003, 20)
    for i in range(12):
        a = math.radians(30 * i)
        long = 0.13 if i % 2 else 0.095
        ray = plate(outline([(-0.024, 0), (-0.012, long * 0.55), (0, long)], [(0, long), (0.012, long * 0.55), (0.024, 0)], [(0.024, 0), (-0.024, 0)]), 0.022, gold, 0.006, dome=0.003)
        out += [_laid(o, a) for o in ray]
    return out


def _laid(o, a):
    """Turns a standing plate flat, pointing outward at angle a."""
    m = Matrix.Translation((math.cos(a) * 0.112, math.sin(a) * 0.112, 0.048)) @ Matrix.Rotation(a, 4, "Z") @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
    o.data.transform(m)
    o.data.update()
    return o


def bird(m, leg):
    """A whole roast bird lying on its back, legs to the right."""
    body = tube([(-0.24, 0, 0.02), (-0.17, 0, 0.05), (-0.02, 0, 0.075), (0.12, 0, 0.05), (0.2, 0, 0.02)], [(0.05, 0.05), (0.14, 0.12), (0.185, 0.16), (0.15, 0.125), (0.05, 0.05)], m, 30, steps=30, side=(0, 1, 0), sharp=80)
    breast = both(ball(0.115, m, (-0.05, -0.06, 0.135), 22, (1.35, 0.85, 0.75)), 1)
    legs = both(tube([(0.0, -0.14, 0.02), (0.12, -0.16, 0.09), (0.26, -0.11, 0.12)], [(0.075, 0.075), (0.082, 0.08), (0.024, 0.024)], m, 18, steps=18, sharp=80) + tube([(0.25, -0.115, 0.12), (0.34, -0.085, 0.135)], [0.0145, 0.013], leg, 10) + ball(0.024, leg, (0.35, -0.088, 0.144), 10) + ball(0.022, leg, (0.352, -0.07, 0.126), 10), 1)
    wings = both(tube([(-0.13, -0.15, 0.04), (-0.04, -0.21, 0.02), (-0.12, -0.225, 0.045)], [(0.042, 0.035), (0.04, 0.032), (0.018, 0.015)], m, 14, sharp=80), 1)
    return crumple(body + breast + legs[:1] + wings + legs[4:5], 0.007, 12) + legs[1:4] + legs[5:]


def platter(m, wide=0.42, deep=0.28, z=-0.1, rim_=None):
    out = move(lathe([(0.001, -0.01), (0.7, -0.01), (0.88, 0.02), (1, 0.03), (1, 0.045), (0.86, 0.035), (0.68, 0.005), (0.001, 0.005)], m, 56), (0, 0, z), size=(wide, deep, 1))
    if rim_:
        out += tube([(math.cos(a) * wide, math.sin(a) * deep, z + 0.04) for a in np.linspace(0, TAU, 60, endpoint=False)], [0.011], rim_, 8, closed=True, smooth=False)
    return out


def roast(rank):
    bone_ = mat("bone", "ead9b4")
    if rank == 0:
        # Skewered over embers.
        meat = food("8a4220", shade="2e0f08", light="e09a55")
        out = tube([(-0.42, 0, 0.0), (0.42, 0, 0.0)], [0.012, 0.011], mat("wood", "7a5231"), 10, steps=6)
        for i, x in enumerate((-0.24, -0.08, 0.08, 0.24)):
            out += move(crumple(ball(0.1, meat, seg=22, squash=(0.78, 1, 1.05)), 0.022, 13, i), (x, 0, 0), (i * 40, 0, 0))
            if i < 3:
                out += move(crumple(ball(0.075, mat("wet", ["8fa83a", "c8381c", "e0a83a"][i]), seg=16, squash=(0.35, 1, 1)), 0.01, 20), (x + 0.08, 0, 0))
        return out + move(leaf(0.1, 0.03, mat("cloth", "5a8a30", light="c0e070")), (-0.1, -0.09, 0.05), (60, 0, 40))
    if rank == 1:
        ham = mat("wet", "a34a24", shade="3a120a", light="f0a064")
        body = crumple(tube([(-0.3, 0, -0.02), (-0.24, 0, 0), (-0.08, 0, 0.02), (0.1, 0, 0.02), (0.24, 0, 0)], [(0.1, 0.09), (0.175, 0.16), (0.2, 0.185), (0.14, 0.13), (0.045, 0.045)], ham, 32, steps=30, side=(0, 1, 0), sharp=80), 0.009, 9)
        cut = move(lathe([(0.001, 0), (0.105, 0.0), (0.12, 0.008), (0.1, 0.016)], food("e8907a", shade="a03c2c", light="ffd8c0"), 32, axis="x"), (-0.302, 0, -0.02), (0, 180, 0)) + move(lathe([(0.001, 0.01), (0.03, 0.01), (0.03, 0.0)], bone_, 16, axis="x"), (-0.3, 0, -0.02), (0, 180, 0))
        shank = tube([(0.2, 0, 0.005), (0.36, 0, 0.01)], [0.03, 0.026], bone_, 14) + both(ball(0.038, bone_, (0.38, -0.024, 0.012), 14), 1)
        return body + cut + shank
    if rank == 2:
        meat = food("7a3318", shade="260b06", light="d98a4a")
        body = crumple(tube([(-0.28, 0, 0), (-0.25, 0, 0), (0, 0, 0.015), (0.25, 0, 0), (0.28, 0, 0)], [(0.1, 0.09), (0.145, 0.13), (0.165, 0.145), (0.145, 0.13), (0.1, 0.09)], meat, 32, steps=26, side=(0, 1, 0), sharp=80), 0.01, 14)
        string = [x for i in range(5) for x in tube([(-0.2 + i * 0.1, math.cos(a) * 0.17, 0.01 + math.sin(a) * 0.152) for a in np.linspace(0, TAU, 40, endpoint=False)], [0.006], cloth("ecdcb4"), 6, closed=True, smooth=False)]
        corns = [x for x, y, rng in scatter(60, 0.25, 9, 0.5) for x in ball(0.0095, food(rng.choice(["1c1412", "7a1c14", "d8c090"])), (x, y - 0.03, 0.013 + 0.148 * math.sqrt(max(0, 1 - ((y - 0.03) / 0.166) ** 2))), 6)]
        pepper = [x for i, c in enumerate(("c9281a", "e8941c", "6f9a2a")) for x in move(tube([(0, 0, 0), (0.03, 0, 0.07), (0.02, 0, 0.16), (-0.03, 0, 0.22)], [0.02, 0.05, 0.036, 0.003], mat("wet", c, light="ffd0a0"), 14), (0.3 - i * 0.13, -0.24 - i * 0.02, -0.08), (0, -70, 20 + i * 24), 0.85)]
        return body + string + corns + pepper + platter(mat("wood", "6a4326", stretch=(0.2, 1, 1)), 0.44, 0.33, -0.15)
    if rank == 3:
        skin = mat("wet", "c0702a", shade="5a2410", light="ffd08a")
        greens = sprigs(18, 0.33, -0.05, "5f8f35", 0.13, 4)
        grapes = berries([(-0.3 + (i % 4) * 0.04, -0.2 + (i // 4) * 0.035, -0.035 + 0.025 * (i % 2)) for i in range(11)], "7a1a3a", "ff9ac0", 0.028)
        apples = [x for a, b in ((0.27, -0.19), (0.2, 0.2)) for x in lathe([(0.004, -0.05), (0.035, -0.055), (0.062, -0.01), (0.05, 0.035), (0.015, 0.03), (0.003, 0.02)], mat("wet", "b82a1c", light="ffb060"), 22, smooth=16, at=(a, b, -0.01))]
        return move(bird(skin, bone_), (0, 0.02, 0)) + platter(mat("steel", "c9d0d8"), rim_=golden()) + greens + grapes + apples
    skin = mat("wet", "d06a1c", shade="6a1c0a", light="ffe08a", glow="b03a08", power=0.35)
    flame = lambda i: mat("silk", ["d8431a", "f28a1e", "ffc23a"][i % 3], shade="8a1a0a", light="fff0a0", glow=["d8300a", "f07010", "ffb020"][i % 3], power=0.8)
    tail = []
    for i in range(9):
        a = -64 + i * 16
        l = 0.34 - 0.0008 * (a * a) ** 0.75
        tail += [_fan(o, a, l) for o in leaf(l, 0.05, flame(i), 0.12, 0.12, 0.006)]
    return move(bird(skin, bone_), (0.04, 0.0, 0)) + tail + platter(golden(), rim_=mat("gold", "a4541d", light="ffc06a")) + sprigs(12, 0.32, -0.05, "8a2a1a", 0.11, 4)


def _fan(o, a, l):
    m = Matrix.Translation((-0.17, 0.05, 0.05)) @ Matrix.Rotation(math.radians(-22), 4, "Y") @ Matrix.Rotation(math.radians(35), 4, "Z") @ Matrix.Rotation(math.radians(a), 4, "Y")
    o.data.transform(m)
    o.data.update()
    return o


# Potions
RED = [("d8562a", "ffb06a"), ("d8405f", "ffb0b8"), ("b81230", "ff6a6a"), ("8f0c26", "f04a5a"), ("e02a18", "ffd06a")]
BLUE = [("3f9f86", "c4ffe2"), ("4a8fc8", "d0f0ff"), ("2444c8", "7fb0ff"), ("4a34c0", "b0a4ff"), ("8f7ce0", "f4ecff")]


def bottle(profile, fill, tones, m=None, seg=40, squash=1.0, facets=False, clear="dcecf0"):
    """Glass around a filling that stops short of the neck."""
    inner = [(max(0.001, r - 0.014), z) for r, z in profile if z <= fill]
    inner.append((max(0.001, np.interp(fill, [p[1] for p in profile], [p[0] for p in profile]) - 0.014), fill))
    inner.append((0.001, fill + 0.001))
    k = dict(sharp=8) if facets else dict(sharp=75, smooth=40)
    fluid = lathe([(0.001, inner[0][1] + 0.012)] + [(r, z + (0.012 if i == 0 else 0)) for i, (r, z) in enumerate(inner)], liquid(*tones), seg, squash, sharp=8 if facets else 60)
    return lathe(profile, m or glass(clear), seg, squash, **k) + fluid


def cork(z, r=0.04, m=None, tall=0.075):
    return crumple(lathe([(r * 0.85, z - 0.03), (r * 0.95, z), (r * 1.12, z + tall), (r * 1.0, z + tall + 0.008), (0.001, z + tall + 0.008)], m or food("b98a58", shade="5a361c", light="ead0a0"), 20), 0.003, 40)


def ring(z, r, m, tall=0.026, thick=0.012):
    return lathe([(r, z - tall / 2), (r + thick, z - tall * 0.35), (r + thick, z + tall * 0.35), (r, z + tall / 2)], m, 36)


def cord(z, r, m):
    out = [x for i in range(3) for x in tube([(math.cos(a) * r, math.sin(a) * r, z + (i - 1) * 0.013) for a in np.linspace(0, TAU, 30, endpoint=False)], [0.0075], m, 7, closed=True, smooth=False)]
    return out + tube([(0.0, -r - 0.004, z), (-0.04, -r - 0.03, z - 0.05), (-0.03, -r - 0.05, z - 0.11)], [0.007], m, 7) + tube([(0.0, -r - 0.004, z), (0.04, -r - 0.03, z - 0.04), (0.05, -r - 0.045, z - 0.09)], [0.007], m, 7)


def stopper(rank, z, r):
    """Better potions get better stoppers."""
    if rank == 0:
        return cork(z, r) + cord(z - 0.05, r + 0.012, hide())
    if rank == 1:
        return cork(z, r) + ring(z - 0.03, r, brass())
    if rank == 2:
        wax = mat("wet", "7a1a1c", light="f08a7a")
        return cork(z, r, wax, 0.05) + ring(z - 0.03, r, brass(), 0.03) + [x for i in range(5) for x in tube([(math.cos(i * 1.3) * r * 1.1, math.sin(i * 1.3) * r * 1.1, z + 0.02), (math.cos(i * 1.3) * r * 1.35, math.sin(i * 1.3) * r * 1.35, z - 0.05 - 0.02 * (i % 3))], [0.012, 0.014], wax, 8, steps=5)]
    m = mat("steel", "c4ccd6") if rank == 3 else golden()
    top = lathe([(r * 0.9, z - 0.02), (r * 1.35, z), (r * 1.35, z + 0.016), (r * 0.6, z + 0.035), (r * 0.9, z + 0.07), (r * 0.55, z + 0.1), (0.001, z + 0.125)], m, 24, smooth=0)
    return top + ring(z - 0.045, r, m, 0.03)


def draught(rank):
    tones = RED[rank]
    p = [(0.001, -0.22), (0.1, -0.215), (0.19, -0.15), (0.225, -0.04), (0.19, 0.07), (0.09, 0.145), (0.058, 0.17), (0.055, 0.25), (0.072, 0.265), (0.05, 0.27)]
    out = bottle(p, 0.075 if rank != 4 else 0.1, tones) + stopper(rank, 0.27, 0.05)
    if rank == 1:
        out += [x for i in range(3) for x in move(leaf(0.075, 0.035, mat("silk", "e87a94", light="ffd8dc"), 0.3), (-0.02 + i * 0.03, -0.075, 0.15), (30, (i - 1) * 50, 0))]
    if rank == 2:
        out += ring(-0.04, 0.224, brass(), 0.03, 0.01) + move(gem(0.04, mat("gem", "d8182c", light="ffb0a8", glow="c01020", power=0.5), 1.1, 6, 0.5), (0, -0.236, -0.04), (0, 0, 90))
    if rank == 3:
        silver = mat("steel", "c4ccd6")
        out += around(tube([(0.07, 0, 0.17), (0.2, 0, 0.085), (0.24, 0, -0.04), (0.2, 0, -0.16), (0.1, 0, -0.23)], [(0.012, 0.007)], silver, 8, steps=26, side=(0, 1, 0)), 4, 25)
    if rank == 4:
        gold = golden()
        out += [x for k in range(2) for x in tube([(math.cos(t * 5.2 + k * math.pi) * (0.235 * math.sin(math.pi * (0.12 + 0.76 * t))**0.8 + 0.012), math.sin(t * 5.2 + k * math.pi) * (0.235 * math.sin(math.pi * (0.12 + 0.76 * t))**0.8 + 0.012), -0.215 + 0.4 * t) for t in np.linspace(0, 1, 40)], [0.004, 0.011, 0.011, 0.004], gold, 8, smooth=False)]
        out += ring(-0.225, 0.09, gold, 0.03, 0.03)
    return out


def tonic(rank):
    tones = RED[rank]
    p = [(0.001, -0.24), (0.19, -0.24), (0.225, -0.21), (0.17, -0.06), (0.08, 0.12), (0.056, 0.17), (0.055, 0.25), (0.074, 0.265), (0.05, 0.27)]
    out = bottle(p, -0.02 + 0.015 * rank, tones) + stopper(rank, 0.27, 0.05)
    if rank == 0:
        out += move(facing(plate([(-0.075, -0.05), (0.07, -0.055), (0.066, 0.045), (-0.064, 0.05)], 0.004, cloth("dcc99a"), 0.001)), (0, -0.2, -0.13), (-24, 0, 0))
    if rank == 1:
        out += move(facing(plate([(-0.016, -0.05), (0.016, -0.05), (0.016, -0.016), (0.05, -0.016), (0.05, 0.016), (0.016, 0.016), (0.016, 0.05), (-0.016, 0.05), (-0.016, 0.016), (-0.05, 0.016), (-0.05, -0.016), (-0.016, -0.016)], 0.014, brass(), 0.003)), (0, -0.193, -0.12), (-24, 0, 0))
    if rank >= 2:
        m = [None, None, brass(), mat("steel", "c4ccd6"), golden()][rank]
        out += ring(-0.225, 0.215, m, 0.034, 0.014)
        if rank == 3:
            out += around(tube([(0.23, 0, -0.215), (0.175, 0, -0.05), (0.09, 0, 0.12)], [(0.011, 0.006)], m, 8, side=(0, 1, 0)), 5, 18)
        if rank == 4:
            # A beating heart hangs in the glass.
            h = mat("gem", "ff5a1c", light="fff0a0", glow="ff4a10", power=1.8)
            out += around(tube([(0.232, 0, -0.215), (0.185, 0, -0.07), (0.1, 0, 0.1), (0.14, 0, 0.17)], [(0.012, 0.008), (0.012, 0.008), (0.01, 0.007), (0.001, 0.001)], m, 8, side=(0, 1, 0)), 6, 30)
            out += move(facing(plate(outline([(0, -0.055), (0.05, 0.0), (0.05, 0.04), (0.022, 0.05), (0, 0.026)], [(0, 0.026), (-0.022, 0.05), (-0.05, 0.04), (-0.05, 0.0), (0, -0.055)]), 0.02, h, 0.006, dome=0.012)), (0, -0.2, -0.12), (-20, 0, 0))
    return out


def cordial(rank):
    tones = BLUE[rank]
    p = [(0.04, -0.25), (0.11, -0.235), (0.2, -0.03), (0.2, 0.0), (0.07, 0.15), (0.05, 0.17), (0.05, 0.25), (0.068, 0.262), (0.045, 0.27)]
    out = bottle(p, 0.02 + 0.012 * rank, tones, seg=8, facets=True) + stopper(rank, 0.27, 0.046)
    if rank == 0:
        out += [x for i in range(3) for x in move(leaf(0.1, 0.032, mat("cloth", "4fa860", light="c8f5b0")), (0, -0.055, 0.16), (35, (i - 1) * 55, 0))]
    if rank == 1:
        out += move(leaf(0.16, 0.026, mat("cloth", "7f9a80", light="dcead2")), (0.03, -0.06, 0.07), (20, 150, 0)) + cord(0.19, 0.055, cloth("d8c89a"))
    if rank >= 3:
        m = mat("steel", "c4ccd6") if rank == 3 else mat("steel", "dfe5f2")
        out += around(tube([(0.115, 0, -0.24), (0.21, 0, -0.03), (0.208, 0, 0.005), (0.07, 0, 0.16)], [(0.009, 0.007)], m, 8, steps=4, smooth=False, side=(0, 1, 0)), 8, 0) + ring(-0.25, 0.09, m, 0.03, 0.03)
        if rank == 4:
            moon = plate(np.array([(0.03 * math.cos(a) - 0.012, 0.034 * math.sin(a)) for a in np.linspace(math.radians(55), math.radians(305), 14)] + [(0.06 * math.cos(a), 0.06 * math.sin(a)) for a in np.linspace(math.radians(322), math.radians(38), 20)]), 0.016, m, 0.004)
            out += move(facing(moon), (0, -0.2, 0.0), (0, 0, 0))
    return out


def flask(rank):
    tones = BLUE[rank]
    p = [(0.001, -0.23), (0.12, -0.225), (0.205, -0.16), (0.2, -0.08), (0.13, -0.02), (0.12, 0.01), (0.14, 0.06), (0.115, 0.115), (0.056, 0.16), (0.052, 0.24), (0.07, 0.255), (0.048, 0.26)]
    out = bottle(p, 0.065, tones) + stopper(rank, 0.26, 0.048)
    if rank == 0:
        out += cord(-0.005, 0.135, hide())
    if rank in (1, 2):
        m = brass() if rank == 2 else hide("4a2d1c")
        out += ring(-0.005, 0.13, m, 0.03, 0.012)
    if rank == 2:
        out += chain([(-0.055, -0.02, 0.2), (-0.17, -0.06, 0.07), (-0.14, -0.05, 0.0)], 0.005, brass(), 0.024)
    if rank == 3:
        m = mat("steel", "c4ccd6")
        out += move(tube([(math.cos(a) * 0.27, math.sin(a) * 0.27, 0) for a in np.linspace(0, TAU, 60, endpoint=False)], [(0.006, 0.014)], m, 8, closed=True, smooth=False), (0, 0, -0.09), (24, -14, 0)) + ring(-0.005, 0.13, m, 0.03, 0.012)
        out += [x for a in (20, 200, 290) for x in move(move(ball(0.024, liquid("d8d0ff", "ffffff"), seg=14), (math.cos(math.radians(a)) * 0.27, math.sin(math.radians(a)) * 0.27, 0)), (0, 0, -0.09), (24, -14, 0))]
    if rank == 4:
        m = mat("steel", "dfe5f2")
        wing = [x for i in range(5) for x in move(plate(outline([(0, 0), (-0.05 - i * 0.012, 0.07), (-0.05 - i * 0.02, 0.17 - i * 0.008)], [(-0.05 - i * 0.02, 0.17 - i * 0.008), (-0.01, 0.1), (0.02, 0.02), (0, 0)]), 0.012, m, 0.003), (0, 0, 0.0 - i * 0.03), (18 + i * 16, 0, 90))]
        out += both([_wing(o) for o in wing]) + ring(-0.005, 0.13, m, 0.034, 0.014) + ring(-0.22, 0.12, m, 0.03, 0.02)
    return out


def _wing(o):
    o.data.transform(Matrix.Translation((-0.13, -0.03, 0.02)))
    o.data.update()
    return o


# Enchants
def slab(shape, thick, m, seed=1, rough=0.007):
    return crumple(refine(facing(plate(shape, thick, m, 0.022)), 2, True), rough, 13, seed)


GLYPHS = {
    # Lines of (x, z) within a square of side two.
    "ember": [[(-0.55, -0.7), (-0.7, -0.1), (-0.2, 0.2), (0.0, 0.85), (0.35, 0.3), (0.7, -0.05), (0.55, -0.7)], [(-0.15, -0.7), (0.0, -0.1), (0.2, -0.7)], [(0.0, 0.2), (0.0, -0.1)], [(-0.9, 0.35), (-0.65, 0.75)], [(0.9, 0.35), (0.65, 0.75)]],
    "rime": [[(0, -0.9), (0, 0.9)], [(-0.78, -0.45), (0.78, 0.45)], [(-0.78, 0.45), (0.78, -0.45)], [(-0.25, 0.8), (0, 0.5), (0.25, 0.8)], [(-0.25, -0.8), (0, -0.5), (0.25, -0.8)]],
    "venom": [[(-0.62, 0.45), (-0.6, -0.1), (-0.3, -0.8)], [(0.62, 0.45), (0.6, -0.1), (0.3, -0.8)], [(-0.62, 0.45), (0, 0.75), (0.62, 0.45)], [(0, 0.25), (0, -0.1)], [(0, -0.35), (0, -0.42)]],
}


def glyph(lines, size, m, y, r=0.0125):
    out = []
    for line in lines:
        pts = [(x * size, y, z * size) for x, z in line]
        out += tube(pts, [(r, r * 0.8)], m, 8, steps=len(pts), smooth=False, side=(1, 0, 0))
        out += [x for p in pts for x in ball(r * 1.05, m, p, 8, (1, 0.8, 1))]
    return out


SHAPES = [
    outline([(-0.17, -0.22), (0.15, -0.24)], [(0.15, -0.24), (0.21, 0.02)], [(0.21, 0.02), (0.12, 0.25)], [(0.12, 0.25), (-0.1, 0.23)], [(-0.1, 0.23), (-0.22, 0.04)], [(-0.22, 0.04), (-0.17, -0.22)]),
    outline([(-0.18, -0.24), (0.18, -0.24)], [(0.18, -0.24), (0.2, 0.18)], [(0.2, 0.18), (0.08, 0.27), (-0.08, 0.27), (-0.2, 0.18)], [(-0.2, 0.18), (-0.18, -0.24)]),
    outline([(0, -0.3), (0.2, -0.13)], [(0.2, -0.13), (0.2, 0.15)], [(0.2, 0.15), (0, 0.3)], [(0, 0.3), (-0.2, 0.15)], [(-0.2, 0.15), (-0.2, -0.13)], [(-0.2, -0.13), (0, -0.3)]),
    outline([(-0.12, -0.28), (0.12, -0.28)], [(0.12, -0.28), (0.24, -0.1)], [(0.24, -0.1), (0.17, 0.27)], [(0.17, 0.27), (0, 0.2), (-0.17, 0.27)], [(-0.17, 0.27), (-0.24, -0.1)], [(-0.24, -0.1), (-0.12, -0.28)]),
    outline([(0, -0.31), (0.17, -0.2), (0.25, 0.0), (0.17, 0.2), (0, 0.31)], [(0, 0.31), (-0.17, 0.2), (-0.25, 0.0), (-0.17, -0.2), (0, -0.31)]),
]


def binding(rank, shape, m, thick=0.045):
    """How the stone is held: bare, corded, cornered, clawed, framed."""
    p = np.array(shape)
    if rank == 1:
        return ring_box(0.195, 0.05, -0.17, m)
    if rank in (2, 3):
        corners = [(0, -0.3), (0.2, 0.15), (-0.2, 0.15), (0, 0.3), (0.2, -0.13), (-0.2, -0.13)] if rank == 2 else [(-0.12, -0.28), (0.12, -0.28), (0.17, 0.27), (-0.17, 0.27), (0.24, -0.1), (-0.24, -0.1)]
        out = []
        for x, z in corners[: 4 if rank == 2 else 6]:
            a = math.atan2(z, x)
            tip = (x - math.cos(a) * 0.075, -thick - 0.018, z - math.sin(a) * 0.075)
            out += tube([(x + math.cos(a) * 0.008, 0.02, z + math.sin(a) * 0.008), (x + math.cos(a) * 0.014, -thick * 0.7, z + math.sin(a) * 0.014), tip], [(0.026, 0.017), (0.026, 0.017), (0.004, 0.004)], m, 10, steps=14, side=(-math.sin(a), 0, math.cos(a)))
        return out
    if rank == 4:
        border = curve(np.vstack([p, p[:1]]), 60)
        return tube([(x * 1.04, -0.01, z * 1.04) for x, z in border[:-1]], [(0.02, 0.045)], m, 12, closed=True, smooth=False, side=(1, 0, 0), power=3) + [x for a in (0, 90, 180, 270) for x in move(plate(outline([(-0.035, 0), (0, 0.075), (0.035, 0)], [(0.035, 0), (0, -0.03), (-0.035, 0)]), 0.05, m, 0.01), (math.sin(math.radians(a)) * 0.255, -0.02, math.cos(math.radians(a)) * 0.32), (0, a, 90))]
    return []


def ring_box(w, d, z, m):
    pts = [(-w, -d, z), (w, -d, z), (w, d, z), (-w, d, z), (-w, -d, z)]
    return tube(pts, [(0.012, 0.024)], m, 8, steps=5, smooth=False, side=(0, 0, 1), power=3)


def rune(kind):
    stones = {
        "ember": lambda r: mat("stone", ["4a3c38", "4d3630", "3b2c2c", "2b2224", "3a2220"][r], light="b08a78"),
        "rime": lambda r: mat("stone", "8fa9bc", shade="2f4a66", light="eef8ff") if r < 2 else mat("gem", ["", "", "8fc4e0", "6fa8d8", "b8dcf0"][r], shade="28557f", light="ffffff", glow="2f7fb0", power=0.25),
        "venom": lambda r: mat("stone", ["5a6048", "4f5c3c", "3f4a35", "343c30", "2c3a2c"][r], light="b4c088"),
    }[kind]
    light = {"ember": ("ff9a3a", "ff6414"), "rime": ("e8f8ff", "6fc8ff"), "venom": ("c4f25a", "7fd21c")}[kind]
    metals = [None, iron, brass, dark, golden]

    def build(rank):
        shape = SHAPES[rank]
        out = slab(shape, 0.09, stones(rank), rank)
        out += glyph(GLYPHS[kind][: [2, 3, 3, 4, 5][rank]], 0.15 + 0.008 * rank, mat("gem", light[0], glow=light[1], power=[0.9, 1.3, 1.7, 2.1, 2.5][rank]), -0.05, 0.0105 + 0.001 * rank)
        if rank:
            out += binding(rank, shape, metals[rank]())
        if kind == "ember" and rank >= 2:
            hot = mat("silk", "ff8a1e", light="fff0a0", glow="ff6a10", power=1.4)
            out += [x for i in range(rank + 2) for x in move(tube([(0, 0, 0), (0.02, 0, 0.05), (-0.012, 0, 0.1), (0.008, 0, 0.17)], [0.018, 0.03, 0.018, 0.001], hot, 10), ((i - (rank + 1) / 2) * 0.075, 0.02, 0.2 - 0.04 * abs(i - (rank + 1) / 2)), (0, (i - (rank + 1) / 2) * 11, 0), 0.7 + 0.22 * (i % 2))]
        if kind == "rime" and rank >= 1:
            ice_ = mat("gem", "bfe6f8", shade="3f86b0", light="ffffff", glow="4a9ccc", power=0.3)
            rng = random.Random(rank)
            for i in range(3 + rank * 2):
                a = math.radians(rng.uniform(200, 340) if i % 3 else rng.uniform(30, 150))
                c = np.array((math.cos(a) * 0.2, 0.0, math.sin(a) * 0.25))
                out += shard([c, c * (1.45 + 0.1 * rank * rng.random()) + (0, rng.uniform(-0.06, 0.02), 0)], 0.026 + 0.003 * rank, ice_, 6, i)
        if kind == "venom" and rank >= 1:
            slime = mat("wet", "6a9a24", shade="24400c", light="e4f59a")
            for i, x in enumerate((-0.16, 0.165, -0.1, 0.11)[:rank]):
                l = (0.2, 0.13, 0.1, 0.08)[i]
                out += tube([(x, -0.05, 0.2 - 0.04 * abs(x) * 4), (x, -0.066, 0.2 - l * 0.6), (x, -0.066, 0.2 - l)], [(0.024, 0.014), (0.0125, 0.012), (0.02, 0.018)], slime, 12, steps=16) + ball(0.021, slime, (x, -0.066, 0.2 - l), 12, (1, 0.9, 1.25))
        return out

    return build


def face(parts):
    return facing(both(parts, 1))


def relief(outlines, m, deep=0.02):
    """Half outlines in (x, z), mirrored and raised step by step."""
    out = []
    for i, half in enumerate(outlines):
        pts = np.array(half + [(-x, z) for x, z in reversed(half) if x > 1e-6])
        out += facing(plate(pts, deep * (1 + i * 0.55), m, 0.0055))
    return out


def sigil(rank):
    base = [bronze, iron, brass, dark, golden][rank]()
    field = mat("leather", ["4a3526", "3a4a38", "6a2420", "35384a", "6a1c18"][rank])
    kite = outline([(0, -0.3), (0.17, -0.16), (0.24, 0.06), (0.22, 0.24)], [(0.22, 0.24), (0, 0.28), (-0.22, 0.24)], [(-0.22, 0.24), (-0.24, 0.06), (-0.17, -0.16), (0, -0.3)])
    round_shape = np.array([(math.cos(a) * 0.27, math.sin(a) * 0.27) for a in np.linspace(0, TAU, 40, endpoint=False)])
    shape = [round_shape, round_shape, kite, kite, kite][rank]
    out = facing(plate(shape, 0.05, base, 0.012) + plate(shape * 0.86, 0.062, field, 0.004))
    m = [mat("bone", "d8c7a0"), mat("steel", "b9a28a"), golden(), mat("steel", "b4bccb"), mat("gold", "f0b040", light="fff2b0")][rank]
    void = mat("cloth", "120c0c")
    hot = mat("gem", "ffc24a", glow="ff9a1c", power=1.6)
    if rank == 0:
        # Wolf: tall ears, narrow muzzle.
        parts = relief([[(0, -0.19), (0.035, -0.17), (0.06, -0.09), (0.12, -0.05), (0.15, 0.02), (0.125, 0.07), (0.125, 0.2), (0.055, 0.115), (0, 0.13)], [(0, -0.17), (0.028, -0.155), (0.04, -0.06), (0.03, 0.05), (0, 0.07)]], m, 0.085)
        eyes, nose = [(0.04, 0.02), (0.085, 0.045), (0.05, 0.05)], [(0, -0.18), (0.025, -0.16), (0.02, -0.14), (0, -0.14)]
    elif rank == 1:
        parts = relief([[(0, -0.17), (0.08, -0.155), (0.15, -0.07), (0.165, 0.03), (0.15, 0.08), (0.19, 0.1), (0.185, 0.16), (0.13, 0.175), (0.1, 0.14), (0, 0.155)], [(0, -0.15), (0.06, -0.135), (0.075, -0.07), (0.045, 0.0), (0, 0.015)]], m, 0.085)
        eyes, nose = [(0.055, 0.03), (0.085, 0.035), (0.075, 0.06)], [(0, -0.1), (0.035, -0.07), (0.035, -0.045), (0, -0.045)]
    elif rank == 2:
        mane = [(0.27 * (0.72 + 0.12 * (i % 2)) * math.sin(math.pi * i / 14), -0.27 * (0.72 + 0.12 * (i % 2)) * math.cos(math.pi * i / 14)) for i in range(15)]
        mane[0], mane[-1] = (0, mane[0][1]), (0, mane[-1][1])
        parts = relief([mane, [(0, -0.12), (0.05, -0.11), (0.09, -0.04), (0.1, 0.04), (0.08, 0.1), (0, 0.11)], [(0, -0.09), (0.045, -0.075), (0.04, -0.02), (0.022, 0.06), (0, 0.07)]], m, 0.08)
        eyes, nose = [(0.038, 0.02), (0.075, 0.035), (0.045, 0.045)], [(0, -0.055), (0.03, -0.03), (0.028, -0.012), (0, -0.012)]
    elif rank == 3:
        # Titan: a helmeted face.
        parts = relief([[(0, -0.21), (0.07, -0.17), (0.115, -0.08), (0.135, 0.06), (0.13, 0.15), (0.075, 0.205), (0.02, 0.215), (0.02, 0.25), (0, 0.25)], [(0, -0.17), (0.045, -0.14), (0.03, -0.05), (0.024, 0.03), (0.105, 0.06), (0.1, 0.1), (0, 0.08)]], m, 0.085)
        eyes, nose = [(0.036, 0.0), (0.085, 0.012), (0.085, 0.035), (0.034, 0.018)], None
    else:
        # Phoenix rising, wings to the rim.
        wing = [(0, -0.1), (0.05, -0.07), (0.1, -0.09), (0.105, -0.05), (0.16, -0.05), (0.15, 0.0), (0.2, 0.02), (0.18, 0.07), (0.215, 0.12), (0.17, 0.14), (0.165, 0.2), (0.1, 0.13), (0.05, 0.05), (0, 0.06)]
        parts = relief([wing], m, 0.09) + relief([[(0, -0.24), (0.02, -0.19), (0.055, -0.21), (0.04, -0.13), (0.045, -0.03), (0.022, 0.07), (0.034, 0.12), (0.01, 0.18), (0, 0.23)]], m, 0.12)
        eyes, nose = None, None
        out += ball(0.026, hot, (0, -0.07, -0.01), 14, (1, 0.6, 1.2))
    out += parts
    if eyes:
        out += facing(both(plate(eyes, 0.145, hot if rank == 3 else void, 0.002), 1))
    if nose:
        out += relief([nose], void, 0.142)
    if rank >= 2:
        out += both(rivet((0.185, -0.028, 0.2), 0.016, m, (0, -1, 0)))
    return out


def seal(rank):
    """A wax seal on ribbon or strap, stamped with its mark."""
    wax = [mat("wet", c, light=l) for c, l in (("8a5a2c", "f0c890"), ("34608f", "b0d8ff"), ("a01c1c", "ff9a80"), ("4a3a86", "c4b4ff"), ("b8860f", "fff0a0"))][rank]
    rng = random.Random(rank + 3)
    edge = [(0.21 + rng.uniform(-0.012, 0.022)) for _ in range(16)]
    ring_ = curve([(math.cos(TAU * i / 16) * r, math.sin(TAU * i / 16) * r) for i, r in enumerate(edge)], 60, True)
    blob = refine(facing(plate(ring_, 0.055, wax, 0.02)), 1, True)
    lip = tube([(x * 0.86, -0.032, z * 0.86) for x, z in ring_], [(0.026, 0.02)], wax, 12, closed=True, smooth=False)
    ribbon = [silk(c, light=l) for c, l in (("c9b48a", "fff0cc"), ("d8dce4", "ffffff"), ("3a1a1a", "a05a4a"), ("b8bccc", "ffffff"), ("8a1a1a", "ff8a6a"))][rank]
    tails = both(shell(lambda u, v: (-0.02 - 0.075 * u - 0.09 * v, 0.03 + 0.02 * math.sin(v * 8), -0.12 - 0.26 * v + 0.035 * abs(2 * u - 1) * (v > 0.95)), 8, 16, 0.006, ribbon, sharp=60))
    stamp = -0.03
    m = wax if rank < 3 else [None, None, None, mat("steel", "c4ccdc"), golden()][rank]
    raised = lambda pts, d=0.075: facing(plate(pts, d, m, 0.006))
    if rank == 0:
        mark = [x for i in range(4) for x in raised(outline([(-0.1, -0.08 + i * 0.045), (0.02, -0.09 + i * 0.05), (0.12 - i * 0.008, -0.03 + i * 0.05)], [(0.12 - i * 0.008, -0.03 + i * 0.05), (0.0, -0.055 + i * 0.05), (-0.1, -0.05 + i * 0.045)], [(-0.1, -0.05 + i * 0.045), (-0.1, -0.08 + i * 0.045)]))]
    elif rank == 1:
        spiral = [(math.cos(t) * (0.02 + t * 0.0108), -0.036, math.sin(t) * (0.02 + t * 0.0108)) for t in np.linspace(0, 10.5, 60)]
        mark = tube(spiral, [(0.012, 0.012), (0.017, 0.014), (0.017, 0.014), (0.004, 0.006)], m, 10, smooth=False)
    elif rank == 2:
        mark = [x for i in range(3) for x in tube([(-0.09 + i * 0.075, -0.034, 0.12 - 0.02 * i), (-0.065 + i * 0.075, -0.042, 0.0), (-0.09 + i * 0.075 - 0.02, -0.034, -0.12 + 0.02 * (2 - i))], [(0.004, 0.005), (0.021, 0.018), (0.003, 0.005)], mat("cloth", "2c0808"), 10)]
    elif rank == 3:
        mark = raised([(0.03, 0.15), (-0.085, -0.01), (-0.015, -0.01), (-0.04, -0.15), (0.085, 0.03), (0.012, 0.03)], 0.09)
    else:
        # The slit eye of a dragon under a heavy brow.
        lid = outline([(-0.14, -0.01), (-0.04, 0.075), (0.14, 0.05)], [(0.14, 0.05), (0.06, -0.06), (-0.05, -0.07), (-0.14, -0.01)])
        brow = outline([(-0.13, 0.05), (-0.02, 0.13), (0.15, 0.1)], [(0.15, 0.1), (0.15, 0.075), (-0.02, 0.095), (-0.13, 0.05)])
        mark = raised(lid, 0.08) + raised(brow, 0.09) + ball(0.052, mat("gem", "ff7a1c", light="ffe08a", glow="ff5a10", power=1.2), (0.0, -0.034, 0.002), 20, (1.1, 0.5, 1)) + ball(0.05, mat("cloth", "140606"), (0.0, -0.05, 0.002), 14, (0.2, 0.35, 0.95))
    extra = ring_metal = []
    if rank >= 2:
        extra = tube([(x * 1.07, 0.005, z * 1.07) for x, z in ring_], [(0.014, 0.028)], [None, None, iron(), mat("steel", "c4ccdc"), golden()][rank], 10, closed=True, smooth=False, power=3)
    return blob + lip + tails + mark + extra


# Materials
def stone_(at, r, m, seed, squash=(1, 0.9, 0.8), cut=0.35):
    """A broken rock with flat faces."""
    rng = random.Random(seed)
    got = ball(r, m, seg=18, squash=squash)
    planes = [Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() for _ in range(13)]
    for o in got:
        for v in o.data.vertices:
            for p in planes:
                over = v.co.dot(p) - r * (0.66 + 0.1 * cut)
                if over > 0:
                    v.co -= p * over
        o.data.set_sharp_from_angle(angle=math.radians(24))
        o.data.update()
    return move(crumple(got, r * 0.03, 3 / r, seed), at, (0, 0, seed * 47))


def ore(_=0):
    rock = mat("stone", "6a6460", shade="221e22", light="b8b0a8")
    vein = mat("gold", "c98652", shade="5a2a14", light="ffd8a8")
    out = stone_((0, 0.02, 0), 0.25, rock, 3) + stone_((-0.2, -0.12, -0.11), 0.13, rock, 5) + stone_((0.2, -0.13, -0.12), 0.115, rock, 8)
    rng = random.Random(4)
    for i in range(17):
        a, b = rng.uniform(-2.7, -0.4), rng.uniform(-0.5, 1.2)
        d = np.array((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b) * 0.9, math.sin(b) * 0.8))
        out += stone_(tuple(d * 0.185 + (0, 0.02, 0)), 0.045 + rng.random() * 0.03, vein, i + 20)
    return out + stone_((-0.22, -0.2, -0.08), 0.05, vein, 40) + stone_((0.2, -0.2, -0.08), 0.045, vein, 41)


def coal(_=0):
    black = mat("stone", "26242a", shade="060508", light="8a8c9c")
    m = mat("wet", "1d1b21", shade="040305", light="9aa0b8")
    out = []
    for i, (x, y, z, r) in enumerate([(-0.13, 0.05, -0.05, 0.17), (0.14, 0.06, -0.06, 0.16), (0.0, -0.1, -0.09, 0.14), (0.01, 0.04, 0.12, 0.155), (-0.23, -0.12, -0.13, 0.08), (0.24, -0.1, -0.13, 0.085)]):
        out += stone_((x, y, z), r, m if i % 2 else black, i + 11, (1, 0.95, 0.85))
    return out + stone_((0.02, -0.02, 0.0), 0.12, mat("stone", "a83a14", glow="ff5a14", power=1.2), 31)


def crystal(_=0):
    m = mat("gem", "4fb8d8", shade="1a4a8a", light="f0ffff", glow="2a8ab8", power=0.35)
    v = mat("gem", "7a86e0", shade="2c2a80", light="f0f0ff", glow="4a4ac0", power=0.3)
    out = shard([(0, 0, -0.16), (0.02, -0.02, 0.36)], 0.09, m, 6, 3) + shard([(-0.06, -0.02, -0.16), (-0.2, -0.05, 0.18)], 0.06, v, 6, 4) + shard([(0.07, -0.02, -0.16), (0.21, -0.04, 0.2)], 0.065, m, 6, 6) + shard([(0.02, -0.07, -0.16), (0.07, -0.18, 0.08)], 0.05, v, 6, 7) + shard([(-0.04, -0.07, -0.16), (-0.1, -0.2, 0.02)], 0.04, m, 6, 9)
    return out + stone_((0, 0, -0.19), 0.19, mat("stone", "5a5660", light="a8a4b4"), 5, (1.1, 0.9, 0.45))


def flax(_=0):
    stem, bloom = mat("cloth", "a89a5a", shade="4f4a20", light="e8dc9a"), mat("silk", "5f7fd8", shade="24306a", light="cfe0ff")
    out = []
    rng = random.Random(2)
    for i in range(24):
        a, t = rng.uniform(0, TAU), (i % 8) / 7 - 0.5
        r = 0.035 * math.sqrt(rng.random())
        top = (t * 0.36 + rng.uniform(-0.03, 0.03), rng.uniform(-0.08, 0.08), 0.24 + 0.11 * (1 - abs(2 * t)) + rng.uniform(-0.03, 0.04))
        out += tube([(-t * 0.24, r * math.sin(a), -0.36), (r * math.cos(a), r * math.sin(a), -0.06), top], [0.006, 0.0055, 0.004], stem, 6, steps=14)
        if i % 2:
            for k in range(5):
                out += [_petal(o, top, k) for o in leaf(0.058, 0.026, bloom, 0.25, 0.1)]
            out += ball(0.011, food("ffe08a"), (top[0], top[1] - 0.012, top[2] + 0.006), 8)
        else:
            out += ball(0.016, food("b98a44"), top, 10, (1, 1, 1.2))
    return out + [x for i in range(4) for x in tube([(math.cos(a) * 0.052, math.sin(a) * 0.05, -0.085 + i * 0.016 + 0.004 * math.sin(a)) for a in np.linspace(0, TAU, 26, endpoint=False)], [0.0095], cloth("d8c89a", "twill", 0.01), 8, closed=True, smooth=False)]


def _petal(o, at, k, tilt=62):
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(40), 4, "X") @ Matrix.Rotation(TAU * k / 5, 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
    o.data.transform(m)
    o.data.update()
    return o


def pelt(_=0):
    """A tanned hide, stretched and slightly curled."""
    shape = curve([(0, -0.34), (0.05, -0.27), (0.17, -0.33), (0.26, -0.3), (0.2, -0.2), (0.17, 0.0), (0.21, 0.14), (0.31, 0.24), (0.22, 0.31), (0.12, 0.24), (0.06, 0.29), (0.0, 0.36), (-0.06, 0.29), (-0.13, 0.25), (-0.23, 0.3), (-0.3, 0.22), (-0.2, 0.13), (-0.17, -0.01), (-0.21, -0.2), (-0.27, -0.31), (-0.17, -0.34), (-0.05, -0.27)], 90, True)
    m, back = mat("leather", "a86a3c", shade="4a2414", light="eab884"), mat("leather", "6f4426")

    def place(u, v):
        i = u * len(shape)
        a, b = shape[int(i) % len(shape)], shape[(int(i) + 1) % len(shape)]
        x, z = (a + (b - a) * (i % 1)) * v
        curl = 0.55 * max(0, abs(x) - 0.13) ** 1.3 + 0.3 * max(0, abs(z) - 0.2) ** 1.2
        return (x, -curl + 0.012 * math.sin(x * 22 + z * 9) + 0.01 * math.sin(z * 31), z)

    out = right_way(shell(lambda u, v: place(u, max(v, 0.002)), 90, 16, 0.012, m, True, sharp=70))
    ridge = tube([(0, -0.016, -0.26), (0.004, -0.012, 0.0), (0, -0.018, 0.28)], [(0.01, 0.004), (0.045, 0.006), (0.008, 0.004)], back, 10, steps=20)
    holes = [x for i in range(0, 90, 7) for x in ball(0.008, mat("cloth", "2a140c"), np.array(place(i / 90, 0.93)) + (0, -0.009, 0), 8, (1, 0.4, 1))]
    return out + ridge + holes


def grain(_=0):
    gold_, straw = food("dca23c", shade="7a4a10", light="fff0a8"), food("c2943c", shade="5f3f10", light="f0d88a")
    seed = lathe([(0.001, -0.004), (0.014, 0.012), (0.0125, 0.034), (0.001, 0.056)], gold_, 8, smooth=8, sharp=80)
    out = []
    for i, (lean, tall, y) in enumerate([(-24, 0.0, 0.02), (-12, 0.05, -0.02), (0, 0.075, 0.02), (12, 0.045, -0.02), (25, 0.0, 0.02), (-6, 0.0, -0.05), (7, -0.01, -0.055)]):
        head = tube([(0, 0, -0.42), (0, 0, -0.1), (0.008, 0, 0.12)], [0.008, 0.006], straw, 6)
        for k in range(9):
            for s in range(4):
                a = 90 * s + 45 * (k % 2)
                bit = move(copy(seed), (0, 0.0, 0), (24, 0, 0), 1.25 - 0.05 * k)
                move(bit, (0, -0.014, -0.02 + k * 0.03))
                head += move(bit, turn=(0, 0, a))
        head += [x for k in range(8) for x in tube([(0, 0, 0.12 + 0.01 * k), (math.sin(k * 2.4) * 0.05, math.cos(k * 2.4) * 0.05, 0.36 + 0.012 * k)], [0.0028, 0.001], straw, 4, steps=2)]
        out += move(head, (0, y, tall - 0.03 * abs(lean) / 25), (0, lean, 0))
    for o in seed:
        bpy.data.objects.remove(o)
    return out + [x for i in range(3) for x in tube([(math.cos(a) * 0.075, math.sin(a) * 0.07, -0.18 + i * 0.022) for a in np.linspace(0, TAU, 26, endpoint=False)], [0.012], hide("7a4a28"), 8, closed=True, smooth=False)]


def herb(_=0):
    green = mat("cloth", "5a8f34", shade="1c3c14", light="cbe87a")
    out = tube([(0.03, 0, -0.36), (0, 0, -0.1), (-0.02, 0, 0.18)], [0.0145, 0.011, 0.005], mat("cloth", "7a8a3c", light="d0d88a"), 8)
    for i in range(9):
        z, s = -0.2 + i * 0.045, (-1) ** i
        l = 0.27 - i * 0.017
        out += move(leaf(l, l * 0.31, green, 0.22, 0.22), (0, -0.01 * (i % 3), z), (12 + 6 * (i % 3), s * (66 - i * 5), 0))
    out += move(leaf(0.17, 0.045, green, 0.15), (-0.02, 0, 0.16))
    bud = mat("silk", "e8d8f4", shade="8a6ab0", light="ffffff")
    for x, y, z in ((-0.02, -0.06, 0.2), (0.07, -0.05, 0.13), (-0.1, -0.05, 0.1)):
        out += [o for k in range(5) for o in [_petal(p, (x, y, z), k, 58) for p in leaf(0.062, 0.028, bud, 0.25, 0.1)]] + ball(0.0145, food("f0c23a"), (x, y - 0.012, z + 0.008), 10)
    return out


def pearl(_=0):
    outer, inner = mat("stone", "6a7a80", shade="26323c", light="b8c8c8"), mat("silk", "a8c0d0", shade="4a5a80", light="ffffff")

    def valve(up):
        def place(u, v):
            a = math.pi * (0.02 + 0.96 * u)
            r = v * (0.32 + 0.014 * math.sin(u * 46)) * (1 - 0.1 * math.cos(2 * a))
            x, y = -math.cos(a) * r, 0.17 - math.sin(a) * r * 1.12
            lift = 0.11 * math.sin(math.pi * min(1, v * 0.93 + 0.07)) ** 0.8 * (1 + 0.14 * math.sin(u * 46) * v)
            return (x, y, -lift if not up else lift)

        return shell(place, 60, 14, 0.014, outer, sharp=70, lining=inner)

    low = valve(False)
    high = move(valve(True), (0, -0.17, 0))
    high = move(move(high, turn=(-58, 0, 0)), (0, 0.17, 0.0))
    for o in low + high:
        # Put the smooth side inside.
        if o in low:
            o.data.flip_normals()
    gem_ = mat("wet", "e4e0f0", shade="7a78a8", light="ffffff", glow="8a90c8", power=0.25)
    return low + high + ball(0.115, gem_, (0, -0.06, 0.035), 40) + crumple(ball(0.2, mat("wet", "c89aa8", shade="7a4a68", light="ffe0e4"), (0, 0.0, -0.075), 30, (1.15, 1, 0.3)), 0.012, 14)


def scale(_=0):
    """One great scale with growth ridges and a horny root."""
    m = mat("steel", "8a3aa0", shade="260a3a", light="f0a8ff")

    def place(u, v):
        t = 2 * u - 1
        w = 0.25 * math.sin(math.pi * min(1, 0.16 + v * 0.8)) ** 0.75 * (1 if v < 0.92 else 0.9)
        x = t * w
        z = 0.3 - 0.64 * v + 0.13 * t * t * (v - 0.25)
        bulge = 0.12 * (1 - t * t) * math.sin(math.pi * min(1, v * 0.85 + 0.1)) + 0.03 * math.exp(-((t / 0.12) ** 2))
        rings_ = 0.006 * math.sin(v * 46 + 2.5 * t * t)
        return (x, -bulge - rings_, z)

    out = right_way(shell(place, 40, 60, 0.022, m, sharp=60))
    root = tube([(-0.13, 0.0, 0.27), (0, -0.045, 0.31), (0.13, 0.0, 0.27)], [(0.02, 0.02), (0.045, 0.04), (0.02, 0.02)], mat("bone", "c9a98a", shade="5a2a4a"), 14, rough=0.4)
    return out + root


def heart(_=0):
    """A cooling heart of rock with fire in its cracks."""
    fire = mat("stone", "ff9a2a", glow="ff6410", power=1.8)
    rock = mat("stone", "3a2826", shade="0c0606", light="a86a50")
    core = tube([(0.02, 0, -0.27), (0.0, 0, -0.14), (0.0, 0, 0.04), (0.0, 0, 0.14)], [(0.03, 0.03), (0.14, 0.12), (0.215, 0.15), (0.13, 0.1)], fire, 28, steps=24, sharp=80) + both(ball(0.105, fire, (-0.095, 0, 0.13), 18))
    out = core
    pts = []
    rng = random.Random(6)
    for i in range(44):
        z = -0.25 + 0.47 * (i + 0.5) / 44
        # Leaves gaps where the fire shows.
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        w = np.interp(z, [-0.27, -0.14, 0.04, 0.14, 0.23], [0.04, 0.15, 0.225, 0.2, 0.09])
        pts.append((math.cos(a) * w * 0.9, math.sin(a) * w * 0.68, z + 0.03 * abs(math.cos(a)) * (z > 0.1)))
    for i, p in enumerate(pts):
        out += stone_(p, 0.088, rock, i + 3, (1, 1, 1))
    pipes = [([(-0.05, 0.02, 0.16), (-0.06, 0.02, 0.27), (-0.13, 0.02, 0.33)], 0.042), ([(0.04, 0, 0.17), (0.05, 0, 0.3), (0.13, 0.0, 0.36)], 0.05), ([(0.12, 0.02, 0.14), (0.19, 0.02, 0.21)], 0.03)]
    for line, r in pipes:
        out += crumple(tube(line, [r * 1.15, r, r * 1.1], rock, 14), 0.006, 30) + ball(r * 0.85, fire, line[-1], 12)
    return out


def junk(_=0):
    m = mat("bone", "cdb78c", shade="4a3018", light="fff0c8", wear=1)
    body = tube([(-0.14, 0, 0.27), (-0.03, 0, 0.16), (0.07, 0, -0.02), (0.08, 0, -0.18), (0.03, 0, -0.33)], [(0.1, 0.085), (0.095, 0.08), (0.072, 0.06), (0.042, 0.036), (0.003, 0.003)], m, 26, steps=40, side=(0, 1, 0), sharp=70, rough=0.12)
    root = crumple(lathe([(0.001, 0.02), (0.05, 0.0), (0.1, -0.02), (0.112, 0.02), (0.098, 0.05)], mat("bone", "8a6a48", shade="2c1a10"), 26), 0.014, 26)
    crack = [[(-0.045, -0.085, 0.22), (0.0, -0.095, 0.15), (-0.01, -0.092, 0.1), (0.045, -0.08, 0.03), (0.035, -0.074, -0.03)], [(0.0, -0.095, 0.15), (0.045, -0.086, 0.13)], [(0.045, -0.08, 0.03), (0.085, -0.06, 0.05)]]
    return body + move(root, (-0.15, 0, 0.285), (0, 136, 0)) + [x for line in crack for x in tube(line, [0.004, 0.0095, 0.007, 0.002], mat("cloth", "1c100a"), 6, steps=len(line) * 2, smooth=True)]


def bread(_=0):
    out = dough([(-0.29, 0, 0), (0, 0, 0.0), (0.29, 0, 0)], 0.16, food("8a5226", shade="3a1a0a", light="d8a468"), 0.009, flat=0.8)
    return out + slashes([((-0.21 + i * 0.13, -0.1, 0.075), (-0.13 + i * 0.13, -0.01, 0.128), (-0.05 + i * 0.13, 0.08, 0.1)) for i in range(3)], food("d8b078", shade="8a5a2c"), 0.034)


def water(_=0):
    skin = hide("7a5436")
    body = crumple(tube([(0, 0, -0.27), (0.01, 0, -0.2), (0.0, 0, -0.05), (-0.02, 0, 0.09), (0.03, 0, 0.18)], [(0.08, 0.05), (0.18, 0.11), (0.195, 0.12), (0.12, 0.08), (0.042, 0.04)], skin, 30, steps=30, sharp=80), 0.01, 11)
    seam = tube([(0.09, 0.0, 0.14), (0.125, 0, 0.05), (0.205, 0, -0.06), (0.19, 0, -0.2), (0.0, 0, -0.285), (-0.18, 0, -0.2), (-0.2, 0, -0.06), (-0.15, 0, 0.07), (-0.02, 0, 0.18)], [(0.006, 0.014)], hide("4a2d1c"), 8, steps=50)
    drops = [x for a, b, c, r in ((0.24, -0.1, 0.12, 0.034), (0.29, -0.1, 0.03, 0.022)) for x in lathe([(0.001, -r), (r * 0.9, -r * 0.4), (r * 0.8, r * 0.3), (0.001, r * 1.8)], liquid("3a90d8", "e0f8ff"), 16, smooth=16, at=(a, b, c))]
    return body + seam + ring(0.19, 0.045, mat("bone", "d8c7a0"), 0.03) + cork(0.21, 0.036) + tube([(0.0, 0.03, 0.17), (-0.2, 0.05, 0.22), (-0.29, 0.03, 0.02), (-0.2, 0.0, -0.12)], [(0.013, 0.005)], hide("4a2d1c"), 8, steps=30, power=3) + drops


def vial(tones):
    p = [(0.001, -0.2), (0.085, -0.195), (0.115, -0.16), (0.115, 0.03), (0.05, 0.09), (0.046, 0.16), (0.062, 0.172), (0.042, 0.178)]
    return lambda _=0: bottle(p, 0.0, tones) + cork(0.175, 0.042) + cord(0.115, 0.058, cloth("cdb78a"))


def bottle_(_=0):
    """Empty, so the glass itself has to carry the shape."""
    p = [(0.001, -0.25), (0.13, -0.245), (0.16, -0.2), (0.155, -0.02), (0.12, 0.07), (0.055, 0.13), (0.05, 0.24), (0.07, 0.252), (0.07, 0.275), (0.045, 0.28)]
    green = glass("a8d8c0")
    inner = [(max(0.001, r - 0.02), z + (0.03 if i < 2 else 0)) for i, (r, z) in enumerate(p[:8])]
    out = lathe(p, green, 44, smooth=44, sharp=75) + right_way(lathe(inner, green, 44, smooth=40, sharp=75))
    return out + cork(0.275, 0.044) + cord(0.165, 0.062, cloth("cdb78a")) + ring(-0.236, 0.13, mat("wet", "5f9a84", light="e0fff0"), 0.02, 0.012)


# Essences and the hearthstone
def ash(_=0):
    """Pale ash in a clay dish, with a sherd of the rune that burned."""
    clay = mat("stone", "8a4f34", shade="35160d", light="d89a72")
    out = lathe([(0.001, -0.13), (0.15, -0.13), (0.17, -0.115), (0.29, -0.02), (0.315, 0.025), (0.3, 0.04), (0.275, 0.025), (0.2, -0.05), (0.001, -0.07)], clay, 48, smooth=34, sharp=70)
    grey = mat("stone", "6f6b6a", shade="221f22", light="b8b2ac")
    out += crumple(lathe([(0.27, 0.01), (0.2, 0.06), (0.1, 0.125), (0.03, 0.155), (0.001, 0.16)], grey, 56, smooth=26, sharp=80), 0.022, 11, 3)
    rng = random.Random(3)
    for i in range(26):
        a, r = rng.uniform(math.pi, TAU), rng.uniform(0.08, 0.24)
        out += stone_((math.cos(a) * r, math.sin(a) * r, 0.155 - r * 0.55), rng.uniform(0.012, 0.026), grey, i + 3, (1, 1, 0.7))
    sherd = slab([(-0.09, -0.12), (0.08, -0.12), (0.1, 0.05), (0.03, 0.13), (-0.02, 0.07), (-0.08, 0.1)], 0.045, mat("stone", "2f2a2c", light="8a7f7a"), 4, 0.004)
    sherd += glyph([[(-0.5, -0.5), (0.0, 0.4), (0.45, -0.4)], [(0.0, 0.4), (0.0, -0.8)]], 0.075, mat("gem", "ff9a4a", glow="ff6a1c", power=1.3), -0.026, 0.008)
    return out + move(sherd, (0.07, -0.03, 0.19), (-12, 20, 0), 1.15)


def filings(_=0):
    """Curls and chips of metal, as a lathe or a file leaves them."""
    metals = [mat("steel", "c8d0d8", light="ffffff"), mat("gold", "d8a24a", light="fff0b0"), mat("steel", "8f9aa8", light="e8f4ff")]
    rng = random.Random(12)

    def curl(turns, r, long, wide, m):
        line = [(math.cos(TAU * turns * t) * r * (1 - 0.35 * t), math.sin(TAU * turns * t) * r * (1 - 0.35 * t), long * (t - 0.5)) for t in np.linspace(0, 1, int(18 * turns))]
        return tube(line, [(wide * 0.3, 0.004), (wide, 0.005), (wide, 0.005), (wide * 0.2, 0.003)], m, 8, smooth=False, side=(0, 0, 1), power=4)

    out = []
    for at, turn, turns, r, long, wide, k in (
        ((-0.02, 0.02, 0.1), (20, 38, 0), 3.2, 0.085, 0.42, 0.034, 0),
        ((-0.2, -0.05, -0.06), (0, -62, 20), 2.6, 0.075, 0.3, 0.03, 1),
        ((0.2, -0.06, -0.07), (10, 70, -25), 2.8, 0.07, 0.3, 0.028, 2),
        ((0.02, -0.17, -0.1), (0, 84, 12), 2.2, 0.062, 0.24, 0.026, 1),
        ((0.09, 0.1, 0.0), (-20, -30, 0), 2.4, 0.075, 0.3, 0.03, 0),
    ):
        out += move(curl(turns, r, long, wide, metals[k]), at, turn)
    for i in range(110):
        a, r = rng.uniform(0, TAU), 0.33 * math.sqrt(rng.random())
        x, y, z = math.cos(a) * r, math.sin(a) * r * 0.75, -0.17 + 0.13 * (1 - r / 0.33) * rng.random()
        s = rng.uniform(0.014, 0.034)
        chip = plate([(-s, -s * 0.5), (s * 0.8, -s * 0.7), (s, s * 0.3), (-s * 0.2, s * 0.8)], 0.006, metals[i % 3], 0.0015)
        out += move(chip, (x, y, z), (rng.uniform(-80, 80), rng.uniform(-80, 80), rng.uniform(0, 360)))
    return out


def thread(_=0):
    """A spool of silver thread that shines a little by itself."""
    wood_ = mat("wood", "6a4028", light="d09a68")
    out = [x for z in (-0.25, 0.21) for x in lathe([(0.02, z), (0.17, z), (0.185, z + 0.012), (0.185, z + 0.028), (0.17, z + 0.04), (0.02, z + 0.04)], wood_, 40, sharp=50)]
    out += lathe([(0.055, -0.3), (0.06, -0.29), (0.06, 0.29), (0.045, 0.3), (0.001, 0.3)], wood_, 20)
    silver = mat("silk", "b9c8dc", shade="3a4660", light="ffffff", glow="8fb4e8", power=0.35)
    out += lathe([(0.1, -0.21), (0.14, -0.2), (0.155, -0.1), (0.16, 0.0), (0.155, 0.1), (0.14, 0.2), (0.1, 0.21)], silver, 40)
    # Wound in two layers that cross.
    for k, turns in ((0, 23), (1, -9)):
        line = [(math.cos(TAU * turns * t + k) * (0.152 + 0.01 * math.sin(math.pi * t) + 0.006 * k), math.sin(TAU * turns * t + k) * (0.152 + 0.01 * math.sin(math.pi * t) + 0.006 * k), -0.2 + 0.4 * t) for t in np.linspace(0, 1, abs(turns) * 30)]
        out += tube(line, [0.0085], silver, 6, smooth=False)
    bright_ = mat("silk", "e4eeff", light="ffffff", glow="b4d0ff", power=0.9)
    return out + tube([(0.12, -0.11, 0.06), (0.2, -0.16, 0.02), (0.29, -0.14, -0.08), (0.24, -0.16, -0.2), (0.31, -0.15, -0.29), (0.4, -0.12, -0.25), (0.37, -0.12, -0.17)], [0.0095], bright_, 8, steps=60)


def glass_drop(_=0):
    """Glass that fell molten into water: a heavy drop with a curled tail."""
    line = [(-0.13, 0, -0.21), (-0.11, 0, -0.14), (-0.05, 0, -0.02), (0.05, 0, 0.12), (0.16, 0, 0.23), (0.28, 0, 0.21), (0.3, 0, 0.09), (0.21, 0, 0.05), (0.18, 0, 0.12)]
    sizes = [0.07, 0.16, 0.18, 0.1, 0.055, 0.042, 0.035, 0.026, 0.01]
    out = tube(line, sizes, glass("a8b8e8"), 40, steps=80, sharp=80)
    # Smoke and a warm grain are frozen inside.
    path, wide = curve(line, 80), np.interp(np.linspace(0, 1, 80), np.linspace(0, 1, 9), sizes)
    for k, m in enumerate((liquid("3a4a9a", "b8c8ff"), liquid("a8561e", "ffd8a0"), liquid("2a5a9a", "c0e8ff"))):
        turn = [(p[0] + math.cos(i * 0.13 + k * 2.1) * w * 0.4, -math.sin(i * 0.13 + k * 2.1) * w * 0.4, p[2] - math.cos(i * 0.13 + k * 2.1) * w * 0.4) for i, (p, w) in enumerate(zip(path[7:60], wide[7:60]))]
        out += tube(turn, [(0.004, 0.004), (0.05, 0.022), (0.045, 0.02), (0.012, 0.008), (0.003, 0.003)], m, 12, smooth=False)
    return out


def light_(_=0):
    """A small light shut in a brass cage."""
    m = brass()
    core = mat("gem", "fff4d0", light="ffffff", glow="ffd890", power=9.0)
    out = ball(0.12, core, (0, 0, -0.02), 30) + ball(0.2, glass("fff6e4"), (0, 0, -0.02), 40)
    out += around(tube([(0.05, 0, 0.215), (0.16, 0, 0.13), (0.222, 0, -0.03), (0.16, 0, -0.19), (0.05, 0, -0.27)], [(0.0135, 0.02)], m, 10, steps=30, side=(0, 1, 0), power=3), 4, 45)
    out += ring(-0.17, 0.165, m, 0.03, 0.014)
    out += lathe([(0.001, -0.31), (0.04, -0.3), (0.075, -0.27), (0.08, -0.245), (0.03, -0.235)], m, 28, sharp=50)
    out += lathe([(0.03, 0.17), (0.085, 0.18), (0.09, 0.21), (0.05, 0.245), (0.03, 0.28), (0.001, 0.285)], m, 28, sharp=50)
    out += tube([(math.cos(a) * 0.055, 0, 0.335 + math.sin(a) * 0.055) for a in np.linspace(0, TAU, 26, endpoint=False)], [0.012], m, 8, closed=True, smooth=False)
    return out


def hearthstone(_=0):
    """The keystone of a hearth, black with soot, its carved fire still warm."""
    shape = outline([(-0.17, -0.25), (0.17, -0.25)], [(0.17, -0.25), (0.29, 0.21)], [(0.29, 0.21), (0.15, 0.265), (0, 0.28), (-0.15, 0.265), (-0.29, 0.21)], [(-0.29, 0.21), (-0.17, -0.25)])
    rock = mat("stone", "4a4240", shade="100c0e", light="a8988c")
    out = slab(shape, 0.24, rock, 5, 0.016)
    hot = mat("gem", "ffb45a", light="fff0b8", glow="ff7a1c", power=1.7)
    arch = [(math.cos(a) * 0.62, 0.05 + math.sin(a) * 0.62) for a in np.linspace(math.pi, 0, 13)]
    flame = curve([(0, -0.6), (-0.27, -0.42), (-0.24, -0.12), (-0.06, 0.08), (0.03, 0.4), (0.1, 0.1), (0.27, -0.14), (0.25, -0.44)], 26, True)
    out += glyph([[(-0.62, -0.72), *arch, (0.62, -0.72)], [(-0.76, -0.75), (0.76, -0.75)], [*flame, flame[0]]], 0.2, hot, -0.128, 0.0125)
    return out


# Places
def bank(_=0):
    wall, roof = mat("stone", "b8aa92", light="f4e8cc"), mat("stone", "4a6a70", light="a8ccc8")
    out = [x for i, w in enumerate((0.36, 0.33, 0.3)) for x in move(tube([(0, 0, 0), (0, 0, 0.035)], [(w, w * 0.62)] * 2, wall, 4 * 6, steps=2, power=12), (0, 0, -0.28 + i * 0.035))]
    col = lathe([(0.04, 0), (0.042, 0.02), (0.03, 0.035), (0.026, 0.26), (0.04, 0.28), (0.042, 0.3)], wall, 16)
    out += [x for i in range(4) for x in move(copy(col), (-0.225 + i * 0.15, -0.14, -0.175))]
    for o in col:
        bpy.data.objects.remove(o)
    out += tube([(0, 0.04, -0.17), (0, 0.04, 0.12)], [(0.25, 0.12)] * 2, mat("stone", "6a5a50"), 24, steps=2, power=12)
    out += facing(plate([(-0.34, 0.12), (0.34, 0.12), (0.34, 0.16), (0, 0.32), (-0.34, 0.16)], 0.42, roof, 0.012)) + facing(plate([(-0.24, 0.155), (0.24, 0.155), (0, 0.27)], 0.45, wall, 0.008))
    return out + lathe([(0.001, -0.02), (0.05, -0.016), (0.05, 0.01), (0.001, 0.014)], golden(), 24, axis="y", at=(0, -0.235, 0.2)) + tube([(0, -0.09, -0.17), (0, -0.09, 0.06)], [(0.05, 0.01)] * 2, golden(), 10, steps=2, power=6)


def castle(_=0):
    wall, roof = mat("stone", "8f8a86", light="d8d0c4"), mat("cloth", "8a2f2a", light="e88a6a")

    def tower(x, y, r, low, high, cone):
        t = lathe([(r * 1.12, low), (r, low + 0.06), (r, high), (r * 1.2, high + 0.03), (r * 1.2, high + 0.06)], wall, 20)
        t += lathe([(r * 1.32, high + 0.055), (r * 0.62, high + cone * 0.5), (0.002, high + cone)], roof, 20) if cone else [q for i in range(8) for q in move(tube([(0, -r * 1.08, 0), (0, -r * 1.08, 0.045)], [(0.022, 0.02)] * 2, wall, 8, steps=2, power=8), (0, 0, high + 0.05), (0, 0, i * 45))]
        return move(t + tube([(0, -r * 1.01, low + (high - low) * 0.62), (0, -r * 1.01, low + (high - low) * 0.8)], [(r * 0.16, 0.008)] * 2, mat("wet", "ffd070", glow="ffa030", power=1.2), 8, steps=2), (x, y, 0))

    out = tower(-0.23, 0, 0.09, -0.3, 0.1, 0.24) + tower(0.23, 0, 0.09, -0.3, 0.1, 0.24) + tower(0, 0.12, 0.13, -0.3, 0.2, 0.28)
    out += tube([(0, 0, -0.3), (0, 0, -0.02)], [(0.2, 0.07)] * 2, wall, 20, steps=2, power=12) + [x for i in range(5) for x in tube([(-0.14 + i * 0.07, -0.05, -0.03), (-0.14 + i * 0.07, -0.05, 0.02)], [(0.021, 0.022)] * 2, wall, 8, steps=2, power=8)]
    gate = outline([(-0.075, -0.3), (-0.075, -0.17), (0, -0.1), (0.075, -0.17), (0.075, -0.3)], [(0.075, -0.3), (-0.075, -0.3)])
    return out + facing(plate(gate, 0.155, wall, 0.004)) + facing(plate(gate * 0.78 + (0, -0.066), 0.17, mat("wood", "4a2b1b"), 0.003))


def anvil(_=0):
    m = mat("steel", "6a6f7a", light="dfe6f0")
    top = tube([(-0.36, 0, 0.14), (-0.22, 0, 0.13), (-0.12, 0, 0.12), (-0.11, 0, 0.115), (0.28, 0, 0.115), (0.29, 0, 0.115)], [(0.006, 0.012), (0.05, 0.05), (0.08, 0.075), (0.095, 0.085), (0.095, 0.085), (0.085, 0.075)], m, 24, steps=40, side=(0, 1, 0), power=4)
    waist = tube([(0.05, 0, 0.06), (0.05, 0, -0.02), (0.05, 0, -0.08), (0.05, 0, -0.12), (0.05, 0, -0.17)], [(0.16, 0.08), (0.09, 0.06), (0.1, 0.065), (0.19, 0.115), (0.2, 0.12)], m, 24, steps=30, power=4)
    block = crumple(lathe([(0.21, -0.36), (0.205, -0.18), (0.19, -0.17)], mat("wood", "6a4326"), 26), 0.01, 10) + ring(-0.27, 0.205, iron(), 0.05)
    haft = tube([(-0.02, -0.02, 0.225), (0.33, -0.05, 0.36)], [(0.014, 0.018)], mat("wood", "8a5a33"), 10)
    head = move(tube([(0, -0.09, 0), (0, 0.09, 0)], [(0.05, 0.042)] * 2, m, 16, steps=2, power=6), (-0.03, -0.02, 0.235), (0, -21, 12))
    return top + waist + block + haft + head


def stall(_=0):
    wood_ = mat("wood", "7a4a2a")
    posts = both([x for y in (-0.15, 0.15) for x in tube([(-0.28, y, -0.3), (-0.28, y, 0.16)], [0.018], wood_, 8, steps=4)])
    stripes = []
    for i in range(6):
        c = silk("2f8a7a", light="a8f0dc") if i % 2 else cloth("ecdcb8")
        stripes += right_way(shell(lambda u, v, i=i: (-0.36 + 0.12 * (i + u), 0.2 - 0.46 * v, 0.33 - 0.17 * v**1.4 - (0.07 + 0.03 * math.sin(math.pi * u)) * step_(v, 0.85)), 8, 16, 0.01, c, sharp=60))
    table = tube([(-0.34, -0.04, -0.09), (0.34, -0.04, -0.09)], [(0.17, 0.022)] * 2, wood_, 10, steps=2, side=(0, 1, 0), power=8) + facing(plate([(-0.3, -0.3), (0.3, -0.3), (0.3, -0.1), (-0.3, -0.1)], 0.26, mat("wood", "5a3520"), 0.01))
    fruit = [x for i in range(16) for x in ball(0.042, mat("wet", ["c8301c", "e08a1c", "7fa82c", "d8b030"][(i // 4) % 4], light="ffe0b0"), (-0.25 + (i // 4) * 0.165 + (i % 2) * 0.06, -0.14 + (i % 4 // 2) * 0.07, -0.035), 12)]
    return posts + stripes + table + fruit


def step_(x, a):
    return max(0, (x - a) / (1 - a))


def portal(_=0):
    rock = mat("stone", "6a6872", shade="201c2a", light="b8b4c4")
    out = []
    for i in range(15):
        a = math.radians(-52 + i * 284 / 14)
        out += move(crumple(refine(tube([(0, -0.055, 0), (0, 0.055, 0)], [(0.05, 0.058)] * 2, rock, 12, steps=3, power=6), 1, True), 0.006, 20, i), (math.cos(a) * 0.265, 0, 0.03 + math.sin(a) * 0.3), (0, -math.degrees(a) + 90, 0))
    out += both(move(crumple(tube([(0, 0, 0), (0, 0, 0.09)], [(0.09, 0.09), (0.07, 0.07)], rock, 16, steps=4, power=6), 0.006, 14), (-0.2, 0, -0.33)))

    def swirl(u, v):
        a = TAU * u
        return (math.sin(a) * v * 0.23, 0.02 - 0.03 * math.sin(v * 9 - a * 2) - 0.03 * (1 - v), 0.03 + math.cos(a) * v * 0.265)

    veil = right_way(shell(lambda u, v: swirl(u, max(0.01, v)), 64, 24, 0.006, mat("gem", "4aa8d8", shade="1a2a6a", light="e0ffff", glow="2a90d8", power=0.9), True, sharp=80))
    arms = [x for k in range(4) for x in tube([(math.sin(t * 3.4 + k * TAU / 4) * t * 0.215, -0.035, 0.03 + math.cos(t * 3.4 + k * TAU / 4) * t * 0.25) for t in np.linspace(0.05, 1, 26)], [0.004, 0.013, 0.004], mat("gem", "d8f8ff", glow="90e0ff", power=1.6), 8, smooth=False)]
    return out + veil + arms


def sack(_=0):
    import gear_worn

    return gear_worn.pack(1)


GOODS = dict(
    loaf=loaf, stew=stew, tart=tart, roast=roast, draught=draught, tonic=tonic, cordial=cordial, flask=flask,
    ember=rune("ember"), rime=rune("rime"), venom=rune("venom"), sigil=sigil, seal=seal,
)  # fmt: skip
SINGLES = dict(
    ore=ore, coal=coal, crystal=crystal, flax=flax, hide=pelt, grain=grain, herb=herb, pearl=pearl, scale=scale, heart=heart, junk=junk,
    bread=bread, water=water, salve=vial(("c01c34", "ff8a80")), dew=vial(("2a50d0", "a0d0ff")), bottle=bottle_,
    bank=bank, castle=castle, anvil=anvil, stall=stall, portal=portal, bag=sack,
    ash=ash, filings=filings, thread=thread, glass=glass_drop, light=light_, hearthstone=hearthstone,
)  # fmt: skip
