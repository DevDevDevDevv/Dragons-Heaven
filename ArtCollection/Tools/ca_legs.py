"""Castellan legs: hip casting with its skirts, plated thighs, knee cops, bell shins with a cooling pack in the calf, two-part armoured feet"""
from ca_common import *


def put(m, name, g, s, bone):
    m.put(f'{name}_{sd(s)}', mir(g, s), f'{bone}_{sd(s)}')


def cylinder(m, n, s, a, b):
    ram(m, CYL, f'{n}_{sd(s)}', f'Legs.Ram_{n}_barrel_{sd(s)}', f'Legs.Ram_{n}_rod_{sd(s)}')


def ringnet(rows, f=lg):
    """rows of (height, [(x, y), ...]) in the leg's frame"""
    return [[f(x, y, z) for x, y in r] for z, r in rows]


# ---------------------------------------------------------------- pelvis
def pelvis(m):
    g = solid(Loft([(-.62, .14, 5.42), (-.30, .16, 5.46), (0, .17, 5.48), (.30, .16, 5.46), (.62, .14, 5.42)], [(.32, .30), (.34, .27), (.38, .30), (.34, .27), (.32, .30)], 3.4, x=Y), 12, 20, .04, 'frame')
    for s in (-1, 1):
        F = frame((s * .56, HIP[1], HIP[2]), (s, 0, 0), Z)
        g.add(lathe([(.30, -.10), (.36, -.06), (.37, .02), (.33, .05), (.27, .05), (.25, .01, 'dark'), (0, .01)], 28, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .05), .30, 12, .017))
        for n in ('wst', 'bak'):
            q = CYL[n + '_' + sd(s)]
            g.add(lug(q['a'], X, -Z, .095, .17, .040, .22))
    g.add(lathe([(.34, 5.66), (.42, 5.68), (.44, 5.74), (.44, 5.80), (.38, 5.84), (.30, 5.84), (.28, 5.78, 'dark'), (0, 5.78)], 30, T(0, .20, 0), 'frame'))
    g.add(bolt_ring(T(0, .20, 5.84), .37, 14, .016))
    g.add(gearcase(fr((-.12, .50, 5.36), Z, Y), (0, 0), .15, (.30, .03), .11, .10))
    g.add(pump(frame((-.34, .52, 5.24), (0, .2, 1), Y), .075, .26))
    m.put('Legs.Hip_Casting', g, 'pelvis')
    # belt: a folded band round the hips, buckle ahead
    rows = [[(0, -.60, 5.62), (.34, -.56, 5.62), (.66, -.30, 5.60), (.74, .16, 5.58)], [(0, -.70, 5.84), (.36, -.64, 5.84), (.72, -.34, 5.82), (.80, .16, 5.80)], [(0, -.62, 6.02), (.34, -.58, 6.02), (.66, -.30, 6.00), (.74, .16, 5.98)]]
    g, S_ = plate(sym(rows), -Y, mat='cream', label='belt', res=.13, feats=[feat('hatch', .52, .5, .16, .34, .05)] + slots(.52, .24, 4, .07, .20, .028, 'v') + slots(.52, .76, 4, .07, .20, .028, 'v'), bolts=[(.5, .04), (.5, .96), (.2, .34), (.2, .66)])
    for x in (-.5, .5):
        g.add(stayto(S_, (x, .02, 5.60), (x * 1.24, -.32, 5.80), .07, .04))
    m.put('Armor.Belt_Front', g, 'pelvis')
    rows = [[(0, .78, 5.54), (.36, .74, 5.54), (.68, .50, 5.56), (.76, .20, 5.56)], [(0, .90, 5.80), (.38, .84, 5.80), (.74, .56, 5.80), (.82, .20, 5.80)], [(0, .82, 6.00), (.36, .76, 6.00), (.68, .52, 5.99), (.76, .20, 5.98)]]
    g, S_ = plate(sym(rows), Y, mat='blue', label='beltrear', res=.13, feats=slots(.52, .5, 5, .075, .22, .030, 'v'), bolts=[(.5, .06), (.5, .94), (.5, .33), (.5, .67)])
    for x in (-.4, .4):
        g.add(stayto(S_, (x, .40, 5.60), (x, .80, 5.78), .07, .04))
    m.put('Armor.Belt_Rear', g, 'pelvis')
    # fork plate: a narrow keel in front of the hips
    rows = [[(0, -.70, 5.60), (.17, -.62, 5.60), (.27, -.44, 5.58)], [(0, -.84, 5.28), (.19, -.72, 5.28), (.30, -.46, 5.28)], [(0, -.74, 4.86), (.15, -.63, 4.88), (.24, -.38, 4.94)], [(0, -.44, 4.60), (.09, -.36, 4.62), (.15, -.20, 4.70)]]
    g, S_ = plate(sym(rows), -Y, mat='red', label='fork', feats=[feat('groove', .30, .33, .20, .10, .03), feat('groove', .30, .67, .20, .10, .03)], bolts=[(.06, .12), (.06, .88), (.62, .1), (.62, .9)])
    for z in (5.40, 5.00):
        g.add(stayto(S_, (0, -.12, z + .06), (0, -.70, z), .10, .05))
    m.put('Armor.Fork_Plate', g, 'pelvis')


def skirts(m):
    # each hangs on its own hinge at the belt
    for s in (1, -1):
        L = s > 0
        # front: a long folded tasset with a second plate lapped over its lower half
        o = v3(.52, -.62, 5.60)
        rows = [[(.27, -.70, 5.62), (.52, -.74, 5.62), (.86, -.56, 5.60)], [(.26, -.90, 5.22), (.56, -.97, 5.20), (.98, -.72, 5.20)], [(.30, -.92, 4.66), (.62, -1.00, 4.62), (1.02, -.74, 4.66)], [(.40, -.84, 4.34), (.66, -.90, 4.26), (.94, -.70, 4.38)]]
        g, S_ = plate(rows, -Y, mat='ivory' if L else 'green', label='tasset' + sd(s), feats=[feat('hatch', .30, .28, .30, .20, .05), feat('groove', .66, .72, .34, .22, .05)] + slots(.30, .72, 4, .07, .030, .16, 'u'), bolts=CORN)
        b = Offset(Sub(S_, (.50, .97), (.06, .52)), .045)
        g.add(plate(b, -Y, t=.030, mat='cream' if L else 'ivory', label='tassetb' + sd(s), bolts=CORN, br=.016, corner=.1)[0])
        for x, z in ((.40, 5.30), (.78, 5.30), (.45, 4.80), (.80, 4.80)):
            g.add(stayto(S_, (x, -.60 + .05, z), (x, -.90 + .16 * max(0, x - .6), z), .08, .035))
        g.add(solid(Loft([(.42, -.60, 5.56), (.44, -.66, 5.1), (.48, -.62, 4.62)], [(.035, .045)] * 3, 3.4, x=X), 8, 8, .01, 'frame'))
        g.add(solid(Loft([(.80, -.50, 5.56), (.83, -.58, 5.1), (.84, -.55, 4.66)], [(.035, .045)] * 3, 3.4, x=X), 8, 8, .01, 'frame'))
        g.add(cyl(.045, -.34, .34, .008, 14, frame(o + v3(.06, .04, .0), unit(v3(.96, .22, 0)), Z), 'steel'))
        put(m, 'Armor.Tasset_Front', g, s, 'skirt_f')
        # side: a rounded drum-shaped plate, with stowage on it
        A = Arch([(.80, .16, 5.92), (1.06, .16, 5.74), (1.27, .15, 5.30), (1.36, .14, 4.74), (1.34, .13, 4.30)], Y, [.30, .42, .52, .50, .34], [.06, .14, .20, .19, .10], n=2.6, out=X)
        g = shell_(A, .055, .15, .08, su=[(.70, .028, .022)], bead=.044, mat='green' if L else 'cream', label='skirt' + sd(s), feats=[feat('hatch', .42, .5, .40, .46, .09), feat('groove', .84, .5, .20, .44, .06)])
        for u, v in ((.20, .12), (.20, .88), (.62, .06), (.62, .94), (.92, .15), (.92, .85)):
            g.add(bolt(A.frame(u, v, .002), .024))
        for z, x in ((5.50, 1.17), (4.86, 1.33)):
            g.add(stayto(A, (.88, .16, z + .05), (x - .04, .16, z), .26, .035, x=Y))
        g.add(beam((.84, .16, 5.66), (.95, .15, 4.70), (.20, .035), x=Y, nu=5, nv=10, cap=.01))
        g.add(cyl(.050, -.30, .30, .008, 14, frame((.84, .16, 5.72), Y, Z), 'steel'))
        hold = lambda y, z, x, w=.05: g.add(beam(A.at(*nearest(A, (x - .15, y, z)), -.03), (x, y, z), (w, .028), x=Y, nu=2, nv=5, cap=.004, mat='steel'))
        for y in (-.14, .16, .44):                               # the rack stands off the plate on arms
            for z, x in ((5.00, 1.40), (5.24, 1.37)) if L else ((5.02, 1.42), (5.22, 1.39)):
                hold(y, z, x)
            if L:
                hold(y, 4.87, 1.44, .06)
            else:
                hold(y, 5.36, 1.46)
        if L:                                                    # jerrycans strapped to it
            for k, y in enumerate((-.10, .18, .44)):
                F = T(1.44, y - .02, 5.10) @ R('Y', 7)
                g.add(box(.17, .22, .42, .035, F, ('red', 'cream', 'green')[k]))
                g.add(tube(xf(F, [(0, -.07, .20), (0, -.05, .27), (0, .05, .27), (0, .07, .20)]), .013, 6, 'steel'))
                g.add(cyl(.030, .20, .25, .005, 10, F @ T(0, .075, 0), 'bronze'))
            g.add(box(.20, .82, .035, .008, T(1.44, .17, 4.87) @ R('Y', 7), 'steel'))
            for z in (5.00, 5.22):
                g.add(box(.012, .82, .035, .003, T(1.545, .17, z) @ R('Y', 7), 'canvas'))
        else:                                                    # a tool box and a rolled tarpaulin
            F = T(1.46, .14, 5.10) @ R('Y', 7)
            g.add(box(.16, .54, .34, .03, F, 'red'))
            g.add(box(.012, .46, .02, .004, F @ T(.082, 0, .06), 'steel'))
            for y in (-.16, .16):
                g.add(box(.03, .06, .08, .008, F @ T(.085, y, .06), 'bronze'))
            g.add(solid(Loft([(1.50, -.26, 5.40), (1.50, .0, 5.39), (1.50, .30, 5.39), (1.50, .56, 5.40)], [(.095, .09), (.11, .10), (.105, .10), (.09, .085)], 2.1, x=X), 14, 14, .03, 'canvas'))
            for y in (-.08, .38):
                g.add(ring(.100, .118, -.02, .02, .004, 18, frame((1.50, y, 5.39), Y, Z), 'leather'))
        put(m, 'Armor.Skirt_Side', g, s, 'skirt_s')
        # rear: folded plate with an exhaust grille
        rows = [[(.10, .82, 5.58), (.44, .80, 5.58), (.78, .58, 5.58)], [(.10, 1.06, 5.12), (.50, 1.04, 5.12), (.92, .76, 5.14)], [(.18, 1.10, 4.58), (.54, 1.08, 4.52), (.92, .80, 4.62)]]
        g, S_ = plate(rows, Y, mat='blue' if L else 'ivory', label='tail' + sd(s), feats=slots(.40, .30, 6, .075, .032, .24, 'u') + [feat('groove', .62, .74, .44, .22, .06)], bolts=CORN)
        for x, z in ((.34, 5.30), (.66, 5.30), (.40, 4.80), (.70, 4.80)):
            g.add(stayto(S_, (x, .62, z + .04), (x, 1.00 - .3 * max(0, x - .5), z), .08, .035))
        g.add(solid(Loft([(.36, .66, 5.56), (.38, .70, 5.1), (.42, .68, 4.72)], [(.035, .045)] * 3, 3.4, x=X), 8, 8, .01, 'frame'))
        g.add(solid(Loft([(.66, .60, 5.56), (.69, .64, 5.1), (.71, .62, 4.72)], [(.035, .045)] * 3, 3.4, x=X), 8, 8, .01, 'frame'))
        g.add(cyl(.045, -.30, .30, .008, 14, frame((.44, .74, 5.58), unit(v3(1, -.2, 0)), Z), 'steel'))
        put(m, 'Armor.Tasset_Rear', g, s, 'skirt_r')


# ---------------------------------------------------------------- thigh
def thigh(m, s):
    L = s > 0
    g = ball(HIP, .27, KNE - HIP, 'bronze', 9, 26)
    g.add(ring(.10, .215, .16, .30, .02, 24, frame(HIP, KNE - HIP, X), 'steel'))
    g.add(beam(lg(0, 0, 5.12), lg(0, 0, 3.62), (.24, .27), (.20, .23), x=KAX, nu=8, nv=18, mid=(.19, .22)))
    for z in (4.90, 4.40, 3.95):
        g.add(box(.52, .58, .07, .02, frame(lg(0, 0, z), unit(HIP - KNE), KAX), 'steel'))
    g.add(clevis(KNE, KAX, HIP - KNE, .30, .36, .085, .62))
    g.add(bearing(frame(KNE, KAX, Z), .235, .62, 'bronze', 'frame', 9))
    g.add(lug(CYL['kne_L']['a'], KAX, FWD, .125, .215, .050, .20))
    for o, mt_ in ((-.27, 'hosered'), (.27, 'hose')):
        g.add(tube([lg(o * .9, .12, 5.12), lg(o * 1.1, .26, 4.72), lg(o * 1.1, .30, 4.0), lg(o, .30, 3.5), lg(o * 1.1, .28, 3.1)], .034, 9, mt_, rib=.040, collars=[0, 1]))
    put(m, 'Legs.Thigh_Frame', g, s, 'thigh')
    cylinder(m, 'kne', s, 'Thigh', 'Shin')
    # front half: a rounded cuisse; back half: two folded cheeks, open behind for the ram
    C = Loft([lg(0, .0, 5.06), lg(0, .0, 4.74), lg(0, .0, 4.20), lg(0, .0, 3.72)], [(.36, .32, .40, .34), (.47, .39, .47, .44), (.45, .39, .45, .47), (.38, .35, .38, .42)], [2.5, 2.8, 2.8, 2.6], x=KAX, y=FWD * -1, phase=.25)
    k = Sub(C, ([.0, .0, .0], [1., .97, 1.]), (.17, .83))
    g = shell_(k, .050, .15, .05, su=[(.60, .028, .022)], bead=.042, mat='ivory' if L else 'cream', label='cuisse' + sd(s),
               feats=[feat('hatch', .34, .5, .36, .34, .08), feat('groove', .34, .20, .40, .24, .07), feat('groove', .34, .80, .40, .24, .07)] + slots(.80, .74, 3, .065, .028, .18, 'u'))
    for u, v in ((.07, .10), (.07, .90), (.50, .04), (.50, .96), (.92, .08), (.92, .92), (.07, .5), (.92, .5)):
        g.add(bolt(k.frame(u, v, .002), .023))
    for z in (4.90, 4.40, 3.95):
        for o in (-1, 1):
            g.add(stayto(k, lg(o * .22, 0, z), lg(o * .38, -.04, z), .05, .035, x=FWD))
        g.add(stayto(k, lg(0, -.22, z), lg(0, -.42, z), .08, .035, x=KAX))
    put(m, 'Armor.Thigh_Cuisse', g, s, 'thigh')
    rows = ringnet([(4.86, [(.46, -.18), (.53, .06), (.44, .36)]), (4.42, [(.49, -.24), (.58, .06), (.47, .42)]), (3.90, [(.44, -.20), (.50, .06), (.40, .38)])])
    g, S_ = plate(rows, KAX, t=.040, mat='green' if L else 'blue', label='cheek' + sd(s), corner=.12, feats=[feat('hatch', .52, .26, .46, .20, .05), feat('groove', .52, .75, .46, .20, .05)], bolts=CORN)
    for u in (.2, .8):
        for v in (.25, .75):
            g.add(cyl(.026, -.12, -.02, .005, 10, S_.frame(u, v, 0), 'steel'))
    put(m, 'Armor.Thigh_Cheek', g, s, 'thigh')


# ---------------------------------------------------------------- shin
def shin(m, s):
    L = s > 0
    g = ring(.14, .27, -.15, .15, .018, 28, frame(KNE, KAX, Z), 'steel')
    g.add(beam(lg(0, .02, 3.12), lg(0, .06, 1.32), (.23, .26), (.17, .19), x=KAX, nu=9, nv=18, mid=(.18, .21)))
    g.add(lug(CYL['kne_L']['b'], KAX, FWD, .125, .215, .050, .26))
    g.add(clevis(ANK, KAX, KNE - ANK, .22, .30, .070, .48))
    g.add(bearing(frame(ANK, KAX, Z), .18, .50, 'bronze', 'frame', 8))
    for n in ('ank_L', 'anki_L'):
        g.add(lug(CYL[n]['a'], KAX, -FWD, .090, .150, .036, .16))
    g.add(lug(CYL['ach_L']['a'], KAX, FWD, .105, .180, .042, .20))
    for z in (2.75, 2.15, 1.62):
        g.add(box(.62, .60, .06, .02, frame(lg(0, .02, z), unit(KNE - ANK), KAX), 'steel'))
    for o, mt_ in ((-.25, 'hose'), (.25, 'hosered')):
        g.add(tube([lg(o, .20, 3.0), lg(o * 1.2, .30, 2.5), lg(o * 1.15, .30, 1.8), lg(o * 1.0, .28, 1.2), lg(o * 1.1, .22, .82)], .032, 9, mt_, rib=.038, collars=[0, 1]))
    put(m, 'Legs.Shin_Frame', g, s, 'shin')
    for n in ('ank', 'anki', 'ach'):
        cylinder(m, n, s, 'Shin', 'Foot')
    # greave: folded, with a sharp keel, flaring into a bell over the ankle
    rows = ringnet([(3.02, [(-.42, .06), (-.36, -.30), (0, -.44), (.38, -.30), (.46, .06)]), (2.55, [(-.48, .08), (-.42, -.42), (0, -.60), (.46, -.42), (.55, .08)]),
                    (1.95, [(-.52, .10), (-.46, -.48), (0, -.68), (.52, -.48), (.64, .10)]), (1.32, [(-.58, .12), (-.52, -.60), (0, -.84), (.60, -.60), (.74, .12)]), (.98, [(-.62, .14), (-.58, -.70), (0, -.98), (.68, -.70), (.82, .14)])])
    g, S_ = plate(rows, FWD, t=.060, mat='ivory' if L else 'cream', label='greave' + sd(s), su=[(.615, .030, .024)], fold=.07,
                  feats=[feat('hatch', .34, .37, .50, .30, .07), feat('groove', .34, .64, .50, .30, .07), feat('hatch', .80, .87, .40, .34, .07)] + slots(.80, .14, 5, .075, .032, .30, 'u') + slots(.36, .885, 5, .075, .030, .26, 'u'),
                  bolts=[(.05, .10), (.05, .90), (.05, .40), (.05, .60), (.55, .04), (.55, .96), (.94, .06), (.94, .94), (.94, .40), (.94, .60)])
    for z in (2.75, 2.15, 1.62):
        g.add(stayto(S_, lg(0, -.22, z), lg(0, -.56 - .06 * (z < 2), z), .12, .04, x=KAX))
        for o in (-1, 1):
            g.add(stayto(S_, lg(o * .26, 0, z), lg(o * (.50 if o < 0 else .56), .0, z), .05, .04, x=FWD))
    put(m, 'Armor.Greave', g, s, 'shin')
    # calf: a rounded cooling pack with two ducted fans' worth of louvres and a thruster under it
    C = Loft([lg(.03, .30, 2.98), lg(.03, .36, 2.62), lg(.04, .38, 2.00), lg(.05, .36, 1.40), lg(.05, .34, 1.12)], [(.32, .22), (.46, .42), (.53, .50), (.58, .50), (.60, .46)], [2.4, 2.6, 2.8, 3.0, 3.0], x=KAX, y=-FWD, phase=.25)
    for q, (v0, v1) in ((1, (.56, .80)), (-1, (.20, .44))):      # two doors either side of the ram
        k = Sub(C, (.0, 1.), (v0, v1))
        lab = ('calfo' if (POSX := (C.at(.5, (v0 + v1) / 2) - lg(0, 0, 2))[0]) > 0 else 'calfi') + sd(s)
        g = shell_(k, .048, .14, .06, bead=.040, mat='blue' if L else 'green', label=lab, feats=slots(.30, .5, 7, .072, .034, .34, 'u') + [feat('hatch', .74, .5, .38, .36, .08)])
        for u, v in CORN:
            g.add(bolt(k.frame(u, v, .002), .022))
        for u in (.22, .75):
            g.add(stay(lg(0, .10, 3.0 - 1.9 * u), k.at(u, .5, -.02), .05, .04, x=Z))
        put(m, f'Armor.Calf_{"Outer" if lab.startswith("calfo") else "Inner"}', g, s, 'shin')
    g = Geo()
    for o in (-.33, .37):
        F = frame(lg(o, .50, 1.50), v3(0, 0, -1) + FWD * -.38, KAX)
        g.add(lathe([(.075, -.30), (.105, -.28), (.110, -.12), (.085, -.08), (.085, .0), (.125, .16), (.145, .30), (.150, .38), (.138, .38), (.120, .28), (.065, .02, 'dark'), (0, .02, 'dark')], 22, F, 'bronze'))
        g.add(ring(.110, .134, .10, .13, .005, 22, F, 'steel'))
        g.add(tube([xf(F, (.09, 0, -.2)), xf(F, (.17, 0, -.05)), xf(F, (.14, 0, .12))], .016, 7, 'steel'))
        g.add(stay(lg(o * .5, .16, 1.62), xf(F, (0, 0, -.2)), .06, .06))
    put(m, 'Legs.Calf_Thrusters', g, s, 'shin')
    # knee cop: angular, standing proud, with a rounded boss at each side of the joint
    rows = ringnet([(3.92, [(-.16, -.50), (0, -.56), (.17, -.50)]), (3.62, [(-.30, -.50), (0, -.70), (.32, -.50)]), (3.20, [(-.36, -.44), (0, -.80), (.38, -.44)]), (2.84, [(-.28, -.52), (0, -.80), (.30, -.52)]), (2.56, [(-.12, -.66), (0, -.74), (.13, -.66)])])
    g, S_ = plate(rows, FWD, t=.055, mat='red' if L else 'ivory', label='knee' + sd(s), feats=[feat('groove', .40, .26, .34, .17, .04), feat('groove', .40, .74, .34, .17, .04)], bolts=[(.16, .16), (.16, .84), (.80, .2), (.80, .8)])
    for z in (3.40, 2.95):
        for o in (-.11, .11):
            g.add(stayto(S_, lg(o * .9, -.20, z - .1), lg(o, -.70, z), .045, .045, x=KAX, deep=-.085))
    put(m, 'Armor.Knee_Cop', g, s, 'shin')
    g = Geo()
    for o in (-1, 1):
        F = frame(lg(o * .37, 0, KNE[2]), KAX * o, Z)
        g.add(lathe([(.30, .0), (.33, .02), (.33, .07), (.27, .12), (.20, .13), (.18, .10, 'dark'), (.12, .10, 'bronze'), (.10, .14), (0, .15)], 28, F, 'cream' if (o > 0) == L else 'green'))
        g.add(bolt_ring(F @ T(0, 0, .12), .235, 8, .016))
    put(m, 'Armor.Knee_Bosses', g, s, 'thigh')


# ---------------------------------------------------------------- foot
def foot(m, s):
    L = s > 0
    c = lambda x, y, z: ANK * [1, 1, 0] + RY @ v3(x * FOOT, y * FOOT, 0) + v3(0, 0, z)
    g = ring(.10, .20, -.13, .13, .014, 24, frame(ANK, KAX, Z), 'steel')
    g.add(beam(c(0, .06, .92), c(0, -.02, .48), (.19, .24), (.30, .40), x=KAX, nu=4, nv=16))
    g.add(solid(Loft([c(0, .92, .30), c(0, .45, .34), c(0, -.20, .36), c(0, -.78, .28)], [(.30, .14), (.40, .20), (.42, .22), (.40, .14)], 3.6, x=KAX), 12, 20, .03, 'frame'))
    for n in ('ank_L', 'anki_L'):
        g.add(lug(CYL[n]['b'], KAX, (0, 0, -1), .085, .150, .036, .30))
    g.add(lug(CYL['ach_L']['b'], KAX, (0, 0, -1), .105, .180, .042, .26))
    g.add(cyl(.085, -.58, .58, .012, 18, frame(c(0, -.86, .27), KAX, Z), 'steel'))
    put(m, 'Legs.Foot_Frame', g, s, 'foot')
    # sole: rubber blocks on a steel pan
    g = prism([RY[:2, :2] @ p * FOOT for p in (np.array(q) for q in ((-.50, -.80), (.52, -.80), (.60, -.20), (.56, .60), (.40, 1.02), (-.36, 1.02), (-.52, .60), (-.56, -.20)))], .10, .02, T(ANK[0], ANK[1], .08), 'frame')
    for y in np.linspace(-.66, .88, 8):
        w = .92 if y < .5 else .92 - (y - .5) * .55
        g.add(box(w * FOOT, .135, .11, .022, T(*c(0.01, y, .055)) @ R('Z', YAW), 'rubber'))
    put(m, 'Legs.Foot_Sole', g, s, 'foot')
    # instep: folded saddle over the arch, heel cup behind, side cheeks
    rows = [[c(x, y, z) for x, y, z in r] for r in ([(-.44, .26, .30), (-.34, .14, .72), (0, .06, .92), (.36, .14, .72), (.48, .26, .30)], [(-.58, -.18, .22), (-.42, -.30, .62), (0, -.38, .80), (.46, -.30, .62), (.62, -.18, .22)],
                                                    [(-.62, -.72, .18), (-.46, -.78, .44), (0, -.84, .56), (.48, -.78, .44), (.66, -.72, .18)])]
    # leave the ankle's own room: the saddle starts ahead of the pivot
    rows[0] = [p + FWD * .26 for p in rows[0]]
    g, S_ = plate(rows, Z, t=.055, mat='cream' if L else 'ivory', label='instep' + sd(s), feats=[feat('hatch', .60, .37, .28, .26, .05), feat('groove', .60, .63, .28, .26, .05)] + slots(.55, .10, 4, .07, .030, .16, 'u') + slots(.55, .90, 4, .07, .030, .16, 'u'),
                  bolts=[(.12, .12), (.12, .88), (.90, .06), (.90, .94), (.90, .30), (.90, .70)])
    put(m, 'Armor.Foot_Instep', g, s, 'foot')
    H = Arch([c(0, .52, .92), c(0, .86, .82), c(0, 1.10, .52), c(0, 1.18, .16)], KAX, [.34, .48, .59, .61], [.22, .44, .68, .72], n=2.8, out=-FWD + Z * .4)
    g = shell_(H, .055, .13, .05, bead=.040, mat='green' if L else 'red', label='heel' + sd(s), feats=[feat('hatch', .55, .5, .28, .34, .06)] + slots(.62, .16, 4, .065, .028, .16, 'u') + slots(.62, .84, 4, .065, .028, .16, 'u'))
    for u, v in ((.14, .14), (.14, .86), (.88, .06), (.88, .94), (.88, .36), (.88, .64)):
        g.add(bolt(H.frame(u, v, .002), .022))
    for o in (-.22, .22):
        g.add(stayto(H, c(o, .50, .40), c(o, 1.08, .46), .05, .05, x=KAX))
    put(m, 'Armor.Foot_Heel', g, s, 'foot')
    # toe: hinged ahead of the arch, split into two blunt hooves with a gap between
    g = Geo()
    a = Geo()
    for o, w0, w1, lx in ((-1, -.58, -.035, 1.52), (1, .035, .64, 1.60)):
        g.add(solid(Loft([c((w0 + w1) / 2, -.90, .26), c((w0 + w1) / 2 + .01, -1.24, .20), c((w0 + w1) / 2 + .02, -1.50, .16)], [(.20, .11), (.20, .09), (.15, .06)], 3.4, x=KAX), 7, 16, .02, 'frame'))
        g.add(cyl(.12, (w0 + .06) * FOOT, (w1 - .06) * FOOT, .015, 18, frame(c(0, -.86, .27), KAX, Z), 'frame'))
        for y in (-.98, -1.16, -1.34, -1.50):
            g.add(box((w1 - w0) * .82 * FOOT, .13, .10, .022, T(*c((w0 + w1) / 2, y, .055)) @ R('Z', YAW), 'rubber'))
        q = lambda x, y, z: c(x, y, z)
        mid = (w0 + w1) / 2
        rows = [[q(w0, -.80, .14), q(w0 + .06, -.80, .42), q(mid, -.80, .50), q(w1 - .05, -.80, .44), q(w1, -.80, .16)],
                [q(w0 + .01, -1.14, .12), q(w0 + .08, -1.14, .36), q(mid + .01, -1.16, .44), q(w1 - .05, -1.16, .38), q(w1, -1.16, .14)],
                [q(w0 + .07, -lx + .04, .10), q(w0 + .13, -lx - .02, .22), q(mid + .02, -lx - .06, .27), q(w1 - .07, -lx - .04, .23), q(w1 - .02, -lx, .10)]]
        h, S_ = plate(rows, Z, t=.050, mat='ivory' if (o > 0) == L else 'cream', label=f'toe{"o" if o > 0 else "i"}' + sd(s), res=.12, feats=[feat('groove', .40, .5, .30, .24, .05)], bolts=[(.12, .30), (.12, .70), (.86, .34), (.86, .66)], br=.018)
        a.add(h)
    put(m, 'Legs.Toe_Frame', g, s, 'toe')
    put(m, 'Armor.Toe_Caps', a, s, 'toe')


def build(m):
    pelvis(m)
    skirts(m)
    for s in (1, -1):
        thigh(m, s)
        shin(m, s)
        foot(m, s)
