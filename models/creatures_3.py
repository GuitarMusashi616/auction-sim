"""Monsters of Thornkeep: Pyre witch, Briar spider, Thorn imp and the Briar King.

Run with tools/blender.sh models/creatures_3.py. Set FOE="4" to build only some.
"""

import math
import numpy as np
from creatures_kit import *

BARK, GREENWOOD, MOSS, LEAF, THORN = "5d4632", "55552c", "59632a", "4d5f26", "8a6f4c"


def paint_cane(p, seed=0, color=GREENWOOD, old=BARK):
    p.fill(color, 0.72, 0, 0.5, 0.35, 9)
    p.tint(old, ramp(noise(p.v, 5, seed, 2), -0.15, 0.25))
    p.times(1 - 0.55 * p.crease)
    return p


def paint_thorn(p, tip="2a1810", base=THORN):
    p.fill(base, 0.5, 0, 0.6, 0.15, 6)
    return p.tint(tip, ramp(p.along, 0.45, 0.9))


def paint_leaf(p, seed=0, color="66782f", dry="8a6426"):
    p.fill(color, 0.6, 0, 0.3, 0.2, 9, 0.3)
    p.tint(dry, ramp(noise(p.v, 14, seed) + 0.5 * p.u, 0.25, 0.6))
    p.tint("8c9150", p.rib * 0.7)
    return p.times(1 - 0.3 * p.vein)


def cane(name, path, radius, seed=0, count=8, size=0.06, skin=None, lo=6, lostep=0.07, end=0.97):
    """A briar stem with its thorns, all bound to the same bones."""
    stem = paint_cane(cord(name, path, radius, hi=14, lo=lo, lostep=lostep, rough=0.16, ridges=5, twist=5, seed=seed), seed)
    return [stem] + [paint_thorn(t) for t in thorns(path, radius, count, size, seed, end=end)]


# Briar spider --------------------------------------------------------------
def spider(name):
    head, waist, tail = A([0, -0.38, 0.66]), A([0, 0.02, 0.7]), A([0, 0.62, 0.92])
    bones = [
        ("body", None, (0, 0, 0.68), (0, -0.42, 0.66)),
        ("belly", "body", (0, 0.06, 0.72), (0, 0.5, 0.92)),
        ("spinner", "belly", (0, 0.5, 0.92), (0, 1.06, 0.72)),
    ]
    limbs, legs = [], []
    spec = ((24, 1.12, 0.92, -0.3), (62, 1.0, 0.98, -0.16), (106, 0.98, 0.98, 0.0), (146, 1.18, 1.04, 0.14))
    for i, (deg, reach, knee, at) in enumerate(spec):
        for side, k in (("l", 1), ("r", -1)):
            a = math.radians(deg)
            d = A([k * math.sin(a), -math.cos(a), 0])
            hip = A([0.17 * k * (0.9 if i in (0, 3) else 1.1), at, 0.62])
            top = hip + d * reach * 0.4 + [0, 0, knee - 0.62]
            ankle = hip + d * reach * 0.84 + [0, 0, 0.36 - 0.62]
            tip = hip + d * reach + [0, 0, 0.0 - 0.62]
            n = f"{i}_{side}"
            bones += [
                (f"femur{n}", "body", hip, top),
                (f"tibia{n}", f"femur{n}", top, ankle),
                (f"tarsus{n}", f"tibia{n}", ankle, tip),
                (f"tip{n}", f"tarsus{n}", tip, tip + d * 0.03),
            ]
            limbs.append(dict(name=f"leg{n}", upper=f"femur{n}", lower=f"tibia{n}", mid=f"tarsus{n}", end=f"tip{n}", pole=tuple(d * 0.25 + A([0, 0, 1])), loose=True))
            legs.append((n, d, hip, top, ankle, tip, i, k))
    for side, k in (("l", 1), ("r", -1)):
        bones += [
            (f"jaw_{side}", "body", (0.075 * k, -0.55, 0.65), (0.09 * k, -0.72, 0.5)),
            (f"fang_{side}", f"jaw_{side}", (0.09 * k, -0.72, 0.5), (0.05 * k, -0.7, 0.27)),
            (f"palp_{side}", "body", (0.15 * k, -0.5, 0.58), (0.25 * k, -0.78, 0.42)),
        ]
    rig = Rig(name, bones, limbs)

    # Trunk: carapace, waist and a split, swollen abdomen.
    c = Clay((-0.62, -0.95, 0.15), (0.62, 1.25, 1.5), 0.0085)
    c.ball((0, -0.2, 0.67), (0.27, 0.36, 0.165), turn(4), k=0.05)
    c.ball((0, -0.45, 0.7), (0.17, 0.19, 0.15), k=0.08)
    c.limb([(0, 0.0, 0.7), (0, 0.18, 0.76)], [0.1, 0.09], k=0.08)
    c.ball((0, 0.56, 0.93), (0.4, 0.5, 0.37), turn(-14), k=0.1)
    c.ball((0, 0.86, 0.86), (0.28, 0.32, 0.25), k=0.16)
    c.limb([(0, 1.05, 0.76), (0, 1.2, 0.68)], [0.09, 0.035], k=0.06)
    for k in (1, -1):
        c.limb([(0.06 * k, 1.05, 0.7), (0.08 * k, 1.17, 0.6)], [0.045, 0.018], k=0.03)
        c.limb([(0.075 * k, -0.52, 0.68), (0.095 * k, -0.68, 0.6), (0.09 * k, -0.73, 0.5)], [0.075, 0.075, 0.05], k=0.02)
        c.ball((0.06 * k, -0.5, 0.8), (0.05, 0.1, 0.035), turn(0, 0, -14 * k), k=0.04)
    for n, d, hip, top, ankle, tip, i, k in legs:
        c.limb([hip - d * 0.1, hip + d * 0.05], [0.075, 0.066], k=0.035)
    v, f = c.mesh(3, 1)
    p = Part("trunk", v, f, 4300, reach=0.02)
    back = ramp(p.v[:, 1], 0.05, 0.2)
    top = ramp(p.n[:, 2], -0.35, 0.45)
    # The shell has broken into plates of bark with the soft body showing between.
    # Coordinates that run along the abdomen, so the grain does too.
    spoke = norm((p.v - [0, 0, 0.9]) * [1, 0, 1]) * 0.36 + p.v * [0, 1, 0]
    q = spoke * [1, 0.42, 1] + noise(p.v, 5, 3)[:, None] * 0.05
    near, second, ident = cells(q, 6.5, 4)
    gap = 1 - ramp(second - near + 0.07 * noise(p.v, 22, 6, 2), 0.02, 0.13)
    grain_ = noise(spoke + noise(p.v, 5, 2)[:, None] * 0.02, (24, 3.2, 24), 5, 3, ridge=True)
    plate = back * ramp(p.n[:, 2], -0.6, 0.1)
    front = 1 - back
    ridge = front * ramp(np.abs(noise(p.v, (9, 5, 9), 8, 2)), 0.0, 0.12)
    p.push(plate * (0.035 * (1 - gap) + 0.024 * grain_ + 0.045 * (ident - 0.5) * (1 - gap)) + front * (0.006 * ridge + 0.003 * grain_))
    cav = p.curve(16)
    p.fill("3a2c26", 0.5, 0, 0.6, 0.3, 9)
    p.tint("4c2e26", (1 - top) * 0.7)
    p.fill("43342a", 0.82, 0, 0.6, 0.4, 9, mask=plate)
    p.tint("5e4a38", plate * ramp(ident, 0.4, 0.8) * 0.8)
    p.tint("7e6d55", plate * ramp(grain_, 0.45, 0.85) * 0.6)
    p.tint("2c1e16", plate * ramp(-grain_, -0.1, 0.35) * 0.8)
    p.tint(MOSS, plate * ramp(noise(p.v, 5, 9, 3), 0.0, 0.3) * ramp(p.n[:, 2], 0.25, 0.85) * 0.85)
    p.fill("5f5a22", 0.35, 0, 0.2, 0.15, 6, 0.9, mask=gap * back * 0.9)
    p.tint("46280f", ramp(-cav, 0.2, 1) * 0.6)
    p.tint("7a5a3c", ramp(cav, 0.35, 1.1) * 0.45)
    p.wash(1.2, 0.55, 0)
    radii = dict(body=0.2, belly=0.24, spinner=0.2, jaw_l=0.05, jaw_r=0.05)

    def trunk_skin(x):
        w = rig.skin(x, radii, k=0.045)
        for s, k in (("l", 1), ("r", -1)):
            j, b = rig.index[f"jaw_{s}"], rig.index["body"]
            m = ramp(-x[:, 1], 0.56, 0.64) * (x[:, 0] * k > 0)
            m = m * ramp(-x[:, 2], -0.78, -0.7)
            total = w[:, j] + w[:, b]
            w[:, j], w[:, b] = np.where(x[:, 0] * k > 0, total * m, 0), np.where(x[:, 0] * k > 0, total * (1 - m), w[:, b])
        return w

    p.skin = trunk_skin
    parts = [p]

    # Eyes, set into the brow in two rows.
    eyes = []
    for x, y, z, r in ((0.045, -0.635, 0.755, 0.032), (0.105, -0.58, 0.775, 0.026), (0.075, -0.56, 0.835, 0.02), (0.15, -0.5, 0.79, 0.017)):
        for k in (1, -1):
            cl = Clay(A([x * k, y, z]) - 0.05, A([x * k, y, z]) + 0.05, 0.004)
            cl.ball((x * k, y, z), r)
            ev, ef = cl.mesh(1)
            e = Part("eye", ev, ef, 60)
            e.fill("140a05", 0.08, 0, 0.0, 0, 5, 0.2)
            to = norm(e.v - [x * k, y, z])
            e.shine("8a3c08", ramp(to @ norm([0.1 * k, -1, -0.55]), 0.8, 1.0) * 0.7)
            eyes.append(e)
    parts.append(merge("eyes", eyes, skin="body"))

    # Fangs, dark at the root and wet with venom at the point.
    for s, k in (("l", 1), ("r", -1)):
        fang = cord("fang_" + s, [(0.092 * k, -0.73, 0.54), (0.105 * k, -0.765, 0.44), (0.085 * k, -0.75, 0.34), (0.05 * k, -0.69, 0.26)], [0.034, 0.03, 0.019, 0.002], hi=16, lo=7, lostep=0.05, rough=0.05, seed=k + 3, skin=f"fang_{s}")
        fang.fill("2b160e", 0.25, 0, 0.5, 0.08, 6).tint("7d4a20", ramp(fang.along, 0.35, 0.7) * 0.8)
        fang.fill("b9b23a", 0.12, 0, 0.3, 0, 5, 0.3, mask=ramp(fang.along + 0.1 * noise(fang.v, 40), 0.68, 0.85))
        palp = cord("palp_" + s, [(0.13 * k, -0.46, 0.58), (0.23 * k, -0.6, 0.66), (0.26 * k, -0.73, 0.56), (0.23 * k, -0.79, 0.42)], [0.04, 0.034, 0.036, 0.018], hi=14, lo=6, rough=0.12, ridges=4, seed=k + 7, skin=f"palp_{s}")
        paint_cane(palp, 4, "4a3325", "2f211b")
        parts += [fang, palp]

    # Legs grow from chitin at the hip into bare thorny wood at the tip.
    for n, d, hip, top, ankle, tip, i, k in legs:
        up = A([0, 0, 1.0])
        mix = lambda a, b, t, off=0, out=0: a * (1 - t) + b * t + up * off + d * out
        path = [hip - d * 0.02, mix(hip, top, 0.2, 0.01), mix(hip, top, 0.55, 0.045), mix(hip, top, 0.88, 0.02), top, mix(top, ankle, 0.14, 0, 0.012), mix(top, ankle, 0.45, 0, 0.045), mix(top, ankle, 0.85, 0, 0.012), ankle, mix(ankle, tip, 0.25, 0, 0.014), mix(ankle, tip, 0.6, 0, 0.022), tip]
        rad = [0.04, 0.056, 0.083, 0.052, 0.046, 0.05, 0.064, 0.036, 0.03, 0.036, 0.024, 0.003]
        leg = cord("leg" + n, path, rad, hi=26, lo=8, step=0.009, lostep=0.052, rough=0.3, ridges=5, twist=2.6, seed=i * 3 + k, flat=0.86)
        knob = sum(np.exp(-(np.linalg.norm(leg.v - j, axis=1) / 0.055) ** 2) for j in (top, ankle))
        leg.push(knob * 0.012 + 0.004 * noise(leg.v, (40, 40, 9), i, 2, ridge=True))
        leg.fill("382a24", 0.5, 0, 0.55, 0.3, 9)
        wood = ramp(leg.along + 0.12 * noise(leg.v, 9, i, 2), 0.3, 0.6)
        leg.fill(BARK, 0.78, 0, 0.6, 0.4, 9, mask=wood)
        leg.tint("8a7350", wood * ramp(noise(leg.v, 13, 2), 0.05, 0.4) * 0.6)
        leg.tint(MOSS, wood * ramp(leg.n[:, 2], 0.3, 0.8) * ramp(noise(leg.v, 7, 5), 0, 0.3) * 0.7)
        leg.times(1 - 0.5 * leg.crease).tint("1d1410", ramp(leg.along, 0.86, 0.97))
        leg.wash(1.2, 0.6, 0.3, 0.7)
        extra = []
        for at, way, l in ((top, up + d * 0.35, 0.13), (ankle, d + up * 0.4, 0.1), (top * 0.5 + ankle * 0.5 + d * 0.05, d + up * 0.7, 0.07), (hip * 0.45 + top * 0.55 + up * 0.11, up - d * 0.3, 0.085), (hip * 0.75 + top * 0.25 + up * 0.07, up, 0.05), (top * 0.75 + ankle * 0.25 + d * 0.07, d + up, 0.09), (top * 0.2 + ankle * 0.8 + d * 0.04, d + up * 0.6, 0.05)):
            extra.append(paint_thorn(thorn("spur", at + way * 0.02, way, l, l * 0.24, bend=d * -0.25, lo=5)))
        whole = merge("leg" + n, [leg] + extra)
        chain = [f"femur{n}", f"tibia{n}", f"tarsus{n}"]
        whole.skin = lambda x, chain=chain: rig.skin(x, chain, k=0.022)
        parts.append(whole)

    # Briars have rooted in the abdomen and burst through the plates.
    r = np.random.default_rng(6)
    stems = [
        ([(0.1, 0.36, 1.2), (0.2, 0.3, 1.42), (0.12, 0.52, 1.56), (-0.05, 0.8, 1.5), (-0.14, 0.98, 1.2), (-0.12, 1.0, 1.0)], [0.036, 0.034, 0.03, 0.026, 0.02, 0.012], 13),
        ([(-0.2, 0.34, 1.12), (-0.38, 0.3, 1.34), (-0.42, 0.52, 1.46), (-0.3, 0.76, 1.36), (-0.16, 0.84, 1.16)], [0.032, 0.03, 0.026, 0.02, 0.012], 10),
        ([(0.26, 0.6, 1.12), (0.44, 0.62, 1.3), (0.46, 0.86, 1.36), (0.32, 1.06, 1.18), (0.18, 1.04, 1.0)], [0.03, 0.028, 0.024, 0.018, 0.01], 9),
        ([(-0.05, 0.62, 1.24), (-0.1, 0.72, 1.5), (-0.24, 0.98, 1.62), (-0.36, 1.24, 1.5)], [0.03, 0.026, 0.017, 0.004], 8),
        ([(0.34, 0.2, 0.8), (0.37, 0.34, 1.1), (0.22, 0.5, 1.33), (-0.06, 0.66, 1.34), (-0.33, 0.82, 1.14), (-0.35, 0.92, 0.8)], [0.024, 0.032, 0.034, 0.032, 0.026, 0.014], 14),
        ([(-0.4, 0.26, 0.86), (-0.4, 0.5, 1.16), (-0.18, 0.72, 1.31), (0.1, 0.95, 1.2), (0.2, 1.06, 0.86)], [0.018, 0.028, 0.028, 0.024, 0.01], 11),
        ([(0.05, -0.22, 0.8), (0.14, -0.2, 0.95), (0.16, 0.0, 1.02), (0.08, 0.2, 0.92)], [0.02, 0.02, 0.017, 0.009], 5),
    ]
    growth, leaves = [], []
    for i, (path, rad, count) in enumerate(stems):
        bits = cane("stem", path, rad, i + 11, count, 0.075)
        growth += bits
        s = spline(path, 24)
        for j in range((4, 4, 4, 3, 3, 3, 1)[i]):
            u = int(r.integers(6, 21))
            way = norm(r.normal(size=3) * [1, 1, 0.5] + [0, 0.2, 0.3])
            l = r.uniform(0.13, 0.2)
            leaves.append(paint_leaf(leaf("leaf", s[u], way, (0, 0, 1), l, l * 0.62, seed=j + i * 7), j + i))
    canes = merge("canes", growth, reach=0.014)
    canes.wash(1.2, 0.6, 0)
    canes.soft = True
    canes.skin = lambda x: mixed(rig, x)
    foliage = merge("leaves", leaves, cut=True, reach=0.02)
    foliage.soft, foliage.skin = True, canes.skin
    parts += [canes, foliage]

    up = {f"leg{n}": (0, 0, 0) for n, *_ in legs}

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = dict(
            move=(0.012 * math.sin(w), 0, -0.02 + 0.016 * math.sin(2 * w)),
            body=(1.5 * math.sin(2 * w + 1), 1.5 * math.sin(w), 2 * math.sin(w + 0.6)),
            belly=(3 * math.sin(2 * w - 0.9), 1.5 * math.sin(w - 0.5), 3 * math.sin(w - 0.4)),
            spinner=(4 * math.sin(2 * w - 1.6), 0, 3 * math.sin(w - 1)),
        )
        for s, k in (("l", 1), ("r", -1)):
            pose["jaw_" + s] = (4 * math.sin(4 * w + k), 0, k * (3 + 3 * math.sin(2 * w)))
            pose["fang_" + s] = (-6 + 6 * math.sin(4 * w + k), 0, 0)
            pose["palp_" + s] = (14 * max(0, math.sin(4 * w + 2 * k)) - 6, 0, 5 * math.sin(6 * w + k))
        # One leg at a time tests the ground.
        for (n, d, *_), start in zip(legs, (0.1, 1.6, 0.9, 2.3, None, None, None, None)):
            if start is not None:
                u = (t - start) / 0.45
                if 0 < u < 1:
                    pose["leg" + n] = tuple(A([0, 0, 0.13 * math.sin(math.pi * u)]) + d * 0.05 * math.sin(2 * math.pi * u))
        return pose

    rest = idle(0)
    fore = lambda a, b, spread_=0: {"leg0_l": (a[0], a[1], a[2]), "leg0_r": (-b[0], b[1], b[2])}
    attack = keyed(
        0.9,
        {
            0.2: dict(move=(0, 0.2, -0.1), body=(-10, 0, 0), belly=(16, 0, 0), jaw_l=(-16, 0, 14), jaw_r=(-16, 0, -14), fang_l=(-42, 0, 0), fang_r=(-42, 0, 0), palp_l=(-30, 0, 10), palp_r=(-30, 0, -10), leg1_l=(0, 0, 0), leg1_r=(0, 0, 0), **fore((0.1, 0.12, 0.42), (0.1, 0.12, 0.42))),
            0.34: dict(move=(0, 0.1, 0.05), body=(-17, 0, 0), leg1_l=(0, -0.05, 0.2), leg1_r=(0, -0.05, 0.2), **fore((0.05, -0.12, 0.72), (0.05, -0.12, 0.72))),
            0.45: dict(move=(0, -0.36, -0.12), body=(13, 0, 0), belly=(-16, 0, 0), spinner=(-14, 0, 0), jaw_l=(8, 0, -3), jaw_r=(8, 0, 3), fang_l=(14, 0, 0), fang_r=(14, 0, 0), palp_l=(20, 0, 0), palp_r=(20, 0, 0), leg1_l=(-0.05, -0.3, 0), leg1_r=(0.05, -0.3, 0), **fore((-0.16, -0.34, 0.0), (-0.16, -0.34, 0.0))),
            0.56: dict(move=(0, -0.37, -0.15), body=(16, 0, 0), belly=(4, 0, 0), spinner=(10, 0, 0), leg1_l=(-0.05, -0.3, 0), leg1_r=(0.05, -0.3, 0), **fore((-0.16, -0.34, 0.0), (-0.16, -0.34, 0.0))),
            0.74: dict(move=(0, -0.08, 0.02), body=(-3, 0, 0), belly=(5, 0, 0), leg1_l=(0, -0.05, 0.06), leg1_r=(0, -0.05, 0.06), **fore((0, -0.08, 0.12), (0, -0.08, 0.05))),
        },
        rest,
    )
    pulse = lambda a, b: dict(belly=(a, 0, 0), spinner=(a * 1.3, 0, 0), jaw_l=(b, 0, -4), jaw_r=(b, 0, 4), fang_l=(b * 2, 0, 0), fang_r=(b * 2, 0, 0))
    down = {"leg0_l": (-0.05, -0.4, 0), "leg0_r": (0.05, -0.4, 0), "leg1_l": (-0.05, -0.32, 0), "leg1_r": (0.05, -0.32, 0)}
    special = keyed(
        1.2,
        {
            0.16: dict(move=(0, 0.1, -0.16), body=(6, 0, 0), belly=(-6, 0, 0)),
            0.44: dict(move=(0, 0.16, 0.24), body=(-46, 0, 0), belly=(34, 0, 0), spinner=(24, 0, 0), jaw_l=(-20, 0, 20), jaw_r=(-20, 0, -20), fang_l=(-64, 0, 0), fang_r=(-64, 0, 0), palp_l=(-50, 0, 24), palp_r=(-50, 0, -24), leg0_l=(0.12, 0.05, 1.35), leg0_r=(-0.12, 0.05, 1.35), leg1_l=(0.06, -0.05, 0.75), leg1_r=(-0.06, -0.05, 0.75), leg2_l=(0.03, 0.06, 0), leg2_r=(-0.03, 0.06, 0)),
            0.56: dict(move=(0, 0.17, 0.27), body=(-50, 0, 0), leg0_l=(0.16, 0.08, 1.42), leg0_r=(-0.16, 0.08, 1.42), leg1_l=(0.06, -0.05, 0.8), leg1_r=(-0.06, -0.05, 0.8)),
            0.7: dict(move=(0, -0.38, -0.16), body=(20, 0, 0), palp_l=(20, 0, 0), palp_r=(20, 0, 0), **pulse(-20, 14), **down),
            0.79: dict(move=(0, -0.38, -0.18), body=(21, 0, 0), **pulse(10, 4), **down),
            0.87: dict(move=(0, -0.38, -0.17), body=(20, 0, 0), **pulse(-10, 14), **down),
            0.95: dict(move=(0, -0.36, -0.15), body=(18, 0, 0), **pulse(9, 4), **down),
            1.09: dict(move=(0, -0.08, 0.03), body=(-4, 0, 0), leg0_l=(0, -0.1, 0.14), leg0_r=(0, -0.1, 0.06), leg1_l=(0, -0.06, 0.03), leg1_r=(0, -0.06, 0.1)),
        },
        rest,
    )
    hurt = keyed(
        0.45,
        {
            0.09: dict(move=(0.05, 0.22, 0.04), body=(-20, 10, 9), belly=(22, 0, -12), spinner=(16, 0, -8), jaw_l=(-20, 0, 16), jaw_r=(-20, 0, -16), palp_l=(-40, 0, 20), palp_r=(-40, 0, -20), leg0_l=(0.05, 0.16, 0.4), leg0_r=(-0.05, 0.2, 0.26), leg1_l=(0, 0.05, 0.12)),
            0.22: dict(move=(0.03, 0.17, -0.1), body=(5, 3, 4), belly=(-10, 0, 5), leg0_l=(0, 0.06, 0.06), leg0_r=(0, 0.08, 0)),
        },
        rest,
    )
    step = lambda x, z: {f"leg{n}": (x, 0, z) for n, *_ in legs}
    dodge = keyed(
        0.5,
        {
            0.07: dict(move=(0.06, 0, -0.16), body=(0, -7, 0)),
            0.22: dict(move=(-0.42, 0.14, 0.16), body=(-6, 16, -8), belly=(8, 0, 12), spinner=(8, 0, 10), **step(-0.42, 0.2)),
            0.33: dict(move=(-0.42, 0.13, -0.14), body=(4, -4, -4), belly=(-8, 0, -4), **step(-0.42, 0)),
        },
        rest,
    )
    curl = {}
    for n, d, hip, top, ankle, tip, i, k in legs:
        # Bend each leg up and over the underside, around the axis across it.
        ax = np.cross(d, [0, 0, 1])
        curl[f"femur{n}"] = tuple(ax * -28 * (1 + 0.12 * (i % 2)))
        curl[f"tibia{n}"] = tuple(ax * -64 * (1 + 0.1 * k))
        curl[f"tarsus{n}"] = tuple(ax * -52)
    loose = lambda w: {f"leg{n}%": (w, 0, 0) for n, *_ in legs}
    half = {c: tuple(A(v) * 0.4) for c, v in curl.items()}
    fall = keyed(
        1,
        {
            0.14: dict(move=(0, 0.16, 0.12), body=(-24, 6, 4), belly=(20, 0, 0), jaw_l=(-22, 0, 18), jaw_r=(-22, 0, -18), leg0_l=(0.05, 0.1, 0.7), leg0_r=(-0.05, 0.1, 0.5), **loose(1)),
            0.36: dict(move=(0.1, 0.24, 0.22), body=(-12, 74, 6), belly=(6, 0, 0), **loose(0.35), **half),
            0.58: dict(move=(0.22, 0.26, -0.14), body=(-6, 162, 10), belly=(-10, 0, 0), spinner=(-14, 0, 0), **loose(0), **{c: tuple(A(v) * 0.55) for c, v in curl.items()}),
            0.7: dict(move=(0.24, 0.26, -0.1), body=(-5, 172, 11), belly=(6, 0, 0), **{c: tuple(A(v) * 0.92) for c, v in curl.items()}),
            1: dict(move=(0.25, 0.26, -0.14), body=(-5, 168, 12), belly=(-2, 0, 0), spinner=(-4, 0, 0), jaw_l=(6, 0, 4), jaw_r=(4, 0, -8), fang_l=(8, 0, 0), fang_r=(-10, 0, 0), palp_l=(20, 0, 0), palp_r=(10, 0, 0), **curl),
        },
        rest,
        hold=True,
    )
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.6, width=2.5, closeups=[((0, -0.5, 0.66), 24, 3.2), ((0, 0.5, 1.1), 75, 4.6), ((0, 0.4, 1.1), 200, 4.6)])


def mixed(rig, x):
    """Growth on the back follows the abdomen, and the front stem the head."""
    w = np.zeros((len(x), len(rig.names)))
    t = ramp(x[:, 1], 0.45, 1.0) * 0.6
    front = 1 - ramp(x[:, 1], 0.0, 0.16)
    front = np.where(x[:, 2] < 1.06, front, 0)
    w[:, rig.index["body"]] = front
    w[:, rig.index["belly"]] = (1 - t) * (1 - front)
    w[:, rig.index["spinner"]] = t * (1 - front)
    return w


build(3, {4: spider})
