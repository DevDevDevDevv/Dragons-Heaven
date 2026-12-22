"""Castellan arms: two unlike pauldrons (a folded, layered one with a standing fin; a round one with smoke mortars), plated arms with five-fingered
hands, a shield on the left forearm, twin automatic guns on the right one"""
from ca_common import *
from ca_rig import FINGERS, hd, HD, HXa, HYa


def put(m, name, g, s, bone):
    m.put(f'{name}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')


# ---------------------------------------------------------------- pauldrons, both drawn on the left
CY = SHO[1]


def cross(path, ys, cen=(1.95, 8.50), drop=.28):
    """rows of a folded roof: path of (x, z) from the neck outwards; ys front to back, the outermost ones folded in"""
    out = []
    for x, z in path:
        n = unit(v3(cen[0] - x, 0, cen[1] - z)) * drop
        r = [v3(x, CY + y, z) for y in ys]
        r[0], r[-1] = r[0] + n, r[-1] + n
        out.append(r)
    return out


def square(m):
    path = [(1.52, 9.40), (2.04, 9.54), (2.48, 9.32), (2.70, 8.82), (2.74, 8.34)]
    g, S_ = plate(cross(path, (-.86, -.68, 0, .68, .86)), v3(.6, 0, 1), t=.065, mat='ivory', label='pauldL', su=[(.60, .028, .022)], fold=.065,
                  feats=[feat('hatch', .20, .36, .32, .40, .06), feat('groove', .74, .32, .34, .40, .07), feat('groove', .74, .66, .34, .40, .07)] + slots(.20, .68, 5, .075, .034, .30, 'u') + slots(.45, .95, 4, .08, .030, .14, 'u') + slots(.45, .05, 4, .08, .030, .14, 'u'),
                  bolts=[(.05, .16), (.05, .5), (.05, .84), (.55, .13), (.55, .87), (.95, .13), (.95, .87), (.95, .5), (.65, .13), (.65, .87)], br=.026)
    for y in (-.42, .42):
        g.add(solid(Loft([(1.62, CY + y, 9.18), (2.02, CY + y, 9.38), (2.38, CY + y, 9.22), (2.58, CY + y, 8.80), (2.62, CY + y, 8.40)], [(.035, .055)] * 5, 3.4, x=Y), 14, 10, .010, 'frame'))
        g.add(stayto(S_, (2.02, CY + y, 9.36), (2.04, CY + y, 9.6), .06, .05))
        g.add(stayto(S_, (2.55, CY + y, 8.7), (2.8, CY + y, 8.75), .06, .05, x=Y))
    g.add(cyl(.060, -.54, .54, .010, 16, frame((1.62, CY, 9.12), Y, Z), 'steel'))
    m.put('Armor.Pauldron_L', g, 'pauldron_L')
    # the lame lapped under it, and a raised plate on its crown
    g, S_ = plate(cross([(2.56, 8.58), (2.66, 8.12), (2.62, 7.66)], (-.76, -.60, .60, .76), drop=.24), X, t=.050, mat='green', label='pauldlowL', feats=[feat('hatch', .60, .34, .34, .34, .06)] + slots(.60, .68, 4, .085, .032, .32, 'u'), bolts=[(.90, .16), (.90, .84), (.90, .5)])
    for y in (-.36, .36):
        g.add(beam((2.52, CY + y, 8.72), (2.55, CY + y, 7.84), (.040, .026), x=Y, nu=5, nv=10, cap=.008))
        g.add(stayto(S_, (2.55, CY + y, 8.0), (2.7, CY + y, 8.0), .05, .05, x=Y))
    m.put('Armor.Pauldron_Lame_L', g, 'pauldron_L')
    f0 = v3(2.40, CY, 9.34)
    lean = lambda y, z: f0 + v3(z * .16, y, z)
    rows = [[lean(-.40, .04), lean(-.44, .13), lean(-.30, .24)], [lean(.0, .04), lean(.08, .30), lean(.24, .52)], [lean(.40, .04), lean(.54, .40), lean(.68, .80)], [lean(.62, .04), lean(.82, .42), lean(.98, .74)]]
    g, S_ = plate(rows, X, t=.060, mat='red', label='fin', kinds='ls', res=.12, bead=.018, feats=[feat('groove', .62, .42, .26, .20, .05)], bolts=[(.10, .14), (.45, .10), (.90, .12), (.90, .84)])
    g.add(beam(lean(-.40, .02) - X * .03, lean(.62, .02) - X * .03, (.06, .06), x=X, nu=4, nv=10, cap=.01))
    for y in (-.20, .40):
        g.add(beam(lean(y, .22) - X * .05, lean(y, -.02) - X * .30, (.035, .025), x=Y, nu=2, nv=8, cap=.006, mat='steel'))
    m.put('Armor.Pauldron_Fin_L', g, 'pauldron_L')


def dome(m):
    """drawn on the left, put on the right"""
    D = Loft([(2.00, CY, 9.62), (2.02, CY, 9.50), (2.06, CY, 9.18), (2.08, CY, 8.74), (2.08, CY, 8.30)], [(.20, .20), (.50, .50), (.70, .76), (.76, .84), (.72, .80)], [2.1, 2.2, 2.4, 2.5, 2.5], x=X, y=Y, phase=0.)
    k = Sub(D, (0, 1), (-.345, .345))
    g = shell_(k, .060, .15, .04, su=[(.66, .028, .022)], bead=.050, mat='cream', label='pauldR', feats=[feat('hatch', .40, .5, .36, .44, .08), feat('groove', .40, .84, .36, .36, .08), feat('groove', .83, .22, .24, .40, .06), feat('groove', .83, .78, .24, .40, .06)] + slots(.83, .5, 7, .085, .22, .034, 'v'))
    g.add(lathe([(.205, 9.60), (.21, 9.63), (.18, 9.67), (.10, 9.69), (0, 9.69)], 24, T(2.00, CY, 0), 'cream'))
    for v in (.06, .22, .40, .60, .78, .94):
        g.add(bolt(k.frame(.94, v, .002), .024))
        g.add(bolt(k.frame(.60, v, .002), .022))
    for y in (-.40, .40):
        g.add(solid(Loft([(1.62, CY + y, 9.14), (2.02, CY + y, 9.32), (2.42, CY + y, 9.10), (2.60, CY + y, 8.72), (2.62, CY + y, 8.40)], [(.035, .055)] * 5, 3.4, x=Y), 14, 10, .010, 'frame'))
        g.add(stayto(k, (2.02, CY + y, 9.30), (2.04, CY + y, 9.6), .06, .05))
        g.add(stayto(k, (2.58, CY + y, 8.6), (2.8, CY + y, 8.6), .06, .05, x=Y))
    g.add(cyl(.060, -.54, .54, .010, 16, frame((1.62, CY, 9.12), Y, Z), 'steel'))
    m.put('Armor.Pauldron_R', g.copy().xf(MIRX), 'pauldron_R')
    E = Loft([(2.09, CY, 8.46), (2.10, CY, 8.10), (2.08, CY, 7.76)], [(.66, .74), (.66, .74), (.58, .66)], 2.5, x=X, y=Y, phase=0.)
    k2 = Sub(E, (0, 1), (-.27, .27))
    g = shell_(k2, .045, .14, .06, bead=.040, mat='blue', label='pauldlowR', feats=[feat('hatch', .62, .5, .30, .40, .07), feat('groove', .62, .22, .30, .30, .06), feat('groove', .62, .78, .30, .30, .06)])
    for v in (.08, .36, .64, .92):
        g.add(bolt(k2.frame(.90, v, .002), .020))
    for y in (-.36, .36):
        g.add(beam((2.54, CY + y, 8.70), (2.56, CY + y, 7.90), (.040, .026), x=Y, nu=5, nv=10, cap=.008))
        g.add(stayto(k2, (2.55, CY + y, 8.0), (2.8, CY + y, 8.0), .05, .05, x=Y))
    m.put('Armor.Pauldron_Lame_R', g.copy().xf(MIRX), 'pauldron_R')
    # six smoke mortars on a bracket on its shoulder
    g = Geo()
    B = fr((2.36, CY + .02, 9.42), v3(.0, 1, .0), v3(.62, -.28, 1))
    g.add(box(.40, .66, .06, .014, B, 'frame'))
    for i in range(2):
        for j in range(3):
            F = B @ T(-.10 + .20 * i, -.21 + .21 * j, .02) @ R('X', 14 * (j - 1))
            g.add(lathe([(.060, .0), (.078, .02), (.078, .22), (.086, .23), (.086, .27), (.074, .28), (.066, .24, 'dark'), (0, .22, 'red')], 18, F, 'green'))
    for y in (-.24, .24):
        g.add(beam(xf(B, (0, y, 0)), xf(B, (0, y, -.20)), (.05, .05), x=Y, nu=2, nv=8, cap=.008))
    g.add(tube([xf(B, (.0, .33, 0)), xf(B, (.02, .44, -.02)), xf(B, (-.06, .50, -.14)), xf(B, (-.10, .44, -.26))], .018, 7, 'hosered', rib=.022))
    m.put('Weapons.Smoke_Mortars', g.copy().xf(MIRX), 'pauldron_R')


# ---------------------------------------------------------------- upper arm
def upperarm(m, s):
    L = s > 0
    g = ball(SHO, .30, X, 'bronze', 9, 26)
    g.add(cyl(.20, -.36, -.10, .02, 22, frame(SHO, X, Z), 'steel'))
    g.add(beam(UA(.02), UA(.42), (.27, .27), (.22, .22), x=UX, nu=4, nv=18))
    g.add(beam(UA(.30), UA(LU - .22), (.20, .20), (.17, .18), x=UX, nu=6, nv=16))
    g.add(clevis(ELB, UX, -UD, .24, .32, .070, .50))
    g.add(bearing(frame(ELB, UX, Z), .19, .54, 'bronze', 'frame', 8))
    g.add(lug(CYL['elb_L']['a'], UX, UYa, .090, .150, .036, .16))
    for o, mt in ((-.20, 'hosered'), (.20, 'hose')):
        g.add(tube([UA(.10, o, .26), UA(.5, o * 1.1, .30), UA(1.2, o * 1.1, .28), UA(1.7, o * 1.15, .26), FA(.18, o * 1.1, .26), FA(.40, o, .20)], .032, 9, mt, rib=.038, collars=[0, 1]))
    put(m, 'Arms.Upperarm_Frame', g, s, 'upperarm')
    ram(m, CYL, f'elb_{sd(s)}', f'Arms.Ram_elb_barrel_{sd(s)}', f'Arms.Ram_elb_rod_{sd(s)}')
    A = Loft([UA(.40), UA(.62), UA(1.05), UA(1.40)], [(.33, .33), (.40, .39), (.40, .39), (.34, .33)], [2.6, 2.9, 2.9, 2.7], x=UX, y=UYa, phase=0.)
    k = Sub(A, (0, 1), (-.31, .31))
    g = shell_(k, .045, .13, .06, bead=.036, mat='cream' if L else 'ivory', label='uarm' + sd(s), su=[(.62, .024, .020)], feats=[feat('hatch', .34, .5, .30, .36, .07), feat('groove', .34, .16, .30, .26, .06), feat('groove', .34, .84, .30, .26, .06)] + slots(.80, .5, 5, .065, .15, .028, 'v'))
    for u, v in CORN + ((.94, .5), (.06, .5)):
        g.add(bolt(k.frame(u, v, .002), .020))
    for a in (.62, 1.25):
        g.add(stayto(k, UA(a, .1), UA(a, .5), .06, .05, x=UYa))
        for o in (-1, 1):
            g.add(stayto(k, UA(a, 0, .1 * o), UA(a, 0, .5 * o), .06, .05, x=UX))
    put(m, 'Armor.Upperarm', g, s, 'upperarm')
    # elbow cop: a turned disc outboard, a folded guard behind
    g = Geo()
    F = frame(ELB + UX * .27, UX, Z)
    g.add(lathe([(.23, .0), (.255, .02), (.255, .06), (.21, .10), (.15, .11), (.135, .085, 'dark'), (.09, .085, 'bronze'), (.075, .12), (0, .13)], 28, F, 'red' if L else 'green'))
    g.add(bolt_ring(F @ T(0, 0, .10), .18, 8, .014))
    put(m, 'Armor.Elbow_Disc', g, s, 'upperarm')


# ---------------------------------------------------------------- forearm
def forearm(m, s):
    L = s > 0
    g = ring(.11, .215, -.14, .14, .016, 26, frame(ELB, UX, Z), 'steel')
    g.add(beam(FA(.04), FA(LF - .10), (.19, .21), (.15, .16), x=FX, nu=8, nv=16, mid=(.16, .18)))
    g.add(lug(CYL['elb_L']['b'], UX, FYa, .090, .150, .036, .20))
    g.add(cyl(.17, LF - .30, LF - .06, .02, 24, frame(ELB, FD, FX), 'steel'))
    g.add(bolt_ring(frame(FA(LF - .06), FD, FX), .13, 8, .014))
    for a in (.55, 1.0, 1.36):
        g.add(box(.50, .50, .05, .02, frame(FA(a), FD, FX), 'steel'))
    put(m, 'Arms.Forearm_Frame', g, s, 'forearm')
    n = 4.2 if L else 2.6
    A = Loft([FA(.30), FA(.46), FA(.95), FA(1.36), FA(1.60)], [(.32, .31, .34, .28), (.39, .37, .42, .35), (.42, .40, .44, .40), (.44, .42, .46, .42), (.48, .46, .50, .46)], [n, n, n, n, n], x=FX, y=FYa, phase=0.)
    g = shell_(A, .050, .14, 0, closed=True, bead=.040, su=[(.72, .028, .022)], sv=[(.25, .022, .018), (.75, .022, .018)], mat='ivory' if L else 'blue', label='gaunt' + sd(s),
               feats=[feat('hatch', .38, .5, .44, .40, .07), feat('groove', .38, .125, .44, .26, .06), feat('groove', .38, .875, .44, .26, .06)] + slots(.40, .37, 5, .075, .030, .22, 'u') + slots(.86, .5, 5, .075, .16, .030, 'v') + slots(.86, .875, 4, .075, .16, .030, 'v'))
    for v in (.06, .19, .31, .44, .56, .69, .81, .94):
        g.add(bolt(A.frame(.95, v, .002), .018))
        g.add(bolt(A.frame(.66, v, .002), .018))
    for a in (.55, 1.36):
        for v in (0, .25, .5, .75):
            g.add(stay(FA(a), A.at((a - .30) / 1.30, v, -.03), .05, .04, x=FD))
    put(m, 'Armor.Gauntlet', g, s, 'forearm')


def seg(a, b, r0, r1, mat='frame', cap=.018):
    return beam(a, b, r0, r1, x=HYa, n=3.4, nu=4, nv=12, cap=cap, mat=mat)


def hand(m, s):
    L = s > 0
    g = ball(WRI, .115, HD, 'bronze', 8, 20)
    g.add(solid(Loft([hd(.06), hd(.16), hd(.40, .01), hd(.55, .02)], [(.17, .10), (.25, .125), (.29, .125), (.285, .095)], 3.6, x=HYa), 8, 18, .03, 'frame'))
    for y in (.225, .075, -.075, -.225):
        g.add(cyl(.055, -.064, .064, .008, 14, frame(hd(.56, .03, y), HYa, HXa), 'steel'))
    g.add(cyl(.060, -.07, .07, .010, 14, frame(FINGERS['thumb'][0], HYa + HXa * .3, HD), 'steel'))
    for y in (-.12, .10):
        g.add(tube([hd(-.06, .10, y), hd(.08, .16, y * 1.2), hd(.22, .13, y * 1.3)], .018, 7, 'hose', rib=.022, collars=[0, 1]))
    put(m, 'Arms.Hand_Palm', g, s, 'hand')
    rows = [[hd(.16, .125, -.26), hd(.15, .185, -.14), hd(.15, .185, .14), hd(.16, .125, .26)], [hd(.36, .115, -.31), hd(.36, .195, -.16), hd(.36, .195, .16), hd(.36, .115, .31)], [hd(.53, .085, -.29), hd(.54, .150, -.15), hd(.54, .150, .15), hd(.53, .085, .29)]]
    g, S_ = plate(rows, HXa, t=.035, mat='cream' if L else 'ivory', label='handback' + sd(s), res=.10, feats=[feat('groove', .5, .5, .18, .22, .04)], bolts=CORN, br=.013)
    g.add(stay(hd(.34, .08), hd(.34, .165), .16, .10, x=HYa))
    put(m, 'Armor.Hand_Back', g, s, 'hand')
    for n, (p0, p1, p2, p3) in FINGERS.items():
        w = .058 if n != 'thumb' else .064
        for i, (a, b, r0, r1) in enumerate(((p0, p1, w, w * .94), (p1, p2, w * .92, w * .86), (p2, p3, w * .86, w * .62))):
            d = unit(b - a)
            g = seg(a + d * .02, b - d * (.02 if i < 2 else 0), (r0, r0 * .92), (r1, r1 * .92))
            if i < 2:
                g.add(cyl(r1 * .92, -r1 * 1.12, r1 * 1.12, .006, 12, frame(b, HYa, HXa), 'steel'))
            o = unit(HXa - d * np.dot(HXa, d))
            if n == 'thumb':
                o = unit(HYa - d * np.dot(HYa, d))
            c_ = lerp(a, b, .52)
            side = np.cross(d, o)
            l = float(np.linalg.norm(b - a))
            g.add(solid(Loft([c_ - d * l * .34 + o * r0 * .72, c_ + o * r0 * .92, c_ + d * l * (.34 if i < 2 else .44) + o * r0 * (.72 if i < 2 else .45)], [(r0 * 1.02, .020), (r0 * 1.12, .026), (r0 * .95, .018)], 3.0, x=side), 5, 10, .010, ('ivory', 'cream')[(i + (0 if L else 1)) % 2]))
            m.put(f'Arms.{n.capitalize()}_{i + 1}_{sd(s)}', mir(g, s), f'{n}_{i + 1}_{sd(s)}')


# ---------------------------------------------------------------- shield and guns
def shield(m):
    q = lambda a, y, x: FA(a, x, y)
    rows = [[q(-.16, -.30, .60), q(-.24, 0, .68), q(-.16, .34, .60)], [q(.24, -.54, .60), q(.24, 0, .76), q(.24, .58, .60)], [q(1.20, -.58, .58), q(1.20, 0, .76), q(1.20, .62, .58)], [q(1.86, -.44, .58), q(1.92, 0, .72), q(1.86, .46, .58)], [q(2.14, -.20, .58), q(2.24, 0, .64), q(2.14, .20, .58)]]
    g, S_ = plate(rows, FX, t=.065, mat='green', label='shield', su=[(.70, .028, .024)], fold=.065, feats=[feat('hatch', .40, .27, .52, .34, .07), feat('groove', .40, .73, .52, .34, .07)] + slots(.80, .30, 3, .08, .032, .22, 'u') + slots(.80, .70, 3, .08, .032, .22, 'u'),
                  bolts=[(.06, .2), (.06, .8), (.20, .06), (.20, .94), (.64, .06), (.64, .94), (.76, .08), (.76, .92), (.93, .25), (.93, .75)], br=.026)
    b = Offset(Sub(S_, (.26, .56), (.36, .64)), .040)
    g.add(plate(b, FX, t=.030, mat='red', label='boss', corner=.12, bolts=CORN, br=.016)[0])
    m.put('Armor.Shield', g, 'shield')
    g = Geo()
    for a in (.30, 1.10):
        g.add(beam(FA(a, .30), FA(a, .62), (.07, .10), x=FD, nu=3, nv=12, cap=.012))
        g.add(beam(FA(a, .58, -.36), FA(a, .58, .38), (.045, .035), x=FD, nu=5, nv=10, cap=.010))
    g.add(beam(FA(.10, .60), FA(1.60, .60), (.05, .035), x=FYa, nu=6, nv=10, cap=.010))
    g.add(cyl(.10, .36, .50, .012, 20, frame(FA(.70), FX, FD), 'bronze'))
    m.put('Weapons.Shield_Mount', g, 'shield')


def guns(m):
    """twin automatic guns, drawn on the left, put on the right forearm"""
    q = lambda a, y=0., x=0.: FA(a, .66 + x, y)
    F = frame(q(0), FD, FX)                                       # x outboard, z along the barrels
    yl = float(np.sign(np.dot(F[:3, 1], FYa)))
    g = solid(Loft([q(-.12), q(.02), q(.55), q(.80), q(.92)], [(.15, .20), (.175, .235), (.175, .235), (.15, .21), (.10, .17)], 4., x=FX), 10, 20, .03, 'blue')
    for y in (-.105, .105):
        G = F @ T(0, y, 0)
        g.add(lathe([(0, .86), (.070, .86), (.078, .88), (.078, 1.02), (.058, 1.05), (.058, 1.10), (.072, 1.12), (.072, 1.62), (.058, 1.65), (.040, 1.66), (.040, 1.98), (.058, 1.99), (.062, 2.02), (.062, 2.18), (.052, 2.20), (.032, 2.20), (.030, 2.12, 'dark'), (0, 2.12, 'dark')], 20, G, 'steel'))
        for k in range(5):
            for a in range(4):
                g.add(box(.028, .012, .058, .005, G @ R('Z', 45 + 90 * a) @ T(.072, 0, 1.18 + .092 * k), 'dark'))
        for a in range(3):
            g.add(box(.134, .022, .024, .004, G @ T(0, 0, 2.05 + .045 * a), 'dark'))
    g.add(box(.16, .34, .05, .014, F @ T(0, 0, 1.36), 'frame'))
    g.add(box(.012, .30, .40, .006, F @ T(.178, 0, .30), 'frame'))
    for a in (.14, .46):
        for y in (-.12, .12):
            g.add(bolt(frame(xf(F, (.186, y, a)), FX, FD), .016))
    # drum magazine above the breech and the chute into it
    D = F @ T(.02, yl * .37, .28) @ R('X', 90)
    g.add(lathe([(0, -.13), (.19, -.13), (.215, -.11), (.215, -.02), (.200, -.01), (.200, .01), (.215, .02), (.215, .11), (.19, .13), (.08, .13), (.07, .15, 'steel'), (0, .15, 'steel')], 28, frame(q(.28, .40, .02), FX, FD), 'cream'))
    g.add(bolt_ring(frame(q(.28, .40, .15), FX, FD), .14, 6, .013))
    g.add(box(.16, .20, .16, .02, F @ T(0, yl * .22, .28), 'frame'))
    g.add(cyl(.030, 0, .10, .006, 12, frame(q(-.12, 0, 0), -FD, FX), 'steel'))
    g.add(tube([q(-.02, .10, .10), q(-.18, .14, .06), q(-.22, .10, -.16), q(-.08, .06, -.30)], .022, 8, 'hosered', rib=.026, collars=[0, 1]))
    g.add(lens(frame(q(.86, 0, .18), FD, FX), .034, .10, 'amber', 'steel'))
    m.put('Weapons.Forearm_Guns', g.copy().xf(MIRX), 'arm_gun')
    g = Geo()
    for a in (.10, .70):
        g.add(beam(FA(a + .02, .30), FA(a, .54), (.08, .12), x=FD, nu=3, nv=12, cap=.012))
    g.add(cyl(.075, -.16, .16, .010, 16, frame(FA(.42, .44), FYa, FD), 'steel'))
    m.put('Weapons.Forearm_Gun_Mount', g.copy().xf(MIRX), 'forearm_R')


def build(m):
    square(m)
    dome(m)
    for s in (1, -1):
        upperarm(m, s)
        forearm(m, s)
        hand(m, s)
    shield(m)
    guns(m)
