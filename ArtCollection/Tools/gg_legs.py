"""Gallowglass legs: squat and wide, knees forward, cloven hooves and a sprung heel spur"""
from gg_common import *

LT, LS, LFT = np.linalg.norm(KNE - HIP), np.linalg.norm(ANK - KNE), np.linalg.norm(BALL - ANK)
HOOF = {'in': BALL + v3(-.25, -.02, 0), 'out': BALL + v3(.25, -.02, 0)}
HTIP = {'in': v3(BALL[0] - .36, -1.26, .035), 'out': v3(BALL[0] + .38, -1.22, .035)}
SPUR0, SPUR1 = ANK + v3(0, .16, -.10), v3(ANK[0] + .04, 1.12, .07)


def leg(m, s):
    S = sd(s)
    M_ = (lambda g: mir(g, s))
    # ---- hip socket on the pelvis
    g = lathe([(.30, -.30), (.40, -.26), (.44, -.12), (.44, .0), (.40, .04), (.365, .02), (.35, -.06)], 24, frame(HIP, X, Z), 'frame')
    g.add(ring(.42, .465, -.13, -.04, .01, 24, frame(HIP, X, Z), 'bronze'))
    # the swing motor that turns the ball, on the back of the socket, with its two lines
    dn = unit(v3(0, .62, .78))
    Fd = frame(HIP + X * -.16 + dn * .40, dn, X)
    g.add(lathe([(.17, 0), (.17, .24), (.15, .28), (.07, .31), (0, .31)], 16, Fd, 'frame'))
    for z in (.07, .115, .16, .205):
        g.add(ring(.17, .205, z - .012, z + .012, .004, 16, Fd, 'steel'))
    g.add(bolt_ring(Fd @ T(0, 0, .29), .11, 6, .014))
    for e in (-1, 1):
        p0 = HIP + X * (-.16 + e * .07) + dn * .62
        g.add(tube([p0, p0 + dn * .10 + X * -.10, v3(.74 + e * .05, .86, 3.86), v3(.66 + e * .05, .80, 3.74)], .026, 7, 'hose' if e > 0 else 'hosered', rib=.03, collars=[0, 1]))
    m.put('Pelvis', M_(g), 'pelvis')
    # ---- thigh
    g = ball(HIP, .345, TH, 'bronze', 9, 22)
    g.add(lathe([(.22, .25), (.29, .32), (.29, .42), (.25, .48)], 18, frame(HIP, TH, TF), 'steel'))
    g.add(beam(th(.36), th(LT - .34), (.24, .27), (.21, .24), x=TF, nu=7, nv=16))
    g.add(clevis(KNE, KAX, -TH, .33, .44, .09, .74))           # the knee's pin lies square to the plane the leg folds in
    g.add(bearing(frame(KNE, KAX, TH), .30, .66, 'bronze', 'frame', 8))
    q = CYL['kne_L']                                       # the knee ram rides a trunnion on the thigh's outer face
    g.add(trunnion(q['a'], q['a'] - KAX * (KLAT - .20), q['r']))
    cu = Arch([th(.22, .40, .04), th(.80, .50, .06), th(1.42, .46, .05)], X, [.34, .46, .36], [.18, .28, .20], n=2.4, out=TF)
    g.add(shell(cu, .05, .13, .50, su=[(.55, .026, .022)], bead=.038, mat='cream' if s > 0 else 'blue', label='cuisse' + S, feats=[feat('hatch', .30, .5, .20, .28, .05)] + slots(.78, .5, 3, .08, .034, .24, 'u')))
    for u, v in ((.08, .2), (.08, .8), (.92, .2), (.92, .8)):
        g.add(bolt(cu.frame(u, v, .002), .024))
    for a in (.55, 1.15):
        g.add(beam(th(a, .22, .05), cu.at((a - .22) / 1.2, .5, -.05), (.05, .08), x=TH, nu=2, nv=8, cap=.01, mat='steel'))
    g.add(junction(frame(th(.95, 0, -.26), -X, TH), .22, .24, .08, cover='green' if s > 0 else 'blue'))
    m.put('Thigh_' + S, M_(g), 'thigh_' + S)
    # ---- shin
    g = ring(.16, .36, -.20, .20, .025, 24, frame(KNE, KAX, SH), 'steel')
    g.add(beam(sh(.24), sh(LS - .26), (.23, .26), (.20, .22), x=SF, nu=7, nv=16))
    g.add(clevis(ANK, X, -SH, .27, .36, .075, .56))
    g.add(bearing(frame(ANK, X, SH), .225, .54, 'bronze', 'frame', 7))
    q = CYL['kne_L']
    g.add(trunnion(q['b'], q['b'] - KAX * (KLAT - .19), q['r']))
    q = CYL['ach_L']                                       # the Achilles ram hangs from the back of the shin
    g.add(lug(q['a'], X, sh(.85) - q['a'], q['r'] * 1.15, q['r'] * 1.9, .045, .24))
    # poleyn: a round cap over the knee
    Fk = frame(KNE + v3(0, -.40, .04), (0, -1, .12), X)
    g.add(lathe([(0, .10), (.12, .095), (.24, .06), (.31, .0), (.33, -.05), (.30, -.09), (.26, -.07)], 22, Fk, 'red' if s > 0 else 'ivory'))
    g.add(bolt(Fk @ T(0, 0, .10), .04))
    g.add(beam(KNE + v3(0, -.30, .0), KNE + v3(0, -.10, -.16), (.10, .08), x=X, nu=2, nv=8, cap=.01))
    gv = Arch([sh(.34, .33), sh(.80, .38), sh(1.30, .31)], X, [.27, .34, .24], [.12, .19, .12], n=2.4, out=SF)
    g.add(shell(gv, .045, .12, .50, bead=.034, mat='ivory', label='greave' + S, feats=slots(.30, .5, 3, .075, .030, .22, 'u') + [feat('groove', .70, .5, .22, .22, .05)]))
    for a in (.50, 1.12):
        g.add(beam(sh(a, .22), gv.at((a - .34) / .96, .5, -.045), (.05, .07), x=SH, nu=2, nv=8, cap=.01, mat='steel'))
    g.add(valve(frame(sh(.74, -.05, -.24), -X), .06))
    m.put('Shin_' + S, M_(g), 'shin_' + S)
    # ---- foot: metatarsal beam down to the axle the hooves hang on
    g = ring(.12, .27, -.16, .16, .02, 22, frame(ANK, X, FT), 'steel')
    g.add(beam(ANK + FT * .18, BALL - FT * .04, (.19, .20), (.26, .17), x=X, n=3.2, nu=6, nv=16))
    g.add(cyl(.125, -.52, .52, .02, 16, frame(BALL, X, Z), 'steel'))
    for e in (-.52, .52):
        g.add(cyl(.16, -.04, .04, .012, 16, frame(BALL + X * e, X, Z), 'bronze'))
    g.add(horn(ANK, HORN, .20, .11, .185))                 # heel horn: the lever the Achilles ram works the foot by
    ins = Arch([ANK + FT * .30 + v3(0, -.16, .20), ANK + FT * .68 + v3(0, -.17, .21), BALL + v3(0, -.20, .22)], X, [.20, .27, .33], [.08, .12, .12], n=2.4, out=(0, -.6, .8))
    g.add(shell(ins, .04, .11, .45, bead=.030, mat='ivory', label='instep' + S, feats=slots(.52, .5, 2, .07, .028, .20, 'u')))
    g.add(clevis(SPUR0, X, v3(0, -.3, .5), .11, .16, .04, .24))
    m.put('Foot_' + S, M_(g), 'foot_' + S)
    # ---- cloven hoof: two toes on the axle
    for k in ('in', 'out'):
        P, E = HOOF[k], HTIP[k]
        d = E - P
        g = ring(.125, .21, -.17, .17, .02, 18, frame(P, X, Z), 'frame')
        g.add(solid(Loft([P + d * .04, P + d * .34, P + d * .68, E], [(.20, .20, .15, .285), (.23, .23, .15, .205), (.20, .20, .12, .11), (.09, .09, .04, .030)], 2.7, x=X), 9, 16, .02, 'frame'))
        g.add(box(.34, .50, .05, .012, T(P[0] + d[0] * .40, P[1] + d[1] * .42, .025), 'dark'))
        hp = Arch([P + d * .16 + v3(0, 0, .205), P + d * .50 + v3(0, 0, .19), P + d * .84 + v3(0, 0, .135)], X, [.18, .21, .14], [.06, .075, .05], n=2.4, out=(0, -.3, .95))
        g.add(shell(hp, .035, .10, .5, bead=.026, mat='cream', label=f'hoof{k}{S}'))
        g.add(lathe([(0, .0), (.07, .0), (.085, .03), (.06, .11), (.02, .16), (0, .165)], 10, frame(E + v3(0, .04, .0), unit(v3(0, -1, -.12)), X), 'steel'))
        m.put('Foot_' + S, M_(g), f'hoof_{k}_{S}')
    # ---- heel spur
    g = cyl(.085, -.075, .075, .012, 14, frame(SPUR0, X, Z), 'bronze')
    g.add(beam(SPUR0, SPUR1 + v3(0, -.05, .06), (.10, .13), (.075, .085), x=X, nu=4, nv=12))
    g.add(lathe([(0, -.07), (.18, -.07), (.205, -.04), (.16, .0), (.08, .04), (0, .04)], 16, frame(SPUR1, Z, X), 'steel'))
    m.put('Foot_' + S, M_(g), 'heel_' + S)
    for nm, oa, ob in (('kne', 'Thigh_' + S, 'Shin_' + S), ('ach', 'Shin_' + S, 'Foot_' + S)):
        ram(m, CYL, f'{nm}_{S}', oa, ob)
    # hose from the hip down the leg
    pts = [v3(.92, .62, 3.50), th(.30, -.30, -.10), th(1.00, -.30, -.16), th(1.50, -.34, -.18), sh(.34, -.28, -.18), sh(1.0, -.24, -.22), ANK + v3(-.24, .0, .34)]
    m.hose('Thigh_' + S, M_(tube(pts, .040, 9, 'hose', rib=.042, collars=[0, 1])) if s > 0 else mir_hose(tube(pts, .040, 9, 'hose', rib=.042, collars=[0, 1])),
           [(0, 'pelvis'), (.22, 'thigh_' + S), (.55, 'thigh_' + S), (.72, 'shin_' + S), (1, 'shin_' + S)])


def mir_hose(t):
    g = t.copy().xf(MIRX)
    g.path, g.s = t.path * v3(-1, 1, 1), t.s
    return g


def build(m):
    leg(m, 1)
    leg(m, -1)
