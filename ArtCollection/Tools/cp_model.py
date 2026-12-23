from cp_common import *
from mechkit import Model
from tk_model import LODS, quality
import ca_body, ca_legs, ca_arms, ca_head
from ca_rig import NOZ, NOZD, POD
NAME, SHORT = 'Mech07_Castellan_Parts', 'CastellanParts'
FOLDER = 'Mecha'


def put(m, part, bone, g, s=0):
    m.put(f'{part}__{bone}' + (f'_{sd(s)}' if s else ''), mir(g, s) if s else g, bone + (f'_{sd(s)}' if s else ''))


def tile(S_, u, v, out, off=.050, t=.075, mat='blue', label='', br=.017):
    """a brick of fired clay that follows the plate under it, folds and all, on four bolts"""
    b = S_
    ku, kv = (b.ku, b.kv) if isinstance(b, Net) else (np.linspace(*u, 4), np.linspace(*v, 4))
    us = [u[0]] + [float(q) for q in ku if u[0] + .03 < q < u[1] - .03] + [u[1]]
    vs = [v[0]] + [float(q) for q in kv if v[0] + .03 < q < v[1] - .03] + [v[1]]
    rows = [[S_.at(a, c, off + t) for c in vs] for a in us]
    g, P = plate(rows, out, t=t, mat=mat, label=label, res=.12, bead=.020, bolts=((.10, .10), (.10, .90), (.90, .10), (.90, .90)), br=br)
    return g


# ------------------------------------------------------------------ armour
def composite(m):
    P = 'ArmourComposite'
    for s in (1, -1):
        n = sd(s)
        a, b = Net(ca_body.BR[:3], -Y), Net(ca_body.BR[2:], -Y)
        g = Geo()
        for i, (u, v, mt) in enumerate((((.05, .46), (.05, .47), 'blue'), ((.05, .46), (.53, .95), 'cream'), ((.54, .95), (.05, .47), 'cream'), ((.54, .95), (.53, .95), 'blue'))):
            g.add(tile(a, u, v, -Y, mat=mt, label=('tileA' if i == 1 else 'tileB' if i == 2 else 'tile%d' % i) + n))
        for i, (v, mt) in enumerate((((.06, .47), 'blue'), ((.53, .94), 'blue'))):
            g.add(tile(b, (.10, .88), v, -Y, mat=mt, label=f'tileL{i}' + n))
        m.put(f'{P}__chest_{n}', mir(g, s), 'chest')
        # shins: three courses either side of the keel
        rows = ca_legs.ringnet([(3.02, [(-.42, .06), (-.36, -.30), (0, -.44), (.38, -.30), (.46, .06)]), (2.55, [(-.48, .08), (-.42, -.42), (0, -.60), (.46, -.42), (.55, .08)]),
                                (1.95, [(-.52, .10), (-.46, -.48), (0, -.68), (.52, -.48), (.64, .10)]), (1.32, [(-.58, .12), (-.52, -.60), (0, -.84), (.60, -.60), (.74, .12)]), (.98, [(-.62, .14), (-.58, -.70), (0, -.98), (.68, -.70), (.82, .14)])])
        S_ = Net(rows, FWD)
        g = Geo()
        kv = [float(q) for q in S_.kv]
        for i, u in enumerate(((.17, .35), (.385, .635), (.67, .915))):
            for j, v in enumerate(((kv[1] + .015, kv[2] - .012), (kv[2] + .012, kv[3] - .015))):
                g.add(tile(S_, u, v, FWD, mat='blue' if (i + j) % 2 else 'cream', label=f'tileG{i}{n}' if j == 0 else f'tileH{i}{n}'))
        put(m, P, 'shin', g, s)
        # shoulders: over the square one three bricks, over the round one four
        if s > 0:
            S_ = Net(ca_arms.cross([(1.52, 9.40), (2.04, 9.54), (2.48, 9.32), (2.70, 8.82), (2.74, 8.34)], (-.86, -.68, 0, .68, .86)), v3(.6, 0, 1))
            g = Geo()
            for i, v in enumerate(((.15, .37), (.39, .61), (.63, .85))):
                g.add(tile(S_, (.62, .94), v, X, mat='cream' if i == 1 else 'blue', label=f'tileP{(i + 1) % 2}L' if i < 2 else 'tileP2L'))
            m.put(f'{P}__pauldron_L', g, 'pauldron_L')
        else:
            D = Loft([(2.00, ca_arms.CY, 9.62), (2.02, ca_arms.CY, 9.50), (2.06, ca_arms.CY, 9.18), (2.08, ca_arms.CY, 8.74), (2.08, ca_arms.CY, 8.30)], [(.20, .20), (.50, .50), (.70, .76), (.76, .84), (.72, .80)], [2.1, 2.2, 2.4, 2.5, 2.5], x=X, y=Y, phase=0.)
            k = Sub(D, (0, 1), (-.345, .345))
            g = Geo()
            for i, v in enumerate(((.07, .27), (.29, .49), (.51, .71), (.73, .93))):
                q = shell_(Off(Sub(k, (.66, .93), v), .11), .07, .12, .06, bead=.022, mat='blue' if i % 2 else 'cream', label='tileP0R' if i == 1 else f'tileP{i + 3}R')
                for a, b_ in CORN:
                    q.add(bolt(Off(Sub(k, (.66, .93), v), .112).frame(a, b_, 0), .017))
                g.add(q)
            m.put(f'{P}__pauldron_R', g.xf(MIRX), 'pauldron_R')


class Off(Surf):
    """a surface lifted off another"""

    def __init__(self, b, n):
        self.b, self.n, self.sgn = b, n, 1.
        a = np.array([.5])
        if np.dot(self.N(a, a)[0], np.asarray(b.N(a, a))[0]) < 0:
            self.sgn = -1.

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return np.asarray(self.b.P(u, v)) + np.asarray(self.b.N(u, v)) * self.n


# ------------------------------------------------------------------ legs
def strider(m):
    P = 'LegsLong'
    for s in (1, -1):
        a, b = lg(.70, .16, 2.92), lg(1.02, .20, 1.18)
        g = Geo()
        d = unit(b - a)
        F = frame(a, d, FWD)
        L = float(np.linalg.norm(b - a))
        for y in (-.13, .13):
            G = F @ T(y, 0, 0)
            g.add(lathe([(0, -.06), (.060, -.06), (.078, -.03), (.078, .62), (.090, .64), (.090, .72), (.066, .75), (.040, .76)], 20, G, 'red'))
            g.add(lathe([(.040, .70), (.040, L - .14), (.070, L - .10), (.070, L + .02), (.050, L + .05), (0, L + .05)], 18, G, 'chrome'))
            g.add(spring(xf(G, (0, 0, .76)), xf(G, (0, 0, L - .12)), .072, .017, 8, 7, 'steel'))
        for z in (.10, .50, L - .04):                              # what holds them to the shin
            q = xf(F, (0, 0, z))
            g.add(beam(q + FWD * .19, q - FWD * .19, (.055, .050), x=d, nu=3, nv=12, cap=.010))
            h = float(q[2])
            g.add(beam(q, lg(.50 if h > 2 else .62, .12, h - .02), (.055, .060), x=FWD, nu=3, nv=12, cap=.010))
        put(m, P, 'shin', g, s)
        # and to the thigh a leaf spring of five blades, clamped twice
        g = Geo()
        for k in range(5):
            l, x = .62 - .09 * k, .56 + .034 * k
            g.add(beam(lg(x - .02, -.02, 4.02 + l), lg(x + .02, -.02, 4.02 - l), (.014, .115), x=KAX, nu=6, nv=10, cap=.004, mat='steel' if k % 2 else 'blue'))
        for z in (3.86, 4.18):
            g.add(box(.26, .30, .07, .014, frame(lg(.60, -.02, z), Z, KAX), 'red'))
        put(m, P, 'thigh', g, s)


# ------------------------------------------------------------------ thrusters
def ramjets(m):
    P = 'JetsRam'
    for s in (1, -1):
        F = frame(NOZ, NOZD, X)
        # an annular intake round the bell, and a longer throat behind it
        g = lathe([(.405, .22), (.470, .16), (.520, .19), (.535, .30), (.530, .62), (.500, .84), (.440, .98), (.415, 1.00), (.405, .97), (.455, .82), (.470, .62), (.468, .32), (.440, .26), (.405, .22)], 40, F, 'cream' if s > 0 else 'blue')
        g.add(lathe([(.322, .74), (.350, .76), (.375, .95), (.395, 1.18), (.398, 1.26), (.380, 1.26), (.350, 1.00), (.300, .80)], 36, F, 'steel'))
        for z, r in ((.86, .366), (1.02, .384), (1.18, .398)):
            g.add(ring(r - .008, r + .020, z - .018, z + .018, .006, 34, F, 'bronze'))
        for a in range(10):                                       # vanes in the annulus
            q = F @ R('Z', 36 * a + 9)
            g.add(box(.115, .014, .34, .004, q @ T(.435, 0, .48), 'steel'))
        for a in (45, 135, 225, 315):
            q = F @ R('Z', a)
            g.add(box(.05, .15, .20, .012, q @ T(.545, 0, .46), 'red'))
            g.add(bolt(frame(xf(q, (.572, 0, .40)), xf(q, (1, 0, 0)) - xf(q, (0, 0, 0)), NOZD), .016))
        g.add(tube([xf(F, (.52, .06, .72)), xf(F, (.50, .16, .92)), xf(F, (.40, .18, 1.04))], .024, 8, 'hosered', rib=.030, collars=[0, 1]))
        put(m, P, 'nozzle', g, s)


# ------------------------------------------------------------------ reactor
def deepcell(m):
    P = 'ReactorDeep'
    g = Geo()
    for s in (-1, 1):
        x = s * .53
        M_ = T(x, 2.13, 7.62)
        g.add(lathe([(0, .0), (.11, .0), (.155, .04), (.155, .12), (.130, .15), (.130, 1.04), (.155, 1.07), (.155, 1.16), (.10, 1.21), (.05, 1.22), (.05, 1.27), (0, 1.27)], 28, M_, 'steel'))
        for k in range(9):
            g.add(ring(.125, .178, .20 + .095 * k, .228 + .095 * k, .005, 30, M_, 'blue'))
        for a in (60, 90, 120):                                   # the cell glows through slits
            q = M_ @ R('Z', a)
            g.add(box(.020, .030, .74, .006, q @ T(.136, 0, .60), 'amber'))
        for z in (.08, 1.11):
            g.add(ring(.150, .172, z - .035, z + .035, .006, 30, M_, 'red'))
            g.add(beam((x, 2.02, 7.62 + z), (x * .98, 1.80, 7.62 + z), (.09, .05), x=X, nu=3, nv=12, cap=.010))
        g.add(tube([(x, 2.13, 8.88), (x, 2.10, 9.00), (x * .82, 1.96, 9.04), (x * .70, 1.70, 9.00)], .034, 9, 'hosered', rib=.042, collars=[0, 1]))
    g.add(box(1.02, .10, .12, .018, T(0, 2.06, 7.58), 'frame'))
    g.add(box(.30, .14, .20, .022, T(0, 2.10, 7.62), 'red'))
    g.add(lens(frame((0, 2.17, 7.62), Y, Z), .045, .05, 'amber', 'steel'))
    m.put(f'{P}__backpack', g, 'backpack')


# ------------------------------------------------------------------ weapons
def rifled(m):
    P = 'CannonsLong'
    for s in (1, -1):
        G = GF(0)
        g = lathe([(.110, 3.28), (.178, 3.30), (.192, 3.34), (.192, 4.10), (.178, 4.16), (.130, 4.22), (.122, 5.06), (.140, 5.08), (.140, 5.14), (.112, 5.16), (.112, 5.72), (.074, 5.72), (.070, 5.50, 'dark'), (0, 5.40, 'dark')], 34, G, 'steel')
        for z in (3.42, 3.66, 3.90, 4.06):
            g.add(ring(.188, .210, z - .022, z + .022, .006, 32, G, 'bronze'))
        for z in (5.22, 5.40, 5.58, 5.74):                        # four baffles and their side cheeks
            g.add(ring(.100, .205, z - .020, z + .022, .008, 30, G, 'steel'))
        for y in (-.155, .155):
            g.add(beam(gp(5.18, y), gp(5.78, y), (.060, .020), x=X, nu=4, nv=10, cap=.006, mat='red'))
        for x in (-.150, .150):                                   # tie rods from the sleeve to the brake
            g.add(cyl(.018, 4.12, 5.20, .004, 10, GF(0, 0, x), 'chrome'))
        g.add(box(.05, .09, .06, .010, GF(4.60, .150), 'frame'))
        put(m, P, 'gun_recoil', g, s)


def drumfeed(m):
    P = 'ForearmDrum'
    q = lambda a, y=0., x=0.: FA(a, .66 + x, y)
    D = frame(q(.30, .47, .02), FX, FD)
    g = lathe([(0, -.17), (.28, -.17), (.315, -.145), (.315, -.05), (.295, -.035), (.295, .035), (.315, .05), (.315, .145), (.28, .17), (.12, .17), (.11, .205, 'bronze'), (0, .205, 'bronze')], 36, D, 'cream')
    for a in range(8):
        k = D @ R('Z', 45 * a + 10)
        g.add(box(.17, .045, .016, .004, k @ T(.200, 0, .175), 'steel'))
        g.add(box(.17, .045, .016, .004, k @ T(.200, 0, -.175), 'steel'))
    g.add(bolt_ring(D @ T(0, 0, .175), .285, 12, .012))
    g.add(ring(.300, .330, -.030, .030, .008, 36, D, 'red'))
    m.put(f'{P}__arm_gun', g.xf(MIRX), 'arm_gun')


def seeker(m):
    P = 'RocketsSeeker'
    F = frame(POD + v3(0, .02, .30), unit(v3(0, -.62, .78)), X)
    g = box(.56, .20, .34, .030, F @ T(0, .36, .06), 'blue')
    g.add(box(.60, .06, .38, .014, F @ T(0, .27, .06), 'frame'))
    for x, r in ((-.16, .062), (0, .088), (.16, .062)):
        g.add(lens(F @ T(x, .37, .235), r, .08, 'amber', 'steel', hood=.05))
    g.add(cyl(.012, 0, .42, .003, 8, frame(xf(F, (-.24, .44, -.06)), unit(v3(-.10, .5, 1)), X), 'steel'))
    g.add(ball(xf(F, (-.24, .44, -.06)) + unit(v3(-.10, .5, 1)) * .42, .022, Z, 'red', 6, 10))
    for i in range(4):
        for j in range(2):                                        # an eye in the nose of every rocket
            Q = F @ T(-.345 + .23 * i, -.115 + .23 * j, .30)
            g.add(lathe([(.062, .00), (.058, .04), (.044, .085), (.034, .10), (.030, .095, 'amber'), (0, .112, 'amber')], 16, Q, 'blue'))
    for s in (-1, 1):                                             # steering boxes at the sides
        g.add(box(.07, .30, .40, .014, F @ T(s * .515, 0, .02), 'red'))
    m.put(f'{P}__pod', g, 'pod')


# ------------------------------------------------------------------ sensors
def longeye(m):
    P = 'SensorsLong'
    c = ca_head.h_(0, .12, 10.93)
    F = frame(c, X, Y)                                            # along the tube
    g = lathe([(.0, -.74), (.120, -.74), (.135, -.72), (.135, -.50), (.105, -.46), (.105, -.16), (.128, -.12), (.128, .12), (.105, .16), (.105, .46), (.135, .50), (.135, .72), (.120, .74), (0, .74)], 30, F, 'blue')
    for z in (-.60, .60):
        g.add(ring(.130, .150, z - .10, z - .07, .005, 30, F, 'red'))
        W_ = frame(c + X * z - Y * .105, -Y, Z)
        g.add(lathe([(.085, .0), (.108, .01), (.108, .10), (.090, .105), (.080, .06, 'dark'), (0, .06, 'dark')], 26, W_, 'steel'))
        g.add(lens(W_ @ T(0, 0, .055), .070, .06, 'lens', 'steel'))
    W_ = frame(c - Y * .10, -Y, Z)
    g.add(lens(W_ @ T(0, 0, .02), .050, .07, 'amber', 'steel', hood=.04))
    for x in (-.24, .24):
        g.add(beam(c + X * x - Z * .06, ca_head.h_(x * .9, .14, 10.50), (.040, .070), x=X, nu=3, nv=10, cap=.008))
        g.add(ring(.104, .128, -.045, .045, .008, 28, frame(c + X * x, X, Y), 'bronze'))
    g.add(tube([c + v3(.30, .08, 0), c + v3(.34, .22, -.10), c + v3(.30, .34, -.36), c + v3(.24, .34, -.62)], .020, 8, 'hosered', rib=.026, collars=[0, 1]))
    m.put(f'{P}__head', g, 'head')


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.lod = lod
    m.density = {}
    for f in (composite, strider, ramjets, deepcell, rifled, drumfeed, seeker, longeye):
        f(m)
    quality('MASTER')
    return m
