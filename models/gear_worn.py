"""Headgear, back pieces, trinkets and wrist guards in five ranks. Each is built around
its socket: the face and the front of a trinket look to -Y, and +Z is up, or toward
the elbow on a forearm. Chest pieces are pictures only."""

import math
import numpy as np
from gear_kit import *
from gear_weapons import brass, bright, bronze, coil, cog, dark, golden, hide, iron, ivory, steel

LINEN, WOOL = "a8997a", "6b5a48"


def cloth(c, pattern="weave", size=0.006, **k):
    return mat("cloth", c, pattern=pattern, size=size, **k)


def silk(c, **k):
    return mat("silk", c, **k)


def facing(parts):
    """Turns a plate from the YZ plane to look out of the front."""
    return move(parts, turn=(0, 0, 90))


def round_(profile, wide, deep, limit=lambda u: 1.0, fold=None, power=2.0):
    """A surface around Z from a profile of (radius, z), u = 0 in front. Limit cuts it
    off early at some angles, for faces and collars."""
    p = curve(np.array(profile, float), 160)
    at = np.linspace(0, 1, 160)
    # Surfaces face outward when v runs down, so rising ones go around the other way.
    way = 1 if p[-1, 1] < p[0, 1] else -1

    def place(u, v):
        t = v * limit(u % 1)
        r, z = np.interp(t, at, p[:, 0]), np.interp(t, at, p[:, 1])
        a = TAU * u * way
        s, c = math.sin(a), math.cos(a)
        k = 1 / (abs(s) ** power + abs(c) ** power) ** (1 / power)
        if fold:
            r += fold(u, t)
        return (-s * k * r * wide, -c * k * r * deep, z)

    return place


def front(u):
    """1 in the middle of the face, 0 from the ears back."""
    return max(0.0, math.cos(TAU * u)) if u < 0.25 or u > 0.75 else 0.0


def step(x, a, b):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def studs(place, spots, r, m):
    out = []
    for u, v in spots:
        p = np.array(place(u, v))
        x = np.array(place(u + 0.01, v)) - np.array(place(u - 0.01, v))
        y = np.array(place(u, min(1, v + 0.02))) - np.array(place(u, max(0, v - 0.02)))
        out += rivet(p, r, m, np.cross(x, y))
    return out


BOWL = [(0.004, 0.168), (0.055, 0.158), (0.095, 0.125), (0.117, 0.07), (0.122, 0.01), (0.122, -0.05), (0.124, -0.1)]


def helm(rank):
    deep = 1.2
    if rank == 0:
        cut = lambda u: 0.66 - 0.06 * front(u)
        bowl = round_(BOWL, 1, deep, cut)
        band = lambda t: bowl(t, 0.965)
        m = iron()
        out = shell(bowl, 32, 12, 0.006, m, True)
        out += rim(bowl, lambda t: (t, 0.95), (0.006, 0.015), mat("iron", "57504a"), 8, 36, True, 3)
        for u in (0, 0.25, 0.5, 0.75):
            out += rim(bowl, lambda t, u=u: (u, 0.03 + t * 0.9), (0.013, 0.005), mat("iron", "57504a"), 8, 14, power=3)
        out += studs(lambda u, v: np.array(bowl(u, v)) * 1.045, [(i / 16 + 0.03, 0.95) for i in range(16)] + [(u, v) for u in (0, 0.25, 0.5, 0.75) for v in (0.35, 0.6)], 0.006, m)
        nasal = plate(outline([(-0.014, 0.07), (0.014, 0.07)], [(0.014, 0.07), (0.012, 0.0), (0.019, -0.045)], [(0.019, -0.045), (-0.019, -0.045)], [(-0.019, -0.045), (-0.012, 0.0), (-0.014, 0.07)]), 0.007, m, 0.002)
        return out + move(facing(nasal), (0, -0.151, 0)) + both(tube([(-0.118, 0, 0.0), (-0.112, -0.03, -0.08), (-0.06, -0.09, -0.135), (0, -0.1, -0.142)], [(0.004, 0.011)], hide(), 6))
    if rank == 1:
        # Open helmet with a swept neck guard and cheek plates.
        profile = BOWL[:5] + [(0.123, -0.04), (0.135, -0.085), (0.165, -0.125)]
        cut = lambda u: 0.62 + 0.38 * step(abs(u - 0.5), 0.3, 0.14)
        bowl = round_(profile, 1, deep, cut)
        out = shell(bowl, 40, 16, 0.006, steel(), True)
        out += rim(bowl, lambda t: (t, 1), (0.0065, 0.0065), bright(), 8, 44, True)
        out += rim(bowl, lambda t: (0, 0.04 + 0.7 * t), (0.007, 0.016), steel(), 8, 14)
        out += rim(bowl, lambda t: (0.5, 0.04 + 0.5 * t), (0.007, 0.016), steel(), 8, 12)
        brow = round_([(0.124, 0.03), (0.142, 0.018), (0.168, 0.0)], 1, deep)
        out += shell(lambda u, v: brow((u * 0.36 - 0.18) % 1, v), 18, 4, 0.006, steel())
        cheek = plate(outline([(-0.07, 0.03), (0.035, 0.03)], [(0.035, 0.03), (0.03, -0.06), (-0.02, -0.13)], [(-0.02, -0.13), (-0.075, -0.115)], [(-0.075, -0.115), (-0.05, -0.05), (-0.07, 0.03)]), 0.007, steel(), 0.002)
        out += both(move(cheek, (-0.123, -0.02, -0.01), (0, 5, -12)))
        return out + both(rivet((-0.13, -0.015, 0.005), 0.009, brass()) + rivet((-0.128, -0.05, 0.005), 0.007, brass()))
    if rank == 2:
        cut = lambda u: 0.68 - 0.08 * front(u)
        bowl = round_(BOWL, 1.02, deep, cut)
        out = shell(bowl, 34, 12, 0.007, steel(), True)
        out += rim(bowl, lambda t: (t, 0.94), (0.008, 0.018), bronze(), 8, 40, True, 3)
        fur = mat("cloth", "6d5238", light="b59469")
        ruff = round_([(0.122, 0.0), (0.138, -0.03), (0.132, -0.07)], 1, deep, fold=lambda u, t: 0.006 * math.sin(u * 150) * t)
        out += shell(lambda u, v: ruff(0.2 + 0.6 * u, v), 70, 5, 0.012, fur)
        horns = horn([(-0.112, 0.0, 0.06), (-0.18, -0.01, 0.065), (-0.235, -0.03, 0.12), (-0.235, -0.065, 0.215), (-0.2, -0.09, 0.275)], 0.035, ivory(), 9, 14, 26)
        sockets = move(lathe([(0.042, 0), (0.045, 0.006), (0.041, 0.026), (0.036, 0.03)], bronze(), 16), (-0.105, 0.0, 0.058), (0, -88, 0))
        nasal = facing(plate(outline([(-0.03, 0.055), (0, 0.075), (0.03, 0.055)], [(0.03, 0.055), (0.013, 0.02), (0.015, -0.05)], [(0.015, -0.05), (0, -0.062), (-0.015, -0.05)], [(-0.015, -0.05), (-0.013, 0.02), (-0.03, 0.055)]), 0.009, bronze(), 0.003))
        return out + both(horns + sockets) + move(nasal, (0, -0.156, 0.005)) + rim(bowl, lambda t: (0, 0.05 + 0.75 * t), (0.006, 0.014), bronze(), 8, 14, power=3)
    if rank == 3:
        # Closed helmet: skull, pointed visor with a dark slit, gorget.
        full = [(0.004, 0.172), (0.055, 0.163), (0.096, 0.13), (0.12, 0.07), (0.126, 0.0), (0.12, -0.08), (0.108, -0.14), (0.13, -0.185)]
        skull = round_(full, 1, deep)
        out = shell(skull, 34, 16, 0.006, steel(), True)
        nose = lambda u, t: 0.05 * front(u) ** 3 * math.sin(math.pi * min(1, max(0, t * 0.85 + 0.12)))
        mask = round_([(0.131, 0.045), (0.136, 0.0), (0.134, -0.06), (0.118, -0.125)], 1, deep, fold=nose)
        visor = lambda u, v: mask((u * 0.5 - 0.25) % 1, v)
        out += shell(visor, 30, 10, 0.005, bright())
        void = mat("cloth", "08070a")
        out += rim(visor, lambda t: (0.14 + 0.72 * t, 0.2), (0.0045, 0.0065), void, 6, 26, power=4)
        out += rim(visor, lambda t: (0.06 + 0.88 * t, 0.06), (0.006, 0.009), golden(), 8, 26)
        out += studs(visor, [(0.5 + k * (0.09 + 0.055 * i), 0.52 + 0.13 * j) for k in (-1, 1) for i in range(4) for j in range(3)], 0.0042, void)
        out += rim(visor, lambda t: (0.5, 0.05 + 0.92 * t), (0.004, 0.007), golden(), 8, 12)
        out += rim(skull, lambda t: (t, 0.995), (0.007, 0.007), golden(), 8, 40, True)
        out += both(lathe([(0.026, 0), (0.026, 0.008), (0.016, 0.015), (0.004, 0.017)], golden(), 16, axis="x", at=(0.126, 0, 0.0)))
        comb = plate(outline([(-0.13, 0.125), (-0.09, 0.185), (0, 0.215), (0.1, 0.18), (0.15, 0.1)], [(0.15, 0.1), (0.09, 0.14), (0, 0.16), (-0.13, 0.125)]), 0.013, steel(), 0.004)
        return out + comb
    # Dragon helm: plated in scales, a brow like an upper jaw, swept horns.
    red = mat("steel", "8c2f24", shade="250909", light="ef8a62")
    bowl = round_(BOWL, 1.03, 1.22, lambda u: 0.98 - 0.36 * step(front(u), 0.05, 0.75))
    out = shell(bowl, 36, 12, 0.006, dark(), True)
    out += scales(bowl, 12, 7, (0.066, 0.055), red, 0.005, 0.4, 0.22, 0.98, wrap=True)
    snout = plate(outline([(-0.205, 0.045), (-0.185, 0.085), (-0.12, 0.13), (-0.03, 0.18), (0.06, 0.185)], [(0.06, 0.185), (0.02, 0.14), (-0.06, 0.11), (-0.12, 0.06), (-0.205, 0.045)]), 0.05, red, 0.014)
    brow = both(tube([(-0.02, -0.19, 0.055), (-0.06, -0.15, 0.062), (-0.1, -0.1, 0.075), (-0.135, -0.02, 0.1)], [(0.012, 0.014), (0.013, 0.017), (0.012, 0.015), (0.002, 0.003)], dark(), 10))
    teeth = both([x for i in range(4) for x in tube([(-0.018 - i * 0.024, -0.178 + i * 0.022, 0.05), (-0.018 - i * 0.024, -0.184 + i * 0.022, 0.018 + i * 0.003)], [0.0085, 0.0008], ivory(), 7, steps=3)])
    horns = both(horn([(-0.075, 0.0, 0.12), (-0.115, 0.05, 0.17), (-0.14, 0.14, 0.195), (-0.135, 0.24, 0.25)], 0.029, mat("bone", "3b2a25", light="b99a7c"), 8, 12, 24) + horn([(-0.112, 0.03, 0.05), (-0.15, 0.08, 0.06), (-0.165, 0.15, 0.1)], 0.018, mat("bone", "3b2a25", light="b99a7c"), 5, 10, 14))
    jaw = both(move(plate(outline([(-0.055, 0.03), (0.04, 0.03)], [(0.04, 0.03), (0.02, -0.07), (-0.055, -0.125)], [(-0.055, -0.125), (-0.1, -0.095)], [(-0.1, -0.095), (-0.05, -0.05), (-0.055, 0.03)]), 0.008, red, 0.002), (-0.127, -0.03, -0.01), (0, 4, -14)))
    eyes = both(ball(0.0125, mat("gem", "ffb02e", glow="ff8a14", power=1.8), (-0.05, -0.17, 0.083), 10, (1.4, 0.7, 0.7)))
    return out + snout + brow + teeth + horns + jaw + eyes


def cowl(color, trim=None, lining=None, peak=0.0, droop=0.03, folds=0.006, wide=1.0, mantle=0.2, material=None, inside="241d1c"):
    """A hood built from arches that shrink from the face opening to the back."""
    m = material or cloth(color)

    def place(u, v):
        w = (0.128 + 0.018 * math.sin(math.pi * min(1, v * 1.25))) * wide * (1 - 0.86 * step(v, 0.55, 1.0))
        top = 0.178 + 0.02 * math.sin(math.pi * v) + peak * math.exp(-(v * 3.2) ** 2) - droop * v - 0.12 * step(v, 0.6, 1.0)
        y = -0.13 + 0.335 * v
        # The front edge leans forward over the brow.
        lean = -0.05 * (1 - v) ** 3
        base = -0.175
        # Up one side, over the crown, down the other.
        a = (u - 0.5) * 2
        side = abs(a)
        if side < 0.5:
            t = side * math.pi
            x, z = math.sin(t) * w, (top - 0.02) * math.cos(t) ** 0.85 + 0.02 if t < math.pi / 2 - 1e-4 else 0.02
        else:
            s = (side - 0.5) * 2
            x, z = w * (1 - (0.22 + 0.3 * (1 - v) ** 2) * s * s), 0.02 + (base - 0.02) * s
            y += 0.05 * s * (1 - v)
            lean *= 1 - min(1, 1.6 * s)
        y += lean
        z += 0.016 * (1 - v) ** 2 * max(0, 1 - side * 5)
        wave = folds * math.sin(v * 21 + side * 5 + (2 if a < 0 else 0)) * (0.3 + side)
        return (math.copysign(x + wave, a) if side > 0.04 else a / 0.04 * (math.sin(0.04 * math.pi) * w + wave), y, z + folds * 0.6 * math.sin(v * 17 + a * 2))

    out = shell(place, 34, 18, 0.007, m, sharp=70, lining=lining or cloth(inside), wide=0.7, high=0.36)
    out += rim(place, lambda t: (t, 0.012), (0.009, 0.012), trim or m, 8, 34)
    if mantle:
        drape = round_([(0.095, -0.13), (0.125, -0.15), (0.17, -0.185), (mantle, -0.25)], 1.1, 0.95, fold=lambda u, t: 0.012 * t * math.sin(u * TAU * 9))
        out += shell(drape, 60, 7, 0.007, m, True, sharp=70, wide=0.9, high=0.14)
        if trim:
            out += rim(drape, lambda t: (t, 0.99), (0.006, 0.009), trim, 6, 60, True)
    return out, place


def star(r, m, points=4, thick=0.004, inner=0.32):
    return plate([(math.sin(TAU * i / (2 * points)) * r * (1 if i % 2 == 0 else inner), math.cos(TAU * i / (2 * points)) * r * (1 if i % 2 == 0 else inner)) for i in range(2 * points)], thick, m, thick * 0.3, dome=thick * 0.8)


def on(parts, place, u, v, lift=0.004, roll=0):
    """Lays a plate flat on a surface, its top toward v = 0."""
    p = np.array(place(u, v))
    x = np.array(place(u + 0.01, v)) - np.array(place(u - 0.01, v))
    y = np.array(place(u, max(0, v - 0.02))) - np.array(place(u, min(1, v + 0.02)))
    z = np.cross(y, x)
    z, y = z / np.linalg.norm(z), y / np.linalg.norm(y)
    z = -z if np.dot(z, np.cross(x, -y)) < 0 else z
    m = Matrix((tuple(-z), tuple(np.cross(y, -z) * -1), tuple(y))).transposed().to_4x4()
    q = Matrix.Translation(p + z * lift) @ m @ Matrix.Rotation(math.radians(roll), 4, "X")
    for o in parts:
        o.data.transform(q)
        if m.determinant() < 0:
            o.data.flip_normals()
        o.data.update()
    return parts


def hood(rank):
    if rank == 0:
        out, at = cowl(LINEN, folds=0.007)
        patch = plate([(-0.026, -0.03), (0.03, -0.024), (0.026, 0.028), (-0.03, 0.024)], 0.004, cloth("7d6a4c", "twill"), 0.001)
        return out + on(patch, at, 0.2, 0.28)
    if rank == 1:
        wool = cloth("5c6650", "twill", 0.009)
        out, at = cowl("5c6650", cloth("b9a98a", "twill", 0.01), material=wool, folds=0.005, mantle=0.215)
        return out + both(tube([(-0.02, -0.158, -0.178), (-0.045, -0.15, -0.172)], [0.0085, 0.0085], mat("wood", "5a3a22"), 8, steps=2)) + tube([(-0.03, -0.163, -0.175), (0.03, -0.163, -0.175)], [0.004], hide(), 6, steps=2)
    if rank == 2:
        out, at = cowl("4a2d4f", brass(), silk("a8874e"), folds=0.011, droop=0.05, material=silk("55345c", light="b07fb0"), mantle=0.21)
        return out + move(facing(plate(outline([(0, -0.03), (0.026, 0), (0, 0.03)], [(0, 0.03), (-0.026, 0), (0, -0.03)]), 0.012, brass(), 0.004, dome=0.004)), (0, -0.155, -0.165))
    if rank == 3:
        # A stiff border carries the runes.
        blue = cloth("2c4068", "twill", 0.008)
        out, at = cowl("2c4068", mat("steel", "b8c2cf"), silk("16203a"), 0.035, 0.03, 0.005, material=blue)
        out += shell(lambda u, v: np.array(at(u, 0.02 + v * 0.15)) * (1.035, 1.0, 1.03), 34, 3, 0.004, mat("leather", "1b2338"), sharp=70)
        rune = mat("gem", "a8dcff", glow="58b4ff", power=1.7)
        glyphs = ([(0, 0.02), (0, -0.02)], [(-0.009, 0.012), (0.009, 0.0)], [(0.009, 0.0), (-0.009, -0.012)])
        for i in range(9):
            for line in glyphs[: 2 + i % 2]:
                marks = tube([(0, y * (-1) ** i, z) for y, z in line], [0.0026], rune, 5, steps=2)
                out += on(marks, lambda u, v: np.array(at(u, v)) * (1.035, 1.0, 1.03), 0.1 + i * 0.1, 0.095, 0.005)
        return out
    # Starlit: night silk pinned with small silver stars and a brow band.
    night = silk("202a5c", shade="0a0d26", light="6a78c8")
    silver = mat("steel", "d3dbea")
    glint = mat("gem", "eef4ff", glow="b8ccff", power=1.1)
    out, at = cowl("202a5c", silver, silk("6f5a96"), 0.02, 0.05, 0.009, material=night, mantle=0.22)
    for i, (u, v, r) in enumerate([(0.3, 0.2, 0.018), (0.42, 0.34, 0.012), (0.22, 0.42, 0.013), (0.62, 0.22, 0.014), (0.75, 0.3, 0.018), (0.55, 0.48, 0.016), (0.68, 0.52, 0.01), (0.36, 0.56, 0.012), (0.12, 0.25, 0.011), (0.88, 0.22, 0.012)]):
        out += on(star(r, glint if i % 2 else silver), at, u, v, 0.005)
    band = tube([(-0.118, -0.115, 0.05), (-0.07, -0.142, 0.072), (0, -0.152, 0.052), (0.07, -0.142, 0.072), (0.118, -0.115, 0.05)], [(0.004, 0.009), (0.004, 0.008), (0.004, 0.012), (0.004, 0.008), (0.004, 0.009)], silver, 8, side=(0, 1, 0))
    return out + band + move(facing(star(0.03, glint, 4, 0.009)), (0, -0.162, 0.055))


def cap(rank):
    if rank == 3:
        # Shadow cowl with a mask over nose and mouth.
        black = mat("leather", "33303f", light="8a86a0")
        out, at = cowl("33303f", mat("leather", "1c1a24"), cloth("15131b"), 0.045, 0.02, 0.004, material=black, mantle=0.205)
        face = round_([(0.112, -0.01), (0.119, -0.05), (0.112, -0.1), (0.085, -0.15)], 1, 1.18, fold=lambda u, t: 0.022 * front(u) ** 5 * (1 - t))
        mask = lambda u, v: face((u * 0.5 - 0.25) % 1, v)
        out += shell(mask, 24, 8, 0.005, mat("leather", "4a3d5c"))
        out += [x for v in (0.3, 0.6) for x in rim(mask, lambda t, v=v: (0.03 + 0.94 * t, v), (0.003, 0.004), mat("leather", "1c1a24"), 6, 22)]
        return out + rim(mask, lambda t: (t, 0.02), (0.005, 0.007), mat("steel", "8b90a5"), 6, 24)
    if rank == 2:
        # Ranger cap: a felted hat with a folded brim, long in front, and a feather.
        green = cloth("4c5f33", "twill", 0.007)
        crown = round_([(0.006, 0.225), (0.05, 0.212), (0.09, 0.17), (0.115, 0.1), (0.12, 0.045)], 1, 1.18, fold=lambda u, t: 0.006 * math.sin(u * TAU * 3) * t * (1 - t) * 4)
        out = shell(lambda u, v: np.array(crown(u, v)) + (0, 0.05 * (1 - v) ** 1.5, 0), 34, 12, 0.007, green, True, sharp=70, wide=0.7, high=0.25)

        def brim(u, v):
            f, b = front(u), front((u + 0.5) % 1)
            r = 0.12 + v * (0.025 + 0.115 * f**2 + 0.02 * b)
            z = 0.045 + v * (0.075 * b + 0.055 * (1 - f) - 0.012 * f)
            a = TAU * u
            return (-math.sin(a) * r, -math.cos(a) * r * 1.18, z)

        out += shell(brim, 44, 6, 0.008, green, True, sharp=70, lining=cloth("6f7d45", "twill", 0.007))
        out += rim(brim, lambda t: (t, 1), (0.005, 0.006), hide("4a2d1c"), 6, 46, True)
        out += rim(crown, lambda t: (t, 0.93), (0.005, 0.014), hide("5a3823"), 8, 36, True, 3)
        quill = [(-0.12, -0.03, 0.06), (-0.15, 0.03, 0.15), (-0.165, 0.13, 0.225), (-0.16, 0.25, 0.25)]
        feather = tube(quill, [(0.003, 0.004), (0.004, 0.032), (0.004, 0.036), (0.001, 0.002)], mat("silk", "a63c22", light="f0a35c"), 10, steps=n(22, 9), side=(1, 0, 0), sharp=80)
        return out + feather + tube(quill, [0.005, 0.0035, 0.003, 0.001], ivory(), 6, steps=n(16, 7)) + move(rivet((0, 0, 0), 0.016, brass(), (-1, 0, 0)), (-0.127, -0.035, 0.06))
    leathers = {0: mat("leather", "8a5f3a"), 1: mat("leather", "6e4328"), 4: mat("leather", "6e2a22", light="d5745a")}
    m = leathers[rank]
    thread = mat("cloth", "cdb78a")
    low = 0.66
    bowl = round_([(r * 1.0, z - 0.006) for r, z in BOWL], 1, 1.19, lambda u: low - 0.05 * front(u), fold=lambda u, t: 0.0045 * abs(math.sin(u * math.pi * 6)) ** 0.5)
    out = shell(bowl, 48, 12, 0.008, m, True, sharp=60)
    flap = plate(outline([(-0.05, 0.03), (0.055, 0.03)], [(0.055, 0.03), (0.045, -0.06), (0.0, -0.115)], [(0.0, -0.115), (-0.035, -0.06), (-0.05, 0.03)]), 0.009, m, 0.003)
    if rank == 0:
        for i in range(6):
            out += rim(bowl, lambda t, i=i: (i / 6, 0.06 + t * 0.85), (0.0022, 0.0035), thread, 5, 10)
        out += rim(bowl, lambda t: (t, 0.97), (0.007, 0.012), hide("5a3823"), 8, 40, True)
        out += both(move(flap, (-0.124, 0.0, -0.005), (0, 4, 0)))
        return out + both(tube([(-0.118, 0, -0.11), (-0.09, -0.05, -0.15), (-0.06, -0.09, -0.185)], [(0.003, 0.007)], hide(), 6)) + ball(0.012, hide(), (0, 0, 0.164), 10, (1, 1, 0.6))
    if rank == 1:
        out += rim(bowl, lambda t: (t, 0.93), (0.008, 0.02), hide("3b2417"), 8, 40, True, 3)
        out += studs(lambda u, v: np.array(bowl(u, v)) * 1.055, [(i / 18, 0.93) for i in range(18)], 0.0075, steel())
        out += studs(bowl, [(i / 6 + s, v) for i in range(6) for s, v in ((0, 0.28), (0, 0.5), (0, 0.7), (1 / 12, 0.62))], 0.0075, steel())
        visor = shell(lambda u, v: ((u - 0.5) * (0.225 - 0.04 * v), -0.062 - 0.045 * v - 0.085 * (1 - (2 * u - 1) ** 2) ** 0.7, 0.022 - 0.03 * v - 0.008 * (2 * u - 1) ** 2), 14, 4, 0.007, hide("3b2417"))
        return out + right_way(visor) + both(move(flap, (-0.126, 0.0, -0.01), (0, 4, 0)) + studs(lambda u, v: (-0.134, 0.03 - u * 0.06, -0.02 - v * 0.05), [], 0.006, steel()))
    # Dragonhide cap with a spine of plates.
    out += scales(bowl, 14, 7, (0.056, 0.05), mat("leather", "7c2f25", light="e58a66", shade="230a0a"), 0.004, 0.45, 0.2, 0.97, wrap=True)
    out += rim(bowl, lambda t: (t, 0.98), (0.008, 0.014), hide("2d1a17"), 8, 40, True)
    for i in range(6):
        out += move(plate(outline([(-0.022, 0), (0.03, 0.0)], [(0.03, 0.0), (0.045, 0.045 - i * 0.003)], [(0.045, 0.045 - i * 0.003), (0.0, 0.03), (-0.022, 0)]), 0.012, mat("bone", "4a332b", light="c9a988"), 0.003), np.array(bowl(0 if i < 3 else 0.5, (0.62, 0.36, 0.12, 0.2, 0.42, 0.64)[i])) * 0.99, (i * 24 - 60, 0, 0))
    out += both(move(flap, (-0.13, 0.0, -0.005), (0, 4, 0)) + [x for i in range(3) for x in rivet((-0.137 + i * 0.002, 0.022 - i * 0.012, 0.005 - i * 0.032), 0.008, golden())])
    return out


def goggles(rank):
    strap = round_([(0.123, 0.03), (0.125, 0.0), (0.122, -0.026)], 0.96, 1.16, power=2.1)
    colors = ["5a3823", "4a2a1c", "3b2c22", "26232b", "6a2320"]
    out = shell(lambda u, v: strap(0.09 + 0.82 * u, v), 34, 3, 0.006, hide(colors[rank]))
    out += [x for v in (0.12, 0.88) for x in rim(strap, lambda t, v=v: (0.1 + 0.8 * t, v), [0.0022], mat("cloth", "cdb78a"), 5, 34)]
    metal = [iron, lambda: mat("gold", "bb6a3c", light="ffc49a"), brass, dark, golden][rank]()
    glassy = [mat("gem", "5f7f6c", light="dff5d8"), mat("gem", "3f8a72", light="d4ffe6"), mat("gem", "3a6f96", light="dcf4ff"), mat("gem", "3f7f2e", light="d8ff9a", glow="6fd23a", power=0.3), mat("gem", "d8b8f0", light="ffffff")][rank]

    def eye(x, r, long, lens=glassy, notches=0):
        got = lathe([(r * 1.2, 0), (r * 1.24, 0.008), (r, 0.018), (r, long - 0.014), (r * 1.14, long - 0.01), (r * 1.14, long), (r * 0.88, long), (r * 0.86, long - 0.008)], metal, 24, axis="y")
        got += lathe([(r * 0.88, long - 0.012), (r * 0.6, long - 0.004), (0.001, long)], lens, 20, axis="y", sharp=60)
        if notches:
            got += around(tube([(0, -long + 0.012, r * 1.02), (0, -long + 0.028, r * 1.02)], [(0.005, 0.004)] * 2, metal, 6, steps=2, power=3), notches, axis=1)
        return move(got, (x, -0.118, 0), (0, 0, x * -150))

    pad = lambda x, r: move(lathe([(r * 1.1, 0.012), (r * 1.35, 0.004), (r * 1.3, -0.014)], hide(colors[rank]), 20, axis="y"), (x, -0.12, 0), (0, 0, x * -150))
    if rank == 2:
        # One long measuring lens, one plain, and a loupe that folds down.
        out += eye(-0.05, 0.036, 0.034) + eye(0.05, 0.034, 0.09, notches=12) + pad(-0.05, 0.036) + pad(0.05, 0.036)
        loupe = tube([(math.cos(a) * 0.028, 0, math.sin(a) * 0.028) for a in np.linspace(0, TAU, 24, endpoint=False)], [0.0045], metal, 7, closed=True, smooth=False) + lathe([(0.026, -0.002), (0.026, 0.002)], mat("gem", "c98a2a", light="fff0b0"), 20, axis="y")
        return out + move(loupe, (-0.075, -0.165, 0.066), (18, 0, 0)) + tube([(-0.1, -0.12, 0.02), (-0.102, -0.15, 0.05)], [0.005], metal, 6) + tube([(-0.02, -0.142, 0.004), (0.02, -0.142, 0.004)], [(0.006, 0.009)], metal, 8, steps=3)
    if rank == 3:
        for x, z, r, l in ((-0.052, -0.006, 0.034, 0.052), (0.052, -0.006, 0.034, 0.052), (0, 0.05, 0.022, 0.044)):
            out += move(eye(x, r, l, notches=8 if r > 0.03 else 0), (0, 0, z))
        out += move(pad(-0.052, 0.034) + pad(0.052, 0.034), (0, 0, -0.006))
        return out + facing(plate(outline([(-0.09, 0.02), (0, 0.075), (0.09, 0.02)], [(0.09, 0.02), (0, -0.02), (-0.09, 0.02)]), 0.016, dark(), 0.004, at=-0.122))
    if rank == 4:
        # Faceted crystals in six-sided gold settings.
        for x in (-0.052, 0.052):
            cut = lathe([(0.038, 0.02), (0.038, 0.034), (0.024, 0.052), (0.001, 0.054)], glassy, 6, axis="y", sharp=5)
            setting = lathe([(0.044, 0), (0.05, 0.008), (0.047, 0.034), (0.04, 0.036)], metal, 6, axis="y", sharp=20)
            tints = []
            for i, c in enumerate(("f07a5a", "f2cf5a", "5ab8f0")):
                a = math.radians(30 + i * 120)
                tints += lathe([(0.008, 0.03), (0.0085, 0.044), (0.001, 0.05)], mat("gem", c, light="ffffff", glow=c, power=0.35), 6, axis="y", sharp=5, at=(math.cos(a) * 0.043, 0, math.sin(a) * 0.043))
            out += move(cut + setting + tints, (x, -0.118, 0), (0, 0, x * -150)) + pad(x, 0.037)
        return out + tube([(-0.018, -0.148, 0.004), (0, -0.155, 0.012), (0.018, -0.148, 0.004)], [(0.007, 0.01)], metal, 8, steps=5) + both(rivet((-0.112, -0.055, 0), 0.012, metal))
    for x in (-0.052, 0.052):
        out += eye(x, 0.038, 0.034 + 0.016 * rank, notches=10 if rank else 0) + pad(x, 0.038)
    out += tube([(-0.018, -0.142, 0), (0, -0.147, 0.005), (0.018, -0.142, 0)], [(0.006, 0.009)], metal, 8, steps=5)
    if rank == 0:
        out += both([x for a in (45, 135, 225, 315) for x in rivet((-0.052 + math.cos(math.radians(a)) * 0.043, -0.128, math.sin(math.radians(a)) * 0.043), 0.005, metal, (0, -1, 0))])
    return out


def cape(long, top, bottom, folds, depth, hem=None, wrap=100, sag=0.0):
    """A cloak from the collar bones over the back. Hem moves the lower edge."""

    def place(u, v):
        t = 2 * u - 1
        a = math.radians(wrap) * t * (1 - 0.72 * step(v, 0.0, 0.42))
        w = top * 0.86 + (bottom * 1.12 - top * 0.86) * (0.35 * v ** 0.5 + 0.65 * v)
        z = 0.115 - 0.13 * abs(t) ** 1.7 * (1 - 0.8 * step(v, 0.1, 0.9)) - long * v ** 1.06
        ripple = math.sin(t * math.pi * folds + 0.7) + 0.45 * math.sin(t * math.pi * folds * 1.9 + 2)
        d = depth * step(v, 0.02, 0.75) * ripple
        y = 0.012 + (0.115 + 0.05 * v) * math.cos(a) - 0.085 + 0.22 * v**2 * 0.55 + d
        x = math.sin(a) / max(0.55, math.sin(min(math.pi / 2, math.radians(wrap) * (1 - 0.72 * step(v, 0.0, 0.42))))) * w
        if hem:
            z += hem(u) * step(v, 0.72, 1.0)
        return (x, y, z)

    return place


def clasp(m, disc=0.022):
    pins = both(move(lathe([(disc, 0), (disc * 1.08, 0.005), (disc * 0.7, 0.011), (0.002, 0.014)], m, 18, axis="y"), (-0.085, -0.115, 0.045)))
    return pins + chain([(-0.075, -0.128, 0.042), (0, -0.142, 0.015), (0.075, -0.128, 0.042)], 0.003, m, 0.013)


def cloak(rank):
    def collar(m, r=0.024):
        return tube([(-0.09, -0.105, 0.05), (-0.115, -0.03, 0.105), (-0.07, 0.055, 0.135), (0, 0.075, 0.14), (0.07, 0.055, 0.135), (0.115, -0.03, 0.105), (0.09, -0.105, 0.05)], [r * 0.6, r, r * 1.2, r * 1.25, r * 1.2, r, r * 0.6], m, 12, steps=n(28, 12), rough=0.25)

    if rank == 0:
        ragged = lambda u: 0.035 * math.sin(u * 41) + 0.025 * math.sin(u * 97 + 1)
        m = cloth("77664a", "weave", 0.009)
        at = cape(0.86, 0.225, 0.3, 4.0, 0.016, ragged)
        out = shell(at, 64, 22, 0.008, m, sharp=75, wide=0.7, high=0.9) + collar(m)
        for u, v, s in ((0.32, 0.7, 1.1), (0.68, 0.45, 0.9)):
            out += on(plate([(-0.045 * s, -0.05), (0.05 * s, -0.042), (0.042 * s, 0.05), (-0.05 * s, 0.045)], 0.004, cloth("5b4a36", "twill", 0.01), 0.001), at, u, v, 0.008)
        return out + both(tube([(-0.09, -0.115, 0.05), (-0.03, -0.14, 0.02), (0, -0.142, 0.01)], [0.006], hide(), 6)) + ball(0.013, hide(), (0, -0.145, 0.01), 8)
    if rank == 1:
        # Scout cloak: oiled wool, leather shoulders and a hem cut in leaves.
        m = cloth("4d5a35", "twill", 0.011)
        leaves = lambda u: -0.055 * abs(math.sin(u * math.pi * 7)) ** 0.7 + 0.03
        at = cape(0.9, 0.23, 0.33, 4.5, 0.02, leaves)
        out = shell(at, 84, 22, 0.008, m, sharp=75, wide=0.7, high=0.9)
        yoke = shell(lambda u, v: np.array(at(u, v * (0.2 + 0.035 * abs(math.sin(u * math.pi * 5))))) * (1.05, 1.0, 1.0) + (0, 0.012, 0.004), 44, 6, 0.007, hide("5e3d26"), sharp=70)
        return out + yoke + collar(m, 0.032) + clasp(bronze())
    if rank == 2:
        # Shadow cloak: three long tails.
        m = silk("2b2836", shade="0b0a12", light="6d6786")
        tails = lambda u: -0.2 * abs(math.sin(u * math.pi * 3)) ** 0.8 + 0.12 + 0.02 * math.sin(u * 60)
        at = cape(0.88, 0.235, 0.35, 5, 0.022, tails)
        out = shell(at, 84, 24, 0.007, m, sharp=75, lining=silk("4b2f5a"))
        over = lambda u, v: np.array(at(u, v * (0.4 + 0.09 * abs(math.sin(u * math.pi * 3))))) * (1.06, 1.0, 1.0) + (0, 0.02, 0.006)
        return out + shell(over, 60, 10, 0.006, m, sharp=75) + collar(m, 0.036) + clasp(mat("steel", "7f8498"), 0.02)
    if rank == 3:
        # Sky cloak: broad silver hem and a line of flying geese.
        m = silk("3f78b8", shade="122c5c", light="b8e0ff")
        silver = mat("steel", "ccd6e2")
        at = cape(0.92, 0.235, 0.37, 4.5, 0.024)
        out = shell(at, 76, 24, 0.007, m, sharp=75, lining=silk("d9e2ea"))
        out += shell(lambda u, v: np.array(at(u, 0.9 + v * 0.1)) + (0, 0.006, 0), 76, 3, 0.009, silk("e3e8ec", shade="6b7e99"), sharp=75)
        out += rim(at, lambda t: (t, 0.89), (0.005, 0.008), silver, 6, 70) + both(rim(at, lambda t: (0.004, 0.03 + 0.95 * t), (0.005, 0.008), silver, 6, 26))
        bird = lambda: plate([(-0.05, 0.014), (-0.02, 0.026), (0, 0.008), (0.02, 0.026), (0.05, 0.014), (0.012, -0.004), (0, -0.022), (-0.012, -0.004)], 0.004, silver, 0.001)
        for u, v, s in ((0.5, 0.36, 1.5), (0.4, 0.47, 1.1), (0.6, 0.47, 1.1), (0.3, 0.58, 0.9), (0.7, 0.58, 0.9)):
            out += on(move(bird(), size=s), at, u, v, 0.012)
        return out + collar(silk("e3e8ec", shade="6b7e99"), 0.03) + clasp(silver, 0.027)
    # Phoenix cloak: rows of feathers that brighten toward the hem.
    at = cape(0.86, 0.235, 0.36, 4, 0.016)
    out = shell(at, 48, 18, 0.007, silk("6a1c16"), sharp=75)
    tones = [("8f2418", "3a0a0c", "e06a3a"), ("b83c1a", "4d0f0c", "ff9a4a"), ("d8641c", "71200c", "ffc062"), ("f0a030", "a0440e", "fff0a0")]
    for i, (c, s, l) in enumerate(tones):
        out += scales(at, 9, 3, (0.085, 0.17), silk(c, shade=s, light=l), 0.005, 0.22, 0.04 + i * 0.235, 0.27 + i * 0.245, 0.95, 0.75, 0.03, 0.97)
    ruff = [x for k in (-1, 1) for i in range(5) for x in move(plate(outline([(0, 0), (0.026, 0.05), (0, 0.125 - i * 0.008)], [(0, 0.125 - i * 0.008), (-0.026, 0.05), (0, 0)], step=6), 0.006, silk("d8641c", shade="71200c", light="ffc062"), 0.001, dome=0.004), (k * (0.045 + i * 0.028), 0.075 - i * 0.022, 0.125 - i * 0.008), (12 - i * 3, k * (14 + i * 17), 90))]
    return out + ruff + collar(silk("8f2418", light="e06a3a"), 0.022) + clasp(golden(), 0.026)


def bag(low, high, wide, deep, m, at=0.13, power=4, taper=0.92, soft=0.0):
    out = tube([(0, at, low), (0, at, low + 0.02), (0, at, low + (high - low) * 0.3), (0, at, low + (high - low) * 0.7), (0, at, high - 0.02), (0, at, high)], [(wide * 0.85, deep * 0.8), (wide * 0.98, deep * 0.97), (wide, deep * 1.06), (wide * 0.98, deep * 1.02), (wide * taper, deep * 0.95), (wide * taper * 0.85, deep * 0.75)], m, 28, steps=n(14, 7), power=power, side=(1, 0, 0))
    return crumple(out, soft, 9) if soft else out


def straps(m, wide=0.11, low=-0.3):
    """Shoulder straps from the pack over the shoulders and under the arms."""
    return both(tube([(-wide, 0.06, 0.1), (-wide - 0.015, -0.03, 0.135), (-wide - 0.03, -0.15, 0.06), (-wide - 0.05, -0.17, -0.08), (-wide - 0.085, -0.08, low + 0.06), (-wide - 0.03, 0.06, low)], [(0.02, 0.006)], m, 8, steps=n(30, 12), power=3))


def buckle(at, m, w=0.02, h=0.016):
    ring = tube([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [0.0038], m, 6, steps=4, closed=True, smooth=False)
    ring = tube([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h), (-w, 0, -h)], [0.0038], m, 6, steps=5, smooth=False)
    return move(ring + tube([(-w, 0, 0), (w * 0.9, 0.0, 0)], [0.003], m, 6, steps=2), at)


def flap(low, wide, deep, m, high, at=0.13, drop=0.12):
    """A lid folded over the back of a bag."""

    def place(u, v):
        x = (u - 0.5) * 2 * wide * 1.04
        if v < 0.4:
            t = v / 0.4
            return (x, at - deep + 2 * deep * t * 1.02, high + 0.016 * math.sin(math.pi * t) + 0.006)
        t = (v - 0.4) / 0.6
        edge = drop * (1 - 0.32 * abs(2 * u - 1) ** 2.4)
        return (x, at + deep * 1.1 + 0.01 * math.sin(math.pi * t), high - edge * t)

    return shell(place, 18, 16, 0.009, m, sharp=70), place


def pack(rank):
    if rank == 0:
        m = hide("7a5230")
        out = bag(-0.24, -0.02, 0.115, 0.05, m, 0.105, 3.2, soft=0.006)
        lid, at = flap(-0.24, 0.115, 0.05, hide("6a4427"), -0.025, 0.105, 0.13)
        sling = tube([(-0.115, 0.1, -0.05), (-0.19, 0.0, 0.08), (-0.12, -0.12, 0.09), (0.05, -0.16, -0.06), (0.2, -0.08, -0.26), (0.18, 0.05, -0.26), (0.11, 0.1, -0.1)], [(0.014, 0.005)], hide("4a2d1c"), 8, steps=n(34, 14), power=3)
        return out + lid + sling + tube([(0, 0.168, -0.12), (0, 0.172, -0.2)], [(0.011, 0.004)], hide("4a2d1c"), 6, steps=3) + ball(0.0125, mat("wood", "4a2b1b"), (0, 0.178, -0.165), 10)
    if rank == 1:
        # Field pack with a bedroll on top.
        m, belt = cloth("7b7350", "weave", 0.009), hide("5a3823")
        out = bag(-0.38, 0.04, 0.165, 0.085, m, 0.135, soft=0.008)
        lid, at = flap(-0.38, 0.165, 0.085, cloth("6a6242", "weave", 0.009), 0.045, 0.135, 0.17)
        roll = tube([(-0.2, 0.135, 0.115), (-0.19, 0.135, 0.115), (0.19, 0.135, 0.115), (0.2, 0.135, 0.115)], [0.045, 0.056, 0.056, 0.045], cloth("8c4a35", "twill", 0.012), 18, steps=4, smooth=False)
        swirl = both(tube([(-0.201, 0.135 + math.cos(t) * (0.045 - t * 0.0026), 0.115 + math.sin(t) * (0.045 - t * 0.0026)) for t in np.linspace(0, 15, n(44, 20))], [0.004], cloth("5e2f24"), 5, smooth=False))
        ties = both(tube([(-0.095, 0.05, 0.09), (-0.095, 0.1, 0.18), (-0.095, 0.17, 0.18), (-0.095, 0.205, 0.1), (-0.095, 0.24, 0.0), (-0.095, 0.245, -0.22)], [(0.013, 0.005)], belt, 8, steps=n(24, 11), power=3) + buckle((-0.095, 0.25, -0.17), brass()))
        pocket = bag(-0.36, -0.2, 0.09, 0.03, m, 0.235, soft=0.004)
        return out + lid + roll + swirl + ties + pocket + straps(belt)
    if rank == 2:
        # Scout pack: narrow, waxed leather, rope and a hatchet loop.
        m, belt = hide("4a4a30"), hide("34241a")
        out = bag(-0.42, 0.06, 0.135, 0.075, m, 0.125, 3.4, 0.8)
        lid, at = flap(-0.42, 0.115, 0.075, hide("3c3c28"), 0.065, 0.125, 0.2)
        sides = both(bag(-0.36, -0.14, 0.05, 0.05, hide("5a3823"), 0.125, 3.2) + move(lathe([(0.052, -0.004), (0.053, 0.004)], belt, 4), (0, 0.125, -0.15)))
        sides = move(sides, (0, 0, 0))
        pockets = both(move(bag(-0.36, -0.15, 0.042, 0.05, hide("5a3823"), 0.125, 3.2), (-0.17, 0, 0)))
        for o in sides:
            bpy.data.objects.remove(o)
        rope = []
        for i in range(5):
            r = 0.062 - i * 0.004
            rope += tube([(math.cos(a) * r, 0.214 + i * 0.006, -0.27 + math.sin(a) * r * 1.15) for a in np.linspace(0, TAU, n(26, 12), endpoint=False)], [0.0075], cloth("c0a676", "twill", 0.006), 7, closed=True, smooth=False)
        closers = both(tube([(-0.06, 0.206, 0.0), (-0.062, 0.213, -0.19)], [(0.011, 0.005)], belt, 8, steps=3, power=3) + buckle((-0.061, 0.216, -0.1), steel(), 0.016, 0.013))
        return out + lid + pockets + rope + closers + straps(belt)
    if rank == 3:
        # Silk satchel with a brocade flap and tassels.
        m = silk("7a3f6b", light="d596b8")
        out = bag(-0.35, 0.0, 0.17, 0.065, m, 0.115, 3, soft=0.006)
        lid, at = flap(-0.35, 0.17, 0.065, silk("35528a", light="8fb4ec"), 0.005, 0.115, 0.24)
        out += lid + rim(at, lambda t: (t, 0.995), (0.006, 0.008), golden(), 6, 30) + both(rim(at, lambda t: (0.006, 0.35 + 0.64 * t), (0.005, 0.008), golden(), 6, 14))
        for u, v, s in ((0.5, 0.68, 0.036), (0.27, 0.6, 0.02), (0.73, 0.6, 0.02)):
            out += on(star(s, golden(), 8, 0.004, 0.62), at, u, v, 0.006)
        tassel = lathe([(0.006, 0), (0.011, -0.008), (0.008, -0.018), (0.012, -0.03), (0.016, -0.075), (0.004, -0.08)], silk("d9a441", light="ffe39a"), 12)
        for x in (-0.13, 0, 0.13):
            out += move(copy(tassel), (x, 0.195, -0.17 - 0.07 * (1 - abs(x) / 0.13)))
        for o in tassel:
            bpy.data.objects.remove(o)
        return out + straps(silk("35528a", light="8fb4ec"), low=-0.25)
    # Traveler's vault: a small strongbox on a carrying frame.
    wood, metal = mat("wood", "6a3a22"), golden()
    out = bag(-0.4, -0.05, 0.185, 0.095, wood, 0.145, 9, 1.0)
    arch = tube([(-0.187, 0.145, -0.05), (0.187, 0.145, -0.05)], [(0.098, 0.1)] * 2, wood, 28, steps=2, side=(0, 1, 0), power=2.4)
    hoops = [x for px in (-0.15, 0, 0.15) for x in tube([(px - 0.018, 0.145, -0.05), (px + 0.018, 0.145, -0.05)], [(0.106, 0.108)] * 2, metal, 28, steps=2, side=(0, 1, 0), power=2.4) + plate([(0.236, -0.4), (0.252, -0.4), (0.252, -0.05), (0.236, -0.05)], 0.036, metal, 0.003, at=px)]
    edges = [x for z in (-0.39, -0.07) for x in bag(z - 0.016, z + 0.016, 0.194, 0.104, metal, 0.145, 9, 1.0)]
    lock = move(plate(outline([(-0.034, 0.03), (0.034, 0.03)], [(0.034, 0.03), (0.03, -0.03), (0, -0.05)], [(0, -0.05), (-0.03, -0.03), (-0.034, 0.03)]), 0.018, dark(), 0.004), (0, 0.262, -0.09), (0, 0, 90))
    keyhole = ball(0.008, mat("cloth", "0a0808"), (0, 0.273, -0.085), 8) + tube([(0, 0.273, -0.088), (0, 0.272, -0.108)], [0.004], mat("cloth", "0a0808"), 6, steps=2)
    rivets = [x for px in (-0.15, 0.15) for z in (-0.34, -0.25, -0.16) for x in rivet((px, 0.252, z), 0.009, metal, (0, 1, 0))]
    blanket = tube([(-0.17, 0.12, -0.45), (0.17, 0.12, -0.45)], [0.05] * 2, cloth("3f6a6a", "twill", 0.012), 16, steps=3)
    return out + arch + hoops + edges + lock + keyhole + rivets + blanket + straps(hide("4a2d1c"))


def gadget(rank):
    """Hangs from the belt, facing out."""
    ring = move(tube([(math.cos(a) * 0.014, 0, math.sin(a) * 0.014) for a in np.linspace(0, TAU, 16, endpoint=False)], [0.0035], [iron, brass, bronze, dark, golden][rank](), 6, closed=True, smooth=False), (0, 0, 0.074))
    if rank == 0:
        big = facing(cog(0.06, 9, 0.016, iron(), 0.26))
        small = move(facing(cog(0.028, 7, 0.013, bronze(), 0.3)), (0.045, -0.018, -0.042))
        return ring + big + small + tube([(0, 0.004, 0.066), (0, 0.012, 0.0)], [(0.01, 0.003)], hide(), 6, steps=3)
    if rank == 1:
        # Wind-up mouse, seen from the side.
        body = move(tube([(0, -0.068, -0.024), (0, -0.05, -0.018), (0, -0.015, -0.004), (0, 0.025, -0.002), (0, 0.052, -0.016)], [(0.006, 0.006), (0.019, 0.018), (0.032, 0.033), (0.034, 0.036), (0.012, 0.014)], steel(), 18, steps=n(18, 9)), turn=(0, 0, 0))
        ear = lathe([(0.004, 0.002), (0.018, 0.0), (0.02, 0.004), (0.015, 0.007), (0.012, 0.003)], bronze(), 16, axis="y")
        ears = both(move(ear, (-0.02, -0.03, 0.028), (0, 0, -10), 0.72))
        wheels = both(move(cog(0.019, 10, 0.008, brass(), 0.3), (-0.032, 0.018, -0.034)) + move(cog(0.014, 8, 0.007, brass(), 0.3), (-0.025, -0.03, -0.034)))
        key = tube([(0, 0.02, 0.03), (0, 0.024, 0.056)], [0.0045], brass(), 8, steps=2) + both(move(tube([(0, math.cos(a) * 0.012, math.sin(a) * 0.012) for a in np.linspace(0, TAU, 14, endpoint=False)], [0.004], brass(), 6, closed=True, smooth=False), (0, 0.037, 0.064)), 0)[:1] + move(tube([(0, math.cos(a) * 0.012, math.sin(a) * 0.012) for a in np.linspace(0, TAU, 14, endpoint=False)], [0.004], brass(), 6, closed=True, smooth=False), (0, 0.012, 0.064))
        tail = tube([(0, 0.05, -0.016), (0, 0.08, -0.03), (0, 0.1, -0.005), (0, 0.094, 0.03)], [0.005, 0.0035, 0.003, 0.0025], hide("6b2f22"), 6, steps=n(18, 9))
        seam = [x for y in (-0.012, 0.034) for x in tube([(math.cos(a) * 0.0345, y, -0.003 + math.sin(a) * 0.0365) for a in np.linspace(0, TAU, 22, endpoint=False)], [0.0022], brass(), 5, closed=True, smooth=False)]
        return body + ears + wheels + key + tail + seam + both(ball(0.0055, mat("wet", "120c0e", light="3a2a2c"), (-0.0145, -0.05, -0.006), 8)) + ball(0.006, mat("leather", "2a1c1a"), (0, -0.07, -0.023), 8)
    if rank == 2:
        # Clockwork heart: brass chambers around a ticking movement.
        half = tube([(0, 0, -0.066), (-0.03, 0, -0.03), (-0.045, 0, 0.012), (-0.034, 0, 0.044), (-0.012, 0, 0.034)], [(0.006, 0.008), (0.023, 0.026), (0.03, 0.034), (0.025, 0.028), (0.01, 0.015)], bronze(), 16, steps=n(20, 9), side=(1, 0, 0))
        pipes = tube([(-0.024, 0, 0.05), (-0.022, 0, 0.074), (-0.045, 0, 0.088)], [0.011, 0.0095, 0.0095], brass(), 12) + tube([(0.02, 0, 0.045), (0.018, 0, 0.082), (0.036, 0.004, 0.1)], [0.013, 0.011, 0.011], brass(), 12)
        works = move(facing(cog(0.026, 10, 0.008, brass(), 0.3)), (-0.012, -0.032, 0.008)) + move(facing(cog(0.018, 8, 0.008, steel(), 0.3)), (0.022, -0.032, -0.012))
        window = lathe([(0.041, 0), (0.044, 0.004), (0.038, 0.009)], brass(), 24, axis="y", at=(0.002, -0.022, 0.0))
        back = lathe([(0.039, 0), (0.039, 0.002)], dark(), 24, axis="y", at=(0.002, -0.024, 0.0))
        return both(half) + pipes + works + window + back + ball(0.0075, mat("gem", "d8332a", light="ffb0a0", glow="ff3a24", power=0.8), (-0.012, -0.042, 0.008), 10)
    if rank == 3:
        copper, spark = mat("gold", "c0673a", light="ffc49a"), mat("gem", "bfe4ff", glow="5fb4ff", power=2.0)
        winding = tube([(math.cos(t) * (0.03 - t * 0.0002), math.sin(t) * (0.03 - t * 0.0002), -0.04 + t * 0.00135) for t in np.linspace(0, TAU * 8, n(130, 60))], [0.0058], copper, 7, smooth=False)
        core = lathe([(0.024, -0.05), (0.024, 0.035), (0.01, 0.045), (0.01, 0.055)], dark(), 16)
        ends = lathe([(0.03, -0.07), (0.044, -0.066), (0.046, -0.054), (0.03, -0.047)], dark(), 20) + lathe([(0.024, 0.03), (0.034, 0.033), (0.02, 0.043)], dark(), 18)
        ringtop = tube([(math.cos(a) * 0.026, math.sin(a) * 0.026, 0.062) for a in np.linspace(0, TAU, 22, endpoint=False)], [0.0085], copper, 10, closed=True, smooth=False)
        arcs = []
        for k, a in enumerate((200, 260, 330)):
            pts = [np.array((math.cos(math.radians(a)) * (0.034 + 0.018 * math.sin(math.pi * t)), math.sin(math.radians(a)) * (0.034 + 0.018 * math.sin(math.pi * t)), 0.062 - 0.112 * t)) + ((-1) ** i * 0.005, 0, 0) for i, t in enumerate(np.linspace(0, 1, 7))]
            arcs += tube(pts, [0.0012, 0.0028, 0.0028, 0.0012], spark, 5, smooth=False)
        return winding + core + ends + ringtop + arcs + ball(0.014, spark, (0, 0, 0.066), 12)
    # Tiny sun in a gimbal.
    heat = mat("stone", "ffb63a", glow="ff8a1c", power=2.2)
    sun = crumple(ball(0.03, heat, seg=18), 0.004, 60)
    rings = []
    for r, turn, thick in ((0.058, (90, 20, 0), 0.0055), (0.05, (62, -40, 10), 0.0045), (0.066, (100, 0, 90), 0.005)):
        rings += move(tube([(math.cos(a) * r, math.sin(a) * r, 0) for a in np.linspace(0, TAU, n(36, 16), endpoint=False)], [(thick * 0.7, thick * 1.5)], golden(), 8, closed=True, smooth=False, power=3), turn=turn)
    return ring + sun + rings + [x for z in (-0.066, 0.06) for x in lathe([(0.004, z - 0.008), (0.01, z - 0.004), (0.01, z + 0.004), (0.004, z + 0.008)], golden(), 10)]


def ward(rank):
    if rank == 0:
        # A hammered tin disc on a cord.
        tin = mat("steel", "9a9c98", wear=0.8)
        disc = crumple(refine(lathe([(0.001, -0.006), (0.055, -0.005), (0.06, -0.001), (0.06, 0.003), (0.05, 0.004), (0.001, 0.007)], tin, 26, axis="y")), 0.0025, 45)
        mark = facing(plate([(-0.007, -0.036), (0.007, -0.036), (0.007, 0.0), (0.03, 0.026), (0.02, 0.034), (0, 0.014), (-0.02, 0.034), (-0.03, 0.026), (-0.007, 0.0)], 0.005, dark(), 0.0015, at=-0.009))
        return disc + mark + tube([(-0.016, 0, 0.055), (-0.02, 0, 0.09), (0, 0, 0.11), (0.02, 0, 0.09), (0.016, 0, 0.055)], [0.004], hide(), 6)
    kite = lambda s: outline([(0, -0.082 * s), (0.045 * s, -0.035 * s), (0.056 * s, 0.045 * s)], [(0.056 * s, 0.045 * s), (0, 0.066 * s), (-0.056 * s, 0.045 * s)], [(-0.056 * s, 0.045 * s), (-0.045 * s, -0.035 * s), (0, -0.082 * s)])
    if rank == 1:
        out = facing(plate(kite(1), 0.012, brass(), 0.004) + plate(kite(0.8), 0.018, mat("leather", "3f5a4a"), 0.003, dome=0.003))
        cross = facing(plate([(-0.005, -0.055), (0.005, -0.055), (0.005, 0.042), (-0.005, 0.042)], 0.026, brass(), 0.002) + plate([(-0.04, 0.008), (0.04, 0.008), (0.04, 0.018), (-0.04, 0.018)], 0.026, brass(), 0.002))
        return out + cross + rivet((0, -0.012, 0.013), 0.013, brass(), (0, -1, 0)) + chain([(0, 0, 0.066), (0, 0, 0.112)], 0.0028, brass(), 0.013)
    if rank == 2:
        # Rings of steel around a red pulse.
        rings = [x for r, m in ((0.062, steel()), (0.043, dark())) for x in lathe([(r - 0.009, -0.008), (r, -0.007), (r, 0.007), (r - 0.009, 0.008), (r - 0.011, 0.0)], m, 32, axis="y")]
        spokes = around(facing(plate([(-0.007, 0.026), (0.007, 0.026), (0.011, 0.07), (0, 0.078), (-0.011, 0.07)], 0.014, brass(), 0.003)), 6, 0, 1)
        core = lathe([(0.026, -0.004), (0.026, 0.006), (0.015, 0.014), (0.001, 0.016)], mat("gem", "d8332a", light="ffb8a0", glow="ff3a24", power=1.0), 8, axis="y", sharp=8)
        return rings + spokes + core
    if rank == 3:
        # Six hinged plates held just apart by the barrier behind them.
        light = mat("gem", "8fd4ff", glow="48a8ff", power=1.8)
        leaf = facing(plate([(-0.029, 0.026), (0.029, 0.026), (0.043, 0.062), (0.03, 0.08), (-0.03, 0.08), (-0.043, 0.062)], 0.014, mat("steel", "8f9fb4"), 0.004, dome=0.003))
        leaves = around(leaf, 6, 0, 1)
        behind = lathe([(0.066, -0.003), (0.066, 0.001)], light, 6, axis="y", spin=0)
        hub = lathe([(0.029, 0), (0.029, 0.012), (0.018, 0.018), (0.001, 0.019)], mat("steel", "d3dbea"), 6, axis="y", sharp=12)
        return leaves + behind + hub + ball(0.0105, light, (0, -0.018, 0), 10)
    # Titan ward: a stern stone face in a gold frame.
    rock = mat("stone", "6d675f", light="c9bda8")
    out = facing(plate(kite(1.22), 0.022, golden(), 0.006) + plate(kite(1.02), 0.034, rock, 0.006))
    brow = facing(plate([(-0.046, 0.03), (0, 0.012), (0.046, 0.03), (0.046, 0.044), (0, 0.03), (-0.046, 0.044)], 0.05, rock, 0.006))
    nose = facing(plate([(-0.008, 0.02), (0.008, 0.02), (0.014, -0.02), (-0.014, -0.02)], 0.054, rock, 0.006))
    mouth = facing(plate([(-0.026, -0.036), (0.026, -0.036), (0.018, -0.044), (-0.018, -0.044)], 0.036, dark(), 0.002))
    eyes = both(facing(plate([(-0.036, 0.018), (-0.012, 0.008), (-0.014, 0.0), (-0.032, 0.006)], 0.037, mat("gem", "ffc24a", glow="ff9a1c", power=1.6), 0.002)))
    return out + brow + nose + mouth + eyes + both(facing(plate([(-0.078, 0.03), (-0.06, 0.03), (-0.06, 0.09), (-0.075, 0.075)], 0.026, golden(), 0.004)))


ARM = [(0.055, -0.095), (0.057, -0.04), (0.066, 0.04), (0.073, 0.1)]


def guard(profile, m, thick=0.006, **k):
    at = round_(profile, 1.0, 0.95, **k)
    return shell(at, 30, 10, thick, m, True, sharp=60), at


def bracers(rank):
    if rank == 0:
        out, at = guard(ARM, iron())
        out += [x for v in (0.04, 0.96) for x in rim(at, lambda t, v=v: (t, v), (0.005, 0.007), mat("iron", "57504a"), 6, 30, True)]
        for v in (0.28, 0.7):
            out += rim(at, lambda t, v=v: (t, v), (0.005, 0.011), hide(), 8, 30, True, 3) + move(buckle((0, 0, 0), brass(), 0.014, 0.013), np.array(at(0, v)) * (1, 1.09, 1))
        return out
    if rank == 1:
        # Three lames that slide over each other.
        out = []
        for i in range(3):
            z = -0.098 + i * 0.06
            got, at = guard([(0.054 + i * 0.006, z), (0.06 + i * 0.006, z + 0.03), (0.066 + i * 0.006, z + 0.078)], steel())
            out += got + rim(at, lambda t: (t, 0.97), (0.0045, 0.006), bright(), 6, 30, True)
            out += studs(at, [(u, 0.72) for u in (0.12, 0.38, 0.62, 0.88)], 0.007, brass())
        return out
    if rank == 2:
        out, at = guard(ARM, steel())
        quartz = mat("gem", "9fb6ea", shade="4a55a8", light="ffffff", glow="6f8fe0", power=0.3)
        out += [x for v in (0.03, 0.97) for x in rim(at, lambda t, v=v: (t, v), (0.006, 0.009), brass(), 8, 30, True)]
        ridge = []
        for i, z in enumerate((-0.05, 0.0, 0.055)):
            for x in (0, -0.02, 0.02):
                ridge += shard([(x, -0.05, z - 0.02), (x * 1.7, -0.085 + abs(x) * 0.5, z + 0.035)], 0.014 if not x else 0.009, quartz, 6, i + int(x * 100) + 5)
        return out + ridge
    if rank == 3:
        # Vambrace with an elbow wing.
        flare = lambda u, t: 0.05 * front((u + 0.03) % 1) ** 2 * step(t, 0.7, 1.0)
        out, at = guard([(0.054, -0.105), (0.057, -0.04), (0.067, 0.05), (0.075, 0.115)], bright(), fold=flare)
        out += [x for v in (0.03, 0.98) for x in rim(at, lambda t, v=v: (t, v), (0.006, 0.0075), golden(), 8, 34, True)]
        out += rim(at, lambda t: (0, 0.05 + 0.9 * t), (0.005, 0.008), bright(), 8, 12)
        shield = plate(outline([(0, -0.04), (0.024, -0.01), (0.027, 0.03)], [(0.027, 0.03), (0, 0.038), (-0.027, 0.03)], [(-0.027, 0.03), (-0.024, -0.01), (0, -0.04)]), 0.009, golden(), 0.003, dome=0.004)
        return out + on(shield, at, 0, 0.42, 0.006) + [x for v in (0.2, 0.68) for x in rim(at, lambda t, v=v: (0.16 + 0.68 * t, v), (0.004, 0.009), hide("4a2d1c"), 6, 24, power=3)]
    red = mat("steel", "8c2f24", shade="250909", light="ef8a62")
    out, at = guard([(0.054, -0.1), (0.058, -0.04), (0.066, 0.05), (0.072, 0.11)], dark())
    out += scales(at, 8, 6, (0.05, 0.052), red, 0.005, 0.4, 0.06, 0.95, wrap=True)
    out += rim(at, lambda t: (t, 0.02), (0.007, 0.01), golden(), 8, 30, True)
    claws = both([x for i in range(1, 3) for x in horn([(-0.02 * i, -0.055, 0.08), (-0.03 * i, -0.085, 0.125), (-0.034 * i, -0.082, 0.175 - i * 0.012)], 0.014, ivory(), 3, 8, 10)]) + horn([(0, -0.06, 0.08), (0, -0.095, 0.13), (0, -0.09, 0.19)], 0.016, ivory(), 3, 8, 10)
    return out + claws + rim(at, lambda t: (t, 0.93), (0.008, 0.012), dark(), 8, 30, True)


def cuffs(rank):
    wave = lambda u, t: 0.004 * math.sin(u * TAU * 7) * t + 0.002 * math.sin(t * 25 + u * 9)
    bell = [(0.053, -0.095), (0.056, -0.04), (0.062, 0.02), (0.078, 0.1)]
    if rank == 0:
        m = cloth(LINEN)
        out = []
        at = round_(ARM, 1, 0.95, fold=wave)
        out += shell(at, 40, 12, 0.006, m, True, sharp=75, wide=0.38, high=0.2)
        for i in range(5):
            out += tube([(-math.sin(a) * (0.061 + 0.003 * i), -math.cos(a) * (0.058 + 0.003 * i), -0.075 + i * 0.036 + 0.014 * math.sin(a)) for a in np.linspace(0, TAU, n(26, 12), endpoint=False)], [(0.004, 0.015)], cloth("b5a585"), 8, closed=True, smooth=False)
        return out
    if rank == 1:
        out = shell(round_(bell, 1, 0.95, fold=wave), 40, 12, 0.008, cloth("5c6650", "twill", 0.009), True, sharp=75, wide=0.38, high=0.2)
        at = round_(bell, 1.0, 0.95)
        out += [x for v, w in ((0.06, 0.016), (0.95, 0.017)) for x in rim(at, lambda t, v=v: (t, v), (0.009, w), cloth("b9a98a", "twill", 0.01), 8, 34, True)]
        return out + [x for v in (0.3, 0.48, 0.66) for x in studs(at, [(0.0, v)], 0.011, mat("wood", "5a3a22"))]
    if rank == 2:
        m = silk("55345c", light="b07fb0")
        out = shell(round_(bell, 1, 0.95, fold=lambda u, t: 0.009 * math.sin(u * TAU * 8) * t), 60, 12, 0.006, m, True, sharp=75, lining=silk("a8874e"))
        at = round_(bell, 1, 0.95)
        out += rim(at, lambda t: (t, 0.05), (0.006, 0.013), brass(), 8, 32, True) + rim(at, lambda t: (t, 0.42), (0.006, 0.012), silk("a8874e"), 8, 32, True)
        return out + on(plate(outline([(0, -0.02), (0.018, 0), (0, 0.02)], [(0, 0.02), (-0.018, 0), (0, -0.02)]), 0.012, brass(), 0.004), at, 0, 0.42, 0.008)
    if rank == 3:
        out, at = guard(ARM, cloth("2c4068", "twill", 0.008))
        silver, rune = mat("steel", "b8c2cf"), mat("gem", "a8dcff", glow="58b4ff", power=1.6)
        out += [x for v in (0.04, 0.96) for x in rim(at, lambda t, v=v: (t, v), (0.006, 0.01), silver, 8, 30, True)]
        band = lambda u, v: np.array(at(u, 0.3 + 0.4 * v)) * (1.07, 1.07, 1)
        out += shell(band, 30, 3, 0.005, mat("leather", "1b2338"), True)
        for i in range(8):
            for line in ([(0, 0.022), (0, -0.022)], [(-0.01, 0.012), (0.01, 0.0)], [(0.01, 0.0), (-0.01, -0.012)])[: 2 + i % 2]:
                out += on(tube([(0, y * (-1) ** i, z) for y, z in line], [0.0028], rune, 5, steps=2), band, i / 8, 0.5, 0.002)
        return out
    night, silver = silk("202a5c", shade="0a0d26", light="6a78c8"), mat("steel", "d3dbea")
    flare = [(0.053, -0.1), (0.056, -0.04), (0.064, 0.02), (0.09, 0.105)]
    out = shell(round_(flare, 1, 0.95, limit=lambda u: 1 - 0.13 * abs(math.sin(u * math.pi * 5)), fold=lambda u, t: 0.005 * math.sin(u * TAU * 5) * t), 60, 12, 0.006, night, True, sharp=75, lining=silk("6f5a96"))
    at = round_(flare, 1, 0.95)
    out += rim(at, lambda t: (t, 0.05), (0.006, 0.01), silver, 8, 32, True) + rim(at, lambda t: (t, 0.34), (0.005, 0.006), silver, 8, 32, True)
    glint = mat("gem", "eef4ff", glow="b8ccff", power=1.0)
    return out + on(star(0.026, glint, 4, 0.007), at, 0, 0.34, 0.009) + [x for u, v, r in ((0.12, 0.62, 0.014), (0.9, 0.55, 0.011), (0.3, 0.6, 0.012), (0.72, 0.62, 0.014)) for x in on(star(r, silver), at, u, v, 0.007)]


def bands(rank):
    tone = ["8a5f3a", "6e4328", "4d5230", "33303f", "6e2a22"][rank]
    m = hide(tone)
    out, at = guard(ARM, m, 0.008)
    trim = hide(["5a3823", "3b2417", "34241a", "1c1a24", "2d1a17"][rank])
    out += [x for v in (0.04, 0.96) for x in rim(at, lambda t, v=v: (t, v), (0.005, 0.009), trim, 8, 30, True)]
    if rank == 0:
        lace = []
        for i in range(5):
            v = 0.16 + i * 0.15
            a, b = (np.array(at(u % 1, v + s)) * 1.07 for u, s in ((-0.045, 0), (0.045, 0.12)))
            c, d = (np.array(at(u % 1, v + s)) * 1.07 for u, s in ((0.045, 0), (-0.045, 0.12)))
            lace += tube([a, b], [0.0032], mat("cloth", "cdb78a"), 5, steps=2) + tube([c, d], [0.0032], mat("cloth", "cdb78a"), 5, steps=2)
        return out + lace
    if rank == 1:
        out += studs(at, [((i + 0.5 * (j % 2)) / 9, 0.2 + j * 0.2) for j in range(4) for i in range(9)], 0.0085, steel())
        return out
    if rank == 2:
        # Archer's guard: a stiff plate held by three straps.
        shield = shell(lambda u, v: np.array(at((u * 0.34 - 0.17) % 1, 0.08 + 0.84 * v)) * (1.11, 1.11, 1), 14, 10, 0.007, hide("7a5230"), sharp=60)
        out += shield + [x for v in (0.2, 0.5, 0.8) for x in rim(at, lambda t, v=v: (0.15 + 0.7 * t, v), (0.005, 0.01), trim, 8, 22, power=3) + both(studs(lambda u, w: np.array(at(u, w)) * 1.12, [(0.15, v)], 0.0075, brass()))]
        leaf = plate(outline([(0, -0.04), (0.017, 0), (0, 0.05)], [(0, 0.05), (-0.017, 0), (0, -0.04)]), 0.006, brass(), 0.002, dome=0.003)
        return out + on(leaf, lambda u, v: np.array(at(u, v)) * (1.12, 1.12, 1), 0, 0.5, 0.002)
    if rank == 3:
        # Shadow bands: overlapping straps and two hidden blades.
        for i in range(5):
            out += tube([(-math.sin(a) * (0.063 + 0.003 * i), -math.cos(a) * (0.06 + 0.003 * i), -0.07 + i * 0.034 + 0.012 * math.sin(a * 1 + i)) for a in np.linspace(0, TAU, n(26, 12), endpoint=False)], [(0.004, 0.0125)], mat("leather", "4a3d5c" if i % 2 else "2a2734"), 8, closed=True, smooth=False, power=3)
        knife = plate([(-0.008, -0.055), (0.008, -0.055), (0.01, 0.02), (0, 0.06), (-0.01, 0.02)], 0.006, mat("steel", "aab0c4"), 0.002)
        return out + [x for u in (0.04, 0.96) for x in on(copy(knife), lambda a, v: np.array(at(a, v)) * (1.2, 1.2, 1), u, 0.45, 0.002, 180)] + on(knife, lambda a, v: np.array(at(a, v)) * (1.0, 1.0, 1), 0.5, 0.45, -0.02)
    out += scales(at, 9, 5, (0.046, 0.055), mat("leather", "7c2f25", light="e58a66", shade="230a0a"), 0.0045, 0.4, 0.12, 0.9, wrap=True)
    return out + [x for v in (0.06, 0.94) for x in studs(lambda u, w: np.array(at(u, w)) * 1.08, [(i / 8, v) for i in range(8)], 0.007, golden())]


WORN = dict(helm=helm, hood=hood, cap=cap, goggles=goggles, cloak=cloak, pack=pack, gadget=gadget, ward=ward, bracers=bracers, cuffs=cuffs, bands=bands)


# Chest pieces, for pictures only. The armor on a hero is part of the body model.
BODY = [(0.085, 0.3), (0.15, 0.275), (0.215, 0.235), (0.235, 0.16), (0.225, 0.05), (0.195, -0.08), (0.188, -0.14), (0.215, -0.24), (0.225, -0.3)]


def torso(m, body=BODY, deep=0.62, neck=0.06, fold=None, low=None, lining=None, thick=0.008, wide=1.3, high=0.66):
    at = round_(body, 1, deep, fold=fold, power=2.3, limit=low or (lambda u: 1.0))
    place = lambda u, v: at(u, neck + (1 - neck) * v)
    return shell(place, 72, 34, thick, m, True, sharp=60, lining=lining or cloth("1c1716"), wide=wide, high=high), place


def sleeve(m, long=0.2, r=0.078, end=0.07, out=0.75, fold=0.004, lining=None, thick=0.006):
    """The left sleeve, hanging a little away from the body."""
    a0 = Vector((-0.185, 0.0, 0.215))
    ahead = Vector((-out, -0.05, -1)).normalized()
    q = ahead.to_track_quat("Z", "Y")

    def place(u, v):
        k = r + (end - r) * v + fold * math.sin(v * 22 + math.sin(TAU * u) * 1.5) + 0.02 * math.sin(math.pi * min(1, v * 1.6)) * (v < 0.6)
        p = q @ Vector((math.cos(TAU * u) * k, math.sin(TAU * u) * k, v * long))
        return tuple(a0 + p)

    return shell(place, 28, 14, thick, m, True, sharp=60, lining=lining or cloth("1c1716"), wide=0.45, high=long), place


def pauldron(m, layers=3, size=1.0, trim=None, drop=0.052, point=0.0):
    out = []
    for i in reversed(range(layers)):
        r = (0.098 - 0.004 * i) * size
        p = round_([(0.004, 0.075), (0.05, 0.066), (0.085, 0.035), (0.1, -0.015), (0.102 + point, -0.05)], r / 0.1, r / 0.1 * 1.02)
        got = shell(p, 30, 9, 0.007, m, True)
        if trim:
            got += rim(p, lambda t: (t, 0.98), (0.0055, 0.0065), trim, 8, 30, True)
        out += move(got, (-0.225 - 0.034 * i, -0.004, 0.215 - drop * i), (0, -28 - 9 * i, 0))
    return out


def belt(place, v, m, buckle_=None, tall=0.02, lift=1.03):
    ring = lambda u, w: np.array(place(u, v)) * (lift, lift, 1)
    out = rim(ring, lambda t: (t, 0), (0.007, tall), m, 8, 60, True, 3)
    return out + (move(buckle((0, 0, 0), buckle_, 0.026, 0.024), np.array(ring(0, 0)) + (0, -0.012, 0)) if buckle_ else [])


def mail(rank):
    rings = dict(pattern="mail", size=0.02)
    if rank == 0:
        m = mat("iron", "6d6a68", **rings)
        out, at = torso(m)
        arm, sl = sleeve(m, 0.17, 0.08, 0.082)
        return out + both(arm + rim(sl, lambda t: (t, 0.98), [0.007], hide(), 6, 26, True)) + belt(at, 0.62, hide(), iron()) + rim(at, lambda t: (t, 0.01), [0.012], hide(), 8, 40, True) + rim(at, lambda t: (t, 0.99), [0.007], hide(), 6, 50, True)
    if rank == 1:
        m = mat("steel", "8f9aa6")
        out, at = torso(hide("4a2d1c"))
        out += scales(at, 22, 12, (0.072, 0.066), m, 0.005, 0.4, 0.14, 0.97, wrap=True)
        arm, sl = sleeve(mat("steel", "97a2ae", **rings), 0.16, 0.08, 0.08)
        return out + both(arm + pauldron(steel(), 1, 0.95, brass())) + belt(at, 0.63, hide("3b2417"), brass(), lift=1.07) + rim(at, lambda t: (t, 0.01), [0.014], hide("3b2417"), 8, 40, True)
    if rank == 2:
        m = mat("steel", "8a94a8", **rings)
        quartz = mat("gem", "9fb6ea", shade="4a55a8", light="ffffff", glow="6f8fe0", power=0.3)
        out, at = torso(m)
        arm, sl = sleeve(m, 0.17, 0.08, 0.08)
        plates = facing(plate(outline([(0, -0.1), (0.075, -0.03), (0.1, 0.09)], [(0.1, 0.09), (0.04, 0.12), (0, 0.085), (-0.04, 0.12), (-0.1, 0.09)], [(-0.1, 0.09), (-0.075, -0.03), (0, -0.1)]), 0.012, steel(), 0.004))
        cluster = shard([(0, -0.15, 0.055), (0, -0.165, 0.165)], 0.026, quartz, 6, 3) + both(shard([(-0.02, -0.15, 0.06), (-0.06, -0.165, 0.135)], 0.017, quartz, 6, 5))
        spikes = [x for i in range(4) for x in shard([(-0.2 - i * 0.026, -0.03, 0.27 - i * 0.016), (-0.225 - i * 0.04, -0.045, 0.355 - i * 0.035)], 0.02 - i * 0.002, quartz, 6, i + 2)]
        return out + move(plates, (0, -0.148, 0.09), (4, 0, 0)) + cluster + both(arm + pauldron(steel(), 2, 0.95, brass()) + spikes) + belt(at, 0.63, hide("2f3a4c"), brass()) + rim(at, lambda t: (t, 0.01), [0.013], brass(), 8, 40, True)
    if rank == 3:
        moon = mat("steel", "a9b9d6", shade="2c3a5e", light="f2f7ff", **rings)
        silver = mat("steel", "c3ccd6", shade="47546b")
        out, at = torso(moon)
        arm, sl = sleeve(moon, 0.17, 0.08, 0.08)
        inner = [(0.062 * math.cos(a) - 0.0, 0.062 * math.sin(a) + 0.03) for a in np.linspace(math.radians(8), math.radians(-188), 20)]
        outer = [(0.1 * math.cos(a), 0.1 * math.sin(a)) for a in np.linspace(math.radians(-196), math.radians(16), 26)]
        crescent = facing(plate(np.array(inner + outer), 0.016, silver, 0.005))
        tabard = shell(lambda u, v: (np.array(at((u - 0.5) * 0.2 % 1, 0.62 + v * 0.42 - 0.04 * abs(2 * u - 1))) * (1.0, 1.08, 1)), 14, 12, 0.007, silk("2c4068", light="7fa0d8"))
        return out + move(crescent, (0, -0.152, 0.09), (4, 0, 0)) + ball(0.022, mat("gem", "dbe6f7", shade="7a8fc0", light="ffffff", glow="8fb0e8", power=0.5), (0, -0.156, 0.11), 14) + tabard + both(arm + pauldron(silver, 3, 1.0, silver, point=0.012)) + belt(at, 0.62, hide("23344a"), silver, lift=1.06) + rim(at, lambda t: (t, 0.01), [0.014], silver, 8, 40, True)
    dawn = mat("gold", "d8a24c", shade="6b2f14", light="fff0b8", **rings)
    out, at = torso(dawn)
    arm, sl = sleeve(dawn, 0.17, 0.08, 0.08)
    rays = [x for i in range(11) for x in move(plate([(-0.012, 0.04), (0.012, 0.04), (0.003, 0.115 if i % 2 else 0.09), (-0.003, 0.115 if i % 2 else 0.09)], 0.012, golden(), 0.003), turn=(-90 + i * 18, 0, 0))]
    rose = mat("steel", "c8806a", shade="4d1a1c", light="ffd8b8")
    sun = facing(rays) + lathe([(0.05, -0.006), (0.052, 0.008), (0.04, 0.014), (0.001, 0.017)], mat("gem", "ff9a3a", light="fff0b0", glow="ff8a1c", power=0.7), 24, axis="y")
    bar_ = facing(plate([(-0.12, -0.012), (0.12, -0.012), (0.1, 0.006), (-0.1, 0.006)], 0.022, golden(), 0.004))
    skirt = shell(lambda u, v: (np.array(at((u - 0.5) * 0.24 % 1, 0.62 + v * 0.42 - 0.05 * abs(2 * u - 1))) * (1.0, 1.08, 1)), 14, 12, 0.007, silk("a8321e", light="f08a4a"))
    return out + move(sun + bar_, (0, -0.15, 0.075), (4, 0, 0)) + skirt + both(arm + pauldron(rose, 3, 1.05, golden(), point=0.016)) + belt(at, 0.62, hide("5b2320"), golden(), lift=1.06) + rim(at, lambda t: (t, 0.01), [0.015], golden(), 8, 40, True)


CUIRASS = [(0.095, 0.27), (0.15, 0.25), (0.195, 0.205), (0.215, 0.13), (0.21, 0.04), (0.182, -0.07), (0.172, -0.115), (0.19, -0.16)]


def plate_(rank):
    ridge = lambda k: lambda u, t: k * front(u) ** 12 * math.sin(math.pi * t) + 0.012 * front(u) * math.sin(math.pi * min(1, t * 1.25))

    def tassets(m, rows=3, trim=None, drop=0.062):
        out = []
        for i in reversed(range(rows)):
            p = round_([(0.182 + i * 0.012, -0.13 - i * drop), (0.2 + i * 0.012, -0.17 - i * drop), (0.212 + i * 0.012, -0.21 - i * drop)], 1, 0.68, power=2.3)
            out += shell(p, 60, 4, 0.007, m, True) + (rim(p, lambda t: (t, 0.97), [0.0055], trim, 6, 56, True) if trim else [])
        return out

    if rank == 0:
        m = iron()
        out, at = torso(m, CUIRASS, 0.68, 0.05, ridge(0.0))
        arms = both(pauldron(m, 1, 0.92))
        straps_ = both(tube([(-0.12, -0.13, 0.19), (-0.13, -0.06, 0.265), (-0.13, 0.06, 0.26)], [(0.02, 0.006)], hide(), 8, side=(1, 0, 0), power=3))
        return out + arms + straps_ + tassets(m, 1) + belt(at, 0.86, hide(), iron()) + studs(at, [(u, v) for u in (0.12, 0.88) for v in (0.3, 0.5, 0.7)], 0.009, mat("iron", "57504a")) + rim(at, lambda t: (t, 0.01), [0.009], mat("iron", "57504a"), 6, 40, True)
    if rank == 1:
        # Muscled bronze.
        m = mat("gold", "b0743c", shade="4a2414", light="ffd69a")

        def chest(u, t):
            a = (u if u < 0.5 else u - 1) * TAU
            pec = 0.028 * math.exp(-((abs(a) - 0.42) / 0.32) ** 2 - ((t - 0.42) / 0.13) ** 2)
            abs_ = 0.009 * math.exp(-((abs(a) - 0.17) / 0.12) ** 2) * (0.5 + 0.5 * math.sin((t - 0.56) * 42)) * step(t, 0.56, 0.62) * (1 - step(t, 0.9, 0.95))
            return pec + abs_ - 0.007 * math.exp(-((a) / 0.05) ** 2) * step(t, 0.3, 0.45)

        out, at = torso(m, CUIRASS, 0.7, 0.05, chest)
        strips = []
        for i in range(9):
            u = (i - 4) * 0.052
            strips += tube([np.array(at(u % 1, 0.95)) * 1.01, np.array(at(u % 1, 1)) * (1.08, 1.1, 1) + (0, 0, -0.07), np.array(at(u % 1, 1)) * (1.12, 1.14, 1) + (0, 0, -0.14)], [(0.021, 0.006)], hide("6b2f22"), 8, steps=5, power=3) + rivet(np.array(at(u % 1, 1)) * (1.1, 1.17, 1) + (0, 0, -0.115), 0.01, brass(), (0, -1, 0))
        shoulders = both(tube([(-0.12, -0.13, 0.19), (-0.135, -0.06, 0.275), (-0.135, 0.06, 0.265)], [(0.032, 0.009)], m, 8, side=(1, 0, 0), power=3) + rivet((-0.123, -0.142, 0.185), 0.014, brass(), (0, -1, 0.2)))
        return out + strips + shoulders + [x for v in (0.01, 0.985) for x in rim(at, lambda t, v=v: (t, v), [0.009], brass(), 8, 50, True)]
    if rank == 2:
        out, at = torso(steel(), CUIRASS, 0.7, 0.05, ridge(0.022))
        arms = both(pauldron(steel(), 3, 1.0))
        collar = shell(round_([(0.09, 0.345), (0.095, 0.3), (0.125, 0.265)], 1, 0.85), 34, 5, 0.007, steel(), True)
        lines = both([x for i in range(3) for x in rim(at, lambda t, i=i: (0.045 + 0.05 * i + 0.03 * (1 - t), 0.88 - 0.62 * t), [0.004], bright(), 6, 18)])
        return out + arms + collar + lines + tassets(steel(), 2, bright()) + belt(at, 0.86, hide("3b2417"), steel())
    if rank == 3:
        # Knight's: broad blue-lacquered field with a raised tower.
        out, at = torso(bright(), CUIRASS, 0.72, 0.05, ridge(0.016))
        blue = mat("steel", "34528a", shade="101c3c", light="9fc0f0")
        field = shell(lambda u, v: np.array(at(((u - 0.5) * 0.36) % 1, 0.24 + v * (0.5 - 0.16 * abs(2 * u - 1)))) * (1.02, 1.05, 1), 26, 12, 0.006, blue)
        tower = facing(plate([(-0.03, -0.045), (0.03, -0.045), (0.026, 0.025), (0.036, 0.035), (0.036, 0.06), (0.02, 0.06), (0.02, 0.048), (0.008, 0.048), (0.008, 0.06), (-0.008, 0.06), (-0.008, 0.048), (-0.02, 0.048), (-0.02, 0.06), (-0.036, 0.06), (-0.036, 0.035), (-0.026, 0.025)], 0.014, golden(), 0.003))
        collar = shell(round_([(0.1, 0.375), (0.096, 0.31), (0.13, 0.262)], 1, 0.88), 34, 6, 0.007, bright(), True)
        arms = both(pauldron(bright(), 3, 1.12, golden()) + shell(lambda u, v: (-0.2 - 0.05 * v - 0.02 * math.sin(math.pi * u), -0.075 + 0.15 * u, 0.29 + 0.085 * v - 0.02 * abs(2 * u - 1)), 14, 6, 0.008, bright()))
        return out + field + move(tower, (0, -0.176, 0.085), (3, 0, 0)) + collar + arms + tassets(bright(), 3, golden(), 0.055) + belt(at, 0.86, hide("23344a"), golden()) + rim(at, lambda t: (t, 0.01), [0.01], golden(), 8, 40, True)
    red = mat("steel", "8c2f24", shade="250909", light="ef8a62")
    out, at = torso(dark(), CUIRASS, 0.72, 0.05, ridge(0.018))
    out += scales(at, 18, 9, (0.075, 0.07), red, 0.006, 0.4, 0.2, 0.85, wrap=True)
    keel = [x for i in range(4) for x in move(facing(plate(outline([(0, -0.05), (0.045 - i * 0.004, 0.012), (0.055 - i * 0.006, 0.035)], [(0.055 - i * 0.006, 0.035), (0, 0.02), (-0.055 + i * 0.006, 0.035)], [(-0.055 + i * 0.006, 0.035), (-0.045 + i * 0.004, 0.012), (0, -0.05)]), 0.018, golden(), 0.005)), (0, -0.172 + i * 0.007, 0.15 - i * 0.062), (8 - i * 7, 0, 0))]
    spikes = both(pauldron(red, 3, 1.14, golden(), point=0.02) + [x for i in range(3) for x in horn([(-0.22 - i * 0.045, -0.01, 0.275 - i * 0.035), (-0.255 - i * 0.05, -0.012, 0.335 - i * 0.035), (-0.25 - i * 0.055, -0.02, 0.41 - i * 0.045)], 0.021 - i * 0.002, ivory(), 5, 10, 14)])
    collar = shell(round_([(0.115, 0.36), (0.1, 0.31), (0.13, 0.262)], 1, 0.88), 34, 6, 0.007, dark(), True)
    return out + keel + spikes + collar + tassets(red, 3, golden(), 0.055) + belt(at, 0.87, hide("2d1a17"), golden(), lift=1.06)


GOWN = [(0.085, 0.3), (0.15, 0.275), (0.205, 0.235), (0.215, 0.15), (0.2, 0.04), (0.175, -0.06), (0.17, -0.1), (0.21, -0.22), (0.25, -0.36), (0.275, -0.48)]


def robe(rank):
    color = [LINEN, "5c6650", "55345c", "2f5f86", "202a5c"][rank]
    m = [lambda: cloth(LINEN), lambda: cloth("5c6650", "twill", 0.011), lambda: silk("55345c", light="b07fb0"), lambda: silk("3a6f98", shade="122c50", light="c0ecff"), lambda: silk("202a5c", shade="0a0d26", light="6a78c8")][rank]()
    folds = lambda u, t: (0.016 * math.sin(u * TAU * 11 + 0.6) + 0.008 * math.sin(u * TAU * 19)) * step(t, 0.55, 0.95) + 0.003 * math.sin(u * TAU * 8 + t * 14)
    inner = [cloth("5b4a36"), cloth("3b3a2e"), silk("a8874e"), silk("d9e6ee"), silk("6f5a96")][rank]
    out, at = torso(m, GOWN, 0.66, 0.05, folds, lining=inner, high=0.85)
    arm, sl = sleeve(m, 0.33, 0.075, [0.085, 0.09, 0.125, 0.125, 0.14][rank], 0.62, 0.006, inner)
    trim = [cloth("7d6a4c", "twill", 0.01), cloth("b9a98a", "twill", 0.01), brass(), mat("steel", "c4d4e2"), mat("steel", "d3dbea")][rank]
    out += both(arm + rim(sl, lambda t: (t, 0.98), (0.007, 0.012), trim, 8, 30, True)) + rim(at, lambda t: (t, 0.985), (0.007, 0.013), trim, 8, 90, True)
    # Crossed front, or a hanging panel from the third rank.
    lapel = both(tube([np.array(at(0.16, 0.02)) * 1.02, np.array(at(0.075, 0.22)) * (1.02, 1.05, 1), np.array(at(0.99, 0.54)) * (1.0, 1.06, 1)], [(0.006, 0.019)], trim if rank < 2 else inner, 8, steps=n(16, 8), power=3))
    out += lapel
    if rank >= 2:
        panel = lambda u, v: np.array(at(((u - 0.5) * 0.15) % 1, 0.55 + 0.42 * v - 0.05 * abs(2 * u - 1) * v)) * (1, 1.07, 1) + (0, -0.006 - 0.02 * v, 0)
        out += shell(panel, 14, 14, 0.006, inner) + both(rim(panel, lambda t: (0.02, t), [0.005], trim, 6, 18)) + rim(panel, lambda t: (t, 0.99), [0.005], trim, 6, 14)
    sash = [hide(), hide("4a2d1c"), silk("a8874e"), hide("1f3452"), silk("6f5a96")][rank]
    out += belt(at, 0.55, sash, [None, brass(), None, trim, None][rank], 0.026, 1.05)
    if rank == 0:
        return out + tube([(0.02, -0.13, -0.09), (0.03, -0.155, -0.2), (0.025, -0.16, -0.28)], [(0.013, 0.005)], sash, 6) + ball(0.02, sash, (0.01, -0.135, -0.085), 10)
    if rank == 1:
        hood_ = tube([(-0.1, -0.07, 0.27), (-0.135, 0.02, 0.31), (0, 0.1, 0.33), (0.135, 0.02, 0.31), (0.1, -0.07, 0.27)], [0.018, 0.04, 0.05, 0.04, 0.018], m, 12, steps=n(24, 11), rough=0.2)
        return out + hood_
    if rank == 2:
        return out + both(shell(lambda u, v: np.array(at(0.09 + u * 0.36, 0.0 + v * 0.27)) * (1.09, 1.09, 1) + (0, 0, 0.012), 22, 7, 0.007, m, sharp=70)) + on(plate(outline([(0, -0.032), (0.028, 0), (0, 0.032)], [(0, 0.032), (-0.028, 0), (0, -0.032)]), 0.014, brass(), 0.004), at, 0, 0.55, 0.022)
    if rank == 3:
        # Frostweave: a mantle that ends in icicles.
        ice = mat("gem", "bfe8f8", shade="3f86b0", light="ffffff", glow="4a9ccc", power=0.3)
        mantle = lambda u, v: np.array(at(u, 0.0 + v * 0.26)) * (1.1, 1.12, 1) + (0, 0, 0.012)
        out += shell(mantle, 56, 7, 0.008, silk("d9e6ee", shade="5a7fa0"), True, sharp=70)
        for i in range(22):
            p = np.array(mantle(i / 22, 0.97))
            out += shard([p, p * (1.02, 1.03, 1) + (0, 0, -0.04 - 0.025 * (i % 3))], 0.0125, ice, 5, i)
        return out + on(star(0.034, ice, 6, 0.01, 0.5), at, 0, 0.55, 0.026)
    glint, silver = mat("gem", "eef4ff", glow="b8ccff", power=1.0), trim
    for i, (u, v, r) in enumerate([(0.1, 0.72, 0.022), (0.17, 0.85, 0.016), (0.9, 0.78, 0.02), (0.83, 0.68, 0.014), (0.12, 0.92, 0.013), (0.87, 0.92, 0.017), (0.1, 0.36, 0.013), (0.9, 0.3, 0.016), (0.2, 0.7, 0.012)]):
        out += on(star(r, glint if i % 2 else silver), at, u, v, 0.008)
    collar = shell(lambda u, v: np.array(at(0.09 + 0.82 * u, 0.0)) * (1.0 + 0.35 * v, 1.0 + 0.4 * v, 1) + (0, 0.0, 0.0 + 0.11 * v * (0.35 + 0.65 * math.sin(math.pi * u))), 34, 6, 0.007, inner, sharp=70)
    points = both(shell(lambda u, v: np.array(at(0.1 + u * 0.32, 0.03 + v * (0.19 + 0.06 * math.sin(math.pi * u)))) * (1.13, 1.1, 1) + (0, 0, 0.018), 18, 6, 0.008, silver, sharp=60))
    return out + right_way(collar) + points + on(star(0.045, glint, 8, 0.012, 0.42), at, 0, 0.55, 0.026)


def jerkin(rank):
    tone = ["8a5f3a", "6e4328", "4d5230", "33303f", "6e2a22"][rank]
    m = hide(tone)
    vest = BODY[:-1] + [(0.222, -0.27)]
    out, at = torso(m, vest, 0.63, 0.055, lambda u, t: 0.003 * math.sin(t * 20 + u * 30), lining=hide("2d1f18"))
    trim = hide(["5a3823", "3b2417", "34241a", "1c1a24", "2d1a17"][rank])
    shirt, sl = sleeve([cloth(LINEN), cloth("6b5a48", "twill", 0.01), cloth("6f7d45", "twill", 0.01), cloth("1f1d28"), hide("4a1c18")][rank], 0.17, 0.066, 0.07, 0.7, 0.005)
    out += both(shirt) + [x for v in (0.01, 0.985) for x in rim(at, lambda t, v=v: (t, v), [0.01], trim, 8, 54, True)]
    seam = rim(lambda u, v: np.array(at(u, v)) * (1, 1.01, 1), lambda t: (0, 0.03 + 0.95 * t), (0.003, 0.009), trim, 6, 26)
    out += seam
    epaulet = lambda s, mm: shell(lambda u, v: np.array(at(0.13 + 0.24 * u, 0.02 + v * (0.2 + 0.05 * math.sin(math.pi * u)) * s)) * (1.12, 1.1, 1) + (0, 0, 0.014), 18, 7, 0.009, mm, sharp=60)
    laces = []
    for i in range(5):
        v = 0.16 + i * 0.075
        for s in (1, -1):
            a, b = (np.array(at((k * 0.022) % 1, v + w)) * (1, 1.07, 1) for k, w in ((-s, 0), (s, 0.06)))
            laces += tube([a, b], [0.004], mat("cloth", "cdb78a"), 5, steps=2)
    if rank == 0:
        patch = on(plate([(-0.032, -0.036), (0.036, -0.03), (0.03, 0.036), (-0.036, 0.03)], 0.005, hide("6a4427"), 0.001), at, 0.1, 0.72, 0.006)
        return out + laces + patch + both(epaulet(0.8, m)) + belt(at, 0.6, trim, iron())
    if rank == 1:
        dots = [((i + 0.5 * (j % 2)) / 22, 0.27 + 0.085 * j) for j in range(8) for i in range(22) if 0.02 < ((i + 0.5 * (j % 2)) / 22) % 1 < 0.98 and j != 4]
        return out + studs(at, dots, 0.0105, steel()) + both(epaulet(1.0, trim) + studs(lambda u, v: np.array(at(0.13 + 0.24 * u, 0.02 + v * 0.24)) * (1.13, 1.11, 1) + (0, 0, 0.014), [(u, 0.75) for u in (0.2, 0.4, 0.6, 0.8)], 0.0105, steel())) + belt(at, 0.61, trim, steel())
    if rank == 2:
        # Ranger: quilted panels, crossed straps and leaf shoulders.
        leaves = both([x for j in range(2) for i in range(4) for x in on(plate(outline([(0, 0.05), (0.034, 0), (0, -0.07)], [(0, -0.07), (-0.034, 0), (0, 0.05)]), 0.007, hide("5f6a38"), 0.002, dome=0.004), lambda u, v: np.array(at(u, v)) * (1.1 + 0.03 * (1 - j), 1.1, 1) + (0, 0, 0.012), 0.14 + i * 0.075, 0.2 - j * 0.08, 0.004)])
        cross = tube([np.array(at(0.17, 0.08)) * 1.05, np.array(at(0.06, 0.3)) * (1.0, 1.09, 1), np.array(at(0.93, 0.46)) * (1.0, 1.09, 1), np.array(at(0.82, 0.6)) * 1.05], [(0.007, 0.021)], trim, 8, steps=n(24, 10), power=3)
        quilts = [x for k in (0.07, 0.15, 0.85, 0.93) for x in rim(at, lambda t, k=k: (k, 0.25 + 0.72 * t), (0.002, 0.004), mat("cloth", "b9a978"), 5, 20)]
        return out + leaves + cross + quilts + rivet(np.array(at(0.99, 0.385)) * (1, 1.12, 1), 0.018, brass(), (0, -1, 0)) + belt(at, 0.62, trim, brass())
    if rank == 3:
        # Shadow: an asymmetric wrap with many buckles.
        wrap = shell(lambda u, v: np.array(at((0.13 - 0.3 * u * (0.55 + 0.45 * v)) % 1, 0.1 + 0.86 * v)) * (1.02, 1.06, 1), 24, 18, 0.007, mat("leather", "4a3d5c"))
        buckles = [x for i in range(4) for x in tube([np.array(at(0.1, 0.24 + i * 0.1)) * (1.02, 1.09, 1), np.array(at(0.0, 0.26 + i * 0.1)) * (1, 1.1, 1), np.array(at(0.9, 0.28 + i * 0.1)) * (1.02, 1.09, 1)], [(0.005, 0.0105)], trim, 8, steps=7, power=3) + buckle(np.array(at(0.985, 0.263 + i * 0.1)) * (1, 1.17, 1), mat("steel", "8b90a5"), 0.014, 0.014)]
        neck = shell(lambda u, v: np.array(at(u, 0.0)) * (1.0 + 0.12 * v, 1.0 + 0.14 * v, 1) + (0, 0, 0.07 * v), 40, 5, 0.008, m, True, sharp=70)
        return out + wrap + buckles + right_way(neck) + both(epaulet(1.0, mat("leather", "26232f")) + epaulet(0.6, mat("leather", "4a3d5c"))) + belt(at, 0.68, trim, mat("steel", "8b90a5"), lift=1.08)
    out += scales(at, 22, 11, (0.066, 0.062), mat("leather", "7c2f25", light="e58a66", shade="230a0a"), 0.005, 0.42, 0.22, 0.97, wrap=True)
    keel = [x for i in range(5) for x in on(plate(outline([(0, 0.03), (0.036 - i * 0.003, 0.012), (0, -0.045)], [(0, -0.045), (-0.036 + i * 0.003, 0.012), (0, 0.03)]), 0.014, mat("bone", "c9ad7c", shade="6b4022"), 0.004), at, 0, 0.27 + i * 0.075, 0.016)]
    claws = both(epaulet(1.05, hide("2d1a17")) + [x for i in range(3) for x in horn([(-0.17 - i * 0.032, -0.03, 0.275 - i * 0.022), (-0.2 - i * 0.045, -0.04, 0.32 - i * 0.025), (-0.24 - i * 0.05, -0.055, 0.335 - i * 0.045)], 0.018, ivory(), 3, 8, 12)])
    return out + keel + claws + belt(at, 0.62, trim, golden(), lift=1.07)


CHESTS = dict(mail=mail, plate=plate_, robe=robe, jerkin=jerkin)
