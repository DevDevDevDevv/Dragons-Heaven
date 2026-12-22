"""Carillon pod: armoured tub, glazed canopy, pilot's seat and controls, and the way in: a tray that flips out from under the pod with a
three-stage ladder on its far edge. Sized for a pilot of 1.70 m."""
from cr_common import *

CU, CV = (.016, .640), (.285, .715)                              # the canopy's patch of the egg
FLOOR = 4.18
NOSE_HOLD = (.42, -2.80, 5.06)                                   # top of the horns on the nose, as offsets from the pod's middle
HOOP = (.42, -1.95, 5.03)                                        # and the hoops over the instruments
AXX = X


def tub(m):
    # lower shell: keel and both cheeks, one piece with a seam at the keel
    low = Sub(POD, (.0, 1.), ([-.286, -.283, -.283, -.286], [.286, .283, .283, .286]))
    g = shell(low, .085, .17, 0, su=[(.40, .034, .028)], sv=[(.5, .034, .028)], bead=.056, mat='ivory', label='tub',
              feats=[feat('hatch', .66, .83, .56, .50, .11), feat('hole', .60, .175, .30, .24, .10, lip=.045), feat('groove', .22, .80, .40, .36, .10), feat('groove', .22, .20, .40, .36, .10), feat('hatch', .84, .34, .30, .34, .07)] + slots(.87, .80, 3, .085, .040, .28, 'u'))
    for u in (.10, .30, .52, .78, .96):
        for v in (.025, .975):
            g.add(bolt(low.frame(u, v, .002), .028))
    m.put('Cockpit.Tub_Armor', g, 'chest')
    # fixed crown behind the canopy
    cr = Sub(POD, ([.655, .665, .655], [1., 1., 1.]), (.284, .716))
    g = shell(cr, .075, .17, .10, bead=.050, mat='ivory', label='crown', feats=[feat('hatch', .55, .62, .24, .34, .07)] + slots(.55, .32, 4, .08, .036, .20, 'u'))
    for u, v in ((.14, .05), (.14, .95), (.86, .05), (.86, .95), (.14, .36), (.14, .64)):
        g.add(bolt(cr.frame(u, v, .002), .026))
    m.put('Cockpit.Crown_Armor', g, 'chest')
    # nose casting: closes the egg's tip and carries the driving lamp; the pilot steps over it
    n0 = POD.at(.0, 0., 0) * .5 + POD.at(.0, .5, 0) * .5
    F = frame(n0, (0, -1, -.12), Z)
    g = solid(Loft([n0 + v3(0, .10, .01), n0 + v3(0, .01, .0), n0 + v3(0, -.07, -.01), n0 + v3(0, -.12, -.015)], [(.27, .18), (.315, .215), (.29, .19), (.20, .13)], 2.3, x=X), 8, 28, .03, 'frame')
    g.add(lathe([(.105, .08), (.125, .10), (.125, .15), (.108, .16), (.100, .12, 'amber'), (.05, .145, 'amber'), (0, .15, 'amber')], 22, F, 'steel'))
    for a in range(8):
        q = 2 * pi * (a + .5) / 8
        g.add(bolt(F @ T(.215 * cos(q), .150 * sin(q), .098), .018, washer=False))
    m.put('Cockpit.Nose_Casting', g, 'chest')
    # canopy sill: a seal strip round the opening
    g = Geo()
    P = [POD.at(u, CV[0], -.05) for u in np.linspace(CU[1], CU[0] + .03, 14)] + [POD.at(CU[0] + .01, v, -.05) for v in np.linspace(CV[0] + .05, CV[1] - .05, 9)] + [POD.at(u, CV[1], -.05) for u in np.linspace(CU[0] + .03, CU[1], 14)]
    g.add(tube(P, .030, 8, 'rubber', n=60))
    P = [POD.at(CU[1] + .010, v, -.05) for v in np.linspace(CV[0], CV[1], 15)]
    g.add(tube(P, .030, 8, 'rubber', n=30))
    m.put('Cockpit.Canopy_Seal', g, 'chest')
    # yoke: the pod hangs from the trunk on a ring and two arms, with rubber-bushed struts
    g = lathe([(.60, .02), (.74, .02), (.76, .05), (.76, .20), (.70, .24), (.70, .50), (.62, .54), (.62, .62), (.0, .62)], 36, frame((PC[0] - .02, .04, 5.06), Y, Z), 'frame')
    g.add(bolt_ring(frame((PC[0] - .02, .245, 5.06), Y, Z), .73, 16, .022))
    g.add(box(.62, .70, .74, .05, T(PC[0] - .24, .72, 5.06), 'frame'))
    for x in (-.42, .42):
        g.add(beam((PC[0] + x, .20, 4.62), (PC[0] + x * .8, -.10, 3.74), (.09, .10), (.10, .10), x=X, nu=4, nv=12))
        g.add(beam((PC[0] + x * .9, .20, 5.54), (PC[0] + x * .8, .44, 5.80), (.08, .09), x=X, nu=3, nv=12))
    m.put('Cockpit.Pod_Yoke', g, 'chest')


def canopy(m):
    C = Sub(POD, ([CU[0], CU[0] - .004, CU[0]], [CU[1] - .004, CU[1], CU[1] - .004]), CV)
    # 3 rows of heavy panes; the frame between them carries the hinge load
    wins = []
    for u, su, row in ((.25, .40, ((.5, .60),)), (.27, .34, ((.20, .34), (.80, .34))), (.55, .44, ((.5, .62), (.185, .50), (.815, .50)))):
        for v, sv in row:
            wins.append((u, v, su, sv))
    f = [feat('hole', u, v, su, sv, .10, lip=.036) for u, v, su, sv in wins]
    f += [feat('hatch', .83, .5, .20, .52, .06)] + slots(.83, .20, 5, .075, .17, .034, 'v') + slots(.83, .80, 5, .075, .17, .034, 'v')
    g = shell(C, .070, .16, .10, feats=f, bead=.046, mat='cream', label='canopy')
    for u, v in ((.06, .20), (.06, .80), (.39, .355), (.39, .645), (.70, .355), (.70, .645), (.93, .06), (.93, .94), (.40, .03), (.40, .97)):
        g.add(bolt(C.frame(u, v, .002), .024))
    m.put('Cockpit.Canopy_Armor', g, 'canopy')
    gl = shell(Sub(POD, (CU[0] + .03, CU[0] + (CU[1] - CU[0]) * .74), (CV[0] + .02, CV[1] - .02)), .022, .14, .12, mat='visor', mat_in='visor', label='glass').xf(np.eye(4))
    # the pane sits just behind the frame
    gl = shell(Offset(Sub(POD, (CU[0] + .03, CU[0] + (CU[1] - CU[0]) * .74), (CV[0] + .02, CV[1] - .02)), -.045), .018, .14, .12, mat='visor', mat_in='visor', label='glass')
    m.put('Cockpit.Canopy_Glass', gl, 'canopy')
    # hinge arms and hinge barrel; grab handle and latches inside
    g = Geo()
    for x in (-.34, .34):
        h = CAN_HINGE + v3(x, 0, 0)
        e = POD.at(CU[1] - .13, .5 + x * .16, -.085)
        g.add(prism(link2d((0, 0), .085, (0, float(np.linalg.norm(e - h))), .055, .95, 7), .055, .010, fr(h - X * .0275, e - h, X), 'steel'))
        g.add(lug(CYL['can_l' if x > 0 else 'can_r']['b'], X, Z * 1. - Y * .2, .060, .085, .025, .16))
    for v in (.316, .684):
        P = [POD.at(u, v, -.115) for u in np.linspace(.12, .56, 9)]
        g.add(solid(Loft(P, [(.035, .030)] * 9, 3.4, x=X), 10, 8, .008, 'frame'))
    g.add(tube([POD.at(.13, .42, -.09), POD.at(.13, .42, -.19), POD.at(.13, .58, -.19), POD.at(.13, .58, -.09)], .018, 8, 'red', smooth=False))
    m.put('Cockpit.Canopy_Frame', g, 'canopy')
    g = Geo()
    for x in (-.34, .34):
        h = CAN_HINGE + v3(x, 0, 0)
        g.add(clevis(h, X, (0, .85, -.5), .10, .075, .035, .24))
        g.add(cyl(.045, -.09, .09, .008, 14, frame(h, X, Z), 'steel'))
        g.add(lug(CYL['can_l' if x > 0 else 'can_r']['a'], X, (0, 1, -.25), .060, .085, .025, .20))
    g.add(cyl(.032, -.42, .42, .006, 12, frame(CAN_HINGE, X, Z), 'steel'))
    m.put('Cockpit.Canopy_Hinge', g, 'chest')
    for n in ('can_l', 'can_r'):
        ram(m, CYL, n, f'Cockpit.Ram_{n}_barrel', f'Cockpit.Ram_{n}_rod')


for x, n in ((.34 + .13, 'can_l'), (-.34 - .13, 'can_r')):
    cyl_def(CYL, n, 'chest', (PC[0] + x, -.50, 5.62), 'canopy', (PC[0] + x, -1.24, 5.86), .040, (.95, 1.40), pin=(1, 0, 0), port=(0, 0, -1), ribs=2)


def interior(m):
    c = lambda x, y, z: SEAT + v3(x, y, z)
    # floor, firewall, side frames
    g = box(1.08, 1.74, .045, .012, T(PC[0], -1.10, FLOOR - .02), 'dark')
    for y in np.linspace(-1.80, -.42, 9):
        g.add(box(.86, .055, .016, .004, T(PC[0], y, FLOOR + .008), 'steel'))
    g.add(solid(Loft([(PC[0], -.30, 5.06), (PC[0], -.22, 5.06)], [(.86, .84)] * 2, 2.6, x=X), 2, 30, .02, 'frame'))
    for x in (-.52, .52):
        g.add(box(.16, .05, 1.20, .015, T(PC[0] + x, -.33, 5.04), 'steel'))
    for z in (4.60, 5.62):
        g.add(box(1.24, .05, .12, .015, T(PC[0], -.33, z), 'steel'))
    for u in (.40, .56):
        P = [POD.at(u, v % 1., -.13) for v in np.linspace(-.262, .262, 19)]
        g.add(solid(Loft(P, [(.045, .035)] * 19, 3.4, x=Y), 24, 8, .008, 'frame'))
    m.put('Cockpit.Floor_and_Firewall', g, 'chest')

    # ---- seat: sprung bucket on two inclined rails
    g = Geo()
    for x in (-.17, .17):
        g.add(beam(c(x, -.24, -.40), c(x, .40, .62), (.030, .040), (.030, .040), x=X, nu=4, nv=10, cap=.01, mat='steel'))
        g.add(box(.09, .16, .04, .01, T(*c(x, -.22, -.41)), 'frame'))
        g.add(spring(c(x, .05, -.36), c(x, .10, -.14), .045, .010, 6, 6, 'steel'))
    g.add(beam(c(-.17, .30, .44), c(.17, .30, .44), (.03, .03), x=Z, nu=2, nv=8, cap=.008, mat='steel'))
    m.put('Cockpit.Seat_Rails', g, 'chest')
    BK = Arch([c(0, .10, -.08), c(0, .20, .18), c(0, .28, .46), c(0, .33, .70)], X, [.27, .29, .27, .20], [.16, .17, .13, .07], n=2.6, out=(0, 1, -.2))
    g = shell(BK, .030, .11, .22, bead=.024, mat='green', mat_in='green', label='seatback', feats=[feat('hole', .60, .5, .16, .20, .05, lip=.018)])
    PN = Arch([c(0, .16, -.10), c(0, -.06, -.13), c(0, -.30, -.08), c(0, -.44, -.03)], X, [.27, .29, .28, .24], [.13, .12, .09, .05], n=2.6, out=(0, 0, -1))
    g.add(shell(PN, .030, .11, .22, bead=.024, mat='green', mat_in='green', label='seatpan'))
    m.put('Cockpit.Seat_Shell', g, 'chest')
    g = Geo()
    # cushions: quilted rolls
    for k in range(6):
        t = k / 5
        p = lerp(c(0, .075, .02), c(0, .255, .60), t)
        g.add(solid(Loft([p + v3(-.205 + .03 * t, 0, 0), p + v3(-.10, -.012, 0), p + v3(.10, -.012, 0), p + v3(.205 - .03 * t, 0, 0)], [(.048, .042), (.060, .050), (.060, .050), (.048, .042)], 2.3, x=Z), 8, 12, .02, 'leather'))
    for k in range(5):
        t = k / 4
        p = lerp(c(0, .02, -.055), c(0, -.40, .005), t)
        g.add(solid(Loft([p + v3(-.215, 0, 0), p + v3(-.10, 0, .008), p + v3(.10, 0, .008), p + v3(.215, 0, 0)], [(.050, .036), (.056, .044), (.056, .044), (.050, .036)], 2.3, x=Y), 8, 12, .02, 'leather'))
    g.add(solid(Loft([c(0, .285, .70), c(0, .295, .78), c(0, .305, .90)], [(.12, .045), (.15, .055), (.12, .045)], 2.8, x=X), 6, 16, .02, 'leather'))
    for x in (-1, 1):
        g.add(solid(Loft([c(x * .33, .02, .19), c(x * .33, -.14, .205), c(x * .33, -.30, .20)], [(.040, .028), (.045, .030), (.036, .026)], 3, x=X), 5, 12, .012, 'leather'))
    m.put('Cockpit.Seat_Cushions', g, 'chest')
    g = Geo()
    for x in (-1, 1):                                            # harness
        g.add(solid(Loft([c(x * .10, .30, .68), c(x * .10, .20, .62), c(x * .10, .11, .40), c(x * .09, .03, .18), c(x * .06, -.04, .06)], [(.024, .004)] * 5, 5, x=X), 14, 8, .001, 'canvas'))
        g.add(solid(Loft([c(x * .26, .02, .02), c(x * .20, -.05, .045), c(x * .08, -.09, .055)], [(.022, .004)] * 3, 5, x=Y), 8, 8, .001, 'canvas'))
        g.add(box(.06, .012, .05, .004, frame(c(x * .10, .125, .47), (0, -1, .32), X), 'bronze'))
    g.add(lathe([(0, 0), (.042, 0), (.048, .008), (.048, .022), (.036, .030), (0, .030)], 16, frame(c(0, -.07, .06), (0, -.3, 1), X), 'bronze'))
    m.put('Cockpit.Harness', g, 'chest')

    # ---- controls: two yokes on side consoles, pedals, main panel, range periscope
    g = Geo()
    for x in (-1, 1):
        g.add(box(.20, .96, .34, .03, T(*c(x * .52, -.24, -.16)), 'frame'))
        g.add(box(.17, .90, .03, .010, T(*c(x * .52, -.24, .020)), 'dark'))
        for j in range(5):
            for i in range(2):
                F = T(*c(x * (.48 + .08 * i), .10 - .095 * j, .035))
                if (i + j) % 3 == 0:
                    g.add(lathe([(0, 0), (.018, 0), (.018, .010), (.006, .014), (.005, .045), (.010, .050), (.008, .062), (0, .064)], 8, F @ R('X', 18 * (1 if j % 2 else -1)), 'steel'))
                elif (i + j) % 3 == 1:
                    g.add(cyl(.018, 0, .018, .004, 10, F, 'red' if j % 2 else 'amber'))
                else:
                    g.add(box(.034, .024, .020, .004, F @ T(0, 0, .008), 'cream'))
        # control column: gaiter, stem, spade grip with trigger
        b = c(x * .30, -.62, -.36)
        g.add(lathe([(.075, 0), (.080, .02), (.055, .04), (.066, .055), (.046, .075), (.055, .09), (.036, .11), (.030, .14)], 14, T(*b), 'rubber'))
        tpt = c(x * .27, -.46, .20)
        g.add(tube([b + v3(0, 0, .06), b + v3(0, -.01, .26), tpt + v3(0, -.05, -.10), tpt], .020, 9, 'steel'))
        g.add(solid(Loft([tpt + v3(0, .0, -.02), tpt + v3(-x * .006, .015, .05), tpt + v3(-x * .012, .035, .12), tpt + v3(-x * .012, .035, .15)], [(.022, .027), (.026, .032), (.024, .030), (.030, .034)], 2.4, x=X), 7, 12, .008, 'rubber'))
        g.add(box(.014, .022, .045, .004, T(*(tpt + v3(-x * .008, -.022, .085))), 'red'))
        # pedals
        p = c(x * .19, -.86, -.30)
        g.add(box(.15, .030, .25, .010, T(*p) @ R('X', 24), 'steel'))
        for k in range(4):
            g.add(box(.13, .012, .018, .004, T(*p) @ R('X', 24) @ T(0, -.0 + .018, -.08 + .055 * k), 'rubber'))
        g.add(beam(p + v3(0, -.02, -.10), p + v3(0, -.10, .16), (.022, .030), x=X, nu=2, nv=8, cap=.006, mat='frame'))
    m.put('Cockpit.Controls', g, 'chest')
    # split instrument panel: two binnacles, leaving the middle open to climb through
    g = Geo()
    for x in (-1, 1):
        F = frame(c(x * .47, -.80, .20), (-x * .55, 1, .42), Z)
        g.add(box(.40, .34, .16, .03, F @ T(0, 0, -.09), 'frame'))
        g.add(box(.36, .30, .02, .008, F @ T(0, 0, -.004), 'dark'))
        for i, (u, v, r) in enumerate(((-.095, .06, .062), (.075, .075, .048), (.10, -.045, .040), (0.005, -.06, .044), (-.115, -.085, .034))):
            g.add(lathe([(r * 1.15, 0), (r * 1.15, .012), (r, .016), (r * .97, .008, 'cream'), (r * .3, .008), (0, .010, 'dark')], 18, F @ T(u, v, .004), 'steel'))
            a = .7 + i * 1.3
            g.add(box(r * .75, r * .10, .004, .001, F @ T(u, v, .015) @ R('Z', degrees(a)) @ T(r * .30, 0, 0), 'red'))
        h = [v3(PC[0] + x * a, y, z) for a, y, z in ((.62, -1.86, 4.92), (.62, -1.95, 5.03), (.33, -1.95, 5.03), (.33, -1.86, 4.92))]      # hoop over the binnacle
        g.add(tube(h, .016, 8, 'red', smooth=False))
        for k in range(4):
            g.add(cyl(.011, 0, .014, .003, 8, F @ T(-.12 + .035 * k, .140 - .012, .004), ('red', 'amber', 'green', 'amber')[k]))
        g.add(beam(c(x * .52, -.72, .02), F[:3, 3] - F[:3, 2] * .12, (.04, .05), x=X, nu=2, nv=8, cap=.01))
        g.add(tube([F[:3, 3] - F[:3, 2] * .16 + v3(0, 0, -.06), c(x * .60, -.92, -.04), c(x * .58, -.74, -.22), c(x * .54, -.50, -.30)], .020, 7, 'hose', rib=.024))
    m.put('Cockpit.Instrument_Panels', g, 'chest')
    # gun-laying periscope: swings down from the firewall on the pilot's right
    g = Geo()
    g.add(tube([c(-.50, .62, .72), c(-.52, .30, .92), c(-.44, -.02, .96), c(-.30, -.22, .84)], .026, 9, 'steel', collars=[0, .5, 1]))
    F = frame(c(-.12, -.27, .73), (0, 1, 0), Z)
    g.add(box(.30, .14, .20, .03, F, 'frame'))
    for u in (-.045, .045):
        g.add(lathe([(.028, .09), (.034, .10), (.036, .17, 'rubber'), (.028, .18), (.022, .12, 'lens'), (0, .115)], 14, F @ T(u, 0, 0), 'steel'))
    g.add(tube([xf(F, (-.16, 0, 0)), xf(F, (-.24, -.02, .02)), xf(F, (-.24, -.12, .06))], .014, 7, 'steel'))
    g.add(tube([c(-.26, -.24, .82), c(-.44, -.10, 1.02), c(-.58, .30, .86), c(-.56, .60, .60)], .017, 7, 'hosered', rib=.020))
    m.put('Cockpit.Gun_Periscope', g, 'chest')
    # behind the seat: air bottles, radio, first-aid chest, cable looms, a lamp
    g = Geo()
    for x in (.34, .48):
        g.add(bottle(T(PC[0] + x, -.44, 4.26), .058, .52, 'blue' if x > .4 else 'cream'))
    F = fr((PC[0] - .44, -.36, 5.28), Z, -Y)
    g.add(box(.34, .40, .14, .02, F @ T(0, 0, .07), 'green'))
    for k in range(3):
        g.add(cyl(.030, 0, .026, .004, 14, F @ T(-.10 + .10 * k, .12, .14), 'dark'))
    for k in range(7):
        g.add(box(.24, .010, .010, .002, F @ T(0, -.02 - .022 * k, .142), 'dark'))
    F = fr((PC[0] + .46, -.36, 5.36), Z, -Y)
    g.add(box(.28, .24, .13, .02, F @ T(0, 0, .065), 'cream'))
    g.add(box(.11, .032, .006, .001, F @ T(0, 0, .132), 'red'))
    g.add(box(.032, .11, .006, .001, F @ T(0, 0, .132), 'red'))
    for x, mt in ((-.24, 'hose'), (-.19, 'hosered'), (.22, 'hose')):
        g.add(tube([(PC[0] + x, -.36, 4.40), (PC[0] + x, -.37, 4.9), (PC[0] + x * 1.15, -.37, 5.40), (PC[0] + x * .9, -.36, 5.66)], .020, 7, mt, rib=.024))
    g.add(lantern(T(PC[0] + .30, -.50, 5.86), .32))
    m.put('Cockpit.Equipment', g, 'chest')


TL = TRAY_L
TO = TRAY_HINGE


def access(m):
    """stowed: tray under the pod, ladder folded on it. The tray's hinge is ahead of it, so half a turn lays it out in front of the nose"""
    y0, y1 = TO[1] + .06, TO[1] + TL
    x0 = PC[0]
    # tray is drawn stowed, i.e. upside down: its tread looks at the ground now and at the sky when it is out
    g = Geo()
    for x in (-.47, .47):
        g.add(rail([(x0 + x, y0 - .06, TO[2]), (x0 + x, (y0 + y1) / 2, TO[2]), (x0 + x, y1, TO[2])], .045, .085, 'frame', 4))
    for y in (y0 + .02, y1 - .02):
        g.add(box(.94, .045, .085, .010, T(x0, y, TO[2]), 'frame'))
    for i in range(11):
        g.add(box(.90, .016, .040, .003, T(x0, y0 + .10 + (y1 - y0 - .20) * i / 10, TO[2] - .020), 'steel'))
    for x in (-.30, -.10, .10, .30):
        g.add(box(.014, y1 - y0 - .06, .030, .003, T(x0 + x, (y0 + y1) / 2, TO[2] - .014), 'steel'))
    for x in (-.40, .40):                                        # hinge knuckles
        g.add(cyl(.050, -.06, .06, .008, 14, frame((x0 + x, TO[1], TO[2]), X, Z), 'steel'))
    # painted toe boards at both sides
    for x in (-.50, .50):
        g.add(box(.020, y1 - y0 - .10, .13, .006, T(x0 + x, (y0 + y1) / 2, TO[2] - .055), 'red'))
    m.put('Cockpit.Boarding_Tray', g, 'platform')
    # hinged handrail: lies flat over the tread while stowed, stands up on the outboard side when the tray is out
    g = Geo()
    zr = TO[2] - .085
    hx = x0 + .50
    A = lambda t, y: (hx - t, y, zr)
    g.add(tube([A(0, y0 + .10), A(.80, y0 + .10), A(.90, y0 + .20), A(.90, y1 - .20), A(.80, y1 - .10), A(0, y1 - .10)], .017, 8, 'red', smooth=False))
    g.add(tube([A(.48, y0 + .10), A(.48, y1 - .10)], .013, 7, 'steel', smooth=False))
    g.add(tube([A(0, (y0 + y1) / 2), A(.90, (y0 + y1) / 2)], .013, 7, 'steel', smooth=False))
    for y in (y0 + .10, (y0 + y1) / 2, y1 - .10):
        g.add(cyl(.026, -.035, .035, .005, 12, frame((hx, y, zr), Y, Z), 'frame'))
    m.put('Cockpit.Boarding_Handrail', g, 'handrail')
    g = Geo()
    g.add(cyl(.028, -.62, .62, .006, 12, frame(TO, X, Z), 'steel'))
    for x in (-.55, .55):
        P = POD.at(.27, .06 if x < 0 else -.06, .01)
        g.add(beam((x0 + x, TO[1], TO[2]), (x0 + x * .92, TO[1] + .10, TO[2] + .34), (.045, .07), (.05, .08), x=X, nu=3, nv=10, cap=.012))
        g.add(cyl(.062, -.05, .05, .01, 14, frame((x0 + x, TO[1], TO[2]), X, Z), 'frame'))
        g.add(beam((x0 + x * .9, -.90, 3.86), (x0 + x * .9, -.80, 4.22), (.04, .06), x=X, nu=2, nv=10, cap=.012))         # travel latches
        g.add(box(.09, .13, .05, .012, T(x0 + x * .9, -.93, 3.85), 'steel'))
    g.add(servo(frame((x0 + .62, TO[1], TO[2]), X, Z), .085, .20))
    g.add(servo(frame((x0 - .62, TO[1], TO[2]), -X, Z), .085, .20))
    # fold-out step and grab rails up the nose
    st = v3(x0 + .02, -2.80, 4.30)
    g.add(tube([st + v3(-.20, .34, .10), st + v3(-.20, .02, .0), st + v3(-.16, -.06, .0), st + v3(.16, -.06, .0), st + v3(.20, .02, .0), st + v3(.20, .34, .10)], .020, 8, 'steel', smooth=False))
    g.add(box(.30, .09, .018, .005, T(*(st + v3(0, -.03, .018))), 'steel'))
    m.put('Cockpit.Tray_Mount', g, 'chest')
    g = Geo()
    for v in (.262, .738):
        P = [POD.at(.10, v, -.01), POD.at(.12, v, .085), POD.at(.30, v, .095), POD.at(.32, v, -.01)]
        g.add(tube(P, .019, 8, 'red', smooth=False))
    # two horns on the nose casting: what the pilot holds on to while stepping over it
    for x in (-1, 1):
        q = lambda a, y, z: v3(x0 + x * a, y, z)
        g.add(tube([q(.25, -2.66, 4.54), q(.36, -2.72, 4.56), q(NOSE_HOLD[0], NOSE_HOLD[1] - .03, 4.72), q(NOSE_HOLD[0], NOSE_HOLD[1], NOSE_HOLD[2]), q(NOSE_HOLD[0] - .03, NOSE_HOLD[1] + .13, NOSE_HOLD[2] - .01), q(NOSE_HOLD[0] - .06, -2.60, 4.86), q(.27, -2.585, 4.70)], .019, 8, 'red', smooth=False))
        for p in ((.25, -2.66, 4.54), (.27, -2.585, 4.70)):
            g.add(cyl(.036, -.012, .014, .004, 12, frame(q(*p), (x, 0, 0), Z), 'steel'))
    m.put('Cockpit.Grab_Rails', g, 'chest')
    # ladder: three nested stages lying along the stowed tray, feet towards the hinge
    for k in range(3):
        w = .235 - .034 * k
        L = LAD_L
        zz = LAD_HINGE[2] + .075
        g = Geo()
        a, b = LAD_HINGE[1] + .02, LAD_HINGE[1] - L
        for x in (-w, w):
            g.add(beam((x0 + x, a, zz), (x0 + x, b, zz), (.014, .026 - .003 * k), x=X, nu=2, nv=8, cap=.004, mat='steel' if k else 'frame', n=4))
        n = 5
        for i in range(n):
            y = a - .12 - .295 * i + .004 * k
            g.add(cyl(.013, -w, w, .003, 8, frame((x0, y, zz + (k - 1) * .013), X, Z), 'steel'))
        if k == 0:
            for x in (-w, w):
                g.add(beam((x0 + x, LAD_HINGE[1], LAD_HINGE[2]), (x0 + x, a - .04, zz), (.018, .035), x=X, nu=2, nv=8, cap=.004, mat='frame'))
            g.add(cyl(.020, -.30, .30, .004, 10, frame(LAD_HINGE, X, Z), 'steel'))
        if k == 2:
            for x in (-w, w):
                g.add(cyl(.034, -.02, .02, .006, 12, frame((x0 + x, b + .02, zz), X, Z), 'rubber'))
        m.put(f'Cockpit.Ladder_{k + 1}', g, f'ladder_{k + 1}')


def build(m):
    tub(m)
    canopy(m)
    interior(m)
    access(m)
