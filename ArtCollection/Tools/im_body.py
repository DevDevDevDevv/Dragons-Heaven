"""The people of the Imperial airship. One kit, seven figures (KIND):
  officer   cream long coat buttoned to one side, peaked cap, cross belt and holster
  captain   of the watch: a trooper's green coat, breastplate, one crimson cape, square jaw
  colonel   of the staff: dark blue, epaulettes with fringes, sash, sabre, cloak, a grey beard
  engineer  a boiler suit, tools at the belt, goggles pushed up on a leather cap
  steward   white shirt, waistcoat, a long apron
  medic     the ship's surgeon: a long white coat, spectacles, a bag
  guard     of the archive: the trooper in blue and cream with a crest on the helmet and a crimson cloth before him
  gunner    the heavy one: the trooper in iron and oxblood, broad shoulders, a collar of plate, cartridges across the chest and their drum on his back
Clothes are cut from the trooper's patterns (tp_body), faces and hair are those of the people of the city (dh_people), all on Avocet's skeleton"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dh_people')]
from tp_body import *
import tp_body as TB, tp_gear as TG, av_gear as G, rd_body as RB, rd_gear as RG_
import cv_head, cv_hair, cv_wear
import av_head as H
from mechkit import lathe, box, cyl, tube, ring, rivet, bolts_on

KIND = 'officer'
Wrap, weld, hard, plate = G.Wrap, G.weld, TG.hard, TG.plate
FACE = dict(officer='m1', captain='m2', colonel='m4', engineer='m5', steward='m3', medic='f4', officer_b='m2', officer_c='f3', engineer_b='m3', engineer_c='f1', steward_b='f2')
NAMES = dict(eyew='white', iris='iris', lash='ink', brow='brow', mouth='mouth')
CHEST = {'spine_03': .65, 'spine_02': .35}


# ------------------------------------------------------------------ head
def head(face, beard=None):
    P = cv_head.build(face)
    for p in P:
        p.done()
        p.group, p.atlas = 'Head', 'A'
        m = NAMES.get(p.name.split('_')[0])
        if m:
            p.mat = m
            p.M = np.full(len(p.F), m)
        if p.name in ('face', 'neck') or p.name.startswith('ear'):
            p.mat = 'skin'
            p.M = np.full(len(p.F), 'skin')
    if beard:
        Q = cv_head.beard(face, 'full' if beard == 'mous' else beard)
        P += [q for q in Q if beard != 'mous' or q.name.startswith('mous')]
    return P


def hair(style, bare=False):
    """bare: only what shows under a hat"""
    P = cv_hair.build(style)
    return [p for p in P if not bare or p.name not in ('crown', 'band', 'peak')]


def headgear(name, mat, make):
    """one more piece, drawn on the board and brought to the size of the head like the hair"""
    p = Part(name, 'Hair', mat, 'A', 1.2)
    make(p)
    skin(p, None, 'head')
    cv_hair.out([p])
    p.group = 'Gear'
    return p


def cap(high=1., tall=0.):
    """a stiff peaked cap: the crown spreads over the band and stands up in front, with the Empire's sun on it"""
    h = tall
    L = Loft([(0, .002, 1.626), (0, .002, 1.642), (0, .002, 1.660), (0, .002, 1.676 + h), (0, .000, 1.694 + h), (0, .000, 1.704 + h), (0, .002, 1.711 + h), (0, .004, 1.715 + h), (0, .004, 1.7165 + h)],
             [(.0945, .0945, .1140, .1130), (.0950, .0950, .1145, .1135), (.0965, .0965, .1160, .1145), (.1090, .1090, .1310, .1260), (.1215, .1215, .1440, .1370), (.1210, .1210, .1435, .1360), (.1000, .1000, .1200, .1140), (.0500, .0500, .0600, .0580), (.0120, .0120, .0140, .0140)],
             2.1, x=(1, 0, 0), y=(0, -1, 0))

    def up(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        k = sm(1.655, 1.690, z)
        return np.stack([0 * x, -.006 * k * sm(0, -.12, y), k * high * (.030 * sm(.02, -.13, y) - .010 * sm(.02, .13, y))], -1)
    S_ = B.Add(L, up)

    class Peak(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = (v - .5) * radians(132)
            r = 1 + u * .40 * np.cos(a * 1.2)
            return np.stack([np.sin(a) * .0985 * (1 + u * .06), -np.cos(a) * .1165 * r, 1.6360 - .034 * u * np.cos(a) - .010 * np.sin(a) ** 2 * (1 - u)], -1)
        N = Disp.N
    us = [0, .06, .13, .20, .27, .34, .42, .50, .57, .63, .70, .78, .87, .95, 1.]
    P = [headgear('cap', 'cap', lambda p: surface(p, S_, 0, 36, us=us, cap1=.003)),
         headgear('cap_band', 'capband', lambda p: ring_band(p, S_, .015, .215, 2, 36, .0024)),
         headgear('cap_rim', 'cord', lambda p: ring_band(p, S_, .525, .560, 1, 40, .0026)),
         headgear('cap_cord', 'gold', lambda p: ring_band(p, S_, .030, .075, 1, 24, .0050, v0=.03, v1=.47)),
         headgear('cap_peak', 'lacquer', lambda p: panel(p, B.fix_out(Peak(), (0, -.10, 1.5)), 5, 18, t=.0036, hem=.0010))]
    g = Geo()
    F = S_.frame(.30, .25, .0015)
    F = frame(F[:3, 3], unit(F[:3, 2]), (1, 0, 0))
    g.add(lathe([(.0125, -.002), (.0140, 0), (.0140, .0024), (.0110, .0040), (.0070, .0040, 'plate2'), (.0060, .0060, 'gold'), (0, .0068)], 16, F, 'gold'))
    for k in range(8):
        a = TAU * (k + .5) / 8
        g.add(box(.0034, .0110, .0026, .0006, F @ R('Z', math.degrees(a)) @ T(0, .0190, .0012), 'gold'))
    for s in (1, -1):
        F = S_.frame(.055, .25 + s * .225, .004)
        g.add(lathe([(.0050, -.001), (.0060, 0), (.0060, .0024), (.0036, .0040), (0, .0043)], 10, F, 'gold'))
    P.append(headgear('cap_set', 'gold', lambda p: p.geo(g)))
    return P


# ------------------------------------------------------------------ what is worn over the coat
def at(D, u, v, h=0.):
    """a frame on the body: x to the wearer's right seen from outside, y up, z out"""
    F = D.frame(u, v, h)
    n = F[:3, 2]
    return frame(F[:3, 3], n, np.cross(v3(0, 0, 1), n))


def buttons(cols, rows, mat='gold', r=.0085):
    g = Geo()
    D = SURF['coat']
    for v in cols:
        for u in rows:
            g.add(lathe([(r, -.001), (r * 1.1, .0004), (r * 1.1, .0022), (r * .75, .0040), (r * .4, .0040), (r * .3, .0048), (0, .0050)], 12, at(D, u, v, .0012), mat))
    p = hard('buttons', g, CHEST, mat, 1.)
    B.skin_z(p, [(.990, 'pelvis'), (1.040, 'spine_01'), (1.135, 'spine_02'), (1.245, 'spine_03'), (1.45, 'spine_03')])
    return p


def belt(boxes=True, pistol=True, mat='belt'):
    D = Disp(TB.TORSO, lambda u, v: np.full(np.shape(u), .0090))
    a = Part('belt', 'Gear', mat, 'A', 1.2)
    ring_band(a, D, .004, .106, 3, 44, .0046, mat)
    W_ = {'pelvis': .6, 'spine_01': .4}
    P = [weld(a, W_)]
    g = Geo()
    F = at(D, .056, .25, .0055)
    g.add(box(.066, .054, .008, .003, F, 'gold'))
    g.add(box(.052, .040, .004, .002, F @ T(0, 0, .0050), 'plate2'))
    g.add(lathe([(.0125, 0), (.0125, .0026), (.0090, .0042), (0, .0046)], 16, F @ T(0, 0, .0066), 'gold'))
    if boxes:
        for v in (.115, .385):
            M = at(D, .056, v, .0050)
            g.add(box(.066, .074, .030, .006, M @ T(0, -.018, .016), 'leather'))
            g.add(box(.070, .034, .034, .006, M @ T(0, .008, .017), 'strap'))
            g.add(lathe([(.0050, -.001), (.0050, .0016), (.0030, .0028), (0, .0030)], 8, M @ T(0, -.010, .034), 'gold'))
    P.append(hard('belt_set', g, W_, 'gold'))
    if pistol:                                                              # a flap holster on the right hip
        g = Geo()
        M = at(D, .040, .535, .0060) @ R('Z', 8)
        g.add(box(.074, .150, .036, .012, M @ T(0, -.076, .020), 'leather'))
        g.add(box(.080, .074, .044, .012, M @ T(0, -.026, .021), 'strap'))
        g.add(box(.016, .050, .006, .002, M @ T(0, -.066, .045), 'leather'))
        g.add(lathe([(.0055, -.001), (.0055, .0018), (.0032, .0030), (0, .0032)], 8, M @ T(0, -.082, .048), 'gold'))
        P.append(hard('holster', g, {'pelvis': 1.}, 'leather'))
    return P


def cross(off=.0165, w=.034, mat='belt'):
    """a strap from the left shoulder to the right hip"""
    P = []
    for nm, pts in (('front', [(.95, .105), (.74, .165), (.52, .245), (.30, .335), (.085, .440)]), ('back', [(.085, .440), (.30, .560), (.52, .700), (.74, .830), (.95, .930)])):
        S_ = B.fix_out(RG_.Path(TB.TORSO, pts, w, off), (0, .012, 1.2))
        p = Part('cross_' + nm, 'Gear', mat, 'A', 1.2)
        panel(p, S_, 26, 4, t=.0036, hem=.0010)
        P.append(weld(p, CHEST))
    return P


def boards(fringe=False):
    """the boards of rank on the shoulders; the staff's have fringes"""
    P = []
    a, b = v3(.088, .016, 1.4330), v3(.192, .020, 1.4000)
    L = Loft([a, a * .5 + b * .5 + v3(0, 0, .0045), b], [(.0290, .0052), (.0320, .0054), (.0380, .0056)], 3.2, x=(0, 1, 0))
    p = Part('board', 'Gear', 'board', 'A', 1.3)
    surface(p, L, 6, 16, cap0=.002, cap1=.002)
    W_ = {'clavicle_l': .62, 'upperarm_l': .20, 'spine_03': .18}
    P.append(weld(p, W_))
    out = unit(b - a)
    g = Geo()
    F = frame(a + v3(.016, 0, .008), unit(v3(.25, 0, 1)), (0, 1, 0))
    g.add(lathe([(.0070, -.002), (.0080, 0), (.0080, .0024), (.0050, .0040), (0, .0044)], 12, F, 'gold'))
    if fringe:
        c = b + out * .004 + v3(0, 0, .002)
        g.add(tube([c + v3(-.004, math.sin(t) * .046, -.004 + .010 * math.cos(t * .5)) + out * (.030 * math.cos(t)) for t in np.linspace(-1.75, 1.75, 9)], .0062, 8, 'gold'))
        for t in np.linspace(-1.7, 1.7, 17):
            q = c + v3(-.004, math.sin(t) * .047, -.004) + out * (.032 * math.cos(t))
            g.add(tube([q, q + v3(.004, 0, -.024) + out * .004, q + v3(.003, 0, -.050)], .0036, 5, 'cord'))
    P.append(hard('board_set', g, {'clavicle_l': .50, 'upperarm_l': .36, 'spine_03': .14}, 'gold'))
    return P + [mirror(q, q.name + '_r') for q in P]


def medals(n=2):
    g = Geo()
    D = SURF['coat']
    for k in range(n):
        M = at(D, .660, .135 + .042 * k, .0050)
        g.add(box(.024, .030, .0030, .0010, M @ T(0, .006, 0), 'ribbon' if k % 2 == 0 else 'ribbon2'))
        g.add(lathe([(.0110, -.001), (.0130, 0), (.0130, .0022), (.0090, .0034), (0, .0040)], 8, M @ T(0, -.020, .001), 'gold'))
    return hard('medals', g, CHEST, 'gold')


class Cloak(Surf):
    """hangs from the shoulders behind the arms, in deep folds"""
    sgn = 1
    L = Loft([(0, .022, 1.442), (0, .022, 1.418), (0, .022, 1.370), (0, .022, 1.280), (0, .020, 1.120), (0, .020, .920), (0, .020, .720), (0, .020, .520)],
             [(.092, .092, .090, .096), (.158, .158, .120, .124), (.196, .196, .145, .150), (.208, .208, .160, .176), (.216, .216, .170, .196), (.232, .232, .180, .222), (.250, .250, .190, .250), (.266, .266, .200, .276)], 2.35, x=(1, 0, 0), y=(0, -1, 0))

    def __init__(self, v0, v1, k=1., seed=0., n=7):
        self.v0, self.v1, self.k, self.seed, self.n = v0, v1, k, seed, n

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        w = self.v0 + (self.v1 - self.v0) * v
        p = self.L.P(np.clip(u * self.k, 0, 1), w)
        c = np.stack([0 * u, 0 * u + .02, p[..., 2]], -1)
        ph = v * TAU * self.n + self.seed + 1.2 * np.sin(u * 2.4 + self.seed)
        k = (.050 * np.sin(ph) + .018 * np.sin(2.3 * ph + 1)) * sm(.06, .80, u) + .012
        return c + (p - c) * (1 + k)[..., None]

    N = Disp.N


def cloak(v0, v1, k=1., seed=0., n=7, mat='cape'):
    p = Part('cloak', 'Cloth', mat, 'B', .85)
    S_ = B.fix_out(Cloak(v0, v1, k, seed, n), (0, .02, 1.))
    panel(p, S_, 0, 10 * n, t=.006, us=[0, .04, .09, .15, .22, .30, .39, .48, .57, .66, .75, .84, .92, 1.], hem=.0016)
    p.done()
    x, z = p.V[:, 0], p.V[:, 2]
    top, mid = sm(1.16, 1.34, z), sm(.98, 1.12, z)
    left = sm(-.05, .05, x)
    low = 1 - np.maximum(mid, top)
    W_ = {'spine_03': top, 'spine_02': (1 - top) * mid * .6, 'pelvis': (1 - top) * mid * .4}
    s = [.52, .62, .74, .86, .98]
    for b, w in (('_03', [1, .8, .1, 0, 0]), ('_02', [0, .2, .8, .3, 0]), ('_01', [0, 0, .1, .7, .6]), ('p', [0, 0, 0, 0, .4])):
        q = np.interp(z, s, w) * (1 - top) * (1 - mid)
        if b == 'p':
            W_['pelvis'] = W_['pelvis'] + q
        else:
            W_['tail_l' + b], W_['tail_r' + b] = q * left, q * (1 - left)
    p.W = {b: w for b, w in W_.items() if np.max(w) > 0}
    return p


def clasp(pts):
    """the chain that holds a cloak"""
    g = Geo()
    g.add(tube(pts, .0042, 7, 'gold'))
    for q in (pts[0], pts[-1]):
        d = unit(v3(q[0], q[1], .3))
        g.add(lathe([(.0150, -.004), (.0175, 0), (.0175, .0040), (.0120, .0070), (.0070, .0070, 'plate2'), (0, .0090)], 14, frame(q, d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)), 'gold'))
    return hard('clasp', g, {'spine_03': 1.}, 'gold')


def sabre():
    g = Geo()
    q = [v3(.196, -.050, 1.010), v3(.206, .020, .880), v3(.214, .085, .730), v3(.220, .140, .580), v3(.222, .172, .470)]
    g.add(tube(q, .0125, 10, 'lacquer'))
    d = unit(q[0] - q[1])
    F = frame(q[0], d, (1, 0, 0))
    g.add(lathe([(.0140, -.03), (.0165, -.026), (.0165, .002), (.0140, .004), (0, .005)], 12, F, 'gold'))
    g.add(lathe([(.0095, .004), (.0110, .020), (.0100, .070), (.0120, .100), (.0140, .108), (.0100, .118), (0, .120)], 10, F, 'strap'))
    g.add(tube([xf(F, v3(0, .010, .006)), xf(F, v3(0, .046, .020)), xf(F, v3(0, .050, .070)), xf(F, v3(0, .012, .108))], .0042, 7, 'gold'))
    e = unit(q[-1] - q[-2])
    g.add(lathe([(.0140, -.05), (.0155, -.045), (.0150, .004), (.0080, .012), (0, .014)], 10, frame(q[-1], e, (1, 0, 0)), 'gold'))
    for k in (0, 1):                                                        # the slings
        g.add(tube([v3(.160, -.050 + .09 * k, 1.040), v3(.196, -.04 + .09 * k, .990 - .07 * k), q[0] * (1 - .35 * k) + q[1] * .35 * k + v3(0, .03 * k, -.03 * k)], .0050, 6, 'strap'))
    return hard('sabre', g, {'pelvis': .72, 'thigh_l': .28}, 'lacquer')


def crest():
    """a brush of horsehair along the comb of the helmet"""
    p = Part('crest', 'Gear', 'plume', 'A', 1.2)
    a = np.linspace(-1.05, 1.75, 15)
    y, z = .006 + np.sin(a) * .128, 1.655 + np.cos(a) * .118
    n = np.stack([0 * a, np.sin(a), np.cos(a)], 1)
    pts = np.stack([0 * a, y, z], 1)
    h = np.interp(a, [-1.05, -.7, 0, .8, 1.75], [.012, .034, .046, .044, .016])
    r = np.stack([np.stack([s * w + 0 * a, y + n[:, 1] * h * k, z + n[:, 2] * h * k], 1) for s, w, k in
                  ((1, .0110, -.10), (1, .0130, .35), (1, .0120, .80), (1, .0050, 1.05), (-1, .0050, 1.05), (-1, .0120, .80), (-1, .0130, .35), (-1, .0110, -.10))], 1)
    p.grid(r, np.linspace(0, 1, len(a)), np.linspace(0, 1, 9), True)
    return weld(p, {'head': 1.})


def tabard():
    """a cloth with the Empire's sun that hangs from the belt before and behind"""
    P = []
    for nm, y0, y1, sg in (('front', -.146, -.186, -1), ('back', .170, .232, 1)):
        q = [(0, y0, 1.050), (0, y0 * 1.03, .960), (0, (y0 + y1) / 2, .840), (0, y1, .700), (0, y1 * 1.02, .560)]
        S_ = B.Strip(q, [.070, .078, .086, .092, .096], (1, 0, 0), 1.3 + sg, .006, 2.2)
        p = Part('tabard_' + nm, 'Cloth', 'tabard', 'B', 1.1)
        panel(p, B.fix_out(S_, (0, 0, .85)), 18, 12, t=.005, hem=.0014)
        x, z = p.done().V[:, 0], p.V[:, 2]
        a, s = sm(.80, 1.00, z), sm(-.09, .09, x)
        if sg < 0:
            p.W = dict(pelvis=a + (1 - a) * .30, thigh_l=(1 - a) * .70 * s, thigh_r=(1 - a) * .70 * (1 - s))
        else:
            p.W = dict(pelvis=a, tail_l_02=(1 - a) * s, tail_r_02=(1 - a) * (1 - s))
        P.append(p)
    return P


def broad(P, k=1.20, out=.005, up=.005):
    """the trooper's shoulder plates, larger and standing further off"""
    from av_rig import J
    for p in P:
        p.done()
        s = 1. if p.V[:, 0].mean() > 0 else -1.
        o = np.array(J['upperarm'], float) * [s, 1, 1]
        p.V = o + (p.V - o) * k + [s * out, 0, up]
    return P


def gorget():
    """a collar of plate, open before the mask"""
    L = Loft([(0, .012, 1.392), (0, .012, 1.425), (0, .012, 1.462), (0, .014, 1.500)], [(.158, .158, .118, .128), (.146, .146, .120, .132), (.143, .143, .124, .142), (.150, .150, .130, .152)], 2.2, x=(1, 0, 0), y=(0, -1, 0))
    P = []
    for nm, u0, u1, mat, t in (('gorget', .04, .96, 'plate', .0052), ('gorget_rim', .90, 1., 'plate2', .0085)):
        p = Part(nm, 'Gear', mat, 'A', 1.3)
        ring_band(p, L, u0, u1, 5 if t < .006 else 2, 34, t, mat, v0=.385, v1=1.115)
        P.append(weld(p, {'spine_03': 1.}))
    g = bolts_on(L, [(.35, .42), (.35, .08), (.35, .60), (.35, .90), (.35, .75)], .0044, .0042, 'bronze', rivet)
    P.append(hard('gorget_set', g, {'spine_03': 1.}, 'bronze'))
    return P


def bandolier():
    """a belt of cartridges across the breastplate"""
    S_ = B.fix_out(RG_.Path(TB.TORSO, [(.90, .120), (.72, .170), (.52, .245), (.32, .325), (.12, .420)], .062, .0300), (0, .012, 1.2))
    p = Part('bandolier', 'Gear', 'strap', 'A', 1.2)
    panel(p, S_, 26, 4, t=.0040, hem=.0010)
    g = Geo()
    for u in np.linspace(.05, .95, 15):
        F = S_.frame(u, .5, .0085)
        e = unit(S_.frame(u, .85, .0085)[:3, 3] - S_.frame(u, .15, .0085)[:3, 3])
        if e[2] < 0:
            e = -e
        g.add(lathe([(0, -.036), (.0080, -.036), (.0080, -.032), (.0072, -.030), (.0072, .014), (.0052, .022), (.0052, .025, 'steel'), (.0030, .038), (0, .041)], 9, frame(F[:3, 3], e, F[:3, 2]), 'bronze'))
    return [weld(p, CHEST), hard('cartridges', g, CHEST, 'bronze')]


def magazine():
    """the drum of cartridges on his back, and the chute that brings them round to the right hip"""
    W_ = {'spine_03': .6, 'spine_02': .4}
    M = frame(v3(0, .182, 1.225), (0, 1, 0), (-1, 0, 0))
    X = T(0, 0, .128) @ R('Y', 90)
    g = box(.230, .300, .024, .007, M, 'frame')
    r = .122
    g.add(lathe([(0, -.150), (.030, -.150, 'bronze'), (.036, -.142, 'plate2'), (.100, -.138), (r, -.124), (r, .124), (.100, .138), (.036, .142), (.030, .150, 'bronze'), (0, .150)], 30, M @ X, 'plate2'))
    for z in (-.100, 0, .100):
        g.add(ring(r - .001, r + .005, z - .010, z + .010, .002, 30, M @ X, 'plate'))
    for s in (1, -1):
        for k in range(6):
            a = TAU * k / 6
            g.add(cyl(.0060, .136, .1445, .001, 8, M @ X @ (R('X', 180) if s < 0 else T(0, 0, 0)) @ T(.074 * math.cos(a), .074 * math.sin(a), 0), 'bronze'))
    g.add(box(.060, .040, .070, .008, M @ T(.085, .110, .070), 'steel'))
    for x in (-.075, .075):
        g.add(box(.026, .018, .150, .004, M @ T(x, .124, .070), 'strap'))
    P = [hard('magazine', g, W_, 'frame', 1.1)]
    h = Part('chute', 'Gear', 'hose', 'A', 1.1)
    h.geo(tube([(-.120, .300, 1.190), (-.178, .270, 1.150), (-.204, .190, 1.100), (-.206, .090, 1.060), (-.196, .010, 1.036), (-.176, -.060, 1.030)], .0210, 10, 'hose', rib=.0150, ribh=.18))
    k = sm(1.08, 1.17, h.done().V[:, 2])
    h.W = {'spine_02': k, 'pelvis': 1 - k}
    f = Geo()
    f.add(box(.050, .066, .040, .006, frame(v3(-.170, -.074, 1.028), unit(v3(-.7, -.7, 0)), (0, 0, 1)), 'steel'))
    return P + [h, hard('chute_end', f, {'pelvis': 1.}, 'steel')]


def gloves(bare=False):
    return cv_wear.hands() + cv_wear.wrists() if bare else B.glove(1) + B.glove(-1)


def trousers(k):
    with tables(LEG_R=wider(B.LEG_R, k)):
        return [B.leg(1), B.leg(-1), B.hips()]


def arms(k, mat, bare=False):
    with tables(SL_R=wider(B.SL_R, k)):
        B.SURF['top'] = SURF['coat']
        q = remat(cv_wear.sew(B.sleeve(1)), mat)
        return [q, mirror(q, 'sleeve_r')]


RIDING, WIDE = [1., 1., 1.02, 1.05, 1.08, 1.08, 1.06, 1.], [1., 1.04, 1.10, 1.14, 1.16, 1.12, 1.06, 1.]
FULL, PLAIN = [1., 1.05, 1.12, 1.14, 1.14, 1.14, 1.12, 1.10, 1.], [1., 1.04, 1.10, 1.12, 1.12, 1.16, 1.22, 1.30, 1.40]


def build():
    B.SURF.clear()
    SURF.clear() if SURF is not B.SURF else None
    K = KIND.split('_')[0]
    if K == 'gunner':
        P = TB.build()
        P += TG.helmet() + [q for q in TG.mask() if q.name != 'hose'] + TG.cuirass() + broad(TG.pauldron()) + TG.vambrace() + TG.legs() + TG.belt() + gorget() + bandolier() + magazine()
    elif K == 'guard':
        P = TB.build()
        Q = TG.build()
        P += [q for q in Q if not q.name.startswith(('hose',))] + [crest()] + tabard()
    else:
        coat_ = K in ('officer', 'captain', 'colonel', 'medic')
        P = trousers(RIDING if coat_ else WIDE)
        if coat_:
            P += [TB.coat()] + arms(FULL, 'coat') + TB.skirts() + [TB.collar()]
        else:
            P += [remat(RB.tunic(quilt=False), 'main')] + arms(PLAIN, 'main') + [remat(TB.collar(), 'main')]
        P += gloves(K in ('engineer', 'steward', 'medic')) + B.boot(1) + B.boot(-1)
        P += head(FACE[KIND], dict(officer='mous', colonel='full', engineer_b='full').get(KIND))
        if K == 'officer':
            P += [q for q in hair('bun') if not q.name.startswith('lock')] if KIND == 'officer_c' else hair('cap', True)
            P += cap() + belt() + cross() + boards() + [buttons((.198, .304), (.20, .32, .44, .56, .68, .79), r=.0078)]
        elif K == 'captain':
            P += hair('cap', True) + cap(1.1) + TG.cuirass() + belt() + boards() + [cloak(.60, 1.015, .80, 1.1, 5), medals(1)][:1]
            P += [clasp([v3(.150, -.052, 1.402), v3(.095, -.105, 1.372), v3(.020, -.128, 1.352), v3(-.060, -.122, 1.366), v3(-.120, -.078, 1.402)])]
        elif K == 'colonel':
            P += hair('cap', True) + cap(1.25, .006) + RB.sash() + belt(False, False, 'belt') + boards(True) + [cloak(.545, .955, 1., .4, 7), buttons((.196, .304), (.24, .34, .44, .54, .64, .74, .83), r=.0080), medals(3), sabre()]
            P += [clasp([v3(.128, -.062, 1.412), v3(.080, -.108, 1.380), v3(0, -.126, 1.362), v3(-.080, -.108, 1.380), v3(-.128, -.062, 1.412)])]
        elif K == 'engineer':
            P += hair(dict(engineer_b='crop', engineer_c='bun').get(KIND, 'hauler')) + cv_wear.gear('tools')
            if KIND == 'engineer_c':
                P += [q for q in hair('hauler') if q.name.startswith(('goggles', 'strap', 'band', 'lens', 'rim'))]
        elif K == 'steward':
            P += hair('bob' if KIND == 'steward_b' else 'swept') + [RB.waistcoat()] + cv_wear.gear('apron')
        elif K == 'medic':
            P += hair('bun') + cv_wear.spectacles() + cv_wear.gear('satchel')
    names = {}
    for p in P:
        p.done()
        if p.group == 'Hair':
            p.group = 'Gear'
        k = names[p.name] = names.get(p.name, 0) + 1
        if k > 1:
            p.name += '_n%d' % k
        p.P0 = p.V.copy()
    return P
