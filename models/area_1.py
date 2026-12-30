"""Howling Burrows: a den under the roots of an old tree, lit by the moon."""

import bmesh
from cavern import *
from paint import reset

reset()
rng = np.random.default_rng(23)


# --- the den: rooms and tunnels melted together, then turned inside out --------
def room(at, size):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    o = bpy.context.object
    move(o, points(o) * np.asarray(size) + np.asarray(at))
    return o


hollow = [
    room((0, 1.5, 0.2), (8.4, 4.7, 7.2)),
    room((-5.6, 1.0, -3.6), (3.4, 3.0, 3.2)),
    room((5.4, 1.0, -4.0), (3.2, 2.8, 3.0)),
    room((1.0, 1.4, -8.2), (3.9, 3.7, 4.2)),
    room((2.2, 2.8, -16.5), (8.0, 7.4, 7.2)),
    room((-3.5, 1.2, -15.5), (4.2, 3.4, 4.4)),
]
hollow.append(tube("burrow", [(-5.5, 0.9, -4.5), (-8.2, 0.9, -7), (-9.6, 1.3, -10.5), (-12, 1.6, -13)], [1.5, 1.25, 1.2, 1.3], 14, 0.4))
hollow.append(tube("burrow", [(5.6, 0.7, -4.4), (8.6, 0.8, -6.4), (11, 0.8, -9.5)], [1.25, 1.05, 1.1], 14, 0.4))
hollow.append(tube("burrow", [(-6.6, 2.7, -2.0), (-10, 3.3, -3.4), (-13, 3.6, -4)], [0.8, 0.7, 0.7], 12, 0.4))
# Shafts up to the night sky.
hollow.append(tube("shaft", [(-1.3, 4.6, -3.4), (-1.6, 7.5, -3.7), (-1.9, 10, -3.9)], [1.15, 0.95, 1.2], 14, 0.4))
hollow.append(tube("shaft", [(2.6, 8, -16), (2.9, 12, -16.2), (3.0, 15, -16.4)], [2.5, 2.0, 2.3], 16, 0.5))
den = join("den", hollow)
select([den])
mod = den.modifiers.new("Melt", "REMESH")
mod.mode, mod.voxel_size = "VOXEL", 0.21
bpy.ops.object.modifier_apply(modifier="Melt")
mod = den.modifiers.new("Soft", "SMOOTH")
mod.factor, mod.iterations = 0.5, 6
bpy.ops.object.modifier_apply(modifier="Soft")
p, n = points(den), normals(den)
# Packed earth bulges between hollows, with ledges where it has slumped.
bulge = 0.75 * fbm(p, 0.42, 3, 1) + 0.34 * ridge(p * [1, 1.6, 1], 0.7, 4, 6) + 0.13 * fbm(p, 2.4, 3, 9)
slump = 0.16 * (np.abs(((p[:, 1] * 0.9 + noise(p, 0.5, 4) * 1.2) % 1) - 0.5) * 2 - 0.5)
p -= n * (np.where(bulge > 0, bulge, bulge * 0.5) * 0.9 + slump)[:, None]
move(den, p)
bm = bmesh.new()
bm.from_mesh(den.data)
drop = [f for f in bm.faces if -f.calc_center_median().y > 3.4 or f.calc_center_median().z < -0.5]
bmesh.ops.delete(bm, geom=drop, context="FACES")
bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(den.data)
bm.free()
if "mask" not in den.data.attributes:
    den.data.attributes.new("mask", "FLOAT", "POINT")
decimate(den, 0.72)
den.data.polygons.foreach_set("use_smooth", [True] * len(den.data.polygons))


# --- floor ---------------------------------------------------------------------
def lie(x, z):
    """Height of the ground. Flat where people fight."""
    flat = np.stack([x, 0 * x, z], -1)
    calm = smooth(4.7, 6.4, np.abs(x)) + smooth(1.8, 3.2, -z) + smooth(2.3, 3.6, z)
    calm = np.clip(calm, 0, 1)
    hills = 0.32 * fbm(flat, 0.35, 3, 3) + 0.08 * fbm(flat, 1.5, 3, 5) + 0.1
    hills += 0.5 * smooth(5, 8, np.abs(x)) + 0.55 * smooth(-10, -14, z) - 0.25 * smooth(2.6, 4, z)
    # A mound for the bones on the right.
    hills += 0.3 * np.exp(-(((x - 4.6) / 1.5) ** 2) - ((z + 3.5) / 1.0) ** 2)
    return hills * calm + 0.012 * fbm(flat, 1.8, 3, 8) - 0.004


def spread(u, a, b, mid, tight):
    """Places samples close together around mid."""
    t = np.linspace(0, 1, 400)
    x = a + (b - a) * t
    w = 1 / (tight + np.maximum(0, np.abs(x - mid[0]) - mid[1]) * 0.12)
    c = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
    return np.interp(u * c[-1], c, x)


def ground(u, v):
    x, z = spread(u, -13, 13, (0, 5.5), 0.2), spread(v, -24, 6, (-0.6, 3.2), 0.2)
    return np.stack([x, lie(x, z), z], 1)


earth = grid("earth", 120, 112, ground)
p = points(earth)
beam = np.exp(-(((p[:, 0] + 1.2) / 1.7) ** 2) - ((p[:, 2] + 3.2) / 1.2) ** 2) + np.exp(-(((p[:, 0] - 2.6) / 4) ** 2) - ((p[:, 2] + 16) / 3.5) ** 2)
set_mask(earth, np.clip(smooth(-0.1, 0.45, fbm(p, 0.55, 4, 12) + 0.5 * smooth(1.6, 3, -p[:, 2]) - 0.18) * 0.85 + beam * 0.7, 0, 1))


# --- roots ---------------------------------------------------------------------
def bark(seed, deep=0.2):
    def shape(a, s, p):
        twist = a + 0.5 * s + 0.7 * noise(p * 0.4, 1, seed)
        flutes = np.abs(np.sin(twist * 2.5)) * 0.6 + np.abs(np.sin(twist * 1.5 + 1 + seed)) * 0.4
        return 1 + deep * (flutes - 0.5) + 0.12 * fbm(p, 2.2, 3, seed)

    return shape


def wander(path, amount, seed):
    path = np.array(path, float)
    r = np.random.default_rng(seed)
    path[1:-1] += r.uniform(-amount, amount, (len(path) - 2, 3))
    return path


roots, thin = [], []


def root(path, radius, seed, around=16, step=0.16, kids=0, wild=0.25, into=roots):
    path = wander(path, wild * 0.6, seed)
    line, length = spline(path, 40)
    into.append(tube("root", path, radius, around, step, bark(seed), 1.5, seed))
    r = np.random.default_rng(seed + 500)
    for k in range(kids):
        # Side roots leave at a slant and turn down.
        i = int(r.uniform(6, 32))
        start, ahead = line[i], line[i + 3] - line[i]
        ahead = ahead / np.linalg.norm(ahead)
        out = np.cross(ahead, r.normal(size=3))
        out /= np.linalg.norm(out)
        reach = r.uniform(1.1, 2.6) * (0.6 + max(radius) * 2)
        base = np.interp(i / 40, np.linspace(0, 1, len(radius)), radius)
        # Each one wanders as it sinks and ends as a thread.
        q = np.linspace(0, 1, 8)[:, None]
        path = start + (ahead * (0.95 * q) + out * (0.25 * q + 0.75 * q**1.6)) * reach
        path[:, 1] -= 0.75 * reach * q[:, 0] ** 2
        path[1:] += np.cumsum(r.normal(0, 0.055 * reach, (7, 3)), 0) * 0.6
        into.append(tube("root", path, [base * 0.6, base * 0.36, base * 0.24, base * 0.15, base * 0.07, 0.004], 8, 0.15, bark(seed + k, 0.15), 1.5, seed + k))


# The great roots: a twisted taproot on the left and an arch over the way back.
root([(-4.3, 6.4, -5.9), (-3.9, 4.4, -5.5), (-4.4, 2.6, -5.0), (-4.0, 1.1, -4.9), (-4.4, 0.1, -4.4), (-5.1, -0.5, -3.7)], [0.75, 0.52, 0.42, 0.44, 0.4, 0.2], 1, 30, 0.12, 5)
root([(-4.0, 5.8, -5.6), (-3.4, 3.8, -5.9), (-3.8, 2.2, -5.5), (-3.3, 0.9, -5.6), (-2.6, 0.05, -5.3), (-1.8, -0.35, -5.0)], [0.4, 0.3, 0.28, 0.27, 0.22, 0.1], 2, 20, 0.14, 3)
root([(-4.2, 2.3, -5.0), (-3.6, 1.1, -4.5), (-3.2, 0.2, -4.0), (-2.4, -0.02, -3.5), (-1.7, -0.25, -3.3)], [0.22, 0.24, 0.2, 0.13, 0.06], 3, 16, 0.12, 2)
root([(6.4, -0.6, -5.3), (5.3, 0.9, -5.6), (4.4, 2.6, -6.3), (2.6, 4.1, -6.8), (0.4, 4.7, -6.9), (-2.0, 4.9, -6.6), (-4.4, 5.6, -6.2)], [0.55, 0.46, 0.38, 0.34, 0.32, 0.36, 0.5], 4, 26, 0.13, 7)
root([(4.9, -0.5, -7.0), (4.3, 1.0, -7.3), (3.6, 2.8, -7.9), (2.9, 4.6, -8.2), (2.6, 6.0, -8.4)], [0.36, 0.3, 0.26, 0.3, 0.42], 5, 18, 0.16, 4)
# Roots that hug the walls and spill over the ground at both sides.
root([(-7.6, 4.9, -0.8), (-6.9, 3.2, -1.7), (-6.6, 1.6, -1.9), (-5.9, 0.35, -1.7), (-5.4, 0.02, -0.7), (-5.5, -0.3, 0.6)], [0.4, 0.33, 0.3, 0.26, 0.18, 0.08], 6, 18, 0.14, 4)
root([(7.4, 5.2, -1.6), (6.9, 3.4, -2.2), (6.8, 1.6, -2.0), (6.1, 0.4, -1.8), (5.5, 0.02, -0.9), (5.3, -0.3, 0.5)], [0.42, 0.34, 0.3, 0.25, 0.17, 0.08], 7, 18, 0.14, 4)
root([(6.5, 0.9, -2.5), (5.6, 0.3, -2.3), (4.4, 0.03, -2.35), (3.2, 0.0, -2.6), (2.2, -0.25, -2.5)], [0.22, 0.18, 0.13, 0.1, 0.04], 8, 13, 0.13, 2, 0.15)
root([(-6.6, 5.6, 1.4), (-6.2, 3.9, 0.7), (-6.6, 2.0, 0.5), (-6.4, 0.6, 1.0), (-5.7, 0.0, 1.8), (-4.9, -0.3, 2.6)], [0.42, 0.3, 0.28, 0.24, 0.17, 0.07], 9, 16, 0.15, 3)
root([(6.8, 5.6, 1.2), (6.5, 3.6, 0.9), (6.9, 2.0, 0.7), (6.5, 0.6, 1.1), (5.8, 0.0, 1.7), (4.9, -0.3, 2.7)], [0.4, 0.3, 0.27, 0.24, 0.17, 0.07], 10, 16, 0.15, 3)
# Overhead, close to the camera, high enough to clear every head.
root([(-7.4, 4.0, 2.2), (-5.2, 4.25, 1.2), (-3.2, 4.5, 0.4), (-1.2, 5.0, -0.8), (0.6, 5.6, -2.0)], [0.36, 0.28, 0.24, 0.24, 0.3], 11, 16, 0.16, 0, 0.12)
root([(7.4, 4.3, 1.4), (5.4, 4.4, 0.4), (3.6, 4.7, -0.6), (1.8, 5.2, -1.8)], [0.34, 0.26, 0.24, 0.32], 12, 16, 0.16, 0, 0.12)
# The far room, where roots stand against the moonlight.
for k, (x, z, lean, r) in enumerate([(-1.4, -13.2, 0.8, 0.26), (-0.9, -15.6, -0.5, 0.2), (5.6, -13.4, 0.7, 0.34), (6.6, -16.5, -0.8, 0.3), (0.6, -21.3, 0.6, 0.4), (-3.2, -17.5, 0.9, 0.35), (4.6, -21.2, -0.7, 0.3)]):
    root([(x + lean * 2, 9.5, z - 0.6), (x + lean * 0.9, 6.3, z), (x - lean * 0.2, 3.4, z + 0.4), (x + lean * 0.3, 1.2, z + 0.2), (x - lean * 0.9, 0.2, z + 0.9)], [r * 1.5, r, r * 0.8, r * 0.9, r * 0.4], 70 + k, 11, 0.32, 2, 0.6)

# Thin roots hang from the ceiling and sway.
from mathutils import Vector
from mathutils.bvhtree import BVHTree

den.data.calc_loop_triangles()
den_tree = BVHTree.FromPolygons(points(den).tolist(), [tuple(t.vertices) for t in den.data.loop_triangles])


def ceiling(x, z, start=2.2):
    hit = den_tree.ray_cast(Vector((x, start, z)), Vector((0, 1, 0)), 14)
    return hit[0][1] if hit[0] else 7


for k in range(34):
    if k < 7:
        x, z, low = rng.uniform(-6, 6), rng.uniform(-0.6, 2.4), 3.35
    elif k < 24:
        x, z, low = rng.uniform(-6.5, 6.5), rng.uniform(-7.5, -1.8), 2.1
    else:
        x, z, low = rng.uniform(-4, 8), rng.uniform(-20, -10), 3.0
    # They hang in tufts, one longer than the rest.
    for j in range(rng.integers(3, 6)):
        x1, z1 = x + rng.normal(0, 0.16), z + rng.normal(0, 0.16)
        top = ceiling(x1, z1)
        drop = min(rng.uniform(0.7, 2.4) * (1 if j == 0 else 0.6), top - low)
        if drop < 0.3 or top > 9:
            continue
        q = np.linspace(0, 1, 9)
        a = rng.uniform(0, math.tau)
        curl = 0.07 * drop * np.sin(q * rng.uniform(5, 9) + a) * q + 0.1 * drop * q**2 * math.cos(a)
        path = np.stack([x1 + curl, top + 0.15 - (drop + 0.15) * q, z1 + 0.07 * drop * np.cos(q * 7 + a) * q], 1)
        r = rng.uniform(0.008, 0.024)
        o = tube("hang", path, [r * 1.8, r * 1.1, r * 0.8, r * 0.5, 0.002], 4, 0.16, bark(k, 0.2), 1.0, k)
        set_mask(o, np.clip((top - points(o)[:, 1]) / 2.6, 0, 1) ** 1.3)
        thin.append(o)


# --- bones ---------------------------------------------------------------------
bones = []


def bone(a, b, r, seed=0):
    """A long bone with a knob at each end."""
    a, b = np.array(a, float), np.array(b, float)
    size = np.linalg.norm(b - a)
    mid = (a + b) / 2 + np.random.default_rng(seed).normal(0, 0.03, 3) * size
    knob = lambda t, s, p: (0.62 + 0.55 * np.exp(-((min(s, size - s) / (1.7 * r)) ** 2)) * (1 + 0.35 * np.cos(2 * t))) * (1 + 0.06 * noise(p, 20, seed))
    bones.append(tube("bone", [a, mid, b], [r, r, r], 9, max(0.03, size / 18), knob, 1, seed))


def rib(at, radius, height, side, lean, seed):
    t = np.linspace(0.1, 2.5, 9)
    path = np.stack([lean * np.sin(t) * 0.35 + 0 * t, height * (0.5 + 0.5 * np.cos(t)), side * radius * np.sin(t) ** 0.8], 1) + at
    r = np.random.default_rng(seed)
    if r.uniform() < 0.25:
        path = path[: r.integers(5, 8)]
    bones.append(tube("rib", path, [0.045, 0.05, 0.042, 0.036, 0.018], 7, 0.13, lambda a, s, p: 1 + 0.12 * noise(p, 9, seed) + 0.25 * np.cos(2 * a), 1, seed))


# Something larger than any wolf died here long ago.
spine = np.array([(3.0, 0.2, -3.0), (3.5, 0.95, -3.35), (4.3, 1.32, -3.6), (5.2, 1.22, -3.75), (6.0, 0.7, -3.7)])
line, _ = spline(spine, 15)
for i, c in enumerate(line):
    d = line[min(i + 1, 14)] - line[max(i - 1, 0)]
    a = math.atan2(-d[2], d[0])
    size = 0.1 + 0.05 * math.sin(math.pi * i / 14)
    v = lathe("vertebra", [(0, -0.1), (0.8, -0.09), (0.62, 0), (0.8, 0.09), (0, 0.1)], 9)
    bones.append(settle(v, c, (0, a, math.pi / 2 + math.atan2(d[1], math.hypot(d[0], d[2]))), size * 1.05))
    bones.append(tube("fin", [c, c + np.array([0.03, size * 1.3, 0]), c + np.array([0.08, size * 2.5, 0])], [size * 0.32, size * 0.24, size * 0.1], 6, 0.06))
    if 2 <= i <= 11:
        tall = c[1] - lie(np.array([c[0]]), np.array([c[2]]))[0] + 0.12
        for side in (-1, 1):
            rib(c - np.array([0, tall, 0]) + np.array([0, 0.02, 0]), 0.34 + 0.34 * math.sin(math.pi * (i - 1) / 12), tall, side, 0.5, 60 + i * 2 + side)


def skull(at, size, turn, seed=0):
    """The skull of a long-jawed beast."""
    parts = []
    for c, s in (((0, 0.3, -0.32), (0.27, 0.25, 0.34)), ((0, 0.25, 0.02), (0.22, 0.17, 0.26)), ((0, 0.2, 0.36), (0.14, 0.115, 0.42)), ((-0.2, 0.2, -0.1), (0.09, 0.05, 0.3)), ((0.2, 0.2, -0.1), (0.09, 0.05, 0.3)), ((0, 0.46, -0.45), (0.045, 0.1, 0.26))):
        parts.append(room(c, s))
    o = join("skull", parts)
    select([o])
    m = o.modifiers.new("Melt", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.028
    bpy.ops.object.modifier_apply(modifier="Melt")
    m = o.modifiers.new("Soft", "SMOOTH")
    m.factor, m.iterations = 0.5, 4
    bpy.ops.object.modifier_apply(modifier="Soft")
    p, n = points(o), normals(o)
    for c, r, d in (((-0.17, 0.33, 0.1), 0.1, 0.15), ((0.17, 0.33, 0.1), 0.1, 0.15), ((-0.05, 0.27, 0.74), 0.055, 0.12), ((0.05, 0.27, 0.74), 0.055, 0.12), ((-0.24, 0.27, -0.2), 0.09, 0.05), ((0.24, 0.27, -0.2), 0.09, 0.05)):
        w = np.exp(-((np.linalg.norm(p - c, axis=1) / r) ** 4))
        p -= n * (w * d)[:, None]
    p += n * (0.012 * fbm(p, 7, 3, seed))[:, None]
    move(o, p)
    decimate(o, 0.4)
    out = [o]
    for side in (-1, 1):
        for i in range(8):
            z = 0.66 - i * 0.085
            long = 0.2 if i == 1 else 0.075
            x = side * (0.06 + 0.012 * i + (0.02 if i > 1 else 0))
            out.append(tube("tooth", [(x, 0.13, z), (x * 1.08, 0.13 - long * 0.5, z + 0.01), (x * 1.02, 0.13 - long, z - 0.03)], [0.026, 0.021, 0.004], 6, 0.04))
    return [settle(b, at, turn, size) for b in out]


bones += skull((2.35, 0.02, -2.72), 0.86, (0.1, -0.75, 0.1), 3)
bones += skull((-4.6, 0.12, -2.6), 0.42, (0.05, 0.9, -0.1), 5)
bones += skull((-0.3, 0.12, -4.6), 0.36, (0.0, 0.3, 0.35), 8)
for k in range(26):
    # Gnawed leftovers, kept behind and beside the fight.
    if k < 16:
        x, z = rng.uniform(-4.6, 5.0), rng.uniform(-4.4, -2.05)
    else:
        x, z = rng.choice([-1, 1]) * rng.uniform(4.7, 5.6), rng.uniform(-1.6, 1.8)
    a, size = rng.uniform(0, math.tau), rng.uniform(0.22, 0.6)
    y = lie(np.array([x]), np.array([z]))[0] + 0.03
    bone((x, y, z), (x + size * math.cos(a), y + rng.uniform(-0.01, 0.05), z + size * math.sin(a)), rng.uniform(0.022, 0.042), 100 + k)
bone_mat = surface("OldBone", "bone", "b3a283", shade="4a3a28", light="e3d8bd", wear=0.5, scale=2.2)

# --- stones, grass and mushrooms -------------------------------------------------
stones = []
for k in range(58):
    if k < 24:
        x, z, s = rng.uniform(-5.5, 5.5), rng.uniform(-6, -2.0), rng.uniform(0.04, 0.2)
    elif k < 44:
        x, z, s = rng.choice([-1, 1]) * rng.uniform(4.7, 6.8), rng.uniform(-3, 2.6), rng.uniform(0.05, 0.3)
    else:
        x, z, s = rng.uniform(-5, 7), rng.uniform(-19, -8), rng.uniform(0.15, 0.6)
    y = lie(np.array([x]), np.array([z]))[0]
    stones.append(boulder("stone", (x, y + s * 0.2, z), (s, s * 0.7, s * 0.85), 300 + k, 8, 3 if s > 0.17 else 2))
stones = join("stones", stones)
set_mask(stones, smooth(0.2, 0.7, normals(stones)[:, 1]) * smooth(-0.3, 0.3, fbm(points(stones), 1.1, 2, 4)))

blades, faces, tip = [], [], []
for k in range(340):
    # Grass and ferns grow where the moon reaches the ground.
    if k < 170:
        x, z = rng.normal(-1.2, 1.25), rng.normal(-3.4, 0.62)
        if z > -2.0:
            continue
    elif k < 240:
        side = rng.choice([-1, 1])
        x, z = side * rng.uniform(4.8, 6.2), rng.uniform(-2.5, 2.6)
    else:
        x, z = rng.normal(2.6, 2.4), rng.normal(-14.5, 2.2)
    y = lie(np.array([x]), np.array([z]))[0] - 0.02
    far = z < -8
    for _ in range(5 if far else 6):
        a, tall = rng.uniform(0, math.tau), rng.uniform(0.12, 0.42) * (1.5 if far else 1)
        w, bend = rng.uniform(0.007, 0.014) * (2.2 if far else 1), rng.uniform(0.15, 0.7) * tall
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        foot = np.array([x, y, z]) + rng.normal(0, 0.05, 3) * [1, 0, 1]
        i = len(blades)
        for f in (0, 0.45, 0.8):
            c = foot + d * bend * f**2 + np.array([0, tall * f, 0])
            blades += [c - s * w * (1.1 - f), c + s * w * (1.1 - f)]
            tip += [f, f]
        blades.append(foot + d * bend + np.array([0, tall * 0.95, 0]))
        tip.append(1)
        faces += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 5, i + 4), (i + 4, i + 5, i + 6)]
grass = model("grass", blades, faces, np.array(tip) * 0.35)

caps = []
for cx, cz, count in ((-2.9, -3.7, 6), (-0.2, -4.0, 4), (5.3, -2.5, 6), (-5.0, -0.9, 5), (1.2, -5.2, 4), (5.2, 1.6, 4)):
    for k in range(count):
        x, z = cx + rng.normal(0, 0.2), cz + rng.normal(0, 0.14)
        s = rng.uniform(0.35, 1.0)
        y = lie(np.array([x]), np.array([z]))[0]
        m = lathe("mushroom", [(0.02, -0.02), (0.016, 0.06), (0.014, 0.11), (0.05, 0.103), (0.068, 0.108), (0.06, 0.135), (0.035, 0.155), (0, 0.162)], 10, dent=0.12, seed=k)
        caps.append(settle(m, (x, y, z), (rng.normal(0, 0.15), 0, rng.normal(0, 0.15)), s * 1.3))
cap_mat = surface("Mushroom", "skin", "c9b79a", shade="6d5642", light="efe4cc", wear=0.4, scale=8)

# --- camp ------------------------------------------------------------------------
wood = surface("Log", "wood", "5d4631", wear=0.7, scale=3)
cut = surface("Cut", "wood", "a5855c", shade="6a4d31", wear=0.4, scale=5)
fur = surface("Fur", "fur", "6d5b49", light="a8957c", wear=0.6, scale=2)
hide = surface("Hide", "leather", "553622", wear=0.8, scale=4)
canvas = surface("Canvas", "cloth", "66683f", wear=0.6, scale=3, height=0.5)
iron = surface("Iron", "iron", "3b3a3d", wear=0.8, scale=4)
char = surface("Char", "wood", "241c19", light="6b5a50", wear=0.6, scale=4)
stone_ = surface("CampStone", "stone", "57514a", light="8d877c", wear=0.6, scale=3)


def seat(at, turn, size, seed):
    log = tube("Seat", [(-size / 2, 0.19, 0), (0, 0.2, 0.015), (size / 2, 0.19, 0)], [0.2, 0.19, 0.205], 18, 0.1, bark(seed, 0.12), 1, seed, caps=False)
    ends = [lathe("End", [(0.19, 0), (0.1, 0.01), (0, 0.012)], 18, (k * size / 2, 0.19, 0), (0, 0, -k * math.pi / 2)) for k in (-1, 1)]
    return [settle(log, at, (0, turn, 0))], [settle(o, at, (0, turn, 0)) for o in ends]


seats, ends = [], []
for at, turn, size, seed in (((-1.95, 0, 0.15), 1.35, 1.0, 1), ((1.95, 0, 0.1), 1.75, 0.95, 2), ((0.05, 0, -1.6), 0.05, 1.25, 3)):
    a, b = seat(at, turn, size, seed)
    seats += a
    ends += b
stack, stack_ends = [], []
for k, (y, z) in enumerate([(0.07, 0), (0.07, 0.15), (0.07, 0.3), (0.19, 0.08), (0.19, 0.22), (0.31, 0.15)]):
    stack.append(settle(tube("Billet", [(-0.26, 0, 0), (0, 0.006, 0), (0.26, 0, 0)], [0.07, 0.068, 0.07], 9, 0.13, bark(k, 0.16), 1, k, caps=False), (2.45, y, -1.35 + z), (0, 0.12, 0)))
    stack_ends += [settle(lathe("End", [(0.066, 0), (0, 0.004)], 9, (s * 0.26, 0, 0), (0, 0, -s * math.pi / 2)), (2.45, y, -1.35 + z), (0, 0.12, 0)) for s in (-1, 1)]
ring = [boulder("Ring", (0.47 * math.cos(a), 0.06, 0.47 * math.sin(a)), (0.13, 0.1, 0.1), 200 + i, 8, 3, 0.04) for i, a in enumerate(np.linspace(0, math.tau, 11, endpoint=False))]
fuel = logs((0, 0, 0), 6, seed=4)
poles, knot, pot = kettle((0, 0, 0), 0.5)
rolls, bands = bedroll((-1.45, 0, -1.5), 0.45)
rolls2, bands2 = bedroll((1.5, 0, -1.62), -0.35, 6)
bag, strap, buckle = pack((-2.45, 0, -0.85), 0.7)


def pelt(at, turn, seed):
    """A hide thrown on the ground to sleep on."""
    def shape(u, v):
        a, r = u * math.tau, v
        wide = 1 + 0.16 * np.cos(4 * a + 0.6) + 0.07 * noise(np.stack([np.cos(a), np.sin(a), 0 * a], 1), 2.4, seed)
        x, z = 0.72 * r * wide * np.cos(a), 0.46 * r * wide * np.sin(a)
        y = 0.045 * (1 - r**4) + 0.016 * noise(np.stack([x, 0 * x, z], 1), 6, seed) * (1 - r) + 0.004
        return np.stack([x, y, z], 1)

    o = grid("Pelt", 33, 9, lambda u, v: shape(1 - u, v))
    return settle(o, at, (0, turn, 0))


pelts = [pelt((-1.15, 0, -1.35), 0.4, 1), pelt((1.2, 0, -1.4), -0.3, 2)]
paired = lambda mat, *lists: [(o, mat) for objs in lists for o in objs]
made = props(
    {
        "bones": paired(bone_mat, bones) + paired(cap_mat, caps),
        "camp": paired(stone_, ring)
        + paired(char, fuel)
        + paired(wood, poles, seats, stack)
        + paired(cut, ends, stack_ends)
        + paired(hide, knot, strap, bands, bands2)
        + paired(iron, pot, buckle)
        + paired(canvas, bag)
        + paired(fur, rolls, rolls2, pelts),
    },
    "relics",
    768,
)
bones, camp = made["bones"], made["camp"]
for o in (bones, camp):
    if "mask" not in o.data.attributes:
        o.data.attributes.new("mask", "FLOAT", "POINT")

roots = join("roots", roots)
hang = join("hang", thin)
p = points(roots)
set_mask(roots, smooth(-0.25, 0.35, fbm(p, 0.8, 3, 7) + 0.25 * smooth(2.5, 0.2, p[:, 1])))
tiles = [
    tile("soil", "brown_mud_02", "5f4b38", "271d18", "98805f", keep=0.3, contrast=1.0, bump=1.3),
    tile("moss", "brown_mud_leaves_01", "4f4a2c", "211c14", "8d8a55", size=512, keep=0.6, contrast=1.0, bump=1.0),
    tile("bark", "bark_willow_02", "6b5642", "271d18", "b39c7c", size=768, keep=0.25, contrast=1.05, bump=1.2),
]
for o in (roots, hang):
    paint(o, tiles[2].data.materials[0])

# --- light -------------------------------------------------------------------------
hidden = [camp, *tiles]
for o in hidden:
    o.hide_render = True
moon = (0.5, 0.72, 1.0)
lamp("SPOT", (-2.05, 11, -3.95), moon, 9000, 0.45, (-1.05, 0, -3.1), 0.42)
lamp("SPOT", (3.1, 17, -16.4), moon, 30000, 0.8, (2.4, 0, -15.6), 0.5)
lamp("AREA", (-1.75, 8.2, -3.8), moon, 260, 1.4, (-1.3, 0, -3.3))
lamp("AREA", (2.9, 12.6, -16.2), moon, 2200, 3.2, (2.5, 0, -16))
# A little light spills in from behind the camera.
lamp("AREA", (-3, 5.5, 9), (0.8, 0.82, 0.92), 620, 6, (0, 0.8, -4))
world = [den, earth, roots, hang, bones, stones, grass]
albedo = dict(den=(0.3, 0.22, 0.15), earth=(0.26, 0.21, 0.13), roots=(0.34, 0.26, 0.18), hang=(0.3, 0.24, 0.17), bones=(0.6, 0.52, 0.4), stones=(0.3, 0.27, 0.23), grass=(0.2, 0.26, 0.1))
illuminate(world, albedo, ambient=(0.034, 0.036, 0.046), samples=768, bounces=8)
for o in hidden:
    o.hide_render = False
cull([den, roots, earth, stones, bones])
deliver("areas/1", [*world, camp, *tiles])
