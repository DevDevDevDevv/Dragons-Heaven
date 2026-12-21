"""Avocet: armour and equipment over the clothes. Hard parts sit on patches of the surfaces below them, so they follow the body"""
from ck import *
import av_body as B
import av_rig as R_
from av_rig import J, HX, PALM, ACR
from mechkit import lathe, box, cyl, tube, ring, prism, bolt, rivet, lens, bolts_on


class Wrap(Surf):
    """a plate: a patch of another surface lifted off it. The outline may depend on where you are across the plate"""

    def __init__(self, base, u, v, off, bulge=0., ea=None, eb=None, ridge=0., cor=.0):
        self.b, self.u, self.v, self.off, self.bu, self.ea, self.eb, self.ridge, self.cor = base, u, v, off, bulge, ea, eb, ridge, cor
        self.sgn = base.sgn * np.sign((u[1] - u[0]) * (v[1] - v[0]))

    def uv(self, u, v):
        a = 2 * v - 1
        u0, u1 = self.u
        e0 = u0 + (u1 - u0) * ((self.ea(a) if self.ea else 0) + self.cor * np.abs(a) ** 6)
        e1 = u1 - (u1 - u0) * ((self.eb(a) if self.eb else 0) + self.cor * np.abs(a) ** 6)
        return e0 + (e1 - e0) * u, self.v[0] + (self.v[1] - self.v[0]) * v

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        U, V = self.uv(u, v)
        n = Disp.N(self.b, U.ravel(), V.ravel()).reshape(*u.shape, 3)
        a, c = 2 * v - 1, 2 * u - 1
        h = self.off + self.bu * (1 - a * a) * (1 - c * c) + self.ridge * np.exp(-np.abs(a) / .10)
        return self.b.P(U, V) + n * h[..., None]

    N = Disp.N


def plate(name, S_, nu, nv, t, mat, bones, hem=.0014, dens=1.3):
    p = Part(name, 'Gear', mat, 'B', dens)
    panel(p, S_, nu, nv, t=t, hem=hem)
    return p


def on(S_, u, v, h=0.):
    return S_.frame(u, v, h)


def weld(p, W):
    """rigid: every point takes the weights given"""
    n = len(p.done().V)
    p.W = {b: np.full(n, w) for b, w in W.items()}
    return p


# ------------------------------------------------------------------ left shoulder
def pauldron():
    """three lames over the left shoulder, hung from the yoke by a strap; the unit number is painted on the first"""
    P = []
    ax = unit(J['lowerarm'] - J['upperarm'])
    o = J['upperarm'] + v3(.008, 0, .004)
    out = unit(v3(0, 0, 1) - ax * ax[2])
    L = Loft([o - ax * .050, o - ax * .020, o + ax * .030, o + ax * .090, o + ax * .150, o + ax * .195],
             [(.066, .070, .050, .076), (.082, .086, .074, .076), (.090, .094, .088, .080), (.088, .092, .086, .076), (.084, .088, .082, .070), (.081, .084, .078, .068)], 2.2, x=(0, -1, 0), y=out)
    g = Geo()
    for k, (u0, u1, off, v0, v1) in enumerate(((.02, .56, .0120, -.01, .51), (.46, .76, .0075, .015, .485), (.68, .99, .0035, .035, .465))):
        W = Wrap(L, (u0, u1), (v0, v1), off, .004, eb=lambda a, k=k: (.16 if k == 0 else .12) * np.abs(a) ** 1.6, ea=(lambda a: .30 * np.abs(a) ** 2.2) if k == 0 else None, ridge=.0035 if k == 0 else .0015, cor=.06)
        p = plate('pauldron_%d' % (k + 1), W, 9 if k == 0 else 5, 16, .0042, 'ivory' if k != 1 else 'red', None, hem=.0020)
        weld(p, {0: {'clavicle_l': .45, 'upperarm_l': .55}, 1: {'clavicle_l': .18, 'upperarm_l': .82}, 2: {'upperarm_l': 1.}}[k])
        P.append(p)
        q = Part('pauldron_r%d' % (k + 1), 'Gear', 'bronze', 'B', 1.)
        g = bolts_on(W, [(.80 if k == 0 else .72, .10), (.80 if k == 0 else .72, .90), (.26 if k == 0 else .30, .13), (.26 if k == 0 else .30, .87)], .0030, .0030, 'bronze', rivet)
        q.geo(g)
        q.W = {b: np.full(len(q.done().V), w[0]) for b, w in p.W.items()}
        P.append(q)
    return P


# ------------------------------------------------------------------ left forearm: instruments
def bracer():
    P = []
    S_ = B.SURF['sleeve']
    W = Wrap(S_.b, (.640, .935), (-.02, .52), .0175, .002, ea=lambda a: .14 * (1 - np.abs(a)) * 0 + .10 * np.abs(a) ** 2, eb=lambda a: .08 * np.abs(a) ** 2, cor=.05)
    p = plate('bracer', W, 7, 14, .0040, 'ivory', None, hem=.0018)
    weld(p, {'lowerarm_l': 1.})
    P.append(p)
    q = Part('bracer_set', 'Gear', 'frame', 'B', 1.4)
    g = Geo()
    F = on(W, .46, .46, .006)
    y = F[:3, :3]
    g.add(box(.072, .046, .015, .003, F @ T(0, 0, .002), 'green'))
    g.add(box(.066, .040, .004, .0012, F @ T(0, 0, .0105), 'frame'))
    g.add(lathe([(.0125, 0), (.0150, .001), (.0150, .0060), (.0130, .0072), (.0118, .0052, 'visor'), (.006, .0062), (0, .0064)], 20, F @ T(.016, .0035, .011), 'bronze'))
    g.add(lathe([(.0065, 0), (.0082, .001), (.0082, .0050), (.0068, .0058), (.0060, .0042, 'lens'), (0, .0052)], 14, F @ T(-.008, .0090, .011), 'bronze'))
    for k in range(3):
        g.add(box(.0075, .0075, .004, .0012, F @ T(-.026 + k * .0105, -.0115, .0135), ('red', 'cream', 'cream')[k]))
    g.add(cyl(.0042, 0, .010, .0012, 12, F @ T(-.024, .0090, .011), 'steel'))
    g.add(cyl(.0022, 0, .062, .0006, 8, F @ T(-.036, .019, .004) @ R('Y', 90), 'steel'))
    g.add(cyl(.0032, 0, .010, .0008, 8, F @ T(.026, .019, .004) @ R('Y', 90), 'red'))
    for u in (.12, .84):
        g.add(bolts_on(W, [(u, .12), (u, .88)], .0028, .0030, 'bronze', rivet))
    q.geo(g)
    weld(q, {'lowerarm_l': 1.})
    P.append(q)
    for u in (.685, .885):
        b = Part('bracer_strap', 'Gear', 'strap', 'B', 1.2)
        ring_band(b, Disp(S_.b, lambda a, c: np.full(np.shape(a), .0120)), u - .018, u + .018, 2, 18, .0026, 'strap')
        weld(b, {'lowerarm_l': 1.})
        P.append(b)
    return P


def armband():
    """a red cloth band and buckle on the right upper arm"""
    S_ = B.SURF['sleeve']
    p = Part('armband', 'Gear', 'red', 'B', 1.2)
    ring_band(p, Disp(S_.b, lambda a, c: .0100 + .0012 * np.sin(c * TAU * 4)), .300, .385, 3, 18, .0030, 'red')
    weld(p, {'upperarm_l': 1.})
    return [mirror(p, 'armband_r')]


# ------------------------------------------------------------------ legs
def knee(s):
    P = []
    S_ = B.SURF['leg']
    W = Wrap(S_.b, (.540, .735), (.085, .415), .0150, .010, ea=lambda a: .22 * np.abs(a) ** 1.7, eb=lambda a: .30 * np.abs(a) ** 1.5, ridge=.0025, cor=.04)
    p = plate('knee', W, 8, 12, .0042, 'ivory' if s > 0 else 'red', None, hem=.0020)
    weld(p, {'thigh_l': .45, 'calf_l': .55})
    P.append(p)
    for u in (.585, .690):
        b = Part('knee_strap', 'Gear', 'strap', 'B', 1.2)
        ring_band(b, Disp(S_.b, lambda a, c: np.full(np.shape(a), .0115)), u - .011, u + .011, 2, 20, .0026, 'strap')
        skin(b, B.BN(), ['thigh_l', 'calf_l'], 5.)
        c = sm(.565, .415, b.V[:, 2])
        b.W = dict(thigh_l=1 - c, calf_l=c)
        P.append(b)
    q = Part('knee_rivets', 'Gear', 'bronze', 'B', 1.)
    q.geo(bolts_on(W, [(.45, .07), (.45, .93), (.86, .5)], .0034, .0034, 'bronze', rivet))
    weld(q, {'thigh_l': .45, 'calf_l': .55})
    P.append(q)
    # greave on the boot's shaft and a steel cap on the toe
    W = Wrap(B.SURF['boot'], (.045, .560), (.045, .455), .0065, .005, ea=lambda a: .16 * np.abs(a) ** 2, eb=lambda a: .34 * np.abs(a) ** 1.4, ridge=.0040, cor=.03)
    p = plate('greave', W, 12, 12, .0042, 'ivory', None, hem=.0020)
    weld(p, {'calf_l': 1.})
    P.append(p)
    q = Part('greave_rivets', 'Gear', 'bronze', 'B', 1.)
    g = bolts_on(W, [(.14, .10), (.14, .90), (.52, .08), (.52, .92)], .0032, .0032, 'bronze', rivet)
    for v in (.02, .98):                                             # spring clips at the sides
        for u in (.20, .46):
            F = on(W, u, v, .001)
            g.add(box(.020, .014, .006, .0015, F, 'steel'))
    q.geo(g)
    weld(q, {'calf_l': 1.})
    P.append(q)
    for u in (.145, .345):
        b = Part('greave_strap', 'Gear', 'strap', 'B', 1.2)
        ring_band(b, B.SURF['boot'], u - .022, u + .022, 2, 20, .0040, 'strap')
        weld(b, {'calf_l': 1.})
        P.append(b)
    p = Part('toecap', 'Gear', 'steel', 'B', 1.2)
    F_ = B.SURF['foot']
    surface(p, Disp(F_, lambda a, c: .0030 + .0020 * np.exp(-((a - .765) / .012) ** 4)), 0, 18, us=[.745, .755, .775, .79, .82, .86, .90, .93, .955, .975, .99, 1.], cap1=-1)
    weld(p, {'ball_l': 1.})
    P.append(p)
    # strap over the instep
    b = Part('instep', 'Gear', 'strap', 'B', 1.2)
    ring_band(b, B.SURF['foot'], .400, .470, 2, 10, .0040, 'strap', v0=.0, v1=.5)
    weld(b, {'foot_l': 1.})
    P.append(b)
    q = Part('instep_buckle', 'Gear', 'bronze', 'B', 1.)
    F = on(B.SURF['foot'], .435, .10, .006)
    q.geo(buckle(F @ R('Z', 90), .020, .017))
    weld(q, {'foot_l': 1.})
    P.append(q)
    if s < 0:
        P = [mirror(q, q.name + '_r') for q in P]
    return P


def buckle(F, w, h, t=.0035, mat='bronze'):
    g = Geo()
    for a, b, l, hor in ((0, h / 2, w, 1), (0, -h / 2, w, 1), (w / 2, 0, h, 0), (-w / 2, 0, h, 0)):
        g.add(box(l + t if hor else t, t if hor else l + t, t, t * .3, F @ T(a, b, 0), mat))
    g.add(box(w * .95, t * .7, t * .7, t * .2, F @ T(0, 0, .001), 'steel'))
    return g


# ------------------------------------------------------------------ belts and what hangs on them
def ell(c, rx, ry, tilt=(0, 0), n=2.25):
    """a short tube round the waist: v 0 left, .25 front"""
    up = unit(v3(tilt[0], tilt[1], 1))
    c = v3(*c)
    return Loft([c - up * .5, c, c + up * .5], [(rx, rx, ry[0], ry[1])] * 3, n, x=(1, 0, 0), y=(0, -1, 0))


def pouch(F, w, h, d, mat='canvas', flap='leather', seed=0):
    """a soft pouch with a flap, a strap and a stud; local x along the belt, y up, z out"""
    c = Loft([(0, -h / 2, d * .46), (0, -h * .42, d * .5), (0, 0, d * .56), (0, h * .40, d * .5), (0, h / 2, d * .42)],
             [(w * .40, w * .40, d * .34, d * .34), (w * .50, w * .50, d * .50, d * .46), (w * .52, w * .52, d * .56, d * .50), (w * .49, w * .49, d * .48, d * .46), (w * .42, w * .42, d * .34, d * .36)], 3.4, x=(1, 0, 0), y=(0, 0, 1))
    g = Geo()
    from mechkit import solid, Xf
    g.add(solid(Xf(c, F), 6, 18, .004, mat))
    o = Arch([(0, h * .56, d * .18), (0, h * .585, d * .60), (0, h * .46, d * 1.10), (0, h * .10, d * 1.20), (0, -h * .10, d * 1.17)], (1, 0, 0), [w * .50, w * .52, w * .545, w * .53, w * .36], [d * .05, d * .05, d * .06, d * .06, d * .05], 4., out=(0, 1, .4))
    p = Geo()
    q = Part('x', 'Gear', flap)
    return g, o, (F @ T(0, -h * .06, d * 1.235))


def pouches():
    P = []
    H = WAIST2
    for k, (v, w, h, d, mat, z) in enumerate(((.085, .070, .078, .030, 'canvas', -.024), (.955, .058, .066, .028, 'leather', -.018), (.610, .052, .072, .026, 'leather', -.020))):
        F = H.frame(.5, v, .004)
        n = F[:3, 2]
        up = unit(v3(0, 0, 1) - n * n[2])
        M = frame(F[:3, 3] + v3(0, 0, z), n, np.cross(up, n))
        g, o, stud = pouch(M, w, h, d, mat)
        p = Part('pouch_%d' % k, 'Gear', mat, 'B', 1.2)
        p.geo(g)
        # flap as a bent two-sided sheet
        c = Crv([xf(M, v3(0, h * .50, d * .02)), xf(M, v3(0, h * .56, d * .45)), xf(M, v3(0, h * .50, d * 1.02)), xf(M, v3(0, h * .20, d * 1.14)), xf(M, v3(0, -h * .08, d * 1.13))])

        class Flap(Surf):
            sgn = 1

            def P(self, u, v, c=c, w=w, x=M[:3, 0], n=n, d=d):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                q = c(np.interp(u, *c.arc()[::1]))
                a = 2 * v - 1
                ww = w * .54 * (1 - .22 * sm(.72, 1, u) * 1)
                return q + x * (a * ww)[..., None] - n * (d * .16 * a ** 4 * sm(.1, .5, u))[..., None]
            N = Disp.N
        panel(p, B.fix_out(Flap(), xf(M, v3(0, 0, d * .5))), 8, 8, t=.0030, hem=.0008, mat='leather' if mat == 'canvas' else 'strap')
        p.geo(lathe([(.0060, -.001), (.0060, .0018), (.0038, .0032), (0, .0034)], 12, stud, 'bronze'))
        W = {'pelvis': 1.} if k < 3 else {}
        weld(p, W)
        P.append(p)
    return P


WAIST = ell((0, .009, .9945), .1515, (.1215, .1270))
WAIST2 = ell((0, .012, .952), .1835, (.1345, .1520), tilt=(.17, .03))


def belts():
    P = []
    a = Part('belt', 'Gear', 'belt', 'B', 1.2)
    ring_band(a, WAIST, .478, .522, 2, 44, .0045, 'belt')
    weld(a, {'pelvis': 1.})
    P.append(a)
    b = Part('belt_low', 'Gear', 'strap', 'B', 1.2)
    ring_band(b, WAIST2, .474, .526, 2, 44, .0050, 'strap')
    weld(b, {'pelvis': 1.})
    P.append(b)
    q = Part('buckles', 'Gear', 'bronze', 'B', 1.2)
    g = Geo()
    F = WAIST.frame(.5, .262, .0065)
    F = frame(F[:3, 3], F[:3, 2], (1, 0, 0))
    g.add(box(.062, .046, .008, .003, F, 'bronze'))
    g.add(box(.048, .032, .005, .002, F @ T(0, 0, .005), 'ivory'))
    g.add(lathe([(.0110, 0), (.0110, .0030), (.0085, .0042), (0, .0042)], 16, F @ T(0, 0, .007), 'bronze'))
    for x in (-.026, .026):
        for y in (-.018, .018):
            g.add(rivet(F @ T(x, y, .004), .0022, 'steel'))
    F = WAIST2.frame(.5, .345, .0070)
    F = frame(F[:3, 3], F[:3, 2], np.cross(v3(.17, .03, 1), F[:3, 2]))
    g.add(buckle(F, .034, .038, .005))
    # eyelets and loops along both belts
    for v in (.06, .12, .40, .46, .56, .66, .74, .82, .90):
        f = WAIST.frame(.5, v, .0046)
        g.add(ring(.0022, .0044, -.001, .0016, .0005, 10, f, 'bronze'))
    # flask at the small of the back
    f = WAIST2.frame(.5, .86, .006)
    n = f[:3, 2]
    x = unit(np.cross(v3(0, 0, 1), n))
    M = frame(f[:3, 3] + n * .028 + v3(0, 0, .004) - x * .052, x, v3(0, 0, 1))
    g.add(lathe([(0, 0), (.014, .001), (.0225, .006), (.0245, .014), (.0245, .082, 'frame'), (.0252, .084), (.0252, .090, 'blue'), (.0245, .092), (.0225, .100), (.013, .106, 'bronze'), (.0095, .108), (.0095, .118), (.0070, .121), (0, .121)], 24, M, 'blue'))
    for z in (.026, .070):
        g.add(ring(.0235, .0268, z - .005, z + .005, .0012, 24, M, 'strap'))
        g.add(box(.010, .010, .012, .002, M @ T(0, -.0265 if True else 0, z), 'steel'))
    q.geo(g)
    weld(q, {'pelvis': 1.})
    P.append(q)
    # the free end of the main belt
    S_ = B.Strip([(.030, -.1235, 1.000), (.052, -.126, .992), (.064, -.130, .960), (.070, -.134, .915), (.073, -.135, .880)], [.0105] * 5, (0, 0, 1), 0., .0, 1.)
    c = Crv([(.028, -.1270, 1.000), (.052, -.1290, .990), (.066, -.1320, .958), (.073, -.1370, .915), (.076, -.1380, .878)])

    class End(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            t = np.interp(u, *c.arc())
            q, d = c(t), unit(c.d(t))
            w = unit(np.cross(d, v3(.25, -1, 0)))
            k = np.where(u > .93, np.sqrt(np.maximum(1 - ((u - .93) / .072) ** 2, 0)), 1)
            return q + w * ((2 * v - 1) * .0165 * k)[..., None]
        N = Disp.N
    p = Part('belt_end', 'Gear', 'belt', 'B', 1.2)
    panel(p, B.fix_out(End(), (.06, 0, .95)), 12, 3, t=.0035)
    weld(p, {'pelvis': .9, 'thigh_l': .1})
    P.append(p)
    return P


def holster():
    """signal pistol in an open holster on the right thigh"""
    P = []
    O = v3(-.212, .010, .840)
    n = unit(v3(-1, -.10, .10))
    M = frame(O, n, unit(np.cross(v3(0, .16, 1), n)))                # local x forwards or back, y up, z out
    if M[1, 0] > 0:                                                   # x points forwards (-Y)
        M = M @ S(-1, 1, 1) if False else frame(O, n, -M[:3, 0]) @ T(0, 0, 0)
    y = unit(np.cross(M[:3, 2], M[:3, 0]))
    up = 1 if y[2] > 0 else -1
    from mechkit import solid, Xf
    p = Part('holster', 'Gear', 'leather', 'B', 1.2)
    g = Geo()
    h = Loft([(.000, .062 * up, .010), (.000, .040 * up, .011), (.002, -.010 * up, .012), (.004, -.062 * up, .012), (.005, -.092 * up, .011)], [(.036, .036, .016, .014), (.037, .037, .018, .015), (.030, .030, .018, .015), (.022, .022, .016, .014), (.015, .015, .012, .011)], 3., x=(1, 0, 0), y=(0, 0, 1))
    g.add(solid(Xf(h, M), 8, 20, .006, 'leather'))
    g.add(box(.052, .100, .004, .0015, M @ T(0, .060 * up, -.006), 'strap'))
    for yy in (.030, -.040):
        g.add(box(.066 if yy > 0 else .052, .012, .004, .001, M @ T(.001, yy * up, .0305), 'strap'))
        g.add(rivet(M @ T(.020, yy * up, .0325), .0036, 'bronze'))
    # the grip, hammer and frame that stand out of it
    g.add(box(.052, .022, .020, .004, M @ T(.002, .072 * up, .012), 'steel'))
    g.add(box(.020, .020, .012, .003, M @ T(.026, .086 * up, .012) @ R('Z', 20 * up), 'frame'))
    gr = Loft([(-.012, .078 * up, .012), (-.022, .096 * up, .012), (-.030, .118 * up, .012), (-.031, .134 * up, .012)], [(.0130, .0120, .0100, .0100), (.0120, .0115, .0105, .0105), (.0130, .0120, .0110, .0110), (.0150, .0130, .0110, .0110)], 2.6, x=(1, 0, 0), y=(0, 0, 1))
    g.add(solid(Xf(gr, M), 5, 12, .003, 'leather'))
    g.add(ring(.0050, .0080, -.0015, .0015, .0006, 12, M @ T(-.032, .141 * up, .012), 'bronze'))
    p.geo(g)
    weld(p, {'thigh_r': .88, 'pelvis': .12})
    P.append(p)
    # straps round the thigh
    S_ = B.SURF['leg']
    for u in (.225, .300):
        b = Part('thigh_strap', 'Gear', 'strap', 'B', 1.2)
        ring_band(b, Disp(S_.b, lambda a, c: np.full(np.shape(a), .0100)), u - .012, u + .012, 2, 22, .0030, 'strap')
        b.done()
        b.W = B.leg_w(b.V)
        P.append(mirror(b, 'thigh_strap_r'))
    q = Part('hanger', 'Gear', 'strap', 'B', 1.2)
    q.geo(tube([(-.174, .004, .968), (-.196, .006, .945), (-.207, .008, .905)], .0075, 8, 'strap', n=6))
    weld(q, {'pelvis': .75, 'thigh_r': .25})
    P.append(q)
    return P


# ------------------------------------------------------------------ chest
def chest():
    P = []
    D = Disp(B.TORSO, lambda u, v: np.full(np.shape(u), .0070) + .0105 * np.exp(-((u - .115) / .075) ** 2))

    class Diag(Surf):
        """a strap from the right shoulder to the left hip and up the back"""
        sgn = D.sgn

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            w = u                                                       # once round
            U = .455 + .335 * np.cos(TAU * (w - .46))
            return D.P(np.clip(U + (v - .5) * .085, 0, 1), w)
        N = Disp.N
    S_ = Diag()
    B.fix_out(S_, (0, .02, 1.2))
    p = Part('strap', 'Gear', 'strap', 'B', 1.2)
    us = np.linspace(0, 1, n_(48) + 1)
    vs = np.linspace(0, 1, 4)
    U, V = np.meshgrid(us[:-1], vs, indexing='ij')
    Q = S_.P(U, V)
    N = S_.N(U.ravel(), V.ravel()).reshape(*U.shape, 3)
    ring_ = np.concatenate([(Q[:, :1] - N[:, :1] * .002), Q + N * .0036, (Q[:, -1:] - N[:, -1:] * .002)], 1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[:, 1], axis=0), axis=1))])
    g_ = np.concatenate([ring_, ring_[:1]])
    p.grid(np.swapaxes(g_, 0, 1)[:, :-1], np.linspace(0, 1, 6), us, True, flip=True)
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    P.append(p)
    # gear on the strap: shells in loops, a case, a buckle
    q = Part('chest_set', 'Gear', 'bronze', 'B', 1.2)
    g = Geo()

    def fr_(u, h=.004):
        c, e = S_.P(np.array([u - .004, u + .004]), np.array([.5, .5]))
        f = S_.N(np.array([u]), np.array([.5]))[0]
        return frame(S_.P(np.array([u]), np.array([.5]))[0] + f * h, f, unit(e - c))
    for k in range(5):
        F = fr_(.190 + k * .0165, .0085)
        g.add(box(.0125, .022, .009, .003, F @ T(0, 0, -.002), 'leather'))
        g.add(lathe([(0, -.022), (.0045, -.022), (.0050, -.020), (.0048, .010, 'red'), (.0046, .016), (.0030, .0215), (0, .0225)], 10, F @ R('X', -90), 'bronze'))
    g.add(buckle(fr_(.330, .0050), .030, .034, .0042))
    F = fr_(.845, .012)
    g.add(box(.060, .044, .022, .005, F, 'green'))
    g.add(box(.052, .036, .004, .0015, F @ T(0, 0, .012), 'frame'))
    g.add(cyl(.0060, 0, .006, .0015, 12, F @ T(.016, 0, .013), 'bronze'))
    q.geo(g)
    weld(q, {'spine_03': .45, 'spine_02': .55})
    P.append(q)
    # toggles down the slanted closure of the jacket
    q = Part('toggles', 'Gear', 'bronze', 'B', 1.2)
    J_ = B.SURF['jacket']
    ws = []
    for u in (.13, .27, .41, .55):
        v = float(B.close_line(u)) - .012
        F = J_.frame(u, v, .0015)
        F = frame(F[:3, 3], F[:3, 2], (1, 0, 0))
        g = box(.044, .013, .0045, .0016, F @ T(0, 0, .001), 'leather')
        g.add(cyl(.0046, -.0150, .0150, .0020, 10, F @ T(.004, 0, .0065) @ R('X', 90) @ R('X', 0), 'bronze'))
        for x in (-.017, .019):
            g.add(rivet(F @ T(x, 0, .0032), .0024, 'steel'))
        n0 = q.nv
        q.geo(g)
        ws.append((q.nv - n0, float(F[2, 3])))
    q.done()
    z = np.concatenate([np.full(n, a) for n, a in ws])
    V = q.V.copy()
    q.V[:, 2] = z
    B.skin_z(q, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    q.V = V
    P.append(q)
    # ribbed hem
    S2 = ell((0, .009, 1.0300), .1480, (.1195, .1225))
    r = Part('hem', 'Cloth', 'jacket', 'B', 1.2)
    ring_band(r, Disp(S2, lambda u, v: .0007 * np.sin(v * TAU * 36) + .003), .480, .524, 2, 72, .0036, 'jacket')
    weld(r, {'pelvis': .45, 'spine_01': .55})
    P.append(r)
    # brooch that holds the scarf's end and the yoke
    q = Part('brooch', 'Gear', 'bronze', 'B', 1.4)
    F = frame(v3(-.030, -.1640, 1.352), v3(-.10, -1, .22), (1, 0, 0))
    g = lathe([(.0185, -.004), (.0205, -.002), (.0205, .0020), (.0180, .0040), (.0150, .0036, 'blue'), (.0080, .0070), (0, .0080)], 20, F, 'bronze')
    for k in range(3):
        a = TAU * (k / 3 + .25)
        g.add(box(.004, .016, .004, .001, F @ R('Z', math.degrees(a)) @ T(0, .025, 0), 'bronze'))
    q.geo(g)
    weld(q, {'spine_03': 1.})
    P.append(q)
    return P


def build():
    if not B.SURF:
        B.build()
    P = pauldron() + bracer() + armband() + knee(1) + knee(-1) + belts() + pouches() + holster() + chest()
    names = {}
    for p in P:
        p.done()
        k = names[p.name] = names.get(p.name, 0) + 1
        if k > 1:
            p.name += '_%d' % k
        p.P0 = p.V.copy()
    return P
