"""Monsters of the Cinder Chasm: cinder imp, magma hound, slag guard, Lord of Embers."""

import inspect, os
import numpy as np
import paint
from beasts import *
from kin import *
from motion import Motion, wave, publish
import creatures_1 as pack
from creatures_1 import ax_to

ONLY = os.environ.get("ONLY", "").split()
HEAT = ("f0a13c", "e8640c", "b82804", "3c0701")


def heat(sk, amount):
    """Glow from the amount of fire showing, 0 to 1: red, orange, then yellow."""
    a = np.clip(amount, 0, 1)
    c = np.zeros((len(a), 3))
    for col, lo, hi in ((HEAT[3], 0.02, 0.25), (HEAT[2], 0.2, 0.5), (HEAT[1], 0.45, 0.78), (HEAT[0], 0.8, 1.0)):
        w = step(a, lo, hi)[:, None]
        c = c + (rgb(col) - c) * w
    sk.glow = np.maximum(sk.glow, c)
    sk.tint("1a0906", step(a, 0.05, 0.3), 0.6)
    return sk


def crust(sk, scale, hot, depth=0.01, width=0.2, seed=1, stretch=None, base="332d2c", ash="8d857d", glow=1.0):
    """Cooled rock over fire. Hot, from 0 to 1 at each point, opens the cracks."""
    P = sk.P.copy()
    Q = P if stretch is None else stretch
    warp = np.column_stack([noise(P, scale * 0.9, 2, seed + i) for i in range(3)]) * 0.22 / scale
    one, two, ident = cells(Q + warp, scale, seed)
    gap = two - one
    crack = step(gap, width, width * 0.15)
    fine1, fine2, _ = cells(Q + warp, scale * 2.7, seed + 9)
    hair = step(fine2 - fine1, 0.09, 0.02) * (1 - crack)
    grit = noise(P, scale * 6, 3, seed + 4)
    lumps = noise(P, scale * 1.6, 3, seed + 6)
    sk.push(-depth * crack * (0.45 + 0.55 * hot) + depth * 0.55 * (ident - 0.5) * (1 - crack) - depth * 0.16 * hair + depth * 0.13 * grit + depth * 0.25 * lumps)
    sk.fill(base, 0.86).shade((0.72 + 0.6 * ident + 0.35 * grit + 0.25 * lumps)[:, None])
    c = sk.bend(3)
    sk.tint(ash, np.clip(c, 0, 1) * 0.65 + step(sk.blur(sk.N[:, 2], 4) + 0.6 * lumps, 0.55, 1.1) * 0.6, 0.95)
    sk.tint("0f0b0b", np.maximum(crack, hair * 0.7) * 0.9)
    heat(sk, step(gap, width * 0.95, 0.0) * np.clip(hot, 0, 1) ** 0.7 * glow + hair * step(hot, 0.75, 1) * 0.35)
    # Warm light creeps over the lips of the cracks.
    sk.tint("6e2410", step(gap, width * 2.2, width * 0.8) * hot * 0.55)
    return sk


def column(a, base, top, r, k=0.0, m=False, spin=0.0, op="add"):
    """A worn six-sided basalt pillar."""
    base, top = V(base, float), V(top, float)
    w = (top - base) / np.linalg.norm(top - base)
    L = np.linalg.norm(top - base)
    u = np.cross(w, (0.31, 0.95, 0.05))
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    c, s = np.cos(spin), np.sin(spin)
    u, v = u * c + v * s, v * c - u * s
    bev = r * 0.13

    def fn(x, y, z):
        q = [x - base[0], y - base[1], z - base[2]]
        t, p, o = (q[0] * d[0] + q[1] * d[1] + q[2] * d[2] for d in (w, u, v))
        e1 = np.maximum(np.abs(p), np.maximum(np.abs(p * 0.5 + o * 0.866), np.abs(p * 0.5 - o * 0.866))) - r + bev
        # The top breaks off at a slant.
        e2 = np.maximum(-t, t - L + 0.25 * p - 0.12 * o) + bev
        return np.sqrt(np.maximum(e1, 0) ** 2 + np.maximum(e2, 0) ** 2) + np.minimum(np.maximum(e1, e2), 0) - bev

    return a._solid([base, top], r * 1.3, fn, k, m, op)


def stiff(power=3):
    def rule(P, W, names):
        W = W**power
        return W / np.maximum(W.sum(1), 1e-9)[:, None]

    return rule


# ---------------------------------------------------------------- cinder imp
# Charcoal that got up and ran. Nothing on it but sinew, soot and hands.
IMP = dict(
    pelvis=(0, 0.1, 0.62), spine=(0, 0.1, 0.73), chest=(0, 0.02, 0.89), neck=(0, -0.13, 1.04), head=(0, -0.22, 1.09), top=(0, -0.24, 1.32), jaw=(0, -0.26, 1.06), chin=(0, -0.4, 0.99),
    clav=(0.035, -0.06, 1.0), shoulder=(0.165, -0.04, 1.01), elbow=(0.31, 0.07, 0.82), wrist=(0.38, -0.12, 0.64), knuckle=(0.4, -0.17, 0.555), tip=(0.38, -0.2, 0.42),
    hip=(0.085, 0.1, 0.6), knee=(0.15, -0.09, 0.44), ankle=(0.15, 0.17, 0.25), ball=(0.16, 0.03, 0.035), toe=(0.17, -0.09, 0.025),
)


def imp_bones():
    return biped_bones(IMP, {
        "earL": ("head", (0.08, -0.17, 1.2), (0.22, 0.02, 1.32)), "earR": ("head", (-0.08, -0.17, 1.2), (-0.22, 0.02, 1.32)),
        "tail1": ("pelvis", (0, 0.17, 0.63), (0, 0.33, 0.58)), "tail2": ("tail1", (0, 0.33, 0.58), (0, 0.49, 0.62)), "tail3": ("tail2", (0, 0.49, 0.62), (0, 0.62, 0.74)), "tail4": ("tail3", (0, 0.62, 0.74), (0, 0.68, 0.9)),
    })


def make_imp():
    b = imp_bones()
    j = {k: V(v, float) for k, v in IMP.items()}
    beast = Beast("foe0", b)
    a = Sculpt((-0.52, -0.42, -0.01), (0.52, 0.76, 1.2), 0.0036)
    # Hollow belly, sharp keel, ribs and spine under tight skin.
    a.limb([j["pelvis"] + (0, 0.02, -0.02), j["spine"] + (0, 0.02, 0), j["chest"] + (0, 0.01, 0.02), j["neck"] + (0, 0.03, -0.03)], (0.078, 0.056, 0.1, 0.066), k=0.04)
    a.ball(j["chest"] + (0, -0.02, 0.02), (0.112, 0.105, 0.13), rot=(-24, 0, 0), k=0.04)
    a.ball(j["pelvis"] + (0, 0.02, -0.01), (0.1, 0.075, 0.065), k=0.03)
    a.limb([j["neck"] + (0, 0.04, -0.03), j["head"] + (0, 0.03, 0.03)], (0.062, 0.056), k=0.04)
    for i in range(5):
        z = 0.945 - i * 0.034
        a.line([(0.018, -0.1 + i * 0.006, z - 0.03), (0.075, -0.07, z - 0.012), (0.108, 0.0, z + 0.008), (0.07, 0.085, z + 0.03)], 0.011, -0.009, m=True)
    for i in range(9):
        t = i / 8
        p = V((0, 0.115 + 0.05 * np.sin(t * 2.6), 0.66 + 0.36 * t)) * (1, 1, 1)
        a.ball((0, np.interp(p[2], (0.62, 0.75, 0.9, 1.04), (0.185, 0.165, 0.135, 0.0)), p[2]), (0.017, 0.02, 0.014), k=0.014)
    a.limb([j["clav"] + (0, -0.035, 0), j["shoulder"] + (-0.01, -0.02, 0.03)], (0.017, 0.02), k=0.02, m=True)
    a.ball(j["chest"] + (0.055, -0.09, 0.075), (0.056, 0.028, 0.042), rot=(-10, 0, -20), k=0.014, m=True)
    a.limb([j["neck"] + (0.03, 0.06, -0.02), j["shoulder"] + (-0.02, 0.03, 0.02)], (0.036, 0.034), k=0.03, m=True)
    H, E, W = j["shoulder"], j["elbow"], j["wrist"]
    a.ball(H + (0.008, 0, -0.012), (0.045, 0.048, 0.055), k=0.02, m=True)
    a.limb([H, H * 0.5 + E * 0.5 + (0.004, -0.012, 0), E], (0.03, 0.036, 0.022), k=0.02, m=True)
    a.ball(H * 0.5 + E * 0.5 + (0.006, 0.024, 0), (0.02, 0.02, 0.055), rot=(30, 30, 0), k=0.014, m=True)
    a.limb([E, E * 0.68 + W * 0.32 + (0.01, 0, 0.004), W], (0.024, 0.037, 0.022), k=0.018, m=True)
    a.ball(E + (0.0, 0.022, 0.004), (0.014, 0.02, 0.016), k=0.012, m=True)
    # Hands as long as the forearms.
    _, ends = hand(a, W, j["knuckle"], 0.082, n=3, curl=0.38, k=0.01, thick=0.82)
    T, K, A, B = j["hip"], j["knee"], j["ankle"], j["ball"]
    a.limb([T + (0, 0, 0.01), T * 0.5 + K * 0.5 + (0.014, 0.012, 0.0), K], (0.058, 0.062, 0.031), k=0.03, m=True)
    a.ball(K + (0, -0.014, 0), (0.026, 0.026, 0.03), k=0.014, m=True)
    a.limb([K, K * 0.62 + A * 0.38 + (0, 0.004, 0.018), A], (0.031, 0.038, 0.018), k=0.02, m=True)
    a.ball(A + (0, 0.016, 0.0), (0.016, 0.02, 0.022), k=0.012, m=True)
    a.limb([A, A * 0.5 + B * 0.5, B + (0, 0, 0.012)], (0.02, 0.021, 0.026), k=0.016, m=True)
    toes = []
    for dx, dy in ((-0.048, -0.1), (0.004, -0.125), (0.054, -0.095), (0.0, 0.075)):
        e = B + (dx * 1.15, dy, -0.012)
        a.limb([B + (dx * 0.4, 0, 0.004), B + (dx * 0.85, dy * 0.55, 0.018), e], (0.021, 0.019, 0.013), k=0.01, m=True)
        toes.append((e, V((dx * 0.5, dy, -0.014))))
    a.limb([b["tail1"][1] + (0, -0.05, 0), b["tail2"][1], b["tail3"][1], b["tail4"][1], b["tail4"][2]], (0.036, 0.022, 0.017, 0.015, 0.004), k=0.03)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    P = sk.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    n = noise(P, 6, 3, 2)
    # Fire shows under the ribs, inside the forearms and toward the finger tips.
    hot = np.maximum.reduce([
        sk.near([(0.0, -0.1, 0.92), (0.0, -0.06, 0.8)], 0.17, 0.03) * step(sk.N[:, 1], 0.3, -0.4),
        step(z, j["wrist"][2] + 0.06, j["tip"][2]) * step(x, 0.29, 0.33) * 0.62,
        step(y, 0.4, 0.7), step(z, 0.16, 0.04) * 0.3, sk.near([j["knee"]], 0.09, 0.02, m=True) * 0.5,
    ])
    way = paths(P, b, ["spine", "chest", "neck", "upperL", "upperR", "lowerL", "lowerR", "handL", "handR", "thighL", "thighR", "shinL", "shinR", "ankleL", "ankleR", "tail1", "tail2", "tail3", "tail4"])
    local, _ = along(P, b, ["spine", "chest", "neck", "upperL", "upperR", "lowerL", "lowerR", "handL", "handR", "thighL", "thighR", "shinL", "shinR", "ankleL", "ankleR", "tail1", "tail2", "tail3"])
    sinew = streaks(P, way, 110, 0.12, 3, 11)
    crust(sk, 30, np.clip(hot + 0.25 * n, 0, 1), 0.006, 0.2, 3, local * (1, 1, 0.5), "2b2423", "a39a90")
    sk.push(0.0022 * sinew)
    sk.shade((1 + 0.4 * sinew)[:, None])
    sk.tint("5a2a1c", step(sk.blur(sk.N[:, 2], 8), 0.0, -0.7) * 0.55 * (z > 0.4))
    ash = step(sk.blur(sk.N[:, 2], 3) + 0.7 * noise(P, 22, 3, 8), 0.5, 1.0) * step(z, 0.7, 0.95)
    sk.tint("b8afa5", ash * 0.75, 0.97)
    sk.finish(top=0.18, ground=0.1, span=0.3, edge=0.25)
    beast.part(sk, 6600, base=plain, bones=[n_ for n_ in b if n_[:3] not in ("ear", "jaw") and n_ != "head"], reach=0.02, hide=lambda Q: (Q[:, 1] < -0.24) & (Q[:, 2] > 1.08) & (np.abs(Q[:, 0]) < 0.1))
    claws(beast, ends[:-1] + [ends[-1]], 0.135, ("fingers", "hand"), ("120d0d", "3b2420"), 0.45, glow="d8420c")
    claws(beast, toes + [toes[0]], 0.045, ("toes", "toes"), ("120d0d", "4a3a34"), 0.6)

    # Head: a wedge of burnt bone, brow plates swept into two torn leaves of ash.
    h = Sculpt((-0.34, -0.24, -0.16), (0.34, 0.32, 0.32), 0.0022)
    h.ball((0, 0.02, 0.06), (0.078, 0.11, 0.074), k=0.02)
    h.limb([(0, 0.05, 0.03), (0, 0.11, -0.04)], (0.06, 0.045), k=0.04)
    h.limb([(0, -0.05, 0.03), (0, -0.12, 0.004), (0, -0.165, -0.012)], (0.058, 0.044, 0.03), k=0.03)
    h.ball((0.056, -0.045, 0.02), (0.032, 0.045, 0.018), rot=(0, 0, 24), k=0.018, m=True)
    # Two slits for a nose.
    h.limb([(0.009, -0.196, 0.004), (0.014, -0.182, 0.022)], (0.004, 0.0055), k=0.003, m=True, op="cut")
    for i in range(3):
        h.line([(0.0, -0.13 + i * 0.022, 0.052 + 0.011 * i), (0.03, -0.12 + i * 0.022, 0.04 + 0.01 * i)], 0.006, 0.004, m=True)
    h.limb([(0.008, -0.135, 0.052), (0.044, -0.105, 0.078), (0.092, -0.04, 0.115), (0.115, 0.04, 0.15)], (0.013, 0.02, 0.02, 0.012), k=0.012, m=True)
    h.ball((0.044, -0.105, 0.046), (0.027, 0.03, 0.0155), rot=(0, -26, 26), k=0.01, m=True, op="cut")
    # Mouth, wider than the face has any right to.
    lips = [(0.0, -0.186, -0.036), (0.03, -0.165, -0.034), (0.058, -0.11, -0.022), (0.072, -0.05, -0.002)]
    jaw = Sculpt(h.low, (0.34, 0.32, 0.32), 0.0022)
    jaw.place((0, 0.0, -0.02), (16, 0, 0))
    jaw.limb([(0.058, 0.01, 0.0), (0.05, -0.06, -0.026), (0.022, -0.13, -0.034), (0, -0.142, -0.034)], (0.022, 0.018, 0.014, 0.014), k=0.012, m=True)
    jaw.limb([(0, 0.0, -0.03), (0, -0.09, -0.04)], (0.036, 0.024), k=0.03)
    jaw.box((0, -0.07, -0.004), (0.036, 0.066, 0.022), bevel=0.012, k=0.01, op="cut")
    h.limb([(0, -0.03, -0.032), (0, -0.1, -0.042), (0, -0.17, -0.05)], (0.042, 0.04, 0.024), k=0.008, op="cut")
    h.join(jaw, 0.01)
    ear = V([(0.078, 0.02, 0.09), (0.12, 0.07, 0.135), (0.17, 0.14, 0.17), (0.225, 0.235, 0.215)])
    h.limb(ear, (0.034, 0.045, 0.034, 0.004), k=0.02, m=True, flat=((0.75, -0.62, 0.1), 0.26))
    h.limb(ear + (0.012, -0.011, 0.0), (0.02, 0.033, 0.023, 0.001), k=0.006, m=True, flat=((0.75, -0.62, 0.1), 0.35), op="cut")
    for p, r in (((0.2, 0.15, 0.165), 0.02), ((0.13, 0.12, 0.115), 0.018), ((-0.185, 0.17, 0.215), 0.024), ((-0.215, 0.18, 0.165), 0.018)):
        h.ball(p, r, k=0.004, op="cut")
    hs = h.mesh()
    P = hs.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    ax = (P - (0, 0, -0.02)) @ np.array(turn(16, 0, 0))
    mouth = hs.blur((step(x, 0.05, 0.036) * step(z, -0.018, -0.03) * (ax[:, 2] > -0.03) * (y < -0.02) * step(-y, 0.185, 0.165)).astype(float), 2)
    mouth = mouth * step(np.einsum('ij,ij->i', hs.N, P - np.column_stack([0 * x, y, 0 * x - 0.045])), 0.004, -0.004)
    gum = np.maximum(hs.near(lips, 0.014, 0.006, m=True), 0)
    eye = hs.near([(0.046, -0.118, 0.045)], 0.03, 0.016, m=True)
    rim = step(np.linalg.norm(P * (1, 1, 1) - (0, 0.05, 0.1), axis=1), 0.13, 0.26)
    crust(hs, 42, np.clip(0.9 * mouth + 0.55 * step(rim + 0.2 * noise(P, 30, 2), 0.6, 1.1) + 0.6 * eye, 0, 1), 0.0035, 0.18, 6, None, "2d2625", "a89f95")
    hs.tint("4a1a10", mouth * 0.8, 0.4).tint("150c0b", eye * 0.8)
    heat(hs, mouth * step(y, -0.15, -0.04) * 0.85)
    hs.tint("b8afa5", step(hs.blur(hs.N[:, 2], 3) + 0.6 * noise(P, 30, 3, 8), 0.55, 1.0) * 0.6 * (1 - mouth))
    hs.finish(top=0.18, ground=0, edge=0.35, light="b0a69c")
    S = 1.22
    at, M = V((0, -0.235, 1.125)), np.array(turn(4, 0, 0))
    out = lambda q: np.asarray(q, float) @ M.T * S + at
    hs.P = out(hs.P)
    hs.h *= S
    hs.normals()

    def rule(Q, W_, names):
        q = (Q - at) / S @ M
        W_ = np.zeros_like(W_)
        cut = -0.042 + 0.3 * np.minimum(q[:, 1] + 0.05, 0) * -0.3
        W_[:, names.index("jaw")] = step(q[:, 2] - cut, 0.006, -0.006) * step(q[:, 1], 0.02, -0.03)
        for s_, k_ in (("L", 1), ("R", -1)):
            W_[:, names.index("ear" + s_)] = step(q[:, 0] * k_, 0.085, 0.13) * (q[:, 2] > 0.06)
        W_[:, names.index("neck")] = step(q[:, 1], 0.05, 0.11) * (np.abs(q[:, 0]) < 0.07) * (q[:, 2] < 0.06)
        W_[:, names.index("head")] = np.clip(1 - W_.sum(1), 0, 1)
        return W_

    beast.part(hs, 2600, rule=rule, bones=["head"], density=1.5, reach=0.008, soften=1)
    hold = lambda q: ax_to(q, V((0, 0, -0.02)), 16)
    for x_ in (1, -1):
        for i in range(6):
            t = i / 5
            top = spline(lips, 4)[int(1 + t * 9)] * (x_, 1, 1)
            L = (0.024, 0.036, 0.022, 0.028, 0.02, 0.015)[i]
            for jaw_ in (0, 1):
                if jaw_:
                    q = V((0.012 + 0.042 * t, -0.142 + 0.1 * t**1.3, -0.022)) * (x_, 1, 1)
                    path = [hold(q), hold(q + (0, -0.004, L * 0.5)), hold(q + (0, 0.001, L * 0.9))]
                else:
                    path = [top + (0, 0.004, 0.006), top + (0, -0.002, -L * 0.45), top + (0, 0.003, -L * 0.95)]
                Q, F, _ = horn(out(path), (0.0058, 0.0044, 0.0005), 5, 2)
                beast.bits(Q, F, lambda k: k.fill("4a3c34", 0.4).tint("cdbfa8", step(k.P[:, 2], k.P[:, 2].max(), k.P[:, 2].min()) if not jaw_ else step(k.P[:, 2], k.P[:, 2].min(), k.P[:, 2].max())), "jaw" if jaw_ else "head", smooth=1)
        c = V((0.043 * x_, -0.103, 0.045))
        Q, F = ico(c, 0.0165, 2)
        beast.bits(out(Q), F, lambda k, c=c: k.fill("1a0a06", 0.2).light("ffb545", step((k.P - out(c))[:, 1], -0.002, -0.015)), "head", smooth=1)
    return beast.build(1024)


def imp_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    m = Motion(rig, body, imp_bones(), LIMBS, loose={"earL": (380, 20), "earR": (380, 20), "tail1": (240, 18), "tail2": (170, 14), "tail3": (130, 12), "tail4": (90, 10)}, stance={
        "root": k(0, 0, -0.07), "root_r": (4, 0, 0), "spine": (10, 0, 0), "chest": (10, 0, -10), "neck": (-10, 0, 4), "head": (-12, 0, 6), "jaw": (-6, 0, 0),
        "upperL": (-40, -10, 0), "lowerL": (-46, 0, -10), "handL": (-14, 0, 0), "upperR": (4, 24, 0), "lowerR": (-62, 0, 0), "handR": (-18, 0, 0),
        "footL": k(0.04, -0.13, 0), "footR": k(-0.04, 0.09, 0),
    })
    clutch = lambda seed: (lambda t: V((0, 16 * np.sin(2 * np.pi * (3 * t / 3 + seed)), 0)))
    m.clip("idle", {
        "root": lambda t: k(0.022, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.018) * np.sin(8 * np.pi * t / 3),
        "root_r": wave((0, 2, 4), 1, 0.1), "chest": wave((3, 0, 0), 4, 0.1), "s:chest": wave((0.025, 0, 0.03), 4),
        "head": lambda t: V((3 * np.sin(8 * np.pi * t / 3 + 1), 12 * np.sin(2 * np.pi * t / 3), 10 * np.sin(4 * np.pi * t / 3))), "jaw": wave((5, 0, 0), 4, 0.3),
        "upperL": wave((6, 0, 4), 2, 0.1), "upperR": wave((6, 4, 0), 2, 0.5), "lowerL": wave((8, 0, 0), 2, 0.3), "lowerR": wave((8, 0, 0), 2, 0.7), "fingersL": clutch(0), "fingersR": clutch(0.4),
        "tail1": wave((5, 0, 16), 1), "tail2": wave((0, 0, 18), 1, 0.85), "tail3": wave((0, 0, 20), 1, 0.7),
    })
    spring_ = lambda at, y, h: [(at - 0.17, (0, 0, 0)), (at - 0.08, k(0, y * 0.6, h)), (at, k(0, y, 0)), (at + 0.16, k(0, y, 0)), (at + 0.28, k(0, y * 0.4, h * 0.6))]
    # One raking stroke, off the back foot.
    m.clip("attack", {
        "root": [(0.18, k(0, 0.1, -0.1)), (0.34, k(0, -0.12, 0.1)), (0.45, k(0, -0.32, -0.04)), (0.58, k(0, -0.32, -0.08))],
        "root_r": [(0.18, (4, 0, -20)), (0.34, (-4, 0, -14)), (0.45, (12, 0, 20)), (0.58, (10, 0, 26))],
        "spine": [(0.18, (-6, 0, -12)), (0.45, (12, 0, 12))], "chest": [(0.18, (-14, 0, -28)), (0.45, (14, 0, 24)), (0.58, (12, 0, 32))],
        "neck": [(0.45, (-12, 0, -14))], "head": [(0.18, (10, 0, 34)), (0.45, (-10, 0, -20)), (0.6, (-8, 0, -26))], "jaw": [(0.2, (2, 0, 0)), (0.42, (30, 0, 0)), (0.62, (24, 0, 0))],
        "upperR": [(0.18, (-70, 44, 0)), (0.33, (-128, 40, 0)), (0.45, (-92, -6, 0)), (0.54, (-40, -34, 0)), (0.7, (-10, -10, 0))],
        "lowerR": [(0.18, (-24, 0, 0)), (0.33, (-10, 0, 0)), (0.45, (44, 0, 0)), (0.56, (30, 0, 0))], "handR": [(0.33, (-34, 0, 0)), (0.46, (30, 0, 0)), (0.6, (34, 0, 0))],
        "fingersR": [(0.3, (0, 34, 0)), (0.45, (0, 6, 0)), (0.56, (0, -26, 0))],
        "upperL": [(0.18, (-20, 0, 0)), (0.45, (74, -20, 0)), (0.6, (76, -20, 0))],
        "footR": spring_(0.43, -0.42, 0.14), "footL": [(0.3, (0, 0, 0)), (0.36, k(0, -0.04, 0.05)), (0.43, k(0, -0.1, 0)), (0.62, k(0, -0.1, 0)), (0.72, k(0, -0.05, 0.05))],
        "tail1": [(0.18, (-20, 0, 20)), (0.45, (26, 0, -26))],
    })
    # Crits: it leaps and brings all the claws down in a cross.
    m.clip("special", {
        "root": [(0.26, k(0, 0.12, -0.2)), (0.36, k(0, 0.12, -0.21)), (0.56, k(0, -0.16, 0.34)), (0.7, k(0, -0.42, 0.0)), (0.8, k(0, -0.42, -0.14)), (0.98, k(0, -0.18, -0.08))],
        "root_r": [(0.3, (14, 0, 0)), (0.56, (-14, 0, 0)), (0.7, (20, 0, 0)), (0.82, (20, 0, 0))],
        "spine": [(0.3, (16, 0, 0)), (0.56, (-16, 0, 0)), (0.7, (12, 0, 0))], "chest": [(0.3, (16, 0, 10)), (0.56, (-22, 0, 10)), (0.7, (18, 0, 10)), (0.84, (20, 0, 10))],
        "neck": [(0.3, (-20, 0, 0)), (0.56, (8, 0, 0)), (0.7, (-18, 0, 0))], "head": [(0.3, (-14, 0, 0)), (0.56, (16, 0, -6)), (0.7, (-14, 0, -6))], "jaw": [(0.3, (-2, 0, 0)), (0.54, (34, 0, 0)), (0.84, (32, 0, 0))],
        "upperL": [(0.3, (54, -30, 0)), (0.56, (-116, -40, 0)), (0.7, (-46, 24, 10)), (0.8, (-4, 40, 14)), (0.98, (0, 10, 0))],
        "upperR": [(0.3, (30, 14, 0)), (0.56, (-160, 14, 0)), (0.7, (-90, -30, -10)), (0.8, (-48, -48, -14)), (0.98, (-10, -10, 0))],
        "lowerL": [(0.3, (-10, 0, 0)), (0.56, (20, 0, 0)), (0.7, (30, 0, 0))], "lowerR": [(0.3, (-10, 0, 0)), (0.56, (30, 0, 0)), (0.7, (46, 0, 0))],
        "hand*": [(0.56, (-34, 0, 0)), (0.72, (34, 0, 0))], "fingersL": [(0.5, (0, -34, 0)), (0.7, (0, -8, 0)), (0.82, (0, 26, 0))], "fingersR": [(0.5, (0, 34, 0)), (0.7, (0, 8, 0)), (0.82, (0, -26, 0))],
        "footL": [(0.4, (0, 0, 0)), (0.56, k(0, -0.02, 0.36)), (0.69, k(0, -0.36, 0)), (0.9, k(0, -0.36, 0)), (1.02, k(0, -0.16, 0.08)), (1.12, (0, 0, 0))],
        "footR": [(0.42, (0, 0, 0)), (0.56, k(0, 0.04, 0.3)), (0.7, k(0, -0.3, 0)), (0.96, k(0, -0.3, 0)), (1.08, k(0, -0.12, 0.08)), (1.18, (0, 0, 0))],
        "foot*_r": [(0.36, (26, 0, 0)), (0.54, (46, 0, 0)), (0.7, (0, 0, 0))], "toes*": [(0.42, (0, 0, 0)), (0.54, (30, 0, 0)), (0.7, (0, 0, 0))],
        "tail1": [(0.3, (30, 0, 0)), (0.56, (-34, 0, 0)), (0.74, (40, 0, 0))],
    })
    hurt(m, s, 0)
    dodge(m, s, 0.36)
    fall(m, s, 0.62, 0.13, lean=30)
    return m


# ---------------------------------------------------------------- magma hound
# A mastiff of cooled lava. Its hackles are the same six-sided pillars as the cliffs.
HOUND = dict(s=1.16, hunch=0.1)


def make_hound():
    s, hunch = HOUND["s"], HOUND["hunch"]
    b = pack.wolf_bones(s, hunch)
    beast = Beast("foe1", b)
    o = lambda n, *d: b[n][1] + V(d, float) * s
    a = pack.wolf_body(b, s, 0.0046)
    # Barrel chest, slab shoulders, a neck as thick as the skull.
    a.ball(o("chest", 0, -0.12, 0.02), V((0.235, 0.29, 0.26)) * s, rot=(8, 0, 0), k=0.09 * s)
    a.ball(o("armL", 0.0, 0.02, 0.1), V((0.1, 0.15, 0.18)) * s, rot=(-20, 0, 0), k=0.05 * s, m=True)
    a.limb([o("chest", 0, -0.2, 0.03), o("neck2", 0, 0, -0.02), o("head", 0, 0.04, -0.04)], V((0.24, 0.2, 0.155)) * s, k=0.07 * s)
    a.ball(o("thighL", 0.03, 0.05, -0.06), V((0.1, 0.14, 0.18)) * s, rot=(14, 0, 0), k=0.05 * s, m=True)
    for n1, n2, r in (("foreL", "pawL", 0.07), ("shinL", "hockL", 0.05)):
        a.limb([b[n1][1], b[n1][1] * 0.6 + b[n2][1] * 0.4, b[n2][1]], V((r, r * 1.05, r * 0.85)) * s, k=0.03 * s, m=True)
    # The tail breaks off short.
    a.box(o("tail3", 0, 0.05, -0.25), V((0.2, 0.2, 0.28)) * s, rot=(-22, 0, 0), k=0.02, op="cut")
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    P = sk.P.copy()
    x, y, z = np.abs(P[:, 0]) / s, P[:, 1] / s, P[:, 2] / s
    limbs = ["loin", "waist", "chest", "neck", "neck2"] + [n + e for n in ("scapula", "arm", "fore", "paw", "thigh", "shin", "hock") for e in "LR"]
    local, _ = along(P, b, limbs)
    n = noise(P, 4, 3, 2)
    hot = np.maximum.reduce([
        sk.near([o("neck", 0, -0.05, -0.22), o("chest", 0, -0.3, -0.24), o("chest", 0, 0.0, -0.24)], 0.36 * s, 0.05 * s),
        sk.near([o("armL", 0.05, 0.1, 0.0)], 0.2 * s, 0.03 * s, m=True) * 0.85, sk.near([o("thighL", 0.05, -0.1, -0.02), o("shinL", 0.05, 0.02, 0.05)], 0.17 * s, 0.03 * s, m=True) * 0.8,
        step(z, 0.13, 0.02) * 0.75,
    ])
    crust(sk, 13 / s, np.clip(hot + 0.3 * n, 0, 1), 0.017 * s, 0.17, 5, local * (1, 1, 0.62), "38302e", "8f857c")
    sk.finish(top=0.22, ground=0.15, span=0.4, edge=0.3)
    beast.part(sk, 5600, base=plain, bones=[n_ for n_ in b if n_[:3] not in ("jaw", "ear") and n_ != "head"], reach=0.03, hide=lambda Q: (Q[:, 1] < -0.74 * s) & (Q[:, 2] > 1.0 * s))

    # Pillars down the spine, tallest at the withers.
    c = Sculpt((-0.36 * s, -0.75 * s, 0.7 * s), (0.36 * s, 0.75 * s, 1.75 * s), 0.0052)
    g = np.random.default_rng(8)
    spots = []
    for i in range(80):
        t = g.uniform(0, 1)
        py = -0.42 + 0.92 * t
        px = g.normal(0, 0.075 + 0.03 * (t < 0.5))
        if all((px - q[0]) ** 2 + (py - q[1]) ** 2 > 0.0044 for q in spots):
            spots.append((px, py))
    for px, py in spots:
        p0 = V((px, py)) * s
        zs = np.linspace(1.6 * s, 0.6 * s, 160)
        f = a.sample(np.column_stack([np.full(160, p0[0]), np.full(160, p0[1]), zs]))
        hit = np.nonzero(f < 0)[0]
        if not len(hit):
            continue
        root = V((*p0, zs[hit[0]]))
        L = (0.05 + 0.2 * np.exp(-(((py + 0.2) / 0.2) ** 2)) + 0.05 * np.exp(-(((py - 0.35) / 0.12) ** 2))) * g.uniform(0.7, 1.15) * np.exp(-((px / 0.16) ** 2)) * s
        lean = V((px * 1.6, 0.42 + 0.25 * g.random(), 1.0))
        column(c, root - lean * 0.07 * s, root + lean * L, g.uniform(0.026, 0.041) * s, spin=g.uniform(0, 1))
    cs = c.mesh()
    P = cs.P.copy()
    d = a.sample(P) / s
    grit = noise(P, 60, 3, 2)
    lines = np.sin(P[:, 2] * 95 / s + 3 * noise(P, 8, 2, 3))
    cs.push(0.0016 * grit - 0.0016 * step(lines, 0.75, 1))
    one, two, ident = cells(P * (1, 1, 0.15), 17 / s, 4)
    cs.fill("4a4443", 0.8).shade((0.75 + 0.5 * ident + 0.3 * grit)[:, None])
    c_ = cs.bend(3)
    cs.tint("a69c93", np.clip(c_, 0, 1) * 0.7 + step(cs.N[:, 2], 0.6, 0.9) * 0.45).tint("120e0e", np.clip(-c_, 0, 1) * 0.6)
    heat(cs, step(d, 0.02, 0.0) * (0.62 + 0.3 * grit))
    cs.finish(top=0.2, ground=0, edge=0.2)
    beast.part(cs, 2300, base=plain, bones=["pelvis", "loin", "waist", "chest", "neck", "neck2"], rule=stiff(4), reach=0.02, soften=1, hide=lambda Q: a.sample(Q) < -0.02)

    hound_head(beast, b, s, hunch)
    pack.wolf_claws(beast, b, s, "141010", "5a2a18")
    return beast.build(1024)


def hound_head(beast, b, s, hunch):
    h = Sculpt((-0.2, -0.3, -0.2), (0.2, 0.2, 0.22), 0.0024)
    h.ball((0, 0.02, 0.03), (0.105, 0.12, 0.08), k=0.02)
    h.limb([(0, 0.05, 0.01), (0, 0.16, -0.04)], (0.1, 0.075), k=0.05)
    # Short, deep, broad muzzle.
    h.limb([(0.03, -0.05, 0.02), (0.034, -0.14, 0.012), (0.026, -0.21, 0.008)], (0.055, 0.044, 0.036), k=0.03, m=True)
    h.box((0, -0.19, 0.022), (0.04, 0.045, 0.026), bevel=0.018, k=0.025)
    h.limb([(0.05, -0.215, -0.02), (0.068, -0.15, -0.045), (0.078, -0.07, -0.05)], (0.02, 0.028, 0.024), k=0.02, m=True)
    h.ball((0.085, 0.0, -0.005), (0.04, 0.075, 0.055), k=0.03, m=True)
    h.limb([(0.01, -0.095, 0.052), (0.05, -0.085, 0.068), (0.095, -0.035, 0.07), (0.11, 0.04, 0.075)], (0.02, 0.028, 0.026, 0.016), k=0.014, m=True)
    h.ball((0.054, -0.098, 0.034), (0.026, 0.026, 0.014), rot=(0, -22, 30), k=0.01, m=True, op="cut")
    h.ball((0.016, -0.238, 0.028), (0.009, 0.016, 0.008), rot=(0, 30, -20), k=0.005, m=True, op="cut")
    for i in range(3):
        h.line([(0.0, -0.13 - i * 0.03, 0.062), (0.035, -0.125 - i * 0.03, 0.05), (0.06, -0.11 - i * 0.03, 0.012)], 0.008, 0.007, m=True)
    # Ears long since broken to stubs.
    for x_, L in ((1, 0.075), (-1, 0.045)):
        column(h, V((0.085 * x_, 0.05, 0.07)), V((0.085 * x_, 0.05, 0.07)) + V((0.6 * x_, 0.45, 0.8)) * L, 0.026, k=0.012, spin=0.4)
    hinge = V((0, 0.0, -0.045))
    jaw = Sculpt(h.low, (0.2, 0.2, 0.22), 0.0024)
    jaw.place(hinge, (13, 0, 0))
    jaw.limb([(0.074, 0.01, -0.01), (0.064, -0.08, -0.034), (0.046, -0.17, -0.034), (0, -0.2, -0.03)], (0.036, 0.034, 0.03, 0.03), k=0.016, m=True)
    jaw.limb([(0, 0.0, -0.045), (0, -0.14, -0.048)], (0.05, 0.036), k=0.03)
    jaw.box((0, -0.09, 0.012), (0.038, 0.09, 0.03), bevel=0.014, k=0.012, op="cut")
    h.limb([(0, -0.03, -0.055), (0, -0.12, -0.058), (0, -0.2, -0.06)], (0.045, 0.04, 0.034), k=0.008, op="cut")
    h.join(jaw, 0.012)
    hs = h.mesh()
    P = hs.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    ax = (P - hinge) @ np.array(turn(13, 0, 0))
    mouth = hs.blur((step(x, 0.052, 0.038) * step(z, -0.018, -0.034) * (ax[:, 2] > -0.024) * (y < -0.02) * step(-y, 0.235, 0.21)).astype(float), 2)
    mouth = mouth * step(np.einsum('ij,ij->i', hs.N, P - np.column_stack([0 * x, y, 0 * x - 0.055])), 0.005, -0.005)
    eye = hs.near([(0.056, -0.112, 0.034)], 0.03, 0.016, m=True)
    crust(hs, 24, np.clip(mouth + eye * 0.5 + step(z, -0.05, -0.11) * 0.6 + 0.25 * noise(P, 12, 2), 0, 1), 0.007, 0.16, 7, None, "3a3230", "968b82")
    # The throat is a furnace, and it drools.
    heat(hs, mouth * step(y, -0.19, -0.05) * (0.62 + 0.3 * noise(P, 40, 2)))
    hs.finish(top=0.22, ground=0, edge=0.3, light="a69c93")
    S = 1.42 * s
    at, M = V(pack.HEAD["at"]) * s + (0, 0.0, 0.7 * hunch), np.array(turn(7, 0, 0))
    out = lambda q: np.asarray(q, float) @ M.T * S + at
    hs.P = out(hs.P)
    hs.h *= S
    hs.normals()

    def rule(Q, W, names):
        q = (Q - at) / S @ M
        W = np.zeros_like(W)
        cut = -0.058 + 0.2 * np.minimum(q[:, 1] + 0.03, 0)
        W[:, names.index("jaw")] = step(q[:, 2] - cut, 0.007, -0.007) * step(q[:, 1], 0.03, -0.03)
        W[:, names.index("neck2")] = step(q[:, 1], 0.07, 0.17)
        W[:, names.index("head")] = np.clip(1 - W.sum(1), 0, 1)
        return W

    beast.part(hs, 2700, rule=rule, bones=["head"], density=1.5, reach=0.012, soften=1)
    hold = lambda q: ax_to(q, hinge, 13)
    for x_ in (1, -1):
        for i, (py, px, L) in enumerate(((-0.218, 0.012, 0.02), (-0.212, 0.034, 0.055), (-0.17, 0.05, 0.026), (-0.135, 0.055, 0.034), (-0.1, 0.058, 0.026))):
            q = V((px * x_, py, -0.034))
            Q, F, _ = horn(out([q, q + (0.002 * x_, -0.004, -L * 0.55), q + (0, 0.004, -L)]), V((0.011, 0.0085, 0.001)) * s * 1.2, 6, 2)
            beast.bits(Q, F, lambda k: k.fill("6b5d52", 0.4).tint("191211", step(k.P[:, 2], k.P[:, 2].max(), k.P[:, 2].min())), "head", smooth=1)
        for i, (py, px, L) in enumerate(((-0.196, 0.012, 0.018), (-0.19, 0.03, 0.05), (-0.15, 0.043, 0.026), (-0.115, 0.05, 0.032))):
            q = V((px * x_, py, -0.008))
            Q, F, _ = horn(out(hold(V([q, q + (0.002 * x_, -0.005, L * 0.55), q + (0, 0.002, L)]))), V((0.011, 0.0085, 0.001)) * s * 1.2, 6, 2)
            beast.bits(Q, F, lambda k: k.fill("6b5d52", 0.4).tint("191211", step(k.P[:, 2], k.P[:, 2].min(), k.P[:, 2].max())), "jaw", smooth=1)
        c = V((0.052 * x_, -0.096, 0.034))
        Q, F = ico(c, 0.0165, 2)
        beast.bits(out(Q), F, lambda k, c=c: k.fill("1a0a06", 0.2).light("ffa53a", step((k.P - out(c))[:, 1], -0.004 * S, -0.012 * S)), "head", smooth=1)


# ---------------------------------------------------------------- slag guard
# Waste from some old foundry, poured down the chasm, that never quite set. It has
# kept the foundry's door for a shield and a cracked crucible for a head.
SLAG = dict(
    pelvis=(0, 0.04, 0.9), spine=(0, 0.05, 1.04), chest=(0, 0.0, 1.3), neck=(0, -0.1, 1.62), head=(0, -0.15, 1.68), top=(0, -0.17, 2.02),
    clav=(0.08, -0.03, 1.56), shoulder=(0.39, 0.0, 1.55), elbow=(0.55, 0.07, 1.16), wrist=(0.6, -0.1, 0.83), knuckle=(0.61, -0.15, 0.68), tip=(0.58, -0.17, 0.5),
    hip=(0.17, 0.05, 0.86), knee=(0.22, -0.04, 0.47), ankle=(0.235, 0.06, 0.13), ball=(0.245, -0.09, 0.05), toe=(0.25, -0.22, 0.04),
)


def slag_paint(sk, hot, seed=1, base="494649", scale=1.0):
    """Ropes and folds of a flow that cooled, with glassy skin and rust."""
    P = sk.P.copy()
    n = noise(P, 3.2 * scale, 3, seed)
    fold = np.sin(P[:, 2] * 42 * scale + 11 * n + 5 * noise(P * (1, 1, 0.4), 6 * scale, 2, seed + 2))
    pits = step(cells(P, 34 * scale, seed)[0], 0.3, 0.12) * step(noise(P, 5 * scale, 2, seed + 7), 0.0, 0.3)
    fine = noise(P, 55 * scale, 3, seed + 3)
    one, two, ident = cells(P + 0.03 * np.column_stack([noise(P, 7, 2, seed + i) for i in range(3)]), 6.5 * scale, seed + 4)
    split = step(two - one, 0.13, 0.02)
    # Each block settled at its own height and tilt.
    sk.push((0.0036 * fold + 0.0022 * fine - 0.006 * pits + 0.03 * (ident - 0.5) - 0.02 * split - 0.03 * one * (ident > 0.5)) / scale)
    c = sk.bend(3)
    sk.fill(base, 0.55, 0.2).shade((0.8 + 0.45 * ident + 0.16 * fold + 0.3 * n + 0.25 * fine)[:, None])
    sk.tint("23211f", step(n, 0.2, 0.7) * 0.6, 0.3)
    sk.tint("6e4229", step(noise(P, 4.5 * scale, 4, seed + 9), 0.15, 0.5) * 0.6, 0.9, 0.0)
    sk.tint("a59d94", np.clip(c, 0, 1) * 0.65, 0.5).tint("100d0d", np.maximum.reduce([np.clip(-c, 0, 1), pits, split]) * 0.75)
    heat(sk, hot + 0.25 * fine * (hot > 0.1))
    return sk


def make_guard():
    j = {k: V(v, float) for k, v in SLAG.items()}
    b = biped_bones(SLAG)
    beast = Beast("foe2", b)
    hi = (0.95, 0.6, 2.1)
    a = Sculpt((-0.95, -0.62, -0.01), hi, 0.0056)
    # The soft core.
    a.limb([j["pelvis"], j["spine"], j["chest"], j["neck"] + (0, 0.05, -0.06)], (0.17, 0.17, 0.27, 0.18), k=0.06, flat=((0, 1, 0), 0.82))
    a.limb([j["clav"], j["shoulder"], j["elbow"], j["wrist"], j["knuckle"]], (0.13, 0.12, 0.08, 0.075, 0.09), k=0.05, m=True)
    a.limb([j["hip"], j["knee"], j["ankle"]], (0.13, 0.09, 0.085), k=0.05, m=True)
    a.limb([j["ankle"] + (0, 0.03, -0.05), j["ball"] + (0, 0, 0.02), j["toe"] + (0, 0.02, 0.01)], (0.08, 0.085, 0.06), k=0.03, m=True)
    hand(a, j["wrist"], j["knuckle"], 0.125, n=3, curl=0.75, k=0.02, thick=1.15)
    core = a.mesh()
    plain = Skin(core.P, core.Q, core.h)
    n = noise(core.P, 7, 3, 4)
    joints = np.maximum.reduce([core.near([j[k_]], r, 0.02, m=True) for k_, r in (("elbow", 0.2), ("shoulder", 0.26), ("knee", 0.17), ("hip", 0.2), ("wrist", 0.13), ("ankle", 0.12))] + [core.near([j["spine"]], 0.3, 0.1), core.near([j["neck"]], 0.22, 0.08)])
    crust(core, 17, np.clip(joints + 0.3 * n, 0, 1), 0.014, 0.24, 2, None, "352c2a", "7d736b")
    core.finish(top=0.1, ground=0.2, span=0.5, edge=0.2)
    beast.part(core, 4300, base=plain, split=True, reach=0.03, bones=[x for x in b if x != "head"])

    # Slabs, each a separate pour, lipped and dripping at the lower edge.
    p = Sculpt(a.low, hi, 0.0056)

    def slab(at, r, rot=(0, 0, 0), m=False, drips=0, seed=0, lip=0.1):
        at, r = V(at, float), V(r, float)
        for x_ in (1, -1) if m else (1,):
            q = Sculpt(a.low, hi, 0.0056) if False else None
            c, e = at * (x_, 1, 1), (rot[0], rot[1] * x_, rot[2] * x_)
            p.ball(c, r, rot=e, k=0.012)
            g = np.random.default_rng(seed + (x_ < 0))
            R = np.array(turn(*e))
            for i in range(drips):
                t = g.uniform(-2.4, 2.4) - np.pi / 2
                o_ = c + R @ (V((np.cos(t) * 0.86, np.sin(t) * 0.86, -0.42 - 0.2 * g.random())) * r)
                L = g.uniform(0.05, 0.13)
                p.limb([o_ + (0, 0, 0.06), o_, o_ - (0, 0, L)], (0.034, 0.024, 0.017), k=0.025)

    slab(j["chest"] + (0.0, -0.16, 0.08), (0.3, 0.15, 0.24), (-12, 0, 0), drips=7, seed=1)
    slab(j["chest"] + (0.0, 0.17, 0.12), (0.34, 0.18, 0.34), (16, 0, 0), drips=5, seed=2)
    slab(j["spine"] + (0.0, -0.13, -0.05), (0.2, 0.11, 0.12), (-6, 0, 0), drips=4, seed=3)
    slab(j["shoulder"] + (0.06, 0.0, 0.1), (0.24, 0.24, 0.15), (0, 22, 0), True, 8, 5)
    slab(j["shoulder"] + (0.11, 0.02, -0.08), (0.15, 0.19, 0.13), (0, 12, 0), True, 4, 9)
    slab((j["elbow"] + j["wrist"]) / 2 + (0.035, 0.0, -0.01), (0.125, 0.14, 0.17), (22, -6, 0), True, 5, 12)
    slab(j["hip"] + (0.065, -0.03, -0.12), (0.13, 0.155, 0.18), (0, 4, 0), True, 5, 15)
    slab(j["knee"] + (0.005, -0.06, -0.15), (0.11, 0.1, 0.17), (0, 0, 0), True, 3, 18)
    slab(j["ball"] + (0, -0.01, 0.055), (0.115, 0.15, 0.06), (10, 0, 0), True)
    slab(j["pelvis"] + (0, -0.12, -0.08), (0.15, 0.09, 0.16), (-8, 0, 0), drips=4, seed=21)
    wob = p.field(lambda x, y, z: 0.014 * np.sin(19 * x + 7 * z + 1) * np.sin(17 * z + 13 * y) + 0.009 * np.sin(47 * x + 31 * y) * np.sin(41 * z + 2))
    p.f = np.maximum(p.f + wob, -(a.f - 0.003))
    # Things the slag swallowed: a sword, a wheel, a length of chain.
    ps = p.mesh()
    edge_ = a.sample(ps.P)
    slag_paint(ps, step(edge_, 0.02, 0.006) * 0.3, 3)
    ps.finish(top=0.2, ground=0.2, span=0.6, edge=0.2)
    beast.part(ps, 5200, base=plain, split="plates", bones=[x for x in b if x not in ("head", "fingersL", "fingersR")], rule=stiff(), reach=0.03, hide=lambda Q: a.sample(Q) < -0.012)

    m = Sculpt(a.low, (0.95, 0.75, 2.4), 0.0045)
    # Sword, driven through the back slab.
    hilt, way = j["chest"] + (-0.2, 0.3, 0.36), V((-0.42, 0.24, 0.88))
    way = way / np.linalg.norm(way)
    m.limb([hilt - way * 0.35, hilt + way * 0.04], (0.045, 0.05), k=0.0, flat=((0.2, 1, -0.2), 0.3), n=1)
    m.limb([hilt + way * 0.04 - (0.17, 0.0, 0.08), hilt + way * 0.05, hilt + way * 0.04 + (0.17, 0.0, 0.08)], (0.026, 0.021, 0.026), k=0.003, n=1)
    m.limb([hilt, hilt + way * 0.27], (0.021, 0.019), k=0.002, n=1).ball(hilt + way * 0.3, 0.04, k=0.004)
    w = j["shoulder"] * (-1, 1, 1) + (-0.17, -0.16, 0.06)
    ax_ = V((-0.75, -0.6, 0.25))
    m.ring(w, ax_, 0.15, 0.021, squash=1.3)
    for i in range(10):
        u = np.cross(ax_, (0, 0, 1))
        u /= np.linalg.norm(u)
        v_ = np.cross(ax_ / np.linalg.norm(ax_), u)
        d = u * np.cos(i * 0.628) + v_ * np.sin(i * 0.628)
        m.limb([w + d * 0.155, w + d * 0.195], (0.022, 0.016), k=0.003, n=1)
        if i % 5 < 2:
            m.limb([w, w + d * 0.15], (0.016, 0.016), k=0.003, n=1)
    ms = iron(m.mesh(), "4d4a49", amount=0.5, seed=4)
    heat(ms, step(p.sample(ms.P), 0.03, 0.0) * 0.55)
    ms.finish(ground=0, edge=0.2)
    beast.part(ms, 1100, rule=lambda Q, W, names: np.eye(len(names))[[names.index("chest") if q[1] > 0.1 else names.index("upperR") for q in Q]], bones=["chest"], reach=0.012, soften=1)

    # The foundry door on the left arm: riveted plate, a barred hatch, hinges.
    c = (j["elbow"] + j["wrist"]) / 2 + (0.17, -0.06, -0.02)
    R = (12, -4, 0)
    dr = Sculpt(c - (0.16, 0.55, 0.45), c + (0.2, 0.55, 0.45), 0.0045)
    dr.place(c, R)
    # Across the forearm lies the door's height, y; along it, z, its width.
    dr.box((0, 0, 0), (0.022, 0.46, 0.3), bevel=0.012)
    for y_ in (-0.4, 0.0, 0.4):
        dr.box((0.026, y_, 0), (0.014, 0.045, 0.305), bevel=0.006, k=0.003)
    for z_ in (-0.27, 0.27):
        dr.box((0.022, 0, z_), (0.012, 0.455, 0.03), bevel=0.005, k=0.003)
    dr.box((0, -0.2, 0), (0.06, 0.085, 0.13), bevel=0.01, op="cut")
    for z_ in (-0.075, 0.0, 0.075):
        dr.limb([(0, -0.3, z_), (0, -0.1, z_)], (0.014, 0.014), k=0.002, n=1)
    for y_ in (-0.4, 0.0, 0.4):
        for z_ in (-0.24, -0.14, 0.0 if y_ else 0.05, 0.14, 0.24):
            dr.ball((0.042, y_, z_), (0.012, 0.018, 0.018), k=0.003)
    for y_ in (-0.4, 0.4):
        dr.drum((0.01, y_ - 0.05, 0.325), (0.01, y_ + 0.05, 0.325), 0.028, bevel=0.005, k=0.004)
    # A dent, a torn corner, and slag over the arm behind.
    dr.ball((0.09, 0.2, -0.08), (0.07, 0.13, 0.12), k=0.02, op="cut")
    dr.box((0, 0.48, -0.31), (0.1, 0.1, 0.08), rot=(38, 0, 0), k=0.004, op="cut")
    dr.place()
    ds = iron(dr.mesh(), "56514e", amount=0.55, seed=9)
    q = (ds.P - c) @ np.array(turn(*R))
    ds.push(0.004 * noise(ds.P, 5, 2, 3))
    ds.tint("241c1a", step(noise(ds.P, 5, 3, 6), 0.1, 0.5) * 0.5)
    heat(ds, step(np.abs(q[:, 1] + 0.2), 0.13, 0.08) * step(np.abs(q[:, 2]), 0.17, 0.12) * 0.5 * step(q[:, 0], 0.02, 0.0))
    ds.finish(top=0.12, ground=0, edge=0.3)
    beast.part(ds, 1500, bone="lowerL", reach=0.012, soften=1)

    # Fists: the right one drags a mould full of set iron on a bar.
    grip = j["knuckle"] * (-1, 1, 1) + (0.06, 0, -0.115)
    mw = Sculpt(grip + (-0.2, -0.85, -0.22), grip + (0.2, 0.32, 0.22), 0.0045)
    mw.limb([grip + (0, 0.27, 0), grip + (0, -0.5, 0)], (0.03, 0.03), k=0, n=1)
    mw.box(grip + (0, -0.58, 0), (0.115, 0.17, 0.125), rot=(0, 8, 0), bevel=0.02, k=0.01)
    mw.box(grip + (0, -0.62, 0), (0.13, 0.045, 0.14), rot=(0, 8, 0), bevel=0.01, k=0.004)
    mw.box(grip + (0, -0.47, 0), (0.13, 0.03, 0.14), rot=(0, 8, 0), bevel=0.01, k=0.004)
    for x_, z_ in ((-0.08, -0.1), (0.05, -0.11), (0.1, -0.09)):
        mw.limb([grip + (x_, -0.55, z_), grip + (x_, -0.6, z_ - 0.03), grip + (x_ * 1.1, -0.6, z_ - 0.085)], (0.03, 0.026, 0.014), k=0.02)
    mw.ball(grip + (0, 0.28, 0), 0.043, k=0.01)
    hm = iron(mw.mesh(), "4b4745", amount=0.45, seed=12)
    d = -(hm.P - grip)[:, 1]
    heat(hm, step(d, 0.71, 0.76) * (0.55 + 0.5 * noise(hm.P, 14, 3)) + step(np.abs(d - 0.545), 0.03, 0.01) * 0.45 * (d < 0.7))
    hm.finish(ground=0, edge=0.3)
    beast.part(hm, 1000, bone="handR", reach=0.012, soften=1)

    # The crucible, mouth down over whatever looks out.
    H = j["head"]
    cr = Sculpt((-0.3, -0.5, 1.5), (0.3, 0.2, 2.16), 0.0038)
    cr.drum(H + (0, 0.0, -0.05), H + (0, -0.02, 0.33), 0.195, 0.135, bevel=0.035)
    cr.ring(H + (0, 0.0, -0.045), (0, 0.05, 1), 0.196, 0.024, k=0.012, squash=1.3)
    cr.ring(H + (0, -0.015, 0.23), (0, 0.05, 1), 0.153, 0.014, k=0.008, squash=1.5)
    # Pouring lip, now a brow.
    cr.limb([H + (-0.1, -0.17, 0.155), H + (0, -0.215, 0.145), H + (0.1, -0.17, 0.155)], (0.02, 0.034, 0.02), k=0.025)
    cr.drum(H + (0, 0.0, -0.09), H + (0, -0.01, 0.27), 0.165, 0.105, bevel=0.03, op="cut")
    # Slots the heat cut on its way out.
    cr.box(H + (0, -0.2, 0.088), (0.115, 0.13, 0.021), rot=(0, 3, 0), bevel=0.01, k=0.012, op="cut")
    cr.limb([H + (0.02, -0.19, 0.08), H + (0.035, -0.19, 0.02), H + (0.02, -0.2, -0.08)], (0.014, 0.011, 0.016), k=0.01, op="cut")
    crack = [H + V(v) for v in ((-0.1, -0.13, 0.12), (-0.135, -0.08, 0.2), (-0.12, -0.06, 0.27), (-0.13, 0.0, 0.34))]
    cr.limb(crack, (0.007, 0.009, 0.007, 0.012), k=0.004, op="cut")
    for x_ in (1, -1):
        cr.ring(H + (0.185 * x_, 0.0, 0.05), (0, 1, 0), 0.045, 0.013, k=0.006)
    cs = iron(cr.mesh(), "57504c", amount=0.4, seed=15)
    deep = np.linalg.norm((cs.P - H)[:, :2] + (0, 0.0), axis=1) - np.interp(cs.P[:, 2] - H[2], (-0.09, 0.27), (0.165, 0.105))
    inner = step(deep, 0.012, 0.0) * (cs.P[:, 2] < H[2] + 0.29)
    heat(cs, inner * 0.8 + cs.near(crack, 0.022, 0.006) * 0.6 + cs.near([H + V(v) for v in ((-0.11, -0.16, 0.088), (0, -0.2, 0.088), (0.11, -0.16, 0.088))], 0.045, 0.02) * 0.42)
    cs.tint("8f8378", step(cs.N[:, 2], 0.5, 0.9) * 0.4)
    cs.finish(top=0.18, ground=0, edge=0.3)
    beast.part(cs, 1400, bone="head", density=1.3, reach=0.01, soften=1)
    Q, F = ico(H + (0, -0.02, 0.08), (0.12, 0.12, 0.13), 2)

    def molten(k):
        r = k.P - H
        k.fill("1a0803", 0.5)
        spots = np.maximum(*(step(np.linalg.norm((r - (0.052 * x_, -0.13, 0.088)) * (1, 0.6, 1.3), axis=1), 0.045, 0.012) for x_ in (1, -1)))
        heat(k, 0.42 + 0.7 * spots + 0.12 * noise(k.P, 20, 2))

    beast.bits(Q, F, molten, "head")
    return beast.build(1024)


def guard_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    m = Motion(rig, body, biped_bones(SLAG), LIMBS, stance={
        "root": k(0, 0.02, -0.05), "spine": (4, 0, 0), "chest": (3, 0, -8), "neck": (2, 0, 4), "head": (0, 0, 5),
        "upperL": (-36, -4, 16), "lowerL": (-54, 0, -14), "upperR": (14, 14, 0), "lowerR": (-24, 0, 0), "handR": (22, 0, 0), "footL": k(0.03, -0.13, 0), "footR": k(-0.04, 0.1, 0),
    })
    m.clip("idle", {
        "root": lambda t: k(0.016, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.01) * np.sin(4 * np.pi * t / 3), "root_r": wave((0, 1.4, 0), 1),
        "spine": wave((1.4, 0, 0), 2, 0.1), "chest": wave((1.6, 0, 2), 2, 0.15), "s:chest": wave((0.014, 0, 0.018), 2, 0.1), "head": wave((1.5, 3, 6), 1, 0.4),
        "upperL": wave((2, 0, 0), 2, 0.2), "upperR": wave((3, 1, 0), 1, 0.3), "handR": wave((5, 0, 0), 1, 0.45), "lowerL": wave((-2, 0, 0), 2, 0.3),
    })
    # The whole trunk winds up and the mould comes round flat.
    m.clip("attack", {
        "root": [(0.24, k(-0.03, 0.08, -0.04)), (0.45, k(0.03, -0.24, -0.09)), (0.58, k(0.05, -0.25, -0.1))],
        "root_r": [(0.24, (0, 3, -34)), (0.45, (6, -3, 20)), (0.58, (6, -3, 30))], "spine": [(0.24, (0, 0, -16)), (0.45, (8, 0, 12)), (0.58, (8, 0, 16))], "chest": [(0.24, (-4, 0, -28)), (0.45, (8, 0, 18)), (0.58, (8, 0, 32))],
        "head": [(0.24, (0, 0, 40)), (0.45, (0, 0, -16)), (0.6, (0, 0, -26))],
        "upperR": [(0.24, (-22, 50, 0)), (0.36, (-46, 48, 0)), (0.45, (-82, 6, 0)), (0.58, (-80, -30, 0)), (0.74, (-30, -10, 0))],
        "lowerR": [(0.24, (0, 0, 0)), (0.45, (16, 0, 0)), (0.6, (4, 0, 0))], "handR": [(0.24, (24, 0, 0)), (0.36, (30, 0, 0)), (0.45, (62, 0, 0)), (0.58, (58, 0, 0))],
        "upperL": [(0.24, (-14, 0, 0)), (0.45, (46, -10, 0)), (0.6, (48, -10, 0))],
        "footR": [(0.24, (0, 0, 0)), (0.34, k(0, -0.18, 0.1)), (0.43, k(0, -0.34, 0)), (0.62, k(0, -0.34, 0)), (0.76, k(0, -0.14, 0.07)), (0.88, (0, 0, 0))],
    })
    # Armored: sinks behind the door, then slams its edge forward and down.
    m.clip("special", {
        "root": [(0.24, k(0, 0.08, -0.16)), (0.48, k(0, 0.1, -0.2)), (0.7, k(0, -0.4, -0.06)), (0.82, k(0, -0.4, -0.12)), (1.0, k(0, -0.14, -0.05))],
        "root_r": [(0.24, (4, 0, -20)), (0.5, (8, 0, -26)), (0.7, (9, 0, -28)), (0.86, (9, 0, -28))], "spine": [(0.3, (12, 0, -6)), (0.5, (14, 0, -6)), (0.7, (8, 0, -6))], "chest": [(0.3, (12, 0, -6)), (0.5, (14, 0, -8)), (0.7, (6, 0, -10))],
        "head": [(0.3, (6, 0, 24)), (0.5, (10, 0, 26)), (0.7, (-10, 0, 30))],
        "upperL": [(0.26, (-28, 14, 14)), (0.52, (-20, 16, 16)), (0.7, (-52, 4, 12)), (0.86, (-46, 4, 12))], "lowerL": [(0.26, (-34, 0, -20)), (0.52, (-46, 0, -20)), (0.7, (0, 0, -30)), (0.86, (-4, 0, -30))],
        "upperR": [(0.3, (20, 12, 0)), (0.7, (40, 22, 0))], "lowerR": [(0.7, (-20, 0, 0))],
        "footL": [(0.5, (0, 0, 0)), (0.6, k(0, -0.28, 0.14)), (0.69, k(0, -0.44, 0)), (0.92, k(0, -0.44, 0)), (1.05, k(0, -0.2, 0.08)), (1.16, (0, 0, 0))],
    })
    hurt(m, s, 0.7)
    dodge(m, s, 0.18)
    fall(m, s, 0.9, 0.38, lean=8, lay={"handR": (72, 0, 0), "lowerL": (0, 0, -80)})
    return m


# ---------------------------------------------------------------- Lord of Embers
# He was set to tend the chasm's fire and it has worn him down to a grate, a face and
# a pair of hands. Basalt has grown over his shoulders and a burning cloak hangs
# behind him, always being eaten by the fire and never finished.
LORD = dict(
    pelvis=(0, 0.03, 1.3), spine=(0, 0.04, 1.48), chest=(0, 0.0, 1.8), neck=(0, -0.08, 2.2), head=(0, -0.13, 2.28), top=(0, -0.16, 2.72), jaw=(0, -0.14, 2.32), chin=(0, -0.26, 2.2),
    clav=(0.08, -0.03, 2.1), shoulder=(0.42, 0.0, 2.08), elbow=(0.6, 0.06, 1.62), wrist=(0.69, -0.12, 1.22), knuckle=(0.72, -0.17, 1.04), tip=(0.68, -0.2, 0.82),
    hip=(0.17, 0.03, 1.26), knee=(0.23, -0.05, 0.7), ankle=(0.25, 0.07, 0.17), ball=(0.265, -0.13, 0.05), toe=(0.275, -0.29, 0.04),
)


def lord_bones():
    j = {k: V(v, float) for k, v in LORD.items()}
    e = {}
    for i, x in enumerate((-0.34, 0.0, 0.34)):
        z = (1.98, 1.55, 1.1, 0.62, 0.2)
        y = (0.24, 0.36, 0.43, 0.5, 0.6)
        for n in range(4):
            e[f"cloak{i}{n}"] = ("chest" if n == 0 else f"cloak{i}{n - 1}", (x * (1 + 0.12 * n), y[n], z[n]), (x * (1.12 + 0.12 * n), y[n + 1], z[n + 1]))
    e["beard1"], e["beard2"] = ("jaw", (0, -0.31, 2.19), (0, -0.35, 2.07)), ("beard1", (0, -0.35, 2.07), (0, -0.35, 1.9))
    p = j["knuckle"] + (-0.09, -0.02, -0.16)
    e["fire1"], e["fire2"], e["fire3"] = ("handL", p, p + (0, 0, 0.01) + V((-0.1, 0, 0))), ("fire1", p + (-0.1, 0, 0), p + (-0.22, 0, 0)), ("fire2", p + (-0.22, 0, 0), p + (-0.4, 0, 0))
    return biped_bones(LORD, e)


def make_lord():
    j = {k: V(v, float) for k, v in LORD.items()}
    b = lord_bones()
    beast = Beast("foe5", b)
    hi = (1.05, 0.75, 2.45)
    a = Sculpt((-1.05, -0.62, -0.01), hi, 0.0072)
    s = 1.46
    flesh(a, j, s, 1.3)
    a.limb([j["neck"] + (0, 0.02, -0.06), j["head"] + (0, 0.02, 0.04)], (0.13, 0.115), k=0.05)
    hand(a, j["wrist"], j["knuckle"], 0.145, n=4, curl=0.75, k=0.018, thick=1.05, m=False)
    # The left hand lies open for the fire.
    a.place(rot=(0, 0, 0))
    W, K = j["wrist"], j["knuckle"]
    r = a.f
    left = Sculpt(a.low, hi, 0.0072)
    hand(left, W, K, 0.145, n=4, curl=0.22, k=0.018, thick=1.05, m=False)
    right = Sculpt(a.low, hi, 0.0072)
    hand(right, W, K, 0.145, n=4, curl=0.8, k=0.018, thick=1.05, m=False)
    # Undo the first hand on the left and mirror the closed one to the right.
    a = Sculpt((-1.05, -0.62, -0.01), hi, 0.0072)
    flesh(a, j, s, 1.3)
    a.limb([j["neck"] + (0, 0.02, -0.06), j["head"] + (0, 0.02, 0.04)], (0.13, 0.115), k=0.05)
    a.join(left, 0.03)
    n = right.f.shape[0]
    mid = int(round(-2 * a.low[0] / a.h))
    flip = np.full_like(right.f, 1.0)
    src = np.arange(n)
    dst = mid - src
    ok = (dst >= 0) & (dst < n)
    flip[dst[ok]] = right.f[src[ok]]
    a.join(flip, 0.03)
    # Where a stomach was there is a hearth behind bars.
    C = j["chest"] * 0.35 + j["spine"] * 0.65 + (0, -0.12, 0.02)
    a.ball(C, (0.17, 0.2, 0.2), k=0.03, op="cut")
    sk = a.mesh()
    plain_ = Sculpt(a.low, hi, 0.0072)
    plain_.f = a.f.copy()
    plain_.ball(C, (0.18, 0.18, 0.22), k=0.03)
    plain = plain_.mesh()
    P = sk.P.copy()
    limbs = ["spine", "chest", "neck"] + [q + e for q in ("upper", "lower", "hand", "thigh", "shin", "ankle") for e in "LR"]
    local, _ = along(P, b, limbs)
    n_ = noise(P, 4, 3, 2)
    hearth = sk.near([C + (0, 0.02, 0)], 0.27, 0.16)
    hot = np.maximum.reduce([hearth, sk.near([C], 0.5, 0.2) * 0.8, sk.near([j["wrist"] - (0, 0, 0.1), j["tip"]], 0.28, 0.08), sk.near([j["shoulder"]], 0.3, 0.1, m=True) * 0.5, sk.near([j["knee"]], 0.16, 0.03, m=True) * 0.4, sk.near([j["neck"]], 0.2, 0.05) * 0.6])
    way = paths(P, b, limbs)
    sinew = streaks(P, way, 34, 0.3, 3, 11)
    crust(sk, 11, np.clip(hot + 0.3 * n_, 0, 1), 0.017, 0.17, 5, local * (1, 1, 0.5), "3a302d", "8a8078")
    sk.push(0.004 * sinew).shade((1 + 0.3 * sinew)[:, None])
    heat(sk, hearth * (0.8 + 0.35 * noise(P, 13, 3)) * step(np.linalg.norm((P - C) / (0.17, 0.2, 0.2), axis=1), 1.12, 1.0))
    sk.finish(top=0.2, ground=0.2, span=0.8, edge=0.25)
    beast.part(sk, 7600, base=plain, split=True, reach=0.035, bones=[x for x in b if x[:3] not in ("clo", "bea", "fir", "jaw", "hea")], density=0.9)

    # Iron: ribs of the grate, collar, belt, greaves and vambraces, all forge work.
    f = Sculpt(a.low, hi, 0.0056)
    for z_, w_ in ((0.19, 0.2), (0.07, 0.205), (-0.05, 0.2), (-0.17, 0.18)):
        f.limb([C + (-w_, 0.03, z_), C + (-w_ * 0.6, -0.14, z_), C + (0, -0.19, z_), C + (w_ * 0.6, -0.14, z_), C + (w_, 0.03, z_)], (0.018, 0.019, 0.021, 0.019, 0.018), k=0.004)
    for x_ in (-0.12, 0.0, 0.12):
        f.limb([C + (x_, -0.18 + abs(x_) * 0.4, 0.24), C + (x_, -0.2 + abs(x_) * 0.4, 0.0), C + (x_, -0.17 + abs(x_) * 0.4, -0.22)], (0.016, 0.017, 0.016), k=0.004)
        for z_ in (0.19, 0.07, -0.05, -0.17):
            f.ball(C + (x_, -0.215 + abs(x_) * 0.42, z_), 0.022, k=0.004)
    body = plain_
    coll = strap(Resample(body, f), j["neck"] + (0, 0.02, -0.045), (0, -0.35, 1), 0.085, 0.045)
    f.join(coll, 0.004)
    belt = strap(Resample(body, f), j["pelvis"] + (0, 0, 0.09), (0, 0.06, 1), 0.11, 0.035)
    belt.f = np.maximum(belt.f, belt.field(lambda x, y, z: np.abs(x) - 0.33))
    f.join(belt, 0.004)
    for u0, u1 in ((0.18, 0.78),):
        for x_ in (1, -1):
            E, W = j["elbow"] * (x_, 1, 1), j["wrist"] * (x_, 1, 1)
            q = lambda t: E + (W - E) * t
            v = Resample(body, f)
            tube = v.field(lambda x, y, z: path_distance([q(u0), q(u1)], x, y, z)[1] * 0 + np.abs(((x - E[0]) * (W - E)[0] + (y - E[1]) * (W - E)[1] + (z - E[2]) * (W - E)[2]) / ((W - E) @ (W - E)) - (u0 + u1) / 2) * np.linalg.norm(W - E) - (u1 - u0) / 2 * np.linalg.norm(W - E))
            side = v.field(lambda x, y, z: path_distance([E, W], x, y, z)[0] - 0.2)
            v.f = np.maximum(np.maximum(-blend(-(v.f - 0.022), -tube, 0.006), -(v.f + 0.008)), side)
            f.join(v)
            for t in (u0 + 0.03, u1 - 0.03):
                f.ring(q(t), W - E, 0.092 if t < 0.5 else 0.073, 0.014, k=0.004)
            K, A = j["knee"] * (x_, 1, 1), j["ankle"] * (x_, 1, 1)
            f.ball(K + (0, -0.05, 0.02), (0.1, 0.075, 0.12), k=0.004)
            f.limb([K + (0, -0.045, -0.1), K * 0.5 + A * 0.5 + (0, -0.05, 0), A + (0, -0.045, 0.06)], (0.09, 0.085, 0.07), k=0.01, flat=((0, 1, 0), 0.65))
    fs = iron(f.mesh(), "55504d", "7a3a1c", 0.35, 5, 0.75)
    heat(fs, fs.near([C + (0, -0.12, 0)], 0.25, 0.1) * step(fs.N[:, 1], -0.2, 0.5) * 0.7)
    fs.finish(top=0.15, ground=0.1, span=0.6, edge=0.3)
    beast.part(fs, 4300, base=plain, split="plates", bones=["pelvis", "spine", "chest", "neck", "upperL", "upperR", "lowerL", "lowerR", "thighL", "thighR", "shinL", "shinR"], rule=stiff(3), reach=0.015, soften=1, hide=lambda Q: body.sample(Q) < -0.004)

    # Basalt over the shoulders, stepped like the cliffs, with boots of the same rock.
    c = Sculpt((-1.0, -0.45, -0.01), (1.0, 0.55, 2.75), 0.0066)
    g = np.random.default_rng(5)
    for x_ in (1, -1):
        S = j["shoulder"] * (x_, 1, 1)
        c.ball(S + (0.03 * x_, 0.01, 0.03), (0.2, 0.2, 0.14), rot=(0, 18 * x_, 0), k=0.01)
        for i in range(17):
            u = V((g.uniform(-0.19, 0.22), g.uniform(-0.19, 0.2)))
            d = np.hypot(*u) / 0.24
            L = (0.36 * np.exp(-(((u[0] - 0.03) / 0.13) ** 2) - ((u[1] - 0.05) / 0.13) ** 2) + 0.1) * g.uniform(0.75, 1.15) * (1.12 if x_ > 0 else 0.86)
            root = S + V((u[0] * x_, u[1], 0.02 - 0.1 * d * d))
            lean = V((0.34 * x_ + u[0] * 1.5 * x_, 0.1 + u[1] * 1.1, 1.0))
            column(c, root, root + lean / np.linalg.norm(lean) * L, g.uniform(0.047, 0.066), k=0.0, spin=g.uniform(0, 1))
        A, B, T = (j[q] * (x_, 1, 1) for q in ("ankle", "ball", "toe"))
        c.limb([A + (0, 0.04, -0.02), B + (0, 0.02, 0.04), T + (0, 0.02, 0.02)], (0.12, 0.125, 0.1), k=0.03)
        c.box((B[0], B[1] + 0.02, 0.03), (0.14, 0.26, 0.036), bevel=0.02, k=0.02)
        for i, dx in enumerate((-0.07, 0.0, 0.07)):
            column(c, T + (dx, 0.12, 0.05), T + (dx * 1.3, -0.045, 0.012), 0.055, k=0.004, spin=0.5 + i)
        for i in range(9):
            t = i * 2 * np.pi / 9 + 0.2
            o = V((np.cos(t), np.sin(t), 0))
            L = g.uniform(0.16, 0.34) * (1.25 if o[1] < 0.2 else 0.9)
            column(c, A + o * 0.085 + (0, 0, -0.1), A + o * 0.15 + (0, 0, -0.1 + L), g.uniform(0.042, 0.055), k=0.0, spin=t)
    cs = c.mesh()
    P = cs.P.copy()
    grit = noise(P, 42, 3, 2)
    _, _, ident = cells(P * (1, 1, 0.12), 11, 4)
    lines = np.sin(P[:, 2] * 60 + 3 * noise(P, 6, 2, 3))
    cs.push(0.0022 * grit - 0.0025 * step(lines, 0.8, 1) + 0.004 * noise(P, 13, 2, 7))
    cs.fill("4b4544", 0.8).shade((0.72 + 0.55 * ident + 0.3 * grit)[:, None])
    c_ = cs.bend(3)
    cs.tint("a89e95", np.clip(c_, 0, 1) * 0.7 + step(cs.N[:, 2], 0.6, 0.9) * 0.4).tint("120e0e", np.clip(-c_, 0, 1) * 0.65)
    heat(cs, step(body.sample(P), 0.05, 0.01) * (P[:, 2] > 1) * (0.55 + 0.4 * grit) + np.clip(-c_, 0, 1) * step(P[:, 2], 2.35, 2.1) * (P[:, 2] > 1.5) * 0.5)
    cs.finish(top=0.2, ground=0.15, span=0.4, edge=0.2)
    beast.part(cs, 4200, base=plain, bones=["clavL", "clavR", "chest", "ankleL", "ankleR", "toesL", "toesR", "shinL", "shinR"], rule=lord_rock(j), reach=0.02, soften=1, hide=lambda Q: body.sample(Q) < -0.03)
    lord_head(beast, b, j)
    lord_cloth(beast, b, j, body)

    # A pillar for a mace, bound to an iron bar with hoops.
    grip = j["knuckle"] * (-1, 1, 1) + (0.07, 0, -0.135)
    m = Sculpt(grip + (-0.24, -1.15, -0.24), grip + (0.24, 0.5, 0.24), 0.0062)
    m.limb([grip + (0, 0.42, 0), grip + (0, -0.6, 0)], (0.033, 0.033), n=1)
    m.ball(grip + (0, 0.43, 0), (0.055, 0.06, 0.055), k=0.01)
    for t in (0.1, 0.14, 0.18, -0.12, -0.16):
        m.ring(grip + (0, t, 0), (0, 1, 0), 0.034, 0.011, k=0.004)
    rock = Sculpt(m.low, grip + (0.24, 0.5, 0.24), 0.0062)
    for i, (dx, dz, y0, y1, r_) in enumerate(((0, 0, -0.52, -1.08, 0.088), (0.095, 0.03, -0.6, -1.0, 0.062), (-0.085, 0.055, -0.56, -0.95, 0.06), (0.02, -0.105, -0.58, -1.02, 0.06), (0.0, 0.11, -0.64, -0.9, 0.05), (-0.09, -0.05, -0.62, -0.88, 0.05))):
        column(rock, grip + (dx, y0, dz), grip + (dx * 1.1, y1, dz * 1.1), r_, spin=0.3 * i)
    iron_ = m.copy()
    for t in (-0.66, -0.8):
        iron_.ring(grip + (0, t, 0), (0, 1, 0.05), 0.158, 0.02, squash=1.7)
    m.f = iron_.f
    ms = iron(m.mesh(), "4d4846", amount=0.35, seed=12, scale=0.7).finish(ground=0, edge=0.3)
    beast.part(ms, 1100, bone="handR", reach=0.012, soften=1)
    rs = rock.mesh()
    grit = noise(rs.P, 42, 3, 2)
    rs.push(0.0022 * grit + 0.004 * noise(rs.P, 13, 2, 7))
    rs.fill("4b4544", 0.8).shade((0.9 + 0.35 * grit + 0.2 * noise(rs.P, 9, 2, 1))[:, None])
    c_ = rs.bend(3)
    rs.tint("a89e95", np.clip(c_, 0, 1) * 0.75)
    heat(rs, np.clip(-c_ * 1.4, 0, 1) * step(-(rs.P - grip)[:, 1], 0.6, 0.85) * 0.8 + step(-(rs.P - grip)[:, 1], 0.92, 1.12) * (0.25 + 0.5 * grit))
    rs.finish(ground=0, edge=0.2)
    beast.part(rs, 1500, bone="handR", reach=0.015, soften=1)
    # The fire he holds, built upright and laid out of the palm, which faces inward.
    hand_fire(beast, b)
    return beast.build(1280)


def lord_rock(j):
    def rule(P, W, names):
        W = np.zeros_like(W)
        high = P[:, 2] > 1
        for s_, k_ in (("L", 1), ("R", -1)):
            on = P[:, 0] * k_ > 0
            W[:, names.index("clav" + s_)] = high * on
            toe = step(P[:, 1], j["ball"][1] + 0.03, j["ball"][1] - 0.05)
            W[:, names.index("toes" + s_)] = ~high * on * toe
            W[:, names.index("ankle" + s_)] = ~high * on * (1 - toe)
        return W

    return rule


def lord_head(beast, b, j):
    """A stern old face hewn from rock, crowned by the broken rim of a crater."""
    P, F = base_mesh("GEO-head_sculpting_realistic", 1)
    P = P - (0, -0.06, 0.29)
    # Stronger bones: heavy brow, hollow cheeks, broad jaw, a longer nose.
    x, y, z = P.T.copy()
    front = step(y, 0.02, -0.06)
    P[:, 1] -= 0.016 * front * np.exp(-(((z - 0.032) / 0.016) ** 2)) * step(np.abs(x), 0.075, 0.05)
    P[:, 1] -= 0.012 * front * np.exp(-((x / 0.012) ** 2) - (((z + 0.015) / 0.03) ** 2))
    P[:, 0] *= 1 + 0.16 * step(z, -0.05, -0.1) * step(z, -0.19, -0.13) - 0.1 * front * np.exp(-(((z + 0.05) / 0.022) ** 2))
    P[:, 1] -= 0.02 * front * step(z, -0.09, -0.125) * step(z, -0.17, -0.13)
    keep = 1.62
    h = Sculpt((-0.26, -0.28, -0.24), (0.26, 0.26, 0.36), 0.0033)
    h.solid(P * keep, F)
    h.f = np.maximum(h.f, h.field(lambda x, y, z: -0.215 - z + 0.0 * x))
    h.f = np.maximum(h.f, h.field(lambda x, y, z: np.sqrt(x * x + (y - 0.02) ** 2) - 0.2))
    E = V((0.0357, -0.0687, 0.0077)) * keep
    # Frown and sunken eyes.
    h.limb([(0.012, -0.2, 0.048), (0.05, -0.198, 0.062), (0.108, -0.145, 0.075)], (0.013, 0.021, 0.015), k=0.016, m=True)
    h.ball(E + (0, -0.018, 0.0), (0.026, 0.02, 0.014), rot=(0, -10, 0), k=0.012, m=True, op="cut")
    h.line([(0.008, -0.208, 0.05), (0.012, -0.208, 0.085)], 0.007, 0.007, m=True)
    h.line([(0.03, -0.185, -0.04), (0.05, -0.165, -0.09), (0.052, -0.15, -0.14)], 0.009, 0.008, m=True)
    h.line([(0.05, -0.15, -0.02), (0.095, -0.1, -0.05)], 0.012, 0.007, m=True)
    h.limb([(-0.045, -0.2, -0.152), (0, -0.215, -0.143), (0.045, -0.2, -0.152)], (0.004, 0.008, 0.004), k=0.006, op="cut")
    # Crater rim for a crown.
    g = np.random.default_rng(3)
    for i in range(19):
        t = i * 2 * np.pi / 19
        o = V((np.cos(t) * 0.128, np.sin(t) * 0.15 + 0.025, 0))
        L = 0.07 + 0.12 * g.random() ** 1.5 + 0.045 * (np.cos(t - 0.5) > 0.3)
        lean = V((np.cos(t) * 0.3, np.sin(t) * 0.35 + 0.1, 1))
        column(h, o + (0, 0, 0.1), o + (0, 0, 0.12) + lean * L, g.uniform(0.022, 0.031), k=0.004, spin=t)
    hs = h.mesh()
    P = hs.P.copy()
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    crown = step(z, 0.11, 0.135) * step(np.hypot(P[:, 0], (y - 0.025) * 0.87), 0.09, 0.105)
    bowl = step(z, 0.1, 0.13) * (1 - crown) * step(hs.N[:, 2], 0.2, 0.6)
    eye = hs.near([E + (0, -0.02, 0)], 0.04, 0.02, m=True)
    crust(hs, 21, np.clip(0.7 * eye + step(ax, 0.07, 0.14) * step(z, 0.05, -0.1) * 0.6 + step(z, -0.13, -0.19) + 0.25 * noise(P, 9, 2, 4), 0, 1), 0.0045, 0.12, 8, None, "4a3f3b", "9d938a", 0.9)
    grit = noise(P, 60, 3, 1)
    hs.tint("4b4544", crown * 0.8).shade((1 + 0.25 * grit)[:, None])
    heat(hs, bowl * (0.75 + 0.4 * noise(P, 26, 2)) + hs.near([(0.03, -0.205, -0.152), (0, -0.215, -0.143)], 0.012, 0.004, m=True) * 0.6)
    hs.tint("140d0c", eye * 0.7)
    hs.finish(top=0.22, ground=0, edge=0.45, light="b3a89e")
    at = j["head"] + (0, -0.05, 0.17)
    out = lambda q: np.asarray(q, float) * 1.06 + at
    hs.P = out(hs.P)
    hs.h *= 1.06
    hs.normals()

    def rule(Q, W, names):
        q = (Q - at) / 1.06
        W = np.zeros_like(W)
        w = step(q[:, 2], -0.143, -0.153) * step(q[:, 1], -0.03, -0.08) * step(q[:, 2], -0.235, -0.2)
        nk = step(q[:, 2], -0.16, -0.21) * step(q[:, 1], -0.1, -0.02)
        W[:, names.index("jaw")], W[:, names.index("neck")] = w * (1 - nk), nk
        W[:, names.index("head")] = np.clip(1 - W.sum(1), 0, 1)
        return W

    beast.part(hs, 3600, rule=rule, bones=["head"], density=1.45, reach=0.01, soften=1)
    for x_ in (1, -1):
        c = (E + (0, 0.003, 0)) * (x_, 1, 1)
        Q, F2 = ico(c, 0.0235, 2)
        beast.bits(out(Q), F2, lambda k, c=c: k.fill("1a0a06", 0.2).light("ffc865", step((k.P - out(c))[:, 1], -0.008, -0.021)), "head", smooth=1)
    # A beard of fire along the jaw.
    f = Sculpt(at + (-0.24, -0.4, -0.62), at + (0.24, 0.1, 0.02), 0.0042)
    for i in range(13):
        u = (i - 6) / 6
        root = at + V((0.115 * np.sin(u * 1.45), -0.215 + 0.17 * abs(u) ** 1.7, -0.175 + 0.13 * abs(u) ** 1.6))
        L = (0.3 - 0.17 * abs(u) ** 1.2) * g.uniform(0.8, 1.15)
        w = V((u * 0.25 + g.normal(0, 0.12), -0.35 + 0.3 * abs(u), -1.0))
        f.limb([root + (0, 0.03, 0.02), root + w * L * 0.35, root + w * L * 0.7 + (g.normal(0, 0.02), 0.02, 0), root + w * L + (0, -0.02, 0)], (0.026, 0.031, 0.018, 0.002), k=0.018)
    fs = f.mesh()
    q = fs.P - at
    d = np.clip((-q[:, 2] - 0.12) / 0.36, 0, 1) + 0.1 * noise(fs.P, 22, 2)
    fs.fill("080302", 0.9)
    c = np.zeros((len(d), 3)) + rgb(FIRE[0])
    for col, lo, hi in ((FIRE[1], 0.02, 0.22), (FIRE[2], 0.3, 0.62), (FIRE[3], 0.7, 1.0)):
        w = step(d, lo, hi)[:, None]
        c = c + (rgb(col) - c) * w
    fs.glow = c * 0.6

    def flow_(Q, W, names):
        W = np.zeros_like(W)
        u = step(Q[:, 2], 2.2, 2.08), step(Q[:, 2], 2.08, 1.95)
        W[:, names.index("beard2")] = u[1]
        W[:, names.index("beard1")] = u[0] * (1 - u[1])
        W[:, names.index("jaw")] = 1 - W.sum(1)
        return W

    beast.part(fs, 1100, coat(grain=0.0), rule=flow_, bones=["jaw"], density=0.5, reach=0.015, soften=1)


def lord_cloth(beast, b, j, body):
    """Cloak and loin cloth: heavy felt, hung in folds, burning along the hem."""

    def sheet_(name, bones_, width, top, length, y_of, folds, seed, tris, gap=0.0):
        nu, nv = 150, 260
        u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        w = np.interp(v, (0, 0.25, 1), width)
        fold = np.sin(u * folds * np.pi + 1.3 * np.sin(v * 3 + u * 2)) * np.interp(v, (0, 0.3, 1), (0.012, 0.035, 0.06)) * (width[2] / 0.5)
        X, Z = u * w, top - v * length
        Y = y_of(v, u) + fold
        P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        # Eaten away from below, with holes.
        rag = v.ravel() * length + 0.2 * noise(P * (1, 0.2, 0.5), 5, 3, seed) + 0.07 * noise(P, 21, 2, seed + 1)
        hole = noise(P * (1, 0.3, 0.8), 6.5, 2, seed + 5) - np.interp(v.ravel(), (0, 0.45, 1), (0.95, 0.75, 0.42))
        left = np.minimum(length * 0.9 - rag, -hole * 0.12)
        i = np.arange(nu * nv).reshape(nu, nv)
        Q = np.column_stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()])
        Q = Q[(left[Q] > 0).all(1)]
        used = np.unique(Q)
        new = np.full(len(P), -1)
        new[used] = np.arange(len(used))
        k = Skin(P[used], new[Q if top > 1.5 else Q[:, ::-1]], 0.006, flip=False)
        left = left[used]
        weave = noise(k.P, 170, 2, seed) + 0.6 * noise(k.P * (1, 1, 0.08), 80, 2, seed)
        c = np.clip(-k.blur(fold.ravel()[used], 1) / 0.05, -1, 1)
        k.fill("54201a", 0.92).shade((0.95 + 0.2 * weave + 0.38 * c)[:, None])
        k.tint("241715", step(noise(k.P, 4, 3, seed + 3), 0.0, 0.5) * 0.7)
        ash = step(left + 0.02 * noise(k.P, 40, 2), 0.13, 0.03)
        k.tint("171111", ash).tint("9b9189", step(left, 0.018, 0.006) * 0.6)
        heat(k, step(left + 0.012 * noise(k.P, 60, 2), 0.05, 0.022) * step(left, 0.004, 0.014) * (0.75 + 0.5 * noise(k.P, 25, 2, 4)))
        k.finish(top=0.0, ground=0, edge=0.15)

        def rule(R, W, names):
            W = np.zeros_like(W)
            d = np.stack([path_distance([b[n][1], b[n][2]], *R.T)[0] for n in bones_], 1)
            w_ = 1 / (d + 0.02) ** 3
            w_ = w_ / w_.sum(1)[:, None]
            for i_, n in enumerate(bones_):
                W[:, names.index(n)] += w_[:, i_]
            pin = step(R[:, 2], top - 0.16, top - 0.02)
            W *= (1 - pin)[:, None]
            W[:, names.index("chest" if top > 1.5 else "pelvis")] += pin
            return W

        beast.part(k, tris, rule=rule, bones=[bones_[0]], reach=0.012, soften=0, density=0.7)

    sheet_("cloak", [f"cloak{i}{n}" for i in range(3) for n in range(4)], (0.36, 0.42, 0.62), 2.06, 1.95, lambda v, u: 0.2 + 0.34 * v**0.8 - 0.1 * u * u * (1 - 0.6 * v), 5.0, 3, 2600)
    sheet_("front", ["pelvis", "thighL", "thighR"], (0.13, 0.15, 0.2), 1.42, 0.86, lambda v, u: -0.215 - 0.05 * np.sin(v * 2.2) + 0.03 * u * u, 2.4, 8, 700)


def hand_fire(beast, b):
    at = b["fire1"][1]
    keep = beast.bones
    names = ("fire1", "fire2", "fire3")
    hs = [(0.0, 0.1), (0.1, 0.22), (0.22, 0.4)]
    beast.bones = {**keep, **{n: (keep[n][0], at + V((0, 0, a)), at + V((0, 0, c))) for n, (a, c) in zip(names, hs)}}
    flame(beast, at - (0, 0, 0.05), 0.5, 0.12, names, seed=5, tongues=9, tris=1000)
    p = beast.parts[-1]
    beast.bones = keep
    R = np.array(turn(0, -90, 0))
    up = p["rule"]
    p["rule"] = lambda Q, W, all_: up((Q - at) @ R + at, W, all_)
    for o in (p["high"], p["low"]):
        o.data.transform(Matrix.Translation(at) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(-at))


def lord_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    b = lord_bones()
    loose = {"beard1": (240, 18), "beard2": (130, 13), "fire1": (420, 26), "fire2": (200, 18), "fire3": (110, 13)}
    for i in range(3):
        loose.update({f"cloak{i}0": (300, 26, 0.35), f"cloak{i}1": (240, 23, 0.6), f"cloak{i}2": (200, 20, 0.7), f"cloak{i}3": (170, 18, 0.7)})
    m = Motion(rig, body, b, LIMBS, loose=loose, stance={
        "root": k(0, 0.02, -0.07), "spine": (3, 0, 0), "chest": (2, 0, 6), "neck": (6, 0, -2), "head": (2, 0, -4),
        "upperL": (-30, -14, 0), "lowerL": (-68, 0, 0), "handL": (-8, 84, 0), "upperR": (6, 18, 0), "lowerR": (-26, 0, 0), "handR": (30, 0, 0), "footL": k(0.05, -0.15, 0), "footR": k(-0.06, 0.12, 0),
    })
    burn = flicker(("fire1", "fire2", "fire3"), 0.1)
    burn.update({q: v for q, v in flicker(("beard1", "beard2"), 0.6, 0.7).items()})
    air = {f"cloak{i}{n}": wave((3 + 1.5 * n, 0, 2), 1 + (n > 1), 0.15 * i - 0.13 * n) for i in range(3) for n in range(4)}
    m.clip("idle", {
        **burn, **air,
        "root": lambda t: k(0.018, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.012) * np.sin(4 * np.pi * t / 3), "root_r": wave((0, 1, 1), 1),
        "spine": wave((1.4, 0, 0), 2, 0.1), "chest": wave((1.8, 0, 1.5), 2, 0.15), "s:chest": wave((0.014, 0, 0.018), 2, 0.1), "head": wave((1.5, 2, 5), 1, 0.35), "jaw": wave((2, 0, 0), 2, 0.2),
        "upperL": wave((3, 0, 2), 1, 0.2), "lowerL": wave((4, 0, 0), 1, 0.35), "fingersL": wave((0, 8, 0), 2, 0.2), "upperR": wave((2.5, 1, 0), 1, 0.4), "handR": wave((4, 0, 0), 1, 0.55),
    })
    m.clip("attack", {
        **burn,
        "root": [(0.24, k(0, 0.12, 0.03)), (0.45, k(0, -0.32, -0.14)), (0.58, k(0, -0.34, -0.18)), (0.74, k(0, -0.14, -0.05))],
        "root_r": [(0.24, (-7, 0, -20)), (0.45, (9, 0, 14)), (0.58, (11, 0, 18))], "spine": [(0.24, (-9, 0, -12)), (0.45, (13, 0, 10)), (0.6, (15, 0, 12))], "chest": [(0.24, (-10, 0, -20)), (0.44, (13, 0, 18)), (0.6, (14, 0, 24))],
        "neck": [(0.45, (-8, 0, -8))], "head": [(0.24, (8, 0, 24)), (0.45, (-10, 0, -14)), (0.6, (-10, 0, -20))], "jaw": [(0.3, (4, 0, 0)), (0.44, (16, 0, 0)), (0.62, (10, 0, 0))],
        "upperR": [(0.13, (20, 16, 0)), (0.27, (-120, 30, 0)), (0.35, (-134, 22, 0)), (0.45, (-74, -8, 0)), (0.57, (-34, -14, 0)), (0.74, (0, 0, 0))],
        "lowerR": [(0.24, (-34, 0, 0)), (0.35, (-44, 0, 0)), (0.45, (12, 0, 0)), (0.58, (14, 0, 0))], "handR": [(0.27, (-34, 0, 0)), (0.36, (-36, 0, 0)), (0.45, (30, 0, 0)), (0.6, (4, 0, 0))],
        "upperL": [(0.24, (-20, -6, 0)), (0.45, (40, -26, 0)), (0.6, (42, -28, 0))],
        "footR": [(0.22, (0, 0, 0)), (0.33, k(0, -0.24, 0.15)), (0.43, k(0, -0.44, 0)), (0.62, k(0, -0.44, 0)), (0.76, k(0, -0.18, 0.08)), (0.88, (0, 0, 0))],
    })
    # Fire blast: gathers the fire to his chest, swells, and throws his palm out.
    m.clip("special", {
        **burn,
        "s:fire1": [(0.2, (0.2, 0.2, 0.2)), (0.5, (0.9, 0.7, 0.9)), (0.62, (1.3, 0.9, 1.3)), (0.7, (1.7, 1.5, 1.7)), (0.82, (1.4, 1.5, 1.4)), (1.0, (0.2, 0.1, 0.2))],
        "root": [(0.3, k(0, 0.14, -0.04)), (0.54, k(0, 0.17, 0.0)), (0.7, k(0, -0.36, -0.12)), (0.86, k(0, -0.38, -0.14)), (1.02, k(0, -0.14, -0.05))],
        "root_r": [(0.3, (-4, 0, 22)), (0.54, (-9, 0, 30)), (0.7, (7, 0, -22)), (0.88, (8, 0, -26))], "spine": [(0.3, (4, 0, 8)), (0.54, (-12, 0, 12)), (0.7, (10, 0, -10))], "chest": [(0.3, (8, 0, 12)), (0.54, (-14, 0, 18)), (0.7, (10, 0, -18)), (0.88, (11, 0, -20))],
        "s:spine": [(0.3, (0, 0, 0)), (0.56, (0.1, 0, 0.12)), (0.68, (-0.03, 0, -0.03))],
        "neck": [(0.3, (12, 0, -8)), (0.54, (-6, 0, -16)), (0.7, (-6, 0, 14))], "head": [(0.3, (14, 0, -10)), (0.54, (-14, 0, -26)), (0.7, (-6, 0, 22)), (0.88, (-4, 0, 24))], "jaw": [(0.3, (0, 0, 0)), (0.56, (10, 0, 0)), (0.68, (26, 0, 0)), (0.9, (22, 0, 0))],
        "upperL": [(0.3, (-14, 12, 0)), (0.54, (42, 6, 0)), (0.62, (30, 6, 0)), (0.7, (-58, 12, 0)), (0.88, (-56, 12, 0))],
        "lowerL": [(0.3, (-38, 0, 0)), (0.54, (-52, 0, 0)), (0.7, (60, 0, 0)), (0.88, (56, 0, 0))],
        "handL": [(0.3, (0, 0, 0)), (0.54, (0, -30, 0)), (0.7, (-60, -84, 0)), (0.88, (-60, -84, 0))],
        "upperR": [(0.3, (14, 14, 0)), (0.54, (-14, 26, 0)), (0.7, (44, 26, 0)), (0.88, (46, 28, 0))],
        "footL": [(0.44, (0, 0, 0)), (0.58, k(0, -0.24, 0.17)), (0.69, k(0, -0.44, 0)), (0.92, k(0, -0.44, 0)), (1.05, k(0, -0.2, 0.09)), (1.16, (0, 0, 0))],
    })
    hurt(m, s, 0.55, burn)
    dodge(m, s, 0.24, burn)
    dim = {q: [(0.3, (0, 0, 0)), (0.8, (-0.6, -0.6, -0.6)), (1.0, (-0.75, -0.75, -0.75))] for q in ("s:fire1", "s:fire2", "s:fire3")}
    fall(m, s, 1.3, 0.34, {**burn, **dim}, lay={"handR": (72, 0, 0), "handL": (0, 70, 0)})
    return m


if __name__ == "__main__":
    paint.reset()
    rigs = []
    kit = source_of(biped_bones, hand, claws, along, paths, strap, iron, flame, flesh, heat, crust, column, stiff)

    def monster(name, make, motion, size, yaw, *extra):
        if ONLY and name not in ONLY:
            return
        rig, body = cached(name, make, source_of(make, *extra) + kit)
        m = motion(rig, body)
        # He towers over the party.
        rig.scale = (1.06,) * 3 if name == "lord" else (1, 1, 1)
        rigs.append(rig)
        tall, head, near = size
        views(m, name, tall, head, near)
        film(m, name, tall, yaw)

    monster("imp", make_imp, imp_motion, (1.4, (0, -0.32, 1.02), 0.75), 40, repr(IMP), imp_bones)
    monster("hound", make_hound, lambda r, y: pack.wolf_motion(r, y, pack.wolf_bones(**HOUND), HOUND["s"]), (1.55, (0, -1.05, 1.2), 0.95), 60, hound_head, pack.wolf_bones, pack.wolf_body, pack.wolf_claws, repr(HOUND))
    monster("guard", make_guard, guard_motion, (2.2, (0, -0.2, 1.68), 1.1), 40, slag_paint, repr(SLAG))
    monster("lord", make_lord, lord_motion, (3.0, (0, -0.25, 2.3), 1.3), 40, lord_bones, lord_rock, lord_head, lord_cloth, hand_fire, Resample, repr(LORD))
    tick("pictures")
    if not ONLY:
        publish("creatures/0", rigs, os.path.join(OUT, "creatures", "0.glb"), 0.78)
