"""Poses as numbers: sampling the library, editing by hand, and showing the result."""

from people_rig import *

LIB = {"head": "Head"}


def quat(m):
    q = Matrix(np.asarray(m).tolist()).to_quaternion()
    return np.array(q)


def mat(q):
    from mathutils import Quaternion

    return np.array(Quaternion(q).to_matrix())


def slerp(a, b, t):
    d = np.dot(a, b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        out = a + (b - a) * t
    else:
        w = math.acos(min(1, d))
        out = (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / math.sin(w)
    return out / np.linalg.norm(out)


def spin(axis, degrees):
    return np.array(Matrix.Rotation(math.radians(degrees), 3, Vector(axis)))


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


class Pose:
    """Local rotations in library axes and the place of the hips in library meters.
    Angles are given in the space of the figure: x to its left, -y ahead, z up."""

    rest = None

    def __init__(self, local, hip):
        self.local, self.hip = dict(local), np.array(hip, dtype=float)

    def copy(self):
        return Pose(self.local, self.hip)

    @classmethod
    def sample(cls, library, name, frame):
        turns, hip = library.pose(name, frame)
        local = {}
        for b in BONES[1:]:
            up = turns.get(PARENT[b], np.eye(3))
            if b in turns:
                local[b] = quat(up.T @ turns[b])
            else:
                local[b] = np.array([1.0, 0, 0, 0])
        return cls(local, hip)

    def world(self):
        """Turn and place of every bone on the library's own proportions."""
        turns, spots = {"root": np.eye(3)}, {"root": np.zeros(3)}
        for b in BONES[1:]:
            p = PARENT[b]
            turns[b] = turns[p] @ mat(self.local[b])
            spots[b] = self.hip if b == "pelvis" else spots[p] + turns[p] @ self.rest.offset[b]
        return turns, spots

    def turn(self, bone, *spins):
        """Turns a bone, and all that hangs on it, around axes of the figure."""
        turns, _ = self.world()
        up = turns[PARENT[bone]]
        r = up @ mat(self.local[bone])
        for axis, degrees in spins:
            r = spin(axis, degrees) @ r
        self.local[bone] = quat(up.T @ r)
        return self

    def face(self, bone, m):
        turns, _ = self.world()
        self.local[bone] = quat(turns[PARENT[bone]].T @ m)
        return self

    def lean(self, forward=0, side=0, twist=0, bones=("spine_01", "spine_02", "spine_03")):
        for b in bones:
            k = 1 / len(bones)
            self.turn(b, (X, forward * k), (Y, side * k), (Z, twist * k))
        return self

    def limb(self, kind, s, target, pole):
        """Bends an arm or a leg so that the hand or foot reaches a place."""
        a, b, c = (f"{n}_{s}" for n in (("upperarm", "lowerarm", "hand") if kind == "arm" else ("thigh", "calf", "foot")))
        turns, spots = self.world()
        keep = turns[c]
        target = np.array(target, dtype=float)
        la, lb = np.linalg.norm(self.rest.offset[b]), np.linalg.norm(self.rest.offset[c])
        d = target - spots[a]
        far = min(np.linalg.norm(d), (la + lb) * 0.997)
        d = unit(d)
        k = (la**2 + far**2 - lb**2) / (2 * la * far)
        out = unit(np.array(pole, dtype=float) - d * np.dot(pole, d))
        joint = spots[a] + d * la * k + out * la * math.sqrt(max(0, 1 - k * k))
        end = spots[a] + d * far
        ta = swing(turns[a] @ self.rest.offset[b], joint - spots[a]) @ turns[a]
        self.face(a, ta)
        turns, spots = self.world()
        tb = swing(turns[b] @ self.rest.offset[c], end - spots[b]) @ turns[b]
        self.face(b, tb)
        self.face(c, keep)
        return self

    def hand(self, s, shaft, ahead):
        """Turns the hand so that a held shaft points one way and the knuckles another."""
        k = 1 if s == "l" else -1
        shaft = unit(shaft)
        ahead = unit(np.array(ahead, dtype=float) - shaft * np.dot(ahead, shaft))
        own = frame(self.rest.offset[f"middle_01_{s}"], self.rest.offset[f"index_01_{s}"] - self.rest.offset[f"pinky_01_{s}"])
        want = frame(ahead, shaft)
        self.face("hand_" + s, want @ own.T)
        # The forearm shares a part of the twist, so that the wrist does not wring.
        return self

    def fist(self, s, other, amount=1.0):
        for b in BONES:
            if b.endswith("_" + s) and b.split("_")[0] in (*FINGERS, "thumb"):
                self.local[b] = slerp(self.local[b], other.local[b], amount)
        return self

    def mix(self, other, t, bones=None):
        out = self.copy()
        for b in self.local:
            if bones is None or b in bones:
                out.local[b] = slerp(self.local[b], other.local[b], t)
        if bones is None:
            out.hip = self.hip + (other.hip - self.hip) * t
        return out


UPPER = {b for b in BONES if b.split("_")[0] in ("spine", "neck", "Head", "clavicle", "upperarm", "lowerarm", "hand", "thumb", *FINGERS, "jaw")}
LOWER = {b for b in BONES if b.split("_")[0] in ("thigh", "calf", "foot", "ball", "pelvis")}
ARM = {s: {b for b in UPPER if b.endswith("_" + s)} for s in SIDES}


def posed(pose, skeleton, co, weights, hip_scale):
    """Plain skinning of a body in a pose."""
    turns, spots = {"root": np.eye(3)}, {"root": np.zeros(3)}
    out = np.zeros_like(co)
    for b in BONES[1:]:
        p = PARENT[b]
        turns[b] = turns[p] @ mat(pose.local[b])
        spots[b] = pose.hip * hip_scale if b == "pelvis" else spots[p] + turns[p] @ skeleton.offset[b]
    for b in BONES[1:]:
        w = weights[:, INDEX[b]]
        if w.max() < 1e-6:
            continue
        r = turns[b] @ skeleton.axes[b].T
        out += w[:, None] * ((co - skeleton.at[b]) @ r.T + spots[b])
    return out


def reference(library):
    class Rest:
        pass

    r = Rest()
    axes, heads = library.axes, library.heads
    r.offset = {}
    for b, p in PARENT.items():
        if b in heads:
            r.offset[b] = axes.get(p, np.eye(3)).T @ (heads[b] - heads.get(p, np.zeros(3)))
        else:
            r.offset[b] = np.array([0, 0.05, 0.05])
    Pose.rest = r
    return r


def sheet(name, poses, base, library, columns=10, turn=35, props=()):
    """Many poses in one picture."""
    co, w = base.shape["male"][: base.count], base.weights
    sk = Skeleton(base.joints(co), library)
    k = sk.at["pelvis"][2] / library.heads["pelvis"][2]
    if "Clay" not in bpy.data.materials:
        m = bpy.data.materials.new("Clay")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.36, 0.28, 1)
        m = bpy.data.materials.new("Prop")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.1, 0.2, 0.5, 1)
    made = []
    rows = math.ceil(len(poses) / columns)
    for i, pose in enumerate(poses):
        spot = Vector(((i % columns) * 1.45, 0, -(i // columns) * 2.1))
        body = posed(pose, sk, co, w, k)
        o = build(f"p{i}", body, base.quads)
        paint.paint(o, bpy.data.materials["Clay"])
        parts = [o]
        turns, spots = pose.world()
        for s, long in props:
            hand, t = f"hand_{s}", turns[f"hand_{s}"]
            r = Pose.rest.offset
            a = unit(t @ (r[f"index_01_{s}"] - r[f"pinky_01_{s}"]))
            body_hand = sum(body[base.weights[:, INDEX[f"middle_02_{s}"]] > 0.5]) / max(1, (base.weights[:, INDEX[f"middle_02_{s}"]] > 0.5).sum())
            pts = [body_hand - a * long * 0.2, body_hand + a * long * 0.8]
            c = bpy.data.curves.new("stick", "CURVE")
            c.dimensions, c.bevel_depth = "3D", 0.014
            sp = c.splines.new("POLY")
            sp.points.add(1)
            for q, p in zip(sp.points, pts):
                q.co = (*p, 1)
            stick = bpy.data.objects.new("stick", c)
            bpy.context.scene.collection.objects.link(stick)
            stick.data.materials.append(bpy.data.materials["Prop"])
            parts.append(stick)
        for p in parts:
            p.rotation_euler = (0, 0, math.radians(turn))
            p.location = spot
            made.append(p)
    bpy.context.view_layer.update()
    picture(name, made, ((columns - 1) * 0.725, 0, -(rows - 1) * 1.05 + 0.9), 20, 0, 1.5, 85, (columns * 190, rows * 275), ortho=max(columns * 1.45, rows * 2.1 * columns * 190 / (rows * 275)), samples=16)
    for o in made:
        bpy.data.objects.remove(o)
