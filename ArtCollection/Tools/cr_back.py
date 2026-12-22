"""Carillon back: three propellant silos like bell-tower petals, two shoulder steles, exhaust tusks"""
from cr_common import *


def silo(m, k, name):
    P = petal(k)
    q = PETALS[k]
    big = k != 'c'
    t = radians(q['tw'])
    f = [feat('hatch', .30, .5, .62 if big else .40, .58 if big else .42, .16), feat('hole', .60, .5, .42 if big else .26, .50 if big else .30, .15, lip=.05)]
    if big:
        f += [feat('groove', .46, .16, .80, .20, .09), feat('groove', .46, .84, .80, .20, .09), feat('hatch', .30, .175, .30, .30, .08)] + slots(.74, .5, 5, .10, .044, .44, 'u')
        f += slots(.66, .93, 5, .10, .044, .30, 'u') + slots(.66, .07, 5, .10, .044, .30, 'u')
    g = shell(P, .070, .18, 0, closed=True, su=[(.145, .040, .034), (.455, .034, .028), (.82, .034, .028)], feats=f, bead=.05, mat=q['mat'], label='silo' + k)
    for u in (.18, .43, .48, .79):
        for v in (.12, .38, .62, .88):
            g.add(bolt(P.frame(u, v, .002), .028))
    m.put(f'Armor.{name}_Shell', g, 'chest')
    # inside the window: propellant charges in a honeycomb
    g = Geo()
    F = P.frame(.60, .5, -.13)
    w = .17 if big else .11
    g.add(box(.54 if big else .34, .60 if big else .36, .02, .005, F @ T(0, 0, -.12), 'dark'))
    for i in range(3):
        for j in range(2):
            g.add(lathe([(0, .02), (.35 * w, .02), (.42 * w, .0), (.42 * w, -.10), (0, -.10)], 14, F @ T((j - .5) * w + (.25 * w if i % 2 else 0), (i - 1) * w * .92, .02), 'bronze' if (i + j) % 2 else 'red'))
    # cup and clamps at the root
    C = Offset(Sub(P, (.0, .135), (0, 1)), .035)
    g.add(shell(C, .06, .16, 0, closed=True, bead=.045, mat='frame', label='cup' + k))
    for v in np.arange(8) / 8 + .06:
        g.add(bolt(C.frame(.70, v, .002), .034))
    # fins on the trailing edge, and a finial of three blades at the tip
    n = 9 if big else 6
    for i in range(n):
        u = .50 + .30 * i / (n - 1)
        for v in (.225, .775) if big else (.0,):
            G = P.frame(u, v, .0)
            g.add(box(.026, .15 - .05 * abs(i / (n - 1) - .3), .075, .006, G @ T(0, 0, .030), 'frame'))
    tip = P.at(.985, .5, 0) * .5 + P.at(.985, .0, 0) * .5
    up = unit(v3(*q['c'][-1]) - v3(*q['c'][-2]))
    x = v3(cos(t), sin(t), 0)
    # a cap casting with three stub fins, the vent's flame deflectors
    r0 = q['r'][-1][0]
    g.add(lathe([(r0 * .9, -.12), (r0 * 1.12, -.08), (r0 * 1.12, -.01), (r0 * .85, .02), (r0 * .55, .10, 'bronze'), (r0 * .60, .13), (r0 * .30, .19), (0, .20)], 20, frame(tip, up, x), 'frame'))
    for a, L in ((-1, .30), (0, .42), (1, .30)) if big else ((0, .24), ):
        b0 = tip + x * a * r0 * .75 + up * .02
        d = unit(up + x * a * .42)
        g.add(solid(Loft([b0 - d * .10, b0 + d * L * .4, b0 + d * L * .8, b0 + d * L], [(.045, .022), (.055, .020), (.036, .014), (.010, .006)], 3., x=x), 7, 10, .004, 'red'))
    m.put(f'Internals.{name}_Works', g, 'chest')
    return P


def silos(m):
    A, B, C = silo(m, 'a', 'Silo_Great'), silo(m, 'b', 'Silo_Second'), silo(m, 'c', 'Silo_Tail')
    g = Geo()
    # stays between the towers and feed trunks down to the rammer
    for a, b, r in ((A.at(.34, .76, .0), B.at(.36, .24, .0), .045), (A.at(.18, .92, .0), C.at(.28, .30, .0), .045), (B.at(.18, .08, .0), C.at(.28, .70, .0), .045)):
        g.add(beam(a, b, (r, r * 1.5), x=Y, nu=5, nv=10, cap=.01, mat='steel'))
        for e in (a, b):
            g.add(ball(e, r * 2.1, (0, 0, 1), 'bronze', 6, 14))
    for x, y in ((-1.00, 1.62), (.86, 1.70), (-.08, 1.96)):
        g.add(beam((x, y - .10, 5.55), (x, y, 5.98), (.24, .20), (.26, .22), x=X, nu=3, nv=14))
        g.add(bolt_ring(T(x, y, 5.96), .28, 8, .022))
    for P, r, mt in (([(-1.05, 2.02, 6.10), (-1.10, 2.46, 5.86), (-1.00, 2.52, 5.40), (-.96, 2.20, 5.00)], .085, 'hose'),
                     ([(.92, 2.04, 6.12), (1.02, 2.56, 6.00), (1.02, 2.62, 5.60)], .075, 'hose'),
                     ([(-.02, 2.70, 5.98), (.08, 2.86, 5.60), (.04, 2.60, 5.20), (-.10, 2.20, 4.90)], .070, 'hosered')):
        g.add(tube(P, r, 10, mt, rib=r * 1.05, collars=[0, 1]))
    m.put('Internals.Silo_Stays', g, 'chest')


def stele(m, s):
    """the tall round-headed boxes on the shoulders: rockets on the right, the engine's intake tower on the left"""
    R_ = s < 0
    if R_:
        n = unit(v3(-.46, -.89, 0))
        c = [(-2.50, .98, 5.40), (-2.60, .98, 5.90), (-2.70, .98, 6.80), (-2.82, 1.02, 7.80), (-2.88, 1.05, 8.36)]
        rr = [(.44, .27), (.62, .38), (.66, .40), (.60, .34), (.30, .17)]
    else:
        n = unit(v3(.52, -.85, 0))
        c = [(2.42, 1.02, 5.36), (2.54, 1.02, 5.84), (2.72, 1.04, 6.56), (2.92, 1.08, 7.24), (3.02, 1.10, 7.56)]
        rr = [(.40, .27), (.58, .38), (.60, .42), (.50, .36), (.24, .18)]
    xx = np.cross(Z, n)
    xx = xx if xx[0] > 0 else -xx
    L = Loft(c, rr, [2.4, 2.6, 2.7, 2.5, 2.2], x=xx, y=-n, phase=.25)
    S_ = sd(s)
    if R_:
        f = [feat('groove', .53, .5, 1.52, .84, .12), feat('hatch', .30, .10, .50, .40, .10), feat('hatch', .30, .90, .50, .40, .10)] + slots(.62, .09, 7, .12, .048, .34, 'u') + slots(.62, .91, 7, .12, .048, .34, 'u')
        g = shell(L, .070, .18, 0, closed=True, su=[(.115, .036, .03), (.88, .034, .028)], feats=f, bead=.05, mat='ivory', label='stele' + S_)
        for u in (.09, .15, .86):
            for v in (.10, .30, .70, .90):
                g.add(bolt(L.frame(u, v, .002), .030))
        m.put(f'Armor.Shoulder_Stele_{S_}', g, 'chest')
        g = Geo()
        for i in range(4):
            for j in range(2):
                F = L.frame(.335 + .130 * i, .5 + (j - .5) * .118, -.03)
                g.add(lathe([(.140, -.05), (.140, .075), (.118, .090), (.112, .055, 'red'), (.055, .085), (.03, .115, 'bronze'), (0, .12)], 22, F, 'frame'))
                g.add(bolt_ring(F @ T(0, 0, .085), .129, 6, .010))
        m.put('Weapons.Rocket_Cells', g, 'chest')
        # reserve canister slung in front on a davit
        a = L.at(.80, .5, .0)
        e = a + n * .52 + v3(0, 0, .06)
        g = beam(a - n * .05, e, (.05, .07), (.04, .05), x=Z, nu=4, nv=10, cap=.012)
        g.add(beam(L.at(.70, .5, 0), a + n * .30 + v3(0, 0, .02), (.03, .035), x=Z, nu=3, nv=8, cap=.01, mat='steel'))
        g.add(cyl(.075, -.03, .03, .01, 16, frame(e, xx, Z), 'bronze'))
        g.add(tube([e + v3(0, 0, -.03), e + v3(0, 0, -.34)], .016, 6, 'steel', smooth=False))
        t = e + v3(0, 0, -.36)
        g.add(tube([t + xx * .16 + v3(0, 0, -.16), t + v3(0, 0, .02), t - xx * .16 + v3(0, 0, -.16)], .016, 6, 'steel', smooth=False))
        C = T(*(t + v3(0, 0, -1.34)))
        g.add(lathe([(0, 0), (.10, 0), (.17, .04), (.19, .08), (.19, .20), (.172, .22, 'cream'), (.172, .50), (.182, .52, 'red'), (.182, .62), (.172, .64, 'cream'), (.172, .98), (.19, 1.0, 'frame'), (.19, 1.12), (.16, 1.17), (.08, 1.20), (0, 1.20)], 24, C, 'frame'))
        m.put('Weapons.Slung_Canister', g, 'chest')
    else:
        f = [feat('hole', .56, .5, .72, .72, .36, lip=.07), feat('groove', .32, .10, .46, .36, .10)] + slots(.66, .09, 6, .12, .048, .32, 'u') + slots(.66, .91, 6, .12, .048, .32, 'u') + slots(.24, .5, 6, .10, .046, .24, 'v')
        g = shell(L, .070, .17, 0, closed=True, su=[(.13, .036, .03)], feats=f, bead=.05, mat='green', label='stele' + S_)
        for u in (.09, .17, .86):
            for v in (.10, .30, .70, .90):
                g.add(bolt(L.frame(u, v, .002), .030))
        m.put(f'Armor.Shoulder_Stele_{S_}', g, 'chest')
        F = L.frame(.56, .5, -.20)
        g = lathe([(.42, -.10), (.42, .06), (.34, .06), (.335, -.06, 'dark'), (0, -.06)], 32, F, 'frame')
        g.add(lathe([(0, .10), (.05, .09), (.095, .05), (.10, -.05)], 20, F, 'bronze'))
        for k_ in range(9):
            g.add(box(.23, .115, .012, .003, F @ R('Z', 40 * k_) @ T(.215, 0, .0) @ R('X', 34), 'steel'))
        for k_ in range(3):
            g.add(beam(xf(F, (.34 * cos(k_ * 2.094), .34 * sin(k_ * 2.094), .09)), xf(F, (0, 0, .10)), (.016, .020), x=n, nu=2, nv=8, cap=.004, mat='frame'))
        g.add(ring(.18, .20, .085, .105, .004, 28, F, 'steel'))
        m.put('Internals.Intake_Fan', g, 'chest')
        # searchlight on a yoke at its top
        a = L.at(.90, .5, -.05)
        e = a + n * .30 + v3(0, 0, .30)
        H = frame(e, n + v3(0, 0, -.12), Z)
        g = lathe([(0, -.20), (.09, -.19), (.16, -.12), (.185, 0), (.20, .10), (.20, .16), (.18, .17), (.17, .13, 'amber'), (.08, .15, 'amber'), (0, .155, 'amber')], 24, H, 'cream')
        for e_ in (-1, 1):
            g.add(beam(e + xx * e_ * .225, a + xx * e_ * .12 + v3(0, 0, .02), (.020, .035), x=xx, nu=3, nv=8, cap=.006, mat='frame'))
            g.add(cyl(.035, 0, .06, .006, 12, frame(e + xx * e_ * .19, xx * e_, Z), 'steel'))
        g.add(cyl(.09, -.04, .06, .01, 18, T(*a), 'frame'))
        m.put('Head.Searchlight', g, 'chest')
    # foot: bracket to the shoulder beam; head: a bolted cap with a lifting eye
    g = Geo()
    t1, up = v3(*c[-1]), unit(v3(*c[-1]) - v3(*c[-2]))
    g.add(solid(Loft([t1 - up * .10, t1 - up * .01, t1 + up * .05, t1 + up * .09], [(rr[-1][0] * .86, rr[-1][1] * .86), (rr[-1][0] * 1.02, rr[-1][1] * 1.02), (rr[-1][0] * .92, rr[-1][1] * .92), (rr[-1][0] * .5, rr[-1][1] * .5)], 2.3, x=xx, y=-n), 7, 24, .02, 'frame'))
    g.add(tube([t1 + up * .07 - xx * .07, t1 + up * .17 - xx * .05, t1 + up * .17 + xx * .05, t1 + up * .07 + xx * .07], .016, 7, 'steel', smooth=False))
    p = v3(*c[0])
    g.add(beam((s * 1.70, .46, 5.82), p + v3(-s * .12, -.04, .34), (.16, .16), (.14, .15), x=Y, nu=5, nv=14))
    g.add(beam((s * 1.62, 1.50, 5.62), p + v3(-s * .10, .10, .26), (.10, .12), (.10, .10), x=Y, nu=5, nv=12))
    g.add(lathe([(.0, -.10), (.20, -.10), (.26, -.05), (.30, .06), (.30, .12)], 24, T(*p), 'frame'))
    m.put(f'Torso.Stele_Bracket_{S_}', g, 'chest')


def tusks(m):
    """exhausts: two horn-shaped stacks at the left rear"""
    g = Geo()
    for pts, r0 in ((((1.40, 1.98, 5.08), (1.74, 2.52, 5.02), (2.22, 2.98, 5.40), (2.52, 3.16, 6.10), (2.58, 3.10, 6.74)), .150), (((1.34, 1.84, 4.72), (1.70, 2.30, 4.52), (2.16, 2.66, 4.74), (2.48, 2.84, 5.28)), .120)):
        n = len(pts)
        rr = [r0 * (1.02 - .34 * i / (n - 1)) for i in range(n)]
        g.add(solid(Loft(list(pts), rr, 2.0, x=(1, -.6, 0)), 22, 20, .01, 'cream'))
        C = Crv(pts)
        tt = C.t[-1]
        for s_, w in ((.14, .05), (.34, .035), (.36, .035), (.58, .035), (.60, .035), (.98, .05)):
            p, d = C(np.array([s_ * tt]))[0], C.d(np.array([s_ * tt]))[0]
            r = r0 * (1.02 - .34 * s_)
            g.add(ring(r * .7, r * 1.16, -w / 2, w / 2, .008, 24, frame(p, d), 'bronze' if s_ < .9 else 'steel'))
        p, d = C(np.array([tt]))[0], C.d(np.array([tt]))[0]
        g.add(lathe([(rr[-1] * 1.05, -.02), (rr[-1] * 1.12, .03), (rr[-1] * .92, .045), (rr[-1] * .86, .012, 'dark'), (0, .012)], 24, frame(p, d), 'steel'))
    g.add(beam((1.30, 1.70, 5.52), (1.96, 2.70, 5.30), (.05, .07), x=Z, nu=4, nv=10, cap=.012, mat='frame'))
    m.put('Internals.Exhaust_Tusks', g, 'chest')


def build(m):
    silos(m)
    stele(m, 1)
    stele(m, -1)
    tusks(m)
