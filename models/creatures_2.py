"""Monsters of the Drowned Mines: drowned miner, lantern wraith, cave lurker, the Foreman."""

import os
import numpy as np
import paint
from beasts import *
from kin import *
from motion import Motion, wave, publish

ONLY = os.environ.get("ONLY", "").split()
SKIN = dict(base="8f9684", deep="4d5a55", blotch="6b5a63", lip="4a4350")


def at_ground(j, dz):
    return {k: v + (0, 0, dz) for k, v in j.items()}


def cloth(sk, b, names, color, light, seed=1, depth=0.006, freq=70, joints=(), wet=0.4, scale=1.0):
    """Heavy canvas or leather in folds that gather at the joints."""
    P = sk.P.copy()
    local, _ = along(P, b, names)
    n = noise(P, 5 / scale, 3, seed)
    turns = np.arctan2(local[:, 1], local[:, 0])
    f = np.sin(local[:, 2] * freq / scale + 2.2 * np.sin(turns * 1.0 + n * 3) + 4.5 * n)
    f = np.sign(f) * np.abs(f) ** 0.7
    near = np.full(len(P), 0.3)
    for p, r in joints:
        near = np.maximum(near, sk.near([p], r, r * 0.25, m=True))
    weave = noise(P, 190 / scale, 2, seed + 1)
    sk.push((depth * f * near + depth * 0.5 * noise(P, 13 / scale, 2, seed + 2)) + 0.0004 * weave)
    c = sk.bend(4)
    sk.fill(color, 0.86 - 0.3 * wet).shade((1 + 0.22 * f * near + 0.28 * n + 0.13 * weave)[:, None])
    sk.tint(light, np.clip(c, 0, 1) * 0.55)
    sk.tint("0f1110", np.clip(-c, 0, 1) * 0.6)
    # Tide marks: slime below, salt where it dried.
    z = P[:, 2] / scale + 0.12 * n
    sk.tint("2c3324", step(z, 0.75, 0.2) * 0.6, 0.4)
    sk.tint("a39c80", step(np.abs(z - 0.86), 0.05, 0.0) * step(noise(P, 24, 2, 9), -0.1, 0.5) * 0.35)
    return sk


def brass(sk, seed=1, amount=0.5, scale=1.0):
    """Brass gone green."""
    iron(sk, "8a6232", "3f6a55", amount, seed, scale, "e0b56c")
    sk.tint("7fa088", step(noise(sk.P, 30 * scale, 3, seed + 6), 0.25, 0.6) * step(noise(sk.P, 6 * scale, 2, seed + 7), -0.1, 0.4) * 0.6, 0.9, 0.0)
    return sk


def barnacles(beast, skin, field, mask, count, size, bone_of, seed=4):
    g = np.random.default_rng(seed)
    for i in scatter(skin, size * 1.7, mask.astype(float), seed)[:count]:
        p, n = skin.P[i], skin.N[i]
        r = size * g.uniform(0.5, 1.1)
        P, F, T = horn([p - n * r * 0.4, p + n * r * 0.35, p + n * r * 0.8], V((1.0, 0.85, 0.5)) * r, 7, 1)
        beast.bits(P, F, lambda k, p=p, n=n, r=r: k.fill("b9b3a0", 0.85).tint("5b574c", step((k.P - p) @ n, r * 0.2, -r * 0.2)).tint("231f1c", step(np.linalg.norm(k.P - p - n * r * 0.8, axis=1), r * 0.36, r * 0.15)), bone_of(p), smooth=1)


def weed(t, p, n, L, w, g, color=("26301a", "5f7038")):
    """A strand of kelp."""
    t.add(p - n * 0.004, V((0, 0, -1)) + n * 0.12, n, L, w * 1.35, color[0], color[1], 0.5, g.normal(0, 0.7), rows=4, rough=0.35, arch=0.15, blunt=0.28)


def drowned_head(beast, at, size, bone, tris, seed=1, rot=(0, 0, 0), jowl=0.0, gape=0.5, hood=None, glow=None, density=1.4, neck_bone=None, dark=1.0):
    """A bloated, long-dead face over real bone structure."""
    P, F = base_mesh("GEO-head_sculpting_realistic", 1)
    P = P - (0, -0.06, 0.29)
    x, y, z = P.T.copy()
    front = step(y, 0.02, -0.06)
    # Cheeks fall in or hang, the brow stands out, the jaw drops.
    P[:, 0] *= 1 - 0.13 * (1 - 2.2 * jowl) * front * np.exp(-(((z + 0.045) / 0.028) ** 2)) + 0.2 * jowl * step(z, -0.03, -0.09) * step(z, -0.2, -0.13)
    P[:, 1] -= 0.012 * front * np.exp(-(((z - 0.034) / 0.014) ** 2)) * step(np.abs(x), 0.08, 0.05)
    P[:, 1] -= 0.012 * jowl * front * np.exp(-((x / 0.02) ** 2) - ((z + 0.04) / 0.02) ** 2)
    P[:, 2] -= 0.022 * gape * front * step(z, -0.082, -0.1)
    h = Sculpt((-0.17, -0.18, -0.2), (0.17, 0.17, 0.2), 0.0022)
    h.solid(P, F)
    h.f = np.maximum(h.f, h.field(lambda x, y, z: np.sqrt(x * x + (y - 0.02) ** 2) - 0.125))
    h.f = np.maximum(h.f, h.field(lambda x, y, z: -0.175 - z))
    E = V((0.0357, -0.0687, 0.0077))
    h.ball(E + (0, -0.014, -0.001), (0.0185, 0.015, 0.0115), k=0.012, m=True, op="cut")
    h.limb([(0.008, -0.12, 0.028), (0.034, -0.117, 0.034), (0.066, -0.088, 0.033)], (0.008, 0.0125, 0.008), k=0.01, m=True)
    h.line([(0.02, -0.108, -0.038), (0.034, -0.1, -0.066), (0.037, -0.09, -0.1)], 0.006, 0.0055, m=True)
    h.line([(0.02, -0.108, -0.014), (0.042, -0.1, -0.02), (0.062, -0.08, -0.01)], 0.005, 0.004, m=True)
    if gape:
        h.limb([(-0.026, -0.105, -0.088), (0, -0.118, -0.088 - 0.01 * gape), (0.026, -0.105, -0.088)], (0.004, 0.013 * gape, 0.004), k=0.005, op="cut")
    hs = h.mesh()
    P = hs.P.copy()
    n, f = noise(P, 14, 4, seed), noise(P, 70, 3, seed + 1)
    hs.push(0.0007 * f + 0.0016 * n - 0.0012 * step(cells(P, 55, seed)[1] - cells(P, 55, seed)[0], 0.1, 0.0) * step(n, 0.0, 0.5))
    hs.fill(SKIN["base"], 0.36).shade((1 + 0.22 * n + 0.14 * f)[:, None])
    vein = np.abs(noise(P, 24, 3, seed + 5))
    hs.tint(SKIN["blotch"], step(noise(P, 11, 3, seed + 3), 0.0, 0.5) * 0.6).tint(SKIN["deep"], step(vein, 0.05, 0.0) * 0.55)
    hs.tint("2a2c30", hs.near([E + (0, -0.016, -0.002)], 0.036, 0.012, m=True) * 0.85).tint(SKIN["lip"], hs.near([(0.02, -0.112, -0.086), (0, -0.12, -0.08)], 0.016, 0.006, m=True) * 0.8)
    hs.tint("0c0a0b", hs.near([(0.018, -0.105, -0.09), (0, -0.108, -0.092)], 0.011 * gape + 0.003, 0.003, m=True), 0.3)
    hs.shade(dark).finish(top=0.18, ground=0, edge=0.2, light="c9cdb8")
    M = np.array(turn(*rot))
    out = lambda q: np.asarray(q, float) @ M.T * size + at
    hs.P = out(P if False else hs.P)
    hs.h *= size
    hs.normals()

    def rule(Q, W, names):
        W = np.zeros_like(W)
        q = (Q - at) @ M / size
        w = step(q[:, 2], -0.1, -0.16) if neck_bone else np.zeros(len(Q))
        if neck_bone:
            W[:, names.index(neck_bone)] = w
        W[:, names.index(bone)] = 1 - w
        return W

    beast.part(hs, tris, rule=rule, bones=[bone], density=density, reach=0.006 * size, soften=1, hide=hood)
    for x_ in (1, -1):
        c = (E + (0, 0.0015, 0)) * (x_, 1, 1)
        Q, F2 = ico(c, 0.0142, 2)

        def eye(k, c=c):
            d = (k.P - out(c)) / (0.0142 * size) @ M
            a = np.hypot(d[:, 0], d[:, 2] + 0.05)
            k.fill("b4b8a4", 0.12).tint("8d977f", step(a, 0.62, 0.5) * (d[:, 1] < 0)).tint("c8cdbd", step(a, 0.24, 0.18) * (d[:, 1] < 0))
            if glow:
                k.light(glow, step(a, 0.62, 0.3) * (d[:, 1] < 0))

        beast.bits(out(Q), F2, eye, bone, smooth=1)
    return out


def drape(top, length, arc, rx, ry, cy, folds, seed=1, deep=0.03, rag=0.2, holes=0.4, nu=150, nv=200):
    """Cloth hung around the body between two angles, 0 being the front. Rx, ry and
    cy give half width, half depth and the center at the top, middle and bottom."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    a = np.radians(arc[0] + (arc[1] - arc[0]) * u)
    pick = lambda t: np.interp(v, (0, 0.45, 1), t)
    fold = np.sin(u * folds * 2 * np.pi + 1.4 * np.sin(v * 3.1 + u * 5 + seed)) * np.interp(v, (0, 0.3, 1), (0.2, 0.75, 1.2)) * deep
    X, Y = (pick(rx) + fold) * np.sin(a), pick(cy) - (pick(ry) + fold) * np.cos(a)
    P = np.column_stack([X.ravel(), Y.ravel(), (top - v * length).ravel()])
    vv = v.ravel()
    left = length * (1 - rag * 0.5) - vv * length - rag * length * 0.55 * noise(np.column_stack([u.ravel() * 9, vv * 1.2, 0 * vv + seed]), 1.0, 3, seed) - 0.02 * noise(P, 26, 2, seed + 1)
    if holes:
        left = np.minimum(left, (np.interp(vv, (0, 0.4, 1), (0.95, 0.8, 1 - holes)) - noise(P * (1, 1, 0.45), 6.5, 2, seed + 5)) * 0.12)
    i = np.arange(nu * nv).reshape(nu, nv)
    Q = np.column_stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()])
    Q = Q[(left[Q] > 0).all(1)]
    used = np.unique(Q)
    new = np.full(len(P), -1)
    new[used] = np.arange(len(used))
    k = Skin(P[used], new[Q], 0.006, flip=False)
    away = V((np.sin(a), -np.cos(a), 0 * a)).reshape(3, -1).T[used]
    if np.mean(np.einsum("ij,ij->i", k.N, away)) < 0:
        k = Skin(k.P, k.Q[:, ::-1], 0.006, flip=False)
    k.left, k.fold, k.v = left[used], (fold / deep).ravel()[used], vv[used]
    return k


def hung(b, chains, pin, top, band):
    """Weights for a drape: loose bones below, one firm bone along the top."""

    def rule(R, W, names):
        W = np.zeros_like(W)
        d = np.stack([path_distance([b[n][1], b[n][2]], *R.T)[0] for n in chains], 1)
        w = 1 / (d + 0.02) ** 3
        w = w / w.sum(1)[:, None]
        for i, n in enumerate(chains):
            W[:, names.index(n)] += w[:, i]
        p = step(R[:, 2], top - band, top - band * 0.15)
        W *= (1 - p)[:, None]
        W[:, names.index(pin)] += p
        return W

    return rule


# ---------------------------------------------------------------- drowned miner
# He went down in the company's diving dress to clear the pumps. The dress held.
MINER = human(1.95, 1.12, 1.03, 0.75)
MINER.update({k: MINER[k] + (0.035, 0, 0) for k in ("elbow", "wrist", "knuckle", "tip")})


def miner_bones():
    j = MINER
    h = j["head"] + (0, 0.17, 0.2)
    return biped_bones(j, {
        "hose1": ("head", h, h + (0.02, 0.1, -0.1)), "hose2": ("hose1", h + (0.02, 0.1, -0.1), h + (0.04, 0.12, -0.3)), "hose3": ("hose2", h + (0.04, 0.12, -0.3), h + (0.07, 0.1, -0.52)),
    })


def make_miner():
    b, j = miner_bones(), MINER
    s = 1.95 / 1.85
    beast = Beast("foe2", b)
    lo, hi = (-0.62, -0.5, -0.01), (0.62, 0.45, 2.05)
    a = Sculpt(lo, hi, 0.0048)
    flesh(a, j, s, 1.35, belly=0.55)
    a.limb([j["pelvis"] + (0, 0, 0.02), j["spine"], j["chest"]], (0.18, 0.19, 0.2), k=0.06, flat=((0, 1, 0), 0.85))
    for p, q, r1, r2 in (("shoulder", "elbow", 0.088, 0.073), ("elbow", "wrist", 0.072, 0.062), ("hip", "knee", 0.128, 0.1), ("knee", "ankle", 0.1, 0.088)):
        a.limb([j[p], j[q]], (r1, r2), k=0.03, m=True, n=1)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    names = ["pelvis", "spine", "chest"] + [n + e for n in ("upper", "lower", "thigh", "shin") for e in "LR"]
    cloth(sk, b, names, "6c6547", "a89d74", 2, 0.0085, 62, [(j["elbow"], 0.16), (j["knee"], 0.19), (j["hip"], 0.2), (j["shoulder"], 0.15), (j["ankle"], 0.16)])
    # Seams down the limbs, patched over the knee.
    sk.finish(top=0.2, ground=0.35, span=0.7, edge=0.15)
    beast.part(sk, 4400, base=plain, split=True, bones=[x for x in b if x[:3] not in ("hos", "hea", "han", "fin", "toe", "ank")], reach=0.025, hide=lambda Q: (Q[:, 2] > j["neck"][2]) | (Q[:, 2] < 0.13) | (np.linalg.norm(np.abs(Q) * (1, 0, 0) + Q * (0, 1, 1) - j["wrist"], axis=1) < 0.04))
    # Bare hands, swollen white.
    hd = Sculpt(lo, hi, 0.0036)
    hd.limb([j["elbow"] * 0.25 + j["wrist"] * 0.75, j["wrist"]], (0.052, 0.045), k=0.02, m=True)
    grip, _ = hand(hd, j["wrist"], j["knuckle"], 0.062 * s, curl=0.86, k=0.012, thick=1.15)
    hs = hd.mesh()
    n, f = noise(hs.P, 16, 3, 3), noise(hs.P, 80, 2, 4)
    hs.push(0.0008 * f).fill(SKIN["base"], 0.36).shade((1 + 0.25 * n + 0.15 * f)[:, None]).tint(SKIN["blotch"], step(n, 0.1, 0.5) * 0.6)
    hs.tint("3b4038", np.clip(-hs.bend(4), 0, 1) * 0.6).finish(ground=0, edge=0.25)
    beast.part(hs, 1500, bones=["handL", "handR", "fingersL", "fingersR", "lowerL", "lowerR"], reach=0.01, soften=1)

    # Lead soles, brass toecaps.
    bt = boot(Sculpt(lo, hi, 0.0044), j, s, 1.3, 0.34)
    bs = leather(bt.mesh(), "33261f", "755d45", 5, 0.6)
    z, y = bs.P[:, 2], bs.P[:, 1]
    cap = step(y, j["toe"][1] + 0.09, j["toe"][1] + 0.07) * step(z, 0.13, 0.115)
    bs.tint("7d5a30", cap * 0.9, 0.4, 0.85).tint("4d7460", cap * step(noise(bs.P, 22, 3), 0.05, 0.4) * 0.8, 0.85, 0.1).tint("4b4d4f", step(z, 0.05, 0.04) * 0.9, 0.5, 0.7)
    bs.finish(top=0.2, ground=0.2, span=0.3, edge=0.3)
    beast.part(bs, 1500, base=plain, bones=["shinL", "shinR", "ankleL", "ankleR", "toesL", "toesR"], reach=0.015, soften=1)

    # Corselet: a dished collar plate with studs, bolted down over a leather bib.
    wide = Resample(a, Sculpt(lo, hi, 0.0048)).copy().solidify()
    c = wide.copy()
    N0 = j["neck"] + (0, 0.02, -0.05)
    top = c.field(lambda x, y, z: np.sqrt((x / 0.255) ** 2 + ((y + 0.04) / 0.235) ** 2) - 1)
    c.f = np.maximum(np.maximum(-blend(-(wide.f - 0.032), -(top * 0.2), 0.008), -(wide.f - 0.006)), c.field(lambda x, y, z: (N0[2] - 0.2 - 0.35 * np.maximum(0, -y - 0.05) - z)))
    c.drum(N0 + (0, -0.02, 0.0), N0 + (0, -0.045, 0.085), 0.15, 0.14, bevel=0.01, k=0.02, hole=0.12)
    c.ring(N0 + (0, -0.043, 0.075), (0, -0.28, 1), 0.147, 0.017, k=0.004)
    for i in range(10):
        t = i * 2 * np.pi / 10 + 0.3
        p = V((np.sin(t) * 0.235, -0.04 - np.cos(t) * 0.215, 1.5))
        zs = np.linspace(j["neck"][2] + 0.1, j["chest"][2] - 0.2, 150)
        d = c.sample(np.column_stack([np.full(150, p[0]), np.full(150, p[1]), zs]))
        hit = np.nonzero(d < 0)[0]
        if len(hit):
            c.ball((p[0], p[1], zs[hit[0]]), 0.017, k=0.003)
    cs = brass(c.mesh(), 3, 0.45).finish(top=0.2, ground=0, edge=0.25)
    beast.part(cs, 1500, bones=["chest"], rule=lambda Q, W, nn: solo(Q, nn, "chest"), reach=0.015, soften=1)

    # Weights on a belt, a riveted plate on one shoulder, a guard on each shin.
    g = Sculpt(lo, hi, 0.0044)
    body = Resample(wide, g)
    bl = strap(body, j["pelvis"] + (0, 0, 0.07), (0, 0.1, 1), 0.075, 0.018)
    bl.f = np.maximum(bl.f, bl.field(lambda x, y, z: np.abs(x) - 0.27))
    s2 = strap(body, j["chest"] + (0.02, 0, -0.02), (0.75, 0, 0.66), 0.055, 0.016)
    s2.f = np.maximum(s2.f, s2.field(lambda x, y, z: np.maximum(np.abs(x) - 0.24, j["pelvis"][2] + 0.06 - z)))
    bl.join(s2, 0.002)
    ls = leather(bl.mesh(), "2e221b", "7c6146", 8, 0.6).finish(ground=0, edge=0.25)
    beast.part(ls, 900, base=plain, bones=["pelvis", "spine", "chest"], reach=0.012, soften=1, hide=lambda Q: body.sample(Q) < 0.006)
    g.f[:] = 1
    for t in (-52, -26, 0, 26, 52, 150, 180, 210):
        w = V((np.sin(np.radians(t)), -np.cos(np.radians(t)), 0))
        p = j["pelvis"] + (0, 0, 0.07) - w * (0, 0, 0)
        for r_ in np.linspace(0.45, 0.05, 90):
            if body.sample([p + w * r_])[0] < 0.012:
                break
        g.box(p + w * (r_ + 0.018) + (0, 0, -0.03 - 0.1 * w[1] * 0.1), (0.036, 0.022, 0.062), rot=(0, 0, t), bevel=0.012, k=0.0)
    sh = j["shoulder"] * (1, 1, 1) + (0.028, 0.0, 0.0)
    pl = Sculpt(lo, hi, 0.0044)
    for i, (dz, r_) in enumerate(((0.035, 0.125), (-0.045, 0.118), (-0.115, 0.11))):
        q = Sculpt(lo, hi, 0.0044)
        q.ball(sh + (0.004 * i, 0, dz), (r_, r_ * 1.12, 0.085), rot=(0, 20, 0)).ball(sh + (0.004 * i, 0, dz - 0.022), (r_ - 0.014, r_ * 1.12 - 0.014, 0.08), rot=(0, 20, 0), k=0.004, op="cut")
        q.box(sh + (0, 0, dz - 0.1), (0.3, 0.3, 0.1), rot=(0, 20, 0), k=0.004, op="cut")
        q.box(sh + (-0.17, 0, dz), (0.1, 0.3, 0.2), k=0.004, op="cut")
        pl.join(q, 0.0)
        for y_ in (-0.08, -0.03, 0.03, 0.08):
            pl.ball(sh + (r_ * 0.9, y_, dz - 0.0), 0.011, k=0.002)
    for x_ in (1, -1):
        K, A = j["knee"] * (x_, 1, 1), j["ankle"] * (x_, 1, 1)
        g.ball(K + (0, -0.075, 0.02), (0.082, 0.05, 0.09), k=0.0)
        g.box(K * 0.5 + A * 0.5 + (0, -0.082, 0.02), (0.058, 0.02, 0.13), rot=(-6, 0, 0), bevel=0.012, k=0.01)
        for z_ in (0.1, -0.08):
            g.ball(K * 0.5 + A * 0.5 + (0.035, -0.105, z_), 0.01, k=0.002).ball(K * 0.5 + A * 0.5 + (-0.035, -0.105, z_), 0.01, k=0.002)
    ws = iron(g.mesh(), "4e4b48", amount=0.6, seed=7).finish(top=0.15, ground=0.2, span=0.5, edge=0.25)
    beast.part(ws, 1300, rule=lambda Q, W, nn: solo(Q, nn, "pelvis", ("shinL", (Q[:, 2] < 0.75) * (Q[:, 0] > 0) * 1.0), ("shinR", (Q[:, 2] < 0.75) * (Q[:, 0] <= 0) * 1.0)), bones=["pelvis"], reach=0.012, soften=1, hide=lambda Q: body.sample(Q) < 0.0)
    ps = iron(pl.mesh(), "514d49", amount=0.6, seed=12).finish(top=0.2, ground=0, edge=0.3)
    beast.part(ps, 800, rule=lambda Q, W, nn: solo(Q, nn, "upperL", ("clavL", step(Q[:, 2], sh[2] - 0.03, sh[2] + 0.04) * 0.6)), bones=["upperL"], reach=0.012, soften=1)

    # The helmet. The front glass is gone and he looks out.
    H = j["head"] + (0, -0.02, 0.115)
    R = 0.178
    e = Sculpt(H - 0.3, H + 0.3, 0.0034)
    e.ball(H, (R, R * 1.06, R * 1.08))
    e.ball(H, (R - 0.014, R * 1.06 - 0.014, R * 1.08 - 0.014), op="cut", k=0)
    front = V((0, -0.985, -0.1))
    e.drum(H + front * 0.12, H + front * (R + 0.032), 0.105, 0.102, bevel=0.007, k=0.01)
    e.drum(H + front * 0.02, H + front * (R + 0.08), 0.082, 0.082, bevel=0.002, op="cut")
    for i in range(8):
        t = i * np.pi / 4
        e.ball(H + front * (R + 0.032) + V((np.cos(t) * 0.093, 0.0, np.sin(t) * 0.093)), 0.0095, k=0.002)
    for x_ in (1, -1):
        w = V((0.93 * x_, -0.33, 0.05))
        w /= np.linalg.norm(w)
        e.drum(H + w * 0.13, H + w * (R + 0.022), 0.065, 0.063, bevel=0.006, k=0.008)
        e.drum(H + w * (R + 0.004), H + w * (R + 0.06), 0.048, 0.048, bevel=0.002, op="cut")
        up = np.cross(w, (0, 0, 1))
        up /= np.linalg.norm(up)
        for q_ in (-0.022, 0.022):
            e.limb([H + w * (R + 0.016) + up * q_ - (0, 0, 0.05), H + w * (R + 0.02) + up * q_ + (0, 0, 0.05)], (0.006, 0.006), k=0.002, n=1)
            e.limb([H + w * (R + 0.016) + up * -0.05 + (0, 0, q_), H + w * (R + 0.02) + up * 0.05 + (0, 0, q_)], (0.006, 0.006), k=0.002, n=1)
    e.drum(H + (0, 0.03, R * 0.95), H + (0, 0.035, R + 0.05), 0.038, 0.034, bevel=0.006, k=0.012)
    e.drum(H + (0, 0.14, 0.09), H + (0, 0.205, 0.125), 0.036, 0.033, bevel=0.005, k=0.01)
    e.drum(H + (0, 0, -R * 1.3), H + (0, 0, -R * 0.72), 0.125, 0.125, bevel=0.002, op="cut")
    e.ring(H + (0, 0, -R * 0.76), (0, 0, 1), 0.133, 0.015, k=0.005)
    # A heavy dent with a split in it.
    crack = [H + V(v) for v in ((0.075, -0.09, 0.15), (0.095, -0.045, 0.14), (0.1, 0.0, 0.135), (0.12, 0.05, 0.13))]
    es = e.mesh()
    out_ = es.P - H
    out_ /= np.linalg.norm(out_, axis=1)[:, None]
    es.P -= out_ * (0.034 * step(np.linalg.norm(es.P - H - (0.1, -0.03, 0.15), axis=1), 0.085, 0.015))[:, None]
    brass(es.normals(), 9, 0.5)
    es.tint("0b0a09", es.near(crack, 0.008, 0.003))
    es.finish(top=0.2, ground=0, edge=0.3)
    beast.part(es, 2100, bone="head", density=1.2, reach=0.009, soften=1)
    # What is left of the glass.
    for i, t in enumerate((20, 75, 150, 215, 265, 320)):
        o = V((np.cos(np.radians(t)), 0, np.sin(np.radians(t))))
        side = V((-o[2], 0, o[0]))
        L = (0.018, 0.03, 0.014, 0.034, 0.02, 0.026)[i]
        q = H + front * (R + 0.012)
        pts = V([q + o * 0.084 + side * 0.02, q + o * 0.084 - side * 0.022, q + o * (0.084 - L), q + o * 0.084 + front * 0.006])
        beast.bits(pts, V([[0, 1, 2], [0, 3, 2], [1, 2, 3], [0, 1, 3]]), lambda k: k.fill("4c5f57", 0.05), "head", smooth=1)
    drowned_head(beast, H + (0, -0.018, -0.012), 0.98, "head", 1300, 2, gape=0.8, hood=lambda Q: (Q[:, 1] > H[1] + 0.0) | (Q[:, 2] < H[2] - 0.19), density=1.5)

    # Torn air hose.
    p0, p1, p2, p3 = b["hose1"][1], b["hose2"][1], b["hose3"][1], b["hose3"][2]
    ho = Sculpt(V((-0.15, p0[1] - 0.12, p3[2] - 0.1)), V((0.25, p2[1] + 0.15, p0[2] + 0.12)), 0.0034)
    path = spline([p0 + (0, -0.03, -0.02), p0 + (0.005, 0.05, 0.0), p1, p2, p3], 8)
    ho.limb(path, 0.024, n=1)
    ho.limb([path[-1] - (path[-1] - path[-4]), path[-1] + (path[-1] - path[-4]) * 0.3], (0.016, 0.017), op="cut", k=0.002, n=1)
    hh = ho.mesh()
    d, t = path_distance(path, *hh.P.T)
    rib = np.sin(t * 330)
    hh.push(0.0026 * rib).fill("2c2a27", 0.6).shade((1 + 0.3 * rib + 0.25 * noise(hh.P, 30, 2))[:, None]).tint("8a8168", step(t + 0.02 * noise(hh.P, 50), 0.965, 0.99)).finish(ground=0, edge=0.2)
    beast.part(hh, 650, bones=["hose1", "hose2", "hose3"], reach=0.01, soften=1, density=0.7)

    # A pick, both points worn blunt.
    G = grip * (-1, 1, 1)
    pk = Sculpt(G + (-0.09, -0.75, -0.5), G + (0.09, 0.42, 0.5), 0.0036)
    pk.limb([G + (0, 0.36, 0.0), G, G + (0, -0.55, 0.0)], (0.023, 0.0205, 0.024), k=0, flat=((1, 0, 0), 0.8))
    ks = planks(pk.mesh(), (0, 1, 0), "5b452f", 3).finish(ground=0, edge=0.3)
    beast.part(ks, 350, bone="handR", reach=0.008, soften=1)
    pk.f[:] = 1
    q = G + (0, -0.55, 0)
    pk.box(q, (0.034, 0.05, 0.06), bevel=0.01)
    pk.limb([q + (0, 0.0, 0.04), q + (0, -0.015, 0.2), q + (0, 0.05, 0.4)], (0.03, 0.024, 0.006), k=0.01, flat=((1, 0, 0), 0.75))
    pk.limb([q + (0, 0.0, -0.04), q + (0, -0.015, -0.18), q + (0, 0.035, -0.34)], (0.03, 0.028, 0.02), k=0.01, flat=((0, 1, 0), 0.6))
    hs = iron(pk.mesh(), "55534f", amount=0.55, seed=14).finish(ground=0, edge=0.35)
    beast.part(hs, 520, bone="handR", reach=0.008, soften=1)
    # Weed and barnacles.
    g_ = np.random.default_rng(3)
    t = Tufts()
    drape_on = lambda k, m, gap, L, w: [weed(t, k.P[i], k.N[i], L * g_.uniform(0.6, 1.3), w, g_) for i in scatter(k, gap, m.astype(float), 6)]
    drape_on(cs, (np.abs(cs.N[:, 2]) < 0.6) * (cs.P[:, 2] < N0[2] - 0.05) * (noise(cs.P, 6, 2, 4) > 0.0), 0.07, 0.26, 0.026)
    drape_on(es, (es.P[:, 2] > H[2] + 0.06) * (es.P[:, 1] > H[1] - 0.05) * (es.N[:, 2] < 0.75) * (noise(es.P, 7, 2, 2) > 0.1), 0.075, 0.2, 0.022)
    drape_on(ls, (ls.P[:, 2] < j["pelvis"][2] + 0.13) * (noise(ls.P, 8, 2, 7) > 0.05), 0.08, 0.24, 0.024)
    beast.tufts(t)
    barnacles(beast, cs, None, (cs.P[:, 0] < -0.02) * (cs.N[:, 2] > 0.1) * (noise(cs.P, 8, 2, 5) > 0.1), 14, 0.015, lambda p: "chest")
    barnacles(beast, es, None, (es.P[:, 0] < -0.06) * (es.P[:, 1] > H[1] - 0.05) * (np.linalg.norm(es.P - H, axis=1) > 0.175) * (noise(es.P, 9, 2, 5) > 0.0), 12, 0.013, lambda p: "head", 7)
    return beast.build(1024)


def solo(Q, names, bone, *more):
    W = np.zeros((len(Q), len(names)))
    left = np.ones(len(Q))
    for n, w in more:
        W[:, names.index(n)] = w
        left -= w
    W[:, names.index(bone)] += left
    return W


def near_bone(Q, names, b, use, swap={}):
    """Everything goes whole to its closest bone."""
    d = np.stack([path_distance([b[n][1], b[n][2]], *Q.T)[0] for n in use], 1)
    W = np.zeros((len(Q), len(names)))
    for i, n in enumerate(d.argmin(1)):
        W[i, names.index(swap.get(use[n], use[n]))] = 1
    return W


def miner_motion(rig, body, s=1.05):
    k = lambda *v: V(v) * s
    m = Motion(rig, body, miner_bones(), LIMBS, loose={"hose1": (300, 20), "hose2": (150, 13, 0.6), "hose3": (90, 10, 0.8)}, stance={
        "root": k(0, 0.02, -0.06), "root_r": (0, 3, 0), "spine": (6, 0, 0), "chest": (6, 0, -14), "neck": (2, 0, 6), "head": (-8, -6, 8),
        "upperR": (-24, 14, 0), "lowerR": (-52, 0, 0), "handR": (6, 0, 0), "upperL": (6, -10, 0), "lowerL": (-22, 0, 0), "footL": k(0.03, -0.13, 0), "footR": k(-0.04, 0.12, 0),
    })
    # Everything he does drags, as if the water were still around him.
    m.clip("idle", {
        "root": lambda t: k(0.03, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.01) * np.sin(4 * np.pi * t / 3), "root_r": wave((0, 2.5, 0), 1),
        "spine": wave((2, 1.5, 0), 1, 0.1), "chest": wave((2.5, 0, 3), 1, 0.2), "s:chest": wave((0.012, 0, 0.018), 2, 0.1), "head": wave((3, 5, 6), 1, 0.4),
        "upperL": wave((7, 0, 0), 1, 0.3), "lowerL": wave((6, 0, 0), 1, 0.45), "handL": wave((8, 0, 0), 1, 0.55), "upperR": wave((3, 0, 0), 1, 0.35), "handR": wave((4, 0, 0), 1, 0.5), "fingersL": wave((0, 10, 0), 2),
    })
    chop = {
        "root": [(0.24, k(0, 0.12, 0.02)), (0.45, k(0, -0.26, -0.13)), (0.6, k(0, -0.28, -0.17))],
        "root_r": [(0.24, (-7, 0, -16)), (0.45, (9, 0, 12)), (0.6, (11, 0, 14))], "spine": [(0.24, (-10, 0, -12)), (0.45, (15, 0, 10)), (0.6, (17, 0, 12))], "chest": [(0.24, (-12, 0, -18)), (0.44, (15, 0, 16)), (0.6, (17, 0, 20))],
        "head": [(0.24, (10, 0, 18)), (0.45, (-16, 0, -10)), (0.6, (-14, 8, -14))],
        "upperR": [(0.24, (-104, 22, 0)), (0.35, (-122, 14, 0)), (0.45, (-52, -8, 0)), (0.57, (-14, -12, 0)), (0.72, (0, 0, 0))],
        "lowerR": [(0.24, (-20, 0, 0)), (0.35, (-32, 0, 0)), (0.45, (34, 0, 0)), (0.6, (34, 0, 0))], "handR": [(0.24, (-28, 0, 0)), (0.36, (-36, 0, 0)), (0.45, (48, 0, 0)), (0.6, (40, 0, 0))],
        "upperL": [(0.24, (-46, 0, 0)), (0.45, (36, -22, 0)), (0.62, (38, -22, 0))], "lowerL": [(0.24, (-40, 0, 0)), (0.45, (0, 0, 0))],
        "footR": [(0.22, (0, 0, 0)), (0.33, k(0, -0.2, 0.13)), (0.43, k(0, -0.38, 0)), (0.62, k(0, -0.38, 0)), (0.76, k(0, -0.16, 0.07)), (0.88, (0, 0, 0))],
    }
    m.clip("attack", chop)
    # Armored: he takes it on the shoulder plate and barges through.
    m.clip("special", {
        "root": [(0.26, k(0, 0.12, -0.12)), (0.5, k(0, 0.14, -0.16)), (0.7, k(0, -0.44, -0.06)), (0.84, k(0, -0.44, -0.1)), (1.02, k(0, -0.16, -0.04))],
        "root_r": [(0.26, (4, 0, -34)), (0.5, (10, 0, -46)), (0.7, (14, 0, -58)), (0.86, (12, 0, -56)), (1.02, (4, 0, -20))],
        "spine": [(0.3, (12, 8, -4)), (0.5, (16, 12, -4)), (0.7, (4, 10, -4))], "chest": [(0.3, (12, 8, -8)), (0.5, (16, 12, -8)), (0.7, (2, 12, -8))], "head": [(0.3, (8, 0, 34)), (0.5, (12, 0, 42)), (0.7, (-4, 0, 52)), (0.88, (0, 0, 48))],
        "upperL": [(0.3, (-36, 14, 0)), (0.7, (-40, 20, 0)), (0.9, (-34, 18, 0))], "lowerL": [(0.3, (-86, 0, 0)), (0.9, (-84, 0, 0))],
        "upperR": [(0.3, (26, 14, 0)), (0.7, (40, 26, 0))], "lowerR": [(0.7, (22, 0, 0))],
        "footL": [(0.5, (0, 0, 0)), (0.6, k(0, -0.28, 0.13)), (0.69, k(0, -0.46, 0)), (0.92, k(0, -0.46, 0)), (1.05, k(0, -0.2, 0.08)), (1.16, (0, 0, 0))],
    })
    hurt(m, s, 0.45)
    dodge(m, s, 0.2)
    fall(m, s, 0.97, 0.26, lean=8, lay={"handR": (72, 0, 0)})
    return m


# ---------------------------------------------------------------- lantern wraith
# A search party's lamp, still searching. The coat that carried it is empty below
# the ribs; what is left of its bearer grew into the hook.
WRAITH = dict(
    pelvis=(0, 0.1, 0.98), spine=(0, 0.13, 1.14), chest=(0, 0.08, 1.38), neck=(0, -0.1, 1.64), head=(0, -0.18, 1.7), top=(0, -0.22, 1.98),
    clav=(0.05, -0.04, 1.58), shoulder=(0.22, 0.0, 1.58), elbow=(0.36, 0.04, 1.26), wrist=(0.44, -0.16, 0.98), knuckle=(0.46, -0.21, 0.88), tip=(0.44, -0.25, 0.7),
)
ARC = [(0, 0.2, 1.56), (0.0, 0.26, 1.86), (0, 0.1, 2.2), (0, -0.22, 2.32), (0, -0.52, 2.2), (0, -0.56, 2.08)]


def wraith_bones():
    e = {"hook1": ("chest", ARC[0], ARC[2]), "hook2": ("hook1", ARC[2], ARC[4])}
    p = V(ARC[5])
    e["lamp"] = ("hook2", p, p + (0, 0, -0.42))
    e["flame1"], e["flame2"] = ("lamp", p + (0, 0, -0.38), p + (0, 0, -0.27)), ("flame1", p + (0, 0, -0.27), p + (0, 0, -0.12))
    for i in range(6):
        t = np.radians(30 + 60 * i)
        for n in range(3):
            r = lambda q: V((np.sin(t) * (0.17 + 0.06 * q), 0.1 + 0.05 * q - np.cos(t) * (0.15 + 0.045 * q), 0.98 - 0.29 * q))
            e[f"rag{i}{n}"] = ("pelvis" if n == 0 else f"rag{i}{n - 1}", r(n), r(n + 1))
    for s, x in (("L", 1), ("R", -1)):
        e["sleeve" + s] = ("lower" + s, V((0.4, -0.05, 1.1)) * (x, 1, 1), V((0.42, 0.0, 0.82)) * (x, 1, 1))
    return biped_bones(WRAITH, e)


def make_wraith():
    b = wraith_bones()
    j = {k: V(v, float) for k, v in WRAITH.items()}
    beast = Beast("foe3", b)
    lo, hi = (-0.62, -0.5, 0.6), (0.62, 0.48, 2.1)
    # Ribs and arms: skin dried onto bone.
    a = Sculpt(lo, hi, 0.0042)
    a.limb([j["pelvis"] + (0, 0, -0.1), j["spine"], j["chest"], j["neck"]], (0.045, 0.05, 0.1, 0.05), k=0.04)
    a.ball(j["chest"] + (0, -0.03, 0.04), (0.13, 0.11, 0.17), rot=(-24, 0, 0), k=0.04)
    a.limb([j["clav"], j["shoulder"]], (0.04, 0.045), k=0.03, m=True)
    H, E, W = j["shoulder"], j["elbow"], j["wrist"]
    a.limb([H, H * 0.5 + E * 0.5, E], (0.042, 0.03, 0.032), k=0.02, m=True)
    a.limb([E, E * 0.7 + W * 0.3, W], (0.032, 0.03, 0.022), k=0.015, m=True)
    a.limb([E * 0.8 + W * 0.2 + (0.012, 0.0, 0), W + (0.008, 0, 0.02)], (0.012, 0.012), k=0.008, m=True)
    _, ends = hand(a, W, j["knuckle"], 0.072, n=4, curl=0.3, k=0.007, thick=0.72)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    n, f = noise(sk.P, 13, 4, 2), noise(sk.P, 60, 3, 3)
    way = paths(sk.P, b, ["upperL", "upperR", "lowerL", "lowerR", "handL", "handR", "chest", "spine"])
    sinew = streaks(sk.P, way, 120, 0.1, 4)
    sk.push(0.0022 * sinew + 0.0006 * f).fill("6d7262", 0.45).shade((1 + 0.4 * sinew + 0.25 * n)[:, None]).tint("3b3f3a", step(n, 0.1, 0.5) * 0.6)
    sk.tint("241e1b", step(sk.P[:, 2], 0.98, 0.72) * (np.abs(sk.P[:, 0]) > 0.3) * 0.8).finish(ground=0, edge=0.35, light="b8b59c")
    beast.part(sk, 3000, base=plain, split=True, bones=["pelvis", "spine", "chest", "neck"] + [q + e for q in ("clav", "upper", "lower", "hand", "fingers") for e in "LR"], reach=0.015, soften=1, hide=lambda Q: np.abs(Q[:, 0]) < 0.19)
    claws(beast, ends, 0.055, ("fingers", "hand"), ("1c1714", "6b5f4a"), 0.3)

    # Oilskin coat: shoulders, cape and collar as a shell, with sleeves.
    c = Sculpt(lo, hi, 0.0046)
    c.limb([j["pelvis"] + (0, 0, -0.06), j["spine"], j["chest"] + (0, 0, 0.02), j["neck"] + (0, 0.05, -0.02)], (0.155, 0.15, 0.185, 0.13), k=0.05, flat=((0, 1, 0), 0.86))
    c.limb([j["clav"] + (0, 0.02, 0.02), H + (0.01, 0, 0.015)], (0.11, 0.095), k=0.05, m=True)
    c.limb([H, E, E * 0.42 + W * 0.58], (0.092, 0.085, 0.1), k=0.04, m=True)
    c.limb([H + (0.0, 0.02, 0.0), H + (0.05, 0.03, -0.12)], (0.115, 0.125), k=0.02, m=True, n=1)
    solid = c.copy()
    c.limb([E * 0.7 + W * 0.3, E * 0.42 + W * 0.58, W * 1.1 - E * 0.1], (0.06, 0.085, 0.1), k=0.004, m=True, op="cut", n=1)
    cs = c.mesh()
    cloth(cs, b, ["pelvis", "spine", "chest", "upperL", "upperR", "lowerL", "lowerR"], "39362b", "8d8662", 5, 0.0075, 52, [(E, 0.17), (H, 0.16), (j["spine"], 0.22)], 0.85)
    P = cs.P
    seam = step(np.abs(P[:, 0]), 0.012, 0.004) * (P[:, 1] < 0.05)
    cs.push(-0.005 * seam).tint("0f0f0d", seam * 0.8)
    cs.tint("0c0c0a", (solid.sample(P) < -0.012) * 0.9)
    cs.tint("7a4a1e", step(P[:, 2], 1.3, 1.62) * step(cs.N[:, 1], -0.2, -0.8) * 0.28)
    cs.finish(top=0.22, ground=0, edge=0.3)
    beast.part(cs, 3000, base=plain, split=True, bones=["pelvis", "spine", "chest", "neck", "clavL", "clavR", "upperL", "upperR", "lowerL", "lowerR"], reach=0.02)
    for i in range(4):
        z_ = 1.12 + i * 0.1
        y_ = [y for y in np.linspace(-0.4, 0.1, 160) if c.sample([(0.035, y, z_)])[0] < 0][0]
        Q, F, _ = horn([(0.035, y_ + 0.008, z_), (0.035, y_ - 0.008, z_), (0.035, y_ - 0.011, z_)], (0.016, 0.016, 0.009), 8, 1)
        beast.bits(Q, F, lambda k: k.fill("8a6232", 0.4, 0.8), "spine" if z_ < 1.3 else "chest", smooth=1)

    # Hood: deep, with a drowned face far back in it.
    h = Sculpt(j["head"] + (-0.26, -0.3, -0.24), j["head"] + (0.26, 0.32, 0.36), 0.0038)
    T = j["head"] + (0, 0.02, 0.1)
    h.ball(T, (0.148, 0.18, 0.185), rot=(-14, 0, 0))
    h.limb([T + (0, 0.1, 0.08), T + (0, 0.2, 0.07), T + (0, 0.27, -0.01)], (0.1, 0.055, 0.02), k=0.06)
    h.limb([T + (0, 0.05, -0.12), j["neck"] + (0, 0.05, -0.04)], (0.13, 0.15), k=0.05)
    h.limb([T + (-0.115, -0.045, -0.13), T + (-0.126, -0.085, 0.03), T + (0, -0.125, 0.157), T + (0.126, -0.085, 0.03), T + (0.115, -0.045, -0.13)], (0.022, 0.024, 0.028, 0.024, 0.022), k=0.03)
    h.ball(T + (0, -0.085, -0.005), (0.115, 0.17, 0.145), rot=(-10, 0, 0), k=0.012, op="cut")
    hs = h.mesh()
    cloth(hs, b, ["head", "neck"], "39362b", "8d8662", 8, 0.007, 60, [(T, 0.3)], 0.85)
    inner = step(np.linalg.norm((hs.P - T - (0, -0.085, -0.005)) / (0.115, 0.17, 0.145), axis=1), 1.12, 1.03)
    hs.tint("0a0a08", inner * 0.9).finish(top=0.22, ground=0, edge=0.3)
    beast.part(hs, 1500, rule=lambda Q, W, nn: solo(Q, nn, "head", ("chest", step(Q[:, 2], T[2] - 0.09, T[2] - 0.2))), bones=["head"], reach=0.015, soften=1)
    drowned_head(beast, T + (0, -0.0, -0.02), 0.86, "head", 1100, 6, rot=(4, 0, 0), jowl=-0.35, gape=1.1, hood=lambda Q: Q[:, 1] > T[1] + 0.0, glow="c86a12", density=1.3, dark=0.62)

    # Below the ribs only strips.
    chains = [f"rag{i}{n}" for i in range(6) for n in range(3)]
    for seed, arc, rx, ry, L, folds, tris in ((3, (12, 348), (0.165, 0.2, 0.34), (0.15, 0.17, 0.3), 0.9, 9, 2400), (7, (-150, 150), (0.12, 0.15, 0.24), (0.11, 0.13, 0.2), 0.72, 7, 900)):
        d = drape(1.02, L, arc, rx, ry, (0.09, 0.12, 0.23), folds, seed, 0.022, 0.75, 0.5)
        w = noise(d.P, 150, 2, seed)
        n = noise(d.P, 6, 3, seed)
        d.fill("39362b", 0.5).shade((0.95 + 0.42 * d.fold + 0.2 * n + 0.12 * w)[:, None])
        d.tint("8d8662", step(d.fold, 0.6, 1.1) * 0.4).tint("20261a", step(d.v, 0.2, 0.9) * 0.6).tint("6e6a50", step(d.left, 0.012, 0.003) * 0.6)
        d.finish(top=0, ground=0, edge=0.2)
        beast.part(d, tris, rule=hung(b, chains, "pelvis", 1.02, 0.1), bones=["pelvis"], reach=0.012, soften=0, density=0.75)

    # The spine goes on up into an iron crook.
    k = Sculpt((-0.14, -0.7, 1.35), (0.14, 0.42, 2.48), 0.0038)
    k.limb(ARC, (0.03, 0.03, 0.026, 0.023, 0.019, 0.015), k=0)
    g = np.random.default_rng(2)
    p = spline(ARC, 6)
    for i in range(13):
        q = p[i]
        d = p[i + 1] - p[i]
        d /= np.linalg.norm(d)
        back = np.cross(d, (1, 0, 0))
        r = 0.043 * (1 - i / 22)
        k.ball(q, (r * 1.05, r * 0.75, r * 0.75), k=0.012)
        k.limb([q, q - back * r * 1.9 - d * 0.012], (r * 0.4, r * 0.13), k=0.012, n=1)
        k.limb([q + (r * 0.6, 0, 0), q + (r * 1.6, 0, 0) - back * r * 0.4], (r * 0.35, r * 0.15), k=0.01, m=False, n=1)
        k.limb([q - (r * 0.6, 0, 0), q - (r * 1.6, 0, 0) - back * r * 0.4], (r * 0.35, r * 0.15), k=0.01, m=False, n=1)
    e = V(ARC[5])
    k.limb([e + (0, 0.0, 0.02), e + (0, 0.012, -0.03), e + (0, -0.02, -0.055), e + (0, -0.055, -0.03)], (0.014, 0.012, 0.011, 0.007), k=0.004)
    ks = k.mesh()
    d, t = path_distance(p, *ks.P.T)
    bone_ = step(t, 0.62, 0.42)
    iron(ks, "4b4845", amount=0.6, seed=5)
    n, f = noise(ks.P, 18, 3, 2), noise(ks.P, 90, 2, 3)
    ks.col += (np.clip(rgb("a3987a") * (1 + 0.3 * n + 0.2 * f)[:, None], 0, 1) - ks.col) * bone_[:, None]
    ks.metal *= 1 - bone_
    ks.rough += (0.6 - ks.rough) * bone_
    ks.tint("2d2a22", np.clip(-ks.bend(4), 0, 1) * bone_ * 0.8).finish(ground=0, edge=0.3)
    beast.part(ks, 1500, rule=lambda Q, W, nn: solo(Q, nn, "hook1", ("hook2", step(path_distance(p, *Q.T)[1], 0.42, 0.62) * 1.0), ("chest", step(path_distance(p, *Q.T)[1], 0.14, 0.03))), bones=["hook1"], reach=0.01, soften=1)

    # The lamp: a storm lantern as big as a bucket.
    L = e + (0, -0.02, -0.25)
    l = Sculpt(L - (0.17, 0.17, 0.26), L + (0.17, 0.17, 0.26), 0.003)
    l.ring(e + (0, -0.02, -0.075), (0, 1, 0), 0.03, 0.007)
    l.drum(L + (0, 0, 0.115), L + (0, 0, 0.165), 0.1, 0.035, bevel=0.006).drum(L + (0, 0, 0.098), L + (0, 0, 0.117), 0.118, 0.112, bevel=0.005, k=0.003)
    l.drum(L + (0, 0, -0.18), L + (0, 0, -0.118), 0.112, 0.1, bevel=0.008).ring(L + (0, 0, -0.118), (0, 0, 1), 0.102, 0.01, k=0.004)
    l.drum(L + (0, 0, -0.195), L + (0, 0, -0.178), 0.088, 0.088, bevel=0.004, k=0.003)
    for i in range(6):
        t = i * np.pi / 3 + 0.2
        o = V((np.cos(t), np.sin(t), 0)) * 0.104
        l.limb([L + o + (0, 0, -0.12), L + o * 1.07, L + o + (0, 0, 0.105)], (0.0068, 0.0068, 0.0068), k=0.002)
    l.ring(L, (0, 0, 1), 0.111, 0.006, k=0.002)
    ls = iron(l.mesh(), "4e4a45", amount=0.45, seed=9)
    near = step(np.linalg.norm((ls.P - L)[:, :2], axis=1), 0.112, 0.09) * step(np.abs(ls.P[:, 2] - L[2]), 0.13, 0.11)
    ls.tint("d98a3a", near * step(ls.N @ V((0, 0, 1)) * -np.sign(ls.P[:, 2] - L[2]), 0.2, 0.9) * 0.7).finish(ground=0, edge=0.35)
    beast.part(ls, 1500, bone="lamp", reach=0.007, soften=1)
    flame(beast, L + (0, 0, -0.13), 0.25, 0.062, ("flame1", "flame2"), seed=4, tongues=6, tris=600)
    # Weed on the crook, drips of cloth from the hood.
    t = Tufts()
    for i in scatter(ks, 0.055, ((ks.P[:, 2] > 1.75) * (ks.N[:, 2] < 0.0) * (noise(ks.P, 7, 2, 3) > -0.1)).astype(float), 4):
        weed(t, ks.P[i], ks.N[i], g.uniform(0.1, 0.3), 0.022, g)
    for i in scatter(cs, 0.075, ((cs.P[:, 2] > 1.2) * (np.abs(cs.P[:, 0]) > 0.17) * (np.abs(cs.N[:, 2]) < 0.4) * (noise(cs.P, 6, 2, 3) > 0.15)).astype(float), 4):
        weed(t, cs.P[i], cs.N[i], g.uniform(0.1, 0.26), 0.024, g)
    beast.tufts(t)
    return beast.build(1024)


def wraith_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    loose = {"lamp": (150, 15, 0.85), "flame1": (420, 26), "flame2": (200, 18)}
    for i in range(6):
        loose.update({f"rag{i}0": (110, 13, 0.3), f"rag{i}1": (60, 10, 0.5), f"rag{i}2": (36, 8, 0.5)})
    arms = {q: LIMBS[q] for q in ("armL", "armR")}
    m = Motion(rig, body, wraith_bones(), arms, loose=loose, stance={
        "root": k(0, 0, 0.02), "spine": (6, 0, 0), "chest": (8, 0, 0), "head": (-4, 0, 0), "upperL": (-30, -16, 0), "lowerL": (-40, 0, 0), "handL": (24, 0, 0), "upperR": (-18, 20, 0), "lowerR": (-52, 0, 0), "handR": (30, 0, 0), "lamp": (0, 0, 0),
    })
    burn = flicker(("flame1", "flame2"), 0.2, 0.8)
    drift = {f"rag{i}{n}": wave((4 + 3 * n, 4 + 3 * n, 0), 1 + (i % 2), 0.17 * i - 0.14 * n) for i in range(6) for n in range(3)}
    m.clip("idle", {
        **burn, **drift,
        "root": lambda t: k(0.03, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.045) * np.sin(2 * np.pi * t / 3 + 1), "root_r": wave((3, 3, 0), 1, 0.2), "chest": wave((3, 0, 4), 1, 0.35), "head": wave((4, 5, 10), 1, 0.5),
        "hook1": wave((2, 2, 0), 1, 0.1), "hook2": wave((3, 0, 0), 1, 0.2), "lamp": wave((5, 6, 0), 1, 0.3),
        "upperL": wave((8, 4, 0), 1, 0.1), "lowerL": wave((8, 0, 0), 1, 0.3), "handL": wave((12, 0, 0), 1, 0.45), "upperR": wave((8, 4, 0), 1, 0.6), "lowerR": wave((8, 0, 0), 1, 0.8), "handR": wave((12, 0, 0), 1, 0.95), "fingers*": wave((0, 12, 0), 2, 0.1),
    })
    m.clip("attack", {
        **burn,
        "root": [(0.22, k(0, 0.16, 0.1)), (0.45, k(0, -0.42, -0.05)), (0.6, k(0, -0.42, -0.08))], "root_r": [(0.22, (-14, 0, -14)), (0.45, (20, 0, 14)), (0.6, (18, 0, 18))],
        "spine": [(0.22, (-10, 0, -10)), (0.45, (10, 0, 10))], "chest": [(0.22, (-14, 0, -18)), (0.45, (12, 0, 18)), (0.6, (12, 0, 22))], "head": [(0.22, (12, 0, 20)), (0.45, (-22, 0, -14))],
        "hook1": [(0.22, (-6, 0, 0)), (0.45, (-10, 0, 0))],
        "upperR": [(0.22, (-96, 36, 0)), (0.33, (-124, 28, 0)), (0.45, (-68, -8, 0)), (0.57, (-26, -22, 0))], "lowerR": [(0.22, (-20, 0, 0)), (0.45, (44, 0, 0)), (0.6, (36, 0, 0))], "handR": [(0.33, (-50, 0, 0)), (0.45, (4, 0, 0)), (0.6, (10, 0, 0))],
        "fingersR": [(0.3, (0, 30, 0)), (0.45, (0, 10, 0)), (0.58, (0, -30, 0))], "upperL": [(0.22, (-20, 0, 0)), (0.45, (60, -26, 0)), (0.62, (60, -26, 0))],
    })
    # Burns everyone: it rises, the lamp swings out on its crook and the flame pours over.
    big = [(0.3, (0.1, 0.1, 0.1)), (0.5, (0.5, 0.4, 0.5)), (0.68, (2.6, 1.7, 2.6)), (0.84, (2.4, 1.9, 2.4)), (1.02, (0.4, 0.2, 0.4))]
    m.clip("special", {
        **burn, "s:flame1": big,
        "root": [(0.32, k(0, 0.12, 0.18)), (0.54, k(0, 0.14, 0.22)), (0.7, k(0, -0.3, -0.02)), (0.86, k(0, -0.32, -0.06)), (1.04, k(0, -0.1, 0))],
        "root_r": [(0.32, (-14, 0, -8)), (0.54, (-20, 0, -10)), (0.7, (16, 0, 0)), (0.88, (18, 0, 6))], "spine": [(0.5, (-12, 0, 0)), (0.7, (10, 0, 0))], "chest": [(0.5, (-18, 0, 0)), (0.7, (12, 0, 0)), (0.88, (14, 0, 0))],
        "head": [(0.5, (-16, 0, 0)), (0.7, (-10, 0, 0))], "hook1": [(0.5, (-10, 0, 0)), (0.7, (14, 0, 0)), (0.88, (12, 0, 0))], "hook2": [(0.5, (-16, 0, 0)), (0.7, (12, 0, 0)), (0.88, (8, 0, 0))],
        "upper*": [(0.34, (-20, -30, 0)), (0.54, (-70, -58, 0)), (0.7, (-34, -46, 0)), (0.88, (-28, -50, 0))], "lower*": [(0.54, (6, 0, 0)), (0.7, (30, 0, 0))], "hand*": [(0.54, (-60, 0, 0)), (0.7, (-40, 0, 0)), (0.88, (-36, 0, 0))],
    })
    none = {q: [(0.2, (0, 0, 0))] for q in ("footL", "footR", "footL_r", "footR_r")}
    hurt(m, s, 0, {**burn, "footR": [(0.2, (0, 0, 0))]})
    dodge(m, s, 0.34, {**burn, "footL": [(0.2, (0, 0, 0))], "footR": [(0.2, (0, 0, 0))]})
    # The coat empties. The lamp goes down last and gutters.
    flat = lambda a, c: [(0.3, (0, 0, 0)), (0.75, a), (1.0, c)]
    m.clip("fall", {
        **burn, **{f"s:flame{i}": flat((-0.4, -0.5, -0.4), (-0.75, -0.8, -0.75)) for i in (1, 2)},
        "root": [(0.16, k(0, 0.14, 0.1)), (0.5, k(0, 0.0, -0.5)), (0.72, k(0, -0.1, -0.86)), (1.0, k(0, -0.1, -0.88))], "root_r": [(0.16, (-18, 0, 12)), (0.5, (16, 0, 6)), (0.72, (84, 0, 6)), (1.0, (86, 0, 6))],
        "free": [(0.3, 0), (0.7, 1), (1.0, 1)],
        "spine": [(0.16, (-14, 0, 0)), (0.5, (16, 0, 0)), (0.75, (-10, 0, 0)), (1.0, (-12, 0, 0))], "chest": [(0.16, (-16, 0, 0)), (0.5, (14, 0, 0)), (0.75, (-14, 0, 0)), (1.0, (-16, 0, 0))],
        "head": [(0.16, (-24, 0, 0)), (0.5, (14, 0, 0)), (0.78, (-24, 0, 24)), (1.0, (-20, 0, 30))],
        "s:pelvis": flat((-0.1, -0.25, -0.35), (-0.1, -0.3, -0.45)),
        "hook1": flat((0, 0, 76), (0, 0, 84)), "hook2": flat((0, 0, 6), (0, 0, 8)),
        "upperL": [(0.16, (-60, -40, 0)), (0.5, (-40, -30, 0)), (0.8, (-60, -34, 0)), (1.0, (-62, -36, 0))], "upperR": [(0.16, (-60, 40, 0)), (0.5, (-40, 30, 0)), (0.8, (20, 40, 0)), (1.0, (18, 44, 0))],
        "lower*": [(0.5, (0, 0, 0)), (0.8, (30, 0, 0)), (1.0, (34, 0, 0))], "hand*": [(0.5, (0, 0, 0)), (0.8, (-30, 0, 0)), (1.0, (-30, 0, 0))],
        **{f"rag{i}0": flat((6, 0, 0), (8, 0, 0)) for i in range(6)},
    }, stay=True)
    return m


# ---------------------------------------------------------------- cave lurker
# Blind and pale, all reach. It folds two barbed arms like a trap and feels for the
# party with a pair of whips.
def lurker_bones():
    b = {
        "body": (None, (0, 0.1, 0.66), (0, -0.2, 0.7)),
        "head": ("body", (0, -0.24, 0.7), (0, -0.44, 0.7)),
        "tail1": ("body", (0, 0.18, 0.66), (0, 0.42, 0.74)), "tail2": ("tail1", (0, 0.42, 0.74), (0, 0.66, 0.84)), "tail3": ("tail2", (0, 0.66, 0.84), (0, 0.86, 1.0)), "sting": ("tail3", (0, 0.86, 1.0), (0, 0.9, 1.26)),
    }
    feet = ((0.95, -0.52, 74), (1.08, -0.06, 90), (1.02, 0.44, 108), (0.8, 0.86, 128))
    for s, x in (("L", 1), ("R", -1)):
        q = lambda *p: V(p, float) * (x, 1, 1)
        b["fang" + s] = ("head", q(0.045, -0.42, 0.66), q(0.03, -0.53, 0.55))
        b["palp1" + s] = ("head", q(0.13, -0.32, 0.68), q(0.3, -0.52, 0.94))
        b["palp2" + s] = ("palp1" + s, q(0.3, -0.52, 0.94), q(0.26, -0.88, 0.86))
        b["palp3" + s] = ("palp2" + s, q(0.26, -0.88, 0.86), q(0.1, -0.72, 0.62))
        w = [q(0.1, -0.4, 0.76), q(0.3, -0.7, 1.16), q(0.62, -1.02, 1.12), q(1.0, -1.3, 0.8)]
        for i in range(3):
            b[f"whip{i + 1}" + s] = ("head" if i == 0 else f"whip{i}" + s, w[i], w[i + 1])
        for i, (fx, fy, a) in enumerate(feet):
            hip = q(0.14 + 0.01 * (i in (1, 2)), -0.16 + i * 0.12, 0.64)
            f = q(fx, fy, 0.012)
            knee = hip + (f - hip) * (0.42, 0.42, 0) + (0, 0, 0.42 - 0.03 * i)
            ank = hip * 0.18 + f * 0.82 + (0, 0, 0.27)
            for n, (p0, p1) in enumerate(((hip, knee), (knee, ank), (ank, f))):
                b[f"leg{i + 1}{'abc'[n]}{s}"] = ("body" if n == 0 else f"leg{i + 1}{'abc'[n - 1]}{s}", p0, p1)
    return b


LEGS = {f"leg{i}{s}": tuple(f"leg{i}{c}{s}" for c in "abc") for i in (1, 2, 3, 4) for s in "LR"}


def shell_paint(sk, b, names, seed=1, rim=None):
    """Horn that never saw the sun: ivory and rose, brown where it thickens."""
    P = sk.P.copy()
    n, f = noise(P, 8, 4, seed), noise(P, 75, 3, seed + 1)
    way = paths(P, b, names, 6)
    st = streaks(P, way, 95, 0.09, seed + 2)
    bumps = step(cells(P, 60, seed)[0], 0.35, 0.1)
    sk.push(0.0022 * st + 0.0022 * bumps * step(n, -0.1, 0.4) + 0.0006 * f)
    sk.fill("a08463", 0.42).shade((1 + 0.32 * n + 0.42 * st + 0.18 * f)[:, None])
    sk.tint("a8685a", step(noise(P, 5, 3, seed + 4), -0.1, 0.5) * 0.55).tint("41261b", step(sk.blur(sk.N[:, 2], 4) + 0.8 * n + 0.5 * st, 0.25, 1.0) * 0.85)
    sk.tint("d9cdb0", bumps * 0.35 * step(n, 0, 0.4))
    c = sk.bend(4)
    sk.tint("2b1912", np.clip(-c * 1.3, 0, 1) * 0.8, 0.5).tint("e9dcc0", np.clip(c, 0, 1) * 0.5)
    if rim is not None:
        sk.tint("33190f", rim * (0.75 + 0.4 * n) * 0.9)
    return sk


def make_lurker():
    b = lurker_bones()
    beast = Beast("foe4", b)
    J = lambda n, e=0: V(b[n][1 + e], float)
    # Trunk: a broad shield in front, overlapping rings behind, a stinger over all.
    a = Sculpt((-0.36, -0.62, 0.36), (0.36, 1.12, 1.42), 0.0046)
    a.ball((0, -0.04, 0.66), (0.17, 0.25, 0.095), k=0.03)
    a.ball((0, -0.3, 0.68), (0.13, 0.13, 0.08), k=0.05)
    a.ball((0, -0.03, 0.725), (0.2, 0.3, 0.075), rot=(4, 0, 0), k=0.012)
    a.line([(0, -0.3, 0.79), (0, 0.0, 0.8), (0, 0.22, 0.77)], 0.02, 0.009, taper=False)
    for y in (-0.18, -0.06, 0.06, 0.17):
        a.line([(0.02, y, 0.81), (0.1, y + 0.01, 0.79), (0.19, y + 0.045, 0.735)], 0.017, 0.007, m=True)
    a.ball((0.06, -0.37, 0.745), (0.024, 0.02, 0.014), k=0.012, m=True)
    p = spline([J("tail1"), J("tail2"), J("tail3"), J("sting"), J("sting") + (0, 0.05, 0.1)], 3)
    r = np.interp(np.linspace(0, 1, len(p)), (0, 0.25, 0.7, 1), (0.13, 0.155, 0.1, 0.055))
    for i in range(len(p) - 1):
        d = p[i + 1] - p[i]
        ang = np.degrees(np.arctan2(d[2], d[1]))
        mid = (p[i] + p[i + 1]) / 2
        a.ball(mid, (r[i] * 1.12, np.linalg.norm(d) * 0.86, r[i] * 0.84), rot=(ang, 0, 0), k=0.006)
        a.ball(mid + (0, 0, -r[i] * 0.25), (r[i] * 0.86, np.linalg.norm(d) * 0.95, r[i] * 0.74), rot=(ang, 0, 0), k=0.01)
        for x_ in (1, -1):
            w = V((x_ * r[i] * 1.05, 0, -0.01))
            a.limb([mid + w, mid + w * 1.35 + d * 0.55], (0.022, 0.003), k=0.012, n=1)
    e = J("sting", 1)
    s0 = J("sting") + (0, 0.05, 0.12)
    a.ball(s0 + (0, 0.0, 0.04), (0.062, 0.07, 0.08), k=0.02)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    shell_paint(sk, b, ["body", "tail1", "tail2", "tail3"], 2)
    P = sk.P
    # Venom shows through the belly skin and swells below the sting.
    sac = np.maximum(step(sk.blur(sk.N[:, 2], 6), -0.1, -0.7) * step(P[:, 1], 0.12, 0.3), sk.near([s0 + (0, 0, 0.03)], 0.1, 0.05))
    sk.tint("8a7f3a", sac * 0.8, 0.2).tint("4a4d1a", sac * step(noise(P, 22, 3, 5), 0.0, 0.5) * 0.7, 0.2)
    sk.light("7a7a12", sac * 0.13 * step(noise(P, 14, 2, 6), -0.3, 0.4))
    sk.finish(top=0.25, ground=0, edge=0.2)
    beast.part(sk, 4300, base=plain, bones=["body", "head", "tail1", "tail2", "tail3", "sting"], reach=0.02)
    Q, F, _ = horn([s0 + (0, 0.0, 0.08), s0 + (0, -0.005, 0.17), s0 + (0, -0.07, 0.26), s0 + (0, -0.18, 0.27)], (0.034, 0.027, 0.016, 0.001), 8, 3)
    beast.bits(Q, F, lambda k: k.fill("3a2017", 0.25).tint("0f0a08", step(k.P[:, 1], s0[1] - 0.02, s0[1] - 0.12)).tint("b7a94a", step(k.P[:, 1], s0[1] - 0.14, s0[1] - 0.17) * 0.8, 0.08), "sting")

    # Jointed limbs: swollen near the joints, with spurs, thin between.
    l = Sculpt((-1.16, -1.02, -0.01), (1.16, 0.98, 1.16), 0.0052)
    for i in range(1, 5):
        A, K, N, T = J(f"leg{i}aL"), J(f"leg{i}bL"), J(f"leg{i}cL"), J(f"leg{i}cL", 1)
        l.ball(A, 0.05, k=0.02, m=True)
        l.limb([A, A * 0.55 + K * 0.45 + (0, 0, 0.025), K * 0.94 + A * 0.06], (0.036, 0.043, 0.027), k=0.01, m=True)
        l.ball(K, 0.033, k=0.008, m=True)
        l.limb([K + (0.012, 0, 0), K * 0.5 + N * 0.5 + (0.022, 0, 0.022), N * 0.95 + K * 0.05], (0.028, 0.026, 0.017), k=0.008, m=True)
        l.ball(N, 0.0205, k=0.006, m=True)
        l.limb([N, N * 0.45 + T * 0.55 + (0.014, 0, 0), T], (0.018, 0.0125, 0.0035), k=0.006, m=True)
        for t in (0.3, 0.55, 0.8):
            q = K * (1 - t) + N * t + (0.02, 0, 0.018)
            l.limb([q, q + (0.045, 0.0, 0.036)], (0.011, 0.002), k=0.008, m=True, n=1)
        l.limb([K, K + V((0.03, 0, 0.065))], (0.018, 0.002), k=0.012, m=True, n=1)
    # The trap arms.
    A, K, N, T = J("palp1L"), J("palp2L"), J("palp3L"), J("palp3L", 1)
    l.limb([A, A * 0.5 + K * 0.5 + (0.03, 0, 0), K], (0.05, 0.056, 0.038), k=0.015, m=True)
    l.ball(K, 0.047, k=0.01, m=True)
    l.limb([K, K * 0.5 + N * 0.5 + (0.02, 0, 0.035), N], (0.046, 0.056, 0.03), k=0.012, m=True, flat=((1, 0, 0), 0.75))
    l.ball(N, 0.036, k=0.008, m=True)
    l.limb([N, N * 0.5 + T * 0.5 + (0.01, -0.07, -0.02), T], (0.031, 0.026, 0.002), k=0.008, m=True, flat=((1, 0, 0), 0.7))
    for t, L in ((0.12, 0.07), (0.3, 0.11), (0.5, 0.13), (0.7, 0.1), (0.88, 0.07)):
        q = K * (1 - t) + N * t + (-0.005, 0, 0.0)
        l.limb([q, q + V((-0.35, 0.05, -0.85)) * L * 0.6, q + V((-0.4, 0.3, -1.05)) * L], (0.017, 0.011, 0.001), k=0.008, m=True)
    for t, L in ((0.35, 0.07), (0.65, 0.08), (0.9, 0.05)):
        q = A * (1 - t) + K * t
        l.limb([q, q + V((-0.2, -0.75, 0.6)) * L], (0.016, 0.001), k=0.01, m=True, n=1)
    ls = l.mesh()
    limbs = [n for n in b if n[:3] in ("leg", "pal")]
    joint = np.maximum.reduce([ls.near([J(n)], 0.15, 0.03, m=True) for n in b if n.endswith("L") and n[:3] in ("leg", "pal")])
    tips = np.maximum.reduce([ls.near([J(f"leg{i}cL", 1)], 0.2, 0.03, m=True) for i in range(1, 5)] + [ls.near([T], 0.22, 0.04, m=True)])
    shell_paint(ls, b, limbs, 5, np.maximum(joint * 0.8, tips))
    ls.tint("1b100c", tips * 0.6, 0.25).finish(top=0.22, ground=0.1, span=0.3, edge=0.2)

    def jointed(Q_, W, names):
        # Horn does not bend: each piece follows one bone.
        return near_bone(Q_, names, b, limbs)

    beast.part(ls, 6600, rule=jointed, bones=["body"], reach=0.012, soften=1, density=0.85)

    # Face: fangs under a lip, whips, hairs.
    for x_, s_ in ((1, "L"), (-1, "R")):
        q = lambda *v: V(v) * (x_, 1, 1)
        Q, F, _ = horn([q(0.05, -0.38, 0.69), q(0.068, -0.47, 0.67), q(0.055, -0.525, 0.6), q(0.018, -0.52, 0.53)], (0.036, 0.034, 0.02, 0.001), 8, 3)
        beast.bits(Q, F, lambda k: k.fill("4a2c1f", 0.28).tint("120b09", step(k.P[:, 2], 0.62, 0.55)).tint("a3a03a", step(k.P[:, 2], 0.555, 0.535) * 0.9, 0.08), "fang" + s_)
        for i in range(3):
            n_ = f"whip{i + 1}{s_}"
            r0, r1 = ((0.0165, 0.0115), (0.0115, 0.0072), (0.0072, 0.0012))[i]
            A_, B_ = J(n_), J(n_, 1)
            Q, F, _ = horn([A_ - (B_ - A_) * 0.03, A_ * 0.5 + B_ * 0.5 + (0, 0, 0.03), B_], (r0, (r0 + r1) / 2, r1), 6, 4)
            beast.bits(Q, F, lambda k: k.fill("8f6a50", 0.4).tint("3a2118", step(np.sin(k.P[:, 1] * 160), 0.2, 0.8) * 0.7), n_, smooth=1)
        for i in range(3):
            Q, F = ico(q(0.085 + 0.012 * i, -0.375 + 0.04 * i, 0.725 + 0.006 * i), 0.0125 - 0.002 * i, 1)
            beast.bits(Q, F, lambda k: k.fill("d8d3c0", 0.08).tint("8a8f84", step(k.N[:, 1], -0.3, -0.9)), "head", smooth=1)
    g = np.random.default_rng(4)
    t = Tufts()
    for i in scatter(ls, 0.06, ((ls.N[:, 2] > -0.3) * (tips < 0.2)).astype(float), 5):
        t.add(ls.P[i], ls.N[i] + V((0, 0, 0.4)) * g.random(), (0.3, 0.9, 0.1), g.uniform(0.03, 0.075), 0.0036, "6d4c38", "cdb993", 0.2, 0, rows=1, rough=0.5)
    for i in scatter(sk, 0.055, ((np.abs(sk.N[:, 2]) < 0.6) * (sk.P[:, 1] > 0.1)).astype(float), 5):
        t.add(sk.P[i], sk.N[i] + V((0, 0.5, 0)), (0, 0.2, 1), g.uniform(0.04, 0.09), 0.0036, "6d4c38", "cdb993", 0.2, 0, rows=1, rough=0.5)
    beast.tufts(t, density=0.4)
    return beast.build(1024)


def lurker_motion(rig, body, s=1.0):
    k = lambda *v: V(v) * s
    loose = {}
    for e in "LR":
        loose.update({"whip1" + e: (300, 18), "whip2" + e: (120, 10), "whip3" + e: (60, 7)})
    loose.update({"tail2": (900, 46), "tail3": (800, 44), "sting": (800, 42)})
    m = Motion(rig, body, lurker_bones(), LEGS, loose=loose, root="body", stance={"root": k(0, 0.02, -0.03), "root_r": (-6, 0, 0), "head": (4, 0, 0), "tail1": (6, 0, 0), "tail2": (12, 0, 0), "tail3": (14, 0, 0), "sting": (16, 0, 0)})
    step_ = lambda t0, x, y, h=0.12: [(t0, (0, 0, 0)), (t0 + 0.06, k(x * 0.5, y * 0.5, h)), (t0 + 0.12, k(x, y, 0))]
    tap = lambda i, e: (lambda t: k(0, 0, 0.055) * np.exp(-(((t - (0.4 + 0.65 * i + (0.3 if e == "R" else 0))) / 0.09) ** 2)))
    m.clip("idle", {
        "root": lambda t: k(0.018, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.022) * np.sin(4 * np.pi * t / 3), "root_r": wave((2, 2, 3), 1, 0.2),
        "head": wave((3, 0, 6), 1, 0.4), "fang*": wave((9, 0, 7), 3), "tail1": wave((4, 0, 7), 1, 0.1), "tail2": wave((4, 0, 8), 1, 0.9), "sting": wave((8, 0, 8), 1, 0.75),
        "palp1*": wave((5, 0, 4), 1, 0.3), "palp2*": wave((7, 0, 0), 2, 0.3), "palp3*": wave((-9, 0, 0), 2, 0.4),
        "whip1L": wave((14, 0, 22), 1), "whip1R": wave((14, 0, 22), 1, 0.35), "whip2L": wave((14, 0, 18), 2, 0.1), "whip2R": wave((14, 0, 18), 2, 0.6),
        **{f"leg{i}{e}": tap(i, e) for i in (1, 2, 3) for e in "LR"},
    })
    walk = lambda y, t0: {f"leg{i}{e}": [*step_(t0 + 0.035 * ((i + (e == "R")) % 4), 0, y), (0.62, k(0, y, 0)), (0.72 + 0.03 * i, k(0, y * 0.4, 0.09)), (0.8 + 0.02 * i, (0, 0, 0))] for i in (1, 2, 3, 4) for e in "LR"}
    # The trap opens, shoots out and shuts.
    m.clip("attack", {
        "root": [(0.2, k(0, 0.16, -0.12)), (0.45, k(0, -0.34, 0.06)), (0.6, k(0, -0.32, 0.0))], "root_r": [(0.2, (6, 0, 0)), (0.42, (-12, 0, 0)), (0.6, (6, 0, 0))],
        "palp1*": [(0.2, (-26, 0, -18)), (0.4, (34, 0, -10)), (0.45, (38, 0, 6)), (0.6, (26, 0, 10))], "palp2*": [(0.2, (-34, 0, -10)), (0.41, (22, 0, -14)), (0.46, (20, 0, 14)), (0.62, (6, 0, 12))],
        "palp3*": [(0.2, (20, 0, 0)), (0.36, (-88, 0, 0)), (0.42, (-84, 0, 0)), (0.47, (18, 0, 0)), (0.64, (14, 0, 0))],
        "head": [(0.2, (10, 0, 0)), (0.45, (-10, 0, 0)), (0.6, (10, 0, 0))], "fang*": [(0.35, (-34, 0, 26)), (0.44, (-34, 0, 26)), (0.5, (14, 0, -8)), (0.6, (-20, 0, 14))],
        "tail1": [(0.2, (-10, 0, 0)), (0.45, (12, 0, 0))], "whip1*": [(0.2, (30, 0, 0)), (0.45, (-30, 0, 30))], **walk(-0.26, 0.24),
    })
    # Poisonous: the front lifts, the tail comes over and drives the sting home.
    m.clip("special", {
        "root": [(0.3, k(0, 0.14, -0.1)), (0.52, k(0, 0.12, -0.02)), (0.7, k(0, -0.3, -0.02)), (0.84, k(0, -0.3, -0.05)), (1.02, k(0, -0.1, -0.02))], "root_r": [(0.3, (-8, 0, 0)), (0.52, (4, 0, 0)), (0.7, (22, 0, 0)), (0.86, (22, 0, 0))],
        "tail1": [(0.3, (14, 0, 0)), (0.52, (30, 0, 0)), (0.68, (74, 0, 0)), (0.84, (74, 0, 0)), (1.02, (24, 0, 0))], "tail2": [(0.3, (10, 0, 0)), (0.52, (26, 0, 0)), (0.68, (46, 0, 0)), (0.84, (46, 0, 0)), (1.02, (16, 0, 0))],
        "tail3": [(0.3, (16, 0, 0)), (0.52, (40, 0, 0)), (0.68, (12, 0, 0)), (0.84, (14, 0, 0))], "sting": [(0.3, (20, 0, 0)), (0.52, (46, 0, 0)), (0.68, (-6, 0, 0)), (0.84, (2, 0, 0))],
        "s:sting": [(0.5, (0.12, 0.0, 0.12)), (0.72, (0.2, 0, 0.2)), (0.82, (-0.08, 0, -0.08))],
        "palp1*": [(0.3, (-14, 0, -30)), (0.7, (10, 0, -44)), (0.88, (10, 0, -44))], "palp2*": [(0.5, (-20, 0, -20)), (0.7, (0, 0, -20))], "palp3*": [(0.5, (-60, 0, 0)), (0.86, (-60, 0, 0))],
        "head": [(0.5, (0, 0, 0)), (0.7, (-18, 0, 0))], "fang*": [(0.5, (-30, 0, 24)), (0.9, (-26, 0, 20))], "whip1*": [(0.4, (24, 0, 0)), (0.7, (-26, 0, 34))],
        **{f"leg{i}{e}": [*step_(0.5 + 0.03 * ((i + (e == "R")) % 4), 0, -0.22), (0.9, k(0, -0.22, 0)), (1.0 + 0.02 * i, k(0, -0.1, 0.08)), (1.08 + 0.02 * i, (0, 0, 0))] for i in (1, 2, 3, 4) for e in "LR"},
    })
    m.clip("hurt", {
        "root": [(0.09, k(0.02, 0.16, -0.12)), (0.24, k(0, 0.1, -0.06))], "root_r": [(0.09, (-12, 8, 8)), (0.25, (6, -4, 0))], "head": [(0.09, (-14, 0, 14))], "fang*": [(0.08, (-34, 0, 24))],
        "palp1*": [(0.09, (-34, 0, 10))], "palp3*": [(0.09, (30, 0, 0))], "tail1": [(0.1, (-26, 0, 12))], "tail2": [(0.12, (-16, 0, 8))], "whip1*": [(0.09, (40, 0, 0))],
        "leg1*": [(0.09, k(-0.05, 0.1, 0.16)), (0.2, k(0, 0.05, 0)), (0.36, k(0, 0.04, 0))], "leg2*": [(0.06, (0, 0, 0)), (0.14, k(0, 0.04, 0.07)), (0.22, (0, 0, 0))],
    })
    m.clip("dodge", {
        "root": [(0.07, k(-0.03, 0, -0.1)), (0.21, k(0.36, 0.12, 0.02)), (0.32, k(0.34, 0.1, -0.08))], "root_r": [(0.07, (0, -5, 0)), (0.2, (-4, 12, -12)), (0.33, (2, -4, 0))],
        "palp1*": [(0.2, (-20, 0, 0))], "tail1": [(0.2, (0, 0, 24))], "whip1*": [(0.2, (20, 0, 0))],
        **{f"leg{i}{e}": [(0.03 + 0.012 * i, (0, 0, 0)), (0.1 + 0.012 * i, k(0.22, 0.05, 0.13)), (0.18 + 0.012 * i, k(0.34, 0.08, 0)), (0.31, k(0.34, 0.08, 0)), (0.4, k(0.14, 0.03, 0.09)), (0.48, (0, 0, 0))] for i in (1, 2, 3, 4) for e in "LR"},
    })
    # It flips over and the legs draw in, as dead things with many legs do.
    curl = lambda i, sx: [(0.3, (0, 0, 0)), (0.6, V((-(0.34 + 0.04 * i) * sx, 0.1 - 0.06 * i, 0.1))), (0.8, V((-(0.62 + 0.03 * i) * sx, 0.18 - 0.12 * i, -0.16))), (1.0, V((-(0.68 + 0.03 * i) * sx, 0.2 - 0.13 * i, -0.2)))]
    m.clip("fall", {
        "root": [(0.12, k(0, 0.14, 0.08)), (0.4, k(0.12, 0.08, 0.16)), (0.66, k(0.24, 0.06, -0.38)), (1.0, k(0.24, 0.06, -0.4))], "root_r": [(0.12, (-16, 14, 0)), (0.4, (-10, 86, 6)), (0.64, (0, 172, 10)), (0.74, (0, 164, 10)), (0.84, (0, 170, 10)), (1.0, (0, 170, 10))],
        "free": [(0.12, 0), (0.42, 1), (1.0, 1)], **{f"leg{i}{e}": curl(i, 1 if e == "L" else -1) for i in (1, 2, 3, 4) for e in "LR"},
        "whip1*": [(0.2, (20, 0, 0)), (0.7, (50, 0, 10)), (1.0, (52, 0, 12))],
        "palp1*": [(0.2, (-30, 0, 0)), (0.7, (10, 0, 14)), (1.0, (14, 0, 16))], "palp3*": [(0.2, (-60, 0, 0)), (0.8, (16, 0, 0)), (1.0, (18, 0, 0))], "fang*": [(0.2, (-34, 0, 20)), (0.8, (0, 0, 0)), (1.0, (0, 0, 0))],
        "tail1": [(0.2, (-20, 0, 0)), (0.7, (-14, 0, 14)), (1.0, (-16, 0, 16))], "tail2": [(0.7, (-22, 0, 10)), (1.0, (-24, 0, 12))], "tail3": [(0.7, (-22, 0, 0)), (1.0, (-24, 0, 0))], "sting": [(0.7, (-30, 0, 0)), (1.0, (-36, 0, 0))],
    }, stay=True)
    return m


# ---------------------------------------------------------------- the Foreman
# He locked the gate from the inside so nobody would leave before the shift was over.
# He still has the key, the lamp, and a length of the railway.
BOSS = human(2.72, 1.32, 1.08, 0.62)
BOSS.update({k: BOSS[k] + (0.05, 0, 0) for k in ("elbow", "wrist", "knuckle", "tip")})


def boss_bones():
    j, u = BOSS, 2.72 / 1.85
    e = {}
    for i in range(8):
        t = np.radians(22.5 + 45 * i)
        for n in range(3):
            r = lambda q: j["pelvis"] + V((np.sin(t) * (0.32 + 0.045 * q), 0.02 + 0.03 * q - np.cos(t) * (0.27 + 0.045 * q), 0.0 - 0.33 * q))
            e[f"tail{i}{n}"] = ("pelvis" if n == 0 else f"tail{i}{n - 1}", r(n), r(n + 1))
    g = j["knuckle"] + V((-0.045, 0, -0.095)) * u
    c = [g + (0, 0, 0.0), g + (0, -0.02, -0.17), g + (0, -0.02, -0.35), g + (0, -0.02, -0.54), g + (0, -0.02, -0.8)]
    for i in range(4):
        e[f"chain{i + 1}"] = ("handL" if i == 0 else f"chain{i}", c[i], c[i + 1])
    m = j["head"] + V((0, -0.135, 0.045)) * u
    e["beard1"], e["beard2"] = ("head", m, m + (0, -0.03, -0.15)), ("beard1", m + (0, -0.03, -0.15), m + (0, -0.01, -0.36))
    return biped_bones(j, e)


def make_boss():
    b, j, u = boss_bones(), BOSS, 2.72 / 1.85
    beast = Beast("foe5", b)
    lo, hi = (-0.98, -0.72, -0.01), (0.98, 0.62, 2.62)
    a = Sculpt(lo, hi, 0.0068)
    flesh(a, j, u, 1.45, belly=1.0)
    a.ball(j["spine"] + (0, -0.12, 0.02), (0.36, 0.3, 0.34), k=0.1)
    a.limb([j["chest"] + (0, 0.02, 0.1), j["neck"] + (0, 0.02, 0.0), j["head"]], (0.2, 0.17, 0.13), k=0.07)
    for p, q, r1, r2 in (("shoulder", "elbow", 0.15, 0.12), ("elbow", "wrist", 0.122, 0.098), ("hip", "knee", 0.19, 0.145), ("knee", "ankle", 0.142, 0.12)):
        a.limb([j[p], j[q]], (r1, r2), k=0.05, m=True, n=1)
    # Coat sleeves flare into rolled cuffs.
    q = j["elbow"] * 0.2 + j["wrist"] * 0.8
    a.limb([j["elbow"] * 0.42 + j["wrist"] * 0.58, q], (0.128, 0.138), k=0.012, m=True, n=1)
    sk = a.mesh()
    plain = Skin(sk.P, sk.Q, sk.h)
    names = ["pelvis", "spine", "chest"] + [n + e for n in ("upper", "lower", "thigh", "shin") for e in "LR"]
    cloth(sk, b, names, "3a2a21", "8a6a4c", 4, 0.011, 58, [(j["elbow"], 0.24), (j["knee"], 0.28), (j["shoulder"], 0.22), (j["ankle"], 0.2)], 0.7, u)
    P = sk.P
    x = np.abs(P[:, 0])
    # The coat stands open on a filthy waistcoat.
    open_ = step(x, 0.02 + 0.17 * step(P[:, 2], j["neck"][2] - 0.05, j["spine"][2]), 0.0) * (P[:, 1] < 0) * (P[:, 2] > j["pelvis"][2] - 0.02)
    edge = 0.15 + 0.05 * step(P[:, 2], 2.1, 1.7)
    vest = step(x, edge + 0.006, edge - 0.006) * (P[:, 1] < -0.02) * (P[:, 2] > j["pelvis"][2] - 0.1) * (P[:, 2] < j["neck"][2] + 0.05)
    sk.push(-0.02 * vest)
    weave = np.sin(P[:, 0] * 260) * 0.5 + 0.5
    sk.tint("5d5a44", vest * 0.92, 0.7).tint("38382c", vest * weave * 0.6).tint("7d1f16", vest * step(noise(P, 7, 3, 12), 0.35, 0.6) * 0.0)
    sk.tint("a98a62", step(np.abs(x - edge), 0.02, 0.008) * (P[:, 1] < -0.05) * (P[:, 2] > j["pelvis"][2]) * (P[:, 2] < j["neck"][2]) * 0.45)
    pants = step(P[:, 2], j["pelvis"][2] - 0.16, j["pelvis"][2] - 0.2)
    sk.tint("3e4038", pants * 0.75)
    sk.finish(top=0.2, ground=0.35, span=0.9, edge=0.2)
    beast.part(sk, 7000, base=plain, split=True, bones=[n for n in b if n[:3] not in ("tai", "cha", "bea", "hea", "han", "fin", "toe", "ank") or n == "chest"], reach=0.035, hide=lambda Q: Q[:, 2] < 0.2)

    hd = Sculpt(lo, hi, 0.005)
    hd.limb([j["elbow"] * 0.3 + j["wrist"] * 0.7, j["wrist"]], (0.085, 0.078), k=0.02, m=True)
    grip, _ = hand(hd, j["wrist"], j["knuckle"], 0.073 * u, curl=0.86, k=0.016, thick=1.3)
    hs = hd.mesh()
    n, f = noise(hs.P, 11, 3, 3), noise(hs.P, 55, 2, 4)
    hs.push(0.001 * f).fill(SKIN["base"], 0.36).shade((1 + 0.25 * n + 0.15 * f)[:, None]).tint(SKIN["blotch"], step(n, 0.1, 0.5) * 0.6).tint("3b4038", np.clip(-hs.bend(4), 0, 1) * 0.6).finish(ground=0, edge=0.25)
    beast.part(hs, 2000, bones=["handL", "handR", "fingersL", "fingersR", "lowerL", "lowerR"], reach=0.012, soften=1)
    bs = leather(boot(Sculpt(lo, hi, 0.0056), j, u, 1.25, 0.5).mesh(), "2b211c", "7a5f46", 5, 0.6, 0.7)
    bs.tint("55524d", step(bs.P[:, 2], 0.06, 0.05) * 0.85, 0.5, 0.7).finish(top=0.2, ground=0.25, span=0.4, edge=0.3)
    beast.part(bs, 2000, base=plain, bones=["shinL", "shinR", "ankleL", "ankleR", "toesL", "toesR"], reach=0.02, soften=1)

    # Coat tails.
    chains = [f"tail{i}{n}" for i in range(8) for n in range(3)]
    top = j["pelvis"][2] + 0.03
    d = drape(top, 0.98, (32, 328), (0.35, 0.4, 0.5), (0.31, 0.35, 0.42), (0.02, 0.04, 0.1), 9, 5, 0.026, 0.28, 0.12, 220, 200)
    w, n = noise(d.P, 120, 2, 3), noise(d.P, 5, 3, 3)
    d.fill("3a2a21", 0.55).shade((0.95 + 0.4 * d.fold + 0.25 * n + 0.12 * w)[:, None]).tint("8a6a4c", step(d.fold, 0.55, 1.1) * 0.4).tint("222618", step(d.v + 0.15 * n, 0.35, 0.95) * 0.7, 0.4).tint("8d7a5c", step(d.left, 0.02, 0.006) * 0.5)
    d.finish(top=0, ground=0, edge=0.2)
    beast.part(d, 2600, rule=hung(b, chains, "pelvis", top, 0.12), bones=["pelvis"], reach=0.015, soften=0, density=0.75)

    # Boiler plate over the right shoulder, a mine cart's wheel for a buckle.
    f_ = Sculpt(lo, hi, 0.0056)
    S = j["shoulder"] * (-1, 1, 1) + (-0.045, 0.0, 0.02)
    for i, (dz, r_) in enumerate(((0.07, 0.225), (-0.07, 0.21), (-0.19, 0.19))):
        q = Sculpt(lo, hi, 0.0056)
        q.ball(S + (-0.008 * i, 0, dz), (r_, r_ * 1.1, 0.15), rot=(0, -20, 0)).ball(S + (-0.008 * i, 0, dz - 0.035), (r_ - 0.022, r_ * 1.1 - 0.022, 0.142), rot=(0, -20, 0), k=0.004, op="cut")
        q.box(S + (0, 0, dz - 0.17), (0.5, 0.5, 0.16), rot=(0, -20, 0), k=0.004, op="cut").box(S + (0.32, 0, dz), (0.2, 0.5, 0.4), k=0.004, op="cut")
        f_.join(q)
        for t in range(-3, 4):
            an = np.radians(t * 22)
            f_.ball(S + V((-np.cos(an) * r_ * 0.95, np.sin(an) * r_ * 1.04, dz + 0.0 - 0.33 * np.cos(an) * r_ * 0.35)), 0.018, k=0.003)
    ps = iron(f_.mesh(), "524d48", amount=0.6, seed=7, scale=0.7).finish(top=0.22, ground=0, edge=0.3)
    beast.part(ps, 1500, rule=lambda Q, W, nn: solo(Q, nn, "upperR", ("clavR", step(Q[:, 2], S[2] - 0.06, S[2] + 0.08) * 0.65)), bones=["upperR"], reach=0.015, soften=1)
    body = a.copy().solidify()
    g = Sculpt(lo, hi, 0.0056)
    rb = Resample(body, g)
    bl = strap(rb, j["pelvis"] + (0, 0, 0.1), (0, 0.16, 1), 0.12, 0.026)
    bl.f = np.maximum(bl.f, bl.field(lambda x, y, z: np.abs(x) - 0.47))
    s2 = strap(rb, j["chest"] + (0.03, 0, 0), (0.72, 0, 0.7), 0.085, 0.022)
    s2.f = np.maximum(s2.f, s2.field(lambda x, y, z: np.maximum(np.abs(x) - 0.36, j["pelvis"][2] + 0.1 - z)))
    bl.join(s2, 0.002)
    ls = leather(bl.mesh(), "231914", "7c5f42", 8, 0.6, 0.7).finish(ground=0, edge=0.3)
    beast.part(ls, 1300, base=plain, bones=["pelvis", "spine", "chest"], reach=0.015, soften=1, hide=lambda Q: body.sample(Q) < 0.008)
    yb = [y for y in np.linspace(-0.7, 0.2, 260) if bl.sample([(0, y, j["pelvis"][2] + 0.16)])[0] < 0][0]
    B = V((0, yb - 0.022, j["pelvis"][2] + 0.14))
    wh = Sculpt(B - (0.2, 0.09, 0.2), B + (0.2, 0.09, 0.2), 0.0038)
    wh.ring(B, (0, 1, 0.12), 0.135, 0.021, squash=1.2).ball(B, (0.04, 0.03, 0.04))
    for i in range(6):
        t = i * np.pi / 3
        wh.limb([B, B + V((np.cos(t) * 0.13, 0, np.sin(t) * 0.13))], (0.017, 0.014), k=0.008, n=1)
    ws = iron(wh.mesh(), "5a554e", amount=0.45, seed=3, scale=0.8).finish(ground=0, edge=0.4)
    beast.part(ws, 700, bone="pelvis", reach=0.008, soften=1)

    boss_head(beast, b, j, u)
    boss_tools(beast, b, j, u, grip)
    g_ = np.random.default_rng(5)
    t = Tufts()
    for k, m_, gap, L, w_ in (
        (ps, (np.abs(ps.N[:, 2]) < 0.7) * (noise(ps.P, 4, 2, 4) > 0.0), 0.095, 0.34, 0.036),
        (ls, (ls.P[:, 2] < j["pelvis"][2] + 0.2) * (noise(ls.P, 5, 2, 7) > 0.1), 0.11, 0.36, 0.034),
        (sk, (P[:, 2] > j["chest"][2]) * (np.abs(sk.N[:, 2]) < 0.6) * (P[:, 1] > 0.0) * (noise(P, 4, 2, 3) > 0.15), 0.12, 0.34, 0.034),
    ):
        for i in scatter(k, gap, m_.astype(float), 6):
            weed(t, k.P[i], k.N[i], L * g_.uniform(0.6, 1.3), w_, g_)
    beast.tufts(t)
    barnacles(beast, ps, None, (ps.N[:, 2] > 0.2) * (noise(ps.P, 6, 2, 5) > 0.05), 22, 0.021, lambda p: "clavR" if p[2] > S[2] else "upperR")
    barnacles(beast, sk, None, (np.abs(P[:, 0]) < 0.24) * (P[:, 1] > 0.05) * (P[:, 2] > j["chest"][2] + 0.1) * (sk.N[:, 2] > 0.3) * (noise(P, 6, 2, 5) > 0.1), 16, 0.021, lambda p: "chest", 9)
    return beast.build(1280)


def boss_head(beast, b, j, u):
    at = j["head"] + V((0, -0.05, 0.1)) * u
    size = 1.34
    out = drowned_head(beast, at, size, "head", 3200, 11, rot=(4, 0, 0), jowl=1.0, gape=1.3, neck_bone="neck", density=1.5)
    # Boiled leather cap with a carbide lamp, still lit.
    c = Sculpt((-0.2, -0.26, -0.04), (0.2, 0.2, 0.2), 0.003)
    c.ball((0, 0.008, 0.058), (0.102, 0.122, 0.092), rot=(6, 0, 0))
    c.box((0, 0, -0.07), (0.3, 0.3, 0.11), rot=(6, 0, 0), bevel=0.004, k=0.006, op="cut")
    c.limb([(-0.09, -0.07, 0.042), (-0.05, -0.128, 0.036), (0, -0.146, 0.034), (0.05, -0.128, 0.036), (0.09, -0.07, 0.042)], (0.01, 0.02, 0.025, 0.02, 0.01), k=0.012, flat=((0, 0.2, 1), 0.4))
    c.ring((0, 0.008, 0.052), (0, 0.1, 1), 0.11, 0.0085, k=0.005, squash=1.3)
    c.limb([(0, -0.115, 0.075), (0, -0.05, 0.142), (0, 0.04, 0.153), (0, 0.12, 0.09)], (0.008, 0.009, 0.009, 0.008), k=0.006)
    cs = c.mesh()
    cs.P = out(cs.P)
    cs.h *= size
    cs.normals()
    leather(cs, "33261d", "8c6b48", 6, 0.8).finish(top=0.25, ground=0, edge=0.35)
    beast.part(cs, 1000, bone="head", density=1.2, reach=0.01, soften=1)
    l = Sculpt((-0.09, -0.25, 0.0), (0.09, -0.06, 0.19), 0.0022)
    L = V((0, -0.135, 0.095))
    l.drum(L + (0, 0.03, 0), L + (0, -0.022, 0.0), 0.026, 0.05, bevel=0.004).drum(L + (0, -0.014, 0), L + (0, -0.05, 0), 0.043, 0.047, bevel=0.002, op="cut")
    l.drum(L + (0, 0.018, -0.055), L + (0, 0.018, 0.025), 0.02, 0.02, bevel=0.004, k=0.004).drum(L + (0, 0.018, 0.025), L + (0, 0.018, 0.042), 0.012, 0.012, bevel=0.003, k=0.003)
    ls = l.mesh()
    q = ls.P - L
    ls.P = out(ls.P)
    ls.h *= size
    ls.normals()
    brass(ls, 4, 0.3)
    r = np.hypot(q[:, 0], q[:, 2])
    ls.light("ffb04a", step(r, 0.046, 0.0) * (q[:, 1] < -0.004) * step(r, 0.047, 0.043)).finish(ground=0, edge=0.35)
    beast.part(ls, 700, bone="head", density=1.3, reach=0.006, soften=1)
    P, F = ico(L + (0, -0.018, 0), (0.013, 0.02, 0.013), 2)
    beast.bits(out(P), F, lambda k: k.fill("201005", 0.3).light("ffd890", np.ones(len(k.P))), "head", smooth=1)
    # A beard that has turned to weed.
    g = np.random.default_rng(8)
    t = Tufts()
    for i in range(74):
        a = g.uniform(-1, 1)
        row = g.integers(0, 3)
        p = V((0.068 * np.sin(a * 1.5), -0.112 + 0.095 * abs(a) ** 1.8, -0.1 + 0.075 * abs(a) ** 1.5 - 0.016 * row))
        L_ = (0.34 - 0.2 * abs(a)) * g.uniform(0.6, 1.2)
        way = V((a * 0.4 + g.normal(0, 0.12), -0.5 + 0.35 * abs(a), -1.0))
        t.add(out(p), way, (0, -1, 0.2), L_, g.uniform(0.024, 0.042), "1f2618", ("66733d", "7d7a4a", "4f5e35")[i % 3], 0.35, g.normal(0, 0.5), rows=5, rough=0.4, arch=0.2)
    for x_ in (1, -1):
        for i in range(9):
            p = V((0.012 + 0.0045 * i, -0.121 + 0.0025 * i, -0.064 - 0.001 * i)) * (x_, 1, 1)
            t.add(out(p), V((0.75 * x_, -0.35, -0.75)), (0, -1, 0.3), g.uniform(0.09, 0.16), 0.022, "262d1c", "7d7a4a", 0.5, 0.4 * x_, rows=3, rough=0.4)
        for i in range(8):
            p = V((0.081 + g.normal(0, 0.003), -0.03 + 0.012 * i, 0.0 - 0.01 * i)) * (x_, 1, 1)
            t.add(out(p), V((0.35 * x_, 0.2, -1)), (x_, 0, 0), g.uniform(0.09, 0.2), 0.026, "262d1c", "66733d", 0.4, 0, rows=3, rough=0.4)
    beast.tufts(t, bone="head")
    names = list(b)
    p = beast.parts[-1]

    def beard(Q, W, nn):
        W = np.zeros((len(Q), len(nn)))
        z1, z2 = b["beard1"][1][2], b["beard2"][1][2]
        u2 = step(Q[:, 2], z2 + 0.06, z2 - 0.08)
        u1 = step(Q[:, 2], z1 + 0.02, z1 - 0.09) * (1 - u2) * (Q[:, 1] < at[1] - 0.05)
        u2 = u2 * (Q[:, 1] < at[1] - 0.05)
        W[:, nn.index("beard1")], W[:, nn.index("beard2")] = u1, u2
        W[:, nn.index("head")] = 1 - u1 - u2
        return W

    p["shape"] = beard


def boss_tools(beast, b, j, u, grip):
    # The maul: a pit prop with a yard of rail strapped across the end.
    G = grip * (-1, 1, 1)
    s = Sculpt(G + (-0.16, -1.2, -0.5), G + (0.16, 0.72, 0.5), 0.0056)
    s.limb([G + (0, 0.62, 0), G, G + (0.0, -1.05, 0)], (0.047, 0.04, 0.056), k=0, n=2)
    ks = planks(s.mesh(), (0, 1, 0), "57422e", 3).finish(ground=0, edge=0.35)
    beast.part(ks, 500, bone="handR", reach=0.01, soften=1)
    r = Sculpt(s.low, G + (0.16, 0.72, 0.5), 0.005)
    C = G + (0, -0.88, 0)
    r.box(C + (0, -0.075, 0), (0.1, 0.018, 0.4), bevel=0.008)
    r.box(C + (0, 0.0, 0), (0.021, 0.08, 0.4), bevel=0.008, k=0.02)
    r.box(C + (0, 0.082, 0), (0.05, 0.03, 0.4), bevel=0.014, k=0.012)
    for z_ in (-0.4, 0.4):
        r.box(C + (0, 0, z_ * 1.02), (0.2, 0.2, 0.012), rot=(9 * np.sign(z_), 6, 0), op="cut", k=0.004)
    r.limb([C + (0.05, -0.05, 0.31), C + (0.05, 0.05, 0.31)], (0.013, 0.013), k=0.004, n=1)
    rs = iron(r.mesh(), "57534e", amount=0.5, seed=14, scale=0.7).finish(ground=0, edge=0.45)
    beast.part(rs, 700, bone="handR", reach=0.01, soften=1)
    h = Sculpt(s.low, G + (0.16, 0.72, 0.5), 0.005)
    for z_ in (-0.085, 0.085):
        for x_ in (0.115, -0.115):
            h.box(C + (x_, 0, z_), (0.013, 0.135, 0.026), bevel=0.006)
        for y_ in (-0.125, 0.135):
            h.box(C + (0, y_, z_), (0.126, 0.013, 0.026), bevel=0.006, k=0.004)
        for x_ in (0.128, -0.128):
            h.ball(C + (x_, 0.06, z_), 0.017, k=0.003).ball(C + (x_, -0.06, z_), 0.017, k=0.003)
    for t_ in (0.0, 0.028, 0.056, 0.084):
        h.ring(G + (0, 0.42 + t_, 0), (0.1, 1, 0.1), 0.048, 0.0135, k=0.004)
    hs = iron(h.mesh(), "474340", amount=0.45, seed=19, scale=0.7).finish(ground=0, edge=0.35)
    beast.part(hs, 1100, bone="handR", reach=0.008, soften=1)
    # The winding chain and its hook.
    for i in range(1, 5):
        A, B = V(b[f"chain{i}"][1]), V(b[f"chain{i}"][2])
        if i < 4:
            n = 2
            c = Sculpt(np.minimum(A, B) - 0.09, np.maximum(A, B) + 0.09, 0.0042)
            for q in range(n):
                m = A + (B - A) * (q + 0.5) / n
                L = np.linalg.norm(B - A) / n * 0.62
                turned = (q + i * n) % 2
                side = V((0.036, 0, 0)) if turned else V((0, 0.036, 0))
                ring = [m + V((0, 0, L)) * np.sin(t) * 1.0 + side * np.cos(t) for t in np.linspace(0, 2 * np.pi, 13)]
                c.limb(ring, 0.0155, n=1)
        else:
            c = Sculpt(B - (0.2, 0.26, 0.1), A + (0.2, 0.26, 0.09), 0.0046)
            c.ring(A + (0, 0, -0.03), (0, 1, 0), 0.043, 0.018)
            c.limb([A + (0, 0, -0.06), A + (0, 0.015, -0.15), A + (0, 0.05, -0.23), A + (0, -0.02, -0.31), A + (0, -0.12, -0.27), A + (0, -0.135, -0.17)], (0.024, 0.028, 0.034, 0.036, 0.029, 0.004), k=0.01)
        cs = iron(c.mesh(), "4a4643", amount=0.55, seed=20 + i, scale=0.8).finish(ground=0, edge=0.35)
        beast.part(cs, 380 if i < 4 else 480, bone=f"chain{i}", reach=0.008, soften=1, density=0.75)


def boss_motion(rig, body, s=2.72 / 1.85):
    k = lambda *v: V(v) * s
    loose = {"beard1": (260, 18), "beard2": (120, 12), "chain1": (190, 20, 0.75), "chain2": (150, 18, 0.8), "chain3": (120, 16, 0.8), "chain4": (100, 15, 0.8)}
    for i in range(8):
        loose.update({f"tail{i}0": (300, 26, 0.3), f"tail{i}1": (220, 22, 0.55), f"tail{i}2": (170, 18, 0.6)})
    m = Motion(rig, body, boss_bones(), LIMBS, loose=loose, stance={
        "root": k(0, 0.01, -0.06), "spine": (2, 0, 0), "chest": (6, 0, -10), "neck": (0, 0, 4), "head": (-4, 0, 6),
        "upperR": (-18, 16, 0), "lowerR": (-44, 0, 0), "handR": (-16, 0, 0), "upperL": (-14, -14, 0), "lowerL": (-34, 0, 0), "chain1": (48, 0, 0), "footL": k(0.05, -0.12, 0), "footR": k(-0.06, 0.1, 0),
    })
    m.clip("idle", {
        "root": lambda t: k(0.016, 0, 0) * np.sin(2 * np.pi * t / 3) + k(0, 0, 0.007) * np.sin(4 * np.pi * t / 3), "root_r": wave((0, 1.6, 0), 1), "spine": wave((1.6, 0, 0), 2, 0.1), "chest": wave((2, 0, 2), 2, 0.2), "s:spine": wave((0.014, 0, 0.022), 2, 0.05),
        "head": wave((2, 4, 7), 1, 0.4), "upperL": wave((5, 2, 0), 1, 0.2), "lowerL": wave((4, 0, 0), 1, 0.35), "chain1": wave((8, 8, 0), 1, 0.5), "upperR": wave((2, 0, 0), 2, 0.3), "handR": wave((3, 0, 0), 2, 0.4),
        **{f"tail{i}0": wave((2, 2, 0), 1, 0.12 * i) for i in range(8)},
    })
    # Drags the rail round from behind and over.
    m.clip("attack", {
        "root": [(0.24, k(0, 0.1, 0.0)), (0.45, k(0, -0.24, -0.1)), (0.6, k(0, -0.26, -0.13))],
        "root_r": [(0.24, (-7, 0, -22)), (0.45, (8, 0, 16)), (0.6, (10, 0, 22))], "spine": [(0.24, (-8, 0, -14)), (0.45, (12, 0, 12)), (0.6, (14, 0, 14))], "chest": [(0.24, (-10, 0, -22)), (0.44, (12, 0, 20)), (0.6, (13, 0, 28))],
        "head": [(0.24, (8, 0, 26)), (0.45, (-10, 0, -16)), (0.6, (-8, 0, -24))],
        "upperR": [(0.24, (-94, 40, 0)), (0.35, (-116, 32, 0)), (0.45, (-60, -6, 0)), (0.57, (-26, -20, 0)), (0.74, (0, 0, 0))],
        "lowerR": [(0.24, (-20, 0, 0)), (0.35, (-26, 0, 0)), (0.45, (28, 0, 0)), (0.6, (22, 0, 0))], "handR": [(0.24, (-16, 0, 0)), (0.36, (-24, 0, 0)), (0.45, (62, 0, 0)), (0.6, (48, 0, 0))],
        "upperL": [(0.24, (-26, 0, 0)), (0.45, (40, -24, 0)), (0.62, (42, -26, 0))],
        "footR": [(0.22, (0, 0, 0)), (0.33, k(0, -0.18, 0.1)), (0.43, k(0, -0.32, 0)), (0.62, k(0, -0.32, 0)), (0.76, k(0, -0.14, 0.06)), (0.88, (0, 0, 0))],
    })
    # The blast of his trait: rail and hook go up together and break the floor.
    m.clip("special", {
        "root": [(0.3, k(0, 0.1, -0.08)), (0.54, k(0, 0.08, 0.04)), (0.7, k(0, -0.24, -0.2)), (0.86, k(0, -0.25, -0.22)), (1.04, k(0, -0.08, -0.07))],
        "root_r": [(0.3, (4, 0, 0)), (0.54, (-13, 0, 4)), (0.7, (14, 0, 4)), (0.88, (15, 0, 4))], "spine": [(0.3, (8, 0, 0)), (0.54, (-14, 0, 6)), (0.7, (16, 0, 6)), (0.88, (17, 0, 6))], "chest": [(0.3, (8, 0, 8)), (0.54, (-16, 0, 10)), (0.7, (16, 0, 10)), (0.88, (18, 0, 10))],
        "head": [(0.3, (4, 0, 0)), (0.54, (-10, 0, -4)), (0.7, (-20, 0, -4)), (0.88, (-22, 0, -4))],
        "upperR": [(0.3, (20, 6, 0)), (0.54, (-148, 6, 0)), (0.6, (-146, 4, 0)), (0.7, (-52, -10, 0)), (0.88, (-46, -10, 0)), (1.06, (-6, 0, 0))],
        "lowerR": [(0.3, (-20, 0, 0)), (0.54, (-14, 0, 0)), (0.7, (32, 0, 0)), (0.88, (30, 0, 0))], "handR": [(0.3, (10, 0, 0)), (0.54, (-30, 0, 0)), (0.7, (20, 0, 0)), (0.88, (16, 0, 0))],
        "upperL": [(0.3, (30, -10, 0)), (0.56, (-140, -22, 0)), (0.7, (-54, 0, 0)), (0.88, (-46, 0, 0))], "lowerL": [(0.3, (-20, 0, 0)), (0.56, (4, 0, 0)), (0.72, (28, 0, 0))],
        "chain1": [(0.3, (20, 0, 0)), (0.54, (60, 0, 0)), (0.7, (-60, 0, 0)), (0.88, (-30, 0, 0))],
        "footL": [(0.44, (0, 0, 0)), (0.57, k(0, -0.14, 0.17)), (0.69, k(0.02, -0.26, 0)), (0.92, k(0.02, -0.26, 0)), (1.05, k(0, -0.12, 0.06)), (1.16, (0, 0, 0))],
    })
    hurt(m, s, 0.6)
    dodge(m, s, 0.16)
    fall(m, s, 0.97, 0.27, lean=8, lay={"handR": (72, 0, 0)})
    return m


if __name__ == "__main__":
    paint.reset()
    rigs = []
    kit = source_of(biped_bones, hand, human, flesh, boot, along, paths, strap, leather, iron, planks, flame, cloth, brass, barnacles, weed, drowned_head, drape, hung, solo, near_bone, repr(SKIN))

    def monster(name, make, motion, size, yaw, *extra):
        if ONLY and name not in ONLY:
            return
        rig, body = cached(name, make, source_of(make, *extra) + kit)
        m = motion(rig, body)
        rigs.append(rig)
        tall, head, near = size
        views(m, name, tall, head, near)
        film(m, name, tall, yaw)

    monster("miner", make_miner, miner_motion, (1.95, (0, -0.3, 1.65), 0.85), 40, miner_bones, repr(MINER))
    monster("wraith", make_wraith, wraith_motion, (2.35, (0, -0.35, 1.8), 1.1), 45, wraith_bones, repr((WRAITH, ARC)))
    monster("lurker", make_lurker, lurker_motion, (1.45, (0, -0.4, 0.7), 1.0), 50, lurker_bones, shell_paint)
    monster("foreman", make_boss, boss_motion, (2.8, (0, -0.35, 2.25), 1.2), 40, boss_bones, boss_head, boss_tools, repr(BOSS))
    tick("pictures")
    if not ONLY:
        publish("creatures/2", rigs, os.path.join(OUT, "creatures", "2.glb"))
