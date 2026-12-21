"""Tollkeeper head: long drooping mask with a bronze nasal guard, mismatched optics, comb jaw; bellows neck."""
from tk_common import *

MASK = Arch([(0, -1.04, 7.46), (0, -1.50, 7.64), (0, -2.04, 7.46), (0, -2.46, 6.96), (0, -2.62, 6.30), (0, -2.53, 5.66), (0, -2.27, 5.16)], (1, 0, 0),
            [(.32, .34), (.49, .52), (.52, .56), (.41, .43), (.295, .30), (.195, .20), (.07, .07)],
            [(.30, .30), (.52, .54), (.58, .60), (.47, .48), (.34, .34), (.23, .23), (.09, .09)], n=[2.1, 2.2, 2.25, 2.3, 2.3, 2.2, 2.0], out=(0, -.3, 1), amax=[96, 98, 98, 92, 90, 90, 88],
            bumps=[(.30, .84, .09, .12, .05), (.30, .16, .09, .12, .035)])
EYE_L = (.312, .770)
EYE_R = (.318, .222)


def mask(m):
    crown = Sub(MASK, (0, [.60, .545, .53, .545, .60]), (0, 1))
    k = 1 / .545
    g = shell(crown, .042, .115, .22, bead=.034, mat='ivory', label='crown',
              feats=[feat('hole', EYE_L[0] * k, EYE_L[1], .36, .34, .165, lip=.034), feat('hole', EYE_R[0] * k * .99, EYE_R[1], .36, .30, .10, lip=.028),
                     feat('hatch', .30, .62, .13, .12, .03, w=.02, d=.015), feat('hatch', .13, .30, .10, .16, .03, w=.02, d=.015)]
              + slots(.30, .37, 3, .05, .024, .11, 'u', d=.02))
    m.put('Head', g, 'head')
    # long beak segment: a separate scale tucked under the crown, carried by the jaw
    beak = Offset(Sub(MASK, ([.50, .47, .455, .47, .50], 1.0), (0, 1)), -.030)
    g = shell(beak, .036, .105, .12, su=[(.46, .02, .016)], bead=.028, mat='ivory', label='beak',
              feats=[feat('hatch', .63, .74, .20, .085, .025, w=.018, d=.014)] + slots(.30, .20, 4, .075, .03, .13, 'u', d=.022) + slots(.64, .22, 2, .07, .026, .09, 'u', d=.02))
    m.put('Head', g, 'jaw')
    # bronze nasal guard: runs from crown to beak tip, two overlapping castings
    n1 = Offset(Sub(MASK, (.10, .565), ([.40, .415, .43], [.60, .585, .57])), .045)
    g = shell(n1, .03, .10, .50, bead=.020, mat='bronze', label='nasal', mat_in='bronze')
    for u in (.12, .50, .88):
        for v in (.22, .78):
            g.add(rivet(n1.frame(u, v), .014))
    m.put('Head', g, 'head')
    n2 = Offset(Sub(MASK, (.545, .965), ([.415, .40, .36], [.585, .60, .64])), .016)
    g = shell(n2, .026, .10, .55, bead=.018, mat='bronze', label='nasal2', mat_in='bronze')
    for u in (.12, .42, .70):
        for v in (.24, .76):
            g.add(rivet(n2.frame(u, v), .013))
    m.put('Head', g, 'jaw')
    # forged steel probe tip with a sampling port
    tip = Offset(Sub(MASK, ([.915, .90, .915], 1.0), (0, 1)), .004)
    g = shell(tip, .040, .08, .10, bead=.014, mat='steel', mat_in='dark', label='tip', feats=[feat('slot', .42, .5, .10, .022, .010, d=.014)])
    m.put('Head', g, 'jaw')


def optic_frame():
    F = MASK.frame(*EYE_L, -.030)
    return frame(F[:3, 3], unit(F[:3, 2] + v3(.10, -.62, -.16)), (1, 0, 0))


def optics(m):
    g = Geo()
    # left: a swivelling optic turret, like a chameleon's eye. It has its own bone and never stops looking around
    N = MASK.frame(*EYE_L, .0)
    g.add(ring(.150, .184, -.06, .014, .008, 28, N, 'bronze'))
    g.add(bolt_ring(N @ T(0, 0, .014), .167, 10, .009))
    F = optic_frame()
    r = .150
    P = [(0, -r)] + [(r * cos(radians(a)), r * sin(radians(a))) for a in (-60, -40, -20, 0, 12)]
    P += [(.141, .046, 'cream'), (.150, .056), (.147, .082), (.126, .146), (.120, .152, 'groove'), (.119, .160), (.122, .166, 'cream'), (.103, .214), (.096, .222, 'bronze'),
          (.096, .262), (.086, .272), (.070, .272), (.064, .236, 'dark'), (0, .236)]
    t = lathe(P, 26, F, 'frame')
    t.add(lathe([(.063, .238), (.048, .250), (.026, .258), (0, .261)], 18, F, 'lens', dens=1.4))
    t.add(lathe([(0, .02), (.020, .02), (.024, .03), (.024, .17), (.017, .18), (.013, .165, 'dark'), (0, .165)], 10, F @ T(.0, .139, .05) @ R('X', 14), 'steel'))
    for k in (40, 160, 280):
        t.add(box(.012, .030, .045, .004, F @ R('Z', k) @ T(.137, 0, .105) @ R('Y', -18), 'dark'))
    m.put('Head', t, 'optic_L')
    # right: ranging cluster on a swivel plate
    F = MASK.frame(*EYE_R, .012)
    z = unit(F[:3, 2] + v3(0, -.55, 0))
    F = frame(F[:3, 3], z, (1, 0, 0))
    g.add(cyl(.142, -.10, .012, .012, 24, F, 'frame'))
    g.add(lens(F @ T(-.045, .040, .07), .054, .09, 'lens', 'steel'))
    g.add(lens(F @ T(.060, .030, .045), .036, .07, 'lens', 'steel'))
    g.add(lens(F @ T(.012, -.065, .05), .040, .07, 'lens', 'bronze'))
    g.add(cyl(.016, 0, .05, .004, 8, F @ T(-.075, -.055, .01), 'bronze'))
    g.add(bolt_ring(F @ T(0, 0, .012), .125, 6, .009))
    m.put('Head', g, 'head')


def skull(m):
    g = Geo()
    g.add(solid(Loft([(0, -1.14, 7.26), (0, -1.50, 7.30), (0, -1.92, 7.14), (0, -2.16, 6.84)], [(.27, .24), (.36, .28), (.37, .27), (.24, .18)], 2.5), 8, 18, .05, 'dark'))
    # jaw trunnion and side arms
    for s in (-1, 1):
        g.add(bearing(frame((s * .40, -1.74, 6.97), (s, 0, 0)), .095, .12, 'bronze', 'frame', 6, False))
        g.add(box(.07, .30, .16, .02, T(s * .345, -1.60, 7.06) @ R('X', -18), 'frame'))
    m.put('Head', g, 'head')
    g = Geo()
    jaw = Loft([(0, -1.74, 6.98), (0, -2.12, 6.75), (0, -2.38, 6.32), (0, -2.43, 5.90), (0, -2.40, 5.62)], [(.30, .10), (.22, .11), (.15, .09), (.09, .06), (.05, .03)], 2.6)
    g.add(solid(jaw, 10, 14, .03, 'frame'))
    # comb of sampling reeds: the tips show as a fringe along the open rear edge of the mask
    for i in range(15):
        u = .475 + .47 * i / 14
        a, b = MASK.at(u, .0, -.05), MASK.at(u, 1., -.05)
        ta, tb = unit(a - MASK.at(u, .04, -.05)), unit(b - MASK.at(u, .96, -.05))
        L = .085 - .035 * i / 14
        mid = (a + b) / 2 + v3(0, -.02, 0)
        for e, q in ((a, ta), (b, tb)):
            tip = e + q * L
            g.add(tube([mid, lerp(mid, e, .6), e + q * .01, tip], .014, 6, 'bronze' if i % 3 else 'steel', n=6))
            g.add(lathe([(0, -.012), (.021, -.012), (.021, .010), (.012, .018), (0, .018)], 8, frame(tip, q), 'steel', share='reedtip'))
    # twin sampling lines down the inside
    for s in (-1, 1):
        g.add(tube([(s * .12, -1.88, 6.80), (s * .13, -2.16, 6.50), (s * .09, -2.31, 6.08), (s * .05, -2.35, 5.74)], .022, 8, 'hosered' if s > 0 else 'hose', rib=.028, collars=[0, 1]))
    m.put('Head', g, 'jaw')
    # cheek plates
    g = Geo()
    for s in (-1, 1):
        vr = ([.895, .885, .875], [.975, .99, .98]) if s > 0 else ([.025, .01, .02], [.105, .115, .125])
        a = Offset(Sub(MASK, (.135, .475), vr), .050)
        g.add(shell(a, .026, .08, .55, bead=.020, mat='cream' if s > 0 else 'red', label='cheek',
                    feats=slots(.62, .5, 3, .055, .02, .085, 'u', d=.014)))
        F = a.frame(.30, .5, .0)
        g.add(lathe([(.056, -.05), (.056, .012), (.042, .024), (.022, .024), (.016, .01), (0, .01)], 16, F, 'bronze'))
        g.add(bolt(a.frame(.10, .5, .002), .012))
        g.add(bolt(a.frame(.90, .5, .002), .012))    # whisker aerials on the right cheek
    for k, (dx, L) in enumerate(((0, .95), (.05, .62))):
        p = v3(-.53, -1.50 - dx * 2, 7.14)
        g.add(cyl(.022, 0, .07, .005, 8, frame(p, (-.7, -.3, .25)), 'frame'))
        g.add(tube([p, p + v3(-.16, -.16, .06) * L, p + v3(-.28, -.58, .02) * L, p + v3(-.32, -1.0, -.18) * L], [.009, .007, .005, .004], 5, 'steel', n=8))
    m.put('Head', g, 'head')


def neck(m):
    # bellows
    t = tube([(0, -.44, 7.20), (0, -.72, 7.27), (0, -1.00, 7.31), (0, -1.26, 7.28)], [.245, .225, .215, .225], 18, 'rubber', rib=.085, ribh=.14)
    m.hose('Neck', t, [(0, 'chest'), (.34, 'neck_1'), (.68, 'neck_2'), (1, 'head')])
    # mid ring and the rear mounting flange of the skull
    g = ring(.20, .30, -.04, .04, .012, 26, frame((0, -.90, 7.305), (0, -1, .05)), 'bronze')
    g.add(bolt_ring(frame((0, -.90, 7.305), (0, -1, .05)) @ T(0, 0, .04), .268, 8, .015))
    m.put('Neck', g, 'neck_2')
    m.put('Head', ring(.20, .31, -.06, .05, .015, 26, frame((0, -1.22, 7.285), (0, -1, 0)), 'steel'), 'head')
    # steering cylinders
    for s in (-1, 1):
        B, RD = hydraulic((s * .34, -.52, 6.96), (s * .27, -1.36, 7.04), .058, (0, .2, 1), .56, 'frame', port=(s, 0, 0), stroke=STROKE['neck'])
        m.put('Neck', B, 'hyd_neck_a_' + sd(s))
        m.put('Neck', RD, 'hyd_neck_b_' + sd(s))
        m.put('TorsoFrame', box(.10, .12, .14, .02, T(s * .34, -.48, 6.96), 'frame'), 'chest')
        m.put('Head', box(.09, .12, .12, .02, T(s * .27, -1.38, 7.06), 'frame'), 'head')
    # beard: slack cables from the jaw root back to the sternum
    for k, (x0, x1, drop, r, mt) in enumerate(((.20, .30, .62, .032, 'hose'), (.07, .14, .86, .026, 'hosered'), (-.09, -.10, .74, .034, 'hose'), (-.21, -.30, .52, .024, 'hose'))):
        a, b = v3(x0, -1.66, 6.90), v3(x1, -.98, 6.86)
        mid = (a + b) / 2 + v3(0, -.03, -drop)
        t = tube([a, a + v3(0, .0, -drop * .55), mid, b + v3(0, -.05, -drop * .5), b], r, 9, mt, rib=r * 1.15, collars=[0, 1])
        m.hose('Neck', t, [(0, 'head'), (.25, 'beard'), (.75, 'beard'), (1, 'chest')])


def build(m):
    mask(m)
    optics(m)
    skull(m)
    neck(m)
