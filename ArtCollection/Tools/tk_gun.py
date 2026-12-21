"""Tollkeeper shoulder cannon (stowed upright like a raised toll bar) and the lantern mast."""
from tk_common import *
from tk_torso import COWL
from tk_arms import _fr

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
GP = v3(-1.88, 1.27, 8.44)                         # elevation trunnion
GA = unit(v3(-.035, .13, 1.0))                     # stowed bore axis
GM = _fr(GP, Y, GA)                                # local: Z bore, Y gun-top, X toward the body
LEVER = xf(GM, (.335, -.15, .315))                 # elevation crank pin, a stud on the cradle wall
JACK0 = v3(-1.50, .62, 7.66)


def gun(m):
    # pedestal off the shoulder girder
    g = Geo()
    g.add(solid(Loft([(-1.22, .22, 7.32), (-1.42, .46, 7.40), (-1.50, .90, 7.60), (-1.50, 1.20, 8.02), (-1.50, 1.27, 8.44)], [(.19, .17), (.17, .15), (.15, .13), (.16, .13), (.25, .13)], 3.4, x=(0, .7, .7)), 12, 16, .05, 'frame'))
    g.add(bearing(frame((-1.50, 1.27, 8.44), X, Z), .230, .34, 'bronze', 'frame', 9))
    g.add(box(.30, .24, .14, .03, T(-1.48, .60, 7.535), 'frame'))
    for q in (-.10, .10):
        g.add(prism([(-.07, -.10), (.07, -.10), (.06, .06), (0, .10), (-.06, .06)], .04, .008, _fr(JACK0 + X * (q - .02) + Z * .0, Z, X), 'steel'))
    for p, n in (((-1.625, 1.04, 7.78), (-1, 0, 0)), ((-1.625, .88, 7.62), (-1, 0, 0)), ((-1.625, 1.16, 7.98), (-1, 0, 0))):
        g.add(bolt(frame(p, n), .028))
    g.add(tube([(-1.30, .42, 7.50), (-1.36, .78, 7.82), (-1.34, 1.10, 8.22), (-1.42, 1.46, 8.50), (-1.66, 1.56, 8.36)], .045, 10, 'hose', rib=.052, collars=[0, 1]))
    m.put('Cannon', g, 'gun_base')
    B, RD = hydraulic(JACK0, LEVER, .066, X, .50, 'frame', port=(0, -1, 0), stroke=STROKE['gun'])
    m.put('Cannon', B, 'hyd_gun_a')
    m.put('Cannon', RD, 'hyd_gun_b')

    # ------------- cradle and breech (elevating mass)
    g = Geo()
    g.add(solid(Loft([(0, 0, -.62), (0, .01, -.40), (0, .02, .20), (0, .015, .52), (0, .0, .70)], [(.24, .25), (.27, .29), (.27, .30), (.245, .26), (.20, .20)], 3.4, x=X), 8, 20, .02, 'blue'))
    g.add(lathe([(.10, .66), (.245, .66), (.262, .68), (.262, .755), (.245, .775), (.205, .775)], 28, None, 'frame'))
    g.add(bolt_ring(T(0, 0, .775), .234, 12, .014))
    g.add(cyl(.215, .22, .40, .02, 24, T(.0, 0, 0) @ R('Y', 90), 'frame'))          # trunnion stub
    g.add(prism(link2d((0, 0), .13, (-.15, .315), .085, .9, 7), .05, .012, T(.255, 0, 0) @ _fr(v3(0, 0, 0), Z, X), 'steel'))
    g.add(cyl(.040, .0, .115, .008, 12, frame(v3(.290, -.15, .315), X), 'bronze'))
    g.add(box(.56, .60, .10, .02, T(0, .02, .52), 'frame'))
    g.add(box(.60, .64, .09, .02, T(0, .02, -.34), 'frame'))
    for z in (.52, -.34):
        for a in (-1, 1):
            for b in (-1, 1):
                g.add(bolt(T(a * (.285 if z > 0 else .305), .02 + b * .20, z) @ R('Y', 90 * a), .022, washer=False))
    # breech ring with sliding block and handle
    g.add(box(.52, .50, .42, .05, T(0, 0, -.86), 'frame'))
    g.add(box(.18, .58, .26, .02, T(0, .02, -.90), 'steel'))
    g.add(lathe([(0, 0), (.15, 0), (.15, .05), (.11, .08), (.07, .08), (.06, .04, 'dark'), (0, .04)], 20, T(0, 0, -1.07) @ R('X', 180), 'steel'))
    g.add(tube([(-.27, -.06, -.90), (-.36, -.06, -.90), (-.40, -.06, -1.02), (-.40, -.06, -1.22)], .020, 8, 'steel'))
    g.add(lathe([(0, 0), (.032, .01), (.036, .06), (.028, .12), (0, .13)], 10, T(-.40, -.06, -1.20) @ R('X', 180), 'red'))
    # recuperators above the bore
    for x in (-.115, .115):
        F = T(x, .285, -.46)
        g.add(lathe([(0, 0), (.070, 0), (.082, .02), (.082, .12), (.072, .14), (.072, .80), (.082, .82), (.082, .90), (.072, .92), (.072, 1.62), (.088, 1.64), (.088, 1.76), (.07, 1.79), (.048, 1.79), (0, 1.79)], 16, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, 1.79), .062, 6, .009))
    for z in (-.36, .50, 1.18):
        g.add(box(.40, .10, .07, .015, T(0, .285, z), 'steel'))
    # barrel sleeve with cooling slots
    P = [(.135, .76), (.20, .765), (.215, .79), (.215, .92), (.185, .95), (.185, 1.48), (.21, 1.51), (.21, 1.64), (.19, 1.67), (.135, 1.67), (.135, .76)]
    g.add(lathe(P, 24, None, 'frame'))
    for k in range(8):
        for z in (1.08, 1.34):
            g.add(box(.02, .05, .18, .008, R('Z', 45 * k + 22.5) @ T(.183, 0, z), 'dark'))
    # revolver magazine on the outer side
    F = T(-.46, -.02, -.78)
    g.add(lathe([(0, 0), (.22, 0), (.25, .03), (.25, .12), (.235, .14), (.235, .50), (.25, .52), (.25, .62), (.22, .65), (0, .65)], 26, F, 'cream'))
    for k in range(6):
        a = 60 * k + 30
        g.add(lathe([(.062, 0), (.062, .10), (.050, .17), (.022, .235), (0, .245)], 12, F @ R('Z', a) @ T(.135, 0, .64), 'bronze' if k % 2 else 'red'))
        g.add(box(.02, .07, .34, .006, F @ R('Z', a + 30) @ T(.237, 0, .32), 'frame'))
    g.add(cyl(.05, .62, .74, .01, 12, F, 'steel'))
    g.add(solid(Loft([(-.24, 0, -.48), (-.46, 0, -.48)], [(.10, .05), (.09, .05)], 3.2, x=Y), 2, 10, .012, 'steel'))
    # ranging sight
    g.add(box(.17, .15, .34, .02, T(.0, .40, .16), 'cream'))
    g.add(lens(T(0, .41, .345), .046, .06, 'lens', 'frame'))
    m.put('Cannon', g.xf(GM), 'gun_pitch')

    # ------------- recoiling barrel: banded red and ivory, the toll bar
    P = [(0, -.42), (.10, -.42), (.10, .72), (.128, .74), (.128, 1.70), (.112, 1.74), (.112, 2.24), (.150, 2.27), (.150, 2.42), (.112, 2.45)]
    z = 2.45
    bands = ['ivory', 'red'] * 3
    r = .108
    for i, b in enumerate(bands):
        P += [(r, z + .004, b), (r - .0015, z + .235, b)]
        z += .235
        r -= .0025
    P += [(.094, z + .01, 'steel'), (.092, z + .10)]
    z += .10
    P += [(.135, z + .03, 'frame'), (.150, z + .06), (.150, z + .17), (.110, z + .19), (.110, z + .25), (.150, z + .27), (.150, z + .38), (.110, z + .40), (.110, z + .46),
          (.142, z + .48), (.142, z + .56), (.125, z + .585), (.066, z + .585), (.060, z + .40, 'dark'), (0, z + .40)]
    g = lathe(P, 22, None, 'steel')
    for zz in (z + .22, z + .43):                  # brake webs
        for k in (45, 135, 225, 315):
            g.add(box(.05, .035, .08, .006, R('Z', k) @ T(.125, 0, zz), 'frame'))
    # recuperator rods and their collar
    g.add(ring(.10, .165, 2.28, 2.41, .012, 22, None, 'bronze'))
    g.add(box(.36, .17, .10, .02, T(0, .235, 2.34), 'frame'))
    for x in (-.115, .115):
        g.add(cyl(.034, .30, 2.34, .006, 12, T(x, .285, 0), 'chrome'))
        g.add(bolt(T(x, .285, 2.39), .030, washer=True))
    m.put('Cannon', g.xf(GM), 'gun_recoil')


MAST = [COWL.at(.395, .665, .02)]
MAST += [MAST[0] + v3(.10, .38, .66), v3(1.12, 1.62, 9.66), v3(1.17, .98, 10.46), v3(1.15, .12, 10.62), v3(1.12, -.46, 10.30), v3(1.11, -.56, 10.04)]
MAST_MID = v3(1.12, 1.62, 9.66)
HOOK = v3(1.11, -.56, 10.04)


def mast(m):
    # socket on the cowl
    g = Geo()
    F = COWL.frame(.395, .665, .0)
    g.add(lathe([(.20, -.03), (.20, .035), (.17, .05), (.13, .05), (.12, .10), (.095, .14), (0, .14)], 24, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, .05), .165, 8, .018))
    m.put('Torso', g, 'chest')
    g = Geo()
    c = Crv(MAST)
    a, t = c.arc()
    d0 = unit(c.d(np.array([0.]))[0])
    g.add(lathe([(0, -.04), (.085, -.04), (.11, 0), (.11, .16), (.095, .19), (.095, .34), (.08, .37), (0, .37)], 18, frame(MAST[0] + F[:3, 2] * .08, d0), 'bronze'))
    for k in range(3):
        g.add(prism([(0, 0), (.16, 0), (.10, .10), (0, .26)], .03, .006, frame(MAST[0] + F[:3, 2] * .08, d0) @ R('Z', 120 * k + 20) @ T(.07, .015, .0) @ R('X', 90), 'frame'))
    m.put('Mast', g, 'mast_1')
    st = [(0, 'mast_1'), (.30, 'mast_1'), (.62, 'mast_2'), (1, 'mast_2')]
    tb = tube(MAST, [.078, .072, .062, .052, .044, .036, .030], 12, 'frame', n=34)
    m.hose('Mast', tb, st)
    # pulse cable spiralling loosely round the crook
    P = c(np.interp(np.linspace(.06, .985, 60), a, t))
    Tn = unit(np.gradient(P, axis=0))
    off = []
    for i, (p, q) in enumerate(zip(P, Tn)):
        s1 = X
        s2 = np.cross(q, s1)
        w = 2 * pi * i / 60 * 4.5
        rr = .098 - .050 * i / 60
        off.append(p + s1 * cos(w) * rr + s2 * sin(w) * rr)
    cb = tube(off, .016, 6, 'hosered', n=70)
    m.hose('Mast', cb, st)
    for i, s_ in enumerate((.12, .27, .42, .56, .70, .84)):
        q = float(np.interp(s_, a, t))
        p, d = c(np.array([q]))[0], unit(c.d(np.array([q]))[0])
        r = .074 - .046 * s_
        g = lathe([(r * .9, -.035), (r * 1.38, -.03), (r * 1.38, .03), (r * .9, .035)], 14, frame(p, d), 'bronze' if i % 2 == 0 else 'steel')
        m.put('Mast', g, 'mast_1' if s_ < .46 else 'mast_2')
    # hook and shackle
    g = Geo()
    g.add(tube([HOOK + v3(0, .02, .06), HOOK + v3(0, -.05, -.02), HOOK + v3(0, -.03, -.10), HOOK + v3(0, .045, -.09), HOOK + v3(0, .06, -.03)], .020, 8, 'steel', n=14))
    m.put('Mast', g, 'mast_2')
    # ------------- the lantern
    o = HOOK + v3(0, 0, -.06)
    L = T(*o)
    g = Geo()
    g.add(tube(xf(L, [(-.055, 0, -.07), (-.06, 0, -.01), (0, 0, .035), (.06, 0, -.01), (.055, 0, -.07)]), .014, 8, 'steel', n=14))
    g.add(lathe([(0, -.05), (.06, -.05), (.075, -.07), (.07, -.10), (.10, -.125), (.205, -.205), (.225, -.235), (.215, -.26), (.17, -.262), (.15, -.25, 'dark'), (0, -.25)], 22, L, 'bronze'))
    for k in range(8):
        g.add(box(.035, .030, .016, .003, L @ R('Z', 45 * k) @ T(.135, 0, -.152) @ R('Y', 38), 'dark'))
    g.add(lathe([(0, -.25), (.115, -.25), (.128, -.28), (.128, -.60), (.115, -.63), (0, -.63)], 20, L, 'amber'))
    g.add(lathe([(0, -.28), (.035, -.28), (.045, -.34), (.035, -.40), (.045, -.46), (.035, -.54), (0, -.56)], 10, L, 'steel'))
    g.add(lathe([(0, -.62), (.15, -.62), (.17, -.615), (.205, -.63), (.21, -.66), (.17, -.71), (.09, -.745), (.06, -.78), (.065, -.82), (.04, -.86), (0, -.87)], 22, L, 'bronze'))
    for k in range(6):
        q = L @ R('Z', 60 * k + 15)
        g.add(tube(xf(q, [(.185, 0, -.24), (.205, 0, -.34), (.205, 0, -.54), (.185, 0, -.64)]), .011, 6, 'bronze', n=6))
    for z in (-.365, -.515):
        g.add(ring(.194, .212, z - .008, z + .008, .003, 22, L, 'bronze'))
    g.add(tube(xf(L, [(.03, 0, -.84), (.05, .02, -.98), (.03, .0, -1.14)]), .006, 5, 'steel', n=6))
    m.put('Mast', g, 'lantern')


def build(m):
    gun(m)
    mast(m)
