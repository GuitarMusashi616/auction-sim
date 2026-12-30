"""Monsters of the Obsidian Spire: Glass stalker, Storm drake, Obsidian golem and the
Spire Tyrant.

Run with tools/blender.sh models/creatures_5.py. Set FOE="0" to build only some.
"""

import math
import numpy as np
from creatures_kit import *


def hide(p, seed=0, color="3a3f47", deep="1f2229", warm="4f4744"):
    """Dull, dark skin that lets the glass on top of it shine."""
    c = p.curve(12)
    p.fill(color, 0.66, 0, 0.45, 0.3, 9)
    p.tint(warm, ramp(noise(p.v, 5, seed, 3), 0.0, 0.4) * 0.5)
    p.tint(deep, ramp(-c, 0.05, 0.9) * 0.8)
    return p.tint("6a7079", ramp(c, 0.3, 1.2) * 0.5)


# Glass stalker -------------------------------------------------------------
def stalker(name):
    J = dict(
        hips=(0, 0.2, 0.94), waist=(0, 0.13, 1.06), chest=(0, -0.04, 1.2), neck=(0, -0.27, 1.4), head=(0, -0.4, 1.47), crown=(0, -0.8, 1.4),
        clavicle=(0.04, -0.16, 1.31), shoulder=(0.175, -0.17, 1.33), elbow=(0.33, 0.08, 1.05), wrist=(0.335, -0.3, 1.22), knuckle=(0.33, -0.37, 1.21),
        hip=(0.11, 0.19, 0.9), knee=(0.2, -0.1, 0.63), ankle=(0.18, 0.27, 0.33), ball=(0.2, 0.1, 0.035), toe=(0.21, -0.06, 0.02),
    )
    J = {k: A(v, float) for k, v in J.items()}
    bones = human_bones(J)
    tail = [A(x) for x in ((0, 0.3, 0.95), (0, 0.55, 0.99), (0, 0.8, 0.95), (0, 1.03, 0.84), (0, 1.24, 0.68))]
    for i in range(4):
        bones.append((f"tail{i}", f"tail{i-1}" if i else "hips", tail[i], tail[i + 1]))
    tips = {}
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        tips[s] = [J["wrist"] * m, A([0.35, -0.62, 1.12]) * m, A([0.36, -0.83, 0.86]) * m, A([0.345, -0.86, 0.55]) * m]
        bones.append((f"scythe_{s}", f"hand_{s}", tips[s][0], tips[s][3]))
    rig = Rig(name, bones, HUMAN_LIMBS, [dict(bones=[f"tail{i}" for i in range(4)], stiff=24, damp=5)])

    c = Clay((-0.48, -0.72, -0.01), (0.48, 1.3, 1.62), 0.0066)
    c.limb([J["hips"] + [0, 0.02, 0], J["waist"] + [0, 0, 0.01], J["chest"] + [0, 0, 0.02], (0, -0.16, 1.31), (0, -0.24, 1.36)], [0.115, 0.085, 0.13, 0.12, 0.07], k=0.05)
    c.ball((0, -0.12, 1.22), (0.105, 0.14, 0.12), turn(38), k=0.05)
    c.limb([(0, -0.22, 1.37), (0, -0.33, 1.44), (0, -0.44, 1.47)], [0.062, 0.05, 0.052], k=0.04)
    c.limb([(0, -0.42, 1.47), (0, -0.6, 1.435), (0, -0.74, 1.4)], [0.062, 0.05, 0.026], k=0.03, flat=((0, 0, 1), 0.75))
    c.limb([J["hips"], *tail], [0.1, 0.075, 0.05, 0.036, 0.024, 0.008], k=0.04)
    for k in (1, -1):
        g = lambda n, x=0, y=0, z=0: J[n] * [k, 1, 1] + [x * k, y, z]
        mix = lambda a, b, t: g(a) * (1 - t) + g(b) * t
        c.limb([(0.06 * k, -0.1, 1.33), g("shoulder")], [0.07, 0.062], k=0.05)
        c.limb([g("shoulder"), mix("shoulder", "elbow", 0.4) + [0.008 * k, 0.012, 0.008], g("elbow")], [0.06, 0.055, 0.036], k=0.03)
        c.limb([g("elbow"), mix("elbow", "wrist", 0.3) + [0, 0, -0.012], mix("elbow", "wrist", 0.75), g("wrist")], [0.038, 0.05, 0.033, 0.034], k=0.02)
        c.limb([g("hip", -0.02, 0, 0.02), mix("hip", "knee", 0.35) + [0.012 * k, 0.01, 0], g("knee")], [0.105, 0.095, 0.05], k=0.05)
        c.ball(g("knee", 0, -0.016, 0), 0.05, k=0.02)
        c.limb([g("knee"), mix("knee", "ankle", 0.3) + [0, 0.02, 0.01], mix("knee", "ankle", 0.75), g("ankle")], [0.048, 0.06, 0.03, 0.034], k=0.02)
        c.limb([g("ankle"), g("ankle", 0, 0.05, 0.03)], [0.032, 0.02], k=0.02)
        c.limb([g("ankle"), g("ball")], [0.032, 0.036], k=0.02)
        for x, y in ((0.13, -0.1), (0.205, -0.15), (0.285, -0.09)):
            c.limb([g("ball"), g("ball") * 0.45 + A([x * k, y, 0.02]) * 0.55 + [0, 0, 0.018], (x * k, y, 0.02)], [0.03, 0.022, 0.014], k=0.02)
    p = Part("body", *c.mesh(2, 1), 6200, reach=0.016)
    segs = [(J["hips"], J["waist"]), (J["waist"], J["chest"]), (J["chest"], J["neck"]), (J["neck"], J["crown"]), (tail[0], tail[4])]
    for k in (1, -1):
        segs += [(J[a] * [k, 1, 1], J[b] * [k, 1, 1]) for a, b in (("shoulder", "elbow"), ("elbow", "wrist"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "toe"))]
    q, which = fibers(p.v, segs, 0.06)
    p.push(0.005 * noise(q, (34, 34, 5), 3, 2, ridge=True) + 0.002 * noise(p.v, 30, 4, 2))
    hide(p, 3)
    p.wash(1.2, 0.5, 0.3, 0.5)
    radii = dict(hips=0.09, waist=0.08, chest=0.12, neck=0.05, head=0.05, clavicle_l=0.05, clavicle_r=0.05, tail0=0.05, tail1=0.04, tail2=0.03, tail3=0.02)
    for s in "lr":
        radii.update({f"arm_{s}": 0.05, f"fore_{s}": 0.04, f"hand_{s}": 0.03, f"thigh_{s}": 0.08, f"shin_{s}": 0.045, f"foot_{s}": 0.03, f"toes_{s}": 0.025})

    def body_skin(x, keep_=radii):
        out = np.zeros((len(x), len(rig.names)))
        for o, m in (("_r", x[:, 0] >= 0), ("_l", x[:, 0] < 0)):
            if m.any():
                out[m] = rig.skin(x[m], {n: r for n, r in keep_.items() if not n.endswith(o)}, k=0.024)
        return out

    p.skin = body_skin
    parts = [p]
    glassy = {}

    def add(bone, piece):
        glassy.setdefault(bone, []).append(piece)

    n_ = [0]

    def seed():
        n_[0] += 1
        return n_[0]

    # The head is one long splinter over a slit of a mouth. It has no eyes.
    H = J["head"]
    ridge = [H + A(x) for x in ((0, 0.16, 0.13), (0, 0.02, 0.1), (0, -0.2, 0.06), (0, -0.5, -0.09))]
    top_pts = ridge + [H + A([x * k, y, z]) for k in (1, -1) for x, y, z in ((0.1, 0.0, 0.035), (0.085, -0.16, 0.005), (0.055, 0.1, 0.09), (0.03, -0.38, -0.055), (0.1, -0.04, -0.01), (0.075, -0.18, -0.022))]
    add("head", shard("mask", top_pts, 0.0035, seed=3, smoke="4a5462"))
    for k in (1, -1):
        add("head", crystal(H + [0.055 * k, 0.05, 0.07], H + [0.13 * k, 0.36, 0.2], 0.03, 5, seed(), 0.35))
        add("head", crystal(H + [0.075 * k, 0.02, 0.01], H + [0.17 * k, 0.26, 0.03], 0.024, 5, seed(), 0.35))
        add("head", shard("jaw", [H + A([x * k, y, z]) for x, y, z in ((0.075, 0.0, -0.04), (0.055, 0.02, -0.075), (0.03, -0.3, -0.095), (0.012, -0.36, -0.09), (0.045, -0.2, -0.055), (0.05, -0.1, -0.09), (0.03, -0.05, -0.05))], 0.0025, seed=seed()))
    add("head", crystal(H + [0, 0.05, 0.09], H + [0, 0.42, 0.27], 0.034, 5, seed(), 0.4))
    # A crack across the mask lets out what it swallowed.
    mask = glassy["head"][0]
    veins(mask, 5, 9, 0.05, ramp(-np.abs(mask.v[:, 0] - 0.02 - 0.03 * np.sin(mask.v[:, 1] * 22)), -0.02, -0.004))

    # Scythes: flaked glass, thick at the back and thin at the edge.
    for s, k in (("l", 1), ("r", -1)):
        path = spline([tips[s][0] + [0, 0.06, 0.02], *tips[s][:2], tips[s][2], tips[s][3]], 22)
        t_, _, _ = frames(path)
        rows = []
        rng = np.random.default_rng(4 + k)
        for i, x in enumerate(path):
            u = i / 21
            side = A([1.0, 0, 0])
            inner = norm(np.cross(side, t_[i]))
            inner = inner if inner @ A([0, 1, -1]) > 0 else -inner
            wide = (0.04 + 0.075 * math.sin(math.pi * min(1, u * 1.25 + 0.05)) ** 0.8) * (1 - u**4) + 0.002
            nick = rng.uniform(0.0, 0.014) * (i % 2) * (1 - u)
            thick_ = 0.021 * (1 - 0.75 * u)
            rows.append([x - inner * wide * 0.35, x - inner * wide * 0.1 + side * thick_, x + inner * wide * 0.25 + side * thick_ * 0.62, x + inner * (wide * 0.95 - nick), x + inner * wide * 0.25 - side * thick_ * 0.62, x - inner * wide * 0.1 - side * thick_])
        b = crisp("scythe", *loft(rows), bevel=0.0015, divide=0.011, reach=0.01)
        b.sharp = 22
        glass(b, 8 + k, ripples=0.5)
        near = np.argmin(np.linalg.norm(b.v[:, None] - path[None], axis=2), 1)
        inner = norm(np.cross([1.0, 0, 0], t_[near]))
        inner = np.where((inner @ A([0, 1, -1]) > 0)[:, None], inner, -inner)
        edge = np.einsum("ij,ij->i", b.v - path[near], inner)
        b.tint("8996a3", ramp(edge, 0.03, 0.08) * 0.75)
        add(f"scythe_{s}", b)
        m = A([k, 1, 1])
        for a, l, w_ in ((0.1, 0.27, 0.13), (0.48, 0.22, 0.11)):
            at = J["elbow"] * m * (1 - a) + J["wrist"] * m * a
            add(f"fore_{s}", scale_plate(at + [0.03 * k, 0, 0.02], (0.75 * k, 0.1, 0.6), (0, 0.8, -0.3), l, w_, 0.02, seed(), lift=0.12))
        add(f"fore_{s}", crystal(J["elbow"] * m + [0, -0.01, 0], J["elbow"] * m + [0.05 * k, 0.24, 0.03], 0.03, 5, seed(), 0.3))
        for a, l, w_ in ((-0.08, 0.3, 0.19), (0.38, 0.24, 0.14)):
            at = J["shoulder"] * m * (1 - a) + J["elbow"] * m * a
            add(f"arm_{s}", scale_plate(at + [0.045 * k, 0, 0.03], (0.85 * k, -0.15, 0.55), (0.1 * k, 0.6, -0.5), l, w_, 0.024, seed(), lift=0.1))
        for a, l, w_ in ((0.0, 0.36, 0.23), (0.45, 0.28, 0.17)):
            at = J["hip"] * m * (1 - a) + J["knee"] * m * a
            add(f"thigh_{s}", scale_plate(at + [0.075 * k * (1 - 0.4 * a), -0.02, 0.03], (0.9 * k, -0.25, 0.3), (0, -0.5, -0.6), l, w_, 0.026, seed(), lift=0.06))
        add(f"shin_{s}", scale_plate(J["knee"] * m + [0, -0.05, 0.02], (0.1 * k, -0.9, 0.35), (0, 0.2, 1), 0.15, 0.09, 0.024, seed(), lift=0.1))
        for a, l, w_ in ((0.12, 0.3, 0.12),):
            at = J["knee"] * m * (1 - a) + J["ankle"] * m * a
            add(f"shin_{s}", scale_plate(at + [0.02 * k, -0.045, -0.035], (0.3 * k, -0.7, -0.6), (0, 0.6, -0.6), l, w_, 0.02, seed(), lift=0.04))
        add(f"foot_{s}", crystal(J["ankle"] * m + [0, 0.02, 0.0], J["ankle"] * m + [0, 0.15, 0.1], 0.024, 5, seed(), 0.3))
        for x, y in ((0.13, -0.1), (0.205, -0.15), (0.285, -0.09)):
            d = norm(A([(x - 0.2), y - 0.1, 0]))
            add(f"toes_{s}", crystal(A([x, y, 0.024]) * m - d * [k, 1, 1] * 0.02, A([x, y, 0.004]) * m + d * [k, 1, 1] * 0.085, 0.016, 5, seed(), 0.25))
    # A mane of slivers down the back, longest at the shoulders.
    spine = spline([(0, -0.3, 1.46), (0, -0.16, 1.42), (0, 0.0, 1.345), (0, 0.14, 1.2), (0, 0.27, 1.07), *[x + [0, 0, 0.05] for x in tail[1:]]], 60)
    st_, _, _ = frames(spine)
    r = np.random.default_rng(12)
    for i in range(17):
        u = i / 16
        j = int(u * 56)
        x = spine[j]
        up = norm(np.cross([1, 0, 0], st_[j]))
        up = up if up[2] > 0 else -up
        l = (0.13 + 0.3 * math.exp(-(((u - 0.24) / 0.17) ** 2))) * (1 - 0.55 * u)
        bone = "neck" if x[1] < -0.22 else "chest" if x[1] < 0.04 else "waist" if x[1] < 0.13 else "hips" if x[1] < 0.32 else f"tail{min(3, int(np.searchsorted([y[1] for y in tail], x[1]) - 1))}"
        tilt = r.uniform(-0.2, 0.2)
        add(bone, crystal(x - up * 0.035, x + up * l * 0.75 + st_[j] * l * 0.8 + [tilt * l, 0, 0], 0.032 * (1 - 0.5 * u), 5, seed(), 0.4, flat=0.55, face=(1, 0, 0)))
        if i < 12 and i % 2 == 0:
            for k in (1, -1):
                d = norm(up + A([0.95 * k, 0, 0]))
                off = 0.085 if i < 8 else 0.07
                add(bone, scale_plate(x - up * 0.07 + A([off * k, 0, 0]), d, st_[j] + up * 0.05, 0.24 - 0.006 * i, 0.19, 0.028, seed(), lift=0.1))
    for i in range(4):
        z = 1.33 - i * 0.075
        y = -0.235 + i * 0.045 if i < 2 else -0.17 + (i - 2) * 0.08
        add("chest" if i < 3 else "waist", scale_plate((0, y, z), (0, -0.8, -0.35), (0, 0.25, -1), 0.13, 0.17 - 0.02 * i, 0.024, seed(), blunt=0.35))
    for i in range(1, 4):
        a, b = tail[i], tail[i + 1]
        for k in (1, -1):
            add(f"tail{i}", scale_plate(a + [0.03 * k, 0.04, 0], (0.9 * k, 0, 0.35), b - a, 0.17 - 0.02 * i, 0.08 - 0.012 * i, 0.016, seed(), lift=0.1))
    add("tail3", crystal(tail[3] * 0.4 + tail[4] * 0.6, tail[4] + [0, 0.2, -0.16], 0.03, 5, seed(), 0.35, flat=0.4))
    for bone, items in glassy.items():
        g = merge("glass_" + bone, items, skin=bone, reach=0.01)
        g.sharp = 24
        parts.append(g)

    arms = lambda a, f, h=(0, 0, 0), sc=0: dict(arm_l=(a[0], -a[1], -a[2]), arm_r=a, fore_l=(f[0], -f[1], -f[2]), fore_r=f, hand_l=(h[0], -h[1], -h[2]), hand_r=h, scythe_l=(sc, 0, 0), scythe_r=(sc, 0, 0))
    stance = dict(move=(0, 0, -0.05), hips=(-2, 0, 0), waist=(-2, 0, 0), chest=(4, 0, 0), neck=(-4, 0, 0), head=(4, 0, 0), foot_l=(0.02, -0.08, 0), foot_r=(-0.02, 0.09, 0), **arms((4, 0, 0), (-10, 0, 0)))
    stance["foot_l~"], stance["foot_r~"] = (0, 0, 8), (0, 0, -14)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add_ = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        # It sways like an insect and holds dead still in between.
        s1 = math.sin(w) + 0.25 * math.sin(3 * w)
        add_("move", (0.03 * s1, 0, 0.01 * math.sin(2 * w)))
        add_("hips", (0, 2 * s1, 2 * s1))
        add_("chest", (1.6 * math.sin(2 * w - 0.5), -3 * s1, 3 * s1))
        tick = ramp(t, 0.8, 0.87) - ramp(t, 1.45, 1.52)
        tock = ramp(t, 1.9, 1.97) - ramp(t, 2.5, 2.58)
        add_("neck", (2 * math.sin(2 * w - 0.8), 0, 5 * tick - 7 * tock))
        add_("head", (2 * math.sin(2 * w - 1.2), 30 * tick - 26 * tock, 8 * tick - 12 * tock))
        for s, k in (("l", 1), ("r", -1)):
            add_("arm_" + s, (4 * math.sin(2 * w - 0.8 + 0.5 * k), 0, 0))
            add_("fore_" + s, (6 * math.sin(2 * w - 1.3 + 0.5 * k), 0, 0))
            add_("scythe_" + s, (6 * math.sin(2 * w - 1.9 + 0.5 * k) + 9 * (tick if k > 0 else tock), 0, 0))
        add_("tail0", (0, 0, 9 * math.sin(w - 0.6)))
        add_("tail1", (0, 0, 9 * math.sin(w - 1.2)))
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    attack = keyed(0.9, {
        0.2: dict(move=(0.02, 0.12, -0.12), hips=(4, 0, -16), chest=(-6, 0, -20), neck=(0, 0, 10), head=(6, 0, 22), arm_r=(-30, 34, 0), fore_r=(-44, 0, 0), hand_r=(-20, 0, 0), scythe_r=(-52, 0, 0), arm_l=(10, -8, 0)),
        0.33: dict(move=(0.02, 0.1, -0.1), hips=(2, 0, -20), chest=(-10, 0, -24), head=(6, 0, 26), arm_r=(-52, 36, 0), fore_r=(-58, 0, 0), hand_r=(-24, 0, 0), scythe_r=(-60, 0, 0), foot_l=(0.02, -0.14, 0.06)),
        0.45: dict(move=(-0.01, -0.28, -0.14), hips=(12, 0, 12), waist=(6, 0, 4), chest=(12, 0, 16), neck=(-6, 0, -8), head=(-8, 0, -14), arm_r=(-46, 6, 0), fore_r=(34, 0, 0), hand_r=(16, 0, 0), scythe_r=(4, 0, 0), arm_l=(26, -10, 0), tail0=(-14, 0, 0), foot_l=(0.02, -0.36, 0)),
        0.56: dict(move=(-0.01, -0.29, -0.17), hips=(14, 0, 18), chest=(16, 0, 24), head=(-10, 0, -22), arm_r=(-22, 2, 8), fore_r=(38, 0, 0), hand_r=(22, 0, 0), scythe_r=(30, 0, 0), arm_l=(30, -12, 0), foot_l=(0.02, -0.36, 0)),
        0.73: dict(move=(0, -0.08, -0.05), hips=(2, 0, 4), chest=(4, 0, 6), foot_l=(0.02, -0.16, 0.05), arm_r=(0, 4, 0), fore_r=(-16, 0, 0), scythe_r=(-10, 0, 0)),
    }, rest)
    low_ = dict(foot_l=(0.05, -0.12, 0), foot_r=(-0.05, 0.12, 0))
    lunge = dict(foot_l=(0.05, -0.46, 0), foot_r=(-0.05, 0.14, 0))
    special = keyed(1.2, {
        0.24: dict(move=(0, 0.16, -0.3), hips=(16, 0, 0), waist=(4, 0, 0), chest=(4, 0, 0), neck=(-14, 0, 0), head=(-8, 0, 0), tail0=(-26, 0, 0), **low_, **arms((6, 26, 46), (-20, 0, 14), (0, 0, 0), -30)),
        0.5: dict(move=(0, 0.17, -0.32), hips=(18, 0, 0), chest=(2, 0, 0), neck=(-16, 0, 0), head=(-8, 14, 0), tail0=(-30, 0, 0), **low_, **arms((2, 34, 62), (-24, 0, 24), (-6, 0, 0), -44)),
        0.61: dict(move=(0, -0.1, -0.16), hips=(6, 0, 0), chest=(-4, 0, 0), foot_l=(0.05, -0.34, 0.1), foot_r=(-0.05, 0.12, 0), **arms((-24, 40, 58), (-10, 0, 20), (-6, 0, 0), -40)),
        0.7: dict(move=(0, -0.42, -0.14), hips=(14, 0, 0), waist=(6, 0, 0), chest=(12, 0, 0), neck=(-8, 0, 0), head=(-10, 0, 0), tail0=(16, 0, 0), **lunge, **arms((-42, -6, -26), (24, 0, -20), (6, 0, 0), 0)),
        0.78: dict(move=(0, -0.43, -0.17), hips=(16, 0, 0), chest=(16, 0, 0), head=(-12, 0, 0), **lunge, **arms((-34, -14, -44), (28, 0, -30), (12, 0, 0), 16)),
        0.9: dict(move=(0, -0.4, -0.15), hips=(13, 0, 0), chest=(8, 0, 0), head=(-14, 18, 0), **lunge, **arms((-28, 0, -20), (14, 0, -14), (4, 0, 0), 4)),
        1.06: dict(move=(0, -0.1, -0.06), hips=(2, 0, 0), foot_l=(0.03, -0.2, 0.07), foot_r=(-0.03, 0.1, 0)),
    }, rest)
    hurt = keyed(0.45, {
        0.08: dict(move=(0.04, 0.18, -0.02), hips=(-12, 0, 10), chest=(-20, 0, 18), neck=(-14, 0, 10), head=(-24, 26, 12), foot_r=(-0.02, 0.22, 0.02), **arms((-26, 34, 20), (-30, 0, 0), (0, 0, 0), -30)),
        0.21: dict(move=(0.03, 0.12, -0.14), hips=(6, 0, 4), chest=(10, 0, 6), head=(10, 0, 0), foot_r=(-0.02, 0.22, 0)),
    }, rest)
    dodge = keyed(0.5, {
        0.06: dict(move=(0.04, 0.02, -0.18), hips=(8, -6, 0)),
        0.19: dict(move=(-0.42, 0.18, 0.08), hips=(-4, -24, 22), chest=(-4, -10, 12), head=(0, 26, -24), tail0=(0, 0, -30), foot_l=(-0.4, 0.05, 0.26), foot_r=(-0.42, 0.16, 0.16), **arms((-14, 40, 0), (-20, 0, 0), (0, 0, 0), -24)),
        0.31: dict(move=(-0.44, 0.16, -0.24), hips=(10, 6, 8), chest=(6, 0, 4), foot_l=(-0.42, 0.0, 0), foot_r=(-0.44, 0.16, 0)),
    }, rest)
    fall = crumple(rest, 1.0, 0.9, lean=42, last={**arms((-30, 48, 0), (20, 0, 0), (0, 0, 0), -10), "tail0": (8, 0, 14), "neck": (-26, 0, 14), "head": (-18, 10, 14)})
    for q in parts:
        q.soft = q.name.startswith("glass") and "head" not in q.name
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.8, width=2.2, closeups=[((0, -0.5, 1.4), 35, 2.8), ((0, -0.1, 1.05), 40, 5.2), ((0, 0.2, 1.05), 150, 5.6)])


# Obsidian golem ------------------------------------------------------------
def golem(name):
    J = dict(
        hips=(0, 0.06, 0.98), waist=(0, 0.06, 1.16), chest=(0, 0.02, 1.4), neck=(0, -0.13, 1.86), head=(0, -0.22, 1.9), crown=(0, -0.28, 2.16),
        clavicle=(0.12, 0.0, 1.74), shoulder=(0.52, 0.0, 1.76), elbow=(0.78, 0.07, 1.24), wrist=(0.85, -0.1, 0.74), knuckle=(0.87, -0.16, 0.5),
        hip=(0.23, 0.05, 0.94), knee=(0.33, -0.05, 0.53), ankle=(0.35, 0.06, 0.16), ball=(0.37, -0.1, 0.06), toe=(0.38, -0.26, 0.05),
    )
    J = {k: A(v, float) for k, v in J.items()}
    rig = Rig(name, human_bones(J), HUMAN_LIMBS)
    # A slag core shows at the joints, split by the bolt that woke it.
    c = Clay((-1.1, -0.42, -0.01), (1.1, 0.45, 2.15), 0.011)
    c.limb([J["hips"], J["waist"], J["chest"], (0, -0.02, 1.7)], [0.2, 0.16, 0.24, 0.26], k=0.08)
    c.limb([(0.3, 0, 1.72), (-0.3, 0, 1.72)], [0.17, 0.17], k=0.08)
    c.limb([J["neck"], J["head"] + [0, 0, 0.08]], [0.13, 0.11], k=0.05)
    for k in (1, -1):
        g = lambda n: J[n] * [k, 1, 1]
        c.limb([g("shoulder"), g("elbow")], [0.15, 0.115], k=0.06)
        c.limb([g("elbow"), g("wrist")], [0.13, 0.13], k=0.05)
        c.limb([g("hip"), g("knee")], [0.17, 0.12], k=0.06)
        c.limb([g("knee"), g("ankle")], [0.12, 0.12], k=0.05)
        c.limb([g("ankle"), g("ball")], [0.11, 0.08], k=0.05)
    p = Part("core", *c.mesh(2, 1), 3400, reach=0.03)
    near, second, ident = cells(p.v, 9, 3)
    p.push(0.016 * ramp(second - near, 0, 0.25) + 0.008 * noise(p.v, 14, 3, 3))
    p.fill("262424", 0.85, 0, 0.5, 0.6, 9).tint("3f3833", ramp(noise(p.v, 6, 3, 3), 0, 0.4) * 0.6)
    live = ramp(noise(p.v, 3.0, 8, 2), -0.1, 0.12)
    crack = (1 - ramp(second - near, 0.008, 0.045)) * live
    p.tint("f4f8ff", crack).shine("bcd8ff", crack * 0.95)
    p.tint("8fa6c4", (1 - ramp(second - near, 0.04, 0.16)) * live * 0.4)
    p.skin = lambda x: human_like(rig, x, dict(hips=0.2, waist=0.15, chest=0.26, neck=0.12, head=0.1, clavicle=0.14, arm=0.12, fore=0.12, thigh=0.14, shin=0.11, foot=0.09), 0.03)
    parts = [p]
    group_ = {}
    n_ = [40]

    def seed():
        n_[0] += 1
        return n_[0]

    add = lambda bone, piece: group_.setdefault(bone, []).append(piece)

    def ring_plates(bone, a, b, count, radius, length, width, thick, start=0.0, seedy=0, only=None, lift=0.05):
        """Slabs standing around a limb, like the staves of a barrel."""
        a, b = A(a), A(b)
        m = frame(a, b, (0, -1, 0))
        r = np.random.default_rng(seedy + 7)
        for i in range(count):
            ang = start + i * 2 * math.pi / count + r.uniform(-0.12, 0.12)
            if only and not only(ang):
                continue
            out = m[:, 1] * math.cos(ang) + m[:, 2] * math.sin(ang)
            k = r.uniform(0.86, 1.14)
            add(bone, scale_plate(a + (b - a) * r.uniform(0.02, 0.14) + out * radius, out, b - a, length * k, width * r.uniform(0.9, 1.15), thick * k, seed(), lift=lift, blunt=r.uniform(0.35, 0.65)))

    # Chest and back: great overlapping slabs.
    for k in (1, -1):
        add("chest", chunk((0.21 * k, -0.2, 1.62), (0.225, 0.15, 0.2), (14, 0, -14 * k), seed()))
        add("chest", chunk((0.13 * k, -0.2, 1.36), (0.14, 0.12, 0.13), (-6, 0, -8 * k), seed()))
        add("chest", chunk((0.27 * k, 0.17, 1.7), (0.24, 0.17, 0.26), (-10, 0, 16 * k), seed()))
        add("chest", chunk((0.25 * k, -0.02, 1.42), (0.1, 0.16, 0.18), (0, 10 * k, 0), seed()))
        add("waist", chunk((0.14 * k, -0.12, 1.18), (0.1, 0.09, 0.085), (0, 0, -10 * k), seed()))
        add("hips", chunk((0.2 * k, -0.06, 1.0), (0.12, 0.16, 0.13), (0, 0, -20 * k), seed()))
        add("hips", chunk((0.14 * k, 0.2, 1.02), (0.15, 0.1, 0.14), (0, 0, 10 * k), seed()))
    add("chest", chunk((0.02, 0.21, 1.44), (0.19, 0.12, 0.2), (0, 0, 0), seed()))
    add("hips", scale_plate((0, -0.17, 1.04), (0, -1, 0.1), (0, 0, -1), 0.34, 0.24, 0.05, seed(), blunt=0.4))
    add("chest", chunk((0.0, -0.22, 1.55), (0.075, 0.07, 0.17), (0, 0, 0), seed(), 11))
    for k in (1, -1):
        add("chest", chunk((0.36 * k, -0.02, 1.86), (0.2, 0.2, 0.1), (0, 16 * k, 0), seed()))
        add("neck", chunk((0.13 * k, -0.06, 1.88), (0.09, 0.12, 0.12), (0, 0, 0), seed(), 11))

    # Head: small, low, heavy-browed, with one cold slot.
    H = J["head"]
    add("head", shard("skull", [H + A([x * k, y, z]) for k in (1, -1) for x, y, z in ((0.13, 0.12, 0.05), (0.14, -0.05, 0.13), (0.1, 0.06, 0.27), (0.06, -0.09, 0.28), (0.12, -0.12, 0.12), (0.07, -0.18, 0.13))] + [H + A([0, 0.0, 0.33])], 0.01, seed=seed()))
    add("head", shard("chin", [H + A([x * k, y, z]) for k in (1, -1) for x, y, z in ((0.11, -0.08, 0.055), (0.12, 0.04, 0.05), (0.09, -0.05, -0.06), (0.045, -0.16, 0.05), (0.04, -0.14, -0.07), (0.08, 0.06, -0.04))], 0.008, seed=seed()))
    eye = shard("eye", [H + A([x * k, y, z]) for k in (1, -1) for x, y, z in ((0.112, -0.07, 0.072), (0.112, -0.07, 0.098), (0.045, -0.142, 0.07), (0.045, -0.142, 0.095), (0.05, 0.0, 0.085))], 0.003, seed=3)
    side = np.abs(eye.v[:, 0])
    slit = ramp(side, 0.02, 0.035) * (1 - ramp(side, 0.09, 0.108))
    eye.fill("20242c", 0.3).tint("dcebff", slit).shine("a9ccff", slit)
    eye.skin = "head"
    parts.append(eye)
    for x, y, z, l in ((0.1, 0.05, 0.2, 0.2), (-0.1, 0.05, 0.2, 0.13), (0.03, 0.08, 0.27, 0.12)):
        add("head", crystal(H + [x, y, z], H + [x * 2.0, y + 0.1, z + l], 0.045, 5, seed(), 0.5))

    # Six-sided columns grow from the shoulders, one side far higher.
    rng = np.random.default_rng(5)
    for k, high in ((-1, 1.0), (1, 0.5)):
        s = "l" if k > 0 else "r"
        base = J["shoulder"] * [k, 1, 1]
        for i, (x, y, h) in enumerate(((0.0, 0.0, 0.62), (0.13, 0.03, 0.46), (-0.13, 0.03, 0.5), (0.06, 0.14, 0.52), (-0.07, 0.15, 0.62), (0.07, -0.12, 0.34), (-0.07, -0.12, 0.4), (0.2, -0.08, 0.24), (0.19, 0.13, 0.32))):
            if k > 0 and i in (4, 3):
                continue
            lean = A([0.24 * k + x * 0.5 * k, y * 0.6 + 0.12, 1.0])
            b_ = base + A([x * k, y, -0.02 - 0.3 * x])
            tip = b_ + norm(lean) * (h * high * rng.uniform(0.9, 1.1) + 0.12)
            add(f"clavicle_{s}", crystal(b_ - norm(lean) * 0.1, tip, 0.079, 6, seed(), 0.86, bevel=0.005))
        add(f"clavicle_{s}", chunk(base + [0.02 * k, -0.02, 0.0], (0.2, 0.21, 0.16), (0, 20 * k, 0), seed()))
    for s, k in (("l", 1), ("r", -1)):
        g = lambda n: J[n] * [k, 1, 1]
        big = 1.18 if k > 0 else 1.0
        ring_plates(f"arm_{s}", g("shoulder") * 0.75 + g("elbow") * 0.25, g("elbow"), 6, 0.115, 0.36, 0.17, 0.06, 0.3, 3 + k)
        add(f"fore_{s}", chunk(g("elbow") + [0.02 * k, 0.07, 0.0], (0.12, 0.11, 0.13), (0, 0, 0), seed()))
        ring_plates(f"fore_{s}", g("elbow") * 0.86 + g("wrist") * 0.14, g("wrist") * 1.1 - g("elbow") * 0.1, 8, 0.15 * big, 0.6 * big, 0.17 * big, 0.085 * big, 0.2, 11 + k, lift=0.1)
        add(f"hand_{s}", chunk(g("knuckle") * 0.55 + g("wrist") * 0.45, (0.17 * big, 0.19 * big, 0.14 * big), (0, 0, 0), seed()))
        for i in range(4):
            y = (i - 1.5) * 0.095 * big
            kn = g("knuckle") + [0.055 * k, y - 0.02, 0.02]
            add(f"hand_{s}", chunk(kn, (0.075 * big, 0.053 * big, 0.085 * big), (0, 14 * k, 0), seed(), 11))
            add(f"hand_{s}", chunk(kn + [-0.1 * k, 0.0, -0.06 * big], (0.075 * big, 0.049 * big, 0.055 * big), (0, -14 * k, 0), seed(), 11))
        add(f"hand_{s}", chunk(g("knuckle") + [-0.07 * k, -0.2 * big, 0.08], (0.058, 0.07, 0.1), (24, 0, 0), seed(), 11))
        ring_plates(f"thigh_{s}", g("hip") * 0.9 + g("knee") * 0.1 + [0.03 * k, 0, 0], g("knee"), 6, 0.135, 0.38, 0.19, 0.07, 0.5, 21 + k)
        add(f"shin_{s}", chunk(g("knee") + [0, -0.09, 0.02], (0.125, 0.09, 0.125), (0, 0, 0), seed()))
        ring_plates(f"shin_{s}", g("knee") * 0.8 + g("ankle") * 0.2, g("ankle") + [0, 0, -0.02], 7, 0.115, 0.36, 0.16, 0.075, 0.1, 31 + k, lift=0.08)
        add(f"foot_{s}", chunk(g("ball") + [0, 0.03, 0.045], (0.17, 0.21, 0.1), (0, 0, 0), seed()))
        for i in range(3):
            add(f"toes_{s}", chunk(g("toe") + [(i - 1) * 0.105, 0.03 - 0.03 * (1 - abs(i - 1)), 0.012], (0.062, 0.1, 0.062), (0, 0, -(i - 1) * 12), seed(), 11))
        add(f"foot_{s}", chunk(g("ankle") + [0, 0.12, -0.05], (0.11, 0.09, 0.09), (0, 0, 0), seed(), 11))
    for bone, items in group_.items():
        for i, q in enumerate(items):
            # Old frost and grit settle on the upper faces.
            q.fill("6f6c6a", 0.85, 0, 0.3, 0.4, 9, mask=ramp(q.n[:, 2] + 0.5 * noise(q.v, 9, i, 3), 0.75, 1.15) * 0.7)
            q.low = (np.array(q.low[0]) * [1, 1, 1], *q.low[1:])
        g = merge("glass_" + bone, items, skin=bone, reach=0.016)
        g.sharp = 24
        if bone in ("chest", "clavicle_r", "fore_l"):
            veins(g, 4, 3.0, 0.014, ramp(noise(g.v, 2.2, 5), 0.08, 0.3))
        parts.append(g.wash(1.15, 0.6, 0.3, 0.8))

    arms = lambda a, f: dict(arm_l=(a[0], -a[1], -a[2]), arm_r=a, fore_l=(f[0], -f[1], -f[2]), fore_r=f)
    stance = dict(move=(0, 0, -0.03), hips=(3, 0, 0), waist=(3, 0, 0), chest=(6, 0, 0), neck=(0, 0, 0), head=(-6, 0, 0), foot_l=(0.02, -0.08, 0), foot_r=(-0.02, 0.08, 0), **arms((-6, 0, 0), (-16, 0, 0)))
    stance["foot_l~"], stance["foot_r~"] = (0, 0, 10), (0, 0, -14)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add_ = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add_("move", (0.02 * math.sin(w), 0, 0.007 * math.sin(2 * w)))
        add_("hips", (0, 1.6 * math.sin(w), 1.2 * math.sin(w)))
        add_("chest", (1.8 * math.sin(2 * w - 0.5), -1.2 * math.sin(w), 2.2 * math.sin(w - 0.3)))
        add_("head", (1.5 * math.sin(2 * w - 1), 0, 8 * math.sin(w - 0.6)))
        for s, k in (("l", 1), ("r", -1)):
            add_("arm_" + s, (2.6 * math.sin(2 * w - 1), -1.6 * k * math.sin(2 * w - 0.6), 0))
            add_("fore_" + s, (3.2 * math.sin(2 * w - 1.5), 0, 0))
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    # A hammer blow with the heavy left fist. All of the weight goes into it.
    attack = keyed(0.9, {
        0.22: dict(move=(-0.05, 0.12, -0.08), hips=(-2, 0, 18), waist=(-3, 0, 8), chest=(-10, 0, 24), head=(2, 0, -36), arm_l=(-70, -44, 0), fore_l=(-74, 0, 0), arm_r=(-30, 0, 0), fore_r=(-30, 0, 0)),
        0.34: dict(move=(-0.05, 0.13, -0.06), hips=(-4, 0, 20), chest=(-14, 0, 26), head=(4, 0, -40), arm_l=(-116, -40, 0), fore_l=(-66, 0, 0), foot_l=(0.02, -0.12, 0.05)),
        0.45: dict(move=(0.03, -0.2, -0.17), hips=(14, 0, -10), waist=(12, 0, -4), chest=(22, 0, -14), head=(-24, 0, 18), arm_l=(-74, -6, -6), fore_l=(-8, 0, 0), arm_r=(24, 14, 0), foot_l=(0.03, -0.32, 0)),
        0.53: dict(move=(0.03, -0.2, -0.2), hips=(16, 0, -14), chest=(28, 0, -20), head=(-28, 0, 24), arm_l=(-52, -2, -8), fore_l=(-14, 0, 0), arm_r=(28, 16, 0), foot_l=(0.03, -0.32, 0)),
        0.62: dict(move=(0.02, -0.18, -0.17), hips=(14, 0, -12), chest=(24, 0, -16), arm_l=(-56, -4, -6), foot_l=(0.03, -0.32, 0)),
        0.76: dict(move=(0, -0.06, -0.06), hips=(6, 0, -3), chest=(10, 0, -4), foot_l=(0.02, -0.16, 0.04)),
    }, rest)
    guard = arms((-58, -10, 46), (-94, 0, 40))
    special = keyed(1.2, {
        0.2: dict(move=(0, 0.02, 0.0), hips=(-2, 0, 0), chest=(-8, 0, 0), head=(-6, 0, 0), **arms((-34, 40, 0), (-60, 0, 0))),
        0.34: dict(move=(0, 0.06, -0.15), hips=(8, 0, 0), waist=(8, 0, 0), chest=(14, 0, 0), neck=(8, 0, 0), head=(10, 0, 0), foot_l=(0.06, -0.1, 0), foot_r=(-0.06, 0.12, 0), **guard),
        0.4: dict(move=(0, 0.06, -0.12), chest=(11, 0, 0), foot_l=(0.06, -0.1, 0), foot_r=(-0.06, 0.12, 0), **arms((-56, -8, 44), (-92, 0, 38))),
        0.52: dict(move=(0, 0.16, -0.22), hips=(12, 0, -10), waist=(8, 0, -4), chest=(16, 0, -10), head=(4, 0, 14), foot_l=(0.06, -0.1, 0), foot_r=(-0.06, 0.12, 0), **guard),
        0.7: dict(move=(0, -0.34, -0.12), hips=(14, 0, 10), waist=(6, 0, 4), chest=(8, 0, 10), neck=(-2, 0, 0), head=(-14, 0, -14), foot_l=(0.05, -0.44, 0), foot_r=(-0.06, 0.12, 0), **arms((-84, -8, 34), (-62, 0, 34))),
        0.79: dict(move=(0, -0.35, -0.15), hips=(16, 0, 12), chest=(12, 0, 12), head=(-16, 0, -16), foot_l=(0.05, -0.44, 0), foot_r=(-0.06, 0.12, 0), **arms((-76, -4, 30), (-68, 0, 30))),
        0.9: dict(move=(0, -0.3, -0.12), hips=(12, 0, 8), chest=(10, 0, 8), foot_l=(0.05, -0.44, 0), foot_r=(-0.06, 0.12, 0), **arms((-60, 4, 24), (-66, 0, 20))),
        1.05: dict(move=(0, -0.1, -0.03), hips=(5, 0, 2), chest=(7, 0, 2), foot_l=(0.03, -0.2, 0.05), foot_r=(-0.03, 0.1, 0)),
    }, rest)
    hurt = keyed(0.45, {
        0.1: dict(move=(0.02, 0.08, -0.02), hips=(-4, 0, 6), chest=(-10, 0, 12), head=(-10, 8, 6), arm_l=(-14, -14, 0), arm_r=(0, 16, 0), foot_r=(-0.02, 0.15, 0)),
        0.23: dict(move=(0.02, 0.06, -0.06), hips=(6, 0, 3), chest=(12, 0, 4), head=(0, 0, 0), foot_r=(-0.02, 0.15, 0)),
    }, rest)
    dodge = keyed(0.5, {
        0.09: dict(move=(0.04, 0, -0.09), hips=(4, -3, 0)),
        0.24: dict(move=(-0.24, 0.1, -0.05), hips=(0, -7, 26), waist=(0, -4, 6), chest=(2, -5, 24), head=(-4, 6, -34), arm_l=(-40, 6, 0), fore_l=(-40, 0, 0), arm_r=(10, 12, 0), foot_l=(-0.12, -0.02, 0.08), foot_r=(-0.28, 0.16, 0)),
        0.35: dict(move=(-0.25, 0.09, -0.12), hips=(6, 3, 14), chest=(10, 0, 12), head=(-6, 0, -18), foot_l=(-0.14, -0.06, 0), foot_r=(-0.28, 0.16, 0)),
    }, rest)
    fall = crumple(rest, 1.45, 0.94, last=dict(arm_l=(-158, -46, 0), arm_r=(-150, 60, 0), fore_l=(-16, 0, 0), fore_r=(-24, 0, 0), hand_r=(0, 0, 0)))
    for q in parts:
        q.soft = q.name in ("glass_clavicle_r", "glass_clavicle_l", "eye")
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 2.45, width=2.4, closeups=[((0, -0.15, 1.85), 25, 3.6), ((0, 0, 1.35), 35, 6.4), ((0, 0, 1.4), 205, 6.6)])


# Storm drake ---------------------------------------------------------------
def drake(name):
    P = {k: A(v, float) for k, v in dict(
        shoulder=(0.24, -0.26, 1.14), elbow=(0.5, 0.16, 0.95), wrist=(0.56, -0.3, 0.34), palm=(0.585, -0.42, 0.07), claw=(0.6, -0.56, 0.03),
        hip=(0.17, 0.5, 0.98), knee=(0.29, 0.26, 0.62), hock=(0.27, 0.66, 0.34), foot=(0.3, 0.52, 0.06), toe=(0.315, 0.34, 0.03),
    ).items()}
    spars = [
        [P["wrist"] + [0.02, 0.0, 0.0], A([0.78, 0.18, 1.16]), A([0.86, 0.7, 1.84])],
        [P["wrist"] + [0.02, 0.02, 0.0], A([0.76, 0.36, 0.92]), A([0.94, 1.08, 1.34])],
        [P["wrist"] + [0.015, 0.03, -0.01], A([0.66, 0.4, 0.62]), A([0.78, 1.14, 0.78])],
    ]
    bones = [
        ("loin", None, (0, 0.3, 1.1), (0, 0.06, 1.13)),
        ("chest", "loin", (0, 0.06, 1.13), (0, -0.34, 1.16)),
        ("rump", "loin", (0, 0.32, 1.1), (0, 0.62, 1.02)),
        ("neck0", "chest", (0, -0.36, 1.2), (0, -0.56, 1.42)),
        ("neck1", "neck0", (0, -0.56, 1.42), (0, -0.68, 1.65)),
        ("neck2", "neck1", (0, -0.68, 1.65), (0, -0.82, 1.79)),
        ("head", "neck2", (0, -0.82, 1.79), (0, -1.28, 1.68)),
        ("jaw", "head", (0, -0.89, 1.725), (0, -1.24, 1.58)),
    ]
    tail = [A(x) for x in ((0, 0.62, 1.02), (0, 0.88, 0.92), (0, 1.14, 0.78), (0, 1.4, 0.64), (0, 1.66, 0.56), (0, 1.9, 0.58))]
    for i in range(5):
        bones.append((f"tail{i}", f"tail{i-1}" if i else "rump", tail[i], tail[i + 1]))
    limbs = []
    for s, k in (("l", 1), ("r", -1)):
        q = {n: v * [k, 1, 1] for n, v in P.items()}
        bones += [
            (f"hum_{s}", "chest", q["shoulder"], q["elbow"]),
            (f"rad_{s}", f"hum_{s}", q["elbow"], q["wrist"]),
            (f"can_{s}", f"rad_{s}", q["wrist"], q["palm"]),
            (f"paw_{s}", f"can_{s}", q["palm"], q["claw"]),
            (f"fem_{s}", "rump", q["hip"], q["knee"]),
            (f"tib_{s}", f"fem_{s}", q["knee"], q["hock"]),
            (f"met_{s}", f"tib_{s}", q["hock"], q["foot"]),
            (f"pad_{s}", f"met_{s}", q["foot"], q["toe"]),
        ]
        for i, sp in enumerate(spars):
            a, b, c_ = (x * [k, 1, 1] for x in sp)
            bones += [(f"spar{i}_{s}", f"rad_{s}", a, b), (f"tip{i}_{s}", f"spar{i}_{s}", b, c_)]
        limbs += [
            dict(name=f"fore{s}", upper=f"hum_{s}", lower=f"rad_{s}", mid=f"can_{s}", end=f"paw_{s}", pole=(0.45 * k, 1, 0.25)),
            dict(name=f"hind{s}", upper=f"fem_{s}", lower=f"tib_{s}", mid=f"met_{s}", end=f"pad_{s}", pole=(0.3 * k, -1, 0.1)),
        ]
    springs = [dict(bones=[f"tail{i}" for i in range(5)], stiff=16, damp=5)]
    springs += [dict(bones=[f"tip{i}_{s}"], stiff=22, damp=4, limit=30) for i in range(3) for s in "lr"]
    rig = Rig(name, bones, limbs, springs)

    spine = spline([(0, -0.86, 1.8), (0, -0.74, 1.74), (0, -0.62, 1.54), (0, -0.48, 1.33), (0, -0.3, 1.22), (0, 0.0, 1.17), (0, 0.32, 1.12), *tail], 90)
    c = Clay((-0.78, -0.72, -0.01), (0.78, 1.98, 1.92), 0.0095)
    c.limb([(0, -0.3, 1.1), (0, -0.05, 1.08), (0, 0.3, 1.08), (0, 0.52, 1.03)], [0.215, 0.23, 0.17, 0.165], k=0.06)
    c.ball((0, -0.24, 0.98), (0.15, 0.26, 0.17), turn(-12), k=0.09)
    c.limb([(0, -0.3, 1.16), (0, -0.48, 1.32), (0, -0.6, 1.5), (0, -0.7, 1.69), (0, -0.84, 1.8)], [0.17, 0.125, 0.1, 0.09, 0.085], k=0.06)
    c.limb([(0, 0.5, 1.03), *tail], [0.16, 0.125, 0.09, 0.066, 0.046, 0.03, 0.012], k=0.05)
    for k in (1, -1):
        g = lambda n, x=0, y=0, z=0: P[n] * [k, 1, 1] + [x * k, y, z]
        mix = lambda a, b, t: g(a) * (1 - t) + g(b) * t
        c.ball(g("shoulder", -0.05, -0.02, -0.02), (0.13, 0.17, 0.16), k=0.07)
        c.limb([g("shoulder", -0.02), mix("shoulder", "elbow", 0.45), g("elbow")], [0.115, 0.09, 0.058], k=0.05)
        c.limb([(0.12 * k, -0.28, 1.0), mix("shoulder", "elbow", 0.5) + [0, 0, -0.04]], [0.1, 0.05], k=0.07)
        c.limb([g("elbow"), mix("elbow", "wrist", 0.3), mix("elbow", "wrist", 0.75), g("wrist")], [0.056, 0.075, 0.046, 0.05], k=0.03)
        c.limb([g("wrist"), g("palm")], [0.05, 0.05], k=0.02)
        for x, y in ((0.5, -0.52), (0.6, -0.57), (0.69, -0.5)):
            c.limb([g("palm"), g("palm") * 0.4 + A([x * k, y, 0.03]) * 0.6 + [0, 0, 0.03], (x * k, y, 0.03)], [0.04, 0.03, 0.019], k=0.02)
        c.limb([g("hip", -0.02), mix("hip", "knee", 0.4) + [0.01 * k, 0, 0.0], g("knee")], [0.17, 0.135, 0.075], k=0.07)
        c.limb([g("knee"), mix("knee", "hock", 0.35) + [0, 0.02, 0.01], g("hock")], [0.073, 0.082, 0.042], k=0.03)
        c.limb([g("hock"), g("hock", 0, 0.07, 0.04)], [0.04, 0.024], k=0.02)
        c.limb([g("hock"), g("foot")], [0.042, 0.047], k=0.02)
        for x, y in ((0.22, 0.33), (0.315, 0.28), (0.4, 0.35)):
            c.limb([g("foot"), g("foot") * 0.42 + A([x * k, y, 0.03]) * 0.58 + [0, 0, 0.032], (x * k, y, 0.028)], [0.042, 0.031, 0.02], k=0.02)
    p = Part("body", *c.mesh(2, 1), 6400, reach=0.02)
    segs = list(zip(spine[:-9:9, :3], spine[9::9, :3]))
    for k in (1, -1):
        segs += [(P[a] * [k, 1, 1], P[b] * [k, 1, 1]) for a, b in (("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "claw"), ("hip", "knee"), ("knee", "hock"), ("hock", "toe"))]
    q, which = fibers(p.v, segs, 0.16)
    near_s = np.argmin(np.linalg.norm(p.v[:, None] - spine[None, ::3], axis=2), 1) * 3
    under = p.v[:, 2] - spine[near_s, 2]
    trunk = np.abs(p.v[:, 0]) < 0.24
    belly = ramp(-under, 0.03, 0.12) * trunk * ramp(-np.abs(p.v[:, 0]), -0.13, -0.07) * ramp(-np.abs(p.n[:, 0]), -0.8, -0.4)
    near, second, ident = cells(q * [1, 1, 0.62], 24, 3)
    scale_ = ramp(second - near, 0.04, 0.3)
    fold_ = np.sin(near_s / 90 * 230)
    p.push(0.009 * scale_ * (1 - belly) + belly * 0.007 * np.abs(fold_) + 0.006 * noise(p.v, 8, 4, 2))
    cav = p.curve(16)
    p.fill("414a55", 0.5, 0, 0.6, 0.2, 9).tint("2a3039", ramp(noise(p.v, 4, 3, 3), 0.0, 0.35) * 0.75).tint("6a7480", ident * 0.35 * (1 - belly))
    p.tint("1d2127", (1 - scale_) * (1 - belly) * 0.75)
    p.fill("9a8a70", 0.65, 0, 0.3, 0.2, 7, mask=belly * 0.95).tint("5b4c3e", belly * ramp(-np.abs(fold_), -0.45, -0.1) * 0.9)
    p.tint("1c2026", ramp(-cav, 0.2, 1.0) * 0.6)
    p.tint("7f8b97", ramp(p.n[:, 2], 0.5, 1.0) * 0.25)
    # Charge gathers between the scales of the throat and breast.
    live = ramp(-p.v[:, 1], 0.2, 0.42) * ramp(p.v[:, 2], 0.9, 1.1) * trunk * (1 - belly) * ramp(-under, -0.02, 0.05) * ramp(noise(p.v, 7, 9, 2), -0.1, 0.25)
    spark = (1 - ramp(second - near, 0.02, 0.09)) * live
    p.tint("e4eeff", spark).shine("a9ccff", spark * 0.9)
    p.wash(1.2, 0.55, 0.25, 0.6)
    radii = dict(loin=0.2, chest=0.2, rump=0.16, neck0=0.12, neck1=0.09, neck2=0.08, head=0.08, tail0=0.1, tail1=0.08, tail2=0.06, tail3=0.04, tail4=0.02)
    for s in "lr":
        radii.update({f"hum_{s}": 0.09, f"rad_{s}": 0.06, f"can_{s}": 0.05, f"paw_{s}": 0.04, f"fem_{s}": 0.13, f"tib_{s}": 0.07, f"met_{s}": 0.045, f"pad_{s}": 0.04})

    def body_skin(x):
        out = np.zeros((len(x), len(rig.names)))
        for o, m in (("_r", x[:, 0] >= 0), ("_l", x[:, 0] < 0)):
            if m.any():
                out[m] = rig.skin(x[m], {n: r_ for n, r_ in radii.items() if not n.endswith(o)}, k=0.035)
        return out

    p.skin = body_skin
    parts = [p]

    # Head: a long hooked beak of a snout, heavy brows and a deep jaw.
    H = A([0, -0.84, 1.79])
    at = lambda x, y, z: H + A([x, y, z])
    c = Clay(H - A([0.2, 0.62, 0.26]), H + A([0.2, 0.2, 0.24]), 0.0052)
    c.ball(at(0, -0.04, 0.01), (0.1, 0.13, 0.095), turn(12), k=0.03)
    c.limb([at(0, -0.1, 0.01), at(0, -0.26, -0.03), at(0, -0.41, -0.075), at(0, -0.475, -0.115)], [0.088, 0.064, 0.05, 0.02], k=0.03)
    c.limb([at(0, -0.12, 0.075), at(0, -0.28, 0.02), at(0, -0.42, -0.045)], [0.03, 0.024, 0.022], k=0.03)
    for k in (1, -1):
        c.limb([at(0.055 * k, 0.03, 0.075), at(0.085 * k, -0.08, 0.075), at(0.055 * k, -0.18, 0.03)], [0.026, 0.032, 0.014], k=0.022)
        c.limb([at(0.085 * k, 0.02, -0.03), at(0.08 * k, -0.12, -0.045), at(0.05 * k, -0.3, -0.08)], [0.036, 0.026, 0.02], k=0.025)
        c.ball(at(0.083 * k, -0.115, 0.022), (0.022, 0.034, 0.021), turn(18), k=0.012, op="cut")
        c.ball(at(0.03 * k, -0.425, -0.055), (0.013, 0.021, 0.011), turn(20), k=0.008, op="cut")
        c.ball(at(0.095 * k, 0.045, -0.02), (0.012, 0.035, 0.03), k=0.012, op="cut")
    hd = Part("head", *c.mesh(1, 1), 2100, skin="head", reach=0.012)
    c = Clay(H - A([0.2, 0.62, 0.34]), H + A([0.2, 0.2, 0.1]), 0.0052)
    for k in (1, -1):
        c.limb([at(0.08 * k, -0.02, -0.065), at(0.066 * k, -0.18, -0.115), at(0.032 * k, -0.37, -0.165)], [0.04, 0.032, 0.022], k=0.03)
    c.limb([at(0, -0.06, -0.105), at(0, -0.24, -0.14), at(0, -0.4, -0.175)], [0.05, 0.036, 0.026], k=0.03, flat=((0, 0, 1), 0.6))
    c.limb([at(0, -0.36, -0.185), at(0, -0.33, -0.24)], [0.02, 0.006], k=0.02)
    jw = Part("jaw", *c.mesh(1, 1), 900, skin="jaw", reach=0.012)
    for h, sd in ((hd, 3), (jw, 5)):
        n0, n1, idn = cells(h.v, 34, sd)
        sc = ramp(n1 - n0, 0.05, 0.3)
        h.push(0.0035 * sc + 0.003 * noise(h.v, 20, sd, 2))
        cv_ = h.curve(10)
        h.fill("414a55", 0.45, 0, 0.7, 0.15, 9).tint("272d35", ramp(noise(h.v, 9, sd, 3), 0, 0.35) * 0.7).tint("6a7480", idn * 0.3).tint("1c2026", (1 - sc) * 0.7 + ramp(-cv_, 0.2, 1) * 0.5).tint("8b97a3", ramp(cv_, 0.4, 1.2) * 0.5)
        h.detail = 1.5
    inside = ramp(jw.n[:, 2], 0.5, 0.85) * ramp(-np.abs(jw.v[:, 0]), -0.06, -0.03)
    jw.fill("4b2024", 0.35, 0, 0.2, 0.1, 6, mask=inside)
    hd.fill("3a1a1e", 0.4, 0, 0.2, 0.1, 6, mask=ramp(-hd.n[:, 2], 0.6, 0.9) * ramp(-np.abs(hd.v[:, 0]), -0.05, -0.03) * (hd.v[:, 1] < H[1] - 0.05))
    for k in (1, -1):
        hd.tint("0d0e11", spot(hd.v, at(0.085 * k, -0.118, 0.022), 0.03))
    parts += [hd.wash(1.2, 0.6, 0), jw.wash(1.2, 0.6, 0)]
    eyes, up_t, lo_t = [], [], []
    for k in (1, -1):
        c0 = at(0.071 * k, -0.115, 0.022)
        c = Clay(c0 - 0.04, c0 + 0.04, 0.004)
        c.ball(c0, 0.0235)
        e = Part("eye", *c.mesh(1), 90)
        d = norm(e.v - c0)
        to = d @ norm([0.8 * k, -0.6, 0.05])
        e.fill("20242a", 0.1).tint("d8e6ff", ramp(to, 0.74, 0.86))
        slit = ramp(-np.abs((e.v - c0) @ norm([0.6 * k, 0.8, 0.0])), -0.0045, -0.0025) * (to > 0.6)
        e.tint("0a0c10", slit).shine("a9ccff", ramp(to, 0.74, 0.86) * (1 - slit) * 0.9)
        eyes.append(e)
        for i in range(8):
            u = i / 7
            l = (0.055, 0.075, 0.045, 0.05, 0.062, 0.04, 0.045, 0.034)[i]
            a = at((0.024 + 0.045 * u) * k, -0.445 + 0.3 * u, -0.115 + 0.055 * u)
            up_t.append(thorn("t", a, (0.12 * k, -0.12, -1), l, l * 0.2, bend=(0, 0.25, 0)))
            a = at((0.018 + 0.045 * u) * k, -0.4 + 0.3 * u, -0.155 + 0.05 * u)
            lo_t.append(thorn("t", a, (0.14 * k, -0.1, 1), l * 0.85, l * 0.19, bend=(0, 0.22, 0)))
    parts.append(merge("eyes", eyes, skin="head"))
    for ts, b in ((up_t, "head"), (lo_t, "jaw")):
        for x in ts:
            x.fill("c9bc9c", 0.3, 0, 0.4, 0.05, 6).tint("5a4a38", 1 - ramp(x.along, 0.15, 0.55))
        parts.append(merge("teeth", ts, skin=b))

    # Glass horns, back crest and claws: where the lightning keeps striking it.
    glassy = {}
    add = lambda bone, piece: glassy.setdefault(bone, []).append(piece)
    n_ = [80]

    def seed():
        n_[0] += 1
        return n_[0]

    for k in (1, -1):
        horn = [at(0.062 * k, 0.03, 0.08), at(0.1 * k, 0.16, 0.13), at(0.13 * k, 0.32, 0.12), at(0.14 * k, 0.46, 0.17)]
        for a, b, w in zip(horn[:-1], horn[1:], (0.036, 0.029, 0.019)):
            add("head", crystal(a - (b - a) * 0.12, b + (b - a) * 0.14, w, 6, seed(), 0.72))
        for (x, y, z), (x2, y2, z2), w in (((0.09, 0.03, 0.02), (0.18, 0.22, 0.03), 0.022), ((0.088, 0.02, -0.04), (0.15, 0.17, -0.07), 0.018), ((0.08, -0.08, 0.09), (0.11, 0.0, 0.15), 0.016)):
            add("head", crystal(at(x * k, y, z), at(x2 * k, y2, z2), w, 5, seed(), 0.35))
        for x, y in ((0.5, -0.52), (0.6, -0.57), (0.69, -0.5)):
            d = norm(A([x - 0.585, y + 0.4, 0]))
            add("paw_" + ("l" if k > 0 else "r"), crystal(A([x * k, y, 0.035]) - d * [k, 1, 1] * 0.02, A([x * k, y, 0.004]) + d * [k, 1, 1] * 0.09, 0.02, 5, seed(), 0.25))
        for x, y in ((0.22, 0.33), (0.315, 0.28), (0.4, 0.35)):
            d = norm(A([x - 0.3, y - 0.52, 0]))
            add("pad_" + ("l" if k > 0 else "r"), crystal(A([x * k, y, 0.035]) - d * [k, 1, 1] * 0.02, A([x * k, y, 0.004]) + d * [k, 1, 1] * 0.09, 0.021, 5, seed(), 0.25))
        add("can_" + ("l" if k > 0 else "r"), crystal(P["wrist"] * [k, 1, 1] + [0, -0.03, 0.02], P["wrist"] * [k, 1, 1] + [0.05 * k, -0.17, 0.12], 0.025, 5, seed(), 0.3))
    add("jaw", crystal(at(0, -0.36, -0.2), at(0, -0.29, -0.3), 0.018, 5, seed(), 0.3))
    t_, _, _ = frames(spine)
    r_ = np.random.default_rng(3)
    for i in range(24):
        u = i / 23
        j = int(6 + u * 80)
        x = spine[j]
        up = norm(np.cross([1, 0, 0], t_[j]))
        up = up if up @ A([0, 0.35, 1]) > 0 else -up
        surf = p.v[np.argmax((p.v - x) @ up - 9 * np.linalg.norm(np.cross(p.v - x, up), axis=1))]
        l = (0.12 + 0.17 * math.exp(-(((u - 0.32) / 0.14) ** 2)) + 0.05 * (i % 3 == 0)) * (1 - 0.5 * ramp(u, 0.6, 1))
        y = x[1]
        bone = "neck2" if j < 14 else "neck1" if j < 22 else "neck0" if j < 31 else "chest" if y < 0.06 else "loin" if y < 0.32 else "rump" if y < 0.62 else f"tail{min(4, int(np.searchsorted([z[1] for z in tail], y) - 1))}"
        add(bone, crystal(surf - up * 0.03, surf + up * l * 0.8 + t_[j] * l * 0.65 + [r_.uniform(-0.03, 0.03), 0, 0], 0.036 * (1 - 0.45 * u), 5, seed(), 0.4, flat=0.5, face=(1, 0, 0)))
    for i in range(3):
        a = [0, 0.5, 1.0][i] * 2.2
        add("tail4", crystal(tail[5] - [0, 0.06, 0], tail[5] + [0.11 * math.cos(a) - 0.02, 0.2 - 0.04 * i, 0.12 * math.sin(a)], 0.024, 5, seed(), 0.4))
    for bone, items in glassy.items():
        g = merge("glass_" + bone, items, skin=bone, reach=0.012)
        g.sharp = 24
        parts.append(g)

    # Wings, half folded: spars of bone with smoke-colored skin between them.
    def spar_skin(x, i, s, k):
        """Bones and skin of a wing finger share this, so they stay together."""
        w = rig.skin(x, [f"spar{i}_{s}", f"tip{i}_{s}"], k=0.05)
        free = ramp(np.linalg.norm(x - P["wrist"] * [k, 1, 1], axis=1), 0.02, 0.13)[:, None]
        root = np.eye(len(rig.names))[rig.index[f"rad_{s}"]]
        return w * free + root * (1 - free)

    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        curves = []
        sparts = []
        for i, sp in enumerate(spars):
            a, b, e = (x * m for x in sp)
            pts = [a, a * 0.5 + b * 0.5 + [0.03 * k, 0, 0.03], b, b * 0.5 + e * 0.5 + [0.03 * k, 0.03, 0.03], e]
            curves.append(spline(pts, 40))
            c_ = cord("spar", pts, [0.032, 0.025, 0.03, 0.018, 0.005], hi=14, lo=6, step=0.014, lostep=0.13, rough=0.15, seed=i)
            c_.fill("343b45", 0.5, 0, 0.6, 0.25, 9).tint("6a7480", ramp(noise(c_.v, 12, i, 2), 0, 0.4) * 0.5)
            c_.skin = spar_skin(c_.v, i, s, k)
            sparts.append(c_)
            nail = crystal(e - norm(e - b) * 0.02, e + norm(e - b) * 0.09, 0.014, 5, seed(), 0.3)
            nail.skin = np.repeat(np.eye(len(rig.names))[[rig.index[f"tip{i}_{s}"]]], len(nail.v), 0)
            sparts.append(nail)
        parts.append(merge("spars_" + s, sparts, reach=0.012))
        flank = spline([P["wrist"] * m, P["elbow"] * m + [0.02 * k, 0.02, -0.06], (0.23 * k, 0.32, 0.98), (0.17 * k, 0.66, 0.9)], 40)
        curves.append(flank)
        for i in range(3):
            a, b = curves[i], curves[i + 1]
            # The free edge hangs between the tips in a hollow curve.
            def web(u, w, a=a, b=b, i=i):
                hollow = 1 - (0.2 if i < 2 else 0.26) * np.sin(np.pi * w)
                z = np.clip(u * hollow, 0, 1) * 39
                j = np.clip(z.astype(int), 0, 38)
                f_ = (z - j)[:, None]
                pa, pb = a[j] * (1 - f_) + a[j + 1] * f_, b[j] * (1 - f_) + b[j + 1] * f_
                q = pa * (1 - w[:, None]) + pb * w[:, None]
                bulge = np.sin(np.pi * w) * u * 0.1
                return q + np.outer(bulge, [0.8 * k, 0.1, -0.25])

            mv, mf, mu, mw = sheet(web, 34, 16)
            holes = lambda u, w, i=i: np.maximum(u - 0.985 - 0.1 * noise(np.stack([w * 5, 0 * u + i, 0 * u], -1), 1.6, 5 + i, 3) , noise(np.stack([u * 5, w * 4, 0 * u + i], -1), 1.7, 21 + i, 2) - 0.56 - 0.3 * (1 - ramp(u, 0.5, 0.8))) * 0.5
            wing = cloth(f"web{i}_{s}", mv, mf, mu, mw, holes, tris=420, wrinkle=0.002, seed=i)
            vein_ = ramp(-np.abs(noise(np.stack([wing.u * 9, wing.w * 3.2, 0 * wing.u + i], -1), 1.2, 3, 2)), -0.05, -0.01) * (1 - wing.u * 0.4)
            wing.push(0.004 * vein_)
            wing.fill("55463f", 0.55, 0, 0.3, 0.2, 8).tint("8a6b50", ramp(np.sin(np.pi * wing.w) * wing.u, 0.25, 0.85) * 0.7)
            wing.tint("2c2a2e", ramp(-np.minimum(wing.w, 1 - wing.w), -0.16, 0.0) * 0.8 + ramp(-wing.u, -0.35, 0.0) * 0.5).tint("2a201f", vein_ * 0.75)
            wing.tint("241f20", ramp(holes(wing.u, wing.w), -0.04, 0) * 0.8)

            def web_skin(x, i=i, s=s, k=k):
                left = spar_skin(x, i, s, k)
                right_ = spar_skin(x, i + 1, s, k) if i < 2 else rig.skin(x, dict([(f"rad_{s}", 0.0), (f"hum_{s}", 0.0), ("chest", 0.12), ("loin", 0.14), ("rump", 0.12)]), k=0.05)
                da = np.min(np.linalg.norm(x[:, None] - curves[i][None], axis=2), 1)
                db = np.min(np.linalg.norm(x[:, None] - curves[i + 1][None], axis=2), 1)
                t = (da / (da + db + 1e-6))[:, None]
                return left * (1 - t) + right_ * t

            wing.skin = web_skin
            wing.soft = True
            parts.append(wing.wash(1.12, 0.75, 0))

    LEGS = ("forel", "forer", "hindl", "hindr")

    def fan(a, b=None, tip=0):
        """Opens both wings by an angle. Negative folds them."""
        out = {}
        for s, k, z in (("l", 1, a), ("r", -1, a if b is None else b)):
            for i in range(3):
                e = z * (1 - 0.32 * i)
                out[f"spar{i}_{s}"] = (-e * 0.75, e * 0.35 * k, e * 0.5 * -k)
                out[f"tip{i}_{s}"] = (-tip * (1 - 0.2 * i), 0, 0)
        return out

    stance = dict(move=(0, 0, -0.04), neck0=(4, 0, 0), neck1=(2, 0, 0), head=(4, 0, 0), jaw=(-4, 0, 0), forel=(0.02, -0.05, 0), forer=(-0.02, 0.06, 0), hindl=(0.02, 0.06, 0), hindr=(-0.02, -0.06, 0), **fan(0))

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add_ = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add_("move", (0.012 * math.sin(w), 0, 0.012 * math.sin(2 * w)))
        add_("chest", (1.6 * math.sin(2 * w - 0.4), 0, 2 * math.sin(w)))
        for i, l in enumerate(("neck0", "neck1", "neck2")):
            add_(l, (3 * math.sin(2 * w - 0.6 - 0.5 * i), 0, 6 * math.sin(w - 0.4 - 0.4 * i)))
        snap = ramp(t, 1.9, 1.98) - ramp(t, 2.02, 2.14)
        add_("head", (-5 * math.sin(2 * w - 1.8), 6 * math.sin(w - 1), 3 * math.sin(w - 1.4)))
        add_("jaw", (2 + 3 * math.sin(2 * w) + 16 * snap, 0, 0))
        for n, x in fan(3 * math.sin(2 * w - 0.8), tip=4 * math.sin(2 * w - 1.5)).items():
            add_(n, x)
        add_("tail0", (2 * math.sin(2 * w), 0, 8 * math.sin(w - 0.5)))
        add_("tail1", (0, 0, 9 * math.sin(w - 1.1)))
        add_("tail2", (0, 0, 9 * math.sin(w - 1.7)))
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    coil = dict(move=(0, 0.16, -0.1), loin=(-3, 0, 0), chest=(-6, 0, 0), neck0=(-34, 0, 0), neck1=(-4, 0, 0), neck2=(26, 0, 0), head=(24, 0, 0), jaw=(6, 0, 0))
    strike = lambda y, side, roll: dict(move=(0, y, -0.06), loin=(2, 0, 0), chest=(6, 0, side * 0.3), neck0=(34, 0, side), neck1=(24, 0, side), neck2=(-18, 0, side * 0.5), head=(-34, roll, 0), jaw=(-14, 0, 0))
    ahead = dict(forel=(0.04, -0.34, 0), forer=(-0.04, -0.16, 0))
    attack = keyed(0.9, {
        0.22: dict(**coil, **fan(16, tip=10)),
        0.34: dict(**{**coil, "neck0": (-30, 0, 0), "head": (6, 0, 0), "jaw": (34, 0, 0)}, forel=(0.03, -0.12, 0.14), **fan(24, tip=16)),
        0.45: dict(**strike(-0.26, 0, 0), **ahead, **fan(-8, tip=-18), tail0=(12, 0, 0)),
        0.54: dict(**strike(-0.26, 10, 18), **ahead, **fan(-6, tip=-8)),
        0.64: dict(**{**strike(-0.2, -10, -14), "jaw": (-12, 0, 0)}, **ahead, **fan(2)),
        0.77: dict(move=(0, -0.06, -0.02), neck0=(4, 0, 0), neck1=(4, 0, 0), jaw=(4, 0, 0), forel=(0.03, -0.18, 0.05), forer=(-0.03, -0.02, 0)),
    }, rest)
    special = keyed(1.2, {
        0.18: dict(**coil, **fan(26, tip=14)),
        0.32: dict(**{**coil, "neck0": (-26, 0, 14), "neck1": (-2, 0, 10), "head": (4, -16, 0), "jaw": (36, 0, 0)}, forel=(0.03, -0.1, 0.12), **fan(34, tip=22)),
        0.42: dict(**strike(-0.16, -12, 14), forel=(0.04, -0.2, 0), forer=(-0.04, -0.06, 0), **fan(4, tip=-14)),
        0.48: dict(**strike(-0.15, -16, 20), forel=(0.04, -0.2, 0), forer=(-0.04, -0.06, 0), **fan(4, tip=-6)),
        0.6: dict(move=(0, 0.02, -0.02), chest=(-8, 0, -4), neck0=(-24, 0, -14), neck1=(-6, 0, -10), neck2=(12, 0, 0), head=(4, 20, 0), jaw=(38, 0, 0), forel=(0.04, -0.2, 0), forer=(-0.04, -0.14, 0.14), **fan(36, tip=24)),
        0.7: dict(**strike(-0.34, 12, -18), forel=(0.04, -0.24, 0), forer=(-0.04, -0.4, 0), tail0=(14, 0, 0), **fan(-8, tip=-20)),
        0.8: dict(**strike(-0.32, 20, -28), forel=(0.04, -0.24, 0), forer=(-0.04, -0.4, 0), **fan(-4, tip=-6)),
        0.9: dict(**{**strike(-0.24, -14, 22), "jaw": (-11, 0, 0)}, forel=(0.04, -0.24, 0), forer=(-0.04, -0.4, 0), **fan(4)),
        1.05: dict(move=(0, -0.06, -0.02), neck0=(2, 0, 0), neck1=(2, 0, 0), jaw=(6, 0, 0), forel=(0.03, -0.12, 0), forer=(-0.03, -0.12, 0.05)),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.05, 0.14, 0.0), loin=(-5, 5, 5), chest=(-10, 4, 10), neck0=(-20, 0, 16), neck1=(-10, 0, 14), neck2=(-6, 0, 8), head=(-10, -18, 8), jaw=(32, 0, 0), forer=(-0.02, 0.1, 0.08), **fan(38, tip=26)),
        0.22: dict(move=(0.04, 0.1, -0.1), loin=(3, 0, 2), chest=(6, 0, 4), neck0=(12, 0, 4), head=(6, 0, 0), jaw=(4, 0, 0), **fan(6, tip=-10)),
    }, rest)
    hop = lambda x, z: dict(forel=(x + 0.02, -0.05, z), forer=(x - 0.02, 0.06, z * 1.2), hindl=(x + 0.02, 0.06, z * 0.7), hindr=(x - 0.02, -0.06, z * 0.8))
    dodge = keyed(0.5, {
        0.07: dict(move=(0.04, 0.02, -0.13), **fan(20, tip=14)),
        0.21: dict(move=(-0.36, 0.14, 0.1), loin=(-4, 11, -8), chest=(-4, 0, -6), neck0=(-10, 0, 14), neck1=(-4, 0, 10), head=(4, -10, 8), jaw=(14, 0, 0), **hop(-0.36, 0.18), **fan(46, 30, tip=-14)),
        0.33: dict(move=(-0.38, 0.12, -0.14), loin=(3, -3, -3), neck0=(10, 0, 4), **hop(-0.38, 0), **fan(10, tip=12)),
    }, rest)
    loose = lambda w: {l + "%": (w, 0, 0) for l in LEGS}
    limp = {}
    for s, k in (("l", 1), ("r", -1)):
        limp.update({f"hum_{s}": (10 - 24 * k, 14 * k, 0), f"rad_{s}": (20, 0, 0), f"can_{s}": (20, 0, 0), f"fem_{s}": (26 - 10 * k, 10 * k, 0), f"tib_{s}": (-26 + 8 * k, 0, 0), f"met_{s}": (14, 0, 0)})
    limp.update(hum_l=(0, 0, 44), rad_l=(16, 0, 10))
    fall = keyed(1, {
        0.14: dict(move=(0.03, 0.1, 0.02), loin=(-8, 5, 0), chest=(-14, 0, 6), neck0=(-26, 0, 8), neck1=(-14, 0, 8), neck2=(-10, 0, 0), head=(-20, 0, 0), jaw=(38, 0, 0), forel=(0.02, -0.02, 0.16), **loose(1), **fan(44, tip=24)),
        0.36: dict(move=(0.08, 0.06, -0.34), loin=(6, 20, 2), chest=(8, 0, 0), neck0=(16, 0, 0), neck1=(8, 0, -6), head=(4, 0, 0), jaw=(14, 0, 0), **loose(0.3), **limp, **fan(30, 10, tip=-10)),
        0.58: dict(move=(0.2, 0.04, -0.8), loin=(0, 84, 4), chest=(-2, 0, 4), neck0=(26, 0, 14), neck1=(14, 0, 14), neck2=(0, 0, 10), head=(-6, 0, 8), jaw=(20, 0, 0), **loose(0), **limp, **fan(24, -20, tip=-20)),
        0.68: dict(move=(0.2, 0.04, -0.77), loin=(0, 78, 4), neck0=(20, 0, 10), neck1=(10, 0, 8), **limp),
        1: dict(move=(0.21, 0.04, -0.82), loin=(0, 88, 5), chest=(-2, 0, 5), neck0=(24, 0, 10), neck1=(12, 0, 10), neck2=(-4, 0, 8), head=(-10, 0, 8), jaw=(16, 0, 0), tail0=(4, 0, 10), **loose(0), **limp, **fan(14, -26, tip=-26)),
    }, rest, hold=True)
    for q in parts:
        q.soft = q.soft or q.name.startswith(("glass_", "spars_")) and not q.name.endswith("head")
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 2.0, width=3.1, closeups=[((0, -0.95, 1.72), 40, 2.9), ((0, 0.0, 1.15), 55, 6.8), ((0, 0.4, 1.2), 205, 7.4)])


# The Spire Tyrant ----------------------------------------------------------
def tyrant(name):
    S = 1.52
    J = {k: A(x, float) * S for k, x in HUMAN.items()}
    # Broad above the belt, and a long reach.
    J.update(neck=A([0, 0.02, 2.2]), head=A([0, -0.05, 2.28]), crown=A([0, -0.08, 2.6]), clavicle=A([0.06, 0.02, 2.12]), shoulder=A([0.4, 0.04, 2.1]), elbow=A([0.58, 0.06, 1.68]), wrist=A([0.68, -0.1, 1.26]), knuckle=A([0.73, -0.17, 1.12]), hip=A([0.17, 0.03, 1.32]), knee=A([0.27, 0.0, 0.76]), ankle=A([0.32, 0.08, 0.14]), ball=A([0.37, -0.12, 0.04]), toe=A([0.4, -0.25, 0.03]))
    J["chest"] = A([0, 0.04, 1.82])
    tass = Skirt("tass", "hips", (0, 0.03), 1.5, 0.78, 0.24, 0.38, count=8, joints=2, stiff=20, damp=7, sag=1.5, limit=55, legs=0.12)
    bones = human_bones(J) + finger_bones(J, two=True) + tass.bones
    rw, rk = flip(J["wrist"]), flip(J["knuckle"])
    grip = rw * 0.2 + rk * 0.8 + A([0.055, -0.025, -0.015])
    axis, edge_ = norm([0.12, -0.95, -0.28]), norm([0.05, -0.28, 0.96])
    sd = np.cross(axis, edge_)
    limbs = HUMAN_LIMBS + [dict(name="grip_r", upper="arm_r", lower="fore_r", end="hand_r", pole=(-0.7, 0.7, -0.4), space="chest", axis=tuple(axis), edge=tuple(edge_))]
    rig = Rig(name, bones, limbs, tass.springs)
    v, f, _ = human("GEO-body_male_realistic", J, hands=True, eyes=True, thick=dict(hand=1.75, fore=1.75, arm=1.7, neck=1.6, clavicle=1.6, chest=1.55, waist=1.5, hips=1.45, thigh=1.55, shin=1.6, foot=1.7, toes=1.7))
    whole = Part("body", v, f)
    skin_ = human_skin(rig, whole, S)
    bv, bf, how = clip(v, f, 2.33 - v[:, 2] - 0.3 * np.maximum(-v[:, 1] - 0.05, 0))
    p = Part("skin", bv, bf, 7000, skin=carry(skin_, how), reach=0.02)
    near, second, ident = cells(p.v + noise(p.v, 5, 3, 2)[:, None] * 0.05, 7.5, 3)
    crack = 1 - ramp(second - near, 0.01, 0.06)
    p.push(-0.006 * crack + 0.004 * noise(p.v, 14, 3, 3))
    c = p.curve(14)
    p.fill("4b4a4c", 0.72, 0, 0.5, 0.35, 9).tint("353338", ramp(noise(p.v, 3.4, 3, 3), 0, 0.35) * 0.7).tint("6b5f57", ramp(noise(p.v, 4, 12, 3), 0.08, 0.4) * 0.5)
    p.tint("1f1e22", ramp(-c, 0.1, 1) * 0.75).tint("85868a", ramp(c, 0.35, 1.2) * 0.45)
    live = ramp(noise(p.v, 2.6, 9, 2), 0.06, 0.24)
    lit = (1 - ramp(second - near, 0.008, 0.04)) * live
    p.tint("16161a", crack * 0.8).tint("e4eeff", lit).shine("a9ccff", lit * 0.9)
    parts = [p.wash(1.2, 0.55, 0.3, 0.8)]

    glassy = {}
    add = lambda bone, piece: glassy.setdefault(bone, []).append(piece)
    n_ = [200]

    def seed():
        n_[0] += 1
        return n_[0]

    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons([tuple(x) for x in v], [tuple(q) for q in f])

    def on(at, out, lift_=0.0):
        """The skin's surface along a line from outside."""
        out = norm(out)
        hit = tree.ray_cast(Vector(A(at, float) + out * 0.8), Vector(-out), 1.6)
        return A(hit[0]) + out * lift_ if hit[0] else A(at, float)

    # Harness of knapped plates, laced together with bronze.
    for k in (1, -1):
        s = "l" if k > 0 else "r"
        g = lambda n: J[n] * [k, 1, 1]
        for i, (x, z, l, w_) in enumerate(((0.15, 2.08, 0.34, 0.33), (0.16, 1.9, 0.27, 0.32))):
            o = A([0.28 * k, -1, 0.12])
            add("chest", scale_plate(on((x * k, 0, z), o, 0.015), o, (0.12 * k, 0, -1), l, w_, 0.045, seed(), blunt=0.4, lift=0.03))
        for i, (z, w_) in enumerate(((1.74, 0.23), (1.62, 0.21), (1.51, 0.19))):
            o = A([0.35 * k, -1, 0])
            add("waist" if i else "chest", scale_plate(on((0.085 * k, 0, z), o, 0.01), o, (0, 0, -1), 0.17, w_, 0.032, seed(), blunt=0.45))
            o = A([1.0 * k, -0.25, 0])
            add("waist" if i else "chest", scale_plate(on((0.0, 0.03, z), o, 0.01), o, (0, 0, -1), 0.17, 0.24, 0.032, seed(), blunt=0.45))
        for i, (x, z) in enumerate(((0.16, 2.1), (0.17, 1.9), (0.13, 1.7))):
            o = A([0.25 * k, 1, 0.1])
            add("chest" if i < 2 else "waist", scale_plate(on((x * k, 0, z), o, 0.012), o, (0, 0, -1), 0.27, 0.31, 0.04, seed(), blunt=0.4))
        # Shoulders: four layers that open like a broken wing.
        for i in range(4):
            o = norm([0.62 * k + 0.14 * i * k, -0.05, 0.8 - 0.2 * i])
            a = g("shoulder") + A([-0.07 * k + 0.045 * i * k, -0.01, 0.1 - 0.075 * i]) + o * 0.075
            for y in (-1, 0, 1):
                oo = norm(o + [0, 0.6 * y, 0])
                add(f"clavicle_{s}" if i < 2 else f"arm_{s}", scale_plate(a + [0, 0.12 * y, -0.02 * abs(y)], oo, (1.0 * k, 0.35 * y, -0.35 - 0.2 * i), 0.31 - 0.025 * i, 0.2, 0.034, seed(), lift=0.16, blunt=0.15 if y else 0.0))
        for t, l in ((0.12, 0.26), (0.48, 0.24)):
            for a_ in (-0.9, 0.3, 1.5):
                o = norm([math.cos(a_) * k, -math.sin(a_), 0.05])
                at_ = g("elbow") * (1 - t) + g("wrist") * t
                add(f"fore_{s}", scale_plate(on(at_, o, 0.008), o, g("elbow") - g("wrist") if t > 0.4 else g("wrist") - g("elbow"), l, 0.15, 0.03, seed(), lift=0.08, blunt=0.3))
        add(f"fore_{s}", crystal(g("elbow") + [0.02 * k, 0.04, 0], g("elbow") + [0.09 * k, 0.24, 0.08], 0.045, 5, seed(), 0.35))
        o = A([0.75 * k, -0.6, 0.35])
        add(f"hand_{s}", scale_plate(on(g("wrist") * 0.55 + g("knuckle") * 0.45, o, 0.008), o, g("knuckle") - g("wrist"), 0.17, 0.13, 0.026, seed(), blunt=0.35))
        for a_, l in ((1.45, 0.34), (0.5, 0.31), (2.4, 0.31)):
            o = norm([math.cos(a_) * k, -math.sin(a_), 0.0])
            add(f"thigh_{s}", scale_plate(on(g("hip") * 0.7 + g("knee") * 0.3, o, 0.008), o, g("knee") - g("hip"), l, 0.2, 0.035, seed(), blunt=0.35, lift=0.04))
        o = A([0.1 * k, -1, 0.25])
        add(f"shin_{s}", scale_plate(on(g("knee") + [0, 0, 0.0], o, 0.012), o, (0, 0, 1), 0.2, 0.18, 0.045, seed(), lift=0.12))
        for a_, l in ((1.45, 0.44), (0.45, 0.4), (2.5, 0.4), (-1.2, 0.36)):
            o = norm([math.cos(a_) * k, -math.sin(a_), 0.0])
            add(f"shin_{s}", scale_plate(on(g("knee") * 0.82 + g("ankle") * 0.18, o, 0.01), o, g("ankle") - g("knee"), l, 0.17, 0.034, seed(), blunt=0.45, lift=0.03))
        for i, y in enumerate((0.02, -0.08, -0.17)):
            o = A([0.05 * k, -0.25, 1])
            at_ = g("ankle") * (1 - (i + 1) / 3) + g("toe") * (i + 1) / 3
            add(f"foot_{s}" if i < 2 else f"toes_{s}", scale_plate(on(at_ + [0, 0.05, 0], o, 0.006), o, g("toe") - g("ankle"), 0.15, 0.16, 0.028, seed(), blunt=0.4))

    # The helm is a single face of glass, split from crown to chin.
    H = J["head"]
    face_ = [H + A([x * k, y, z]) for k in (1, -1) for x, y, z in ((0.145, 0.08, 0.02), (0.165, 0.03, 0.22), (0.13, -0.11, 0.19), (0.115, -0.09, -0.02), (0.045, -0.15, -0.13), (0.1, 0.12, 0.34), (0.075, -0.06, 0.4), (0.12, 0.14, 0.1), (0.08, 0.12, -0.06))]
    face_ += [H + A(x) for x in ((0, -0.24, 0.2), (0, -0.2, -0.02), (0, -0.13, 0.42), (0, 0.02, 0.52), (0, 0.17, 0.3))]
    helm = shard("helm", face_, 0.006, seed=3, fine=0.0065)
    # Two slanting slots under the brow, and the crack that lets the storm out.
    q = helm.v - H
    slot = ramp(-np.abs(q[:, 2] - 0.15 - 0.45 * np.abs(q[:, 0])), -0.017, -0.012) * ramp(np.abs(q[:, 0]), 0.022, 0.03) * (np.abs(q[:, 0]) < 0.105) * (q[:, 1] < -0.02)
    zig = 0.02 + 0.014 * np.sin(helm.v[:, 2] * 52) + 0.016 * noise(helm.v, 13, 4)
    split = ramp(-np.abs(helm.v[:, 0] - zig), -0.0075, -0.0035) * (helm.v[:, 1] < H[1] - 0.01) * ramp(helm.v[:, 2] - H[2], 0.12, 0.2)
    helm.push(-0.008 * split - 0.02 * slot).tint("07080a", slot)
    twig = np.zeros(len(helm.v))
    for z0, sl, sd_ in ((0.24, 0.9, 1), (0.31, 1.1, -1), (0.36, 0.4, 1)):
        d = helm.v[:, 2] - H[2] - z0 - sl * np.abs(helm.v[:, 0]) - 0.012 * np.sin(helm.v[:, 0] * 130)
        twig = np.maximum(twig, ramp(-np.abs(d), -0.006, -0.0015) * (helm.v[:, 0] * sd_ > 0) * ramp(-np.abs(helm.v[:, 0]), -0.09, -0.02) * (helm.v[:, 1] < H[1] - 0.03))
    light_ = np.clip(split + twig + 0.85 * ramp(slot, 0.55, 1.0) * ramp(-np.abs(np.abs(q[:, 0]) - 0.06), -0.035, -0.01), 0, 1)
    helm.tint("f0f6ff", light_).shine("bcd8ff", light_)
    helm.detail = 1.5
    add("head", helm)
    for k in (1, -1):
        add("head", scale_plate(H + [0.13 * k, -0.02, 0.06], (0.9 * k, -0.4, 0), (0, -0.1, -1), 0.2, 0.15, 0.026, seed(), lift=0.08))
        for x, y, z, l in ((0.11, 0.03, 0.3, 0.26), (0.145, 0.07, 0.2, 0.2), (0.05, 0.06, 0.34, 0.34)):
            add("head", crystal(H + [x * k, y, z - 0.04], H + [x * 1.7 * k, y + 0.12, z + l], 0.034, 5, seed(), 0.4, flat=0.6))
    # Gorget.
    for a_ in np.linspace(-2.4, 2.4, 9):
        o = norm([math.sin(a_), -math.cos(a_), 0.5])
        add("chest", scale_plate(A([math.sin(a_) * 0.19, 0.0 - math.cos(a_) * 0.18, 2.24]), o, (math.sin(a_), -math.cos(a_), -0.75), 0.18, 0.16, 0.03, seed(), lift=-0.03))

    # He never rose from the throne: its back broke off with him.
    rng = np.random.default_rng(2)
    for i in range(13):
        a_ = math.radians(-66 + 132 * i / 12)
        high = (0.98 - 0.42 * abs(i - 6) / 6 + 0.16 * (i % 2)) * rng.uniform(0.9, 1.06)
        b_ = A([math.sin(a_) * 0.3, 0.25 + 0.05 * (i % 2), 1.92 + 0.12 * math.cos(a_)])
        d = norm([math.sin(a_) * 0.95, 0.22, math.cos(a_)])
        add("throne", crystal(b_ - d * 0.12, b_ + d * high, 0.085 - 0.02 * abs(i - 6) / 6, 6, seed(), 0.82 if i % 3 else 0.68, flat=0.5, face=(0, -1, 0.1), bevel=0.005))
    for i in range(7):
        a_ = math.radians(-78 + 156 * i / 6)
        o = A([math.sin(a_) * 0.35, 1, 0.1])
        add("throne", chunk((math.sin(a_) * 0.27, 0.27, 1.92 + 0.14 * math.cos(a_)), (0.12, 0.09, 0.13), (0, 0, 0), seed()))
    for bone, items in glassy.items():
        g = merge("glass_" + bone, items, skin="chest" if bone == "throne" else bone, reach=0.014)
        g.sharp = 24
        if bone == "throne":
            veins(g, 6, 2.6, 0.02, ramp(-g.v[:, 2], -2.75, -2.2) * ramp(noise(g.v, 2, 5), -0.05, 0.2))
        parts.append(g.wash(1.12, 0.65, 0.2, 0.6))

    bronze = lambda q, sd_: q.fill("7a5a34", 0.42, 0.9, 0.8, 0.15, 7).fill("3c4238", 0.75, 0.25, 0.3, 0.35, 9, mask=ramp(noise(q.v, 11, sd_, 3) - 0.35 * q.curve(7), 0.0, 0.28))
    rows = []
    for z, g_ in ((1.42, 0.0), (1.425, 0.02), (1.47, 0.03), (1.515, 0.02), (1.52, 0.0)):
        rows.append([(math.sin(a) * (0.268 + g_), 0.03 - math.cos(a) * (0.232 + g_), z) for a in np.linspace(0, 2 * np.pi, 26, endpoint=False)])
    belt = crisp("belt", *loft(rows, caps=False), divide=0.016, skin="hips", reach=0.02)
    belt.sharp = None
    ba = np.arctan2(belt.v[:, 0], -(belt.v[:, 1] - 0.03))
    key_ = np.abs((ba * 14 / (2 * np.pi)) % 1 - 0.5) * 2
    step_ = ((key_ < 0.5) & (np.abs(belt.v[:, 2] - 1.485) < 0.011)) | ((key_ >= 0.5) & (np.abs(belt.v[:, 2] - 1.455) < 0.011)) | ((np.abs(key_ - 0.5) < 0.12) & (np.abs(belt.v[:, 2] - 1.47) < 0.026))
    belt.push(-0.004 * spread(step_.astype(float), belt.e, 1))
    parts.append(bronze(belt, 3).tint("241d17", step_ * 0.7))

    # War skirt: leather straps, each ending in a flake of glass.
    straps = []
    for ring_, (count, z0, r0, l0) in enumerate(((15, 1.45, 0.25, 0.5), (15, 1.45, 0.275, 0.36))):
        for i in range(count):
            a_ = (i + 0.5 * ring_) * 2 * math.pi / count
            o = A([math.sin(a_), -math.cos(a_) * 0.9, 0])
            t0 = A([0, 0.03, z0]) + o * r0
            t1 = t0 + o * l0 * 0.24 - [0, 0, l0]
            m_ = norm(np.cross(o, [0, 0, 1]))
            w0 = 0.055
            low, high = hull([t0 + m_ * w0 * 0.8, t0 - m_ * w0 * 0.8, t1 + m_ * w0, t1 - m_ * w0] + [x + o * 0.016 for x in (t0 + m_ * w0 * 0.8, t0 - m_ * w0 * 0.8, t1 + m_ * w0, t1 - m_ * w0)], (), 0.003)
            q = Part("strap", *high, low=low, reach=0.012)
            q.fill("3a2a20", 0.65, 0, 0.6, 0.35, 10).tint("231813", ramp(noise(q.v, 9, i, 3), 0, 0.35) * 0.7)
            e_ = np.abs((q.v - (t0 + t1) / 2) @ m_)
            q.tint("8a6a44", ramp(-np.abs(e_ - w0 * 0.72), -0.004, -0.0015) * (((q.v[:, 2] * 60) % 1) < 0.55) * 0.8)
            straps.append(q)
            fl = scale_plate(t1 + o * 0.016 + [0, 0, 0.05], o, t1 - t0, 0.19, 0.12, 0.024, seed())
            straps.append(fl)
            stud = Part("stud", *_ball(t1 + o * 0.03 + [0, 0, 0.075], 0.016), 24)
            straps.append(bronze(stud, i))
    sk = merge("skirt", straps, reach=0.012)
    sk.skin = lambda x: tass.skin(rig, x, 0.1)
    sk.sharp = 30
    parts.append(sk.wash(1.12, 0.65, 0.1, 0.8))

    # The scepter: a rod of fulgurite, the glass a bolt leaves in sand, with a
    # head of black blades.
    at = lambda a, b=0.0, c_=0.0: grip + axis * a + edge_ * b + sd * c_
    rod = []
    pts = [at(-0.75), at(-0.4, 0.012, 0.01), at(0, -0.006), at(0.4, 0.014, -0.012), at(0.8, -0.008, 0.008), at(1.12)]
    q = cord("rod", pts, [0.03, 0.036, 0.031, 0.037, 0.042, 0.05], hi=22, lo=8, step=0.012, lostep=0.2, rough=0.28, ridges=5, twist=5, seed=3)
    q.push(0.008 * noise(q.v, 22, 5, 3))
    q.fill("7d7568", 0.6, 0, 0.6, 0.45, 9).tint("4a4540", ramp(noise(q.v, 9, 4, 3), 0, 0.35) * 0.75).tint("b0a68f", ramp(q.curve(8), 0.3, 1.1) * 0.6).times(1 - 0.45 * q.crease)
    veins(q, 5, 8, 0.03, ramp(q.along, 0.55, 0.95))
    rod.append(q)
    for a0, a1, r_ in ((-0.14, 0.16, 0.041),):
        w = cord("wrap", [at(a0), at((a0 + a1) / 2), at(a1)], [r_, r_ * 1.04, r_], hi=16, lo=8, step=0.006, lostep=0.2, rough=0.14, ridges=2, twist=70, seed=2)
        rod.append(w.fill("33241b", 0.7, 0, 0.6, 0.4, 9).times(1 - 0.5 * w.crease))
    for a0, sz in ((-0.76, 1.3), (-0.17, 0.95), (0.19, 0.95), (0.8, 1.25)):
        kn = lathe("knot", [(0.034, -0.035), (0.044, -0.032), (0.05, -0.012), (0.046, 0.0), (0.05, 0.012), (0.044, 0.032), (0.034, 0.035)], at(a0), n=10, way=axis, fine=0.009)
        kn.v = at(a0) + (kn.v - at(a0)) * sz
        kn.low = (at(a0) + (kn.low[0] - at(a0)) * sz, *kn.low[1:])
        rod.append(bronze(kn, 4))
    for i in range(6):
        a_ = i * 2 * math.pi / 6 + 0.3
        o = edge_ * math.cos(a_) + sd * math.sin(a_)
        big = 1.0 if i % 2 == 0 else 0.72
        tang = np.cross(axis, o)
        pts = [at(0.84) + o * 0.02, at(1.3) + o * 0.015] + [at(x) + o * y * big for x, y in ((0.9, 0.12), (1.0, 0.235), (1.13, 0.265), (1.27, 0.15))]
        pts = [x + tang * t for x in pts[:2] for t in (0.026, -0.026)] + [x + tang * t for x in pts[2:4] for t in (0.012, -0.012)] + pts[4:]
        fl = shard("flange", pts, 0.004, seed=seed())
        rod.append(fl)
    rod.append(crystal(at(1.05), at(1.52), 0.055, 6, seed(), 0.5))
    mace = merge("scepter", rod, skin="hand_r", reach=0.014)
    mace.sharp = 30
    parts.append(mace)
    for q in parts:
        q.soft = q.name in ("scepter", "glass_throne", "skirt", "glass_clavicle_l", "glass_clavicle_r")

    G = lambda s, a, b=None: fist(rig, s, a, b)
    st = lambda at_, way, edge=(0, -1, 0.0): {"grip_r": at_, "grip_r@": tuple(norm(way)), "grip_r#": tuple(edge)}
    stance = dict(
        move=(0, 0.02, -0.05), hips=(2, 0, -8), waist=(2, 0, 0), chest=(4, 0, -4), neck=(2, 0, 6), head=(0, 0, 8),
        arm_l=(-8, -8, 0), fore_l=(-34, 0, 0), hand_l=(0, 0, 0), foot_l=(0.05, -0.14, 0), foot_r=(-0.06, 0.14, 0),
        **st((-0.06, -0.14, 0.04), (-0.3, -0.72, -0.5), (0.0, -0.5, 0.8)), **G("l", 30, 34), **G("r", 86, 86),
    )
    stance["foot_l~"], stance["foot_r~"] = (0, 0, 10), (0, 0, -22)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add_ = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add_("move", (0.01 * math.sin(w), 0, 0.007 * math.sin(2 * w)))
        add_("chest", (2 * math.sin(2 * w - 0.4), 0.8 * math.sin(w), 1.6 * math.sin(w)))
        add_("head", (1.4 * math.sin(2 * w - 1), 2 * math.sin(w - 0.7), -5 * math.sin(w - 0.4)))
        add_("arm_l", (2 * math.sin(2 * w - 0.8), -1.5 * math.sin(2 * w), 0))
        add_("fore_l", (4 * math.sin(2 * w - 1.3), 0, 0))
        add_("grip_r", (0, 0, 0.012 * math.sin(2 * w - 0.6)))
        pose.update({c_: A(x) for c_, x in G("l", 30 + 12 * math.sin(2 * w), 34 + 14 * math.sin(2 * w - 0.6)).items()})
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    attack = keyed(0.9, {
        0.18: dict(move=(-0.04, 0.12, -0.07), hips=(0, 0, -22), waist=(-2, 0, -8), chest=(-6, 0, -18), head=(2, 0, 40), arm_l=(-56, -14, 0), fore_l=(-30, 0, 0), **G("l", 6, 8), **st((-0.26, 0.0, 0.5), (-0.4, 0.4, 0.8), (0.1, -0.9, 0.4))),
        0.31: dict(move=(-0.04, 0.13, -0.08), hips=(-2, 0, -26), waist=(-4, 0, -10), chest=(-12, 0, -22), head=(4, 0, 46), arm_l=(-64, -12, 0), **st((-0.2, 0.04, 0.68), (-0.2, 0.85, 0.5), (0.1, -0.5, 0.85))),
        0.39: dict(**st((0.0, -0.42, 0.66), (-0.05, -0.5, 0.85), (0.05, -0.85, -0.5))),
        0.45: dict(move=(0.03, -0.22, -0.16), hips=(14, 0, 14), waist=(10, 0, 6), chest=(18, 0, 14), neck=(-2, 0, 0), head=(-18, 0, -20), arm_l=(24, -22, 0), fore_l=(-40, 0, 0), foot_l=(0.06, -0.42, 0), **st((0.1, -0.6, 0.52), (-0.05, -0.8, 0.62), (0.05, -0.6, -0.8))),
        0.54: dict(move=(0.03, -0.24, -0.19), hips=(16, 0, 18), waist=(12, 0, 8), chest=(22, 0, 18), head=(-20, 0, -26), arm_l=(28, -24, 0), foot_l=(0.06, -0.42, 0), **st((0.18, -0.58, 0.08), (0.2, -0.95, -0.15), (0.1, -0.1, -1))),
        0.72: dict(move=(0, -0.06, -0.07), hips=(7, 0, 0), waist=(5, 0, 0), chest=(9, 0, 2), head=(-8, 0, 0), foot_l=(0.05, -0.2, 0.04), **st((0.02, -0.3, 0.02), (-0.1, -0.85, -0.3), (0.0, -0.4, 0.6))),
    }, rest)
    wide = dict(foot_l=(0.09, -0.24, 0), foot_r=(-0.1, 0.2, 0))
    special = keyed(1.2, {
        0.24: dict(move=(0, 0.08, -0.12), hips=(6, 0, -4), waist=(6, 0, 0), chest=(12, 0, 0), neck=(6, 0, 0), head=(10, 0, 0), arm_l=(-20, -16, -10), fore_l=(-70, 0, -10), **G("l", 60, 60), **st((0.06, -0.3, 0.1), (0.1, -0.35, 1), (0.1, -1, 0))),
        0.5: dict(move=(0, 0.08, 0.05), hips=(-6, 0, 0), waist=(-8, 0, 0), chest=(-16, 0, 0), neck=(-6, 0, 0), head=(-18, 0, 4), arm_l=(-30, -96, 0), fore_l=(-30, 0, 0), foot_l=(0.05, -0.18, 0.08), **G("l", -8, 0), **st((0.1, -0.24, 0.84), (0.05, 0.0, 1), (0.1, -1, 0))),
        0.6: dict(move=(0, 0.08, 0.06), chest=(-18, 0, 0), head=(-20, 0, 4), arm_l=(-30, -104, 0), fore_l=(-20, 0, 0), **st((0.1, -0.22, 0.88), (0.05, 0.05, 1), (0.1, -1, 0))),
        0.7: dict(move=(0, -0.14, -0.36), hips=(26, 0, -4), waist=(16, 0, 0), chest=(20, 0, -4), neck=(-8, 0, 0), head=(-26, 0, 6), arm_l=(20, -62, 0), fore_l=(-26, 0, 0), **wide, **st((0.12, -0.5, 0.36), (0.05, -1.0, -0.12), (0.0, 0.1, -1))),
        0.78: dict(move=(0, -0.14, -0.38), hips=(27, 0, -4), chest=(22, 0, -4), arm_l=(24, -68, 0), **wide, **st((0.12, -0.5, 0.33), (0.05, -1.0, -0.14), (0.0, 0.1, -1))),
        0.92: dict(move=(0, -0.13, -0.34), hips=(24, 0, -4), waist=(14, 0, 0), chest=(17, 0, -4), head=(-30, 0, 8), arm_l=(14, -56, 0), **wide, **st((0.12, -0.5, 0.34), (0.05, -1.0, -0.1), (0.0, 0.1, -1))),
        1.06: dict(move=(0, -0.04, -0.12), hips=(8, 0, -6), waist=(6, 0, 0), chest=(8, 0, -4), head=(-8, 0, 8), foot_l=(0.06, -0.18, 0.04), foot_r=(-0.07, 0.16, 0), **st((0.04, -0.34, 0.02), (-0.1, -0.8, -0.5), (0.0, -0.6, 0.7))),
    }, rest)
    hurt = keyed(0.45, {
        0.1: dict(move=(0.03, 0.1, -0.04), hips=(-5, 0, 2), waist=(-5, 0, 4), chest=(-12, 0, 12), head=(-12, 10, 8), arm_l=(-30, -26, 0), fore_l=(-50, 0, 0), foot_r=(-0.06, 0.24, 0), **G("l", 4, 6)),
        0.23: dict(move=(0.02, 0.07, -0.09), hips=(6, 0, -5), chest=(12, 0, 0), head=(2, 0, 8), foot_r=(-0.06, 0.24, 0), **G("l", 56, 50)),
    }, rest)
    dodge = keyed(0.5, {
        0.08: dict(move=(0.04, 0.0, -0.12), hips=(6, -4, -8)),
        0.23: dict(move=(-0.28, 0.15, -0.06), hips=(0, -9, 18), waist=(0, -5, 6), chest=(0, -6, 16), head=(-4, 10, -24), arm_l=(-50, -8, 0), fore_l=(-50, 0, 0), foot_l=(-0.14, 0.0, 0.1), foot_r=(-0.34, 0.2, 0.0)),
        0.34: dict(move=(-0.3, 0.13, -0.13), hips=(7, 3, 4), chest=(10, 0, 6), head=(-6, 0, -8), foot_l=(-0.18, -0.04, 0), foot_r=(-0.34, 0.2, 0)),
    }, rest)
    fall = crumple(rest, 1.52, J["hip"][2], last={**G("r", 44, 30), **G("l", 26, 24), "arm_r": (-158, 50, 0), "hand_r": (0, 0, -80)})
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 3.05, size=1536, width=2.9, closeups=[((0, -0.1, 2.4), 25, 3.4), ((0, 0, 1.75), 28, 6.8), ((0, 0.1, 1.7), 200, 7.6)])


def _ball(at, r):
    c = Clay(A(at) - r * 2, A(at) + r * 2, r / 3)
    c.ball(at, r)
    return c.mesh(1)


def human_like(rig, x, radii, k):
    """Weights for a two-legged body from radii without sides."""
    full = {n: radii[n.split("_")[0]] for n in rig.names if n.split("_")[0] in radii}
    out = np.zeros((len(x), len(rig.names)))
    for o, m in (("_r", x[:, 0] >= 0), ("_l", x[:, 0] < 0)):
        if m.any():
            out[m] = rig.skin(x[m], {n: r for n, r in full.items() if not n.endswith(o)}, k=k)
    return out


build(5, {0: stalker, 1: drake, 2: golem, 5: tyrant})
