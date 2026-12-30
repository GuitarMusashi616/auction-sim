"""Who the people are: proportions, faces and skin of the heroes and the shopkeepers.

Faces are sculpted with a few soft brushes on the CC0 head. Their places are given on
the male head in meters, and the same brush works on every blend of the two sexes."""

from people_rig import *

EYE = (0.033, -0.128, 1.574)


def push(at, reach, move):
    return ("push", at, reach, move)


def swell(at, reach, size):
    return ("swell", at, reach, size)


def ears(move, bend=1.6, thin=1.0, size=1.0):
    return ("ears", move, bend, thin, size)


def crease(points, width, depth):
    """A wrinkle along a line. A negative depth makes a ridge."""
    return ("crease", points, width, depth)


def sculpt(co, rest, normal, brushes):
    """Applies brushes. Rest is the male body, which places them."""
    out = co.copy()
    for kind, *args in brushes:
        if kind == "ears":
            move, bend, thin, size = args
            x, y, z = rest.T
            on = smoothstep(0.0795, 0.0835, np.abs(x)) * smoothstep(-0.06, -0.05, y) * (y < 0.02) * (z > 1.52) * (z < 1.592)
            rise = np.clip((z - 1.532) / 0.048, 0, 1.1) ** bend
            root = np.array([0.079, -0.03, 1.55])
            side = np.sign(x)[:, None]
            flat = out * np.c_[side, np.ones((len(out), 2))]
            flat = flat + on[:, None] * ((flat - root) * (size - 1))
            flat = flat + (on * rise)[:, None] * np.array(move)
            flat[:, 1] += on * rise * (thin - 1) * (rest[:, 1] + 0.03)
            out = flat * np.c_[side, np.ones((len(out), 2))]
            continue
        if kind == "crease":
            points, width, depth = args
            line = np.array(points, dtype=float)
            for s in (1, -1):
                p = line * (s, 1, 1)
                far = np.full(len(rest), 9.0)
                fade = np.zeros(len(rest))
                for i, (a, b) in enumerate(zip(p[:-1], p[1:])):
                    t = np.clip(((rest - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
                    d = np.linalg.norm(rest - a - t[:, None] * (b - a), axis=1)
                    k = d < far
                    far[k] = d[k]
                    u = (i + t[k]) / (len(p) - 1)
                    fade[k] = np.sin(np.pi * np.clip(0.12 + 0.76 * u, 0, 1))
                out -= normal * (depth * fade * np.exp(-((far / width) ** 2)))[:, None]
                if np.abs(line[:, 0]).max() < 1e-6:
                    break
            continue
        at, reach, value = args
        for s in (1, -1) if at[0] else (1,):
            c = np.array(at) * (s, 1, 1)
            t = np.linalg.norm((rest - c) / np.array(reach if np.ndim(reach) else (reach,) * 3), axis=1)
            w = np.where(t < 1, (1 - np.minimum(t, 1) ** 2) ** 2, 0)[:, None]
            if kind == "push":
                out += w * np.array(value) * (s, 1, 1)
            else:
                size = np.array(value if np.ndim(value) else (value,) * 3)
                out += w * (rest - c) * (size - 1)
    return out


# Common brushes.
def eyes(size, lift=0.0, tilt=0.0):
    return [
        swell(EYE, 0.034, size),
        push((0.05, -0.115, 1.574), 0.022, (0, 0, tilt)),
        push(EYE, 0.03, (0, 0, lift)),
    ]


def brow(out, down=0.0, inner=0.0):
    """A heavier brow ridge. Inner lowers it over the nose into a frown."""
    return [
        push((0.034, -0.135, 1.593), (0.036, 0.03, 0.014), (0, -out, -down)),
        push((0.012, -0.142, 1.592), (0.018, 0.03, 0.013), (0, -out * 0.7, -inner)),
    ]


def nose(size=(1, 1, 1), tip=(0, 0, 0), bridge=0.0, wing=0.0):
    return [
        swell((0, -0.14, 1.545), (0.03, 0.05, 0.03), size),
        push((0, -0.162, 1.541), 0.022, tip),
        push((0, -0.15, 1.563), (0.014, 0.03, 0.022), (0, -bridge, 0)),
        push((0.017, -0.143, 1.537), 0.014, (wing, 0, 0)),
    ]


def jaw(wide=0.0, chin=(0, 0, 0), square=0.0):
    return [
        push((0.062, -0.06, 1.492), 0.05, (wide, 0, 0)),
        push((0, -0.142, 1.47), 0.036, chin),
        push((0.022, -0.138, 1.466), 0.02, (square, -square * 0.4, 0)),
    ]


def lips(full=0.0, wide=0.0, corner=0.0, out=0.0):
    return [
        push((0, -0.152, 1.509), (0.03, 0.03, 0.008), (0, -full - out, full * 0.6)),
        push((0, -0.152, 1.496), (0.027, 0.03, 0.008), (0, -full * 1.1 - out, -full * 0.7)),
        push((0.029, -0.134, 1.502), 0.014, (wide, 0, corner)),
    ]


def cheeks(bone=0.0, full=0.0, hollow=0.0):
    return [
        push((0.052, -0.108, 1.552), 0.026, (bone, -bone, 0)),
        push((0.042, -0.118, 1.525), 0.03, (full, -full, 0)),
        push((0.054, -0.095, 1.515), 0.026, (-hollow, hollow * 0.6, 0)),
    ]


SMILE = [(0.02, -0.146, 1.538), (0.031, -0.14, 1.525), (0.037, -0.13, 1.508), (0.037, -0.125, 1.496)]
BAG = [(0.018, -0.134, 1.566), (0.03, -0.136, 1.56), (0.043, -0.128, 1.562)]
CROW = [(0.052, -0.112, 1.573), (0.06, -0.1, 1.57), (0.066, -0.09, 1.564)]
FROWN = [(0.006, -0.144, 1.583), (0.0075, -0.145, 1.592), (0.007, -0.143, 1.601)]


def furrows(depth, rows=(1.612, 1.625, 1.638)):
    return [crease([(-0.04, -0.125, z - 0.004), (-0.02, -0.136, z), (0, -0.139, z - 0.001), (0.02, -0.136, z), (0.04, -0.125, z - 0.004)], 0.0016, depth) for z in rows]


def aged(k):
    return [crease(SMILE, 0.0024, 0.003 * k), crease(BAG, 0.0018, 0.002 * k), crease(CROW, 0.0014, 0.0014 * k), *furrows(0.0012 * k)]


# Female is the blend from the male to the female body, and below zero the male
# traits are exaggerated. Sizes are read by reshape in people_rig.py. Tall is the height in
# meters. Skin has the base, the flush of cheeks and lips, and the shade.
SLIM = {"spine_03": (1.0, 0.94, 0.95), "clavicle": (0.98, 0.95), "lowerarm": (1.0, 0.95), "hand": 1.04}
HEROIC = {
    "spine_02": (1.0, 1.02, 1.02),
    "spine_03": (1.03, 1.1, 1.08),
    "clavicle": (1.12, 1.06),
    "upperarm": (1.0, 1.12),
    "lowerarm": (1.0, 1.14),
    "hand": 1.16,
    "thigh": (1.02, 1.05),
    "calf": (1.04, 1.06),
    "foot": 1.12,
    "ball": 1.12,
}


def sizes(**changes):
    out = dict(HEROIC)
    out.update(changes)
    return out


PEOPLE = {
    # Heroes.
    "orc": dict(
        tall=2.05,
        female=-0.35,
        sizes=sizes(
            pelvis=(1.0, 1.05, 1.08), spine_01=(1.0, 1.14, 1.16), spine_02=(1.0, 1.2, 1.2), spine_03=(1.0, 1.32, 1.26),
            clavicle=(1.42, 1.32), neck_01=(0.72, 1.42, 1.3), Head=(1.02, 1.08, 1.06), upperarm=(1.04, 1.42),
            lowerarm=(1.08, 1.46), hand=1.42, index=(1.3, 1.45), middle=(1.3, 1.45), ring=(1.3, 1.45), pinky=(1.3, 1.45),
            thumb=(1.3, 1.45), thigh=(0.96, 1.2), calf=(0.98, 1.22), foot=1.3, ball=1.3,
        ),
        brushes=[
            *eyes(0.96, -0.002, 0.002), *brow(0.012, 0.005, 0.005), *nose((1.42, 0.86, 0.9), (0, 0.006, 0.004), 0.002, 0.004),
            *jaw(0.015, (0, -0.014, -0.006), 0.01), *lips(0.003, 0.007, -0.003, 0.004), *cheeks(0.008, 0, 0.003),
            push((0, -0.15, 1.49), (0.04, 0.03, 0.016), (0, -0.007, 0.002)),
            swell((0, -0.05, 1.65), (0.1, 0.12, 0.07), (0.96, 1, 0.86)), ears((0.024, 0.014, 0.022), 1.5, 0.8, 1.05),
            crease(SMILE, 0.003, 0.004), crease(FROWN, 0.0022, 0.003), crease(BAG, 0.002, 0.002), *furrows(0.0018),
        ],
        bare=True, hair="2a2320", crest=0.046, tusks=([(0.0225, -0.139, 1.494), (0.0245, -0.156, 1.503), (0.028, -0.163, 1.519), (0.03, -0.158, 1.536)], 0.0056),
        marks=[((0.036, -0.125, 1.553), (0.0022, 0.05, 0.026), "a98a78", 0.6), ((-0.015, -0.13, 1.622), (0.002, 0.05, 0.02), "a98a78", 0.5)],
        skin=("6f7a4c", "7e5a44", "343b29"), eye=("a5521c", 1.0), rough=0.55,
    ),
    "troll": dict(
        tall=2.05,
        female=-0.1,
        sizes=sizes(
            pelvis=(1.0, 0.92, 0.95), spine_01=(1.04, 0.86, 0.92), spine_02=(1.06, 0.92, 0.96), spine_03=(1.03, 1.12, 1.08),
            clavicle=(1.3, 1.08), neck_01=(1.0, 1.1, 1.12), Head=(1.06, 0.98, 1.05), upperarm=(1.16, 1.06), lowerarm=(1.22, 1.16),
            hand=1.34, index=(1.34, 1.2), middle=(1.34, 1.2), ring=(1.34, 1.2), pinky=(1.34, 1.2), thumb=(1.3, 1.25),
            thigh=(1.04, 1.0), calf=(1.1, 1.04), foot=1.24, ball=1.24,
        ),
        brushes=[
            *eyes(0.98, 0.0, 0.004), *brow(0.009, 0.002, 0.004), *nose((1.12, 1.2, 1.3), (0, -0.014, -0.013), 0.011, 0.003),
            *jaw(0.002, (0, -0.016, -0.02), 0.004), *lips(0.002, 0.008, 0.001, 0.003), *cheeks(0.009, -0.002, 0.009),
            push((0, -0.15, 1.488), (0.05, 0.04, 0.03), (0, -0.006, -0.008)),
            swell((0, -0.03, 1.66), (0.1, 0.13, 0.08), (0.92, 1.04, 1.06)), ears((0.075, 0.05, 0.038), 1.7, 0.62, 1.1),
            crease(SMILE, 0.003, 0.004), crease(BAG, 0.002, 0.002), *furrows(0.0014),
        ],
        hair="3a2c2a", tusks=([(0.025, -0.135, 1.496), (0.033, -0.158, 1.497), (0.046, -0.176, 1.516), (0.052, -0.166, 1.55)], 0.0072),
        skin=("5e7f86", "6f6370", "2f434f"), eye=("d08a2a", 1.0), rough=0.58,
    ),
    "elf": dict(
        tall=1.88,
        female=1.0,
        sizes={
            "pelvis": (1.0, 0.96), "spine_01": (1.04, 0.96), "spine_02": (1.04, 0.98), "spine_03": (1.02, 1.02), "clavicle": (1.1, 1.0),
            "neck_01": (1.16, 0.95), "Head": 0.99, "upperarm": (1.04, 1.02), "lowerarm": (1.05, 1.06), "hand": 1.1,
            "thigh": (1.08, 1.0), "calf": (1.12, 1.02), "foot": 1.08, "ball": 1.08,
        },
        brushes=[
            *eyes(1.16, 0.001, 0.0045), *brow(-0.001, -0.003, 0), *nose((0.8, 1.0, 0.94), (0, -0.002, 0.003), 0.004, -0.003),
            *jaw(-0.006, (0, -0.003, -0.003), -0.004), *lips(0.0028, -0.003, 0.001), *cheeks(0.005, -0.001, 0.004),
            ears((0.045, 0.062, 0.05), 1.8, 0.55, 1.0),
        ],
        hair="b98d55",
        skin=("d9a583", "c4685a", "7a4a42"), eye=("4e7d4a", 1.0), rough=0.5,
    ),
    "smith": dict(
        tall=1.45,
        female=-0.25,
        sizes=sizes(
            pelvis=(0.95, 1.32, 1.3), spine_01=(0.86, 1.4, 1.42), spine_02=(0.84, 1.36, 1.38), spine_03=(0.92, 1.36, 1.34),
            clavicle=(1.36, 1.32), neck_01=(0.6, 1.4, 1.36), Head=(1.12, 1.16, 1.14), upperarm=(0.86, 1.4), lowerarm=(0.9, 1.44),
            hand=1.4, index=(1.18, 1.45), middle=(1.18, 1.45), ring=(1.18, 1.45), pinky=(1.18, 1.45), thumb=(1.2, 1.45),
            thigh=(0.66, 1.28), calf=(0.68, 1.3), foot=1.36, ball=1.3,
        ),
        brushes=[
            *eyes(1.0, 0, -0.002), *brow(0.007, 0.002, 0.002), *nose((1.42, 1.16, 1.08), (0, -0.007, -0.004), 0.007, 0.005),
            *jaw(0.008, (0, -0.004, 0), 0.006), *lips(0.001), *cheeks(0.006, 0.005, 0),
            crease(CROW, 0.0016, 0.0024), crease(BAG, 0.002, 0.003), crease(SMILE, 0.0026, 0.003), *furrows(0.0016),
        ],
        hair="8a3f1c",
        skin=("c98a67", "b5523c", "6e4038"), eye=("4c6f86", 1.0), rough=0.52,
    ),
    "sage": dict(
        tall=1.82,
        female=1.0,
        sizes={
            "pelvis": (1.0, 0.98), "spine_01": (1.03, 1.0), "spine_02": (1.03, 1.02), "spine_03": (1.02, 1.05), "clavicle": (1.14, 1.04),
            "neck_01": (1.06, 1.0), "Head": 1.03, "upperarm": (1.02, 1.08), "lowerarm": (1.03, 1.1), "hand": 1.12,
            "thigh": (1.06, 1.02), "calf": (1.08, 1.04), "foot": 1.08, "ball": 1.08,
        },
        brushes=[
            *eyes(1.08, 0, 0.001), *brow(0.001, 0.0, 0.001), *nose((1.12, 1.04, 1.0), (0, -0.003, 0), 0.004, 0.001),
            *jaw(0.002, (0, -0.002, 0), 0.002), *lips(0.004, 0.001, 0.0), *cheeks(0.004, 0.001, 0.002),
            crease(SMILE, 0.0024, 0.0016), crease(CROW, 0.0014, 0.0012), crease(BAG, 0.0018, 0.0014),
        ],
        hair="1c1614", droop=9,
        skin=("8a573c", "8f3f34", "3f2622"), eye=("4a2c17", 1.0), rough=0.5,
    ),
    "gnome": dict(
        tall=1.15,
        female=0.35,
        sizes={
            "pelvis": (0.8, 1.2), "spine_01": (0.76, 1.2), "spine_02": (0.76, 1.2), "spine_03": (0.78, 1.14), "clavicle": (1.05, 1.1),
            "neck_01": (0.56, 1.2), "Head": (1.52, 1.6, 1.54), "upperarm": (0.74, 1.18), "lowerarm": (0.76, 1.3), "hand": 1.34,
            "index": (1.1, 1.35), "middle": (1.1, 1.35), "ring": (1.1, 1.35), "pinky": (1.1, 1.35), "thumb": (1.1, 1.35),
            "thigh": (0.6, 1.2), "calf": (0.62, 1.25), "foot": 1.36, "ball": 1.3,
        },
        brushes=[
            *eyes(1.22, -0.001, 0.0), *brow(0.002, -0.002, 0.003), *nose((1.36, 1.2, 1.0), (0, -0.008, 0.005), 0.003, 0.003),
            *jaw(-0.004, (0, -0.004, 0.003), 0.002), *lips(0.001, 0.006, 0.003), *cheeks(0.005, 0.005, 0),
            ears((0.014, 0.01, 0.006), 1.4, 0.9, 1.25), crease(SMILE, 0.0024, 0.0024), crease(CROW, 0.0014, 0.0014),
        ],
        hair="a8622c",
        skin=("cf9a78", "bd5a48", "74463e"), eye=("7a5a26", 1.0), rough=0.52,
    ),
}

GOBLIN = {
    "pelvis": (0.86, 1.02), "spine_01": (0.86, 1.02), "spine_02": (0.88, 1.02), "spine_03": (0.9, 1.04), "clavicle": (1.05, 1.05),
    "neck_01": (0.8, 1.06), "Head": (1.26, 1.32, 1.3), "upperarm": (0.98, 1.1), "lowerarm": (1.06, 1.24), "hand": 1.42,
    "index": (1.3, 1.25), "middle": (1.3, 1.25), "ring": (1.3, 1.25), "pinky": (1.3, 1.25), "thumb": (1.25, 1.25),
    "thigh": (0.78, 1.06), "calf": (0.8, 1.1), "foot": 1.36, "ball": 1.3,
}


def like(who, sizes=None, **changes):
    out = {**PEOPLE[who], **changes}
    out["sizes"] = {**out["sizes"], **(sizes or {})}
    return out


# The people in the halls. Style names the haircut in people_hair.py.
PEOPLE["grizz"] = dict(
    tall=1.42,
    female=-0.1,
    sizes={**GOBLIN, "spine_01": (0.86, 1.24, 1.36), "spine_02": (0.88, 1.2, 1.24), "pelvis": (0.86, 1.14, 1.16)},
    brushes=[
        *eyes(1.06, 0, 0.002), *brow(0.006, 0, 0.003), *nose((1.16, 1.26, 1.1), (0, -0.026, -0.01), 0.008, 0.004),
        *jaw(-0.004, (0, -0.013, -0.008), 0.0), *lips(0.0, 0.011, 0.004), *cheeks(0.007, 0.003, 0.003),
        ears((0.105, 0.036, 0.012), 1.5, 0.7, 1.2), *aged(1.3),
    ],
    hair="2a1e1a", skin=("8b9450", "8a6a42", "47502c"), eye=("b0521e", 1.0), rough=0.5, droop=11,
)
PEOPLE["vexa"] = dict(
    tall=1.4,
    female=0.85,
    sizes=GOBLIN,
    brushes=[
        *eyes(1.18, 0, 0.004), *brow(0.0, -0.002, 0), *nose((0.98, 1.16, 1.0), (0, -0.016, -0.002), 0.004, 0.0),
        *jaw(-0.006, (0, -0.007, -0.006), -0.002), *lips(0.003, 0.004, 0.003), *cheeks(0.007, 0, 0.004),
        ears((0.1, 0.05, 0.02), 1.5, 0.62, 1.12), crease(SMILE, 0.0024, 0.0014),
    ],
    hair="6b2027", skin=("97a45e", "9a5446", "525a34"), eye=("c08a2c", 1.0), rough=0.48, lips=0.95,
)
PEOPLE["rix"] = dict(
    tall=1.36,
    female=0.0,
    sizes={**GOBLIN, "spine_02": (0.88, 0.94), "hand": 1.5},
    brushes=[
        *eyes(1.24, 0.001, -0.001), *brow(0.003, -0.002, 0), *nose((1.05, 1.3, 1.1), (0, -0.03, 0.004), 0.005, 0.002),
        *jaw(-0.008, (0, -0.008, -0.004), -0.002), *lips(0, 0.013, 0.007), *cheeks(0.006, -0.002, 0.007),
        ears((0.09, 0.02, 0.03), 1.4, 0.8, 1.25), *aged(0.7),
    ],
    hair="4a2a1c", skin=("7f9450", "946a48", "42502c"), eye=("c9a02e", 1.0), rough=0.52, droop=3,
    marks=[((-0.04, -0.12, 1.545), (0.018, 0.04, 0.012), "2c2822", 0.5), ((0.02, -0.13, 1.62), (0.014, 0.04, 0.008), "2c2822", 0.45)],
)
PEOPLE["pippa"] = dict(
    tall=1.62,
    female=1.0,
    sizes={
        "pelvis": (0.98, 1.26, 1.28), "spine_01": (0.96, 1.34, 1.42), "spine_02": (0.96, 1.26, 1.28), "spine_03": (0.98, 1.16, 1.14), "clavicle": (1.02, 1.08),
        "neck_01": (0.84, 1.12), "Head": (1.1, 1.16, 1.12), "upperarm": (0.98, 1.3), "lowerarm": (0.98, 1.26), "hand": 1.14,
        "thigh": (0.94, 1.18), "calf": (0.96, 1.16), "foot": 1.1, "ball": 1.1,
    },
    brushes=[
        *eyes(1.08, 0, -0.002), *brow(0, -0.002, 0), *nose((1.26, 1.04, 1.0), (0, -0.003, 0.004), 0, 0.002),
        *jaw(0.003, (0, 0.0, 0.002), 0), *lips(0.001, 0.004, 0.005), *cheeks(0.004, 0.009, 0), ears((0, 0, 0)), *aged(1.0),
    ],
    hair="a35a35", skin=("dca284", "cf6655", "85504a"), eye=("5b7f9a", 1.0), rough=0.5, droop=10,
)
PEOPLE["brom"] = like(
    "smith",
    tall=1.5,
    brushes=[
        *eyes(0.96, 0, -0.003), *brow(0.01, 0.004, 0.004), *nose((1.6, 1.14, 1.16), (0, -0.006, -0.006), 0.004, 0.006),
        *jaw(0.01, (0, -0.004, 0), 0.006), *lips(0.001), *cheeks(0.007, 0.004, 0), crease(FROWN, 0.0024, 0.003), *aged(1.6),
    ],
    hair="4a4440", skin=("b87a58", "a24a34", "5a352e"), eye=("6a4a24", 1.0), bald=True,
    marks=[((0.04, -0.12, 1.55), (0.016, 0.04, 0.02), "2a2320", 0.42), ((-0.02, -0.13, 1.628), (0.022, 0.05, 0.01), "2a2320", 0.4)],
)
PEOPLE["grusha"] = like(
    "orc",
    {"spine_03": (1.0, 1.14, 1.12), "clavicle": (1.24, 1.14), "upperarm": (1.02, 1.24), "lowerarm": (1.04, 1.26), "neck_01": (0.84, 1.2), "hand": 1.24},
    tall=1.94,
    female=0.75,
    brushes=[
        *eyes(1.04, 0, 0.003), *brow(0.006, 0.002, 0.003), *nose((1.26, 0.9, 0.92), (0, 0.003, 0.003), 0.001, 0.003),
        *jaw(0.009, (0, -0.007, -0.003), 0.005), *lips(0.003, 0.004, -0.001, 0.003), *cheeks(0.008, 0, 0.002),
        ears((0.024, 0.016, 0.02), 1.5, 0.78, 1.0), crease(SMILE, 0.0026, 0.0026), *furrows(0.001),
    ],
    hair="2c1d18", crest=None, bare=False, skin=("7d8458", "9a5a48", "3f4530"), eye=("8a5a22", 1.0),
    tusks=([(0.021, -0.139, 1.495), (0.0225, -0.154, 1.502), (0.025, -0.158, 1.514), (0.0255, -0.154, 1.524)], 0.0042), marks=[],
)
PEOPLE["lira"] = like(
    "elf",
    tall=1.84,
    brushes=[
        *eyes(1.14, 0.001, 0.006), *brow(-0.001, -0.003, 0), *nose((0.76, 1.1, 0.96), (0, -0.004, 0.0), 0.006, -0.003),
        *jaw(-0.008, (0, -0.002, -0.005), -0.003), *lips(0.0016, -0.001, 0.001), *cheeks(0.007, -0.002, 0.006),
        ears((0.052, 0.05, 0.056), 1.8, 0.55, 1.0), crease(SMILE, 0.0022, 0.001),
    ],
    hair="2b1a1c", skin=("cf9a7c", "b04a4e", "6b3f3e"), eye=("8a5a3a", 1.0), lips=0.95,
)
PEOPLE["ivy"] = like(
    "elf",
    tall=1.78,
    brushes=[
        *eyes(1.2, 0.001, 0.003), *brow(-0.001, -0.003, 0), *nose((0.86, 0.98, 0.9), (0, -0.001, 0.005), 0.001, -0.002),
        *jaw(-0.003, (0, -0.002, 0), -0.002), *lips(0.003, 0.002, 0.003), *cheeks(0.004, 0.004, 0), ears((0.05, 0.05, 0.036), 1.8, 0.58, 1.05),
    ],
    hair="9c4a22", skin=("dfa88a", "cf6a56", "80504a"), eye=("6a8a3c", 1.0), freckles=0.5,
)
PEOPLE["rue"] = like(
    "sage",
    {"spine_02": (0.98, 1.04, 1.08), "neck_01": (0.96, 0.96)},
    tall=1.68,
    brushes=[
        *eyes(1.0, 0, -0.003), *brow(0.002, 0.001, 0), *nose((1.12, 1.2, 1.12), (0, -0.007, -0.005), 0.005, 0.001),
        *jaw(0.0, (0, -0.005, -0.002), 0.001), *lips(-0.0016, 0.002, 0.002), *cheeks(0.007, -0.002, 0.006),
        crease([(0.012, -0.15, 1.489), (0.016, -0.147, 1.482), (0.021, -0.142, 1.474)], 0.002, 0.002), *aged(2.0), *furrows(0.0016),
    ],
    hair="cfc8bd", skin=("c79a86", "b3625a", "6f4a4a"), eye=("6f8a86", 1.0), droop=12,
)
PEOPLE["oryn"] = like(
    "troll",
    {"spine_03": (1.03, 1.02, 1.0), "clavicle": (1.18, 1.0)},
    tall=2.0,
    brushes=[
        *eyes(1.0, 0.0, 0.004), *brow(0.007, 0.0, 0.002), *nose((0.96, 1.26, 1.4), (0, -0.018, -0.018), 0.012, 0.0),
        *jaw(-0.002, (0, -0.014, -0.024), 0), *lips(0.001, 0.005, 0.002, 0.002), *cheeks(0.011, -0.004, 0.011),
        ears((0.085, 0.06, 0.03), 1.7, 0.6, 1.1), *aged(1.4),
    ],
    hair="cdd3d6", skin=("66658c", "6f5a7a", "353a57"), eye=("cfd6a0", 1.0), droop=10,
    marks=[((s * 0.05, -0.115, z), (0.0035, 0.05, 0.0035), "ded6c4", 0.85) for s in (1, -1) for z in (1.552, 1.54, 1.528)]
    + [((0, -0.14, z), (0.0035, 0.04, 0.006), "ded6c4", 0.85) for z in (1.608, 1.624, 1.64)],
)
PEOPLE["tarn"] = like(
    "troll",
    {"spine_01": (1.0, 1.06, 1.1), "spine_02": (1.0, 1.1, 1.12), "spine_03": (1.02, 1.24, 1.2), "clavicle": (1.36, 1.22), "upperarm": (1.1, 1.3), "lowerarm": (1.14, 1.32)},
    tall=2.08,
    brushes=[
        *eyes(0.94, 0.0, 0.001), *brow(0.012, 0.004, 0.005), *nose((1.4, 1.16, 1.14), (0, -0.01, -0.008), 0.005, 0.004),
        *jaw(0.008, (0, -0.018, -0.014), 0.008), *lips(0.002, 0.009, -0.002, 0.003), *cheeks(0.01, 0, 0.006),
        ears((0.06, 0.046, 0.036), 1.7, 0.66, 1.1), *aged(1.0), crease(FROWN, 0.0022, 0.003),
    ],
    bare=True, hair="7c2e1c", crest=0.024, skin=("4f7a6c", "6f5f58", "27423e"), eye=("cf7a26", 1.0),
    marks=[((0.03, -0.13, 1.555), (0.002, 0.05, 0.03), "93a89a", 0.55)],
)
