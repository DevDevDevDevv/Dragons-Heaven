"""Thresher hull: core and ribs, six overlapping lames, the ram at the prow, cheeks and tail frame, belly machinery, sensor head"""
from ts_common import *
from ts_legs import tele, _plane

LAMES = [('prow', -3.42, -2.24, [.10, .17, .235], [.90, .83, .765]), ('lame1', -2.44, -1.20, [.255, .275, .270], [.745, .725, .730]), ('lame2', -1.40, -.22, [.255, .225, .205], [.745, .775, .80]),
         ('lame3', -.42, .68, [.205, .200, .205], [.80, .81, .80]), ('lame4', .48, 1.44, [.205, .235, .265], [.80, .765, .735])]


def core(m):
    # ahead of the cabin the hull is solid machinery
    P = [(0, -3.22, 4.11), (0, -2.2, 4.25), (0, -1.1, 4.33), (0, -.90, 4.33)]
    g = solid(Loft(P, [(.92, .92, .56, .50), (1.60, 1.60, .98, 1.20), (1.88, 1.88, 1.10, 1.56), (1.90, 1.90, 1.12, 1.58)], [2.3, 2.4, 2.6, 2.6], x=X, phase=.25), 12, 40, .05, 'frame')
    m.put('Torso.Core', g, 'hull')
    g = shell(Offset(Sub(HULL, (uy(-.94), uy(1.33)), (0, 1)), lambda u, v: -.13 + .115 * np.exp(-(np.minimum(np.asarray(v) % 1., 1 - np.asarray(v) % 1.) / .13) ** 4)), .05, .24, 0, closed=True, bead=0, mat='inner', label='')
    g.add(shell(Offset(Sub(HULL, (uy(1.31), uy(2.96)), (-.310, .310)), lambda u, v: -.13 + .115 * np.exp(-(np.abs(np.asarray(v)) / .13) ** 4)), .05, .22, 0, bead=0, mat='inner', label=''))
    m.put('Torso.Hull_Liner', g, 'hull')
    # ribs and longerons
    g = Geo()
    for y, a in ((-2.62, .24), (-1.02, .5), (.10, .5), (1.16, .5), (2.36, .31)):
        n = 31
        R_ = [HULL.at(uy(y), v % 1., -.045) for v in np.linspace(-a, a, n if a < .5 else n + 1)]
        g.add(solid(Loft(R_, [(.085, .070)] * len(R_), 3.6, x=tuple(Y)), 34, 8, .015, 'frame'))
    for v in (.055, .125, .875, .945):
        R_ = [HULL.at(uy(y), v, -.035) for y in np.linspace(-2.9, 2.86, 17)]
        g.add(solid(Loft(R_, [(.070, .060)] * 17, 3.6, x=tuple(X) if .1 > v or v > .9 else tuple(Z)), 22, 8, .015, 'steel'))
    for y in np.linspace(-2.5, 2.6, 9):
        for s in (-1, 1):
            v = .125 if s < 0 else .875
            g.add(bolt(HULL.frame(uy(y), v, .028), .026))
    m.put('Internals.Hull_Ribs', g, 'hull')


def lames(m):
    F = dict(
        prow=[feat('hatch', .60, .30, .40, .62, .11), feat('groove', .56, .70, .44, .66, .13), feat('hole', .54, .115, .22, .36, .08, lip=.04), feat('hole', .54, .885, .22, .36, .08, lip=.04)] + slots(.84, .5, 7, .10, .20, .042, 'v'),
        lame1=[feat('hatch', .46, .42, .46, .66, .13), feat('groove', .5, .12, .50, .36, .11), feat('groove', .5, .88, .50, .36, .11), feat('hatch', .44, .70, .36, .30, .08)] + slots(.50, .245, 5, .11, .30, .046, 'v'),
        lame2=[feat('groove', .5, .60, .50, .80, .15), feat('hatch', .5, .10, .40, .34, .09), feat('hatch', .5, .90, .40, .34, .09)] + slots(.52, .80, 5, .11, .30, .046, 'v'),
        lame3=[feat('hole', .52, .10, .42, .56, .12, lip=.055), feat('hatch', .5, .48, .44, .56, .12), feat('groove', .5, .70, .46, .50, .12)] + slots(.52, .31, 6, .11, .30, .046, 'v'),
        lame4=[feat('hatch', .44, .22, .36, .40, .09), feat('groove', .5, .42, .40, .50, .11), feat('hatch', .44, .78, .36, .40, .09)] + slots(.48, .61, 5, .11, .26, .044, 'v'))
    M_ = dict(prow='red', lame1='red', lame2='red', lame3='ivory', lame4='red')
    for i, (n, y0, y1, v0, v1) in enumerate(LAMES):
        S_ = tele(HULL, uy(y0), uy(y1), v0, v1, .035, .115)
        g = shell(S_, .085, .19, .10, bead=.060, mat=M_[n], feats=F[n], label=n)
        for v in (.035, .19, .37, .63, .81, .965):
            g.add(bolt(S_.frame(.90, v, .002), .034))
        for v in (.05, .95):
            g.add(bolt(S_.frame(.22, v, .002), .030))
        # pads the next lame slides on
        for v in (.12, .32, .68, .88):
            g.add(box(.20, .16, .07, .012, S_.frame(.84, v, -.115), 'frame'))
        m.put(f'Armor.Hull_{n.capitalize()}', g, 'hull')
    # two plates bolted on over the prow, unlike each other: field repairs that stayed
    for n, u0, u1, v0, v1, mt, f in (('A', -3.24, -2.50, .270, .435, 'ivory', [feat('hatch', .5, .60, .30, .40, .08), feat('hole', .52, .20, .14, .34, .05, lip=.03)]),
                                     ('B', -3.12, -2.44, .590, .700, 'cream', [feat('groove', .5, .5, .34, .36, .08)] + slots(.5, .16, 3, .08, .20, .034, 'v'))):
        S_ = Offset(Sub(HULL, ([uy(u0), uy(u0 - .06), uy(u0)], uy(u1)), (v0, v1)), lambda u, v: .125 + .070 * np.asarray(u))
        g = shell(S_, .060, .15, .16, bead=.042, mat=mt, feats=f, label='patch' + n)
        for u in (.10, .90):
            for v in (.08, .5, .92):
                g.add(bolt(S_.frame(u, v, .002), .030))
        m.put(f'Armor.Prow_Patch_{n}', g, 'hull')
    # after cheeks, either side of the way in
    for s in (1, -1):
        v0, v1 = [.262, .245, .105, .075], [.262, .300, .304, .306]
        if s > 0:
            v0, v1 = [1 - q for q in v1], [1 - q for q in v0]
        C_ = tele(HULL, uy(1.27), uy(2.97), v0, v1, .035, .05)
        g = shell(C_, .080, .17, .06, bead=.055, mat='red' if s < 0 else 'ivory', label='cheek' + sd(s), feats=[feat('hatch', .74, .5, .40, .56, .10)] + slots(.44, .55 if s > 0 else .45, 4, .10, .036, .20, 'u'))
        for v in (.08, .5, .92):
            g.add(bolt(C_.frame(.94, v, .002), .030))
        m.put(f'Armor.Hull_Cheek_{sd(s)}', g, 'hull')
    # belly plate and chin
    B = Offset(Sub(HULL, (uy(-1.24), uy(1.10)), (-.110, .110)), .06)
    g = shell(B, .075, .20, .10, bead=.055, mat='cream', label='belly', feats=[feat('hatch', .28, .5, .60, .70, .12), feat('groove', .70, .5, .70, .80, .14)] + slots(.52, .5, 7, .11, .05, .50, 'u'))
    for u in (.08, .5, .92):
        for v in (.06, .94):
            g.add(bolt(B.frame(u, v, .002), .032))
    m.put('Armor.Belly_Plate', g, 'hull')
    Cn = Offset(Sub(HULL, (uy(-3.36), uy(-2.40)), (-.100, .100)), .045)
    g = shell(Cn, .075, .18, .12, bead=.050, mat='ivory', label='chin', feats=[feat('groove', .5, .5, .44, .70, .12)])
    for v in (.08, .92):
        g.add(bolt(Cn.frame(.5, v, .002), .030))
    m.put('Armor.Chin_Plate', g, 'hull')


def prow(m):
    """the ram: a cast anvil with five blunt teeth, backed by two struts; above it the cable cutter"""
    g = solid(Loft([(0, -3.34, 4.09), (0, -3.52, 4.08), (0, -3.72, 4.05), (0, -3.86, 4.01)], [(.74, .40), (.92, .46), (.90, .42), (.72, .26)], [2.6, 3.0, 3.2, 3.0], x=X), 9, 32, .05, 'steel')
    for i, x in enumerate((-.66, -.33, 0, .33, .66)):
        F = frame((x, -3.80 + .10 * abs(x), 4.02), (x * .22, -1, -.04), Z)
        g.add(lathe([(.150, -.05), (.155, .02), (.130, .05), (.120, .10, 'bronze'), (.105, .22), (.070, .32), (0, .35)], 18, F, 'frame'))
    for x in (-.62, .62):
        for z in (.16, -.20):
            g.add(bolt(frame((x, -3.66, 4.07 + z), (x * .3, -.9, z), Z), .036))
    m.put('Weapons.Ram_Prow', g, 'hull')
    P = [(.10, -2.30, 5.65), (.10, -2.86, 5.69), (.12, -3.42, 5.89), (.14, -3.94, 6.33), (.16, -4.30, 6.93)]
    H_ = Loft(P, [(.10, .34), (.105, .30), (.085, .23), (.060, .15), (.018, .035)], [2.5, 2.3, 2.1, 2.0, 2.0], x=X)
    g = shell(Sub(H_, (.0, 1.), (0, 1)), .03, .11, 0, closed=True, su=[(.36, .024, .02), (.66, .024, .02)], bead=.024, mat='ivory', label='cutter', feats=slots(.18, .27, 3, .09, .034, .20, 'u'))
    g.add(solid(Loft([P[0], (.10, -2.5, 5.66)], [(.10, .30), (.09, .28)], 2.5, x=X), 2, 14, .02, 'dark'))
    # the cutting edge set into its front, and the foot that carries it
    E_ = [H_.at(u, .0, .010) for u in np.linspace(.40, .97, 8)]
    E2 = [H_.at(u, .5, .010) for u in np.linspace(.40, .97, 8)]
    e_ = E_ if E_[3][1] < E2[3][1] else E2
    g.add(solid(Loft(e_, [(.022, .055)] * 7 + [(.012, .02)], 2.2, x=X), 12, 8, .008, 'steel'))
    for y in (-2.40, -2.78):
        g.add(beam((.10, y, 5.45), (.10, y, 5.67), (.17, .12), (.10, .10), x=X, nu=2, nv=12, cap=.02))
        for x in (-.10, .30):
            g.add(bolt(T(x, y, 5.54) @ R('Y', 24 if x > .1 else -24), .026))
    m.put('Armor.Cable_Cutter', g, 'hull')
    # driving lamps in the prow's two openings
    for s in (1, -1):
        S_ = tele(HULL, uy(-3.42), uy(-2.24), [.10, .17, .235], [.90, .83, .765], .035, .115)
        F = S_.frame(.54, .115 if s < 0 else .885, -.17)
        g = box(.26, .40, .05, .012, F @ T(0, 0, -.03), 'dark')
        for y in (-.09, .09):
            g.add(lathe([(.075, -.04), (.085, -.02), (.085, .07), (.072, .085), (.066, .05, 'amber' if s > 0 else 'lens'), (.03, .07, 'amber' if s > 0 else 'lens'), (0, .075, 'amber' if s > 0 else 'lens')], 18, F @ T(0, y, .02), 'steel'))
        m.put(f'Head.Driving_Lamps_{sd(s)}', g, 'hull')


def tail(m):
    """the frame of the way in: a cast ring round the tail, lamps, and the arms that hold the lid's hinge"""
    e = .306
    vs = np.linspace(-e, e, 41)
    A = [HULL.at(uy(2.97), v % 1., -.06) for v in vs]
    B = [CAB.at(1., v % 1.) for v in vs]
    g = shell(Ruled(A, B, (0, 1, 0)), .06, .17, 0, bead=0, mat='frame', mat_in='frame', label='')
    R_ = [HULL.at(uy(2.975), v % 1., -.03) for v in vs]
    g.add(solid(Loft(R_, [(.075, .090)] * 41, 3.6, x=tuple(Y)), 44, 10, .02, 'steel'))
    R_ = [CAB.at(1., v % 1., -.01) + Y * .035 for v in vs]
    g.add(solid(Loft(R_, [(.040, .035)] * 41, 3.6, x=tuple(Y)), 44, 8, .01, 'steel'))
    for v in np.linspace(-e + .02, e - .02, 19):
        p = lerp(HULL.at(uy(2.97), v % 1., -.06), CAB.at(1., v % 1.), .50)
        g.add(bolt(frame(p + Y * .004, Y, Z), .026))
    m.put('Torso.Tail_Frame', g, 'hull')
    g = Geo()
    for s in (1, -1):                                            # tail lamps and a grab iron each side
        p = lerp(HULL.at(uy(2.97), .26 if s < 0 else .74, -.06), CAB.at(1., .26 if s < 0 else .74), .5)
        F = frame(p, Y, Z)
        g.add(lathe([(.075, 0), (.085, .01), (.085, .07), (.070, .085), (.064, .06, 'amber' if s < 0 else 'lens'), (.03, .075, 'amber' if s < 0 else 'lens'), (0, .08, 'amber' if s < 0 else 'lens')], 18, F, 'frame'))
        x = s * .985
        g.add(tube([(x, 2.99, 3.53), (x, 3.09, 3.54), (x, 3.09, 3.75), (x, 2.99, 3.76)], .016, 8, 'red', smooth=False))
    m.put('Torso.Tail_Lamps', g, 'hull')


def machinery(m):
    """what hangs between the legs: a gear train on the right, accumulators and pumps, brake lines to every leg"""
    g = Geo()
    F = _plane((-1.80, .10, 3.53), Y, v3(.0, 0, 1))              # facing outwards on the right
    if F[0, 2] > 0:
        F = _plane((-1.80, .10, 3.53), -Y, v3(0, 0, 1))
    g.add(gearcase(F, (-.40, .02), .27, (.12, -.06), .20, .20))
    g.add(gearcase(F @ T(0, 0, .05), (.12, -.06), .17, (.55, .06), .15, .16))
    g.add(finbox(F @ T(-.02, .42, .02), .92, .30, .16, 9))
    g.add(bottle(F @ T(-.86, -.18, .10) @ R('X', -90) @ R('Y', 0), .10, .56, 'red'))
    g.add(bottle(F @ T(-1.09, -.18, .08) @ R('X', -90), .10, .56, 'cream'))
    m.put('Internals.Gear_Train', g, 'hull')
    g = Geo()
    F = _plane((1.70, .10, 3.39), Y, v3(0, 0, 1))
    if F[0, 2] < 0:
        F = _plane((1.70, .10, 3.39), -Y, v3(0, 0, 1))
    g.add(pump(_plane((1.62, -.62, 3.15), X, Y), .13, .44))
    g.add(pump(_plane((1.62, .74, 3.17), X, Y), .12, .40))
    g.add(junction(F @ T(.0, .02, .06), .46, .34, .14, 'frame', 'blue'))
    g.add(valve(F @ T(.42, .06, .16), .075))
    for x in (.36, -.36):
        g.add(bottle(_plane((x, 1.62, 2.99), X, -Z) @ R('X', 0), .10, .10, 'dark'))
    m.put('Internals.Pumps', g, 'hull')
    g = Geo()
    for s in (1, -1):
        for k, L in LEGS.items():
            a = L.hip * [s, 1, 1]
            y = .55 if k == 'h' else -.75
            for j, (dz, mt) in enumerate(((0, 'hosered'), (-.10, 'hose'), (.10, 'hose'))):
                p = L.g(-.20, -.52 + .04 * j, (-.40 if k == 'h' else .40) * (.8 + .16 * j)) * [s, 1, 1]
                q = v3(s * (1.72 - .06 * j), y, 3.33 + dz)
                g.add(tube([q, lerp(q, p, .35) + v3(s * .10, 0, -.12), lerp(q, p, .72) + v3(s * .10, 0, -.10), p], .038, 8, mt, rib=.044, collars=[0, 1]))
    m.put('Internals.Leg_Hoses', g, 'hull')


def head(m):
    H0, N0 = J['head'], J['neck']
    big = lambda g: g.xf(T(*H0) @ S(1.30, 1.30, 1.30) @ T(*(-H0)))
    c = lambda x, y, z: H0 + v3(x, y, z)
    d = unit(H0 - N0)
    F = frame(N0, d, Z)
    P = []
    for i in range(6):
        z = -.02 + .062 * i
        P += [(.205, z), (.262, z + .018), (.262, z + .036), (.205, z + .054)]
    g = lathe([(.36, -.24), (.36, -.10), (.30, -.06), (.24, -.04)] + [(r, z, 'rubber') for r, z in P] + [(.24, .37, 'frame'), (.24, .43), (0, .43)], 26, F, 'frame')
    g.add(bolt_ring(F @ T(0, 0, -.10), .325, 10, .020))
    g.add(tube([N0 + v3(.26, .06, .10), N0 + v3(.40, -.20, .12), c(.34, .14, .10), c(.24, -.08, .16)], .028, 8, 'hosered', rib=.033, collars=[0, 1]))
    m.put('Head.Neck', g, 'neck')
    # skull: blunt, broad and flat, like a snapping turtle's
    H = Loft([c(0, .16, .02), c(0, -.10, .04), c(0, -.42, .02), c(0, -.72, -.03), c(0, -.90, -.08)], [(.30, .30, .24, .22), (.44, .44, .34, .28), (.47, .47, .33, .28), (.36, .36, .22, .22), (.20, .20, .10, .12)],
             [2.3, 2.5, 2.6, 2.5, 2.3], x=X, phase=.25)
    g = shell(Sub(H, (0, 1.), (0, 1)), .040, .10, 0, closed=True, su=[(.34, .022, .018)], bead=.030, mat='ivory', label='skull',
              feats=[feat('hole', .60, .180, .30, .26, .09, lip=.040), feat('hole', .60, .805, .15, .36, .055, lip=.028), feat('groove', .18, .5, .20, .36, .06)] + slots(.66, .42, 4, .08, .20, .032, 'v') + slots(.66, .58, 4, .08, .20, .032, 'v'))
    for u, v in ((.16, .30), (.16, .70), (.84, .32), (.84, .68), (.42, .5)):
        g.add(bolt(H.frame(u, v, .002), .020))
    m.put('Head.Skull_Armor', big(g), 'head')
    g = solid(Loft([c(0, .10, .02), c(0, -.40, .02), c(0, -.78, -.04)], [(.30, .20), (.38, .22), (.20, .11)], 2.8, x=X), 7, 16, .02, 'dark')
    E = H.frame(.60, .180, -.05)
    g.add(lathe([(.11, -.12), (.155, -.08), (.155, .10), (.135, .13), (.122, .13), (.115, .09, 'lens'), (.07, .115, 'lens'), (0, .125, 'lens')], 26, E, 'frame'))
    g.add(ring(.14, .172, .02, .06, .006, 26, E, 'bronze'))
    E = H.frame(.60, .805, -.05)
    for y in (-.10, .02, .12):
        g.add(lathe([(.055, -.06), (.062, -.04), (.062, .055), (.050, .070), (.046, .045, 'amber'), (0, .055, 'amber')], 16, E @ T(0, y, 0), 'steel'))
    m.put('Head.Sensors', big(g), 'head')
    # brow: a red half-visor over the great eye, and a listening trumpet on the right cheek
    V = Arch([c(-.16, .10, .37), c(-.18, -.22, .43), c(-.18, -.58, .38), c(-.17, -.94, .22)], X, [(.20, .30), (.30, .38), (.30, .36), (.18, .20)], [(.06, .05), (.12, .08), (.12, .08), (.05, .04)], n=2.2, out=(0, 0, 1), amax=[70, 80, 80, 66])
    g = shell(V, .034, .10, .10, bead=.028, mat='red', label='brow', feats=[feat('groove', .5, .5, .40, .24, .07)] + slots(.80, .5, 3, .08, .12, .028, 'v'))
    for x in (-.30, .02):
        g.add(beam(c(x, -.10, .28), c(x, -.10, .42), (.035, .05), x=X, nu=2, nv=8, cap=.008))
        g.add(bolt(T(*c(x, -.10, .475)), .018))
    m.put('Head.Brow_Armor', big(g), 'head')
    g = Geo()
    E = frame(c(-.44, -.04, .02), (-1, .12, .10), Z)
    g.add(lathe([(0, 0), (.095, 0), (.105, .02), (.090, .06), (.060, .10, 'cream'), (.065, .16), (.105, .24), (.150, .29), (.140, .29), (.09, .22, 'dark'), (.03, .14), (0, .14)], 22, E, 'frame'))
    for x, y, h, r in ((.34, .10, .92, .012), (.28, .16, .60, .010)):
        g.add(lathe([(0, 0), (.030, 0), (.034, .05), (.020, .09), (r, .11), (r * .6, h), (0, h + .01)], 8, frame(c(x, y, .24), (.24, .45, 1), Y), 'steel'))
    m.put('Head.Aerials', big(g), 'head')


def build(m):
    core(m)
    lames(m)
    prow(m)
    tail(m)
    machinery(m)
    head(m)
