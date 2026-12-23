"""Clothes of the people outside the law: the raiders of the dunes and the gangs of the city. One kit, four figures (KIND):
  raider  a quilted tunic with a ragged hem, wound shins and forearms, a cowl, a long scarf and a turban over a wrapped face
  chief   the raider's clothes under a long ragged coat
  tough   the gang's youngest: shirt, waistcoat, flat cap, a kerchief over the face
  mask    the gang's best: a long coat, a broad sash, a wide hat and a lacquered mask
Built on Avocet's skeleton with her patterns and the trooper's (tp_body), so every clip made for one plays on all"""
from tp_body import *
import tp_body as TB
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dh_people'))

KIND = 'raider'


class Torn(Surf):
    """another open surface cut short along a ragged edge"""
    sgn = 1

    def __init__(self, base, k, amp, seed, n=9):
        self.b, self.k, self.amp, self.seed, self.n, self.sgn = base, k, amp, seed, n, base.sgn

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = self.seed
        x = v * self.n + s
        tri = np.abs((x + .35 * np.sin(2.7 * x + s)) % 1 - .5) * 2                   # torn points of uneven length
        e = self.k * (1 - self.amp * (tri * (.55 + .45 * np.sin(x * 1.9 + s))))
        return self.b.P(u * e, v)

    N = Disp.N


def wound(S_, turns, a, t, lean=1., s0=.8):
    """strips of cloth wound round a limb: every turn lies on the edge of the last"""
    def h(u, v):
        x = (u * turns + lean * v + .10 * np.sin(TAU * v * 2 + 5 * u)) % 1
        return t + a * (x ** s0) * sm(1., .93, x) + .0006 * np.sin(TAU * (6 * v + 3 * u * turns))
    return Disp(S_, h)


def tunic(quilt=True):
    f = B.Fold(.46, .95)
    for v0 in np.linspace(0, 1, 9)[:-1]:
        k = int(round(v0 * 8))
        f.add([(.090, v0 + .012 * (k % 3 - 1)), (.155, v0 - .012), (.225 + .03 * (k % 2), v0 + .010 * (-1) ** k)], .011, .0050 + .0012 * (k % 3), 1 if k % 2 else -1)
    for s in (1, -1):
        c = lambda v: .25 + s * v
        f.add([(.66, c(-.205)), (.62, c(-.15)), (.585, c(-.08))], .013, .0056, s)
        f.add([(.52, c(-.215)), (.46, c(-.15)), (.41, c(-.09))], .013, .0048, s)
        b = lambda v: .75 + s * v
        f.add([(.70, b(-.19)), (.62, b(-.12)), (.56, b(-.05))], .014, .0052, -s)
        f.add([(.52, b(-.20)), (.45, b(-.13)), (.40, b(-.04))], .014, .0046, -s)

    def h(u, v):
        d = f(u, v) * sm(.985, .86, u)
        if quilt:                                                                    # stitched into tubes, sagging a little between the seams
            d = d + .0052 * np.abs(np.sin(pi * (v * 26 + .25 * np.sin(u * 9)))) ** .7 * sm(.02, .10, u) * sm(.95, .88, u)
        else:                                                                        # a buttoned front
            x = (v - .25) * .95
            d = d + .0022 * sm(.0150, .0135, np.abs(x)) * sm(.97, .93, u)
        return d + .0030
    D = Disp(TORSO, h)
    SURF['coat'] = D
    p = Part('tunic', 'Cloth', 'main', 'B', 1.15)
    surface(p, D, 0, 52 if quilt else 40, us=[0, .03, .06, .09, .12, .155, .20, .25, .30, .36, .42, .48, .54, .60, .66, .72, .78, .83, .88, .93, .97, 1.])
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    B.arm_share(p)
    return p


def rag(k=.50, amp=.30, mat='main', wide=1.0, layer='rag'):
    """a torn skirt from the belt to the middle of the thigh, open at the front and behind"""
    P = []
    for S, v0, v1, seed in (('l', .764, 1.262, .7), ('r', .240, .736, 2.9)):
        H = Torn(Half(v0, v1, seed), k, amp, seed)
        B.fix_out(H, (0, .01, .9))
        p = Part('%s_%s' % (layer, S), 'Cloth', mat, 'B', 1.05)
        panel(p, H, 0, 44, t=.005, us=[0, .08, .18, .30, .43, .56, .69, .81, .91, 1.], hem=.0008)
        p.done()
        if wide != 1.:
            p.V = p.V * [wide, wide, 1] + [0, .010 * (1 - wide), 0]
        skirt_w(p, S)
        P.append(p)
    return P


def cowl():
    """a deep cloth ring over neck and shoulders, folded on itself in front, its hem in rags"""
    C_ = [(0, .018, 1.462), (0, .016, 1.440), (0, .018, 1.418), (0, .019, 1.380), (0, .018, 1.326), (0, .016, 1.268)]
    R__ = [(.074, .074, .076, .076), (.098, .098, .098, .092), (.138, .138, .122, .112), (.200, .200, .140, .130), (.238, .238, .154, .142), (.250, .250, .162, .148)]
    L = Loft(C_, R__, [2.1, 2.1, 2.2, 2.25, 2.3, 2.35], x=(1, 0, 0), y=(0, -1, 0))
    f = B.Fold(.24, 1.1)
    for k, (u, a, v0) in enumerate(((.18, .008, .02), (.30, .010, .06), (.44, .010, .00), (.58, .009, .08), (.72, .008, .03))):
        f.add([(u - .03, v0), (u + .10, .25), (u - .03, .50 - v0)], .014, a / B.FA, 1 if k % 2 else -1, 1.1)
        f.add([(u - .05, .52 + v0), (u + .02, .75), (u - .05, .98 - v0)], .014, a * .6 / B.FA, -1 if k % 2 else 1, 1.1)

    class Hang(Surf):
        sgn = L.sgn

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            x = v * 17
            e = .86 + .10 * np.sin(TAU * v * 2 + 1.1) - .10 * (np.abs((x + .3 * np.sin(x)) % 1 - .5) * 2) + .10 * np.exp(-(((v - .25 + .5) % 1 - .5) / .09) ** 2)
            k = np.clip(u * e, 0, 1)
            n = L.N(k.ravel(), v.ravel()).reshape(*u.shape, 3)
            return L.P(k, v) + n * (.007 + f(k, v) + .004 * np.sin(v * TAU * 7 + 1.7) * sm(.4, 1, u))[..., None]

        N = Disp.N
    p = Part('cowl', 'Cloth', 'wrap', 'B', 1.15)
    H = Hang()
    B.fix_out(H, (0, .02, 1.36))
    vs = np.linspace(0, 1, 61)
    us = refine([0, .08, .17, .26, .35, .45, .55, .66, .77, .88, .95, 1.])
    # closed all round, with a lining so that it is not hollow from below
    for t, m, flip in ((.0025, 'wrap', None), (-.0025, 'lining', True)):
        S_ = Disp(H, lambda u, v, t=t: np.full(np.shape(u), t))
        g = S_.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
        k = len(us) // 2
        n = np.cross(g[k + 1] - g[k - 1], np.roll(g[k], -1, 0) - np.roll(g[k], 1, 0))
        wrong = float(np.sum((g[k] - g[k].mean(0)) * n)) < 0
        p.grid(g, us, vs, True, m, flip=wrong if flip is None else not wrong)
    p.fixed = True
    skin(p, None, 'spine_03')
    B.arm_share(p, .9)
    z = p.V[:, 2]
    a = sm(1.415, 1.470, z) * .5
    p.W = {b: w * (1 - a) for b, w in p.W.items()}
    p.W['neck_01'] = a
    return p


def turban():
    """rolls of cloth wound across one another over a wrapped head; the end hangs down behind the left ear"""
    P = []
    for k, (z, tx, ty, rx, ry, r, sd) in enumerate(((1.628, -.02, .20, .092, .110, (.022, .026), .4), (1.650, .16, .16, .086, .104, (.024, .026), 2.2), (1.670, -.18, .12, .078, .094, (.024, .026), 4.0),
                                                   (1.692, .10, .06, .058, .070, (.026, .026), 5.3))):
        a = np.linspace(0, TAU * 1.05, 16) + pi + .35 * k
        c, s = np.cos(a), np.sin(a)
        pts = np.stack([s * rx, .006 - c * ry, z + tx * s * rx + ty * c * ry * (1 if k % 2 == 0 else .7) + .003 * np.sin(2 * a + sd)], 1)
        rr = [(r[0] * (1 + .10 * np.sin(i * 1.7 + sd)), r[1] * (1 + .10 * np.sin(i * 2.3 + sd))) for i in range(8)]
        p = Part('turban_%d' % k, 'Cloth', 'head', 'B', 1.15)
        surface(p, B.Roll(pts, rr, sd, 1.1, .24), 38, 12, cap0=.012, cap1=.012)
        skin(p, None, 'head')
        P.append(p)
    L = Loft([(0, .006, 1.690), (0, .006, 1.722), (0, .006, 1.742), (0, .006, 1.752)], [(.070, .070, .082, .084), (.056, .056, .066, .068), (.034, .034, .040, .042), (.010, .010, .012, .012)], 2.0, x=(1, 0, 0), y=(0, -1, 0))
    f = B.Fold(.10, .40)
    for v0 in (.1, .34, .6, .85):
        f.add([(.0, v0), (.45, v0 + .08), (.9, v0 + .02)], .010, .0030, 1)
    p = Part('turban_top', 'Cloth', 'head', 'B', 1.15)
    surface(p, Disp(L, f), 6, 20, cap1=.004)
    skin(p, None, 'head')
    P.append(p)
    q = [(.072, .070, 1.662), (.096, .092, 1.610), (.104, .104, 1.540), (.110, .112, 1.460), (.112, .128, 1.380)]
    S_ = B.Strip(q, [.020, .030, .036, .040, .046], (.4, 1, 0), 2.1, .009, 2.6)
    p = Part('turban_end', 'Cloth', 'head', 'B', 1.1)
    panel(p, S_, 14, 10, t=.004, hem=.0010)
    p.done()
    z = p.V[:, 2]
    a = sm(1.440, 1.580, z)
    p.W = dict(head=a, neck_01=(1 - a) * .5, spine_03=(1 - a) * .5)
    P.append(p)
    return P


def face(mat='wrap'):
    """the head itself, wound in cloth up to the eyes"""
    f = B.Fold(.33, .40)
    for k, (u, a, v0) in enumerate(((.10, .0050, .05), (.16, .0060, .40), (.22, .0055, .72), (.30, .0050, .10), (.38, .0055, .02), (.46, .0050, .06), (.54, .0040, .03))):
        f.add([(u - .02, v0), (u + .03, v0 + .24), (u - .02, v0 + .48)], .0085, a / B.FA, 1 if k % 2 else -1, 1.1)

    def h(u, v):
        nose = np.exp(-(((v - .25) * .42) / .013) ** 2 - ((u - .505) / .045) ** 2)
        return f(u, v) + .016 * nose + .004 * np.exp(-(((v - .25) * .42) / .034) ** 2 - ((u - .43) / .06) ** 2)
    p = Part('hood', 'Cloth', mat, 'B', 1.2)
    surface(p, Disp(HOOD, h), 0, 32, us=[0, .06, .12, .18, .24, .30, .36, .43, .47, .51, .55, .60, .65, .71, .78, .85, .91, .96, 1.], cap1=.008)
    z = p.done().V[:, 2]
    hd, c = sm(1.425, 1.495, z), sm(1.425, 1.385, z)
    p.W = dict(head=hd * (1 - c), neck_01=(1 - hd) * (1 - c), spine_03=c)
    return p


def kerchief():
    """tied over nose and mouth, its point on the breast"""
    f = B.Fold(.33, .40)
    for k, (u, a) in enumerate(((.20, .0045), (.30, .0050), (.40, .0045))):
        f.add([(u, .02), (u - .05, .25), (u, .48)], .0085, a / B.FA, 1 if k % 2 else -1, 1.1)

    class Ker(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            w = v - .25                                                  # v 0..1 all round, the knot at the back
            d = np.abs((w + .5) % 1 - .5)
            top = .548 + .020 * np.exp(-(d * .42 / .016) ** 2) - .10 * sm(.16, .45, d)
            low = .20 - .10 * sm(.20, .0, d) + .12 * sm(.2, .45, d)
            k = top + (low - top) * u
            n = Disp.N(HOOD, k.ravel(), v.ravel()).reshape(*u.shape, 3)
            nose = np.exp(-(d * .42 / .014) ** 2 - ((k - .505) / .05) ** 2)
            hang = sm(.55, 1, u) * sm(.17, .0, d)
            q = HOOD.P(k, v) + n * (.006 + .017 * nose + f(k, v) + .010 * sm(.2, .8, u))[..., None]
            q = q + np.stack([0 * u, -.052 * hang, -.085 * hang * sm(.17, .0, d)], -1)
            return q

        N = Disp.N
    K = B.fix_out(Ker(), (0, .01, 1.52))
    p = Part('kerchief', 'Cloth', 'wrap', 'B', 1.25)
    panel(p, K, 0, 44, t=.0035, us=[0, .10, .22, .36, .50, .64, .78, .90, 1.], hem=.0008)
    p.done()
    z = p.V[:, 2]
    a = sm(1.420, 1.490, z)
    p.W = dict(head=a, neck_01=(1 - a) * .5, spine_03=(1 - a) * .5)
    return p


def crop():
    """short hair at the back and the sides of the head, down to where the ears would be"""
    f = B.Fold(.20, .40)
    for k in range(9):
        v0 = .44 + .62 * k / 8
        f.add([(.52, v0 - .01), (.70, v0 + .015), (.90, v0)], .008, .0030, 1 if k % 2 else -1)

    class Hair(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            w = .455 + v * .590
            e = np.minimum(v, 1 - v)
            k = 1.0 - u * (1.0 - (.52 + .05 * sm(.14, .05, e) - .09 * sm(.06, .0, e) + .008 * np.sin(v * 60)))
            n = Disp.N(HOOD, k.ravel(), w.ravel()).reshape(*u.shape, 3)
            return HOOD.P(k, w) + n * (.0085 * sm(1.02, .90, u) + .001 + f(k, w))[..., None]

        N = Disp.N
    p = Part('crop', 'Cloth', 'hair', 'B', 1.1)
    panel(p, B.fix_out(Hair(), (0, .01, 1.6)), 12, 34, t=.003)
    skin(p, None, 'head')
    return p


def waistcoat():
    class Vest(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            w = .292 + v * .916                                          # open down the front
            q = w % 1
            arm = lambda c: np.exp(-(np.abs((q - c + .5) % 1 - .5) / .080) ** 4)
            top = .945 - .33 * np.clip(arm(0.) + arm(.5), 0, 1) - .42 * sm(.115, .0, np.minimum(v, 1 - v))
            k = -.02 + (top + .02) * u
            n = Disp.N(TORSO, np.clip(k, 0, 1).ravel(), w.ravel()).reshape(*u.shape, 3)
            low = np.stack([0 * u, 0 * u, -.030 * sm(.12, 0., u) * (1 + .8 * sm(.12, .0, np.minimum(v, 1 - v)))], -1)
            return TORSO.P(np.clip(k, 0, 1), w) + n * (.0125 + .006 * sm(.10, 0, np.minimum(v, 1 - v)) + .004 * sm(.2, 0, u) + .0014 * np.sin(q * TAU * 9 + 1) * sm(.6, .1, u))[..., None] + low

        N = Disp.N
    p = Part('vest', 'Cloth', 'vest', 'B', 1.15)
    panel(p, B.fix_out(Vest(), (0, .02, 1.2)), 0, 46, t=.006, us=[0, .05, .11, .18, .26, .35, .45, .55, .65, .75, .84, .92, .97, 1.], hem=.0018)
    B.skin_z(p, [(.980, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    B.arm_share(p, .8)
    return p


def cap():
    """a flat cap pulled down over the eyes"""
    P = []
    M = T(0, 0, 0)
    L = Loft([(0, .006, 1.632), (0, .004, 1.652), (0, .000, 1.676), (0, -.004, 1.700), (0, -.002, 1.718), (0, .004, 1.728)],
             [(.097, .097, .112, .114), (.106, .106, .124, .122), (.120, .120, .138, .128), (.116, .116, .132, .120), (.084, .084, .096, .088), (.024, .024, .028, .026)], [2.2, 2.15, 2.15, 2.1, 2.0, 2.0], x=(1, 0, 0), y=(0, -1, 0))
    f = B.Fold(.14, .6)
    for v0 in (.05, .2, .34, .5, .66, .82):
        f.add([(.10, v0), (.30, v0 + .03), (.55, v0 + .01)], .011, .0040, 1)

    def h(u, v):
        return f(u, v) + .0014 * np.abs(np.sin(pi * v * 8)) ** .3
    p = Part('cap', 'Cloth', 'vest', 'B', 1.2)
    surface(p, Disp(L, h), 0, 36, us=[0, .06, .14, .24, .34, .45, .56, .67, .78, .88, .95, 1.], cap1=.003)
    ring_band(p, L, .0, .11, 1, 36, .0030, 'trim')
    skin(p, None, 'head')
    P.append(p)

    class Peak(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = (v - .5) * 2.05
            k = u * (1 - .55 * np.abs(2 * v - 1) ** 5)
            r = .110 + .052 * k * np.cos(a * .72) ** .6
            return np.stack([np.sin(a) * (.094 + .030 * u * np.cos(a * .72)), .006 - np.cos(a) * r - .006 * u, 1.640 - .026 * u ** 1.2 - .016 * np.abs(np.sin(a)) ** 2 * (.4 + u)], -1)

        N = Disp.N
    p = Part('cap_peak', 'Cloth', 'vest', 'B', 1.3)
    panel(p, B.fix_out(Peak(), (0, 0, 1.5)), 5, 16, t=.0055, hem=.0012)
    skin(p, None, 'head')
    P.append(p)
    return P


def hat():
    """a broad low hat of lacquered straw, tied under the chin, tipped over the eyes"""
    P = []
    M = T(0, 0, 0)
    prof = [(.006, 1.792), (.040, 1.776), (.074, 1.752), (.098, 1.724), (.112, 1.697), (.165, 1.676), (.215, 1.652), (.252, 1.628)]
    c, s = np.cos(np.radians(9)), np.sin(np.radians(9))

    class Straw(Surf):
        sgn = 1

        def __init__(self, dz=0.):
            self.c = Crv(np.array([(r, 0, z + dz) for r, z in prof]))
            self.a = self.c.arc()

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            q = self.c(np.interp(np.clip(u, 0, 1), *self.a))
            a = v * TAU
            r = q[..., 0] * (1 + .010 * np.sin(a * 3 + 1) * sm(.5, 1, u))
            x, y, z = r * np.cos(a), -r * np.sin(a) * 1.03, q[..., 2] + .0011 * np.sin(u * TAU * 17) - .010 * np.sin(a * 2 + .6) * sm(.55, 1, u) ** 2
            y, z = y * c + (z - 1.66) * s, -y * s * -1 * -1 + (z - 1.66) * c + 1.66
            return np.stack([x, y + .002, z], -1)

        N = Disp.N
    p = Part('hat', 'Cloth', 'straw', 'B', 1.0)
    us = [0, .06, .12, .20, .28, .36, .43, .50, .57, .64, .71, .78, .85, .91, .96, 1.]
    vs = np.linspace(0, 1, 49)
    uu = refine(us)
    A, Bt = Straw(), Straw(-.0075)
    g0, g1 = A.P(*np.meshgrid(uu, vs[:-1], indexing='ij')), Bt.P(*np.meshgrid(uu, vs[:-1], indexing='ij'))
    n = np.cross(g0[8] - g0[6], np.roll(g0[7], -1, 0) - np.roll(g0[7], 1, 0))
    up = float(np.sum(n[:, 2])) > 0
    p.grid(g0, uu, vs, True, 'straw', flip=not up)
    p.grid(g1, uu, vs, True, 'under', flip=up)
    p.grid(np.stack([g0[-1], (g0[-1] + g1[-1]) / 2 * [1.008, 1.008, 1], g1[-1]]), np.array([1., 1.01, 1.02]), vs, True, 'trim', flip=not up)
    p.fixed = True
    skin(p, None, 'head')
    P.append(p)
    return P


def sash():
    """a broad cloth wound round the waist, knotted on the left, its ends hanging"""
    P = []
    f = B.Fold(.12, .95)
    for k, u in enumerate((.12, .30, .50, .70, .88)):
        f.add([(u, .02), (u + .08 * (-1) ** k, .26), (u - .05, .50)], .009, .0040, 1 if k % 2 else -1, 1.1)
        f.add([(u - .05, .52), (u + .06 * (-1) ** k, .76), (u, .98)], .009, .0040, 1 if k % 2 else -1, 1.1)
    L = Loft([(0, .008, 1.000), (0, .008, 1.030), (0, .010, 1.070), (0, .012, 1.115)], [(.158, .158, .128, .130), (.163, .163, .133, .135), (.162, .162, .134, .133), (.156, .156, .131, .127)], 2.3, x=(1, 0, 0), y=(0, -1, 0))
    p = Part('sash', 'Cloth', 'wrap', 'B', 1.15)
    surface(p, Disp(L, f), 9, 44, cap0=0, cap1=0)
    skin(p, None, 'pelvis')
    p.W = {'pelvis': np.full(len(p.V), .5), 'spine_01': np.full(len(p.V), .5)}
    P.append(p)
    for k, (q, w, sd) in enumerate((([(.128, -.082, 1.052), (.140, -.108, .990), (.146, -.112, .880), (.152, -.108, .760), (.156, -.104, .690)], [.020, .034, .044, .050, .054], 1.4),
                                    ([(.140, -.066, 1.050), (.162, -.082, .980), (.172, -.078, .890), (.178, -.070, .820)], [.018, .030, .040, .046], 3.6))):
        S_ = B.Strip(q, w, (.75, .65, 0), sd, .011, 3.0)
        p = Part('sash_end_%d' % k, 'Cloth', 'wrap', 'B', 1.1)
        panel(p, B.fix_out(S_, (0, 0, .9)), 16, 10, t=.004, hem=.0010)
        z = p.done().V[:, 2]
        a = sm(.86, 1.03, z)
        p.W = dict(pelvis=a, thigh_l=1 - a)
        P.append(p)
    return P


def build():
    B.SURF.clear()
    out = KIND in ('raider', 'chief')
    with tables(LEG_R=wider(B.LEG_R, [1., 1.06, 1.16, 1.22, 1.22, 1.14, 1.04, .96] if out else [1., 1.02, 1.05, 1.08, 1.08, 1.06, 1.05, 1.])):
        P = [remat(B.leg(1), 'legs'), remat(B.leg(-1), 'legs')]
    P.append(remat(B.hips(), 'legs'))
    P.append(remat(TB.coat(), 'long') if KIND == 'mask' else tunic(quilt=out))
    with tables(SL_R=wider(B.SL_R, [1., 1.06, 1.15, 1.18, 1.18, 1.16, 1.08, 1.0, 1.] if out else [1., 1.04, 1.10, 1.12, 1.12, 1.16, 1.22, 1.30, 1.45])):
        import cv_wear
        B.SURF['top'] = SURF['coat']
        q = remat(cv_wear.sew(B.sleeve(1)), 'sleeve')                   # its head drawn down onto the shoulder
        P += [q, mirror(q, 'sleeve_r')]
    P += B.glove(1) + B.glove(-1) + B.boot(1) + B.boot(-1)
    if out:
        # wound strips on the shins over the boots, and on the forearms
        p = Part('shinwrap', 'Cloth', 'strip', 'B', 1.15)
        surface(p, wound(B.SURF['boot'], 9.5, .0042, .0050), 0, 22, us=np.linspace(.015, .66, 39), cap0=.003, cap1=.003)
        skin(p, None, 'calf_l')
        P += [p, mirror(p, 'shinwrap_r')]
        p = Part('armwrap', 'Cloth', 'strip', 'B', 1.15)
        S_ = Loft(B.SL_C, B.SL_R, 2.1, x=(0, -1, 0), y=unit(v3(.72, 0, .69)))
        surface(p, wound(S_, 16, .0040, .0080), 0, 20, us=np.linspace(.60, .93, 34), cap0=.003, cap1=.003)
        skin(p, None, 'lowerarm_l')
        P += [p, mirror(p, 'armwrap_r')]
        P += [face('wrap'), cowl()] + [q for q in B.scarf() if q.name in ('scarf_tail', 'scarf_1')]
    if KIND == 'raider':
        P += rag(.56, .34) + turban()
    if KIND == 'chief':
        P += rag(1.0, .22, 'long') + rag(.42, .40, 'main', 1.055, 'apron')
    if KIND == 'tough':
        P += [face('skin'), crop(), kerchief(), remat(collar(), 'main'), waistcoat()] + cap()
    if KIND == 'mask':
        P += [remat(q, 'long') for q in skirts()] + [remat(collar(), 'long'), face('skin'), crop()] + sash() + hat()
    for p in P:
        p.done()
        p.P0 = p.V.copy()
    return P
