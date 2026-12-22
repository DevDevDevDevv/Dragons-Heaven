"""mx_pilot.py : getting a person into a machine. A Script is a timeline of contacts: where each foot and hand is planted and from when to
when, and where the hips are. Between contacts a limb swings in an arc; every frame is then solved with the character's own two-bone IK.
Everything is in the machine's space, metres and seconds. The machine's own moves (canopy, ladder ...) sit on the same clock."""
import numpy as np
from av_rig import J, HX, PALM, hp
import av_anim as A
from av_anim import Pose, X, Y, Z, rot, frame, slerp
from ck import v3, unit
import mechpose as mp
FPS = 30
ANK = J['foot']
MID = v3(.115, -.030, 0)                                         # the spot under the foot that is planted on things
FIST = hp(.078, .004, .034) - J['hand']
SIDE = dict(l=1, r=-1)
sm = lambda t: t * t * (3 - 2 * t)


def grip(S, axis, palm):
    """hand closed round a bar: axis = the bar, from little finger to thumb; palm = where the palm faces"""
    m = v3(SIDE[S], 1, 1)
    axis = unit(np.asarray(axis, float))
    palm = np.asarray(palm, float)
    palm = unit(palm - axis * np.dot(palm, axis))
    d = np.cross(axis, palm) * SIDE[S]                           # along the hand, from the wrist to the knuckles
    a0, p0 = HX * m, PALM * m
    F = frame(d, palm) @ frame(a0, p0).T
    return F


class Track:
    """values with smooth, overshoot-free passage between keys"""

    def __init__(self, v):
        self.k = [(0., np.atleast_1d(np.asarray(v, float)))]

    def add(self, t, v):
        v = np.atleast_1d(np.asarray(v, float))
        self.k = [q for q in self.k if q[0] < t - 1e-6] + [(t, v)]

    def hold(self, t):
        self.add(t, self.k[-1][1])

    def __call__(self, t):
        K = self.k
        if t <= K[0][0]:
            return K[0][1]
        if t >= K[-1][0]:
            return K[-1][1]
        T_ = np.array([q[0] for q in K])
        i = int(np.searchsorted(T_, t, 'right') - 1)
        V = [q[1] for q in K]

        def slope(j):
            if j == 0 or j == len(K) - 1:
                return np.zeros_like(V[0])
            a, b = (V[j] - V[j - 1]) / (T_[j] - T_[j - 1]), (V[j + 1] - V[j]) / (T_[j + 1] - T_[j])
            return np.where(a * b > 0, 2 * a * b / np.where(np.abs(a + b) < 1e-9, 1., a + b), 0.)
        h = T_[i + 1] - T_[i]
        s = (t - T_[i]) / h
        a, b = V[i], V[i + 1]
        return (2 * s ** 3 - 3 * s * s + 1) * a + (s ** 3 - 2 * s * s + s) * h * slope(i) + (3 * s * s - 2 * s ** 3) * b + (s ** 3 - s * s) * h * slope(i + 1)


class Script:
    def __init__(self, at, heading, ground=0.):
        """standing at a point of the ground. heading 0 looks ahead (-Y), 180 looks at the machine's face, + turns to her left"""
        self.t = 0.
        self.ground = ground
        hip = v3(at[0], at[1], ground + .925)
        self.hip, self.yaw, self.bend, self.look, self.seat = Track(hip), Track(heading), Track(0), Track((0, 0)), Track(0)
        self.F, self.H = {}, {}
        for S, s in SIDE.items():
            p = v3(at[0], at[1], ground) + Z(heading) @ v3(.10 * s, 0, 0)
            self.F[S] = [dict(a=0., b=None, p=p, R=Z(heading + 7 * s), arc=v3(0, 0, .1), roll=0)]
            self.H[S] = [dict(a=0., b=None, p=None, R=None, arc=v3(0, 0, 0))]
        self.mech = {}                                           # bone -> [(t, pose)]
        self.marks = []
        self.pole = {}
        self.carriers, self.t_on = (), None                      # bones whose travel carries whoever is aboard, and since when she is
        self.heads = None                                        # {bone: its head}: set this when the carriers turn as well as travel

    # ---- the machine
    def move(self, bone, pose, dur, at=None):
        t = self.t if at is None else at
        L = self.mech.setdefault(bone, [(0., (0,) * 6)])
        q = lambda p: tuple(float(x) for x in tuple(p) + (0,) * (6 - len(p)))
        if L[-1][0] < t - 1e-6:
            L.append((t, L[-1][1]))
        L.append((t + dur, q(pose)))

    def _bone(self, b, t):
        """a machine bone's pose at a time"""
        L = self.mech.get(b)
        if not L:
            return np.zeros(6)
        i = max(sum(q[0] <= t for q in L) - 1, 0)
        v = np.asarray(L[i][1], float)
        if i + 1 < len(L):
            v = v + (np.asarray(L[i + 1][1], float) - v) * sm(min(max((t - L[i][0]) / (L[i + 1][0] - L[i][0]), 0), 1))
        return v

    def base(self, t):
        """how far the lift has travelled from its place in the machine"""
        return sum((self._bone(b, t)[3:] for b in self.carriers), np.zeros(3))

    def carry(self, t):
        """where the machine has taken whatever rides on it: a 4 x 4 matrix, and how far it has turned about the upright"""
        if self.heads is None:
            return mp.T(*self.base(t)), 0.
        M, a = np.eye(4), 0.
        for b in self.carriers:
            q = self._bone(b, t)
            M, a = M @ mp.local(tuple(q), self.heads[b]), a + q[2]
        return M, a

    def aboard(self):
        """from now on her hips are given in the machine's own space and travel with the lift"""
        self.t_on = self.t
        M, a = self.carry(self.t)
        for tr, f in ((self.hip, lambda v: mp.xf(np.linalg.inv(M), v)), (self.yaw, lambda v: v - a)):
            tr.hold(self.t)
            v = f(tr.k[-1][1])
            tr.k += [(self.t + 1e-4, v), (self.t + 2e-4, v)]

    def mark(self, name, at=None):
        self.marks.append((self.t if at is None else at, name))

    def wait(self, d):
        self.t += d

    # ---- the pilot
    def body(self, hip=None, yaw=None, bend=None, look=None, dur=.6, at=None, seat=None):
        """the hips travel there during the next dur seconds"""
        t = self.t if at is None else at
        for tr, v in ((self.hip, hip), (self.yaw, yaw), (self.bend, bend), (self.look, look), (self.seat, seat)):
            if v is not None:
                if tr.k[-1][0] < t - 1e-6:
                    tr.hold(t)
                tr.add(t + dur, v)

    def foot(self, S, p, yaw=None, pitch=0., dur=.5, lift=.10, arc=None, at=None, roll=0., ride=False):
        t = self.t if at is None else at
        yaw = float(self.yaw.k[-1][1][0]) if yaw is None else yaw
        self.F[S][-1]['b'] = t
        self.F[S].append(dict(a=t + dur, b=None, p=np.asarray(p, float), R=Z(yaw + 7 * SIDE[S]) @ X(pitch), arc=v3(0, 0, lift) if arc is None else v3(*arc), roll=roll, ride=ride))

    def hand(self, S, p, axis=None, palm=None, dur=.5, arc=(0, 0, .04), at=None, ride=False):
        """p None lets the arm hang"""
        t = self.t if at is None else at
        self.H[S][-1]['b'] = t
        self.H[S].append(dict(a=t + dur, b=None, p=None if p is None else np.asarray(p, float), R=None if p is None else grip(S, axis, palm), arc=v3(*arc), ride=ride))

    def walk(self, to, speed=1.25, stand=True):
        """on the flat, straight to a point"""
        a, b = self.hip.k[-1][1][:2], np.asarray(to, float)[:2]
        d = b - a
        L = float(np.linalg.norm(d))
        if L < .05:
            return
        yaw = float(np.degrees(np.arctan2(d[0], -d[1])))
        y0 = float(self.yaw.k[-1][1][0])
        yaw = y0 + (yaw - y0 + 180) % 360 - 180
        n = max(2, int(np.ceil(L / .62)))
        dt = L / n / speed
        z = self.ground
        for tr in (self.hip, self.yaw):
            tr.hold(self.t)
        for i in range(n):
            S = 'lr'[i % 2]
            q = a + d * min((i + 1) / n, 1.)
            f = v3(*q, z) + Z(yaw) @ v3(.085 * SIDE[S], 0, 0)
            self.foot(S, f, yaw, 0, dt * .92, .085, at=self.t + i * dt, roll=24)
            self.yaw.add(self.t + (i + .8) * dt, yaw)
            self.hip.add(self.t + (i + .5) * dt, (*(a + d * (i + .15) / n), z + .915))
            self.hip.add(self.t + (i + 1.) * dt, (*(a + d * (i + .60) / n), z + .890))
        self.t += n * dt
        S = 'lr'[n % 2]
        if stand:
            self.foot(S, v3(*b, z) + Z(yaw) @ v3(.10 * SIDE[S], 0, 0), yaw, 0, .45, .05)
            self.hip.add(self.t + .5, (*b, z + .925))
            self.t += .5

    def turn(self, yaw, z=None, dur=.55, spread=.10):
        """on the spot, a step at a time"""
        y0 = float(self.yaw.k[-1][1][0])
        c = self.hip.k[-1][1]
        z = self.ground if z is None else z
        n = max(1, int(np.ceil(abs(yaw - y0) / 75)))
        for i in range(n):
            y = y0 + (yaw - y0) * (i + 1) / n
            S = 'l' if yaw > y0 else 'r'
            for S in (S, 'r' if S == 'l' else 'l'):
                self.foot(S, v3(c[0], c[1], z) + Z(y) @ v3(spread * SIDE[S], 0, 0), y, 0, dur * .5, .05)
                self.t += dur * .5
            self.yaw.add(self.t, y)

    def stairs(self, P, yaw=0., dt=.70, w=.085, rail=None, first='l', ahead=.30, bend=9):
        """up a flight, a foot to a tread. P: the middles of the treads, bottom to top, then places on the landing.
        rail = {'l': (a, b), 'r': (a, b)}: two ends of a hand rail each side, bottom end first; hands go up it one after the other"""
        P = [np.asarray(p, float) for p in P]
        side, fwd = Z(yaw) @ v3(1, 0, 0), Z(yaw) @ v3(0, -1, 0)
        q0 = v3(*self.hip.k[-1][1][:2], self.ground)
        Q = [q0, q0] + P
        for tr in (self.hip, self.yaw):
            tr.hold(self.t)
        self.body(bend=bend, look=(0, -8), dur=.6)

        def hold(S, hip, at, d):
            a, b = (np.asarray(v, float) for v in rail[S])
            u = unit(b - a)
            k = float(np.dot(hip + fwd * ahead - a, fwd) / np.dot(u, fwd))
            old = self.H[S][-1]['p']
            if np.dot(hip - b, fwd) > .10:                       # past the end of it: let go
                if old is not None:
                    self.hand(S, None, dur=d, at=at)
                return
            k = min(max(k, .04), np.linalg.norm(b - a) - .04)
            p = a + u * k
            if old is not None and np.linalg.norm(old - p) < .03:
                return
            sh = hip + v3(0, 0, .46) + side * .17 * SIDE[S]
            if np.linalg.norm(p - sh) > .60:                     # not within reach yet
                return
            self.hand(S, p, u, side * -SIDE[S] * .35 + v3(0, 0, -1), d, (0, 0, .06), at=at)
        for i, p in enumerate(P):
            S = first if i % 2 == 0 else ('r' if first == 'l' else 'l')
            O = 'r' if S == 'l' else 'l'
            sup, trail = Q[i + 1], Q[i]
            rise = p[2] - trail[2]
            t = self.t
            self.foot(S, p + side * w * SIDE[S], yaw, 0, dt * .74, arc=tuple(-fwd * .28 * rise + v3(0, 0, .05 + .24 * rise)), at=t, roll=10)
            h1 = v3(*(sup + (p - sup) * .42)[:2], sup[2] + .895)
            h2 = v3(*(sup + (p - sup) * .72)[:2], min(sup[2] + .925, p[2] + .895))
            self.hip.add(t + dt * .74, h1)
            self.hip.add(t + dt, h2)
            if rail is not None:
                hold(O, h1, t + dt * .12, dt * .62)
            self.t += dt
        S = first if len(P) % 2 == 0 else ('r' if first == 'l' else 'l')
        self.foot(S, P[-1] + side * w * SIDE[S], yaw, 0, .45, .05)
        self.hip.add(self.t + .5, v3(*P[-1][:2], P[-1][2] + .925))
        self.body(bend=0, look=(0, 0), dur=.5)
        self.t += .5

    def climb(self, rungs, z0, z1, face=180., out=.36, w=.12, first='l', dt=.62, reach=1.18, extra=None):
        """hand over hand. rungs: list of points in the middle of each rung, bottom to top; feet go from z0 up to the rungs below z1.
        extra = {'l': [(point, axis, palm), ...], 'r': ...}: handholds above the last rung"""
        R_ = [np.asarray(r, float) for r in rungs]
        zz = np.array([r[2] for r in R_])
        back = Z(face) @ v3(0, 1, 0)                             # from the ladder towards the climber
        side = Z(face) @ v3(1, 0, 0)
        fwd = -back
        n = int((zz < z1).sum())
        near = lambda z: int(np.argmin(np.abs(zz - z)))
        S, O = first, 'r' if first == 'l' else 'l'

        def put(S, i, dt_, at):
            self.foot(S, R_[i] + side * w * SIDE[S] + back * .02 + v3(0, 0, .014), face, 6, dt_, arc=tuple(back * .10 + v3(0, 0, .05)), at=at)

        def hold(S, z, dt_, at):
            i = near(z)
            for q, ax, pl in (extra or {}).get(S, ()):
                if abs(q[2] - z) < abs(zz[i] - z):
                    j = min((extra or {})[S], key=lambda e: abs(e[0][2] - z))
                    if self.H[S][-1]['p'] is not None and np.linalg.norm(self.H[S][-1]['p'] - j[0]) < .02:
                        return
                    self.hand(S, j[0], j[1], j[2], dt_, tuple(back * .07 + v3(0, 0, .04)), at=at)
                    return
            if self.H[S][-1]['p'] is not None and abs(self.H[S][-1]['p'][2] - zz[i]) < .02:
                return
            self.hand(S, R_[i] + side * (w + .03) * SIDE[S], side * -SIDE[S], fwd * .8 + v3(0, 0, -.6), dt_, tuple(back * .07 + v3(0, 0, .03)), at=at)
        self.yaw.add(self.t, face)
        # hands first
        base = R_[0] * [1, 1, 0]
        hold(S, z0 + 1.50, .55, self.t)
        hold(O, z0 + 1.50 + .30, .55, self.t + .25)
        self.body(hip=base + back * (out + .04) + v3(0, 0, z0 + .90), bend=6, look=(0, -14), dur=.7)
        self.t += .8
        for i in range(n):
            f, h = (S, O) if i % 2 == 0 else (O, S)
            put(f, i, dt * .62, self.t)
            if i:
                hold(h, zz[i] + reach + .30, dt * .60, self.t + dt * .10)
            hz = zz[i] + .78 - .13
            self.hip.add(self.t + dt, base + back * out + side * .025 * SIDE[f] + v3(0, 0, hz))
            self.t += dt
        return n

    # ---- evaluation
    def _limb(self, L, t):
        for i, c in enumerate(L):
            if c['b'] is None or t <= c['b']:
                if t >= c['a'] or i == 0:
                    return c, c, 0.
                o = L[i - 1]
                return o, c, (t - o['b']) / max(c['a'] - o['b'], 1e-6)
        return L[-1], L[-1], 0.

    def pose(self, t):
        p = Pose()
        hip, yaw, bend, look, seat = self.hip(t), float(self.yaw(t)[0]), float(self.bend(t)[0]), self.look(t), float(self.seat(t)[0])
        M_, a_ = self.carry(t)
        if self.t_on is not None and t > self.t_on + 5e-5:
            hip, yaw = mp.xf(M_, hip), yaw + a_
        at_ = lambda c: mp.xf(M_, c['p']) if c.get('ride') else c['p']
        rt_ = lambda c: M_[:3, :3] @ c['R'] if c.get('ride') else c['R']
        G = Z(yaw)
        p.Q['root'], p.off['root'] = G, v3(hip[0], hip[1], 0)
        p.off['pelvis'] = v3(0, 0, hip[2]) - J['pelvis'] + v3(0, .0, 0)
        br = np.sin(t * 1.9) * .5
        p.turn('pelvis', X(bend * .35 - 9 * seat))
        p.turn('spine_01', X(bend * .25 + 3 * seat))
        p.turn('spine_02', X(bend * .22 + 4 * seat + .4 * br))
        p.turn('spine_03', X(bend * .18 + 4 * seat + .6 * br) @ Z(look[0] * .15))
        p.turn('neck_01', X(-bend * .3 + look[1] * .4) @ Z(look[0] * .35))
        p.turn('head', X(-bend * .35 + look[1] * .6 - 2 * seat) @ Z(look[0] * .5))
        warn = []
        sw = {}
        for S, s in SIDE.items():
            a, b, k = self._limb(self.F[S], t)
            e = sm(np.clip(k, 0, 1))
            q = at_(a) + (at_(b) - at_(a)) * e + (b['arc'] if a is not b else v3(0, 0, 0)) * np.sin(np.pi * np.clip(k, 0, 1))
            R = slerp(rt_(a), rt_(b), e)
            if b.get('roll') and a is not b:
                R = R @ X(b['roll'] * np.sin(2 * np.pi * k) * (1 if k < .5 else .7))
            ank = q + R @ ((ANK - MID) * [s, 1, 1])
            _, o = p.world('thigh_' + S)
            reach = .925 - .092
            if np.linalg.norm(ank - o) > reach * 1.035:
                warn.append(f'foot_{S} {np.linalg.norm(ank - o) - reach:.2f}')
            pole = self.pole.get('knee', v3(.30, -1, .25))
            p.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, ank, G @ (pole * [s, 1, 1]), R)
            sw[S] = float(np.dot(G.T @ (q - hip), v3(0, -1, 0)))
        for S, s in SIDE.items():
            m = v3(s, 1, 1)
            O_ = 'r' if S == 'l' else 'l'
            # hanging arm, swinging against the legs
            hang = hip + G @ v3(.255 * s, -.04 - .55 * np.clip(sw[O_], -.4, .4) * (1 - seat), -.02 + .10 * abs(sw[O_])) + G @ X(bend * .8) @ v3(0, 0, .0)
            Rh = G @ grip(S, (0, -1, .1), (-s, 0, 0))
            a, b, k = self._limb(self.H[S], t)
            e = sm(np.clip(k, 0, 1))
            pa, Ra = (hang, Rh) if a['p'] is None else (at_(a), rt_(a))
            pb, Rb = (hang, Rh) if b['p'] is None else (at_(b), rt_(b))
            q = pa + (pb - pa) * e + (b['arc'] if a is not b else v3(0, 0, 0)) * np.sin(np.pi * np.clip(k, 0, 1))
            R = slerp(Ra, Rb, e)
            held = (0 if a['p'] is None else 1) * (1 - e) + (0 if b['p'] is None else 1) * e
            open_ = np.sin(np.pi * np.clip(k, 0, 1)) if a is not b else 0
            wr = q - R @ (FIST * m)
            p.turn('clavicle_' + S, Y(-s * (6 if wr[2] > hip[2] + .75 else 0)))
            _, o = p.world('upperarm_' + S)
            la = np.linalg.norm(J['lowerarm'] - J['upperarm']) + np.linalg.norm(J['hand'] - J['lowerarm'])
            far = np.linalg.norm(wr - o) - la * .96
            if far > 0:                                          # reach from the shoulder: the collarbone swings towards the hold
                Gc, c0 = p.world('clavicle_' + S)
                u, w = unit(o - c0), unit(wr - c0)
                ax = np.cross(u, w)
                if np.linalg.norm(ax) > .05:
                    p.Q['clavicle_' + S] = p.world(A.PAR['clavicle_' + S])[0].T @ rot(ax, min(far / .136 * 57 * .8, 30.)) @ Gc
                    _, o = p.world('upperarm_' + S)
            if a['p'] is not None and a is b and np.linalg.norm(wr - o) > la * 1.02:
                warn.append(f'hand_{S} {np.linalg.norm(wr - o) - la:.2f}')
            pole = G @ (v3(.75, .35, -.70) * m) if held > .5 else G @ v3(.25 * s, 1, -.2)
            p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, wr, pole, R)
            c = held * (1 - .6 * open_)
            p.fingers(S, 14 + 42 * c, 8 + 36 * c)
        # cloth: tails and tabard give way to the legs
        A.drape(p)
        self.cloth(p, G, seat)
        return p, warn

    def cloth(self, p, G, seat):
        """drape() thinks she looks ahead: measure the thighs in her own frame instead"""
        for n in ('tail_l_01', 'tail_l_02', 'tail_r_01', 'tail_r_02', 'tabard_01'):
            p.Q.pop(n, None)
        for S in 'lr':
            d = G.T @ (p.world('calf_' + S)[1] - p.world('thigh_' + S)[1])
            a = np.degrees(np.arctan2(d[1], -d[2]))              # + leg behind, - knee raised ahead
            e = G.T @ (p.world('foot_' + S)[1] - p.world('calf_' + S)[1])
            b = np.degrees(np.arctan2(e[1], -e[2]))
            p.turn('tail_' + S + '_01', X(max(a, 0) * .9 + 2 - 62 * seat))
            p.turn('tail_' + S + '_02', X(np.clip(b - max(a, 0), 0, 60) * .35 * (1 - seat) - 10 * seat))
            if S == 'l':
                p.turn('tabard_01', X(min(a, 0) * .85))
        p.turn('scarf_01', X(20 * seat))

    def length(self):
        return max([self.t] + [L[-1][0] for L in self.mech.values()])


class Exit:
    """the entry run backwards from its end to the foot of the ladder, then she turns and walks off"""

    def __init__(self, S, t_foot, away, ground_wait=.3):
        self.S, self.T, self.t0 = S, S.length(), t_foot
        h = S.hip(t_foot)
        w = Script(h[:2], float(S.yaw(t_foot)[0]), S.ground)
        w.wait(.35)
        y = float(S.yaw(t_foot)[0])
        w.turn(y - 150)
        w.walk(away)
        w.wait(.3)
        self.w = w
        self.cut = self.T - t_foot
        self.mech = {b: sorted((self.T - t, q) for t, q in L) for b, L in S.mech.items()}
        self.marks = []

    def retime(self, late):
        """machine moves that belong after she has left the ladder start no earlier than that"""
        return self

    def pose(self, t):
        if t <= self.cut:
            return self.S.pose(self.T - t)
        k = min((t - self.cut) / .35, 1.)
        a, b = self.S.pose(self.t0)[0], self.w.pose(t - self.cut)
        return (a.mix(b[0], sm(k)) if k < 1 else b[0]), b[1]

    def length(self):
        return max(self.T, self.cut + self.w.length())
