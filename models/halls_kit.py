"""Building kit for the halls: worn blocks, turned posts, arches, cloth and ironwork.

Everything here takes game coordinates: x right, y up, z toward the camera. Light is
baked into the vertices, so a hall is one mesh with a few materials. Vertex colors hold
the square root of the light divided by RANGE, and models.js reverses that.
"""

import json
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from paint import OUT, reset, rgb, select

reset()
RANGE = 4.0
# Texture coordinates are stored from 0 to 1 for this many tiles.
TILES = 16.0
tau = 2 * math.pi
rng = np.random.default_rng(7)
random.seed(7)
# Tiles per meter of each shared surface, and those whose grain runs along V.
DENSITY = dict(wood=0.75, timber=0.9, stone=0.8, rock=0.55, metal=1.3, cloth=2.2, leather=2.0, grass=0.35, bark=0.8, cobble=0.42, leaves=1, none=1)
UPRIGHT = {"timber", "bark"}
# Name: surface, color as seen, roughness, metalness, options.
MATERIALS = {
    "oak": ("wood", "74502f", 0.62, 0),
    "walnut": ("wood", "452c20", 0.58, 0),
    "honey": ("wood", "8d6239", 0.6, 0),
    "redwood": ("wood", "63311f", 0.5, 0),
    "beam": ("timber", "54402f", 0.85, 0),
    "gray": ("timber", "8b7a66", 0.9, 0),
    "stone": ("stone", "8d8689", 0.88, 0),
    "warm": ("stone", "a29282", 0.88, 0),
    "slate": ("stone", "5a5866", 0.8, 0),
    "pale": ("stone", "b3aca6", 0.8, 0),
    "rock": ("rock", "77727a", 0.9, 0),
    "iron": ("metal", "4a4b52", 0.5, 0.85),
    "steel": ("metal", "a9adb4", 0.36, 0.95),
    "brass": ("metal", "c79a52", 0.32, 1),
    "gold": ("metal", "edb950", 0.26, 1),
    "copper": ("metal", "b06a45", 0.36, 1),
    "red": ("cloth", "7c1b1e", 0.9, 0, {"side": 2}),
    "wine": ("cloth", "5e1a28", 0.9, 0, {"side": 2}),
    "blue": ("cloth", "2f4569", 0.9, 0, {"side": 2}),
    "green": ("cloth", "33594a", 0.9, 0, {"side": 2}),
    "cream": ("cloth", "cdb98f", 0.9, 0, {"side": 2}),
    "sack": ("cloth", "8f7650", 0.95, 0, {"side": 2}),
    "gilt": ("cloth", "b38538", 0.55, 0.35, {"side": 2}),
    "hide": ("leather", "7a4526", 0.7, 0),
    "tan": ("leather", "b27a48", 0.75, 0, {"side": 2}),
    "maroon": ("leather", "6b2323", 0.6, 0),
    "paper": ("none", "dcc9a0", 0.9, 0),
    "ink": ("none", "17171f", 0.4, 0),
    "wax": ("none", "e9d7ae", 0.5, 0),
    "turf": ("grass", "66733a", 0.95, 0),
    "meadow": ("grass", "7d8a4c", 0.95, 0),
    "blade": ("none", "6f8238", 0.9, 0, {"side": 2, "leafy": 1}),
    "bark": ("bark", "6d5a48", 0.95, 0),
    "leaf": ("leaves", "8a9a52", 0.8, 0, {"side": 2, "cut": 1, "leafy": 1}),
    "autumn": ("leaves", "b08a48", 0.8, 0, {"side": 2, "cut": 1, "leafy": 1}),
    "pine": ("leaves", "56704c", 0.85, 0, {"side": 2, "cut": 1, "leafy": 1}),
    "cobbles": ("cobble", "9a9086", 0.85, 0),
    "shutter": ("none", "2a3440", 0.25, 0),
    "peak": ("rock", "77808f", 0.95, 0, {"snow": 1}),
    "plaster": ("stone", "c9b795", 0.95, 0),
    "thatch": ("timber", "a5834e", 1.0, 0),
    "tile": ("stone", "9a5038", 0.85, 0),
    "soot": ("stone", "2b2422", 0.95, 0),
}


def noise(p, seed=0.0):
    """Smooth variation from -1 to 1 for an array of points."""
    x, y, z = p[..., 0] + seed * 1.7, p[..., 1] - seed * 2.3, p[..., 2] + seed
    a = np.sin(x * 1.7 + np.sin(y * 1.3 + z) * 1.2) + np.sin(y * 2.1 + np.sin(z * 1.1 - x) * 1.3)
    b = np.sin(z * 1.9 + np.sin(x * 1.5 + y * 0.7) * 1.1) + 0.6 * np.sin((x + y - z) * 3.1)
    return (a + b) / 3.6


def turn(x=0.0, y=0.0, z=0.0):
    """Rotation matrix from angles about each axis, x first."""
    m = Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X")
    return np.array(m)


class Build:
    """Collects shapes for one exported object."""

    def __init__(self, name, roof=False):
        """A roof lets the sun through, in the game and in the bake."""
        global current
        current = self
        self.roof = roof
        self.name = name
        self.markers = []
        self.parts = []
        self.frames = [(np.eye(3), np.zeros(3), 1.0)]

    def add(self, points, normals, uvs, quads, material, tint=1.0):
        points, normals = np.asarray(points, float), np.asarray(normals, float)
        for spin, at, scale in reversed(self.frames):
            points = (points * scale) @ spin.T + at
            normals = normals @ spin.T
        tint = np.broadcast_to(np.asarray(tint, float), (len(points),))
        uvs = np.asarray(uvs, float)
        if MATERIALS[material][0] not in ("leaves",):
            uvs = (uvs - np.floor(uvs.min(0))) / TILES
            assert uvs.max() <= 1, f"{material} spans more than {TILES} tiles"
        self.parts.append((points, normals, np.asarray(uvs, float), np.asarray(quads, int), material, tint))

    def at(self, x=0.0, y=0.0, z=0.0, spin=None, scale=1.0):
        """Use as `with b.at(...)`: shapes inside are placed relative to this."""
        b = self

        class Frame:
            def __enter__(self):
                b.frames.append((np.eye(3) if spin is None else spin, np.array([x, y, z], float), scale))

            def __exit__(self, *_):
                b.frames.pop()

        return Frame()

    # Shapes ---------------------------------------------------------------

    def block(self, x, y, z, w, h, d, material, bevel=0.012, spin=None, wear=0.0, seg=0.45, edge=0.16, taper=0.0, tone=0.12, grain=None, bend=None):
        """A box with rounded edges. Wear moves its corners, in meters, so that no two
        are alike. Edge brightens the rounded parts. Grain is the axis that fibers run
        along, the longest by default. Bend moves local points."""
        size = np.array([w, h, d], float)
        half = size / 2
        r = min(bevel, *(half * 0.8))
        if size.max() < 0.8 and not bend:
            return self.brick(x, y, z, size, material, r, spin, wear, taper, tone, grain)
        lines = []
        for k in range(3):
            span = size[k] - 2 * r
            inner = np.linspace(-span / 2, span / 2, max(1, math.ceil(span / seg)) + 1)
            lines.append(np.concatenate([[-half[k]], inner, [half[k]]]))
        surf = MATERIALS[material][0]
        grain = int(np.argmax(size)) if grain is None else grain
        dense = DENSITY[surf]
        shift = rng.uniform(0, 1, 3)
        P, N, U, Q, T = [], [], [], [], []
        base = 0
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            a, c = np.meshgrid(lines[i], lines[j], indexing="ij")
            m, n = a.shape
            idx = np.arange(m * n).reshape(m, n)
            quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            for s in (1, -1):
                p = np.zeros((m * n, 3))
                p[:, i], p[:, j], p[:, k] = a.ravel(), c.ravel(), s * half[k]
                core = np.clip(p, -(half - r), half - r)
                d_ = p - core
                nn = d_ / np.linalg.norm(d_, axis=1, keepdims=True)
                p = core + nn * r
                along, across = (i, j) if i == grain else (j, i) if j == grain else (i, j)
                uv = np.stack([p[:, along], p[:, across]], 1) * dense + shift[[k, (k + 1) % 3]]
                if surf in UPRIGHT:
                    uv = uv[:, ::-1]
                P.append(p), N.append(nn), U.append(uv)
                T.append(1 + edge * (np.abs(nn).max(1) < 0.95))
                Q.append((quad if s > 0 else quad[:, ::-1]) + base)
                base += m * n
        P, N = np.concatenate(P), np.concatenate(N)
        if taper:
            P[:, 0] *= 1 + taper * P[:, 1]
        if wear:
            off = rng.uniform(-wear, wear, (2, 2, 2, 3))
            f = P / size + 0.5
            for a in (0, 1):
                for b_ in (0, 1):
                    for c in (0, 1):
                        weight = np.abs(1 - a - f[:, 0]) * np.abs(1 - b_ - f[:, 1]) * np.abs(1 - c - f[:, 2])
                        P += weight[:, None] * off[a, b_, c]
        if bend:
            P = bend(P)
        if spin is not None:
            P, N = P @ spin.T, N @ spin.T
        self.add(P + (x, y, z), N, np.concatenate(U), np.concatenate(Q), material, np.concatenate(T) * rng.uniform(1 - tone, 1 + tone))

    def brick(self, x, y, z, size, material, r, spin, wear, taper, tone, grain):
        """A small block: flat sides joined by beveled edges, 24 points in all."""
        half = size / 2
        surf = MATERIALS[material][0]
        grain = int(np.argmax(size)) if grain is None else grain
        shift = rng.uniform(0, 1, 3)
        P, N, U, spot = [], [], [], {}
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            along, across = (j, i) if j == grain else (i, j)
            for s in (-1, 1):
                for a in (-1, 1):
                    for c in (-1, 1):
                        p = np.zeros(3)
                        p[i], p[j], p[k] = a * (half[i] - r), c * (half[j] - r), s * half[k]
                        n = np.zeros(3)
                        n[k] = s
                        corner = [0, 0, 0]
                        corner[i], corner[j], corner[k] = a, c, s
                        spot[k, tuple(corner)] = len(P)
                        uv = np.array([p[along], p[across]]) * DENSITY[surf] + shift[[k, (k + 1) % 3]]
                        P.append(p), N.append(n), U.append(uv[::-1] if surf in UPRIGHT else uv)
        Q = []
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3

            def at(face, a, c, s):
                corner = [0, 0, 0]
                corner[i], corner[j], corner[k] = a, c, s
                return spot[face, tuple(corner)]

            for s in (-1, 1):
                Q.append([at(k, -1, -1, s), at(k, 1, -1, s), at(k, 1, 1, s), at(k, -1, 1, s)])
                for c in (-1, 1):
                    # The edge along axis k between the two sides that meet there.
                    Q.append([at(i, s, c, -1), at(j, s, c, -1), at(j, s, c, 1), at(i, s, c, 1)])
        for a in (-1, 1):
            for c in (-1, 1):
                for s in (-1, 1):
                    t = [spot[f, (a, c, s)] for f in range(3)]
                    Q.append([*t, t[2]])
        P, N = np.array(P), np.array(N)
        if taper:
            P[:, 0] *= 1 + taper * P[:, 1]
        if wear:
            for corner in {c for _, c in spot}:
                P[[spot[f, corner] for f in range(3)]] += rng.uniform(-wear, wear, 3)
        if spin is not None:
            P, N = P @ spin.T, N @ spin.T
        self.add(P + (x, y, z), N, U, Q, material, rng.uniform(1 - tone, 1 + tone))

    def beam(self, p, q, w, d, material, **more):
        """A block from one point to another. W is across and d is depth."""
        p, q = np.array(p, float), np.array(q, float)
        way = q - p
        length = np.linalg.norm(way)
        way = way / length
        side = np.cross(way, [0, 0, 1.0])
        if np.linalg.norm(side) < 1e-3:
            side = np.array([1.0, 0, 0])
        side /= np.linalg.norm(side)
        spin = np.stack([side, way, np.cross(side, way)], 1)
        self.block(*((p + q) / 2), w, length, d, material, spin=spin, **more)

    def lathe(self, x, y, z, profile, material, n=20, spin=None, tone=0.1, squash=1.0, twist=None, sharp=38):
        """Turns a list of (radius, height) about the upright axis."""
        rows = np.array(profile, float)
        steps = np.diff(rows, axis=0)
        slope = np.stack([steps[:, 1], -steps[:, 0]], 1)
        slope /= np.linalg.norm(slope, axis=1, keepdims=True) + 1e-9
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(steps, axis=1))])
        a = np.linspace(0, tau, n + 1)
        surf = MATERIALS[material][0]
        dense, shift = DENSITY[surf], rng.uniform(0, 1, 2)
        around = max(1, round(tau * rows[:, 0].max() * dense * 2) / 2)
        P, N, U, Q = [], [], [], []
        base = 0
        limit = math.cos(math.radians(sharp))
        for i in range(len(steps)):
            for k in (0, 1):
                m = slope[i].copy()
                other = i - 1 if k == 0 else i + 1
                if 0 <= other < len(steps) and slope[i] @ slope[other] > limit:
                    m = slope[i] + slope[other]
                    m /= np.linalg.norm(m)
                r, h = rows[i + k]
                c, s = np.cos(a), np.sin(a)
                rr = r * (twist(a, h) if twist else 1)
                P.append(np.stack([rr * c, np.full_like(a, h), rr * s * squash], 1))
                N.append(np.stack([m[0] * c, np.full_like(a, m[1]), m[0] * s], 1))
                uv = np.stack([length[i + k] * dense + 0 * a, a / tau * around], 1) + shift
                U.append(uv[:, ::-1] if surf in UPRIGHT or surf == "stone" else uv)
            j = np.arange(n)
            Q.append(np.stack([j, j + n + 1, j + n + 2, j + 1], 1) + base)
            base += 2 * (n + 1)
        P, N = np.concatenate(P), np.concatenate(N)
        if spin is not None:
            P, N = P @ spin.T, N @ spin.T
        self.add(P + (x, y, z), N, np.concatenate(U), np.concatenate(Q), material, rng.uniform(1 - tone, 1 + tone))

    def ball(self, x, y, z, r, material, n=14, tall=1.0, **more):
        a = np.linspace(-math.pi / 2, math.pi / 2, max(5, n // 2 + 1))
        self.lathe(x, y, z, [(r * math.cos(t) + 1e-4, r * tall * math.sin(t)) for t in a], material, n, sharp=80, **more)

    def tube(self, points, radius, material, n=8, smooth=0, closed=False, tone=0.08, twist=0.0, flat=1.0):
        """A rod along a path. Smooth is how many steps to add between points. Radius
        may be a list. Twist and flat make wrought bars and straps."""
        pts = np.array(points, float)
        rad = np.broadcast_to(np.asarray(radius, float), (len(pts),)).copy()
        if smooth:
            t = np.arange(0, len(pts) - 1 + 1e-6, 1 / (smooth + 1))
            i = np.minimum(t.astype(int), len(pts) - 2)
            f = (t - i)[:, None]
            g = lambda k: pts[np.clip(i + k, 0, len(pts) - 1)]
            new = 0.5 * (2 * g(0) + (g(1) - g(-1)) * f + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * f**2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * f**3)
            rad = rad[i] * (1 - f[:, 0]) + rad[np.minimum(i + 1, len(rad) - 1)] * f[:, 0]
            pts = new
        way = np.gradient(pts, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
        axis = np.cross(way[0], [0.31, 0.2, 0.93])
        axis /= np.linalg.norm(axis)
        a = np.linspace(0, tau, n + 1)
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        surf = MATERIALS[material][0]
        dense, shift = DENSITY[surf], rng.uniform(0, 1, 2)
        P, N, U = [], [], []
        for i, p in enumerate(pts):
            side = np.cross(way[i], axis)
            side /= np.linalg.norm(side) + 1e-9
            axis = np.cross(side, way[i])
            t = a + twist * length[i]
            ring = np.cos(t)[:, None] * axis + flat * np.sin(t)[:, None] * side
            P.append(p + ring * rad[i])
            N.append(ring)
            uv = np.stack([np.full_like(a, length[i]) * dense, a / tau * max(0.25, tau * rad.max() * dense)], 1) + shift
            U.append(uv[:, ::-1] if surf in UPRIGHT else uv)
        m = len(pts)
        idx = np.arange(m * (n + 1)).reshape(m, n + 1)
        Q = [np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)]
        base = m * (n + 1)
        if not closed:
            for end, s in ((0, -1), (m - 1, 1)):
                P.append(P[end]), N.append(np.tile(way[end] * s, (n + 1, 1))), U.append(U[end])
                fan = np.array([[0, k, k + 1, min(k + 2, n)] for k in range(1, n - 1, 2)])
                Q.append((fan if s > 0 else fan[:, ::-1]) + base)
                base += n + 1
        self.add(np.concatenate(P), np.concatenate(N), np.concatenate(U), np.concatenate(Q), material, rng.uniform(1 - tone, 1 + tone))

    def sheet(self, shape, nu, nv, material, size=(1, 1), tint=None, flip=None):
        """A surface from shape(u, v) with u and v from 0 to 1. Used for cloth and land. It
        faces up or toward the camera unless flip says which way to turn it."""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
        f = lambda a, b: np.stack(np.broadcast_arrays(*shape(a, b)), -1).astype(float)
        p, e = f(u, v), 1e-3
        n = np.cross(f(u + e, v) - f(u - e, v), f(u, v + e) - f(u, v - e))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        idx = np.arange(u.size).reshape(u.shape)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        if flip is None:
            flip = n.reshape(-1, 3).mean(0) @ (0, 0.6, 1) < 0
        if flip:
            n, q = -n, q[:, ::-1]
        dense = DENSITY[MATERIALS[material][0]]
        uv = np.stack([u * size[0] * dense, v * size[1] * dense], -1).reshape(-1, 2)
        self.add(p.reshape(-1, 3), n.reshape(-1, 3), uv, q, material, 1.0 if tint is None else tint(u, v).ravel())

    def rock(self, x, y, z, w, h, d, material="rock", detail=6, rough=0.16, cuts=7):
        """A boulder: a ball, bent by noise and split along a few planes."""
        line = np.linspace(-1, 1, detail + 1)
        shift = rng.uniform(-20, 20)
        planes = rng.normal(size=(cuts, 3))
        planes /= np.linalg.norm(planes, axis=1, keepdims=True)
        depth = rng.uniform(0.62, 0.88, cuts)
        a, c = np.meshgrid(line, line, indexing="ij")
        idx = np.arange(a.size).reshape(a.shape)
        quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)

        def bend(p):
            p = p / np.linalg.norm(p, axis=-1, keepdims=True)
            p = p * (1 + rough * noise(p * 1.8, shift))[..., None]
            for n, k in zip(planes, depth):
                over = np.maximum(0, p @ n - k)
                p = p - over[..., None] * n * 0.9
            return p * (w / 2, h / 2, d / 2)

        dense = DENSITY[MATERIALS[material][0]]
        for k in range(3):
            for s in (1, -1):
                def face(a, c):
                    p = np.zeros((a.size, 3))
                    p[:, (k + 1) % 3], p[:, (k + 2) % 3], p[:, k] = np.tan(a.ravel() * 0.785), np.tan(c.ravel() * 0.785), s
                    return bend(p)

                p, e = face(a, c), 1e-3
                n = np.cross(face(a + e, c) - face(a - e, c), face(a, c + e) - face(a, c - e)) * s
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                uv = p[:, [(k + 1) % 3, (k + 2) % 3]] * dense + shift
                self.add(p + (x, y, z), n, uv, quad if s > 0 else quad[:, ::-1], material, 1 + 0.18 * n[:, 1])

    def tree(self, x, y, z, tall, spread, leaf="leaf", cards=110, card=1.0, lean=0.0, low=0.42):
        """A trunk with branches under a crown of leaf cards. The cards borrow the
        normals of the crown, so that it is shaded as one round mass."""
        bend = rng.uniform(-0.3, 0.3, 2)
        top = np.array([x + lean, y + tall * 0.66, z])
        r = tall * 0.036
        self.tube([(x - r, y - 0.15, z), (x, y + 0.25, z), (x + bend[0] * 0.5, y + tall * 0.3, z + bend[1] * 0.4), top], [r * 2.1, r * 1.25, r * 0.95, r * 0.35], "bark", 9, smooth=2)
        lobes = [(top + (0, tall * 0.1, 0), spread * 0.62)]
        for i in range(6):
            a = tau * i / 6 + rng.uniform(-0.4, 0.4)
            end = np.array([x + math.cos(a) * spread * 0.62, y + tall * rng.uniform(low + 0.08, 0.74), z + math.sin(a) * spread * 0.62])
            root = np.array([x + bend[0] * 0.5, y + tall * rng.uniform(0.3, 0.46), z + bend[1] * 0.4])
            self.tube([root, (root + end) / 2 + (0, 0.1 * spread, 0), end], [r * 0.6, r * 0.42, r * 0.14], "bark", 6, smooth=1)
            lobes.append((end + (0, spread * 0.1, 0), spread * float(rng.uniform(0.4, 0.56))))
        middle = np.mean([c for c, _ in lobes], 0)
        for i in range(cards):
            c, size = lobes[i % len(lobes)]
            way = rng.normal(size=3)
            way[1] = way[1] * 0.8 + 0.25
            way /= np.linalg.norm(way)
            p = c + way * size * rng.uniform(0.62, 1.0) * (1, 0.82, 1)
            self.card(p, way, card * float(rng.uniform(0.8, 1.25)), leaf, middle, spread)

    def card(self, p, way, size, leaf, middle, spread):
        side = np.cross(way, rng.normal(size=3))
        side /= np.linalg.norm(side)
        up = np.cross(side, way)
        # Tip the card out of the surface a little, for a ragged outline.
        up = up * 0.85 + way * 0.5
        s = size / 2
        pts = np.array([p - side * s - up * s, p + side * s - up * s, p + side * s + up * s, p - side * s + up * s])
        n = way * 0.7 + (p - middle) / spread
        n /= np.linalg.norm(n)
        depth = np.linalg.norm((p - middle) / spread)
        tone = (0.5 + 0.55 * min(1.2, depth)) * (0.82 + 0.28 * n[1]) * rng.uniform(0.85, 1.15)
        self.add(pts, [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2, 3)], leaf, tone)

    def grass(self, x, y, z, size=0.2, blades=7, material="blade"):
        for _ in range(blades):
            a, lean = rng.uniform(0, tau), rng.uniform(0.15, 0.6)
            h = size * rng.uniform(0.6, 1.2)
            c, s = math.cos(a), math.sin(a)
            o = np.array([x + rng.normal() * size * 0.3, y, z + rng.normal() * size * 0.3])
            w = size * 0.05
            tip = o + (c * h * lean, h, s * h * lean)
            mid = o + (c * h * lean * 0.3, h * 0.55, s * h * lean * 0.3)
            pts = [o - (s * w, 0, -c * w), o + (s * w, 0, -c * w), mid + (s * w * 0.8, 0, -c * w * 0.8), mid - (s * w * 0.8, 0, -c * w * 0.8), tip]
            self.add(pts, [(c * 0.2, 0.98, s * 0.2)] * 5, [(0, 0)] * 5, [(0, 1, 2, 3), (3, 2, 4, 4)], material, [0.55, 0.55, 1, 1, 1.3])

    def arch(self, x, y, z, r, thick, depth, material, n=13, start=0.0, end=math.pi, key=0.0, bevel=0.018, wear=0.008, gap=0.006, keystone=None, squash=1.0):
        """Wedge stones around a half circle. R is the inner radius."""
        mid = r + thick / 2
        for i in range(n):
            t = start + (end - start) * (i + 0.5) / n
            wide = abs(end - start) / n * mid - gap
            top = key and i == n // 2
            tall = thick + (key if top else 0)
            c = np.array([mid * math.cos(t), mid * math.sin(t) * squash])
            c += np.array([math.cos(t), math.sin(t)]) * (key / 2 if top else 0)
            self.block(x + c[0], y + c[1], z + (key * 0.25 if top else 0), wide * (1.12 if top else 1), tall, depth + (key * 0.5 if top else 0), (keystone or material) if top else material, bevel=bevel, wear=wear, taper=1 / mid, spin=turn(z=t - math.pi / 2), seg=0.3)

    def hoop(self, x, y, z, r, profile, material, n=24, start=0.0, end=math.pi, spin=None):
        """Sweeps a closed profile of (outward, forward) points around an arc."""
        t = np.linspace(start, end, n + 1)
        prof = np.array(profile + [profile[0]], float)
        dense = DENSITY[MATERIALS[material][0]]
        shift = rng.uniform(0, 1, 2)
        run = 0
        area = (prof[:-1, 0] * prof[1:, 1] - prof[1:, 0] * prof[:-1, 1]).sum()
        out = 1 if area >= 0 else -1
        for (a0, z0), (a1, z1) in zip(prof[:-1], prof[1:]):
            m = np.array([z1 - z0, -(a1 - a0)]) * out
            m = m / (np.linalg.norm(m) + 1e-9)
            P, N, U = [], [], []
            for a, d in ((a0, z0), (a1, z1)):
                P.append(np.stack([(r + a) * np.cos(t), (r + a) * np.sin(t), np.full_like(t, d)], 1))
                N.append(np.stack([m[0] * np.cos(t), m[0] * np.sin(t), np.full_like(t, m[1])], 1))
                U.append(np.stack([t * r * dense, np.full_like(t, run * dense)], 1) + shift)
                run += math.hypot(a1 - a0, z1 - z0)
            j = np.arange(n)
            q = np.stack([j, j + n + 1, j + n + 2, j + 1], 1)
            P, N = np.concatenate(P), np.concatenate(N)
            if spin is not None:
                P, N = P @ spin.T, N @ spin.T
            self.add(P + (x, y, z), N, np.concatenate(U), q, material)

    def rail(self, x0, x1, y, z, profile, material, seg=0.5, spin=None):
        """Sweeps a molding of (forward, up) points from x0 to x1."""
        xs = np.linspace(x0, x1, max(1, math.ceil((x1 - x0) / seg)) + 1)
        dense = DENSITY[MATERIALS[material][0]]
        shift = rng.uniform(0, 1, 2)
        prof = np.array(profile, float)
        # A molding drawn from the top down faces forward too.
        front = 1 if prof[-1, 1] >= prof[0, 1] else -1
        run = 0
        for (a, b), (c, d) in zip(prof[:-1], prof[1:]):
            m = np.array([-(d - b), c - a])
            m = -front * m / (np.linalg.norm(m) + 1e-9)
            step = math.hypot(c - a, d - b)
            P = [np.stack([xs, np.full_like(xs, h), np.full_like(xs, f)], 1) for f, h in ((a, b), (c, d))]
            U = [np.stack([xs * dense, np.full_like(xs, (run + k * step) * dense)], 1) + shift for k in (0, 1)]
            run += step
            n = len(xs)
            j = np.arange(n - 1)
            q = np.stack([j, j + 1, j + n + 1, j + n], 1)
            P = np.concatenate(P)
            N = np.tile([0, m[1], m[0]], (2 * n, 1))
            if spin is not None:
                P, N = P @ spin.T, N @ spin.T
            self.add(P + (0, y, z), N, np.concatenate(U), q, material)

    def sweep(self, path, z, profile, material, spin=None):
        """Sweeps an open profile of (outward, forward) points along a path of (x, y)
        points. Outward is to the left of the path."""
        path, prof = np.array(path, float), np.array(profile, float)
        way = np.gradient(path, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        out = np.stack([-way[:, 1], way[:, 0]], 1)
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        dense, shift = DENSITY[MATERIALS[material][0]], rng.uniform(0, 1, 2)
        run, n = 0, len(path)
        for (a0, z0), (a1, z1) in zip(prof[:-1], prof[1:]):
            m = np.array([z1 - z0, -(a1 - a0)])
            m /= np.linalg.norm(m) + 1e-9
            P, N, U = [], [], []
            for a, d in ((a0, z0), (a1, z1)):
                P.append(np.column_stack([path + out * a, np.full(n, d)]))
                N.append(np.column_stack([out * m[0], np.full(n, m[1])]))
                U.append(np.stack([length * dense, np.full(n, run * dense)], 1) + shift)
                run += math.hypot(a1 - a0, z1 - z0)
            j = np.arange(n - 1)
            P, N = np.concatenate(P), np.concatenate(N)
            if spin is not None:
                P, N = P @ spin.T, N @ spin.T
            self.add(P + (0, 0, z), N, np.concatenate(U), np.stack([j, j + n, j + n + 1, j + 1], 1), material)

    # Finishing -------------------------------------------------------------

    def object(self):
        """Joins the shapes into one Blender object."""
        names = sorted({p[4] for p in self.parts})
        count, V, N, UV, F, M, T = 0, [], [], [], [], [], []
        for p, n, uv, q, mat, tint in self.parts:
            V.append(p), N.append(n), UV.append(uv), T.append(tint)
            F.append(q + count)
            M.append(np.full(len(q), names.index(mat)))
            count += len(p)
        V, N, UV, F, M, T = map(np.concatenate, (V, N, UV, F, M, T))
        # Faces of no area come from poles and from fans.
        a, b, c, d = (V[F[:, k]] for k in range(4))
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) + np.linalg.norm(np.cross(c - a, d - a), axis=1)
        F, M = F[area > 1e-9], M[area > 1e-9]
        # The order of the corners decides which way a face looks. Follow the normals.
        a, b, c, d = (V[F[:, k]] for k in range(4))
        face = np.cross(c - a, d - b)
        wrong = (face * N[F].mean(1)).sum(1) < 0
        F[wrong] = F[wrong][:, ::-1]
        self.data = V, N, UV, F, M, T, names
        return self.rebuild(np.ones(len(F), bool))

    def rebuild(self, wanted):
        V, N, UV, F, M, T, names = self.data
        F, M = F[wanted], M[wanted]
        used = np.zeros(len(V), bool)
        used[F] = True
        new = np.cumsum(used) - 1
        V, N, UV, T, F = V[used], N[used], UV[used], T[used], new[F]
        self.data = V, N, UV, F, M, T, names
        old = bpy.data.objects.get(self.name)
        if old:
            bpy.data.objects.remove(old)
        mesh = bpy.data.meshes.new(self.name)
        faces = [tuple(dict.fromkeys(f)) for f in F.tolist()]
        mesh.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], faces)
        for name in names:
            mesh.materials.append(material(name))
        mesh.polygons.foreach_set("material_index", M)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        loops = np.empty(len(mesh.loops), int)
        mesh.loops.foreach_get("vertex_index", loops)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", UV[loops].astype(np.float32).ravel())
        mesh.normals_split_custom_set_from_vertices(np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1).tolist())
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        self.obj = obj
        obj["roof"] = self.roof
        return obj

    def cull(self, eyes):
        """Drops faces that no camera position can see. Eyes are in game coordinates."""
        V, N, _, F, *_ = self.data
        about = [MATERIALS[n][4] if len(MATERIALS[n]) > 4 else {} for n in self.data[6]]
        # Glass and leaves hide nothing.
        solid = np.array([not (a.get("clear") or a.get("cut")) for a in about])[self.data[4]]
        tree = BVHTree.FromPolygons(V.tolist(), F[solid].tolist())
        center = V[F].mean(1)
        normal = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
        double = np.array([a.get("side") == 2 for a in about])[self.data[4]]
        seen = np.zeros(len(F), bool)
        spots = [center] + [center * 0.25 + V[F[:, k]] * 0.75 for k in range(4)]
        for eye in np.asarray(eyes, float):
            for p in spots:
                way = eye - p
                far = np.linalg.norm(way, axis=1)
                way /= far[:, None]
                front = ((way * normal).sum(1) > 0) | double
                for i in np.nonzero(front & ~seen)[0]:
                    o = p[i] + way[i] * 0.004
                    if tree.ray_cast(o.tolist(), way[i].tolist(), float(far[i]) - 0.01)[2] is None:
                        seen[i] = True
        # Keep the neighbors too, so that no hole opens at an outline.
        touched = np.zeros(len(V), bool)
        touched[F[seen]] = True
        seen |= touched[F].any(1)
        print(f"{self.name}: kept {seen.sum()} of {len(F)} faces")
        self.rebuild(seen)


def material(name):
    found = bpy.data.materials.get(name)
    if found:
        return found
    surf, color, rough, metal, *more = MATERIALS[name]
    more = more[0] if more else {}
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = rgb(color)
    shader.inputs["Roughness"].default_value = rough
    if more.get("glow"):
        shader.inputs["Emission Color"].default_value = rgb(more.get("shine", color))
        shader.inputs["Emission Strength"].default_value = more["glow"]
    mat["surface"] = surf
    mat["finish"] = json.dumps({"color": color, "rough": rough, "metal": metal, **more})
    return mat


lamps = []
current = None


def mark(kind, x, y, z, **about):
    """Something the game adds itself: a flame, a halo, a beam or a light."""
    at = np.array([x, y, z], float)
    for spin, move, scale in reversed(current.frames):
        at = (at * scale) @ spin.T + move
    current.markers.append({"kind": kind, "at": [round(float(v), 4) for v in at], **about})


def lamp(x, y, z, color, power, reach=5, live=False, flame=False, size=0.12):
    """A point light in the game's units. Live ones shine in the game and only their
    bounces are baked. The others exist in the bake alone. Live may be "accent", for
    baked light whose color the game picks."""
    data = bpy.data.lights.new("Lamp", "POINT")
    data.energy = power * 39.5
    data.color = rgb(color)[:3]
    data.shadow_soft_size = size
    obj = bpy.data.objects.new("Lamp", data)
    obj.location = (x, -z, y)
    bpy.context.scene.collection.objects.link(obj)
    lamps.append((obj, live))
    if live is True:
        mark("light", x, y, z, color=color, power=power, reach=reach, flame=flame)


def sun(way, color, power, live=True, soft=0.1):
    """Way is the direction the light comes from."""
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy, data.color, data.angle = power, rgb(color)[:3], soft
    obj = bpy.data.objects.new("Sun", data)
    obj.rotation_euler = Vector((way[0], -way[2], way[1])).to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)
    lamps.append((obj, live))
    if live:
        mark("sun", *way, color=color, power=power)


def panel(x, y, z, way, w, h, color, power, live=False):
    """A soft window or sky light, baked only. Way is where it shines."""
    data = bpy.data.lights.new("Panel", "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", w, h
    data.energy, data.color = power, rgb(color)[:3]
    obj = bpy.data.objects.new("Panel", data)
    obj.location = (x, -z, y)
    obj.rotation_euler = Vector((way[0], -way[2], way[1])).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)
    lamps.append((obj, live))


def eyes(height, distance, look=0.0):
    """Places the player's camera can reach, for cull."""
    out = []
    for yaw in (-0.53, -0.3, 0, 0.3, 0.53):
        for zoom in (0.66, 1, 1.31):
            for pitch in (-0.17, 0, 0.43):
                r = distance * zoom
                out.append((math.sin(yaw) * r, height + pitch * min(r, 6), math.cos(yaw) * r))
    for side in (-1, 1):
        for x in (1.4, 2.6):
            out.append((side * x, height, distance * 0.79))
    return out


def light(obj, ambient=("ffffff", 0.0), samples=384, beside=()):
    """Bakes the light that reaches every vertex into its color. Beside names the other
    objects that block and bounce light."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs[0].default_value = rgb(ambient[0])
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 5
    scene.cycles.sample_clamp_indirect = 4
    scene.render.bake.target = "VERTEX_COLORS"
    scene.render.bake.margin = 0
    mesh = obj.data
    paint = mesh.color_attributes.new(name="Light", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = paint
    others = [o for o in scene.objects if o.type == "MESH" and o != obj and o.name not in beside]
    for o in others:
        o.hide_render = True
    roofs = [o for o in scene.objects if o.get("roof") and o != obj and o.name in beside]
    groups = {}
    for live, passes in ((False, {"DIRECT", "INDIRECT"}), (True, {"INDIRECT"}), ("accent", {"DIRECT", "INDIRECT"})):
        if live and not any(l == live for _, l in lamps):
            continue
        for lamp_, l in lamps:
            lamp_.hide_render = l != live
        back.inputs[1].default_value = 0 if live else ambient[1]
        for o in roofs:
            o.hide_render = live is True
        select([obj])
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes)
        out = np.empty(len(mesh.loops) * 4, np.float32)
        paint.data.foreach_get("color", out)
        groups[live] = out.reshape(-1, 4)[:, :3].copy()
    for o in others + roofs:
        o.hide_render = False
    total = groups[False] + groups.get(True, 0)
    accent = groups["accent"].mean(1) if "accent" in groups else np.zeros(len(total))
    return np.concatenate([total, accent[:, None]], 1)


def finish(build, light_, gain=1.0):
    """Smooths the baked light over shared corners and writes it as vertex colors."""
    V, N, UV, F, M, T, names = build.data
    mesh = build.obj.data
    loops = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", loops)
    key = np.round(np.concatenate([V * 2000, N * 12], 1)).astype(np.int64)
    _, group = np.unique(key, axis=0, return_inverse=True)
    group = group.ravel()[loops]
    size = np.bincount(group)
    mean = np.stack([np.bincount(group, light_[:, k]) / np.maximum(size, 1) for k in range(4)], 1)
    # One step of smoothing along the faces hides the last of the noise.
    starts = np.empty(len(mesh.polygons), int)
    totals = np.empty(len(mesh.polygons), int)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", totals)
    face = np.repeat(np.arange(len(starts)), totals)
    per = np.stack([np.bincount(face, mean[group][:, k]) / totals for k in range(4)], 1)[face]
    near = np.stack([np.bincount(group, per[:, k]) / np.maximum(size, 1) for k in range(4)], 1)
    mean = mean * 0.6 + near * 0.4
    value = mean[group] * T[loops][:, None] * gain
    print(f"{build.name}: light mean {value.mean():.3f}, 95% {np.percentile(value, 95):.3f}, max {value.max():.2f}")
    # Few levels compress well, and the painted surfaces hide the steps.
    code = np.round(np.sqrt(np.clip(value / RANGE, 0, 1)) * 85) / 85
    mesh.color_attributes["Light"].data.foreach_set("color", code.astype(np.float32).ravel())


def publish(name, builds, limit=None):
    """Writes the objects and markers. A grain of texture keeps the exporter and the
    compressor from dropping the coordinates. The game replaces it."""
    speck = bpy.data.images.new("speck", 8, 8)
    speck.pixels.foreach_set(np.random.default_rng(1).uniform(0.4, 1, 256).astype(np.float32))
    speck.pack()
    for b in builds:
        for mat in b.obj.data.materials:
            tree = mat.node_tree
            if tree.nodes.get("Speck"):
                continue
            node = tree.nodes.new("ShaderNodeTexImage")
            node.name, node.image = "Speck", speck
            tree.links.new(node.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    for b in builds:
        b.obj["markers"] = json.dumps(b.markers)
    select([b.obj for b in builds])
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_extras=True,
        export_vertex_color="ACTIVE",
        export_image_format="AUTO",
    )
    faces = sum(len(p.vertices) - 2 for b in builds for p in b.obj.data.polygons)
    print("published", name, os.path.getsize(path), "bytes", faces, "triangles")


def complete(name, builds, eyes_, ambient, gain=1.0):
    """Joins, culls, lights and publishes the parts of one hall."""
    names = [b.name for b in builds]
    for b in builds:
        b.object()
    for b in builds:
        b.cull(eyes_)
    for b in builds:
        finish(b, light(b.obj, ambient, beside=names), gain)
    publish(name, builds)
