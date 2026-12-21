"""Avocet: clothes. Trousers, flight jacket with padded shoulders, scarf, coat tails, gloves with fingers, boots.
Everything is a surface with folds laid where cloth gathers: crotch, knee, elbow, above the boot and under the belt"""
from ck import *
import av_rig as R_
from av_rig import J, HX, PALM, ACR, hp

_B = None
FA = 1.75                       # strength of the drawn folds
SURF = {}                       # finished surfaces by name, for the gear that sits on them


class Fold(Fold):
    def add(self, pts, w, a, side=1, sharp=1.1, valley=.60):
        return super().add(pts, w, a * FA, side, sharp, valley)


def BN():
    global _B
    if _B is None:
        _B = R_.segs()
    return _B


def side(x, s):
    return np.asarray(x, float) * [s, 1, 1]


class Add(Surf):
    """a surface moved by a function of where it is"""

    def __init__(self, base, f):
        self.b, self.f, self.sgn = base, f, base.sgn

    def P(self, u, v):
        p = self.b.P(u, v)
        return p + self.f(p)

    def N(self, u, v):
        return Disp.N(self, u, v)


def fix_out(S_, inside):
    """make the sign of a surface point away from a point inside it"""
    p, n = S_.P(np.array([.5]), np.array([.2])), S_.N(np.array([.5]), np.array([.2]))
    if np.dot((p - np.asarray(inside))[0], n[0]) < 0:
        S_.sgn *= -1
    return S_


# ------------------------------------------------------------------ trousers
# v: 0 outside of the leg, .25 front, .5 inside, .75 back (left leg)
LEG_C = [(.074, .012, .990), (.082, .010, .900), (.094, .008, .800), (.102, .000, .640), (.106, -.010, .500), (.109, .002, .400), (.112, .014, .310), (.113, .018, .262)]
LEG_R = [(.083, .070, .100, .098), (.100, .080, .104, .122), (.096, .078, .096, .112), (.082, .072, .084, .090), (.074, .066, .080, .074), (.078, .070, .076, .092), (.082, .074, .076, .090), (.058, .054, .056, .068)]


def leg(s):
    L = Loft(LEG_C, LEG_R, [2.1, 2.15, 2.1, 2.1, 2.15, 2.1, 2.1, 2.1], x=(1, 0, 0), y=(0, -1, 0))
    f = Fold(.75, .50)
    # drag lines from the crotch
    f.add([(.10, .52), (.16, .40), (.24, .26)], .012, .0065, 1)
    f.add([(.15, .55), (.23, .42), (.33, .30)], .011, .0055, 1)
    f.add([(.12, .60), (.20, .72), (.30, .84)], .013, .0065, -1)
    f.add([(.20, .56), (.30, .70), (.38, .78)], .011, .0050, -1)
    # hip
    f.add([(.04, .98), (.12, 1.04), (.20, 1.16)], .012, .0045, 1)
    # long soft fold down the outside
    f.add([(.22, .02), (.40, .05), (.60, .01)], .016, .0050, 1)
    f.add([(.30, .20), (.46, .17), (.58, .22)], .013, .0040, -1)
    # back of the knee
    for k, (u, a) in enumerate(((.590, .0070), (.635, .0085), (.685, .0065))):
        f.add([(u + .020, .56), (u - .006, .70), (u + .004, .80), (u + .026, .95)], .0095, a, 1 if k % 2 else -1)
    f.add([(.60, .44), (.645, .34), (.63, .24)], .010, .0040, 1)
    # cloth piled on the top of the boot
    for k, (u, a, v0) in enumerate(((.780, .0070, .05), (.826, .0085, .35), (.868, .0090, .70), (.905, .0080, .20), (.938, .0060, .52))):
        f.add([(u - .010, v0), (u + .010, v0 + .16), (u - .004, v0 + .34), (u + .012, v0 + .52)], .0090, a, 1 if k % 2 else -1, 1.15)

    def h(u, v):
        d = f(u, v)
        seam = np.minimum(np.abs((v % 1) - .0), np.abs((v % 1) - 1))
        d = d + .0012 * np.exp(-(seam * .5 / .0035) ** 4) * sm(.0, .05, u)                       # outer seam
        knee = sm(.50, .515, u) * sm(.715, .70, u) * sm(.055, .075, v) * sm(.445, .425, v)         # knee patch
        d = d + .0026 * knee
        d = d + .0075 * sm(.30, .48, u) * sm(.95, .80, u)                                         # ease
        return d
    D = Disp(L, h)
    SURF['leg'] = D
    p = Part('leg', 'Cloth', 'trouser', 'B', 1.)
    us = [0, .04, .085, .13, .18, .23, .29, .36, .43, .49, .53, .565, .595, .62, .645, .67, .70, .74, .775, .80, .825, .85, .872, .893, .914, .935, .955, .978, 1.]
    surface(p, D, 0, 22, us=us)
    skin(p, BN(), ['pelvis', 'thigh_l', 'calf_l'], 6., scale=dict(pelvis=1.25))
    p.W = leg_w(p.V)
    return p if s > 0 else mirror(p, 'leg_r')


def leg_w(V):
    """pelvis fades out below the hip joint, the calf does not pull above the knee"""
    z = V[:, 2]
    a, c = sm(.80, .97, z) * np.where(V[:, 1] > 0, 1, .9), sm(.565, .415, z)
    return dict(pelvis=a, thigh_l=np.clip(1 - a - c, 0, 1), calf_l=c)


def hips():
    """the seat: one closed piece from the waist to the crotch"""
    C_ = [(0, .008, 1.060), (0, .008, 1.015), (0, .010, .960), (0, .012, .905), (0, .014, .866), (0, .014, .846)]
    R__ = [(.128, .128, .098, .098), (.140, .140, .104, .108), (.163, .163, .109, .126), (.168, .168, .104, .130), (.130, .130, .078, .100), (.060, .060, .040, .050)]
    L = Loft(C_, R__, [2.2, 2.2, 2.3, 2.3, 2.2, 2.0], x=(1, 0, 0), y=(0, -1, 0))
    f = Fold(.22, .95)
    for v0 in (.17, .33):
        f.add([(.25, v0 + (.02 if v0 < .25 else -.02)), (.50, v0 + (.035 if v0 < .25 else -.035)), (.85, .25)], .012, .0045, 1 if v0 < .25 else -1)
    for v0 in (.68, .82):
        f.add([(.35, v0), (.60, (v0 + .75) / 2), (.92, .75)], .014, .0040, -1 if v0 < .75 else 1)
    D = Disp(L, lambda u, v: f(u, v) + .0016 * np.exp(-((v - .25) * .95 / .012) ** 4) * sm(.9, .6, u) - .004 * np.exp(-((v - .75) * .95 / .012) ** 2) * sm(.3, .7, u))
    p = Part('hips', 'Cloth', 'trouser', 'B', 1.)
    surface(p, D, 0, 32, us=[0, .18, .34, .48, .60, .70, .79, .87, .94, 1.], cap1=.010)
    skin(p, BN(), ['pelvis', 'thigh_l', 'thigh_r'], 6.)
    z = p.V[:, 2]
    k = sm(.95, .86, z) * .55 * sm(.02, .12, np.abs(p.V[:, 0]))
    p.W = dict(pelvis=1 - k, thigh_l=k * (p.V[:, 0] > 0), thigh_r=k * (p.V[:, 0] <= 0))
    return p


# ------------------------------------------------------------------ jacket
TOR_C = [(0, .008, 1.005), (0, .010, 1.040), (0, .012, 1.090), (0, .016, 1.150), (0, .018, 1.215), (0, .020, 1.285), (0, .022, 1.340), (0, .022, 1.385), (0, .020, 1.418), (0, .018, 1.440)]
#            left, right, front, back
TOR_R = [(.134, .134, .104, .108), (.138, .138, .109, .112), (.120, .120, .106, .104), (.126, .126, .116, .104), (.144, .144, .132, .110), (.160, .160, .134, .116), (.158, .158, .120, .114), (.128, .128, .096, .098), (.085, .085, .074, .076), (.064, .064, .064, .062)]


def torso_base():
    return Loft(TOR_C, TOR_R, [2.3, 2.25, 2.25, 2.3, 2.35, 2.45, 2.5, 2.4, 2.2, 2.1], x=(1, 0, 0), y=(0, -1, 0))


TORSO = torso_base()


def close_line(u):
    """the closure runs aslant: right of the middle at the hem, towards the left shoulder at the top (v = .25 is the middle of the front)"""
    return .285 - .115 * np.clip(u, 0, 1) ** 1.2


def jacket():
    f = Fold(.46, .88)
    # blouse over the belt
    for v0 in np.linspace(0, 1, 11)[:-1]:
        k = int(round(v0 * 10))
        f.add([(.015, v0 + .012 * (k % 3 - 1)), (.085, v0 + .020), (.170 + .03 * (k % 2), v0 + .010 * (-1) ** k)], .0100, .0060 + .0012 * (k % 3), 1 if k % 2 else -1)
    # from the arm pits across chest and back
    for s in (1, -1):
        c = lambda v: .25 + s * v
        f.add([(.66, c(-.205)), (.62, c(-.15)), (.585, c(-.08))], .012, .0058, s)
        f.add([(.58, c(-.215)), (.52, c(-.16)), (.46, c(-.11))], .012, .0052, s)
        f.add([(.45, c(-.225)), (.40, c(-.15)), (.35, c(-.05))], .013, .0042, s)
        b = lambda v: .75 + s * v
        f.add([(.70, b(-.19)), (.62, b(-.12)), (.56, b(-.05))], .014, .0055, -s)
        f.add([(.56, b(-.20)), (.49, b(-.13)), (.43, b(-.04))], .013, .0045, -s)

    def h(u, v):
        d = f(u, v) * sm(.985, .86, u)
        d = d + .0120 * np.exp(-((u - .115) / .075) ** 2)                                           # blouse
        # overlapping front: a step along the closure with a stitched rib beside it
        x = (v - close_line(u)) * .88
        d = d + .0038 * sm(-.0025, .0025, x) * sm(.075, .060, x) * sm(.97, .93, u) + .0016 * np.exp(-((x - .009) / .0030) ** 4) * sm(.97, .93, u)
        # yoke seam and princess seams
        for v0 in (.085, .415, .60, .90):
            d = d - .0022 * np.exp(-((v - v0 - .012 * np.sin(u * 4)) * .88 / .0032) ** 2) * sm(.02, .12, u) * sm(.80, .72, u)
        return d * sm(.03, .10, u) - .0130 * sm(.075, .0, u)
    D = Disp(TORSO, h)
    SURF['jacket'] = D
    p = Part('jacket', 'Cloth', 'jacket', 'B', 1.15)
    us = [0, .03, .06, .09, .12, .155, .20, .25, .30, .36, .42, .48, .54, .60, .66, .72, .78, .83, .88, .93, .97, 1.]
    surface(p, D, 0, 40, us=us)
    p.V = p.done().V
    skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    arm_share(p)
    p.D = D
    return p


def skin_z(p, stops):
    z = p.done().V[:, 2]
    s, acc = [q[0] for q in stops], {}
    for i, (q, b) in enumerate(stops):
        y = np.zeros(len(s))
        y[i] = 1
        acc[b] = acc.get(b, 0) + np.interp(z, s, y)
    p.W = acc
    return p


def arm_share(p, k=1.):
    """the shoulder girdle and the arm pull on the cloth over them"""
    V = p.V
    for s, S in ((1, 'l'), (-1, 'r')):
        x = V[:, 0] * s
        a = sm(.075, .150, x) * sm(1.20, 1.34, V[:, 2]) * .70 * k
        b = sm(.135, .185, x) * sm(1.18, 1.30, V[:, 2]) * .40 * k
        for q in p.W:
            p.W[q] = p.W[q] * (1 - a) * (1 - b)
        p.W['clavicle_' + S] = p.W.get('clavicle_' + S, 0) * 1. + a * (1 - b)
        p.W['upperarm_' + S] = p.W.get('upperarm_' + S, 0) * 1. + b


# v: 0 front, .25 top/outside, .5 back, .75 under the arm (left sleeve)
ARM_DIR = unit(J['lowerarm'] - J['upperarm'])
SL_C = [(.112, .018, 1.388), (.158, .016, 1.366), (.205, .018, 1.318), (.262, .022, 1.254), (.312, .026, 1.198), (.340, .026, 1.166), (.376, .018, 1.130), (.420, .008, 1.084), (.452, .001, 1.048)]
SL_R = [(.058, .060, .040, .078), (.066, .070, .050, .082), (.067, .070, .058, .064), (.060, .060, .057, .054), (.056, .058, .053, .052), (.055, .060, .056, .052), (.054, .056, .053, .054), (.050, .050, .049, .051), (.036, .036, .036, .036)]


def sleeve(s):
    L = Loft(SL_C, SL_R, 2.1, x=(0, -1, 0), y=unit(v3(.72, 0, .69)))
    f = Fold(.48, .38)
    # puckers of the sleeve head
    for v0 in (.06, .16, .26, .36, .46):
        f.add([(.085, v0), (.15, v0 + .006), (.225, v0 + .012 * (1 if v0 < .25 else -1))], .0085, .0048, 1 if v0 < .25 else -1)
    # hanging folds from the arm pit
    f.add([(.14, .78), (.22, .92), (.32, 1.06)], .012, .0065, 1)
    f.add([(.16, .70), (.25, .58), (.36, .44)], .012, .0065, -1)
    f.add([(.26, .80), (.36, .95), (.45, 1.08)], .011, .0055, 1)
    f.add([(.30, .70), (.40, .56), (.48, .46)], .011, .0050, -1)
    # bend of the elbow (inside is the front of the arm, v about 0)
    for k, (u, a) in enumerate(((.515, .0070), (.560, .0095), (.605, .0090), (.650, .0065))):
        f.add([(u - .020, .78), (u + .006, .92), (u, 1.04), (u - .018, 1.20)], .0085, a, 1 if k % 2 else -1, 1.1)
    f.add([(.50, .42), (.56, .50), (.62, .44)], .010, .0045, 1)
    # gathered above the cuff
    for k, (u, a, v0) in enumerate(((.755, .0065, .1), (.805, .0080, .5), (.855, .0085, .85), (.900, .0070, .3), (.938, .0050, .65))):
        f.add([(u - .012, v0), (u + .012, v0 + .17), (u - .004, v0 + .34), (u + .012, v0 + .50)], .0080, a, 1 if k % 2 else -1, 1.1)

    def h(u, v):
        d = f(u, v)
        d = d + .0015 * np.exp(-((u - .10) / .085) ** 2) * np.clip(np.sin(TAU * v), 0, 1)                # the big 1980s shoulder
        d = d - .0030 * np.exp(-((u - .075) * .48 / .0035) ** 2)                                          # seam of the sleeve head
        return d
    D = Disp(L, h)
    SURF['sleeve'] = D
    p = Part('sleeve', 'Cloth', 'jacket', 'B', 1.15)
    us = [0, .04, .07, .10, .14, .185, .23, .28, .34, .40, .455, .495, .525, .553, .58, .607, .635, .665, .70, .735, .765, .79, .815, .84, .865, .89, .915, .94, .97, 1.]
    surface(p, D, 0, 18, us=us)
    skin(p, BN(), ['clavicle_l', 'upperarm_l', 'lowerarm_l'], 6.)
    q = (p.V - J['upperarm']) @ ARM_DIR / np.linalg.norm(J['lowerarm'] - J['upperarm'])
    a = sm(.22, -.22, q)
    c = sm(.80, 1.18, q)
    p.W = dict(clavicle_l=a * .75, spine_03=a * .25, upperarm_l=np.clip(1 - a - c, 0, 1), lowerarm_l=c)
    return p if s > 0 else mirror(p, 'sleeve_r')


def mantle():
    """ivory yoke: a short stiff cape that carries the shoulder line, deep point at the back, split at the closure"""
    C_ = [(0, .018, 1.452), (0, .020, 1.428), (0, .020, 1.424), (0, .020, 1.404), (0, .019, 1.356), (0, .018, 1.304)]
    R__ = [(.066, .066, .068, .066), (.092, .092, .084, .084), (.150, .150, .108, .110), (.206, .206, .126, .126), (.240, .240, .140, .138), (.252, .252, .146, .142)]
    L = Loft(C_, R__, [2.1, 2.1, 2.2, 2.25, 2.3, 2.35], x=(1, 0, 0), y=(0, -1, 0))

    class Cut(Surf):
        sgn = L.sgn

        def edge(self, v):
            """where the lower edge runs: points front and back, short over the arms"""
            d = lambda c: np.abs((v - c + .5) % 1 - .5)
            return .80 + .20 * np.clip(1 - d(.75) / .17, 0, 1) + .10 * np.clip(1 - d(.31) / .10, 0, 1) + .02 * np.clip(1 - d(.14) / .10, 0, 1)

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            w = .262 + v * 1.030                                                  # starts and ends at the closure
            k = u * self.edge(w % 1)
            p = L.P(k, w)
            n = L.N(k.ravel(), w.ravel()).reshape(p.shape)
            wave = .0035 * np.sin(w * TAU * 5 + .7) * sm(.45, 1, u)
            return p + n * (.007 + .0065 * sm(.80, 1., v) + wave)[..., None]

        N = Disp.N
    p = Part('mantle', 'Cloth', 'ivory', 'B', 1.2)
    panel(p, fix_out(Cut(), (0, .02, 1.36)), 0, 40, t=.0055, us=[0, .10, .22, .36, .50, .64, .77, .88, .95, 1.], hem=.0016)
    skin(p, None, 'spine_03')
    arm_share(p, .9)
    return p


# ------------------------------------------------------------------ scarf
class Roll(Surf):
    """a cloth tube wound round the neck, with deep folds along it"""
    sgn = 1

    def __init__(self, pts, r, seed, tw=1.4, fold=.22):
        self.c = Crv(np.asarray(list(pts) + [pts[0]]) if np.linalg.norm(np.subtract(pts[0], pts[-1])) < .2 and False else pts)
        self.r = Crv(r, None, True)
        self.arcs, self.seed, self.tw, self.fold = self.c.arc(), seed, tw, fold
        u, v = np.array([.5]), np.array([.2])
        n = Surf.N(self, u, v)
        t = np.interp(.5, *self.arcs)
        if np.dot((self.P(u, v)[0] - self.c(np.array([t]))[0]), n[0]) < 0:
            self.sgn = -1

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        t = np.interp(u, *self.arcs)
        c, T_ = self.c(t), unit(self.c.d(t))
        up = v3(0, 0, 1)
        x = unit(np.cross(T_, up))
        y = np.cross(x, T_)
        a = v * TAU + self.tw * np.sin(u * 5 + self.seed)
        rr = self.r(np.clip(u, 0, 1))
        k = 1 + self.fold * (np.abs(np.sin(a * 2.5 + 3 * np.sin(u * 4 + self.seed))) ** .7 - .62) + .06 * np.sin(u * 31 + 3 * a + self.seed) + .05 * np.sin(u * 17 - 2 * a)
        return c + x * (np.cos(v * TAU) * rr[..., 0] * k)[..., None] + y * (np.sin(v * TAU) * rr[..., 1] * k)[..., None]


def scarf():
    P = []

    def loop(name, rx, ryf, ryb, zf, zb, r, seed, a0=0., lap=1.0, dx=0.):
        a = np.linspace(0, TAU * lap, int(13 * lap) + 1) + a0
        c, s = np.cos(a), np.sin(a)                           # a = 0 is the front
        pts = np.stack([s * rx + dx * np.clip(c, 0, 1), .014 - np.where(c > 0, c * ryf, c * ryb), zf + (zb - zf) * (1 - c) / 2 + .004 * np.sin(a * 2 + seed)], 1)
        pts = np.where(np.arange(len(pts))[:, None] == len(pts) - 1, pts[0], pts) if lap == 1 else pts
        rr = [(r[0] * (1 + .12 * np.sin(k * 1.7 + seed)), r[1] * (1 + .14 * np.sin(k * 2.3 + seed * 2))) for k in range(8)]
        rr[-1] = rr[0]
        S_ = Roll(pts, rr, seed)
        p = Part(name, 'Cloth', 'scarf', 'B', 1.2)
        surface(p, S_, 44, 12)
        skin_ring(p)
        P.append(p)
    loop('scarf_1', .080, .076, .070, 1.424, 1.446, (.022, .026), 1.3, a0=pi)
    loop('scarf_2', .092, .096, .080, 1.398, 1.432, (.023, .025), 4.1, a0=pi, dx=-.012)
    # the end that hangs over the front, tucked under the mantle's closing
    q = [(-.030, -.082, 1.446), (-.034, -.130, 1.416), (-.030, -.152, 1.355), (-.026, -.160, 1.295), (-.022, -.160, 1.245)]
    f_ = Strip(q, [.020, .030, .040, .046, .050], (1, -.15, 0), 5.2, .008)
    p = Part('scarf_end', 'Cloth', 'scarf', 'B', 1.2)
    panel(p, f_, 12, 10, t=.004, hem=.0012)
    skin(p, None, 'spine_03')
    P.append(p)
    # the long tail that flies behind
    q = [(-.026, .086, 1.462), (-.042, .124, 1.450), (-.062, .166, 1.385), (-.080, .192, 1.270), (-.090, .215, 1.130), (-.096, .232, .980), (-.100, .244, .830)]
    f_ = Strip(q, [.022, .034, .046, .054, .060, .066, .070], (1, .25, 0), 2.2, .014)
    p = Part('scarf_tail', 'Cloth', 'scarf', 'B', 1.1)
    panel(p, f_, 26, 12, t=.004, hem=.0012)
    skin_u(p, [(0, 'spine_03'), (.08, 'spine_03'), (.26, 'scarf_01'), (.46, 'scarf_02'), (.68, 'scarf_03'), (.86, 'scarf_04'), (1, 'scarf_04')])
    P.append(p)
    return P


def skin_ring(p):
    p.done()
    z = p.V[:, 2]
    a = sm(1.415, 1.475, z) * .55
    p.W = dict(spine_03=1 - a, neck_01=a)
    return p


class Strip(Surf):
    """hanging cloth: a centre line, half widths, a width direction and folds that deepen downwards"""
    sgn = 1

    def __init__(self, pts, w, x, seed, amp, n=3.2, point=0., out=None):
        self.c, self.w, self.x, self.seed, self.amp, self.n, self.pt = Crv(pts), Crv(w, None, True), unit(v3(*x)), seed, amp, n, point
        self.arcs = self.c.arc()
        self.out = out

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        t = np.interp(np.clip(u, 0, 1), *self.arcs)
        c, T_ = self.c(t), unit(self.c.d(t))
        n = unit(np.cross(self.x, T_))
        a = v * 2 - 1
        w = self.w(np.clip(u, 0, 1))
        w = w[..., 0] if w.ndim > u.ndim else w
        ph = a * self.n * 1.6 + self.seed + .6 * np.sin(u * 2.3 + self.seed)
        z = np.sign(np.sin(ph)) * np.abs(np.sin(ph)) ** .75
        g = self.amp * (z + .35 * np.sin(2.3 * ph + 1)) * (.25 + .75 * u)
        pull = 1 - .10 * (1 - np.cos(ph)) * .5
        p = c + self.x * (a * w * pull)[..., None] + n * g[..., None]
        return p + T_ * ((1 - np.abs(a)) * self.pt * sm(.5, 1, u))[..., None]

    N = Disp.N


# ------------------------------------------------------------------ coat tails and the front panel
def tails():
    P = []
    for s, L in ((1, 0), (-1, 1)):
        q = [(s * .062, .120, .984), (s * .066, .146, .930), (s * .070, .158, .800), (s * .080, .166, .620), (s * .088, .178, .450), (s * .094, .190, .350)]
        if s < 0:
            q = q[:4] + [(-.084, .176, .520)]
        w = [.066, .078, .090, .100, .108, .112][:len(q)]
        S_ = Strip(q, w, (1, -.28 * s, 0), 1.2 + 2.6 * L, .016, 3.4, point=.07)
        # wrapped round the hip
        B = Add(S_, lambda p, s=s: np.stack([0 * p[..., 0], -1.2 * np.clip(s * p[..., 0] - .088, 0, 1) ** 1.35 * sm(.45, .95, p[..., 2]), 0 * p[..., 0]], -1))
        B.sgn = 1
        p = Part('tail_' + 'lr'[L], 'Cloth', 'blue', 'B', 1.)
        panel(p, fix_out(B, (s * .07, 0, .75)), 20, 14, t=.005, hem=.0016)
        nm = 'tail_' + 'lr'[L]
        skin_u(p, [(0, 'pelvis'), (.10, 'pelvis'), (.30, nm + '_01'), (.60, nm + '_02'), (.92, nm + '_03'), (1, nm + '_03')])
        P.append(p)
    q = [(.018, -.110, .988), (.021, -.124, .950), (.024, -.124, .860), (.028, -.120, .720), (.030, -.126, .590)]
    S_ = Strip(q, [.050, .054, .058, .062, .066], (1, 0, 0), .6, .010, 2.6, point=.045)
    p = Part('tabard', 'Cloth', 'blue', 'B', 1.1)
    panel(p, fix_out(S_, (0, 0, .8)), 16, 10, t=.005, hem=.0016)
    skin_u(p, [(0, 'pelvis'), (.12, 'pelvis'), (.34, 'tabard_01'), (.64, 'tabard_02'), (.94, 'tabard_03'), (1, 'tabard_03')])
    P.append(p)
    return P


# ------------------------------------------------------------------ gloves
def glove(s):
    P = []
    # the palm: from the wrist to the knuckles, v 0 thumb side, .25 back of the hand, .5 little finger side, .75 palm
    C_ = [hp(-.030, .001, .001), hp(-.006, .001, .001), hp(.018, .004, .001), hp(.046, .004, .000), hp(.072, .002, -.002), hp(.090, .001, -.002), hp(.0985, .000, .000)]
    R__ = [(.0300, .0280, .0240, .0230), (.0300, .0280, .0220, .0220), (.0345, .0330, .0200, .0245), (.0390, .0380, .0180, .0230), (.0400, .0385, .0170, .0180), (.0375, .0365, .0140, .0135), (.0300, .0300, .0070, .0070)]
    L = Loft(C_, R__, [2.1, 2.2, 2.4, 2.6, 2.7, 2.6, 2.4], x=ACR, y=-PALM)
    f = Fold(.13, .20)
    f.add([(.10, .02), (.16, .20), (.13, .40)], .0050, .0016, 1)
    f.add([(.22, .55), (.28, .75), (.24, .92)], .0060, .0020, 1)

    def h(u, v):
        d = f(u, v)
        x = np.where(True, u, u)
        # three darts on the back, knuckle pads
        for v0 in (.17, .25, .33):
            d = d + .0012 * np.exp(-((v - v0) * .20 / .0022) ** 2) * sm(.25, .35, x) * sm(.72, .62, x)
        for v0 in (.135, .215, .295, .375):
            d = d + .0034 * np.exp(-((v - v0) * .20 / .0075) ** 2 - ((x - .84) * .13 / .0085) ** 2)
        return d
    p = Part('palm', 'Cloth', 'glove', 'B', 1.5)
    surface(p, Disp(L, h), 0, 18, us=[0, .12, .25, .38, .50, .62, .72, .80, .87, .94, 1.], cap1=.004)
    skin(p, BN(), ['hand_l'], 4.) if False else skin(p, None, 'hand_l')
    P.append(p)
    for n, (k, l, sp, curl, r) in list(R_.FINGERS.items()) + [('thumb', (None, None, None, None, .0112))]:
        q = R_.thumb() if n == 'thumb' else R_.finger(n)
        d0 = unit(q[1] - q[0])
        pts = [q[0] - d0 * .014, q[0], (q[0] * .45 + q[1] * .55), q[1], (q[1] + q[2]) / 2, q[2], q[2] * .40 + q[3] * .60, q[3] - unit(q[3] - q[2]) * r * .55]
        rr = [r * 1.10, r * 1.12, r * 1.00, r * 1.06, r * .95, r * 1.00, r * .92, r * .74]
        if n == 'thumb':
            rr[0], rr[1] = r * 1.45, r * 1.42
        L = Loft(pts, [(a, a, a * .94, a * .94) for a in rr], 2.1, x=ACR if n != 'thumb' else unit(ACR * .3 - PALM), y=None)
        tot = L.arcs[1] if False else None
        c = Crv(pts)
        ts, ss = c.arc()
        at = lambda i: float(np.interp(np.interp(i / 7, np.linspace(0, 1, 8), c.t), ts, ss)) if False else None
        # joints along the arc length
        seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.asarray(pts), axis=0), axis=1))])
        seg /= seg[-1]
        j1, j2 = seg[3], seg[5]

        def h(u, v, j1=j1, j2=j2, LL=np.linalg.norm(np.diff(np.asarray(pts), axis=0), axis=1).sum()):
            e = 0
            for j in (j1, j2):
                for o in (-.0042, 0, .0042):
                    e = e - .0007 * np.exp(-(((u - j) * LL - o) / .0011) ** 2)
            return e + .0006 * np.exp(-(((u - (1 - .012 / LL)) * LL) / .0012) ** 2)
        us = [0, .10, .20, seg[2], j1 - .07, j1 - .025, j1 + .025, j1 + .07, seg[4], j2 - .06, j2 - .02, j2 + .02, j2 + .06, seg[6], 1.]
        p = Part(f'{n}', 'Cloth', 'glove', 'B', 1.5)
        surface(p, Disp(L, h), 0, 10, us=us, cap1=r * .62)
        w = .045
        skin_u(p, [(0, 'hand_l'), (seg[1] - .02, 'hand_l'), (seg[1] + .07, f'{n}_01_l'), (j1 - w, f'{n}_01_l'), (j1 + w, f'{n}_02_l'), (j2 - w, f'{n}_02_l'), (j2 + w, f'{n}_03_l'), (1, f'{n}_03_l')])
        P.append(p)
    # gauntlet over the sleeve
    a, b = J['hand'] - unit(J['hand'] - J['lowerarm']) * .020, J['hand'] - unit(J['hand'] - J['lowerarm']) * .118
    d = unit(b - a)
    L = Loft([a, a + d * .012, a + d * .040, a + d * .075, a + d * .098], [(.0310, .0290, .0250, .0245), (.0325, .0300, .0270, .0260), (.0400, .0380, .0360, .0350), (.0490, .0470, .0460, .0450), (.0530, .0510, .0500, .0490)], 2.15, x=ACR, y=-PALM)
    f = Fold(.10, .28)
    f.add([(.10, .10), (.22, .25), (.14, .42)], .006, .0026, 1)
    f.add([(.20, .60), (.32, .76), (.24, .95)], .007, .0028, 1)
    SURF['gauntlet'] = L
    p = Part('gauntlet', 'Cloth', 'glove', 'B', 1.3)
    surface(p, Disp(L, f), 0, 18, us=[0, .10, .20, .32, .46, .62, .78, .90, 1.])
    ring_band(p, L, .90, 1.0, 1, 22, .0030, 'glove')
    ring_band(p, L, .02, .16, 1, 18, .0032, 'strap')
    skin(p, BN(), ['lowerarm_l', 'hand_l'], 6.)
    q = (p.V - J['hand']) @ HX
    k = sm(-.030, .004, q)
    p.W = dict(lowerarm_l=1 - k, hand_l=k)
    P.append(p)
    if s < 0:
        P = [mirror(q, q.name + '_r') for q in P]
    return P


# ------------------------------------------------------------------ boots
def boot(s):
    P = []
    # shaft from the top down to the ankle; v 0 outside, .25 front, .5 inside, .75 back
    C_ = [(.113, .020, .318), (.113, .020, .280), (.113, .024, .220), (.113, .028, .160), (.114, .026, .112), (.115, .018, .075), (.116, .010, .045)]
    R__ = [(.066, .064, .064, .074), (.062, .060, .060, .072), (.055, .053, .054, .064), (.046, .045, .050, .054), (.043, .042, .054, .052), (.045, .043, .070, .056), (.047, .044, .078, .058)]
    L = Loft(C_, R__, [2.15, 2.15, 2.1, 2.1, 2.2, 2.3, 2.4], x=(1, 0, 0), y=(0, -1, 0))
    f = Fold(.28, .36)
    for k, (u, a) in enumerate(((.52, .0045), (.60, .0058), (.68, .0062), (.755, .0050))):
        f.add([(u - .015, .02 + .05 * k), (u + .015, .20), (u - .006, .38 - .02 * k), (u + .010, .56)], .0085, a, 1 if k % 2 else -1, 1.15)
        f.add([(u - .010, .60), (u + .018, .76), (u - .010, .95)], .0085, a * .7, -1 if k % 2 else 1, 1.15)
    SURF['boot'] = L
    p = Part('boot', 'Cloth', 'leather', 'B', 1.15)
    surface(p, Disp(L, lambda u, v: f(u, v) + .0020 * np.exp(-((v - .75) * .36 / .006) ** 4)), 0, 20, us=[0, .06, .14, .24, .34, .43, .49, .53, .57, .61, .65, .69, .73, .77, .82, .88, .94, 1.])
    ring_band(p, L, .0, .07, 1, 22, .0045, 'leather')
    # foot: rings from the heel to the toe, v 0 outside, .25 up
    C_ = [(.112, .094, .048), (.112, .0905, .048), (.112, .083, .049), (.112, .070, .050), (.113, .040, .052), (.115, .000, .056), (.118, -.045, .054), (.122, -.090, .046), (.125, -.130, .042), (.126, -.152, .039), (.126, -.166, .036), (.126, -.1745, .034), (.126, -.1785, .033)]
    R__ = [(.006, .006, .007, .006), (.017, .017, .020, .017), (.028, .027, .032, .027), (.035, .034, .044, .032), (.038, .036, .062, .034), (.039, .037, .066, .038), (.043, .040, .050, .036), (.049, .045, .038, .028), (.048, .043, .033, .024), (.041, .037, .029, .022), (.031, .028, .023, .018), (.019, .017, .015, .012), (.007, .006, .006, .005)]
    F_ = Loft(C_, R__, [2.1, 2.1, 2.2, 2.3, 2.5, 2.5, 2.6, 2.7, 2.7, 2.6, 2.4, 2.2, 2.1], x=(1, 0, 0), y=(0, 0, 1))
    SURF['foot'] = F_
    f2 = Fold(.28, .28)
    f2.add([(.50, .04), (.535, .25), (.50, .46)], .008, .0040, 1)
    f2.add([(.57, .03), (.605, .25), (.57, .47)], .008, .0036, -1)
    surface(p, Disp(F_, f2), 0, 18, us=[0, .05, .12, .22, .34, .44, .50, .55, .60, .66, .74, .82, .88, .93, .965, .985, 1.], cap0=-1, cap1=-1)
    weights_foot(p)
    P.append(p)
    # sole with a heel block: outline swept down
    o = [(-.180, .000, .020), (-.168, .030, .030), (-.130, .046, .048), (-.085, .046, .050), (-.030, .036, .040), (.020, .034, .037), (.060, .036, .038), (.086, .024, .024), (.095, .000, .000)]
    Y = np.array([q[0] for q in o])
    xc = np.interp(Y, [-.18, -.09, 0, .09], [.126, .122, .115, .112])
    up = np.array([q[2] for q in o])
    lo = np.array([q[1] for q in o])
    ring = [(xc[i] + up[i], Y[i]) for i in range(len(o))] + [(xc[i] - lo[i] * .94, Y[i]) for i in range(len(o) - 2, 0, -1)]
    rc = Crv(np.asarray(ring + [ring[0]]))

    class Sole(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            q = rc(v)
            c = np.array([.118, -.04])
            toe = .012 * sm(-.12, -.19, q[..., 1])
            heel = sm(.018, .030, q[..., 1])
            top = .0265 + toe * .5
            bot = np.where(True, .0105 * (1 - heel) * sm(-.06, .0, q[..., 1]) * 0 + toe, 0)
            waist = .010 * np.exp(-((q[..., 1] - .012) / .020) ** 2)                          # the arch in front of the heel
            k = np.interp(u, [0, .12, .88, 1], [.955, 1., 1., .955])
            z = top + (bot + waist - top) * np.interp(u, [0, .12, .88, 1], [0, .12, .88, 1])
            xy = c + (q - c) * k[..., None]
            return np.concatenate([xy, z[..., None]], -1)
    so = Sole()
    fix_out(so, (.118, -.04, .013))
    p = Part('sole', 'Cloth', 'rubber', 'B', 1.0)
    surface(p, so, 0, 34, us=[0, .12, .35, .65, .88, 1.], cap0=-1, cap1=-1)
    weights_foot(p)
    P.append(p)
    if s < 0:
        P = [mirror(q, q.name + '_r') for q in P]
    return P


def weights_foot(p):
    p.done()
    y, z = p.V[:, 1], p.V[:, 2]
    c = sm(.070, .150, z)
    t = sm(-.088, -.122, y) * (1 - c)
    p.W = dict(calf_l=c, foot_l=np.clip(1 - c - t, 0, 1), ball_l=t)
    return p


def build():
    P = [leg(1), leg(-1), hips(), jacket(), sleeve(1), sleeve(-1), mantle()] + scarf() + tails() + glove(1) + glove(-1) + boot(1) + boot(-1)
    for p in P:
        p.done()
        p.P0 = p.V.copy()
    return P
