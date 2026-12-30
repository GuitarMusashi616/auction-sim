"""Shared tools for the underground areas (models/area_0.py to area_2.py).

Positions here use the game's axes: x right, y up, z toward the camera. They turn
into Blender's axes when a mesh is made. Large surfaces carry light baked into the
vertex color, with a paint mask in alpha, and take their detail from tiling
textures. Small props share one painted and baked texture.
"""

import bpy, math, os
import numpy as np
from paint import OUT, SOURCES, bake, paint, rgb, select, surface, unwrap

# Baked light is stored as the square root of light / RANGE. areas/cavern.js undoes it.
RANGE = 4.0


# --- noise ---------------------------------------------------------------------
def _hash(i, seed):
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 1440662683 + seed * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(p, scale=1.0, seed=0):
    """Smooth value noise from -1 to 1 at an array of points."""
    p = np.asarray(p, float) * scale
    base = np.floor(p).astype(np.int64)
    f = p - base
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = np.abs(1 - dx - f[..., 0]) * np.abs(1 - dy - f[..., 1]) * np.abs(1 - dz - f[..., 2])
                out = out + w * _hash(base + np.array([dx, dy, dz]), seed)
    return out * 2 - 1


def fbm(p, scale=1.0, octaves=4, seed=0):
    out, amp, total = 0, 1.0, 0
    for i in range(octaves):
        out = out + amp * noise(p, scale * 2**i, seed + i * 17)
        total += amp
        amp *= 0.5
    return out / total


def ridge(p, scale=1.0, octaves=4, seed=0):
    out, amp, total = 0, 1.0, 0
    for i in range(octaves):
        out = out + amp * (1 - 2 * np.abs(noise(p, scale * 2**i, seed + i * 17)))
        total += amp
        amp *= 0.5
    return out / total


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- meshes --------------------------------------------------------------------
def model(name, verts, faces, mask=None, uv=None, flat=False, weld=0.0):
    """Verts in game axes. Mask is one value per vertex, uv one pair per vertex."""
    verts = np.asarray(verts, float).reshape(-1, 3)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.stack([verts[:, 0], -verts[:, 2], verts[:, 1]], 1).tolist(), [], [list(map(int, f)) for f in faces])
    if uv is not None:
        uv = np.asarray(uv, float)
        loops = np.empty(len(mesh.loops), int)
        mesh.loops.foreach_get("vertex_index", loops)
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[loops].ravel())
    layer = mesh.attributes.new("mask", "FLOAT", "POINT")
    if mask is not None:
        layer.data.foreach_set("value", np.broadcast_to(np.asarray(mask, float), (len(verts),)).copy())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if weld:
        select([obj])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=weld)
        bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("use_smooth", [not flat] * len(mesh.polygons))
    return obj


def points(obj):
    """Vertex positions in game axes."""
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(obj.matrix_world)
    co = co @ m[:3, :3].T + m[:3, 3]
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)


def move(obj, p):
    """Sets vertex positions in game axes. The object must have no transform."""
    p = np.asarray(p, float)
    obj.data.vertices.foreach_set("co", np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1).ravel())
    obj.data.update()


def normals(obj):
    n = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    return np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)


def set_mask(obj, values, key="mask"):
    layer = obj.data.attributes.get(key) or obj.data.attributes.new(key, "FLOAT", "POINT")
    layer.data.foreach_set("value", np.asarray(values, float))


def join(name, objs):
    select(objs)
    bpy.ops.object.join()
    out = bpy.context.object
    out.name = out.data.name = name
    return out


def decimate(obj, ratio):
    mod = obj.modifiers.new("Thin", "DECIMATE")
    mod.ratio = ratio
    select([obj])
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def grid(name, nx, nz, shape, uv=None, wrap=False):
    """A sheet of nx by nz points. Shape turns arrays u, v from 0 to 1 into points."""
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
    p = shape(u.ravel(), v.ravel())
    faces = [
        (j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1)
        for j in range(nz - 1)
        for i in range(nx - 1)
    ]
    return model(name, p, faces, uv=uv(u.ravel(), v.ravel()) if uv else None)


def boulder(name, at, size, seed=0, cuts=9, detail=4, rough=0.06):
    """A rock with broken faces: a ball cut by planes, then worn by noise."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    ball = bpy.context.object
    p = points(ball)
    faces = [tuple(f.vertices) for f in ball.data.polygons]
    bpy.data.objects.remove(ball)
    rng = np.random.default_rng(seed)
    for _ in range(cuts):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        depth = rng.uniform(0.5, 0.86)
        over = p @ d - depth
        p = p - np.outer(np.where(over > 0, over * 0.94, 0), d)
    d = p / np.linalg.norm(p, axis=1)[:, None]
    p = p + d * (rough * fbm(p, 2.6, 4, seed) + rough * 0.8 * ridge(p, 1.4, 3, seed + 5))[:, None]
    a = rng.uniform(0, math.tau)
    turn = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    p = (p * np.asarray(size)) @ turn.T + np.asarray(at)
    # Faces run the other way once y and z trade places.
    return model(name, p, faces)


def spline(path, count):
    """Even samples along a smooth curve through the given points."""
    path = np.asarray(path, float)
    ext = np.vstack([2 * path[0] - path[1], path, 2 * path[-1] - path[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1 : i + 3]
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    out = np.vstack([*out, path[-1:]])
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    at = np.linspace(0, length[-1], count)
    return np.stack([np.interp(at, length, out[:, k]) for k in range(3)], 1), length[-1]


def tube(name, path, radius, around=12, step=0.18, shape=None, tile=1.2, seed=0, mask=0.0, caps=True):
    """A limb along a path. Radius is a list spread over its length. Shape(angle, s, p)
    scales the radius, so roots can be fluted and ropes twisted."""
    _, length = spline(path, 2)
    n = max(3, int(length / step) + 1)
    c, length = spline(path, n)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radius)), radius)
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    side = np.cross(t[0], [0.31, 0.2, 0.93])
    side /= np.linalg.norm(side)
    verts, uv = [], []
    turns = max(1, round(math.tau * r.max() / tile))
    for i in range(n):
        side = side - t[i] * (side @ t[i])
        side /= np.linalg.norm(side)
        other = np.cross(t[i], side)
        a = np.linspace(0, math.tau, around + 1)
        ring = c[i] + r[i] * (np.outer(np.cos(a), side) + np.outer(np.sin(a), other))
        s = i / (n - 1) * length
        if shape is not None:
            k = shape(a, s, ring)
            k[-1] = k[0]
            ring = c[i] + (ring - c[i]) * k[:, None]
        verts.append(ring)
        uv.append(np.stack([a / math.tau * turns, np.full(around + 1, s / tile)], 1))
    w = around + 1
    faces = [
        (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(n - 1) for j in range(around)
    ]
    verts, uv = np.vstack(verts), np.vstack(uv)
    if caps:
        for i in (0, n - 1):
            k = len(verts)
            verts = np.vstack([verts, c[i][None] + t[i] * r[i] * (0.35 if i else -0.35)])
            uv = np.vstack([uv, uv[i * w][None]])
            ring = [(i * w + j, i * w + j + 1, k) for j in range(around)]
            faces += [f[::-1] for f in ring] if i == 0 else ring
    return model(name, verts, faces, mask=mask, uv=uv)


def block(name, at, size, bevel=0.02, turn=(0, 0, 0), wear=0.0, cuts=0, seed=0):
    """A worn box in game axes. Turn is in radians about x, y and z."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    obj.scale = (size[0], size[2], size[1])
    bpy.ops.object.transform_apply(scale=True)
    if cuts:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.subdivide(number_cuts=cuts)
        bpy.ops.object.mode_set(mode="OBJECT")
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
        bpy.ops.object.modifier_apply(modifier="Bevel")
    if wear:
        p = points(obj)
        p += normals(obj) * (wear * fbm(p + seed * 7.3, 3.5, 3, seed))[:, None]
        move(obj, p)
    return settle(obj, at, turn)


def settle(obj, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Turns, scales and moves a mesh for good."""
    p = points(obj) * size
    for axis, angle in enumerate(turn):
        c, s = math.cos(angle), math.sin(angle)
        i, j = [(1, 2), (2, 0), (0, 1)][axis]
        q = p.copy()
        q[:, i] = c * p[:, i] - s * p[:, j]
        q[:, j] = s * p[:, i] + c * p[:, j]
        p = q
    move(obj, p + np.asarray(at))
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    if "mask" not in obj.data.attributes:
        obj.data.attributes.new("mask", "FLOAT", "POINT")
    return obj


def lathe(name, profile, around=20, at=(0, 0, 0), turn=(0, 0, 0), dent=0.0, seed=0):
    """Turns a list of (radius, height) around the y axis."""
    verts, faces = [], []
    for r, y in profile:
        a = np.arange(around) / around * math.tau
        verts.append(np.stack([r * np.cos(a), np.full(around, y), r * np.sin(a)], 1))
    verts = np.vstack(verts)
    for i in range(len(profile) - 1):
        for j in range(around):
            k = (j + 1) % around
            faces.append((i * around + j, (i + 1) * around + j, (i + 1) * around + k, i * around + k))
    if dent:
        verts = verts * (1 + dent * noise(verts, 3.0, seed))[:, None]
    return settle(model(name, verts, faces, weld=0.0005), at, turn)


def copies(obj, places):
    """Joined copies at (position, turn, size)."""
    out = []
    for at, turn, size in places:
        o = obj.copy()
        o.data = obj.data.copy()
        bpy.context.scene.collection.objects.link(o)
        out.append(settle(o, at, turn, size))
    bpy.data.objects.remove(obj)
    return out


# --- tiling textures -----------------------------------------------------------
def read(path, size):
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    image.scale(size, size)
    px = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(size, size, 4)[..., :3].astype(float)


def blur(a, r):
    """Box blur that wraps around, so tiles stay seamless."""
    for axis in (0, 1):
        pad = np.concatenate([a.take(range(-r - 1, 0), axis), a, a.take(range(0, r), axis)], axis)
        c = np.cumsum(pad, axis)
        n = a.shape[axis]
        a = (c.take(range(2 * r + 1, 2 * r + 1 + n), axis) - c.take(range(0, n), axis)) / (2 * r + 1)
    return a


def brushed(a, r=3):
    """Kuwahara filter: flattens grain into strokes and keeps edges, like paint."""
    mean, square = blur(a, r // 2 + 1), blur((a**2).sum(-1, keepdims=True), r // 2 + 1)
    var = square - (mean**2).sum(-1, keepdims=True)
    best, low = None, None
    for dy in (-r, r):
        for dx in (-r, r):
            m, v = np.roll(mean, (dy, dx), (0, 1)), np.roll(var, (dy, dx), (0, 1))
            if best is None:
                best, low = m, v
            else:
                pick = v < low
                best, low = np.where(pick, m, best), np.where(pick, v, low)
    return best


def tile(name, source, tint, shade, light, size=1024, keep=0.35, contrast=1.0, bump=1.0, stroke=3):
    """Turns a CC0 photo texture into a painted tile: a color map, and a normal map
    with roughness in its blue channel. Tint, shade and light are hex colors."""
    at = os.path.join(SOURCES, "textures", source)
    color = read(os.path.join(at, "diff.jpg"), size)
    normal = read(os.path.join(at, "nor_gl.jpg"), size) * 2 - 1
    # Fine grain in the relief looks like noise and costs more than it gives.
    normal = 0.65 * brushed(normal, 1) + 0.35 * blur(normal, 1)
    rough = blur(read(os.path.join(at, "rough.jpg"), size), 2)[..., 0]
    flat = brushed(color, stroke)
    color = flat + 0.45 * (color - blur(color, 3))
    lum = color @ np.array([0.3, 0.6, 0.1])
    # Even out broad stains so repeats do not show, then grade from shade to light.
    lum = lum - 0.7 * (blur(lum[..., None], 90)[..., 0] - lum.mean())
    v = np.clip(0.5 + contrast * 0.21 * (lum - lum.mean()) / lum.std(), 0, 1)
    srgb = lambda c: np.array([int(c[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    a, b, c = srgb(shade), srgb(tint), srgb(light)
    t = v[..., None]
    graded = np.where(t < 0.5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1))
    hue = color / np.maximum(lum[..., None], 0.02)
    hue = hue / hue.reshape(-1, 3).mean(0)
    graded = graded * (1 + keep * (np.clip(hue, 0.4, 2) - 1))
    xy = np.clip(normal[..., :2] * bump, -0.95, 0.95)
    maps = {"color": graded, "normal": np.dstack([xy * 0.5 + 0.5, np.clip(rough, 0, 1)])}
    mat = bpy.data.materials.new("tile_" + name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    for label, data in maps.items():
        image = bpy.data.images.new(f"{name}_{label}", size, size, alpha=False)
        image.colorspace_settings.name = "sRGB" if label == "color" else "Non-Color"
        image.pixels.foreach_set(np.dstack([np.clip(data, 0, 1), np.ones((size, size))]).astype(np.float32).ravel())
        image.pack()
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        if label == "color":
            mat.node_tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        else:
            turn = mat.node_tree.nodes.new("ShaderNodeNormalMap")
            mat.node_tree.links.new(node.outputs[0], turn.inputs["Color"])
            mat.node_tree.links.new(turn.outputs[0], shader.inputs["Normal"])
    # A tiny triangle far below the floor carries the textures into the file.
    holder = model("tile_" + name, [(0, -9, 0), (0.01, -9, 0), (0, -9, 0.01)], [(0, 1, 2)], uv=[(0, 0), (1, 0), (0, 1)])
    holder.data.materials.append(mat)
    return holder


# --- baked light ---------------------------------------------------------------
def matte(name, color, glow=None, power=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 1
    shader.inputs["Specular IOR Level"].default_value = 0
    if glow:
        shader.inputs["Emission Color"].default_value = (*glow, 1)
        shader.inputs["Emission Strength"].default_value = power
    return mat


def lamp(kind, at, color, power, size=0.3, aim=None, angle=None):
    """A light for baking only. Aim is the point a spot or area light faces."""
    from mathutils import Vector

    data = bpy.data.lights.new("Bake", kind)
    data.color, data.energy = color, power
    if kind == "AREA":
        data.shape, data.size = "DISK", size
    elif kind == "SPOT":
        data.shadow_soft_size, data.spot_size, data.spot_blend = size, angle or 0.6, 0.5
    elif kind != "SUN":
        data.shadow_soft_size = size
    obj = bpy.data.objects.new("Bake", data)
    bpy.context.scene.collection.objects.link(obj)
    spot = Vector((at[0], -at[2], at[1]))
    obj.location = spot
    if aim is not None:
        obj.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - spot).to_track_quat("-Z", "Y").to_euler()
    return obj


def illuminate(objs, albedo, ambient=(0.01, 0.01, 0.012), samples=512, gain=1.0, bounces=6, edge=0.5):
    """Bakes the light falling on every vertex, with bounces, into the vertex color.
    Albedo maps a mesh name to its bounce color. Meshes keep their materials. Edge is
    how much brighter worn corners are painted, and how much darker creases."""
    scene = bpy.context.scene
    world = scene.world = scene.world or bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*ambient, 1)
    scene.cycles.samples = samples
    scene.cycles.diffuse_bounces = scene.cycles.max_bounces = bounces
    scene.cycles.use_denoising = False
    kept = {}
    for o in objs:
        kept[o] = list(o.data.materials), [p.material_index for p in o.data.polygons]
        paint(o, matte("Bounce", albedo.get(o.name, (0.2, 0.2, 0.2))))
        layer = o.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
        o.data.color_attributes.active_color = layer
        o.data.color_attributes.render_color_index = o.data.color_attributes.active_color_index
    for o in objs:
        select([o])
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
    for o in objs:
        mesh = o.data
        n = len(mesh.vertices)
        light = np.empty(n * 4)
        mesh.attributes["Light"].data.foreach_get("color", light)
        light = light.reshape(n, 4)[:, :3] * gain
        # Average with neighbors to hide what noise is left.
        edges = np.empty(len(mesh.edges) * 2, int)
        mesh.edges.foreach_get("vertices", edges)
        edges = edges.reshape(-1, 2)
        for _ in range(2):
            total, count = light * 2, np.full(n, 2.0)
            for a, b in ((0, 1), (1, 0)):
                np.add.at(total, edges[:, a], light[edges[:, b]])
                np.add.at(count, edges[:, a], 1)
            light = total / count[:, None]
        co, nor = points(o), normals(o)
        bend, count = np.zeros(n), np.zeros(n)
        for a, b in ((0, 1), (1, 0)):
            d = co[edges[:, a]] - co[edges[:, b]]
            np.add.at(bend, edges[:, a], (d * nor[edges[:, a]]).sum(1) / np.maximum(np.linalg.norm(d, axis=1), 1e-5))
            np.add.at(count, edges[:, a], 1)
        bend = np.clip(bend / np.maximum(count, 1), -0.5, 0.5) * (0.75 + 0.5 * noise(co, 5, 77))
        light = light * np.clip(1 + edge * 2.4 * bend, 0.35, 1.9)[:, None]
        # A mesh may carry its own shade, such as columns that differ from each other.
        if "tone" in mesh.attributes:
            tone = np.empty(n)
            mesh.attributes["tone"].data.foreach_get("value", tone)
            light = light * tone[:, None]
        mask = np.empty(n)
        mesh.attributes["mask"].data.foreach_get("value", mask)
        code = np.sqrt(np.clip(light / RANGE, 0, 1))
        mesh.attributes["Light"].data.foreach_set("color", np.column_stack([code, np.clip(mask, 0, 1)]).ravel())
        print("light", o.name, n, "mean", light.mean(0).round(3), "top", np.percentile(light, 99).round(2))
        mats, index = kept[o]
        mesh.materials.clear()
        for m in mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", index)


def eyes():
    """Everywhere the player can look from: turned, tilted, zoomed and on tall screens."""
    out = []
    for back, tilts in ((6.68, (0, -0.17, 0.43)), (4.41, (0, -0.17, 0.43)), (8.9, (0, -0.17, 0.43)), (15, (0, 0.2))):
        for turn in (0, -0.52, 0.52, -0.26, 0.26):
            for tilt in tilts:
                out.append((math.sin(turn) * back, 2.15 + tilt * 6, math.cos(turn) * back))
    return out


def cull(objs, solid=None):
    """Deletes faces that cannot be seen from any place the camera may go. Neighbors
    of seen faces stay, so that places in between show no holes."""
    from mathutils.bvhtree import BVHTree

    verts, tris, owner = [], [], []
    base = 0
    for k, o in enumerate([*objs, *(solid or [])]):
        o.data.calc_loop_triangles()
        t = np.empty(len(o.data.loop_triangles) * 3, int)
        o.data.loop_triangles.foreach_get("vertices", t)
        p = points(o)
        verts.append(p)
        tris.append(t.reshape(-1, 3) + base)
        base += len(p)
    verts = np.vstack(verts)
    tree = BVHTree.FromPolygons(verts.tolist(), np.vstack(tris).tolist(), all_triangles=True)
    from mathutils import Vector

    for o in objs:
        mesh = o.data
        n = len(mesh.polygons)
        middle, normal = np.empty(n * 3), np.empty(n * 3)
        mesh.polygons.foreach_get("center", middle)
        mesh.polygons.foreach_get("normal", normal)
        middle, normal = (np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) for v in (middle.reshape(-1, 3), normal.reshape(-1, 3)))
        seen = np.zeros(n, bool)
        for eye in eyes():
            eye = np.array(eye)
            ahead = np.array([0, 1.3, 0]) - eye
            ahead /= np.linalg.norm(ahead)
            side = np.cross(ahead, [0, 1, 0])
            side /= np.linalg.norm(side)
            up = np.cross(side, ahead)
            ray = middle - eye
            z = ray @ ahead
            test = ~seen & (z > 0.2) & (np.abs(ray @ side) < z * 0.86 + 0.4) & (np.abs(ray @ up) < z * 0.42 + 0.4)
            test &= (ray * normal).sum(1) < 0.05 * np.linalg.norm(ray, axis=1)
            start = Vector(eye)
            for i in np.nonzero(test)[0]:
                d = Vector(ray[i])
                size = d.length
                hit = tree.ray_cast(start, d, size)[3]
                seen[i] = hit is None or hit > size * 0.997 - 0.02
        corners = [tuple(f.vertices) for f in mesh.polygons]
        for _ in range(2):
            touched = np.zeros(len(mesh.vertices), bool)
            for i in np.nonzero(seen)[0]:
                touched[list(corners[i])] = True
            seen = np.array([seen[i] or touched[list(c)].any() for i, c in enumerate(corners)])
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~seen)[0]], context="FACES")
        # Keep the shading of the whole mesh along the cut.
        bm.to_mesh(mesh)
        bm.free()
        print("cull", o.name, n, "to", int(seen.sum()))


def props(groups, name, size=1024):
    """Paints groups of small meshes into one texture. Groups maps a name to a list
    of (mesh, material). Returns one joined mesh for each group."""
    made = {}
    for key, parts in groups.items():
        for o, mat in parts:
            paint(o, mat)
        # One mesh for each group bakes far faster than hundreds.
        made[key] = join(key, [o for o, _ in parts])
    bake(list(made.values()), name, size)
    return made


def deliver(name, objs):
    """Writes the area with its baked light. Extra vertex data stays behind."""
    for o in objs:
        for key in [a.name for a in o.data.attributes if a.name in ("mask", "tone")]:
            o.data.attributes.remove(o.data.attributes[key])
    select(objs)
    path = os.path.join(OUT, *name.split("/")) + ".glb"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_animations=False,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_yup=True,
    )
    for o in objs:
        print(o.name, "triangles", sum(len(p.vertices) - 2 for p in o.data.polygons), "vertices", len(o.data.vertices))
    print("published", name, os.path.getsize(path))


# --- camp supplies shared by the areas -----------------------------------------
def bedroll(at, turn=0.0, seed=1):
    """A rolled blanket with two straps."""
    a = np.linspace(0, 1, 5)
    roll = tube(
        "Roll", [(-0.38, 0.13, 0), (0, 0.125, 0.01), (0.38, 0.13, 0)], [0.13, 0.135, 0.13], 18, 0.09,
        lambda t, s, p: 1 + 0.05 * noise(p, 9, seed) + 0.03 * np.sin(t * 3 + s * 5), seed=seed,
    )
    # The spiral of cloth shows at both ends.
    ends = []
    for k in (-1, 1):
        t = np.linspace(0, 5 * math.pi, 40)
        r = 0.018 + 0.1 * t / t[-1]
        path = np.stack([np.full(40, k * 0.395), 0.13 + r * np.sin(t), r * np.cos(t)], 1)
        ends.append(tube("Fold", path, [0.011], 4, 0.05, caps=False))
    straps = [lathe("Strap", [(0.128, -0.02), (0.148, -0.02), (0.148, 0.02), (0.128, 0.02)], 22, (x, 0.13, 0), (0, 0, math.pi / 2)) for x in (-0.22, 0.2)]
    return [settle(o, at, (0, turn, 0)) for o in [roll, *ends]], [settle(o, at, (0, turn, 0)) for o in straps]


def pack(at, turn=0.0, seed=2, size=1.0):
    """A canvas pack with a flap and straps."""
    def puff(name, c, s, power=4.0):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
        o = bpy.context.object
        p = points(o)
        d = np.abs(p)
        p = p / ((d**power).sum(1) ** (1 / power))[:, None]
        p = p * np.array(s) * (1 + 0.05 * fbm(p, 1.7, 3, seed))[:, None]
        p[:, 0] *= 1 + 0.16 * smooth(0.1, -0.2, p[:, 1])
        move(o, p)
        return settle(o, c)
    body = puff("Bag", (0, 0.24, 0), (0.22, 0.24, 0.14))
    flap = puff("Flap", (0, 0.4, 0.02), (0.225, 0.1, 0.15))
    pocket = puff("Pocket", (0, 0.17, 0.13), (0.14, 0.11, 0.06))
    straps = [block("Strap", (x, 0.3, 0.155), (0.03, 0.26, 0.018), 0.005) for x in (-0.09, 0.09)]
    buckles = [block("Buckle", (x, 0.26, 0.168), (0.045, 0.045, 0.014), 0.004) for x in (-0.09, 0.09)]
    place = lambda objs: [settle(o, at, (0, turn, 0), size) for o in objs]
    return place([body, flap, pocket]), place(straps), place(buckles)


def kettle(at, turn=0.0):
    """An iron pot hanging from three poles tied at the top."""
    poles = []
    for i in range(3):
        a = turn + i * math.tau / 3
        foot, top = (0.62 * math.cos(a), 0, 0.62 * math.sin(a)), (-0.08 * math.cos(a), 1.32, -0.08 * math.sin(a))
        mid = tuple((f + t) / 2 + 0.012 * (i - 1) for f, t in zip(foot, top))
        poles.append(tube("Pole", [foot, mid, top], [0.026, 0.022, 0.018], 8, 0.12, lambda t, s, p: 1 + 0.1 * noise(p, 14, 3)))
    knot = [tube("Knot", [(0.04 * math.cos(t), 1.17 + 0.012 * t / 6, 0.04 * math.sin(t)) for t in np.linspace(0, 20, 40)], [0.01], 5, 0.045)]
    pot = lathe("Pot", [(0.0, 0.5), (0.09, 0.505), (0.15, 0.54), (0.185, 0.61), (0.18, 0.69), (0.155, 0.73), (0.18, 0.75), (0.18, 0.762), (0.14, 0.755), (0.15, 0.71), (0.0, 0.7)], 24, dent=0.02)
    t = np.linspace(0, math.pi, 13)
    bail = tube("Bail", np.stack([0.175 * np.cos(t), 0.74 + 0.2 * np.sin(t), 0 * t], 1), [0.007], 6, 0.04)
    chain = tube("Chain", [(0, 0.94, 0), (0.004, 1.05, 0), (0, 1.18, 0)], [0.008], 6, 0.02, lambda a, s, p: np.full(len(a), 1 + 0.6 * math.sin(s * 160)))
    place = lambda objs: [settle(o, at) for o in objs]
    return place(poles), place(knot), place([pot, bail, chain])


def crate(at, size=(0.62, 0.44, 0.46), turn=0.0, seed=0):
    """A nailed crate with corner battens."""
    w, h, d = size
    wood, iron = [], []
    n = 3
    for i in range(n):
        y = (i + 0.5) * h / n
        for k in (-1, 1):
            wood.append(block("Board", (0, y, k * (d / 2 - 0.012)), (w - 0.01, h / n - 0.008, 0.024), 0.004, (0, 0, 0.006 * (i - 1)), 0.006, 2, seed + i))
            wood.append(block("Board", (k * (w / 2 - 0.012), y, 0), (0.024, h / n - 0.008, d - 0.05), 0.004, (0, 0, 0), 0.006, 2, seed + i + 5))
    for i in range(4):
        wood.append(block("Lid", ((i - 1.5) * w / 4, h + 0.008, 0), (w / 4 - 0.008, 0.026, d + 0.03), 0.005, (0, 0.01 * (i - 1), 0), 0.006, 2, seed + i + 9))
    for i in (-1, 1):
        for k in (-1, 1):
            wood.append(block("Batten", (i * (w / 2 - 0.035), h / 2, k * (d / 2 + 0.008)), (0.06, h, 0.024), 0.005, wear=0.006, cuts=2, seed=seed + 20))
            for y in (0.2, 0.5, 0.8):
                iron.append(lathe("Nail", [(0.011, 0), (0.009, 0.004), (0, 0.006)], 6, (i * (w / 2 - 0.035), y * h, k * (d / 2 + 0.02)), (k * math.pi / 2, 0, 0)))
    return [settle(o, at, (0, turn, 0)) for o in wood], [settle(o, at, (0, turn, 0)) for o in iron]


def logs(at, count=5, length=0.62, radius=0.05, seed=0):
    """Firewood leaning together over a fire pit."""
    out = []
    for i in range(count):
        a = i * math.tau / count + 0.3
        foot = np.array([0.31 * math.cos(a), 0.03, 0.31 * math.sin(a)])
        top = np.array([-0.05 * math.cos(a + 0.5), 0.32, -0.05 * math.sin(a + 0.5)])
        out.append(
            tube("Log", [foot, (foot + top) / 2 + 0.012, top], [radius, radius * 1.05, radius * 0.9], 10, 0.07,
                 lambda t, s, p: 1 + 0.13 * noise(p, 16, seed + i) + 0.05 * np.sin(t * 5), seed=seed + i)
        )
    return [settle(o, at) for o in out]


def coil(at, radius=0.2, turns=5, thick=0.017, turn=(0, 0, 0)):
    """A coil of rope lying flat."""
    t = np.linspace(0, turns * math.tau, turns * 20)
    wide = radius * (1 + 0.06 * np.sin(t * 0.43))
    path = np.stack([wide * np.cos(t), thick + thick * 1.6 * t / math.tau * 0.8, wide * np.sin(t)], 1)
    rope = tube("Rope", path, [thick], 6, 0.05, lambda a, s, p: 1 + 0.16 * np.abs(np.sin(a * 1.5 + s * 60)))
    return [settle(rope, at, turn)]


def basin(objs):
    """Bottom of a list of meshes, to check that props rest on the floor."""
    return min(points(o)[:, 1].min() for o in objs)
