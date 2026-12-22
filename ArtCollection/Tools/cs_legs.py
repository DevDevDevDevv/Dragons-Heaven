"""Courser legs: hip rotors, haunches, sabre shins with booster nozzles, sprung instep struts, split toes with a drive wheel between them"""
from cs_common import *


def put(m, name, g, s, bone):
    m.put(f'Legs.{name}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')


def cylinder(m, n, s, a, b):
    ram(m, CYL, f'{n}_{sd(s)}', f'Legs.Ram_{n}_barrel_{sd(s)}', f'Legs.Ram_{n}_rod_{sd(s)}')


def hips(m):
    # cross shaft casting under the hull, two rotor housings, a swing cradle
    g = solid(Loft([(-.80, .35, 5.20), (-.42, .35, 5.10), (0, .35, 5.06), (.42, .35, 5.10), (.80, .35, 5.20)], [(.30, .27), (.27, .20), (.34, .20), (.27, .20), (.30, .27)], 3., x=Y), 14, 20, .04, 'frame')
    for s in (-1, 1):
        F = frame(HIP * [s, 1, 1] - v3(s * .22, 0, 0), (s, 0, 0), Z)
        g.add(lathe([(.30, -.12), (.42, -.08), (.45, -.02), (.45, .07), (.40, .10), (.34, .10), (.32, .05, 'dark'), (0, .05)], 30, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .10), .385, 14, .020))
        for y0, z0 in ((.02, 5.42), (.72, 5.44)):
            g.add(beam((s * .66, .35 + (y0 - .35) * .7, 5.24), (s * .58, y0, 5.62), (.08, .07), (.06, .05), x=Y, nu=3, nv=12, cap=.015))
        q = CYL['hip_' + sd(s)]
        g.add(lug(q['a'], q['pin'], v3(-s * .1, -1, -.05), .11, .18, .042, .46))
        g.add(beam((s * .70, .50, 5.22), q['a'] + v3(0, -.44, -.03), (.09, .10), (.10, .10), x=Z, nu=3, nv=12, cap=.02))
    g.add(gearcase(fr((-.26, .66, 5.06), Z, Y), (0, 0), .15, (.42, .02), .11, .12))
    g.add(servo(frame((.0, .02, 5.05), -Y, Z), .10, .24))
    for x, mt_ in ((-.30, 'hose'), (.32, 'hosered')):
        g.add(tube([(x, .60, 5.16), (x * 1.6, .86, 5.10), (x * 2.2, .74, 5.0), (x * 2.9, .56, 5.02)], .034, 9, mt_, rib=.040, collars=[0, 1]))
    m.put('Legs.Hip_Shaft', g, 'pelvis')


def thigh(m, s):
    g = lathe([(.36, -.13), (.40, -.10), (.40, .16), (.34, .20), (.30, .20), (.28, .15, 'bronze'), (.16, .17), (.13, .22, 'steel'), (0, .22)], 30, frame(HIP + X * .03, X, Z), 'frame')
    g.add(bolt_ring(frame(HIP + X * .03, X, Z) @ T(0, 0, .20), .325, 12, .017))
    g.add(beam(th(.18, .0, .06), th(LTH - .22), (.21, .27), (.15, .18), x=KAX, nu=7, nv=18, mid=(.15, .21)))
    for o in (-.115, .115):                                      # tension straps along the underside
        g.add(solid(Loft([th(.32, -.24, o), th(.90, -.26, o), th(LTH - .18, -.18, o)], [(.028, .035)] * 3, 3.4, x=KAX), 7, 8, .01, 'steel'))
        for a in (.62, 1.05, 1.42):
            g.add(beam(th(a, -.12, o), th(a + .05, -.25, o), (.03, .05), x=THD, nu=2, nv=8, cap=.006))
    for a, r in ((.62, .085), (.92, .075), (1.20, .065)):
        for e in (-1, 1):
            g.add(lathe([(r * 1.25, -.02), (r * 1.25, .010), (r, .016), (r * .92, -.05, 'dark'), (0, -.05)], 16, frame(th(a, -.01, e * (.152 if a < 1 else .148)), KAX * e, THD), 'frame'))
    g.add(clevis(KNE, KAX, -THD, .25, .30, .075, .60))
    g.add(bearing(frame(KNE, KAX, THD), .20, .56, 'bronze', 'frame', 8))
    S_ = 'L'
    g.add(lug(CYL['hip_L']['b'], KAX, THF, .10, .17, .042, .22))
    g.add(lug(CYL['kne_L']['a'], KAX, -THF, .11, .18, .045, .20))
    for o, mt_ in ((-.19, 'hosered'), (.20, 'hose')):
        g.add(tube([th(.22, .02, o), th(.70, -.12, o * 1.1), th(1.25, -.14, o * 1.1), th(LTH - .10, -.22, o), th(LTH + .10, -.14, o * 1.05)], .030, 8, mt_, rib=.036, collars=[0, 1]))
    put(m, 'Thigh_Frame', g, s, 'thigh')
    cylinder(m, 'hip', s, 'Hip', 'Thigh')
    cylinder(m, 'kne', s, 'Thigh', 'Shin')
    # haunch: a deep muscle-shaped shell, a second plate lapped over its rear edge
    H = Loft([th(-.46, .06, .20), th(-.22, .10, .22), th(.24, .10, .22), th(.80, .10, .17), th(1.30, .10, .11), th(1.66, .10, .07)],
             [(.12, .10, .14, .16), (.24, .24, .42, .36), (.32, .30, .56, .42), (.29, .27, .50, .34), (.23, .21, .36, .24), (.12, .11, .16, .12)], [2.1, 2.2, 2.25, 2.25, 2.2, 2.1], x=KAX, y=THF, phase=.25,
             bumps=[(.36, .62, .16, .10, .05)])
    L = s > 0
    k = Sub(H, ([.03, .0, .03], [.985, 1., .985]), (.30, .93) if L else (.33, .93))
    f = [feat('hatch', .30, .70, .34, .44, .10), feat('groove', .62, .56, .46, .34, .12), feat('hole', .60, .78, .30, .20, .09, lip=.036)] + slots(.30, .36, 4, .08, .036, .22, 'u') if L else \
        [feat('groove', .34, .66, .52, .60, .16), feat('hatch', .66, .56, .28, .30, .08), feat('hole', .34, .66, .24, .30, .11, lip=.036)] + slots(.72, .80, 4, .075, .034, .18, 'u')
    g = shell(k, .052, .145, .16, su=[(.50, .030, .024)], bead=.044, mat='ivory' if L else 'blue', label='haunch' + sd(s), feats=f)
    for u, v in ((.10, .10), (.10, .90), (.46, .04), (.46, .96), (.86, .08), (.86, .92)):
        g.add(bolt(k.frame(u, v, .002), .024))
    put(m, 'Haunch_Armor', g, s, 'thigh')
    b = Offset(Sub(H, ([.10, .08, .10], [.52, .56, .52]), ([.66, .68, .66], [.90, .93, .90])), .070)
    g = shell(b, .042, .13, .30, bead=.036, mat='red' if L else 'cream', label='haunchb' + sd(s), feats=slots(.55, .5, 5, .075, .034, .20, 'u'))
    for u, v in ((.14, .14), (.14, .86), (.86, .14), (.86, .86)):
        g.add(bolt(b.frame(u, v, .002), .022))
        g.add(cyl(.030, -.09, -.02, .006, 10, b.frame(u, v, 0), 'frame'))
    for a, f_, o in ((.25, .30, .20), (.95, .28, .12), (.30, -.14, .30), (1.05, -.05, .20)):
        g.add(beam(th(a, f_ * .3, o * .35), th(a, f_ + .06, o * 1.15), (.030, .045), x=THD, nu=2, nv=8, cap=.008, mat='steel'))
    put(m, 'Haunch_Scale_Armor', g, s, 'thigh')


def shin(m, s):
    L = s > 0
    g = ring(.11, .215, -.125, .125, .015, 26, frame(KNE, KAX, SHD), 'steel')
    # the knee lever runs on past the joint: the ram pushes there
    g.add(beam(sh(-.02), sh(-.30, .12), (.09, .12), (.07, .09), x=KAX, nu=4, nv=12, cap=.015))
    g.add(lug(CYL['kne_L']['b'], KAX, SHD * .6 - SHF * .6, .095, .17, .040, .16))
    g.add(beam(sh(.12), sh(LSH - .20), (.125, .20), (.10, .14), x=KAX, nu=9, nv=18, mid=(.095, .155)))
    for o in (-.15, .15):                                        # outer stringers: the shin is a braced spar
        g.add(solid(Loft([sh(.26, -.06, o * .8), sh(.80, -.20, o * 1.05), sh(1.70, -.20, o * .95), sh(LSH - .26, -.08, o * .7)], [(.028, .036)] * 4, 3.2, x=KAX), 12, 8, .01, 'steel'))
        for a, f_ in ((.62, -.15), (1.02, -.20), (1.45, -.20), (1.86, -.17)):
            g.add(beam(sh(a, -.05, o * .4), sh(a + .04, f_, o), (.025, .045), x=SHD, nu=2, nv=8, cap=.006))
    g.add(clevis(HOK, KAX, -SHD, .20, .25, .065, .50))
    g.add(bearing(frame(HOK, KAX, SHD), .165, .46, 'bronze', 'frame', 8))
    g.add(lug(CYL['hok_L']['a'], KAX, SHF, .095, .165, .040, .20))
    for o, mt_ in ((-.17, 'hose'), (.17, 'hosered')):
        g.add(tube([sh(-.06, -.14, o), sh(.40, -.17, o), sh(1.30, -.10, o * 1.05), sh(2.2, -.08, o), sh(LSH, -.16, o)], .026, 8, mt_, rib=.032, collars=[0, .5, 1]))
    put(m, 'Shin_Frame', g, s, 'shin')
    # sabre: the long keeled guard down the front of the shin, its point standing up past the knee
    G = Arch([sh(-.62, .40), sh(-.30, .44), sh(.10, .42), sh(.70, .36), sh(1.40, .29), sh(2.05, .22), sh(2.46, .17)], KAX, [.04, .15, .26, .27, .23, .17, .07], [.03, .13, .26, .28, .23, .16, .05], n=[1.8, 1.9, 2.0, 2.1, 2.1, 2.0, 1.9], out=SHF)
    f = [feat('hatch', .40, .30, .40, .20, .07), feat('groove', .62, .68, .56, .16, .07)] + slots(.34, .72, 4, .075, .032, .13, 'u') if L else [feat('groove', .38, .28, .60, .18, .07), feat('hatch', .60, .70, .36, .18, .07)] + slots(.72, .30, 3, .075, .032, .12, 'u')
    g = shell(G, .045, .13, .04, su=[(.52, .028, .022)], bead=.038, mat='cream' if L else 'ivory', label='sabre' + sd(s), feats=f)
    for u, v in ((.22, .10), (.22, .90), (.50, .05), (.50, .95), (.84, .10), (.84, .90)):
        g.add(bolt(G.frame(u, v, .002), .022))
    for a in (.24, .92, 1.62, 2.14):
        for o in (-1, 1):
            g.add(beam(sh(a, .06, o * .06), sh(a, .20 - .03 * a, o * .19), (.03, .045), x=SHD, nu=2, nv=8, cap=.008, mat='steel'))
    put(m, 'Shin_Armor', g, s, 'shin')
    # booster: two nozzles in a finned pack on the calf, blowing down and back
    g = Geo()
    F = frame(sh(.98, -.36), SHD, KAX)
    g.add(box(.40, .27, .66, .05, F @ T(0, 0, -.02), 'frame'))
    for i in range(6):
        g.add(box(.44, .31, .020, .005, F @ T(0, 0, -.26 + .085 * i), 'steel'))
    for o in (-.105, .105):
        N = F @ T(o, 0, .30)
        g.add(lathe([(.060, -.05), (.082, -.02), (.082, .05), (.055, .09), (.062, .16), (.092, .32), (.100, .40), (.090, .40), (.080, .33), (.045, .14, 'dark'), (0, .14, 'dark')], 20, N, 'bronze'))
        g.add(ring(.080, .104, .20, .225, .004, 20, N, 'steel'))
        g.add(tube([xf(F, (o, .15, .20)), xf(F, (o * 1.4, .20, .34)), xf(F, (o * 1.2, .10, .50))], .014, 7, 'steel'))
    g.add(lathe([(.070, -.36), (.10, -.42), (.105, -.52), (.085, -.56), (.075, -.50, 'dark'), (0, -.48, 'dark')], 18, F, 'frame'))
    for a in (.72, 1.16):
        g.add(beam(sh(a, -.10), sh(a, -.30), (.13, .05), x=KAX, nu=2, nv=10, cap=.01))
    m_ = 'red' if L else 'blue'
    C = Loft([sh(.52, -.40), sh(.74, -.41), sh(1.14, -.41), sh(1.30, -.40)], [(.17, .14), (.255, .205), (.265, .210), (.225, .175)], 2.6, x=KAX, y=-SHF, phase=.25)
    k = Sub(C, (.0, 1.), (.235, .765))
    g.add(shell(k, .034, .11, .20, bead=.028, mat=m_, label='booster' + sd(s), feats=slots(.55, .5, 5, .062, .026, .15, 'u')))
    put(m, 'Calf_Booster', g, s, 'shin')
    cylinder(m, 'hok', s, 'Shin', 'Instep')


def instep(m, s):
    L = s > 0
    g = ring(.09, .175, -.105, .105, .013, 24, frame(HOK, KAX, MTD), 'steel')
    g.add(beam(mt(.0, .0), mt(-.34, .04), (.085, .11), (.065, .075), x=KAX, nu=4, nv=12, cap=.014))       # heel lever
    g.add(lug(CYL['hok_L']['b'], KAX, MTD - MTF * .3, .085, .16, .038, .18))
    # two telescopic struts side by side: gas springs as big as fence posts
    for o in (-.115, .115):
        g.add(lathe([(.05, .10), (.082, .12), (.088, .16), (.088, .24), (.078, .26), (.078, 1.02), (.092, 1.04), (.092, 1.12), (.066, 1.14), (.058, 1.16, 'chrome'), (.058, LMT - .28, 'chrome'), (.085, LMT - .26), (.085, LMT - .14), (.05, LMT - .12)], 20, frame(mt(0, 0, o), MTD, MTF), 'frame'))
        for z in (.40, .62, .84):
            g.add(ring(.076, .094, z - .018, z + .018, .005, 20, frame(mt(0, 0, o), MTD, MTF), 'steel'))
        g.add(spring(mt(1.17, 0, o), mt(LMT - .28, 0, o), .080, .013, 9, 6, 'steel'))
    g.add(box(.40, .20, .16, .03, frame(mt(.20), MTD, KAX), 'frame'))
    g.add(box(.42, .17, .13, .03, frame(mt(1.08), MTD, KAX), 'frame'))
    g.add(box(.40, .20, .16, .03, frame(mt(LMT - .20), MTD, KAX), 'frame'))
    g.add(clevis(TOE, KAX, -MTD, .145, .20, .055, .26))
    g.add(bearing(frame(TOE, KAX, MTD), .115, .36, 'bronze', 'frame', 6))
    g.add(lug(CYL['toe_L']['a'], KAX, -MTF, .070, .125, .030, .16))
    g.add(tube([mt(-.04, -.13, .15), mt(.5, -.15, .18), mt(1.2, -.15, .18), mt(LMT - .10, -.13, .14)], .020, 8, 'hose', rib=.026, collars=[0, .5, 1]))
    put(m, 'Instep_Frame', g, s, 'meta')
    # spur guard over the hock, and a slim plate down the instep
    K = Arch([mt(-.52, -.16), mt(-.30, -.26), mt(.06, -.29), mt(.44, -.24), mt(.78, -.18)], KAX, [.05, .16, .22, .19, .08], [.03, .13, .20, .16, .05], n=2.0, out=-MTF)
    g = shell(K, .040, .11, .10, bead=.034, mat='red' if L else 'ivory', label='hock' + sd(s), feats=[feat('groove', .48, .5, .30, .22, .07)])
    for u, v in ((.30, .14), (.30, .86), (.74, .14), (.74, .86)):
        g.add(bolt(K.frame(u, v, .002), .020))
    for a in (.10, .46):
        g.add(beam(mt(a, -.05), mt(a, -.24), (.12, .04), x=KAX, nu=2, nv=10, cap=.008, mat='steel'))
    I_ = Arch([mt(.34, .20), mt(.66, .23), mt(1.10, .23), mt(1.40, .19)], KAX, [.12, .20, .20, .11], [.05, .10, .10, .04], n=2.3, out=MTF)
    g.add(shell(I_, .036, .11, .26, bead=.030, mat='blue' if L else 'cream', label='instep' + sd(s), feats=[feat('hatch', .5, .5, .36, .20, .05)]))
    for a in (.52, 1.20):
        g.add(beam(mt(a, .05), mt(a, .20), (.10, .035), x=KAX, nu=2, nv=10, cap=.008, mat='steel'))
    put(m, 'Instep_Armor', g, s, 'meta')
    cylinder(m, 'toe', s, 'Instep', 'Foot')


def foot(m, s):
    L = s > 0
    c = TOE
    g = ring(.065, .135, -.095, .095, .012, 22, frame(c, KAX, Z), 'steel')
    g.add(solid(Loft([c + v3(0, .42, -.18), c + v3(0, .16, -.10), c + v3(.0, -.14, -.08), c + v3(.01, -.42, -.16)], [(.11, .09), (.17, .13), (.19, .13), (.17, .10)], 3.0, x=X), 9, 18, .03, 'frame'))
    g.add(lug(CYL['toe_L']['b'], KAX, (0, .2, -1), .068, .12, .030, .22))
    # powered wheel between the toes, for skating on hard ground
    W0 = c + v3(.01, -.60, -.20)
    g.add(lathe([(.085, -.055), (.17, -.055), (.185, -.03, 'rubber'), (.215, -.045), (.232, -.025), (.232, .025), (.215, .045), (.185, .03), (.17, .055, 'bronze'), (.085, .055), (.07, .075, 'steel'), (0, .075)], 26, frame(W0, X, Z), 'steel'))
    g.add(lathe([(0, -.075), (.07, -.075), (.085, -.055)], 20, frame(W0, X, Z), 'steel'))
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), .07, (0, .34), .055, .9, 7), .030, .006, fr(W0 + X * (e * .095) - X * .015, (0, .85, .30), X), 'frame'))
    put(m, 'Foot_Frame', g, s, 'foot')
    # toes: two long blades ahead, a spur behind; each a sprung hinge, a horn-shaped shell and a cleated pad
    for i, (dx, ang, L_, r) in enumerate(((.17, 13, 1.16, 1.), (-.15, -13, 1.08, .95), (.0, 180, .62, .85))):
        M = T(c[0] + dx, c[1] + (-.26 if i < 2 else .30), 0) @ R('Z', ang)
        g = Geo()
        g.add(cyl(.055 * r, -.11 * r, .11 * r, .008, 14, M @ frame((0, 0, .27), X, Z), 'steel'))
        g.add(solid(Loft([(0, .02, .27), (0, -.30 * L_, .22), (0, -.66 * L_, .14), (0, -.86 * L_, .10)], [(.075 * r, .070), (.085 * r, .070), (.070 * r, .050), (.045 * r, .035)], 3., x=X), 9, 14, .015, 'frame').xf(M))
        g.add(solid(Loft([(0, .06, .052), (0, -.30 * L_, .052), (0, -.72 * L_, .050), (0, -.95 * L_, .058)], [(.115 * r, .040), (.140 * r, .040), (.105 * r, .038), (.050 * r, .028)], 3.6, x=X), 9, 14, .012, 'rubber').xf(M))
        for k in range(5 if i < 2 else 3):
            y = -.06 - (.72 * L_) * k / (5 if i < 2 else 3)
            g.add(box(.235 * r - .02 * k, .060, .045, .010, M @ T(0, y, .0225), 'rubber'))
        for y in (-.10, -.50 * L_):
            g.add(spring(xf(M, (0, y, .085)), xf(M, (0, y, .20 - .06 * (y < -.2))), .040, .009, 4, 6, 'steel'))
        A = Arch([(0, .10, .33), (0, -.10, .42), (0, -.42 * L_, .37), (0, -.78 * L_, .24), (0, -1.02 * L_, .09)], X, [.12 * r, .165 * r, .165 * r, .115 * r, .025], [.10, .20, .21, .13, .02], n=2.2, out=(0, -.1, 1))
        g.add(shell(A, .034, .10, .04, bead=.028, mat=('ivory', 'cream', 'red')[i] if L else ('blue', 'ivory', 'cream')[i], label=f'toe{i}' + sd(s), feats=[feat('groove', .44, .5, .30 * L_, .13, .05)]).xf(M))
        for u, v in ((.20, .14), (.20, .86), (.62, .10), (.62, .90)):
            g.add(bolt(M @ A.frame(u, v, .002), .016))
        put(m, f'Toe_{i + 1}', g, s, 'foot')


def build(m):
    hips(m)
    for s in (1, -1):
        thigh(m, s)
        shin(m, s)
        instep(m, s)
        foot(m, s)
