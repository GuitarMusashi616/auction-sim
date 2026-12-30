"""What monsters on two legs share: a skeleton, hands, worn gear, fire and the
clips that differ little between them."""

import inspect
import numpy as np
from beasts import *
from motion import Motion, wave

V = np.array


def biped_bones(J, extra=None):
    """J gives the joints, those of the arms and legs for the left side, at +x."""
    j = {k: V(v, float) for k, v in J.items()}
    b = {
        "pelvis": (None, j["pelvis"], j["spine"]),
        "spine": ("pelvis", j["spine"], j["chest"]),
        "chest": ("spine", j["chest"], j["neck"]),
        "neck": ("chest", j["neck"], j["head"]),
        "head": ("neck", j["head"], j["top"]),
    }
    if "jaw" in j:
        b["jaw"] = ("head", j["jaw"], j["chin"])
    for side, x in (("L", 1), ("R", -1)):
        q = lambda n: j[n] * (x, 1, 1)
        chain = [("clav", "chest", "clav", "shoulder"), ("upper", "clav", "shoulder", "elbow"), ("lower", "upper", "elbow", "wrist"), ("hand", "lower", "wrist", "knuckle"), ("fingers", "hand", "knuckle", "tip")]
        if "hip" in j:
            chain += [("thigh", "pelvis", "hip", "knee"), ("shin", "thigh", "knee", "ankle"), ("ankle", "shin", "ankle", "ball"), ("toes", "ankle", "ball", "toe")]
        for name, parent, a, c in chain:
            b[name + side] = (parent if parent in ("chest", "pelvis") else parent + side, q(a), q(c))
    for name, (parent, a, c) in (extra or {}).items():
        b[name] = (parent, V(a, float), V(c, float))
    return b


LIMBS = {
    **{"arm" + s: ("upper" + s, "lower" + s, "hand" + s) for s in "LR"},
    **{"foot" + s: ("thigh" + s, "shin" + s, "ankle" + s, "toes" + s) for s in "LR"},
}


def hand(a, W, K, s, n=4, curl=0.8, k=0.02, thick=1.0, m=True):
    """A half-closed hand hanging from the wrist W, palm toward the body. It can
    hold a shaft that runs forward. Returns the grip and the ends of the fingers."""
    W, K = V(W, float), V(K, float)
    a.limb([W, W * 0.4 + K * 0.6 + (0.1 * s, 0, 0), K], (0.55 * s, 0.7 * s, 0.62 * s), k=k, m=m, flat=((1, 0, 0), 0.62))
    ends = []
    for i in range(n):
        u = (i - (n - 1) / 2) / max(1, (n - 1) / 2)
        y = u * 0.82 * s
        L = 1 - 0.16 * abs(u - 0.2) ** 1.5
        p0 = K + (0.05 * s, y * 0.85, 0.12 * s)
        p1 = p0 + V((0.16, 0.1 * u, -0.8 * L)) * s
        p2 = p1 + V((-0.62 * curl, 0.04 * u, -0.62 * L)) * s
        p3 = p2 + V((-0.72 * curl, 0, -0.35 + 0.5 * curl)) * s * L
        f = 1.25 * thick * (4 / n) ** 0.7
        a.limb([p0, p1, p2, p3], V((0.27, 0.265, 0.235, 0.17)) * s * f, k=k * 0.45, m=m)
        a.ball(p1, 0.285 * s * f, k=k * 0.5, m=m)
        ends.append((p3, p3 - p2))
    t0 = W * 0.55 + K * 0.45 + V((-0.1, -0.55, 0)) * s
    t1, t2 = t0 + V((-0.35, -0.62, -0.5)) * s, t0 + V((-0.95, -0.55, -1.0)) * s
    a.limb([W * 0.8 + K * 0.2, t0, t1, t2], V((0.34, 0.36, 0.3, 0.2)) * s * thick, k=k * 0.7, m=m)
    ends.append((t2, t2 - t1))
    return K + V((-0.48, 0, -0.92)) * s, ends


def claws(beast, ends, size, bones, colors=("2a221d", "8a7860"), hook=0.5, m=True, glow=None):
    for i, (p, d) in enumerate(ends):
        d = d / np.linalg.norm(d)
        bone = bones[0] if i < len(ends) - 1 else bones[1]
        for x in (1, -1) if m else (1,):
            q, e = p * (x, 1, 1), d * (x, 1, 1)
            path = [q - e * size * 0.25, q + e * size * 0.4, q + e * size * 0.8 + V((0, 0, -hook * 0.25)) * size, q + e * size + V((0, 0, -hook * 0.6)) * size]

            def paint(k, q=q):
                u = step(np.linalg.norm(k.P - q, axis=1) / size, 0.1, 0.9)
                k.fill(colors[0], 0.4).tint(colors[1], u)
                if glow:
                    k.light(glow, u**2)

            P, F, _ = horn(path, V((0.2, 0.2, 0.13, 0.01)) * size, 6, 2)
            beast.bits(P, F, paint, bone + ("L" if x > 0 else "R"))


def along(P, bones, names):
    """Places in the frame of the closest bone: along it, across it, and which one."""
    best = np.full(len(P), 9.0)
    out, which = np.zeros((len(P), 3)), np.zeros(len(P), int)
    for i, n in enumerate(names):
        _, a, b = bones[n]
        a, b = V(a, float), V(b, float)
        d = path_distance(V([a, b]), *P.T)[0] - 0.0
        near = d < best
        best = np.where(near, d, best)
        w = (b - a) / np.linalg.norm(b - a)
        u = np.cross(w, (1, 0, 0) if abs(w[0]) < 0.8 else (0, 1, 0))
        u /= np.linalg.norm(u)
        q = P - a
        local = np.column_stack([q @ u, q @ np.cross(w, u), q @ w]) + i * 3.7
        out[near], which[near] = local[near], i
    return out, which


def paths(P, bones, names, power=4):
    """Direction of the limbs around each point, for grain and fibers."""
    total = np.zeros_like(P)
    for n in names:
        _, a, b = bones[n]
        a, b = V(a, float), V(b, float)
        w = (b - a) / np.linalg.norm(b - a)
        d = path_distance(V([a, b]), *P.T)[0]
        total += w * (1 / (d + 0.02) ** power)[:, None]
    return total / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None]


def strap(body, at, normal, width, out=0.012, bevel=0.004, voxel=None):
    """A band worn around a body, in the plane through a point."""
    n = V(normal, float) / np.linalg.norm(normal)
    a = body.copy()
    plane = a.field(lambda x, y, z: np.abs((x - at[0]) * n[0] + (y - at[1]) * n[1] + (z - at[2]) * n[2]) - width / 2)
    a.f = -blend(-(body.f - out), -plane, bevel)
    a.f = np.maximum(a.f, -(body.f + 0.008))
    return a


class Resample(Sculpt):
    """The field of one sculpt on the grid of another."""

    def __init__(self, a, like):
        self.__dict__.update(like.__dict__)
        idx, frac = [], []
        for i in range(3):
            q = np.clip((like.axes[i] - a.low[i]) / a.h, 0, a.f.shape[i] - 1.001)
            idx.append(q.astype(int))
            frac.append((q - q.astype(int)).astype(np.float32))
        f = a.f
        for i in range(3):
            shape = [1, 1, 1]
            shape[i] = -1
            t = frac[i].reshape(shape)
            f = np.take(f, idx[i], i) * (1 - t) + np.take(f, idx[i] + 1, i) * t
        self.f = f.astype(np.float32)

    def copy(self):
        o = object.__new__(Sculpt)
        o.__dict__.update(self.__dict__)
        o.f = self.f.copy()
        return o


def leather(sk, color="5a3a24", light="a87c50", seed=3, worn=0.6, scale=1.0):
    n = noise(sk.P, 9 * scale, 4, seed)
    f = noise(sk.P, 60 * scale, 3, seed + 1)
    sk.push(0.0012 * f - 0.0015 * step(cells(sk.P, 26 * scale, seed)[1] - cells(sk.P, 26 * scale, seed)[0], 0.08, 0.0))
    c = sk.bend(3)
    sk.fill(color, 0.62).shade((1 + 0.35 * n + 0.2 * f)[:, None])
    sk.tint(light, np.clip(c, 0, 1) * worn + step(n, 0.25, 0.7) * 0.18 * worn, 0.5)
    sk.tint("120c0a", np.clip(-c, 0, 1) * 0.7)
    return sk


def iron(sk, color="55565a", rust="7a3f1e", amount=0.4, seed=5, scale=1.0, light="b9b8b2"):
    """Hammered metal with chipped bright edges and rust in the low places."""
    n = noise(sk.P, 7 * scale, 4, seed)
    f = noise(sk.P, 45 * scale, 3, seed + 2)
    dents = cells(sk.P, 22 * scale, seed)[0]
    sk.push(0.0016 * (dents - 0.5) / scale + 0.0006 * f)
    c = sk.bend(3)
    sk.fill(color, 0.42, 0.85).shade((1 + 0.3 * n + 0.18 * f)[:, None])
    bad = np.clip(step(n + 0.35 * f - 0.5 * c, 0.9 - amount * 1.4, 1.25 - amount * 1.4), 0, 1)
    sk.push(0.0014 * bad * f)
    sk.tint(rust, bad * 0.92, 0.88, 0.05)
    sk.tint("a35a26", bad * step(f, 0.1, 0.6) * 0.6)
    sk.tint(light, np.clip(c * 1.3 - 0.15, 0, 1) * (1 - bad * 0.7) * 0.9, 0.28, 0.95)
    sk.tint("0e0b0b", np.clip(-c, 0, 1) * 0.75)
    return sk


def planks(sk, way, color="6e4c2e", seed=1, light="a37a4c"):
    """Weathered timber with its grain along way."""
    w = V(way, float) / np.linalg.norm(way)
    P = sk.P - np.outer(sk.P @ w, w) * 0.93
    n = noise(P, 26, 3, seed) + 0.25 * noise(sk.P, 6, 2, seed)
    rings_ = np.sin(n * 13)
    sk.push(0.0016 * rings_ - 0.004 * step(noise(P, 14, 2, seed + 4), 0.45, 0.75))
    c = sk.bend(3)
    sk.fill(color, 0.8).shade((1 + 0.28 * rings_ + 0.2 * n)[:, None])
    sk.tint(light, np.clip(c, 0, 1) * 0.55).tint("150e0a", np.clip(-c, 0, 1) * 0.75)
    return sk


FIRE = ("ffcf6a", "f98a14", "d2300a", "4e0b03")


def flame(beast, at, height, width, bones, seed=1, tongues=7, voxel=None, tris=900, colors=FIRE):
    """Licking tongues of fire that follow bones stacked upward."""
    r = np.random.default_rng(seed)
    at = V(at, float)
    a = Sculpt(at - (width * 1.5, width * 1.5, height * 0.2), at + (width * 1.5, width * 1.5, height * 1.15), voxel or height / 90)
    a.ball(at + (0, 0, height * 0.16), (width * 0.62, width * 0.62, height * 0.24), k=width * 0.3)
    for i in range(tongues):
        t = i * 2.4 + r.uniform(0, 0.5)
        ring = 0.0 if i == 0 else r.uniform(0.35, 0.62)
        h = height * (1.0 if i == 0 else r.uniform(0.5, 0.86))
        o = V((np.cos(t), np.sin(t), 0)) * width * ring
        s = V((np.cos(t + 1.9), np.sin(t + 1.9), 0)) * width * 0.3
        a.limb([at + o * 0.7, at + o * 1.25 + (0, 0, h * 0.3), at + o * 0.9 + s + (0, 0, h * 0.62), at + o * 0.55 - s * 0.5 + (0, 0, h)], V((0.3, 0.34, 0.17, 0.008)) * width * (1.25 if i == 0 else 1), k=width * 0.16)
    sk = a.mesh()
    P = sk.P - at
    u = P[:, 2] / height + 0.1 * noise(sk.P, 9 / height, 2, seed)
    rim = 1 - np.abs(sk.blur(sk.N, 3)[:, 1])
    sk.fill("080302", 0.9)
    c = np.zeros((len(P), 3)) + rgb(colors[0])
    for col, lo, hi in ((colors[1], 0.1, 0.36), (colors[2], 0.42, 0.72), (colors[3], 0.8, 1.05)):
        w = step(u + 0.13 * (rim - 0.5), lo, hi)[:, None]
        c = c + (rgb(col) - c) * w
    sk.glow = c
    level = [beast.bones[b][1][2] for b in bones]

    def rule(Q, W, names):
        W = np.zeros((len(Q), len(names)))
        pos = np.interp(Q[:, 2], level, np.arange(len(bones))) if len(bones) > 1 else np.zeros(len(Q))
        i = np.minimum(pos.astype(int), max(0, len(bones) - 2))
        for j, b in enumerate(bones):
            W[:, names.index(b)] = np.clip(1 - np.abs(pos - j), 0, 1)
        return W

    beast.part(sk, tris, coat(grain=0.0), rule=rule, bones=[bones[0]], density=0.55, reach=0.02, soften=1)


def flicker(bones, seed=0, much=1.0):
    """Keys for idle that keep a flame alive."""
    out = {}
    for i, b in enumerate(bones):
        p = i * 0.21 + seed
        out[b] = lambda t, p=p, i=i: V((7 * np.sin(2 * np.pi * (3 * t / 3 - p)), 7 * np.cos(2 * np.pi * (4 * t / 3 - p)), 9 * np.sin(2 * np.pi * (2 * t / 3 - p)))) * much
        out["s:" + b] = lambda t, p=p, i=i: V((-0.05, 0.13, -0.05)) * np.sin(2 * np.pi * (5 * t / 3 - p)) * much + V((0.05, 0.05, 0.05)) * np.sin(2 * np.pi * (7 * t / 3 + p)) * much
    return out


# ---------------------------------------------------------------- shared clips


def hurt(m, s, heavy=0.0, more=None):
    """Heavy, from 0 to 1, takes blows with less give."""
    g = 1 - 0.6 * heavy
    k = lambda *v: V(v) * s * g
    keys = {
        "root": [(0.09, k(0.02, 0.1, -0.04)), (0.24, k(0.01, 0.07, -0.05))],
        "spine": [(0.09, V((-13, 5, 13)) * g), (0.25, V((9, -2, 3)) * g)],
        "chest": [(0.1, V((-12, 4, 14)) * g), (0.26, V((8, 0, 2)) * g)],
        "neck": [(0.11, V((-10, 0, 12)) * g), (0.28, V((8, 0, 0)) * g)],
        "head": [(0.09, V((-14, 14, 18)) * g), (0.27, V((14, -4, 0)) * g)],
        "upperL": [(0.11, V((14, -22, 0)) * g)],
        "upperR": [(0.12, V((22, 20, 0)) * g)],
        "lower*": [(0.12, V((-22, 0, 0)) * g)],
        "footR": [(0.03, (0, 0, 0)), (0.11, k(0, 0.08, 0.05)), (0.19, k(0, 0.14, 0)), (0.3, k(0, 0.14, 0)), (0.39, k(0, 0.05, 0.03))],
    }
    if "jaw" in m.bones:
        keys["jaw"] = [(0.09, (22, 0, 0)), (0.28, (4, 0, 0))]
    m.clip("hurt", {**keys, **(more or {})})


def dodge(m, s, far=0.26, more=None):
    k = lambda *v: V(v) * s
    hop = lambda a, h: [(a, (0, 0, 0)), (a + 0.09, k(far * 0.65, 0.07, h)), (a + 0.17, k(far, 0.1, 0)), (0.31, k(far, 0.1, 0)), (0.41, k(far * 0.4, 0.04, h * 0.6)), (0.48, (0, 0, 0))]
    keys = {
        "root": [(0.06, k(-0.03, 0, -0.07)), (0.21, k(far * 0.95, 0.13, -0.05)), (0.32, k(far * 0.85, 0.1, -0.08))],
        "root_r": [(0.06, (0, -4, 0)), (0.2, (-4, 9, -8)), (0.33, (4, -3, 0))],
        "spine": [(0.2, (-8, 10, -8)), (0.34, (6, -4, 0))],
        "chest": [(0.2, (-6, 9, -14)), (0.34, (5, -3, 0))],
        "head": [(0.2, (6, -16, 16))],
        "upperL": [(0.2, (-20, -34, 0))],
        "upperR": [(0.2, (16, 26, 0))],
        "lower*": [(0.2, (-24, 0, 0))],
        "footL": hop(0.03, 0.09), "footR": hop(0.07, 0.11),
    }
    m.clip("dodge", {**keys, **(more or {})})


def fall(m, s, hip, thick, more=None, lean=0, lay={}):
    """Staggers, drops to one knee and topples onto its back. Hip is the height of
    the pelvis and thick the depth of the body, in units of s. Lean is how many
    degrees the back stoops at rest. Lay turns a bone at the end, so that a weapon
    or shield comes to lie flat."""
    k = lambda *v: V(v) * s
    low = thick - hip
    keys = {
        "root": [(0.13, k(0, 0.1, -0.05)), (0.34, k(0.02, 0.12, -0.36 * hip)), (0.66, k(0.03, 0.4, low)), (0.75, k(0.03, 0.42, low + 0.05)), (0.84, k(0.03, 0.42, low)), (1.0, k(0.03, 0.42, low))],
        "root_r": [(0.13, (-9, 4, 10)), (0.34, (6, -4, 4)), (0.66, (-90 - lean, 0, 9)), (0.75, (-84 - lean, 0, 9)), (0.84, (-88 - lean, 0, 9)), (1.0, (-88 - lean, 0, 9))],
        "free": [(0.36, 0), (0.64, 1), (1.0, 1)],
        "spine": [(0.13, (-14, 0, 12)), (0.34, (18, 0, 0)), (0.6, (12, 0, 0)), (0.74, (-7, 0, 0)), (1.0, (-3, 0, 0))],
        "chest": [(0.13, (-12, 0, 12)), (0.34, (16, 0, 0)), (0.6, (12, 0, 0)), (0.74, (-8, 0, 0)), (1.0, (-4, 0, 0))],
        "neck": [(0.34, (14, 0, 0)), (0.6, (18, 0, 0)), (0.76, (6, 0, 0)), (1.0, (8, 0, 0))],
        "head": [(0.13, (-14, 10, 14)), (0.34, (18, 0, 0)), (0.6, (20, 0, 0)), (0.78, (2, 0, 26)), (1.0, (4, 0, 32))],
        "upperL": [(0.15, (-30, -30, 0)), (0.34, (10, -14, 0)), (0.6, (-60, -40, 0)), (0.8, (-6, -58, 0)), (1.0, (-4, -60, 0))],
        "upperR": [(0.15, (20, 34, 0)), (0.34, (14, 12, 0)), (0.6, (-46, 40, 0)), (0.82, (-4, 48, 0)), (1.0, (-2, 50, 0))],
        "lower*": [(0.2, (-30, 0, 0)), (0.6, (-40, 0, 0)), (0.84, (0, 0, 0)), (1.0, (0, 0, 0))],
        "footL": [(0.4, (0, 0, 0)), (0.66, k(0.06, -0.12, 0.16)), (0.8, k(0.09, -0.06, 0.1)), (1.0, k(0.1, -0.05, 0.1))],
        "footR": [(0.05, (0, 0, 0)), (0.16, k(0, 0.12, 0.05)), (0.26, k(-0.02, 0.2, 0)), (0.4, k(-0.02, 0.2, 0)), (0.66, k(-0.05, -0.1, 0.22)), (0.82, k(-0.06, -0.02, 0.03)), (1.0, k(-0.06, -0.02, 0.03))],
        "foot*_r": [(0.36, (0, 0, 0)), (0.8, (20, 0, 14)), (1.0, (20, 0, 14))],
    }
    # Limp arms lie beside the body, whatever the stance was.
    for n in ("upperL", "upperR", "lowerL", "lowerR", "handL", "handR"):
        v = keys.pop(n, None) or keys.get("lower*") if n[:5] == "lower" else keys.get(n, [(0, (0, 0, 0))])
        off = np.resize(np.asarray(lay.get(n, 0.0), float), 3) - np.resize(np.asarray(m.stance.get(n, 0.0), float), 3)
        flip = (1, -1, -1) if n == "lowerR" else (1, 1, 1)
        keys[n] = [(t, V(a) * flip + off * step(t, 0.4, 0.75)) for t, a in v if t > 0] + ([(0.4, (0, 0, 0)), (0.75, off), (1.0, off)] if n[:4] == "hand" else [])
    keys.pop("lower*", None)
    for n in ("root_r", "spine", "chest", "neck", "head"):
        off = -np.resize(np.asarray(m.stance.get(n, 0.0), float), 3)
        keys[n] = [(t, V(a) + off * step(t, 0.4, 0.75)) for t, a in keys[n]]
    if "tail1" in m.bones:
        keys["tail1"] = [(0.3, (0, 0, 0)), (0.7, (-62, 0, 14)), (1.0, (-66, 0, 16))]
    for n in m.bones:
        # A cloak lies flat under the body.
        if n.startswith("cloak"):
            keys[n] = [(0.4, (0, 0, 0)), (0.75, (-15 if n.endswith("0") else -1, 0, 0)), (1.0, (-15 if n.endswith("0") else -1, 0, 0))]
    if "jaw" in m.bones:
        keys["jaw"] = [(0.13, (22, 0, 0)), (0.5, (8, 0, 0)), (0.78, (18, 0, 0)), (1.0, (14, 0, 0))]
    m.clip("fall", {**keys, **(more or {})}, stay=True)


# ---------------------------------------------------------------- anatomy


def human(h=1.85, wide=1.0, arm=1.0, stoop=0.0):
    """Joints of a person of height h. Stoop pushes the head forward and down."""
    u = h / 1.85
    f = stoop
    j = dict(
        pelvis=(0, 0.02, 0.97), spine=(0, 0.02, 1.1), chest=(0, 0.02 - 0.02 * f, 1.28), neck=(0, 0.0 - 0.12 * f, 1.53 - 0.03 * f), head=(0, -0.02 - 0.2 * f, 1.61 - 0.06 * f), top=(0, -0.03 - 0.24 * f, 1.86 - 0.08 * f),
        clav=(0.03 * wide, -0.02 - 0.06 * f, 1.48 - 0.02 * f), shoulder=(0.205 * wide, 0.02 - 0.05 * f, 1.48 - 0.03 * f),
        hip=(0.1 * wide, 0.02, 0.93), knee=(0.125 * wide, -0.02, 0.51), ankle=(0.135 * wide, 0.04, 0.1), ball=(0.145 * wide, -0.1, 0.03), toe=(0.15 * wide, -0.19, 0.03),
    )
    s = V(j["shoulder"], float)
    j["elbow"] = s + V((0.1, 0.03, -0.285)) * arm
    j["wrist"] = j["elbow"] + V((0.055, -0.11, -0.235)) * arm
    j["knuckle"] = j["wrist"] + V((0.018, -0.03, -0.098)) * arm
    j["tip"] = j["knuckle"] + V((-0.02, -0.01, -0.09)) * arm
    return {k: V(v, float) * u for k, v in j.items()}


def flesh(a, j, s=1.0, bulk=1.0, belly=0.0, lean=0.0, feet=True):
    """Muscles over the joints of human(). Lean carves between them."""
    r = lambda *v: V(v) * s * (0.55 + 0.45 * bulk)
    o = lambda *v: V(v) * s
    P, S, C, N = j["pelvis"], j["spine"], j["chest"], j["neck"]
    a.ball(P + o(0, 0, -0.03), r(0.16, 0.115, 0.12), k=0.05 * s)
    a.limb([P, S, C], r(0.13, 0.125, 0.15), k=0.05 * s, flat=((0, 1, 0), 0.8))
    a.ball(C + o(0, 0.0, 0.06), r(0.175, 0.125, 0.19), rot=(-6, 0, 0), k=0.05 * s)
    if belly:
        a.ball(S + o(0, -0.07 * belly, -0.02), o(0.17 + 0.05 * belly, 0.13 + 0.1 * belly, 0.17 + 0.05 * belly), k=0.08 * s)
    a.ball(C + o(0.078, -0.1, 0.1), r(0.095, 0.05, 0.075), rot=(8, 0, -14), k=0.02 * s, m=True)
    a.ball(C + o(0.1, 0.07, 0.0), r(0.085, 0.06, 0.16), rot=(0, 14, 0), k=0.04 * s, m=True)
    a.limb([N + o(0.03, 0.03, 0.03), j["clav"] + o(0.07, 0.05, 0.03), j["shoulder"] + o(-0.03, 0.02, 0.025)], r(0.05, 0.055, 0.04), k=0.04 * s, m=True)
    a.limb([C + o(0, 0.02, 0.14), N, j["head"]], r(0.095, 0.068, 0.066), k=0.04 * s)
    H, E, W = j["shoulder"], j["elbow"], j["wrist"]
    a.ball(H + o(0.012, -0.002, -0.025), r(0.075, 0.078, 0.095), rot=(0, 16, 0), k=0.03 * s, m=True)
    a.limb([H, H * 0.5 + E * 0.5 + o(0.004, -0.012, 0), E], r(0.052, 0.056, 0.04), k=0.03 * s, m=True)
    a.ball(H * 0.45 + E * 0.55 + o(0, 0.035, 0), r(0.04, 0.036, 0.09), rot=(6, 14, 0), k=0.02 * s, m=True)
    a.limb([E, E * 0.68 + W * 0.32 + o(0.008, 0, 0), W], r(0.043, 0.052, 0.029), k=0.025 * s, m=True)
    a.ball(E * 0.75 + W * 0.25 + o(0.024, 0.0, 0.01), r(0.032, 0.036, 0.08), k=0.02 * s, m=True)
    if not feet:
        return a
    T, K, A = j["hip"], j["knee"], j["ankle"]
    a.limb([T + o(0, 0, 0.02), T * 0.55 + K * 0.45 + o(0.01, -0.02, 0), K], r(0.092, 0.09, 0.054), k=0.04 * s, m=True)
    a.ball(T + o(0.01, 0.075, -0.02), r(0.085, 0.07, 0.09), k=0.04 * s, m=True)
    a.ball(K + o(0, -0.022, 0.005), r(0.042, 0.04, 0.05), k=0.02 * s, m=True)
    a.limb([K, K * 0.68 + A * 0.32 + o(0.002, 0.03, 0), A + o(0, 0.005, 0.02)], r(0.05, 0.061, 0.035), k=0.025 * s, m=True)
    return a


def boot(a, j, s=1.0, size=1.0, top=0.45, m=True):
    """A heavy boot with a sole and a cuff, up to a share of the shin."""
    A, B, T, K = j["ankle"], j["ball"], j["toe"], j["knee"]
    o = lambda *v: V(v) * s * size
    a.limb([A + o(0, 0.015, 0.0), B + o(0, 0.02, 0.028), T + o(0, 0.005, 0.02)], o(0.056, 0.055, 0.044), k=0.03 * s, m=m)
    a.ball(A + o(0, 0.03, -0.04), o(0.05, 0.056, 0.055), k=0.03 * s, m=m)
    C = A + (K - A) * top
    a.limb([A, A * 0.4 + C * 0.6, C], o(0.053, 0.066, 0.076), k=0.03 * s, m=m)
    for u, d in ((0.22, 0.006), (0.36, 0.005), (0.1, 0.006)):
        q = A + (K - A) * u
        a.line([q + o(0.06, -0.02, 0.01), q + o(0, -0.075, 0), q + o(-0.06, -0.02, 0.01)], 0.012 * s, d * s, m=m)
    a.ring(C, (K - A) / np.linalg.norm(K - A), 0.078 * s * size, 0.013 * s * size, k=0.008 * s, m=m)
    for p, w, d in ((T + o(0, 0.045, 0), 0.05, 0.075), (A + o(0, 0.03, 0), 0.045, 0.05)):
        a.box((p[0], p[1], 0.016 * s * size), o(w, d, 0.017), bevel=0.012 * s, k=0.008 * s, m=m)
    return a


def pelt(sk, D, length, pal, seed=1, depth=0.12, mask=None, gap=1.1, broad=0.24):
    """Short clumped fur in one go. Pal has mid, dark and tip."""
    L = np.broadcast_to(np.asarray(length, float), len(sk.P))
    m = np.ones(len(sk.P)) if mask is None else mask
    P = sk.P.copy()
    roots = scatter(sk, L * broad * gap, (m > 0.3), seed)
    rel, along_, strand, ident = shingles(sk, roots, D, L, L * broad, seed=seed)
    fine = streaks(P, D, 5 / L.mean(), L.mean() * 0.7, seed)
    sk.push(m * L * depth * (rel - 0.5 + 0.16 * strand * rel + 0.1 * fine))
    c = rgb(pal["mid"]) * (0.55 + 0.7 * along_ * rel + 0.25 * (ident - 0.5))[:, None] * (1 + 0.22 * strand * rel + 0.35 * fine)[:, None]
    c = c + (rgb(pal["tip"]) - c) * (step(along_, 0.6, 1) * 0.35)[:, None]
    sk.col += (np.clip(c, 0, 1) - sk.col) * m[:, None]
    sk.rough += (0.86 - sk.rough) * m
    return rel


# ---------------------------------------------------------------- pictures

MOMENTS = [("idle", 0), ("idle", 1.5), ("attack", 0.2), ("attack", 0.35), ("attack", 0.45), ("attack", 0.6), ("special", 0.35), ("special", 0.525), ("special", 0.7), ("special", 0.85), ("hurt", 0.1), ("dodge", 0.225), ("fall", 0.35), ("fall", 0.6), ("fall", 0.75), ("fall", 1.0)]


def film(m, name, tall, yaw=62, moments=MOMENTS, wide=1.5):
    sheet(name + "_clips", [m.rig, m.body], [(yaw, 10, (0, 0, tall * 0.45), tall * wide, m.show(c, t)) for c, t in moments], 480, 4)


def views(m, name, tall, head, near):
    mid = (0, 0, tall * 0.48)
    shots = [(a, 7, mid, tall * 1.25, m.show("idle", 0)) for a in (90, 0, 40, 215)]
    shots += [(a, e, head, near, m.show("idle", 0)) for a, e in ((90, 0), (0, 0), (40, 10), (140, 20))]
    sheet(name, [m.rig, m.body], shots, 640)


def source_of(*parts):
    return "".join(p if isinstance(p, str) else inspect.getsource(p) for p in parts)
