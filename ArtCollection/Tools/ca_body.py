"""Castellan body: waist turntable and belly lames, chest casting, breast and flank plates round the hatch, shoulder decks, collar"""
from ca_common import *


def waist(m):
    g = lathe([(0, 5.86), (.36, 5.86), (.40, 5.88), (.40, 5.96), (.34, 5.99), (.30, 5.99), (.27, 6.05, 'bronze'), (.27, 6.12, 'bronze'), (.22, 6.14), (.20, 6.20), (0, 6.20)], 32, T(0, .22, 0), 'steel')
    g.add(bolt_ring(T(0, .22, 5.99), .35, 14, .015))
    for z in (6.24, 6.42):
        g.add(vertebra((0, .24, z), Z, 1.15)[0])
    for x, y in ((-.24, .02), (.24, .02), (-.20, .50), (.20, .50)):
        g.add(cyl(.045, 6.02, 6.50, .012, 12, T(x, y, 0), 'frame'))
        g.add(spring((x, y, 6.06), (x, y, 6.46), .068, .014, 5, 6, 'steel'))
    for s in (-1, 1):
        g.add(tube([(s * .30, .30, 5.92), (s * .46, .36, 6.10), (s * .48, .38, 6.40), (s * .36, .36, 6.66)], .042, 10, 'hosered' if s > 0 else 'hose', rib=.050, collars=[0, 1]))
        g.add(tube([(s * .26, -.10, 5.94), (s * .38, -.22, 6.14), (s * .36, -.22, 6.42), (s * .28, -.10, 6.66)], .034, 9, 'hose', rib=.040, collars=[0, 1]))
    m.put('Internals.Waist_Column', g, 'waist')
    for n in ('wst', 'bak'):
        for S_ in 'LR':
            ram(m, CYL, f'{n}_{S_}', f'Internals.Ram_{n}_barrel_{S_}', f'Internals.Ram_{n}_rod_{S_}')
    # belly: rounded lames lapped like a lobster's tail; two ride on the waist, the top one on the chest
    for k, (z, y, w, bone, mt) in enumerate(((6.16, -.56, .60, 'waist', 'cream'), (6.45, -.68, .65, 'waist', 'ivory'), (6.74, -.82, .70, 'chest', 'green'))):
        A = Arch([(0, y + .02, z + .22), (0, y - .05, z + .08), (0, y - .06, z - .08), (0, y + .02, z - .20)], X, [w * .96, w, w * 1.02, w], [.36, .42, .43, .38], n=2.7, out=-Y)
        g = shell_(A, .045, .13, .06, bead=.034, mat=mt, label=f'belly{k}', feats=[feat('hatch', .5, .5, .17, .40, .05)] + slots(.5, .24, 4, .07, .17, .030, 'v') + slots(.5, .76, 4, .07, .17, .030, 'v'))
        for u, v in ((.5, .06), (.5, .94), (.22, .36), (.22, .64)):
            g.add(bolt(A.frame(u, v, .002), .019))
        for s in (-1, 1):
            g.add(stayto(A, (s * .20, 0 if k < 2 else -.1, z + .04), (s * .28, y, z), .06, .035))
        m.put(f'Armor.Belly_{k + 1}', g, bone)


def casting(m):
    """the chest's skeleton: floor casting, two side frames, shoulder trunnions, rear bulkhead"""
    g = solid(Loft([(0, -1.10, 6.86), (0, -.70, 6.80), (0, .0, 6.76), (0, .62, 6.80), (0, .92, 6.86)], [(.50, .10), (.74, .16), (.86, .20), (.80, .18), (.62, .12)], 3.8, x=X), 12, 24, .03, 'frame')
    for n in ('wst', 'bak'):
        for S_ in 'LR':
            g.add(lug(CYL[f'{n}_{S_}']['b'], X, Z, .095, .16, .040, .16))
    g.add(lathe([(0, 6.50), (.26, 6.50), (.32, 6.54), (.32, 6.62), (.40, 6.66), (.40, 6.74), (0, 6.74)], 28, T(0, .24, 0), 'frame'))
    m.put('Internals.Chest_Floor', g, 'chest')
    g = Geo()
    for s in (-1, 1):
        q = lambda x, y, z: v3(s * x, y, z)
        g.add(beam(q(.78, .30, 6.84), q(.80, .34, 9.06), (.09, .17), (.09, .15), x=X, nu=8, nv=14))
        g.add(beam(q(.78, -.66, 6.86), q(.82, -.62, 8.94), (.07, .10), (.07, .09), x=X, nu=8, nv=12))
        g.add(beam(q(.80, -.80, 9.02), q(.80, .70, 9.06), (.07, .08), x=X, nu=5, nv=12))
        g.add(beam(q(.80, -.62, 7.72), q(.80, .30, 7.94), (.05, .08), x=X, nu=4, nv=12))
        # shoulder trunnion, cross-braced to top and bottom
        F = frame(q(.84, SHO[1], SHO[2]), (s, 0, 0), Z)
        g.add(lathe([(.30, -.04), (.40, .0), (.42, .10), (.36, .16), (.33, .50), (.37, .54), (.37, .66), (.30, .70), (.24, .70), (.22, .66, 'dark'), (0, .66)], 30, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .70), .33, 14, .018))
        g.add(bolt_ring(F @ T(0, 0, .12), .375, 10, .020, phase=.5))
        g.add(beam(q(1.18, .10, 8.22), q(.86, -.10, 7.10), (.08, .10), x=Y, nu=5, nv=12))
        g.add(beam(q(1.20, .34, 8.24), q(.84, .70, 7.10), (.07, .09), x=Y, nu=5, nv=12))
        g.add(beam(q(1.24, .14, 8.80), q(.90, .14, 9.04), (.08, .12), x=Y, nu=3, nv=12))
        for dy, mt in ((-.20, 'hosered'), (.44, 'hose')):
            g.add(tube([q(.90, dy, 7.2), q(1.06, dy * 1.1, 7.6), q(1.10, dy * 1.2, 8.0), q(1.26, dy * 1.1, 8.16), q(1.42, dy * .8, 8.26)], .036, 9, mt, rib=.042, collars=[0, 1]))
        g.add(bottle(T(s * 1.02, .52, 7.02), .10, .62, 'red' if s > 0 else 'cream'))
        g.add(pump(T(s * 1.00, .16, 7.0), .11, .34))
    m.put('Internals.Chest_Frame', g, 'chest')
    g = box(1.90, .10, 2.10, .03, T(0, .74, 7.98), 'frame')
    for x in (-.62, .62):
        for z in (7.40, 8.66):                                   # locks the backpack stands on
            g.add(box(.24, .30, .24, .04, T(x, .88, z), 'frame'))
            g.add(cyl(.07, 0, .10, .012, 14, frame((x, 1.02, z), Y, Z), 'bronze'))
    for z in (7.2, 8.0, 8.85):
        g.add(box(1.80, .06, .08, .015, T(0, .81, z), 'steel'))
    m.put('Internals.Rear_Bulkhead', g, 'chest')


BR = [[(.755, -.86, 9.12), (1.10, -.74, 9.10), (1.42, -.44, 8.98)], [(.775, -1.21, 8.58), (1.18, -1.09, 8.55), (1.54, -.60, 8.50)], [(.790, -1.62, 7.94), (1.17, -1.33, 7.92), (1.46, -.66, 7.90)],
      [(.780, -1.38, 7.38), (1.09, -1.13, 7.36), (1.30, -.58, 7.36)], [(.740, -1.14, 6.93), (.99, -.93, 6.93), (1.12, -.48, 6.96)]]


def breast(m):
    for s in (1, -1):
        L = s > 0
        f = [feat('hole', .60, .42, .42, .42, .205, lip=.040)] if L else slots(.62, .42, 6, .075, .036, .40, 'u')
        g, S_ = plate(BR[:3], -Y, t=.060, mat='ivory' if L else 'cream', label='breast' + sd(s), feats=f + [feat('groove', .24, .34, .26, .26, .05), feat('hatch', .55, .82, .46, .24, .06)], bolts=[(.06, .08), (.06, .92), (.94, .06), (.94, .94), (.94, .50), (.5, .04)])
        for a, z in ((.80, 8.86), (.80, 8.2), (1.12, 8.86), (1.10, 8.2)):
            g.add(stayto(S_, (a, -.58, z), (a + .05, -1.3, z), .06, .04))
        if L:                                                    # ducted fan behind a guard in the left breast
            F = S_.frame(.60, .42, -.11)
            g.add(lathe([(.225, -.16), (.235, .03), (.205, .07), (.195, .05), (.19, -.16)], 28, F, 'steel'))
            g.add(lathe([(0, .02), (.05, .02), (.065, -.02), (.065, -.12), (0, -.12)], 14, F, 'bronze'))
            for a in range(9):
                g.add(box(.135, .075, .010, .004, F @ R('Z', 40 * a) @ T(.125, 0, -.07) @ R('X', 32), 'steel'))
            g.add(cyl(.20, -.19, -.17, .005, 24, F, 'dark'))
            for a in (0, 90):
                g.add(box(.40, .018, .014, .004, F @ R('Z', a + 20) @ T(0, 0, .055), 'steel'))
        else:
            g.add(finbox(S_.frame(.62, .42, -.30), .38, .36, .12, 8))
        m.put('Armor.Breast_Upper_' + sd(s), mir(g, s), 'chest')
        g, S_ = plate(BR[2:], -Y, t=.055, mat='green' if L else 'ivory', label='breastlow' + sd(s), feats=[feat('hatch', .45, .30, .50, .22, .05)] + slots(.42, .75, 4, .075, .032, .26, 'u'), bolts=CORN)
        for a, z in ((.80, 7.6), (.80, 7.15), (1.02, 7.5)):
            g.add(stayto(S_, (a, -.58, z), (a + .05, -1.2, z), .06, .04))
        m.put('Armor.Breast_Lower_' + sd(s), mir(g, s), 'chest')
        rows = [[(1.40, -.54, 7.86), (1.52, .14, 7.84), (1.38, .82, 7.86)], [(1.30, -.54, 7.40), (1.42, .14, 7.40), (1.30, .84, 7.40)], [(1.12, -.44, 6.97), (1.20, .14, 6.95), (1.08, .78, 6.97)]]
        g, S_ = plate(rows, X, t=.050, mat='blue' if L else 'green', label='flank' + sd(s), feats=[feat('hatch', .45, .27, .46, .40, .07), feat('groove', .45, .74, .46, .40, .07)], bolts=CORN + ((.08, .5), (.92, .5)))
        for y in (-.30, .14, .60):
            g.add(stayto(S_, (.90, y, 7.3), (1.4, y, 7.35), .06, .05, x=Y))
        m.put('Armor.Flank_' + sd(s), mir(g, s), 'chest')
        rows = [[(.60, -.82, 9.20), (1.08, -.72, 9.17), (1.44, -.42, 9.05)], [(.60, .0, 9.30), (1.08, .02, 9.27), (1.52, .04, 9.12)], [(.60, .66, 9.28), (1.08, .60, 9.24), (1.46, .50, 9.08)]]
        g, S_ = plate(rows, Z, t=.050, mat='cream' if L else 'ivory', label='deck' + sd(s), feats=[feat('hatch', .30, .40, .34, .34, .06), feat('groove', .74, .30, .30, .24, .05)] + slots(.72, .72, 4, .075, .030, .22, 'u'), bolts=CORN)
        for y in (-.5, .4):
            g.add(stayto(S_, (.82, y, 9.02), (.9, y, 9.25), .07, .05))
        g.add(tube([S_.at(.18, .82, -.01), S_.at(.18, .82, .10), S_.at(.40, .82, .10), S_.at(.40, .82, -.01)], .018, 8, 'red', smooth=False))
        m.put('Armor.Shoulder_Deck_' + sd(s), mir(g, s), 'chest')
        # back plate beside the pack
        rows = [[(.94, .92, 9.06), (1.18, .86, 9.04), (1.42, .58, 9.02)], [(.96, 1.06, 8.40), (1.26, .98, 8.40), (1.40, .72, 8.92)], [(.96, 1.06, 7.60), (1.22, 1.00, 7.60), (1.38, .84, 7.86)], [(.80, .98, 6.94), (.98, .92, 6.94), (1.08, .80, 6.96)]]
        g, S_ = plate(rows, Y, t=.045, mat='ivory' if L else 'blue', label='scap' + sd(s), feats=slots(.45, .45, 5, .08, .030, .22, 'u') + [feat('groove', .78, .5, .36, .16, .04)], bolts=CORN)
        for z in (8.7, 7.6):
            g.add(stayto(S_, (.88, .72, z), (1.1, 1.0, z), .06, .05))
        m.put('Armor.Back_Plate_' + sd(s), mir(g, s), 'chest')


def collar(m):
    rows = [[(0, -.84, 9.215), (.60, -.80, 9.205)], [(0, -.02, 9.30), (.60, -.02, 9.30)], [(0, .68, 9.28), (.60, .66, 9.28)]]
    g, S_ = plate(sym(rows), Z, t=.05, mat='ivory', label='neckdeck', feats=[feat('hole', .535, .5, .80, .80, .39, lip=.030)] + slots(.12, .22, 3, .06, .10, .026, 'v') + slots(.12, .78, 3, .06, .10, .026, 'v'))
    # hinge knuckles of the hatch
    for s in (-1, 1):
        for x in (.18, .52):
            g.add(cyl(.050, -.055, .055, .008, 16, frame(HU + X * s * x, X, Z), 'steel'))
            g.add(beam(HU + X * s * x, HU + v3(s * x, .20, .06), (.05, .040), x=X, nu=2, nv=8, cap=.008))
    g.add(cyl(.026, -.62, .62, .006, 12, frame(HU, X, Z), 'steel'))
    m.put('Armor.Neck_Deck', g, 'chest')
    C = Loft([(0, .0, 9.24), (0, .02, 9.42), (0, .06, 9.60)], [(.54, .54), (.60, .60), (.58, .58)], [2.6, 2.8, 2.8], x=X, y=Y, phase=.25)
    k = Sub(C, ([.02, .02, .02], [.42, 1., .42]), (.21, .79) if C.at(.5, .5)[1] > 0 else (-.29, .29))
    g = shell_(k, .045, .12, .08, bead=.036, mat='red', label='collar', feats=slots(.48, .5, 6, .10, .16, .034, 'v') + [feat('groove', .45, .20, .16, .30, .05), feat('groove', .45, .80, .16, .30, .05)])
    for v in (.06, .30, .70, .94):
        g.add(bolt(k.frame(.22, v, .002), .020))
    m.put('Armor.Collar', g, 'chest')
    # neck: ball column in a rubber boot, side cables
    g = lathe([(.44, 9.20), (.44, 9.25), (.36, 9.27), (.30, 9.25), (0, 9.25)], 30, T(0, -.02, 0), 'frame')
    P = [(.30 - .030 * (i / 9) + (.030 if i % 2 else 0), 9.26 + .030 * i, 'rubber') for i in range(10)]
    g.add(lathe([(.20, 9.25)] + P + [(.16, 9.54)], 28, T(0, -.04, 0), 'rubber'))
    m.put('Head.Neck_Boot', g, 'neck')
    g = Geo()
    for s in (-1, 1):
        g.add(tube([(s * .30, .16, 9.26), (s * .36, .24, 9.42), (s * .30, .20, 9.60), (s * .22, .12, 9.70)], .034, 9, 'hosered' if s > 0 else 'hose', rib=.040, collars=[0, 1]))
        g.add(tube([(s * .30, -.24, 9.26), (s * .36, -.32, 9.38), (s * .30, -.30, 9.52), (s * .20, -.22, 9.60)], .024, 8, 'hose', rib=.030, collars=[0, 1]))
    g.add(cyl(.15, 9.40, 9.62, .02, 20, T(0, -.08, 0), 'steel'))
    m.put('Head.Neck_Column', g, 'neck')


def build(m):
    waist(m)
    casting(m)
    breast(m)
    collar(m)
