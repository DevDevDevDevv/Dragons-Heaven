"""Theodolite's gun: a very long thin barrel kept straight by a king post and stays, sliding in a cradle between the two standards. A six
chamber cylinder turns behind it; the breech ends in a stack of balance weights. Beside it, on the same axis, the sighting telescope and
the vertical circle that reads its elevation"""
from td_common import *
from td_body import XR, XL


def cradle(m):
    at = lambda z, y=0., x=0.: gf(z, y, x)
    # trunnions, a boxy cradle open above, and the front bearing sleeve
    g = Geo()
    for a, b in ((-.92, -.18), (.18, .74)):
        g.add(lathe([(.10, a), (.150, a), (.150, b), (.10, b)] if a < 0 else [(.10, a), (.150, a), (.150, b), (.10, b)], 26, frame(GUN0, X, GA), 'steel'))
    g.add(solid(Loft([gp(-1.90, -.02), gp(-1.62, -.02), gp(-.60, -.04), gp(.30, -.05), gp(1.10, -.04), gp(1.42, -.03)], [(.20, .24), (.26, .31), (.275, .33), (.265, .31), (.225, .25), (.20, .20)], 3.6, x=X), 18, 22, .04, 'frame'))
    for z in (-1.40, -.20, .28, .86):
        g.add(solid(Loft([gp(z - .04, -.04), gp(z + .04, -.04)], [(.292, .350)] * 2, 3.6, x=X), 2, 24, .012, 'steel'))
    g.add(lathe([(.15, 1.36), (.225, 1.40), (.235, 1.48), (.235, 1.62), (.20, 1.68), (.20, 1.96), (.215, 1.98), (.215, 2.06), (.16, 2.08)], 30, at(0), 'frame'))
    g.add(bolt_ring(at(1.40) @ R('X', 180), .205, 12, .014))
    for e in (-1, 1):                                            # access plates on the flanks
        F = frame(gp(-.70, -.02, e * .272), X * e, GA)
        g.add(box(.52, .30, .024, .010, F, 'green'))
        for a in (-.21, .21):
            for b in (-.11, .11):
                g.add(bolt(F @ T(a, b, .012), .014))
    g.add(lug(CYL['elev']['b'], X, GU, .10, .19, .045, .16))
    m.put('Weapons.Gun_Cradle', g, 'gun')
    # two recuperators above, one buffer below, side by side with the barrel
    g = Geo()
    for x in (-.135, .135):
        P = [(0, -.40), (.060, -.40), (.085, -.36), (.085, .90), (.095, .92), (.095, 1.02), (.060, 1.05), (.036, 1.05, 'chrome'), (.036, 2.62, 'chrome'), (.062, 2.62, 'steel'), (.062, 2.72), (0, 2.72)]
        g.add(lathe(P, 20, at(0, .315, x), 'frame'))
        for z in (-.20, .10, .40, .70):
            g.add(ring(.082, .102, z - .022, z + .022, .004, 20, at(0, .315, x), 'bronze'))
    g.add(lathe([(0, .30), (.09, .30), (.10, .34), (.10, 1.90), (.075, 1.95), (.045, 1.95, 'chrome'), (.045, 2.66, 'chrome'), (.07, 2.66, 'steel'), (.07, 2.74), (0, 2.74)], 20, at(0, -.32), 'frame'))
    for z in (.55, 1.05, 1.60):
        g.add(ring(.098, .120, z - .025, z + .025, .005, 20, at(0, -.32), 'steel'))
    for y0, x0 in ((.315, -.135), (.315, .135)):
        g.add(box(.09, .10, .18, .012, at(.60, .25, x0), 'steel'))
    g.add(tube([gp(-.40, .36, .135), gp(-.62, .40, .10), gp(-.80, .36, -.02), gp(-.62, .40, -.12), gp(-.40, .36, -.135)], .024, 8, 'hosered', rib=.030))
    m.put('Weapons.Gun_Recoil_Gear', g, 'gun')


def barrel(m):
    at = lambda z, y=0., x=0.: gf(z, y, x)
    g = Geo()
    P = [(0, .62), (.135, .62), (.135, 2.20), (.150, 2.22), (.150, 2.36), (.118, 2.42), (.112, 4.40), (.100, 4.60), (.094, 6.40), (.084, 6.60), (.078, 7.52), (.094, 7.56), (.094, 7.62)]
    g.add(lathe(P, 28, at(0), 'steel'))
    # yoke that ties the recoil rods to the barrel
    g.add(prism([(-.24, .24), (-.18, .40), (.18, .40), (.24, .24), (.17, .0), (.14, -.30), (.07, -.41), (-.07, -.41), (-.14, -.30), (-.17, .0)], .13, .018, at(2.62), 'frame'))
    g.add(ring(.10, .165, 2.56, 2.82, .010, 28, at(0), 'bronze'))
    # muzzle brake: three swept baffles in a cage
    P = [(.050, 7.60), (.120, 7.62), (.135, 7.68)]
    for k in range(4):
        z = 7.74 + .175 * k
        P += [(.090, z), (.090, z + .060), (.172 - .008 * k, z + .115), (.172 - .008 * k, z + .150), (.110, z + .160)]
    P += [(.120, MUZ - .10), (.120, MUZ - .02), (.100, MUZ), (.052, MUZ), (.048, MUZ - .5, 'dark'), (0, MUZ - .5, 'dark')]
    g.add(lathe(P, 28, at(0), 'frame'))
    for k in range(4):
        a = pi / 4 + k * pi / 2
        g.add(beam(xf(at(0), (.128 * cos(a), .128 * sin(a), 7.66)), xf(at(0), (.124 * cos(a), .124 * sin(a), MUZ - .08)), (.026, .026), x=GU, nu=3, nv=8, cap=.004, mat='steel'))
    m.put('Weapons.Gun_Barrel', g, 'gun_recoil')
    # stays: king posts below and above, tie rods over them, turnbuckles
    g = Geo()
    zs = (2.95, 4.75, 7.30)
    for z, r in ((2.95, .122), (4.75, .108), (7.30, .084)):
        g.add(ring(r - .010, r + .034, z - .07, z + .07, .008, 24, at(0), 'frame'))
    for sgn, h in ((-1, .50), (1, .30)):
        for e in ((-1, 1) if sgn < 0 else (0,)):
            x = e * .15
            top = gp(4.75, sgn * h, x)
            g.add(beam(gp(4.75, sgn * .11, x * .3), top, (.022, .036), (.018, .028), x=X, nu=3, nv=8, cap=.005))
            for z, rr in ((2.95, .125), (7.30, .088)):
                a, b = gp(z, sgn * rr, x * .35), top
                g.add(cyl(.0135, 0, float(np.linalg.norm(b - a)), .003, 8, frame(a, b - a), 'chrome'))
                c = a * .62 + b * .38
                d = unit(b - a)
                g.add(lathe([(.014, -.11), (.028, -.09), (.028, .09), (.014, .11)], 8, frame(c, d), 'bronze'))
            g.add(ball(top, .034, X, 'bronze', 6, 12))
        if sgn < 0:
            g.add(cyl(.015, -.15, .15, .003, 8, frame(gp(4.75, -h, 0), X, GA), 'steel'))
    m.put('Weapons.Gun_Stays', g, 'gun_recoil')
    # jacket: a slatted sleeve in two lengths over the after half of the barrel
    for i, (z0, z1, r0, r1, mt) in enumerate(((2.96, 4.62, .205, .185, 'cream'), (4.90, 6.36, .172, .150, 'green'))):
        S_ = Loft([gp(z0), gp(z0 + .14), gp(z1 - .14), gp(z1)], [r0 * .86, r0, r1, r1 * .86], 2.2, x=X, phase=.125)
        f = [feat('hole', u, v, .28, .060, .029, lip=.010) for v in (.0625, .1875, .3125, .4375, .5625, .6875, .8125, .9375) for u in ((.18, .42, .66, .88) if int(v * 16) % 4 == 1 else (.30, .54, .78))]
        g = shell(S_, .018, .080, 0, closed=True, bead=.016, mat=mt, label=f'jacket{i}', feats=f)
        for z in (z0 + .06, z1 - .06):
            g.add(ring(.09, (r0 if z < (z0 + z1) / 2 else r1) * .92, z - .02, z + .02, .006, 24, at(0), 'frame'))
        m.put(f'Weapons.Gun_Jacket_{i + 1}_Armor', g, 'gun_recoil')


def breech(m):
    at = lambda z, y=0., x=0.: gf(z, y, x)
    # the cylinder: six chambers with shells showing at the back
    g = Geo()
    c = lambda z: at(z, -.02)
    P = [(.10, -1.52), (.30, -1.52), (.335, -1.49), (.335, -1.36), (.31, -1.33), (.31, -.62), (.335, -.59), (.335, -.46), (.30, -.43), (.10, -.43)]
    g.add(lathe(P, 42, c(0), 'steel'))
    for k in range(6):
        a = 2 * pi * k / 6 + pi / 6
        F = c(0) @ T(.215 * cos(a), .215 * sin(a), 0)
        g.add(cyl(.105, -1.50, -.44, .010, 20, F, 'frame'))
        g.add(lathe([(0, -1.575), (.080, -1.575), (.092, -1.565), (.092, -1.53), (.080, -1.52)], 18, F, 'bronze'))
        g.add(cyl(.026, -1.59, -1.57, .004, 10, F, 'red'))
        G = c(0) @ R('Z', degrees(a) + 30)
        g.add(box(.030, .080, .56, .010, G @ T(.318, 0, -.97), 'bronze'))
    m.put('Weapons.Gun_Cylinder', g, 'cylinder')
    # frame round it, loading gate, balance weights
    g = Geo()
    for x in (-.40, .40):
        g.add(beam(gp(-1.86, .10, x), gp(-.22, .10, x * .82), (.045, .10), (.045, .12), x=X, nu=8, nv=10, cap=.014, n=4))
    g.add(prism(link2d((-.30, .10), .16, (.30, .10), .16, 1.35, 9), .11, .018, at(-1.76), 'frame'))
    g.add(prism(link2d((-.28, .04), .16, (.28, .04), .16, 1.35, 9), .10, .018, at(-.38), 'frame'))
    g.add(cyl(.050, -1.80, -.30, .008, 14, c(0), 'chrome'))
    g.add(lathe([(.0, -2.34), (.09, -2.34), (.12, -2.30), (.12, -2.08), (.17, -2.04), (.17, -1.80), (.10, -1.76)], 22, at(0, .10), 'frame'))
    for i, (r, mt) in enumerate(((.30, 'red'), (.33, 'cream'), (.33, 'red'), (.30, 'cream'))):
        z = -2.44 - .115 * i
        g.add(lathe([(.05, z - .05), (r - .03, z - .05), (r, z - .03), (r, z + .03), (r - .03, z + .05), (.05, z + .05)], 6, at(0, .10) @ R('Z', 30), mt, smooth=False))
    g.add(cyl(.045, -2.96, -2.30, .006, 12, at(0, .10), 'steel'))
    g.add(cyl(.075, -2.95, -2.88, .010, 6, at(0, .10), 'bronze'))
    a_ = at(-1.76, .44, .0)
    g.add(tube(xf(a_, [(-.16, -.16, 0), (-.16, .02, 0), (.16, .02, 0), (.16, -.16, 0)]), .020, 8, 'steel', smooth=False))
    g.add(servo(frame(gp(-1.62, .10, .44), GA, GU), .085, .36))
    m.put('Weapons.Gun_Breech_Frame', g, 'gun')
    # top cover: a hog-backed shell over the cylinder
    A = Arch([gp(-1.92, .30), gp(-1.60, .46), gp(-.95, .50), gp(-.25, .46), gp(.10, .40)], X, [.26, .40, .44, .40, .28], [.14, .30, .36, .32, .18], n=[2.2, 2.3, 2.4, 2.4, 2.4], out=GU, amax=[70, 84, 86, 84, 74])
    g = shell(A, .040, .12, .12, bead=.034, mat='green', label='breechcover', su=[(.72, .022, .018)], feats=[feat('hatch', .40, .5, .52, .34, .09), feat('groove', .40, .14, .70, .14, .05), feat('groove', .40, .86, .70, .14, .05)] + slots(.88, .5, 4, .08, .14, .032, 'v'))
    for u, v in ((.08, .2), (.08, .8), (.66, .10), (.66, .90), (.94, .15), (.94, .85), (.40, .04), (.40, .96)):
        g.add(bolt(A.frame(u, v, .002), .020))
    m.put('Weapons.Gun_Breech_Armor', g, 'gun')


def mantlet(m):
    """closes the gap between the two shields and moves with the gun"""
    A = Arch([gp(1.16, .54), gp(1.42, .44), gp(1.60, .06), gp(1.46, -.40), gp(1.16, -.60)], X, [.20, .32, .36, .32, .18], [.08, .22, .30, .22, .08], n=[2.2, 2.3, 2.4, 2.3, 2.2], out=GA, amax=[70, 84, 86, 84, 70])
    g = shell(A, .055, .11, .10, bead=.040, mat='red', label='mantlet', feats=[feat('hole', .47, .5, .50, .50, .249, lip=.030)])
    for u, v in ((.10, .3), (.10, .7), (.90, .3), (.90, .7), (.5, .05), (.5, .95)):
        g.add(bolt(A.frame(u, v, .002), .024))
    m.put('Weapons.Gun_Mantlet_Armor', g, 'gun')
    g = Geo()
    for v in (.10, .90):
        g.add(beam(A.at(.5, v, -.07), gp(.90, 0, .22 if A.at(.5, v)[0] > GUN0[0] else -.22), (.04, .07), x=GU, nu=2, nv=8, cap=.01))
    m.put('Weapons.Gun_Mantlet_Arms', g, 'gun')


def sight(m):
    """the telescope over the breech and the vertical circle on the left trunnion"""
    F = gf(0, .72, .30)
    P = [(.030, -1.52), (.060, -1.50), (.072, -1.46), (.072, -1.32), (.050, -1.28), (.050, -.98), (.066, -.96), (.066, -.80), (.054, -.78), (.054, .10), (.085, .30), (.095, .34), (.095, .72), (.108, .74), (.108, .80), (.096, .80), (.090, .64, 'lens'), (0, .66, 'lens')]
    g = lathe(P, 26, F, 'cream')
    g.add(lathe([(.0, -1.60), (.048, -1.60), (.056, -1.57), (.046, -1.50)], 18, F, 'rubber'))
    for z in (-.88, .20, .50):
        g.add(ring(.052 if z < 0 else .074, .082 if z < 0 else .110, z - .025, z + .025, .005, 24, F, 'bronze'))
    for z in (-.60, .05):
        g.add(beam(xf(F, (0, 0, z)), gp(z, .30, .20), (.034, .040), (.05, .06), x=GA, nu=3, nv=10, cap=.006))
    for a in (0, 90):                                            # focus and traverse knobs
        g.add(lathe([(.012, .05), (.012, .09), (.040, .092), (.042, .10), (.042, .125), (.036, .135), (0, .135)], 16, F @ T(0, 0, -.45) @ R('Y' if a else 'X', 90 if a else -90), 'bronze'))
    g.add(prism([(-.10, .10), (.30, .10), (.24, .17), (-.02, .17)], .012, .003, F @ R('Y', -90) @ T(0, 0, -.006) @ np.eye(4), 'steel'))
    m.put('Weapons.Gun_Telescope', g, 'gun')
    D = frame(GUN0 * [0, 1, 1] + X * (XL + .20), X, GA)
    g = lathe([(.10, -.06), (.17, -.04), (.17, .0), (.46, .0), (.56, .004), (.575, .016), (.575, .036), (.56, .048), (.45, .050), (.44, .036, 'frame'), (.15, .036, 'frame'), (.14, .07, 'frame'), (0, .07, 'frame')], 60, D, 'bronze')
    for i in range(120):
        k = 0 if i % 10 == 0 else 1 if i % 5 == 0 else 2
        L_ = (.075, .055, .034)[k]
        g.add(box(L_, .006 if k else .011, .005, .001, D @ R('Z', 3 * i) @ T(.548 - L_ / 2, 0, .050), 'dark'))
    for i in range(6):
        g.add(lathe([(.062, .036), (.070, .046), (.054, .048), (.050, .020, 'dark'), (0, .020)], 16, D @ R('Z', 60 * i + 30) @ T(.30, 0, 0), 'steel'))
    m.put('Weapons.Gun_Vertical_Circle', g, 'gun')
    g = beam(GUN0 * [0, 1, 1] + v3(XL + .30, .60, .10), GUN0 * [0, 1, 1] + v3(XL + .08, .62, -.10), (.05, .06), x=Z, nu=2, nv=8, cap=.01)       # reading microscope
    g.add(lathe([(.030, -.10), (.040, -.09), (.040, .06), (.050, .07), (.050, .12), (.036, .13), (.032, .10, 'lens'), (0, .10, 'lens')], 16, frame(GUN0 * [0, 1, 1] + v3(XL + .33, .56, .10), (1, .35, 0), Z), 'bronze'))
    m.put('Weapons.Gun_Circle_Reader', g, 'yaw')


def build(m):
    cradle(m)
    barrel(m)
    breech(m)
    mantlet(m)
    sight(m)
    ram(m, CYL, 'elev', 'Weapons.Ram_Elevation_barrel', 'Weapons.Ram_Elevation_rod')
