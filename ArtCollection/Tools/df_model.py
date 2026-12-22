"""assembles Dragon's Fire"""
from df_common import *
from mechkit import Model
from tk_model import LODS, quality
NAME, SHORT = 'Weapon03_DragonsFire', 'DragonsFire'
FOLDER = 'Weapons'                                                # the finished files live with the other weapons


def cowl(m):
    # the hood's mouth is raked: the brow juts out over the muzzle, the cheeks start further back
    S_ = Sub(HOOD, (lambda v: .27 * np.abs(2 * np.asarray(v) - 1) ** 1.9, 1.), (0, 1))
    g = shell(S_, .075, .16, 0, bead=.055, mat='ivory', mat_in='dark', label='hood',
              feats=[feat('groove', .30, .5, .60, .70, .16)] + slots(.72, .5, 4, .11, .045, .42, 'u') + [feat('hatch', .82, .86, .30, .26, .04), feat('hatch', .82, .14, .30, .26, .04)])
    m.put('Armor.Hood', g, 'hood')
    f = [feat('groove', .44, .5, .70, .52, .14), feat('hatch', .62, .84, .44, .34, .07), feat('hatch', .62, .16, .44, .34, .07)] + slots(.18, .5, 5, .11, .045, .46, 'u')
    g = shell(BODY, .070, .16, .10, su=[(.80, .034, .026)], bead=.050, mat='ivory', mat_in='dark', label='body', feats=f)
    for u in (.04, .77, .83):
        for v in (.06, .94, .30, .70):
            g.add(bolt(BODY.frame(u, v, .002), .024))
    m.put('Armor.Body', g, 'body')
    # hinge of the hood: a pin across the back of it with two knuckles
    g = cyl(.085, -.62, .62, .02, 20, frame(HINGE - Z * .40, X, Z), 'steel')
    for s in (-1, 1):
        g.add(bearing(frame(HINGE - Z * .40 + X * s * .48, X, Z), .13, .16, 'bronze', 'frame', 8))
        g.add(beam(HINGE + v3(s * .48, .02, -.40), HINGE + v3(s * .44, .62, -.62), (.07, .09), x=X, nu=3, nv=12, cap=.015))
    m.put('Frame.Hinge', g, 'body')


def core(m):
    """what is dark between the cowl and the barrel, and the chassis everything hangs on"""
    L = Loft([(0, -2.05, .10), (0, -1.0, .10), (0, .4, .02), (0, 1.8, -.02), (0, 3.02, -.04)], [(.72, .72, .86, .70), (.76, .76, .92, .74), (.64, .64, .80, .62), (.45, .45, .52, .40), (.24, .24, .24, .18)], 3.0, x=X, y=Z)
    m.put('Frame.Core', solid(L, 14, 30, .06, 'dark'), 'body')
    g = Geo()
    for y in (-1.75, -1.10, -.45, .20, .85, 1.50, 2.15):          # ribs that show under the edge of the cowl
        k = np.interp(y, [-2, 0, 3.], [1., .92, .42])
        for s in (-1, 1):
            g.add(beam((s * .60 * k, y, .10 * k), (s * .58 * k, y, -.72 * k), (.05, .08), x=Y, nu=4, nv=10, cap=.012))
    m.put('Frame.Ribs', g, 'body')
    # the belly: deep blue, long, rounded in front
    B_ = Loft([(0, -3.02, -.66), (0, -2.84, -.70), (0, -2.10, -.80), (0, -.90, -.80), (0, .90, -.62), (0, 2.30, -.40), (0, 2.96, -.28)],
              [(.20, .20), (.40, .34), (.60, .46), (.62, .48), (.50, .38), (.33, .25), (.22, .17)], 2.2, x=X, y=Z)
    m.put('Body.Belly', solid(B_, 30, 40, .05, 'blue'), 'body')
    g = Geo()
    for y, r in ((-2.10, 1.), (-.55, 1.), (.95, .82), (2.05, .60)):
        a = np.linspace(-.25, pi + .25, 17)
        g.add(tube([(.66 * r * cos(q), y, np.interp(y, [-2.1, .9, 2.3], [-.80, -.62, -.40]) - .53 * r * sin(q)) for q in a], .045, 8, 'steel', n=26))
    for s in (-1, 1):
        g.add(tube([(s * .56, 2.25, -.18), (s * .74, 1.2, -.42), (s * .80, -.1, -.52), (s * .82, -1.5, -.50), (s * .70, -2.15, -.34)], .062, 10, 'hosered' if s > 0 else 'hose', rib=.075, collars=[.02, .5, .98]))
        g.add(tube([(s * .50, 2.30, -.30), (s * .70, 1.0, -.62), (s * .74, -.6, -.72), (s * .62, -1.9, -.60)], .042, 8, 'steel', collars=[.1, .4, .7]))
        for i, y in enumerate((-.10, .42)):
            g.add(bottle(frame((s * .70, y + .20, -.68), (0, -1, 0), Z), .10, .40, 'cream' if i else 'green'))
    m.put('Internals.Pipes', g, 'body')


def barrel(m):
    F = frame((0, 0, 0), -Y, Z)
    g = lathe([(.30, .40), (.52, .44), (.56, .52), (.56, 1.50), (.62, 1.54), (.62, 1.72), (.56, 1.76), (.56, 2.16), (.69, 2.22), (.72, 2.30), (.72, 2.62), (.68, 2.72), (.57, 2.80), (.555, 3.40), (.555, 3.96),
               (.575, 4.10), (.655, 4.28), (.685, 4.42), (.680, 4.54), (.655, MUZ), (.615, MUZ + .005), (.590, MUZ - .02), (.42, 4.18), (.405, 4.10), (.40, 4.02, 'dark'), (.40, 2.60, 'dark'), (0, 2.60, 'dark')], 56, F, 'blue')
    for z in (1.63, 2.46):
        g.add(bolt_ring(F @ T(0, 0, z), .60 if z < 2 else .705, 18, .022))
    for z in (2.98, 3.16, 3.34):
        g.add(ring(.55, .590, z - .035, z + .035, .010, 52, F, 'blue'))
    m.put('Barrel.Barrel', g, 'barrel')
    # a second collar under it: what feeds it from the belly
    g = lathe([(.0, .30), (.30, .30), (.36, .36), (.36, .92), (.30, 1.02), (.30, 1.24), (.42, 1.30), (.42, 1.50), (.36, 1.56), (0, 1.56)], 34, frame((0, -1.25, -.78), -Y, Z), 'blue')
    m.put('Body.Feed', g, 'body')


def gate(m):
    """the bent tubes: one length of pipe, up in front of the muzzle, across under the brow and down again"""
    P = [v3(*p) for p in GATE]
    pts = P + [p * v3(-1, 1, 1) for p in P[:-1]][::-1]
    g = tube(pts, .140, 22, 'ivory', n=96, collars=None)
    m.put('Guard.Gate', g, 'gate')
    g = Geo()
    for s in (-1, 1):
        # where the tubes slide in and out of their sockets under the belly
        a, b = P[0] * v3(s, 1, 1), P[1] * v3(s, 1, 1)
        F = frame(a, b - a, Z)
        g.add(lathe([(0, -.62), (.15, -.62), (.19, -.56), (.19, .30), (.215, .33), (.215, .44), (.19, .47), (.145, .47)], 24, F, 'steel'))
        g.add(bolt_ring(F @ T(0, 0, .385), .205, 10, .018))
        for t in (-.44, .10):
            c = xf(F, (0, 0, t))
            g.add(beam(c, v3(s * .30, c[1] + .02, -.92), (.09, .11), x=Y, nu=3, nv=12, cap=.02))
    m.put('Guard.Sockets', g, 'body')


def tail(m):
    g = Geo()
    for p in PIPES:
        F = frame(p, PD, X)
        g.add(lathe([(.0, -.30), (.13, -.30), (.13, .10), (.165, .14), (.165, .24), (.14, .28), (.145, .58), (.185, .70), (.195, .80), (.175, .82), (.155, .76), (.115, .56, 'dark'), (0, .56, 'dark')], 26, F, 'blue'))
        g.add(ring(.145, .178, .40, .46, .008, 26, F, 'steel'))
    m.put('Barrel.Tail_Pipes', g, 'pipes')
    g = lathe([(0, -.16), (.36, -.16), (.40, -.10), (.40, .06), (.34, .12), (0, .12)], 34, frame((0, 3.05, -.08), PD, X) @ S(1.0, .82, 1), 'frame')
    g.add(bolt_ring(frame((0, 3.05, -.08), PD, X) @ S(1, .82, 1) @ T(0, 0, .12), .33, 12, .018))
    m.put('Frame.Tail_Plate', g, 'body')
    # cooling fins folded along the belly: they stand out while it charges and after it has fired
    for s, S_ in ((1, 'L'), (-1, 'R')):
        for k, y in enumerate((-.35, .10, .55)):
            h = v3(s * .60, y, -.62)
            g = prism([(-.17, 0), (.17, 0), (.15, .34), (.06, .44), (-.12, .44)], .035, .008, fr(h, v3(s * .55, 0, -1), Y if s > 0 else -Y), 'cream', mid=True)
            g.add(cyl(.030, -.20, .20, .006, 10, frame(h, Y, Z), 'steel'))
            m.put(f'Armor.Fin_{k + 1}{S_}', g, f'fin_{k + 1}_{S_}')


def handles(m):
    g = tube([(0, 1.86, .55), (0, 1.90, .80), (0, 2.06, .92), (0, 2.33, .90), (0, 2.62, .80), (0, 2.76, .62), (0, 2.76, .36)], .060, 14, 'steel', n=30)
    m.put('Handles.Rear', g, 'body')
    g = tube([(0, 2.12, .925), (0, 2.33, .905), (0, 2.54, .845)], .085, 14, 'rubber', rib=.05)
    g.add(beam((0, 2.05, .84), (0, 2.02, .70), (.022, .03), (.018, .04), x=X, nu=2, nv=8, cap=.006, mat='bronze'))
    m.put('Handles.Rear_Grip', g, 'body')
    g = tube([HOLD + v3(*q) for q in ((-.45, .42, -.02), (-.17, .40, -.01), (-.03, .28, 0), (0, 0, 0), (-.02, -.28, 0), (-.15, -.40, 0), (-.41, -.42, 0))], .055, 14, 'steel', n=30)
    m.put('Handles.Side', g, 'body')
    m.put('Handles.Side_Grip', tube([HOLD + v3(-.01, .20, 0), HOLD, HOLD + v3(-.015, -.20, 0)], .080, 14, 'rubber', rib=.05), 'body')
    # the firing box by the operator's hand: white housing, a dark blue window, two slots
    C_ = v3(.60, 1.42, .02)
    F = fr(C_, Z, unit(v3(1, .16, .06)))
    g = box(.66, .62, .24, .05, F @ T(0, 0, .02), 'ivory')
    g.add(box(.44, .34, .05, .02, F @ T(-.02, .06, .14), 'frame'))
    g.add(box(.36, .26, .03, .01, F @ T(-.02, .06, .165), 'blue'))
    for i in (0, 1):
        g.add(box(.42, .035, .02, .006, F @ T(-.02, -.19 - .07 * i, .14), 'dark'))
    g.add(lathe([(0, .13), (.045, .13), (.045, .165), (.03, .185, 'red'), (0, .19, 'red')], 14, F @ T(.26, .10, 0), 'steel'))
    m.put('Handles.Firing_Box', g, 'body')
    # sight: a small ring post on the shoulder of the cowl
    c = BODY.at(.30, .66)
    n = BODY.N(np.array([.30]), np.array([.66]))[0]
    g = beam(c - n * .05, c + n * .26, (.045, .06), (.03, .04), x=Y, nu=3, nv=10, cap=.01, mat='steel')
    g.add(lathe([(.08, -.05), (.105, -.05), (.115, -.03), (.115, .10), (.10, .12), (.085, .12), (.080, .0, 'lens'), (0, .01, 'lens')], 20, frame(c + n * .34, -Y, Z), 'frame'))
    m.put('Handles.Sight', g, 'body')


def cradle(m):
    """how a machine holds it: a saddle under the belly on a turning post. A person's gun leaves it off"""
    g = Geo()
    for y in (.10, 1.00):
        a = np.linspace(.12, pi - .12, 11)
        zc = np.interp(y, [-.9, .9, 2.3], [-.80, -.62, -.40])
        g.add(solid(Loft([(.72 * cos(q), y, zc - .62 * sin(q)) for q in a], [(.13, .07)] * 11, 4, x=Y), 22, 12, .02, 'frame'))
    g.add(box(.44, 1.30, .20, .04, T(0, .55, -1.28), 'frame'))
    g.add(bearing(frame((0, .55, -1.46), X, Z), .22, .60, 'bronze', 'frame', 10))
    m.put('Mount.Saddle', g, 'mount')


def build(m):
    for f in (cowl, core, barrel, gate, tail, handles, cradle):
        f(m)


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {'Handles.Firing_Box': 1.4, 'Mount.Saddle': .6, 'Frame.Core': .4}
    build(m)
    quality('MASTER')
    return m
