"""Gallowglass small arms on the left: a gun on a balance arm, and a clamp"""
from gg_common import *

A1, A2, E1, E2 = ASH, ASH + AD, AEL, AEL + AD
AU = unit(AEL - ASH)
AFO = unit(AWR - AEL)
JAW = CWR + CF * .20
CN = np.cross(CAX, CF)                 # the clamp opens in the plane of CF and CN


def gun_arm(m):
    # ---- mount on the trunk: an arm out to a turntable
    g = beam(v3(1.22, -.12, 5.52), ASH + v3(-.06, 0, .30), (.12, .10), (.10, .09), x=Y, nu=3, nv=10)
    g.add(lathe([(0, .0), (.20, .0), (.23, .03), (.23, .12), (.17, .16), (0, .16)], 20, frame(ASH + v3(0, 0, .26), Z), 'frame'))
    m.put('Trunk', g, 'chest')
    # ---- base block: turns about the vertical, carries the pivots of the two links
    g = lathe([(0, 0), (.20, 0), (.20, .05), (.14, .07), (0, .07)], 20, frame(ASH + v3(0, 0, .19), Z), 'bronze')
    g.add(prism(link2d((0, 0), .12, tuple((AD @ AH, AD @ Z)), .10, 1.0, 7), .20, .02, fr(ASH - AN * .10, Z, AN) @ np.eye(4), 'frame'))
    g.add(box(.16, .16, .22, .03, T(*(ASH + v3(0, 0, .12))), 'frame'))
    q = CYL['ael']                                         # a post hangs from the block to carry the foot of the ram that raises the links
    g.add(beam(ASH + AN * .15 + Z * .04, q['a'] - AN * .06, (.045, .07), (.04, .055), x=AN, nu=2, nv=8))
    g.add(trunnion(q['a'], q['a'] - AN * .08, q['r']))
    m.put('GunArm', g, 'a_base')
    # ---- the two links
    g = beam(A1, E1, (.085, .055), (.075, .05), x=np.cross(AU, AN), n=3.0, nu=6, nv=12)
    for p in (A1, E1):
        g.add(eye(frame(p, AN), .085, .25))
    q = CYL['ael']
    g.add(trunnion(q['b'], q['b'] - AN * .18, q['r']))
    m.put('GunArm', g, 'a_upper')
    g = tube([A2, E2], .032, 8, 'chrome', smooth=False)
    for p in (A2, E2):
        g.add(eye(frame(p, AN), .060, .20))
    m.put('GunArm', g, 'a_upper2')
    # ---- elbow block: stays level whatever the links do
    g = prism(link2d((0, 0), .11, tuple((AD @ AH, AD @ Z)), .09, 1.0, 7), .17, .02, fr(AEL - AN * .085, Z, AN), 'frame')
    g.add(cyl(.085, -.16, .16, .015, 14, frame(AEL + v3(0, .0, -.16), X), 'bronze'))
    g.add(box(.14, .14, .20, .025, T(*(AEL + v3(0, 0, -.08))), 'frame'))
    q = CYL['afo']                                         # the boom's ram hangs on the upper pin, run out to one side
    g.add(trunnion(q['a'], q['a'] - AN * .11, q['r']))
    m.put('GunArm', g, 'a_elbow')
    # ---- forearm boom and the yoke that carries the gun
    EH = AEL + v3(0, 0, -.16)
    g = beam(EH, AWR - AFO * .16, (.055, .075), (.05, .065), x=X, n=3.0, nu=5, nv=12)
    g.add(ball(AWR, .088, AFO, 'bronze', 7, 14))
    g.add(lathe([(.05, -.20), (.06, -.10), (.045, -.06)], 10, frame(AWR, AFO), 'steel'))
    q = CYL['afo']
    g.add(trunnion(q['b'], q['b'] + X * .10, q['r']))
    m.put('GunArm', g, 'a_fore')
    m.hose('GunArm', tube([v3(1.30, .10, 5.40), ASH + v3(.02, .16, .10), lerp(A1, E1, .5) + v3(.02, .10, .0), AEL + v3(.04, .12, -.04), lerp(EH, AWR, .5) + v3(.06, .04, .02), AWR + v3(.10, .16, .06)], .022, 7, 'hose', rib=.03),
           [(0, 'chest'), (.18, 'a_base'), (.42, 'a_upper'), (.62, 'a_elbow'), (.80, 'a_fore'), (1, 'a_gun')])
    # ---- the gun
    c = lambda x, y, z: GUNO + v3(x, y, z)
    g = box(.30, .96, .34, .04, T(*c(0, -.02, 0)), 'frame')
    g.add(lathe([(.092, -.06), (.13, -.05), (.14, .0), (.13, .05), (.10, .07)], 16, frame(AWR, Z), 'frame'))
    g.add(box(.16, .20, .14, .02, T(*(AWR + v3(0, -.04, -.13))), 'frame'))
    cover = Arch([c(0, .40, .19), c(0, -.05, .22), c(0, -.48, .19)], X, [.16, .18, .15], [.06, .08, .06], n=2.6, out=Z)
    g.add(shell(cover, .03, .09, .4, bead=.024, mat='cream', label='guncover', feats=slots(.62, .5, 3, .06, .022, .16, 'u')))
    g.add(lathe([(0, -.13), (.24, -.13), (.27, -.10), (.27, .10), (.24, .13), (.10, .13), (.08, .16), (0, .16)], 22, frame(c(.20, .10, -.02), X, Z), 'green'))      # drum, on the outboard side
    g.add(bolt_ring(frame(c(.33, .10, -.02), X, Z), .19, 8, .012))
    g.add(box(.10, .22, .12, .02, T(*c(-.19, -.20, -.06)), 'steel'))                                 # ejection port block
    g.add(lens(frame(c(-.06, -.50, .25), (0, -1, 0)), .04, .14))
    g.add(box(.07, .30, .07, .015, T(*c(-.06, -.36, .245)), 'frame'))
    g.add(lathe([(.11, .0), (.12, .02), (.12, .16), (.095, .18), (.095, .30)], 14, frame(c(0, -.50, 0), (0, -1, 0)), 'steel'))                                 # barrel seat
    m.put('GunArm', g, 'a_gun')
    Fb = frame(c(0, -.70, 0), (0, -1, 0), X)
    g = lathe([(0, -.20), (.07, -.20), (.07, .0), (.085, .02), (.085, .86), (.07, .88), (.06, 1.40), (.075, 1.42, 'bronze'), (.075, 1.47), (.095, 1.49, 'steel'), (.10, 1.70), (.085, 1.72), (.05, 1.72), (.045, 1.60, 'dark'), (0, 1.60)], 14, Fb, 'steel')
    for k in range(6):                                   # cooling slots in the jacket: real holes would be finer than the game needs
        for z in (.12, .30, .48, .66):
            g.add(box(.022, .012, .11, .003, Fb @ R('Z', k * 60) @ T(0, .086, z + .05), 'dark'))
    for z in (1.53, 1.60, 1.67):
        for k in range(2):
            g.add(box(.21, .03, .035, .004, Fb @ R('Z', k * 90) @ T(0, 0, z), 'dark'))
    m.put('GunArm', g, 'a_barrel')
    ram(m, CYL, 'ael', 'GunArm')
    ram(m, CYL, 'afo', 'GunArm')


def clamp_arm(m):
    g = lathe([(.14, -.20), (.22, -.16), (.25, -.04), (.25, .02), (.22, .05), (.20, .02)], 18, frame(CSH, unit(v3(.5, -.5, -.6)), Z), 'frame')
    g.add(beam(v3(1.12, -.30, 4.86), CSH + v3(-.10, .08, .12), (.11, .10), x=Y, nu=2, nv=10))
    m.put('Trunk', g, 'chest')
    cu = lambda a, f=0., o=0.: CSH + CU * a + np.cross(CAX, CU) * f + CAX * o
    cf = lambda a, f=0., o=0.: CEL + CF * a + CN * f + CAX * o
    LU_, LF_ = np.linalg.norm(CEL - CSH), np.linalg.norm(CWR - CEL)
    g = ball(CSH, .20, CU, 'bronze', 8, 18)
    g.add(beam(cu(.20), cu(LU_ - .18), (.10, .12), (.09, .11), x=CAX, nu=5, nv=12))
    g.add(clevis(CEL, CAX, -CU, .17, .22, .05, .36))
    g.add(bearing(frame(CEL, CAX, CU), .14, .34, 'bronze', 'frame', 6))
    q = CYL['cel']
    g.add(trunnion(q['a'], q['a'] + CAX * .22, q['r']))     # the elbow's ram rides pins on the arm's flank
    m.put('ClampArm', g, 'c_upper')
    g = ring(.07, .165, -.10, .10, .015, 18, frame(CEL, CAX, CF), 'steel')
    g.add(beam(cf(.14), cf(LF_ - .10), (.09, .11), (.08, .10), x=CAX, nu=5, nv=12))
    g.add(trunnion(q['b'], q['b'] + CAX * .22, q['r']))
    gd = Arch([cf(.16, .15), cf(.42, .17), cf(.70, .14)], CAX, [.11, .14, .11], [.05, .08, .05], n=2.4, out=CN)
    g.add(shell(gd, .03, .09, .45, bead=.022, mat='ivory', label='cguard', feats=slots(.5, .5, 2, .05, .020, .12, 'u')))
    g.add(lathe([(.10, -.08), (.13, -.05), (.13, .03), (.11, .05)], 16, frame(CWR, CF, CAX), 'bronze'))
    m.put('ClampArm', g, 'c_fore')
    Fh = fr(CWR, CN, CF)                                    # z along the arm, y = the way the upper jaw opens
    g = box(.20, .24, .26, .03, Fh @ T(0, 0, .14), 'frame')
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), .09, (0, .16), .07, 1.0, 6), .035, .008, fr(JAW + CAX * (e * .085 - .0175) - CF * .16 + CN * 0, CF, CAX), 'frame'))
    g.add(cyl(.035, -.13, .13, .008, 10, frame(JAW, CAX), 'steel'))
    g.add(lens(frame(CWR + CF * .12 + CN * .135, CN, CF), .03, .06))
    m.put('ClampArm', g, 'c_hand')
    for nm, e in (('jaw_a', 1), ('jaw_b', -1)):
        o = [(0, -.06), (0, .075), (.16, .17), (.36, .20), (.54, .15), (.66, .04), (.70, -.07), (.64, -.045), (.52, .035), (.36, .075), (.20, .055), (.10, -.03)]
        M_ = fr(JAW - CAX * .045, CF, CAX) @ T(0, 0, 0)
        # outline lives in (along the arm, opening direction)
        A_ = np.eye(4)
        A_[:3, 0], A_[:3, 1], A_[:3, 2], A_[:3, 3] = CF, CN * e, np.cross(CF, CN * e), JAW - np.cross(CF, CN * e) * .045
        g = prism(o, .09, .015, A_, 'steel')
        for x_, y_ in ((.30, .085), (.44, .060), (.56, .010)):
            g.add(box(.05, .05, .07, .012, A_ @ T(x_, y_ - .035, .045) @ R('Z', 45), 'dark'))
        g.add(box(.26, .03, .11, .008, A_ @ T(.33, .215, .045), 'cream' if e > 0 else 'red'))
        m.put('ClampArm', g, nm)
    ram(m, CYL, 'cel', 'ClampArm')
    m.hose('ClampArm', tube([v3(1.16, -.20, 4.70), cu(.24, -.05, .13), cu(.66, -.05, .13), cf(.22, -.04, .13), cf(.60, -.04, .12)], .020, 7, 'hosered', rib=.028),
           [(0, 'chest'), (.25, 'c_upper'), (.6, 'c_upper'), (.8, 'c_fore'), (1, 'c_fore')])


def build(m):
    gun_arm(m)
    clamp_arm(m)
