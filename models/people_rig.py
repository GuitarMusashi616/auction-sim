"""The skeleton of the people: joints inside the base body, bone frames that match
the animation library, skin weights, and the reshaping of the body for each race.

The base body stands with lowered arms. Bones keep the axes of the library, so its
clips play on every race although the bodies are bound in their own pose."""

from people_kit import *

SIDES = ("l", "r")
FINGERS = ("index", "middle", "ring", "pinky")
# Joints of the left side inside the male body. The right side is mirrored.
MIDDLE = {
    "root": (0, 0, 0),
    "pelvis": (0, 0.0, 0.925),
    "spine_01": (0, 0.01, 1.0),
    "spine_02": (0, 0.012, 1.11),
    "spine_03": (0, 0.018, 1.23),
    "neck_01": (0, 0.012, 1.405),
    "Head": (0, -0.022, 1.5),
    "jaw": (0, -0.048, 1.532),
}
LEFT = {
    "clavicle": (0.02, -0.03, 1.375),
    "upperarm": (0.172, 0.015, 1.368),
    "lowerarm": (0.268, 0.006, 1.125),
    "hand": (0.363, -0.05, 0.9),
    "index_01": (0.402, -0.115, 0.832),
    "index_02": (0.419, -0.143, 0.79),
    "index_03": (0.42, -0.16, 0.762),
    "index_tip": (0.421, -0.169, 0.742),
    "middle_01": (0.405, -0.094, 0.83),
    "middle_02": (0.428, -0.122, 0.772),
    "middle_03": (0.433, -0.137, 0.741),
    "middle_tip": (0.432, -0.146, 0.718),
    "ring_01": (0.402, -0.073, 0.826),
    "ring_02": (0.427, -0.096, 0.769),
    "ring_03": (0.429, -0.107, 0.737),
    "ring_tip": (0.429, -0.116, 0.714),
    "pinky_01": (0.397, -0.055, 0.82),
    "pinky_02": (0.419, -0.064, 0.768),
    "pinky_03": (0.423, -0.063, 0.744),
    "pinky_tip": (0.425, -0.067, 0.722),
    "thumb_01": (0.366, -0.08, 0.876),
    "thumb_02": (0.368, -0.127, 0.841),
    "thumb_03": (0.369, -0.154, 0.823),
    "thumb_tip": (0.369, -0.179, 0.806),
    "thigh": (0.088, 0.0, 0.885),
    "calf": (0.13, 0.012, 0.478),
    "foot": (0.173, 0.052, 0.085),
    "ball": (0.207, -0.078, 0.022),
    "toe_tip": (0.225, -0.15, 0.014),
    "eye": (0.0329, -0.1218, 1.5741),
}
PARENT = {
    "pelvis": "root",
    "spine_01": "pelvis",
    "spine_02": "spine_01",
    "spine_03": "spine_02",
    "neck_01": "spine_03",
    "Head": "neck_01",
    "jaw": "Head",
}
for s in SIDES:
    chain = {
        "clavicle": "spine_03",
        "upperarm": "clavicle",
        "lowerarm": "upperarm",
        "hand": "lowerarm",
        "thigh": "pelvis",
        "calf": "thigh",
        "foot": "calf",
        "ball": "foot",
        "eye": "Head",
        "lid": "Head",
    }
    for f in (*FINGERS, "thumb"):
        chain |= {f + "_01": "hand", f + "_02": f + "_01", f + "_03": f + "_02"}
    for bone, parent in chain.items():
        middle = parent in ("spine_03", "pelvis", "Head")
        PARENT[f"{bone}_{s}"] = parent if middle else f"{parent}_{s}"
BONES = ["root", *PARENT]
INDEX = {b: i for i, b in enumerate(BONES)}


def joints():
    out = {k: np.array(v, dtype=float) for k, v in MIDDLE.items()}
    for k, v in LEFT.items():
        out[k + "_l"] = np.array(v, dtype=float)
        out[k + "_r"] = np.array(v, dtype=float) * (-1, 1, 1)
    for s in SIDES:
        out["lid_" + s] = out["eye_" + s].copy()
    return out


def towards(b):
    """The joint a bone points at."""
    stem, _, s = b.rpartition("_")
    if stem.endswith("_03") and s in SIDES:
        return stem[:-3] + "_tip_" + s
    follow = {
        "pelvis": "spine_01",
        "spine_01": "spine_02",
        "spine_02": "spine_03",
        "spine_03": "neck_01",
        "neck_01": "Head",
        f"clavicle_{s}": f"upperarm_{s}",
        f"upperarm_{s}": f"lowerarm_{s}",
        f"lowerarm_{s}": f"hand_{s}",
        f"hand_{s}": f"middle_01_{s}",
        f"thigh_{s}": f"calf_{s}",
        f"calf_{s}": f"foot_{s}",
        f"foot_{s}": f"ball_{s}",
        f"ball_{s}": f"toe_tip_{s}",
    }
    if b in follow:
        return follow[b]
    if stem[-3:] in ("_01", "_02"):
        return f"{stem[:-1]}{int(stem[-1]) + 1}_{s}"
    return None


def swing(a, b):
    """The smallest rotation from one direction to another."""
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def frame(x, y):
    x = unit(x)
    y = unit(np.asarray(y) - x * np.dot(x, y))
    return np.stack([x, y, np.cross(x, y)], axis=1)


class Skeleton:
    """Bone axes and offsets for one set of joints."""

    def __init__(self, at, library):
        self.at = at
        axes, heads = library
        turn = {}
        for b in BONES:
            up = turn.get(PARENT.get(b), np.eye(3))
            aim = towards(b)
            stem, _, s = b.rpartition("_")
            if stem == "hand":
                lib = frame(heads[f"middle_01_{s}"] - heads[b], heads[f"pinky_01_{s}"] - heads[f"index_01_{s}"])
                own = frame(at[f"middle_01_{s}"] - at[b], at[f"pinky_01_{s}"] - at[f"index_01_{s}"])
                turn[b] = own @ lib.T
            elif stem in ("upperarm", "lowerarm", "thigh", "calf", "foot", "ball") or stem[-3:] in ("_01", "_02", "_03") and s in SIDES:
                if stem == "thigh":
                    # The base body stands with its feet and knees turned out.
                    out = at[f"ball_{s}"] - at[f"foot_{s}"]
                    up = np.array(Matrix.Rotation(0.7 * math.atan2(out[0], -out[1]), 3, "Z"))
                tip = heads.get(aim, None)
                if tip is None:
                    tip = heads[f"{stem[:-3]}_04_leaf_{s}"] if stem != "ball" else heads[f"ball_leaf_{s}"]
                turn[b] = swing(up @ (tip - heads[b]), at[aim] - at[b]) @ up
            else:
                turn[b] = np.eye(3)
        self.turn = turn
        self.axes = {b: turn[b] @ axes.get(b, np.eye(3)) for b in BONES}
        self.offset = {b: self.axes[p].T @ (at[b] - at[p]) for b, p in PARENT.items()}
        self.local = {b: self.axes[p].T @ self.axes[b] for b, p in PARENT.items()}

    def matrix(self, b):
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = self.axes[b], self.at[b]
        return m

    def armature(self, name, extra=()):
        """A Blender armature. Extra adds sockets as (name, parent, 4x4 matrix)."""
        data = bpy.data.armatures.new(name)
        rig = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(rig)
        paint.select([rig])
        bpy.ops.object.mode_set(mode="EDIT")
        for b, parent, m in [(b, PARENT.get(b), self.matrix(b)) for b in BONES] + list(extra):
            bone = data.edit_bones.new(b)
            bone.head, bone.tail = (0, 0, 0), (0, 0.04, 0)
            bone.matrix = Matrix(m.tolist())
            if parent:
                bone.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        return rig


class Library:
    """Both animation packs. Pose returns the turn of every bone, in the names of pack
    2, and the place of the pelvis, all in armature space."""

    def __init__(self):
        self.rigs, self.actions = [], {}
        for pack in (2, 1):
            rig, meshes, actions = paint.skeleton(pack)
            for o in meshes:
                bpy.data.objects.remove(o)
            rig.hide_render = True
            spots = {b.name: np.r_[b.head_local, b.tail_local] for b in rig.data.bones}
            if pack == 2:
                self.axes = {b.name: np.array(b.matrix_local.to_3x3().normalized()) for b in rig.data.bones}
                self.heads = {b.name: np.array(b.head_local) for b in rig.data.bones}
                self.spots = spots
            names = {n: min(self.spots, key=lambda k: np.abs(self.spots[k] - p).sum()) for n, p in spots.items()}
            self.rigs.append((rig, names))
            for name, action in actions.items():
                self.actions[name.partition(".")[0]] = (len(self.rigs) - 1, action)
        self.cache = {}

    def __iter__(self):
        return iter((self.axes, self.heads))

    def length(self, name):
        return self.actions[name][1].frame_range[1]

    def pose(self, name, at):
        """At is a frame of the pack, 24 a second."""
        key = (name, round(float(at), 2))
        if key not in self.cache:
            which, action = self.actions[name]
            rig, names = self.rigs[which]
            rig.animation_data_create()
            rig.animation_data.action = action
            if action.slots:
                rig.animation_data.action_slot = action.slots[0]
            bpy.context.scene.frame_set(int(key[1]), subframe=key[1] % 1)
            turns = {names[b.name]: np.array(b.matrix.to_3x3().normalized()) for b in rig.pose.bones}
            self.cache[key] = turns, np.array(rig.pose.bones[self.hip(rig, names)].matrix.translation)
        return self.cache[key]

    @staticmethod
    def hip(rig, names):
        return next(n for n, k in names.items() if k == "pelvis")


class Base:
    """The CC0 body, once divided, with weights. Male and female share vertices."""

    def __init__(self):
        self.shape = {}
        for sex in ("male", "female"):
            o = paint.body(f"GEO-body_{sex}_realistic")
            o.location = (0, 0, 0)
            o.modifiers[0].levels = 1
            bpy.context.view_layer.update()
            fine = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = bpy.data.meshes.new_from_object(fine)
            self.shape[sex] = coords(mesh)
            if sex == "male":
                self.coarse = o.copy()
                self.coarse.data = o.data.copy()
                self.coarse.modifiers.clear()
                self.count = len(o.data.vertices)
                self.edges = np.array([e.vertices[:] for e in o.data.edges])
                self.quads = faces(o.data)
                self.fine = faces(mesh)
                self.mesh = mesh
                self.fine_uv = np.empty(len(mesh.loops) * 2)
                mesh.uv_layers[0].data.foreach_get("uv", self.fine_uv)
                self.fine_uv = self.fine_uv.reshape(-1, 4, 2)
                # The scan spreads its islands over several tiles.
                self.fine_uv -= np.floor(self.fine_uv.mean(1, keepdims=True))
                self.uv = np.empty(len(o.data.loops) * 2)
                o.data.uv_layers[0].data.foreach_get("uv", self.uv)
                loops = [(*q.loop_indices, q.loop_indices[-1])[:4] for q in o.data.polygons]
                self.uv = self.uv.reshape(-1, 2)[np.array(loops)]
                self.uv -= np.floor(self.uv.mean(1, keepdims=True))
            bpy.data.objects.remove(o)
        self.weights = self.heat()
        self.anchor()

    def refine(self, values):
        """Carries values from the coarse vertices to the divided mesh."""
        quads = values[self.quads].mean(1)
        return np.concatenate([values, values[self.edges].mean(1), quads])

    def heat(self):
        at = joints()
        bones = [b for b in BONES if b.split("_")[0] not in ("root", "eye", "lid", "jaw")]
        data = bpy.data.armatures.new("Heat")
        rig = bpy.data.objects.new("Heat", data)
        scene = bpy.context.scene.collection.objects
        scene.link(rig)
        scene.link(self.coarse)
        paint.select([rig])
        bpy.ops.object.mode_set(mode="EDIT")
        for b in bones:
            bone = data.edit_bones.new(b)
            tip = towards(b)
            bone.head = at[b]
            bone.tail = at[tip] if tip else at[b] + (0, 0, 0.13)
        bpy.ops.object.mode_set(mode="OBJECT")
        paint.select([self.coarse, rig])
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        w = np.zeros((self.count, len(BONES)))
        groups = {g.index: INDEX[g.name] for g in self.coarse.vertex_groups}
        for v in self.coarse.data.vertices:
            for g in v.groups:
                w[v.index, groups[g.group]] = g.weight
        bpy.data.objects.remove(rig)
        co = self.shape["male"][: self.count]
        # Skull and neck turn as solid parts with a soft border below the jaw.
        x, y, z = co.T
        skull = smoothstep(-0.028, 0.02, z - (1.478 + 0.45 * y)) * (np.abs(x) < 0.13)
        neck = smoothstep(-0.035, 0.035, z - (1.408 + 0.25 * y)) * smoothstep(0.13, 0.07, np.abs(x))
        for b in ("Head", "neck_01"):
            w[:, INDEX[b]] = 0
        w *= ((1 - neck) * (1 - skull))[:, None]
        w[:, INDEX["neck_01"]] += neck * (1 - skull)
        w[:, INDEX["Head"]] += skull
        for _ in range(2):
            w = self.soften(w)
        return w / np.maximum(w.sum(1, keepdims=True), 1e-9)

    def soften(self, values, amount=0.5):
        total = np.zeros_like(values)
        n = np.zeros(len(values))
        a, b = self.edges.T
        np.add.at(total, a, values[b])
        np.add.at(total, b, values[a])
        np.add.at(n, a, 1)
        np.add.at(n, b, 1)
        return values * (1 - amount) + amount * total / n.reshape(-1, *[1] * (values.ndim - 1))

    def anchor(self):
        """Joints as blends of nearby vertices, so that they follow any new shape."""
        co = self.shape["male"][: self.count]
        self.blend = {}
        for name, p in joints().items():
            if name == "root":
                continue
            near = np.argsort(((co - p) ** 2).sum(1))[:40]
            q = np.c_[co[near], np.ones(40)].T
            w = np.linalg.pinv(q) @ np.r_[p, 1]
            self.blend[name] = (near, w)

    def joints(self, co):
        out = {k: w @ co[near] for k, (near, w) in self.blend.items()}
        out["root"] = np.zeros(3)
        for k, p in out.items():
            stem, _, s = k.rpartition("_")
            if s == "r":
                out[k] = out[stem + "_l"] * (-1, 1, 1)
            elif s != "l":
                p[0] = 0
        return out


def reshape(co, weights, at, sizes, high=None):
    """Stretches a body bone by bone. Sizes maps a bone, without its side, to its
    length and thickness factors. Returns the new vertices and joints."""
    moved, new = {}, {"root": np.zeros(3)}
    along = {}
    for b in BONES[1:]:
        stem = b.rpartition("_")[0] if b[-2:] in ("_l", "_r") else b
        size = sizes.get(stem, sizes.get(stem.split("_")[0], (1, 1)))
        length, *thick = size if isinstance(size, tuple) else (size, size)
        thick = thick if len(thick) == 2 else thick * 2
        tip = towards(b)
        d = unit(at[tip] - at[b]) if tip else np.array([0, 0, 1.0])
        # Side runs left to right, the third axis front to back.
        side = unit(np.cross(d, (0, -1, 0))) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0])
        deep = np.cross(d, side)
        along[b] = length * np.outer(d, d) + thick[0] * np.outer(side, side) + thick[1] * np.outer(deep, deep)
    tips = {towards(b): b for b in BONES[1:] if towards(b) and "tip" in towards(b)}
    for k in [*BONES[1:], *tips]:
        parent = PARENT.get(k) or tips.get(k)
        new[k] = new[parent] + (along[parent] @ (at[k] - at[parent]) if parent != "root" else at[k])
    out = np.zeros_like(co)
    total = np.zeros(len(co))
    for b in BONES[1:]:
        w = weights[:, INDEX[b]]
        k = w > 1e-5
        if not k.any():
            continue
        out[k] += w[k, None] * (new[b] + (co[k] - at[b]) @ along[b].T)
        total[k] += w[k]
    out /= total[:, None]
    # Feet stay on the floor.
    lift = out[:, 2].min()
    out[:, 2] -= lift
    for k in new:
        if k != "root":
            new[k] = new[k] - (0, 0, lift)
    return out, new
