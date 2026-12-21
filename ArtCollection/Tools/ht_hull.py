"""Breakwater: armoured hull. A wide horseshoe prow over an open mouth of machinery, flank plates, and twin thrust turbines riding on the stern"""
from ht_common import *

PROW = Arch([(0, -4.86, 1.36), (0, -4.60, 1.66), (0, -3.95, 1.96), (0, -2.90, 2.19), (0, -1.95, 2.29), (0, -1.16, 2.33)], X,
            [.80, 1.28, 1.62, 1.54, 1.30, 1.20], [.08, .30, .62, .70, .56, .44], [2.2, 2.4, 2.7, 2.8, 2.8, 2.8], out=Z, soft=.10)
JAW = Arch([(0, -4.62, .92), (0, -4.34, .70), (0, -3.60, .58), (0, -2.70, .58)], X, [.70, 1.05, 1.16, 1.05], [.10, .24, .30, .26], 2.5, out=-Z)
DECK = Arch([(0, -1.10, 2.31), (0, .20, 2.33), (0, 1.72, 2.30)], X, [1.18, 1.16, 1.18], [.34, .34, .34], 3.2, out=Z)
HOOD = Arch([(0, 1.84, 2.52), (0, 2.30, 2.60), (0, 2.95, 2.60), (0, 3.60, 2.48)], X, [1.06, 1.14, 1.12, .98], [.42, .56, .58, .46], 2.8, out=Z)
TAIL = Arch([(0, 4.30, 1.72), (0, 4.42, 1.40), (0, 4.28, 1.02), (0, 3.80, .74)], X, [1.28, 1.36, 1.26, 1.00], [.30, .36, .34, .24], 2.6, out=Y)


def flank_surf(s):
    return Arch([(s * 1.10, .20, 2.27), (s * 1.62, .20, 2.14), (s * 1.96, .20, 1.66), (s * 1.90, .20, 1.06), (s * 1.62, .20, .78)], Y,
                [(.92, 1.00), (1.06, 1.18), (1.12, 1.24), (1.08, 1.20), (.90, 1.02)], [.05, .09, .12, .12, .08], 3.0, out=(s, 0, .2))


def tub(m):
    g = Geo()
    g.add(solid(Loft([(0, -4.25, 1.26), (0, -3.5, 1.30), (0, -1.0, 1.34), (0, 2.6, 1.36), (0, 4.10, 1.46)], [(.74, .24), (1.06, .40), (1.10, .48), (1.10, .48), (.96, .40)], 5.0, x=X), 14, 24, .05, 'frame'))
    # longerons and cross frames bolted along the sides, where the arms and plates hang
    for s in (1, -1):
        g.add(rail([(s * 1.14, -3.9, 1.62), (s * 1.20, -1.2, 1.74), (s * 1.20, 2.0, 1.74), (s * 1.12, 4.0, 1.70)], .07, .16, 'frame', 12))
        g.add(rail([(s * 1.10, -3.7, 1.02), (s * 1.16, -1.2, .98), (s * 1.16, 2.0, .98), (s * 1.06, 3.9, 1.10)], .06, .12, 'steel', 12))
        for k in ('F', 'R'):
            y = HUB[k + 'L'][1]
            # trunnion housing: a heavy casting with two bearing cheeks and the lower suspension lugs
            g.add(solid(Loft([(s * 1.02, y, 1.46), (s * 1.10, y, 1.78), (s * 1.20, y, 2.00)], [(.44, .20), (.42, .19), (.36, .15)], 3.6, x=Y), 4, 18, .04, 'frame'))
            g.add(cyl(.072, -.40, .40, .014, 18, frame((s * 1.26, y, 1.98), Y), 'steel'))
            for e in (-1, 1):
                g.add(ring(.07, .118, -.022, .022, .006, 18, frame((s * 1.26, y + e * .375, 1.98), Y), 'bronze'))
                g.add(bolt(frame((s * 1.205, y + e * .34, 1.62), (s, 0, 0)), .026))
            for e in (-.13, .13):
                g.add(lug((s * 1.30, y + e, 1.20), Y, (-s, 0, .1), .062, .082, .024, .16))
            g.add(box(.10, .46, .20, .02, T(s * 1.14, y, 1.20), 'frame'))
        # what fills the gap behind the flank plate: pumps, accumulators, gear housing, wiring
        g.add(pump(T(s * 1.46, -.72, 1.08), .15, .62, 'frame', 'bronze'))
        g.add(bottle(T(s * 1.44, -.28, 1.10), .115, .62, 'red' if s > 0 else 'cream'))
        g.add(bottle(T(s * 1.44, -.00, 1.10), .115, .62, 'cream'))
        g.add(gearcase(frame((s * 1.30, .52, 1.36), (s, 0, 0), Y), (0, 0), .26, (.40 * s, .10), .18, .16))
        g.add(junction(frame((s * 1.30, 1.22, 1.50), (s, 0, 0), Y), .34, .40, .14, 'frame', 'green'))
        g.add(servo(frame((s * 1.32, .98, 1.12), Y), .10, .42, 'steel', 'bronze'))
        for i, (z, r, mt) in enumerate(((1.90, .036, 'bronze'), (1.98, .026, 'hosered'), (.94, .040, 'hose'))):
            g.add(tube([(s * 1.22, -1.15, z), (s * (1.38 + .03 * i), -.6, z + .02), (s * (1.36 + .03 * i), .5, z - .02), (s * 1.22, 1.6, z)], r, 10, mt, n=16, collars=[0, 1]))
        for y in (-1.28, 1.78):
            g.add(finbox(frame((s * 1.17, y, 1.38), (s, 0, 0), Y), .46, .50, .12, 8, 'steel', 'dark'))
    # turret ring pedestal
    g.add(lathe([(.90, 1.70), (1.06, 1.72), (1.06, 2.20), (1.16, 2.26), (1.16, 2.34), (1.10, 2.36), (.90, 2.36), (.90, 1.70)], 48, T(T0[0], T0[1], 0), 'frame'))
    m.put('Hull', g, 'hull')


def prow(m):
    f = [feat('hole', .50, .225, .78, .50, .17, lip=.065), feat('hole', .50, .775, .78, .50, .17, lip=.065),
         feat('hatch', .72, .50, .62, .70, .17, w=.042, d=.034), feat('plate', .455, .50, .20, .62, .05, h=.028),
         feat('hole', .205, .315, .17, .26, .07, lip=.035), feat('hole', .205, .685, .17, .26, .07, lip=.035),
         feat('groove', .80, .25, .40, .34, .08), feat('hatch', .80, .75, .40, .34, .08), feat('hatch', .30, .50, .20, .42, .06)]
    f += slots(.915, .27, 3, .10, .046, .30, 'u') + slots(.915, .73, 3, .10, .046, .30, 'u')
    g = shell(PROW, .075, .16, .16, su=[(.118, .036, .03), (.612, .036, .03)], sv=[(.385, .030, .026), (.615, .030, .026)], feats=f, bead=.066, mat='ivory', label='prow')
    g.add(bolts_on(PROW, [(.14, v) for v in (.14, .24, .44, .56, .76, .86)] + [(.955, v) for v in (.12, .42, .58, .88)], .024))
    for u in (.60, .67, .74, .81):
        g.add(rung(PROW.frame(u, .335, 0), .24, .075, .015))
    # driver's hatch: grab bar, hinge and three periscopes
    F = PROW.frame(.72, .50, .012)
    g.add(rung(F @ T(.12, 0, 0), .30, .06, .014))
    for e in (-.16, .16):
        g.add(cyl(.028, -.07, .07, .008, 12, F @ T(-.31, e, .016) @ R('X', 90), 'bronze'))
    for v, d in ((.452, 24), (.50, 0), (.548, -24)):
        P = PROW.frame(.585, v, -.01)
        g.add(box(.13, .15, .115, .02, P @ R('Z', -d) @ T(0, 0, .050), 'frame', taper=(.75, .9)))
        g.add(box(.012, .115, .050, .004, P @ R('Z', -d) @ T(-.062, 0, .070), 'lens'))
    # headlamps set back in their windows
    for v in (.315, .685):
        F = PROW.frame(.205, v, -.135)
        g.add(box(.26, .36, .10, .02, F @ T(0, 0, -.05), 'frame'))
        for e in (-.068, .068):
            g.add(lens(F @ T(0, e, .085), .050, .09, 'lens', 'steel'))
    # tow hooks and lifting eyes
    for v in (.10, .90):
        F = PROW.frame(.075, v, 0)
        g.add(box(.11, .13, .04, .01, F @ T(0, 0, .014), 'frame'))
        g.add(tube(xf(F, [(.03, -.04, .02), (.03, -.04, .10), (-.03, 0, .15), (.03, .04, .10), (.03, .04, .02)]), .019, 8, 'red', n=12))
    m.put('Hull', g, 'hull')

    # ---- under the side windows: power units
    g = Geo()
    for s in (1, -1):
        F = T(s * .99, -3.32, 1.60)
        g.add(lathe([(0, -.52), (.20, -.52), (.25, -.48), (.25, -.34), (.20, -.32)] + [(.20 + (.035 if i % 2 else 0), -.30 + .05 * i) for i in range(11)] + [(.26, .24, 'bronze'), (.26, .36), (.18, .42), (0, .42)],
                     24, F @ R('X', 90), 'green' if s > 0 else 'blue'))
        g.add(bolt_ring(F @ R('X', 90) @ T(0, 0, .36), .215, 8, .016))
        for e, mt in ((-.10, 'hosered'), (.02, 'bronze'), (.13, 'hose')):
            g.add(tube([(s * (.98 + e * .8), -3.84, 1.40), (s * (1.0 + e), -3.78, 1.62), (s * (1.02 + e), -3.34, 1.88), (s * (1.0 + e), -2.92, 1.88), (s * (.9 + e), -2.66, 1.60)], .032, 8, mt, n=18, collars=[0, 1]))
        g.add(bottle(T(s * 1.28, -3.62, 1.20), .095, .46, 'bronze'))
        g.add(bottle(T(s * 1.28, -3.36, 1.20), .095, .46, 'red'))
        g.add(box(.34, .30, .34, .03, T(s * .80, -2.72, 1.62), 'green'))
        g.add(inner_frame(Sub(PROW, (.30, .72), (.03, .33) if s < 0 else (.67, .97)), (.06, .94), (.10,), -.14, .035, .024, 'frame', bolts=False))
    # ---- the mouth: radiator fins behind two ball-mounted snout guns
    for i in range(15):
        x = (i - 7) * .098
        g.add(prism([(-4.50 + .16 * abs(x), .90), (-4.10, .80), (-4.10, 1.60), (-4.48 + .16 * abs(x), 1.50)], .020, .004, np.array([[0, 0, 1, x], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]), 'steel', mid=True))
    for z in (1.00, 1.38):
        g.add(tube([(-1.02, -4.22, z), (-.6, -4.43, z), (0, -4.52, z), (.6, -4.43, z), (1.02, -4.22, z)], .026, 10, 'bronze', n=14))
    g.add(box(2.0, .30, .70, .04, T(0, -4.0, 1.20), 'dark'))
    for s in (1, -1):
        F = frame((s * .56, -4.56, 1.19), (s * .04, -1, -.02), X)
        g.add(box(.42, .42, .26, .05, F @ T(0, 0, -.12), 'frame'))
        g.add(lathe([(.10, .0), (.185, .0), (.195, .03), (.180, .07), (.145, .085)], 22, F, 'bronze'))
        g.add(bolt_ring(F @ T(0, 0, .012), .165, 8, .012))
    m.put('Hull', g, 'hull')
    for s, S in ((1, 'L'), (-1, 'R')):
        F = frame((s * .56, -4.58, 1.19), (s * .04, -1, -.02), X)
        g = lathe([(0, -.14), (.10, -.11), (.142, 0), (.10, .105), (.075, .13, 'steel'), (.060, .15), (.060, .42), (.072, .44), (.072, .56), (.050, .57), (.050, .70), (.036, .70), (.032, .60, 'dark'), (0, .60)], 20, F, 'frame')
        for q in range(6):
            g.add(box(.012, .020, .18, .003, F @ R('Z', 60 * q) @ T(.060, 0, .30), 'dark'))
        m.put('Hull', g, 'snout_' + S)
    # ---- jaw
    g = shell(JAW, .06, .16, .22, su=[(.30, .032, .028)], feats=[feat('hatch', .62, .30, .40, .40, .09), feat('hatch', .62, .70, .40, .40, .09)] + slots(.17, .50, 7, .12, .16, .05, 'v'), bead=.054,
              mat='cream', label='jaw')
    g.add(bolts_on(JAW, [(.40, v) for v in (.12, .5, .88)] + [(.94, v) for v in (.2, .5, .8)], .022))
    for s in (1, -1):
        g.add(prism(link2d((0, 0), .07, (0, .42), .05, .8, 6), .05, .01, fr((s * 1.02, -4.16, .92), (0, .12, 1), X), 'frame'))
        g.add(cyl(.032, -.08, .08, .008, 12, frame((s * 1.04, -4.16, .92), X), 'steel'))
    m.put('Hull', g, 'hull')


def deck(m):
    g = shell(DECK, .05, .17, .05, su=[(.5, .03, .025)], feats=[feat('hatch', .14, .12, .36, .22, .06), feat('hatch', .14, .88, .36, .22, .06), feat('hatch', .85, .12, .44, .22, .06), feat('groove', .85, .88, .44, .22, .06)],
              bead=.044, mat='cream', label='deck')
    for s in (1, -1):
        A = flank_surf(s)
        f = [feat('hole', .50, .30, .46, .70, .14, lip=.055), feat('hatch', .50, .70, .46, .56, .11), feat('groove', .215, .50, .26, .62, .08), feat('plate', .80, .70, .20, .52, .05, h=.024)]
        f += slots(.80, .28, 7, .085, .20, .042, 'v')
        h = shell(A, .06, .16, .16, su=[(.335, .034, .028), (.675, .032, .026)], feats=f, bead=.052, mat='ivory' if s > 0 else 'green', label='flank_' + sd(s))
        h.add(bolts_on(A, [(u, v) for u in (.06, .94) for v in (.16, .39, .61, .84)] + [(.50, .06), (.50, .94), (.40, .50), (.60, .50)], .023))
        for u in (.26, .42, .58, .74):
            h.add(rung(A.frame(u, .505, 0), .26, .08, .016)) if u not in (.42,) else None
        for y in (-.62, 1.02):                                   # brackets to the longerons
            h.add(beam((s * 1.16, y, 1.74), (s * 1.80, y, 1.78), (.05, .04), x=Z, nu=3, nv=8, cap=.01))
            h.add(beam((s * 1.14, y, 1.00), (s * 1.78, y, 1.02), (.045, .036), x=Z, nu=3, nv=8, cap=.01))
        # a hook-on applique plate, only on the right: a field repair
        if s < 0:
            B = Offset(Sub(A, (.36, .655), (.50, .93)), .085)
            h.add(shell(B, .04, .16, .30, feats=[feat('groove', .5, .5, .34, .60, .09)], bead=.036, mat='cream', label='applique'))
            h.add(bolts_on(B, [(.14, .10), (.86, .10), (.14, .90), (.86, .90)], .026))
            for u, v in ((.2, .15), (.8, .15), (.2, .85), (.8, .85)):
                h.add(cyl(.030, -.09, -.03, .005, 10, B.frame(u, v), 'steel'))
        g.add(h)
    # stowage: rolled tarpaulins and a tool tube on the left deck edge, spare track of cable on the right
    for i, (z, r, mt) in enumerate(((2.35, .105, 'green'), (2.34, .085, 'cream'))):
        pass
    m.put('Hull', g, 'hull')


def stern(m):
    f = slots(.36, .27, 5, .13, .060, .40, 'u') + slots(.36, .73, 5, .13, .060, .40, 'u') + [feat('hatch', .44, .50, .84, .30, .08), feat('hatch', .82, .30, .30, .34, .08), feat('groove', .82, .70, .30, .34, .08)]
    g = shell(HOOD, .06, .17, .20, su=[(.66, .034, .028)], feats=f, bead=.054, mat='ivory', label='hood')
    g.add(bolts_on(HOOD, [(.05, v) for v in (.2, .4, .6, .8)] + [(.95, v) for v in (.2, .4, .6, .8)], .022))
    for v in (.06, .94):
        for u in (.2, .8):
            b = HOOD.at(u, v, -.04)
            g.add(beam((b[0] * .96, b[1], 1.72), b, (.045, .035), x=Y, nu=3, nv=8, cap=.01))
    f = [feat('hatch', .34, .50, .30, .74, .09), feat('hole', .36, .20, .26, .42, .10, lip=.045), feat('hole', .36, .80, .26, .42, .10, lip=.045)] + slots(.74, .5, 9, .13, .20, .05, 'v')
    h = shell(TAIL, .065, .16, .20, su=[(.58, .034, .028)], feats=f, bead=.056, mat='cream', label='tail')
    h.add(bolts_on(TAIL, [(.08, v) for v in (.12, .35, .65, .88)] + [(.92, v) for v in (.2, .5, .8)], .022))
    for v in (.20, .80):
        F = TAIL.frame(.36, v, -.13)
        h.add(box(.34, .50, .08, .02, F @ T(0, 0, -.05), 'frame'))
        h.add(finbox(F @ T(0, 0, -.02) @ R('Z', 90), .40, .24, .07, 6))
    for s in (1, -1):
        F = TAIL.frame(.80, .5 + s * .33, 0)
        h.add(box(.16, .12, .05, .012, F @ T(0, 0, .02), 'frame'))
        h.add(tube(xf(F, [(-.05, 0, .03), (-.05, 0, .13), (.0, 0, .18), (.05, 0, .13), (.05, 0, .03)]), .022, 8, 'steel', n=12))
    g.add(h)
    # ---- twin thrust turbines
    for s in (1, -1):
        F = frame((s * .60, 1.92, 1.97), Y, X)
        
        P = [(0, .10, 'dark'), (.24, .10), (.30, .02, 'bronze'), (.36, .0), (.40, .05), (.41, .30, 'frame'), (.44, .33), (.44, .44), (.39, .47)]
        for i in range(10):
            z = .50 + .088 * i
            P += [(.36, z), (.40, z + .016), (.40, z + .052), (.36, z + .066)]
        P += [(.36, 1.40, 'bronze'), (.42, 1.43), (.42, 1.56), (.37, 1.60), (.34, 1.72, 'steel'), (.34, 2.02), (.39, 2.06, 'frame'), (.39, 2.20), (.33, 2.24, 'bronze'), (.35, 2.60), (.40, 2.63), (.41, 2.74), (.37, 2.76),
              (.31, 2.70, 'dark'), (.28, 2.35), (0, 2.30)]
        g.add(lathe(P, 36, F, 'dark'))
        for z, r, n in ((.385, .40, 14), (1.495, .385, 12), (2.13, .355, 12)):
            for k in range(n):
                q = F @ R('Z', 360 / n * k) @ T(r + .035, 0, z) @ R('Y', 90)
                g.add(bolt(q, .013, washer=False))
        # plumbing that runs along the casing
        for a, r, z0, z1, mt in ((35, .026, .40, 2.12, 'bronze'), (62, .020, .60, 1.5, 'hosered'), (150, .030, .42, 2.16, 'steel'), (-40, .024, .9, 2.1, 'bronze'), (205, .024, .45, 1.5, 'hose')):
            c, si = cos(radians(a)), sin(radians(a))
            g.add(tube(xf(F, [(.40 * c, .40 * si, z0), (.455 * c, .455 * si, z0 + .10), (.455 * c, .455 * si, (z0 + z1) / 2), (.455 * c, .455 * si, z1 - .10), (.38 * c, .38 * si, z1)]), r, 8, mt, n=14, collars=[0, 1]))
            for q in (.3, .7):
                z = z0 + (z1 - z0) * q
                g.add(box(.07, .085, .035, .008, F @ R('Z', a) @ T(.425, 0, z), 'steel'))
        g.add(servo(F @ R('Z', 100) @ T(.44, 0, 1.0), .060, .34, 'steel', 'bronze'))
        g.add(box(.16, .22, .30, .02, F @ R('Z', 80 if s > 0 else 120) @ T(.45, 0, 1.78), 'green'))
        for y in (2.25, 3.25, 4.0):                              # saddles
            g.add(box(.64, .10, .34, .03, T(s * .60, y, 1.68), 'frame'))
        # nozzle petals
        for k in range(12):
            q = F @ R('Z', 30 * k)
            g.add(prism([(-.085, 0), (.085, 0), (.066, .26), (-.066, .26)], .018, .004, q @ T(.415, 0, 2.66) @ fr((0, 0, 0), (-.16, 0, 1), (1, 0, .16)), 'steel'))
            g.add(box(.05, .035, .09, .006, q @ T(.432, 0, 2.60), 'frame'))
        g.add(lathe([(.20, 2.58), (.27, 2.60), (.285, 2.56), (.27, 2.52), (.20, 2.53), (.19, 2.555), (.20, 2.58)], 24, F, 'amber'))
        g.add(cyl(.07, 2.30, 2.66, .03, 14, F, 'frame'))
        for k in range(3):
            g.add(box(.30, .022, .12, .005, F @ R('Z', 60 * k) @ T(0, 0, 2.50), 'frame'))
        # rudder post
        p = FIN[s]
        g.add(solid(Loft([(p[0] - s * .18, p[1] - .16, 1.60), (p[0], p[1], 1.86)], [(.16, .14), (.12, .12)], 3.2, x=X), 3, 14, .02, 'frame'))
        g.add(bearing(T(p[0], p[1], 1.90), .115, .12, 'bronze', 'frame', 6, False))
    # exhaust stacks between the engines, and the lantern bracket
    for e in (-.085, .085):
        g.add(tube([(e, 3.2, 2.1), (e * 1.1, 3.72, 2.16), (e * 1.3, 4.02, 2.42), (e * 1.6, 4.08, 2.80)], .062, 14, 'bronze', n=14, collars=[0]))
        g.add(lathe([(.062, 0), (.082, .01), (.082, .10), (.058, .11), (.050, .04, 'dark'), (0, .02)], 16, frame((e * 1.6, 4.08, 2.80), (e, .02, 1)), 'frame'))
    m.put('Hull', g, 'hull')
    for s, S in ((1, 'L'), (-1, 'R')):
        p = FIN[s]
        A = Arch([(p[0], p[1], 2.04), (p[0] + s * .04, p[1] + .14, 2.50), (p[0] + s * .10, p[1] + .36, 2.98), (p[0] + s * .15, p[1] + .52, 3.26)], Y, [(.30, .52), (.27, .50), (.20, .42), (.13, .26)], [.015, .02, .02, .015], 2.4, out=(s, 0, 0))
        g = shell(A, .055, .13, .22, su=[(.24, .028, .020), (.80, .028, .020)], feats=[feat('hatch', .50, .60, .30, .30, .07)] + slots(.50, .22, 3, .105, .045, .14, 'u'), bead=.040, mat='ivory' if s > 0 else 'red', label='fin_' + S)
        g.add(cyl(.050, 1.94, 2.14, .012, 16, T(p[0], p[1], 0), 'steel'))
        g.add(prism(link2d((0, 0), .085, (0, -.26), .04, .8, 6), .035, .006, T(p[0] - s * .02, p[1], 2.00), 'frame'))
        for u in (.10, .36):
            g.add(box(.16, .09, .10, .015, A.frame(u, .37, -.028), 'frame'))
        m.put('Hull', g, 'fin_' + S)


def keel(m):
    """lift coils along the belly"""
    g = Geo()
    for y, r in ((-2.25, .62), (.20, .74), (2.65, .62)):
        F = T(0, y, .94) @ R('X', 180)
        g.add(lathe([(0, 0), (r, 0), (r + .05, .04), (r + .05, .14), (r - .02, .20, 'bronze'), (r - .06, .30), (r - .16, .32), (r - .18, .24, 'dark'), (r - .30, .22), (r - .31, .28, 'amber'), (r - .40, .30), (r - .42, .22, 'dark'), (.14, .22), (.12, .32, 'frame'), (0, .34)], 40, F, 'frame'))
        for k in range(12):
            g.add(box(.17, .07, .10, .012, F @ R('Z', 30 * k) @ T(r - .10, 0, .29), 'frame'))
    for s in (1, -1):
        g.add(rail([(s * .86, -3.2, .86), (s * .92, 0, .84), (s * .86, 3.4, .88)], .12, .10, 'steel', 8))
    m.put('Hull', g, 'hull')


def build(m):
    for f in (tub, prow, deck, stern, keel):
        f(m)
