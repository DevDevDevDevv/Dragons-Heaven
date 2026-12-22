"""Theodolite legs: three stilts. Each thigh is a pair of box spars braced like a trestle under one long leaf of armour; the knee is a wheel
with a graduated disc; below it a clamp holds the sliding staff, banded so that its length can be read, on a round snow-shoe with claws.
The leg behind carries the recoil: a heavier one, with a spade"""
from td_common import *


def put(m, n, g, k, bone, obj='Legs.'):
    """a front leg's part goes on twice, mirrored; the hind leg's once"""
    if k == 'f':
        for s in (1, -1):
            m.put(f'{obj}{n}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')
    else:
        m.put(f'{obj}{n}_B', g, f'{bone}_B')


def _plane(o, x, y):
    M = np.eye(4)
    x = unit(x)
    y = unit(y - x * np.dot(x, y))
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), o
    return M


def thigh(m, L):
    k = L.k
    q = 1.0 if k == 'f' else 1.12
    # hip end: a drum on the pin, two box spars out to the knee, a ladder of braces between them
    g = lathe([(.10, -.33 * q), (.20 * q, -.33 * q), (.235 * q, -.29 * q), (.235 * q, .29 * q), (.20 * q, .33 * q), (.10, .33 * q)], 28, frame(L.hip, L.w, L.TH), 'frame')
    for e in (-1, 1):
        F = frame(L.hip + L.w * e * .33 * q, L.w * e, Z)
        g.add(lathe([(.17 * q, 0), (.17 * q, .02), (.12 * q, .035), (.05, .035), (.045, .06), (0, .06)], 22, F, 'bronze'))
        g.add(bolt_ring(F @ T(0, 0, .018), .145 * q, 8, .012))
        g.add(solid(Loft([L.th(.02, 0, e * .235 * q), L.th(.55, .01, e * .235 * q), L.th(L.LT * .55, .02, e * .225 * q), L.th(L.LT - .30, .0, e * .235 * q), L.th(L.LT, 0, e * .235 * q)],
                         [(.062 * q, .150 * q), (.066 * q, .165 * q), (.062 * q, .150 * q), (.060 * q, .130 * q), (.060 * q, .150 * q)], 4., x=tuple(L.KAX)), 18, 12, .02, 'frame'))
        for a in (.62, 1.18, 1.74, 2.30):                         # lightening holes with pressed lips, outer faces
            G = frame(L.th(a, .012, e * (.235 + .060) * q), L.KAX * e, L.TH)
            g.add(lathe([(.082 * q, -.006), (.086 * q, .010), (.066 * q, .012), (.058 * q, -.020, 'dark'), (0, -.020)], 18, G, 'steel'))
    n = 5
    for i in range(n):
        a = .40 + (L.LT - 1.0) * i / (n - 1)
        for f in (-.085, .085):
            g.add(cyl(.026, -.20 * q, .20 * q, .004, 10, frame(L.th(a, f * q), L.KAX, L.TH), 'steel'))
        if i < n - 1:
            e = 1 if i % 2 else -1
            b = a + (L.LT - 1.0) / (n - 1)
            g.add(cyl(.020, 0, float(np.linalg.norm(L.th(b, 0, -e * .19) - L.th(a, 0, e * .19))), .004, 8, frame(L.th(a, 0, e * .19 * q), L.th(b, 0, -e * .19) - L.th(a, 0, e * .19)), 'steel'))
    # knee fork: bearing housings at the end of the spars
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), .20 * q, (0, .52), .13 * q, .95, 7), .10 * q, .014, fr(L.kne + L.KAX * (e * .235 * q - .05 * q), -L.TH, L.KAX), 'frame'))
    for n_ in ('lifta', 'liftb'):
        p, e = CYL[f'{n_}_{k}' + ('_L' if k == 'f' else '')]['b'], 1 if n_[-1] == 'b' else -1
        g.add(lug(p, L.w, L.TF, .075, .13, .035, .16))
    p = CYL[f'kne_{k}' + ('_L' if k == 'f' else '')]['a']
    g.add(cyl(.048, -.25 * q, .25 * q, .008, 14, frame(p, L.KAX, L.TH), 'steel'))
    # conduits run down inside the spars
    for o, mt in ((-.10, 'hose'), (.0, 'hosered'), (.10, 'hose')):
        g.add(tube([L.g(-.30, -.10, o), L.th(.30, .13, o), L.th(1.0, .10, o * 1.3), L.th(2.0, .11, o * 1.3), L.th(L.LT - .34, .16, o * 1.4), L.sh(.10, .24, o * 1.7), L.sh(.52, .20, o * 1.9)], .030, 8, mt, rib=.040))
    put(m, 'Thigh_Frame', g, k, 'thigh')
    # one long leaf over the spars, in two lames; the forward one runs out in a point over the knee
    A = Arch([L.th(.16, .30 * q), L.th(.60, .38 * q), L.th(1.35, .40 * q), L.th(2.15, .37 * q), L.th(L.LT - .10, .40 * q), L.th(L.LT + .34, .30 * q)], L.KAX,
             [.30 * q, .43 * q, .50 * q, .46 * q, .36 * q, .10 * q], [.16, .34 * q, .40 * q, .36 * q, .28 * q, .08], n=[2., 2.05, 2.1, 2.1, 2.05, 2.], out=L.TF, amax=[70, 84, 86, 86, 82, 60])
    U = Offset(Sub(A, (0, .50), (0, 1)), lambda u, v: .012 + .040 * np.asarray(u))
    D = Sub(A, (.44, 1.), (.02, .98))
    mt = 'green' if k == 'f' else 'cream'
    g = shell(U, .045, .14, .10, bead=.038, mat=mt, label=f'tasset{k}', feats=[feat('hatch', .50, .5, .46, .26, .07), feat('groove', .5, .16, .60, .20, .07), feat('groove', .5, .84, .60, .20, .07)] + slots(.86, .5, 4, .075, .13, .030, 'v'))
    for u, v in ((.10, .2), (.10, .8), (.93, .10), (.93, .90), (.93, .30), (.93, .70), (.50, .04), (.50, .96)):
        g.add(bolt(U.frame(u, v, .002), .022))
    g.add(shell(D, .045, .14, .06, bead=.038, mat=mt, label=f'tassetb{k}', feats=[feat('groove', .40, .5, .62, .30, .08)] + slots(.40, .15, 4, .10, .036, .13, 'u') + slots(.40, .85, 4, .10, .036, .13, 'u') + [feat('hatch', .72, .5, .22, .22, .06)]))
    for u, v in ((.20, .05), (.20, .95), (.62, .06), (.62, .94), (.86, .5)):
        g.add(bolt(D.frame(u, v, .002), .022))
    put(m, 'Thigh_Leaf_Armor', g, k, 'thigh')
    g = Geo()
    for a, u in ((.62, .19), (1.45, .44), (2.40, .74)):
        for e in (-1, 1):
            g.add(beam(L.th(a, .13 * q, e * .22 * q), A.at(u, .5 + e * .20, -.07), (.030, .055), x=L.TH, nu=2, nv=8, cap=.008))
    put(m, 'Thigh_Leaf_Struts', g, k, 'thigh')


def shin(m, L):
    k = L.k
    q = 1.0 if k == 'f' else 1.12
    F = frame(L.kne, L.SH, L.SF)
    K = frame(L.kne, L.KAX, L.SH)
    g = lathe([(.10, -.18 * q), (.27 * q, -.18 * q), (.30 * q, -.15 * q), (.30 * q, .15 * q), (.27 * q, .18 * q), (.10, .18 * q)], 34, K, 'steel')
    g.add(cyl(.062, -.36 * q, .36 * q, .010, 18, K, 'chrome'))
    # upper shin: a tapering casting, then the clamp that grips the sliding staff
    g.add(solid(Loft([L.sh(.12), L.sh(.50), L.sh(1.10), L.sh(1.74)], [(.15 * q, .19 * q), (.17 * q, .20 * q), (.15 * q, .165 * q), (.145 * q, .145 * q)], [3.4, 3.2, 2.6, 2.1], x=tuple(L.KAX)), 12, 20, .03, 'frame'))
    P = [(.10, 1.66), (.190 * q, 1.70), (.205 * q, 1.74), (.205 * q, 1.90), (.180 * q, 1.93), (.180 * q, 1.98), (.215 * q, 2.00, 'bronze'), (.215 * q, 2.10), (.185 * q, 2.13, 'frame'), (.170 * q, 2.18), (.10, 2.18)]
    g.add(lathe(P, 26, F, 'frame'))
    for z in (1.82, 2.05):                                         # clamp ears, screws with wing heads
        g.add(box(.15 * q, .13, .10, .016, F @ T(0, -.25 * q, z), 'frame'))
        S_ = frame(xf(F, (0, -.27 * q, z)), L.KAX, L.SH)
        g.add(cyl(.020, -.16, .16, .004, 10, S_, 'steel'))
        g.add(prism(link2d((0, 0), .030, (.11, 0), .022, .8, 5), .022, .005, S_ @ T(0, 0, .150), 'bronze'))
        g.add(prism(link2d((0, 0), .030, (-.11, 0), .022, .8, 5), .022, .005, S_ @ T(0, 0, .150), 'bronze'))
    # the staff: banded red and cream every quarter of a metre, steel at the foot
    P, z, i = [(0, 2.0), (.125 * q, 2.0, 'steel'), (.125 * q, 2.24, 'steel')], 2.24, 0
    while z < L.LS - .50:
        c = 'red' if i % 2 == 0 else 'cream'
        P += [(.128 * q, z + .002, c), (.128 * q, z + .24, c)]
        z, i = z + .24, i + 1
    P += [(.118 * q, z + .01, 'chrome'), (.118 * q, L.LS - .22, 'chrome'), (.155 * q, L.LS - .20, 'frame'), (.165 * q, L.LS - .12), (.14 * q, L.LS - .06), (0, L.LS - .06)]
    g.add(lathe(P, 26, F, 'steel'))
    g.add(ball(L.ank, .155 * q, L.SH, 'chrome', 9, 24))
    # lugs for the knee ram, rack and pawl on the inner side
    p = CYL[f'kne_{k}' + ('_L' if k == 'f' else '')]['b']
    g.add(lug(p, L.KAX, L.SF, .080, .15, .038, .20))
    for i in range(16):
        g.add(box(.05, .035, .030, .006, F @ T(0, -.135 * q, 2.42 + .058 * i), 'steel'))
    for o, mt in ((-.17, 'hose'), (.17, 'hosered')):
        a = o * q
        g.add(tube([L.sh(.52, .20, o * 1.1), L.sh(.95, .07, a * 1.35), L.sh(1.50, .02, a * 1.35), L.sh(2.05, .02, a * 1.5), L.sh(2.75, -.02, a * 1.9), L.sh(3.10, -.02, a * 1.6), L.sh(L.LS - .12, 0, a * .85)], .026, 8, mt, rib=.034, collars=[0, .35, 1]))
    put(m, 'Shin_Frame', g, k, 'shin')
    # knee: a graduated wheel on the outside of the joint and a pointed cap ahead of it
    g = Geo()
    for e in (-1, 1):
        D = frame(L.kne + L.KAX * e * .300 * q, L.KAX * e, L.SH)
        g.add(lathe([(.10, 0), (.31 * q, 0), (.32 * q, .012), (.32 * q, .040), (.30 * q, .052), (.24 * q, .052), (.23 * q, .040, 'frame'), (.13 * q, .040, 'frame'), (.12 * q, .070, 'frame'), (.05, .080, 'frame'), (0, .080, 'frame')], 40, D, 'bronze'))
        for i in range(36):
            g.add(box(.030 if i % 3 else .048, .006, .006, .001, D @ R('Z', 10 * i) @ T(.285 * q if i % 3 else .276 * q, 0, .053), 'dark'))
        g.add(bolt_ring(D @ T(0, 0, .040), .180 * q, 6, .016))
    put(m, 'Knee_Circles', g, k, 'shin')
    B = Arch([L.kne + L.TF * .10 * q + L.h * .16 * q + v3(0, 0, .56 * q), L.kne + L.h * .46 * q + v3(0, 0, .36 * q), L.kne + L.h * .50 * q + v3(0, 0, -.06), L.sh(.58, .36 * q), L.sh(1.12, .31 * q), L.sh(1.66, .27 * q)], L.KAX,
             [.10 * q, .30 * q, .38 * q, .33 * q, .27 * q, .15 * q], [.05, .24 * q, .32 * q, .26 * q, .20 * q, .09], n=[1.9, 2., 2.1, 2.1, 2.1, 2.], out=L.h, amax=[60, 84, 88, 86, 84, 70])
    mt = 'cream' if k == 'f' else 'red'
    V_ = Offset(Sub(B, (0, .50), (0, 1)), lambda u, v: .010 + .036 * np.asarray(u))
    W_ = Sub(B, (.44, 1.), (.03, .97))
    g = shell(V_, .042, .12, .06, bead=.036, mat=mt, label=f'poleyn{k}', feats=[feat('hatch', .58, .5, .30, .26, .07)] + slots(.86, .5, 5, .07, .11, .028, 'v'))
    for v in (.12, .88):
        g.add(bolt(V_.frame(.62, v, .002), .020))
        g.add(bolt(V_.frame(.90, v, .002), .020))
    g.add(shell(W_, .042, .12, .10, bead=.036, mat='green' if k == 'f' else 'cream', label=f'greave{k}', feats=[feat('groove', .48, .5, .50, .20, .07), feat('hatch', .84, .5, .16, .14, .045)] + slots(.44, .20, 3, .10, .034, .10, 'u') + slots(.44, .80, 3, .10, .034, .10, 'u')))
    for u, v in ((.22, .08), (.22, .92), (.74, .10), (.74, .90)):
        g.add(bolt(W_.frame(u, v, .002), .020))
    for a, u in ((.42, .48), (.95, .68), (1.50, .90)):
        for e in (-1, 1):
            g.add(beam(L.sh(a, .10 * q, e * .12 * q), B.at(u, .5 + e * .18, -.06), (.024, .045), x=L.SH, nu=2, nv=8, cap=.006))
    put(m, 'Greave_Armor', g, k, 'shin')


def foot(m, L):
    """a turned dish with three claws under springs, a centre spike, and behind the hind leg a spade for the recoil"""
    k = L.k
    q = 1.0 if k == 'f' else 1.18
    c = L.ank
    F = frame(c * [1, 1, 0], Z, L.h)
    g = lathe([(0, .30), (.16 * q, .30), (.17 * q, .36), (.17 * q, .60), (.21 * q, .64), (.22 * q, .80), (.19 * q, .90), (.165 * q, .92), (.150 * q, .86, 'dark')], 30, F, 'frame')     # socket of the ankle ball
    P = [(0, .10), (.70 * q, .10), (.76 * q, .13), (.77 * q, .17), (.72 * q, .20), (.55 * q, .24), (.40 * q, .33), (.26 * q, .42), (.17 * q, .46)]
    g.add(lathe(P, 44, F, 'steel'))
    g.add(lathe([(0, .02), (.60 * q, .02), (.72 * q, .05), (.73 * q, .115), (0, .115)], 40, F, 'rubber'))
    for i in range(18):
        g.add(box(.17 * q, .050, .045, .010, F @ R('Z', 20 * i + 10) @ T(.58 * q, 0, .022), 'rubber'))
    for i in range(12):
        g.add(prism([(.20 * q, .40), (.66 * q, .185), (.66 * q, .215), (.40 * q, .37), (.22 * q, .50)], .030, .006, F @ R('Z', 30 * i + 15) @ R('X', 90) @ T(0, 0, -.015), 'frame'))
    # rubber boot over the ankle
    P = []
    for i in range(5):
        z = .90 + .048 * i
        P += [((.185 - .008 * i) * q, z), ((.222 - .010 * i) * q, z + .016), ((.222 - .010 * i) * q, z + .030), ((.185 - .008 * i) * q, z + .044)]
    g.add(lathe(P, 24, F, 'rubber'))
    toes = ((0, 1.), (125, .92), (-125, .92)) if k == 'f' else ((0, 1.05), (90, .90), (-90, .90))
    for a, l in toes:
        d = unit(L.h * cos(radians(a)) + L.w * sin(radians(a)))
        n = v3(-d[1], d[0], 0)
        b = c * [1, 1, 0]
        g.add(clevis(b + d * .60 * q + v3(0, 0, .30), n, unit(v3(0, 0, -1) - d * .5), .075, .16, .04, .16))
        g.add(solid(Loft([b + d * .56 * q + v3(0, 0, .30), b + d * .86 * q * l + v3(0, 0, .36), b + d * 1.16 * q * l + v3(0, 0, .22), b + d * 1.34 * q * l + v3(0, 0, .02)], [(.075, .070), (.085, .085), (.070, .070), (.016, .020)], 2.6, x=tuple(n)), 12, 14, .008, 'steel'))
        g.add(cyl(.036, -.13, .13, .006, 12, frame(b + d * .60 * q + v3(0, 0, .30), n, Z), 'bronze'))
        g.add(spring(b + d * .28 * q + v3(0, 0, .56), b + d * .80 * q * l + v3(0, 0, .44), .046, .011, 8, 6, 'steel'))
        g.add(ball(b + d * .28 * q + v3(0, 0, .56), .055, Z, 'frame', 6, 12))
        g.add(ball(b + d * .80 * q * l + v3(0, 0, .44), .050, Z, 'frame', 6, 12))
    if k == 'b':
        d, n, b = L.h, L.w, c * [1, 1, 0]
        S_ = Arch([b + d * .98 + v3(0, 0, .74), b + d * 1.26 + v3(0, 0, .52), b + d * 1.44 + v3(0, 0, .20), b + d * 1.50 + v3(0, 0, -.10)], n, [.34, .60, .72, .62], [.10, .16, .20, .16], n=2.4, out=d)
        g.add(shell(S_, .045, .14, .10, bead=.030, mat='steel', mat_in='steel', label='', feats=slots(.42, .5, 5, .16, .20, .050, 'v')))
        for e in (-1, 1):
            g.add(beam(b + d * .46 + n * e * .16 + v3(0, 0, .46), S_.at(.40, .5 + e * .20, -.05), (.045, .07), x=tuple(n), nu=3, nv=8, cap=.01))
            g.add(beam(b + d * .60 + n * e * .22 + v3(0, 0, .26), S_.at(.70, .5 + e * .24, -.05), (.040, .06), x=tuple(n), nu=3, nv=8, cap=.01))
    put(m, 'Foot_Frame', g, k, 'foot')
    # cap over the claw ahead, and a collar plate
    d, n, b = L.h, L.w, c * [1, 1, 0]
    A = Arch([b + d * .20 * q + v3(0, 0, .66), b + d * .44 * q + v3(0, 0, .62), b + d * .80 * q + v3(0, 0, .50), b + d * 1.06 * q + v3(0, 0, .30)], tuple(n), [.24 * q, .33 * q, .30 * q, .15 * q], [.12, .24, .22, .08], n=2.2, out=(0, 0, 1), amax=[74, 86, 86, 76]) if k == 'f' else None
    if A is not None:
        g = shell(A, .040, .11, .12, bead=.034, mat='cream', label='instep', feats=[feat('groove', .5, .5, .30, .24, .06)] + slots(.80, .5, 3, .07, .09, .026, 'v'))
        for v in (.10, .90):
            g.add(bolt(A.frame(.30, v, .002), .018))
            g.add(bolt(A.frame(.68, v, .002), .018))
        put(m, 'Foot_Instep_Armor', g, k, 'foot')


def build(m):
    for L in LEGS.values():
        k = L.k
        thigh(m, L)
        shin(m, L)
        foot(m, L)
        for n in ('lifta', 'liftb', 'kne'):
            w = {'lifta': 'Lift_a', 'liftb': 'Lift_b', 'kne': 'Knee'}[n]
            for S_ in ('L', 'R') if k == 'f' else ('B',):
                ram(m, CYL, f'{n}_{k}' + (f'_{S_}' if k == 'f' else ''), f'Legs.Ram_{w}_barrel_{S_}', f'Legs.Ram_{w}_rod_{S_}')
