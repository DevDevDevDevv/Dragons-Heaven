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
from ck import v3, unit, sm
pi = np.pi

FIELDS = (('root', 2), ('hip', 3), ('hipr', 3), ('sp', 3), ('gaze', 3), ('fl', 5), ('fr', 5), ('kl', 3), ('kr', 3),
          ('hlu', 3), ('hlm', 3), ('pl', 3), ('al', 2), ('wl', 1), ('hru', 3), ('hrm', 3), ('pr', 3), ('ar', 2), ('wr', 1), ('sh', 4))
AT, _n = {}, 0
for _f, _k in FIELDS:
    AT[_f] = slice(_n, _n + _k)
    _n += _k
SIZE = _n
GROUPS = dict(hips=('hip', 'hipr'), trunk=('sp',), head=('gaze',), feet=('fl', 'fr', 'kl', 'kr'), left=('hlu', 'hlm', 'pl', 'al', 'wl'), right=('hru', 'hrm', 'pr', 'ar', 'wr'), sh=('sh',))
FOREARM = J['hand'] - J['lowerarm']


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


def _foot(p, S, x, y, lift, pitch, yaw, pole):
    """as Pose.foot, with the knee pointed by the key: lying down, a knee points at the sky"""
    s = 1 if S == 'l' else -1
    m = v3(s, 1, 1)
    R = Z(yaw * s) @ X(pitch)
    piv = (v3(.120, -.105, 0) if pitch > 0 else v3(.112, .070, 0)) * m
    ank = J['foot'] * m
    p.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, v3(x * s, y, lift) + piv + R @ (ank - piv), pole, R)
    if pitch > 0:                                            # toes stay flat while the heel comes up
        p.Q['ball_' + S] = X(-min(pitch, 42.) * (1. - .5 * sm(0., .06, lift)))


def pose(k):
    """the figure for a key, standing over her own root"""
    p = trunk(k)
    fwd, right = k[AT['root']]
    for S, s in (('l', 1), ('r', -1)):
        x, y, lift, pitch, yaw = k[AT['f' + S]]
        _foot(p, S, x + right * s, y + fwd, max(lift, 0.), pitch, yaw, k[AT['k' + S]])
    G, o = p.world('spine_03')
    gy, gp, gr = k[AT['gaze']]
    R = G.T @ (Z(gy) @ X(gp) @ Y(gr))
    ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    R = slerp(np.eye(3), R, min(1., 78. / max(ang, 1e-3)))              # a neck turns so far and no further
    n = slerp(np.eye(3), R, .42)
    p.Q['neck_01'], p.Q['head'] = n, n.T @ R
    sh = k[AT['sh']]
    for i, (S, s) in enumerate((('l', 1), ('r', -1))):
        m = v3(s, 1, 1)
        (roll, fist), w = k[AT['a' + S]], float(k[AT['w' + S]][0])
        at = (1 - w) * (o + k[AT['h' + S + 'u']]) + w * k[AT['h' + S + 'm']]
        p.turn('clavicle_' + S, Y(-s * sh[i * 2]) @ Z(-s * sh[i * 2 + 1]))
        p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, at, unit(k[AT['p' + S]]))
        if abs(roll) > .01:
            p.Q['lowerarm_' + S] = p.Q['lowerarm_' + S] @ rot(FOREARM * m, roll * s)
        p.Q['hand_' + S] = np.eye(3)
        fist = np.clip(fist, 0, 1)
        p.fingers(S, 10 + 74 * fist, 6 + 40 * fist)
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
    """jab: the lead hand straight out and back, with a step that the rear foot makes up afterwards"""
    S = .16
    g1 = _settle(S)
    ks = [
        (0, GUARD),
        (.06, key(GUARD, root=(S * .25, 0), hip=(.0, .028, -.084), hipr=(-27, 0, 4), sp=(-7, 0, 9), hl=('u', .050, -.320, .170), fl=(.010, -.170 - S * .45, .034, -6, -12))),
        (.14, key(GUARD, root=(S * .9, 0), hip=(.0, .000, -.092), hipr=(-41, 0, 5), sp=(-21, 2, 8), gaze=(0, 9, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 22, 38),
                  hl=('m', .035, -.650, 1.365), pl=(.80, .05, -.60), al=(-22, 1), hr=('u', -.120, -.120, .160), sh=(7, 10, 4, 0)), .6),
        (.18, key(GUARD, root=(S, 0), hip=(.0, -.004, -.092), hipr=(-42, 0, 5), sp=(-22, 2, 8), gaze=(0, 9, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 24, 38),
                  hl=('m', .035, -.655, 1.360), pl=(.80, .05, -.60), al=(-24, 1), hr=('u', -.120, -.120, .160), sh=(7, 10, 4, 0)), 0),
        (.30, key(g1, hip=(.0, .012, -.084), hipr=(-33, 0, 4), sp=(-12, 0, 9), fr=(.050, .190 - S * .6, .030, 26, 38), hl=('u', .060, -.300, .175))),
        (.50, g1),
    ]
    return Clip(ks, .50, lead=dict(hips=.015, left=-.010), marks=dict(hit0=.10, hit1=.17, chain=.20, free=.34), limb='hand_l', reach=.74, height=1.36)


def light_2():
    """cross: the rear hand, thrown by the hips, behind a short step of the lead foot. The rear heel comes off the ground and turns out as
    the hip goes through, and the rear foot is drawn up again afterwards"""
    S = .12
    g1 = _settle(S)
    ks = [
        (0, GUARD),
        (.08, key(GUARD, root=(S * .35, 0), hip=(-.006, .034, -.088), hipr=(-36, 0, 4), sp=(-13, -2, 9), fl=(.010, -.170 - S * .55, .030, -6, -12),
                  hl=('u', .050, -.380, .185), hr=('u', -.140, -.120, .150))),
        (.15, key(GUARD, root=(S * .9, 0), hip=(.006, -.020, -.094), hipr=(-6, 0, 6), sp=(-10, 1, 10), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 34, 22),
                  hl=('u', .100, -.240, .170), hr=('u', -.130, -.200, .160), pr=(-.9, .3, -.5), sh=(4, 0, 6, 4)), 1),
        (.21, key(GUARD, root=(S, 0), hip=(.012, -.060, -.100), hipr=(20, 0, 7), sp=(21, 3, 11), gaze=(0, 10, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 46, 6),
                  hl=('u', .135, -.130, .165), hr=('m', -.030, -.690, 1.360), pr=(-.85, .0, -.5), ar=(-26, 1), sh=(4, -4, 8, 12)), .6),
        (.26, key(GUARD, root=(S, 0), hip=(.014, -.066, -.102), hipr=(23, 0, 7), sp=(24, 4, 12), gaze=(0, 10, 0), fl=(.010, -.170 - S, 0, 0, -12), fr=(.050, .190, 0, 48, 4),
                  hl=('u', .135, -.130, .165), hr=('m', -.020, -.695, 1.345), pr=(-.85, .0, -.5), ar=(-28, 1), sh=(4, -4, 8, 12)), 0),
        (.40, key(g1, hip=(.004, -.010, -.088), hipr=(-10, 0, 5), sp=(-2, 1, 10), fr=(.050, .190 - S * .6, .030, 26, 30), hl=('u', .080, -.280, .175), hr=('u', -.120, -.260, .170))),
        (.60, g1),
    ]
    return Clip(ks, .60, lead=dict(hips=.020, right=-.012), marks=dict(hit0=.17, hit1=.25, chain=.28, free=.42), limb='hand_r', reach=.78, height=1.36)



def foot(S, f=0., r=0., lift=0., pitch=None, yaw=None, wide=0.):
    """a foot of the stance, set down f further ahead and r further to her right"""
    x, y, _, p0, y0 = GUARD[AT['f' + S]]
    s = 1 if S == 'l' else -1
    return (x - r * s + wide, y - f, lift, p0 if pitch is None else pitch, y0 if yaw is None else yaw)


def stand(f=0., r=0., **kw):
    """the stance, f ahead and r to the right of where the clip began"""
    return key(GUARD, root=(f, r), fl=foot('l', f, r), fr=foot('r', f, r), **kw)


def light_3():
    """lead hook: the arm stays bent and the whole body turns behind it, the lead heel swinging out"""
    S = .12
    ks = [
        (0, GUARD),
        (.09, key(GUARD, root=(S * .55, 0), hip=(.014, .000, -.096), hipr=(-12, 0, 5), sp=(5, 3, 10), fl=foot('l', S * .7, lift=.028, yaw=-6),
                  hl=('m', .300, -.200, 1.320), pl=(1, .5, .05), hr=('u', -.120, -.140, .165), sh=(8, -4, 4, 0)), .7),
        (.17, key(GUARD, root=(S, 0), hip=(.0, .014, -.098), hipr=(-40, 0, 5), sp=(-14, 0, 10), fl=foot('l', S, pitch=22, yaw=-32),
                  hl=('m', .210, -.440, 1.380), pl=(1, .1, .1), sh=(9, 4, 4, 0))),
        (.22, key(GUARD, root=(S, 0), hip=(-.012, .030, -.100), hipr=(-56, 0, 5), sp=(-24, -2, 10), gaze=(-4, 9, 0), fl=foot('l', S, pitch=34, yaw=-50),
                  hl=('m', -.030, -.520, 1.395), pl=(1, -.2, .15), al=(-20, 1), sh=(9, 8, 4, 0)), .7),
        (.27, key(GUARD, root=(S, 0), hip=(-.016, .034, -.100), hipr=(-63, 0, 5), sp=(-29, -3, 10), gaze=(-6, 9, 0), fl=foot('l', S, pitch=36, yaw=-55),
                  hl=('m', -.190, -.420, 1.380), pl=(.8, -.5, .15), al=(-20, 1), sh=(9, 8, 4, 0)), 0),
        (.48, key(stand(S), hip=(-.004, .026, -.086), hipr=(-40, 0, 4), sp=(-14, 0, 9), fl=foot('l', S, pitch=12, yaw=-24), fr=foot('r', S * .5, lift=.015), hl=('u', .0, -.300, .180))),
        (.74, stand(S)),
    ]
    return Clip(ks, .74, lead=dict(hips=.020, left=-.010), marks=dict(hit0=.17, hit1=.26, chain=.30, free=.50), limb='hand_l', reach=.66, height=1.40)


def heavy():
    """overhand right with a step: she sits back onto the rear leg, steps in, and the hips, then the shoulders, then the hand come over"""
    S = .38
    ks = [
        (0, GUARD),
        (.20, key(GUARD, hip=(-.020, .075, -.118), hipr=(-50, -3, 2), sp=(-24, -8, 6), gaze=(4, 8, 0), fl=foot('l', pitch=-6), fr=foot('r', pitch=0),
                  hl=('m', .090, -.400, 1.330), hr=('m', -.330, .160, 1.180), pr=(-.5, 1, .1), sh=(4, 6, 8, -8)), .5),
        (.34, key(GUARD, root=(S * .55, 0), hip=(.0, .020, -.110), hipr=(-22, 0, 6), sp=(-22, -6, 8), fl=foot('l', S, pitch=-10), fr=foot('r', pitch=30),
                  hl=('m', .160, -.300, 1.300), hr=('m', -.300, .020, 1.520), pr=(-1, .6, .4), sh=(4, 0, 12, -6))),
        (.44, key(GUARD, root=(S * .92, 0), hip=(.014, -.050, -.135), hipr=(26, 2, 9), sp=(30, 9, 20), gaze=(-2, 14, 0), fl=foot('l', S), fr=foot('r', pitch=50, yaw=8),
                  hl=('u', .150, -.100, .130), hr=('m', -.040, -.690, 1.400), pr=(-1, .1, .5), ar=(-30, 1), sh=(4, -4, 10, 14)), .8),
        (.52, key(GUARD, root=(S, 0), hip=(.020, -.060, -.150), hipr=(36, 3, 11), sp=(40, 12, 28), gaze=(-6, 10, 0), fl=foot('l', S), fr=foot('r', .10, lift=.02, pitch=40, yaw=10),
                  hl=('u', .160, -.090, .120), hr=('m', .130, -.520, 1.160), pr=(-1, 0, .3), ar=(-30, 1), sh=(4, -4, 8, 14)), 0),
        (.80, key(stand(S), hip=(.006, .0, -.105), hipr=(-8, 0, 7), sp=(6, 3, 14), fr=foot('r', S, pitch=20), hl=('u', .080, -.280, .170), hr=('u', -.100, -.220, .150))),
        (1.10, stand(S)),
    ]
    return Clip(ks, 1.10, lead=dict(hips=.025, right=-.015), marks=dict(hit0=.38, hit1=.50, chain=.62, free=.76), limb='hand_r', reach=.78, height=1.38)


def heavy_fwd():
    """push kick with the rear leg: knee up, a short hop on the standing foot, and the sole driven through"""
    S = .24
    ks = [
        (0, GUARD),
        (.16, key(GUARD, hip=(.032, -.050, -.060), hipr=(-18, 4, -2), sp=(-8, -2, 6), fl=foot('l', yaw=6), fr=(-.010, -.180, .420, 20, 0),
                  hl=('u', .070, -.300, .170), hr=('u', -.160, -.100, .100))),
        (.27, key(GUARD, root=(S * .4, 0), hip=(.036, -.060, -.045), hipr=(-14, 5, -8), sp=(-6, -3, -2), fl=foot('l', S * .4, lift=.012, yaw=8), fr=(-.020, -.450 - S * .4, .640, -30, 0),
                  hl=('u', .080, -.280, .160), hr=('u', -.220, -.020, .000))),
        (.36, key(GUARD, root=(S, 0), hip=(.036, -.078, -.045), hipr=(-12, 5, -12), sp=(-4, -3, -10), gaze=(0, 12, 0), fl=foot('l', S, yaw=10), fr=(-.030, -.900 - S, .880, -55, 0),
                  hl=('u', .090, -.260, .150), hr=('u', -.250, .040, -.070), ar=(0, .7)), .7),
        (.42, key(GUARD, root=(S, 0), hip=(.036, -.084, -.045), hipr=(-12, 5, -13), sp=(-4, -3, -11), gaze=(0, 12, 0), fl=foot('l', S, yaw=10), fr=(-.030, -.940 - S, .880, -55, 0),
                  hl=('u', .090, -.260, .150), hr=('u', -.250, .040, -.070), ar=(0, .7)), 0),
        (.60, key(GUARD, root=(S, 0), hip=(.030, -.030, -.060), hipr=(-16, 4, -4), sp=(-8, -2, 4), fl=foot('l', S, yaw=8), fr=(-.010, -.250 - S, .400, 10, 0),
                  hl=('u', .070, -.300, .170), hr=('u', -.180, -.080, .080))),
        (.80, key(stand(S), hip=(.006, .010, -.090), fr=foot('r', S, pitch=22))),
        (.98, stand(S)),
    ]
    return Clip(ks, .98, lead=dict(hips=.015), marks=dict(hit0=.30, hit1=.43, chain=.66, free=.78), limb='foot_r', reach=.98, height=.98)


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
        (.05, key(GUARD, hip=(-r * .022, .020 - f * .026, -.086), sp=_tilt(f, r, 11, yaw=-9 + r * 8), gaze=(r * 6, 7 - f * 12, r * 8),
                  hl=('u', .070, -.300, .150), hr=('u', -.150, -.130, .140)), .5),
        (.13, key(GUARD, hip=(-r * .030, .020 - f * .034, -.094), sp=_tilt(f, r, 15, yaw=-9 + r * 10), gaze=(-r * 3, 7 + f * 9, -r * 6),
                  hl=('u', .090, -.290, .140), hr=('u', -.160, -.130, .130)), 0),
        (.36, GUARD),
    ]
    return Clip(ks, .36, lead=dict(head=-.020), marks=dict(free=.16))


def stagger(f, r, D=.50):
    """thrown off balance towards (f, r): the trunk goes first, the feet catch it in two steps, and she finds the stance again"""
    a, b = _order(f, r)
    at = lambda q: (f * D * q, r * D * q)
    ks = [
        (0, GUARD),
        (.06, key(GUARD, hip=(-r * .035, .020 - f * .035, -.074), sp=_tilt(f, r, 18, yaw=-9 + r * 10), gaze=(r * 8, 7 - f * 15, r * 10),
                  hl=('u', .200, -.270, .070), hr=('u', -.240, -.200, .050), al=(0, .5), ar=(0, .5)), .6),
        (.20, key(GUARD, root=at(.42), hip=(-r * .020, .020 - f * .020, -.112), sp=_tilt(f, r, 25, yaw=-9 + r * 6), gaze=(-r * 4, 7 + f * 15, -r * 9),
                  **{'f' + a: foot(a, *at(.72)), 'f' + b: foot(b, pitch=28)},
                  hl=('u', .310, -.220, .110), hr=('u', -.330, -.160, .090), pl=(1, .4, -.4), pr=(-1, .4, -.4), al=(0, .2), ar=(0, .2), sh=(10, 0, 10, 0))),
        (.38, key(GUARD, root=at(.86), hip=(.0, .020, -.132), sp=_tilt(f, r, 11), gaze=(0, 7 + f * 6, -r * 3),
                  **{'f' + a: foot(a, *at(1.)), 'f' + b: foot(b, *at(.88), lift=.030, pitch=16)},
                  hl=('u', .240, -.260, .060), hr=('u', -.260, -.180, .040), al=(0, .4), ar=(0, .4))),
        (.58, key(stand(*at(1.)), hip=(r * .010, .020 + f * .010, -.104), sp=_tilt(f, r, -5), hl=('u', .100, -.320, .140), hr=('u', -.160, -.160, .120)), .6),
        (.84, stand(*at(1.))),
    ]
    return Clip(ks, .84, lead=dict(head=-.025, left=-.030, right=-.040), marks=dict(free=.62))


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


CLIPS = {}


def clips():
    if not CLIPS:
        CLIPS.update(Guard=guard_idle(), Light_1=light_1(), Light_2=light_2(), Light_3=light_3(), Heavy=heavy(), Heavy_Fwd=heavy_fwd(),
                     Block=block(), Block_Hit=block_hit(),
                     Dodge_F=dodge(1, 0, 1.30), Dodge_B=dodge(-1, 0), Dodge_L=dodge(0, -1), Dodge_R=dodge(0, 1),
                     Flinch_F=flinch(-1, 0), Flinch_B=flinch(1, 0), Flinch_L=flinch(0, 1), Flinch_R=flinch(0, -1),
                     Stagger_F=stagger(-1, 0), Stagger_B=stagger(1, 0), Stagger_L=stagger(0, 1), Stagger_R=stagger(0, -1),
                     Knockdown=knockdown(), Get_Up=get_up(),
                     Guard_F=strafe(1, 0), Guard_B=strafe(-1, 0), Guard_L=strafe(0, -1), Guard_R=strafe(0, 1))
    return CLIPS
