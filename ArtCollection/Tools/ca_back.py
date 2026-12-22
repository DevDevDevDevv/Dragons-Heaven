"""Castellan backpack: a pressed-steel housing on four locks, two gimballed main thrusters under it, cooling fans and radiators, propellant
bottles, outriggers that carry the cannons' slewing rings, two trailing vanes, an eight-tube rocket pod behind the head, stowage"""
from ca_common import *
from ca_rig import NOZ, NOZD, VANE, POD


def housing(m):
    g = box(1.24, .36, 1.95, .05, T(0, 1.24, 8.10), 'frame')
    for z in (7.42, 8.08, 8.78):
        g.add(box(1.52, .42, .09, .02, T(0, 1.26, z), 'steel'))
    g.add(solid(Loft([(0, 1.16, 7.40), (0, 1.36, 7.38), (0, 1.62, 7.42), (0, 1.80, 7.52)], [(.60, .26), (.72, .28), (.70, .24), (.56, .16)], 3.8, x=X), 9, 22, .03, 'frame'))
    for x in (-.62, .62):                                        # latches closing on the chest's lock pins
        for z in (7.40, 8.66):
            g.add(ring(.075, .135, -.05, .05, .012, 18, frame((x, 1.07, z), Y, Z), 'steel'))
            g.add(box(.10, .09, .13, .014, T(x * 1.24, 1.08, z), 'red'))
    m.put('Weapons.Pack_Frame', g, 'backpack')
    rows = [[(0, 1.66, 9.14), (.46, 1.60, 9.14), (.76, 1.30, 9.12), (.80, 1.08, 9.12)], [(0, 1.92, 8.80), (.52, 1.84, 8.80), (.90, 1.42, 8.78), (.92, 1.08, 8.78)], [(0, 1.97, 8.14), (.52, 1.89, 8.14), (.90, 1.46, 8.14), (.92, 1.08, 8.14)], [(0, 1.80, 7.70), (.46, 1.72, 7.70), (.78, 1.38, 7.72), (.80, 1.08, 7.74)]]
    g, S_ = plate(sym(rows), Y, t=.055, mat='ivory', label='pack', su=[(.245, .026, .022)], fold=.06,
                  feats=[feat('hole', .52, .615, .52, .52, .255, lip=.040), feat('hatch', .34, .36, .20, .36, .05), feat('hatch', .88, .36, .18, .34, .05), feat('hatch', .54, .125, .40, .26, .06), feat('hatch', .54, .875, .40, .26, .06)] + slots(.11, .40, 5, .07, .18, .030, 'v') + slots(.11, .60, 5, .07, .18, .030, 'v') + slots(.62, .37, 7, .062, .030, .38, 'u') + slots(.88, .80, 4, .07, .16, .028, 'v'),
                  bolts=[(.05, .06), (.05, .94), (.95, .06), (.95, .94), (.30, .5), (.72, .5), (.30, .25), (.30, .75), (.72, .25), (.72, .75)], br=.024)
    F = S_.frame(.52, .615, -.09)                                # one big cooling fan on the left, a radiator behind louvres on the right
    g.add(lathe([(.275, -.18), (.285, .02), (.255, .060), (.245, .045), (.240, -.18)], 32, F, 'steel'))
    g.add(cyl(.245, -.21, -.19, .005, 26, F, 'dark'))
    g.add(lathe([(0, .02), (.055, .02), (.075, -.02), (.075, -.14), (0, -.14)], 16, F, 'bronze'))
    for a in range(9):
        g.add(box(.175, .085, .010, .004, F @ R('Z', 40 * a) @ T(.155, 0, -.08) @ R('X', 34), 'steel'))
    for r in (.085, .165):
        g.add(ring(r - .008, r + .008, .040, .056, .003, 30, F, 'steel'))
    for a in (15, 75, 135):
        g.add(box(.50, .016, .013, .003, F @ R('Z', a) @ T(0, 0, .048), 'steel'))
    g.add(finbox(S_.frame(.62, .37, -.24), .40, .44, .12, 9))
    for x in (-.45, .45):
        for z in (8.7, 8.0):
            g.add(stayto(S_, (x, 1.40, z), (x, 1.9, z), .07, .05))
    m.put('Armor.Pack_Housing', g, 'backpack')
    g, S_ = plate(sym([[(0, 1.06, 9.17), (.46, 1.06, 9.17), (.80, 1.06, 9.14)], [(0, 1.62, 9.18), (.44, 1.57, 9.18), (.74, 1.30, 9.15)]]), Z, t=.045, mat='green', label='packtop', feats=[feat('groove', .5, .20, .26, .26, .05), feat('groove', .5, .80, .26, .26, .05)], bolts=CORN)
    m.put('Armor.Pack_Top', g, 'backpack')
    # radiators at the sides, bottles strapped outside them, hoses into the chest
    g = Geo()
    for s in (-1, 1):
        g.add(finbox(fr((s * .93, 1.26, 8.10), Z, (s, 0, 0)), .30, .95, .10, 9))
        x = s * 1.17
        g.add(bottle(T(x, 1.42, 7.30), .185, 1.28, 'red' if s > 0 else 'green'))
        for z in (7.62, 8.24):
            g.add(ring(.186, .206, z - .03, z + .03, .005, 24, T(x, 1.42, 0), 'steel'))
            g.add(beam((s * .82, 1.36, z), (s * 1.02, 1.40, z), (.05, .035), x=Z, nu=2, nv=10, cap=.008))
            g.add(box(.05, .07, .08, .010, T(x + s * .205, 1.42, z), 'bronze'))
        g.add(valve(T(x, 1.42, 8.74), .06))
        g.add(tube([(x, 1.42, 8.72), (x * .98, 1.30, 8.92), (s * .98, 1.10, 8.90), (s * .86, .98, 8.80)], .028, 8, 'hosered', rib=.034, collars=[0, 1]))
        for k, z in enumerate((7.60, 7.40)):
            g.add(tube([(s * .72, 1.28, z), (s * .98, 1.24 + .04 * k, z - .06), (s * 1.02, 1.02, z - .12), (s * .92, .80, z - .10)], .050, 10, 'hose', rib=.058, collars=[0, 1]))
        g.add(tube([(s * .36, 1.60, 7.62), (s * .62, 1.72, 7.52), (s * .66, 1.66, 7.34), (s * .52, 1.60, 7.26)], .034, 9, 'hosered', rib=.042, collars=[0, 1]))
    m.put('Weapons.Pack_Radiators_and_Bottles', g, 'backpack')


def thrusters(m):
    for s in (1, -1):
        g = Geo()
        F = frame(NOZ, NOZD, X)
        g.add(ball(NOZ, .17, NOZD, 'bronze', 8, 22))
        g.add(lathe([(.12, .08), (.20, .12), (.215, .18), (.17, .23), (.155, .27), (.20, .37), (.265, .50), (.315, .66), (.330, .78), (.318, .79), (.300, .70), (.25, .52), (.18, .38), (.11, .29, 'dark'), (0, .29, 'dark')], 32, F, 'steel'))
        for z, r in ((.40, .222), (.52, .280), (.64, .316)):
            g.add(ring(r - .012, r + .012, z - .014, z + .014, .005, 32, F, 'bronze'))
        for a in range(8):                                        # cooling pipes down the bell
            q = R('Z', 45 * a + 12)
            g.add(tube([xf(F @ q, p) for p in ((.20, 0, .20), (.185, 0, .28), (.235, 0, .40), (.300, 0, .54), (.338, 0, .70))], .011, 6, 'steel'))
        g.add(lathe([(0, .30), (.05, .30), (.035, .42), (0, .50)], 14, F, 'dark'))
        m.put(f'Weapons.Thruster_Bell_{sd(s)}', mir(g, s), f'nozzle_{sd(s)}')
        # a half collar of armour round the bell
        A = Loft([xf(F, (0, 0, .10)), xf(F, (0, 0, .26)), xf(F, (0, 0, .50))], [(.29, .29), (.33, .33), (.385, .385)], 2.5, x=X, phase=0.)
        o = max((0., .25, .5, .75), key=lambda v: float(A.at(.5, v)[1]))
        k = Sub(A, (0, 1), (o - .27, o + .27))
        g = shell_(k, .036, .12, .07, bead=.030, mat='blue' if s > 0 else 'cream', label='petal' + sd(s), feats=[feat('groove', .5, .5, .20, .34, .05)] + slots(.5, .16, 3, .06, .18, .026, 'v') + slots(.5, .84, 3, .06, .18, .026, 'v'))
        for v in (.08, .92):
            g.add(bolt(k.frame(.2, v, .002), .016))
        for v in (.2, .5, .8):
            g.add(stay(xf(F, (0, 0, .16)) + (k.at(.3, v) - xf(F, (0, 0, .2))) * .55, k.at(.3, v, -.02), .05, .03, x=NOZD))
        m.put(f'Armor.Thruster_Petal_{sd(s)}', mir(g, s), f'nozzle_{sd(s)}')
        # trailing vane: a long folded blade hinged at the housing's corner
        q = lambda a, b, n=0.: VANE + unit(v3(.24, .46, -1)) * a + unit(v3(.55, -.80, -.20)) * b + unit(v3(.82, .56, .10)) * n
        rows = [[q(-.10, -.14, .06), q(-.10, .04, .10), q(-.10, .22, .04)], [q(.34, -.22, .06), q(.34, .05, .13), q(.34, .34, .04)], [q(1.02, -.18, .06), q(1.06, .07, .13), q(1.06, .36, .04)], [q(1.50, .02, .06), q(1.62, .16, .10), q(1.62, .32, .04)]]
        g, S_ = plate(rows, v3(.82, .56, .1), t=.050, mat='ivory' if s > 0 else 'green', label='vane' + sd(s), feats=[feat('hatch', .30, .5, .30, .24, .05), feat('groove', .74, .60, .30, .20, .05)] + slots(.50, .5, 4, .065, .028, .24, 'u'), bolts=[(.06, .2), (.06, .8), (.40, .08), (.40, .92), (.92, .3), (.92, .8)], br=.018)
        g.add(beam(q(-.06, .04, .0), q(1.30, .12, .02), (.045, .030), (.030, .022), x=unit(v3(.55, -.80, -.20)), nu=6, nv=10, cap=.008))
        for a in (.0, .5, 1.0):
            g.add(stayto(S_, q(a, .06, .02), q(a, .06, .12), .06, .05))
        g.add(cyl(.060, -.12, .12, .010, 16, frame(VANE, v3(.55, -.80, -.20), Z), 'steel'))
        m.put(f'Armor.Vane_{sd(s)}', mir(g, s), f'vane_{sd(s)}')
    g = Geo()
    for s in (-1, 1):
        p = VANE * [s, 1, 1]
        ax = unit(v3(.55 * s, -.80, -.20))
        for e in (-.17, .17):
            g.add(beam(p + ax * e, v3(s * .66, 1.50, p[2] + .02) + ax * e * .7, (.05, .035), x=Z, nu=3, nv=10, cap=.008))
        n = NOZ * [s, 1, 1]
        g.add(ring(.15, .23, -.03, .05, .012, 28, frame(n, NOZD * [s, 1, 1], X), 'frame'))
        for a in (60, 180, 300):                                 # gimbal jacks
            F = frame(n, NOZD * [s, 1, 1], X) @ R('Z', a)
            g.add(cyl(.026, -.10, .12, .005, 12, F @ T(.215, 0, 0), 'steel'))
    m.put('Weapons.Thruster_Gimbals', g, 'backpack')


def outriggers(m):
    """what the cannons stand on"""
    g = Geo()
    for s in (-1, 1):
        r = RING * [s, 1, 1]
        g.add(lathe([(0, -.20), (.18, -.20), (.24, -.15), (.33, -.10), (.34, -.03), (.31, .0), (0, .0)], 34, T(*r), 'frame'))
        g.add(bolt_ring(T(*r) @ T(0, 0, -.065), .345, 16, .013))
        g.add(beam(r + v3(-s * .16, .06, -.12), (s * .66, 1.22, 8.94), (.11, .15), (.12, .17), x=Z, nu=5, nv=14))
        g.add(beam(r + v3(-s * .06, .10, -.16), (s * .72, 1.24, 8.16), (.075, .10), (.075, .10), x=Y, nu=5, nv=12))
        g.add(beam(r + v3(-s * .16, -.14, -.10), (s * .92, .62, 9.02), (.07, .09), x=Z, nu=3, nv=12))
        g.add(gearcase(T(*(r + v3(-s * .20, .30, -.14))), (0, 0), .10, (s * .10, -.08), .07, .09))
        # shell chute from the pack up to the drum
        P = [(s * .70, 1.44, 8.96), (s * .96, 1.52, 9.16), (s * 1.30, 1.44, 9.24), (s * 1.48, 1.30, 9.38)]
        lf = Loft([v3(*p) for p in P], [(.085, .055)] * 4, 4.5, x=Y)
        g.add(solid(lf, 12, 12, .01, 'dark'))
        for u in np.linspace(.04, .96, 11):
            c0 = lf.at(u, 0.) * .5 + lf.at(u, .5) * .5
            c1 = lf.at(min(u + .02, 1), 0.) * .5 + lf.at(min(u + .02, 1), .5) * .5
            c_1 = lf.at(max(u - .02, 0), 0.) * .5 + lf.at(max(u - .02, 0), .5) * .5
            g.add(box(.200, .140, .034, .008, frame(c0, c1 - c_1, Y), 'steel'))
        g.add(tube([(s * .60, 1.06, 9.10), (s * .92, 1.02, 9.34), (s * 1.10, 1.02, 9.24)], .026, 8, 'hosered', rib=.032, collars=[0, 1]))
    m.put('Weapons.Cannon_Outriggers', g, 'backpack')


def pod(m):
    """rocket pod, eight tubes, raised on two arms"""
    F = fr(POD + v3(0, .02, .30), X, unit(v3(0, -.62, .78)))      # z out of the tubes, y along x
    F = frame(POD + v3(0, .02, .30), unit(v3(0, -.62, .78)), X)
    g = box(.96, .50, .62, .04, F, 'green')
    g.add(box(1.00, .54, .07, .018, F @ T(0, 0, .24), 'cream'))
    g.add(box(1.00, .54, .06, .018, F @ T(0, 0, -.24), 'frame'))
    for i in range(4):
        for j in range(2):
            Q = F @ T(-.345 + .23 * i, -.115 + .23 * j, .30)
            g.add(lathe([(.075, 0), (.098, 0), (.098, .05), (.088, .06), (.078, .05), (.078, -.02, 'dark'), (0, -.02, 'dark')], 20, Q, 'steel'))
            g.add(lathe([(.060, -.02), (.052, .02, 'red'), (.026, .062, 'red'), (0, .07, 'red')], 14, Q, 'cream'))
            g.add(lathe([(.080, .0), (.090, -.03), (.070, -.05), (.06, -.02, 'dark'), (0, -.02, 'dark')], 16, F @ T(-.345 + .23 * i, -.115 + .23 * j, -.27), 'steel'))
    for x in (-.30, 0, .30):
        g.add(box(.05, .53, .50, .010, F @ T(x, 0, 0), 'frame'))
    for s in (-1, 1):
        g.add(beam((s * .53, POD[1], POD[2]), xf(F, (s * .52, .02, .02)), (.035, .07), x=X, nu=3, nv=12, cap=.010))
        g.add(cyl(.085, -.05, .05, .012, 18, frame(xf(F, (s * .53, .02, .02)), X, Z), 'bronze'))
        g.add(cyl(.070, -.05, .05, .010, 18, frame((s * .53, POD[1], POD[2]), X, Z), 'steel'))
    m.put('Weapons.Rocket_Pod', g, 'pod')
    g = Geo()
    for s in (-1, 1):
        g.add(clevis((s * .53, POD[1], POD[2]), X, (0, -.5, -1), .085, .12, .030, .30))
        g.add(box(.22, .22, .06, .014, T(s * .53, POD[1] - .16, POD[2] - .16), 'frame'))
    g.add(servo(frame((-.40, POD[1], POD[2]), X, Z), .075, .26))
    # stowage hung on the pack: a spade, a canvas roll, two exhaust stacks
    for s in (-1, 1):
        x = s * .30
        g.add(lathe([(.060, 0), (.075, .02), (.075, .20), (.060, .22), (.060, .30), (.080, .33), (.080, .40), (.066, .40), (.055, .30, 'dark'), (0, .30, 'dark')], 18, frame((x, 1.32, 9.16), (0, .10, 1), X), 'steel'))
    m.put('Weapons.Pod_Mount_and_Stacks', g, 'backpack')


def build(m):
    housing(m)
    thrusters(m)
    outriggers(m)
    pod(m)
