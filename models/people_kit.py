"""Shared helpers for the people: dense meshes as numpy arrays, brushes and pictures."""

import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree
import paint

OUT = paint.OUT


def coords(mesh):
    out = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", out)
    return out.reshape(-1, 3)


def place(mesh, co):
    mesh.vertices.foreach_set("co", np.asarray(co, dtype=np.float64).ravel())
    mesh.update()


def faces(mesh):
    """Quads as rows of four, triangles repeat their last corner."""
    return np.array([(*p.vertices, p.vertices[-1])[:4] for p in mesh.polygons], dtype=np.int64)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def camera(eye, look, lens=70, ortho=None):
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    cam.data.lens = lens
    cam.data.clip_start = 0.01
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    cam.location = eye
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    return cam


def picture(name, objs, look, away=3.0, angle=0.0, high=0.0, lens=70, size=(720, 720), ortho=None, samples=32, wire=False):
    """A lit picture of some objects from an angle around the point it looks at."""
    scene = bpy.context.scene
    a = math.radians(angle)
    eye = Vector(look) + Vector((math.sin(a) * away, -math.cos(a) * away, high))
    made = [camera(eye, look, lens, ortho)]
    turn = Matrix.Rotation(a, 3, "Z")
    for label, power, color, at in (
        ("Key", 3.2, (1, 0.88, 0.74), (-1, -1.3, 1.3)),
        ("Rim", 2.8, (0.62, 0.76, 1), (1.3, 1.2, 0.9)),
        ("Fill", 0.8, (0.8, 0.86, 1), (1.4, -1.2, 0.2)),
    ):
        lamp = bpy.data.objects.new(label, bpy.data.lights.new(label, "SUN"))
        lamp.data.energy, lamp.data.color, lamp.data.angle = power, color, 0.15
        lamp.rotation_euler = (-(turn @ Vector(at))).to_track_quat("-Z", "Y").to_euler()
        made.append(lamp)
    for o in made:
        scene.collection.objects.link(o)
    if not scene.world:
        scene.world = bpy.data.worlds.new("World")
        scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.1, 0.095, 0.09, 1)
    shown = set(objs) | set(made)
    state = {o: o.hide_render for o in scene.objects}
    for o in scene.objects:
        o.hide_render = o not in shown
    scene.camera = made[0]
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    for o, hidden in state.items():
        o.hide_render = hidden
    for o in made:
        bpy.data.objects.remove(o)


def build(name, co, polys, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(co).tolist(), [], [tuple(dict.fromkeys(map(int, p))) for p in polys])
    mesh.update()
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def normals(co, quads):
    a, b, c, d = (co[quads[:, i]] for i in range(4))
    n = np.cross(c - a, d - b)
    flat = quads[:, 2] == quads[:, 3]
    n[flat] = np.cross(b[flat] - a[flat], c[flat] - a[flat])
    out = np.zeros_like(co)
    for i in range(4):
        np.add.at(out, quads[:, i], n)
    return unit(out)


def attribute(mesh, name, values):
    """Stores a color or three numbers per vertex for the painted material."""
    values = np.asarray(values, dtype=np.float32)
    layer = mesh.attributes.get(name) or mesh.attributes.new(name, "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.c_[values, np.ones(len(values), np.float32)].ravel())


def linear(c):
    return np.array(paint.rgb(c)[:3])


def painted(name="Painted", fancy=False, grain=1.0, stroke=6.0, wear=1.0, deep=0.16, dark=(0.42, 0.36, 0.46)):
    """Reads what numpy painted on the vertices: tone (color), kind (roughness,
    metalness, dye mask) and feel (edge light, relief, stroke contrast), and adds
    brush strokes, dark folds and lit edges. Fancy materials also read line (distance
    to a seam or border, place along it, stitching), stud (rivets, mail, weave) and
    cell (two coordinates in meters for mail and weave)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    n = paint.Nodes(tree)

    def read(label):
        node = tree.nodes.new("ShaderNodeAttribute")
        node.attribute_name = label
        return node.outputs["Color"]

    tone = read("tone")
    kind = n.add("SeparateColor", Color=read("kind"))
    feel = n.add("SeparateColor", Color=read("feel"))
    place = n.add("TexCoord").outputs["Object"]
    bent = n.add("VectorMath", i0=place, i1=n.add("TexNoise", Vector=place, Scale=3.0, Detail=1.0).outputs["Color"])
    bent.operation = "ADD"
    strokes = n.add("TexNoise", Vector=bent.outputs[0], Scale=stroke * 4, Detail=4.0, Roughness=0.6).outputs[0]
    fine = n.add("TexNoise", Vector=bent.outputs[0], Scale=stroke * 40, Detail=2.0, Roughness=0.6).outputs[0]
    broad = n.add("TexNoise", Vector=place, Scale=5.0, Detail=1.0).outputs[0]
    ao = n.add("AmbientOcclusion", Distance=deep)
    ao.samples = 24
    near = n.add("AmbientOcclusion", Distance=deep * 0.15)
    near.samples = 16
    cavity = n.math("MULTIPLY", n.ramp(ao.outputs["AO"], 0.1, 0.9), n.ramp(near.outputs["AO"], 0.15, 0.85))
    edge = n.math("MULTIPLY", n.ramp(n.add("NewGeometry").outputs["Pointiness"], 0.51, 0.58), n.ramp(strokes, 0.3, 0.6))
    up = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Normal"]).outputs[2]
    darker = n.mix(1.0, tone, (*dark, 1), "MULTIPLY")
    lighter = n.mix(1.0, tone, (0.16, 0.14, 0.11, 1), "ADD")
    lighter = n.mix(0.5, lighter, n.mix(1.0, tone, tone, "ADD"))
    color = n.mix(n.math("MULTIPLY", n.ramp(strokes, 0.42, 0.7), n.math("MULTIPLY", feel.outputs[2], 0.55)), tone, darker)
    color = n.mix(n.math("MULTIPLY", n.ramp(broad, 0.5, 0.75), n.math("MULTIPLY", feel.outputs[2], 0.4)), color, lighter)
    color = n.mix(n.math("MULTIPLY", n.ramp(up, 0.1, 1.0), 0.22), color, lighter)
    color = n.mix(n.math("MULTIPLY", n.ramp(n.math("MULTIPLY", up, -1.0), 0.0, 1.0), 0.45), color, darker)
    color = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, cavity), 0.95), color, darker)
    color = n.mix(n.math("MULTIPLY", edge, n.math("MULTIPLY", feel.outputs[0], wear)), color, lighter)
    rough = n.math("ADD", kind.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", strokes, 0.5), 0.35))
    rough = n.math("SUBTRACT", rough, n.math("MULTIPLY", edge, 0.12), clamp=True)
    relief = n.math("ADD", n.math("MULTIPLY", strokes, 0.5), n.math("MULTIPLY", fine, 0.5))
    metal, dye = kind.outputs[1], kind.outputs[2]
    bump = n.add("Bump", Distance=0.004 * grain, Height=relief, Strength=feel.outputs[1])
    if fancy:
        line = n.add("SeparateColor", Color=read("line")).outputs
        stud = n.add("SeparateColor", Color=read("stud")).outputs
        cell = n.add("SeparateColor", Color=read("cell")).outputs
        d, s = line[0], line[1]

        def band(value, at, half, soft):
            far = n.math("ABSOLUTE", n.math("SUBTRACT", value, at))
            return n.math("SUBTRACT", 1.0, n.ramp(far, half - soft, half + soft))

        def saw(value, step):
            return n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", value, step)), 0.5)

        def times(*values):
            out = values[0]
            for v in values[1:]:
                out = n.math("MULTIPLY", out, v)
            return out

        groove = band(d, 0.0, 0.0012, 0.0011)
        fold = n.math("SUBTRACT", 1.0, n.ramp(d, 0.0085, 0.0105))
        dash = band(saw(s, 0.0115), 0.0, 0.33, 0.06)
        stitch = times(band(d, 0.0062, 0.0011, 0.0006), dash, line[2])
        prick = times(band(d, 0.0062, 0.002, 0.001), line[2])
        rx, ry = n.math("SUBTRACT", d, 0.0135), n.math("MULTIPLY", saw(s, 0.052), 0.052)
        far = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", rx, rx), n.math("MULTIPLY", ry, ry)))
        rivet = times(n.math("SUBTRACT", 1.0, n.ramp(far, 0.0025, 0.0056)), stud[0])
        ring = times(n.math("SUBTRACT", 1.0, n.ramp(far, 0.0045, 0.0085)), stud[0])
        # Mail: rows of rings, each half a ring to the side of the last.
        step = 0.0135
        row = n.math("DIVIDE", cell[1], step * 0.62)
        odd = n.math("MULTIPLY", n.math("FLOORED_MODULO", n.math("FLOOR", row), 2.0), 0.5)
        mx = n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("DIVIDE", cell[0], step), odd)), 0.5)
        my = n.math("SUBTRACT", n.math("FRACT", row), 0.35)
        loop = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", mx, mx), n.math("MULTIPLY", times(my, my), 0.45)))
        mail = band(loop, 0.4, 0.13, 0.09)
        mail = n.math("MULTIPLY", mail, n.math("ADD", 0.55, n.math("MULTIPLY", my, 0.7)))
        # Coarse woven thread.
        warp = n.math("SINE", n.math("MULTIPLY", cell[0], 1400.0))
        weft = n.math("SINE", n.math("MULTIPLY", cell[1], 1400.0))
        weave = times(warp, weft)
        color = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, mail), n.math("MULTIPLY", stud[1], 0.9)), color, n.mix(0.8, darker, (0.004, 0.004, 0.005, 1)))
        color = n.mix(times(mail, stud[1], 0.35), color, lighter)
        color = n.mix(n.math("MULTIPLY", prick, 0.35), color, darker)
        color = n.mix(n.math("MULTIPLY", groove, 0.75), color, darker)
        color = n.mix(n.math("MULTIPLY", band(d, 0.0098, 0.0011, 0.001), n.math("MULTIPLY", line[2], 0.5)), color, darker)
        color = n.mix(n.math("MULTIPLY", stitch, 0.8), color, n.mix(0.55, lighter, (0.42, 0.34, 0.22, 1)))
        color = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", ring, rivet, True), 0.8), color, darker)
        color = n.mix(rivet, color, (0.36, 0.27, 0.15, 1))
        metal = n.math("MAXIMUM", metal, rivet)
        rough = n.math("ADD", rough, n.math("MULTIPLY", rivet, -0.25), clamp=True)
        dye = n.math("MULTIPLY", dye, n.math("SUBTRACT", 1.0, n.math("MAXIMUM", rivet, n.math("MULTIPLY", stitch, 0.7))))
        tall = n.math("ADD", n.math("MULTIPLY", rivet, 1.0), n.math("MULTIPLY", stitch, 0.35))
        tall = n.math("SUBTRACT", tall, n.math("MULTIPLY", groove, 0.6))
        tall = n.math("ADD", tall, n.math("MULTIPLY", n.math("MULTIPLY", fold, line[2]), 0.35))
        tall = n.math("ADD", tall, n.math("MULTIPLY", n.math("MULTIPLY", mail, stud[1]), 1.1))
        tall = n.math("ADD", tall, n.math("MULTIPLY", n.math("MULTIPLY", weave, stud[2]), 0.07))
        bump = n.add("Bump", Distance=0.0035, Height=tall, Strength=1.0, Normal=bump.outputs[0])
    shader = n.add(
        "BsdfPrincipled", Base_Color=color, Roughness=rough, Metallic=metal, Normal=bump.outputs[0]
    )
    n.add("OutputMaterial", Surface=shader.outputs[0]).label = "out"
    shader.label = "shader"
    packed = n.add("CombineColor", Red=dye, Green=rough, Blue=metal)
    for label, socket in (("color", color), ("orm", packed.outputs[0])):
        node = tree.nodes.new("NodeReroute")
        node.label = label
        tree.links.new(socket, node.inputs[0])
    return mat


def carry(jobs, name, size, reach=0.012, samples=12, maps=("color", "orm", "normal")):
    """Bakes dense painted meshes onto light ones that share one UV layout. Jobs hold
    the dense meshes, the light mesh, and other meshes that only cast shade."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    bake = scene.render.bake
    bake.use_selected_to_active, bake.cage_extrusion, bake.max_ray_distance = True, reach or 0, (reach or 0) * 2.5
    bake.margin = max(4, size // 96)
    target = bpy.data.materials.new(name)
    tree = target.node_tree
    for _, low, *_ in jobs:
        paint.paint(low, target)
    images = {}
    mats = {s.material for high, *_ in jobs for o in high for s in o.material_slots if s.material}
    label = lambda mat, k: next(x for x in mat.node_tree.nodes if x.label == k)
    state = {o: o.hide_render for o in scene.objects}
    for o in scene.objects:
        o.hide_render = True
    for kind in maps:
        image = images[kind] = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=False)
        image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        tree.nodes.active = node
        for mat in mats:
            t = mat.node_tree
            if kind == "normal":
                t.links.new(label(mat, "shader").outputs[0], label(mat, "out").inputs[0])
            else:
                e = t.nodes.get("Emit") or t.nodes.new("ShaderNodeEmission")
                e.name = "Emit"
                t.links.new(label(mat, kind).outputs[0], e.inputs[0])
                t.links.new(e.outputs[0], label(mat, "out").inputs[0])
        for i, (high, low, around, *far) in enumerate(jobs):
            if far:
                bake.cage_extrusion, bake.max_ray_distance = far[0], far[0] * 2.5
            for o in (low, *high, *(around if kind != "normal" else ())):
                o.hide_render = False
            paint.select([low, *high])
            bake.use_clear = i == 0
            bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT")
            for o in (low, *high, *around):
                o.hide_render = True
        image.pack()
        tree.nodes.remove(node)
    for mat in mats:
        mat.node_tree.links.new(label(mat, "shader").outputs[0], label(mat, "out").inputs[0])
    for o, hidden in state.items():
        o.hide_render = hidden
    wire(target, images)
    return target


def wire(mat, images, alpha=False):
    n = paint.Nodes(mat.node_tree)
    shader = mat.node_tree.nodes["Principled BSDF"]
    link = mat.node_tree.links.new

    def texture(label):
        node = n.add("TexImage")
        node.image = images[label]
        return node

    color = texture("color")
    link(color.outputs[0], shader.inputs["Base Color"])
    if alpha:
        link(color.outputs[1], shader.inputs["Alpha"])
    if "orm" in images:
        split = n.add("SeparateColor", Color=texture("orm").outputs[0])
        link(split.outputs[1], shader.inputs["Roughness"])
        link(split.outputs[2], shader.inputs["Metallic"])
    if "normal" in images:
        link(n.add("NormalMap", Color=texture("normal").outputs[0]).outputs[0], shader.inputs["Normal"])
