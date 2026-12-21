"""Tollkeeper arms: shoulder yokes, pauldrons, open-frame upper arms, ram vambrace (L), autocannon forearm (R), hands."""
from tk_common import *

X = v3(1, 0, 0)
Y = v3(0, 1, 0)
Z = v3(0, 0, 1)
SHO, ELB, WRI, KNU = J['sho'], J['elb'], J['wri'], J['knu']
UA = unit(ELB - SHO)                      # upper arm direction
FA = unit(WRI - ELB)                      # forearm direction
FF = unit(np.cross(FA, X))                # forearm "front" (local +Y of the loft)
FX = unit(np.cross(FF, FA))               # forearm outer side (approximately +X)

UF = unit(np.cross(UA, X))                # front of the upper arm
LEV = unit(-FF * .5 - FA * .866)          # elbow lever: points back and up so the triceps ram keeps its leverage through the bend
TRI0, TRI1 = SHO + UA * .46 - UF * .36, ELB + LEV * .40
BIC0, BIC1 = SHO + UA * .36 + UF * .02 + X * .205, ELB + FA * .34 + FF * .20 + X * .20

# left hand canonical frame: Z along fingers, Y dorsal, X toward little finger (outer)
HZ = unit(KNU - WRI)
HY = unit(v3(.10, -1, .0) - HZ * np.dot(v3(.10, -1, .0), HZ))
HX = np.cross(HY, HZ)
HM = np.eye(4)
HM[:3, 0], HM[:3, 1], HM[:3, 2], HM[:3, 3] = HX, HY, HZ, WRI


def rot(axis, deg):
    return R(unit(axis), deg)[:3, :3]


def hand_layout(k):
    """joint positions in the canonical hand frame. finger -> list of 4 points (3 phalanges), plus bend axis"""
    out = {}
    for name, x, fan, L, curl in (('finger1', .255, 9, (.36, .27, .25), (16, 22, 24)), ('finger2', .0, 1, (.40, .30, .27), (12, 20, 22)), ('finger3', -.255, -8, (.37, .28, .25), (14, 20, 24))):
        p = [v3(x, .045 if name == 'finger2' else .03, .60)]
        a = 0
        dirs = []
        for l, c in zip(L, curl):
            a += c
            d = rot(Y, fan) @ (rot(X, a) @ Z)         # curl toward the palm (-Y)
            dirs.append(d)
            p.append(p[-1] + d * l)
        out[name] = ([q * k for q in p], rot(Y, fan) @ X, dirs)
    b = v3(-.30, -.02, .20)
    d0 = unit(v3(-.62, -.18, .70))
    ax = unit(np.cross(Y * .9 + v3(-.45, 0, 0), d0))
    p, dirs = [b], []
    a = 0
    for l, c in zip((.25, .27, .24), (0, 20, 26)):
        a += c
        d = rot(unit(v3(.35, .05, .75)) * 0 + unit(np.cross(d0, unit(v3(.75, -.65, .1)))), a) @ d0
        dirs.append(d)
        p.append(p[-1] + d * l)
    out['thumb'] = ([q * k for q in p], unit(np.cross(d0, unit(v3(.75, -.65, .1)))), dirs)
    return out


HAND_K = {1: 1.16, -1: .96}


def hand_joints(s):
    """world positions of every finger joint for the rig"""
    lay = hand_layout(HAND_K[s])
    res = {}
    for f, (pts, ax, dirs) in lay.items():
        w = [xf(HM, q) for q in pts]
        a = HM[:3, :3] @ ax
        if s < 0:
            w = [q * v3(-1, 1, 1) for q in w]
            a = a * v3(-1, 1, 1)
        res[f] = (w, a)
    return res


# ------------------------------------------------------------------------------------------ shoulder
def yoke(m, s):
    g = Geo()
    F = frame((1.69, .14, 7.20), X, Z)
    g.add(lathe([(0, 0), (.30, 0), (.35, .03), (.35, .13), (.28, .18), (.16, .20), (0, .20)], 28, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, .13), .315, 12, .020))
    for q in (-1, 1):
        o = v3(1.80, .13 + q * .325, 7.20)
        # fork cheek in the XZ plane
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = X, Z, -Y, o + v3(0, .055, 0)
        g.add(prism([(-.10, -.27), (.05, -.27), (.26, -.235), (.41, -.15), (.45, .0), (.40, .14), (.27, .21), (.05, .27), (-.10, .27)], .11, .022, M, 'frame'))
        g.add(box(.12, .36, .50, .03, T(1.80, .13 + q * .18, 7.20), 'frame'))
    g.add(bearing(frame(SHO, Y, X), .205, .88, 'bronze', 'frame', 8))
    m.put('Arm_' + sd(s), mir(g, s), 'clavicle_' + sd(s))


def pauldron_left(m):
    PA = Arch([(1.93, .14, 8.08), (2.42, .12, 8.60), (3.06, .08, 8.36), (3.50, .06, 7.45), (3.52, .04, 6.38), (3.20, -.02, 5.42)], (0, 1, 0),
              [(.50, .56), (1.00, 1.04), (1.27, 1.26), (1.24, 1.18), (.94, .86), (.36, .34)], [(.14, .14), (.36, .36), (.60, .60), (.80, .78), (.62, .60), (.22, .22)],
              n=[2.1, 2.2, 2.3, 2.3, 2.25, 2.1], out=(1, 0, .3), amax=[90, 94, 95, 94, 92, 88], bumps=[(.45, .32, .16, .13, .06), (.70, .62, .12, .12, .04)], soft=.13)
    g = shell(PA, .075, .19, .42, su=[(.80, .032, .028)], bead=.062, mat='ivory', label='paulL',
              feats=[feat('hole', .685, .275, .56, .34, .15, lip=.055), feat('hatch', .205, .44, .26, .42, .08), feat('hatch', .55, .80, .42, .26, .08),
                     feat('groove', .68, .56, .34, .46, .12), feat('hatch', .88, .5, .18, .24, .06)] + slots(.46, .24, 4, .115, .05, .40, 'u'))
    for u, v in ((.36, .10), (.36, .90), (.75, .10), (.75, .90)):
        g.add(bolt(PA.frame(u, v, .002), .034))
    m.put('Pauldron_L', g, 'pauldron_L')
    # overlapping mantle plate across the crown of the shoulder
    ov = Offset(Sub(PA, (.035, .345), ([.12, .075, .13], [.88, .925, .87])), .105)
    g = shell(ov, .05, .16, .5, bead=.048, mat='red', label='paulL2', feats=[feat('hatch', .55, .5, .30, .56, .09), feat('groove', .50, .19, .30, .22, .06)])
    for a, b in ((.16, .20), (.16, .80), (.84, .16), (.84, .84)):
        F = ov.frame(a, b)
        g.add(lathe([(.072, -.02), (.072, .012), (.06, .024), (.045, .024), (.04, .01), (0, .01)], 16, F, 'steel'))
        g.add(bolt(F @ T(0, 0, .010), .028, washer=False))
        g.add(cyl(.045, -.14, -.03, .008, 10, F, 'frame'))
    m.put('Pauldron_L', g, 'pauldron_L')
    # inside: carrier arms, tie plates, the lifting jack eye; window contents
    g = Geo()
    for q in (-.34, .40):
        g.add(solid(Loft([(1.50, .14 + q * .8, 7.70), (1.80, .14 + q * .9, 7.80), (2.18, .12 + q, 7.99), (2.62, .10 + q, 8.10), (3.02, .08 + q, 7.86)], [(.075, .055), (.085, .06), (.095, .06), (.09, .06), (.07, .05)], 3.6, x=(0, 0, 1)), 12, 12, .02, 'frame'))
        for p, n in (((2.62, .10 + q, 8.20), (0, 0, 1)), ((3.08, .08 + q, 7.90), (1, 0, .3))):
            g.add(box(.20, .16, .10, .02, frame(p, n), 'steel'))
    g.add(cyl(.062, -.46, .50, .012, 14, frame((1.50, .16, 7.70), Y, X), 'bronze'))
    g.add(cyl(.045, -.40, .46, .01, 12, frame((2.30, .13, 8.07), Y, X), 'steel'))
    F = PA.frame(.685, .275, -.22)
    g.add(box(.62, .42, .05, .02, F, 'dark'))
    g.add(gearcase(F @ T(0, 0, .02), (-.12, 0), .13, (.10, .02), .095, .07))
    g.add(tube(xf(F, [(-.24, -.12, .10), (-.05, -.17, .13), (.16, -.13, .12), (.24, .04, .10)]), .026, 8, 'hosered', rib=.03, collars=[0, 1]))
    m.put('Pauldron_L', g, 'pauldron_L')
    # the shield is a braced frame: hoops and longerons carry blows into two spring dampers on the carrier arms
    g = inner_frame(PA, (.34, .50, .66, .82), (.24, .50, .76), h=-.115)
    for q, v in ((-.34, .27), (.40, .73)):
        a = v3(2.36, .12 + q, 8.00)
        b = PA.at(.60, v, -.20)
        ax = unit(np.cross(b - a, Y))
        k = unit(b - a)
        ln = float(np.linalg.norm(b - a))
        g.add(eye(frame(a, Y, X), .062, .085, 'bronze'))
        g.add(eye(frame(b, Y, X), .062, .085, 'bronze'))
        g.add(cyl(.046, .05, ln * .55, .008, 14, frame(a, k, Y), 'frame'))
        g.add(cyl(.026, ln * .5, ln - .05, .004, 10, frame(a, k, Y), 'chrome'))
        g.add(spring(a + k * ln * .30, a + k * ln * .86, .070, .013, 8, mat='steel'))
        g.add(ring(.040, .086, ln * .28, ln * .31, .005, 16, frame(a, k, Y), 'frame'))
        g.add(ring(.026, .086, ln * .86, ln * .89, .005, 16, frame(a, k, Y), 'frame'))
        g.add(box(.17, .15, .05, .012, frame(PA.at(.60, v, -.165), -PA.frame(.60, v)[:3, 2], Y), 'frame'))
    # stowed tow cable on a hook plate, and two spare pressure bottles clipped between the hoops
    F = frame(PA.at(.745, .50, -.20), -PA.frame(.745, .50)[:3, 2], Y)
    for k, (r_, h_) in enumerate(((.205, .02), (.196, .062), (.208, .104), (.192, .144))):
        a_ = np.linspace(0, 2 * pi, 25)
        g.add(tube(xf(F, np.stack([r_ * np.cos(a_), r_ * 1.12 * np.sin(a_), np.full(25, h_)], 1)), .023, 7, 'hose' if k != 2 else 'hosered', smooth=False, caps=False))
    for q in (45, 165, 285):
        K = F @ R('Z', q)
        g.add(box(.075, .042, .20, .010, K @ T(.200, 0, .095), 'steel'))
        g.add(box(.17, .030, .020, .006, K @ T(.110, 0, .010), 'steel'))
    for v in (.36, .62):
        K = frame(PA.at(.555, v, -.215), PA.at(.43, v, -.215) - PA.at(.555, v, -.215), Y)
        g.add(bottle(K, .075, .40, 'cream' if v < .5 else 'red'))
    # cable loom from the carrier arm down to the window gear
    g.add(tube([v3(1.72, .46, 7.86), v3(2.10, .47, 7.93), PA.at(.36, .66, -.22), PA.at(.52, .60, -.24), PA.at(.64, .42, -.23)], .030, 9, 'hose', rib=.036, collars=[0, 1]))
    g.add(tube([v3(1.72, .52, 7.84), v3(2.12, .53, 7.90), PA.at(.35, .70, -.20), PA.at(.50, .655, -.22), PA.at(.655, .47, -.23)], .020, 8, 'hosered', rib=.027, collars=[0, 1]))
    m.put('Pauldron_L', g, 'pauldron_L')
    B, RD = hydraulic((1.36, .16, 7.52), (2.28, .13, 7.97), .062, Y, .55, 'frame', port=(0, 1, 0), stroke=STROKE['paul'])
    m.put('Pauldron_L', B, 'hyd_paul_a_L')
    m.put('Pauldron_L', RD, 'hyd_paul_b_L')
    g = Geo()
    for q in (-.27, .33):
        g.add(prism([(-.10, 0), (.12, 0), (.07, .34), (-.02, .37), (-.07, .32)], .06, .012, frame((1.46, .16 + q + .03, 7.36), -Y, X), 'frame'))
        g.add(cyl(.085, -.05, .05, .012, 14, frame((1.50, .16 + q, 7.70), Y, X), 'bronze'))
    m.put('TorsoFrame', g, 'chest')


def pauldron_right(m):
    PR = Arch([(-1.84, .13, 8.00), (-2.22, .12, 8.12), (-2.66, .10, 7.82), (-2.90, .08, 7.18), (-2.82, .05, 6.46)], (0, 1, 0),
              [(.34, .36), (.66, .66), (.82, .78), (.72, .66), (.30, .28)], [(.07, .07), (.22, .22), (.42, .42), (.46, .44), (.14, .14)], n=2.25, out=(-1, 0, .3), amax=[90, 94, 95, 94, 90], soft=.10)
    g = shell(PR, .06, .15, .5, su=[(.40, .032, .026)], bead=.050, mat='red', label='paulR',
              feats=[feat('hatch', .62, .40, .30, .28, .07), feat('groove', .62, .70, .26, .20, .06), feat('hatch', .22, .5, .18, .40, .06)] + slots(.84, .5, 2, .10, .04, .24, 'u'))
    for u, v in ((.48, .10), (.48, .90), (.28, .16), (.28, .84)):
        g.add(bolt(PR.frame(u, v, .002), .028))
    m.put('Pauldron_R', g, 'pauldron_R')
    g = Geo()
    for q in (-.24, .30):
        g.add(solid(Loft([(-1.50, .14 + q * .8, 7.66), (-1.85, .14 + q, 7.72), (-2.25, .12 + q, 7.74), (-2.58, .10 + q, 7.52)], [(.065, .05), (.08, .055), (.08, .055), (.06, .045)], 3.6, x=(0, 0, 1)), 9, 12, .02, 'frame'))
        g.add(box(.16, .13, .09, .02, frame((-2.62, .10 + q, 7.56), (-1, 0, .4)), 'steel'))
    g.add(cyl(.055, -.38, .34, .012, 14, frame((-1.50, .16, 7.66), Y, X), 'bronze'))
    g.add(inner_frame(PR, (.42, .66, .86), (.30, .70), h=-.095, w=.040, d=.030))
    m.put('Pauldron_R', g, 'pauldron_R')
    g = Geo()
    for q in (-.20, .26):
        g.add(prism([(-.10, 0), (.10, 0), (.06, .28), (0, .32), (-.06, .28)], .055, .012, frame((-1.48, .16 + q + .03, 7.36), -Y, X), 'frame'))
    m.put('TorsoFrame', g, 'chest')


# ------------------------------------------------------------------------------------------ upper arm
def upper_arm(m, s):
    S_ = sd(s)
    ob, bn = 'Arm_' + S_, 'upperarm_' + S_
    g = Geo()
    L = np.linalg.norm(ELB - SHO)
    # shoulder head: casting that turns on the trunnion
    g.add(solid(Loft([SHO + v3(0, 0, .25), SHO, SHO + UA * .34], [(.22, .20), (.275, .225), (.22, .22)], 2.8, x=X), 6, 18, .06, 'frame'))
    fr = unit(np.cross(UA, X))                         # front of the upper arm
    fx = np.cross(fr, UA)
    for q, w in ((1, .075), (-1, .085)):
        a, b = SHO + UA * .22 + fr * q * .15, ELB - UA * .02 + fr * q * .115
        g.add(solid(Loft([a, lerp(a, b, .25) + fr * q * .045, lerp(a, b, .75) + fr * q * .03, b], [(.13, w), (.10, w * .85), (.10, w * .85), (.17, w)], 3.6, x=X), 8, 12, .02, 'frame'))
    for t in (.36, .58):
        p = SHO + UA * L * t
        g.add(solid(Loft([p + fr * .17, p - fr * .17], [(.055, .05), (.055, .05)], 3.2, x=X), 2, 10, .01, 'steel'))
    # elbow fork
    for q in (-1, 1):
        g.add(prism(link2d((0, 0), .215, (0, .42), .12, .9, 8), .085, .018, frame(ELB + X * (q * .245 - .0425 + .0), X, fr) @ R('Z', 0) @ np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]), 'frame')
              if False else _cheek(ELB + X * q * .235, -UA, fr, q))
    g.add(bearing(frame(ELB, X, fr), .165, .66, 'bronze', 'frame', 7))
    # inner service lines
    g.add(tube([SHO + UA * .30 - X * .16, SHO + UA * .62 - X * .20 + fr * .03, SHO + UA * 1.1 - X * .19 - fr * .02, ELB - UA * .24 - X * .17], .036, 9, 'hose', rib=.042, collars=[0, 1]))
    g.add(tube([SHO + UA * .34 - X * .13 + fr * .09, SHO + UA * .7 - X * .165 + fr * .09, ELB - UA * .34 - X * .15 + fr * .07], .024, 8, 'hosered', rib=.03, collars=[0, 1]))
    for t in (.46, .74):
        g.add(clamp(frame(SHO + UA * L * t - X * .16, UA, -fr) @ R('Z', 90), .036))
    m.put(ob, mir(g, s), bn)
    # armour
    if s > 0:
        pl = Arch([SHO + UA * .40 + fr * .30, SHO + UA * .80 + fr * .40, SHO + UA * 1.32 + fr * .33], X, [.20, .27, .20], [.07, .15, .08], n=2.4, out=fr)
        g = shell(pl, .035, .11, .55, bead=.028, mat='blue', label='uaL', feats=[feat('hatch', .55, .5, .28, .20, .05)])
        for v in (.14, .86):
            g.add(bolt(pl.frame(.24, v, .002), .018))
        g.add(solid(Loft([SHO + UA * .8 + fr * .34, SHO + UA * .8 + fr * .18], [(.06, .05), (.05, .045)], 3), 2, 8, .01, 'steel'))
        m.put(ob, g, bn)
    else:
        pl = Arch([SHO + UA * .36 + X * .30, SHO + UA * .82 + X * .38, SHO + UA * 1.40 + X * .30], -fr, [.24, .31, .22], [.10, .19, .10], n=2.4, out=X)
        g = shell(pl, .035, .11, .55, bead=.030, mat='ivory', label='uaR', su=[(.32, .024, .02)], feats=[feat('hatch', .62, .5, .30, .22, .06)])
        for v in (.14, .86):
            g.add(bolt(pl.frame(.20, v, .002), .018))
        g.add(solid(Loft([SHO + UA * .8 + X * .33, SHO + UA * .8 + X * .06], [(.06, .05), (.05, .045)], 3, x=Z), 2, 8, .01, 'steel'))
        m.put(ob, mir(g, s), bn)
    # biceps and triceps cylinders
    for nm, p0, p1, r, po in (('bic', BIC0, BIC1, .078, X), ('tri', TRI0, TRI1, .070, -fr)):
        B, RD = hydraulic(p0, p1, r, X, .56, 'frame', port=po, stroke=STROKE[nm])
        m.put(ob, mir(B, s), f'hyd_{nm}_a_{S_}')
        m.put('Forearm_' + S_, mir(RD, s), f'hyd_{nm}_b_{S_}')
    g = Geo()
    g.add(box(.16, .20, .16, .025, frame(SHO + UA * .46 - fr * .27, UA, X), 'frame'))
    g.add(box(.10, .14, .16, .025, frame(SHO + UA * .36 + fr * .02 + X * .15, UA, X), 'frame'))
    m.put(ob, mir(g, s), bn)


def _cheek(c, up, fr, q):
    """elbow fork cheek plate: boss at c, web going up"""
    M = np.eye(4)
    z = X * q
    y = unit(up - z * np.dot(up, z))
    x = np.cross(y, z)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, c - z * .04
    g = prism([(-.20, -.02), (-.17, -.12), (-.10, -.18), (0, -.205), (.10, -.18), (.17, -.12), (.20, -.02), (.17, .20), (.14, .44), (-.14, .44), (-.17, .20)], .08, .016, M, 'frame')
    g.add(bolt(M @ T(-.085, .36, .08), .020))
    g.add(bolt(M @ T(.085, .36, .08), .020))
    return g


# ------------------------------------------------------------------------------------------ forearms
def forearm_left(m):
    ob, bn = 'Forearm_L', 'forearm_L'
    L = np.linalg.norm(WRI - ELB)
    c = lambda t, f=0., x=0.: ELB + FA * L * t + FF * f + FX * x
    g = Geo()
    # ulna casting with the elbow hub and triceps lever
    g.add(solid(Loft([c(-.02), c(.14), c(.5), c(.98)], [(.14, .17), (.17, .20), (.14, .17), (.17, .17)], 3.0, x=X), 8, 16, .04, 'frame'))
    g.add(cyl(.21, -.165, .165, .03, 24, frame(ELB, X, FF), 'frame'))
    g.add(_lever())
    m.put(ob, g, bn)
    G = Loft([c(.075), c(.27, -.06, .035), c(.56, -.05, .05), c(.80, .0, .03), c(.945)], [(.33, .33, .37, .40), (.54, .50, .60, .72), (.58, .50, .60, .72), (.46, .42, .48, .54), (.33, .32, .34, .36)],
             [2.2, 2.35, 2.4, 2.3, 2.2], x=X, phase=.5, bumps=[(.40, .30, .22, .10, .05)])
    # the rim dips at the inside of the elbow, where the biceps ram swings through
    GV = Sub(G, ([.0, .0, .0, .0, .025, .170, .190, .130, .0], 1.0), (0, 1))
    g = shell(GV, .055, .165, 0, closed=True, su=[(.80, .030, .026)], bead=.050, mat='ivory', label='vambL',
              feats=[feat('hole', .47, .655, .68, .46, .20, lip=.060), feat('hatch', .30, .47, .24, .28, .07), feat('hatch', .64, .49, .30, .20, .06)] + slots(.50, .13, 4, .10, .04, .22, 'u'))
    m.put(ob, g, bn)
    # overplate on the back of the vambrace
    ov = Offset(Sub(G, (.10, .66), ([.20, .17, .19], [.345, .375, .36])), .085)
    g = shell(ov, .045, .14, .55, bead=.038, mat='cream', label='vambL2', feats=[feat('hatch', .34, .5, .30, .24, .07)] + slots(.74, .5, 3, .09, .038, .20, 'u'))
    for a, b in ((.12, .24), (.12, .76), (.90, .24), (.90, .76)):
        F = ov.frame(a, b)
        g.add(bolt(F, .026))
        g.add(cyl(.034, -.11, -.02, .006, 10, F, 'frame'))
    m.put(ob, g, bn)
    # window: drive train of the ram
    F = G.frame(.545, .655, -.27)
    g = box(.86, .50, .06, .02, F, 'dark')
    g.add(servo(F @ T(-.30, .10, .10) @ R('Y', 90), .10, .40))
    g.add(gearcase(F @ T(.22, .05, .04), (0, 0), .15, (.08, -.14), .09, .09))
    g.add(spring(xf(F, (-.32, -.12, .13)), xf(F, (.16, -.12, .13)), .062, .014, 9, 6, 'steel', 10))
    g.add(tube(xf(F, [(-.36, -.12, .13), (.22, -.12, .13)]), .030, 8, 'chrome'))
    g.add(tube(xf(F, [(-.32, .18, .10), (-.1, .20, .19), (.12, .18, .18), (.27, .16, .13)]), .024, 8, 'hosered', rib=.028, collars=[0, 1]))
    m.put(ob, g, bn)
    # wrist cuff
    Fw = frame(c(.975), FA, X)
    g = ring(.20, .30, -.055, .055, .015, 28, Fw, 'bronze')
    g.add(bolt_ring(Fw @ T(0, 0, .055), .255, 10, .018))
    g.add(ring(.17, .245, .05, .10, .012, 26, Fw, 'steel'))
    m.put(ob, g, bn)
    # siege ram along the outer rear of the forearm
    ax = c(0, -.46, .50)
    Fr = frame(ax + FA * .10, FA, X)
    P = [(0, 0), (.115, 0), (.15, .03), (.15, .16), (.128, .19)]
    for i in range(4):
        z = .30 + i * .22
        P += [(.128, z), (.142, z + .02), (.142, z + .06), (.128, z + .08)]
    P += [(.128, 1.24), (.155, 1.27), (.155, 1.42), (.135, 1.45), (.098, 1.45), (.098, 1.30, 'dark'), (0, 1.30)]
    g = lathe(P, 22, Fr, 'frame')
    g.add(bolt_ring(Fr @ T(0, 0, 1.45), .118, 8, .013))
    for z in (.10, .70, 1.34):
        q = frame(ax + FA * (.10 + z) , FA, X)
        g.add(ring(.145, .185, -.035, .035, .01, 20, q, 'steel'))
        d = unit(c(0, -.10, .14) - c(0, -.46, .50))
        g.add(solid(Loft([ax + FA * (.10 + z) + d * .13, ax + FA * (.10 + z) + d * .40], [(.055, .035), (.07, .05)], 3.4, x=FA), 2, 10, .012, 'steel'))
    g.add(cyl(.05, 0, .12, .01, 10, Fr @ T(0, .11, .30) @ R('X', -90), 'bronze'))
    g.add(tube([xf(Fr, (0, .22, .30)), xf(Fr, (.02, .30, .22)), xf(Fr, (-.12, .32, .02)), c(.12, .02, .28)], .032, 9, 'hose', rib=.036, collars=[0, 1]))
    m.put(ob, g, bn)
    # the spike itself: fluted steel bar
    P = [(0, .55), (.085, .55), (.085, 1.50), (.092, 1.52), (.092, 1.58), (.080, 1.60), (.072, 1.74), (.030, 2.02), (0, 2.06)]
    g = lathe(P, 12, Fr, 'chrome')
    g.add(ring(.080, .105, 1.53, 1.57, .006, 16, Fr, 'bronze'))
    m.put(ob, g, 'ram_L')


def _lever():
    """olecranon: the triceps ram pulls here"""
    return prism([(-.13, -.08), (.13, -.08), (.105, .18), (.062, .40), (.034, .448), (-.034, .448), (-.062, .40), (-.105, .18)], .12, .015, _fr(ELB - X * .06, LEV, X), 'frame')


def _fr(o, y, z):
    """frame from Y and Z axes"""
    z = unit(z)
    y = unit(y - z * np.dot(y, z))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, o
    return M


def forearm_right(m):
    """built on the left, mirrored at the end"""
    ob, bn = 'Forearm_R', 'forearm_R'
    s = -1
    L = np.linalg.norm(WRI - ELB)
    c = lambda t, f=0., x=0.: ELB + FA * L * t + FF * f + FX * x
    g = Geo()
    # two-rail open forearm
    g.add(cyl(.21, -.165, .165, .03, 24, frame(ELB, X, FF), 'frame'))
    g.add(_lever())
    for f, r in ((.13, .062), (-.14, .075)):
        g.add(solid(Loft([c(.02, f * .7), c(.16, f * 1.15), c(.75, f * 1.0), c(.98, f * .7)], [(.13, r), (.11, r), (.10, r), (.15, r)], 3.6, x=X), 8, 12, .02, 'frame'))
    for t in (.30, .52):
        g.add(solid(Loft([c(t, .13), c(t, -.14)], [(.05, .045), (.05, .045)], 3), 2, 10, .01, 'steel'))
    g.add(bottle(_fr(c(.18, .0, -.02), FF, FA), .075, .52, 'blue'))
    g.add(tube([c(.10, .10, -.16), c(.35, .12, -.20), c(.62, .05, -.19), c(.82, .02, -.14)], .032, 9, 'hose', rib=.037, collars=[0, 1]))
    m.put(ob, mir(g, s), bn)
    # wrist gaiter shell and rear guard
    G = Loft([c(.56, .0, .0), c(.72, -.01, .02), c(.95)], [(.33, .32, .34, .36), (.38, .36, .38, .41), (.30, .29, .30, .32)], 2.3, x=X, phase=.5)
    g = shell(G, .045, .13, 0, closed=True, su=[(.5, .026, .022)], bead=.042, mat='cream', label='gaitR', feats=[feat('hatch', .26, .74, .16, .22, .05), feat('hatch', .74, .27, .16, .20, .05)])
    m.put(ob, mir(g, s), bn)
    rg = Arch([c(.0, -.36), c(.16, -.48), c(.38, -.44), c(.56, -.36)], X, [.20, .28, .26, .18], [.10, .20, .18, .10], n=2.3, out=-FF)
    g = shell(rg, .04, .12, .55, bead=.034, mat='green', label='guardR', feats=slots(.62, .5, 3, .085, .036, .22, 'u'))
    for v in (.16, .84):
        g.add(bolt(rg.frame(.22, v, .002), .02))
    g.add(solid(Loft([c(.22, -.40), c(.22, -.18)], [(.05, .05), (.05, .05)], 3, x=X), 2, 8, .01, 'steel'))
    m.put(ob, mir(g, s), bn)
    Fw = frame(c(.975), FA, X)
    g = ring(.18, .275, -.05, .05, .015, 26, Fw, 'bronze')
    g.add(bolt_ring(Fw @ T(0, 0, .05), .235, 10, .016))
    g.add(ring(.15, .225, .045, .09, .012, 24, Fw, 'steel'))
    m.put(ob, mir(g, s), bn)
    # ---- twin autocannon on the outer side
    o = c(.16, .02, .50)
    M = _fr(o, FF, FA)                      # x: FF x FA ; y: front ; z: along the arm
    if np.dot(M[:3, 0], X) < 0:
        M[:3, 0] *= -1
    g = Geo()
    g.add(box(.30, .46, .92, .035, M @ T(0, 0, .40), 'blue'))
    g.add(box(.22, .30, .06, .015, M @ T(.15, 0, .42) @ R('Y', 90) @ R('Z', 90) if False else M @ T(.165, 0, .42) @ R('Y', 90), 'frame'))
    for z in (.10, .70):
        g.add(box(.36, .50, .07, .015, M @ T(0, 0, z), 'frame'))
        for y in (-.20, .20):
            g.add(bolt(M @ T(.18, y, z) @ R('Y', 90), .020, washer=False))
    for z in (.22, .62):
        p = xf(M, (-.14, 0, z))
        g.add(solid(Loft([p, p - FX * .26], [(.07, .06), (.06, .05)], 3.2, x=FA), 2, 10, .012, 'steel'))
    for y in (-.11, .11):
        B = M @ T(.0, y, .86)
        g.add(lathe([(0, 0), (.088, 0), (.088, .05), (.072, .07), (.072, .30), (.082, .32), (.082, .36), (.060, .38), (0, .38)], 18, B, 'frame'))
        for k in range(6):
            a = k * pi / 3
            g.add(box(.016, .012, .15, .003, B @ R('Z', 60 * k) @ T(.073, 0, .185), 'dark'))
    m.put(ob, mir(g, s), bn)
    g = Geo()
    for y in (-.11, .11):
        B = M @ T(0, y, .86)
        g.add(lathe([(0, .10), (.046, .10), (.046, .92), (.066, .94), (.070, .98), (.070, 1.14), (.060, 1.17), (.034, 1.17), (.034, 1.02, 'dark'), (0, 1.02)], 16, B, 'steel'))
        for k in range(4):
            g.add(box(.02, .020, .09, .004, B @ R('Z', 45 + 90 * k) @ T(.066, 0, 1.06), 'dark'))
        g.add(spring(xf(B, (0, 0, .39)), xf(B, (0, 0, .60)), .060, .010, 6, 5, 'bronze', 10))
    g.add(box(.05, .26, .05, .01, M @ T(0, 0, .86 + .70), 'frame'))
    m.put(ob, mir(g, s), 'autogun_R')
    # ammunition drum behind the elbow and its flexible feed
    dc = c(.02, -.44, .50)
    F = frame(dc, X, FA)
    g = lathe([(0, -.19), (.27, -.19), (.30, -.16), (.30, -.10), (.285, -.09), (.285, .09), (.30, .10), (.30, .16), (.27, .19), (.12, .19), (.10, .22), (0, .22)], 28, F, 'cream')
    g.add(bolt_ring(F @ T(0, 0, .19), .20, 6, .018))
    for k in range(8):
        g.add(box(.04, .022, .17, .005, F @ R('Z', 45 * k) @ T(.287, 0, 0), 'frame'))
    g.add(solid(Loft([dc - X * .18, c(.05, -.16, .12)], [(.07, .07), (.08, .08)], 3), 2, 10, .015, 'steel'))
    path = [dc + FF * .27 + FA * .02, c(.03, .06, .52), c(.09, .16, .52), c(.16, .12, .50)]
    pp = resample(path, 9)
    tn = unit(np.gradient(pp, axis=0))
    for p, t_ in zip(pp, tn):
        g.add(box(.20, .13, .062, .012, _fr(p, np.cross(X, t_), t_) @ R('Z', 0), 'bronze'))
    m.put(ob, mir(g, s), bn)


# ------------------------------------------------------------------------------------------ hands
def hand(m, s):
    k = HAND_K[s]
    S_ = sd(s)
    ob = 'Hand_' + S_
    lay = hand_layout(k)
    g = Geo()
    K = HM @ S(k)
    g.add(lathe([(0, -.13), (.09, -.12), (.15, -.06), (.165, 0), (.15, .06), (.09, .12), (0, .13)], 20, K, 'bronze'))
    g.add(ring(.11, .19, .055, .13, .015, 24, K, 'frame'))
    pal = Loft([(0, .0, .12), (0, .01, .24), (0, .015, .44), (0, .02, .585)], [(.17, .13), (.28, .155), (.36, .16), (.36, .125)], 3.6, x=X)
    g2 = solid(pal, 7, 20, .035, 'frame')
    for x in (-.17, .17):                                     # palm pads
        g2.add(box(.22, .06, .28, .02, T(x * .9, -.138, .40), 'rubber'))
    for x in (-.11, .11):                                     # tendon housings on the back of the hand
        g2.add(lathe([(0, 0), (.034, 0), (.042, .02), (.042, .24), (.03, .26), (0, .26)], 12, T(x, .165, .13), 'steel'))
        g2.add(tube([(x, .165, .38), (x, .16, .58)], .017, 8, 'chrome'))
    g.add(g2.xf(K))
    sc = Arch([(0, .145, .17), (0, .235, .30), (0, .225, .47), (0, .165, .585)], X, [.17, .27, .33, .31], [.04, .075, .075, .05], n=2.6, out=Y)
    g.add(shell(Xf(sc, K), .028 * k, .10, .40, bead=.022 * k, mat='ivory' if s > 0 else 'cream', label='handback', feats=[feat('hatch', .55, .5, .16 * k, .24 * k, .04, w=.02, d=.016)]))
    for x in (-.20, .20):
        g.add(bolt(K @ _fr(v3(x, .215, .47), Z, Y), .015 / 1))
    m.put(ob, mir(g, s), 'hand_' + S_)

    for f, (pts, ax, dirs) in lay.items():
        thumb = f == 'thumb'
        for i in range(3):
            g = Geo()
            p, q, d = pts[i], pts[i + 1], dirs[i]
            l = np.linalg.norm(q - p)
            r = (.092, .080, .070)[i] * k * (1.08 if thumb else 1)
            dorsal = unit(np.cross(d, ax))
            if np.dot(dorsal, Y if not thumb else v3(-.6, .75, 0)) < 0:
                dorsal = -dorsal
            F = _fr(p, dorsal, d)
            # knuckle bearing
            g.add(lathe([(0, -r * 1.02), (r * .80, -r * 1.02), (r * .92, -r * .88), (r * .92, -r * .5), (r * .84, -r * .46), (r * .84, r * .46), (r * .92, r * .5), (r * .92, r * .88), (r * .80, r * 1.02), (0, r * 1.02)],
                        16, frame(p, ax, d), 'bronze', share=f'kn{i}'))
            for e in (-1, 1):
                g.add(bolt(frame(p + ax * e * r * 1.0, ax * e, d), r * .34, washer=False))
            if i < 2:
                c = Loft([p + d * r * .55, p + d * l * .5, q - d * r * .6], [(r * .74, r * .70), (r * .60, r * .62), (r * .66, r * .62)], 3.4, x=ax)
                g.add(solid(c, 4, 12, r * .15, 'frame', share=f'ph{i}'))
                for e in (-1, 1):                              # clevis tabs to the next joint
                    g.add(prism(link2d((0, 0), r * .62, (0, l * .38), r * .42, .95, 6), r * .22, r * .05, _fr(q + ax * (e * r * 1.10) - ax * r * .11, -d, ax), 'steel', share='tab'))
                a = Arch([p + d * r * .35 + dorsal * r * .95, p + d * l * .5 + dorsal * r * 1.42, q - d * r * .25 + dorsal * r * 1.12], ax, [r * .80, r * 1.02, r * .80], [r * .35, r * .55, r * .35], n=2.6, out=dorsal)
                g.add(shell(a, r * .26, .085, .45, bead=r * .20, mat='ivory' if s > 0 else 'cream', label='ph'))
                g.add(tube([p + d * r * .9 - dorsal * r * .78, q - d * r * .8 - dorsal * r * .74], r * .16, 6, 'chrome', n=2))
            else:
                # distal: steel claw over a rubber pad
                c = Loft([p + d * r * .55, p + d * l * .45 + dorsal * r * .05, p + d * l * .86 - dorsal * r * .05, q - dorsal * r * .16], [(r * .74, r * .62), (r * .70, r * .56), (r * .50, r * .40), (r * .22, r * .20)], 2.8, x=ax)
                g.add(solid(c, 6, 12, r * .12, 'rubber', share='pad'))
                a = Arch([p + d * r * .30 + dorsal * r * .95, p + d * l * .42 + dorsal * r * 1.15, p + d * l * .86 + dorsal * r * .70, q + d * r * .35 + dorsal * r * .02], ax, [r * .78, r * .92, r * .68, r * .18], [r * .4, r * .62, r * .5, r * .1], n=2.4, out=dorsal)
                g.add(shell(a, r * .24, .08, .35, bead=r * .16, mat='steel', mat_in='dark', label='claw'))
            if thumb and i == 0:
                g.add(solid(Loft([p - d * .10 * k + v3(.08, 0, 0) * k, p], [(r * .9, r * .9), (r * .8, r * .8)], 3), 2, 12, r * .2, 'frame'))
            m.put(ob, mir(g.xf(HM), s), f'{f}_{i + 1}_{S_}')


def build(m):
    for s in (1, -1):
        yoke(m, s)
        upper_arm(m, s)
        with Q.fine(.36, .55):
            hand(m, s)
    pauldron_left(m)
    pauldron_right(m)
    forearm_left(m)
    forearm_right(m)
