"""Puts the people together: fits clothes to each body, packs and bakes the textures,
and binds everything to one skeleton."""

import hashlib, json, pickle, sys
from people_wear import *
from people_hair import hair

SELF = os.path.dirname(os.path.abspath(__file__))


def wardrobe(base, names):
    """The outfits. Cloth takes minutes to simulate, so finished pieces are kept in the
    output folder until the code of the clothes changes."""
    code = b"".join(open(os.path.join(SELF, f), "rb").read() for f in ("people_cloth.py", "people_wear.py", "people_rig.py"))
    mark = hashlib.md5(code).hexdigest()[:10]
    out, tailor = {}, None
    for name in names:
        path = os.path.join(OUT, f"{name}.{mark}.pickle")
        if not os.path.exists(path):
            tailor = tailor or Wardrobe(base)
            with open(path, "wb") as f:
                pickle.dump(OUTFITS[name](tailor), f)
        with open(path, "rb") as f:
            out[name] = pickle.load(f)
    return out


def pack(objs, margin=0.004, weights=None):
    """Lays the UV islands of all the objects next to each other at one scale."""
    paint.select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        k = (weights or {}).get(o, 1)
        if k != 1:
            uv = o.data.uv_layers[0].data
            flat = np.empty(len(uv) * 2, np.float32)
            uv.foreach_get("uv", flat)
            uv.foreach_set("uv", flat * k)
    paint.select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="ACTIVE_UDIM", margin=margin, rotate=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    flat = [np.empty(len(o.data.loops) * 2, np.float32) for o in objs]
    for o, f in zip(objs, flat):
        o.data.uv_layers[0].data.foreach_get("uv", f)
    low, high = min(f.min() for f in flat), max(f.max() for f in flat)
    if low < 0 or high > 1:
        # Everything has to lie on the picture.
        for o, f in zip(objs, flat):
            o.data.uv_layers[0].data.foreach_set("uv", (f - low) / (high - low))
    print("packed", round(float(low), 3), round(float(high), 3))


def finish_outfit(base, name, pieces, size):
    """Bakes one outfit on the male body, or loads it when nothing changed. Returns
    light meshes by piece."""
    code = pickle.dumps(pieces) + open(os.path.join(SELF, "people_kit.py"), "rb").read() + bytes(str(size), "ascii")
    path = os.path.join(OUT, f"{name}.{hashlib.md5(code).hexdigest()[:10]}.blend")
    if os.path.exists(path):
        with bpy.data.libraries.load(path) as (found, wanted):
            wanted.objects = list(found.objects)
        light = {o.name.split(".", 1)[1].split(".0")[0]: o for o in wanted.objects}
        for o in light.values():
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = True
        return {p.name: (p, light[p.name]) for p in pieces}, light[pieces[0].name].data.materials[0]
    skin = build(name + ".skin", base.shape["male"] - normals(base.shape["male"], base.fine) * 0.001, base.fine)
    paint.paint(skin, painted("Skin", grain=0.35, stroke=9, deep=0.05))
    n = len(skin.data.vertices)
    for label, v in (("tone", (0.4, 0.3, 0.2)), ("kind", (0.5, 0, 0)), ("feel", (0.3, 0.3, 0.3))):
        attribute(skin.data, label, np.tile(v, (n, 1)))
    dense, light = {}, {}
    for p in pieces:
        thick = 0.005 if getattr(p, "rim", True) else 0
        d = divided(p.solid(p.name + ".dense", True, thick))
        paint.paint(d, painted("Fancy", True))
        dense[p.name], light[p.name] = d, p.solid(f"{name}.{p.name}", False, thick)
    pack(list(light.values()), 0.003)
    jobs = []
    for p in pieces:
        # Pieces that come with a higher rank must not shade the ones below them.
        near = [dense[q.name] for q in pieces if q is not p and q.rank <= p.rank and (q.tag == p.tag or name not in ("folk", "tools"))]
        jobs.append(([dense[p.name]], light[p.name], [skin, *near], p.miss))
    mat = carry(jobs, "Outfit_" + name, size, None, 6)
    for o in [skin, *dense.values()]:
        bpy.data.objects.remove(o)
    bpy.data.libraries.write(path, set(light.values()), fake_user=True)
    return {p.name: (p, light[p.name]) for p in pieces}, mat


def limit(weights, count=4):
    """Keeps the strongest bones of each vertex."""
    w = np.array(weights)
    low = np.partition(w, -count, axis=1)[:, -count][:, None]
    w[w < np.maximum(low, 0.02)] = 0
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def bind(obj, weights, rig):
    w = limit(weights)
    for i, b in enumerate(BONES):
        ids = np.where(w[:, i] > 0)[0]
        if len(ids):
            g = obj.vertex_groups.new(name=b)
            for v in ids:
                g.add([int(v)], float(w[v, i]), "REPLACE")
    obj.parent = rig
    m = obj.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    return obj


def region(person, stems):
    if stems == ("Head",):
        x, y, z = np.abs(person.rest[:, 0]), person.rest[:, 1], person.rest[:, 2]
        ear = (x > 0.077) & (z < 1.594) & (z > 1.515) & (y > -0.065) & (y < 0.03)
        return (person.weights[:, INDEX["Head"]] > 0.8) & ~ear
    if stems is None:
        # Clothes never follow fingers, ears or the face.
        return person.weights[:, [INDEX[b] for b in BONES if b.split("_")[0] in (*FINGERS, "thumb", "hand", "Head")]].sum(1) < 0.4
    ids = [i for b, i in INDEX.items() if any(b == s or b.rpartition("_")[0] == s or (s == "fingers" and b.split("_")[0] in (*FINGERS, "thumb")) for s in stems)]
    return person.weights[:, ids].sum(1) > 0.35


def fit(person, piece, light, tint=None):
    """A copy of a finished piece on a person."""
    obj = light.copy()
    obj.data = light.data.copy()
    bpy.context.scene.collection.objects.link(obj)
    co = coords(obj.data)
    moved, weights = person.follow(co, region(person, piece.near), soft=piece.soft)
    # Hems hang down to the floor and not through it.
    floor = 0.014 * person.scale
    if co[:, 2].min() < 0.12 and not piece.name.startswith(("boots", "toe")):
        moved[:, 2] = np.where(moved[:, 2] < floor * 2, floor + 0.5 * np.maximum(moved[:, 2], 0), moved[:, 2])
    place(obj.data, moved)
    if piece.hangs and not piece.stiff:
        x, z = co[:, 0], co[:, 2]
        left = 0.5 + 0.5 * np.clip(x / 0.2, -1, 1)
        hip = smoothstep(0.7, 0.97, z)
        low = (1 - hip) * smoothstep(0.62, 0.25, z) * 0.8
        weights = np.zeros_like(weights)
        weights[:, INDEX["pelvis"]] = hip
        for s, k in (("l", left), ("r", 1 - left)):
            weights[:, INDEX["thigh_" + s]] = (1 - hip - low) * k
            weights[:, INDEX["calf_" + s]] = low * k
    elif piece.stiff:
        weights = np.zeros_like(weights)
        for b, k in piece.stiff.items():
            weights[:, INDEX[b]] = k
    if tint is not None:
        # Stored as the root of a quarter, because eight bits are few for dark dyes.
        # figures.js undoes this and applies the color where the dye mask allows it.
        on = piece.kind[:, 2] > 0.5
        base = piece.tone[on].mean(0) if on.any() else np.ones(3)
        tint = np.sqrt(np.clip(tint / base, 0, 4) / 4) if on.any() else np.full(3, 0.5)
        layer = obj.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        n = len(co)
        layer.data.foreach_set("color", np.tile([*tint, 1], (n, 1)).astype(np.float32).ravel())
    return obj, weights


def merge(parts, name, rig):
    """Several objects with weights as one bound mesh."""
    objs = [o for o, _ in parts]
    weights = np.concatenate([w for _, w in parts])
    obj = join(objs) if len(objs) > 1 else objs[0]
    obj.name = obj.data.name = name
    return bind(obj, weights, rig)


def skin_part(person, keep, name, budget):
    """A light mesh of the skin with the UVs of the scan."""
    base = person.base
    n = base.count
    quads, used, rows = cut(base.quads, keep[:n])
    obj = build(name, person.co[used], quads)
    corners = base.uv[rows]
    # Triangles repeat their last corner, which the mesh does not store.
    flat = np.concatenate([c[: len(set(q))] for q, c in zip(quads.tolist(), corners)])
    obj.data.uv_layers.new(name="UVMap").data.foreach_set("uv", flat.astype(np.float32).ravel())
    if budget < 1:
        m = obj.modifiers.new("Less", "DECIMATE")
        m.ratio = budget
        m.use_symmetry = False
        paint.select([obj])
        bpy.ops.object.modifier_apply(modifier="Less")
    return obj


def skin(person, size):
    """Head and hands with their baked maps."""
    base, rest = person.base, person.rest
    n = base.count
    high = dense_head(person)
    x, y, z = np.abs(rest[:, 0]), rest[:, 1], rest[:, 2]
    head = head_part(rest)
    low = skin_part(person, head, person.who + ".head", 0.6)
    arm = person.weights[:, [INDEX[b] for b in BONES if b.split("_")[0] in ("lowerarm", "hand", *FINGERS, "thumb")]].sum(1)
    reach = (np.c_[x, y, z] - AT["lowerarm_l"]) @ unit(AT["hand_l"] - AT["lowerarm_l"])
    # Some leave their upper arms bare. Those are a mesh of their own.
    bare = person.spec.get("bare")
    hands = (arm > 0.5) & (reach > 0.02)
    upper = person.weights[:, [INDEX[b] for b in BONES if b.startswith("upperarm")]].sum(1)
    whole = arm + upper > 0.3
    if bare:
        hands = whole
    quads, used, _ = cut(base.fine, hands)
    dense = build("Hands.dense", person.co[used], quads)
    tone = np.tile(linear(person.spec["skin"][0]), (len(rest), 1))
    flush, shade = linear(person.spec["skin"][1]), linear(person.spec["skin"][2])
    tips = np.zeros(len(rest))
    for f in (*FINGERS, "thumb"):
        for s in (1, -1):
            for j, r in (("_02", 0.013), ("_01", 0.017), ("_tip", 0.012)):
                tips = np.maximum(tips, smoothstep(r, 0.3 * r, np.linalg.norm(rest - AT[f + j + "_l"] * (s, 1, 1), axis=1)))
    tone += (tips * 0.5)[:, None] * (flush - tone)
    tone += (0.25 * smoothstep(0.3, 0.02, reach))[:, None] * (shade - tone) * 0.6
    k = len(used)
    attribute(dense.data, "tone", tone[used])
    attribute(dense.data, "kind", np.tile([person.spec["rough"], 0, 0], (k, 1)))
    attribute(dense.data, "feel", np.tile([0.3, 0.45, 0.45], (k, 1)))
    divided(dense)
    paint.paint(dense, painted("Skin"))
    low_hands = skin_part(person, hands & (reach > (0.1 if bare else 0.0)), person.who + ".hands", 0.4)
    more = [skin_part(person, whole & (reach < 0.145), person.who + ".arms", 0.5)] if bare else []
    teeth = tusks(person)
    if teeth:
        co, polys, w, _ = teeth
        tusk = build("Tusks.low", co, polys)
        paint.select([tusk])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.4, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        tusk.data.uv_layers[0].name = "UVMap"
        low = join([low, tusk])
    limbs = [low_hands, *more]
    pack([low, *limbs], 0.006, {o: 0.62 for o in limbs})
    mat = carry([([high], low, []), *[([dense], o, []) for o in limbs]], "Skin_" + person.who, size, 0.011 * person.scale, 8, ("color", "normal"))
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = person.spec["rough"]
    for o in (high, dense):
        bpy.data.objects.remove(o)
    return low, limbs


def nearest_weights(person, obj, extra=None):
    """Weights for a mesh that lies on the skin of a person."""
    n = person.base.count
    tree = kdtree.KDTree(n)
    for i, p in enumerate(person.co[:n]):
        tree.insert(p, i)
    tree.balance()
    co = coords(obj.data)
    ids = np.array([[i for _, i, _ in tree.find_n(Vector(p), 3)] for p in co])
    far = np.array([[d for _, _, d in tree.find_n(Vector(p), 3)] for p in co]) + 1e-6
    k = 1 / far
    k /= k.sum(1, keepdims=True)
    values = person.weights[:n] if extra is None else extra
    return (values[ids] * k[..., None]).sum(1)


SOCKETS = ("hand_r", "hand_l", "head", "back", "wrist_r", "wrist_l", "belt", "chest")


def sockets(person, skeleton):
    """Where gear attaches: name, bone and matrix. Scales fit the gear to the race."""
    at = person.at
    out = []

    def add(name, bone, place_, y, z, size):
        y = unit(np.array(y, dtype=float))
        z = unit(np.array(z, dtype=float) - y * np.dot(z, y))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, z), y, z, place_
        out.append((name, bone, m, size))

    n = person.base.count
    co, rest, w = person.co, person.rest, person.weights
    for s, k in (("r", -1), ("l", 1)):
        wrist, mid = at["hand_" + s], at["middle_01_" + s]
        index, pinky = at["index_01_" + s], at["pinky_01_" + s]
        go = unit(mid - wrist)
        across = unit(index - pinky)
        palm = np.cross(go, across) * k
        inward = np.array([-k, 0, 0])
        palm = palm if np.dot(palm, inward) > 0 else -palm
        size = person.scale * PEOPLE_SIZE(person, "hand")
        center = (index + pinky) / 2 + palm * 0.034 * size + go * 0.012 * size
        # The shaft leaves the fist on the side of the thumb.
        add("socket_hand_" + s, "hand_" + s, center, across, go, 1.0)
        elbow = at["lowerarm_" + s]
        arm = unit(elbow - wrist)
        middle = wrist * 0.55 + elbow * 0.45
        ids = np.where((w[:, INDEX["lowerarm_" + s]] > 0.5) & (np.abs((co - middle) @ arm) < 0.02 * person.scale))[0]
        v = co[ids] - middle
        v -= (v @ arm)[:, None] * arm
        thick = np.linalg.norm(v, axis=1).mean() * 2
        middle = middle + v.mean(0)
        add("socket_wrist_" + s, "lowerarm_" + s, middle, arm, (k, 0, 0.3), thick / 0.1)
    skull = (w[:, INDEX["Head"]] > 0.9) & (np.abs(rest[:, 0]) < 0.0775) & (rest[:, 2] > 1.53) & (rest[:, 1] > -0.145)
    low, high = co[skull].min(0), co[skull].max(0)
    size = np.array([(high - low)[0] / 0.2, (high[2] - co[np.argmin(np.abs(rest[:n, 2] - 1.455) + np.abs(rest[:n, 1] + 0.12) + 9 * np.abs(rest[:n, 0]))][2]) / 0.27, (high - low)[1] / 0.25])
    top = high[2]
    center = np.array([0, (low[1] + high[1]) / 2, top - 0.135 * size[1]])
    add("socket_head", "Head", center, (0, 0, 1), (0, -1, 0), size)
    wide = np.abs(at["upperarm_l"][0] - at["upperarm_r"][0]) / 0.35
    spine = lambda z, front: co[np.argmin(np.abs(rest[:, 2] - z) + 3 * np.abs(rest[:, 0]) + (0 if front else 9) * (rest[:, 1] < 0) + (9 if front else 0) * (rest[:, 1] > 0))]
    b = spine(1.3, False)
    add("socket_back", "spine_03", (0, b[1] + 0.02 * wide, b[2]), (0, 0, 1), (0, -1, 0), wide)
    c = spine(1.26, True)
    add("socket_chest", "spine_03", (0, c[1] - 0.03 * wide, c[2]), (0, 0, 1), (0, -1, 0), wide)
    hip = co[np.argmin(np.abs(rest[:, 2] - 0.96) + 9 * np.abs(rest[:, 1]) + 9 * (rest[:, 0] < 0) + 9 * (rest[:, 0] > 0.2))]
    add("socket_belt", "pelvis", hip + (0.03 * person.scale, 0, 0), (0, 0, 1), (1, 0, 0), person.scale)
    return out


def PEOPLE_SIZE(person, bone):
    s = person.spec["sizes"].get(bone, 1)
    return s if not isinstance(s, tuple) else s[0]


def assemble(person, library, outfits, extras, parts, size):
    """Everything of one person under one armature. Outfits maps the name in the game to
    the pieces and the material. Extras are (outfit, tint) pairs for townsfolk."""
    who = person.who
    skeleton = Skeleton(person.at, library)
    rig = skeleton.armature(who)
    made = []
    low, limbs = skin(person, size)
    base = person.base
    w = nearest_weights(person, low)
    lids = nearest_weights(person, low, person.lids())
    head_only = smoothstep(0.5, 0.9, w[:, INDEX["Head"]])
    # Teeth and lids belong to single bones.
    if teeth := tusks(person):
        count = len(teeth[0])
        w[-count:] = 0
        w[-count:, INDEX["Head"]] = 1
        lids[-count:] = 0
    for i, s in enumerate(SIDES):
        k = np.clip(lids[:, i], 0, 1)
        w *= (1 - k)[:, None]
        w[:, INDEX["lid_" + s]] += k
    made.append(bind(low, w, rig))
    for o in limbs:
        made.append(bind(o, nearest_weights(person, o), rig))
    balls = []
    for s, o in zip(SIDES, eyes_of(person)):
        o.data.transform(Matrix.Translation(o.location))
        o.location = (0, 0, 0)
        ew = np.zeros((len(o.data.vertices), len(BONES)))
        ew[:, INDEX["eye_" + s]] = 1
        balls.append((o, ew))
    made.append(merge(balls, who + ".eyes", rig))
    for label, (o, hw) in hair(person).items():
        # Long hair turns with the head at its roots and rests on the back.
        co = coords(o.data)
        chin = person.at["Head"][2] - 0.02 * person.scale
        k = smoothstep(chin - 0.22 * person.scale, chin + 0.03 * person.scale, co[:, 2])
        if label == "beard":
            k = smoothstep(chin - 0.3 * person.scale, chin - 0.02 * person.scale, co[:, 2]) * 0.55 + 0.45
        hw = np.zeros_like(hw)
        hw[:, INDEX["Head"]] = k
        hw[:, INDEX["spine_03"]] = (1 - k) * 0.75
        hw[:, INDEX["neck_01"]] = (1 - k) * 0.25
        o.name = o.data.name = f"{who}.{label}"
        made.append(bind(o, hw, rig))
    for label, (lights, mat) in outfits.items():
        for rank in (0, 2, 4):
            group = [fit(person, p, o) for p, o in lights.values() if p.rank == rank and not (p.tag == "sleeve" and person.spec.get("bare"))]
            if group:
                made.append(merge(group, f"{who}.{label}" + (f".{rank}" if rank else ""), rig))
    if extras:
        groups = {}
        for (piece, light), tint, atlas in extras:
            groups.setdefault(atlas, []).append(fit(person, piece, light, tint))
        for atlas, group in groups.items():
            made.append(merge(group, f"{who}.wear.{atlas}", rig))
    # Sockets travel as numbers on the armature: bone, place, turn and scale, in the
    # axes of that bone. Empty nodes would be dropped by the optimizer.
    found = {}
    for name, bone, m, s in sockets(person, skeleton):
        local = Matrix((np.linalg.inv(skeleton.matrix(bone)) @ m).tolist())
        q = local.to_quaternion()
        found[name.replace("socket_", "")] = [bone, *[round(float(v), 5) for v in (*local.translation, q.x, q.y, q.z, q.w, *np.broadcast_to(s, 3))]]
    rig["sockets"] = json.dumps(found)
    return rig, made, skeleton
