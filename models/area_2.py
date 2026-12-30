"""Drowned Mines: timber walkways through a flooded shaft."""

import bmesh
from cavern import *
from cavern import _hash as _h
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from paint import reset

reset()
rng = np.random.default_rng(37)
WATER = -0.52


# --- the hollow rock -------------------------------------------------------------
def room(at, size):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    o = bpy.context.object
    move(o, points(o) * np.asarray(size) + np.asarray(at))
    return o


def gallery(z):
    """Middle of the flooded gallery at a depth."""
    return 0.5 + 1.5 * smooth(-6, -20, z) - 1.6 * smooth(-18, -30, z)


deep = np.array([-6, -10, -14, -18, -23, -28, -33.0])
hollow = [
    room((0, 1.7, 0.4), (9.4, 5.3, 7.4)),
    room((-4.6, 2.2, -6.0), (4.4, 5.2, 4.0)),
    room((4.8, 1.2, -5.0), (3.8, 3.8, 3.4)),
    tube("gallery", np.stack([gallery(deep), np.full(7, 1.0), deep], 1), [3.9, 3.5, 3.3, 3.2, 3.3, 3.0, 3.0], 18, 0.5),
    # The shaft goes up to a faint grey day.
    tube("shaft", [(-4.4, 5.0, -6.6), (-4.6, 9, -6.8), (-4.7, 15, -7.0)], [2.3, 1.9, 2.0], 16, 0.5),
    tube("side", [(6.4, 1.1, -4.6), (9.0, 1.3, -6.4), (12, 1.4, -7.4)], [1.7, 1.5, 1.6], 14, 0.4),
    room((1.4, 2.0, -22), (4.6, 4.2, 3.4)),
]
rock = join("rock", hollow)
select([rock])
mod = rock.modifiers.new("Melt", "REMESH")
mod.mode, mod.voxel_size = "VOXEL", 0.2
bpy.ops.object.modifier_apply(modifier="Melt")
mod = rock.modifiers.new("Soft", "SMOOTH")
mod.factor, mod.iterations = 0.5, 4
bpy.ops.object.modifier_apply(modifier="Soft")
p, n = points(rock), normals(rock)


def chisel(p, scale, seed):
    """Flat faces with hard steps between them, as picks leave in rock."""
    q = p * scale + 0.35 * np.stack([noise(p, scale * 0.8, seed + k) for k in range(3)], 1)
    base = np.floor(q).astype(np.int64)
    best = np.full(len(p), 9.0)
    out = np.zeros(len(p))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                at = c + np.stack([_h(c, seed + k) for k in range(3)], 1)
                d = np.linalg.norm(q - at, axis=1)
                tilt = np.stack([_h(c, seed + 3 + k) for k in range(3)], 1) - 0.5
                value = (_h(c, seed + 6) - 0.5) + 1.1 * ((q - at) * tilt).sum(1)
                pick = d < best
                best, out = np.where(pick, d, best), np.where(pick, value, out)
    return out


push = 0.62 * fbm(p, 0.36, 3, 1) + 0.62 * chisel(p * [1, 1.5, 1], 0.72, 5) + 0.24 * chisel(p * [1, 1.35, 1], 1.7, 15) + 0.05 * fbm(p, 3, 2, 9)
move(rock, p - n * (np.where(push > 0, push, push * 0.7))[:, None])
bm = bmesh.new()
bm.from_mesh(rock.data)
drop = [f for f in bm.faces if -f.calc_center_median().y > 3.6 or f.calc_center_median().z < -1.9]
bmesh.ops.delete(bm, geom=drop, context="FACES")
bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(rock.data)
bm.free()
decimate(rock, 0.58)
rock.data.polygons.foreach_set("use_smooth", [True] * len(rock.data.polygons))
rock.data.calc_loop_triangles()
tree = BVHTree.FromPolygons(points(rock).tolist(), [tuple(t.vertices) for t in rock.data.loop_triangles])


def ceiling(x, z, start=1.5):
    hit = tree.ray_cast(Vector((x, start, z)), Vector((0, 1, 0)), 14)
    return hit[0][1] if hit[0] else 9


drips = []
for k in range(64):
    if k < 14:
        x, z, low = rng.uniform(-6, 6), rng.uniform(-1, 2.2), 3.7
    elif k < 44:
        x, z, low = rng.uniform(-7, 7), rng.uniform(-8.5, -2.4), 2.6
    else:
        z = rng.uniform(-26, -9)
        x, low = gallery(z) + rng.uniform(-2.6, 2.6), 2.3
    top = ceiling(x, z)
    long = min(rng.uniform(0.35, 1.7), top - low)
    if long < 0.25 or top > 8:
        continue
    r = rng.uniform(0.07, 0.2) * (0.6 + long * 0.5)
    q = np.linspace(0, 1, 5)
    path = np.stack([x + 0.05 * rng.normal(size=5) * q, top + 0.22 - (long + 0.22) * q, z + 0.05 * rng.normal(size=5) * q], 1)
    drips.append(tube("drip", path, [r * 2.2, r * 1.1, r * 0.72, r * 0.42, 0.012], 9, 0.13, lambda a, s, p: 1 + 0.2 * noise(p, 5, 4) + 0.1 * np.sin(s * 19), 1, k))
for k in range(30):
    # Fallen blocks break the water along the walls.
    side = -1 if k % 2 else 1
    z = rng.uniform(-24, -2.8)
    x = gallery(z) + side * (rng.uniform(2.3, 3.4) if z < -8 else rng.uniform(4.2, 7.4))
    s = rng.uniform(0.3, 0.9)
    drips.append(boulder("block", (x, WATER + rng.uniform(-0.25, 0.2) * s, z), (s * 1.2, s * 0.8, s), 400 + k, 9, 3))
rock = join("rock", [rock, *drips])
p, n = points(rock), normals(rock)
# Copper bleeds green down the walls.
stain = fbm(p * [1, 0.3, 1], 0.9, 4, 14) + 0.35 * smooth(1.6, -0.4, p[:, 1])
set_mask(rock, smooth(0.1, 0.55, stain))


# --- timber ------------------------------------------------------------------------
def timber(a, b, wide, thick, seed=0, up=(0, 1, 0), wear=0.012, grain=1.5, split=0.0, step=0.36):
    """A sawn beam from a to b. Edges are worn and the ends are ragged."""
    a, b, up = np.array(a, float), np.array(b, float), np.array(up, float)
    along = b - a
    length = np.linalg.norm(along)
    along /= length
    side = np.cross(up, along)
    side /= np.linalg.norm(side)
    up = np.cross(along, side)
    c = min(wide, thick) * 0.13
    w, h = wide / 2, thick / 2
    ring = [(-w + c, h), (-w * 0.3, h), (w * 0.35, h), (w - c, h), (w, h - c), (w, -h + c), (w - c, -h), (-w + c, -h), (-w, -h + c), (-w, h - c), (-w + c, h)]
    ring = np.array(ring)
    walk = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    n = max(3, int(length / step) + 2)
    r = np.random.default_rng(seed)
    u0, v0 = r.uniform(0, 1, 2)
    bow = r.normal(0, 0.006, 2) * length
    verts, uv = [], []
    for i, s in enumerate(np.linspace(0, 1, n)):
        k = ring.copy()
        at = a + along * s * length + (side * bow[0] + up * bow[1] * 0.3) * math.sin(math.pi * s)
        q = at + np.outer(k[:, 0], side) + np.outer(k[:, 1], up)
        rag = wear * (noise(q + seed * 1.7, 4.3, seed) + 0.7 * noise(q + seed, 11, seed + 1))
        corner = np.array([1, 0.25, 0.25, 1, 1, 1, 1, 1, 1, 1, 1])
        rag[-1] = rag[0]
        q = at + np.outer(k[:, 0] * (1 + (rag * corner - wear * 0.4) / w), side) + np.outer(k[:, 1] * (1 + (rag * corner * 0.5 - wear * 0.2) / h), up)
        if i in (0, n - 1):
            end = (0.5 + 0.5 * noise(q * 9 + seed, 1, seed)) * (0.012 + split) * (1 if i else -1)
            end[-1] = end[0]
            q = q - np.outer(np.abs(end), along) * (1 if i else -1)
        verts.append(q)
        uv.append(np.stack([u0 + walk / grain, np.full(len(ring), v0 + s * length / grain)], 1))
    m = len(ring)
    verts, uv = np.vstack(verts), np.vstack(uv)
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    base = len(verts)
    for i, flip in ((0, False), (n - 1, True)):
        ends = verts[i * m : i * m + m - 1]
        verts = np.vstack([verts, ends])
        uv = np.vstack([uv, np.stack([u0 + ring[:-1, 0] / grain, v0 + ring[:-1, 1] / grain * 0.3], 1)])
        f = tuple(range(base, base + m - 1))
        faces.append(f[::-1] if flip else f)
        base += m - 1
    o = model("timber", verts, faces, uv=uv)
    tone = r.uniform(0.72, 1.15)
    set_mask(o, np.full(len(verts), tone), "tone")
    return o


wood, iron = [], []


def nail(at, turn=(0, 0, 0), size=0.013):
    iron.append(lathe("nail", [(size, 0), (size * 0.6, size * 0.6), (0, size * 0.62)], 5, at, turn))


# The deck. Boards run toward the camera over two long beams.
x = -9.6
k = 0
while x < 9.6:
    w = rng.uniform(0.25, 0.42)
    mid = x + w / 2
    calm = abs(mid) < 4.9
    back, front = -2.05 - rng.uniform(0, 0.35), 2.42 + rng.uniform(0, 0.3)
    lift = rng.uniform(-0.01, 0.002)
    lean = rng.normal(0, 0.006)
    if not calm:
        back, front, lift = back - rng.uniform(0, 0.3), front + rng.uniform(0, 0.2), lift - rng.uniform(0, 0.03)
    if calm or rng.uniform() > 0.16:
        wood.append(timber((mid - lean, lift - 0.032, back), (mid + lean, lift - 0.032, front), w - rng.uniform(0.012, 0.03), 0.064, k, split=rng.choice([0, 0, 0.05, 0.12]), wear=0.008))
        for z in (-1.55, 1.9):
            for s in (-0.28, 0.28):
                nail((mid + s * w, lift, z + rng.normal(0, 0.012)))
    x += w
    k += 1
for z in (-1.55, 1.9):
    for a, b in ((-9.8, -3.2), (-3.2, 3.1), (3.1, 9.8)):
        wood.append(timber((a, -0.17, z), (b, -0.17, z), 0.2, 0.2, k, wear=0.015))
        k += 1
for xx in (-8.4, -5.9, -3.2, -0.4, 2.7, 5.6, 8.3):
    for z in (-1.55, 1.9):
        wood.append(timber((xx + rng.normal(0, 0.04), -2, z), (xx, -0.28, z), 0.2, 0.2, k, up=(0, 0, 1), wear=0.02))
        k += 1


def frame(at, half, high, turn=0.0, thick=0.34, seed=0, brace=True, lean=0.05, broken=False):
    """Two props and a cap, braced and strapped with iron."""
    c, s = math.cos(turn), math.sin(turn)
    put = lambda x, y, z=0.0: (at[0] + x * c + z * s, y, at[1] - x * s + z * c)
    for side in (-1, 1):
        foot, head = side * (half + lean * high), side * half
        if broken and side > 0:
            wood.append(timber(put(foot, -1.6), put(half + 0.25, high * 0.52, 0.1), thick, thick, seed + 1, up=(0, 0, 1), wear=0.03, split=0.25))
            wood.append(timber(put(half - 0.35, high * 0.75, 0.0), put(head, high), thick, thick, seed + 2, up=(0, 0, 1), wear=0.03, split=0.2))
        else:
            wood.append(timber(put(foot, -1.6), put(head, high), thick * rng.uniform(0.92, 1.08), thick, seed + side, up=(0, 0, 1), wear=0.026))
        if brace and not (broken and side > 0):
            wood.append(timber(put(side * (half + 0.02), high - 1.15), put(side * (half - 1.0), high - 0.02), thick * 0.55, thick * 0.5, seed + 4 + side, up=(0, 0, 1), wear=0.016))
        for y in (high - 0.24,):
            iron.append(block("strap", put(head, y, 0), (thick + 0.05, 0.075, thick + 0.05), 0.008, (0, turn, 0), 0.004, 2, seed))
            for dx in (-0.1, 0.1):
                nail(put(head + dx, y, thick / 2 + 0.024), (math.pi / 2, 0, 0), 0.02)
    sag = rng.uniform(-0.04, 0.04)
    wood.append(timber(put(-half - 0.62, high + thick * 0.46 + sag), put(half + 0.62, high + thick * 0.46 - sag), thick * 1.05, thick * 1.02, seed + 9, wear=0.03))


frame((0.0, -3.15), 3.75, 3.95, 0.0, 0.36, 100)
frame((0.35, -6.2), 3.05, 3.3, -0.05, 0.33, 120)
for i, z in enumerate((-9.4, -12.6, -16, -19.6, -24)):
    frame((gallery(z), z), 2.35 - 0.04 * i, 2.85, -0.1 if i < 3 else 0.12, 0.3, 140 + i * 20, brace=i != 2, broken=i == 1)
# Lagging boards hold the roof between frames.
for i, (z0, z1, half, high) in enumerate(((-3.0, -6.4, 3.0, 4.36), (-6.0, -9.6, 2.5, 3.66), (-9.2, -12.8, 2.1, 3.2), (-15.8, -19.8, 2.1, 3.2))):
    for j in range(5):
        if rng.uniform() < 0.25:
            continue
        xx = (j - 2) * half * 0.42 + rng.normal(0, 0.08)
        y1 = [3.66, 3.2, 3.2, 3.2][i]
        wood.append(timber((gallery(z0) * (i > 0) + xx, high, z0), (gallery(z1) * (i > 0) + xx + rng.normal(0, 0.15), y1, z1), 0.26, 0.05, 260 + i * 9 + j, wear=0.012, split=0.1))

# A narrow walkway follows the right wall into the dark, with a rope to hold.
z, k = -2.5, 300
while z > -8.4:
    w = rng.uniform(0.24, 0.36)
    cx = 4.55 - 0.28 * smooth(-3, -8, z)
    if rng.uniform() > 0.12:
        wood.append(timber((cx - 0.6 + rng.normal(0, 0.05), -0.1 + rng.normal(0, 0.012), z), (cx + 0.65 + rng.normal(0, 0.06), -0.1 + rng.normal(0, 0.012), z + rng.normal(0, 0.03)), w - 0.02, 0.055, k, wear=0.012, split=0.04))
    z -= w
    k += 1
for side in (-0.48, 0.5):
    wood.append(timber((4.55 + side, -0.21, -2.2), (4.27 + side, -0.21, -8.5), 0.13, 0.15, k + int(side * 10), wear=0.015))
rail_tops = []
for z in (-2.7, -5.0, -7.4):
    cx = 4.55 - 0.28 * smooth(-3, -8, z) - 0.52
    wood.append(timber((cx, -1.7, z), (cx + rng.normal(0, 0.05), 0.95, z + rng.normal(0, 0.04)), 0.13, 0.13, k + int(-z * 10), up=(0, 0, 1), wear=0.015))
    rail_tops.append((cx, 0.85, z))
ropes = []
twist = lambda a, s, p: 1 + 0.18 * np.abs(np.sin(a * 1.5 + s * 55))
for a, b in zip(rail_tops, rail_tops[1:]):
    a, b = np.array(a), np.array(b)
    ropes.append(tube("rope", [a, (a * 3 + b) / 4 - [0, 0.2, 0], (a + b) / 2 - [0, 0.27, 0], (a + b * 3) / 4 - [0, 0.2, 0], b], [0.02], 6, 0.06, twist, 1))
for q in rail_tops:
    ropes.append(tube("rope", [(q[0] + 0.085 * math.cos(t), q[1] + 0.012 * t / 3, q[2] + 0.085 * math.sin(t)) for t in np.linspace(0, 19, 30)], [0.018], 6, 0.06, twist, 1))

# A ladder climbs the shaft.
for side in (-0.26, 0.26):
    wood.append(timber((-5.6 + side * 0.7, -1.4, -7.0 + side * 0.5), (-6.1 + side * 0.7, 6.4, -8.1 + side * 0.5), 0.09, 0.12, 380 + int(side * 10), up=(0, 0, 1), wear=0.012))
for i in range(19):
    t = (i + 1.4) / 20.5
    c = np.array([-5.6, -1.4, -7.0]) * (1 - t) + np.array([-6.1, 6.4, -8.1]) * t
    if i in (6, 13):
        continue
    wood.append(timber(c - [0.24, 0, 0.17], c + [0.24, rng.normal(0, 0.015), 0.17], 0.05, 0.05, 390 + i, wear=0.008))

# Rails run off the deck, dip under the water and rise again in the gallery.
track = np.array([(0.05, 0.0, -1.95), (0.1, -0.05, -2.6), (0.18, -0.35, -3.7), (0.3, -0.62, -5.2), (0.6, -0.68, -8), (1.2, -0.6, -12), (1.8, -0.44, -15.5), (1.95, -0.4, -19), (1.4, -0.4, -23)])
line, length = spline(track, 46)
for side in (-0.42, 0.42):
    path = line + [side, 0.05, 0]
    rail = tube("rail", path[2:], [0.04], 8, 0.4, lambda a, s, p: np.where(np.abs(np.sin(a)) > 0.5, 1.0, 0.62), 1)
    iron.append(rail)
for i in range(2, 45, 2):
    c = line[i]
    wood.append(timber(c + [-0.72, -0.03, rng.normal(0, 0.05)], c + [0.72, -0.03 + rng.normal(0, 0.02), rng.normal(0, 0.05)], 0.17, 0.1, 420 + i, wear=0.016))

# A block and hook over the shaft.
wood.append(timber((-6.9, 4.7, -5.9), (-2.3, 4.55, -6.3), 0.24, 0.26, 470, wear=0.02))
wheel = lathe("wheel", [(0.05, -0.05), (0.27, -0.05), (0.3, -0.035), (0.25, 0), (0.3, 0.035), (0.27, 0.05), (0.05, 0.05)], 22, (-3.2, 4.16, -6.1), (math.pi / 2, 0.25, 0))
iron.append(wheel)
iron += [block("cheek", (-3.2, 4.24, -6.1 + s * 0.085), (0.11, 0.62, 0.025), 0.008, (0, 0, 0)) for s in (-1, 1)]
links = lambda a, s, p: np.full(len(a), 1 + 0.55 * math.sin(s * 62))
iron.append(tube("chain", [(-3.49, 4.16, -6.1), (-3.5, 2.8, -6.1), (-3.48, 1.62, -6.1)], [0.026], 5, 0.034, links, 1))
iron.append(tube("chain", [(-2.91, 4.16, -6.1), (-2.86, 1.5, -6.05), (-2.8, -1.0, -6.0)], [0.026], 5, 0.034, links, 1))
t = np.linspace(-0.4, 4.1, 14)
iron.append(tube("hook", np.stack([-3.48 + 0.13 * np.sin(t), 1.42 + 0.13 * np.cos(t), np.full(14, -6.1)], 1), [0.03, 0.036, 0.032, 0.012], 8, 0.04))

# --- cart, barrels and crates ----------------------------------------------------
planks_, irons, ore = [], [], []


def cart():
    """An ore cart with a flared tub, iron bands and spoked wheels."""
    w, i, o = [], [], []
    for k in range(4):
        y, flare = 0.44 + k * 0.17, 0.05 * k
        for side in (-1, 1):
            w.append(block("board", (0, y, side * (0.4 + flare)), (1.3 + flare * 1.4, 0.16, 0.05), 0.008, (side * 0.27, 0, 0), 0.01, 3, k))
            w.append(block("board", (side * (0.62 + flare), y, 0), (0.05, 0.16, 0.8 + flare * 1.9), 0.008, (0, 0, -side * 0.27), 0.01, 3, k + 4))
    w.append(block("bed", (0, 0.35, 0), (1.3, 0.07, 0.84), 0.01, wear=0.008, cuts=3))
    for side in (-1, 1):
        w.append(block("sill", (0, 0.27, side * 0.3), (1.5, 0.12, 0.11), 0.015, wear=0.012, cuts=3, seed=side + 3))
        for x in (-0.66, 0.66):
            for s in (-1, 1):
                i.append(block("corner", (x * 1.11, 0.7, s * 0.5), (0.07, 0.72, 0.07), 0.01, (s * 0.27, 0, -np.sign(x) * 0.27), 0.004, 2))
        for x in (-0.25, 0.25):
            i.append(block("band", (x, 0.7, side * 0.515), (0.06, 0.7, 0.02), 0.005, (side * 0.27, 0, 0), 0.003, 2))
        i.append(block("rim", (0, 1.03, side * 0.6), (1.62, 0.045, 0.06), 0.01, wear=0.006, cuts=4, seed=side))
        i.append(block("rim", (side * 0.8, 1.03, 0), (0.06, 0.045, 1.24), 0.01, wear=0.006, cuts=4, seed=side + 5))
        for x in (-0.42, 0.42):
            tire = lathe("tire", [(0.16, -0.035), (0.21, -0.035), (0.215, 0.02), (0.245, 0.025), (0.245, 0.045), (0.16, 0.045), (0.16, -0.035)], 20)
            i.append(settle(tire, (x, 0.18, side * 0.42), (side * math.pi / 2, 0, 0)))
            i.append(lathe("hub", [(0, -0.05), (0.055, -0.05), (0.05, 0.065), (0, 0.07)], 10, (x, 0.18, side * 0.42), (side * math.pi / 2, 0, 0)))
            i += [block("spoke", (x + 0.1 * math.cos(a), 0.18 + 0.1 * math.sin(a), side * 0.42), (0.16, 0.035, 0.025), 0.004, (0, 0, a)) for a in np.arange(5) * math.tau / 5 + 0.3]
    for x in (-0.42, 0.42):
        i.append(lathe("axle", [(0, -0.42), (0.03, -0.42), (0.03, 0.42), (0, 0.42)], 8, (x, 0.18, 0), (math.pi / 2, 0, 0)))
    r = np.random.default_rng(5)
    for k in range(22):
        s = r.uniform(0.09, 0.2)
        o.append(boulder("ore", (r.uniform(-0.55, 0.55), 0.82 + r.uniform(0, 0.16), r.uniform(-0.36, 0.36)), (s, s * 0.8, s * 0.9), 600 + k, 9, 2))
    return w, i, o


sunk = lambda objs, at, turn: [settle(o, at, turn) for o in objs]
a, b, c = cart()
at, turn = (0.42, -0.9, -4.75), (0.12, 0.35, 0.3)
planks_ += sunk(a, at, turn)
irons += sunk(b, at, turn)
ore += sunk(c, at, turn)


def barrel(at, turn=(0, 0, 0), size=1.0):
    t = np.linspace(-1, 1, 9)
    prof = [(0, 0.03), (0.2, 0.03), (0.2, 0)] + [(0.235 + 0.055 * (1 - v * v), 0.36 + 0.36 * v) for v in t] + [(0.21, 0.72), (0.21, 0.68), (0, 0.68)]
    body = lathe("barrel", prof, 28)
    p = points(body)
    ang = np.arctan2(p[:, 2], p[:, 0])
    groove = np.abs(((ang / math.tau * 14) % 1) - 0.5) * 2
    p[:, [0, 2]] *= (1 - 0.035 * (groove > 0.85))[:, None]
    move(body, p)
    hoops = [lathe("hoop", [(r, y - 0.022), (r + 0.012, y - 0.02), (r + 0.012, y + 0.02), (r, y + 0.022)], 28) for y, r in ((0.08, 0.262), (0.24, 0.287), (0.48, 0.287), (0.64, 0.262))]
    planks_.append(settle(body, at, turn, size))
    irons.extend(settle(h, at, turn, size) for h in hoops)


barrel((-5.35, -0.02, -1.35))
barrel((-5.9, -0.02, -0.9), (0, 0.6, 0), 0.94)
barrel((5.6, 0.24, -1.1), (math.pi / 2, 0.5, 0))
barrel((-2.7, WATER - 0.34, -5.0), (0.35, 0.3, 0.5))
for at, size, turn, seed in (((5.45, -0.01, -0.2), (0.7, 0.5, 0.5), 0.25, 3), ((5.62, 0.51, -0.24), (0.5, 0.36, 0.4), -0.2, 6), ((-5.5, -0.01, 0.1), (0.74, 0.46, 0.52), 0.12, 9)):
    a, b = crate(at, size, turn, seed)
    planks_ += a
    irons += b


def pick(at, turn, size=1.0):
    shaft_ = tube("handle", [(0, 0, 0), (0.01, 0.4, 0), (0, 0.86, 0)], [0.022, 0.018, 0.023], 8, 0.1)
    t = np.linspace(-1, 1, 9)
    head = tube("head", np.stack([0.33 * t, 0.84 - 0.1 * t * t, 0 * t], 1), [0.007, 0.024, 0.034, 0.024, 0.009], 7, 0.07)
    planks_.append(settle(shaft_, at, turn, size))
    irons.append(settle(head, at, turn, size))


pick((-5.0, 0.0, -1.62), (-0.25, 0.4, 0.12))
pick((5.05, 0.02, -1.5), (-0.3, -0.5, -0.1))
ropes += coil((4.95, 0.0, 0.75), 0.2) + coil((-5.05, 0.0, 0.95), 0.17, 4)


# --- lamp --------------------------------------------------------------------------
def lantern():
    """An oil lamp hanging from its ring at the origin."""
    brass = [
        lathe("base", [(0, -0.46), (0.085, -0.46), (0.095, -0.44), (0.09, -0.4), (0.07, -0.385), (0.06, -0.38), (0, -0.38)], 18),
        lathe("cap", [(0.07, -0.2), (0.088, -0.195), (0.08, -0.175), (0.045, -0.13), (0.04, -0.1), (0.052, -0.095), (0.03, -0.075), (0, -0.07)], 18),
        tube("ring", [(0.032 * math.sin(t), -0.036 - 0.036 * math.cos(t), 0) for t in np.linspace(0, math.tau, 14)], [0.006], 6, 0.02),
    ]
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        c, s = math.cos(a), math.sin(a)
        brass.append(tube("bar", [(0.08 * c, -0.4, 0.08 * s), (0.094 * c, -0.3, 0.094 * s), (0.08 * c, -0.19, 0.08 * s)], [0.006], 5, 0.05))
    glass = lathe("glass", [(0.058, -0.385), (0.074, -0.34), (0.078, -0.29), (0.07, -0.23), (0.055, -0.195)], 18)
    return brass, [glass]


body, glass = lantern()

# --- camp ------------------------------------------------------------------------
camp_wood, camp_iron, camp_cloth, camp_strap = [], [], [], []
bowl = lathe("bowl", [(0, 0.16), (0.2, 0.17), (0.35, 0.24), (0.43, 0.36), (0.43, 0.385), (0.4, 0.38), (0.32, 0.27), (0.18, 0.21), (0, 0.2)], 26, dent=0.025)
camp_iron += [bowl] + [tube("leg", [(0.3 * math.cos(a), 0.25, 0.3 * math.sin(a)), (0.36 * math.cos(a), 0.12, 0.36 * math.sin(a)), (0.42 * math.cos(a), 0, 0.42 * math.sin(a))], [0.024, 0.02, 0.026], 7, 0.08) for a in (0.5, 2.6, 4.7)]
slab = [boulder("slab", (0, 0.0, 0), (0.62, 0.05, 0.55), 77, 9, 4, 0.03)]
coals = [boulder("coal", (rng.uniform(-0.24, 0.24), 0.3, rng.uniform(-0.24, 0.24)), (0.07, 0.055, 0.06), 700 + i, 7, 2) for i in range(14)]
fuel = [settle(o, (0, 0.24, 0), (0, 0, 0), 0.8) for o in logs((0, 0, 0), 5, seed=4)]
for at, size, turn, seed in (((-1.95, 0, 0.1), (0.62, 0.42, 0.46), 1.4, 1), ((1.95, 0, 0.08), (0.62, 0.4, 0.46), 1.75, 2), ((0.05, 0, -1.55), (0.8, 0.42, 0.44), 0.06, 3), ((2.5, 0, -1.2), (0.56, 0.4, 0.46), -0.3, 4)):
    a, b = crate(at, size, turn, seed)
    camp_wood += a
    camp_iron += b
rolls, bands = bedroll((-1.5, 0, -1.35), 0.6)
bag, strap, buckle = pack((-2.4, 0, -0.95), 0.8)
sack = pack((2.42, 0.42, -1.2), -0.5, 9, 0.62)
camp_cloth += rolls + bag + sack[0] + coil((1.35, 0, -1.45), 0.18)
camp_strap += bands + strap + sack[1]
camp_iron += buckle + sack[2]
mugs = [lathe("mug", [(0, 0.005), (0.038, 0), (0.042, 0.09), (0.036, 0.09), (0.034, 0.02), (0, 0.02)], 12, at) for at in ((-0.2, 0.445, -1.5), (0.32, 0.445, -1.62))]
camp_iron += mugs

for o in ore:
    # Freshly broken, so the faces stay sharp.
    o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
oak = surface("Oak", "wood", "5a4533", shade="231912", light="9a805f", wear=0.8, scale=2.4)
rust = surface("Rust", "iron", "5d4332", shade="1e1614", light="a0704a", wear=0.8, scale=3)
black = surface("Iron", "iron", "3d3c3e", wear=0.8, scale=4)
hemp = surface("Hemp", "cloth", "8c7450", wear=0.6, scale=5)
canvas = surface("Canvas", "cloth", "5d6a5c", wear=0.6, scale=3, height=0.5)
hide = surface("Hide", "leather", "4a2f1e", wear=0.8, scale=4)
brass = surface("Brass", "gold", "8a6630", shade="33220f", wear=0.8, scale=6)
flame = surface("Glass", "gem", "ffd08a", glow="ffb560")
ore_ = surface("Ore", "stone", "3a4a44", shade="161d1c", light="47705f", wear=0.8, scale=4)
char = surface("Char", "wood", "241c19", light="6b5a50", wear=0.6, scale=4)
slate = surface("Slate", "stone", "46504e", wear=0.6, scale=3)
paired = lambda mat, *lists: [(o, mat) for objs in lists for o in objs]
made = props(
    {
        "gear": paired(oak, planks_) + paired(rust, irons, iron) + paired(ore_, ore) + paired(hemp, ropes),
        "lamp": paired(brass, body) + paired(flame, glass),
        "camp": paired(oak, camp_wood) + paired(black, camp_iron) + paired(slate, slab) + paired(char, fuel, coals) + paired(canvas, camp_cloth) + paired(hide, camp_strap),
    },
    "relics",
    1024,
)
decimate(made["camp"], 0.54)
decimate(made["gear"], 0.6)
gear, lamp_, camp = made["gear"], made["lamp"], made["camp"]
for o in made.values():
    if "mask" not in o.data.attributes:
        o.data.attributes.new("mask", "FLOAT", "POINT")
wood = join("wood", wood)
tiles = [
    tile("rock", "rock_face", "4c5653", "1a2224", "8b9a92", keep=0.18, contrast=1.05, bump=1.3),
    tile("wood", "rough_wood", "5f5143", "2c241e", "998670", keep=0.15, contrast=0.85, bump=1.25),
]
paint(wood, tiles[1].data.materials[0])

# --- light -------------------------------------------------------------------------
LAMPS = [(-2.62, 3.35, -3.0), (2.72, 3.2, -3.0), (1.55, 2.5, -9.3), (0.55, 2.45, -15.9), (2.0, 2.5, -23.9), (4.05, 1.5, -7.5)]
hidden = [camp, lamp_, *tiles]
for o in hidden:
    o.hide_render = True
warm = (1.0, 0.55, 0.2)
for (x, y, z), power in zip(LAMPS, (74, 74, 150, 170, 220, 60)):
    lamp("POINT", (x, y - 0.32, z), warm, power, 0.12)
lamp("AREA", (-4.7, 14, -7.0), (0.55, 0.85, 1.0), 7500, 3.4, (-4.4, 0, -6.4))
lamp("AREA", (-2, 5.8, 9), (0.6, 0.85, 0.9), 720, 6, (0, 0.6, -4))
lamp("AREA", (10.8, 1.6, -7.2), (0.35, 0.9, 0.75), 60, 1.2, (6.5, 0.8, -4.8))
# The water throws a little of the light back.
pool = grid("pool", 2, 2, lambda u, v: np.stack([-14 + 28 * u, np.full(len(u), WATER - 0.35), -34 + 40 * v], 1))
albedo = dict(rock=(0.24, 0.29, 0.27), wood=(0.34, 0.25, 0.17), gear=(0.28, 0.2, 0.14), pool=(0.1, 0.3, 0.27))
paint(pool, matte("Pool", albedo["pool"]))
world = [rock, wood, gear]
illuminate(world, albedo, ambient=(0.012, 0.02, 0.022), samples=768, bounces=8)
bpy.data.objects.remove(pool)
for o in hidden:
    o.hide_render = False
cull(world)
deliver("areas/2", [*world, lamp_, camp, *tiles])
