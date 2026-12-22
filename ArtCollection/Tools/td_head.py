"""Theodolite's head is a range finder: one long bar, reaching further to the right than to the left, with a shutter-lidded eye at each end
and a turret of three lenses in the middle. The two eyes look at the same thing from five and a half metres apart"""
from td_common import *

B_ = Loft(BAR, [(.150, .165), (.175, .190), (.215, .235), (.250, .270), (.205, .225), (.150, .165)], 2.3, x=Y)
_U = np.linspace(0, 1, 121)
_P = np.array([B_.at(u, 0) * .5 + B_.at(u, .5) * .5 for u in _U])
_R = np.array([(np.linalg.norm(B_.at(u, 0) - B_.at(u, .5)) / 2, np.linalg.norm(B_.at(u, .25) - B_.at(u, .75)) / 2) for u in _U])
_O = np.argsort(_P[:, 0])
ct = lambda x: np.array([np.interp(x, _P[_O, 0], _P[_O, i]) for i in range(3)])
rr = lambda x: np.array([np.interp(x, _P[_O, 0], _R[_O, i]) for i in range(2)])          # half depth (y), half height (z)


def bar(m):
    g = solid(B_, 30, 26, .03, 'frame')
    for x in (-3.18, -2.35, -1.55, -.62, 1.28, 1.86):
        p, t = ct(x), unit(ct(x + .05) - ct(x - .05))
        r = rr(x) + .022
        g.add(solid(Loft([p - t * .030, p + t * .030], [tuple(r)] * 2, 2.3, x=Y), 2, 26, .008, 'bronze'))
    # traversing drum on the post, bridge under the bar, two raking struts
    c = FIN * [1, 1, 0]
    g.add(lathe([(.0, 10.575), (.20, 10.575), (.23, 10.60), (.23, 10.66), (.17, 10.69), (.17, 10.74), (0, 10.74)], 30, T(*c), 'steel'))
    for i in range(30):
        g.add(box(.022, .024, .050, .004, T(*c) @ R('Z', 12 * i) @ T(.232, 0, 10.63), 'steel'))
    g.add(box(.62, .30, .10, .022, T(c[0], c[1], 10.70), 'frame'))
    for x in (-1.30, 1.50):
        g.add(beam((c[0] + (-.26 if x < 0 else .26), c[1], 10.66), ct(x) - v3(0, 0, .20), (.028, .050), (.022, .036), x=Y, nu=4, nv=8, cap=.008, mat='steel'))
    m.put('Head.Finder_Bar', g, 'finder')
    # wing covers: long leaves along the bar, raised a little so that air passes under
    for i, (x0, x1, mt, f) in enumerate(((-3.10, -1.665, 'cream', [feat('hatch', .30, .5, .34, .24, .07), feat('groove', .70, .5, .50, .24, .07)]),
                                         (-1.545, .16, 'green', [feat('hatch', .66, .5, .40, .28, .08)] + slots(.24, .5, 6, .10, .18, .034, 'u')),
                                         (1.04, 1.92, 'cream', [feat('groove', .5, .5, .44, .24, .07)]))):
        xs = np.linspace(x0, x1, 5)
        k = (.72, 1., 1.06, 1., .72) if i < 2 else (.8, 1., 1.04, .96, .66)
        A = Arch([ct(x) + v3(0, -.02, rr(x)[1] + .055) for x in xs], Y, [((rr(x)[0] + .11) * w, (rr(x)[0] + .06) * w) for x, w in zip(xs, k)],
                 [(.26 * w, .20 * w) for w in k], n=[2.1, 2.2, 2.2, 2.2, 2.1], out=Z, amax=[74, 86, 88, 86, 74])
        g = shell(A, .034, .12, .12, bead=.030, mat=mt, label=f'wing{i}', feats=f)
        for u, v in ((.06, .3), (.06, .7), (.94, .3), (.94, .7), (.5, .06), (.5, .94)):
            g.add(bolt(A.frame(u, v, .002), .018))
        m.put(f'Head.Finder_Cover_{i + 1}_Armor', g, 'finder')
    g = Geo()
    for x in (-2.80, -2.00, -1.40, -.20, 1.20, 1.70):
        for e in (-1, 1):
            p = ct(x)
            g.add(beam(p + v3(0, e * .12, .12), p + v3(0, e * .20, .27), (.040, .018), x=X, nu=2, nv=8, cap=.004))
    # cables stitched along the back of the bar
    for o, mt in ((-.04, 'hose'), (.05, 'hosered')):
        g.add(tube([ct(x) + v3(0, rr(x)[0] + .035, o - (.05 if i % 2 else 0)) for i, x in enumerate(np.linspace(-3.0, .30, 9))], .021, 8, mt, rib=.028, collars=[.02, .25, .5, .75, .98]))
    g.add(tube([ct(.95) + v3(0, .27, 0), ct(1.3) + v3(0, .25, -.05), ct(1.8) + v3(0, .20, .0)], .021, 8, 'hose', rib=.028, collars=[.05, .95]))
    m.put('Head.Finder_Cables', g, 'finder')


def middle(m):
    """lens turret in a hooded casting, and above it a cup anemometer"""
    c = FIN + v3(0, 0, .06)
    g = solid(Loft([c + v3(0, .42, 0), c + v3(0, .30, 0), c + v3(0, -.10, .02), c + v3(0, -.36, .0), c + v3(0, -.44, 0)], [(.26, .24), (.36, .34), (.40, .38), (.36, .34), (.30, .29)], 2.6, x=X), 14, 28, .03, 'frame')
    F = frame(c + v3(0, -.44, 0), -Y, Z)
    g.add(lathe([(.0, .0), (.30, .0), (.315, .015), (.315, .055), (.29, .075), (0, .075)], 40, F, 'steel'))
    for k, r in enumerate((.115, .085, .070)):
        G = F @ R('Z', 120 * k + 90) @ T(.155, 0, .07)
        g.add(lathe([(r * 1.2, 0), (r * 1.25, .02), (r * 1.25, .10), (r * 1.15, .125), (r, .125), (r * .96, .06, 'lens'), (r * .5, .085), (0, .09)], 26, G, 'bronze'))
    g.add(cyl(.035, .07, .12, .006, 12, F, 'steel'))
    for k in range(18):
        g.add(box(.014, .030, .044, .003, F @ R('Z', 20 * k) @ T(.316, 0, .035), 'steel'))
    g.add(junction(fr(c + v3(0, .44, -.02), Z, Y), .34, .30, .10, 'frame', 'blue'))
    m.put('Head.Lens_Turret', g, 'finder')
    H = Arch([c + v3(0, .44, .36), c + v3(0, .10, .47), c + v3(0, -.40, .46), c + v3(0, -.78, .34)], X, [.26, .44, .48, .30], [.10, .30, .34, .12], n=2.3, out=Z, amax=[72, 86, 86, 74])
    g = shell(H, .036, .11, .12, bead=.030, mat='red', label='hood', feats=[feat('groove', .62, .5, .40, .36, .10), feat('hatch', .20, .5, .18, .26, .06)])
    for u, v in ((.10, .25), (.10, .75), (.42, .06), (.42, .94), (.90, .25), (.90, .75)):
        g.add(bolt(H.frame(u, v, .002), .018))
    m.put('Head.Hood_Armor', g, 'finder')
    g = Geo()
    a = c + v3(.26, .30, .30)
    g.add(cyl(.020, 0, .74, .004, 10, T(*a), 'steel'))
    g.add(cyl(.036, .0, .12, .006, 12, T(*a), 'frame'))
    g.add(cyl(.030, .72, .80, .005, 12, T(*a), 'bronze'))
    for k in range(3):
        G = T(*(a + v3(0, 0, .76))) @ R('Z', 120 * k + 20)
        g.add(cyl(.007, .02, .20, .001, 6, G @ R('Y', 90), 'steel'))
        g.add(lathe([(0, -.050), (.030, -.044), (.048, -.022), (.052, .0), (.046, .0), (.026, -.036), (0, -.042)], 14, G @ T(.225, 0, 0) @ R('X', 90), 'red'))
    b = c + v3(-.22, .34, .30)
    g.add(tube([b, b + v3(0, .02, .5), b + v3(-.02, .16, 1.15), b + v3(-.04, .42, 1.75)], .011, 7, 'steel'))
    g.add(lathe([(.034, 0), (.034, .06), (.022, .09), (.022, .14), (0, .14)], 12, T(*b), 'rubber'))
    m.put('Head.Weather_Mast', g, 'finder')


def eye(m, S_, c, s, mt):
    """a hammer head: a drum with the objective ahead, a counterweight and prism box behind, an upper and a lower lid"""
    e = -1 if S_ == 'R' else 1
    p = lambda x, y, z: c + v3(x * e, y, z) * s
    L_ = Loft([p(0, .56, .0), p(0, .40, .0), p(0, .02, .01), p(0, -.46, .0), p(0, -.62, .0)], [.17 * s, .27 * s, .33 * s, .30 * s, .27 * s], 2.25, x=X)
    g = solid(L_, 14, 28, .03, 'frame')
    F = frame(p(0, -.62, 0), -Y, Z)
    g.add(lathe([(.20 * s, -.02), (.275 * s, .0), (.285 * s, .02), (.285 * s, .09), (.265 * s, .12), (.225 * s, .12), (.215 * s, .04, 'dark'), (.205 * s, .02, 'lens'), (.12 * s, .062), (0, .078)], 40, F, 'bronze'))
    g.add(bolt_ring(F, .30 * s, 12, .012))
    for y in (-.36, .30):
        g.add(solid(Loft([p(0, y - .03, 0), p(0, y + .03, 0)], [(.335 * s if y < 0 else .305 * s)] * 2, 2.25, x=X), 2, 28, .008, 'steel'))
    g.add(lathe([(0, 0), (.13 * s, 0), (.15 * s, .02), (.15 * s, .10), (.11 * s, .13), (.05, .13), (.05, .17), (0, .17)], 24, frame(p(0, .56, 0), Y, Z), 'steel'))
    g.add(cyl(.17 * s, .24 * s, .46 * s, .02, 26, frame(c, X * -e, Y), 'steel'))
    g.add(lathe([(.0, .30 * s), (.14 * s, .30 * s), (.16 * s, .33 * s), (.16 * s, .38 * s), (.10 * s, .40 * s), (.05, .44 * s), (0, .44 * s)], 24, frame(c, X * e, Y), 'bronze'))
    m.put(f'Head.Eye_{S_}', g, f'eye_{S_}')
    # lids
    U = Arch([p(0, .52, .30), p(0, .10, .43), p(0, -.52, .42), p(0, -.98, .24)], X, [.24 * s, .38 * s, .42 * s, .26 * s], [.12 * s, .34 * s, .38 * s, .14 * s], n=2.2, out=Z, amax=[74, 88, 90, 78])
    g = shell(U, .034, .10, .12, bead=.030, mat=mt, label='lid' + S_, feats=[feat('hatch', .40, .5, .32 * s, .30 * s, .07), feat('groove', .74, .5, .20 * s, .34 * s, .06)] + slots(.13, .5, 4, .065, .10, .026, 'v'))
    for u, v in ((.10, .2), (.10, .8), (.56, .05), (.56, .95), (.90, .25), (.90, .75)):
        g.add(bolt(U.frame(u, v, .002), .016))
    m.put(f'Head.Eye_Lid_{S_}_Armor', g, f'eye_{S_}')
    D = Arch([p(0, .10, -.42), p(0, -.40, -.42), p(0, -.76, -.28)], X, [.26 * s, .36 * s, .22 * s], [.12 * s, .24 * s, .10 * s], n=2.2, out=-Z, amax=[74, 84, 74])
    g = shell(D, .034, .10, .14, bead=.028, mat='green' if mt != 'green' else 'cream', label='chin' + S_, feats=[feat('groove', .48, .5, .26 * s, .28 * s, .06)])
    m.put(f'Head.Eye_Chin_{S_}_Armor', g, f'eye_{S_}')


def build(m):
    bar(m)
    middle(m)
    eye(m, 'R', EYE_R, 1.10, 'cream')
    eye(m, 'L', EYE_L, .84, 'red')
