"""The picture studio for icons: one camera, one set of lights, one kind of backdrop."""

import bpy, math, os
import numpy as np
from mathutils import Euler, Matrix, Vector
from paint import Nodes, OUT, reset
import gear_kit as kit

# How each kind is held up to the camera: turns in degrees around the shaft, toward
# the viewer and in the picture plane, then zoom and the share of the length to
# center on. Zoom over 1 crops, which keeps long things readable at 46 pixels.
POSES = {
    "sword": (-72, 16, 45, 1.2, 0.5),
    "dagger": (-70, 14, 45, 1.04, 0.5),
    "mace": (-62, 16, 42, 1.32, 0.66),
    "axe": (-74, 14, 40, 1.22, 0.64),
    "bow": (-66, 10, 40, 1.22, 0.55),
    "pistol": (-66, 12, -36, 1.12, 0.5),
    "rifle": (-64, 12, -42, 1.36, 0.45),
    "staff": (-68, 14, 42, 2.15, 0.79),
    "wand": (-68, 14, 44, 1.1, 0.55),
    "helm": (-32, 14, 0, 1.0, 0.5),
    "hood": (-30, 10, 0, 1.0, 0.5),
    "cap": (-34, 12, 0, 1.0, 0.5),
    "goggles": (-26, 16, -12, 1.02, 0.5),
    "cloak": (205, 8, 8, 1.0, 0.5),
    "pack": (208, 14, 8, 1.0, 0.5),
    "gadget": (-24, 12, 10, 1.0, 0.5),
    "ward": (-20, 8, 12, 1.0, 0.5),
    "bracers": (-28, 20, 38, 1.0, 0.5),
    "cuffs": (-28, 20, 38, 1.0, 0.5),
    "bands": (-28, 20, 38, 1.0, 0.5),
    "mail": (-24, 8, 6, 1.0, 0.5),
    "plate": (-24, 8, 6, 1.0, 0.5),
    "robe": (-22, 6, 6, 1.0, 0.5),
    "jerkin": (-24, 8, 6, 1.0, 0.5),
}


def studio(size=256, samples=48):
    """Clears the scene and sets up what every icon shares."""
    scene = reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.use_persistent_data = False
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    cam.data.lens = 90
    scene.collection.objects.link(cam)
    scene.camera = cam
    # Sizes and distances follow an item one unit across.
    for label, power, color, at, wide in (
        ("Key", 105, (1, 0.83, 0.63), (-1.5, -1.7, 2.0), 1.0),
        ("Rim", 80, (0.5, 0.72, 1), (1.9, 1.3, 0.9), 0.9),
        ("Back", 45, (0.62, 0.78, 1), (-1.4, 1.7, 0.7), 0.8),
        ("Fill", 16, (0.75, 0.82, 1), (1.4, -2.2, -0.9), 2.0),
    ):
        lamp = bpy.data.objects.new(label, bpy.data.lights.new(label, "AREA"))
        lamp.data.energy, lamp.data.color, lamp.data.size = power, color, wide
        lamp.location = at
        lamp.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    # Metal needs something to mirror: a warm window, a cool wall and a dark floor.
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    nd = Nodes(tree)
    way = nd.add("NewGeometry").outputs["Incoming"]

    def lamp(direction, low, high):
        d = nd.add("VectorMath", i0=way, i1=tuple(-Vector(direction).normalized()))
        d.operation = "DOT_PRODUCT"
        return nd.ramp(d.outputs["Value"], low, high)

    sky = nd.mix(lamp((0, 0, 1), -0.5, 0.7), (0.012, 0.012, 0.018, 1), (0.12, 0.125, 0.15, 1))
    sky = nd.mix(lamp((-0.8, -0.9, 0.9), 0.55, 0.92), sky, (1.0, 0.85, 0.64, 1))
    sky = nd.mix(lamp((1, -0.25, 0.25), 0.8, 0.93), sky, (0.3, 0.46, 0.75, 1))
    back = tree.nodes["Background"]
    tree.links.new(sky, back.inputs[0])
    back.inputs[1].default_value = 1.9
    return scene


def pose(parts, view, fill=0.9):
    """Turns the item and scales it so that it fills the frame."""
    turn, lean, roll, zoom, at = view
    m = Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "Z")
    pts = np.vstack([np.array([v.co for v in o.data.vertices]) for o in parts])
    # Guns are longest from front to back, everything else along the shaft.
    span = np.ptp(pts, axis=0)
    long = 1 if span[1] > span[2] else 2
    low, high = pts[:, long].min(), pts[:, long].max()
    pts = pts @ np.array(m.to_3x3()).T
    a, b = pts.min(0), pts.max(0)
    size = zoom * fill / max(b[0] - a[0], b[2] - a[2])
    mid = (a + b) / 2
    if zoom > 1.01:
        # Crop around a chosen place on the shaft, but never past the end.
        middle = Vector((0, 0, 0.05) if long == 1 else (0, 0, 0))
        middle[long] = low + (high - low) * at
        spot = np.array(m.to_3x3() @ middle)
        room = 0.5 * fill / size
        for i in (0, 2):
            if b[i] - a[i] > 2 * room * 0.94:
                mid[i] = min(max(spot[i], a[i] + room * 0.94), b[i] - room * 0.94)
    place = Matrix.Scale(size, 4) @ Matrix.Translation(-mid) @ m
    for o in parts:
        o.matrix_world = place
    cam = bpy.context.scene.camera
    # Field of view of a 90 mm lens on a 36 mm sensor.
    cam.location = (0, -90 / 36, 0)
    cam.rotation_euler = Euler((math.pi / 2, 0, 0))


def shoot(name="shot"):
    """Renders and returns linear RGBA, top row first."""
    scene = bpy.context.scene
    path = os.path.join(OUT, "tmp_" + name + ".exr")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    os.remove(path)
    return px.reshape(h, w, 4)[::-1].copy()


def blur(a, r):
    """Gaussian blur along both axes, mirrored at the borders."""
    k = max(1, int(r * 3))
    w = np.exp(-0.5 * (np.arange(-k, k + 1) / r) ** 2)
    w /= w.sum()
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (k, k)
        p = np.pad(a, pad, mode="reflect" if a.shape[axis] > k else "edge")
        a = sum(w[i] * np.take(p, range(i, i + a.shape[axis]), axis) for i in range(2 * k + 1))
    return a


def cloud(size, seed, scale):
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size))
    for f, w in ((1, 1.0), (2.2, 0.6), (5, 0.35)):
        got = blur(rng.standard_normal((size, size)), size * scale / f)
        out += w * got / (got.std() + 1e-9)
    return out / 1.95


def backdrop(size, tint, seed, light=1.0):
    """Dark brushed paint, lighter behind the item."""
    y, x = np.mgrid[0:size, 0:size] / (size - 1) - 0.5
    # Strokes run along the diagonal, against the item.
    c = cloud(size, seed, 0.09)
    streak = np.mean([np.roll(np.roll(c, i, 0), i, 1) for i in range(-size // 14, size // 14 + 1, 2)], 0)
    streak /= streak.std() + 1e-9
    fall = np.exp(-((x + 0.03) ** 2 + (y + 0.04) ** 2) / 0.085)
    v = (0.008 + 0.05 * fall * light) * (1 + 0.2 * streak + 0.06 * c)
    base = np.array(tint) / max(1e-6, np.mean(tint))
    rgb = v[..., None] * (0.35 + 0.65 * base)
    return np.clip(rgb, 0.002, 1)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def develop(shot, tint, seed, size=128, light=1.0, contrast=1.0, vivid=1.12, halo=None):
    """Item over backdrop with a shadow, bloom, a film curve and a crisp reduction."""
    big = shot.shape[0]
    rgb, a = shot[..., :3], np.clip(shot[..., 3:], 0, 1)
    back = backdrop(big, tint, seed, light)
    if halo is not None:
        around = blur(a, big * 0.07)
        back = back + around * np.array(halo) * 0.5
    fallen = blur(np.roll(np.roll(a, big // 26, 0), big // 40, 1), big / 34)
    back = back * (1 - 0.72 * fallen)
    out = rgb + back * (1 - a)
    glare = np.clip(rgb - 1.5, 0, 5)
    out = out + 0.4 * blur(glare, big / 60) + 0.35 * blur(glare, big / 18)
    # Highlights roll off by luminance, so hot metal keeps its color.
    peak = out.max(2, keepdims=True)
    rolled = np.where(peak > 0.55, 0.55 + 0.45 * (1 - np.exp(-(peak - 0.55) / 0.75)), peak)
    out = out * rolled / (peak + 1e-6)
    grey = out @ np.array([0.2126, 0.7152, 0.0722])
    out = np.clip(grey[..., None] + (out - grey[..., None]) * vivid, 0, 1)
    # Bring it down in linear light, then sharpen like a finished painting.
    step = big // size
    out = out.reshape(size, step, size, step, 3).mean((1, 3))
    out = srgb(out)
    out = np.clip(out + (out - blur(out, 0.8)) * 0.55, 0, 1)
    out = out + contrast * 0.16 * (out - 0.42) * (1 - np.abs(2 * out - 1))
    return np.clip(out, 0, 1)


def save(pixels, path, quality=88):
    """Writes an image by its extension from display-ready RGB, top row first."""
    h, w = pixels.shape[:2]
    image = bpy.data.images.new("out", w, h, alpha=False)
    full = np.dstack([pixels[::-1], np.ones((h, w))]).astype(np.float32)
    image.pixels.foreach_set(full.ravel())
    image.filepath_raw = path
    kind = path.rsplit(".", 1)[1].upper()
    image.file_format = {"JPG": "JPEG"}.get(kind, kind)
    image.save(quality=quality)
    bpy.data.images.remove(image)


def clear():
    """Removes the last item but keeps the lights."""
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        bpy.data.objects.remove(o)
    for block in (bpy.data.meshes, bpy.data.materials):
        for x in [x for x in block if not x.users]:
            block.remove(x)
    kit.forget()
