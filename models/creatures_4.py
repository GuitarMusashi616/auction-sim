"""Monsters of the Ashen Cathedral: Plague acolyte, Ash ghoul, Bone hound and the
Burned Bishop.

Run with tools/blender.sh models/creatures_4.py. Set FOE="1" to build only some.
"""

import math
import numpy as np
from creatures_kit import *

ASH, SOOT, BONE = "8f8780", "1d1917", "a8977a"


def scorched_bone(p, seed=0, burn=0.0):
    """Bone that has been through the fire: ochre, then brown, black and white."""
    c = p.curve(6)
    heat = noise(p.v, 4.5, seed, 3) + burn
    p.fill(BONE, 0.6, 0, 0.5, 0.25, 8)
    p.tint("6b5238", ramp(heat, -0.25, 0.1) * 0.8)
    p.tint("231c19", ramp(heat, 0.05, 0.3) * 0.92)
    p.tint("b5afa6", ramp(p.n[:, 2] + 0.5 * noise(p.v, 16, seed + 3, 2), 0.45, 0.95) * 0.6)
    return p.tint("2a1f19", ramp(-c, 0.15, 1.0) * 0.75)


# Bone hound ----------------------------------------------------------------
def hound(name):
    P = dict(
        shoulder=(0.125, -0.36, 0.76), elbow=(0.15, -0.19, 0.56), wrist=(0.15, -0.27, 0.22), paw=(0.155, -0.31, 0.055), toe=(0.16, -0.43, 0.02),
        hip=(0.095, 0.44, 0.84), knee=(0.155, 0.24, 0.58), hock=(0.14, 0.58, 0.3), foot=(0.15, 0.52, 0.055), claw=(0.155, 0.4, 0.02),
        blade=(0.06, -0.14, 1.06),
    )
    P = {k: A(v, float) for k, v in P.items()}
    bones = [
        ("loin", None, (0, 0.14, 0.95), (0, 0.0, 0.96)),
        ("chest", "loin", (0, 0.0, 0.96), (0, -0.38, 0.98)),
        ("rump", "loin", (0, 0.16, 0.95), (0, 0.5, 0.9)),
        ("neck0", "chest", (0, -0.38, 1.0), (0, -0.54, 1.12)),
        ("neck1", "neck0", (0, -0.54, 1.12), (0, -0.67, 1.22)),
        ("head", "neck1", (0, -0.67, 1.22), (0, -1.08, 1.1)),
        ("jaw", "head", (0, -0.72, 1.155), (0, -1.02, 1.0)),
        ("tail0", "rump", (0, 0.54, 0.9), (0, 0.72, 0.84)),
        ("tail1", "tail0", (0, 0.72, 0.84), (0, 0.88, 0.72)),
        ("tail2", "tail1", (0, 0.88, 0.72), (0, 1.02, 0.6)),
        ("link0", "neck0", (0.02, -0.56, 0.97), (0.03, -0.57, 0.83)),
        ("link1", "link0", (0.03, -0.57, 0.83), (0.03, -0.57, 0.69)),
        ("link2", "link1", (0.03, -0.57, 0.69), (0.03, -0.57, 0.55)),
    ]
    limbs = []
    for s, k in (("l", 1), ("r", -1)):
        q = {n: v * [k, 1, 1] for n, v in P.items()}
        bones += [
            (f"scap_{s}", "chest", q["blade"], q["shoulder"]),
            (f"hum_{s}", f"scap_{s}", q["shoulder"], q["elbow"]),
            (f"rad_{s}", f"hum_{s}", q["elbow"], q["wrist"]),
            (f"can_{s}", f"rad_{s}", q["wrist"], q["paw"]),
            (f"paw_{s}", f"can_{s}", q["paw"], q["toe"]),
            (f"fem_{s}", "rump", q["hip"], q["knee"]),
            (f"tib_{s}", f"fem_{s}", q["knee"], q["hock"]),
            (f"met_{s}", f"tib_{s}", q["hock"], q["foot"]),
            (f"pad_{s}", f"met_{s}", q["foot"], q["claw"]),
        ]
        limbs += [
            dict(name=f"fore{s}", upper=f"hum_{s}", lower=f"rad_{s}", mid=f"can_{s}", end=f"paw_{s}", pole=(0.1 * k, 1, 0.1)),
            dict(name=f"hind{s}", upper=f"fem_{s}", lower=f"tib_{s}", mid=f"met_{s}", end=f"pad_{s}", pole=(0.25 * k, -1, 0.1)),
        ]
    springs = [dict(bones=["tail0", "tail1", "tail2"], stiff=26, damp=5), dict(bones=["link0", "link1", "link2"], stiff=1.5, damp=1.6, sag=2.2, limit=85)]
    rig = Rig(name, bones, limbs, springs)

    c = Clay((-0.3, -0.62, -0.01), (0.3, 1.1, 1.32), 0.0052)
    spine = spline([(0, -0.7, 1.21), (0, -0.56, 1.13), (0, -0.42, 1.01), (0, -0.28, 1.0), (0, -0.05, 1.03), (0, 0.2, 1.05), (0, 0.42, 0.98), (0, 0.56, 0.9), (0, 0.74, 0.84), (0, 0.9, 0.72), (0, 1.05, 0.58)], 36)
    t, _, _ = frames(spine)
    for i, x in enumerate(spine):
        y = x[1]
        up = norm(np.cross([1, 0, 0], t[i]))
        up = up if up[2] > 0 else -up
        size = 0.034 if y < -0.4 else 0.031 if y < 0.55 else 0.03 * (1 - 1.15 * (y - 0.55))
        c.limb([x - t[i] * 0.013, x + t[i] * 0.013], [size, size * 0.86], k=0.006)
        if y < 0.62:
            tall = 0.05 if y < -0.42 else 0.125 - 0.12 * abs(y + 0.22) if y < 0.05 else 0.075 if y < 0.5 else 0.04
            lean = 0.45 if y < 0.1 else -0.2
            c.limb([x + up * size * 0.5, x + up * (size + tall) + t[i] * tall * lean], [0.015, 0.009], k=0.008, flat=((1, 0, 0), 0.6))
        if 0.0 < y < 0.42 or y < -0.42:
            for k in (1, -1):
                c.limb([x, x + A([0.075 * k, -0.03, -0.012])], [0.012, 0.007], k=0.008, flat=((0, 0, 1), 0.6))
    # Eleven pairs of ribs, deep at the front, and the breastbone.
    for i in range(11):
        y = -0.33 + i * 0.043
        depth = 0.37 - 0.0016 * (i - 4) ** 2 * (2.6 if i > 4 else 0.8) - (0.045 * (4 - i) if i < 4 else 0)
        wide = 0.105 + 0.045 * math.sin(math.pi * min(1, (i + 2.5) / 9))
        top = A([0, y, np.interp(y, spine[:, 1], spine[:, 2])])
        back = 0.05 + 0.02 * i
        end = 0.012 if i < 8 else 0.05
        for k in (1, -1):
            if (i, k) in ((6, 1),):
                pts = [(0.02 * k, y, top[2]), (wide * 0.72 * k, y + 0.02, top[2] - 0.02), (wide * k, y + back * 0.5, top[2] - depth * 0.38)]
            else:
                pts = [(0.02 * k, y, top[2]), (wide * 0.72 * k, y + 0.02, top[2] - 0.02), (wide * k, y + back * 0.5, top[2] - depth * 0.4), (wide * 0.8 * k, y + back * 0.7, top[2] - depth * 0.78), (end * k, y - 0.02 + back * 0.4, top[2] - depth)]
            c.limb(spline(pts, 14), np.linspace(0.0125, 0.0105, 14), k=0.005)
    c.limb([(0, -0.35, 0.78), (0, -0.2, 0.655), (0, -0.02, 0.655)], [0.02, 0.018, 0.014], k=0.012)
    for k in (1, -1):
        m = lambda n: P[n] * [k, 1, 1]
        # Shoulder blade with its ridge, then the pelvis.
        c.limb([m("blade"), m("blade") * 0.45 + m("shoulder") * 0.55, m("shoulder") + [0, 0.01, 0.02]], [0.085, 0.055, 0.03], k=0.012, flat=((1, 0, 0.12 * k), 0.17))
        c.limb([m("blade") + [0.012 * k, -0.02, 0.0], m("shoulder") + [0.012 * k, 0, 0.03]], [0.009, 0.013], k=0.012)
        c.limb([(0.035 * k, 0.36, 1.0), (0.085 * k, 0.42, 0.9), m("hip") + [0, 0.02, 0]], [0.05, 0.035, 0.036], k=0.02, flat=((1, 0, 0.3 * k), 0.42))
        c.limb([m("hip") + [0, 0.02, 0], (0.075 * k, 0.6, 0.85)], [0.034, 0.03], k=0.02, flat=((1, 0, 0), 0.6))
        c.limb([m("hip") + [0, 0.0, -0.01], (0.0, 0.5, 0.76)], [0.02, 0.018], k=0.015)
        for a, b, r0, r1, r2 in (("shoulder", "elbow", 0.034, 0.02, 0.029), ("elbow", "wrist", 0.027, 0.019, 0.026), ("hip", "knee", 0.033, 0.022, 0.034), ("knee", "hock", 0.033, 0.019, 0.026)):
            u, w = m(a), m(b)
            c.limb([u, u * 0.82 + w * 0.18, u * 0.5 + w * 0.5, u * 0.15 + w * 0.85, w], [r0, r1 * 1.1, r1, r1 * 1.05, r2], k=0.01)
            for side in (1, -1):
                c.ball(w + A([0.013 * side, 0, 0]), r2 * 0.92, k=0.008)
        c.limb([m("elbow") + [0, 0.0, 0.0], m("elbow") + [0, 0.065, 0.045]], [0.022, 0.017], k=0.012)
        c.limb([m("elbow") + [0.016 * k, 0.03, 0], m("wrist") + [0.02 * k, 0.018, 0]], [0.014, 0.011], k=0.004)
        c.ball(m("knee") + [0, -0.035, 0.005], (0.016, 0.013, 0.024), k=0.006)
        c.limb([m("hock"), m("hock") + [0, 0.055, 0.035]], [0.024, 0.017], k=0.012)
        c.limb([m("knee") + [0.022 * k, 0.03, -0.03], m("hock") + [0.018 * k, 0.0, 0.03]], [0.01, 0.009], k=0.004)
        for a, b, e, spread_ in (("wrist", "paw", "toe", 1), ("hock", "foot", "claw", 0.92)):
            u, w, z = m(a), m(b), m(e)
            for i in range(4):
                off = (i - 1.5) * 0.03 * spread_
                far = 0.012 * (1.5 - abs(i - 1.5)) * -1
                knuckle = w + [off, far, 0.0]
                c.limb([u + [off * 0.5, 0, 0], knuckle], [0.0135, 0.0135], k=0.004)
                mid = knuckle * 0.5 + (z + [off * 1.25, far, 0]) * 0.5 + [0, 0, 0.03]
                c.limb([knuckle, mid, z + [off * 1.25, far, 0.006]], [0.0145, 0.013, 0.0125], k=0.006)
    v, f = c.mesh(1, 1)
    p = Part("bones", v, f, 8800, reach=0.01)
    p.push(0.0016 * noise(p.v, 45, 3, 2) - 0.0022 * (np.abs(noise(p.v, 13, 5)) < 0.018))
    scorched_bone(p, 2, 0.1).wash(1.2, 0.55, 0.25, 0.4)
    trunk = {b: 0.0 for b in ("loin", "chest", "rump", "neck0", "neck1", "tail0", "tail1", "tail2")}

    def skin_(x):
        legs = {n: 0.02 for n in rig.names if "_" in n}
        out = np.zeros((len(x), len(rig.names)))
        for s, k in (("l", 1), ("r", -1)):
            m = x[:, 0] * k >= 0
            if m.any():
                out[m] = rig.skin(x[m], {**trunk, **{n: r for n, r in legs.items() if n.endswith(s)}}, k=0.007)
        # Ribs belong to the trunk however close the leg is.
        ribs = (x[:, 1] > -0.42) & (x[:, 1] < 0.3) & (x[:, 2] > 0.64) & (np.abs(x[:, 0]) < 0.17)
        blade = rig.skin(x, dict(scap_l=0.0, scap_r=0.0), k=0.01)
        near = np.min([np.linalg.norm(np.cross(x - P["blade"] * [k, 1, 1], norm(P["shoulder"] * [k, 1, 1] - P["blade"] * [k, 1, 1])), axis=1) for k in (1, -1)], 0)
        outer = np.abs(x[:, 0]) > np.interp(x[:, 2], [0.7, 0.8, 1.06], [0.095, 0.1, 0.03])
        is_blade = ribs & (near < 0.07) & outer & (x[:, 1] < -0.02) & (np.abs(np.abs(x[:, 0]) - np.interp(x[:, 2], [0.76, 1.06], [0.125, 0.06])) < 0.024)
        body = rig.skin(x, {b: 0.0 for b in ("loin", "chest", "rump")}, k=0.05)
        far = ribs & ~is_blade
        out[far] = body[far]
        out[is_blade] = blade[is_blade]
        return out

    p.skin = skin_
    parts = [p]

    # Skull: long, broken at one cheek, with a full set of teeth.
    H = A([0, -0.69, 1.225])
    c = Clay((-0.14, -1.14, 0.97), (0.14, -0.55, 1.36), 0.0036)
    c.ball(H + [0, -0.045, 0.015], (0.062, 0.095, 0.062), turn(14), k=0.02)
    c.limb([H + [0, 0.02, 0.05], H + [0, -0.08, 0.085], H + [0, -0.15, 0.06]], [0.012, 0.011, 0.012], k=0.02)
    c.limb([H + [0, -0.12, 0.012], H + [0, -0.24, -0.026], H + [0, -0.385, -0.068]], [0.058, 0.041, 0.029], k=0.03)
    c.limb([H + [0, -0.22, -0.05], H + [0, -0.38, -0.093]], [0.036, 0.029], k=0.02)
    c.limb([H + [0.026, -0.36, -0.085], H + [-0.026, -0.36, -0.085]], [0.024, 0.024], k=0.02)
    for k in (1, -1):
        c.limb([H + [0.036 * k, -0.19, -0.045], H + [0.076 * k, -0.13, -0.03], H + [0.092 * k, -0.06, -0.022], H + [0.07 * k, 0.0, -0.02]], [0.015, 0.014, 0.012, 0.014], k=0.012, flat=((1, 0, 0), 0.8))
        c.limb([H + [0.04 * k, -0.155, 0.045], H + [0.066 * k, -0.11, 0.036]], [0.015, 0.009], k=0.014)
        c.ball(H + [0.05 * k, -0.135, 0.004], (0.026, 0.036, 0.027), k=0.008, op="cut")
        c.ball(H + [0.062 * k, -0.045, 0.012], (0.022, 0.05, 0.03), k=0.012, op="cut")
        c.ball(H + [0.014 * k, -0.402, -0.052], (0.012, 0.026, 0.015), k=0.006, op="cut")
        c.ball(H + [0.045 * k, -0.225, -0.028], (0.012, 0.03, 0.01), k=0.01, op="cut")
    def muzzle(v):
        """Shortens and deepens the snout, which is sculpted long."""
        v = np.array(v, float)
        u = np.maximum(H[1] - 0.11 - v[:, 1], 0)
        v[:, 1] += u * 0.3
        v[:, 0] *= 1 + 0.12 * ramp(u, 0, 0.1)
        return v

    v, f = c.mesh(1, 1)
    sk = Part("skull", muzzle(v * [1, 1, 1] + (v - H) * [0, 0, 0.1]), f, 1700, skin="head", reach=0.008)
    crack = np.exp(-(((sk.v[:, 0] - 0.018 - 0.012 * np.sin(sk.v[:, 1] * 70)) / 0.0022) ** 2)) * (sk.v[:, 2] > 1.24) * ramp(sk.v[:, 1], -0.86, -0.8)
    sk.push(0.0014 * noise(sk.v, 60, 4, 2) - 0.004 * crack)
    scorched_bone(sk, 6, 0.0).tint("120d0b", crack)
    for k in (1, -1):
        sk.tint("0f0b09", spot(sk.v, H + [0.046 * k, -0.13, 0.004], 0.028))
    sk.detail = 1.5
    parts.append(sk.wash(1.2, 0.6, 0))
    c = Clay((-0.12, -1.12, 0.9), (0.12, -0.62, 1.24), 0.0036)
    for k in (1, -1):
        c.limb([(0.07 * k, -0.7, 1.19), (0.066 * k, -0.735, 1.115), (0.045 * k, -0.87, 1.06), (0.022 * k, -1.02, 1.015)], [0.018, 0.023, 0.02, 0.017], k=0.012, flat=((1, 0, 0), 0.6))
    c.limb([(0.022, -1.015, 1.015), (0, -1.04, 1.015), (-0.022, -1.015, 1.015)], [0.018, 0.019, 0.018], k=0.012)
    jv, jf = c.mesh(1, 1)
    jw = Part("jaw", muzzle(jv), jf, 700, skin="jaw", reach=0.008)
    parts.append(scorched_bone(jw.push(0.0012 * noise(jw.v, 60, 4, 2)), 9, 0.05).wash(1.2, 0.6, 0))
    up_teeth, low_teeth = [], []
    for k in (1, -1):
        for i in range(8):
            u = i / 7
            at = H + A([(0.02 + 0.026 * u) * k, -0.385 + 0.2 * u, -0.105 + 0.045 * u])
            l = 0.075 if i == 1 else 0.024 + 0.014 * (i % 2) + 0.012 * (i == 5)
            up_teeth.append(thorn("t", at, (0.06 * k, -0.1, -1), l, l * 0.17 if i == 1 else 0.0105, bend=(0, 0.22, 0)))
            at = A([(0.017 + 0.03 * u) * k, -1.03 + 0.2 * u, 1.028 + 0.045 * u])
            l = 0.06 if i == 0 else 0.02 + 0.012 * (i % 2)
            low_teeth.append(thorn("t", at, (0.05 * k, -0.12, 1), l, l * 0.17 if i == 0 else 0.0095, bend=(0, 0.2, 0)))
    for t_, b in ((up_teeth, "head"), (low_teeth, "jaw")):
        for q in t_:
            q.v, q.low = muzzle(q.v), (muzzle(q.low[0]), *q.low[1:])
            q.fill("b9a783", 0.35, 0, 0.4, 0.1, 6).tint("5a4128", 1 - ramp(q.along, 0.2, 0.6))
        parts.append(merge("teeth", t_, skin=b))

    # Coals still burn where the heart was, and behind the eyes.
    c = Clay((-0.13, -0.34, 0.66), (0.13, 0.12, 1.02), 0.006)
    rng = np.random.default_rng(5)
    for i in range(16):
        at = A([rng.uniform(-0.05, 0.05), rng.uniform(-0.24, 0.0), rng.uniform(0.74, 0.93)])
        c.ball(at, rng.uniform(0.028, 0.05, 3), turn(*rng.uniform(0, 180, 3)), k=0.008)
    co = Part("coals", *c.mesh(1, 1), 700, reach=0.014)
    co.push(0.006 * noise(co.v, 30, 4, 2))
    charred(co, np.ones(len(co.v)), 3, 19, 1.0, heat=0.5)
    co.shine("ff6a18", ramp(-co.curve(8), 0.25, 0.9) * 0.9).tint("ff9a3a", ramp(-co.curve(8), 0.25, 0.9))
    co.skin = "chest"
    parts.append(co)
    eyes = []
    for k in (1, -1):
        c = Clay(H + [0.044 * k, -0.125, 0.004] - A([0.03] * 3), H + [0.044 * k, -0.125, 0.004] + A([0.03] * 3), 0.003)
        c.ball(H + [0.04 * k, -0.122, 0.003], 0.0125)
        e = Part("eye", *c.mesh(1), 50).fill("ffa040", 0.4)
        eyes.append(e.shine("ff7a20", np.ones(1)))
    parts.append(merge("eyes", eyes, skin="head"))

    # Dried sinew holds the legs together, and strips of burned hide hang on.
    sinew = []

    def strand(pts, r0, bones_, seed):
        q = cord("sinew", pts, [r0 * 1.3, r0 * 0.7, r0 * 0.8, r0 * 1.3], hi=12, lo=4, step=0.012, lostep=0.09, rough=0.3, ridges=4, twist=6, seed=seed, flat=0.55)
        q.fill("4a2a20", 0.55, 0, 0.6, 0.35, 12).tint("7c4a35", ramp(noise(q.v, (60, 60, 14), seed, 2), 0.05, 0.4) * 0.6).times(1 - 0.5 * q.crease)
        q.skin = rig.skin(q.v, bones_, k=0.03)
        sinew.append(q)

    for s, k in (("l", 1), ("r", -1)):
        m = lambda n, x=0, y=0, z=0: P[n] * [k, 1, 1] + [x * k, y, z]
        for j, (a, b, bs) in enumerate((
            ((m("blade", 0.03, 0.03, -0.03), m("shoulder", 0.03, 0.06, 0.02), m("elbow", 0.01, 0.06, 0.1), m("elbow", 0.005, 0.06, 0.03)), 0.02, ("scap", "hum")),
            ((m("shoulder", 0.0, -0.035, 0.03), m("shoulder", 0.01, 0.02, -0.08), m("elbow", 0.0, -0.05, 0.06), m("elbow", 0.0, -0.03, -0.06)), 0.017, ("hum", "rad")),
            ((m("elbow", 0.01, 0.05, 0.01), m("elbow", 0.01, 0.045, -0.1), m("wrist", 0.0, 0.04, 0.1), m("wrist", 0.0, 0.025, -0.02)), 0.013, ("rad",)),
            ((m("elbow", 0.02, -0.025, 0.0), m("elbow", 0.02, -0.05, -0.1), m("wrist", 0.01, -0.03, 0.1), m("paw", 0.0, -0.01, 0.03)), 0.011, ("rad", "can")),
            ((m("hip", 0.01, 0.05, 0.05), m("hip", 0.03, -0.0, -0.1), m("knee", 0.02, 0.09, 0.05), m("knee", 0.0, 0.05, -0.05)), 0.024, ("fem", "tib")),
            ((m("hip", 0.02, -0.05, 0.05), m("hip", 0.045, -0.13, -0.08), m("knee", 0.02, -0.035, 0.1), m("knee", 0.0, -0.045, -0.01)), 0.021, ("fem",)),
            ((m("knee", 0.0, 0.05, 0.0), m("knee", 0.0, 0.16, -0.08), m("hock", 0.0, 0.0, 0.12), m("hock", 0.0, 0.05, 0.035)), 0.016, ("tib", "met")),
            ((m("hock", 0.0, 0.045, 0.02), m("hock", 0.0, 0.03, -0.08), m("foot", 0.0, 0.03, 0.08), m("foot", 0.0, 0.01, 0.0)), 0.011, ("met",)),
        )):
            strand(a, b, [f"{x}_{s}" for x in bs], j + 10 * k)
        strand([(0.03 * k, -0.3, 1.02), (0.055 * k, -0.42, 1.03), (0.055 * k, -0.56, 1.1), (0.045 * k, -0.67, 1.2)], 0.021, ["chest", "neck0", "neck1"], 21 * k)
        strand([(0.03 * k, -0.35, 0.86), (0.045 * k, -0.45, 0.94), (0.05 * k, -0.57, 1.03), (0.045 * k, -0.69, 1.15)], 0.018, ["chest", "neck0", "neck1"], 22 * k)
    parts.append(merge("sinews", sinew, reach=0.012))

    def hide(u, w):
        y = -0.36 + 0.86 * u
        a = np.radians(-104 + 208 * w)
        r0 = 0.15 + 0.022 * np.sin(np.pi * np.clip((u - 0.02) / 0.6, 0, 1)) - 0.045 * ramp(u, 0.5, 0.75)
        z0 = np.interp(y, spine[8:, 1], spine[8:, 2]) - 0.07
        over = 1 + 0.45 * np.exp(-((a / 0.4) ** 2)) * (1 - 0.35 * u)
        return np.stack([np.sin(a) * r0 * 1.0, y, z0 + np.cos(a) * r0 * over * 0.98 - 0.09 * np.clip(-np.cos(a), 0, 1)], -1)

    hv, hf, hu, hw = sheet(hide, 40, 34)
    tears = lambda u, w: np.max([noise(np.stack([u * 4.2, w * 4, 0 * u], -1), 1.35, 8, 4) - 0.02 + 0.5 * np.abs(w - 0.5) ** 1.5 - 0.14 * (np.abs(w - 0.5) < 0.12), 0.04 - np.minimum(u, 1 - u) + 0.1 * noise(np.stack([w * 5, u, 0 * u], -1), 1.7, 3, 3)], 0) * 0.4
    pelt = cloth("pelt", hv, hf, hu, hw, tears, tris=760, wrinkle=0.003, seed=4)
    near = tears(pelt.u, pelt.w)
    strandy = noise(pelt.v, (55, 9, 55), 5, 2, ridge=True)
    pelt.push(0.004 * strandy)
    pelt.fill("3a2c26", 0.82, 0, 0.5, 0.5, 14).tint("6a5648", ramp(strandy, 0.2, 0.8) * 0.5).tint("15110f", ramp(near, -0.12, -0.02))
    rim = ramp(near, -0.012, -0.003) * ramp(noise(pelt.v, 9, 12, 2), -0.05, 0.2)
    pelt.tint("ff8a30", rim).shine("ff5a10", rim).tint("a39c94", ramp(pelt.n[:, 2] + 0.5 * noise(pelt.v, 9, 7, 2), 0.7, 1.1) * 0.45)
    pelt.skin = lambda x: rig.skin(x, dict(loin=0, chest=0, rump=0), k=0.06)
    parts.append(pelt.wash(1.15, 0.6, 0))

    # An iron collar, with the end of the chain that failed to hold it.
    nd = norm(A([0, -0.16, 0.12]))
    side, over = A([1.0, 0, 0]), np.cross(nd, [1, 0, 0])
    cc = A([0, -0.525, 1.085])
    rows = []
    for d_, r_ in ((-0.032, 0.0), (-0.036, 0.013), (-0.02, 0.016), (0.02, 0.016), (0.036, 0.013), (0.032, 0.0)):
        rows.append([cc + nd * d_ + (side * math.sin(a) * 0.088 + over * math.cos(a) * 0.1) * (1 + r_ * 9) for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)])
    ring_ = crisp("collar", *loft(rows, caps=False), divide=0.012, skin="neck0", reach=0.012)
    ring_.sharp = None
    a = np.arctan2((ring_.v - cc) @ side, (ring_.v - cc) @ over)
    stud = np.hypot(((a * 8 / (2 * np.pi)) % 1 - 0.5) * 0.075, (ring_.v - cc) @ nd)
    ring_.push(0.007 * ramp(-stud, -0.013, -0.006) - 0.002 * noise(ring_.v, 25, 3, 2))
    ring_.fill("4d4845", 0.48, 0.8, 0.7, 0.25, 7).tint("5e3a28", ramp(noise(ring_.v, 14, 4, 3), 0, 0.35) * 0.7)
    parts.append(ring_.wash(1.2, 0.6, 0))
    parts.append(chain([(0.012, -0.555, 0.985), (0.028, -0.568, 0.85), (0.03, -0.57, 0.7), (0.03, -0.57, 0.53)], 0.036, 0.0075, rig, ["link0", "link1", "link2"]))
    for q in parts:
        q.soft = q.name in ("pelt", "chain")

    LEGS = ("forel", "forer", "hindl", "hindr")
    stance = dict(move=(0, 0, -0.045), chest=(3, 0, 0), neck0=(8, 0, 0), neck1=(10, 0, 0), head=(-6, 0, 0), forel=(0.02, -0.06, 0), forer=(-0.02, 0.05, 0), hindl=(0.03, 0.06, 0), hindr=(-0.03, -0.05, 0))

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c: A(x, float) for c, x in stance.items()}
        add = lambda c, x: pose.__setitem__(c, pose.get(c, 0) + A(x, float))
        add("move", (0.012 * math.sin(w), 0, 0.008 * math.sin(4 * w)))
        add("chest", (1.4 * math.sin(4 * w - 0.5), 0, 2.5 * math.sin(w)))
        add("rump", (0, 1.5 * math.sin(w), -2 * math.sin(w)))
        look = ramp(t, 1.5, 1.7) - ramp(t, 2.3, 2.55)
        add("neck0", (3 * math.sin(4 * w - 1) - 8 * look, 0, 7 * math.sin(w - 0.4)))
        add("neck1", (3 * math.sin(4 * w - 1.5) - 8 * look, 0, 7 * math.sin(w - 0.6)))
        add("head", (3 * math.sin(4 * w - 2) + 8 * look, 13 * look, 4 * math.sin(w - 0.8)))
        add("jaw", (-7 + 6 * math.sin(4 * w - 0.3), 0, 0))
        add("tail0", (3 * math.sin(2 * w), 0, 12 * math.sin(2 * w)))
        add("tail1", (0, 0, 12 * math.sin(2 * w - 0.9)))
        # It scrapes the floor with one paw.
        u = np.clip((t - 0.35) / 0.55, 0, 1)
        if 0 < u < 1:
            add("forer", (0, -0.13 * math.sin(2 * math.pi * u), 0.07 * max(0, math.sin(math.pi * u)) * (1 if u < 0.5 else 0.25)))
        return pose

    rest = {c: tuple(x) for c, x in idle(0).items()}
    plant = lambda f_, h: dict(forel=(0.02, f_ - 0.04, 0), forer=(-0.02, f_ + 0.04, 0), hindl=(0.03, h + 0.05, 0), hindr=(-0.03, h - 0.05, 0))
    gather = dict(move=(0, 0.16, -0.17), loin=(-3, 0, 0), chest=(8, 0, 0), rump=(-10, 0, 0), neck0=(24, 0, 0), neck1=(-10, 0, 0), head=(-20, 0, 0), jaw=(10, 0, 0), tail0=(-14, 0, 0))
    attack = keyed(0.9, {
        0.2: dict(**gather),
        0.36: dict(move=(0, -0.12, 0.06), loin=(-10, 0, 0), chest=(-10, 0, 0), rump=(12, 0, 0), neck0=(-2, 0, 0), neck1=(0, 0, 0), head=(-10, 0, 0), jaw=(32, 0, 0), forel=(0.02, -0.2, 0.17), forer=(-0.02, -0.14, 0.2), hindl=(0.03, 0.05, 0), hindr=(-0.03, -0.05, 0)),
        0.45: dict(move=(0, -0.38, -0.06), loin=(4, 0, 0), chest=(6, 0, 0), rump=(14, 0, 0), neck0=(8, 0, 0), neck1=(4, 0, 0), head=(-4, 0, 0), jaw=(-19, 0, 0), tail0=(22, 0, 0), forel=(0.03, -0.42, 0), forer=(-0.03, -0.32, 0)),
        0.55: dict(move=(0, -0.38, -0.08), chest=(7, 0, 6), neck0=(14, 0, 14), neck1=(10, 0, 14), head=(-6, -14, 12), jaw=(-17, 0, 0), forel=(0.03, -0.42, 0), forer=(-0.03, -0.32, 0)),
        0.64: dict(move=(0, -0.33, -0.05), chest=(5, 0, -5), neck0=(8, 0, -12), neck1=(4, 0, -14), head=(-6, 12, -10), jaw=(-15, 0, 0), forel=(0.03, -0.42, 0), forer=(-0.03, -0.32, 0)),
        0.78: dict(move=(0, -0.08, -0.02), jaw=(2, 0, 0), forel=(0.02, -0.16, 0.05), forer=(-0.02, -0.06, 0.02)),
    }, rest)
    bite = lambda y, z, turn_, roll: dict(move=(0, y, z), chest=(8, 0, turn_ * 0.5), neck0=(10, 0, turn_), neck1=(6, 0, turn_), head=(-6, roll, turn_ * 0.5), jaw=(-19, 0, 0))
    down = dict(forel=(0.04, -0.3, 0), forer=(-0.04, -0.22, 0))
    special = keyed(1.2, {
        0.18: dict(**gather),
        0.33: dict(move=(0, -0.08, 0.04), loin=(-8, 0, 0), chest=(-8, 0, 7), rump=(8, 0, 0), neck0=(-2, 0, 14), neck1=(-2, 0, 12), head=(-8, -20, 6), jaw=(32, 0, 0), forel=(0.03, -0.14, 0.14), forer=(-0.03, -0.1, 0.12)),
        0.42: dict(**bite(-0.26, -0.05, -10, 12), loin=(3, 0, 0), rump=(10, 0, 0), **down),
        0.49: dict(**{**bite(-0.25, -0.06, -14, 16), "jaw": (-17, 0, 0)}, **down),
        0.6: dict(move=(0, -0.1, 0.03), loin=(-7, 0, 0), chest=(-10, 0, -8), rump=(4, 0, 0), neck0=(-4, 0, -14), neck1=(-4, 0, -14), head=(-8, 24, -6), jaw=(34, 0, 0), **down),
        0.7: dict(**bite(-0.42, -0.1, 9, -16), loin=(6, 0, 0), rump=(14, 0, 0), tail0=(20, 0, 0), forel=(0.04, -0.44, 0), forer=(-0.04, -0.22, 0)),
        0.8: dict(**{**bite(-0.38, -0.11, 20, -26), "jaw": (-18, 0, 0)}, forel=(0.04, -0.44, 0), forer=(-0.04, -0.22, 0)),
        0.9: dict(**{**bite(-0.3, -0.08, -18, 22), "jaw": (-16, 0, 0)}, forel=(0.04, -0.44, 0), forer=(-0.04, -0.22, 0)),
        1.05: dict(move=(0, -0.08, -0.02), jaw=(2, 0, 0), forel=(0.02, -0.18, 0.05), forer=(-0.02, -0.02, 0)),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.06, 0.14, 0.0), loin=(-4, 8, 6), chest=(-10, 6, 12), rump=(6, 0, -8), neck0=(-18, 0, 20), neck1=(-14, 0, 18), head=(-14, -20, 10), jaw=(34, 0, 0), tail0=(-24, 0, -20), forel=(0.05, 0.05, 0.1), forer=(0, 0.1, 0.04)),
        0.22: dict(move=(0.05, 0.1, -0.11), loin=(3, 0, 2), chest=(8, 0, 4), neck0=(14, 0, 4), neck1=(8, 0, 2), jaw=(8, 0, 0), forel=(0.05, 0.04, 0), forer=(0, 0.1, 0)),
    }, rest)
    hop = lambda x, z: dict(forel=(x + 0.02, -0.06, z), forer=(x - 0.02, 0.05, z * 1.2), hindl=(x + 0.03, 0.06, z * 0.8), hindr=(x - 0.03, -0.05, z))
    dodge = keyed(0.5, {
        0.07: dict(move=(0.05, 0.02, -0.15), loin=(0, -5, 0)),
        0.21: dict(move=(-0.36, 0.14, 0.07), loin=(-4, 14, -8), chest=(-4, 0, -10), rump=(0, 0, 10), neck0=(-4, 0, 14), neck1=(0, 0, 12), jaw=(24, 0, 0), **hop(-0.36, 0.17)),
        0.32: dict(move=(-0.4, 0.12, -0.17), loin=(3, -4, -4), neck0=(14, 0, 4), jaw=(6, 0, 0), **hop(-0.38, 0)),
    }, rest)
    loose = lambda w: {l + "%": (w, 0, 0) for l in LEGS}
    limp = {}
    for s, k in (("l", 1), ("r", -1)):
        limp.update({f"hum_{s}": (-14 + 10 * k, 6 * k, 0), f"rad_{s}": (30 - 8 * k, 0, 0), f"can_{s}": (24, 0, 0), f"fem_{s}": (20 - 14 * k, 6 * k, 0), f"tib_{s}": (-24 + 10 * k, 0, 0), f"met_{s}": (12, 0, 0)})
    fall = keyed(1, {
        0.13: dict(move=(0.04, 0.08, 0.0), loin=(-8, 8, 0), chest=(-14, 0, 8), neck0=(-24, 0, 10), neck1=(-20, 0, 10), head=(-20, 0, 0), jaw=(40, 0, 0), forel=(0.02, -0.02, 0.12), **loose(1)),
        0.34: dict(move=(0.12, 0.08, -0.3), loin=(8, 30, 4), chest=(10, 0, 0), neck0=(16, 0, 0), neck1=(10, 0, -8), head=(6, 0, 0), jaw=(16, 0, 0), **loose(0.3), **limp),
        0.56: dict(move=(0.26, 0.08, -0.82), loin=(2, 86, 6), chest=(-4, 0, 4), rump=(-6, 0, -4), neck0=(-6, 0, 16), neck1=(-4, 0, 12), head=(-4, 0, 8), jaw=(26, 0, 0), **loose(0), **limp),
        0.66: dict(move=(0.27, 0.08, -0.78), loin=(2, 80, 6), neck0=(2, 0, -8), neck1=(2, 0, -8), head=(0, 0, -4), **limp),
        1: dict(move=(0.28, 0.08, -0.84), loin=(1, 88, 7), chest=(-3, 0, 5), rump=(-4, 0, -3), neck0=(4, 0, 6), neck1=(6, 0, 8), head=(2, 0, 6), jaw=(22, 0, 0), tail0=(0, 0, 8), **loose(0), **limp),
    }, rest, hold=True)
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.35, width=2.3, closeups=[((0, -0.85, 1.12), 40, 2.4), ((0, -0.1, 0.8), 70, 4.6), ((0, 0.1, 0.85), 215, 4.8)])


# Ash ghoul -----------------------------------------------------------------
def ashen(p, seed=0, burn=0.35):
    """Grey dead skin, cracked by heat, with ash lying on top of it."""
    c = p.curve(14)
    p.fill("7a716b", 0.8, 0, 0.35, 0.3, 9)
    p.tint("5d4a44", ramp(noise(p.v, 6, seed, 3), -0.05, 0.35) * 0.7)
    p.tint("38302d", ramp(-c, 0.1, 1.0) * 0.8)
    p.tint("a59c94", ramp(c, 0.2, 1.1) * 0.5)
    return p


def dead_face(rig, skull, J, size, coat, dust=0.8, open_=22, dark=False):
    """A face shrunk onto the skull: hollow sockets, no nose, lips burned away from
    the teeth, and a jaw that has dropped too far."""
    parts = []
    big = J["head"]
    grow_ = lambda q: (q - big) * 1.1 + big
    at = lambda x, y, z: big + A([x, y, z]) * size * 1.1
    sv, sf = divided(*skull, 1)
    sv = grow_(sv)
    bits = sorted(islands(sv, sf), key=len)
    of = lambda i: keep(sv, sf, np.isin(np.arange(len(sv)), i))
    up_ = norm(J["crown"] - J["head"])
    rel = lambda i: (sv[i].mean(0) - big) @ up_
    bone_a, bone_b = sorted(bits[-2:], key=rel)
    line_ = np.mean([rel(i) for i in bits[:-2] if len(i) > 200])
    hinge = at(0, 0.005, 0.03)
    fallen = lambda q: (q - hinge) @ turn(open_).T * [1.0, 1.06, 1.12] + hinge + A([0, -0.004, -0.012]) * size
    S = size
    for nm, ids, bone, tri in (("face", bone_b, "head", 2300), ("chin", bone_a, "jaw", 900)):
        hv, hf = of(ids)
        if nm == "chin":
            hv = fallen(hv)
        c = Clay(hv.min(0) - 0.05 * S, hv.max(0) + 0.05 * S, 0.0036 * S)
        level_set(c, *capped(hv, hf), k=0.004 * S, grow=0.0042 * S)
        for k in (1, -1):
            if nm == "face":
                e_ = at(0.034 * k, -0.087, 0.06)
                o = lambda x, y, z: e_ + A([x * k, y, z]) * S
                c.limb([o(0.02, 0.012, 0.022), o(0.002, -0.008, 0.021), o(-0.018, -0.01, 0.012)], A([0.008, 0.0085, 0.006]) * S, k=0.016 * S)
                c.limb([o(0.019, 0.01, -0.017), o(0.0, -0.007, -0.02), o(-0.014, -0.004, -0.012)], A([0.006, 0.0055, 0.004]) * S, k=0.012 * S)
                c.ball(o(0.025, 0.055, 0.01), A([0.02, 0.05, 0.034]) * S, k=0.03 * S)
                # What is left of an ear.
                c.ball(o(0.042, 0.105, -0.018), A([0.008, 0.014, 0.02]) * S, k=0.012 * S)
        h = Part(nm, *c.mesh(1, 1), tri, skin=bone, reach=0.01 * S)
        h.detail = 1.7
        h.push(S * (0.0014 * noise(h.v, A([16, 16, 60]) / S, 3, 3) + 0.0016 * noise(h.v, 30 / S, 8, 2)))
        coat(h, 8)
        raw = ramp(noise(h.v, 9 / S, 16, 3), 0.16, 0.24)
        h.push(-0.0022 * raw * S)
        h.tint("8f7b5e" if not dark else "7a644a", raw).tint("33211c", ramp(-np.abs(raw - 0.5), -0.4, -0.1) * 0.8)
        if nm == "face":
            for k in (1, -1):
                h.tint("1a1110", spot(h.v, at(0.034 * k, -0.09, 0.059), 0.021 * S))
            h.tint("0e0a09", spot(h.v, at(0, -0.11, 0.028), 0.012 * S))
            lips = spot((h.v - at(0, -0.105, 0.005)) * [0.7, 1, 1], (0, 0, 0), 0.02 * S)
        else:
            z = h.v[:, 2] - h.v[:, 2].min()
            lips = ramp(z, 0.03 * S, 0.05 * S) * ramp(big[1] - h.v[:, 1], 0.065 * S, 0.105 * S)
        h.tint("4a2620", lips * 0.7)
        h.fill("bdb6ad", 0.95, 0, 0.2, 0.5, 14, mask=ramp(h.n[:, 2] + 0.4 * noise(h.v, 14 / S, 9, 3), 0.55, 1.0) * dust)
        parts.append(h.wash(1.2, 0.6, 0))
    for upper_, bone in ((True, "head"), (False, "jaw")):
        ids = np.concatenate([i for i in bits[:-2] if len(i) > 60 and (rel(i) > line_) == upper_])
        tv, tf = of(ids)
        tv = tv if upper_ else fallen(tv)
        t_ = Part("teeth", tv, tf, 420, skin=bone, reach=0.006 * S)
        t_.fill("a08c66", 0.4, 0, 0.5, 0.1, 6).tint("4a3524", ramp(noise(t_.v, 40 / S, 3, 2), 0, 0.4) * 0.8)
        t_.detail = 1.3
        parts.append(t_)
    eyes, strips = [], []
    for k in (1, -1):
        c0 = at(0.034 * k, -0.081, 0.059)
        cl = Clay(c0 - 0.03 * S, c0 + 0.03 * S, 0.003 * S)
        cl.ball(c0, 0.0165 * S)
        e = Part("eye", *cl.mesh(1), 70)
        to = norm(e.v - c0) @ norm([0, -1, -0.12])
        e.fill("c9c0ae", 0.15, 0, 0, 0, 5, 0.2).tint("8d8a80", ramp(to, 0.7, 0.85)).tint("ffb060", ramp(to, 0.74, 0.9))
        eyes.append(e.shine("ff8420", ramp(to, 0.74, 0.9) * (0.9 if dark else 0.25)))
        for i, (a, b, w_) in enumerate((((0.055, -0.05, 0.015), (0.052, -0.035, -0.062), 0.013), ((0.052, -0.075, 0.01), (0.045, -0.08, -0.077), 0.008), ((0.045, -0.095, 0.005), (0.04, -0.1, -0.082), 0.005))):
            a, b = at(*(A(a) * [k, 1, 1])), at(*(A(b) * [k, 1, 1]))
            q = cord("strip", [a, a * 0.5 + b * 0.5 - A([0.007 * k, 0, 0]) * S, b], A([w_, w_ * 0.45, w_]) * S, hi=10, lo=4, step=0.006 * S, lostep=0.03 * S, rough=0.3, ridges=4, flat=0.4, seed=i)
            q.fill("5a3f37" if not dark else "2c1c18", 0.55, 0, 0.5, 0.4, 14).times(1 - 0.5 * q.crease)
            unit = np.eye(len(rig.names))
            q.skin = np.outer(1 - q.along, unit[rig.index["head"]]) + np.outer(q.along, unit[rig.index["jaw"]])
            strips.append(q)
    return parts + [merge("eyes", eyes, skin="head"), merge("strips", strips, reach=0.008 * S)]


def wisps(J, S, count=13, length=1.0, color="6f6963"):
    """A few long hairs that did not burn."""
    out = []
    rng = np.random.default_rng(6)
    up_ = norm(J["crown"] - J["head"])
    for i in range(count):
        a = rng.uniform(1.2, 5.1)
        root = J["head"] + up_ * 0.116 * S + A([0.073 * math.sin(a), 0.022 - 0.083 * math.cos(a), 0]) * S
        way = norm([math.sin(a), -math.cos(a), 0])
        l = rng.uniform(0.09, 0.2) * S * length
        q = cord("wisp", [root, root + way * 0.022 * S + [0, 0, -l * 0.3], root + way * 0.026 * S + [0, 0.01, -l]], A([0.005, 0.0045, 0.0007]) * S, hi=8, lo=3, step=0.01 * S, lostep=0.07 * S, rough=0.2, flat=0.5, seed=i)
        out.append(q.fill(color, 0.8, 0, 0.5, 0.3, 14))
    return [merge("wisps", out, skin="head")]


def ghoul(name):
    J = dict(
        hips=(0, 0.26, 0.76), waist=(0, 0.29, 0.86), chest=(0, 0.23, 1.02), neck=(0, -0.0, 1.24), head=(0, -0.135, 1.32), crown=(0, -0.165, 1.485),
        clavicle=(0.03, -0.05, 1.19), shoulder=(0.205, 0.015, 1.2), elbow=(0.37, 0.09, 0.86), wrist=(0.42, -0.08, 0.54), knuckle=(0.435, -0.13, 0.44),
        hip=(0.095, 0.24, 0.71), knee=(0.185, -0.1, 0.45), ankle=(0.17, 0.2, 0.1), ball=(0.195, 0.05, 0.022), toe=(0.21, -0.03, 0.015),
    )
    J = {k: A(v, float) for k, v in J.items()}
    rags = Skirt("rag", "hips", (0, 0.27), 0.82, 0.36, 0.13, 0.22, count=6, stiff=14, damp=5, sag=1.5, limit=60)
    bones = human_bones(J) + rags.bones + [("jaw", "head", (0, -0.15, 1.345), (0, -0.25, 1.25))]
    for s, k in (("l", 1), ("r", -1)):
        bones.append((f"claw_{s}", f"hand_{s}", J["knuckle"] * [k, 1, 1], (J["knuckle"] + [0.01, -0.05, -0.12]) * [k, 1, 1]))
    rig = Rig(name, bones, HUMAN_LIMBS, rags.springs)
    names_ = rig.index

    # The real skeleton under stretched skin.
    pieces = place(skeleton_pieces(1.0, 0), J, thick=dict(chest=1.02, hips=1.0, head=1.05, foot=1.05))
    c = Clay((-0.6, -0.42, -0.02), (0.6, 0.6, 1.52), 0.0056)
    skull = None
    for n, bone, at, v, f in pieces:
        part_ = bone.split("_")[0]
        if part_ == "head":
            skull = (v, f)
        elif part_ in ("hips", "waist", "chest", "clavicle", "neck", "foot", "toes"):
            level_set(c, *capped(v, f), k=0.016, grow=0.0045 if part_ != "foot" else 0.006)
    for k in (1, -1):
        m = lambda n, x=0, y=0, z=0: J[n] * [k, 1, 1] + [x * k, y, z]
        mix = lambda a, b, t: m(a) * (1 - t) + m(b) * t
        # Wasted muscle: thin bellies over long bones, knots at the joints.
        c.limb([m("shoulder"), mix("shoulder", "elbow", 0.35), mix("shoulder", "elbow", 0.75), m("elbow")], [0.04, 0.034, 0.024, 0.027], k=0.03)
        c.ball(m("shoulder", 0.012, 0, 0.012), (0.046, 0.044, 0.046), k=0.03)
        c.ball(m("elbow", 0, 0.012, 0), (0.031, 0.034, 0.033), k=0.012)
        c.limb([m("elbow"), mix("elbow", "wrist", 0.28) + [0.008 * k, 0, 0], mix("elbow", "wrist", 0.7), m("wrist")], [0.026, 0.036, 0.022, 0.021], k=0.015)
        c.limb([m("shoulder", -0.03, 0.03, -0.02), m("chest", 0.1, 0.03, 0.05)], [0.03, 0.02], k=0.05)
        c.ball(m("shoulder", -0.075, -0.035, -0.05), (0.055, 0.02, 0.05), k=0.05)
        c.limb([m("hip"), mix("hip", "knee", 0.35), mix("hip", "knee", 0.8), m("knee")], [0.066, 0.056, 0.037, 0.037], k=0.045)
        c.ball(m("knee", 0, -0.018, 0.004), (0.036, 0.034, 0.042), k=0.015)
        c.limb([m("knee"), mix("knee", "ankle", 0.3) + [0, 0.018, 0], mix("knee", "ankle", 0.75), m("ankle")], [0.034, 0.041, 0.024, 0.026], k=0.018)
        c.limb([m("neck", 0.03, 0.0, -0.03), m("head", 0.035, 0.03, 0.03)], [0.017, 0.016], k=0.012)
        c.limb([m("clavicle", 0.0, -0.02, 0.0), m("head", 0.045, 0.045, 0.035)], [0.012, 0.012], k=0.01)
    c.limb([(0, 0.26, 0.8), (0, 0.24, 0.9), (0, 0.17, 1.02)], [0.075, 0.062, 0.06], k=0.05)
    c.limb([(0, -0.02, 1.2), (0, -0.1, 1.29)], [0.026, 0.026], k=0.02)
    # An open wound in the side shows the ribs.
    talons = {}
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        _, _, tips = hand(c, J["wrist"] * m, (J["knuckle"] - J["wrist"]) * m, A([0.95 * k, 0.12, 0.1]), size=1.32, curl=(10, 20, 18), side=-k, claw=0.05, bone=0.86, spread_by=8)
        talons[s] = tips
    v, f = c.mesh(1, 1)
    p = Part("body", v, f, 9000, reach=0.012)
    segs = [(J["hips"], J["chest"]), (J["chest"], J["neck"])]
    for k in (1, -1):
        for a, b in (("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "knuckle"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "toe")):
            segs.append((J[a] * [k, 1, 1], J[b] * [k, 1, 1]))
    q, which = fibers(p.v, segs, 0.05)
    cord_ = noise(q, (46, 46, 7), 3, 2, ridge=True)
    p.push(0.0026 * cord_ * (which > 1) + 0.002 * noise(p.v, 26, 4, 3))
    ashen(p, 4)
    low_arm = ramp(-p.v[:, 2], -0.8, -0.5) * (np.abs(p.v[:, 0]) > 0.3)
    shin = 1 - ramp(p.v[:, 2], 0.12, 0.34)
    patch = ramp(noise(p.v, 4.2, 11, 3), 0.1, 0.24)
    charred(p, np.maximum(np.maximum(low_arm, shin * 0.95), patch) + 0.2 * noise(p.v, 22, 6, 2) * (patch + low_arm + shin > 0.05), 5, 32, 0.9, heat=-0.02)
    dust = ramp(p.n[:, 2] + 0.45 * noise(p.v, 11, 9, 3), 0.4, 0.95) * ramp(p.v[:, 2], 0.3, 0.7)
    p.fill("bdb6ad", 0.95, 0, 0.2, 0.5, 14, mask=dust * 0.85)
    p.wash(1.18, 0.55, 0.25, 0.5)
    radii = dict(hips=0.1, waist=0.07, chest=0.12, neck=0.035, head=0.02, clavicle_l=0.03, clavicle_r=0.03)
    for s in "lr":
        radii.update({f"arm_{s}": 0.03, f"fore_{s}": 0.03, f"hand_{s}": 0.035, f"claw_{s}": 0.03, f"thigh_{s}": 0.05, f"shin_{s}": 0.035, f"foot_{s}": 0.03, f"toes_{s}": 0.02})

    def body_skin(x):
        out = np.zeros((len(x), len(rig.names)))
        for s, o, m in (("l", "_r", x[:, 0] >= 0), ("r", "_l", x[:, 0] < 0)):
            if m.any():
                out[m] = rig.skin(x[m], {n: r for n, r in radii.items() if not n.endswith(o)}, k=0.018)
        return out

    p.skin = body_skin
    parts = [p]
    for s, tips in talons.items():
        nails = []
        for a, b in tips:
            n_ = cord("nail", [a - (b - a) * 0.3, a * 0.6 + b * 0.4, b + [0, 0.012, -0.004]], [0.0105, 0.009, 0.0008], hi=10, lo=5, step=0.006, lostep=0.03)
            nails.append(n_.fill("1b1512", 0.35, 0, 0.6, 0.1, 6).tint("5d4a3a", ramp(n_.along, 0.0, 0.35) * 0.5))
        parts.append(merge("nails_" + s, nails, skin="claw_" + s))

    parts += dead_face(rig, skull, J, 1.0, ashen, dust=0.8)
    parts += wisps(J, 1.0)

    # A singer's robe, burned down to the belt.
    def cone(u, w):
        a = u * 2 * np.pi
        r0 = (0.128 + 0.1 * w) * (1 + (0.04 + 0.12 * w) * np.cos(a * 8 + 2 * np.sin(a)))
        return np.stack([r0 * np.sin(a) * 1.08, 0.275 - r0 * np.cos(a) * 0.95 - 0.03 * w, 0.86 - 0.5 * w], -1)

    rv, rf, ru, rw = sheet(cone, 64, 20, wrap=True)

    def eaten(u, w):
        a = u * 2 * np.pi
        q_ = np.stack([np.cos(a), np.sin(a), w * 0.8], -1)
        side = 0.34 * np.abs(np.sin(a)) ** 2
        return np.maximum(w - 0.78 + side + 0.62 * noise(q_, 2.1, 7, 4), noise(q_, 4.5, 9, 2) - 0.5) * 0.5

    robe = cloth("robe", rv, rf, ru, rw, eaten, tris=640, wrinkle=0.004, seed=6)
    near = eaten(robe.u, robe.w)
    robe.fill("4d2222", 0.9, 0, 0.35, 0.5, 12).tint("2b1717", ramp(noise(robe.v, 9, 3, 3), 0, 0.4) * 0.7)
    robe.tint("161110", ramp(near + 0.06 * noise(robe.v, 16, 4, 2), -0.2, -0.05))
    rim = ramp(near, -0.018, -0.005) * ramp(noise(robe.v, 9, 12, 2), 0.0, 0.25)
    robe.tint("ff8a30", rim).shine("ff5a10", rim).times(1 + 0.3 * np.clip(robe.curve(14), -1, 0.7)).wash(1.15, 0.6, 0.2)
    robe.skin = lambda x: rags.skin(rig, x)
    robe.soft = True
    parts.append(robe)
    girdle = [rope("rope", ring((0, 0.275, z), 0.138, 0.125, 12, 6, 0.004, z * 9), 0.0095, seed=int(z * 100), closed=True, color="8d8272") for z in (0.852, 0.87)]
    tail_ = rope("rope", [(0.06, 0.155, 0.86), (0.075, 0.12, 0.8), (0.08, 0.1, 0.68), (0.085, 0.095, 0.56)], [0.0095, 0.0095, 0.009, 0.016], seed=8, color="8d8272")
    g = merge("girdle", girdle, skin="hips")
    tail_.skin = lambda x: rags.skin(rig, x, 0.05)
    parts += [g, tail_]

    both = lambda arm, fore, claw=0: dict(arm_l=(arm[0], -arm[1], -arm[2]), arm_r=arm, fore_l=(fore, 0, 0), fore_r=(fore, 0, 0), claw_l=(claw, 0, 0), claw_r=(claw, 0, 0))
    stance = dict(move=(0, 0, -0.03), hips=(6, 0, 0), waist=(4, 0, 0), chest=(6, 0, 0), neck=(-6, 0, 0), head=(-12, 0, 0), foot_l=(0.02, -0.08, 0), foot_r=(-0.02, 0.1, 0), **both((-10, 4, 0), -16))
    stance["foot_l~"], stance["foot_r~"] = (0, 0, 10), (0, 0, -18)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add("move", (0.03 * math.sin(w), 0, 0.012 * math.sin(2 * w)))
        add("hips", (0, 3 * math.sin(w), 4 * math.sin(w)))
        add("chest", (4 * math.sin(2 * w - 0.6), -4 * math.sin(w - 0.3), 4 * math.sin(w - 0.4)))
        # The head hangs, then jerks up to smell.
        sniff = ramp(t, 1.3, 1.42) - ramp(t, 2.2, 2.6)
        jit = sniff * math.sin(t * 34) * 2.2
        add("neck", (5 * math.sin(2 * w - 1) - 14 * sniff, 0, 6 * math.sin(w - 0.8)))
        add("head", (4 * math.sin(2 * w - 1.4) - 10 * sniff + jit, 14 * sniff - 5 * math.sin(w), 9 * math.sin(w - 1)))
        add("jaw", (4 + 5 * math.sin(2 * w - 0.4) - 8 * sniff + jit, 0, 0))
        for s, k in (("l", 1), ("r", -1)):
            add("arm_" + s, (6 * math.sin(2 * w - 1.1 + 0.8 * k), 3 * math.sin(w), 0))
            add("fore_" + s, (7 * math.sin(2 * w - 1.8 + 0.8 * k), 0, 0))
            add("claw_" + s, (12 * math.sin(4 * w + 1.5 * k), 0, 0))
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    attack = keyed(0.9, {
        0.2: dict(move=(0.03, 0.1, -0.06), hips=(0, 0, 20), waist=(0, 0, 6), chest=(-6, 0, 24), neck=(-4, 0, -10), head=(-8, 0, -30), jaw=(14, 0, 0), arm_l=(20, -70, 24), fore_l=(-84, 0, 0), claw_l=(-26, 0, 0), arm_r=(-36, 8, 0), fore_r=(-36, 0, 0)),
        0.33: dict(move=(0.03, 0.09, -0.05), hips=(0, 0, 24), chest=(-10, 0, 30), head=(-8, 0, -38), arm_l=(4, -92, 16), fore_l=(-72, 0, 0), claw_l=(-34, 0, 0), foot_l=(0.02, -0.14, 0.05)),
        0.45: dict(move=(-0.02, -0.18, -0.08), hips=(14, 0, -12), waist=(8, 0, -4), chest=(16, 0, -16), neck=(-6, 0, 6), head=(-22, 0, 20), jaw=(22, 0, 0), arm_l=(-92, -14, -10), fore_l=(-4, 0, 0), claw_l=(8, 0, 0), arm_r=(24, 16, 0), foot_l=(0.03, -0.3, 0)),
        0.57: dict(move=(-0.02, -0.2, -0.12), hips=(18, 0, -22), chest=(22, 0, -34), head=(-24, 0, 40), arm_l=(-62, 20, -40), fore_l=(-26, 0, 0), claw_l=(-20, 0, 0), arm_r=(30, 22, 0), foot_l=(0.03, -0.3, 0)),
        0.74: dict(move=(0, -0.05, 0.0), hips=(8, 0, -4), chest=(8, 0, -6), jaw=(4, 0, 0), foot_l=(0.02, -0.14, 0.03)),
    }, rest)
    clamp_ = dict(foot_l=(0.05, -0.34, 0), foot_r=(-0.05, 0.02, 0))
    special = keyed(1.2, {
        0.22: dict(move=(0, 0.1, -0.24), hips=(26, 0, 0), waist=(10, 0, 0), chest=(14, 0, 0), neck=(-20, 0, 0), head=(-26, 0, 0), jaw=(-6, 0, 0), **both((-26, 26, 0), -30, 6)),
        0.36: dict(move=(0, 0.08, -0.25), hips=(28, 0, 0), chest=(16, 0, 0), **both((-22, 30, 0), -34, 10)),
        0.52: dict(move=(0, -0.12, 0.2), hips=(-2, 0, 0), waist=(-6, 0, 0), chest=(-12, 0, 0), neck=(-12, 0, 0), head=(-22, 0, 0), jaw=(30, 0, 0), foot_l=(0.03, 0.0, 0.24), foot_r=(-0.03, 0.16, 0.3), **both((-138, 40, 0), -22, -34)),
        0.7: dict(move=(0, -0.3, -0.06), hips=(24, 0, 0), waist=(12, 0, 0), chest=(12, 0, 0), neck=(4, 0, 0), head=(6, 0, 0), jaw=(-14, 0, 0), **clamp_, **both((-104, -10, 0), -18, -24)),
        0.78: dict(move=(0.03, -0.3, -0.08), hips=(24, 0, 5), chest=(14, 0, 14), neck=(4, 0, 12), head=(4, 24, 14), jaw=(-14, 0, 0), **clamp_, **both((-100, -12, 0), -22, -28)),
        0.86: dict(move=(-0.03, -0.29, -0.08), hips=(23, 0, -5), chest=(13, 0, -14), neck=(4, 0, -12), head=(4, -24, -14), jaw=(-13, 0, 0), **clamp_, **both((-98, -10, 0), -24, -28)),
        0.94: dict(move=(0.0, -0.22, -0.04), hips=(14, 0, 4), chest=(-2, 0, 10), neck=(-14, 0, 8), head=(-26, 8, 8), jaw=(12, 0, 0), **clamp_, **both((-72, 12, 0), -46, -20)),
        1.07: dict(move=(0, -0.08, -0.02), hips=(8, 0, 0), chest=(4, 0, 0), foot_l=(0.03, -0.2, 0.05), foot_r=(-0.03, 0.05, 0)),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.04, 0.14, 0.0), hips=(-12, 0, 10), chest=(-24, 0, 22), neck=(-10, 0, 8), head=(-20, 22, 14), jaw=(26, 0, 0), arm_l=(-46, -46, 0), arm_r=(-26, 52, 0), fore_l=(-56, 0, 0), fore_r=(-64, 0, 0), claw_l=(-26, 0, 0), claw_r=(-26, 0, 0), foot_r=(-0.02, 0.24, 0.02)),
        0.22: dict(move=(0.02, 0.1, -0.11), hips=(14, 0, 4), chest=(16, 0, 4), head=(4, 0, 4), jaw=(2, 0, 0), foot_r=(-0.02, 0.24, 0)),
    }, rest)
    dodge = keyed(0.5, {
        0.07: dict(move=(0.05, 0.02, -0.12), hips=(14, -6, 0)),
        0.21: dict(move=(-0.38, 0.12, -0.12), hips=(30, -12, 14), chest=(18, -8, 14), neck=(-16, 0, 0), head=(-34, 14, -20), arm_l=(-60, -30, 0), arm_r=(-66, 46, 0), fore_l=(-10, 0, 0), fore_r=(-6, 0, 0), foot_l=(-0.34, 0.0, 0.12), foot_r=(-0.42, 0.12, 0.05)),
        0.33: dict(move=(-0.4, 0.1, -0.22), hips=(36, 3, 6), chest=(20, 0, 6), neck=(-18, 0, 0), head=(-40, 0, -8), arm_l=(-72, -10, 0), arm_r=(-72, 20, 0), fore_l=(-6, 0, 0), fore_r=(-6, 0, 0), foot_l=(-0.38, -0.04, 0), foot_r=(-0.42, 0.14, 0)),
    }, rest)
    fall = topple(rest, 0.62, back=0.36, side=-0.03, roll=-20, legs=dict(thigh_l=(8, 0, -24), shin_l=(-6, 0, 0), thigh_r=(24, 0, 16), shin_r=(-40, 0, 0)), arms=dict(arm_l=(10, -58, 0), arm_r=(14, 60, 0), fore_l=(-10, 0, 0), fore_r=(-16, 0, 0), claw_l=(-34, 0, 0), claw_r=(-40, 0, 0), jaw=(24, 0, 0)), early=dict(jaw=(32, 0, 0), arm_l=(-70, -36, 0), arm_r=(-60, 50, 0)))
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.5, closeups=[((0, -0.18, 1.34), 30, 2.0), ((0, 0.05, 0.95), 50, 4.2), ((0, 0.1, 0.95), 205, 4.2)])


# Plague acolyte ------------------------------------------------------------
SICK = "a8a62c"


def wool(p, seed, color="6b6250", stain="3c3a22"):
    """Undyed wool, stained from the hem up by what he carries."""
    p.fill(color, 0.95, 0, 0.35, 0.55, 14)
    p.tint("4b4335", ramp(noise(p.v, 5, seed, 3), 0.0, 0.4) * 0.6)
    p.tint(stain, ramp(noise(p.v, 6, seed + 3, 3), 0.1, 0.32) * 0.7)
    return p.times(1 + 0.3 * np.clip(p.curve(14), -1, 0.7))


def patches(p, spots):
    """Mended places: another cloth, sewn on with big stitches."""
    for i, (u, w, a, b) in enumerate(spots):
        x, y = (p.u - u) / a, (p.w - w) / b
        x, y = x + 0.12 * y, y - 0.1 * x
        far = np.maximum(np.abs(x), np.abs(y))
        p.push(0.0035 * ramp(-far, -1.04, -0.97))
        p.tint(("5a4a34", "4d5038", "6b5a48")[i % 3], ramp(-far, -1.02, -0.99) * 0.9)
        edge = ramp(-np.abs(far - 0.93), -0.05, -0.02)
        along = np.where(np.abs(x) > np.abs(y), y * b * 4.5, x * a * 9)
        p.tint("b7a67c", edge * ((along * 9) % 1 < 0.55) * 0.9)
    return p


def boil(at, out, r):
    """A swollen, wet blister."""
    c = Clay(A(at) - r * 2, A(at) + r * 2, r / 5)
    c.ball(A(at) - norm(out) * r * 0.35, r * 1.1, k=0.01)
    p = Part("boil", *c.mesh(1), 44)
    top = (p.v - at) @ norm(out) / r
    p.fill("7c5a45", 0.4, 0, 0.3, 0.15, 6).tint("8f3d2c", ramp(top, -0.4, 0.2) * 0.7)
    return p.fill("c3b545", 0.12, 0, 0.3, 0.05, 5, 0.3, mask=ramp(top, 0.25, 0.55))


def acolyte(name):
    J = dict(
        hips=(0, 0.06, 0.95), waist=(0, 0.075, 1.09), chest=(0, 0.06, 1.27), neck=(0, -0.045, 1.5), head=(0, -0.13, 1.56), crown=(0, -0.175, 1.735),
        clavicle=(0.035, -0.05, 1.46), shoulder=(0.205, 0.01, 1.44), elbow=(0.34, 0.03, 1.17), wrist=(0.415, -0.075, 0.92), knuckle=(0.45, -0.115, 0.83),
        hip=(0.1, 0.05, 0.91), knee=(0.15, 0.0, 0.52), ankle=(0.17, 0.07, 0.095), ball=(0.2, -0.06, 0.026), toe=(0.215, -0.145, 0.02),
    )
    J = {k: A(v, float) for k, v in J.items()}
    robe_ = Skirt("robe", "hips", (0, 0.06), 1.08, 0.05, 0.16, 0.4, count=8, stiff=16, damp=6, sag=0.6, limit=60, legs=0.085)
    bones = human_bones(J) + finger_bones(J, two=True) + robe_.bones
    # The censer hangs from the right fist on its chain.
    fistpos = flip(J["wrist"] * 0.2 + J["knuckle"] * 0.8) + [0.03, -0.012, 0.0]
    link_, pot = fistpos + [0, 0, -0.3], fistpos + [0, 0, -0.52]
    bones += [("chain", "hand_r", fistpos, link_), ("censer", "chain", link_, pot)]
    rig = Rig(name, bones, HUMAN_LIMBS, robe_.springs)
    v, f, _ = human("GEO-body_male_realistic", J, hands=True, eyes=True, thick=dict(hand=1.2, fore=0.95, neck=0.9, waist=1.1, foot=1.1, toes=1.1))
    whole = Part("body", v, f)
    skin_ = human_skin(rig, whole)
    parts = []
    hands_ = np.max([(np.abs(v[:, 0]) - 0.34) * 1.0 - 0.0, 0.3 - v[:, 2]], 0)
    hands_ = np.where((np.abs(v[:, 0]) > 0.3) & (v[:, 2] > 0.6), 1.12 - v[:, 2], 0.3 - v[:, 2])
    bv, bf, how = clip(v, f, hands_)
    p = Part("skin", bv, bf, 3000, skin=carry(skin_, how), reach=0.012)
    p.detail = 1.4
    p.push(0.004 * ramp(noise(p.v, 24, 4, 2), 0.1, 0.5))
    p.fill("8b7f68", 0.6, 0, 0.3, 0.12, 7).tint("5d6038", ramp(noise(p.v, 9, 5, 3), -0.05, 0.35) * 0.6).tint("6d3a2e", ramp(noise(p.v, 16, 7, 2), 0.12, 0.4) * 0.6)
    p.tint("2b2a1e", ramp(-p.v[:, 2], -0.9, -0.74) * (p.v[:, 2] > 0.5) * 0.75)
    parts.append(p.wash(1.15, 0.6, 0.3, 0.4))
    boils = []
    rng = np.random.default_rng(3)
    tree_n = p.n
    for want, r_ in (((0.4, -0.1, 0.93), 0.017), ((0.375, -0.02, 0.98), 0.014), ((0.42, -0.06, 0.89), 0.012), ((0.36, -0.05, 1.03), 0.016), ((-0.4, -0.04, 0.95), 0.015), ((-0.37, -0.0, 1.0), 0.012), ((0.41, -0.02, 0.92), 0.01)):
        i = np.argmin(np.linalg.norm(p.v - want, axis=1))
        b = boil(p.v[i], p.n[i], r_)
        b.skin = np.repeat(p.skin[i : i + 1], len(b.v), 0)
        boils.append(b)

    # Robe: a long skirt, a loose top over his bent back, wide sleeves.
    solid = [reduced(*capped(*clip(v, f, 1.2 - v[:, 2])[:2]), 5000)]

    def cone(u, w):
        a = u * 2 * np.pi
        r0 = (0.15 + 0.3 * w**0.85) * (1 + (0.03 + 0.1 * w) * np.cos(a * 9 + 2 * np.sin(a * 2)))
        return np.stack([r0 * np.sin(a) * 1.08, 0.065 - r0 * np.cos(a) * 0.98, 1.12 - 1.1 * w], -1)

    sv, sf, su, sw = sheet(cone, 84, 26, wrap=True)
    sv = drape(sv, sf, np.where(sw < 0.05, 1.0, 0.0), solid, frames_=34, stiff=4)
    ang = lambda u: np.stack([np.cos(u * 2 * np.pi), np.sin(u * 2 * np.pi)], -1)
    tatter = lambda u, w: (w - 0.955 - 0.2 * noise(np.column_stack([ang(u), w * 0.7]), 3.2, 6, 4) - 0.02 * noise(np.column_stack([ang(u), w]), 22, 3)) * 0.6
    low = cloth("robe", sv, sf, su, sw, tatter, tris=1700, wrinkle=0.003, seed=4)
    wool(low, 3)
    low.tint("23231a", ramp(low.w + 0.3 * noise(low.v, 6, 9, 3), 0.62, 1.05) * 0.9)
    patches(low, ((0.93, 0.42, 0.045, 0.13), (0.13, 0.68, 0.05, 0.1), (0.36, 0.5, 0.04, 0.12), (0.7, 0.62, 0.05, 0.11)))
    low.skin = lambda x: robe_.skin(rig, x)
    low.soft = True
    parts.append(low.wash(1.18, 0.55, 0.3, 0.5))
    loose = spread(v, whole.e, 40)
    loose = loose + normals(loose, f) * 0.016
    hump = 0.075 * spot(loose, (0.02, 0.17, 1.38), 0.15) + 0.03 * spot(loose, (-0.08, 0.17, 1.3), 0.08)
    loose = loose + normals(loose, f) * hump[:, None]
    field = np.min([v[:, 2] - 1.06, 1.51 - v[:, 2], np.where(v[:, 2] < 1.25, 0.24 - np.abs(v[:, 0]), 0.29 - np.abs(v[:, 0])), 0.4 * (v[:, 1] + 0.105 + 0.6 * np.maximum(1.47 - v[:, 2], 0))], 0)
    top = shell("top", loose, f, field, 0.004, 2000, lambda x: 0.005 * noise(x, (12, 12, 5), 5, 2) + 0.0025 * noise(x, 30, 7), skin=skin_, reach=0.025)
    parts.append(wool(top, 5).wash(1.18, 0.55, 0))
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        sh, el, wr = J["shoulder"] * m, J["elbow"] * m, J["wrist"] * m
        gv, gf, gu, gw = sleeve([sh * 0.8 + el * 0.2, el * 0.9 + sh * 0.1, el * 0.5 + wr * 0.5, el * 0.06 + wr * 0.94], 0.078, 0.125, drop=0.2)
        torn = lambda u, w, k=k: (w - 0.93 - 0.16 * noise(np.column_stack([ang(u), w + 9 * k]), 3, 4, 4)) * 0.6
        sl = cloth("sleeve_" + s, gv, gf, gu, gw, torn, tris=480, wrinkle=0.003, seed=k + 3)
        wool(sl, 9 + k).tint("23231a", ramp(sl.w + 0.3 * noise(sl.v, 9, 9, 3), 0.6, 1.0) * 0.85)
        sl.skin = lambda x, s=s: rig.skin(x, dict([(f"clavicle_{s}", 0.02), (f"arm_{s}", 0.02), (f"fore_{s}", 0.0)]), k=0.03)
        parts.append(sl.wash(1.18, 0.6, 0))

    # Hood and shoulder mantle of a darker, waxed cloth.
    H = J["head"]
    c = Clay(H - 0.32, H + 0.42, 0.0065)
    c.ball(H + [0, 0.025, 0.09], (0.128, 0.165, 0.168), turn(12), k=0.04)
    c.limb([H + [0, 0.05, 0.16], H + [0, 0.15, 0.2], H + [0, 0.22, 0.13]], [0.1, 0.06, 0.022], k=0.07)
    c.limb([H + [0, 0.05, 0.0], H + [0, 0.07, -0.1]], [0.13, 0.15], k=0.08)
    c.ball(H + [0, -0.03, 0.075], (0.105, 0.155, 0.142), turn(12), k=0.012, op="cut")
    c.ball(H + [0, -0.2, 0.06], (0.092, 0.14, 0.125), turn(12), k=0.02, op="cut")
    c.limb([H + [0, 0.04, 0.0], H + [0, 0.03, -0.3]], [0.105, 0.12], k=0.02, op="cut")
    hood = Part("hood", *c.mesh(2, 1), 1700, skin="head", reach=0.02)
    hz = hood.v - H
    fold_ = np.sin(np.arctan2(hz[:, 1] + 0.1, hz[:, 2] + 0.12) * 13 + 5 * noise(hood.v, 5, 3)) * ramp(hz[:, 1], -0.1, 0.05)
    hood.push(0.005 * fold_ + 0.004 * noise(hood.v, 16, 4, 2))
    dark_ = lambda q, sd: wool(q, sd, "4a4636", "2c2c1a")
    dark_(hood, 7)
    rim = ramp(-hz[:, 1], 0.09, 0.115) * ramp(np.abs(hz[:, 0]) + np.abs(hz[:, 2] - 0.07), 0.07, 0.1)
    hood.tint("7a6a3a", rim * 0.55)
    hood.tint("0f0e0a", ramp(-np.linalg.norm((hood.v - H - [0, -0.02, 0.075]) / [0.112, 0.16, 0.15], axis=1), -1.0, -0.9) * 0.8)
    parts.append(hood.wash(1.2, 0.55, 0))

    def yoke(u, w):
        a = u * 2 * np.pi
        r0 = 0.1 + 0.25 * w
        front = np.clip(np.cos(a), 0, 1)
        return np.stack([r0 * np.sin(a) * 1.05, -0.02 + 0.06 * w - r0 * np.cos(a) * 0.9, 1.6 - 0.05 * w + 0.08 * np.cos(a + np.pi) * w - 0.03 * front], -1)

    mv, mf, mu, mw = sheet(yoke, 72, 16, wrap=True)
    body2 = reduced(*capped(*clip(loose, f, v[:, 2] - 0.98)[:2]), 6000)
    mv = drape(mv, mf, np.where(mw < 0.08, 1.0, 0.0), [body2], frames_=40, stiff=4, gap=0.012)
    jag = lambda u, w: (w - 0.86 - 0.22 * noise(np.column_stack([ang(u), 0 * w]), 3.6, 6, 4) - 0.1 * np.cos(u * 2 * np.pi)) * 0.6
    mantle = cloth("mantle", mv, mf, mu, mw, jag, tris=1100, wrinkle=0.003, seed=7)
    dark_(mantle, 11).tint("7a6a3a", ramp(jag(mantle.u, mantle.w), -0.03, -0.022) * 0.5)
    mantle.skin = lambda x: rig.skin(x, dict(chest=0.13, neck=0.04, clavicle_l=0.06, clavicle_r=0.06, arm_l=0.045, arm_r=0.045), k=0.05)
    parts.append(mantle.wash(1.2, 0.55, 0))

    # The face is bound in linen, wet where it touches the mouth.
    c = Clay(H - 0.16, H + 0.24, 0.0042)
    c.ball(H + [0, -0.01, 0.085], (0.078, 0.1, 0.108), turn(8), k=0.02)
    c.ball(H + [0, -0.055, 0.012], (0.056, 0.058, 0.056), k=0.03)
    c.limb([H + [0, -0.105, 0.078], H + [0, -0.125, 0.042]], [0.013, 0.019], k=0.025)
    c.limb([H + [0.055, -0.088, 0.1], H + [0, -0.11, 0.098], H + [-0.055, -0.088, 0.1]], [0.012, 0.014, 0.012], k=0.02)
    for k in (1, -1):
        c.ball(H + [0.034 * k, -0.11, 0.078], (0.023, 0.028, 0.012), k=0.01, op="cut")
        c.ball(H + [0.05 * k, -0.075, 0.045], (0.02, 0.025, 0.02), k=0.03)
    c.ball(H + [0, -0.12, 0.004], (0.02, 0.022, 0.006), k=0.01, op="cut")
    c.limb([H, H + [0, 0.04, -0.08]], [0.056, 0.06], k=0.03)
    fc = Part("face", *c.mesh(1, 1), 1200, skin="head", reach=0.008)
    q = fc.v - H
    bands = np.zeros(len(q))
    tone = np.zeros(len(q))
    for i, (slope, tilt, off) in enumerate(((0.35, 0.1, 0.0), (-0.45, 0.0, 0.4), (0.08, -0.3, 0.7))):
        h_ = (q[:, 2] + slope * q[:, 0] + tilt * q[:, 1]) / 0.031 + off
        in_ = noise(fc.v, 5, 20 + i) + (0.1 if i == 0 else -0.08)
        top_ = in_ > np.max([noise(fc.v, 5, 20 + j) + (0.1 if j == 0 else -0.08) for j in range(3) if j != i], 0)
        saw = h_ % 1
        bands = np.where(top_, saw, bands)
        tone = np.where(top_, _tone(np.floor(h_), i), tone)
    fc.push(0.0042 * bands)
    fc.fill("a3936c", 0.9, 0, 0.5, 0.45, 16).times(0.8 + 0.4 * tone).tint("4a3f28", (1 - ramp(bands, 0.0, 0.16)) * 0.85)
    fc.tint("6d6a24", spot(q, (0, -0.115, 0.0), 0.05) * 0.85).tint("3f3a14", spot(q, (0, -0.12, 0.002), 0.024))
    for k in (1, -1):
        fc.tint("0d0b07", spot(q * [1, 1, 1.5], A([0.034 * k, -0.095, 0.078]) * [1, 1, 1.5], 0.022))
    fc.tint("1a1810", ramp(-q[:, 2], 0.02, 0.05))
    fc.detail = 1.5
    parts.append(fc.wash(1.2, 0.6, 0))
    eyes = []
    for k in (1, -1):
        c0 = H + [0.034 * k, -0.082, 0.078]
        cl = Clay(c0 - 0.025, c0 + 0.025, 0.0028)
        cl.ball(c0, 0.0125)
        e = Part("eye", *cl.mesh(1), 110).fill("8d8a40", 0.2)
        look_ = ramp(norm(e.v - c0) @ norm([0, -1, -0.05]), 0.82, 0.93)
        eyes.append(e.shine("b8b01e", look_))
    parts.append(merge("eyes", eyes, skin="head"))

    # Belt with bottles of what he collected.
    belt = [rope("rope", ring((0, 0.062, z), 0.172, 0.158, 12, 3, 0.004, z * 7), 0.0115, seed=int(z * 90), closed=True, color="75684e") for z in (1.082, 1.104)]
    parts.append(merge("belt", belt, skin="hips"))
    hung = []
    for i, (a, l, sz, fluid) in enumerate(((-48, 0.12, 1.0, SICK), (-20, 0.17, 0.8, "6f7a22"), (38, 0.13, 1.1, "8f8420"), (66, 0.19, 0.75, SICK))):
        a = math.radians(a)
        at = A([math.sin(a) * 0.2, 0.062 - math.cos(a) * 0.19, 1.07 - l])
        at[:2] += A([math.sin(a), -math.cos(a)]) * l * 0.38
        prof = [(0.0, -0.05), (0.03, -0.047), (0.036, -0.03), (0.036, 0.005), (0.03, 0.02), (0.014, 0.03), (0.013, 0.042), (0.018, 0.045), (0.018, 0.052), (0.0, 0.052)]
        g_ = lathe("jar", [(r_ * sz, z * sz) for r_, z in prof], at, n=9, fine=0.007)
        h_ = (g_.v[:, 2] - at[2]) / sz
        g_.fill("3d4230", 0.12, 0, 0.6, 0.02, 5, 0.6).fill(fluid, 0.1, 0, 0.5, 0.02, 5, 0.4, mask=1 - ramp(h_, 0.0, 0.004))
        g_.shine(fluid, (1 - ramp(h_, -0.004, 0.002)) * 0.07)
        g_.fill("5d452c", 0.85, 0, 0.5, 0.4, 9, mask=ramp(h_, 0.034, 0.04))
        string = rope("rope", [at + [0, 0, 0.04 * sz], at * [0.9, 0.9, 1] + [0, 0.006, 0.09], (math.sin(a) * 0.178, 0.062 - math.cos(a) * 0.164, 1.09)], 0.005, lo=3, seed=i, color="75684e")
        for q in (g_, string):
            q.skin = robe_.skin(rig, q.v, 0.05)
            hung.append(q)
    parts.append(merge("jars", hung, reach=0.008))
    parts.append(merge("boils", boils, reach=0.006))

    # The censer: pierced brass, gone green, over coals that should not be that color.
    e0 = pot + [0, 0, 0.0]
    iron = []
    bowl = lathe("bowl", [(0.0, -0.095), (0.034, -0.095), (0.04, -0.088), (0.024, -0.078), (0.05, -0.06), (0.078, -0.03), (0.086, 0.0), (0.092, 0.004), (0.092, 0.014), (0.084, 0.016)], e0, n=16, fine=0.007)
    lid = lathe("lid", [(0.088, 0.018), (0.09, 0.026), (0.082, 0.032), (0.076, 0.06), (0.056, 0.088), (0.05, 0.092), (0.048, 0.112), (0.034, 0.128), (0.016, 0.138), (0.013, 0.15), (0.018, 0.158), (0.0, 0.168)], e0, n=16, fine=0.006)
    q = lid.v - e0
    a = np.arctan2(q[:, 0], -q[:, 1])
    slot = (np.abs(((a * 8 / (2 * np.pi)) % 1) - 0.5) * 2 < 0.52 - 0.42 * np.abs(q[:, 2] - 0.056) / 0.022) & (np.abs(q[:, 2] - 0.056) < 0.022)
    slot |= (np.abs(((a * 8 / (2 * np.pi)) % 1) - 0.5) * 2 < 0.45) & (np.abs(q[:, 2] - 0.102) < 0.007)
    slot = spread(slot.astype(float), lid.e, 1)
    for g_, sd in ((bowl, 3), (lid, 4)):
        c_ = g_.curve(6)
        g_.fill("8d6c33", 0.42, 0.85, 0.8, 0.15, 7).fill("4c5c44", 0.8, 0.2, 0.3, 0.4, 9, mask=ramp(noise(g_.v, 16, sd, 3) - 0.35 * c_, 0.0, 0.25))
        iron.append(g_)
    lid.push(-0.006 * slot)
    lid.fill("e4e060", 0.5, 0, 0, 0, 5, 0, mask=slot).shine("b4b81c", slot)
    parts.append(merge("censer", iron, skin="censer", reach=0.01))
    links = [chain([fistpos + [0, 0, 0.02], fistpos + [0, 0, -0.14], link_ + [0, 0, 0.0]], 0.027, 0.0052, rig, ["chain"], color="6d5a35")]
    hub = link_ + [0, 0, -0.005]
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.4
        links.append(chain([hub, hub * 0.4 + e0 * 0.6 + [0.05 * math.sin(a), 0.05 * math.cos(a), 0.05], e0 + [0.09 * math.sin(a), 0.09 * math.cos(a), 0.012]], 0.026, 0.0042, rig, ["censer"], lo=3, color="6d5a35"))
    ch = merge("chains", links, reach=0.008)
    parts.append(ch)

    G = lambda s, a, b=None: fist(rig, s, a, b)
    stance = dict(
        move=(0, 0, -0.03), hips=(4, 0, 6), waist=(3, 0, 0), chest=(4, 0, 4), neck=(4, 0, -4), head=(-8, 0, -6),
        arm_l=(-22, 4, -20), fore_l=(-62, 0, -20), hand_l=(-6, 0, 20), arm_r=(-34, 6, 0), fore_r=(-46, 0, 6), hand_r=(16, 0, 0),
        foot_l=(-0.02, -0.08, 0), foot_r=(0.02, 0.08, 0), **G("l", 34), **G("r", 86, 80),
    )
    stance["chain!"] = stance["censer!"] = (0, 0, -1)

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add("move", (0.022 * math.sin(w), 0, 0.006 * math.sin(2 * w)))
        add("hips", (0, 2.4 * math.sin(w), 2 * math.sin(w)))
        add("chest", (2.4 * math.sin(2 * w - 0.5), -2 * math.sin(w - 0.3), 4 * math.sin(w - 0.3)))
        add("head", (3 * math.sin(2 * w - 1), 7 * math.sin(w - 0.9), -4 * math.sin(w - 0.6)))
        add("arm_r", (4 * math.sin(2 * w - 0.2), 0, 4 * math.sin(w)))
        add("fore_l", (4 * math.sin(2 * w - 1.4), 0, 0))
        pose.update({c_: A(x) for c_, x in G("l", 32 + 9 * math.sin(4 * w)).items()})
        pose["chain!"] = A([0.12 * math.cos(w), -0.3 * math.sin(2 * w), -1])
        pose["censer!"] = A([0.12 * math.cos(w - 0.4), -0.36 * math.sin(2 * w - 0.4), -1])
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    fling = lambda a, b=None: {"chain!": tuple(norm(a)), "censer!": tuple(norm(b or a))}
    attack = keyed(0.9, {
        0.2: dict(move=(-0.02, 0.09, -0.05), hips=(0, 0, -18), waist=(0, 0, -6), chest=(-6, 0, -18), head=(-4, 0, 34), arm_r=(20, 44, 0), fore_r=(-60, 0, 0), hand_r=(0, 0, 0), arm_l=(-52, -6, -8), fore_l=(-40, 0, 0), **fling((-0.3, 1, -0.5), (-0.2, 1, -0.1))),
        0.31: dict(move=(-0.02, 0.08, -0.05), hips=(0, 0, -20), chest=(-9, 0, -22), arm_r=(-60, 84, 0), fore_r=(-50, 0, 0), hand_r=(-10, 0, 0), **fling((-0.3, 0.7, 0.9), (-0.2, 0.9, 0.6))),
        0.38: dict(arm_r=(-120, 40, 0), fore_r=(-30, 0, 0), **fling((0, 0.1, 1), (0, 0.5, 1))),
        0.45: dict(move=(0.02, -0.16, -0.08), hips=(12, 0, 14), waist=(8, 0, 6), chest=(16, 0, 16), neck=(-4, 0, 0), head=(-18, 0, -26), arm_r=(-88, 2, 12), fore_r=(-6, 0, 0), hand_r=(20, 0, 0), arm_l=(24, -26, 0), fore_l=(-46, 0, 0), foot_l=(-0.01, -0.3, 0), **fling((0.05, -1, 0.02), (0.05, -1, -0.15))),
        0.55: dict(move=(0.02, -0.17, -0.1), hips=(14, 0, 18), chest=(20, 0, 20), head=(-20, 0, -30), arm_r=(-62, 0, 24), fore_r=(-10, 0, 0), foot_l=(-0.01, -0.3, 0), **fling((0.4, -0.5, -0.8), (0.4, -0.7, -0.6))),
        0.68: dict(move=(0.01, -0.09, -0.04), hips=(8, 0, 8), chest=(8, 0, 6), head=(-10, 0, -10), foot_l=(-0.01, -0.2, 0.02), **fling((0.1, 0.4, -0.9), (0.2, 0.3, -1))),
        0.8: dict(**fling((0, -0.35, -0.9), (0, -0.2, -1))),
    }, rest)
    ring_ = lambda deg, dip=0.15: (math.sin(math.radians(deg)), -math.cos(math.radians(deg)), -dip)
    up = dict(arm_r=(-150, 26, 0), fore_r=(-22, 0, 0), hand_r=(-10, 0, 0))
    special = keyed(1.2, {
        0.14: dict(move=(0, 0.04, -0.07), hips=(8, 0, -8), chest=(8, 0, -10), arm_r=(-60, 30, 0), **fling((-0.8, 0.3, -0.7))),
        0.26: dict(chest=(-4, 0, -10), head=(-14, 0, 6), **up, **fling(ring_(-120, 0.0), ring_(-140, 0.0))),
        0.33: dict(**fling(ring_(-20, 0.0), ring_(-50, 0.0))),
        0.4: dict(chest=(-8, 0, 0), **up, **fling(ring_(90, 0.0), ring_(60, 0.0))),
        0.47: dict(**fling(ring_(180, 0.0), ring_(150, 0.0))),
        0.54: dict(move=(0, 0.05, 0.01), hips=(-4, 0, -8), waist=(-6, 0, 0), chest=(-14, 0, -8), head=(-12, 0, 8), arm_l=(-70, -40, 0), fore_l=(-50, 0, 0), **up, **fling(ring_(250, -0.3), ring_(225, -0.2))),
        0.62: dict(arm_r=(-140, 16, 0), fore_r=(-10, 0, 0), **fling((0.0, -0.5, 0.95), (0, 0.2, 1))),
        0.7: dict(move=(0, -0.18, -0.14), hips=(20, 0, 6), waist=(12, 0, 0), chest=(24, 0, 8), neck=(-6, 0, 0), head=(-26, 0, -10), arm_r=(-74, 0, 10), fore_r=(-4, 0, 0), hand_r=(10, 0, 0), arm_l=(30, -34, 0), fore_l=(-30, 0, 0), foot_l=(-0.01, -0.32, 0), **fling((0.05, -0.85, -0.6), (0.05, -0.7, -0.75))),
        0.8: dict(move=(0, -0.18, -0.13), hips=(19, 0, 4), chest=(22, 0, 4), foot_l=(-0.01, -0.32, 0), arm_r=(-66, 4, 6), **fling((0.3, -0.45, -0.9), (0.4, -0.2, -0.9))),
        0.92: dict(move=(0, -0.14, -0.09), hips=(12, 0, 0), chest=(12, 0, -2), head=(-16, 0, 0), foot_l=(-0.01, -0.3, 0), arm_r=(-52, 8, 0), fore_r=(-22, 0, 0), **fling((-0.2, 0.1, -1), (-0.3, 0.2, -1))),
        1.06: dict(move=(0, -0.05, -0.03), hips=(6, 0, 3), foot_l=(-0.02, -0.16, 0.03), **fling((0.1, -0.2, -1), (0.1, -0.25, -1))),
    }, rest)
    hurt = keyed(0.45, {
        0.09: dict(move=(0.03, 0.12, -0.03), hips=(-8, 0, 8), chest=(-16, 0, 18), neck=(-8, 0, 0), head=(-16, 14, 12), arm_l=(-60, -34, 0), fore_l=(-84, 0, -10), arm_r=(-20, 34, 0), fore_r=(-60, 0, 0), foot_r=(0.02, 0.2, 0.02), **fling((-0.2, -0.75, -0.7), (-0.2, -0.9, -0.6))),
        0.22: dict(move=(0.02, 0.08, -0.08), hips=(12, 0, 6), chest=(16, 0, 6), head=(4, 0, 0), foot_r=(0.02, 0.2, 0), **fling((0.1, 0.5, -0.9), (0.1, 0.5, -0.9))),
    }, rest)
    dodge = keyed(0.5, {
        0.08: dict(move=(0.03, 0, -0.08), hips=(6, -4, 0)),
        0.22: dict(move=(-0.34, 0.1, -0.05), hips=(2, -12, 20), chest=(4, -8, 18), head=(-6, 12, -30), arm_l=(-40, -34, 0), arm_r=(-30, 44, 0), foot_l=(-0.34, 0.0, 0.09), foot_r=(-0.32, 0.12, 0.02), **fling((0.8, 0.0, -0.7), (0.9, 0, -0.5))),
        0.33: dict(move=(-0.36, 0.09, -0.1), hips=(10, 4, 10), chest=(10, 0, 8), foot_l=(-0.38, 0.0, 0), foot_r=(-0.3, 0.12, 0), **fling((-0.4, -0.1, -1), (-0.5, -0.1, -0.9))),
    }, rest)
    loosen = {**G("r", 30), **G("l", 20)}
    fall = crumple(rest, 1.05, 0.95, extra={
        0.24: fling((-0.3, -0.7, -0.6)), 0.5: fling((-0.5, -0.7, -0.35)), 0.7: fling((-0.75, -0.65, -0.03)),
    }, last={**loosen, **fling((-0.8, -0.6, -0.02)), "arm_r": (-150, 58, 0), "hand_r": (0, 0, 0)})
    for q in parts:
        if q.name in ("chains", "censer", "jars", "hood", "mantle"):
            q.soft = q.name != "censer"
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 1.85, closeups=[((0, -0.12, 1.55), 28, 2.1), ((0, 0, 1.15), 35, 4.4), ((0, 0.0, 1.15), 200, 5.0)])


def _tone(n, i):
    return ((np.sin(n * 12.9898 + i * 78.233) * 43758.5453) % 1.0)


# The Burned Bishop ---------------------------------------------------------
IVORY, OLDGOLD = "9d917a", "9a7638"


def scorched(p, burn, seed=0, rim=None):
    """White vestments going brown, then black, with a last line of fire."""
    b = burn + 0.16 * noise(p.v, 6, seed, 4)
    p.tint("7a5a38", ramp(b, 0.12, 0.42) * 0.85).tint("2b1d15", ramp(b, 0.36, 0.6)).tint("141110", ramp(b, 0.55, 0.8))
    if rim is not None:
        hot = ramp(rim, -0.02, -0.006) * ramp(noise(p.v, 6, seed + 12, 2), -0.12, 0.18)
        p.tint("ff8a30", hot).shine("ff5a10", hot)
    return p


def flames_of(x, y):
    """The sign of the cathedral: a candle flame in a ring of rays."""
    rad, a = np.hypot(x, y), np.arctan2(x, y)
    tear = np.hypot(x / (0.2 * np.clip(1 - y * 1.1, 0.05, 1.6)), (y + 0.02) / 0.42) < 1
    rays = (rad > 0.56) & (rad < 0.92) & (np.abs(((a * 12 / (2 * np.pi)) % 1) - 0.5) < 0.24 * (1.25 - rad))
    ring_ = np.abs(rad - 0.52) < 0.035
    return (tear | rays | ring_).astype(float)


def bishop(name):
    S = 1.42
    J = {k: A(x, float) * S for k, x in BONY.items()}
    bend = {"chest": (0, 0.02, 0), "neck": (0, -0.06, -0.02), "head": (0, -0.13, -0.05), "crown": (0, -0.155, -0.055), "clavicle": (0, -0.03, -0.01), "shoulder": (0.04, 0, -0.01), "elbow": (0.03, 0.02, 0), "wrist": (0.02, 0.0, 0), "knuckle": (0.02, 0.0, 0)}
    for k, x in bend.items():
        J[k] = J[k] + x
    alb = Skirt("alb", "hips", (0, 0.0), 1.5, 0.06, 0.2, 0.52, count=8, joints=2, stiff=14, damp=6, sag=0.8, limit=55, legs=0.11)
    cope = Skirt("cope", "chest", (0, 0.05), 1.98, 0.08, 0.26, 0.62, count=7, start=62, span=236, joints=3, stiff=9, damp=6, sag=3.2, limit=65, depth=(0.9, 1.12))
    stole = Skirt("stole", "chest", (0, 0.0), 1.72, 0.55, 0.23, 0.47, count=2, start=-16, span=32, joints=3, stiff=12, damp=6, sag=2.5, limit=60)
    bones = human_bones(J) + finger_bones(J, two=True) + alb.bones + cope.bones + stole.bones
    bones.append(("jaw", "head", J["head"] + A([0, -0.02, 0.03]) * S, J["head"] + A([0, -0.13, -0.07]) * S))
    rw, rk = flip(J["wrist"]), flip(J["knuckle"])
    grip = rw * 0.2 + rk * 0.8 + A([0.05, -0.02, -0.015])
    axis, edge_ = norm([0.12, -0.95, -0.28]), norm([0.05, -0.28, 0.96])
    sd = np.cross(axis, edge_)
    limbs = HUMAN_LIMBS + [dict(name="grip_r", upper="arm_r", lower="fore_r", end="hand_r", pole=(-0.7, 0.6, -0.5), space="chest", axis=tuple(axis), edge=tuple(edge_))]
    rig = Rig(name, bones, limbs, alb.springs + cope.springs + stole.springs)
    parts = []

    def burned(p, seed=0, heat=0.0):
        """Flesh cooked onto the bone."""
        c = p.curve(12)
        p.fill("6e5145", 0.58, 0, 0.45, 0.3, 9).tint("8a4433", ramp(noise(p.v, 5, seed, 3), 0.05, 0.35) * 0.65)
        p.tint("1c1513", ramp(-c, 0.05, 0.9) * 0.85)
        patch = ramp(noise(p.v, 3.4, seed + 11, 3), 0.0, 0.18)
        charred(p, patch, seed + 5, 24, 0.8, heat=0.02 + heat)
        return p

    skull = next((v, f) for n, bone, at, v, f in place([q for q in skeleton_pieces(S, 0) if "skull" in q[0]], J, source={k: A(x) * S for k, x in BONY.items()}))
    parts += dead_face(rig, skull, J, S, burned, dust=0.55, open_=13, dark=True)

    v, f, _ = human("GEO-body_male_realistic", J, hands=True, eyes=True, thick=dict(hand=1.5, fore=1.1, arm=1.2, neck=1.02, waist=1.3, chest=1.35, hips=1.3, thigh=1.2, shin=1.2, foot=1.5, toes=1.5, clavicle=1.3))
    whole = Part("body", v, f)
    skin_ = human_skin(rig, whole, S)
    reach = np.abs(v[:, 0])
    show = np.max([np.min([reach - 0.44, 1.66 - v[:, 2], v[:, 2] - 0.8], 0), 0.45 - v[:, 2], np.min([0.12 - reach, v[:, 2] - 1.98, J["head"][2] - 0.005 - v[:, 2] + 0.35 * (v[:, 1] - J["head"][1])], 0)], 0)
    bv, bf, how = clip(v, f, show)
    p = Part("skin", bv, bf, 3400, skin=carry(skin_, how), reach=0.016)
    p.detail = 1.2
    tendon = noise(p.v, (30, 30, 7), 3, 2, ridge=True)
    p.push(0.003 * tendon)
    parts.append(burned(p, 4, 0.05).wash(1.2, 0.55, 0.3, 0.5))

    # Alb: the long white under-robe.
    solid = [reduced(*capped(*clip(v, f, 1.62 - v[:, 2])[:2]), 5000)]

    def cone(u, w):
        a = u * 2 * np.pi
        r0 = (0.19 + 0.4 * w**0.85) * (1 + (0.03 + 0.1 * w) * np.cos(a * 11 + 2 * np.sin(a * 2)))
        return np.stack([r0 * np.sin(a) * 1.06, 0.0 - r0 * np.cos(a) * 0.95, 1.56 - 1.53 * w], -1)

    av, af, au, aw = sheet(cone, 100, 32, wrap=True)
    av = drape(av, af, np.where(aw < 0.04, 1.0, 0.0), solid, frames_=36, stiff=4, gap=0.016)
    around = lambda u: np.stack([np.cos(u * 2 * np.pi), np.sin(u * 2 * np.pi)], -1)
    eaten = lambda u, w: np.maximum(w - 0.9 - 0.34 * noise(np.column_stack([around(u), w * 0.7]), 2.8, 6, 4) - 0.03 * noise(np.column_stack([around(u), w]), 18, 3), noise(np.column_stack([around(u), w * 2]), 2.6, 19, 2) - 0.56 - 0.3 * (1 - ramp(w, 0.5, 0.85))) * 0.6
    q = cloth("alb", av, af, au, aw, eaten, tris=2300, wrinkle=0.004, seed=4)
    q.fill(IVORY, 0.92, 0, 0.35, 0.45, 13).tint("6d6353", ramp(noise(q.v, 5, 3, 3), 0, 0.4) * 0.6)
    q.times(1 + 0.3 * np.clip(q.curve(16), -1, 0.7))
    scorched(q, 0.95 * q.w - 0.12, 3, eaten(q.u, q.w))
    q.skin = lambda x: alb.skin(rig, x)
    q.soft = True
    parts.append(q.wash(1.15, 0.6, 0.2, 0.6))

    # Tunic over the chest, with sleeves that end in cinders.
    hp = whole
    loose = spread(v, hp.e, 50)
    loose = loose + normals(loose, f) * 0.022
    field = np.min([v[:, 2] - 1.45, 2.08 - v[:, 2] + 0.25 * np.maximum(v[:, 1], 0), np.where(v[:, 2] < 1.8, 0.33 - reach, 0.42 - reach), 0.5 * (v[:, 1] + 0.16 + np.maximum(2.05 - v[:, 2], 0) * 1.1)], 0)
    top = shell("tunic", loose, f, field, 0.004, 1800, lambda x: 0.006 * noise(x, (9, 9, 4), 5, 2) + 0.003 * noise(x, 24, 7), skin=skin_, reach=0.035)
    top.fill("5b4a34", 0.8, 0, 0.4, 0.4, 12).tint("35291d", ramp(noise(top.v, 5, 3, 3), 0, 0.4) * 0.7)
    dia = np.abs(np.sin((top.v[:, 0] * 1.0 + top.v[:, 2]) * 28)) * np.abs(np.sin((top.v[:, 0] - top.v[:, 2]) * 28))
    top.tint(OLDGOLD, ramp(-dia, -0.1, -0.03) * 0.55)
    parts.append(top.wash(1.15, 0.6, 0))
    for s, k in (("l", 1), ("r", -1)):
        m = A([k, 1, 1])
        sh, el, wr = J["shoulder"] * m, J["elbow"] * m, J["wrist"] * m
        gv, gf, gu, gw = sleeve([sh * 0.85 + el * 0.15, el * 0.9 + sh * 0.1, el * 0.5 + wr * 0.5, el * 0.12 + wr * 0.88], 0.125, 0.185, drop=0.3)
        torn = lambda u, w, k=k: (w - 0.88 - 0.36 * noise(np.column_stack([around(u), w + 9 * k]), 2.6, 4, 4)) * 0.6
        sl = cloth("sleeve_" + s, gv, gf, gu, gw, torn, tris=560, wrinkle=0.004, seed=k + 3)
        sl.fill(IVORY, 0.92, 0, 0.35, 0.45, 13).times(1 + 0.3 * np.clip(sl.curve(12), -1, 0.7))
        scorched(sl, 0.9 * sl.w - 0.05, 5 + k, torn(sl.u, sl.w))
        sl.skin = lambda x, s=s: rig.skin(x, dict([(f"clavicle_{s}", 0.03), (f"arm_{s}", 0.03), (f"fore_{s}", 0.0)]), k=0.04)
        parts.append(sl.wash(1.15, 0.6, 0))

    # Stole, one band down each side.
    for i, k in enumerate((-1, 1)):
        def band(u, w, k=k):
            x = (0.1 + 0.09 * w) * k + (u - 0.5) * (0.105 + 0.035 * w)
            z = 2.02 - 1.42 * w
            y = -0.255 - 0.21 * ramp(w, 0.0, 0.25) * 0.35 - 0.2 * w - 0.012 * np.sin(w * 8 + k) + 0.5 * np.clip(np.abs(x) - 0.1, 0, 1) ** 1.5
            return np.stack([x, y, z], -1)

        bv, bf, bu, bw = sheet(band, 10, 44)
        cutb = lambda u, w, k=k: (w - (0.96 if k > 0 else 0.72) - 0.16 * noise(np.stack([u * 2.4, w + k, 0 * u], -1), 1.7, 5, 4)) * 0.6
        b = cloth("stole", bv, bf, bu, bw, cutb, tris=300, wrinkle=0.002, seed=7 + i)
        b.fill("3d1512", 0.85, 0, 0.4, 0.4, 13)
        e_ = np.minimum(b.u, 1 - b.u)
        signs = np.zeros(len(b.v))
        for c0 in (0.3, 0.52, 0.76):
            signs = np.maximum(signs, flames_of((b.u - 0.5) * 2.5, (c0 - b.w) * 1.42 / 0.13 * 2.5))
        b.fill(OLDGOLD, 0.5, 0.45, 0.6, 0.4, 9, mask=np.clip(ramp(-np.abs(e_ - 0.09), -0.05, -0.03) + signs, 0, 1) * ramp(noise(b.v, 10, 3, 3), -0.45, -0.15))
        scorched(b, 0.75 * b.w - 0.1 + (0.15 if k < 0 else 0), 8 + i, cutb(b.u, b.w))
        b.skin = lambda x: stole.skin(rig, x, 0.1)
        b.soft = True
        parts.append(b.wash(1.15, 0.65, 0))

    # Cope: the great cloak, its gold border still whole at the shoulders.
    solid2 = [reduced(*capped(*clip(loose, f, np.minimum(v[:, 2] - 0.2, 2.2 - v[:, 2]))[:2]), 6000)]

    def mantle(u, w):
        a = np.radians(50 + 260 * u)
        r0 = (0.17 + 0.27 * ramp(w, 0, 0.16) + 0.34 * w) * (1 + 0.1 * ramp(w, 0.15, 0.6) * np.cos(u * 2 * np.pi * 9 + np.sin(u * 11)))
        z = 2.13 - 0.12 * ramp(w, 0, 0.16) - 2.0 * w
        return np.stack([r0 * np.sin(a) * 1.12, 0.04 - r0 * np.cos(a) * 0.92, z], -1)

    cv, cf, cu, cw = sheet(mantle, 96, 46)
    cv = drape(cv, cf, np.where(cw < 0.045, 1.0, 0.0), solid2, frames_=40, stiff=6, gap=0.022)

    def burnt(u, w):
        q_ = np.stack([u * 8, w * 1.4, 0 * u], -1)
        side = 0.3 * ramp(u, 0.55, 0.9)
        return np.maximum(w - 0.93 + side * 0.9 - 0.4 * noise(q_, 1.25, 4, 4) - 0.03 * noise(q_, 8, 3), noise(np.stack([u * 7, w * 4.5, 0 * u + 3], -1), 1.35, 8, 2) - 0.5 - 0.35 * (1 - ramp(w + side, 0.4, 0.85))) * 0.6

    c_ = cloth("cope", cv, cf, cu, cw, burnt, tris=3000, wrinkle=0.004, seed=3)
    flat_ = c_.v * [1, 1, 0] - [0, 0.04, 0]
    if np.einsum("ij,ij->i", c_.n, norm(flat_)).mean() < 0:
        c_.f = [x[::-1] for x in c_.f]
        c_.low = (c_.low[0], [x[::-1] for x in c_.low[1]], None)
        c_._n = None
    c_.fill("857a66", 0.85, 0, 0.35, 0.4, 13).tint("574c3e", ramp(noise(c_.v, 3.4, 5, 3), 0, 0.4) * 0.7)
    # Rows of the sign, woven in.
    gx, gy = c_.u * 15, c_.w * 9
    gx = gx + 0.5 * (np.floor(gy) % 2)
    c_.fill(OLDGOLD, 0.5, 0.4, 0.5, 0.35, 9, mask=flames_of((gx % 1 - 0.5) * 2.6, -(gy % 1 - 0.5) * 2.6) * 0.6 * ramp(noise(c_.v, 6, 13, 3), -0.35, 0.05))
    e_ = np.minimum(c_.u, 1 - c_.u)
    border = ramp(-e_, -0.052, -0.048)
    c_.fill("4a1a14", 0.8, 0, 0.4, 0.4, 13, mask=border)
    c_.fill(OLDGOLD, 0.45, 0.55, 0.6, 0.35, 9, mask=np.clip(ramp(-np.abs(e_ - 0.045), -0.006, -0.003) + ramp(-e_, -0.008, -0.005) + border * flames_of((e_ - 0.026) / 0.021 * 1.1, -((c_.w * 17) % 1 - 0.5) * 2.4), 0, 1) * 0.95)
    c_.times(1 + 0.32 * np.clip(c_.curve(20), -1, 0.7))
    scorched(c_, 0.88 * c_.w + 0.3 * ramp(c_.u, 0.55, 0.95) - 0.22, 7, burnt(c_.u, c_.w))
    c_.skin = lambda x: cope.skin(rig, x, 0.12)
    c_.soft = True
    parts.append(c_.wash(1.18, 0.58, 0.2, 0.7))
    # Standing collar and the clasp that holds it shut.
    rows = []
    for t in np.linspace(0, 1, 6):
        rows.append([(math.sin(a) * (0.185 + 0.05 * t) * 1.1, -0.0 - math.cos(a) * (0.17 + 0.05 * t) - 0.03, 2.05 + 0.055 * math.cos(a + math.pi) + t * (0.12 + 0.05 * math.cos(a + math.pi))) for a in np.linspace(0.75, 2 * np.pi - 0.75, 28)])
    col = crisp("collar", *solidified(*loft(rows, closed=False), 0.016), divide=0.014, reach=0.02)
    col.sharp = None
    cz = col.v[:, 2]
    col.push(0.004 * noise(col.v, 14, 3, 2)).fill("4a1a14", 0.8, 0, 0.4, 0.4, 13)
    ca = np.arctan2(col.v[:, 0], -(col.v[:, 1] + 0.03))
    level = (cz - 2.05 - 0.055 * np.cos(ca + np.pi)) / (0.12 + 0.05 * np.cos(ca + np.pi))
    col.fill(OLDGOLD, 0.45, 0.55, 0.6, 0.35, 9, mask=np.clip(ramp(-np.abs(level - 0.88), -0.1, -0.06) + ramp(-np.abs(level - 0.12), -0.1, -0.06) + flames_of(((ca * 3.2) % 1 - 0.5) * 2.3, (level - 0.5) * 2.6), 0, 1) * 0.9)
    scorched(col, 0.35 * ramp(col.v[:, 0], 0, 0.2) + 0.1, 3)
    col.skin = lambda x: rig.skin(x, dict(chest=0.1, neck=0.0), k=0.08)
    parts.append(col.wash(1.15, 0.6, 0))
    clasp = lathe("clasp", [(0.0, 0.026), (0.03, 0.024), (0.036, 0.016), (0.05, 0.02), (0.062, 0.024), (0.072, 0.018), (0.078, 0.0), (0.05, -0.012), (0.0, -0.012)][::-1], (0, -0.285, 1.93), n=18, way=(0, -1, 0.25), fine=0.007)
    cq = clasp.v - [0, -0.285, 1.93]
    clasp.push(0.006 * flames_of(cq[:, 0] / 0.036 * 0.9, cq[:, 2] / 0.036 * 0.9) * (np.hypot(cq[:, 0], cq[:, 2]) < 0.034))
    metal = lambda p_, sd, dirt=0.05: p_.fill("a07c3c", 0.36, 0.9, 0.8, 0.12, 7).fill("33261a", 0.75, 0.3, 0.3, 0.35, 9, mask=ramp(noise(p_.v, 12, sd, 3) - 0.35 * p_.curve(7), dirt, dirt + 0.28))
    metal(clasp, 3)
    clasp.skin = "chest"
    parts.append(clasp.wash(1.2, 0.6, 0))
    across_ = [rope("rope", [(-0.2, -0.2, 1.97), (-0.1, -0.275, 1.935), (0, -0.29, 1.925), (0.1, -0.275, 1.935), (0.2, -0.2, 1.97)], 0.013, seed=3, color="6d5427")]
    across_[0].skin = "chest"
    parts += across_

    # Mitre: two stiff leaves, one of them half gone.
    hc = J["head"] + A([0, -0.044, 0.078]) * S
    lean = turn(-3, 4, 0)

    def leaf_(u, w):
        a = u * 2 * np.pi
        peak = np.abs(np.cos(a)) ** 1.5
        high = 0.1 + 0.36 * peak
        r_ = 0.137 * (1 + 0.16 * np.sin(np.pi * np.clip(w * 0.85 + 0.1, 0, 1)) * peak)
        pt = np.stack([np.sin(a) * r_ * (1 - 0.55 * w**2.2 * peak), -np.cos(a) * r_ * 1.3 * (1 - 0.3 * w), w * high], -1)
        return pt @ lean.T + hc

    mv, mf, mu, mw = sheet(leaf_, 72, 24, wrap=True)
    gone = lambda u, w: (w - 0.99 + 0.9 * np.exp(-(((u - 0.92) % 1.0) - 0.0) ** 2 / 0.012) * 0.0 + 0.62 * np.exp(-(((u + 0.41) % 1 - 0.5) / 0.085) ** 2) - 0.2 * noise(np.column_stack([around(u), w]), 3.4, 4, 4) * ramp(w, 0.2, 0.5)) * 0.5
    mt = cloth("mitre", mv, mf, mu, mw, gone, tris=900, wrinkle=0.0015, seed=5)
    mt.fill("958a74", 0.75, 0, 0.45, 0.35, 12).tint("6a5e4b", ramp(noise(mt.v, 7, 5, 3), 0, 0.4) * 0.6)
    ma = mt.u * 2 * np.pi
    hgt = mt.w * (0.1 + 0.36 * np.abs(np.cos(ma)) ** 1.5)
    side_ = np.abs(np.sin(ma)) * 0.137
    front = np.cos(ma) > 0.3
    trim_ = np.clip(ramp(-np.abs(hgt - 0.035), -0.026, -0.022) + ramp(-side_, -0.026, -0.022) * (np.abs(np.cos(ma)) > 0.5) + ramp(mt.w, 0.9, 0.93), 0, 1)
    mt.fill(OLDGOLD, 0.45, 0.55, 0.6, 0.3, 9, mask=trim_)
    mt.fill("4a1a14", 0.7, 0, 0.4, 0.3, 9, mask=trim_ * np.maximum(ramp(-np.abs(hgt - 0.035), -0.014, -0.011), ramp(-side_, -0.014, -0.011) * (hgt > 0.06)) * (mt.w < 0.88))
    signs = flames_of(np.sin(ma) * 0.137 / 0.034 * 1.0, (hgt - 0.17) / 0.04) * (np.abs(np.cos(ma)) > 0.5)
    mt.fill(OLDGOLD, 0.4, 0.7, 0.7, 0.2, 7, mask=signs)
    scorched(mt, 1.15 * ramp(gone(mt.u, mt.w), -0.3, 0.0) - 0.1, 3, gone(mt.u, mt.w))
    mt.skin = "head"
    mt.detail = 1.3
    mt.soft = True
    parts.append(mt.wash(1.18, 0.6, 0))

    # Votive candles have melted into his shoulders and still burn.
    wax, fire_ = [], []
    rng = np.random.default_rng(9)
    from mathutils.bvhtree import BVHTree

    under = BVHTree.FromPolygons([tuple(x) for x in cv], [tuple(x) for x in cf])
    for i, (x, y, h_, r_) in enumerate(((0.17, 0.03, 0.17, 0.026), (0.235, 0.0, 0.11, 0.03), (0.21, 0.09, 0.22, 0.024), (0.29, 0.05, 0.08, 0.027), (0.15, 0.12, 0.12, 0.025), (0.28, 0.12, 0.13, 0.022), (-0.18, 0.05, 0.13, 0.028), (-0.24, 0.02, 0.2, 0.025), (-0.22, 0.11, 0.09, 0.03), (-0.3, 0.07, 0.12, 0.023))):
        hit = under.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, -1)))
        if not hit[0] or hit[0].z < 1.85:
            continue
        z = hit[0].z
        root = A([x, y, z - 0.01])
        tip_ = root + [rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012), h_]
        c = Clay(root - [0.1, 0.1, 0.09], tip_ + [0.1, 0.1, 0.05], 0.0042)
        c.limb([root, tip_], [r_ * 1.12, r_ * 0.94], k=0.004)
        c.ball(root, (r_ * 2.1, r_ * 2.0, r_ * 0.75), k=0.03)
        for j in range(6):
            a = rng.uniform(0, 6.28)
            d_ = A([math.sin(a), math.cos(a), 0])
            end = root * (1 - 0.0) + d_ * r_ * rng.uniform(1.05, 1.9) + [0, 0, rng.uniform(-0.05, h_ * 0.45)]
            c.limb([tip_ + d_ * r_ * 0.86 - [0, 0, 0.004], (tip_ + end) / 2 + d_ * r_ * 0.35, end], [0.0055, 0.0065, 0.0095], k=0.008)
        c.ball(tip_ + [0, 0, 0.006], (r_ * 0.62, r_ * 0.62, 0.012), k=0.006, op="cut")
        w_ = Part("wax", *c.mesh(1), 190)
        up_ = (w_.v[:, 2] - root[2]) / h_
        w_.fill("b9a47c", 0.42, 0, 0.3, 0.1, 5, 0.8).tint("6b5a43", ramp(-up_, -0.25, 0.25) * 0.75).tint("e8b468", ramp(up_, 0.72, 1.0) * 0.85)
        w_.shine("8a4312", ramp(up_, 0.75, 1.03) * 0.5)
        wax.append(w_)
        fl = cord("flame", [tip_ + [0, 0, 0.002], tip_ + [0, 0, 0.014], tip_ + [0.002, 0, 0.034], tip_ + [0.004, 0.0, 0.062]], [0.003, 0.0095, 0.0068, 0.0006], hi=10, lo=5, step=0.004, lostep=0.016)
        fl.fill("ffd080", 0.5).shine("ffc060", np.ones(1)).tint("ff9030", ramp(fl.along, 0.6, 1.0))
        fire_.append(fl)
    for nm, x in (("candles", wax), ("flames", fire_)):
        g_ = merge(nm, x, reach=0.01)
        g_.skin = lambda x: rig.skin(x, dict(chest=0.1, clavicle_l=0.02, clavicle_r=0.02), k=0.08)
        g_.soft = True
        parts.append(g_)

    # Crozier: blackened staff, gilt knots, and a coal caged in the crook.
    at = lambda a, b=0.0, c=0.0: grip + axis * a + edge_ * b + sd * c
    staff = cord("staff", [at(-1.2), at(-0.5, 0.004), at(0.2, -0.004), at(0.86)], [0.021, 0.024, 0.024, 0.022], hi=20, lo=7, step=0.012, lostep=0.35, rough=0.1, ridges=4, twist=3, seed=2)
    staff.fill("33261f", 0.7, 0, 0.6, 0.4, 9).tint("5a4636", ramp(noise(staff.v, 11, 3, 2), 0.1, 0.4) * 0.5).times(1 - 0.4 * staff.crease)
    cr = [staff]
    ts = np.linspace(0, 1, 34)
    path = [at(0.86), at(0.98)]
    centre = (1.1, 0.17)
    for t in ts:
        a = t * 10.2
        rr = 0.17 * (1 - t) ** 0.8 + 0.048 * t
        path.append(at(centre[0] + rr * math.sin(a) * 1.08, centre[1] * (1 - 0.25 * t) - rr * math.cos(a)))
    centre = (centre[0], centre[1] * 0.75)
    rad = np.concatenate([[0.024, 0.026], 0.027 - 0.013 * ts])
    crook = cord("crook", path, rad, hi=18, lo=7, step=0.009, lostep=0.05, rough=0.0, flat=1.0, seed=4)
    crook.push(0.003 * np.sin(crook.along * 150) * (crook.along > 0.12))
    cr.append(metal(crook, 5))
    for a_, sz in ((-1.2, 0.9), (-0.32, 0.85), (0.34, 0.85), (0.86, 1.3)):
        kn = lathe("knot", [(0.022, -0.05), (0.03, -0.045), (0.026, -0.03), (0.042, -0.012), (0.046, 0.0), (0.042, 0.012), (0.026, 0.03), (0.03, 0.045), (0.022, 0.05)], at(a_), n=10, way=axis, fine=0.009)
        kn.v = at(a_) + (kn.v - at(a_)) * sz
        kn.low = (at(a_) + (kn.low[0] - at(a_)) * sz, *kn.low[1:])
        cr.append(metal(kn, 6))
    # Small leaves of metal along the outside of the curve.
    for i in range(6, 25, 3):
        x, nx = path[i], path[i + 1]
        way = norm(np.cross(norm(nx - x), sd))
        mid_ = at(*centre)
        way = way if (x - mid_) @ way > 0 else -way
        cr.append(metal(thorn("crocket", x + way * rad[i] * 0.6, way + norm(nx - x) * 0.5, 0.055, 0.017, bend=tuple(norm(nx - x) * 0.4), lo=4), i))
    c0 = at(*centre)
    c = Clay(c0 - 0.1, c0 + 0.1, 0.0048)
    for i in range(7):
        c.ball(c0 + rng.uniform(-0.018, 0.018, 3), rng.uniform(0.022, 0.034, 3), turn(*rng.uniform(0, 180, 3)), k=0.006)
    coal = Part("coal", *c.mesh(1, 1), 160)
    charred(coal, np.ones(len(coal.v)), 3, 38, 1.0, heat=0.6)
    hot = ramp(-coal.curve(8), 0.0, 0.7)
    coal.tint("ffb050", hot).shine("ff8a28", np.clip(hot + 0.25, 0, 1))
    cr.append(coal)
    cz_ = merge("crozier", cr, skin="hand_r", reach=0.012)
    cz_.soft = True
    parts.append(cz_)
    ringp = lathe("ring", [(0.0115, -0.004), (0.0145, -0.004), (0.0145, 0.004), (0.0115, 0.004)], J["knuckle"] + A([0.0, -0.03, -0.045]), n=8, way=norm(J["knuckle"] - J["wrist"]), fine=0.004, skin="fing_l", reach=0.004)

    G = lambda s, a, b=None: fist(rig, s, a, b)
    st = lambda at_, way, edge=(0, -1, 0.0): {"grip_r": at_, "grip_r@": tuple(norm(way)), "grip_r#": tuple(edge)}
    stance = dict(
        move=(0, 0.02, -0.035), hips=(3, 0, 6), waist=(3, 0, 0), chest=(4, 0, 4), neck=(4, 0, -4), head=(-6, 0, -6),
        arm_l=(-26, 0, -14), fore_l=(-62, 0, -16), hand_l=(-10, 0, 24), foot_l=(0.02, -0.12, 0), foot_r=(-0.03, 0.12, 0),
        **st((-0.1, -0.36, 0.1), (-0.1, -0.12, 1), (0.25, -1, 0)), **G("l", 22, 26), **G("r", 84, 84),
    )

    def idle(t):
        w = 2 * math.pi * t / 3
        pose = {c_: A(x, float) for c_, x in stance.items()}
        add = lambda c_, x: pose.__setitem__(c_, pose.get(c_, 0) + A(x, float))
        add("move", (0.014 * math.sin(w), 0, 0.007 * math.sin(2 * w)))
        add("hips", (0, 1.2 * math.sin(w), 0))
        add("chest", (2.2 * math.sin(2 * w - 0.4), -1.2 * math.sin(w), 2 * math.sin(w)))
        add("neck", (1.5 * math.sin(2 * w - 0.8), 0, 0))
        add("head", (2 * math.sin(2 * w - 1.1), 4 * math.sin(w - 0.7), -5 * math.sin(w - 0.3)))
        add("jaw", (-3 + 4 * max(0, math.sin(4 * w)) * (0.5 + 0.5 * math.sin(w)), 0, 0))
        add("arm_l", (3 * math.sin(2 * w - 0.9), 2 * math.sin(w), 0))
        add("fore_l", (5 * math.sin(2 * w - 1.5), 0, 4 * math.sin(w)))
        add("grip_r", (0, 0, 0.01 * math.sin(2 * w)))
        pose.update({c_: A(x) for c_, x in G("l", 22 + 8 * math.sin(4 * w), 26 + 10 * math.sin(4 * w - 0.6)).items()})
        return pose

    rest = {c_: tuple(x) for c_, x in idle(0).items()}
    attack = keyed(0.9, {
        0.2: dict(move=(-0.03, 0.12, -0.05), hips=(-2, 0, -14), waist=(-3, 0, -6), chest=(-8, 0, -16), head=(0, 0, 28), arm_l=(-66, -14, -6), fore_l=(-30, 0, 0), **st((-0.16, -0.1, 0.62), (-0.1, 0.25, 1), (0.1, -1, 0.2))),
        0.32: dict(move=(-0.03, 0.13, -0.05), hips=(-4, 0, -16), chest=(-12, 0, -18), head=(2, 0, 30), jaw=(12, 0, 0), arm_l=(-72, -12, -4), **st((-0.12, -0.06, 0.76), (-0.05, 0.75, 0.75), (0.1, -0.7, 0.7))),
        0.4: dict(**st((0.0, -0.4, 0.7), (0.0, -0.35, 1), (0.05, -1, -0.35))),
        0.45: dict(move=(0.02, -0.2, -0.13), hips=(12, 0, 10), waist=(9, 0, 4), chest=(16, 0, 12), neck=(-2, 0, 0), head=(-18, 0, -18), jaw=(6, 0, 0), arm_l=(20, -28, 0), fore_l=(-44, 0, 0), foot_l=(0.03, -0.4, 0), **st((0.08, -0.56, 0.42), (0.02, -0.95, 0.42), (0.05, -0.4, -1))),
        0.55: dict(move=(0.02, -0.22, -0.16), hips=(14, 0, 14), waist=(10, 0, 6), chest=(20, 0, 16), head=(-20, 0, -22), arm_l=(24, -30, 0), foot_l=(0.03, -0.4, 0), **st((0.1, -0.56, 0.2), (0.08, -1.0, -0.02), (0.05, -0.05, -1))),
        0.72: dict(move=(0, -0.06, -0.05), hips=(6, 0, 6), chest=(8, 0, 4), head=(-10, 0, -8), foot_l=(0.02, -0.2, 0.04), **st((-0.04, -0.46, 0.2), (-0.05, -0.5, 0.8), (0.15, -0.9, -0.5))),
    }, rest)
    boom = dict(foot_l=(0.05, -0.3, 0), foot_r=(-0.08, 0.2, 0))
    special = keyed(1.2, {
        0.3: dict(move=(0, 0.06, -0.09), hips=(6, 0, -6), waist=(4, 0, 0), chest=(8, 0, -8), neck=(8, 0, 0), head=(12, 0, 6), arm_l=(-50, -6, -30), fore_l=(-96, 0, -20), **G("l", 60, 60), **st((-0.05, -0.38, 0.22), (0, -0.1, 1), (0.25, -1, 0))),
        0.5: dict(move=(0, 0.05, 0.05), hips=(-5, 0, -4), waist=(-7, 0, 0), chest=(-16, 0, -4), neck=(-8, 0, 0), head=(-16, 0, 4), jaw=(18, 0, 0), arm_l=(-110, -34, 0), fore_l=(-50, 0, 0), foot_l=(0.03, -0.16, 0.08), **G("l", 8, 10), **st((-0.1, -0.3, 0.7), (0, 0.05, 1), (0.25, -1, 0))),
        0.61: dict(move=(0, 0.04, 0.05), chest=(-18, 0, -4), head=(-18, 0, 4), jaw=(20, 0, 0), arm_l=(-120, -40, 0), **st((-0.1, -0.3, 0.76), (0, 0.08, 1), (0.25, -1, 0))),
        0.7: dict(move=(0, -0.1, -0.22), hips=(14, 0, 4), waist=(8, 0, 0), chest=(14, 0, 6), neck=(-6, 0, 0), head=(-22, 0, -4), jaw=(26, 0, 0), arm_l=(-6, -84, -50), fore_l=(-10, 0, -10), hand_l=(0, 0, 0), **G("l", -14, -6), **st((-0.06, -0.5, 0.12), (0, 0.55, 0.83), (0.25, -0.8, 0.5)), **boom),
        0.8: dict(move=(0, -0.1, -0.24), chest=(16, 0, 8), head=(-24, 4, -6), jaw=(22, 0, 0), arm_l=(-6, -80, -44), fore_l=(-14, 0, -12), hand_l=(0, 0, 0), **boom),
        0.93: dict(move=(0, -0.09, -0.2), hips=(12, 0, 4), chest=(13, 0, 5), head=(-20, -3, -4), jaw=(10, 0, 0), arm_l=(-14, -66, -36), fore_l=(-30, 0, -10), **st((-0.06, -0.48, 0.1), (0, 0.48, 0.87), (0.25, -0.85, 0.45)), **boom),
        1.07: dict(move=(0, -0.02, -0.07), hips=(5, 0, 6), foot_l=(0.03, -0.18, 0.04), foot_r=(-0.05, 0.16, 0)),
    }, rest)
    hurt = keyed(0.45, {
        0.1: dict(move=(0.03, 0.12, -0.04), hips=(-6, 0, 12), waist=(-5, 0, 4), chest=(-14, 0, 14), neck=(-6, 0, 0), head=(-14, 12, 4), jaw=(16, 0, 0), arm_l=(-56, -26, 0), fore_l=(-84, 0, -10), foot_r=(-0.03, 0.24, 0), **G("l", 50, 40)),
        0.23: dict(move=(0.02, 0.08, -0.08), hips=(8, 0, 8), chest=(12, 0, 8), head=(4, 0, -2), foot_r=(-0.03, 0.24, 0)),
    }, rest)
    dodge = keyed(0.5, {
        0.08: dict(move=(0.03, 0.0, -0.1), hips=(6, -4, 4)),
        0.23: dict(move=(-0.3, 0.14, -0.04), hips=(0, -9, 20), waist=(0, -5, 4), chest=(0, -6, 14), head=(-4, 12, -26), arm_l=(-60, -24, 0), foot_l=(-0.2, 0.02, 0.1), foot_r=(-0.34, 0.18, 0.0)),
        0.34: dict(move=(-0.32, 0.12, -0.1), hips=(7, 3, 12), chest=(9, 0, 8), head=(-6, 0, -12), foot_l=(-0.24, -0.02, 0), foot_r=(-0.34, 0.18, 0)),
    }, rest)
    fall = crumple(rest, 1.42, J["hip"][2], extra={0.24: dict(jaw=(24, 0, 0))}, last={**G("r", 40, 30), **G("l", 24, 24), "jaw": (6, 0, 0), "arm_r": (-160, 48, 0), "hand_r": (0, 0, -80)})
    clips = dict(idle=idle, attack=attack, special=special, hurt=hurt, dodge=dodge, fall=fall)
    complete(name, rig, parts, clips, 2.95, size=1536, width=2.9, closeups=[((0, -0.15, 2.3), 28, 3.0), ((0, 0, 1.75), 25, 6.2), ((0, 0.0, 1.6), 200, 7.4)])


build(4, {4: acolyte, 0: ghoul, 1: hound, 5: bishop})
