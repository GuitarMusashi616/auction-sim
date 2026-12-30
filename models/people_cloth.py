"""Tools for making clothes around the male body. Every garment is modeled once and
then fitted to each person by Person.follow.

A Piece keeps a dense mesh for the paint and a light mesh for the game, which share
their shape. Light vertices always lie on the dense surface."""

from people_body import *

NOISE = np.random.default_rng(8).random((64, 64, 64))


def noise(p, scale, seed=0):
    """Smooth noise from 0 to 1 for rows of points."""
    q = np.asarray(p) * scale + 17.3 * (seed + 1)
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                w = (f[:, 0] if x else 1 - f[:, 0]) * (f[:, 1] if y else 1 - f[:, 1]) * (f[:, 2] if z else 1 - f[:, 2])
                out = out + w * NOISE[(i[:, 0] + x) % 64, (i[:, 1] + y) % 64, (i[:, 2] + z) % 64]
    return out


def ridged(p, scale, seed=0):
    return 1 - np.abs(2 * noise(p, scale, seed) - 1)


class Piece:
    """Dense and light meshes with paint. Tone, kind and feel belong to the dense one."""

    def __init__(self, name, co, quads, light, light_quads, light_uv=None):
        self.name = name
        self.co, self.quads = np.asarray(co, dtype=float), np.asarray(quads)
        # Light vertices are indices into the dense ones.
        self.light, self.light_quads, self.light_uv = np.asarray(light), np.asarray(light_quads), light_uv
        n = len(self.co)
        self.tone = np.full((n, 3), 0.5)
        self.kind = np.tile([0.8, 0.0, 0.0], (n, 1))
        self.feel = np.tile([0.4, 0.4, 0.6], (n, 1))
        self.line = np.tile([1.0, 0.0, 0.0], (n, 1))
        self.stud = np.zeros((n, 3))
        self.cell = np.zeros((n, 3))
        # Near names the bones whose skin the piece follows. Stiff gives the bones
        # that carry it as one solid part.
        self.near, self.stiff, self.soft = None, None, 0.35
        self.rank, self.tag, self.budget = 0, "", None
        # How far the dense surface may lie from the light one.
        self.miss = 0.014
        # Hanging cloth shares both legs, or its middle would cross over itself.
        self.hangs = False

    def look(self, color, rough=0.8, metal=0.0, dye=0.0, edge=0.4, grain=0.4, stroke=0.6, on=None):
        """Paints a material, on the whole piece or where a mask from 0 to 1 says."""
        k = np.ones(len(self.co)) if on is None else np.clip(np.asarray(on, dtype=float), 0, 1)
        color = linear(color) if isinstance(color, str) else np.asarray(color)
        for field, value in ((self.tone, color), (self.kind, (rough, metal, dye)), (self.feel, (edge, grain, stroke))):
            field[:] = field + k[:, None] * (np.asarray(value) - field)
        return self

    def seam(self, d, s, stitch=1.0, rivet=0.0):
        """A seam or border. D is the distance to it and S the way along it in meters.
        Stitches and rivets run beside it."""
        d = np.asarray(d, dtype=float)
        if (d < 0).any() and hasattr(self, "source"):
            # Vertices next to a seam in the middle of the cloth move onto it.
            self.co, d = Tailor.trim(self, self.co, d, self.quads, 0.02)
        d = np.abs(d)
        k = np.abs(d) < np.abs(self.line[:, 0])
        self.line[k] = np.c_[d, np.broadcast_to(s, d.shape), np.broadcast_to(stitch, d.shape)][k]
        self.stud[k, 0] = np.broadcast_to(rivet, d.shape)[k]
        return self

    def mail(self, s, t, on=1.0):
        self.cell[:, 0], self.cell[:, 1] = s, t
        self.stud[:, 1] = on
        return self

    def woven(self, on=1.0):
        a = np.arctan2(self.co[:, 0], self.co[:, 1]) * 0.15
        self.cell[:, 0], self.cell[:, 1] = a, self.co[:, 2]
        self.stud[:, 2] = on
        return self

    def solid(self, name, dense=True, thick=0.005):
        """A Blender mesh of the dense or the light version with a rim at its borders."""
        if dense:
            obj = build(name, self.co, self.quads)
            for label in ("tone", "kind", "feel", "line", "stud", "cell"):
                attribute(obj.data, label, getattr(self, label))
        else:
            obj = build(name, self.co[self.light], self.light_quads)
            uv = self.light_uv if self.light_uv is not None else getattr(self, "grid_uv", None)
            layer = obj.data.uv_layers.new(name="UVMap")
            flat = []
            for q, c in zip(self.light_quads, uv):
                seen = set()
                for i, v in enumerate(q):
                    if v not in seen:
                        seen.add(v)
                        flat.append(c[i])
            layer.data.foreach_set("uv", np.array(flat, dtype=np.float32).ravel())
        if thick:
            m = obj.modifiers.new("Rim", "SOLIDIFY")
            m.thickness, m.offset, m.use_rim, m.use_rim_only = thick, -1, True, True
            paint.select([obj])
            bpy.ops.object.modifier_apply(modifier="Rim")
        if not dense and self.budget:
            m = obj.modifiers.new("Less", "DECIMATE")
            m.ratio = self.budget
            m.use_collapse_triangulate = True
            paint.select([obj])
            bpy.ops.object.modifier_apply(modifier="Less")
        return obj

    def folds(self, triangles):
        """Makes the light mesh of a grid from the dense one, which keeps its folds."""
        self.light, self.light_quads, self.grid_uv = np.arange(len(self.co)), self.quads, self.full_uv
        self.budget, self.miss = triangles / (2 * len(self.quads)), 0.03
        return self

    def shade(self, k):
        self.tone *= np.asarray(k)[:, None]
        return self

    def rise(self, amount):
        """Moves the surface along its normals."""
        self.co = self.co + normals(self.co, self.quads) * np.asarray(amount).reshape(-1, 1)
        return self


class Tailor:
    def __init__(self, base):
        self.base = base
        self.body = base.shape["male"]
        self.normal = normals(self.body, base.fine)
        self.weights = base.refine(base.weights)
        self.neighbors = self.pairs(base.fine)
        self.tree = BVHTree.FromPolygons(self.body.tolist(), [tuple(dict.fromkeys(q)) for q in base.fine.tolist()])

    @staticmethod
    def pairs(quads):
        e = np.concatenate([quads[:, [i, (i + 1) % 4]] for i in range(4)])
        e = np.sort(e, axis=1)
        return np.unique(e[e[:, 0] != e[:, 1]], axis=0)

    @staticmethod
    def relax(co, pairs, times, amount=0.5, hold=None):
        a, b = pairs.T
        n = np.zeros(len(co))
        np.add.at(n, a, 1)
        np.add.at(n, b, 1)
        n = np.maximum(n, 1)[:, None]
        for _ in range(times):
            total = np.zeros_like(co)
            np.add.at(total, a, co[b])
            np.add.at(total, b, co[a])
            step = (total / n - co) * amount
            co = co + (step if hold is None else step * (1 - hold[:, None]))
        return co

    def part(self, *stems):
        """How much each body vertex belongs to some bones."""
        ids = [i for b, i in INDEX.items() if any(b == s or b.rpartition("_")[0] == s or (s == "fingers" and b.split("_")[0] in (*FINGERS, "thumb")) for s in stems)]
        return self.weights[:, ids].sum(1)

    def shell(self, name, edge, offset, smooth=10):
        """Cloth cut from the skin where edge is positive. Edge is in meters, so that
        its border can be moved exactly onto zero. Offset is the gap to the skin."""
        base = self.base
        edge = np.asarray(edge, dtype=float)
        co = self.body + self.normal * 0
        co = self.relax(co, self.neighbors, smooth)
        # Smoothing shrinks limbs, so keep the cloth outside of the skin.
        away = ((co - self.body) * self.normal).sum(1)
        co = co + self.normal * np.maximum(0, -away)[:, None] * 0.9
        co = co + normals(co, base.fine) * np.asarray(offset).reshape(-1, 1)
        # Slide vertices next to the border onto it.
        co, edge = self.trim(co, edge, base.fine)
        inside = edge >= -1e-9
        whole = inside[base.fine].all(1)
        # A quad with one corner outside keeps the triangle of the other three.
        three = (inside[base.fine].sum(1) == 3) & (np.where(inside, edge, 0)[base.fine].max(1) > 0)
        corner = np.argmin(inside[base.fine[three]], axis=1)
        order = np.stack([(corner + i) % 4 for i in (1, 2, 3, 3)], axis=1)
        rows = np.arange(len(corner))[:, None]
        quads = np.concatenate([base.fine[whole], base.fine[three][rows, order]])
        uv = np.concatenate([base.fine_uv[whole], base.fine_uv[three][rows, order]])
        used = np.unique(quads)
        number = np.full(len(co), -1)
        number[used] = np.arange(len(used))
        quads = number[quads]
        piece = Piece(name, co[used], quads, np.arange(len(used)), quads, uv)
        piece.budget = 0.09
        piece.source = used
        piece.edge, piece.rest = edge[used], self.body[used]
        return piece

    def trim(self, co, edge, quads, within=None):
        pairs = Tailor.pairs(quads)
        a, b = pairs.T
        cross = (edge[a] > 0) != (edge[b] > 0)
        if within:
            cross &= np.maximum(np.abs(edge[a]), np.abs(edge[b])) < within
        a, b = a[cross], b[cross]
        out = np.where(edge[a] > 0, b, a)
        inn = np.where(edge[a] > 0, a, b)
        t = edge[inn] / np.maximum(edge[inn] - edge[out], 1e-9)
        place = co[inn] + (co[out] - co[inn]) * t[:, None]
        total, n = np.zeros_like(co), np.zeros(len(co))
        # The nearer vertex of each cut edge moves.
        near_out = t > 0.5
        for who, on in ((out, near_out), (inn, ~near_out)):
            np.add.at(total, who[on], place[on])
            np.add.at(n, who[on], 1)
        k = n > 0
        co = co.copy()
        co[k] = total[k] / n[k, None]
        edge = edge.copy()
        edge[k] = 0
        return co, edge

    def swell(self, piece, amount, low, high, slope=0.12):
        """Bulges a shell into a barrel, so that armor does not copy the muscles."""
        co = piece.co
        k = (np.abs(co[:, 0]) < 0.24) & (co[:, 2] > low) & (co[:, 2] < high)
        rows = np.linspace(low, high, 40)
        angles = np.linspace(-np.pi, np.pi, 73)
        table = np.zeros((40, 73))
        p = co[k]
        for i, z in enumerate(rows):
            q = p[np.abs(p[:, 2] - z) < 0.012]
            if len(q) > 8:
                d = np.stack([np.sin(angles), -np.cos(angles)], axis=1)
                far = (q[:, :2] @ d.T).max(0)
                c = np.cos(angles[:, None] - angles[None])
                table[i] = np.where(c > 0.2, far / np.maximum(c, 0.2), 9).min(1)
        # Nothing hollows below the widest place faster than the slope allows.
        step = rows[1] - rows[0]
        for i in range(38, -1, -1):
            table[i] = np.maximum(table[i], table[i + 1] - step * slope * 4)
        for _ in range(4):
            table[1:-1] = table[1:-1] * 0.5 + (table[:-2] + table[2:]) * 0.25
        a = (np.arctan2(co[:, 0], -co[:, 1]) + np.pi) / (2 * np.pi) * 72
        r = np.clip((co[:, 2] - low) / step, 0, 38.999)
        i, j = r.astype(int), np.clip(a.astype(int), 0, 71)
        f, g = r - i, a - j
        want = (table[i, j] * (1 - g) + table[i, j + 1] * g) * (1 - f) + (table[i + 1, j] * (1 - g) + table[i + 1, j + 1] * g) * f
        own = np.linalg.norm(co[:, :2], axis=1)
        grow = np.where(k, np.maximum(want / np.maximum(own, 1e-6) - 1, 0), 0) * amount
        fade = smoothstep(low - 0.001, low + 0.03, co[:, 2]) * smoothstep(high, high - 0.07, co[:, 2]) * smoothstep(0.23, 0.17, np.abs(co[:, 0]))
        co[:, :2] *= (1 + np.minimum(grow, 0.5) * fade)[:, None]
        piece.co = self.relax(co, self.pairs(piece.quads), 6, 0.5, (piece.edge < 1e-6) * 1.0)
        return piece

    def drape(self, piece, pin, frames=40, extra=0.06, gravity=1.0, stiff=8.0, bend=0.25, others=(), gap=0.004, quality=8, settle=2):
        """Lets the dense mesh hang and wrinkle as cloth over the body. Pin holds
        vertices in place, extra is how much more cloth there is than needed."""
        scene = bpy.context.scene
        scene.gravity = (0, 0, -9.81 * gravity)
        blocks = []
        hull = [(self.body, self.base.fine), *[(o.co, o.quads) for o in others]]
        for i, (co, quads) in enumerate(hull):
            b = build(f"Block{i}", co, quads)
            m = b.modifiers.new("Collision", "COLLISION")
            b.collision.thickness_outer = gap
            b.collision.cloth_friction = 12
            blocks.append(b)
        obj = build("Drape", piece.co, piece.quads)
        group = obj.vertex_groups.new(name="Pin")
        pin = np.clip(np.asarray(pin, dtype=float), 0, 1)
        for level in np.unique(np.round(pin, 1)):
            if level > 0:
                group.add(np.where(np.round(pin, 1) == level)[0].tolist(), float(level), "REPLACE")
        m = obj.modifiers.new("Cloth", "CLOTH")
        s = m.settings
        s.quality = quality
        s.mass = 0.25
        s.tension_stiffness = s.compression_stiffness = stiff
        s.shear_stiffness = stiff * 0.5
        s.bending_stiffness = bend
        s.tension_damping = s.compression_damping = 12
        s.air_damping = 2
        s.vertex_group_mass = "Pin"
        s.pin_stiffness = 1
        s.shrink_min = -extra
        m.collision_settings.distance_min = gap
        m.collision_settings.collision_quality = 3
        m.collision_settings.use_self_collision = False
        m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
        for f in range(1, frames + 1):
            scene.frame_set(f)
        done = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        co = coords(done)
        for o in [obj, *blocks]:
            bpy.data.objects.remove(o)
        scene.frame_set(0)
        co = self.relax(co, self.pairs(piece.quads), settle, 0.4)
        piece.co = self.clear(co, 0.003)
        return piece

    def clear(self, co, gap, trees=None):
        """Pushes points out of the body."""
        out = co.copy()
        for i, p in enumerate(co):
            near, n, _, far = self.tree.find_nearest(Vector(p), 0.06)
            if near is None:
                continue
            side = (Vector(p) - near).dot(n)
            if side < gap:
                out[i] = p + np.array(n) * (gap - side)
        return out

    # Grids: tubes, straps and plates, given by a function of two numbers.
    def grid(self, name, surface, dense, light, closed=(False, False), free=False):
        """Surface maps rows of (u, v) from 0 to 1 to points. The light grid takes
        every few lines of the dense one."""
        nu, nv = dense
        lu, lv = light
        su, sv = max(1, round(nu / lu)), max(1, round(nv / lv))
        nu, nv = su * lu, sv * lv
        cu, cv = nu + (not closed[0]), nv + (not closed[1])
        u, v = np.meshgrid(np.arange(cu) / nu, np.arange(cv) / nv, indexing="ij")
        co = surface(u.ravel(), v.ravel())

        def cells(mu, mv, wu, wv):
            i, j = np.meshgrid(np.arange(mu), np.arange(mv), indexing="ij")
            i, j = i.ravel(), j.ravel()
            a, b = (i + 1) % wu, (j + 1) % wv
            return np.stack([i * wv + j, a * wv + j, a * wv + b, i * wv + b], axis=1)

        quads = cells(nu, nv, cu, cv)
        wu, wv = lu + (not closed[0]), lv + (not closed[1])
        i, j = np.meshgrid(np.arange(wu) * su, np.arange(wv) * sv, indexing="ij")
        ids = (i * cv + j).ravel()
        lq = cells(lu, lv, wu, wv)
        i, j = np.meshgrid(np.arange(lu), np.arange(lv), indexing="ij")
        i, j = i.ravel(), j.ravel()
        uv = np.stack([np.c_[i, j], np.c_[i + 1, j], np.c_[i + 1, j + 1], np.c_[i, j + 1]], axis=1) / (lu, lv)
        piece = Piece(name, co, quads, ids, lq, None)
        piece.u, piece.v = u.ravel(), v.ravel()
        lattice = co.reshape(cu, cv, 3)
        across = np.linalg.norm(np.diff(lattice, axis=0), axis=2).sum(0).mean()
        down = np.linalg.norm(np.diff(lattice, axis=1), axis=2).sum(1).mean()
        piece.grid_uv = uv * (across, down)
        i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
        i, j = i.ravel(), j.ravel()
        full = np.stack([np.c_[i, j], np.c_[i + 1, j], np.c_[i + 1, j + 1], np.c_[i, j + 1]], axis=1) / (nu, nv)
        piece.full_uv = full * (across, down)
        self.outward(piece, free)
        return piece

    def outward(self, piece, free=False):
        """Turns faces so that they look away from the body, or for things that lie
        free, away from their own middle."""
        n = normals(piece.co, piece.quads)
        if free:
            if ((piece.co - piece.co.mean(0)) * n).sum() < 0:
                piece.quads, piece.light_quads = piece.quads[:, ::-1], piece.light_quads[:, ::-1]
                piece.grid_uv, piece.full_uv = piece.grid_uv[:, ::-1], piece.full_uv[:, ::-1]
            return piece
        step = max(1, len(n) // 400)
        vote = 0
        for p, d in zip(piece.co[::step], n[::step]):
            near, _, _, _ = self.tree.find_nearest(Vector(p))
            vote += np.sign(np.dot(p - np.array(near), d))
        if vote < 0:
            piece.quads = piece.quads[:, ::-1]
            piece.light_quads = piece.light_quads[:, ::-1]
            if getattr(piece, "grid_uv", None) is not None:
                piece.grid_uv, piece.full_uv = piece.grid_uv[:, ::-1], piece.full_uv[:, ::-1]
        return piece

    def girth(self, axis, center, side, ids, angles, reach=0.012):
        """The outline of the body around an axis: how far it extends in each
        direction, as if a tape were pulled around it."""
        center, axis, side = np.array(center), unit(axis), unit(side)
        front = np.cross(axis, side)
        p = self.body[ids] - center
        p = p[np.abs(p @ axis) < reach]
        x, y = p @ side, p @ front
        d = np.stack([np.cos(angles), np.sin(angles)], axis=1)
        support = (x[None] * d[:, :1] + y[None] * d[:, 1:]).max(1) if len(x) else np.zeros(len(angles))
        # From the support function back to a radius.
        r = np.empty(len(angles))
        for i, a in enumerate(angles):
            c = np.cos(angles - a)
            k = c > 0.05
            r[i] = (support[k] / c[k]).min()
        return r

    def tube(self, name, line, stems, gap, dense, light, side=(1, 0, 0), start=0.0, wave=None, reach=0.012, close=True, span=(0, 1), below=9, hold=None):
        """A sleeve around a line of centers. Gap(angle, along) is added to the girth
        of the body parts named by stems. Along runs from 0 to 1."""
        line = np.array(line, dtype=float)
        ids = np.where(self.part(*stems) > 0.4)[0]
        if len({s for s in SIDES if any(x.endswith("_" + s) for x in stems)}) == 0 and np.abs(line[:, 0]).min() > 0.02:
            ids = ids[np.sign(self.body[ids, 0]) == np.sign(line[0, 0])]
        ids = ids[self.body[ids, 2] < below]
        length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        rows = 48
        t = np.linspace(0, 1, rows)
        mid = np.stack([np.interp(t * length[-1], length, line[:, i]) for i in range(3)], axis=1)
        go = unit(np.gradient(mid, axis=0))
        angles = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        radius = np.empty((rows, 72))
        sides = np.empty((rows, 3))
        for i in range(rows):
            sides[i] = unit(np.array(side) - go[i] * np.dot(side, go[i]))
            radius[i] = self.girth(go[i], mid[i], sides[i], ids, angles, reach)
        if hold:
            # Beyond this point the outline keeps its size.
            last = int(hold * rows)
            radius[last:] = radius[last]
        radius = np.maximum(radius, 0.004)
        for _ in range(3):
            radius[1:-1] = radius[1:-1] * 0.5 + (radius[:-2] + radius[2:]) * 0.25

        def surface(u, v):
            a = 2 * np.pi * (start + span[0] + (span[1] - span[0]) * u)
            k = np.clip(v * (rows - 1), 0, rows - 1 - 1e-9)
            i = k.astype(int)
            f = (k - i)[:, None]
            j = (a / (2 * np.pi) * 72) % 72
            j0 = j.astype(int) % 72
            j1, g = (j0 + 1) % 72, (j - np.floor(j))
            r = lambda row: radius[row, j0] * (1 - g) + radius[row, j1] * g
            rad = r(i) * (1 - f[:, 0]) + r(i + 1) * f[:, 0]
            c = mid[i] * (1 - f) + mid[i + 1] * f
            s = unit(sides[i] * (1 - f) + sides[i + 1] * f)
            d = unit(go[i] * (1 - f) + go[i + 1] * f)
            w = np.cross(d, s)
            rad = rad + gap(a % (2 * np.pi), v)
            p = c + (s * np.cos(a)[:, None] + w * np.sin(a)[:, None]) * rad[:, None]
            return p if wave is None else wave(p, a % (2 * np.pi), v)

        return self.grid(name, surface, dense, light, (close, False))

    def ground(self, p, lift=0.0):
        """Points laid onto the skin, or onto another surface, with a gap."""
        out = np.empty_like(p)
        for i, q in enumerate(p):
            near, n, _, _ = self.tree.find_nearest(Vector(q))
            out[i] = np.array(near) + np.array(n) * lift
        return out
