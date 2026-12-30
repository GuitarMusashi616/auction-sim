"""Cinder Chasm: a ledge of basalt columns over a slow river of lava."""

from cavern import *
from paint import reset

reset()
rng = np.random.default_rng(11)
LAVA = -1.35


# --- the lie of the land -------------------------------------------------------
def river(z):
    """Middle and half width of the lava river at a depth."""
    z = np.asarray(z, float)
    far = smooth(-7, -16, z)
    return 0.5 + 2.6 * np.sin((z + 5) * 0.17) * far, 3.4 - 0.7 * far + 5.0 * smooth(-8.5, -4.5, z)


def land(x, z):
    """Height of the rock, before it is broken into columns."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    flat = np.stack([x, 0 * x, z], -1)
    n = fbm(flat, 0.16, 3, 3)
    mid, wide = river(z)
    d = np.abs(x - mid) - wide + 0.9 * n
    # Terraces climb from the river to walls that leave the picture.
    bank = LAVA - 1.3 + 1.8 * smooth(-0.5, 0.6, d) + 1.3 * smooth(1.0, 3.2, d) + 3.6 * smooth(3.0, 6.5, d) + 13 * smooth(5.5, 10.5, d)
    bank += 1.5 * n * smooth(1, 4, d)
    # The river falls from a notch in the wall at the far end.
    back = smooth(-28 + 2.5 * n, -33 + 2.5 * n, z)
    notch = smooth(1.9, 3.4, np.abs(x - river(-30)[0]))
    bank = np.maximum(bank, (back > 0) * (LAVA - 0.6 + 7.4 * back + 12 * notch * back + 2 * n * notch + 15 * smooth(-34.4, -36.2, z)) + (back <= 0) * -9)
    # The ledge, flat where people fight, and the shoulders that tie it to the walls.
    a = np.abs(x)
    edge = np.maximum(-2.75 - z, z - 2.5) + 0.3 * noise(flat, 0.9, 8)
    ledge = -9 * smooth(0.05, 1.1, edge) - 0.0
    side = smooth(5.2, 9.5, a + 0.8 * n) * (7 + 3 * n) + 1.2 * smooth(5.0, 6.0, a + 0.5 * n) - 9 * smooth(-7.2, -8.6, z) - 9 * smooth(3.2, 5.0, z) * smooth(9, 7, a)
    side = np.where(a > 5.0, side, -9)
    return np.maximum(np.maximum(bank, ledge), side)


# --- columns -------------------------------------------------------------------
def lattice(step, box, keep):
    x0, x1, z0, z1 = box
    out = []
    for j, z in enumerate(np.arange(z0, z1, step * 0.866)):
        for x in np.arange(x0, x1, step):
            p = np.array([x + (j % 2) * step / 2, z]) + rng.uniform(-0.2, 0.2, 2) * step
            if keep(*p):
                out.append((*p, step))
    return out


near = lambda x, z: z > -10.4 and abs(x) < 11
seeds = np.array(lattice(0.8, (-11, 11, -10.6, 5.6), near) + lattice(1.3, (-20, 20, -38, 5), lambda x, z: not near(x, z)))
where, step = seeds[:, :2], seeds[:, 2]
tall = land(where[:, 0], where[:, 1])
walls = tall > 1.0
tall = tall + rng.normal(0, 1, len(tall)) * np.where(walls, 0.42, 0.13)
stage = (np.abs(where[:, 0]) < 5.05) & (where[:, 1] > -2.15) & (where[:, 1] < 2.3)
tall = np.where(stage, rng.uniform(-0.012, 0.004, len(tall)), tall)
# Columns at the rim of the ledge have broken off lower down.
rim = (np.abs(where[:, 0]) < 5.6) & ~stage & (np.abs(where[:, 1]) < 4.4) & (tall > -2)
tall = np.where(rim & (tall < 0.4), np.minimum(tall, -0.02) - rng.uniform(0, 0.55, len(tall)) ** 1.5, tall)


def cell(i):
    """The corners of one column, and which neighbor each edge faces."""
    p, s = where[i], step[i]
    away = np.linalg.norm(where - p, axis=1)
    close = [j for j in np.argsort(away)[1:18] if away[j] < 2.6 * s]
    poly = [(np.array(c) * s * 1.4, -1) for c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for j in close:
        n = where[j] - p
        size = np.linalg.norm(n)
        n = n / size
        limit = size * s / (s + step[j])
        out = []
        for k in range(len(poly)):
            (a, ea), (b, _) = poly[k], poly[(k + 1) % len(poly)]
            da, db = a @ n - limit, b @ n - limit
            if da <= 0:
                out.append((a, ea))
            if da * db < 0:
                cut = a + (b - a) * da / (da - db)
                out.append((cut, j) if da <= 0 else (cut, ea))
        poly = out
    return poly


def column(i, verts, faces, masks, tones):
    h, s = tall[i], step[i]
    if h < LAVA - 0.25:
        return
    poly = cell(i)
    close = s < 1 and where[i][1] > -5
    fine = 2 if s < 1 else 1
    gap = rng.uniform(0.008, 0.022) if stage[i] else rng.uniform(0.008, 0.03) * min(s, 0.8)
    corners = np.array([c for c, _ in poly])
    middle = corners.mean(0)
    # Walk around the edge. Corners are cut so they catch light instead of being sharp.
    ring, owner = [], []
    for k in range(len(poly)):
        a, b, before = corners[k], corners[(k + 1) % len(poly)], poly[k - 1][1]
        length = np.linalg.norm(b - a)
        if length < 0.05 * s:
            continue
        cut = min(0.3, 0.035 * s / length + 0.03)
        for f in np.linspace(cut, 1 - cut, fine + 1):
            ring.append(a + (b - a) * f)
            owner.append(poly[k][1])
    ring = np.array(ring)
    inward = middle - ring
    size = np.linalg.norm(inward, axis=1)[:, None]
    ring = ring + inward / size * gap
    m = len(ring)
    floor = np.array([tall[j] if j >= 0 else -9 for j in owner])
    low = np.maximum(np.minimum(floor - 0.3 * s, h - 0.22), LAVA - 0.3)
    # The face after the last point of an edge belongs to the corner.
    low = np.minimum(low, np.roll(low, -1))
    bevel = 0.02 if stage[i] else 0.035 * s
    rows = [(0.45, 0, 0), (0.82, 0, 0), (0.955, 0, 0), (0.988, -0.3 * bevel, 0), (1, -bevel, 0)]
    pitch = (0.24 if close else 0.45) if s < 1 else 1.3
    y, bottom = h - bevel, low.min()
    joint = h - rng.uniform(0.4, 1.3) * (1 if s < 1 else 1.8)
    shift = np.zeros(2)
    lines = []
    while y > bottom:
        y -= pitch * rng.uniform(0.8, 1.2)
        if y < joint + 0.07:
            # Columns split across into drums. Each sits a little off the last.
            for dy, r in ((0.06, 1.0), (0.018, 0.992), (0.0, 0.955), (-0.018, 0.992), (-0.06, 1.0)):
                if dy < 0:
                    shift = rng.normal(0, 0.012, 2) * s * (3 if walls[i] else 1)
                lines.append((r, joint + dy - h, shift))
            y = joint - 0.06
            joint -= rng.uniform(0.6, 1.9) * (1 if s < 1 else 2.0)
        else:
            lines.append((1, y - h, shift))
    rows += lines
    tip = rng.normal(0, 0.012 if stage[i] else 0.09 if h < 3 else 0.2, 2) * (0.25 if stage[i] else 1)
    base = sum(len(v) for v in verts)
    p = [np.array([[middle[0], 0, middle[1]]])]
    for r, dy, off in rows:
        q = middle + (ring - middle) * r + off
        p.append(np.stack([q[:, 0], np.full(m, dy), q[:, 1]], 1))
    p = np.vstack(p)
    top = smooth(-0.6, 0, p[:, 1])
    p[:, 1] += h + ((p[:, 0] - middle[0]) * tip[0] + (p[:, 2] - middle[1]) * tip[1]) * top
    p[:, 0] += where[i][0]
    p[:, 2] += where[i][1]
    # Weather the shafts and knock pieces off the rims.
    out = np.stack([p[:, 0] - where[i][0] - middle[0], 0 * top, p[:, 2] - where[i][1] - middle[1]], 1)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-3)[:, None]
    under = np.arange(len(p)) > 2 * m
    worn = 0.028 * s * fbm(p + i, 2.4, 3, 5) + 0.012 * s * noise(p, 7, 9)
    chip = smooth(0.2, 0.62, noise(p + i * 3.1, 3.4 / s, 12)) * under * smooth(-0.35, -0.02, p[:, 1] - h)
    p += out * (worn * under - 0.075 * s * chip)[:, None]
    p[:, 1] -= chip * (0.035 if stage[i] else 0.09) * s
    if not stage[i]:
        p[1 : 1 + 3 * m, 1] += 0.03 * s * fbm(p[1 : 1 + 3 * m], 2.2, 3, 4)
    f = [(0, 1 + (k + 1) % m, 1 + k) for k in range(m)]
    for r in range(len(rows) - 1):
        for k in range(m):
            q = (k + 1) % m
            if r > 4 and p[1 + r * m + k, 1] < low[k]:
                continue
            a, b = 1 + r * m, 1 + (r + 1) * m
            f.append((a + k, a + q, b + q, b + k))
    used = np.unique(np.concatenate([np.array(q) for q in f]))
    index = np.full(len(p), -1)
    index[used] = np.arange(len(used))
    verts.append(p[used])
    faces += [tuple(index[list(q)] + base) for q in f]
    # Ash settles on tops that are out of the way.
    ash = smooth(-0.05, 0.4, fbm(p, 0.7, 3, 21) + (0.02 if stage[i] else 0.25)) * (np.arange(len(p)) <= 4 * m)
    masks.append(ash[used])
    # Each column has its own shade, with streaks where water once ran down.
    streak = noise(p * [1, 0.12, 1] + i, 5.5, 31)
    shade = rng.uniform(0.72, 1.18) * (1 + 0.2 * streak * under)
    tones.append(np.where(stage[i], 0.9 + 0.2 * (shade - 0.95), shade)[used])


def columns(name, pick):
    verts, faces, masks, tones = [], [], [], []
    for i in np.nonzero(pick)[0]:
        column(i, verts, faces, masks, tones)
    out = model(name, np.vstack(verts), faces, np.concatenate(masks))
    set_mask(out, np.concatenate(tones), "tone")
    return out


front = np.abs(where[:, 0]) < 7.5
front &= where[:, 1] > -4.6
ledge = columns("ledge", front)
chasm = columns("chasm", ~front)


# --- broken pieces -------------------------------------------------------------
def drum(height, radius, seed):
    """A loose piece of column with six worn sides."""
    b = 0.06 * radius
    rows = [(0, 0), (0.6, 0), (0.93, 0), (1, b), (1, height * 0.33), (1, height * 0.67), (1, height - b), (0.93, height), (0.6, height), (0, height)]
    o = lathe("drum", [(r * radius, y) for r, y in rows], 30)
    p = points(o)
    a = np.arctan2(p[:, 2], p[:, 0])
    six = np.cos(math.pi / 6) / np.cos((a + 0.1 * np.sin(a + seed)) % (math.pi / 3) - math.pi / 6)
    p[:, [0, 2]] *= np.minimum(six, 1.1)[:, None]
    out = p - np.array([0, height / 2, 0])
    chip = smooth(0.15, 0.6, noise(p + seed, 3.2 / radius * 0.5, seed)) * (np.abs(out[:, 1]) > height * 0.3)
    p -= out * (0.16 * chip + 0.05 * fbm(p + seed, 3, 3, seed))[:, None]
    move(o, p)
    return o


pieces = []
for at, turn, r, h in (
    ((-4.35, 0.28, -2.2), (0, 0.5, 1.5), 0.31, 1.1),
    ((4.9, 0.3, -1.75), (0.1, -0.9, 1.45), 0.33, 0.9),
    ((-7.4, 0.3, -8.8), (0.2, 0.3, 1.2), 0.42, 2.6),
    ((6.6, 0.5, -9.6), (0.1, -0.5, -1.25), 0.42, 3.0),
    ((2.9, -1.35, -6.3), (0.5, 0.2, 0.25), 0.4, 1.0),
    ((-3.9, -1.5, -5.4), (-0.3, 0.2, 0.35), 0.42, 1.5),
):
    pieces.append(settle(drum(h, r, len(pieces) + 1), at, turn))
for k in range(30):
    # Rubble gathers along the back rim and the sides, clear of the fight.
    if k < 16:
        x, z, s = rng.uniform(-5.2, 5.2), rng.uniform(-2.55, -2.05), rng.uniform(0.05, 0.17)
    else:
        side = rng.choice([-1, 1])
        x, z, s = side * rng.uniform(4.75, 5.4), rng.uniform(-1.8, 1.8), rng.uniform(0.08, 0.24)
    pieces.append(boulder("stone", (x, s * 0.45, z), (s, s * 0.75, s * 0.9), k + 40, 8, 3 if s > 0.1 else 2))
for k, (x, z, s) in enumerate([(-1.7, -7.4, 0.7), (3.4, -8.2, 0.55), (-2.2, -13, 0.9), (4.6, -17, 1.1), (0.9, -5.2, 0.42)]):
    pieces.append(boulder("isle", (x, LAVA + s * 0.1, z), (s * 1.3, s * 0.75, s), k + 90, 10, 4))
rubble = join("rubble", pieces)
set_mask(rubble, smooth(0.35, 0.8, normals(rubble)[:, 1]) * smooth(-0.2, 0.4, fbm(points(rubble), 1.3, 2, 2)))


# --- lava ----------------------------------------------------------------------
lava = grid("lava", 61, 81, lambda u, v: np.stack([-15 + 30 * u, np.full(len(u), LAVA), -32 + 44 * v], 1))
p = points(lava)
mid, wide = river(p[:, 2])
shore = np.clip((p[:, 1] - land(p[:, 0], p[:, 2])) / 1.4, 0, 1)
ahead = np.stack([0.4 * np.cos((p[:, 2] + 5) * 0.17) * smooth(-7, -16, p[:, 2]), np.ones(len(p))], 1)
split = np.stack([np.sign(p[:, 0] - 0.5) * smooth(0, 2, np.abs(p[:, 0] - 0.5)), np.full(len(p), 0.35)], 1)
turn = smooth(-8.5, -4, p[:, 2])[:, None]
flow = ahead * (1 - turn) + split * turn
flow = np.where(p[:, 2:] > 1, [[0.8, 0.25]], flow)
code = np.column_stack([flow[:, 0] * 0.5 + 0.5, flow[:, 1] * 0.5 + 0.5, shore, np.ones(len(p))])

top = 6.35
fx = river(-30)[0]
fall = grid(
    "fall", 25, 33,
    lambda u, v: np.stack(
        [
            fx + (u - 0.5) * (2.9 + 1.1 * v + 0.3 * np.sin(v * 9)),
            top + 0.1 - (top - LAVA) * np.clip(v * 1.15 - 0.12, 0, 1) ** 1.25 + 0.0 * u,
            -31.2 + 2.6 * np.minimum(1, v * 3.2) ** 0.7 + 0.5 * v + 0.25 * np.cos((u - 0.5) * 3) + 0.12 * np.sin(u * 23) * v,
        ],
        1,
    ),
)


# --- camp ----------------------------------------------------------------------
stone_ = surface("CampStone", "stone", "4c4d52", shade="2a2a2f", light="85868a", wear=0.6, scale=3)
canvas = surface("Canvas", "cloth", "7d6a4c", wear=0.6, scale=3, height=0.5)
blanket = surface("Blanket", "cloth", "6b3428", wear=0.6, scale=3)
hide = surface("Strap", "leather", "4a2d1c", wear=0.8, scale=4)
iron = surface("Iron", "iron", "3b3a3d", wear=0.8, scale=4)
wood = surface("Pole", "wood", "5a4330", wear=0.6, scale=4)
char = surface("Char", "wood", "241c19", light="6b5a50", wear=0.6, scale=4)
clay = surface("Clay", "stone", "8a5236", wear=0.5, scale=3)

ring = [boulder("Ring", (0.47 * math.cos(a), 0.07, 0.47 * math.sin(a)), (0.13, 0.11, 0.1), 200 + i, 8, 3, 0.04) for i, a in enumerate(np.linspace(0, math.tau, 11, endpoint=False))]
seats = [
    settle(drum(0.4, 0.3, 31), (-1.85, 0, 0.1), (0, 0.3, 0)),
    settle(drum(0.38, 0.29, 32), (1.87, 0, 0.05), (0, 0.8, 0)),
    settle(drum(0.42, 0.31, 33), (0.05, 0, -1.5), (0, 0.1, 0)),
]
fuel = logs((0, 0, 0), 6, seed=4)
poles, knot, pot = kettle((0, 0, 0), 0.5)
rolls, bands = bedroll((-1.35, 0, -1.55), 0.5)
rolls2, bands2 = bedroll((1.5, 0, -1.45), -0.7, 6)
bag, strap, buckle = pack((-2.3, 0, -0.75), 0.7)
bag2, strap2, buckle2 = pack((2.35, 0, -0.7), -0.6, 5, 0.9)
jug = [lathe("Jug", [(0, 0.0), (0.09, 0.0), (0.135, 0.07), (0.145, 0.16), (0.11, 0.25), (0.05, 0.3), (0.045, 0.34), (0.06, 0.36), (0.045, 0.36), (0.03, 0.31), (0, 0.3)], 22, at, dent=0.02) for at in ((2.05, 0, -1.05), (2.32, 0, -1.2))]
corks = [lathe("Cork", [(0.036, 0.33), (0.034, 0.385), (0, 0.39)], 10, at) for at in ((2.05, 0, -1.05), (2.32, 0, -1.2))]
rope = coil((-2.0, 0, -1.35), 0.17)
paired = lambda mat, *lists: [(o, mat) for objs in lists for o in objs]
camp = props(
    {
        "camp": paired(stone_, ring, seats)
        + paired(char, fuel)
        + paired(wood, poles, corks)
        + paired(hide, knot, strap, strap2, bands, bands2)
        + paired(iron, pot, buckle, buckle2)
        + paired(canvas, bag, bag2, rope)
        + paired(blanket, rolls, rolls2)
        + paired(clay, jug)
    },
    "camp",
    768,
)["camp"]
camp.data.attributes.new("mask", "FLOAT", "POINT") if "mask" not in camp.data.attributes else None

tiles = [
    tile("rock", "seaside_rock", "4b4e53", "212227", "888889", keep=0.35, contrast=0.8, bump=1.2, stroke=3),
    tile("ash", "burned_ground_01", "5b5353", "2a2527", "8f8580", size=768, keep=0.25, bump=1.0),
]

# --- light -----------------------------------------------------------------------
paint(lava, matte("Lava", (0, 0, 0), (1.0, 0.27, 0.045), 2.3))
paint(fall, matte("Fall", (0, 0, 0), (1.0, 0.36, 0.08), 4.5))
hidden = [camp, *tiles]
for o in hidden:
    o.hide_render = True
lamp("AREA", (-3, 24, -6), (0.55, 0.68, 1.0), 5200, 12, (0, 0, -10))
lamp("AREA", (2, 26, -24), (0.6, 0.68, 1.0), 4200, 10, (1, 0, -22))
rock_color = {k: (0.2, 0.185, 0.185) for k in ("ledge", "chasm", "rubble")}
lamp("AREA", (fx, 2.5, -24.5), (1, 0.4, 0.1), 900, 3, (fx, 3, -31))
illuminate([ledge, chasm, rubble], rock_color, ambient=(0.055, 0.058, 0.085), samples=512)
for o in hidden:
    o.hide_render = False
cull([ledge, chasm, rubble], [lava])
# The river carries its drift and distance to the shore, the fall its own coordinates.
u, v = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 33))
layer = fall.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
layer.data.foreach_set("color", np.column_stack([u.ravel(), v.ravel(), u.ravel() * 0, u.ravel() * 0 + 1]).ravel())
fall.data.color_attributes.active_color = layer
layer = lava.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
layer.data.foreach_set("color", code.ravel())
lava.data.color_attributes.active_color = layer
deliver("areas/0", [ledge, chasm, rubble, lava, fall, camp, *tiles])
