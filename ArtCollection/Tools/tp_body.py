"""Empire trooper: clothes. A long belted coat split front and back for marching, breeches in tall boots, a hood that leaves no skin.
Built on Avocet's skeleton with her kit, so every clip made for her plays on him; trousers, sleeves, gloves and boots are her
patterns cut wider, the coat and the hood are his own"""
from contextlib import contextmanager
from ck import *
import av_body as B
from av_rig import J

SURF = B.SURF                    # finished surfaces by name, for the armour that sits on them


@contextmanager
def tables(**k):
    """cut one of Avocet's patterns from other measurements"""
    old = {n: getattr(B, n) for n in k}
    for n, v in k.items():
        setattr(B, n, v)
    try:
        yield
    finally:
        for n, v in old.items():
            setattr(B, n, v)


def wider(R, k):
    return [tuple(x * a for x in q) for q, a in zip(R, k)]


def remat(p, new, old=None):
    p.done()
    hit = np.ones(len(p.M), bool) if old is None else p.M == old
    p.M = np.where(hit, new, p.M.astype('<U16'))
    if old is None or p.mat == old:
        p.mat = new
    return p


# ------------------------------------------------------------------ coat
#            left, right, front, back
TOR_R = [(.150, .150, .122, .122), (.151, .151, .123, .124), (.148, .148, .122, .120), (.150, .150, .125, .120), (.158, .158, .131, .124), (.167, .167, .135, .128),
         (.163, .163, .125, .124), (.132, .132, .100, .106), (.092, .092, .080, .084), (.074, .074, .070, .072)]
TORSO = Loft(B.TOR_C, TOR_R, [2.3, 2.3, 2.3, 2.35, 2.4, 2.45, 2.5, 2.4, 2.2, 2.1], x=(1, 0, 0), y=(0, -1, 0))
CLOSE = .304                                       # the left front laps over the right: the edge runs down the wearer's right (v = .25 is the middle)


def coat():
    f = B.Fold(.46, .95)
    for v0 in np.linspace(0, 1, 9)[:-1]:           # gathered over the belt
        k = int(round(v0 * 8))
        f.add([(.085, v0 + .010 * (k % 3 - 1)), (.150, v0 + .016), (.215 + .03 * (k % 2), v0 + .008 * (-1) ** k)], .011, .0042 + .0010 * (k % 3), 1 if k % 2 else -1)
    for s in (1, -1):                              # from the arm pits across chest and back
        c = lambda v: .25 + s * v
        f.add([(.66, c(-.205)), (.62, c(-.15)), (.585, c(-.08))], .013, .0048, s)
        f.add([(.56, c(-.215)), (.50, c(-.16)), (.44, c(-.11))], .013, .0042, s)
        b = lambda v: .75 + s * v
        f.add([(.70, b(-.19)), (.62, b(-.12)), (.56, b(-.05))], .014, .0048, -s)
        f.add([(.54, b(-.20)), (.47, b(-.13)), (.41, b(-.04))], .014, .0040, -s)

    def h(u, v):
        d = f(u, v) * sm(.985, .86, u)
        x = (v - CLOSE) * .95
        d = d + .0036 * sm(.0025, -.0025, x) * sm(-.150, -.130, x) * sm(.97, .93, u)            # the lapped front stands a cloth's thickness proud
        d = d + .0016 * np.exp(-((x + .010) / .0030) ** 4) * sm(.97, .93, u)                       # and is stitched down along its edge
        for v0 in (.0, .5, .75):                                                                    # side seams and the seam down the back
            d = d - .0020 * np.exp(-((((v - v0 + .5) % 1) - .5) * .95 / .0032) ** 2) * sm(.02, .10, u) * sm(.80, .72, u)
        return d + .0030
    D = Disp(TORSO, h)
    SURF['coat'] = D
    p = Part('coat', 'Cloth', 'coat', 'B', 1.15)
    us = [0, .03, .06, .09, .12, .155, .20, .25, .30, .36, .42, .48, .54, .60, .66, .72, .78, .83, .88, .93, .97, 1.]
    surface(p, D, 0, 40, us=us)
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    B.arm_share(p)
    return p


# the skirts of the coat: from under the belt to just above the knee, flaring like a bell
SK_C = [(0, .008, 1.040), (0, .008, .985), (0, .010, .900), (0, .012, .790), (0, .014, .685), (0, .014, .605)]
SK_R = [(.146, .146, .119, .119), (.166, .166, .131, .138), (.194, .194, .137, .156), (.207, .207, .143, .164), (.213, .213, .147, .168), (.217, .217, .150, .171)]
SKIRT = Loft(SK_C, SK_R, 2.35, x=(1, 0, 0), y=(0, -1, 0))


class Half(Surf):
    """one skirt of the coat, from the slit at the back round the hip to the front; flutes deepen towards the hem"""
    sgn = 1

    def __init__(self, v0, v1, seed, lap=None):
        self.v0, self.v1, self.seed, self.lap = v0, v1, seed, lap

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        w = self.v0 + (self.v1 - self.v0) * v
        p = SKIRT.P(np.clip(u, 0, 1), w)
        c = np.stack([np.zeros(u.shape), np.full(u.shape, .010), p[..., 2]], -1)
        ph = w * TAU * 8 + self.seed + 1.3 * np.sin(u * 3 + self.seed)
        fl = np.sin(ph)
        k = (.026 * np.sign(fl) * np.abs(fl) ** .8 + .010 * np.sin(2.6 * ph + 1)) * sm(.10, .95, u)
        if self.lap:                                # the front that laps over the other stands clear of it
            k = k + .030 * sm(self.lap[0], self.lap[1], w) * sm(0, .15, u)
        e = np.minimum(v, 1 - v)                    # the free edges hang a little open
        k = k + .012 * sm(.06, 0, e) * sm(.2, 1, u)
        return c + (p - c) * (1 + k)[..., None]

    N = Disp.N


def skirt_w(p, S):
    """the skirts hang from the chains of bones that swing Avocet's coat tails, so the game lets them trail and lets the legs push them aside:
    the back of each skirt hangs from its own tail. The front lies on the thigh"""
    y, z = p.done().V[:, 1], p.V[:, 2]
    back = sm(-.050, .070, y)

    def chain(nm, stops):
        s, acc = [q[0] for q in stops], {}
        for i, (q, b) in enumerate(stops):
            w = np.zeros(len(s))
            w[i] = 1
            acc[b] = acc.get(b, 0) + np.interp(z, s, w)
        return {(b if b == 'pelvis' else nm + b): w for b, w in acc.items()}
    T_ = chain('tail_' + S, [(.58, '_03'), (.66, '_02'), (.74, '_02'), (.84, '_01'), (.93, '_01'), (1.00, 'pelvis'), (1.06, 'pelvis')])
    a = sm(.880, 1.000, z)                                  # the front lies on the thigh and rises with the knee
    F_ = {'pelvis': a + (1 - a) * .12, 'thigh_' + S: (1 - a) * .88}
    W = {b: w * back for b, w in T_.items()}
    for b, w in F_.items():
        W[b] = W.get(b, 0) + w * (1 - back)
    p.W = {b: w for b, w in W.items() if np.max(w) > 0}
    return p


def skirts():
    P = []
    for S, v0, v1, seed, lap in (('l', .764, 1.275, .7, (1.225, 1.275)), ('r', .232, .736, 2.9, None)):
        H = Half(v0, v1, seed, lap)
        B.fix_out(H, (0, .01, .8))
        SURF['skirt_' + S] = H
        p = Part('skirt_' + S, 'Cloth', 'coat', 'B', 1.05)
        panel(p, H, 0, 30 if S == 'l' else 28, t=.006, us=[0, .05, .11, .18, .26, .35, .45, .56, .67, .78, .88, .95, 1.], hem=.0020)
        skirt_w(p, S)
        P.append(p)
    return P


def collar():
    """the standing collar, open at the throat"""
    L = Loft([(0, .020, 1.398), (0, .018, 1.438), (0, .016, 1.478)], [(.084, .084, .078, .086), (.079, .079, .076, .083), (.084, .084, .082, .090)], 2.2, x=(1, 0, 0), y=(0, -1, 0))

    class Stand(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            return L.P(u * (1 - .22 * sm(.18, 0, np.minimum(v, 1 - v))), .285 + v * .930)       # the corners at the throat are cut away

        N = Disp.N
    p = Part('collar', 'Cloth', 'coat', 'B', 1.2)
    panel(p, B.fix_out(Stand(), (0, .02, 1.44)), 5, 30, t=.006, hem=.0016)
    p.done()
    p.W = {'spine_03': np.full(len(p.V), .72), 'neck_01': np.full(len(p.V), .28)}
    return p


# the head under the helmet: a close hood of proofed cloth from the collar over the skull
HOOD_C = [(0, .022, 1.392), (0, .020, 1.430), (0, .016, 1.465), (0, .010, 1.500), (0, .006, 1.545), (0, .004, 1.600), (0, .004, 1.650), (0, .004, 1.690), (0, .004, 1.712)]
HOOD_R = [(.074, .074, .070, .074), (.060, .060, .056, .062), (.056, .056, .060, .064), (.070, .070, .082, .080), (.084, .084, .098, .096), (.090, .090, .104, .106), (.086, .086, .098, .102),
          (.066, .066, .074, .078), (.030, .030, .034, .036)]
HOOD = Loft(HOOD_C, HOOD_R, [2.1, 2.1, 2.1, 2.15, 2.25, 2.3, 2.25, 2.1, 2.0], x=(1, 0, 0), y=(0, -1, 0))


def hood():
    f = B.Fold(.33, .40)
    for k, (u, a, v0) in enumerate(((.085, .0050, .05), (.135, .0060, .40), (.185, .0055, .72), (.235, .0040, .20))):       # creased where the neck turns
        f.add([(u - .012, v0), (u + .012, v0 + .17), (u - .004, v0 + .34), (u + .012, v0 + .52)], .0080, a / B.FA, 1 if k % 2 else -1, 1.1)

    def h(u, v):
        return f(u, v) + .0011 * np.exp(-((((v - .75 + .5) % 1) - .5) * .5 / .0030) ** 4) * sm(.3, .5, u)                      # the seam over the back of the skull
    p = Part('hood', 'Cloth', 'hood', 'B', 1.2)
    surface(p, Disp(HOOD, h), 0, 30, us=[0, .06, .12, .18, .24, .30, .36, .43, .50, .57, .64, .71, .78, .85, .91, .96, 1.], cap1=.008)
    z = p.done().V[:, 2]
    hd, c = sm(1.425, 1.495, z), sm(1.425, 1.385, z)
    p.W = dict(head=hd * (1 - c), neck_01=(1 - hd) * (1 - c), spine_03=c)
    return p


def build():
    B.SURF.clear()
    with tables(LEG_R=wider(B.LEG_R, [1., 1., 1.02, 1.05, 1.08, 1.08, 1.06, 1.])):
        P = [B.leg(1), B.leg(-1)]
    P.append(B.hips())
    P.append(coat())
    with tables(SL_R=wider(B.SL_R, [1., 1.05, 1.12, 1.14, 1.14, 1.14, 1.12, 1.10, 1.])):
        P += [remat(B.sleeve(1), 'coat'), remat(B.sleeve(-1), 'coat')]
    P += skirts() + [collar(), hood()] + B.glove(1) + B.glove(-1) + B.boot(1) + B.boot(-1)
    for p in P:
        p.done()
        p.P0 = p.V.copy()
    return P
