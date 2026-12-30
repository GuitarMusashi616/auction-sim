"""Shapes and painted materials shared by the gear and icon scripts.

Everything is built in the game's hold: +Z runs along the shaft toward the blade
and -Y toward the cutting edge, so X is the flat of a blade. Shapes return lists of
objects, so an item is a sum of parts. S.q scales the segment counts, 1 for icons
and lower for the game. S.look is the state of the item: worn, sturdy or fine.
"""

import bpy, math, random
import numpy as np
from mathutils import Matrix, Vector, noise
from paint import Nodes, rgb

TAU = math.tau


class S:
    q = 1.0
    look = "fine"


_made = {}


def forget():
    _made.clear()


def n(count, least=3):
    return max(least, round(count * S.q))


# Rough and metal are glTF values. Edge is the brightness of worn corners, grain
# the relief, stroke the size of the brush and soft the radius of the edges.
KINDS = {
    "iron": dict(rough=0.46, metal=0.6, edge=0.85, grain=0.35, stroke=26, soft=0.004),
    "steel": dict(rough=0.3, metal=0.72, edge=1.0, grain=0.12, stroke=20, soft=0.003),
    "gold": dict(rough=0.32, metal=0.75, edge=0.9, grain=0.14, stroke=24, soft=0.003),
    "leather": dict(rough=0.62, metal=0.0, edge=0.55, grain=0.4, stroke=34, soft=0.005),
    "cloth": dict(rough=0.9, metal=0.0, edge=0.22, grain=0.3, stroke=16, soft=0.006),
    "silk": dict(rough=0.46, metal=0.0, edge=0.3, grain=0.08, stroke=9, soft=0.006),
    "wood": dict(rough=0.6, metal=0.0, edge=0.5, grain=0.5, stroke=16, soft=0.004),
    "bone": dict(rough=0.5, metal=0.0, edge=0.45, grain=0.3, stroke=18, soft=0.004),
    "stone": dict(rough=0.85, metal=0.0, edge=0.6, grain=0.7, stroke=22, soft=0.005),
    "gem": dict(rough=0.1, metal=0.0, edge=0.9, grain=0.0, stroke=10, soft=0.002),
    "food": dict(rough=0.55, metal=0.0, edge=0.3, grain=0.45, stroke=26, soft=0.005),
    "wet": dict(rough=0.18, metal=0.0, edge=0.4, grain=0.1, stroke=12, soft=0.004),
}


def _linear(c):
    return rgb(c)[:3]


def _mixed(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def mat(kind, color, shade=None, light=None, glow=None, pattern=None, size=1.0, wear=None, power=1.0, stretch=None):
    """A painted material. Pattern is mail, weave, twill, grid or grain and follows the
    p coordinates of the shape, in meters. Worn looks add rust, dirt and fading."""
    key = (kind, color, shade, light, glow, pattern, size, wear, power, stretch, S.look)
    if key in _made:
        return _made[key]
    k = KINDS[kind]
    metal = k["metal"] > 0.5
    worn, sturdy = S.look == "worn", S.look == "sturdy"
    base = _linear(color)
    grey = sum(base) / 3
    if worn:
        base = _mixed(_mixed(base, (grey,) * 3, 0.5), (0.13, 0.1, 0.075), 0.3)
    if sturdy:
        base = _mixed(_mixed(base, (grey,) * 3, 0.28), (0.12, 0.1, 0.085), 0.12)
    dark = _linear(shade) if shade else (base[0] * 0.26, base[1] * 0.24, base[2] * 0.36)
    bright = _linear(light) if light else tuple(min(1, v * 2.0 + 0.08) for v in base)
    if worn:
        bright = _mixed(bright, base, 0.45)
    wear = {"worn": 1.0, "sturdy": 0.6}.get(S.look, 0.3) if wear is None else wear
    m = bpy.data.materials.new(kind + color)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    nd = Nodes(tree)
    place = nd.add("TexCoord").outputs["Object"]
    if kind in ("wood", "bone") or stretch:
        # Fibers run along the shaft.
        squash = nd.add("VectorMath", i0=place, i1=(stretch or (1, 1, 0.13)))
        squash.operation = "MULTIPLY"
        place = squash.outputs[0]
    bend = nd.add("TexNoise", Vector=place, Scale=7.0, Detail=2.0)
    bent = nd.add("VectorMath", i0=place, i1=bend.outputs["Color"])
    bent.operation = "MULTIPLY_ADD"
    bent.inputs[1].default_value = (1, 1, 1)
    tree.links.new(place, bent.inputs[0])
    small = nd.add("VectorMath", i0=bend.outputs["Color"], i1=(0.06, 0.06, 0.06))
    small.operation = "MULTIPLY"
    tree.links.new(small.outputs[0], bent.inputs[2])
    strokes = nd.add("TexNoise", Vector=bent.outputs[0], Scale=float(k["stroke"]), Detail=4.0, Roughness=0.6).outputs[0]
    broad = nd.add("TexNoise", Vector=place, Scale=6.0, Detail=1.0).outputs[0]
    ao = nd.add("AmbientOcclusion", Distance=0.07)
    ao.samples = 12
    cavity = nd.ramp(ao.outputs["AO"], 0.2, 0.95)
    # A rounded normal softens every corner and marks where the edges are.
    soft = nd.add("Bevel", Radius=k["soft"])
    soft.samples = 6
    geo = nd.add("NewGeometry")
    dot = nd.add("VectorMath", i0=soft.outputs[0], i1=geo.outputs["Normal"])
    dot.operation = "DOT_PRODUCT"
    edge = nd.ramp(nd.math("SUBTRACT", 1.0, dot.outputs["Value"]), 0.006, 0.12)
    edge = nd.math("MULTIPLY", nd.math("MULTIPLY", edge, nd.ramp(strokes, 0.25, 0.55)), nd.ramp(cavity, 0.35, 0.8))
    height = strokes
    tone = nd.mix(nd.ramp(strokes, 0.34, 0.68), (*dark, 1), (*base, 1))
    tone = nd.mix(0.6, (*base, 1), tone)
    tone = nd.mix(nd.math("MULTIPLY", nd.ramp(broad, 0.42, 0.7), 0.35), tone, (*bright, 1))
    if pattern:
        uv = nd.add("UVMap")
        uv.uv_map = "p"
        flat = nd.add("SeparateXYZ", Vector=uv.outputs[0])
        u, v = (nd.math("MULTIPLY", flat.outputs[i], 1 / size) for i in (0, 1))
        if pattern == "mail":
            row = nd.math("FLOOR", v)
            u = nd.math("ADD", u, nd.math("MULTIPLY", nd.math("MODULO", row, 2.0), 0.5))
            a = nd.math("SUBTRACT", nd.math("FRACT", u), 0.5)
            b = nd.math("MULTIPLY", nd.math("SUBTRACT", nd.math("FRACT", v), 0.5), 0.84)
            r = nd.math("SQRT", nd.math("ADD", nd.math("MULTIPLY", a, a), nd.math("MULTIPLY", b, b)))
            relief = nd.math("SUBTRACT", 1.0, nd.ramp(nd.math("ABSOLUTE", nd.math("SUBTRACT", r, 0.38)), 0.05, 0.16))
        elif pattern == "grid":
            a, b = (nd.ramp(nd.math("ABSOLUTE", nd.math("SUBTRACT", nd.math("FRACT", x), 0.5)), 0.5, 0.42) for x in (u, v))
            relief = nd.math("MULTIPLY", a, b)
        else:
            if pattern == "twill":
                v = nd.math("ADD", v, u)
            a, b = (nd.math("ADD", nd.math("MULTIPLY", nd.math("SINE", nd.math("MULTIPLY", x, TAU)), 0.5), 0.5) for x in (u, v))
            relief = nd.math("MAXIMUM", a, b) if pattern == "weave" else b
        deep = {"mail": 0.95, "grid": 0.75}.get(pattern, 0.2)
        tone = nd.mix(nd.math("MULTIPLY", nd.math("SUBTRACT", 1.0, relief), deep), tone, (*(x * 0.35 for x in dark), 1))
        tone = nd.mix(nd.math("MULTIPLY", nd.ramp(relief, 0.75, 1.0), 0.3 if pattern in ("mail", "grid") else 0.1), tone, (*bright, 1))
        height = nd.math("ADD", nd.math("MULTIPLY", strokes, 0.25), relief)
    tone = nd.mix(nd.math("SUBTRACT", 1.0, cavity), tone, (*(x * 0.7 for x in dark), 1))
    tone = nd.mix(nd.math("MULTIPLY", edge, min(1, k["edge"] * (0.7 + 0.5 * wear))), tone, (*bright, 1))
    rough = nd.math("ADD", k["rough"], nd.math("MULTIPLY", nd.math("SUBTRACT", strokes, 0.5), 0.35))
    metalness = k["metal"]
    if metal and (worn or sturdy):
        spots = nd.add("TexNoise", Vector=place, Scale=17.0, Detail=6.0, Roughness=0.7).outputs[0]
        spots = nd.math("ADD", spots, nd.math("MULTIPLY", nd.math("SUBTRACT", 1.0, cavity), 0.3))
        rust = nd.ramp(spots, 0.5, 0.66) if worn else nd.ramp(spots, 0.6, 0.76)
        rust = nd.math("MULTIPLY", rust, 0.85 if worn else 0.5)
        flakes = nd.mix(nd.ramp(strokes, 0.35, 0.65), (0.045, 0.018, 0.009, 1), (0.23, 0.085, 0.028, 1))
        tone = nd.mix(rust, tone, flakes)
        rough = nd.math("ADD", rough, nd.math("MULTIPLY", rust, 0.45))
        metalness = nd.math("MULTIPLY", k["metal"], nd.math("SUBTRACT", 1.0, rust))
    elif worn and kind != "gem":
        stains = nd.add("TexNoise", Vector=place, Scale=11.0, Detail=5.0, Roughness=0.7).outputs[0]
        tone = nd.mix(nd.math("MULTIPLY", nd.ramp(stains, 0.5, 0.68), 0.65), tone, (*(x * 0.6 for x in dark), 1))
    if worn or sturdy:
        rough = nd.math("ADD", rough, 0.14 if worn else 0.06)
    rough = nd.math("SUBTRACT", rough, nd.math("MULTIPLY", edge, 0.1), clamp=True)
    bump = nd.add("Bump", Strength=min(1, k["grain"] * (1.5 if worn else 1)) if not pattern else 0.75 if pattern == "mail" else 0.35, Distance=0.004, Height=height, Normal=soft.outputs[0])
    shader = nd.add("BsdfPrincipled", Base_Color=tone, Roughness=rough, Metallic=metalness, Normal=bump.outputs[0])
    out = nd.add("OutputMaterial", Surface=shader.outputs[0])
    lit = (0, 0, 0, 1)
    if glow:
        # Hot in the middle and darker toward the corners.
        heat = nd.ramp(strokes, 0.36, 0.62)
        lit = nd.mix(heat, (*(x * 0.22 for x in _linear(glow)), 1), (*_linear(glow), 1))
        tree.links.new(lit, shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = power
    if kind == "gem":
        shader.inputs["Coat Weight"].default_value = 0.6
    if kind == "silk":
        shader.inputs["Sheen Weight"].default_value = 0.5
    for label, socket in (("color", tone), ("rough", rough), ("ao", cavity), ("metal", metalness), ("glow", lit)):
        node = tree.nodes.new("NodeReroute" if isinstance(socket, bpy.types.NodeSocket) else "ShaderNodeRGB" if label == "glow" else "ShaderNodeValue")
        node.label = label
        if node.bl_idname == "NodeReroute":
            tree.links.new(socket, node.inputs[0])
        else:
            node.outputs[0].default_value = socket
    m["glow"] = glow or ""
    out.label = "out"
    shader.label = "shader"
    _made[key] = m
    return m


def glass(color, density=26.0):
    """Clear glass for icons only. The color tints what is behind it."""
    key = ("glass", color, density)
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new("glass" + color)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    nd = Nodes(tree)
    shader = nd.add("BsdfPrincipled", Base_Color=(*_linear(color), 1), Roughness=0.04, IOR=1.25)
    shader.inputs["Transmission Weight"].default_value = 1
    clear = nd.add("BsdfTransparent", Color=(*(0.55 + 0.45 * x for x in _linear(color)), 1))
    facing = nd.add("LayerWeight", Blend=0.35).outputs["Facing"]
    blend = nd.add("MixShader", i0=nd.ramp(facing, 0.15, 0.95), i1=clear.outputs[0], i2=shader.outputs[0])
    nd.add("OutputMaterial", Surface=blend.outputs[0])
    _made[key] = m
    return m


def liquid(color, light):
    """Potion filling, bright in the middle like light passing through it."""
    key = ("liquid", color, light)
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new("liquid" + color)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    nd = Nodes(tree)
    facing = nd.add("LayerWeight", Blend=0.4).outputs["Facing"]
    swirl = nd.add("TexNoise", Vector=nd.add("TexCoord").outputs["Object"], Scale=7.0, Detail=2.0, Distortion=0.8).outputs[0]
    tone = nd.mix(nd.math("MULTIPLY", nd.math("SUBTRACT", 1.0, facing), nd.ramp(swirl, 0.3, 0.85)), rgb(color), rgb(light))
    shader = nd.add("BsdfPrincipled", Base_Color=tone, Roughness=0.12)
    tree.links.new(tone, shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 0.55
    shader.inputs["Coat Weight"].default_value = 1
    nd.add("OutputMaterial", Surface=shader.outputs[0])
    _made[key] = m
    return m


# Meshes
def make(verts, faces, material, sharp=38, uv=None, picks=None, smooth=True):
    """Uv is one pair a vertex, or one a face corner. Picks chooses a material for
    each face when material is a list."""
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    layer = me.uv_layers.new(name="p")
    if uv is not None:
        uv = np.asarray(uv, float)
        loops = np.array([l.vertex_index for l in me.loops])
        flat = uv if len(uv) == len(loops) and len(uv) != len(verts) else uv[loops]
        layer.data.foreach_set("uv", flat.ravel())
    for m in material if isinstance(material, (list, tuple)) else [material]:
        me.materials.append(m)
    if picks is not None:
        me.polygons.foreach_set("material_index", picks)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
    me.update()
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    return [o]


def move(parts, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Moves the vertices themselves, so painted textures travel along. Turns are
    degrees around x, y and z."""
    size = (size,) * 3 if np.isscalar(size) else size
    m = Matrix.Translation(at)
    m = m @ (Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X"))
    m = m @ Matrix.Diagonal((*size, 1))
    for o in parts:
        o.data.transform(m)
        if size[0] * size[1] * size[2] < 0:
            o.data.flip_normals()
        o.data.update()
    return parts


def copy(parts):
    out = []
    for o in parts:
        c = bpy.data.objects.new("part", o.data.copy())
        bpy.context.scene.collection.objects.link(c)
        out.append(c)
    return out


def both(parts, axis=0):
    """The parts and their mirror image."""
    size = [1, 1, 1]
    size[axis] = -1
    return parts + move(copy(parts), size=tuple(size))


def around(parts, count, start=0, axis=2):
    out = list(parts)
    for i in range(1, count):
        turn = [0, 0, 0]
        turn[axis] = 360 * i / count
        out += move(copy(parts), turn=turn)
    if start:
        turn = [0, 0, 0]
        turn[axis] = start
        move(out, turn=turn)
    return out


def curve(points, count, closed=False):
    """A smooth line through the points, evenly spaced along its length."""
    p = np.array(points, float)
    if len(p) == 2 and not closed:
        return np.linspace(p[0], p[1], count)
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    fine = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = p[i - 1 : i + 3]
        fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    fine = np.vstack([*fine, p[-2:-1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]
    at = np.linspace(0, d[-1], count + 1 if closed else count)
    out = np.stack([np.interp(at, d, fine[:, i]) for i in range(p.shape[1])], 1)
    return out[:-1] if closed else out


def outline(*runs, step=10):
    """Joins smooth runs of points with a corner between each two. The next run
    starts where the last one ended."""
    pts = []
    for run in runs:
        got = curve(run, max(2, round(step * S.q)) if len(run) > 2 else 2)
        pts.extend(got if not pts else got[1:])
    if np.allclose(pts[0], pts[-1]):
        pts.pop()
    return np.array(pts)


def loft(rings, material, caps=True, sharp=38, uv=None, close=False, picks=None):
    rings = [np.asarray(r, float) for r in rings]
    count, m = len(rings), len(rings[0])
    verts = np.vstack(rings)
    faces, corners = [], []
    ring_u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([rings[count // 2], rings[count // 2][:1]]), axis=0), axis=1))]
    mids = np.array([r.mean(0) for r in rings])
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mids, axis=0), axis=1))]
    for i in range(count if close else count - 1):
        j = (i + 1) % count
        for a in range(m):
            b = (a + 1) % m
            faces.append((i * m + a, i * m + b, j * m + b, j * m + a))
            top = along[j] if j else along[-1] * (1 + 1 / count)
            corners += [(ring_u[a], along[i]), (ring_u[a + 1], along[i]), (ring_u[a + 1], top), (ring_u[a], top)]
    if caps and not close:
        faces += [tuple(range(m))[::-1], tuple(range((count - 1) * m, count * m))]
        corners += [(0, 0)] * (2 * m)
    return make(verts, faces, material, sharp, corners, picks)


def tube(points, radii, material, seg=12, steps=None, power=2.0, twist=0, closed=False, sharp=38, side=(1, 0, 0), ridges=0, rough=0, smooth=True, caps=True):
    """A rod along a smooth line. Radii holds a number or a pair for each of a few
    evenly spaced places. A higher power squares the section off."""
    steps = steps or n(6 * len(points), 4)
    line = curve(points, steps, closed) if smooth else np.array(points, float)
    steps = len(line)
    seg = n(seg, 5)
    r = np.array([(x, x) if np.isscalar(x) else x for x in (radii if isinstance(radii, (list, tuple)) else [radii])], float)
    at = np.linspace(0, 1, len(r)) if len(r) > 1 else np.array([0.0])
    where = np.linspace(0, 1, steps)
    r = np.stack([np.interp(where, at, r[:, i]) for i in (0, 1)], 1)
    ahead = np.gradient(line, axis=0) if not closed else np.roll(line, -1, 0) - np.roll(line, 1, 0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None] + 1e-9
    s = np.array(side, float)
    a = np.linspace(0, TAU, seg, endpoint=False)
    c = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / power)
    d = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / power)
    rings = []
    for i in range(steps):
        s = s - ahead[i] * np.dot(s, ahead[i])
        if np.linalg.norm(s) < 1e-5:
            s = np.cross(ahead[i], (0.3, 0.5, 0.8))
        s /= np.linalg.norm(s)
        t = np.cross(ahead[i], s)
        turn = math.radians(twist) * where[i]
        p, o = s * math.cos(turn) + t * math.sin(turn), t * math.cos(turn) - s * math.sin(turn)
        swell = 1 + (0.09 * math.sin(where[i] * TAU * ridges) if ridges else 0)
        ring = line[i] + (np.outer(c, p) * r[i, 0] + np.outer(d, o) * r[i, 1]) * swell
        if rough:
            ring = np.array([v + (v - line[i]) * rough * noise.noise(Vector(v * 38)) for v in ring])
        rings.append(ring)
    return loft(rings, material, caps, sharp, close=closed)


def lathe(profile, material, seg=20, squash=1.0, sharp=34, smooth=0, spin=0, axis="z", at=(0, 0, 0)):
    """Turns a profile of (radius, height) pairs around Z. Smooth resamples it."""
    p = np.array(profile, float)
    if smooth:
        p = curve(p, n(smooth, 4))
    seg = n(seg, 6)
    a = np.linspace(0, TAU, seg, endpoint=False) + math.radians(spin)
    rings = [np.stack([np.cos(a) * r, np.sin(a) * r * squash, np.full(seg, z)], 1) for r, z in p]
    got = loft(rings, material, True, sharp)
    turn = {"z": (0, 0, 0), "x": (0, 90, 0), "y": (90, 0, 0)}[axis]
    return move(got, at, turn)


def ball(r, material, at=(0, 0, 0), seg=16, squash=(1, 1, 1), rough=0, freq=18):
    rows = n(seg * 0.6, 4)
    a = np.linspace(-math.pi / 2, math.pi / 2, rows + 1)
    got = lathe([(max(1e-4, math.cos(x)), math.sin(x)) for x in a], material, seg, sharp=70)
    move(got, size=tuple(r * s for s in squash))
    if rough:
        crumple(got, rough, freq)
    return move(got, at)


def rivet(at, r, material, towards=(-1, 0, 0), flat=0.55):
    """A domed nail head facing away from the surface."""
    got = lathe([(r, 0), (r * 0.82, r * flat * 0.7), (r * 0.35, r * flat)], material, 8 if S.q < 0.8 else 12, sharp=70)
    m = Vector(towards).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for o in got:
        o.data.transform(Matrix.Translation(at) @ m)
    return got


def crumple(parts, amount, freq=18, seed=0.0, steps=2):
    """Pushes vertices along their normals with noise, for stone, wood and bread."""
    for o in parts:
        o.data.update()
        push = [v.normal.copy() for v in o.data.vertices]
        for v, normal in zip(o.data.vertices, push):
            p = v.co * freq + Vector((seed, seed * 1.7, 0))
            d = noise.noise(p)
            if steps > 1:
                d += 0.45 * noise.noise(p * 2.3)
            v.co += normal * (d * amount)
        o.data.update()
    return parts


def refine(parts, levels=1, simple=False):
    """Subdivision for organic shapes."""
    if S.q < 0.8:
        levels = max(0, levels - 1)
    for o in parts:
        if not levels:
            continue
        m = o.modifiers.new("s", "SUBSURF")
        m.levels = levels
        if simple:
            m.subdivision_type = "SIMPLE"
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        o.data = me
        me.shade_smooth()
    return parts


def plate(shape, thick, material, bevel=0.004, face=None, dome=0.0, sharp=30, at=0.0):
    """A cut sheet in the YZ plane, thick along X, with chamfered corners. Shape is a
    list of (y, z). Dome lifts the middle of both sides."""
    p = np.array(shape, float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        p = p[::-1]
    before, after = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    before /= np.linalg.norm(before, axis=1)[:, None] + 1e-9
    after /= np.linalg.norm(after, axis=1)[:, None] + 1e-9
    normal = np.stack([-(before[:, 1] + after[:, 1]), before[:, 0] + after[:, 0]], 1)
    normal /= np.linalg.norm(normal, axis=1)[:, None] + 1e-9
    lean = np.clip(np.sum(normal * np.stack([-after[:, 1], after[:, 0]], 1), 1), 0.45, 1)
    inner = p + normal * (bevel / lean)[:, None]
    m, h = len(p), thick / 2
    rings = [(inner, -h), (p, -h + bevel * 0.7), (p, h - bevel * 0.7), (inner, h)]
    verts = np.vstack([np.column_stack([np.full(m, x + at), q]) for q, x in rings])
    faces = [(i * m + a, i * m + (a + 1) % m, (i + 1) * m + (a + 1) % m, (i + 1) * m + a) for i in range(3) for a in range(m)]
    if dome:
        c = inner.mean(0)
        verts = np.vstack([verts, [[-h - dome + at, *c]], [[h + dome + at, *c]]])
        faces += [((a + 1) % m, a, 4 * m) for a in range(m)] + [(3 * m + a, 3 * m + (a + 1) % m, 4 * m + 1) for a in range(m)]
    else:
        faces += [tuple(range(m))[::-1], tuple(range(3 * m, 4 * m))]
    return make(verts, faces, material, sharp, verts[:, 1:])


def wedge(root, middle, edge, thick, material, cutting=None, cut=0.8, across=14, deep=9, nicks=1.0):
    """An axe-like blade between three lines of (y, z), thick at the root and sharp at
    the edge. Cutting is the material of the ground edge."""
    nv, nu = n(across, 5), n(deep, 5)
    a, b, c = (curve(x, nv) for x in (root, middle, edge))
    if S.look == "worn":
        rng = random.Random(3)
        for i in range(1, nv - 1):
            if rng.random() < 0.3:
                c[i] += (b[i] - c[i]) * rng.uniform(0.04, 0.12) * nicks
    us = np.unique(np.r_[np.linspace(0, 1, nu), cut])
    # A step before the ground edge gives it a crisp line.
    side = np.interp(us, [0, 0.25, cut, 1], [thick, thick * 0.72, thick * 0.5, 0.0006])
    verts, faces, picks = [], [], []
    for u, t in zip(us, side):
        w = np.array([2 * (u - 0.5) * (u - 1), -4 * u * (u - 1), 2 * u * (u - 0.5)])
        line = w[0] * a + w[1] * b + w[2] * c
        verts += [(-t, *p) for p in line] + [(t, *p) for p in line]
    rows, w = len(us), 2 * nv
    for i in range(rows - 1):
        pick = 1 if cutting and us[i] >= cut - 1e-6 else 0
        for j in range(nv - 1):
            faces += [
                (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j),
                (i * w + nv + j + 1, i * w + nv + j, (i + 1) * w + nv + j, (i + 1) * w + nv + j + 1),
            ]
            picks += [pick] * 2
        faces += [
            (i * w + nv, i * w, (i + 1) * w, (i + 1) * w + nv),
            (i * w + nv - 1, i * w + w - 1, (i + 1) * w + w - 1, (i + 1) * w + nv - 1),
        ]
        picks += [pick] * 2
    faces += [tuple(range(nv))[::-1] + tuple(range(nv, 2 * nv)), tuple(range((rows - 1) * w, (rows - 1) * w + nv)) + tuple(range(rows * w - 1, rows * w - nv - 1, -1))]
    picks += [0, 1 if cutting else 0]
    got = make(verts, faces, [material, cutting] if cutting else material, 16, np.array(verts)[:, 1:], picks)
    return right_way(got)


def right_way(parts):
    import bmesh

    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
    return parts


def blade(front, back, thick, material, cutting=None, z=None, steps=26, single=False, fuller=0.35, groove=(0.0, 0.72), grind=0.42, wave=None, tip=0.25):
    """A sword blade. Front and back hold (z, y) pairs for its two outlines. Single
    has a spine at the back. Fuller is the depth of the groove, which runs over the
    given share of the length. Tip is the share over which it thins out."""
    f, b = np.array(front, float), np.array(back, float)
    z0, z1 = min(f[0, 0], b[0, 0]), max(f[-1, 0], b[-1, 0])
    steps = n(steps, 9)
    at = np.linspace(0, 1, steps) ** 0.9
    zs = z0 + (z1 - z0) * at

    def side(line):
        got = curve(line, 120)
        order = np.argsort(got[:, 0])
        return np.interp(zs, got[order, 0], got[order, 1])

    fy, by = side(f), side(b)
    if S.look == "worn":
        rng = random.Random(5)
        for i in range(2, steps - 1):
            if rng.random() < 0.28:
                fy[i] += (by[i] - fy[i]) * rng.uniform(0.05, 0.16)
            if not single and rng.random() < 0.2:
                by[i] += (fy[i] - by[i]) * rng.uniform(0.05, 0.12)
    rings = []
    for i in range(steps):
        t = thick * min(1, 0.12 + (1 - at[i]) / tip) * (1 - 0.35 * at[i])
        g = fuller if groove[0] < at[i] < groove[1] else 0.0
        if single:
            # Edge, end of the grind, spine and back.
            s = [(0, 0.03), (grind, 0.8), (0.62, 0.92), (0.72, 0.92 - g), (0.86, 0.92 - g), (0.92, 1), (1, 0.8)]
        else:
            s = [(0, 0.03), (grind * 0.6, 0.62), (0.4, 0.95), (0.44, 0.95 - g), (0.56, 0.95 - g), (0.6, 0.95), (1 - grind * 0.6, 0.62), (1, 0.03)]
        mid = 0 if wave is None else wave(at[i])
        up = [(-t * h, fy[i] + (by[i] - fy[i]) * w + mid, zs[i]) for w, h in s]
        down = [(t * h, fy[i] + (by[i] - fy[i]) * w + mid, zs[i]) for w, h in reversed(s)]
        rings.append(up + down)
    m = len(rings[0])
    ground = {0, m - 2} | (set() if single else {m // 2 - 2, m // 2})
    picks = [1 if cutting and a in ground else 0 for _ in range(steps - 1) for a in range(m)] + [0, 0]
    return right_way(loft(rings, [material, cutting] if cutting else material, True, 14, picks=picks))


def shell(place, across, down, thick, material, close=False, sharp=50, lining=None, wide=1.0, high=1.0):
    """A sheet from place(u, v), both from 0 to 1, given a thickness inward. Close
    joins u = 1 to u = 0. Lining is the material of the inner side."""
    nu, nv = n(across, 6), n(down, 4)
    us = np.linspace(0, 1, nu, endpoint=not close)
    vs = np.linspace(0, 1, nv)
    outer = np.array([[place(u, v) for u in us] for v in vs], float)
    du = np.roll(outer, -1, 1) - np.roll(outer, 1, 1) if close else np.gradient(outer, axis=1)
    normal = np.cross(du, np.gradient(outer, axis=0))
    normal /= np.linalg.norm(normal, axis=2)[..., None] + 1e-9
    inner = outer - normal * thick
    verts = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)])
    half = nu * nv
    ps = [(u * wide, v * high) for v in vs for u in us]
    faces, corners, picks = [], [], []

    def quad(a, b, c, d, pick, at):
        faces.append((a, b, c, d))
        corners.extend(at)
        picks.append(pick)

    for j in range(nv - 1):
        for i in range(nu if close else nu - 1):
            k = (i + 1) % nu
            a, b, c, d = j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i
            uv = [ps[a], ((i + 1) / (nu if close else nu - 1) * wide, ps[a][1]), ((i + 1) / (nu if close else nu - 1) * wide, ps[d][1]), ps[d]]
            quad(a, b, c, d, 0, uv)
            quad(half + d, half + c, half + b, half + a, 1 if lining else 0, uv[::-1])
    for i in range(nu if close else nu - 1):
        k = (i + 1) % nu
        quad(k, i, half + i, half + k, 0, [ps[i]] * 4)
        e = (nv - 1) * nu
        quad(e + i, e + k, half + e + k, half + e + i, 0, [ps[i]] * 4)
    if not close:
        for j in range(nv - 1):
            a, d = j * nu, (j + 1) * nu
            quad(a, d, half + d, half + a, 0, [ps[a]] * 4)
            a, d = a + nu - 1, d + nu - 1
            quad(d, a, half + a, half + d, 0, [ps[a]] * 4)
    return make(verts, faces, [material, lining] if lining else material, sharp, corners, picks)


def rim(place, along, radius, material, seg=8, steps=30, closed=False, power=2.0):
    """A rolled border along a line on a surface. Along maps 0..1 to (u, v)."""
    pts = [place(*along(t)) for t in np.linspace(0, 1, n(steps, 6), endpoint=not closed)]
    return tube(pts, radius if isinstance(radius, list) else [radius], material, seg, closed=closed, smooth=False, power=power)


def grip(z0, z1, r, material, bands=None, squash=0.8, slant=0.006, turns=None):
    """A handle wrapped in a strap. Bands is the material of a metal ring at each end."""
    turns = turns or max(4, round((z1 - z0) / 0.017 * (1 if S.q > 0.8 else 0.6)))
    seg = n(14, 7)
    a = np.linspace(0, TAU, seg, endpoint=False)
    rings = []
    for i in range(turns):
        for part, swell in ((0.08, 0.86), (0.3, 1.0), (0.75, 1.04), (0.95, 0.9)):
            z = z0 + (z1 - z0) * (i + part) / turns
            belly = r * swell * (1 + 0.12 * math.sin(math.pi * (z - z0) / (z1 - z0)))
            rings.append(np.stack([np.cos(a) * belly * squash, np.sin(a) * belly, z + slant * np.cos(a)], 1))
    got = loft(rings, material, True, 50)
    if bands:
        for z in (z0, z1):
            got += move(lathe([(r * 0.9, -0.007), (r * 1.22, -0.005), (r * 1.22, 0.005), (r * 0.9, 0.007)], bands, 14), (0, 0, z), size=(squash, 1, 1))
    return got


def scales(place, across, down, size, material, thick=0.006, lift=0.35, start=0.0, end=1.0, flare=1.0, point=0.55, left=0.0, right=1.0, wrap=False):
    """Rows of overlapping scales on a surface place(u, v), with v running down."""
    out = []
    rows = max(2, down)
    for j in range(rows):
        v = start + (end - start) * (j + 0.5) / rows
        shift = 0.5 if j % 2 else 0.0
        for i in range(across + (0 if wrap or j % 2 else 1)):
            u = left + (right - left) * (i + shift) / across
            e = 0.004
            p = np.array(place(u, v), float)
            x = np.array(place(min(u + e, 1.5), v), float) - np.array(place(u - e, v), float)
            y = np.array(place(u, min(v + e, 1)), float) - np.array(place(u, max(v - e, 0)), float)
            x /= np.linalg.norm(x) + 1e-9
            y -= x * np.dot(x, y)
            y /= np.linalg.norm(y) + 1e-9
            z = np.cross(x, y)
            w, h = size[0] / 2, size[1]
            shape = [(-w * 0.8, -h * 0.45), (w * 0.8, -h * 0.45), (w * flare, 0.0), (w * 0.62, h * point * 0.75), (0, h * point), (-w * 0.62, h * point * 0.75), (-w * flare, 0.0)]
            base = lambda a, b, up: p + x * a + y * b + z * (up + lift * thick * 3 * (b / h + 0.45))
            m = len(shape)
            verts = [base(a, b, 0) for a, b in shape] + [base(a * 0.8, b * 0.8, thick) for a, b in shape] + [base(0, h * 0.05, thick * 1.7)]
            faces = [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)] + [(m + k, m + (k + 1) % m, 2 * m) for k in range(m)]
            out.append((verts, faces))
    verts, faces = [], []
    for v, f in out:
        faces += [tuple(i + len(verts) for i in x) for x in f]
        verts += v
    return make(verts, faces, material, 28)


def gem(r, material, long=1.4, seg=6, squash=0.7, at=(0, 0, 0)):
    """A cut stone standing on its point."""
    a = np.linspace(0, TAU, seg, endpoint=False)
    rows = [(0.02, -long), (0.78, -long * 0.42), (1, 0.05), (0.66, long * 0.62), (0.2, long * 0.8)]
    rings = [np.stack([np.cos(a + i * 0.0) * r * w * squash, np.sin(a) * r * w, np.full(seg, r * h)], 1) for i, (w, h) in enumerate(rows)]
    return move(loft(rings, material, True, 5), at)


def shard(points, r, material, seg=6, seed=1, tip=0.0):
    """A rough crystal along two points with uneven faces."""
    rng = random.Random(seed)
    a0, b0 = np.array(points[0], float), np.array(points[-1], float)
    ahead = (b0 - a0) / np.linalg.norm(b0 - a0)
    s = np.cross(ahead, (0.31, 0.92, 0.2))
    s /= np.linalg.norm(s)
    t = np.cross(ahead, s)
    a = np.array([TAU * i / seg + rng.uniform(-0.25, 0.25) for i in range(seg)])
    w = np.array([rng.uniform(0.75, 1.15) for _ in range(seg)])
    rings = []
    for at, size in ((0, 0.72), (0.32, 1.0), (0.7, 0.86), (1, tip or 0.04)):
        shift = np.array([rng.uniform(-0.04, 0.04) for _ in range(seg)]) * (0 < at < 1) * np.linalg.norm(b0 - a0) * 2
        c = a0 + (b0 - a0) * at
        rings.append(c + (np.outer(np.cos(a), s) + np.outer(np.sin(a), t)) * (w * r * size)[:, None] + np.outer(shift, ahead))
    return right_way(loft(rings, material, True, 5))


def horn(points, r, material, ridges=7, seg=12, steps=22, squash=1.0):
    """A tapering horn with growth rings near its root."""
    steps = n(steps, 7)
    where = np.linspace(0, 1, steps)
    radii = []
    for t in where:
        size = r * (1 - t) ** 0.75 + 0.0008
        if S.q > 0.8 or ridges < 5:
            size *= 1 + 0.07 * math.sin(t * TAU * ridges) * max(0, 1 - t * 1.3)
        radii.append((size, size * squash))
    line = curve(points, steps)
    return tube(line, radii, material, seg, smooth=False, sharp=70)


def chain(points, r, material, link=0.018):
    """Oval links along a line, alternately turned."""
    line = curve(points, 60)
    total = np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1))
    count = max(2, round(total / link / 1.25))
    at = curve(points, count)
    out = []
    ahead = np.gradient(at, axis=0)
    for i, p in enumerate(at):
        ring = [(math.cos(a) * link * 0.42, 0, math.sin(a) * link * 0.8) for a in np.linspace(0, TAU, n(12, 6), endpoint=False)]
        got = tube(ring, [r], material, 6, closed=True, smooth=False)
        q = Vector(ahead[i]).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, "Z")
        for o in got:
            o.data.transform(Matrix.Translation(p) @ q)
        out += got
    return out


def join(parts, name="item"):
    """One object out of many."""
    parts = [o for o in parts if o]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    o = parts[0]
    o.name = o.data.name = name
    return o


def triangles(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)
