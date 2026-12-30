"""Weapons in five ranks. The closed hand is at the origin, see gear_kit.py."""

import math
import numpy as np
from gear_kit import *


# Metals and other stuff, made when an item is built so they follow its state.
def iron():
    return mat("iron", "77736f")


def steel():
    return mat("steel", "a9b4c0")


def bright():
    return mat("steel", "e6edf2", wear=0.2)


def dark():
    return mat("steel", "3a3e47", light="8b94a3")


def brass():
    return mat("gold", "b0823c")


def bronze():
    return mat("gold", "97613a")


def golden():
    return mat("gold", "d9a441", light="ffe39a")


def hide(c="5a3823"):
    return mat("leather", c)


def ash():
    return mat("wood", "7d5231")


def walnut():
    return mat("wood", "4a2b1b")


def ivory():
    return mat("bone", "d8c7a0")


def ice():
    return mat("gem", "8fcbe6", shade="2c6f9e", light="f2fdff", glow="3d8fc0", power=0.35)


def emberglow(power=3.0):
    return mat("stone", "ff7a1f", glow="ff6a14", power=power)


def pommel(z, r, m, squash=0.7):
    return move(lathe([(r * 0.45, 0.014), (r * 0.8, 0.008), (r, -0.006), (r, -0.02), (r * 0.7, -0.034), (r * 0.25, -0.038)], m, 16), (0, 0, z), size=(squash, 1, 1))


def bar(points, sizes, m, power=3.2, steps=14, seg=10):
    """A crossguard along (y, z) points. Sizes are (thickness in x, height)."""
    return tube([(0, y, z) for y, z in points], sizes, m, seg, steps=n(steps, 7), power=power)


# Swords
def sword(rank):
    if rank == 0:
        body = blade([(0.125, -0.052), (0.3, -0.05), (0.72, -0.043), (0.86, -0.03), (0.95, 0)], [(0.125, 0.052), (0.3, 0.05), (0.72, 0.043), (0.86, 0.03), (0.95, 0)], 0.0125, iron(), steel(), fuller=0.42, groove=(0.02, 0.66))
        guard = bar([(-0.125, 0.128), (-0.06, 0.118), (0, 0.112), (0.06, 0.118), (0.125, 0.128)], [(0.017, 0.013), (0.019, 0.017), (0.024, 0.02), (0.019, 0.017), (0.017, 0.013)], iron())
        return body + guard + grip(-0.085, 0.095, 0.02, hide()) + pommel(-0.1, 0.036, iron())
    if rank == 1:
        # Curved cavalry blade with a knuckle guard.
        front = [(0.12, -0.036), (0.35, -0.03), (0.6, -0.03), (0.82, -0.062), (0.97, -0.128)]
        back = [(0.12, 0.032), (0.35, 0.044), (0.6, 0.042), (0.82, 0.0), (0.97, -0.12)]
        body = blade(front, back, 0.012, steel(), bright(), single=True, fuller=0.4, groove=(0.0, 0.78))
        bow = tube([(0, -0.03, 0.118), (0, -0.09, 0.1), (0, -0.108, 0.02), (0, -0.085, -0.075), (0, -0.016, -0.108)], [(0.02, 0.011), (0.017, 0.008), (0.015, 0.007), (0.012, 0.007), (0.01, 0.008)], brass(), 10, steps=n(22, 10))
        tail = tube([(0, 0.0, 0.118), (0, 0.06, 0.12), (0, 0.095, 0.14)], [(0.022, 0.012), (0.014, 0.01), (0.018, 0.014)], brass(), 10)
        cup = lathe([(0.018, 0.104), (0.034, 0.11), (0.036, 0.118), (0.02, 0.128)], brass(), 16)
        return body + bow + tail + cup + grip(-0.09, 0.1, 0.0185, hide("2f2320"), slant=0.009) + pommel(-0.1, 0.028, brass())
    if rank == 2:
        # Heavy falchion, wide toward a clipped tip.
        front = [(0.13, -0.035), (0.3, -0.04), (0.55, -0.066), (0.76, -0.088), (0.88, -0.07), (0.985, 0.03)]
        back = [(0.13, 0.034), (0.4, 0.036), (0.7, 0.03), (0.8, 0.022), (0.87, 0.024), (0.985, 0.036)]
        body = blade(front, back, 0.015, steel(), bright(), single=True, fuller=0.45, groove=(0.03, 0.62), grind=0.34)
        guard = bar([(-0.105, 0.17), (-0.085, 0.135), (0, 0.116), (0.085, 0.1), (0.11, 0.065)], [(0.016, 0.016), (0.018, 0.015), (0.026, 0.021), (0.018, 0.015), (0.017, 0.017)], dark())
        beak = tube([(0, 0.0, -0.09), (0, -0.012, -0.12), (0, -0.05, -0.135)], [(0.02, 0.026), (0.02, 0.026), (0.013, 0.012)], dark(), 12)
        plaque = plate([(-0.03, 0.095), (0.03, 0.095), (0.022, 0.15), (0, 0.172), (-0.022, 0.15)], 0.036, brass(), 0.003)
        return body + guard + beak + plaque + grip(-0.09, 0.095, 0.021, hide("6b2f22"), brass())
    if rank == 3:
        # Frostbrand: pale steel whose edge has grown ice.
        cold = mat("steel", "a9c7da", shade="33536e", light="f0fbff")
        body = blade([(0.14, -0.05), (0.4, -0.046), (0.75, -0.048), (0.9, -0.036), (1.05, 0)], [(0.14, 0.05), (0.4, 0.046), (0.75, 0.048), (0.9, 0.036), (1.05, 0)], 0.0145, cold, ice(), fuller=0.5, groove=(0.05, 0.8))
        spine = blade([(0.17, -0.009), (0.5, -0.008), (0.82, 0)], [(0.17, 0.009), (0.5, 0.008), (0.82, 0)], 0.0155, ice(), fuller=0, steps=12)
        frost = []
        for i, (z, y, l) in enumerate([(0.2, -1, 0.07), (0.31, 1, 0.055), (0.45, -1, 0.06), (0.58, 1, 0.05), (0.7, -1, 0.045)]):
            frost += shard([(0, y * 0.034, z), (0, y * (0.05 + l * 0.55), z + l)], 0.013, ice(), 5, i)
        guard = both(shard([(0, -0.02, 0.118), (0, -0.155, 0.165)], 0.03, cold, 6, 4), 1) + both(shard([(0, -0.02, 0.12), (0, -0.09, 0.085)], 0.02, cold, 6, 7), 1)
        heart = move(gem(0.032, ice(), 1.25, 6, 0.75), (0, 0, 0.128))
        return body + spine + frost + guard + heart + grip(-0.1, 0.095, 0.02, hide("23344a"), cold) + move(gem(0.03, cold, 1.3), (0, 0, -0.135))
    # Sunsteel greatsword with a sun disc in the guard.
    sun = mat("gold", "e3bd6c", shade="7d4316", light="fff3c4")
    front = [(0.24, -0.056), (0.3, -0.075), (0.36, -0.058), (0.8, -0.058), (1.1, -0.066), (1.24, -0.045), (1.42, 0)]
    body = blade(front, [(z, -y) for z, y in front], 0.018, sun, mat("steel", "fff0cf", wear=0.2), fuller=0.5, groove=(0.12, 0.72), steps=34)
    core = blade([(0.3, -0.012), (0.9, -0.01), (1.12, 0)], [(0.3, 0.012), (0.9, 0.01), (1.12, 0)], 0.017, mat("gold", "a4541d", light="ffb14a", glow="ff7a18", power=0.9), fuller=0, steps=12)
    guard = both(bar([(-0.03, 0.155), (-0.1, 0.15), (-0.165, 0.185), (-0.2, 0.25)], [(0.026, 0.026), (0.022, 0.024), (0.018, 0.021), (0.004, 0.005)], golden(), steps=16), 1)
    disc = lathe([(0.03, -0.024), (0.052, -0.022), (0.06, -0.012), (0.06, 0.012), (0.052, 0.022), (0.03, 0.024)], golden(), 24, axis="x", at=(0, 0, 0.17))
    eye = ball(0.031, mat("gem", "ff9a2e", light="fff1b0", glow="ff8a1c", power=1.6), (0, 0, 0.17), 14, (0.95, 1, 1))
    rays = []
    for i in range(9):
        a = math.radians(-20 + i * 27.5)
        if abs(math.sin(a) - 1) < 0.02:
            continue
        rays += move(plate([(-0.011, 0.05), (0.011, 0.05), (0, 0.092 if i % 2 else 0.08)], 0.016, golden(), 0.002), turn=(math.degrees(a) - 90, 0, 0), at=(0, 0, 0.17))
    return body + core + guard + disc + eye + rays + grip(-0.17, 0.115, 0.022, hide("6a231a"), golden()) + pommel(-0.185, 0.043, golden()) + ball(0.016, mat("gem", "ff9a2e", glow="ff8a1c", power=1.2), (0, 0, -0.198), 10, (2.0, 1, 1))


def dagger(rank):
    if rank == 0:
        body = blade([(0.07, -0.032), (0.16, -0.036), (0.26, -0.028), (0.37, 0)], [(0.07, 0.032), (0.16, 0.036), (0.26, 0.028), (0.37, 0)], 0.01, iron(), steel(), fuller=0.0, steps=16)
        return body + bar([(-0.062, 0.07), (0, 0.064), (0.062, 0.07)], [(0.014, 0.012), (0.018, 0.015), (0.014, 0.012)], iron()) + grip(-0.062, 0.055, 0.0165, hide()) + pommel(-0.072, 0.024, iron())
    if rank == 1:
        body = blade([(0.075, -0.024), (0.25, -0.021), (0.4, -0.014), (0.485, 0.012)], [(0.075, 0.02), (0.3, 0.019), (0.485, 0.015)], 0.0115, steel(), bright(), single=True, fuller=0.45, groove=(0.02, 0.7), steps=16)
        disc = lathe([(0.012, 0.052), (0.043, 0.056), (0.046, 0.064), (0.04, 0.072), (0.014, 0.076)], brass(), 20)
        hilt = lathe([(0.021, -0.075), (0.017, -0.06), (0.0135, -0.03), (0.019, 0.0), (0.0145, 0.03), (0.018, 0.054)], walnut(), 14, smooth=16)
        studs = [x for a in range(3) for x in rivet((-0.0155, 0, -0.045 + a * 0.034), 0.0038, brass())]
        return body + disc + hilt + studs + lathe([(0.016, -0.086), (0.034, -0.082), (0.036, -0.074), (0.02, -0.068)], brass(), 16)
    if rank == 2:
        # A needle for gaps in armor, hollow ground on three sides.
        spike = loft([np.array([(math.sin(a) * r * k, math.cos(a) * r * k, z) for a, k in ((x * TAU / 6, 1 if x % 2 == 0 else 0.42) for x in range(6))]) for z, r in ((0.085, 0.024), (0.2, 0.0215), (0.35, 0.0145), (0.5, 0.002))], bright(), sharp=12)
        collar = lathe([(0.014, 0.05), (0.02, 0.056), (0.0155, 0.066), (0.021, 0.08), (0.027, 0.086), (0.018, 0.095)], dark(), 16)
        arms = both(tube([(0, 0, 0.06), (0, -0.04, 0.058), (0, -0.075, 0.075)], [(0.012, 0.012), (0.008, 0.008), (0.006, 0.006)], dark(), 10) + ball(0.013, dark(), (0, -0.081, 0.079), 12), 1)
        wire = lathe([p for i in range(n(15, 7)) for p in ((0.0135 + 0.004 * math.sin(math.pi * i / 15), -0.068 + i * 0.12 / n(15, 7)), (0.0165 + 0.004 * math.sin(math.pi * i / 15), -0.0645 + i * 0.12 / n(15, 7)))], mat("steel", "76808c"), 14, sharp=80)
        return spike + collar + arms + wire + ball(0.022, dark(), (0, 0, -0.082), 14, (0.9, 1, 1)) + lathe([(0.01, -0.108), (0.009, -0.1), (0.006, -0.095)], dark(), 8)
    if rank == 3:
        # Night kris with a serpentine blade.
        wave = lambda t: 0.017 * math.sin(t * 15.5 + 0.4) * (1 - t * 0.55)
        night = mat("steel", "2d2f3f", shade="0d0d18", light="7f86ad")
        body = blade([(0.08, -0.05), (0.13, -0.031), (0.3, -0.027), (0.44, -0.018), (0.54, 0)], [(0.08, 0.034), (0.13, 0.03), (0.3, 0.027), (0.44, 0.018), (0.54, 0)], 0.0115, night, mat("steel", "b9c0d6", wear=0.2), fuller=0.0, wave=wave, steps=44)
        guard = plate(outline([(-0.085, 0.092), (-0.05, 0.066), (0, 0.058), (0.05, 0.062), (0.062, 0.078)], [(0.062, 0.078), (0.02, 0.092), (-0.03, 0.092), (-0.085, 0.092)]), 0.026, mat("steel", "8d93a8"), 0.004)
        hilt = tube([(0, 0.0, 0.066), (0, 0.004, 0.02), (0, -0.002, -0.03), (0, -0.022, -0.07), (0, -0.05, -0.08)], [(0.014, 0.016), (0.0165, 0.019), (0.0155, 0.0185), (0.019, 0.022), (0.012, 0.012)], mat("bone", "3a2432", light="8d6a78"), 14, ridges=5)
        return body + guard + hilt + ball(0.0125, mat("gem", "8b3fc0", light="e3b3ff"), (0, -0.002, 0.077), 10, (1.25, 1, 1))
    # Dragonfang: a tooth in a claw collar.
    fang = mat("bone", "e2cf9e", shade="7c4620", light="fff6d8")
    tooth = tube([(0, 0.004, 0.06), (0, 0.022, 0.16), (0, 0.02, 0.28), (0, -0.012, 0.4), (0, -0.075, 0.51)], [(0.021, 0.041), (0.0185, 0.037), (0.0145, 0.03), (0.0085, 0.018), (0.0008, 0.001)], fang, 16, steps=n(26, 10), power=1.55, sharp=22)
    talons = []
    for k in (-1, 1):
        for y, l in ((-0.024, 0.1), (0.018, 0.115)):
            talons += tube([(k * 0.012, y, 0.05), (k * 0.027, y * 1.2, 0.085), (k * 0.02, y + 0.004, 0.05 + l)], [(0.008, 0.012), (0.007, 0.01), (0.001, 0.001)], dark(), 8)
    guard = both(tube([(0, -0.012, 0.055), (0, -0.05, 0.05), (0, -0.088, 0.082)], [(0.017, 0.016), (0.012, 0.012), (0.001, 0.001)], dark(), 10), 1)
    collar = lathe([(0.018, 0.035), (0.03, 0.042), (0.034, 0.055), (0.03, 0.068), (0.02, 0.072)], dark(), 16)
    end = tube([(0, 0, -0.07), (0, -0.004, -0.095), (0, -0.032, -0.118)], [(0.018, 0.02), (0.017, 0.018), (0.001, 0.001)], fang, 10)
    return tooth + talons + guard + collar + end + grip(-0.075, 0.04, 0.018, hide("8a2a1c"), dark())


# Shafts and heads
def shaft(z0, z1, r, m, bend=0.003, rough=0.25):
    pts = [(0, bend * math.sin(i * 1.9), z0 + (z1 - z0) * i / 5) for i in range(6)]
    return tube(pts, [(r * 0.86, r * 1.1), (r * 0.8, r), (r * 0.8, r), (r * 0.86, r * 1.06)], m, 12, steps=n(16, 6), rough=rough if S.q > 0.8 else 0)


def cap(z, r, m, tall=0.03):
    return lathe([(r * 0.95, z - tall / 2), (r * 1.2, z - tall * 0.4), (r * 1.2, z + tall * 0.4), (r * 0.95, z + tall / 2)], m, 14)


def mace(rank):
    if rank == 0:
        head = lathe([(0.03, 0.5), (0.062, 0.52), (0.074, 0.56), (0.074, 0.63), (0.06, 0.672), (0.03, 0.69)], iron(), 8, sharp=20)
        knobs = around(ball(0.022, iron(), (-0.074, 0, 0.595), 8, (0.8, 1, 1.15)), 8)
        return shaft(-0.17, 0.52, 0.021, ash()) + head + knobs + cap(0.5, 0.027, iron()) + grip(-0.15, 0.09, 0.0225, hide()) + cap(-0.17, 0.024, iron())
    if rank == 1:
        fin = plate(outline([(0.02, 0.465), (0.06, 0.49), (0.088, 0.54)], [(0.088, 0.54), (0.122, 0.585)], [(0.122, 0.585), (0.088, 0.62), (0.07, 0.655), (0.02, 0.69)]), 0.017, steel(), 0.005)
        rod = lathe([(0.017, 0.13), (0.0155, 0.44), (0.026, 0.45), (0.03, 0.48), (0.026, 0.69), (0.03, 0.7), (0.012, 0.73), (0.004, 0.755)], steel(), 14)
        rings = [x for z in (0.14, 0.27, 0.4) for x in cap(z, 0.018, brass(), 0.016)]
        return around(fin, 6, 15) + rod + rings + grip(-0.15, 0.13, 0.021, hide("3a2a22"), brass()) + pommel(-0.17, 0.034, steel(), 1)
    if rank == 2:
        core = ball(0.082, dark(), (0, 0, 0.6), 22)
        spikes = []
        for lat, count, off in ((-38, 5, 0), (0, 8, 22), (40, 5, 0), (88, 1, 0)):
            for i in range(count):
                a, b = math.radians(360 * i / count + off), math.radians(lat)
                d = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
                spikes += tube([d * 0.07 + (0, 0, 0.6), d * 0.09 + (0, 0, 0.6), d * 0.138 + (0, 0, 0.6)], [0.021, 0.0165, 0.001], bright(), 6 if S.q < 0.8 else 9, steps=4, smooth=False)
        band = lathe([(0.083, 0.588), (0.088, 0.592), (0.088, 0.608), (0.083, 0.612)], brass(), 22)
        return core + spikes + band + lathe([(0.026, 0.44), (0.032, 0.46), (0.026, 0.5), (0.036, 0.535)], dark(), 14) + shaft(-0.17, 0.5, 0.0205, walnut()) + grip(-0.15, 0.09, 0.0225, hide("5b2320"), dark()) + cap(-0.175, 0.025, dark())
    if rank == 3:
        # Runed maul: one dressed block of dark stone in steel bands.
        rock = mat("stone", "4b5058", light="9aa3b0")
        block = tube([(0, -0.15, 0.62), (0, -0.135, 0.62), (0, 0.135, 0.62), (0, 0.15, 0.62)], [(0.052, 0.062), (0.066, 0.078), (0.066, 0.078), (0.052, 0.062)], rock, 24, steps=4, power=7, smooth=False)
        bands = [x for y in (-0.098, 0.098) for x in tube([(0, y - 0.017, 0.62), (0, y + 0.017, 0.62)], [(0.073, 0.085)] * 2, steel(), 24, steps=2, power=7)]
        rune = mat("gem", "8fd0ff", glow="4fa8ff", power=2.2)
        signs = []
        for x in (-0.0665, 0.0665):
            for line in ([(0, 0.665), (0, 0.575)], [(0, 0.655), (-0.034, 0.63), (0, 0.61)], [(0, 0.63), (0.034, 0.605), (0, 0.58)]):
                signs += tube([(x, y, z) for y, z in line], [0.0042], rune, 5, steps=len(line), smooth=False)
        neck = lathe([(0.027, 0.47), (0.034, 0.5), (0.034, 0.55)], steel(), 14) + lathe([(0.034, 0.695), (0.034, 0.715), (0.018, 0.732)], steel(), 14)
        return block + bands + signs + neck + shaft(-0.2, 0.55, 0.022, walnut()) + grip(-0.16, 0.1, 0.024, hide("2f3a4c"), steel()) + pommel(-0.205, 0.035, steel(), 1)
    # Titan maul: a wedge-faced hammer on a full metal haft.
    coal = mat("steel", "4a4748", light="a9a19a")
    head = tube([(0, -0.19, 0.64), (0, -0.165, 0.64), (0, -0.1, 0.64), (0, -0.06, 0.64), (0, 0.04, 0.64), (0, 0.09, 0.645), (0, 0.19, 0.665)], [(0.07, 0.09), (0.085, 0.107), (0.085, 0.107), (0.062, 0.078), (0.062, 0.078), (0.056, 0.07), (0.013, 0.05)], coal, 24, steps=7, power=6, smooth=False)
    face = tube([(0, -0.206, 0.64), (0, -0.19, 0.64)], [(0.064, 0.084), (0.075, 0.096)], golden(), 24, steps=2, power=6)
    straps = [x for y in (-0.082, 0.062) for x in tube([(0, y - 0.013, 0.64), (0, y + 0.013, 0.64)], [(0.071, 0.087)] * 2, golden(), 24, steps=2, power=6)]
    crest = both(plate(outline([(-0.05, 0.595), (-0.02, 0.655), (0.0, 0.69)], [(0.0, 0.69), (0.02, 0.655), (0.05, 0.595)], [(0.05, 0.595), (0, 0.572), (-0.05, 0.595)]), 0.012, golden(), 0.003, at=-0.066) + ball(0.019, mat("gem", "ff8a2a", glow="ff7414", power=1.4), (-0.074, 0, 0.628), 10, (0.5, 1, 1)))
    haft = lathe([(0.021, 0.13), (0.019, 0.3), (0.019, 0.44), (0.034, 0.47), (0.04, 0.54), (0.04, 0.57)], coal, 14) + cap(0.3, 0.021, golden(), 0.02)
    top = lathe([(0.036, 0.71), (0.036, 0.73), (0.022, 0.745), (0.003, 0.78)], golden(), 14)
    return head + face + straps + crest + haft + top + grip(-0.2, 0.13, 0.0235, hide("59211b"), golden()) + pommel(-0.22, 0.04, golden(), 1)


def axe(rank):
    if rank == 0:
        head = wedge([(0.024, 0.49), (0.024, 0.6)], [(-0.06, 0.505), (-0.06, 0.6)], [(-0.128, 0.44), (-0.15, 0.53), (-0.135, 0.615)], 0.026, iron(), steel(), 0.8)
        eye = tube([(0, 0.0, 0.482), (0, 0.0, 0.608)], [(0.027, 0.036)] * 2, iron(), 12, steps=2, power=3)
        return head + eye + shaft(-0.16, 0.64, 0.021, ash(), 0.012) + grip(-0.13, 0.05, 0.0225, hide())
    if rank == 1:
        # Bearded blade with a hammer poll.
        head = wedge([(0.02, 0.52), (0.02, 0.63)], [(-0.07, 0.535), (-0.07, 0.625)], [(-0.15, 0.36), (-0.185, 0.5), (-0.16, 0.66)], 0.026, steel(), bright(), 0.84, 16)
        poll = tube([(0, 0.02, 0.575), (0, 0.055, 0.575), (0, 0.075, 0.575)], [(0.02, 0.032), (0.022, 0.034), (0.027, 0.04)], steel(), 14, steps=5, power=5)
        langets = both(plate([(-0.011, 0.36), (0.011, 0.36), (0.014, 0.53), (-0.014, 0.53)], 0.006, steel(), 0.0015, at=-0.022)) + [x for z in (0.39, 0.45) for x in both(rivet((-0.025, 0, z), 0.006, brass()))]
        return head + poll + langets + tube([(0, 0, 0.512), (0, 0, 0.642)], [(0.029, 0.038)] * 2, steel(), 12, steps=2, power=3) + shaft(-0.2, 0.67, 0.021, ash()) + grip(-0.17, 0.09, 0.0225, hide("4c2a1d"), steel()) + cap(-0.2, 0.024, steel())
    if rank == 2:
        # A wide crescent braced to the haft at both horns.
        head = wedge([(0.0, 0.53), (0.0, 0.63)], [(-0.075, 0.5), (-0.07, 0.58), (-0.075, 0.66)], [(-0.1, 0.32), (-0.185, 0.42), (-0.215, 0.58), (-0.185, 0.74), (-0.1, 0.84)], 0.022, steel(), bright(), 0.84, 24)
        spike = tube([(0, 0.015, 0.58), (0, 0.06, 0.58), (0, 0.15, 0.565)], [(0.02, 0.026), (0.016, 0.021), (0.001, 0.001)], steel(), 8, steps=5)
        socket = lathe([(0.027, 0.47), (0.033, 0.48), (0.03, 0.5), (0.031, 0.66), (0.034, 0.675), (0.026, 0.69), (0.012, 0.71), (0.002, 0.77)], brass(), 14)
        return head + spike + socket + shaft(-0.22, 0.5, 0.021, walnut()) + grip(-0.18, 0.1, 0.0225, hide("6b2f22"), brass()) + pommel(-0.22, 0.03, brass(), 1)
    if rank == 3:
        # Frost axe: blue steel with an edge of clear ice and frozen growth behind.
        cold = mat("steel", "8fb0c6", shade="27425c", light="eafaff")
        head = wedge([(0.0, 0.53), (0.0, 0.65)], [(-0.09, 0.51), (-0.085, 0.59), (-0.09, 0.68)], [(-0.135, 0.34), (-0.215, 0.44), (-0.235, 0.58), (-0.2, 0.7), (-0.12, 0.83)], 0.026, cold, ice(), 0.74, 20)
        growth = []
        for i, (a, b, r) in enumerate([((0.01, 0.6), (0.15, 0.7), 0.03), ((0.01, 0.57), (0.17, 0.6), 0.032), ((0.01, 0.54), (0.12, 0.5), 0.026), ((0.0, 0.66), (0.04, 0.8), 0.026), ((0, 0.66), (-0.03, 0.76), 0.02)]):
            growth += shard([(0, *a), (0, *b)], r, ice(), 6, i + 2)
        inlay = both(tube([(-0.024, -0.03, 0.59), (-0.021, -0.09, 0.585), (-0.0165, -0.15, 0.58)], [0.005, 0.005, 0.001], ice(), 5))
        socket = tube([(0, 0, 0.5), (0, 0, 0.52), (0, 0, 0.66), (0, 0, 0.68)], [(0.026, 0.03), (0.034, 0.04), (0.034, 0.04), (0.026, 0.03)], cold, 12, steps=4, power=3.5, smooth=False)
        return head + growth + inlay + socket + shaft(-0.22, 0.52, 0.021, mat("wood", "3c4550", light="8fa2b3")) + grip(-0.18, 0.1, 0.0225, hide("23344a"), cold) + move(gem(0.028, ice(), 1.3), (0, 0, -0.24))
    # Dragon axe: two wing-shaped blades on a horn-tipped haft.
    red = mat("steel", "7c2a22", shade="260a0c", light="e0765a")
    wing = wedge([(0.0, 0.51), (0.0, 0.68)], [(-0.1, 0.5), (-0.095, 0.6), (-0.1, 0.71)], [(-0.1, 0.3), (-0.17, 0.4), (-0.215, 0.52), (-0.225, 0.66), (-0.2, 0.79), (-0.13, 0.92)], 0.026, red, bright(), 0.82, 28)
    ribs = []
    for tip in ((-0.13, 0.36), (-0.185, 0.52), (-0.185, 0.68), (-0.13, 0.85)):
        ribs += both(tube([(-0.02, -0.02, 0.6), (-0.021, (-0.02 + tip[0]) / 2 - 0.01, (0.6 + tip[1]) / 2 + 0.01), (-0.011, *tip)], [(0.007, 0.012), (0.007, 0.01), (0.002, 0.003)], dark(), 6, steps=6))
    horns = both(horn([(0, -0.01, 0.7), (0, -0.045, 0.78), (0, -0.03, 0.88)], 0.02, ivory(), 5, 10), 1)
    socket = tube([(0, 0, 0.47), (0, 0, 0.5), (0, 0, 0.7), (0, 0, 0.73)], [(0.026, 0.03), (0.034, 0.042), (0.034, 0.042), (0.024, 0.028)], dark(), 12, steps=4, power=3.5, smooth=False)
    eye = both(ball(0.018, mat("gem", "ffb02e", glow="ff8a14", power=1.6), (-0.034, 0, 0.6), 10, (0.5, 0.75, 1.3)))
    return both(wing + ribs, 1) + horns + socket + eye + shaft(-0.24, 0.5, 0.0215, walnut()) + grip(-0.2, 0.12, 0.023, hide("6a1d18"), dark()) + tube([(0, 0, -0.22), (0, 0, -0.25), (0, -0.02, -0.31)], [0.024, 0.022, 0.001], ivory(), 10)


def bow(rank):
    """Limbs bend away from the archer, who stands at +Y."""

    def limbs(points, sizes, m, power=2.6, ridges=0, seg=12):
        up = [(0, y, z) for y, z in points]
        sizes = [tuple(1.35 * v for v in x) for x in sizes]
        return both(tube(up, sizes, m, seg, steps=n(22, 9), power=power, ridges=ridges), 2)

    def string(y, z, belly=0.0):
        return tube([(0, y, -z), (0, y + belly, 0), (0, y, z)], [0.0032], mat("cloth", "d9cba6"), 5, steps=3)

    if rank == 0:
        return limbs([(-0.02, 0.0), (-0.025, 0.12), (0.0, 0.32), (0.07, 0.5), (0.14, 0.59)], [(0.021, 0.025), (0.02, 0.022), (0.017, 0.018), (0.013, 0.013), (0.009, 0.009)], ash()) + string(0.135, 0.58) + move(grip(-0.07, 0.07, 0.038, hide()), (0, -0.022, 0)) + both(tube([(0, 0.105, 0.55), (0, 0.12, 0.566)], [0.0145, 0.014], hide(), 8, steps=2), 2)
    if rank == 1:
        wood = mat("wood", "8a4f2b")
        wraps = both([x for y, z, r in ((-0.032, 0.2, 0.034), (-0.004, 0.38, 0.03), (0.054, 0.54, 0.025)) for x in move(grip(-0.02, 0.02, r, mat("cloth", "b8a57c"), turns=4), (0, y, z), (-14 if z > 0.3 else 0, 0, 0))], 2)
        horns = both(horn([(0, 0.14, 0.68), (0, 0.165, 0.71), (0, 0.15, 0.755)], 0.014, ivory(), 3, 8), 2)
        return limbs([(-0.03, 0.0), (-0.035, 0.15), (-0.01, 0.35), (0.06, 0.56), (0.145, 0.69)], [(0.023, 0.028), (0.021, 0.024), (0.018, 0.02), (0.014, 0.015), (0.01, 0.01)], wood) + string(0.15, 0.7) + wraps + horns + move(grip(-0.075, 0.075, 0.041, hide("4c2a1d"), hide("2c1a12")), (0, -0.031, 0))
    if rank == 2:
        # Layered recurve with stiff ears.
        front = limbs([(-0.02, 0.0), (-0.05, 0.12), (-0.025, 0.32), (0.07, 0.5), (0.13, 0.62), (0.075, 0.76)], [(0.024, 0.024), (0.026, 0.013), (0.026, 0.011), (0.023, 0.01), (0.017, 0.011), (0.01, 0.009)], mat("wood", "9c5a2c"), 4)
        back = limbs([(-0.036, 0.05), (-0.064, 0.13), (-0.038, 0.33), (0.054, 0.51), (0.113, 0.625), (0.062, 0.75)], [(0.018, 0.009), (0.0265, 0.008), (0.0265, 0.007), (0.0235, 0.006), (0.0175, 0.006), (0.01, 0.005)], mat("bone", "2f2722", light="9a8a78"), 4)
        nocks = both(tube([(0, 0.105, 0.675), (0, 0.092, 0.72)], [(0.016, 0.017), (0.014, 0.015)], brass(), 10, steps=2, power=3.5), 2)
        plates = both(both(plate([(-0.055, 0.07), (-0.01, 0.07), (-0.02, 0.15), (-0.035, 0.17), (-0.052, 0.15)], 0.004, brass(), 0.001, at=-0.027), 0), 2)
        return front + back + nocks + plates + string(0.12, 0.69) + move(grip(-0.07, 0.07, 0.039, hide("6b2f22"), brass()), (0, -0.03, 0))
    if rank == 3:
        # Elven bow: two woven strands that part and meet again.
        pale = mat("wood", "c7ad82", shade="6b4526", light="fff0cc")
        a = limbs([(-0.02, 0.0), (-0.07, 0.14), (-0.075, 0.32), (0.01, 0.54), (0.105, 0.72), (0.06, 0.88)], [(0.021, 0.026), (0.018, 0.018), (0.015, 0.014), (0.014, 0.015), (0.011, 0.012), (0.002, 0.003)], pale)
        b = limbs([(-0.02, 0.06), (-0.018, 0.16), (-0.035, 0.32), (0.022, 0.5)], [(0.014, 0.013), (0.012, 0.01), (0.01, 0.009), (0.007, 0.006)], mat("wood", "8c6a45"))
        silver = mat("steel", "c4ccc9", shade="4d6158")
        leaf = plate(outline([(0, 0), (0.018, 0.035), (0, 0.11)], [(0, 0.11), (-0.018, 0.035), (0, 0)]), 0.012, silver, 0.003, dome=0.004)
        leaves = both(move(copy(leaf), (0, -0.045, 0.075), (12, 0, 0), (2.9, 1, 1)) + move(copy(leaf), (0, 0.03, 0.48), (-24, 0, 0), (2.6, 1, 1.1)) + move(leaf, (0, 0.1, 0.68), (-6, 0, 0), (2.2, 0.8, 0.9)), 2)
        return a + b + leaves + string(0.108, 0.74) + move(grip(-0.07, 0.07, 0.039, hide("41553a"), silver), (0, -0.033, 0))
    # Dragonbone: two rib bones bound at a dark steel riser.
    bone = mat("bone", "dccaa2", shade="74492b", light="fff8e0")
    ribs = limbs([(-0.03, 0.06), (-0.085, 0.2), (-0.075, 0.38), (0.02, 0.58), (0.125, 0.74), (0.1, 0.92)], [(0.027, 0.032), (0.022, 0.027), (0.02, 0.023), (0.018, 0.021), (0.014, 0.017), (0.001, 0.001)], bone, 2.2, seg=14)
    spurs = []
    for y, z, a, l in ((-0.1, 0.24, -52, 0.07), (-0.092, 0.35, -40, 0.06), (-0.05, 0.47, -30, 0.05)):
        spurs += move(horn([(0, 0, 0), (0, 0, l * 0.5), (0, 0.012, l)], 0.014, bone, 2, 8), (0, y, z), (-a, 0, 0))
    binding = both(move(grip(-0.03, 0.03, 0.041, hide("7a2219"), turns=5), (0, -0.052, 0.12), (22, 0, 0)) + move(grip(-0.018, 0.018, 0.03, hide("7a2219"), turns=4), (0, 0.075, 0.665), (-30, 0, 0)), 2)
    riser = plate(outline([(-0.055, -0.1), (-0.07, -0.05), (-0.045, 0), (-0.07, 0.05), (-0.055, 0.1)], [(-0.055, 0.1), (-0.01, 0.1)], [(-0.01, 0.1), (0.014, 0.05), (0.012, 0), (0.014, -0.05), (-0.01, -0.1)], [(-0.01, -0.1), (-0.055, -0.1)]), 0.05, dark(), 0.008)
    return ribs + both(spurs, 2) + binding + riser + string(0.13, 0.76) + move(grip(-0.05, 0.05, 0.029, hide("3b1512")), (0, -0.02, 0))


# Guns: the hand holds the stock at the origin and the barrel points to -Y.
def barrel(y0, y1, z, r, m, bore=0.6, steps=None, seg=14, rings=()):
    """A hollow tube along -Y with raised rings at the given shares of its length."""
    p = [(r * 0.9, 0), (r, 0.01)]
    length = y0 - y1
    for t in rings:
        p += [(r, length * t - 0.014), (r * 1.22, length * t - 0.01), (r * 1.22, length * t + 0.01), (r, length * t + 0.014)]
    p += [(r, length - 0.004), (r * 0.94, length), (r * bore, length), (r * bore * 0.9, length - 0.05)]
    return lathe(p, m, seg, axis="y", at=(0, y0, z))


def stock(shape, thick, m, bevel=0.012):
    return plate(shape, thick, m, bevel)


def hammer(y, z, m, size=1.0):
    return move(plate(outline([(0.016, -0.03), (0.026, 0.0), (0.03, 0.026)], [(0.03, 0.026), (0.044, 0.034)], [(0.044, 0.034), (0.024, 0.046), (-0.014, 0.034)], [(-0.014, 0.034), (0.0, 0.018), (-0.014, -0.03)], [(-0.014, -0.03), (0.016, -0.03)]), 0.017, m, 0.003), (0, y, z), size=size)


def trigger(y, z, m, size=1.0):
    loop = tube([(0, y + 0.03, z), (0, y + 0.024, z - 0.034), (0, y - 0.014, z - 0.042), (0, y - 0.045, z - 0.026), (0, y - 0.05, z)], [(0.007, 0.0035)], m, 6, steps=n(14, 7))
    return loop + tube([(0, y, z), (0, y - 0.005, z - 0.014), (0, y + 0.004, z - 0.028)], [0.0038], m, 6, steps=4)


def cog(r, teeth, thick, m, hole=0.3, at=(0, 0, 0), depth=0.2):
    """A gear lying in the YZ plane."""
    pts = []
    for i in range(teeth):
        a = TAU * i / teeth
        w = TAU / teeth
        for f, k in ((-0.3, 1 - depth), (-0.18, 1), (0.18, 1), (0.3, 1 - depth)):
            pts.append((math.cos(a + f * w) * r * k, math.sin(a + f * w) * r * k))
    got = plate(pts, thick, m, thick * 0.18)
    hub = lathe([(r * hole, -thick * 0.9), (r * hole * 1.25, -thick * 0.7), (r * hole * 1.25, thick * 0.7), (r * hole, thick * 0.9)], m, 14, axis="x")
    rings = lathe([(r * 0.7, -thick * 0.62), (r * 0.66, -thick * 0.66), (r * 0.56, -thick * 0.62)], m, 20, axis="x")
    return move(got + hub + both(rings), at)


def coil(y0, y1, z, r, wire, m, turns=7, x=0.0):
    count = n(turns * 10, turns * 6)
    return tube([(x + math.cos(t * TAU * turns) * r, y0 + (y1 - y0) * t, z + math.sin(t * TAU * turns) * r) for t in np.linspace(0, 1, count)], [wire], m, 6, smooth=False)


PISTOL = lambda: outline([(-0.13, 0.075), (-0.13, 0.03)], [(-0.13, 0.03), (-0.05, 0.022), (-0.012, -0.015), (0.0, -0.07), (0.022, -0.108)], [(0.022, -0.108), (0.05, -0.115), (0.07, -0.095)], [(0.07, -0.095), (0.046, -0.04), (0.042, 0.02), (0.05, 0.06), (0.03, 0.078)], [(0.03, 0.078), (-0.13, 0.075)])


def pistol(rank):
    if rank == 0:
        lock = both(plate(outline([(-0.06, 0.05), (-0.02, 0.043), (0.03, 0.05)], [(0.03, 0.05), (0.028, 0.076)], [(0.028, 0.076), (-0.055, 0.08)], [(-0.055, 0.08), (-0.06, 0.05)]), 0.006, iron(), 0.0015, at=-0.024))
        pan = move(plate([(-0.02, 0), (0.012, 0), (0.008, 0.035), (-0.004, 0.045)], 0.014, iron(), 0.002), (-0.026, -0.05, 0.078), (18, 0, 0))
        return stock(PISTOL(), 0.042, ash()) + barrel(0.02, -0.3, 0.092, 0.02, iron(), rings=(0.05, 0.97)) + lock + pan + move(hammer(0.012, 0.075, iron()), (-0.026, 0, 0)) + trigger(-0.03, 0.026, iron()) + tube([(0, -0.13, 0.058), (0, -0.27, 0.062)], [0.006], ash(), 6, steps=2) + tube([(0, 0.043, -0.088), (0, 0.047, -0.104), (0, 0.051, -0.12)], [(0.024, 0.029), (0.027, 0.033), (0.017, 0.022)], iron(), 14, steps=5)
    if rank == 1:
        frame = plate(outline([(-0.12, 0.04), (-0.12, 0.115)], [(-0.12, 0.115), (0.02, 0.115)], [(0.02, 0.115), (0.055, 0.075), (0.045, 0.035)], [(0.045, 0.035), (-0.12, 0.04)]), 0.036, brass(), 0.004)
        spring = both(coil(-0.115, 0.015, 0.077, 0.017, 0.0042, bright(), 7, -0.024))
        return stock(PISTOL(), 0.036, walnut()) + frame + spring + barrel(-0.11, -0.33, 0.092, 0.021, steel(), rings=(0.06, 0.6, 0.96)) + move(cog(0.026, 9, 0.008, brass()), (-0.024, 0.032, 0.072)) + hammer(0.04, 0.09, steel(), 0.9) + trigger(-0.03, 0.026, brass()) + [x for z in (-0.02, -0.07) for x in both(rivet((-0.018, 0.02 + (0.012 if z < -0.03 else 0), z), 0.007, brass()))] + tube([(0, 0.043, -0.088), (0, 0.047, -0.104), (0, 0.051, -0.12)], [(0.024, 0.029), (0.027, 0.033), (0.017, 0.022)], brass(), 14, steps=5)
    if rank == 2:
        # Repeater: six short barrels turning on one axle.
        ring = around(move(barrel(0, -0.21, 0, 0.0135, steel(), seg=10), (0, -0.12, 0.028)), 6, axis=1)
        for o in ring:
            pass
        cluster = move(ring, (0, 0, 0.095))
        drum = lathe([(0.03, 0), (0.05, 0.006), (0.05, 0.075), (0.042, 0.09)], dark(), 18, axis="y", at=(0, -0.025, 0.095))
        flutes = move(around(tube([(0, -0.03, 0.05), (0, -0.095, 0.05)], [(0.008, 0.005)] * 2, brass(), 6, steps=2), 6, axis=1), (0, 0, 0.095))
        clamp = lathe([(0.044, 0), (0.049, 0.004), (0.049, 0.016), (0.044, 0.02)], brass(), 18, axis="y", at=(0, -0.29, 0.095))
        frame = plate(outline([(-0.03, 0.04), (0.045, 0.035)], [(0.045, 0.035), (0.062, 0.09), (0.03, 0.142)], [(0.03, 0.142), (-0.03, 0.142)], [(-0.03, 0.142), (-0.03, 0.04)]), 0.04, dark(), 0.005)
        return stock(PISTOL(), 0.036, mat("wood", "6a3a22")) + cluster + drum + flutes + clamp + frame + hammer(0.045, 0.125, steel(), 0.9) + trigger(-0.02, 0.028, brass()) + tube([(0, 0.043, -0.088), (0, 0.047, -0.104), (0, 0.051, -0.12)], [(0.024, 0.029), (0.027, 0.033), (0.017, 0.022)], dark(), 14, steps=5)
    if rank == 3:
        # Storm pistol: a copper winding around the barrel fed by a glass cell.
        copper = mat("gold", "c0673a", light="ffc49a")
        spark = mat("gem", "bfe4ff", glow="5fb4ff", power=2.6)
        cell = lathe([(0.012, 0), (0.021, 0.01), (0.021, 0.075), (0.012, 0.085)], spark, 12, axis="y", at=(0, 0.02, 0.143)) + [x for y in (0.02, -0.055) for x in lathe([(0.025, 0), (0.025, 0.012)], dark(), 14, axis="y", at=(0, y, 0.143))]
        frame = plate(outline([(-0.13, 0.05), (0.045, 0.035)], [(0.045, 0.035), (0.062, 0.08), (0.035, 0.12)], [(0.035, 0.12), (-0.1, 0.122), (-0.13, 0.11)], [(-0.13, 0.11), (-0.13, 0.05)]), 0.04, dark(), 0.005)
        prongs = move(around(tube([(0, -0.3, 0.025), (0, -0.345, 0.036), (0, -0.385, 0.018)], [(0.007, 0.006), (0.007, 0.006), 0.001], copper, 8), 3, axis=1), (0, 0, 0.088))
        return stock(PISTOL(), 0.036, walnut()) + frame + cell + barrel(-0.12, -0.32, 0.088, 0.018, dark(), rings=(0.05, 0.97)) + coil(-0.145, -0.29, 0.088, 0.026, 0.0062, copper, 8) + prongs + ball(0.012, spark, (0, -0.35, 0.088), 10) + trigger(-0.035, 0.035, copper) + both(rivet((-0.02, 0.0, 0.078), 0.013, copper)) + tube([(0, 0.043, -0.088), (0, 0.047, -0.104), (0, 0.051, -0.12)], [(0.024, 0.029), (0.027, 0.033), (0.017, 0.022)], copper, 14, steps=5)
    # Thunder pistol: twin flared barrels under a heavy breech.
    black = mat("steel", "35363d", light="9a9ca8")
    twin = []
    for z in (0.066, 0.118):
        twin += lathe([(0.026, 0), (0.027, 0.02), (0.022, 0.05), (0.021, 0.17), (0.026, 0.22), (0.037, 0.262), (0.041, 0.266), (0.041, 0.276), (0.033, 0.276), (0.02, 0.2)], golden(), 18, axis="y", at=(0, -0.08, z))
        twin += [x for y in (-0.13, -0.215) for x in lathe([(0.025, 0), (0.0285, 0.004), (0.0285, 0.016), (0.025, 0.02)], black, 18, axis="y", at=(0, y, z))]
    breech = plate(outline([(-0.12, 0.03), (0.04, 0.028)], [(0.04, 0.028), (0.075, 0.08), (0.05, 0.145)], [(0.05, 0.145), (-0.05, 0.156), (-0.12, 0.15)], [(-0.12, 0.15), (-0.12, 0.03)]), 0.056, black, 0.009)
    bolt = both(plate([(-0.04, 0.13), (0.01, 0.13), (-0.012, 0.098), (0.018, 0.098), (-0.05, 0.05), (-0.03, 0.086), (-0.062, 0.086)], 0.008, mat("gem", "ffe08a", glow="ffb52e", power=1.8), 0.0015, at=-0.028))
    return stock(PISTOL(), 0.042, mat("wood", "4a1f1a")) + twin + breech + bolt + both(move(hammer(0.055, 0.14, golden()), (-0.016, 0, 0))) + trigger(-0.03, 0.03, golden(), 1.1) + tube([(0, 0.043, -0.088), (0, 0.047, -0.104), (0, 0.051, -0.12)], [(0.024, 0.029), (0.027, 0.033), (0.017, 0.022)], golden(), 14, steps=5)


RIFLE = lambda: outline([(-0.42, 0.1), (-0.42, 0.062)], [(-0.42, 0.062), (-0.2, 0.052), (-0.05, 0.035), (0.0, -0.01), (0.03, -0.035)], [(0.03, -0.035), (0.1, 0.0), (0.2, -0.055), (0.33, -0.1)], [(0.33, -0.1), (0.35, 0.0), (0.335, 0.055)], [(0.335, 0.055), (0.2, 0.052), (0.1, 0.075), (0.05, 0.098)], [(0.05, 0.098), (-0.42, 0.1)])


def rifle(rank):
    butt = lambda m, w=0.024: tube([(0, 0.335, -0.098), (0, 0.352, -0.02), (0, 0.337, 0.055)], [(w, 0.01)], m, 10, steps=7, power=3)
    if rank == 0:
        lock = both(plate(outline([(-0.06, 0.055), (0.05, 0.05)], [(0.05, 0.05), (0.05, 0.085)], [(0.05, 0.085), (-0.055, 0.09)], [(-0.055, 0.09), (-0.06, 0.055)]), 0.006, iron(), 0.0015, at=-0.025))
        bands = [x for y in (-0.2, -0.38) for x in tube([(0, y - 0.01, 0.092), (0, y + 0.01, 0.092)], [(0.026, 0.04)] * 2, iron(), 14, steps=2, power=3)]
        return stock(RIFLE(), 0.046, ash(), 0.014) + barrel(0.06, -0.76, 0.112, 0.0185, iron(), rings=(0.03, 0.985)) + lock + bands + move(hammer(0.03, 0.085, iron()), (-0.027, 0, 0)) + trigger(0.0, 0.03, iron()) + tube([(0, -0.42, 0.078), (0, -0.7, 0.084)], [0.006], ash(), 6, steps=2) + butt(iron()) + plate([(-0.735, 0.128), (-0.712, 0.128), (-0.72, 0.147)], 0.006, iron(), 0.001)
    if rank == 1:
        frame = plate(outline([(-0.17, 0.05), (-0.17, 0.135)], [(-0.17, 0.135), (0.05, 0.14)], [(0.05, 0.14), (0.085, 0.1), (0.08, 0.05)], [(0.08, 0.05), (-0.17, 0.05)]), 0.05, brass(), 0.006)
        gears = both(move(cog(0.036, 11, 0.01, steel()), (-0.029, -0.02, 0.093)) + move(cog(0.026, 9, 0.01, bronze()), (-0.031, -0.079, 0.1)) + move(cog(0.02, 8, 0.009, steel()), (-0.029, -0.124, 0.092)))
        key = tube([(-0.03, -0.02, 0.093), (-0.06, -0.02, 0.093)], [0.006], brass(), 8, steps=2) + plate([(-0.045, 0.085), (0.005, 0.085), (0.005, 0.101), (-0.045, 0.101)], 0.007, brass(), 0.002, at=-0.062)
        return stock(RIFLE(), 0.042, walnut(), 0.013) + frame + gears + key + barrel(-0.16, -0.62, 0.112, 0.021, steel(), rings=(0.04, 0.55, 0.97)) + trigger(0.0, 0.03, brass()) + butt(brass()) + tube([(0, -0.28, 0.08), (0, -0.4, 0.076)], [(0.03, 0.018)] * 2, walnut(), 12, steps=2, power=3)
    if rank == 2:
        # Bolt launcher: a steel prod over a grooved tiller, fed from a box.
        tiller = stock(RIFLE(), 0.044, mat("wood", "6a3a22"), 0.013)
        prod = []
        for k in (-1, 1):
            prod += tube([(0, -0.4, 0.118), (k * 0.12, -0.41, 0.118), (k * 0.24, -0.36, 0.118), (k * 0.3, -0.29, 0.118)], [(0.022, 0.011), (0.02, 0.009), (0.015, 0.008), (0.012, 0.008)], steel(), 10, side=(0, 0, 1), power=3.5)
        cord = tube([(-0.295, -0.295, 0.12), (0, -0.09, 0.126), (0.295, -0.295, 0.12)], [0.004], mat("cloth", "cbb98e"), 6, steps=3, smooth=False)
        box = plate([(-0.17, 0.125), (-0.03, 0.125), (-0.03, 0.225), (-0.17, 0.225)], 0.062, dark(), 0.007) + [x for y in (-0.14, -0.06) for x in plate([(y - 0.009, 0.12), (y + 0.009, 0.12), (y + 0.009, 0.231), (y - 0.009, 0.231)], 0.07, brass(), 0.003)]
        bolt = tube([(0, -0.12, 0.126), (0, -0.47, 0.126)], [0.008], ash(), 8, steps=2) + tube([(0, -0.46, 0.126), (0, -0.49, 0.126), (0, -0.55, 0.126)], [(0.009, 0.009), (0.018, 0.007), (0.001, 0.001)], bright(), 6, steps=3, smooth=False)
        lever = tube([(0, 0.04, 0.085), (0, 0.09, 0.125), (0, 0.19, 0.115)], [(0.01, 0.009), (0.009, 0.008), (0.013, 0.012)], steel(), 8)
        stirrup = tube([(-0.035, -0.42, 0.1), (-0.04, -0.49, 0.095), (0.04, -0.49, 0.095), (0.035, -0.42, 0.1)], [0.007], steel(), 6, steps=n(16, 8))
        return tiller + prod + cord + box + bolt + lever + stirrup + trigger(0.0, 0.03, brass()) + butt(dark())
    if rank == 3:
        copper = mat("gold", "c0673a", light="ffc49a")
        spark = mat("gem", "bfe4ff", glow="5fb4ff", power=2.6)
        body = tube([(0, 0.08, 0.115), (0, 0.06, 0.115), (0, -0.2, 0.115), (0, -0.22, 0.115)], [(0.03, 0.04), (0.04, 0.056), (0.04, 0.056), (0.03, 0.04)], dark(), 20, steps=4, power=4, smooth=False)
        cells = []
        for y in (0.02, -0.06, -0.14):
            cells += lathe([(0.012, 0), (0.021, 0.006), (0.021, 0.05), (0.012, 0.062)], spark, 12, at=(0, y, 0.165)) + lathe([(0.026, 0), (0.026, 0.014)], copper, 14, at=(0, y, 0.163)) + lathe([(0.024, 0), (0.022, 0.012), (0.008, 0.02)], copper, 14, at=(0, y, 0.214))
        rails = both(tube([(-0.034, -0.2, 0.115), (-0.036, -0.5, 0.115), (-0.028, -0.62, 0.115), (-0.045, -0.7, 0.115)], [(0.007, 0.02), (0.007, 0.018), (0.007, 0.02), (0.005, 0.008)], dark(), 10, power=4))
        muzzle = ball(0.019, spark, (0, -0.655, 0.115), 12)
        return stock(RIFLE(), 0.04, walnut(), 0.012) + body + cells + rails + coil(-0.23, -0.54, 0.115, 0.024, 0.0072, copper, 12) + tube([(0, -0.2, 0.115), (0, -0.56, 0.115)], [0.014], dark(), 10, steps=2) + muzzle + lathe([(0.03, 0), (0.05, 0.004), (0.05, 0.022), (0.03, 0.026)], copper, 18, axis="y", at=(0, -0.56, 0.115)) + trigger(0.0, 0.03, copper) + butt(copper)
    # Sunfire cannon: a wide bronze mouth behind a vented furnace.
    black = mat("steel", "38343a", light="a49a94")
    heat = emberglow(2.6)
    gun = lathe([(0.052, 0), (0.06, 0.02), (0.054, 0.05), (0.047, 0.2), (0.05, 0.33), (0.072, 0.44), (0.084, 0.452), (0.084, 0.478), (0.066, 0.478), (0.045, 0.34)], golden(), 26, axis="y", at=(0, -0.22, 0.125))
    core = lathe([(0.055, 0), (0.04, 0.004)], heat, 20, axis="y", at=(0, -0.62, 0.125))
    hoops = [x for y, r in ((-0.3, 0.052), (-0.44, 0.05)) for x in lathe([(r, 0), (r * 1.14, 0.004), (r * 1.14, 0.026), (r, 0.03)], black, 24, axis="y", at=(0, y, 0.125))]
    furnace = tube([(0, 0.09, 0.12), (0, 0.06, 0.122), (0, -0.21, 0.125), (0, -0.23, 0.125)], [(0.035, 0.045), (0.056, 0.07), (0.056, 0.07), (0.045, 0.055)], black, 24, steps=4, power=4, smooth=False)
    vents = both([x for i in range(4) for x in move(tube([(0, 0.0, -0.032), (0, 0, 0.032)], [(0.006, 0.0085)] * 2, heat, 8, steps=2), (-0.0545, 0.02 - i * 0.052, 0.125), (24, 0, 0))])
    frame = both([x for z in (0.076, 0.174) for x in tube([(-0.05, 0.055, z), (-0.05, -0.2, z)], [(0.008, 0.007)] * 2, golden(), 8, steps=2, power=3)])
    handle = tube([(0, 0.02, 0.185), (0, 0.0, 0.225), (0, -0.12, 0.225), (0, -0.14, 0.185)], [0.01], black, 8, steps=n(14, 8))
    return stock(RIFLE(), 0.048, mat("wood", "4a1f1a"), 0.014) + gun + core + hoops + furnace + vents + frame + handle + trigger(0.0, 0.03, golden()) + butt(golden(), 0.027)


def staff(rank):
    """Held a little above the middle, 1.9 m long. The head starts near 0.75."""
    low = -0.88
    if rank == 0:
        oak = mat("wood", "7a5432")
        pole = tube([(0, 0.012, low), (0, -0.014, -0.5), (0, 0.012, -0.1), (0, -0.012, 0.35), (0, 0.016, 0.72)], [0.018, 0.021, 0.022, 0.023, 0.03], oak, 12, steps=n(24, 10), rough=0.5 if S.q > 0.8 else 0.2)
        crook = tube([(0, 0.016, 0.7), (0, 0.02, 0.8), (0, -0.05, 0.93), (0, -0.14, 0.9), (0, -0.135, 0.81), (0, -0.075, 0.8)], [0.03, 0.029, 0.026, 0.021, 0.016, 0.011], oak, 12, steps=n(24, 11), rough=0.55 if S.q > 0.8 else 0.2)
        twig = tube([(0, 0.018, 0.78), (0, 0.055, 0.85), (0, 0.06, 0.93)], [0.017, 0.011, 0.003], oak, 8, rough=0.4)
        return pole + crook + twig + grip(-0.1, 0.12, 0.0245, hide()) + move(grip(-0.03, 0.03, 0.033, hide(), turns=4), (0, 0.016, 0.7))
    if rank == 1:
        # Ember staff: a live coal held in an iron cage.
        coal = move(crumple(ball(0.058, emberglow(2.4), seg=16), 0.014, 30), (0, 0, 0.885))
        cage = around(tube([(0, -0.024, 0.75), (0, -0.075, 0.82), (0, -0.082, 0.9), (0, -0.045, 0.98), (0, -0.055, 1.03)], [(0.01, 0.008), (0.012, 0.008), (0.012, 0.008), (0.009, 0.007), (0.002, 0.002)], iron(), 8, steps=n(16, 8), power=3), 4, 45)
        ring = tube([(math.cos(a) * 0.082, math.sin(a) * 0.082, 0.862) for a in np.linspace(0, TAU, n(24, 10), endpoint=False)], [(0.005, 0.009)], brass(), 6, closed=True, smooth=False)
        return coal + cage + ring + lathe([(0.025, 0.7), (0.034, 0.715), (0.028, 0.735), (0.044, 0.765), (0.03, 0.785)], iron(), 14) + shaft(low, 0.72, 0.022, mat("wood", "4a2f22")) + grip(-0.1, 0.12, 0.0245, hide("6b2f22"), brass()) + cap(low, 0.022, iron(), 0.05)
    if rank == 2:
        # Moon staff: a silver crescent around a pearl.
        silver = mat("steel", "c3ccd6", shade="47546b")
        inner = [(0.058 * math.cos(a) - 0.012, 0.06 * math.sin(a) + 0.008) for a in np.linspace(math.radians(48), math.radians(312), 18)]
        outer = [(0.128 * math.cos(a), 0.128 * math.sin(a)) for a in np.linspace(math.radians(322), math.radians(38), 24)]
        moon = move(plate(np.array(inner + outer), 0.026, silver, 0.007), (0, -0.0, 0.9), (0, 0, 180))
        pearl = ball(0.036, mat("gem", "dbe6f7", shade="7a8fc0", light="ffffff", glow="8fb0e8", power=0.5), (0, -0.018, 0.9), 16)
        return moon + pearl + lathe([(0.024, 0.68), (0.032, 0.69), (0.024, 0.71), (0.036, 0.755), (0.022, 0.785)], silver, 14) + shaft(low, 0.7, 0.021, mat("wood", "5d4a52", light="b9a6ac")) + [x for z in (0.35, -0.35) for x in cap(z, 0.021, silver, 0.03)] + grip(-0.1, 0.12, 0.024, hide("37415c"), silver) + lathe([(0.004, low - 0.06), (0.02, low - 0.01), (0.026, low + 0.03), (0.02, low + 0.04)], silver, 12)
    if rank == 3:
        # Storm staff: a forked iron rod with a charge caught between the tines.
        copper = mat("gold", "b5653b", light="ffc49a")
        spark = mat("gem", "a9d8ff", glow="4aa4ff", power=2.4)
        tines = both(tube([(0, -0.012, 0.72), (0, -0.075, 0.79), (0, -0.098, 0.89), (0, -0.06, 0.99), (0, -0.078, 1.08)], [(0.018, 0.017), (0.016, 0.018), (0.014, 0.018), (0.011, 0.014), (0.001, 0.001)], dark(), 10, steps=n(18, 9), power=3), 1)
        stone = move(gem(0.048, spark, 1.35, 7, 0.85), (0, 0, 0.9))
        wires = both(coil(0, 0.06, 0, 0.0215, 0.005, copper, 4), 0)
        wires = both(move(wires, (0, -0.1, 0.86), (84, 0, 0)), 1)
        return tines + stone + wires + lathe([(0.024, 0.64), (0.034, 0.655), (0.03, 0.7), (0.038, 0.74), (0.02, 0.77)], copper, 14) + shaft(low, 0.66, 0.0215, mat("wood", "34343c", light="8a8d9b")) + grip(-0.1, 0.12, 0.024, hide("2a3345"), copper) + [x for z in (0.4, 0.44, 0.48) for x in cap(z, 0.0225, copper, 0.02)] + cap(low, 0.022, copper, 0.05)
    # Worldtree staff: roots that wind up into a living crown.
    bark = mat("wood", "6a4a30", shade="24160f", light="c29a68")
    strands = []
    for k in range(3):
        a0 = TAU * k / 3
        pts = [(math.cos(a0 + t * 9) * 0.0145, math.sin(a0 + t * 9) * 0.0145, low + (0.72 - low) * t) for t in np.linspace(0, 1, 14)]
        end = [(math.cos(a0 + 9.8) * 0.04, math.sin(a0 + 9.8) * 0.045, 0.8), (math.cos(a0 + 10.3) * 0.06, math.sin(a0 + 10.3) * 0.088, 0.9), (math.cos(a0 + 11) * 0.035, math.sin(a0 + 11) * 0.075, 1.0), (math.cos(a0 + 11.6) * 0.03, math.sin(a0 + 11.6) * 0.07, 1.09)]
        strands += tube(pts + end, [0.011, 0.0155, 0.016, 0.017, 0.016, 0.003], bark, 9, steps=n(56, 26))
    sap = move(crumple(ball(0.043, mat("gem", "e8a83a", shade="8a4a12", light="fff0a8", glow="f0a02a", power=0.9), seg=14, squash=(0.85, 0.9, 1.3)), 0.004, 20), (0, 0, 0.9))
    leaf_mat = mat("cloth", "6f9a3a", shade="274d1f", light="cfe07a")
    leaves = []
    for i, (y, z, a, s) in enumerate([(-0.08, 0.86, 70, 1), (-0.09, 0.95, 40, 1.15), (-0.05, 1.04, 12, 1.2), (0.03, 1.07, -14, 1.1), (0.08, 0.98, -44, 1.2), (0.085, 0.88, -78, 1), (0.03, 0.66, -110, 0.7), (-0.03, 0.5, 100, 0.65)]):
        leaf = plate(outline([(0, 0), (0.026, 0.035), (0, 0.095)], [(0, 0.095), (-0.026, 0.035), (0, 0)], step=7), 0.004, leaf_mat, 0.001, dome=0.004)
        leaves += move(leaf, ((-1) ** i * 0.024, y, z), (a, (-1) ** i * 24, 0), s)
    return strands + sap + leaves + grip(-0.1, 0.12, 0.031, hide("4f5a34"), golden()) + [x for z in (0.6,) for x in cap(z, 0.029, golden(), 0.024)]


def wand(rank):
    if rank == 0:
        wood = mat("wood", "8a6a42")
        return tube([(0, 0.004, -0.09), (0, -0.006, 0.05), (0, 0.008, 0.2), (0, -0.012, 0.36), (0, -0.03, 0.43)], [0.0165, 0.0155, 0.0125, 0.0095, 0.004], wood, 10, steps=n(22, 9), rough=0.6 if S.q > 0.8 else 0.25) + tube([(0, 0.004, 0.22), (0, 0.034, 0.27), (0, 0.036, 0.31)], [0.008, 0.0055, 0.002], wood, 7) + grip(-0.075, 0.055, 0.0185, hide()) + ball(0.0185, wood, (0, 0.004, -0.092), 10, rough=0.003, freq=60)
    if rank == 1:
        copper = mat("gold", "bb6a3c", light="ffc49a")
        prongs = both(tube([(0, -0.006, 0.31), (0, -0.032, 0.35), (0, -0.012, 0.415)], [(0.007, 0.007), (0.007, 0.006), 0.001], copper, 8), 1)
        rod = lathe([(0.011, 0.05), (0.0125, 0.08), (0.0085, 0.18), (0.0095, 0.3), (0.0155, 0.305), (0.0155, 0.325), (0.008, 0.33)], walnut(), 12, smooth=0)
        winding = move(coil(0, 0.13, 0, 0.0125, 0.0036, copper, 8), (0, 0, 0.17), (90, 0, 0))
        return rod + prongs + winding + ball(0.0155, mat("gem", "ffd98a", glow="ff9a2a", power=2.2), (0, 0, 0.368), 12) + grip(-0.075, 0.055, 0.0165, hide("6b2f22"), copper) + pommel(-0.088, 0.022, copper, 1)
    if rank == 2:
        glassy = mat("gem", "a9c4f2", shade="4a55a8", light="ffffff", glow="6f8fe0", power=0.35)
        silver = mat("steel", "bcc6d2")
        cluster = shard([(0, 0, 0.27), (0, -0.004, 0.45)], 0.026, glassy, 6, 3) + shard([(0, -0.01, 0.275), (0, -0.05, 0.375)], 0.015, glassy, 5, 5) + shard([(0, 0.01, 0.275), (0, 0.042, 0.355)], 0.0135, glassy, 5, 8) + shard([(-0.01, 0, 0.275), (-0.036, -0.005, 0.35)], 0.012, glassy, 5, 9)
        claws = around(tube([(0, -0.013, 0.24), (0, -0.032, 0.265), (0, -0.026, 0.305)], [(0.006, 0.005), (0.006, 0.005), 0.001], silver, 7), 3, 60)
        return cluster + claws + lathe([(0.012, 0.055), (0.0105, 0.09), (0.0115, 0.21), (0.018, 0.225), (0.02, 0.245), (0.012, 0.262)], mat("wood", "3f3350", light="9c8cb8"), 12) + lathe([(0.0135, 0.1), (0.0155, 0.105), (0.0135, 0.11)], silver, 12) + grip(-0.075, 0.055, 0.0165, hide("37415c"), silver) + move(gem(0.018, glassy, 1.2), (0, 0, -0.102))
    if rank == 3:
        # Void wand: a broken ring around a sphere that takes light in.
        night = mat("steel", "2b2832", light="857f9c")
        arc = [(0, math.cos(a) * 0.052, 0.37 + math.sin(a) * 0.052) for a in np.linspace(math.radians(-60), math.radians(232), 26)]
        ring = tube(arc, [(0.003, 0.003), (0.009, 0.011), (0.011, 0.013), (0.009, 0.011), (0.002, 0.002)], night, 10, steps=n(26, 12), power=3)
        orb = ball(0.026, mat("gem", "160c24", shade="05030a", light="7a4fae"), (0, 0, 0.372), 18) + tube([(0, math.cos(a) * 0.029, 0.372 + math.sin(a) * 0.029) for a in np.linspace(0, TAU, n(26, 12), endpoint=False)], [0.0028], mat("gem", "c9a4ff", glow="8f5ae0", power=2.0), 6, closed=True, smooth=False)
        chips = [x for i, (y, z) in enumerate([(0.075, 0.32), (0.066, 0.29), (0.088, 0.35)]) for x in shard([(0, y, z), (0, y + 0.008, z + 0.02)], 0.006, night, 5, i)]
        return ring + orb + chips + tube([(0, 0, 0.05), (0, 0.004, 0.18), (0, 0.022, 0.31)], [0.0135, 0.0105, 0.009], night, 10, power=3, twist=160) + grip(-0.075, 0.055, 0.0165, hide("2b2036"), night) + tube([(0, 0, -0.08), (0, 0, -0.1), (0, 0, -0.14)], [0.018, 0.015, 0.001], night, 6, steps=3, smooth=False)
    # Phoenix wand: one long tail feather bound in gold.
    quill = tube([(0, 0, 0.05), (0, -0.006, 0.2), (0, 0.006, 0.36), (0, 0.045, 0.5)], [0.009, 0.0075, 0.005, 0.001], ivory(), 8, steps=n(18, 8))
    vane = []
    red, hot = mat("silk", "c33a1c", shade="5c0f12", light="ff8a3a"), mat("silk", "f08a24", shade="a8330f", light="ffe08a", glow="ff7a18", power=0.5)
    for k in (-1, 1):
        for i in range(n(11, 7)):
            t = i / (n(11, 7) - 1)
            z = 0.17 + t * 0.3
            y = np.interp(z, [0.05, 0.2, 0.36, 0.5], [0, -0.006, 0.006, 0.045])
            l = 0.055 + 0.035 * math.sin(math.pi * min(1, t * 1.15))
            barb = plate(outline([(0, 0), (k * l * 0.42, l * 0.42), (k * l * 0.62, l * 1.25)], [(k * l * 0.62, l * 1.25), (k * l * 0.14, l * 0.8), (0, l * 0.3)], [(0, l * 0.3), (0, 0)], step=6), 0.0045, hot if i % 3 == 2 or t > 0.8 else red, 0.001)
            vane += move(barb, ((-1) ** i * 0.0016, y, z), (0, 0, k * 14))
    eye = ball(0.017, mat("gem", "ffcf4a", glow="ff9a1c", power=1.8), (0, 0.004, 0.4), 12, (0.5, 0.9, 1.4))
    socket = lathe([(0.0125, 0.05), (0.02, 0.06), (0.0145, 0.08), (0.0165, 0.13), (0.021, 0.15), (0.009, 0.175)], golden(), 14)
    return quill + vane + eye + socket + grip(-0.075, 0.055, 0.0165, hide("7a2219"), golden()) + pommel(-0.09, 0.024, golden(), 1) + ball(0.0095, mat("gem", "ffcf4a", glow="ff9a1c", power=1.2), (0, 0, -0.128), 8)


WEAPONS = dict(sword=sword, dagger=dagger, mace=mace, axe=axe, bow=bow, pistol=pistol, rifle=rifle, staff=staff, wand=wand)
