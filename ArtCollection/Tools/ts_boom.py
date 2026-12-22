"""Thresher's weapon: a slewing crane growing out of the right of the back, a jib with its counterweight, and at the end of it the sickle,
six metres of saw. The chain is driven from a gear case at the wrist and runs right round the blade in a captive groove."""
from ts_common import *
from ts_legs import _plane

XA = v3(1, 0, 0)


def pedestal(m):
    c = (BX, B0[1], 0)
    g = lathe([(.70, 5.20), (1.02, 5.36), (1.04, 5.48), (.96, 5.62), (.90, 5.84), (.90, 5.94), (.96, 5.97), (.96, 6.04), (.80, 6.06), (0, 6.06)], 44, T(*c), 'frame')
    g.add(bolt_ring(T(*c) @ T(0, 0, 6.04), .885, 24, .024))
    for a in range(0, 360, 30):
        g.add(prism([(5.42, 0), (5.86, 0), (5.86, .05), (5.42, .19)], .07, .014, axial(T(*c), a + 8) @ T(0, .88, 0), 'frame', mid=True))
    for a in np.arange(0, 360, 360 / 60):                         # gear teeth under the turntable
        q = radians(a)
        g.add(box(.060, .040, .080, .008, T(c[0] + .845 * cos(q), c[1] + .845 * sin(q), 6.10) @ R('Z', a), 'steel', base=False))
    g.add(ring(.60, .83, 6.05, 6.14, .01, 44, T(*c), 'steel'))
    m.put('Torso.Crane_Pedestal', g, 'hull')
    # turntable, cheeks, slewing motor
    g = lathe([(0, 6.14), (.90, 6.14), (.92, 6.17), (.92, 6.25), (.86, 6.29), (.40, 6.31), (0, 6.31)], 44, T(*c), 'frame')
    g.add(bolt_ring(T(*c) @ T(0, 0, 6.285), .80, 20, .022))
    for e in (-1, 1):
        M = _plane((BX + e * .43, B0[1], B0[2]), Y, Z)           # local x = Y, y = Z
        g.add(prism([(-.86, -.30), (-.90, -.10), (-.62, .02), (-.30, .10), (-.16, .27), (0, .33), (.16, .27), (.30, .10), (.62, -.20), (.66, -.30)], .10, .018, M, 'frame', mid=True))
        for y in (-.60, -.20, .28):
            g.add(box(.05, .20, .24, .012, T(BX + e * .50, B0[1] + y, 6.38), 'frame'))
    for e in (-.34, .34):
        g.add(lug(CYL['mast_l' if e > 0 else 'mast_r']['a'], X, (0, .55, -.35), .15, .26, .055, .34))
    g.add(box(1.02, .26, .18, .03, T(BX, -1.02, 6.27), 'frame'))
    g.add(servo(T(BX + .56, B0[1] + .56, 6.22), .15, .46))
    g.add(gearcase(T(BX + .56, B0[1] + .56, 6.26) @ R('Z', 225), (0, 0), .17, (.24, 0), .11, .08))
    g.add(bearing(frame(B0, X, Z), .24, 1.02, 'bronze', 'frame', 10))
    m.put('Weapons.Crane_Turntable', g, 'boom_yaw')


MAST = Loft([bm(-.10), bm(.70), bm(1.70), bm(LB1 - .42)], [(.22, .30), (.25, .40), (.25, .42), (.21, .32)], 4.4, x=X)
JIB = Loft([bj(-1.30), bj(-.50), bj(.0), bj(.70), bj(2.10), bj(LB2 - .42)], [(.17, .24), (.24, .36), (.26, .42), (.23, .36), (.19, .29), (.15, .24)], 4.4, x=X)


def mast(m):
    g = solid(MAST, 14, 26, .05, 'frame')
    g.add(cyl(.31, -.30, .30, .03, 26, frame(B0, X, Z), 'frame'))
    g.add(clevis(B1, X, -bd1, .32, .60, .10, .62))
    # flange rails and web stiffeners make it a girder
    for e in (-1, 1):
        for n in (-.33, .33):
            g.add(solid(Loft([bm(.10, n * .85, e * .235), bm(.70, n * 1.14, e * .265), bm(1.70, n * 1.18, e * .265), bm(LB1 - .46, n * .92, e * .225)], [(.035, .055)] * 4, 4, x=X), 14, 8, .012, 'steel'))
        for a in np.linspace(.40, LB1 - .70, 7):
            g.add(beam(bm(a, -.32, e * .255), bm(a + .16, .32, e * .255), (.028, .040), x=bd1, nu=2, nv=6, cap=.006, mat='steel'))
        for a in (.86, 1.52, 2.14):
            g.add(lathe([(.135, 0), (.135, .035), (.108, .045), (.10, -.03, 'dark'), (0, -.03)], 20, frame(bm(a, 0, e * .235), X * e, Y), 'frame'))
    for n, tw, x in (('mast_l', 1, .34), ('mast_r', 1, -.34)):
        q = CYL[n]['b']
        g.add(trunnion(q, q - X * np.sign(x) * .20, .085))
    for x in (.279, -.279):
        q = CYL['jib_l' if x > 0 else 'jib_r']['a']
        g.add(trunnion(q, q - X * np.sign(x) * .16, .072))
        g.add(beam(bm(1.02, -.38, 0), bm(1.56, -.38, 0), (.20, .07), x=X, nu=3, nv=12, cap=.02))
    m.put('Weapons.Crane_Mast', g, 'boom_1')
    # plates down its forward face and its outer cheek
    B_ = Loft([bm(.10), bm(.70), bm(1.70), bm(LB1 - .40)], [(.33, .44), (.36, .53), (.36, .55), (.32, .45)], 3.2, x=X)
    # which v is the forward face
    f0 = min(np.arange(4) / 4, key=lambda v: -float(np.dot(B_.at(.5, v) - bm(LB1 / 2), bn1)))
    k0 = min(np.arange(4) / 4, key=lambda v: float((B_.at(.5, v) - bm(LB1 / 2))[0]))
    for i, (u0, u1, mt) in enumerate(((.40, .72, 'ivory'), (.70, 1.0, 'red'))):
        P_ = Offset(Sub(B_, (u0, u1), (f0 - .115, f0 + .115)), lambda u, v: .02 + .05 * np.asarray(1 - u))
        g = shell(P_, .045, .14, .10, bead=.036, mat=mt, label=f'mast{i}', feats=[feat('hatch', .5, .5, .34, .28, .08)] if i == 0 else [feat('groove', .5, .5, .40, .30, .09)])
        for u in (.12, .88):
            for v in (.12, .88):
                g.add(bolt(P_.frame(u, v, .002), .024))
        m.put(f'Weapons.Crane_Mast_Face_{i + 1}_Armor', g, 'boom_1')
    P_ = Sub(B_, (.16, .86), (k0 - .095, k0 + .095))
    g = shell(P_, .045, .15, .10, bead=.038, mat='ivory', label='mastcheek', feats=[feat('hatch', .25, .5, .30, .30, .08), feat('groove', .58, .5, .56, .34, .09)] + slots(.88, .5, 4, .07, .030, .26, 'u'))
    for u in (.06, .42, .94):
        for v in (.10, .90):
            g.add(bolt(P_.frame(u, v, .002), .024))
    m.put('Weapons.Crane_Mast_Cheek_Armor', g, 'boom_1')
    g = Geo()
    for o, r, mt in ((-.10, .046, 'hose'), (0, .046, 'hosered'), (.10, .046, 'hose')):
        g.add(tube([v3(BX + o, B0[1] + .52, 6.34), bm(.20, -.62, o), bm(.90, -.56, o), bm(1.90, -.52, o), bm(LB1 - .30, -.58, o), bj(-.18, .60, o), bj(.45, .52, o)], r, 9, mt, rib=r * 1.15, collars=[0, 1]))
    for a in (.66, 2.02):
        g.add(box(.36, .16, .06, .012, _plane(bm(a, -.52), X, bn1), 'steel'))
    m.put('Weapons.Crane_Hoses', g, 'boom_1')
    for n in ('mast_l', 'mast_r'):
        ram(m, CYL, n, f'Weapons.Ram_{n}_barrel', f'Weapons.Ram_{n}_rod')


def jib(m):
    g = solid(JIB, 18, 26, .04, 'frame')
    g.add(cyl(.34, -.27, .27, .03, 28, frame(B1, X, Z), 'frame'))
    g.add(bearing(frame(B1, X, Z), .25, .90, 'bronze', 'frame', 10))
    g.add(clevis(B2, X, -bd2, .27, .46, .085, .56))
    # upper chord with its lattice
    ch = [bj(-.90, .30), bj(-.34, .74), bj(.40, .88), bj(1.40, .78), bj(2.05, .60), bj(2.75, .30)]
    g.add(solid(Loft(ch, [(.055, .055)] * 6, 2, x=X), 24, 12, .015, 'steel'))
    knots = [(-.60, -.45), (.05, -.30), (.05, .45), (.75, .45), (.75, 1.15), (1.45, 1.15), (1.45, 1.80), (2.12, 1.80)]
    cu = Crv_(ch)
    for a, b_ in knots:
        for e in (-1, 1):
            g.add(beam(bj(b_, .30, e * .17), cu(a), (.026, .026), (.024, .024), x=X, n=2.2, nu=2, nv=8, cap=.004, mat='steel'))
    for e in (-1, 1):
        for a in (.62, 1.20, 1.78, 2.36, 2.94):
            r = .115 - .012 * a
            g.add(lathe([(r * 1.25, 0), (r * 1.25, .03), (r, .038), (r * .93, -.03, 'dark'), (0, -.03)], 18, frame(bj(a, 0, e * (.228 - .014 * a)), X * e, Y), 'frame'))
    for x in (.279, -.279):
        q = CYL['jib_l' if x > 0 else 'jib_r']['b']
        g.add(trunnion(q, q - X * np.sign(x) * .16, .072))
    g.add(lug(CYL['wrist']['a'], X, -bn2, .11, .19, .045, .30))
    m.put('Weapons.Jib', g, 'boom_2')
    # counterweight: five cast slabs on tie rods, hung behind the elbow
    g = Geo()
    for i in range(5):
        a = -1.16 - .185 * i
        h, w = .60 - .035 * i, .56 - .030 * i
        o = [(-w, -h * .55), (-w * .72, -h * 1.05), (w * .72, -h * 1.05), (w, -h * .55), (w, h * .30), (w * .66, h * .72), (-w * .66, h * .72), (-w, h * .30)]
        g.add(prism(o, .155, .030, fr(bj(a, -.04), bn2, bd2), ('red', 'ivory')[i % 2], mid=True))
    for x in (-.36, .36):
        for n in (-.40, .26):
            g.add(cyl(.032, -.02, 1.06, .006, 10, frame(bj(-1.02, n - .04, x * (1 if n < 0 else .8)), -bd2, X), 'steel'))
            g.add(cyl(.060, 1.0, 1.05, .010, 6, frame(bj(-1.02, n - .04, x * (1 if n < 0 else .8)), -bd2, X), 'bronze'))
    g.add(tube([bj(-1.25, .42, -.10), bj(-1.35, .62, -.10), bj(-1.35, .62, .10), bj(-1.25, .42, .10)], .026, 8, 'steel', smooth=False))
    m.put('Weapons.Counterweight', g, 'boom_2')
    # roof plates between the chord and the box
    B_ = Loft([bj(.10), bj(.80), bj(2.10), bj(LB2 - .46)], [(.33, .42), (.32, .42), (.27, .36), (.23, .31)], 3.0, x=X)
    k0 = min(np.arange(4) / 4, key=lambda v: float((B_.at(.5, v) - B_.path(np.array([1.5]))[0])[0]))
    for i, (u0, u1, mt) in enumerate(((.02, .36, 'red'), (.34, .68, 'ivory'), (.66, .98, 'ivory'))):
        P_ = Offset(Sub(B_, (u0, u1), (k0 - .125, k0 + .125)), lambda u, v: .012 + .045 * np.asarray(1 - u))
        g = shell(P_, .040, .13, .10, bead=.034, mat=mt, label=f'jib{i}', feats=[feat('hatch', .52, .5, .34, .28, .07)] if i != 1 else [feat('groove', .5, .5, .50, .32, .08)] + slots(.88, .5, 3, .07, .030, .22, 'u'))
        for u in (.10, .90):
            for v in (.10, .90):
                g.add(bolt(P_.frame(u, v, .002), .022))
        m.put(f'Weapons.Jib_Cheek_{i + 1}_Armor', g, 'boom_2')
    g = Geo()
    for o, mt in ((.13, 'hose'), (.21, 'hosered')):
        g.add(tube([bj(.45, .44, o), bj(1.10, .40, o), bj(2.0, .36, o), bj(3.0, .34, o), bj(LB2 - .15, .46, o), v3(BX + o, -2.62, 10.33), v3(BX + o * 1.3, -2.88, 10.12)], .040, 9, mt, rib=.046, collars=[0, 1]))
    m.put('Weapons.Jib_Hoses', g, 'boom_2')
    for n in ('jib_l', 'jib_r', 'wrist'):
        ram(m, CYL, n, f'Weapons.Ram_{n}_barrel', f'Weapons.Ram_{n}_rod')


def Crv_(P):
    """point of the polyline P at a given distance along the jib"""
    P = np.asarray(P, float)
    a = (P - B1) @ bd2
    return lambda s: np.array([np.interp(s, a, P[:, i]) for i in range(3)])


def chain_path():
    """centre line of the chain round the bar: out along the convex back, round the point, home along the cutting edge"""
    A = [SICKLE.at(u, .75, .030) for u in np.linspace(.0, .985, 60)]
    B_ = [SICKLE.at(u, .25, .030) for u in np.linspace(.985, .0, 60)]
    t = SICKLE.at(1., .75) * .5 + SICKLE.at(1., .25) * .5 + v3(0, .02, -.10)
    return np.array(A + [t] + B_)


def sickle(m):
    R0 = v3(BX, -3.02, 9.86)                                      # the driving sprocket's shaft
    g = solid(Loft([B2 + v3(0, .02, 0), B2 + v3(0, -.36, -.06), R0 + v3(0, .10, 0), R0 + v3(0, -.40, -.03)], [(.20, .27), (.20, .30), (.22, .46), (.12, .44)], 3.4, x=X), 9, 24, .04, 'frame')
    g.add(cyl(.25, -.22, .22, .02, 24, frame(B2, X, Z), 'frame'))
    g.add(bearing(frame(B2, X, Z), .19, .66, 'bronze', 'frame', 8))
    g.add(lug(CYL['wrist']['b'], X, (0, -.1, -1), .11, .19, .045, .36))
    for e in (-1, 1):
        F = frame(R0 + X * e * .20, X * e, Z)
        g.add(lathe([(.50, -.04), (.52, 0), (.52, .10), (.44, .15), (.30, .17), (.30, .22)], 32, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .12), .475, 14, .020))
        g.add(servo(F @ T(0, 0, .16), .23, .44 if e < 0 else .34))
    g.add(tube([R0 + v3(-.24, .30, .34), R0 + v3(-.50, .34, .20), R0 + v3(-.62, .18, .05)], .030, 8, 'hose', rib=.035, collars=[0, 1]))
    g.add(bottle(frame(B2 + v3(-.26, -.30, .10), (0, -1, -.10), X), .085, .46, 'cream'))      # chain oil
    g.add(tube([B2 + v3(-.26, -.84, .06), B2 + v3(-.24, -1.02, .16), SICKLE.at(.06, .75, .10) + v3(-.04, 0, 0)], .014, 7, 'bronze'))
    m.put('Weapons.Sickle_Gear_Case', g, 'sickle')
    # bar: a forged crescent, thick along its middle, with lightening dishes
    g = solid(SICKLE, 30, 26, .02, 'steel')
    us = np.linspace(.02, .93, 14)
    g.add(solid(Loft([SICKLE.at(u, .75) * .5 + SICKLE.at(u, .25) * .5 for u in us], [(.20 - .13 * u, .115 - .045 * u) for u in us], 2.6, x=[SICKLE.at(u, .75) - SICKLE.at(u, .25) for u in us]), 26, 14, .02, 'frame'))
    for u in (.16, .29, .42, .55, .67, .78):
        c = SICKLE.at(u, .75) * .5 + SICKLE.at(u, .25) * .5
        w = float(np.linalg.norm(SICKLE.at(u, .75) - SICKLE.at(u, .25)))
        for e in (-1, 1):
            g.add(lathe([(w * .165, 0), (w * .165, .012), (w * .135, .020), (w * .125, -.02, 'dark'), (0, -.02)], 20, frame(c + X * e * (.112 - .045 * u), X * e, Z), 'bronze'))
    # guide rails that hold the chain on, either side of both edges
    for v in (.75, .25):
        for e in (-1, 1):
            P = [SICKLE.at(u, v, -.045) + X * e * (.080 - .028 * u ** 3) for u in np.linspace(.03, .97, 26)]
            g.add(solid(Loft(P, [(.026, .040)] * 26, 3.4, x=X), 34, 6, .006, 'bronze' if v == .25 else 'steel'))
    m.put('Weapons.Sickle_Bar', g, 'sickle')
    # chain
    P = chain_path()
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    pitch = .150
    n = int(s[-1] / pitch)
    at = lambda q: np.array([np.interp(q, s, P[:, i]) for i in range(3)])
    g = Geo()
    mid = SICKLE.path(np.array([3.]))[0]
    for i in range(n):
        a, b_ = at(i * s[-1] / n), at((i + 1) * s[-1] / n)
        t = unit(b_ - a)
        # outwards = away from the bar's centre line
        k = int(np.argmin(np.linalg.norm(CL - (a + b_) / 2, axis=1)))
        o = unit((a + b_) / 2 - CL[k] - t * np.dot((a + b_) / 2 - CL[k], t))
        F = fr((a + b_) / 2, o, X)                               # local y out, z across, x along
        if np.dot(F[:3, 0], t) < 0:
            F = fr((a + b_) / 2, o, -X)
        L = float(np.linalg.norm(b_ - a))
        z = .040 if i % 2 else .056
        for e in (-1, 1):
            g.add(prism(link2d((-L / 2, 0), .034, (L / 2, 0), .034, 1., 5), .014, .003, F @ T(0, 0, e * z - .007), 'steel'))
        g.add(cyl(.018, -.066, .066, .004, 8, F @ T(-L / 2, 0, 0), 'chrome'))
        if i % 2 == 0:                                           # cutter: a hooked tooth leaning into the cut
            g.add(prism([(-.075, .02), (.055, .02), (.085, .085), (.105, .185), (.050, .165), (.0, .105), (-.055, .085)], .078, .008, F, 'chrome' if i % 4 else 'steel', mid=True))
        else:                                                    # raker
            g.add(prism([(-.050, .02), (.050, .02), (.040, .085), (-.030, .085)], .060, .006, F, 'bronze', mid=True))
    m.put('Weapons.Saw_Chain', g, 'sickle')
    # back guard over the returning run, leaving the point bare
    us = np.linspace(0, .66, 11)
    P = [SICKLE.at(u, .75, -.06) for u in us]
    up = [SICKLE.at(u, .75) - SICKLE.at(u, .25) for u in us]
    G_ = Loft(P, [(.36 - .10 * u, .30, .20 - .05 * u, .20 - .05 * u) for u in us], 2.6, x=up, phase=.25)
    for i, (u0, u1, mt) in enumerate(((0, .36, 'ivory'), (.345, .70, 'red'), (.685, 1., 'ivory'))):
        Sg = Offset(Sub(G_, (u0, u1), (.545, .955)), lambda u, v: .0 + .035 * np.asarray(u))
        g = shell(Sg, .040, .14, .07, bead=.036, mat=mt, label=f'guard{i}', feats=[feat('groove', .5, .22, .70, .16, .06), feat('groove', .5, .78, .70, .16, .06)] + slots(.5, .5, 5, .16, .10, .034, 'u'))
        for u in (.08, .5, .92):
            for v in (.10, .90):
                g.add(bolt(Sg.frame(u, v, .002), .022))
        m.put(f'Weapons.Sickle_Guard_{i + 1}_Armor', g, 'sickle')
    g = Geo()
    for u in (.05, .20, .34, .48, .61):
        c = SICKLE.at(u, .75, -.16)
        for e in (-1, 1):
            g.add(beam(c + X * e * .07, SICKLE.at(u, .75, -.02) + X * e * .175, (.040, .022), x=unit(SICKLE.at(u + .01, .75) - SICKLE.at(u, .75)), nu=3, nv=8, cap=.006, mat='frame'))
            g.add(bolt(frame(c + X * e * .085, X * e, Z), .024))
    m.put('Weapons.Sickle_Guard_Brackets', g, 'sickle')


CL = np.array([SICKLE.at(u, .75) * .5 + SICKLE.at(u, .25) * .5 for u in np.linspace(0, 1, 160)])


def build(m):
    pedestal(m)
    mast(m)
    jib(m)
    sickle(m)
