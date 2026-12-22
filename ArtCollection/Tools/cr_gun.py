"""Carillon siege gun: cradle on trunnions, recoiling barrel, mantlet, recuperators, shell drum and rammer"""
from cr_common import *

RB = .375                                                        # barrel radius behind the evacuator


def gun(m):
    G = lambda g: g.xf(GM)
    # ---------------- cradle: the elevating mass
    g = solid(Loft([(0, 0, -1.10), (0, .02, -.80), (0, .03, .10), (0, .02, .80), (0, 0, 1.12)], [(.50, .52), (.59, .64), (.60, .66), (.58, .62), (.52, .53)], 3.4, x=X), 9, 24, .03, 'frame')
    for z in (-.70, -.05, .62):
        g.add(box(1.24, 1.36, .13, .025, T(0, .03, z), 'frame'))
        for a in (-1, 1):
            for b in (-.42, 0, .42):
                g.add(bolt(T(a * .62, .03 + b, z) @ R('Y', 90 * a), .034, washer=False))
    for a in (-1, 1):                                            # trunnions
        F = T(a * .58, 0, 0) @ R('Y', 90 * a)
        g.add(lathe([(.34, -.02), (.34, .05), (.27, .08), (.25, .09), (.25, .34), (.21, .37), (0, .37)], 28, F, 'steel'))
        g.add(bolt_ring(F @ T(0, 0, .05), .305, 10, .020))
    # elevating arc and its pinion housing on the inner side
    a = np.linspace(radians(-64), radians(30), 15)
    arc = [(.60 * cos(q), .60 * sin(q)) for q in a] + [(.46 * cos(q), .46 * sin(q)) for q in a[::-1]]
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = (0, 0, -1), (0, 1, 0), (1, 0, 0), (.63, 0, 0)
    g.add(prism(arc, .06, .008, F, 'bronze'))
    for q in np.linspace(radians(-62), radians(28), 24):
        g.add(box(.030, .036, .055, .004, F @ R('Z', degrees(q)) @ T(.612, 0, .03), 'bronze'))
    m.put('Weapons.Gun_Cradle', G(g), 'gun_pitch')

    # ---------------- jacket ahead of the cradle: slotted cooling sleeve and the steady's collar
    g = lathe([(.42, 1.06), (.54, 1.08), (.56, 1.12), (.56, 1.30), (.50, 1.34), (.50, 2.02), (.55, 2.06), (.55, 2.14), (.62, 2.18), (.62, 2.52), (.55, 2.56), (.55, 2.64), (.50, 2.68), (.50, 3.02), (.47, 3.08), (.42, 3.10), (.42, 1.06)], 36, None, 'frame')
    for k in range(12):
        g.add(box(.03, .085, .46, .012, R('Z', 30 * k + 15) @ T(.497, 0, 1.68), 'dark'))
        g.add(box(.03, .085, .20, .012, R('Z', 30 * k + 15) @ T(.497, 0, 2.85), 'dark'))
    g.add(ring(.60, .665, 2.20, 2.50, .012, 36, None, 'bronze'))
    g.add(bolt_ring(T(0, 0, 3.08), .455, 14, .014))
    for x in (-.40, .40):                                        # eyes for the elevating rams
        g.add(lug((x, -.74, 2.36), X, (0, 1, 0), .15, .26, .055, .22))
    m.put('Weapons.Gun_Jacket', G(g), 'gun_pitch')
    # recuperators above, buffer below
    g = Geo()
    for x in (-.235, .235):
        F = T(x, .70, -1.16)
        g.add(lathe([(0, 0), (.11, 0), (.135, .03), (.135, .20), (.118, .22), (.118, 1.00), (.134, 1.02), (.134, 1.12), (.118, 1.14), (.118, 2.10), (.134, 2.12), (.134, 2.22), (.118, 2.24), (.118, 3.00), (.142, 3.02), (.142, 3.20), (.11, 3.24), (.07, 3.24), (.07, 3.30, 'rubber'), (0, 3.30)], 20, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, 3.235), .105, 8, .012))
        g.add(tube([(x, .82, -.92), (x * 1.2, .92, -.80), (x * 1.2, .93, .2), (x * 1.2, .92, 1.5), (x, .82, 1.70)], .022, 7, 'bronze', n=20))
    g.add(lathe([(0, -1.0), (.14, -1.0), (.165, -.97), (.165, -.80), (.15, -.78), (.15, 1.9), (.17, 1.93), (.17, 2.10), (.12, 2.14), (0, 2.14)], 20, T(0, -.72, 0), 'frame'))
    for z in (-.75, .62, 1.62):
        g.add(box(.80, .13, .10, .02, T(0, .66, z), 'steel'))
        g.add(box(.42, .12, .10, .02, T(0, -.66, z), 'steel'))
    m.put('Weapons.Gun_Recuperators', G(g), 'gun_pitch')

    # ---------------- mantlet: a rounded cast shield with a slot for the sight
    MT = Loft([(0, .04, .72), (0, .04, 1.02), (0, .02, 1.46), (0, 0, 1.88), (0, 0, 2.08)], [(.80, .92, 1.00, .74), (.90, 1.04, 1.12, .80), (.86, 1.00, 1.04, .74), (.70, .78, .80, .64), (.585, .64, .66, .57)], [2.7, 2.6, 2.4, 2.2, 2.1], x=X, phase=.75)
    g = shell(MT, .085, .17, 0, su=[(.30, .036, .03)], closed=True, bead=.060, mat='ivory', label='mantlet',
              feats=[feat('hole', .60, .335, .30, .24, .10, lip=.05), feat('hatch', .62, .66, .32, .44, .09), feat('groove', .62, .50, .34, .40, .08)] + slots(.62, .82, 4, .10, .30, .044, 'v') + slots(.62, .18, 4, .10, .30, .044, 'v'))
    for v in np.arange(10) / 10 + .03:
        g.add(bolt(MT.frame(.12, v, .002), .034))
    m.put('Weapons.Mantlet_Armor', G(g), 'gun_pitch')
    g = lens(MT.frame(.60, .335, -.07) @ T(0, 0, 0), .075, .16, 'lens', 'frame')
    g.add(box(.40, .34, .05, .02, MT.frame(.60, .335, -.22), 'dark'))
    m.put('Head.Gun_Sight', G(g), 'gun_pitch')

    # ---------------- recoiling parts: breech, tube, evacuator, brake
    P = [(0, -1.30), (.40, -1.30), (.40, 3.02), (.385, 3.05), (RB, 3.12), (RB, 3.52), (.40, 3.56), (.43, 3.62, 'bronze'), (.43, 3.74), (.40, 3.78, 'cream'), (.475, 3.92), (.495, 4.06), (.495, 4.34), (.475, 4.48), (.40, 4.62), (.42, 4.66, 'bronze'), (.42, 4.76), (.36, 4.80, 'steel'),
         (.345, 4.98), (.345, 5.02, 'red'), (.340, 5.18), (.340, 5.20, 'steel'), (.38, 5.24, 'frame'), (.44, 5.28), (.44, 5.38), (.36, 5.42)]
    z = 5.42
    for k in range(3):                                           # three baffles, open between
        P += [(.33, z), (.33, z + .10), (.50 - .015 * k, z + .115), (.52 - .015 * k, z + .14), (.52 - .015 * k, z + .19), (.48 - .015 * k, z + .215)]
        z += .20
    P += [(.40, 6.02), (.36, MUZ + .02), (.235, MUZ + .02), (.215, MUZ - .02), (.205, 5.10, 'dark'), (0, 5.10)]
    g = lathe(P, 36, None, 'steel')
    for k in range(6):                                           # webs of the brake
        g.add(prism([(0, 0), (.62, 0), (.60, .11), (.02, .14)], .055, .008, R('Z', 60 * k + 30) @ T(.345, .0275, 5.40) @ R('X', 90) @ np.array([[0, 1., 0, 0], [1., 0, 0, 0], [0, 0, 1., 0], [0, 0, 0, 1.]]), 'frame'))
    # horn strakes hugging the muzzle, cast claws that steady the brake
    for k in (45, 135, 225, 315):
        F = R('Z', k)
        c = [xf(F, (.42, 0, 4.86)), xf(F, (.56, 0, 5.10)), xf(F, (.60, 0, 5.46)), xf(F, (.545, 0, 5.86)), xf(F, (.47, 0, 6.12))]
        g.add(solid(Loft(c, [(.05, .10), (.085, .11), (.08, .085), (.06, .05), (.02, .015)], 2.6, x=F[:3, 0]), 10, 12, .008, 'ivory'))
    m.put('Weapons.Gun_Barrel', G(g), 'gun_recoil')
    # breech: block, wedge, handle, crosshead that ties the recuperator rods
    g = box(1.06, 1.10, .72, .07, T(0, .0, -1.62), 'frame')
    g.add(box(.34, 1.26, .40, .03, T(0, .06, -1.72), 'steel'))
    g.add(box(.90, .30, .20, .03, T(0, .72, -1.46), 'frame'))
    for x in (-.235, .235):
        g.add(cyl(.055, -1.5, 1.2, .008, 14, T(x, .70, 0), 'chrome'))
        g.add(bolt(T(x, .70, -1.56) @ R('X', 180), .06))
    g.add(cyl(.065, -1.5, .6, .01, 14, T(0, -.72, 0), 'chrome'))
    g.add(box(.34, .30, .20, .03, T(0, -.66, -1.46), 'frame'))
    g.add(lathe([(0, 0), (.30, 0), (.30, .06), (.24, .10), (.205, .10), (.20, .02, 'dark'), (0, .02)], 26, T(0, 0, -1.98) @ R('X', 180), 'steel'))
    for x in (-.40, .40):
        for y in (-.40, .40):
            g.add(bolt(T(x, y, -1.985) @ R('X', 180), .055))
    g.add(tube([(.53, .10, -1.72), (.66, .10, -1.72), (.72, .10, -1.84), (.72, .10, -2.22)], .030, 9, 'steel'))
    g.add(lathe([(0, 0), (.045, .01), (.052, .08), (.040, .17), (0, .19)], 12, T(.72, .10, -2.16) @ R('X', 180), 'red'))
    m.put('Weapons.Gun_Breech', G(g), 'gun_recoil')
    for n in ('el_o', 'el_i'):
        q = CYL[n]
        B, RD = hydraulic(q['a'], q['b'], q['r'], q['pin'], .56, 'frame', port=q['port'], ribs=3)
        m.put(f'Weapons.Ram_{n}_barrel', B, f'hyd_{n}_a')
        m.put(f'Weapons.Ram_{n}_rod', RD, f'hyd_{n}_b')


DRC = v3(-2.02, 1.42, 4.60)                                      # shell drum: centre of its front plate, axis fore and aft
DRR = .66


def carriage(m):
    """what carries the gun on the slewing ring"""
    g = Geo()
    for a in (-1, 1):
        x = TRUN[0] + a * .80
        pts = [(-1.10, 3.68), (1.42, 3.68), (1.30, 3.98), (.46, 4.74), (.32, 4.96), (.06, 5.06), (-.20, 4.98), (-.36, 4.78), (-1.02, 4.02)]
        pts = [(y + TRUN[1] + .40, z) for y, z in pts]
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (0, 1, 0), (0, 0, 1), (1, 0, 0), (x, 0, 0)
        g.add(prism(pts, .13, .022, M, 'frame', mid=True))
        for e in (-1, 1):
            F = frame((x + e * .065, TRUN[1], TRUN[2]), (e, 0, 0), Z)
            g.add(lathe([(.42, -.01), (.42, .03), (.37, .05), (.31, .05), (.30, .02, 'bronze'), (.25, .02)], 30, F, 'frame'))
            g.add(bolt_ring(F @ T(0, 0, .03), .365, 12, .022))
            for y, z, r in ((-.62, 3.98, .15), (.66, 4.02, .19), (.14, 3.98, .16)):
                g.add(lathe([(r * 1.2, -.006), (r * 1.2, .018), (r * 1.02, .026), (r * .95, -.05, 'dark'), (0, -.05)], 22, frame((x + e * .065, y, z), (e, 0, 0), Z), 'frame'))
        for y in (-.98, .20, 1.24):                              # feet on the turntable
            g.add(box(.34, .20, .07, .015, T(x, y, 3.735), 'frame'))
            for e in (-.12, .12):
                g.add(bolt(T(x + e, y, 3.77), .028))
    for y, z in ((-.94, 3.90), (1.18, 3.92)):                    # tie bars between the cheeks
        g.add(cyl(.075, -.80, .80, .012, 14, frame((TRUN[0], y, z), X, Z), 'steel'))
    for n in ('el_o', 'el_i'):
        g.add(lug(CYL[n]['a'], X, -Z, .16, .28, .06, .16))
    m.put('Weapons.Gun_Carriage', g, 'chest')

    # ---------------- shell drum: open-sided revolver of nine, turned by a ring gear, on the right rear
    F = frame(DRC, (0, 1, 0), Z)
    g = Geo()
    for z0, z1 in ((0, .10), (.70, .78), (1.34, 1.46)):
        g.add(lathe([(.20, z0), (DRR - .03, z0), (DRR, z0 + .025), (DRR, z1 - .025), (DRR - .03, z1), (.20, z1), (.20, z0)], 40, F, 'cream' if z0 != .70 else 'frame'))
    g.add(cyl(.17, -.12, 1.62, .02, 22, F, 'steel'))
    for k in range(9):
        p = xf(F, (.455 * cos(2 * pi * k / 9), .455 * sin(2 * pi * k / 9), 1.30))
        g.add(shell_round(p, (0, -1, 0), .135, 1.46, 'cream' if k % 3 else 'blue', 'red' if k % 2 else 'bronze'))
        g.add(box(.05, .14, 1.24, .010, F @ R('Z', 40 * k + 20) @ T(DRR - .05, 0, .72), 'frame'))
    m.put('Weapons.Shell_Drum', g, 'drum')
    g = Geo()
    # its frame, motor and guard
    for y in (-.10, 1.58):
        c = DRC + v3(0, y, 0)
        g.add(ring(.16, .30, -.06, .06, .012, 24, frame(c, Y, Z), 'bronze'))
        g.add(beam(c + v3(.24, 0, -.10), (-1.10, c[1] * .6 + .30, 3.86), (.09, .10), (.13, .12), x=Y, nu=4, nv=12))
        g.add(beam(c + v3(.12, 0, .24), (-1.55, c[1] * .7 + .2, 5.42), (.08, .09), (.10, .10), x=Y, nu=4, nv=12))
    g.add(servo(frame(DRC + v3(0, 1.62, 0), Y, Z), .20, .46))
    m.put('Weapons.Drum_Frame', g, 'chest')
    gd = Loft([DRC + v3(0, -.10, 0), DRC + v3(0, .50, 0), DRC + v3(0, 1.0, 0), DRC + v3(0, 1.60, 0)], [(DRR + .15, DRR + .15), (DRR + .19, DRR + .19), (DRR + .19, DRR + .19), (DRR + .14, DRR + .14)], 2.2, x=X, phase=.25)
    # v: 0 below, .25 right outside, .5 above, .75 inside
    gs = Sub(gd, ([.02, .0, .02], [.98, 1., .98]), (.13, .52))
    g = shell(gs, .055, .16, .35, bead=.044, mat='green', label='drumguard', feats=[feat('hole', .50, .46, .86, .50, .18, lip=.05)] + slots(.50, .88, 5, .12, .046, .24, 'u'))
    for u, v in ((.10, .10), (.10, .90), (.90, .10), (.90, .90)):
        g.add(bolt(gs.frame(u, v, .002), .028))
    m.put('Weapons.Drum_Armor', g, 'chest')
    # loading tray swinging between drum and breech, chain rammer behind it
    p0 = gp(-2.10)
    g = Geo()
    tr = Arch([p0 + v3(0, .02, -.02), p0 + v3(0, .80, -.09), p0 + v3(0, 1.52, -.15)], X, .24, .20, n=2., out=(0, 0, -1))
    g.add(shell(tr, .035, .14, 0, bead=.022, mat='steel', mat_in='steel', label='tray'))
    for t in (.15, .5, .85):
        g.add(ring(.23, .29, -.04, .04, .008, 24, frame(tr.at(t, .5, -.23), (0, -1, .087), X), 'frame'))
    g.add(beam((-1.30, 1.62, 4.02), p0 + v3(-.10, .50, -.30), (.10, .09), (.08, .08), x=Y, nu=4, nv=12))
    g.add(beam((-.62, 1.62, 3.90), p0 + v3(.10, .60, -.32), (.10, .09), (.08, .08), x=Y, nu=4, nv=12))
    e = p0 + v3(0, 1.56, -.14)
    g.add(lathe([(0, 0), (.20, 0), (.24, .03), (.24, .20), (.18, .24), (.18, .42), (.12, .46), (0, .46)], 22, frame(e, (0, 1, -.087), X), 'frame'))
    g.add(lathe([(0, 0), (.16, 0), (.17, .05), (.12, .07), (.05, .09), (.05, .30), (0, .30)], 18, frame(e + v3(0, -.32, .03), (0, 1, -.087), X), 'bronze'))
    g.add(gearcase(frame(e + v3(.26, .10, -.02), X, Z), (0, 0), .16, (.0, -.26), .12, .14))
    g.add(tube([e + v3(.36, .16, -.30), e + v3(.50, .0, -.62), (.10, 1.9, 4.05), (.20, 1.4, 3.86)], .046, 9, 'hose', rib=.052, collars=[0, 1]))
    m.put('Weapons.Rammer', g, 'chest')


def build(m):
    gun(m)
    carriage(m)
