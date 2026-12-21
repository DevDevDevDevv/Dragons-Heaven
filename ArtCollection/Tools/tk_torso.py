"""Tollkeeper torso: cowl, rib frame, breast shells, thoracic spine, cognition core."""
from tk_common import *

# ---- the cowl: one big hood surface everything else hangs from
COWL = Arch([(0, .98, 5.66), (0, 1.60, 6.36), (0, 1.76, 7.32), (0, 1.26, 8.28), (0, .22, 8.86), (0, -.86, 8.78), (0, -1.60, 8.36), (0, -2.02, 7.90)], (1, 0, 0),
            [(.42, .56), (.96, 1.20), (1.28, 1.56), (1.34, 1.74), (1.26, 1.70), (1.12, 1.48), (.96, 1.16), (.50, .58)],
            [(.18, .24), (.52, .72), (.84, 1.10), (.98, 1.26), (1.06, 1.30), (1.22, 1.38), (1.22, 1.34), (.60, .66)],
            n=[2.1, 2.2, 2.3, 2.3, 2.25, 2.2, 2.15, 2.0], out=(0, 1, 0), amax=[96, 92, 76, 63, 64, 84, 97, 88],
            bumps=[(.62, .80, .12, .10, .05), (.44, .5, .2, .07, .05), (.80, .5, .16, .06, .07)])


def cowl(m):
    f = [feat('hole', .232, .5, 1.50, .92, .40, lip=.085),
         feat('hatch', .560, .690, .46, .40, .10), feat('hatch', .425, .855, .22, .30, .06),
         feat('groove', .845, .335, .24, .34, .08), feat('hatch', .845, .675, .20, .26, .07),
         feat('plate', .425, .405, .11, .22, .02, h=.012, c=.005, w=.01, mat='bronze'),
         feat('plate', .345, .155, .52, .34, .05, h=.03, mat='green'),
         feat('hatch', .120, .22, .20, .20, .06)] + slots(.575, .250, 5, .125, .055, .46, 'u')
    g = shell(COWL, .075, .19, .42, su=[(.475, .036, .03), (.705, .036, .03)], sv=[(.325, .032, .028), (.785, .032, .028)], bead=.062, feats=f, mat='ivory', label='cowl')
    # rivets round the repair patch
    for a, b in around(COWL, .345, .155, .46, .28, 3, 2):
        g.add(rivet(COWL.frame(a, b, .028), .016))
    # crew access: climbing rungs up the right flank to the filler cap behind the crest
    for u in (.165, .222, .279, .336, .393, .515):
        g.add(rung(COWL.frame(u, .286, .0)))
    g.add(filler(COWL.frame(.640, .375, .0)))
    m.put('Torso', g, 'chest')

    # mantle: second armour layer standing off the left side on four brackets
    man = Sub(COWL, (.455, .835), ([.585, .575, .60], [.905, .93, .95]))
    mo = Offset(man, .13)
    g = shell(mo, .05, .17, .60, su=[(.52, .03, .025)], bead=.05, mat='ivory', label='mantle',
              feats=[feat('hatch', .27, .42, .44, .34, .09), feat('groove', .76, .62, .30, .42, .10)] + slots(.27, .80, 3, .10, .045, .20, 'u'))
    for a, b in ((.10, .20), (.10, .80), (.90, .22), (.90, .78)):
        F = mo.frame(a, b, .0)
        g.add(lathe([(.085, -.02), (.085, .012), (.07, .028), (.05, .028), (.045, .012), (0, .012)], 16, F, 'steel'))
        g.add(bolt(F @ T(0, 0, .010), .034, mat='steel', washer=False))
        g.add(cyl(.055, -.16, -.03, .01, 12, F, 'frame'))
    m.put('Torso', g, 'chest')

    # red brow plate framing the face
    br = Offset(Sub(COWL, ([.865, .815, .865], .978), (.16, .84)), .055)
    g = shell(br, .04, .15, .45, bead=.034, mat='red', label='brow', feats=[feat('groove', .5, .27, .12, .50, .05), feat('groove', .5, .73, .12, .50, .05)])
    for b in (.10, .36, .64, .90):
        g.add(rivet(br.frame(.22, b, 0), .02))
        g.add(rivet(br.frame(.80, b, 0), .02))
    m.put('Torso', g, 'chest')

    # dorsal crest: casting along the keel with lifting lugs
    ln = COWL.line([(.485, .5), (.60, .5), (.74, .5), (.86, .5), (.962, .5)], 9, .055)
    c = Loft(ln, [(.05, .03), (.085, .085), (.095, .12), (.095, .125), (.09, .12), (.08, .11), (.07, .095), (.055, .075), (.03, .045)], 2.8, x=(1, 0, 0))
    g = solid(c, 18, 12, .02, 'cream')
    for u in (.52, .78):
        F = COWL.frame(u, .5, .14)
        g.add(box(.30, .16, .05, .012, F, 'frame'))
        g.add(tube(xf(F, [(-.09, 0, 0), (-.085, 0, .10), (0, 0, .15), (.085, 0, .10), (.09, 0, 0)]), .022, 8, 'steel', n=12))
        for a in (-.12, .12):
            g.add(bolt(F @ T(a, .05, .025), .018, washer=False))
            g.add(bolt(F @ T(a, -.05, .025), .018, washer=False))
    m.put('Torso', g, 'chest')

    # hinges & latch on the big hatch
    g = Geo()
    F = COWL.frame(.560, .690, .016)
    for a in (-.14, .14):
        g.add(cyl(.022, -.06, .06, .006, 10, F @ T(a, .205, .012) @ R('Y', 90), 'steel'))
        g.add(box(.09, .08, .016, .005, F @ T(a, .165, .008), 'steel'))
    g.add(box(.05, .12, .03, .01, F @ T(0, -.165, .012), 'frame'))
    m.put('Torso', g, 'chest')


def frame_and_core(m):
    g = Geo()
    # light-tight inner tub so windows look into depth, not through the machine
    g.add(solid(Loft([(0, .34, 5.86), (0, .36, 6.3), (0, .26, 7.0), (0, .22, 7.62), (0, .2, 8.0)], [(.30, .24), (.56, .46), (.80, .56), (.82, .58), (.5, .42)], 2.8), 8, 18, .05, 'dark'))
    # shoulder girder, the main transverse casting
    g.add(solid(Loft([(-1.62, .14, 7.20), (-1.1, .15, 7.24), (-.5, .16, 7.36), (.5, .16, 7.36), (1.1, .15, 7.24), (1.62, .14, 7.20)],
                     [(.25, .25), (.21, .23), (.30, .32), (.30, .32), (.21, .23), (.25, .25)], 3.2, x=(0, 0, 1)), 14, 16, .04, 'frame'))
    for s in (-1, 1):
        g.add(ring(.19, .33, -.06, .06, .015, 26, frame((s * 1.60, .14, 7.20), (1, 0, 0)), 'bronze'))
        g.add(bolt_ring(frame((s * 1.66, .14, 7.20), (s, 0, 0)), .265, 10, .022))
        # web plates and lightening holes on the girder
        for x in (.72, .98, 1.24):
            g.add(lathe([(.095, 0), (.095, .012), (.075, .016), (.07, -.02, 'dark'), (0, -.02)], 16, frame((s * x, -.072 - (.03 if x < .8 else 0), 7.27 if x < .8 else 7.235), (0, -1, 0)), 'frame'))
    # ribs: flat bars from the thoracic column round to the sternum yoke
    for i, (z, wx, yf) in enumerate([(6.02, .60, -.46), (6.34, .80, -.66), (6.66, .93, -.80), (6.96, .98, -.86)]):
        for s in (-1, 1):
            p = [(s * .16, .98, z + .14), (s * wx * .62, .92, z + .12), (s * wx, .50, z + .06), (s * (wx + .02), .02, z), (s * wx * .84, -.42 + (yf + .86) * .5, z - .05), (s * .22, yf, z - .12)]
            g.add(rail(p, .055, .12, 'frame', 14))
            for k in (.30, .52, .74):
                c = Crv(p)
                q, tn = c(np.array([k]))[0], unit(c.d(np.array([k]))[0])
                n = unit(np.cross(tn, (0, 0, 1))) * (1 if s < 0 else -1)
                n = n if n[0] * s > 0 or abs(n[0]) < .2 else -n
                g.add(bolt(frame(q + n * .026, n), .022, washer=True))
    # sternum yoke: Y-shaped forging that takes shoulder load down into the waist cylinders
    for s in (-1, 1):
        g.add(solid(Loft([(s * 1.02, -.10, 7.36), (s * .62, -.48, 7.22), (s * .26, -.80, 6.96), (s * .05, -.92, 6.62)], [(.09, .12), (.10, .12), (.10, .12), (.09, .11)], 3.4, x=(0, 0, 1)), 9, 12, .03, 'frame'))
    st = Loft([(0, -.93, 6.80), (0, -.94, 6.50), (0, -.80, 6.10), (0, -.56, 5.76)], [(.15, .09), (.20, .13), (.17, .12), (.22, .13)], 3.0, x=(1, 0, 0))
    g.add(solid(st, 9, 16, .03, 'steel'))
    g.add(bearing(frame((0, -.56, 5.74), (1, 0, 0)), .13, .62, 'bronze', 'frame', 6))
    for z, y in ((6.66, -1.06), (6.40, -1.055), (6.14, -.95)):
        g.add(bolt(frame((.085, y, z), (0, -1, .15)), .026))
        g.add(bolt(frame((-.085, y, z), (0, -1, .15)), .026))
    m.put('TorsoFrame', g, 'chest')

    # thoracic column seen through the dorsal window
    g = Geo()
    zs = [6.36, 6.66, 6.96, 7.26, 7.56, 7.86]
    ys = [.86, 1.02, 1.12, 1.14, 1.06, .90]
    for z, y in zip(zs, ys):
        F = frame((0, y, z), (0, .0, 1), (1, 0, 0))
        g.add(lathe([(0, -.11), (.17, -.11), (.20, -.085), (.17, -.05), (.155, 0), (.17, .05), (.20, .085), (.17, .11), (0, .11)], 20, F, 'steel'))
        g.add(cyl(.185, .11, .19, .02, 20, F, 'bronze'))
        for s in (-1, 1):
            g.add(prism([(0, -.05), (.20, -.085), (.27, -.03), (.27, .05), (.20, .07), (0, .06)], .07, .012, F @ T(s * .12, 0, 0) @ (R('X', 90) if s > 0 else R('Y', 180) @ R('X', 90)), 'frame', mid=True))
            g.add(ring(.028, .055, -.05, .05, .006, 10, F @ T(s * .345, 0, .01), 'bronze'))
        g.add(prism([(-.05, 0), (.05, 0), (.035, .20), (-.035, .22)], .09, .012, F @ T(0, .13, -.045), 'frame'))
    m.put('TorsoFrame', g, 'chest')

    # cognition core: ribbed bronze vessel on shock mounts, behind and left of the column
    F = frame((.02, .42, 7.00), (0, .12, 1))
    P = [(0, -.46), (.12, -.46), (.16, -.42)]
    for i in range(11):
        a = -pi / 2 + .42 + (pi - .84) * i / 10
        P += [(.43 * cos(a) + (.028 if i % 2 else 0), .43 * sin(a) - .016), (.43 * cos(a) + (.028 if i % 2 else 0), .43 * sin(a) + .016)]
    P += [(.16, .42), (.12, .46), (0, .46)]
    # sits proud of the tub so it glints through the window
    g = lathe(P, 26, frame((.0, .70, 6.98), (0, .12, 1)), 'bronze')
    m.put('TorsoFrame', g, 'chest')


def bulkheads(m):
    """two formers either side of the dorsal window: they stiffen the cowl and close the well behind the glassless opening"""
    g = Geo()
    for s in (-1, 1):
        X0 = s * .60
        pts = []
        for u in np.linspace(.07, .405, 9):
            lo, hi = .5, (.98 if s > 0 else .02)
            for _ in range(24):
                mid = (lo + hi) / 2
                if (COWL.at(u, mid)[0] - X0) * s < 0:
                    lo = mid
                else:
                    hi = mid
            p = COWL.at(u, lo, -.10)
            pts.append((p[1], p[2]))
        inner = [(.62, 7.86), (.60, 7.2), (.62, 6.5), (.66, 6.02)]
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (0, 1, 0), (0, 0, 1), (1, 0, 0), (X0, 0, 0)
        g.add(prism(pts + inner, .05, .012, M, 'frame', mid=True))
        for y, z, r in ((1.14, 6.52, .16), (1.22, 7.06, .19), (1.06, 7.62, .15)):
            for q in (-1, 1):
                F = frame((X0 + q * .025, y, z), (q, 0, 0), (0, 0, 1))
                g.add(lathe([(r * 1.14, -.004), (r * 1.14, .014), (r * 1.0, .020), (r * .94, -.004, 'dark'), (0, -.004)], 22, F, 'frame'))
        for (y, z) in pts[1:-1:2]:
            g.add(bolt(frame((X0 - s * .025, y - .07, z), (-s, 0, 0)), .018))
    m.put('TorsoFrame', g, 'chest')


def window_fit(m):
    """plumbing behind the dorsal window: bottles on one side, pump and hoses on the other"""
    g = Geo()
    up = (0, .10, 1)
    g.add(bottle(frame((.36, 1.02, 6.20), up), .105, .66, 'blue'))
    g.add(bottle(frame((.37, 1.16, 6.98), up), .10, .56, 'cream'))
    g.add(pump(frame((-.36, 1.02, 6.28), up, (1, 0, 0)), .105, .50))
    g.add(junction(frame((-.38, 1.20, 7.22), (0, 1, .05), (1, 0, 0)), .24, .30, .10, 'frame', 'red'))
    g.add(valve(frame((-.36, 1.27, 6.92), (0, 1, 0)), .07))
    for p, r, mt in [([(.36, 1.02, 6.88), (.33, 1.24, 7.0), (.17, 1.34, 6.86), (.02, 1.36, 6.55), (-.16, 1.30, 6.25), (-.33, 1.20, 6.12)], .034, 'hose'),
                     ([(-.36, 1.22, 6.62), (-.42, 1.30, 6.75), (-.44, 1.30, 7.02)], .030, 'hosered'),
                     ([(-.31, 1.24, 7.06), (-.2, 1.36, 6.9), (-.17, 1.34, 6.6), (-.2, 1.22, 6.3)], .026, 'hose'),
                     ([(.37, 1.16, 7.62), (.30, 1.28, 7.74), (.12, 1.30, 7.70), (-.1, 1.26, 7.68), (-.3, 1.24, 7.58), (-.38, 1.24, 7.40)], .034, 'hose'),
                     ([(.47, .95, 6.2), (.52, 1.1, 6.6), (.50, 1.2, 7.1), (.48, 1.12, 7.6)], .028, 'hosered'),
                     ([(-.52, .95, 6.1), (-.54, 1.14, 6.6), (-.53, 1.2, 7.1), (-.46, 1.06, 7.7)], .03, 'hose')]:
        g.add(tube(p, r, 9, mt, rib=r * 1.15, collars=[0, 1]))
    m.put('TorsoFrame', g, 'chest')


BREAST_L = Arch([(.66, -.62, 7.72), (.90, -1.06, 7.24), (.90, -1.10, 6.60), (.66, -.84, 6.00), (.40, -.46, 5.62)], (.87, .50, 0),
                [(.30, .36), (.52, .66), (.56, .74), (.42, .54), (.16, .20)], [(.18, .20), (.36, .50), (.40, .54), (.28, .36), (.08, .10)], n=2.3, out=(.4, -1, 0),
                bumps=[(.45, .62, .2, .2, .05)])
BREAST_R = Arch([(-.66, -.60, 7.66), (-.88, -1.00, 7.22), (-.86, -1.04, 6.74), (-.70, -.92, 6.36)], (-.87, .50, 0),
                [(.28, .32), (.48, .58), (.46, .56), (.28, .32)], [(.16, .18), (.32, .42), (.32, .40), (.14, .16)], n=2.3, out=(-.4, -1, 0))


def breast(m):
    g = shell(BREAST_L, .055, .15, .62, bead=.046, mat='blue', label='brL', su=[(.30, .028, .024)],
              feats=[feat('hole', .585, .56, .62, .52, .20, lip=.055), feat('hatch', .165, .56, .14, .26, .05)])
    m.put('Torso', g, 'chest')
    g = shell(BREAST_R, .055, .15, .62, bead=.046, mat='blue', label='brR',
              feats=[feat('hatch', .36, .45, .28, .26, .07)] + slots(.70, .5, 3, .10, .045, .30, 'u'))
    m.put('Torso', g, 'chest')
    # left window: two accumulators, a filter and their manifold
    g = Geo()
    F = BREAST_L.frame(.585, .56, -.30)           # Z out, X down the shell
    g.add(box(.70, .58, .06, .02, F @ T(0, 0, 0), 'dark'))
    for y in (-.13, .03):
        g.add(bottle(F @ T(.25, y, .12) @ R('Y', -90), .066, .42, 'cream' if y < 0 else 'red'))
    g.add(finbox(F @ T(-.02, .19, .03) @ R('Z', 90), .13, .42, .12, 7))
    g.add(tube(xf(F, [(-.21, -.13, .12), (-.27, -.10, .17), (-.27, .02, .17), (-.21, .03, .12)]), .022, 8, 'hose', rib=.026))
    g.add(tube(xf(F, [(.26, -.16, .13), (.31, -.02, .20), (.27, .12, .17), (.20, .19, .14)]), .026, 8, 'hosered', rib=.03, collars=[0, 1]))
    m.put('TorsoFrame', g, 'chest')
    # standoffs tying the breast shells to the ribs
    g = Geo()
    for (p, q) in [((1.10, -.50, 7.30), (.86, -.30, 7.20)), ((1.16, -.52, 6.72), (.94, -.22, 6.74)), ((.42, -.98, 6.92), (.25, -.82, 6.92)), ((.36, -.86, 6.30), (.20, -.70, 6.28)),
                   ((-1.02, -.48, 7.26), (-.84, -.28, 7.18)), ((-1.02, -.52, 6.74), (-.88, -.24, 6.74)), ((-.40, -.92, 6.98), (-.25, -.80, 6.92))]:
        g.add(solid(Loft([p, lerp(p, q, .5), q], [(.045, .06), (.035, .045), (.05, .065)], 3), 3, 8, .012, 'steel'))
    m.put('TorsoFrame', g, 'chest')
    # exposed belly on the right, below the short shell: coolant tank + pipes
    g = Geo()
    g.add(solid(Loft([(-.74, -.52, 6.38), (-.68, -.56, 6.14), (-.54, -.46, 5.90)], [(.15, .13), (.17, .15), (.13, .11)], 2.4), 6, 14, .07, 'cream'))
    for z, r in ((6.28, .185), (6.02, .165)):
        c = (-.71, -.535, z) if z > 6.1 else (-.615, -.52, z)
        g.add(ring(r * .80, r, -.022, .022, .006, 18, frame(c, (.35, .1, 1)), 'steel'))
    g.add(tube([(-.70, -.60, 6.42), (-.66, -.82, 6.50), (-.46, -.92, 6.42), (-.30, -.88, 6.20), (-.24, -.72, 5.95)], .036, 9, 'hose', rib=.042, collars=[0, 1]))
    g.add(tube([(-.50, -.50, 5.88), (-.46, -.56, 5.78), (-.30, -.58, 5.74)], .028, 8, 'hosered', rib=.034, collars=[0]))
    g.add(valve(frame((-.56, -.66, 6.12), (-.35, -1, 0)), .06))
    m.put('TorsoFrame', g, 'chest')


def collar(m):
    """neck ring and the hose loom in the mouth of the cowl"""
    g = Geo()
    F = frame((0, -.46, 7.20), (0, -1, .16), (1, 0, 0))
    g.add(ring(.30, .44, -.10, .06, .02, 30, F, 'bronze'))
    g.add(ring(.26, .36, .05, .12, .015, 30, F, 'steel'))
    g.add(bolt_ring(F @ T(0, 0, .06), .40, 12, .022))
    g.add(solid(Loft([(0, -.1, 7.12), (0, -.42, 7.18)], [(.5, .44), (.40, .36)], 2.6), 3, 18, .03, 'dark'))
    # side racks inside the hood: fuse trays (L) and a blower (R)
    g.add(junction(frame((.78, -.86, 7.82), (-.15, -1, -.25), (1, 0, -.1)), .34, .24, .12, 'frame', 'cream'))
    g.add(servo(frame((-.52, -.60, 7.84), (-.9, -.5, 0)), .13, .34))
    for p, r, mt in [([(.78, -.92, 7.70), (.74, -1.05, 7.5), (.52, -.80, 7.36), (.34, -.50, 7.42)], .030, 'hose'),
                     ([(.68, -.92, 7.70), (.62, -1.02, 7.56), (.44, -.74, 7.46), (.26, -.48, 7.52)], .030, 'hosered'),
                     ([(-.78, -.72, 7.80), (-.80, -.98, 7.6), (-.56, -.84, 7.36), (-.34, -.50, 7.36)], .040, 'hose'),
                     ([(-.60, -.62, 7.72), (-.5, -.86, 7.62), (-.3, -.62, 7.5)], .026, 'hose')]:
        g.add(tube(p, r, 9, mt, rib=r * 1.15, collars=[0, 1]))
    m.put('TorsoFrame', g, 'chest')


def exhaust(m):
    """organ-pipe exhausts under the rear lip: three left, two right"""
    g = Geo()
    for x, dz, r in ((.40, .0, .085), (.60, .12, .075), (.78, .28, .065), (-.40, .05, .085), (-.60, .2, .07)):
        p = [(x * .8, .78, 6.25 + dz), (x * .95, .98, 6.00 + dz), (x, 1.14, 5.72 + dz), (x * 1.02, 1.34, 5.46 + dz)]
        g.add(tube(p, [r * .9, r, r * 1.02, r * 1.2], 14, 'steel', n=8, caps=False))
        e = frame(p[-1], unit(v3(*p[-1]) - v3(*p[-2])))
        g.add(lathe([(r * 1.18, -.03), (r * 1.34, -.02), (r * 1.34, .03), (r * 1.12, .035), (r * 1.0, .01, 'dark'), (r * .9, -.14), (0, -.14)], 16, e, 'bronze'))
        g.add(ring(r * .95, r * 1.22, -.02, .02, .006, 14, frame(p[1], unit(v3(*p[2]) - v3(*p[0]))), 'frame'))
    m.put('TorsoFrame', g, 'chest')


def build(m):
    cowl(m)
    frame_and_core(m)
    bulkheads(m)
    window_fit(m)
    breast(m)
    collar(m)
    exhaust(m)
