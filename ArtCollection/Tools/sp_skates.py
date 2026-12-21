"""Whimbrel: four lift skates on sprung legs"""
from sp_common import *


def leg_path(k):
    s = np.sign(HIP[k][0])
    h, a = HIP[k], ANK[k]
    if k[0] == 'F':
        return [h, v3(s * .52, h[1] - .08, h[2] + .13), v3(s * .80, h[1] - .20, h[2] + .07), a + v3(0, 0, .02)]
    return [h, v3(s * .68, h[1] + .06, h[2] + .18), v3(s * 1.02, h[1] + .15, h[2] + .12), a + v3(0, 0, .02)]


def skate_surf(k):
    x = ANK[k][0]
    if k[0] == 'F':
        return Loft([(x, -3.00, .56), (x, -2.70, .44), (x, -2.10, .375), (x, -1.45, .380), (x, -.98, .470)], [(.022, .030), (.095, .070), (.150, .105), (.125, .090), (.030, .030)], 2.3, x=X, phase=.25)
    return Loft([(x, .02, .60), (x, .42, .49), (x, 1.20, .420), (x, 2.00, .430), (x, 2.62, .560)], [(.030, .040), (.145, .105), (.205, .145), (.165, .115), (.030, .035)], 2.3, x=X, phase=.25)


def skate(m, k):
    s = int(np.sign(ANK[k][0]))
    S = skate_surf(k)
    F_ = k[0] == 'F'
    lo, hi = (0, .5) if S.at(.5, .5)[2] > S.at(.5, .0)[2] else (.5, 0)       # v of the keel and of the top
    out = .75 if (S.at(.5, .75)[0] - ANK[k][0]) * s > 0 else .25             # v that faces outboard
    if hi == 0:
        print('SKATE seam is on top', k)
    b = 'skate_' + k
    f = [feat('hole', .56, out, .34 if F_ else .46, .115 if F_ else .16, .05, lip=.022), feat('hatch', .345, .5, .20 if F_ else .30, .15 if F_ else .20, .05), feat('groove', .62, 1 - out, .30, .11, .045)]
    f += slots(.80, .5, 4, .050, .020, .10 if F_ else .15, 'u')
    g = shell(S, .026, .085, 0, su=[(.185, .018, .015), (.735, .018, .015)], feats=f, bead=.022, mat={'FL': 'ivory', 'FR': 'ivory', 'RL': 'blue', 'RR': 'red'}[k], closed=True, label='skate_' + k)
    ctr = S.path(np.interp(np.linspace(0, 1, 60), *S.arcs))
    uy = lambda y: float(np.interp(y, ctr[:, 1], np.linspace(0, 1, 60)))
    half = lambda u: abs(S.at(u, .25)[0] - S.at(u, .75)[0]) / 2
    # bronze nose, tail vane
    g.add(lathe([(0, .07), (.020, .055), (.036, .02), (.044 if F_ else .054, -.05), (.040 if F_ else .050, -.06)], 16, frame(ctr[0], ctr[0] - ctr[4]), 'bronze'))
    g.add(lathe([(.044, -.05), (.048 if F_ else .052, -.015), (.040, .012), (.020, .018), (.016, .004, 'dark'), (0, .004)], 16, frame(ctr[-1], ctr[-1] - ctr[-5]), 'bronze'))
    e, h = ctr[-1], .26 if F_ else .40
    A = Arch([e + v3(0, -.16, .02), e + v3(s * .02, -.03, h * .55), e + v3(s * .05, .10, h)], Y, [(.14, .10), (.11, .085), (.06, .05)], [.006, .008, .006], 2.2, out=(s, 0, 0))
    g.add(shell(A, .020, .035, .05, bead=.016, mat='red' if F_ else 'ivory', mat_in='red' if F_ else 'ivory', label='vane_' + k))
    g.add(box(.05, .12, .05, .010, T(*(e + v3(0, -.14, .03))), 'frame'))
    # pumps and bottles behind the window
    mid = S.path(np.array([np.interp(.56, *S.arcs)]))[0]
    for i in range(4 if F_ else 5):
        q = T(mid[0] + s * .035, mid[1] + (i - (1.5 if F_ else 2)) * .078, mid[2] - .045)
        g.add(servo(q, .030, .095, 'steel', 'bronze') if i % 2 else bottle(q, .030, .085, 'red' if i == 0 else 'cream'))
    g.add(box(.07, .34 if F_ else .46, .10, .01, T(mid[0] - s * .035, mid[1], mid[2]), 'dark'))
    # lift plenum along the keel: rubber lip, amber coil, louvres
    us = np.linspace(.12, .88, 9)
    K, W_ = [S.at(u, lo) for u in us], [half(u) for u in us]
    g.add(solid(Loft([p + v3(0, 0, .012) for p in K], [(w * .74, .030) for w in W_], 3.6, x=X), 16, 16, .012, 'rubber'))
    g.add(solid(Loft([p + v3(0, 0, -.022) for p in K[1:-1]], [(w * .52, .012) for w in W_[1:-1]], 3.6, x=X), 12, 14, .006, 'frame'))
    g.add(solid(Loft([p + v3(0, 0, -.034) for p in K[2:-2]], [(w * .24, .008) for w in W_[2:-2]], 3.0, x=X), 10, 12, .004, 'amber'))
    for u in np.linspace(.22, .78, 8 if F_ else 11):
        g.add(box(half(u) * .86, .012, .016, .003, T(*(S.at(u, lo) + v3(0, 0, -.032))), 'steel'))
    # ankle block on top
    a = ANK[k]
    t = S.at(uy(a[1]), hi)
    g.add(solid(Loft([t + v3(0, 0, -.03), a + v3(0, 0, -.005)], [(.060, .115), (.034, .060)], 3.2, x=X), 3, 16, .010, 'frame'))
    g.add(bolt_ring(T(*(t + v3(0, 0, -.004))), .050, 4, .010, phase=.5))
    m.put('Skate_' + k, g, b)

    # ---- leg: two leaves over the knee, bearings, knee plate
    P = leg_path(k)
    h = HIP[k]
    g = Geo()
    w = .052 if F_ else .062
    R_ = [(.052, .020), (.046, .019), (.042, .018), (.038, .018)] if F_ else [(.062, .024), (.056, .022), (.050, .021), (.044, .020)]
    for e_ in (-1, 1):
        g.add(solid(Loft([p + v3(0, e_ * (w + .030 * (1 - i / 3)), 0) for i, p in enumerate(P)], R_, 3.2, x=Z), 14, 10, .008, 'frame'))
        g.add(ring(.030, .062 if F_ else .072, -.018, .018, .005, 18, frame(h + v3(0, e_ * (w + .030), 0), Y), 'bronze'))
        g.add(ring(.020, .046 if F_ else .054, -.016, .016, .005, 16, frame(a + v3(0, e_ * w, .02), Y), 'bronze'))
    g.add(cyl(.020, -w - .035, w + .035, .005, 12, frame(a + v3(0, 0, .02), Y), 'steel'))
    g.add(cyl(.018, -w - .02, w + .02, .004, 12, frame(CYL['damp_' + k]['b'], Y), 'steel'))
    C = Crv(P)
    for q in (.36, .66):
        g.add(cyl(.016, -w - .01, w + .01, .004, 10, frame(C(np.array([C.t[-1] * q]))[0], Y), 'steel'))
    ol = [p + v3(0, 0, z) for p, z in zip(P, (.07, .085, .085, .075))]
    A = Arch([lerp(ol[0], ol[1], .45), ol[1], ol[2], lerp(ol[2], ol[3], .62)], Y, [.075, .105, .110, .070] if F_ else [.095, .135, .140, .090], [.02, .035, .035, .02], 2.4, out=Z)
    g.add(shell(A, .022, .08, .045, bead=.020, mat='red' if F_ else 'ivory', label='knee_' + k, su=[(.30, .016, .014)], feats=slots(.62, .5, 3, .05, .018, .09, 'u')))
    for u in (.14, .86):
        g.add(bolt(A.frame(u, .5, 0), .013))
    m.put('Leg_' + k, g, 'arm_' + k)
    put_cyl(m, 'damp_' + k, 'Leg_' + k)
    for e_, r, mt in ((.10, .016, 'hose'), (-.10, .013, 'hosered')):
        t_ = tube([(s * .22, h[1] + e_ * .7, h[2] + .02), h + v3(s * .06, e_ * 1.1, .10), P[1] + v3(0, e_ * 1.05, .02), P[2] + v3(0, e_ * .95, -.02), a + v3(-s * .02, e_ * .9, -.01), (a[0] - s * .01, a[1] + e_ * .8, t[2] - .02)],
                  r, 8, mt, n=26, collars=[0, 1])
        m.hose('Leg_' + k, t_, [(0, 'body'), (.15, 'body'), (.45, 'arm_' + k), (.85, 'arm_' + k), (1, b)])


def build(m):
    for k in HIP:
        skate(m, k)
