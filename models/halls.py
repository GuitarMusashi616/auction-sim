"""Modular architecture and furnishings for the seven rooms."""

exec(open("mesh.py").read())
oak = "834425"
walnut = "512d21"
honey = "a26335"
woods = [oak, "914922", "784224", "95502c", "784122"]
stones = ["75717a", "676271", "867b79", "7d7477", "646069", "79747b"]
pick = random.choice


def arch(x, y, z, r, w, d, material):
    for i in range(17):
        t = (i + 0.5) * pi / 17
        key = i == 8
        box(
            (x + r * cos(t), y, z + r * sin(t)),
            (w * (1.3 if key else 1), d + key * 0.07, (r - w * 0.32) * pi / 17),
            pick(stones) if not material else material,
            0.02,
            -t,
            "Y",
        )


def beam(x, z, a, h, y, w, d, c):
    box(
        ((x + a) / 2, y, (z + h) / 2),
        (w, d, math.hypot(a - x, h - z)),
        c,
        0.017,
        math.atan2(a - x, h - z),
        "Y",
    )


def plank(p, size):
    box(p, size, pick(woods), 0.013)


def post(x, y):
    box((x, y, 2.7), (0.32, 0.38, 5.4), walnut, 0.031)
    for z, w, h in [
        (0.38, 0.52, 0.76),
        (0.8, 0.56, 0.13),
        (0.94, 0.4, 0.17),
        (2.89, 0.4, 0.15),
        (3.12, 0.53, 0.33),
        (3.37, 0.62, 0.17),
    ]:
        box((x, y, z), (w, w, h), pick(stones) if z < 1 else oak, 0.025)
    for z in (1.11, 2.78, 3.29):
        box((x, y, z), (0.39, 0.44, 0.087), iron)
        for k in (-1, 1):
            oval((x + k * 0.104, y - 0.223, z), (0.024, 0.018, 0.024), bronze, 8)


def wall():
    for i in range(25):
        plank((0, -4.7 + 0.354 * i, -0.08), (11, 0.352, 0.16))
    for i in range(13):
        for j in range(-6, 7):
            box(
                (j * 0.934 + (i % 2) * 0.467, 4.09, i * 0.428 + 0.21),
                (0.931, 0.34, 0.426),
                pick(stones),
                0.029,
            )
    for k in (-1, 1):
        for i in range(26):
            plank((k * 5.24, -5 + i * 0.366, 2.6), (0.16, 0.365, 5.2))
        for i in range(3):
            box((k * 5.06, -0.4, 1.35 * i + 0.26), (0.22, 9, 0.21), walnut)
        for y in (-3, -0.5, 1.6, 3.58):
            post(k * 4.92, y)
            beam(k * 4.82, 2.62, k * 3.6, 4.12, y, 0.25, 0.29, oak)
        for x in (1.34, 3.95):
            post(x * k, 3.52)
            for u in (-1, 1):
                beam(x * k, 2.82, x * k + 0.99 * u, 3.99, 3.6, 0.19, 0.2, oak)
        for z in (0.38, 1.27, 3.97):
            box((0, 3.67, z), (10.5, 0.22, 0.18), walnut)
    for y in (-3, -0.5, 1.6, 3.58):
        box((0, y, 4.11), (10, 0.32, 0.36), walnut)
    box((0, 0, 5.14), (11, 10, 0.16), walnut)


wall()
finish("GreatHall", 0.46)
# Tall windows, leaded panes and a stone surround.
arch(0, 0, 2.76, 0.89, 0.236, 0.295, None)
for k in (-1, 1):
    for i in range(5):
        box((k * 0.89, 0, 1.08 + 0.37 * i), (0.234, 0.295, 0.364), pick(stones))
    box((k * 0.856, 0, 2.72), (0.367, 0.36, 0.17), honey)
    box((k * 0.376, -0.053, 2.045), (0.053, 0.138, 2.71), walnut)
for z in (0.89, 1.05, 2.61):
    box((0, 0, z), (2.06, 0.37, 0.126), bronze)
for k in (-1, 1):
    for i in range(12):
        start = 0.98 + i * 0.28
        end = min(3.55, start + 1.42)
        if end > start:
            rod((-0.75 * k, -0.03, start), ((-0.75 + end - start) * k, -0.03, end), 0.014, iron, 6)
        if i < 5:
            rod(((0.74 - i * 0.28) * k, -0.03, 0.98), (0.74 * k, -0.03, 0.99 + i * 0.28), 0.014, iron, 6)
finish("Lancet")
box((0, 0.088, 1.864), (1.57, 0.04, 1.735), "82c0cc")
rod((0, 0.06, 2.72), (0, 0.08, 2.72), 0.817, "a0ced8", 28)
finish("Glass")
# Merchant's counter and its brass inlay.
for i in range(6):
    plank((0, -0.445 + 0.178 * i, 1.028), (8, 0.176, 0.123))
for i in range(-15, 16):
    plank((i * 0.255, 0, 0.484), (0.254, 0.82, 0.972))
for z, c, h in [
    (0.13, walnut, 0.24),
    (0.298, bronze, 0.037),
    (0.846, walnut, 0.164),
    (0.949, gold, 0.023),
    (1.024, oak, 0.129),
]:
    box((0, -0.508, z), (8, 0.121, h), c)
for i in range(-5, 6):
    box((i * 0.74, -0.48, 0.552), (0.14, 0.154, 0.72), walnut)
    for k in (-1, 1):
        beam(i * 0.74, 0.583, i * 0.74 + 0.197 * k, 0.857, -0.536, 0.077, 0.074, honey)
    oval((i * 0.74, -0.579, 0.576), (0.053, 0.026, 0.053), gold, 10)
finish("Counter", 0.19)
# Tapestry, with woven trim and a raised heraldic sun.
for i in range(-10, 11):
    x = i * 0.064
    z = 1.52 + abs(x) * 0.69
    box(
        (x, 0.036 * cos(i * 1.05), (z + 3.96) / 2),
        (0.071, 0.081, 3.96 - z),
        "98252b" if abs(i) != 9 else gold,
        0.005,
    )
rod((-0.82, -0.02, 3.95), (0.82, -0.02, 3.95), 0.048, bronze)
for k in (-1, 1):
    beam(0, 1.61, 0.66 * k, 2.07, -0.067, 0.047, 0.047, gold)
    oval((k * 0.86, -0.02, 3.95), (0.084, 0.084, 0.088), gold)
    for i in range(4):
        beam(k * (0.22 + i * 0.063), 2.33 + i * 0.115, k * 0.37, 2.64 + i * 0.111, -0.104, 0.033, 0.038, gold)
for i in range(12):
    a = i * pi / 6
    beam(
        0.186 * sin(a),
        2.95 + 0.186 * cos(a),
        0.347 * sin(a),
        2.95 + 0.347 * cos(a),
        -0.105,
        0.036,
        0.047,
        gold,
    )
rod((0, -0.145, 2.95), (0, -0.083, 2.95), 0.155, gold, 20)
beam(0, 2.39, 0, 2.91, -0.132, 0.055, 0.066, gold)
finish("Standard")
# Full shelves with leather-bound books
for x in (-1, 1):
    box((x, 0, 1.4), (0.133, 0.54, 2.8), walnut)
for i in range(6):
    z = 0.14 + i * 0.515
    box((0, 0, z), (2.16, 0.565, 0.094), oak)
    if i == 5:
        break
    x = -0.925
    while x < 0.8:
        w = random.uniform(0.062, 0.147)
        h = random.uniform(0.29, 0.416)
        box(
            (x + w / 2, 0, z + 0.05 + h / 2),
            (w, 0.433, h),
            pick(["6e3020", "934429", "275056", "73282f", "353343", "584629"]),
            0.009,
        )
        for f in (0.23, 0.84):
            box((x + w / 2, -0.22, z + 0.05 + f * h), (w * 0.94, 0.014, 0.015), bronze, 0.003)
        x += w + 0.005
finish("Library", 0.14, 4)
for i in range(15):
    a = tau * i / 15
    box((0.36 * cos(a), 0.36 * sin(a), 0.5), (0.093, 0.166, 0.97), pick(woods), 0.008, a)
for z in (0.083, 0.246, 0.791, 0.94):
    band(0, 0, z, 0.42, 0.067, iron)
band(0, 0, 0.963, 0.33, 0.055, walnut)
finish("Cask")
for i in range(5):
    for k in (-1, 1):
        box((k * 0.928, 0, 0.156 + i * 0.31), (0.419, 0.77, 0.31), pick(stones), 0.04)
arch(0, 0, 1.246, 0.92, 0.41, 0.74, None)
for i in range(8):
    for j in (-1, 0, 1):
        box((j * 0.607, 0.226, 2.27 + i * 0.35), (0.603, 0.55, 0.346), pick(stones), 0.024)
box((0, 0.32, 1), (1.63, 0.24, 2.24), "271f21")
box((0, 0, 2.316), (2.79, 1.03, 0.235), walnut)
for i in range(6):
    rod((-0.76, -0.25, 0.117 + i * 0.067), (0.76, -0.13, 0.168 + i * 0.038), 0.112, "362321")
finish("Hearth")
# Long table, seats and supplies
for i in range(7):
    plank((0, -0.72 + i * 0.24, 0.912), (3.61, 0.238, 0.136))
for x in (-1.51, 1.51):
    for y in (-0.63, 0.63):
        box((x, y, 0.42), (0.19, 0.19, 0.86), oak)
        box((x, y, 0.12), (0.267, 0.267, 0.123), iron)
finish("Table")
for i in range(4):
    box((0, 0, 0.044 + i * 0.084), (0.53, 0.375, 0.067), cream)
    box((0, 0, 0.079 + i * 0.084), (0.546, 0.396, 0.022), pick([leather, "405373", "70362a"]))
finish("Books")
for i in range(11):
    x = random.uniform(-0.27, 0.27)
    y = random.uniform(-0.13, 0.13)
    for j in range(random.randint(1, 10)):
        band(x, y, 0.009 + j * 0.017, 0.052, 0.016, pick([gold, "ffca59", "d38923"]), 12)
finish("Crowns", 0.037, 3)
for i in range(3):
    p = (i * 0.164 - 0.164, 0)
    band(*p, 0.031, 0.089, 0.062, bronze)
    band(*p, 0.118, 0.021, 0.19, iron)
    band(*p, 0.205, 0.061, 0.057, gold)
    band(*p, 0.264 + 0.031 * i, 0.04, 0.13 + 0.062 * i, cream)
finish("Candles")
for k in (-1, 1):
    for i in range(5):
        x = k * (1.62 + i * 0.701)
        box((x, 0, 1.91), (0.7, 1.93, 3.84), pick(stones), 0.079)
        box((x, -0.26, 4.52 + random.random()), (0.666, 1.65, 3.34), pick(stones), 0.096, k * 0.15, "Y")
    post(k * 1.92, -1.3)
for i in range(30):
    a = tau * i / 30
    box((1.69 * cos(a), -1.1, 2.015 + 1.69 * sin(a)), (0.51, 0.61, 0.313), pick(stones), 0.041, -a, "Y")
    box(
        (1.69 * cos(a), -1.428, 2.015 + 1.69 * sin(a)),
        (0.118, 0.041, 0.118),
        "71c8e3",
        0.012,
        -a + 0.785,
        "Y",
    )
for i in range(4):
    box((0, -1.568 - i * 0.371, 0.145 - i * 0.092), (5.19, 0.664, 0.195), pick(stones))
for i in range(8):
    for j in range(-6, 7):
        box((j * 0.931, -2.821 - i * 0.894, -0.269), (0.93, 0.892, 0.172), pick(stones), 0.029)
finish("Gate", 0.45)
result = publish("halls")
