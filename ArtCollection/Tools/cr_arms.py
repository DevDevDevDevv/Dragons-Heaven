"""Carillon arms. Left: a long three-clawed grab that feeds the gun. Right: no hand at all, but the gun's forward steady"""
from cr_common import *

SL, EL, WL, KL = J['sho_l'], J['elb_l'], J['wri_l'], J['knu_l']
SR_, ER, WR = J['sho_r'], J['elb_r'], J['wri_r']
UL, FL = unit(EL - SL), unit(WL - EL)
UR_, FR_ = unit(ER - SR_), unit(WR - ER)
XL = unit(np.cross(UL, FL))                                      # elbow axes
XR = unit(np.cross(UR_, FR_))
if XL[0] < 0:
    XL = -XL
if XR[2] < 0:
    XR = -XR
uF, fF = unit(np.cross(UL, XL)), unit(np.cross(FL, XL))
if uF[1] > 0:
    uF = -uF
if fF[1] > 0:
    fF = -fF
uR, fR = unit(np.cross(XR, UR_)), unit(np.cross(XR, FR_))        # outward of the bend
if np.dot(uR, FR_) > 0:
    uR = -uR
if np.dot(fR, UR_) < 0:
    fR = -fR
ul = lambda a, f=0., o=0.: SL + UL * a + uF * f + XL * o
fl = lambda a, f=0., o=0.: EL + FL * a + fF * f + XL * o
ur = lambda a, f=0., o=0.: SR_ + UR_ * a + uR * f + XR * o
frr = lambda a, f=0., o=0.: ER + FR_ * a + fR * f + XR * o
LUL, LFL, LUR, LFR = (float(np.linalg.norm(q)) for q in (EL - SL, WL - EL, ER - SR_, WR - ER))

cyl_def(CYL, 'elb_L', 'upperarm_L', ul(.62, -.34), 'forearm_L', fl(.50, -.30), .085, (.80, 1.22), pin=XL, port=tuple(XL))
cyl_def(CYL, 'elb_R', 'upperarm_R', ur(.50, -.36), 'forearm_R', frr(.62, -.32), .095, (.80, 1.22), pin=XR, port=tuple(XR))
cyl_def(CYL, 'sho_L', 'chest', (1.92, .02, 4.62), 'upperarm_L', ul(.70, .22, -.05), .085, (.80, 1.22), pin=(0, 1, .3), port=(1, 0, 0))
cyl_def(CYL, 'sho_R', 'chest', (-1.98, .02, 4.40), 'upperarm_R', ur(.86, -.20, -.22), .075, (.82, 1.20), pin=(0, 1, .3), port=(-1, 0, 0))
for _k in range(3):
    _a, _b, _c_, _r = CLAW[_k]
    cyl_def(CYL, f'claw{_k + 1}', 'hand_L', KL + _r * .30 - HA * .40, f'claw_{_k + 1}', lerp(_a, _b, .55) + _r * .13, .042, (.80, 1.25), pin=np.cross(HA, _r), port=tuple(np.cross(HA, _r)), ribs=1)


def left(m):
    g = ball(SL, .33, UL, 'bronze', 9, 26)
    g.add(lathe([(.24, .22), (.30, .28), (.30, .38), (.25, .42)], 22, frame(SL, UL, uF), 'steel'))
    g.add(beam(ul(.34), ul(LUL - .28), (.21, .24), (.18, .20), x=XL, nu=6, nv=16, mid=(.17, .20)))
    g.add(clevis(EL, XL, -UL, .30, .34, .085, .66))
    for o, mt in ((-.20, 'hose'), (.20, 'hosered')):
        g.add(tube([ul(.30, -.14, o), ul(.70, -.24, o * 1.2), ul(1.2, -.27, o * 1.2), ul(LUL + .02, -.30, o)], .036, 8, mt, rib=.042, collars=[0, 1]))
    g.add(lug(CYL['elb_L']['a'], XL, uF, .11, .19, .045, .24))
    g.add(lug(CYL['sho_L']['b'], CYL['sho_L']['pin'], -UL * .2 - uF, .11, .19, .045, .20))
    m.put('Arms.Upper_Frame_L', g, 'upperarm_L')
    # upper-arm shell: a cuff open towards the body
    C = Loft([ul(.30, .05), ul(.62, .05), ul(1.05, .04), ul(1.46, .02)], [(.40, .40), (.46, .46), (.43, .44), (.33, .35)], 2.3, x=XL, y=-uF, phase=.25)
    k = Sub(C, ([.02, 0, .02], [.98, 1, .98]), (.12, .88))
    g = shell(k, .055, .15, .20, bead=.044, mat='ivory', su=[(.62, .030, .024)], label='cuffL', feats=[feat('hatch', .32, .62, .26, .36, .07), feat('groove', .32, .28, .30, .40, .08)] + slots(.80, .5, 5, .07, .11, .032, 'v'))
    for u, v in ((.12, .06), (.12, .94), (.52, .04), (.52, .96)):
        g.add(bolt(k.frame(u, v, .002), .026))
    for a, f in ((.52, .20), (1.10, .18)):
        for o in (-1, 1):
            g.add(beam(ul(a, f * .4, o * .12), ul(a, f + .10, o * .33), (.04, .05), x=UL, nu=2, nv=8, cap=.01, mat='steel'))
    m.put('Arms.Upper_Armor_L', g, 'upperarm_L')
    # the elbow's round drum: rotary joint, brake and hearing trumpet in one
    g = Geo()
    F = frame(EL, XL, fF)
    g.add(cyl(.26, -.17, .17, .02, 26, F, 'steel'))
    for e in (-1, 1):
        E = F if e > 0 else F @ R('X', 180)
        big = e > 0
        r = .47 if big else .35
        g.add(lathe([(r * .90, .26), (r, .29), (r, .38), (r * .93, .42), (r * .80, .42), (r * .76, .38, 'dark'), (r * .70, .37), (r * .66, .41, 'bronze'), (r * .46, .45), (r * .42, .40, 'dark'), (r * .30, .40), (r * .27, .46, 'steel' if not big else 'lens'), (r * .1, .48), (0, .48)], 34, E, 'red' if big else 'cream'))
        g.add(lathe([(r * .90, .26), (0, .26)], 34, E, 'frame'))
        g.add(bolt_ring(E @ T(0, 0, .42), r * .865, 12, .016))
    m.put('Arms.Elbow_Drum_L', g, 'upperarm_L')
    # forearm: bellows over the telescopic mast, then the gauntlet
    g = ring(.14, .30, -.15, .15, .02, 26, F, 'steel')
    g.add(beam(fl(.20), fl(LFL - .10), (.13, .15), (.13, .15), x=XL, nu=5, nv=16))
    P = [(.20, .30)]
    for i in range(9):
        z = .32 + .062 * i
        P += [(.215, z), (.275, z + .018), (.275, z + .034), (.215, z + .052)]
    g.add(lathe(P + [(.20, .90)], 24, frame(EL, FL, fF), 'rubber'))
    for z in (.28, .92):
        g.add(ring(.18, .30, z - .03, z + .03, .01, 24, frame(EL, FL, fF), 'bronze'))
    g.add(lug(CYL['elb_L']['b'], XL, fF, .11, .19, .045, .24))
    for o in (-.26, .26):
        g.add(tube([fl(.06, -.24, o), fl(.50, -.20, o * 1.35), fl(.95, -.10, o * 1.25)], .030, 8, 'hose', rib=.034, collars=[0, 1]))
    m.put('Arms.Forearm_Frame_L', g, 'forearm_L')
    G = Loft([fl(.92, .02), fl(1.14, .03), fl(1.52, .03), fl(LFL - .02, .0)], [(.29, .30), (.37, .39), (.40, .44), (.33, .34)], 2.35, x=XL, y=-fF, phase=.25, bumps=[(.55, .5, .2, .10, .05)])
    g = shell(G, .055, .14, 0, closed=True, su=[(.40, .030, .024)], bead=.044, mat='ivory', label='gauntL', feats=[feat('hatch', .68, .5, .34, .40, .08), feat('hole', .68, .76, .26, .22, .09, lip=.035)] + slots(.68, .24, 5, .075, .036, .22, 'u'))
    for v in np.arange(8) / 8 + .06:
        g.add(bolt(G.frame(.10, v, .002), .024))
    g.add(ring(.10, .33, -.02, .02, .006, 26, frame(fl(1.0), FL, fF), 'frame'))
    m.put('Arms.Gauntlet_Armor_L', g, 'forearm_L')
    # hand: wrist rotor, palm hub, three claws
    H = frame(WL, HA, X)
    LH = float(np.linalg.norm(KL - WL))
    g = lathe([(0, -.16), (.22, -.16), (.25, -.12), (.25, .02), (.21, .05), (.21, .09), (.24, .11), (.26, .16), (.26, .22), (.20, .26, 'bronze'), (.17, .36), (.20, LH - .10, 'frame'), (.27, LH - .06), (.28, LH + .05), (.22, LH + .10), (.13, LH + .12), (.11, LH + .08, 'dark'), (0, LH + .08)], 28, H, 'frame')
    g.add(bolt_ring(H @ T(0, 0, .22), .225, 10, .016))
    g.add(lathe([(0, LH + .06), (.07, LH + .06), (.085, LH + .11, 'lens'), (.05, LH + .15), (0, LH + .16)], 18, H, 'frame'))
    for k in range(3):
        a, b_, t, r = CLAW[k]
        ax = unit(np.cross(HA, r))
        g.add(lug(a, ax, -r - HA * .3, .085, .13, .040, .16))
        g.add(lug(CYL[f'claw{k + 1}']['a'], ax, -r, .058, .085, .026, .14))
    m.put('Arms.Hand_Frame_L', g, 'hand_L')
    for k in range(3):
        a, b_, t, r = CLAW[k]
        ax = unit(np.cross(HA, r))
        L = float(np.linalg.norm(b_ - a))
        d = unit(b_ - a)
        g = prism(link2d((0, 0), .085, (0, L), .095, 1.05, 7), .115, .018, fr(a - ax * .0575, d, ax), 'frame')
        g.add(lug(CYL[f'claw{k + 1}']['b'], ax, -r, .055, .085, .026, .12))
        g.add(bearing(frame(b_, ax, d), .105, .20, 'bronze', 'steel', 6))
        m.put(f'Arms.Claw_{k + 1}_L', g, f'claw_{k + 1}')
        e = t - b_
        n = unit(r - unit(e) * np.dot(r, unit(e)))
        q = lambda s, h: b_ + e * s + n * h
        g = solid(Loft([q(-.04, .01), q(.18, .075), q(.50, .085), q(.82, .035), q(1.0, -.03)], [(.115, .095), (.14, .115), (.125, .095), (.075, .055), (.016, .014)], 2.7, x=ax), 14, 16, .012, 'ivory' if k else 'cream')
        for s in (.30, .48, .66):
            g.add(box(.15 - .05 * s, .05, .035, .008, frame(q(s, -.035 + .02 * s), -n, ax), 'rubber'))
        g.add(ring(.085, .125, -.075, .075, .012, 20, frame(b_, ax, d), 'steel'))
        m.put(f'Arms.Talon_{k + 1}_L', g, f'talon_{k + 1}')
        ram(m, CYL, f'claw{k + 1}', f'Arms.Ram_claw{k + 1}_barrel', f'Arms.Ram_claw{k + 1}_rod')
    for n in ('elb_L', 'sho_L'):
        ram(m, CYL, n, f'Arms.Ram_{n}_barrel', f'Arms.Ram_{n}_rod')


def right(m):
    g = ball(SR_, .33, UR_, 'bronze', 9, 26)
    g.add(lathe([(.24, .22), (.32, .28), (.32, .40), (.27, .44)], 22, frame(SR_, UR_, uR), 'steel'))
    g.add(beam(ur(.36), ur(LUR - .30), (.25, .27), (.22, .24), x=XR, nu=6, nv=16, mid=(.21, .23)))
    g.add(clevis(ER, XR, -UR_, .33, .40, .10, .70))
    g.add(bearing(frame(ER, XR, UR_), .30, .70, 'bronze', 'frame', 10))
    g.add(lug(CYL['elb_R']['a'], XR, uR, .12, .21, .05, .26))
    g.add(lug(CYL['sho_R']['b'], CYL['sho_R']['pin'], -UR_ * .1 + uR, .11, .19, .045, .22))
    for o, mt in ((-.22, 'hosered'), (.24, 'hose')):
        g.add(tube([ur(.30, .10, o), ur(.70, .26, o * 1.2), ur(1.2, .32, o * 1.2), ur(LUR + .10, .36, o)], .038, 8, mt, rib=.044, collars=[0, 1]))
    m.put('Arms.Upper_Frame_R', g, 'upperarm_R')
    # pauldron: heavy lapped plates down the outside
    C = Loft([ur(-.16, .02), ur(.22, .04), ur(.72, .05), ur(1.18, .04), ur(1.46, .02)], [(.40, .40), (.56, .54), (.58, .56), (.50, .50), (.38, .40)], 2.35, x=XR, y=-uR, phase=.25)
    k = Sub(C, ([.02, 0, .02], [.60, .62, .60]), (.16, .84))
    g = shell(k, .065, .16, .20, bead=.050, mat='green', label='pauldronR', feats=[feat('hatch', .55, .62, .34, .42, .09), feat('groove', .55, .28, .36, .40, .10)])
    for u, v in ((.14, .07), (.14, .93), (.80, .07), (.80, .93), (.86, .5)):
        g.add(bolt(k.frame(u, v, .002), .030))
    k2 = Offset(Sub(C, ([.54, .54, .54], [.98, 1, .98]), (.19, .81)), -.075)
    g.add(shell(k2, .055, .15, .20, bead=.044, mat='cream', label='pauldronR2', feats=slots(.62, .5, 6, .08, .16, .036, 'v')))
    for a in (.40, 1.08):
        for o in (-1, 1):
            g.add(beam(ur(a, .10, o * .14), ur(a, .20, o * .40), (.045, .055), x=UR_, nu=2, nv=8, cap=.01, mat='steel'))
    m.put('Arms.Upper_Armor_R', g, 'upperarm_R')
    # forearm: a box girder with lightening holes, slim armour on its outer face, ending in the steady's yoke
    g = ring(.16, .35, -.19, .19, .02, 26, frame(ER, XR, FR_), 'steel')
    g.add(beam(frr(.22), frr(LFR - .26), (.17, .23), (.13, .16), x=XR, nu=7, nv=18, mid=(.17, .22)))
    for a, r in ((.62, .11), (.96, .115), (1.30, .105), (1.62, .09)):
        for e in (-1, 1):
            g.add(lathe([(r * 1.2, -.02), (r * 1.2, .010), (r, .016), (r * .92, -.04, 'dark'), (0, -.04)], 18, frame(frr(a, 0, e * (.170 - .02 * (a - .6))), XR * e, FR_), 'frame'))
    g.add(lug(CYL['elb_R']['b'], XR, fR, .12, .21, .05, .22))
    g.add(tube([frr(.10, .30, .16), frr(.60, .30, .22), frr(1.3, .26, .20), frr(LFR - .24, .20, .12)], .034, 8, 'hose', rib=.040, collars=[0, .5, 1]))
    m.put('Arms.Forearm_Frame_R', g, 'forearm_R')
    G = Arch([frr(.24, .24), frr(.56, .40), frr(1.06, .42), frr(1.62, .32), frr(1.92, .20)], XR, [.24, .36, .36, .28, .16], [.10, .26, .26, .20, .08], n=2.4, out=fR)
    g = shell(G, .055, .15, .36, bead=.044, mat='ivory', su=[(.58, .030, .024)], label='gauntR', feats=[feat('hatch', .32, .5, .40, .28, .08)] + slots(.78, .5, 4, .08, .036, .20, 'u'))
    for u, v in ((.12, .14), (.12, .86), (.50, .06), (.50, .94), (.88, .16), (.88, .84)):
        g.add(bolt(G.frame(u, v, .002), .026))
    for a in (.60, 1.30):
        g.add(beam(frr(a, .10), G.at(.22 if a < 1 else .62, .5, -.05), (.07, .06), x=FR_, nu=2, nv=8, cap=.01, mat='steel'))
    m.put('Arms.Forearm_Armor_R', g, 'forearm_R')
    # the steady: a gimballed half-ring that rides in the groove of the gun's jacket
    c = gp(float(np.dot(WR - TRUN, GA)))                         # the bore opposite the wrist
    out = unit(WR - c)
    g = Geo()
    B = frame(c, GA, out)
    for z in (-.12, .12):
        a = np.linspace(-118, 118, 27)
        ro, ri = .80, .675
        pts = [(ro * cos(radians(q)), ro * sin(radians(q))) for q in a] + [(ri * cos(radians(q)), ri * sin(radians(q))) for q in a[::-1]]
        g.add(prism(pts, .06, .010, B @ T(0, 0, z - .03), 'frame'))
    for q in (-112, -75, -38, 38, 75, 112):
        F = B @ R('Z', q) @ T(.735, 0, 0)
        g.add(cyl(.040, -.17, .17, .008, 12, F, 'steel'))
        g.add(cyl(.062, -.080, .080, .01, 16, B @ R('Z', q) @ T(.705, 0, 0), 'bronze'))
    g.add(lug(WR, XR, -out, .15, .24, .06, .34))
    g.add(box(.16, .34, .34, .03, B @ T(.80, 0, 0), 'frame'))
    # top strap closing the ring, with its latch
    a = np.linspace(118, 242, 15)
    pts = [(.76 * cos(radians(q)), .76 * sin(radians(q))) for q in a] + [(.690 * cos(radians(q)), .690 * sin(radians(q))) for q in a[::-1]]
    g.add(prism(pts, .14, .010, B @ T(0, 0, -.07), 'red'))
    for q in (118, 242):
        g.add(cyl(.050, -.16, .16, .008, 12, B @ R('Z', q) @ T(.735, 0, 0), 'steel'))
    m.put('Arms.Gun_Steady_R', g, 'grip_R')
    g = cyl(.075, -.30, .30, .012, 16, frame(WR, XR, FR_), 'steel')
    g.add(ring(.07, .15, -.10, .10, .015, 20, frame(WR, XR, FR_), 'bronze'))
    g.add(beam(frr(LFR - .34), frr(LFR - .08), (.10, .12), (.09, .10), x=XR, nu=3, nv=12))
    m.put('Arms.Wrist_R', g, 'forearm_R')
    for n in ('elb_R', 'sho_R'):
        ram(m, CYL, n, f'Arms.Ram_{n}_barrel', f'Arms.Ram_{n}_rod')


def mounts(m):
    g = Geo()
    for n, s in (('sho_L', 1), ('sho_R', -1)):
        q = CYL[n]
        g.add(lug(q['a'], q['pin'], (-s, 0, -.1), .12, .19, .05, .40))
        g.add(box(.12, .40, .34, .02, T(*(q['a'] - v3(s * .42, 0, .02))), 'frame'))
    m.put('Arms.Shoulder_Mounts', g, 'chest')


def build(m):
    left(m)
    right(m)
    mounts(m)
