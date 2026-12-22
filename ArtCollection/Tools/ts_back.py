"""Thresher's back and flanks: the hail mortar in its cupola on the left shoulder, the flywheel on the left flank, exhaust comb and stowage"""
from ts_common import *
from ts_legs import _plane


def mortar(m):
    t, p = J['tur'], J['mor']
    c = T(t[0], t[1], 0)
    z = t[2]
    g = lathe([(.52, z - .62), (.74, z - .46), (.76, z - .34), (.70, z - .24), (.70, z - .10), (.74, z - .08), (.74, z - .02), (.60, z), (0, z)], 36, c, 'frame')
    g.add(bolt_ring(c @ T(0, 0, z - .02), .67, 18, .020))
    m.put('Torso.Mortar_Ring', g, 'hull')
    # cupola: a low bun with a slot for the barrels
    g = lathe([(0, z + .02), (.66, z + .02), (.68, z + .05), (.68, z + .14), (.60, z + .17), (0, z + .17)], 36, c, 'steel')
    for e in (-1, 1):
        g.add(prism(link2d((.0, -.30), .30, (0, .14), .17, 1., 9), .08, .015, _plane(p + X * e * .40, Y, Z), 'frame', mid=True))
        g.add(bearing(frame(p + X * e * .40, X, Z), .12, .20, 'bronze', 'frame', 8))
    g.add(servo(T(t[0] - .44, t[1] + .34, z + .14), .10, .30))
    m.put('Weapons.Mortar_Turntable', g, 'turret')
    B_ = Loft([(p[0], p[1] + .86, p[2] - .16), (p[0], p[1] + .60, p[2] - .06), (p[0], p[1] + .10, p[2] + .02), (p[0], p[1] - .34, p[2] - .04), (p[0], p[1] - .58, p[2] - .12)],
              [(.30, .30, .24, .24), (.56, .56, .32, .40), (.68, .68, .36, .52), (.62, .62, .34, .46), (.46, .46, .26, .32)], 2.6, x=X, phase=.25)
    for s in (1, -1):
        v0, v1 = (.25, .455) if s < 0 else (.545, .75)
        S_ = Offset(Sub(B_, (0, 1), (v0, v1)), .02)
        g = shell(S_, .055, .13, .10, bead=.042, mat='green', label='cupola' + sd(s), feats=[feat('hatch', .44, .5, .34, .28, .08) if s > 0 else feat('groove', .44, .5, .40, .30, .08)] + slots(.80, .5, 4, .08, .10, .030, 'v'))
        for u in (.12, .5, .88):
            for v in (.10, .90):
                g.add(bolt(S_.frame(u, v, .002), .022))
        m.put(f'Weapons.Mortar_Cupola_{sd(s)}_Armor', g, 'turret')
    # drum of rounds behind, fed over the top
    g = lathe([(.0, -.36), (.27, -.36), (.29, -.33), (.29, .33), (.27, .36), (0, .36)], 28, frame((p[0], p[1] + .74, p[2] + .02), X, Z), 'cream')
    for a in range(0, 360, 45):
        q = radians(a)
        for e in (-1, 1):
            g.add(cyl(.060, .355, .375, .006, 12, frame((p[0], p[1] + .74 + .175 * cos(q), p[2] + .02 + .175 * sin(q)), X * e, Z), 'red' if a % 90 else 'bronze'))
    for e in (-.18, .18):
        g.add(ring(.285, .305, e - .025, e + .025, .005, 28, frame((p[0], p[1] + .74, p[2] + .02), X, Z), 'steel'))
    m.put('Weapons.Mortar_Drum', g, 'turret')
    g = solid(Loft([p + v3(0, .42, .02), p + v3(0, .10, .02), p + v3(0, -.44, .04)], [(.22, .20), (.25, .24), (.24, .22)], 4, x=X), 6, 22, .03, 'frame')
    g.add(cyl(.10, -.36, .36, .015, 18, frame(p, X, Z), 'steel'))
    m.put('Weapons.Mortar_Cradle', g, 'mortar')
    # four stub barrels in a square jacket
    g = Geo()
    for x in (-.125, .125):
        for dz in (-.085, .165):
            F = frame(p + v3(x, -.40, dz), (0, -1, .06), X)
            g.add(lathe([(.112, 0), (.112, .34), (.095, .38), (.095, .86), (.118, .90), (.118, 1.10), (.105, 1.13), (.078, 1.13), (.074, 1.10, 'dark'), (.074, .55), (0, .55)], 22, F, 'steel'))
            for k in range(4):
                g.add(ring(.093, .112, .44 + .10 * k, .475 + .10 * k, .005, 20, F, 'bronze' if k == 3 else 'frame'))
    g.add(box(.52, .10, .50, .03, T(p[0], p[1] - .62, p[2] + .055), 'frame'))
    g.add(box(.48, .06, .46, .02, T(p[0], p[1] - 1.16, p[2] + .085), 'frame'))
    m.put('Weapons.Mortar_Barrels', g, 'mortar_recoil')
    # its own gun sight
    g = lathe([(0, -.16), (.055, -.16), (.065, -.13), (.065, .13), (.080, .15), (.080, .23), (.068, .23), (.064, .17, 'lens'), (0, .19, 'lens')], 18, frame(p + v3(-.52, -.34, .34), (0, -1, 0), Z), 'frame')
    g.add(beam(p + v3(-.52, -.28, .28), p + v3(-.44, -.10, .02), (.035, .045), x=Y, nu=2, nv=8, cap=.01))
    m.put('Weapons.Mortar_Sight', g, 'mortar')


def flywheel(m):
    """a spoked iron wheel in an open guard: it drives the pumps when the chain bites"""
    F = frame(FLY, X, Z)
    r = .84
    g = lathe([(r - .14, -.09), (r, -.09), (r + .012, -.075), (r + .012, .075), (r, .09), (r - .14, .09), (r - .155, .07), (r - .155, -.07), (r - .14, -.09)], 52, F, 'red')
    g.add(lathe([(.05, -.16), (.17, -.16), (.17, .12), (.13, .15), (.07, .16), (.07, .21), (0, .21)], 24, F, 'steel'))
    for k in range(6):
        a = radians(60 * k + 12)
        P = [xf(F, (r_ * cos(a + tw), r_ * sin(a + tw), 0)) for r_, tw in ((.14, 0), (.34, .14), (.54, .16), (r - .13, .06))]
        g.add(solid(Loft(P, [(.052, .075), (.040, .055), (.036, .050), (.050, .070)], 2.2, x=X), 10, 10, .008, 'red'))
    for k in range(12):
        a = radians(30 * k)
        g.add(bolt(F @ T((r - .07) * cos(a), (r - .07) * sin(a), .088), .022))
    m.put('Internals.Flywheel', g, 'flywheel')
    # guard: two hoops on brackets with a mudguard over the upper half
    g = Geo()
    for zz in (.17,):
        a = np.linspace(-.35, pi + .35, 25)
        g.add(tube([xf(F, ((r + .09) * cos(q), (r + .09) * sin(q), zz)) for q in a], .026, 8, 'steel', n=40))
    for q in (0., pi / 2, pi, -.35, pi + .35):
        o = xf(F, ((r + .09) * cos(q), (r + .09) * sin(q), .17))
        g.add(beam(o, o - X * .52, (.032, .032), (.045, .045), x=Y, nu=2, nv=8, cap=.006, mat='steel'))
    g.add(beam(xf(F, (-r - .09, 0, .17)), xf(F, (r + .09, 0, .17)), (.030, .055), x=X, nu=4, nv=8, cap=.008))
    g.add(lathe([(.14, .13), (.17, .15), (.17, .21), (.10, .24), (0, .24)], 20, F, 'bronze'))
    g.add(lathe([(.62, -.36), (.62, -.24), (.50, -.20), (.30, -.18), (0, -.18)], 34, F, 'frame'))
    m.put('Internals.Flywheel_Guard', g, 'hull')
    W_ = Arch([xf(F, ((r + .10) * cos(q), (r + .10) * sin(q), .015)) for q in np.linspace(.15, pi - .45, 9)], X, [.20] * 9, [.06] * 9, n=3, out=(0, 0, 1), amax=[84] * 9)
    g = shell(W_, .034, .12, .10, bead=.030, mat='ivory', label='mudguard', feats=[feat('groove', .30, .5, .40, .18, .06), feat('groove', .70, .5, .40, .18, .06)])
    for u in (.04, .5, .96):
        for v in (.14, .86):
            g.add(bolt(W_.frame(u, v, .002), .018))
    m.put('Armor.Flywheel_Mudguard', g, 'hull')


def exhausts(m):
    """five short stacks in a comb along the left of the back, each cut at the same slant"""
    g = Geo()
    P = []
    for i in range(5):
        y = -.02 + .30 * i
        x = 1.28 - .045 * i
        b = top(x, y, -.05)
        d = unit(v3(.42, .62, 1))
        h = .74 + (.16, .30, .34, .24, .06)[i]
        q = [b, b + v3(.03, .02, .22), b + v3(.03, .02, .22) + d * h * .55, b + v3(.03, .02, .22) + d * h]
        g.add(tube(q, .088, 14, 'steel', n=14, collars=[0]))
        F = frame(q[-1], unit(q[-1] - q[-2]), X)
        g.add(lathe([(.084, -.10), (.112, -.08), (.116, .08), (.102, .09), (.082, .07, 'dark'), (.078, -.10), (0, -.10)], 18, F, 'bronze'))
        g.add(lathe([(.088, -.02), (.150, -.02), (.160, .01), (.160, .05), (.130, .075), (.088, .08)], 18, frame(b + v3(.0, 0, .06), HULL.N(np.array([uy(y)]), np.array([.62]))[0], X), 'frame'))
        P.append(b + v3(.03, .02, .22) + d * h * .42)
    g.add(tube([p + v3(.0, -.0, 0) for p in P], .030, 8, 'frame', n=20))
    m.put('Torso.Exhaust_Comb', g, 'hull')


def stowage(m):
    """what the crew hangs on it: chain links, a spare tooth rack, tow shackles, a rolled sheet"""
    g = Geo()
    b = [top(x, .98, .16) for x in (-.62, -.30, .02, .34)]
    g.add(solid(Loft(b, [(.12, .12)] * 4, 2.1, x=Y), 10, 16, .03, 'canvas'))
    for x in (-.46, .16):
        p = top(x, .98, .16)
        a = np.linspace(-.2, pi + .2, 11)
        g.add(tube([p + v3(0, .135 * cos(q), .135 * sin(q)) for q in a], .014, 6, 'leather', smooth=False))
    m.put('Torso.Bedroll', g, 'hull')
    g = Geo()
    for i in range(6):                                            # spare teeth in a rack on the right shoulder
        F = _plane(top(-1.52, -1.96 + .13 * i, .15), Y, v3(-.75, 0, .66))
        g.add(prism([(-.045, 0), (.045, 0), (.062, .06), (.080, .15), (.035, .13), (0, .09), (-.035, .07)], .060, .006, F, 'chrome', mid=True))
    a, c = top(-1.52, -2.04, .13), top(-1.52, -1.24, .13)
    g.add(beam(a, c, (.05, .035), x=v3(.66, 0, .75), nu=5, nv=8, cap=.01, mat='frame'))
    m.put('Weapons.Spare_Teeth', g, 'hull')


def build(m):
    mortar(m)
    flywheel(m)
    exhausts(m)
    stowage(m)
