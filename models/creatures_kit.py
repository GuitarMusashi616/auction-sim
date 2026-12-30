"""Sculpting, painting, rigging and animation for the monsters of dungeons 3 to 5.

A monster is a list of parts. Each part has a dense sculpt with colors painted on
its vertices and a light mesh that goes into the game. The sculpt is baked onto the
light mesh, so the relief and the brushwork survive at a low triangle count.
Z is up, monsters face -Y and stand on the origin. Angles are in degrees.
"""

import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector, Quaternion, kdtree
import paint

FPS = 40
TIMES = dict(idle=3, attack=0.9, special=1.2, hurt=0.45, dodge=0.5, fall=1)
A = np.array


def rgb(c):
    return A(paint.rgb(c)[:3])


def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def ramp(x, low, high):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


# Noise ---------------------------------------------------------------------
def _hash(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 144665) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def noise(p, scale=1.0, seed=0, octaves=1, ridge=False):
    """Gradient noise around 0, or ridges from 0 to 1. Scale may be a vector."""
    p = np.asarray(p, float) * scale
    total, size, weight = 0, 0, 1.0
    for o in range(octaves):
        q = p * 2.03**o + o * 17.31
        i = np.floor(q).astype(np.int64)
        f = q - i
        u = f * f * f * (f * (f * 6 - 15) + 10)
        out = 0
        for c in range(8):
            d = A([c & 1, c >> 1 & 1, c >> 2 & 1])
            h = _hash(*(i + d).T, seed + o)
            g = np.stack([(h & 1023) / 511.5 - 1, (h >> 10 & 1023) / 511.5 - 1, (h >> 20 & 1023) / 511.5 - 1], -1)
            w = np.prod(np.where(d, u, 1 - u), -1)
            out = out + w * np.einsum("ij,ij->i", g, f - d)
        out = out * 1.35
        total = total + weight * ((1 - np.abs(out) * 2) if ridge else out)
        size += weight
        weight *= 0.5
    return total / size


def cells(p, scale=1.0, seed=0):
    """Distance to the nearest and second nearest scattered point, and an id 0..1."""
    p = np.asarray(p, float) * scale
    i = np.floor(p).astype(np.int64)
    near = np.full(len(p), 9.0)
    second = near.copy()
    ident = np.zeros(len(p))
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                q = i + (x, y, z)
                h = _hash(*q.T, seed)
                at = q + np.stack([(h & 1023), (h >> 10 & 1023), (h >> 20 & 1023)], -1) / 1023
                d = np.linalg.norm(at - p, axis=1)
                hit = d < near
                second = np.where(hit, near, np.minimum(second, d))
                ident = np.where(hit, (h & 4095) / 4095, ident)
                near = np.where(hit, d, near)
    return near, second, ident


# Curves --------------------------------------------------------------------
def spline(points, n):
    """Catmull-Rom through points (any number of columns), n even samples."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    fine = 24
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, fine, endpoint=False)[:, None]
        a, b, c, d = p[i - 1 : i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    out = np.vstack(out + [p[-2:-1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))])
    want = np.linspace(0, s[-1], n)
    return np.stack([np.interp(want, s, out[:, k]) for k in range(out.shape[1])], -1)


def frames(path):
    """Tangent and two steady side vectors along a path."""
    t = norm(np.gradient(path, axis=0))
    up = A([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else A([0, 1.0, 0])
    a = norm(np.cross(t[0], up))
    side = []
    for i in range(len(t)):
        a = norm(a - t[i] * np.dot(a, t[i]))
        side.append(a)
    side = A(side)
    return t, side, np.cross(t, side)


def tube(path, radius, n=12, flat=1.0, cap=True, turn=0.0):
    """Tube mesh along a path. Radius is a number or one per point. Flat squeezes
    the second axis. Returns vertices, faces, and along/around coordinates."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    _, a, b = frames(path)
    ang = np.arange(n) * 2 * np.pi / n + np.asarray(turn).reshape(-1, 1)
    ring = path[:, None] + r[:, None, None] * (np.cos(ang)[..., None] * a[:, None] + flat * np.sin(ang)[..., None] * b[:, None])
    v = ring.reshape(-1, 3)
    m = len(path)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % n
    f = [tuple(q) for q in np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1)]
    along = np.repeat(np.linspace(0, 1, m), n)
    around = np.tile(np.arange(n) / n, m)
    if cap:
        v = np.vstack([v, path[:1], path[-1:]])
        a0, a1 = m * n, m * n + 1
        f += [(a0, (j + 1) % n, j) for j in range(n)]
        f += [(a1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n) for j in range(n)]
        along, around = np.append(along, [0, 1]), np.append(around, [0, 0])
    return v, f, along, around


def tube_uv(row, n):
    """Texture coordinates in meters for a capped tube, one tuple a face, so that
    a tube has one seam and not many."""
    m = len(row)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(row[:, :3], axis=0), axis=1))])
    w = 2 * math.pi * max(float(row[:, 3].mean()), 0.002) / n
    out = [((j * w, s[i]), ((j + 1) * w, s[i]), ((j + 1) * w, s[i + 1]), (j * w, s[i + 1])) for i in range(m - 1) for j in range(n)]
    out += [(((j + 0.5) * w, s[0] - row[0, 3]), ((j + 1) * w, s[0]), (j * w, s[0])) for j in range(n)]
    out += [(((j + 0.5) * w, s[-1] + row[-1, 3]), (j * w, s[-1]), ((j + 1) * w, s[-1])) for j in range(n)]
    return out


def sheet(fn, nu, nv, wrap=False):
    """Grid mesh from fn(u, v) -> points, u and v from 0 to 1."""
    u, v = np.meshgrid(np.linspace(0, 1, nu, endpoint=not wrap), np.linspace(0, 1, nv), indexing="ij")
    p = np.asarray(fn(u.ravel(), v.ravel()), float)
    f = []
    for i in range(nu if wrap else nu - 1):
        k = (i + 1) % nu
        f += [(i * nv + j, k * nv + j, k * nv + j + 1, i * nv + j + 1) for j in range(nv - 1)]
    return p, f, u.ravel(), v.ravel()


def join(meshes):
    vs, fs, n = [], [], 0
    for v, f in meshes:
        vs.append(np.asarray(v, float))
        fs += [tuple(int(i) + n for i in q) for q in f]
        n += len(v)
    return np.vstack(vs), fs


def turn(x=0, y=0, z=0):
    """Rotation matrix about X, then Y, then Z."""
    x, y, z = np.radians([x, y, z])
    rx = A([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    ry = A([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    rz = A([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def arc(a, b):
    """Shortest rotation from direction a to b."""
    a, b = norm(a), norm(b)
    v, c = np.cross(a, b), np.dot(a, b)
    if c < -0.9999:
        side = norm(np.cross(a, [1, 0, 0] if abs(a[0]) < 0.8 else [0, 1, 0]))
        return 2 * np.outer(side, side) - np.eye(3)
    k = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


# Clay: smooth solids on a grid ---------------------------------------------
class Clay:
    """Sculpts from soft solids. Each blob may carry a tag for later masks."""

    def __init__(s, low, high, voxel):
        s.low, s.voxel = A(low, float), voxel
        s.shape = np.ceil((A(high, float) - s.low) / voxel).astype(int) + 1
        s.d = np.full(s.shape, 1.0, np.float32)
        s.blobs = []

    def _apply(s, fn, low, high, k, op, tag):
        pad = k + 4 * s.voxel
        a = np.clip(np.floor((A(low) - pad - s.low) / s.voxel).astype(int), 0, s.shape)
        b = np.clip(np.ceil((A(high) + pad - s.low) / s.voxel).astype(int) + 1, 0, s.shape)
        if (b <= a).any():
            return
        axes = [s.low[i] + s.voxel * np.arange(a[i], b[i]) for i in range(3)]
        p = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
        d = fn(p).reshape(b - a).astype(np.float32)
        cut = tuple(slice(i, j) for i, j in zip(a, b))
        old = s.d[cut]
        if op == "add":
            h = np.maximum(k - np.abs(old - d), 0) / max(k, 1e-6)
            s.d[cut] = np.minimum(old, d) - h * h * k / 4
        else:
            h = np.maximum(k - np.abs(old + d), 0) / max(k, 1e-6)
            s.d[cut] = np.maximum(old, -d) + h * h * k / 4
        if tag:
            s.blobs.append((tag, fn))

    def limb(s, points, radii, k=0.03, op="add", tag=None, flat=None):
        """Tapered capsule through points. Flat is (axis, factor) to squash it."""
        pts, r = np.asarray(points, float), np.broadcast_to(np.asarray(radii, float), (len(points),))
        squash = None
        if flat:
            ax, factor = norm(flat[0]), flat[1]
            squash = np.eye(3) + (1 / factor - 1) * np.outer(ax, ax)
            mid = pts.mean(0)

        def fn(p):
            q, pp = p, pts
            if squash is not None:
                q, pp = (p - mid) @ squash, (pts - mid) @ squash
            best = np.full(len(q), 9.0)
            for a, b, ra, rb in zip(pp[:-1], pp[1:], r[:-1], r[1:]):
                ab = b - a
                l2 = max(ab @ ab, 1e-9)
                t = np.clip((q - a) @ ab / l2, 0, 1)
                # Slightly swollen taper reads as muscle and is close enough to a distance.
                d = np.linalg.norm(q - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
                best = np.minimum(best, d)
            return best * (min(1, flat[1]) if flat else 1)

        big = r.max() * (max(1, flat[1]) if flat else 1)
        s._apply(fn, pts.min(0) - big, pts.max(0) + big, k, op, tag)
        return fn

    def ball(s, at, size, rot=None, k=0.03, op="add", tag=None):
        at, size = A(at, float), np.broadcast_to(A(size, float), (3,))
        m = np.eye(3) if rot is None else rot

        def fn(p):
            q = (p - at) @ m
            k0 = np.linalg.norm(q / size, axis=1)
            k1 = np.maximum(np.linalg.norm(q / size**2, axis=1), 1e-6)
            return k0 * (k0 - 1) / k1

        s._apply(fn, at - size.max(), at + size.max(), k, op, tag)
        return fn

    def field(s, fn, low, high, k=0.01, op="add", tag=None):
        s._apply(fn, low, high, k, op, tag)

    def near(s, tag, p):
        best = np.full(len(p), 9.0)
        for t, fn in s.blobs:
            if t == tag or (isinstance(tag, tuple) and t in tag):
                best = np.minimum(best, fn(p))
        return best

    def mesh(s, smooth=2, divide=0):
        import openvdb

        grid = openvdb.FloatGrid(1.0)
        grid.copyFromArray(s.d)
        grid.transform = openvdb.createLinearTransform(s.voxel)
        v, t, q = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        v = np.asarray(v, float) + s.low
        f = [tuple(int(i) for i in x[::-1]) for x in q] + [tuple(int(i) for i in x[::-1]) for x in t]
        s.d = None
        v = relax(v, f, smooth)
        if divide:
            v, f = divided(v, f, divide)
        return v, f


# Mesh helpers --------------------------------------------------------------
def edges(f):
    out = []
    for n in {len(q) for q in f}:
        q = A([x for x in f if len(x) == n])
        out += [np.stack([q[:, i], q[:, (i + 1) % n]], -1) for i in range(n)]
    e = np.sort(np.vstack(out), 1)
    return np.unique(e, axis=0)


def spread(value, e, steps, pull=0.5):
    """Averages a per-vertex value with its neighbors."""
    v = np.asarray(value, float).copy()
    flat = v.ndim == 1
    v = v.reshape(len(v), -1)
    count = np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1)[:, None]
    for _ in range(steps):
        s = np.stack([np.bincount(e[:, 0], v[e[:, 1], c], len(v)) + np.bincount(e[:, 1], v[e[:, 0], c], len(v)) for c in range(v.shape[1])], -1)
        v += pull * (s / count - v)
    return v[:, 0] if flat else v


def relax(v, f, steps):
    if not steps:
        return v
    e = edges(f)
    for _ in range(steps):
        v = spread(v, e, 1, 0.5)
        v = spread(v, e, 1, -0.52)
    return v


def normals(v, f):
    out = np.zeros((len(v), 3))
    for n in {len(q) for q in f}:
        q = A([x for x in f if len(x) == n])
        if n == 3:
            c = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])
        elif n == 4:
            c = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
        else:
            c = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])
        for i in range(n):
            for a in range(3):
                out[:, a] += np.bincount(q[:, i], c[:, a], len(v))
    return norm(out)


def outward(v, f):
    """Turns the faces of a closed mesh so that they look out."""
    tri = A([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    e = np.sort(np.vstack([np.stack([[q[i], q[(i + 1) % len(q)]] for i in range(len(q))]) for q in f]), 1)
    if (np.unique(e, axis=0, return_counts=True)[1] < 2).any():
        return f
    c = v.mean(0)
    volume = np.einsum("ij,ij->i", v[tri[:, 0]] - c, np.cross(v[tri[:, 1]] - c, v[tri[:, 2]] - c)).sum()
    return f if volume > 0 else [tuple(q[::-1]) for q in f]


def to_object(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(x) for x in np.asarray(v, float)], [], [tuple(int(i) for i in q) for q in f])
    me.validate()
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def arrays(o, evaluated=True):
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
    else:
        me = o.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    m = np.array(o.matrix_world)
    v = v.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]
    f = [tuple(p.vertices) for p in me.polygons]
    if np.linalg.det(m[:3, :3]) < 0:
        f = [q[::-1] for q in f]
    if evaluated:
        ev.to_mesh_clear()
    return v, f


def divided(v, f, levels=1, simple=False):
    o = to_object("tmp", v, f)
    mod = o.modifiers.new("s", "SUBSURF")
    mod.levels = mod.render_levels = levels
    mod.subdivision_type = "SIMPLE" if simple else "CATMULL_CLARK"
    out = arrays(o)
    drop(o)
    return out


def reduced(v, f, tris, symmetric=False):
    """Collapses edges down to about the wanted triangle count."""
    o = to_object("tmp", v, f)
    total = sum(len(q) - 2 for q in f)
    if tris < total:
        mod = o.modifiers.new("d", "DECIMATE")
        mod.ratio = tris / total
        mod.use_collapse_triangulate = True
        if symmetric:
            mod.use_symmetry = True
            mod.symmetry_axis = "X"
    out = arrays(o)
    drop(o)
    return out


def drop(o):
    me = o.data
    bpy.data.objects.remove(o)
    if isinstance(me, bpy.types.Mesh) and not me.users:
        bpy.data.meshes.remove(me)


_library = {}


def grab(names, levels=2):
    """World-space arrays of CC0 base meshes by name."""
    want = [n for n in names if (n, levels) not in _library]
    if want:
        with bpy.data.libraries.load(paint.source(paint.BODIES)) as (found, wanted):
            wanted.objects = [n for n in found.objects if n in want or n.startswith("GEO-skeletion") and any(w.startswith("GEO-skeletion") for w in want)]
        got = [o for o in wanted.objects if o]
        for o in got:
            bpy.context.scene.collection.objects.link(o)
            for m in o.modifiers:
                if m.type == "MULTIRES":
                    m.levels = m.render_levels = min(levels, m.total_levels)
                elif m.type == "SUBSURF":
                    m.levels = m.render_levels = min(levels, 1)
        bpy.context.view_layer.update()
        for o in got:
            key = next((w for w in want if o.name == w or o.name.startswith(w + ".0")), o.name)
            _library[key, levels] = arrays(o)
        for o in got:
            bpy.data.objects.remove(o)
    return [_library[n, levels] for n in names]


def islands(v, f):
    """Splits a mesh into connected pieces, as lists of vertex ids."""
    e = edges(f)
    label = np.arange(len(v))
    while True:
        low = np.minimum(label[e[:, 0]], label[e[:, 1]])
        new = label.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    return [np.where(label == i)[0] for i in np.unique(label)]


def keep(v, f, mask):
    """The part of a mesh whose vertices are all in the mask."""
    idx = -np.ones(len(v), int)
    idx[mask] = np.arange(mask.sum())
    return v[mask], [tuple(idx[i] for i in q) for q in f if all(mask[i] for i in q)]


def clip(v, f, value):
    """Cuts a mesh along the line where a per-vertex value is 0 and keeps the part
    above it. Also returns (i, j, t) to carry other per-vertex data across."""
    tri = A([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    value = np.where(np.abs(value) < 1e-9, 1e-9, value)
    up = value > 0
    count = up[tri].sum(1)
    out = [tri[count == 3]]
    src = [np.stack([np.arange(len(v)), np.arange(len(v)), np.zeros(len(v))], 1)]
    pairs, faces = {}, []

    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in pairs:
            t = value[key[0]] / (value[key[0]] - value[key[1]])
            pairs[key] = len(v) + len(pairs)
            src.append(A([[key[0], key[1], t]]))
        return pairs[key]

    for t in tri[(count == 1) | (count == 2)]:
        while not (up[t[0]] and not up[t[2]] if up[t].sum() == 2 and up[t[1]] else up[t[0]] and up[t].sum() == 1):
            t = np.roll(t, 1)
        a, b, c = (int(x) for x in t)
        if up[b]:
            d, e = cut(b, c), cut(c, a)
            faces += [(a, b, d), (a, d, e)]
        else:
            faces.append((a, cut(a, b), cut(c, a)))
    if faces:
        out.append(A(faces))
    tri = np.vstack(out).astype(int)
    src = np.vstack(src)
    used, back = np.unique(tri, return_inverse=True)
    src = src[used]
    i, j, t = src[:, 0].astype(int), src[:, 1].astype(int), src[:, 2:3]
    return v[i] * (1 - t) + v[j] * t, [tuple(int(k) for k in q) for q in back.reshape(-1, 3)], (i, j, t)


def carry(data, how):
    i, j, t = how
    return data[i] * (1 - t) + data[j] * t if data.ndim > 1 else data[i] * (1 - t[:, 0]) + data[j] * t[:, 0]


def hull(points, cuts=(), bevel=0.0, fine=None):
    """Convex shard from points. Returns the crisp mesh and a beveled, divided one."""
    import bmesh

    bm = bmesh.new()
    for p in points:
        bm.verts.new(tuple(p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    loose = [x for x in bm.verts if not x.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    for at, n in cuts:
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=n, clear_outer=True)
        rim = [x for x in r["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
        if rim:
            bmesh.ops.contextual_create(bm, geom=rim)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    def out(b):
        b.verts.index_update()
        return A([x.co[:] for x in b.verts]), [tuple(x.index for x in q.verts) for q in b.faces]

    crisp = bm.copy()
    bmesh.ops.triangulate(crisp, faces=crisp.faces)
    low = out(crisp)
    crisp.free()
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    longest = max((max(p) - min(p)) for p in np.asarray(points).T)
    for _ in range(9):
        far = [e for e in bm.edges if e.calc_length() > (fine or max(0.01, longest / 48))]
        if not far or len(bm.verts) > 16000:
            break
        bmesh.ops.subdivide_edges(bm, edges=far, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    high = out(bm)
    bm.free()
    return low, high


# Parts and paint -----------------------------------------------------------
class Part:
    """A sculpt and its light mesh, with paint in per-vertex arrays."""

    def __init__(s, name, v, f, tris=1000, low=None, skin=None, cut=False, sharp=None, reach=0.015):
        s.name, s.v, s.f, s.tris, s.low, s.skin, s.cut, s.sharp, s.reach = name, np.asarray(v, float), f, tris, low, skin, cut, sharp, reach
        n = len(s.v)
        s.detail = 1.0  # share of the texture compared with its area
        s.soft = False  # soft parts may sink into the floor when the body falls
        s.f = outward(s.v, s.f)
        if low:
            faces, uv = outward(A(low[0], float), low[1]), low[2] if len(low) > 2 else None
            if uv and faces[0] != tuple(low[1][0]):
                uv = [q and q[::-1] for q in uv]
            s.low = (low[0], faces, uv)
        s.col = np.full((n, 3), 0.2)
        s.surf = np.tile([0.7, 0.0, 0.4], (n, 1))  # rough, metal, edge light
        s.fin = np.tile([0.3, 7.0, 1.0], (n, 1))  # relief, stroke scale, shade in cavities
        s.glow = np.zeros((n, 3))
        s._e = s._n = None

    @property
    def e(s):
        if s._e is None:
            s._e = edges(s.f)
        return s._e

    @property
    def n(s):
        if s._n is None:
            s._n = normals(s.v, s.f)
        return s._n

    def push(s, amount):
        """Moves the surface along its normals."""
        s.v = s.v + s.n * np.asarray(amount, float).reshape(-1, 1)
        s._n = None
        return s

    def curve(s, steps=12):
        """Bumps are positive and hollows negative, about -1 to 1."""
        d = np.einsum("ij,ij->i", s.v - spread(s.v, s.e, steps), s.n)
        return np.clip(d / max(np.percentile(np.abs(d), 96), 1e-6), -1.5, 1.5)

    def fill(s, color, rough=0.7, metal=0.0, edge=0.4, grain=0.3, stroke=7, shade=1.0, mask=None):
        """Lays down a color and finish, everywhere or through a mask from 0 to 1."""
        m = np.ones(len(s.v)) if mask is None else np.clip(mask, 0, 1)
        m = m[:, None]
        s.col = s.col * (1 - m) + (rgb(color) if isinstance(color, str) else color) * m
        s.surf = s.surf * (1 - m) + A([rough, metal, edge]) * m
        s.fin = s.fin * (1 - m) + A([grain, stroke, shade]) * m
        return s

    def tint(s, color, mask):
        m = np.clip(mask, 0, 1)[:, None]
        s.col = s.col * (1 - m) + rgb(color) * m
        return s

    def times(s, factor):
        s.col = np.clip(s.col * np.asarray(factor, float).reshape(len(s.v), -1), 0, 1)
        return s

    def shine(s, color, mask):
        m = np.clip(mask, 0, 1)[:, None]
        s.glow = s.glow * (1 - m) + rgb(color) * m
        return s

    def wash(s, top=1.18, under=0.6, feet=0.25, height=0.6):
        """Painted light: warm from above, cool below, darker toward the floor."""
        z = s.n[:, 2]
        up = ramp(z, -0.7, 0.9)[:, None]
        tone = A([under * 0.96, under * 0.96, under * 1.04]) * (1 - up) + A([top * 1.03, top, top * 0.94]) * up
        low = 1 - feet * (1 - ramp(s.v[:, 2], 0, height))
        s.col = np.clip(s.col * tone * low[:, None], 0, 1)
        return s


def merge(name, parts, tris=None, **kw):
    """One part from several that share a light-mesh budget."""
    v, f = join([(p.v, p.f) for p in parts])
    low = None
    if tris is None:
        lows = [p.low or (*reduced(p.v, p.f, p.tris), None) for p in parts]
        low = join([q[:2] for q in lows]) + (sum((q[2] or [None] * len(q[1]) for q in lows), []),)
    out = Part(name, v, f, tris or sum(p.tris for p in parts), low, **kw)
    for key in ("col", "surf", "fin", "glow"):
        setattr(out, key, np.vstack([getattr(p, key) for p in parts]))
    if all(isinstance(p.skin, np.ndarray) for p in parts):
        out.skin = np.vstack([p.skin for p in parts])
    return out


def canvas():
    """The one material of every sculpt. It reads the painted vertices and adds
    brush strokes, dirt in the cavities and light on the edges."""
    mat = bpy.data.materials.new("Canvas")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    n = paint.Nodes(tree)

    def attr(name):
        node = tree.nodes.new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Color"]

    def parts(name):
        return n.add("SeparateColor", Color=attr(name)).outputs

    col, glow = attr("col"), attr("glow")
    rough, metal, edgy = parts("surf")
    grain, stroke, shade = parts("fin")
    stroke = n.math("MULTIPLY", stroke, 20.0)
    place = n.add("TexCoord").outputs["Object"]
    wobble = n.add("TexNoise", Vector=place, Scale=2.3, Detail=2.0)
    bent = n.add("VectorMath", i0=place, i1=wobble.outputs["Color"])
    bent.operation = "ADD"
    strokes = n.add("TexNoise", Vector=bent.outputs[0], Scale=stroke, Detail=4.0, Roughness=0.65).outputs[0]
    broad = n.add("TexNoise", Vector=place, Scale=2.4, Detail=2.0).outputs[0]
    ao = n.add("AmbientOcclusion", Distance=0.12)
    ao.samples = 16
    hollow = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(ao.outputs["AO"], 0.2, 0.95)), shade, clamp=True)
    point = n.ramp(n.add("NewGeometry").outputs["Pointiness"], 0.51, 0.6)
    point = n.math("MULTIPLY", n.math("MULTIPLY", point, n.ramp(strokes, 0.3, 0.6)), edgy)
    dark = n.mix(1.0, col, (0.3, 0.26, 0.34, 1), "MULTIPLY")
    bright = n.mix(1.0, n.mix(1.0, col, (1.9, 1.8, 1.65, 1), "MULTIPLY"), (0.035, 0.032, 0.028, 1), "ADD")
    tone = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(strokes, 0.34, 0.6)), 0.45), col, dark)
    tone = n.mix(n.math("MULTIPLY", n.ramp(broad, 0.5, 0.75), 0.25), tone, bright)
    tone = n.mix(n.math("MULTIPLY", hollow, 0.85), tone, dark)
    tone = n.mix(point, tone, bright)
    r = n.math("ADD", rough, n.math("MULTIPLY", n.math("SUBTRACT", strokes, 0.5), 0.28))
    r = n.math("SUBTRACT", r, n.math("MULTIPLY", point, 0.12), clamp=True)
    bump = n.add("Bump", Strength=grain, Distance=0.01, Height=strokes)
    shader = n.add("BsdfPrincipled", Base_Color=tone, Roughness=r, Metallic=metal, Normal=bump.outputs[0])
    tree.links.new(glow, shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1
    orm = n.add("CombineColor", Red=1.0, Green=r, Blue=metal).outputs[0]
    out = n.add("OutputMaterial", Surface=shader.outputs[0])
    lamp = n.add("Emission")
    target = tree.nodes.new("ShaderNodeTexImage")
    tree.nodes.active = target

    def show(what, image=None):
        target.image = image
        tree.nodes.active = target
        if what == "normal":
            tree.links.new(shader.outputs[0], out.inputs[0])
        else:
            tree.links.new(dict(color=tone, orm=orm, glow=glow)[what], lamp.inputs[0])
            tree.links.new(lamp.outputs[0], out.inputs[0])

    return mat, show


def pixels(image, value=None):
    size = image.size[0]
    if value is None:
        a = np.empty(size * size * 4, np.float32)
        image.pixels.foreach_get(a)
        return a.reshape(size, size, 4)
    image.pixels.foreach_set(value.astype(np.float32).ravel())
    image.update()


def grow(maps, valid, steps):
    """Fills texels outside the valid area from their neighbors."""
    for _ in range(steps):
        if valid.all():
            break
        total = np.zeros(valid.shape)
        sums = [np.zeros(m.shape) for m in maps]
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            v = np.roll(valid, (dy, dx), (0, 1))
            total += v
            for s, m in zip(sums, maps):
                s += np.roll(m, (dy, dx), (0, 1)) * v[..., None]
        fresh = ~valid & (total > 0)
        for s, m in zip(sums, maps):
            m[fresh] = s[fresh] / total[fresh][:, None]
        valid = valid | fresh
    return valid


def unwrap(parts, lows):
    """One layout for all parts. Parts with more detail get more room."""
    # Wide angles keep the pieces few, and every seam costs vertices.
    for o in lows:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
    for p, o in zip(parts, lows):
        given = p.low[2] if p.low else None
        todo = np.ones(len(o.data.polygons), bool)
        if given:
            layer = o.data.uv_layers.active.data
            for q, uv in zip(o.data.polygons, given):
                if uv:
                    todo[q.index] = False
                    for i, x in zip(q.loop_indices, uv):
                        layer[i].uv = x
        o.data.polygons.foreach_set("select", todo)
        o.data.edges.foreach_set("select", np.zeros(len(o.data.edges), bool))
        o.data.vertices.foreach_set("select", np.zeros(len(o.data.vertices), bool))
        o.data.update()
    paint.select(lows)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.uv.smart_project(angle_limit=math.radians(80), island_margin=0.003, area_weight=0.6)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for p, o in zip(parts, lows):
        layer = o.data.uv_layers.active.data
        uv = np.empty(len(layer) * 2, np.float32)
        layer.foreach_get("uv", uv)
        layer.foreach_set("uv", uv * p.detail)
    paint.select(lows)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def finish(name, parts, rig, size=1024, samples=16, weight=None):
    """Bakes the parts and returns the skinned game mesh."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.bake.margin = 0
    scene.render.bake.use_clear = False
    mat, show = canvas()
    highs, lows, area = [], [], []
    for p in parts:
        hi = to_object(p.name + "_hi", p.v, p.f)
        for key, value in (("col", p.col), ("surf", p.surf), ("fin", p.fin / [1, 20, 1]), ("glow", p.glow)):
            layer = hi.data.attributes.new(key, "FLOAT_COLOR", "POINT")
            layer.data.foreach_set("color", np.hstack([value, np.ones((len(value), 1))]).astype(np.float32).ravel())
        hi.data.shade_smooth()
        paint.paint(hi, mat)
        v, f = p.low[:2] if p.low else reduced(p.v, p.f, p.tris)
        lo = to_object(p.name + "_lo", v, f)
        lo.data.shade_smooth()
        if p.sharp:
            lo.data.set_sharp_from_angle(angle=math.radians(p.sharp))
        highs.append(hi)
        lows.append(lo)
        p.light = lo
        for g in p.weights_on(np.asarray(v, float), rig):
            pass
    print(name, "triangles", [(p.name, sum(len(q.vertices) - 2 for q in o.data.polygons)) for p, o in zip(parts, lows)])
    unwrap(parts, lows)
    images = {}
    glows = any(p.glow.max() > 0 for p in parts)
    blank = bpy.data.materials.new("Blank")
    blank.use_nodes = True
    slot = blank.node_tree.nodes.new("ShaderNodeTexImage")
    blank.node_tree.nodes.active = slot
    for o in lows:
        paint.paint(o, blank)
    for kind in ["color", "orm", "normal"] + (["glow"] if glows else []):
        image = images[kind] = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=True, float_buffer=False)
        image.colorspace_settings.name = "sRGB" if kind in ("color", "glow") else "Non-Color"
        image.generated_color = (0, 0, 0, 0)
        slot.image = image
        show(kind)
        for p, hi, lo in zip(parts, highs, lows):
            if kind == "glow" and p.glow.max() == 0:
                continue
            for o in highs + lows:
                o.hide_render = o not in (hi, lo)
            paint.select([lo, hi])
            bpy.ops.object.bake(
                type="NORMAL" if kind == "normal" else "EMIT",
                use_selected_to_active=True,
                cage_extrusion=p.reach,
                max_ray_distance=p.reach * 2.2,
                margin=0,
                use_clear=False,
            )
    # Which texels belong to a surface, and which of those to cut-out cloth.
    owner = bpy.data.images.new("owner", size, size, alpha=True)
    owner.colorspace_settings.name = "Non-Color"
    owner.generated_color = (0, 0, 0, 0)
    slot.image = owner
    tree = blank.node_tree
    lamp = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(lamp.outputs[0], next(x for x in tree.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    for p, lo in zip(parts, lows):
        lo.hide_render = False
        lamp.inputs[0].default_value = (1, 1, 0, 1) if p.cut else (1, 0, 0, 1)
        paint.select([lo])
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=0, use_clear=False)
    own = pixels(owner)
    cloth, inside = own[..., 1] > 0.5, own[..., 0] > 0.5
    maps = {k: pixels(i) for k, i in images.items()}
    hit = maps["orm"][..., 0] > 0.5
    print("missed", round(float((inside & ~hit & ~cloth).sum() / max(inside.sum(), 1)), 4))
    layers = [m[..., :3].astype(float) for m in maps.values()]
    grow(layers, hit.copy(), 72)
    flat = {k: v for k, v in zip(maps, layers)}
    alpha = np.ones(hit.shape)
    alpha[cloth] = hit[cloth]
    for k, image in images.items():
        a = maps[k]
        a[..., :3] = flat[k]
        a[..., 3] = alpha if k == "color" else 1
        if k == "normal":
            empty = a[..., :3].sum(-1) < 0.05
            a[empty, :3] = (0.5, 0.5, 1)
        pixels(image, a)
        # Relief and finish need fewer pixels than color.
        small = size if k == "color" else 1024 if k == "normal" and size > 1024 else 768 if k == "normal" else 512
        if small < size:
            image.scale(small, small)
        image.pack()
    final = bpy.data.materials.new(name)
    final.use_nodes = True
    n = paint.Nodes(final.node_tree)
    shader = final.node_tree.nodes["Principled BSDF"]
    link = final.node_tree.links.new

    def texture(kind):
        node = n.add("TexImage")
        node.image = images[kind]
        return node

    color = texture("color")
    link(color.outputs[0], shader.inputs["Base Color"])
    cutout = any(p.cut for p in parts)
    if cutout:
        link(n.math("GREATER_THAN", color.outputs[1], 0.5), shader.inputs["Alpha"])
    final.use_backface_culling = not cutout
    split = n.add("SeparateColor", Color=texture("orm").outputs[0])
    link(split.outputs[1], shader.inputs["Roughness"])
    link(split.outputs[2], shader.inputs["Metallic"])
    link(n.add("NormalMap", Color=texture("normal").outputs[0]).outputs[0], shader.inputs["Normal"])
    if glows:
        link(texture("glow").outputs[0], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 1
    for o in highs:
        drop(o)
    for o in lows:
        o.hide_render = False
        paint.paint(o, final)
    paint.select(lows)
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = body.data.name = name + "_mesh"
    body.parent = rig.obj
    body.modifiers.new("Armature", "ARMATURE").object = rig.obj
    return body


def _weights_on(p, v, rig):
    """Writes the part's bone weights, four a vertex, to its light mesh."""
    if callable(p.skin):
        w = p.skin(v)
    elif isinstance(p.skin, str):
        w = np.zeros((len(v), len(rig.names)))
        w[:, rig.index[p.skin]] = 1
    else:
        tree = kdtree.KDTree(len(p.v))
        for i, x in enumerate(p.v):
            tree.insert(x, i)
        tree.balance()
        w = p.skin[[tree.find(x)[1] for x in v]]
    w = np.asarray(w, float).copy()
    order = np.argsort(-w, 1)
    np.put_along_axis(w, order[:, 4:], 0, 1)
    w[w < 0.02] = 0
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    o = p.light
    for b in np.where(w.max(0) > 0)[0]:
        group = o.vertex_groups.new(name=rig.names[b])
        for i in np.where(w[:, b] > 0)[0]:
            group.add([int(i)], float(w[i, b]), "REPLACE")
    p.lowskin = (v, w)
    return ()


Part.weights_on = _weights_on


# Rig -----------------------------------------------------------------------
class Rig:
    """Bones as (name, parent, head, tail). Poses are rotations in the axes of the
    whole monster: +X leans forward, +Y tips to its right, +Z turns to its left."""

    def __init__(s, name, bones, limbs=(), springs=()):
        s.name = name
        s.names = [b[0] for b in bones]
        s.index = {n: i for i, n in enumerate(s.names)}
        s.parent = [s.index[b[1]] if b[1] else -1 for b in bones]
        s.head = A([b[2] for b in bones], float)
        s.tail = A([b[3] for b in bones], float)
        s.limbs = {l["name"]: l for l in limbs}
        s.springs = springs
        data = bpy.data.armatures.new(name)
        s.obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(s.obj)
        paint.select([s.obj])
        bpy.ops.object.mode_set(mode="EDIT")
        for n, p, h, t in bones:
            b = data.edit_bones.new(n)
            b.head, b.tail = h, t
            if p:
                b.parent = data.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
        s.rest = [np.array(data.bones[n].matrix_local.to_3x3()) for n in s.names]

    def skin(s, p, bones, radius=None, k=0.03):
        """Weights by distance to bones, less each bone's radius. Bones may be a
        list of names or a dict of name to radius."""
        p = np.asarray(p, float)
        radii = bones if isinstance(bones, dict) else {b: 0 for b in bones}
        d = np.full((len(p), len(s.names)), 1e3)
        for b, r in radii.items():
            i = s.index[b]
            ab = s.tail[i] - s.head[i]
            t = np.clip((p - s.head[i]) @ ab / max(ab @ ab, 1e-9), 0, 1)
            d[:, i] = np.linalg.norm(p - s.head[i] - t[:, None] * ab, axis=1) - r
        d -= d.min(1, keepdims=True)
        w = np.exp(-np.minimum(d / k, 60))
        return w / w.sum(1, keepdims=True)

    def solve(s, pose):
        """Global rotation and head position of every bone."""
        n = len(s.names)
        G, P = np.zeros((n, 3, 3)), np.zeros((n, 3))
        done = {}
        for l in s.limbs.values():
            done[s.index[l["upper"]]] = l
        fixed = {}
        for i in range(n):
            p = s.parent[i]
            name = s.names[i]
            local = turn(*pose.get(name, (0, 0, 0)))
            if p < 0:
                G[i] = local
                P[i] = s.head[i] + pose.get("move", 0)
            else:
                P[i] = P[p] + G[p] @ (s.head[i] - s.head[p])
                G[i] = G[p] @ local
            if i in done:
                for b, g in s._reach(done[i], pose, G, P, i).items():
                    fixed[b] = g
            if i in fixed:
                G[i] = fixed[i]
            if name + "!" in pose:
                # A chain or a flail hangs in a set direction, whatever holds it.
                w = pose.get(name + "%", (1, 0, 0))[0]
                aim = arc(s.tail[i] - s.head[i], pose[name + "!"])
                G[i] = np.array(quat(G[i]).slerp(quat(aim) if quat(G[i]).dot(quat(aim)) >= 0 else -quat(aim), w).to_matrix())
        return G, P

    def _reach(s, l, pose, G, P, i):
        """Two-bone reach. Returns rotations for the limb's bones."""
        name = l["name"]
        up, low, end = s.index[l["upper"]], s.index[l["lower"]], s.index[l["end"]]
        mid = s.index[l["mid"]] if l.get("mid") else None
        space = s.index[l["space"]] if l.get("space") else None
        M, at = (G[space], P[space] - G[space] @ s.head[space]) if space is not None else (np.eye(3), np.zeros(3))
        goal = M @ (s.head[end] + A(pose.get(name, (0, 0, 0)), float)) + at
        aim = M @ turn(*pose.get(name + "~", (0, 0, 0)))
        if name + "@" in pose:
            # A held weapon is aimed by the way it points and the way its edge faces.
            aim = M @ frame((0, 0, 0), pose[name + "@"], pose[name + "#"]) @ frame((0, 0, 0), l["axis"], l["edge"]).T
        joint = end
        out = {}
        if mid is not None:
            tilt = M @ turn(*pose.get(name + "|", (0, 0, 0)))
            goal = goal - tilt @ (s.head[end] - s.head[mid])
            joint = mid
        a = P[i]
        l1 = np.linalg.norm(s.head[low] - s.head[up])
        l2 = np.linalg.norm(s.head[joint] - s.head[low])
        to = goal - a
        dist = np.clip(np.linalg.norm(to), abs(l1 - l2) * 1.02 + 1e-4, (l1 + l2) * 0.998)
        d = norm(to)
        pole = A(l["pole"], float)
        want = M @ (pole + A(pose.get(name + "^", (0, 0, 0)), float)) if l.get("space") else pole + A(pose.get(name + "^", (0, 0, 0)), float)
        side = norm(want - d * (want @ d))
        c = np.clip((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
        knee = a + d * l1 * c + side * l1 * math.sqrt(1 - c * c)
        foot = a + d * dist

        def basis(d, p):
            d = norm(d)
            p = norm(p - d * (p @ d))
            return np.stack([d, p, np.cross(d, p)], 1)

        r1, r2 = s.head[low] - s.head[up], s.head[joint] - s.head[low]
        g1 = basis(knee - a, side) @ basis(r1, pole).T
        g2 = basis(foot - knee, side) @ basis(r2, pole).T
        out = {up: g1, low: g2}
        if mid is not None:
            out[mid] = tilt
        if not l.get("loose"):
            out[end] = aim
        # A weight below 1 lets go of the target, as a falling body does.
        w = pose.get(name + "%", (1, 0, 0))[0]
        if w < 0.999:
            p = s.parent[up]
            free = G[p] if p >= 0 else np.eye(3)
            for b in [x for x in (up, low, mid, end) if x is not None and x in out]:
                free = free @ turn(*pose.get(s.names[b], (0, 0, 0)))
                q = quat(out[b]).slerp(quat(free), 1 - max(0, w)) if quat(out[b]).dot(quat(free)) >= 0 else quat(out[b]).slerp(-quat(free), 1 - max(0, w))
                out[b] = np.array(q.to_matrix())
        return out

    def swing(s, tracks, dt, state=None, rate=2, floor=None):
        """Follow-through for loose chains. Tracks is a list of (G, P) per frame,
        changed in place. State carries the motion into the next clip."""
        chains = [([s.index[b] for b in c["bones"]], c) for c in s.springs]
        state = state or {}
        prev = None
        for G, P in tracks:
            for key, (chain, c) in enumerate(chains):
                stiff, damp, sag = c.get("stiff", 60), c.get("damp", 8), c.get("sag", 0)
                pin = s.parent[chain[0]]
                base = [G[b].copy() for b in chain]
                g_par = G[pin]
                was = prev[0][pin] if prev else g_par
                head = P[chain[0]]
                for j, b in enumerate(chain):
                    head = P[s.parent[b]] + G[s.parent[b]] @ (s.head[b] - s.head[s.parent[b]])
                    P[b] = head
                    length = np.linalg.norm(s.tail[b] - s.head[b])
                    # The rest direction follows both the animated pose and the bent parent.
                    own = base[j] if j == 0 else G[s.parent[b]] @ (base[j - 1].T @ base[j])
                    goal = head + own @ (s.tail[b] - s.head[b])
                    x, v = state.get((key, j), (goal, np.zeros(3)))
                    h = dt / rate
                    for _ in range(rate):
                        force = (goal - x) * stiff * 10 - v * damp * 2 + A([0, 0, -9.8 * sag])
                        v = v + force * h
                        x = x + v * h
                        for up, low, end, size in c.get("legs", ()):
                            # A stepping leg pushes the hem ahead of it.
                            out = G[pin] @ c["out"]
                            for q0, q1 in ((P[s.index[up]], P[s.index[low]]), (P[s.index[low]], P[s.index[end]])):
                                u = np.clip((x[2] - q0[2]) / min(q1[2] - q0[2], -1e-3), 0, 1) if q1[2] < q0[2] else 1.0
                                q = q0 + (q1 - q0) * u
                                gap = (q - x) @ out + size
                                aside = (q - x) - out * ((q - x) @ out)
                                near = 1 - ramp(np.hypot(aside[0], aside[1]), size, size * 2.6)
                                if gap > 0 and near > 0:
                                    x = x + out * gap * float(near)
                        if floor is not None and x[2] < floor:
                            x[2] = floor
                            v = v * 0.5
                        way = norm(x - head)
                        limit = math.radians(c.get("limit", 70))
                        aim = norm(goal - head)
                        ang = math.acos(np.clip(way @ aim, -1, 1))
                        if ang > limit:
                            side = norm(way - aim * (way @ aim))
                            way = aim * math.cos(limit) + side * math.sin(limit)
                        fixed = head + way * length
                        v = v + (fixed - x) / h * 0.4 * (np.linalg.norm(fixed - x) > 1e-4)
                        x = fixed
                    state[key, j] = (x, v)
                    G[b] = arc(own @ (s.tail[b] - s.head[b]), x - head) @ own
                # Anything hanging from the chain moves along.
            s._carry(G, P, chains, tracks)
            prev = (G, P)
        return state

    def _carry(s, G, P, chains, tracks):
        moved = {b for chain, _ in chains for b in chain}
        for i in range(len(s.names)):
            p = s.parent[i]
            if p >= 0 and i not in moved and p in moved:
                P[i] = P[p] + G[p] @ (s.head[i] - s.head[p])

    def write(s, clip, tracks):
        action = bpy.data.actions.new(f"{s.name}|{clip}")
        s.obj.animation_data_create()
        s.obj.animation_data.action = action
        for b in s.obj.pose.bones:
            b.rotation_mode = "QUATERNION"
        last = {}
        still = set()
        for i, n in enumerate(s.names):
            p = s.parent[i]
            if p >= 0 and all(np.abs(G[p].T @ G[i] - np.eye(3)).max() < 1e-3 for G, _ in tracks):
                still.add(n)
        for f, (G, P) in enumerate(tracks):
            for i, n in enumerate(s.names):
                if n in still:
                    continue
                p = s.parent[i]
                local = (G[p].T if p >= 0 else np.eye(3)) @ G[i]
                q = quat(s.rest[i].T @ local @ s.rest[i])
                if n in last and q.dot(last[n]) < 0:
                    q = -q
                last[n] = q
                bone = s.obj.pose.bones[n]
                bone.rotation_quaternion = q
                bone.keyframe_insert("rotation_quaternion", frame=f, group=n)
                if p < 0:
                    bone.location = s.rest[i].T @ (P[i] - s.head[i])
                    bone.keyframe_insert("location", frame=f, group=n)
        s.obj.animation_data.action = None
        track = s.obj.animation_data.nla_tracks.new()
        track.name = f"{s.name}|{clip}"
        strip = track.strips.new(track.name, 0, action)
        strip.name = track.name
        track.mute = True
        return action


def quat(m):
    return Matrix(np.asarray(m).tolist()).to_quaternion()


# Clips ---------------------------------------------------------------------
def pchip(t, x, at):
    """Smooth interpolation that never overshoots a key."""
    t, x = A(t, float), A(x, float)
    if len(t) == 1:
        return x[0]
    h = np.diff(t)[:, None]
    d = np.diff(x, axis=0) / h
    m = np.zeros_like(x)
    for i in range(1, len(t) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        good = a * b > 0
        with np.errstate(divide="ignore", invalid="ignore"):
            m[i] = np.where(good, (w1 + w2) / (w1 / np.where(good, a, 1) + w2 / np.where(good, b, 1)), 0)
    i = int(np.clip(np.searchsorted(t, at, "right") - 1, 0, len(t) - 2))
    s = np.clip((at - t[i]) / h[i][0], 0, 1)
    return (
        (1 + 2 * s) * (1 - s) ** 2 * x[i]
        + s * (1 - s) ** 2 * h[i] * m[i]
        + s * s * (3 - 2 * s) * x[i + 1]
        + s * s * (s - 1) * h[i] * m[i + 1]
    )


def keyed(length, keys, stance=None, lag=None, hold=False):
    """A clip from key poses {time: {channel: (x, y, z)}}. It starts from the
    stance and returns to it unless hold is set. Lag delays channels in seconds."""
    stance, lag = stance or {}, lag or {}
    channels = set(stance) | {c for k in keys.values() for c in k}
    tracks = {}
    for c in channels:
        zero = (1, 0, 0) if c.endswith("%") else (0, 0, 0)
        rest = stance.get(c, zero)
        pts = {t: k[c] for t, k in keys.items() if c in k}
        pts.setdefault(0, rest)
        if not hold:
            pts.setdefault(length, rest)
        times = sorted(pts)
        tracks[c] = (times, [pts[t] for t in times])

    def pose(t):
        return {c: pchip(*tracks[c], max(0, t - lag.get(c, 0)) if t < length or hold else t) for c in channels}

    return pose


def mirrored(pose):
    """Swaps left and right."""
    out = {}
    for c, (x, y, z) in pose.items():
        m = c.replace("_l", "_#").replace("_r", "_l").replace("_#", "_r")
        point = c.endswith("^") or c == "move" or c in ("foot_l", "foot_r", "grip_l", "grip_r")
        out[m] = (-x, y, z) if point else (x, -y, -z)
    return out


def animate(rig, clips, body=None):
    """Samples every clip, adds follow-through and writes the actions."""
    dt = 1 / FPS
    idle = clips["idle"]
    count = round(TIMES["idle"] * FPS)
    state = None
    for _ in range(2):
        warm = [rig.solve(idle(i * dt)) for i in range(count)]
        state = rig.swing(warm, dt, state)
    start = {k: (x.copy(), v.copy()) for k, (x, v) in state.items()}
    for name, seconds in TIMES.items():
        n = round(seconds * FPS)
        tracks = [rig.solve(clips[name](i * dt)) for i in range(n + 1)]
        rig.swing(tracks, dt, {k: (x.copy(), v.copy()) for k, (x, v) in start.items()}, floor=0.02 if name == "fall" else None)
        if name == "idle":
            tracks[-1] = tracks[0] = blend(tracks[0], tracks[-1])
        if body is not None and name == "fall":
            settle(rig, tracks, [p for p in body if not p.soft])
        rig.write(name, tracks)
        if body is not None:
            low = [round(float(v), 3) for v in (min(lowest(rig, t, body) for t in tracks), lowest(rig, tracks[-1], body))]
            print(rig.name, name, "lowest point", low)


def blend(a, b):
    G = A([np.array(quat(x).slerp(quat(y) if quat(x).dot(quat(y)) >= 0 else -quat(y), 0.5).to_matrix()) for x, y in zip(a[0], b[0])])
    return G, (a[1] + b[1]) / 2


def posed(rig, track, body):
    """Vertices of the light parts in a pose."""
    G, P = track
    out = []
    for p in body:
        v, w = p.lowskin
        x = np.zeros_like(v)
        for b in np.where(w.max(0) > 0)[0]:
            x += w[:, b : b + 1] * ((v - rig.head[b]) @ G[b].T + P[b])
        out.append(x)
    return np.vstack(out)


def lowest(rig, track, body):
    return posed(rig, track, body)[:, 2].min()


def settle(rig, tracks, body):
    """Keeps a falling body on top of the floor."""
    low = A([lowest(rig, t, body) for t in tracks])
    down = ramp(np.linspace(0, 1, len(tracks)), 0.16, 0.3)
    lift = np.where(low < 0, -low, -low * down)
    lift = np.maximum(-low, np.convolve(np.pad(lift, 2, "edge"), np.ones(5) / 5, "valid"))
    for i, (G, P) in enumerate(tracks):
        P[:, 2] += lift[i]


# Bodies --------------------------------------------------------------------
def level_set(clay, v, f, k=0.004, op="add", grow=0.0, tag=None):
    """Adds a closed mesh to the clay."""
    import openvdb

    v = np.asarray(v, float)
    pad = 6 * clay.voxel
    a = np.clip(np.floor((v.min(0) - pad - clay.low) / clay.voxel).astype(int), 0, clay.shape)
    b = np.clip(np.ceil((v.max(0) + pad - clay.low) / clay.voxel).astype(int) + 1, 0, clay.shape)
    if (b <= a).any():
        return
    tris = A([q for q in f if len(q) == 3] + [(q[0], q[1], q[2]) for q in f if len(q) == 4] + [(q[0], q[2], q[3]) for q in f if len(q) == 4], np.uint32)
    local = ((v - clay.low) / clay.voxel).astype(np.float32)
    grid = openvdb.FloatGrid.createLevelSetFromPolygons(local, triangles=tris, transform=openvdb.createLinearTransform(1.0), halfWidth=6.0)
    d = np.full(b - a, 6.0, np.float32)
    grid.copyToArray(d, ijk=tuple(int(i) for i in a))
    d = d * clay.voxel - grow
    cut = tuple(slice(i, j) for i, j in zip(a, b))
    old = clay.d[cut]
    if op == "add":
        h = np.maximum(k - np.abs(old - d), 0) / max(k, 1e-6)
        clay.d[cut] = np.minimum(old, d) - h * h * k / 4
    else:
        h = np.maximum(k - np.abs(old + d), 0) / max(k, 1e-6)
        clay.d[cut] = np.maximum(old, -d) + h * h * k / 4


# Joints of the realistic base bodies, left side, before any reshaping.
HUMAN = dict(
    hips=(0, 0.02, 0.9),
    waist=(0, 0.02, 1.03),
    chest=(0, 0.025, 1.2),
    neck=(0, 0.035, 1.43),
    head=(0, 0.015, 1.51),
    crown=(0, 0, 1.685),
    clavicle=(0.03, 0.02, 1.39),
    shoulder=(0.185, 0.03, 1.355),
    elbow=(0.29, 0.03, 1.12),
    wrist=(0.375, -0.055, 0.885),
    knuckle=(0.415, -0.1, 0.8),
    hip=(0.095, 0.02, 0.86),
    knee=(0.165, 0.015, 0.49),
    ankle=(0.215, 0.05, 0.09),
    ball=(0.245, -0.07, 0.025),
    toe=(0.265, -0.15, 0.02),
)
BONES = [
    ("hips", None, "hips", "waist"),
    ("waist", "hips", "waist", "chest"),
    ("chest", "waist", "chest", "neck"),
    ("neck", "chest", "neck", "head"),
    ("head", "neck", "head", "crown"),
    ("clavicle", "chest", "clavicle", "shoulder"),
    ("arm", "clavicle", "shoulder", "elbow"),
    ("fore", "arm", "elbow", "wrist"),
    ("hand", "fore", "wrist", "knuckle"),
    ("thigh", "hips", "hip", "knee"),
    ("shin", "thigh", "knee", "ankle"),
    ("foot", "shin", "ankle", "ball"),
    ("toes", "foot", "ball", "toe"),
]
SIDED = ("clavicle", "arm", "fore", "hand", "thigh", "shin", "foot", "toes")


def flip(p):
    return A(p, float) * [-1, 1, 1]


def human_bones(joints, right=None):
    """Bone list for a body, from left-side joints and right-side exceptions."""
    r = {k: flip(v) for k, v in joints.items()}
    r.update(right or {})
    out = []
    for n, p, h, t in BONES:
        if n in SIDED:
            for side, j in (("_l", joints), ("_r", r)):
                out.append((n + side, p + side if p in SIDED else p, j[h], j[t]))
        else:
            out.append((n, p, joints[h], joints[t]))
    return sorted(out, key=lambda b: 0)


HUMAN_LIMBS = [
    dict(name="foot_l", upper="thigh_l", lower="shin_l", end="foot_l", pole=(0.25, -1, 0)),
    dict(name="foot_r", upper="thigh_r", lower="shin_r", end="foot_r", pole=(-0.25, -1, 0)),
]


def frame(a, b, hint=(0, -1, 0.2)):
    d = norm(A(b, float) - A(a, float))
    s = A(hint, float) - d * np.dot(hint, d)
    if np.linalg.norm(s) < 0.05:
        s = A([0, 0.2, 1]) - d * np.dot([0, 0.2, 1], d)
    s = norm(s)
    return np.stack([d, s, np.cross(d, s)], 1)


def human(body, joints, right=None, thick=None, levels=2, hands=False, eyes=False):
    """A CC0 body reshaped to new joints. Thick scales bones across their length,
    as a number or as (front to back, side to side). Returns mesh arrays."""
    got = grab([body] + ([body + ".eye.L", body + ".eye.R"] if eyes else []), levels)
    v, f = got[0]
    mid, tall = np.mean([v[:, 0].min(), v[:, 0].max()]), 1.685 / v[:, 2].max()
    v = (v - [mid, 0, 0]) * [1, 1, tall]
    old = human_bones(HUMAN)
    new = {b[0]: b for b in human_bones({**HUMAN, **joints}, right)}
    radii = dict(hips=0.12, waist=0.11, chest=0.13, neck=0.05, head=0.08, clavicle=0.05, arm=0.045, fore=0.035, hand=0.035, thigh=0.07, shin=0.05, foot=0.035, toes=0.03)
    d = np.zeros((len(v), len(old)))
    for i, (n, _, h, t) in enumerate(old):
        h, t = A(h, float), A(t, float)
        ab = t - h
        u = np.clip((v - h) @ ab / (ab @ ab), 0, 1)
        d[:, i] = np.linalg.norm(v - h - u[:, None] * ab, axis=1) - radii[n.split("_")[0]]
        # Arms never pull on the trunk, and one side never pulls on the other.
        if n.endswith("_l"):
            d[:, i] += np.where(v[:, 0] < 0, 9 * -v[:, 0], 0)
        if n.endswith("_r"):
            d[:, i] += np.where(v[:, 0] > 0, 9 * v[:, 0], 0)
    d -= d.min(1, keepdims=True)
    w = np.exp(-np.minimum(d / 0.022, 60))
    w /= w.sum(1, keepdims=True)
    w = spread(w, edges(f), 6)
    out = np.zeros_like(v)
    thick = thick or {}
    for i, (n, _, h, t) in enumerate(old):
        h, t = A(h, float), A(t, float)
        nh, nt = A(new[n][2], float), A(new[n][3], float)
        s = thick.get(n, thick.get(n.split("_")[0], 1))
        s = s if isinstance(s, tuple) else (s, s)
        k = np.linalg.norm(nt - nh) / np.linalg.norm(t - h)
        hint = (0, -1, 0.2) if n.split("_")[0] not in ("foot", "toes") else (0, 0.2, 1)
        m = frame(nh, nt, hint) @ np.diag([k, *s]) @ frame(h, t, hint).T
        out += w[:, i : i + 1] * ((v - h) @ m.T + nh)
    if not hands:
        # Hands are sculpted apart, so cut at the wrist.
        reach = np.zeros(len(v), bool)
        for side in (1, -1):
            wr, el = A(HUMAN["wrist"]) * [side, 1, 1], A(HUMAN["elbow"]) * [side, 1, 1]
            reach |= ((v - wr) @ norm(wr - el) > 0.0) & (np.linalg.norm(v - wr, axis=1) < 0.3) & (v[:, 0] * side > 0.25)
        out, f = keep(out, f, ~reach)
    if eyes:
        n, _, h, t = next(b for b in old if b[0] == "head")
        nh, nt = A(new[n][2], float), A(new[n][3], float)
        q = thick.get(n, 1)
        q = q if isinstance(q, tuple) else (q, q)
        m = frame(nh, nt) @ np.diag([np.linalg.norm(nt - nh) / np.linalg.norm(A(t) - A(h)), *q]) @ frame(h, t).T
        balls = [(((ev - [mid, 0, 0]) * [1, 1, tall] - h) @ m.T + nh, ef) for ev, ef in got[1:]]
        return out, f, balls
    return out, f


RADII = dict(hips=0.13, waist=0.12, chest=0.14, neck=0.055, head=0.09, clavicle=0.05, arm=0.045, fore=0.035, hand=0.03, fing=0.02, fingt=0.02, thigh=0.075, shin=0.05, foot=0.035, toes=0.03)


def human_skin(rig, p, scale=1.0, k=0.022, smooth=6, only=None):
    """Weights for a body mesh or a tight garment on it."""
    radii = {n: RADII[n.split("_")[0]] * scale for n in rig.names if n.split("_")[0] in RADII and (not only or n.split("_")[0] in only)}
    w = np.zeros((len(p.v), len(rig.names)))
    left = p.v[:, 0] >= 0
    for side, m in (("_r", left), ("_l", ~left)):
        if m.any():
            w[m] = rig.skin(p.v[m], {n: r for n, r in radii.items() if not n.endswith(side)}, k=k * scale)
    return spread(w, p.e, smooth) if smooth else w


def human_joints(scale=1.0, **changes):
    j = {k: A(v, float) * scale for k, v in HUMAN.items()}
    j.update({k: A(v, float) for k, v in changes.items()})
    return j


def finger_bones(j, right=None, two=False):
    """One bone for the four fingers of each hand, or two so they can grip."""
    out = []
    for s, m in (("l", 1), ("r", -1)):
        q = {k: A(v) * [m, 1, 1] for k, v in j.items()}
        if m < 0:
            q.update(right or {})
        d = q["knuckle"] - q["wrist"]
        end = q["knuckle"] + d * 0.95 + [0, -0.01, 0]
        if two:
            mid = q["knuckle"] * 0.55 + end * 0.45
            out += [(f"fing_{s}", f"hand_{s}", q["knuckle"], mid), (f"fingt_{s}", f"fing_{s}", mid, end)]
        else:
            out.append((f"fing_{s}", f"hand_{s}", q["knuckle"], end))
    return out


def euler(m):
    """Angles that turn() takes, from a rotation matrix."""
    y = math.asin(np.clip(-m[2, 0], -1, 1))
    return tuple(np.degrees([math.atan2(m[2, 1], m[2, 2]), y, math.atan2(m[1, 0], m[0, 0])]))


def about(axis, deg):
    """Angles for a turn about any axis."""
    a, t = norm(axis), math.radians(deg)
    k = A([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return euler(np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k)


def curl(rig, side, deg):
    """Closes the fingers of a hand toward its palm."""
    i = rig.index["fing_" + side]
    d = norm(rig.tail[i] - rig.head[i])
    return about(np.cross(d, [-1 if side == "l" else 1, 0, 0]), deg)


def lathe(name, profile, at=(0, 0, 0), n=20, way=(0, 0, 1), fine=0.01, soft=True, squash=1.0, **kw):
    """A turned shape from (radius, height) pairs."""
    m = arc((0, 0, 1), way)
    rows = [[A(at) + m @ A([max(r, 0.0006) * math.sin(a), -max(r, 0.0006) * math.cos(a) * squash, z]) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)] for r, z in profile]
    p = crisp(name, *loft(rows), divide=fine, **kw)
    p.sharp = None if soft else 38
    return p


def solidified(v, f, thickness):
    o = to_object("tmp", v, f)
    mod = o.modifiers.new("s", "SOLIDIFY")
    mod.thickness, mod.offset = thickness, 0
    out = arrays(o)
    drop(o)
    return out


def fist(rig, side, a, b=None):
    """Curls both finger joints of a hand."""
    out = {}
    for n, deg in ((f"fing_{side}", a), (f"fingt_{side}", a * 1.15 if b is None else b)):
        i = rig.index[n]
        d = norm(rig.tail[i] - rig.head[i])
        out[n] = about(np.cross(d, [-1 if side == "l" else 1, 0, 0]), deg)
    return out


def sleeve(path, r0, r1, drop=0.1, nu=40, nv=18, pleats=7, wave=0.12, flat=1.0):
    """An open sleeve along the arm that hangs lower at the cuff."""
    path = spline(path, nv)
    t, a, b = frames(path)

    def fn(u, v):
        i = np.round(v * (nv - 1)).astype(int)
        ang = u * 2 * np.pi
        r = r0 + (r1 - r0) * v**1.4
        r = r * (1 + wave * v * np.sin(ang * pleats + 3 * v))
        way = np.cos(ang)[:, None] * a[i] + flat * np.sin(ang)[:, None] * b[i]
        p = path[i] + way * r[:, None]
        hang = np.clip(-way[:, 2], 0, 1) * v**2 * drop
        return p - np.outer(hang, [0, 0, 1]) - t[i] * (hang * 0.0)[:, None]

    return sheet(fn, nu, nv, wrap=True)


def rope(name, path, radius=0.012, lo=5, lostep=0.06, seed=0, closed=False, color="8a7350", skin=None):
    path = [A(p, float) for p in path]
    if closed:
        path = path + [path[0]]
    p = cord(name, path, radius, hi=12, lo=lo, step=0.006, lostep=lostep, rough=0.22, ridges=3, twist=0.55 / float(np.min(radius)), seed=seed, skin=skin)
    p.fill(color, 0.9, 0, 0.5, 0.5, 14)
    return p.times(1 - 0.6 * p.crease)


def ring(centre, rx, ry, n=12, tilt=0, wave=0.0, start=0):
    """Points of an oval loop, for belts and ropes."""
    m = turn(tilt)
    return [A(centre) + m @ A([rx * math.sin(start + i * 2 * math.pi / n), -ry * math.cos(start + i * 2 * math.pi / n), wave * math.sin(3 * i * 2 * math.pi / n)]) for i in range(n)]

def capped(v, f):
    """Closes open borders so a mesh can become clay."""
    import bmesh

    o = to_object("tmp", v, f)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    bm.to_mesh(o.data)
    bm.free()
    out = arrays(o, False)
    drop(o)
    return out


def hand(clay, wrist, aim, back, size=1.0, curl=(20, 30, 25), spread_by=7, claw=0.0, side=1, thumb=35, bone=1.0, tag="hand"):
    """Sculpts a hand. Aim points along the fingers, back out of the back of the
    hand, side is 1 for the left. Returns the middle of the palm, the knuckles and
    claw tips as (base, tip) pairs."""
    aim = norm(aim)
    back = norm(A(back, float) - aim * np.dot(back, aim))
    across = np.cross(aim, back) * side  # toward the thumb
    S = size
    wrist = A(wrist, float)
    at = lambda a, b, c: wrist + S * (aim * a + across * b + back * c)
    clay.limb([at(-0.02, 0, 0), at(0.02, 0, 0)], [0.026 * S * bone, 0.027 * S], k=0.02 * S, tag=tag, flat=(back, 0.8))
    tips, knuckles = [], []
    for i, (off, length, start) in enumerate(((0.032, 0.93, 0.088), (0.011, 1.04, 0.094), (-0.011, 0.97, 0.088), (-0.031, 0.78, 0.078))):
        base = at(start, off, 0.004)
        knuckles.append(base)
        clay.limb([at(0.012, off * 0.45, 0), base], [0.016 * S, 0.0115 * S * bone], k=0.014 * S, tag=tag)
        fan = off * spread_by
        d = norm(aim + across * fan)
        p, ang = base, 0
        clay.ball(p + back * 0.003 * S, 0.0125 * S * (0.5 + 0.5 * bone), k=0.008 * S, tag=tag)
        for j, (l, r) in enumerate(((0.043, 0.0098), (0.028, 0.009), (0.022, 0.0078))):
            ang += curl[j] * (1 + 0.12 * (i - 1))
            a = math.radians(ang)
            q = p + S * l * length * (d * math.cos(a) - back * math.sin(a))
            clay.limb([p, q], [r * S * bone, (r - 0.0012) * S * bone], k=0.006 * S, tag=tag)
            if j < 2:
                clay.ball(q, (r + 0.0018) * S, k=0.005 * S, tag=tag)
            p, last = q, norm(q - p)
        tips.append((p, p + S * claw * norm(last - back * 0.25)))
    a = math.radians(thumb)
    p = at(0.015, 0.02, -0.004)
    d = norm(aim * math.cos(a) + across * math.sin(a) - back * 0.35)
    for j, (l, r) in enumerate(((0.045, 0.015), (0.034, 0.0115), (0.026, 0.0095))):
        q = p + S * l * d
        clay.limb([p, q], [r * S, (r - 0.002) * S * bone], k=0.01 * S, tag=tag)
        p = q
        d = norm(d - back * 0.25 + aim * 0.22 * (curl[0] / 30))
    tips.append((p, p + S * claw * 0.9 * d))
    return at(0.075, 0, -0.03), knuckles, tips


# The CC0 skeleton: joints on the left side and the bone each piece belongs to.
BONY = dict(
    hips=(0, 0.0, 1.0), waist=(0, -0.02, 1.1), chest=(0, 0.01, 1.24), neck=(0, 0.0, 1.49), head=(0, -0.01, 1.61), crown=(0, -0.03, 1.76),
    clavicle=(0.03, -0.04, 1.45), shoulder=(0.183, -0.016, 1.428), elbow=(0.332, 0.011, 1.163), wrist=(0.421, -0.063, 0.931), knuckle=(0.445, -0.095, 0.855),
    hip=(0.083, -0.025, 0.926), knee=(0.112, -0.007, 0.5), ankle=(0.124, -0.018, 0.073), ball=(0.15, -0.14, 0.018), toe=(0.17, -0.2, 0.01),
)


def bone_of(n):
    side = "_l" if n.endswith(".L") else "_r" if n.endswith(".R") else ""
    if "lumbar" in n:
        return "waist"
    if "thoracic" in n or "ripcage" in n:
        return "chest"
    for key, bone in (("cervical", "neck"), ("skull", "head"), ("clavicle", "clavicle"), ("scapula", "clavicle"), ("humerus", "arm"), ("radius", "fore"), ("ulna", "fore"), ("hand_center", "hand"), ("metacarpal", "hand"), ("thumb", "hand"), ("femur", "thigh"), ("patella", "shin"), ("tibula", "shin"), ("fibula", "shin"), ("metatarsal", "foot"), ("foot_", "foot")):
        if key in n:
            return bone + side
    if any(k in n for k in ("index", "middle.", "ring", "little", "proximal", "distal")):
        return ("toes" if n.split(".")[-2] in "12345" else "fing") + side
    return "hips"


def skeleton_pieces(scale, levels=1):
    """The human skeleton as a list of (name, bone, joint, vertices, faces)."""
    with bpy.data.libraries.load(paint.source(paint.BODIES)) as (found, wanted):
        wanted.objects = [n for n in found.objects if n.startswith("GEO-skeletion")]
    got = [o for o in wanted.objects if o]
    for o in got:
        bpy.context.scene.collection.objects.link(o)
        for m in o.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels = levels
    bpy.context.view_layer.update()
    out = []
    for o in got:
        v, f = arrays(o)
        if o.name.endswith("ripcage") and np.ptp(v[:, 0]) < 0.2:
            print("half rib cage")
        at = A(o.matrix_world.translation)
        name = o.name.split("skeletion.")[1]
        out.append([name, bone_of("." + name), (at + [7.411, 0, 0]) * scale, (v + [7.411, 0, 0]) * scale, f])
    for o in got:
        bpy.data.objects.remove(o)
    return out


def place(pieces, joints, right=None, thick=1.0, source=None):
    """Moves skeleton pieces onto other joints, bone by bone."""
    old = {b[0]: b for b in human_bones(source or BONY)}
    new = {b[0]: b for b in human_bones(joints, right)}
    out = []
    for n, bone, at, v, f in pieces:
        key = bone.replace("fing", "hand")
        _, _, h, t = old[key]
        _, _, nh, nt = new[key]
        h, t, nh, nt = (A(x, float) for x in (h, t, nh, nt))
        hint = (0, 0.2, 1) if key.split("_")[0] in ("foot", "toes") else (0, -1, 0.2)
        q = thick.get(key.split("_")[0], 1) if isinstance(thick, dict) else thick
        k = np.linalg.norm(nt - nh) / np.linalg.norm(t - h)
        m = frame(nh, nt, hint) @ np.diag([k, q, q]) @ frame(h, t, hint).T
        out.append([n, bone, (at - h) @ m.T + nh, (v - h) @ m.T + nh, f])
    return out


def chain(path, size=0.03, wire=0.006, rig=None, bones=None, lo=4, color="4a4643"):
    """Iron links along a path. Each link follows the nearest of the bones."""
    path = np.asarray(path, float)
    length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    n = max(2, int(round(length / (size * 1.28))))
    s = spline(path, n + 1)
    t, a, b = frames(s)
    links = []
    for i in range(n):
        c, d = (s[i] + s[i + 1]) / 2, norm(s[i + 1] - s[i])
        side = a[i] if i % 2 else b[i]
        side = norm(side - d * (side @ d))
        pts = [c + d * size * 0.86 * math.cos(q) + side * size * 0.52 * math.sin(q) * (1 + 0.15 * abs(math.cos(q))) for q in np.linspace(0, 2 * math.pi, 9)]
        p = cord("link", pts, wire, hi=8, lo=lo, step=0.005, lostep=size * 0.62, rough=0.08, seed=i)
        p.fill(color, 0.5, 0.8, 0.7, 0.25, 7).tint("5a3a28", ramp(noise(p.v, 30, i, 2), 0, 0.4) * 0.6)
        if rig:
            w = rig.skin(c[None], bones, k=0.02)
            p.skin = np.repeat(w, len(p.v), 0)
        links.append(p)
    return merge("chain", links, reach=0.008)


def fold(pieces, side, angles):
    """Curls the finger bones of one hand. Angles are for the three joints."""
    s = ".L" if side == "l" else ".R"
    at = {p[0]: p for p in pieces}
    for finger in ("index", "middle", "ring", "little", "thumb"):
        chain = [at[n] for n in (f"proximal.{finger}{s}", f"middle.{finger}{s}", f"distal.{finger}{s}") if n in at]
        d = norm(chain[-1][2] - chain[0][2])
        axis = np.cross(d, [-1 if side == "l" else 1, 0, 0]) if finger != "thumb" else np.cross(d, [-0.3 if side == "l" else 0.3, 0.9, -0.3])
        total = np.eye(3)
        at_new = chain[0][2]
        for i, p in enumerate(chain):
            k = angles[i] * (0.5 if finger == "thumb" else 1)
            joint = p[2].copy()
            if i:
                at_new = prev_new + total @ (joint - prev)
            total = turn(*about(axis, k)) @ total
            p[3] = (p[3] - joint) @ total.T + at_new
            prev, prev_new = joint, at_new


def loft(rows, closed=True, caps=True):
    """Skin over rows of points, each row a cross-section."""
    rows = np.asarray(rows, float)
    m, n = rows.shape[:2]
    f = []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    if caps and closed:
        f += [tuple(range(n))[::-1], tuple((m - 1) * n + j for j in range(n))]
    return rows.reshape(-1, 3), f


def crisp(name, v, f, bevel=0.0, tris=None, divide=0.0, **kw):
    """A hard-edged part. The sculpt gets rounded edges and enough points to paint."""
    import bmesh

    o = to_object("tmp", v, f)
    low = arrays(o, False)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.35], offset=bevel, segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    if divide:
        for _ in range(9):
            far = [e for e in bm.edges if e.calc_length() > divide]
            if not far or len(bm.verts) > 60000:
                break
            bmesh.ops.subdivide_edges(bm, edges=far, cuts=1)
            bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
    bm.to_mesh(o.data)
    bm.free()
    hv, hf = arrays(o, False)
    drop(o)
    p = Part(name, hv, hf, low=low if tris is None else reduced(*low, tris), **kw)
    p.sharp = p.sharp or 38
    return p


def helix(path, radius, turns, phase=0.0, n=16, wobble=0.0, seed=0):
    """A path that winds around another one. Radius is a number or one per point."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    q = spline(np.hstack([path, r[:, None]]), n)
    _, a, b = frames(q[:, :3])
    ang = phase + np.linspace(0, turns * 2 * np.pi, n)
    ang = ang + wobble * np.sin(np.linspace(0, 9, n) + seed)
    return q[:, :3] + q[:, 3:4] * (np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b)


# Common pieces -------------------------------------------------------------
def cord(name, path, radius, hi=14, lo=6, step=0.012, lostep=0.07, rough=0.0, ridges=0, seed=0, twist=0.0, flat=1.0, skin=None, reach=None):
    """Vine, stick, rope or horn along a path. Ridges and twist shape the bark or
    the strands. Path and radius are splined."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    row = np.hstack([path, r[:, None]])
    many = max(4, int(length / step))
    few = max(3, int(length / lostep) + 1)
    s = spline(row, many)
    v, f, along, around = tube(s[:, :3], np.maximum(s[:, 3], 0.0008), hi, flat)
    centre = np.vstack([np.repeat(s[:, :3], hi, 0), s[:1, :3], s[-1:, :3]])
    size = np.append(np.repeat(s[:, 3], hi), [s[0, 3], s[-1, 3]])
    shift = np.zeros(len(v))
    if ridges:
        a = around * 2 * np.pi * ridges + along * length * twist
        shift += (np.abs(np.sin(a / 2)) - 0.55) * rough
        crease = 1 - ramp(np.abs(np.sin(a / 2)), 0, 0.35)
    else:
        crease = np.zeros(len(v))
    if rough:
        shift += noise(v, 1 / max(r.max() * 1.4, 1e-3), seed, 2) * rough
    v = centre + (v - centre) * (1 + shift[:, None])
    l = spline(row, few)
    low = tube(l[:, :3], np.maximum(l[:, 3], 0.0008) * (1.04 if lo > 4 else 1.12), lo, flat)[:2]
    low = (*low, tube_uv(l, max(3, lo)))
    p = Part(name, v, f, low=low, skin=skin, reach=reach or max(0.006, r.max() * 0.6))
    p.along, p.around, p.crease, p.size = along, around, crease, size
    return p


def thorn(name, at, way, length, width, bend=(0, 0, -0.3), lo=4, flat=0.6):
    at, way = A(at, float), norm(way)
    b = A(bend, float) * length
    path = [at - way * width * 0.6, at + way * length * 0.4, at + way * length * 0.8 + b * 0.45, at + way * length + b]
    p = cord(name, path, [width, width * 0.55, width * 0.22, 0.0009], hi=8, lo=lo, step=length / 9, lostep=length / 2.2, flat=flat)
    return p


def thorns(path, radius, count, size, seed=0, start=0.05, end=0.95, **kw):
    """Curved thorns scattered along a path. Radius per path point."""
    rng = np.random.default_rng(seed)
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    s = spline(np.hstack([path, r[:, None]]), 80)
    t, a, b = frames(s[:, :3])
    out = []
    for i in range(count):
        u = start + (end - start) * (i + rng.uniform(0.1, 0.9)) / count
        k = int(u * 79)
        ang = i * 2.4 + rng.uniform(-0.6, 0.6)
        d = np.cos(ang) * a[k] + np.sin(ang) * b[k]
        l = size * rng.uniform(0.7, 1.25)
        out.append(thorn("thorn", s[k, :3] + d * s[k, 3] * 0.85, d + t[k] * 0.35, l, l * 0.26, bend=t[k] * -0.35, **kw))
    return out


def leaf(name, at, way, up, length, width, curl=0.25, fold=0.3, seed=0, lo=(4, 2)):
    """A leaf with a midrib. The light mesh is a folded strip that the texture
    cuts to shape, so the part it goes into needs cut=True."""
    way = norm(way)
    up = norm(A(up, float) - way * np.dot(up, way))
    side = np.cross(way, up)

    def make(nu, nv, detail):
        def fn(u, v):
            w = np.full(len(u), width * 1.1)
            if detail:
                w = np.sin(np.pi * np.clip(u, 0, 1) ** 0.75) ** 0.8 * width
                w = w * (1 + 0.09 * np.abs(np.sin(u * 23 + seed)))
            x = (v - 0.5) * w
            z = np.abs(v - 0.5) * w * fold * 2 - curl * length * u * u
            if detail:
                z = z + 0.004 * np.sin((u * 1.0 - np.abs(v - 0.5) * 0.6) * 42) * np.abs(v - 0.5)
            return A(at) + np.outer(u * length, way) + np.outer(x, side) + np.outer(z, up)

        return sheet(fn, nu, nv)

    v, f, u, w = make(22, 11, True)
    p = Part(name, v, f, low=make(lo[0], lo[1] + 1, False)[:2], reach=0.012)
    p.u, p.w = u, w
    p.rib = 1 - ramp(np.abs(w - 0.5), 0.02, 0.09)
    p.vein = ramp(np.sin((u - np.abs(w - 0.5) * 0.6) * 42), 0.6, 1)
    return p


def drape(v, f, pinned, colliders=(), frames_=60, stiff=8, mass=0.4, gap=0.012, wind=None, drag=1.0):
    """Lets cloth fall over colliders. Pinned is a weight per vertex."""
    scene = bpy.context.scene
    o = to_object("cloth", v, f)
    g = o.vertex_groups.new(name="pin")
    for i in np.where(np.asarray(pinned) > 0.01)[0]:
        g.add([int(i)], float(pinned[i]), "REPLACE")
    solid = []
    for cv, cf in colliders:
        c = to_object("solid", cv, cf)
        c.modifiers.new("c", "COLLISION")
        c.collision.thickness_outer = gap
        c.collision.cloth_friction = 12
        solid.append(c)
    mod = o.modifiers.new("cloth", "CLOTH")
    q = mod.settings
    q.quality = 8
    q.mass = mass
    q.air_damping = drag
    q.tension_stiffness = q.compression_stiffness = 18
    q.shear_stiffness = 6
    q.bending_stiffness = stiff
    q.vertex_group_mass = "pin"
    mod.collision_settings.use_collision = bool(colliders)
    mod.collision_settings.distance_min = gap
    mod.collision_settings.use_self_collision = False
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames_ + 1
    puff = None
    if wind:
        way, power = wind
        puff = bpy.data.objects.new("wind", None)
        scene.collection.objects.link(puff)
        puff.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler()
        puff.field.type = "WIND"
        puff.field.strength = power
        puff.field.noise = 1.5
    scene.frame_start, scene.frame_end = 1, frames_ + 1
    for i in range(1, frames_ + 1):
        scene.frame_set(i)
    out = arrays(o)[0]
    drop(o)
    for c in solid:
        drop(c)
    if puff:
        bpy.data.objects.remove(puff)
    scene.frame_set(0)
    return out


def cloth(name, v, f, u, w, holes=None, tris=800, thick=0.0, divide=2, wrinkle=0.004, seed=0, skin=None):
    """A cloth part from a draped sheet. Holes(u, w) is above 0 where cloth is
    gone. The light mesh keeps the whole sheet and the texture cuts the edge."""
    o = to_object("tmp", v, f)
    e = np.stack([u, w], -1)
    fine, ff = divided(v, f, divide)
    tree = kdtree.KDTree(len(v))
    for i, x in enumerate(v):
        tree.insert(x, i)
    tree.balance()
    drop(o)
    # Sheet coordinates at the finer points, weighted from the nearest coarse ones.
    uv = np.zeros((len(fine), 2))
    for i, x in enumerate(fine):
        near = tree.find_n(x, 4)
        k = A([1 / (d + 1e-5) ** 2 for _, _, d in near])
        uv[i] = (e[[j for _, j, _ in near]] * k[:, None]).sum(0) / k.sum()
    if holes is not None:
        fv, ff, how = clip(fine, ff, -holes(uv[:, 0], uv[:, 1]))
        uv = carry(uv, how)
    else:
        fv = fine
    p = Part(name, fv, ff, low=reduced(v, f, tris), cut=holes is not None, skin=skin, reach=0.014)
    p.u, p.w = uv.T
    if wrinkle:
        p.push(noise(p.v, 28, seed, 2) * wrinkle + noise(p.v, 9, seed + 3) * wrinkle)
    return p


def shell(name, v, f, mask, thickness, tris, relief=None, **kw):
    """A garment lifted off the body where the mask is above 0."""
    n = normals(v, f)
    v = v + n * thickness
    v, f, how = clip(v, f, np.asarray(mask, float))
    if isinstance(kw.get("skin"), np.ndarray):
        kw["skin"] = carry(kw["skin"], how)
    p = Part(name, v, f, tris, reach=kw.pop("reach", 0.02), **kw)
    if relief is not None:
        p.push(relief(p.v))
    return p


def fibers(v, segments, width=0.05):
    """Coordinates that run along the nearest segment, for bark, sinew and fur.
    The second result says which segment that is."""
    best, out, which = np.full(len(v), 9.0), np.zeros((len(v), 3)), np.zeros(len(v), int)
    offset = 0
    for i, (a, b) in enumerate(segments):
        a, b = A(a, float), A(b, float)
        d = norm(b - a)
        l = np.linalg.norm(b - a)
        t = (v - a) @ d
        rest = v - a - np.clip(t, 0, l)[:, None] * d
        dist = np.linalg.norm(rest, axis=1)
        m = frame(a, b)
        radial = norm(v - a - t[:, None] * d) @ m[:, 1:]
        q = np.column_stack([radial * width, t + offset])
        hit = dist < best
        best = np.where(hit, dist, best)
        out[hit] = q[hit]
        which[hit] = i
        offset += l + 0.37
    return out, which


class Skirt:
    """Hanging cloth on chains of bones around a center line."""

    def __init__(s, key, parent, centre, top, hem, r0, r1, count=6, start=0, span=360, joints=2, stiff=30, damp=7, sag=0.1, limit=40, depth=(1, 1), legs=None):
        s.key, s.count, s.joints, s.top, s.hem, s.span, s.start = key, count, joints, top, hem, span, start
        s.centre = A(centre, float)
        s.angles = [start + span * i / (count if span == 360 else count - 1) for i in range(count)]
        s.bones, s.springs = [], []
        for i, a in enumerate(s.angles):
            d = A([math.sin(math.radians(a)), -math.cos(math.radians(a)) * depth[0], 0])
            e = A([math.sin(math.radians(a)), -math.cos(math.radians(a)) * depth[1], 0])
            pts = [A([s.centre[0], s.centre[1], 0]) + (d * r0 * (1 - t) + e * r1 * t) + [0, 0, top + (hem - top) * t] for t in np.linspace(0, 1, joints + 1)]
            chain = []
            for j in range(joints):
                n = f"{key}{i}_{j}"
                s.bones.append((n, chain[-1] if chain else parent, pts[j], pts[j + 1]))
                chain.append(n)
            s.springs.append(dict(bones=chain, stiff=stiff, damp=damp, sag=sag, limit=limit))
            if legs:
                s.springs[-1].update(out=norm(d), legs=[(f"thigh_{x}", f"shin_{x}", f"foot_{x}", legs) for x in "lr"])
        s.parent = parent

    def skin(s, rig, v, hold=0.12):
        """Blends between neighboring chains, and into the parent near the top."""
        w = np.zeros((len(v), len(rig.names)))
        a = np.degrees(np.arctan2(v[:, 0] - s.centre[0], -(v[:, 1] - s.centre[1])))
        step = s.span / (s.count if s.span == 360 else s.count - 1)
        x = (a - s.start) % 360
        if s.span < 360:
            x = np.where(x > s.span + (360 - s.span) / 2, 0, np.minimum(x, s.span))
        x = x / step
        i = np.floor(x).astype(int)
        u = x - i
        u = u * u * (3 - 2 * u)
        t = np.clip((s.top - v[:, 2]) / (s.top - s.hem), 0, 1) * s.joints
        free = ramp(t / s.joints, 0, hold)
        for k, share in ((i, 1 - u), (i + 1, u)):
            k = k % s.count if s.span == 360 else np.clip(k, 0, s.count - 1)
            for j in range(s.joints):
                m = np.clip(1.5 - np.abs(t - j - 0.5) * 1.0, 0, None)
                m = np.where((t < 0.5) & (j == 0), 1, np.where((t > s.joints - 0.5) & (j == s.joints - 1), 1, np.clip(1 - np.abs(t - j - 0.5), 0, 1)))
                for c in range(s.count):
                    hit = k == c
                    w[hit, rig.index[f"{s.key}{c}_{j}"]] += (share * m * free)[hit]
        w[:, rig.index[s.parent]] += 1 - free
        return w


def spot(p, at, size):
    """A soft round mask around a point."""
    return np.exp(-(np.linalg.norm(p - A(at, float), axis=1) / size) ** 2)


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


def topple(stance, hip, back=0.35, side=0.0, roll=0, arms=None, legs=None, early=None):
    """A biped knocked off its feet onto its back. Hip is the height to lose."""
    arms, legs = arms or {}, legs or {}
    loose = lambda w: {"foot_l%": (w, 0, 0), "foot_r%": (w, 0, 0)}
    bent = dict(thigh_l=(-62, 0, -8), shin_l=(74, 0, 0), foot_l=(20, 0, 0), thigh_r=(-34, 0, 6), shin_r=(46, 0, 0), foot_r=(24, 0, 0))
    flat = dict(thigh_l=(-14, 0, -16), shin_l=(30, 0, 0), foot_l=(26, 0, 0), thigh_r=(4, 0, 12), shin_r=(4, 0, 0), foot_r=(30, 0, 0))
    flat.update(legs)
    keys = {
        0.12: dict(move=(0, 0.1, -0.04 * hip), hips=(-12, 0, roll * 0.1), chest=(-18, 0, 8), head=(-22, 6, -10), **loose(1), **(early or {})),
        0.34: dict(move=(side * 0.4, back * 0.5, -0.4 * hip), hips=(-34, 0, roll * 0.4), waist=(10, 0, 0), chest=(12, 0, 4), neck=(14, 0, 0), head=(20, 0, 0), **loose(0.35), **bent),
        0.56: dict(move=(side, back, -1.0 * hip), hips=(-84, 0, roll), waist=(4, 0, 0), chest=(8, 0, 0), neck=(20, 0, 0), head=(16, 0, 0), **loose(0), **bent),
        0.66: dict(move=(side, back, -1.0 * hip), hips=(-90, 0, roll), waist=(-6, 0, 0), chest=(-8, 0, 0), neck=(-14, 0, 0), head=(-14, 0, 0)),
        0.78: dict(move=(side, back, -0.97 * hip), hips=(-86, 0, roll), waist=(2, 0, 0), chest=(3, 0, 0), neck=(4, 0, 0), head=(2, 10, 8)),
        1: dict(move=(side, back, -1.0 * hip), hips=(-89, 0, roll), waist=(-1, 0, 0), chest=(-2, 0, 0), neck=(-4, 0, 6), head=(-6, 16, 22), **loose(0), **flat, **arms),
    }
    return keyed(1, keys, stance, hold=True)


def crumple(stance, k, hip, extra=None, last=None, lean=0):
    """A biped that sinks to its knees and falls on its face. K is its scale and
    lean how far its back already bends forward."""
    loose = lambda w: {"foot_l%": (w, 0, 0), "foot_r%": (w, 0, 0), "grip_r%": (w, 0, 0)}
    kneel = dict(thigh_l=(-58, 0, -8), shin_l=(126, 0, 0), foot_l=(44, 0, 0), thigh_r=(-14, 0, 8), shin_r=(92, 0, 0), foot_r=(44, 0, 0))
    prone = dict(thigh_l=(8 + lean * 1.4, 0, -8), shin_l=(4 - lean, 0, 0), foot_l=(44, 0, 0), thigh_r=(2 + lean * 1.4, 0, 10), shin_r=(12 - lean, 0, 0), foot_r=(50, 0, 0))
    return keyed(1, {
        0.12: dict(move=(0, 0.07 * k, -0.04 * k), hips=(-6, 0, -4), chest=(-20, 0, 6), neck=(-6, 0, 0), head=(-24, 8, 0), arm_l=(-40, -40, 0), fore_l=(-60, 0, 0), **loose(1)),
        0.36: dict(move=(0, 0.07 * k, -0.47 * hip), hips=(12, 0, -8), waist=(12, 0, 0), chest=(20, 0, 0), neck=(16, 0, 0), head=(20, -6, 0), arm_l=(-22, -12, 0), fore_l=(-20, 0, 0), arm_r=(-16, 14, 0), fore_r=(-30, 0, 0), **loose(0), **kneel),
        0.46: dict(move=(0, 0.03 * k, -0.5 * hip), hips=(22, 0, -8), waist=(14, 0, 0), chest=(22, 0, 0), head=(26, -8, 0), **loose(0), **kneel),
        0.68: dict(move=(0.03 * k, -0.07 * k, -0.86 * hip), hips=(84 - lean, 0, -8), waist=(2, 0, 0), chest=(0, 0, 0), neck=(-14, 0, 0), head=(-20, 0, 14), arm_l=(-160, -34, 0), fore_l=(-20, 0, 0), arm_r=(-155, 40, 0), fore_r=(-16, 0, 0), hand_r=(0, 0, -70), **prone),
        0.76: dict(move=(0.03 * k, -0.07 * k, -0.83 * hip), hips=(80 - lean, 0, -8), waist=(6, 0, 0), chest=(5, 0, 0), neck=(-6, 0, 0), head=(-8, 0, 22), **prone),
        1: {**dict(move=(0.03 * k, -0.07 * k, -0.86 * hip), hips=(86 - lean, 0, -8), waist=(1, 0, 0), chest=(1, 0, 0), neck=(-10, 0, 14), head=(-8, 6, 34), arm_l=(-170, -36, 0), fore_l=(-24, 0, 0), arm_r=(-172, 40, 0), fore_r=(-10, 0, 0), hand_r=(0, 0, -84), **loose(0), **prone), **(last or {})},
        **(extra or {}),
    }, stance, hold=True)


# Black glass ---------------------------------------------------------------
def glass(p, seed=0, tone="1d2129", smoke="566172", rim="a9b7c4", ripples=1.0):
    """Obsidian: nearly black, with the shell-shaped ripples of a fresh break and
    thin edges where the light comes through."""
    rng = np.random.default_rng(seed + 1000)
    span = float(np.ptp(p.v, axis=0).max())
    # Measured against the mesh itself, so that flat faces stay clean.
    grid = np.linalg.norm(p.v[p.e[:, 0]] - p.v[p.e[:, 1]], axis=1)
    cell = (np.bincount(p.e[:, 0], grid, len(p.v)) + np.bincount(p.e[:, 1], grid, len(p.v))) / np.maximum(np.bincount(p.e.ravel(), minlength=len(p.v)), 1)
    bend = np.einsum("ij,ij->i", p.v - spread(p.v, p.e, 2), p.n) / np.maximum(cell, 1e-6)
    edge = np.clip(spread(np.clip(bend, 0, 0.3), p.e, 1) / 0.09, 0, 1.5)
    # Every face of the break takes its own tone, as painted facets do.
    face = noise(p.n * 1.7 + rng.uniform(0, 20, 3), 1.0, seed)
    c = p.v.mean(0) + rng.normal(size=3) * span * 0.4
    d = np.linalg.norm(p.v - c, axis=1) / span
    calm = 1 - ramp(edge, 0.1, 0.4)
    wave = np.sin(d * rng.uniform(34, 46)) * np.exp(-d * 2.2) * ramp(noise(p.v, 1.5 / span, seed + 1), -0.15, 0.25)
    p.push(ripples * 0.0011 * span**0.5 * wave * calm)
    p.fill(tone, 0.14, 0, 0.2, 0.0, 5, 0.9)
    p.tint(smoke, ramp(face, -0.15, 0.4) * 0.8)
    p.tint("5e514b", ramp(-face, 0.12, 0.4) * 0.35)
    # Light gathers toward the thin tip of a face.
    p.tint("76859a", ramp(p.v[:, 2] - p.v[:, 2].min(), 0.35 * span, 1.0 * span) * ramp(face, 0.0, 0.4) * 0.45)
    p.tint(rim, ramp(edge, 0.5, 1.2) * 0.65)
    chips = ramp(edge, 0.4, 0.9) * ramp(noise(p.v, 9 / span, seed + 3, 2), 0.05, 0.3)
    p.surf[:, 0] = np.clip(0.13 + 0.09 * ramp(-face, -0.1, 0.3) + 0.3 * chips, 0.05, 1)
    return p


def shard(name, points, bevel=0.004, skin=None, seed=0, cuts=(), paint_=glass, fine=None, **kw):
    low, high = hull(points, cuts, bevel, fine)
    p = Part(name, *high, low=low, skin=skin, sharp=24, reach=max(0.008, bevel * 2.5))
    return paint_(p, seed, **kw)


def crystal(base, tip, r, n=6, seed=0, start=0.75, skin=None, flat=1.0, face=None, bevel=None, **kw):
    """A broken column that ends in a slanted point."""
    rng = np.random.default_rng(seed)
    base, tip = A(base, float), A(tip, float)
    m = frame(base, tip, (0, -1, 0.2) if face is None else face)
    l = np.linalg.norm(tip - base)
    pts = []
    for i in range(n):
        a = (i + rng.uniform(-0.2, 0.2)) * 2 * math.pi / n
        q = m[:, 1] * math.cos(a) * flat + m[:, 2] * math.sin(a)
        k = r * rng.uniform(0.85, 1.1)
        pts.append(base + q * k * 0.86)
        pts.append(base + m[:, 0] * l * np.clip(start + rng.uniform(-0.16, 0.12), 0.1, 0.96) + q * k)
    pts.append(tip)
    return shard("crystal", pts, bevel or r * 0.07, skin, seed, **kw)


def scale_plate(at, out, way, length, width, thick, seed=0, skin=None, lift=0.0, blunt=0.0, **kw):
    """An overlapping plate shaped like a kite. Out leaves the body, way points to
    the tip. Lift raises the tip, blunt squares it off."""
    rng = np.random.default_rng(seed)
    out = norm(out)
    way = norm(A(way, float) - out * np.dot(out, way))
    side = np.cross(out, way)
    f = lambda u, w, h: A(at) + way * u * length + side * w * width * 0.5 + out * (h * thick + lift * max(u, 0) ** 1.5 * length)
    j = lambda x=0.08: rng.uniform(-x, x)
    pts = [f(-0.12, 0.45, 0.1), f(-0.12, -0.45, 0.1), f(0.35 + j(), 1 + j(), 0.05), f(0.35 + j(), -1 + j(), 0.05), f(0.05, 0.12 + j(), 0.9), f(0.5 + j(), 0.1 + j(), 1.0), f(0.3, 0.5, 0.72 + j()), f(0.3, -0.5, 0.72 + j())]
    if blunt:
        pts += [f(1.0, blunt, 0.15), f(0.93 + j(), -blunt, 0.15), f(0.88, 0, 0.6)]
    else:
        pts += [f(1.0, j(), 0.1)]
    pts += [q - out * thick * 0.55 for q in pts[:4]] + [pts[8] - out * thick * 0.2]
    return shard("plate", pts, thick * 0.12, skin, seed, **kw)


def chunk(at, size, rot=(0, 0, 0), seed=0, count=13, skin=None, bevel=None, **kw):
    """A rough many-sided lump."""
    rng = np.random.default_rng(seed)
    d = norm(rng.normal(size=(count, 3)))
    i = np.arange(count) + 0.5
    phi = np.arccos(1 - 2 * i / count)
    even = np.stack([np.cos(i * 2.39996) * np.sin(phi), np.sin(i * 2.39996) * np.sin(phi), np.cos(phi)], -1)
    pts = norm(even + 0.32 * d) * A(size, float) * rng.uniform(0.92, 1.12, (count, 1))
    return shard("chunk", A(at) + pts @ turn(*rot).T, bevel or min(size) * 0.05, skin, seed, **kw)


def veins(p, seed=0, scale=7, width=0.03, amount=None, color="cfe2ff", tint="e8f2ff"):
    """Thin branching light, as if a bolt had frozen inside."""
    q = p.v + noise(p.v, scale * 1.6, seed, 2)[:, None] * 0.5 / scale
    n1, n2 = noise(q, scale, seed + 1), noise(q, scale, seed + 7)
    line = ramp(-np.abs(n1), -width, -width * 0.25) * ramp(n2, -0.1, 0.25)
    line = line * (1 if amount is None else amount)
    return p.tint(tint, line).shine(color, line)


# Pictures and files --------------------------------------------------------
def stage(size):
    scene = bpy.context.scene
    for label, power, color, at in (
        ("Key", 5.0, (1, 0.88, 0.74), (-1.2, -1.4, 1.5)),
        ("Rim", 3.2, (0.62, 0.76, 1), (1.3, 1.3, 1.0)),
        ("Fill", 1.4, (0.8, 0.85, 1), (1.5, -1.2, 0.3)),
    ):
        lamp = bpy.data.objects.new(label, bpy.data.lights.new(label, "SUN"))
        lamp.data.energy, lamp.data.color, lamp.data.angle = power, color, 0.15
        lamp.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.2, 0.21, 1)
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    scene.camera = cam
    floor = to_object("Floor", [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)])
    ground = bpy.data.materials.new("Floor")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.085, 0.08, 1)
    ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    paint.paint(floor, ground)
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "JPEG"
    return cam


def look(cam, at, angle, distance, lift, path):
    a = math.radians(angle)
    at = Vector(at)
    cam.location = at + Vector((math.sin(a) * distance, -math.cos(a) * distance, lift))
    cam.rotation_euler = (at - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def montage(files, columns, path):
    """Pastes pictures of one size into a sheet."""
    tiles = []
    for f in files:
        image = bpy.data.images.load(f)
        w, h = image.size
        a = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(a)
        tiles.append(a.reshape(h, w, 4)[::-1])
        bpy.data.images.remove(image)
        os.remove(f)
    while len(tiles) % columns:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i : i + columns]) for i in range(0, len(tiles), columns)])[::-1]
    image = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    image.pixels.foreach_set(sheet.astype(np.float32).ravel())
    image.filepath_raw = path
    image.file_format = "JPEG"
    image.save()


SHOTS = dict(
    idle=(0, 1.5),
    attack=(0.2, 0.35, 0.45, 0.65),
    special=(0.3, 0.5, 0.7, 0.9),
    hurt=(0.1, 0.2),
    dodge=(0.15, 0.25),
    fall=(0.3, 0.5, 0.7, 1.0),
)


def pictures(name, rig, height, width=None, closeups=()):
    """Turnaround, close-ups and the key frames of every clip."""
    what = os.environ.get("LOOKS", "turn close clips").split()
    size = 640
    cam = stage(size)
    out = lambda i: os.path.join(paint.OUT, f"tmp_{name}_{i}.jpg")
    reach = max(height, width or 0) * 1.12
    far = reach / 2 / math.tan(cam.data.angle / 2)
    scene = bpy.context.scene
    tracks = {t.name.split("|")[1]: t for t in rig.obj.animation_data.nla_tracks} if rig.obj.animation_data else {}

    def at(clip, t):
        for k, tr in tracks.items():
            tr.mute = k != clip
        scene.frame_set(int(round(t * FPS)))

    if "turn" in what:
        at("idle", 0)
        files = []
        for i, a in enumerate((0, 40, 90, 180)):
            look(cam, (0, 0, height * 0.5), a, far, far * 0.12, out(i))
            files.append(out(i))
        montage(files, 4, os.path.join(paint.OUT, name + "_turn.jpg"))
    if "close" in what and closeups:
        at("idle", 0)
        files = []
        scene.render.resolution_x = scene.render.resolution_y = 900
        for i, (p, a, d) in enumerate(closeups):
            look(cam, p, a, d, d * 0.12, out(i))
            files.append(out(i))
        montage(files, len(files) if len(files) < 4 else 3, os.path.join(paint.OUT, name + "_close.jpg"))
    if "clips" in what:
        scene.render.resolution_x = scene.render.resolution_y = 420
        scene.cycles.samples = 16
        files = []
        for clip, times in SHOTS.items():
            for t in times:
                at(clip, t)
                look(cam, (0, 0, height * 0.46), 62, far * 1.25, far * 0.2, out(len(files)))
                files.append(out(len(files)))
        montage(files, 6, os.path.join(paint.OUT, name + "_clips.jpg"))
    for t in tracks.values():
        t.mute = True
    scene.frame_set(0)


def save(name, rig, body):
    """Keeps a finished monster so the others need not be built again."""
    keepers = {rig.obj, body} | {t.strips[0].action for t in rig.obj.animation_data.nla_tracks}
    bpy.data.libraries.write(os.path.join(paint.OUT, name + ".blend"), keepers, fake_user=True)


def lighten(path):
    """Drops animation channels that only repeat the resting pose."""
    import json, struct

    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    doc, blob = json.loads(data[20 : 20 + n]), data[20 + n + 8 :]
    size = dict(SCALAR=1, VEC3=3, VEC4=4)
    default = dict(translation=(0, 0, 0), rotation=(0, 0, 0, 1), scale=(1, 1, 1))

    def read(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        at = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        k = size[a["type"]]
        return np.frombuffer(blob, np.float32, a["count"] * k, at).reshape(-1, k)

    for anim in doc["animations"]:
        kept, samplers = [], []
        for c in anim["channels"]:
            way = c["target"]["path"]
            rest = A(doc["nodes"][c["target"]["node"]].get(way, default[way]))
            value = read(anim["samplers"][c["sampler"]]["output"])
            off = np.abs(value - rest).max()
            if way == "rotation":
                off = min(off, np.abs(value + rest).max())
            if off > 2e-4:
                samplers.append(anim["samplers"][c["sampler"]])
                kept.append({**c, "sampler": len(samplers) - 1})
        anim["channels"], anim["samplers"] = kept, samplers
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    rest_ = data[20 + n :]
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest_)) + struct.pack("<I4s", len(text), b"JSON") + text + rest_)


def complete(name, rig, parts, clips, height, size=1024, width=None, closeups=(), lift=True):
    body = finish(name, parts, rig, size)
    animate(rig, clips, parts)
    save(name, rig, body)
    pictures(name, rig, height, width, closeups)


def build(dungeon, makers):
    """Builds every monster, or the ones listed in FOE, and writes the game file."""
    only = [int(x) for x in os.environ.get("FOE", "").split()]
    for kind, make in makers.items():
        if only and kind not in only:
            continue
        paint.reset()
        bpy.context.scene.render.fps = FPS
        _library.clear()
        if os.environ.get("PROFILE"):
            import cProfile, pstats

            run = cProfile.Profile()
            run.runcall(make, f"foe{kind}")
            pstats.Stats(run).sort_stats("tottime").print_stats(22)
        else:
            make(f"foe{kind}")
    paint.reset()
    bpy.context.scene.render.fps = FPS
    chosen = []
    for kind in makers:
        path = os.path.join(paint.OUT, f"foe{kind}.blend")
        if not os.path.exists(path):
            continue
        with bpy.data.libraries.load(path) as (found, wanted):
            wanted.objects = found.objects
        for o in wanted.objects:
            bpy.context.scene.collection.objects.link(o)
            chosen.append(o)
            if o.type == "ARMATURE":
                for t in o.animation_data.nla_tracks:
                    t.mute = False
    paint.select(chosen)
    path = os.path.join(paint.OUT, "creatures", f"{dungeon}.glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_influence_nb=4,
        export_def_bones=False,
        export_image_format="AUTO",
        export_yup=True,
    )
    lighten(path)
    print("published", path, os.path.getsize(path))
