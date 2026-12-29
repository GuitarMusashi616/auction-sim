exec(open("mesh.py").read())
# Sunburst inlaid rug.
for z, r, c in [
    (0, 1.93, "391c24"),
    (0.005, 1.88, bronze),
    (0.01, 1.82, "692228"),
    (0.015, 1.647, gold),
    (0.019, 1.62, "541b26"),
    (0.021, 1.48, "822d26"),
    (0.024, 0.69, bronze),
    (0.03, 0.63, "692228"),
]:
    band(0, 0, z, r, 0.01, c, 48)
for i in range(24):
    t = tau * i / 24
    box((1.736 * cos(t), 1.736 * sin(t), 0.024), (0.118, 0.118, 0.009), gold, 0.002, t + pi / 4)
    pts = [
        (r * cos(t + a), r * sin(t + a), 0.033)
        for r, a in [(0.62, -0.09), (1.32 if i % 2 else 1.12, 0), (0.62, 0.09)]
    ]
    shape(pts, [(0, 1, 2)], bronze)
finish("Carpet", 0.014, 3)
# Wall lantern
rod((0, 0, 0.328), (0, 0, 1.712), 0.012, iron)
for k in range(6):
    t = tau * k / 6
    rod((0.126 * cos(t), 0.126 * sin(t), -0.191), (0.152 * cos(t), 0.152 * sin(t), 0.187), 0.012, bronze, 6)
loft(0, 0, [(-0.312, 0.016, 0.016), (-0.207, 0.15, 0.15), (-0.184, 0.15, 0.15)], bronze, 6, False)
loft(0, 0, [(0.18, 0.18, 0.18), (0.223, 0.184, 0.184), (0.331, 0.022, 0.022)], bronze, 6, False)
band(0, 0, 0, 0.119, 0.376, "ffcb68", 6)
finish("Lantern")
# Guild high backs and draped cloth
for k in (-1, 1):
    for y in (-0.27, 0.27):
        box((0.291 * k, y, 0.343), (0.08, 0.08, 0.67), leather)
    box((0.291 * k, 0.27, 1.067), (0.08, 0.08, 1.14), leather)
    oval((0.291 * k, 0.27, 1.683), (0.074, 0.074, 0.092), bronze)
box((0, 0, 0.674), (0.72, 0.68, 0.138), "712032")
box((0, 0.276, 1.124), (0.579, 0.092, 0.861), "712032")
for z in (0.824, 1.527):
    box((0, 0.23, z), (0.571, 0.081, 0.068), bronze)
finish("Chair")
for i in range(-13, 14):
    c = "486d6c" if abs(i) != 12 else gold
    box((i * 0.055, 0, 0.01), (0.058, 1.713, 0.024), c, 0.003)
    box(
        (i * 0.055, -0.861 + 0.013 * sin(i * 2), -0.232), (0.061, 0.034, 0.512 + 0.039 * sin(i * 2)), c, 0.004
    )
    rod((i * 0.055, -0.861, -0.446), (i * 0.055, -0.865, -0.533 + 0.029 * sin(i)), 0.008, bronze)
finish("Runner", 0.055, 4)
# A merchant's striped awning and banks of spice jars
for i in range(-8, 9):
    x = 0.407 * i
    c = "39766c" if i % 2 else "d0a172"
    box((x, 0, 0), (0.407, 1.112, 0.045), c, 0.007, 0.373, "X")
    box((x, -0.51, -0.298), (0.407, 0.047, 0.233), c, 0.005)
    rod((x, -0.489, -0.401), (x, -0.527, -0.401), 0.202, c, 16)
for k in (-1, 1):
    band(k * 3.37, -0.53, -1.393, 0.071, 3.15, leather)
finish("Canopy")
for i in range(6):
    a = i * tau / 6
    box((0.46 * cos(a), 0.46 * sin(a), 0.146), (0.047, 0.539, 0.32), leather, 0.009, a)
for j in range(30):
    a = j * 2.409
    r = 0.409 * sqrt(j / 30)
    x, y = r * cos(a), r * sin(a)
    oval(
        (x, y, 0.469 - 0.52 * r * r),
        (0.091, 0.097, 0.092),
        random.choice(["bf3124", "c6771c", "749637", "9a231c"]),
        10,
    )
    rod((x, y, 0.53 - 0.52 * r * r), (x + 0.021, y, 0.59 - 0.52 * r * r), 0.009, leather, 6)
finish("Fruit", 0.096, 3)
# Stone apron extending from the portal to meet the paving.
for k in (-1, 1):
    for i in range(4):
        x = (2.64 + i * 0.834) * k
        box((x, -1.527, -0.253), (0.833, 2.97, 0.597), "514e57", 0.073)
        for j in range(4):
            oval(
                (x + random.uniform(-0.3, 0.3), -2.249 + random.random(), 0.137),
                (0.293, 0.357, random.uniform(0.187, 0.48)),
                "645d68",
                8,
            )
finish("Rubble")
result = publish("decor")
