"""Furnishings of the class hall: arms for the Vanguard, books and a totem for the
Mystic wing, a target and a stash for the Shadow wing. Each stands at the origin. The
rack is empty, because the game puts real weapons on it."""

from halls_kit import *
from halls_pieces import *

MATERIALS.update(
    {
        "straw": ("timber", "b8954e", 1.0, 0),
        "bottle": ("none", "4a7a58", 0.12, 0, {"clear": 0.55}),
        "paintred": ("wood", "8c2f22", 0.75, 0),
        "paintblue": ("wood", "3d6a78", 0.75, 0),
        "paintpale": ("wood", "c9b489", 0.75, 0),
    }
)
builds = []


def prop(name):
    b = Build(name)
    builds.append(b)
    return b


# Weapon rack -------------------------------------------------------------
b = prop("Arms")
for k in (-1, 1):
    b.beam((k * 0.8, 0.0, 0.2), (k * 0.8, 1.32, -0.1), 0.08, 0.1, "oak", bevel=0.014, wear=0.003)
    b.beam((k * 0.8, 0.0, -0.36), (k * 0.8, 1.05, -0.08), 0.07, 0.08, "walnut", bevel=0.012)
    b.beam((k * 0.8, 0.2, 0.14), (k * 0.8, 0.2, -0.3), 0.05, 0.07, "walnut", bevel=0.01)
    stud(b, k * 0.8, 1.16, -0.005, 0.02)
    stud(b, k * 0.8, 0.24, 0.205, 0.02)
b.block(0, 0.2, 0.2, 1.72, 0.09, 0.2, "oak", bevel=0.014, wear=0.003, seg=0.3)
b.block(0, 0.255, 0.3, 1.72, 0.05, 0.03, "walnut", bevel=0.008, seg=0.3)
b.block(0, 1.16, -0.03, 1.72, 0.1, 0.07, "oak", bevel=0.014, wear=0.003, seg=0.3)
for i in range(6):
    x = -0.7 + i * 0.28
    b.tube([(x, 1.16, 0.0), (x, 1.15, 0.07), (x, 1.19, 0.09)], [0.013, 0.012, 0.008], "iron", 7, smooth=2)

# Training post -----------------------------------------------------------
b = prop("Pell")
for k in (0, 1):
    with b.at(0, 0, 0, spin=turn(y=k * math.pi / 2 + 0.35)):
        b.block(0, 0.05, 0, 0.96, 0.1, 0.13, "beam", bevel=0.018, wear=0.005)
b.block(0, 0.8, 0, 0.13, 1.5, 0.13, "beam", bevel=0.02, wear=0.004)
b.beam((-0.5, 1.29, 0.02), (0.5, 1.25, 0.02), 0.075, 0.075, "beam", bevel=0.014, wear=0.004)
lumps = lambda a, h: 1 + 0.045 * np.sin(a * 3 + h * 9) + 0.02 * np.sin(a * 11 + h * 23)
b.lathe(0, 0.72, 0, [(0.06, 0), (0.15, 0.02), (0.185, 0.12), (0.17, 0.3), (0.2, 0.46), (0.21, 0.56), (0.13, 0.66), (0.055, 0.69)], "sack", 26, squash=0.78, twist=lumps)
b.lathe(0, 1.42, 0.01, [(0.05, 0), (0.1, 0.03), (0.128, 0.12), (0.12, 0.2), (0.07, 0.27), (0.02, 0.3)], "sack", 20, twist=lumps)
for y, r in ((0.86, 0.184), (1.12, 0.196), (1.44, 0.075)):
    for j in range(2):
        b.lathe(0, y + j * 0.022, 0, [(r, -0.012), (r + 0.014, 0), (r, 0.012)], "tan", 22, squash=0.8 if y < 1.4 else 1)
for k in (-1, 1):
    b.lathe(k * 0.42, 1.27, 0.02, [(0.05, -0.1), (0.075, -0.06), (0.07, 0.05), (0.045, 0.09)], "sack", 14, spin=turn(z=math.pi / 2), twist=lumps)
    for i in range(7):
        a = rng.uniform(0, tau)
        b.tube([(k * 0.5, 1.27, 0.02), (k * 0.6, 1.27 + 0.05 * math.sin(a), 0.02 + 0.05 * math.cos(a))], [0.007, 0.003], "straw", 4)
# Cuts in the cloth with straw coming out.
for x, y, a, l in ((-0.05, 1.18, 0.7, 0.2), (0.06, 0.98, -0.5, 0.17), (-0.03, 0.88, 0.25, 0.12)):
    c, s = math.cos(a), math.sin(a)
    z = 0.158
    b.tube([(x - c * l / 2, y - s * l / 2, z - 0.012), (x, y, z), (x + c * l / 2, y + s * l / 2, z - 0.012)], [0.002, 0.012, 0.002], "ink", 6, smooth=2)
    for i in range(6):
        u = rng.uniform(-0.35, 0.35) * l
        b.tube([(x + c * u, y + s * u, z - 0.01), (x + c * u + rng.normal() * 0.02, y + s * u - 0.035, z + 0.035)], [0.005, 0.002], "straw", 4)
# A dented round shield on one arm.
with b.at(-0.46, 1.2, 0.13, spin=turn(x=math.pi / 2, y=-0.25)):
    b.lathe(0, 0, 0, [(0.27, -0.02), (0.275, 0.0), (0.24, 0.015), (0.1, 0.045), (0.001, 0.05)], "paintred", 28)
    b.lathe(0, 0, 0, [(0.262, 0.0), (0.283, -0.006), (0.29, 0.01), (0.27, 0.025), (0.25, 0.02)], "iron", 28)
    b.lathe(0, 0.035, 0, [(0.09, 0), (0.085, 0.018), (0.05, 0.05), (0.001, 0.062)], "iron", 18)
    for i in range(8):
        a = tau * i / 8
        b.ball(0.268 * math.cos(a), 0.024, 0.268 * math.sin(a), 0.011, "steel", 6)

# Lectern -----------------------------------------------------------------
b = prop("Lectern")
b.lathe(0, 0, 0, [(0.001, 0), (0.24, 0), (0.25, 0.03), (0.2, 0.06), (0.1, 0.09), (0.06, 0.14), (0.05, 0.3), (0.075, 0.36), (0.05, 0.42), (0.045, 0.8), (0.07, 0.86), (0.09, 0.92), (0.001, 0.93)], "walnut", 8, sharp=22)
for i in range(4):
    a = tau * i / 4 + 0.4
    b.lathe(0.22 * math.cos(a), 0, 0.22 * math.sin(a), [(0.03, 0), (0.035, 0.02), (0.02, 0.05), (0.001, 0.055)], "brass", 9)
with b.at(0, 1.0, 0.02, spin=turn(x=0.5)):
    b.block(0, 0, 0, 0.62, 0.035, 0.46, "walnut", bevel=0.01, seg=0.2)
    b.block(0, 0.035, 0.225, 0.62, 0.05, 0.022, "honey", bevel=0.006)
    b.block(0, 0.024, -0.01, 0.52, 0.016, 0.37, "maroon", bevel=0.004)
    for k in (-1, 1):
        page = lambda u, v, k=k: (k * (0.004 + 0.245 * u), 0.034 + 0.034 * np.sin(np.pi * np.minimum(1, u * 1.15 + 0.1)) ** 0.8, -0.185 + 0.35 * v)
        b.sheet(page, 12, 3, "paper")
        b.sheet(lambda u, v, k=k: (k * 0.249, 0.032 + (0.03 * v - 0.012) * (1 + 0 * u), -0.185 + 0.35 * u), 6, 1, "paper")
        for i in range(8):
            z = -0.15 + i * 0.035
            for q in range(4):
                u0, u1 = 0.12 + q * 0.2, 0.12 + q * 0.2 + rng.uniform(0.1, 0.17)
                line = lambda u, v, u0=u0, u1=u1, z=z, k=k: (page(u0 + (u1 - u0) * u, 0)[0], page(u0 + (u1 - u0) * u, 0)[1] + 0.0016, z + 0.006 * v)
                b.sheet(line, 2, 1, "ink")
    b.tube([(0.02, 0.07, -0.18), (0.03, 0.06, 0.16), (0.035, 0.0, 0.26), (0.03, -0.07, 0.262)], 0.006, "red", 5, smooth=3)
for k in (-1, 1):
    b.tube([(k * 0.05, 0.86, 0), (k * 0.26, 0.86, 0.0), (k * 0.42, 0.95, 0.0), (k * 0.42, 1.08, 0.0)], [0.014, 0.012, 0.012, 0.012], "brass", 8, smooth=4)
    b.lathe(k * 0.42, 1.08, 0, [(0.012, 0), (0.045, 0.008), (0.05, 0.02), (0.03, 0.012), (0.001, 0.012)], "brass", 14)
    candle(b, k * 0.42, 1.09, 0, 0.13 if k > 0 else 0.18)

# Shelf of books ----------------------------------------------------------
b = prop("Tomes")
W, D = 1.24, 0.36
for i, y in enumerate((0.08, 0.52, 0.94, 1.36)):
    b.block(0, y, 0, W, 0.045, D, "oak" if i < 3 else "honey", bevel=0.01, seg=0.3)
for k in (-1, 1):
    b.block(k * W / 2, 0.71, 0, 0.055, 1.42, D + 0.03, "walnut", bevel=0.014, seg=0.4)
    b.lathe(k * W / 2, 1.42, 0.12, [(0.03, 0), (0.038, 0.02), (0.02, 0.05), (0.032, 0.075), (0.001, 0.1)], "honey", 12)
b.block(0, 0.72, -D / 2 + 0.01, W, 1.3, 0.02, "walnut", bevel=0.004, seg=0.4)
covers = ["hide", "maroon", "tan", "blue", "green", "wine"]
for row, y in enumerate((0.105, 0.545, 0.965)):
    x = -W / 2 + 0.05
    while x < W / 2 - 0.1:
        t, h = float(rng.uniform(0.032, 0.07)), float(rng.uniform(0.25, 0.35))
        if rng.random() < 0.13:
            n = int(rng.integers(2, 4))
            if x + 0.27 < W / 2 - 0.05:
                for i in range(n):
                    book(b, x + 0.13, y + i * 0.056, 0.02, 0.24, 0.054, 0.2, str(rng.choice(covers)), rng.uniform(-0.2, 0.2))
                x += 0.29
                continue
        cover = str(rng.choice(covers))
        z = rng.uniform(0.0, 0.03)
        b.block(x + t / 2, y + h / 2, z, t * 0.94, h, 0.22, cover, bevel=min(0.012, t * 0.3), tone=0.16)
        for q in (0.16, 0.82):
            b.block(x + t / 2, y + h * q, z + 0.004, t * 0.98, 0.012, 0.222, "gilt", bevel=0.003)
        x += t + 0.003
scroll(b, -0.36, 1.385, 0.02, 0.34, 0.026, 0.3)
scroll(b, -0.3, 1.385, 0.09, 0.3, 0.022, -0.1)
book(b, 0.0, 1.385, 0.0, 0.28, 0.06, 0.2, "maroon", 0.2)
b.lathe(0.0, 1.445, 0.0, [(0.001, 0), (0.05, 0), (0.055, 0.012), (0.03, 0.03), (0.02, 0.05), (0.04, 0.06)], "brass", 14)
b.ball(0.0, 1.565, 0.0, 0.075, "bottle", 18)
candlestick(b, 0.4, 1.385, 0.02, 0.13, 0.12)

# Totem -------------------------------------------------------------------
b = prop("Totem")
ring = lambda a, h: 1 + 0.02 * np.sin(a * 13 + h * 5) + 0.015 * np.sin(a * 5 - h * 17)
for i in range(9):
    a = tau * i / 9
    b.rock(0.34 * math.cos(a), 0.05, 0.34 * math.sin(a), 0.2, 0.15, 0.17, "rock", detail=3, cuts=5)
b.lathe(0, 0, 0, [(0.17, 0), (0.175, 0.4), (0.19, 0.46), (0.19, 0.9), (0.2, 0.96), (0.2, 1.44), (0.16, 1.5), (0.13, 1.62), (0.001, 1.66)], "beam", 22, twist=ring)
for y, paint in ((0.43, "paintred"), (0.93, "paintblue"), (1.47, "paintred")):
    b.lathe(0, y, 0, [(0.185, -0.03), (0.212, -0.02), (0.212, 0.02), (0.185, 0.03)], paint, 22, twist=ring)
# Three faces: a calm one, a laughing one and one that howls.
for y, mood, paint in ((0.2, 0, "paintblue"), (0.68, 1, "paintred"), (1.2, 2, "paintblue")):
    for k in (-1, 1):
        b.lathe(k * 0.075, y + 0.08, 0.165, [(0.044, 0), (0.046, 0.015), (0.03, 0.026), (0.026, 0.012), (0.001, 0.01)], "paintpale", 14, spin=turn(x=math.pi / 2, y=k * 0.35))
        b.ball(k * 0.076, y + 0.08, 0.182, 0.018, "ink", 9)
        b.tube([(k * 0.02, y + 0.115, 0.205), (k * 0.085, y + 0.145 + 0.012 * mood, 0.185), (k * 0.15, y + 0.12, 0.125)], [0.014, 0.02, 0.008], paint, 8, smooth=3)
    b.beam((0, y + 0.1, 0.185), (0, y - 0.01, 0.215), 0.05, 0.05, "beam", bevel=0.016)
    wide, tall = ((0.075, 0.018), (0.1, 0.035), (0.055, 0.055))[mood]
    b.tube([(wide * math.cos(t), y - 0.085 + tall * math.sin(t) + (0.03 * (math.cos(t) ** 2) if mood == 1 else 0), 0.182 - 0.25 * (wide * math.cos(t)) ** 2 * 6) for t in np.linspace(0, tau, 18)[:-1]], 0.012, "paintpale", 7, closed=True)
    b.lathe(0, y - 0.085, 0.176, [(wide * 0.86, 0), (0.001, 0.002)], "ink", 14, spin=turn(x=math.pi / 2), squash=max(0.4, tall / wide))
# Wings, feathers and bone charms.
for k in (-1, 1):
    for i in range(5):
        a = 0.5 - i * 0.24
        p = np.array([k * 0.17, 1.22 - i * 0.03, 0.0])
        q = p + (k * 0.44 * math.cos(a) * (1 - 0.09 * i), 0.44 * math.sin(a), 0.02 * i)
        b.beam(tuple(p), tuple(q), 0.075, 0.018, ("paintred", "paintpale", "paintblue")[i % 3], bevel=0.006, tone=0.14)
    for i in range(3):
        x = k * (0.2 + 0.06 * i)
        b.tube([(x, 0.93, 0.08), (x + k * 0.01, 0.8 - 0.05 * i, 0.1)], 0.004, "tan", 4)
        b.sheet(lambda u, v, x=x, i=i: (x + k * 0.01 + (u - 0.5) * 0.045 * np.sin(np.pi * (v * 0.9 + 0.1)), 0.8 - 0.05 * i - 0.16 * v, 0.1 + 0.01 * np.sin(u * 6)), 4, 6, ("cream", "wine", "blue")[i])
b.lathe(0.42, 0, 0.3, [(0.001, 0), (0.1, 0), (0.14, 0.03), (0.17, 0.1), (0.16, 0.105), (0.12, 0.05), (0.001, 0.045)], "paintpale", 18)
for i in range(9):
    a = rng.uniform(0, tau)
    b.ball(0.42 + 0.07 * math.cos(a), 0.085, 0.3 + 0.07 * math.sin(a), 0.028, ("wine", "green", "gilt")[i % 3], 7)
for x, z, h in ((-0.42, 0.26, 0.14), (-0.5, 0.12, 0.2), (-0.34, 0.36, 0.09)):
    candle(b, x, 0, z, h, 0.03)

# Archery target ----------------------------------------------------------
b = prop("Butt")
for k in (-1, 1):
    b.beam((k * 0.42, 0, 0.16), (k * 0.2, 1.62, -0.14), 0.07, 0.06, "oak", bevel=0.012, wear=0.003)
b.beam((0, 0, -0.62), (0, 1.5, -0.16), 0.06, 0.06, "walnut", bevel=0.012)
b.block(0, 0.42, 0.13, 0.86, 0.07, 0.06, "walnut", bevel=0.012)
with b.at(0, 1.02, 0.05, spin=turn(x=math.pi / 2 - 0.18)):
    b.lathe(0, 0, 0, [(0.001, -0.07), (0.45, -0.07), (0.48, -0.02), (0.47, 0.05), (0.44, 0.075), (0.001, 0.08)], "straw", 34, twist=lambda a, h: 1 + 0.012 * np.sin(a * 30))
    for i in range(20):
        a = tau * i / 20
        b.tube([(0.4 * math.cos(a), 0.078, 0.4 * math.sin(a)), (0.485 * math.cos(a + 0.05), 0.03, 0.485 * math.sin(a + 0.05)), (0.46 * math.cos(a + 0.1), -0.06, 0.46 * math.sin(a + 0.1))], 0.007, "tan", 5, smooth=2)
    for i, (r, c) in enumerate(((0.39, "cream"), (0.3, "blue"), (0.21, "red"), (0.11, "gilt"))):
        h = 0.083 + i * 0.0022
        b.sheet(lambda u, v, r=r, h=h: (r * v * np.cos(u * tau), h + 0.004 * np.sin(u * 25 + v * 9) * v * (1 - v), r * v * np.sin(u * tau)), 40, 3, c, (1.5, 0.4), lambda u, v: 1 - 0.18 * v)
    for x, z, a, c in ((0.03, 0.02, 0.1, "red"), (-0.05, -0.06, -0.12, "cream"), (0.14, 0.1, 0.2, "red"), (0.24, -0.16, 0.05, "cream")):
        with b.at(x, 0.05, z, spin=turn(z=a, x=a * 0.7)):
            b.tube([(0, 0, 0), (0, 0.56, 0)], 0.0075, "honey", 6)
            for i in range(3):
                t = tau * i / 3
                b.sheet(lambda u, v, t=t: ((0.008 + 0.034 * u) * math.cos(t), 0.42 + 0.13 * v + 0.03 * u, (0.008 + 0.034 * u) * math.sin(t)), 1, 1, c)

# Stash -------------------------------------------------------------------
b = prop("Stash")
b.block(0, 0.24, -0.06, 0.9, 0.44, 0.52, "beam", bevel=0.016, wear=0.004, seg=0.25)
for x in (-0.38, 0, 0.38):
    b.block(x, 0.25, -0.06, 0.055, 0.47, 0.545, "iron", bevel=0.008, seg=0.2)
# The lid leans open behind the chest.
with b.at(0, 0.47, -0.31, spin=turn(x=-1.15)):
    b.block(0, 0.03, 0.27, 0.9, 0.07, 0.52, "beam", bevel=0.02, wear=0.004, seg=0.25)
    for x in (-0.38, 0, 0.38):
        b.block(x, 0.035, 0.27, 0.055, 0.085, 0.54, "iron", bevel=0.008, seg=0.2)
b.block(0, 0.4, 0.21, 0.13, 0.15, 0.03, "brass", bevel=0.008)
b.block(0, 0.38, 0.227, 0.018, 0.045, 0.006, "ink", bevel=0.001)
curtain(b, -0.2, 0.475, 0.22, 0.34, 0.22, "wine", folds=3, trim=False, seed=2)
with b.at(-0.02, 0, 0):
    hoard(b, 0.14, 0.462, -0.04, 0.42, 0.3, 9, 10)
b.sheet(lambda u, v: (-0.38 + 0.36 * u, 0.475 + 0.02 * np.sin(u * 9) * np.cos(v * 7), -0.28 + 0.5 * v), 10, 10, "wine", (0.4, 0.5))
# A crate with a map held by a dagger, a bottle and a coil of rope.
with b.at(0.86, 0, 0.12, spin=turn(y=-0.3)):
    b.block(0, 0.3, 0, 0.52, 0.6, 0.5, "oak", bevel=0.012, wear=0.004, seg=0.25)
    for y in (0.06, 0.54):
        for z in (-0.255, 0.255):
            b.block(0, y, z, 0.54, 0.09, 0.02, "honey", bevel=0.006)
        for x in (-0.265, 0.265):
            b.block(x, y, 0, 0.02, 0.09, 0.5, "honey", bevel=0.006)
    b.sheet(lambda u, v: (-0.21 + 0.4 * u, 0.606 + 0.012 * (np.abs(u - 0.5) * 2) ** 4, -0.17 + 0.32 * v), 8, 4, "paper")
    b.tube([(-0.14, 0.612, 0.05), (-0.04, 0.612, -0.06), (0.05, 0.612, 0.0), (0.13, 0.612, -0.09)], 0.003, "red", 4, smooth=3)
    b.beam((0.02, 0.6, 0.02), (0.03, 0.76, 0.03), 0.032, 0.008, "steel", bevel=0.003)
    b.beam((-0.03, 0.765, 0.02), (0.09, 0.765, 0.04), 0.016, 0.016, "brass", bevel=0.004)
    b.tube([(0.03, 0.77, 0.03), (0.036, 0.87, 0.036)], [0.011, 0.013], "hide", 8)
    b.lathe(0.17, 0.6, -0.14, [(0.001, 0), (0.045, 0), (0.048, 0.1), (0.04, 0.13), (0.015, 0.17), (0.014, 0.21), (0.018, 0.215)], "bottle", 14)
    b.lathe(0.17, 0.81, -0.14, [(0.012, 0), (0.013, 0.02), (0.001, 0.021)], "sack", 8)
    candle(b, -0.18, 0.6, -0.14, 0.07, 0.026)
for i in range(4):
    r = 0.15 - 0.008 * (i % 2)
    b.tube([(-0.78 + r * math.cos(t), 0.022 + i * 0.036, 0.22 + r * math.sin(t)) for t in np.linspace(0, tau, 26)[:-1]], 0.02, "sack", 8, closed=True)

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
publish("halls_classes", builds)
