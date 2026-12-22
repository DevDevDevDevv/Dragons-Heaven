"""Castellan shoulder cannons. Each stands on its own slewing ring and elevates by its own ram: yoke, cradle with two recoil buffers and a
spring equilibrator, a barrel that slides back through the cradle, a six-chamber shell drum outboard. The left one has a slotted cooling
jacket and a baffled muzzle brake, the right one a ribbed jacket, a fume extractor and a pepper-pot brake."""
from ca_common import *


def put(m, name, g, s, bone):
    m.put(f'{name}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')


def yoke(m, s):
    g = lathe([(0, .005), (.30, .005), (.315, .02), (.315, .09), (.27, .12), (.20, .12), (0, .12)], 34, T(*RING), 'steel')
    g.add(lathe([(.318, .030), (.336, .034), (.336, .070), (.318, .074)], 40, T(*RING), 'bronze'))
    h = float(TRUN[2] - RING[2])
    dy = float(TRUN[1] - RING[1])
    for e in (-1, 1):                                             # cheeks: x of the plate is world y, y is world z
        F = np.eye(4)
        F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = Y, Z, X, RING + X * e * .262
        a = np.linspace(-20, 200, 12)
        P = [(.21, .10), (.21, .24)] + [(dy + .155 * cos(radians(t)), h + .155 * sin(radians(t))) for t in a] + [(-.26, .30), (-.25, .10)]
        g.add(prism(P, .060, .014, F, 'frame', mid=True))
        g.add(prism([(p[0] * .60 - .03, .14 + (p[1] - .10) * .55) for p in P[:2] + P[-2:]], .078, .010, F, 'dark', mid=True))
        T_ = frame(TRUN + X * e * .295, X * e, Z)
        g.add(lathe([(.150, -.02), (.160, .0), (.160, .045), (.125, .065), (.080, .065), (.070, .045, 'bronze'), (0, .045, 'bronze')], 26, T_, 'cream' if e > 0 else 'frame'))
        g.add(bolt_ring(T_ @ T(0, 0, .062), .125, 8, .011))
    q = CYL['gun_L']['a']
    g.add(lug(q, X, (0, .7, -1), .086, .150, .034, .16))
    g.add(solid(Loft([RING + v3(0, .0, .06), RING + v3(0, -.26, .055), v3(q[0], q[1], RING[2] + .02)], [(.17, .05), (.14, .05), (.10, .035)], 3.6, x=X), 6, 14, .012, 'frame'))
    g.add(servo(T(RING[0] - .20, RING[1] + .27, RING[2] + .02), .065, .26))
    g.add(tube([(RING[0] + .20, RING[1] + .20, RING[2] + .10), (RING[0] + .36, RING[1] + .20, RING[2] + .24), (TRUN[0] + .40, TRUN[1] + .14, TRUN[2] - .24), (TRUN[0] + .36, TRUN[1] + .02, TRUN[2] - .06)], .022, 8, 'hosered', rib=.028, collars=[0, 1]))
    put(m, 'Weapons.Cannon_Yoke', g, s, 'gun_yaw')
    ram(m, CYL, f'gun_{sd(s)}', f'Weapons.Elevation_Ram_barrel_{sd(s)}', f'Weapons.Elevation_Ram_rod_{sd(s)}')


def cradle(m, s):
    L = s > 0
    g = solid(Loft([gp(-.80), gp(-.62), gp(.0), gp(.40), gp(.62)], [(.165, .175), (.195, .205), (.205, .215), (.195, .205), (.170, .180)], 4.2, x=X), 12, 22, .025, 'frame')
    g.add(cyl(.115, -.30, .30, .012, 24, frame(TRUN, X, Z), 'steel'))
    G = GF(0)
    g.add(ring(.150, .215, .62, .74, .015, 32, G, 'steel'))
    g.add(ring(.150, .200, .74, 1.10, .012, 32, G, 'frame'))
    g.add(ring(.150, .225, 1.10, 1.20, .015, 32, G, 'bronze'))
    g.add(bolt_ring(G @ T(0, 0, 1.20), .195, 10, .012))
    # two recoil buffers over the sleeve, one spring-loaded run-out cylinder under it
    for x in (-.115, .115):
        Q = GF(0, .245, x)
        g.add(lathe([(0, -.36), (.045, -.36), (.062, -.33), (.062, .86), (.072, .88), (.072, .96), (.045, .98), (0, .98)], 18, Q, 'steel'))
        for z in (-.20, .30, .74):
            g.add(ring(.060, .078, z - .025, z + .025, .005, 18, Q, 'frame'))
    g.add(box(.36, .055, .16, .012, GF(1.03, .245), 'frame'))
    for z in (-.10, .52):
        g.add(box(.34, .10, .07, .012, GF(z, .195), 'frame'))
    g.add(lug(CYL['gun_L']['b'], X, GU, .088, .150, .034, .12))
    g.add(box(.24, .06, .40, .014, GF(.62, -.17), 'frame'))
    # gunsight on the inner side: scope and a little shield
    Q = GF(.10, .10, -.285)
    g.add(box(.10, .20, .42, .018, Q, 'frame'))
    g.add(lathe([(0, -.24), (.050, -.24), (.056, -.20), (.056, .20), (.070, .23), (.070, .34), (.058, .34), (.050, .28, 'dark'), (0, .28, 'lens')], 18, Q @ T(-.01, .13, 0), 'steel'))
    g.add(lens(Q @ T(0, -.02, .215), .032, .05, 'amber', 'steel'))
    g.add(tube([xf(Q, (0, -.10, -.18)), xf(Q, (-.03, -.18, -.28)), gp(-.50, -.22, -.18), gp(-.64, -.12, -.17)], .018, 7, 'hose', rib=.022, collars=[0, 1]))
    # guide rails the breech slides back on
    for x in (-.135, .135):
        g.add(beam(gp(-.70, -.10, x), gp(-1.62, -.10, x), (.020, .030), x=X, nu=4, nv=10, cap=.006, mat='steel'))
    g.add(beam(gp(-1.60, -.10, -.15), gp(-1.60, -.10, .15), (.030, .022), x=GU, nu=2, nv=10, cap=.006))
    put(m, 'Weapons.Cannon_Cradle', g, s, 'gun')
    # armour over the cradle: a folded saddle
    rows = [[gp(z, y - .13, -x * 1.0), gp(z, y, -x * .60), gp(z, y, x * .60), gp(z, y - .13, x * 1.0)] for z, y, x in ((-.74, .300, .235), (-.40, .350, .260), (.34, .350, .260), (.74, .335, .235))]
    rows = [[r[0] - GU * .13] + r + [r[-1] - GU * .13] for r in rows]
    g, S_ = plate(rows, GU, t=.042, mat='ivory' if L else 'green', label='saddle' + sd(s), res=.12, feats=[feat('hatch', .30, .5, .34, .20, .05)] + slots(.72, .5, 4, .07, .030, .20, 'u') + [feat('groove', .5, .13, .50, .10, .04), feat('groove', .5, .87, .50, .10, .04)], bolts=[(.06, .3), (.06, .7), (.94, .3), (.94, .7), (.06, .06), (.06, .94), (.94, .06), (.94, .94)], br=.016)
    put(m, 'Armor.Cannon_Saddle', g, s, 'gun')
    # drum housing: a bracket with a half cover round the outboard side
    Dp = lambda z: gp(z, .02, .47)
    g = Geo()
    for z in (-.66, -.06):
        g.add(prism(link2d((0, 0), .10, (0, .30), .13, 1.0, 7), .045, .010, fr(Dp(z) + X * .0 - GA * .0225, -X, GA), 'frame'))
        g.add(cyl(.09, -.035, .035, .008, 18, frame(Dp(z), GA, X), 'steel'))
    A = Loft([Dp(-.62), Dp(-.36), Dp(-.10)], [(.275, .275)] * 3, 2.1, x=X, phase=0.)
    o = max((0., .25, .5, .75), key=lambda v: float(np.dot(A.at(.5, v), X * 1.)))
    k = Sub(A, (0, 1), (o - .20, o + .20))
    h = shell_(k, .032, .10, .06, bead=.026, mat='red' if L else 'cream', label='drum' + sd(s), feats=[feat('groove', .5, .5, .30, .22, .05)])
    for u, v in CORN:
        h.add(bolt(k.frame(u, v, .002), .013))
    g.add(h)
    for z in (-.62, -.10):
        g.add(beam(Dp(z) + X * .08, Dp(z) + X * .27, (.035, .022), x=GU, nu=2, nv=8, cap=.006))
    put(m, 'Weapons.Drum_Housing', g, s, 'gun')


def drum(m, s):
    D = frame(gp(-.36, .02, .47), GA, X)
    g = cyl(.055, -.29, .29, .008, 18, D, 'steel')
    for z in (-.20, .14):
        g.add(ring(.05, .235, z - .022, z + .022, .008, 34, D, 'frame'))
    for a in range(6):
        q = D @ R('Z', 60 * a + 15)
        g.add(shell_round(xf(q, (.155, 0, -.24)), GA, .062, .50, 'cream' if a % 2 else 'green', 'red'))
        g.add(ring(.062, .074, -.03, .03, .005, 16, q @ T(.155, 0, -.03), 'steel'))
    put(m, 'Weapons.Shell_Drum', g, s, 'drum')


def barrel(m, s):
    L = s > 0
    G = GF(0)
    # breech block, sliding tube, stepped barrel
    g = solid(Loft([gp(-1.10), gp(-1.02), gp(-.84), gp(-.78)], [(.120, .130), (.150, .165), (.150, .165), (.130, .140)], 4.0, x=X), 6, 20, .02, 'steel')
    g.add(lathe([(0, -1.16), (.085, -1.16), (.095, -1.14), (.095, -1.08), (0, -1.08)], 20, G, 'bronze'))
    g.add(tube([gp(-.96, .10, -.14), gp(-.96, .12, -.22), gp(-1.10, .20, -.22), gp(-1.14, .21, -.20)], .016, 8, 'steel', smooth=False))
    g.add(ball(gp(-1.15, .215, -.20), .028, GA, 'red', 6, 10))
    g.add(cyl(.138, -.80, 1.32, .01, 30, G, 'chrome'))
    if L:
        prof = [(.150, 1.28), (.165, 1.30), (.165, 1.36), (.128, 1.40), (.122, 2.60), (.140, 2.63), (.140, 2.72), (.112, 2.76), (.102, 3.52), (.118, 3.54), (.118, 3.60), (.100, 3.62), (.100, 3.98)]
    else:
        prof = [(.150, 1.28), (.165, 1.30), (.165, 1.36), (.132, 1.40), (.126, 2.22), (.120, 2.44), (.172, 2.56), (.180, 2.62), (.180, 2.98), (.172, 3.04), (.112, 3.16), (.106, 3.50), (.150, 3.54), (.158, 3.58), (.158, 3.98), (.146, 4.02), (.080, 4.03), (.070, 3.90, 'dark'), (0, 3.80, 'dark')]
    g.add(lathe(prof, 32, G, 'steel'))
    if L:                                                        # three baffles, open at the sides
        g.add(lathe([(.100, 3.60), (.078, 3.98), (.070, 3.98), (.066, 3.80, 'dark'), (0, 3.70, 'dark')], 24, G, 'steel'))
        for z in (3.68, 3.83, 3.98):
            g.add(ring(.072, .170, z - .022, z + .030, .010, 28, G, 'steel'))
        for y in (-.13, .13):
            g.add(beam(gp(3.58, y), gp(4.02, y), (.050, .022), x=X, nu=4, nv=10, cap=.006, mat='steel'))
    else:                                                        # pepper pot
        for i in range(4):
            for a in range(10):
                g.add(cyl(.020, .0, .006, .002, 10, G @ R('Z', 36 * a + 18 * (i % 2)) @ T(.157, 0, 3.63 + .088 * i) @ R('Y', 90), 'dark'))
        for z in (2.62, 2.98):
            g.add(ring(.178, .192, z - .016, z + .016, .005, 30, G, 'bronze'))
    # muzzle reference mirror
    g.add(box(.05, .07, .05, .008, GF(3.46, .15), 'frame'))
    put(m, 'Weapons.Cannon_Barrel', g, s, 'gun_recoil')
    # jacket over the first length, painted
    if L:
        A = Loft([gp(1.44), gp(1.90), gp(2.56)], [(.205, .205), (.200, .200), (.180, .180)], 2.05, x=X, phase=.125)
        f = [q for v in (.125, .375, .625, .875) for q in slots(.52, v, 5, .205, .13, .045, 'u')]
        g = shell_(A, .026, .10, 0, closed=True, bead=.024, mat='cream', label='jacketL', feats=f)
        zs, r = (1.50, 2.50), .185
    else:
        A = Loft([gp(1.44), gp(1.80), gp(2.20)], [(.200, .200), (.205, .205), (.195, .195)], 2.05, x=X, phase=.125)
        g = shell_(A, .026, .10, 0, closed=True, bead=.024, mat='ivory', label='jacketR', feats=[feat('groove', .5, .125, .40, .12, .04), feat('groove', .5, .625, .40, .12, .04)])
        for z in np.linspace(1.56, 2.10, 5):
            g.add(ring(.200, .222, z - .012, z + .012, .005, 30, G, 'steel'))
        zs, r = (1.50, 2.14), .190
    for z in zs:
        g.add(ring(.125, r - .008, z - .02, z + .02, .006, 26, G, 'frame'))
        for a in range(4):
            g.add(bolt(G @ R('Z', 90 * a) @ T(r + .012, 0, z) @ R('Y', 90), .012))
    put(m, 'Weapons.Barrel_Jacket', g, s, 'gun_recoil')


def build(m):
    for s in (1, -1):
        yoke(m, s)
        cradle(m, s)
        drum(m, s)
        barrel(m, s)
