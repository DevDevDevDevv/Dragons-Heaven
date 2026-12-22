"""Courser hull: keel spar, engine core, overlapping gill plates, the jointed neck with its sensor mask, the tail boom"""
from cs_common import *

U = uy                                                           # short for "the hull at y = ..."
rib = lambda y, h, v0=.0, v1=1., n=29: [HULL.at(U(y), v % 1., h) for v in np.linspace(v0, v1, n)]


def core(m):
    # keel spar and shoulder yoke: what everything hangs on
    g = solid(Loft([(0, -.62, 5.24), (0, .10, 5.30), (0, .90, 5.44), (0, 1.70, 5.70), (0, 2.36, 6.02)], [(.42, .13), (.40, .20), (.34, .22), (.27, .20), (.20, .17)], 3.2, x=X), 14, 20, .04, 'frame')
    g.add(solid(Loft([(-1.02, -.28, 6.06), (-.60, -.28, 6.10), (0, -.28, 6.16), (.60, -.28, 6.10), (1.02, -.28, 6.06)], [(.20, .20), (.19, .19), (.22, .16), (.19, .19), (.20, .20)], 3., x=Y), 14, 18, .03, 'frame'))
    for s in (-1, 1):
        g.add(beam((s * .46, -.30, 5.98), (s * .34, .02, 5.36), (.10, .13), (.12, .14), x=Y, nu=5, nv=14))
        g.add(beam((s * .50, -.28, 6.10), (s * .38, 1.10, 6.34), (.07, .09), (.06, .08), x=X, nu=6, nv=12))
        k = 'sho_l' if s > 0 else 'sho_r'
        F = frame(J[k] - v3(s * .10, 0, 0), (s, 0, 0), Z)
        g.add(lathe([(.21, -.24), (.27, -.21), (.30, -.14), (.30, .0), (.27, .03), (.23, .03), (.215, .0, 'dark'), (0, .0)], 26, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .03), .25, 10, .017))
    for y, r in ((-.52, .11), (.62, .10), (1.42, .10)):         # hoop frames
        P = rib(y, -.10 if y > 0 else -.12, .13 if y < 0 else .0, .87 if y < 0 else 1.)
        g.add(solid(Loft(P, [(.050, .036)] * len(P), 3.4, x=Y), 34, 8, .008, 'frame'))
    m.put('Torso.Keel_and_Yoke', g, 'chest')
    # engine: a can-annular turbine lying in the back of the hull, breathing through the gills
    F = frame((0, -.10, 5.98), (0, 1, .045), Z)
    g = lathe([(.0, -.02), (.30, -.02), (.42, .05), (.46, .14), (.46, .24), (.40, .28, 'steel'), (.40, .40), (.50, .46, 'frame'), (.52, .56), (.52, .64), (.44, .70, 'bronze'), (.42, 1.20), (.47, 1.24, 'frame'), (.47, 1.34), (.40, 1.40, 'steel'), (.33, 1.80), (.36, 1.84), (.36, 1.92), (.28, 1.98), (.24, 2.30, 'dark'), (0, 2.30)], 36, F, 'frame')
    g.add(bolt_ring(F @ T(0, 0, .64), .485, 18, .013))
    g.add(bolt_ring(F @ T(0, 0, 1.34), .435, 16, .012))
    for k in range(9):                                           # burner cans
        a = 2 * pi * k / 9
        c = F @ T(.43 * cos(a), .43 * sin(a), 0)
        g.add(lathe([(.04, .72), (.085, .75), (.095, .82), (.095, 1.08), (.07, 1.16), (.03, 1.18)], 12, c, 'bronze'))
        g.add(tube(xf(F, [(.50 * cos(a), .50 * sin(a), .66), (.56 * cos(a), .56 * sin(a), .74), (.54 * cos(a), .54 * sin(a), .84)]), .016, 6, 'steel'))
    a = np.linspace(0, 2 * pi, 33)
    g.add(tube(xf(F, np.stack([.56 * np.cos(a), .56 * np.sin(a), np.full(33, .66)], 1)), .018, 7, 'steel', smooth=False, caps=False))
    g.add(gearcase(fr((-.10, .46, 5.48), Z, -Y), (0, 0), .15, (.28, .04), .11, .12))
    g.add(pump(frame((.34, .60, 5.52), (.3, .9, .1), Z), .085, .30))
    g.add(bottle(frame((-.44, .92, 5.56), (0, 1, .10), Z), .080, .56, 'red'))
    g.add(bottle(frame((.44, .98, 5.60), (0, 1, .12), Z), .075, .50, 'cream'))
    m.put('Internals.Turbine', g, 'chest')
    g = Geo()
    for P, r, mt_ in (([(-.52, -.10, 5.62), (-.70, .30, 5.62), (-.62, .90, 5.60), (-.46, 1.50, 5.72)], .036, 'hose'),
                      ([(.52, -.10, 5.66), (.70, .24, 5.70), (.66, .80, 5.70), (.48, 1.56, 5.80)], .034, 'hosered'),
                      ([(-.30, -.40, 6.28), (-.40, .20, 6.56), (-.34, .90, 6.60), (-.24, 1.60, 6.52)], .030, 'hose'),
                      ([(.34, -.40, 6.28), (.44, .30, 6.58), (.38, 1.0, 6.62), (.26, 1.60, 6.54)], .030, 'hosered'),
                      ([(.20, -.44, 5.38), (.36, -.04, 5.18), (.44, .30, 5.06)], .030, 'hose'),
                      ([(-.20, -.44, 5.38), (-.36, -.04, 5.18), (-.44, .30, 5.06)], .030, 'hosered')):
        g.add(tube(P, r, 9, mt_, rib=r * 1.2, collars=[0, 1]))
    m.put('Internals.Hull_Lines', g, 'chest')


def plates(m):
    # forward keel: the shell the pilot sits in, with the big opening the lift comes down through
    k = CAN_V[0] - .003
    y0, y1 = HOLE_Y
    fr_ = Sub(HULL, (0., U(y0) - .003), (-k, k))
    g = shell(fr_, .060, .125, 0, bead=.040, mat='cream', label='keelfront', feats=slots(.55, .74, 3, .07, .030, .15, 'u') + slots(.55, .26, 3, .07, .030, .15, 'u'))
    for v in (.03, .20, .80, .97):
        g.add(bolt(fr_.frame(.90, v, .002), .022))
    m.put('Torso.Keel_Front_Armor', g, 'chest')
    ys = np.linspace(0, 1, 7)
    a, b = U(y0), U(-.52)
    from_u = lambda u: float(np.interp(u, [U(y) for y in np.linspace(y0, -.52, 40)], np.linspace(y0, -.52, 40)))
    edge = [vx(from_u(a + (b - a) * t), HOLE_X) for t in ys]
    ud = lambda y: (U(y) - a) / (b - a)
    for s in (1, -1):
        lo = Sub(HULL, (a, [b, b + .004, b]), (edge, k) if s < 0 else ([1 - e for e in edge], 1 - k))
        g = shell(lo, .060, .130, 0, su=[(ud(-1.36), .028, .022)], bead=.042, mat='cream' if s > 0 else 'ivory', label='keel' + sd(s), feats=[feat('hatch', ud(-1.88), .52, .56, .34, .09), feat('groove', ud(-.98), .52, .32, .40, .08)])
        for y in (-2.34, -1.50, -1.22, -.62):
            for v in (.07, .93):
                g.add(bolt(lo.frame(ud(y), v, .002), .022))
        m.put(f'Torso.Keel_Armor_{sd(s)}', g, 'chest')
    e = vx(-.60, HOLE_X) - .004
    br = Sub(HULL, (U(y1), b), (-e, e))
    g = shell(br, .060, .11, 0, bead=.036, mat='red', label='keelbridge')
    for v in (.12, .5, .88):
        g.add(bolt(br.frame(.5, v, .002), .018))
    m.put('Torso.Keel_Bridge_Armor', g, 'chest')
    # nose cap ahead of the canopy, with the neck's collar beneath
    c = U(-2.88)
    n_ = Sub(HULL, ([.0, 0, .0], [c - .004, c, c - .004]), (CAN_V[0] - .003, CAN_V[1] + .003))
    g = shell(n_, .055, .11, 0, bead=.040, mat='cream', label='nosecap', feats=[feat('groove', .62, .5, .16, .30, .06)])
    m.put('Torso.Nose_Armor', g, 'chest')
    g = solid(Loft([(0, -3.44, 5.51), (0, -3.36, 5.515), (0, -3.26, 5.53)], [(.10, .08), (.155, .115), (.16, .12)], 2.2, x=X), 5, 20, .02, 'frame')
    g.add(lathe([(.05, 0), (.075, .02), (.075, .05), (.06, .06), (.055, .03, 'lens'), (0, .045, 'lens')], 16, frame((0, -3.43, 5.51), -Y, Z), 'bronze'))
    m.put('Torso.Nose_Casting', g, 'chest')
    # dorsal cowl behind the canopy: a hunch with a deep spine groove and exhaust louvres
    a, b = U(-.60), U(1.62)
    d = Offset(Sub(HULL, ([a, a + .008, a], [b - .02, b, b - .02]), (.315, .685)), .030)
    u = lambda y: (U(y) - a) / (b - a)
    g = shell(d, .055, .15, .10, su=[(u(.42), .032, .026)], bead=.048, mat='blue', label='cowl',
              feats=[feat('groove', u(-.08), .5, .62, .26, .09), feat('hatch', u(-.08), .20, .44, .34, .08), feat('hatch', u(-.08), .80, .44, .34, .08)] + slots(u(.98), .30, 5, .095, .036, .32, 'u') + slots(u(.98), .70, 5, .095, .036, .32, 'u'))
    for y in (-.50, .24, .58, 1.46):
        for v in (.05, .95):
            g.add(bolt(d.frame(u(y), v, .002), .024))
    m.put('Torso.Cowl_Armor', g, 'chest')
    # gills: four lapped plates down each flank, standing off further towards the rear edge so that air gets in behind each one
    for s in (1, -1):
        g, w = Geo(), Geo()
        for i in range(4):
            y0, y1 = -.56 + .50 * i, .16 + .50 * i
            va, vb = (.695, .870 - .012 * i) if s > 0 else (.130 + .012 * i, .305)
            o = .022 + .030 * (3 - i) / 3
            base = Sub(HULL, (U(y0), U(y1)), (va, vb))
            pl = Offset(base, .055 + .016 * i)
            col = (('blue', 'ivory', 'blue', 'cream') if s > 0 else ('ivory', 'blue', 'blue', 'red'))[i]
            g.add(shell(pl, .038, .115, .34, bead=.034, mat=col, label=f'gill{i}' + sd(s), feats=[feat('groove', .40, .5, .26, .52, .08)] if i % 2 == 0 else slots(.45, .5, 4, .075, .030, .30, 'u')))
            for uu, vv in ((.16, .14), (.16, .86), (.80, .10), (.80, .90)):
                g.add(bolt(pl.frame(uu, vv, .002), .020))
                w.add(cyl(.028, -.13, -.03, .006, 10, pl.frame(uu, vv, 0), 'steel'))
        m.put(f'Armor.Gills_{sd(s)}', g, 'chest')
        # the frame behind them: two stringers and the intake screen
        for v in ((.72, .84) if s > 0 else (.16, .28)):
            P = [HULL.at(U(y), v, -.05) for y in np.linspace(-.52, 1.72, 9)]
            w.add(solid(Loft(P, [(.040, .032)] * 9, 3.4, x=Z), 14, 8, .008, 'frame'))
        for k in range(12):
            y = -.42 + .17 * k
            P = [HULL.at(U(y), v, -.085) for v in (np.linspace(.70, .86, 5) if s > 0 else np.linspace(.14, .30, 5))]
            w.add(tube(P, .013, 6, 'steel'))
        m.put(f'Internals.Gill_Frame_{sd(s)}', w, 'chest')
    # after keel: two boat-shaped plates below the turbine, behind the hips
    a, b = U(.86), U(2.30)
    k = Sub(HULL, ([a + .012, a, a + .012], [b, b, b]), (-.155, .155))
    g = shell(k, .050, .13, .10, su=[(.52, .028, .022)], sv=[(.5, .026, .02)], bead=.040, mat='cream', label='afterkeel', feats=slots(.26, .27, 4, .085, .034, .20, 'u') + slots(.26, .73, 4, .085, .034, .20, 'u'))
    for uu in (.10, .44, .60, .90):
        for v in (.08, .92):
            g.add(bolt(k.frame(uu, v, .002), .022))
    m.put('Torso.After_Keel_Armor', g, 'chest')
    for s in (1, -1):
        a, b = U(1.48), U(2.36)
        q = Offset(Sub(HULL, ([a + .01, a, a + .01], [b, b, b]), (.675, .845) if s > 0 else (.155, .325)), .015)
        g = shell(q, .042, .12, .26, bead=.036, mat='blue' if s > 0 else 'ivory', label='quarter' + sd(s), feats=[feat('hatch', .5, .5, .34, .28, .08)])
        for uu, v in ((.14, .14), (.14, .86), (.86, .14), (.86, .86)):
            g.add(bolt(q.frame(uu, v, .002), .020))
        m.put(f'Torso.Quarter_Armor_{sd(s)}', g, 'chest')


# ------------------------------------------------------------------ neck and mask
N0, N1 = J['neck'], J['head']
HDIR = unit(J['head_end'] - J['head'])


def neck(m):
    g = Geo()
    F = frame((0, -2.80, 5.27), (0, -.86, -.32), X)
    g.add(lathe([(.17, -.12), (.25, -.08), (.27, -.02), (.27, .05), (.22, .08), (.18, .06, 'dark'), (0, .06)], 26, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, .07), .235, 10, .014))
    m.put('Head.Neck_Collar', g, 'chest')
    d = unit(N1 - N0)
    L = float(np.linalg.norm(N1 - N0))
    g = ball(N0, .15, d, 'bronze', 8, 20)
    n = 5
    for i in range(n):                                           # vertebrae with rubber discs between them
        p = N0 + d * (.13 + (L - .22) * i / (n - 1))
        F = frame(p, d, X)
        r = .125 - .006 * i
        g.add(lathe([(.05, -.055), (r, -.055), (r * 1.12, -.035), (r * 1.12, .015), (r, .035), (.05, .035)], 20, F, 'frame'))
        g.add(cyl(r * .92, .035, .062, .008, 18, F, 'rubber'))
        for e in (-1, 1):
            g.add(box(.085, .055, .060, .010, F @ T(e * r * 1.25, 0, -.01), 'steel'))
    for e in (-1, 1):
        g.add(tube([N0 + v3(e * .19, .05, .04), N0 + d * L * .4 + v3(e * .21, 0, .04), N0 + d * L * .95 + v3(e * .13, 0, .03)], .021, 8, 'hose' if e > 0 else 'hosered', rib=.026, collars=[0, 1]))
        a, b = N0 + v3(e * .13, .02, -.15), N0 + d * L * .86 + v3(e * .10, 0, -.15)
        B, RD = hydraulic(a, b, .032, X, .56, 'frame', ribs=1)
        g.add(B)
        g.add(RD)
    m.put('Head.Neck', g, 'neck')


def head(m):
    c = lambda a, up=0., x=0.: N1 + HDIR * a + v3(0, 0, 1) * up + X * x
    # skull: a long narrow case; the mask is a separate shell carried ahead of it
    g = solid(Loft([c(-.16, .02), c(.06, .04), c(.50, .03), c(.92, -.01)], [(.13, .12), (.20, .17), (.17, .14), (.09, .08)], 2.8, x=X), 10, 18, .03, 'frame')
    g.add(bearing(frame(N1 + v3(0, 0, .02), X, Z), .13, .44, 'bronze', 'frame', 6))
    for a in (.22, .38, .54):
        g.add(box(.44 - .16 * a, .035, .30 - .16 * a, .010, frame(c(a, .03), Z, X) @ R('X', 0), 'steel'))
    m.put('Head.Skull_Frame', g, 'head')
    MK = Loft([c(-.34, .26), c(-.10, .22), c(.28, .14), (c(.74, .05)), c(1.14, -.07), c(1.42, -.22), c(1.54, -.34)],
              [(.05, .05, .03, .05), (.22, .22, .10, .22), (.29, .29, .15, .30), (.23, .23, .14, .22), (.13, .13, .10, .14), (.06, .06, .055, .07), (.016, .016, .018, .02)], [2.0, 2.1, 2.2, 2.2, 2.1, 2.0, 2.0], x=X, phase=.25, bumps=[(.38, .5, .18, .08, .03)])
    k = Sub(MK, (.0, 1.), ([.17, .13, .16, .20], [.83, .87, .84, .80]))
    f = [feat('hole', .47, .285, .30, .105, .05, lip=.024), feat('hole', .47, .715, .30, .105, .05, lip=.024), feat('groove', .30, .5, .34, .16, .06)] + slots(.72, .5, 3, .06, .022, .075, 'u')
    g = shell(k, .030, .080, .0, su=[(.62, .020, .016)], bead=.026, mat='ivory', label='mask', feats=f)
    for u_, v in ((.20, .12), (.20, .88), (.60, .08), (.60, .92)):
        g.add(bolt(k.frame(u_, v, .002), .013))
    m.put('Head.Mask_Armor', g, 'head')
    # optics: a cluster of three behind each slit, one large range lens slung under the chin on the right
    g = Geo()
    for e in (-1, 1):
        for i, (a, r) in enumerate(((.26, .046), (.40, .036), (.53, .030))):
            p = c(a, .075 - .03 * i, e * (.185 - .03 * i))
            g.add(lens(frame(p, v3(e * .72, -.68, .02), Z), r, .10, 'lens' if i else 'amber', 'frame'))
    F = frame(c(.42, -.23, -.10), HDIR, Z)
    g.add(lathe([(.06, -.34), (.10, -.30), (.115, -.24), (.115, .20), (.130, .23), (.130, .30), (.110, .31), (.102, .25, 'lens'), (.05, .27, 'lens'), (0, .275, 'lens')], 24, F, 'cream'))
    for z in (-.14, .08):
        g.add(ring(.110, .130, z - .02, z + .02, .005, 24, F, 'steel'))
        g.add(beam(xf(F, (0, .10, z)), c(.42 + z, -.05, -.05), (.05, .035), x=HDIR, nu=2, nv=8, cap=.006))
    g.add(tube([xf(F, (0, -.02, -.34)), c(-.02, -.28, -.09), c(-.14, -.12, -.05)], .020, 7, 'hose', rib=.024))
    m.put('Head.Sensors', g, 'head')
    # ears: two swept receiver blades, the left one longer
    for s in (1, -1):
        L = 1.36 if s > 0 else .98
        P = [c(.04, .16, s * .24), c(-.18, .28, s * .44), c(-.46 * L, .48, s * .74), c(-.80 * L, .78, s * 1.02), c(-1.02 * L, 1.06, s * 1.16)]
        A = Arch(P, (s * .25, 0, 1), [.05, .11, .13, .09, .012], [.015, .045, .055, .035, .004], n=2.1, out=(s, 0, 0))
        g = shell(A, .018, .07, .04, bead=.017, mat='red' if s > 0 else 'blue', label='ear' + sd(s), feats=[feat('groove', .46, .5, .34 * L, .075, .035)])
        g.add(cyl(.045, -.05, .05, .008, 14, frame(c(.0, .15, s * .22), X, Z), 'bronze'))
        for t in (.16, .30):
            g.add(beam(c(.02 - t * .4, .13 + .1 * t, s * .17), A.at(t, .5, -.02), (.02, .03), x=Z, nu=2, nv=8, cap=.004, mat='steel'))
        m.put(f'Head.Ear_{sd(s)}_Armor', g, 'head')


def guns(m):
    """twin machine guns under the chin of the hull, in a small ball mount"""
    g = Geo()
    C = v3(-.36, -2.74, 5.10)
    D = unit(v3(.03, -1, -.07))
    g.add(ball(C, .13, D, 'steel', 8, 20))
    g.add(box(.26, .34, .20, .04, T(*(C + v3(0, .22, .06))), 'frame'))
    g.add(box(.10, .26, .16, .02, T(*(C + v3(-.15, .20, .02))), 'green'))
    for e in (-1, 1):
        F = frame(C + X * (e * .062) + D * .05, D, Z)
        g.add(lathe([(0, 0), (.040, 0), (.044, .02), (.044, .16), (.034, .18), (.034, .62), (.040, .63), (.040, .76), (.026, .77), (.016, .70, 'dark'), (0, .70, 'dark')], 14, F, 'steel'))
        for i in range(6):
            g.add(ring(.030, .047, .20 + .065 * i, .225 + .065 * i, .004, 12, F, 'frame'))
    m.put('Weapons.Chin_Guns', g, 'chest')


# ------------------------------------------------------------------ tail: a sprung boom with a ring rudder
T0, T1 = J['tail'], J['tail_end']


def tail(m):
    d = unit(T1 - T0)
    L = float(np.linalg.norm(T1 - T0))
    up = unit(np.cross(X, d))
    up = up if up[2] > 0 else -up
    c = lambda a, f=0., x=0.: T0 + d * a + up * f + X * x
    g = lathe([(.18, -.30), (.27, -.26), (.30, -.18), (.30, -.04), (.25, .0), (.21, -.02, 'dark'), (0, -.02)], 26, frame(T0, d, X), 'frame')
    g.add(bolt_ring(frame(T0, d, X) @ T(0, 0, -.01), .265, 10, .015))
    m.put('Torso.Tail_Socket', g, 'chest')
    g = ball(T0, .19, d, 'bronze', 8, 22)
    n = 7
    for i in range(n):
        t = i / (n - 1)
        r = lerp(.170, .095, t)
        p = c(.20 + (L * .62) * t)
        F = frame(p, d, X)
        g.add(lathe([(.04, -.10), (r * .86, -.10), (r, -.075), (r * 1.06, .0), (r, .055), (r * .8, .075), (.04, .075)], 20, F, 'frame'))
        g.add(cyl(r * .78, .07, .12, .008, 18, F, 'rubber'))
        for e in (-1, 1):
            g.add(box(.05, .09, .07, .010, F @ T(e * r * 1.08, 0, -.01), 'steel'))
    g.add(beam(c(L * .64), c(L + .02), (.075, .085), (.05, .06), x=X, nu=5, nv=12))
    for e in (-1, 1):
        g.add(tube([c(-.02, .02, e * .24), c(.5, .02, e * .235), c(L * .62, .0, e * .14)], .018, 8, 'hose' if e > 0 else 'hosered', rib=.024, collars=[0, 1]))
        g.add(tube([c(.04, .19 * e), c(L * .4, .165 * e), c(L * .74, .09 * e)], .012, 6, 'steel', collars=[0, 1]))
    m.put('Torso.Tail_Boom', g, 'tail')
    # fin: a tall blade above, a short one below, both let into a ring nozzle
    RC = c(L * .86)
    F = frame(RC, d, up)
    g = lathe([(.30, -.20), (.335, -.18), (.36, -.06), (.36, .10), (.335, .20), (.305, .20), (.29, .08), (.285, -.08), (.30, -.20)], 34, F, 'cream')
    for a in range(0, 360, 60):
        w = F @ R('Z', a + 30)
        g.add(prism([(.07, -.05), (.29, -.09), (.29, .05), (.07, .06)], .018, .004, w @ R('X', 90) @ T(0, 0, -.009), 'steel'))
    g.add(lathe([(0, -.24), (.05, -.22), (.085, -.12), (.085, .10), (.05, .24), (0, .30)], 18, F, 'bronze'))
    m.put('Torso.Tail_Rotor_Ring', g, 'tail')
    for k, (P, W_, mt_, lb) in enumerate((([c(L * .70, .34), c(L * .80, .66), c(L * .95, 1.06), c(L * 1.16, 1.50), c(L * 1.36, 1.80)], [.20, .28, .25, .17, .02], 'red', 'finT'),
                                          ([c(L * .78, -.33), c(L * .88, -.62), c(L * 1.02, -.90), c(L * 1.14, -1.06)], [.17, .20, .14, .02], 'ivory', 'finB'))):
        for e in (1, -1):
            A = Arch([p + X * (e * w * .115) for p, w in zip(P, W_)], d, W_, [w * .11 for w in W_], n=2.0, out=(e, 0, 0))
            g_ = shell(A, .014, .09, .03, bead=0, mat=mt_, label=lb + ('L' if e > 0 else 'R'), su=[(.40, .020, .014)])
            g = g_ if e == 1 else g.add(g_) or g
        g.add(tube([p for p in P], [.03, .028, .022, .016, .008][:len(P)], 8, 'steel'))
        m.put(f'Torso.Tail_Fin_{"Upper" if k == 0 else "Lower"}_Armor', g, 'tail')


def build(m):
    core(m)
    plates(m)
    neck(m)
    head(m)
    guns(m)
    tail(m)
