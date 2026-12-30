"""Hand-painted surfaces, baking and export for the game's Blender scripts.

Run a script that imports this with tools/blender.sh. See VISUALS.md for the style.
"""

import bpy, math, os, sys

SOURCES = os.environ.get("EMBERFALL_SOURCES", "")
OUT = os.environ.get("EMBERFALL_OUT", os.getcwd())
# Color, darker shadow color and lighter edge color come from one base. Rough and
# metal are the glTF values. Edge is how strongly corners are lit, grain the depth
# of the brushed relief.
KINDS = {
    "steel": dict(rough=0.38, metal=0.9, edge=0.75, grain=0.18, stroke=5),
    "iron": dict(rough=0.55, metal=0.8, edge=0.6, grain=0.35, stroke=6),
    "gold": dict(rough=0.34, metal=0.95, edge=0.7, grain=0.15, stroke=6),
    "leather": dict(rough=0.68, metal=0.0, edge=0.55, grain=0.4, stroke=9),
    "cloth": dict(rough=0.88, metal=0.0, edge=0.25, grain=0.25, stroke=7),
    "skin": dict(rough=0.58, metal=0.0, edge=0.18, grain=0.08, stroke=4),
    "hair": dict(rough=0.6, metal=0.0, edge=0.45, grain=0.35, stroke=12),
    "fur": dict(rough=0.85, metal=0.0, edge=0.3, grain=0.5, stroke=14),
    "bone": dict(rough=0.62, metal=0.0, edge=0.4, grain=0.3, stroke=6),
    "wood": dict(rough=0.75, metal=0.0, edge=0.45, grain=0.55, stroke=8),
    "stone": dict(rough=0.85, metal=0.0, edge=0.5, grain=0.6, stroke=3),
    "gem": dict(rough=0.12, metal=0.0, edge=0.8, grain=0.0, stroke=3),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    return scene


def rgb(c):
    """Linear color from a hex string."""
    out = []
    for i in (0, 2, 4):
        v = int(c[i : i + 2], 16) / 255
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (*out, 1)


class Nodes:
    def __init__(self, tree):
        self.tree = tree

    def add(self, kind, **inputs):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in inputs.items():
            socket = node.inputs[int(key[1:]) if key[0] == "i" and key[1:].isdigit() else key.replace("_", " ")]
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node

    def math(self, op, a, b=0.0, clamp=False):
        node = self.add("Math", i0=a, i1=b)
        node.operation = op
        node.use_clamp = clamp
        return node.outputs[0]

    def mix(self, fac, a, b, mode="MIX"):
        node = self.tree.nodes.new("ShaderNodeMix")
        node.data_type = "RGBA"
        node.blend_type = mode
        node.clamp_result = True
        for socket, value in zip((node.inputs[0], node.inputs[6], node.inputs[7]), (fac, a, b)):
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node.outputs[2]

    def ramp(self, value, low, high):
        node = self.add("MapRange", Value=value)
        node.interpolation_type = "SMOOTHSTEP"
        node.inputs[1].default_value = low
        node.inputs[2].default_value = high
        return node.outputs[0]


def surface(name, kind, color, shade=None, light=None, wear=0.5, scale=1.0, glow=None, height=None):
    """A painterly material. Shade and light default to darker and lighter versions
    of color, hue-shifted the way a painter would. Wear runs from 0 to 1. Glow is a
    hex color for things that emit light. Height is the span in meters over which
    the paint darkens toward the bottom, or None."""
    k = KINDS[kind]
    base = rgb(color)
    dark = rgb(shade) if shade else (base[0] * 0.3, base[1] * 0.27, base[2] * 0.36, 1)
    bright = rgb(light) if light else tuple(min(1, v * 1.75 + 0.045) for v in base[:3]) + (1,)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    n = Nodes(tree)
    place = n.add("TexCoord").outputs["Object"]
    wobble = n.add("TexNoise", Vector=place, Scale=2.3 * scale, Detail=2.0)
    bent = n.add("VectorMath", i0=place, i1=wobble.outputs["Color"])
    bent.operation = "ADD"
    strokes = n.add("TexNoise", Vector=bent.outputs[0], Scale=k["stroke"] * scale, Detail=3.0, Roughness=0.62)
    strokes = strokes.outputs[0]
    broad = n.add("TexNoise", Vector=place, Scale=1.7 * scale, Detail=1.0).outputs[0]
    ao = n.add("AmbientOcclusion", Distance=0.16)
    ao.samples = 16
    cavity = n.ramp(ao.outputs["AO"], 0.25, 0.95)
    point = n.add("NewGeometry").outputs["Pointiness"]
    edge = n.ramp(point, 0.505, 0.56)
    edge = n.math("MULTIPLY", edge, n.ramp(strokes, 0.3, 0.6))
    # Strokes break up the tone, cavities take the shade and corners the light.
    tone = n.mix(n.ramp(strokes, 0.36, 0.66), dark, base)
    tone = n.mix(0.42, base, tone)
    tone = n.mix(n.math("MULTIPLY", n.ramp(broad, 0.45, 0.75), 0.3), tone, bright)
    tone = n.mix(n.math("SUBTRACT", 1.0, cavity), tone, dark)
    tone = n.mix(n.math("MULTIPLY", edge, k["edge"] * (0.45 + wear)), tone, bright)
    if height:
        z = n.add("SeparateXYZ", Vector=n.add("NewGeometry").outputs["Position"]).outputs[2]
        tone = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(z, 0.0, height)), 0.4), tone, dark)
    rough = n.math("ADD", k["rough"], n.math("MULTIPLY", n.math("SUBTRACT", strokes, 0.5), 0.5 * wear))
    rough = n.math("SUBTRACT", rough, n.math("MULTIPLY", edge, 0.12), clamp=True)
    bump = n.add("Bump", Strength=k["grain"], Distance=0.012, Height=strokes)
    shader = n.add("BsdfPrincipled", Base_Color=tone, Roughness=rough, Metallic=k["metal"], Normal=bump.outputs[0])
    out = n.add("OutputMaterial", Surface=shader.outputs[0])
    if glow:
        shader.inputs["Emission Color"].default_value = rgb(glow)
        shader.inputs["Emission Strength"].default_value = 1
    mat["parts"] = True
    # Bake targets read these by label.
    for label, socket in (("color", tone), ("rough", rough), ("ao", cavity)):
        node = tree.nodes.new("NodeReroute")
        node.label = label
        tree.links.new(socket, node.inputs[0])
    mat["metal"] = k["metal"]
    mat["glow"] = glow or ""
    out.label = "out"
    shader.label = "shader"
    return mat


def paint(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def select(objs):
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def unwrap(objs, margin=0.004):
    """One shared UV layout for all the objects."""
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=margin, area_weight=0.2)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(objs, name, size=1024, unwrapped=False, samples=8):
    """Bakes the painted materials of all the objects into one shared material with
    color, roughness and metalness, normal and, if used, emission maps."""
    objs = [o for o in objs if o.type == "MESH"]
    if not unwrapped:
        unwrap(objs)
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.bake.margin = max(4, size // 128)
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    images = {}

    def run(kind, image, wire):
        for mat in mats:
            tree = mat.node_tree
            target = tree.nodes.get("Target") or tree.nodes.new("ShaderNodeTexImage")
            target.name = "Target"
            target.image = image
            tree.nodes.active = target
            wire(mat, Nodes(tree))
        select(objs)
        bpy.ops.object.bake(type=kind)

    def labelled(mat, label):
        return next(x for x in mat.node_tree.nodes if x.label == label)

    def emit(pick):
        def wire(mat, n):
            value = pick(mat, n)
            e = mat.node_tree.nodes.get("Emit") or mat.node_tree.nodes.new("ShaderNodeEmission")
            e.name = "Emit"
            if isinstance(value, bpy.types.NodeSocket):
                mat.node_tree.links.new(value, e.inputs[0])
            else:
                for link in list(e.inputs[0].links):
                    mat.node_tree.links.remove(link)
                e.inputs[0].default_value = value
            mat.node_tree.links.new(e.outputs[0], labelled(mat, "out").inputs[0])

        return wire

    def packed(mat, n):
        node = n.add(
            "CombineColor",
            Red=labelled(mat, "ao").outputs[0],
            Green=labelled(mat, "rough").outputs[0],
            Blue=mat["metal"],
        )
        return node.outputs[0]

    def plain(mat, n):
        mat.node_tree.links.new(labelled(mat, "shader").outputs[0], labelled(mat, "out").inputs[0])

    jobs = [
        ("color", "EMIT", "sRGB", emit(lambda mat, n: labelled(mat, "color").outputs[0])),
        ("orm", "EMIT", "Non-Color", emit(packed)),
        ("normal", "NORMAL", "Non-Color", plain),
    ]
    if any(mat["glow"] for mat in mats):
        jobs.append(("glow", "EMIT", "sRGB", emit(lambda mat, n: rgb(mat["glow"]) if mat["glow"] else (0, 0, 0, 1))))
    for label, kind, space, wire in jobs:
        image = images[label] = bpy.data.images.new(f"{name}_{label}", size, size, alpha=False)
        image.colorspace_settings.name = space
        run(kind, image, wire)
        image.pack()
    final = bpy.data.materials.new(name)
    final.use_nodes = True
    n = Nodes(final.node_tree)
    shader = final.node_tree.nodes["Principled BSDF"]
    link = final.node_tree.links.new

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
        shader.inputs["Emission Strength"].default_value = 1
    for o in objs:
        paint(o, final)
        for p in o.data.polygons:
            p.material_index = 0
    return final


# One skeleton for every person and every monster on two legs. Library 1 of the
# animation packs names its bones differently, so its clips are renamed to match.
CLIPS = {
    1: "clips/universal_animation_librarystandard/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb",
    2: "clips/universal_animation_library_2standard/Universal Animation Library 2 [Standard]/Unreal-Godot/UAL2_Standard.glb",
}
BODIES = "bodies/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"


def source(path):
    return os.path.join(SOURCES, *path.split("/"))


def body(name):
    """Appends a CC0 base mesh, such as GEO-body_male_stylized or
    GEO-head_sculpting_realistic. Eyes are separate, with .eye.L and .eye.R."""
    with bpy.data.libraries.load(source(BODIES)) as (found, wanted):
        wanted.objects = [name]
    obj = wanted.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    return obj


def bodies():
    with bpy.data.libraries.load(source(BODIES)) as (found, wanted):
        return [n for n in found.objects if n.startswith("GEO-")]


def skeleton(pack=2):
    """Imports a pack's skeleton with all its clips. Returns the armature, the
    mannequin meshes and the actions by name."""
    before = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=source(CLIPS[pack]))
    new = [o for o in bpy.data.objects if o not in before[0]]
    rig = next(o for o in new if o.type == "ARMATURE")
    actions = {a.name: a for a in bpy.data.actions if a not in before[1]}
    return rig, [o for o in new if o.type == "MESH"], actions


def publish(name, objs, animations=False):
    """Writes name.glb. tools/blender.sh compresses it afterwards."""
    select(objs)
    path = os.path.join(OUT, *name.split("/")) + ".glb"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=not animations,
        export_animations=animations,
        export_animation_mode="ACTIONS",
        export_image_format="AUTO",
        export_yup=True,
    )
    print("published", name, os.path.getsize(path))


def preview(name, objs, size=720, angle=35, height=0.25, back=1.6):
    """Renders a lit picture of the objects for checking the paint job."""
    scene = bpy.context.scene
    from mathutils import Vector

    points = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    mid, span = (low + high) / 2, (high - low).length
    a = math.radians(angle)
    made = []
    for label, power, color, at in (
        ("Key", 3.4, (1, 0.86, 0.7), (-1, -1.4, 1.5)),
        ("Rim", 2.6, (0.6, 0.75, 1), (1.4, 1.2, 0.9)),
        ("Fill", 0.7, (0.8, 0.85, 1), (1.4, -1.2, 0.2)),
    ):
        lamp = bpy.data.objects.new(label, bpy.data.lights.new(label, "SUN"))
        lamp.data.energy, lamp.data.color, lamp.data.angle = power, color, 0.2
        lamp.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        made.append(lamp)
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    cam.data.lens = 70
    cam.location = mid + Vector((math.sin(a), -math.cos(a), height)).normalized() * span * back * 0.9
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    made.append(cam)
    for o in made:
        scene.collection.objects.link(o)
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.08, 0.075, 1)
    hidden = [o for o in scene.objects if o not in objs and o not in made and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    scene.camera = cam
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    for o in made:
        bpy.data.objects.remove(o)
