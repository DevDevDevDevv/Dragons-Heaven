"""Breakwater: the four lift pods, each a bell-shaped ducted fan hanging from an armoured swing arm"""
from ht_common import *

BELL = Loft([(0, 0, -.22), (0, 0, -.50), (0, 0, -.80), (0, 0, -1.05), (0, 0, -1.26)], [.63, .74, .91, 1.04, 1.16], 2.0, x=(1, 0, 0), phase=.5)


def bell(k, s):
    """outer bell; its seam faces the hull. v = .5 is outboard"""
    front = k[0] == 'F'
    fw = .33 if (s > 0) == front else .67                    # v of the side that faces the direction of travel
    bk = 1 - fw
    f = [feat('hole', .40, fw, .40, .66, .13, lip=.05), feat('hatch', .42, .50, .40, .50, .09, w=.034, d=.028),
         feat('hole', .40, bk, .30, .40, .10, lip=.045), feat('plate', .86, .50, .17, .46, .05, h=.022)]
    f += slots(.86, fw, 6, .105, .17, .048, 'v') + slots(.86, bk, 4, .105, .17, .048, 'v')
    f += [feat('groove', .40, .14, .30, .34, .07), feat('groove', .40, .86, .30, .34, .07)]
    g = shell(BELL, .055, .15, 0, su=[(.10, .030, .024), (.695, .034, .028)], feats=f, bead=.046, mat='ivory', closed=True, label='bell_' + k)
    for v in (.22, .42, .58, .78):
        g.add(bolt(BELL.frame(.755, v, 0), .020, washer=False))
    for v in (.06, .94):
        g.add(rivet(BELL.frame(.86, v, 0), .022))
    g.add(rung(BELL.frame(.63 if front else .60, .50 + (.10 if s > 0 else -.10), 0) @ R('Z', 90), .22, .065, .014))
    # lifting eye on the hem
    F = BELL.frame(.955, .50, 0)
    g.add(ring(.030, .058, -.018, .018, .006, 14, F @ T(0, 0, .055) @ R('X', 90), 'steel'))
    g.add(box(.09, .06, .03, .008, F @ T(0, 0, .010), 'frame'))
    return g


def duct():
    """the fan's own casing with its girdle of pipes and actuators, seen through the bell's windows"""
    g = lathe([(.600, -.36), (.655, -.34), (.675, -.36), (.675, -.43), (.640, -.45), (.640, -.62), (.672, -.635), (.672, -.70), (.640, -.715), (.640, -.96), (.700, -1.00), (.740, -1.10),
               (.700, -1.16), (.655, -1.16), (.630, -1.06, 'dark'), (.600, -.90), (.600, -.36)], 40, None, 'frame')
    for k in range(12):
        F = R('Z', 30 * k + 15)
        if k % 3 == 0:
            g.add(servo(F @ T(.725, 0, -.93), .062, .30, 'steel', 'bronze'))
            g.add(box(.10, .09, .05, .012, F @ T(.70, 0, -.95), 'frame'))
        elif k % 3 == 1:
            g.add(box(.085, .15, .24, .016, F @ T(.685, 0, -.83), 'green' if k == 4 else 'frame'))
            for e in (-.085, .085):
                g.add(bolt(F @ T(.730, 0, -.83 + e) @ R('Y', 90), .012, washer=False))
        else:
            g.add(bottle(F @ T(.715, 0, -.94), .058, .25, 'red' if k == 5 else 'bronze'))
    for r, z, w, mt in ((.700, -.515, .026, 'bronze'), (.712, -.580, .020, 'hosered'), (.765, -.745, .020, 'hose')):
        a = np.linspace(0, 2 * pi, 41)
        g.add(tube(np.stack([r * np.cos(a), r * np.sin(a), np.full(41, z)], 1), w, 8, mt, smooth=False, caps=False))
    return g


def crown():
    """bolted collar round the intake, with the spider that carries the fan and the gimbal"""
    g = lathe([(.555, -.30), (.555, -.20), (.585, -.165), (.665, -.165), (.690, -.19), (.690, -.245), (.66, -.265), (.62, -.30), (.555, -.30)], 40, None, 'bronze')
    g.add(bolt_ring(T(0, 0, -.165), .628, 20, .017))
    for k in range(6):
        F = R('Z', 60 * k + 30)
        g.add(prism([(.13, -.19), (.60, -.04), (.60, .05), (.34, .10), (.13, .17)], .045, .010, F @ T(0, 0, -.235) @ R('X', 90), 'frame', mid=True))
        g.add(box(.10, .13, .05, .012, F @ T(.585, 0, -.175), 'steel'))
    g.add(lathe([(0, -.50), (.13, -.50), (.165, -.46), (.165, -.14), (.205, -.12), (.205, -.04), (.17, -.02), (.145, .02), (.10, .02), (0, .0)], 24, None, 'frame'))
    g.add(bolt_ring(T(0, 0, -.04), .185, 8, .014))
    g.add(ball((0, 0, .035), .118, (0, 0, 1), 'steel', cut=.5))
    return g


def fan():
    g = lathe([(0, -.80), (.10, -.80), (.175, -.74), (.195, -.66), (.195, -.56), (.17, -.53), (.05, -.50), (0, -.50)], 26, None, 'bronze')
    for k in range(9):
        g.add(blade(R('Z', 40 * k) @ T(0, 0, -.63), .17, .588, .20, .25, 52, 26))
    return g


def skirt():
    """pleated rubber curtain, the glowing lift coil and the steering louvres under the hem"""
    g = Geo()
    P = []
    for i in range(6):
        z = -1.20 - .046 * i
        r = 1.085 - .004 * i * i
        P += [(r, z), (r + .030, z - .020), (r + .004, z - .042)]
    P += [(.985, -1.475), (.955, -1.40), (.975, -1.20), (1.085, -1.20)]
    g.add(lathe(P, 40, None, 'rubber'))
    g.add(lathe([(.800, -1.10), (.940, -1.10), (.955, -1.13), (.955, -1.22), (.930, -1.25), (.800, -1.25), (.785, -1.22), (.785, -1.13), (.800, -1.10)], 40, None, 'bronze'))
    for k in range(16):
        g.add(box(.19, .075, .20, .014, R('Z', 22.5 * k) @ T(.870, 0, -1.175), 'frame'))
    g.add(lathe([(.640, -1.150), (.740, -1.150), (.755, -1.175), (.735, -1.205), (.645, -1.205), (.625, -1.175), (.640, -1.150)], 40, None, 'amber', dens=1.))
    for k in range(5):                                   # louvres across the outlet
        x = (k - 2) * .24
        w = sqrt(.62 ** 2 - x * x)
        g.add(solid(Loft([(x, -w, -1.28), (x, 0, -1.28), (x, w, -1.28)], [(.105, .016)] * 3, 2.0, x=(.25, 0, 1)), 2, 8, .006, 'steel'))
    g.add(ring(.625, .665, -1.36, -1.20, .010, 40, None, 'frame'))
    for k in range(4):
        g.add(box(.26, .035, .09, .010, R('Z', 45 + 90 * k) @ T(.78, 0, -1.27), 'frame'))
    return g


def shoulder_surf(k, s):
    y = HUB[k][1]
    f = k[0] == 'F'
    e = -1 if f else 1
    P = [(s * 1.10, y, 2.36), (s * 1.66, y + e * .02, 2.57), (s * 2.36, y + e * .04, 2.56), (s * 2.98, y + e * .05, 2.27), (s * 3.36, y + e * .05, 1.80)]
    return Arch(P, (0, 1, 0), [.36, .47, .56, .58, .44] if f else [.40, .50, .54, .50, .36], [.13, .17, .21, .22, .14], 2.5, out=(0, 0, 1))


def arm(k, s):
    h, a = HUB[k], ARM[k]
    y = h[1]
    g = Geo()
    for e in (-1, 1):
        P = [(s * 1.26, y + e * .27, 1.98), (s * 1.62, y + e * .27, 2.15), (s * 2.02, y + e * .24, 2.18), (s * 2.45, y + e * .17, 2.06)]
        g.add(solid(Loft(P, [(.135, .050), (.115, .046), (.110, .046), (.105, .050)], 3.4, x=Z), 10, 12, .02, 'frame'))
        g.add(ring(.060, .150, -.060, .060, .012, 22, frame((s * 1.26, y + e * .27, 1.98), Y), 'frame'))
        g.add(bolt_ring(frame((s * 1.26, y + e * .332, 1.98), Y * e), .105, 7, .012))
        g.add(box(.20, .05, .022, .006, T(s * 1.80, y + e * .255, 2.29), 'steel'))
    g.add(cyl(.058, -.31, .31, .012, 18, frame((s * 1.80, y, 2.07), Y), 'steel'))        # suspension cross shaft
    for e in (-.215, 0, .215):
        g.add(ring(.056, .080, -.028, .028, .008, 16, frame((s * 1.80, y + e, 2.07), Y), 'bronze'))
    g.add(solid(Loft([(s * 2.45, y, 2.17), (s * 2.45, y, 1.99)], [(.20, .22), (.185, .19)], 3.0, x=X), 3, 20, .02, 'frame'))   # gimbal head
    g.add(lathe([(.100, -.03), (.175, -.03), (.185, .0), (.185, .05), (.165, .07), (.10, .07)], 22, T(s * 2.45, y, 1.975), 'bronze'))
    g.add(filler(T(s * 2.45, y, 2.185), .075))
    g.add(cyl(.047, -.24, .24, .01, 16, frame((s * 2.08, y, 2.15), Y), 'frame'))
    # armour plate on top of the arm, standing off on four posts
    A = shoulder_surf(k, s)
    f = k[0] == 'F'
    col = {'FL': 'ivory', 'FR': 'red', 'RL': 'blue', 'RR': 'ivory'}[k]
    fs = [feat('hatch', .30, .50, .34, .46, .08), feat('groove', .76, .50, .34, .54, .09)] + slots(.515, .50, 5, .10, .20, .046, 'v')
    if not f:
        fs = [feat('hole', .33, .50, .30, .44, .10, lip=.045), feat('hatch', .80, .50, .26, .40, .07)] + slots(.575, .26, 3, .085, .042, .18, 'u') + slots(.575, .74, 3, .085, .042, .18, 'u')
    p = shell(A, .052, .13, .22, su=[(.135 if f else .13, .028, .022), (.625 if f else .685, .030, .025)], feats=fs, bead=.044, mat=col, label='shoulder_' + k)
    for u, v in ((.21, .24), (.21, .76), (.63 if f else .70, .22), (.63 if f else .70, .78)):
        b = A.at(u, v, -.06)
        c = v3(b[0] - s * .02, y + np.sign(b[1] - y) * .25, 2.14 if b[2] > 2.3 else b[2] - .16)
        g.add(beam(c, b, (.034, .034), x=X, n=2.4, nu=2, nv=8, cap=.008, mat='steel'))
        g.add(cyl(.052, -.030, .004, .006, 12, A.frame(u, v, -.058), 'frame'))
    for u, v in ((.06, .30), (.06, .70), (.955, .34), (.955, .66)):
        p.add(bolt(A.frame(u, v, 0), .021))
    g.add(p)
    return g


def build(m):
    for k, h in HUB.items():
        s = int(np.sign(h[0]))
        M = T(*h)
        o = 'Pod_' + k
        m.put(o, bell(k, s).xf(M), 'pod_' + k)
        for q, b in ((duct(), 'pod_'), (crown(), 'pod_'), (skirt(), 'pod_'), (fan(), 'fan_')):
            m.put(o, q.share(f'pod_{b}{"dcsf"[len(m.parts) % 4]}{q.nv}').xf(M), b + k)
        m.put('Arm_' + k, arm(k, s), 'arm_' + k)
        for i in 'ab':
            put_cyl(m, f'susp_{k}_{i}', 'Arm_' + k, 'Arm_' + k)
        # feed hoses from the hull into the crown, slack enough for the arm's travel
        y = h[1]
        for e, r, mt in ((.40, .040, 'hose'), (-.40, .034, 'hosered')):
            P = [(s * 1.12, y + e * .8, 1.70), (s * 1.34, y + e, 1.80), (s * 1.60, y + e * 1.05, 2.02), (s * 1.86, y + e * .95, 2.02), (s * 2.02, y + e * .8, 1.84), (s * 2.10, y + e * .7, 1.74)]
            t = tube(P, r, 10, mt, rib=.048, collars=[0, 1])
            m.hose('Arm_' + k, t, [(0, 'hull'), (.15, 'hull'), (.62, 'arm_' + k), (.86, 'pod_' + k), (1, 'pod_' + k)])
