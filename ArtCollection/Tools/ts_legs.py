"""Thresher legs: four props. Short thighs that stand straight out of the hull, tall column shins, a cross of stamping pads"""
from ts_common import *


def put(m, name, g, s, bone):
    m.put(f'Legs.{name}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')


def tele(surf, u0, u1, v0, v1, base=0., lift=.10):
    """a lame that stands off more and more towards its lower edge, so that it laps over the next one"""
    return Offset(Sub(surf, (u0, u1), (v0, v1)), lambda u, v: base + lift * np.asarray(u) ** 1.4)


COL = dict(f=dict(p=(('red', 'ivory'), ('red', 'ivory'), ('ivory', 'red')), g=('ivory', 'cream'), k=('blue', 'red'), t=('ivory', 'ivory')),
           h=dict(p=(('ivory', 'red'), ('ivory', 'red'), ('red', 'ivory')), g=('cream', 'ivory'), k=('red', 'green'), t=('ivory', 'cream')))


def hipjoint(m, s, L):
    """socket ring on the hull, ball, and the two cheeks the lift rams push from"""
    q, k = L.q, L.k
    F = frame(L.hip, L.TH, Z)
    g = lathe([(.30 * q, -.46), (.62 * q, -.46), (.66 * q, -.40), (.66 * q, -.20), (.58 * q, -.10), (.50 * q, -.06), (.47 * q, -.14, 'dark'), (.40 * q, -.30), (0, -.30)], 32, F, 'frame')
    g.add(bolt_ring(F @ T(0, 0, -.10), .60 * q, 14, .026))
    for a in range(0, 360, 45):
        g.add(prism([(-.42, .0), (-.24, .0), (-.24, .08), (-.42, .12)], .06, .012, axial(F, a) @ T(0, .63 * q, 0), 'frame', mid=True))
    for i in 'ab':
        c = CYL[f'lift{i}_{k}_L']['a']
        g.add(lug(c, L.w, -L.h + v3(0, 0, .45), .15 * q, .25 * q, .055, .40))
    m.put(f'Legs.Hip_Socket_{k}_{sd(s)}', mir(g, s), 'hull')
    g = ball(L.hip, .47 * q, L.TH, 'bronze', 10, 28)
    g.add(lathe([(.30, .30), (.42, .36), (.42, .46), (.36, .52)], 24, frame(L.hip, L.TH, L.TF) @ S(q, q, 1), 'steel'))
    return g


def thigh(m, s, L):
    q, k = L.q, L.k
    g = hipjoint(m, s, L)
    b = f'thigh_{k}'
    g.add(beam(L.th(.40), L.th(L.LT - .34), (.40 * q, .40 * q), (.42 * q, .38 * q), x=L.KAX, nu=6, nv=22, mid=(.36 * q, .36 * q), cap=.04))
    g.add(clevis(L.kne, L.KAX, -L.TH, .47 * q, .74 * q, .15, .80 * q))
    # ribs over the top and a gusset under it: this is where the whole weight turns the corner
    for o in (-.20, 0, .20):
        g.add(prism([(.44, .30 * q), (.60, .50 * q), (L.LT - .52, .50 * q), (L.LT - .36, .32 * q)], .05, .012, _plane(L.hip + L.KAX * o * q, L.TH, L.TF), 'frame', mid=True))
    for i in 'ab':
        c = CYL[f'lift{i}_{k}_L']['b']
        g.add(lug(c, L.w, L.TF, .15 * q, .25 * q, .055, .28))
        c = CYL[f'kne{i}_{k}_L']['a']
        e = 1 if i == 'b' else -1
        g.add(trunnion(c, c - L.KAX * e * .36 * q, .085 * q))
    for o, mt in ((-.42, 'hose'), (.42, 'hosered')):
        g.add(tube([L.th(.02, .52 * q, o * .8 * q), L.th(.42, .56 * q, o * q), L.th(.88, .52 * q, o * 1.12 * q), L.th(L.LT + .06, .30, o * 1.35 * q), L.sh(.40, .24, o * 1.25 * q)], .046, 9, mt, rib=.054, collars=[0, 1]))
    put(m, f'Thigh_Frame_{k}', g, s, b)
    # knee pin with its two big dished hubs
    g = bearing(frame(L.kne, L.KAX, L.TH), .40 * q, .74 * q + .30, 'bronze', 'frame', 12)
    for e in (-1, 1):
        F = frame(L.kne + L.KAX * e * (.37 * q + .15), L.KAX * e, L.TH)
        mt = COL[k]['k'][0 if s > 0 else 1]
        g.add(lathe([(.50, -.02), (.54, .02), (.54, .085), (.49, .125), (.40, .125), (.375, .09, 'dark'), (.33, .08), (.31, .11, 'bronze'), (.23, .155), (.21, .12, 'dark'), (.15, .12), (.13, .17, 'steel'), (.06, .19), (0, .19)], 34, F @ S(q, q, 1), mt))
        g.add(bolt_ring(F @ T(0, 0, .125), .445 * q, 14, .020))
    put(m, f'Knee_Hubs_{k}', g, s, b)
    for n in ('lifta', 'liftb', 'knea', 'kneb'):
        w = 'Lift' if n[0] == 'l' else 'Knee'
        ram(m, CYL, f'{n}_{k}_{sd(s)}', f'Legs.Ram_{w}_{n[-1]}_{k}_barrel_{sd(s)}', f'Legs.Ram_{w}_{n[-1]}_{k}_rod_{sd(s)}')


def _plane(o, x, y):
    M = np.eye(4)
    x = unit(x)
    y = unit(y - x * np.dot(x, y))
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), o
    return M


def pauldron(m, s, L):
    """the dome over the hip and the knee, three lames deep, hung from the hull on its own hinge"""
    q, k = L.q, L.k
    P = Arch([L.g(-.02, 1.24 * q), L.g(.72, 1.52 * q), L.g(1.42 * q + .02, 1.42 * q), L.g(2.02 * q, .92 * q), L.g(2.36 * q, .14 * q), L.g(2.42 * q, -.62 * q)], L.w,
             [.66 * q, 1.00 * q, 1.14 * q, 1.14 * q, 1.00 * q, .72 * q], [.34 * q, .52 * q, .66 * q, .64 * q, .46 * q, .22 * q],
             n=[2.2, 2.3, 2.35, 2.35, 2.3, 2.2], out=(0, 0, 1), amax=[80, 86, 88, 88, 86, 80], bumps=[(.44, .5, .16, .20, .05)])
    c = 0 if s > 0 else 1
    C3 = COL[k]['p']
    A = tele(P, 0, .36, .02, .98, .06)
    B = tele(P, .31, .67, .0, 1., .03)
    D = tele(P, .62, 1., ([.02, .0, .06]), ([.98, 1., .94]), .0, .04)
    f = [[feat('hatch', .55, .5, .34, .60, .09), feat('groove', .5, .17, .30, .30, .08), feat('groove', .5, .83, .30, .30, .08)],
         [feat('groove', .5, .5, .44, .74, .12), feat('hatch', .52, .20, .34, .36, .09)] + slots(.52, .82, 5, .095, .24, .040, 'v'),
         [feat('hatch', .44, .5, .36, .50, .10)] + slots(.72, .5, 5, .12, .040, .50, 'u')]
    if s < 0:
        f = [[feat('groove', .5, .5, .34, .70, .10), feat('hatch', .52, .16, .28, .30, .07)] + slots(.52, .84, 4, .09, .20, .036, 'v'),
             [feat('hatch', .5, .60, .36, .56, .10), feat('groove', .5, .22, .40, .40, .11), feat('hatch', .52, .88, .26, .22, .06)],
             [feat('groove', .42, .5, .36, .66, .10), feat('hatch', .46, .16, .26, .24, .06), feat('hatch', .46, .84, .26, .24, .06)]]
    for i, (Sf, mt, su) in enumerate(((A, C3[0][c], ()), (B, C3[1][c], ()), (D, C3[2][c], ()))):
        g = shell(Sf, .062, .17, .10, bead=.050, mat=mt, feats=f[i], label=f'pauld{i}_{k}{sd(s)}')
        for v in (.06, .36, .64, .94):
            g.add(bolt(Sf.frame(.88, v, .002), .030))
        for v in (.08, .92):
            g.add(bolt(Sf.frame(.22, v, .002), .026))
        m.put(f'Legs.Pauldron_{"abc"[i]}_{k}_Armor_{sd(s)}', mir(g, s), f'pauldron_{k}_{sd(s)}')
    # ribs that carry the lames, and the hinge
    g = Geo()
    for v in (.16, .5, .84):
        R_ = P.line([(.03, v), (.5, v), (.96, v)], 15, -.10)
        g.add(solid(Loft(list(R_), [(.065, .050)] * len(R_), 3.4, x=tuple(L.w) if v == .5 else (0, 0, 1)), 18, 8, .014, 'frame'))
    for u in (.18, .48, .76):
        R_ = P.line([(u, .07), (u, .5), (u, .93)], 15, -.09)
        g.add(solid(Loft(list(R_), [(.050, .045)] * len(R_), 3.4, x=tuple(L.h)), 18, 8, .012, 'frame'))
    h = L.g(-.04, 1.02 * q)
    for o in (-.42, .42):
        g.add(beam(h + L.w * o * q, P.at(.16, .5 + o * .8, -.10), (.06, .07), (.05, .06), x=L.w, nu=3, nv=8, cap=.012, mat='steel'))
        g.add(cyl(.085, -.07, .07, .012, 16, frame(h + L.w * o * q, L.w, Z), 'bronze'))
    m.put(f'Legs.Pauldron_Ribs_{k}_{sd(s)}', mir(g, s), f'pauldron_{k}_{sd(s)}')
    g = cyl(.045, -.62 * q, .62 * q, .008, 14, frame(h, L.w, Z), 'steel')
    for o in (-.62, -.22, .22, .62):
        g.add(lug(h + L.w * o * q, L.w, v3(0, 0, -1) - L.h * .5, .09, .07, .035, .30))
    m.put(f'Legs.Pauldron_Hinge_{k}_{sd(s)}', mir(g, s), 'hull')


def shin(m, s, L):
    q, k = L.q, L.k
    b = f'shin_{k}'
    g = ring(.24 * q, .47 * q, -.30 * q, .30 * q, .03, 32, frame(L.kne, L.KAX, L.SH), 'steel')
    g.add(beam(L.sh(.32), L.sh(1.30), (.42 * q, .44 * q), (.39 * q, .40 * q), x=L.KAX, nu=7, nv=24, mid=(.38 * q, .40 * q), cap=.05))
    # lower column: an oleo leg, ringed
    F = frame(L.kne, L.SH, L.SF)
    g.add(lathe([(.39 * q, 1.20), (.47 * q, 1.24), (.47 * q, 1.36), (.41 * q, 1.42), (.41 * q, 1.66), (.45 * q, 1.68), (.45 * q, 1.78), (.37 * q, 1.84), (.325 * q, 1.84, 'chrome'), (.325 * q, L.LS - .16), (.38 * q, L.LS - .10, 'frame'), (.38 * q, L.LS + .02), (0, L.LS + .02)], 30, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, 1.22) @ R('X', 180), .44 * q, 12, .020))
    # twin coil shock struts behind the column
    for o in (-.27, .27):
        a, e = L.sh(1.06, -.54 * q, o * q), L.sh(L.LS - .20, -.56 * q, o * q)
        g.add(cyl(.045, .0, float(np.linalg.norm(e - a)), .006, 12, frame(a, e - a), 'chrome'))
        g.add(spring(a + L.SH * .10, e - L.SH * .10, .105 * q, .020, 9, 7, 'steel'))
        for p in (a, e):
            g.add(cyl(.130 * q, -.05, .05, .012, 18, frame(p, L.SH), 'frame'))
            g.add(beam(p, p + L.SF * .36 * q, (.07, .05), (.08, .06), x=L.KAX, nu=2, nv=8, cap=.01))
    for i in 'ab':
        p, e = CYL[f'kne{i}_{k}_L']['b'], 1 if i == 'b' else -1
        g.add(trunnion(p, p - L.KAX * e * .36 * q, .085 * q))
    for o, mt in ((-.36, 'hose'), (.36, 'hosered')):
        g.add(tube([L.sh(.40, .24, o * 1.55 * q), L.sh(.80, .06, o * 1.55 * q), L.sh(1.36, -.12, o * 1.50 * q), L.sh(1.95, -.18, o * 1.35 * q), L.ank + v3(0, 0, .12) - L.h * .34 + L.w * o * .8], .042, 9, mt, rib=.050, collars=[0, 1]))
    for a_ in (.56, .90):
        for e in (-1, 1):
            g.add(lathe([(.115, -.004), (.115, .016), (.092, .024), (.084, -.03, 'dark'), (0, -.03)], 18, frame(L.sh(a_, 0, e * .400 * q), L.KAX * e, L.SH), 'frame'))
    put(m, f'Shin_Frame_{k}', g, s, b)
    # greave: a tall keeled shield on the outer face, in two lames, and a cheek plate on either side
    G = Arch([L.sh(-.16, .52 * q), L.sh(.32, .68 * q), L.sh(.92, .74 * q), L.sh(1.52, .72 * q), L.sh(2.06, .80 * q)], L.KAX, [.46 * q, .72 * q, .74 * q, .66 * q, .62 * q], [.30 * q, .62 * q, .64 * q, .52 * q, .44 * q],
             n=[2.0, 2.05, 2.1, 2.1, 2.1], out=L.SF, amax=[70, 84, 86, 84, 76], bumps=[(.55, .5, .16, .07, .06)])
    mt = COL[k]['g'][0 if s > 0 else 1]
    U = tele(G, 0, .56, .0, 1., .055, .06)
    W_ = Sub(G, (.47, [.96, 1., .96]), (.04, .96))
    g = shell(U, .070, .17, .12, bead=.052, mat=mt, su=[(.40, .032, .028)], label=f'greave{k}{sd(s)}', feats=[feat('hatch', .64, .32 if s > 0 else .68, .44, .30, .10), feat('groove', .66, .70 if s > 0 else .30, .44, .32, .10)] + slots(.20, .5, 4, .09, .30, .040, 'v'))
    for u, v in ((.08, .24), (.08, .76), (.90, .10), (.90, .90), (.90, .5), (.46, .06), (.46, .94)):
        g.add(bolt(U.frame(u, v, .002), .030))
    g.add(shell(W_, .060, .17, .12, bead=.048, mat='red' if (s > 0) == (k == 'h') else mt, label=f'greaveb{k}{sd(s)}', feats=[feat('groove', .60, .5, .50, .50, .12)] + slots(.60, .20, 4, .10, .22, .038, 'u') + slots(.60, .80, 4, .10, .22, .038, 'u')))
    for u, v in ((.30, .08), (.30, .92), (.88, .14), (.88, .86)):
        g.add(bolt(W_.frame(u, v, .002), .028))
    put(m, f'Greave_{k}_Armor', g, s, b)
    g = Geo()
    for a_, u in ((.42, .30), (.92, .55), (1.30, .74)):
        for v in (.20, .80):
            g.add(beam(L.sh(a_, .10, (v - .5) * .7 * q), G.at(u, v, -.10), (.055, .06), x=L.SH, nu=2, nv=8, cap=.01))
    put(m, f'Greave_Hangers_{k}', g, s, b)


def foot(m, s, L):
    """four pads on a cross-shaped casting, each braced to the ankle"""
    q, k = L.q, L.k
    b = f'foot_{k}'
    c = L.ank
    z0 = c[2]
    P = []
    for i in range(6):
        z = -.06 + .052 * i
        P += [((.40 - .010 * i) * q, z), ((.47 - .012 * i) * q, z + .015), ((.47 - .012 * i) * q, z + .030), ((.40 - .010 * i) * q, z + .045)]
    F = frame(c, Z, L.h)
    g = lathe([(.33 * q, -.09)] + P + [(.33 * q, .26)], 28, F, 'rubber')
    g.add(lathe([(0, -.34), (.62 * q, -.34), (.66 * q, -.28), (.62 * q, -.16), (.50 * q, -.06), (.36 * q, -.04), (0, -.04)], 32, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, -.105), .55 * q, 12, .024))
    toes = []
    for j, (a, l) in enumerate(((0, 1.22), (90, 1.12), (180, 1.04), (270, 1.12))):
        d = unit(L.h * cos(radians(a)) + L.w * sin(radians(a)))
        n = v3(-d[1], d[0], 0)
        l *= q
        g.add(solid(Loft([c * [1, 1, 0] + d * .22 + v3(0, 0, .30), c * [1, 1, 0] + d * .62 * q + v3(0, 0, .25), c * [1, 1, 0] + d * l + v3(0, 0, .16)], [(.26 * q, .16), (.30 * q, .15), (.26 * q, .09)], 3.6, x=tuple(n), y=(0, 0, 1)), 6, 16, .03, 'frame'))
        # brace from the ankle ring down to the pad
        e = c * [1, 1, 0] + d * .70 * q + v3(0, 0, .40)
        for o in (-.13, .13):
            g.add(beam(c + d * .44 * q + n * o * q + v3(0, 0, -.12), e + n * o * q, (.045, .05), x=tuple(n), nu=2, nv=8, cap=.01, mat='steel'))
        g.add(cyl(.06, -.20 * q, .20 * q, .01, 14, frame(e, n, Z), 'bronze'))
        # sole: rubber shoe with cleats
        g.add(solid(Loft([c * [1, 1, 0] + d * .16 + v3(0, 0, .085), c * [1, 1, 0] + d * .66 * q + v3(0, 0, .085), c * [1, 1, 0] + d * (l + .02) + v3(0, 0, .085)], [(.25 * q, .055), (.33 * q, .055), (.29 * q, .050)], 4, x=tuple(n), y=(0, 0, 1)), 5, 16, .015, 'rubber'))
        for t in (.40, .62, .84, 1.04):
            if t * q < l - .02:
                g.add(box(.09, .58 * q, .06, .012, _plane(c * [1, 1, 0] + d * t * q + v3(0, 0, .030), d, n), 'steel'))
        toes.append((d, n, l))
    put(m, f'Foot_Frame_{k}', g, s, b)
    g = Geo()
    for j, (d, n, l) in enumerate(toes):
        w = 1.0 if j == 0 else .92
        A = Arch([c * [1, 1, 0] + d * (.80 * q) + v3(0, 0, .47), c * [1, 1, 0] + d * (.94 * q) + v3(0, 0, .46), c * [1, 1, 0] + d * (l + .06) + v3(0, 0, .32), c * [1, 1, 0] + d * (l + .24) + v3(0, 0, .08)], tuple(n), [.27 * q * w, .36 * q * w, .37 * q * w, .26 * q * w], [.17, .32, .27, .07], n=2.3, out=(0, 0, 1), amax=[70, 88, 88, 80])
        mt = COL[k]['t'][0 if s > 0 else 1] if j != 1 else ('red' if s > 0 else 'blue')
        g.add(shell(A, .055, .13, .14, bead=.044, mat=mt, label=f'toe{j}_{k}{sd(s)}', feats=[feat('hatch', .46, .5, .26, .32, .07)] if j % 2 == 0 else [feat('groove', .5, .5, .34, .36, .08)]))
        for v in (.12, .88):
            g.add(bolt(A.frame(.30, v, .002), .024))
            g.add(bolt(A.frame(.74, v, .002), .024))
    put(m, f'Foot_{k}_Armor', g, s, b)


def build(m):
    for s in (1, -1):
        for k in 'fh':
            L = LEGS[k]
            thigh(m, s, L)
            pauldron(m, s, L)
            shin(m, s, L)
            foot(m, s, L)
