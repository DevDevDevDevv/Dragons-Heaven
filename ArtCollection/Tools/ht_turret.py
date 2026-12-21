"""Breakwater: split turret. A domed cap with the revolver magazine showing through its side, cheek plates standing off the sides, and the gun's works open between them"""
from ht_common import *

CAP = Arch([(0, -.86, 3.44), (0, -.30, 3.58), (0, .60, 3.55), (0, 1.50, 3.30), (0, 2.02, 2.98)], X, [1.12, 1.34, 1.34, 1.12, .82], [.60, .80, .80, .58, .24], [2.5, 2.6, 2.6, 2.5, 2.4], out=Z, soft=.08)


def cheek_surf(s):
    return Arch([(s * .70, -2.16, 2.94), (s * .90, -1.72, 3.06), (s * 1.16, -1.05, 3.16), (s * 1.38, -.42, 3.20), (s * 1.44, .02, 3.20)], (s * .38, 0, -1),
                [(.20, .20), (.28, .28), (.33, .34), (.32, .36), (.26, .30)], [.05, .08, .10, .10, .07], 2.8, out=(s, -.3, .25))


def body(m):
    g = Geo()
    g.add(solid(Loft([(0, -1.70, 2.74), (0, -1.10, 2.75), (0, -.35, 2.86), (0, 1.00, 2.88), (0, 1.75, 2.86)], [(.62, .085), (.86, .10), (1.10, .24), (1.12, .24), (.66, .12)], 4.4, x=X), 14, 28, .04, 'frame'))
    R_ = T(T0[0], T0[1], 0)
    g.add(lathe([(.80, 2.37), (1.10, 2.37), (1.13, 2.40), (1.13, 2.47), (1.04, 2.49, 'bronze'), (1.04, 2.55), (1.16, 2.57, 'frame'), (1.16, 2.66), (1.06, 2.69), (.80, 2.69)], 48, R_, 'frame'))
    for k in range(28):
        g.add(bolt(R_ @ R('Z', 360 / 28 * k) @ T(1.13, 0, 2.435) @ R('Y', 90), .017, washer=False))
    # trunnion towers
    for s in (1, -1):
        g.add(prism([(-1.56, 2.78), (-.50, 2.78), (-.52, 3.02), (-.78, 3.24), (-1.14, 3.28), (-1.34, 3.16)], .085, .016, np.array([[0, 0, 1, s * .505], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]), 'frame', mid=True))
        g.add(bearing(frame(GP + X * (s * .545), X * s), .165, .11, 'bronze', 'frame', 8, False))
        for y, z in ((-1.42, 2.88), (-.60, 2.88), (-.66, 3.06)):
            g.add(bolt(frame((s * .550, y, z), X * s), .026))
        g.add(lug(CYL['elev_' + sd(s)]['a'], X, (0, .1, -1), .055, .076, .022, .10))
        # cheek plate struts
        for y, z in ((-1.46, 2.98), (-.35, 3.04), (-.35, 3.24)):
            x = np.interp(y, [-2.16, -1.72, -1.05, -.30], [.70, .90, 1.16, 1.40])
            g.add(beam((s * .50, y + .06, z - .03), (s * (x - .05), y, z), (.045, .036), x=Z, nu=2, nv=8, cap=.008))
    # traverse motor, rangefinder electronics and cable runs on the open shelf beside the gun
    g.add(servo(T(.80, -.98, 2.83), .12, .34, 'steel', 'bronze'))
    g.add(servo(T(-.82, -.94, 2.83), .10, .28, 'steel', 'frame'))
    g.add(junction(T(-.80, -1.30, 2.83) @ R('X', 18), .26, .24, .16, 'frame', 'green'))
    g.add(finbox(T(.76, -1.36, 2.83), .30, .28, .16, 6))
    for e, mt, r in ((.66, 'hosered', .024), (.94, 'bronze', .020), (-.66, 'hose', .028), (-.96, 'hosered', .020)):
        g.add(tube([(e, -1.62, 2.82), (e * 1.02, -1.50, 2.98), (e * 1.02, -1.10, 3.14), (e * .98, -.80, 3.18), (e * .9, -.55, 3.10)], r, 8, mt, n=16, collars=[0, 1]))
    m.put('Turret', g, 'turret')


def cap(m):
    f = [feat('hole', .50, .115, .92, .52, .17, lip=.060),                                             # window onto the magazine (right side)
         feat('hatch', .47, .865, .62, .46, .12), feat('hatch', .30, .30, .34, .34, .08), feat('groove', .78, .40, .40, .50, .10),
         feat('plate', .16, .50, .18, .60, .05, h=.026), feat('hatch', .80, .74, .30, .36, .08), feat('hatch', .13, .80, .20, .30, .06)]
    f += slots(.60, .33, 3, .095, .046, .30, 'u') + slots(.80, .16, 4, .09, .042, .26, 'u')
    g = shell(CAP, .07, .15, .18, su=[(.225, .032, .028), (.695, .034, .028)], feats=f, bead=.058, mat='ivory', label='cap')
    g.add(bolts_on(CAP, [(.05, v) for v in (.10, .30, .42, .58, .70, .90)] + [(.95, v) for v in (.15, .38, .62, .85)], .023))
    for u in (.30, .37, .57, .64):
        g.add(rung(CAP.frame(u, .935, 0) , .24, .075, .015))
    for v in (.30, .70):                              # lifting eyes
        F = CAP.frame(.255, v, 0)
        g.add(box(.09, .11, .03, .008, F @ T(0, 0, .010), 'frame'))
        g.add(ring(.030, .058, -.016, .016, .006, 14, F @ T(0, 0, .065) @ R('X', 90), 'steel'))
    m.put('Turret', g, 'turret')
    # ---- inside the window: revolver magazine, bore parallel to the gun, with its ram and a loaded tray
    g = Geo()
    F = frame((-.80, 1.06, 3.06), -Y, X)
    g.add(lathe([(0, 0), (.30, 0), (.34, .03), (.34, .10), (.315, .13), (.315, .24), (.34, .27), (.34, .34), (.315, .37), (.315, .62), (.34, .65), (.34, .76), (.30, .79), (0, .79)], 30, F, 'cream'))
    for k in range(7):
        q = F @ R('Z', 360 / 7 * k)
        g.add(shell_round(xf(q, v3(.205, 0, .74)), F[:3, 2], .076, .34, 'cream', 'red' if k % 2 else 'blue', 'bronze'))
        g.add(box(.030, .10, .52, .008, q @ R('Z', 180 / 7) @ T(.322, 0, .40), 'frame'))
    g.add(cyl(.060, .70, .98, .014, 14, F, 'steel'))
    g.add(box(.14, .10, .60, .02, T(-.98, -.22, 2.98), 'frame'))
    g.add(servo(F @ T(.0, 0, -.30), .16, .30, 'steel', 'bronze'))
    for y in (.20, 1.10):
        g.add(box(.80, .07, .42, .02, T(-.80, y, 2.96), 'frame'))
    for e, r, mt in ((0, .030, 'bronze'), (.08, .022, 'hosered')):
        g.add(tube([(-1.02, -.45, 3.12 + e), (-1.17, -.1, 3.30 + e * .5), (-1.12, .5, 3.40 + e * .4), (-1.05, 1.1, 3.34 + e * .4)], r, 8, mt, n=14, collars=[0, 1]))
    m.put('Turret', g, 'turret')


def cheeks(m):
    g = Geo()
    for s in (1, -1):
        A = cheek_surf(s)
        f = [feat('hatch', .59, .50, .46, .34, .08), feat('groove', .27, .50, .38, .30, .08)] + (slots(.865, .50, 4, .075, .042, .30, 'u') if s < 0 else [])
        g.add(shell(A, .060, .13, .16, su=[(.43, .030, .026)], feats=f, bead=.048, mat='blue' if s < 0 else 'ivory', label='cheek_' + sd(s)))
        g.add(bolts_on(A, [(u, v) for u in (.05, .47, .95) for v in (.14, .86)], .022))
    # smoke dischargers racked on the left cheek, spare shell clips on the right
    A = cheek_surf(1)
    F = A.frame(.855, .50, .045)
    g.add(box(.42, .16, .07, .02, F @ T(0, 0, -.04), 'frame'))
    for i in range(4):
        q = F @ T(-.15 + .10 * i, 0, .035) @ R('Y', -62)
        g.add(lathe([(0, -.07), (.036, -.07), (.044, -.05), (.044, .13), (.036, .14), (.030, .06, 'dark'), (0, .05)], 12, q, 'steel'))
    m.put('Turret', g, 'turret')


def roof(m):
    g = Geo()
    # commander's cupola with a ring of vision blocks and a periscope head
    F = CAP.frame(.50, .655, -.03)
    g.add(lathe([(.40, -.02), (.40, .06), (.36, .085), (.33, .085), (.33, .16), (.345, .18), (.345, .215), (.31, .235), (0, .235)], 34, F, 'frame'))
    for k in range(9):
        q = F @ R('Z', 40 * k)
        g.add(box(.07, .15, .085, .014, q @ T(.335, 0, .125), 'frame'))
        g.add(box(.012, .115, .045, .003, q @ T(.372, 0, .130), 'lens'))
    g.add(lathe([(.30, .23), (.30, .26), (.27, .285), (.16, .31), (0, .318)], 30, F, 'red'))
    g.add(rung(F @ T(-.08, 0, .300), .24, .055, .013))
    g.add(cyl(.028, -.13, .13, .008, 12, F @ T(.30, 0, .262) @ R('X', 90), 'bronze'))
    # sight head: armoured box with three unequal glasses, the machine's face
    H = fr(v3(.60, -.36, 3.60), Z, -Y)
    g.add(box(.46, .30, .42, .05, H @ T(0, .06, -.02), 'green', taper=(.94, .92)))
    g.add(lens(H @ T(.095, .075, .225), .092, .12, 'lens', 'steel', hood=.09))
    g.add(lens(H @ T(-.10, .115, .215), .052, .10, 'lens', 'steel'))
    g.add(lens(H @ T(-.10, -.005, .215), .036, .08, 'amber', 'steel'))
    g.add(cyl(.085, -.17, -.02, .012, 16, H @ R('X', -90) @ T(0, 0, .06), 'frame'))
    g.add(tube([(.60, -.13, 3.62), (.62, .0, 3.68), (.60, .10, 3.66)], .022, 8, 'hose', n=8, collars=[0, 1]))
    # pintle ring of the roof gun
    g.add(lathe([(.25, -.10), (.25, .0), (.22, .02), (.16, .02), (0, .02)], 26, T(*(RWS - Z * .02)), 'frame'))
    g.add(bolt_ring(T(*RWS), .205, 10, .014))
    m.put('Turret', g, 'turret')
    # ---- roof gun
    g = lathe([(.15, .0), (.17, .02), (.17, .08), (.13, .10), (0, .10)], 22, T(*RWS), 'bronze')
    for s in (1, -1):
        g.add(prism([(-.10, .06), (.10, .06), (.075, .30), (0, .36), (-.075, .30)], .035, .007, T(*(RWS + X * (s * .135))) @ np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]), 'frame', mid=True))
    g.add(box(.16, .24, .20, .02, T(*(RWS + v3(-.27, .04, .22))), 'green'))                     # ammunition box
    g.add(tube([RWS + v3(-.24, .0, .33), RWS + v3(-.16, -.02, .39), RWS + v3(-.07, -.02, .34)], .034, 6, 'bronze', rib=.035))
    m.put('Turret', g, 'rws_yaw')
    P = RWS + Z * .29
    M = fr(P, Z, -Y)
    g = box(.19, .19, .52, .03, M @ T(0, 0, -.02), 'blue')
    g.add(cyl(.045, -.17, .17, .01, 14, M @ R('Y', 90), 'steel'))
    for s in (1, -1):
        g.add(lathe([(0, .22), (.044, .22), (.044, .34), (.032, .36), (.032, .62), (.042, .64), (.042, .68), (.026, .70), (.022, 1.06), (.034, 1.08), (.034, 1.18), (.024, 1.19), (.018, 1.12, 'dark'), (0, 1.12)], 14, M @ T(s * .048, 0, 0), 'steel'))
        g.add(bolt_ring(M @ T(s * .048, 0, .64), .030, 5, .005))
    g.add(box(.10, .07, .30, .012, M @ T(0, .13, .02), 'frame'))
    g.add(tube(xf(M, [(-.07, -.02, -.27), (-.07, -.02, -.36), (0, -.02, -.385), (.07, -.02, -.36), (.07, -.02, -.27)]), .012, 8, 'steel', n=10))
    A = Arch([(0, -.16, .30), (0, .05, .33), (0, .24, .30)], X, .25, .05, 2.6, out=Z)
    g.add(shell(Xf(A, M), .018, .10, .3, mat='cream', bead=.014, feats=[feat('hole', .60, .5, .10, .12, .02, lip=0)], label='rwsshield'))
    m.put('Turret', g, 'rws_pitch')

    # ---- stern basket, aerials and the signal lamp every machine of this line carries
    g = Geo()
    for z in (2.86, 3.10):
        g.add(tube([(-.86, 1.70, z), (-.84, 2.26, z), (-.70, 2.40, z), (.70, 2.40, z), (.84, 2.26, z), (.86, 1.70, z)], .022, 8, 'steel', smooth=False))
    for x in (-.82, -.42, 0, .42, .82):
        y = 2.40 if abs(x) < .8 else 2.10
        g.add(tube([(x, y, 2.84), (x, y, 3.12)], .016, 6, 'steel', smooth=False))
    for i in range(7):
        g.add(box(.05, .62, .016, .004, T(-.72 + .24 * i, 2.08, 2.845), 'steel'))
    g.add(solid(Loft([(-.66, 2.20, 2.96), (-.2, 2.21, 2.965), (.28, 2.20, 2.96)], [(.125, .115), (.135, .12), (.125, .112)], 2.3, x=Y), 8, 16, .03, 'green'))      # rolled tarpaulin
    for x in (-.46, .08):
        g.add(ring(.122, .142, -.022, .022, .006, 18, frame((x, 2.203, 2.965), X), 'hosered'))
    g.add(box(.34, .26, .24, .03, T(.60, 2.18, 2.97), 'cream'))
    g.add(box(.36, .05, .04, .01, T(.60, 2.045, 3.02), 'frame'))
    # whip aerials
    for x, h, tilt in ((-.62, 1.9, .16), (-.36, 1.25, .10)):
        F = CAP.frame(.86, .5 + x * .42, 0)
        o = F[:3, 3]
        g.add(lathe([(.075, -.02), (.075, .03), (.05, .05), (.05, .10), (.035, .12), (.035, .20), (.02, .22), (0, .22)], 14, frame(o, (0, .1, 1)), 'frame'))
        g.add(spring(o + v3(0, .02, .20), o + v3(0, .03, .34), .020, .006, 6))
        g.add(tube([o + v3(0, .03, .33), o + v3(0, .03 + tilt * .4, .33 + h * .5), o + v3(0, .03 + tilt * 1.4, .33 + h)], [.010, .008, .004], 6, 'steel', n=8))
    # lamp on a bent bracket
    a = v3(.86, 1.62, 3.06)
    g.add(tube([a, a + v3(.16, .14, .22), a + v3(.22, .30, .50), a + v3(.24, .50, .56), a + v3(.24, .58, .48)], [.034, .030, .026, .022], 10, 'frame', n=16))
    g.add(lantern(T(*(a + v3(.24, .58, .47))), .72))
    m.put('Turret', g, 'turret')


def build(m):
    for f in (body, cap, cheeks, roof):
        f(m)
