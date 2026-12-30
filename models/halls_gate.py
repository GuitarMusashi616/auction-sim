"""The portal: a ring of old stones above broken steps, among ruins under the moon.
The game draws the portal itself, a disk of radius 1.51 at (0, 2.195, -2.828)."""

from halls_kit import *
from halls_pieces import *

MATERIALS.update(
    {"rune": ("none", "7fdcf5", 0.4, 0, {"glow": 1.7, "shine": "38bff0"}), "ivy": ("leaves", "5c7348", 0.85, 0, {"side": 2, "cut": 1, "leafy": 1})})
MATERIALS["moss"] = ("grass", "566238", 1, 0)
b = Build("Gate")
Y, Z = 2.195, -3.06
# Ring: an outer course, an inner course set back, and a worn lip around the light.
b.arch(0, Y, Z - 0.1, 1.86, 0.5, 0.86, "stone", n=19, start=0, end=tau, bevel=0.045, wear=0.03, gap=0.014)
b.arch(0, Y, Z + 0.04, 1.53, 0.36, 0.8, "slate", n=24, start=0, end=tau, bevel=0.03, wear=0.012, gap=0.01)
b.hoop(0, Y, Z + 0.16, 1.495, [(0, 0), (0.05, 0.02), (0.05, 0.3), (0, 0.24)], "rock", 60, 0, tau)
# Strokes of a few old letters.
marks = [((0, 0.075), (0, -0.075)), ((0, 0.03), (0.055, 0.075)), ((0, -0.03), (-0.055, 0.015)), ((-0.05, -0.07), (0.05, -0.07)), ((0.055, -0.03), (0, 0.02))]
for i in range(12):
    a = tau * (i + 0.5) / 12
    with b.at(1.72 * math.cos(a), Y + 1.72 * math.sin(a), Z + 0.442, spin=turn(z=a - math.pi / 2)):
        b.lathe(0, 0, -0.012, [(0.12, 0), (0.12, 0.014), (0.105, 0.018), (0.1, 0.006), (0.001, 0.004)], "stone", 14, spin=turn(x=math.pi / 2))
        for j in (0, 1 + i % 4, 1 + (i * 3 + 1) % 4):
            (px, py), (qx, qy) = marks[j]
            b.beam((px, py, 0), (qx, qy, 0), 0.02, 0.01, "rune", bevel=0.003)
# Iron staples hold the oldest joints.
for a in (0.5, 1.15, 2.05, 2.72):
    with b.at(2.12 * math.cos(a), Y + 2.12 * math.sin(a), Z + 0.35, spin=turn(z=a)):
        b.block(0, 0, 0, 0.09, 0.5, 0.03, "iron", bevel=0.008)
        for s in (-1, 1):
            stud(b, 0, s * 0.18, 0.014, 0.028, "iron")

# Steps, worn hollow where people have walked.
for i in range(5):
    top = 0.68 - i * 0.136
    front = -2.42 + i * 0.36
    x = -2.75 - i * 0.14
    end = -x
    while x < end - 0.05:
        w = min(float(rng.uniform(0.7, 1.15)), end - x)
        if end - x - w < 0.3:
            w = end - x
        hollow = lambda p, x=x, w=w: p - np.stack([0 * p[:, 0], 0.045 * np.exp(-(((p[:, 0] + x + w / 2) / 0.9) ** 2)) * (p[:, 1] > 0), 0 * p[:, 0]], 1)
        b.block(x + w / 2, top / 2 - 0.03, front - 0.3, w - 0.012, top + 0.06, 0.66, "stone" if rng.random() < 0.7 else "rock", bevel=0.03, wear=0.014, seg=0.22, bend=hollow, tone=0.14)
        x += w
b.block(0, 0.32, -3.4, 5.6, 0.7, 1.6, "rock", bevel=0.05, seg=0.5)

# Flags of many sizes, lifted here and there, with earth and grass between them.
z = -1.0
b.block(0, -0.09, 0.5, 17, 0.1, 17, "soot", seg=1.4)
while z < 6.4:
    d = float(rng.uniform(0.72, 1.05))
    x = -7.4 + float(rng.uniform(0, 0.4))
    while x < 7.4:
        w = float(rng.uniform(0.7, 1.35))
        lift = 0.0 if abs(x) < 3 else float(rng.uniform(-0.02, 0.03))
        tip = turn(float(rng.normal(0, 0.004)), 0, float(rng.normal(0, 0.004)))
        if rng.random() < 0.96 or abs(x) < 4:
            b.block(x + w / 2, -0.06 + lift, z + d / 2, w - 0.03, 0.12, d - 0.03, str(rng.choice(["stone", "slate", "stone", "rock"])), bevel=0.022, wear=0.012, seg=0.45, spin=tip, tone=0.18, edge=0.08)
        if rng.random() < 0.3 and abs(x) > 1.2:
            b.grass(x, -0.01, z + float(rng.uniform(0, d)), float(rng.uniform(0.07, 0.17)), 6)
        x += w
    z += d
for k in (-1, 1):
    z = -5.5
    while z < -1.0:
        d = float(rng.uniform(0.7, 1.0))
        x = 3.3
        while x < 8.5:
            w = float(rng.uniform(0.7, 1.2))
            if rng.random() < 0.8:
                b.block(k * (x + w / 2), -0.07 + float(rng.uniform(-0.02, 0.03)), z + d / 2, w - 0.04, 0.12, d - 0.04, str(rng.choice(["stone", "slate", "rock"])), bevel=0.025, wear=0.016, seg=0.5, tone=0.2, spin=turn(float(rng.normal(0, 0.015)), 0, float(rng.normal(0, 0.015))))
            x += w
        z += d

# Ruined walls to either side: courses that break off in steps, with a pier and an
# empty window arch.
for k in (-1, 1):
    def broken(x, y):
        edge = 5.4 - 0.5 * abs(x - 2.4) + 0.5 * math.sin(x * 2.3 + k) + 0.35 * math.sin(x * 5.1)
        return y < edge

    y = 0.0
    while y < 6.2:
        h = float(rng.uniform(0.4, 0.56))
        x = 2.35
        while x < 7.4:
            w = float(rng.uniform(0.55, 1.05))
            mid = x + w / 2
            window = abs(mid - 4.75) < 0.72 and 1.35 < y + h / 2 < 3.6
            ring = math.hypot(mid, y + h / 2 - Y) < 2.42
            if broken(mid, y + h) and not window and not ring:
                b.block(k * mid, y + h / 2, -3.75 + float(rng.uniform(-0.03, 0.03)), w - 0.016, h - 0.016, 0.72, str(rng.choice(["stone", "rock", "stone", "slate"])), bevel=0.04, wear=0.028, seg=0.45, tone=0.2)
            x += w
        y += h
    b.arch(k * 4.75, 2.9, -3.7, 0.7, 0.32, 0.86, "stone", n=9, bevel=0.035, wear=0.02, gap=0.012)
    for s in (-1, 1):
        for i in range(4):
            b.block(k * 4.75 + s * 0.86, 1.52 + i * 0.4, -3.7, 0.34, 0.39, 0.86, "stone", bevel=0.03, wear=0.016)
    b.block(k * 4.75, 1.28, -3.6, 2.1, 0.16, 1.0, "slate", bevel=0.03, wear=0.014)
    # Pier in front, still carrying its capital on one side only.
    px, tall = k * 3.05, 4.5 if k < 0 else 3.1
    b.block(px, 0.26, -3.0, 0.98, 0.52, 0.98, "stone", bevel=0.05, wear=0.02)
    y = 0.52
    while y < tall:
        h = float(rng.uniform(0.44, 0.6))
        b.lathe(px + float(rng.uniform(-0.02, 0.02)), y, -3.0, [(0.33, 0), (0.355, 0.025), (0.355, h - 0.025), (0.33, h)], str(rng.choice(["stone", "rock"])), 18, twist=lambda a, q, s=float(rng.uniform(0, 6)): 1 + 0.022 * np.sin(a * 3 + s) + 0.03 * np.maximum(0, np.sin(a * 2 + s * 2)), tone=0.15)
        y += h
    if k < 0:
        b.lathe(px, y, -3.0, [(0.36, 0), (0.42, 0.03), (0.37, 0.07), (0.45, 0.22), (0.6, 0.34)], "stone", 18)
        b.block(px, y + 0.43, -3.0, 1.24, 0.18, 1.24, "stone", bevel=0.05, wear=0.03)
        b.block(px - 0.1, y + 0.72, -3.1, 1.0, 0.4, 0.9, "rock", bevel=0.05, wear=0.05, spin=turn(z=0.05))
    else:
        b.rock(px, y + 0.02, -3.0, 0.66, 0.4, 0.66, "stone", detail=5, cuts=9)
    # Braziers on squat plinths beside the steps.
    x, z = k * 2.95, -1.55
    b.block(x, 0.17, z, 0.82, 0.34, 0.82, "stone", bevel=0.04, wear=0.02)
    b.block(x, 0.4, z, 0.62, 0.14, 0.62, "slate", bevel=0.03, wear=0.01)
    with b.at(0, 0.46, 0):
        brazier(b, x, z, 0.8)
    lamp(x, 1.75, z + 0.1, "ff8a3e", 4.5, 5, live=True, flame=True)

# Fallen drums and rubble. Large pieces first, chips around them.
for x, z, spin in ((-4.6, -1.75, 0.5), (-5.75, -1.2, 1.2), (4.9, -1.9, -0.4)):
    way = np.array([math.cos(spin), 0, math.sin(spin)])
    c = np.array([x, 0.33, z])
    b.lathe(*c, [(0.001, -0.42), (0.33, -0.42), (0.37, -0.38), (0.37, 0.38), (0.33, 0.42), (0.001, 0.42)], "stone", 20, spin=np.array(Vector(way).to_track_quat("Y", "Z").to_matrix()))
for i in range(64):
    k = 1 if rng.random() < 0.5 else -1
    x = k * float(rng.uniform(3.4, 7.2))
    z = float(rng.uniform(-3.2, -1.7) + (abs(x) - 3.4) * 0.35)
    s = float(rng.uniform(0.1, 0.32) if i > 14 else rng.uniform(0.42, 0.8))
    if i % 3 == 0:
        b.block(x, s * 0.3, z, s * 1.2, s * 0.75, s * 0.8, "stone", bevel=s * 0.09, wear=s * 0.09, spin=turn(float(rng.normal(0, 0.25)), float(rng.uniform(0, 3)), float(rng.normal(0, 0.25))))
    else:
        b.rock(x, s * 0.25, z, s * 1.25, s * 0.85, s, "rock" if i % 2 else "stone", detail=5 if s > 0.4 else 3, cuts=8)
for i in range(150):
    k = 1 if rng.random() < 0.5 else -1
    x = k * float(rng.uniform(3.2, 7.4))
    b.grass(x, 0, float(rng.uniform(-3.2, 1.0)), float(rng.uniform(0.12, 0.3)), 6)
# Ivy climbs the taller pier and the wall beside it.
for i in range(150):
    t = float(rng.uniform(0, 1))
    if i % 3:
        a = float(rng.uniform(-0.6, 2.6))
        p = np.array([-3.05 + 0.38 * math.cos(a), 0.5 + 3.7 * t, -3.0 + 0.38 * math.sin(a)])
        way = np.array([math.cos(a), 0.15, math.sin(a)])
        if math.sin(t * 9 + a) < -0.2:
            continue
    else:
        x = float(rng.uniform(3.6, 6.9))
        p = np.array([x, 0.2 + 2.9 * t * abs(math.sin(x * 1.7)), -3.36])
        way = np.array([0.1, 0.2, 1.0])
    b.card(p, way / np.linalg.norm(way), 0.34, "ivy", p - way * 0.5, 0.6)

# Hills and dead trees behind the ruins.
for dist, high, seed in ((20, 3.4, 2.0), (34, 8.5, 5.0)):
    def ridge(u, v, dist=dist, high=high, seed=seed):
        x = (u - 0.5) * dist * 3.6
        lift = np.sin(v * math.pi) ** 0.8
        k = 0.55 + 0.3 * np.sin(x * 0.17 + seed) + 0.22 * np.sin(x * 0.41 + seed * 2) + 0.1 * np.sin(x * 1.1 + v * 5)
        return x, high * lift * k - 0.3, -dist + 9 * (0.5 - v)

    b.sheet(ridge, 44, 8, "soot" if dist > 30 else "moss", (1, 1))
    p, n, _, *more = b.parts[-1]
    uv = p[:, [0, 1]] * 0.12
    b.parts[-1] = (p, n, (uv - np.floor(uv.min(0))) / 16, *more)
b.sheet(lambda u, v: ((u - 0.5) * 60, -0.1 + 0 * u, -25 + 27 * v), 24, 12, "moss", (1, 1))
p, n, _, *more = b.parts[-1]
b.parts[-1] = (p, n, (p[:, [0, 2]] * 0.2 + 7) / 16, *more)


def bare(x, z, h):
    def branch(p, way, long, r, depth):
        q = p + way * long
        mid = (p + q) / 2 + rng.normal(0, 0.05, 3) * long
        b.tube([p, mid, q], [r, r * 0.8, r * 0.55], "bark", 6 if depth > 2 else 4, smooth=1)
        if depth:
            for _ in range(3 if depth > 1 else 2):
                turn_ = way + rng.normal(0, 0.55, 3) * (1, 0.5, 1)
                branch(q, turn_ / np.linalg.norm(turn_), long * float(rng.uniform(0.55, 0.78)), r * 0.52, depth - 1)

    branch(np.array([x, -0.2, z]), np.array([0.05, 1.0, 0]), h * 0.36, h * 0.036, 4)


for x, z, h in ((-7.6, -6.5, 6.5), (8.2, -7.4, 7.0), (-11.5, -11, 7.5), (12, -12, 7.5)):
    bare(x, z, h)

sun((-0.5, 0.78, 0.62), "b9ccff", 1.7, soft=0.05)
panel(0, Y, Z + 0.62, (0, -0.12, 1), 2.4, 2.4, "35c6ff", 95)
lamp(0, 2.2, -5.4, "38b8ff", 16, size=0.8)
lamp(0, 3.6, 5.0, "ffd9b0", 6, size=0.7)
complete("halls_gate", [b], eyes(2.186, 6.68), ("33467e", 0.5), 1.0)
