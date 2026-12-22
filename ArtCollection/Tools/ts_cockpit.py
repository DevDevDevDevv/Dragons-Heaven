"""Thresher cockpit: a steel cabin in the after hull. The driver looks out through three vision blocks and a periscope, sealed in behind the
plate. Way in: the rear shell lifts on two rams, the tail door falls outwards and is a stair of two flights, and the chair runs back on its
rails and turns round to be sat in. Sized for a pilot of 1.70 m."""
from ts_common import *
from ts_legs import _plane

c = lambda x, y, z: SEAT + v3(x, y, z)                            # points about the pilot's hip, driving
uc = lambda y: uy(y, CAB)
LH = LID_HINGE
for _s, _S in ((1, 'l'), (-1, 'r')):
    cyl_def(CYL, f'lid_{_S}', 'hull', (_s * .78, LH[1] - .68, LH[2] - .76), 'lid', (_s * .78, LH[1] + .32, LH[2] - .47), .048, (.96, 1.47), port=(0, 0, 1), ribs=2)
V0, V1 = LID_V


def lid(m):
    U = (uy(LID_Y[0]), uy(LID_Y[1]))
    u = lambda y: (uy(y) - U[0]) / (U[1] - U[0])
    L_ = tele(HULL, U[0], U[1], V0, V1, .045, .035)
    f = [feat('hole', u(2.40), .5, .46, .72, .11, lip=.040), feat('hole', u(2.34), .165, .44, .32, .10, lip=.036), feat('hole', u(2.34), .835, .44, .32, .10, lip=.036),
         feat('hatch', u(1.72), .24, .34, .46, .09), feat('groove', u(1.72), .80, .32, .34, .09)] + slots(u(1.70), .52, 6, .10, .26, .042, 'v')
    g = shell(L_, .070, .15, .07, bead=.050, mat='ivory', label='lid', feats=f)
    for y in (1.46, 2.04, 2.84):
        for v in (.06, .34, .66, .94):
            g.add(bolt(L_.frame(u(y), v, .002), .026))
    m.put('Cockpit.Lid_Armor', g, 'lid')
    gl = shell(Offset(Sub(HULL, (uy(2.06), uy(2.72)), (V0 + .02, V1 - .02)), -.036), .018, .12, .10, mat='visor', mat_in='visor', label='')
    m.put('Cockpit.Lid_Glass', gl, 'lid')
    g = Geo()
    for v in (.345, .455, .545, .655):
        P = [HULL.at(uy(y), v, -.070) for y in np.linspace(1.42, 2.90, 9)]
        g.add(solid(Loft(P, [(.034, .034)] * 9, 3.4, x=Z), 14, 8, .008, 'frame'))
    for y in (1.44, 1.98, 2.78):
        P = [HULL.at(uy(y), v, -.070) for v in np.linspace(V0 + .015, V1 - .015, 13)]
        g.add(solid(Loft(P, [(.034, .030)] * 13, 3.4, x=Y), 18, 8, .008, 'frame'))
    for s in (1, -1):                                            # hinge arms reach over the frame to the pins
        x = s * .42
        g.add(solid(Loft([(x, LH[1], LH[2] + .01), top(x, LH[1] + .15, .155), top(x, LH[1] + .42, .135), top(x, LH[1] + .72, .115)], [(.055, .060), (.054, .050), (.050, .036), (.040, .022)], 3.4, x=X), 10, 12, .012, 'steel'))
        g.add(cyl(.075, -.075, .075, .010, 18, frame((x, LH[1], LH[2]), X, Z), 'steel'))
        for t in (.34, .60):
            g.add(bolt(T(*top(x, LH[1] + t, .172 - .06 * (t - .34))) @ R('X', -26), .022))
        q = CYL['lid_l' if s > 0 else 'lid_r']['b']
        g.add(lug(q, X, (0, .1, 1), .062, .10, .028, .14))
    P = [HULL.at(uy(2.80), v, -.13) for v in (.44, .455, .545, .56)]
    g.add(tube([P[0] + v3(0, 0, .06), P[1], P[2], P[3] + v3(0, 0, .06)], .016, 8, 'red', smooth=False))
    m.put('Cockpit.Lid_Frame', g, 'lid')
    # fixed half of the hinge, coaming and seal
    g = Geo()
    for s in (1, -1):
        for e in (-1, 1):
            x = s * .42 + e * .125
            g.add(solid(Loft([(x, LH[1], LH[2]), (x, LH[1] - .10, LH[2] - .02), (x, LH[1] - .34, LH[2] - .03)], [(.040, .075), (.040, .070), (.040, .035)], 3.4, x=X), 6, 12, .010, 'frame'))
            g.add(cyl(.080, -.045, .045, .010, 18, frame((x, LH[1], LH[2]), X, Z), 'frame'))
            g.add(bolt(frame((x + e * .046, LH[1], LH[2]), X * e, Z), .030))
        q = CYL['lid_l' if s > 0 else 'lid_r']['a']
        g.add(lug(q, X, (0, -.6, -1), .062, .10, .028, .18))
    ys = np.linspace(1.32, 2.955, 12)
    pl = Geo()
    for v in (V0 - .008, V1 + .008):
        A = [HULL.at(uy(y), v, -.055) for y in ys]
        B = [CAB.at(uc(y), v) for y in ys]
        S_ = Ruled(A, B)
        w_ = np.linalg.norm(A[6] - B[6])
        k_ = [feat('hatch', .50, .5, .36, w_ * .52, .06), feat('groove', .22, .5, .26, w_ * .46, .06)] + slots(.80, .5, 5, .055, .026, w_ * .42, 'u')
        pl.add(shell(S_, .040, .10, .03, bead=.022, mat='cream', mat_in='frame', label='coam' + ('R' if v < .5 else 'L'), feats=k_))
        g.add(solid(Loft(A, [(.045, .045)] * 12, 3.2, x=Z), 18, 8, .012, 'steel'))
        g.add(tube([a + v3(0, 0, .050) for a in A], .024, 8, 'rubber', n=30))
        for k in range(1, 11, 2):
            q = lerp(A[k], B[k], .55)
            g.add(bolt(frame(q, np.cross(A[k + 1] - A[k], B[k] - A[k]) * (1 if np.cross(A[k + 1] - A[k], B[k] - A[k])[2] > 0 else -1), Y), .020))
    for a, b in ((V0 - .008, .395), (.448, .552), (.605, V1 + .008)):
        vs = np.linspace(a, b, 9)
        pl.add(shell(Ruled([HULL.at(uy(1.32), v, -.055) for v in vs], [CAB.at(uc(1.32), v) for v in vs], (0, 1, 0)), .040, .10, .03, bead=.022, mat='cream', mat_in='frame', label=f'coam{int(a * 100)}', feats=[feat('groove', .5, .5, .50, .22, .06)]))
    vs = np.linspace(V0 - .008, V1 + .008, 21)
    g.add(tube([HULL.at(uy(1.33), v, -.005) for v in vs], .026, 8, 'rubber', n=36))
    m.put('Cockpit.Lid_Coaming', g, 'hull')
    m.put('Cockpit.Coaming_Plates', pl, 'hull')
    for n in ('lid_l', 'lid_r'):
        ram(m, CYL, n, f'Cockpit.Access_Ram_{n}_barrel', f'Cockpit.Access_Ram_{n}_rod')


def cabin(m):
    """walls, floor, bulkhead"""
    g = shell(Sub(CAB, (uc(-.80), uc(1.34)), (0, 1)), .028, .16, 0, closed=True, bead=0, mat='inner', mat_in='inner', label='')
    g.add(shell(Offset(Sub(CAB, (uc(1.32), uc(2.955)), (-.317, .317)), lambda u, v: .045 * np.exp(-((np.asarray(v) - .5) / .19) ** 4)), .028, .16, 0, bead=0, mat='inner', mat_in='inner', label=''))
    m.put('Cockpit.Cabin_Shell', g, 'hull')
    g = Geo()
    for y in (-.42, .56, 1.30, 2.16):                            # hoops
        vs = np.linspace(-.5, .5, 31) if y < 1.33 else np.linspace(-.312, .312, 23)
        g.add(solid(Loft([CAB.at(uc(y), v % 1., -.030) for v in vs], [(.034, .026)] * len(vs), 3.6, x=tuple(Y)), 34, 8, .008, 'frame'))
    for v in (.20, .80):                                         # stringers carrying the panels
        g.add(solid(Loft([CAB.at(uc(y), v, -.026) for y in np.linspace(-.70, 2.86, 12)], [(.026, .020)] * 12, 3.6, x=tuple(Z)), 18, 8, .006, 'frame'))
    m.put('Cockpit.Cabin_Hoops_Interior', g, 'hull')
    # quilted pads between the hoops, at the height of a shoulder
    g = Geo()
    for y0, y1 in ((-.34, .48), (.64, 1.22), (1.40, 2.06), (2.26, 2.82)):
        for a, b in ((.222, .285), (.715, .778)):
            for k in range(3):
                v = a + (b - a) * (k + .5) / 3
                P = [CAB.at(uc(y), v, -.030) for y in np.linspace(y0, y1, 5)]
                N_ = CAB.frame(uc((y0 + y1) / 2), v)[:3, 2]
                g.add(solid(Loft(P, [(.026, .070)] * 5, 2.4, x=tuple(N_)), 10, 12, .022, 'leather'))
    m.put('Cockpit.Wall_Pads_Interior', g, 'hull')
    # floor: tread plate on bearers, two channel rails for the chair
    g = Geo()
    g.add(box(1.36, 3.60, .030, .008, T(0, 1.10, FLOOR - .022), 'frame'))
    for i in range(24):
        y = -.62 + .148 * i
        for j in range(8):
            if abs(j - 3.5) in (1.5,):
                continue
            g.add(box(.085, .018, .008, .003, T(-.595 + .170 * j, y, FLOOR - .005) @ R('Z', 38 if (i + j) % 2 else -38), 'steel', base=False))
    m.put('Cockpit.Floor', g, 'hull')
    g = Geo()
    for x in (-.255, .255):
        for e in (-1, 1):
            g.add(box(.016, 2.42, .060, .004, T(x + e * .036, .98, FLOOR + .014), 'steel'))
        g.add(box(.110, 2.42, .014, .004, T(x, .98, FLOOR + .000), 'steel'))
        for y in (-.22, 2.18):
            g.add(box(.11, .05, .085, .012, T(x, y, FLOOR + .010), 'red'))
        for i in range(6):
            for e in (-1, 1):
                g.add(bolt(T(x + e * .062, -.12 + .44 * i, FLOOR - .006), .012))
    # rack the chair's motor climbs along
    g.add(box(.036, 2.30, .020, .003, T(0, .98, FLOOR + .000), 'steel'))
    for i in range(56):
        g.add(box(.034, .020, .014, .002, T(0, -.14 + .0405 * i, FLOOR + .014), 'steel', base=False))
    m.put('Cockpit.Chair_Rails', g, 'hull')
    # front bulkhead
    B_ = [CAB.at(uc(-.78), v) for v in np.arange(0, 1, 1 / 48)]
    g = prism([(p[0] * .985, (p[2] - 4.17) * .985) for p in B_], .040, .006, _plane((0, -.80, 4.17), X, Z), 'inner', mid=True)
    for x in (-.52, 0, .52):
        g.add(box(.05, .05, 1.70, .010, T(x, -.755, 4.18), 'frame'))
    for z in (3.62, 4.86):
        g.add(box(1.72, .045, .06, .010, T(0, -.755, z), 'frame'))
    m.put('Cockpit.Bulkhead_Panel', g, 'hull')


def panels(m):
    """the driving place: vision blocks at eye height, gauges beneath, periscope above"""
    g = Geo()
    E = c(0, -.05, .78)                                           # about the eyes
    for i, a in enumerate((-46, -23, 0, 23, 46)):                 # five desks round the pilot
        o = v3(E[0], E[1], 0) + Z_(a) @ v3(0, -.80, 0)
        F = _plane(o + v3(0, 0, 4.10), Z_(a) @ X, unit(v3(0, 0, 1) + (Z_(a) @ v3(0, -1, 0)) * .30))
        if np.dot(F[:3, 2], E - o) < 0:
            F = F @ R('Y', 180)
        g.add(box(.330, .34, .055, .014, F, 'frame'))
        g.add(box(.300, .31, .012, .004, F @ T(0, 0, .030), 'dark'))
        G_ = {0: ((-.08, .07, .055), (.075, .07, .055), (0, -.075, .060)), 1: ((0, .045, .085), (-.10, -.09, .034), (.0, -.09, .034), (.10, -.09, .034)),
              2: ((-.085, .055, .062), (.085, .055, .062), (0, -.03, .036), (-.10, -.095, .034), (.10, -.095, .034)), 3: ((0, .045, .085), (-.10, -.09, .034), (.10, -.09, .034)), 4: ((0, .07, .060),)}[i]
        for k, (x, y, r) in enumerate(G_):
            g.add(lathe([(r * 1.16, 0), (r * 1.16, .014), (r, .018), (r * .97, .009, 'cream'), (r * .3, .009), (0, .011, 'dark')], 20, F @ T(x, y, .036), 'steel'))
            g.add(box(r * .76, r * .10, .004, .001, F @ T(x, y, .050) @ R('Z', 30 + 61 * k + 40 * i) @ T(r * .30, 0, 0), 'red'))
        if i == 4:                                               # the last desk is switches
            for a_ in range(3):
                for b_ in range(3):
                    Q = F @ T(-.09 + .09 * a_, -.02 - .05 * b_, .036)
                    if (a_ + b_) % 3:
                        g.add(lathe([(0, 0), (.014, 0), (.014, .008), (.005, .012), (.004, .036), (.008, .040), (0, .050)], 8, Q @ R('X', 18 if a_ % 2 else -18), 'steel'))
                    else:
                        g.add(cyl(.015, 0, .016, .003, 10, Q, ('red', 'amber', 'green')[b_]))
        for x in (-.145, .145):
            for y in (-.15, .15):
                g.add(bolt(F @ T(x, y, .036), .008))
    for x in (-.50, .50):
        g.add(beam((x, -.36, 4.00), (x * 1.25, -.62, 3.80), (.030, .040), x=Z, nu=3, nv=8, cap=.006))
    for x, mt in ((-.42, 'hose'), (-.30, 'hosered'), (.26, 'hose'), (.36, 'hosered')):
        g.add(tube([(x, -.50, 3.98), (x * 1.1, -.60, 3.78), (x * 1.2, -.70, 3.56), (x * 1.3, -.74, 3.34)], .020, 7, mt, rib=.024, collars=[0]))
    m.put('Cockpit.Instrument_Desks', g, 'hull')
    # vision blocks: thick glass in rubber hoods, each with its forehead pad
    g = Geo()
    for a in (-30, 0, 30):
        o = v3(E[0], E[1], 0) + Z_(a) @ v3(0, -.76, 0) + v3(0, 0, 4.50)
        n = Z_(a) @ v3(0, 1, 0)
        F = _plane(o, Z_(a) @ X, Z)
        if np.dot(F[:3, 2], n) < 0:
            F = F @ R('Y', 180)
        g.add(box(.340, .185, .24, .020, F @ T(0, 0, -.14), 'frame'))
        for (sx, sy, x, y) in ((.340, .040, 0, .082), (.340, .040, 0, -.082), (.040, .200, .155, 0), (.040, .200, -.155, 0)):
            g.add(box(sx, sy, .090, .014, F @ T(x, y, .010), 'rubber'))
        g.add(box(.280, .130, .020, .004, F @ T(0, 0, -.012), 'amber'))
        g.add(solid(Loft([xf(F, (-.13, .130, .040)), xf(F, (0, .138, .034)), xf(F, (.13, .130, .040))], [(.028, .026)] * 3, 2.2, x=Z), 8, 10, .014, 'leather'))
        g.add(cyl(.018, 0, .05, .004, 10, frame(xf(F, (.19, .02, -.05)), F[:3, 0], Z), 'red'))
        g.add(beam(xf(F, (0, .06, -.16)), xf(F, (0, .60, -.10)) + v3(0, 0, 0), (.05, .035), x=F[:3, 0], nu=3, nv=8, cap=.006))
    m.put('Cockpit.Vision_Blocks_Panel', g, 'hull')
    # periscope, folded up over the middle block
    g = Geo()
    F = T(0, -.36, 0)
    g.add(lathe([(.0, 4.74), (.060, 4.74), (.070, 4.76), (.070, 4.90), (.050, 4.93), (.050, 5.24), (.095, 5.26), (.095, 5.34), (0, 5.34)], 20, F, 'steel'))
    g.add(box(.24, .15, .13, .020, T(0, -.335, 4.78), 'frame'))
    for x in (-.034, .034):
        g.add(lathe([(.020, 0), (.028, .01), (.028, .05), (.034, .075, 'rubber'), (.024, .080), (.020, .05, 'lens'), (0, .05, 'lens')], 12, frame((x, -.26, 4.785), Y, Z), 'steel'))
    for s in (-1, 1):
        g.add(tube([(s * .11, -.34, 4.78), (s * .19, -.33, 4.78), (s * .23, -.30, 4.75)], .014, 8, 'steel'))
        g.add(cyl(.020, 0, .10, .006, 10, frame((s * .225, -.305, 4.755), (s * .35, .4, -.6), X), 'rubber'))
    m.put('Cockpit.Periscope', g, 'hull')


def Z_(a):
    return R('Z', a)[:3, :3]


def fittings(m):
    g = Geo()
    # right wall: lever bank for the crane's slewing brake and the chain clutch
    F = _plane((-.80, .06, 3.86), Y, Z)
    if F[0, 2] < 0:
        F = F @ R('Y', 180)
    for k in range(4):
        y = -.24 + .15 * k
        o = v3(-.84, y, 3.62)
        g.add(box(.10, .11, .12, .012, T(*o), 'frame'))
        g.add(tube([o + v3(.02, 0, .05), o + v3(.055, .02 * (k % 2), .22), o + v3(.075, .05 * (k % 2) - .02, .34)], .011, 8, 'steel'))
        g.add(ball(o + v3(.076, .05 * (k % 2) - .02, .36), .027, Z, ('red', 'cream', 'red', 'dark')[k], 6, 12))
    # breaker box and radio on the left
    for z, y, h, mt in ((4.42, -.12, .30, 'green'), (4.06, .02, .24, 'cream')):
        g.add(box(.12, .40, h, .018, T(.895, y, z), mt))
        for i in range(4):
            g.add(cyl(.018, 0, .026, .004, 10, frame((.835, y - .13 + .085 * i, z + .05), -X, Z), 'dark' if i % 2 else 'red'))
        for i in range(4):
            g.add(box(.008, .30, .010, .002, T(.833, y, z - .10 + .024 * i), 'dark'))
    g.add(tube([(.86, .10, 4.28), (.84, .24, 4.18), (.86, .22, 4.12)], .013, 7, 'hose', rib=.017))
    # bottles, extinguisher, map pocket
    for y, mt in ((2.34, 'red'), (2.50, 'cream')):
        g.add(bottle(T(-.735, y, FLOOR + .12), .058, .44, mt))
    for z in (FLOOR + .22, FLOOR + .46):
        g.add(box(.10, .34, .026, .006, T(-.775, 2.42, z), 'steel'))
    P = [CAB.at(uc(2.55), .775, -.045), CAB.at(uc(2.55), .735, -.050)]
    g.add(solid(Loft([P[0], lerp(P[0], P[1], .5) - X * .02, P[1]], [(.20, .030), (.20, .042), (.19, .016)], 3.6, x=Y), 7, 14, .012, 'canvas'))
    for y in (2.48, 2.55, 2.60):
        q = P[1] - X * .004
        g.add(cyl(.016, -.04, .11, .003, 10, frame((q[0], y, q[2]), Z, X), 'cream'))
    m.put('Cockpit.Equipment', g, 'hull')
    g = lantern(T(*(CAB.at(uc(1.10), .5, -.04))), .30)
    g.add(cyl(.010, -.01, .06, .002, 8, T(*CAB.at(uc(1.10), .5, -.04)), 'steel'))
    m.put('Cockpit.Equipment_Lantern', g, 'hull')


def chair(m):
    """bucket seat on a turntable on a sled. Everything the pilot touches comes with it"""
    y = SEAT[1]
    zf = FLOOR
    g = Geo()
    for x in (-.255, .255):
        g.add(box(.050, .62, .050, .010, T(x, y, zf + .052), 'steel'))
        for dy in (-.24, .24):
            g.add(cyl(.026, -.030, .030, .005, 14, frame((x, y + dy, zf + .004), X, Z), 'chrome'))
    g.add(box(.56, .10, .040, .010, T(0, y - .20, zf + .070), 'frame'))
    g.add(box(.56, .10, .040, .010, T(0, y + .20, zf + .070), 'frame'))
    g.add(lathe([(0, zf + .052), (.235, zf + .052), (.250, zf + .065), (.250, zf + .092), (.200, zf + .098), (0, zf + .098)], 34, T(0, y, 0), 'frame'))
    g.add(servo(frame((-.10, y + .27, zf + .075), -X, Z), .045, .12))
    g.add(cyl(.050, -.018, .018, .004, 16, frame((0, y + .27, zf + .046), X, Z), 'bronze'))
    m.put('Cockpit.Access_Chair_Sled', g, 'sled')
    g = lathe([(0, zf + .100), (.225, zf + .100), (.235, zf + .108), (.235, zf + .130), (.150, zf + .142), (.120, zf + .17), (.100, zf + .30), (.150, zf + .335), (0, zf + .335)], 34, T(0, y, 0), 'steel')
    g.add(bolt_ring(T(0, y, zf + .128), .205, 12, .010))
    P = [(.108, zf + .175 + .024 * i + (.010 if j else 0)) for i in range(5) for j in range(2)]
    g.add(lathe([(.09, zf + .172)] + [(r + (.022 if k % 2 else 0), z, 'rubber') for k, (r, z) in enumerate(P)] + [(.09, zf + .30)], 26, T(0, y, 0), 'rubber'))
    g.add(box(.40, .36, .030, .010, T(0, y - .02, zf + .345), 'frame'))
    # two arms down to the pedals, a clear way between them
    for x in (-.175, .175):
        g.add(beam(c(x, -.12, -.17), c(x * 1.06, -.40, -.27), (.026, .034), (.024, .030), x=X, nu=3, nv=10, cap=.008, mat='steel'))
        g.add(beam(c(x * 1.06, -.38, -.27), c(x * 1.06, -.66, -.39), (.024, .030), (.020, .024), x=X, nu=3, nv=10, cap=.008, mat='steel'))
        p = c(x * 1.06, -.655, -.315)
        g.add(box(.125, .028, .235, .008, T(*p) @ R('X', 34), 'steel'))
        for k in range(4):
            g.add(box(.110, .012, .017, .003, T(*p) @ R('X', 34) @ T(0, .017, -.080 + .054 * k), 'rubber'))
        g.add(tube([xf(T(*p) @ R('X', 34), q) for q in ((-.075, .02, -.12), (-.075, .06, -.12), (.075, .06, -.12), (.075, .02, -.12))], .010, 7, 'red', smooth=False))
    m.put('Cockpit.Seat_Pedestal', g, 'seat')
    # bucket: deep wings either side, the back carries on up into a cowl over the head
    BK = Arch([c(0, .13, -.12), c(0, .25, .14), c(0, .33, .42), c(0, .38, .68), c(0, .38, .92)], X, [.29, .33, .34, .27, .20], [.20, .27, .24, .22, .20], n=3.0, out=(0, 1, -.2), amax=[84, 88, 88, 86, 84])
    g = shell(BK, .034, .10, .22, bead=.028, mat='ivory', mat_in='inner', label='bucket', feats=[feat('groove', .36, .5, .24, .28, .07)] + slots(.64, .5, 4, .06, .16, .026, 'u'))
    PN = Arch([c(0, .20, -.12), c(0, -.04, -.15), c(0, -.28, -.12), c(0, -.44, -.06)], X, [.29, .31, .30, .25], [.16, .14, .10, .04], n=3.0, out=(0, 0, -1))
    g.add(shell(PN, .030, .10, .22, bead=.026, mat='ivory', mat_in='inner', label=''))
    m.put('Cockpit.Seat_Bucket', g, 'seat')
    g = Geo()
    for x in (-.115, .115):                                      # two long rolls down back and seat, crossed by stitching
        g.add(solid(Loft([c(x, .060, .00), c(x, .165, .18), c(x, .245, .42), c(x, .285, .60)], [(.108, .050), (.112, .058), (.108, .054), (.086, .040)], 2.5, x=X), 14, 16, .024, 'leather'))
        g.add(solid(Loft([c(x, .06, -.070), c(x, -.10, -.080), c(x, -.28, -.055), c(x, -.42, -.010)], [(.108, .040), (.114, .050), (.110, .048), (.092, .036)], 2.5, x=X), 14, 16, .024, 'leather'))
    for s in (-1, 1):                                            # side bolsters
        g.add(solid(Loft([c(s * .265, .10, .06), c(s * .285, .14, .26), c(s * .275, .20, .46)], [(.034, .085), (.040, .100), (.032, .080)], 2.4, x=X), 9, 12, .022, 'leather'))
        g.add(solid(Loft([c(s * .262, .02, -.05), c(s * .272, -.16, -.055), c(s * .250, -.36, -.02)], [(.034, .046), (.038, .052), (.032, .044)], 2.4, x=X), 9, 12, .022, 'leather'))
    g.add(solid(Loft([c(0, .300, .69), c(0, .310, .79), c(0, .310, .90)], [(.120, .036), (.145, .044), (.110, .036)], 2.8, x=X), 7, 16, .022, 'leather'))
    m.put('Cockpit.Seat_Cushions', g, 'seat')
    g = Geo()
    for s in (-1, 1):
        g.add(solid(Loft([c(s * .105, .270, .66), c(s * .105, .190, .58), c(s * .105, .095, .38), c(s * .095, .010, .17), c(s * .060, -.050, .055)], [(.026, .005)] * 5, 5, x=X), 16, 8, .001, 'canvas'))
        g.add(solid(Loft([c(s * .250, .02, .03), c(s * .195, -.055, .050), c(s * .080, -.095, .055)], [(.024, .005)] * 3, 5, x=Y), 8, 8, .001, 'canvas'))
        g.add(box(.062, .014, .050, .004, frame(c(s * .105, .135, .45), (0, -1, .42), X), 'steel'))
    g.add(lathe([(0, 0), (.044, 0), (.050, .010), (.050, .022), (.036, .032), (0, .032)], 8, frame(c(0, -.075, .06), (0, -.3, 1), X), 'red'))
    m.put('Cockpit.Seat_Harness', g, 'seat')
    # consoles either side, each a short desk with one stick; the left one carries the chain's throttle, the right the crane's winding key
    g = Geo()
    for s in (-1, 1):
        g.add(beam(c(s * .30, .12, -.12), c(s * .405, .02, .075), (.030, .050), (.026, .042), x=Y, nu=3, nv=10, cap=.008))
        g.add(box(.125, .44, .085, .020, T(*c(s * .405, -.135, .115)), 'frame'))
        g.add(box(.105, .25, .030, .012, T(*c(s * .405, -.030, .170)), 'leather'))
        b = c(s * .395, -.265, .160)
        g.add(lathe([(.048, 0), (.050, .012), (.034, .024), (.042, .036), (.026, .050), (.034, .062), (.018, .080), (.014, .10)], 14, T(*b), 'rubber'))
        g.add(solid(Loft([b + v3(0, 0, .085), b + v3(-s * .004, .008, .135), b + v3(-s * .008, .018, .195), b + v3(-s * .010, .020, .235)], [(.020, .024), (.025, .030), (.023, .028), (.029, .032)], 2.4, x=X), 7, 12, .007, 'rubber'))
        g.add(cyl(.011, 0, .012, .002, 8, T(*(b + v3(-s * .010, .020, .240))), 'red'))
        for k in range(3):
            g.add(cyl(.010, 0, .012, .002, 8, T(*c(s * (.435 - .0 * k), -.215 + .045 * k - .02, .157)), ('red', 'amber', 'green')[k]))
    o = c(.485, -.20, .10)
    g.add(ring(.018, .060, -.012, .012, .003, 20, frame(o, X, Z), 'steel'))
    g.add(tube([o, o + v3(.018, -.05, .08), o + v3(.018, -.07, .13)], .009, 7, 'steel'))
    g.add(ball(o + v3(.018, -.072, .145), .020, Z, 'red', 6, 10))
    o = c(-.485, -.10, .115)
    g.add(ring(.040, .052, -.006, .006, .002, 20, frame(o, X, Z), 'red'))
    g.add(box(.010, .084, .012, .002, T(*o), 'red'))
    g.add(cyl(.010, -.04, .006, .002, 8, frame(o, X, Z), 'steel'))
    m.put('Cockpit.Seat_Controls', g, 'seat')


# --------------------------------------------------------------------------------------------------------------------- the tail door
def _half(s, inset=.0):
    """half width of the way in at a height s along the closed door"""
    z = (SILL + DUP * s)[2]
    zz = np.array([CAB.at(1., v)[2] for v in np.linspace(.0, .5, 60)])
    xx = np.array([abs(CAB.at(1., v)[0]) for v in np.linspace(.0, .5, 60)])
    return max(float(np.interp(z, zz, xx)) - inset, .02)


def stairs(m):
    W = .400                                                     # stringers stand here
    g = Geo()
    for s in (-1, 1):
        x = s * W
        g.add(beam(dp(.0, .02, x), dp(ST_L, .02, x), (.022, .070), x=X, n=5, nu=6, nv=12, cap=.010, mat='steel'))
        for a in np.arange(.12, ST_L - .1, .23):
            g.add(lathe([(.034, 0), (.034, .010), (.024, .014), (.020, -.01, 'dark'), (0, -.01)], 14, frame(dp(a, .045, x + s * .020), X * s, DUP), 'steel'))
        # channel the lower flight runs in
        g.add(beam(dp(.02, -.10, x + s * .036), dp(ST_L - .02, -.10, x + s * .036), (.010, .060), x=X, n=5, nu=4, nv=10, cap=.004, mat='frame'))
        for a in (.10, .85, 1.60):
            g.add(box(.05, .045, .20, .006, _plane(dp(a, -.045, x + s * .030), X, DUP), 'frame'))
        # rotary actuator on the hinge
        F = frame(SILL + X * s * .47, X * s, Z)
        g.add(lathe([(.0, -.10), (.075, -.10), (.075, .0), (.060, .01), (.060, .04), (0, .04)], 20, F, 'steel'))
        for p, n in ((RAIL_A, 0), (RAIL_B, 1)):
            g.add(trunnion(p + X * s * .47, p + X * s * .41, .028))
    for a in (.40, .76, 1.10, 1.46):
        g.add(cyl(.016, -W, W, .003, 10, frame(dp(a, -.028), X, DUP), 'steel'))
    m.put('Cockpit.Stair_Upper_Ladder', g, 'ramp_1')
    g = Geo()
    for s in (-1, 1):
        F = frame(SILL + X * s * .47, X * s, Z)
        g.add(lathe([(0, .045), (.095, .045), (.105, .06), (.105, .24), (.090, .26), (0, .26)], 22, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .26), .075, 6, .014))
        g.add(box(.17, .10, .10, .016, T(s * .615, 2.965, 3.13), 'frame'))
        g.add(tube([SILL + v3(s * .60, -.02, .09), SILL + v3(s * .64, -.12, .14), SILL + v3(s * .68, -.26, .10)], .017, 7, 'hosered', rib=.021, collars=[0, 1]))
    g.add(box(.78, .10, .040, .008, T(0, 2.965, 3.165), 'steel'))
    for i in range(9):
        g.add(box(.012, .085, .010, .002, T(-.32 + .08 * i, 2.965, 3.188), 'steel', base=False))
    m.put('Cockpit.Stair_Hinge_Ladder', g, 'hull')
    # armoured skin: a shallow dish the shape of the opening
    ss = np.array([.03, .22, .50, .85, 1.18, 1.42, 1.57])
    D = Loft([dp(q, -.150) for q in ss], [(_half(q, .030), _half(q, .030), .11, .11) for q in ss], [2.8] * len(ss), x=X)
    k0 = min((0., .25, .5, .75), key=lambda v: float(np.dot(D.at(.5, v) - dp(.8, -.150), DIN)))
    S_ = Sub(D, (0, 1), (k0 - .25, k0 + .25))
    g = shell(S_, .050, .13, .07, bead=.044, mat='ivory', label='taildoor', feats=[feat('hatch', .30, .5, .44, .62, .10), feat('groove', .74, .30, .34, .36, .09)] + slots(.74, .70, 5, .08, .26, .036, 'u'))
    for u in (.07, .5, .93):
        for v in (.12, .88):
            g.add(bolt(S_.frame(u, v, .002), .026))
    m.put('Cockpit.Stair_Door_Armor', g, 'ramp_1')
    g = Geo()
    for a in (.16, .80, 1.40):                                    # the skin stands on brackets off the stringers' channels
        w = _half(a, .08)
        for s in (-1, 1):
            g.add(beam(dp(a, -.13, s * (W + .04)), dp(a, -.165, s * w), (.030, .014), x=DUP, nu=2, nv=8, cap=.005))
    for s in (-1, 1):
        g.add(prism([(-.05, 0), (.05, 0), (.05, .10), (.02, .16), (-.03, .16), (-.03, .12), (0, .10), (-.05, .06)], .034, .006, _plane(dp(1.56, .06, s * .30), DIN, DUP), 'red', mid=True))
    m.put('Cockpit.Stair_Door_Brackets', g, 'ramp_1')
    # lower flight
    g = Geo()
    for s in (-1, 1):
        x = s * (W - .034)
        g.add(beam(dp(.05, -.100, x), dp(1.57, -.100, x), (.016, .052), x=X, n=5, nu=6, nv=12, cap=.008, mat='chrome'))
        g.add(box(.050, .075, .085, .016, _plane(dp(1.575, -.105, x), X, DUP), 'rubber'))
        for a in (.10, .50):
            g.add(cyl(.030, -.014, .014, .004, 14, frame(dp(a, -.10, x + s * .024), X, DUP), 'bronze'))
        g.add(tube([dp(1.18, -.075, x), dp(1.18, -.030, x), dp(1.44, -.030, x), dp(1.44, -.075, x)], .012, 8, 'red', smooth=False))
    for a in (.30, .68, 1.04, 1.45):
        g.add(cyl(.013, -W + .03, W - .03, .003, 10, frame(dp(a, -.125), X, DUP), 'steel'))
    m.put('Cockpit.Stair_Lower_Ladder', g, 'ramp_2')
    # treads, each on its own pins
    for i, (f, s) in enumerate(TREADS):
        w, n = (W - .032, .02) if f == 1 else (W - .062, -.09)
        F = _plane(dp(s, n), X, DUP)                             # z = DIN, or away from it
        if np.dot(F[:3, 2], DIN) < 0:
            F = F @ R('Y', 180)
        g = box(2 * w, .235, .022, .005, F @ T(0, 0, -.004), 'frame')
        for k in range(5):
            g.add(box(2 * w - .05, .014, .008, .002, F @ T(0, -.092 + .046 * k, .010), 'steel', base=False))
        g.add(box(2 * w, .022, .036, .006, F @ T(0, .112, -.004), 'red'))
        for e in (-1, 1):
            g.add(box(.012, .20, .050, .004, F @ T(e * (w - .006), 0, -.016), 'steel'))
            g.add(cyl(.018, 0, .030, .003, 10, frame(dp(s, n, e * (w - .004)), X * e, DUP), 'bronze'))
        m.put(f'Cockpit.Stair_Tread_{i + 1}_Step', g, f'tread_{i + 1}')
    # hand rails: two posts a side, a bar that stays parallel to the stair, and a rod that runs out of it
    for nm, p in (('A', RAIL_A), ('B', RAIL_B)):
        g = Geo()
        for s in (-1, 1):
            q = p + X * s * .47
            g.add(beam(q, q + DUP * RAIL_P, (.016, .020), (.013, .016), x=X, nu=4, nv=10, cap=.004, mat='red'))
            g.add(cyl(.032, -.020, .020, .005, 14, frame(q, X, DUP), 'steel'))
            g.add(cyl(.024, -.018, .044, .004, 14, frame(q + DUP * RAIL_P, X * s, DUP), 'steel'))
        m.put(f'Cockpit.Handrail_Posts_{nm}', g, 'rail_' + nm.lower())
    g, h = Geo(), Geo()
    for s in (-1, 1):
        o = RAIL_A + DUP * RAIL_P + X * s * .507
        g.add(cyl(.021, -.23, .72, .004, 14, frame(o, DUP, X), 'red'))
        g.add(ring(.017, .027, .70, .745, .004, 14, frame(o, DUP, X), 'bronze'))
        g.add(ball(o - DUP * .235, .030, DUP, 'steel', 6, 12))
        h.add(cyl(.0155, -.20, .735, .004, 12, frame(o, DUP, X), 'chrome'))
        h.add(ball(o + DUP * .742, .026, DUP, 'red', 6, 12))
    m.put('Cockpit.Handrail_Bars', g, 'rail_bar')
    m.put('Cockpit.Handrail_Rods', h, 'rail_ext')


def build(m):
    lid(m)
    cabin(m)
    panels(m)
    fittings(m)
    chair(m)
    stairs(m)


from ts_legs import tele                                          # noqa: E402
