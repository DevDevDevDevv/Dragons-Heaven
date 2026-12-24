"""What she can wear besides the clothes she set out in. Every garment is a list of parts cut on her own patterns, so it moves as her clothes do.
p.region: the part of the garment that something else may cover (see Covers in clothing.json). A region called XAlt is drawn only while X is covered.
Materials main, second and trim take the dyes; everything else has a colour of its own"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
from ck import *
import ck
import av_body as B, av_rig as RG, av_gear as AG, av_hair as AH, av_head as H, cv_wear as CW
from av_rig import J, HX, PALM, ACR, hp
from tp_body import tables, wider
from mechkit import lathe, cyl, tube, ring, rivet, T, R as RX, frame as fr
from cv_wear import box, dye, mirror
Z_BODY = [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')]
WEAR = {}


def garment(f):
    WEAR[f.__name__] = f
    return f


def rg(region, P):
    for p in P if isinstance(P, list) else [P]:
        p.done()
        p.region = region
    return P if isinstance(P, list) else [P]


def cut(p, keep):
    """leave out faces"""
    p.F, p.C, p.U, p.K, p.M = p.F[keep], p.C[keep], p.U[keep], p.K[keep], p.M[keep]
    return p


def both(P):
    return P + [mirror_(p) for p in P]


def mirror_(p):
    q = mirror(p, p.name + '_r')
    if hasattr(p, 'region'):
        q.region = p.region
    if hasattr(p, 'seam'):
        q.seam = tuple(x * [-1, 1, 1] for x in p.seam)
    return q


def body_w(p, k=1.):
    B.skin_z(p, Z_BODY)
    B.arm_share(p, k)
    return p


def rigid(name, mat, geo, W):
    """hard things: buckles, pockets, buttons"""
    p = Part(name, 'Gear', mat, 'B', 1.)
    for g in geo if isinstance(geo, list) else [geo]:
        p.geo(g)
    n = len(p.done().V)
    if isinstance(W, str):
        W = {W: 1.}
    p.W = {b: np.full(n, w) for b, w in W.items()}
    return p


# ---------------------------------------------------------------------------------------------- patterns
def top_(mat='main', over=0., blouse=.0065):
    """a body; over: thicker, for what goes on top of something else"""
    if not over:
        return CW.torso('f', mat)
    f = B.Fold(.46, .90)
    for s in (1, -1):
        c, b = (lambda v, s=s: .25 + s * v), (lambda v, s=s: .75 + s * v)
        f.add([(.66, c(-.205)), (.62, c(-.15)), (.585, c(-.08))], .015, .0048, s)
        f.add([(.52, c(-.215)), (.46, c(-.16)), (.40, c(-.10))], .015, .0045, s)
        f.add([(.70, b(-.19)), (.62, b(-.12)), (.56, b(-.05))], .016, .0048, -s)
        f.add([(.52, b(-.20)), (.45, b(-.13)), (.39, b(-.04))], .015, .0042, -s)
    D = Disp(B.TORSO, lambda u, v: f(u, v) * sm(.985, .86, u) + over * sm(1.0, .90, u) + .001 + blouse * np.exp(-((u - .115) / .08) ** 2))
    B.SURF['top'] = D
    p = Part('torso', 'Cloth', mat, 'B', 1.15)
    surface(p, D, 0, 40, us=[0, .04, .08, .12, .16, .21, .26, .32, .38, .44, .50, .56, .62, .68, .74, .79, .84, .89, .935, .97, 1.])
    return body_w(p)


WIDE = [1., 1.0, 1.10, 1.30, 1.42, 1.42, 1.22, 1.]                                           # the widest trousers there are
UA = .36                                                                                # of the sleeve: what lies above goes out of sight under a poncho


def upper_arm(p):
    """a sleeve in two parts, Upperarm and Sleeve"""
    us = np.unique(p.U[..., 0])
    uj = us[np.argmin(np.abs(us - UA))]
    up = p.U[..., 0].max(1) < uj + 1e-6
    b = Part('sleeve_up', p.group, 'main', 'B', p.dens)
    b.V, b.F, b.C, b.U, b.K, b.M, b.nv, b.nc, b.W = p.V.copy(), p.F[up], p.C[up], p.U[up], p.K[up], p.M[up], p.nv, p.nc, {k: w.copy() for k, w in p.W.items()}
    p.seam = b.seam = seam_(p, uj)
    cut(p, ~up)
    return rg('Upperarm', both([b])) + rg('Sleeve', both([p]))


def arms(k=1.06, mat='main', upto=None, cuff='second', kc=1., whole=False):
    """long sleeves end as those of her jacket do, so that whatever fits over that fits over these. upto: cut there, with the edge rolled"""
    ks = [1., 1.02, k, k, k, (k + 1) / 2, 1., 1., kc] if not upto else [1., 1.02] + [k] * 7
    with tables(SL_R=wider(B.SL_R, ks)):
        p = CW.sew(B.sleeve(1))
        S_ = B.SURF['sleeve']
    P = dye([p], jacket=mat)
    r = Part('cuff', 'Cloth', cuff, 'B', 1.)
    if upto:
        cut(p, p.U[..., 0].max(1) <= upto + 1e-6)
        ring_band(r, S_, upto - .070, upto + .005, 4, 18, .0065)
    else:
        ring_band(r, S_, .915, 1., 5, 18, .0042)
    q = (r.done().V - J['upperarm']) @ B.ARM_DIR / np.linalg.norm(J['lowerarm'] - J['upperarm'])
    a, c = sm(.22, -.22, q), sm(.80, 1.18, q)
    r.W = dict(clavicle_l=a * .75, spine_03=a * .25, upperarm_l=np.clip(1 - a - c, 0, 1), lowerarm_l=c)
    return rg('Sleeve', both(P + [r])) if whole else upper_arm(P[0]) + rg('Sleeve', both(P[1:] + [r]))


def rib(u0, u1, mat='second', t=.0045):
    """the knitted border at the waist"""
    p = Part('rib', 'Cloth', mat, 'B', 1.)
    ring_band(p, B.SURF['top'], u0, u1, 3, 40, t)
    return body_w(p)


def tail_(z1=.86, flare=.5, mat='main', deep=.008, flutes=7, k=1.015):
    """the part of a shirt that hangs over the hips: it leaves the body of the shirt without a seam"""
    D = B.SURF['top']
    p = CW.peplum(z1, flare, mat, deep, flutes)[0].done()
    p.V = np.array([0, .010, 0]) + (p.V - [0, .010, 0]) * [k, k, 1]
    u, v = np.zeros(len(p.V)), np.zeros(len(p.V))
    u[p.F.ravel()], v[p.F.ravel()] = p.U[..., 0].ravel(), p.U[..., 1].ravel()
    a = u < .30
    z0 = 1.085
    uu = np.linspace(0, .3, 61)
    zz = D.P(uu, np.full(61, .0)).reshape(-1, 3)[:, 2]
    z = p.V[a, 2] + (z0 - p.V[a, 2]) * sm(.16, 0, u[a]) * .75                                    # the first rows start higher, on the shirt itself
    w = np.interp(z, zz, uu)
    q = D.P(w, v[a] % 1) + D.N(w, v[a] % 1) * (.0004 + .010 * u[a])[:, None]
    b = sm(.30, .10, u[a])[:, None]
    p.V[a] = q * b + np.concatenate([p.V[a, :2], z[:, None]], 1) * (1 - b)
    CW.skirt_weights(p, z1 < .5)
    t = Part('t', 'Cloth', mat, 'B', 1.)
    t.done = lambda: t
    t.V, t.W = p.V.copy(), {}
    B.skin_z(t, Z_BODY)
    c = sm(1.005, 1.060, p.V[:, 2])
    p.W = {n: p.W.get(n, 0 * c) * (1 - c) + t.W.get(n, 0 * c) * c for n in set(p.W) | set(t.W)}
    with tables(LEG_R=wider(B.LEG_R, WIDE)):                                                     # clear of the widest trousers
        outside(p, both([B.leg(1)]), .005, 3)
    return [p]


def fr_on(S_, u, v, h=0.):
    """a frame on a surface with x to the wearer's left and y up"""
    F = S_.frame(u, v, h)
    n = F[:3, 2]
    x = unit(np.cross(v3(0, 0, 1), n))
    return fr(F[:3, 3], n, x)


def buttons(us, v=.25, h=.0065, r=.0052, mat='bronze', S_=None):
    S_ = S_ or B.SURF['top']
    P = []
    for i, u in enumerate(us):
        F = fr_on(S_, u, v, h)
        p = rigid('button', mat, lathe([(r, -.001), (r, .0012), (r * .75, .0022), (r * .3, .0016), (0, .0016)], 8, F, mat), 'spine_03')
        body_w(p, .5)
        P.append(p)
    return P


def pocket(u, v, w, h, mat='main', flap=True, d=.010, S_=None, button=True, lift=0.):
    """a patch pocket that follows the chest"""
    S_ = S_ or B.SURF['top']

    class K_(Surf):
        sgn = 1

        def __init__(s, w, h, dy, d):
            s.q = (w, h, dy, d)

        def P(s, a, b):
            a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
            w, h, dy, d = s.q
            U, V = u + (dy + (.5 - a) * h) / .46, v + (b - .5) * w / .84
            o = d * (1 - (2 * b - 1) ** 4) * sm(0, .2, a) * sm(1., .9, a) + .0022 + lift
            return S_.P(U.ravel(), V.ravel()).reshape(*a.shape, 3) + S_.N(U.ravel(), V.ravel()).reshape(*a.shape, 3) * o[..., None]
        N = Disp.N
    P = []
    p = Part('pocket', 'Cloth', mat, 'B', 1.)
    panel(p, B.fix_out(K_(w, h, 0, d), (0, .02, 1.2)), 6, 6, t=.003, hem=.0006)
    P.append(body_w(p))
    if flap:
        q = Part('flap', 'Cloth', mat, 'B', 1.)
        panel(q, B.fix_out(K_(w * 1.08, h * .40, h * .36, d + .0030), (0, .02, 1.2)), 4, 6, t=.0035, hem=.0006)
        P.append(body_w(q))
        if button:
            c, n = q.V[np.argsort(q.V[:, 2])[:6]].mean(0), None
            F = fr_on(S_, u + h * .24 / .46, v, d + .0075 + lift)
            P.append(body_w(rigid('stud', 'bronze', lathe([(.0045, -.002), (.0045, .001), (.003, .002), (0, .002)], 8, F, 'bronze'), 'spine_03'), .5))
    return P


def epaulettes(mat='second', lift=.012):
    """a tongue of cloth along each shoulder"""
    P = []
    c = Crv([(.075, .016, 1.432), (.105, .016, 1.424), (.135, .017, 1.413), (.168, .018, 1.392)])

    class E_(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            q = c(u)
            k = np.where(u < .12, np.sqrt(np.maximum(1 - ((.12 - u) / .12) ** 2, .05)), 1)
            return q + np.stack([0 * u, (v - .5) * .040 * k, lift - .010 * (2 * v - 1) ** 2], -1)
        N = Disp.N
    p = Part('epaulette', 'Cloth', mat, 'B', 1.)
    panel(p, B.fix_out(E_(), (.12, .016, 1.30)), 7, 4, t=.004, hem=.0006)
    p.W = {'clavicle_l': np.full(len(p.done().V), .55), 'spine_03': np.full(len(p.V), .30), 'upperarm_l': np.full(len(p.V), .15)}
    P.append(p)
    P.append(rigid('stud', 'bronze', lathe([(.0045, -.002), (.0045, .001), (.003, .002), (0, .002)], 8, T(.082, .016, 1.430 + lift + .001), 'bronze'), {'clavicle_l': .55, 'spine_03': .45}))
    return both(P)


def band_round(z, w, r, mat, t=.004, c=(0, .010), n=2.3, seg=36, name='band', W=None):
    """a closed band round the trunk"""
    L = Loft([(c[0], c[1], z - w / 2), (c[0], c[1], z + w / 2)], [r] * 2, n, x=(1, 0, 0), y=(0, -1, 0))
    p = Part(name, 'Cloth', mat, 'B', 1.)
    ring_band(p, L, 0, 1, 1 if w < .05 else 3, seg, t)
    p.done()
    if W:
        p.W = {b: np.full(len(p.V), x) for b, x in W.items()}
    else:
        B.skin_z(p, Z_BODY)
    return p


def outside(p, under, gap, rounds=4):
    """push a loose piece out until it clears what lies under it, and smooth what was pushed"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    T_ = []
    for q in under:
        q.done()
        ck.outward(q)
        f, c = ck.tris(q.F)
        T_.append(BVHTree.FromPolygons(q.V.tolist(), q.F[f[:, None], c].tolist()))
    p.done()
    E_ = np.concatenate([p.F[:, [i, (i + 1) % p.F.shape[1]]] for i in range(p.F.shape[1])])
    E_ = E_[E_[:, 0] != E_[:, 1]]
    move = np.zeros((len(p.V), 3))
    for k in range(rounds):
        V = p.V + move
        for i, v in enumerate(V):
            for t in T_:
                q, n, _, d = t.find_nearest(Vector(v), .06)
                if q is None:
                    continue
                h = (Vector(v) - q).dot(n)
                if h < gap and (h > 0 or d < .045):
                    move[i] += np.array(n) * (gap - h)
        if k < rounds - 1:                                                       # neighbours come along
            for _ in range(10):
                a, w = np.zeros_like(move), np.zeros(len(move))
                np.add.at(a, E_[:, 0], move[E_[:, 1]]), np.add.at(a, E_[:, 1], move[E_[:, 0]])
                np.add.at(w, E_[:, 0], 1), np.add.at(w, E_[:, 1], 1)
                m2 = a / np.maximum(w, 1)[:, None]
                big = np.linalg.norm(m2, axis=1) > np.linalg.norm(move, axis=1)
                move[big] = m2[big]
    print('  pushed out', p.name, 'most', round(np.linalg.norm(move, axis=1).max() * 1000, 1), 'mm')
    p.V = p.V + move
    return p


def follow(p, under, smooth=6, near=.03):
    """a loose piece moves as what lies under it moves: each point takes the weights of the nearest place below, the more the closer it lies"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    V, F, W, o = [], [], [], 0
    bones = sorted({b for q in under for b in q.done().W} | set(p.done().W))
    for q in under:
        f, c = ck.tris(q.F)
        V.append(q.V), F.append(q.F[f[:, None], c] + o), W.append(np.stack([np.broadcast_to(q.W.get(b, 0.), len(q.V)) for b in bones], 1))
        o += len(q.V)
    V, F, W = np.concatenate(V), np.concatenate(F), np.concatenate(W)
    T_ = BVHTree.FromPolygons(V.tolist(), F.tolist())
    own = np.stack([np.broadcast_to(p.W.get(b, 0.), len(p.V)) for b in bones], 1).astype(float)
    new = own.copy()
    for i, v in enumerate(p.V):
        q, n, k, d = T_.find_nearest(Vector(v))
        a, b, c = V[F[k]]
        A = np.stack([a - c, b - c], 1)
        u = np.clip(np.linalg.lstsq(A, np.array(q) - c, rcond=None)[0], 0, 1)
        w = u[0] * W[F[k][0]] + u[1] * W[F[k][1]] + max(1 - u.sum(), 0) * W[F[k][2]]
        h = float(sm(near * 3, near, np.array([d]))[0])
        new[i] = own[i] * (1 - h) + h * w / max(w.sum(), 1e-6)
    E_ = np.concatenate([p.F[:, [i, (i + 1) % p.F.shape[1]]] for i in range(p.F.shape[1])])
    E_ = E_[E_[:, 0] != E_[:, 1]]
    for _ in range(smooth):
        a, w = np.zeros_like(new), np.zeros(len(new))
        np.add.at(a, E_[:, 0], new[E_[:, 1]]), np.add.at(a, E_[:, 1], new[E_[:, 0]])
        np.add.at(w, E_[:, 0], 1), np.add.at(w, E_[:, 1], 1)
        new = .5 * new + .5 * a / np.maximum(w, 1)[:, None]
    low = np.sort(new, 1)[:, -4][:, None]                                           # four bones a point
    new = np.where(new >= low, new, 0)
    new /= new.sum(1)[:, None]
    p.W = {b: new[:, i] for i, b in enumerate(bones) if new[:, i].max() > 0}
    return p


# ---------------------------------------------------------------------------------------------- upper body
@garment
def LinenShirt():
    t = top_()
    return rg('Body', [t, CW.front_band('f', 'main', .026)] + buttons((.16, .32, .48, .64, .80), h=.0065, mat='horn')) + arms(1.12, cuff='main') + rg('Collar', CW.collar('main', .034, 1.03)) + rg('Tail', tail_(.850, .55))


@garment
def RolledShirt():
    t = top_()
    return rg('Body', [t, CW.front_band('f', 'second', .020)] + buttons((.20, .38, .56, .74), h=.0065, mat='horn') + pocket(.66, .345, .066, .072, 'main', False)) + arms(1.14, upto=.455, cuff='second') + rg('Collar', CW.collar('second', .026)) + rg('Tail', tail_(.865, .5))


@garment
def WrapBlouse():
    t = top_()
    P = [t]
    D = B.SURF['top']
    for i, s in enumerate((1, -1)):
        class E_(Surf):
            sgn = 1

            def P(self, u, v, s=s, i=i):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                t = (.52 + .48 * u) if i == 0 else u                                    # the one below ends where it goes under the other
                a, b = .10 + .89 * t, .25 + s * (-.190 + .305 * t ** .85) + (v - .5) * .050
                return D.P(a.ravel(), b.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), b.ravel()).reshape(*u.shape, 3) * (.004 + .0032 * i)
            N = Disp.N
        q = Part('lapel', 'Cloth', 'trim', 'B', 1.)
        panel(q, B.fix_out(E_(), (0, .02, 1.25)), 16, 3, t=.004)
        P.append(body_w(q))
    return rg('Body', P) + arms(1.30, upto=.607, cuff='trim') + rg('Collar', CW.collar('trim', .022)) + rg('Tail', tail_(.800, .75, deep=.013, flutes=8))


@garment
def HighNeck():
    t = top_(blouse=.002)
    c = CW.collar('main', .046, 1.0)
    f = CW.collar('second', .024, 1.09)
    f.V = f.V + [0, 0, .014]
    f.name = 'fold'
    return rg('Body', [t, rib(.035, .125)]) + arms(.97, cuff='second') + rg('Collar', [c, f])


@garment
def ServiceShirt():
    t = top_(blouse=.004)
    P = [t, CW.front_band('f', 'main', .032)] + buttons((.18, .32, .46, .60, .74, .87), h=.0068)
    for s in (1, -1):
        P += pocket(.655, .25 + s * .108, .068, .074, 'main', True)
    P += epaulettes('second')
    return rg('Body', P) + arms(1.03, cuff='second') + rg('Collar', CW.collar('second', .044, 1.05))


@garment
def WorkTop():
    t = top_(blouse=.003)
    D = B.SURF['top']

    class Yoke(Surf):
        """the padded shoulder piece"""
        sgn = D.sgn

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            d = np.abs((v - .25 + .5) % 1 - .5) / .5                                    # 0 in front .. 1 behind
            a = .72 - .10 * np.cos(d * pi * 2) * .5 - .03 * sm(.12, 0, d)
            a = a + (.99 - a) * u
            return D.P(a.ravel(), v.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), v.ravel()).reshape(*u.shape, 3) * (.0045 * sm(0, .10, u) + .0012)[..., None]
        N = Disp.N
    y = Part('yoke', 'Cloth', 'second', 'B', 1.1)
    Y = Yoke()
    us, vs = np.array([0, .04, .10, .25, .45, .65, .85, 1.]), np.linspace(0, 1, 41)
    y.grid(Y.P(*np.meshgrid(us, vs[:-1], indexing='ij')), us, vs, True)
    body_w(y)
    P = [t, y, CW.front_band('f', 'trim', .010, .05, .66), rib(.030, .125)]
    F = fr_on(D, .60, .355, .010)
    P.append(body_w(rigid('tab', 'frame', [box(.040, .026, .009, .003, F, 'frame'), box(.020, .006, .003, .001, F @ T(-.004, .004, .006), 'lamp'), box(.026, .004, .002, .0008, F @ T(0, -.006, .0055), 'steel')], 'spine_03'), .5))
    S = arms(1.02, cuff='second')
    pad = Part('pad', 'Cloth', 'second', 'B', 1.)
    SL = B.SURF['sleeve']
    pw = AG.Wrap(SL, (.17, .34), (.06, .44), .0085, .010)
    panel(pad, B.fix_out(pw, J['upperarm'] * .5 + J['lowerarm'] * .5), 6, 8, t=.005, hem=.001)
    q = (pad.done().V - J['upperarm']) @ B.ARM_DIR / np.linalg.norm(J['lowerarm'] - J['upperarm'])
    a = sm(.22, -.22, q)
    pad.W = dict(clavicle_l=a * .75, spine_03=a * .25, upperarm_l=1 - a)
    return rg('Body', P) + S + rg('Upperarm', both([pad])) + rg('Collar', CW.collar('second', .040, 1.03))


# ---------------------------------------------------------------------------------------------- lower body
UJ = .715                                                                          # where the lower leg can be changed: in the folds behind the knee


def seam_(p, uj):
    """points and normals of the whole leg where it is cut: both sides of the join shade alike"""
    i = np.unique(p.F[np.abs(p.U[..., 0] - uj) < 1e-6])
    return p.V[i].copy(), p.normals()[i].copy()


def trousers(ks, foot=1., mat='main', cuffmat=None, narrow=False, hipmat=None):
    """Legs to below the knee; from there on Cuff goes down to the shoe, or CuffAlt into the boot"""
    ks = list(ks)
    with tables(LEG_R=wider(B.LEG_R, ks[:7] + [1.])):
        p = B.leg(1)
        LEG = B.SURF['leg']
    dye([p], trouser=mat)
    us = np.unique(p.U[..., 0])
    uj = us[np.argmin(np.abs(us - UJ))]
    low = p.U[..., 0].min(1) > uj - 1e-6
    ring_ = seam_(p, uj)
    a, b = p, Part('legs_in', 'Cloth', mat, 'B', 1.)
    b.V, b.F, b.C, b.U, b.K, b.M, b.nv, b.nc, b.W = p.V.copy(), p.F[low], p.C[low], p.U[low], p.K[low], p.M[low], p.nv, p.nc, {k: w.copy() for k, w in p.W.items()}
    c = legs_out(LEG, uj, ks[5], foot, cuffmat or mat, narrow)
    a.seam = b.seam = c[0].seam = ring_
    cut(a, ~low)
    h = dye([B.hips()], trouser=hipmat or mat)
    return rg('Legs', both([a]) + h) + rg('CuffAlt', both([b])) + rg('Cuff', both(c))


def legs_out(LEG, uj, k, foot=1., mat='main', narrow=False):
    """the lower leg as it hangs over a shoe, going on from the ring uj of the leg"""
    k = min(k, 1.12) if not narrow else k
    if narrow:                                                                     # drawn in at the ankle
        C_ = [(.107, .000, .470), (.1100, .010, .370), (.1125, .017, .270), (.1135, .021, .190), (.114, .021, .155), (.1142, .018, .128), (.1142, .017, .104)]
        r0 = np.array((.0830, .0740, .0790, .0900)) * k
        R_ = [r0, r0, r0 * .96, r0 * .82, r0 * .69, np.array((.0545, .0515, .0625, .0600)), np.array((.0520, .0495, .0610, .0580))]
    else:
        C_ = [(.107, .000, .470), (.1100, .010, .370), (.1125, .017, .270), (.1135, .020, .200), (.1142, .020, .130), (.1142, .017, .072)]
        e = np.array((.0690, .0650, .0790, .0790)) * foot
        r0 = np.array((.0830, .0740, .0790, .0900)) * k
        R_ = [r0, r0 * .96, r0 * .7 + e * .3, r0 * .4 + e * .6, r0 * .12 + e * .88, e * 1.03]
    L = Loft(C_, [tuple(map(float, q)) for q in R_], 2.1, x=(1, 0, 0), y=(0, -1, 0))
    f = B.Fold(.40, .45)
    for q, (u, a, v0) in enumerate(((.22, .0035, .55), (.40, .0045, .6), (.56, .0050, .1), (.72, .0060, .45), (.88, .0045, .75))):
        f.add([(u - .03, v0), (u + .03, v0 + .16), (u - .02, v0 + .34), (u + .03, v0 + .5)], .011, a * (1 if not narrow else .8), 1 if q % 2 else -1)
    D = Disp(L, lambda u, v: f(u, v) * sm(1., .93, u))
    p = Part('hem', 'Cloth', mat, 'B', 1.)
    us, vs = refine(np.array([0, .05, .10, .16, .22, .28, .35, .42, .49, .56, .63, .70, .77, .84, .90, .955, 1.])), refine(np.linspace(0, 1, 23))
    U, V = np.meshgrid(us, vs[:-1], indexing='ij')
    g = D.P(U, V)
    top = LEG.P(np.full(len(vs) - 1, uj), vs[:-1])
    dn = (LEG.P(np.full(len(vs) - 1, uj + .002), vs[:-1]) - top) / .002                 # and which way the leg was going there
    run = top[None] + dn[None] * np.minimum(U, .16)[..., None] * .50
    w = sm(0, .24, U)[..., None]
    g = run * (1 - w) + g * w
    g[0] = top
    c = np.array([.1142, .018, 0])
    p.grid(np.concatenate([g, (g[-1:] - c) * [.94, .94, 1] + c + [0, 0, .003], (g[-3:-2] - c) * [.90, .90, 1] + c]), np.append(us, [1.01, 1.02]), vs, True)
    W1 = B.leg_w(p.done().V)
    k_ = sm(.150, .070, p.V[:, 2]) * .35
    p.W = {b: x * (1 - k_) for b, x in W1.items()}
    p.W['foot_l'] = k_
    return [p]


def thigh_box(z, w, h, d, mat, a=0., flapmat=None, k=1.):
    """a bellows pocket on the outside of the thigh"""
    S_ = B.SURF['leg']
    P = []

    class K_(Surf):
        sgn = 1

        def __init__(s, w, h, dy, d):
            s.q = (w, h, dy, d)

        def P(s, a_, b):
            a_, b = np.broadcast_arrays(np.asarray(a_, float), np.asarray(b, float))
            w, h, dy, d = s.q
            U, V = z - (dy + (.5 - a_) * h) / .75, a + (b - .5) * w / .50
            o = d * (1 - (2 * b - 1) ** 6) * sm(0, .12, a_) * sm(1., .9, a_) + .0030
            return S_.P(U.ravel(), V.ravel()).reshape(*a_.shape, 3) + S_.N(U.ravel(), V.ravel()).reshape(*a_.shape, 3) * o[..., None]
        N = Disp.N
    for n, q in (('pocket', K_(w, h, 0, d)), ('flap', K_(w * 1.07, h * .34, h * .37, d + .0035))):
        p = Part(n, 'Cloth', mat if n == 'pocket' else (flapmat or mat), 'B', 1.)
        panel(p, B.fix_out(q, (.09, 0, .70)), 6, 7, t=.0035, hem=.0008)
        p.W = B.leg_w(p.done().V)
        P.append(p)
    return P


@garment
def StraightTrousers():
    return trousers([1., 1., 1.01, 1.03, 1.04, 1.05, 1.02], 1.)


@garment
def WideTrousers():
    return trousers(WIDE[:7], 1., cuffmat='main', narrow=True)


@garment
def CargoTrousers():
    P = trousers([1., 1.01, 1.04, 1.07, 1.08, 1.08, 1.04], .96)
    return P + rg('Legs', both(thigh_box(.385, .105, .130, .014, 'main', -.01, 'main')))


@garment
def WorkTrousers():
    P = trousers([1., 1., 1.0, 1.01, 1.03, 1.02, .98], .92)
    S_ = B.SURF['leg']
    k = Part('knee_pad', 'Cloth', 'second', 'B', 1.1)
    panel(k, B.fix_out(AG.Wrap(S_, (.500, .720), (.055, .445), .0015, .013), (.1, 0, .5)), 9, 9, t=.006, hem=.0010)
    k.W = B.leg_w(k.done().V)
    b = []
    for u in (.270, .310):
        r = Part('strap', 'Cloth', 'trim', 'B', 1.)
        ring_band(r, S_, u - .011, u + .011, 2, 22, .0062)
        r.W = B.leg_w(r.done().V)
        b.append(r)
    return P + rg('Legs', both([k] + b + thigh_box(.400, .080, .100, .010, 'second', -.02)))


SKT = [((0, .008, 1.052), (.1300, .1300, .1000, .1000)), ((0, .008, 1.015), (.1410, .1410, .1050, .1095)), ((0, .010, .960), (.1585, .1585, .1095, .1270))]


def knees(p, front=.90):
    """in front, the cloth goes all the way with a knee that is lifted"""
    p.done()
    k = front * sm(-.02, -.07, p.V[:, 1]) * sm(.92, .72, p.V[:, 2])
    h = p.W['pelvis'] * k
    side = sm(-.085, .085, p.V[:, 0])
    p.W['pelvis'] = p.W['pelvis'] - h
    p.W['thigh_l'], p.W['thigh_r'] = p.W['thigh_l'] + h * side, p.W['thigh_r'] + h * (1 - side)
    return p


def skirt_(z1, flare, flutes, deep, mat='main'):
    """fits under a belt and over nothing"""
    old = CW.SK_TOP
    CW.SK_TOP = SKT
    try:
        return [knees(p) for p in CW.skirt(z1, flare, mat, flutes, deep)]
    finally:
        CW.SK_TOP = old


def slim(p, z0, z1, k):
    """draw a leg in towards its middle between two heights"""
    s = 1 if p.V[:, 0].mean() > 0 else -1
    c = np.array([s * .1065, .004, 0])
    f = 1 - (1 - k) * sm(z0, z1, p.V[:, 2])
    p.V = c + (p.V - c) * np.stack([f, f, 0 * f + 1], 1)
    return p


def edging(p, mat, share):
    """the lowest rows of a skirt in another dye"""
    u = p.U[..., 0].min(1)
    p.M = p.M.astype('<U16')
    p.M[u >= share] = mat
    return p


@garment
def LongSkirt():
    s = skirt_(.150, .80, 9, .020)[0].done()
    return rg('Skirt', [edging(s, 'trim', .87)])


@garment
def MidiSkirt():
    s = skirt_(.440, 1.15, 8, .022)[0].done()
    with tables(LEG_R=wider(B.LEG_R, [.9, .80, .74, .70, .68, .66, .66, .80])):
        t = B.leg(1)
    z = t.V[t.F][..., 2]
    cut(t, (z.min(1) > .44) & (z.max(1) < .90))
    dye([t], trouser='second')
    sh = dye([slim(CW.shins()[0].done(), .42, .50, .92)], skin='second')
    return rg('ShortSkirt', [edging(s, 'trim', .94)]) + rg('Hose', both([t] + sh))


# ---------------------------------------------------------------------------------------------- feet
def _boot():
    P = B.boot(1)
    return dye([q for q in P if q.name in ('boot', 'sole')], rubber='sole')


def laces(u0, u1, n, v=.25, w=.020, S_=None, lift=.0045):
    """crossed laces up the front of a shaft"""
    S_ = S_ or B.SURF['boot']
    g = []
    q = []
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        q.append((u, v + (w / .36) * (1 if i % 2 else -1)))
    for s in (1, -1):
        pts = []
        for u, vv in q:
            F = S_.frame(u, .25 + (vv - .25) * s, lift)
            pts.append(F[:3, 3])
        g.append(tube(pts, .0019, 5, 'cord', n=n * 3))
    p = Part('laces', 'Gear', 'cord', 'B', 1.)
    for x in g:
        p.geo(x)
    return B.weights_foot(p)


def low(kind, mat='main'):
    """a shoe from her boot's last: cut below or above the ankle"""
    boot, sole = _boot()
    z1 = dict(shoe=.092, ankle=.175, mid=.235)[kind]
    first = boot.K <= boot.K.min() + 1
    cut(boot, ~(first & (boot.V[boot.F][..., 2].mean(1) > z1)) if kind != 'shoe' else ~first)
    dye([boot], leather=mat)
    P = [boot, sole]
    if kind == 'mid':
        L = B.SURF['boot']
        t = Part('collar', 'Cloth', 'second', 'B', 1.)
        ring_band(t, L, .27, .42, 2, 20, .0052)
    else:
        L = Loft([(.114, .020, .075), (.114, .022, z1 + .012)], [(.0455, .0430, .058, .052), (.0410, .0385, .050, .046)], 2.15, x=(1, 0, 0), y=(0, -1, 0))
        t = Part('collar', 'Cloth', 'second', 'B', 1.)
        ring_band(t, L, .62 if kind == 'shoe' else .86, 1.0, 2, 18, .0045)
    P.append(B.weights_foot(t))
    return P


def strap_foot(u0, u1, mat, t=.0040, v=(-.02, .52), name='strap'):
    s = Part(name, 'Cloth', mat, 'B', 1.)
    ring_band(s, B.SURF['foot'], u0, u1, 1, 12, t, v0=v[0], v1=v[1])
    return B.weights_foot(s)


@garment
def LowShoes():
    P = low('shoe')
    return rg('Shoe', both(P + [strap_foot(.485, .530, 'second', .0045)]))


@garment
def AnkleBoots():
    P = low('ankle')
    return rg('Shoe', both(P + [laces(.62, .86, 5, w=.014, lift=.0068)]))


@garment
def FieldBoots():
    P = dye(_boot(), leather='main')
    L = B.SURF['boot']
    r = Part('cuff', 'Cloth', 'second', 'B', 1.)
    ring_band(r, L, .0, .27, 3, 22, .0050)
    s = Part('strap', 'Cloth', 'strap', 'B', 1.)
    ring_band(s, L, .115, .155, 1, 22, .0082)
    s2 = Part('strap2', 'Cloth', 'strap', 'B', 1.)
    ring_band(s2, L, .215, .255, 1, 22, .0082)
    g = []
    for u in (.135, .235):
        F = L.frame(u, .02, .0098)
        F = fr(F[:3, 3], F[:3, 2], np.cross(v3(0, 0, 1), F[:3, 2]))
        g.append(AG.buckle(F, .018, .020, .0030))
    return rg('Shoe', both(P + [B.weights_foot(q) for q in (r, s, s2)] + [B.weights_foot(rigid('buckle', 'bronze', g, 'calf_l')), laces(.32, .84, 8, w=.018, lift=.0068)]))


@garment
def Sandals():
    _, sole = _boot()
    F_ = B.SURF['foot']
    z = sole.V[:, 2]
    P = [sole, strap_foot(.700, .770, 'main', .0035, (-.06, .56)), strap_foot(.500, .560, 'main', .0038, (-.06, .56))]
    a = Loft([(.114, .024, .098), (.114, .024, .122)], [(.0385, .0360, .0455, .0430)] * 2, 2.1, x=(1, 0, 0), y=(0, -1, 0))
    r = Part('ankle', 'Cloth', 'main', 'B', 1.)
    ring_band(r, a, 0, 1, 1, 18, .0035)
    c = Part('instep', 'Cloth', 'second', 'B', 1.)
    pts = [F_.frame(u, .25, .0050)[:3, 3] for u in (.76, .70, .62, .54, .47)] + [v3(.114, -.020, .112)]
    surface(c, Loft(pts, [(.0062, .0020)] * 6, 2.6, x=(1, 0, 0)), 8, 8)
    return rg('Shoe', both(P + [B.weights_foot(r), B.weights_foot(c)]))


@garment
def WorkBoots():
    P = low('mid')
    b_ = P[0]
    u, foot = b_.U[..., 0].mean(1), b_.K > b_.K.min() + 1
    b_.M = b_.M.astype('<U16')
    b_.M[foot & ((u > .76) | (u < .26))] = 'second'                                    # shells at toe and heel
    L = B.SURF['boot']
    st = Part('strap', 'Cloth', 'trim', 'B', 1.)
    ring_band(st, L, .56, .66, 1, 20, .0050)
    F = L.frame(.61, .02, .0070)
    F = fr(F[:3, 3], F[:3, 2], np.cross(v3(0, 0, 1), F[:3, 2]))
    b = rigid('clasp', 'frame', [box(.026, .026, .008, .002, F, 'frame'), box(.012, .005, .003, .001, F @ T(0, 0, .005), 'lamp')], 'calf_l')
    return rg('Shoe', both(P + [B.weights_foot(q) for q in (st, b)]))


# ---------------------------------------------------------------------------------------------- hands
def _glove(k=1.):
    P = [p for p in B.glove(1) if p.name != 'gauntlet']
    return P


@garment
def WorkGloves():
    P = dye(_glove(), glove='main', strap='main')
    a, d = J['hand'], unit(J['hand'] - J['lowerarm'])
    L = Loft([a + d * .002, a - d * .020, a - d * .045, a - d * .072], [(.0325, .0305, .0265, .0255), (.0335, .0315, .0285, .0275), (.0395, .0380, .0370, .0360), (.0425, .0410, .0405, .0395)], 2.15, x=ACR, y=-PALM)
    c = Part('cuff', 'Cloth', 'second', 'B', 1.2)
    ring_band(c, L, 0, 1, 5, 18, .0030)
    s = Part('strap', 'Cloth', 'trim', 'B', 1.2)
    ring_band(s, L, .16, .36, 1, 18, .0058)
    for q in (c, s):
        k = sm(-.030, .004, (q.done().V - J['hand']) @ HX)
        q.W = dict(lowerarm_l=1 - k, hand_l=k)
    pads = []
    for n in ('index', 'middle', 'ring', 'pinky'):                                       # guards over the knuckles
        x, a_, p_ = RG.FINGERS[n][0]
        F = fr(hp(x - .004, a_, p_ - .0125), -PALM, HX)
        pads.append(box(.022, .0135, .006, .0022, F, 'second'))
    return rg('Glove', both(P + [c, s, rigid('guard', 'second', pads, 'hand_l')]))


@garment
def HandWraps():
    G = _glove()
    p = [q for q in G if q.name == 'palm'][0]
    cut(p, (p.U[..., 0].max(1) < .81) & (p.U[..., 0].min(1) >= 0))
    n = p.normals()
    p.V = p.V + n * .0008
    dye([p], glove='main')
    a, d = J['hand'], unit(J['hand'] - J['lowerarm'])
    L = Loft([a + d * .012, a - d * .020, a - d * .060, a - d * .110], [(.0325, .0305, .0250, .0245), (.0330, .0310, .0280, .0270), (.0405, .0390, .0385, .0375), (.0510, .0490, .0485, .0475)], 2.15, x=ACR, y=-PALM)
    c = Part('wrap', 'Cloth', 'main', 'B', 1.2)
    D = Disp(L, lambda u, v: .0022 * np.abs(((u * 5.0 + v) % 1) - .5) * 2 + .0008)                       # wound round and round
    ring_band(c, D, 0, 1, 14, 18, .0026)
    e = Part('tie', 'Cloth', 'trim', 'B', 1.2)
    ring_band(e, L, .86, .98, 1, 18, .0052)
    for q in (c, e):
        k = sm(-.030, .004, (q.done().V - J['hand']) @ HX)
        q.W = dict(lowerarm_l=1 - k, hand_l=k)
    return rg('Glove', both([p, c, e]))


# ---------------------------------------------------------------------------------------------- outerwear
@garment
def DesertPoncho():
    q, r = [p for p in CW.TOPS['poncho']('f') if p.name in ('cape', 'cape_neck')]
    q.V = np.array([0, .018, 0]) + (q.done().V - [0, .018, 0]) * [1.02, 1.03, 1]
    top_(over=.004)
    with tables(SL_R=wider(B.SL_R, [1.04, 1.08] + [1.30] * 5 + [1.1, 1.])):
        outside(q, [top_(over=.004)] + both([CW.sew(B.sleeve(1))]), .009)
        under = [top_()] + both([CW.sew(B.sleeve(1))])
    follow(q, under, 2, .07)                                                                   # the sides ride on the arms
    q.M = q.M.astype('<U16')
    q.M[q.U[..., 0].min(1) >= .79] = 'second'
    return rg('Cape', [q]) + rg('Collar', dye([r], trim='trim'))


def heels(p, most=.62):
    """the hem behind goes with the heel under it: when she kneels the foot lifts it instead of coming through"""
    x, y, z = p.V.T
    k = sm(.62, .46, z) * sm(-.02, .05, y) * most
    for q in p.W:
        p.W[q] = p.W[q] * (1 - k)
    s = sm(-.06, .06, x)
    for S, m in (('l', s), ('r', 1 - s)):
        p.W['calf_' + S] = p.W.get('calf_' + S, 0. * z) + k * m
    return p


def coat_tail(z1, flare, mat='main', deep=.010, flutes=6, k=1.03, swing=.45):
    """the skirts of a coat; behind, the chains that swing her own coat tails move them"""
    p = CW.peplum(z1, flare, mat, deep, flutes)[0]
    p.V = np.array([0, .010, 0]) + (p.V - [0, .010, 0]) * [k, k, 1]
    knees(p)
    x, y, z = p.V.T
    b = sm(.02, .10, y) * sm(.88, .68, z) * swing
    for q in p.W:
        p.W[q] = p.W[q] * (1 - b)
    s = sm(-.05, .05, x)
    for S, m in (('l', s), ('r', 1 - s)):
        c2, c3 = sm(.78, .64, z), sm(.62, .48, z)
        for n, w in (('01', 1 - c2), ('02', c2 * (1 - c3)), ('03', c2 * c3)):
            p.W[f'tail_{S}_{n}'] = b * m * w
    return heels(p) if z1 < .6 else p


def seat(p, gap=.017, low=.026):
    """the back of a coat over the seat moves as the trousers under it do, and lies clear of the widest there are: else they come through when she squats"""
    with tables(LEG_R=wider(B.LEG_R, WIDE)):
        under = [B.hips()] + both([B.leg(1)])
    outside(p, under, gap)
    near = p.V.copy()
    outside(p, under, low)                                                           # more of it further down, where the belt no longer holds it
    p.V = near + (p.V - near) * sm(.985, .91, near[:, 2])[:, None]
    was = {b: w.copy() for b, w in p.W.items()}
    follow(p, under, 2, .08)
    x, y, z = p.V.T
    k = sm(.745, .82, z) * sm(-.02, .04, y)
    p.W = {b: was.get(b, 0. * z) * (1 - k) + p.W.get(b, 0. * z) * k for b in set(was) | set(p.W)}
    return p


@garment
def DusterCoat():
    t = top_(over=.007, blouse=.004)
    D = B.SURF['top']
    P = [t, CW.front_band('f', 'main', .044, .03, .93)] + buttons((.16, .32, .48, .64), .272, h=.0085, r=.0070) + buttons((.16, .32, .48, .64), .228, h=.0085, r=.0070)
    s = coat_tail(.40, .95, deep=.012, flutes=6)
    # the short cape on the shoulders
    m = dye([B.mantle()], ivory='main')[0]
    m.V = m.V + m.normals() * .003
    with tables(SL_R=wider(B.SL_R, [1., 1.02] + [1.12] * 5 + [1., 1.])):
        outside(m, both([CW.sew(B.sleeve(1))]), .006)
    m.name = 'shoulder'
    b = band_round(1.040, .044, (.1545, .1545, .1265, .1285), 'second', .0050, seg=40, name='belt')
    F = fr(v3(0, .010 - .1335, 1.040), v3(0, -1, 0), v3(1, 0, 0))
    bk = rigid('buckle', 'bronze', AG.buckle(F, .050, .054, .0055), 'spine_01')
    with tables(LEG_R=wider(B.LEG_R, [.80, .80, .80, .82, .85, .92, 1., 1.])):
        t2 = B.leg(1)
    us = np.unique(t2.U[..., 0])
    cut(t2, (t2.U[..., 0].max(1) < UJ + .08) & (t2.U[..., 0].min(1) > .29))                  # its top would come through the front when she squats
    dye([t2], trouser='lining')                                                      # dark legs in place of the trousers' own, which would come through
    return rg('Coat', P + [m, b, bk]) + arms(1.10, cuff='second', whole=True) + rg('Collar', CW.collar('second', .056, 1.08)) + rg('Skirts', [s] + both([t2]))


@garment
def LeatherJacket():
    t = top_(over=.006, blouse=.010)
    D = B.SURF['top']
    z = CW.front_band('f', 'steel', .009, .06, .95)
    P = [t, z, band_round(1.014, .052, (.1490, .1490, .1200, .1225), 'second', .0050, n=2.25, seg=48, name='rib')]
    for s in (1, -1):                                                                                # wide lapels folded open over the zip
        class E_(Surf):
            sgn = 1

            def P(self, u, v, s=s):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                w = .070 * np.interp(u, [0, .55, .80, 1.], [.12, .95, 1., .60])
                a, b = .52 + .455 * u, .25 + s * (.012 + v * w)
                o = .0050 + .0050 * np.sin(np.clip(v, 0, 1) * pi * .5)
                return D.P(a.ravel(), b.ravel()).reshape(*u.shape, 3) + D.N(a.ravel(), b.ravel()).reshape(*u.shape, 3) * o[..., None]
            N = Disp.N
        q = Part('lapel', 'Cloth', 'main', 'B', 1.)
        panel(q, B.fix_out(E_(), (0, .02, 1.25)), 10, 5, t=.005, hem=.0008)
        P.append(body_w(q))
        F = fr_on(D, .30, .25 + s * .115, .004)
        P.append(body_w(rigid('zip', 'steel', [box(.050, .005, .004, .001, F @ RX('Z', s * 24), 'steel'), box(.004, .014, .003, .001, F @ RX('Z', s * 24) @ T(s * .024, -.008, .002), 'steel')], 'spine_02'), .5))
    P += epaulettes('main', .016)
    return rg('Coat', P) + arms(1.12, cuff='second', whole=True) + rg('Collar', CW.collar('second', .040, 1.12))


@garment
def FieldCoat():
    t = top_(over=.006, blouse=.004)
    P = [t, CW.front_band('f', 'main', .040, .03, .95)] + buttons((.18, .34, .50, .66, .82), .25, h=.0080, r=.0062)
    for s in (1, -1):
        P += pocket(.63, .25 + s * .112, .074, .082, 'main', True, .013)
    P += epaulettes('second', .017)
    s = coat_tail(.745, .62, deep=.007, flutes=6, k=1.035, swing=.0)
    seat(s)
    b = band_round(1.040, .050, (.1535, .1535, .1255, .1275), 'strap', .0055, seg=40, name='belt')
    F = fr(v3(0, .010 - .1330, 1.040), v3(0, -1, 0), v3(1, 0, 0))
    bk = rigid('buckle', 'bronze', [box(.056, .052, .006, .003, F, 'bronze'), box(.040, .036, .004, .002, F @ T(0, 0, .004), 'steel')], 'spine_01')
    low_ = []
    for sg in (1, -1):                                                                              # the big lower pockets
        n = unit(v3(sg * .55, -.84, .06))
        M = fr(v3(sg * .118, -.128, .905), n, v3(sg * .84, .55, 0) * sg)
        q = rigid('pocket', 'main', [box(.096, .108, .018, .006, M, 'main'), box(.102, .038, .022, .006, M @ T(0, .040, .002), 'main')], 'pelvis')
        S = 'l' if sg > 0 else 'r'
        q.W = {'pelvis': np.full(len(q.V), .72), 'thigh_' + S: np.full(len(q.V), .28)}
        low_.append(q)
    return rg('Coat', P + [b, bk]) + arms(1.08, cuff='second', whole=True) + rg('Collar', CW.collar('second', .050, 1.08)) + rg('Skirts', [s] + low_)


@garment
def WorkVest():
    """open in front, sleeveless, thick enough to go over anything"""
    def hh(u, v):
        return .0135 + .0165 * np.exp(-((u - .115) / .095) ** 2)
    D = Disp(B.TORSO, lambda u, v: hh(u, v) * sm(1.03, .90, u) + .002)

    class V(Surf):
        sgn = 1

        def __init__(s, a0, a1, b0, b1, off=0.):
            s.q = (a0, a1, b0, b1, off)

        def P(s, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a0, a1, b0, b1, off = s.q
            v_ = b0 + (b1 - b0) * v
            w = .290 + v_ * .920                                                           # open in front
            e = np.minimum(np.abs(((w + .5) % 1) - .5), np.abs(((w - .5 + .5) % 1) - .5))    # the arm holes at both sides
            top = .955 - .36 * np.exp(-(e / .090) ** 4) - .10 * sm(.05, 0, np.minimum(v_, 1 - v_))
            a = -.06 + (top + .06) * (a0 + (a1 - a0) * u)
            lo = np.maximum(a, 0)
            return D.P(lo.ravel(), w.ravel()).reshape(*u.shape, 3) + D.N(lo.ravel(), w.ravel()).reshape(*u.shape, 3) * off + np.stack([0 * a, 0 * a, np.minimum(a, 0) * .46], -1)
        N = Disp.N
    P = []
    q = Part('vest', 'Cloth', 'main', 'B', 1.1)
    panel(q, B.fix_out(V(0, 1, 0, 1), (0, .02, 1.2)), 16, 44, t=.008, hem=.0016)
    P.append(q)
    for a0, a1 in ((.20, .275), (.42, .495)):                                                  # two bands that shine in a lamp
        b = Part('stripe', 'Cloth', 'trim', 'B', 1.)
        panel(b, B.fix_out(V(a0, a1, .004, .996, .0050), (0, .02, 1.2)), 1, 44, t=.0022)
        P.append(b)
    for q in P:
        body_w(q.done(), .8)
    for s in (1, -1):
        P += pocket(.30, .25 + s * .145, .085, .080, 'second', True, .016, D, lift=.004)
    P += pocket(.66, .25 + .118, .058, .064, 'second', False, .010, D, lift=.004)
    F = fr_on(D, .655, .25 - .115, .013)
    P.append(body_w(rigid('unit', 'frame', [box(.044, .060, .016, .004, F, 'frame'), box(.030, .020, .004, .001, F @ T(0, .012, .009), 'lamp'), cyl(.0045, 0, .034, .001, 8, F @ T(.014, .028, 0) @ RX('X', -90), 'steel')], 'spine_03'), .5))
    return rg('Coat', P)


# ---------------------------------------------------------------------------------------------- the head
HC = H.fit(v3(0, .003, 1.606))                                                  # middle of the skull, at its final size


def dome(rx, ryf, ryb, rz, c=None, n=2.0):
    """radius of an egg round the middle of the skull in the direction given"""
    c = HC if c is None else c

    def r(d):
        ry = np.where(d[:, 1] < 0, ryf, ryb)
        return 1 / ((np.abs(d[:, 0]) / rx) ** n + (np.abs(d[:, 1]) / ry) ** n + (np.abs(d[:, 2]) / rz) ** n) ** (1 / n)
    return r


def press(V, inside, plane, give=.030):
    """hair under a hat: nothing stands out of it. plane(x, y) height of the rim; below it the hair comes out again little by little"""
    d = V - HC
    r = np.linalg.norm(d, axis=1)
    u = d / r[:, None]
    lim = inside(u) - .006
    below = plane(V[:, 0], V[:, 1]) - V[:, 2]
    loose = sm(0, give, below)
    k = np.where(r > lim, lim - .004 * np.exp(-(r - lim) / .02) + 0 * r, r)                    # whatever was outside lies in a thin layer under the cloth
    k = np.where(r > lim, lim - .010 * (1 - np.exp(-(r - lim) / .03)), r)
    return HC + u * (k * (1 - loose) + r * loose)[:, None]


def hat_shell(p, r, zrim, us, seg=32, mat='main', inner=.003, y=0., tilt=0.):
    """a cap over the skull down to a rim: rings from the crown to the rim. zrim(angle) is the height of the rim"""
    vs = np.linspace(0, 1, n_(seg) + 1)
    rows = []
    th = vs[:-1] * TAU
    for u in us:
        # polar angle at which the ray reaches the rim is found by halving
        lo, hi = np.zeros(len(th)), np.full(len(th), pi * .80)
        for _ in range(26):
            m = (lo + hi) / 2
            d = np.stack([np.sin(m) * np.cos(th), -np.sin(m) * np.sin(th), np.cos(m)], 1)
            z = HC[2] + r(d) * d[:, 2]
            up = z > zrim(th)
            lo, hi = np.where(up, m, lo), np.where(up, hi, m)
        a = lo * u
        d = np.stack([np.sin(a) * np.cos(th), -np.sin(a) * np.sin(th), np.cos(a)], 1)
        rows.append(HC + d * r(d)[:, None])
    g = np.stack(rows)
    e = g[-1:]
    c = np.array([HC[0], HC[1], 0])
    turn_ = (e - c) * [.965, .965, 1] + c + [0, 0, .001]
    up = (g[-3:-2] - c) * [.955, .955, 1] + c
    p.grid(np.concatenate([g, turn_, up]), np.append(us, [1.01, 1.02]), vs, True, mat, flip=False)
    return g


def head_w(p):
    n = len(p.done().V)
    p.W = {'head': np.ones(n)}
    return p


@garment
def WideHat():
    """straw or felt, with a brim wide enough for noon"""
    r = dome(.1330, .1500, .1480, .1420, n=2.3)
    z0 = HC[2] + .030
    rim = lambda th: z0 + .010 * np.cos(2 * th) * 0 + .012 * np.sin(th)                      # a little higher over the brow
    p = Part('crown', 'Cloth', 'main', 'B', 1.)
    g = hat_shell(p, r, rim, np.array([.001, .16, .32, .46, .58, .68, .77, .85, .92, 1.]), 36)
    # a crease along the crown
    p.done()
    V = p.V
    k = np.exp(-(V[:, 0] / .030) ** 2) * sm(HC[2] + .070, HC[2] + .135, V[:, 2]) * np.exp(-((V[:, 1] + .01) / .09) ** 2)
    p.V = V - np.array([0, 0, 1]) * (.016 * k)[:, None]
    e = g[-1]
    out = unit((e - HC) * [1, 1, 0])
    th = np.linspace(0, TAU, len(e) + 1)[:-1]

    class Brim(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = v * TAU
            b = np.interp(v.ravel() % 1, np.append(th, TAU) / TAU, np.arange(len(e) + 1))
            i = b.astype(int) % len(e)
            f = (b - np.floor(b))[:, None]
            q = (e[i] * (1 - f) + e[(i + 1) % len(e)] * f).reshape(*u.shape, 3)
            o = (out[i] * (1 - f) + out[(i + 1) % len(e)] * f).reshape(*u.shape, 3)
            w = .128 + .012 * np.sin(a) + .004 * np.sin(5 * a)
            side = np.cos(a) ** 2
            z = (.022 * side - .014 * (1 - side)) * u ** 1.6 + .0035 * np.sin(3 * a + 1) * u ** 2
            return q + o * ((u * w - .003)[..., None]) + np.stack([0 * z, 0 * z, z], -1)
        N = Disp.N
    b = Part('brim', 'Cloth', 'main', 'B', 1.)
    us, vs = np.array([0, .10, .25, .42, .60, .78, .92, 1.]), np.linspace(0, 1, 41)
    S_ = Brim()
    G_ = S_.P(*np.meshgrid(refine(us), refine(vs)[:-1], indexing='ij'))
    lo = G_[::-1] - [0, 0, .0035]
    b.grid(np.concatenate([G_, lo]), np.concatenate([refine(us) * .5, 1 - refine(us)[::-1] * .5]), refine(vs), True)
    t = Part('band', 'Cloth', 'trim', 'B', 1.)
    hat = lambda s_: np.stack([g[-1] * (1 - s_) + g[-2] * s_ for s_ in [s_]])[0]
    rows = [g[-1], g[-1] + out * .0035 + [0, 0, .001], g[-1] * .25 + g[-2] * .75 + out * .0035, (g[-2] * .6 + g[-3] * .4) + out * .0030, (g[-2] * .6 + g[-3] * .4) - out * .002]
    t.grid(np.stack(rows), np.array([0, .1, .5, .9, 1.]), np.linspace(0, 1, len(e) + 1), True)
    P = [head_w(q) for q in (p, b, t)]
    for q in P:
        q.hair = (dome(.1330, .1500, .1480, .1170, n=2.3), lambda x, y: z0 - .012 * y / np.hypot(x, y + 1e-9) * 1. + 0 * x, .016)      # lower at the crown, for the crease
    return rg('Hat', P)


@garment
def HeadWrap():
    """a long cloth wound round the head, the end hanging behind"""
    r = dome(.1270, .1400, .1450, .1330, n=2.0)
    z0 = HC[2] + .000
    rim = lambda th: z0 + .046 * sm(-.2, 1., np.sin(th)) - .030 * sm(-.2, 1., -np.sin(th))      # over the brow in front, low on the neck behind
    p = Part('cap', 'Cloth', 'main', 'B', 1.)
    hat_shell(p, r, rim, np.array([.001, .2, .4, .58, .74, .88, 1.]), 32)
    P = [p]
    a = np.linspace(0, TAU, 15)
    for i, (dz, tilt, rad, w, sd) in enumerate(((.034, .30, 1.00, (.017, .024), 1.), (.052, -.24, 1.015, (.017, .023), 3.), (.074, .20, .965, (.016, .022), 5.))):
        c, s = np.cos(a), np.sin(a)
        z = HC[2] + dz - .006 + .030 * s * 1. + tilt * .06 * c - .010
        q = np.stack([.12 * c, -.13 * s, z - HC[2]], 1)
        for _ in range(30):                                                       # where the cap is at this height
            k = r(unit(q)) / np.linalg.norm(q, axis=1)
            q[:, :2] *= (1 + (k - 1) * .5)[:, None]
        q = HC + q * [rad * .985, rad * .985, 1]
        q[-1] = q[0]
        S_ = B.Roll(q, [w] * 15, sd, fold=.26)
        t = Part('wind_%d' % i, 'Cloth', 'main' if i != 1 else 'second', 'B', 1.1)
        surface(t, S_, 40, 10)
        P.append(t)
    y = HC[1] + .135
    q = [(.030, y - .010, HC[2] + .010), (.036, y + .022, HC[2] - .030), (.040, y + .030, HC[2] - .100), (.044, y + .036, HC[2] - .190), (.046, y + .044, HC[2] - .270)]
    e = Part('end', 'Cloth', 'main', 'B', 1.)
    panel(e, B.fix_out(B.Strip(q, [.020, .030, .038, .044, .048], (1, .10, 0), 2., .008), (0, 0, 1.5)), 14, 8, t=.004, hem=.001)
    P = [head_w(k) for k in P]
    B.skin_u(e, [(0, 'head')]) if False else skin_u(e, [(0, 'head'), (.10, 'head'), (.45, 'hair_bc1'), (.95, 'hair_bc2'), (1, 'hair_bc2')])
    P.append(e)
    e.M = e.M.astype('<U16')
    e.M[(e.U[..., 0].min(1) > .80)] = 'trim'
    for k in P:
        k.hair = (r, lambda x, y: z0 - .046 * np.clip(y / np.hypot(x, y + 1e-9), -1, 0) - .030 * np.clip(y / np.hypot(x, y + 1e-9), 0, 1), .030)
    return rg('Hat', P)


@garment
def FieldCap():
    """a soft peaked cap, military in cut"""
    r = dome(.1290, .1440, .1430, .1250, n=2.7)
    z0 = HC[2] + .034
    rim = lambda th: z0 + .012 * np.sin(th)
    p = Part('cap', 'Cloth', 'main', 'B', 1.)
    g = hat_shell(p, r, rim, np.array([.001, .18, .36, .52, .64, .74, .82, .90, 1.]), 36)
    e = g[-1]
    out = unit((e - HC) * [1, 1, 0])
    t = Part('band', 'Cloth', 'second', 'B', 1.)
    m = g[-3]
    rows = [e - out * .002, e + out * .0040, e * .35 + m * .65 + out * .0040, m + out * .0005]
    t.grid(np.stack(rows), np.array([0, .1, .9, 1.]), np.linspace(0, 1, len(e) + 1), True)

    class Peak(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = pi * (.5 + (v - .5) * .74)
            d = np.stack([np.cos(a), -np.sin(a), 0 * a], -1)
            f = np.interp(a.ravel(), np.linspace(0, TAU, len(e) + 1), np.arange(len(e) + 1))
            i = f.astype(int) % len(e)
            fr_ = (f - np.floor(f))[:, None]
            q = (e[i] * (1 - fr_) + e[(i + 1) % len(e)] * fr_).reshape(*u.shape, 3)
            w = .066 * np.sqrt(np.clip(1 - ((v - .5) * 2) ** 2 * .96, 0, 1))
            z = -.022 * u ** 1.3 * (1 - .5 * ((v - .5) * 2) ** 2) - .003
            return q + d * (u * w)[..., None] + np.stack([0 * z, 0 * z, z], -1)
        N = Disp.N
    k = Part('peak', 'Cloth', 'second', 'B', 1.)
    panel(k, B.fix_out(Peak(), HC - v3(0, 0, .05)), 6, 18, t=.004, hem=.0006)
    F = fr(e[len(e) // 4] * .5 + m[len(e) // 4] * .5 + v3(0, -.0055, 0), v3(0, -1, .25), v3(1, 0, 0))
    b = rigid('badge', 'bronze', lathe([(.0120, -.002), (.0120, .0015), (.0095, .0030), (.0045, .0026, 'trim'), (0, .0038)], 14, F, 'bronze'), 'head')
    P = [head_w(q) for q in (p, t, k)] + [b]
    for q in P:
        q.hair = (r, lambda x, y: z0 - .012 * y / np.hypot(x, y + 1e-9), .016)
    return rg('Hat', P)


@garment
def Headset():
    """a workshop headset: a band over the head, two cups, a thin arm with a microphone and a glass that swings down over nothing yet"""
    r = dome(.1180, .1330, .1400, .1300)
    P = []
    a = np.radians(np.linspace(-8, 188, 19))
    pts = np.stack([.1235 * np.cos(a), np.full(19, HC[1] + .006), HC[2] - .012 + .1335 * np.sin(a)], 1)
    p = Part('band', 'Gear', 'second', 'B', 1.)
    surface(p, Loft(pts, [(.0135, .0045)] * 19, 3., x=(0, 1, 0)), 28, 10)
    q = Part('cushion', 'Gear', 'main', 'B', 1.)
    surface(q, Loft(pts[4:15] * 1., [(.0165, .0080)] * 11, 2.6, x=(0, 1, 0)), 16, 10, cap0=.004, cap1=.004)
    P += [p, q]
    ear = HC[2] - .030
    for s in (1, -1):
        M = fr(v3(s * .1120, HC[1] + .006, ear), v3(s, 0, .06), v3(0, 1, 0))
        P.append(rigid('cup', 'frame', [lathe([(.0300, -.010, 'rubber'), (.0370, -.006, 'rubber'), (.0370, .004, 'rubber'), (.0340, .006), (.0340, .016), (.0280, .022, 'main'), (.0150, .024, 'main'), (0, .024, 'main')], 20, M, 'frame'),
                                        ring(.0290, .0318, .0165, .0205, .0008, 20, M, 'trim'), box(.014, .038, .010, .003, M @ T(0, .030, .010), 'frame')], 'head'))
    m = tube([(-.1300, HC[1] - .010, ear - .012), (-.1280, HC[1] - .060, ear - .040), (-.1020, HC[1] - .108, ear - .064), (-.0720, HC[1] - .135, ear - .072)], .0028, 6, 'steel', n=10)
    P.append(rigid('arm', 'steel', [m, cyl(.0070, -.012, .012, .003, 10, fr(v3(-.0650, HC[1] - .139, ear - .073), v3(1, -.35, -.06)), 'rubber')], 'head'))
    P = [head_w(k) for k in P]
    for k in P:
        k.hair = (dome(.1210, .30, .30, .1310, n=2.), None, .030)
    return rg('Hat', P)


# ---------------------------------------------------------------------------------------------- the face
@garment
def RoundGlasses():
    P = CW.spectacles()
    g = Part('lens', 'Gear', 'glass', 'B', 1.)
    return rg('Glasses', dye(P, metal='second'))


@garment
def WorkVisor():
    """one tinted glass across both eyes, for welding light and noon. The glass is a slot of its own (M_DH_Glass): her eyes are seen through it"""
    th = np.radians(np.linspace(-74, 74, 25))
    z = H.EZ
    P = []

    class G_(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            t = np.radians(-74 + 148 * v)
            h = .0215 - .0060 * np.abs(np.sin(t)) ** 2 - .0050 * np.exp(-(t / .16) ** 2) * (u > .5)
            zz = z + .0010 + (0.5 - u) * 2 * h
            return np.stack([.0930 * np.sin(t), .0060 - .1150 * np.cos(t) - .0015 * np.sin(u * pi), zz], -1)          # clear of the lashes
        N = Disp.N
    g = Part('visor', 'Gear', 'glass', 'B', 1.)
    E_ = B.fix_out(G_(), (0, 0, z))
    panel(g, E_, 4, 26, t=.0016)
    f = Part('rim', 'Gear', 'main', 'B', 1.)
    pts = np.stack([.0934 * np.sin(th), .0060 - .1156 * np.cos(th), z + .0225 - .0060 * np.abs(np.sin(th)) ** 2], 1)
    surface(f, Loft(pts, [(.0032, .0042)] * 25, 3., x=(0, 0, 1)), 24, 8, cap0=.001, cap1=.001)
    e = Part('edge', 'Gear', 'main', 'B', 1.)                          # a thin frame along the foot of the glass: it draws the visor where the glass itself is clear
    surface(e, Loft(E_.P(np.full(41, 1.), np.linspace(.01, .99, 41)), [(.0016, .0022)] * 41, 3., x=(0, 0, 1)), 40, 6, cap0=.0005, cap1=.0005)
    P += [g, f, e]
    for s in (1, -1):
        q = Part('temple', 'Gear', 'main', 'B', 1.)
        surface(q, Loft([(s * .0895, -.0240, z + .004), (s * .0910, .000, z + .004), (s * .0880, .030, z + .001)], [(.0100, .0026), (.0070, .0024), (.0040, .0020)], 3., x=(0, 0, 1)), 6, 8, cap0=-1, cap1=-1)
        P.append(q)
    P.append(rigid('lamp', 'trim', box(.010, .004, .005, .001, T(-.0710, -.0770, z + .0165) @ RX('Z', -40), 'lamp'), 'head'))
    for q in P:
        q.done()
        q.V = H.fit(q.V)
        head_w(q)
    return rg('Glasses', P)


@garment
def DustMask():
    """a cloth over nose and mouth, tied behind"""
    TH = np.linspace(-pi, pi, 361)

    class M_(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = (v - .5) * 2
            th = a * 1.72
            top = 1.5405 - .0030 * np.abs(a) ** 2 + .0035 * np.exp(-(a / .10) ** 2)
            bot = 1.4720 + .0360 * np.abs(a) ** 1.5
            zz = top + (bot - top) * u
            t = H.t_of_z(np.maximum(zz, 1.486).ravel())
            q = H.head(t, th.ravel()).reshape(*u.shape, 3)
            o = np.stack([np.sin(th), -np.cos(th), 0 * th], -1)
            nose = .0050 * np.exp(-(a / .16) ** 2) * sm(1., .35, u)
            wave = .0016 * np.sin(u * 13 + 5 * np.abs(a)) * sm(.1, .6, np.abs(a))
            q = q + o * (.0052 + nose + wave + .004 * sm(.75, 1., u))[..., None]
            q[..., 2] = zz
            return q
        N = Disp.N
    p = Part('mask', 'Cloth', 'main', 'B', 1.2)
    panel(p, B.fix_out(M_(), (0, 0, 1.52)), 12, 28, t=.0026, hem=.0008)
    p.done()
    p.V = H.fit(p.V)
    head_w(p)
    e = Part('edge', 'Cloth', 'trim', 'B', 1.)
    return rg('Mask', [p])


# ---------------------------------------------------------------------------------------------- neck, waist, back
@garment
def ShortScarf():
    P = {p.name: p for p in dye(B.scarf(), scarf='main')}
    q = [(.030, -.100, 1.432), (.040, -.146, 1.396), (.046, -.166, 1.330), (.050, -.170, 1.262)]
    e = Part('knot', 'Cloth', 'main', 'B', 1.2)
    panel(e, B.fix_out(B.Strip(q, [.020, .030, .038, .042], (1, .20, 0), 1.1, .007), (0, 0, 1.3)), 10, 8, t=.004, hem=.0012)
    skin(e, None, 'spine_03')
    a, b = P['scarf_1'], P['scarf_2']
    b.name, a.name = 'loop2', 'loop1'
    f = P['scarf_end']
    f.name = 'end'
    for k in (e, f):
        k.M = k.M.astype('<U16')
        k.M[(k.U[..., 0].min(1) > .82)] = 'second'
    return rg('Scarf', [a, b, e, f])


@garment
def Necklace():
    """beads on a cord, over whatever is worn"""
    P = CW.gear('necklace')
    p = P[0]
    V = p.V
    k = np.array([0, .010, 1.412])
    D = Disp(B.TORSO, lambda u, v: np.full(np.shape(u), .013))
    beads = []
    n = 25
    for i in range(n):
        a = (i / (n - 1) - .5) * radians(250)
        u = .985 - .245 * np.exp(-(a / .95) ** 2)
        F = D.frame(float(u), float(.25 + a / TAU), 0.)
        r = .0078 if i % 4 else .0118
        if i == n // 2:
            r = .0165
        beads.append(lathe([(0, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (0, r)], 8, T(*F[:3, 3]), 'main' if i % 4 else 'bronze' if i != n // 2 else 'second'))
    return rg('Necklace', [body_w(rigid('beads', 'main', beads, 'spine_03'), .6)])


@garment
def LeatherBelt():
    a = Part('belt', 'Gear', 'main', 'B', 1.2)
    ring_band(a, AG.WAIST, .478, .522, 2, 44, .0045)
    AG.weld(a, {'pelvis': 1.})
    F = AG.WAIST.frame(.5, .25, .0060)
    F = fr(F[:3, 3], F[:3, 2], (1, 0, 0))
    g = [AG.buckle(F, .050, .048, .0055)]
    for v in (.30, .335, .37):
        g.append(ring(.0018, .0036, -.001, .0014, .0004, 8, AG.WAIST.frame(.5, v, .0046), 'bronze'))
    loop = Part('loop', 'Gear', 'second', 'B', 1.)
    ring_band(loop, AG.WAIST, .474, .526, 2, 2, .0078, v0=.285, v1=.300)
    AG.weld(loop, {'pelvis': 1.})
    return rg('Belt', [a, rigid('buckle', 'bronze', g, 'pelvis'), loop])


@garment
def Sash():
    L = AG.ell((0, .009, .9960), .1545, (.1245, .1295))
    f = B.Fold(.10, .95)
    for i, (u, a) in enumerate(((.455, .0040), (.485, .0046), (.515, .0040), (.545, .0036))):
        f.add([(u - .008, .02), (u + .008, .26), (u - .006, .50), (u + .008, .74), (u, .99)], .0065, a * .55, 1 if i % 2 else -1)
    w = Part('sash', 'Cloth', 'main', 'B', 1.1)
    ring_band(w, Disp(L, f), .445, .555, 7, 44, .0055)
    c = np.array([0, .009, 0])
    w.V = c + (w.done().V - c) * np.stack([1 - .075 * sm(.990, 1.05, w.V[:, 2])] * 2 + [1 + 0 * w.V[:, 2]], 1)
    AG.weld(w, {'pelvis': 1.})
    P = [w]
    k = Part('knot', 'Cloth', 'main', 'B', 1.1)
    c = v3(.116, -.103, .996)
    surface(k, Loft([c + v3(-.018, -.010, .014), c + v3(-.004, -.020, .004), c + v3(.012, -.012, -.012)], [(.016, .012), (.023, .017), (.015, .011)], 2.2, x=(.4, .5, .8)), 6, 12, cap0=.007, cap1=.007)
    P.append(AG.weld(k, {'pelvis': 1.}))
    for i, (dx, l, sd) in enumerate(((0, .27, 1.), (.020, .20, 3.))):
        q = [(.114 + dx, -.120, .990), (.120 + dx, -.142, .955), (.124 + dx, -.150, .870), (.126 + dx, -.152, .985 - l)]
        e = Part('sash_end%d' % i, 'Cloth', 'main', 'B', 1.1)
        panel(e, B.fix_out(B.Strip(q, [.014, .024, .032, .036], (.85, .50, 0), sd, .008), (0, 0, .9)), 12, 8, t=.004, hem=.0012)
        e.done()
        e.M = e.M.astype('<U16')
        e.M[(e.U[..., 0].min(1) > .82)] = 'trim'
        u = np.zeros(len(e.V))
        u[e.F.ravel()] = e.U[..., 0].ravel()
        t = sm(.10, .85, u)
        e.W = dict(pelvis=(1 - t) * .9 + .0, thigh_l=(1 - t) * .1 + t * .35, tabard_01=t * (1 - t) * .65 * 2, tabard_02=t * t * .65)
        P.append(e)
    return rg('Belt', P)


@garment
def ToolBelt():
    a = Part('belt', 'Gear', 'main', 'B', 1.2)
    ring_band(a, AG.WAIST2, .470, .530, 2, 44, .0055)
    AG.weld(a, {'pelvis': 1.})
    F = AG.WAIST2.frame(.5, .27, .0070)
    F = fr(F[:3, 3], F[:3, 2], (1, 0, 0))
    P = [a, rigid('buckle', 'frame', [box(.056, .050, .010, .003, F, 'frame'), box(.030, .008, .004, .001, F @ T(0, .006, .006), 'lamp'), box(.040, .006, .003, .001, F @ T(0, -.010, .006), 'steel')], 'pelvis')]
    from mechkit import Geo
    for i, (v, w, h, d, z) in enumerate(((.070, .074, .092, .034, -.030), (.950, .060, .080, .030, -.024), (.560, .070, .074, .030, -.020))):
        f = AG.WAIST2.frame(.5, v, .004)
        n = f[:3, 2]
        up = unit(v3(0, 0, 1) - n * n[2])
        M = fr(f[:3, 3] + v3(0, 0, z), n, np.cross(up, n))
        P.append(rigid('pouch%d' % i, 'second', [box(w, h, d, .007, M @ T(0, 0, d / 2), 'second'), box(w * 1.06, h * .36, d * 1.12, .006, M @ T(0, h * .33, d * .52), 'main'), box(.014, h * .5, .004, .001, M @ T(0, h * .12, d * 1.10), 'trim')], 'pelvis' if i == 2 else {'pelvis': .85, 'thigh_' + ('l' if i == 0 else 'r'): .15}))
    f = AG.WAIST2.frame(.5, .410, .012)
    n = f[:3, 2]
    M = fr(f[:3, 3] + v3(0, 0, -.045), n, np.cross(v3(0, 0, 1), n))
    P.append(rigid('tools', 'steel', [box(.036, .060, .018, .004, M @ T(0, .012, .004), 'main'), cyl(.0065, -.060, .050, .002, 8, M @ T(-.008, .0, .010) @ RX('X', -90), 'steel'), box(.026, .030, .010, .003, M @ T(-.008, .060, .010), 'steel'),
                                       cyl(.0060, -.040, .055, .002, 8, M @ T(.012, .0, .010) @ RX('X', -90), 'trim')], {'pelvis': .85, 'thigh_r': .15}))
    return rg('Belt', P)


def strap_across(lift, w=.030, mat='second', name='strap'):
    """from the right shoulder across the chest to the left hip, and up the back"""
    D = Disp(B.TORSO, lambda u, v: np.full(np.shape(u), lift) + (.0105 if lift < .012 else .006) * np.exp(-((u - .115) / .075) ** 2))

    class X_(Surf):
        sgn = D.sgn

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = .47 + .46 * np.cos(TAU * (v - .50 + .03)) + (u - .5) * w * 2.1
            return D.P(np.clip(a, -.0, .985).ravel(), v.ravel()).reshape(*u.shape, 3) - np.stack([0 * a, 0 * a, np.clip(-a, 0, 1) * .46], -1)
        N = Disp.N
    X = X_()
    us, vs = np.linspace(0, 1, 3), np.linspace(0, 1, 49)
    g = X.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
    c = np.array([0, .015, 0])
    p = Part(name, 'Gear', mat, 'B', 1.1)
    p.grid(np.concatenate([(g[:1] - c) * [.97, .97, 1] + c, g, (g[-1:] - c) * [.97, .97, 1] + c]), np.array([-.1, 0, .5, 1, 1.1]), vs, True)
    return body_w(p, .8)


@garment
def Satchel():
    M = T(.2150, .034, .880) @ RX('Z', 90) @ RX('X', 5)
    bag = [box(.220, .170, .066, .014, M @ RX('X', 90), 'main'), box(.226, .098, .078, .012, M @ T(0, 0, .046) @ RX('X', 90), 'main'), box(.026, .046, .086, .003, M @ T(0, 0, .004) @ RX('X', 90), 'second')]
    b = rigid('bag', 'main', [box(.220, .066, .170, .014, M, 'main'), box(.226, .078, .098, .012, M @ T(0, 0, .046), 'main'), box(.026, .086, .046, .003, M @ T(0, 0, .004), 'second'), box(.020, .090, .014, .002, M @ T(0, 0, -.006), 'bronze')], {'pelvis': .82, 'thigh_l': .18})
    out = rg('Bag', [b])
    for reg, o in (('Strap', .0095), ('StrapAlt', .0250)):
        q = strap_across(o, name='strap' + ('' if reg == 'Strap' else '_far'))
        P = [q]
        g = q.V[q.V[:, 0] > .05]
        for i, y in enumerate((-.072, .140)):                                          # from the strap down to both ends of the bag
            near_ = g[np.abs(g[:, 1] - y) < .02]
            a = near_[np.argsort(near_[:, 2])[:3]].mean(0) + [.002, 0, .012]
            e = v3(.2150 - .012, .034 + (-.100 if i == 0 else .100), .952)
            h = Part('hang%d%s' % (i, '' if reg == 'Strap' else '_far'), 'Gear', 'second', 'B', 1.1)
            surface(h, Loft([a, a * .45 + e * .55 + v3(.012, 0, 0), e], [(.0150, .0035), (.0140, .0035), (.0130, .0035)], 2.6, x=(0, 1, 0)), 6, 8)
            k = sm(a[2], e[2], h.done().V[:, 2])
            body_w(h, .8)
            h.W = {n: h.W.get(n, 0 * k) * (1 - k) + {'pelvis': .82, 'thigh_l': .18}.get(n, 0) * k for n in set(h.W) | {'pelvis', 'thigh_l'}}
            P.append(h)
        out += rg(reg, P)
    return out


@garment
def Pack():
    M = T(0, .205, 1.225)
    b = rigid('pack', 'main', [box(.260, .125, .310, .034, M, 'main'), box(.205, .050, .140, .016, M @ T(0, .078, -.062), 'main'), box(.250, .134, .070, .022, M @ T(0, .006, .128), 'second'),
                               cyl(.050, -.155, .155, .012, 14, M @ T(0, .005, .205) @ RX('Y', 90), 'trim'), box(.022, .142, .100, .004, M @ T(.070, .006, .110), 'strap'), box(.022, .142, .100, .004, M @ T(-.070, .006, .110), 'strap'),
                               box(.026, .010, .016, .003, M @ T(.070, .076, .070), 'bronze'), box(.026, .010, .016, .003, M @ T(-.070, .076, .070), 'bronze')], {'spine_03': .8, 'spine_02': .2})
    out = rg('Bag', [b])
    for reg, o in (('Strap', .010), ('StrapAlt', .026)):
        D = Disp(B.TORSO, lambda u, v, o=o: np.full(np.shape(u), o))
        t = Part('shoulder' + ('' if reg == 'Strap' else '_far'), 'Gear', 'second', 'B', 1.)
        c = []
        for u, v in ((.80, .635), (.93, .600), (.985, .540), (1., .500), (.985, .440), (.93, .390), (.80, .368), (.62, .372), (.46, .400), (.34, .470), (.30, .560), (.32, .640)):
            c.append(D.frame(u, ((.5 - v) % 1), 0.)[:3, 3])
        c = np.array(c)
        c[2:5, 2] += .004
        c[:, 0] = np.abs(c[:, 0])
        surface(t, Loft(c, [(.0150, .0045)] * len(c), 2.8, x=(1, 0, 0)), 26, 8)
        body_w(t, .75)
        out += rg(reg, both([t]))
    return out


# ---------------------------------------------------------------------------------------------- pieces her first clothes lack
@garment
def RunnerCuffs():
    """the legs of her first trousers end in the boots: this is what comes out over other shoes"""
    B.leg(1)
    p = B.leg(1)
    us = np.unique(p.U[..., 0])
    uj = us[np.argmin(np.abs(us - UJ))]
    c = legs_out(B.SURF['leg'], uj, 1.02, .94)
    c[0].seam = seam_(p, uj)
    return rg('Cuff', both(c))


# ---------------------------------------------------------------------------------------------- her own skin
def bare():
    """arms, wrists, hands, shins and feet"""
    h = CW.shins()[:1]                                                              # as far as the knee, and slimmer up there: only a skirt shows them
    for q in h:
        q.done()
        cut(q, q.V[q.F][..., 2].max(1) < .43)
        slim(q, .30, .42, .80)
    P = rg('Hand', CW.hands()) + rg('Wrist', CW.wrists()) + rg('Arm', CW.forearms()) + rg('Shin', both(h))
    f, _ = _boot()
    cut(f, ~(f.K <= f.K.min() + 1))
    c = np.array([.118, -.03, .0])
    f.V = c + (f.done().V - c) * [.90, .975, .86] + [0, 0, .004]
    dye([f], leather='skin')
    f.name = 'foot'
    a = Part('ankle', 'Cloth', 'skin', 'B', 1.)
    surface(a, Loft([(.114, .024, .135), (.114, .022, .100), (.114, .014, .070), (.114, .008, .050)], [(.0325, .0305, .0340, .0365), (.0335, .0310, .0390, .0390), (.0350, .0320, .0480, .0430), (.0330, .0300, .0500, .0420)], 2.1, x=(1, 0, 0), y=(0, -1, 0)), 6, 16)
    B.weights_foot(a)
    return P + rg('Foot', both([f, a]))


WEAR['Skin'] = bare
NAMES = [n for n in WEAR if n != 'Skin'] + ['Skin']


_DONE = {}


def build(n, res=1., fuller=True):
    """the finished parts of a garment, moved with her body"""
    if (n, res, fuller) in _DONE:
        return _DONE[n, res, fuller]
    ck.RES = res
    B.SURF.clear()
    B.build() if n in ('Never',) else (B.jacket(), B.sleeve(1), B.leg(1))
    P = WEAR[n]()
    seen = {}
    out = []
    for p in P:
        p.done()
        if p.name.split('_')[0] not in ('crown', 'cap'):
            pass
        ck.outward(p)
        k = seen[p.name] = seen.get(p.name, 0) + 1
        if k > 1:
            p.name += '_x%d' % k
        p.P0 = p.V.copy()
        if fuller:
            p.V = grow(p.V)
        assert p.W, n + ' ' + p.name + ' has no weights'
        out.append(p)
    ck.RES = 1.
    if res == 1.:
        _DONE[n, res, fuller] = out
    return out
