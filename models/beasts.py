"""Sculpting for monsters: blended volumes become a dense mesh, numpy paints it and
the result is baked onto a light skinned mesh. Z up, monsters face -Y, meters.

A Sculpt holds a distance field that primitives add to or cut from. Its mesh() is a
Skin, a dense mesh with color, roughness, metal and glow for every point. A Beast
collects parts, bakes them into one texture set and binds them to a skeleton.
"""

import bpy, math, os, hashlib, time
import numpy as np
from mathutils import Matrix, Vector, Euler
from paint import Nodes, select, OUT, SOURCES, source, BODIES

started = time.time()


def tick(label):
    print(f"  {time.time() - started:.0f} s {label}")


rng = np.random.default_rng(7)


def rgb(c):
    if not isinstance(c, str):
        return np.asarray(c, float)
    v = np.array([int(c[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def step(x, a, b):
    """Smooth ramp from 0 at a to 1 at b. a may be larger than b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turn(x=0, y=0, z=0):
    return Euler([math.radians(a) for a in (x, y, z)]).to_matrix()


def spline(pts, n=4):
    """Catmull-Rom through rows of any width."""
    pts = np.asarray(pts, float)
    if len(pts) < 3 or n < 2:
        return pts
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.array([*out, pts[-1]])


# ---------------------------------------------------------------- noise


def _hash(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 13)) & 0xFFFFFFFF


def noise(P, scale=1.0, octaves=1, seed=0, rough=0.5):
    """Gradient noise, about -1 to 1. Scale is features per meter, or one per axis."""
    total, amp, norm = 0, 1.0, 0
    Q = P * np.asarray(scale, float)
    for o in range(octaves):
        c = np.floor(Q).astype(np.int64)
        f = Q - c
        w = f * f * f * (f * (f * 6 - 15) + 10)
        out = np.zeros(len(P))
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    h = _hash(c[:, 0] + dx, c[:, 1] + dy, c[:, 2] + dz, seed + o)
                    a = (h & 0xFFFF) / 65535 * 2 * np.pi
                    z = (h >> 16) / 65535 * 2 - 1
                    r = np.sqrt(1 - z * z)
                    g = r * np.cos(a) * (f[:, 0] - dx) + r * np.sin(a) * (f[:, 1] - dy) + z * (f[:, 2] - dz)
                    out += (
                        g
                        * (w[:, 0] if dx else 1 - w[:, 0])
                        * (w[:, 1] if dy else 1 - w[:, 1])
                        * (w[:, 2] if dz else 1 - w[:, 2])
                    )
        total = total + out * amp * 1.6
        norm += amp
        amp *= rough
        Q = Q * 2.03 + 17.1
    return total / norm


def cells(P, scale=1.0, seed=0, jitter=0.9):
    """Distance to the nearest and second nearest scattered point, in cells, and a
    random number from 0 to 1 for the nearest one."""
    Q = P * np.asarray(scale, float)
    c = np.floor(Q).astype(np.int64)
    one = np.full(len(P), 9.0)
    two = one.copy()
    ident = np.zeros(len(P))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                i, j, k = c[:, 0] + dx, c[:, 1] + dy, c[:, 2] + dz
                p = [_hash(i, j, k, seed + s) / 0xFFFFFFFF for s in (11, 12, 13)]
                d = np.sqrt(sum((a + 0.5 + (b - 0.5) * jitter - Q[:, n]) ** 2 for n, (a, b) in enumerate(zip((i, j, k), p))))
                near = d < one
                two = np.where(near, one, np.minimum(two, d))
                ident = np.where(near, _hash(i, j, k, seed + 14) / 0xFFFFFFFF, ident)
                one = np.where(near, d, one)
    return one, two, ident


# ---------------------------------------------------------------- volumes


def blend(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def path_distance(pts, x, y, z, radii=None):
    """Distance to a polyline, less its radius, and the share of its length there."""
    best = where = None
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        ba = b - a
        q = [x - a[0], y - a[1], z - a[2]]
        t = np.clip((q[0] * ba[0] + q[1] * ba[1] + q[2] * ba[2]) / max(ba @ ba, 1e-12), 0, 1)
        d = np.sqrt(sum((q[j] - ba[j] * t) ** 2 for j in range(3)))
        if radii is not None:
            d = d - (radii[i] + (radii[i + 1] - radii[i]) * t)
        if best is None:
            best, where = d, (i + t) / n
        else:
            near = d < best
            best = np.where(near, d, best)
            where = np.where(near, (i + t) / n, where)
    return best, where


class Sculpt:
    def __init__(self, low, high, voxel=0.004):
        self.h = voxel
        self.low = np.array(low, float)
        n = np.ceil((np.array(high) - self.low) / voxel).astype(int) + 1
        self.axes = [(self.low[i] + voxel * np.arange(n[i])).astype(np.float32) for i in range(3)]
        self.f = np.full(n, 1.0, np.float32)
        self.frame = Matrix.Identity(4)

    def copy(self):
        other = object.__new__(Sculpt)
        other.__dict__.update(self.__dict__)
        other.f = self.f.copy()
        return other

    def place(self, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        """Later primitives are given in this local frame."""
        self.frame = Matrix.Translation(at) @ turn(*rot).to_4x4() @ Matrix.Scale(scale, 4)
        return self

    def _each(self, pts, reach, fn, m, apply):
        """Runs fn on the grid around pts, in the local frame, and hands the result
        to apply. m repeats everything mirrored in x."""
        F = np.array(self.frame)
        scale = np.linalg.norm(F[:3, 0])
        world = np.asarray(pts, float) @ F[:3, :3].T + F[:3, 3]
        reach = np.asarray(reach, float) * scale
        for side in (1, -1) if m else (1,):
            w = world * (side, 1, 1)
            low, high = w.min(0) - reach, w.max(0) + reach
            cut = []
            for i in range(3):
                a = int(np.clip(np.floor((low[i] - self.low[i]) / self.h), 0, self.f.shape[i]))
                b = int(np.clip(np.ceil((high[i] - self.low[i]) / self.h) + 1, 0, self.f.shape[i]))
                cut.append(slice(a, b))
            cut = tuple(cut)
            if 0 in self.f[cut].shape:
                continue
            x = self.axes[0][cut[0]][:, None, None] * side
            y = self.axes[1][cut[1]][None, :, None]
            z = self.axes[2][cut[2]][None, None, :]
            if self.frame != Matrix.Identity(4):
                I = np.linalg.inv(F).astype(np.float32)
                x, y, z = (I[i, 0] * x + I[i, 1] * y + I[i, 2] * z + I[i, 3] for i in range(3))
            self.f[cut] = apply(self.f[cut], fn(x, y, z), scale)

    def _solid(self, pts, reach, fn, k, m, op):
        def apply(f, d, scale):
            d, kk = np.broadcast_to(d * scale, f.shape), k * scale
            if op == "add":
                return blend(f, d, kk)
            if op == "cut":
                return -blend(-f, d, kk)
            return -blend(-f, -d, kk)

        self._each(pts, np.asarray(reach) + k + 0.02, fn, m, apply)
        return self

    def limb(self, pts, radii, k=0.03, m=False, flat=None, op="add", n=4):
        """A tapering volume along a curve. Flat is (direction, factor) to squash it."""
        rows = spline(np.column_stack([np.asarray(pts, float), np.broadcast_to(radii, len(pts))]), n)
        p, r = rows[:, :3], np.maximum(rows[:, 3], 0.0005)
        if flat is None:
            fn = lambda x, y, z: path_distance(p, x, y, z, r)[0]
        else:
            v, s = np.asarray(flat[0], float), flat[1]
            v = v / np.linalg.norm(v)
            q = p + (p @ v)[:, None] * v * (1 / s - 1)

            def fn(x, y, z):
                e = (x * v[0] + y * v[1] + z * v[2]) * (1 / s - 1)
                d = path_distance(q, x + e * v[0], y + e * v[1], z + e * v[2], r)[0]
                return d * (s if s < 1 else 1)

        return self._solid(p, r.max() * max(1, flat[1] if flat else 1), fn, k, m, op)

    def ball(self, at, r, rot=(0, 0, 0), k=0.03, m=False, op="add"):
        r = np.broadcast_to(np.asarray(r, float), 3)
        R = np.array(turn(*rot))

        def fn(x, y, z):
            q = [x - at[0], y - at[1], z - at[2]]
            q = [q[0] * R[0, i] + q[1] * R[1, i] + q[2] * R[2, i] for i in range(3)]
            a = np.sqrt(sum((q[i] / r[i]) ** 2 for i in range(3)))
            b = np.sqrt(sum((q[i] / r[i] ** 2) ** 2 for i in range(3)))
            return a * (a - 1) / np.maximum(b, 1e-6)

        return self._solid([at], r.max(), fn, k, m, op)

    def box(self, at, half, rot=(0, 0, 0), bevel=0.006, k=0.0, m=False, op="add", taper=0.0):
        """Taper narrows x and y toward the local top."""
        half = np.asarray(half, float)
        R = np.array(turn(*rot))

        def fn(x, y, z):
            q = [x - at[0], y - at[1], z - at[2]]
            q = [q[0] * R[0, i] + q[1] * R[1, i] + q[2] * R[2, i] for i in range(3)]
            s = 1 - taper * (q[2] / half[2] + 1) * 0.5 if taper else 1
            e = [np.abs(q[0]) - half[0] * s + bevel, np.abs(q[1]) - half[1] * s + bevel, np.abs(q[2]) - half[2] + bevel]
            out = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in e))
            return out + np.minimum(np.maximum(np.maximum(e[0], e[1]), e[2]), 0) - bevel

        return self._solid([at], np.linalg.norm(half), fn, k, m, op)

    def drum(self, a, b, r, r2=None, bevel=0.004, k=0.0, m=False, op="add", hole=0.0):
        """A flat-ended cylinder or cone from a to b, or a pipe with a hole."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        r2 = r if r2 is None else r2
        L = np.linalg.norm(b - a)
        v = (b - a) / L

        def fn(x, y, z):
            q = [x - a[0], y - a[1], z - a[2]]
            t = q[0] * v[0] + q[1] * v[1] + q[2] * v[2]
            side = np.sqrt(np.maximum(sum((q[i] - v[i] * t) ** 2 for i in range(3)), 0))
            width = r + (r2 - r) * np.clip(t / L, 0, 1)
            e1, e2 = side - width + bevel, np.abs(t - L / 2) - L / 2 + bevel
            if hole:
                e1 = np.maximum(e1, hole - side + bevel)
            return np.sqrt(np.maximum(e1, 0) ** 2 + np.maximum(e2, 0) ** 2) + np.minimum(np.maximum(e1, e2), 0) - bevel

        return self._solid([a, b], max(r, r2), fn, k, m, op)

    def ring(self, at, axis, R, r, k=0.0, m=False, op="add", squash=1.0):
        v = Vector(axis).normalized()

        def fn(x, y, z):
            q = [x - at[0], y - at[1], z - at[2]]
            t = q[0] * v[0] + q[1] * v[1] + q[2] * v[2]
            side = np.sqrt(np.maximum(sum((q[i] - v[i] * t) ** 2 for i in range(3)), 0))
            return (np.sqrt((side - R) ** 2 + (t / squash) ** 2) - r) * min(1, squash)

        return self._solid([at], R + r * max(1, squash), fn, k, m, op)

    def line(self, pts, width, depth, m=False, n=4, taper=True, sharp=False):
        """A stroke along a curve: positive depth carves, negative raises."""
        p = spline(pts, n)

        def fn(x, y, z):
            d, t = path_distance(p, x, y, z)
            g = np.exp(-d / width * 1.6) if sharp else np.exp(-((d / width) ** 2))
            return g * (np.minimum(1, 4 * t * (1 - t) * 1.6) if taper else 1)

        self._each(p, width * (4 if sharp else 2.6), fn, m, lambda f, g, s: f + g * depth * s)
        return self

    def join(self, other, k=0.0, op="add"):
        g = other.f if isinstance(other, Sculpt) else other
        self.f = blend(self.f, g, k) if op == "add" else -blend(-self.f, g if op == "cut" else -g, k)
        return self

    def field(self, fn):
        """fn gets the x, y and z of the grid and returns a distance."""
        return np.broadcast_to(
            fn(self.axes[0][:, None, None], self.axes[1][None, :, None], self.axes[2][None, None, :]), self.f.shape
        ).astype(np.float32)

    def solidify(self):
        """Rebuilds true distances from the surface, out to 0.1 m, for shells."""
        s = self.mesh(smooth=0)
        self.f = from_mesh(self, s.P, s.Q)
        return self

    def shell(self, body, out, inside=0.012, k=0.004):
        """Fills this field with the skin of body between inside and out."""
        self.f = -blend(-(body.f - out), body.f + inside, k)
        return self

    def solid(self, P, F, k=0.0, op="add"):
        """Joins a closed mesh given as points and faces."""
        return self.join(from_mesh(self, P, F), k, op)

    def sample(self, P):
        q = (np.asarray(P) - self.low) / self.h
        i = np.clip(np.floor(q).astype(int), 0, np.array(self.f.shape) - 2)
        t = np.clip(q - i, 0, 1)
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.prod([t[:, n] if d else 1 - t[:, n] for n, d in enumerate((dx, dy, dz))], axis=0)
                    out = out + w * self.f[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def mesh(self, smooth=1):
        import openvdb

        band = 3 * self.h
        # A closed border keeps cut volumes watertight.
        f = np.pad(np.clip(self.f, -band, band), 1, constant_values=band)
        grid = openvdb.FloatGrid(band)
        grid.copyFromArray(f)
        P, Q = grid.convertToQuads(isovalue=0.0)
        P = (P.astype(float) - 1) * self.h + self.low
        skin = Skin(P, Q.astype(np.int64), self.h)
        if smooth:
            skin.relax(smooth)
        return skin


def from_mesh(like, P, F):
    """Distance field of a closed mesh on the grid of another sculpt."""
    import openvdb

    F = np.asarray(F)
    local = ((np.asarray(P, float) - like.low) / like.h).astype(np.float32)
    args = dict(quads=F.astype(np.uint32)) if F.shape[1] == 4 else dict(triangles=F.astype(np.uint32))
    wide = max(6, int(0.1 / like.h))
    grid = openvdb.FloatGrid.createLevelSetFromPolygons(local, halfWidth=wide, **args)
    out = np.empty(like.f.shape, np.float32)
    grid.copyToArray(out)
    return out * like.h


def base_mesh(name, dense=1):
    """Points and faces of a CC0 base mesh, triangulated."""
    with bpy.data.libraries.load(source(BODIES)) as (found, wanted):
        wanted.objects = [name]
    obj = wanted.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    for m in list(obj.modifiers):
        obj.modifiers.remove(m)
    if dense:
        obj.modifiers.new("Dense", "SUBSURF").levels = dense
    obj.modifiers.new("Tri", "TRIANGULATE")
    obj.shape_key_clear() if obj.data.shape_keys else None
    bpy.context.view_layer.update()
    me = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    F = np.empty(len(me.polygons) * 3, int)
    me.polygons.foreach_get("vertices", F)
    P = P.reshape(-1, 3)
    bpy.data.objects.remove(obj)
    return P, F.reshape(-1, 3)


# ---------------------------------------------------------------- dense meshes


class Skin:
    def __init__(self, P, Q, h=0.004, flip=True):
        self.P, self.Q, self.h = np.asarray(P, float), np.asarray(Q), h
        a, b = self.Q, np.roll(self.Q, -1, 1)
        self.E = np.stack([a.ravel(), b.ravel()])
        self.count = np.maximum(np.bincount(self.E.ravel(), minlength=len(self.P)), 1)
        self.normals()
        # Points outward.
        T = self.Q[:, :3]
        C = self.P - self.P.mean(0)
        if flip and np.sum(C[T[:, 0]] * np.cross(C[T[:, 1]], C[T[:, 2]])) < 0:
            self.Q = self.Q[:, ::-1]
            self.normals()
        n = len(self.P)
        self.col = np.full((n, 3), 0.5)
        self.rough = np.full(n, 0.7)
        self.metal = np.zeros(n)
        self.glow = np.zeros((n, 3))
        self.uvw = np.zeros((n, 3))

    def normals(self):
        a, b = self.P[self.Q[:, 0]] - self.P[self.Q[:, 2]], self.P[self.Q[:, 1]] - self.P[self.Q[:, -1]]
        if self.Q.shape[1] == 3:
            a, b = self.P[self.Q[:, 1]] - self.P[self.Q[:, 0]], self.P[self.Q[:, 2]] - self.P[self.Q[:, 0]]
        fn = np.cross(a, b)
        N = np.zeros_like(self.P)
        for i in range(3):
            for j in range(self.Q.shape[1]):
                N[:, i] += np.bincount(self.Q[:, j], fn[:, i], len(self.P))
        self.N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        return self

    def around(self, v):
        """Mean over the neighbors."""
        a, b = self.E
        if v.ndim == 1:
            return (np.bincount(a, v[b], len(v)) + np.bincount(b, v[a], len(v))) / self.count
        return np.column_stack([self.around(v[:, i]) for i in range(v.shape[1])])

    def blur(self, v, n=3):
        for _ in range(n):
            v = 0.4 * v + 0.6 * self.around(v)
        return v

    def relax(self, n=1, mask=1.0):
        mask = np.asarray(mask)[..., None] if np.ndim(mask) else mask
        for _ in range(n):
            self.P = self.P + (self.around(self.P) - self.P) * 0.6 * mask
            self.P = self.P + (self.around(self.P) - self.P) * -0.45 * mask
        return self.normals()

    def push(self, amount):
        self.P = self.P + self.N * np.asarray(amount)[:, None]
        return self.normals()

    def bend(self, n=3):
        """Curvature: positive on ridges, negative in creases, roughly -1 to 1."""
        c = -np.einsum("ij,ij->i", self.around(self.P) - self.P, self.N) / self.h
        return np.clip(self.blur(c, n) * 6, -1, 1)

    # Painting. Masks run from 0 to 1.
    def fill(self, color, rough=0.7, metal=0.0):
        self.col[:] = rgb(color)
        self.rough[:] = rough
        self.metal[:] = metal
        return self

    def tint(self, color, mask, rough=None, metal=None):
        mask = np.clip(mask, 0, 1)
        self.col += (rgb(color) - self.col) * mask[:, None]
        if rough is not None:
            self.rough += (rough - self.rough) * mask
        if metal is not None:
            self.metal += (metal - self.metal) * mask
        return self

    def shade(self, factor):
        f = np.asarray(factor, float)
        self.col = np.clip(self.col * (f.reshape(len(self.P), -1) if f.ndim else f), 0, 1)
        return self

    def light(self, color, mask):
        self.glow = np.maximum(self.glow, rgb(color) * np.clip(mask, 0, 1)[:, None])
        return self

    def near(self, pts, a, b=0.0, m=False, n=4):
        """1 within b of a curve and 0 beyond a."""
        p = spline(np.atleast_2d(pts), n)
        if len(p) == 1:
            p = np.repeat(p, 2, 0)
        x = np.abs(self.P[:, 0]) if m else self.P[:, 0]
        return step(path_distance(p, x, self.P[:, 1], self.P[:, 2])[0], a, b)

    def trace(self, pts, n=8):
        """A curve laid onto the surface."""
        p = spline(pts, n)
        return np.array([self.P[np.argmin(np.sum((self.P - q) ** 2, 1))] for q in p])

    def finish(self, top=0.22, ground=0.3, span=0.5, edge=0.5, light=None):
        """Painted light: brighter from above and on ridges, cooler and darker below."""
        up = self.blur(self.N[:, 2], 6)
        self.shade((1 + top * np.clip(up, -0.8, 1))[:, None] * (1 + np.outer(np.clip(-up, 0, 1), (-0.05, 0, 0.08))))
        if ground:
            low = 1 - step(self.P[:, 2], 0, span)
            self.shade(1 - low[:, None] * ground * np.array([1.0, 0.98, 0.85]))
        if edge:
            c = self.bend(2)
            hi = np.clip(self.col * 1.8 + 0.05, 0, 1) if light is None else rgb(light)
            self.col += (hi - self.col) * (np.clip(c, 0, 1) * edge)[:, None]
            self.shade(1 - 0.55 * np.clip(-c, 0, 1))
        return self

    def object(self, name):
        me = bpy.data.meshes.new(name)
        n, k = self.Q.shape
        me.vertices.add(len(self.P))
        me.vertices.foreach_set("co", self.P.astype(np.float32).ravel())
        me.loops.add(n * k)
        me.loops.foreach_set("vertex_index", self.Q.astype(np.int32).ravel())
        me.polygons.add(n)
        me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
        me.update(calc_edges=True)
        me.shade_smooth()
        one = np.ones((len(self.P), 1))
        for label, data in (
            ("Col", self.col),
            ("Mat", np.column_stack([self.rough, self.metal, np.zeros(len(self.P))])),
            ("Glow", self.glow),
        ):
            at = me.attributes.new(label, "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", np.hstack([data, one]).astype(np.float32).ravel())
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- fur, hair, plates


def flow(skin, guides, reach=0.25):
    """Tangent directions blended from (position, direction) guides, mirrored in x."""
    P = skin.P * (1, 1, 1)
    side = np.sign(P[:, 0])
    P[:, 0] = np.abs(P[:, 0])
    total = np.zeros_like(P)
    for at, way in guides:
        w = 1 / (np.sum((P - at) ** 2, 1) + 1e-4) ** 2
        total += w[:, None] * (np.array(way, float) / np.linalg.norm(way))
    total[:, 0] *= side
    total -= skin.N * np.einsum("ij,ij->i", total, skin.N)[:, None]
    return total / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None]


def scatter(skin, gap, mask=None, seed=1):
    """Indices of points at least gap apart. Gap may differ by point."""
    r = np.random.default_rng(seed)
    order = r.permutation(len(skin.P))
    gap = np.broadcast_to(gap, len(skin.P))
    if mask is not None:
        order = order[mask[order] > 0]
    big = gap[order].max()
    grid, out = {}, []
    P = skin.P
    # Thinning first keeps the loop short on dense meshes.
    keep = r.random(len(order)) < np.minimum(1, 14 * skin.h**2 / gap[order] ** 2)
    for i in order[keep]:
        p, g = P[i], gap[i]
        c = tuple((p // big).astype(int))
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in grid.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < g * g:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault(c, []).append(p)
            out.append(i)
    return np.array(out)


def shingles(skin, roots, D, length, width, sway=0.25, seed=3, strands=5, shape="fur"):
    """Overlapping clumps laid along D. Returns the relief from 0 to 1, the place
    along the clump from root to tip, the strand pattern and a number per clump."""
    r = np.random.default_rng(seed)
    P, N = skin.P, skin.N
    length = np.broadcast_to(length, len(P))
    width = np.broadcast_to(width, len(P))
    size = max(length[roots].max(), width[roots].max())
    key = np.floor(P / size).astype(np.int64)
    key -= key.min(0) - 1
    dims = key.max(0) + 2
    flat = (key[:, 0] * dims[1] + key[:, 1]) * dims[2] + key[:, 2]
    order = np.argsort(flat, kind="stable")
    sorted_ = flat[order]
    relief, along, strand, ident = (np.zeros(len(P)) for _ in range(4))
    offs = [(dx * dims[1] + dy) * dims[2] for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    for i in roots:
        c = flat[i]
        idx = np.concatenate(
            [order[np.searchsorted(sorted_, c + o - 1) : np.searchsorted(sorted_, c + o + 1, "right")] for o in offs]
        )
        d = D[i] + np.cross(N[i], D[i]) * r.normal(0, sway)
        d /= np.linalg.norm(d)
        s = np.cross(N[i], d)
        q = P[idx] - P[i]
        L, W = length[i] * r.uniform(0.75, 1.2), width[i] * r.uniform(0.8, 1.2)
        t = (q @ d) / L + 0.3
        curl = r.normal(0, 0.35)
        v = (q @ s) / W - curl * t * t
        ok = (t > 0) & (t < 1) & (np.abs(q @ N[i]) < size * 0.6) & (N[idx] @ N[i] > 0.1)
        idx, t, v = idx[ok], t[ok], v[ok]
        if shape == "fur":
            w = np.minimum(1, (t * 5) ** 0.5) * (1 - t) ** 0.6
            a = np.abs(v) / np.maximum(w, 1e-3)
            z = np.where(a < 1, (0.25 + 0.75 * t) * (1 - a**2.5), 0)
        else:
            # Scale and bark plates: blunt with a hard lower lip.
            w = np.minimum(1, (t * 6) ** 0.5) * (1 - t**5) ** 0.5
            a = np.abs(v) / np.maximum(w, 1e-3)
            z = np.where(a < 1, (0.35 + 0.65 * t) * (1 - a**5), 0)
        up = z > relief[idx]
        idx, t, v, z = idx[up], t[up], v[up], z[up]
        relief[idx], along[idx] = z, t
        lane = v * strands + r.uniform(0, 9)
        strand[idx] = np.cos(lane * np.pi * 2) * 0.6 + np.cos(lane * 14.7 + 1) * 0.4
        ident[idx] = r.random()
    return relief, along, strand, ident


def streaks(P, D, scale=120.0, length=0.06, seed=0, n=9):
    """Noise drawn out along D."""
    return sum(noise(P + D * s, scale, 1, seed) for s in np.linspace(-length / 2, length / 2, n)) / n * 1.8


def finer(P, F):
    """Splits every triangle into four."""
    n = len(P)
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    U, back = np.unique(E, axis=0, return_inverse=True)
    a, b, c = (n + back.ravel()).reshape(3, -1)
    P = np.vstack([P, (P[U[:, 0]] + P[U[:, 1]]) / 2])
    i, j, k = F.T
    return P, np.vstack([np.column_stack(t) for t in ((i, a, c), (a, j, b), (c, b, k), (a, b, c))])


class Tufts:
    """Loose blades of fur, hair, cloth or leaves that break up the outline."""

    def __init__(self):
        self.P, self.F, self.col, self.at, self.uvw = [], [], [], [], []
        self.rough, self.n = [], 0

    def add(self, root, way, normal, length, width, root_color, tip_color, droop=0.0, curl=0.0, rows=4, arch=0.35, rough=0.85, blunt=0.0):
        way, normal = np.array(way, float), np.array(normal, float)
        way /= np.linalg.norm(way)
        side = np.cross(way, normal)
        side /= max(np.linalg.norm(side), 1e-9)
        p = np.array(root, float)
        start, seed = self.n, rng.random()
        a, b = rgb(root_color), rgb(tip_color)
        for i in range(rows + 1):
            t = i / rows
            w = width * (min(1, 0.75 + t * 1.2) * (1 - t) ** 0.75 + blunt * t)
            up = np.cross(side, way)
            for s in (-1, 0, 1):
                if i == rows and s and not blunt:
                    continue
                self.P.append(p + side * w * 0.5 * s + up * w * arch * (0 if s else 1))
                c = a + (b - a) * t**0.8
                self.col.append(c * (1 if s == 0 else 0.86))
                self.uvw.append((s, t, seed))
                self.at.append(root)
                self.rough.append(rough)
                self.n += 1
            if i:
                j, k = start + (i - 1) * 3, start + i * 3
                if i == rows and not blunt:
                    self.F += [(j, j + 1, k), (j + 1, j + 2, k)]
                else:
                    self.F += [(j, j + 1, k + 1), (j, k + 1, k), (j + 1, j + 2, k + 2), (j + 1, k + 2, k + 1)]
            way = way + np.array((0, 0, -1)) * droop / rows + side * curl / rows
            way /= np.linalg.norm(way)
            p = p + way * length / rows
        return self

    def skin(self):
        s = object.__new__(Skin)
        s.P, s.Q, s.h = np.array(self.P), np.array(self.F), 0.01
        s.N = np.zeros_like(s.P)
        n = len(s.P)
        s.col, s.rough, s.metal = np.clip(np.array(self.col), 0, 1), np.array(self.rough, float), np.zeros(n)
        s.glow, s.uvw, s.roots = np.zeros((n, 3)), np.array(self.uvw), np.array(self.at)
        return s


def horn(path, radii, sides=8, n=3, flat=1.0, sharp=True):
    """A light tapered tube for claws, teeth and horns: points, triangles and the
    share of its length at each point."""
    rows = spline(np.column_stack([np.asarray(path, float), radii]), n)
    P, F, T = [], [], []
    up = None
    for i, row in enumerate(rows):
        p, r = row[:3], row[3]
        d = rows[min(i + 1, len(rows) - 1)][:3] - rows[max(i - 1, 0)][:3]
        d /= np.linalg.norm(d)
        if up is None:
            up = np.array((1.0, 0, 0)) if abs(d[0]) < 0.8 else np.array((0, 1.0, 0))
        side = np.cross(d, up)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        for j in range(sides):
            a = 2 * np.pi * j / sides
            P.append(p + (up * np.cos(a) * flat + side * np.sin(a)) * r)
            T.append(i / (len(rows) - 1))
        if i:
            b, c = (i - 1) * sides, i * sides
            for j in range(sides):
                k = (j + 1) % sides
                F += [(b + j, b + k, c + k), (b + j, c + k, c + j)]
    P.append(rows[-1][:3])
    T.append(1.0)
    c = (len(rows) - 1) * sides
    F += [(c + j, c + (j + 1) % sides, len(P) - 1) for j in range(sides)]
    return np.array(P), np.array(F), np.array(T)


def ico(at, r, dense=2, rot=(0, 0, 0)):
    """Points and triangles of an egg."""
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=dense, radius=1)
    P = np.array([v.co for v in bm.verts]) * np.broadcast_to(r, 3)
    F = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    return P @ np.array(turn(*rot)).T + at, F


# ---------------------------------------------------------------- materials and baking


def coat(strand=0.0, grain=0.3, scale=60.0, occlusion=0.12, dark=(0.3, 0.25, 0.36)):
    """The material of every dense part. It adds brush relief and occlusion."""
    mat = bpy.data.materials.new("Coat")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    n = Nodes(tree)

    def attr(name):
        node = n.add("Attribute")
        node.attribute_name = name
        return node.outputs["Color"]

    place = n.add("TexCoord").outputs["Object"]
    brush = n.add("TexNoise", Vector=place, Scale=scale, Detail=3.0, Roughness=0.6).outputs[0]
    broad = n.add("TexNoise", Vector=place, Scale=7.0, Detail=2.0).outputs[0]
    ao = n.add("AmbientOcclusion", Distance=occlusion)
    ao.samples = 16
    cavity = n.ramp(ao.outputs["AO"], 0.15, 0.95)
    color = attr("Col")
    if strand:
        # Loose blades store their place across, along and a seed.
        s = n.add("SeparateXYZ", Vector=attr("Blade"))
        lane = n.add("CombineXYZ", X=n.math("MULTIPLY", s.outputs[0], 5.0), Y=n.math("MULTIPLY", s.outputs[1], 0.8), Z=n.math("MULTIPLY", s.outputs[2], 97.0))
        brush = n.add("TexNoise", Vector=lane.outputs[0], Scale=1.6, Detail=2.0).outputs[0]
        color = n.mix(n.math("MULTIPLY", n.ramp(brush, 0.62, 0.35), strand), color, (0.02, 0.016, 0.02, 1), "MIX")
    tone = n.mix(n.ramp(broad, 0.35, 0.7), n.mix(1.0, color, (0.86, 0.86, 0.92, 1), "MULTIPLY"), n.mix(1.0, color, (1.1, 1.07, 1.02, 1), "MULTIPLY"))
    tone = n.mix(n.math("MULTIPLY", n.ramp(brush, 0.5, 0.75), 0.3 * grain), tone, n.mix(1.0, tone, (1.5, 1.5, 1.5, 1), "MULTIPLY"))
    tone = n.mix(n.math("SUBTRACT", 1.0, cavity), tone, n.mix(1.0, tone, (*dark, 1), "MULTIPLY"))
    m = n.add("SeparateColor", Color=attr("Mat"))
    rough = n.math("ADD", m.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", brush, 0.5), 0.25), clamp=True)
    packed = n.add("CombineColor", Red=1.0, Green=rough, Blue=m.outputs[1]).outputs[0]
    bump = n.add("Bump", Strength=grain, Distance=0.004, Height=brush)
    shader = n.add("BsdfPrincipled", Normal=bump.outputs[0])
    e = n.add("Emission")
    out = n.add("OutputMaterial")
    e.label, out.label, shader.label = "emit", "out", "shader"
    for label, socket in (("color", tone), ("orm", packed), ("glow", attr("Glow"))):
        node = tree.nodes.new("NodeReroute")
        node.label = label
        tree.links.new(socket, node.inputs[0])
    return mat


def wire(mat, label):
    nodes = {x.label: x for x in mat.node_tree.nodes if x.label}
    link = mat.node_tree.links.new
    if label == "normal":
        link(nodes["shader"].outputs[0], nodes["out"].inputs[0])
    else:
        link(nodes[label].outputs[0], nodes["emit"].inputs[0])
        link(nodes["emit"].outputs[0], nodes["out"].inputs[0])


class Beast:
    """Parts are (dense object, light object, options). Bones come from a rig."""

    def __init__(self, name, bones):
        self.name, self.bones, self.parts = name, bones, []

    def part(self, skin, tris, coat_=None, bone=None, bones=None, rule=None, density=1.0, hide=None, reach=0.02, soften=2, base=None, split=False):
        """Adds a dense skin with a light copy of about tris triangles. Bone binds it
        whole; otherwise it blends over bones, and rule(P, weights) may adjust them.
        Hide(P) marks points nobody sees, whose faces are dropped. Base is a
        smooth closed skin to work out the weights on. Split cuts webs between an arm and the body beside it;
        "plates" parts the skin at every joint."""
        i = len(self.parts)
        high = skin.object(f"high{i}")
        high.data.materials.append(coat_ or coat())
        soft = Skin(skin.P, skin.Q, skin.h)
        if soften:
            # Relief stays in the maps, the outline in the mesh.
            soft.P = soft.P + (soft.blur(soft.P, soften) - soft.P)
        low = soft.object(f"low{i}")
        for a in list(low.data.attributes):
            if a.name in ("Col", "Mat", "Glow"):
                low.data.attributes.remove(a)
        have = len(skin.Q) * (skin.Q.shape[1] - 2)
        select([low])
        if hide is not None:
            gone = hide(soft.P)
            import bmesh

            bm = bmesh.new()
            bm.from_mesh(low.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(gone[v.index] for v in f.verts)], context="FACES")
            have = sum(len(f.verts) - 2 for f in bm.faces)
            bm.to_mesh(low.data)
            bm.free()
        if have > tris:
            mod = low.modifiers.new("Fewer", "DECIMATE")
            mod.ratio = tris / have
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)
        low.data.shade_smooth()
        self.parts.append(dict(high=high, low=low, bone=bone, bones=bones, rule=rule, density=density, reach=reach, base=base, split=split))
        return low

    def bits(self, P, F, paint, bone=None, density=1.0, smooth=2):
        """A light mesh that needs no dense copy, such as a tooth. Paint(skin) colors
        a finer copy of it. All of them bake together."""
        first = Skin(P, F)
        P, F = first.P, first.Q
        A, B = P, F
        for _ in range(smooth):
            A, B = finer(A, B)
        skin = Skin(A, B, 0.004)
        paint(skin)
        # One slope per light triangle would undo its smooth shading, so normals stay.
        if not hasattr(self, "small"):
            self.small = dict(P=[], F=[], A=[], B=[], col=[], rough=[], metal=[], glow=[], bone=[], n=0, k=0)
            self.parts.append(self.small)
        m = self.small
        m["P"].append(P), m["F"].append(F + m["n"]), m["A"].append(A), m["B"].append(skin.Q + m["k"])
        for key in ("col", "rough", "metal", "glow"):
            m[key].append(getattr(skin, key))
        m["bone"] += [bone] * len(P)
        m["n"] += len(P)
        m["k"] += len(A)
        m["density"] = density

    def _merge(self):
        for p in self.parts:
            if "high" in p:
                continue
            low = Skin(np.vstack(p["P"]), np.vstack(p["F"]), flip=False).object("lowbits")
            fine = Skin(np.vstack(p["A"]), np.vstack(p["B"]), 0.004, flip=False)
            for key in ("col", "rough", "metal", "glow"):
                setattr(fine, key, np.concatenate(p[key]))
            high = fine.object("highbits")
            high.data.materials.append(coat(grain=0.12, occlusion=0.03))
            P, names = low, list(self.bones)
            W = np.zeros((p["n"], len(names)))
            W[np.arange(p["n"]), [names.index(b) for b in p["bone"]]] = 1
            p.update(high=high, low=low, bones=None, rule=None, reach=0.0012, fixed=W)
            p["bone"] = None

    def tufts(self, tufts, bone=None, density=0.8, strand=0.75):
        skin = tufts.skin()
        i = len(self.parts)
        low, high = skin.object(f"low{i}"), skin.object(f"high{i}")
        at = high.data.attributes.new("Blade", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", skin.uvw.astype(np.float32).ravel())
        high.data.materials.append(coat(strand=strand, occlusion=0.05))
        # Blades lie on themselves, so rays start on the surface.
        self.parts.append(dict(high=high, low=low, bone=bone, bones=None, rule=None, density=density, reach=0.0005, roots=skin.roots))

    # Binding.
    def armature(self):
        data = bpy.data.armatures.new(self.name)
        rig = bpy.data.objects.new(self.name, data)
        bpy.context.scene.collection.objects.link(rig)
        select([rig])
        bpy.ops.object.mode_set(mode="EDIT")
        for name, (parent, head, tail) in self.bones.items():
            b = data.edit_bones.new(name)
            b.head, b.tail = head, tail
            b.align_roll((1, 0, 0) if abs((b.tail - b.head).normalized().x) < 0.9 else (0, 1, 0))
            if parent:
                b.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        return rig

    def _weights(self, rig, part):
        low, names = part["low"], list(self.bones)
        if part.get("base") is not None and not part["bone"]:
            plain = part["base"].object("plain")
            select([plain])
            mod = plain.modifiers.new("Fewer", "DECIMATE")
            mod.ratio = min(1, 5000 / (len(part["base"].Q) * 2))
            bpy.ops.object.modifier_apply(modifier=mod.name)
            A, W = self._weights(rig, dict(low=plain, bone=None, bones=part["bones"], rule=None))
            bpy.data.objects.remove(plain)
            P = np.empty(len(low.data.vertices) * 3)
            low.data.vertices.foreach_get("co", P)
            P = P.reshape(-1, 3)
            out = np.empty((len(P), len(names)))
            for i, p in enumerate(P):
                d = np.sum((A - p) ** 2, 1)
                near = np.argpartition(d, 5)[:5]
                w = 1 / (d[near] + 1e-5)
                out[i] = w @ W[near] / w.sum()
            return P, part["rule"](P, out, names) if part["rule"] else out
        n = len(low.data.vertices)
        P = np.empty(n * 3)
        low.data.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3)
        W = np.zeros((n, len(names)))
        if part["bone"]:
            W[:, names.index(part["bone"])] = 1
            return P, W
        use = part["bones"] or names
        for b in rig.data.bones:
            b.use_deform = b.name in use
        select([low, rig])
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        for g in low.vertex_groups:
            j = names.index(g.name)
            for v in low.data.vertices:
                for e in v.groups:
                    if e.group == g.index:
                        W[v.index, j] = e.weight
        low.parent = None
        low.modifiers.clear()
        low.vertex_groups.clear()
        lost = W.sum(1) < 1e-3
        if lost.any():
            # Heat did not reach these, so the closest bones take them.
            d = np.full((lost.sum(), len(names)), 9.0)
            for name in use:
                _, a, b = self.bones[name]
                pts = np.array([a, b], float)
                d[:, names.index(name)] = path_distance(pts, *P[lost].T)[0]
            w = 1 / (d + 0.01) ** 4
            W[lost] = w / w.sum(1)[:, None]
            print("  weights by distance for", int(lost.sum()), "of", n)
        if part["rule"]:
            W = part["rule"](P, W, names)
        return P, W

    def _cut(self, part, names):
        import bmesh

        def share(*starts):
            return part["W"][:, [i for i, n in enumerate(names) if n.startswith(starts)]].sum(1)

        # Plates part cleanly at the joints instead of stretching over them.
        groups = np.column_stack([share("pelvis", "spine", "chest", "neck", "clav"), share("upper"), share("lower", "hand", "fingers"), share("thigh"), share("shin", "ankle", "toes")])
        main = groups.argmax(1)
        far, arm = share("lower", "hand", "fingers"), share("upper", "lower", "hand", "fingers")
        trunk, low = share("pelvis", "spine", "chest", "thigh", "shin"), share("pelvis", "spine", "thigh", "shin")
        bm = bmesh.new()
        bm.from_mesh(part["low"].data)
        bm.verts.ensure_lookup_table()
        gone = []
        for f in bm.faces:
            i = [v.index for v in f.verts]
            if part["split"] == "plates" and len(set(main[i])) > 1:
                gone.append(f)
            elif (far[i].max() > 0.5 and trunk[i].max() > 0.5) or (arm[i].max() > 0.6 and low[i].max() > 0.5):
                gone.append(f)
        bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY")
        loose = [v.index for v in bm.verts if not v.link_faces]
        keep = np.setdiff1d(np.arange(len(bm.verts)), loose)
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in loose], context="VERTS")
        bm.to_mesh(part["low"].data)
        bm.free()
        part["P"], part["W"] = part["P"][keep], part["W"][keep]

    def build(self, size=1024, samples=24):
        self._merge()
        tick("sculpted")
        names = list(self.bones)
        rig = self.armature()
        done = []
        for part in self.parts:
            if "fixed" in part:
                part["W"] = part["fixed"]
            elif "roots" not in part:
                part["P"], part["W"] = self._weights(rig, part)
                if part.get("split"):
                    self._cut(part, names)
                if not part["bone"]:
                    done.append(part)
        for part in self.parts:
            if "roots" in part:
                if part["bone"]:
                    part["P"], part["W"] = self._weights(rig, part)
                    if "shape" in part:
                        part["W"] = part["shape"](part["P"], part["W"], names)
                    continue
                # A blade moves with the skin at its root.
                P, W = (np.concatenate([p[k] for p in done]) for k in "PW")
                R, back = np.unique(part["roots"], axis=0, return_inverse=True)
                near = np.array([np.argmin(np.sum((P - r) ** 2, 1)) for r in R])
                part["W"] = W[near[back.ravel()]]
        lows = [p["low"] for p in self.parts]
        # Parts that matter more get larger islands.
        for o in lows:
            o.data.uv_layers.new(name="UVMap")
        select(lows)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0, area_weight=0.3)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode="OBJECT")
        for p in self.parts:
            uv = p["low"].data.uv_layers[0].uv
            a = np.empty(len(uv) * 2, np.float32)
            uv.foreach_get("vector", a)
            uv.foreach_set("vector", a * p["density"])
        select(lows)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(margin=6 / size, margin_method="FRACTION", rotate=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        tick('bound')
        mat = self._bake(size, samples)
        tick('baked')
        tris = 0
        for p in self.parts:
            low = p["low"]
            W = p["W"].copy()
            # Four bones a point at most.
            W[W < np.sort(W, 1)[:, [-4]]] = 0
            W[W < 0.02] = 0
            W /= np.maximum(W.sum(1), 1e-9)[:, None]
            for j, name in enumerate(names):
                g = low.vertex_groups.new(name=name)
                for i in np.nonzero(W[:, j])[0]:
                    g.add([int(i)], float(W[i, j]), "REPLACE")
            for a in ("Col", "Mat", "Glow"):
                if a in low.data.attributes:
                    low.data.attributes.remove(low.data.attributes[a])
            low.data.materials.clear()
            low.data.materials.append(mat)
            tris += sum(len(f.vertices) - 2 for f in low.data.polygons)
        for p in self.parts:
            bpy.data.objects.remove(p["high"])
        select(lows)
        if len(lows) > 1:
            bpy.ops.object.join()
        body = lows[0]
        body.name = body.data.name = self.name + "_body"
        for b in rig.data.bones:
            b.use_deform = True
        body.data.validate()
        body.parent = rig
        body.modifiers.new("Rig", "ARMATURE").object = rig
        print(self.name, "triangles", tris, "bones", len(names))
        return rig, body

    def _bake(self, size, samples):
        scene = bpy.context.scene
        scene.cycles.samples = samples
        scene.cycles.use_denoising = False
        scene.render.use_persistent_data = False
        shown = [o for o in scene.objects if not o.hide_render]
        images = {}
        labels = ["color", "orm", "normal"]
        if any(self._glows(p["high"]) for p in self.parts):
            labels.append("glow")
        for o in scene.objects:
            o.hide_render = True
        for p in self.parts:
            p["high"].hide_render = False
            low = p["low"]
            low.hide_render = False
            # The light copy must not cast occlusion on its own dense one.
            low.visible_shadow = low.visible_diffuse = False
            m = bpy.data.materials.new("Target")
            m.use_nodes = True
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            m.node_tree.nodes.active = node
            low.data.materials.clear()
            low.data.materials.append(m)
            p["target"] = node
        for label in labels:
            image = images[label] = bpy.data.images.new(f"{self.name}_{label}", size, size, alpha=True, float_buffer=True)
            image.colorspace_settings.name = "Linear Rec.709" if label in ("color", "glow") else "Non-Color"
            image.generated_color = (0, 0, 0, 0)
            for p in self.parts:
                p["target"].image = image
                wire(p["high"].data.materials[0], label)
                select([p["high"], p["low"]])
                bpy.context.view_layer.objects.active = p["low"]
                bpy.ops.object.bake(
                    type="NORMAL" if label == "normal" else "EMIT",
                    use_selected_to_active=True,
                    cage_extrusion=p["reach"],
                    max_ray_distance=p["reach"] * 3,
                    use_clear=False,
                    margin=0,
                )
            px = np.empty(size * size * 4, np.float32)
            image.pixels.foreach_get(px)
            px = spread(px.reshape(size, size, 4), 12)
            done = bpy.data.images.new(f"{self.name}_{label}_map", size, size, alpha=False)
            done.colorspace_settings.name = "sRGB" if label in ("color", "glow") else "Non-Color"
            if label in ("color", "glow"):
                c = np.clip(px[..., :3], 0, 1)
                px[..., :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
            if label == "normal":
                px[px[..., 3] < 0.5] = (0.5, 0.5, 1, 1)
            px[..., 3] = 1
            done.pixels.foreach_set(px.astype(np.float32).ravel())
            done.update()
            if label == "orm":
                # Roughness needs no more than half the detail.
                done.scale(size // 2, size // 2)
            if label == "normal":
                done.scale(size * 3 // 4, size * 3 // 4)
            done.pack()
            bpy.data.images.remove(image)
            images[label] = done
        for o in shown:
            o.hide_render = False
        mat = bpy.data.materials.new(self.name)
        mat.use_nodes = True
        mat.use_backface_culling = False
        n = Nodes(mat.node_tree)
        shader = mat.node_tree.nodes["Principled BSDF"]
        link = mat.node_tree.links.new

        def texture(label):
            node = n.add("TexImage")
            node.image = images[label]
            return node.outputs[0]

        link(texture("color"), shader.inputs["Base Color"])
        split = n.add("SeparateColor", Color=texture("orm"))
        link(split.outputs[1], shader.inputs["Roughness"])
        link(split.outputs[2], shader.inputs["Metallic"])
        link(n.add("NormalMap", Color=texture("normal")).outputs[0], shader.inputs["Normal"])
        if "glow" in images:
            link(texture("glow"), shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = GLOW
        return mat

    def _glows(self, obj):
        at = obj.data.attributes["Glow"].data
        a = np.empty(len(at) * 4, np.float32)
        at.foreach_get("color", a)
        return a.reshape(-1, 4)[:, :3].max() > 0


# Only light above 1 blooms in the game.
GLOW = 3.0


def spread(px, n):
    """Grows baked islands outward so smaller mip levels do not show the gaps."""
    have = px[..., 3] > 0.5
    px[..., :3] = np.where(have[..., None], px[..., :3] / np.maximum(px[..., 3:], 1e-6), 0)
    for _ in range(n):
        total, count = np.zeros_like(px[..., :3]), np.zeros(px.shape[:2])
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            h = np.roll(have, (dx, dy), (0, 1))
            total += np.roll(px[..., :3], (dx, dy), (0, 1)) * h[..., None]
            count += h
        new = ~have & (count > 0)
        px[new, :3] = total[new] / count[new][:, None]
        have = have | new
    if have.any() and not have.all():
        px[~have, :3] = px[have, :3].mean(0)
    px[..., 3] = have
    return px


# ---------------------------------------------------------------- caching and pictures


def cached(name, make, *sources):
    """Sculpting takes minutes and clips seconds, so sculpts are kept in models/out."""
    text = open(__file__.replace(".pyc", ".py"), encoding="utf8").read().split("# ---------------------------------------------------------------- caching")[0]
    key = hashlib.md5((text + "".join(sources)).encode()).hexdigest()[:10]
    path = os.path.join(OUT, f"{name}-{key}.blend")
    if not os.path.exists(path):
        rig, body = make()
        for old in os.listdir(OUT):
            if old.startswith(name + "-") and old.endswith(".blend"):
                os.remove(os.path.join(OUT, old))
        bpy.data.libraries.write(path, {rig, body}, fake_user=True)
        return rig, body
    with bpy.data.libraries.load(path) as (found, wanted):
        wanted.objects = found.objects
    for o in wanted.objects:
        bpy.context.scene.collection.objects.link(o)
    rig = next(o for o in wanted.objects if o.type == "ARMATURE")
    return rig, next(o for o in wanted.objects if o.type == "MESH")


def studio(warm=(1, 0.87, 0.72)):
    scene = bpy.context.scene
    if "Eye" in scene.objects:
        return scene.objects["Eye"]
    for label, power, color, at in (
        ("Key", 3.6, warm, (-1, -1.3, 1.5)),
        ("Rim", 3.2, (0.6, 0.75, 1), (1.4, 1.2, 0.9)),
        ("Fill", 0.8, (0.8, 0.85, 1), (1.4, -1.2, 0.2)),
    ):
        lamp = bpy.data.objects.new(label, bpy.data.lights.new(label, "SUN"))
        lamp.data.energy, lamp.data.color, lamp.data.angle = power, color, 0.2
        lamp.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    me = bpy.data.meshes.new("Ground")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("Ground", me)
    m = bpy.data.materials.new("Ground")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.1, 0.095, 0.09, 1)
    me.materials.append(m)
    scene.collection.objects.link(ground)
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.13, 0.125, 0.13, 1)
    scene.cycles.samples = 40
    scene.render.use_persistent_data = True
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    return cam


def sheet(name, show, shots, size=520, columns=4):
    """One picture of many views. A shot is (yaw, pitch, look at, distance across[, setup])."""
    scene = bpy.context.scene
    cam = studio()
    cam.data.lens = 85
    scene.cycles.samples, scene.cycles.use_denoising = 40, True
    for o in scene.objects:
        if o.type in ("MESH", "ARMATURE") and o.name != "Ground":
            o.hide_render = o not in show
    scene.render.resolution_x = scene.render.resolution_y = size
    tiles = []
    for yaw, pitch, look, wide, *setup in shots:
        for s in setup:
            s()
        a, b = math.radians(yaw), math.radians(pitch)
        way = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        cam.location = Vector(look) + way * wide * 85 / 36
        cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(OUT, f"tile_{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        tiles.append(px.reshape(size, size, 4))
    while len(tiles) % columns and len(tiles) > columns:
        tiles.append(np.zeros_like(tiles[0]))
    columns = min(columns, len(tiles))
    rows = [np.concatenate(tiles[i : i + columns], 1) for i in range(0, len(tiles), columns)]
    full = np.concatenate(rows[::-1], 0)
    img = bpy.data.images.new("Sheet", full.shape[1], full.shape[0])
    img.pixels.foreach_set(full.ravel())
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
