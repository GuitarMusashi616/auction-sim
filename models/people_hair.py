"""Hair, beards and brows as layered cards that are combed over the skull.

All people share one texture with gray strands. Vertex colors give the hue."""

from people_body import *

CENTER = np.array([0, -0.03, 1.585])
# Columns of the shared picture: left, right.
WIDE, LOCK, WISP, BRAID, ROPE, FUZZ = (0.0, 0.25), (0.25, 0.44), (0.44, 0.56), (0.57, 0.7), (0.71, 0.84), (0.85, 1.0)


def strands(size=1024):
    """Gray strand picture with ragged tips, and its relief."""
    rng = np.random.default_rng(11)
    out = np.zeros((size, size, 4), dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)
    v = np.linspace(0, 1, size)[:, None]

    def wave(n, cells):
        x = np.linspace(0, cells, n)
        k = rng.random(cells + 2)
        i = x.astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        return k[i] * (1 - f) + k[i + 1] * f

    for (a, b), count, ragged, side in ((WIDE, 15, 0.26, 0.35), (LOCK, 11, 0.3, 0.45), (WISP, 5, 0.45, 0.6), (FUZZ, 13, 0.6, 0.5)):
        i, j = int(a * size) + 3, int(b * size) - 3
        w = j - i
        u = np.linspace(0, 1, w)[None]
        sway = (wave(size, 5)[:, None] - 0.5) * 0.09 * (0.3 + v)
        at = u + sway
        tone = np.zeros((size, w))
        rise = np.zeros((size, w))
        for scale, weight in ((count, 0.5), (count * 2.3, 0.3), (count * 5, 0.2)):
            n = int(scale) + 4
            phase = rng.random(n)
            cell = (at + 0.1) * scale
            k = np.clip(cell.astype(int), 0, n - 1)
            f = cell - k
            tone += weight * phase[k]
            rise += weight * np.sin(np.pi * np.clip(f, 0, 1)) ** 0.7
        n = count * 3 + 4
        k = np.clip(((at + 0.1) * count * 3).astype(int), 0, n - 1)
        ends = 1 - ragged * rng.random(n)[k] - side * np.abs(u - 0.5) ** 1.5 * 2.2
        start = 0.075 * rng.random(n)[k] ** 1.5
        alpha = smoothstep(0.012, -0.012, v - ends) * smoothstep(-0.004, 0.02, v - start)
        # Gaps between strands open toward the tip.
        gap = np.sin(np.pi * ((at + 0.1) * count * 3 % 1)) ** 0.5
        alpha *= 1 - smoothstep(0.45, 1.0, v) * (gap < 0.45) * 0.9
        alpha *= smoothstep(0.0, 0.03, u) * smoothstep(1.0, 0.97, u)
        if (a, b) == FUZZ:
            alpha *= gap > 0.3
        shade = 0.42 + 0.62 * tone * (0.55 + 0.45 * rise)
        shade *= 0.74 + 0.32 * smoothstep(0, 0.5, v)
        # A soft band of light, as painted hair has.
        shade *= 1 + 0.22 * np.exp(-(((v - 0.3 - 0.04 * np.sin(u * 9)) / 0.1) ** 2))
        out[:, i:j, :3] = shade[..., None]
        out[:, i:j, 3] = alpha
        height[:, i:j] = rise * 0.6 + tone * 0.4
    for (a, b), turns in ((BRAID, 16), (ROPE, 15)):
        i, j = int(a * size) + 2, int(b * size) - 2
        w = j - i
        u = np.linspace(0, 1, w)[None]
        if (a, b) == BRAID:
            side = u < 0.5
            t = np.where(side, u, 1 - u) * 2
            phase = (v * turns + np.where(side, 0, 0.5) - 0.75 * (1 - t) ** 1.2) % 1
            lobe = np.sin(np.pi * phase) ** 0.6 * (0.55 + 0.45 * np.sin(np.pi * np.clip(t, 0, 1)))
            fine = 0.5 + 0.5 * np.sin((phase * 5 + t * 3) * 2 * np.pi)
        else:
            phase = (v * turns + u * 1.3) % 1
            lobe = np.sin(np.pi * phase) ** 0.5
            fine = 0.5 + 0.5 * np.sin((phase * 4 + u * 7) * 2 * np.pi)
        noise = rng.random((size, w)) * 0.12
        out[:, i:j, :3] = np.clip(0.2 + 0.62 * lobe + 0.16 * fine * lobe + noise * lobe, 0, 1)[..., None]
        out[:, i:j, 3] = 1
        height[:, i:j] = lobe * 0.8 + fine * 0.15 * lobe
    # Spread color into the clear parts so that mipmaps keep it.
    clear = out[..., 3] < 0.05
    out[clear, :3] = 0.5
    gx = np.gradient(height, axis=1) * size / 90
    gy = np.gradient(height, axis=0) * size / 260
    n = unit(np.stack([-gx, -gy, np.ones_like(gx)], axis=-1))
    return np.clip(out, 0, 1), (n * 0.5 + 0.5).astype(np.float32)


def hair_material():
    if "Hair" in bpy.data.materials:
        return bpy.data.materials["Hair"]
    color, normal = strands()
    mat = bpy.data.materials.new("Hair")
    mat.use_nodes = True
    wire(mat, {"color": image("Hair_color", color), "normal": image("Hair_normal", normal[::2, ::2], False)}, alpha=True)
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.62
    # Vertex colors multiply the strands, as in the game.
    link = shader.inputs["Base Color"].links[0]
    source = link.from_socket
    tint = tree.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "Color"
    mix = paint.Nodes(tree).mix(1.0, source, tint.outputs[0], "MULTIPLY")
    tree.links.new(mix, shader.inputs["Base Color"])
    return mat


class Comb:
    """Lays strands over the male head. They are fitted to each person afterwards."""

    def __init__(self, base, seed=3):
        co, quads = base.shape["male"], base.fine
        self.skin = BVHTree.FromPolygons(co.tolist(), [tuple(dict.fromkeys(q)) for q in quads.tolist()])
        x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
        skull = ~((x > 0.0775) & (z < 1.592) & (z > 1.52) & (y > -0.07) & (y < 0.02))
        q, used, _ = cut(quads, skull & (z > 1.4))
        self.skull = BVHTree.FromPolygons(co[used].tolist(), [tuple(dict.fromkeys(q)) for q in q.tolist()])
        self.rng = np.random.default_rng(seed)
        self.co, self.uv, self.tint, self.faces = [], [], [], []
        self.size = 0

    def onto(self, direction, center=CENTER):
        """The point of the skull in a direction from its center."""
        hit = self.skull.ray_cast(Vector(center), Vector(direction))
        return None if hit[0] is None else (np.array(hit[0]), np.array(hit[1]))

    def outside(self, x, z, y=-0.05):
        """The skin in front of a place in the head. Looking from outside keeps clear
        of the hollow mouth."""
        a = np.array([0, y, z])
        d = unit(np.array([x, -1.0, 0]))
        hit = self.skull.ray_cast(Vector(a + d * 0.3), Vector(-d))
        return None if hit[0] is None else (np.array(hit[0]), np.array(hit[1]))

    def roots(self, count, keep, spread=0.35, edge=0, high=0.002):
        """Evenly spread roots, lowest first. Edge adds a row along the front hairline."""
        out = []
        for a in np.linspace(-1.42, 1.42, edge) if edge else ():
            for e in np.linspace(-0.2, 1.4, 120):
                hit = self.onto((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                if hit and hairline(hit[0]) > high + 0.004 * self.rng.random():
                    if keep(hit[0]):
                        out.append(hit)
                    break
        for i in range(count):
            z = 1 - 1.7 * (i + 0.5) / count
            a = i * 2.39996
            d = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
            d += self.rng.normal(0, spread / math.sqrt(count), 3)
            hit = self.onto(d)
            if hit and keep(hit[0]):
                out.append(hit)
        return sorted(out, key=lambda h: h[0][2])

    def run(self, start, way, length, steps=9, lift=0.008, end=None, fall=0.0, hold=0.5, body=0.022, loose=0.0):
        """A path from a root. Way gives the combing direction at a point. Fall pulls
        it down, hold is how fast it turns. Lift is its height over the skin."""
        p, n = start
        v = unit(np.array(way(p)) - n * np.dot(way(p), n) * 0.8 + n * 0.25)
        path, out = [p + n * 0.002], [n]
        ds = length / steps
        end = lift if end is None else end
        for i in range(1, steps + 1):
            t = i / steps
            q = path[-1]
            v = unit(v * (1 - hold) + unit(np.array(way(q))) * hold + np.array([0, 0, -fall * t]) + self.rng.normal(0, loose, 3))
            q = q + v * ds
            h = lift + (end - lift) * t
            for tree, gap in ((self.skull, h), (self.skin, min(h, body) if q[2] > 1.47 else max(h, body))):
                near, normal, _, far = tree.find_nearest(Vector(q))
                near, normal = np.array(near), np.array(normal)
                side = np.dot(q - near, normal)
                if side < gap and far < 0.09:
                    q = q + normal * (gap - side)
                    n = normal
            v = unit(q - path[-1])
            path.append(q)
            out.append(n)
        path = np.array(path)
        for _ in range(2):
            path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
        return path, np.array(out)

    def card(self, path, out, width, column=LOCK, color=(1, 1, 1), tip=None, curl=0.35, taper=(0.75, 1, 0.55), roll=0.0, flip=None):
        """A curved ribbon of three columns along a path."""
        n = len(path)
        t = np.linspace(0, 1, n)
        go = unit(np.gradient(path, axis=0))
        side = unit(np.cross(go, out))
        up = np.cross(side, go)
        a = roll
        side, up = side * math.cos(a) + up * math.sin(a), up * math.cos(a) - side * math.sin(a)
        w = width * np.interp(t, [0, 0.4, 1], taper)[:, None] / 2
        base = self.size
        for k in (-1, 0, 1):
            self.co.append(path + side * w * k - up * w * curl * abs(k) + up * w * curl * 0.4)
        color = np.asarray(color, dtype=float)
        tip = color if tip is None else np.asarray(tip, dtype=float)
        shade = color * (1 - t[:, None]) + tip * t[:, None]
        # Roots are darker, because light does not reach them.
        shade = shade * np.interp(t, [0, 0.25, 1], [0.55, 1, 1.08])[:, None]
        l, r = column
        if flip if flip is not None else self.rng.random() < 0.5:
            l, r = r, l
        for u in (l + (r - l) * 0.03, (l + r) / 2, r - (r - l) * 0.03):
            self.uv.append(np.c_[np.full(n, u), 0.004 + t * 0.992])
            self.tint.append(shade)
        for k in range(2):
            for i in range(n - 1):
                self.faces.append((base + k * n + i, base + k * n + i + 1, base + (k + 1) * n + i + 1, base + (k + 1) * n + i))
        self.size += 3 * n

    def rope(self, path, width, column=ROPE, color=(1, 1, 1), tip=None, sides=6, taper=(0.8, 1, 0.45), flat=0.85, repeat=1.0):
        """A round braid or matted lock."""
        n = len(path)
        t = np.linspace(0, 1, n)
        go = unit(np.gradient(path, axis=0))
        side = unit(np.cross(go, [0, -1, 0.15]))
        up = np.cross(side, go)
        w = width * np.interp(t, [0, 0.3, 1], taper)[:, None] / 2
        base = self.size
        color = np.asarray(color, dtype=float)
        tip = color if tip is None else np.asarray(tip, dtype=float)
        shade = color * (1 - t[:, None]) + tip * t[:, None]
        l, r = column
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides
            self.co.append(path + side * w * math.cos(a) + up * w * math.sin(a) * flat)
            u = abs(((k / sides) * 2) % 2 - 1)
            self.uv.append(np.c_[np.full(n, l + 0.004 + (r - l - 0.008) * u), np.clip(t * repeat, 0, 1)])
            self.tint.append(shade)
        for k in range(sides):
            for i in range(n - 1):
                self.faces.append((base + k * n + i, base + (k + 1) * n + i, base + (k + 1) * n + i + 1, base + k * n + i + 1))
        self.size += (sides + 1) * n
        tips = self.co[-(sides + 1) :]
        end = path[-1] + go[-1] * width * 0.5
        for c in tips:
            c[-1] = c[-1] * 0.25 + end * 0.75

    def finish(self, name, person, near=None):
        """The cards as one mesh, fitted to a person."""
        if not self.size:
            return None
        co, weights = person.follow(np.concatenate(self.co), near, soft=0.5, floor=0.012)
        obj = build(name, co, self.faces)
        uv, tint = np.concatenate(self.uv), np.concatenate(self.tint)
        loops = np.array([l.vertex_index for l in obj.data.loops])
        obj.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[loops].astype(np.float32).ravel())
        layer = obj.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", np.c_[np.clip(tint, 0, 1), np.ones(len(tint))].astype(np.float32).ravel())
        paint.paint(obj, hair_material())
        return obj, weights


def lit(color, k):
    return np.clip(linear(color) * k, 0, 1)


BROW = [(0.011, -0.145, 1.5935), (0.022, -0.142, 1.5975), (0.034, -0.134, 1.5995), (0.046, -0.12, 1.5965), (0.053, -0.108, 1.591)]


def brows(comb, color, width=0.008, thick=9, length=0.017, lift=0.0, wild=0.12):
    """Short hairs that follow the ridge outward."""
    line = np.array(BROW)
    t = np.linspace(0, 1, len(line))
    for s in (1, -1):
        for i in range(thick):
            u = i / (thick - 1) * 0.86
            p = np.array([np.interp(u, t, line[:, k]) for k in range(3)]) + (0, 0, lift)
            q = np.array([np.interp(min(1, u + 0.2), t, line[:, k]) for k in range(3)]) + (0, 0, lift)
            go = unit(q - p + np.array([0, 0, 0.006 * (1 - u) * 2 + comb.rng.normal(0, wild * 0.01)]))
            near, normal, _, _ = comb.skin.find_nearest(Vector(p * (s, 1, 1)))
            path = []
            for k in range(4):
                x = (p + go * length * k / 3) * (s, 1, 1)
                a, n, _, _ = comb.skin.find_nearest(Vector(x))
                path.append(np.array(a) + np.array(n) * (0.0016 + 0.0012 * k / 3))
            comb.card(np.array(path), np.tile(np.array(normal), (4, 1)), width * (0.85 - 0.35 * u), FUZZ, lit(color, 0.9), curl=0.1, taper=(0.9, 1, 0.6))


def jawline(comb, count, low=1.445, high=1.52, wide=0.068, lip=True):
    """Roots of a beard: chin, jaw and the upper lip."""
    out = []
    for i in range(count):
        a = ((i * 0.618034) % 1 * 2 - 1) * 1.45
        z = low + (high - low) * ((i * 0.7548777) % 1)
        hit = comb.outside(math.tan(a) + comb.rng.normal(0, 0.02), z, -0.055)
        if hit is None:
            continue
        p = hit[0]
        mouth = abs(p[0]) < 0.034 and 1.489 < p[2] < 1.516
        if mouth or (p[2] > 1.505 and abs(p[0]) < 0.042):
            continue
        out.append(hit)
    return sorted(out, key=lambda h: h[0][2])


def orc(comb, beard, color):
    dark, light = lit(color, 1), lit(color, 2.4)
    # A crest from brow to nape, tied back, with shaved sides.
    knot = np.array([0, 0.062, 1.668])
    way = lambda p: knot - p + np.array([0, 0.02, 0.03])
    for p, n in comb.roots(260, lambda p: hairline(p) > 0.004 and abs(p[0]) < 0.047 - 0.1 * max(0, 1.63 - p[2])):
        far = np.linalg.norm(knot - p)
        path, out = comb.run((p, n), way, far * 1.04, 7, 0.006 + 0.01 * (p[2] - 1.55) / 0.13, 0.016)
        comb.card(path, out, 0.03, WIDE, dark, light * 0.7, taper=(0.75, 1, 0.6))
    for i in range(14):
        a = i * 2.4
        off = np.array([math.cos(a) * 0.012, 0, math.sin(a) * 0.012])
        go = np.array([math.cos(a) * 0.35, 1.0, 0.25 + 0.3 * math.sin(a)])
        path = [knot + off + (0, -0.012, 0)]
        v = unit(go)
        for k in range(9):
            v = unit(v + (0, -0.05, -0.3))
            path.append(path[-1] + v * 0.024)
        comb.card(np.array(path), np.tile([math.cos(a), 0.2, math.sin(a)], (10, 1)), 0.032, WIDE, dark, light, taper=(0.6, 1, 0.5))
    brows(beard, color, 0.011, 9, 0.018, -0.003)
    for p, n in jawline(beard, 70, 1.448, 1.5):
        if abs(p[0]) > 0.04:
            continue
        path, out = beard.run((p, n), lambda q: (-q[0] * 5, -0.35, -1), 0.06 + 0.02 * beard.rng.random(), 5, 0.004, 0.004, body=0.004)
        beard.card(path, out, 0.017, LOCK, dark, light * 0.7)


def troll(comb, beard, color):
    dark, light = lit(color, 1), lit(color, 2.0)
    # Long matted ropes swept back over the skull.
    way = lambda p: (p[0] * 1.6, 1 if p[1] < 0.03 else 0.12, -0.15 if p[2] > 1.63 else -1.3)
    for p, n in comb.roots(74, lambda p: hairline(p, 0.002) > 0 and p[2] > 1.572):
        length = 0.3 + 0.1 * comb.rng.random() + 0.25 * max(0, p[2] - 1.6)
        path, out = comb.run((p, n), way, length, 11, 0.009 + 0.08 * max(0, p[2] - 1.62), 0.02, fall=0.7, hold=0.5, loose=0.04)
        k = 0.75 + 0.5 * comb.rng.random()
        comb.rope(path, 0.0225 + 0.006 * comb.rng.random(), ROPE, dark * k, light * k, sides=4, taper=(0.75, 1, 0.55))
    brows(beard, color, 0.009, 9, 0.02, -0.001)
    for i, x in enumerate((-0.017, 0, 0.017)):
        hit = beard.outside(x * 10, 1.468)
        path, out = beard.run(hit, lambda q: (0, -0.15, -1), 0.085 if x == 0 else 0.06, 7, 0.005, 0.006, body=0.006)
        beard.rope(path, 0.014, ROPE, dark, light, sides=5)


def elf(comb, beard, color):
    dark, light = lit(color, 0.95), lit(color, 1.25)
    part = 0.016

    def way(p):
        s = 1 if p[0] > part else -1
        # Over the crown to the back, so that the ears stay free.
        if p[1] < 0.012:
            return (s * (0.3 if p[2] > 1.62 and p[1] < -0.05 else 0.1), 1, -0.3 if p[2] > 1.61 else 0.1)
        return (s * 0.04, 0.05, -1)

    for p, n in comb.roots(100, lambda p: hairline(p, 0.0) > 0, edge=30):
        length = 0.3 + 0.07 * comb.rng.random() + 0.5 * max(0, p[2] - 1.55)
        lift = 0.005 + 0.12 * max(0, p[2] - 1.6)
        path, out = comb.run((p, n), way, length, 9, lift, 0.012, fall=0.8, hold=0.72, loose=0.02)
        k = 0.8 + 0.35 * comb.rng.random()
        comb.card(path, out, 0.056, WIDE, dark * k, light * k, taper=(0.6, 1, 0.65))
    # A braid behind each ear and loose strands at the temples.
    for s in (1, -1):
        hit = comb.onto((s * 0.8, -0.35, 0.55))
        path, out = comb.run(hit, lambda p: (s * 0.15, 0.9 if p[2] > 1.585 else 0.0, -0.45), 0.37, 14, 0.012, 0.014, fall=0.5, hold=0.35)
        comb.rope(path, 0.0145, BRAID, light, light, sides=6, repeat=0.9)
        for k in range(3):
            hit = comb.onto((s * (0.72 + 0.05 * k), -0.62 + 0.05 * k, 0.62))
            path, out = comb.run(hit, lambda p: (s * 0.25, -0.05, -1), 0.17 + 0.03 * k, 9, 0.006, 0.01, fall=0.3, hold=0.45)
            comb.card(path, out, 0.011, WISP, dark, light)
    brows(beard, color, 0.0052, 9, 0.016, 0.0)


def smith(comb, beard, color, bald=0.0):
    dark, light = lit(color, 0.8), lit(color, 1.35)
    way = lambda p: (p[0] * 3, 1 if p[1] < 0.02 else 0.05, 0.35 if p[1] < 0.0 else -1.2)
    for p, n in comb.roots(120, lambda p: hairline(p, 0.0) > 0 and not (bald and p[2] > 1.62), edge=0 if bald else 22):
        length = 0.13 + 0.05 * comb.rng.random()
        path, out = comb.run((p, n), way, length, 7, 0.009 + 0.1 * max(0, p[2] - 1.61), 0.014, fall=0.7, hold=0.6, loose=0.04)
        k = 0.75 + 0.45 * comb.rng.random()
        comb.card(path, out, 0.044, WIDE, dark * k, light * k, taper=(0.6, 1, 0.6))
    brows(beard, color, 0.014, 10, 0.022, -0.002, 0.3)

    def down(q):
        return (q[0] * 2.0 if q[2] > 1.44 else -q[0] * 3.5, -0.42 if q[2] > 1.42 else -0.12, -1)

    # A broad beard down to the chest that narrows into two bound tails.
    for p, n in jawline(beard, 100, 1.446, 1.55):
        side = abs(p[0]) / 0.07
        length = (0.21 - 0.12 * side) * (0.85 + 0.3 * beard.rng.random())
        path, out = beard.run((p, n), down, length, 7, 0.008 + 0.01 * (1 - side), 0.02, fall=0.15, hold=0.4, body=0.018, loose=0.035)
        k = 0.7 + 0.5 * beard.rng.random()
        beard.card(path, out, 0.042, WIDE, dark * k, light * k, taper=(0.55, 1, 0.55))
    for s in (1, -1):
        # Mustache.
        for i in range(9):
            hit = beard.outside(s * (0.03 + 0.021 * i), 1.5185 + 0.001 * (i % 3))
            path, out = beard.run(hit, lambda q: (s * 1.0, -0.25, -0.45 - 14 * abs(q[0])), 0.085 - 0.003 * i, 7, 0.011, 0.02, hold=0.5, body=0.01)
            beard.card(path, out, 0.019, LOCK, dark, light, taper=(0.75, 1, 0.45))
        start = np.array([s * 0.026, -0.172, 1.425])
        path = [start]
        v = unit(np.array([0, -0.12, -1.0]))
        for k in range(9):
            v = unit(v + (0, 0.035, 0))
            path.append(path[-1] + v * 0.02)
        beard.rope(np.array(path), 0.031, BRAID, dark, light, sides=7, repeat=0.55, taper=(0.9, 1, 0.6))


def sage(comb, beard, color):
    dark, gray = lit(color, 1), linear("8d8781")
    # Braids drawn up from the hairline into a high knot.
    knot = np.array([0, 0.045, 1.697])
    count = 26
    for ring, (drop, size) in enumerate(((0.0, 0.0145), (0.028, 0.015), (0.056, 0.014))):
        for i in range(count - ring * 7):
            a = 2 * math.pi * (i + 0.5 * (ring % 2)) / (count - ring * 7)
            best = None
            for e in np.linspace(-0.6, 1.4, 80):
                hit = comb.onto((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                if hit and hairline(hit[0]) > 0.003 + drop:
                    best = hit
                    break
            if not best:
                continue
            far = np.linalg.norm(knot - best[0])
            path, out = comb.run(best, lambda q: knot - q + np.array([0, 0, 0.018]), far * 1.02, 7, 0.004 + 0.003 * ring, 0.009, hold=0.6)
            silver = i in (3, 4) and ring == 0
            tone = gray if silver else dark * (0.8 + 0.5 * comb.rng.random())
            comb.rope(path, size, BRAID, tone, tone * 1.15, sides=4, repeat=0.8, taper=(0.7, 1, 0.9))
    for i in range(9):
        a = i * 2 * math.pi / 9
        path = []
        for k in range(10):
            t = k / 9
            b = a + t * 4.4
            r = 0.035 * math.sin(math.pi * (0.12 + 0.76 * t))
            path.append(knot + (math.cos(b) * r, 0.012 + math.sin(b) * r, -0.004 + 0.045 * t))
        comb.rope(np.array(path), 0.0175, BRAID, gray if i == 0 else dark * (0.8 + 0.06 * i), None, sides=5, repeat=0.7, taper=(1, 1, 0.8))
    brows(beard, color, 0.0062, 9, 0.016, 0.0)


def gnome(comb, beard, color):
    dark, light = lit(color, 0.75), lit(color, 1.4)
    way = lambda p: (p[0] * 5 + 0.35, 0.9, np.interp(p[2], [1.53, 1.6, 1.64, 1.68], [-1.1, -0.5, 0.35, 0.5]))
    for p, n in comb.roots(200, lambda p: hairline(p, 0.0) > 0):
        length = 0.06 + 0.035 * comb.rng.random() + 0.12 * max(0, p[2] - 1.62)
        path, out = comb.run((p, n), way, length, 6, 0.008 + 0.13 * max(0, p[2] - 1.6), 0.014 + 0.16 * max(0, p[2] - 1.6), hold=0.4, loose=0.1)
        k = 0.7 + 0.5 * comb.rng.random()
        comb.card(path, out, 0.032, WIDE if comb.rng.random() < 0.6 else LOCK, dark * k, light * k, taper=(0.6, 1, 0.45))
    brows(beard, color, 0.009, 9, 0.019, 0.001, 0.3)
    # Side whiskers that run into a tufted chin.
    for i in range(46):
        s = 1 if i % 2 else -1
        t = i / 46
        z = 1.57 - 0.072 * t
        hit = beard.outside(s * (9 - 8 * t), z)
        if hit is None:
            continue
        path, out = beard.run(hit, lambda q: (s * 0.45, -0.25, -1), 0.036 + 0.014 * beard.rng.random(), 4, 0.005, 0.011, hold=0.4, body=0.006)
        beard.card(path, out, 0.018, LOCK, dark, light)
    for p, n in jawline(beard, 60, 1.452, 1.49):
        if abs(p[0]) < 0.02:
            path, out = beard.run((p, n), lambda q: (-q[0] * 8, -0.8, -1), 0.05, 5, 0.004, 0.008, body=0.005)
            beard.card(path, out, 0.015, LOCK, dark, light)


def sleek(comb, dark, light, knot, count=130, keep=lambda p: True, width=0.038, lift=0.007, high=0.0):
    """Hair drawn back flat from the whole hairline to one point."""
    knot = np.array(knot)
    for p, n in comb.roots(count, lambda p: hairline(p, high) > 0 and keep(p), edge=30, high=high):
        far = np.linalg.norm(knot - p)
        path, out = comb.run((p, n), lambda q: knot - q, far * 1.05 + 0.01, 6, lift, 0.012, hold=0.65)
        k = 0.8 + 0.4 * comb.rng.random()
        comb.card(path, out, width, WIDE, dark * k, light * k, taper=(0.6, 1, 0.6))


def bun(comb, dark, light, knot, size=0.036, thick=0.02):
    for i in range(8):
        a = i * 2 * math.pi / 8
        path = []
        for k in range(9):
            t = k / 8
            b = a + t * 4.2
            r = size * math.sin(math.pi * (0.1 + 0.8 * t))
            path.append(np.array(knot) + (math.cos(b) * r, (t - 0.35) * size * 1.5, math.sin(b) * r))
        k = 0.8 + 0.4 * comb.rng.random()
        comb.rope(np.array(path), thick, ROPE, dark * k, light * k, sides=5, repeat=0.6, taper=(1, 1, 0.8))


def tail(comb, dark, light, knot, go, length, count=14, fall=0.3, width=0.032):
    for i in range(count):
        a = i * 2.4
        side = np.array([math.cos(a), 0, math.sin(a)])
        path = [np.array(knot) + side * 0.011]
        v = unit(np.array(go) + side * 0.3)
        for k in range(9):
            v = unit(v + (0, -0.04, -fall))
            path.append(path[-1] + v * length / 9)
        comb.card(np.array(path), np.tile(side + (0, 0.2, 0), (10, 1)), width, WIDE, dark, light, taper=(0.6, 1, 0.5))


def plait(comb, dark, light, start, go, length, width=0.03, fall=0.4, forward=0.0):
    path, v = [np.array(start)], unit(np.array(go, dtype=float))
    for k in range(13):
        v = unit(v + (0, forward, -fall))
        path.append(path[-1] + v * length / 13)
    comb.rope(np.array(path), width, BRAID, dark, light, sides=7, repeat=0.9, taper=(0.9, 1, 0.55))


def wisps(comb, dark, light, places, length=0.12):
    for s, x, y, z in places:
        path, out = comb.run(comb.onto((s * x, y, z)), lambda p: (s * 0.2, -0.05, -1), length, 8, 0.006, 0.01, fall=0.3, hold=0.45)
        comb.card(path, out, 0.012, WISP, dark, light)


def grizz(comb, beard, color):
    dark, light = lit(color, 0.9), lit(color, 1.8)
    sleek(comb, dark, light, (0, 0.075, 1.56), 130, high=0.006)
    brows(beard, color, 0.012, 9, 0.022, -0.001, 0.4)
    for p, n in jawline(beard, 90, 1.446, 1.495):
        if abs(p[0]) < 0.036:
            path, out = beard.run((p, n), lambda q: (-q[0] * 9, -0.3, -1), 0.085, 6, 0.005, 0.006, body=0.006)
            beard.card(path, out, 0.022, LOCK, dark, light)
    for s in (1, -1):
        for i in range(6):
            path, out = beard.run(beard.outside(s * (0.03 + 0.025 * i), 1.518), lambda q: (s, -0.2, 0.25 if abs(q[0]) > 0.03 else -0.25), 0.075, 7, 0.008, 0.014, body=0.01)
            beard.card(path, out, 0.013, LOCK, dark, light, taper=(0.7, 1, 0.3))


def vexa(comb, beard, color):
    dark, light = lit(color, 0.9), lit(color, 1.7)
    knot = (0, 0.055, 1.672)
    sleek(comb, dark, light, knot)
    bun(comb, dark, light, knot, 0.026, 0.017)
    tail(comb, dark, light, knot, (0, 0.8, 0.8), 0.27)
    wisps(comb, dark, light, [(s, 0.8, -0.55, 0.55) for s in (1, -1)], 0.14)
    brows(beard, color, 0.0065, 9, 0.018, 0.001)


def rix(comb, beard, color):
    dark, light = lit(color, 0.85), lit(color, 1.6)
    way = lambda p: (p[0] * 14, 0.6, 0.5)
    for p, n in comb.roots(210, lambda p: hairline(p) > 0 and (abs(p[0]) > 0.05 or p[1] > 0.045) and p[2] < 1.655):
        path, out = comb.run((p, n), way, 0.07 + 0.05 * comb.rng.random(), 6, 0.008, 0.035, hold=0.45, loose=0.16)
        comb.card(path, out, 0.032, LOCK, dark, light, taper=(0.6, 1, 0.45))
    brows(beard, color, 0.013, 9, 0.026, 0.002, 0.8)


def pippa(comb, beard, color):
    dark, light = lit(color, 0.95), lit(color, 1.5)
    knot = (0, 0.066, 1.63)
    sleek(comb, dark, light, knot, 130, lift=0.012)
    bun(comb, dark, light, knot, 0.042, 0.026)
    wisps(comb, dark, light, [(s, 0.82, -0.5 - 0.1 * k, 0.45 + 0.12 * k) for s in (1, -1) for k in (0, 1)], 0.1)
    brows(beard, color, 0.0058, 8, 0.016, 0.0015)


def brom(comb, beard, color):
    smith(comb, beard, color, bald=0.028)


def grusha(comb, beard, color):
    dark, light = lit(color, 1), lit(color, 2.2)
    for s in (1, -1):
        spot = np.array([s * 0.07, 0.035, 1.6])
        sleek(comb, dark, light, spot, 130, lambda p: p[0] * s >= 0, width=0.03)
        plait(comb, dark, light, spot, (s * 0.7, 0.2, -0.3), 0.3, 0.031, 0.5, -0.06)
    brows(beard, color, 0.009, 9, 0.018, -0.001)


def lira(comb, beard, color):
    dark, light = lit(color, 1), lit(color, 2.0)
    knot = (0, 0.06, 1.66)
    sleek(comb, dark, light, knot, 130, lift=0.012)
    bun(comb, dark, light, knot, 0.038, 0.022)
    ring = []
    for k in range(17):
        a = -1.9 + 3.8 * k / 16
        hit = comb.onto((math.sin(a) * 0.9, -math.cos(a) * 0.55, 0.95))
        ring.append(hit[0] + hit[1] * 0.012)
    comb.rope(np.array(ring), 0.019, BRAID, dark, light, sides=6, repeat=1, taper=(0.8, 1, 0.8))
    wisps(comb, dark, light, [(s, 0.8, -0.62 + 0.06 * k, 0.5) for s in (1, -1) for k in (0, 1)], 0.19)
    brows(beard, color, 0.0052, 9, 0.016, 0.0005)


def ivy(comb, beard, color):
    dark, light = lit(color, 0.9), lit(color, 1.4)
    knot = (0, 0.07, 1.565)
    sleek(comb, dark, light, knot, 130, lift=0.012)
    plait(comb, dark, light, knot, (0, 0.5, -0.6), 0.36, 0.036, 0.35, 0.02)
    wisps(comb, dark, light, [(s, 0.8, -0.65 + 0.08 * k, 0.55) for s in (1, -1) for k in (0, 1, 2)], 0.15)
    brows(beard, color, 0.0055, 9, 0.016, 0.0005)


def rue(comb, beard, color):
    dark, light = lit(color, 0.85), lit(color, 1.1)
    knot = (0, 0.075, 1.6)
    sleek(comb, dark, light, knot, 130, lift=0.013, high=0.003)
    bun(comb, dark, light, knot, 0.036, 0.022)
    wisps(comb, dark, light, [(s, 0.8, -0.5 - 0.1 * k, 0.4 + 0.15 * k) for s in (1, -1) for k in (0, 1, 2)], 0.13)
    brows(beard, color, 0.006, 7, 0.016, 0.001, 0.4)


def oryn(comb, beard, color):
    dark, light = lit(color, 0.75), lit(color, 1.1)
    knot = np.array([0, 0.03, 1.692])
    sleek(comb, dark, light, knot, 130, lift=0.009)
    for i in range(11):
        a = i * 2.4
        path, v = [knot + (math.cos(a) * 0.012, math.sin(a) * 0.012, 0)], unit(np.array([math.cos(a) * 0.4, 0.5, 1]))
        for k in range(10):
            v = unit(v + (0, 0.12, -0.33))
            path.append(path[-1] + v * 0.034)
        comb.rope(np.array(path), 0.02, ROPE, dark, light, sides=5)
    brows(beard, color, 0.009, 9, 0.026, 0)
    for x in (-0.012, 0.012):
        path, out = beard.run(beard.outside(x * 10, 1.468), lambda q: (0, -0.12, -1), 0.13, 8, 0.005, 0.006, body=0.006)
        beard.rope(path, 0.016, BRAID, dark, light, sides=5)


def tarn(comb, beard, color):
    dark, light = lit(color, 0.8), lit(color, 1.5)
    way = lambda p: (p[0] * 4, 0.45 + 6 * max(0, p[1]), 1 - 9 * max(0, 1.63 - p[2]))
    for p, n in comb.roots(420, lambda p: hairline(p) > 0.002 and abs(p[0]) < 0.024):
        path, out = comb.run((p, n), way, 0.1 + 0.03 * comb.rng.random(), 6, 0.02, 0.09, hold=0.4, loose=0.06)
        comb.card(path, out, 0.032, LOCK, dark, light, taper=(0.8, 1, 0.45), roll=1.2)
    brows(beard, color, 0.01, 9, 0.02, -0.002)


STYLES = {k: v for k, v in globals().items() if k in PEOPLE}


def hair(person):
    """The hair, which hoods and helmets hide, and the beard with the brows."""
    x, y, z = np.abs(person.rest[:, 0]), person.rest[:, 1], person.rest[:, 2]
    skull = (z > 1.3) & ~((x > 0.0775) & (z < 1.6) & (z > 1.515) & (y > -0.07) & (y < 0.03))
    out = {}
    combs = Comb(person.base), Comb(person.base, 5)
    STYLES[person.spec.get("style", person.who)](*combs, person.spec["hair"])
    for label, comb in zip(("hair", "beard"), combs):
        made = comb.finish(f"{person.who}.{label}", person, skull)
        if made:
            out[label] = made
    return out
