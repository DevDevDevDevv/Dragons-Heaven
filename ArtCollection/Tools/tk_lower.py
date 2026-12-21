"""Tollkeeper lower body: armoured spine, waist cylinders, pelvis, recoil-spade tail, legs and feet."""
from tk_common import *
from tk_arms import _fr

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
HIP, KNE, ANK, BALL = J['hip'], J['kne'], J['ank'], J['ball']
TH = unit(KNE - HIP)
SH = unit(ANK - KNE)
TF = unit(np.cross(TH, X))            # thigh front
SF = unit(np.cross(SH, X))            # shin front
QUAD1 = KNE + SF * .355 - SH * .02 - X * .12
ACH0, ACH1 = KNE + SH * .62 - SF * .35, v3(1.38, .84, .72)
HAM0, HAM1 = HIP + TH * .40 - TF * .34, KNE + SH * .36 - SF * .30
LUMBAR = Crv([(0, .26, 4.62), (0, .42, 4.92), (0, .56, 5.28), (0, .66, 5.66), (0, .78, 6.06), (0, .86, 6.30)])
TAIL = [v3(0, .58, 4.38), v3(0, 1.30, 4.20), v3(0, 1.90, 3.74), v3(0, 2.24, 3.07), v3(0, 2.36, 2.33), v3(0, 2.66, 1.18)]


def vertebra(p, d, k, scale=1., wings=True):
    """one lumbar segment: steel centrum, bronze disc, eyelet wings. d = up the column"""
    F = _fr(p, unit(np.cross(d, X)) * 1, d)          # local Y points forward/back, Z up the column
    if F[1, 1] < 0:
        F = F @ R('Z', 180)
    s = scale
    g = lathe([(0, -.085 * s), (.165 * s, -.085 * s), (.200 * s, -.065 * s), (.172 * s, -.035 * s), (.150 * s, 0), (.172 * s, .035 * s), (.200 * s, .065 * s), (.165 * s, .085 * s), (0, .085 * s)], 20, F, 'steel')
    g.add(cyl(.180 * s, .085 * s, .145 * s, .016 * s, 20, F, 'bronze'))
    if wings:
        for e in (-1, 1):
            M = F @ T(e * .13 * s, 0, 0) @ (np.eye(4) if e > 0 else R('Z', 180)) @ R('X', 90)
            g.add(prism([(0, -.05 * s), (.17 * s, -.075 * s), (.25 * s, -.03 * s), (.25 * s, .045 * s), (.17 * s, .065 * s), (0, .06 * s)], .075 * s, .012, M, 'frame', mid=True))
            g.add(ring(.026 * s, .052 * s, -.045 * s, .045 * s, .006, 10, F @ T(e * .325 * s, 0, 0), 'bronze'))
    g.add(box(.09 * s, .20 * s, .09 * s, .015, F @ T(0, .22 * s, -.01), 'frame', taper=(.8, .9)))
    return g, F


def spine(m):
    ts = np.linspace(.07, .90, 6)
    a, t = LUMBAR.arc()
    for i, s in enumerate(ts):
        q = np.array([np.interp(s, a, t)])
        p, d = LUMBAR(q)[0], unit(LUMBAR.d(q)[0])
        g, F = vertebra(p, d, i, 1.12 - .02 * i)
        bn = ('spine_1', 'spine_1', 'spine_2', 'spine_2', 'spine_3', 'spine_3')[i]
        # dorsal scute, shingled downwards
        c = lambda y, z: xf(F, (0, y, z))
        w = .27 + .015 * i
        sc, _ = scute([c(.30, .15), c(.42, .03), c(.45, -.12), c(.40, -.235)], [w * .78, w, w * .98, w * .62], [.10, .15, .15, .08], 'ivory' if i not in (2,) else 'red', out=F[:3, 1], label='scute',
                      feats=[feat('hatch', .52, .5, .10, .17, .03, w=.018, d=.014)] if i % 2 == 0 else slots(.55, .5, 2, .06, .022, .16, 'u', d=.016))
        g.add(sc)
        g.add(bolt(frame(c(.405, .07) + X * .15, F[:3, 1]), .016))
        g.add(bolt(frame(c(.405, .07) - X * .15, F[:3, 1]), .016))
        m.put('Waist', g, bn)
    # tendon cables through the eyelets
    for e in (-1, 1):
        pts = []
        for s in np.linspace(-.02, 1.0, 9):
            q = np.array([np.clip(np.interp(max(s, 0), a, t), 0, 1)])
            p, d = LUMBAR(q)[0], unit(LUMBAR.d(q)[0])
            pts.append(p + X * e * (.36 - .03 * s) + (v3(0, 0, -.06) if s < 0 else 0))
        tb = tube(pts, .021, 8, 'steel', n=22)
        m.hose('Waist', tb, [(0, 'pelvis'), (.22, 'spine_1'), (.5, 'spine_2'), (.78, 'spine_3'), (1, 'chest')])
    # big service hoses in front of the column
    for x0, x1, y0, bow, r, mt in ((.20, .17, -.02, .10, .062, 'hose'), (-.20, -.17, -.02, .08, .062, 'hose'), (.06, .05, -.10, -.09, .046, 'hosered'), (-.09, -.05, -.12, -.12, .040, 'hose')):
        pts = [(x0, y0, 4.70), (x0 * 1.25 + (bow * .6 if x0 > 0 else -bow * .6) * (abs(x0) > .1), y0 - .02, 5.00), (x0 * 1.3 + (bow if x0 > 0 else -bow) * (abs(x0) > .1), y0 + .04 + (bow if abs(x0) < .1 else 0), 5.36), (x1, .10, 5.72), (x1 * .9, .26, 5.98)]
        tb = tube(pts, r, 11, mt, rib=r * 1.05, collars=[0])
        m.hose('Waist', tb, [(0, 'pelvis'), (.25, 'spine_1'), (.5, 'spine_2'), (.75, 'spine_3'), (1, 'chest')])
    # waist cylinders: front pair into the sternum yoke, rear pair into the lowest rib
    for s in (-1, 1):
        for nm, p0, p1, r, po in (('wf', sx(s, .47, -.24, 4.50), sx(s, .385, -.56, 5.74), .088, (0, -1, 0)), ('wr', sx(s, .52, .44, 4.66), sx(s, .56, .84, 6.06), .076, (s, 0, 0))):
            B, RD = hydraulic(p0, p1, r, X, .55, 'frame', port=po, ribs=3, stroke=STROKE[nm])
            m.put('Waist', B, f'hyd_{nm}_a_{sd(s)}')
            m.put('Waist', RD, f'hyd_{nm}_b_{sd(s)}')
        g = Geo()
        g.add(box(.13, .14, .16, .025, T(s * .56, .88, 6.10), 'frame'))
        m.put('TorsoFrame', g, 'chest')


def pelvis(m):
    g = Geo()
    g.add(solid(Loft([(-.60, .08, 4.24), (-.34, .10, 4.36), (0, .12, 4.40), (.34, .10, 4.36), (.60, .08, 4.24)], [(.30, .28), (.30, .30), (.36, .36), (.30, .30), (.30, .28)], 3.0, x=(0, 1, 0)), 12, 20, .05, 'frame'))
    g.add(lathe([(0, 0), (.30, 0), (.33, .03), (.33, .10), (.26, .14), (.24, .20), (0, .20)], 26, frame((0, .24, 4.56), (0, .42, 1)), 'frame'))
    g.add(bolt_ring(frame((0, .24, 4.56), (0, .42, 1)) @ T(0, 0, .10), .295, 12, .020))
    for s in (-1, 1):
        # hip trunnion housings
        F = frame((s * .52, .10, 4.22), (s, 0, 0), Z)
        g.add(lathe([(0, 0), (.36, 0), (.40, .03), (.40, .11), (.33, .14), (.31, .17), (0, .17)], 28, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .11), .365, 12, .022))
        # lugs for the front and rear waist cylinders
        for (x, y, z) in ((.47, -.24, 4.50), (.52, .44, 4.66)):
            for q in (-.085, .085):
                g.add(prism([(-.09, -.16), (.09, -.16), (.07, .05), (0, .085), (-.07, .05)], .035, .007, _fr(v3(s * x + q - .0175, y, z), Z, X), 'steel'))
            g.add(box(.26, .20, .12, .03, T(s * x, y + (.06 if y < 0 else -.06), z - .16), 'frame'))
        # quad anchor
        g.add(box(.18, .20, .18, .03, T(s * .70, -.22, 4.40), 'frame'))
    # gyro drum in the crotch, belly box with fins
    g.add(lathe([(0, -.24), (.20, -.24), (.235, -.21), (.235, -.09), (.215, -.07), (.215, .07), (.235, .09), (.235, .21), (.20, .24), (0, .24)], 26, frame((0, -.06, 4.02), X, Z), 'bronze'))
    g.add(finbox(_fr(v3(0, .30, 4.06), Z, Y), .40, .28, .16, 6))
    g.add(junction(_fr(v3(.0, -.26, 4.30), Z, -Y), .34, .22, .09, 'frame', 'cream', 3))
    # tasset hinge
    g.add(cyl(.045, -.34, .34, .01, 14, frame((.02, -.42, 4.74), X, Z), 'steel'))
    for q in (-.24, .26):
        g.add(prism([(-.06, -.30), (.10, -.30), (.06, .0), (0, .065), (-.06, .0)], .06, .01, _fr(v3(q - .03, -.42, 4.74), Z, X), 'frame'))
    # tail yoke
    for q in (-1, 1):
        g.add(prism([(-.16, -.14), (.30, -.10), (.38, 0), (.30, .12), (-.16, .18)], .07, .014, _fr(v3(q * .20 - .035, .34, 4.38), Z, X) @ R('Z', 180) @ np.diag([1., 1, 1, 1]), 'frame'))
    g.add(bearing(frame(TAIL[0], X, Z), .135, .54, 'bronze', 'frame', 6))
    m.put('Pelvis', g, 'pelvis')

    # tasset: tongue plate, layered
    TA = Arch([(.02, -.44, 4.78), (.03, -.66, 4.62), (.06, -.88, 4.16), (.09, -.90, 3.62), (.10, -.76, 3.06)], X, [(.26, .30), (.40, .46), (.45, .50), (.36, .39), (.12, .13)], [.08, .18, .24, .18, .05], n=2.3, out=-Y)
    g = shell(TA, .05, .14, .45, su=[(.30, .03, .026)], bead=.042, mat='ivory', label='tasset', feats=[feat('groove', .60, .5, .50, .40, .13), feat('hatch', .175, .5, .13, .30, .05)])
    for u, v in ((.36, .14), (.36, .86), (.80, .26), (.80, .74)):
        g.add(bolt(TA.frame(u, v, .002), .022))
    for q in (-.13, .15):
        g.add(box(.09, .14, .10, .02, T(q, -.46, 4.73), 'steel'))
    g.add(solid(Loft([(.03, -.60, 4.36), (.05, -.78, 4.10)], [(.07, .05), (.07, .05)], 3), 2, 8, .01, 'steel'))
    m.put('Pelvis', g, 'tasset')


def tail(m):
    n = len(TAIL) - 1
    for i in range(n - 1):
        a, b = TAIL[i], TAIL[i + 1]
        d = unit(b - a)
        bk = unit(np.cross(X, d))                       # outer/back side of the tail
        if bk[1] + bk[2] < 0:
            bk = -bk
        k = 1 - .10 * i
        L = np.linalg.norm(b - a)
        g = Geo()
        g.add(solid(Loft([a + d * .10, a + d * L * .4, b - d * .10], [(.15 * k, .14 * k), (.10 * k, .12 * k), (.12 * k, .12 * k)], 3.2, x=X), 5, 14, .03, 'frame'))
        g.add(cyl(.115 * k, -.135 * k, .135 * k, .02, 18, frame(a, X, d), 'steel'))
        if i:
            g.add(bearing(frame(a, X, d), .125 * k, .40 * k, 'bronze', 'frame', 6))
        for q in (-1, 1):                               # clevis to the next link
            g.add(prism(link2d((0, 0), .115 * k, (0, L * .34), .075 * k, .95, 7), .045, .009, _fr(b + X * (q * .165 * k) - X * .0225, -d, X), 'frame'))
            g.add(tube([a + d * .14 + X * q * .10 * k - bk * .13 * k, b - d * .14 + X * q * .10 * k - bk * .12 * k], .022, 8, 'chrome', n=2))
        c = lambda t, h: a + d * L * t + bk * h * k
        sc, sf = scute([c(-.08, .17), c(.20, .25), c(.62, .24), c(.97, .19)], [.15 * k, .225 * k, .215 * k, .13 * k], [.06, .13 * k, .13 * k, .06], ('ivory', 'ivory', 'cream', 'ivory')[i], out=bk, label='tailsc',
                       feats=[feat('hatch', .60, .5, .20 * k, .18 * k, .04, w=.02, d=.016)] + slots(.26, .5, 2, .07, .024, .16 * k, 'u', d=.016))
        g.add(sc)
        g.add(solid(Loft([c(.42, .10), c(.42, .24)], [(.05, .06), (.05, .06)], 3, x=X), 2, 8, .01, 'steel'))
        m.put('Tail', g, f'tail_{i + 1}')
        if i < n - 2:
            tb = tube([a + bk * .08 + X * .17 * k, c(.5, .02) + X * .19 * k, b + X * .20 * k + bk * .03, TAIL[i + 2] * .4 + b * .6 + X * .17 * k], .024, 8, 'hosered' if i % 2 else 'hose', rib=.03, collars=[0, 1])
            m.hose('Tail', tb, [(0, f'tail_{i + 1}'), (.55, f'tail_{i + 1}'), (.80, f'tail_{i + 2}'), (1, f'tail_{i + 2}')])
    # recoil spade
    a, b = TAIL[-2], TAIL[-1]
    d = unit(b - a)
    bk = unit(np.cross(X, d))
    if bk[1] < 0:
        bk = -bk
    L = np.linalg.norm(b - a)
    g = Geo()
    g.add(bearing(frame(a, X, d), .10, .34, 'bronze', 'frame', 6))
    g.add(solid(Loft([a + d * .06, a + d * L * .45, a + d * L * .62], [(.085, .085), (.075, .07), (.13, .06)], 3.2, x=X), 5, 12, .02, 'frame'))
    sp = Arch([a + d * L * .34 + bk * .10, a + d * L * .55 + bk * .13, a + d * L * .82 + bk * .09, b + bk * .0], X, [.15, .33, .37, .24], [.03, .10, .12, .06], n=2.6, out=bk)
    g.add(shell(sp, .045, .12, .30, bead=.030, mat='cream', label='spade', feats=[feat('groove', .52, .5, .30, .30, .06)]))
    for x in (-.17, 0, .17):                           # ground teeth
        g.add(solid(Loft([a + d * (L - .12) + X * x - bk * .0, b + d * .03 + X * x - bk * .03, b + d * .20 + X * x * 1.06 - bk * .05], [(.055, .035), (.05, .03), (.016, .012)], 3, x=X), 4, 10, .006, 'steel'))
    for x in (-.15, .15):
        g.add(solid(Loft([a + d * L * .30 + X * x * .4, a + d * L * .78 + X * x - bk * .01], [(.03, .045), (.03, .045)], 3.2, x=X), 2, 8, .008, 'steel'))
    B = tube([a + d * .10 - bk * .10, a + d * L * .62 - bk * .05], .035, 10, 'chrome', n=2)
    g.add(B)
    m.put('Tail', g, 'spade')


# ------------------------------------------------------------------------------------------ legs
def thigh(m, s):
    S_ = sd(s)
    ob, bn = 'Thigh_' + S_, 'thigh_' + S_
    g = Geo()
    L = np.linalg.norm(KNE - HIP)
    g.add(bearing(frame(HIP, X, TF), .30, .50, 'bronze', 'frame', 9))
    # femur: main box beam plus a forward strut, tied by webs
    g.add(solid(Loft([HIP - TH * .16, HIP + TH * .30 - TF * .02, HIP + TH * L * .62 - TF * .03, KNE + TH * .02], [(.15, .19), (.17, .20), (.15, .17), (.19, .20)], 3.2, x=X), 9, 16, .05, 'frame'))
    g.add(solid(Loft([HIP + TH * .34 + TF * .20, HIP + TH * .70 + TF * .27, KNE - TH * .20 + TF * .15], [(.085, .06), (.075, .055), (.10, .06)], 3.2, x=X), 6, 12, .02, 'steel'))
    for t in (.40, .66):
        p = HIP + TH * L * t
        g.add(solid(Loft([p + TF * .10, p + TF * .28], [(.06, .05), (.05, .045)], 3, x=X), 2, 8, .01, 'steel'))
    for t in (.34, .52, .70):                            # lightening holes, both faces
        for e in (-1, 1):
            p = HIP + TH * L * t - TF * .025 + X * e * .158
            g.add(lathe([(.088, -.004), (.088, .012), (.070, .016), (.064, -.02, 'dark'), (0, -.02)], 16, frame(p, X * e, TF), 'frame'))
    g.add(box(.16, .16, .18, .025, frame(HIP + TH * .40 - TF * .25, TH, X), 'frame'))       # hamstring anchor
    g.add(tube([HIP + TH * .20 - X * .22 - TF * .06, HIP + TH * .6 - X * .24 - TF * .10, HIP + TH * 1.1 - X * .22 - TF * .10, KNE - TH * .22 - X * .22 - TF * .12], .036, 9, 'hose', rib=.042, collars=[0, 1]))
    m.put(ob, mir(g, s), bn)
    # front plate
    tp = Arch([HIP + TH * .40 + TF * .70, HIP + TH * .70 + TF * .75, HIP + TH * 1.12 + TF * .67, HIP + TH * 1.48 + TF * .50], X, [.23, .36, .37, .24], [.06, .16, .20, .08], n=2.4, out=TF)
    g = shell(tp, .045, .13, .52, su=[(.64, .028, .022)], bead=.036, mat='blue', label='thighpl', feats=[feat('hatch', .34, .5, .30, .30, .07)] + slots(.82, .5, 2, .08, .034, .22, 'u'))
    for u, v in ((.12, .25), (.12, .75)):
        g.add(bolt(tp.frame(u, v, .002), .022))
    for x in (.10, .19):
        g.add(solid(Loft([HIP + TH * .95 + TF * .20 + X * x * .6, HIP + TH * .95 + TF * .66 + X * x], [(.035, .05), (.035, .05)], 3, x=X), 2, 8, .008, 'steel'))
    m.put(ob, mir(g, s), bn)
    for nm, p0, p1, r, po, tgt in (('quad', v3(.70, -.36, 4.40), QUAD1, .100, -X, 'Shin_'), ('ham', HAM0, HAM1, .082, -TF, 'Shin_')):
        B, RD = hydraulic(p0, p1, r, X, .56, 'frame', port=po, ribs=3, stroke=STROKE[nm])
        m.put(ob, mir(B, s), f'hyd_{nm}_a_{S_}')
        m.put(tgt + S_, mir(RD, s), f'hyd_{nm}_b_{S_}')


def skirt(m, s):
    """big hip shells: the left is original, the right a shorter field replacement"""
    S_ = sd(s)
    ob, bn = 'Skirt_' + S_, 'skirt_' + S_
    if s > 0:
        A = Arch([(1.34, .10, 4.98), (1.70, .08, 4.80), (1.95, .02, 4.34), (2.05, -.10, 3.74), (2.04, -.20, 3.20), (1.97, -.28, 2.84)], (0, 1, 0),
                 [(.30, .32), (.60, .62), (.85, .84), (.86, .80), (.60, .54), (.22, .20)], [.05, .19, .39, .45, .28, .08], n=2.3, out=(1, 0, .2))
        g = shell(A, .06, .17, .48, su=[(.30, .034, .028), (.80, .030, .026)], bead=.052, mat='ivory', label='skirtL',
                  feats=[feat('hole', .56, .70, .50, .36, .15, lip=.050), feat('hatch', .56, .36, .40, .34, .09), feat('hatch', .155, .5, .18, .36, .06)] + slots(.40, .24, 3, .10, .042, .26, 'u'))
        for u, v in ((.36, .10), (.36, .90), (.74, .14), (.74, .86)):
            g.add(bolt(A.frame(u, v, .002), .028))
        F = A.frame(.56, .70, -.20)
        g.add(box(.58, .44, .05, .02, F, 'dark'))
        g.add(bottle(F @ T(.20, -.07, .09) @ R('Y', -90), .07, .34, 'red'))
        g.add(valve(F @ T(-.02, .11, .10), .055))
        g.add(tube(xf(F, [(-.18, -.07, .10), (-.24, .0, .13), (-.20, .10, .12), (-.06, .11, .10)]), .022, 8, 'hose', rib=.026))
    else:
        A = Arch([(1.34, .10, 4.96), (1.68, .08, 4.76), (1.91, .02, 4.32), (1.97, -.06, 3.82), (1.88, -.14, 3.34)], (0, 1, 0),
                 [(.30, .32), (.60, .62), (.82, .80), (.74, .70), (.34, .32)], [.05, .20, .40, .39, .14], n=2.5, out=(1, 0, .2))
        g = shell(A, .06, .17, .40, su=[(.36, .034, .028)], bead=.050, mat='green', label='skirtR',
                  feats=[feat('groove', .62, .5, .56, .74, .10), feat('hatch', .185, .5, .20, .40, .06)] + slots(.62, .17, 3, .10, .04, .16, 'u'))
        for u, v in around(A, .62, .5, .42, .60, 2, 3):
            g.add(rivet(A.frame(u, v, .0), .017))
        for u, v in ((.42, .09), (.42, .91)):
            g.add(bolt(A.frame(u, v, .002), .028))
    # hub and spider that hang the shell from the hip trunnion
    g.add(cyl(.20, 1.22, 1.40, .03, 20, frame((0, .10, 4.22), X, Z), 'frame'))
    for u, v in ((.22, .80), (.22, .20), (.62, .50)):
        e = A.at(u, v, -.085)
        g.add(solid(Loft([(1.32, .10, 4.22), lerp(v3(1.36, .10, 4.22), e, .55) + X * .04, e], [(.08, .07), (.06, .05), (.08, .05)], 3.2, x=(0, 1, 0)), 5, 10, .012, 'steel'))
    m.put(ob, mir(g, s), bn)


def shin(m, s):
    S_ = sd(s)
    ob, bn = 'Shin_' + S_, 'shin_' + S_
    L = np.linalg.norm(ANK - KNE)
    g = Geo()
    g.add(bearing(frame(KNE, X, SF), .205, .80, 'bronze', 'frame', 8))
    for e in (-1, 1):
        M = _fr(KNE + X * e * .30 - X * .045, SH, X)
        g.add(prism([(-.22, .02), (-.16, -.16), (0, -.235), (.16, -.16), (.22, .02), (.19, .34), (.13, .62), (-.13, .62), (-.19, .34)], .09, .018, M, 'frame'))
    g.add(solid(Loft([KNE + SH * .30, KNE + SH * .75, KNE + SH * 1.35, ANK - SH * .10], [(.22, .20), (.17, .18), (.16, .17), (.19, .19)], 3.0, x=X), 9, 16, .04, 'frame'))
    g.add(box(.18, .18, .20, .025, frame(KNE + SF * .28 - SH * .0 - X * .12, SF, X), 'steel'))
    g.add(box(.16, .16, .18, .025, frame(KNE + SH * .36 - SF * .22, SH, X), 'frame'))
    g.add(box(.18, .22, .20, .03, frame(KNE + SH * .62 - SF * .22, SH, X), 'frame'))
    # standoffs carrying the greave
    for (t, e) in ((.38, 1), (.38, -1), (.80, 1), (.80, -1)):
        p = KNE + SH * t
        g.add(solid(Loft([p + X * e * .10, p + X * e * (.335 if t < .6 else .385) + SF * .06], [(.06, .05), (.05, .04)], 3, x=Z), 2, 8, .01, 'steel'))
    g.add(tube([KNE + SH * .30 - SF * .22 + X * .16, KNE + SH * .8 - SF * .30 + X * .20, KNE + SH * 1.3 - SF * .30 + X * .19, ANK - SF * .26 + X * .16 - SH * .1], .036, 9, 'hosered', rib=.042, collars=[0, 1]))
    g.add(tube([KNE + SH * .34 - SF * .20 - X * .16, KNE + SH * .8 - SF * .26 - X * .21, KNE + SH * 1.3 - SF * .27 - X * .20, ANK - SF * .24 - X * .16 - SH * .1], .030, 8, 'hose', rib=.036, collars=[0, 1]))
    m.put(ob, mir(g, s), bn)
    # achilles ram to the heel
    B, RD = hydraulic(ACH0, ACH1, .105, X, .60, 'frame', port=Y, ribs=3, stroke=STROKE['ach'])
    m.put(ob, mir(B, s), f'hyd_ach_a_{S_}')
    m.put('Foot_' + S_, mir(RD, s), f'hyd_ach_b_{S_}')

    # knee cap shell on its own rocker
    kc = Arch([KNE + SF * .30 - SH * .36, KNE + SF * .56 - SH * .20, KNE + SF * .62 + SH * .06, KNE + SF * .50 + SH * .34], X, [.20, .37, .38, .18], [.08, .24, .26, .08], n=2.2, out=SF)
    g = shell(kc, .05, .11, .6, bead=.036, mat='cream' if s > 0 else 'red', label='kneecap', feats=[feat('hatch', .50, .5, .24, .24, .06)])
    for v in (.16, .84):
        g.add(bolt(kc.frame(.5, v, .002), .022))
    for e in (-1, 1):
        g.add(solid(Loft([KNE + X * e * .44, KNE + X * e * .40 + SF * .28, KNE + X * e * .30 + SF * .46], [(.055, .03), (.05, .03), (.05, .03)], 3.4, x=SH), 4, 8, .008, 'steel'))
        g.add(cyl(.085, .40, .46, .012, 14, frame(KNE, X * e, SF), 'bronze'))
    m.put(ob, mir(g, s), 'kneecap_' + S_)

    # upper greave. The bell below it hangs on the foot, so the ankle can bend without armour cutting into the toes
    if s > 0:
        g = shell(UPPER_L, .065, .18, .16, su=[(.120, .034, .028)], bead=.046, mat='ivory', label='greaveL',
                  feats=[feat('hole', .455, .835, .42, .38, .16, lip=.050), feat('hatch', .52, .646, .28, .22, .07)] + slots(.52, .245, 4, .10, .045, .34, 'u'))
        for u, v in ((.22, .05), (.22, .95), (.90, .05), (.90, .95)):
            g.add(bolt(UPPER_L.frame(u, v, .002), .030))
        # shin guard overlay
        ov = Offset(Sub(UPPER_L, (.06, .94), ([.40, .37, .385], [.60, .63, .615])), .085)
        g.add(shell(ov, .045, .14, .45, su=[(.42, .026, .022)], bead=.036, mat='cream', label='shinplL', feats=[feat('hatch', .70, .5, .22, .28, .06), feat('groove', .20, .5, .20, .22, .05)]))
        for a, b in ((.10, .24), (.10, .76), (.90, .20), (.90, .80)):
            g.add(bolt(ov.frame(a, b, .002), .024))
        F = UPPER_L.frame(.455, .835, -.20)
        g.add(box(.42, .46, .05, .02, F @ T(-.04, .0, -.02), 'dark'))
        g.add(gearcase(F @ T(0, 0, .02), (-.11, .04), .115, (.12, -.03), .095, .07))
        g.add(tube(xf(F, [(-.20, -.13, .09), (0, -.16, .13), (.18, -.12, .11)]), .024, 8, 'hose', rib=.03, collars=[0, 1]))
        m.put(ob, g, bn)
    else:
        # right leg: plainer field pattern with a flared hem that runs on rollers round the bell
        g = shell(UPPER_R, .055, .16, .20, su=[(.24, .032, .026)], bead=.044, mat='cream', label='greaveR1', feats=[feat('hatch', .58, .5, .34, .34, .08), feat('hatch', .58, .22, .24, .24, .06)] + slots(.58, .78, 3, .10, .042, .24, 'u'))
        for u, v in ((.12, .30), (.12, .70), (.90, .08), (.90, .92)):
            g.add(bolt(UPPER_R.frame(u, v, .002), .026))
        m.put(ob, mir(g, s), bn)


def _blend(u, a, b):
    k = np.clip((u - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def _cuff(G, hem, v0, v1, amt, u0):
    """upper greave with a flared hem, so the ankle can lean without the hem biting into the bell"""
    return Offset(Sub(G, (0, hem), (v0, v1)), lambda u, v: amt * _blend(u, u0, 1.))


def _bell(G, rim, hem, v0, v1, gap, w=.95):
    """lower bell: tucks inside the upper greave at its rim and meets the original outline at the hem"""
    return Offset(Sub(G, (rim, hem), (v0, v1)), lambda u, v: -gap * (1 - _blend(u, 0., w)))


HEM = [.965, .985, .965, .860, .780, .885, .980, .985, .965]
GL = Loft([(1.26, -.30, 2.36), (1.31, -.16, 1.86), (1.37, .02, 1.30), (1.42, .10, .86), (1.45, .12, .56)], [(.44, .40, .50, .48), (.56, .50, .62, .60), (.76, .64, .84, .74), (.98, .80, 1.04, .90), (1.10, .90, 1.14, 1.00)],
          [2.4, 2.3, 2.2, 2.15, 2.1], y=(0, 1, 0), phase=.25, bumps=[(.28, .80, .14, .12, .04)])
UPPER_L = _cuff(GL, [.565, .555, .548, .560, .548, .555, .565], [.150, .142], [.850, .858], .135, .55)
BELL_L = _bell(GL, [.500, .490, .492, .548, .492, .490, .500], HEM, [.135, .105, .075], [.865, .895, .925], .205)
GR = Loft([(1.26, -.30, 2.36), (1.31, -.17, 1.88), (1.35, -.02, 1.50), (1.39, .05, 1.22), (1.43, .10, .84), (1.46, .11, .52)], [(.42, .40, .48, .47), (.53, .49, .58, .57), (.65, .57, .71, .66), (.80, .70, .86, .78), (1.00, .84, 1.06, .94), (1.16, .94, 1.18, 1.06)],
          [2.4, 2.4, 2.3, 2.2, 2.15, 2.1], y=(0, 1, 0), phase=.25)
UPPER_R = _cuff(GR, [.600, .592, .582, .588, .582, .592, .600], [.155, .145], [.845, .855], .175, .62)
BELL_R = _bell(GR, [.535, .527, .526, .572, .526, .527, .535], [.965, .985, .965, .865, .795, .885, .980, .985, .965], [.130, .105, .075], [.870, .895, .925], .225, 1.)


def bell(m, s):
    S_ = sd(s)
    B = BELL_L if s > 0 else BELL_R
    if s > 0:
        g = shell(B, .060, .18, .16, su=[(.60, .034, .028)], bead=.048, mat='ivory', label='bellL', feats=[feat('hatch', .81, .27, .16, .30, .05), feat('hatch', .81, .70, .16, .30, .05)])
        for u in (.26, .46):
            g.add(rung(B.frame(u, .80, .0), .26, .08, .016))
    else:
        g = shell(B, .060, .17, .16, su=[(.66, .034, .028)], bead=.048, mat='ivory', label='bellR',
                  feats=[feat('hatch', .40, .63, .26, .28, .07), feat('groove', .40, .37, .26, .40, .09), feat('hatch', .84, .76, .16, .26, .05)] + slots(.40, .17, 3, .09, .038, .22, 'u'))
        for v in (.08, .27, .50, .73, .92):                # rollers that carry the upper hem
            F = B.frame(.045, v, .0)
            g.add(cyl(.030, -.050, .050, .006, 12, F @ T(0, 0, .030) @ R('X', 90), 'bronze'))
            for e in (-1, 1):
                g.add(box(.085, .020, .062, .006, F @ T(0, e * .066, .018), 'steel'))
    # four brackets off the midfoot casting carry the bell
    for v, x0, y0 in ((.15, -.22, .52), (.85, .22, .52), (.335, -.36, -.06), (.665, .36, -.06)):
        a = v3(1.39 + x0, y0, .60)
        e = B.at(.56, v, -.075)
        n = B.frame(.56, v)[:3, 2]
        g.add(solid(Loft([a, lerp(a, e, .55) + Z * .05, e], [(.085, .060), (.070, .045), (.105, .050)], 3.4, x=Z), 5, 10, .012, 'steel'))
        g.add(box(.18, .16, .035, .010, frame(B.at(.56, v, -.070), -n, Z), 'frame'))
        Fb = B.frame(.585, v, .002)                      # bolt pair through the skin into the bracket pad
        for q in (-.06, .06):
            g.add(bolt(Fb @ T(0, q, 0), .022))
    m.put('Foot_' + S_, mir(g, s), 'foot_' + S_)


def foot(m, s):
    S_ = sd(s)
    ob, bn = 'Foot_' + S_, 'foot_' + S_
    cx = 1.39
    g = Geo()
    # ankle universal joint
    g.add(lathe([(.235 * cos(a), .235 * sin(a)) for a in np.linspace(-pi / 2, pi / 2, 13)], 24, T(*ANK), 'bronze'))
    g.add(ring(.20, .30, -.07, .03, .02, 26, frame(ANK + v3(0, 0, -.10), Z), 'steel'))
    # midfoot casting with heel lever
    g.add(solid(Loft([(cx, .98, .44), (cx, .62, .50), (cx, .28, .56), (cx, -.18, .46), (cx, -.56, .34)], [(.20, .20), (.31, .25), (.40, .27), (.42, .23), (.50, .15)], 3.2, x=X), 12, 20, .05, 'frame'))
    for q in (-1, 1):
        g.add(prism([(-.22, -.28), (.16, -.28), (.10, .06), (0, .12), (-.10, .06)], .05, .01, _fr(v3(cx + q * .115 - .025, ACH1[1], ACH1[2]), Z, X), 'frame'))
    # instep plates
    ip = Arch([(cx, .02, .82), (cx, -.18, .83), (cx, -.38, .775), (cx, -.53, .690)], X, [.30, .42, .46, .42], [.10, .20, .20, .13], n=2.5, out=(0, -.3, 1))
    g.add(shell(ip, .045, .13, .4, bead=.034, mat='blue', label='instep', feats=[feat('hatch', .52, .5, .22, .34, .06)] + slots(.52, .17, 2, .08, .03, .14, 'u')))
    for v in (.16, .84):
        g.add(bolt(ip.frame(.80, v, .002), .020))
    # front dampers between midfoot and shank collar
    for q in (-1, 1):
        a, b = v3(cx + q * .30, -.30, .62), v3(cx + q * .20, .12, 1.12)
        g.add(tube([a, lerp(a, b, .55)], .045, 10, 'frame', n=2))
        g.add(spring(lerp(a, b, .12), lerp(a, b, .62), .066, .012, 6, 6, 'steel', 10))
        g.add(tube([lerp(a, b, .5), b], .024, 8, 'chrome', n=2))
    m.put(ob, mir(g, s), bn)
    # toes: hinge, two armoured phalanges over a forged beam, steel claw, sprung rubber pad
    for nm, hx, hy, yaw, L, w in (('toe_1', .43, -.42, 24, 1.18, .30), ('toe_2', .03, -.58, 1, 1.44, .34), ('toe_3', -.38, -.42, -20, 1.10, .29)):
        M = T(cx + hx, hy, .31) @ R('Z', yaw + 180)           # local +Y points along the toe
        K = L * .50                                           # knuckle
        g = Geo()
        g.add(bearing(M @ R('Y', 90), .125, w * 1.55, 'bronze', 'frame', 6))
        g.add(solid(Loft([(0, .0, -.01), (0, K * .55, .02), (0, K, .0)], [(w * .66, .11), (w * .60, .10), (w * .66, .11)], 3.4, x=X), 4, 14, .02, 'frame').xf(M))
        g.add(solid(Loft([(0, K, .0), (0, L * .76, -.04), (0, L * .95, -.11)], [(w * .64, .11), (w * .60, .09), (w * .46, .07)], 3.4, x=X), 4, 14, .02, 'frame').xf(M))
        Kn = M @ T(0, K, .015) @ R('Y', 90)
        g.add(cyl(.088, -w * .98, w * .98, .012, 18, Kn, 'bronze'))
        for e in (-1, 1):
            F = Kn @ (np.eye(4) if e > 0 else R('X', 180)) @ T(0, 0, w * .98)
            g.add(lathe([(.066, 0), (.066, .016), (.05, .024), (.022, .024), (.018, .012), (0, .012)], 14, F, 'frame'))
            g.add(bolt_ring(F @ T(0, 0, .018), .048, 5, .007))
        # armour: rear plate overlaps the front one like a lobster tail
        a1 = Arch([(0, .06, .140), (0, K * .52, .205), (0, K * 1.14, .175)], X, [w * .82, w * 1.06, w * 1.08], [.13, .20, .19], n=2.7, out=Z)
        g.add(shell(Xf(a1, M), .042, .12, .26, bead=.030, mat='ivory' if nm != 'toe_2' else 'cream', label=nm, feats=[feat('hatch', .42, .5, .22, .24, .06)]))
        a2 = Arch([(0, K * .92, .118), (0, L * .72, .085), (0, L * .99, -.055)], X, [w * .98, w * .94, w * .62], [.18, .19, .10], n=2.7, out=Z)
        g.add(shell(Xf(a2, M), .038, .11, .22, bead=.026, mat='ivory', label=nm, feats=slots(.60, .5, 3, .075, .030, .20, 'u')))
        for v in (.17, .83):
            g.add(bolt(Xf(a1, M).frame(.20, v, .002), .018))
        # claw: forged steel, bites the ground ahead of the pad
        g.add(solid(Loft([(0, L * .86, -.055), (0, L * 1.02, -.075), (0, L * 1.13, -.165), (0, L * 1.145, -.300)], [(w * .50, .060), (w * .44, .058), (w * .30, .046), (w * .16, .018)], 2.8, x=X), 7, 12, .010, 'steel').xf(M))
        # pad with cleats
        pad = Loft([(0, -.10, -.185), (0, L * .30, -.185), (0, L * .70, -.190), (0, L * .95, -.205)], [(w * .70, .090), (w * .92, .090), (w * .84, .085), (w * .42, .070)], 3.8, x=X)
        g.add(solid(pad, 7, 16, .02, 'rubber').xf(M))
        for k in range(5):
            g.add(box(w * (1.62 - .12 * k), .07, .07, .012, M @ T(0, L * (.0 + .175 * k), -.275), 'rubber'))
        # spring links from the root to the knuckle
        for e in (-1, 1):
            p0, p1 = xf(M, (e * w * .86, .02, -.035)), xf(M, (e * w * .86, K - .02, -.045))
            g.add(tube([p0, lerp(p0, p1, .58)], .034, 9, 'frame', n=2))
            g.add(tube([lerp(p0, p1, .5), p1], .019, 8, 'chrome', n=2))
        m.put(ob, mir(g, s), f'{nm}_{S_}')
    # heel spur
    g = Geo()
    M = T(cx, .86, .33)
    g.add(bearing(M @ R('Y', 90), .13, .56, 'bronze', 'frame', 6))
    g.add(solid(Loft([(0, 0, 0), (0, .28, -.02), (0, .52, -.12)], [(.21, .12), (.23, .11), (.17, .07)], 3.4, x=X), 4, 14, .02, 'frame').xf(M))
    g.add(solid(Loft([(0, -.14, -.205), (0, .18, -.205), (0, .46, -.205), (0, .62, -.215)], [(.24, .090), (.30, .090), (.27, .090), (.15, .075)], 3.8, x=X), 6, 16, .02, 'rubber').xf(M))
    for k in range(4):
        g.add(box(.50 - .03 * k, .07, .07, .012, M @ T(0, -.06 + .18 * k, -.295), 'rubber'))
    cap = Arch([(0, .07, .155), (0, .32, .145), (0, .56, .0), (0, .70, -.14)], X, [.27, .34, .31, .20], [.15, .22, .19, .08], n=2.6, out=(0, .4, 1))
    g.add(shell(Xf(cap, M), .045, .12, .30, bead=.032, mat='cream', label='heel', feats=slots(.46, .5, 3, .085, .034, .24, 'u')))
    g.add(solid(Loft([(0, .56, -.10), (0, .72, -.13), (0, .80, -.22), (0, .80, -.32)], [(.14, .055), (.13, .05), (.09, .04), (.05, .018)], 2.8, x=X), 6, 12, .010, 'steel').xf(M))
    for v in (.17, .83):
        g.add(bolt(Xf(cap, M).frame(.20, v, .002), .018))
    m.put(ob, mir(g, s), 'heel_' + S_)


def build(m):
    spine(m)
    pelvis(m)
    tail(m)
    for s in (1, -1):
        thigh(m, s)
        skirt(m, s)
        shin(m, s)
        foot(m, s)
        bell(m, s)
