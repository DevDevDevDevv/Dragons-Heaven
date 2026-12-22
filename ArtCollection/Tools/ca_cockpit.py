"""Castellan cockpit: a cabin in the chest behind a two-leaved door. The upper leaf swings up as an awning and carries a cable winch with a
stirrup; the lower one falls forward as a landing. The pilot rides the stirrup up, steps on to the landing, walks in, turns and sits.
Sized for a pilot of 1.70 m."""
from ca_common import *

c = lambda x, y, z: SEAT + v3(x, y, z)                            # points about the pilot's hip
W = .555                                                          # the cabin's half width
RX_ = lambda a: R('X', a)


def leaf(m):
    """the upper leaf"""
    rows = [[up_(.07, .04, 0), up_(.07, .02, .44), up_(.07, -.05, .725)], [up_(.75, .17, 0), up_(.75, .10, .45), up_(.72, -.05, .745)], [up_(1.42, .19, 0), up_(1.40, .11, .44), up_(1.36, -.05, .765)], [up_(1.77, .10, 0), up_(1.76, .05, .42), up_(1.50, -.05, .70)]]
    g, S_ = plate(sym(rows), UPN, t=.060, mat='ivory', label='hatchup', fold=.06,
                  feats=[feat('hole', .20, .70, .15, .26, .04, lip=.030), feat('hole', .345, .77, .15, .26, .04, lip=.030), feat('hole', .49, .84, .15, .20, .04, lip=.030), feat('hatch', .36, .24, .52, .34, .07)] + slots(.72, .22, 5, .06, .16, .028, 'v') + [feat('groove', .74, .72, .26, .36, .05)],
                  bolts=[(.05, .06), (.05, .94), (.42, .03), (.42, .97), (.74, .03), (.74, .97), (.88, .14), (.88, .86)])
    # a raised spine down the middle covers the longerons' bolts
    rows = [[up_(a, h - .012, -w), up_(a, h + .040, -w * .62), up_(a, h + .040, w * .62), up_(a, h - .012, w)] for a, h, w in ((.10, .050, .085), (.75, .172, .115), (1.42, .192, .135), (1.80, .085, .070))]
    g.add(plate(rows, UPN, t=.030, mat='red', label='spine', res=.12, bolts=[(.10, .5), (.42, .5), (.76, .5), (.94, .5)], br=.016)[0])
    m.put('Cockpit.Hatch_Upper_Armor', g, 'hatch_up')
    g = shell_(Offset(Sub(S_, (.13, .57), (.58, .93)), -.040), .016, .15, .06, mat='visor', mat_in='visor', label='')
    m.put('Cockpit.Hatch_Upper_Glass', g, 'hatch_up')
    # inner frame: two longerons, cross pieces, hinge arms, the winch under the beak
    g = Geo()
    for s in (-1, 1):
        for a, b, x0, x1 in ((.02, 1.52, .52, .53), (.10, 1.46, .20, .20)):
            g.add(beam(up_(a, -.105, s * x0), up_(b, -.105, s * x1), (.026, .034), x=X, nu=6, nv=10, cap=.008))
        g.add(cyl(.048, -.055, .055, .008, 16, frame(HU + X * s * .35, X, Z), 'bronze'))
        g.add(beam(HU + X * s * .35, up_(.22, -.10, s * .35), (.045, .034), x=X, nu=3, nv=10, cap=.008, mat='steel'))
        q = CYL['upl_' + sd(s)]['b']
        g.add(lug(q, X, UPN, .058, .080, .024, .09))
        g.add(beam(up_(.42, -.100, s * .52), up_(.42, -.100, s * .655), (.05, .020), x=UPD, nu=2, nv=8, cap=.006))
        # grab handle for the pilot
        g.add(tube([up_(.62, -.12, s * .42), up_(.62, -.20, s * .42), up_(.90, -.20, s * .42), up_(.90, -.12, s * .42)], .013, 8, 'red', smooth=False))
    for a in (.20, .66, 1.16, 1.46):
        g.add(beam(up_(a, -.110, -.55), up_(a, -.110, .55), (.024, .018), x=UPD, nu=5, nv=8, cap=.006))
    F = frame(REEL + UPN * .035, X, UPN)
    for x0, x1, r in ((-.20, -.17, .070), (.17, .20, .070)):
        g.add(cyl(r, x0, x1, .008, 20, F, 'frame'))
    g.add(cyl(.040, -.17, .17, .006, 18, F, 'steel'))
    g.add(servo(F @ T(0, 0, .20), .055, .16))
    g.add(tube([xf(F, (0, 0, .34)), up_(1.45, -.13, .44), up_(1.0, -.14, .47), up_(.3, -.14, .47), HU + v3(.46, .08, -.08)], .012, 7, 'hosered', rib=.015))
    m.put('Cockpit.Access_Winch_Frame', g, 'hatch_up')
    # overhead panels in the awning: they face the pilot when it is shut
    g = Geo()
    for s in (-1, 1):
        F = fr(up_(.42, -.130, s * .36), -UPD, -UPN)
        g.add(box(.24, .32, .05, .012, F, 'frame'))
        g.add(box(.21, .29, .010, .004, F @ T(0, 0, .027), 'dark'))
        for i in range(3):
            for j in range(4):
                Q = F @ T(-.065 + .065 * i, -.10 + .066 * j, .032)
                if (i * 2 + j) % 3:
                    g.add(lathe([(0, 0), (.012, 0), (.012, .008), (.004, .011), (.004, .030), (.007, .034), (0, .040)], 8, Q @ RX_(18 if (i + j) % 2 else -18), 'steel'))
                else:
                    g.add(cyl(.012, 0, .012, .003, 8, Q, ('red', 'amber', 'green')[(i + j) % 3]))
    m.put('Cockpit.Overhead_Panel', g, 'hatch_up')
    for n in ('upl', 'lol'):
        for S_ in 'LR':
            ram(m, CYL, f'{n}_{S_}', f'Cockpit.Access_Ram_{n}_barrel_{S_}', f'Cockpit.Access_Ram_{n}_rod_{S_}')


def landing(m):
    e = LEND
    rows = [[lo_(.03, .06, 0), lo_(.03, .04, .40), lo_(.03, -.045, .725)], [lo_(.48, .14, 0), lo_(.48, .09, .42), lo_(.48, -.045, .765)], [lo_(e, .10, 0), lo_(e, .055, .42), lo_(e, -.045, .775)]]
    g, S_ = plate(sym(rows), LON, t=.055, mat='cream', label='hatchlo', feats=[feat('hatch', .5, .27, .40, .34, .06), feat('groove', .5, .73, .40, .34, .06)], bolts=[(.07, .05), (.07, .95), (.93, .05), (.93, .95), (.93, .35), (.93, .65), (.07, .35), (.07, .65)])
    m.put('Cockpit.Hatch_Lower_Armor', g, 'hatch_lo')
    # its inner face is the landing: chequer plate on bearers, with kick boards
    g = Geo()
    F = fr(lo_(e / 2 + .01, -.105), LOD, -LON)                    # z looks into the cabin, up when it is open
    g.add(box(1.00, e - .06, .022, .005, F, 'frame'))
    for i in range(6):
        for j in range(10):
            g.add(box(.070, .014, .008, .003, F @ T(-.43 + .0955 * j, -.32 + .128 * i, .012) @ R('Z', 38 if (i + j) % 2 else -38), 'steel', base=False))
    for s in (-1, 1):
        for a in (.10, .45, .80):
            g.add(beam(lo_(a, -.05, s * .30), lo_(a, -.10, s * .30), (.04, .03), x=X, nu=2, nv=8, cap=.006))
        g.add(box(.018, e - .10, .075, .005, F @ T(s * .505, 0, .030), 'red'))
        g.add(cyl(.045, -.06, .06, .008, 16, frame(HL + X * s * .34, X, Z), 'bronze'))
        g.add(beam(HL + X * s * .34, lo_(.16, -.09, s * .34), (.05, .028), x=X, nu=3, nv=10, cap=.008, mat='steel'))
        q = CYL['lol_' + sd(s)]['b']
        g.add(lug(q, X, LON, .054, .076, .022, .08))
        g.add(beam(lo_(.45, -.075, s * .48), lo_(.45, -.065, s * .70), (.05, .018), x=LOD, nu=2, nv=8, cap=.006))
    g.add(box(.98, .05, .030, .006, F @ T(0, e / 2 - .06, .012), 'red'))
    m.put('Cockpit.Landing_Step', g, 'hatch_lo')
    # fixed half of the hinge and the sill
    g = Geo()
    g.add(cyl(.024, -.56, .56, .005, 12, frame(HL, X, Z), 'steel'))
    for s in (-1, 1):
        for x in (.20, .48):
            g.add(cyl(.045, -.05, .05, .008, 16, frame(HL + X * s * x, X, Z), 'steel'))
            g.add(beam(HL + X * s * x, HL + v3(s * x, .22, -.05), (.045, .040), x=X, nu=2, nv=10, cap=.008))
        g.add(lug(CYL['lol_' + sd(s)]['a'], X, (0, 1, 0), .054, .076, .022, .16))
        g.add(lug(CYL['upl_' + sd(s)]['a'], X, (0, 1, 0), .058, .080, .024, .16))
        g.add(box(.07, .10, .70, .012, T(s * .625, -.23, 7.72), 'frame'))
    g.add(box(1.10, .10, .045, .010, T(0, HL[1] + .10, HL[2] + .055), 'steel'))
    m.put('Cockpit.Landing_Hinge_Step', g, 'chest')


def stirrup(m):
    """cable in lengths that run out of one another, and at its end a pole with a foot bar and a grip"""
    q = lambda a, x=0., n=0.: REEL + STD * a + X * x + UPN * n
    g = tube([q(0), q(L_CAB / 2), q(L_CAB)], .009, 7, 'steel', smooth=False)
    m.put('Cockpit.Access_Cable_00', g, 'reel')
    for k in range(N_CAB):
        g = tube([q(0), q(L_CAB / 2), q(L_CAB)], .009, 7, 'steel', smooth=False)
        m.put(f'Cockpit.Access_Cable_{k + 1:02d}', g, f'cable_{k + 1}')
    g = Geo()
    F = frame(q(0), STD, X)
    g.add(ring(.0125, .024, .03, L_CAB + .04, .003, 14, F, 'red'))
    g.add(lathe([(.014, .02), (.034, .03), (.034, .07), (.024, .085)], 14, F, 'bronze'))
    g.add(cyl(.018, L_CAB + .03, BAR - .02, .004, 12, F, 'steel'))
    for s in (-1, 1):
        g.add(tube([q(.33), q(.33, s * .13), q(.33, s * .16), q(.45, s * .16)], .013, 8, 'rubber', smooth=False))
    g.add(cyl(.030, BAR - .10, BAR - .02, .006, 14, F, 'bronze'))
    Q = fr(q(BAR), UPN, -STD)
    g.add(box(.42, .13, .022, .006, Q, 'frame'))
    for x in (-.17, -.11, -.05, .05, .11, .17):
        g.add(box(.018, .11, .010, .003, Q @ T(x, 0, .014), 'rubber', base=False))
    for x in (-.205, .205):
        g.add(box(.012, .13, .06, .004, Q @ T(x, 0, .020), 'red'))
    m.put('Cockpit.Access_Stirrup', g, 'stirrup')


SIDE = [(-1.14, 7.06), (.50, 7.06), (.50, 8.98), (-.80, 8.98), (-1.06, 8.62), (-1.46, 7.98), (-1.40, 7.72)]


def cabin(m):
    g = Geo()
    for s in (-1, 1):
        F = np.eye(4)                                             # local x = world y, local y = world z
        F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = Y, Z, X, (s * (W + .012), 0, 0)
        g.add(prism(SIDE, .020, .005, F, 'inner', mid=True))
        for y, z0, z1 in ((.42, 7.12, 8.94), (-.02, 7.12, 8.94), (-.50, 7.12, 8.94), (-.96, 7.12, 8.62)):
            g.add(box(.030, .045, z1 - z0, .008, T(s * (W - .012), y, (z0 + z1) / 2), 'frame'))
        g.add(box(.030, 1.26, .045, .008, T(s * (W - .012), -.15, 8.90), 'frame'))
        g.add(box(.030, 1.52, .050, .008, T(s * (W - .012), -.30, 7.98), 'frame'))
        P = [v3(s * W, y, z) for y, z in SIDE[3:]] + [v3(s * W, SIDE[0][0], SIDE[0][1])]
        g.add(tube(P, .020, 8, 'rubber', smooth=False))
    g.add(box(2 * W, .022, 1.92, .005, T(0, .50, 8.02), 'inner'))
    g.add(box(2 * W, 1.34, .022, .005, T(0, -.15, 8.985), 'inner'))
    for x in (-.30, .30):
        g.add(box(.05, .035, 1.84, .008, T(x, .475, 8.02), 'frame'))
    g.add(box(2 * W, .035, .06, .008, T(0, .475, 8.62), 'frame'))
    # bolted gusset plates over every crossing of the frame
    knots = [frame((s * (W - .030), y, z), (-s, 0, 0), Z) for s in (-1, 1) for z, ys in ((7.98, (.42, -.02, -.50, -.96)), (8.895, (.42, -.02, -.50))) for y in ys]
    knots += [frame((x, .4545, 8.62), (0, -1, 0), Z) for x in (-.30, .30)]
    for F in knots:
        g.add(box(.086, .086, .014, .004, F, 'steel'))
        for a in (-.028, .028):
            for b in (-.028, .028):
                g.add(cyl(.0075, .005, .013, .002, 6, F @ T(a, b, 0), 'steel'))
    m.put('Cockpit.Cabin_Interior', g, 'chest')
    g = box(2 * W, 1.66, .030, .006, T(0, -.32, FLOOR - .020), 'frame')
    for i in range(11):
        for j in range(7):
            g.add(box(.080, .016, .008, .003, T(-.45 + .15 * j, -1.05 + .142 * i, FLOOR - .004) @ R('Z', 38 if (i + j) % 2 else -38), 'steel', base=False))
    m.put('Cockpit.Floor', g, 'chest')
    # quilted pads along the walls; a lamp, bottles, first aid and stowage behind the seat
    g = Geo()
    for s in (-1, 1):
        for y0, y1 in ((-.47, -.05), (.01, .39)):
            for k in range(4):
                z = 8.14 + .165 * k
                g.add(solid(Loft([(s * (W - .012), y0 + .02, z), (s * (W - .016), (y0 + y1) / 2, z), (s * (W - .012), y1 - .02, z)], [(.022, .078)] * 3, 2.4, x=X), 7, 12, .020, 'canvas' if s > 0 else 'leather'))
    m.put('Cockpit.Wall_Pads_Interior', g, 'chest')
    g = Geo()
    for x, mt in ((-.42, 'red'), (-.29, 'cream')):
        g.add(bottle(T(x, .39, 7.14), .056, .46, mt))
    g.add(box(.30, .015, .03, .004, T(-.355, .33, 7.42), 'steel'))
    g.add(box(.26, .13, .32, .02, T(.38, .39, 7.30), 'green'))
    g.add(box(.05, .02, .06, .006, T(.38, .32, 7.36), 'bronze'))
    F = frame((W - .02, .20, 7.62), -X, Z)
    g.add(box(.30, .34, .10, .015, F @ T(0, 0, .03), 'cream'))
    for a, b in ((.11, .024), (.024, .11)):
        g.add(box(a, b, .006, .001, F @ T(0, 0, .083), 'red'))
    for x, mt in ((-.22, 'hose'), (-.16, 'hosered'), (.20, 'hose')):
        g.add(tube([(x, .47, 7.12), (x, .46, 7.6), (x * 1.2, .46, 8.2), (x, .47, 8.92)], .018, 7, mt, rib=.022))
    m.put('Cockpit.Equipment', g, 'chest')
    m.put('Cockpit.Equipment_Lantern', lantern(T(.36, .28, 8.97), .28), 'chest')


def chair(m):
    g = Geo()
    # sprung on two inclined struts from the rear wall and two posts
    for x in (-.19, .19):
        g.add(beam((x, .46, 7.24), c(x, .10, -.16), (.024, .034), x=X, nu=4, nv=10, cap=.008))
        g.add(beam((x, .46, 8.36), c(x, .31, .54), (.022, .030), x=X, nu=3, nv=10, cap=.008))
        g.add(box(.09, .04, .16, .012, T(x, .47, 7.24), 'frame'))
        g.add(box(.09, .04, .14, .012, T(x, .47, 8.36), 'frame'))
        for r, a, b, mt in ((.034, 0, .15, 'frame'), (.020, .14, .27, 'chrome')):
            g.add(cyl(r, a, b, .005, 14, frame((x, -.04, FLOOR + .01), Z, X), mt))
        g.add(spring((x, -.04, FLOOR + .04), (x, -.04, FLOOR + .25), .050, .009, 6, 6, 'steel'))
    g.add(beam(c(-.24, -.02, -.185), c(.24, -.02, -.185), (.04, .022), x=Y, nu=3, nv=10, cap=.008))
    m.put('Cockpit.Seat_Mount', g, 'chest')
    BK = Net([[c(-.245, .02, -.11), c(-.20, .17, -.11), c(.20, .17, -.11), c(.245, .02, -.11)], [c(-.30, .05, .20), c(-.24, .26, .20), c(.24, .26, .20), c(.30, .05, .20)], [c(-.30, .13, .50), c(-.23, .33, .50), c(.23, .33, .50), c(.30, .13, .50)],
              [c(-.20, .24, .72), c(-.15, .38, .72), c(.15, .38, .72), c(.20, .24, .72)], [c(-.19, .22, .96), c(-.13, .38, .96), c(.13, .38, .96), c(.19, .22, .96)]], (0, 1, 0), 's', 's')
    g = shell_(BK, .026, .09, .16, bead=.024, mat='green', mat_in='inner', label='bucket', feats=slots(.35, .5, 4, .06, .024, .20, 'u'))
    PN = Net([[c(-.255, .17, -.04), c(-.21, .15, -.145), c(.21, .15, -.145), c(.255, .17, -.04)], [c(-.275, -.12, -.03), c(-.22, -.12, -.150), c(.22, -.12, -.150), c(.275, -.12, -.03)], [c(-.22, -.42, -.035), c(-.18, -.42, -.095), c(.18, -.42, -.095), c(.22, -.42, -.035)]], (0, 0, -1), 's', 's')
    g.add(shell_(PN, .026, .09, .16, bead=.024, mat='green', mat_in='inner', label=''))
    m.put('Cockpit.Seat_Bucket', g, 'seat')
    g = Geo()
    for k in range(5):                                            # back: broad cross rolls; seat: two long pads
        p = lerp(c(0, .105, .05), c(0, .245, .58), k / 4)
        g.add(solid(Loft([p + v3(-.200, -.03, 0), p + v3(-.10, 0, 0), p + v3(.10, 0, 0), p + v3(.200, -.03, 0)], [(.040, .062), (.046, .068), (.046, .068), (.040, .062)], 2.4, x=Y), 8, 12, .020, 'leather'))
    for x in (-.11, .11):
        g.add(solid(Loft([c(x, .09, -.080), c(x, -.08, -.088), c(x, -.26, -.070), c(x, -.41, -.032)], [(.100, .038), (.108, .046), (.104, .042), (.086, .030)], 2.5, x=X), 12, 14, .022, 'leather'))
    g.add(solid(Loft([c(0, .275, .74), c(0, .285, .84), c(0, .285, .93)], [(.115, .034), (.130, .042), (.110, .034)], 2.8, x=X), 7, 14, .020, 'leather'))
    m.put('Cockpit.Seat_Cushions', g, 'seat')
    g = Geo()
    for s in (-1, 1):
        g.add(solid(Loft([c(s * .105, .270, .68), c(s * .105, .165, .57), c(s * .105, .075, .36), c(s * .095, .010, .16), c(s * .060, -.050, .055)], [(.026, .005)] * 5, 5, x=X), 16, 8, .001, 'canvas'))
        g.add(solid(Loft([c(s * .245, .02, .00), c(s * .190, -.050, .040), c(s * .080, -.090, .052)], [(.024, .005)] * 3, 5, x=Y), 8, 8, .001, 'canvas'))
        g.add(box(.062, .014, .050, .004, frame(c(s * .105, .108, .45), (0, -1, .42), X), 'steel'))
    g.add(lathe([(0, 0), (.044, 0), (.050, .010), (.050, .022), (.036, .032), (0, .032)], 12, frame(c(0, -.075, .06), (0, -.3, 1), X), 'bronze'))
    m.put('Cockpit.Seat_Harness', g, 'seat')


def controls(m):
    g = Geo()
    for s in (-1, 1):                                             # side desks, and on each a gun-laying stick with its trigger
        g.add(box(.165, .84, .060, .015, T(*c(s * .455, -.22, .085)), 'frame'))
        g.add(box(.145, .80, .012, .004, T(*c(s * .455, -.22, .118)), 'dark'))
        for y in (-.56, .12):
            g.add(box(.05, .06, .36, .010, T(*c(s * .50, y, -.12)), 'frame'))
        g.add(box(.110, .25, .034, .012, T(*c(s * .425, -.030, .142)), 'leather'))
        b = c(s * .405, -.270, .124)
        g.add(lathe([(.044, 0), (.046, .012), (.030, .024), (.038, .036), (.024, .050), (.030, .062), (.016, .080), (.013, .10)], 14, T(*b), 'rubber'))
        g.add(solid(Loft([b + v3(0, 0, .085), b + v3(-s * .004, .008, .135), b + v3(-s * .008, .018, .195), b + v3(-s * .010, .020, .235)], [(.019, .024), (.024, .030), (.022, .028), (.028, .032)], 2.4, x=X), 7, 12, .007, 'rubber'))
        g.add(box(.012, .020, .040, .004, T(*(b + v3(-s * .008, -.022, .18))), 'red'))
        for j in range(5):
            for i in range(2):
                F = T(*c(s * (.45 + .055 * i), -.36 - .055 * j, .124))
                if (i + j) % 2:
                    g.add(cyl(.013, 0, .014, .003, 8, F, ('red', 'amber', 'green')[j % 3]))
                else:
                    g.add(lathe([(0, 0), (.013, 0), (.013, .008), (.004, .011), (.004, .034), (.007, .038), (0, .044)], 8, F @ RX_(18 if j % 2 else -18), 'steel'))
        # pedals on arms from the floor, a clear way between them
        x = s * .185
        p = c(x, -.655, -.325)
        g.add(box(.125, .028, .235, .008, T(*p) @ RX_(34), 'steel'))
        for k in range(4):
            g.add(box(.110, .012, .017, .003, T(*p) @ RX_(34) @ T(0, .017, -.080 + .054 * k), 'rubber'))
        g.add(beam((x, p[1] - .10, FLOOR), p + v3(0, -.03, 0), (.030, .040), (.022, .026), x=X, nu=3, nv=10, cap=.008, mat='frame'))
        g.add(box(.13, .16, .030, .010, T(x, p[1] - .10, FLOOR + .008), 'frame'))
    m.put('Cockpit.Controls', g, 'chest')
    # an instrument pod for either gun, on the side walls ahead of the desks
    g = Geo()
    for s in (-1, 1):
        o = c(s * .430, -.78, .42)
        F = fr(o, Z, (-s * .55, 1, .18))
        g.add(box(.25, .38, .15, .024, F @ T(0, 0, -.08), 'frame'))
        g.add(box(.225, .355, .012, .005, F @ T(0, 0, -.003), 'dark'))
        for k, (x, y, r) in enumerate(((0, .075, .082), (-.062, -.055, .036), (.050, -.060, .042), (-.05, -.135, .030), (.045, -.140, .026))):
            g.add(lathe([(r * 1.15, 0), (r * 1.15, .014), (r, .018), (r * .97, .009, 'amber' if k == 0 else 'cream'), (r * .3, .009), (0, .011, 'dark')], 20, F @ T(x, y, .003), 'steel'))
            g.add(box(r * .76, r * .10, .004, .001, F @ T(x, y, .017) @ R('Z', 40 + 71 * k + 30 * s) @ T(r * .30, 0, 0), 'red'))
        g.add(tube([xf(F, (-.09, .20, .0)), xf(F, (-.09, .20, .07)), xf(F, (.09, .20, .07)), xf(F, (.09, .20, .0))], .010, 7, 'red', smooth=False))
        g.add(beam(xf(F, (0, -.05, -.13)), (s * (W - .01), o[1] + .02, o[2] - .06), (.05, .035), x=Z, nu=2, nv=8, cap=.006))
        g.add(tube([xf(F, (.02, -.18, -.10)), c(s * .50, -.74, .16), c(s * .52, -.62, .05)], .016, 7, 'hosered', rib=.020))
    m.put('Cockpit.Instrument_Pods', g, 'chest')
    # sighting binoculars on a swan neck from the ceiling, parked to the pilot's right
    g = Geo()
    o = c(-.27, -.38, .90)
    g.add(tube([(-.34, .0, 8.97), (-.34, -.06, 8.78), (-.32, -.24, 8.66), o + v3(0, .02, .07)], .018, 9, 'steel', collars=[0, 1]))
    F = frame(o, (.45, 1, -.25), X)
    g.add(box(.17, .08, .12, .018, F, 'frame'))
    for u in (-.034, .034):
        g.add(lathe([(.020, .05), (.027, .06), (.027, .10), (.033, .125, 'rubber'), (.023, .13), (.019, .10, 'lens'), (0, .10, 'lens')], 12, F @ T(u, 0, 0), 'steel'))
    g.add(cyl(.030, -.02, .02, .004, 12, frame((-.34, .0, 8.97), Z, X), 'frame'))
    m.put('Cockpit.Periscope', g, 'chest')


def build(m):
    leaf(m)
    landing(m)
    stirrup(m)
    cabin(m)
    chair(m)
    controls(m)
