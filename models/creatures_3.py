"""Monsters of Thornkeep: Pyre witch, Briar spider, Thorn imp and the Briar King.

Run with tools/blender.sh models/creatures_3.py. Set FOE="4" to build only some.
"""

import math
import numpy as np
from creatures_kit import *

BARK, GREENWOOD, MOSS, THORN = "57453a", "55552c", "59632a", "8a6f4c"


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
        palp = cord("palp_" + s, [(0.13 * k, -0.46, 0.58), (0.23 * k, -0.6, 0.66), (0.26 * k, -0.73, 0.56), (0.23 * k, -0.79, 0.4)], [0.04, 0.034, 0.036, 0.004], hi=14, lo=6, rough=0.12, ridges=4, seed=k + 7, skin=f"palp_{s}")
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


# Thorn imp -----------------------------------------------------------------
def imp(name):
    J = dict(
        hips=(0, 0.1, 0.42), waist=(0, 0.09, 0.52), chest=(0, 0.02, 0.66), neck=(0, -0.09, 0.82), head=(0, -0.15, 0.86), crown=(0, -0.2, 1.2),
        clavicle=(0.05, -0.02, 0.77), shoulder=(0.19, -0.01, 0.78), elbow=(0.36, 0.07, 0.54), wrist=(0.45, -0.07, 0.3), knuckle=(0.47, -0.12, 0.2),
        hip=(0.11, 0.1, 0.4), knee=(0.2, -0.1, 0.29), ankle=(0.2, 0.12, 0.13), ball=(0.22, -0.02, 0.035), toe=(0.24, -0.14, 0.02),
    )
    j = {k: A(v, float) for k, v in J.items()}
    bones = human_bones(J)
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        bones += [
            (f"claw_{s}", f"hand_{s}", j["knuckle"] * m, A([0.475, -0.16, 0.08]) * m),
            (f"ear_{s}", "head", A([0.15, -0.12, 1.02]) * m, A([0.46, 0.0, 1.13]) * m),
        ]
    bones += [
        ("jaw", "head", (0, -0.12, 0.93), (0, -0.34, 0.86)),
        ("tail0", "hips", (0, 0.2, 0.42), (0, 0.38, 0.38)),
        ("tail1", "tail0", (0, 0.38, 0.38), (0, 0.56, 0.44)),
        ("tail2", "tail1", (0, 0.56, 0.44), (0, 0.7, 0.58)),
        ("tuft", "head", (0, -0.12, 1.16), (0, 0.08, 1.36)),
    ]
    springs = [
        dict(bones=["tail0", "tail1", "tail2"], stiff=22, damp=6),
        dict(bones=["ear_l"], stiff=45, damp=6, limit=35),
        dict(bones=["ear_r"], stiff=45, damp=6, limit=35),
        dict(bones=["tuft"], stiff=40, damp=5, limit=40),
    ]
    limbs = [dict(l) for l in HUMAN_LIMBS]
    rig = Rig(name, bones, limbs, springs)

    c = Clay((-0.62, -0.5, -0.02), (0.62, 0.36, 1.32), 0.0062)
    c.limb([j["hips"], (0, 0.06, 0.55), (0, 0.0, 0.68), (0, -0.05, 0.78)], [0.13, 0.15, 0.145, 0.1], k=0.05, tag="trunk")
    c.ball((0, -0.03, 0.54), (0.13, 0.12, 0.12), k=0.06, tag="trunk")
    c.limb([(0.2, 0.0, 0.77), (0, 0.03, 0.8), (-0.2, 0.0, 0.77)], [0.075, 0.085, 0.075], k=0.05, tag="trunk")
    c.limb([j["neck"] + [0, 0.05, -0.05], j["head"]], [0.075, 0.075], k=0.04, tag="trunk")
    # A wide gall of a head, flat on top, with a heavy brow and a split jaw.
    c.ball((0, -0.17, 1.03), (0.2, 0.17, 0.15), turn(8), k=0.04, tag="head")
    c.ball((0, -0.1, 1.09), (0.16, 0.15, 0.13), k=0.06, tag="head")
    c.ball((0, -0.22, 0.91), (0.165, 0.13, 0.075), turn(-8), k=0.03, tag="head")
    c.limb([(0.15, -0.25, 1.1), (0.05, -0.335, 1.055), (-0.05, -0.335, 1.055), (-0.15, -0.25, 1.1)], [0.032, 0.036, 0.036, 0.032], k=0.03, tag="head")
    c.limb([(0, -0.33, 1.06), (0, -0.37, 1.02), (0, -0.365, 0.99)], [0.025, 0.028, 0.02], k=0.02, tag="head")
    for k in (1, -1):
        m = A([k, 1, 1])
        c.ball(A([0.105, -0.29, 0.985]) * m, (0.05, 0.04, 0.03), k=0.03, tag="head")
        c.ball(A([0.082, -0.335, 1.026]) * m, (0.036, 0.04, 0.026), turn(0, 14 * k, 0), k=0.016, op="cut", tag="socket")
        mm = lambda n: j[n] * m
        c.limb([mm("shoulder"), mm("shoulder") * 0.5 + mm("elbow") * 0.5 + [0, 0, 0.0], mm("elbow")], [0.066, 0.052, 0.04], k=0.03, tag="limb")
        c.ball(mm("shoulder") + A([0.03 * k, 0, 0.03]), (0.075, 0.07, 0.065), k=0.03, tag="limb")
        c.ball(mm("elbow") + [0, 0.02, 0], 0.046, k=0.02, tag="limb")
        c.limb([mm("elbow"), mm("elbow") * 0.6 + mm("wrist") * 0.4, mm("wrist")], [0.042, 0.06, 0.038], k=0.02, tag="limb")
        c.limb([mm("hip"), mm("hip") * 0.5 + mm("knee") * 0.5, mm("knee")], [0.085, 0.076, 0.048], k=0.05, tag="limb")
        c.ball(mm("knee") + [0, -0.012, 0.005], 0.052, k=0.02, tag="limb")
        c.limb([mm("knee"), mm("knee") * 0.6 + mm("ankle") * 0.4 + [0, 0.015, 0], mm("ankle")], [0.047, 0.052, 0.032], k=0.02, tag="limb")
        c.limb([mm("ankle"), mm("ball")], [0.034, 0.036], k=0.02, tag="limb")
        for i, (x, y, r) in enumerate(((0.12, -0.12, 0.02), (0.2, -0.17, 0.023), (0.28, -0.14, 0.021), (0.31, -0.06, 0.017))):
            t = A([x * k, y, 0.014])
            c.limb([mm("ball"), mm("ball") * 0.4 + t * 0.6 + [0, 0, 0.022], t], [0.03, r, 0.008], k=0.02, tag="limb")
        c.limb([mm("ankle"), A([0.19 * k, 0.21, 0.02])], [0.026, 0.008], k=0.02, tag="limb")
    talons = {}
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        _, _, tips = hand(c, j["wrist"] * m, (j["knuckle"] - j["wrist"]) * m, A([0.9 * k, 0.1, 0.2]), size=1.45, curl=(14, 22, 20), side=-k, claw=0.075, bone=1.05, tag="limb")
        talons[s] = tips
    # The mouth is a tear in the wood.
    gape = lambda x: 0.948 + 0.55 * np.abs(x) ** 1.6 + 0.008 * np.sin(x * 70)

    def mouth(p):
        inside = np.linalg.norm((p - [0, -0.22, 0.95]) / [0.185, 0.2, 1], axis=1) - 1
        return np.maximum(np.abs(p[:, 2] - gape(p[:, 0])) - 0.017 * (1 - (np.abs(p[:, 0]) / 0.2) ** 2).clip(0.1), inside * 0.15)

    c.field(mouth, (-0.2, -0.45, 0.9), (0.2, -0.08, 1.05), 0.008, "cut")
    v, f = c.mesh(2, 1)
    p = Part("body", v, f, 7000, reach=0.014)
    line = lambda a, b, m=1: (j[a] * [m, 1, 1], j[b] * [m, 1, 1])
    segs = [line("hips", "chest"), line("chest", "neck"), (A([0, -0.1, 0.9]), A([0, -0.14, 1.2]))]
    for m in (1, -1):
        segs += [line("shoulder", "elbow", m), line("elbow", "wrist", m), line("wrist", "knuckle", m), line("hip", "knee", m), line("knee", "ankle", m), line("ankle", "toe", m)]
    q, which = fibers(p.v, segs, 0.07)
    q = q + noise(p.v, 9, 2, 2)[:, None] * 0.02
    grain_ = noise(q, (42, 42, 5.5), 5, 3, ridge=True)
    knots = cells(p.v, 9, 5)[0]
    head_ = ramp(p.v[:, 2] - 0.4 * (p.v[:, 1] + 0.12), 0.88, 0.95) * (np.abs(p.v[:, 0]) < 0.24)
    dark = ramp(p.v[:, 1], -0.33, -0.3) * (np.abs(p.v[:, 2] - gape(p.v[:, 0])) < 0.026) * (p.v[:, 1] < -0.02) * (np.abs(p.v[:, 0]) < 0.19)
    fingers = ramp(-p.v[:, 2], -0.26, -0.18) * (np.abs(p.v[:, 0]) > 0.4)
    p.push(0.0085 * grain_ * (1 - 0.6 * fingers) * (1 - dark) + 0.012 * (1 - ramp(knots, 0.08, 0.3)) * (1 - fingers) + 0.006 * noise(p.v, 14, 8, 2))
    bump = p.curve(10)
    p.fill("5b4836", 0.82, 0, 0.6, 0.4, 9)
    p.tint("7f6a4c", ramp(grain_, 0.4, 0.85) * 0.65)
    p.tint("2f2118", ramp(-grain_, -0.12, 0.35) * 0.85)
    belly = spot(p.v, (0, -0.14, 0.58), 0.13)
    p.tint("9a8560", belly * 0.55)
    p.tint("5d6a30", ramp(noise(p.v, 6, 3, 3) + 0.35 * p.n[:, 2], 0.18, 0.5) * 0.8 * (1 - belly))
    p.tint("2a1a12", ramp(-bump, 0.3, 1.1) * 0.6).tint("a08862", ramp(bump, 0.4, 1.2) * 0.45)
    p.tint("6b2a1c", spot(p.v * [0, 1, 1], (0, -0.3, 0.95), 0.05) * 0.5)
    p.fill("1c0d09", 0.6, 0, 0, 0.1, 6, mask=dark)
    p.tint("150c08", sum(spot(p.v, (0.082 * k, -0.325, 1.026), 0.034) for k in (1, -1)))
    p.wash(1.22, 0.55, 0.3, 0.35)
    radii = dict(hips=0.11, waist=0.12, chest=0.12, neck=0.06, head=0.14, clavicle_l=0.04, clavicle_r=0.04)
    for s in "lr":
        radii.update({f"arm_{s}": 0.045, f"fore_{s}": 0.045, f"hand_{s}": 0.035, f"claw_{s}": 0.035, f"thigh_{s}": 0.065, f"shin_{s}": 0.045, f"foot_{s}": 0.03, f"toes_{s}": 0.02})

    def body_skin(x):
        w = rig.skin(x, radii, k=0.022)
        low = (x[:, 2] < gape(x[:, 0]) + 0.0) & (np.abs(x[:, 0]) < 0.2) & (x[:, 1] < -0.1) & (x[:, 2] > 0.8)
        m = ramp(-x[:, 1], 0.09, 0.17) * low
        jaw = m * (w[:, rig.index["head"]] + w[:, rig.index["neck"]])
        w *= 1 - m[:, None] * 1.0
        w[:, rig.index["jaw"]] += jaw + (m > 0) * 1e-6
        return w

    p.skin = body_skin
    p.detail = 1.0
    parts = [p]

    # Teeth and talons are thorns.
    teeth, lower = [], []
    for i in range(9):
        x = -0.136 + i * 0.034
        y = -0.375 + 5.2 * x * x + 0.024
        l = 0.05 + 0.02 * ((i * 7) % 3)
        teeth.append(paint_thorn(thorn("t", (x, y, gape(x) + 0.018), (0, -0.12, -1), l, 0.0115, bend=(0, 0.2, 0)), "3a2415", "c9b48a"))
        x += 0.017
        if i < 8:
            y = -0.365 + 5.2 * x * x + 0.024
            lower.append(paint_thorn(thorn("t", (x, y, gape(x) - 0.022), (0, -0.15, 1), l * 0.85, 0.011, bend=(0, 0.2, 0)), "3a2415", "c9b48a"))
    parts += [merge("teeth", teeth, skin="head"), merge("fangs", lower, skin="jaw")]
    for s, tips in talons.items():
        nails = [paint_thorn(cord("nail", [a - (b - a) * 0.2, a * 0.6 + b * 0.4, b + [0, 0.012, -0.01]], [0.0135, 0.0115, 0.001], hi=10, lo=5, step=0.008, lostep=0.035), "120b08", "8a6a48") for a, b in tips]
        parts.append(merge("nails_" + s, nails, skin="claw_" + s))
    eyes = []
    for k in (1, -1):
        cl = Clay((0.082 * k - 0.04, -0.36, 0.98), (0.082 * k + 0.04, -0.26, 1.07), 0.003)
        cl.ball((0.082 * k, -0.312, 1.024), 0.024)
        ev, ef = cl.mesh(1)
        e = Part("eye", ev, ef, 90)
        to = norm(e.v - [0.082 * k, -0.312, 1.024]) @ norm([-0.06 * k, -1, -0.08])
        e.fill("c98a1e", 0.12, 0, 0, 0, 5, 0.3).tint("3a1206", 1 - ramp(to, 0.72, 0.86)).tint("0a0503", ramp(to, 0.955, 0.975))
        e.shine("b8740f", ramp(to, 0.75, 0.9) * (1 - ramp(to, 0.95, 0.975)) * 0.8)
        eyes.append(e)
    parts.append(merge("eyes", eyes, skin="head"))

    # Bramble leaves for ears, a crest of shoots and a row of thorns on the spine.
    green, wood = [], []
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        one = paint_leaf(leaf("ear", A([0.14, -0.13, 1.05]) * m, A([1, 0.25, 0.3]) * m, (-0.3 * k, -0.75, 0.6), 0.36, 0.19, curl=0.12, fold=0.35, seed=k, lo=(6, 2)), 3 + k)
        one.skin = lambda x, s=s: rig.skin(x, dict([("ear_" + s, 0.02), ("head", 0.17)]), k=0.02)
        two = paint_leaf(leaf("ear", A([0.15, -0.1, 0.99]) * m, A([1, 0.35, -0.1]) * m, (-0.2 * k, -0.6, 0.7), 0.2, 0.11, curl=0.3, fold=0.35, seed=k + 5, lo=(4, 2)), 9 + k)
        two.skin = one.skin
        green += [merge("ear_" + s, [one, two], skin=one.skin, cut=True, reach=0.02)]
    crest, hips_ = [], []
    r = np.random.default_rng(3)
    for i, (x, y, l) in enumerate(((0, 0.02, 0.24), (0.07, 0.0, 0.2), (-0.075, 0.02, 0.21), (0.03, 0.09, 0.18), (-0.04, 0.1, 0.17))):
        a = A([x, -0.12 + y, 1.17])
        tip = a + A([x * 1.4, 0.55 * l + y, l])
        wood += [paint_cane(cord("shoot", [a - [0, 0, 0.03], a * 0.5 + tip * 0.5 + [x * 0.4, -0.02, 0.02], tip], [0.017, 0.012, 0.004], hi=10, lo=5, lostep=0.06, rough=0.1, ridges=4), i)]
        for h in range(2):
            u = a * (0.45 - 0.4 * h) + tip * (0.55 + 0.4 * h)
            crest.append(paint_leaf(leaf("l", u, r.normal(size=3) * [1, 1, 0.3] + [0, 0.4, 0.5], (0, 0, 1), 0.11, 0.065, seed=i + h, lo=(3, 2)), i + h))
        if i % 2 == 0:
            hc = Clay(tip - 0.06, tip + 0.06, 0.004)
            hc.ball(tip, (0.021, 0.021, 0.027))
            hc.limb([tip + [0, 0, 0.02], tip + [0, 0, 0.04]], [0.009, 0.004], k=0.01)
            hv, hf = hc.mesh(1)
            h = Part("hip", hv, hf, 80).fill("8e1f14", 0.3, 0, 0.3, 0.05, 6)
            wood.append(h.tint("2c1a10", ramp(h.v[:, 2], tip[2] + 0.018, tip[2] + 0.03)))
    top_ = merge("crest", wood)
    top_.skin = lambda x: rig.skin(x, dict(tuft=0.08, head=0.15), k=0.02)
    tuft = merge("crestleaves", crest, cut=True, reach=0.02)
    tuft.skin = top_.skin
    spine = []
    for i, (y, z, l, b) in enumerate(((0.13, 0.85, 0.13, "chest"), (0.19, 0.76, 0.16, "chest"), (0.215, 0.66, 0.15, "chest"), (0.225, 0.56, 0.12, "waist"), (0.23, 0.47, 0.09, "hips"))):
        t = paint_thorn(thorn("spine", (0, y - 0.03, z), (0, 0.8, 0.75), l, l * 0.23, bend=(0, 0.1, -0.35), lo=6))
        t.skin = b
        spine.append(t)
    for s, k in (("l", 1), ("r", -1)):
        for at, way, l, b in (((0.23, 0.0, 0.84), (0.6, 0.15, 0.8), 0.13, "arm"), ((0.27, 0.03, 0.77), (0.9, 0.3, 0.4), 0.09, "arm"), ((0.375, 0.1, 0.54), (0.35, 0.9, 0.3), 0.12, "fore"), ((0.21, -0.14, 0.3), (0.2, -0.8, 0.5), 0.07, "shin")):
            t = paint_thorn(thorn("spur", A(at) * [k, 1, 1], A(way) * [k, 1, 1], l, l * 0.24, lo=5))
            t.skin = f"{b}_{s}"
            spine.append(t)
    whip = [(0, 0.17, 0.43), (0, 0.3, 0.37), (0, 0.44, 0.38), (0, 0.58, 0.45), (0, 0.69, 0.57), (0.02, 0.72, 0.66)]
    tail = merge("tail", cane("tail", whip, [0.05, 0.036, 0.028, 0.022, 0.014, 0.004], 5, 9, 0.05))
    tail.skin = lambda x: rig.skin(x, ["hips", "tail0", "tail1", "tail2"], k=0.03)
    for q in green + [top_, tuft, tail] + spine + parts[3:5]:
        q.soft = True
    parts += green + [top_, tuft, tail] + spine

    crouch = dict(
        move=(0, 0.02, -0.03), hips=(8, 0, 0), waist=(6, 0, 0), chest=(6, 0, 0), neck=(-8, 0, 0), head=(-10, 0, 0),
        arm_l=(-14, 6, 0), arm_r=(-14, -6, 0), fore_l=(-26, 0, 0), fore_r=(-26, 0, 0), hand_l=(6, 0, 0), hand_r=(6, 0, 0), claw_l=(-6, 0, 0), claw_r=(-6, 0, 0),
        foot_l=(0.03, -0.05, 0), foot_r=(-0.03, 0.07, 0),
    )
    crouch["foot_l~"], crouch["foot_r~"] = (0, 0, 12), (0, 0, -16)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c: A(v, float) for c, v in crouch.items()}
        add = lambda c, x: pose.__setitem__(c, pose.get(c, 0) + A(x, float))
        add("move", (0.018 * math.sin(w), 0, 0.014 * math.sin(4 * w)))
        add("hips", (0, 0, 5 * math.sin(w)))
        add("chest", (3 * math.sin(4 * w - 0.6), 0, 5 * math.sin(w - 0.4)))
        # Quick bird-like looks around.
        gaze = lambda a, b: ramp(t, a, a + 0.12) - ramp(t, b, b + 0.14)
        add("head", (3 * math.sin(4 * w - 1.2), 16 * gaze(0.9, 1.7) - 9 * gaze(2.05, 2.7), 18 * gaze(0.9, 1.7) - 22 * gaze(2.05, 2.7)))
        add("jaw", (6 + 6 * math.sin(4 * w) + 12 * gaze(1.2, 1.4), 0, 0))
        for s, k in (("l", 1), ("r", -1)):
            add("arm_" + s, (4 * math.sin(4 * w - 1 + k), 0, 3 * k * math.sin(2 * w)))
            add("fore_" + s, (5 * math.sin(4 * w - 1.6 + k), 0, 0))
            add("claw_" + s, (16 * math.sin(6 * w + 1.4 * k), 0, 0))
        add("tail0", (0, 0, 16 * math.sin(2 * w)))
        return pose

    rest = {c: tuple(v) for c, v in idle(0).items()}
    attack = keyed(0.9, {
        0.2: dict(move=(0.02, 0.1, -0.08), hips=(4, 0, -22), chest=(-4, 0, -34), head=(-6, 0, 44), jaw=(26, 0, 0), arm_r=(24, 62, -30), fore_r=(-86, 0, 0), hand_r=(-24, 0, 0), claw_r=(-34, 0, 0), arm_l=(-40, -8, 0), fore_l=(-50, 0, 0), foot_r=(-0.03, 0.12, 0)),
        0.32: dict(move=(0.02, 0.06, -0.05), hips=(4, 0, -26), chest=(-8, 0, -42), arm_r=(10, 88, -20), fore_r=(-70, 0, 0), claw_r=(-40, 0, 0), foot_l=(0.03, -0.08, 0.05)),
        0.45: dict(move=(0, -0.16, -0.07), hips=(18, 0, 12), waist=(10, 0, 4), chest=(12, 0, 16), head=(-24, 0, -20), jaw=(8, 0, 0), arm_r=(-88, 14, 16), fore_r=(-6, 0, 6), hand_r=(14, 0, 0), claw_r=(6, 0, 0), arm_l=(26, 14, 0), fore_l=(-20, 0, 0), foot_l=(0.04, -0.18, 0)),
        0.57: dict(move=(0, -0.18, -0.1), hips=(20, 0, 32), chest=(18, 0, 50), head=(-20, 0, -58), arm_r=(-52, -22, 62), fore_r=(-34, 0, 10), claw_r=(-22, 0, 0), arm_l=(32, 18, 0), foot_l=(0.04, -0.18, 0)),
        0.74: dict(move=(0, -0.03, 0.0), hips=(6, 0, 6), chest=(2, 0, 10), head=(-6, 0, -12), foot_l=(0.03, -0.09, 0.03)),
    }, rest, lag=dict(head=0.02))
    both = lambda arm, fore, claw: dict(arm_l=(arm[0], -arm[1], arm[2]), arm_r=(arm[0], arm[1], -arm[2]), fore_l=(fore, 0, 0), fore_r=(fore, 0, 0), claw_l=(claw, 0, 0), claw_r=(claw, 0, 0))
    air = lambda y, z: dict(foot_l=(0.02, y, z), foot_r=(-0.02, y + 0.1, z + 0.05))
    special = keyed(1.2, {
        0.22: dict(move=(0, 0.1, -0.15), hips=(22, 0, 0), waist=(12, 0, 0), chest=(16, 0, 0), head=(-38, 0, 0), jaw=(4, 0, 0), **both((46, 22, 0), -30, 10)),
        0.32: dict(move=(0, 0.06, -0.15), hips=(24, 0, 0), **both((50, 24, 0), -24, 10)),
        0.42: dict(move=(0, -0.02, 0.2), hips=(-6, 0, 0), waist=(-8, 0, 0), chest=(-16, 0, 0), head=(-4, 0, 0), jaw=(34, 0, 0), **both((-120, 26, 0), -30, -30), **air(0.08, 0.16)),
        0.54: dict(move=(0, -0.1, 0.42), hips=(-14, 0, 0), waist=(-12, 0, 0), chest=(-26, 0, 0), head=(12, 0, 0), jaw=(40, 0, 0), **both((-172, 20, 0), -46, -40), **air(0.14, 0.46)),
        0.7: dict(move=(0, -0.2, -0.1), hips=(30, 0, 0), waist=(16, 0, 0), chest=(16, 0, 0), head=(-42, 0, 0), jaw=(10, 0, 0), foot_l=(0.05, -0.2, 0), foot_r=(-0.05, 0.02, 0), **both((-84, 6, 0), -14, 8)),
        0.84: dict(move=(0, -0.2, -0.09), hips=(28, 0, 3), chest=(14, 0, 5), head=(-36, 8, 0), jaw=(22, 0, 0), foot_l=(0.05, -0.2, 0), foot_r=(-0.05, 0.02, 0), **both((-74, 4, 0), -26, -16)),
        1.0: dict(move=(0, -0.06, 0.02), hips=(10, 0, 0), chest=(4, 0, 0), head=(-12, 0, 0), foot_l=(0.03, -0.12, 0.05), foot_r=(-0.03, 0.04, 0.0)),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.03, 0.16, 0.01), hips=(-18, 0, 12), chest=(-26, 0, 22), head=(-18, 16, -26), jaw=(32, 0, 0), arm_l=(-60, -34, 0), arm_r=(-20, 48, 0), fore_l=(-60, 0, 0), fore_r=(-70, 0, 0), claw_l=(-30, 0, 0), claw_r=(-30, 0, 0), foot_r=(-0.03, 0.18, 0.02)),
        0.22: dict(move=(0.02, 0.11, -0.07), hips=(10, 0, 4), chest=(12, 0, 6), head=(6, 0, 8), jaw=(10, 0, 0), foot_r=(-0.03, 0.18, 0)),
    }, rest)
    hop = lambda x, z: dict(foot_l=(x + 0.03, 0.0, z), foot_r=(x - 0.03, 0.05, z * 1.4))
    dodge = keyed(0.5, {
        0.06: dict(move=(0.03, 0.02, -0.11), hips=(14, -6, 0)),
        0.2: dict(move=(-0.36, 0.14, 0.2), hips=(-8, -26, 20), chest=(-10, -14, 14), head=(6, 30, -24), jaw=(20, 0, 0), arm_l=(-30, -56, 0), arm_r=(-20, 74, 0), **hop(-0.36, 0.3)),
        0.32: dict(move=(-0.38, 0.12, -0.13), hips=(20, 8, 6), chest=(12, 0, 0), head=(-22, 0, 0), arm_l=(20, -16, 0), arm_r=(20, 16, 0), **hop(-0.38, 0)),
    }, rest)
    fall = topple(rest, 0.27, back=0.3, roll=14, legs=dict(thigh_l=(38, 0, -22), shin_l=(-6, 0, 0), thigh_r=(56, 0, 16), shin_r=(-26, 0, 0)), arms=dict(arm_l=(12, -52, 0), arm_r=(18, 30, 0), fore_l=(-10, 0, 0), fore_r=(-22, 0, 0), claw_l=(-40, 0, 0), claw_r=(-46, 0, 0), jaw=(20, 0, 0)), early=dict(jaw=(36, 0, 0), arm_l=(-70, -40, 0), arm_r=(-60, 50, 0)))
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.35, closeups=[((0, -0.15, 1.0), 25, 2.2), ((0, 0, 0.7), 70, 3.6), ((0, 0, 0.8), 190, 3.6)])


# Pyre witch ----------------------------------------------------------------
def charred(p, amount, seed=0, scale=16, glow=1.0, color="ff5a12", heat=0.0):
    """Burned skin or wood: black flakes with embers left in the cracks."""
    near, second, ident = cells(p.v + noise(p.v, 14, seed)[:, None] * 0.012, scale, seed)
    crack = 1 - ramp(second - near, 0.015, 0.03 + 0.1 * ramp(noise(p.v, 6, seed + 9, 2), -0.2, 0.4))
    amount = np.clip(amount, 0, 1)
    p.push(-0.003 * crack * amount)
    p.fill("1a1513", 0.8, 0, 0.35, 0.5, 9, mask=amount)
    p.tint("4a443f", amount * ramp(noise(p.v, 18, seed + 2, 2), 0.1, 0.4) * 0.5)
    hot = crack * ramp(noise(p.v, 8, seed + 4, 2) + heat, -0.02, 0.32) * ramp(amount, 0.6, 1) * glow
    p.tint("ff7a22", hot)
    return p.shine(color, hot * 0.9)


def witch(name):
    S = 1.06
    J = human_joints(S)
    pack = A([0, 0.2, 1.22])
    skirt = Skirt("hem", "hips", (0, 0.02), 1.06, 0.06, 0.15, 0.4, count=8, stiff=16, damp=6, sag=0.05, limit=35)
    hair = Skirt("hair", "head", (0, 0.0), 1.62, 1.2, 0.1, 0.15, count=5, start=70, span=220, stiff=14, damp=5, sag=0.05, limit=45)
    bones = human_bones(J) + finger_bones(J) + skirt.bones + hair.bones + [("pyre", "chest", pack, pack + [0, 0.03, 0.7])]
    rig = Rig(name, bones, HUMAN_LIMBS, skirt.springs + hair.springs + [dict(bones=["pyre"], stiff=60, damp=5, limit=9)])
    v, f, balls = human("GEO-body_female_realistic", J, hands=True, eyes=True, thick=dict(hand=1.16, fore=1.0, neck=0.95))
    whole = Part("body", v, f)
    skin_ = human_skin(rig, whole)

    # Skin shows at the head, hands and feet.
    reach = np.abs(v[:, 0])
    show = (v[:, 2] > 1.36) & (reach < 0.2) | (reach > 0.3) & (v[:, 2] < 1.2) & (v[:, 2] > 0.6) | (v[:, 2] < 0.32)
    bv, bf = keep(v, f, show)
    p = Part("skin", bv, bf, 5200, skin=skin_[show], reach=0.012)
    p.detail = 1.55
    face = lambda x, y, z: spot(p.v, A([x, y, z]) * S, 0.02 * S)
    for k in (1, -1):
        eye = balls[0 if k > 0 else 1][0].mean(0)
        # Gaunt: hollow cheeks and temples, sharp cheekbones.
        p.push(-0.010 * spot(p.v, eye + [0.016 * k, 0.012, -0.062], 0.024) - 0.006 * spot(p.v, eye + [0.034 * k, 0.03, 0.028], 0.02) + 0.004 * spot(p.v, eye + [0.02 * k, 0.0, -0.03], 0.014))
        p.push(0.004 * spot(p.v, eye + [0, -0.012, 0.024], 0.013))
    p.fill("9c8c80", 0.62, 0, 0.3, 0.1, 6, 0.8)
    p.tint("6e5a52", ramp(noise(p.v, 12, 3, 3), 0.0, 0.4) * 0.5)
    for k in (1, -1):
        eye = balls[0 if k > 0 else 1][0].mean(0)
        p.tint("3a2622", spot(p.v, eye + [0, -0.01, 0], 0.024) * 0.9)
        # Soot has run from the eyes.
        run = np.exp(-(((p.v[:, 0] - eye[0] - 0.003 * np.sin(p.v[:, 2] * 90)) / 0.0055) ** 2)) * ramp(p.v[:, 2], eye[2] - 0.085, eye[2] - 0.01) * (p.v[:, 2] < eye[2]) * (p.v[:, 1] < -0.05)
        p.tint("241a18", run * 0.85)
    eye = (balls[0][0].mean(0) + balls[1][0].mean(0)) / 2
    lips = np.exp(-((np.abs(p.v[:, 0]) / 0.024) ** 4) - ((p.v[:, 2] - eye[2] + 0.077) / 0.009) ** 2) * (p.v[:, 1] < eye[1])
    p.tint("5a3630", lips * 0.8)
    scalp = ramp(p.v[:, 2] - eye[2] - 0.05 + 0.95 * np.maximum(p.v[:, 1] - eye[1] - 0.03, 0), 0, 0.01)
    p.tint("2a2220", scalp)
    arm = ramp(-p.v[:, 2], -1.16, -0.92) * (np.abs(p.v[:, 0]) > 0.28)
    foot = 1 - ramp(p.v[:, 2], 0.1, 0.3)
    side_ = ramp(p.v[:, 0] * 1.0 + 0.03 * noise(p.v, 20, 5, 2), 0.02, 0.05) * ramp(-p.v[:, 2], -eye[2] - 0.02, -eye[2] + 0.06) * (np.abs(p.v[:, 0]) < 0.2)
    charred(p, np.maximum(np.maximum(arm * 1.15, foot), side_ * 0.95) + 0.25 * noise(p.v, 24, 6, 2) * (arm + side_ > 0.05), 2, 42, heat=0.12)
    p.wash(1.16, 0.62, 0.3, 0.5)
    parts = [p]
    eyes = []
    for ev, ef in balls:
        e = Part("eye", ev, ef, 100)
        c = ev.mean(0)
        to = norm(ev - c) @ norm([0, -1, -0.06])
        e.fill("1c1311", 0.15, 0, 0, 0, 5, 0.6).tint("ff8a2a", ramp(to, 0.83, 0.9) * (1 - ramp(to, 0.97, 0.985)))
        e.shine("ff6a14", ramp(to, 0.83, 0.9) * (1 - ramp(to, 0.97, 0.985)))
        eyes.append(e)
    parts.append(merge("eyes", eyes, skin="head"))

    # A coarse shift, scorched from the hem up, under a laced wool bodice.
    linen = lambda q, seed: q.fill("8d8070", 0.92, 0, 0.35, 0.45, 12).tint("5f5346", ramp(noise(q.v, 7, seed, 3), 0.0, 0.4) * 0.6)
    fold = lambda x: 0.004 * noise(x, (13, 13, 5), 3, 2) + 0.0022 * noise(x, 34, 5)
    neckline = 1.418 + 0.05 * ramp(v[:, 1], -0.05, 0.06) + 0.5 * np.maximum(reach - 0.05, 0) + 0.006 * noise(v, 22, 4)
    torso = np.min([neckline - v[:, 2], v[:, 2] - 1.0, 0.36 - reach, np.where(v[:, 2] < 1.2, 0.24 - reach, 1)], 0)
    shift = shell("shift", v, f, torso, 0.008, 1300, fold, skin=skin_)
    linen(shift, 2).wash(1.15, 0.6, 0)
    trunk = np.min([0.178 - reach + 0.02 * (v[:, 2] - 1.2), v[:, 2] - 1.02, 1.315 + 0.3 * np.maximum(v[:, 1], 0) + 0.35 * np.abs(reach - 0.02) - v[:, 2]], 0)
    lace = shell("bodice", v, f, trunk, 0.017, 1300, lambda x: 0.0025 * noise(x, (30, 30, 7), 6, 2), skin=skin_)
    lace.fill("4a3029", 0.8, 0, 0.6, 0.4, 11).tint("2c1c18", ramp(noise(lace.v, 9, 7, 2), 0, 0.4) * 0.6)
    front = lace.v[:, 1] < 0
    slit = np.exp(-((lace.v[:, 0] / 0.012) ** 2)) * front
    lace.push(-0.006 * slit)
    lace.tint("8d8070", slit)
    seam = np.exp(-(((np.abs(lace.v[:, 0]) - 0.075 - 0.12 * (lace.v[:, 2] - 1.05)) / 0.004) ** 2))
    lace.tint("23150f", seam * 0.8)
    parts += [shift, lace]
    ties = []
    zs = np.linspace(1.07, 1.3, 7)
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons([tuple(x) for x in lace.v], [tuple(q) for q in lace.f])

    def on_chest(x, z, off=0.006):
        hit = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        return A([x, (hit[0].y if hit[0] else -0.1) - off, z])

    for a, b in zip(zs[:-1], zs[1:]):
        for k in (1, -1):
            ties.append(rope("tie", [on_chest(0.03 * k, a), on_chest(0, (a + b) / 2, 0.009), on_chest(-0.03 * k, b)], 0.0042, lo=4, lostep=0.04, color="b09a72"))
    t = merge("ties", ties)
    t.skin = lambda x: rig.skin(x, dict(waist=0, chest=0), k=0.05)
    parts.append(t)

    # The skirt hangs over the legs. Fire has eaten its hem.
    def cone(u, w):
        a = u * 2 * np.pi
        r = 0.14 + 0.36 * w**0.85
        r = r * (1 + (0.05 + 0.1 * w) * np.cos(a * 11 + 2 * np.sin(a * 2)))
        return np.stack([r * np.sin(a) * 1.05, 0.02 - r * np.cos(a) * 0.94, 1.09 - 1.03 * w], -1)

    sv, sf, su, sw = sheet(cone, 88, 26, wrap=True)
    legs_ = (v[:, 2] < 1.12) & (reach < 0.33)
    lv, lf = capped(*keep(v, f, legs_ & ~((reach > 0.25) & (v[:, 2] > 0.6))))
    lv, lf = reduced(lv, lf, 6000)
    sv = drape(sv, sf, np.where(sw < 0.05, 1.0, 0.0), [(lv, lf)], frames_=34, stiff=3, gap=0.012)

    def burnt(u, w):
        a = u * 2 * np.pi
        q = np.stack([np.cos(a), np.sin(a), w * 2.6], -1)
        jag = noise(q, 3.1, 4, 4) * 0.34 + 0.05 * noise(q, 17, 5)
        hem = w - (0.88 + jag * 0.62)
        hole = (noise(q, 3.4, 9, 2) - 0.47 - 0.35 * (1 - ramp(w, 0.45, 0.8))) * 0.5
        return np.maximum(hem, hole)

    dress = cloth("skirt", sv, sf, su, sw, burnt, tris=1700, wrinkle=0.0025, seed=5)
    linen(dress, 4)
    near = burnt(dress.u, dress.w)
    scorch = ramp(near + 0.12 * noise(dress.v, 11, 6, 3), -0.3, -0.03)
    dress.tint("5a4030", ramp(scorch, 0.0, 0.45) * 0.85).tint("191412", ramp(scorch, 0.4, 0.95))
    dress.times(1 + 0.25 * np.clip(dress.curve(20), -1, 0.6))
    rim = ramp(near + 0.012 * noise(dress.v, 40, 8), -0.02, -0.006) * ramp(noise(dress.v, 6, 12, 2), -0.1, 0.25)
    dress.tint("ff8a30", rim).shine("ff5a10", rim)
    dress.wash(1.15, 0.6, 0.25, 0.5)
    dress.skin = lambda x: skirt.skin(rig, x)
    parts.append(dress)
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        sh, el, wr = J["shoulder"] * m, J["elbow"] * m, J["wrist"] * m
        gv, gf, gu, gw = sleeve([sh * 0.45 + el * 0.55, el, el * 0.5 + wr * 0.5, el * 0.12 + wr * 0.88], 0.058, 0.115, drop=0.15)

        def torn(u, w, k=k):
            a = u * 2 * np.pi
            q = np.stack([np.cos(a), np.sin(a), w * 1.5 + 9 * k], -1)
            return w - (0.86 + 0.5 * noise(q, 2.7, 4, 4) * 0.45 + 0.04 * noise(q, 15, 2))

        arm_ = cloth("sleeve_" + s, gv, gf, gu, gw, torn, tris=420, wrinkle=0.003, seed=k + 3)
        linen(arm_, 9 + k)
        near = torn(arm_.u, arm_.w)
        arm_.tint("3c2a20", ramp(near, -0.35, -0.12) * 0.8).tint("15100e", ramp(near, -0.16, -0.05))
        rim = ramp(near, -0.022, -0.006) * ramp(noise(arm_.v, 8, 12, 2), -0.1, 0.2)
        arm_.tint("ff8a30", rim).shine("ff5a10", rim).wash(1.15, 0.6, 0)
        arm_.skin = lambda x, s=s: rig.skin(x, [f"arm_{s}", f"fore_{s}"], k=0.03)
        parts.append(arm_)

    # The ropes that tied her to the stake.
    ropes = []
    for z, tilt, r_ in ((1.075, 4, 0.0), (1.098, -3, 0.002), (1.122, 2, 0.0)):
        ropes.append(rope("rope", ring((0, 0.012, z), 0.166 + r_, 0.134 + r_, 14, tilt, 0.004, z * 9), 0.0125, seed=int(z * 100), closed=True))
    ropes.append(rope("rope", [(0.05, -0.14, 1.1), (0.075, -0.17, 1.06), (0.08, -0.175, 0.96), (0.095, -0.185, 0.84), (0.085, -0.2, 0.74)], [0.013, 0.013, 0.012, 0.012, 0.02], seed=3))
    ropes.append(rope("rope", [(0.05, -0.14, 1.1), (0.03, -0.17, 1.05), (0.03, -0.18, 0.95), (0.015, -0.19, 0.88)], [0.013, 0.013, 0.012, 0.019], seed=4))
    for q in ropes:
        q.tint("2a1c14", ramp(noise(q.v, 10, 5, 2), 0.05, 0.35) * 0.8)
    band = merge("ropes", ropes)
    band.skin = lambda x: np.where((x[:, 2] > 1.03)[:, None], rig.skin(x, dict(hips=0, waist=0), k=0.03), skirt.skin(rig, x, 0.05))
    parts.append(band)
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        el, wr = J["elbow"] * m, J["wrist"] * m
        d = norm(wr - el)
        a = norm(np.cross(d, [0, 0, 1]))
        b = np.cross(d, a)
        c = wr - d * 0.035
        loop = [c + d * 0.012 * (i / 8 - 1) + (a * math.cos(i * math.pi / 4) * 0.034 + b * math.sin(i * math.pi / 4) * 0.031) for i in range(17)]
        tail_ = [loop[-1], loop[-1] + [0.01 * k, -0.01, -0.03], loop[-1] + [0.015 * k, -0.005, -0.11], loop[-1] + [0.01 * k, 0.005, -0.19]]
        cuff = merge("cuff", [rope("rope", loop, 0.0105, seed=5), rope("rope", tail_, [0.01, 0.01, 0.009, 0.015], seed=6)], skin=f"fore_{s}")
        parts.append(cuff)

    # She still carries the stake and the wood that was stacked for her.
    rng = np.random.default_rng(12)
    wood = []
    stake = cord("stake", [(0.02, 0.2, 0.62), (0.0, 0.215, 1.2), (-0.03, 0.235, 1.8), (-0.05, 0.25, 2.2)], [0.058, 0.055, 0.05, 0.03], hi=30, lo=9, step=0.012, lostep=0.2, rough=0.12, ridges=5, twist=0.4, seed=2)
    wood.append(stake)
    for i in range(24):
        u = (i + 0.5) / 24
        a = math.radians(-62 + 124 * u + rng.uniform(-7, 7))
        length = rng.uniform(0.62, 0.95) * (1.12 - 0.3 * abs(2 * u - 1))
        low = A([rng.uniform(-0.09, 0.09) - 0.16 * math.sin(a), 0.2 + rng.uniform(-0.03, 0.09), 1.0 + rng.uniform(-0.12, 0.05)])
        d = A([math.sin(a), rng.uniform(0.0, 0.3), math.cos(a)])
        bend_ = A([rng.uniform(-0.05, 0.05), rng.uniform(-0.03, 0.04), 0])
        r_ = rng.uniform(0.012, 0.024)
        wood.append(cord("stick", [low, low + d * length * 0.4 + bend_, low + d * length * 0.75 - bend_ * 0.4, low + d * length], [r_, r_ * 0.95, r_ * 0.8, r_ * 0.45], hi=12, lo=5, step=0.014, lostep=0.26, rough=0.2, ridges=4, seed=i))
    for i, q in enumerate(wood):
        q.fill("5c4636", 0.85, 0, 0.55, 0.5, 9).tint("8c745a", ramp(noise(q.v, (30, 30, 6), i, 2), 0.1, 0.4) * 0.5)
        q.times(1 - 0.5 * q.crease)
        burn = ramp(q.along + 0.16 * noise(q.v, 9, i, 2), 0.4, 0.68)
        charred(q, burn, i, 46, ramp(q.along, 0.6, 0.9))
        tip = ramp(q.along + 0.03 * noise(q.v, 60, i), 0.955, 0.985) * (i % 3 != 1)
        q.tint("ff7a22", tip).shine("ff5210", tip)
    bundle = merge("pyre", wood, skin="pyre", reach=0.012)
    bundle.wash(1.15, 0.6, 0)
    bundle.detail = 0.85
    straps = []
    for z, rx, ry in ((1.0, 0.13, 0.075), (1.03, 0.135, 0.078), (1.3, 0.2, 0.085), (1.33, 0.205, 0.085)):
        straps.append(rope("rope", ring((0, 0.215, z), rx, ry, 12, 0, 0.012, z * 5), 0.012, seed=int(z * 50), closed=True))
    for k in (1, -1):
        pts = [(0.1 * k, 0.17, 1.32), (0.125 * k, 0.09, 1.462), (0.13 * k, 0.0, 1.47), (0.125 * k, -0.075, 1.38), (0.135 * k, -0.115, 1.27), (0.16 * k, -0.06, 1.16), (0.15 * k, 0.08, 1.1), (0.08 * k, 0.17, 1.05)]
        q = rope("rope", pts, 0.0135, seed=k + 9)
        straps.append(q)
    st = merge("straps", straps)
    st.skin = lambda x: rig.skin(x, dict(chest=0.0, waist=0.0), k=0.06) * np.where(x[:, 1] > 0.15, 0, 1)[:, None] + np.where(x[:, 1] > 0.15, 1, 0)[:, None] * (np.arange(len(rig.names)) == rig.index["pyre"])
    parts += [bundle, st]

    # Hair: a parted, matted mass with loose singed locks over it.
    crown = A([0, eye[1] + 0.092, eye[2] + 0.035])
    line_ = v[:, 2] - eye[2] - 0.062 + 0.95 * np.maximum(v[:, 1] - eye[1] - 0.03, 0)
    cap = shell("cap", v, f, np.minimum(line_, eye[2] + 0.2 - v[:, 2] + 1), 0.011, 420, skin="head")
    away = cap.v - crown
    strand = np.abs(np.sin(np.arctan2(away[:, 2], away[:, 1]) * 26 + 2.5 * noise(cap.v, 14, 3)))
    cap.push(0.006 * strand - 0.004 * np.exp(-((cap.v[:, 0] - 0.012) / 0.005) ** 2))
    locks = [cap.fill("352b27", 0.6, 0, 0.6, 0.3, 14).tint("5e514a", ramp(strand, 0.6, 1) * 0.5)]
    for i in range(64):
        k = 1 if i % 2 else -1
        u = (i // 2 + 0.5) / 32
        # Roots run along the parting from the brow to the back of the head.
        a = math.radians(38 + 150 * u)
        root = crown + [0.012 + 0.008 * k, -0.098 * math.cos(a), 0.103 * math.sin(a) + 0.006]
        a2 = math.radians(50 + 130 * u)
        side = crown + [0.09 * k * math.sin(a2) ** 0.6, -0.105 * math.cos(a2), 0.012 - 0.05 * (1 - math.sin(a2))]
        mid_ = root * 0.45 + side * 0.55 + A([0.028 * k, 0, 0.034])
        l = rng.uniform(0.24, 0.46) * (0.8 + 0.3 * math.sin(a2))
        out = norm(side - crown) * [1, 1, 0]
        sway = rng.uniform(-0.03, 0.03, 3) * [1, 1, 0]
        low = side + out * 0.03 + [0.012 * k, 0.012, -l * 0.5] + sway
        end = side + out * 0.045 + [0.01 * k, 0.02, -l] + sway * 2.4
        w_ = rng.uniform(0.017, 0.027)
        q = cord("lock", [root, mid_, side + out * 0.012, low, end], [w_ * 0.5, w_, w_, w_ * 0.8, 0.002], hi=10, lo=4, step=0.018, lostep=0.085, rough=0.25, ridges=4, twist=6, seed=i, flat=0.4, skin="head")
        q.fill("3a302c", 0.6, 0, 0.6, 0.3, 14).tint("6b5d54", ramp(noise(q.v, (40, 40, 5), i, 2), 0.05, 0.4) * 0.7)
        q.times(1 - 0.5 * q.crease)
        hot = ramp(q.along, 0.93, 0.985) * (i % 4 == 0)
        q.tint("ff7a22", hot).shine("ff5210", hot * 0.9)
        locks.append(q)
    mane = merge("hair", locks, reach=0.012)
    mane.wash(1.25, 0.6, 0)
    mane.skin = lambda x: np.where((x[:, 2] > 1.6)[:, None], np.eye(len(rig.names))[rig.index["head"]], hair.skin(rig, x, 0.3))
    parts.append(mane)

    G = lambda s, a: {"fing_" + s: curl(rig, s, a)}
    stance = dict(
        move=(0, 0, -0.012), hips=(2, 0, 0), waist=(3, 0, 0), chest=(5, 0, 0), neck=(8, 0, 0), head=(-4, 0, 0),
        arm_l=(-14, -4, -14), arm_r=(-20, 6, 16), fore_l=(-58, 0, -16), fore_r=(-66, 0, 18), hand_l=(-10, 0, 30), hand_r=(-10, 0, -30),
        foot_l=(-0.06, -0.06, 0), foot_r=(0.06, 0.07, 0), **G("l", 22), **G("r", 26),
    )

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c: A(x, float) for c, x in stance.items()}
        add = lambda c, x: pose.__setitem__(c, pose.get(c, 0) + A(x, float))
        b = math.sin(w)
        add("move", (0.014 * math.sin(w + 0.5), 0, 0.005 * math.sin(2 * w)))
        add("hips", (0, -1.4 * math.sin(w + 0.5), 0))
        add("chest", (1.8 * math.sin(2 * w - 0.4), 1.6 * math.sin(w), 3 * b))
        add("head", (2.4 * math.sin(2 * w - 1), 5 * math.sin(w - 0.8), -5 * b))
        for s, k in (("l", 1), ("r", -1)):
            add("arm_" + s, (3 * math.sin(2 * w - 0.8 + k * 0.6), 2 * k * math.sin(w), 0))
            add("fore_" + s, (4 * math.sin(2 * w - 1.4 + k * 0.6), 0, 0))
            pose["fing_" + s] = A(curl(rig, s, 24 + 13 * math.sin(4 * w + 1.5 * k)))
        return pose

    rest = {c: tuple(x) for c, x in idle(0).items()}
    attack = keyed(0.9, {
        0.2: dict(move=(-0.02, 0.07, -0.05), hips=(-3, 0, -20), waist=(-3, 0, -10), chest=(-8, 0, -20), head=(4, 0, 38), arm_r=(34, 26, 10), fore_r=(-96, 0, 10), hand_r=(-30, 0, -20), arm_l=(-62, -14, -10), fore_l=(-34, 0, -10), **G("r", 46)),
        0.33: dict(move=(-0.02, 0.06, -0.06), hips=(-2, 0, -22), chest=(-9, 0, -24), head=(2, 0, 42), arm_r=(26, 38, 16), fore_r=(-108, 0, 10), **G("r", 52)),
        0.45: dict(move=(0.02, -0.1, -0.05), hips=(8, 0, 16), waist=(6, 0, 8), chest=(12, 0, 16), neck=(0, 0, 0), head=(-10, 0, -32), arm_r=(-92, 6, 14), fore_r=(-8, 0, 0), hand_r=(-52, 0, 0), arm_l=(24, -22, 0), fore_l=(-40, 0, 0), foot_l=(-0.04, -0.2, 0), **G("r", -14)),
        0.56: dict(move=(0.02, -0.12, -0.06), hips=(9, 0, 20), chest=(14, 0, 20), head=(-10, 0, -38), arm_r=(-86, 0, 18), fore_r=(-14, 0, 0), hand_r=(-40, 0, 0), foot_l=(-0.04, -0.2, 0), **G("r", -4)),
        0.74: dict(move=(0, -0.03, -0.01), hips=(3, 0, 5), chest=(6, 0, 6), head=(-5, 0, -8), arm_r=(-48, 6, 16), fore_r=(-44, 0, 8), foot_l=(-0.05, -0.1, 0.03)),
    }, rest)
    pair = lambda a, b, h, g: {"arm_l": (a[0], -a[1], -a[2]), "arm_r": a, "fore_l": (b[0], -b[1], -b[2]), "fore_r": b, "hand_l": (h, 0, 20), "hand_r": (h, 0, -20), **G("l", g), **G("r", g)}
    special = keyed(1.2, {
        0.3: dict(move=(0, 0.02, -0.14), hips=(12, 0, 0), waist=(12, 0, 0), chest=(20, 0, 0), neck=(14, 0, 0), head=(16, 0, 0), **pair((-46, -30, 46), (-96, 0, 24), 10, 66)),
        0.42: dict(move=(0, 0.02, -0.15), hips=(13, 0, 0), waist=(13, 0, 0), chest=(22, 0, 0), head=(18, 0, 0), **pair((-44, -32, 48), (-100, 0, 24), 12, 72)),
        0.58: dict(move=(0, -0.03, 0.03), hips=(-5, 0, 0), waist=(-8, 0, 0), chest=(-16, 0, 0), neck=(-10, 0, 0), head=(-20, 0, 0), **pair((-96, 60, 0), (-34, 0, 0), -30, 10)),
        0.7: dict(move=(0, -0.05, 0.035), hips=(-7, 0, 0), waist=(-10, 0, 0), chest=(-20, 0, 0), neck=(-12, 0, 0), head=(-24, 0, 0), foot_l=(-0.04, -0.14, 0), **pair((-78, 98, 0), (-12, 0, 0), -34, -18)),
        0.8: dict(chest=(-18, 0, 3), head=(-22, 3, 0), foot_l=(-0.04, -0.14, 0), **pair((-76, 94, 0), (-16, 0, 0), -26, -8)),
        0.92: dict(move=(0, -0.04, 0.02), hips=(-5, 0, 0), waist=(-7, 0, 0), chest=(-15, 0, -3), neck=(-6, 0, 0), head=(-16, 0, 0), foot_l=(-0.04, -0.14, 0), **pair((-72, 88, 0), (-20, 0, 0), -24, -12)),
        1.06: dict(move=(0, 0, -0.03), hips=(3, 0, 0), chest=(6, 0, 0), head=(4, 0, 0), foot_l=(-0.05, -0.09, 0.02)),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.03, 0.1, -0.03), hips=(-9, 0, 10), chest=(-20, 0, 24), neck=(-6, 0, 0), head=(-16, 10, 16), arm_l=(-50, -44, 0), arm_r=(-34, 40, 0), fore_l=(-50, 0, 0), fore_r=(-76, 0, 10), foot_r=(0.06, 0.18, 0.02), **G("l", 0), **G("r", 0)),
        0.22: dict(move=(0.02, 0.07, -0.06), hips=(6, 0, 4), chest=(14, 0, 8), head=(10, 0, 4), foot_r=(0.06, 0.18, 0)),
    }, rest)
    dodge = keyed(0.5, {
        0.08: dict(move=(0.03, 0, -0.07), hips=(4, -4, 0)),
        0.22: dict(move=(-0.34, 0.1, -0.02), hips=(-4, -12, 24), chest=(-8, -10, 24), head=(2, 14, -42), arm_l=(-24, -50, 0), arm_r=(-40, 34, 0), foot_l=(-0.36, 0.04, 0.09), foot_r=(-0.32, 0.12, 0.02)),
        0.33: dict(move=(-0.36, 0.09, -0.08), hips=(6, 4, 10), chest=(8, 0, 8), head=(-4, 0, -16), foot_l=(-0.4, 0.02, 0), foot_r=(-0.3, 0.12, 0)),
    }, rest)
    fall = topple(rest, 0.76, back=0.42, side=0.05, roll=-62, arms=dict(arm_l=(-60, -20, 0), fore_l=(-46, 0, 0), arm_r=(20, 40, 0), fore_r=(-24, 0, 0), **G("l", 34), **G("r", 38)), early=dict(arm_l=(-70, -50, 0), arm_r=(-60, 56, 0)))
    bundle.soft = st.soft = mane.soft = dress.soft = True
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 2.15, closeups=[((0, -0.05, 1.6), 25, 1.7), ((0, 0, 1.3), 40, 4.0), ((0, 0, 1.2), 200, 5.2)])


build(3, {3: witch, 4: spider, 0: imp})
