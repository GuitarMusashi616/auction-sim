"""The auction house: a paneled counting room behind a brass and oak teller screen."""

from halls_kit import *
from halls_pieces import *

b = Build("Auction")
TOP = 1.092
# Floor, laid front to back in broad boards.
for i in range(28):
    x = -5.1 + i * 0.378
    z = -3.4 + rng.uniform(0, 1.2)
    b.block(x, -0.03, (z - 4.0) / 2 - 0.0, 0.372, 0.06, abs(z + 4.0), "walnut", bevel=0.006, seg=0.6)
    b.block(x, -0.03, (z + 5.2) / 2, 0.372, 0.06, 5.2 - z - 0.006, "walnut", bevel=0.006, seg=0.6, tone=0.16)

# Rear wall: ashlar above, banks of strongboxes below, the vault in the middle.
row = 0
y = 0.0
while y < 4.2:
    h = float(rng.choice([0.34, 0.4, 0.46]))
    x = -5.4 + (row % 2) * 0.33
    while x < 5.4:
        w = float(rng.uniform(0.5, 0.86))
        if y > 2.6 or not 1.45 < abs(x + w / 2) < 4.0:
            b.block(x + w / 2, y + h / 2, -3.32, w - 0.012, h - 0.012, 0.3, "slate" if rng.random() < 0.4 else "stone", bevel=0.022, wear=0.012, seg=0.4)
        x += w
    y += h
    row += 1
b.block(0, 1.6, -3.5, 10.8, 5, 0.1, "soot", seg=2)
# Vault: stone jambs and arch around an iron-bound door.
for k in (-1, 1):
    y = 0
    for i, h in enumerate((0.36, 0.42, 0.38, 0.42, 0.38)):
        b.block(k * 1.29, y + h / 2, -3.0, 0.3 if i % 2 else 0.36, h - 0.008, 0.36, "warm", bevel=0.02, wear=0.008)
        y += h
    b.block(k * 1.3, 1.99, -2.96, 0.42, 0.08, 0.46, "pale", bevel=0.02)
b.arch(0, 1.96, -3.0, 1.13, 0.31, 0.36, "warm", n=15, key=0.09, keystone="pale")
b.hoop(0, 1.96, -2.99, 1.06, [(0, 0), (0.07, 0), (0.07, 0.1), (0.03, 0.12), (0, 0.06)], "iron", 28)
for i in range(9):
    x = -1.0 + 0.25 * i
    h = 1.96 + math.sqrt(max(0, 1.1**2 - min(abs(x) + 0.1, 1.09) ** 2))
    b.block(x, h / 2, -3.12, 0.246, h, 0.12, "oak", bevel=0.01, seg=0.4, tone=0.16)
for y, w in ((0.34, 1.05), (1.15, 1.05), (1.96, 1.05), (2.62, 0.82)):
    b.block(0, y, -3.03, w * 2, 0.13, 0.03, "iron", bevel=0.008, seg=0.3)
    for i in np.linspace(-w * 0.88, w * 0.88, 9):
        stud(b, i, y, -3.012, 0.022, "iron")
for a in np.linspace(0.12, math.pi - 0.12, 7):
    b.beam((0.3 * math.cos(a), 1.55 + 0.3 * math.sin(a), -3.0), (0.92 * math.cos(a), 1.75 + 0.9 * math.sin(a), -3.0), 0.05, 0.02, "iron", bevel=0.006)
# The lock wheel on its boss.
with b.at(0, 1.55, -2.98, spin=turn(x=math.pi / 2)):
    b.lathe(0, 0, 0, [(0.33, 0), (0.33, 0.03), (0.29, 0.05), (0.2, 0.055), (0.17, 0.09), (0.08, 0.1), (0.07, 0.2), (0.001, 0.21)], "steel", 28)
    b.tube([(0.24 * math.cos(t), 0.16, 0.24 * math.sin(t)) for t in np.linspace(0, tau, 33)], 0.02, "brass", 8, closed=True)
    for i in range(5):
        a = tau * i / 5 + 0.3
        b.tube([(0, 0.16, 0), (0.24 * math.cos(a), 0.16, 0.24 * math.sin(a)), (0.31 * math.cos(a), 0.16, 0.31 * math.sin(a))], [0.018, 0.015, 0.02], "brass", 7)
    for i in range(10):
        a = tau * i / 10
        b.ball(0.285 * math.cos(a), 0.045, 0.285 * math.sin(a), 0.016, "brass", 8)

# Strongboxes: framed drawers with a plate, a keyhole and a ring.
for k in (-1, 1):
    b.block(k * 2.87, 1.36, -2.98, 2.72, 2.76, 0.2, "walnut", seg=0.6)
    for i in range(6):
        b.block(k * (1.58 + 0.516 * i), 1.38, -2.8, 0.045, 2.74, 0.26, "walnut", bevel=0.01)
    for j in range(7):
        b.block(k * 2.87, 0.07 + 0.443 * j, -2.79, 2.66, 0.05, 0.27, "oak", bevel=0.012, seg=0.5)
    b.rail(k * 2.87 - 1.42, k * 2.87 + 1.42, 2.76, -2.74, [(-0.1, 0), (0.05, 0), (0.07, 0.03), (0.07, 0.06), (0.13, 0.11), (0.13, 0.14), (-0.2, 0.15)], "honey")
    for i in range(5):
        for j in range(6):
            x, y = k * (1.838 + 0.516 * i), 0.292 + 0.443 * j
            ajar = 0.0
            z = -2.74 + ajar
            wood = "redwood" if rng.random() < 0.3 else "oak"
            b.block(x, y, z, 0.452, 0.374, 0.09, wood, bevel=0.012, tone=0.2, grain=0)
            b.block(x, y, z + 0.05, 0.36, 0.28, 0.024, wood, bevel=0.011, tone=0.1, grain=0)
            b.lathe(x, y + 0.035, z + 0.06, [(0.046, 0), (0.044, 0.008), (0.03, 0.01), (0.001, 0.011)], "brass", 12, spin=turn(x=math.pi / 2))
            b.block(x, y + 0.03, z + 0.071, 0.01, 0.026, 0.004, "ink", bevel=0.001)
            b.tube([(x + 0.04 * math.sin(t), y - 0.055 - 0.034 * math.cos(t), z + 0.076) for t in np.linspace(-2.6, 2.6, 9)], 0.0065, "brass", 5)
            b.block(x, y + 0.115, z + 0.064, 0.1, 0.034, 0.006, "paper", bevel=0.001, tone=0.1)

# Side walls with ledger shelves, seen when the camera turns.
for k in (-1, 1):
    for i in range(18):
        b.block(k * 4.86, 1.7, -3.1 + i * 0.36, 0.08, 3.6, 0.354, "walnut", bevel=0.008, seg=0.7, tone=0.18)
    for y in (0.12, 1.02, 3.3):
        b.block(k * 4.79, y, 0, 0.1, 0.14, 6.6, "oak", bevel=0.02, seg=0.6)
    for y in (1.35, 1.78, 2.21, 2.64):
        b.block(k * 4.63, y, -1.3, 0.34, 0.045, 1.7, "oak", bevel=0.01)
        z = -2.08
        while z < -0.55:
            t = float(rng.uniform(0.045, 0.085))
            h = float(rng.uniform(0.24, 0.34))
            if rng.random() < 0.9:
                b.block(k * 4.63, y + 0.024 + h / 2, z + t / 2, 0.24, h, t * 0.95, str(rng.choice(["hide", "maroon", "ink", "tan", "hide"])), bevel=0.01, tone=0.25, spin=turn(x=float(rng.choice([0, 0, 0, 0.12]))))
            z += t
    for z in (-2.16, -0.44):
        b.block(k * 4.63, 1.98, z, 0.36, 1.45, 0.05, "oak", bevel=0.01)

# Ceiling: joists over boards.
for i in range(16):
    b.block(0, 3.62, -3.3 + i * 0.3, 9.8, 0.05, 0.294, "walnut", bevel=0.006, seg=0.8, tone=0.2)
for i in range(-5, 6):
    b.block(i * 0.88, 3.5, -1.3, 0.15, 0.2, 4.2, "beam", bevel=0.02, seg=0.5, wear=0.008)
b.block(0, 3.42, -1.55, 9.6, 0.24, 0.24, "beam", bevel=0.03, wear=0.01)

# Teller screen. Turned posts carry two arches and the cornice.
Z = 0.46
turned = [(0.075, 0), (0.09, 0.012), (0.09, 0.07), (0.07, 0.09), (0.058, 0.11), (0.07, 0.13), (0.052, 0.16), (0.05, 0.4), (0.062, 0.62), (0.052, 0.8), (0.066, 0.83), (0.066, 0.86), (0.05, 0.88)]
for k in (-1, 1):
    for x in (0.24, 1.96):
        b.lathe(k * x, TOP, Z, turned, "oak", 18)
        b.lathe(k * x, TOP + 0.88, Z, [(0.05, 0), (0.05, 0.13), (0.075, 0.15), (0.095, 0.2), (0.1, 0.24), (0.1, 0.27)], "oak", 18)
        for y in (0.055, 0.845, 1.03):
            b.lathe(k * x, TOP + y, Z, [(0.075, -0.014), (0.098 if y != 0.845 else 0.076, -0.01), (0.098 if y != 0.845 else 0.076, 0.01), (0.075, 0.014)], "brass", 18)
        b.block(k * x, 2.55, Z, 0.17, 0.92, 0.17, "oak", bevel=0.026)
    post(b, k * 3.13, Z, 2.0, 0.2, base=TOP - 0.02)
    b.hoop(k * 1.1, 2.2, Z, 0.735, [(0.0, -0.08), (0.02, -0.09), (0.095, -0.09), (0.1, -0.08), (0.1, 0.08), (0.095, 0.09), (0.02, 0.09), (0.0, 0.08)], "oak", 24)
    b.hoop(k * 1.1, 2.2, Z, 0.735, [(-0.012, -0.03), (0.004, -0.04), (0.004, 0.04), (-0.012, 0.03)], "brass", 24)
    b.hoop(k * 1.1, 2.2, Z, 0.835, [(0, -0.08), (0.03, -0.09), (0.03, 0.09), (0, 0.08)], "honey", 26)
    # Fretwork panels fill the corners over each arch.
    for s in (-1, 1):
        n = 9
        for i in range(n):
            x = 0.05 + (0.72 - 0.0) * (i + 0.5) / n
            low = math.sqrt(max(0, 0.865**2 - (0.79 - x + 0.03) ** 2))
            if low > 0.8:
                continue
            b.block(k * 1.1 + s * (0.79 - x + 0.03), (2.2 + low + 3.02) / 2, Z - 0.01, 0.083, 0.82 - low, 0.05, "walnut", bevel=0.003, tone=0.1)
    b.block(k * 1.1, 3.005, Z + 0.09, 0.09, 0.16, 0.05, "gold", bevel=0.016)
    # Brass grille: twisted bars, a middle rail and collars.
    for i in range(6):
        x = k * (2.125 + 0.148 * i)
        b.tube([(x, TOP + 0.02, Z), (x, 3.0, Z)], 0.0125, "brass", 6)
        b.tube([(x, 1.75 + 0.05 * j, Z) for j in range(9)], 0.021, "brass", 4, twist=16)
        for y in (1.72, 2.18):
            b.ball(x, y, Z, 0.024, "brass", 10)
        b.lathe(x, TOP, Z, [(0.028, 0), (0.028, 0.02), (0.014, 0.04)], "brass", 10)
    for y in (1.42, 2.55):
        b.block(k * 2.52, y, Z, 0.98, 0.032, 0.036, "brass", bevel=0.008)
    for i in range(5):
        x = k * (2.199 + 0.148 * i)
        b.tube([(x + 0.045 * math.sin(t), 2.62 + 0.045 * -math.cos(t) + 0.03, Z) for t in np.linspace(0, tau, 13)], 0.007, "brass", 5, closed=True)
b.block(0, 2.55, Z, 0.32, 0.92, 0.07, "walnut", bevel=0.012)
emblem(b, 0, 2.56, Z + 0.036, 0.13, "gold")
# Cornice with dentils, on a deep beam.
b.block(0, 3.1, Z, 7.1, 0.2, 0.3, "oak", bevel=0.02, seg=0.5)
b.rail(-3.55, 3.55, 3.02, Z + 0.15, [(-0.02, -0.03), (0.02, -0.03), (0.028, 0.0), (0.02, 0.02), (0.005, 0.025)], "brass", seg=0.4)
b.rail(-3.6, 3.6, 3.17, Z + 0.15, [(0, 0), (0.03, 0.005), (0.045, 0.04), (0.1, 0.08), (0.115, 0.1), (0.115, 0.135), (0.14, 0.15), (0.14, 0.19), (0, 0.2)], "honey", seg=0.4)
for i in range(-27, 28):
    b.block(i * 0.13, 3.13, Z + 0.165, 0.07, 0.055, 0.04, "honey", bevel=0.006, tone=0.05)
b.block(0, 3.46, -0.5, 7.2, 0.06, 2.4, "walnut", seg=0.6)
for k in (-1, 1):
    for i in range(6):
        b.block(k * (3.72 + i * 0.2), 2.3, Z, 0.19, 2.5, 0.07, "walnut", bevel=0.01, seg=0.6)
    for y in (TOP + 0.05, 2.1, 3.1):
        b.block(k * 4.2, y, Z + 0.03, 1.3, 0.1, 0.09, "oak", bevel=0.016)

# Counter: a thick top with a molded lip over framed panels.
for i in range(4):
    b.block(0, TOP - 0.035, 0.64 + i * 0.2, 9.4, 0.07, 0.198, "redwood", bevel=0.007, seg=0.3, tone=0.08, wear=0.002)
b.rail(-4.7, 4.7, TOP, 1.34, [(0, -0.002), (0.022, -0.012), (0.03, -0.035), (0.022, -0.06), (0.004, -0.072), (0.004, -0.085), (-0.03, -0.12), (-0.035, -0.15), (-0.06, -0.155)], "redwood", seg=0.3)
b.rail(-4.7, 4.7, 0.905, 1.285, [(-0.02, 0.014), (0.006, 0.013), (0.012, 0), (0.006, -0.013), (-0.02, -0.014)], "brass", seg=0.4)
b.block(0, 0.5, 1.2, 9.4, 0.82, 0.1, "walnut", bevel=0.004, seg=0.4)
b.block(0, 0.86, 1.25, 9.4, 0.08, 0.06, "oak", bevel=0.012, seg=0.4)
b.rail(-4.7, 4.7, 0, 1.25, [(0.11, 0), (0.11, 0.12), (0.095, 0.14), (0.07, 0.15), (0.06, 0.18), (0.01, 0.2)], "oak", seg=0.4)
for i in range(-5, 6):
    x = i * 0.86
    b.block(x, 0.52, 1.27, 0.13, 0.62, 0.07, "oak", bevel=0.016)
    # A carved bracket holds the overhang.
    for t, (h, f) in enumerate(((0.05, 0.13), (0.06, 0.105), (0.07, 0.075), (0.07, 0.045))):
        b.block(x, 0.86 - sum((0.05, 0.06, 0.07, 0.07)[:t]) - h / 2, 1.29 + f / 2, 0.1, h, f, "honey", bevel=0.018, tone=0.04)
    stud(b, x, 0.36, 1.306, 0.026, "brass")
    if i < 5:
        m = x + 0.43
        for y in (0.235, 0.795):
            b.block(m, y, 1.265, 0.74, 0.07, 0.05, "oak", bevel=0.012)
        b.block(m, 0.515, 1.25, 0.62, 0.42, 0.05, "redwood", bevel=0.024, tone=0.14, edge=0.35)
        for y in (0.4, 0.63):
            b.block(m, y, 1.276, 0.56, 0.01, 0.006, "walnut", bevel=0.002)
b.tube([(-4.6, 0.22, 1.5), (4.6, 0.22, 1.5)], 0.021, "brass", 8)
for i in range(-4, 5):
    b.tube([(i * 1.1, 0.12, 1.36), (i * 1.1, 0.16, 1.46), (i * 1.1, 0.22, 1.5)], 0.013, "brass", 6, smooth=2)
    b.ball(i * 1.1, 0.22, 1.5, 0.03, "brass", 10)

# On the counter. The balance stands in the middle, wealth to either side.
b.lathe(0, TOP, 1.0, [(0.001, 0), (0.17, 0), (0.175, 0.015), (0.16, 0.03), (0.12, 0.036), (0.1, 0.06), (0.04, 0.075), (0.022, 0.11), (0.035, 0.14), (0.018, 0.17), (0.016, 0.5), (0.032, 0.52), (0.02, 0.55), (0.018, 0.66), (0.036, 0.68), (0.012, 0.71), (0.022, 0.735), (0.001, 0.77)], "brass", 20)
yoke = [(-0.4, 0.62, 0), (-0.38, 0.645, 0), (-0.2, 0.635, 0), (0, 0.66, 0), (0.2, 0.635, 0), (0.38, 0.645, 0), (0.4, 0.62, 0)]
b.tube([(x, TOP + y, 1.0) for x, y, _ in yoke], [0.007, 0.011, 0.014, 0.022, 0.014, 0.011, 0.007], "brass", 8, smooth=3)
b.tube([(0, TOP + 0.66, 1.03), (0, TOP + 0.52, 1.03)], [0.007, 0.002], "steel", 5)
for k in (-1, 1):
    x, y = k * 0.395, TOP + 0.24 + k * 0.012
    for i in range(3):
        a = tau * i / 3 + 0.5
        b.tube([(x, TOP + 0.625, 1.0), (x + 0.115 * math.cos(a), y + 0.02, 1.0 + 0.115 * math.sin(a))], 0.0035, "brass", 4)
    b.lathe(x, y, 1.0, [(0.001, 0), (0.05, 0.003), (0.1, 0.014), (0.125, 0.03), (0.129, 0.03), (0.105, 0.01), (0.05, -0.002), (0.001, -0.004)], "brass", 18)
    if k < 0:
        hoard(b, x, y + 0.006, 1.0, 0.13, 0.13, 3, 2)
    else:
        for i, r in enumerate((0.03, 0.024)):
            b.lathe(x - 0.03 + i * 0.065, y + 0.006, 1.0, [(0.001, 0), (r, 0), (r * 1.05, r * 1.5), (r * 0.6, r * 1.7), (r * 0.5, r * 2), (r * 0.6, r * 2.2), (0.001, r * 2.3)], "steel", 12)
for k in (-1, 1):
    # Ingots, stacked crosswise.
    for i in range(3):
        for j in range(3 - i):
            ingot(b, k * (1.62 + j * 0.225 + i * 0.112), TOP + i * 0.056, 0.98, spin=float(rng.normal(0, 0.04)))
    ingot(b, k * 1.76, TOP, 1.17, spin=k * 0.35)
    hoard(b, k * 1.3, TOP, 1.1, 0.42, 0.2, 9, 9)
    candelabra(b, k * 2.72, TOP, 0.92, "brass", 1.15, k * 0.3)
# Ledgers, an open account book, ink and a bell.
b.block(-0.76, TOP + 0.022, 0.94, 0.37, 0.044, 0.25, "hide", spin=turn(y=0.24), bevel=0.006)
book(b, -0.765, TOP + 0.044, 0.94, 0.34, 0.052, 0.23, "maroon", 0.16)
book(b, -0.75, TOP + 0.096, 0.935, 0.3, 0.046, 0.21, "hide", 0.4)
with b.at(0.78, TOP, 1.04, spin=turn(x=0.0, y=-0.16)):
    b.block(0, 0.008, 0, 0.46, 0.016, 0.3, "maroon", bevel=0.005)
    for k in (-1, 1):
        b.sheet(lambda u, v, k=k: (k * u * 0.215, 0.018 + 0.034 * np.sin(np.clip(u * 1.1, 0, 1) * math.pi) ** 0.7 * (1 - 0.35 * u), (v - 0.5) * 0.27), 8, 2, "paper", (1, 1), lambda u, v: 0.72 + 0.4 * np.clip(u * 5, 0, 1), flip=k > 0)
        for i in range(5):
            b.block(k * 0.11, 0.0515, -0.09 + i * 0.04, 0.13 * rng.uniform(0.6, 1), 0.0012, 0.004, "ink", bevel=0.0001, spin=turn(z=-k * 0.09))
b.lathe(1.09, TOP, 0.86, [(0.001, 0), (0.04, 0), (0.045, 0.02), (0.035, 0.045), (0.018, 0.052), (0.02, 0.064), (0.012, 0.062), (0.001, 0.05)], "ink", 14)
b.tube([(1.09, TOP + 0.05, 0.86), (1.13, TOP + 0.17, 0.85), (1.2, TOP + 0.3, 0.83)], [0.003, 0.003, 0.001], "wax", 5, smooth=3)
for s in (-1, 1):
    b.sheet(lambda u, v, s=s: (1.115 + 0.085 * u + s * 0.032 * v * np.sin(np.pi * np.clip(u * 0.9 + 0.1, 0, 1)) ** 0.6, TOP + 0.13 + 0.17 * u - s * 0.012 * v, 0.852 - 0.02 * u + 0.012 * v), 8, 2, "cream", (0.1, 0.1))
b.lathe(0.42, TOP, 1.2, [(0.001, 0), (0.065, 0), (0.068, 0.012), (0.05, 0.016), (0.056, 0.024), (0.05, 0.05), (0.03, 0.064), (0.01, 0.068), (0.01, 0.082), (0.001, 0.085)], "brass", 18)
scroll(b, -1.02, TOP, 1.16, 0.24, 0.018, 0.5)
scroll(b, -0.98, TOP, 1.21, 0.2, 0.015, 0.3)

# Lamps hang behind the grilles, so that the strongboxes glow through the bars.
for k in (-1, 1):
    lantern(b, k * 3.12, 2.45, -1.2, 1.0, 1.05, "brass")
    lamp(k * 3.1, 2.4, -1.1, "ffb878", 2.6, 6, live=True, flame=True)
    lamp(k * 2.72, 1.75, 1.05, "ffb070", 0.8, 3.2, live=True, flame=True)
sun((-0.55, 0.75, 0.85), "ffdfb8", 1.5)
lamp(0, 2.7, -1.5, "ffcf9c", 2.6, 4.5, live=True)
# Baked only: the hall behind the customer, and lamps out of sight.
lamp(0, 3.0, 2.8, "ffdfba", 5, size=0.5)
lamp(-3.0, 2.8, 2.6, "ffd2a0", 3.4, size=0.4)
lamp(3.0, 2.8, 2.6, "ffd2a0", 3.4, size=0.4)
panel(0, 3.3, 3.6, (0, -0.5, -1), 6, 1.5, "ffe3c4", 17)

b.object()
b.cull(eyes(1.704, 5.94))
finish(b, light(b.obj, ("5a6a8c", 0.03)))
publish("halls_auction", [b])
