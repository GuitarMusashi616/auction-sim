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

    # A face shrunk onto the skull: hollow sockets, no nose, lips burned away
    # from the teeth, and a jaw that has dropped too far.
    sv, sf = divided(*skull, 1)
    big = J["head"]
    grow_ = lambda q: (q - big) * 1.1 + big
    sv = grow_(sv)
    bits = sorted(islands(sv, sf), key=len)
    of = lambda i: keep(sv, sf, np.isin(np.arange(len(sv)), i))
    up_ = norm(J["crown"] - J["head"])
    rel = lambda i: (sv[i].mean(0) - J["head"]) @ up_
    bone_a, bone_b = sorted(bits[-2:], key=rel)
    print("skull", [(len(i), round(float(rel(i)), 3)) for i in bits[-6:]], len(bits))
    line_ = np.mean([rel(i) for i in bits[:-2] if len(i) > 200])
    hinge = grow_(A([0, -0.13, 1.35]))
    fallen = lambda q: (q - hinge) @ turn(22).T * [1.0, 1.06, 1.12] + hinge + [0, -0.004, -0.012]
    for nm, ids, bone, tri in (("face", bone_b, "head", 2300), ("chin", bone_a, "jaw", 900)):
        hv, hf = of(ids)
        if nm == "chin":
            hv = fallen(hv)
        c = Clay(hv.min(0) - 0.05, hv.max(0) + 0.05, 0.0036)
        level_set(c, *capped(hv, hf), k=0.004, grow=0.0042)
        for k in (1, -1):
            if nm == "face":
                e_ = grow_(A([0.034 * k, -0.222, 1.38]))
                c.limb([e_ + [0.02 * k, 0.012, 0.022], e_ + [0.002 * k, -0.008, 0.021], e_ + [-0.018 * k, -0.01, 0.012]], [0.008, 0.0085, 0.006], k=0.016)
                c.limb([e_ + [0.019 * k, 0.01, -0.017], e_ + [0.0, -0.007, -0.02], e_ + [-0.014 * k, -0.004, -0.012]], [0.006, 0.0055, 0.004], k=0.012)
                c.ball(e_ + [0.025 * k, 0.055, 0.01], (0.02, 0.05, 0.034), k=0.03)
                # What is left of an ear.
                c.ball(e_ + [0.042 * k, 0.105, -0.018], (0.008, 0.014, 0.02), k=0.012)
        h = Part(nm, *c.mesh(1, 1), tri, skin=bone, reach=0.01)
        h.detail = 1.7
        wrinkle_ = noise(h.v, (16, 16, 60), 3, 3)
        h.push(0.0014 * wrinkle_ + 0.0016 * noise(h.v, 30, 8, 2))
        ashen(h, 8)
        raw = ramp(noise(h.v, 9, 16, 3), 0.16, 0.24)
        h.push(-0.0022 * raw)
        h.tint("8f7b5e", raw).tint("33211c", ramp(-np.abs(raw - 0.5), -0.4, -0.1) * 0.8)
        if nm == "face":
            for k in (1, -1):
                h.tint("1a1110", spot(h.v, grow_(A([0.034 * k, -0.225, 1.379])), 0.021))
            h.tint("0e0a09", spot(h.v, grow_(A([0, -0.245, 1.348])), 0.012))
            lips = spot(h.v * [0.7, 1, 1], grow_(A([0, -0.24, 1.325])), 0.02)
        else:
            lips = ramp(h.v[:, 2] - h.v[:, 2].min(), 0.03, 0.05) * ramp(-h.v[:, 1], 0.2, 0.24)
        h.tint("4a2620", lips * 0.7)
        h.fill("bdb6ad", 0.95, 0, 0.2, 0.5, 14, mask=ramp(h.n[:, 2] + 0.4 * noise(h.v, 14, 9, 3), 0.55, 1.0) * 0.8)
        parts.append(h.wash(1.2, 0.6, 0))
    for upper_, bone in ((True, "head"), (False, "jaw")):
        ids = np.concatenate([i for i in bits[:-2] if len(i) > 60 and (rel(i) > line_) == upper_])
        tv, tf = of(ids)
        tv = tv if upper_ else fallen(tv)
        t_ = Part("teeth", tv, tf, 420, skin=bone, reach=0.006)
        t_.fill("a08c66", 0.4, 0, 0.5, 0.1, 6).tint("4a3524", ramp(noise(t_.v, 40, 3, 2), 0, 0.4) * 0.8)
        t_.detail = 1.3
        parts.append(t_)
    wisps = []
    rng = np.random.default_rng(6)
    for i in range(13):
        a = rng.uniform(1.2, 5.1)
        root = grow_(J["head"] + up_ * 0.105 + A([0.066 * math.sin(a), 0.02 - 0.075 * math.cos(a), 0]))
        out_ = norm([math.sin(a), -math.cos(a), 0])
        l = rng.uniform(0.09, 0.2)
        q = cord("wisp", [root, root + out_ * 0.022 + [0, 0, -l * 0.3], root + out_ * 0.026 + [0, 0.01, -l]], [0.005, 0.0045, 0.0007], hi=8, lo=3, step=0.01, lostep=0.07, rough=0.2, flat=0.5, seed=i, skin="head")
        wisps.append(q.fill("6f6963", 0.8, 0, 0.5, 0.3, 14))
    parts.append(merge("wisps", wisps, skin="head"))
    eyes = []
    for k in (1, -1):
        at = grow_(A([0.034 * k, -0.213, 1.379]))
        cl = Clay(at - 0.03, at + 0.03, 0.003)
        cl.ball(at, 0.016)
        e = Part("eye", *cl.mesh(1), 70)
        to = norm(e.v - at) @ norm([0, -1, -0.12])
        e.fill("c9c0ae", 0.15, 0, 0, 0, 5, 0.4).tint("8d8a80", ramp(to, 0.7, 0.85)).tint("d9d4c6", ramp(to, 0.9, 0.97))
        eyes.append(e)
    parts.append(merge("eyes", eyes, skin="head"))
    strips = []
    for k in (1, -1):
        for i, (a, b, w_) in enumerate((((0.055, -0.185, 1.335), (0.052, -0.17, 1.27), 0.013), ((0.052, -0.21, 1.33), (0.045, -0.215, 1.255), 0.008), ((0.045, -0.23, 1.325), (0.04, -0.235, 1.25), 0.005))):
            a, b = grow_(A(a) * [k, 1, 1]), grow_(A(b) * [k, 1, 1] - [0, 0, 0.012])
            q = cord("strip", [a, a * 0.5 + b * 0.5 - [0.007 * k, 0, 0], b], [w_, w_ * 0.45, w_], hi=10, lo=4, step=0.006, lostep=0.03, rough=0.3, ridges=4, flat=0.4, seed=i)
            q.fill("5a3f37", 0.55, 0, 0.5, 0.4, 14).times(1 - 0.5 * q.crease)
            t_ = q.along
            q.skin = np.outer(1 - t_, np.eye(len(rig.names))[names_["head"]]) + np.outer(t_, np.eye(len(rig.names))[names_["jaw"]])
            strips.append(q)
    parts.append(merge("strips", strips, reach=0.008))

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


build(4, {0: ghoul, 1: hound})
