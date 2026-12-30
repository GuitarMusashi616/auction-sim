"""The heroes and the townsfolk with their clips.

    KEEP=1 tools/blender.sh models/people.py && models/people_pack.sh

writes assets/people.glb and assets/people_clips.bin. Set WHO to a list such as
orc,elf to build only some of them."""

from people_make import *
from people_clips import *

# The armor each hero can wear, next to plain clothes.
WEARS = dict(
    orc=("mail", "plate"), troll=("cloth",), elf=("leather",), smith=("mail", "plate"), sage=("cloth",), gnome=("leather",),
)
ROLLS = ("roll1", "roll-1")
SHIRT = ("shirt", *ROLLS)
BOOTS = ("boots", "toe1", "toe-1", "wrap10", "wrap11", "wrap12", "wrap-10", "wrap-11", "wrap-12")
ROBE = ("bodice", "skirt", "sleeve1", "sleeve-1", "sash0", "sash1", "sash2", "band1", "band-1", "tail0", "tail1", "boots", "toe1", "toe-1")
# What the townsfolk wear: outfit, pieces or tags, and the dye.
FOLK = dict(
    grizz=[("plain", ("trousers", *BOOTS), "4a3b30"), ("folk", ("vest",), "b08d4a"), ("folk", ("coat",), "a32625"), ("folk", ("earrings",), "ffffff")],
    vexa=[("cloth", ROBE, "156058"), ("folk", ("glasses", "quill", "earrings"), "ffffff")],
    pippa=[("plain", SHIRT, "a8695a"), ("cloth", ("skirt", "boots", "toe1", "toe-1"), "6d5140"), ("folk", ("linen",), "e7d7bd"), ("folk", ("scarf",), "ffffff")],
    brom=[("plain", ("trousers", "belt", "buckle", *BOOTS), "4b3c30"), ("plain", SHIRT, "8c7f6c"), ("folk", ("hide",), "4b576c")],
    rix=[("plain", ("trousers", *BOOTS), "4b3c30"), ("folk", ("vest",), "5b4a3a"), ("folk", ("coat",), "80622c"), ("folk", ("goggles", "tools"), "ffffff")],
    grusha=[("plain", ("trousers", *BOOTS), "4b3c30"), ("plain", SHIRT, "5d4a44"), ("folk", ("hide",), "7d4c2a"), ("folk", ("tools", "earrings"), "ffffff")],
    lira=[("cloth", ROBE, "873155"), ("folk", ("tape", "earrings"), "ffffff")],
    rue=[("cloth", ROBE, "6a5a5e"), ("folk", ("linen",), "477457"), ("folk", ("shawl",), "7d7566")],
    oryn=[("cloth", (*ROBE, "stole", "mantle", "cowl"), "624292"), ("folk", ("earrings",), "ffffff")],
    ivy=[("plain", ROLLS, "d9ccb0"), ("folk", ("arms",), "d9ccb0"), ("folk", ("vest",), "4d6b3c"), ("cloth", ("skirt", "boots", "toe1", "toe-1"), "3c763e"), ("folk", ("satchel",), "ffffff"), ("plain", ("belt", "buckle"), "ffffff")],
    tarn=[("plate", ("*",), "793330")],
)


def dressed(who, baked):
    out = []
    for outfit, names, dye in FOLK[who]:
        pieces, _ = baked[outfit]
        tint = linear(dye)
        # Dyes of cloth are never quite pure.
        tint = tint + (tint @ (0.3, 0.59, 0.11) - tint) * (0.0 if dye == "ffffff" else 0.22)
        for p, o in pieces.values():
            hit = p.name in names or (outfit == "folk" and p.tag in names) or (names == ("*",) and p.rank < 4)
            if hit and not (p.tag == "sleeve" and PEOPLE[who].get("bare")):
                out.append(((p, o), tint, outfit))
    return out


class Reel:
    """Collects the clips in a small file of their own: a line of JSON that lists bones
    and clips, then 16 bit numbers. Every value is stored as the change of its change
    from frame to frame, which leaves little for gzip to keep."""

    def __init__(self):
        self.list, self.data, self.at = {}, [], 0

    def add(self, who, name, long, spots, turns, bones):
        frames = len(turns[bones[0]])
        columns = []
        for b in bones:
            # The real part is made positive, so that it can be left out.
            w, x, y, z = turns[b].T
            q = np.stack([x, y, z], axis=1) * np.where(w < 0, -1, 1)[:, None]
            columns.append(np.round(q * 32767))
        if spots is not None:
            columns.append(np.round(spots * 8192))
        v = np.concatenate(columns, axis=1).astype(np.int64)
        for _ in range(2):
            v = np.concatenate([v[:1], np.diff(v, axis=0)])
        self.data.append(v.T.astype(np.int16).ravel())
        self.list.setdefault(who, {})[name] = [round(float(long), 4), frames, self.at, int(spots is not None), list(bones)]
        self.at += v.size

    def save(self, path):
        import gzip

        sets, index = [], {}
        for clips in self.list.values():
            for c in clips.values():
                key = tuple(c[4])
                if key not in index:
                    index[key] = len(sets)
                    sets.append(list(key))
                c[4] = index[key]
        head = json.dumps({"sets": sets, "clips": self.list}, separators=(",", ":")).encode() + b"\n"
        data = np.concatenate(self.data).astype("<i2").tobytes()
        # Low and high bytes apart compress better.
        raw = np.frombuffer(data, np.uint8).reshape(-1, 2).T.tobytes()
        with open(path, "wb") as f:
            f.write(gzip.compress(head + raw, 9, mtime=0))
        print("clips", len(data), "bytes, packed", os.path.getsize(path))


def animate(reel, actor, who):
    moving = [b for b in BONES[1:] if b not in STILL]
    left = [b for b in BONES if b in STILL and b.endswith("_l") and b.split("_")[0] in (*FINGERS, "thumb")]
    hands = [b for b in BONES if b in STILL and b.split("_")[0] in (*FINGERS, "thumb")]
    for name, kind in clips_of(who):
        times, spots, turns = actor.clip(name, kind)
        reel.add(who, name + (f".{kind}" if kind else ""), times[-1], spots, turns, moving + (left if name in ("cast", "raise") else []))
    for name, curl, thumb in (("grip", (74, 82, 48), (38, 22, 26, 34)), ("loose", (32, 40, 26), (24, 14, 14, 16))):
        p = actor.fingers(curl, thumb)
        reel.add(who, name, 0, None, {b: np.array([p.local[b]]) for b in hands}, hands)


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
    objs, rigs, reel = [], {}, Reel()
    for who in chosen:
        person = Person(base, who)
        outfits = {n: baked[n] for n in ("plain", *WEARS[who])} if who in WEARS else {}
        extras = dressed(who, baked) if who in FOLK else None
        rig, made, skeleton = assemble(person, library, outfits, extras, None, 1024)
        rig["tall"] = person.spec["tall"]
        objs += [rig, *made]
        rigs[who] = rig, made
        print(who, {m.name.split(".", 1)[1]: sum(len(q.vertices) - 2 for q in m.data.polygons) for m in made if m.type == "MESH"})
        animate(reel, Actor(library, person, skeleton), who)
        print("done", who, flush=True)
    reel.save(os.path.join(OUT, "people_clips.bin"))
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
    for o in objs:
        o.hide_render = False
    paint.select([o for o in objs])
    path = os.path.join(OUT, "people.glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_animations=False, export_yup=True,
        export_extras=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_skins=True, export_influence_nb=4,
    )
    print("published", os.path.getsize(path))


if __name__ == "__main__":
    main()
