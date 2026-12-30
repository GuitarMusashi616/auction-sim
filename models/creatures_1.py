"""Monsters of the Howling Burrows: dire wolf, bark warden, torch kobold, the Old Alpha."""

import inspect, os, sys
import numpy as np
import paint, beasts
from beasts import *
from motion import Motion, wave, publish
import kin
from kin import *

ONLY = os.environ.get("ONLY", "").split()
DRAFT = os.environ.get("DRAFT", "")
V = np.array


# ---------------------------------------------------------------- wolves
# Joints on the monster's left, which is +x.
def wolf_bones(s=1.0, hunch=0.0):
    up = V((0, 0, hunch))
    line = lambda *p: V(p) * s
    pelvis, loin, chest = line(0, 0.42, 0.9), line(0, 0.2, 0.96), line(0, -0.06, 0.97) + up * 0.5
    neck, neck2, head = line(0, -0.36, 1.03) + up, line(0, -0.52, 1.13) + up, line(0, -0.66, 1.2) + up * 0.7
    b = {
        "pelvis": (None, pelvis, line(0, 0.58, 0.88)),
        "loin": ("pelvis", pelvis, loin),
        "waist": ("loin", loin, chest),
        "chest": ("waist", chest, neck),
        "neck": ("chest", neck, neck2),
        "neck2": ("neck", neck2, head),
        "head": ("neck2", head, line(0, -0.95, 1.16) + up * 0.7),
        "jaw": ("head", line(0, -0.69, 1.14) + up * 0.7, line(0, -0.9, 1.06) + up * 0.7),
        "tail1": ("pelvis", line(0, 0.58, 0.92), line(0, 0.72, 0.84)),
        "tail2": ("tail1", line(0, 0.72, 0.84), line(0, 0.83, 0.7)),
        "tail3": ("tail2", line(0, 0.83, 0.7), line(0, 0.89, 0.53)),
        "tail4": ("tail3", line(0, 0.89, 0.53), line(0, 0.93, 0.36)),
    }
    for side, x in (("L", 1), ("R", -1)):
        q = lambda *p: V(p) * s * (x, 1, 1)
        b["ear" + side] = ("head", q(0.065, -0.6, 1.285) + up * 0.7, q(0.095, -0.585, 1.42) + up * 0.7)
        b["scapula" + side] = ("chest", q(0.1, -0.2, 1.05) + up, q(0.15, -0.38, 0.77))
        b["arm" + side] = ("scapula" + side, q(0.15, -0.38, 0.77), q(0.165, -0.2, 0.57))
        b["fore" + side] = ("arm" + side, q(0.165, -0.2, 0.57), q(0.16, -0.27, 0.23))
        b["paw" + side] = ("fore" + side, q(0.16, -0.27, 0.23), q(0.16, -0.34, 0.06))
        b["toes" + side] = ("paw" + side, q(0.16, -0.34, 0.06), q(0.165, -0.46, 0.03))
        b["thigh" + side] = ("pelvis", q(0.11, 0.42, 0.84), q(0.165, 0.26, 0.54))
        b["shin" + side] = ("thigh" + side, q(0.165, 0.26, 0.54), q(0.155, 0.56, 0.33))
        b["hock" + side] = ("shin" + side, q(0.155, 0.56, 0.33), q(0.155, 0.49, 0.065))
        b["pads" + side] = ("hock" + side, q(0.155, 0.49, 0.065), q(0.16, 0.37, 0.03))
    return b


WOLF_LIMBS = {
    **{"front" + s: ("arm" + s, "fore" + s, "paw" + s, "toes" + s) for s in "LR"},
    **{"hind" + s: ("thigh" + s, "shin" + s, "hock" + s, "pads" + s) for s in "LR"},
}
HEAD = dict(at=(0, -0.7, 1.215), rot=(9, 0, 0))


def wolf_body(b, s=1.0, voxel=0.0042):
    """Muscle and bone under the coat."""
    J = lambda n, e=0: b[n][1 + e]
    a = Sculpt((-0.36 * s, -0.86 * s, -0.01), (0.36 * s, 1.06 * s, 1.5 * s), voxel)
    r = lambda *v: V(v) * s
    # Rib cage, keel, belly tuck, croup.
    a.limb([J("pelvis") + r(0, 0.12, -0.02), J("pelvis"), J("loin"), J("chest"), J("neck") + r(0, 0.08, -0.05)], r(0.12, 0.15, 0.142, 0.175, 0.185), k=0.05 * s)
    a.ball(J("chest") + r(0, -0.06, -0.13), r(0.195, 0.31, 0.24), rot=(-8, 0, 0), k=0.07 * s)
    a.ball(J("chest") + r(0, -0.14, 0.09), r(0.12, 0.2, 0.12), rot=(14, 0, 0), k=0.09 * s)
    a.ball(J("chest") + r(0, -0.3, -0.18), r(0.15, 0.15, 0.2), k=0.08 * s)
    a.ball(J("loin") + r(0, 0.02, -0.07), r(0.115, 0.22, 0.13), rot=(10, 0, 0), k=0.07 * s)
    # Withers and neck, deep and arched.
    a.limb([J("chest") + r(0, 0, 0.07), J("neck") + r(0, 0.1, 0.06), J("neck2") + r(0, 0.05, 0.03)], r(0.09, 0.125, 0.105), k=0.08 * s)
    a.limb([J("neck") + r(0, 0.02, -0.08), J("neck2") + r(0, 0, -0.03), J("head") + r(0, 0.03, -0.01)], r(0.2, 0.18, 0.15), k=0.08 * s)
    for x in (1,):
        sc, sh, el, wr, kn, toe = J("scapulaL"), J("armL"), J("foreL"), J("pawL"), J("toesL"), J("toesL", 1)
        a.limb([sc + r(-0.01, 0.02, 0.02), sc + r(0.03, -0.06, -0.12), sh + r(0.005, 0.03, 0.02)], r(0.075, 0.11, 0.108), k=0.06 * s, m=True, flat=((1, 0, 0), 0.75))
        a.limb([sh + r(0, -0.02, 0.02), sh + (el - sh) * 0.5 + r(0.012, 0.03, 0.02), el + r(0, 0.01, 0.01)], r(0.104, 0.108, 0.07), k=0.05 * s, m=True, flat=((1, 0, 0), 0.8))
        a.ball(sh + (el - sh) * 0.45 + r(0.035, 0.05, 0.02), r(0.05, 0.07, 0.11), rot=(-38, 0, 0), k=0.03 * s, m=True)
        a.ball(el + (wr - el) * 0.25 + r(0.018, -0.03, 0), r(0.04, 0.045, 0.1), k=0.03 * s, m=True)
        a.ball(el + r(0, 0.045, 0.02), r(0.028, 0.035, 0.04), k=0.03 * s, m=True)
        a.limb([el, el + (wr - el) * 0.35 + r(0.006, -0.012, 0), wr + r(0, 0.004, 0.03), wr], r(0.068, 0.067, 0.045, 0.049), k=0.03 * s, m=True)
        a.limb([wr, kn + r(0, 0.005, 0.02)], r(0.047, 0.046), k=0.025 * s, m=True, n=1)
        th, k2, hk, bl, t2 = J("thighL"), J("shinL"), J("hockL"), J("padsL"), J("padsL", 1)
        a.limb([th + r(0, 0.03, 0.04), th + (k2 - th) * 0.45 + r(0.02, 0.055, 0), k2 + r(0, 0.025, 0.02)], r(0.13, 0.135, 0.082), k=0.07 * s, m=True, flat=((1, 0, 0), 0.72))
        a.ball(th + r(0.015, 0.1, -0.06), r(0.065, 0.085, 0.14), rot=(18, 0, 0), k=0.06 * s, m=True)
        a.limb([k2 + r(0, 0, 0.01), k2 + (hk - k2) * 0.4 + r(0, 0.018, 0.012), hk + r(0, -0.01, 0.015)], r(0.078, 0.064, 0.037), k=0.035 * s, m=True)
        # Heel tendon.
        a.limb([k2 + (hk - k2) * 0.45 + r(0, 0.05, 0.035), hk + r(0, 0.022, 0.035), hk + r(0, 0.012, -0.03)], r(0.024, 0.021, 0.03), k=0.03 * s, m=True)
        a.limb([hk, bl + r(0, 0.01, 0.02)], r(0.039, 0.04), k=0.02 * s, m=True, n=1)
        # Four toes to a foot, the middle pair ahead.
        for base, tip, w in ((kn, toe, 1.42), (bl, t2, 1.26)):
            a.ball(base + r(0, -0.015, -0.016), r(0.05 * w, 0.055, 0.036), k=0.02 * s, m=True)
            for i, dx in enumerate((-0.044, -0.0155, 0.0155, 0.044)):
                out = 0.0 if i in (1, 2) else 0.026
                c = base + r(dx * w * 0.75, -0.02, -0.005)
                e = base + r(dx * w * 1.12, -0.088 + out, -0.026)
                a.limb([c, c * 0.45 + e * 0.55 + r(0, 0, 0.017), e], r(0.024, 0.028, 0.022), k=0.012 * s, m=True)
    a.limb([J("tail1") + r(0, -0.05, 0), J("tail2"), J("tail3"), J("tail4"), J("tail4", 1)], r(0.06, 0.066, 0.076, 0.062, 0.014), k=0.04 * s)
    return a


def wolf_claws(beast, b, s, color="1d1815", tip="6a5a48"):
    for foot, bone, w in (("toes", "toes", 1.42), ("pads", "pads", 1.26)):
        for side, x in (("L", 1), ("R", -1)):
            base = b[foot + side][1]
            for i, dx in enumerate((-0.044, -0.0155, 0.0155, 0.044)):
                out = 0.0 if i in (1, 2) else 0.026
                e = base + V((dx * w * 1.12, -0.096 + out, -0.022)) * s
                P, F, T = horn([e, e + V((0, -0.026, -0.004)) * s, e + V((0, -0.046, -0.026)) * s], V((0.0125, 0.0095, 0.001)) * s, 6, 2)
                beast.bits(P, F, lambda k, e=e: k.fill(color, 0.35).tint(tip, step(np.linalg.norm(k.P - e, axis=1), 0.015 * s, 0.05 * s)), bone + side)


COAT = [
    ((0, -0.95, 1.2), (0, 1, 0.15)),
    ((0.05, -0.75, 1.3), (0.1, 1, 0.1)),
    ((0.12, -0.62, 1.15), (0.35, 1, -0.5)),
    ((0, -0.6, 0.98), (0.1, 0.3, -1)),
    ((0.1, -0.45, 1.1), (0.15, 1, -0.45)),
    ((0, -0.45, 0.8), (0.15, 0.2, -1)),
    ((0, -0.3, 1.2), (0, 1, 0.0)),
    ((0, 0.1, 1.12), (0.05, 1, -0.12)),
    ((0.18, 0, 0.9), (0.05, 1, -0.45)),
    ((0.1, 0.05, 0.68), (0.0, 0.8, -0.7)),
    ((0, 0.5, 1.02), (0.05, 1, -0.4)),
    ((0.2, 0.45, 0.8), (0.05, 0.6, -1)),
    ((0.18, -0.35, 0.75), (0.05, 0.5, -1)),
    ((0.16, -0.24, 0.4), (0.05, 0.25, -1)),
    ((0.16, 0.45, 0.45), (0.05, 0.6, -0.8)),
    ((0.15, 0.52, 0.2), (0.05, 0.1, -1)),
    ((0, 0.75, 0.8), (0.0, 0.7, -0.8)),
    ((0, 0.9, 0.5), (0.0, 0.25, -1)),
]


def wolf_fur(sk, b, s, pal, seed=1, hunch=0.0):
    """Clumped coat: relief, then color from saddle to belly."""
    guides = [(V(p) * s + (0, 0, hunch * (p[1] < 0.1) * (p[2] > 0.8)), d) for p, d in COAT]
    P = sk.P.copy()
    y, z, x = P[:, 1] / s, P[:, 2] / s, np.abs(P[:, 0]) / s
    D = flow(sk, guides)
    # Long on the neck, back edge of the thigh and tail, short on the legs.
    neck = step(y, -0.02, -0.42) * step(z, 0.62, 0.86)
    tail = step(y, 0.62, 0.76) * step(z, 0.2, 0.34)
    legs = step(z, 0.62, 0.42) * (1 - tail)
    feet = step(z, 0.2, 0.08) * (1 - tail)
    long_ = (0.1 + 0.075 * neck + 0.05 * tail - 0.045 * legs - 0.03 * feet) * s
    wide = long_ * 0.2 + 0.005 * s
    tick('coat')
    roots = scatter(sk, wide * 1.15, seed=seed)
    tick(f'{len(sk.P)} points, {len(roots)} locks')
    rel, along, strand, ident = shingles(sk, roots, D, long_, wide, seed=seed, sway=0.22)
    tick('laid')
    fine = streaks(P, D, 150 / s, 0.05 * s, seed)
    depth = (0.014 + 0.016 * neck + 0.009 * tail - 0.0085 * legs) * s * (1 - 0.8 * feet)
    sk.push(depth * (rel - 0.55) + 0.0022 * s * strand * rel * (1 - feet) + 0.0012 * s * fine)
    n = noise(P, 5 / s, 3, seed)
    back = step(z + 0.05 * n + 0.18 * neck, 0.86, 1.05) * step(y, -1.0, -0.7)
    belly = step(sk.blur(sk.N[:, 2], 10), -0.1, -0.75) * step(z, 0.4, 0.6)
    sk.fill(pal["mid"], 0.86)
    sk.tint(pal["dark"], back * 0.92)
    sk.tint(pal["dark"], step(y + n * 0.05, 0.6, 0.85) * step(z, 0.62, 0.4) * 0.9)
    sk.tint(pal["warm"], (0.35 + 0.65 * step(noise(P, 3.1 / s, 2, seed + 5), -0.2, 0.4)) * 0.75 * (1 - back))
    sk.tint(pal["pale"], np.maximum(belly, step(z, 0.95, 0.75) * step(y, -0.3, -0.5) * 0.7 * step(x, 0.16, 0.05)))
    sk.tint(pal["pale"], legs * 0.3)
    sk.tint(pal["pale"], legs * step(sk.N[:, 0] * np.sign(P[:, 0]), 0.1, -0.7) * 0.7)
    sk.tint(pal["dark"], legs * step(sk.N[:, 1], -0.3, -0.9) * step(z, 0.12, 0.2) * 0.6)
    sk.shade((0.5 + 0.85 * along * rel + 0.3 * (ident - 0.5))[:, None])
    sk.shade((1 + 0.24 * strand * rel + 0.4 * fine)[:, None])
    sk.tint(pal["tip"], step(along, 0.55, 1) * (0.12 + 0.3 * back) * step(long_ / s, 0.06, 0.13))
    sk.finish(top=0.25, ground=0.35, span=0.55 * s, edge=0.18)
    return D


def wolf_head(pal, at, rot, s=1.0, seed=1, gape=13, scars=(), torn=False, voxel=0.0019):
    """Sculpts in its own frame, nose toward -Y, and returns the skin and the maps
    between that frame and the world."""
    a = Sculpt((-0.17, -0.33, -0.17), (0.17, 0.2, 0.27), voxel)
    a.ball((0, 0.02, 0.025), (0.08, 0.11, 0.07), k=0.02)
    a.limb([(0, 0.05, 0.015), (0, 0.17, -0.03)], (0.08, 0.05), k=0.05)
    a.limb([(0, -0.03, 0.045), (0, -0.1, 0.03), (0, -0.18, 0.012), (0, -0.262, 0.0)], (0.054, 0.045, 0.036, 0.03), k=0.03)
    a.limb([(0.018, -0.06, -0.005), (0.018, -0.15, -0.018), (0.012, -0.25, -0.02)], (0.05, 0.041, 0.033), k=0.025, m=True)
    a.ball((0.063, -0.03, -0.002), (0.03, 0.07, 0.036), rot=(8, 0, 14), k=0.035, m=True)
    a.ball((0.05, 0.04, 0.0), (0.05, 0.07, 0.07), k=0.04, m=True)
    # Brow, low toward the nose.
    a.limb([(0.012, -0.118, 0.034), (0.045, -0.094, 0.051), (0.08, -0.05, 0.061)], (0.014, 0.0195, 0.015), k=0.014, m=True)
    a.ball((0.05, -0.088, 0.026), (0.026, 0.021, 0.0165), rot=(0, -20, 30), k=0.012, m=True, op="cut")
    a.ball((0.0445, -0.082, 0.0265), 0.0165, k=0.0, m=True)
    a.line([(0.026, -0.112, 0.022), (0.045, -0.103, 0.0345), (0.068, -0.078, 0.04)], 0.007, -0.009, m=True)
    a.line([(0.026, -0.108, 0.02), (0.048, -0.1, 0.0125), (0.067, -0.076, 0.022)], 0.005, -0.006, m=True)
    # Snarl: folds climb the muzzle.
    for i in range(5):
        y = -0.135 - i * 0.024
        a.line([(0.008, y - 0.01, 0.04 - i * 0.006), (0.027, y, 0.026 - i * 0.004), (0.041 - i * 0.002, y + 0.016, 0.002 - i * 0.002)], 0.007, 0.0028, m=True)
        a.line([(0.008, y - 0.022, 0.04 - i * 0.006), (0.027, y - 0.012, 0.026 - i * 0.004), (0.041 - i * 0.002, y + 0.004, 0.002 - i * 0.002)], 0.007, -0.0035, m=True)
    a.line([(0, -0.02, 0.1), (0, -0.09, 0.066), (0, -0.14, 0.047)], 0.01, 0.006)
    # Nose.
    a.ball((0, -0.272, 0.006), (0.0205, 0.0165, 0.0165), k=0.008)
    a.ball((0.0105, -0.286, 0.003), (0.0058, 0.009, 0.005), rot=(0, 25, -20), k=0.004, m=True, op="cut")
    a.line([(0.018, -0.279, -0.002), (0.022, -0.27, 0.002)], 0.004, 0.005, m=True, taper=False)
    a.line([(0, -0.293, 0.012), (0, -0.289, -0.012), (0, -0.281, -0.03)], 0.003, 0.004)
    # Upper lip curls off the teeth.
    a.limb([(0.012, -0.262, -0.021), (0.03, -0.225, -0.025), (0.042, -0.16, -0.026), (0.053, -0.09, -0.042), (0.052, -0.045, -0.066)], (0.012, 0.013, 0.014, 0.016, 0.014), k=0.012, m=True)
    upper = a
    # Lower jaw swings about its hinge.
    hinge = V((0, -0.01, -0.045))
    j = Sculpt((-0.17, -0.33, -0.17), (0.17, 0.2, 0.27), voxel)
    j.place(hinge, (gape, 0, 0))
    j.limb([(0.05, 0.015, -0.012), (0.045, -0.07, -0.022), (0.033, -0.15, -0.024), (0.014, -0.222, -0.017)], (0.03, 0.024, 0.0185, 0.016), k=0.012, m=True)
    j.limb([(0, 0.02, -0.03), (0, -0.09, -0.036), (0, -0.2, -0.026)], (0.035, 0.028, 0.02), k=0.03)
    j.limb([(0.05, -0.04, 0.0), (0.041, -0.11, -0.002), (0.028, -0.18, -0.001), (0.012, -0.226, 0.001)], (0.009, 0.0085, 0.008, 0.009), k=0.008, m=True)
    j.box((0, -0.12, 0.018), (0.026, 0.115, 0.02), bevel=0.012, k=0.012, op="cut")
    # Mouth: hollow between the jaws, closed at the back.
    a.limb([(0, -0.055, -0.052), (0, -0.14, -0.05), (0, -0.25, -0.056)], (0.034, 0.029, 0.021), k=0.008, op="cut", flat=((0, 0, 1), 0.9))
    a.join(j, 0.012)
    # Tongue.
    a.place(hinge, (gape - 3, 0, 0))
    a.limb([(0, -0.02, -0.008), (0, -0.1, 0.004), (0, -0.17, 0.004), (0, -0.205, -0.002)], (0.024, 0.024, 0.021, 0.013), k=0.006, flat=((0, 0, 1), 0.42))
    a.line([(0, -0.05, 0.016), (0, -0.2, 0.008)], 0.004, 0.004)
    a.place()
    # Ears, cupped forward.
    ear = [(0.064, 0.045, 0.06), (0.092, 0.05, 0.105), (0.115, 0.04, 0.155), (0.123, 0.034, 0.176)]
    a.limb(ear, (0.044, 0.039, 0.017, 0.004), k=0.02, m=True, flat=((0.35, -1, 0.1), 0.5))
    a.limb([p + V((0.006, -0.021, 0.0)) for p in V(ear)], (0.03, 0.026, 0.008, 0.001), k=0.006, m=True, flat=((0.35, -1, 0.1), 0.6), op="cut")
    if torn:
        a.ball((0.135, 0.03, 0.2), (0.035, 0.05, 0.028), rot=(0, 30, 0), k=0.003, op="cut")
        a.ball((0.052, 0.03, 0.165), (0.016, 0.05, 0.012), rot=(0, -20, 0), k=0.003, op="cut")
        a.ball((-0.13, 0.03, 0.228), (0.05, 0.06, 0.05), k=0.003, op="cut")
    for pts in scars:
        a.line(pts, 0.007, 0.0065)
        for off in (-0.009, 0.009):
            a.line([V(p) + (off, 0, 0) for p in pts], 0.005, -0.003)
    sk = a.mesh()
    P = sk.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    guides = [
        ((0, -0.24, 0.03), (0, 1, 0.1)),
        ((0.03, -0.18, 0.0), (0.2, 1, -0.05)),
        ((0, -0.09, 0.07), (0.05, 1, 0.5)),
        ((0.07, -0.03, 0.06), (0.5, 1, 0.5)),
        ((0.09, 0.0, 0.0), (0.5, 1, -0.3)),
        ((0.06, 0.03, -0.06), (0.5, 0.8, -0.7)),
        ((0, 0.05, 0.1), (0.0, 1, 0.1)),
        ((0.09, 0.05, 0.16), (0.2, 0.1, 1)),
        ((0.02, -0.15, -0.1), (0.1, 1, -0.2)),
        ((0, -0.02, -0.12), (0.0, 1, -0.3)),
    ]
    D = flow(sk, guides)
    # What is not fur: nose, lips, mouth, eyes.
    ax = (P - hinge) @ np.array(turn(gape, 0, 0))
    inside = step(x, 0.05, 0.036) * step(z, -0.012, -0.024) * step(y, -0.285, -0.262) * (ax[:, 2] > -0.017) * (y < -0.02)
    inside = sk.blur(inside.astype(float), 2)
    gum = sk.near([(0.01, -0.262, -0.036), (0.028, -0.22, -0.042), (0.04, -0.16, -0.041), (0.049, -0.09, -0.048)], 0.017, 0.008, m=True)
    jaw = V([(0.05, -0.04, 0.0), (0.041, -0.11, -0.002), (0.028, -0.18, -0.001), (0.008, -0.23, 0.001)]) @ np.array(turn(gape, 0, 0)).T + hinge
    gum = np.maximum(gum, sk.near(jaw, 0.014, 0.008, m=True))
    nose = sk.near([(0, -0.277, 0.006)], 0.029, 0.022)
    eye = sk.near([(0.05, -0.1, 0.0265)], 0.021, 0.013, m=True)
    ear_in = step(z, 0.085, 0.11) * step(sk.N[:, 1], 0.1, -0.4)
    bare = np.clip(np.maximum.reduce([inside, gum, nose, eye]), 0, 1)
    long_ = 0.014 + 0.034 * step(y, -0.1, 0.05) + 0.02 * step(x, 0.05, 0.09) * step(z, 0.06, 0.0) - 0.006 * step(z, 0.1, 0.14)
    wide = long_ * 0.22 + 0.0012
    roots = scatter(sk, wide * 1.15, 1 - bare > 0.6, seed=seed)
    rel, along, strand, ident = shingles(sk, roots, D, long_, wide, seed=seed + 1, sway=0.16)
    fine = streaks(P, D, 330, 0.02, seed)
    fur = 1 - bare
    sk.push(fur * ((0.0012 + 0.006 * step(y, -0.1, 0.06)) * (rel - 0.45) + 0.0007 * strand * rel + 0.0006 * fine) + nose * 0.0011 * cells(P, 420)[0])
    n = noise(P, 14, 3, seed)
    sk.fill(pal["mid"], 0.84)
    top = step(z + 0.012 * n, 0.028, 0.06)
    sk.tint(pal["dark"], top * 0.85)
    sk.tint(pal["dark"], step(y, -0.2, -0.27) * 0.5)
    sk.tint(pal["warm"], step(x, 0.025, 0.05) * step(z, 0.05, 0.01) * 0.5)
    pale = step(z + 0.01 * n, 0.0, -0.03) * step(y, 0.06, -0.02) + 0.7 * sk.near([(0.075, -0.045, -0.02), (0.08, 0.02, -0.03)], 0.05, 0.01, m=True)
    sk.tint(pal["pale"], pale * 0.95)
    sk.tint(pal["pale"], sk.near([(0.036, -0.092, 0.062)], 0.024, 0.0, m=True) * 0.55)
    sk.tint(pal["dark"], sk.near([(0.028, -0.11, 0.022), (0.024, -0.16, 0.0)], 0.02, 0.0, m=True) * 0.4)
    sk.tint(pal["ear"], ear_in * 0.8)
    sk.shade((0.62 + 0.68 * along * rel + 0.2 * (ident - 0.5))[:, None] * fur[:, None] + (1 - fur)[:, None])
    sk.shade((1 + fur * (0.2 * strand * rel + 0.4 * fine))[:, None])
    sk.tint(pal["tip"], fur * step(along, 0.65, 1) * 0.14 * step(long_, 0.02, 0.045))
    sk.tint("120d0d", eye * 0.95, 0.4)
    sk.tint("3a1413", inside, 0.4)
    sk.tint("6d2a28", gum * (1 - nose), 0.35)
    sk.tint("1b1212", np.maximum(sk.near([(0.012, -0.268, -0.024), (0.034, -0.225, -0.026), (0.049, -0.16, -0.023), (0.06, -0.09, -0.032)], 0.0085, 0.004, m=True), 0) * 0.9, 0.35)
    tongue = (ax[:, 2] > -0.012) * (ax[:, 2] < 0.02) * step(x, 0.028, 0.02) * step(y, -0.03, -0.05) * step(-y, 0.24, 0.222)
    sk.tint("8a3a3a", sk.blur(tongue, 2), 0.3)
    sk.tint("151114", nose, 0.3)
    for pts in scars:
        on = sk.trace(pts)
        sk.push(sk.near(on, 0.006, 0.001, n=1) * -0.003 + sk.near(on, 0.012, 0.006, n=1) * 0.0012)
        sk.tint("5b322c", sk.near(on, 0.013, 0.006, n=1) * 0.9, 0.5).tint("c98f80", sk.near(on, 0.006, 0.002, n=1), 0.45)
    sk.finish(top=0.2, ground=0, edge=0.22)
    M = Matrix.Translation(at) @ turn(*rot).to_4x4() @ Matrix.Scale(s, 4)
    M = np.array(M)
    out = lambda q: np.asarray(q, float) @ M[:3, :3].T + M[:3, 3]
    way = lambda q: np.asarray(q, float) @ M[:3, :3].T / s
    hold = lambda q: np.asarray(ax_to(q, hinge, gape))
    sk.P = out(sk.P)
    sk.h *= s
    sk.normals()
    sk.local = P
    return sk, D @ (M[:3, :3].T / s), out, way, hold


def ax_to(q, hinge, gape):
    """From the closed jaw's frame to the open jaw's place."""
    return np.asarray(q, float) @ np.array(turn(gape, 0, 0)).T + hinge


def wolf_mouth(beast, out, hold, s, chipped=False, color=("8d7650", "e6dabb")):
    def tooth(path, radii, bone, sides=6):
        P, F, T = horn(path, V(radii) * s, sides, 2)
        a, L = P[0], max(np.linalg.norm(P - P[0], axis=1))
        beast.bits(P, F, lambda k: k.fill(color[0], 0.3).tint(color[1], step(np.linalg.norm(k.P - a, axis=1) / L, 0.05, 0.6)), bone)

    for x in (1, -1):
        short = 0.45 if chipped and x > 0 else 1
        tooth(out(V([(0.023, -0.24, -0.03), (0.0255, -0.249, -0.03 - 0.022 * short), (0.0245, -0.243, -0.03 - 0.045 * short)]) * (x, 1, 1)), (0.0075, 0.0062, 0.0008 if short == 1 else 0.004), "head")
        tooth(out(hold(V([(0.0185, -0.222, 0.0), (0.0215, -0.233, 0.018), (0.02, -0.23, 0.037)]) * (x, 1, 1))), (0.0068, 0.0055, 0.0008), "jaw")
        for i in range(2):
            tooth(out(V([(0.0045 + i * 0.0085, -0.265 + i * 0.005, -0.033), (0.0045 + i * 0.0088, -0.268 + i * 0.005, -0.048)]) * (x, 1, 1)), (0.0042, 0.0018), "head", 5)
            tooth(out(hold(V([(0.004 + i * 0.007, -0.237 + i * 0.004, 0.002), (0.004 + i * 0.0072, -0.24 + i * 0.004, 0.014)]) * (x, 1, 1))), (0.0036, 0.0016), "jaw", 5)
        for i, (y, px, h) in enumerate(((-0.21, 0.031, 0.013), (-0.187, 0.0355, 0.016), (-0.16, 0.039, 0.021), (-0.13, 0.042, 0.026), (-0.1, 0.045, 0.018))):
            tooth(out(V([(px, y, -0.034), (px, y - 0.002, -0.034 - h * 0.6), (px, y + 0.001, -0.034 - h)]) * (x, 1, 1)), (0.0082, 0.0062, 0.001), "head", 5)
        for i, (y, px, h) in enumerate(((-0.19, 0.026, 0.013), (-0.163, 0.031, 0.017), (-0.133, 0.0355, 0.022), (-0.103, 0.0395, 0.02))):
            tooth(out(hold(V([(px, y, 0.002), (px, y - 0.001, h * 0.6), (px, y + 0.002, h)]) * (x, 1, 1))), (0.0082, 0.006, 0.001), "jaw", 5)


def wolf_eyes(beast, out, iris="c98a1e", rim="5c2d08", glow=None, blind=False):
    for x in (1, -1):
        c = V((0.0455 * x, -0.0855, 0.0275))
        look = V((0.34 * x, -0.93, 0.06))
        look = look / np.linalg.norm(look)
        P, F = ico(c, 0.0192, 2)

        def paint(k, c=c, look=look, x=x):
            local = (k.P - out(c)) / np.linalg.norm(k.P - out(c), axis=1)[:, None]
            w = (out(c + look) - out(c)) / np.linalg.norm(out(c + look) - out(c))
            a = np.degrees(np.arccos(np.clip(local @ w, -1, 1)))
            k.fill("2a1c16", 0.08)
            if blind and x < 0:
                k.tint("9aa3a0", step(a, 40, 30)).tint("c4cbc6", step(a, 14, 6))
                return
            k.tint(rim, step(a, 52, 46)).tint(iris, step(a, 46, 30)).tint("0a0605", step(a, 15, 11))
            if glow:
                k.light(glow, step(a, 34, 22) * step(a, 11, 15) * 0.4)

        beast.bits(out(P), F, paint, "head")


def wolf_tufts(beast, sk, D, pal, spots, seed=4, s=1.0):
    """Loose locks where the outline needs them: (mask, gap, length, width, lift, droop)."""
    from beasts import rng

    t = Tufts()
    for mask, gap, length, width, lift, droop in spots:
        for i in scatter(sk, gap, mask, seed):
            k = rng.uniform(0.75, 1.25)
            c = sk.col[i]
            way = D[i] + sk.N[i] * lift * rng.uniform(0.6, 1.3) + np.cross(sk.N[i], D[i]) * rng.normal(0, 0.15)
            t.add(sk.P[i] - sk.N[i] * 0.012 * s, way, sk.N[i], length * k, width * k, c * 0.75, np.clip(c * 1.15 + 0.01, 0, 1), droop, rng.normal(0, 0.3), rows=3)
    beast.tufts(t)
    return len(t.F)


def jaw_rule(line, soft, hinge):
    """Gives points under the mouth to the jaw."""

    def rule(P, W, names):
        w = step(line(P), soft, -soft) * step(P[:, 1], hinge + 0.03, hinge - 0.03)
        W = W * (1 - w)[:, None]
        W[:, names.index("jaw")] += w
        return W

    return rule


WOLF = dict(mid="6f655a", dark="1f1f26", warm="8a6038", pale="c2b093", tip="a59a8c", ear="5a4038")


def head_part(beast, sk, out, tris, density=1.7):
    mouth = lambda P: P  # local heights are looked up through the inverse frame
    O = out((0, 0, 0))
    A = np.stack([out(e) - O for e in np.eye(3)])
    inv = np.linalg.inv(A)

    def rule(P, W, names):
        q = (P - O) @ inv
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        W = np.zeros_like(W)
        cut = -0.047 + 0.22 * np.minimum(y + 0.03, 0)
        jaw = step(z - cut, 0.006, -0.006) * step(y, 0.02, -0.03)
        W[:, names.index("jaw")] = jaw
        for s, k in (("L", 1), ("R", -1)):
            W[:, names.index("ear" + s)] = step(z, 0.075, 0.11) * step(x, 0.05, 0.07) * (q[:, 0] * k > 0)
        back = step(y, 0.07, 0.17)
        W[:, names.index("neck2")] = back
        W[:, names.index("head")] = np.clip(1 - W.sum(1), 0, 1)
        return W

    beast.part(sk, tris, rule=rule, bones=["head"], density=density, soften=1, reach=0.008)


def make_wolf(s=1.2):
    b = wolf_bones(s)
    beast = Beast("foe1", b)
    sk = wolf_body(b, s).mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    D = wolf_fur(sk, b, s, WOLF)
    hd, HD = wolf_parts(beast, b, sk, plain, D, WOLF, s, 1.36, (4900, 2600))
    wolf_eyes(beast, hd.out, iris="e09a24", glow="c07818")
    wolf_mouth(beast, hd.out, hd.hold, 1.36 * s)
    return beast.build(1024)


def wolf_parts(beast, b, sk, plain, D, pal, s, big, tris, hunch=0.0, thick=1.0, **face):
    """Body, head, claws and the loose locks along the outline."""
    body = [n for n in b if n[:3] not in ("jaw", "ear") and n != "head"]
    beast.part(sk, tris[0], bones=body, hide=lambda P: (P[:, 1] < -0.7 * s) & (P[:, 2] > 1.0 * s), reach=0.03, base=plain)
    at = V(HEAD["at"]) * s + (0, 0, 0.7 * hunch)
    hd, HD, out, way, hold = wolf_head(pal, at, HEAD["rot"], s=big * s, **face)
    hd.out, hd.hold = out, hold
    head_part(beast, hd, out, tris[1])
    wolf_claws(beast, b, s)
    x, y, z = np.abs(sk.P[:, 0]) / s, sk.P[:, 1] / s, (sk.P[:, 2] - hunch * (sk.P[:, 1] < 0.1 * s) * (sk.P[:, 2] > 0.8 * s)) / s
    N = sk.N
    crest = step(x, 0.09, 0.05) * (y > -0.6) * (y < 0.2) * (N[:, 2] > 0.4) * (z > 0.9)
    ruff = (y > -0.68) * (y < -0.36) * (z > 0.72) * (z < 1.24) * (N[:, 2] < 0.6)
    rump = ((y > 0.5) * (z > 0.42) * (z < 0.8) * (N[:, 1] > 0.55) * (x > 0.07)).astype(float)
    tail = ((y > 0.74) * (z < 0.86)).astype(float)
    elbow = ((x > 0.1) * (y > -0.27) * (y < -0.1) * (z > 0.26) * (z < 0.62) * (N[:, 1] > 0.5)).astype(float)
    belly = ((N[:, 2] < -0.75) * (z > 0.5) * (y > -0.3) * (y < 0.3)).astype(float)
    spots = [
        (crest, 0.029, 0.16 * thick, 0.026, 0.42, 0.5),
        (ruff, 0.041, 0.15 * thick, 0.03, 0.17, 0.35),
        (rump, 0.04, 0.1 * thick, 0.024, 0.28, 0.5),
        (tail, 0.037, 0.13 * thick, 0.027, 0.22, 0.25),
        (elbow, 0.026, 0.085 * thick, 0.02, 0.3, 0.6),
        (belly, 0.05, 0.09 * thick, 0.024, 0.25, 0.4),
    ]
    wolf_tufts(beast, sk, D, pal, [(m, gap * s, long_ * s, wide * s, lift, droop) for m, gap, long_, wide, lift, droop in spots], s=s)
    q = hd.local
    cheek = ((q[:, 1] > 0.0) * (q[:, 1] < 0.09) * (np.abs(q[:, 0]) > 0.055) * (q[:, 2] < 0.05)).astype(float)
    wolf_tufts(beast, hd, HD, pal, [(cheek, 0.032 * s, 0.11 * s * thick, 0.025 * s, 0.2, 0.4)], 6, s=s)
    return hd, HD


# ---------------------------------------------------------------- the Old Alpha
# Older, broader and grey in the muzzle. A hunter's broken spear never came out.
ALPHA = dict(mid="a59e92", dark="3b3839", warm="8f7a63", pale="e6decd", tip="d8d0c0", ear="7a564b")
OLD = dict(s=1.68, hunch=0.13)


def make_alpha():
    s, hunch = OLD["s"], OLD["hunch"]
    b = wolf_bones(s, hunch)
    beast = Beast("foe5", b)
    a = wolf_body(b, s, 0.0062)
    # Heavier shoulders, neck and jaw than his pack.
    a.ball(b["chest"][1] + V((0, -0.2, 0.12)) * s, V((0.17, 0.27, 0.15)) * s, rot=(16, 0, 0), k=0.1 * s)
    a.limb([b["armL"][1] + V((0.01, 0.06, 0.1)) * s, b["armL"][1] + V((0.02, 0, -0.04)) * s], V((0.12, 0.1)) * s, k=0.07 * s, m=True)
    a.ball(b["neck"][1] + V((0, -0.03, -0.1)) * s, V((0.19, 0.2, 0.22)) * s, k=0.08 * s)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    D = wolf_fur(sk, b, s, ALPHA, seed=9, hunch=hunch)
    # Old wounds: bald pink welts through the coat on flank, shoulder and foreleg.
    j = lambda n, *d: b[n][1] + V(d) * s
    welts = [
        [j("chest", 0.24, 0.0, 0.06), j("chest", 0.25, 0.1, -0.05), j("chest", 0.25, 0.17, -0.2)],
        [j("chest", 0.24, 0.07, 0.07), j("chest", 0.25, 0.17, -0.03), j("chest", 0.24, 0.25, -0.17)],
        [j("chest", 0.23, 0.15, 0.06), j("chest", 0.24, 0.25, -0.03), j("chest", 0.22, 0.32, -0.13)],
        [j("armL", 0.12, -0.05, 0.1), j("armL", 0.12, 0.02, -0.06)],
        [j("thighL", 0.12, -0.02, 0.0), j("thighL", 0.12, 0.12, -0.12)],
        [j("chest", -0.24, -0.05, 0.05), j("chest", -0.25, 0.08, -0.14)],
        [j("foreR", -0.07, -0.04, -0.08), j("foreR", -0.03, -0.09, -0.16)],
    ]
    for w in welts:
        w = plain.trace(w)
        near = sk.near(w, 0.036 * s, 0.014 * s, n=1)
        core = sk.near(w, 0.015 * s, 0.003 * s, n=1)
        sk.P += (plain.P - sk.P) * (near * 0.9)[:, None]
        sk.push(core * 0.006 * s - near * 0.002 * s)
        sk.tint("5a3a33", near * 0.85, 0.6).tint("b98578", core * 0.9, 0.45)
    hd, HD = wolf_parts(
        beast, b, sk, plain, D, ALPHA, s, 1.42, (7000, 3800), hunch, 1.3, seed=5, torn=True, voxel=0.0017,
        scars=[
            [(-0.022, -0.125, 0.055), (-0.045, -0.1, 0.045), (-0.062, -0.075, 0.012), (-0.066, -0.055, -0.015)],
            [(0.0, -0.2, 0.05), (0.02, -0.18, 0.035), (0.036, -0.155, 0.01)],
            [(0.004, -0.175, 0.055), (0.024, -0.155, 0.036), (0.038, -0.13, 0.01)],
        ],
    )
    wolf_eyes(beast, hd.out, iris="e0a52a", glow="b88420", blind=True)
    wolf_mouth(beast, hd.out, hd.hold, 1.42 * s, chipped=True, color=("6f5a35", "cdb98c"))
    # The spear stub: ash wood, sinew binding, snapped end.
    root = j("chest", 0.13, 0.02, 0.1)
    way = V((0.42, 0.42, 0.8))
    way = way / np.linalg.norm(way)
    st = Sculpt(root - 0.12, root + way * 0.55 + 0.1, 0.0035)
    st.limb([root, root + way * 0.24, root + way * 0.42 + (0.008, 0, 0)], 0.021, k=0.002)
    for i in range(6):
        side = V((np.sin(i * 1.9), np.cos(i * 1.9), 0)) * 0.012
        st.limb([root + way * 0.38 + side, root + way * (0.44 + 0.022 * (i % 3)) + side * 1.1], (0.009, 0.001), k=0.002, n=1)
    for i in range(5):
        st.ring(root + way * (0.13 + i * 0.012), way, 0.0215, 0.0065, k=0.002)
    st.limb([root + way * 0.17, root + way * 0.2 + (0.05, -0.02, -0.05), root + way * 0.13 + (0.07, -0.03, -0.12)], (0.007, 0.008, 0.004), k=0.003)
    sp = st.mesh()
    t = (sp.P - root) @ way
    grain_ = streaks(sp.P, np.tile(way, (len(sp.P), 1)), 160, 0.12)
    sp.push(0.0012 * grain_)
    sp.fill("6b4a2c", 0.75).shade((1 + 0.5 * grain_)[:, None])
    sp.tint("c39c68", step(t, 0.375, 0.4) * 0.85).tint("8d7d62", step(t, 0.118, 0.124) * step(t, 0.196, 0.19), 0.8)
    sp.tint("2c0f0c", step(t, 0.1, 0.03), 0.4).finish(ground=0, edge=0.4)
    beast.part(sp, 700, bone="chest", soften=1, reach=0.01)
    return beast.build(1280)


# ---------------------------------------------------------------- clips
def wolf_motion(rig, body, b, s=1.0, old=False):
    """Low, stalking stance; every bite starts in the haunches."""
    k = lambda *v: V(v) * s
    m = Motion(
        rig, body, b, WOLF_LIMBS,
        loose={"tail1": (260, 20), "tail2": (180, 15), "tail3": (130, 12), "tail4": (90, 10), "earL": (700, 26), "earR": (700, 26)},
        stance={
            "root": k(0, 0.02, -0.075), "root_r": (2, 0, 0), "chest": (5, 0, 0), "neck": (20, 0, 0), "neck2": (4, 0, 0), "head": (-20, 0, 0), "jaw": (-4, 0, 0),
            "tail1": (22, 0, 0), "tail2": (-6, 0, 0), "tail3": (12, 0, 0), "tail4": (14, 0, 0),
            "frontL": k(0.03, -0.08, 0), "frontR": k(-0.03, 0.06, 0), "hindL": k(0.02, 0.07, 0), "hindR": k(-0.02, -0.09, 0),
            "ear*": (14, 0, 0),
        },
    )
    m.clip("idle", {
        "root": lambda t: k(0.012, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.009) * np.sin(4 * np.pi * t / 3 + 1),
        "chest": wave((1.2, 0, 0), 2, 0.1), "waist": wave((0, 1.2, 0), 1, 0.2),
        "s:waist": wave((0.022, 0, 0.022), 2, 0.05),
        "neck": wave((2.2, 0, 2), 1, 0.55), "neck2": wave((0, 0, 3), 1, 0.4), "head": lambda t: V((1.6 * np.sin(4 * np.pi * t / 3), 2.5 * np.sin(2 * np.pi * t / 3 + 2), 3 * np.sin(2 * np.pi * t / 3 + 1))),
        "jaw": wave((2, 0, 0), 2, 0.3),
        "tail1": wave((3, 0, 7), 1), "tail2": wave((0, 0, 7), 1, 0.85), "tail3": wave((0, 0, 8), 1, 0.7),
        "earL": lambda t: V((0, 0, -26)) * np.exp(-((t - 1.1) / 0.07) ** 2), "earR": lambda t: V((0, 0, 26)) * np.exp(-((t - 2.2) / 0.07) ** 2),
    })
    lunge = lambda at, far, up=0.12: [(at - 0.19, (0, 0, 0)), (at - 0.09, k(0, -far * 0.55, up)), (at, k(0, -far, 0)), (at + 0.15, k(0, -far, 0)), (at + 0.29, k(0, -far * 0.4, 0.06))]
    m.clip("attack", {
        "root": [(0.2, k(0, 0.17, -0.09)), (0.34, k(0, 0, 0.02)), (0.45, k(0, -0.3, 0.03)), (0.56, k(0, -0.28, -0.02)), (0.74, k(0, -0.06, -0.02))],
        "root_r": [(0.2, (6, 0, 0)), (0.36, (-11, 0, 0)), (0.45, (-3, 0, 0)), (0.56, (4, 0, 0))],
        "loin": [(0.2, (-7, 0, 0)), (0.42, (5, 0, 0))], "waist": [(0.2, (-7, 0, 0)), (0.42, (5, 0, 0))],
        "neck": [(0.2, (-20, 0, 0)), (0.36, (-16, 0, 0)), (0.45, (2, 0, 0)), (0.56, (10, 0, 0))],
        "neck2": [(0.2, (-10, 0, 0)), (0.45, (0, 0, 0)), (0.52, (0, 0, 9)), (0.62, (0, 0, -8))],
        "head": [(0.2, (16, 0, 0)), (0.36, (-8, 0, 0)), (0.45, (8, 10, 0)), (0.52, (6, -14, 8)), (0.62, (4, 12, -8))],
        "jaw": [(0.2, (-3, 0, 0)), (0.34, (24, 0, 0)), (0.42, (26, 0, 0)), (0.47, (-8, 0, 0)), (0.66, (-6, 0, 0))],
        "ear*": [(0.2, (20, 0, 0)), (0.6, (24, 0, 0))],
        "tail1": [(0.2, (-16, 0, 0)), (0.45, (26, 0, 0)), (0.6, (12, 0, 0))],
        "frontL": lunge(0.44, 0.34), "frontR": lunge(0.48, 0.3, 0.1),
        "hind*_r": [(0.2, (-6, 0, 0)), (0.45, (30, 0, 0)), (0.6, (18, 0, 0))],
        "toes*": [(0.3, (0, 0, 0)), (0.37, (28, 0, 0)), (0.45, (0, 0, 0))],
    })
    if old:
        # The boss rears and comes down with both paws and his whole weight.
        m.clip("special", {
            "root": [(0.24, k(0, 0.14, -0.13)), (0.5, k(0, 0.02, 0.12)), (0.6, k(0, -0.14, 0.12)), (0.7, k(0, -0.3, 0.02)), (0.78, k(0, -0.3, -0.03)), (0.98, k(0, -0.2, -0.02))],
            "root_r": [(0.24, (9, 0, 0)), (0.5, (-38, 0, 0)), (0.58, (-36, 0, 0)), (0.7, (5, 0, 0)), (0.8, (7, 0, 0)), (1.0, (3, 0, 0))],
            "loin": [(0.24, (-6, 0, 0)), (0.5, (-7, 0, 0)), (0.7, (7, 0, 0))], "waist": [(0.24, (-7, 0, 0)), (0.5, (-7, 0, 0)), (0.7, (9, 0, 0))],
            "neck": [(0.24, (12, 0, 0)), (0.5, (-14, 0, 0)), (0.7, (-16, 0, 0)), (0.82, (-4, 0, 0))],
            "head": [(0.24, (-6, 0, 0)), (0.5, (30, 0, 0)), (0.7, (4, 0, 0)), (0.82, (-16, 6, 0)), (1.0, (-6, 0, 0))],
            "jaw": [(0.24, (-4, 0, 0)), (0.46, (22, 0, 0)), (0.86, (24, 0, 0)), (1.02, (4, 0, 0))],
            "ear*": [(0.24, (22, 0, 0)), (0.9, (22, 0, 0))],
            "tail1": [(0.24, (8, 0, 0)), (0.5, (-24, 0, 0)), (0.74, (34, 0, 0))],
            "frontL": [(0.26, (0, 0, 0)), (0.5, k(0.02, -0.12, 0.62)), (0.6, k(0.02, -0.34, 0.66)), (0.7, k(0.03, -0.36, 0)), (0.96, k(0.03, -0.36, 0)), (1.08, k(0, -0.16, 0.07))],
            "frontR": [(0.26, (0, 0, 0)), (0.5, k(-0.02, -0.22, 0.56)), (0.6, k(-0.02, -0.44, 0.6)), (0.7, k(-0.03, -0.46, 0)), (1.0, k(-0.03, -0.46, 0)), (1.12, k(0, -0.18, 0.07))],
            "front*_r": [(0.3, (0, 0, 0)), (0.5, (-50, 0, 0)), (0.6, (-30, 0, 0)), (0.7, (0, 0, 0))],
            "toes*": [(0.3, (0, 0, 0)), (0.5, (45, 0, 0)), (0.6, (-24, 0, 0)), (0.7, (0, 0, 0))],
            "hind*_r": [(0.24, (-6, 0, 0)), (0.5, (-4, 0, 0)), (0.7, (26, 0, 0)), (0.9, (14, 0, 0))],
        })
    # His pack bites twice, from one side and then the other.
    else:
        m.clip("special", {
            "root": [(0.16, k(0.03, 0.12, -0.07)), (0.36, k(0.05, -0.2, 0.0)), (0.5, k(-0.02, -0.06, -0.06)), (0.7, k(-0.05, -0.34, 0.03)), (0.82, k(-0.04, -0.32, -0.02)), (1.0, k(0, -0.08, -0.02))],
            "root_r": [(0.16, (5, 0, -5)), (0.36, (0, 0, 9)), (0.52, (5, 0, 4)), (0.62, (-10, 0, -4)), (0.7, (-3, 0, -10)), (0.84, (4, 0, -6))],
            "waist": [(0.16, (-7, 0, -5)), (0.36, (4, 0, 6)), (0.52, (-8, 0, 5)), (0.7, (5, 0, -7))],
            "neck": [(0.16, (-18, 0, -14)), (0.36, (4, 0, 12)), (0.52, (-22, 0, 16)), (0.7, (4, 0, -12)), (0.84, (10, 0, -10))],
            "head": [(0.16, (10, 0, -8)), (0.28, (-10, -16, 0)), (0.36, (8, -20, 6)), (0.52, (12, 0, 8)), (0.62, (-10, 18, 0)), (0.7, (8, 22, -6)), (0.78, (6, -8, -14)), (0.88, (4, 14, -4))],
            "jaw": [(0.14, (0, 0, 0)), (0.26, (24, 0, 0)), (0.33, (24, 0, 0)), (0.38, (-8, 0, 0)), (0.5, (-4, 0, 0)), (0.6, (26, 0, 0)), (0.67, (26, 0, 0)), (0.72, (-8, 0, 0)), (0.94, (-6, 0, 0))],
            "ear*": [(0.2, (20, 0, 0)), (0.9, (24, 0, 0))],
            "tail1": [(0.16, (-10, 0, 14)), (0.36, (16, 0, -14)), (0.52, (0, 0, -10)), (0.7, (24, 0, 16))],
            "frontL": [(0.18, (0, 0, 0)), (0.27, k(0, -0.12, 0.1)), (0.35, k(0.02, -0.22, 0)), (1.0, k(0.02, -0.22, 0)), (1.1, k(0, -0.1, 0.05))],
            "frontR": [(0.5, (0, 0, 0)), (0.6, k(0, -0.22, 0.14)), (0.7, k(-0.02, -0.38, 0)), (0.9, k(-0.02, -0.38, 0)), (1.02, k(0, -0.16, 0.07)), (1.14, (0, 0, 0))],
            "hind*_r": [(0.16, (-4, 0, 0)), (0.36, (18, 0, 0)), (0.52, (4, 0, 0)), (0.7, (32, 0, 0)), (0.86, (18, 0, 0))],
        })
    m.clip("hurt", {
        "root": [(0.09, k(0.02, 0.14, -0.05)), (0.22, k(0.01, 0.08, -0.05))],
        "root_r": [(0.09, (-7, 5, 6)), (0.24, (3, -2, 2))],
        "neck": [(0.09, (-20, 0, 22)), (0.24, (8, 0, 8))],
        "head": [(0.09, (-14, 24, 16)), (0.24, (12, -8, 4))],
        "jaw": [(0.08, (24, 0, 0)), (0.26, (2, 0, 0))],
        "ear*": [(0.09, (34, 0, 0))],
        "tail1": [(0.1, (-34, 0, -10))],
        "hind*_r": [(0.09, (-14, 0, 0))],
        "frontL": [(0.04, (0, 0, 0)), (0.11, k(0, 0.05, 0.07)), (0.19, k(0, 0.07, 0)), (0.3, k(0, 0.07, 0)), (0.38, k(0, 0.03, 0.04))],
    })
    hop = lambda a, h: [(a, (0, 0, 0)), (a + 0.09, k(0.18, 0.1, h)), (a + 0.17, k(0.27, 0.15, 0)), (0.3, k(0.27, 0.15, 0)), (0.4, k(0.12, 0.06, h * 0.6)), (0.48, (0, 0, 0))]
    m.clip("dodge", {
        "root": [(0.07, k(-0.03, 0, -0.09)), (0.22, k(0.27, 0.16, -0.02)), (0.32, k(0.25, 0.14, -0.08))],
        "root_r": [(0.07, (3, -4, 0)), (0.2, (-5, 11, -9)), (0.32, (3, -3, -4))],
        "waist": [(0.2, (0, 0, -9))], "neck": [(0.2, (-10, 0, -14))], "head": [(0.2, (6, -12, -10))],
        "jaw": [(0.2, (10, 0, 0))], "tail1": [(0.2, (10, 0, 30))],
        "frontL": hop(0.05, 0.12), "frontR": hop(0.08, 0.12), "hindL": hop(0.06, 0.09), "hindR": hop(0.09, 0.09),
    })
    drop = -0.9 * s + 0.3 * s
    m.clip("fall", {
        "root": [(0.12, k(-0.03, 0.12, 0)), (0.34, k(0.06, 0.08, -0.22)), (0.62, (0.22 * s, 0.04 * s, drop + 0.075 * s)), (0.7, (0.25 * s, 0.04 * s, drop + 0.11 * s)), (0.8, (0.26 * s, 0.04 * s, drop + 0.075 * s)), (1.0, (0.26 * s, 0.04 * s, drop + 0.075 * s))],
        "root_r": [(0.12, (-10, -4, 4)), (0.34, (13, 18, 4)), (0.62, (3, 92, 8)), (0.7, (2, 87, 8)), (0.8, (2, 92, 8)), (1.0, (2, 92, 8))],
        "free": [(0.3, 0), (0.6, 1), (1.0, 1)],
        "chest": [(0.34, (6, 0, 0)), (0.62, (-10, 0, 0)), (1.0, (-10, 0, 0))],
        "neck": [(0.12, (-22, 0, 12)), (0.34, (10, 0, 0)), (0.58, (-14, 0, 6)), (0.72, (-26, 0, -7)), (1.0, (-26, 0, -7))],
        "head": [(0.12, (-14, 14, 8)), (0.34, (10, 0, 0)), (0.6, (-10, 0, 10)), (0.74, (4, 0, -8)), (1.0, (4, 0, -8))],
        "jaw": [(0.1, (20, 0, 0)), (0.4, (6, 0, 0)), (0.7, (14, 0, 0)), (1.0, (9, 0, 0))],
        "ear*": [(0.3, (30, 0, 0)), (1.0, (16, 0, 0))],
        "tail1": [(0.3, (-20, 0, 0)), (0.7, (-6, 0, -4)), (1.0, (-10, 0, -4))],
        "frontL": [(0.3, (0, 0, 0)), (0.62, k(-0.02, 0.1, 0.24)), (0.72, k(-0.02, 0.02, 0.14)), (1.0, k(-0.05, 0.02, 0.14))],
        "frontR": [(0.3, k(0, 0.08, 0)), (0.62, k(0.06, 0.02, 0.1)), (1.0, k(0.06, -0.06, 0.06))],
        "hindL": [(0.3, (0, 0, 0)), (0.62, k(0, 0.02, 0.2)), (0.74, k(-0.06, -0.06, 0.12)), (1.0, k(-0.08, -0.06, 0.12))],
        "hindR": [(0.3, (0, 0, 0)), (0.62, k(0.05, 0.02, 0.12)), (1.0, k(0.05, 0.04, 0.06))],
        "front*_r": [(0.4, (0, 0, 0)), (0.7, (-34, 0, 0)), (1.0, (-34, 0, 0))],
        "toes*": [(0.4, (0, 0, 0)), (0.7, (36, 0, 0)), (1.0, (36, 0, 0))],
        "pads*": [(0.4, (0, 0, 0)), (0.7, (34, 0, 0)), (1.0, (34, 0, 0))],
    }, stay=True)
    return m


# ---------------------------------------------------------------- bark warden
# Roots that knotted themselves around a hollow stump, plated in its own bark. The
# left forearm has grown a slab to hide behind, the right one a burl to hit with.
WARD = dict(
    pelvis=(0, 0.06, 0.92), spine=(0, 0.07, 1.08), chest=(0, 0.0, 1.32), neck=(0, -0.14, 1.6), head=(0, -0.22, 1.66), top=(0, -0.28, 2.0),
    clav=(0.08, -0.04, 1.54), shoulder=(0.37, 0.0, 1.55), elbow=(0.53, 0.07, 1.18), wrist=(0.57, -0.1, 0.84), knuckle=(0.58, -0.15, 0.68), tip=(0.55, -0.17, 0.5),
    hip=(0.17, 0.06, 0.88), knee=(0.23, -0.04, 0.49), ankle=(0.24, 0.06, 0.13), ball=(0.25, -0.08, 0.05), toe=(0.26, -0.22, 0.03),
)


def strands(a, pts, spread, r, n, twist=1.2, seed=0, k=0.012, m=False):
    """Roots wound around a path."""
    g = np.random.default_rng(seed)
    p = spline(pts, 4)
    d = p[-1] - p[0]
    u = np.cross(d, (0, 1, 0.1))
    u /= np.linalg.norm(u)
    w = np.cross(d, u) / np.linalg.norm(d)
    t = np.linspace(0, 1, len(p))
    spread = np.interp(t, np.linspace(0, 1, len(spread)), spread)
    r = np.interp(t, np.linspace(0, 1, len(r)), r)
    for i in range(n):
        a0, tw, f = i * 2 * np.pi / n + g.uniform(-0.3, 0.3), twist * g.uniform(0.6, 1.4) * g.choice((1, 1, -1)), g.uniform(0.75, 1.2)
        ang = a0 + tw * t * np.pi
        q = p + (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w) * spread[:, None]
        a.limb(q, r * f, k=k, m=m, n=1)


def make_warden():
    j = {k: V(v, float) for k, v in WARD.items()}
    b = biped_bones(WARD)
    beast = Beast("foe2", b)
    a = Sculpt((-0.92, -0.62, -0.01), (0.92, 0.55, 2.2), 0.0056)
    # Heartwood.
    a.limb([j["pelvis"], j["spine"], j["chest"], j["neck"] + (0, 0.06, -0.06)], (0.13, 0.12, 0.22, 0.17), k=0.06, flat=((0, 1, 0), 0.8))
    strands(a, [j["pelvis"] + (0, 0, -0.08), j["spine"], j["chest"], j["neck"] + (0, 0.02, -0.02)], (0.13, 0.12, 0.21, 0.16), (0.05, 0.045, 0.062, 0.052), 11, 0.7, 3, 0.008)
    for x in (1, -1):
        q = lambda n, *d: (j[n] + V(d if d else (0, 0, 0))) * (x, 1, 1)
        big = 1.0 if x > 0 else 1.18
        a.limb([q("clav"), q("shoulder"), q("elbow")], V((0.1, 0.07, 0.04)) * big, k=0.03)
        strands(a, [q("clav"), q("shoulder"), q("elbow")], V((0.09, 0.075, 0.045)) * big, V((0.05, 0.048, 0.034)) * big, 6, 0.9, 5 + x, 0.007)
        a.limb([q("elbow"), q("elbow") * 0.55 + q("wrist") * 0.45, q("wrist")], V((0.04, 0.055, 0.045)) * big, k=0.02)
        strands(a, [q("elbow", 0, 0.02, 0.05), q("elbow") * 0.55 + q("wrist") * 0.45, q("wrist", 0, 0, -0.02)], V((0.05, 0.075, 0.05)) * big, V((0.032, 0.04, 0.03)) * big, 7, 0.8, 8 + x, 0.006)
        a.limb([q("hip", 0, 0, 0.05), q("knee"), q("ankle")], (0.08, 0.045, 0.04), k=0.03)
        strands(a, [q("hip", 0, 0, 0.08), q("hip") * 0.5 + q("knee") * 0.5, q("knee")], (0.09, 0.075, 0.05), (0.05, 0.048, 0.036), 7, 0.7, 11 + x, 0.007)
        strands(a, [q("knee", 0, 0, 0.03), q("knee") * 0.6 + q("ankle") * 0.4, q("ankle", 0, 0, -0.02)], (0.045, 0.062, 0.05), (0.034, 0.04, 0.034), 7, 0.8, 14 + x, 0.006)
        # Feet are roots that grip the floor.
        for i, (dx, dy) in enumerate(((-0.1, -0.2), (-0.02, -0.29), (0.075, -0.27), (0.15, -0.13), (0.06, 0.16), (-0.08, 0.13))):
            e = q("ankle") * (1, 1, 0) + V((dx * x, dy, 0.018))
            mid = q("ankle", 0, 0, -0.03) * 0.5 + e * 0.5 + (0, 0, 0.045)
            a.limb([q("ankle", 0, 0, 0.05), q("ankle", dx * 0.35, dy * 0.3, -0.03), mid, e], (0.04, 0.045, 0.034, 0.012), k=0.018)
    grip, ends = hand(a, j["wrist"], j["knuckle"], 0.12, n=3, curl=0.55, k=0.02, thick=1.1)
    # The burl on the right fist.
    f = j["knuckle"] * (-1, 1, 1)
    a.ball(f + (-0.02, 0.01, 0.02), (0.13, 0.15, 0.15), k=0.05)
    for p, r in (((-0.11, -0.05, 0.03), 0.075), ((0.0, -0.13, -0.02), 0.08), ((-0.06, 0.1, -0.05), 0.07), ((-0.05, -0.04, 0.13), 0.07), ((-0.08, -0.08, -0.09), 0.06)):
        a.ball(f + V(p), r, k=0.03)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    names = [n for n in b if n not in ("head", "toesL", "toesR", "fingersL", "fingersR")]
    way = paths(sk.P, b, names)
    fiber = streaks(sk.P, way, 70, 0.2, 2, 11)
    fine = streaks(sk.P, way, 190, 0.09, 4)
    sk.push(0.008 * fiber + 0.003 * fine)
    n = noise(sk.P, 5, 3, 3)
    sk.fill("5b4838", 0.82).shade((1 + 0.55 * fiber + 0.35 * fine + 0.2 * n)[:, None])
    sk.tint("93795a", step(fiber, 0.1, 0.6) * 0.45).tint("241812", step(fiber, -0.1, -0.6) * 0.8)
    soil = step(sk.P[:, 2] + 0.1 * n, 0.34, 0.03)
    sk.tint("2b1f18", soil * 0.75)
    sk.finish(top=0.22, ground=0.25, span=0.6, edge=0.35)
    beast.part(sk, 4300, base=plain, split=True, bones=[x for x in b if x != "head"], reach=0.03)

    # Bark: thick plates over chest, back, shoulders, thighs, shins and forearms.
    body = a
    p = Sculpt(body.low, (0.92, 0.55, 2.2), 0.0056)
    p.ball(j["chest"] + (0.0, -0.16, 0.07), (0.27, 0.13, 0.25), rot=(-10, 0, 0), k=0.0)
    p.ball(j["chest"] + (0.0, 0.18, 0.12), (0.31, 0.16, 0.34), rot=(16, 0, 0), k=0.0)
    p.ball(j["spine"] + (0.0, -0.13, -0.02), (0.18, 0.09, 0.13), k=0.0)
    p.ball(j["pelvis"] + (0.0, -0.13, -0.09), (0.17, 0.09, 0.2), rot=(-8, 0, 0), k=0.0)
    p.ball(j["pelvis"] + (0.0, 0.13, -0.05), (0.2, 0.09, 0.2), rot=(8, 0, 0), k=0.0)
    for x in (1, -1):
        q = lambda n, *d: (j[n] + V(d if d else (0, 0, 0))) * (x, 1, 1)
        g = 1.0 if x > 0 else 1.12
        p.ball(q("shoulder", 0.03, 0.01, 0.08), V((0.2, 0.21, 0.17)) * g, rot=(0, 24 * x, 0), k=0.0)
        p.ball(q("shoulder", 0.13, 0.02, -0.11), V((0.12, 0.16, 0.16)) * g, rot=(0, 10 * x, 0), k=0.0)
        p.ball(q("elbow", 0.05, 0.05, -0.0), V((0.09, 0.1, 0.13)) * g, k=0.0)
        p.ball((q("elbow") + q("wrist")) / 2 + V((0.06 * x, -0.01, -0.02)), V((0.09, 0.12, 0.19)) * g, rot=(22, 0, 0), k=0.0)
        p.ball(q("hip", 0.06, -0.04, -0.12), (0.11, 0.13, 0.21), k=0.0)
        p.ball(q("knee", 0.01, -0.06, -0.14), (0.085, 0.08, 0.2), k=0.0)
    # Broken lips, open gaps between plates, and only what lies on the outside.
    wob = p.field(lambda x, y, z: 0.014 * np.sin(23 * x + 3 * z) * np.sin(13 * z + 17 * y) + 0.02 * np.abs(np.sin(38 * x + 24 * y + 1.5 * np.sin(9 * z))) - 0.01)
    p.f = p.f + wob
    p.f = np.maximum(p.f, -(body.f - 0.002))
    # The slab on the left arm.
    c = (j["elbow"] + j["wrist"]) / 2 + (0.16, -0.05, -0.03)
    slab = Sculpt(body.low, (0.92, 0.55, 2.2), 0.0056)
    slab.ball(c, (0.075, 0.27, 0.5), rot=(12, -6, 0), k=0)
    slab.ball(c + (-0.13, 0, 0), (0.15, 0.36, 0.7), rot=(12, -6, 0), k=0.02, op="cut")
    slab.f = slab.f + wob * 0.8
    p.join(slab, 0.01)
    br = p.mesh()
    P = br.P.copy()
    way = paths(P, b, ["spine", "chest", "neck", "upperL", "upperR", "lowerL", "lowerR", "thighL", "thighR", "shinL", "shinR"])
    # Long plates that run with the limb.
    local, _ = along(P, b, ["pelvis", "spine", "chest", "upperL", "upperR", "lowerL", "lowerR", "thighL", "thighR", "shinL", "shinR"])
    flat = local * (1, 1, 0.15)
    one, two, ident = cells(flat + 0.012 * np.column_stack([noise(P, 14, 2, s) for s in (1, 2, 3)]), 10.5, 4)
    crack = step(two - one, 0.17, 0.03)
    fiber = streaks(P, way, 48, 0.3, 5, 11)
    scale_ = noise(flat, 90, 3, 8)
    outer = step(br.N @ V((0, 0, 0)) + body.sample(P), 0.0, 0.02)
    br.push(0.014 * (ident - 0.5) - 0.024 * crack + 0.011 * fiber + 0.0012 * scale_)
    br.fill("6d6257", 0.9).shade((0.85 + 0.25 * ident + 0.6 * fiber + 0.15 * scale_)[:, None])
    br.tint("a39482", step(fiber + 0.5 * scale_, 0.1, 0.8) * 0.55)
    br.tint("1c1310", crack * 0.9)
    br.tint("7a5a3e", step(ident, 0.7, 0.95) * (1 - crack) * 0.3)
    n = noise(P, 7, 3, 21)
    moss = step(br.blur(br.N[:, 2], 4) + 0.55 * n, 0.62, 1.0)
    br.push(moss * 0.006 * (1 + noise(P, 130, 2, 5)))
    br.tint("4f5a24", moss * 0.95, 0.95).tint("8d9440", moss * step(noise(P, 150, 2, 5), 0.0, 0.6) * 0.6)
    lich = step(noise(P, 11, 3, 33), 0.42, 0.5) * (1 - moss)
    br.tint("a9b09a", lich * 0.8 * step(noise(P, 90, 2, 1), -0.5, 0.2))
    br.finish(top=0.2, ground=0.2, span=0.6, edge=0.4)
    hidden = lambda Q: body.sample(Q) < -0.012

    def stiff(Q, W, names_):
        # Plates bend little: the strongest bone takes most of the weight.
        W = W**3
        return W / np.maximum(W.sum(1), 1e-9)[:, None]

    beast.part(br, 4700, base=plain, split="plates", bones=[x for x in b if x not in ("head", "fingersL", "fingersR")], rule=stiff, reach=0.03)

    # The stump for a head: a hollow with something looking out.
    h = Sculpt((-0.34, -0.62, 1.42), (0.4, 0.14, 2.32), 0.0038)
    H, T = j["head"], j["top"]
    h.limb([H + (0, 0.06, -0.12), H + (0, 0.0, 0.05), T + (0, 0.0, -0.05), T + (0, 0.02, 0.04)], (0.15, 0.168, 0.148, 0.155), k=0.02)
    g = np.random.default_rng(4)
    for i in range(11):
        t = i * 2 * np.pi / 11
        o = V((np.cos(t), np.sin(t), 0))
        L = 0.05 + 0.13 * g.random() + (0.05 if i in (2, 7) else 0)
        h.limb([T + o * 0.115 - (0, 0, 0.06), T + o * 0.13 + (0, 0, L * 0.6), T + o * 0.125 + (0, 0, L)], (0.045, 0.03, 0.004), k=0.02)
    h.limb([T + (0, 0.02, -0.05), T + (0, 0.02, 0.3)], (0.1, 0.12), k=0.02, op="cut", n=1)
    # A split up the front, wide at the eyes, and a jagged mouth below it.
    front = H * 0.45 + T * 0.55 + (0, -0.155, 0)
    for x in (1, -1):
        h.ball(front + (0.062 * x, 0.0, 0.015), (0.047, 0.075, 0.032), rot=(0, -24 * x, 0), k=0.018, op="cut")
        h.limb([front + (0.012 * x, -0.03, 0.03), front + (0.065 * x, -0.045, 0.062), front + (0.125 * x, -0.005, 0.085)], (0.02, 0.028, 0.018), k=0.016)
    h.limb([front + (0, -0.02, 0.035), front + (0, -0.055, -0.045), front + (0.01, -0.052, -0.085)], (0.022, 0.034, 0.02), k=0.02)
    mouth = [front + V(v) for v in ((-0.1, 0.0, -0.13), (-0.05, -0.03, -0.108), (-0.015, -0.03, -0.135), (0.035, -0.03, -0.112), (0.09, -0.005, -0.14))]
    h.limb(mouth, (0.006, 0.02, 0.016, 0.021, 0.006), k=0.01, op="cut", n=2)
    # One long dead branch, one snapped.
    h.limb([T + (0.12, 0.03, -0.06), T + (0.21, 0.05, 0.03), T + (0.24, 0.03, 0.14), T + (0.32, 0.06, 0.24)], (0.036, 0.03, 0.023, 0.006), k=0.03)
    h.limb([T + (0.225, 0.04, 0.09), T + (0.3, -0.02, 0.11), T + (0.34, -0.06, 0.17)], (0.018, 0.013, 0.004), k=0.012)
    h.limb([T + (-0.12, 0.03, -0.07), T + (-0.2, 0.05, -0.01), T + (-0.235, 0.05, 0.05)], (0.038, 0.032, 0.026), k=0.03)
    hs = h.mesh()
    P = hs.P.copy()
    up = np.tile(V((0, -0.15, 1.0)), (len(P), 1))
    fiber = streaks(P, up, 75, 0.12, 6, 9)
    one, two, ident = cells(P * (1, 1, 0.3), 19, 9)
    crack = step(two - one, 0.16, 0.02)
    hs.push(0.006 * fiber - 0.009 * crack + 0.0025 * noise(P, 90, 2))
    hs.fill("675545", 0.88).shade((0.8 + 0.35 * ident + 0.6 * fiber)[:, None])
    hs.tint("a08d77", step(fiber, 0.1, 0.7) * 0.6).tint("1c1310", crack * 0.7)
    r = np.linalg.norm((P - (T + (0, 0.02, 0)))[:, :2], axis=1)
    inner = np.maximum(step(r, 0.128, 0.115) * (P[:, 2] > T[2] - 0.08), 0)
    hs.tint("b98d55", step(P[:, 2], T[2] - 0.01, T[2] + 0.08) * step(r, 0.17, 0.12) * 0.7).tint("3a2417", inner * step(P[:, 2], T[2] + 0.03, T[2] - 0.06))
    for x in (1, -1):
        hs.tint("0a0605", hs.near([front + (0.06 * x, 0.0, 0.016)], 0.066, 0.045), 0.6)
    hs.tint("0a0605", hs.near(mouth, 0.02, 0.01), 0.6)
    moss = step(hs.blur(hs.N[:, 2], 4) + 0.5 * noise(P, 9, 3, 3), 0.55, 0.9) * (1 - inner)
    hs.tint("4f5a24", moss * 0.9)
    hs.finish(top=0.2, ground=0, edge=0.4)

    def headed(Q, W, names_):
        W = np.zeros_like(W)
        w = step(Q[:, 2], j["neck"][2] - 0.12, j["neck"][2] + 0.06)
        W[:, names_.index("head")], W[:, names_.index("neck")] = w, 1 - w
        return W

    beast.part(hs, 2100, rule=headed, bones=["head"], density=1.35, reach=0.015, soften=1)
    for x in (1, -1):
        c = front + (0.06 * x, 0.022, 0.012)
        P, F = ico(c, 0.0215, 2)
        beast.bits(P, F, lambda k, c=c: k.fill("5a2606", 0.1).tint("ffb03a", step(k.P[:, 1], c[1] - 0.008, c[1] - 0.019)).light("ff8a1c", step(k.P[:, 1], c[1] - 0.009, c[1] - 0.02) * 0.75), "head")
    # Shelf fungus climbing one shoulder and the slab.
    g = np.random.default_rng(11)
    for bone, at, out, size in (
        ("upperR", j["shoulder"] * (-1, 1, 1) + (-0.17, -0.12, 0.1), (-0.7, -0.7, 0), 0.105), ("upperR", j["shoulder"] * (-1, 1, 1) + (-0.215, -0.08, 0.0), (-0.85, -0.5, 0), 0.085),
        ("upperR", j["shoulder"] * (-1, 1, 1) + (-0.13, -0.19, 0.0), (-0.45, -0.9, 0), 0.07), ("lowerL", c0(j) + (0.075, -0.08, 0.16), (1, -0.3, 0), 0.085), ("lowerL", c0(j) + (0.08, 0.05, 0.04), (1, 0.1, 0), 0.07),
    ):
        out = V(out) / np.linalg.norm(out)
        f_ = Sculpt(V(at) - 0.17, V(at) + 0.17, 0.0035)
        f_.ball(V(at), (size, size, size * 0.34), k=0)
        f_.ball(V(at) + (0, 0, -size * 0.3), (size * 0.85, size * 0.85, size * 0.3), k=0.01, op="cut")
        fs = f_.mesh()
        d = np.linalg.norm((fs.P - at)[:, :2], axis=1) / size
        band = np.sin(d * 26 + 2 * noise(fs.P, 20))
        fs.push(0.0014 * band)
        fs.fill("8a5a34", 0.7).tint("d8b98a", step(d, 0.8, 1.0)).tint("5d3822", step(band, 0.1, 0.8) * 0.5 * step(d, 0.95, 0.75)).tint("cdb48f", step(fs.N[:, 2], -0.2, -0.7)).finish(ground=0, edge=0.2)
        beast.part(fs, 150, bone=bone, soften=1, reach=0.01, density=0.8)
    # Hanging moss and fine roots.
    t = Tufts()
    hang = (br.N[:, 2] < 0.25) * (br.N[:, 2] > -0.8) * ((P0(br)[:, 2] > 1.2) + (np.abs(br.P[:, 0]) > 0.45) * (br.P[:, 2] > 0.75)) * (body.sample(br.P) > 0.0)
    for i in scatter(br, 0.078, hang.astype(float), 5):
        L = g.uniform(0.08, 0.2)
        t.add(br.P[i] - br.N[i] * 0.01, V((0, 0, -1)) + br.N[i] * 0.45, br.N[i], L, 0.016, "55583a", "9b9c78", 0.9, g.normal(0, 0.3), rows=2, rough=0.95)
    low_ = (sk.N[:, 2] < 0.1) * (sk.P[:, 2] > 0.55) * (sk.P[:, 2] < 1.0) * (np.abs(sk.P[:, 0]) < 0.3)
    for i in scatter(sk, 0.085, low_.astype(float), 6):
        t.add(sk.P[i] - sk.N[i] * 0.01, V((0, 0, -1)) + sk.N[i] * 0.5, sk.N[i], g.uniform(0.08, 0.2), 0.016, "4a3322", "8d6d4a", 0.8, g.normal(0, 0.7), rows=3, rough=0.9)
    beast.tufts(t)
    return beast.build(1024)


def c0(j):
    return (j["elbow"] + j["wrist"]) / 2 + (0.16, -0.05, -0.03)


def P0(k):
    return k.P


def warden_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    m = Motion(rig, body, biped_bones(WARD), LIMBS, stance={
        "root": k(0, 0.02, -0.06), "spine": (5, 0, 0), "chest": (4, 0, -10), "neck": (4, 0, 6), "head": (-6, 0, 6),
        "upperL": (-34, -6, 14), "lowerL": (-46, 0, 8), "upperR": (8, 16, 0), "lowerR": (-30, 0, 0), "footL": k(0.03, -0.12, 0), "footR": k(-0.03, 0.1, 0), "fingersL": (0, 20, 0),
    })
    m.clip("idle", {
        "root": lambda t: k(0.02, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.012) * np.sin(4 * np.pi * t / 3),
        "root_r": wave((0, 1.6, 0), 1), "spine": wave((1.5, 0, 0), 2, 0.1), "chest": wave((1.8, 0, 2.5), 1, 0.15), "s:chest": wave((0.018, 0, 0.022), 2, 0.1),
        "head": wave((2, 5, 5), 1, 0.4), "upperL": wave((2.5, 0, 0), 2, 0.2), "upperR": wave((5, 2, 0), 1, 0.3), "lowerR": wave((-6, 0, 0), 1, 0.4), "lowerL": wave((-3, 0, 0), 2, 0.3),
    })
    # A slow haul back and a burl swung over the top.
    m.clip("attack", {
        "root": [(0.24, k(0.02, 0.1, 0.03)), (0.45, k(0, -0.26, -0.12)), (0.56, k(0, -0.28, -0.15)), (0.72, k(0, -0.12, -0.04))],
        "root_r": [(0.24, (-7, 0, -16)), (0.45, (9, 0, 14)), (0.58, (11, 0, 16))],
        "spine": [(0.24, (-9, 0, -14)), (0.45, (13, 0, 12)), (0.58, (15, 0, 14))], "chest": [(0.24, (-10, 0, -22)), (0.43, (14, 0, 20)), (0.58, (15, 0, 26))],
        "neck": [(0.24, (6, 0, 16)), (0.45, (-6, 0, -12))], "head": [(0.24, (4, 0, 16)), (0.45, (-12, 0, -12))],
        "upperR": [(0.14, (24, 14, 0)), (0.27, (-128, 26, 0)), (0.36, (-138, 14, 0)), (0.45, (-84, -8, -8)), (0.56, (-24, -10, -16)), (0.72, (0, 0, 0))],
        "lowerR": [(0.2, (-30, 0, 0)), (0.36, (-48, 0, 0)), (0.45, (14, 0, 0)), (0.56, (12, 0, 0))],
        "handR": [(0.34, (-20, 0, 0)), (0.46, (22, 0, 0))],
        "upperL": [(0.24, (-22, 0, 0)), (0.45, (44, -14, 0)), (0.58, (46, -14, 0))], "lowerL": [(0.45, (10, 0, 0))],
        "footR": [(0.22, (0, 0, 0)), (0.33, k(0, -0.2, 0.12)), (0.43, k(0, -0.36, 0)), (0.62, k(0, -0.36, 0)), (0.76, k(0, -0.14, 0.07)), (0.88, (0, 0, 0))],
    })
    # Armored: he plants the slab, takes the weight behind it and rams.
    m.clip("special", {
        "root": [(0.22, k(0, 0.12, -0.12)), (0.46, k(0, 0.14, -0.17)), (0.7, k(0, -0.42, -0.1)), (0.84, k(0, -0.42, -0.12)), (1.02, k(0, -0.14, -0.04))],
        "root_r": [(0.22, (4, 0, -14)), (0.5, (10, 0, -20)), (0.7, (8, 0, -34)), (0.86, (7, 0, -32))],
        "spine": [(0.3, (12, 0, -6)), (0.5, (16, 0, -8)), (0.7, (4, 0, -8))], "chest": [(0.3, (12, 0, -8)), (0.5, (16, 0, -10)), (0.7, (0, 0, -12))],
        "neck": [(0.3, (12, 0, 12)), (0.7, (4, 0, 18))], "head": [(0.3, (6, 0, 14)), (0.5, (10, 0, 16)), (0.7, (-6, 0, 24)), (0.86, (-4, 0, 22))],
        "upperL": [(0.26, (-34, 24, 26)), (0.5, (-26, 26, 30)), (0.7, (-62, 0, 26)), (0.86, (-58, 0, 26))],
        "lowerL": [(0.26, (-46, 0, 18)), (0.5, (-58, 0, 20)), (0.7, (-12, 0, 10)), (0.86, (-16, 0, 10))],
        "upperR": [(0.3, (26, 14, 0)), (0.7, (44, 24, 0))], "lowerR": [(0.3, (-44, 0, 0)), (0.7, (-20, 0, 0))],
        "footL": [(0.5, (0, 0, 0)), (0.6, k(0, -0.3, 0.13)), (0.69, k(0, -0.46, 0)), (0.92, k(0, -0.46, 0)), (1.05, k(0, -0.2, 0.08)), (1.16, (0, 0, 0))],
    })
    hurt(m, s, 0.6)
    dodge(m, s, 0.2)
    fall(m, s, 0.92, 0.36, lean=10, lay={"lowerL": (0, 0, -80)})
    return m


# ---------------------------------------------------------------- torch kobold
# A burrower with a mole's snout and a digger's hands. It guards the den with a
# thigh bone wrapped in tarred rags, and wears the tar on its back.
KOB = dict(
    pelvis=(0, 0.1, 0.56), spine=(0, 0.11, 0.68), chest=(0, 0.05, 0.85), neck=(0, -0.1, 1.02), head=(0, -0.18, 1.07), top=(0, -0.22, 1.3), jaw=(0, -0.24, 1.035), chin=(0, -0.42, 0.99),
    clav=(0.04, -0.02, 0.98), shoulder=(0.185, 0.0, 0.98), elbow=(0.3, 0.07, 0.78), wrist=(0.365, -0.08, 0.6), knuckle=(0.385, -0.115, 0.518), tip=(0.365, -0.13, 0.41),
    hip=(0.105, 0.1, 0.53), knee=(0.17, -0.06, 0.35), ankle=(0.17, 0.11, 0.11), ball=(0.175, -0.02, 0.035), toe=(0.18, -0.15, 0.028),
)
MOLE = dict(mid="6d5747", dark="2a211f", tip="a98d70")


def kobold_bones():
    j = {k: V(v, float) for k, v in KOB.items()}
    g = j["knuckle"] * (-1, 1, 1) + (0.036, 0, -0.07)
    at = lambda d: g + V((0, -d, 0.0))
    return biped_bones(KOB, {
        "earL": ("head", (0.085, -0.17, 1.2), (0.2, -0.13, 1.3)), "earR": ("head", (-0.085, -0.17, 1.2), (-0.2, -0.13, 1.3)),
        "tail1": ("pelvis", (0, 0.2, 0.55), (0, 0.36, 0.46)), "tail2": ("tail1", (0, 0.36, 0.46), (0, 0.5, 0.33)), "tail3": ("tail2", (0, 0.5, 0.33), (0, 0.66, 0.24)),
        "torch": ("handR", at(0), at(0.5)), "flame1": ("torch", at(0.5), at(0.62)), "flame2": ("flame1", at(0.62), at(0.76)), "flame3": ("flame2", at(0.76), at(0.92)),
    }), g


def make_kobold():
    b, g = kobold_bones()
    j = {k: V(v, float) for k, v in KOB.items()}
    beast = Beast("foe3", b)
    a = Sculpt((-0.58, -0.42, -0.01), (0.58, 0.76, 1.24), 0.0036)
    # Pear-shaped trunk, thick neck, bowed legs, long arms.
    a.limb([j["pelvis"], j["spine"], j["chest"], j["neck"] + (0, 0.02, -0.02)], (0.125, 0.135, 0.13, 0.09), k=0.05)
    a.ball(j["spine"] + (0, -0.06, -0.03), (0.13, 0.12, 0.14), k=0.05)
    a.ball(j["chest"] + (0, 0.05, 0.08), (0.14, 0.11, 0.13), rot=(28, 0, 0), k=0.05)
    a.limb([j["neck"] + (0, 0.06, -0.03), j["head"] + (0, 0.02, 0.02)], (0.1, 0.09), k=0.05)
    a.limb([j["clav"] + (0, 0.03, 0.01), j["shoulder"]], (0.07, 0.066), k=0.05, m=True)
    a.ball(j["shoulder"] + (0.01, 0, -0.02), (0.062, 0.068, 0.08), k=0.03, m=True)
    a.limb([j["shoulder"], j["shoulder"] * 0.5 + j["elbow"] * 0.5, j["elbow"]], (0.05, 0.05, 0.036), k=0.03, m=True)
    a.limb([j["elbow"], j["elbow"] * 0.6 + j["wrist"] * 0.4 + (0.008, 0, 0), j["wrist"]], (0.04, 0.054, 0.04), k=0.025, m=True)
    a.limb([j["hip"], j["hip"] * 0.5 + j["knee"] * 0.5 + (0.01, 0.02, 0), j["knee"]], (0.095, 0.088, 0.05), k=0.05, m=True)
    a.limb([j["knee"], j["knee"] * 0.6 + j["ankle"] * 0.4 + (0, 0.018, 0), j["ankle"]], (0.05, 0.05, 0.031), k=0.025, m=True)
    a.limb([j["ankle"], j["ball"] + (0, 0.0, 0.012)], (0.034, 0.036), k=0.02, m=True)
    toes = []
    for dx in (-0.05, 0.0, 0.05):
        e = j["ball"] + (dx * 1.25, -0.115 + abs(dx) * 0.5, -0.006)
        a.limb([j["ball"] + (dx * 0.5, 0, 0.004), j["ball"] + (dx, -0.06, 0.018), e], (0.026, 0.026, 0.019), k=0.014, m=True)
        toes.append((e, V((dx * 0.6, -0.1, -0.012))))
    _, ends = hand(a, j["wrist"], j["knuckle"], 0.075, n=4, curl=0.85, k=0.012, thick=1.0)
    a.limb([b["tail1"][1] + (0, -0.06, 0.02), b["tail2"][1], b["tail3"][1], b["tail3"][2]], (0.055, 0.034, 0.022, 0.006), k=0.05)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    P = sk.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    paws = np.maximum(step(z, j["wrist"][2] + 0.02, j["wrist"][2] - 0.03) * (x > 0.23), step(z, 0.13, 0.08))
    tail = step(y, 0.24, 0.32)
    bare = np.maximum(paws, tail)
    way = paths(P, b, ["chest", "spine", "neck", "upperL", "upperR", "lowerL", "lowerR", "thighL", "thighR", "shinL", "shinR"])
    way = way * V((1, 1, 1)) + V((0, 0.15, -0.35)) - sk.N * 0
    way[(y < 0.3) & (x < 0.17)] = V((0, 0.25, -1))
    way -= sk.N * np.einsum("ij,ij->i", way, sk.N)[:, None]
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    sk.fill("8d6a5c", 0.6)
    ring = np.sin(np.einsum("ij,ij->i", P, V([[0, 0.8, -0.6]]) * np.ones((len(P), 1))) * 240)
    wr = noise(P, 70, 3, 2)
    sk.push(bare * (0.0016 * wr) + tail * 0.0018 * ring)
    sk.shade((1 + 0.35 * bare * wr)[:, None]).tint("5b3d36", tail * step(ring, 0, 1) * 0.6)
    pelt(sk, way, 0.05 + 0.02 * step(z, 0.7, 0.95), MOLE, 2, 0.14, 1 - bare)
    n = noise(P, 7, 3, 5)
    sk.tint("b49a7c", (1 - bare) * step(sk.N[:, 1], -0.1, -0.7) * step(x, 0.16, 0.06) * step(z, 1.05, 0.9) * 0.7)
    sk.tint(MOLE["dark"], (1 - bare) * step(sk.N[:, 1], 0.1, 0.8) * 0.6)
    # Soot up the arms from years of torches, clay on the feet.
    sk.tint("171312", step(z + 0.05 * n, 0.72, 0.55) * (x > 0.24) * 0.65)
    sk.tint("7a5638", step(z + 0.05 * n, 0.2, 0.05) * 0.5)
    sk.finish(top=0.22, ground=0.25, span=0.35, edge=0.25)
    beast.part(sk, 5200, base=plain, bones=[x for x in b if x[:3] not in ("ear", "jaw", "tor", "fla") and x != "head"], reach=0.02, hide=lambda Q: (Q[:, 1] < -0.2) & (Q[:, 2] > 1.0))
    claws(beast, ends, 0.055, ("fingers", "hand"), ("5d4a3a", "d2bf9c"), 0.35)
    claws(beast, toes + [toes[0]], 0.04, ("toes", "toes"), ("3a2e26", "a8977a"), 0.5)

    # Head: blunt skull, long mobile snout, big ragged ears.
    h = Sculpt((-0.32, -0.3, -0.16), (0.32, 0.2, 0.3), 0.0022)
    h.ball((0, 0.02, 0.05), (0.098, 0.115, 0.09), k=0.02)
    h.limb([(0, 0.05, 0.02), (0, 0.13, -0.04)], (0.09, 0.06), k=0.04)
    h.limb([(0, -0.03, 0.035), (0, -0.12, 0.014), (0, -0.2, 0.004), (0, -0.262, 0.008)], (0.072, 0.05, 0.034, 0.024), k=0.03)
    h.ball((0.06, -0.02, 0.0), (0.045, 0.06, 0.045), k=0.04, m=True)
    h.ball((0, -0.274, 0.012), (0.026, 0.02, 0.02), k=0.008)
    h.ball((0.014, -0.288, 0.008), (0.007, 0.01, 0.006), k=0.004, m=True, op="cut")
    h.limb([(0.02, -0.085, 0.085), (0.05, -0.075, 0.09), (0.082, -0.04, 0.078)], (0.012, 0.017, 0.012), k=0.016, m=True)
    h.ball((0.054, -0.088, 0.062), (0.02, 0.018, 0.013), rot=(0, -16, 30), k=0.012, m=True, op="cut")
    h.ball((0.05, -0.079, 0.062), 0.0155, k=0, m=True)
    h.line([(0.032, -0.102, 0.058), (0.053, -0.1, 0.0745), (0.073, -0.078, 0.07)], 0.006, -0.007, m=True)
    h.line([(0.032, -0.102, 0.056), (0.053, -0.098, 0.048), (0.073, -0.076, 0.058)], 0.006, -0.007, m=True)
    for i in range(4):
        h.line([(0.0, -0.115 - 0.033 * i, 0.058 - 0.012 * i), (0.03, -0.11 - 0.033 * i, 0.035 - 0.009 * i), (0.04 - 0.004 * i, -0.1 - 0.03 * i, 0.005)], 0.006, 0.004, m=True)
    h.limb([(0.012, -0.245, -0.014), (0.028, -0.19, -0.022), (0.042, -0.11, -0.03), (0.055, -0.05, -0.035)], (0.014, 0.017, 0.018, 0.018), k=0.014, m=True)
    jaw = Sculpt((-0.32, -0.3, -0.16), (0.32, 0.2, 0.3), 0.0022)
    jaw.place((0, -0.03, -0.035), (12, 0, 0))
    jaw.limb([(0.045, 0.02, -0.01), (0.036, -0.06, -0.018), (0.016, -0.15, -0.012)], (0.03, 0.022, 0.015), k=0.02, m=True)
    jaw.box((0, -0.08, 0.012), (0.024, 0.075, 0.016), bevel=0.01, k=0.01, op="cut")
    h.limb([(0, -0.06, -0.045), (0, -0.14, -0.042), (0, -0.21, -0.034)], (0.032, 0.027, 0.014), k=0.008, op="cut")
    h.join(jaw, 0.012)
    h.place((0, -0.03, -0.035), (9, 0, 0)).limb([(0, -0.03, 0.0), (0, -0.09, 0.006), (0, -0.135, 0.004)], (0.02, 0.019, 0.01), k=0.005, flat=((0, 0, 1), 0.45)).place()
    ear = V([(0.075, 0.035, 0.09), (0.135, 0.05, 0.135), (0.2, 0.055, 0.175), (0.25, 0.06, 0.19)])
    h.limb(ear, (0.045, 0.06, 0.046, 0.008), k=0.02, m=True, flat=((-0.3, -1, 0.25), 0.3))
    h.limb(ear + (0.0, -0.02, 0.0), (0.03, 0.047, 0.034, 0.002), k=0.008, m=True, flat=((-0.3, -1, 0.25), 0.4), op="cut")
    h.ball((-0.215, 0.05, 0.215), (0.024, 0.06, 0.03), k=0.004, op="cut")
    h.ball((0.2, 0.05, 0.125), (0.014, 0.06, 0.022), k=0.004, op="cut")
    hs = h.mesh()
    P = hs.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    ears = step(x, 0.095, 0.12) * (z > 0.06)
    cup = ears * step(hs.N[:, 1], 0.0, -0.5)
    nose = hs.near([(0, -0.272, 0.01)], 0.045, 0.03)
    ax = (P - (0, -0.03, -0.035)) @ np.array(turn(12, 0, 0))
    inside = hs.blur((step(x, 0.042, 0.03) * step(z, -0.012, -0.022) * (ax[:, 2] > -0.012) * (y < -0.04) * (y > -0.25)).astype(float), 2)
    eye = hs.near([(0.056, -0.1, 0.061)], 0.024, 0.014, m=True)
    bare = np.maximum.reduce([cup, nose, inside, eye, ears * 0.6])
    D = flow(hs, [((0, -0.2, 0.03), (0, 1, 0.1)), ((0.05, -0.05, 0.08), (0.3, 1, 0.3)), ((0, 0.02, 0.13), (0, 1, 0)), ((0.09, 0, 0), (0.3, 1, -0.4)), ((0.03, -0.12, -0.06), (0.1, 1, -0.2)), ((0.18, 0.05, 0.16), (1, 0, 0.4))])
    hs.fill("9c6f62", 0.6)
    pelt(hs, D, 0.016 + 0.024 * step(y, -0.1, 0.02), MOLE, 3, 0.13, 1 - bare)
    hs.push(bare * 0.0008 * noise(P, 160, 2))
    # A pale blaze down the snout and dark cheeks, like a badger's.
    fur = 1 - bare
    hs.tint("cbb495", fur * step(x + 0.006 * noise(P, 30), 0.026, 0.012) * step(z, 0.0, 0.02) * 0.85)
    hs.tint("241b19", fur * hs.near([(0.035, -0.18, 0.01), (0.052, -0.1, 0.06), (0.09, 0.0, 0.08)], 0.03, 0.008, m=True) * 0.8)
    hs.tint("cbb495", fur * step(z, -0.01, -0.04) * 0.6)
    vein = streaks(P, np.tile(V((1, 0.1, 0.5)), (len(P), 1)) * np.sign(P[:, :1]) ** V((1, 0, 0)), 60, 0.08, 4)
    hs.tint("b57565", cup * 0.8).tint("7a3f38", cup * step(vein, 0.15, 0.5) * 0.6)
    hs.tint("b8776c", nose, 0.35).tint("3a1513", inside, 0.4).tint("9a4a48", inside * step(ax[:, 2], -0.004, 0.003) * step(x, 0.026, 0.018), 0.3).tint("150e0d", eye * 0.9, 0.4)
    hs.tint("1a1514", step(noise(P, 16, 3, 9), 0.2, 0.6) * 0.45)
    hs.finish(top=0.2, ground=0, edge=0.25)
    M = turn(6, 0, 0)
    at = V((0, -0.21, 1.11))
    out = lambda q: np.asarray(q, float) @ np.array(M).T * 1.16 + at
    hs.P = out(hs.P)
    hs.h *= 1.16
    hs.normals()

    def rule(Q, W, names):
        q = (Q - at) / 1.16 @ np.array(M)
        W = np.zeros_like(W)
        cut = -0.033 + 0.16 * np.minimum(q[:, 1] + 0.04, 0)
        W[:, names.index("jaw")] = step(q[:, 2] - cut, 0.005, -0.005) * step(q[:, 1], 0.0, -0.05)
        for s_, k_ in (("L", 1), ("R", -1)):
            W[:, names.index("ear" + s_)] = step(q[:, 0] * k_, 0.085, 0.12) * (q[:, 2] > 0.04)
        W[:, names.index("neck")] = step(q[:, 1], 0.05, 0.13) * (np.abs(q[:, 0]) < 0.09)
        W[:, names.index("head")] = np.clip(1 - W.sum(1), 0, 1)
        return W

    beast.part(hs, 2600, rule=rule, bones=["head"], density=1.5, reach=0.008, soften=1)
    hold = lambda q: ax_to(q, V((0, -0.03, -0.035)), 12)
    ivory = lambda k: k.fill("d8b878", 0.3).tint("8d6a38", step(k.P[:, 2], k.P[:, 2].min(), k.P[:, 2].max()) * 0.0)
    for x_ in (1, -1):
        for i, (p_, L, w, up, bone) in enumerate((((0.0085, -0.25, -0.018), 0.04, 0.0085, -1, "head"), ((0.007, -0.145, 0.0), 0.034, 0.0075, 1, "jaw"))):
            q = V(p_) * (x_, 1, 1)
            path = [q, q + (0, -0.008, up * L * 0.55), q + (0, -0.002, up * L)]
            Q, F, _ = horn(out(hold(path)) if up > 0 else out(path), V((w, w, w * 0.75)) * 1.1, 6, 2, flat=0.6)
            beast.bits(Q, F, ivory, bone)
        c = V((0.051 * x_, -0.0815, 0.0615))
        P, F = ico(c, 0.0165, 2)
        lk = V((0.3 * x_, -0.95, 0.05)) / np.linalg.norm((0.3, 0.95, 0.05))

        def eyeball(k, c=c, lk=lk):
            d = (k.P - out(c)) / np.linalg.norm(k.P - out(c), axis=1)[:, None]
            a_ = np.degrees(np.arccos(np.clip(d @ (np.array(M) @ lk), -1, 1)))
            k.fill("3a2018", 0.08).tint("b5701e", step(a_, 50, 36)).tint("080504", step(a_, 24, 18))

        beast.bits(out(P), F, eyeball, "head")
    t = Tufts()
    from beasts import rng
    for x_ in (1, -1):
        for i in range(6):
            t.add(out(V((0.022 * x_, -0.225 + 0.012 * i, -0.004 - 0.004 * (i % 3)))), V((1.0 * x_, 0.1 + 0.1 * i, 0.25 - 0.12 * (i % 3))), (0, -0.3, 1), 0.11, 0.0035, "cbb495", "e8dcc0", 0.5, 0, rows=3)
    for i in scatter(sk, 0.036, ((sk.P[:, 2] > 0.8) * (sk.N[:, 1] > 0.0) * (np.abs(sk.P[:, 0]) < 0.17)).astype(float), 5):
        t.add(sk.P[i] - sk.N[i] * 0.008, way[i] + sk.N[i] * 0.35, sk.N[i], rng.uniform(0.06, 0.1), 0.02, "3a2d27", "8d7560", 0.4, rng.normal(0, 0.3), rows=3)
    beast.tufts(t)

    # A raw hide jerkin tied with cord, a belt of bones, a pot of tar on the back.
    ves = a.copy().solidify()
    c = a.copy().solidify()
    lim = c.field(lambda x, y, z: np.maximum(np.maximum(z - (0.985 - 0.5 * np.maximum(-y - 0.02, 0) - 1.2 * np.maximum(np.abs(x) - 0.1, 0)), 0.5 - 0.05 * np.sin(x * 46) - 0.03 * np.sin(x * 91 + y * 60) - z), np.abs(x) - 0.205 - 0.0 * z))
    ves.f = -blend(-(c.f - 0.016), -lim, 0.006)
    ves.f = np.maximum(ves.f, -(c.f + 0.003))
    ves.f = np.maximum(ves.f, -ves.field(lambda x, y, z: np.maximum(np.abs(x) - 0.016 - 0.1 * np.maximum(z - 0.8, 0), y - 0.0)))
    vs = ves.mesh()
    leather(vs, "7a5a3c", "b8966a", 4, 0.7)
    rim = np.clip(vs.bend(6), 0, 1)
    vs.tint("d9c7a2", step(noise(vs.P, 120, 2, 3), -0.3, 0.4) * step(np.abs(lim_at(ves, lim, vs.P)), 0.02, 0.006) * 0.8)
    vs.finish(top=0.18, ground=0, edge=0.3)
    beast.part(vs, 1500, base=plain, bones=["pelvis", "spine", "chest", "clavL", "clavR", "upperL", "upperR", "thighL", "thighR"], reach=0.012, soften=1, hide=lambda Q: c.sample(Q) < 0.004)
    for i in range(5):
        zz = 0.63 + i * 0.062
        front = V((0, -0.3, zz))
        for x_ in (1, -1):
            q0, q1 = V((0.035 * x_, -0.12, zz)), V((-0.035 * x_, -0.12, zz + 0.05))
            pts = [q0 * (1, 0, 1) + (0, surf_y(c, q0) - 0.016, 0), V((0, surf_y(c, V((0, 0, zz + 0.025))) - 0.024, zz + 0.025)), q1 * (1, 0, 1) + (0, surf_y(c, q1) - 0.016, 0)]
            Q, F, _ = horn(pts, (0.0045, 0.005, 0.0045), 5, 2)
            beast.bits(Q, F, lambda k: k.fill("c2ab82", 0.8), "chest" if zz > 0.74 else "spine", smooth=1)
    bl = strap(c, (0, 0.1, 0.585), (0, 0.12, 1), 0.05, 0.024)
    bl.f = np.maximum(bl.f, bl.field(lambda x, y, z: np.abs(x) - 0.215))
    bs = leather(bl.mesh(), "3b2519", "8a6240", 6).finish(ground=0)
    beast.part(bs, 520, base=plain, bones=["pelvis", "spine", "thighL", "thighR"], reach=0.01, soften=1, hide=lambda Q: c.sample(Q) < 0.012)
    pot_ = V((0.0, 0.235, 0.86))
    pt = Sculpt(pot_ - (0.17, 0.17, 0.2), pot_ + (0.17, 0.17, 0.22), 0.003)
    pt.ball(pot_, (0.115, 0.105, 0.125), k=0).drum(pot_ + (0, 0, 0.09), pot_ + (0, 0, 0.15), 0.062, 0.075, bevel=0.008, k=0.02).ball(pot_ + (0, 0, 0.17), (0.05, 0.05, 0.05), k=0.008, op="cut")
    for dz in (-0.045, 0.045):
        pt.ring(pot_ + (0, 0, dz), (0, 0, 1), 0.108, 0.009, k=0.002)
    pt.limb([pot_ + (0.07, 0.03, 0.14), pot_ + (0.1, 0.05, 0.1), pot_ + (0.112, 0.055, 0.0), pot_ + (0.105, 0.05, -0.05)], (0.012, 0.012, 0.01, 0.012), k=0.012)
    ps = pt.mesh()
    q = ps.P - pot_
    rope = np.maximum(step(np.abs(np.abs(q[:, 2]) - 0.045), 0.012, 0.007) * step(np.hypot(q[:, 0], q[:, 1]), 0.1, 0.108), 0)
    ps.push(0.0014 * noise(ps.P, 40, 3) + rope * 0.0022 * np.sin(np.arctan2(q[:, 1], q[:, 0]) * 60 + q[:, 2] * 500))
    ps.fill("8a5236", 0.75).shade((1 + 0.3 * noise(ps.P, 22, 3, 4))[:, None]).tint("c2ab82", rope, 0.85)
    tar = np.maximum(step(q[:, 2], 0.12, 0.135), ps.near([pot_ + (0.07, 0.03, 0.14), pot_ + (0.1, 0.05, 0.1), pot_ + (0.112, 0.055, 0.0), pot_ + (0.105, 0.05, -0.05)], 0.024, 0.014))
    ps.tint("0c0909", tar, 0.15).finish(ground=0, edge=0.35)
    beast.part(ps, 700, bone="chest", soften=1, reach=0.01)

    # The torch: a thigh bone, rag and cord, and fire.
    at_ = lambda d, *o: g + V((0, -d, 0)) + (V(o) if o else 0)
    tr = Sculpt(g + (-0.13, -0.64, -0.13), g + (0.13, 0.32, 0.13), 0.0026)
    tr.limb([at_(-0.27), at_(0), at_(0.4)], (0.02, 0.0165, 0.021), k=0.004)
    for dx in (0.018, -0.018):
        tr.ball(at_(-0.285, dx, 0, 0), (0.026, 0.028, 0.027), k=0.016)
    tr.ball(at_(0.47), (0.056, 0.1, 0.056), k=0.012)
    for i in range(6):
        tr.ring(at_(0.4 + i * 0.027), (0.15 * (-1) ** i, 1, 0.1 * (-1) ** (i // 2)), 0.047 + 0.013 * np.sin(i * 0.63), 0.0125, k=0.006)
    ts = tr.mesh()
    d = -(ts.P - g)[:, 1]
    rag = step(d, 0.365, 0.385)
    way_ = np.tile(V((0, 1.0, 0)), (len(ts.P), 1))
    gr = streaks(ts.P, way_, 120, 0.08, 4)
    ts.push((1 - rag) * 0.0008 * gr + rag * 0.0025 * noise(ts.P, 80, 2))
    ts.fill("cdbb94", 0.6).shade((1 + 0.3 * gr)[:, None]).tint("6f5636", step(noise(ts.P, 25, 3), 0.0, 0.6) * 0.6)
    ts.tint("4a3626", rag, 0.9).tint("120d0b", rag * step(d, 0.4, 0.5), 0.9)
    hot = rag * step(d, 0.44, 0.55) * step(noise(ts.P, 55, 2, 3), 0.0, 0.5)
    ts.light("ff6a14", hot * 0.8).finish(ground=0, edge=0.3)
    beast.part(ts, 700, bone="torch", soften=1, reach=0.008)
    tilt(beast, at_(0.47), 0.42, 0.075)
    return beast.build(1024)


def tilt(beast, at, height, width):
    """Builds a flame upright, then lays it along the torch, which points forward."""
    keep = beast.bones
    names = ("flame1", "flame2", "flame3")
    heights = [(0.0, 0.14), (0.14, 0.27), (0.27, 0.42)]
    beast.bones = {**keep, **{n: (keep[n][0], at + V((0, 0, a)), at + V((0, 0, c))) for n, (a, c) in zip(names, heights)}}
    flame(beast, at - (0, 0, 0.04), height, width, names, seed=3, tongues=7, tris=800)
    p = beast.parts[-1]
    beast.bones = keep
    R = np.array(turn(90, 0, 0))
    up = p["rule"]

    def rule(Q, W, all_):
        return up((Q - at) @ R + at, W, all_)

    p["rule"] = rule
    for o in (p["high"], p["low"]):
        o.data.transform(Matrix.Translation(at) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(-at))


def lim_at(like, f, P):
    c = like.copy()
    c.f = f
    return c.sample(P)


def surf_y(field, p):
    """Where a line from the front meets the body at x and z."""
    ys = field.axes[1]
    Q = np.column_stack([np.full(len(ys), p[0]), ys, np.full(len(ys), p[2])])
    f = field.sample(Q)
    hit = np.nonzero(f < 0)[0]
    return float(ys[hit[0]]) if len(hit) else 0.0


def kobold_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    b, _ = kobold_bones()
    m = Motion(rig, body, b, LIMBS, loose={
        "earL": (420, 20), "earR": (420, 20), "tail1": (220, 17), "tail2": (150, 13), "tail3": (110, 11), "flame1": (420, 26), "flame2": (170, 17), "flame3": (90, 12),
    }, stance={
        "root": k(0, 0, -0.045), "spine": (8, 0, 0), "chest": (6, 0, 12), "neck": (-6, 0, -6), "head": (-6, 0, -8), "jaw": (-5, 0, 0),
        "upperR": (-34, 26, 0), "lowerR": (-74, 0, 0), "handR": (4, 0, 0), "upperL": (-8, -20, 0), "lowerL": (-58, 0, 0), "handL": (-14, 0, 0),
        "footL": k(0.03, -0.09, 0), "footR": k(-0.03, 0.07, 0), "flame1": (14, 0, 0),
    })
    glow_ = flicker(("flame1", "flame2", "flame3"), 0.1)
    m.clip("idle", {
        **glow_,
        "root": lambda t: k(0.012, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.012) * np.sin(6 * np.pi * t / 3),
        "chest": wave((2, 0, 3), 3, 0.1), "s:chest": wave((0.02, 0, 0.02), 3), "neck": wave((0, 0, 8), 1, 0.2),
        "head": lambda t: V((4 * np.sin(6 * np.pi * t / 3 + 1), 6 * np.sin(2 * np.pi * t / 3), 14 * np.sin(2 * np.pi * t / 3 + 1.2))),
        "jaw": wave((3, 0, 0), 3, 0.3), "upperR": wave((5, 3, 0), 2, 0.3), "lowerR": wave((4, 0, 0), 2, 0.4), "upperL": wave((5, 0, 0), 2, 0.1), "lowerL": wave((8, 0, 0), 3, 0.3), "fingersL": wave((0, 14, 0), 3, 0.1),
        "tail1": wave((3, 0, 12), 1), "tail2": wave((0, 0, 14), 1, 0.85), "earL": lambda t: V((0, -22, 0)) * np.exp(-((t - 0.8) / 0.07) ** 2), "earR": lambda t: V((0, 22, 0)) * np.exp(-((t - 1.9) / 0.07) ** 2),
    })
    burn = {n: f for n, f in glow_.items()}
    m.clip("attack", {
        **burn,
        "root": [(0.2, k(0, 0.07, -0.05)), (0.34, k(0, -0.08, 0.05)), (0.45, k(0, -0.26, -0.06)), (0.58, k(0, -0.25, -0.08))],
        "root_r": [(0.2, (-5, 0, -18)), (0.45, (8, 0, 20)), (0.6, (8, 0, 24))], "spine": [(0.2, (-10, 0, -14)), (0.45, (14, 0, 12)), (0.6, (14, 0, 14))], "chest": [(0.2, (-12, 0, -26)), (0.45, (12, 0, 22)), (0.6, (12, 0, 26))],
        "head": [(0.2, (12, 0, 26)), (0.45, (-14, 0, -22))], "jaw": [(0.2, (6, 0, 0)), (0.42, (24, 0, 0)), (0.6, (20, 0, 0))],
        "upperR": [(0.2, (-78, 34, 0)), (0.32, (-104, 26, 0)), (0.45, (-44, -14, -10)), (0.58, (0, -22, -18)), (0.74, (4, 0, 0))],
        "lowerR": [(0.2, (-24, 0, 0)), (0.32, (-14, 0, 0)), (0.45, (52, 0, 0)), (0.58, (46, 0, 0))], "handR": [(0.3, (-16, 0, 0)), (0.45, (32, 0, 0)), (0.6, (18, 0, 0))],
        "upperL": [(0.2, (-34, -10, 0)), (0.45, (46, -22, 0)), (0.6, (44, -22, 0))],
        "footR": [(0.22, (0, 0, 0)), (0.33, k(0, -0.16, 0.12)), (0.43, k(0.01, -0.3, 0)), (0.62, k(0.01, -0.3, 0)), (0.76, k(0, -0.12, 0.07)), (0.88, (0, 0, 0))],
        "tail1": [(0.2, (0, 0, 24)), (0.46, (10, 0, -30))], "ear*": [(0.3, (0, 0, -30)), (0.5, (0, 0, -34))],
    })
    # Burns everyone: a crouch, then a wide sweep of fire low across the front.
    m.clip("special", {
        **burn,
        "s:flame1": [(0.4, (0.1, 0.1, 0.1)), (0.62, (0.7, 0.8, 0.7)), (0.8, (0.7, 0.9, 0.7)), (1.0, (0.2, 0.2, 0.2))],
        "root": [(0.3, k(0.03, 0.06, -0.1)), (0.5, k(0.02, 0.0, -0.08)), (0.7, k(0, -0.2, -0.03)), (0.88, k(0, -0.18, -0.06))],
        "root_r": [(0.3, (4, 0, -44)), (0.52, (4, 0, -40)), (0.7, (4, 0, 14)), (0.86, (4, 0, 46)), (0.98, (4, 0, 40))],
        "spine": [(0.3, (8, 0, -22)), (0.7, (6, 0, 8)), (0.88, (8, 0, 22))], "chest": [(0.3, (4, 0, -34)), (0.54, (4, 0, -34)), (0.7, (4, 0, 6)), (0.88, (6, 0, 34)), (1.0, (6, 0, 28))],
        "neck": [(0.3, (0, 0, 24)), (0.7, (0, 0, -6)), (0.88, (0, 0, -22))], "head": [(0.3, (0, 0, 40)), (0.7, (-8, 0, -10)), (0.88, (0, 0, -36))], "jaw": [(0.4, (8, 0, 0)), (0.62, (28, 0, 0)), (0.9, (26, 0, 0))],
        "upperR": [(0.3, (6, 56, 0)), (0.52, (0, 62, 0)), (0.7, (-44, 22, 0)), (0.88, (-52, -24, 0)), (1.0, (-40, -18, 0))],
        "lowerR": [(0.3, (12, 0, 0)), (0.52, (22, 0, 0)), (0.7, (58, 0, 0)), (0.88, (44, 0, 0))], "handR": [(0.5, (10, 0, 0)), (0.7, (24, 0, 0)), (0.9, (14, 0, 0))],
        "upperL": [(0.3, (-40, 0, 0)), (0.7, (24, -40, 0)), (0.9, (36, -46, 0))],
        "footR": [(0.44, (0, 0, 0)), (0.56, k(0, -0.14, 0.09)), (0.67, k(-0.02, -0.26, 0)), (0.92, k(-0.02, -0.26, 0)), (1.05, k(0, -0.1, 0.07)), (1.16, (0, 0, 0))],
        "tail1": [(0.3, (0, 0, 34)), (0.8, (0, 0, -40))],
    })
    hurt(m, s, 0, {**burn, "ear*": [(0.1, (0, 0, -44))]})
    dodge(m, s, 0.3, burn)
    fall(m, s, 0.56, 0.17, lean=24, lay={"handR": (72, 0, 0)}, more={**burn, **{"s:flame" + str(i): [(0.3, (0, 0, 0)), (0.75, (-0.45, -0.5, -0.45)), (1.0, (-0.62, -0.7, -0.62))] for i in (1, 2, 3)}})
    return m


# ---------------------------------------------------------------- all together
WOLVES = (wolf_bones, wolf_body, wolf_claws, wolf_fur, wolf_head, wolf_mouth, wolf_eyes, wolf_tufts, head_part, wolf_parts, repr((COAT, HEAD)))

if __name__ == "__main__":
    paint.reset()
    rigs = []
    def wanted(name):
        return not ONLY or name in ONLY

    if wanted("wolf"):
        rig, body = cached("wolf", make_wolf, source_of(make_wolf, *WOLVES, repr(WOLF)))
        m = wolf_motion(rig, body, wolf_bones(1.2), 1.2)
        rigs.append(rig)
        views(m, "wolf", 1.55, (0, -1.1, 1.17), 0.9)
        film(m, "wolf", 1.55)
    if wanted("alpha"):
        rig, body = cached("alpha", make_alpha, source_of(make_alpha, *WOLVES, repr((ALPHA, OLD))))
        m = wolf_motion(rig, body, wolf_bones(**OLD), OLD["s"], old=True)
        rigs.append(rig)
        views(m, "alpha", 2.3, (0, -1.6, 1.7), 1.3)
        film(m, "alpha", 2.3)
    kit = source_of(biped_bones, hand, claws, along, paths, strap, leather, flame, pelt)
    if wanted("warden"):
        rig, body = cached("warden", make_warden, source_of(make_warden, strands, c0, repr(WARD)) + kit)
        m = warden_motion(rig, body)
        rigs.append(rig)
        views(m, "warden", 2.3, (0, -0.25, 1.7), 1.1)
        film(m, "warden", 2.3, 40)
    if wanted("kobold"):
        rig, body = cached("kobold", make_kobold, source_of(make_kobold, kobold_bones, tilt, lim_at, surf_y, repr((KOB, MOLE))) + kit)
        m = kobold_motion(rig, body)
        rigs.append(rig)
        views(m, "kobold", 1.4, (0, -0.3, 1.0), 0.8)
        film(m, "kobold", 1.4, 40)
    tick("pictures")
    if not ONLY:
        publish("creatures/1", rigs, os.path.join(OUT, "creatures", "1.glb"), 0.86)
