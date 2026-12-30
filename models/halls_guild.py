"""The professions hall: a vaulted nave with a rose window. The forge and arcane wings
are the same room under a different window, so its light is baked apart as accent."""

from halls_kit import *
from halls_pieces import *

b = Build("Guild")
BACK = -4.9
# Paving: dark and warm slabs, laid square.
for i in range(-7, 8):
    for j in range(-6, 8):
        if abs(i) == 7 and j > 5:
            continue
        b.block(i * 0.8, -0.05, j * 0.8 - 0.3, 0.792, 0.1, 0.792, "slate" if (i + j) % 2 else "stone", bevel=0.01, wear=0.004, seg=0.4, tone=0.16, edge=0.05)

# Rear wall with the rose between two lancets.
rose = round_hole(0, 2.86, 1.42)
sides = [arch_hole(k * 3.44, 0.98, 3.0, 0.95) for k in (-1, 1)]
masonry(b, -6.1, 6.1, 0, 6.0, BACK, 0.4, ["stone", "stone", "slate", "stone"], [rose, *sides])
for k in (-1, 1):
    lancet(b, k * 3.44, 1.02, BACK + 0.06, 0.78, 1.98, "warm")
b.rail(-6, 6, 0.0, BACK + 0.2, [(0.14, 0), (0.14, 0.2), (0.11, 0.24), (0.06, 0.26), (0.05, 0.32), (0, 0.34)], "warm")

# The rose. Tracery first: rim, spokes with round heads, an inner ring and an eye.
RY, RZ = 2.86, BACK + 0.12
b.arch(0, RY, RZ, 1.26, 0.26, 0.44, "warm", n=22, start=0, end=tau, bevel=0.022)
b.hoop(0, RY, RZ, 1.18, [(0, 0.06), (0.03, 0.14), (0.09, 0.16), (0.09, -0.1), (0, -0.06)], "pale", 48, 0, tau)
b.hoop(0, RY, RZ, 0.34, [(0, 0.05), (0.02, 0.1), (0.06, 0.1), (0.08, 0.05), (0.08, -0.06), (0, -0.06)], "pale", 32, 0, tau)
petals = 12
for i in range(petals):
    a = tau * (i + 0.5) / petals
    c, s = math.cos(a), math.sin(a)
    b.tube([(0.4 * c, RY + 0.4 * s, RZ + 0.04), (0.93 * c, RY + 0.93 * s, RZ + 0.04)], 0.032, "pale", 7)
    b.ball(0.93 * c, RY + 0.93 * s, RZ + 0.05, 0.05, "pale", 9)
    a = tau * i / petals
    m = np.array([math.cos(a), math.sin(a)])
    r = 0.93 * math.sin(math.pi / petals) - 0.012
    head = 0.93 * math.cos(math.pi / petals)
    b.hoop(m[0] * head, RY + m[1] * head, RZ + 0.03, r, [(0, 0.02), (0.016, 0.055), (0.045, 0.055), (0.05, -0.05), (0, -0.05)], "pale", 12, a - math.pi / 2, a + math.pi / 2)


def glass(points, material, shade=None):
    """A pane, fanned from its middle. Its number sets how bright the game draws it."""
    pts = np.array(points, float)
    mid = pts.mean(0)
    n = len(pts)
    shade = rng.uniform(0.05, 0.95) if shade is None else shade
    b.add([(*mid, RZ - 0.03)] + [(px, py, RZ - 0.03) for px, py in pts], [(0, 0, 1)] * (n + 1), [(shade, 1.0)] + [(shade, 0.0)] * n, [(0, 1 + i, 1 + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)], material)


def polar(r, a):
    return r * math.cos(a), RY + r * math.sin(a)


for i in range(petals):
    a, h = tau * i / petals, math.pi / petals
    for t0, t1, m in ((0.41, 0.66, "stained2"), (0.66, 0.92, "stained")):
        for s in (-1, 1):
            glass([polar(t0, a), polar(t0, a + s * h), polar(t1, a + s * h), polar(t1, a)], m if (i + (s > 0)) % 3 else "stained")
    glass([polar(0.92, a - h), polar(0.92, a + h), polar(1.05, a + h * 0.75), polar(1.13, a), polar(1.05, a - h * 0.75)], "stained3" if i % 2 else "stained")
    a += h
    glass([polar(0.99, a), polar(1.08, a - h * 0.42), polar(1.2, a - h * 0.7), polar(1.2, a + h * 0.7), polar(1.08, a + h * 0.42)], "stained2")
for i in range(8):
    a = tau * i / 8
    glass([polar(0.12, a), polar(0.35, a - 0.0), polar(0.35, a + tau / 16), polar(0.35, a + tau / 8), polar(0.12, a + tau / 8)], "stained" if i % 2 else "stained2")
glass([polar(0.12, tau * i / 12) for i in range(12)], "stained3", 0.9)


def column(x, z, r=0.27, h=3.12, half=False):
    b.block(x, 0.11, z, r * 3.5, 0.22, r * 3.5, "warm", bevel=0.03, wear=0.008)
    b.lathe(x, 0.22, z, [(r * 1.62, 0), (r * 1.68, 0.05), (r * 1.6, 0.1), (r * 1.35, 0.115), (r * 1.25, 0.15), (r * 1.32, 0.18), (r * 1.4, 0.215), (r * 1.3, 0.25), (r * 1.08, 0.26), (r, 0.31)], "warm", 24)
    y = 0.53
    while y < h - 0.62:
        step = min(0.62, h - 0.6 - y)
        b.lathe(x, y, z, [(r * 0.975, 0), (r, 0.012), (r, step - 0.012), (r * 0.975, step)], "stone", 24, tone=0.1)
        y += step
    b.lathe(x, h - 0.6, z, [(r, 0), (r * 1.14, 0.01), (r * 1.16, 0.035), (r * 1.02, 0.05), (r * 1.02, 0.08), (r * 1.1, 0.2), (r * 1.4, 0.34), (r * 1.58, 0.4)], "warm", 24)
    b.lathe(x, h - 0.62, z, [(r * 1.02, 0), (r * 1.1, 0.008), (r * 1.1, 0.03), (r * 1.02, 0.038)], "brass", 24)
    # Leaves fold out under the slab of the capital.
    for i in range(8):
        a = tau * i / 8
        with b.at(x, h - 0.53, z, spin=turn(y=-a)):
            b.tube([(r * 1.04, 0, 0), (r * 1.13, 0.13, 0), (r * 1.45, 0.28, 0), (r * 1.7, 0.31, 0), (r * 1.66, 0.25, 0)], [0.05, 0.075, 0.06, 0.035, 0.012], "pale", 6, smooth=2, flat=0.8)
    b.block(x, h - 0.15, z, r * 3.3, 0.1, r * 3.3, "warm", bevel=0.02)
    b.block(x, h - 0.05, z, r * 3.7, 0.1, r * 3.7, "pale", bevel=0.03)


for k in (-1, 1):
    for z in (-1.6, 1.1, 3.8):
        column(k * 3.75, z)
    for x in (1.68, 5.16):
        column(k * x, BACK + 0.42, 0.21)
    # Beam over the arcade, and the aisle behind it.
    for z in (-3.55, -0.25, 2.45):
        b.block(k * 3.75, 3.26, z + (0.15 if z < -3 else 0), 0.56, 0.28, 2.68, "warm", bevel=0.03, seg=0.45)
    for f, y, w in ((0.3, 3.4, 0.68), (0.0, 3.13, 0.6)):
        b.block(k * 3.75, y, -0.5, w, 0.06, 9.4, "pale", bevel=0.02, seg=0.6)

for k in (-1, 1):
    standard(b, k * 1.68, 2.62, BACK + 0.78, 0.92, 2.0, seed=k)
    standard(b, k * 3.75, 2.5, -1.2, 1.05, 2.15, seed=1.3 + k)
    lantern(b, k * 2.51, 3.12, -0.63, 1.7, 1.15, "iron")
    brazier(b, k * 2.8, -2.35, 0.95)
rug(b, 0, 0.002, 0.36, 2.72)

for k in (-1, 1):
    lamp(k * 2.51, 3.0, -0.55, "ffb469", 4.6, 6, live=True, flame=True)
    lamp(k * 2.8, 1.35, -2.2, "ff8a42", 4.2, 5, live=True, flame=True)
    panel(k * 3.44, 2.5, BACK + 0.35, (-k * 0.25, -0.35, 1), 1.4, 2.4, "9cc4ff", 46)
    mark("beam", k * 3.5, 3.5, BACK + 0.3, to=[k * 2.1, 0.2, -1.3], width=1.5, color="8fbcff", power=0.07, dust=45)
panel(0, RY, BACK + 0.4, (0, -0.15, 1), 2.2, 2.2, "ffffff", 60, live="accent")
sun((-0.5, 0.72, 0.9), "ffe3c4", 1.9)
lamp(0, 4.3, 0.6, "ffcf9c", 9, size=0.6)
lamp(0, 3.4, 4.6, "ffd6a8", 9, size=0.6)
for k in (-1, 1):
    lamp(k * 5.0, 2.7, 0.2, "ffb878", 3, size=0.3)

t = Build("GuildTop", roof=True)
# The outer walls stand in the way of the key light, so they count as roof.
for k in (-1, 1):
    with t.at(k * 6.0, 0, 0, spin=turn(y=-k * math.pi / 2)):
        masonry(t, -5.0, 5.0, 0, 3.3, 0, 0.3, ["stone", "slate", "stone"], wide=(0.7, 1.2))
        t.block(0, 0.55, 0.19, 10, 1.1, 0.06, "walnut", seg=0.6)
        for i in range(-6, 7):
            t.block(i * 0.8, 0.56, 0.24, 0.1, 1.1, 0.06, "oak", bevel=0.014)
        t.rail(-5, 5, 1.08, 0.22, [(0, 0), (0.06, 0.01), (0.08, 0.05), (0.08, 0.08), (0, 0.09)], "honey")
        # Shelves of books, a rack of tools and shields along the aisle.
        for s, x in ((0, -1.9 * k), (1, 1.0 * k)):
            for i in range(5):
                t.block(x, 0.12 + i * 0.5, 0.5, 1.5, 0.05, 0.36, "oak", bevel=0.01)
            for e in (-1, 1):
                t.block(x + e * 0.77, 1.12, 0.5, 0.07, 2.24, 0.4, "walnut", bevel=0.014)
            for i in range(4):
                u = x - 0.7
                while u < x + 0.62:
                    w, h = float(rng.uniform(0.045, 0.1)), float(rng.uniform(0.27, 0.41))
                    if rng.random() < 0.88:
                        t.block(u + w / 2, 0.145 + i * 0.5 + h / 2, 0.52, w * 0.94, h, 0.24, str(rng.choice(["hide", "maroon", "ink", "tan", "green", "blue"])), bevel=0.008, tone=0.2)
                    u += w

# Vault: courses of cut stone between three molded ribs.
SPAN, SPRING, RISE = 3.5, 3.43, 2.2
arc = lambda a, o=0.0: ((SPAN + o) * math.cos(a), SPRING + (RISE + o) * math.sin(a))
n = 16
for i in range(n):
    t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
    (x0, y0), (x1, y1) = arc(t0, 0.1), arc(t1, 0.1)
    z = -5.0 - (0.35 if i % 2 else 0)
    while z < 4.4:
        w = float(rng.uniform(0.75, 1.2))
        t.block((x0 + x1) / 2, (y0 + y1) / 2, z + w / 2, w - 0.01, math.hypot(x1 - x0, y1 - y0) - 0.006, 0.16, str(rng.choice(["slate", "stone", "stone"])), bevel=0.016, wear=0.006, spin=np.array([[0, x1 - x0, 0], [0, y1 - y0, 0], [1, 0, 0]], float) / [1, math.hypot(x1 - x0, y1 - y0), 1] @ np.eye(3) + np.outer([(y1 - y0), -(x1 - x0), 0], [0, 0, 1]) / math.hypot(x1 - x0, y1 - y0) * -1, seg=0.45)
        z += w
rib = [arc(a) for a in np.linspace(0, math.pi, 41)]
for z in (-4.6, -1.6, 1.1, 3.8):
    t.sweep(rib, z, [(-0.1, -0.2), (0.06, -0.19), (0.1, -0.12), (0.17, -0.09), (0.21, 0), (0.17, 0.09), (0.1, 0.12), (0.06, 0.19), (-0.1, 0.2)], "warm")
    for s in (-1, 1):
        t.sweep(rib, z, [(0.055, s * 0.196 - 0.012), (0.085, s * 0.196 - 0.012), (0.085, s * 0.196 + 0.012), (0.055, s * 0.196 + 0.012)][:: 1], "brass")
t.lathe(0, SPRING + RISE - 0.3, -1.6, [(0.001, 0), (0.12, 0.02), (0.2, 0.08), (0.22, 0.16), (0.2, 0.3)], "pale", 20)
t.lathe(0, SPRING + RISE - 0.3, 1.1, [(0.001, 0), (0.12, 0.02), (0.2, 0.08), (0.22, 0.16), (0.2, 0.3)], "pale", 20)

complete("halls_guild", [b, t], eyes(2.186, 7.48), ("5a6a9c", 0.05), 0.8)
