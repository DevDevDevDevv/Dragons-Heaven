"""Courser's back: one big engine pod on the right, two slim ones stacked on the left, the sickle sail and a six-tube rocket box"""
from cs_common import *

PR, PL = J['nac_r'], J['nac_l']
cyl_def(CYL, 'podR', 'chest', (-.80, .34, 5.98), 'pod_R', tuple(v3(*NR['c']) + NR['d'] * .62 + v3(.16, 0, -.50)), .060, (.80, 1.24), pin=(1, 0, 0), port=(1, 0, 0), ribs=2)
cyl_def(CYL, 'podL', 'chest', (.80, .44, 5.86), 'pod_L', tuple(v3(*NL[1]['c']) + NL[1]['d'] * .50 + v3(-.18, 0, -.26)), .052, (.80, 1.24), pin=(1, 0, 0), port=(-1, 0, 0), ribs=2)


def pod(m, tag, bone, q, body, band, petals=12, holes=True):
    """an engine pod: ringed intake with fan, cowling, hot section and a petalled nozzle. Z of its frame runs aft"""
    r, f, b = q['r'], q['f'], q['b']
    c, d = v3(*q['c']), q['d']
    F = frame(c, d, Z)
    k = r / .56
    big = r > .5
    # intake lip and fan
    g = lathe([(r * .70, -f + .24), (r * .76, -f + .02), (r * .82, -f - .05), (r * .90, -f - .05), (r * .97, -f + .02), (r * 1.0, -f + .12), (r * .94, -f + .13)], 36, F, 'bronze')
    g.add(lathe([(r * .74, -f + .10), (r * .74, -f + .56), (0, -f + .56)], 32, F, 'dark'))
    g.add(lathe([(0, -f + .02), (r * .10, -f + .05), (r * .20, -f + .17), (r * .25, -f + .32), (r * .25, -f + .44)], 24, F, 'red' if big else 'steel'))
    nb = 15 if big else 11
    for i in range(nb):
        w = F @ R('Z', 360 * i / nb) @ T(0, 0, -f + .34)
        g.add(prism([(r * .23, -.075 * k), (r * .72, -.060 * k), (r * .72, .060 * k), (r * .23, .055 * k)], .012, .003, w @ R('X', 52) @ T(0, 0, -.006), 'steel'))
    for i in range(3):
        g.add(box(r * .52, .030, .14, .010, F @ R('Z', 120 * i + 30) @ T(r * .48, 0, -f + .20), 'frame'))
    m.put(f'Internals.Pod_{tag}_Fan', g, bone)
    # cowling
    z1 = b * .46
    C = Loft([c - d * (f - .10), c - d * (f * .55), c, c + d * (z1 * .7), c + d * z1], [r * .98, r * 1.05, r * 1.08, r * 1.0, r * .90], 2.15, x=X, phase=.25)
    out = .25 if c[0] < 0 else .75
    fe = [feat('hatch', .30, out, .56 * k, .44 * k, .10 * k), feat('groove', .30, .5, .60 * k, .30 * k, .09 * k)] + slots(.86, out, 5, .085 * k, .036, .24 * k, 'u') + slots(.86, .5, 5, .085 * k, .036, .24 * k, 'u')
    if holes:
        fe += [feat('hole', .70, out, .44 * k, .46 * k, .12 * k, lip=.034)]
    g = shell(C, .040 * max(k, .75), .13 * max(k, .75), 0, closed=True, su=[(.52, .028, .022)], bead=.036 * max(k, .75), mat=body, label='cowl' + tag, feats=fe)
    for u in (.06, .47, .57, .95):
        for v in np.arange(10) / 10 + .02:
            g.add(bolt(C.frame(u, v, .002), .016 * max(k, .8)))
    m.put(f'Armor.Pod_{tag}_Cowling', g, bone)
    # the machinery that shows between cowling and nozzle, and through the window
    g = lathe([(r * .50, -f + .56), (r * .66, -f + .60), (r * .66, -f * .25), (r * .56, .0), (r * .60, .04), (r * .60, .12), (r * .52, .16, 'steel'), (r * .52, z1 - .06), (r * .74, z1 - .02, 'frame'), (r * .78, z1 + .05), (r * .72, z1 + .12), (r * .66, z1 + .16, 'steel'), (r * .62, b * .66), (r * .70, b * .69, 'bronze'), (r * .70, b * .74), (r * .62, b * .76, 'steel'), (r * .60, b * .80), (r * .46, b * .80, 'dark'), (0, b * .72, 'dark')], 34, F, 'frame')
    g.add(bolt_ring(F @ T(0, 0, z1 + .05), r * .755, 16, .011))
    for i in range(8):
        a = 2 * pi * i / 8
        g.add(tube(xf(F, [(r * .60 * cos(a), r * .60 * sin(a), .10), (r * .70 * cos(a), r * .70 * sin(a), z1 * .5), (r * .70 * cos(a + .2), r * .70 * sin(a + .2), z1 + .2), (r * .68 * cos(a + .3), r * .68 * sin(a + .3), b * .70)]), .016 * max(k, .8), 7, 'bronze' if i % 2 else 'steel'))
    a = np.linspace(0, 2 * pi, 31)
    g.add(tube(xf(F, np.stack([r * .74 * np.cos(a), r * .74 * np.sin(a), np.full(31, b * .60)], 1)), .018, 7, 'steel', smooth=False, caps=False))
    g.add(lathe([(0, b * .72), (r * .20, b * .74), (r * .16, b * .92), (0, b * 1.02)], 20, F, 'dark'))
    m.put(f'Internals.Pod_{tag}_Turbine', g, bone)
    # nozzle: petals with their pull rods
    s_ = sin(pi / petals)
    g = Geo()
    for i in range(petals):
        w = F @ R('Z', 360 * i / petals)
        A = Arch([xf(w, (0, r * .70, b * .75)), xf(w, (0, r * .72, b * .86)), xf(w, (0, r * .62, b * 1.0))], w[:3, 0], [r * .70 * s_ * 1.12, r * .70 * s_ * 1.08, r * .56 * s_], [.012 * k, .012 * k, .010 * k], n=2.2, out=w[:3, 1])
        g.add(shell(A, .016, .07, .05, bead=.014, mat='steel', mat_in='dark'))
        if i % 2 == 0:
            g.add(tube(xf(w, [(0, r * .76, b * .66), (0, r * .82, b * .78), (0, r * .745, b * .90)]), .012 * max(k, .8), 6, 'chrome'))
    g.add(ring(r * .69, r * .76, b * .715, b * .755, .006, 34, F, 'bronze'))
    m.put(f'Internals.Pod_{tag}_Nozzle', g, bone)
    # coloured band as a separate strap with buckles
    g = ring(r * 1.070, r * 1.115, -.03 * k - .02, .03 * k + .02, .006, 40, F, band)
    for a in (20, 140, 260):
        g.add(box(.05, .10 * k, .10 * k, .010, F @ R('Z', a) @ T(r * 1.12, 0, 0), 'steel'))
    m.put(f'Internals.Pod_{tag}_Strap', g, bone)


def pylons(m):
    for s, S_, P in ((-1, 'R', PR), (1, 'L', PL)):
        # fixed side: bearing block on the hull
        F = frame(P, (s, 0, 0), Z)
        g = lathe([(.20, -.36), (.24, -.32), (.24, -.10), (.20, -.06), (.17, -.06), (.16, -.10, 'dark'), (0, -.10)], 26, F, 'frame')
        g.add(bolt_ring(F @ T(0, 0, -.065), .205, 10, .013))
        g.add(solid(Loft([P + v3(-s * .30, 0, 0), P + v3(-s * .52, -.04, -.12), P + v3(-s * .74, -.06, -.34)], [(.24, .19), (.28, .16), (.34, .12)], 3., x=Y), 7, 16, .02, 'frame'))
        q = CYL['pod' + S_]['a']
        g.add(lug(q, X, (0, -.3, -1), .078, .135, .034, .24))
        m.put(f'Torso.Pod_Bearing_{S_}', g, 'chest')
        g = lathe([(0, -.10), (.13, -.10), (.13, .02), (.17, .04), (.17, .12), (.13, .14), (0, .14)], 24, F, 'steel')
        if s < 0:
            c = v3(*NR['c'])
            for t, w in ((-.42, .10), (.38, .10)):
                g.add(beam(P + v3(s * .06, t * .35, 0), c + NR['d'] * t + v3(.46, 0, .02), (.07, .15), (w, .12), x=Z, nu=4, nv=14, cap=.015))
            g.add(solid(Loft([c + NR['d'] * -.62 + v3(.50, 0, 0), c + NR['d'] * .62 + v3(.50, 0, 0)], [(.05, .15)] * 2, 3.4, x=X), 6, 14, .02, 'frame'))
            g.add(gearcase(fr(c + v3(.04, -.30, -.56), -Y, -Z), (0, -.10), .15, (.05, .24), .12, .14))
        else:
            for q in NL:
                c = v3(*q['c'])
                w = q['r']
                for t in (-.30, .30):
                    g.add(beam(P + v3(s * .06, t * .4, 0), c + q['d'] * t + v3(-w * .80, 0, 0), (.055, .12), (.075, .10), x=Z, nu=4, nv=12, cap=.012))
                g.add(solid(Loft([c + q['d'] * -.46 + v3(-w * .92, 0, 0), c + q['d'] * .46 + v3(-w * .92, 0, 0)], [(.04, .11)] * 2, 3.4, x=X), 6, 14, .015, 'frame'))
            a, b_ = v3(*NL[0]['c']), v3(*NL[1]['c'])
            for t in (-.34, .34):
                g.add(beam(a + NL[0]['d'] * t + v3(.02, 0, -NL[0]['r'] * .9), b_ + NL[1]['d'] * t + v3(.0, 0, NL[1]['r'] * .9), (.05, .08), (.05, .08), x=X, nu=3, nv=10, cap=.01, mat='steel'))
        q = CYL['pod' + S_]['b']
        g.add(lug(q, X, (s * .1, 0, 1), .070, .130, .030, .20))
        for o, mt_ in ((-.10, 'hose'), (.10, 'hosered')):
            e = v3(*(NR if s < 0 else NL[0])['c']) + v3(-s * .40, -.40 + o, .16)
            g.add(tube([P + v3(-s * .50, -.10 + o, .01), P + v3(-s * .30, -.26 + o, .24), P + v3(-s * .02, -.36 + o, .30), P + v3(s * .24, -.38 + o, .30), e], .028, 8, mt_, rib=.034, collars=[0, 1]))
        m.put(f'Torso.Pod_Arm_{S_}', g, 'pod_' + S_)
        ram(m, CYL, 'pod' + S_, f'Internals.Ram_pod{S_}_barrel', f'Internals.Ram_pod{S_}_rod')


# ------------------------------------------------------------------ the sail
P0 = J['sail']
SP = [P0 + v3(.26, -.20, -.06), P0 + v3(.44, .10, .62), P0 + v3(.60, .56, 1.44), P0 + v3(.68, 1.22, 2.30), P0 + v3(.66, 2.04, 3.02), P0 + v3(.58, 2.70, 3.38)]
SAIL = Arch(SP, (.0, -1, .45), [(.42, .34), (.62, .56), (.70, .66), (.60, .54), (.34, .28), (.02, .02)], [(.10, .06), (.15, .10), (.17, .12), (.14, .10), (.07, .05), (.006, .006)], n=2.1, out=X)


def sail(m):
    # leading edge and body are separate plates on one spar
    f = [feat('hatch', .17, .60, .34, .40, .09), feat('hole', .40, .52, .44, .24, .10, lip=.036), feat('hole', .58, .53, .38, .19, .08, lip=.030)] + slots(.30, .28, 6, .11, .040, .30, 'u') + slots(.74, .5, 4, .10, .034, .20, 'u')
    A = Sub(SAIL, ([.01, 0, .01], [.985, 1., .985]), (.0, .745))
    g = shell(A, .042, .14, .05, su=[(.49, .030, .024)], bead=.036, mat='ivory', label='sail', feats=f)
    for u, v in ((.05, .10), (.05, .5), (.05, .92), (.26, .05), (.46, .05), (.66, .06), (.84, .12)):
        g.add(bolt(A.frame(u, v, .002), .024))
    m.put('Armor.Sail', g, 'sail')
    E = Offset(Sub(SAIL, ([.05, .03, .05], [.90, .93, .90]), (.765, 1.)), .012)
    g = shell(E, .036, .12, .10, su=[(.36, .026, .02), (.70, .026, .02)], bead=.034, mat='red', label='sailedge', feats=slots(.20, .5, 3, .10, .034, .16, 'u'))
    for u in (.08, .33, .40, .66, .74):
        g.add(bolt(E.frame(u, .22, .002), .020))
    m.put('Armor.Sail_Edge', g, 'sail')
    # spar, ribs and brace wires on the inner face
    g = solid(Loft([p + v3(-.16 + .02 * i, 0, 0) for i, p in enumerate(SP[:-1])], [(.055, .12), (.050, .11), (.045, .09), (.036, .07), (.022, .04)], 3., x=X), 26, 12, .012, 'frame')
    for u in (.08, .22, .34, .50, .64, .78):
        P = SAIL.line([(u, .06), (u, .45), (u, .94)], 9, -.075)
        g.add(solid(Loft(list(P), [(.026, .034)] * len(P), 3.4, x=X), 10, 8, .006, 'steel'))
    for u0, u1 in ((.08, .22), (.22, .34), (.34, .50), (.50, .64), (.64, .78)):
        for a, b_ in ((.12, .86), (.86, .12)):
            g.add(tube([SAIL.at(u0, a, -.10), SAIL.at(u1, b_, -.10)], .009, 5, 'steel', smooth=False))
    F = frame(P0 + v3(.10, .0, .0), X, Z)
    g.add(lathe([(0, -.08), (.12, -.08), (.12, .06), (.16, .08), (.16, .18), (.11, .22), (0, .22)], 24, F, 'steel'))
    g.add(beam(P0 + v3(.20, -.04, -.02), SAIL.at(.10, .30, -.10), (.09, .11), (.06, .06), x=Y, nu=3, nv=12, cap=.012))
    g.add(beam(P0 + v3(.20, .04, .02), SAIL.at(.16, .72, -.10), (.09, .11), (.06, .06), x=Y, nu=3, nv=12, cap=.012))
    m.put('Internals.Sail_Frame', g, 'sail')
    g = lathe([(.17, -.34), (.21, -.30), (.21, .0), (.17, .04), (.14, .04), (.13, .0, 'dark'), (0, .0)], 24, frame(P0, X, Z), 'frame')
    g.add(bolt_ring(frame(P0, X, Z) @ T(0, 0, .035), .175, 8, .012))
    g.add(solid(Loft([P0 + v3(-.24, 0, 0), P0 + v3(-.44, -.10, -.14), P0 + v3(-.62, -.30, -.32)], [(.20, .17), (.22, .15), (.26, .12)], 3., x=Y), 6, 16, .02, 'frame'))
    m.put('Torso.Sail_Bearing', g, 'chest')


def rockets(m):
    """six tubes in a hinged box ahead of the sail's root"""
    C = v3(1.22, -.62, 6.66)
    D = unit(v3(.03, -1, .10))
    F = fr(C, Z, D)                                              # Z ahead, Y up
    g = box(.56, .40, .70, .035, F @ T(0, 0, -.06), 'green')
    for z in (-.30, .18):
        g.add(box(.60, .44, .045, .010, F @ T(0, 0, z), 'steel'))
    for i in range(3):
        for j in range(2):
            N = F @ T(-.175 + .175 * i, -.088 + .176 * j, 0)
            g.add(lathe([(.072, .20), (.080, .24), (.080, .42), (.070, .43), (.066, .40), (.066, .12, 'dark'), (0, .12, 'dark')], 18, N, 'frame'))
            if (i + j) % 4 != 3:
                g.add(lathe([(.052, .10), (.055, .26, 'red'), (.036, .34, 'red'), (.012, .385, 'red'), (0, .39, 'red')], 14, N, 'cream'))
            g.add(lathe([(.060, -.42), (.066, -.46), (.060, -.50), (.045, -.48, 'dark'), (0, -.46, 'dark')], 14, N, 'steel'))
    g.add(tube(xf(F, [(-.20, .22, -.34), (-.10, .30, -.50), (.02, .26, -.62), (.0, .08, -.72)]), .020, 7, 'hose', rib=.025))
    m.put('Weapons.Rocket_Box', g, 'chest')
    g = beam(C + v3(-.05, .02, -.20), (.86, -.36, 6.12), (.10, .14), (.12, .14), x=Y, nu=4, nv=14, cap=.02)
    g.add(beam(C + v3(-.12, .34, -.18), (.78, .10, 6.24), (.05, .07), x=Y, nu=4, nv=10, cap=.01, mat='steel'))
    m.put('Weapons.Rocket_Mount', g, 'chest')


def build(m):
    pod(m, 'Great', 'pod_R', NR, 'cream', 'red', 14)
    pod(m, 'Upper', 'pod_L', NL[0], 'blue', 'cream', 10, False)
    pod(m, 'Lower', 'pod_L', NL[1], 'ivory', 'red', 10, False)
    pylons(m)
    sail(m)
    rockets(m)
