"""Avocet: movement. Poses are written as turns about the model's own axes at rest (X to her left, -Y ahead, Z up), feet and hands
are placed with two-bone IK. clips() bakes every clip onto an armature; the same poses serve previews, Unreal and the speeder's seat.
Hair, scarf and coat tails are left at rest: the game moves them with springs."""
import numpy as np
import av_rig as RG
from av_rig import J, HX, PALM, FINGERS
from ck import v3, unit, sm
pi, TAU = np.pi, np.pi * 2
FPS = 30
_B = RG.bones()
NAMES = [b[0] for b in _B]
HEAD = {b[0]: np.asarray(b[1], float) for b in _B}
PAR = {b[0]: b[3] for b in _B}


def rot(axis, deg):
    a = unit(np.asarray(axis, float))
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


X = lambda d: rot((1, 0, 0), d)                       # + nods forward, swings a hanging limb back
Y = lambda d: rot((0, 1, 0), d)                       # + lowers her left side
Z = lambda d: rot((0, 0, 1), d)                       # + turns to her left
wave = lambda p, k=1., s=0.: np.cos(TAU * (p * k - s))


def frame(a, b):
    """orthonormal frame with its first axis along a, second towards b"""
    a = unit(a)
    b = unit(b - a * np.dot(a, b))
    return np.stack([a, b, np.cross(a, b)], 1)


class Pose:
    def __init__(self):
        self.Q, self.off = {}, {}

    def turn(self, n, R):
        self.Q[n] = R @ self.Q.get(n, np.eye(3))
        return self

    def both(self, n, f):
        """f(s) gives the turn for the left (+1) and right (-1) side"""
        self.turn(n + '_l', f(1))
        self.turn(n + '_r', f(-1))

    def world(self, n):
        """turn and place of a bone in the posed figure"""
        if n is None:
            return np.eye(3), np.zeros(3)
        p = PAR[n]
        G, o = self.world(p)
        h = HEAD[n] - (HEAD[p] if p else 0)
        return G @ self.Q.get(n, np.eye(3)), o + G @ h + G @ np.asarray(self.off.get(n, (0, 0, 0)), float)

    def ik(self, a, b, c, at, pole, G_c=None):
        """bring the joint c to `at`, the middle joint towards pole; optionally face the end bone this way"""
        Gp, _ = self.world(PAR[a])
        _, o = self.world(a)
        u, w = HEAD[b] - HEAD[a], HEAD[c] - HEAD[b]
        la, lb = np.linalg.norm(u), np.linalg.norm(w)
        d = np.asarray(at, float) - o
        L = np.clip(np.linalg.norm(d), abs(la - lb) * 1.05, (la + lb) * .9985)
        d = unit(d)
        ca = np.clip((la * la + L * L - lb * lb) / (2 * la * L), -1, 1)
        pole = np.asarray(pole, float)
        k = unit(pole - d * np.dot(pole, d))
        knee = o + (d * ca + k * np.sqrt(1 - ca * ca)) * la
        end = o + d * L
        rk = unit(HEAD[b] - (HEAD[a] + HEAD[c]) / 2)                  # the way the joint bends at rest
        rk = pole_rest(a) if np.linalg.norm(np.cross(rk, unit(u))) < .2 else rk
        Ga = frame(knee - o, k) @ frame(u, rk).T
        Gb = frame(end - knee, k) @ frame(w, rk).T
        self.Q[a], self.Q[b] = Gp.T @ Ga, Ga.T @ Gb
        if G_c is not None:
            self.Q[c] = Gb.T @ G_c
        return end

    def foot(self, S, y, lift=0., pitch=0., yaw=0., x=0., ground=0.):
        """foot set at y (ahead is negative) with its sole tilted: toes up below zero (on the heel), heel up above zero (on the ball)"""
        s = 1 if S == 'l' else -1
        m = v3(s, 1, 1)
        base = v3(x * s, y, lift + ground)
        R = Z(yaw * s) @ X(pitch)
        piv = (v3(.120, -.105, 0) if pitch > 0 else v3(.112, .070, 0)) * m
        ank = J['foot'] * m
        self.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, base + piv + R @ (ank - piv), Z(yaw * s) @ v3(.10 * s, -1, 0), R)
        if pitch > 0:                                           # toes stay flat while the heel comes up
            self.Q['ball_' + S] = X(-min(pitch, 42.) * (1. if lift < .02 else .5))

    def fingers(self, S, curl, thumb=0., spread=0.):
        s = 1 if S == 'l' else -1
        m = v3(s, 1, 1)
        ax = unit(np.cross(HX * m, PALM * m))
        curl = np.broadcast_to(curl, (4, 3)) if np.ndim(curl) else np.full((4, 3), curl) * [.9, 1.1, .7]
        for f, c in zip(FINGERS, curl):
            for i in range(3):
                self.Q[f'{f}_0{i + 1}_{S}'] = rot(ax, c[i])
        for i in range(3):
            self.Q[f'thumb_0{i + 1}_{S}'] = rot(ax, thumb * (.5, .8, .9)[i]) @ rot(HX * m, (-18. if i == 0 else 0) * s * min(thumb / 40, 1))

    def mix(self, o, k):
        """blend towards another pose"""
        r = Pose()
        for n in set(self.Q) | set(o.Q):
            r.Q[n] = slerp(self.Q.get(n, np.eye(3)), o.Q.get(n, np.eye(3)), k)
        for n in set(self.off) | set(o.off):
            r.off[n] = np.asarray(self.off.get(n, (0, 0, 0))) * (1 - k) + np.asarray(o.off.get(n, (0, 0, 0))) * k
        return r


def pole_rest(a):
    return v3(0, -1, 0) if a.startswith('thigh') else v3(0, 1, 0)


def slerp(A, B, k):
    R = A.T @ B
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    t = np.arccos(c)
    if t < 1e-5:
        return A
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return A @ rot(ax, np.degrees(t) * k) if np.linalg.norm(ax) > 1e-6 else (A if k < .5 else B)


def arms(p, low=26., out=(0, 0), swing=(0, 0), bend=(20, 20), turn=(0, 0), curl=16.):
    """relaxed arms: lowered from the A pose, swung ahead or back, elbows bent. Pairs are (left, right)"""
    for i, (S, s) in enumerate((('l', 1), ('r', -1))):
        p.turn('clavicle_' + S, Y(s * low * .16) @ X(swing[i] * .10))
        p.turn('upperarm_' + S, X(swing[i] * .9) @ Y(s * (low * .84 - out[i])))
        fa = J['hand'] - J['lowerarm']
        hinge = unit(np.cross(fa * [s, 1, 1], v3(0, -1, 0)))       # bending brings the hand ahead
        p.turn('lowerarm_' + S, rot(hinge, bend[i]))
        p.turn('lowerarm_' + S, np.eye(3))
        if turn[i]:
            p.Q['hand_' + S] = rot(fa * [s, 1, 1], turn[i] * s)
        p.fingers(S, curl, curl * .5)


# ------------------------------------------------------------------ clips: phase 0..1 -> Pose
def idle(t):
    """weight on the right leg, breathing, a slow look to either side"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = (-.026 + .004 * sway, .004, -.012 + .002 * br)
    p.turn('pelvis', Z(5) @ Y(2.6) @ X(1.))
    p.turn('spine_01', Y(-1.6 - .5 * sway) @ X(-1.5))
    p.turn('spine_02', Y(-1.6) @ X(-1.0 + .5 * br) @ Z(-2))
    p.turn('spine_03', X(-1.6 + .9 * br) @ Z(-2))
    p.turn('neck_01', X(2.5 - .5 * br) @ Z(1))
    look = 15 * (sm(.18, .28, t) - sm(.42, .52, t)) - 11 * (sm(.62, .70, t) - sm(.86, .96, t))
    p.turn('head', Z(look - 3) @ X(1.5 - .4 * br + 2 * np.sin(2 * TAU * t + 1)) @ Y(-2.5))
    p.foot('r', -.004, yaw=-8, x=-.004)
    p.foot('l', -.058, yaw=-16, x=.040)
    arms(p, 24 + .5 * br, out=(2, 3), swing=(-3 + .6 * br, 4 + .6 * br), bend=(22, 26), curl=20)
    return p


def idle_look(t):
    """reads the instruments on the left forearm, taps them, and looks up again"""
    a = idle(t)
    b = idle(t)
    k = sm(.06, .24, t) - sm(.76, .94, t)
    b.Q['spine_03'] = b.Q['spine_03'] @ X(4) @ Z(5)
    b.Q['neck_01'] = X(9) @ Z(5)
    b.Q['head'] = X(13) @ Z(9) @ Y(4)
    b.Q['clavicle_l'] = X(-5)
    bob = .004 * np.sin(TAU * 3 * t)
    at = v3(-.020, -.275, 1.185 + bob)
    b.ik('upperarm_l', 'lowerarm_l', 'hand_l', at, v3(.75, .10, -.75))
    G, _ = b.world('lowerarm_l')
    b.Q['hand_l'] = np.eye(3)
    up = G @ (-PALM)                                             # roll the forearm so that the instruments face her
    ax = G @ unit(J['hand'] - J['lowerarm'])
    want = v3(0, .55, .83)
    f = lambda q: unit(q - ax * np.dot(q, ax))
    ang = np.degrees(np.arctan2(np.dot(np.cross(f(up), f(want)), ax), np.dot(f(up), f(want))))
    b.Q['lowerarm_l'] = b.Q['lowerarm_l'] @ rot(J['hand'] - J['lowerarm'], np.clip(ang, -85, 85) * .8)
    b.fingers('l', 34, 24)
    tap = np.maximum(0, np.sin(TAU * (t * 9))) ** 3 * (sm(.34, .38, t) - sm(.60, .64, t))
    h = sm(.22, .34, t) - sm(.62, .74, t)
    c = idle(t)
    c.Q.update({n: q for n, q in b.Q.items() if not n.endswith('_r')})
    c.Q['clavicle_r'] = X(-4)
    d = unit(v3(.92, -.22, -.10))
    c.ik('upperarm_r', 'lowerarm_r', 'hand_r', v3(-.085, -.265, 1.262 - .014 * tap), v3(-.75, .10, -.75), frame(d, v3(.05, .10, -1.)) @ frame(HX * [-1, 1, 1], PALM * [-1, 1, 1]).T)
    c.fingers('r', np.array([[8, 12, 8], [44, 56, 30], [50, 60, 34], [50, 60, 34]]), 26)
    b = b.mix(c, h)
    return a.mix(b, k)


def _gait(t, T, duty, front, back, toe, push, lift, kick):
    """(y, lift, pitch) of a foot; t = 0 when the heel lands"""
    if t < duty:
        s = t / duty
        y = front + (back - front) * s
        pitch = -toe * (1 - sm(0, .20, s)) + push * sm(.56, 1., s) ** 1.2
        return y, 0., pitch
    w = (t - duty) / (1 - duty)
    v = (back - front) / duty * (1 - duty)                     # carry the ground speed through both ends
    h = w * w * (3 - 2 * w)
    y = back + (front - back) * h + v * (w * (1 - w) ** 2 - w * w * (1 - w)) * -.0 + v * .55 * (w * (1 - w) ** 2) + v * .55 * (-w * w * (1 - w))
    z = lift * np.sin(pi * w ** .72) ** 1.25
    pitch = push + (kick - push) * sm(0, .28, w) - (kick + toe) * sm(.28, .88, w)
    return y, z, pitch


WALK, RUN, SPRINT = (1.46, .98), (4.70, .66), (6.80, .56)        # metres per second, seconds per cycle


def _swing(p, t, sw, mid, bend, more, out, late, curl, wrist, twist=0., low=25.):
    """arms that hang from moving shoulders: the upper arm leads, the elbow opens and closes a little behind it, the hand trails last"""
    for S, s, h in (('l', 1, 0.), ('r', -1, .5)):                   # the left arm goes back when the left heel lands
        a = wave(t, 1, late + h)
        el = wave(t, 1, late + .055 + h)
        ha = wave(t, 1, late + .130 + h)
        up = mid + sw * a + (.10 * sw) * wave(t, 2, late + h)       # quicker ahead than back
        fa = (J['hand'] - J['lowerarm']) * [s, 1, 1]
        hinge = unit(np.cross(fa, v3(0, -1, 0)))
        p.turn('clavicle_' + S, Y(s * (low * .16 + 1.6 * wave(t, 2, late + .10))) @ Z(s * -.10 * up) @ X(up * .09))
        p.turn('upperarm_' + S, X(up * .91) @ Z(s * twist * -a) @ Y(s * (low * .84 - out - .10 * abs(up))))
        p.turn('lowerarm_' + S, rot(hinge, bend - more * el))
        p.turn('hand_' + S, rot(hinge, wrist * ha + 5.))
        p.fingers(S, curl + 5 * ha, curl * .5)


def walk(t):
    """an easy, long-legged stroll: the hips carry the step, the shoulders answer them, the head stays with where she is going"""
    p = Pose()
    V, T = WALK
    duty = .60
    run_ = V * T * duty
    c = lambda s: wave(t, 1, s)
    d = lambda s: wave(t, 2, s * 2)
    p.off['pelvis'] = (.027 * c(.30), -.014 + .006 * d(.12), -.036 + .020 * d(.315))
    p.turn('pelvis', Z(-9.5 * c(.02)) @ Y(-5.2 * c(.24)) @ X(3.4 + 1.0 * d(.05)))
    p.turn('spine_01', Z(5.0 * c(.035)) @ Y(3.0 * c(.25)) @ X(-1.6))
    p.turn('spine_02', Z(6.5 * c(.055)) @ Y(2.6 * c(.27)) @ X(-.6 + .9 * d(.10)))
    p.turn('spine_03', Z(6.5 * c(.075)) @ Y(1.7 * c(.30)) @ X(.4 + 1.5 * d(.14)))
    p.turn('neck_01', Z(-4.2 * c(.06)) @ Y(-1.0 * c(.29)) @ X(-1.0 - .8 * d(.18)))
    p.turn('head', Z(-4.4 * c(.07)) @ Y(-1.6 * c(.32)) @ X(-1.0 - 1.5 * d(.22)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, -.390, -.390 + run_, 25, 37, .098, 58)
        p.foot(S, y, z, a, yaw=-6 + 4 * wave(q, 1, .78), x=-.040)
    _swing(p, t, 22, 3, 19, 9, 3, .045, 22, 9, twist=5)
    return p


def _stride(t, V, T, duty, front, lean, dip, lift, toe, push, kick, hip, side, sh, foot_in):
    """what a run and a sprint have in common"""
    p = Pose()
    st = V * T * duty
    c = lambda s: wave(t, 1, s)
    d = lambda s: wave(t, 2, s * 2)
    low = duty * .46                                              # deepest while the leg under her is loaded, highest in the air
    p.off['pelvis'] = (.016 * c(low), -.030, -.056 - dip * d(low) - .15 * dip * wave(t, 4, low * 4 + .1))
    p.turn('pelvis', Z(-hip * c(-.03)) @ Y(-side * c(low + .02)) @ X(lean * .55 + 2.0 * d(low + .06)))
    k = (hip + sh) / 3
    p.turn('spine_01', Z(k * .80 * c(-.015)) @ Y(side * .60 * c(low + .03)) @ X(lean * .10 + 1.0 * d(low + .08)))
    p.turn('spine_02', Z(k * 1.05 * c(.005)) @ Y(side * .45 * c(low + .05)) @ X(lean * .17 + 1.4 * d(low + .10)))
    p.turn('spine_03', Z(k * 1.15 * c(.025)) @ Y(side * .20 * c(low + .07)) @ X(lean * .18 + 2.0 * d(low + .13)))
    p.turn('neck_01', Z(-sh * .42 * c(.02)) @ X(-lean * .40 - 1.6 * d(low + .15)))
    p.turn('head', Z(-sh * .50 * c(.03)) @ Y(-side * .22 * c(low + .08)) @ X(-lean * .46 - 2.2 * d(low + .18)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, front, front + st, toe, push, lift, kick)
        p.foot(S, y, z, a, yaw=-3, x=foot_in)
    return p


def run(t):
    """a light, driving run: she sinks into each landing, springs off, and the arms pump from the shoulders"""
    p = _stride(t, RUN[0], RUN[1], .30, -.340, 18, .046, .400, 11, 50, 96, 12, 5.0, 17, -.056)
    _swing(p, t, 43, -3, 86, 20, 9, .010, 50, 12, twist=14)
    return p


def sprint(t):
    """flat out: the whole body falls ahead, knees high, elbows driving back"""
    p = _stride(t, SPRINT[0], SPRINT[1], .235, -.330, 30, .040, .480, 4, 58, 112, 14, 4.5, 20, -.062)
    _swing(p, t, 58, -2, 92, 26, 8, -.005, 30, 8, twist=16)
    return p


def _air(tuck, drop=0., arm=0., t=0.):
    p = Pose()
    f = .5 * np.sin(TAU * t)
    p.off['pelvis'] = (0, 0, -.02)
    p.turn('pelvis', X(6 - 8 * drop) @ Z(-5))
    p.turn('spine_01', X(2 + 3 * drop))
    p.turn('spine_02', X(1 + 3 * drop) @ Z(4))
    p.turn('spine_03', X(-2 + 2 * drop) @ Z(4))
    p.turn('head', X(-6 + 16 * drop + f))
    p.foot('l', -.16 + .06 * drop, .30 * tuck + .015 * f, 30 - 10 * drop, x=-.02)
    p.foot('r', .20 - .06 * drop, .16 * tuck - .015 * f, 58 - 18 * drop, x=-.02)
    arms(p, 24 - 40 * arm, out=(6, 6), swing=(-28 + 34 * drop + 2 * f, 22 - 6 * drop - 2 * f), bend=(46, 52), curl=28)
    return p


def jump(t):
    """push off and rise"""
    s = idle(0.)
    s.off['pelvis'] = (0, .02, -.16)
    s.Q['pelvis'] = X(16)
    s.Q['spine_01'], s.Q['spine_02'], s.Q['head'] = X(8), X(6), X(-14)
    s.foot('l', -.03, 0, 0, x=.01)
    s.foot('r', .03, 0, 0, x=.01)
    arms_(s, 20, (30, 30), (34, 34))
    k = sm(0, .30, t)
    return s.mix(_air(1., 0., .25), k).mix(_air(.72, .35, .55), sm(.45, 1., t))


def arms_(p, low, swing, bend):
    for S in 'lr':
        for n in ('clavicle_', 'upperarm_', 'lowerarm_', 'hand_'):
            p.Q.pop(n + S, None)
    arms(p, low, (6, 6), swing, bend, curl=34)


def fall(t):
    return _air(.72, .35 + .10 * np.sin(TAU * t), .55 + .08 * np.sin(TAU * t + 1), t)


def land(t):
    a = _air(.35, .9, .40)
    s = idle(0.)
    s.off['pelvis'] = (0, .035, -.205)
    s.Q['pelvis'] = X(22)
    s.Q['spine_01'], s.Q['spine_02'], s.Q['spine_03'], s.Q['head'] = X(9), X(7), X(3), X(-18)
    s.foot('l', -.07, 0, 0, x=.025)
    s.foot('r', .05, 0, 8, x=.015)
    arms_(s, 8, (18, 24), (40, 44))
    p = a.mix(s, sm(0, .24, t))
    return p.mix(idle(0.), sm(.28, 1., t))


SEAT = v3(0, .36, .98)                    # the speeder's seat bone, and what she touches from there
GRIP = v3(.2575, -.205, 1.316)


def sit(t, steer=0.):
    """at the Whimbrel's yoke; the root stands on the seat bone"""
    p = Pose()
    br = wave(t, 1)
    hip = v3(0, .290, 1.050)
    p.off['pelvis'] = hip - SEAT - J['pelvis']
    p.turn('pelvis', X(-9))
    p.turn('spine_01', X(5) @ Y(2.5 * steer))
    p.turn('spine_02', X(7 + .4 * br) @ Y(2.5 * steer))
    p.turn('spine_03', X(5 + .7 * br) @ Y(2 * steer) @ Z(4 * steer))
    p.turn('neck_01', X(-2 - .4 * br))
    p.turn('head', X(-5 - .4 * br) @ Z(9 * steer) @ Y(-5 * steer))
    for S, s in (('l', 1), ('r', -1)):
        m = v3(s, 1, 1)
        R = Z(-6 * s) @ X(-34)
        p.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, v3(.165 * s, -.455, .945) - SEAT, v3(.28 * s, -.35, 1), R)
        # the yoke turns about the fore-and-aft axis through its hinge
        Y0 = v3(0, -.74, 1.06)
        T_ = Y(16 * steer)
        g = Y0 + T_ @ (GRIP * m - Y0)
        axis = T_ @ unit(v3(.065 * s, .070, .012))                    # along the grip, outwards
        ahead = T_ @ unit(v3(-.10 * s, -.80, -.12))
        thumbside = unit(-axis)                                    # thumbs inside
        palm = unit(v3(0, -.35, -.95))
        d = unit(np.cross(axis, palm)) * (1 if np.dot(np.cross(axis, palm), ahead) > 0 else -1)
        palm = unit(np.cross(d, axis))
        palm = palm if palm[2] < 0 else -palm
        F = frame(d, palm) @ frame(HX * m, PALM * m).T
        if np.linalg.det(F) < 0:
            raise ValueError
        off = F @ ((RG.hp(.078, .004, .034) - J['hand']) * m)          # from the wrist to the middle of the fist
        p.turn('clavicle_' + S, Z(-9 * s) @ Y(s * 3))
        p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, g - off - SEAT, v3(.62 * s, .25, -.75), F)
        p.fingers(S, np.array([[42, 62, 40], [44, 64, 42], [46, 64, 42], [46, 62, 40]]), 46)
        p.turn('tail_' + S + '_01', X(-72))
        p.turn('tail_' + S + '_02', X(-10))
    p.turn('tabard_01', X(-66))
    p.turn('tabard_02', X(-16))
    p.turn('tabard_03', X(-8))
    p.turn('scarf_01', Y(-28) @ X(118))
    p.turn('scarf_02', X(-14))
    p.turn('scarf_03', X(-10))
    p.turn('holster', X(0))
    return p


CLIPS = {'Idle': (idle, 5.0, 1), 'Idle_Instruments': (idle_look, 5.0, 0), 'Walk': (walk, WALK[1], 1), 'Run': (run, RUN[1], 1), 'Sprint': (sprint, SPRINT[1], 1), 'Jump': (jump, .60, 0), 'Fall': (fall, 1.0, 1), 'Land': (land, .50, 0), 'Sit': (sit, 2.6, 1)}
EXTRA = {'Sit_Left': (lambda t: sit(t, 1.), 2.6, 1), 'Sit_Right': (lambda t: sit(t, -1.), 2.6, 1)}
CLIPS.update(EXTRA)


def apply(rig, p, M=None, k=1., frame_=None, last=None):
    from mathutils import Matrix, Vector
    M = np.eye(3) if M is None else np.asarray(M)
    for pb in rig.pose.bones:
        Rr = np.array(pb.bone.matrix_local.to_3x3())
        Q = M @ p.Q.get(pb.name, np.eye(3)) @ M.T
        q = Matrix((Rr.T @ Q @ Rr).tolist()).to_quaternion()
        if last is not None:
            if pb.name in last and last[pb.name].dot(q) < 0:
                q.negate()
            last[pb.name] = q.copy()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q
        pb.location = Vector((Rr.T @ M @ np.asarray(p.off.get(pb.name, (0, 0, 0)), float) * k).tolist())
        if frame_ is not None:
            pb.keyframe_insert('rotation_quaternion', frame=frame_)
            if pb.name in ('pelvis', 'root'):
                pb.keyframe_insert('location', frame=frame_)


def drape(p):
    """a rough fall of the cloth for still pictures: tails and tabard give way to the legs"""
    for S, s in (('l', 1), ('r', -1)):
        d = p.world('calf_' + S)[1] - p.world('thigh_' + S)[1]
        a = np.degrees(np.arctan2(d[1], -d[2]))
        p.turn('tail_' + S + '_01', X(max(a, 0) * .9 + 2))
        b = np.degrees(np.arctan2((q := p.world('foot_' + S)[1] - p.world('calf_' + S)[1])[1], -q[2]))
        p.turn('tail_' + S + '_02', X(np.clip(b - a, 0, 60) * .5))
        if S == 'l':
            p.turn('tabard_01', X(min(a, 0) * .9))
    return p


def still(rig, ob, what):
    """'walk@.25' : one pose, with optional face shapes 'smile=.5'"""
    import bpy
    bits = what.split(',')
    n, t = bits[0].split('@')
    p = CLIPS[n][0](float(t))
    apply(rig, p if n.startswith('Sit') else drape(p))
    for k in ob.data.shape_keys.key_blocks if ob.data.shape_keys else ():
        k.value = 0
    for b in bits[1:]:
        k, v = b.split('=')
        ob.data.shape_keys.key_blocks[k].value = float(v)
    bpy.context.view_layer.update()


def clips(rig, M=None, k=1., prefix=''):
    """bake every clip as an action: name -> (action, first, last frame)"""
    import bpy
    out = {}
    sc = bpy.context.scene
    sc.render.fps = FPS
    rig.animation_data_create()
    for n, (f, T, loop) in CLIPS.items():
        act = bpy.data.actions.new(f'{prefix}A_Avocet_{n}')
        act.use_fake_user = True
        rig.animation_data.action = act
        N = int(round(T * FPS))
        last = {}
        for i in range(N + 1):
            apply(rig, f((i % N) / N if loop else i / N), M, k, i, last)
        out[n] = (act, 0, N)
    rig.animation_data.action = out['Idle'][0]
    sc.frame_start, sc.frame_end = 0, out['Idle'][2]
    sc.frame_set(0)
    return out
