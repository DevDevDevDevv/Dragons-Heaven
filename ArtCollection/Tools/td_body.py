"""Theodolite body: the three-lobed base with its levelling screws, the graduated circle, the table that turns on it, and the two standards
that carry the gun's axis: an open trestle on the left, a snail shell of armour on the right"""
from td_common import *

PHI = [float(np.arctan2(*(L.hip - C0)[[1, 0]])) for L in LEGS.values()]
PHI = [PHI[0], pi - PHI[0], PHI[1]]                               # the way each hip lies from the axis: left, right, behind
SCREWS = [-pi / 2, (PHI[0] + PHI[2]) / 2, pi - (PHI[0] + PHI[2]) / 2]


def _lobes(r0, r1, w, n=84):
    a = np.linspace(-pi, pi, n, endpoint=False)
    d = lambda p: np.abs((a - p + pi) % (2 * pi) - pi)
    r = r0 + r1 * sum(np.exp(-(d(p) / w) ** 2.6) for p in PHI)
    return [(q * cos(t), q * sin(t)) for q, t in zip(r, a)]


def base(m):
    C = T(*C0)
    g = prism(_lobes(.86, .46, .46), .20, .030, C @ T(0, 0, 5.92), 'frame')
    g.add(prism(_lobes(.70, .40, .36), .10, .020, C @ T(0, 0, 5.84), 'steel'))
    # rim plate with bolts, big ball in the middle, upper plate
    g.add(lathe([(0, 5.62), (.34, 5.62), (.42, 5.70), (.44, 5.86), (.30, 5.90)], 30, C, 'frame'))
    g.add(lathe([(.46, 6.10), (.50, 6.14), (.46, 6.30), (.34, 6.38), (.30, 6.42, 'dark')], 34, C, 'steel'))
    g.add(ball(C0 + v3(0, 0, 6.52), .335, Z, 'chrome', 13, 34))
    g.add(lathe([(.30, 6.62, 'dark'), (.36, 6.66, 'steel'), (.48, 6.74), (.56, 6.88), (.90, 6.93), (1.20, 6.95), (1.25, 6.99), (1.25, 7.09), (1.20, 7.13), (0, 7.13)], 52, C, 'frame'))
    g.add(bolt_ring(C @ T(0, 0, 6.945) @ R('X', 180), 1.06, 24, .022))
    for i in range(3):
        F = C @ R('Z', degrees(SCREWS[i] + pi / 6)) @ T(0, 0, 6.68)
        for j in range(4):
            g.add(prism([(.36, -.02), (1.06, .22), (1.06, .27), (.46, .27)], .045, .010, C @ R('Z', degrees(SCREWS[i]) + 30 + 22 * j) @ T(0, 0, 6.68) @ R('X', 90) @ T(0, 0, -.022), 'frame'))
    m.put('Torso.Base_Casting', g, 'hull')
    # hips: heavy forks standing on the lobes
    g = Geo()
    for s, L in ((1, LEGS['f']), (-1, LEGS['f']), (1, LEGS['b'])):
        q = 1.12 if L.k == 'b' else 1.
        h = Geo()
        for e in (-1, 1):
            o = L.hip + L.w * e * .44 * q
            h.add(prism(link2d((0, 0), .25 * q, (0, .50), .30 * q, 1., 9), .13, .020, fr(o - L.w * .065, -Z, L.w), 'frame'))
            h.add(lathe([(.21 * q, 0), (.21 * q, .03), (.17 * q, .045), (.10, .045), (.09, .10), (0, .10)], 24, frame(o + L.w * e * .065, L.w * e, Z), 'steel'))
            h.add(bolt_ring(frame(o + L.w * e * .095, L.w * e, Z), .175 * q, 8, .016))
            h.add(prism([(0, 0), (.40, 0), (.40, .05), (.06, .46), (0, .46)], .06, .012, fr(L.g(-.22, -.42, e * .44 * q), Z, L.w) if np.dot(np.cross(Z, L.w), -L.h) > 0 else fr(L.g(-.22, -.42, e * .44 * q), Z, -L.w), 'frame'))
        for n in ('lifta', 'liftb'):
            p = CYL[f'{n}_{L.k}' + ('_L' if L.k == 'f' else '')]['a']
            h.add(lug(p, L.w, Z, .080, .14, .040, .26))
        g.add(mir(h, s))
    m.put('Torso.Hip_Forks', g, 'hull')
    # three levelling screws with their hand wheels
    g = Geo()
    for a in SCREWS:
        F = C @ T(.80 * cos(a), .80 * sin(a), 0)
        g.add(lathe([(0, 6.06), (.19, 6.06), (.20, 6.12), (.17, 6.18), (.12, 6.20)], 24, F, 'frame'))
        P = [(.085, 6.20)]
        for i in range(15):
            z = 6.21 + .046 * i
            P += [(.108, z + .008), (.108, z + .020), (.084, z + .032), (.084, z + .042)]
        g.add(lathe(P, 20, F, 'chrome'))
        P = [(.09, 6.42), (.20, 6.42), (.245, 6.44), (.25, 6.47), (.25, 6.56), (.245, 6.585), (.18, 6.60), (.15, 6.66), (.09, 6.68)]
        g.add(lathe(P, 36, F, 'bronze'))
        for i in range(24):
            g.add(box(.020, .032, .105, .006, F @ R('Z', 15 * i) @ T(.252, 0, 6.513), 'bronze'))
        g.add(lathe([(.11, 6.84), (.19, 6.86), (.20, 6.94), (.12, 6.96)], 24, F, 'frame'))
    m.put('Torso.Levelling_Screws', g, 'hull')
    # below: accumulators, a pump, a junction box, hoses to the legs
    g = Geo()
    for s in (-1, 1):
        for j in range(2):
            g.add(bottle(T(s * (.66 + .27 * j), .92 - .30 * j, 5.18), .115, .62, 'cream' if j else 'green'))
        g.add(box(.66, .10, .06, .012, T(s * .80, .77, 5.60) @ R('Z', -48 * s), 'frame'))
        g.add(beam((s * .72, .84, 5.62), (s * .56, .74, 5.95), (.045, .06), x=X, nu=2, nv=8, cap=.01))
        g.add(beam((s * .88, .68, 5.62), (s * .70, .60, 5.95), (.045, .06), x=X, nu=2, nv=8, cap=.01))
        g.add(tube([(s * .66, .92, 5.92), (s * .55, 1.05, 5.80), (s * .40, .95, 5.72), (s * .30, .62, 5.74)], .030, 8, 'hose', rib=.040))
    g.add(pump(T(.0, 1.05, 5.84) @ R('X', 180), .15, .52))
    g.add(junction(fr((-.52, -.12, 5.70), Z, -Y), .34, .28, .14, 'frame', 'blue'))
    g.add(tube([(0, 1.30, 5.70), (.10, 1.52, 5.66), (.12, 1.72, 5.92), (.10, 1.62, 6.24)], .036, 8, 'hosered', rib=.046))
    m.put('Internals.Base_Hydraulics', g, 'hull')


def skirts(m):
    """a domed cap over each hip"""
    for s, S_, L, mt in ((1, 'L', LEGS['f'], 'cream'), (-1, 'R', LEGS['f'], 'red'), (1, 'B', LEGS['b'], 'green')):
        q = 1.1 if L.k == 'b' else 1.
        A = Arch([L.g(-.26, .60), L.g(.06, .74 * q), L.g(.44 * q, .66 * q), L.g(.78 * q, .40 * q), L.g(.92 * q, .16)], L.w, [.52, .70 * q, .74 * q, .66 * q, .46 * q], [.16, .34, .42, .36, .18], n=[2.4, 2.4, 2.3, 2.2, 2.1], out=(0, 0, 1), amax=[72, 84, 88, 86, 78],
                 bumps=[(.52, .5, .20, .13, .05)])
        g = shell(A, .055, .15, .14, bead=.046, mat=mt, su=[(.24, .024, .020)], label='hipcap' + S_, feats=[feat('hatch', .52, .5, .34, .36, .09), feat('groove', .50, .16, .40, .22, .08), feat('groove', .50, .84, .40, .22, .08)] + slots(.80, .5, 5, .09, .15, .034, 'v'))
        for u, v in ((.12, .25), (.12, .75), (.88, .14), (.88, .86), (.60, .05), (.60, .95)):
            g.add(bolt(A.frame(u, v, .002), .024))
        m.put(f'Armor.Hip_Cap_{S_}', mir(g, s), 'hull')
        g = Geo()
        for v in (.24, .76):
            g.add(beam(C0 * [1, 1, 0] + L.h * .98 + L.w * (v - .5) * 1.1 + v3(0, 0, 7.03), A.at(.34, v, -.07), (.045, .06), x=L.w, nu=3, nv=8, cap=.010))
        m.put(f'Torso.Hip_Cap_Brackets_{S_}', mir(g, s), 'hull')


def table(m):
    C = T(*C0)
    g = lathe([(1.02, 7.13), (1.14, 7.14), (1.14, 7.22), (1.02, 7.24)], 56, C, 'steel')
    for i in range(72):                                          # the slewing rack
        g.add(box(.050, .040, .072, .006, C @ R('Z', 5 * i) @ T(1.155, 0, 7.18), 'steel'))
    m.put('Internals.Slewing_Rack', g, 'hull')
    # the horizontal circle, divided to five degrees and read under an index
    g = lathe([(.98, 7.25), (1.30, 7.25), (1.345, 7.27), (1.35, 7.30), (1.30, 7.365), (1.22, 7.385), (.98, 7.385)], 72, C, 'bronze')
    for i in range(144):
        k = 0 if i % 12 == 0 else 1 if i % 6 == 0 else 2
        L_ = (.070, .055, .036)[k]
        F = C @ R('Z', 2.5 * i) @ T(1.325, 0, 7.334) @ R('Y', 52.5)
        g.add(box(L_, .007 if k else .013, .006, .001, F, 'dark'))
    g.add(lathe([(.90, 7.38), (1.16, 7.39), (1.20, 7.44), (1.20, 7.60), (1.14, 7.63), (0, 7.63)], 52, C, 'frame'))
    g.add(bolt_ring(C @ T(0, 0, 7.52) @ T(0, 0, 0), 1.06, 20, .020))
    F = C @ R('Z', -58) @ T(1.36, 0, 7.44)                       # index with its reading lens
    g.add(box(.10, .12, .16, .016, F, 'frame'))
    g.add(lens(F @ T(.055, 0, -.02) @ R('Y', 118), .042, mat='lens', rimmat='bronze', hood=.03))
    m.put('Torso.Horizontal_Circle', g, 'yaw')
    # deck: one plate, cut to clear the legs, with chequered walkways and a rail behind
    O = [(-1.30, -.74), (-.80, -1.06), (.86, -1.06), (1.42, -.74), (1.86, -.32), (1.86, .42), (1.52, 1.10), (1.42, 2.10), (1.02, 2.62), (-1.10, 2.62), (-1.62, 2.22), (-1.72, 1.10), (-1.62, -.20)]
    g = prism(O, .11, .022, T(0, 0, 7.63), 'frame')
    g.add(prism([(x * .965 + .003, (y - .8) * .965 + .8) for x, y in O], .022, .006, T(0, 0, 7.735), 'steel'))
    for i in range(-5, 6):                                       # ribs beneath
        if abs(i) > 3 or i % 2:
            g.add(box(.05, 1.30 if abs(i) > 3 else .9, .16, .010, T(i * .25, 1.98 if abs(i) <= 3 else 1.20, 7.56), 'frame'))
    for y in (1.80, 2.36):
        g.add(box(2.90 if y < 2 else 2.2, .06, .16, .010, T(-.05, y, 7.56), 'frame'))
    m.put('Torso.Deck', g, 'yaw')
    g = Geo()
    P = [(-1.62, 1.30), (-1.52, 2.14), (-1.04, 2.52), (.0, 2.54), (.96, 2.52), (1.32, 2.06), (1.42, 1.30)]
    for h in (.44, .86):
        g.add(tube([v3(x, y, 7.74 + h) for x, y in P], .021, 9, 'red' if h > .5 else 'steel', smooth=False))
    for x, y in P:
        g.add(cyl(.024, 7.73, 8.62, .005, 9, T(x, y, 0), 'steel'))
        g.add(cyl(.046, 7.73, 7.77, .006, 12, T(x, y, 0), 'frame'))
    m.put('Torso.Deck_Rail', g, 'yaw')


XR, XL = -1.12, .60                                               # the two standards


def standards(m):
    a = GUN0 * [0, 1, 1]
    # right: a cast pillar, broad at the foot
    g = solid(Loft([(XR, .40, 7.70), (XR, .40, 8.10), (XR, .38, 8.75), (XR, .35, 9.30), (XR, .35, 9.62)], [(.17, .66), (.13, .56), (.115, .38), (.115, .34), (.10, .22)], 4., x=X), 14, 20, .04, 'frame')
    for z, r in ((8.22, .15), (8.68, .11)):                       # cored windows
        for e in (-1, 1):
            g.add(lathe([(r * 1.25, -.02), (r * 1.25, .022), (r, .030), (r * .92, -.02, 'dark'), (0, -.02)], 24, frame((XR + e * .125, .39, z), X * e, Z), 'steel'))
    for y in (-.20, 1.0):
        g.add(box(.44, .16, .06, .012, T(XR, y, 7.77), 'steel'))
        for x in (-.15, .15):
            g.add(bolt(T(XR + x, y, 7.80), .026))
    g.add(bearing(frame(a + X * XR, X, Z), .27, .36, 'bronze', 'frame', 10))
    m.put('Torso.Standard_R', g, 'yaw')
    # left: a trestle of two box legs meeting at the bearing, and the post of the range finder above
    g = Geo()
    for y in (-.42, 1.16):
        g.add(beam((XL, y, 7.76), (XL, .35 + (y - .35) * .16, 9.22), (.085, .15), (.080, .11), x=X, nu=8, nv=12, cap=.02, n=4))
        g.add(box(.36, .36, .07, .014, T(XL, y, 7.775), 'steel'))
        for ex in (-.11, .11):
            for ey in (-.11, .11):
                g.add(bolt(T(XL + ex, y + ey, 7.81), .022))
    for z, h in ((8.22, .52), (8.66, .33)):
        g.add(box(.09, 2 * h * .92, .09, .012, T(XL, .37, z), 'frame'))
    for (y0, z0), (y1, z1) in (((-.26, 7.95), (.80, 8.62)), ((1.0, 7.95), (-.06, 8.62))):
        g.add(cyl(.024, 0, float(np.hypot(y1 - y0, z1 - z0)), .004, 8, frame((XL, y0, z0), (0, y1 - y0, z1 - z0)), 'steel'))
    g.add(bearing(frame(a + X * XL, X, Z), .24, .26, 'bronze', 'frame', 10))
    g.add(lathe([(.17, 9.50), (.19, 9.54), (.19, 9.66), (.135, 9.72), (.125, 10.20), (.15, 10.24), (.15, 10.34), (.20, 10.38), (.21, 10.46), (.21, 10.54), (.13, 10.57), (0, 10.57)], 26, T(XL, .45, 0), 'frame'))
    g.add(beam((XL, .37, 9.34), (XL, .45, 9.60), (.11, .18), (.14, .15), x=X, nu=3, nv=14, cap=.02))
    for e in (-1, 1):
        g.add(beam((XL, .45 + e * .10, 9.70), (XL, .45 + e * .20, 10.46), (.030, .050), x=X, nu=2, nv=8, cap=.008))
    for i in range(5):                                            # rungs up the forward leg to the sight
        z = 7.98 + .26 * i
        y = -.42 + (z - 7.76) * (.65 / 1.46) - .13
        g.add(rung(fr((XL, y, z), X, -Y + Z * .4), .24, .085, .015))
    for o, mt in ((-.05, 'hose'), (.02, 'hosered'), (.09, 'hose')):
        g.add(tube([(XL + .12, .90 + o, 7.76), (XL + .13, .84 + o, 8.4), (XL + .13, .62 + o, 9.1), (XL + .20, .58 + o, 9.5), (XL + .16, .56 + o, 10.0), (XL + .14, .54 + o, 10.5)], .022, 8, mt, rib=.030, collars=[.15, .5, .85]))
    m.put('Torso.Standard_L', g, 'yaw')
    # elevating gear between them: a worm case on the deck
    g = gearcase(fr((-.10, .10, 7.74), Y, Z), (0, 0), .28, (.0, .55), .20, .26)
    g.add(servo(frame((.12, .66, 7.92), X, Z), .14, .36))
    g.add(lug(CYL['elev']['a'], X, -Z, .10, .19, .045, .02 + CYL['elev']['a'][2] - 7.70))
    g.add(box(.50, .40, .06, .012, T(-.25, -.62, 7.77), 'steel'))
    g.add(valve(frame((-.62, -.72, 7.95), (0, -1, .3), X), .13))
    g.add(cyl(.035, 7.73, 7.90, .006, 10, T(-.62, -.70, 0), 'steel'))
    m.put('Internals.Elevating_Gear', g, 'yaw')


SNAIL = Arch([(-1.42, -1.16, 7.78), (-1.46, -1.20, 8.50), (-1.48, -.86, 9.44), (-1.46, -.10, 10.08), (-1.44, .78, 10.06), (-1.42, 1.38, 9.42), (-1.40, 1.50, 8.70)], X,
             [(.34, .46), (.46, .62), (.52, .62), (.52, .58), (.48, .56), (.40, .50), (.24, .30)], [(.22, .16), (.46, .24), (.60, .30), (.60, .32), (.52, .30), (.38, .22), (.16, .12)],
             n=[2.4, 2.3, 2.2, 2.15, 2.15, 2.1, 2.0], out=(0, 0, 1), amax=[(70, 60), (86, 74), (90, 78), (90, 78), (90, 78), (86, 74), (70, 60)], bumps=[(.38, .40, .14, .16, .05)])


def shields(m):
    """on the right a snail shell in four lames; on the left a lower plate the crew can look over"""
    q = [(0, .30, 'cream', [feat('hatch', .46, .55, .46, .44, .11), feat('groove', .46, .16, .60, .24, .09)] + slots(.84, .55, 5, .10, .16, .038, 'v')),
         (.26, .54, 'green', [feat('groove', .50, .60, .50, .50, .12), feat('hatch', .48, .20, .40, .28, .09)]),
         (.50, .78, 'cream', [feat('hatch', .52, .58, .44, .40, .11), feat('groove', .5, .18, .46, .22, .08)] + slots(.52, .88, 4, .10, .20, .036, 'u')),
         (.74, 1., 'green', slots(.46, .5, 6, .10, .26, .040, 'v'))]
    for i, (u0, u1, mt, f) in enumerate(q):
        S_ = Offset(Sub(SNAIL, (u0, u1), (0, 1)), lambda u, v: .010 + .050 * np.asarray(u) * (1 if i < 3 else .5))
        g = shell(S_, .058, .16, .10, bead=.046, mat=mt, label=f'snail{i}', feats=f)
        for v in (.06, .34, .70, .94):
            g.add(bolt(S_.frame(.92, v, .002), .024))
        for v in (.07, .93):
            g.add(bolt(S_.frame(.12, v, .002), .022))
        m.put(f'Armor.Snail_{i + 1}', g, 'yaw')
    g = Geo()
    for u, z in ((.12, 7.95), (.36, 8.9), (.62, 9.30), (.86, 8.55)):
        g.add(beam((XR - .08, .35 + (-.35 if u < .4 else .30), z), SNAIL.at(u, .62, -.08), (.05, .06), x=X if u > .4 else Z, nu=4, nv=8, cap=.012))
        P = [SNAIL.at(u, v, -.08) for v in np.linspace(.06, .94, 13)]
        g.add(solid(Loft(P, [(.045, .040)] * 13, 3.4, x=tuple(SNAIL.frame(u, .5)[:3, 0])), 16, 8, .01, 'frame'))
    m.put('Internals.Snail_Ribs', g, 'yaw')
    A = Arch([(.66, -1.14, 7.60), (.70, -1.28, 8.10), (.74, -1.28, 8.80), (.76, -1.08, 9.40), (.76, -.86, 9.72)], X, [(.44, .56), (.46, .70), (.46, .74), (.40, .62), (.22, .30)], [(.05, .22), (.07, .36), (.08, .40), (.07, .30), (.03, .10)],
             n=[2.6, 2.4, 2.3, 2.2, 2.0], out=(0, -1, 0), amax=[(70, 78), (74, 86), (74, 86), (74, 84), (66, 72)])
    g = shell(A, .055, .15, .12, bead=.044, mat='green', label='shieldL', su=[(.34, .024, .020)], feats=[feat('hole', .70, .60, .15, .34, .05, lip=.034), feat('hatch', .52, .34, .34, .30, .08), feat('groove', .16, .5, .22, .60, .08)] + slots(.50, .76, 4, .09, .034, .16, 'u'))
    for u, v in ((.08, .10), (.08, .90), (.40, .06), (.40, .94), (.86, .20), (.86, .80), (.27, .5)):
        g.add(bolt(A.frame(u, v, .002), .024))
    m.put('Armor.Shield_L', g, 'yaw')
    g = shell(Offset(Sub(A, (.60, .80), (.44, .76)), -.075), .018, .10, .1, mat='visor', mat_in='visor', label='')
    m.put('Armor.Shield_L_Glass', g, 'yaw')
    g = Geo()
    for z, u in ((7.95, .16), (8.62, .52)):
        for v in (.30, .72):
            p = A.at(u, v, -.06)
            g.add(beam(p, (p[0] * .7 + XL * .3, -.44 + (z - 7.76) * .42, z - .02), (.035, .055), x=X, nu=3, nv=8, cap=.008))
    m.put('Internals.Shield_L_Struts', g, 'yaw')


def build(m):
    base(m)
    skirts(m)
    table(m)
    standards(m)
    shields(m)
