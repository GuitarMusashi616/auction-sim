"""First generation weapons, beasts and the camp cask. Replaced hall furnishings are
gone from here. Delete this once figures, creatures and battle no longer use it."""

import os

exec(open(os.path.join(os.path.dirname(__file__), "mesh.py")).read())
oak = "854323"
woods = ["834425", "914922", "784224", "95502c", "784122"]
for i in range(15):
    a = tau * i / 15
    box((0.36 * cos(a), 0.36 * sin(a), 0.5), (0.093, 0.166, 0.97), random.choice(woods), 0.008, a)
for z in (0.083, 0.246, 0.791, 0.94):
    band(0, 0, z, 0.42, 0.067, iron)
band(0, 0, 0.963, 0.33, 0.055, leather)
finish("Cask")
# Weapon grips at origin
for name in ["Hammer", "Gavel", "Staff", "Sword", "Bow", "Spanner", "Dagger", "Spoon"]:
    rod((0, 0, -0.19), (0, 0, 0.281), 0.033, leather)
    band(0, 0, -0.206, 0.046, 0.054, gold)
    band(0, 0, 0.185, 0.052, 0.035, bronze)
    if name in ("Hammer", "Gavel"):
        r = 0.115 if name == "Hammer" else 0.081
        rod((-r * 1.7, 0, 0.306), (r * 1.7, 0, 0.306), r, iron if name == "Hammer" else oak)
        for k in (-1, 1):
            rod((r * 1.22 * k, 0, 0.306), (r * 1.58 * k, 0, 0.306), r * 1.12, gold, 12)
    if name == "Staff":
        rod((0, 0, -0.872), (0, 0, 0.87), 0.028, oak)
        for k in (-1, 1):
            tube([(0, 0, 0.71, 0.041), (k * 0.14, 0, 0.863, 0.037), (k * 0.12, 0, 1.073, 0.001)], gold)
        oval((0, 0, 0.938), (0.072, 0.077, 0.136), "41beda")
    if name in ("Sword", "Dagger"):
        box((0, 0, 0.175), (0.358, 0.072, 0.056), gold)
        loft(
            0,
            0,
            [(0.19, 0.079, 0.03), (0.405, 0.069, 0.03), (0.626 if name == "Dagger" else 1.23, 0.002, 0.001)],
            steel,
            4,
            False,
        )
    if name == "Bow":
        tube([(0.26 * t * t, 0, t, 0.044 - 0.036 * abs(t)) for t in [i * 0.1 for i in range(-9, 10)]], oak)
        rod((0.21, 0, -0.9), (0.21, 0, 0.9), 0.005, cream)
    if name == "Spanner":
        for k in (-1, 1):
            tube([(0, 0, 0.211, 0.047), (k * 0.087, 0, 0.327, 0.029), (k * 0.071, 0, 0.41, 0.013)], steel)
    if name == "Spoon":
        oval((0, 0, 0.376), (0.08, 0.024, 0.132), oak)
    finish(name, 0.051)
# Non-humanoid dungeon opponents
for k in (-1, 1):
    for i in range(4):
        y = (i - 1.5) * 0.208
        tube(
            [
                (0, y, 0.54, 0.096),
                (k * 0.574, y * 1.6, 0.944, 0.063),
                (k * 0.994, y * 2.35, 0.54, 0.036),
                (k * 0.923, y * 2.64, 0, 0.006),
            ],
            "402739",
            8,
        )
    for i in range(3):
        oval((k * (0.047 + 0.074 * i), -0.634, 0.558 + 0.067 * (i % 2)), (0.039, 0.041, 0.041), "ff4730")
    tube(
        [
            (k * 0.111, -0.559, 0.426, 0.093),
            (k * 0.133, -0.684, 0.283, 0.053),
            (k * 0.067, -0.761, 0.215, 0.001),
        ],
        cream,
    )
oval((0, 0.334, 0.594), (0.492, 0.55, 0.525), "4a3041", 16)
oval((0, -0.23, 0.511), (0.35, 0.453, 0.31), "3e2d36", 16)
finish("Spider")
for k in (-1, 1):
    for y in (-0.443, 0.51):
        tube(
            [
                (k * 0.202, y, 0.719, 0.163),
                (k * 0.221, y + 0.089, 0.371, 0.077),
                (k * 0.211, y, 0.071, 0.058),
            ],
            "736863",
        )
        oval((k * 0.211, y - 0.043, 0.061), (0.084, 0.13, 0.07), "4c3f39")
    tube([(k * 0.154, -0.563, 1.18, 0.099), (k * 0.219, -0.481, 1.512, 0.005)], "938e84")
    oval((k * 0.102, -0.849, 1.136), (0.042, 0.034, 0.018), gold, 12, k * 0.31)
oval((0, 0, 0.687), (0.334, 0.78, 0.362), "6f696c", 16)
oval((0, -0.473, 0.871), (0.373, 0.404, 0.46), "867971")
oval((0, -0.621, 1.104), (0.247, 0.268, 0.227), "928a83", 16)
oval((0, -0.864, 0.981), (0.124, 0.226, 0.114), "b4a89a")
oval((0, -1.058, 1.011), (0.079, 0.063, 0.045), black)
tube([(0, 0.63, 0.79, 0.09), (0, 1.048, 0.527, 0.112), (0, 1.406, 0.456, 0.004)], "736863")
finish("Wolf")
result = publish("props")
