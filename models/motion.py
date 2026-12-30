"""Clips for monsters, written as keys on named controls and solved in Python.

Controls, all relative to the stance:
  root, root_r        offset and turn of the whole body around the pelvis
  <bone>              turn in degrees around the world's x, y and z at rest
  s:<bone>            scale, given as a difference from 1
  <limb>              offset of a planted foot or a held hand
  <limb>_r            turn of the last long bone of that limb around its tip
  <limb>_p            twist of the knee or elbow around the limb
  free, <limb>_f      from 0 to 1, how far feet leave the ground to follow the body
Positive x pitches the front down, since monsters face -Y.
"""

import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion

FPS = 40
# Same as actor.js: length and moment of contact.
CLIPS = {
    "idle": (3.0, None),
    "attack": (0.9, 0.45),
    "special": (1.2, 0.7),
    "hurt": (0.45, None),
    "dodge": (0.5, None),
    "fall": (1.0, None),
}


def wave(amount, times=1, phase=0.0, length=3.0):
    """A looping sway for idle. Times must be whole."""
    amount = np.atleast_1d(np.asarray(amount, float))
    return lambda t: amount * math.sin(2 * math.pi * (times * t / length + phase))


def curve(keys, t):
    """Smooth through the keys, flat at peaks, never overshooting."""
    ts = [k[0] for k in keys]
    vs = [np.atleast_1d(np.asarray(k[1], float)) for k in keys]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    i = next(i for i in range(len(ts) - 1) if t <= ts[i + 1])

    def slope(j):
        if j == 0 or j == len(ts) - 1:
            return np.zeros_like(vs[j])
        a = (vs[j] - vs[j - 1]) / (ts[j] - ts[j - 1])
        b = (vs[j + 1] - vs[j]) / (ts[j + 1] - ts[j])
        m = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
        return m

    h = ts[i + 1] - ts[i]
    u = (t - ts[i]) / h
    return (
        vs[i] * (2 * u**3 - 3 * u**2 + 1)
        + slope(i) * h * (u**3 - 2 * u**2 + u)
        + vs[i + 1] * (-2 * u**3 + 3 * u**2)
        + slope(i + 1) * h * (u**3 - u**2)
    )


def rot(v):
    return Euler([math.radians(a) for a in v]).to_matrix()


def frame_of(d, n):
    d = d.normalized()
    n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


class Motion:
    """Limbs map a name to (upper, lower, last[, toe]). The toe stays level with the
    ground. Loose maps a bone to (stiffness, damping[, hang]) and trails behind."""

    def __init__(self, rig, body, bones, limbs={}, loose={}, stance={}, root=None):
        self.rig, self.body, self.bones = rig, body, bones
        self.limbs, self.loose = limbs, loose
        self.stance = {k: v[0][1] for k, v in self.both({k: [(0, v)] for k, v in stance.items()}).items()}
        self.root = root or next(iter(bones))
        self.rest = {n: rig.data.bones[n].matrix_local.copy() for n in bones}
        self.head = {n: Vector(h) for n, (_, h, _) in bones.items()}
        self.tail = {n: Vector(t) for n, (_, _, t) in bones.items()}
        self.owner = {b: (name, i) for name, chain in limbs.items() for i, b in enumerate(chain)}
        self.clips = {}
        rig.rotation_mode = "QUATERNION"
        for b in rig.pose.bones:
            b.rotation_mode = "QUATERNION"
        if not rig.animation_data:
            rig.animation_data_create()
        bpy.context.scene.render.fps = FPS

    def both(self, keys):
        """A star in a name stands for both sides, mirrored."""
        full = {}
        for k, v in keys.items():
            if "*" not in k:
                full[k] = v
                continue
            full[k.replace("*", "L")] = v
            one = k.replace("*", "R")
            # Offsets flip across the body one way and turns the other.
            sign = (-1,) if one.endswith("_p") else (1,) if one.endswith("_f") else (-1, 1, 1) if one in self.limbs else (1, 1, 1) if one[:2] == "s:" else (1, -1, -1)
            full[one] = (
                [(a, np.resize(b, len(sign)) * sign) for a, b in v]
                if not callable(v)
                else (lambda t, v=v, sign=sign: np.resize(v(t), len(sign)) * sign)
            )
        return full

    def value(self, keys, name, t, size=3, zero=0.0):
        out = np.zeros(size) + np.asarray(self.stance.get(name, zero), float)
        k = keys.get(name)
        if k is not None:
            out = out + np.resize(k(t) if callable(k) else curve(k, t), size)
        return out

    def solve(self, keys, t, loose=None):
        """World change of every bone from its rest place."""
        self.limp = min(1, float(self.value(keys, "free", t, 1)[0]))
        D, posed = {}, {}
        for n, (parent, _, _) in self.bones.items():
            if n in posed:
                D[n] = posed[n]
            else:
                P = D[parent] if parent else Matrix.Identity(4)
                R = rot(self.value(keys, n, t)).to_4x4()
                h = self.head[n]
                at = Matrix.Translation(h)
                if n == self.root:
                    P = P @ Matrix.Translation(self.value(keys, "root", t))
                    R = rot(self.value(keys, "root_r", t)).to_4x4() @ R
                if n in self.owner and self.owner[n][1] == 0 and self._held(keys, self.owner[n][0]):
                    self._limb(keys, t, self.owner[n][0], P, posed)
                    D[n] = posed[n]
                else:
                    D[n] = P @ at @ R @ at.inverted()
            s = self.value(keys, "s:" + n, t)
            if np.any(s):
                at = Matrix.Translation(self.head[n])
                base = self.rest[n].to_3x3()
                S = base @ Matrix.Diagonal([1 + a for a in s]) @ base.inverted()
                D[n] = D[n] @ at @ S.to_4x4() @ at.inverted()
            if loose is not None and n in self.loose:
                D[n] = loose(n, D[n])
        return D

    def _base(self, keys, t):
        at = Matrix.Translation(self.head[self.root])
        R = rot(self.value(keys, "root_r", t)).to_4x4()
        return Matrix.Translation(self.value(keys, "root", t)) @ at @ R @ at.inverted()

    def _held(self, keys, name):
        # Feet are always planted. Arms are only held where a clip or the stance says so.
        return not name.startswith("arm") or name in keys or name in self.stance

    def _limb(self, keys, t, name, P, posed):
        chain = self.limbs[name]
        a, b, c = chain[:3]
        H, K, A, T = self.head[a], self.head[b], self.head[c], self.tail[c]
        turn = rot(self.value(keys, name + "_r", t))
        toe = T + Vector(self.value(keys, name, t))
        if name.startswith("arm"):
            # Hands follow the chest.
            toe, turn = P @ toe, P.to_3x3() @ turn
        # A freed foot leaves the ground and goes where the body goes.
        free = min(1, float(self.value(keys, "free", t, 1)[0] + self.value(keys, name + "_f", t, 1)[0]))
        carry = Quaternion()
        if free > 0:
            R = posed.get(self.root) or self._base(keys, t)
            toe = toe.lerp(R @ toe, free)
            carry = carry.slerp(R.to_quaternion(), free)
            turn = carry.to_matrix() @ turn
        ankle = toe + turn @ (A - T)
        hip = P @ H
        l1, l2 = (K - H).length, (A - K).length
        line = ankle - hip
        reach = line.length
        if reach > l1 + l2 - 0.002:
            self.over = max(self.over, reach - l1 - l2)
        d = min(max(reach, abs(l1 - l2) + 0.004), l1 + l2 - 0.002)
        way = line.normalized()
        ankle2 = hip + way * d
        old = (A - H).normalized()
        pole = (K - H) - old * (K - H).dot(old)
        swing = old.rotation_difference(way)
        twist = Quaternion(way, math.radians(self.value(keys, name + "_p", t, 1)[0]))
        pole = (twist @ (swing @ pole)).normalized()
        cos = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        knee = hip + way * l1 * cos + pole * l1 * math.sqrt(max(0, 1 - cos * cos))
        n0 = (K - H).cross(A - K)
        n1 = (knee - hip).cross(ankle2 - knee)
        if n1.length < 1e-7:
            n1 = swing @ n0
        for bone, p, q, x, y in ((a, H, K, hip, knee), (b, K, A, knee, ankle2)):
            R = frame_of(y - x, n1) @ frame_of(q - p, n0).inverted()
            posed[bone] = Matrix.Translation(x) @ R.to_4x4() @ Matrix.Translation(-p)
        posed[c] = Matrix.Translation(ankle2) @ turn.to_4x4() @ Matrix.Translation(-A)
        if len(chain) > 3:
            toes = carry.to_matrix() @ rot(self.value(keys, chain[3], t))
            at = posed[c] @ T
            posed[chain[3]] = Matrix.Translation(at) @ toes.to_4x4() @ Matrix.Translation(-T)

    def clip(self, name, keys, stay=False):
        """Keys map a control to [(time, value)] or a function of time. One-shot
        clips start and end in the stance unless they stay."""
        length = CLIPS[name][0]
        full = {}
        for k, v in keys.items():
            if not callable(v):
                v = [(a, np.atleast_1d(np.asarray(b, float))) for a, b in v]
                if v[0][0] > 0:
                    v.insert(0, (0, v[0][1] * 0))
                if v[-1][0] < length and not stay:
                    v.append((length, v[0][1]))
            full[k] = v
        full = self.both(full)
        self.over = 0
        steps = round(length * FPS)
        state, frames = {}, []
        loop = name == "idle"
        sub = 4

        def spring(dt):
            def apply(n, M):
                k, c, *hang = self.loose[n]
                head, goal = M @ self.head[n], M @ self.tail[n]
                if hang:
                    # Heavy things also pull back toward how they hung at rest.
                    way = (goal - head).lerp(self.tail[n] - self.head[n], hang[0] * (1 - self.limp))
                    goal = head + way.normalized() * (goal - head).length
                p, v = state.get(n, (goal.copy(), Vector()))
                for _ in range(sub if dt else 0):
                    v = v + ((goal - p) * k - v * c) * (dt / sub)
                    p = p + v * (dt / sub)
                L = (goal - head).length
                p = head + (p - head).normalized() * L
                state[n] = (p, v)
                q = (goal - head).rotation_difference(p - head)
                return Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ M

            return apply

        if self.loose:
            # Loops settle for one round so the ends meet.
            for i in range(steps if loop else 1):
                self.solve(full, i / FPS if loop else 0, spring(1 / FPS if loop and i else 0))
        for i in range(steps + 1):
            D = self.solve(full, i / FPS, spring(1 / FPS if i or loop else 0) if self.loose else None)
            frames.append(D)
        if loop:
            frames[-1] = frames[0]
        if stay:
            # A limp body rests on the ground, whatever shape it takes.
            for i, D in enumerate(frames):
                free = min(1, float(self.value(full, "free", i / FPS, 1)[0]))
                if free:
                    rise = 0.012 - np.percentile(self.points(D)[:, 2], 2.0)
                    # Never sink on the way down, and settle gently.
                    up = Matrix.Translation((0, 0, rise if rise > 0 else rise * free))
                    frames[i] = {n: up @ M for n, M in D.items()}
        self.clips[name] = frames
        low, end = self._floor(frames)
        print(f"  {name}: lowest {low:.3f}, end {end:.3f}, over-reach {self.over:.3f}")
        self._write(name, frames)

    def _weights(self):
        if not hasattr(self, "W"):
            me = self.body.data
            P = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", P)
            names = [g.name for g in self.body.vertex_groups]
            W = np.zeros((len(me.vertices), len(names)))
            for v in me.vertices:
                for g in v.groups:
                    W[v.index, g.group] = g.weight
            self.W, self.P, self.names = W, np.hstack([P.reshape(-1, 3), np.ones((len(W), 1))]), names
        return self.W, self.P, self.names

    def points(self, D):
        W, P, names = self._weights()
        M = np.array([np.array(D[n]) for n in names])
        return np.einsum("vb,bij,vj->vi", W, M[:, :3], P, optimize=True)

    def _floor(self, frames):
        z = [self.points(D)[:, 2].min() for D in frames[:: max(1, len(frames) // 12)]]
        return min(z), self.points(frames[-1])[:, 2].min()

    def _write(self, name, frames):
        rig = self.rig
        action = bpy.data.actions.new(f"{rig.name}|{name}")
        rig.animation_data.action = action
        count = len(frames)
        rows = {}
        for n, (parent, _, _) in self.bones.items():
            local = (self.rest[parent].inverted() @ self.rest[n]) if parent else self.rest[n]
            loc, qs, sc, last = [], [], [], None
            for D in frames:
                M = D[n] @ self.rest[n]
                if parent:
                    M = (D[parent] @ self.rest[parent]).inverted() @ M
                l, q, s = (local.inverted() @ M).decompose()
                if last and last.dot(q) < 0:
                    q.negate()
                last = q
                loc.append(l), qs.append(q), sc.append(s)
            rows[n] = loc, qs, sc
        for n, (loc, qs, sc) in rows.items():
            for path, data, rest in (("location", loc, 0), ("rotation_quaternion", qs, None), ("scale", sc, 1)):
                a = np.array([tuple(v) for v in data])
                if rest is not None and np.abs(a - rest).max() < 1e-4:
                    continue
                for i in range(a.shape[1]):
                    fc = action.fcurve_ensure_for_datablock(rig, f'pose.bones["{n}"].{path}', index=i)
                    fc.keyframe_points.add(count)
                    fc.keyframe_points.foreach_set("co", np.column_stack([np.arange(count), a[:, i]]).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * count)
                    fc.update()
        rig.animation_data.action = None
        track = rig.animation_data.nla_tracks.new()
        track.name = action.name
        track.strips.new(action.name, 0, action)
        track.mute = True

    def show(self, name, t):
        """Puts the rig into a moment of a clip, for pictures."""

        def go():
            D = self.clips[name][round(t * FPS)]
            self.rig.animation_data.action = None
            for n, (parent, _, _) in self.bones.items():
                local = (self.rest[parent].inverted() @ self.rest[n]) if parent else self.rest[n]
                M = D[n] @ self.rest[n]
                if parent:
                    M = (D[parent] @ self.rest[parent]).inverted() @ M
                self.rig.pose.bones[n].matrix_basis = local.inverted() @ M
            bpy.context.view_layer.update()

        return go

    def relax(self):
        for b in self.rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()


def publish(name, rigs, path, detail=1.0):
    """Writes all monsters of a dungeon with one clip per track. Detail shrinks the
    textures to keep a file within its budget."""
    from paint import select
    import os

    for img in bpy.data.images:
        # Fire is soft and needs the least.
        k = {"color": 1, "normal": 1, "glow": 0.5}.get(img.name.split("_")[1] if img.name.endswith("_map") else "", 0) * detail
        if k and k != 1:
            img.scale(round(img.size[0] * k), round(img.size[1] * k))
            img.pack()
    objs = []
    for rig in rigs:
        for t in rig.animation_data.nla_tracks:
            t.mute = False
        objs += [rig, *rig.children]
    select(objs)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_reset_pose_bones=True,
        export_image_format="AUTO",
        export_yup=True,
    )
    trim(path)
    print("published", path, os.path.getsize(path))


def trim(path):
    """Drops the many channels that never leave the rest pose. The files list every
    bone in every clip otherwise."""
    import json, struct

    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    doc, binary = json.loads(data[20 : 20 + n]), data[20 + n :]
    rest = {"translation": (0, 0, 0), "rotation": (0, 0, 0, 1), "scale": (1, 1, 1)}
    for clip in doc["animations"]:
        keep = []
        for c in clip["channels"]:
            path_ = c["target"]["path"]
            a = doc["accessors"][clip["samplers"][c["sampler"]]["output"]]
            v = doc["bufferViews"][a["bufferView"]]
            size = len(rest[path_])
            at = 8 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
            values = np.frombuffer(binary, np.float32, a["count"] * size, at).reshape(-1, size)
            still = np.array(doc["nodes"][c["target"]["node"]].get(path_, rest[path_]))
            off = np.abs(values - still).max(1)
            if path_ == "rotation":
                off = np.minimum(off, np.abs(values + still).max(1))
            if off.max() > 4e-4:
                keep.append(c)
        used = sorted({c["sampler"] for c in keep})
        for c in keep:
            c["sampler"] = used.index(c["sampler"])
        clip["samplers"] = [clip["samplers"][i] for i in used]
        clip["channels"] = keep
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sIIII", b"glTF", 2, 20 + len(text) + len(binary), len(text), 0x4E4F534A) + text + binary)
