"""The heroes and the townsfolk with their clips.

    tools/blender.sh models/people.py 2048

writes assets/people.glb. Set WHO to a list such as
orc,elf to build only some of them for a look, and LOOK=1 to get pictures."""

from people_make import *
from people_clips import *

# The armor each hero can wear, next to plain clothes.
WEARS = dict(
    orc=("mail", "plate"), troll=("cloth",), elf=("leather",), smith=("mail", "plate"), sage=("cloth",), gnome=("leather",),
)
SHIRT = ("shirt", "roll1", "roll-1")
BOOTS = ("boots", "wrap10", "wrap11", "wrap12", "wrap-10", "wrap-11", "wrap-12")
ROBE = ("bodice", "skirt", "sleeve1", "sleeve-1", "sash0", "sash1", "sash2", "tail0", "tail1", "boots")
# What the townsfolk wear: outfit, pieces or tags, and the dye.
FOLK = dict(
    grizz=[("plain", ("trousers", *BOOTS), "4a3b30"), ("plain", SHIRT, "cfc3ab"), ("folk", ("vest",), "b08d4a"), ("folk", ("coat",), "a32625"), ("folk", ("earrings",), "ffffff")],
    vexa=[("cloth", ROBE, "156058"), ("folk", ("glasses", "quill", "earrings"), "ffffff")],
    pippa=[("plain", SHIRT, "a8695a"), ("cloth", ("skirt", "boots"), "6d5140"), ("folk", ("linen",), "e7d7bd"), ("folk", ("scarf",), "ffffff")],
    brom=[("plain", ("trousers", "belt", "buckle", *BOOTS), "4b3c30"), ("plain", SHIRT, "8c7f6c"), ("folk", ("hide",), "4b576c")],
    rix=[("plain", ("trousers", *BOOTS), "4b3c30"), ("plain", SHIRT, "b9a582"), ("folk", ("vest",), "5b4a3a"), ("folk", ("coat",), "80622c"), ("folk", ("goggles", "tools"), "ffffff")],
    grusha=[("plain", ("trousers", *BOOTS), "4b3c30"), ("plain", SHIRT, "5d4a44"), ("folk", ("hide",), "7d4c2a"), ("folk", ("tools", "earrings"), "ffffff")],
    lira=[("cloth", ROBE, "873155"), ("folk", ("tape", "earrings"), "ffffff")],
    rue=[("cloth", ROBE, "6a5a5e"), ("folk", ("linen",), "477457"), ("folk", ("shawl",), "7d7566")],
    oryn=[("cloth", (*ROBE, "stole", "mantle", "cowl"), "624292"), ("folk", ("earrings",), "ffffff")],
    ivy=[("plain", SHIRT, "d9ccb0"), ("folk", ("vest",), "4d6b3c"), ("cloth", ("skirt", "boots"), "3c763e"), ("folk", ("satchel",), "ffffff"), ("plain", ("belt", "buckle"), "ffffff")],
    tarn=[("plate", ("*",), "793330")],
)


def dressed(who, baked):
    out = []
    for outfit, names, dye in FOLK[who]:
        pieces, _ = baked[outfit]
        tint = linear(dye)
        for p, o in pieces.values():
            hit = p.name in names or (outfit == "folk" and p.tag in names) or (names == ("*",) and p.rank < 4)
            if hit and not (p.tag == "sleeve" and PEOPLE[who].get("bare")):
                out.append(((p, o), tint, outfit))
    return out


def act(rig, name, times, spots, turns, bones, hips=True):
    """Writes a clip as an action of the armature. Blender keeps poses relative to the
    bones at rest, so the turns are converted."""
    action = bpy.data.actions.new(name)
    slot = action.slots.new("OBJECT", rig.name)
    bag = action.layers.new("Main").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
    frames = times * 24
    inverse = {}
    for b in bones:
        bone = rig.data.bones[b]
        rest = np.array((bone.parent.matrix_local.inverted() @ bone.matrix_local if bone.parent else bone.matrix_local).to_3x3().normalized())
        q = np.array([quat(rest.T @ mat(v)) for v in turns[b]])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        channels = [("rotation_quaternion", q)]
        if b == "pelvis" and hips:
            head = np.array(bone.head_local)
            m = np.array(bone.matrix_local.to_3x3().normalized())
            channels.append(("location", (spots - head) @ m))
        for path, values in channels:
            for i in range(values.shape[1]):
                curve = bag.fcurves.new(f'pose.bones["{b}"].{path}', index=i)
                curve.keyframe_points.add(len(frames))
                curve.keyframe_points.foreach_set("co", np.c_[frames, values[:, i]].ravel())
                curve.keyframe_points.foreach_set("interpolation", [1] * len(frames))
                curve.update()
    action.use_fake_user = True
    return action


def animate(rig, actor, who):
    moving = [b for b in BONES[1:] if b not in STILL]
    left = [b for b in STILL if b.endswith("_l") and b.split("_")[0] in (*FINGERS, "thumb")]
    out = []
    for name, kind in clips_of(who):
        times, spots, turns = actor.clip(name, kind)
        bones = moving + (left if name in ("cast", "raise") else [])
        out.append(act(rig, f"{who}|{name}" + (f".{kind}" if kind else ""), times, spots, turns, bones))
    hands = [b for b in STILL if b.split("_")[0] in (*FINGERS, "thumb")]
    for name, curl, thumb in (("grip", (74, 82, 48), (38, 22, 26, 34)), ("loose", (22, 30, 18), (14, 4, 10, 10))):
        p = actor.fingers(curl, thumb)
        out.append(act(rig, f"{who}|{name}", np.array([0.0, 1 / 24]), None, {b: np.array([p.local[b]] * 2) for b in hands}, hands, False))
    return out


def main():
    paint.reset()
    library = Library()
    base = Base()
    chosen = [w for w in os.environ.get("WHO", "").split(",") if w] or [*WEARS, *FOLK]
    names = {"tools"} | {n for w in chosen for n in (("plain", *WEARS[w]) if w in WEARS else [o for o, _, _ in FOLK[w]])}
    names = [n for n in OUTFITS if n in names]
    pieces = wardrobe(base, names)
    baked = {}
    for n in names:
        baked[n] = finish_outfit(base, n, pieces[n], 1024 if n == "tools" else 2048)
        print("baked", n)
    objs, rigs, sizes_ = [], {}, {}
    for who in chosen:
        person = Person(base, who)
        outfits = {n: baked[n] for n in ("plain", *WEARS[who])} if who in WEARS else {}
        extras = dressed(who, baked) if who in FOLK else None
        rig, made, skeleton = assemble(person, library, outfits, extras, None, 1024)
        rig["tall"] = person.spec["tall"]
        objs += [rig, *made]
        rigs[who] = rig, made
        print(who, {m.name.split(".", 1)[1]: sum(len(q.vertices) - 2 for q in m.data.polygons) for m in made if m.type == "MESH"})
        actor = Actor(library, person, skeleton)
        actions = animate(rig, actor, who)
        rig.animation_data_create()
        for a in actions:
            track = rig.animation_data.nla_tracks.new()
            track.name = a.name
            strip = track.strips.new(a.name, 0, a)
            strip.action_slot = a.slots[0]
            track.mute = True
    # Hand tools, each one mesh around its grip.
    tools = {}
    for p, o in baked["tools"][0].values():
        q = o.copy()
        q.data = o.data.copy()
        bpy.context.scene.collection.objects.link(q)
        place(q.data, coords(q.data) - (p.shift, 0, 0))
        tools.setdefault(p.tag, []).append(q)
    for tag, group in tools.items():
        o = join(group)
        # The exporter turns z up into y up, and tools are already modeled y up.
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        o.name = o.data.name = "tool." + tag
        objs.append(o)
    for lib_rig, _ in library.rigs:
        bpy.data.objects.remove(lib_rig)
    if os.environ.get("LOOK"):
        return rigs, base
    for o in objs:
        o.hide_render = False
    paint.select([o for o in objs])
    path = os.path.join(OUT, "people.glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_animations=True,
        export_animation_mode="NLA_TRACKS", export_force_sampling=False, export_yup=True, export_extras=True, export_image_format="AUTO",
        export_vertex_color="ACTIVE", export_optimize_animation_size=True, export_skins=True, export_influence_nb=4,
    )
    print("published", os.path.getsize(path))


if __name__ == "__main__":
    main()
