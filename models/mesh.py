"""Mesh drafting helpers. Z up, character fronts toward -Y. Measurements in metres."""

import bpy, math, random, os
from math import pi, sin, cos, sqrt
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from functools import lru_cache

random.seed(21)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.meshes):
    if not m.users:
        bpy.data.meshes.remove(m)
tau = 2 * pi


def begin():
    global verts, faces, shades, smooth
    verts, faces, shades, smooth = [], [], [], []


begin()


@lru_cache(None)
def rgb(c):
    return tuple((int(c[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def shape(v, f, c, soft=True):
    n = len(verts)
    verts.extend(v)
    faces.extend(tuple(n + i for i in a) for a in f)
    shades.extend([rgb(c)] * len(v))
    smooth.extend([soft] * len(f))


def rings(rows, c, soft=True):
    n = len(rows[0])
    f = [
        (i + j, i + (j + 1) % n, i + n + (j + 1) % n, i + n + j)
        for i in range(0, (len(rows) - 1) * n, n)
        for j in range(n)
    ]
    f.extend([tuple(reversed(range(n))), tuple(range((len(rows) - 1) * n, len(rows) * n))])
    shape([a for r in rows for a in r], f, c, soft)


def loft(x, y, sections, c, n=18, soft=True):
    # Sections: height, width radius, depth radius, offset in depth, lateral offset
    rows = []
    for a in sections:
        z, w, d, dy, dx = (list(a) + [0, 0])[:5]
        rows.append([(x + dx + w * cos(t * tau / n), y + dy + d * sin(t * tau / n), z) for t in range(n)])
    rings(rows, c, soft)


def oval(p, r, c, n=12, tilt=0):
    x, y, z = p
    w, d, h = r
    rows = []
    for i in range(n // 2 + 1):
        a = (i / (n // 2) - 0.5) * 3.12
        rows.append(
            [
                (
                    x + w * cos(a) * cos(t * tau / n) * cos(tilt) - h * sin(a) * sin(tilt),
                    y + d * cos(a) * sin(t * tau / n),
                    z + h * sin(a) * cos(tilt) + w * cos(a) * cos(t * tau / n) * sin(tilt),
                )
                for t in range(n)
            ]
        )
    rings(rows, c)


def tube(path, c, n=10, soft=True):
    rows = []
    pts = [V(p[:3]) for p in path]
    axis = None
    for i, p in enumerate(pts):
        direction = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
        if axis is None:
            axis = direction.orthogonal().normalized()
        side = direction.cross(axis).normalized()
        axis = side.cross(direction).normalized()
        rows.append([p + (axis * cos(t * tau / n) + side * sin(t * tau / n)) * path[i][3] for t in range(n)])
    rings(rows, c, soft)


def rod(p, q, r, c, n=10):
    tube([(*p, r), (*q, r)], c, n)


def box(p, size, c, b=0.015, angle=0, axis="Z"):
    x, y, z = [i / 2 for i in size]
    b = min(b, x * 0.7, y * 0.7, z * 0.7)
    mat = Matrix.Rotation(angle, 3, axis)
    rows = []
    for h, w, d in [(-z, x - b, y - b), (-z + b, x, y), (z - b, x, y), (z, x - b, y - b)]:
        rows.append(
            [
                V(p) + mat @ V((u, v, h))
                for u, v in [
                    (-w + b, -d),
                    (w - b, -d),
                    (w, -d + b),
                    (w, d - b),
                    (w - b, d),
                    (-w + b, d),
                    (-w, d - b),
                    (-w, -d + b),
                ]
            ]
        )
    rings(rows, c, False)


def band(x, y, z, r, h, c, n=18):
    loft(x, y, [(z - h / 2, r, r), (z + h / 2, r, r)], c, n)


def finish(name, reach=0.35, samples=6):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", smooth)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    # Bake short-range ambient occlusion into the vertex paint for the web renderer.
    tree = BVHTree.FromPolygons(verts, faces)
    paint = mesh.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    directions = [
        V((math.cos(t * 2.4), math.sin(t * 2.4), ((t + 0.5) / samples - 0.5) * 2)).normalized()
        for t in range(samples)
    ]
    for v, col, base in zip(mesh.vertices, paint.data, shades):
        normal = v.normal
        p = v.co + normal * 0.002
        occ = 0
        for d in directions:
            direction = normal * 0.56 + (d if d.dot(normal) > 0 else -d)
            dist = tree.ray_cast(p, direction, reach)[3]
            if dist is not None:
                occ += 1 - dist / reach
        factor = max(0.21, 1 - occ / samples * 0.86)
        col.color = (*(min(1, a * factor) for a in base), 1)
    mesh.color_attributes.active_color = paint
    begin()


def publish(name):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(name + ".blend"))
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(name + ".glb"),
        export_format="GLB",
        export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True,
        export_materials="NONE",
        export_animations=False,
        export_texcoords=False,
    )
    return {
        "version": bpy.app.version_string,
        "meshes": len(bpy.data.objects),
        "vertices": sum(len(o.data.vertices) for o in bpy.data.objects),
        "size": os.path.getsize(name + ".glb"),
    }


gold = "e9ab48"
bronze = "a4682e"
iron = "374050"
steel = "96a6b1"
leather = "522b21"
black = "21191d"
cream = "efdbac"


def sculpt(c, voxel=0.008):
    """Fuse overlapping skin volumes before smoothing and painting the face."""
    global verts, faces, smooth, shades
    skin = rgb(c)
    skin_ids = {i for i, v in enumerate(shades) if v == skin}
    selection = {v: i for i, v in enumerate(sorted(skin_ids))}
    saved = (v for v in range(len(verts)) if v not in skin_ids)
    saved = {v: i for i, v in enumerate(saved)}
    data = bpy.data.meshes.new("Skin")
    data.from_pydata(
        [verts[i] for i in selection],
        [],
        [tuple(selection[i] for i in f) for f in faces if f[0] in selection],
    )
    data.update()
    ob = bpy.data.objects.new("Sculpt", data)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    data.remesh_voxel_size = voxel
    data.remesh_voxel_adaptivity = 0.04
    bpy.ops.object.voxel_remesh()
    mod = ob.modifiers.new("Soften", "SMOOTH")
    mod.factor = 1.15
    mod.iterations = 7
    bpy.ops.object.modifier_apply(modifier=mod.name)
    verts = [verts[i] for i in saved]
    shades = [shades[i] for i in saved]
    smooth = [s for s, f in zip(smooth, faces) if f[0] in saved]
    faces = [tuple(saved[i] for i in f) for f in faces if f[0] in saved]
    shape([v.co.copy() for v in ob.data.vertices], [list(f.vertices) for f in ob.data.polygons], c)
    bpy.data.objects.remove(ob, do_unlink=True)
