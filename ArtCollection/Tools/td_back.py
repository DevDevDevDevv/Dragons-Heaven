"""what Theodolite carries behind: a parasol of nine leaves on a stalk (it listens to radio and folds shut like a bud), two brass hearing
horns, a gyroscope in open rings under the breech, the generator, a cable drum, and a quiver of three weather rockets"""
from td_common import *


def _line(L_, n=81):
    """centre line and half sizes of a loft, by u"""
    U = np.linspace(0, 1, n)
    P = np.array([(L_.at(u, 0) + L_.at(u, .5)) / 2 for u in U])
    Q = np.array([(np.linalg.norm(L_.at(u, 0) - L_.at(u, .5)) / 2, np.linalg.norm(L_.at(u, .25) - L_.at(u, .75)) / 2) for u in U])
    return (lambda u: np.array([np.interp(u, U, P[:, i]) for i in range(3)])), (lambda u: np.array([np.interp(u, U, Q[:, i]) for i in range(2)]))


def mast(m):
    b = J['dish_mast']
    P = [b + v3(0, 0, .10), b + v3(.01, .03, 1.0), b + v3(.13, .23, 2.15), b + v3(.35, .52, 3.15), DISH - v3(0, 0, .42)]
    L_ = Loft(P, [(.125, .15), (.110, .135), (.092, .110), (.078, .090), (.075, .080)], 2.6, x=X)
    at, half = _line(L_)
    g = solid(L_, 26, 18, .02, 'frame')
    g.add(lathe([(0, .10), (.26, .10), (.28, .13), (.28, .19), (.20, .24), (.17, .34), (.14, .36)], 28, T(*b), 'steel'))
    g.add(bolt_ring(T(b[0], b[1], b[2] + .19), .235, 10, .018))
    for u in (.24, .48, .72):
        p, t = at(u), unit(at(u + .03) - at(u - .03))
        g.add(solid(Loft([p - t * .035, p + t * .035], [tuple(half(u) + .024)] * 2, 2.6, x=X), 2, 20, .008, 'bronze'))
    for i in range(7):                                            # climbing pegs, left and right in turn
        p = at(.10 + .105 * i)
        e = 1 if i % 2 else -1
        g.add(cyl(.013, .08, .25, .003, 8, frame(p, X * e, Z), 'steel'))
        g.add(cyl(.024, .24, .26, .003, 8, frame(p, X * e, Z), 'red'))
    for o, mt in ((-.05, 'hose'), (.05, 'hosered')):
        g.add(tube([at(u) + v3(o, .15 - .06 * u, 0) for u in np.linspace(.04, .97, 8)], .020, 8, mt, rib=.028, collars=[.02, .26, .5, .74, .98]))
    g.add(prism(link2d((0, 0), .13, (0, -.26), .10, 1., 9), .10, .014, fr(DISH - v3(.05, 0, .26), Z, X), 'frame'))
    m.put('Weapons.Parasol_Stalk', g, 'dish_mast')
    # stays from the shoulder of the stalk to the deck
    g = Geo()
    a = at(.50)
    for q in ((1.36, 1.86, 7.76), (.30, 2.36, 7.76), (1.30, .92, 7.76)):
        q = v3(*q)
        d = unit(q - a)
        g.add(cyl(.013, .06, float(np.linalg.norm(q - a)), .003, 8, frame(a, d), 'chrome'))
        g.add(lathe([(.014, -.10), (.026, -.08), (.026, .08), (.014, .10)], 8, frame(q - d * .42, d), 'bronze'))
        g.add(lug(q + v3(0, 0, .03), X, -Z, .04, .05, .02, .05))
    m.put('Weapons.Parasol_Stays', g, 'dish_mast')


def parasol(m):
    g = lathe([(0, -.34), (.09, -.34), (.12, -.30), (.12, -.16), (.17, -.12), (.31, -.09), (.335, -.05), (.335, .05), (.30, .08), (.20, .10), (.17, .16), (.10, .18), (.09, .30, 'bronze'), (.0, .30, 'bronze')], 40, DF, 'frame')
    g.add(bolt_ring(DF @ R('Z', 20) @ T(0, 0, .085), .255, 9, .018))
    for i in range(PETALS):
        G = DF @ R('Z', 360 / PETALS * i)
        for e in (-1, 1):
            g.add(prism(link2d((0, 0), .045, (0, -.10), .055, 1., 6), .020, .004, G @ T(.30, e * .055, 0) @ R('X', 90) @ T(0, 0, -.010), 'steel'))
    g.add(lug(CYL['dish']['b'], X, DISH - CYL['dish']['b'], .05, .08, .022, .16))
    # the feed on three rods, a little cage of lenses looking back at the leaves
    for k in range(3):
        a = 2 * pi * k / 3 + .5
        g.add(cyl(.012, 0, float(np.hypot(.16, .98)), .002, 8, frame(xf(DF, (.20 * cos(a), .20 * sin(a), .08)), DF[:3, :3] @ v3(-.16 * cos(a), -.16 * sin(a), .98), X), 'steel'))
    G = DF @ T(0, 0, 1.10)
    g.add(lathe([(0, -.10), (.05, -.10, 'lens'), (.062, -.09, 'bronze'), (.075, -.02), (.075, .06), (.050, .10), (.026, .12), (.020, .26), (0, .28)], 20, G, 'bronze'))
    g.add(ring(.070, .096, -.02, .02, .004, 20, G, 'red'))
    m.put('Weapons.Parasol_Hub', g, 'dish')
    k = DISH_R
    bowl = lambda r: .03 + .40 * (r / k) ** 2
    for i in range(PETALS):
        G = DF @ R('Z', 360 / PETALS * i)
        rs = (.30, .55, .95, 1.32, k)
        w = (.07, .235, .43, .455, .10)
        P = [xf(G, (r, 0, bowl(r))) for r in rs]
        A = Arch(P, G[:3, :3] @ v3(0, 1, 0), list(w), [.004, .025, .085, .10, .01], n=2.0, out=-G[:3, 2], amax=[60, 72, 78, 74, 50])
        mt = ('green', 'cream', 'green')[i % 3] if i else 'red'
        g = shell(A, .016, .10, .10, bead=.018, mat=mt, mat_in='steel', label=f'petal{i}', feats=slots(.50, .5, 3, .12, .16, .030, 'u'))
        g.add(solid(Loft([A.at(u, .5, .020) for u in (.03, .3, .6, .90)], [(.020, .030), (.018, .028), (.014, .022), (.008, .012)], 3, x=tuple(G[:3, 1])), 14, 8, .004, 'steel'))
        for v in (.24, .76):
            g.add(tube([A.at(.20, .5, .022), A.at(.40, .5 + (v - .5) * .55, .012), A.at(.66, v + (v - .5) * .20, .010)], .010, 6, 'steel'))
        g.add(cyl(.026, -.075, .075, .004, 10, frame(xf(G, (.30, 0, 0)), G[:3, 1], G[:3, 2]), 'bronze'))
        g.add(beam(xf(G, (.30, 0, 0)), A.at(.06, .5, .0), (.03, .022), x=tuple(G[:3, 1]), nu=2, nv=8, cap=.004))
        m.put(f'Weapons.Parasol_Leaf_{i + 1}', g, f'petal_{i + 1}')
    ram(m, CYL, 'dish', 'Weapons.Ram_Parasol_barrel', 'Weapons.Ram_Parasol_rod')


def gyro(m):
    c = J['gyro']
    g = Geo()
    for e in (-1, 1):                                            # stand
        g.add(beam(c + v3(e * .47, 0, -.44), c + v3(e * .44, 0, .03), (.05, .10), (.036, .055), x=X, nu=5, nv=10, cap=.012))
        g.add(cyl(.045, -.05, .05, .008, 14, frame(c + v3(e * .44, 0, 0), X, Z), 'bronze'))
    g.add(box(1.10, .34, .06, .014, T(c[0], c[1], 7.765), 'frame'))
    m.put('Internals.Gyro_Stand', g, 'yaw')
    a = np.linspace(0, 2 * pi, 49)
    g = solid(Loft([c + v3(.375 * cos(t), 0, .375 * sin(t)) for t in a], [(.040, .018)] * 49, 3.4, x=Y), 60, 8, 0, 'steel')
    for e in (-1, 1):
        g.add(cyl(.026, .36, .44, .004, 10, frame(c, X * e, Z), 'chrome'))
        g.add(cyl(.036, .28, .36, .005, 12, frame(c, Z * e, X), 'bronze'))
    m.put('Internals.Gyro_Ring', g, 'gyro_ring')
    F = frame(c, Z, X)
    g = lathe([(0, -.30), (.022, -.30), (.022, -.10), (.075, -.08), (.085, -.035), (.20, -.025), (.215, -.075), (.305, -.075), (.320, -.060), (.320, .060), (.305, .075), (.215, .075), (.20, .025), (.085, .035), (.075, .08), (.022, .10), (.022, .30), (0, .30)], 44, F, 'bronze')
    for k in range(6):
        g.add(lathe([(.034, .02), (.040, .030), (.028, .032), (.026, .0, 'dark'), (0, .0)], 12, F @ R('Z', 60 * k) @ T(.143, 0, 0), 'steel'))
    m.put('Internals.Gyro_Wheel', g, 'gyro_wheel')


def generator(m):
    c = v3(-1.16, 2.0, 8.16)
    L_ = Loft([c + v3(0, -.52, 0), c + v3(0, -.42, 0), c + v3(0, .0, .02), c + v3(0, .36, .0), c + v3(0, .46, 0)], [.24, .33, .37, .34, .27], 2.5, x=X)
    g = solid(L_, 14, 28, .03, 'green')
    for y in (-.30, -.08, .14):
        g.add(solid(Loft([c + v3(0, y - .025, .01), c + v3(0, y + .025, .01)], [.385] * 2, 2.5, x=X), 2, 28, .008, 'steel'))
    g.add(finbox(frame(c + v3(0, .44, 0), Y, X), .46, .44, .14, 9))
    for e in (-1, 1):
        g.add(box(.10, .80, .10, .014, T(c[0] + e * .26, c[1], 7.80), 'frame'))
        g.add(beam((c[0] + e * .26, c[1] - .25, 7.80), (c[0] + e * .24, c[1] - .25, 8.0), (.04, .05), x=X, nu=2, nv=8, cap=.01))
        g.add(beam((c[0] + e * .26, c[1] + .25, 7.80), (c[0] + e * .24, c[1] + .25, 8.0), (.04, .05), x=X, nu=2, nv=8, cap=.01))
    for y in (-.26, .02):                                         # two exhausts bend outboard over the rail
        P = [c + v3(-.20, y, .30), c + v3(-.24, y, .56), c + v3(-.42, y + .02, .74), c + v3(-.66, y + .06, .80)]
        g.add(tube(P, .055, 12, 'steel', collars=[.1, .9]))
        g.add(lathe([(.056, -.02), (.080, .0), (.080, .10), (.066, .10), (.055, .0, 'dark'), (0, .0)], 16, frame(P[-1], P[-1] - P[-2]), 'bronze'))
    g.add(filler(T(*(c + v3(.14, .20, .345))), .07))
    g.add(tube([c + v3(.30, -.30, -.10), c + v3(.46, -.42, -.26), c + v3(.50, -.70, -.36), c + v3(.44, -1.0, -.36)], .032, 8, 'hosered', rib=.042))
    m.put('Internals.Generator', g, 'yaw')
    # cable drum on the other side
    c = v3(1.02, 2.10, 8.12)
    F = frame(c, X, Z)
    g = lathe([(0, -.30), (.09, -.30), (.10, -.26), (.34, -.26), (.36, -.24), (.36, -.21), (.34, -.19), (.16, -.19), (.16, .19), (.34, .19), (.36, .21), (.36, .24), (.34, .26), (.10, .26), (.09, .30), (0, .30)], 40, F, 'red')
    for k in range(9):
        g.add(ring(.15, .275 - .012 * (k % 2), -.175 + .0385 * k, -.140 + .0385 * k, .010, 36, F, 'hose'))
    for e in (-1, 1):
        for k in range(5):
            g.add(lathe([(.044, .262), (.050, .270), (.036, .272), (.034, .24, 'dark'), (0, .24)], 12, F @ (np.eye(4) if e > 0 else R('X', 180)) @ R('Z', 72 * k) @ T(.22, 0, 0), 'steel'))
        g.add(beam(c + v3(e * .33, 0, .0), (c[0] + e * .33, c[1], 7.76), (.03, .06), (.04, .12), x=X, nu=3, nv=8, cap=.01))
    g.add(tube([c + v3(.0, -.24, .10), c + v3(-.06, -.42, -.12), c + v3(-.16, -.56, -.33), c + v3(-.34, -.72, -.36)], .020, 8, 'hose'))
    m.put('Internals.Cable_Drum', g, 'yaw')


def horns(m):
    """two brass trumpets on a forked post, and the box they whisper into"""
    c = v3(-1.30, 1.72, 9.36)
    g = tube([(-1.52, 2.14, 7.76), (-1.55, 2.12, 8.6), (-1.44, 1.94, 9.10), c - v3(0, 0, .06)], .045, 12, 'frame', collars=[.02, .5, .97])
    g.add(ball(c, .11, Z, 'steel', 9, 20))
    m.put('Weapons.Horn_Post', g, 'yaw')
    g = Geo()
    n = 13
    for d, l, r1 in ((unit(v3(-.74, .58, .30)), 1.18, .47), (unit(v3(-.10, .93, .42)), .98, .37)):
        P = [(.040 * (r1 / .040) ** ((i / (n - 1)) ** 1.35), .12 + l * i / (n - 1)) for i in range(n)]
        F = frame(c, d)
        g.add(lathe(P + [(r1 + .020, .12 + l + .010), (r1 + .024, .12 + l + .026), (r1 + .006, .12 + l + .030, 'cream')] + [(max(r - .012, .012), z + .012) for r, z in P[::-1][1:]] + [(0, .16, 'dark')], 40, F, 'bronze'))
        for t in (.30, .62):
            k = int(t * (n - 1))
            g.add(ring(P[k][0] - .004, P[k][0] + .016, P[k][1] - .016, P[k][1] + .016, .004, 30, F, 'steel'))
        g.add(cyl(.055, .02, .16, .008, 16, F, 'frame'))
    g.add(box(.20, .20, .18, .03, frame(c - v3(0, 0, .02), unit(v3(-.4, .75, .3))) @ T(0, 0, -.12), 'green'))
    m.put('Weapons.Hearing_Horns', g, 'yaw')


def quiver(m):
    """three sounding rockets slung behind the deck, noses out"""
    g = Geo()
    for i, x in enumerate((.42, .74, 1.06)):
        d = unit(v3(.12 + .05 * i, .20, 1.))
        F = frame(v3(x, 2.80, 7.10), d, X)
        g.add(lathe([(.0, 0), (.09, 0), (.125, .03), (.135, .08), (.135, 1.52), (.150, 1.54), (.150, 1.62), (.120, 1.62), (.115, 1.0, 'dark'), (0, 1.0, 'dark')], 26, F, 'green' if i != 1 else 'cream'))
        for z in (.22, .80, 1.36):
            g.add(ring(.130, .156, z - .03, z + .03, .006, 26, F, 'steel'))
        g.add(lathe([(.098, 1.40), (.098, 1.70), (.090, 1.72, 'red'), (.070, 1.86), (.036, 1.97), (.010, 2.02), (0, 2.02)], 20, F, 'cream'))
        for z in (.24, 1.34):
            p = xf(F, (0, 0, z))
            g.add(beam(p - v3(0, .08, 0), (p[0], 2.56, p[2] - .03), (.034, .05), x=X, nu=2, nv=8, cap=.008))
    for z, y in ((7.36, 2.58), (8.42, 2.58)):
        g.add(box(1.10, .07, .09, .014, T(.80, y, z), 'frame'))
    for x in (.34, 1.24):
        g.add(box(.07, .07, 1.22, .014, T(x, 2.56, 7.88), 'frame'))
    m.put('Weapons.Rocket_Quiver', g, 'yaw')


def build(m):
    mast(m)
    parasol(m)
    gyro(m)
    generator(m)
    horns(m)
    quiver(m)
