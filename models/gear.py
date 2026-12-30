"""Bakes the gear a hero wears into assets/gear.glb.

    tools/blender.sh models/gear.py 1536

One node for each kind and rank, such as sword_3, standing at its socket. All
weapons share one material and all worn pieces another. Worn and sturdy versions
reuse the same nodes, gear.js ages the material.
"""

import bpy, math, os, sys
import numpy as np
import gear_kit as kit
from gear_weapons import WEAPONS
from gear_worn import WORN
from paint import Nodes, OUT, preview, reset, select

SIZE = 1536
# Pieces with more triangles than this are thinned out.
MOST = 1450
# Share of the texture relative to true size: small things are seen up close, big
# flat ones are not. Q is the segment count compared with the icons.
SHARE = dict(sword=1.1, dagger=1.5, mace=1.1, axe=1.1, bow=1.0, pistol=1.4, rifle=0.9, staff=0.85, wand=1.6)
SHARE.update(helm=1.0, hood=0.75, cap=1.0, goggles=1.3, cloak=0.42, pack=0.6, gadget=1.4, ward=1.4, bracers=1.0, cuffs=0.9, bands=0.9)
Q = dict(cloak=0.36, hood=0.42, pack=0.38, helm=0.38, cap=0.36, goggles=0.36, gadget=0.24, ward=0.34, bracers=0.38, cuffs=0.38, bands=0.32, bow=0.33, rifle=0.35, pistol=0.35, axe=0.36, staff=0.38)


def label(mat, name):
    return next(x for x in mat.node_tree.nodes if x.label == name)


def unwrap(objs, shares):
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(74), island_margin=0.0, area_weight=0.3)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o, share in zip(objs, shares):
        layer = o.data.uv_layers.active.data
        uv = np.empty(len(layer) * 2, np.float32)
        layer.foreach_get("uv", uv)
        layer.foreach_set("uv", uv * share)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.0022, margin_method="FRACTION", rotate=True, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def fill(image):
    """Spreads the colors of the islands over the gaps, coarse to fine. Black gaps
    would bleed into distant gear, and Blender's own margin overwrites neighbors."""
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    levels = [(px[..., :3], (px[..., :3].max(2) > 0).astype(np.float32)[..., None])]
    while levels[-1][0].shape[0] % 2 == 0 and levels[-1][0].shape[0] > 4:
        c, a = levels[-1]
        n, m = c.shape[0] // 2, c.shape[1] // 2
        weight = a.reshape(n, 2, m, 2, 1).sum((1, 3))
        total = (c * a).reshape(n, 2, m, 2, 3).sum((1, 3))
        levels.append((total / np.maximum(weight, 1e-6), (weight > 0).astype(np.float32)))
    c, a = levels.pop()
    coarse = c * a + (1 - a) * (c * a).sum((0, 1)) / max(1, a.sum())
    while levels:
        c, a = levels.pop()
        coarse = c * a + (1 - a) * coarse.repeat(2, 0).repeat(2, 1)
    px[..., :3] = coarse
    image.pixels.foreach_set(px.ravel())


def bake(objs, name):
    scene = bpy.context.scene
    scene.cycles.samples = 24
    scene.render.bake.margin = 0
    mats = {s.material for o in objs for s in o.material_slots}
    for m in mats:
        nodes, links = m.node_tree.nodes, m.node_tree.links
        nd = Nodes(m.node_tree)
        target = nd.add("TexImage")
        target.name = "Target"
        emit = nd.add("Emission")
        emit.name = "Emit"
        pack = nd.add("CombineColor", Red=label(m, "ao").outputs[0], Green=label(m, "rough").outputs[0], Blue=label(m, "metal").outputs[0])
        pack.name = "Pack"
        # Strength survives as brightness. gear.js turns it back up.
        lamp = nd.add("VectorMath", i0=label(m, "glow").outputs[0], i1=(min(1, label(m, "shader").inputs["Emission Strength"].default_value / 2),) * 3)
        lamp.operation = "MULTIPLY"
        lamp.name = "Lamp"
    images = {}
    for kind, space, size in (("color", "sRGB", SIZE), ("orm", "Non-Color", SIZE * 3 // 8), ("normal", "Non-Color", SIZE * 7 // 16), ("glow", "sRGB", SIZE // 3)):
        image = images[kind] = bpy.data.images.new(f"{name}_{kind}", size, size)
        image.colorspace_settings.name = space
        for m in mats:
            nodes, links = m.node_tree.nodes, m.node_tree.links
            nodes["Target"].image = image
            nodes.active = nodes["Target"]
            source = dict(color=label(m, "color").outputs[0], orm=nodes["Pack"].outputs[0], glow=nodes["Lamp"].outputs[0]).get(kind)
            if source:
                links.new(source, nodes["Emit"].inputs[0])
            links.new((nodes["Emit"] if source else label(m, "shader")).outputs[0], label(m, "out").inputs[0])
        select(objs)
        bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT")
        # Glow is dark almost everywhere, so its gaps can stay black.
        if kind != "glow":
            fill(image)
        image.pack()
        print("baked", name, kind, flush=True)
    final = bpy.data.materials.new(name)
    final.use_nodes = True
    nd = Nodes(final.node_tree)
    shader = final.node_tree.nodes["Principled BSDF"]
    link = final.node_tree.links.new

    def texture(kind):
        node = nd.add("TexImage")
        node.image = images[kind]
        return node.outputs[0]

    link(texture("color"), shader.inputs["Base Color"])
    split = nd.add("SeparateColor", Color=texture("orm"))
    link(split.outputs[1], shader.inputs["Roughness"])
    link(split.outputs[2], shader.inputs["Metallic"])
    link(nd.add("NormalMap", Color=texture("normal")).outputs[0], shader.inputs["Normal"])
    link(texture("glow"), shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(final)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))


reset()
groups, total = [], 0
for name, makers in (("weapons", WEAPONS), ("worn", WORN)):
    objs, shares = [], []
    for col, (kind, make) in enumerate(makers.items()):
        for rank in range(5):
            kit.S.q, kit.S.look = Q.get(kind, 0.42), "fine"
            o = kit.join(make(rank), f"{kind}_{rank}")
            # Far apart, so nothing shades its neighbor.
            o.location = (col * 4, rank * 4, 0 if name == "weapons" else 10)
            count = kit.triangles(o)
            if count > MOST:
                thin = o.modifiers.new("thin", "DECIMATE")
                thin.ratio = max(0.45, MOST / count)
                select([o])
                bpy.ops.object.modifier_apply(modifier="thin")
                count = kit.triangles(o)
            # The normal map keeps the crisp edges, so few vertices need splitting.
            o.data.set_sharp_from_angle(angle=math.radians(62))
            total += count
            print(o.name, count)
            objs.append(o)
            shares.append(SHARE[kind])
    groups.append((name, objs, shares))
print("triangles", total, flush=True)
for name, objs, shares in groups:
    for o in objs:
        for layer in [x for x in o.data.uv_layers]:
            layer.name = "p"
        o.data.uv_layers.active = o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers["UVMap"].active_render = True
    unwrap(objs, shares)
    bake(objs, name)
everything = [o for _, objs, _ in groups for o in objs]
for o in everything:
    o.data.uv_layers.remove(o.data.uv_layers["p"])
if os.environ.get("LOOK"):
    for o in everything:
        kind, rank = o.name.split("_")
        o.location = (int(rank) * 0.75, 0, 0)
    for kind in {**WEAPONS, **WORN}:
        preview("look_" + kind, [o for o in everything if o.name.startswith(kind + "_")], 900, 20 if kind not in WEAPONS else -65, 0.2, 1.1)
for o in everything:
    o.location = (0, 0, 0)
select(everything)
path = os.path.join(OUT, "gear.glb")
bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_animations=False, export_image_format="AUTO", export_yup=True)
print("gear.glb", os.path.getsize(path))
