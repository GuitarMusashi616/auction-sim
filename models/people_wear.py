"""The clothes: plain, leather, mail, plate and cloth for the heroes, and what the
townsfolk wear over plain clothes. Everything is modeled around the male body."""

from people_cloth import *

AT = joints()
LINEN, WOOL, HIDE, DARK = "b3a084", "5a4a3a", "5b3d26", "3a281b"
STEEL, IRON, BRASS = "a4a6a6", "5d5e60", "a87c3f"


class Wardrobe(Tailor):
    def __init__(self, base):
        super().__init__(base)
        p = self.body
        self.x, self.y, self.z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        q = np.c_[self.x, self.y, self.z]
        self.arm = self.part("upperarm", "lowerarm", "hand", "fingers") > 0.5
        shoulder, elbow, wrist = AT["upperarm_l"], AT["lowerarm_l"], AT["hand_l"]
        self.up = unit(elbow - shoulder)
        self.low = unit(wrist - elbow)
        upper, lower = (q - shoulder) @ self.up, (q - elbow) @ self.low
        # The way down the arm from the shoulder in meters. The elbow is at 0.262.
        self.reach = np.where(lower > 0, 0.262 + lower, np.minimum(upper, 0.262))
        # Rises from 0 at the neckline outward.
        deep = np.where(self.y < 0, 1.2, 0.8)
        self.collar = np.sqrt((self.x / 1.0) ** 2 + (self.y / deep) ** 2 + (np.clip(self.z - 1.4, -9, 0) * 0.45) ** 2) - 0.07
        self.collar = np.where(self.part("Head") > 0.25, -0.05, self.collar)
        self.round = np.arctan2(p[:, 0], -p[:, 1]) * 0.15
        self.throat = p[:, 0] + np.sign(p[:, 0]) * (p[:, 2] - 1.35)
        around = self.angle(p)
        self.wrap = np.where(self.arm, around * 0.05, self.round)

    def angle(self, p):
        """The angle around the nearer arm."""
        q = np.c_[np.abs(p[:, 0]), p[:, 1], p[:, 2]]
        side = unit(np.cross(self.up, (0, 1, 0)))
        front = np.cross(self.up, side)
        v = q - AT["lowerarm_l"]
        return np.arctan2(v @ side, v @ front)

    def torso(self, low, sleeve, neck=0.0, vee=0.0):
        """The border of a top: hem height, sleeve length and neckline."""
        body = np.minimum(self.z - low, self.collar - neck)
        body = np.where(self.z > 1.47, -0.05, body)
        if vee:
            cutout = np.where(self.y < -0.02, (self.x * 2.2 + (1.385 - vee) - self.z) * 0.4, 1)
            body = np.minimum(body, cutout)
        return np.where(self.arm, np.minimum(sleeve - self.reach, body + 9 * (self.reach > 0.1)), np.where(self.z < 1.0, np.where(self.x > 0.27, -0.05, body), body))

    def hem(self, piece, stitch=1.0, rivet=0.0):
        src = piece.source
        s = np.where((self.collar[src] < 0.05) & (self.z[src] > 1.3), self.throat[src], self.wrap[src])
        return piece.seam(piece.edge, s, stitch, rivet)

    def sleeves(self, reach, offset, color, drape=0.08, start=None):
        """Only the arms of an undershirt, for armor that hides the rest."""
        edge = np.where(self.arm, reach - self.reach, np.where((self.x > 0.11) & (self.z > 1.24), np.minimum(self.x - 0.112, self.z - 1.24), -1))
        if start:
            edge = np.where(self.arm, np.minimum(reach - self.reach, self.reach - start), -1)
        piece = self.shell("under", edge, offset, 14)
        reach_ = self.reach[piece.source]
        self.drape(piece, np.maximum(smoothstep(0.016, 0, piece.edge), smoothstep(0.03, 0.0, reach_)), 24, drape, 0.6, bend=0.2)
        piece.look(color, 0.9, 0, 0, 0.25, 0.3, 0.6)
        self.hem(piece).woven(0.6)
        piece.tag = "sleeve"
        return piece

    # Common garments.
    def top(self, name, low, sleeve, neck, offset, color, vee=0.0, drape=0.08, rough=0.88, dye=1.0, over=(), hold=None, bend=0.2, gravity=0.7, frames=26):
        piece = self.shell(name, self.torso(low, sleeve, neck, vee), offset, 14)
        if drape:
            rest = piece.rest
            pin = smoothstep(0.016, 0.0, piece.edge) * (rest[:, 2] > low + 0.05)
            if hold is not None:
                pin = np.maximum(pin, hold(rest, piece))
            self.drape(piece, pin, frames, drape, gravity, bend=bend, others=over)
        piece.look(color, rough, 0, dye, 0.25, 0.3, 0.6)
        self.hem(piece).woven(0.6)
        return piece

    def trousers(self, color, low=0.16, top=1.0, dye=0.0, tight=False):
        edge = np.where(self.arm | (self.x > 0.27) & (self.z > 0.6), -1, np.minimum(top - self.z, self.z - low))
        piece = self.shell("trousers", edge, 0.007 if tight else 0.012, 16)
        self.drape(piece, smoothstep(0.02, 0, piece.edge), 24, 0.05 if tight else 0.09, 0.8)
        piece.look(color, 0.9, 0, dye, 0.25, 0.35, 0.7).woven(0.6)
        # Side seams.
        rest = piece.rest
        leg = np.interp(rest[:, 2], [0.085, 0.478, 0.885], [0.173, 0.13, 0.088])
        out = np.arctan2(rest[:, 1] - 0.01, np.abs(rest[:, 0]) - leg)
        piece.seam(np.where(np.abs(out) < 1, out * 0.06, 1), rest[:, 2], 1.0)
        piece.shade(1 - 0.35 * smoothstep(0.75, 0.2, rest[:, 2]))
        return piece

    def boots(self, height, color, cuff=0.0, dye=0.0, wraps=False):
        edge = np.where((self.x < 0.27) | (self.z < 0.4), height - self.z, -1)
        # The toes go into a cap of their own.
        edge = np.minimum(edge, np.maximum(self.y + 0.045, self.z - 0.11))
        lift = 0.013 + 0.006 * smoothstep(0.03, 0.02, self.z)
        piece = self.shell("boots", edge, lift, 34)
        rest, co = piece.rest, piece.co
        co[:] = self.relax(co, self.pairs(piece.quads), 6, 0.5, 1 - smoothstep(0.1, 0.07, rest[:, 2]))
        # A flat sole with a heel and a fuller toe.
        co[:, 2] = np.maximum(co[:, 2], 0.0)
        co[:, 2] = np.where(rest[:, 2] < 0.012, 0.0, co[:, 2])
        piece.look(color, 0.66, 0, dye, 0.65, 0.45, 0.8)
        sole = smoothstep(0.024, 0.019, co[:, 2])
        piece.rise(0.004 * sole)
        co = piece.co
        co[:, 2] = np.where(rest[:, 2] < 0.012, 0.0, co[:, 2])
        piece.look(DARK, 0.85, 0, 0, 0.8, 0.5, 0.8, on=sole)
        piece.seam(np.where(co[:, 2] < 0.06, co[:, 2] - 0.022, 1), rest[:, 1] + rest[:, 0], 1.0)
        # Creases at the ankle.
        k = np.exp(-(((rest[:, 2] - 0.11) / 0.05) ** 2))
        piece.rise(0.004 * k * (ridged(rest * (0.4, 0.6, 1.4), 26, 3) - 0.5))
        if height > 0.25:
            piece.rise(0.003 * smoothstep(0.1, 0.2, rest[:, 2]) * (ridged(rest * (0.5, 0.7, 1), 16, 5) - 0.5))
        self.hem(piece)
        piece.shade(0.62 + 0.38 * smoothstep(0.0, 0.2, rest[:, 2]))
        piece.near = ("thigh", "calf", "foot", "ball")
        piece.budget, piece.miss = 0.05, 0.022
        out = [piece, *(self.toe(s, color, dye) for s in (1, -1))]
        if cuff:
            for s in (1, -1):
                line = [np.array(self.leg(height + 0.004)) * (s, 1, 1), np.array(self.leg(height - cuff)) * (s, 1, 1)]
                c = self.tube(
                    f"cuff{s}", line, ("calf", "thigh"), lambda a, v: 0.019 + 0.007 * v + 0.002 * np.sin(a * 3), (72, 14), (18, 2),
                )
                c.look(color, 0.68, 0, dye, 0.8, 0.45, 0.8).shade(np.full(len(c.co), 1.15))
                c.seam((1 - c.v) * cuff, c.u * 0.4)
                c.near = ("calf", "thigh")
                out.append(c)
        if wraps:
            for s in (1, -1):
                for i, h in enumerate((0.12, 0.165, 0.21)):
                    line = [np.array(self.leg(h + 0.018)) * (s, 1, 1), np.array(self.leg(h - 0.018)) * (s, 1, 1)]
                    c = self.tube(
                        f"wrap{s}{i}", line, ("calf", "foot"), lambda a, v, i=i: 0.017 + 0.005 * np.sin(np.pi * v) + 0.002 * i, (60, 8), (16, 2),
                        wave=lambda p, a, v, i=i: p + np.c_[0 * a, 0 * a, 0.011 * np.sin(a + i * 2)],
                    )
                    c.look(DARK, 0.7, 0, 0, 0.8, 0.45, 0.8)
                    c.near = ("calf", "foot")
                    out.append(c)
        return out

    def toe(self, s, color, dye=0.0):
        """The front of a boot, drawn around the foot as a whole."""
        a, b = np.array([0.171, 0.022, 0.036]), np.array([0.219, -0.168, 0.022])

        def close(p, angle, v, s=s):
            c = (a + (b - a) * v[:, None]) * (s, 1, 1)
            k = np.sqrt(np.clip(1 - (np.clip(v - 0.6, 0, 1) / 0.402) ** 2, 0, 1))
            p = c + (p - c) * k[:, None]
            # A flat sole and a slightly raised tip.
            low = 0.009 * smoothstep(0.75, 1, v)
            p[:, 2] = np.maximum(p[:, 2], low)
            return p

        cap = self.tube(f"toe{s}", [a * (s, 1, 1), b * (s, 1, 1)], ("foot", "ball"), lambda a, v: 0.0135 + 0.003 * v, (72, 44), (18, 9), reach=0.016, wave=close, below=0.105, hold=0.66)
        cap.look(color, 0.66, 0, dye, 0.65, 0.45, 0.8)
        z = cap.co[:, 2]
        sole = smoothstep(0.024, 0.019, z - 0.006 * smoothstep(0.7, 1, cap.v))
        cap.rise(0.004 * sole * (z > 0.004))
        cap.look(DARK, 0.85, 0, 0, 0.8, 0.5, 0.8, on=sole)
        cap.seam(np.where(z < 0.06, z - 0.022, 1), cap.v * 0.2, 1.0)
        cap.seam(np.abs(cap.v - 0.3) * 0.2, cap.u * 0.24, 1.0)
        for y in (0.42, 0.5):
            cap.rise(-0.0018 * np.exp(-(((cap.v - y) / 0.02) ** 2)) * (z > 0.03))
        cap.shade(np.full(len(z), 0.8))
        cap.near, cap.stiff = ("foot", "ball"), None
        return cap

    @staticmethod
    def leg(z):
        return (np.interp(z, [0.085, 0.478, 0.885], [0.173, 0.13, 0.088]), np.interp(z, [0.085, 0.478, 0.885], [0.05, 0.012, 0.0]), z)

    def belt(self, z, high, gap, color=HIDE, buckle=BRASS, tilt=0.0, name="belt", dye=0.0, stiff="pelvis", rivet=0.0):
        line = [(0, 0.0, z + high / 2), (0, 0.0, z - high / 2)]
        wave = lambda p, a, v: p + np.c_[0 * a, 0 * a, tilt * p[:, 0] - 0.006 * np.sin(a)]
        b = self.tube(name, line, ("pelvis", "spine_01", "spine_02"), lambda a, v: gap + 0.004 * np.sin(np.pi * v) ** 0.4, (144, 10), (32, 2), wave=wave, reach=0.02)
        b.look(color, 0.6, 0, dye, 0.8, 0.45, 0.8)
        b.seam(np.minimum(b.v, 1 - b.v) * high, b.u * 1.0, 1.0, rivet)
        b.near = ("pelvis", "spine_01", "spine_02")
        out = [b]
        if buckle:
            front = b.co[np.argmin(b.co[:, 1] + 9 * np.abs(b.co[:, 0]) + 3 * np.abs(b.v - 0.5))]
            out.append(self.buckle(front + (0, -0.004, 0), high * 0.62, buckle))
        return out

    def buckle(self, at, r, color=BRASS, name="buckle", round_=False):
        """A forged frame with a tongue."""

        def frame(u, v):
            a, b = 2 * np.pi * u, 2 * np.pi * v
            e = 2.0 if round_ else 5.0
            c, s = np.cos(a), np.sin(a)
            k = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
            w = r * (0.17 + 0.03 * np.cos(a * 4))
            rad = r * k + np.cos(b) * w
            return np.c_[at[0] + c * rad * 1.12, at[1] - np.sin(b) * w * 0.7, at[2] + s * rad]

        f = self.grid(name, frame, (48, 12), (16, 4), (True, True))
        f.look(color, 0.36, 1, 0, 0.9, 0.5, 0.7)
        f.near, f.soft = ("pelvis", "spine_01", "spine_02", "spine_03"), 1.2
        return f

    def strap(self, name, points, width, thick, color=HIDE, lift=0.004, over=None, near=None, stitch=1.0, rough=0.62, metal=0.0, dye=0.0, rivet=0.0, steps=40, light=16):
        """A band over the skin or over another piece through some points."""
        pts = np.array(points, dtype=float)
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        t = np.linspace(0, k[-1], steps)
        path = np.stack([np.interp(t, k, pts[:, i]) for i in range(3)], axis=1)
        for _ in range(4):
            path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
        tree = self.tree if over is None else BVHTree.FromPolygons(over.co.tolist(), [tuple(dict.fromkeys(q)) for q in over.quads.tolist()])
        out = np.empty_like(path)
        for i, p in enumerate(path):
            near_, n, _, _ = tree.find_nearest(Vector(p))
            n = np.array(n)
            body, bn, _, _ = self.tree.find_nearest(Vector(p))
            if np.dot(n, np.array(bn)) < 0:
                n = -n
            path[i], out[i] = np.array(near_) + n * lift, n
        for _ in range(3):
            path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
            out[1:-1] = out[1:-1] * 0.5 + (out[:-2] + out[2:]) * 0.25
        out = unit(out)
        go = unit(np.gradient(path, axis=0))
        side = unit(np.cross(go, out))
        total = k[-1]

        def surface(u, v):
            i = u * (steps - 1)
            j = np.clip(i.astype(int), 0, steps - 2)
            f = (i - j)[:, None]
            mix = lambda a: a[j] * (1 - f) + a[j + 1] * f
            a = (v - 0.5) * 2
            return mix(path) + mix(side) * (a * width / 2)[:, None] + mix(out) * (thick * (1 - np.abs(a) ** 5))[:, None]

        piece = self.grid(name, surface, (steps * 2, 10), (light, 2))
        piece.look(color, rough, metal, dye, 0.8, 0.45, 0.8)
        piece.seam(np.minimum(piece.v, 1 - piece.v) * width, piece.u * total, stitch, rivet)
        piece.near = near
        return piece

    def pouch(self, at, size, color=HIDE, name="pouch", bone="pelvis"):
        """A soft bag with a flap. At is its top center on the belt."""
        at = np.array(at, dtype=float)
        out = unit(np.array([at[0], at[1], 0]))
        side = np.cross((0, 0, 1), out)
        w, h, d = size

        def surface(u, v):
            a, b = 2 * np.pi * u, np.pi * v
            e = lambda c, k: np.sign(c) * np.abs(c) ** k
            x = w / 2 * e(np.cos(a), 0.6) * np.sin(b) ** 0.55
            z = -h / 2 + h / 2 * np.cos(b) * (1 + 0.05 * np.sin(a * 2))
            y = d / 2 * e(np.sin(a), 0.7) * np.sin(b) ** 0.6 * (1 + 0.35 * v)
            return at + side * x[:, None] + out * (y + d / 2)[:, None] + np.c_[0 * x, 0 * x, z]

        bag = self.grid(name, surface, (48, 30), (12, 6), (True, False))
        bag.look(color, 0.68, 0, 0, 0.7, 0.5, 0.8)
        front = np.sin(2 * np.pi * bag.u)
        bag.rise(0.0025 * (ridged(bag.co, 40, 2) - 0.5))
        flap = 0.52 + 0.07 * np.cos(4 * np.pi * bag.u)
        on = front > 0
        bag.rise(0.004 * (bag.v < flap) * on)
        bag.seam(np.where(on, (flap - bag.v) * h, 1), bag.u * w * 2, 1.0)
        bag.stiff = {bone: 1.0}
        return bag

    def plates(self, name, bone, center, axis, front, radii, spans, count, flare, color=STEEL, dye=0.9, drop=0.0, rough=0.4, metal=1.0, trim=BRASS, wide=2.5, thin=0.012, stiff=None, dense=(56, 18), light=(12, 3)):
        """Overlapping shoulder or hip lames: parts of an oval dome that fan down."""
        axis, front = unit(axis), unit(front)
        side = np.cross(front, axis)
        if side[0] * center[0] < 0:
            side = -side
        center = np.array(center, dtype=float)
        out = []
        for i in range(count):
            a0, a1 = spans[i] if isinstance(spans, list) else (spans[0] + (spans[1] - spans[0]) * i / count, spans[0] + (spans[1] - spans[0]) * (i + 1.35) / count)
            grow = 1 + flare * i

            def surface(u, v, a0=a0, a1=a1, grow=grow, i=i):
                b = (u - 0.5) * wide
                a = a0 + (a1 - a0) * v
                lip = thin * smoothstep(0.8, 1, v) + 0.006 * np.exp(-(((v - 0.88) / 0.06) ** 2))
                r = grow + lip / np.mean(radii)
                edge = 1 - 0.1 * np.abs(2 * u - 1) ** 3
                x = np.sin(a) * np.cos(b) * radii[0] * r * edge
                y = np.sin(a) * np.sin(b) * radii[1] * r
                z = np.cos(a) * radii[2] * r - drop * i
                return center + side * x[:, None] + front * y[:, None] + axis * z[:, None]

            p = self.grid(f"{name}{i}", surface, dense, light)
            rim = np.minimum(np.minimum(p.u, 1 - p.u) * wide * radii[1], (1 - p.v) * (a1 - a0) * radii[0])
            p.look(color, rough, metal, dye, 0.9, 0.35, 0.7)
            if trim:
                p.look(trim, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.0095, 0.008, rim))
            p.seam(rim - 0.0095, p.u * wide * radii[1] + p.v * (a1 - a0) * radii[0], 0.0, 1.0)
            # Dents and scratches.
            p.rise(-0.0035 * smoothstep(0.62, 0.8, noise(p.co, 28, i)))
            p.stiff = stiff or {bone: 1.0}
            out.append(p)
        return out

    def skirt(self, name, top, low, gap, flare, folds, color, drape=0.05, span=(0, 1), deep=0.012, frames=40, dye=1.0, light=(40, 9), rough=0.9, over=(), start=0.25, seed=0, gravity=1.0, bend=0.4):
        """Cloth that hangs from the waist around both legs."""
        line = [(0, 0.0, top), (0, 0.0, low)]
        close = span == (0, 1)

        def gather(a, v):
            swing = np.sin(a * folds + 0.9 * np.sin(a * 3 + seed)) * 0.7 + 0.3 * np.sin(a * (folds * 1.7) + seed)
            return gap + flare * v**0.9 + deep * swing * smoothstep(0.02, 0.5, v)

        p = self.tube(name, line, ("pelvis", "spine_01", "thigh", "calf"), gather, (240, 72), light, reach=0.025, close=close, span=span, start=start)
        for _ in range(2):
            p.co = self.relax(p.co, self.pairs(p.quads), 2, 0.4)
        if drape:
            self.drape(p, smoothstep(0.06, 0.0, p.v), frames, drape, gravity, bend=bend, others=over, gap=0.006)
        p.look(color, rough, 0, dye, 0.3, 0.3, 0.7).woven(0.6)
        rim = (1 - p.v) * (top - low)
        if not close:
            rim = np.minimum(rim, np.minimum(p.u, 1 - p.u) * 1.1 * (span[1] - span[0]))
        p.seam(rim, p.u * 1.4)
        p.shade(1 - 0.4 * smoothstep(0.4, 1, p.v))
        p.near, p.soft, p.hangs = ("pelvis", "thigh", "calf"), 0.9, True
        if drape or not close:
            p.folds(light[0] * light[1] * 2)
        return p


def plain(w):
    legs = w.trousers(WOOL, top=0.95)
    waist = lambda rest, piece: smoothstep(0.03, 0.012, np.abs(rest[:, 2] - 1.0)) * (np.abs(rest[:, 0]) < 0.25)
    shirt = w.top("shirt", 0.82, 0.31, 0.004, 0.013, LINEN, vee=0.07, drape=0.09, over=(legs,), hold=waist)
    # A laced opening below the neck.
    r = shirt.rest
    k = np.where((r[:, 1] < -0.02) & (np.abs(r[:, 0]) < 0.05), np.abs(r[:, 0]) + 0.6 * np.clip(1.24 - r[:, 2], 0, 1), 1)
    shirt.seam(np.where(r[:, 2] > 1.2, k, 1), r[:, 2])
    rolls = []
    for s in (1, -1):
        a = AT["lowerarm_l"] * (s, 1, 1)
        d = w.low * (s, 1, 1)
        c = w.tube(f"roll{s}", [a + d * 0.018, a + d * 0.066], ("lowerarm", "upperarm"), lambda a, v: 0.013 + 0.007 * np.sin(np.pi * v) ** 0.5 + 0.002 * np.sin(a * 5 + v * 3), (72, 14), (16, 3))
        c.look(LINEN, 0.88, 0, 1, 0.3, 0.3, 0.6).woven(0.6).seam(np.abs(c.v - 0.5) * 0.048, c.u * 0.3)
        c.near = ("lowerarm", "upperarm")
        rolls.append(c)
    belt = w.belt(1.0, 0.042, 0.02)
    boots = w.boots(0.18, HIDE, wraps=True)
    return [legs, shirt, *rolls, *belt, *boots]


def leather(w):
    legs = w.trousers("3d3228", 0.34, 0.9, tight=True)
    under = w.sleeves(0.43, 0.009, "6e6250", 0.09, 0.004)
    # A jerkin of thick hide that closes to one side.
    edge = np.where(w.arm, 0.028 - w.reach, np.minimum(np.minimum(w.z - 0.805 - 0.03 * np.cos(w.round / 0.15 * 2), w.collar - 0.006), np.where(w.z > 1.46, -0.1, 1)))
    edge = np.where((w.z < 1) & (w.x > 0.27), -1, edge)
    flare = 0.004 + 0.018 * smoothstep(1.0, 0.86, w.z)
    j = w.shell("jerkin", edge, 0.018 + flare, 60)
    w.swell(j, 0.75, 0.96, 1.36)
    j.look("6b4a30", 0.62, 0, 1, 0.75, 0.5, 0.8)
    r = j.rest
    turn = np.arctan2(r[:, 0], -r[:, 1])
    j.rise(0.0035 * (ridged(r * (1, 1, 0.8), 14, 1) - 0.55))
    lap = np.where(r[:, 1] < 0.02, (r[:, 0] - 0.045 - 0.12 * (r[:, 2] - 1.15)), 1)
    j.rise(0.004 * smoothstep(0.003, -0.003, lap) * (np.abs(lap) < 0.05) * smoothstep(-0.05, -0.02, lap))
    j.seam(np.where(np.abs(lap) < 0.05, -lap, 1), r[:, 2], 1.0)
    for a in (0.95, -0.95, 2.35, -2.35):
        j.seam((turn - a - 0.35 * (r[:, 2] - 1.1)) * 0.14, r[:, 2], 1.0)
    j.seam(np.where(r[:, 2] < 1.3, r[:, 2] - 1.235 + 0.02 * np.cos(turn * 2), 1), w.round[j.source], 1.0)
    w.hem(j)
    out = [legs, under, j]
    for s in (1, -1):
        out += w.plates(
            f"cap{s}", f"upperarm_{'l' if s > 0 else 'r'}", (s * 0.158, 0.012, 1.352), (s * 0.45, 0, 1), (0, -1, 0), (0.092, 0.096, 0.088), (0.0, 1.5), 3, 0.05,
            color="5a3a24", dye=0.75, rough=0.6, metal=0, trim=None, wide=2.7, thin=0.004, stiff={f"clavicle_{'l' if s > 0 else 'r'}": 0.45, f"upperarm_{'l' if s > 0 else 'r'}": 0.55},
        )
    out.append(w.strap("sling", [(0.12, -0.05, 1.42), (0.07, -0.12, 1.3), (-0.05, -0.13, 1.14), (-0.15, -0.05, 1.03)], 0.036, 0.004, over=j, near=("spine_03", "spine_02", "spine_01", "clavicle"), light=12))
    out.append(w.strap("slingback", [(0.12, -0.03, 1.42), (0.1, 0.06, 1.36), (0.0, 0.1, 1.2), (-0.15, 0.03, 1.03)], 0.036, 0.004, over=j, near=("spine_03", "spine_02", "spine_01", "clavicle"), light=12))
    mid = w.ground(np.array([[-0.02, -0.14, 1.185]]), 0.03)[0]
    out.append(w.buckle(mid, 0.022, IRON, "slingbuckle"))
    out += w.belt(0.995, 0.046, 0.034, DARK, IRON, 0.05)
    out.append(w.pouch((-0.155, -0.045, 1.0), (0.075, 0.085, 0.045)))
    out.append(w.pouch((0.14, 0.09, 0.985), (0.09, 0.1, 0.05), "4b3220", "pouch2"))
    out += w.boots(0.43, "4a3020", cuff=0.085)
    out += gloves(w, 0.4, "3a2a1e")
    # Better armor adds a cowl, then thigh guards and a second sling.
    cowl = cowl_of(w, "4a4238", 0.9)
    cowl.rank = 2
    out.append(cowl)
    for s in (1, -1):
        side = "l" if s > 0 else "r"
        guard = w.tube(
            f"tasset{s}", [np.array([s * 0.07, 0, 0.965]), np.array(w.leg(0.74)) * (s, 1, 1)], ("thigh", "pelvis"),
            lambda a, v: 0.032 + 0.012 * v, (60, 40), (10, 4), close=False, span=(-0.2, 0.2), start=0.08 if s > 0 else 0.42, reach=0.02,
        )
        rim = np.minimum(np.minimum(guard.u, 1 - guard.u) * 0.24, (1 - guard.v) * 0.22 - 0.05 * np.abs(guard.u - 0.5) ** 1.5)
        guard.look("5a3a24", 0.6, 0, 0.75, 0.8, 0.5, 0.8).seam(rim, guard.v * 0.22 + guard.u * 0.24, 1.0)
        for h in (0.36, 0.68):
            guard.rise(0.005 * smoothstep(h - 0.02, h, guard.v))
            guard.seam((guard.v - h) * 0.22, guard.u * 0.24, 1.0)
        guard.stiff, guard.rank = {"pelvis": 0.45, f"thigh_{side}": 0.55}, 4
        out.append(guard)
    return out


def cowl_of(w, color, dye, gap=0.026):
    """A thrown back hood that lies around the neck in folds."""

    def surface(u, v):
        a = 2 * np.pi * u
        b = 2 * np.pi * v
        back = 0.5 - 0.5 * np.cos(a)
        r = 0.088 + 0.02 * back
        fat = 0.026 + 0.02 * back
        c = np.c_[np.sin(a) * r * 1.12, -np.cos(a) * r * 1.12 + 0.02, 1.408 + 0.05 * back - 0.028 * (1 - back)]
        ripple = 1 + 0.13 * np.sin(b * 3 + a * 2) + 0.08 * np.sin(a * 7 + b)
        out = np.c_[np.sin(a), -np.cos(a), 0 * a]
        return c + out * (np.cos(b) * fat * ripple * 1.25)[:, None] + np.c_[0 * a, 0 * a, np.sin(b) * fat * ripple * 1.1]

    p = w.grid("cowl", surface, (144, 48), (24, 7), (True, True))
    p.look(color, 0.9, 0, dye, 0.3, 0.35, 0.7).woven(0.6)
    p.seam((np.abs(((p.v - 0.25) % 1)) - 0.0) * 0.14, p.u * 0.7)
    p.near, p.soft = ("spine_03", "clavicle", "neck_01"), 0.8
    p.stiff = {"spine_03": 0.8, "neck_01": 0.2}
    return p


def mail(w):
    legs = w.trousers("3b342d", 0.32, 0.86, tight=True)
    pad = w.sleeves(0.44, 0.01, "7d6a4c", 0.05, 0.165)
    quilt = np.sin(w.wrap[pad.source] / 0.05 * 7)
    pad.rise(0.002 * np.abs(quilt) * w.arm[pad.source])
    waist = lambda rest, piece: smoothstep(0.03, 0.012, np.abs(rest[:, 2] - 1.0)) * (np.abs(rest[:, 0]) < 0.25)
    shirt = w.top("hauberk", 0.955, 0.215, -0.004, 0.022, STEEL, drape=0.05, hold=waist, gravity=1.6, bend=2)
    r = shirt.rest
    shirt.look("8e9092", 0.42, 1, 0.8, 0.5, 0.1, 0.35)
    shirt.stud[:] = 0
    shirt.line[:] = (1, 0, 0)
    shirt.mail(w.wrap[shirt.source] * 1.05, np.where(w.arm[shirt.source], w.reach[shirt.source], -r[:, 2]))
    shirt.look(BRASS, 0.4, 1, 0, 0.6, 0.2, 0.5, on=smoothstep(0.02, 0.017, shirt.edge) * w.arm[shirt.source])
    hang = w.skirt("mailskirt", 0.99, 0.665, 0.026, 0.03, 9, "8e9092", 0.02, deep=0.012, light=(32, 5), over=(legs,), frames=24)
    hang.look("8e9092", 0.42, 1, 0.8, 0.5, 0.1, 0.35)
    hang.stud[:] = 0
    hang.line[:] = (1, 0, 0)
    hang.mail(hang.u * 1.215, hang.v * 0.325)
    hang.look(BRASS, 0.4, 1, 0, 0.6, 0.2, 0.5, on=smoothstep(0.035, 0.032, (1 - hang.v) * 0.325 - 0.012 * np.abs(np.sin(hang.u * 2 * np.pi * 16))))
    out = [legs, pad, shirt, hang]
    # A leather yoke over the shoulders carries the weight.
    edge = np.where(w.arm, 0.05 - w.reach, np.minimum(w.collar - 0.002, np.minimum(w.z - 1.285 + 0.045 * np.cos(w.round / 0.15 * 2) + 0.03, np.where(w.z > 1.46, -0.1, 1))))
    yoke = w.shell("yoke", edge, 0.034, 60).look("54361f", 0.62, 0, 0, 0.75, 0.5, 0.8)
    w.hem(yoke, 1.0, 1.0)
    out.append(yoke)
    for s in (1, -1):
        side = "l" if s > 0 else "r"
        out += w.plates(
            f"shoulder{s}", "", (s * 0.158, 0.012, 1.345), (s * 0.5, 0, 1), (0, -1, 0), (0.112, 0.116, 0.108), [(0.0, 1.0), (0.85, 1.5)], 2, 0.05,
            dye=0.85, wide=3.3, stiff={f"clavicle_{side}": 0.5, f"upperarm_{side}": 0.5},
        )
    out += w.belt(1.0, 0.055, 0.034, HIDE, BRASS, rivet=0.0)
    out.append(w.pouch((-0.15, -0.055, 0.995), (0.07, 0.08, 0.045)))
    out += w.boots(0.4, "4a3222", cuff=0.07)
    out += gloves(w, 0.38)
    # Better mail adds a surcoat, then knee plates and a chest disc.
    coat = w.skirt("surcoat", 1.0, 0.46, 0.05, 0.04, 7, "8a8074", 0.03, span=(-0.105, 0.105), deep=0.01, light=(10, 8), over=(hang,))
    coat.rank = 2
    bib_ = bib(w, shirt, "8a8074", 0.105, 1.36)
    bib_.rank = 2
    out += [coat, bib_]
    disc = w.plates("disc", "spine_03", w.ground(np.array([[0, -0.15, 1.27]]), 0.012)[0], (0, -1, 0.12), (1, 0, 0), (0.06, 0.06, 0.026), (0.0, 1.5), 1, 0, wide=2 * np.pi, dye=0.9, dense=(64, 20), light=(16, 3))
    knees = [k for s in (1, -1) for k in knee(w, s)]
    for p in [*disc, *knees]:
        p.rank = 4
    return out + disc + knees


def bib(w, over, color, half, top, low=0.99, dye=1.0, rough=0.9, metal=0.0, lift=0.009):
    """A panel on the chest from the belt up to the collar."""

    def surface(u, v):
        z = top - (top - low) * v
        x = (u - 0.5) * 2 * half * (1 - 0.18 * np.exp(-((v / 0.25) ** 2)))
        p = np.c_[x, np.full(len(x), -0.3), z]
        out = np.empty_like(p)
        tree = BVHTree.FromPolygons(over.co.tolist(), [tuple(dict.fromkeys(q)) for q in over.quads.tolist()])
        for i, q in enumerate(p):
            hit = tree.ray_cast(Vector(q), Vector((0, 1, 0)))
            out[i] = np.array(hit[0]) if hit[0] is not None else (q[0], -0.08, q[2])
        return out - (0, lift, 0)

    p = w.grid("bib", surface, (40, 60), (8, 8))
    p.co = w.relax(p.co, w.pairs(p.quads), 14, 0.5)
    far = surface(p.u, p.v)
    p.co[:, 1] = np.minimum(p.co[:, 1] - 0.004, far[:, 1])
    p.co = w.relax(p.co, w.pairs(p.quads), 3, 0.5)
    p.look(color, rough, metal, dye, 0.4, 0.35, 0.7).woven(0.6)
    p.seam(np.minimum(np.minimum(p.u, 1 - p.u) * 2 * half, p.v * (top - low)), p.v * 0.4 + p.u * 0.2)
    p.near = ("spine_03", "spine_02", "spine_01", "pelvis")
    return p


def knee(w, s, color=STEEL, dye=0.9):
    side = "l" if s > 0 else "r"
    c = np.array(w.leg(0.485)) * (s, 1, 1) + (0, -0.018, 0)
    out = w.plates(f"knee{s}", "", c, (s * 0.12, -1, 0.1), (1, 0, 0), (0.064, 0.062, 0.062), (0.0, 1.35), 1, 0, color=color, wide=2 * np.pi, dye=dye, dense=(56, 20), light=(12, 3), stiff={f"thigh_{side}": 0.5, f"calf_{side}": 0.5})
    return out


def gloves(w, start, color=HIDE, steel=False):
    """Gloves, for steel with plates on the back of the hand."""
    edge = np.where(w.arm, w.reach - start, -1)
    g = w.shell("gloves", edge, 0.0042 + 0.007 * smoothstep(start + 0.06, start, w.reach), 3)
    g.look(color, 0.64, 0, 0, 0.7, 0.45, 0.8)
    w.hem(g)
    g.shade(1 - 0.25 * smoothstep(0.5, 0.66, w.reach[g.source]))
    g.near, g.budget = ("lowerarm", "hand", "fingers"), 0.085
    out = [g]
    if steel:
        for s in (1, -1):
            side = "l" if s > 0 else "r"
            a, h = AT["lowerarm_l"] + w.low * 0.115, AT["hand_l"] + w.low * 0.005
            c = w.tube(f"vambrace{s}", [a * (s, 1, 1), h * (s, 1, 1)], ("lowerarm",), lambda a, v: 0.018 + 0.012 * smoothstep(0.75, 1, v) + 0.004 * smoothstep(0.1, 0, v), (60, 40), (14, 4), reach=0.02)
            rim = np.minimum(c.v, 1 - c.v) * 0.15
            c.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75).look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.009, 0.0075, rim))
            c.seam(rim - 0.009, c.u * 0.3, 0.0, 1.0)
            c.near, c.stiff = ("lowerarm",), {f"lowerarm_{side}": 1.0}
            out.append(c)
            # The back of the hand looks away from the palm.
            wrist, knuckle = AT["hand_l"], AT["middle_01_l"]
            go = unit(knuckle - wrist)
            across = unit(AT["pinky_01_l"] - AT["index_01_l"])
            back = np.cross(across, go)
            back = back if back[0] > 0 else -back

            def shell(u, v, s=s):
                a = (u - 0.5) * 2.2
                bump = 0.004 * np.floor(v * 3) + 0.003 * ((v * 3) % 1)
                p = wrist + go * (0.008 + 0.085 * v)[:, None] + across * (np.sin(a) * 0.047 * (0.8 + 0.25 * v))[:, None]
                return (p + back * (0.006 + np.cos(a) * 0.02 - bump * 0 + 0.0025 * ((v * 3) % 1))[:, None]) * (s, 1, 1)

            b = w.grid(f"backhand{s}", shell, (30, 48), (6, 6))
            b.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75)
            b.seam(np.abs((b.v * 3 + 0.5) % 1 - 0.5) / 3 * 0.085, b.u * 0.1, 0.0)
            b.near, b.stiff = ("hand",), {f"hand_{side}": 1.0}
            out.append(b)
    return out


def plate(w):
    legs = w.trousers("35302b", 0.4, 0.95, tight=True)
    pad = w.sleeves(0.44, 0.01, "4d4438", 0.05, 0.004)
    pad.rise(0.0025 * np.abs(np.sin(w.wrap[pad.source] / 0.05 * 7)) * w.arm[pad.source])
    # Breastplate: a smooth shell with a keel, a waist and a rolled neck.
    edge = np.where(w.arm, 0.012 - w.reach, np.minimum(np.minimum(w.z - 1.035, w.collar - 0.012), np.where(w.z > 1.455, -0.1, 1)))
    c = w.shell("cuirass", edge, 0.022, 150)
    r = c.rest
    front = smoothstep(0.02, -0.06, r[:, 1])
    keel = np.exp(-((r[:, 0] / 0.03) ** 2)) * front * smoothstep(1.05, 1.15, r[:, 2]) * smoothstep(1.42, 1.34, r[:, 2])
    c.budget = 0.2
    w.swell(c, 1.0, 1.05, 1.38)
    c.co[:, 1] -= 0.012 * front * smoothstep(1.06, 1.2, r[:, 2]) * smoothstep(1.44, 1.3, r[:, 2]) + 0.011 * keel
    c.look(STEEL, 0.38, 1, 0.9, 0.9, 0.35, 0.75)
    turn = np.arctan2(r[:, 0], -r[:, 1])
    lame = r[:, 2] - 1.135 + 0.025 * np.cos(turn) * front
    c.rise(0.005 * smoothstep(-0.003, 0.003, lame))
    c.rise(-0.003 * smoothstep(0.62, 0.8, noise(r, 18, 2)))
    c.look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.0105, 0.009, c.edge))
    c.rise(0.004 * np.exp(-(((c.edge - 0.004) / 0.004) ** 2)))
    c.seam(np.where(np.abs(lame) < 0.04, -lame, 1), w.round[c.source], 0.0, 1.0)
    c.seam(c.edge - 0.0105, np.where((w.collar[c.source] < 0.05) & (r[:, 2] > 1.3), w.throat[c.source], w.wrap[c.source]), 0.0, 1.0)
    out = [legs, pad, c]
    # Hip lames that slide over each other.
    for i in range(3):
        z = 1.04 - 0.047 * i
        line = [(0, 0, z), (0, 0, z - 0.066)]
        f = w.tube(f"fauld{i}", line, ("pelvis", "spine_01", "thigh"), lambda a, v, i=i: 0.026 + 0.012 * i + 0.016 * v + 0.005 * smoothstep(0.8, 1, v), (144, 14), (28, 2), reach=0.03)
        f.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75)
        rim = (1 - f.v) * 0.066
        f.look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.009, 0.0075, rim) * (i == 2))
        f.seam(rim - 0.009, f.u * 1.1, 0.0, 1.0)
        f.near, f.soft = ("pelvis", "spine_01", "thigh"), 0.9
        f.stiff = {"pelvis": 1.0} if i < 2 else None
        out.append(f)
    for s in (1, -1):
        side = "l" if s > 0 else "r"
        carry_ = {f"clavicle_{side}": 0.55, f"upperarm_{side}": 0.45}
        out += w.plates(f"pauldron{s}", "", (s * 0.16, 0.01, 1.345), (s * 0.42, 0, 1), (0, -1, 0), (0.138, 0.136, 0.124), [(0.0, 0.95), (0.8, 1.3), (1.14, 1.62)], 3, 0.03, wide=3.5, stiff=carry_)
        out += knee(w, s)
        # Cuisse and greave.
        t = w.tube(f"cuisse{s}", [np.array(w.leg(0.8)) * (s, 1, 1), np.array(w.leg(0.525)) * (s, 1, 1)], ("thigh",), lambda a, v: 0.02 + 0.006 * smoothstep(0.85, 1, v), (60, 40), (12, 4), close=False, span=(-0.33, 0.33), start=0.25, reach=0.02)
        rim = np.minimum(np.minimum(t.u, 1 - t.u) * 0.32, np.minimum(t.v, 1 - t.v) * 0.27)
        t.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75).seam(rim - 0.004, t.v * 0.27 + t.u * 0.32, 0.0, 1.0)
        t.near, t.stiff = ("thigh",), {f"thigh_{side}": 1.0}
        g = w.tube(f"greave{s}", [np.array(w.leg(0.445)) * (s, 1, 1), np.array(w.leg(0.115)) * (s, 1, 1)], ("calf",), lambda a, v: 0.02 + 0.007 * smoothstep(0.1, 0, v) + 0.01 * smoothstep(0.85, 1, v), (60, 48), (14, 5), reach=0.02)
        ridge = np.exp(-(((np.sin(2 * np.pi * g.u) - 1) / 0.05) ** 2))
        g.rise(0.006 * ridge)
        g.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75)
        rim = np.minimum(g.v, 1 - g.v) * 0.33
        g.look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.009, 0.0075, rim))
        g.seam(rim - 0.009, g.u * 0.36, 0.0, 1.0)
        g.near, g.stiff = ("calf",), {f"calf_{side}": 1.0}
        out += [t, g]
    b = w.boots(0.19, IRON)
    for part in b[:3]:
        part.look(STEEL, 0.42, 1, 0.9, 0.9, 0.35, 0.75, on=smoothstep(0.024, 0.027, part.co[:, 2]))
    for part in b[1:3]:
        for v in (0.3, 0.46, 0.62):
            part.rise(0.004 * smoothstep(v - 0.012, v, part.v) * smoothstep(v + 0.15, v, part.v) * (part.co[:, 2] > 0.028))
            part.seam(np.where(part.co[:, 2] > 0.028, (part.v - v) * 0.2, 1), part.u * 0.24, 0.0)
    rest = b[0].rest
    for y in (-0.105, -0.07, -0.035, 0.0):
        d = rest[:, 1] - y + 0.25 * (rest[:, 2] - 0.06)
        b[0].rise(0.0035 * smoothstep(-0.002, 0.002, d) * smoothstep(0.034, 0.02, d) * (rest[:, 2] > 0.03))
        b[0].seam(np.where((np.abs(d) < 0.016) & (rest[:, 2] > 0.028), d, 1), rest[:, 0], 0.0)
    out += b
    out += w.belt(1.035, 0.04, 0.036, DARK, BRASS)
    out += gloves(w, 0.4, DARK, True)
    # Better plate adds a raised neck guard and tassets, then a great shoulder ridge.
    for s in (1, -1):
        side = "l" if s > 0 else "r"
        t = w.tube(f"tasset{s}", [np.array([s * 0.07, 0, 0.94]), np.array(w.leg(0.72)) * (s, 1, 1)], ("thigh", "pelvis"), lambda a, v: 0.055 + 0.012 * v, (60, 40), (10, 4), close=False, span=(-0.15, 0.15), start=0.17 if s > 0 else 0.33, reach=0.02)
        rim = np.minimum(np.minimum(t.u, 1 - t.u) * 0.2, (1 - t.v) * 0.22 - 0.08 * np.abs(t.u - 0.5) ** 1.5)
        t.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75).look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.009, 0.0075, rim))
        t.seam(rim - 0.009, t.v * 0.22 + t.u * 0.2, 0.0, 1.0)
        t.stiff, t.rank = {"pelvis": 0.5, f"thigh_{side}": 0.5}, 2

        def guard(u, v, s=s):
            a = (u - 0.5) * 2.0
            r = 0.108 - 0.012 * v
            return np.c_[s * (0.05 + np.cos(a) * r), 0.012 - np.sin(a) * r * 1.08, 1.4 + 0.075 * v * np.cos(a * 0.75) + 0.012 * np.cos(a)]

        h = w.grid(f"haute{s}", guard, (48, 16), (10, 2))
        rim = np.minimum((1 - h.v) * 0.075, np.minimum(h.u, 1 - h.u) * 0.2)
        h.look(STEEL, 0.4, 1, 0.9, 0.9, 0.35, 0.75).look(BRASS, 0.38, 1, 0, 0.9, 0.5, 0.7, on=smoothstep(0.009, 0.0075, rim))
        h.seam(rim - 0.009, h.u * 0.2 + h.v * 0.075, 0.0, 1.0)
        h.stiff, h.rank = {f"clavicle_{side}": 0.6, "spine_03": 0.4}, 4
        out += [t, h]
    return out


def cloth(w):
    waist = lambda rest, piece: smoothstep(0.04, 0.02, rest[:, 2] - 0.975) * 1.0
    body = w.top("bodice", 0.97, 0.24, 0.002, 0.014, "9a8f80", vee=0.02, drape=0.02, hold=waist)
    w.swell(body, 0.75, 0.98, 1.36)
    boots = w.boots(0.17, "3f2e22")
    skirt = w.skirt("skirt", 1.005, 0.055, 0.016, 0.17, 13, "9a8f80", 0.045, deep=0.024, light=(44, 9), over=boots)
    r = body.rest
    trim = "5e4630"
    bands = [
        w.strap(f"band{s}", [(s * 0.03, 0.055, 1.436), (s * 0.068, 0.0, 1.426), (s * 0.066, -0.055, 1.395), (s * 0.03, -0.12, 1.29), (-s * 0.035, -0.13, 1.16), (-s * 0.085, -0.115, 1.03)], 0.034, 0.003, trim, 0.0075 + 0.002 * (s > 0), body, ("spine_03", "spine_02", "spine_01", "clavicle", "neck_01"), rough=0.88, light=18)
        for s in (1, -1)
    ]
    band = (1 - skirt.v) * 0.95
    skirt.look(trim, 0.85, 0, 0.0, 0.4, 0.35, 0.6, on=smoothstep(0.056, 0.053, band) * smoothstep(0.012, 0.015, band))
    skirt.seam(np.abs(band - 0.034) - 0.02, skirt.u * 1.8, 0.6)
    out = [body, *bands, skirt]
    for s in (1, -1):
        a = AT["lowerarm_l"] * (s, 1, 1) - w.up * (s, 1, 1) * 0.075
        e = AT["lowerarm_l"] * (s, 1, 1)
        h = AT["hand_l"] * (s, 1, 1) - w.low * (s, 1, 1) * 0.03

        def droop(p, a_, v, s=s):
            # Weight pulls the lower side of the opening down and back.
            under = 0.5 - 0.5 * np.cos(a_ - (np.pi if s > 0 else 0))
            return p + np.c_[-s * 0.03 * under * v**2, 0.05 * under * v**2, -0.075 * under * v**2]

        sl = w.tube(f"sleeve{s}", [a, e, h], ("upperarm", "lowerarm"), lambda a, v: 0.007 + 0.055 * v**1.5 + 0.004 * np.sin(a * 4 + v * 5) * v, (72, 48), (16, 6), wave=droop, reach=0.02)
        w.drape(sl, smoothstep(0.12, 0.02, sl.v), 18, 0.05, 0.6, bend=0.4)
        sl.look("9a8f80", 0.9, 0, 1, 0.3, 0.3, 0.7).woven(0.6)
        cuff = (1 - sl.v) * 0.3
        sl.look(trim, 0.85, 0, 0, 0.4, 0.35, 0.6, on=smoothstep(0.036, 0.033, cuff) * smoothstep(0.004, 0.007, cuff))
        sl.seam(cuff, sl.u * 0.5, 1.0)
        sl.seam(cuff - 0.035, sl.u * 0.5, 0.6)
        sl.near = ("lowerarm", "upperarm")
        sl.folds(260)
        out.append(sl)
    # A wound sash with hanging ends.
    for i, (z, tilt) in enumerate(((1.022, 0.07), (0.995, -0.05), (0.972, 0.03))):
        b = w.belt(z, 0.036, 0.024 + 0.004 * i, trim, None, tilt, f"sash{i}")[0]
        b.look(trim, 0.88, 0, 0, 0.35, 0.3, 0.7).woven(0.8)
        b.line[:] = (1, 0, 0)
        b.rise(0.003 * np.sin(b.v * 9 + np.sin(b.u * 20)))
        out.append(b)
    for i, (x, low) in enumerate(((0.035, 0.6), (0.075, 0.68))):
        e = w.skirt(f"tail{i}", 1.0, low, 0.05 + 0.006 * i, 0.085, 9, trim, 0, span=(x * 1.0 - 0.02, x + 0.022), deep=0.004, light=(3, 7), dye=0.0)
        out.append(e)
    out += boots
    # Better robes add a stole, then a shoulder mantle.
    stole = w.skirt("stole", 0.99, 0.2, 0.04, 0.13, 13, trim, 0, span=(-0.062, 0.062), deep=0.005, light=(6, 9), dye=0.0)
    rim = np.minimum(np.minimum(stole.u, 1 - stole.u) * 0.17, (1 - stole.v) * 0.79)
    stole.look("9a8f80", 0.9, 0, 1, 0.3, 0.3, 0.7, on=smoothstep(0.016, 0.018, rim))
    stole.seam(rim - 0.016, stole.v * 0.8 + stole.u * 0.17, 0.6)
    stole.rank = 2
    mantle = mantle_of(w, "9a8f80", trim)
    mantle.rank = 4
    collar = cowl_of(w, trim, 0.0)
    collar.rank = 2
    return [*out, stole, mantle, collar]


def mantle_of(w, color, trim=None, low=0.17, dye=1.0, name="mantle"):
    """A short cape that lies on the shoulders."""

    def surface(u, v):
        a = 2 * np.pi * u
        r = 0.075 + (0.2 + 0.055 * np.abs(np.sin(a))) * v
        z = 1.42 - 0.02 * np.cos(a) - 0.05 * v - 0.26 * v**2.2 + 0.03 * np.abs(np.sin(a)) * v
        return np.c_[np.sin(a) * r * (1 + 0.18 * np.abs(np.sin(a))), 0.012 - np.cos(a) * r * 0.86, z] + np.c_[np.sin(a), -np.cos(a), 0 * a] * (0.006 * np.sin(a * 13) * v)[:, None]

    p = w.grid(name, surface, (200, 40), (32, 5), (True, False))
    p.co = w.clear(p.co, 0.035)
    p.co = w.relax(p.co, w.pairs(p.quads), 3, 0.4)
    w.drape(p, smoothstep(0.1, 0.02, p.v), 26, 0.04, 0.8, bend=0.4, gap=0.02)
    p.look(color, 0.9, 0, dye, 0.3, 0.3, 0.7).woven(0.6)
    rim = (1 - p.v) * 0.33
    if trim:
        p.look(trim, 0.85, 0, 0, 0.4, 0.35, 0.6, on=smoothstep(0.036, 0.033, rim) * smoothstep(0.006, 0.009, rim))
        p.seam(rim - 0.035, p.u * 1.5, 0.6)
    p.seam(rim, p.u * 1.5)
    p.near, p.soft = ("spine_03", "clavicle", "upperarm", "spine_02"), 0.7
    p.folds(420)
    return p


def folk(w):
    """What the townsfolk wear over plain clothes or robes. Each piece has a tag."""
    out = []

    def tagged(tag, *pieces):
        for p in pieces:
            p.tag = tag
            out.append(p)

    # Panels lie on the shirt that is worn below them.
    over = plain(w)[1]
    arms = w.sleeves(0.31, 0.013, LINEN)
    arms.kind[:, 2] = 1
    tagged("arms", arms)

    # Leather apron of the smiths and tanners.
    def apron(tag, color, rough, low, half, top, gap=0.034, flare=0.03, drape=0.03):
        skirt = w.skirt(tag + "skirt", 1.0, low, gap, flare, 6, color, drape, span=(-half, half), deep=0.007, light=(14, 7), rough=rough, frames=26)
        chest = bib(w, over, color, 0.095, top, 0.98, rough=rough, lift=0.011)
        for p in (skirt, chest):
            p.feel[:] = (0.7, 0.5, 0.8) if rough < 0.8 else (0.3, 0.3, 0.6)
            if rough < 0.8:
                p.stud[:, 2] = 0
        band = w.belt(1.0, 0.03, 0.038, color if rough > 0.8 else DARK, None, name=tag + "band", dye=1.0 if rough > 0.8 else 0)
        straps = [
            w.strap(f"{tag}strap{s}", [(s * 0.07, -0.13, top - 0.012), (s * 0.075, -0.06, 1.425), (s * 0.07, 0.05, 1.42), (-s * 0.02, 0.1, 1.24), (-s * 0.11, 0.07, 1.02)], 0.026, 0.004, color if rough > 0.8 else DARK, 0.009, over, ("spine_03", "spine_02", "spine_01", "clavicle", "pelvis"), light=12, dye=1.0 if rough > 0.8 else 0)
            for s in (1, -1)
        ]
        # A wide pocket.
        pocket = []
        if rough < 0.8:
            pocket = [w.skirt(tag + "pocket", 0.93, 0.78, gap + 0.012, 0.01, 5, color, 0, span=(-0.075, 0.075), deep=0.002, light=(8, 3), rough=rough)]
            pocket[0].feel[:] = skirt.feel[0]
            pocket[0].stud[:, 2] = 0
        tagged(tag, skirt, chest, *band, *straps, *pocket)

    apron("hide", "6d4c33", 0.62, 0.5, 0.165, 1.33)
    apron("linen", "cfc2a8", 0.9, 0.42, 0.19, 1.31, 0.042, 0.112, 0)
    # A long coat, open in front.
    front = np.where((w.y < 0.03) & ~w.arm, w.x - 0.052 - 0.10 * np.clip(1.16 - w.z, 0, 0.2), 1)
    edge = np.minimum(w.torso(0.97, 0.43, 0.008), front)
    coat = w.shell("coat", edge, 0.034, 40)
    w.swell(coat, 1.0, 0.98, 1.37)
    pin = np.maximum(smoothstep(0.018, 0, coat.edge), smoothstep(0.05, 0.03, coat.rest[:, 2] - 0.97))
    w.drape(coat, pin, 24, 0.04, 0.7, bend=1.0)
    coat.look("7c4238", 0.86, 0, 1, 0.35, 0.3, 0.6)
    trim = smoothstep(0.024, 0.021, np.minimum(coat.edge, 1)) * (coat.rest[:, 2] > 1.02)
    coat.look("3a2a20", 0.8, 0, 0, 0.5, 0.35, 0.6, on=trim)
    w.hem(coat).woven(0.4)
    tails = w.skirt("tails", 0.995, 0.36, 0.045, 0.085, 9, "7c4238", 0.03, span=(0.09, 0.91), deep=0.014, light=(26, 7), rough=0.86, frames=26)
    rim = np.minimum((1 - tails.v) * 0.63, np.minimum(tails.u, 1 - tails.u) * 0.95)
    tails.look("3a2a20", 0.8, 0, 0, 0.5, 0.35, 0.6, on=smoothstep(0.024, 0.021, rim))
    # Broad lapels lie over the chest.
    lapels = [
        w.strap(f"lapel{s}", [(s * 0.055, 0.045, 1.425), (s * 0.075, -0.03, 1.418), (s * 0.075, -0.1, 1.34), (s * 0.062, -0.13, 1.2), (s * 0.058, -0.12, 1.05)], 0.052, 0.004, "3a2a20", 0.006, coat, ("spine_03", "spine_02", "spine_01", "clavicle"), rough=0.8, light=12)
        for s in (1, -1)
    ]
    cuffs = []
    for s in (1, -1):
        h = AT["lowerarm_l"] + w.low * 0.15
        cuffs.append(w.tube(f"coatcuff{s}", [(h - w.low * 0.045) * (s, 1, 1), (h + w.low * 0.03) * (s, 1, 1)], ("lowerarm",), lambda a, v: 0.041 - 0.004 * v, (60, 14), (14, 2), reach=0.02))
        cuffs[-1].look("3a2a20", 0.8, 0, 0, 0.5, 0.35, 0.6).seam(np.minimum(cuffs[-1].v, 1 - cuffs[-1].v) * 0.075, cuffs[-1].u * 0.4)
        cuffs[-1].near = ("lowerarm",)
    vest = w.shell("vest", np.where(w.arm, 0.02 - w.reach, w.torso(0.93, 0.02, 0.004, 0.05)), 0.0195, 50).look("b08d4a", 0.7, 0, 0, 0.4, 0.35, 0.6).woven(0.4)
    w.swell(vest, 0.35, 0.95, 1.36)
    w.hem(vest)
    vest.seam(np.where((vest.rest[:, 1] < 0) & (np.abs(vest.rest[:, 0]) < 0.03), vest.rest[:, 0], 1), vest.rest[:, 2], 0.0)
    buttons = []
    for i, z in enumerate((1.3, 1.235, 1.17, 1.105)):
        at = w.ground(np.array([[0.012, -0.2, z]]), 0.02)[0]
        buttons += w.plates(f"button{i}", "", at, (0, -1, 0.05), (1, 0, 0), (0.0095, 0.0095, 0.007), [(0.0, 1.55)], 1, 0, BRASS, 0, trim=None, wide=2 * np.pi, thin=0, dense=(24, 8), light=(8, 2), stiff={"spine_02": 0.6, "spine_01": 0.4} if z < 1.2 else {"spine_03": 0.7, "spine_02": 0.3})
    tagged("coat", coat, tails, *lapels, *cuffs)
    tagged("vest", vest, *buttons)
    # Shawl, scarf and shoulder cape.
    shawl = mantle_of(w, "8a7a68", None, name="shawl")
    tagged("shawl", shawl)
    tagged("cowl", cowl_of(w, "6a5a48", 0.0))
    # Tools on the belt, a satchel and a measuring tape.
    tools = [w.pouch((0.15, -0.05, 1.0), (0.08, 0.1, 0.045)), w.pouch((-0.15, -0.06, 1.0), (0.07, 0.08, 0.05), "4b3220", "pouch2")]
    for i, (x, long, c) in enumerate(((0.1, 0.13, IRON), (0.118, 0.1, BRASS), (-0.105, 0.12, IRON))):
        at = np.array([x, -0.135, 1.0])
        tools.append(w.grid(f"tool{i}", lambda u, v, at=at, long=long: at + np.c_[np.cos(2 * np.pi * u) * (0.009 - 0.003 * v), np.sin(2 * np.pi * u) * (0.009 - 0.003 * v), 0.045 - long * v], (16, 20), (6, 2), (True, False)))
        tools[-1].look(c, 0.42, 1, 0, 0.9, 0.5, 0.8).look("6b4527", 0.7, 0, 0, 0.7, 0.5, 0.8, on=(tools[-1].v < 0.45) * 1.0)
        tools[-1].stiff = {"pelvis": 1.0}
    tagged("tools", *tools)
    bag = w.pouch((0.185, 0.04, 0.93), (0.17, 0.17, 0.07), "6a4a2c", "satchel")
    sling = [
        w.strap("satchelfront", [(0.17, -0.02, 0.95), (0.11, -0.12, 1.08), (0.0, -0.14, 1.24), (-0.09, -0.06, 1.425)], 0.03, 0.004, HIDE, 0.007, over, ("spine_03", "spine_02", "spine_01", "clavicle", "pelvis"), light=12),
        w.strap("satchelback", [(-0.09, -0.05, 1.425), (-0.06, 0.09, 1.33), (0.08, 0.1, 1.1), (0.17, 0.05, 0.95)], 0.03, 0.004, HIDE, 0.007, over, ("spine_03", "spine_02", "spine_01", "clavicle", "pelvis"), light=12),
    ]
    herbs = leaves(w, (0.185, 0.04, 0.945))
    tagged("satchel", bag, *sling, herbs)
    tape = [w.strap(f"tape{s}", [(s * 0.055, 0.05, 1.43), (s * 0.078, -0.03, 1.42), (s * 0.07, -0.11, 1.32), (s * 0.066, -0.13, 1.12 if s > 0 else 1.18)], 0.02, 0.002, "d9c48a", 0.007, over, ("spine_03", "spine_02", "clavicle"), stitch=0, rough=0.8, light=10) for s in (1, -1)]
    for p in tape:
        marks = (np.abs((p.u * 0.42 / 0.022) % 1 - 0.5) < 0.12) * (p.v > 0.55)
        p.look("3a2a20", 0.8, 0, 0, 0.3, 0.3, 0.5, on=marks)
    tagged("tape", *tape)
    # Head wear.
    tagged("goggles", *goggles(w, 0.052))
    tagged("glasses", *glasses(w))
    tagged("scarf", headscarf(w))
    tagged("quill", quill(w))
    tagged("earrings", *[ring(w, s) for s in (1, -1)])
    return out


def leaves(w, at):
    rng = np.random.default_rng(5)
    at = np.array(at)

    def surface(u, v):
        k = np.minimum((u * 9).astype(int), 8)
        t = u * 9 - k
        a = k * 2.4
        base = at + np.c_[np.cos(a) * 0.012, np.sin(a) * 0.045, 0 * a]
        go = unit(np.c_[0.25 + 0.3 * np.cos(a), 0.7 * np.sin(a), 1.0 + 0 * a])
        side = unit(np.cross(go, (1, 0.2, 0)))
        out = np.cross(side, go)
        long = 0.09 + 0.035 * np.sin(k * 5.1)
        wide = 0.017 * np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** 0.7
        return base + go * (t * long)[:, None] + side * ((v - 0.5) * 2 * wide)[:, None] + out * (0.03 * t**2 - 0.006 * np.abs(v - 0.5) * 2)[:, None]

    p = w.grid("herbs", surface, (90, 6), (45, 2))
    k = (p.u * 9).astype(int)
    p.look("5f7a3c", 0.7, 0, 0, 0.5, 0.4, 0.8)
    p.shade(0.75 + 0.07 * (k * 3 % 7))
    p.shade(1 - 0.35 * np.exp(-(((p.v - 0.5) / 0.07) ** 2)))
    p.stiff = {"pelvis": 1.0}
    return p


def headband(w, z0, tilt, gap, high, name, color, rough, span=(0, 1), light=(24, 2), dye=0.0):
    skull = w.part("Head") > 0.8
    ids = np.where(skull & ~((w.x > 0.0765) & (w.z < 1.592)))[0]

    def surface(u, v):
        a = 2 * np.pi * (span[0] + (span[1] - span[0]) * u)
        out = np.empty((len(a), 3))
        for i, (b, k) in enumerate(zip(a, v)):
            z = z0 + tilt * -np.cos(b) + (0.5 - k) * high
            c = Vector((0, -0.03, z))
            d = Vector((math.sin(b), -math.cos(b), 0))
            hit = w.skull.ray_cast(c, d)
            out[i] = np.array(hit[0]) + np.array(d) * (gap + 0.002 * math.sin(math.pi * k)) if hit[0] is not None else np.array(c + d * 0.08)
        return out

    q, used, _ = cut(w.base.fine, skull & ~((w.x > 0.0765) & (w.z < 1.592) & (w.y > -0.07)))
    w.skull = BVHTree.FromPolygons(w.body[used].tolist(), [tuple(dict.fromkeys(x)) for x in q.tolist()])
    p = w.grid(name, surface, (96, 6), light, (span == (0, 1), False))
    p.look(color, rough, 0, dye, 0.7, 0.45, 0.8).seam(np.minimum(p.v, 1 - p.v) * high, p.u * 0.55)
    p.near, p.stiff = ("Head",), {"Head": 1.0}
    return p


def disc(w, name, at, face, r, deep, color, rough=0.4, metal=1.0, hollow=0.0, light=(16, 4)):
    """A round rim or lens that faces a direction."""
    face = unit(face)
    side = unit(np.cross((0, 0, 1), face))
    up = np.cross(face, side)
    # Outline from the back edge over the rim to the center.
    line = np.array([(1, 0), (1.04, 0.5), (1, 1), (0.86, 1.02), (0.8, 0.8), (hollow, 0.8 + 0.1 * (hollow == 0))])
    t = np.linspace(0, 1, len(line))

    def surface(u, v):
        a = 2 * np.pi * u
        k = np.interp(v, t, line[:, 0]) * r
        h = np.interp(v, t, line[:, 1]) * deep
        return np.array(at) + side * (np.cos(a) * k)[:, None] + up * (np.sin(a) * k)[:, None] + face * h[:, None]

    p = w.grid(name, surface, (48, 30), (light[0], 5), (True, False))
    p.look(color, rough, metal, 0, 0.9, 0.4, 0.7)
    p.near, p.stiff, p.soft = ("Head",), {"Head": 1.0}, 1.5
    return p


def goggles(w, lift):
    """Work goggles pushed up on the forehead."""
    out = [headband(w, 1.632, 0.004, 0.005, 0.02, "gogglestrap", DARK, 0.6)]
    for s in (1, -1):
        at = np.array([s * 0.031, -0.137, 1.632])
        rim = disc(w, f"goggle{s}", at, (s * 0.2, -1, 0.28), 0.0255, 0.021, BRASS)
        glass = (rim.v > 0.84)
        rim.look("35505a", 0.08, 0.0, 0, 0.6, 0.05, 0.4, on=glass * 1.0)
        out.append(rim)
    return out


def glasses(w):
    out = []
    for s in (1, -1):
        at = np.array([s * 0.033, -0.147, 1.563])

        def frame(u, v, s=s, at=at):
            a, b = 2 * np.pi * u, 2 * np.pi * v
            r = 0.0195 + 0.0017 * np.cos(b)
            return at + np.c_[np.cos(a) * r, -0.0017 * np.sin(b) + 0.35 * (np.cos(a) * r * s) ** 1 * 0.5, np.sin(a) * r * 0.9]

        p = w.grid(f"lens{s}", frame, (48, 8), (18, 3), (True, True))
        p.look(BRASS, 0.3, 1, 0, 0.9, 0.3, 0.5)
        out.append(p)

        def temple(u, v, s=s):
            x = np.interp(u, [0, 0.12, 1], [0.052, 0.074, 0.0815]) * s
            y = np.interp(u, [0, 0.12, 1], [-0.139, -0.125, -0.032])
            z = np.interp(u, [0, 0.12, 1], [1.566, 1.568, 1.578])
            b = 2 * np.pi * v
            return np.c_[x + s * 0.0016 * np.cos(b), y, z + 0.0016 * np.sin(b)]

        q = w.grid(f"temple{s}", temple, (30, 6), (5, 3), (False, True))
        q.look(BRASS, 0.3, 1, 0, 0.9, 0.3, 0.5)
        out.append(q)

    def bridge(u, v):
        x = (u - 0.5) * 0.03
        b = 2 * np.pi * v
        return np.c_[x, -0.1525 - 0.004 * np.cos(np.pi * (u - 0.5)) + 0.0017 * np.cos(b), 1.5655 + 0.003 * np.cos(np.pi * (u - 0.5)) + 0.0017 * np.sin(b)]

    q = w.grid("bridge", bridge, (12, 6), (4, 3), (False, True))
    q.look(BRASS, 0.3, 1, 0, 0.9, 0.3, 0.5)
    out.append(q)
    for p in out:
        p.near, p.stiff, p.soft = ("Head",), {"Head": 1.0}, 1.5
    return out


def headscarf(w):
    p = headband(w, 1.638, -0.012, 0.0135, 0.034, "scarf", "8f3b30", 0.88, light=(24, 3))
    p.rise(0.0025 * np.sin(p.v * 9 + np.sin(p.u * 25)))
    p.woven(0.7)
    return p


def quill(w):
    """A feather pen behind the ear."""
    a, b = np.array([0.083, -0.075, 1.578]), np.array([0.102, 0.075, 1.68])

    def surface(u, v):
        t = u
        c = a * (1 - t)[:, None] + b * t[:, None] + np.c_[0.012 * np.sin(np.pi * t), 0 * t, 0.012 * np.sin(np.pi * t)]
        wide = 0.0015 + 0.017 * smoothstep(0.25, 0.45, t) * np.sqrt(np.clip(1 - ((t - 0.55) / 0.47) ** 2, 0, 1)) * (1 + 0.08 * np.sin(t * 90))
        k = (v - 0.5) * 2
        return c + np.array([0.0, -0.55, 0.83]) * (k * wide)[:, None] + np.array([1.0, 0, 0]) * (0.004 * (1 - np.abs(k)))[:, None]

    p = w.grid("quill", surface, (80, 8), (16, 2))
    p.look("d8cfbc", 0.7, 0, 0, 0.4, 0.3, 0.7).look("7a2c2c", 0.7, 0, 0, 0.4, 0.3, 0.7, on=smoothstep(0.72, 0.95, p.u))
    p.shade(1 - 0.4 * np.exp(-(((p.v - 0.5) / 0.08) ** 2)))
    p.near, p.stiff, p.soft = ("Head",), {"Head": 1.0}, 1.5
    return p


def ring(w, s):
    at = np.array([s * 0.084, -0.037, 1.52])

    def surface(u, v):
        a, b = 2 * np.pi * u, 2 * np.pi * v
        r = 0.0095 + 0.0018 * np.cos(b)
        return at + np.c_[0.0018 * np.sin(b), np.cos(a) * r, np.sin(a) * r]

    p = w.grid(f"ring{s}", surface, (32, 8), (12, 3), (True, True))
    p.look(BRASS, 0.3, 1, 0, 0.9, 0.3, 0.5)
    p.near, p.stiff, p.soft = ("Head",), {"Head": 1.0}, 1.0
    return p


def hand_tools(w):
    """What the townsfolk work with. The grip is at the origin, the shaft runs along y
    and the working side looks along z. Each lies in its own place for the bake."""
    out = []

    def lathe(name, line, dense=48, light=8, flat=(1, 1), bend=None):
        line = np.array(line, dtype=float)
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        k /= k[-1]

        def surface(u, v):
            a = 2 * np.pi * u
            r, h = np.interp(v, k, line[:, 0]), np.interp(v, k, line[:, 1])
            q = np.c_[np.cos(a) * r * flat[0], h, np.sin(a) * r * flat[1]]
            return q if bend is None else bend(q)

        return w.grid(name, surface, (dense, 64), (light, max(3, len(line) - 1)), (True, False), True)

    def bar(name, start, end, r, dense=40, light=10, e=6.0, caps=0.9, dish=0.0):
        """A forged block between two points with rounded edges."""
        a, b = np.array(start, dtype=float), np.array(end, dtype=float)
        go = unit(b - a)
        side = unit(np.cross(go, (1, 0.001, 0)))
        up = np.cross(side, go)
        t = [0, 0.001, 0.06, 0.94, 0.999, 1]
        size = [0, caps, 1, 1, caps, 0]

        def surface(u, v):
            c = 2 * np.pi * u
            k = (np.abs(np.cos(c)) ** e + np.abs(np.sin(c)) ** e) ** (-1 / e)
            s = np.interp(v, np.linspace(0, 1, 6), size) * (1 - dish * np.sin(np.pi * v))
            h = np.interp(v, np.linspace(0, 1, 6), t)
            return a + (b - a) * h[:, None] + side * (np.cos(c) * k * r[0] * s)[:, None] + up * (np.sin(c) * k * r[1] * s)[:, None]

        return w.grid(name, surface, (dense, 40), (light, 5), (True, False), True)

    def add(tag, *pieces):
        for p in pieces:
            p.tag, p.rim = tag, False
            p.shift = 3 + 1.5 * len({q.tag for q in out if q.tag != tag})
            p.co = p.co + (p.shift, 0, 0)
            out.append(p)

    ash = lambda p, color="6f4a2c": p.look(color, 0.6, 0, 0, 0.8, 0.55, 0.9)
    grip = lambda p, low, high, color=DARK: p.look(color, 0.75, 0, 0, 0.8, 0.5, 0.8, on=((p.co[:, 1] > low) & (p.co[:, 1] < high)) * 1.0)
    shaft = lambda name, low, high, r=0.014: ash(lathe(name, [(0, low), (r * 1.25, low + 0.002), (r * 1.3, low + 0.02), (r, low + 0.06), (r * 0.95, 0), (r, high)]))
    add("Gavel", shaft("gavel", -0.1, 0.17, 0.012), ash(lathe("gavelhead", [(0, -0.062), (0.03, -0.06), (0.037, -0.052), (0.037, -0.035), (0.029, -0.028), (0.031, 0), (0.029, 0.028), (0.037, 0.035), (0.037, 0.052), (0.03, 0.06), (0, 0.062)], light=12, bend=lambda q: np.c_[q[:, 0], q[:, 2] + 0.185, q[:, 1]]), "5a3520"))
    out[-1].look(BRASS, 0.36, 1, 0, 0.9, 0.4, 0.6, on=(np.abs(np.abs(out[-1].co[:, 2]) - 0.031) < 0.0035) * 1.0)
    bowl = lathe("spoonbowl", [(0, -0.026), (0.02, -0.022), (0.031, -0.008), (0.033, 0.004), (0.029, 0.004), (0.018, -0.012), (0, -0.017)], light=10, flat=(1, 1.3), bend=lambda q: np.c_[q[:, 0], q[:, 2] + 0.33, q[:, 1] + 0.01])
    add("Spoon", shaft("spoon", -0.09, 0.3, 0.009), ash(bowl, "7a5232"))
    add("Hammer", shaft("hammer", -0.13, 0.27, 0.015), bar("hammerhead", (0, 0.27, -0.075), (0, 0.27, 0.085), (0.031, 0.034), dish=0.18).look(IRON, 0.45, 1, 0, 0.95, 0.5, 0.9))
    grip(out[-2], -0.08, 0.06)

    def jaws(q):
        # The open end of the spanner.
        k = np.clip((q[:, 1] - 0.21) / 0.075, 0, 1)
        z = q[:, 2] * (1 + 2.3 * np.sin(np.pi * np.clip(k, 0, 0.62) / 1.24))
        return np.c_[q[:, 0], q[:, 1], z]

    stem = lathe("spanner", [(0, -0.12), (0.022, -0.118), (0.025, -0.1), (0.013, -0.075), (0.012, 0), (0.013, 0.2), (0.016, 0.22), (0.016, 0.255)], light=8, flat=(0.55, 1.15), bend=jaws)
    prongs = [bar(f"prong{s}", (0, 0.238, s * 0.03), (0, 0.292, s * 0.031), (0.0085, 0.0125), light=8) for s in (1, -1)]
    add("Spanner", stem.look("8a8d8e", 0.4, 1, 0, 0.95, 0.4, 0.8), *[p.look("8a8d8e", 0.4, 1, 0, 0.95, 0.4, 0.8) for p in prongs])

    def blade(name, long, wide, thick, base=0.06, curve=0.0, tip=0.18, color="b4b8b8"):
        def surface(u, v):
            t = v
            y = base + long * t
            w_ = wide * np.where(t > 1 - tip, np.sqrt(np.clip(1 - ((t - 1 + tip) / tip) ** 2, 0, 1)), 1) * (1 - 0.18 * t)
            a = 2 * np.pi * u
            c, s = np.cos(a), np.sin(a)
            z = np.sign(s) * np.abs(s) ** 0.8 * w_
            x = c * thick * (1 - 0.75 * np.abs(s)) * (1 - 0.4 * t)
            return np.c_[x, y, z + curve * t**2]

        p = w.grid(name, surface, (48, 64), (6, 6), (True, False), True)
        edge = np.abs(np.sin(2 * np.pi * p.u))
        p.look(color, 0.32, 1, 0, 0.95, 0.35, 0.8).look("d8dada", 0.22, 1, 0, 0.9, 0.2, 0.4, on=smoothstep(0.8, 0.86, edge))
        return p

    knife = shaft("knife", -0.075, 0.055, 0.0135)
    add("Dagger", knife, blade("knifeblade", 0.17, 0.021, 0.0035, 0.05, 0.012), bar("knifeguard", (0, 0.056, -0.022), (0, 0.056, 0.022), (0.006, 0.01), light=8).look(BRASS, 0.36, 1, 0, 0.9, 0.4, 0.6))
    grip(knife, -0.06, 0.045)
    hilt = shaft("hilt", -0.1, 0.07, 0.0145)
    grip(hilt, -0.075, 0.065)
    add(
        "Sword", hilt, blade("swordblade", 0.78, 0.036, 0.006, 0.07, 0.0, 0.14), bar("swordguard", (0, 0.076, -0.095), (0, 0.076, 0.095), (0.0125, 0.0125), light=8, dish=0.35).look(IRON, 0.4, 1, 0, 0.95, 0.4, 0.8),
        lathe("pommel", [(0, -0.135), (0.016, -0.13), (0.024, -0.115), (0.02, -0.1), (0.012, -0.095)]).look(IRON, 0.4, 1, 0, 0.95, 0.4, 0.8),
    )
    wind = lambda q: q + np.c_[0.008 * np.sin(q[:, 1] * 7), 0 * q[:, 1], 0.01 * np.sin(q[:, 1] * 4.3 + 1) - 0.01 * np.sin(1)]
    staff = ash(lathe("staff", [(0, -0.92), (0.013, -0.915), (0.016, -0.7), (0.015, -0.2), (0.016, 0.1), (0.019, 0.5), (0.023, 0.66), (0.016, 0.74)], bend=wind), "5b4130")
    staff.rise(0.0025 * (ridged(staff.co * (1, 0.15, 1), 60, 4) - 0.5))
    grip(staff, -0.09, 0.1)
    hooks = []
    for i in range(3):
        a0 = i * 2.1

        def hook(u, v, a0=a0):
            t = u
            b = 2 * np.pi * v
            r = 0.012 + 0.052 * np.sin(np.pi * t * 0.86)
            thick = 0.0085 * (1 - 0.7 * t)
            a = a0 + 1.1 * t
            c = np.c_[np.cos(a) * r, 0.7 + 0.19 * t, np.sin(a) * r]
            out_ = np.c_[np.cos(a), 0 * a, np.sin(a)]
            return c + out_ * (np.cos(b) * thick)[:, None] + np.c_[-np.sin(a), 0.3 + 0 * a, np.cos(a)] * (np.sin(b) * thick)[:, None]

        hooks.append(ash(w.grid(f"hook{i}", hook, (48, 16), (9, 5), (False, True), True), "5b4130"))
    stone = lathe("stone", [(0, -0.036), (0.014, -0.026), (0.021, -0.006), (0.02, 0.012), (0.011, 0.028), (0, 0.036)], light=7, bend=lambda q: q + (0, 0.795, 0))
    stone.look("8c9fb8", 0.15, 0, 0, 0.9, 0.1, 0.8)
    add("Staff", staff, *hooks, stone)
    return out


OUTFITS = {"plain": plain, "leather": leather, "mail": mail, "plate": plate, "cloth": cloth, "folk": folk, "tools": hand_tools}
