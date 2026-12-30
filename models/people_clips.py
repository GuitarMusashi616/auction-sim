"""The clips of the people. Loops and falls come from the CC0 libraries. Fights are
keyed by hand as a few strong poses with solved arms and legs, separately for each
body, so that both hands meet on a shaft and feet stay where they stand.

A clip is a function of the time from 0 to 1. actor.js holds the lengths."""

from people_pose import *

RATE = 24
LENGTHS = dict(
    idle=3, ready=2, walk=1.1, run=0.7, talk=3, rest=3, swing=0.8, stab=0.6, shoot=1, cast=1, raise_=1, leap=1, hurt=0.45, dodge=0.5, fall=1,
)
# How far wide bodies hold their arms away, in degrees.
SPREAD = dict(orc=13, troll=6, elf=2, smith=15, sage=2, gnome=7, grizz=11, vexa=5, rix=6, pippa=12, brom=15, grusha=9, lira=2, rue=3, oryn=6, ivy=2, tarn=11)

# How far they stoop, in degrees.
STOOP = dict(orc=9, troll=12, smith=3, gnome=3, grizz=9, rix=7, brom=5, grusha=5, rue=7, oryn=11, tarn=9)
SLOW = dict(idle=8, talk=10, rest=8, ready=12)


def ease_in(t):
    return t**2.2


def ease_out(t):
    return 1 - (1 - t) ** 2.2


def smooth(t):
    return t * t * (3 - 2 * t)


class Rest:
    pass


class Actor:
    """Makes the clips of one person on its own proportions."""

    def __init__(self, library, person, skeleton):
        self.library, self.person, self.skeleton = library, person, skeleton
        self.size = person.at["pelvis"][2] / library.heads["pelvis"][2]
        rest = Rest()
        rest.offset = {b: v / self.size for b, v in skeleton.offset.items()}
        rest.offset["pelvis"] = library.heads["pelvis"]
        Pose.rest = self.rest = rest
        self.spread = SPREAD.get(person.who, 4)
        n = person.base.count
        self.co, self.w = person.co[:n:3], person.weights[:n:3]
        self.reach = np.linalg.norm(rest.offset["lowerarm_r"]) + np.linalg.norm(rest.offset["hand_r"])
        self.open = Pose.sample(library, "Spell_Simple_Shoot", 6)
        self.stand = self.idle_base(0)
        self.guard = self.guard_base(0)

    def sample(self, name, k):
        """A library clip by its own phase."""
        return Pose.sample(self.library, name, k * self.library.length(name))

    def widen(self, p, k=1.0):
        a = self.spread * k
        stoop = STOOP.get(self.person.who, 0)
        if stoop:
            face = p.world()[0]["Head"]
            p.lean(stoop)
            p.turn("neck_01", (X, stoop * 0.8))
            p.face("Head", face)
        for s, d in (("l", -1), ("r", 1)):
            p.turn("upperarm_" + s, (Y, d * a))
            p.turn("lowerarm_" + s, (Y, -d * a * 0.8))
        return p

    # Solved arms. Targets are in arm lengths from the shoulder.
    def arm(self, p, s, at, shaft=None, ahead=None, pole=None):
        _, spots = p.world()
        k = 1 if s == "l" else -1
        goal = spots["upperarm_" + s] + np.array(at) * self.reach
        p.limb("arm", s, goal, pole or (0.35 * k, 1, -0.45))
        if shaft is not None:
            turns, spots = p.world()
            lower = unit(spots["hand_" + s] - spots["lowerarm_" + s])
            p.hand(s, shaft, lower if ahead is None else ahead)
        return p

    def hold(self, p, at=(-0.2, -0.5, -0.64), shaft=(-0.12, -0.3, 1), amount=1.0):
        """The right arm carries something upright beside the body."""
        q = p.copy()
        self.arm(q, "r", (at[0] - self.spread * 0.006, at[1], at[2]), shaft)
        return p.mix(q, amount, ARM["r"]) if amount < 1 else q

    def hold_bow(self, p, at=(0.17, -0.34, -0.82), shaft=(0.1, -0.45, 1)):
        return self.arm(p.copy(), "l", (at[0] + self.spread * 0.006, at[1], at[2]), shaft)

    def plant(self, p, base, lift=(0, 0)):
        """Keeps the feet where they stood in another pose."""
        turns, spots = base.world()
        for s, up in zip(SIDES, lift):
            knee = unit(spots["calf_" + s] - (spots["thigh_" + s] + spots["foot_" + s]) / 2)
            p.limb("leg", s, spots["foot_" + s] + (0, 0, up), knee * 0.6 + np.array([0, -0.6, 0]))
            p.face("foot_" + s, turns["foot_" + s])
            p.local["ball_" + s] = base.local["ball_" + s]
        return p

    def look(self, p, pitch=0, yaw=0, k=0.8):
        """Turns the face ahead again after the body leaned or twisted."""
        turns, _ = p.world()
        rest = self.library.axes["Head"]
        want = spin(Z, yaw) @ spin(X, pitch) @ rest
        q = p.copy().face("Head", want)
        half = p.mix(q, 0.35 * k, {"Head"})
        # The neck takes a part of the way.
        p.local["neck_01"] = slerp(p.local["neck_01"], self.stand_neck, 0.3)
        q = p.copy().face("Head", want)
        return p.mix(q, k, {"Head"})

    def pose(self, base=None, hip=(0, 0, 0), lean=(0, 0, 0), turn=0, head=(0, 0), r=None, l=None, lift=(0, 0), tuck=None):
        base = base or self.guard
        p = base.copy()
        p.hip = p.hip + np.array(hip)
        if turn:
            p.turn("pelvis", (Z, turn))
        p.lean(*lean)
        p = self.look(p, *head)
        if r:
            self.arm(p, "r", *r)
        if l:
            self.arm(p, "l", *l)
        if tuck:
            for s, (at, pole) in zip(SIDES, tuck):
                p.limb("leg", s, p.hip + np.array(at), pole)
        else:
            self.plant(p, base, lift)
        return p

    def both(self, p, at, shaft, ahead, gap=0.17, pole_r=(-0.8, 0.5, -0.6), pole_l=(0.8, 0.5, -0.6)):
        """Both hands on one shaft. At is measured from the middle of the shoulders."""
        _, spots = p.world()
        mid = (spots["upperarm_l"] + spots["upperarm_r"]) / 2
        goal = mid + np.array(at) * self.reach
        shaft = unit(shaft)
        k = self.palm()
        for s, spot, pole in (("r", goal, pole_r), ("l", goal - shaft * gap * k, pole_l)):
            p.limb("arm", s, spot, pole)
            p.hand(s, shaft, ahead)
        return p

    def palm(self):
        return np.linalg.norm(self.rest.offset["middle_01_r"]) / 0.1

    # Bases.
    def idle_base(self, k):
        p = self.sample("Idle_Loop", k)
        self.stand_neck = p.local["neck_01"]
        return self.widen(p)

    def guard_base(self, k):
        """Knees bent, one foot ahead, chest a little forward."""
        a = self.sample("Idle_Shield_Loop", k)
        p = a.mix(self.sample("Idle_Loop", 0), 0.22)
        p.hip[2] -= 0.035
        feet = a.mix(self.sample("Idle_Loop", 0), 0.22)
        self.plant(p, feet)
        p.lean(9, 0, 0)
        p = self.look(p, 2, 0)
        return p

    def ready_arms(self, p, bob=0.0):
        self.arm(p, "r", (-0.3 - self.spread * 0.006, -0.42, -0.5 + bob), (0.12, -0.62, 0.8))
        self.arm(p, "l", (0.2 + self.spread * 0.005, -0.5, -0.38 + bob), (0.35, -0.3, 1))
        return p

    def ready(self, t, kind=""):
        a = 2 * math.pi * t
        base = self.guard
        p = base.copy()
        p.hip = p.hip + (0.008 * math.sin(a), 0, -0.012 + 0.012 * math.cos(2 * a))
        p.lean(1.5 * math.sin(2 * a), 0, 1.5 * math.sin(a))
        self.plant(p, base)
        p = self.look(p, 2, 0)
        if kind == "bow":
            self.arm(p, "l", (0.3, -0.5, -0.55 + 0.012 * math.sin(2 * a)), (0.25, -0.5, 1))
            self.arm(p, "r", (0.0, -0.42, -0.62 + 0.012 * math.sin(2 * a)), (0.6, -0.3, 0.6))
            return p
        return self.ready_arms(p, 0.012 * math.sin(2 * a))

    def keys(self, t, *keys):
        """Moves through poses given as (time, pose, easing into it)."""
        for (t0, a, _), (t1, b, ease) in zip(keys[:-1], keys[1:]):
            if t <= t1:
                return a.mix(b, ease((t - t0) / (t1 - t0)))
        return keys[-1][1].copy()

    # Loops.
    def idle(self, t, kind=""):
        p = self.idle_base(t)
        a = 2 * math.pi * t
        p = self.look(p, -1 + 1.5 * math.sin(a), 4 * math.sin(a + 0.6), 0.5)
        if kind == "bow":
            return self.hold_bow(p, (0.17, -0.34, -0.82 + 0.006 * math.sin(a)))
        if kind == "free":
            return p
        return self.hold(p, (-0.2, -0.5, -0.64 + 0.008 * math.sin(a)))

    def gait(self, t, name, kind=""):
        p = self.widen(self.sample(name, t))
        a = 4 * math.pi * t
        bob = 0.018 * math.sin(a)
        p = self.look(p, 2, 0, 0.6)
        if kind == "bow":
            return self.hold_bow(p, (0.2, -0.3, -0.78 + bob), (0.12, -0.6, 1))
        if kind == "free":
            return p
        out = self.hold(p, (-0.24, -0.4 + 0.06 * math.sin(a / 2), -0.62 + bob), (-0.15, -0.55, 0.9))
        return out

    def walk(self, t, kind=""):
        return self.gait(t, "Walk_Loop", kind)

    def run(self, t, kind=""):
        return self.gait(t, "Jog_Fwd_Loop", kind)

    def talk(self, t, kind=""):
        p = self.widen(self.sample("Idle_Talking_Loop", t))
        a = 2 * math.pi * t
        if kind == "bow":
            return self.hold_bow(p)
        if kind == "free":
            return p
        return self.hold(p, (-0.2, -0.52, -0.62 + 0.012 * math.sin(2 * a)))

    def rest_(self, t, kind=""):
        a = 2 * math.pi * t
        p = self.stand.copy()
        breath = math.sin(a)
        thick = self.seat()
        p.hip = np.array([0, 0.12, thick])
        p.turn("pelvis", (X, -16))
        p.lean(34 + 1.4 * breath, 0, -3)
        _, spots = p.world()
        leg = np.linalg.norm(self.rest.offset["calf_l"]) + np.linalg.norm(self.rest.offset["foot_l"])
        floor = self.rest.offset["pelvis"][2] * 0 + self.ankle()
        # One knee up, the other leg folded in front.
        p.limb("leg", "r", spots["thigh_r"] * (1, 1, 0) + (-0.06, -0.62 * leg, floor), (-0.25, -0.2, 1))
        p.limb("leg", "l", spots["thigh_l"] * (1, 1, 0) + (-0.1, -0.4 * leg, floor * 0.8), (1, -0.35, 0.28))
        for s, yaw, roll in (("r", -8, 0), ("l", -62, 38)):
            foot = spin(Z, yaw) @ spin(Y, roll) @ self.flat(s)
            p.face("foot_" + s, foot)
            p.local["ball_" + s] = self.stand.local["ball_" + s]
        p = self.look(p, 13 + 2 * breath, 5 * math.sin(a), 0.8)
        turns, spots = p.world()
        knee_r, knee_l = spots["calf_r"], spots["calf_l"]
        hand = self.palm()
        p.limb("arm", "r", knee_r + (0.0, 0.02, 0.075 * hand), (-0.8, 0.5, -0.3))
        if kind == "free":
            p.hand("r", (0.6, -0.1, 0.3), (0.2, -0.7, -0.75))
        else:
            p.hand("r", (-0.1, 0.12, 1), (0.1, -1, -0.15))
        p.limb("arm", "l", knee_l + (-0.05, 0.02, 0.07 * hand), (0.9, 0.5, -0.1))
        p.hand("l", (-0.7, 0.1, 0.3), (0.25, -0.7, -0.6))
        return p

    def flat(self, s):
        turns, _ = self.stand.world()
        return turns["foot_" + s]

    def ankle(self):
        _, spots = self.stand.world()
        return spots["foot_l"][2]

    def seat(self):
        """How high the hips are when sitting on the floor."""
        k = self.person.weights[:, INDEX["pelvis"]] > 0.4
        co = self.person.co[k]
        return (self.person.at["pelvis"][2] - co[:, 2].min()) / self.size * 0.8

    # Fights.
    def swing_(self, t, kind=""):
        g = self.ready(0)
        w = self.spread * 0.006
        up = self.pose(hip=(-0.03, 0.05, -0.02), lean=(-7, -4, -26), turn=-14, head=(2, 0), r=((-0.5 - w, 0.22, 0.5), (-0.25, 0.75, 0.75), (-0.1, 0.2, 1), (-0.8, 0.5, -0.4)), l=((0.12, -0.72, -0.05), (0.4, -0.3, 1)))
        hit = self.pose(hip=(0.03, -0.15, -0.09), lean=(17, 3, 20), turn=14, head=(4, 0), r=((0.12, -0.92, -0.12), (0.42, -0.9, 0.15), (0.3, -0.75, -0.6), (-0.7, 0.2, -0.7)), l=((0.45 + w, 0.1, -0.62), (0.5, -0.6, 0.6)))
        low = self.pose(hip=(0.05, -0.14, -0.12), lean=(24, 6, 36), turn=20, head=(6, 0), r=((0.62, -0.48, -0.55), (0.75, -0.1, -0.65), (0.75, -0.6, -0.4), (-0.5, -0.3, -0.8)), l=((0.55 + w, 0.35, -0.5), (0.5, -0.6, 0.6)))
        return self.keys(t, (0, g, None), (0.2, up, smooth), (0.27, up.mix(hit, 0.06), smooth), (0.45, hit, ease_in), (0.6, low, ease_out), (0.7, low, smooth), (1, g, smooth))

    def stab_(self, t, kind=""):
        g = self.ready(0)
        w = self.spread * 0.006
        back = self.pose(hip=(-0.02, 0.05, -0.05), lean=(3, 0, -24), turn=-12, head=(2, 0), r=((-0.28 - w, 0.2, -0.45), (0.1, -1, 0.12), (0.05, -0.35, -0.95), (-0.5, 1, 0.1)), l=((0.02, -0.75, -0.12), (0.4, -0.3, 1)))
        hit = self.pose(hip=(0.02, -0.21, -0.11), lean=(17, 0, 24), turn=16, head=(2, 0), r=((0.2, -0.95, -0.08), (0.08, -1, 0.1), (0.05, -0.5, -0.9), (-0.8, 0.2, -0.5)), l=((0.42 + w, 0.32, -0.45), (0.5, -0.4, 0.8)))
        return self.keys(t, (0, g, None), (0.2, back, smooth), (0.26, back, smooth), (0.4, hit, ease_in), (0.53, hit.mix(back, 0.06), ease_out), (1, g, smooth))

    def shoot_(self, t, kind=""):
        if kind == "gun":
            return self.gun(t)
        g = self.ready(0, "bow")

        def stance(draw, dip=0.0, raise_=1.0):
            p = self.guard.copy()
            p.hip = p.hip + (0, 0.02, 0.01)
            p.turn("pelvis", (Z, -42))
            p.lean(-7, 0, -34)
            _, spots = p.world()
            s = spots["upperarm_l"]
            goal = s + np.array([-0.02, -0.96, 0.02 - 0.55 * (1 - raise_)]) * self.reach
            p.limb("arm", "l", goal, (0.7, 0.1, -0.7))
            p.hand("l", (0.06, -0.12 * (1 - raise_), 1), (0, -1, 0.0))
            p = self.look(p, 1, 0, 0.95)
            _, spots = p.world()
            bow = spots["hand_l"]
            face = spots["Head"] + np.array([-0.075, -0.06, 0.02]) * self.head()
            string = bow + (0.0, 0.2, 0.0)
            p.limb("arm", "r", string + (face - string) * draw + (0, 0, -dip), (-0.75, 0.75, 0.25 + 0.2 * draw))
            p.hand("r", (0.25, 0, 1), (0.05, -1, 0.05))
            return self.plant(p, self.guard)

        nock, full = stance(0.0, 0.0, 0.75), stance(1.0)
        loose = stance(1.0)
        _, spots = loose.world()
        loose.limb("arm", "r", spots["hand_r"] + (-0.09, 0.15, 0.03), (-0.6, 0.9, 0.0))
        return self.keys(t, (0, g, None), (0.2, nock, smooth), (0.5, full, smooth), (0.6, full, smooth), (0.66, loose, ease_out), (0.8, loose, smooth), (1, g, smooth))

    def head(self):
        return 1.0 if self.person.spec["tall"] > 1.6 else 1.25

    def gun(self, t):
        g = self.ready(0)

        def aim(kick=0.0):
            p = self.guard.copy()
            p.turn("pelvis", (Z, 18))
            p.lean(5 - 9 * kick, 0, 14)
            p = self.look(p, 1 - 3 * kick, 0, 0.95)
            _, spots = p.world()
            goal = np.array([spots["Head"][0] * 0.3 + spots["upperarm_r"][0] * 0.55, spots["upperarm_r"][1] - 0.62 * self.reach, spots["Head"][2] - 0.07])
            goal = goal + (0, 0.09 * kick, 0.07 * kick)
            p.limb("arm", "r", goal, (-0.9, 0.3, -0.6))
            p.hand("r", (0, -0.1 + 0.5 * kick, 1), (0.05, -1, -0.05 + 0.4 * kick))
            p.limb("arm", "l", goal + (0.05, -0.12, 0.0), (0.9, 0.2, -0.7))
            p.hand("l", (-0.75, -0.2, 0.6), (-0.4, -0.8, 0.35))
            return self.plant(p, self.guard)

        return self.keys(t, (0, g, None), (0.32, aim(), smooth), (0.59, aim(), smooth), (0.66, aim(1), ease_out), (0.82, aim(), smooth), (1, g, smooth))

    def cast_(self, t, kind=""):
        g = self.ready(0)
        w = self.spread * 0.006
        pull = self.pose(hip=(-0.01, 0.06, -0.05), lean=(-9, 0, 26), turn=10, head=(-2, 0), r=((-0.45 - w, -0.4, 0.05), (-0.25, 0.1, 1)), l=((0.32 + w, 0.12, -0.35), (0.1, -0.5, 0.9), (0.1, -0.4, 0.9)))
        push = self.pose(hip=(0, -0.15, -0.05), lean=(13, 0, -20), turn=-14, head=(1, 0), r=((-0.52 - w, 0.02, 0.1), (-0.35, 0.05, 1)), l=((-0.05, -0.96, 0.12), (-0.55, 0.2, 0.8), (0.0, -0.45, 0.9), (0.6, 0.3, -0.8)))
        hold = self.pose(hip=(0, -0.14, -0.045), lean=(11, 0, -17), turn=-12, head=(0, 0), r=((-0.52 - w, 0.02, 0.13), (-0.35, 0.05, 1)), l=((-0.05, -0.94, 0.17), (-0.55, 0.2, 0.8), (0.0, -0.4, 0.95), (0.6, 0.3, -0.8)))
        out = self.keys(t, (0, g, None), (0.34, pull, smooth), (0.43, pull, smooth), (0.55, push, ease_in), (0.74, hold, ease_out), (1, g, smooth))
        k = smoothstep(0.15, 0.35, t) * smoothstep(0.95, 0.78, t)
        return out.fist("l", self.open, float(k))

    def raise__(self, t, kind=""):
        g = self.ready(0)
        w = self.spread * 0.006
        dip = self.pose(hip=(0, 0.02, -0.1), lean=(15, 0, 0), head=(8, 0), r=((-0.2 - w, -0.6, -0.3), (0, -0.15, 1)), l=((0.22 + w, -0.55, -0.45), (-0.4, -0.3, 0.9), (0, -0.6, 0.6)))
        high = self.pose(hip=(0, -0.02, 0.03), lean=(-13, 0, 0), head=(-14, 0), r=((-0.24 - w, -0.32, 0.86), (-0.06, -0.08, 1), (-0.1, -0.35, 1), (-1, 0.1, -0.1)), l=((0.6 + w, -0.42, 0.42), (-0.6, -0.4, 0.35), (0.35, -0.3, 1), (0.6, 0.4, -0.9)))
        hold = self.pose(hip=(0, -0.02, 0.025), lean=(-11, 0, 0), head=(-12, 0), r=((-0.24 - w, -0.34, 0.83), (-0.06, -0.08, 1), (-0.1, -0.35, 1), (-1, 0.1, -0.1)), l=((0.6 + w, -0.44, 0.38), (-0.6, -0.4, 0.35), (0.35, -0.3, 1), (0.6, 0.4, -0.9)))
        out = self.keys(t, (0, g, None), (0.2, dip, smooth), (0.46, high, smooth), (0.72, hold, smooth), (1, g, smooth))
        k = smoothstep(0.15, 0.35, t) * smoothstep(0.95, 0.78, t)
        return out.fist("l", self.open, float(k))

    def leap_(self, t, kind=""):
        g = self.ready(0)
        crouch = self.pose(hip=(0, 0.03, -0.19), lean=(28, 0, -8), head=(-6, 0))
        self.both(crouch, (-0.25, -0.42, -0.68), (-0.5, 0.35, 0.75), (-0.1, -0.7, -0.5))
        leg = np.linalg.norm(self.rest.offset["calf_l"]) + np.linalg.norm(self.rest.offset["foot_l"])
        fly = self.pose(hip=(0, -0.02, 0.24), lean=(-20, 0, 0), head=(2, 0), tuck=(((0.13, -0.18, -0.72 * leg), (0.15, -1, 0.2)), ((-0.13, 0.3, -0.78 * leg), (-0.15, -1, 0.1))))
        self.both(fly, (-0.05, 0.08, 0.92), (0, 0.96, 0.3), (0, 0.35, 1), pole_r=(-1, -0.4, 0.1), pole_l=(1, -0.4, 0.1))
        chop = self.pose(hip=(0, -0.16, -0.22), lean=(38, 0, 0), head=(4, 0))
        self.both(chop, (0.0, -0.84, -0.42), (0, -0.96, -0.22), (0, -0.4, -0.95), pole_r=(-1, 0.2, -0.3), pole_l=(1, 0.2, -0.3))
        sunk = self.pose(hip=(0, -0.16, -0.27), lean=(46, 0, 0), head=(8, 0))
        self.both(sunk, (0.0, -0.74, -0.58), (0, -0.9, -0.42), (0, -0.4, -0.95), pole_r=(-1, 0.2, -0.3), pole_l=(1, 0.2, -0.3))
        return self.keys(t, (0, g, None), (0.18, crouch, smooth), (0.42, fly, ease_out), (0.49, fly, smooth), (0.6, chop, ease_in), (0.68, sunk, ease_out), (0.8, sunk, smooth), (1, g, smooth))

    def hurt_(self, t, kind=""):
        g = self.ready(0, kind)
        w = self.spread * 0.006
        hit = self.pose(hip=(0.01, 0.11, -0.05), lean=(-15, 5, 22), turn=8, head=(-15, 12), r=((-0.5 - w, -0.42, -0.42), (-0.2, -0.4, 1)), l=((0.42 + w, -0.42, -0.1), (0.2, 0.1, 1)))
        fold = self.pose(hip=(0, 0.09, -0.08), lean=(13, 3, 10), turn=4, head=(10, 5), r=((-0.4 - w, -0.45, -0.52), (-0.1, -0.5, 0.9)), l=((0.08, -0.5, -0.42), (0.4, 0, 1)))
        return self.keys(t, (0, g, None), (0.24, hit, ease_out), (0.55, fold, smooth), (1, g, smooth))

    def dodge_(self, t, kind=""):
        g = self.ready(0, kind)
        w = self.spread * 0.006
        away = self.pose(hip=(0.2, 0.13, -0.17), lean=(-6, 24, 16), turn=10, head=(0, 0), r=((-0.45 - w, -0.45, -0.3), (-0.3, -0.4, 0.9)), l=((0.55 + w, -0.25, -0.35), (0.2, -0.2, 1)))
        return self.keys(t, (0, g, None), (0.36, away, ease_out), (0.52, away, smooth), (1, g, smooth))

    def fall_(self, t, kind=""):
        # The library takes 2.4 seconds. Its falling part fits into one.
        frame_ = np.interp(t, [0, 0.12, 0.85, 1], [3, 9, 40, 46])
        p = Pose.sample(self.library, "Death01", frame_)
        g = self.ready(0, kind)
        return g.mix(p, float(smoothstep(0, 0.16, t)))

    def ground(self, p, fly=False):
        """Rests the body on the floor, whatever its build."""
        co = posed(p, self.skeleton, self.co, self.w, self.size)
        low = np.partition(co[:, 2], 6)[6]
        if not fly or low < 0.004:
            p.hip = p.hip - (0, 0, (low - 0.004) / self.size)
        return p

    def clip(self, name, kind=""):
        """Rotations of all bones and places of the hips, frame by frame."""
        make = getattr(self, {"raise": "raise__", "rest": "rest_"}.get(name) or (name if name in ("idle", "ready", "walk", "run", "talk") else name + "_"))
        long = LENGTHS["raise_" if name == "raise" else name]
        n = max(2, round(long * SLOW.get(name, RATE)))
        times = np.linspace(0, 1, n + 1)
        loop = name in ("idle", "ready", "walk", "run", "talk", "rest")
        out = []
        for t in times:
            t = 0.0 if loop and t == 1 else float(t)
            p = make(t, kind) if kind else make(t)
            if name == "leap":
                p = self.ground(p, 0.2 < t < 0.6)
            else:
                p = self.ground(p, name == "run")
            out.append(p)
        spots = np.array([p.hip * self.size for p in out])
        turns = {b: np.array([p.local[b] for p in out]) for b in out[0].local}
        for q in turns.values():
            for i in range(1, len(q)):
                if np.dot(q[i], q[i - 1]) < 0:
                    q[i] = -q[i]
        return times * long, spots, turns


    def fingers(self, curl, thumb):
        """Hands that close by some angles at the three joints of each finger."""
        p = self.stand.copy()
        for s in SIDES:
            k = 1 if s == "l" else -1
            for f in (*FINGERS, "thumb"):
                for j in ("_01_", "_02_", "_03_"):
                    b = f + j + s
                    up = self.library.axes[PARENT[b]]
                    p.local[b] = quat(up.T @ self.library.axes[b])
            offset = self.rest.offset
            turns, _ = p.world()
            hand = turns["hand_" + s]
            go = unit(hand @ offset["middle_01_" + s])
            across = unit(hand @ (offset["pinky_01_" + s] - offset["index_01_" + s]))
            palm = unit(np.cross(go, across)) * k
            thumb_side = unit(hand @ offset["thumb_01_" + s])
            axis = unit(np.cross(go, palm))
            for i, f in enumerate(FINGERS):
                for j, a in zip(("_01_", "_02_", "_03_"), curl):
                    p.turn(f + j + s, (axis, a + 3 * i))
            p.turn("thumb_01_" + s, (go * k, thumb[0]), (axis, thumb[1]))
            p.turn("thumb_02_" + s, (axis, thumb[2]))
            p.turn("thumb_03_" + s, (axis, thumb[3]))
        return p


# What each hero can hold decides which versions of a clip it needs.
def clips_of(who):
    if who not in ("orc", "troll", "elf", "smith", "sage", "gnome"):
        return [("idle", ""), ("idle", "free"), ("talk", ""), ("talk", "free")]
    out = [(n, k) for n in ("idle", "walk", "run", "talk", "rest") for k in ("", "free")]
    out += [(n, "") for n in ("ready", "swing", "stab", "cast", "raise", "leap", "hurt", "dodge", "fall")]
    if who == "elf":
        out += [(n, "bow") for n in ("idle", "ready", "walk", "run", "talk", "hurt", "dodge", "fall")] + [("shoot", ""), ("shoot", "gun")]
    else:
        out.append(("shoot", ""))
    return out


STILL = {b for b in BONES if b.split("_")[0] in (*FINGERS, "thumb", "eye", "lid", "jaw")}
