"""Courser cockpit: a glazed lid that swings to the right, and the way in: the belly opens and the whole seat, with its foot rest, side
sticks and harness, rides down to the ground on a three-stage mast. Sized for a pilot of 1.70 m."""
from cs_common import *

DM = (DOOR_Y[0] + DOOR_Y[1]) / 2
DOOR_H = dict(L=belly(DM, DOOR_X, .045), R=belly(DM, -DOOR_X, .045))
CH = CAN_HINGE
cyl_def(CYL, 'can', 'chest', tuple(CH + v3(.20, .76, -.56)), 'canopy', tuple(CH + v3(.30, .76, .15)), .034, (.95, 1.40), pin=(0, 1, 0), port=(0, 1, 0), ribs=1)
for _s, _S in ((1, 'L'), (-1, 'R')):
    for _i, _y in enumerate((-.80, .85)):
        cyl_def(CYL, f'door{_i}_{_S}', 'chest', tuple(DOOR_H[_S] + v3(_s * .03, _y, .60)), f'door_{_S}', tuple(DOOR_H[_S] + v3(-_s * .145, _y, .10)), .026, (.95, 1.42), pin=(0, 1, 0), port=(0, 1, 0), ribs=1)
HINGES = (-2.56, -1.84, -1.06)
c = lambda x, y, z: SEAT + v3(x, y, z)                            # points about the pilot's hip


def canopy(m):
    C = Sub(HULL, ([CAN_U[0], CAN_U[0] - .004, CAN_U[0]], [CAN_U[1] - .004, CAN_U[1], CAN_U[1] - .004]), CAN_V)
    u = lambda y: (uy(y) - CAN_U[0]) / (CAN_U[1] - CAN_U[0])
    f = [feat('hole', u(-2.32), .5, .58, .52, .13, lip=.034), feat('hole', u(-2.20), .165, .56, .34, .11, lip=.034), feat('hole', u(-2.20), .835, .56, .34, .11, lip=.034),
         feat('hole', u(-1.54), .5, .56, .70, .13, lip=.034), feat('hole', u(-1.48), .150, .54, .40, .11, lip=.034), feat('hole', u(-1.48), .850, .54, .40, .11, lip=.034)]
    f += slots(u(-.92), .5, 6, .085, .20, .034, 'v') + [feat('hatch', u(-.93), .18, .26, .34, .07), feat('hatch', u(-.93), .82, .26, .34, .07)]
    g = shell(C, .050, .125, .09, feats=f, bead=.040, mat='ivory', label='canopy')
    for y, v in ((-2.72, .5), (-1.92, .31), (-1.92, .69), (-1.16, .32), (-1.16, .68), (-1.86, .035), (-1.86, .965), (-1.14, .035), (-1.14, .965), (-.72, .10), (-.72, .90)):
        g.add(bolt(C.frame(u(y), v, .002), .020))
    m.put('Cockpit.Canopy_Armor', g, 'canopy')
    gl = shell(Offset(Sub(HULL, (uy(-2.72), uy(-1.10)), (CAN_V[0] + .015, CAN_V[1] - .015)), -.054), .014, .12, .10, mat='visor', mat_in='visor', label='glass')
    m.put('Cockpit.Canopy_Glass', gl, 'canopy')
    g = Geo()
    for y in HINGES:                                             # hinge straps
        h = HULL.at(uy(y), CAN_V[0], .045)
        g.add(cyl(.030, -.055, .055, .006, 12, frame(h, Y, Z), 'steel'))
        st = Offset(Sub(HULL, (uy(y - .055), uy(y + .055)), (CAN_V[0] + .002, CAN_V[0] + .034)), .026)
        g.add(shell(st, .022, .06, .2, bead=0, mat='cream'))
        for v in (.45, .80):
            g.add(bolt(st.frame(.5, v, .002), .012))
    for v in (.345, .655):
        P = [HULL.at(uy(y), v, -.080) for y in np.linspace(-2.66, -.74, 9)]
        g.add(solid(Loft(P, [(.026, .022)] * 9, 3.4, x=Z), 14, 8, .006, 'frame'))
    P = [HULL.at(uy(-1.88), v, -.080) for v in np.linspace(.315, .685, 11)]
    g.add(solid(Loft(P, [(.026, .022)] * 11, 3.4, x=Y), 16, 8, .006, 'frame'))
    P = [HULL.at(uy(y), .655, -.13) for y in (-1.72, -1.60, -1.40, -1.28)]
    g.add(tube([P[0] + v3(0, 0, .05), P[1], P[2], P[3] + v3(0, 0, .05)], .013, 8, 'red', smooth=False))
    g.add(lug(CYL['can']['b'], Y, (.1, 0, 1), .045, .070, .020, .12))
    m.put('Cockpit.Canopy_Frame', g, 'canopy')
    g = Geo()
    for y in HINGES:
        h = HULL.at(uy(y), CAN_V[0], .045)
        for e in (-1, 1):
            g.add(cyl(.032, e * .095 - .035, e * .095 + .035, .006, 12, frame(h, Y, Z), 'frame'))
        st = Offset(Sub(HULL, (uy(y - .13), uy(y + .13)), (CAN_V[0] - .046, CAN_V[0] - .002)), .026)
        g.add(shell(st, .022, .06, .2, bead=0, mat='cream'))
        for u_ in (.18, .82):
            for v in (.25, .62):
                g.add(bolt(st.frame(u_, v, .002), .012))
    g.add(lug(CYL['can']['a'], Y, (-1, 0, -.2), .045, .070, .020, .20))
    # sill seal
    for v in (CAN_V[0] - .004, CAN_V[1] + .004):
        g.add(tube([HULL.at(uy(y), v, -.035) for y in np.linspace(-2.86, -.64, 14)], .018, 7, 'rubber', n=40))
    for y in (-2.86, -.62):
        g.add(tube([HULL.at(uy(y), v, -.035) for v in np.linspace(CAN_V[0], CAN_V[1], 11)], .018, 7, 'rubber', n=26))
    m.put('Cockpit.Canopy_Hinge', g, 'chest')
    ram(m, CYL, 'can', 'Cockpit.Ram_canopy_barrel', 'Cockpit.Ram_canopy_rod')


def doors(m):
    for s, S_ in ((1, 'L'), (-1, 'R')):
        us = [uy(DOOR_Y[0]) + (uy(DOOR_Y[1]) - uy(DOOR_Y[0])) * t for t in np.linspace(0, 1, 7)]
        yy = np.linspace(*DOOR_Y, 40)
        e = [vx(float(np.interp(u, [uy(y) for y in yy], yy)), DOOR_X) for u in us]
        D = Offset(Sub(HULL, (us[0], us[-1]), (.003, e) if s < 0 else ([1 - q for q in e], .997)), .070)
        g = shell(D, .034, .11, .06, bead=.028, mat='cream' if s > 0 else 'red', label='door' + S_, feats=[feat('groove', .30, .5, .44, .22, .07), feat('groove', .70, .5, .44, .22, .07)])
        for y in (.10, .5, .90):
            g.add(bolt(D.frame(y, .5, .002), .016))
        for y in (-.62, .0, .62):
            h = DOOR_H[S_] + v3(0, y, 0)
            g.add(cyl(.028, -.06, .06, .006, 12, frame(h, Y, Z), 'steel'))
            g.add(beam(h, h + v3(-s * .30, 0, -.015), (.035, .018), (.028, .014), x=Y, nu=3, nv=8, cap=.006))
        for i in (0, 1):
            g.add(lug(CYL[f'door{i}_{S_}']['b'], Y, (0, 0, -1), .036, .060, .018, .10))
        m.put(f'Cockpit.Access_Door_{S_}', g, f'door_{S_}')
        for i in (0, 1):
            ram(m, CYL, f'door{i}_{S_}', f'Cockpit.Access_Ram_door{i}_{S_}_barrel', f'Cockpit.Access_Ram_door{i}_{S_}_rod')


def fixed(m):
    """what stays in the hull: side pans, firewall, instrument coaming, mast guide and winch"""
    g = Geo()
    for s in (-1, 1):
        g.add(box(.14, 1.26, .040, .010, T(s * .555, -1.33, 5.345), 'dark'))
        g.add(rail([(s * .485, -2.28, 5.30), (s * .485, -1.55, 5.30), (s * .485, -.80, 5.30)], .036, .10, 'frame', 6))
        for y in (-2.16, -1.62, -1.04):
            g.add(beam((s * .49, y, 5.29), HULL.at(uy(y), .20 if s < 0 else .80, -.07), (.022, .045), x=Y, nu=3, nv=8, cap=.006))
        S_ = 'L' if s > 0 else 'R'
        for i in (0, 1):
            q = CYL[f'door{i}_{S_}']['a']
            g.add(lug(q, Y, (s, 0, .2), .036, .060, .018, .10))
            g.add(beam(q + v3(s * .05, 0, .01), HULL.at(uy(q[1]), .21 if s < 0 else .79, -.05), (.026, .045), x=Y, nu=3, nv=8, cap=.006))
        for y in (-.62, .0, .62):
            for e in (-1, 1):
                g.add(cyl(.030, e * .095 - .032, e * .095 + .032, .005, 12, frame(DOOR_H[S_] + v3(0, y, 0), Y, Z), 'frame'))
            g.add(beam(DOOR_H[S_] + v3(0, y, 0), belly(DM + y, s * .56, .02), (.12, .018), x=Y, nu=2, nv=8, cap=.005))
    # firewall with stiffeners
    g.add(solid(Loft([(0, -.60, 6.02), (0, -.54, 6.02)], [(.80, .80, .80, .92)] * 2, 2.3, x=X, phase=.25), 2, 32, .015, 'frame'))
    for x in (-.42, 0, .42):
        g.add(box(.05, .05, 1.30, .010, T(x, -.62, 6.00), 'steel'))
    for z in (5.62, 6.24, 6.62):
        g.add(box(1.22 if z < 6.5 else .98, .04, .06, .010, T(0, -.62, z), 'steel'))
    m.put('Cockpit.Floor_and_Firewall', g, 'chest')
    g = Geo()
    for x in (-.20, .20):                                        # fixed guide tubes, and the winch that pays out the mast
        g.add(ring(.050, .064, 5.32, 6.80, .004, 18, T(x, MAST_Y, 0), 'frame'))
        for z in (5.36, 5.90, 6.38, 6.74):
            g.add(ring(.062, .080, z - .025, z + .025, .005, 18, T(x, MAST_Y, 0), 'steel'))
            g.add(box(.07, .13, .04, .006, T(x, MAST_Y + .10, z), 'steel'))
    for z in (5.90, 6.38, 6.74):
        g.add(box(.36, .045, .055, .010, T(0, MAST_Y + .02, z), 'frame'))
    F = frame((0, MAST_Y, 6.87), X, Z)
    g.add(lathe([(0, -.30), (.05, -.30), (.05, -.13), (.095, -.13), (.095, -.11), (.062, -.10), (.062, .10), (.095, .11), (.095, .13), (.05, .13), (.05, .30), (0, .30)], 20, F, 'steel'))
    for i in range(7):
        g.add(ring(.060, .074, -.092 + .026 * i, -.070 + .026 * i, .003, 18, F, 'chrome'))
    g.add(servo(F @ T(0, 0, .28), .075, .20))
    for x in (-.27, .27):
        g.add(box(.035, .13, .20, .010, T(x, MAST_Y + .02, 6.83), 'frame'))
    m.put('Cockpit.Access_Mast_Guide', g, 'chest')
    # instrument coaming across the nose, gauges facing the pilot, reflector sight on top
    g = Geo()
    g.add(solid(Loft([(-.50, -2.50, 5.92), (-.25, -2.56, 6.00), (0, -2.58, 6.03), (.25, -2.56, 6.00), (.50, -2.50, 5.92)], [(.13, .13), (.14, .14), (.14, .145), (.14, .14), (.13, .13)], 3.6, x=Y), 14, 18, .03, 'dark'))
    F = frame((0, -2.435, 5.97), (0, 1, .26), Z)
    for i, (x, y, r) in enumerate(((-.36, -.03, .060), (-.215, .02, .050), (-.10, .035, .040), (.015, .03, .062), (.15, .025, .050), (.27, .0, .046), (.385, -.04, .052), (-.13, -.065, .030), (.12, -.07, .030))):
        g.add(lathe([(r * 1.15, 0), (r * 1.15, .012), (r, .016), (r * .97, .008, 'cream'), (r * .3, .008), (0, .010, 'dark')], 18, F @ T(x, y, .0), 'steel'))
        g.add(box(r * .75, r * .10, .004, .001, F @ T(x, y, .013) @ R('Z', 40 + 53 * i) @ T(r * .30, 0, 0), 'red'))
    for k in range(7):
        g.add(cyl(.010, 0, .014, .003, 8, F @ T(-.12 + .04 * k, -.110, .0), ('red', 'amber', 'green')[k % 3]))
    S_ = T(0, -2.55, 6.17)
    g.add(box(.12, .16, .07, .015, S_, 'frame'))
    g.add(lathe([(.030, 0), (.036, .01), (.036, .04), (.028, .05), (.02, .03, 'lens'), (0, .035, 'lens')], 14, S_ @ T(0, .02, .03), 'steel'))
    g.add(box(.13, .006, .13, .002, S_ @ T(0, -.015, .14) @ R('X', -38), 'amber'))
    for x in (-.40, .40):
        g.add(beam((x, -2.52, 5.86), (x * 1.42, -2.44, 5.50), (.035, .045), (.035, .045), x=Y, nu=3, nv=8, cap=.008))
    for x, mt_ in ((-.22, 'hose'), (-.12, 'hosered'), (.16, 'hose')):
        g.add(tube([(x, -2.60, 5.92), (x * 1.6, -2.66, 5.66), (x * 2.4, -2.54, 5.36), (x * 2.7, -2.30, 5.18)], .017, 7, mt_, rib=.021))
    m.put('Cockpit.Instrument_Panels', g, 'chest')
    # consoles along both walls
    g = Geo()
    for s in (-1, 1):
        g.add(box(.17, .88, .20, .025, T(s * .600, -1.42, 5.54), 'frame'))
        g.add(box(.145, .84, .024, .008, T(s * .600, -1.42, 5.646), 'dark'))
        for y in (-1.74, -1.10):
            g.add(beam((s * .62, y, 5.50), HULL.at(uy(y), .23 if s < 0 else .77, -.05), (.03, .05), x=Y, nu=2, nv=8, cap=.006))
        for j in range(8):
            for i in range(2):
                F = T(s * (.570 + .06 * i), -1.79 + .105 * j, 5.658)
                k = (i * 2 + j + (s > 0)) % 4
                if k == 0:
                    g.add(lathe([(0, 0), (.015, 0), (.015, .008), (.005, .012), (.004, .038), (.008, .042), (.006, .052), (0, .054)], 8, F @ R('X', 18 * (1 if j % 2 else -1)), 'steel'))
                elif k == 1:
                    g.add(cyl(.015, 0, .016, .003, 10, F, 'red' if j % 3 else 'amber'))
                elif k == 2:
                    g.add(box(.032, .022, .018, .003, F @ T(0, 0, .007), 'cream'))
                else:
                    g.add(lathe([(.022, 0), (.022, .010), (.018, .014), (.017, .006, 'cream'), (0, .008)], 12, F, 'steel'))
    g.add(tube([(.60, -1.06, 5.64), (.60, -1.10, 5.76), (.585, -1.14, 5.82)], .012, 7, 'steel'))
    g.add(ball(v3(.585, -1.14, 5.835), .026, Z, 'red', 6, 12))
    # behind the pilot's head: radio, bottles, map case
    g.add(box(.30, .13, .22, .02, T(-.52, -.70, 6.12), 'green'))
    for k in range(3):
        g.add(cyl(.022, 0, .022, .004, 12, frame((-.61 + .09 * k, -.766, 6.18), -Y, Z), 'dark'))
    for k in range(5):
        g.add(box(.22, .008, .010, .002, T(-.52, -.768, 6.05 + .020 * k), 'dark'))
    for x, mt_ in ((.62, 'red'), (.735, 'cream')):
        g.add(bottle(T(x, -.68, 5.52), .050, .50, mt_))
    g.add(tube([(.62, -.68, 6.08), (.62, -.74, 6.22), (.50, -.70, 6.34), (.34, -.66, 6.40)], .015, 7, 'hosered', rib=.019))
    g.add(tube([(.735, -.68, 6.08), (.72, -.72, 6.24), (.60, -.66, 6.36)], .015, 7, 'hose', rib=.019))
    g.add(lantern(T(.50, -.76, 6.56), .24))
    m.put('Cockpit.Equipment', g, 'chest')


def lift(m):
    """everything here goes down with the pilot"""
    for i, (bone, r0, r1, z0) in enumerate((('mast_1', .038, .049, 5.28), ('mast_2', .026, .037, 5.22))):
        g = Geo()
        for x in (-.20, .20):
            g.add(ring(r0, r1, z0, z0 + MAST_L - .20, .003, 16, T(x, MAST_Y, 0), 'steel' if i == 0 else 'chrome'))
            g.add(ring(r0, r1 + .020, z0, z0 + .055, .005, 16, T(x, MAST_Y, 0), 'bronze'))
        g.add(box(.36, .040, .048, .008, T(0, MAST_Y, z0 + .028), 'frame'))
        m.put(f'Cockpit.Access_Mast_{i + 1}', g, bone)
    g = Geo()
    for x in (-.20, .20):
        g.add(cyl(.025, 5.17, 5.14 + MAST_L - .16, .004, 14, T(x, MAST_Y, 0), 'chrome'))
        g.add(box(.10, .10, .09, .014, T(x, MAST_Y, 5.170), 'frame'))
        g.add(beam((x, MAST_Y - .03, 5.165), (x * 1.75, TRAY_Y[1] - .02, TRAY_Z - .03), (.035, .035), (.035, .035), x=Z, nu=3, nv=8, cap=.008))
    # tray: frame, tread, four rubber feet, red toe boards, a step at the front edge
    y0, y1 = TRAY_Y
    for x in (-.375, .375):
        g.add(rail([(x, y0, TRAY_Z - .035), (x, (y0 + y1) / 2, TRAY_Z - .035), (x, y1, TRAY_Z - .035)], .036, .070, 'frame', 5))
        g.add(box(.016, y1 - y0 - .30, .075, .005, T(x * 1.05, (y0 + y1) / 2 + .10, TRAY_Z + .030), 'red'))
        for y in (y0 + .12, y1 - .10):
            g.add(cyl(.045, TRAY_Z - .105, TRAY_Z - .065, .010, 14, T(x * .92, y, 0), 'rubber'))
    for y in (y0 + .015, y1 - .015):
        g.add(box(.77, .036, .070, .008, T(0, y, TRAY_Z - .035), 'frame'))
    for i in range(12):
        g.add(box(.72, .014, .032, .003, T(0, y0 + .08 + (y1 - y0 - .16) * i / 11, TRAY_Z - .017), 'steel'))
    for x in (-.24, -.08, .08, .24):
        g.add(box(.012, y1 - y0 - .05, .024, .003, T(x, (y0 + y1) / 2, TRAY_Z - .014), 'steel'))
    m.put('Cockpit.Access_Lift_Tray', g, 'lift')
    # seat on two inclined struts from the mast carriage
    g = Geo()
    for x in (-.16, .16):
        g.add(beam((x, MAST_Y - .13, 5.15), c(x, .10, -.14), (.026, .034), (.026, .034), x=X, nu=3, nv=8, cap=.008, mat='steel'))
        g.add(beam((x, MAST_Y - .13, 5.15), (x, MAST_Y - .13, 6.06), (.024, .028), (.022, .024), x=X, nu=4, nv=8, cap=.008, mat='steel'))
        g.add(beam((x, MAST_Y - .13, 6.02), c(x, .33, .40), (.022, .026), (.022, .026), x=X, nu=2, nv=8, cap=.008, mat='steel'))
        g.add(beam((x, MAST_Y - .02, 5.165), (x, MAST_Y - .15, 5.165), (.036, .030), x=X, nu=2, nv=8, cap=.008))
        g.add(spring(c(x, -.16, -.38), c(x, -.14, -.15), .040, .009, 6, 6, 'steel'))
        g.add(box(.085, .16, .030, .008, T(*c(x, -.16, -.39)), 'frame'))
    m.put('Cockpit.Seat_Struts', g, 'lift')
    BK = Arch([c(0, .11, -.10), c(0, .24, .17), c(0, .35, .43), c(0, .42, .66)], X, [.25, .27, .25, .17], [.14, .15, .11, .06], n=2.6, out=(0, 1, -.3))
    g = shell(BK, .026, .10, .22, bead=.022, mat='red', mat_in='inner', label='seatback', feats=[feat('hole', .58, .5, .15, .18, .05, lip=.016)])
    PN = Arch([c(0, .17, -.10), c(0, -.06, -.13), c(0, -.30, -.09), c(0, -.45, -.03)], X, [.25, .27, .26, .21], [.12, .11, .08, .04], n=2.6, out=(0, 0, -1))
    g.add(shell(PN, .026, .10, .22, bead=.022, mat='red', mat_in='inner', label='seatpan'))
    m.put('Cockpit.Seat_Shell', g, 'lift')
    g = Geo()
    for k in range(5):
        t = k / 4
        p = lerp(c(0, .080, .02), c(0, .32, .56), t)
        g.add(solid(Loft([p + v3(-.19 + .03 * t, 0, 0), p + v3(-.09, -.012, 0), p + v3(.09, -.012, 0), p + v3(.19 - .03 * t, 0, 0)], [(.052, .040), (.064, .048), (.064, .048), (.052, .040)], 2.3, x=Z), 8, 12, .02, 'leather'))
    for k in range(5):
        t = k / 4
        p = lerp(c(0, .02, -.055), c(0, -.41, .010), t)
        g.add(solid(Loft([p + v3(-.20, 0, 0), p + v3(-.09, 0, .008), p + v3(.09, 0, .008), p + v3(.20, 0, 0)], [(.050, .034), (.056, .042), (.056, .042), (.050, .034)], 2.3, x=Y), 8, 12, .02, 'leather'))
    g.add(solid(Loft([c(0, .355, .68), c(0, .375, .76), c(0, .395, .86)], [(.10, .042), (.13, .050), (.10, .042)], 2.8, x=X), 6, 16, .02, 'leather'))
    m.put('Cockpit.Seat_Cushions', g, 'lift')
    g = Geo()
    for x in (-1, 1):
        g.add(solid(Loft([c(x * .10, .36, .64), c(x * .10, .26, .60), c(x * .10, .14, .38), c(x * .09, .03, .17), c(x * .06, -.04, .06)], [(.022, .004)] * 5, 5, x=X), 14, 8, .001, 'canvas'))
        g.add(solid(Loft([c(x * .24, .02, .02), c(x * .19, -.05, .045), c(x * .08, -.09, .055)], [(.020, .004)] * 3, 5, x=Y), 8, 8, .001, 'canvas'))
        g.add(box(.055, .012, .045, .004, frame(c(x * .10, .17, .44), (0, -1, .42), X), 'bronze'))
    g.add(lathe([(0, 0), (.040, 0), (.046, .008), (.046, .020), (.034, .028), (0, .028)], 16, frame(c(0, -.07, .06), (0, -.3, 1), X), 'bronze'))
    m.put('Cockpit.Harness', g, 'lift')
    # controls that travel with the seat: side sticks on the arm rests, a bar with two pedals
    g = Geo()
    for x in (-1, 1):
        g.add(beam(c(x * .27, .12, -.06), c(x * .315, .02, .17), (.024, .034), (.022, .030), x=X, nu=3, nv=8, cap=.006))
        g.add(solid(Loft([c(x * .315, .10, .185), c(x * .315, -.12, .195), c(x * .315, -.32, .190)], [(.036, .022), (.042, .024), (.034, .022)], 3, x=X), 5, 12, .010, 'leather'))
        b = c(x * .315, -.39, .175)
        g.add(box(.085, .13, .07, .014, T(*b), 'frame'))
        g.add(lathe([(.040, .03), (.044, .045), (.030, .055), (.036, .068), (.022, .080), (.016, .10)], 12, T(*b), 'rubber'))
        g.add(solid(Loft([b + v3(0, 0, .09), b + v3(-x * .004, .010, .14), b + v3(-x * .010, .022, .20), b + v3(-x * .012, .024, .235)], [(.020, .024), (.024, .029), (.022, .027), (.027, .030)], 2.4, x=X), 7, 12, .007, 'rubber'))
        g.add(box(.012, .020, .036, .003, T(*(b + v3(-x * .006, -.026, .165))), 'red'))
        for k in range(3):
            g.add(cyl(.009, 0, .010, .002, 8, T(*(b + v3(x * .022 - .022 * k * x, .045, .036))), ('red', 'amber', 'green')[k]))
        p = c(x * .19, -.79, -.29)
        g.add(box(.11, .026, .22, .008, T(*p) @ R('X', 30), 'steel'))
        for k in range(4):
            g.add(box(.098, .012, .016, .003, T(*p) @ R('X', 30) @ T(0, .016, -.075 + .050 * k), 'rubber'))
        g.add(beam(p + v3(0, .02, -.09), p + v3(0, -.09, .02), (.018, .024), x=X, nu=2, nv=8, cap=.005, mat='frame'))
    g.add(cyl(.020, -.30, .30, .004, 12, frame(c(0, -.87, -.34), X, Z), 'steel'))
    for x in (-.29, .29):
        g.add(box(.035, .07, .12, .008, T(*c(x, -.87, -.36)), 'frame'))
    m.put('Cockpit.Controls', g, 'lift')
    # a red hoop over each arm rest: hand holds for sitting down, and the lift's own control box
    g = Geo()
    for x in (-1, 1):
        g.add(tube([c(x * .355, .10, -.30), c(x * .365, .10, .08), c(x * .365, .03, .13)], .013, 8, 'red', smooth=False))
    g.add(tube([c(.37, .02, -.36), c(.385, -.02, -.10), c(.385, -.10, .02)], .012, 7, 'steel'))
    g.add(box(.06, .09, .12, .012, T(*c(.385, -.13, .04)), 'cream'))
    for z in (.015, .065):
        g.add(cyl(.013, 0, .012, .003, 10, frame(c(.416, -.13, z), X, Z), 'red' if z > .03 else 'green'))
    m.put('Cockpit.Access_Lift_Controls', g, 'lift')


def build(m):
    canopy(m)
    doors(m)
    fixed(m)
    lift(m)
