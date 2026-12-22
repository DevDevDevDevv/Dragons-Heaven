"""Carillon legs: pelvis and slewing ring, thighs under great mantles, bell hooves with recoil spades"""
from cr_common import *

# everything here is in the left leg's own frame (x outboard, -y ahead); place() puts it into the world
HOOF = Loft([(0, .04, 1.80), (0, -.01, 1.52), (0, -.06, 1.06), (0, -.09, .60), (0, -.09, .20)],
            [(.66, .58, .60, .68), (.94, .84, .84, 1.04), (1.13, 1.00, 1.03, 1.38), (1.25, 1.10, 1.13, 1.58), (1.31, 1.15, 1.17, 1.66)],
            [2.2, 2.25, 2.3, 2.3, 2.25], y=(0, 1, 0), phase=.25, bumps=[(.45, .5, .22, .10, .06), (.60, .80, .2, .08, .04)])
MANT = Loft([(-.62, .30, 3.44), (-.50, .12, 3.14), (-.30, -.10, 2.74), (-.17, -.24, 2.32), (-.10, -.30, 1.92)],
            [(.76, .30, .60, .66), (1.18, .48, .88, 1.06), (1.42, .68, 1.02, 1.30), (1.55, .88, 1.08, 1.46), (1.66, .95, 1.15, 1.62)],
            [2.2, 2.25, 2.3, 2.35, 2.3], y=(0, 1, 0), phase=.25, bumps=[(.42, .52, .16, .09, .08), (.55, .72, .2, .08, .07)])


def place(g, s):
    g.xf(LEG)
    return mir(g, s)


def put(m, name, g, s, bone):
    m.put(f'Legs.{name}_{sd(s)}', place(g, s), f'{bone}_{sd(s)}')


def cylinder(m, n, s, a, b):
    """a registered leg cylinder: its two halves belong to different segments"""
    ram(m, CYL, f'{n}_{sd(s)}', f'Legs.Ram_{n}_barrel_{sd(s)}', f'Legs.Ram_{n}_rod_{sd(s)}')


def thigh(m, s):
    g = ball(HIP, .40, TH, 'bronze', 9, 24)
    g.add(lathe([(.26, .28), (.36, .34), (.36, .48), (.30, .54)], 22, frame(HIP, TH, TF), 'steel'))
    g.add(bolt_ring(frame(HIP, TH, TF) @ T(0, 0, .48), .32, 10, .022))
    g.add(beam(th(.42), th(LTH - .30), (.30, .34), (.27, .30), x=KAX, nu=7, nv=18, mid=(.25, .30)))
    # twin forward struts, webbed to the main beam
    for o in (-.17, .17):
        g.add(solid(Loft([th(.40, .30, o), th(.85, .42, o), th(LTH - .22, .34, o)], [(.07, .08), (.055, .065), (.08, .08)], 3.2, x=KAX), 6, 10, .02, 'steel'))
        for a in (.62, .98):
            g.add(beam(th(a, .18, o), th(a + .06, .42, o), (.05, .08), x=TH, nu=2, nv=8, cap=.01))
    for a in (.62, .90, 1.18):
        for e in (-1, 1):
            g.add(lathe([(.105, -.004), (.105, .014), (.085, .020), (.078, -.03, 'dark'), (0, -.03)], 18, frame(th(a, 0, e * .262), KAX * e, TF), 'frame'))
    g.add(clevis(KNE, KAX, -TH, .40, .56, .11, .86))
    g.add(bearing(frame(KNE, KAX, TH), .34, .92, 'bronze', 'frame', 10))
    g.add(lug(xf(LEGI, CYL['kne_L']['a']), KAX, -TF, .135, .24, .05, .24))
    g.add(lug(xf(LEGI, CYL['ham_L']['a']), KAX, TF, .135, .24, .05, .24))
    for o, mt in ((-.30, 'hose'), (.33, 'hosered')):
        g.add(tube([th(.30, -.20, o), th(.75, -.30, o * 1.18), th(1.25, -.32, o * 1.15), th(LTH + .10, -.34, o)], .044, 9, mt, rib=.05, collars=[0, 1]))
    put(m, 'Thigh_Frame', g, s, 'thigh')
    # the round knee hubs: heavy dished discs on the pin's ends
    g = Geo()
    for e in (-1, 1):
        F = frame(KNE + KAX * e * .47, KAX * e, TF)
        g.add(lathe([(.40, -.05), (.43, -.02), (.43, .055), (.39, .085), (.32, .085), (.30, .055, 'dark'), (.27, .05), (.255, .075, 'bronze'), (.19, .105), (.175, .08, 'dark'), (.12, .08), (.105, .115, 'steel'), (.05, .13), (0, .13)], 30, F,
                    'blue' if s > 0 else 'ivory'))
        g.add(bolt_ring(F @ T(0, 0, .085), .355, 12, .016))
    put(m, 'Knee_Hubs', g, s, 'thigh')
    cylinder(m, 'kne', s, 'Thigh', 'Shin')
    cylinder(m, 'ham', s, 'Thigh', 'Shin')


def mantle(m, s):
    """the great leg skirt: a cast shell like hung cloth, hinged from the haunch"""
    L = s > 0
    sk = Sub(MANT, (0, [.90, .975, .985, .90, .82, .86, .955, .90]), (.335, .945))
    f = [feat('groove', .62, .30, .70, .62, .16), feat('hatch', .28, .62, .30, .36, .08), feat('hole', .57, .665, .44, .62, .20, lip=.065),
         feat('hatch', .50, .88, .30, .26, .07)] + slots(.80, .40, 5, .11, .20, .046, 'v') + slots(.34, .88, 4, .10, .044, .28, 'u')
    if not L:
        f = [feat('hatch', .64, .24, .40, .42, .11), feat('groove', .70, .50, .40, .50, .13), feat('hole', .60, .70, .44, .50, .20, lip=.05),
             feat('hatch', .52, .88, .26, .24, .06)] + slots(.80, .86, 4, .11, .20, .046, 'v') + slots(.30, .88, 3, .10, .044, .26, 'u')
    g = shell(sk, .075, .19, .10, su=[(.445, .036, .03)], sv=[(.475, .034, .03)], feats=f, bead=.060, mat='ivory', label='mantle' + sd(s))
    for u, v in ((.12, .08), (.12, .92), (.40, .04), (.80, .04), (.40, .965), (.80, .965)):
        g.add(bolt(sk.frame(u, v, .002), .030))
    put(m, 'Mantle_Armor', g, s, 'mantle')
    # haunch plate: a second layer standing off the first on spacers
    hp = Offset(Sub(MANT, ([.0, .02, .01], [.40, .47, .41]), ([.43, .45, .44], [.83, .86, .83])), .115)
    g = shell(hp, .055, .16, .42, bead=.046, mat='green' if L else 'red', label='haunch' + sd(s),
              feats=[feat('groove', .62, .36, .34, .56, .09)] + slots(.55, .74, 4, .09, .04, .26, 'u'))
    for u, v in ((.14, .12), (.14, .88), (.86, .12), (.86, .88), (.5, .06), (.5, .94)):
        g.add(bolt(hp.frame(u, v, .002), .032))
        g.add(cyl(.045, -.13, -.03, .01, 12, hp.frame(u, v, 0), 'frame'))
    put(m, 'Haunch_Armor', g, s, 'mantle')
    # hangers and stiffeners inside
    g = Geo()
    for v in (.22, .52, .80):
        P = sk.line([(.06, v), (.40, v), (.76, v)], 9, -.13)
        g.add(solid(Loft(list(P), [(.055, .045)] * len(P), 3.4, x=(1, 0, 0) if .4 < v < .6 else (0, 1, 0)), 12, 8, .012, 'frame'))
    for u in (.24, .66):
        P = sk.line([(u, .08), (u, .5), (u, .92)], 13, -.12)
        g.add(solid(Loft(list(P), [(.05, .04)] * len(P), 3.4, x=(0, 0, 1)), 18, 8, .012, 'frame'))
    top = v3(-.62, .30, 3.36)
    for v in (.22, .52, .80):
        e = sk.at(.10, v, -.12)
        g.add(beam(top + v3(0, 0, -.02), e, (.07, .06), (.05, .05), x=Z, nu=3, nv=10, cap=.015, mat='steel'))
    g.add(bearing(frame(top, X, Z), .13, .46, 'bronze', 'frame', 6))
    # what shows behind the window: accumulators and a gear train
    F = sk.frame(.57, .665, -.30) if L else sk.frame(.60, .70, -.30)
    g.add(box(.64, .74, .06, .02, F, 'dark'))
    g.add(bottle(F @ T(.24, -.20, .11) @ R('Y', -90), .075, .44, 'red' if L else 'cream'))
    g.add(bottle(F @ T(.24, -.01, .11) @ R('Y', -90), .075, .44, 'cream' if L else 'blue'))
    g.add(gearcase(F @ T(0, 0, .04), (-.13, .22), .12, (.12, .20), .095, .08))
    g.add(tube(xf(F, [(-.24, -.20, .11), (-.30, -.05, .17), (-.26, .12, .16), (-.16, .22, .15)]), .026, 8, 'hose', rib=.03, collars=[0, 1]))
    put(m, 'Mantle_Hangers', g, s, 'mantle')


def shin(m, s):
    g = ring(.20, .39, -.235, .235, .025, 28, frame(KNE, KAX, SH), 'steel')
    g.add(beam(sh(.26), sh(LSH - .18), (.31, .32), (.27, .28), x=KAX, nu=7, nv=18, mid=(.25, .27)))
    g.add(lug(xf(LEGI, CYL['kne_L']['b']), KAX, -TF * .6 - SF, .13, .24, .05, .22))
    g.add(lug(xf(LEGI, CYL['ham_L']['b']), KAX, SF, .13, .24, .05, .24))
    for n in ('ach', 'ach2'):
        g.add(lug(xf(LEGI, CYL[n + '_L']['a']), X, SF, .12, .21, .045, .26))
    # dust gaiter: the ankle works inside a ribbed rubber sleeve
    P = []
    for i in range(9):
        z = .10 + .062 * i
        P += [(.375 - .008 * i, z), (.44 - .010 * i, z + .018), (.44 - .010 * i, z + .036), (.375 - .008 * i, z + .052)]
    g.add(lathe([(.30, .08)] + P + [(.31, .68), (.31, .72, 'steel'), (.27, .74)], 26, frame(ANK, -SH, SF), 'rubber'))
    for o, mt in ((-.36, 'hosered'), (.36, 'hose')):
        g.add(tube([sh(.10, -.26, o), sh(.45, -.32, o * 1.12), sh(.85, -.30, o * 1.12), sh(1.22, -.18, o * .9)], .040, 9, mt, rib=.046, collars=[0, 1]))
    put(m, 'Shin_Frame', g, s, 'shin')
    # poleyn: a deep keeled cap over the knee, with a lower lame
    kc = Arch([KNE + SF * .30 - SH * .56, KNE + SF * .66 - SH * .38, KNE + SF * .82 - SH * .02, KNE + SF * .74 + SH * .34, KNE + SF * .55 + SH * .54], KAX, [.24, .50, .56, .46, .26], [.10, .30, .36, .28, .10], n=2.2, out=SF,
              bumps=[(.45, .5, .3, .10, .05)])
    g = shell(kc, .06, .13, .55, su=[(.62, .030, .024)], bead=.046, mat='red' if s > 0 else 'cream', label='poleyn' + sd(s), feats=[feat('hatch', .34, .5, .26, .34, .07)] + slots(.82, .5, 4, .085, .12, .034, 'v'))
    for u, v in ((.30, .13), (.30, .87)):
        g.add(bolt(kc.frame(u, v, .002), .028))
    for e in (-1, 1):
        g.add(beam(KNE + KAX * e * .30 + SF * .30, kc.at(.42, .5 + e * .30, -.07), (.05, .09), x=SH, nu=2, nv=8, cap=.012, mat='steel'))
    put(m, 'Knee_Armor', g, s, 'shin')
    cylinder(m, 'ach', s, 'Shin', 'Foot')
    cylinder(m, 'ach2', s, 'Shin', 'Foot')


def foot(m, s):
    L = s > 0
    # ---- structure: ankle cup, a cast spider, four suspended pads
    g = ball(ANK, .29, Z, 'bronze', 9, 24)
    g.add(lathe([(.0, -.50), (.46, -.50), (.50, -.46), (.50, -.30), (.38, -.24), (.355, -.05), (.33, -.03), (.30, -.10)], 28, T(*ANK), 'frame'))
    g.add(bolt_ring(T(*(ANK + v3(0, 0, -.30))), .44, 12, .026))
    g.add(solid(Loft([(0, 1.02, .46), (0, .55, .50), (0, .0, .50), (0, -.60, .44), (0, -1.12, .34)], [(.26, .17), (.42, .20), (.50, .20), (.46, .18), (.30, .12)], 3.2, x=X), 12, 20, .05, 'frame'))
    pads = [(.56, -.80), (-.52, -.80), (.60, .42), (-.55, .42), (0, -1.18)]
    for x, y in pads:
        g.add(beam((x * .35, y * .72, .44), (x, y, .36), (.13, .10), (.15, .08), x=(0, 1, 0) if abs(x) > .1 else X, nu=3, nv=12, cap=.02))
        F = T(x, y, 0) @ R('Z', math.degrees(math.atan2(x, -y)))
        g.add(lathe([(.10, .36), (.17, .34), (.17, .26), (.12, .24)], 16, F, 'steel'))
        for k in range(3):
            g.add(ring(.10, .155 - .012 * k, .225 + .030 * k, .243 + .030 * k, .004, 14, F, 'rubber'))
        g.add(solid(Loft([(0, .30, .13), (0, .0, .13), (0, -.33, .13)], [(.27, .10), (.33, .10), (.24, .09)], 4., x=X), 5, 16, .03, 'rubber').xf(F))
        for k in range(4):
            g.add(box(.58 - .05 * abs(k - 1.5), .085, .075, .014, F @ T(0, -.25 + .165 * k, .0375), 'rubber'))
    for y in (.96,):
        for e in (-1, 1):
            n = 'ach_L' if e < 0 else 'ach2_L'
            g.add(lug(xf(LEGI, CYL[n]['b']), X, -Z - Y * .4, .12, .20, .045, .20))
    put(m, 'Foot_Frame', g, s, 'foot')
    # ---- hoof: a great domed toe with side cheeks tucked beneath its edges
    toe = Sub(HOOF, ([.06, .02, .0, .02, .06], [.955, .99, .985, .99, .955]), (.262, .738))
    f = [feat('hatch', .40, .5, .36, .50, .11), feat('groove', .66, .24, .44, .40, .11), feat('groove', .66, .76, .44, .40, .11)] if L else \
        [feat('hatch', .44, .28, .34, .40, .10), feat('groove', .50, .62, .56, .62, .14)]
    g = shell(toe, .080, .19, .10, su=[(.235, .036, .03)], feats=f + slots(.895, .5, 7, .115, .19, .050, 'v'), bead=.062, mat='ivory', label='hoof' + sd(s))
    for u, v in ((.14, .10), (.14, .90), (.55, .035), (.55, .965), (.85, .035), (.85, .965)):
        g.add(bolt(toe.frame(u, v, .002), .032))
    put(m, 'Hoof_Armor', g, s, 'foot')
    for e in (-1, 1):
        a, b = (.075, .285) if e < 0 else (.715, .925)
        ck = Offset(Sub(HOOF, ([.30, .22, .20], [.95, .93, .95]) if e > 0 else ([.20, .22, .30], [.95, .93, .95]), (a, b)), -.075)
        col = {(1, 1): 'ivory', (1, -1): 'cream', (-1, 1): 'green', (-1, -1): 'ivory'}[(s, e)]
        g = shell(ck, .060, .17, .16, su=[(.60, .032, .026)], feats=[feat('hatch', .34, .5, .24, .36, .06)] + slots(.80, .5, 4, .11, .16, .046, 'v'), bead=.048, mat=col, label='hoofside' + sd(s) + ('o' if e > 0 else 'i'))
        for u, v in ((.12, .10), (.12, .90), (.90, .08), (.90, .92)):
            g.add(bolt(ck.frame(u, v, .002), .028))
        put(m, 'Hoof_Cheek_' + ('out' if e > 0 else 'in') + '_Armor', g, s, 'foot')
    # brackets from the casting to the shells
    g = Geo()
    for v, r in ((.34, .5), (.66, .5), (.18, .62), (.82, .62), (.5, .56)):
        e = HOOF.at(r, v, -.14 if .27 < v < .73 else -.19)
        a = v3(e[0] * .45, e[1] * .45, .52)
        g.add(beam(a, e, (.08, .06), (.10, .05), x=Z, nu=3, nv=10, cap=.012, mat='steel'))
        g.add(box(.20, .20, .035, .010, frame(e, -HOOF.frame(r, v)[:3, 2], Z), 'frame'))
    g.add(ring(.60, .70, 1.44, 1.52, .015, 32, T(0, .02, 0) @ S(1, 1, 1), 'frame'))
    put(m, 'Hoof_Brackets', g, s, 'foot')
    # climbing rungs up the outside of the left hoof, for the ground crew
    if L:
        g = Geo()
        for u in (.40, .58, .76):
            g.add(rung(Offset(Sub(HOOF, (0, 1), (0, 1)), -.075).frame(u, .905, 0), .28, .09, .018))
        put(m, 'Hoof_Rungs', g, s, 'foot')


SPD0, SPD1 = v3(0, 1.08, .50), v3(0, 2.02, .36)
cyl_def(CYL, 'spd', 'foot_{S}', lw((0, .84, 1.16)), 'spade_{S}', lw((0, 1.52, .66)), .078, (.80, 1.20), pin=LEG[:3, 0], pair=True, port=(0, 1, 0))


def spade(m, s):
    """recoil spade: folds up to walk, stamps down to fire"""
    d = unit(SPD1 - SPD0)
    n = unit(np.cross(X, d))
    n = n if n[2] > 0 else -n
    g = bearing(frame(SPD0, X, Z), .135, .60, 'bronze', 'frame', 6)
    g.add(beam(SPD0 + d * .06, SPD0 + d * .78, (.17, .12), (.13, .09), x=X, nu=4, nv=14))
    for e in (-1, 1):
        g.add(beam(SPD0 + X * e * .20 + d * .05, SPD0 + X * e * .36 + d * .84, (.05, .08), (.05, .07), x=X, nu=3, nv=10, mat='steel'))
    g.add(lug(xf(LEGI, CYL['spd_L']['b']), X, -n, .11, .19, .045, .24))
    bl = Arch([SPD1 + v3(0, -.20, .46), SPD1 + v3(0, -.02, .28), SPD1 + v3(0, .10, .02), SPD1 + v3(0, .13, -.20)], X, [.34, .50, .54, .46], [.05, .12, .14, .08], n=2.6, out=(0, 1, .3))
    g.add(shell(bl, .055, .13, .22, bead=.036, mat='cream', label='spade' + sd(s), feats=[feat('groove', .45, .5, .22, .52, .06)]))
    for x in (-.34, -.12, .12, .34):
        g.add(solid(Loft([SPD1 + v3(x, .09, .10), SPD1 + v3(x, .15, -.10), SPD1 + v3(x * 1.04, .16, -.30)], [(.055, .045), (.05, .04), (.018, .014)], 3, x=X), 4, 10, .006, 'steel'))
    put(m, 'Spade', g, s, 'spade')
    g = lug(xf(LEGI, CYL['spd_L']['a']), X, -Y, .11, .19, .045, .26)
    g.add(beam((0, .56, .52), (0, .56, 1.14), (.16, .10), (.12, .09), x=X, nu=3, nv=12))
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), .16, (0, .34), .13, .95, 7), .06, .012, fr(SPD0 + X * (e * .36) - X * .03, -Y, X), 'frame'))
    put(m, 'Spade_Mount', g, s, 'foot')
    cylinder(m, 'spd', s, 'Foot', 'Spade')


def pelvis(m):
    g = solid(Loft([(-.98, .30, 3.02), (-.60, .30, 3.08), (0, .30, 3.12), (.60, .30, 3.08), (.98, .30, 3.02)], [(.40, .34), (.44, .30), (.62, .32), (.44, .30), (.40, .34)], 3., x=Y), 14, 22, .05, 'frame')
    for s in (-1, 1):
        F = frame((s * 1.02, .30, 3.02), (s * .8, 0, -.45), Y)
        g.add(lathe([(.46, -.30), (.52, -.26), (.54, -.10), (.54, .02), (.50, .06), (.44, .04), (.42, -.04, 'dark'), (.40, -.10)], 30, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .055), .495, 14, .022))
        # hip swing rams, fore and aft
        for y in (-.42, 1.02):
            a, b = v3(s * .26, y * .92 + .02, 3.12), v3(s * 1.20, y, 2.82)
            B, RD = hydraulic(a, b, .085, Y, .56, 'frame', port=(0, 0, 1), ribs=2)
            g.add(B)
            g.add(RD)
            g.add(lug(a, Y, (0, 0, 1), .10, .18, .04, .20))
    # slewing ring: fixed race with teeth, on a cast drum
    C = T(0, .30, 0)
    g.add(lathe([(.70, 3.10), (1.02, 3.16), (1.10, 3.22), (1.10, 3.34), (1.24, 3.37), (1.24, 3.46), (1.16, 3.48), (.9, 3.48)], 48, C, 'frame'))
    for k in range(60):
        g.add(box(.045, .055, .085, .008, C @ R('Z', 6 * k) @ T(1.262, 0, 3.415), 'steel'))
    for k in range(10):
        g.add(prism([(0, 0), (.26, .16), (.26, .22), (0, .22)], .06, .01, C @ R('Z', 36 * k + 18) @ T(.98, .03, 3.13) @ R('X', 90), 'frame'))
    g.add(bolt_ring(C @ T(0, 0, 3.48), 1.10, 24, .024))
    m.put('Torso.Pelvis_Frame', g, 'pelvis')
    # belly: gyro housing, sump and coolers between the legs
    g = lathe([(0, 2.30), (.18, 2.30), (.30, 2.36), (.40, 2.50), (.44, 2.66), (.44, 2.82), (.50, 2.86), (.50, 2.94), (.40, 2.98)], 30, T(0, .28, 0), 'bronze')
    g.add(bolt_ring(T(0, .28, 2.94), .47, 14, .018))
    for a in (30, 90, 150, 210, 270, 330):
        g.add(prism([(0, 0), (.13, .10), (.10, .34), (0, .36)], .035, .007, T(0, .28, 2.44) @ R('Z', a) @ T(.36, .0175, 0) @ R('X', 90), 'frame'))
    g.add(finbox(fr((0, 1.06, 2.88), Z, Y), .72, .40, .20, 8))
    g.add(junction(fr((.0, -.36, 3.12), Z, -Y), .46, .24, .10, 'frame', 'cream', 4))
    for p, r, mt in [([(.30, -.38, 2.98), (.36, -.52, 2.74), (.32, -.30, 2.52), (.20, .02, 2.42)], .040, 'hose'), ([(-.24, -.38, 2.98), (-.36, -.50, 2.70), (-.38, -.20, 2.56), (-.32, .10, 2.52)], .040, 'hosered'),
                     ([(.40, 1.16, 2.76), (.46, 1.0, 2.52), (.30, .66, 2.42)], .046, 'hose'), ([(-.40, 1.16, 2.76), (-.48, .96, 2.50), (-.34, .60, 2.44)], .046, 'hose')]:
        g.add(tube(p, r, 9, mt, rib=r * 1.15, collars=[0, 1]))
    m.put('Internals.Gyro_and_Coolers', g, 'pelvis')
    # apron: three hung lames in front, a tail plate behind
    for i, (x, w, mt) in enumerate(((.02, .44, 'blue'), )):
        A = Arch([(x, -.52, 3.40), (x, -.80, 3.22), (x, -.96, 2.80), (x, -.92, 2.34), (x, -.74, 1.98)], X, [w * .74, w, w * 1.08, w * .92, w * .46], [.08, .20, .25, .20, .08], n=2.3, out=-Y)
        g = shell(A, .055, .14, .40, su=[(.34, .03, .026)], bead=.044, mat=mt, label='apron', feats=[feat('groove', .62, .5, .50, .44, .12), feat('hatch', .18, .5, .14, .34, .05)])
        for u, v in ((.10, .15), (.10, .85), (.42, .08), (.42, .92)):
            g.add(bolt(A.frame(u, v, .002), .026))
        g.add(cyl(.045, x - .30, x + .30, .01, 14, frame((0, -.56, 3.40), X, Z), 'steel'))
        for e in (-.22, .22):
            g.add(beam((x + e, -.20, 3.30), (x + e, -.58, 3.38), (.05, .07), x=X, nu=2, nv=8, cap=.01))
        m.put('Torso.Apron_Armor', g, 'apron')
    B = Arch([(0, 1.18, 3.34), (0, 1.52, 3.12), (0, 1.66, 2.72), (0, 1.56, 2.30)], X, [.52, .66, .62, .34], [.10, .22, .24, .10], n=2.4, out=Y)
    g = shell(B, .055, .15, .40, bead=.044, mat='ivory', label='tailplate', feats=[feat('hatch', .30, .5, .24, .44, .06)] + slots(.66, .5, 5, .10, .044, .44, 'u'))
    for u, v in ((.12, .12), (.12, .88), (.55, .06), (.55, .94)):
        g.add(bolt(B.frame(u, v, .002), .026))
    for e in (-.34, .34):
        g.add(beam((e, .78, 3.20), (e, 1.30, 3.12), (.06, .08), x=X, nu=2, nv=8, cap=.01))
    m.put('Torso.Tail_Armor', g, 'pelvis')


def build(m):
    pelvis(m)
    for s in (1, -1):
        thigh(m, s)
        mantle(m, s)
        shin(m, s)
        foot(m, s)
        spade(m, s)
