"""Civilians: clothes, bare arms and hands, shoes, and what people carry. Cut on Avocet's skeleton from her patterns and the trooper's, so every clip fits.
Materials name the dye they take: main, second, trim, bottom, leather, acc; the rest is skin or has a fixed colour."""
from cv_head import *
import ck
import av_body as B, tp_body as TP, av_rig as RG
from av_rig import J, HX, PALM, ACR, hp
from tp_body import tables, wider, remat

def box(*a, **k):
    """the kit's chamfered box with every face wound outwards"""
    from mechkit import box as b_
    g = b_(*a, **k)
    V = np.asarray(g.pos(), float)
    c = V.mean(0)
    for i, f in enumerate(g.F):
        q = V[list(f)]
        n = np.sum([np.cross(q[j] - q[0], q[j + 1] - q[0]) for j in range(1, len(q) - 1)], 0)
        if n @ (q.mean(0) - c) < 0:
            g.F[i], g.UV[i] = list(f)[::-1], list(g.UV[i])[::-1]
    return g


def dye(P, **k):
    """new names for the materials of borrowed parts"""
    for p in P:
        p.done()
        M = p.M.astype('<U16')
        for a, b in k.items():
            M = np.where(p.M == a, b, M)
        p.M = M
        p.mat = k.get(p.mat, p.mat)
    return P


# ---------------------------------------------------------------------------------------------- the body that shows
def hands(k=.90):
    """bare hands: her gloves without the gauntlet, a little slimmer"""
    F = {n: (*q[:4], q[4] * k) for n, q in RG.FINGERS.items()}
    old = dict(B.R_.FINGERS)
    B.R_.FINGERS.update(F)
    try:
        P = [p for p in B.glove(1) if p.name != 'gauntlet']
    finally:
        B.R_.FINGERS.update(old)
    P = dye(P, glove='skin', strap='skin')
    return P + [mirror(p, p.name + '_r') for p in P]


def wrists():
    """the little of the arm that shows between a long sleeve and the hand"""
    b, c = J['lowerarm'], J['hand']
    p = Part('wrist', 'Cloth', 'skin', 'B', 1.)
    surface(p, Loft([b + (c - b) * .60, b + (c - b) * .84, c + (c - b) * .03], [(.0330, .0320, .0315, .0310), (.0300, .0290, .0275, .0275), (.0290, .0275, .0235, .0230)], 2.05, x=(0, -1, 0), y=unit(v3(.72, 0, .69))), 3, 14)
    skin(p, None, 'lowerarm_l')
    return [p, mirror(p, 'wrist_r')]


def forearms(z0=.18):
    """bare skin from the middle of the upper arm to the wrist"""
    a, b, c = J['upperarm'], J['lowerarm'], J['hand']
    m = lambda p, q, t: p + (q - p) * t
    L = Loft([m(a, b, .42), m(a, b, .62), m(a, b, .85), b, m(b, c, .16), m(b, c, .34), m(b, c, .62), m(b, c, .86), c + (c - b) * .02],
             [(.045, .045, .042, .044), (.043, .043, .040, .042), (.040, .040, .038, .040), (.041, .041, .041, .042), (.043, .043, .042, .041), (.0425, .041, .041, .040), (.036, .035, .035, .034), (.0300, .0290, .0275, .0275), (.0290, .0275, .0235, .0230)], 2.05, x=(0, -1, 0), y=unit(v3(.72, 0, .69)))
    p = Part('arm', 'Cloth', 'skin', 'B', 1.)
    surface(p, L, 0, 16, us=[0, .12, .24, .34, .42, .47, .52, .60, .72, .84, .93, 1.])
    q = (p.done().V - a) @ B.ARM_DIR / np.linalg.norm(b - a)
    k = sm(.86, 1.14, q)
    p.W = dict(upperarm_l=1 - k, lowerarm_l=k)
    return [p, mirror(p, 'arm_r')]


def shins(top=9., k=1.):
    """bare legs from above the knee to the ankle"""
    C_ = [(.100, .002, .600), (.103, -.008, .500), (.105, .000, .420), (.109, .012, .330), (.112, .022, .220), (.114, .024, .130), (.114, .022, .085)]
    R_ = [(.060, .056, .064, .066), (.050, .048, .054, .054), (.050, .047, .048, .062), (.052, .048, .046, .066), (.042, .039, .040, .050), (.033, .031, .035, .038), (.034, .031, .040, .038)]
    p = Part('shin', 'Cloth', 'skin', 'B', 1.)
    surface(p, Loft(C_, R_, 2.05, x=(1, 0, 0), y=(0, -1, 0)), 12, 16)
    p.done()
    p.W = B.leg_w(p.V)
    c = sm(.150, .070, p.V[:, 2])
    p.W = {**{b: v * (1 - c) for b, v in p.W.items()}, 'foot_l': c}
    if top < 1:                                                           # only what shows under a long hem
        q = p.V[p.F][..., 2].max(1) < top
        p.F, p.C, p.U, p.K, p.M = p.F[q], p.C[q], p.U[q], p.K[q], p.M[q]
        z = p.V[:, 2]
        a = np.interp(z, [.10, .22, .33, .42], [0, 0, .012, .012])
        p.V = np.stack([.112 + (p.V[:, 0] - .112) * k, .022 + (p.V[:, 1] - .022) * k + a, z], 1)
    return [p, mirror(p, 'shin_r')]


# ---------------------------------------------------------------------------------------------- shoes
def _foot(mat, k=1.):
    F = [p for p in B.boot(1) if p.name in ('boot', 'sole')]
    return F


def shoes(kind='shoe'):
    """boot: to the calf; ankle: cut above the ankle; shoe: low; sandal: a sole and straps on a bare foot"""
    with tables():
        P = B.boot(1)
    boot, sole = P[0], P[1]
    boot, sole = dye([boot, sole], rubber='sole')
    if kind != 'boot':
        z1 = dict(ankle=.175, shoe=.092, sandal=.105)[kind]
        z = boot.V[boot.F][..., 2].max(1)
        y = boot.V[boot.F][..., 1].mean(1)
        shaft = np.zeros(len(boot.F), bool)
        # the shaft was built first: its chart numbers come before those of the foot
        first = boot.K <= boot.K.min() + 1
        keep = ~(first & (boot.V[boot.F][..., 2].mean(1) > z1))
        if kind == 'shoe':
            keep = ~first
        boot.F, boot.C, boot.U, boot.K, boot.M = boot.F[keep], boot.C[keep], boot.U[keep], boot.K[keep], boot.M[keep]
        extra = []
        SH = B.SURF['foot']
        if kind == 'sandal':
            boot.M[:] = 'skin'
            boot.mat = 'skin'
            s = Part('straps', 'Cloth', 'leather', 'B', 1.)
            ring_band(s, SH, .64, .72, 1, 18, .0035)
            ring_band(s, SH, .48, .54, 1, 18, .0035)
            B.weights_foot(s)
            extra.append(s)
        top = Loft([(.114, .020, .075), (.114, .022, z1 + .012)], [(.0455, .0430, .058, .052), (.0410, .0385, .050, .046)], 2.15, x=(1, 0, 0), y=(0, -1, 0))
        if kind in ('ankle', 'shoe'):
            t = Part('collar', 'Cloth', 'leather', 'B', 1.)
            ring_band(t, top, .45, 1.0, 2, 18, .0045)
            B.weights_foot(t)
            extra.append(t)
        P = [boot, sole] + extra
    else:
        P = [boot, sole]
    return P + [mirror(p, p.name + '_r') for p in P]


# ---------------------------------------------------------------------------------------------- legs
def pants(k, mat='bottom', cut=None):
    """k: how wide the eight rings of the leg are cut"""
    with tables(LEG_R=wider(B.LEG_R, k)):
        P = [B.leg(1), B.leg(-1)]
    return dye(P + [B.hips()], trouser=mat)


class Skirtlike(Surf):
    """cloth falling from the hips all round: rings, with flutes that deepen towards the hem"""
    sgn = 1

    def __init__(self, C_, R_, flutes=9, deep=.020, seed=0., split=None):
        self.L, self.n, self.d, self.s, self.split = Loft(C_, R_, 2.2, x=(1, 0, 0), y=(0, -1, 0)), flutes, deep, seed, split

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        p = self.L.P(np.clip(u, 0, 1), v)
        c = np.stack([np.zeros(u.shape), np.full(u.shape, .010), p[..., 2]], -1)
        ph = v * TAU * self.n + self.s + 1.1 * np.sin(u * 3 + self.s) + .8 * np.sin(v * TAU * 2 + 1)
        fl = np.sin(ph)
        k = self.d / .2 * (np.sign(fl) * np.abs(fl) ** .8 * .8 + .3 * np.sin(2.3 * ph + 1)) * sm(.05, 1., u)
        return c + (p - c) * (1 + k)[..., None]
    N = Disp.N


def skirt_weights(p, long=True):
    """hung from the pelvis; each side goes with its own leg, and the middle is shared, so a stride opens it without tearing"""
    V = p.done().V
    x, y, z = V.T
    side = sm(-.085, .085, x)
    a = sm(.80, 1.00, z)
    w = (1 - a) * .84
    c = sm(.52, .30, z) * .62 * w if long else 0 * z
    # the front and the back of the cloth are pushed by whichever leg comes: both legs share them
    p.W = dict(pelvis=1 - w, thigh_l=(w - c) * side, thigh_r=(w - c) * (1 - side), calf_l=c * side, calf_r=c * (1 - side))
    return p


SK_TOP = [((0, .008, 1.052), (.137, .137, .106, .108)), ((0, .008, 1.015), (.148, .148, .114, .116)), ((0, .010, .960), (.172, .172, .124, .136))]


def skirt(z1=.17, flare=1., mat='bottom', flutes=9, deep=.018, name='skirt'):
    zs = np.linspace(.90, z1, 5) if z1 < .80 else np.linspace(.940, z1, 5)
    fl = 1. if z1 < .80 else (.940 - z1) * 3.
    C_ = [q[0] for q in SK_TOP] + [(0, .010 + .006 * i, z) for i, z in enumerate(zs)]
    R_ = [q[1] for q in SK_TOP] + [((.186 + .016 * i * flare * fl,) * 2 + (.136 + .020 * i * flare * fl, .150 + .022 * i * flare * fl)) for i in range(5)]
    S_ = Skirtlike(C_, R_, flutes, deep)
    p = Part(name, 'Cloth', mat, 'B', 1.)
    us = [0, .04, .08, .13, .19, .26, .34, .43, .52, .61, .70, .79, .87, .94, .985, 1.]
    vs = np.linspace(0, 1, 41)
    g = S_.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
    inner = g[-1] + (np.array([0, .01, 0]) - g[-1]) * [.035, .035, 0] + [0, 0, .004]
    up = g[-4] + (np.array([0, .01, 0]) - g[-4]) * [.035, .035, 0]
    p.grid(np.concatenate([g, inner[None], up[None]]), np.array(us + [1.01, 1.02]), vs, True)
    skirt_weights(p, z1 < .5)
    b = Part(name + '_hem', 'Cloth', 'trim', 'B', 1.)
    return [p]


# ---------------------------------------------------------------------------------------------- tops
def torso(kind, mat='main'):
    """f: her jacket's cut without blouse and closure; m: the trooper's coat to the waist"""
    f = B.Fold(.46, .90)
    s_ = 1.
    for s in (1, -1):
        c = lambda v: .25 + s * v
        f.add([(.66, c(-.205)), (.62, c(-.15)), (.585, c(-.08))], .012, .0050, s)
        f.add([(.57, c(-.215)), (.51, c(-.16)), (.45, c(-.11))], .012, .0045, s)
        b = lambda v: .75 + s * v
        f.add([(.70, b(-.19)), (.62, b(-.12)), (.56, b(-.05))], .014, .0048, -s)
        f.add([(.54, b(-.20)), (.47, b(-.13)), (.41, b(-.04))], .013, .0040, -s)
    for v0 in np.linspace(0, 1, 9)[:-1]:
        k = int(round(v0 * 8))
        f.add([(.05, v0 + .010 * (k % 3 - 1)), (.12, v0 + .016), (.20 + .03 * (k % 2), v0 + .008 * (-1) ** k)], .011, .0040 + .0010 * (k % 3), 1 if k % 2 else -1)
    L = B.TORSO if kind == 'f' else TP.TORSO
    D = Disp(L, lambda u, v: f(u, v) * sm(.985, .86, u) + .0010 + (.0065 * np.exp(-((u - .115) / .08) ** 2)))
    B.SURF['top'] = D
    p = Part('torso', 'Cloth', mat, 'B', 1.15)
    surface(p, D, 0, 40, us=[0, .04, .08, .12, .16, .21, .26, .32, .38, .44, .50, .56, .62, .68, .74, .79, .84, .89, .935, .97, 1.])
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    B.arm_share(p)
    return p


def sew(p):
    """the head of the sleeve is drawn down onto the top it belongs to and moves with the cloth there (Avocet's own is open: her cape hides it)"""
    D = B.SURF['top']
    u = np.zeros(len(p.done().V))
    u[p.F.ravel()] = p.U[..., 0].ravel()
    i = np.nonzero(u < .24)[0]
    g = [q.ravel() for q in np.meshgrid(np.linspace(.45, 1, 90), np.linspace(-.25, .25, 141), indexing='ij')]
    T = Part('t', 'Cloth', 'main', 'B', 1.)
    T.done = lambda: T
    T.V, N = D.P(*g).reshape(-1, 3), D.N(*g).reshape(-1, 3)
    B.skin_z(T, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    B.arm_share(T)
    V = p.V.copy()
    lean = np.array([-.046, 0, .020]) * (sm(.15, 0, u[i]) * sm(1.34, 1.40, V[i, 2]))[:, None]                    # over the shoulder it runs up towards the neck, without a dip
    n = np.array([np.argmin(((T.V - q) ** 2).sum(1)) for q in V[i] + lean])
    out = ((V[i] - T.V[n]) * N[n]).sum(1) > -.004
    a = np.clip(1 - u[i] / .15, 0, 1) ** 1.25 * out
    V[i] += (T.V[n] - .004 * N[n] - V[i]) * a[:, None]
    p.V = V
    b = np.zeros(len(V))
    b[i] = sm(.22, .02, u[i])
    for q in set(p.W) | set(T.W):
        t = np.zeros(len(V))
        if q in T.W:
            t[i] = T.W[q][n]
        w = p.W.get(q, np.zeros(len(V))) * (1 - b) + t * b
        if w.max() > 1e-4:
            p.W[q] = w
    return p


def sleeves(k=1., mat='main', cut=None):
    """cut: keep the sleeve only down to this share of its length, with a rolled edge"""
    with tables(SL_R=wider(B.SL_R, [1., 1.02] + [k] * 6 + [1. if cut else .98])):
        p = sew(B.sleeve(1))
        S_ = B.SURF['sleeve']
    p = dye([p], jacket=mat)[0]
    P = [p]
    if cut:
        ucut = cut
        keep = p.U[..., 0].max(1) <= ucut + 1e-6
        p.F, p.C, p.U, p.K, p.M = p.F[keep], p.C[keep], p.U[keep], p.K[keep], p.M[keep]
        r = Part('cuff', 'Cloth', mat, 'B', 1.)
        ring_band(r, S_, ucut - .055, ucut + .005, 2, 18, .0055)
        r.done()
        q = (r.V - J['upperarm']) @ B.ARM_DIR / np.linalg.norm(J['lowerarm'] - J['upperarm'])
        a, c = sm(.22, -.22, q), sm(.80, 1.18, q)
        r.W = dict(clavicle_l=a * .75, spine_03=a * .25, upperarm_l=np.clip(1 - a - c, 0, 1), lowerarm_l=c)
        P.append(r)
    else:
        r = Part('cuff', 'Cloth', 'trim', 'B', 1.)
        ring_band(r, S_, .955, 1., 1, 18, .0035)
        r.done()
        r.W = dict(lowerarm_l=np.ones(len(r.V)))
        P.append(r)
    return P + [mirror(q, q.name + '_r') for q in P]


def belt(kind, mat='leather', w=.034, z=1.045, buckle=True, k=1.):
    r = np.array((.146, .146, .118, .120) if kind == 'f' else (.162, .162, .135, .135)) * k
    L = Loft([(0, .010, z - w / 2), (0, .010, z + w / 2)], [tuple(r)] * 2, 2.35, x=(1, 0, 0), y=(0, -1, 0))
    p = Part('belt', 'Cloth', mat, 'B', 1.)
    ring_band(p, L, 0, 1, 1 if w < .05 else 3, 36, .0045)
    skin(p, None, 'spine_01')
    P = [p]
    if buckle:
        from mechkit import T
        b = Part('buckle', 'Cloth', 'metal', 'B', 1.)
        b.geo(box(.044, .009, w * 1.25, .003, T(0, .010 - r[2] - .006, z), 'metal'))
        skin(b, None, 'spine_01')
        P.append(b)
    return P


def sash(kind):
    """a broad cloth wound round the waist, its ends hanging at the hip"""
    P = belt(kind, 'trim', .085, 1.060, False, 1.045)
    r = .150 if kind == 'f' else .160
    q = [(r * .80, -.075, 1.040), (r * .86, -.088, .985), (r * .90, -.092, .900), (r * .93, -.090, .800)]
    t = Part('sash_end', 'Cloth', 'trim', 'B', 1.)
    panel(t, B.fix_out(B.Strip(q, [.018, .026, .032, .036], (.8, .6, 0), 1., .006), (0, 0, .9)), 10, 6, t=.004, hem=.001)
    z = t.done().V[:, 2]
    a = sm(.88, 1.0, z)
    t.W = dict(pelvis=a, thigh_l=1 - a)
    return P + [t]


def collar(mat='main', h=.030, r=1.):
    """a low standing collar: it follows the neckline of the top it belongs to, a little outside of it, so that nothing shows through"""
    D = B.SURF['top']
    vs = np.linspace(0, 1, 31)
    c = np.array([0, .018, 0])
    at = lambda u, o: D.P(np.full(30, u), vs[:-1]).reshape(-1, 3) + D.N(np.full(30, u), vs[:-1]).reshape(-1, 3) * o
    us = np.linspace(.8, 1, 81)
    z = np.array([D.P(np.full(1, u), np.full(1, .25)).reshape(3)[2] for u in us])
    low = float(us[int(np.argmin(np.abs(z - (z[-1] - .013))))])
    a, b = at(low, .0012), at(1., .0042)
    mid = at((low + 1) / 2, .0046)
    in_ = lambda q, k, up: (q - c) * [k, k, 1] + c + [0, 0, up]
    top = in_(b, .955 * r, h * .75)
    rows = [a, mid, b, in_(b, .985 * (1 + r) / 2, h * .38), top, in_(top, .972, .0022), in_(top, .935, .0002), in_(b, .90, -.004)]
    p = Part('collar', 'Cloth', mat, 'B', 1.)
    p.grid(np.stack(rows), np.array([0, .12, .25, .55, .92, .96, 1., 1.3]), vs, True)
    p.done()
    p.W = {'spine_03': np.full(len(p.V), .78), 'neck_01': np.full(len(p.V), .22)}
    return p


def front_band(kind, mat='trim', w=.020, u0=.05, u1=.97):
    """an edging down the middle of the front"""
    D = B.SURF['top']
    p = Part('placket', 'Cloth', mat, 'B', 1.)

    class F(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a, b = u0 + (u1 - u0) * u, .25 + (v - .5) * w
            return D.P(a.ravel(), b.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), b.ravel()).reshape(*u.shape, 3) * .0035
        N = Disp.N
    panel(p, B.fix_out(F(), (0, .02, 1.2)), 16, 3, t=.004)
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    return p


def peplum(z1, flare=1., mat='main', deep=.012, flutes=7, slit=False):
    """the skirt of a tunic or coat, from the waist down over the hips"""
    P = skirt(z1, flare, mat, flutes, deep, 'peplum')
    for p in P:
        p.V = np.array([0, .010, 0]) + (p.V - [0, .010, 0]) * [1.045, 1.045, 1] + [0, 0, .004]
    return P


def tops():
    """name -> pieces"""
    T_ = {}

    def reg(f):
        T_[f.__name__] = f
        return f

    @reg
    def shirt(k):                                        # short sleeves, belted, for the heat
        return [torso(k)] + sleeves(1.10, cut=.40) + forearms() + hands() + [collar('trim', .020)] + peplum(.845, .5) + belt(k)

    @reg
    def tunic(k):                                        # knee-long, plain, with a sash
        t = torso(k)
        return [t, front_band(k)] + sleeves(1.12) + wrists() + hands() + [collar('trim', .028)] + peplum(.62, .75, deep=.014) + sash(k)

    @reg
    def robe(k):                                         # the merchants' and elders' long robe
        t = torso(k)
        return [t, front_band(k, 'second', .060)] + sleeves(1.28) + wrists() + hands() + [collar('second', .032)] + peplum(.125, .62, deep=.016, flutes=8) + sash(k)

    @reg
    def jacket(k):                                       # work jacket, sleeves rolled to the elbow
        t = torso(k)
        P = [t, front_band(k, 'leather', .016)] + sleeves(1.10, cut=.565) + forearms() + hands() + [collar('main', .042, 1.06)] + peplum(.88, .3, deep=.006) + belt(k, 'leather', .046)
        from mechkit import T, R as RX
        for s in (1, -1):
            q = Part('pocket', 'Cloth', 'second', 'B', 1.)
            y = .012 - (.133 if k == 'f' else .138)
            q.geo(box(.070, .012, .062, .004, T(s * .072, y + .014, 1.268) @ RX('X', -4) @ RX('Z', s * 20), 'second'))
            skin(q, None, 'spine_03')
            P.append(q)
        return P

    @reg
    def vest(k):                                         # a shirt with a waistcoat over it
        t = torso(k, 'second')
        P = [t] + sleeves(1.14, 'second') + wrists() + hands() + [collar('second', .026)]
        D = B.SURF['top']

        class V(Surf):
            sgn = 1

            def P(self, u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                w = .285 + v * .930                                            # open in front
                e = np.minimum(np.abs(((w - 0 + .5) % 1) - .5), np.abs(((w - .5 + .5) % 1) - .5))    # the arm holes at both sides
                top = .955 - .30 * np.exp(-(e / .085) ** 4) - .16 * sm(.05, 0, np.minimum(v, 1 - v))
                a = .0 + top * u
                return D.P(a.ravel(), w.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), w.ravel()).reshape(*u.shape, 3) * .0085
            N = Disp.N
        q = Part('vest', 'Cloth', 'main', 'B', 1.1)
        panel(q, B.fix_out(V(), (0, .02, 1.2)), 16, 44, t=.006, hem=.0014)
        B.skin_z(q, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
        B.arm_share(q, .8)
        return P + [q] + peplum(.90, .3, 'second', deep=.006) + belt(k, 'leather', .030, 1.040)

    @reg
    def coat(k):                                         # formal: high collar, long skirts
        t = torso(k)
        return [t, front_band(k, 'trim', .030)] + sleeves(1.06) + wrists() + hands() + [collar('trim', .052, 1.04)] + peplum(.47, .85, deep=.010, flutes=6) + belt(k, 'trim', .040, 1.045)

    @reg
    def poncho(k):                                       # travellers' cape over a shirt
        t = torso(k, 'second')
        P = [t] + sleeves(1.10, 'second') + wrists() + hands() + peplum(.86, .4, 'second', deep=.006) + belt(k)
        C_ = [(0, .018, 1.452), (0, .020, 1.425), (0, .020, 1.408), (0, .020, 1.372), (0, .018, 1.300), (0, .016, 1.200), (0, .014, 1.090)]
        R_ = [(.074, .074, .074, .074), (.098, .098, .088, .090), (.150, .150, .110, .112), (.214, .214, .136, .134), (.268, .268, .168, .162), (.300, .300, .186, .180), (.322, .322, .200, .194)]
        L = Loft(C_, R_, [2.1, 2.1, 2.15, 2.2, 2.2, 2.2, 2.2], x=(1, 0, 0), y=(0, -1, 0))

        class Cape(Surf):
            sgn = 1

            def P(self, u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                e = np.abs(((v - .25 + .25) % .5) - .25) / .25                 # 0 over the arms .. 1 in front and behind
                a = u * (.80 + .20 * e ** 1.5)
                p = L.P(a, v)
                w = .012 * np.sin(v * TAU * 7 + 2 * np.sin(u * 3)) * sm(.35, 1, u)
                return p + unit(p - np.stack([0 * u, 0 * u + .018, p[..., 2]], -1)) * w[..., None]
            N = Disp.N
        q = Part('cape', 'Cloth', 'main', 'B', 1.1)
        S_ = Cape()
        us, vs = np.array([0, .05, .12, .20, .30, .40, .50, .60, .70, .80, .90, 1.]), np.linspace(0, 1, 41)
        g = S_.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
        c = np.array([0, .018, 0])
        q.grid(np.concatenate([g, ((g[-1] - c) * [.965, .965, 1] + c + [0, 0, .006])[None], ((g[-4] - c) * [.95, .95, 1] + c)[None]]), np.append(us, [1.01, 1.02]), vs, True)
        x, y, z = q.done().V.T
        q.W = {'spine_03': np.ones(len(x))}
        B.arm_share(q, 1.)
        for s, S in ((1, 'l'), (-1, 'r')):
            a = sm(.15, .27, x * s) * sm(1.40, 1.28, z) * .55
            for n in q.W:
                q.W[n] = q.W[n] * (1 - a)
            q.W['upperarm_' + S] = q.W['upperarm_' + S] + a
        r = Part('cape_neck', 'Cloth', 'trim', 'B', 1.)
        r2 = B.Roll(np.stack([.066 * np.sin(np.linspace(0, TAU, 13) + pi), .016 - .064 * np.cos(np.linspace(0, TAU, 13) + pi), 1.430 + .012 * (1 - np.cos(np.linspace(0, TAU, 13) + pi))], 1), [(.017, .020)] * 13, 2.)
        surface(r, r2, 24, 10)
        B.skin_ring(r)
        return P + [q, r]

    @reg
    def wrap(k):                                         # crossed over the breast, short wide sleeves
        t = torso(k)
        P = [t] + sleeves(1.30, cut=.565) + forearms() + hands() + peplum(.80, .6, deep=.012) + sash(k)
        D = B.SURF['top']
        for i, s in enumerate((1, -1)):
            class E_(Surf):
                sgn = 1

                def P(self, u, v, s=s, i=i):
                    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                    a = .20 + .79 * u
                    b = .25 + s * (-.085 + .205 * u ** .9) + (v - .5) * .040
                    return D.P(a.ravel(), b.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), b.ravel()).reshape(*u.shape, 3) * (.004 + .003 * i)
                N = Disp.N
            q = Part('lapel', 'Cloth', 'trim', 'B', 1.)
            panel(q, B.fix_out(E_(), (0, .02, 1.25)), 14, 3, t=.004)
            B.skin_z(q, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
            B.arm_share(q)
            P.append(q)
        return P + [collar('trim', .022)]

    @reg
    def guard(k):                                        # the town watch: a plain coat, a short yoke, a cross belt
        t = torso(k)
        P = [t, front_band(k, 'second', .050)] + sleeves(1.06) + B.glove(1) + B.glove(-1) + [collar('second', .046, 1.04)] + peplum(.70, .55, deep=.008, flutes=6) + belt(k, 'leather', .050)
        dye(P, glove='leather', strap='leather')
        m = dye([B.mantle()], ivory='second')[0]
        D = B.SURF['top']
        q = Part('crossbelt', 'Cloth', 'leather', 'B', 1.)

        class X_(Surf):
            sgn = 1

            def P(self, u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                w = v * 1.
                a = .16 + .34 * (1 + np.cos((w - .10) * TAU)) + (u - .5) * .075
                return D.P(a.ravel(), w.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), w.ravel()).reshape(*u.shape, 3) * .0055
            N = Disp.N
        X = X_()
        us, vs = np.linspace(0, 1, 3), np.linspace(0, 1, 37)
        g = X.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
        c = np.array([0, .015, 0])
        q.grid(np.concatenate([(g[:1] - c) * [.965, .965, 1] + c, g, (g[-1:] - c) * [.965, .965, 1] + c]), np.array([-.1, 0, .5, 1, 1.1]), vs, True)
        B.skin_z(q, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
        B.arm_share(q)
        return P + [m, q]
    return T_


TOPS = tops()
#           name -> (cuts it is made in)
BOTH = ('shirt', 'tunic', 'robe', 'jacket', 'vest', 'coat', 'poncho', 'guard')


# ---------------------------------------------------------------------------------------------- bottoms
def bottoms(n):
    if n == 'trousers':
        return pants([1., 1., 1.02, 1.04, 1.06, 1.06, 1.08, 1.30]) + hem(1.) + shoes('shoe')
    if n == 'sarouel':
        return pants([1., 1.0, 1.12, 1.34, 1.46, 1.46, 1.30, .92]) + hem(.78, 'trim') + [q for q in shins() if 1] + shoes('sandal')
    if n == 'work':
        return pants([1., 1.02, 1.05, 1.08, 1.10, 1.10, 1.06, 1.]) + shoes('boot')
    if n == 'slim':
        return pants([1., .97, .93, .88, .86, .82, .74, .92]) + hem(.80, long=True) + shoes('shoe')
    if n == 'skirt':
        return skirt(.135, .75, deep=.020) + shoes('shoe') + shins(.40, .88)
    if n == 'robe':                                                          # under a robe: only shoes and the ankles
        return shoes('shoe') + dye(shins(.40, .92), skin='bottom')
    if n == 'sandals':
        return shoes('sandal') + shins(.40, .88)
    if n == 'midi':
        return skirt(.44, 1.15, flutes=8, deep=.022) + dye(shins(), skin='second') + thighs('second') + shoes('ankle')
    raise KeyError(n)


def thighs(mat):
    with tables(LEG_R=wider(B.LEG_R, [.9, .84, .80, .78, .76, .72, .68, .80])):
        P = [B.leg(1)]
    p = P[0]
    keep = p.V[p.F][..., 2].min(1) > .44
    keep &= p.V[p.F][..., 2].max(1) < .90
    p.F, p.C, p.U, p.K, p.M = p.F[keep], p.C[keep], p.U[keep], p.K[keep], p.M[keep]
    dye([p], trouser=mat)
    return [p, mirror(p, 'thigh_r')]


def hem(k, mat='bottom', long=False):
    L = Loft([(.1115, .012, .320), (.1130, .018, .255)], [(.080 * k, .072 * k, .074 * k, .088 * k), (.074 * k, .068 * k, .071 * k, .084 * k)], 2.1, x=(1, 0, 0), y=(0, -1, 0))
    if k < .9 and not long:
        p = Part('hem', 'Cloth', mat, 'B', 1.)
        ring_band(p, L, .35, 1., 1, 20, .0045)
        p.done()
        p.W = dict(calf_l=np.ones(len(p.V)))
        return [p, mirror(p, 'hem_r')]
    # full length: the leg goes on down to the shoe
    L = Loft([(.1130, .017, .275), (.1138, .020, .200), (.1142, .020, .130), (.1142, .017, .078)], [tuple(x * k for x in q) for q in ((.0750, .070, .0730, .0880), (.0700, .066, .0700, .0820), (.0690, .065, .0720, .0800), (.0715, .068, .0790, .0820))], 2.1, x=(1, 0, 0), y=(0, -1, 0))
    f = B.Fold(.20, .45)
    for q, (u, a, v0) in enumerate(((.55, .0050, .1), (.72, .0060, .45), (.88, .0050, .75))):
        f.add([(u - .03, v0), (u + .03, v0 + .16), (u - .02, v0 + .34), (u + .03, v0 + .5)], .010, a, 1 if q % 2 else -1)
    p = Part('hem', 'Cloth', mat, 'B', 1.)
    us, vs = np.array([0, .15, .3, .45, .55, .65, .75, .85, .94, 1.]), np.linspace(0, 1, 19)
    D = Disp(L, lambda u, v: f(u, v))
    g = D.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
    c = np.array([.1142, .017, 0])
    p.grid(np.concatenate([g, (g[-1:] - c) * [.94, .94, 1] + c + [0, 0, .003], (g[-3:-2] - c) * [.90, .90, 1] + c]), np.append(us, [1.01, 1.02]), vs, True)
    B.weights_foot(p)
    z = p.V[:, 2]
    k_ = sm(.150, .070, z) * .35
    p.W = dict(calf_l=1 - k_, foot_l=k_)
    return [p, mirror(p, 'hem_r')]


# ---------------------------------------------------------------------------------------------- what people carry
def gear(n):
    from mechkit import cyl, lathe, tube, T, R as RX, frame as fr
    P = []

    def g(name, mat, geo, bone, w=None):
        p = Part(name, 'Gear', mat, 'B', 1.)
        for q in geo:
            p.geo(q)
        skin(p, None, bone)
        P.append(p)
        return p

    def strap(z0, x0, x1, w=.030, lift=.0165, mat='leather'):
        """from one shoulder across the body to the other hip"""
        D = TP.TORSO

        class X_(Surf):
            sgn = 1

            def P(self, u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                w_ = v * 1.
                a = .06 + .425 * (1 + np.cos((w_ - (.10 if x0 < 0 else .40)) * TAU)) + (u - .5) * w * 2.2
                a = np.clip(a, 0, .985)
                return D.P(a.ravel(), w_.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), w_.ravel()).reshape(*u.shape, 3) * lift
            N = Disp.N
        X = X_()
        us, vs = np.linspace(0, 1, 2), np.linspace(0, 1, 37)
        gr = X.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
        c = np.array([0, .015, 0])
        q = Part('strap', 'Gear', mat, 'B', 1.)
        q.grid(np.concatenate([(gr[:1] - c) * [.97, .97, 1] + c, gr, (gr[-1:] - c) * [.97, .97, 1] + c]), np.array([-.1, 0, 1, 1.1]), vs, True)
        B.skin_z(q, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
        B.arm_share(q, .8)
        P.append(q)
    if n == 'satchel':
        strap(0, -1, 1)
        M = T(.200, .030, .900) @ RX('Z', 90) @ RX('X', 6)
        g('bag', 'leather', [box(.210, .070, .170, .014, M, 'leather'), box(.216, .080, .092, .012, M @ T(0, 0, .046), 'acc'), box(.024, .088, .030, .003, M @ T(0, 0, .004), 'metal')], 'pelvis')
    elif n == 'apron':
        q = [(0, -.142, 1.300), (0, -.146, 1.200), (0, -.140, 1.080), (0, -.146, .980), (0, -.156, .850), (0, -.166, .700), (0, -.172, .600)]

        class A_(Surf):
            sgn = 1

            def P(self, u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                z = 1.300 - .700 * u
                y = -np.interp(z, [.60, .75, .90, 1.0, 1.06, 1.14, 1.22, 1.30], [.188, .178, .160, .146, .140, .148, .152, .146])
                hw = np.interp(z, [.60, .85, 1.0, 1.06, 1.12, 1.30], [.190, .186, .168, .150, .105, .085])
                a = (v - .5) * 2
                x = a * hw
                r = np.interp(z, [.6, 1., 1.3], [.26, .20, .24])
                back = r - np.sqrt(np.maximum(r * r - x * x, 1e-6))
                return np.stack([x, y + back * 1.05 + .004 * np.sin(a * 7 + u * 4) * sm(.45, 1, u), z], -1)
            N = Disp.N
        p = Part('apron', 'Gear', 'acc', 'B', 1.)
        panel(p, B.fix_out(A_(), (0, 0, 1.)), 20, 16, t=.005, hem=.0012)
        x, y, z = p.done().V.T
        s1, s2, s3 = sm(1.00, 1.06, z), sm(1.10, 1.17, z), sm(1.20, 1.27, z)
        a, side = sm(.80, 1.0, z), sm(-.10, .10, x)
        w = (1 - a) * .82
        p.W = dict(spine_03=s3 * s2 * s1, spine_02=s2 * s1 * (1 - s3), spine_01=s1 * (1 - s2), pelvis=(1 - s1) * (1 - w), thigh_l=(1 - s1) * w * side, thigh_r=(1 - s1) * w * (1 - side))
        P.append(p)
        P += dye(belt('m', 'acc', .022, 1.055, False, 1.06), acc='second')
        for s in (1, -1):
            c = np.array([(s * .080, -.146, 1.300), (s * .082, -.128, 1.360), (s * .078, -.060, 1.425), (s * .066, .030, 1.440), (s * .02, .092, 1.420), (0, .100, 1.405)])
            t = Part('halter', 'Gear', 'second', 'B', 1.)
            surface(t, Loft(c, [(.010, .003)] * 6, 2.4, x=(1, 0, 0)), 14, 8)
            skin(t, None, 'spine_03')
            B.arm_share(t, .8)
            P.append(t)
    elif n == 'shawl':
        P += [q for q in dye(B.scarf(), scarf='acc') if q.name != 'scarf_tail']
    elif n == 'tools':
        P += belt('m', 'leather', .040, 1.020, True, 1.075)
        for x, y, a in ((.166, -.030, 80), (-.166, -.030, -80), (-.150, .070, -125)):
            M = T(x, y, .965) @ RX('Z', a)
            g('pouch', 'leather', [box(.075, .040, .085, .008, M, 'leather'), box(.079, .046, .034, .006, M @ T(0, 0, .028), 'leather')], 'pelvis')
        M = T(.158, .055, .935) @ RX('X', 8)
        g('wrench', 'metal', [cyl(.0075, -.10, .06, .002, 8, M, 'metal'), box(.030, .012, .038, .003, M @ T(0, 0, .075), 'metal')], 'pelvis')
    elif n == 'basket':
        rib = lathe([(.112, 0), (.120, .02), (.128, .10), (.142, .24), (.152, .34), (.158, .345), (.158, .365), (.148, .370), (.136, .345), (.120, .12), (0, .10)], 20, T(0, .245, 1.060), 'wood')
        g('basket', 'wood', [rib], 'spine_03')
        rng = np.random.default_rng(4)
        fruit = []
        for i in range(13):
            a, r = rng.random() * TAU, .105 * sqrt(rng.random())
            fruit.append(lathe([(0, -.030), (.022, -.020), (.031, 0), (.022, .021), (0, .029)], 8, T(r * cos(a), .245 + r * sin(a), 1.385 + .012 * rng.random()), ['trim', 'acc', 'gold'][i % 3]))
        g('fruit', 'trim', fruit, 'spine_03')
        for s in (1, -1):
            t = Part('shoulder', 'Gear', 'leather', 'B', 1.)
            c = np.array([(s * .085, .118, 1.360), (s * .100, .070, 1.428), (s * .105, .010, 1.438), (s * .112, -.070, 1.400), (s * .122, -.120, 1.310), (s * .130, -.090, 1.200), (s * .110, .080, 1.120), (s * .080, .140, 1.120)])
            surface(t, Loft(c, [(.015, .005)] * 8, 2.6, x=(1, 0, 0)), 22, 8)
            skin(t, None, 'spine_03')
            B.arm_share(t, .7)
            P.append(t)
    elif n == 'pack':
        M = T(0, .195, 1.235)
        g('pack', 'acc', [box(.270, .130, .330, .035, M, 'acc'), box(.200, .050, .150, .016, M @ T(0, .080, -.060), 'leather'), cyl(.055, -.165, .165, .012, 14, M @ T(0, .005, .205) @ RX('Y', 90), 'second')], 'spine_03')
        for s in (1, -1):
            t = Part('shoulder', 'Gear', 'leather', 'B', 1.)
            c = np.array([(s * .085, .130, 1.360), (s * .100, .070, 1.428), (s * .105, .010, 1.438), (s * .112, -.070, 1.400), (s * .122, -.120, 1.310), (s * .130, -.090, 1.200), (s * .110, .080, 1.120), (s * .080, .140, 1.120)])
            surface(t, Loft(c, [(.015, .005)] * 8, 2.6, x=(1, 0, 0)), 22, 8)
            skin(t, None, 'spine_03')
            B.arm_share(t, .7)
            P.append(t)
    elif n == 'necklace':
        beads = []
        for i in range(17):
            a = (i / 16 - .5) * radians(200)
            r = .0095 if i % 4 else .0140
            beads.append(lathe([(0, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (0, r)], 8, T(.086 * sin(a), .010 - .128 * cos(a) - (.010 if abs(a) < 1 else 0), 1.412 - .070 * cos(a)), 'trim' if i % 4 else 'gold'))
        g('beads', 'trim', beads, 'spine_03')
    elif n == 'pads':
        for s, S in ((1, 'l'), (-1, 'r')):
            L = Loft([(s * .120, .018, 1.425), (s * .165, .018, 1.424), (s * .205, .020, 1.392), (s * .232, .022, 1.340)], [(.062, .050)] * 1 + [(.082, .034), (.084, .030), (.078, .022)], 2.4, x=(0, 1, 0))
            t = Part('pad', 'Gear', 'metal', 'B', 1.)
            surface(t, L, 8, 16, cap0=.008, cap1=.010)
            skin(t, None, 'clavicle_' + S)
            t.W = {'clavicle_' + S: np.full(len(t.V), .5), 'upperarm_' + S: np.full(len(t.V), .5)}
            P.append(t)
    elif n == 'crate':
        M = T(0, -.330, 1.160)
        q = [box(.340, .250, .220, .010, M, 'wood')]
        for z in (-.080, .080):
            q.append(box(.356, .266, .030, .004, M @ T(0, 0, z), 'second'))
        g('crate', 'wood', q, 'spine_03')
    else:
        raise KeyError(n)
    return P


def spectacles():
    """round wire glasses"""
    import av_head as H
    P = []
    p = Part('wire', 'Gear', 'metal', 'B', 1.)
    for s in (1, -1):
        c = v3(s * .0395, -.0995, 1.5600)
        a = np.linspace(0, TAU, 21)
        pts = c + np.stack([np.cos(a) * .0255, .012 * (np.cos(a) * s > 0) * np.abs(np.cos(a)) + 0 * a, np.sin(a) * .0250], 1)
        surface(p, Loft(pts, [(.0011, .0011)] * 21, 2., x=(0, 1, 0)), 20, 5)
        surface(p, Loft([(s * .0650, -.0880, 1.5640), (s * .0800, -.050, 1.5660), (s * .0840, .010, 1.5660)], [(.0011, .0011)] * 3, 2., x=(0, 0, 1)), 4, 5)
    surface(p, Loft([(.0145, -.1010, 1.5650), (0, -.1035, 1.5680), (-.0145, -.1010, 1.5650)], [(.0011, .0011)] * 3, 2., x=(0, 0, 1)), 4, 5)
    skin(p, None, 'head')
    p.done()
    p.V = H.fit(p.V)
    return [p]


def earrings():
    import av_head as H
    from mechkit import lathe, T
    p = Part('ear_drops', 'Gear', 'gold', 'B', 1.)
    for s in (1, -1):
        p.geo(lathe([(0, .013), (.0016, .012), (.0018, .004), (.0052, -.003), (.0060, -.009), (.0030, -.015), (0, -.016)], 8, T(s * .0835, .0100, 1.5210), 'gold'))
    skin(p, None, 'head')
    p.done()
    p.V = H.fit(p.V)
    return [p]


GEAR = ('satchel', 'apron', 'shawl', 'tools', 'basket', 'pack', 'necklace', 'pads')


def build(n):
    B.SURF.clear()
    k, _, r = n.partition('_')
    if k == 'top':
        c, _, f = r.partition('_')
        return TOPS[c](f or 'f')
    if k == 'legs':
        return bottoms(r)
    if r == 'glasses':
        return spectacles()
    if r == 'earrings':
        return earrings()
    return gear(r)
