"""What raiders and gangs carry over their clothes (rd_body): plates cut from dead machines, goggles and muzzles, a cartridge belt across the
chest, pouches, a bedroll; for the gangs belts and chains, dark glasses, and the lacquered mask of those who have risen"""
from ck import *
import av_body as B
import av_gear as G
import tp_body as TB
import tp_gear as TG
import rd_body as RB
from av_rig import J
from mechkit import lathe, box, cyl, tube, ring, rivet, bolts_on

Wrap, weld, hard, plate = G.Wrap, G.weld, TG.hard, TG.plate


def only(P, names, side=None):
    """some of the trooper's plates: by the start of their names, of one side of the body or both"""
    return [p for p in P if any(p.name.startswith(n) for n in names) and (side is None or p.name.endswith('_r') == (side == 'r'))]


def goggles(strap=True, r=.0300, mat='steel'):
    """round glasses in turned rims on a leather bridge"""
    P = []
    W = Wrap(TB.HOOD, (.500, .640), (.090, .410), .0060, .0040, ea=lambda a: .24 * np.exp(-(a / .16) ** 2), cor=.10)
    p = plate('goggle_pad', W, 6, 18, .0050, 'strap', hem=.0016)
    P.append(weld(p, {'head': 1.}))
    g = Geo()
    for s in (1, -1):
        F = W.frame(.52, .5 + s * .215, .0015)
        F = frame(F[:3, 3], unit(F[:3, 2] + v3(0, -.60, 0)), (1, 0, 0))
        g.add(lathe([(r, -.0120), (r + .0022, -.0050), (r + .0022, .0080, mat), (r + .0004, .0125), (r - .0030, .0130), (r - .0046, .0085, 'lens'), (r * .5, .0115), (0, .0125)], 26, F, 'dark'))
        for k in range(12):
            a = TAU * k / 12
            g.add(box(.0024, .0034, .0070, .0006, F @ R('Z', np.degrees(a)) @ T(r + .0026, 0, .0015), mat))
        g.add(cyl(.0060, 0, .0100, .0010, 10, F @ T(s * (r + .0030), 0, -.004) @ R('Y', 90 * s), 'bronze'))
    P.append(hard('goggles', g, {'head': 1.}, 'steel'))
    if strap:
        b = Part('goggle_strap', 'Gear', 'strap', 'A', 1.2)
        ring_band(b, Disp(TB.HOOD, lambda u, v: np.full(np.shape(u), .0060)), .545, .605, 1, 40, .0030, 'strap')
        P.append(weld(b, {'head': 1.}))
    return P


def muzzle():
    """a leather cup over nose and mouth with a drum on either cheek"""
    P = []
    W = Wrap(TB.HOOD, (.325, .535), (.135, .365), .0130, .0200, ea=lambda a: .20 * np.abs(a) ** 2, eb=lambda a: .34 * np.abs(a) ** 1.8, cor=.05)
    p = plate('muzzle', W, 8, 14, .0050, 'leather', hem=.0018)
    P.append(weld(p, {'head': 1.}))
    g = Geo()
    for s in (1, -1):
        o = W.frame(.42, .5 + s * .30, .001)
        F = frame(o[:3, 3], unit(o[:3, 2] + v3(s * .25, -.10, -.30)), (0, 0, 1))
        g.add(lathe([(.0170, -.006), (.0210, 0), (.0210, .006), (.0262, .008), (.0272, .010), (.0272, .024), (.0250, .027), (.0200, .027, 'dark'), (.0190, .0245), (0, .0245)], 20, F, 'scrap' if s > 0 else 'bronze'))
        for k in range(6):
            a = TAU * k / 6
            g.add(cyl(.0034, .0240, .0262, .0006, 8, F @ T(.0110 * cos(a), .0110 * sin(a), 0), 'steel'))
    F = W.frame(.55, .5, .001)
    g.add(lathe([(.0110, -.003), (.0125, 0), (.0125, .0045), (.0095, .0070), (.0050, .0070, 'steel'), (0, .0085)], 14, F, 'bronze'))
    P.append(hard('muzzle_set', g, {'head': 1.}, 'bronze'))
    b = Part('muzzle_strap', 'Gear', 'strap', 'A', 1.2)
    ring_band(b, Disp(TB.HOOD, lambda u, v: np.full(np.shape(u), .0065)), .420, .455, 1, 34, .0026, 'strap')
    P.append(weld(b, {'head': 1.}))
    return P


class Path(Surf):
    """a band laid across another surface along a line in its (u, v)"""
    sgn = 1

    def __init__(self, base, pts, w, off, Lu=.46, Lv=.95):
        self.b, self.c, self.w, self.off, self.L = base, Crv(np.asarray(pts, float)), w, off, (Lu, Lv)

    def at(self, a, x):
        t = np.clip(a, 0, 1)
        q = np.asarray(self.c(t * (1 if self.c.t[-1] <= 1.001 else self.c.t[-1])))
        e = 1e-3
        q1 = np.asarray(self.c(np.clip(t + e, 0, 1) * (1 if self.c.t[-1] <= 1.001 else self.c.t[-1])))
        q0 = np.asarray(self.c(np.clip(t - e, 0, 1) * (1 if self.c.t[-1] <= 1.001 else self.c.t[-1])))
        d = (q1 - q0)[..., :2] * self.L
        d = d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
        return q[..., 0] - d[..., 1] * x / self.L[0], q[..., 1] + d[..., 0] * x / self.L[1]

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        U, V = self.at(u, (v - .5) * self.w)
        n = Disp.N(self.b, np.clip(U, 0, 1).ravel(), V.ravel()).reshape(*u.shape, 3)
        return self.b.P(np.clip(U, 0, 1), V) + n * self.off

    N = Disp.N


def bandolier(off=.0150):
    """from the left shoulder to the right hip and round the back, a cartridge in every loop"""
    P = []
    out = []
    for nm, pts, n in (('front', [(.93, .100), (.74, .165), (.52, .245), (.30, .335), (.10, .440)], 15), ('back', [(.10, .440), (.30, .560), (.52, .700), (.74, .830), (.95, .930)], 0)):
        S_ = B.fix_out(Path(TB.TORSO, pts, .046, off), (0, .012, 1.2))
        p = Part('bandolier_' + nm, 'Gear', 'strap', 'A', 1.2)
        panel(p, S_, 30, 4, t=.0045, hem=.0010)
        P.append(weld(p, {'spine_03': .6, 'spine_02': .4}))
        out.append((S_, n))
    g = Geo()
    S_, n = out[0]
    for k in range(n):
        a = .10 + .84 * k / (n - 1)
        F = S_.frame(a, .5, .0068)
        o, e = S_.P(np.array([a]), np.array([.0]))[0], S_.P(np.array([a]), np.array([1.]))[0]
        M = frame(F[:3, 3], unit(e - o), F[:3, 2])                                      # each lies across the belt
        g.add(lathe([(0, -.0290), (.0052, -.0290), (.0056, -.0275), (.0050, -.0262), (.0054, -.0255), (.0052, .0110), (.0040, .0160, 'steel'), (.0034, .0230), (0, .0310)], 10, M, 'bronze'))
        g.add(ring(.0058, .0072, -.0110, .0020, .0008, 10, M, 'strap'))
    P.append(hard('bandolier_set', g, {'spine_03': .6, 'spine_02': .4}, 'bronze'))
    return P


def lamp(F, k=1.):
    """a small round lamp, unlit"""
    return lathe([(.012 * k, -.004), (.016 * k, 0), (.016 * k, .010), (.0145 * k, .012), (.0125 * k, .011, 'dark'), (0, .013)], 14, F, 'bronze')


def scrap_shoulder(mir=False):
    """one great plate cut from a machine's flank, its old paint and number still on it, hung on the left shoulder"""
    P = only(TG.pauldron(), ('pauldron_1', 'pauldron_2', 'pauldron_r'), None if mir else 'l')
    if not mir:                                                                       # names of the rivets end in r1, r2: keep what lies on the left
        P = [p for p in P if p.done().V[:, 0].mean() > 0]
    for p in P:
        TB.remat(p, 'scrap', 'plate')
        TB.remat(p, 'scrap2', 'plate2')
        c = p.V.mean(0)
        if p.name.startswith('pauldron_1') or p.name.startswith('pauldron_r1'):       # larger than it was meant to be, and a little askew
            o = J['upperarm'] * [np.sign(c[0]), 1, 1]
            p.V = o + (p.V - o) * 1.05 + v3(-.006 * np.sign(c[0]), 0, -.010)
    return P


def spine_plates():
    """a cuirass of odd plates for the chief: breast and back as the trooper's, bolted over with patches"""
    P = TG.cuirass()
    for p in P:
        TB.remat(p, 'scrap', 'plate')
    W = TG.SURF['breast']
    for k, (a, b) in enumerate((((.52, .90), (.08, .46)), ((.12, .46), (.55, .93)))):
        S_ = Wrap(W, a, b, .0050, .0015, cor=.02)
        p = plate('patch_%d' % k, S_, 6, 6, .0034, 'scrap2' if k else 'scrap3', hem=.0010)
        P.append(weld(p, {'spine_03': .65, 'spine_02': .35}))
        q = Part('patch_r%d' % k, 'Gear', 'steel', 'A', 1.)
        q.geo(bolts_on(S_, [(x, y) for x in (.10, .5, .90) for y in (.10, .90)], .0034, .0034, 'steel', rivet))
        P.append(weld(q, {'spine_03': .65, 'spine_02': .35}))
    return P


def pot():
    """the chief's helmet: the hood of a machine's lamp, slit for the eyes, two grips for horns"""
    P = []
    Z = [1.470, 1.500, 1.560, 1.620, 1.680, 1.712, 1.730]
    k = [(.104, .104, .122, .118), (.110, .110, .128, .122), (.111, .111, .129, .124), (.110, .110, .128, .124), (.106, .106, .123, .120), (.088, .088, .102, .100), (.050, .050, .058, .056)]
    L = Loft([(0, .002, z) for z in Z], k, 2.25, x=(1, 0, 0), y=(0, -1, 0))

    def h(u, v):
        d = np.abs((v - .25 + .5) % 1 - .5) * .72
        slit = sm(.100, .090, d) * np.exp(-(((u - .425) * .27) / .0085) ** 6)
        rib = sum(np.exp(-(((u - c) * .27) / .0030) ** 4) for c in (.05, .60))
        keel = np.exp(-(d / .0075) ** 4) * sm(.52, .60, u) * sm(1., .9, u)
        return -.0100 * slit + .0034 * rib + .0060 * keel
    S_ = Disp(L, h)
    p = Part('pot', 'Gear', 'scrap', 'A', 1.3)
    us = [0, .03, .07, .12, .20, .28, .345, .375, .39, .40, .425, .45, .46, .475, .51, .56, .585, .60, .615, .65, .74, .83, .91, .96, 1.]
    surface(p, S_, 0, 56, us=us, cap1=.006)
    ui, vs = refine([0, .05, .12, .2, .3, .4, .5, .6]), np.linspace(0, 1, n_(40, 4) + 1)
    g0 = L.P(*np.meshgrid(ui, vs[:-1], indexing='ij'))
    c = np.stack([np.zeros(g0.shape[:2]), np.full(g0.shape[:2], .002), g0[..., 2]], -1)
    g0 = g0 - unit(g0 - c) * .006
    n = np.cross(g0[4] - g0[2], np.roll(g0[3], -1, 0) - np.roll(g0[3], 1, 0))
    p.grid(g0, ui, vs, True, 'liner', flip=float(np.sum((g0[3] - g0[3].mean(0)) * n)) > 0)
    P.append(weld(p, {'head': 1.}))
    # a strip of glass behind the slit, glowing
    q = Part('pot_eye', 'Gear', 'lens', 'A', 1.2)
    panel(q, Wrap(L, (.400, .450), (.125, .375), -.0070), 2, 20, t=.002)
    P.append(weld(q, {'head': 1.}))
    g = Geo()
    for s in (1, -1):
        F = L.frame(.70, .0 if s > 0 else .5, .001)
        g.add(lathe([(.0230, -.004), (.0260, 0), (.0260, .005), (.0210, .010), (.0170, .016, 'steel'), (0, .017)], 16, F, 'bronze'))
        o = F[:3, 3] + F[:3, 2] * .012
        pts = [o, o + v3(s * .034, -.004, .010), o + v3(s * .066, -.016, .040), o + v3(s * .080, -.036, .086), o + v3(s * .078, -.058, .128)]
        g.add(tube(pts, [.0120, .0120, .0110, .0088, .0060], 12, 'steel', n=16))
        g.add(tube([pts[1] * .5 + pts[2] * .5, pts[2], pts[2] * .4 + pts[3] * .6], [.0138, .0140, .0120], 12, 'strap', rib=.006, ribh=.10))
        g.add(lathe([(0, -.006), (.0070, -.004), (.0085, 0), (.0070, .004), (0, .006)], 10, frame(pts[-1], unit(pts[-1] - pts[-2]), (1, 0, 0)), 'bronze'))
    for k in range(5):                                                                 # breathing holes over the mouth
        for j in (0, 1):
            F = L.frame(.20 + .055 * j, .25 + (k - 2) * .024 + .012 * j, .0010)
            g.add(ring(.0040, .0062, -.002, .0020, .0006, 10, F, 'steel'))
            g.add(cyl(.0040, -.001, .0004, .0001, 8, F, 'dark'))
    P.append(hard('pot_set', g, {'head': 1.}, 'steel'))
    return P


def raider_belt():
    P = []
    D = Disp(TB.TORSO, lambda u, v: np.full(np.shape(u), .0120))
    a = Part('belt', 'Gear', 'belt', 'A', 1.2)
    ring_band(a, D, .010, .110, 3, 44, .0050, 'belt')
    P.append(weld(a, {'pelvis': .6, 'spine_01': .4}))
    g = Geo()
    at = lambda v, h=.005: (lambda f: frame(f[:3, 3], f[:3, 2], np.cross(v3(0, 0, 1), f[:3, 2])))(D.frame(.060, v, h))
    M = at(.25)                                                                        # the buckle: a gear wheel from some machine
    g.add(lathe([(.0200, -.002), (.0300, -.002), (.0300, .005), (.0270, .008), (.0170, .008), (.0150, .005, 'dark'), (.0090, .005), (.0080, .010, 'bronze'), (0, .011)], 20, M, 'steel'))
    for k in range(10):
        g.add(box(.0090, .0060, .0070, .0012, M @ R('Z', 36 * k) @ T(.0325, 0, .0015), 'steel'))
    for v, w, h, d, m in ((.155, .064, .074, .034, 'leather'), (.355, .054, .066, .030, 'canvas'), (.560, .080, .090, .040, 'canvas'), (.900, .060, .080, .034, 'leather')):
        o, flap, F = G.pouch(at(v), w, h, d, m)
        g.add(o)
        M = at(v)
        g.add(box(w * 1.06, h * .42, d * .5, .007, M @ T(0, h * .33, d * .86), 'strap'))
        g.add(lathe([(.0060, -.001), (.0060, .0018), (.0038, .0032), (0, .0034)], 10, M @ T(0, h * .20, d * 1.12), 'bronze'))
    M = at(.985)                                                                       # a flask on the left hip
    g.add(lathe([(0, -.062), (.030, -.060), (.036, -.048), (.036, .020), (.028, .036), (.012, .044, 'steel'), (.012, .056), (.015, .057), (.015, .068), (0, .069)], 18, M @ T(0, -.050, .040) @ R('X', -90) @ S(1, .72, 1), 'scrap2'))
    g.add(ring(.0365, .0395, -.034, -.022, .001, 18, M @ T(0, -.050, .040) @ R('X', -90) @ S(1, .72, 1), 'strap'))
    M = at(.745, .02)                                                                  # the bedroll across the small of the back
    g.add(cyl(.0430, -.105, .105, .014, 18, M @ T(-.080, .030, .034) @ R('Y', 90), 'canvas'))
    for x in (-.140, -.020):
        g.add(ring(.0425, .0460, -.011, .011, .0020, 18, M @ T(x, .030, .034) @ R('Y', 90), 'strap'))
    P.append(hard('belt_set', g, {'pelvis': .6, 'spine_01': .4}, 'bronze'))
    return P


def tough_belt():
    P = []
    D = Disp(TB.TORSO, lambda u, v: np.full(np.shape(u), .0100))
    a = Part('belt', 'Gear', 'belt', 'A', 1.2)
    ring_band(a, D, .000, .075, 2, 44, .0050, 'belt')
    P.append(weld(a, {'pelvis': .7, 'spine_01': .3}))
    g = Geo()
    F = D.frame(.0375, .25, .0060)
    F = frame(F[:3, 3], F[:3, 2], (1, 0, 0))
    g.add(G.buckle(F, .050, .036, .0060))
    # a chain from the belt to the pocket, on her right as one looks
    a0, a1 = D.frame(.02, .16, .016)[:3, 3], D.frame(.02, .985, .022)[:3, 3]
    n = 22
    for k in range(n):
        t = (k + .5) / n
        c = a0 * (1 - t) + a1 * t + v3(.052 * sin(pi * t), -.030 * sin(pi * t), -.085 * sin(pi * t))
        t2 = t + .02
        c2 = a0 * (1 - t2) + a1 * t2 + v3(.052 * sin(pi * t2), -.030 * sin(pi * t2), -.085 * sin(pi * t2))
        d = unit(c2 - c)
        M = frame(c, unit(np.cross(d, v3(.3, .2, 1) if k % 2 else v3(1, -.3, .1))), d) @ S(1.5, 1, 1)
        g.add(ring(.0030, .0050, -.0010, .0010, .0004, 8, M, 'steel'))
    P.append(hard('belt_set', g, {'pelvis': .7, 'spine_01': .3}, 'bronze'))
    # braces under the waistcoat show at the back; a guard of wound chain on the right fist's wrist
    g = Geo()
    w = J['hand'] * [-1, 1, 1]
    ax = unit((J['hand'] - J['lowerarm']) * [-1, 1, 1])
    for k in range(3):
        M = frame(w - ax * (.032 + .017 * k), unit(ax + v3(.1 * (-1) ** k, .12, 0)), (0, 1, 0))
        for q in range(14):
            a = TAU * (q + .5 * (k % 2)) / 14
            g.add(ring(.0048, .0082, -.0017, .0017, .0007, 8, M @ R('Z', np.degrees(a)) @ T(.0405 + .0050 * k, 0, 0) @ R('X' if q % 2 else 'Y', 90) @ S(1.35, 1, 1), 'steel'))
    P.append(hard('fistchain', g, {'lowerarm_r': 1.}, 'steel'))
    return P


def shades():
    """small dark glasses under the peak of the cap"""
    g = Geo()
    for s in (1, -1):
        F = TB.HOOD.frame(.588, .25 - s * .062, .0160)
        F = frame(F[:3, 3], unit(F[:3, 2] + v3(0, -1.4, 0)), (1, 0, 0))
        g.add(lathe([(.0205, -.0020), (.0225, 0), (.0225, .0022), (.0205, .0034), (.0190, .0020, 'shade'), (.0100, .0038), (0, .0044)], 22, F, 'bronze'))
        a = xf(F, v3(s * .0225, 0, 0))
        g.add(tube([a, v3(s * .088, -.050, a[2] + .002), v3(s * .102, .000, a[2] + .002), v3(s * .103, .030, a[2] - .006)], .0016, 6, 'bronze', n=12))
    l, r = [xf(TB.HOOD.frame(.588, .25 - s * .062, .0160), v3(0, 0, 0)) + v3(-s * .021, -.004, 0) for s in (1, -1)]
    g.add(tube([l, (l + r) / 2 + v3(0, -.005, .005), r], .0017, 6, 'bronze', n=8))
    return [hard('shades', g, {'head': 1.}, 'bronze')]


def lacquer():
    """the mask: smooth, long, a brow like a drawn bow, two slits, a small shut mouth - the face of a heron"""
    P = []
    base = TB.HOOD

    class Face(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = 2 * v - 1
            U = .235 + (.735 - .235) * u
            U = U + .100 * np.abs(a) ** 2.4 * (1 - u) - .035 * np.abs(a) ** 2 * u
            V = .25 + a * -.205
            n = Disp.N(base, U.ravel(), V.ravel()).reshape(*u.shape, 3)
            x = np.abs(a) * .122                                           # metres from the middle line
            q = base.P(U, V)
            y = (u - .70) * .188                                             # metres above the eyes
            nose = .026 * np.exp(-(x / (.010 + .010 * sm(.03, -.045, y))) ** 2) * sm(.030, -.030, y) * sm(-.062, -.040, y)
            brow = .010 * np.exp(-((y - .018 - .10 * x) / .0075) ** 2) * sm(.085, .060, x)
            eye = -.012 * np.exp(-((y + .10 * (x - .034)) / .0085) ** 4) * sm(.012, .018, x) * sm(.060, .052, x)
            cheek = .008 * np.exp(-((x - .045) / .020) ** 2 - ((y + .036) / .022) ** 2)
            chin = .012 * np.exp(-(x / .024) ** 2 - ((y + .082) / .018) ** 2)
            lips = .006 * np.exp(-(x / .014) ** 2 - ((y + .058) / .006) ** 2) - .004 * np.exp(-(x / .016) ** 4 - ((y + .057) / .0016) ** 2)
            return q + n * (.0130 + nose + brow + eye + cheek + chin + lips)[..., None]

        N = Disp.N
    F_ = B.fix_out(Face(), (0, .01, 1.58))
    p = Part('facemask', 'Gear', 'lacquer', 'A', 1.6)
    panel(p, F_, 0, 0, t=.0050, us=np.linspace(0, 1, 57), vs=np.linspace(0, 1, 53), hem=.0016)
    P.append(weld(p, {'head': 1.}))
    g = Geo()
    for s in (1, -1):
        F = F_.frame(.60, .5 + s * .46, .002)
        g.add(lathe([(.0080, -.002), (.0095, 0), (.0095, .0030), (.0060, .0050), (0, .0055)], 12, F, 'bronze'))
        a = F[:3, 3]
        g.add(tube([a, v3(np.sign(a[0]) * .094, .010, a[2] + .004), v3(np.sign(a[0]) * .060, .092, a[2] + .008), v3(0, .110, a[2] + .010)], .0030, 6, 'cord', n=14))
        # a tassel at each temple
        o = a + v3(np.sign(a[0]) * .006, .004, 0)
        g.add(tube([o, o + v3(np.sign(a[0]) * .004, .002, -.040), o + v3(np.sign(a[0]) * .004, .004, -.075)], .0020, 6, 'cord', n=8))
        g.add(lathe([(.0030, 0), (.0062, -.004), (.0050, -.010, 'cord'), (.0074, -.040), (0, -.041)][::-1], 10, frame(o + v3(np.sign(a[0]) * .004, .004, -.075), (0, 0, 1), (1, 0, 0)), 'bronze'))
    P.append(hard('facemask_set', g, {'head': 1.}, 'bronze'))
    return P


def build():
    if not B.SURF:
        RB.build()
    K = RB.KIND
    if K == 'raider':
        P = goggles() + muzzle() + scrap_shoulder() + bandolier() + raider_belt() + [q for q in only(TG.legs(), ('knee',)) if q.done().V[:, 0].mean() > 0]
        for p in P:
            TB.remat(p, 'scrap3', 'plate')
    elif K == 'chief':
        P = pot() + scrap_shoulder(True) + spine_plates() + raider_belt() + only(TG.legs(), ('knee', 'greave')) + TG.vambrace()
        for p in P:
            TB.remat(p, 'scrap2', 'plate')
    elif K == 'tough':
        P = shades() + tough_belt()
    else:
        P = lacquer() + [q for q in scrap_shoulder()] + TG.vambrace()
        for p in P:
            for m in ('scrap', 'plate'):
                TB.remat(p, 'lacquer2', m)
            TB.remat(p, 'lacquer', 'scrap2')
    names = {}
    for p in P:
        p.done()
        k = names[p.name] = names.get(p.name, 0) + 1
        if k > 1:
            p.name += '_%d' % k
        p.P0 = p.V.copy()
    return P
