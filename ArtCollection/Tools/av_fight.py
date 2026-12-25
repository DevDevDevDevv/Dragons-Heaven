"""Avocet: fighting. A clip is a short list of keys, and a key is a handful of numbers: where she stands, where the hips are, how the
trunk is turned, where feet and hands are set. Between keys every number runs on a curve that does not overshoot, and feet and hands are
placed afresh on every frame, so a planted foot stays planted however the body moves over it.

Feet are written in the place where the clip began (x outwards, y back, as Pose.foot), `root` is how far the figure has travelled from
there (ahead, to her right). The game moves her by `root` and the clip holds the rest, which is what keeps feet from sliding.
Hands are written either from the chest (('u', x, y, z): x to her left, y back, z up, from the top of the spine) or from the ground
under her (('m', x, y, z)). Angles are (turn to her left, left side down, nod forward) in degrees."""
import numpy as np
import av_anim as A
from av_anim import Pose, X, Y, Z, rot, slerp
from av_rig import J
import av_rig as RG
from ck import v3, unit, sm
pi = np.pi

FIELDS = (('root', 2), ('hip', 3), ('hipr', 3), ('sp', 3), ('gaze', 3), ('fl', 5), ('fr', 5), ('kl', 3), ('kr', 3),
          ('hlu', 3), ('hlm', 3), ('pl', 3), ('al', 2), ('wl', 1), ('hru', 3), ('hrm', 3), ('pr', 3), ('ar', 2), ('wr', 1), ('sh', 4),
          ('td', 3), ('th', 1), ('tl', 1), ('ts', 1), ('tr', 2), ('tb', 3), ('tf', 1), ('tg', 1), ('pt', 2))
AT, _n = {}, 0
for _f, _k in FIELDS:
    AT[_f] = slice(_n, _n + _k)
    _n += _k
SIZE = _n
GROUPS = dict(hips=('hip', 'hipr'), trunk=('sp',), head=('gaze',), feet=('fl', 'fr', 'kl', 'kr', 'pt'), left=('hlu', 'hlm', 'pl', 'al', 'wl'), right=('hru', 'hrm', 'pr', 'ar', 'wr'), sh=('sh',), tool=('td', 'th', 'tl', 'ts', 'tr', 'tb', 'tf', 'tg'))
FOREARM = J['hand'] - J['lowerarm']
# ---- a tool in her hands: the shaft lies across the palm in the curl of the fingers, its head on the thumb's side. td is the way the head points,
# th and tl say whether the right and the left hand hold it (the right is the rear hand and carries it: `hr` is then where its grip is, not
# the wrist), ts how far up the shaft the left hand is, tr a turn of each fist about the shaft in degrees, tb the way the beak looks (nothing: wherever the
# right hand leaves it). The shaft is round, so it turns in her fist: the bone hand_grip_r carries the tool and is keyed with the rest.
# tf lays the right forefinger along a trigger instead of round the grip. tg says that the grip is not round (a pistol's): the hand is then
# turned as the tool is, td and tb together say how, and nothing turns in the fist
SLANT = 40.
GRIP0 = RG.hp(.070, .004, .032)                                       # the middle of a closed fist: where the bone hand_grip_r is
REACH = (np.linalg.norm(J['lowerarm'] - J['upperarm']) + np.linalg.norm(J['hand'] - J['lowerarm'])) * .965 + .03       # from the shoulder to a shaft in the fist
HANDS = True                                                          # False while a bare-hand move is redrawn with the tool: hands stay on it


def _grasp(p, S, grip, d, pole, turn=0.):
    """close the hand of side S round a shaft through `grip` whose head points along d, with the wrist as straight as that allows. Where the
    forearm runs along the shaft the hand lets it lie slantwise across the palm, as a hand does"""
    s = 1 if S == 'l' else -1
    m = v3(s, 1, 1)
    a0, x0, off = RG.ACR * m, RG.HX * m, (GRIP0 - J['hand']) * m
    c = float(np.clip(np.dot(a0, d), -1, 1))
    ax = np.cross(a0, d)
    G0 = rot(ax, np.degrees(np.arccos(c))) if np.linalg.norm(ax) > 1e-6 else (np.eye(3) if c > 0 else rot(x0, 180.))
    h = G0 @ x0
    f = np.asarray(grip, float) - p.world('upperarm_' + S)[1]
    f = unit(f)
    for _ in range(9):
        fo = f - d * np.dot(f, d)
        ang = np.degrees(np.arctan2(np.dot(np.cross(h, fo), d), np.dot(h, fo))) if np.linalg.norm(fo) > 1e-5 else 0.
        G = rot(d, ang + turn * s) @ G0
        lie = np.degrees(np.arcsin(np.clip(np.dot(unit(f), d), -1, 1)))
        lie = np.sign(lie) * min(max(abs(lie) - 12., 0.) * .75, SLANT)
        hx = G @ x0
        G = rot(unit(np.cross(hx - d * np.dot(hx, d), d)), lie) @ G
        p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, grip - G @ off, pole, G)
        f = unit(f + unit(p.world('hand_' + S)[1] - p.world('lowerarm_' + S)[1]))        # half way each time: wrist and forearm move each other
    return G


def _tool(G, d, beak):
    """the tool's own axes (beak, side, head) in the right hand turned G: the beak looks where the hand leaves it, or where the key says"""
    m = v3(-1, 1, 1)
    h = G @ (RG.HX * m)
    x = unit(h - d * np.dot(h, d))
    w = min(np.linalg.norm(beak), 1.)
    b = beak - d * np.dot(beak, d)
    if w > .02 and np.linalg.norm(b) > 1e-4:
        x = rot(d, w * np.degrees(np.arctan2(np.dot(np.cross(x, b), d), np.dot(x, b)))) @ x
    return np.stack([x, np.cross(d, x), d], 1)


_z = unit(RG.ACR * v3(-1, 1, 1))
_x = unit(RG.HX * v3(-1, 1, 1) - _z * np.dot(RG.HX * v3(-1, 1, 1), _z))
TOOL0 = np.stack([_x, np.cross(_z, _x), _z], 1)                       # the same axes at rest: how the bone hand_grip_r lies in the hand


def trunk(k):
    """the pose of hips and spine alone"""
    p = Pose()
    p.off['pelvis'] = tuple(k[AT['hip']])
    y, r, t = k[AT['hipr']]
    p.turn('pelvis', Z(y) @ Y(r) @ X(t))
    y, r, t = k[AT['sp']]
    for n, w in (('spine_01', .26), ('spine_02', .34), ('spine_03', .40)):
        p.turn(n, Z(y * w) @ Y(r * w) @ X(t * w))
    return p


def key(base=None, **kw):
    """a key as one row of numbers. Hands: hl=('u'|'m', x, y, z); al=(roll of the forearm, fist 0..1); sh=(shrug l, forward l, shrug r, forward r)"""
    k = np.zeros(SIZE) if base is None else base.copy()
    hands = {}
    for n, v in kw.items():
        if n in ('hl', 'hr', 'al', 'ar', 'pl', 'pr') and not HANDS and base is not None and base[AT['th']][0] > .5:
            continue                                                     # the tool is in her hands and stays there
        if n in ('hl', 'hr'):
            hands[n] = v
        else:
            k[AT[n]] = v
    for S, s in (('l', 1), ('r', -1)):                                   # a knee points the way its foot does unless the key says otherwise
        if 'k' + S not in kw:
            k[AT['k' + S]] = Z(k[AT['f' + S]][4] * s) @ v3(.10 * s, -1, 0)
    # a hand is kept in both ways of writing it, and w says which one holds at this key
    G, o = trunk(k).world('spine_03')
    for n, (space, *q) in hands.items():
        k[AT['h' + n[1] + space]] = q
        k[AT['w' + n[1]]] = 0. if space == 'u' else 1.
    for S in 'lr':
        if k[AT['w' + S]][0] < .5:
            k[AT['h' + S + 'm']] = o + k[AT['h' + S + 'u']]
        else:
            k[AT['h' + S + 'u']] = k[AT['h' + S + 'm']] - o
    return k


def flip(k):
    """the same key for the other side of the body"""
    q = k.copy()
    for a, b in (('fl', 'fr'), ('kl', 'kr'), ('hlu', 'hru'), ('hlm', 'hrm'), ('pl', 'pr'), ('al', 'ar'), ('wl', 'wr')):
        q[AT[a]], q[AT[b]] = k[AT[b]], k[AT[a]]
    for n in ('hlu', 'hru', 'hlm', 'hrm', 'pl', 'pr', 'kl', 'kr'):
        q[AT[n]][0] *= -1
    for n in ('hipr', 'sp'):
        q[AT[n]][:2] *= -1
    q[AT['gaze']][[0, 2]] *= -1
    q[AT['hip']][0] *= -1
    q[AT['root']][1] *= -1
    q[AT['sh']] = k[AT['sh']][[2, 3, 0, 1]]
    return q


def _foot(p, S, x, y, lift, pitch, yaw, pole, pt=0.):
    """as Pose.foot, with the knee pointed by the key: lying down, a knee points at the sky. pt stretches the foot along its shin, however the leg lies"""
    s = 1 if S == 'l' else -1
    m = v3(s, 1, 1)
    R = Z(yaw * s) @ X(pitch)
    piv = (v3(.120, -.105, 0) if pitch > 0 else v3(.112, .070, 0)) * m
    ank = J['foot'] * m
    p.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, v3(x * s, y, lift) + piv + R @ (ank - piv), pole, R)
    if pitch > 0:                                            # toes stay flat while the heel comes up
        p.Q['ball_' + S] = X(-min(pitch, 42.) * (1. - .5 * sm(0., .06, lift)) * (1. - min(max(pt, 0.), 1.)))
    if pt > .001:
        p.Q['foot_' + S] = slerp(p.Q['foot_' + S], X(50.), min(pt, 1.))


def pose(k):
    """the figure for a key, standing over her own root"""
    p = trunk(k)
    fwd, right = k[AT['root']]
    for S, s in (('l', 1), ('r', -1)):
        x, y, lift, pitch, yaw = k[AT['f' + S]]
        _foot(p, S, x + right * s, y + fwd, max(lift, 0.), pitch, yaw, k[AT['k' + S]], float(k[AT['pt']][0 if S == 'l' else 1]))
    G, o = p.world('spine_03')
    gy, gp, gr = k[AT['gaze']]
    R = G.T @ (Z(gy) @ X(gp) @ Y(gr))
    ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    R = slerp(np.eye(3), R, min(1., 78. / max(ang, 1e-3)))              # a neck turns so far and no further
    n = slerp(np.eye(3), R, .42)
    p.Q['neck_01'], p.Q['head'] = n, n.T @ R
    sh = k[AT['sh']]
    held = dict(r=float(np.clip(k[AT['th']][0], 0, 1)), l=float(np.clip(k[AT['tl']][0], 0, 1)))
    d = unit(k[AT['td']]) if max(held.values()) > .01 else None
    grip = None
    for i, (S, s) in ((1, ('r', -1)), (0, ('l', 1))):                    # the right hand first: the left goes where the shaft then is
        m = v3(s, 1, 1)
        (roll, fist), w = k[AT['a' + S]], float(k[AT['w' + S]][0])
        at = (1 - w) * (o + k[AT['h' + S + 'u']]) + w * k[AT['h' + S + 'm']]
        if S == 'r':
            grip = at
        p.turn('clavicle_' + S, Y(-s * sh[i * 2]) @ Z(-s * sh[i * 2 + 1]))
        arm = ('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S)
        got = None
        if held[S] > .01:
            to = at
            if S == 'l':
                # as far up the shaft as the key says, or as far as the arm goes: the hand slides rather than letting go
                ts, e = float(k[AT['ts']][0]), grip - p.world('upperarm_l')[1]
                b, c = float(np.dot(d, e)), float(np.dot(e, e)) - REACH ** 2
                to = grip + d * float(np.clip(min(ts, -b + np.sqrt(max(b * b - c, 0.))), .20, max(ts, .20)))
            if S == 'r' and k[AT['tg']][0] > .5:
                b = k[AT['tb']]
                x = unit(b - d * np.dot(b, d))
                T = np.stack([x, np.cross(d, x), d], 1)
                G = T @ TOOL0.T
                p.ik(*arm, to - G @ ((GRIP0 - J['hand']) * m), unit(k[AT['p' + S]]), G)
                p.Q['hand_grip_r'] = np.eye(3)
                p.tool = (T, grip)
                got = [p.Q[n] for n in arm]
            else:
                G = _grasp(p, S, to, d, unit(k[AT['p' + S]]), float(k[AT['tr']][int(i == 0)]))
                got = [p.Q[n] for n in arm]
            if S == 'r' and k[AT['tg']][0] <= .5:
                T = _tool(G, d, k[AT['tb']])
                p.Q['hand_grip_r'] = G.T @ T @ TOOL0.T
                p.tool = (T, grip)
        if held[S] < .99:
            p.ik(*arm, at, unit(k[AT['p' + S]]))
            if abs(roll) > .01:
                p.Q['lowerarm_' + S] = p.Q['lowerarm_' + S] @ rot(FOREARM * m, roll * s)
            p.Q['hand_' + S] = np.eye(3)
            if got:
                for n, q in zip(arm, got):
                    p.Q[n] = slerp(p.Q[n], q, held[S])
        fist = np.clip(fist, 0, 1)
        curl = np.full((4, 3), 10 + 74 * fist) * [.9, 1.1, .7]
        tf = float(np.clip(k[AT['tf']][0], 0, 2)) if S == 'r' else 0.
        curl[0] = curl[0] * (1 - min(tf, 1.)) + np.array((6., 30., 16.)) * min(tf, 1.)
        if tf > 1.:                                                      # past 1 the finger is on the trigger, and at 2 it has pulled it
            curl[0] = curl[0] + np.array((10., 34., 20.)) * (tf - 1.)
        p.fingers(S, curl, 6 + 40 * fist)
    return p


def _curve(T, P, flow, loop, period):
    """tangents of a curve through the keys that never swings past one: where a number turns round, it stops"""
    n = len(T)
    if loop:
        T = np.concatenate([[T[-1] - period], T, [T[0] + period]])
        P = np.concatenate([P[-1:], P, P[:1]])
        flow = np.concatenate([flow[-1:], flow, flow[:1]])
    h = np.diff(T)
    d = np.diff(P, axis=0) / h[:, None]
    m = np.zeros_like(P)
    a, b = d[:-1], d[1:]
    with np.errstate(divide='ignore', invalid='ignore'):
        mid = np.where(a * b > 0, (a * h[1:, None] + b * h[:-1, None]) / (h[1:, None] + h[:-1, None]), 0.)
    lim = 3 * np.minimum(np.abs(a), np.abs(b))
    m[1:-1] = np.sign(mid) * np.minimum(np.abs(mid), lim)
    m *= flow[:, None]
    return (T, P, m)


def _at(c, t):
    T, P, m = c
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
    h = T[i + 1] - T[i]
    s = np.clip((t - T[i]) / h, 0, 1)
    return ((2 * s ** 3 - 3 * s * s + 1) * P[i] + (s ** 3 - 2 * s * s + s) * h * m[i] + (-2 * s ** 3 + 3 * s * s) * P[i + 1] + (s ** 3 - s * s) * h * m[i + 1])


class Clip:
    """keys: (seconds, key[, flow]) with flow 1 running through the key and 0 stopping on it. lead: seconds by which a part of the body
    runs ahead of the rest (hips before shoulders before hands is what gives a blow its weight). marks: seconds the game reads."""

    def __init__(self, keys, T, loop=False, lead=None, marks=None, **meta):
        self.T, self.loop = float(T), loop
        self.marks, self.meta = dict(marks or {}), meta
        ts = np.array([q[0] for q in keys], float)
        P = np.array([q[1] for q in keys], float)
        flow = np.array([q[2] if len(q) > 2 else 1. for q in keys], float)
        if not loop:
            assert abs(ts[0]) < 1e-6 and abs(ts[-1] - T) < 1e-6, 'a clip is keyed at both ends'
        self.c = _curve(ts, P, flow, loop, T)
        self.lead = np.zeros(SIZE)
        for g, v in (lead or {}).items():
            for f in GROUPS[g]:
                self.lead[AT[f]] = v
        self.leads = sorted(set(self.lead))

    def row(self, t):
        """every number at t seconds"""
        k = np.zeros(SIZE)
        for v in self.leads:
            q = t + v
            q = q % self.T if self.loop else min(max(q, 0.), self.T)
            k[self.lead == v] = _at(self.c, q)[self.lead == v]
        return k

    def pose(self, u):
        return pose(self.row(u * self.T))

    def root(self, t):
        """travel from where the clip began: (ahead, to her right) in metres"""
        return self.row(t)[AT['root']]


# ------------------------------------------------------------------ the stance everything starts from and comes back to
# left foot and left hand lead, the body turned a third of the way to her right behind them, knees bent, chin down
GUARD = key(root=(0, 0), hip=(.0, .020, -.078), hipr=(-30, 0, 4), sp=(-9, 0, 9), gaze=(0, 7, 0),
            fl=(.010, -.170, 0, 0, -12), fr=(.050, .190, 0, 12, 38),
            pl=(.55, .35, -1), al=(0, 1), pr=(-.60, .30, -1), ar=(0, 1), sh=(4, 0, 4, 0),
            hl=('u', .040, -.350, .180), hr=('u', -.125, -.150, .165))


def guard_idle(T=3.2):
    """waiting in the stance: breathing, a slow shift of weight between the feet, the lead hand never quite still"""
    ks = []
    for t, dy, dz, tw, hy in ((0, 0, 0, 0, 0), (.8, -.010, -.006, 1.5, -.012), (1.6, .002, .003, 0, .006), (2.4, .012, -.006, -1.5, -.008)):
        hl, hr = GUARD[AT['hlu']], GUARD[AT['hru']]
        ks.append((t, key(GUARD, hip=(.0, .020 + dy, -.078 + dz), hipr=(-30 + tw, 0, 4), sp=(-9 - tw * .5, 0, 9 + dz * 60),
                          hl=('u', hl[0], hl[1] + hy, hl[2] + dz * .6), hr=('u', hr[0], hr[1] - hy * .4, hr[2] - dz * .5))))
    return Clip(ks, T, loop=True)


def _settle(dy, turn=0.):
    """the stance again, after the feet have come dy further ahead"""
    return key(GUARD, root=(dy, 0), fl=(.010, -.170 - dy, 0, 0, -12), fr=(.050, .190 - dy, 0, 12, 38))


def light_1():
    """jab: the lead shoulder is drawn back a hand's breadth as the lead foot lifts, then the rear leg drives and the whole left side goes in
    behind the fist. The weight lands on the lead foot as the fist does; the arm comes back by the shoulder, and the rear foot is drawn up"""
    S = .24
    g1 = _settle(S)
    ks = [
        (0, GUARD),
        (.065, key(GUARD, root=(S * .16, 0), hip=(-.012, .046, -.100), hipr=(-21, 0, 3), sp=(-1, -2, 8), gaze=(0, 8, 0), hl=('u', .075, -.255, .135), hr=('u', -.120, -.170, .185), sh=(2, -8, 6, 2),
                   fl=(.010, -.170 - S * .30, .030, -6, -12), fr=(.050, .190, 0, 16, 38))),
        (.125, key(GUARD, root=(S * .70, 0), hip=(.0, .000, -.098), hipr=(-40, 0, 5), sp=(-16, 1, 8), gaze=(0, 9, 0), fl=(.010, -.170 - S, .006, -4, -12), fr=(.050, .190, 0, 26, 38),
                   hl=('m', .055, -.560, 1.350), pl=(.85, .05, -.55), al=(-12, 1), hr=('u', -.115, -.110, .175), sh=(6, 6, 6, 0))),
        (.170, key(GUARD, root=(S * .95, 0), hip=(.0, -.034, -.112), hipr=(-52, 0, 6), sp=(-31, 3, 10), gaze=(0, 10, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 36, 34),
                   hl=('m', .015, -.780, 1.350), pl=(.80, .05, -.60), al=(-26, 1), hr=('u', -.115, -.085, .175), sh=(8, 13, 6, 0)), .5),
        (.215, key(GUARD, root=(S, 0), hip=(.0, -.040, -.116), hipr=(-54, 0, 6), sp=(-33, 3, 11), gaze=(0, 10, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 38, 34),
                   hl=('m', .005, -.782, 1.330), pl=(.80, .05, -.60), al=(-28, 1), hr=('u', -.115, -.085, .175), sh=(8, 13, 6, 0)), 0),
        (.34, key(g1, hip=(.0, .004, -.096), hipr=(-36, 0, 5), sp=(-13, 1, 9), fr=(.050, .190 - S * .55, .032, 28, 38), hl=('u', .075, -.265, .125), sh=(5, 0, 5, 0))),
        (.46, key(g1, hip=(.0, .024, -.084), hipr=(-28, 0, 4), sp=(-7, 0, 9), hl=('u', .046, -.330, .170))),
        (.58, g1),
    ]
    return Clip(ks, .58, lead=dict(hips=.022, trunk=.008, left=-.012, head=.010), marks=dict(hit0=.105, hit1=.200, chain=.225, free=.35), limb='hand_l', reach=.86, height=1.34, radius=.075, react='Head')


def light_2():
    """cross: the rear hand, thrown by the hips. She winds a little further onto the rear leg, the rear heel turns out and the hip comes round,
    the shoulder follows the hip and the fist the shoulder, and it carries on past the mark before the body gives it back"""
    S = .20
    g1 = _settle(S)
    ks = [
        (0, GUARD),
        (.085, key(GUARD, root=(S * .22, 0), hip=(-.018, .056, -.108), hipr=(-44, -2, 3), sp=(-21, -4, 8), gaze=(3, 8, 0), fl=(.010, -.170 - S * .40, .030, -6, -12), fr=(.050, .190, 0, 6, 38),
                   hl=('u', .035, -.390, .190), hr=('u', -.175, -.060, .130), pr=(-.75, .6, -.5), sh=(5, 6, 5, -9))),
        (.150, key(GUARD, root=(S * .75, 0), hip=(.004, -.010, -.108), hipr=(-6, 0, 6), sp=(-14, 1, 10), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 36, 20),
                   hl=('u', .090, -.270, .175), hr=('u', -.150, -.160, .150), pr=(-.9, .3, -.4), sh=(5, 2, 8, 0))),
        (.215, key(GUARD, root=(S, 0), hip=(.016, -.082, -.118), hipr=(30, 0, 8), sp=(27, 5, 13), gaze=(-2, 11, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 52, 2),
                   hl=('u', .135, -.120, .165), hr=('m', -.020, -.810, 1.350), pr=(-.85, .0, -.5), ar=(-28, 1), sh=(5, -6, 9, 15)), .6),
        (.275, key(GUARD, root=(S, 0), hip=(.020, -.092, -.124), hipr=(37, 1, 9), sp=(34, 7, 16), gaze=(-5, 11, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 56, -4),
                   hl=('u', .140, -.110, .160), hr=('m', .045, -.790, 1.300), pr=(-.85, .0, -.4), ar=(-32, 1), sh=(5, -6, 9, 15)), 0),
        (.42, key(g1, hip=(.006, -.022, -.100), hipr=(-4, 0, 6), sp=(3, 2, 12), fr=(.050, .190 - S * .5, .034, 32, 24), hl=('u', .090, -.260, .172), hr=('u', -.110, -.280, .135), sh=(4, 0, 6, 2))),
        (.55, key(g1, hip=(-.004, .026, -.086), hipr=(-34, 0, 4), sp=(-12, 0, 9), hr=('u', -.135, -.140, .150))),
        (.68, g1),
    ]
    return Clip(ks, .68, lead=dict(hips=.028, trunk=.010, right=-.016, head=.012), marks=dict(hit0=.165, hit1=.260, chain=.285, free=.43), limb='hand_r', reach=.92, height=1.35, radius=.075, react='Head')



def foot(S, f=0., r=0., lift=0., pitch=None, yaw=None, wide=0.):
    """a foot of the stance, set down f further ahead and r further to her right"""
    x, y, _, p0, y0 = GUARD[AT['f' + S]]
    s = 1 if S == 'l' else -1
    return (x - r * s + wide, y - f, lift, p0 if pitch is None else pitch, y0 if yaw is None else yaw)


def stand(f=0., r=0., **kw):
    """the stance, f ahead and r to the right of where the clip began"""
    return key(GUARD, root=(f, r), fl=foot('l', f, r), fr=foot('r', f, r), **kw)


def light_3():
    """lead hook: it starts where a cross leaves her, turned to her left with her weight over the lead leg. The lead heel swings out, hip and
    shoulders whip round in one piece with the arm bent, and she is carried on until her back is half turned"""
    S = .20
    ks = [
        (0, GUARD),
        (.110, key(GUARD, root=(S * .45, 0), hip=(.030, -.012, -.120), hipr=(0, 3, 6), sp=(18, 7, 12), gaze=(-4, 10, 0), fl=foot('l', S * .8, lift=.022, yaw=2),
                   hl=('m', .390, -.110, 1.240), pl=(1, .7, -.1), hr=('u', -.110, -.170, .185), sh=(6, -10, 5, 2)), .7),
        (.180, key(GUARD, root=(S * .85, 0), hip=(.010, .000, -.112), hipr=(-36, 0, 6), sp=(-6, 2, 11), gaze=(0, 10, 0), fl=foot('l', S, pitch=20, yaw=-28),
                   hl=('m', .330, -.460, 1.360), pl=(1, .2, .05), al=(-10, 1), hr=('u', -.115, -.130, .180), sh=(9, 4, 5, 0))),
        (.235, key(GUARD, root=(S, 0), hip=(-.016, .010, -.112), hipr=(-64, -1, 6), sp=(-28, -3, 12), gaze=(-3, 10, 0), fl=foot('l', S, pitch=38, yaw=-56), fr=foot('r', pitch=4),
                   hl=('m', .010, -.670, 1.400), pl=(1, -.2, .15), al=(-22, 1), hr=('u', -.115, -.110, .175), sh=(10, 10, 5, 0)), .8),
        (.300, key(GUARD, root=(S, 0), hip=(-.024, .022, -.116), hipr=(-78, -2, 6), sp=(-38, -6, 14), gaze=(-10, 10, 0), fl=foot('l', S, pitch=42, yaw=-66), fr=foot('r', pitch=2),
                   hl=('m', -.260, -.500, 1.330), pl=(.8, -.5, .15), al=(-22, 1), hr=('u', -.115, -.110, .170), sh=(10, 10, 5, 0)), 0),
        (.50, key(stand(S), hip=(-.010, .030, -.098), hipr=(-50, 0, 5), sp=(-20, -1, 10), fl=foot('l', S, pitch=16, yaw=-30), fr=foot('r', S * .5, lift=.020), hl=('u', -.020, -.310, .120), sh=(6, 4, 4, 0))),
        (.66, key(stand(S), hip=(.004, .016, -.084), hipr=(-28, 0, 4), sp=(-7, 0, 9), hl=('u', .050, -.340, .170))),
        (.80, stand(S)),
    ]
    return Clip(ks, .80, lead=dict(hips=.030, trunk=.010, left=-.014, head=.015), marks=dict(hit0=.175, hit1=.285, chain=.315, free=.50), limb='hand_l', reach=.80, height=1.38, radius=.10, react='Spin_L')


def light_4():
    """rear leg round kick to the ribs, out of the turn the hook leaves her in: she opens the lead foot, the hip rolls over, the knee comes round
    first and the shin after it, and the leg swings her on until it comes down ahead of her and she steps back into the stance"""
    S = .22
    ks = [
        (0, GUARD),
        (.12, key(GUARD, root=(S * .45, .02), hip=(.020, .010, -.120), hipr=(-34, 0, 5), sp=(-20, -3, 11), gaze=(2, 9, 0), fl=foot('l', S * .8, lift=.020, yaw=20), fr=foot('r', pitch=26),
                  hl=('u', .060, -.360, .170), hr=('u', -.170, -.170, .130), sh=(5, 5, 4, -5)), .7),
        (.23, key(GUARD, root=(S * .95, .03), hip=(.044, -.040, -.062), hipr=(12, 9, -2), sp=(-4, 4, 4), gaze=(0, 10, 0), fl=foot('l', S, yaw=52), fr=(.150, -.330 - S, .620, 46, 10), kr=(-.75, -.75, .25), pt=(0, .7),
                  hl=('u', .110, -.260, .190), hr=('u', -.260, -.130, .020), pr=(-1, .4, -.5), sh=(6, 0, 4, 4))),
        (.30, key(GUARD, root=(S, .03), hip=(.050, -.066, -.048), hipr=(58, 16, -7), sp=(10, 9, 0), gaze=(-4, 12, 0), fl=foot('l', S, pitch=10, yaw=74), fr=(-.030, -1.000 - S, .980, 30, -48), kr=(-.75, -.20, .62), pt=(0, 1),
                  hl=('u', .150, -.180, .190), hr=('u', -.330, .040, -.140), pr=(-1, .6, -.4), sh=(6, 0, 4, 6)), .8),
        (.37, key(GUARD, root=(S, .03), hip=(.050, -.062, -.052), hipr=(80, 15, -6), sp=(16, 8, 4), gaze=(-10, 12, 0), fl=foot('l', S, pitch=12, yaw=82), fr=(-.330, -.860 - S, .930, 30, -66), kr=(-.60, -.45, .66), pt=(0, 1),
                  hl=('u', .160, -.170, .180), hr=('u', -.340, .060, -.150), pr=(-1, .6, -.4), sh=(6, 0, 4, 6)), .2),
        (.56, key(GUARD, root=(S + .02, .02), hip=(.030, -.030, -.096), hipr=(34, 5, 4), sp=(8, 3, 11), gaze=(-3, 10, 0), fl=foot('l', S, yaw=44), fr=(.000, -.260 - S, .200, 14, 0), kr=(-.30, -.90, .30),
                  hl=('u', .110, -.250, .175), hr=('u', -.200, -.130, .070))),
        (.74, key(stand(S), root=(S, .0), hip=(.010, .000, -.108), hipr=(-14, 1, 6), sp=(-5, 1, 11), fl=foot('l', S, yaw=8), fr=foot('r', S * .85, lift=.012, pitch=22, yaw=30))),
        (1.00, stand(S)),
    ]
    return Clip(ks, 1.00, lead=dict(hips=.020, head=.012, right=-.02), marks=dict(hit0=.245, hit1=.365, chain=.56, free=.70), limb='foot_r', reach=1.0, height=1.0, radius=.12, react='Gut')


def light_l():
    """slipping out to her left with the head off the line, and the lead hand dug in under the ribs from there"""
    S, R = .16, -.26
    at = lambda q: (S * q, R * q)
    ks = [
        (0, GUARD),
        (.10, key(GUARD, root=at(.55), hip=(.044, .000, -.160), hipr=(-8, 5, 6), sp=(16, 13, 16), gaze=(-6, 6, -8), fl=foot('l', *at(.9), lift=.025, yaw=-4), fr=foot('r', pitch=20),
                  hl=('u', .200, -.110, -.080), pl=(.9, .7, -.6), hr=('u', -.100, -.190, .200), sh=(0, -8, 8, 2)), .7),
        (.17, key(GUARD, root=at(.9), hip=(.030, -.010, -.150), hipr=(-34, 3, 6), sp=(-4, 8, 14), gaze=(-4, 9, -4), fl=foot('l', *at(1), pitch=14, yaw=-20), fr=foot('r', pitch=28),
                  hl=('m', .240, -.430, 1.030), pl=(.9, .5, -.6), al=(20, 1), hr=('u', -.105, -.150, .195), sh=(2, 4, 8, 0))),
        (.225, key(GUARD, root=at(1), hip=(.004, -.018, -.128), hipr=(-60, 0, 5), sp=(-24, 2, 11), gaze=(-2, 11, 0), fl=foot('l', *at(1), pitch=32, yaw=-46), fr=foot('r', pitch=28),
                   hl=('m', .010, -.680, 1.120), pl=(.8, .3, -.8), al=(34, 1), hr=('u', -.110, -.120, .190), sh=(6, 10, 8, 0)), .7),
        (.28, key(GUARD, root=at(1), hip=(-.006, -.010, -.118), hipr=(-70, 0, 5), sp=(-31, 0, 10), gaze=(-4, 11, 0), fl=foot('l', *at(1), pitch=36, yaw=-54), fr=foot('r', pitch=26),
                  hl=('m', -.150, -.600, 1.180), pl=(.8, .2, -.8), al=(38, 1), hr=('u', -.110, -.120, .190), sh=(7, 10, 8, 0)), 0),
        (.48, key(stand(*at(1)), hip=(-.004, .026, -.096), hipr=(-44, 0, 4), sp=(-16, 0, 9), fl=foot('l', *at(1), pitch=10, yaw=-22), fr=foot('r', *at(.55), lift=.030, pitch=20), hl=('u', .010, -.320, .120))),
        (.78, stand(*at(1))),
    ]
    return Clip(ks, .78, lead=dict(hips=.028, trunk=.008, left=-.014), marks=dict(hit0=.165, hit1=.27, chain=.30, free=.48), limb='hand_l', reach=.80, height=1.10, radius=.09, react='Gut')


def light_r():
    """stepping out to her right, and the rear hand swung round over the top from there"""
    S, R = .14, .28
    at = lambda q: (S * q, R * q)
    ks = [
        (0, GUARD),
        (.10, key(GUARD, root=at(.50), hip=(-.040, .026, -.136), hipr=(-50, -4, 4), sp=(-24, -11, 9), gaze=(6, 8, 8), fr=foot('r', *at(.95), lift=.030, pitch=4, yaw=44), fl=foot('l', pitch=10),
                  hl=('u', .050, -.370, .180), hr=('m', -.440, .020, 1.270), pr=(-1, .8, .1), sh=(5, 5, 6, -10)), .7),
        (.18, key(GUARD, root=at(.9), hip=(-.012, -.004, -.124), hipr=(-14, 0, 6), sp=(-8, -2, 11), gaze=(2, 10, 0), fr=foot('r', *at(1), pitch=28, yaw=26), fl=foot('l', *at(.35), lift=.018),
                  hl=('u', .090, -.270, .170), hr=('m', -.400, -.400, 1.410), pr=(-1, .3, .2), ar=(-10, 1), sh=(5, 0, 9, 4))),
        (.24, key(GUARD, root=at(1), hip=(.010, -.048, -.120), hipr=(28, 2, 8), sp=(24, 5, 14), gaze=(-3, 11, 0), fr=foot('r', *at(1), pitch=48, yaw=4), fl=foot('l', *at(.9)),
                  hl=('u', .130, -.140, .165), hr=('m', -.060, -.730, 1.390), pr=(-1, -.1, .2), ar=(-24, 1), sh=(5, -5, 10, 13)), .8),
        (.30, key(GUARD, root=at(1), hip=(.018, -.054, -.124), hipr=(40, 3, 9), sp=(34, 8, 17), gaze=(-8, 11, 0), fr=foot('r', *at(1), pitch=52, yaw=-4), fl=foot('l', *at(1)),
                  hl=('u', .135, -.130, .160), hr=('m', .190, -.620, 1.300), pr=(-1, -.3, .2), ar=(-26, 1), sh=(5, -5, 10, 13)), 0),
        (.50, key(stand(*at(1)), hip=(.004, -.008, -.100), hipr=(-8, 0, 6), sp=(2, 1, 12), fr=foot('r', *at(1), pitch=26, yaw=26), hl=('u', .080, -.280, .172), hr=('u', -.100, -.270, .130))),
        (.80, stand(*at(1))),
    ]
    return Clip(ks, .80, lead=dict(hips=.028, trunk=.008, right=-.014), marks=dict(hit0=.175, hit1=.285, chain=.315, free=.50), limb='hand_r', reach=.84, height=1.39, radius=.10, react='Spin_R')


def light_b():
    """giving ground: the lead hand flicked out into whoever follows, while both feet go back"""
    B = -.30
    ks = [
        (0, GUARD),
        (.07, key(GUARD, root=(B * .25, 0), hip=(-.010, .040, -.100), hipr=(-24, 0, 3), sp=(-3, -1, 7), hl=('u', .070, -.270, .140), fr=foot('r', B * .6, lift=.030, pitch=16), fl=foot('l'), sh=(3, -6, 5, 0))),
        (.16, key(GUARD, root=(B * .60, 0), hip=(-.004, .016, -.092), hipr=(-50, 0, 4), sp=(-28, 2, 7), gaze=(0, 9, 0), fr=foot('r', B, pitch=6), fl=foot('l', 0, pitch=14),
                  hl=('m', .010, -.740, 1.370), pl=(.80, .05, -.60), al=(-24, 1), hr=('u', -.115, -.100, .175), sh=(8, 12, 5, 0)), .5),
        (.205, key(GUARD, root=(B * .72, 0), hip=(-.004, .016, -.092), hipr=(-52, 0, 4), sp=(-30, 2, 7), gaze=(0, 9, 0), fr=foot('r', B, pitch=4), fl=foot('l', B * .2, lift=.012, pitch=16),
                   hl=('m', .000, -.742, 1.355), pl=(.80, .05, -.60), al=(-26, 1), hr=('u', -.115, -.100, .175), sh=(8, 12, 5, 0)), 0),
        (.36, key(stand(B), root=(B, 0), hip=(.0, .030, -.096), hipr=(-32, 0, 4), sp=(-11, 0, 8), fl=foot('l', B * .9, lift=.014), hl=('u', .060, -.290, .150))),
        (.58, stand(B)),
    ]
    return Clip(ks, .58, lead=dict(hips=.018, left=-.010), marks=dict(hit0=.105, hit1=.195, chain=.23, free=.36), limb='hand_l', reach=.82, height=1.36, radius=.075, react='Head')


def heavy():
    """overhand right with a long step: she sits back onto the rear leg with the fist behind her ear, steps, and hips, shoulders and hand come over
    one after the other. The fist does not stop at the mark: it goes on down across her, the trunk after it and the rear foot dragged up behind"""
    S = .50
    ks = [
        (0, GUARD),
        (.12, key(GUARD, root=(-.02, 0), hip=(-.016, .060, -.120), hipr=(-44, -2, 3), sp=(-20, -5, 8), gaze=(3, 8, 0), fl=foot('l', pitch=-4), fr=foot('r', pitch=4),
                  hl=('u', .060, -.400, .190), hr=('u', -.220, -.010, .110), pr=(-.7, .8, -.3), sh=(5, 6, 6, -8))),
        (.215, key(GUARD, root=(.0, 0), hip=(-.030, .100, -.146), hipr=(-60, -4, 1), sp=(-32, -11, 3), gaze=(8, 8, 0), fl=foot('l', S * .15, lift=.030, pitch=-12), fr=foot('r', pitch=0),
                   hl=('m', .060, -.440, 1.360), hr=('m', -.330, .250, 1.300), pr=(-.6, 1, .3), sh=(5, 10, 10, -14)), .4),
        (.345, key(GUARD, root=(S * .55, 0), hip=(-.004, .030, -.122), hipr=(-24, 0, 6), sp=(-30, -7, 7), gaze=(3, 9, 0), fl=foot('l', S, lift=.010, pitch=-12), fr=foot('r', pitch=34),
                   hl=('m', .150, -.340, 1.330), hr=('m', -.340, .090, 1.560), pr=(-1, .7, .5), sh=(5, 2, 14, -8))),
        (.435, key(GUARD, root=(S * .92, 0), hip=(.018, -.082, -.142), hipr=(34, 3, 10), sp=(32, 9, 21), gaze=(-2, 15, 0), fl=foot('l', S), fr=foot('r', pitch=54, yaw=4),
                   hl=('u', .160, -.090, .120), hr=('m', -.050, -.820, 1.400), pr=(-1, .1, .5), ar=(-30, 1), sh=(5, -8, 12, 17)), .9),
        (.530, key(GUARD, root=(S, 0), hip=(.028, -.094, -.178), hipr=(50, 5, 13), sp=(46, 15, 33), gaze=(-10, 8, 0), fl=foot('l', S), fr=foot('r', .14, lift=.03, pitch=46, yaw=2),
                   hl=('u', .180, -.060, .090), hr=('m', .210, -.600, 1.060), pr=(-1, 0, .3), ar=(-34, 1), sh=(5, -8, 9, 17)), .15),
        (.70, key(stand(S), hip=(.018, -.040, -.146), hipr=(20, 2, 10), sp=(26, 8, 24), gaze=(-3, 7, 0), fr=foot('r', S * .75, lift=.022, pitch=30, yaw=20), hl=('u', .120, -.200, .140), hr=('u', -.040, -.300, .000))),
        (.92, key(stand(S), hip=(-.002, .024, -.100), hipr=(-24, 0, 5), sp=(-5, 0, 11), hl=('u', .050, -.330, .172), hr=('u', -.135, -.170, .140))),
        (1.16, stand(S)),
    ]
    return Clip(ks, 1.16, lead=dict(hips=.036, trunk=.014, right=-.018, head=.015), marks=dict(hit0=.375, hit1=.510, chain=.60, free=.76), limb='hand_r', reach=.94, height=1.38, radius=.10, react='Spin_R')


def heavy_up():
    """uppercut, for when she is already in close: she drops under with the hips, and legs, hips and shoulder throw the rear hand up through the
    middle until she stands on her toes"""
    S = .26
    ks = [
        (0, GUARD),
        (.13, key(GUARD, root=(S * .45, 0), hip=(-.024, .030, -.225), hipr=(-44, -4, 8), sp=(-22, -14, 22), gaze=(4, 0, 0), fl=foot('l', S * .9, lift=.012), fr=foot('r', pitch=30),
                  hl=('u', .080, -.310, .200), hr=('m', -.300, -.020, .820), pr=(-.6, 1, -.2), ar=(40, 1), sh=(7, 4, -4, -8)), .5),
        (.215, key(GUARD, root=(S * .9, 0), hip=(.002, -.030, -.170), hipr=(-4, 0, 6), sp=(-2, -4, 12), gaze=(1, 4, 0), fl=foot('l', S), fr=foot('r', pitch=44, yaw=16),
                   hl=('u', .110, -.230, .180), hr=('m', -.190, -.420, .960), pr=(-.5, .7, -.8), ar=(60, 1), sh=(5, 0, 2, 4))),
        (.275, key(GUARD, root=(S, 0), hip=(.014, -.060, -.060), hipr=(28, 2, -1), sp=(24, 6, -6), gaze=(-2, 2, 0), fl=foot('l', S, pitch=8), fr=foot('r', .04, pitch=56, yaw=4),
                   hl=('u', .140, -.140, .140), hr=('m', -.050, -.630, 1.360), pr=(-.4, .5, -1), ar=(78, 1), sh=(3, -6, 12, 12)), .9),
        (.350, key(GUARD, root=(S, 0), hip=(.018, -.050, -.022), hipr=(40, 4, -6), sp=(32, 10, -14), gaze=(-6, -6, 0), fl=foot('l', S, pitch=22), fr=foot('r', .08, pitch=62, yaw=0),
                   hl=('u', .150, -.120, .120), hr=('m', .010, -.420, 1.690), pr=(-.4, .2, -1), ar=(84, 1), sh=(3, -6, 18, 10)), 0),
        (.54, key(stand(S), hip=(.008, -.010, -.092), hipr=(6, 1, 4), sp=(8, 3, 8), fr=foot('r', S * .7, lift=.016, pitch=26, yaw=24), hl=('u', .090, -.270, .170), hr=('u', -.090, -.280, .190), ar=(20, 1))),
        (.74, key(stand(S), hip=(.0, .026, -.098), hipr=(-32, 0, 4), sp=(-10, 0, 10))),
        (.94, stand(S)),
    ]
    return Clip(ks, .94, lead=dict(hips=.030, trunk=.012, right=-.014, head=.010), marks=dict(hit0=.215, hit1=.335, chain=.46, free=.60), limb='hand_r', reach=.78, height=1.40, radius=.10, react='Up')


def heavy_fwd():
    """push kick with the rear leg: she rocks onto the lead foot, the knee comes up to the chest, and the hips go in behind the sole. Whoever is
    there is walked over: the leg comes down ahead of her and the other foot follows"""
    S = .36                                                              # the knee is told to point up: once the foot is higher than the hip, "ahead" would fold it backwards
    ks = [
        (0, GUARD),
        (.10, key(GUARD, root=(.02, 0), hip=(.006, .020, -.124), hipr=(-28, 0, 6), sp=(-10, 0, 14), gaze=(0, 9, 0), fr=foot('r', pitch=34), hl=('u', .060, -.330, .180), hr=('u', -.150, -.130, .140))),
        (.19, key(GUARD, root=(S * .22, 0), hip=(.034, -.060, -.070), hipr=(-18, 5, -2), sp=(-8, -3, 8), fl=foot('l', S * .15, lift=.010, yaw=6), fr=(-.010, -.250 - S * .22, .520, 16, 0), kr=(-.10, -.80, .60),
                  hl=('u', .070, -.300, .180), hr=('u', -.180, -.080, .080))),
        (.275, key(GUARD, root=(S * .60, 0), hip=(.038, -.064, -.052), hipr=(-14, 6, -8), sp=(-6, -4, 2), fl=foot('l', S * .65, lift=.014, yaw=10), fr=(-.020, -.430 - S * .60, .760, -34, 0), kr=(-.12, -.45, .90),
                   hl=('u', .080, -.280, .170), hr=('u', -.230, .000, -.010))),
        (.355, key(GUARD, root=(S, 0), hip=(.038, -.130, -.056), hipr=(-6, 7, -16), sp=(-2, -5, -10), gaze=(0, 13, 0), fl=foot('l', S, pitch=6, yaw=14), fr=(-.030, -1.090 - S, .905, -74, 0), kr=(-.12, -.45, .90),
                   hl=('u', .110, -.230, .150), hr=('u', -.270, .070, -.110), ar=(0, .7), sh=(6, 0, 3, -6)), .7),
        (.425, key(GUARD, root=(S, 0), hip=(.038, -.140, -.058), hipr=(-4, 7, -18), sp=(-1, -5, -12), gaze=(0, 13, 0), fl=foot('l', S, pitch=8, yaw=14), fr=(-.030, -1.120 - S, .885, -74, 0), kr=(-.12, -.45, .90),
                   hl=('u', .115, -.220, .145), hr=('u', -.280, .080, -.120), ar=(0, .7), sh=(6, 0, 3, -6)), 0),
        (.60, key(GUARD, root=(S, 0), hip=(.030, -.060, -.082), hipr=(-14, 4, 0), sp=(-7, -2, 9), fl=foot('l', S, yaw=8), fr=(-.010, -.340 - S, .360, 6, 0), kr=(-.10, -.80, .60), hl=('u', .080, -.290, .170), hr=('u', -.190, -.070, .080))),
        (.80, key(stand(S), hip=(.006, .012, -.116), hipr=(-30, 0, 6), sp=(-9, 0, 12), fr=foot('r', S, pitch=20))),
        (1.02, stand(S)),
    ]
    return Clip(ks, 1.02, lead=dict(hips=.022, right=-.02), marks=dict(hit0=.295, hit1=.435, chain=.62, free=.76), limb='foot_r', reach=1.12, height=.98, radius=.11, react='Gut')


BLOCK = key(GUARD, hip=(.0, .030, -.100), hipr=(-24, 0, 5), sp=(-6, 0, 15), gaze=(0, 12, 0), hl=('u', .078, -.255, .235), hr=('u', -.078, -.235, .225),
            pl=(.35, .30, -1), pr=(-.35, .30, -1), sh=(9, 4, 9, 4))


def block():
    """forearms up before the face, chin behind them"""
    ks = [(t, key(BLOCK, hip=(.0, .030 + dy, -.100 + dz), sp=(-6, 0, 15 + dz * 80))) for t, dy, dz in ((0, 0, 0), (.6, .004, -.006), (1.2, 0, .002), (1.8, -.004, -.005))]
    return Clip(ks, 2.4, loop=True)


def block_hit():
    """a blow on the guard: the arms give, and both feet are shoved back through the sand"""
    D = -.14
    ks = [
        (0, BLOCK),
        (.05, key(BLOCK, root=(D * .35, 0), hip=(.0, .050, -.106), sp=(-6, 0, 9), gaze=(0, 15, 0), fl=foot('l', D * .35), fr=foot('r', D * .35),
                  hl=('u', .078, -.205, .225), hr=('u', -.078, -.190, .215)), .6),
        (.16, key(BLOCK, root=(D * .9, 0), hip=(.0, .022, -.118), sp=(-6, 0, 19), fl=foot('l', D * .9), fr=foot('r', D * .9))),
        (.38, key(BLOCK, root=(D, 0), fl=foot('l', D), fr=foot('r', D))),
    ]
    return Clip(ks, .38, marks=dict(free=.24))


def parry():
    """beaten aside: the lead forearm crosses in, whips outward with the whole trunk behind it and takes the blow along; the rear fist is
    already back at the ribs for the answer"""
    S = .06
    ks = [
        (0, key(BLOCK, sp=(-10, 0, 14), hl=('u', .020, -.270, .200))),
        (.045, key(BLOCK, hip=(-.010, .036, -.112), sp=(-20, 0, 13), hl=('u', -.055, -.290, .165), hr=('u', -.120, -.180, .150), pl=(.7, .2, -.9)), .5),
        (.105, key(BLOCK, root=(S * .7, 0), hip=(.006, .004, -.104), hipr=(-14, 0, 5), sp=(14, 0, 9), gaze=(0, 9, 0), fl=foot('l', S, lift=.010), hl=('u', .330, -.330, .175), hr=('u', -.150, -.050, .040),
                   pl=(1, .1, -.5), al=(24, .6), sh=(12, 8, 3, -5)), .5),
        (.175, key(BLOCK, root=(S, 0), hip=(.010, -.004, -.108), hipr=(-10, 0, 5), sp=(20, 0, 10), gaze=(0, 9, 0), fl=foot('l', S), hl=('u', .385, -.255, .120), hr=('u', -.155, -.030, .030),
                   pl=(1, .2, -.4), al=(28, .5), sh=(12, 6, 3, -6)), .6),
        (.34, key(stand(S), hip=(.004, .012, -.092), sp=(2, 0, 9), hl=('u', .180, -.320, .150), hr=('u', -.140, -.120, .120))),
        (.50, stand(S)),
    ]
    return Clip(ks, .50, lead=dict(hips=.012, trunk=.006), marks=dict(free=.19))


def stagger_open(D=.50):
    """whoever was parried: the arms are flung up and apart, the chest lies open, two steps back, and it takes a long breath to get the hands up again"""
    f, r = -1, 0
    a, b = _order(f, r)
    at = lambda q: (f * D * q, 0)
    ks = [
        (0, GUARD),
        (.060, key(GUARD, hip=(.0, .070, -.066), sp=(6, 0, -14), gaze=(0, -14, 0), hl=('u', .300, -.200, .330), hr=('u', -.300, -.170, .320), pl=(1, .5, -.2), pr=(-1, .5, -.2), al=(0, .4), ar=(0, .4), sh=(14, 0, 14, 0)), .6),
        (.20, key(GUARD, root=at(.42), hip=(.0, .052, -.112), sp=(10, 0, -22), gaze=(0, -6, 0), **{'f' + a: foot(a, *at(.74)), 'f' + b: foot(b, pitch=30)},
                  hl=('u', .430, -.090, .270), hr=('u', -.440, -.040, .230), pl=(1, .7, -.2), pr=(-1, .7, -.2), al=(0, .1), ar=(0, .1), sh=(14, -6, 14, -6))),
        (.40, key(GUARD, root=at(.86), hip=(.0, .030, -.150), sp=(4, 0, -4), gaze=(0, 6, 0), **{'f' + a: foot(a, *at(1.)), 'f' + b: foot(b, *at(.88), lift=.036, pitch=18)},
                  hl=('u', .390, -.150, .010), hr=('u', -.400, -.090, -.020), al=(0, .2), ar=(0, .2), sh=(6, -4, 6, -4))),
        (.66, key(stand(*at(1.)), hip=(.0, .034, -.140), sp=(-4, 0, 14), gaze=(0, 12, 0), hl=('u', .290, -.200, -.120), hr=('u', -.300, -.140, -.140), al=(0, .3), ar=(0, .3))),
        (.92, key(stand(*at(1.)), hip=(.0, .030, -.126), sp=(-7, 0, 13), gaze=(0, 9, 0), hl=('u', .230, -.240, -.060), hr=('u', -.250, -.150, -.080), al=(0, .5), ar=(0, .5))),
        (1.25, stand(*at(1.))),
    ]
    return Clip(ks, 1.25, lead=dict(hips=.0, head=-.028, left=-.030, right=-.040), marks=dict(free=1.02))


def _order(f, r):
    """the foot that goes first: the one on the side she is going to"""
    a = ('l' if r < 0 else 'r') if abs(r) > abs(f) else ('l' if f > 0 else 'r')
    return a, 'r' if a == 'l' else 'l'


def _tilt(f, r, a, yaw=-9, base=9):
    """the trunk leant a degrees towards (f ahead, r to her right)"""
    return (yaw, -r * a, base + f * a)


def dodge(f, r, D=1.45):
    """a low hop out of the way: crouch, push off the far foot, land on the near one and brake"""
    a, b = _order(f, r)
    at = lambda q: (f * D * q, r * D * q)
    ks = [
        (0, GUARD),
        (.07, key(GUARD, hip=(r * .030, .020 + f * .030, -.140), sp=_tilt(f, r, 7), fl=foot('l'), fr=foot('r', pitch=18)), .6),
        (.16, key(GUARD, root=at(.22), hip=(.0, .020, -.085), sp=_tilt(f, r, 15), **{'f' + a: foot(a, *at(.56), lift=.11, pitch=-8), 'f' + b: foot(b, pitch=34)},
                  hl=('u', .110, -.300, .120), hr=('u', -.170, -.130, .100))),
        (.27, key(GUARD, root=at(.64), hip=(.0, .020, -.040), sp=_tilt(f, r, 8), **{'f' + a: foot(a, *at(.98), lift=.030, pitch=-6), 'f' + b: foot(b, *at(.46), lift=.130, pitch=30)},
                  hl=('u', .150, -.280, .100), hr=('u', -.210, -.120, .080))),
        (.36, key(GUARD, root=at(.92), hip=(-r * .020, .020 - f * .020, -.140), sp=_tilt(f, r, -7), **{'f' + a: foot(a, *at(1.)), 'f' + b: foot(b, *at(.90), lift=.035, pitch=18)},
                  hl=('u', .090, -.320, .150), hr=('u', -.150, -.140, .130))),
        (.44, key(stand(*at(1.)), hip=(-r * .012, .020 - f * .012, -.125), sp=_tilt(f, r, -3)), .5),
        (.58, stand(*at(1.))),
    ]
    return Clip(ks, .58, lead=dict(hips=.015), marks=dict(safe0=.04, safe1=.36, free=.44))


def flinch(f, r):
    """a blow that is felt and no more: the body gives towards (f, r) and comes back, the feet stay where they are"""
    ks = [
        (0, GUARD),
        (.05, key(GUARD, hip=(-r * .030, .020 - f * .036, -.090), hipr=(-30 + r * 6, 0, 4), sp=_tilt(f, r, 15, yaw=-9 + r * 12), gaze=(r * 9, 7 - f * 16, r * 11),
                  hl=('u', .080, -.290, .130), hr=('u', -.160, -.130, .125), sh=(8, 0, 8, 0)), .5),
        (.14, key(GUARD, hip=(-r * .040, .020 - f * .046, -.104), hipr=(-30 + r * 8, 0, 4), sp=_tilt(f, r, 19, yaw=-9 + r * 14), gaze=(-r * 4, 7 + f * 12, -r * 8),
                  hl=('u', .105, -.275, .115), hr=('u', -.175, -.130, .110), sh=(6, 0, 6, 0)), 0),
        (.30, key(GUARD, hip=(r * .006, .020 + f * .010, -.086), sp=_tilt(f, r, -3))),
        (.46, GUARD),
    ]
    return Clip(ks, .46, lead=dict(head=-.022, left=-.020, right=-.028), marks=dict(free=.19))


def flinch_head():
    """a fist in the face: the head goes back and the chin up, the shoulders after it, and she blinks it away behind her hands"""
    ks = [
        (0, GUARD),
        (.045, key(GUARD, hip=(.0, .034, -.080), hipr=(-28, 0, 1), sp=(-6, 0, -5), gaze=(6, -24, 5), hl=('u', .080, -.300, .110), hr=('u', -.170, -.170, .100), sh=(9, 0, 9, 0)), .5),
        (.13, key(GUARD, hip=(-.006, .058, -.100), hipr=(-34, 0, 0), sp=(-12, -2, -9), gaze=(-4, -8, -5), fr=foot('r', pitch=4), hl=('u', .110, -.290, .120), hr=('u', -.190, -.160, .110), sh=(9, 0, 9, 0)), 0),
        (.30, key(GUARD, hip=(.0, .024, -.092), sp=(-9, 0, 13), gaze=(0, 12, 0), hl=('u', .050, -.320, .200), hr=('u', -.115, -.180, .190))),
        (.48, GUARD),
    ]
    return Clip(ks, .48, lead=dict(trunk=-.018, hips=-.030, left=-.030, right=-.036), marks=dict(free=.20))


def flinch_gut():
    """a blow under the ribs that does not move her feet: she folds over it, elbows in"""
    ks = [
        (0, GUARD),
        (.05, key(GUARD, hip=(.0, .070, -.108), hipr=(-28, 0, 12), sp=(-8, 0, 26), gaze=(0, 22, 0), hl=('u', .110, -.260, .030), hr=('u', -.130, -.190, .010), sh=(6, 8, 6, 8)), .5),
        (.15, key(GUARD, hip=(.0, .078, -.140), hipr=(-28, 0, 14), sp=(-8, 0, 34), gaze=(0, 14, 0), hl=('u', .090, -.230, -.040), hr=('u', -.100, -.190, -.060), sh=(6, 10, 6, 10)), 0),
        (.34, key(GUARD, hip=(.0, .034, -.104), sp=(-9, 0, 14), hl=('u', .050, -.320, .130), hr=('u', -.125, -.170, .120))),
        (.52, GUARD),
    ]
    return Clip(ks, .52, lead=dict(hips=.008, head=-.030, left=-.020, right=-.020), marks=dict(free=.22))


def stagger(f, r, D=.62):
    """thrown off balance towards (f, r): the trunk goes first, the feet catch it in two steps, and she finds the stance again"""
    a, b = _order(f, r)
    at = lambda q: (f * D * q, r * D * q)
    ks = [
        (0, GUARD),
        (.055, key(GUARD, hip=(-r * .044, .020 - f * .044, -.074), sp=_tilt(f, r, 22, yaw=-9 + r * 14), gaze=(r * 12, 7 - f * 20, r * 14),
                   hl=('u', .210, -.270, .070), hr=('u', -.250, -.200, .050), al=(0, .5), ar=(0, .5), sh=(8, 0, 8, 0)), .6),
        (.20, key(GUARD, root=at(.42), hip=(-r * .028, .020 - f * .028, -.124), sp=_tilt(f, r, 30, yaw=-9 + r * 9), gaze=(-r * 6, 7 + f * 18, -r * 11),
                  **{'f' + a: foot(a, *at(.74)), 'f' + b: foot(b, pitch=30)},
                  hl=('u', .345, -.200, .130), hr=('u', -.360, -.140, .110), pl=(1, .4, -.4), pr=(-1, .4, -.4), al=(0, .2), ar=(0, .2), sh=(12, 0, 12, 0))),
        (.38, key(GUARD, root=at(.84), hip=(.0, .020, -.150), sp=_tilt(f, r, 15), gaze=(0, 7 + f * 8, -r * 4),
                  **{'f' + a: foot(a, *at(1.)), 'f' + b: foot(b, *at(.86), lift=.036, pitch=18)},
                  hl=('u', .280, -.260, .030), hr=('u', -.300, -.180, .010), al=(0, .4), ar=(0, .4))),
        (.60, key(stand(*at(1.)), hip=(r * .014, .020 + f * .014, -.118), sp=_tilt(f, r, -7), hl=('u', .110, -.320, .130), hr=('u', -.170, -.160, .110)), .7),
        (.92, stand(*at(1.))),
    ]
    return Clip(ks, .92, lead=dict(hips=.0, head=-.028, left=-.035, right=-.045), marks=dict(free=.64))


def stagger_gut():
    """the wind knocked out of her: hips thrown back, folded over the blow with both arms round it, two short steps, and she straightens slowly"""
    D = -.52
    ks = [
        (0, GUARD),
        (.055, key(GUARD, root=(D * .10, 0), hip=(.0, .110, -.110), hipr=(-26, 0, 18), sp=(-6, 0, 34), gaze=(0, 30, 0), fl=foot('l', pitch=-8), fr=foot('r', pitch=20),
                   hl=('u', .170, -.330, .040), hr=('u', -.190, -.300, .010), al=(0, .4), ar=(0, .4), sh=(8, 14, 8, 14)), .6),
        (.20, key(GUARD, root=(D * .55, 0), hip=(.0, .100, -.176), hipr=(-26, 0, 20), sp=(-6, 0, 42), gaze=(0, 10, 0), fr=foot('r', D * .85, pitch=16), fl=foot('l', D * .1, pitch=20),
                  hl=('u', .060, -.200, -.200), hr=('u', -.070, -.180, -.230), pl=(1, .2, -.6), pr=(-1, .2, -.6), al=(0, .6), ar=(0, .6), sh=(6, 14, 6, 14))),
        (.40, key(GUARD, root=(D * .95, 0), hip=(.0, .080, -.200), hipr=(-28, 0, 18), sp=(-8, 0, 40), gaze=(0, 16, 0), fr=foot('r', D, pitch=14), fl=foot('l', D * .9, lift=.012, pitch=4),
                  hl=('u', .050, -.190, -.220), hr=('u', -.060, -.170, -.240), pl=(1, .2, -.6), pr=(-1, .2, -.6), al=(0, .7), ar=(0, .7), sh=(6, 12, 6, 12))),
        (.70, key(stand(D), hip=(.0, .044, -.130), hipr=(-29, 0, 9), sp=(-9, 0, 20), gaze=(0, 8, 0), hl=('u', .050, -.290, .060), hr=('u', -.090, -.190, -.040))),
        (1.02, stand(D)),
    ]
    return Clip(ks, 1.02, lead=dict(hips=.012, head=-.030, left=-.025, right=-.032), marks=dict(free=.72))


def stagger_spin(s):
    """a hook across the jaw: the head is whipped round to her left (s=1) or right (-1), the shoulders after it, and she reels a step that way"""
    f, r = -.34, -s * .34
    a, b = ('l', 'r') if s > 0 else ('r', 'l')
    at = lambda q: (f * q, r * q)
    ks = [
        (0, GUARD),
        (.05, key(GUARD, hip=(s * .010, .034, -.078), hipr=(-30 + s * 8, 0, 3), sp=(-9 + s * 18, s * 6, 6), gaze=(s * 52, -4, s * 16), hl=('u', .130, -.300, .100), hr=('u', -.180, -.190, .090), al=(0, .5), ar=(0, .5), sh=(8, 0, 8, 0)), .6),
        (.18, key(GUARD, root=at(.40), hip=(s * .034, .040, -.124), hipr=(-30 + s * 30, s * 5, 7), sp=(-9 + s * 38, s * 15, 19), gaze=(s * 74, 18, s * 10), **{'f' + a: foot(a, *at(.85), lift=.012, yaw=GUARD[AT['f' + a]][4] + 14), 'f' + b: foot(b, pitch=30)},
                  hl=('u', .300 - s * .04, -.250, .060), hr=('u', -.300 - s * .04, -.170, .030), pl=(1, .4, -.4), pr=(-1, .4, -.4), al=(0, .2), ar=(0, .2), sh=(10, 0, 10, 0))),
        (.36, key(GUARD, root=at(.88), hip=(s * .024, .030, -.166), hipr=(-30 + s * 24, s * 4, 10), sp=(-9 + s * 26, s * 11, 27), gaze=(s * 34, 24, 0), **{'f' + a: foot(a, *at(1), yaw=GUARD[AT['f' + a]][4] + 10), 'f' + b: foot(b, *at(.80), lift=.034, pitch=20)},
                  hl=('u', .220, -.260, -.020), hr=('u', -.240, -.190, -.030), al=(0, .4), ar=(0, .4))),
        (.62, key(stand(*at(1)), hip=(.0, .026, -.112), hipr=(-34, 0, 5), sp=(-13, 0, 12), gaze=(-s * 4, 6, 0), hl=('u', .070, -.330, .140), hr=('u', -.140, -.170, .120))),
        (.94, stand(*at(1))),
    ]
    return Clip(ks, .94, lead=dict(head=.012, trunk=.0, hips=-.022, left=-.035, right=-.040), marks=dict(free=.66))


def stagger_up():
    """caught under the chin: the head snaps back, the chest opens and lifts off the heels, arms flung up, and she totters back three steps"""
    D = -.78
    ks = [
        (0, GUARD),
        (.05, key(GUARD, hip=(.0, .000, -.046), hipr=(-28, 0, -6), sp=(-8, 0, -14), gaze=(2, -44, 3), hl=('u', .180, -.340, .160), hr=('u', -.220, -.270, .140), al=(0, .4), ar=(0, .4), sh=(10, 0, 10, 0)), .6),
        (.17, key(GUARD, root=(D * .24, 0), hip=(.0, .020, -.036), hipr=(-24, 0, -14), sp=(-4, 0, -26), gaze=(0, -46, -3), fl=foot('l', pitch=10), fr=foot('r', D * .45, lift=.030, pitch=10),
                  hl=('u', .370, -.270, .210), hr=('u', -.390, -.200, .190), pl=(1, .3, -.5), pr=(-1, .3, -.5), al=(0, .1), ar=(0, .1), sh=(14, -6, 14, -6))),
        (.34, key(GUARD, root=(D * .60, 0), hip=(.0, .060, -.110), hipr=(-26, 0, -6), sp=(-6, 0, -10), gaze=(0, -16, 2), fr=foot('r', D * .72, pitch=8), fl=foot('l', D * .5, lift=.045, pitch=4),
                  hl=('u', .380, -.200, .090), hr=('u', -.390, -.130, .070), pl=(1, .4, -.4), pr=(-1, .4, -.4), al=(0, .2), ar=(0, .2), sh=(10, -2, 10, -2))),
        (.54, key(GUARD, root=(D * .92, 0), hip=(.0, .050, -.160), hipr=(-30, 0, 7), sp=(-9, 0, 20), gaze=(0, 10, 0), fr=foot('r', D, lift=.008, pitch=12), fl=foot('l', D * .95), hl=('u', .220, -.290, .010), hr=('u', -.250, -.200, -.010), al=(0, .5), ar=(0, .5))),
        (.80, key(stand(D), hip=(.0, .026, -.104), sp=(-9, 0, 13), hl=('u', .070, -.330, .140), hr=('u', -.140, -.170, .130))),
        (1.12, stand(D)),
    ]
    return Clip(ks, 1.12, lead=dict(head=.014, hips=-.020, left=-.030, right=-.038), marks=dict(free=.80))


# lying on her back where she fell, one knee up
DOWN = key(root=(-.95, 0), hip=(.0, .0, -.835), hipr=(0, 0, -86), sp=(0, 0, -3), gaze=(14, -82, 0),
           fl=(.060, -.130, 0, -72, 24), fr=(.040, -.290, 0, -58, 14), kl=(.25, -.2, 1), kr=(-.2, -.2, 1),
           hl=('m', .430, .240, .050), hr=('m', -.380, .100, .050), pl=(1, .3, -.3), pr=(-1, .3, -.3), al=(0, .25), ar=(0, .25))


def knockdown():
    """off her feet and onto her back: the trunk is driven back, the feet leave the sand, seat then shoulders land, and the legs fall after"""
    ks = [
        (0, GUARD),
        (.06, key(GUARD, hip=(.0, .055, -.074), sp=(-9, 0, -12), gaze=(0, 24, 0), hl=('u', .180, -.300, .080), hr=('u', -.220, -.230, .060), al=(0, .5), ar=(0, .5)), .6),
        (.22, key(GUARD, root=(-.34, 0), hip=(.0, .060, -.270), hipr=(-14, 0, -34), sp=(-4, 0, -14), gaze=(0, 34, 0),
                  fl=(.030, -.050, .120, -20, 0), fr=(.050, .250, .050, 20, 30), kl=(.1, -1, .3), kr=(-.1, -1, .3),
                  hl=('u', .330, -.330, .100), hr=('u', -.350, -.300, .080), pl=(1, .2, -.3), pr=(-1, .2, -.3), al=(0, .2), ar=(0, .2), sh=(12, 6, 12, 6))),
        (.40, key(DOWN, root=(-.74, 0), hip=(.0, .020, -.800), hipr=(-4, 0, -58), sp=(0, 0, 22), gaze=(4, 30, 0),
                  fl=(.050, .200, .420, -30, 10), fr=(.040, .240, .300, -10, 10), kl=(.15, -.6, 1), kr=(-.15, -.6, 1),
                  hl=('m', .420, -.180, .300), hr=('m', -.420, -.160, .260), pl=(1, .5, -.2), pr=(-1, .5, -.2))),
        (.54, key(DOWN, root=(-.90, 0), hipr=(0, 0, -84), sp=(0, 0, 6), gaze=(8, -30, 0),
                  fl=(.060, .080, .300, -50, 16), fr=(.040, -.060, .200, -40, 12), kl=(.2, -.4, 1), kr=(-.2, -.4, 1),
                  hl=('m', .440, .160, .090), hr=('m', -.400, .060, .080)), .7),
        (.78, key(DOWN, fl=(.060, -.120, .030, -70, 24), fr=(.040, -.290, 0, -58, 14))),
        (1.00, DOWN),
    ]
    return Clip(ks, 1.00, lead=dict(head=-.030), marks=dict(down=.54))


def get_up():
    """from her back to her feet: sits up onto her hands, draws the feet under her, rocks forward over them and rises into the stance"""
    F = .30
    R0 = DOWN[AT['root']][0]
    at = lambda f: (R0 + f, 0)
    ft = lambda S, f, **kw: foot(S, R0 + f, **kw)
    ks = [
        (0, DOWN),
        (.30, key(DOWN, hip=(.0, .020, -.815), hipr=(0, 0, -48), sp=(0, 0, 38), gaze=(0, 4, 0),
                  fl=(.060, .440, 0, 0, 14), fr=(.060, .520, 0, 0, 18), kl=(.3, -.5, 1), kr=(-.3, -.5, 1),
                  hl=('m', .300, .260, .040), hr=('m', -.300, .280, .040), pl=(1, 1, -.2), pr=(-1, 1, -.2), al=(0, .1), ar=(0, .1)), .7),
        (.58, key(GUARD, root=at(F), hip=(.0, -.070, -.500), hipr=(-10, 0, 26), sp=(-4, 0, 30), gaze=(0, -4, 0),
                  fl=ft('l', F, yaw=6), fr=ft('r', F - .28, pitch=34, yaw=20), kl=(.5, -1, 0), kr=(-.5, -1, 0),
                  hl=('u', .200, -.330, -.060), hr=('u', -.220, -.300, -.080), al=(0, .3), ar=(0, .3))),
        (.86, key(GUARD, root=at(F), hip=(.0, .000, -.240), hipr=(-22, 0, 12), sp=(-7, 0, 16), fl=ft('l', F), fr=ft('r', F - .12, lift=.030, pitch=24),
                  hl=('u', .090, -.330, .100), hr=('u', -.160, -.200, .080))),
        (1.20, stand(*at(F))),
    ]
    return Clip(ks, 1.20, lead=dict(head=.020), marks=dict(free=1.00))


# lying on her face where she fell, the arms bent beside her
PRONE = key(root=(0, 0), hip=(.0, .0, -.830), hipr=(0, 0, 86), sp=(0, 0, -6), gaze=(0, 52, 0),
            fl=(.050, .985, 0, 76, 14), fr=(.060, .960, 0, 72, 18), kl=(.25, -.1, -1), kr=(-.25, -.1, -1),
            hl=('m', .330, -.420, .050), hr=('m', -.350, -.330, .050), pl=(1, .6, .5), pr=(-1, .6, .5), al=(0, .15), ar=(0, .15))


def fall_front():
    """struck from behind: the arms fly out before her to break the fall and fold as she lands. In the game the body falls by its own weight;
    this is what the muscles try to do on the way"""
    ks = [
        (0, GUARD),
        (.14, key(GUARD, hip=(.0, .000, -.120), sp=(-4, 0, 6), gaze=(0, -14, 0), hl=('u', .190, -.400, .010), hr=('u', -.210, -.400, .000), pl=(1, .3, -.3), pr=(-1, .3, -.3),
                  al=(0, .1), ar=(0, .1), sh=(6, 10, 6, 10)), .6),
        (.40, key(PRONE, hip=(.0, .0, -.700), hipr=(0, 0, 70), gaze=(0, 30, 0), fl=(.050, .900, 0, 60, 14), fr=(.060, .820, .05, 60, 18),
                  hl=('m', .260, -.700, .060), hr=('m', -.280, -.680, .060))),
        (.70, PRONE),
        (.90, PRONE),
    ]
    return Clip(ks, .90, marks=dict(down=.55))


def get_up_front():
    """from her face to her feet: pushes the chest off the sand, draws one knee under her, then the other foot, and rises into the stance"""
    F = .06
    ks = [
        (0, PRONE),
        (.30, key(PRONE, hip=(.0, .010, -.770), hipr=(0, 0, 70), sp=(0, 0, -22), gaze=(0, 22, 0),
                  hl=('m', .240, -.430, .050), hr=('m', -.250, -.400, .050), pl=(1, .8, .2), pr=(-1, .8, .2), sh=(6, 0, 6, 0)), .7),
        (.62, key(PRONE, hip=(.0, .100, -.480), hipr=(-6, 0, 58), sp=(-4, 0, 6), gaze=(0, 20, 0),
                  fl=(.100, .080, .040, 24, 4), fr=(.070, .620, 0, 60, 14), kl=(.45, -1, -.1), kr=(-.2, -.8, -.6),
                  hl=('m', .200, -.470, .050), hr=('m', -.220, -.450, .050), pl=(1, .5, -.1), pr=(-1, .5, -.1)), .7),
        (.92, key(GUARD, root=(F, 0), hip=(.0, .030, -.380), hipr=(-14, 0, 24), sp=(-6, 0, 26), gaze=(0, 0, 0),
                  fl=foot('l', F), fr=(.060, .330, 0, 38, 28), kl=(.4, -1, 0), kr=(-.4, -1, -.1),
                  hl=('u', .170, -.340, -.040), hr=('u', -.190, -.280, -.060), al=(0, .3), ar=(0, .3))),
        (1.16, key(GUARD, root=(F, 0), hip=(.0, .010, -.190), hipr=(-24, 0, 10), sp=(-8, 0, 14), fl=foot('l', F), fr=foot('r', F - .03, lift=.020, pitch=22),
                   hl=('u', .080, -.340, .110), hr=('u', -.150, -.190, .100))),
        (1.45, stand(F)),
    ]
    return Clip(ks, 1.45, lead=dict(head=.020), marks=dict(free=1.22))


def strafe(f, r, T=.52, V=1.25, n=12):
    """stepping in the stance without the feet ever crossing: one foot reaches, the other closes, and going sideways the stance widens to make
    room. In place; the game moves her at V. The left foot swings in the same part of every one of the four, so they can be mixed"""
    a, b = "l", "r"
    duty, wide = .58, .170 * abs(r)
    reach = V * T * duty
    ks = []
    for i in range(n):
        t = i / n
        ft = {}
        for S, ph in ((a, 0.), (b, .5)):
            q = (t - ph) % 1.
            if q < duty:
                d, lift = .5 - q / duty, 0.
            else:
                w = (q - duty) / (1 - duty)
                d, lift = -.5 + w * w * (3 - 2 * w), .050 * np.sin(pi * w) ** 1.2
            ft['f' + S] = foot(S, f * reach * d, r * reach * d, lift, wide=wide)
        bob = np.cos(4 * pi * (t - .08))
        sway = np.cos(2 * pi * (t - .30))
        ks.append((t * T, key(GUARD, hip=(.010 * sway * abs(f) + .012 * sway * abs(r), .020, -.086 - .010 * bob), hipr=(-30 + 2.5 * sway * abs(f), 0, 4 + 2 * f),
                              sp=(-9 - 2.5 * sway * abs(f), -1.5 * sway * abs(r), 9 + 1.2 * bob),
                              hl=('u', .040, -.350, .180 + .005 * bob), hr=('u', -.125, -.150, .165 - .004 * bob), **ft)))
    return Clip(ks, T, loop=True, speed=V)


# ------------------------------------------------------------------ the salvage hook
import wp_hook as WH
SPAN = WH.SPAN
# places on the hook, in its own axes (beak, side, head) from the rear hand's grip: the point of the spike, the bow of the beak, and the
# shaft a stride below the head, which is as far down as it still hurts
TOOL = dict(tip=(0, 0, WH.LEN - WH.GRIP), beak=(WH.BEAK[0], 0, WH.BEAK[1] - WH.GRIP), shaft=(0, 0, 1.00 - WH.GRIP))


def hold(base, at, d, span=SPAN, turn=(0, 0), beak=(0, 0, 0), **kw):
    """the hook in both hands: the rear hand's grip at `at` (('u' | 'm', x, y, z)), its head towards d, the leading hand `span` further up"""
    return key(base, hr=at, td=d, th=1, tl=1, ts=span, tr=turn, tb=beak, al=(0, .85), ar=(0, .85), **kw)


# the head towards the other's face, the butt at her right hip: everything with the hook starts from here and comes back to it
HGUARD = hold(GUARD, ('u', -.235, .130, -.275), (.20, -.90, .38), pl=(.7, .2, -1), pr=(-.6, .8, -.5), sh=(3, 4, 3, -4))
# the shaft slantwise before her, high on the left: what comes at her head or her body meets wood
HBLOCK = hold(BLOCK, ('u', -.270, -.235, -.110), (.76, -.06, .64), span=.66, pl=(.9, .2, -.6), pr=(-.6, .3, -1), sh=(8, 4, 6, 4))
KUP = dict(kl=(.25, -.2, 1), kr=(-.2, -.2, 1))                        # knees to the sky, for whoever lies on their back
# on her back, the hook still in her right fist, lying in the sand beside her
HDOWN = key(DOWN, **KUP, hr=('m', -.360, .060, .040), td=(-.10, -.99, .03), th=1, tl=0, ts=SPAN, ar=(0, .85), pr=(-1, .3, -.3))


def armed(fn, *a, kit=None, **kw):
    """a bare-hand move drawn again with the hook (or with another weapon's stance, guard and fall): the same feet, hips and trunk, and
    the hands kept where the weapon has them"""
    global GUARD, BLOCK, DOWN, HANDS
    keep = GUARD, BLOCK, DOWN
    (GUARD, BLOCK, DOWN), HANDS = kit or (HGUARD, HBLOCK, HDOWN), False
    try:
        return fn(*a, **kw)
    finally:
        (GUARD, BLOCK, DOWN), HANDS = keep, True


def hstand(f=0., r=0., **kw):
    """the hook's stance, f ahead and r to the right of where the clip began"""
    return key(HGUARD, root=(f, r), fl=foot('l', f, r), fr=foot('r', f, r), **kw)


def hook_parry():
    """the shaft meets the blow slantwise and is swept across from her left to her right: the other weapon goes with it"""
    S = .06
    sh = dict(pl=(.9, .2, -.6), pr=(-.6, .3, -1), span=.66)
    ks = [
        (0, hold(BLOCK, ('u', -.285, -.215, -.110), (.70, .06, .71), sp=(-14, 0, 14), **sh)),
        (.05, hold(BLOCK, ('u', -.300, -.170, -.140), (.62, .16, .77), hip=(-.010, .040, -.114), sp=(-22, 0, 13), **sh), .5),
        (.115, hold(BLOCK, ('u', -.180, -.330, -.030), (.80, -.52, .30), root=(S * .7, 0), hip=(.006, .0, -.104), hipr=(-14, 0, 5), sp=(12, 0, 10), fl=foot('l', S, lift=.010), **sh), .5),
        (.19, hold(BLOCK, ('u', -.120, -.340, .000), (.86, -.50, .08), root=(S, 0), hip=(.010, -.006, -.108), hipr=(-10, 0, 5), sp=(20, 0, 10), fl=foot('l', S), **sh), .6),
        (.52, hstand(S)),
    ]
    return Clip(ks, .52, lead=dict(hips=.012, trunk=.006), marks=dict(free=.21))


def hook_light_1():
    """thrust: the rear hand drives the shaft through the leading one, behind a short step, and the spike goes in at the chest"""
    S = .22
    ks = [
        (0, HGUARD),
        (.11, hold(GUARD, ('u', -.250, .190, -.250), (.17, -.92, .35), root=(S * .2, 0), hip=(.0, .050, -.092), hipr=(-40, 0, 3), sp=(-14, 0, 7),
                   fl=foot('l', S * .4, lift=.034, pitch=-6), pl=(.7, .2, -1), pr=(-.6, .8, -.5)), .6),
        (.22, hold(GUARD, ('m', -.125, -.300, 1.150), (.05, -.994, .10), span=.36, beak=(0, 0, -1), root=(S * .92, 0), hip=(.0, -.040, -.112), hipr=(-6, 0, 7), sp=(8, 2, 17), gaze=(0, 10, 0),
                   fl=foot('l', S), fr=foot('r', pitch=34, yaw=20), pl=(.8, .1, -.6), pr=(-1, .2, -.25), sh=(5, 12, 5, 10)), .6),
        (.28, hold(GUARD, ('m', -.120, -.330, 1.150), (.05, -.995, .09), span=.33, beak=(0, 0, -1), root=(S, 0), hip=(.0, -.050, -.114), hipr=(-4, 0, 7), sp=(10, 2, 18), gaze=(0, 10, 0),
                   fl=foot('l', S), fr=foot('r', pitch=38, yaw=18), pl=(.8, .1, -.6), pr=(-1, .2, -.25), sh=(5, 12, 5, 12)), 0),
        (.48, hold(GUARD, ('u', -.240, .060, -.260), (.18, -.93, .32), span=.52, root=(S, 0), hip=(.0, .004, -.092), hipr=(-22, 0, 5), sp=(-4, 0, 11),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.030, pitch=24), pl=(.7, .2, -1), pr=(-.6, .8, -.5))),
        (.72, hstand(S)),
    ]
    return Clip(ks, .72, lead=dict(hips=.020), marks=dict(hit0=.17, hit1=.28, chain=.36, free=.52), limb='hand_r', tool='tip', past=.22)


def hook_light_2():
    """sweep: drawn back to her right, then swung flat across at the height of the ribs, the beak leading"""
    S = .30
    ks = [
        (0, HGUARD),
        (.15, hold(GUARD, ('u', -.150, .170, -.120), (-.40, -.80, .44), span=.56, hip=(-.010, .050, -.094), hipr=(-50, -2, 3), sp=(-24, -3, 6), gaze=(8, 8, 0),
                   fl=foot('l', pitch=-4), pl=(.8, .3, -.6), pr=(-.4, 1, -.3), sh=(4, 10, 6, -6)), .6),
        (.25, hold(GUARD, ('u', -.215, -.100, -.170), (.02, -.975, .22), span=.58, beak=(1, 0, -.3), root=(S * .7, 0), hip=(.0, .004, -.104), hipr=(-24, 0, 6), sp=(-4, 1, 12), gaze=(2, 9, 0),
                   fl=foot('l', S, lift=.020), fr=foot('r', pitch=24), pl=(.8, .2, -.8), pr=(-.6, .6, -.6)), 1),
        (.32, hold(GUARD, ('u', -.150, -.220, -.170), (.56, -.80, .20), span=.54, beak=(1, 0, -.3), root=(S, 0), hip=(.006, -.030, -.108), hipr=(2, 0, 7), sp=(16, 3, 13), gaze=(-4, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=36, yaw=22), pl=(1, .2, -.5), pr=(-.7, .2, -.8), sh=(6, -4, 5, 10)), .8),
        (.40, hold(GUARD, ('u', -.090, -.260, -.160), (.82, -.52, .22), span=.50, beak=(1, 0, -.3), root=(S, 0), hip=(.010, -.040, -.108), hipr=(14, 0, 7), sp=(26, 4, 13), gaze=(-8, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=42, yaw=14), pl=(1, .3, -.4), pr=(-.7, .1, -.8), sh=(6, -6, 5, 12)), 0),
        (.62, hold(GUARD, ('u', -.200, .020, -.240), (.40, -.84, .34), root=(S, 0), hip=(.0, .010, -.092), hipr=(-14, 0, 5), sp=(4, 1, 10),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.028, pitch=22), pl=(.8, .2, -.8), pr=(-.6, .6, -.6))),
        (.84, hstand(S)),
    ]
    return Clip(ks, .84, lead=dict(hips=.025), marks=dict(hit0=.24, hit1=.37, chain=.46, free=.62), limb='hand_r', tool='beak')


def hook_light_3():
    """chop: up over the left shoulder and down slantwise, the beak coming down on shoulder and ribs"""
    S = .30
    ks = [
        (0, HGUARD),
        (.17, hold(GUARD, ('u', -.060, -.130, .060), (.46, .22, .86), span=.52, hip=(.008, .046, -.090), hipr=(-12, 2, 2), sp=(6, 4, 2), gaze=(-4, 4, 0),
                   fl=foot('l', pitch=-4), pl=(1, .1, -.3), pr=(-.6, .1, -.9), sh=(8, -4, 6, 6)), .6),
        (.29, hold(GUARD, ('u', -.130, -.200, .020), (.16, -.70, .70), span=.54, root=(S * .75, 0), hip=(.0, .0, -.104), hipr=(-26, 0, 6), sp=(-8, 0, 14), gaze=(0, 9, 0),
                   fl=foot('l', S, lift=.020), fr=foot('r', pitch=26), pl=(.9, .2, -.5), pr=(-.7, .3, -.7)), 1),
        (.36, hold(GUARD, ('u', -.200, -.250, -.200), (-.06, -.99, .12), span=.56, root=(S, 0), hip=(.0, -.020, -.126), hipr=(-38, 0, 8), sp=(-16, -2, 22), gaze=(2, 12, 0),
                   fl=foot('l', S), fr=foot('r', pitch=34, yaw=30), pl=(.8, .2, -.7), pr=(-.7, .5, -.5), sh=(6, 8, 5, 4)), .8),
        (.43, hold(GUARD, ('u', -.240, -.190, -.300), (-.14, -.97, -.18), span=.58, root=(S, 0), hip=(.0, -.024, -.140), hipr=(-44, 0, 9), sp=(-20, -3, 27), gaze=(4, 12, 0),
                   fl=foot('l', S), fr=foot('r', pitch=36, yaw=32), pl=(.8, .2, -.7), pr=(-.7, .6, -.4), sh=(6, 8, 5, 2)), 0),
        (.68, hold(GUARD, ('u', -.240, .060, -.290), (.10, -.95, .22), root=(S, 0), hip=(.0, .010, -.100), hipr=(-34, 0, 5), sp=(-12, 0, 13),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.028, pitch=22), pl=(.7, .2, -1), pr=(-.6, .8, -.5))),
        (.92, hstand(S)),
    ]
    return Clip(ks, .92, lead=dict(hips=.025), marks=dict(hit0=.28, hit1=.42, chain=.52, free=.68), limb='hand_r', tool='beak')


def hook_heavy():
    """overhead: she sits back with the hook over her right shoulder, steps in, and brings its whole length down from as high as it goes"""
    S = .34
    ks = [
        (0, HGUARD),
        (.24, hold(GUARD, ('u', -.170, -.040, .000), (-.12, .46, .88), span=.50, hip=(-.016, .078, -.112), hipr=(-46, -2, 1), sp=(-18, -4, -5), gaze=(0, 2, 0),
                   fl=foot('l', pitch=-6), fr=foot('r', pitch=0), pl=(.9, .1, -.5), pr=(-.8, .6, -.3), sh=(8, 0, 10, -8)), .5),
        (.39, hold(GUARD, ('u', -.130, -.150, .130), (-.02, -.06, .998), span=.48, root=(S * .55, 0), hip=(.0, .020, -.094), hipr=(-34, 0, 5), sp=(-12, -2, 2), gaze=(0, 6, 0),
                   fl=foot('l', S, lift=.030, pitch=-10), fr=foot('r', pitch=30), pl=(.9, .1, -.4), pr=(-.8, .3, -.5), sh=(10, 0, 12, 0)), 1),
        (.48, hold(GUARD, ('u', -.170, -.230, -.130), (.02, -.90, .44), span=.52, root=(S * .94, 0), hip=(.0, -.030, -.130), hipr=(-30, 0, 9), sp=(-8, 0, 24), gaze=(0, 12, 0),
                   fl=foot('l', S), fr=foot('r', pitch=44, yaw=24), pl=(.8, .2, -.6), pr=(-.7, .4, -.6), sh=(6, 8, 6, 8)), .8),
        (.56, hold(GUARD, ('u', -.190, -.200, -.340), (.02, -.975, -.22), span=.56, root=(S, 0), hip=(.0, -.040, -.168), hipr=(-30, 0, 11), sp=(-8, 0, 34), gaze=(0, 8, 0),
                   fl=foot('l', S), fr=foot('r', .08, lift=.02, pitch=40, yaw=24), pl=(.8, .2, -.6), pr=(-.7, .5, -.5), sh=(6, 8, 6, 8)), 0),
        (.88, hold(GUARD, ('u', -.240, .040, -.300), (.14, -.94, .20), root=(S, 0), hip=(.0, .0, -.108), hipr=(-30, 0, 6), sp=(-9, 0, 15),
                   fl=foot('l', S), fr=foot('r', S * .7, pitch=20), pl=(.7, .2, -1), pr=(-.6, .8, -.5))),
        (1.24, hstand(S)),
    ]
    return Clip(ks, 1.24, lead=dict(hips=.030), marks=dict(hit0=.42, hit1=.56, chain=.72, free=.88), limb='hand_r', tool='beak')


def hook_heavy_fwd():
    """the leg: she goes in low, lays the beak behind the other's knee and rips it back towards her right hip, stepping away as she pulls"""
    S, B = .30, .20
    ks = [
        (0, HGUARD),
        (.16, hold(GUARD, ('u', -.220, .000, -.230), (.26, -.92, -.20), root=(S * .3, 0), hip=(.0, .020, -.150), hipr=(-30, 0, 8), sp=(-8, 0, 20), gaze=(0, 16, 0),
                   fl=foot('l', S * .5, lift=.030, pitch=-6), pl=(.7, .2, -1), pr=(-1, .4, -.1)), .6),
        (.30, hold(GUARD, ('u', -.170, -.210, -.230), (.22, -.93, -.29), span=.50, beak=(.5, 0, -.5), root=(S, 0), hip=(.0, -.050, -.190), hipr=(-20, 0, 10), sp=(2, 2, 30), gaze=(0, 12, 0),
                   fl=foot('l', S), fr=foot('r', pitch=40, yaw=22), pl=(.8, .2, -.6), pr=(-1, .1, .1), sh=(6, 10, 6, 10)), .5),
        (.40, hold(GUARD, ('u', -.160, -.220, -.230), (.12, -.95, -.29), span=.50, beak=(1, 0, 0), root=(S, 0), hip=(.0, -.054, -.192), hipr=(-20, 0, 10), sp=(2, 2, 30), gaze=(0, 12, 0),
                   fl=foot('l', S), fr=foot('r', pitch=40, yaw=22), pl=(.8, .2, -.6), pr=(-1, .1, .1), sh=(6, 10, 6, 10)), 0),
        (.52, hold(GUARD, ('u', -.300, .200, -.230), (.10, -.97, -.22), span=.60, beak=(1, 0, 0), root=(S - B * .8, 0), hip=(-.010, .060, -.150), hipr=(-50, 0, 6), sp=(-24, -2, 16), gaze=(6, 12, 0),
                   fl=foot('l', S - B * .6, lift=.030), fr=foot('r', -B, pitch=10), pl=(.7, .2, -1), pr=(-.4, 1, -.3), sh=(4, 6, 8, -8)), .8),
        (.60, hold(GUARD, ('u', -.330, .260, -.190), (.12, -.96, -.16), span=.62, beak=(1, 0, 0), root=(S - B, 0), hip=(-.012, .070, -.136), hipr=(-56, 0, 5), sp=(-28, -2, 12), gaze=(8, 12, 0),
                   fl=foot('l', S - B), fr=foot('r', -B), pl=(.7, .2, -1), pr=(-.4, 1, -.3), sh=(4, 6, 8, -10)), 0),
        (.84, hold(GUARD, ('u', -.250, .130, -.270), (.20, -.92, .26), root=(S - B, 0), hip=(.0, .030, -.098), hipr=(-36, 0, 5), sp=(-12, 0, 11),
                   fl=foot('l', S - B), fr=foot('r', S - B, lift=.025, pitch=16), pl=(.7, .2, -1), pr=(-.6, .8, -.5))),
        (1.06, hstand(S - B)),
    ]
    return Clip(ks, 1.06, lead=dict(hips=.020), marks=dict(hit0=.41, hit1=.56, chain=.70, free=.84), limb='hand_r', tool='beak', past=.30)


def hook_finish():
    """on someone who lies beaten: she steps up to him, draws the hook back past her right shoulder with its spike on him, and drives it down
    through his chest, leaning over the shaft with her weight on it; then she works it loose"""
    S = .26
    d = (.10, -.74, -.67)
    ks = [
        (0, HGUARD),
        (.26, hold(GUARD, ('m', -.290, .230, 1.350), d, span=.50, beak=(1, 0, 0), root=(S * .6, 0), hip=(.0, .040, -.030), hipr=(-40, 0, 2), sp=(-16, 0, 0), gaze=(0, 34, 0),
                   fl=foot('l', S, lift=.030, pitch=-8), fr=foot('r', pitch=24), pl=(.9, .2, -.5), pr=(-1, .8, .1), sh=(8, 6, 12, -8)), .4),
        (.36, hold(GUARD, ('m', -.225, -.013, 1.184), d, span=.46, beak=(1, 0, 0), root=(S, 0), hip=(.0, -.010, -.060), hipr=(-26, 0, 6), sp=(-6, 0, 14), gaze=(0, 32, 0),
                   fl=foot('l', S), fr=foot('r', pitch=36, yaw=24), pl=(.9, .2, -.5), pr=(-1, .7, .1), sh=(8, 6, 10, 2)), 1),
        (.43, hold(GUARD, ('m', -.175, -.235, .983), d, span=.40, beak=(1, 0, 0), root=(S, 0), hip=(.0, -.050, -.100), hipr=(-14, 0, 10), sp=(2, 0, 30), gaze=(0, 26, 0),
                   fl=foot('l', S), fr=foot('r', pitch=44, yaw=24), pl=(.9, .2, -.3), pr=(-1, .5, .1), sh=(8, 8, 10, 8)), .5),
        (.54, hold(GUARD, ('m', -.171, -.265, .956), d, span=.40, beak=(1, 0, 0), root=(S, 0), hip=(.0, -.060, -.130), hipr=(-14, 0, 11), sp=(2, 0, 34), gaze=(0, 24, 0),
                   fl=foot('l', S), fr=foot('r', pitch=46, yaw=24), pl=(.9, .2, -.3), pr=(-1, .5, .1), sh=(8, 8, 10, 8)), 0),
        (.82, hold(GUARD, ('m', -.176, -.260, .960), d, span=.40, beak=(1, -1.2, 0), root=(S, 0), hip=(.006, -.058, -.126), hipr=(-10, 0, 11), sp=(6, 2, 33), gaze=(0, 24, 0),
                   fl=foot('l', S), fr=foot('r', pitch=46, yaw=24), pl=(.9, .2, -.3), pr=(-1, .5, .1), sh=(8, 8, 10, 8)), 0),
        (1.00, hold(GUARD, ('m', -.210, .024, 1.217), d, span=.46, beak=(1, -.4, 0), root=(S, 0), hip=(.0, .010, -.070), hipr=(-28, 0, 6), sp=(-8, 0, 14), gaze=(0, 26, 0),
                    fl=foot('l', S), fr=foot('r', .10, pitch=30, yaw=30), pl=(.9, .2, -.5), pr=(-1, .7, .1)), .6),
        (1.26, hold(GUARD, ('u', -.240, .090, -.250), (.16, -.86, .10), root=(S, 0), hip=(.0, .020, -.086), sp=(-9, 0, 12), gaze=(0, 18, 0),
                    fl=foot('l', S), fr=foot('r', S * .7, lift=.025, pitch=18), pl=(.7, .2, -1), pr=(-.6, .8, -.5))),
        (1.50, hstand(S)),
    ]
    return Clip(ks, 1.50, lead=dict(hips=.020), marks=dict(hit0=.36, hit1=.46, kill=.43, chain=1.05, free=1.26), limb='hand_r', tool='tip', past=0.)


# what is left of someone the spike went through
DEAD = key(DOWN, hip=(.0, .0, -.845), hipr=(5, 0, -88), sp=(0, 3, -3), gaze=(40, -74, 0),
           fl=(.150, -.080, 0, -82, 56), fr=(.120, -.200, 0, -84, 50), kl=(1, -.3, .4), kr=(-1, -.3, .4),
           hl=('m', .520, .100, .045), hr=('m', -.500, .260, .045), pl=(1, .3, -.3), pr=(-1, .3, -.3), al=(0, .1), ar=(0, .1))


def finished():
    """the one on the ground when the spike comes down: the body folds up round it, shakes, and lets go"""
    ks = [
        (0, DOWN),
        (.06, key(DOWN, **KUP, hip=(.0, .0, -.830), hipr=(0, 0, -80), sp=(0, 0, 16), gaze=(6, -40, 0), fl=(.060, -.100, .100, -60, 24), fr=(.040, -.240, .120, -50, 14),
                  hl=('m', .400, .180, .180), hr=('m', -.360, .060, .200), al=(0, .7), ar=(0, .7)), .6),
        (.17, key(DOWN, **KUP, hip=(.0, .0, -.826), hipr=(0, 0, -76), sp=(0, 0, 26), gaze=(4, -8, 0), fl=(.070, -.060, .200, -46, 24), fr=(.040, -.180, .240, -38, 14),
                  hl=('m', .300, .020, .240), hr=('m', -.280, -.060, .260), pl=(1, .6, -.1), pr=(-1, .6, -.1), al=(0, .9), ar=(0, .9)), 0),
        (.34, key(DOWN, **KUP, hip=(.0, .0, -.832), hipr=(2, 0, -82), sp=(0, 1, 12), gaze=(14, -34, 0), fl=(.090, -.090, .090, -64, 36), fr=(.070, -.210, .110, -58, 28),
                  hl=('m', .420, .060, .140), hr=('m', -.400, .100, .150), al=(0, .5), ar=(0, .5))),
        (.62, key(DEAD, kl=(1, -.3, .4), kr=(-1, -.3, .4), sp=(0, 3, 1), gaze=(32, -70, 0), fl=(.150, -.080, .012, -80, 52), hl=('m', .510, .100, .050)), .6),
        (.90, DEAD),
        (1.20, DEAD),
    ]
    return Clip(ks, 1.20, lead=dict(head=-.030), marks=dict(down=.62))


def hook_carry():
    """walking with it: the shaft on her right shoulder, the rear grip in her hand before her chest. Only the right arm of this is used"""
    k = key(root=(0, 0), fl=(0, 0, 0, 0, 0), fr=(0, 0, 0, 0, 0), pl=(.55, .35, -1), pr=(-.5, .2, -1), hl=('u', .220, -.060, -.380), hr=('m', -.195, -.200, 1.190),
            td=(-.10, .62, .78), th=1, tl=0, ts=SPAN, ar=(0, .85), al=(0, .2))
    return Clip([(0, k), (.5, k)], 1., loop=True)


# ------------------------------------------------------------------ where things hang when they are put away
def seated(p, seat, bone):
    """(axes, grip) of a weapon in its place on the body, for the figure posed p. A seat is written for the figure at rest"""
    G, o = p.world(bone)
    T, at = seat
    return G @ T, o + G @ (np.asarray(at) - A.HEAD[bone])


# the hook hangs across her back, its head over her left shoulder and its grip behind her right hip, where the right hand finds it
_zb, _xb = unit(v3(.45, 0., .89)), unit(v3(.89, 0., -.45))
BSEAT = (np.stack([_xb, np.cross(_zb, _xb), _zb], 1), v3(-.206, .150, .743))
EASE = key(root=(0, 0), fl=(0, 0, 0, 0, 0), fr=(0, 0, 0, 0, 0), pl=(.55, .35, -1), pr=(-.55, .35, -1), hl=('u', .220, -.060, -.380), hr=('u', -.220, -.060, -.380), al=(0, .2), ar=(0, .2))


def hook_draw():
    """the right hand goes behind the hip for the grip, pulls the hook out sideways past the shoulder and lays it on the shoulder"""
    T, g = BSEAT
    carry = dict(hr=('m', -.195, -.200, 1.190), td=(-.10, .62, .78), th=1, tl=0, ts=SPAN, ar=(0, .85), pr=(-.5, .2, -1))
    ks = [
        (0, key(EASE, td=T[:, 2], tb=T[:, 0], ts=SPAN)),
        (.20, key(EASE, hr=('m', *g), td=T[:, 2], tb=T[:, 0], th=1, ts=SPAN, ar=(0, .85), pr=(-.6, 1, .1), sp=(-16, 0, -4), gaze=(-10, 4, 0), sh=(0, 0, 4, -10)), 0),
        (.44, key(EASE, hr=('m', -.400, .060, .840), td=(-.30, .10, .95), th=1, ts=SPAN, ar=(0, .85), pr=(-1, .6, .0), sp=(-8, -3, 0), gaze=(-4, 2, 0), sh=(0, 0, 6, -4))),
        (.66, key(EASE, hr=('m', -.300, -.160, 1.060), td=(-.16, .40, .90), th=1, ts=SPAN, ar=(0, .85), pr=(-.8, .2, -.6), sp=(-2, -1, 0), sh=(0, 0, 3, 0))),
        (.88, key(EASE, **carry)),
    ]
    return Clip(ks, .88, marks=dict(take=.21, free=.68), branch='spine_01', seat='back', draws=1)


def hook_holster():
    """off the shoulder, down past her side, and its grip pushed home behind the hip"""
    T, g = BSEAT
    carry = dict(hr=('m', -.195, -.200, 1.190), td=(-.10, .62, .78), th=1, tl=0, ts=SPAN, ar=(0, .85), pr=(-.5, .2, -1))
    ks = [
        (0, key(EASE, **carry)),
        (.22, key(EASE, hr=('m', -.300, -.160, 1.060), td=(-.16, .40, .90), th=1, ts=SPAN, ar=(0, .85), pr=(-.8, .2, -.6), sp=(-2, -1, 0), sh=(0, 0, 3, 0))),
        (.44, key(EASE, hr=('m', -.400, .060, .840), td=(-.30, .10, .95), th=1, ts=SPAN, ar=(0, .85), pr=(-1, .6, .0), sp=(-8, -3, 0), gaze=(-4, 2, 0), sh=(0, 0, 6, -4))),
        (.68, key(EASE, hr=('m', *g), td=T[:, 2], tb=T[:, 0], th=1, ts=SPAN, ar=(0, .85), pr=(-.6, 1, .1), sp=(-16, 0, -4), gaze=(-10, 4, 0), sh=(0, 0, 4, -10)), 0),
        (.74, key(EASE, hr=('m', *g), td=T[:, 2], tb=T[:, 0], th=1, ts=SPAN, ar=(0, .5), pr=(-.6, 1, .1), sp=(-14, 0, -3), gaze=(-8, 4, 0), sh=(0, 0, 4, -10))),
        (.96, key(EASE, td=T[:, 2], tb=T[:, 0], ts=SPAN)),
    ]
    return Clip(ks, .96, marks=dict(take=.69, free=.80), branch='spine_01', seat='back', draws=0)


# ------------------------------------------------------------------ the signal pistol
import wp_pistol as WG
from mechkit import frame as _frame
_r = np.radians(WG.RAKE)


def _gun(bore, up=(0, 0, 1), roll=0.):
    """the gun's own axes in the world (bore, left side, top): its bore along `bore`, its top as near `up` as that allows, rolled to her left"""
    b = unit(np.asarray(bore, float))
    u = np.asarray(up, float)
    u = rot(b, roll) @ unit(u - b * np.dot(u, b))
    return np.stack([b, np.cross(u, b), u], 1)


def pk(base, at, bore, up=(0, 0, 1), roll=0., by='breech', **kw):
    """a key with the pistol in her right hand: the middle of its breech face (or, by='grip', of her fist) at `at` (('u' | 'm', x, y, z))"""
    G = _gun(bore, up, roll)
    q = np.asarray(at[1:], float) + (G @ WG.GRIP if by == 'breech' else 0.)
    f = dict(hr=(at[0], *q), td=np.sin(_r) * G[:, 0] + np.cos(_r) * G[:, 2], tb=np.cos(_r) * G[:, 0] - np.sin(_r) * G[:, 2], th=1, tg=1, ar=(0, .85), tf=1)
    f.update(kw)
    return key(base, **f)


def on_gun(k, g, drop=0.):
    """where a point of the gun (its own axes, from the breech face) is for the key k, in the figure's space; a point of the barrel with the
    barrel dropped `drop` degrees"""
    T, o = pose(k).tool
    g = np.asarray(g, float)
    if drop:
        g = WG.HINGE + Y(drop) @ (g - WG.HINGE)
    return o + T @ WG.hand(g)


def _seat_holster():
    O = v3(-.212, .010, .840)
    n = unit(v3(-1, -.10, .10))
    M = _frame(O, n, unit(np.cross(v3(0, .16, 1), n)))                  # the holster's own axes, as av_gear.holster lays them
    H = np.array([[0, 0, 1.], [-1, 0, 0], [0, -1, 0]])                  # bore down the holster, top to the front, left side on the thigh
    Ag = M[:3, :3] @ H
    return Ag @ WG.RT, M[:3, 3] + M[:3, :3] @ v3(.001, .060, .011) + Ag @ WG.GRIP


PSEAT = _seat_holster()
# in the stance the pistol is held low before her right hip, muzzle at the ground ahead, forefinger along the frame
PGUARD = pk(GUARD, ('u', -.170, -.270, -.215), (.10, -.80, -.59), pr=(-.6, .8, -.5), hl=('u', .070, -.300, .050), al=(0, .45), pl=(.6, .3, -1), sh=(3, 0, 3, 0))
PBLOCK = pk(BLOCK, ('u', -.190, -.230, -.215), (.10, -.80, -.59), pr=(-.6, .8, -.5))
PDOWN = pk(key(DOWN, **KUP), ('m', -.400, .100, .050), (-.30, -.95, 0), up=(.95, -.30, .10), by='grip', pr=(-1, .3, -.3), ar=(0, .7))
PKIT = (PGUARD, PBLOCK, PDOWN)
PCARRY = pk(EASE, ('m', -.245, -.030, .815), (0, -.30, -.95), up=(0, -.95, .30), by='grip', pr=(-.4, 1, -.2))


def pistol_carry():
    """walking with it: hanging in her right hand beside the thigh, muzzle down. Only the right arm of this is used"""
    return Clip([(0, PCARRY), (.5, PCARRY)], 1., loop=True, branch='clavicle_r')


def _aim(pitch, L, sp, gaze, kick=0., back=0., rise=0., tf=1.5, out=.11, **kw):
    """the pistol at arm's length at the height of her right eye and `out` to the right of it, `pitch` degrees above level; kick turns the
    muzzle up from there. Straight before the eye it would be the true sighting, and hidden behind her own head from where the player looks"""
    k = key(GUARD, sp=sp, gaze=gaze, hl=('u', .110, -.190, -.130), al=(0, .55), pl=(.7, .5, -1), **kw)
    p = pose(k)
    G, o = p.world('head')
    eye = o + G @ v3(-.032, -.097, .085)
    c, s = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    d, u = v3(0, -c, s), v3(0, s, c)
    at = eye + d * (L - back) - u * (.024 - rise) - v3(out, 0, 0)
    c, s = np.cos(np.radians(pitch + kick)), np.sin(np.radians(pitch + kick))
    return pk(k, ('m', *at), (0, -c, s), pr=(-.55, .1, -1), tf=tf, sh=kw.get('sh', (3, 0, 5, 8)))


AIM = {0: _aim(0, .48, (22, -2, 4), (0, 3, -5)), 1: _aim(50, .37, (22, -3, -13), (0, -38, -5)), -1: _aim(-50, .48, (22, -2, 20), (0, 36, -5))}


def pistol_aim(way=0):
    """sighting along the barrel with one arm out: level, 50 degrees up, 50 down. The game mixes the three by where she is looking"""
    ks = [(t, key(AIM[way], hip=GUARD[AT['hip']] + (0, 0, dz))) for t, dz in ((0, 0), (.9, -.004), (1.8, 0))]
    return Clip(ks, 2.7, loop=True, branch='spine_01')


def pistol_fire():
    """the shot: the muzzle is thrown up and the hand back, elbow and shoulder take it, and it comes down onto the mark again. The game adds
    the difference from the first frame to whichever way she is aiming"""
    sp, gz = (22, -2, 4), (0, 3, -5)
    ks = [
        (0, _aim(0, .48, sp, gz, tf=2.)),
        (.035, _aim(0, .48, (21, -2, 2.5), (0, 2, -5), kick=13, back=.030, rise=.014, tf=2., sh=(3, 0, 8, 4)), .7),
        (.10, _aim(0, .48, (19.5, -2, 0), (0, 0.5, -5), kick=27, back=.062, rise=.050, tf=1.6, sh=(3, 0, 10, 0)), 0),
        (.25, _aim(0, .48, (21.5, -2, 3.5), (0, 3, -5), kick=5, back=.016, rise=.004, tf=1.5, sh=(3, 0, 6, 7))),
        (.42, AIM[0]),
    ]
    return Clip(ks, .42, marks=dict(free=.30), branch='spine_01')


# places on the gun, in its own axes: under the wood of the fore-end, and a hand's breadth behind the open breech on the line of the bore
_FORE, _FEED = v3(.078, 0, -.034), v3(-.045, 0, 0)


def pistol_reload():
    """one shell at a time: the gun comes up before her chest, the barrel is let drop and throws the spent shell out, the left hand fetches
    a new one from the belt, feeds it, and the gun is snapped shut and comes back down"""
    look = dict(gaze=(8, 30, 0), sp=(-4, 0, 13))
    up = dict(pr=(-.9, .3, -.5), **look)
    shut = pk(GUARD, ('u', -.120, -.400, -.020), (.38, -.82, -.42), roll=18, **up)
    wide = pk(GUARD, ('u', -.120, -.400, -.020), (.36, -.92, -.10), roll=18, **up)
    belt = ('u', .190, -.100, -.330)
    under = lambda k, drop, d=(.030, .045, -.050): ('m', *(on_gun(k, _FORE, drop) + d))
    feed = lambda k, far: ('m', *(on_gun(k, _FEED * far, WG.OPEN) + (.055, .050, .010)))
    L = dict(pl=(.8, .4, -.6))
    ks = [
        (0, PGUARD),
        (.22, key(shut, hl=under(shut, 0), al=(0, .5), **L)),
        (.34, key(shut, hl=under(shut, 0), al=(0, .6), **L), 0),
        (.48, key(wide, hl=under(wide, WG.OPEN), al=(0, .6), **L), .5),
        (.62, key(wide, hl=under(wide, WG.OPEN, (.05, .05, -.07)), al=(0, .4), **L)),
        (.90, key(wide, hl=belt, al=(0, .8), pl=(.9, .6, -.3), gaze=(14, 34, 0)), 0),
        (.98, key(wide, hl=belt, al=(0, .7), pl=(.9, .6, -.3), gaze=(14, 34, 0))),
        (1.24, key(wide, hl=feed(wide, 1.7), al=(0, .7), **L), .6),
        (1.38, key(wide, hl=feed(wide, .9), al=(0, .7), **L), 0),
        (1.52, key(wide, hl=under(wide, WG.OPEN), al=(0, .6), **L)),
        (1.60, key(wide, hl=under(wide, WG.OPEN), al=(0, .6), **L)),
        (1.70, key(pk(GUARD, ('u', -.120, -.400, -.005), (.37, -.86, -.30), roll=10, **up), hl=under(shut, 0, (.03, .045, -.035)), al=(0, .6), **L), 0),
        (1.84, key(shut, hl=under(shut, 0), al=(0, .5), **L)),
        (2.10, PGUARD),
    ]
    return Clip(ks, 2.10, marks=dict(open0=.35, open1=.47, eject=.47, take=.94, load0=1.25, load1=1.38, close0=1.60, close1=1.69, free=1.86), branch='spine_01')


def pistol_draw():
    """the hand drops onto the butt in the holster, lifts the pistol clear and lets it hang. Only the right arm of this is used"""
    T, g = PSEAT
    home = dict(hr=('m', *g), td=T[:, 2], tb=T[:, 0], tg=1, tf=1)
    ks = [
        (0, key(EASE, **{**home, 'hr': ('u', -.220, -.060, -.380)})),
        (.15, key(EASE, **home, th=1, ar=(0, .85), pr=(-.3, 1, .5), sh=(0, 0, 7, -4)), 0),
        (.20, key(EASE, **home, th=1, ar=(0, .85), pr=(-.3, 1, .5), sh=(0, 0, 7, -4))),
        (.34, pk(EASE, ('m', *(g + (-.030, -.010, .150))), (.05, -.22, -.97), up=(0, -.97, .22), by='grip', pr=(-.4, 1, .3), sh=(0, 0, 9, -2))),
        (.52, PCARRY),
    ]
    return Clip(ks, .52, marks=dict(take=.17, free=.38), branch='clavicle_r', seat='holster', draws=1)


def pistol_holster():
    """lifted, set muzzle first into the holster, pushed home, and the hand comes away"""
    T, g = PSEAT
    home = dict(hr=('m', *g), td=T[:, 2], tb=T[:, 0], tg=1, tf=1)
    ks = [
        (0, PCARRY),
        (.18, pk(EASE, ('m', *(g + (-.030, -.010, .150))), (.05, -.22, -.97), up=(0, -.97, .22), by='grip', pr=(-.4, 1, .3), sh=(0, 0, 9, -2))),
        (.34, key(EASE, **home, th=1, ar=(0, .85), pr=(-.3, 1, .5), sh=(0, 0, 7, -4)), 0),
        (.40, key(EASE, **home, th=1, ar=(0, .5), pr=(-.3, 1, .5), sh=(0, 0, 7, -4))),
        (.58, key(EASE, **{**home, 'hr': ('u', -.220, -.060, -.380)})),
    ]
    return Clip(ks, .58, marks=dict(take=.35, free=.44), branch='clavicle_r', seat='holster', draws=0)


CLIPS = {}
KIT = ('Guard', 'Block', 'Block_Hit', 'Dodge_F', 'Dodge_B', 'Dodge_L', 'Dodge_R', 'Flinch_F', 'Flinch_B', 'Flinch_L', 'Flinch_R', 'Stagger_F', 'Stagger_B', 'Stagger_L', 'Stagger_R', 'Flinch_Head', 'Flinch_Gut', 'Stagger_Gut', 'Stagger_Spin_L', 'Stagger_Spin_R', 'Stagger_Up', 'Stagger_Open',
       'Knockdown', 'Get_Up', 'Guard_F', 'Guard_B', 'Guard_L', 'Guard_R')


def clips():
    if not CLIPS:
        made = dict(Guard=(guard_idle,), Light_1=(light_1,), Light_2=(light_2,), Light_3=(light_3,), Light_4=(light_4,), Light_L=(light_l,), Light_R=(light_r,), Light_B=(light_b,), Heavy=(heavy,), Heavy_Up=(heavy_up,), Heavy_Fwd=(heavy_fwd,),
                    Block=(block,), Block_Hit=(block_hit,),
                    Dodge_F=(dodge, 1, 0, 1.30), Dodge_B=(dodge, -1, 0), Dodge_L=(dodge, 0, -1), Dodge_R=(dodge, 0, 1),
                    Flinch_F=(flinch, -1, 0), Flinch_B=(flinch, 1, 0), Flinch_L=(flinch, 0, 1), Flinch_R=(flinch, 0, -1),
                    Stagger_F=(stagger, -1, 0), Stagger_B=(stagger, 1, 0), Stagger_L=(stagger, 0, 1), Stagger_R=(stagger, 0, -1),
                    Flinch_Head=(flinch_head,), Flinch_Gut=(flinch_gut,), Stagger_Gut=(stagger_gut,), Stagger_Spin_L=(stagger_spin, 1), Stagger_Spin_R=(stagger_spin, -1), Stagger_Up=(stagger_up,), Stagger_Open=(stagger_open,), Parry=(parry,),
                    Knockdown=(knockdown,), Get_Up=(get_up,), Fall_Front=(fall_front,), Get_Up_Front=(get_up_front,),
                    Guard_F=(strafe, 1, 0), Guard_B=(strafe, -1, 0), Guard_L=(strafe, 0, -1), Guard_R=(strafe, 0, 1))
        CLIPS.update({n: f(*a) for n, (f, *a) in made.items()})
        import av_moves                                                       # the player's roll is drawn as one figure, not from keys
        CLIPS.update(Roll=av_moves.Roll())
        import av_fist                                                        # what the redesign adds with bare hands: Agent 6
        CLIPS.update(av_fist.clips())
        CLIPS.update(Finished=finished())
        # the same with the salvage hook in her hands, and what only the hook does
        CLIPS.update({'Hook_' + n: armed(made[n][0], *made[n][1:]) for n in KIT})
        CLIPS.update(Hook_Parry=hook_parry(), Hook_Light_1=hook_light_1(), Hook_Light_2=hook_light_2(), Hook_Light_3=hook_light_3(), Hook_Heavy=hook_heavy(), Hook_Heavy_Fwd=hook_heavy_fwd(),
                     Hook_Finish=hook_finish(), Hook_Carry=hook_carry(), Hook_Draw=hook_draw(), Hook_Holster=hook_holster())
        import av_spear                                                       # the ward staff's own blows: Agent 2
        CLIPS.update(av_spear.clips())
        # and with the signal pistol: it has no blows of its own, it is aimed and fired
        CLIPS.update({'Pistol_' + n: armed(made[n][0], *made[n][1:], kit=PKIT) for n in KIT})
        CLIPS.update(Pistol_Carry=pistol_carry(), Pistol_Aim=pistol_aim(0), Pistol_Aim_Up=pistol_aim(1), Pistol_Aim_Down=pistol_aim(-1), Pistol_Fire=pistol_fire(),
                     Pistol_Reload=pistol_reload(), Pistol_Draw=pistol_draw(), Pistol_Holster=pistol_holster())
        import av_guns                                                        # long guns, magazines and drums, things thrown: Agent 3
        CLIPS.update(av_guns.clips(made))
    return CLIPS
