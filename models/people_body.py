"""Builds one person's skin: the reshaped body, the painted head and the eyes."""

from people_faces import *


def bell(p, c, r):
    """1 at a point, mirrored left and right, falling to 0 at the reach."""
    out = 0
    for s in (1, -1) if c[0] else (1,):
        t = np.linalg.norm((p - np.array(c) * (s, 1, 1)) / np.array(r if np.ndim(r) else (r,) * 3), axis=1)
        out = np.maximum(out, np.where(t < 1, (1 - np.minimum(t, 1) ** 2) ** 2, 0))
    return out


def hairline(p, high=0.0):
    """How far a point of the skull lies above the hairline, in meters."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    a = np.arctan2(x, -(y + 0.03))
    line = np.interp(
        a,
        [0, 0.3, 0.6, 0.85, 1.1, 1.3, 1.45, 1.62, 1.8, 2.1, 2.5, 3.15],
        [1.634, 1.637, 1.642, 1.628, 1.61, 1.592, 1.574, 1.588, 1.585, 1.56, 1.52, 1.5],
    )
    return z - line - high


class Person:
    def __init__(self, base, who):
        self.who, self.base = who, base
        self.spec = spec = PEOPLE[who]
        rest = base.shape["male"]
        self.rest = rest
        blend = rest + (base.shape["female"] - rest) * spec["female"]
        blend -= (0, 0, blend[:, 2].min() - rest[:, 2].min())
        self.plain = blend
        co = sculpt(blend, rest, normals(blend, base.fine), spec["brushes"])
        self.weights = base.refine(base.weights)
        at = base.joints(co[: base.count])
        # Lids and eyes turn around the center of the ball, which the lids enclose.
        ball = (joints()["eye_l"] - EYE) * 1.0
        eye = base.joints(co[: base.count])["eye_l"]
        for s, k in (("l", 1), ("r", -1)):
            at["eye_" + s] = at["lid_" + s] = eye * (k, 1, 1)
        # Upper lids rest a little lower than on the scan, which stares.
        droop = math.radians(spec.get("droop", 7))
        lids = base.refine(self.lids())
        for i, s in enumerate("lr"):
            v = co - at["eye_" + s]
            turned = v @ np.array(Matrix.Rotation(droop, 3, "X")).T
            co = co + lids[:, i : i + 1] * (turned - v)
        co, at = reshape(co, self.weights, at, spec["sizes"])
        scale = spec["tall"] / co[:, 2].max()
        self.co = co * scale
        self.at = {k: v * scale for k, v in at.items()}
        self.scale = scale
        # How the space around each vertex was turned and stretched.
        self.stretch = self.measure()
        c, r, e = self.eye_ball()
        self.ball = r

    def eye_ball(self):
        """Center and radius of the ball behind the lids of the finished head."""
        c = self.at["eye_l"]
        ball = self.base.shape["male"][: self.base.count]
        near = np.linalg.norm(self.rest - np.array(joints()["eye_l"]), axis=1)
        rim = (near < 0.0152) & (self.rest[:, 0] > 0) & (self.rest[:, 1] < -0.124)
        d = np.linalg.norm(self.co[rim] - c, axis=1)
        return c, np.percentile(d, 12) * 0.985, rim

    def measure(self):
        """A 3x3 matrix per vertex from the male body to this one, fitted to its ring."""
        a, b = self.rest, self.co
        quads = self.base.fine
        n = len(a)
        xx, xy = np.zeros((n, 3, 3)), np.zeros((n, 3, 3))
        na, nb = normals(a, quads), normals(b, quads)
        size = np.sqrt(np.abs((b * b).sum() / (a * a).sum()))
        for i in range(4):
            for j in range(4):
                u, v = quads[:, i], quads[:, j]
                da, db = a[v] - a[u], b[v] - b[u]
                np.add.at(xx, u, da[:, :, None] * da[:, None, :])
                np.add.at(xy, u, db[:, :, None] * da[:, None, :])
        weight = np.trace(xx, axis1=1, axis2=2)
        thick = np.sqrt(np.abs(np.trace(xy @ np.linalg.pinv(xx + 1e-9 * np.eye(3)), axis1=1, axis2=2)) / 2)
        thick = np.sqrt(((xy**2).sum((1, 2)) / np.maximum((xx**2).sum((1, 2)), 1e-20)) ** 0.5)
        xx += (weight * 0.5)[:, None, None] * na[:, :, None] * na[:, None, :]
        xy += (weight * 0.5 * np.minimum(thick, 1.6))[:, None, None] * nb[:, :, None] * na[:, None, :]
        return xy @ np.linalg.inv(xx + 1e-10 * np.eye(3))

    def follow(self, points, near=None, soft=0.35, floor=0.008):
        """Moves points that were modeled around the male body onto this one. Near
        limits which body vertices may lead. Returns points and skin weights."""
        n = self.base.count
        ids = np.arange(n) if near is None else np.where(near[:n])[0]
        p, q = self.rest[ids], self.co[ids]
        m, w = self.stretch[ids], self.weights[ids]
        out, skin = np.empty_like(points), np.empty((len(points), w.shape[1]))
        for i in range(0, len(points), 1500):
            v = points[i : i + 1500]
            d = np.sqrt(((v[:, None] - p[None]) ** 2).sum(2))
            best = np.argpartition(d, 40, axis=1)[:, :40]
            d = np.take_along_axis(d, best, 1)
            low = d.min(1, keepdims=True)
            k = np.exp(-(((d - low) / (soft * low + floor)) ** 1.5))
            k /= k.sum(1, keepdims=True)
            away = v[:, None] - p[best]
            moved = q[best] + np.einsum("ijkl,ijl->ijk", m[best], away)
            out[i : i + 1500] = (k[..., None] * moved).sum(1)
            skin[i : i + 1500] = (k[..., None] * w[best]).sum(1)
        return out, skin

    # Painting works in the space of the male body, where all landmarks are known.
    def complexion(self):
        base, flush, shade = (linear(c) for c in self.spec["skin"])
        p = self.rest
        tone = np.tile(base, (len(p), 1))

        def mix(k, color):
            tone[:] = tone + (np.asarray(k)[:, None]) * (color - tone)

        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        face = smoothstep(-0.075, -0.1, y) * (z > 1.44)
        mix(0.55 * bell(p, (0.044, -0.118, 1.54), (0.03, 0.04, 0.022)), flush)
        mix(0.5 * bell(p, (0, -0.16, 1.541), (0.022, 0.024, 0.016)), flush)
        mix(0.45 * bell(p, (0.088, -0.026, 1.556), (0.02, 0.04, 0.04)), flush)
        mix(0.22 * bell(p, (0, -0.14, 1.468), 0.024), flush)
        mix(0.22 * bell(p, (0, -0.14, 1.625), (0.05, 0.05, 0.03)), base * 1.35)
        mix(0.25 * bell(p, (0, -0.155, 1.556), (0.009, 0.03, 0.022)), base * 1.4)
        mix(0.3 * bell(p, (0.045, -0.115, 1.557), (0.02, 0.03, 0.009)), base * 1.35)
        # Sockets, the corner of the eye and the fold beside the nose.
        mix(0.62 * bell(p, (0.031, -0.13, 1.581), (0.024, 0.03, 0.013)), shade)
        mix(0.5 * bell(p, (0.017, -0.135, 1.576), (0.01, 0.02, 0.014)), shade)
        mix(0.4 * bell(p, (0.034, -0.13, 1.562), (0.02, 0.03, 0.008)), flush * 0.7 + shade * 0.3)
        mix(0.35 * bell(p, (0.021, -0.14, 1.534), (0.008, 0.02, 0.012)), shade)
        mix(0.55 * bell(p, (0.009, -0.152, 1.531), (0.007, 0.014, 0.005)), shade * 0.4)
        mix(0.3 * bell(p, (0.062, -0.09, 1.52), (0.02, 0.04, 0.03)), shade)
        mix(0.45 * smoothstep(1.47, 1.44, z) * (y < 0), shade)
        # Lips follow the mouth line, fuller in the middle.
        u = np.clip(x / 0.0295, 0, 1.2)
        up = 0.0085 * np.sqrt(np.clip(1 - u**1.7, 0, 1)) - 0.0013 * bell(p, (0, -0.15, 1.51), (0.004, 0.05, 0.02))
        down = 0.0098 * np.sqrt(np.clip(1 - u**2.2, 0, 1))
        line = 1.5022 + 0.0006 * np.cos(u * 3)
        on = smoothstep(0.0016, -0.0006, np.where(z > line, z - line - up, line - z - down)) * (u < 1.05) * (y < -0.12)
        mix(on * self.spec.get("lips", 0.75), flush * 0.75)
        mix(0.8 * np.exp(-(((z - line) / 0.0011) ** 2)) * (u < 1.03) * (y < -0.118), shade * 0.35)
        rough = np.full(len(p), self.spec["rough"])
        rough -= 0.14 * on + 0.1 * bell(p, (0, -0.16, 1.542), 0.02) + 0.05 * face
        if beard := self.spec.get("stubble"):
            k = smoothstep(1.522, 1.505, z - 0.35 * np.clip(x - 0.03, 0, 1)) * smoothstep(1.43, 1.455, z) * (y < -0.03)
            k = np.maximum(k, bell(p, (0.012, -0.15, 1.517), (0.022, 0.03, 0.011)))
            mix(beard[1] * k * (1 - on), linear(beard[0]))
        # Brows are painted below their hairs.
        line = np.array([(0.011, 1.594), (0.022, 1.5975), (0.034, 1.5995), (0.046, 1.5965), (0.053, 1.591)])
        d = np.abs(z - np.interp(x, line[:, 0], line[:, 1])) / 0.0042
        k = smoothstep(1.0, 0.2, d) * smoothstep(0.007, 0.013, x) * smoothstep(0.057, 0.048, x) * (y < -0.09)
        mix(0.6 * k, linear(self.spec["hair"]) * 0.55)
        # Skin under the hair, which also stands for cropped hair below a helmet.
        under = linear(self.spec["hair"]) * 0.4
        scalp = smoothstep(-0.003, 0.012, hairline(p)) * (np.abs(p[:, 0]) < 0.0795)
        if self.spec.get("bald"):
            scalp *= smoothstep(1.632, 1.612, z)
        crest = self.spec.get("crest")
        if crest:
            scalp *= 0.3 + 0.7 * smoothstep(crest + 0.004, crest - 0.004, x)
        mix(0.95 * scalp, under)
        rough += 0.15 * scalp
        if self.spec.get("freckles"):
            rng = np.random.default_rng(2)
            for _ in range(60):
                a = np.array([rng.normal(0, 0.03), -0.13, rng.normal(1.556, 0.008)])
                t = np.linalg.norm((p - a) * (1, 0.15, 1), axis=1)
                mix(self.spec["freckles"] * smoothstep(0.0016, 0.0006, t) * (y < -0.09), shade)
        # Lash line along the opening of the eye.
        c = joints()["eye_l"]
        for s in (1, -1):
            d = np.linalg.norm(p - c * (s, 1, 1), axis=1)
            rim = smoothstep(0.0162, 0.0146, d) * (y < -0.12)
            mix(0.92 * rim * (z > c[2] - 0.0005), shade * 0.12)
            mix(0.5 * rim * (z <= c[2] - 0.0005), flush * 0.45)
        for spot in self.spec.get("marks", ()):
            at, reach, color, k = spot
            t = np.linalg.norm((p - np.array(at)) / np.array(reach), axis=1)
            mix(k * smoothstep(1.0, 0.75, t), linear(color))
        return np.clip(tone, 0.002, 1), rough

    def lids(self):
        """Weights of the upper lids, which close by turning around the eye."""
        p, out = self.rest[: self.base.count], np.zeros((self.base.count, 2))
        for i, s in enumerate((1, -1)):
            c = joints()["eye_l"] * (s, 1, 1)
            v = p - c
            d = np.linalg.norm(v, axis=1)
            lift = np.degrees(np.arctan2(v[:, 2], -v[:, 1]))
            k = smoothstep(0.0195, 0.0158, d) * smoothstep(48, 30, lift) * (lift > 3) * (v[:, 1] < 0)
            out[:, i] = k * smoothstep(0.0165, 0.012, np.abs(v[:, 0]))
        return out


def head_part(rest):
    """Which vertices belong to the head model: everything down to the collar."""
    x, y, z = rest.T
    return np.sqrt((x / 0.115) ** 2 + (np.clip(1.4 - z, 0, 9) / 0.095) ** 2) < 1


def tusks(person):
    """Curved teeth that grow from the lower jaw, in the space of the male head."""
    spec = person.spec.get("tusks")
    if not spec:
        return None
    path, thick = np.array(spec[0], dtype=float), spec[1]
    n, sides = 9, 8
    t = np.linspace(0, 1, n)
    k = np.linspace(0, 1, len(path))
    # A smooth curve through the given points.
    fit = [np.polyfit(k, path[:, i], min(3, len(path) - 1)) for i in range(3)]
    line = np.stack([np.polyval(f, t) for f in fit], axis=1)
    go = unit(np.gradient(line, axis=0))
    side = unit(np.cross(go, [0, 1, 0.2]))
    up = np.cross(side, go)
    r = thick * (1 - t**1.6 * 0.93) * (1 + 0.12 * np.sin(t * 26) * (t < 0.6))
    co, polys = [], []
    for s in (1, -1):
        b = len(co) * 0 + sum(len(c) for c in co)
        ring = [(line + (side * math.cos(a) + up * math.sin(a)) * r[:, None]) * (s, 1, 1) for a in np.arange(sides) * 2 * math.pi / sides]
        co.append(np.stack(ring, axis=1).reshape(-1, 3))
        for i in range(n - 1):
            for j in range(sides):
                q = (b + i * sides + j, b + i * sides + (j + 1) % sides, b + (i + 1) * sides + (j + 1) % sides, b + (i + 1) * sides + j)
                polys.append(q[::-1] if s < 0 else q)
    moved, weights = person.follow(np.concatenate(co), head_part(person.rest) & (person.rest[:, 2] > 1.44))
    tone = linear("d9c7a0") * (0.62 + 0.45 * np.repeat(t, sides))[:, None]
    tone = np.concatenate([tone, tone])
    return moved, polys, weights, tone


def join(objs):
    paint.select(objs)
    bpy.ops.object.join()
    return objs[0]


def cut(quads, keep):
    """Drops the quads with a vertex outside and renumbers the rest."""
    k = keep[quads].all(1)
    used = np.unique(quads[k])
    number = np.full(len(keep), -1)
    number[used] = np.arange(len(used))
    return number[quads[k]], used, np.where(k)[0]


def divided(obj, levels=1):
    mod = obj.modifiers.new("Divide", "SUBSURF")
    mod.levels = mod.render_levels = levels
    paint.select([obj])
    bpy.ops.object.modifier_apply(modifier="Divide")
    return obj


def dense_head(person):
    """The painted head in high detail."""
    keep = head_part(person.rest)
    quads, used, _ = cut(person.base.fine, keep)
    obj = build(person.who + ".head.high", person.co[used], quads)
    tone, rough = person.complexion()
    attribute(obj.data, "tone", tone[used])
    n = len(used)
    attribute(obj.data, "kind", np.c_[rough[used], np.zeros(n), np.zeros(n)])
    attribute(obj.data, "feel", np.c_[np.full(n, 0.12), np.full(n, 0.35), np.full(n, 0.35)])
    divided(obj)
    if teeth := tusks(person):
        co, polys, _, tone = teeth
        more = divided(build("Tusks", co, polys))
        k = len(more.data.vertices)
        full = np.tile(linear("cdb88e"), (k, 1))
        full[: len(tone)] = tone
        attribute(more.data, "tone", full)
        attribute(more.data, "kind", np.tile([0.4, 0, 0], (k, 1)))
        attribute(more.data, "feel", np.tile([0.4, 0.5, 0.6], (k, 1)))
        obj = join([obj, more])
    paint.paint(obj, painted("Skin", grain=0.35, stroke=9, deep=0.05, dark=(0.42, 0.3, 0.32)))
    return obj


def eyeball(person, side):
    """A ball with a painted iris. The iris color comes from the person."""
    r = person.ball
    rows, cols = 8, 14
    co, polys = [], []
    for i in range(rows + 1):
        a = math.radians(100) * (i / rows) ** 1.15
        bulge = 1 + 0.05 * math.exp(-((a / 0.42) ** 4))
        for j in range(cols):
            t = 2 * math.pi * j / cols
            co.append((math.sin(a) * math.cos(t) * r * bulge, -math.cos(a) * r * bulge, math.sin(a) * math.sin(t) * r * bulge))
    for i in range(rows):
        for j in range(cols):
            k = (j + 1) % cols
            polys.append((i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j)[::-1])
    obj = build(f"{person.who}.eye.{side}", np.array(co), polys)
    obj.location = person.at["eye_" + side]
    return obj


def eye_picture(color, size=128, slit=1.0):
    """The front of an eye seen straight on, as an RGBA array."""
    y, x = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    rng = np.random.default_rng(4)
    white = np.array([0.66, 0.6, 0.54]) * (1 - 0.35 * smoothstep(0.55, 1, r))[..., None]
    white = white * (1 - 0.12 * smoothstep(0.5, 1, r)[..., None] * np.array([0, 1, 1]))
    rays = sum(np.sin(a * k + rng.uniform(0, 6)) * rng.uniform(0.3, 1) for k in (7, 13, 19, 29, 37)) / 3
    base = linear(color)
    iris = base * (0.75 + 0.35 * rays)[..., None]
    # Light collects at the bottom of the iris, and the lid shades its top.
    iris = iris * (0.6 + 1.3 * smoothstep(-0.35, 0.4, -y))[..., None] + base * 0.5 * smoothstep(0.24, 0.16, np.abs(r - 0.24))[..., None]
    ring = 0.46
    iris = iris * (1 - 0.85 * smoothstep(ring * 0.72, ring, r))[..., None]
    out = white + (iris - white) * smoothstep(ring + 0.03, ring - 0.02, r)[..., None]
    pupil = smoothstep(0.205, 0.165, np.hypot(x / slit, y))
    out = out * (1 - pupil)[..., None] + 0.004 * pupil[..., None]
    out = out * (0.35 + 0.65 * smoothstep(0.75, 0.05, y))[..., None]
    glint = smoothstep(0.1, 0.06, np.hypot(x + 0.16, y - 0.18)) + 0.35 * smoothstep(0.06, 0.03, np.hypot(x - 0.17, y + 0.2))
    out = out + (1.0 - out) * np.clip(glint, 0, 1)[..., None]
    return np.clip(out, 0, 1)


def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def image(name, pixels, color=True):
    """A packed image from rows that run from bottom to top."""
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=pixels.shape[2] == 4)
    img.colorspace_settings.name = "sRGB" if color else "Non-Color"
    full = np.ones((h, w, 4), dtype=np.float32)
    full[..., : pixels.shape[2]] = pixels
    if color:
        full[..., :3] = to_srgb(full[..., :3])
    img.pixels.foreach_set(full.ravel())
    img.update()
    img.pack()
    return img


def eye_material(color, slit=1.0):
    name = f"Eye.{color}.{slit}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    wire(mat, {"color": image(name, eye_picture(color, slit=slit))})
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.12
    return mat


def eyes_of(person):
    out = []
    color, slit = person.spec["eye"]
    for s in SIDES:
        o = eyeball(person, s)
        co = coords(o.data)
        r = person.ball * 1.0
        uv = o.data.uv_layers.new(name="UVMap")
        loops = np.array([l.vertex_index for l in o.data.loops])
        uv.data.foreach_set("uv", np.clip(np.c_[co[loops, 0], co[loops, 2]] / r * 0.5 + 0.5, 0.0, 1).astype(np.float32).ravel())
        paint.paint(o, eye_material(color, slit))
        out.append(o)
    return out
