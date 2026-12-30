"""Masonry, rock, roots and baked light for the dungeon areas 3 to 5.

Everything here takes game coordinates: x to the right, y up and z toward the camera.
A mesh carries three things for the shader in areas/place.js:
  Light   indirect light on every vertex, stored as the square root of half the light
  _mix    a tone for each stone, how worn an edge is, and the share of the second layer
  UVMap   a tiling texture, about one repeat for each stone
"""

import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Matrix, Vector, noise
from paint import OUT, Nodes, rgb, select, source

rng = random.Random(7)


def seed(n):
    global rng
    rng = random.Random(n)
    return rng


def vec(*v):
    return np.array(v, dtype=float)


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / (np.linalg.norm(v) or 1)


def fbm(p, scale=1.0, octaves=4):
    return noise.fractal(Vector(p) * scale, 1.0, 2.0, octaves)


# Textures. CC0 photographs are smoothed into flat brush strokes with crisp borders,
# then moved to the palette of the area.
def _load(path):
    image = bpy.data.images.load(path)
    w, h = image.size
    a = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(a)
    bpy.data.images.remove(image)
    return a.reshape(h, w, 4)[..., :3]


def _shrink(a, size):
    k = a.shape[0] // size
    return a.reshape(size, k, size, k, -1).mean(axis=(1, 3)) if k > 1 else a


def _box(a, r):
    """Mean over a wrapped square whose corner sits at each pixel."""
    n = r + 1
    b = np.concatenate([a, a[:n]], 0)
    c = np.cumsum(np.concatenate([np.zeros_like(b[:1]), b], 0), 0, dtype=np.float64)
    b = ((c[n:] - c[:-n]) / n)[: a.shape[0]]
    b = np.concatenate([b, b[:, :n]], 1)
    c = np.cumsum(np.concatenate([np.zeros_like(b[:, :1]), b], 1), 1, dtype=np.float64)
    return ((c[:, n:] - c[:, :-n]) / n)[:, : a.shape[1]]


def brush(a, r):
    """Kuwahara filter: every pixel takes the calmest of the four squares around it."""
    lum = a.mean(2, keepdims=True)
    mean, lm, sq = _box(a, r), _box(lum, r), _box(lum * lum, r)
    var = sq - lm * lm
    best, low = None, None
    for dy in (0, r):
        for dx in (0, r):
            m, v = np.roll(mean, (dy, dx), (0, 1)), np.roll(var, (dy, dx), (0, 1))
            if best is None:
                best, low = m.copy(), v.copy()
            else:
                pick = v < low
                best = np.where(pick, m, best)
                low = np.where(pick, v, low)
    return best


def _keep(name, a, space):
    h, w = a.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.colorspace_settings.name = space
    image.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    image.pack()
    return image


def tile(name, texture, mean, contrast=1.0, saturation=1.0, strokes=5, size=1024, relief=1.0, cavity=0.5):
    """A material from a CC0 texture. Mean is the hex color it averages to."""
    at = source("textures/" + texture)
    color = _load(at + "_color.jpg")
    color = _shrink(brush(color, strokes) * 0.72 + color * 0.28, size)
    height = _load(at + "_height.jpg").mean(2, keepdims=True)
    height = _shrink(height, size) if height.shape[0] >= size else np.kron(height, np.ones((size // height.shape[0],) * 2 + (1,)))
    height = (height - height.mean()) / (height.std() + 1e-5)
    grey = color.mean(2, keepdims=True)
    color = grey + (color - grey) * saturation
    want = np.array([int(mean[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    average = color.mean((0, 1))
    # Hollows turn darker and cooler, ridges lighter and warmer, as a painter would.
    color = want + (color - average) * contrast
    lift = np.clip(height, -2, 2) * cavity * 0.09
    color = color * (1 + lift * np.array([1.12, 1.0, 0.86]) * 2)
    normal = _shrink(_load(at + "_normal.jpg"), size) * 2 - 1
    normal[..., :2] *= relief
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.85
    link = mat.node_tree.links.new
    node = n.add("TexImage")
    node.image = _keep(name + "_color", np.clip(color, 0, 1), "sRGB")
    link(node.outputs[0], shader.inputs["Base Color"])
    node = n.add("TexImage")
    node.image = _keep(name + "_normal", normal * 0.5 + 0.5, "Non-Color")
    link(n.add("NormalMap", Color=node.outputs[0]).outputs[0], shader.inputs["Normal"])
    mat["mean"] = mean
    return mat


def swatch(mats):
    """A speck of every material that only serves as a second layer, so that the
    file keeps its textures."""
    out = []
    for m in mats:
        p = Pile("swatch_" + m.name, m)
        p.prism([(0, 0), (0.01, 0), (0.01, 0.01), (0, 0.01)], (0, -60, 0), (1, 0, 0), (0, 0, -1), 0.01)
        out.append(p)
    return out


class Pile:
    """Collects many small pieces into one mesh with one material."""

    def __init__(self, name, mat):
        self.name, self.mat = name, mat
        self.v, self.f, self.uv, self.mix, self.count = [], [], [], [], 0

    def add(self, v, f, uv, mix):
        v = np.asarray(v, dtype=float)
        self.v.append(v)
        self.uv.append(np.asarray(uv, dtype=float))
        self.mix.append(np.asarray(mix, dtype=float))
        self.f += [tuple(i + self.count for i in face) for face in f]
        self.count += len(v)

    def prism(self, poly, at, ux, uy, depth, chamfer=0.02, tone=None, mask=0.0, size=1.0, dome=0.0, wear=1.0, tilt=0.0):
        """A block with a worn front: the outline lies in the plane of ux and uy, runs
        counterclockwise and faces the viewer. The hidden back stays open."""
        at, ux, uy = vec(*at), unit(ux), unit(uy)
        n = np.cross(ux, uy)
        if tilt:
            n = unit(n + ux * rng.gauss(0, tilt) + uy * rng.gauss(0, tilt))
            ux = unit(ux - n * ux.dot(n))
            uy = np.cross(n, ux)
        p = np.asarray(poly, dtype=float)
        k = len(p)
        mid = p.mean(0)
        away = p - mid
        far = np.linalg.norm(away, axis=1, keepdims=True)
        cut = np.array([[chamfer * rng.uniform(0.6, 1.9)] for _ in range(k)])
        inner = p - away / far * np.minimum(cut * 1.35, far * 0.4)
        tone = rng.random() if tone is None else tone
        off = vec(rng.random(), rng.random())
        turn = rng.choice([0, 1])
        place = lambda q, h: at + q[:, :1] * ux + q[:, 1:2] * uy + np.asarray(h).reshape(-1, 1) * n
        flat = lambda q: ((q[:, ::-1] if turn else q) / size) + off
        low = -cut[:, 0] * 0.9
        ring = np.arange(k)
        nxt = (ring + 1) % k
        m = lambda c, e: np.tile([[tone, e, mask]], (c, 1))
        # Front, as a fan so that the middle can bulge.
        self.add(np.vstack([place(inner, np.zeros(k)), place(mid[None], [dome])]), [(i, j, k) for i, j in zip(ring, nxt)], np.vstack([flat(inner), flat(mid[None])]), np.vstack([m(k, 0.22 * wear), m(1, 0)]))
        # Worn rim.
        self.add(np.vstack([place(inner, np.zeros(k)), place(p, low)]), [(k + i, k + j, j, i) for i, j in zip(ring, nxt)], np.vstack([flat(inner), flat(p)]), np.vstack([m(k, wear), m(k, 0.75 * wear)]))
        # Sides. Each has its own corners, so the light can break there.
        for i, j in zip(ring, nxt):
            q = np.array([p[i], p[j], p[j], p[i]])
            h = [low[i], low[j], -depth, -depth]
            side = np.linalg.norm(p[j] - p[i])
            uv = np.array([[0, 0], [side, 0], [side, depth], [0, depth]]) / size + off
            self.add(place(q, h), [(3, 2, 1, 0)], uv, [[tone, 0.3 * wear, mask]] * 2 + [[tone, 0, mask]] * 2)

    def tube(self, points, radii, sides=8, size=1.0, tone=None, lump=0.12, mask=0.0, cap=True, squash=None):
        """A root or branch along the points, with bark running along it."""
        pts, rad = np.asarray(points, dtype=float), np.asarray(radii, dtype=float)
        tone = rng.random() if tone is None else tone
        tangents = np.gradient(pts, axis=0)
        tangents /= np.linalg.norm(tangents, axis=1, keepdims=True) + 1e-9
        side = unit(np.cross(tangents[0], (0.3, 1, 0.2)))
        v, uv, mix, along = [], [], [], 0.0
        around = max(1, round(2 * math.pi * rad.mean() / size * 1.6))
        off = rng.random()
        for i, (p, t, r) in enumerate(zip(pts, tangents, rad)):
            side = unit(side - t * side.dot(t))
            up = np.cross(t, side)
            if i:
                along += np.linalg.norm(p - pts[i - 1])
            for j in range(sides + 1):
                a = 2 * math.pi * (j % sides) / sides
                d = side * math.cos(a) + up * math.sin(a)
                bump = 1 + lump * noise.noise(Vector((p + d * r) * 5.1)) * 1.6
                v.append(p + d * r * bump)
                uv.append((j / sides * around + off, along / size + off))
                mix.append((tone, max(0, (bump - 1) * 4), mask))
        f = []
        for i in range(len(pts) - 1):
            for j in range(sides):
                a, b = i * (sides + 1) + j, (i + 1) * (sides + 1) + j
                f.append((a, a + 1, b + 1, b))
        n = len(v)
        if cap:
            v += [pts[-1] + tangents[-1] * rad[-1] * 0.7]
            uv.append((0.5, along / size))
            mix.append((tone, 0.6, mask))
            last = (len(pts) - 1) * (sides + 1)
            f += [(last + j, last + j + 1, n) for j in range(sides)]
        self.add(v, f, uv, mix)

    def grid(self, xs, zs, height, size=2.0, mask=None):
        """Open ground. Height and mask are functions of x and z."""
        v = [(x, height(x, z), z) for z in zs for x in xs]
        uv = [(x / size, -z / size) for z in zs for x in xs]
        mix = [(0.5, 0, mask(x, z) if mask else 0) for z in zs for x in xs]
        w = len(xs)
        f = [(j * w + i, (j + 1) * w + i, (j + 1) * w + i + 1, j * w + i + 1) for j in range(len(zs) - 1) for i in range(w - 1)]
        self.add(v, f, uv, mix)

    def solid(self, v, f, size=1.0, tone=None, mask=0.0, sharp=38, wear=1.0):
        """Any closed shape: finds its worn edges, splits it where it is sharp and
        lays the texture on from the nearest side."""
        tone = rng.random() if tone is None else tone
        v = np.asarray(v, dtype=float)
        # Seen from inside, a shape has negative volume. Turn it the right way out.
        mid = v.mean(0)
        volume = sum(np.dot(v[x[0]] - mid, np.cross(v[x[i]] - mid, v[x[i + 1]] - mid)) for x in f for i in range(1, len(x) - 1))
        if volume < 0:
            f = [tuple(x)[::-1] for x in f]
        me = bpy.data.meshes.new("solid")
        me.from_pydata([tuple(p) for p in v], [], [tuple(x) for x in f])
        normals = np.array([tuple(p.normal) for p in me.polygons])
        spots = np.array([tuple(p.normal) for p in me.vertices])
        edge, seen = np.zeros(len(v)), np.zeros(len(v))
        for e in me.edges:
            a, b = e.vertices
            d = v[b] - v[a]
            length = np.linalg.norm(d) + 1e-9
            bend = (spots[b] - spots[a]).dot(d / length)
            edge[[a, b]] += max(-0.2, bend)
            seen[[a, b]] += 1
        edge = np.clip(edge / np.maximum(seen, 1) * 2.2 - 0.25, 0, 1) * wear
        around = [[] for _ in v]
        for i, p in enumerate(me.polygons):
            for q in p.vertices:
                around[q].append(i)
        limit = math.cos(math.radians(sharp))
        off = vec(rng.random(), rng.random())
        index, out, uv, mix, faces = {}, [], [], [], []
        for i, p in enumerate(me.polygons):
            n = normals[i]
            axis = int(np.argmax(np.abs(n)))
            s = 1 if n[axis] >= 0 else -1
            face = []
            for q in p.vertices:
                smooth = tuple(sorted(k for k in around[q] if normals[k].dot(n) > limit))
                key = (q, axis, smooth)
                if key not in index:
                    index[key] = len(out)
                    out.append(v[q])
                    x, y, z = v[q] / size
                    uv.append([(-z * s, y), (x, -z * s), (x * s, y)][axis] + off)
                    m = mask(v[q], n) if callable(mask) else mask
                    mix.append((tone, edge[q], m))
                face.append(index[key])
            faces.append(face)
        bpy.data.meshes.remove(me)
        self.add(out, faces, uv, mix)

    def build(self):
        me = bpy.data.meshes.new(self.name)
        v = np.vstack(self.v)
        me.from_pydata([(x, -z, y) for x, y, z in v], [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        # Round numbers compress far better, and nobody sees half a millimeter.
        uv = np.round(np.vstack(self.uv) * 1024) / 1024
        loops = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", loops)
        layer.data.foreach_set("uv", uv[loops].astype(np.float32).ravel())
        mix = me.attributes.new("_mix", "FLOAT_VECTOR", "POINT")
        mix.data.foreach_set("vector", (np.round(np.clip(np.vstack(self.mix), 0, 1) * 32) / 32).astype(np.float32).ravel())
        me.shade_smooth()
        me.materials.append(self.mat)
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(obj)
        me.update()
        return obj


# Shapes to pass to Pile.solid.
def boulder(at, size, cuts=9, detail=3, rough=0.06, flat=1.0, turn=None):
    """A stone broken along planes, then weathered."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    v = np.array([tuple(p.co) for p in bm.verts])
    f = [[q.index for q in p.verts] for p in bm.faces]
    bm.free()
    for _ in range(cuts):
        d = unit([rng.gauss(0, 1) for _ in range(3)])
        r = rng.uniform(0.5, 0.86)
        over = np.maximum(0, v @ d - r)
        v -= over[:, None] * d * 0.94
    shift = [rng.uniform(-50, 50) for _ in range(3)]
    v *= 1 + np.array([[fbm(p * 1.0 + shift, 1.9) * rough * 2.2] for p in v])
    s = np.broadcast_to(np.asarray(size, dtype=float), (3,))
    v = v * s * vec(1, flat, 1)
    a = rng.uniform(0, 6.3) if turn is None else turn
    c, q = math.cos(a), math.sin(a)
    v = v @ np.array([[c, 0, -q], [0, 1, 0], [q, 0, c]])
    return v + vec(*at), f


def beam(a, b, w, h, up=(0, 1, 0), rings=6, chew=0.1, taper=1.0, sides=3):
    """A squared timber from a to b with uneven, eaten edges."""
    a, b = vec(*a), vec(*b)
    t = unit(b - a)
    x = unit(np.cross(up, t))
    y = np.cross(t, x)
    shape = []
    for i in range(4 * sides):
        s, k = divmod(i, sides)
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        q = k / sides
        p = np.array(c[s]) * (1 - q) + np.array(c[s + 1]) * q
        if k == 0:
            p = p * 0.9
        shape.append(p)
    n = len(shape)
    v = []
    for i in range(rings + 1):
        q = i / rings
        k = 1 + (taper - 1) * q
        for p in shape:
            s = a + (b - a) * q + x * p[0] * w / 2 * k + y * p[1] * h / 2 * k
            j = vec(*noise.noise_vector(Vector(s * 3.3))) * chew * min(w, h)
            if i in (0, rings):
                j = j * 1.5 + t * rng.uniform(-1, 1) * chew * 0.8
            v.append(s + j)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rings) for j in range(n)]
    v += [np.mean(v[:n], 0), np.mean(v[rings * n : (rings + 1) * n], 0)]
    e = len(v)
    f += [((j + 1) % n, j, e - 2) for j in range(n)] + [(rings * n + j, rings * n + (j + 1) % n, e - 1) for j in range(n)]
    return v, f


def lathe(at, profile, sides=16, shape=None, turn=0.0):
    """Turned stone. Profile is a list of (radius, height). Shape changes the radius
    by angle."""
    v = []
    for r, h in profile:
        for j in range(sides):
            a = 2 * math.pi * j / sides + turn
            k = shape(a, h) if shape else 1
            v.append((at[0] + math.cos(a) * r * k, at[1] + h, at[2] - math.sin(a) * r * k))
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(profile) - 1) for j in range(sides)]
    v.append((at[0], at[1] + profile[-1][1], at[2]))
    top = (len(profile) - 1) * sides
    f += [(top + j, top + (j + 1) % sides, len(v) - 1) for j in range(sides)]
    return np.array(v), f


def extrude(poly, at, ux, uy, depth, chamfer=0.03):
    """A closed block from an outline, reaching back from the plane of ux and uy."""
    ux, uy, at = unit(ux), unit(uy), vec(*at)
    n = np.cross(ux, uy)
    p = np.asarray(poly, dtype=float)
    mid = p.mean(0)
    far = np.linalg.norm(p - mid, axis=1, keepdims=True)
    small = p - (p - mid) / far * chamfer * np.array([[rng.uniform(0.6, 1.8)] for _ in p])
    v, k = [], len(p)
    for q, h in ((small, 0), (p, -chamfer), (p, chamfer - depth), (small, -depth)):
        v += [at + a * ux + b * uy + h * n for a, b in q]
    f = [tuple(range(k)), tuple(range(4 * k - 1, 3 * k - 1, -1))]
    f += [(r * k + i, (r + 1) * k + i, (r + 1) * k + (i + 1) % k, r * k + (i + 1) % k) for r in range(3) for i in range(k)]
    return v, f


# Supplies for the camps.
def sack(pile, at, tall, lean=0.0, **k):
    x, y, z = at
    v, f = lathe((0, 0, 0), [(0.02, 0), (0.42, 0.02), (0.52, 0.2), (0.5, 0.45), (0.36, 0.7), (0.13, 0.83), (0.1, 0.88), (0.17, 0.98), (0.2, 1.03)], 16, lambda a, h: 1 + 0.07 * math.sin(a * 3 + h * 4) + 0.05 * math.sin(a * 8 + 1) * h)
    v = v * tall
    v[:, 0] += v[:, 1] * lean
    pile.solid(v + vec(x, y, z), f, sharp=70, wear=0.4, **k)


def bedroll(pile, a, b, r, **k):
    a, b = vec(*a), vec(*b)
    t = unit(b - a)
    x = unit(np.cross((0, 1, 0), t))
    y = np.cross(t, x)
    ring = [r * (1 + 0.05 * math.sin(3 * q)) for q in range(16)]
    n = 16
    v = [a + (b - a) * u + (x * math.cos(2 * math.pi * j / n) + y * math.sin(2 * math.pi * j / n) * 0.9) * ring[j] * s for u, s in ((0.03, 0.35), (-0.01, 0.4), (-0.02, 0.62), (0.02, 0.66), (0, 1), (0.2, 1.04), (0.27, 0.9), (0.34, 1.04), (0.66, 1.04), (0.73, 0.9), (0.8, 1.04), (1, 1), (0.98, 0.66), (1.02, 0.62)) for j in range(n)]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(13) for j in range(n)]
    f += [tuple(range(n))[::-1], tuple(range(13 * n, 14 * n))]
    pile.solid(v, f, sharp=50, wear=0.5, **k)


def crate(pile, at, w, h, d, turn=0.0, lid=True, **k):
    """Planks on a frame, with gaps between them."""
    c, s = math.cos(turn), math.sin(turn)
    put = lambda x, y, z: (at[0] + x * c + z * s, at[1] + y, at[2] - x * s + z * c)
    out = lambda x, z: (x * c + z * s, 0, -x * s + z * c)
    rows = 3
    for i in range(rows):
        y, q = h * (i + 0.5) / rows, h / rows * 0.93
        for z in (-1, 1):
            pile.solid(*beam(put(-w / 2, y, z * d / 2), put(w / 2, y, z * d / 2), 0.03, q, rings=2, chew=0.12, sides=1), **k)
        for x in (-1, 1):
            pile.solid(*beam(put(x * w / 2, y, -d / 2), put(x * w / 2, y, d / 2), 0.03, q, rings=2, chew=0.12, sides=1), **k)
    for x in (-1, 1):
        for z in (-1, 1):
            pile.solid(*beam(put(x * (w / 2 - 0.03), 0, z * (d / 2 + 0.02)), put(x * (w / 2 - 0.03), h * 1.02, z * (d / 2 + 0.02)), 0.075, 0.035, up=out(0, 1), rings=2, chew=0.1, sides=1), **k)
    if lid:
        for i in range(3):
            z = d * ((i + 0.5) / 3 - 0.5)
            pile.solid(*beam(put(-w * 0.53, h + 0.015, z), put(w * 0.53, h + 0.015, z), d / 3 * 0.94, 0.03, rings=2, chew=0.12, sides=1), **k)


def kettle(pile, at, r, **k):
    """An iron pot hanging from three poles."""
    x, y, z = at
    pile.solid(*lathe((x, y, z), [(r * 0.3, 0), (r * 0.8, r * 0.18), (r, r * 0.65), (r * 0.93, r * 1.15), (r * 0.8, r * 1.35), (r * 0.98, r * 1.5), (r * 0.9, r * 1.52), (r * 0.74, r * 1.38), (r * 0.7, r * 1.2)], 18), sharp=40, **k)


def spline(points, step=0.14):
    """An even walk along a smooth curve through the points."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1 : i + 3]
        n = max(2, int(np.linalg.norm(c - b) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    out.append(p[-2])
    return np.array(out)


def crack(poly, times=1):
    """Splits an outline along random lines. Returns the pieces."""
    pieces = [np.asarray(poly, dtype=float)]
    for _ in range(times):
        pieces.sort(key=lambda q: -np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
        p = pieces.pop(0)
        a = rng.uniform(0, math.pi)
        d = vec(math.cos(a), math.sin(a))
        c = p.mean(0) + vec(rng.gauss(0, 0.1), rng.gauss(0, 0.1))
        s = (p - c) @ d
        halves = ([], [])
        for i in range(len(p)):
            j = (i + 1) % len(p)
            for k, sign in ((0, 1), (1, -1)):
                if s[i] * sign > 0:
                    halves[k].append(p[i])
                if s[i] * s[j] < 0:
                    halves[k].append(p[i] + (p[j] - p[i]) * s[i] / (s[i] - s[j]))
        for h, sign in zip(halves, (1, -1)):
            if len(h) > 2:
                pieces.append(np.array(h) + d * sign * 0.008)
    return pieces


def chip(poly, chance=0.3, size=0.08):
    """Knocks off some corners."""
    out = []
    k = len(poly)
    for i, p in enumerate(poly):
        p = np.asarray(p, dtype=float)
        if rng.random() > chance:
            out.append(p)
            continue
        for q in (poly[i - 1], poly[(i + 1) % k]):
            d = np.asarray(q, dtype=float) - p
            length = np.linalg.norm(d) + 1e-9
            out.append(p + d / length * min(length * 0.4, size * rng.uniform(0.5, 1.6)))
    return np.array(out)


def courses(width, height, course=(0.3, 0.42), stone=(0.45, 0.95), gap=0.012):
    """Rows of stones in a wall. Yields outlines in wall coordinates."""
    y = 0.0
    while y < height - 0.05:
        h = min(rng.uniform(*course), height - y)
        x = -rng.uniform(0, stone[0])
        while x < width:
            w = rng.uniform(*stone)
            a, b = max(0, x), min(width, x + w)
            if b - a > 0.08:
                j = lambda: rng.uniform(-0.007, 0.007)
                yield np.array([(a + gap + j(), y + gap + j()), (b - gap + j(), y + gap + j()), (b - gap + j(), y + h - gap + j()), (a + gap + j(), y + h - gap + j())])
            x += w
        y += h


# Light. The bake holds what reaches a surface from the sky and from sunlight that
# bounced at least once. The game adds the sun itself, so shadows still move.
def daylight(objs, sky, sun, lamps=(), samples=192, strength=1.0):
    """Sky is a function from a Nodes and a direction socket to a color. Sun is
    (direction toward it, color, power). Lamps are (x, y, z, color, power, radius)."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    n = Nodes(world.node_tree)
    back = world.node_tree.nodes["Background"]
    way = n.add("TexCoord").outputs["Generated"]
    world.node_tree.links.new(sky(n, n.add("SeparateXYZ", Vector=way).outputs), back.inputs[0])
    light = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    (x, y, z), color, power = sun
    light.rotation_euler = (-Vector((x, -z, y))).to_track_quat("-Z", "Y").to_euler()
    light.data.color, light.data.energy, light.data.angle = rgb(color)[:3], power, 0.03
    scene.collection.objects.link(light)
    extra = []
    for x, y, z, color, power, radius in lamps:
        o = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
        o.location = (x, -z, y)
        o.data.color, o.data.energy, o.data.shadow_soft_size = rgb(color)[:3], power, radius
        scene.collection.objects.link(o)
        extra.append(o)
    # Plain colors of the right tone are enough for bounced light.
    shown = {}
    for o in objs:
        mat = o.data.materials[0]
        if mat.name not in shown:
            m = shown[mat.name] = bpy.data.materials.new("bounce " + mat.name)
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgb(mat.get("mean", "808080"))
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        o.data.materials[0] = shown[mat.name]
        o["mat"] = mat.name
        c = o.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
        o.data.color_attributes.active_color = c
        o.data.color_attributes.render_color_index = 0
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 5
    scene.render.bake.target = "VERTEX_COLORS"
    total = {}
    for passes, sunny in (({"DIRECT", "INDIRECT"}, False), ({"INDIRECT"}, True)):
        light.hide_render = not sunny
        back.inputs[1].default_value = 0 if sunny else strength
        for o in extra:
            o.hide_render = sunny
        select(objs)
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, target="VERTEX_COLORS")
        for o in objs:
            c = o.data.color_attributes["Light"].data
            a = np.empty(len(c) * 4, dtype=np.float32)
            c.foreach_get("color", a)
            total[o.name] = total.get(o.name, 0) + a.reshape(-1, 4)
    for o in objs:
        a = smooth(o, total[o.name][:, :3])
        print("light", o.name, len(a), a.mean(0).round(3), np.percentile(a, 95).round(3))
        a = np.sqrt(np.clip(a, 0, 2) / 2)
        o.data.color_attributes["Light"].data.foreach_set("color", np.concatenate([a, np.ones((len(a), 1))], 1).astype(np.float32).ravel())
        o.data.materials[0] = bpy.data.materials[o["mat"]]
    for o in [light, *extra]:
        bpy.data.objects.remove(o)


def smooth(o, a):
    """Evens out the noise of the bake between neighbors."""
    e = np.empty(len(o.data.edges) * 2, dtype=np.int32)
    o.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    for _ in range(2):
        total, count = a.copy(), np.ones((len(a), 1))
        for i, j in ((0, 1), (1, 0)):
            np.add.at(total, e[:, i], a[e[:, j]] * 0.5)
            np.add.at(count, e[:, i], 0.5)
        a = total / count
    return a


def spots(name, places, bright):
    """Where the game puts copies of a small mesh, as loose points. Each place is
    (position, direction it grows in, size). Bright is the baked light there."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(p[0], -p[2], p[1]) for p, _, _ in places], [], [])
    way = me.attributes.new("_way", "FLOAT_VECTOR", "POINT")
    way.data.foreach_set("vector", np.array([unit(d) * 0.5 + 0.5 for _, d, _ in places], dtype=np.float32).ravel())
    more = me.attributes.new("_mix", "FLOAT_VECTOR", "POINT")
    light = np.sqrt(np.clip(np.asarray(bright)[:, :3].mean(1), 0, 2) / 2)
    more.data.foreach_set("vector", np.array([(s, l, rng.random()) for (_, _, s), l in zip(places, light)], dtype=np.float32).ravel())
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def nearest(objs, places, reach=0.06):
    """Baked light of the surface closest to each place."""
    from mathutils.kdtree import KDTree

    data = []
    for o in objs:
        c = np.empty(len(o.data.vertices) * 4, dtype=np.float32)
        o.data.color_attributes["Light"].data.foreach_get("color", c)
        c = c.reshape(-1, 4)[:, :3] ** 2 * 2
        data += [(v.co.copy(), c[i]) for i, v in enumerate(o.data.vertices)]
    tree = KDTree(len(data))
    for i, (p, _) in enumerate(data):
        tree.insert(p, i)
    tree.balance()
    out = []
    for p, d, _ in places:
        q = np.asarray(p) + unit(d) * reach
        found = tree.find_n((q[0], -q[2], q[1]), 6)
        out.append(np.max([data[i][1] for _, i, _ in found], 0))
    return np.array(out)


def export(name, objs):
    select(objs)
    path = os.path.join(OUT, *name.split("/")) + ".glb"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        use_mesh_vertices=True,
        export_attributes=True,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_animations=False,
        export_image_format="AUTO",
        export_yup=True,
    )
    total = 0
    for o in objs:
        o.data.calc_loop_triangles()
        total += len(o.data.loop_triangles)
        print("mesh", o.name, len(o.data.loop_triangles))
    print("published", name, os.path.getsize(path), "triangles", total)
