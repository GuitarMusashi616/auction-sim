"""Tiling surfaces shared by all the halls, repainted from CC0 scans.

Photographs are first simplified into brush strokes, then given painted highlights on
ridges and shade in cavities. Each is balanced to the same middle gray so that the
halls can tint it. Sources are Poly Haven textures in EMBERFALL_SOURCES/textures.
"""

import os

import bpy
import numpy as np
from paint import OUT, Nodes, publish, reset, source

reset()
# Name: source, brush size, how much of the photo's color stays, contrast, ridge
# highlights, size of the color map, relief. Normal maps are half as large.
SURFACES = {
    "wood": ("dark_wood", 2, 0.12, 0.95, 0.5, 1024, 1.0),
    "timber": ("rough_wood", 3, 0.3, 1.0, 0.75, 1024, 1.0),
    "stone": ("rock_surface", 3, 0.4, 1.1, 0.85, 1024, 1.15),
    "rock": ("dark_rock", 3, 0.3, 0.8, 0.7, 512, 1.0),
    "metal": ("rust_coarse_01", 2, 0.12, 0.8, 0.4, 512, 0.8),
    "cloth": ("rough_linen", 1, 0.0, 0.8, 0.5, 512, 1.0),
    "leather": ("brown_leather", 2, 0.2, 1.0, 0.6, 512, 1.0),
    "grass": ("leafy_grass", 6, 0.16, 0.85, 0.35, 512, 1.0),
    "bark": ("bark_brown_02", 3, 0.4, 1.0, 0.8, 512, 1.0),
    "cobble": ("cobblestone_floor_04", 3, 0.5, 0.95, 0.6, 1024, 1.0),
}


def read(name, kind):
    image = bpy.data.images.load(source(f"textures/{name}_{kind}_1k.jpg"))
    image.colorspace_settings.name = "Non-Color"
    image.scale(1024, 1024)
    w, h = image.size
    out = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(out)
    return out.reshape(h, w, 4)[..., :3]


def blur(a, r):
    """Box blur that wraps around, so tiles stay seamless."""
    for axis in (0, 1):
        a = sum(np.roll(a, k, axis) for k in range(-r, r + 1)) / (2 * r + 1)
    return a


def brush(a, r):
    """Kuwahara filter: every pixel takes the mean of its calmest neighborhood."""
    gray = a.mean(2, keepdims=True)
    mean, spread = blur(a, r), blur(gray * gray, r) - blur(gray, r) ** 2
    best, low = None, None
    for dy in (-r, r):
        for dx in (-r, r):
            m, s = np.roll(mean, (dy, dx), (0, 1)), np.roll(spread, (dy, dx), (0, 1))
            if best is None:
                best, low = m, s
            else:
                best, low = np.where(s < low, m, best), np.minimum(s, low)
    return best


def shrink(a, size):
    k = a.shape[0] // size
    return a.reshape(size, k, size, k, -1).mean((1, 3)) if k > 1 else a


def image(name, a, space):
    h, w = a.shape[:2]
    out = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4)
    out.colorspace_settings.name = space
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1))], 2)
    out.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    out.pack()
    return out


def tile(name, color, orm, normal, alpha=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    link = mat.node_tree.links.new
    shader = mat.node_tree.nodes["Principled BSDF"]

    def texture(a, label, space):
        node = n.add("TexImage")
        node.image = image(f"{name}_{label}", a, space)
        return node

    face = texture(color, "color", "sRGB")
    link(face.outputs[0], shader.inputs["Base Color"])
    if alpha:
        link(face.outputs[1], shader.inputs["Alpha"])
    if orm is not None:
        split = n.add("SeparateColor", Color=texture(orm, "orm", "Non-Color").outputs[0])
        link(split.outputs[1], shader.inputs["Roughness"])
        link(split.outputs[2], shader.inputs["Metallic"])
    if normal is not None:
        link(n.add("NormalMap", Color=texture(normal, "normal", "Non-Color").outputs[0]).outputs[0], shader.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=0.01, location=(len(made) * 0.02, 0, 0))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    made.append(obj)


made = []
for name, (file, r, tint, contrast, ridge, size, relief) in SURFACES.items():
    photo, normal, rough = read(file, "diff"), read(file, "nor_gl"), read(file, "rough")
    paint = brush(photo, r)
    # Slope changes in the normal map show where a brush would catch the light.
    n = blur(normal, 1) * 2 - 1
    curve = (np.roll(n[..., 0], -2, 1) - np.roll(n[..., 0], 2, 1)) + (np.roll(n[..., 1], -2, 0) - np.roll(n[..., 1], 2, 0))
    curve = np.clip(curve / (np.std(curve) * 3 + 1e-5), -1, 1)[..., None]
    gray = paint.mean(2, keepdims=True)
    # Large patches of light and dark would show the repeat.
    even = gray / (blur(blur(gray, 60), 60) + 1e-3)
    tone = np.clip(1 + (even - 1) * contrast, 0.25, 1.9)
    hue = paint / (gray + 1e-3)
    hue = hue / hue.mean((0, 1), keepdims=True)
    hue = 1 + (hue - 1) * tint * 1.6
    tone = tone * (1 + ridge * 0.42 * np.maximum(curve, 0) - ridge * 0.55 * np.maximum(-curve, 0))
    color = tone * hue
    # Shade leans cool and light leans warm, as a painter would mix them.
    lean = np.clip(tone - 1, -0.6, 0.6)
    color = color * (1 + lean * np.array([0.10, 0.02, -0.14]))
    color = color / color.mean() * 0.62
    rough = rough[..., :1]
    rough = 1 + (rough - rough.mean()) * 2.2 - 0.18 * np.maximum(curve, 0)
    orm = np.concatenate([np.ones_like(rough), rough * 0.72, np.ones_like(rough)], 2)
    flat = normal * 2 - 1
    flat[..., :2] *= relief
    flat = flat / np.linalg.norm(flat, axis=2, keepdims=True)
    tile(name, shrink(color, size), shrink(orm, 256), shrink(flat * 0.5 + 0.5, size // 2))
    print(name, color.mean((0, 1)), color.std())

# A spray of leaves on a twig, painted here. Normals come from the model.
rng = np.random.default_rng(4)
S = 512
yy, xx = np.mgrid[0:S, 0:S] / S
leaf = np.zeros((S, S, 4))
leaf[..., :3] = (0.30, 0.36, 0.16)
for i in range(150):
    a = rng.uniform(0, 2 * np.pi)
    d = 0.42 * (1 - i / 150) ** 0.6
    x, y = 0.5 + d * np.cos(a), 0.5 + d * np.sin(a)
    turn = a + rng.normal(0, 0.7)
    size = rng.uniform(0.05, 0.075)
    u = (xx - x) * np.cos(turn) + (yy - y) * np.sin(turn)
    v = -(xx - x) * np.sin(turn) + (yy - y) * np.cos(turn)
    t = np.clip(u / size * 0.5 + 0.5, 0, 1)
    wide = size * 0.52 * np.sin(np.pi * t ** 0.75)
    inside = (np.abs(u) < size) & (np.abs(v) < wide)
    base = np.array([0.55, 0.66, 0.27]) * rng.uniform(0.62, 1.12) * np.array([rng.uniform(0.9, 1.2), 1, rng.uniform(0.7, 1.1)])
    side = np.where(v > 0, 1.13, 0.88) * (0.78 + 0.35 * t)
    side = np.where(np.abs(v) < size * 0.05, side * 1.25, side)
    rim = np.clip((wide - np.abs(v)) / (size * 0.12), 0, 1)
    side = side * (0.72 + 0.28 * rim)
    leaf[inside, :3] = (base * side[..., None])[inside]
    leaf[inside, 3] = 1
tile("leaves", leaf, None, None, alpha=True)
publish("halls_surfaces", made)
# Loose copies to look at.
if OUT:
    for obj in made:
        i = bpy.data.images[obj.name + "_color"]
        i.filepath_raw = os.path.join(OUT, obj.name + ".png")
        i.file_format = "PNG"
        i.save()
