"""The seven craft stations. Each stands at the origin and is about a meter wide."""

from halls_kit import *
from halls_pieces import *

MATERIALS.update(
    {
        "stew": ("stone", "9a5a24", 0.35, 0),
        "glass": ("none", "b9d8d0", 0.08, 0, {"clear": 0.3}),
        "potion": ("none", "2f8a52", 0.12, 0, {"glow": 0.5, "shine": "1f8f4a"}),
        "rose": ("none", "a3283a", 0.12, 0, {"glow": 0.4, "shine": "8f1626"}),
        "rune": ("none", "8f7cff", 0.4, 0, {"glow": 2.4, "shine": "7a5cff"}),
        "crystal": ("none", "7a4fc4", 0.12, 0, {"glow": 0.55, "shine": "6a35d8"}),
        "hot": ("none", "ff8a3c", 0.7, 0, {"glow": 4, "shine": "ff5a18"}),
        "greens": ("none", "5d7a34", 0.8, 0),
        "carrot": ("none", "c4672a", 0.7, 0),
        "thread": ("cloth", "a52c30", 0.9, 0),
    }
)
builds = []


def station(name):
    b = Build(name)
    builds.append(b)
    return b


def bench(b, w=1.24, d=0.66, h=0.74, wood="oak"):
    """A joiner's table: planked top, square legs, stretchers and pegs."""
    n = 4
    for i in range(n):
        b.block(0, h - 0.035, (i - (n - 1) / 2) * d / n, w + rng.uniform(-0.02, 0.02), 0.07, d / n - 0.004, wood, bevel=0.009, wear=0.004, seg=0.32)
    for k in (-1, 1):
        for u in (-1, 1):
            b.block(k * (w / 2 - 0.12), (h - 0.07) / 2, u * (d / 2 - 0.09), 0.1, h - 0.07, 0.1, "walnut", bevel=0.014, wear=0.003)
        b.block(k * (w / 2 - 0.12), 0.17, 0, 0.06, 0.09, d - 0.16, "walnut", bevel=0.01)
        b.block(k * (w / 2 - 0.12), h - 0.12, 0, 0.12, 0.1, d - 0.06, "walnut", bevel=0.012)
        for u in (-1, 1):
            stud(b, k * (w / 2 - 0.12), h - 0.12, u * (d / 2 - 0.03) if u > 0 else -d / 2, 0.018, "iron")
    b.block(0, 0.17, 0, w - 0.3, 0.08, 0.05, "walnut", bevel=0.01)


def flask(b, x, y, z, r, fill, h=None, round_=True):
    """A blown bottle, the liquid inside it and a cork."""
    h = h or r * 2.9
    if round_:
        shape = [(0.001, 0), (r * 0.62, 0), (r * 0.94, r * 0.4), (r, r * 0.85), (r * 0.84, r * 1.4), (r * 0.4, r * 1.85), (r * 0.27, r * 2.1), (r * 0.26, h * 0.93), (r * 0.36, h * 0.95), (r * 0.36, h), (r * 0.24, h)]
    else:
        shape = [(0.001, 0), (r * 0.9, 0), (r, 0.01), (r, h * 0.6), (r * 0.85, h * 0.68), (r * 0.4, h * 0.76), (r * 0.36, h * 0.93), (r * 0.48, h * 0.95), (r * 0.48, h), (r * 0.3, h)]
    level = [(u * 0.9, v * 0.98 + 0.004) for u, v in shape if v < (r * 1.3 if round_ else h * 0.5)]
    b.lathe(x, y, z, [*level, (0.001, level[-1][1])], fill, 14)
    b.lathe(x, y, z, shape, "glass", 14)
    b.lathe(x, y + h - 0.012, z, [(r * 0.24, 0), (r * 0.28, 0.03), (0.001, 0.032)], "sack", 8)


# Cauldron ----------------------------------------------------------------
b = station("Kettle")
for i in range(11):
    a = tau * i / 11 + rng.uniform(-0.08, 0.08)
    b.rock(0.5 * math.cos(a), 0.06, 0.5 * math.sin(a), 0.27, 0.19, 0.23, "rock", detail=3, rough=0.12, cuts=5)
for i in range(6):
    a = tau * i / 6 + 0.2
    c, s = math.cos(a), math.sin(a)
    b.tube([(0.04 * c, 0.17, 0.04 * s), (0.2 * c, 0.11, 0.2 * s), (0.4 * c, 0.05, 0.4 * s)], [0.04, 0.052, 0.05], "beam", 7)
    b.lathe(0.4 * c, 0.05, 0.4 * s, [(0.05, 0), (0.001, 0.004)], "honey", 7, spin=np.array(Vector((c, -0.15, s)).to_track_quat("Y", "X").to_matrix()))
for i in range(16):
    a, r = rng.uniform(0, tau), rng.uniform(0.02, 0.26)
    b.rock(r * math.cos(a), 0.05, r * math.sin(a), 0.09, 0.06, 0.08, "ember" if i % 3 else "soot", detail=2, cuts=3)
b.lathe(0, 0, 0, [(0.001, 0.31), (0.12, 0.315), (0.27, 0.36), (0.39, 0.46), (0.445, 0.59), (0.43, 0.72), (0.375, 0.82), (0.36, 0.86), (0.385, 0.895), (0.435, 0.915), (0.44, 0.935), (0.41, 0.942), (0.375, 0.925), (0.345, 0.88), (0.36, 0.8)], "iron", 32)
for y, r in ((0.7, 0.438), (0.76, 0.418)):
    b.lathe(0, y, 0, [(r, -0.007), (r + 0.006, -0.003), (r + 0.006, 0.003), (r - 0.006, 0.008)], "iron", 32)
for i in range(3):
    a = tau * i / 3 + 0.52
    c, s = math.cos(a), math.sin(a)
    b.tube([(0.3 * c, 0.42, 0.3 * s), (0.4 * c, 0.27, 0.4 * s), (0.42 * c, 0.1, 0.42 * s), (0.46 * c, 0.02, 0.46 * s)], [0.045, 0.034, 0.028, 0.04], "iron", 7, smooth=2)
for k in (-1, 1):
    b.lathe(k * 0.435, 0.78, 0, [(0.05, 0), (0.04, 0.02), (0.02, 0.03)], "iron", 10, spin=turn(z=-k * math.pi / 2))
    b.tube([(k * (0.47 + 0.035 * math.sin(t)), 0.77 - 0.055 + 0.075 * -math.cos(t) + 0.02, 0.075 * math.sin(t * 1.0) * 0 + 0.07 * math.sin(t)) for t in np.linspace(0, tau, 15)], 0.0115, "iron", 7, closed=True)
b.sheet(lambda u, v: (0.366 * v * np.cos(u * tau), 0.845 + 0.008 * np.sin(u * tau * 3 + v * 7) * v * (1 - v) * 4 + 0.006 * np.sin(v * 21), 0.366 * v * np.sin(u * tau)), 26, 7, "stew", (0.5, 0.5))
for i in range(15):
    a, r = rng.uniform(0, tau), 0.3 * math.sqrt(rng.uniform(0, 1))
    kind = ("greens", "carrot", "wax")[i % 3]
    x, z = r * math.cos(a), r * math.sin(a)
    if kind == "carrot":
        b.lathe(x, 0.847, z, [(0.026, -0.01), (0.026, 0.006), (0.02, 0.01), (0.001, 0.01)], kind, 9, spin=turn(0.3 * rng.normal(), 0, 0.3 * rng.normal()))
    else:
        b.rock(x, 0.85, z, 0.055, 0.024, 0.045, kind, detail=3, cuts=2)
b.tube([(-0.05, 0.84, 0.05), (0.1, 1.0, 0.02), (0.31, 1.27, -0.06), (0.345, 1.315, -0.07)], [0.014, 0.0145, 0.017, 0.012], "honey", 9, smooth=2)
for i in range(3):
    mark("fire", (i - 1) * 0.15, 0.2 + 0.03 * (i == 1), 0.18 - 0.05 * abs(i - 1), size=1.9)
mark("fire", 0.06, 0.2, -0.1, size=1.8)
mark("steam", 0, 0.95, 0)
mark("halo", 0, 0.25, 0.4, size=1.5, color="ff7a28", power=0.22)

# Anvil -------------------------------------------------------------------
b = station("Anvil")
bark = lambda a, h: 1 + 0.035 * np.sin(a * 9 + h * 4) + 0.02 * np.sin(a * 17 - h * 9) + 0.05 * np.sin(a * 2 + 1)
b.lathe(0, 0, 0, [(0.33, 0), (0.3, 0.06), (0.275, 0.16), (0.265, 0.5), (0.26, 0.535)], "beam", 28, twist=bark)
b.lathe(0, 0, 0, [(0.262, 0.533), (0.25, 0.55), (0.001, 0.552)], "honey", 28, twist=bark)
for y in (0.14, 0.43):
    b.lathe(0, y, 0, [(0.29, -0.028), (0.298, -0.025), (0.298, 0.025), (0.28, 0.028)], "iron", 28)
    for i in range(6):
        a = tau * i / 6 + 0.2
        b.ball(0.298 * math.cos(a), y, 0.298 * math.sin(a), 0.014, "iron", 6)
# Feet, waist and body are lofted from cross-sections.
loft = [(0.55, 0.2, 0.135), (0.585, 0.2, 0.135), (0.62, 0.15, 0.105), (0.66, 0.105, 0.085), (0.71, 0.1, 0.082), (0.755, 0.14, 0.09), (0.79, 0.22, 0.097), (0.88, 0.235, 0.1), (0.893, 0.23, 0.095)]
b.lathe(0, 0, 0, [(1, y) for y, *_ in loft], "steel", 32, sharp=180, spin=None, twist=None) if False else None
ys = [l[0] for l in loft]
for (y0, w0, d0), (y1, w1, d1) in zip(loft, loft[1:]):
    pass


def slab(u, v):
    a = u * tau
    y = np.interp(v, np.linspace(0, 1, len(loft)), ys)
    w = np.interp(v, np.linspace(0, 1, len(loft)), [l[1] for l in loft])
    d = np.interp(v, np.linspace(0, 1, len(loft)), [l[2] for l in loft])
    p = 0.32
    c, s = np.cos(a), np.sin(a)
    return w * np.sign(c) * np.abs(c) ** p, y, d * np.sign(s) * np.abs(s) ** p


b.sheet(slab, 40, len(loft) - 1, "iron", (1.2, 0.4), flip=True)
b.block(0.02, 0.888, 0, 0.5, 0.036, 0.2, "steel", bevel=0.006, seg=0.12, tone=0.02, edge=0.5)
b.tube([(-0.2, 0.848, 0), (-0.31, 0.85, 0), (-0.41, 0.862, 0), (-0.49, 0.88, 0), (-0.53, 0.893, 0)], [0.098, 0.078, 0.052, 0.024, 0.008], "steel", 16, smooth=2, flat=0.86)
b.block(0.33, 0.872, 0, 0.16, 0.05, 0.12, "iron", bevel=0.008)
b.block(0.235, 0.907, 0.05, 0.022, 0.003, 0.022, "ink", bevel=0.001)
# A blade in progress, the hammer resting beside it, tongs against the stump.
b.block(-0.06, 0.914, 0.03, 0.42, 0.014, 0.045, "hot", bevel=0.005, spin=turn(y=0.25), tone=0)
b.block(0.24, 0.9135, -0.045, 0.22, 0.013, 0.042, "iron", bevel=0.005, spin=turn(y=0.25))
with b.at(0.1, 0.94, -0.04, spin=turn(y=-0.6)):
    b.tube([(0, 0, -0.04), (0, 0, 0.12), (0, -0.004, 0.34)], [0.013, 0.015, 0.018], "honey", 8, smooth=2)
    b.block(0, 0, -0.045, 0.16, 0.062, 0.062, "iron", bevel=0.012)
    for k in (-1, 1):
        b.lathe(k * 0.085, 0, -0.045, [(0.036, 0), (0.038, 0.012), (0.034, 0.018), (0.001, 0.019)], "steel", 12, spin=turn(z=-k * math.pi / 2))
for k in (-1, 1):
    b.tube([(0.34 + k * 0.05, 0.0, 0.26), (0.33 + k * 0.03, 0.3, 0.22), (0.325 - k * 0.012, 0.52, 0.19), (0.32 + k * 0.03, 0.62, 0.17), (0.32, 0.68, 0.16)], [0.008, 0.009, 0.013, 0.01, 0.007], "iron", 7, smooth=3)
with b.at(-0.52, 0, 0.22, scale=0.42):
    barrel(b, 0, 0, 0, 0.42, 0.78)
b.lathe(-0.52, 0.27, 0.22, [(0.155, 0), (0.001, 0.0)], "ink", 16)
mark("halo", -0.04, 0.95, 0.08, size=0.8, color="ff6a20", power=0.3)

# Gears -------------------------------------------------------------------
b = station("Gears")
bench(b)


def gear(b, x, y, z, r, teeth, metal="brass", thick=0.03, spokes=5, spin=0.0):
    with b.at(x, y, z, spin=turn(z=spin)):
        b.hoop(0, 0, -thick / 2, r * 0.72, [(0, 0), (r * 0.16, 0), (r * 0.16, thick), (0, thick)], metal, teeth * 2, 0, tau)
        for i in range(teeth):
            a = tau * i / teeth
            b.block(r * 0.94 * math.cos(a), r * 0.94 * math.sin(a), 0, tau * r / teeth * 0.5, r * 0.17, thick * 0.94, metal, bevel=0.003, taper=-1.3 / r * 0.3, spin=turn(z=a - math.pi / 2), tone=0.05)
        for i in range(spokes):
            a = tau * i / spokes
            b.beam((r * 0.15 * math.cos(a), r * 0.15 * math.sin(a), 0), (r * 0.75 * math.cos(a), r * 0.75 * math.sin(a), 0), r * 0.13, thick * 0.7, metal, bevel=0.004)
        b.lathe(0, 0, -thick * 0.7, [(r * 0.22, 0), (r * 0.22, thick * 1.2), (r * 0.15, thick * 1.5), (r * 0.09, thick * 1.5), (r * 0.09, thick * 1.8), (0.001, thick * 1.9)], "steel", 14, spin=turn(x=math.pi / 2))


for x in (-0.4, 0.4):
    b.block(x, 1.0, -0.08, 0.06, 0.52, 0.09, "walnut", bevel=0.01)
    for y in (0.79, 1.22):
        b.block(x, y, -0.08, 0.075, 0.035, 0.105, "brass", bevel=0.006)
b.block(0, 1.235, -0.08, 0.92, 0.055, 0.1, "walnut", bevel=0.012)
b.block(0, 0.995, -0.1, 0.78, 0.03, 0.02, "iron", bevel=0.004)
gear(b, -0.16, 0.99, -0.03, 0.19, 18, "brass", spin=0.1)
gear(b, 0.125, 0.965, -0.03, 0.105, 10, "copper", spokes=4, spin=0.17)
gear(b, 0.265, 1.085, -0.03, 0.085, 8, "steel", spokes=3)
gear(b, 0.22, 0.99, 0.02, 0.05, 7, "gold", thick=0.02, spokes=3)
b.tube([(-0.16, 0.99, 0.04), (-0.16, 0.99, 0.1), (-0.07, 0.94, 0.1), (-0.07, 0.94, 0.17)], 0.008, "steel", 7)
b.ball(-0.07, 0.94, 0.17, 0.02, "honey", 9)
# Vise, spanners, screws, a wound spring and a plan held by a gear.
with b.at(0.45, 0.74, 0.2):
    for z, d in ((-0.03, 0.05), (0.05, 0.05)):
        b.block(0, 0.06, z, 0.15, 0.12, d, "iron", bevel=0.01)
        b.block(0, 0.128, z, 0.16, 0.024, d * 0.9, "steel", bevel=0.004)
    b.tube([(0, 0.05, 0.05), (0, 0.05, 0.17)], 0.012, "steel", 8)
    b.tube([(-0.07, 0.05, 0.16), (0.07, 0.05, 0.16)], 0.006, "steel", 6)
b.block(-0.2, 0.7425, 0.17, 0.38, 0.003, 0.26, "paper", bevel=0.0005, spin=turn(y=0.12))
for i in range(4):
    b.tube([(-0.2 + 0.06 * math.cos(t) + (i - 1.5) * 0.07, 0.7455, 0.17 + 0.05 * math.sin(t)) for t in np.linspace(0, tau, 15)], 0.0012, "blue", 4, closed=True)
with b.at(0.18, 0.75, 0.23, spin=turn(y=0.5) @ turn(x=math.pi / 2)):
    b.beam((0, -0.12, 0), (0, 0.1, 0), 0.026, 0.01, "steel", bevel=0.003)
    b.hoop(0, 0.13, -0.006, 0.02, [(0, 0), (0.014, 0), (0.014, 0.012), (0, 0.012)], "steel", 10, -0.9, math.pi + 0.9)
    b.hoop(0, -0.14, -0.006, 0.012, [(0, 0), (0.012, 0), (0.012, 0.012), (0, 0.012)], "steel", 10, 0, tau)
b.tube([(-0.46 + 0.03 * math.cos(t), 0.755 + t * 0.0035, 0.2 + 0.03 * math.sin(t)) for t in np.linspace(0, tau * 5, 70)], 0.0045, "steel", 5)
for i in range(9):
    b.lathe(0.02 + rng.uniform(-0.05, 0.06), 0.74, 0.27 + rng.uniform(-0.03, 0.03), [(0.01, 0), (0.01, 0.006), (0.004, 0.007), (0.004, 0.02), (0.001, 0.021)], "brass", 6)

# Loom --------------------------------------------------------------------
b = station("Loom")
for k in (-1, 1):
    b.block(k * 0.56, 0.7, -0.22, 0.085, 1.4, 0.1, "oak", bevel=0.014, wear=0.003)
    b.block(k * 0.56, 0.42, 0.28, 0.085, 0.84, 0.1, "oak", bevel=0.014, wear=0.003)
    b.block(k * 0.56, 0.12, 0.02, 0.08, 0.1, 0.66, "walnut", bevel=0.012)
    b.block(k * 0.56, 0.72, 0.03, 0.07, 0.08, 0.56, "walnut", bevel=0.012)
    b.ball(k * 0.56, 1.43, -0.22, 0.045, "oak", 12)
    b.lathe(k * 0.62, 0.78, 0.28, [(0.075, 0), (0.08, 0.008), (0.08, 0.02), (0.05, 0.025), (0.001, 0.026)], "walnut", 8, spin=turn(z=-k * math.pi / 2), sharp=20)
for y, z, r, wood in ((1.3, -0.22, 0.035, "honey"), (0.78, 0.28, 0.05, "honey"), (0.3, -0.2, 0.05, "honey"), (0.17, 0.02, 0.03, "walnut")):
    b.tube([(-0.6, y, z), (0.6, y, z)], r, wood, 14)
top, low = (1.3, -0.183), (0.79, 0.332)
for i in range(46):
    x = -0.44 + i * 0.88 / 45
    b.tube([(x, top[0], top[1]), (x, low[0], low[1] - 0.004)], 0.0022, "cream", 3, tone=0.2)
# The finished cloth rolls over the breast beam.
weave = lambda u, v: (0.88 * (u - 0.5), 1.07 - 0.29 * v, 0.03 + 0.302 * v + 0.004 * np.sin(u * 40))
bands = lambda u, v: 1.0 + 0.1 * np.sin(u * 90)
b.sheet(weave, 20, 4, "thread", (0.9, 0.4), bands)
for v0, v1, c in ((0.12, 0.2, "gilt"), (0.3, 0.33, "cream"), (0.45, 0.62, "gilt"), (0.74, 0.77, "cream"), (0.86, 0.94, "gilt")):
    b.sheet(lambda u, v: tuple(a + o for a, o in zip(weave(u, v0 + (v1 - v0) * v), (0, 0.0025, 0.0025))), 20, 1, c, (0.9, 0.05), bands)
b.sheet(lambda u, v: (0.88 * (u - 0.5), 0.78 - 0.42 * v, 0.333 + 0.012 * np.sin(u * 14) * v - 0.05 * v), 20, 5, "thread", (0.9, 0.4), bands)
b.sheet(lambda u, v: (0.88 * (u - 0.5), 0.6 - 0.05 * v, 0.329), 20, 1, "gilt", (0.9, 0.05), bands)
for y, z in ((1.13, -0.03), (1.05, 0.03)):
    b.block(0, y, z, 1.06, 0.035, 0.03, "walnut", bevel=0.008)
b.block(0, 0.98, 0.11, 1.0, 0.06, 0.022, "honey", bevel=0.007)
with b.at(0.2, 0.845, 0.31, spin=turn(y=0.2, x=0.6)):
    b.tube([(-0.12, 0, 0), (-0.07, 0, 0), (0.07, 0, 0), (0.12, 0, 0)], [0.002, 0.022, 0.022, 0.002], "honey", 9, smooth=3, flat=0.7)
    b.tube([(-0.05, 0.012, 0), (0.05, 0.012, 0)], 0.014, "red", 8)
for i, c in enumerate(("blue", "green", "gilt")):
    x = -0.3 + i * 0.26
    b.lathe(x, 0, 0.42, [(0.055, 0), (0.055, 0.014), (0.02, 0.018), (0.02, 0.02)], "honey", 12)
    b.lathe(x, 0.018, 0.42, [(0.024, 0), (0.045, 0.012), (0.05, 0.06), (0.042, 0.1), (0.02, 0.115)], c, 12, twist=lambda a, h: 1 + 0.03 * np.sin(h * 400))
    b.lathe(x, 0.128, 0.42, [(0.045, 0), (0.045, 0.012), (0.001, 0.013)], "honey", 12)

# Retort ------------------------------------------------------------------
b = station("Retort")
bench(b, wood="walnut")
b.block(0, 0.743, 0.02, 0.9, 0.012, 0.46, "slate", bevel=0.004)
# Copper still on a brass stand, its neck cooled in a coil.
sx = -0.27
for i in range(3):
    a = tau * i / 3 + 0.5
    b.tube([(sx + 0.14 * math.cos(a), 0.75, 0.0 + 0.14 * math.sin(a)), (sx + 0.1 * math.cos(a), 0.86, 0.1 * math.sin(a))], 0.009, "iron", 6)
b.hoop(sx, 0.86, 0, 0.1, [(0, -0.006), (0.012, -0.006), (0.012, 0.006), (0, 0.006)], "iron", 20, 0, tau, spin=turn(x=math.pi / 2)) if False else b.tube([(sx + 0.105 * math.cos(t), 0.86, 0.105 * math.sin(t)) for t in np.linspace(0, tau, 21)], 0.008, "iron", 6, closed=True)
b.lathe(sx, 0.85, 0, [(0.001, 0), (0.08, 0.005), (0.135, 0.05), (0.15, 0.11), (0.13, 0.17), (0.09, 0.2), (0.088, 0.215)], "copper", 24)
b.lathe(sx, 1.06, 0, [(0.092, 0), (0.1, 0.005), (0.1, 0.018), (0.075, 0.03), (0.085, 0.06), (0.07, 0.11), (0.034, 0.145), (0.026, 0.17)], "copper", 24)
b.lathe(sx, 0.96, 0, [(0.151, -0.008), (0.157, 0), (0.151, 0.008)], "brass", 24)
b.tube([(sx, 1.21, 0), (sx + 0.01, 1.29, 0), (sx + 0.08, 1.34, 0), (sx + 0.24, 1.29, 0), (sx + 0.4, 1.2, 0), (sx + 0.5, 1.17, 0), (sx + 0.55, 1.1, 0)], [0.027, 0.026, 0.024, 0.018, 0.015, 0.013, 0.013], "copper", 10, smooth=4)
cx = 0.28
b.tube([(cx + 0.055 * math.cos(t), 1.1 - t * 0.0085, 0.055 * math.sin(t)) for t in np.linspace(0, tau * 4, 60)], 0.0085, "copper", 6)
b.lathe(cx, 0.86, 0, [(0.085, 0), (0.09, 0.01), (0.09, 0.27), (0.096, 0.28)], "glass", 18)
for y in (0.862, 1.13):
    b.lathe(cx, y, 0, [(0.088, -0.008), (0.098, -0.005), (0.098, 0.005), (0.088, 0.008)], "brass", 18)
for i in range(3):
    a = tau * i / 3
    b.tube([(cx + 0.098 * math.cos(a), 0.75, 0.098 * math.sin(a)), (cx + 0.098 * math.cos(a), 1.13, 0.098 * math.sin(a))], 0.006, "brass", 6)
b.tube([(cx + 0.05, 0.885, 0), (cx + 0.13, 0.87, 0.05), (cx + 0.14, 0.845, 0.1)], 0.0075, "copper", 6, smooth=3)
flask(b, cx + 0.14, 0.75, 0.13, 0.05, "potion", 0.11)
flask(b, -0.02, 0.75, 0.15, 0.062, "rose")
flask(b, 0.11, 0.75, 0.2, 0.034, "potion", 0.14, False)
flask(b, -0.5, 0.75, 0.12, 0.045, "potion", 0.17, False)
flask(b, -0.51, 0.75, -0.02, 0.04, "rose", 0.2, False)
b.lathe(sx, 0.75, 0, [(0.001, 0), (0.05, 0), (0.055, 0.02), (0.04, 0.05), (0.014, 0.056), (0.014, 0.068)], "brass", 14)
mark("candle", sx, 0.835, 0)
b.lathe(-0.17, 0.75, 0.22, [(0.001, 0), (0.035, 0), (0.03, 0.012), (0.05, 0.035), (0.058, 0.07), (0.052, 0.07), (0.04, 0.035), (0.001, 0.02)], "pale", 16)
b.tube([(-0.165, 0.775, 0.22), (-0.115, 0.87, 0.205)], [0.013, 0.009], "pale", 8)
book(b, 0.5, 0.74, -0.12, 0.2, 0.045, 0.16, "maroon", 0.3)
scroll(b, -0.36, 0.74, 0.27, 0.2, 0.014, 0.15)
for i in range(14):
    x, z = -0.46 + rng.uniform(-0.05, 0.06), 0.24 + rng.uniform(-0.03, 0.03)
    a = rng.uniform(0, tau)
    b.sheet(lambda u, v: (x + 0.05 * (u - 0.5) * math.cos(a) - 0.02 * (v - 0.5) * np.sin(np.pi * np.clip(u, 0, 1)) * math.sin(a), 0.752 + 0.012 * np.sin(np.pi * u), z + 0.05 * (u - 0.5) * math.sin(a) + 0.02 * (v - 0.5) * np.sin(np.pi * np.clip(u, 0, 1)) * math.cos(a)), 3, 1, "greens")

# Altar -------------------------------------------------------------------
b = station("Altar")
b.lathe(0, 0, 0, [(0.52, 0), (0.52, 0.1), (0.5, 0.12), (0.001, 0.12)], "stone", 8, sharp=20)
b.lathe(0, 0.12, 0, [(0.43, 0), (0.43, 0.08), (0.39, 0.1), (0.36, 0.11), (0.3, 0.15), (0.27, 0.18), (0.26, 0.2), (0.25, 0.46), (0.27, 0.5), (0.33, 0.55), (0.37, 0.58), (0.38, 0.6)], "stone", 8, sharp=20)
b.lathe(0, 0.72, 0, [(0.42, 0), (0.45, 0.015), (0.45, 0.07), (0.43, 0.085), (0.001, 0.085)], "pale", 8, sharp=20)
for i in range(8):
    a = tau * (i + 0.5) / 8
    c, s = math.cos(a), math.sin(a)
    b.block(0.252 * c, 0.46, 0.252 * s, 0.14, 0.2, 0.02, "slate", bevel=0.007, spin=turn(y=math.pi / 2 - a))
    b.block(0.2665 * c, 0.46, 0.2665 * s, 0.018, 0.11, 0.005, "rune", bevel=0.001, spin=turn(y=math.pi / 2 - a) @ turn(z=0.0 if i % 2 else 0.5))
    b.block(0.2665 * c, 0.46 + (0.02 if i % 3 else -0.02), 0.2665 * s, 0.05, 0.012, 0.005, "rune", bevel=0.001, spin=turn(y=math.pi / 2 - a) @ turn(z=0.4 if i % 2 else -0.5))
    a = tau * i / 8
    b.beam((0.47 * math.cos(a), 0.11, 0.47 * math.sin(a)), (0.405 * math.cos(a), 0.225, 0.405 * math.sin(a)), 0.05, 0.05, "brass", bevel=0.01)
b.lathe(0, 0.803, 0, [(0.34, 0), (0.34, 0.008), (0.31, 0.008), (0.31, 0.003)], "brass", 40)
b.lathe(0, 0.803, 0, [(0.2, 0.003), (0.2, 0.008), (0.185, 0.008), (0.185, 0.0)], "brass", 32)
b.lathe(0, 0.803, 0, [(0.17, 0.004), (0.15, 0.006), (0.001, 0.005)], "slate", 24)
for i in range(12):
    a = tau * i / 12
    with b.at(0.255 * math.cos(a), 0.807, 0.255 * math.sin(a), spin=turn(y=-a)):
        b.block(0, 0, 0, 0.05, 0.004, 0.008, "rune", bevel=0.001)
        b.block(0.01 * (-1) ** i, 0, 0.012, 0.008, 0.004, 0.026, "rune", bevel=0.001)
# Three brass arms cradle the stone that floats above.
for i in range(3):
    a = tau * i / 3 + math.pi / 6 + math.pi / 3
    c, s = math.cos(a), math.sin(a)
    b.tube([(0.36 * c, 0.8, 0.36 * s), (0.4 * c, 0.92, 0.4 * s), (0.33 * c, 1.06, 0.33 * s), (0.22 * c, 1.13, 0.22 * s)], [0.024, 0.02, 0.014, 0.003], "brass", 8, smooth=4)
    b.lathe(0.36 * c, 0.803, 0.36 * s, [(0.036, 0), (0.036, 0.012), (0.026, 0.02)], "brass", 12)
candlestick(b, -0.31, 0.805, 0.14, 0.05, 0.1)
candle(b, 0.3, 0.805, 0.18, 0.07, 0.026)
candle(b, 0.35, 0.805, 0.11, 0.045, 0.024)

# A cut stone, turned by the game.
b = station("Crystal")
for r, spots in ((1.0, None),):
    pts = [(0.001, -0.25), (0.1, -0.08), (0.125, 0.04), (0.08, 0.17), (0.001, 0.26)]
    b.lathe(0, 0, 0, pts, "crystal", 6, sharp=1)
    b.parts = b.parts[:-1]
    for (r0, y0), (r1, y1) in zip(pts, pts[1:]):
        for i in range(6):
            a, c = tau * i / 6, tau * (i + 1) / 6
            p = [np.array([r0 * math.cos(a), y0, r0 * math.sin(a)]), np.array([r0 * math.cos(c), y0, r0 * math.sin(c)]), np.array([r1 * math.cos(c), y1, r1 * math.sin(c)]), np.array([r1 * math.cos(a), y1, r1 * math.sin(a)])]
            n = np.cross(p[2] - p[0], p[1] - p[3])
            n = n / np.linalg.norm(n)
            n = n * (1 if n @ np.array([math.cos((a + c) / 2), 0, math.sin((a + c) / 2)]) > 0 else -1)
            b.add(p, [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2, 3)], "crystal", rng.uniform(0.7, 1.4))

# Tanning rack --------------------------------------------------------------
b = station("Rack")
for k in (-1, 1):
    b.beam((k * 0.56, 0, 0.05), (k * 0.5, 1.56, -0.06), 0.085, 0.085, "oak", bevel=0.018, wear=0.006)
    b.beam((k * 0.555, 0, -0.42), (k * 0.505, 1.4, -0.1), 0.065, 0.065, "walnut", bevel=0.014, wear=0.005)
for y, z in ((0.26, 0.03), (1.46, -0.055)):
    b.beam((-0.64, y, z), (0.64, y, z), 0.075, 0.075, "oak", bevel=0.018, wear=0.006)
    for k in (-1, 1):
        for i in range(4):
            b.tube([(k * 0.52 + 0.052 * math.cos(t), y + (i - 1.5) * 0.016 + 0.01 * math.sin(t), z + 0.056 * math.sin(t)) for t in np.linspace(0, tau, 11)], 0.0075, "sack", 5, closed=True)
# The hide: a body with four legs and a neck, pulled tight at its laces.
grip = [(0.0, 0.52), (0.42, 0.5), (0.36, 0.3), (0.31, 0.02), (0.36, -0.26), (0.43, -0.45), (0.16, -0.38), (0.0, -0.46)]
outline = np.array(grip + [(-x, y) for x, y in grip[-2:0:-1]] + [grip[0]])
angle = np.linspace(0, 1, len(outline))


def skin(u, v):
    x, y = np.interp(u % 1.0, angle, outline[:, 0]), np.interp(u % 1.0, angle, outline[:, 1])
    slack = 1 - 0.05 * np.sin(u * tau * 14) ** 2 * v**4
    return x * v * slack, 0.87 + y * v * slack, -0.005 - 0.0754 * y * v + 0.03 * v * (1 - v) * np.sin(u * tau * 3) - 0.012 * (1 - v)


b.sheet(skin, 56, 6, "tan", (1.6, 0.5), lambda u, v: 1.2 - 0.6 * v**3 + 0.08 * np.sin(u * 40 + v * 9))
for u in np.linspace(0, 1, 15)[:-1]:
    x, y, z = (float(t) for t in skin(np.array(u), np.array(0.97)))
    if abs(x) > 0.27:
        ex, ey = math.copysign(0.525, x), y + 0.05 * math.copysign(1, y - 0.87)
    else:
        ex, ey = x * 1.3, (1.43 if y > 0.87 else 0.3)
    b.tube([(x, y, z), (ex, ey, 0.0 - 0.0754 * (ey - 0.87))], 0.005, "cream", 5)
    b.tube([(x + 0.012 * math.cos(t), y + 0.012 * math.sin(t), z + 0.004) for t in np.linspace(0, tau, 8)], 0.0035, "sack", 4, closed=True)
with b.at(0.3, 0, 0.42, scale=0.62):
    barrel(b, 0, 0, 0, 0.36, 0.42, "oak")
b.lathe(0.3, 0.225, 0.42, [(0.2, 0), (0.001, 0.0)], "hide", 18)
with b.at(-0.26, 0.0, 0.4, spin=turn(y=0.5)):
    for i in range(3):
        b.tube([(-0.2, 0.05 + 0.0 + (0.075 if i == 2 else 0), (i - 0.5) * 0.1 if i < 2 else 0), (0.2, 0.05 + (0.075 if i == 2 else 0), (i - 0.5) * 0.1 if i < 2 else 0)], 0.048, ("hide", "tan", "maroon")[i], 12)
with b.at(0.52, 0.95, 0.09, spin=turn(z=0.15)):
    b.tube([(0, 0.12, 0), (0, 0.02, 0)], 0.013, "honey", 8)
    b.sheet(lambda u, v: (0.09 * np.cos(math.pi * (0.1 + 0.8 * u)) * (1 - 0.45 * v), 0.03 - (0.09 * np.sin(math.pi * (0.1 + 0.8 * u))) * (1 - 0.45 * v), 0.004 + 0 * u), 10, 2, "steel", flip=True)

lamp(0, 2.6, 2.4, "ffe0bd", 6, size=0.9)
lamp(-2.2, 1.8, 0.8, "ffc98f", 2.6, size=0.7)
lamp(2.2, 1.6, -0.6, "b9cdf5", 2.2, size=0.7)
floor = Build("Ground")
floor.block(0, -0.05, 0, 5, 0.1, 5, "walnut", seg=1)
for x in builds + [floor]:
    x.object()
for x in builds:
    kept = x.obj
    finish(x, light(kept, ("c9b8a8", 0.16), 256, beside=("Ground",)))
publish("halls_stations", builds)
