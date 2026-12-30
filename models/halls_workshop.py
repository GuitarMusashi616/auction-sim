"""The workshop: a timbered room around a stone hearth."""

from halls_kit import *
from halls_pieces import *

b = Build("Workshop")
BACK = -3.72
# Boards run toward the fire. Their ends fall at random.
x = -5.6
while x < 5.6:
    w = float(rng.uniform(0.24, 0.36))
    z = -3.7
    while z < 4.6:
        long = float(rng.uniform(1.5, 3.0))
        long = min(long, 4.7 - z)
        b.block(x + w / 2, -0.03, z + long / 2, w - 0.006, 0.06, long - 0.006, "oak" if rng.random() < 0.7 else "walnut", bevel=0.007, wear=0.002, seg=0.5, tone=0.2, edge=0.06)
        for e in (0.07, long - 0.07):
            b.block(x + w / 2, 0.0005, z + e, 0.014, 0.003, 0.014, "iron", bevel=0.001)
        z += long
    x += w

holes = [arch_hole(k * 2.62, 0.95, 2.45, 0.92) for k in (-1, 1)]
masonry(b, -5.5, 5.5, 0, 4.7, BACK, 0.36, ["stone", "stone", "warm", "slate"], [*holes, lambda a, c: (-0.8, 0.8) if a < 1.8 else None])
for k in (-1, 1):
    lancet(b, k * 2.62, 1.0, BACK + 0.06, 0.76, 1.5, "warm", "dusk")
# Hearth: heavy jambs, an arch of wedge stones, a slab and a beam for a mantel.
HZ = -3.12
for k in (-1, 1):
    y = 0
    for i, h in enumerate((0.3, 0.34, 0.3, 0.32)):
        b.block(k * 0.98, y + h / 2, HZ, 0.46 if i % 2 else 0.52, h - 0.01, 0.92, "warm", bevel=0.034, wear=0.014, seg=0.3)
        y += h
b.arch(0, 1.26, HZ, 0.75, 0.42, 0.9, "warm", n=11, key=0.07, bevel=0.03, wear=0.01, keystone="pale")
masonry(b, -1.22, 1.22, 1.26, 2.42, HZ - 0.06, 0.74, ["stone", "warm"], [arch_hole(0, 0, 1.26, 1.1)], wide=(0.3, 0.55))
masonry(b, -1.0, 1.0, 2.6, 5.2, HZ - 0.12, 0.7, ["stone", "stone", "slate"], wide=(0.45, 0.8))
b.block(0, 2.5, HZ + 0.1, 2.96, 0.19, 1.0, "beam", bevel=0.03, wear=0.014, seg=0.25)
for k in (-1, 1):
    b.block(k * 0.98, 2.33, HZ + 0.42, 0.18, 0.16, 0.3, "oak", bevel=0.03)
    b.block(k * 0.98, 2.2, HZ + 0.38, 0.15, 0.12, 0.2, "oak", bevel=0.03)
b.block(0, 1.0, HZ - 0.44, 1.7, 2.1, 0.1, "soot", seg=0.3)
b.hoop(0, 1.26, HZ - 0.42, 0.78, [(0, 0), (0.05, 0), (0.05, 0.82), (0, 0.82)][::-1], "soot", 16)
for k in (-1, 1):
    b.block(k * 0.765, 0.64, HZ - 0.04, 0.05, 1.28, 0.8, "soot", seg=0.3)
b.block(0, 0.05, HZ + 0.2, 1.5, 0.1, 1.2, "slate", bevel=0.02, seg=0.3)
for i in range(4):
    b.block(-1.05 + i * 0.7, 0.03, HZ + 0.78, 0.69, 0.08, 0.5, "slate", bevel=0.018, wear=0.008)
# Fire dogs, split logs and a bed of embers.
for k in (-1, 1):
    b.tube([(k * 0.42, 0.1, HZ + 0.38), (k * 0.42, 0.2, HZ + 0.32), (k * 0.42, 0.22, HZ - 0.3)], 0.017, "iron", 6)
    b.tube([(k * 0.42, 0.1, HZ + 0.36), (k * 0.42, 0.5, HZ + 0.34)], 0.018, "iron", 6)
    b.ball(k * 0.42, 0.53, HZ + 0.34, 0.036, "brass", 10)
for (p, q, r) in (((-0.55, 0.28, 0.12), (0.52, 0.3, 0.16), 0.085), ((-0.5, 0.28, -0.12), (0.55, 0.27, -0.08), 0.09), ((-0.42, 0.42, -0.02), (0.44, 0.45, 0.06), 0.075), ((-0.3, 0.5, 0.1), (0.35, 0.36, 0.22), 0.05)):
    p, q = np.array(p) + (0, 0, HZ), np.array(q) + (0, 0, HZ)
    b.tube([p, (p + q) / 2 + (0, 0.012, 0), q], [r, r * 1.04, r * 0.95], "beam", 9)
for i in range(34):
    b.rock(rng.uniform(-0.5, 0.5), 0.13, HZ + rng.uniform(-0.25, 0.3), 0.13, 0.08, 0.11, "ember" if i % 4 else "soot", detail=2, cuts=3)
for i in range(7):
    mark("fire", -0.42 + i * 0.14, 0.5 + 0.12 * math.sin(i * 2.4) ** 2 + (0.1 if 1 < i < 5 else 0), HZ + 0.12 - 0.2 * (i % 2), size=[2.6, 3.6, 4.4, 3.9, 4.6, 3.5, 2.6][i])
mark("halo", 0, 0.6, HZ + 0.5, size=3.0, color="ff6a20", power=0.2)

# On the mantel: candles, a clock, jugs. A shield and hammers above.
TOPM = 2.596
candelabra(b, -1.0, TOPM, HZ + 0.3, "brass", 1.0, 0.1)
candlestick(b, 1.13, TOPM, HZ + 0.34, 0.16, 0.13)
candlestick(b, 0.98, TOPM, HZ + 0.22, 0.24, 0.11)
b.lathe(0.55, TOPM, HZ + 0.25, [(0.001, 0), (0.07, 0), (0.105, 0.06), (0.11, 0.12), (0.07, 0.2), (0.055, 0.23), (0.07, 0.26), (0.06, 0.26), (0.04, 0.22)], "copper", 18)
b.tube([(0.65, TOPM + 0.09, HZ + 0.25), (0.72, TOPM + 0.15, HZ + 0.25), (0.62, TOPM + 0.23, HZ + 0.25)], 0.011, "copper", 6, smooth=4)
book(b, -0.52, TOPM, HZ + 0.25, 0.26, 0.05, 0.18, "maroon", 0.2)
book(b, -0.5, TOPM + 0.05, HZ + 0.25, 0.22, 0.045, 0.17, "hide", -0.1)
with b.at(0, 3.4, HZ + 0.27):
    b.lathe(0, 0, 0, [(0.44, 0), (0.45, 0.02), (0.41, 0.045), (0.36, 0.04), (0.2, 0.09), (0.001, 0.12)], "redwood", 32, spin=turn(x=math.pi / 2))
    b.hoop(0, 0, 0.015, 0.4, [(0, 0), (0.055, 0), (0.055, 0.035), (0, 0.045)], "steel", 36, 0, tau)
    emblem(b, 0, 0, 0.105, 0.24, "brass")
    for k in (-1, 1):
        with b.at(0, 0, -0.03, spin=turn(z=k * 0.78)):
            b.tube([(0, -0.72, 0), (0, 0.66, 0)], 0.022, "honey", 8)
            b.block(0, 0.68, 0, 0.3, 0.13, 0.12, "iron", bevel=0.02)

for k in (-1, 1):
    standard(b, k * 1.45, 3.62, HZ + 0.3, 0.72, 1.55, seed=k * 2.0)
    standard(b, k * 4.2, 3.5, -3.22, 1.05, 2.35, seed=k)
    # Lanterns on wrought brackets beside the chimney.
    b.tube([(k * 1.42, 3.25, HZ + 0.36), (k * 1.42, 3.3, HZ + 0.6), (k * 1.42, 3.12, HZ + 0.72)], 0.014, "iron", 6, smooth=3)
    lantern(b, k * 1.42, 2.72, HZ + 0.72, 0.42, 0.95, "iron")
    lamp(k * 1.42, 2.7, HZ + 0.95, "ffae62", 2.2, 4, live=True, flame=True)
barrel(b, -3.92, 0, -1.6, 0.41, 1.04, spin=0.3)
barrel(b, -3.52, 0, -0.62, 0.36, 0.86, spin=1.1)
barrel(b, 3.92, 0, -1.6, 0.41, 1.04, spin=0.7)
barrel(b, 3.52, 0, -0.62, 0.36, 0.86, spin=0.2)
# Firewood beside the hearth, sacks and a bellows on the other side.
for i in range(5):
    for j in range(5 - i):
        x, y = -1.72 - j * 0.17 - i * 0.085, 0.08 + i * 0.145
        b.tube([(x, y, HZ + 0.32), (x + rng.uniform(-0.01, 0.01), y, HZ - 0.2)], float(rng.uniform(0.07, 0.085)), "beam", 8, tone=0.2)
        b.lathe(x, y, HZ + 0.323, [(0.068, 0), (0.001, 0.003)], "honey", 8, spin=turn(x=math.pi / 2), tone=0.2)


def sack(x, z, r, h, lean=0.0):
    b.lathe(x, 0, z, [(0.001, 0), (r * 0.85, 0.0), (r, h * 0.12), (r * 1.04, h * 0.35), (r * 0.92, h * 0.62), (r * 0.62, h * 0.8), (r * 0.3, h * 0.87), (r * 0.34, h * 0.93), (r * 0.5, h), (r * 0.3, h * 0.96)], "sack", 30, spin=turn(z=lean), twist=lambda a, y: 1 + (0.03 + 0.1 * np.clip(y / h - 0.4, 0, 1)) * np.sin(a * 7 + y * 5) + 0.03 * np.sin(a * 13 - y * 9))
    b.tube([(x - math.sin(lean) * h * 0.86 + r * 0.33 * math.cos(t), h * 0.865, z + r * 0.33 * math.sin(t)) for t in np.linspace(0, tau, 13)], 0.012, "honey", 5, closed=True)


sack(1.85, HZ + 0.12, 0.27, 0.72, 0.05)
sack(2.35, HZ + 0.02, 0.24, 0.6, -0.08)
# Shelves of jars and tools on the side walls, seen when the camera turns.
for k in (-1, 1):
    for y in (1.72, 2.3):
        b.block(k * 4.94, y, -0.15, 0.34, 0.05, 1.9, "oak", bevel=0.012, wear=0.004)
        for z in (-0.9, 0.6):
            b.beam((k * 5.06, y - 0.26, z), (k * 4.84, y - 0.02, z), 0.04, 0.04, "iron", bevel=0.008)
        z = -0.95
        while z < 0.7:
            r = float(rng.uniform(0.055, 0.1))
            h = r * float(rng.uniform(1.6, 3))
            b.lathe(k * 4.92, y + 0.025, z + r, [(0.001, 0), (r * 0.8, 0), (r, h * 0.25), (r * 0.95, h * 0.7), (r * 0.6, h * 0.86), (r * 0.7, h), (0.001, h)], str(rng.choice(["warm", "copper", "hide", "green", "pale"])), 12)
            z += r * 2 + 0.05
rug(b, 0, 0.002, 0.1, 2.38)

lamp(0, 0.85, HZ + 0.62, "ff7a30", 7.5, 6.5, live=True, flame=True, size=0.3)
sun((-0.55, 0.85, 0.8), "ffdfba", 1.7)
lamp(0, 3.7, 1.0, "ffd2a0", 7, size=0.6)
lamp(-2.8, 3.2, 3.2, "ffcf9c", 5, size=0.5)
lamp(2.8, 3.2, 3.2, "ffcf9c", 5, size=0.5)
for k in (-1, 1):
    panel(k * 2.62, 2.2, BACK + 0.4, (-k * 0.2, -0.5, 1), 1.4, 1.9, "86b4ff", 34)
    mark("beam", k * 2.7, 3.2, BACK + 0.35, to=[k * 1.9, 0.1, -0.9], width=1.35, color="86b4ff", power=0.06, dust=40)

t = Build("WorkshopTop", roof=True)
# Timber frame along the sides and overhead.
for k in (-1, 1):
    with t.at(k * 5.2, 0, 0, spin=turn(y=-k * math.pi / 2)):
        masonry(t, -4, 4.6, 0, 1.1, -0.02, 0.24, ["stone", "warm", "slate"])
        for i in range(24):
            t.block(-3.9 + i * 0.365, 2.7, 0, 0.36, 3.2, 0.1, "walnut", bevel=0.008, seg=0.8, tone=0.16)
        t.block(0.3, 1.14, 0.08, 8.6, 0.12, 0.22, "beam", bevel=0.02, seg=0.6)
    for z in (-3.45, -1.3, 1.0, 3.3):
        t.block(k * 4.98, 2.1, z, 0.28, 4.2, 0.3, "beam", bevel=0.035, seg=0.4, wear=0.012)
        t.block(k * 4.98, 0.14, z, 0.42, 0.28, 0.44, "stone", bevel=0.04, wear=0.01)
        t.beam((k * 4.9, 3.0, z), (k * 3.7, 4.02, z), 0.2, 0.2, "beam", bevel=0.024, wear=0.008)
        for y in (3.05,):
            t.block(k * 4.98, y, z, 0.31, 0.09, 0.33, "iron", bevel=0.01)
            stud(t, k * 4.98 - k * 0.0, y, z + 0.165, 0.03, "iron")
for z in (-3.3, -1.3, 1.0, 3.3):
    t.block(0, 4.14, z, 10.4, 0.3, 0.3, "beam", bevel=0.035, seg=0.5, wear=0.012)
for i in range(-13, 14):
    t.block(i * 0.4, 4.36, 0.4, 0.394, 0.06, 8.4, "walnut", bevel=0.008, seg=1.0, tone=0.2)


# A high-backed guild chair, set out while there is room for it.
c = Build("Chair")
for k in (-1, 1):
    c.lathe(k * 0.3, 0, 0.27, [(0.04, 0), (0.045, 0.04), (0.03, 0.08), (0.042, 0.2), (0.034, 0.34), (0.044, 0.4), (0.044, 0.5)], "walnut", 12)
    c.block(k * 0.3, 0.8, -0.28, 0.075, 1.6, 0.075, "walnut", bevel=0.014, seg=0.4)
    c.ball(k * 0.3, 1.65, -0.28, 0.05, "brass", 12, tall=1.2)
    c.block(k * 0.3, 0.2, 0, 0.045, 0.05, 0.5, "walnut", bevel=0.01)
    c.tube([(k * 0.3, 0.5, 0.27), (k * 0.31, 0.72, 0.25), (k * 0.31, 0.77, 0.1), (k * 0.3, 0.76, -0.26)], [0.03, 0.028, 0.035, 0.03], "walnut", 8, smooth=3)
c.block(0, 0.5, 0, 0.68, 0.09, 0.64, "walnut", bevel=0.016, seg=0.3)
c.sheet(lambda u, v: (0.31 * (2 * u - 1), 0.545 + 0.075 * (np.clip(4 * u * (1 - u), 0, 1) * np.clip(4 * v * (1 - v), 0, 1)) ** 0.35, 0.29 * (2 * v - 1)), 10, 10, "maroon", (0.6, 0.6))
c.block(0, 1.12, -0.29, 0.54, 0.78, 0.04, "walnut", bevel=0.01, seg=0.3)
c.sheet(lambda u, v: (0.24 * (2 * u - 1), 0.78 + 0.68 * v, -0.27 + 0.06 * (np.clip(4 * u * (1 - u), 0, 1) * np.clip(4 * v * (1 - v), 0, 1)) ** 0.35), 8, 10, "maroon", (0.5, 0.7))
for u in np.linspace(-0.24, 0.24, 8):
    for y in (0.775, 1.47):
        c.ball(u, y, -0.262, 0.0115, "brass", 6)
for y in np.linspace(0.86, 1.39, 7):
    for k in (-1, 1):
        c.ball(k * 0.245, y, -0.262, 0.0115, "brass", 6)
c.block(0, 1.56, -0.28, 0.6, 0.11, 0.06, "walnut", bevel=0.02)
emblem(c, 0, 1.56, -0.25, 0.05, "brass", rays=8)

names = ["Workshop", "WorkshopTop"]
for x in (b, t, c):
    x.object()
for x in (b, t):
    x.cull(eyes(3.17, 6.243))
for x in (b, t):
    finish(x, light(x.obj, ("6a6a90", 0.05), beside=names))
c.obj.location = (2.43, 1.2, 0)
finish(c, light(c.obj, ("6a6a90", 0.05), 256, beside=names))
c.obj.location = (0, 0, 0)
publish("halls_workshop", [b, t, c])
