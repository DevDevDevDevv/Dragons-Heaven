"""Avocet: hair in layered locks over a scalp cap, goggles pushed up on it, the radio at the left ear"""
from ck import *
import av_head as H
import tk_common as tk
from mechkit import lathe, box, cyl, tube, ring, prism, bolt, lens

C0, E0 = v3(0, .003, 1.606), v3(.0815, .1010, .0985)               # ellipsoid that stands for the skull
DOWN = v3(0, 0, -1)


def hairline(th):
    a = np.abs(np.degrees(th))
    z = np.interp(a, [0, 20, 42, 56, 66, 76, 90, 105, 125, 180], [1.6480, 1.6470, 1.6380, 1.6220, 1.5920, 1.5640, 1.5700, 1.5560, 1.5200, 1.5040])
    return z


def _cap_t():
    th = np.radians(np.linspace(-180, 180, 181))
    out = []
    q = np.linspace(.05, 1, 400)
    for h in th:
        z = H.base(q, np.full(400, h))[:, 2]
        out.append(np.interp(hairline(h), z, q))
    return th, np.array(out)


_cth, _ct = _cap_t()


class Cap(Surf):
    sgn = 1

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        th = (v - .5) * TAU
        t0 = np.interp(th, _cth, _ct)
        t = t0 + (1 - t0) * u
        p = H.base(t, th)
        n = unit((p - C0) / E0 ** 2)
        return p + n * (.0085 * sm(0, .10, u) - .0015)[..., None]


def shell_push(p, off):
    """keep a point outside the skull, the neck and the collar by off metres"""
    d = (p - C0) / (E0 + off)
    r = np.linalg.norm(d)
    if r < 1 and p[2] > 1.50:
        p = C0 + d / r * (E0 + off)
    if p[2] < 1.56:                                                    # neck and the standing collar behind it
        k = sm(1.56, 1.47, p[2])
        rx, ry, cy = .050 + .046 * k + off, .055 + .040 * k + off, .012
        q = v3(p[0] / rx, (p[1] - cy) / ry, 0)
        l = np.linalg.norm(q)
        if l < 1:
            p = v3(p[0] / max(l, .2), cy + (p[1] - cy) / max(l, .2), p[2])
    return p


def path(root, d, L, off=(.010, .022), grav=14., flow=None, flip=0., n=26, wave=0., seed=0):
    p, d = np.asarray(root, float), unit(np.asarray(d, float))
    out, ds = [p], L / n
    for i in range(n):
        s = (i + 1) / n
        g = DOWN * grav * ds
        f = 0 if flow is None else np.asarray(flow, float) * ds
        away = unit((p - C0) / E0 ** 2 * [1, 1, .25])
        tip = away * flip * ds * sm(.62, 1, s) + v3(0, 0, 1) * flip * .35 * ds * sm(.70, 1, s)
        sway = np.cross(d, away) * wave * sin(s * 7 + seed) * ds
        d = unit(d + g * (1 - .7 * sm(.65, 1, s) * (flip > 0)) + f + tip + sway)
        p2 = shell_push(p + d * ds, off[0] + (off[1] - off[0]) * min(1, s * 1.8))
        d = unit(p2 - p) * .6 + d * .4
        p = p2
        out.append(p)
    return np.array(out)


class Lock(Surf):
    """one lock: lens section with a crest, narrow at the root, full in the middle, drawn to a point"""
    sgn = 1

    def __init__(self, pts, w, t, seed=0, root=.55, twist=0., full=.34, grooves=3):
        self.c = Crv(pts)
        self.a, self.t = self.c.arc()
        self.w, self.th, self.seed, self.root, self.tw, self.full, self.gr = w, t, seed, root, twist, full, grooves
        q = self.c(np.interp(np.linspace(0, 1, 41), self.a, self.t))
        T_ = unit(np.gradient(q, axis=0))
        o = unit((q - C0) / E0 ** 2 * [1, 1, .35])
        o = unit(o - T_ * np.sum(o * T_, 1, keepdims=True))
        for _ in range(6):
            o[1:-1] = unit(o[:-2] + 2 * o[1:-1] + o[2:])
        self.q, self.T_, self.o = q, T_, unit(o - T_ * np.sum(o * T_, 1, keepdims=True))

    def size(self, u):
        k = np.where(u < self.full, self.root + (1 - self.root) * np.sin(np.clip(u / self.full, 0, 1) * pi / 2), np.maximum(1 - np.maximum((u - self.full) / (1 - self.full), 0) ** 1.9, 0))
        return np.maximum(k, .012)

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = np.linspace(0, 1, 41)
        f = lambda A: np.stack([np.interp(u, s, A[:, k]) for k in range(3)], -1)
        c, T_, o = f(self.q), unit(f(self.T_)), unit(f(self.o))
        sd = np.cross(T_, o)
        a = (v + .25) * TAU + 0.
        if self.tw:
            tw = self.tw * u
            o, sd = o * np.cos(tw)[..., None] + sd * np.sin(tw)[..., None], sd * np.cos(tw)[..., None] - o * np.sin(tw)[..., None]
        x, y = np.cos(a), np.sin(a)
        x, y = np.sign(x) * np.abs(x) ** .95, np.where(y > 0, np.abs(y) ** 1.15, -.55 * np.abs(y) ** .8)
        k = self.size(u)
        crest = 1 + .10 * np.exp(-((x - .15 * sin(self.seed)) / .22) ** 2) * (y > 0)
        g = 1 - .10 * np.clip(y, 0, 1) * np.abs(np.sin(x * self.gr * pi / 2 + self.seed + 1.2 * np.sin(u * 3 + self.seed))) ** 6 * sm(.02, .2, u)
        bow = -.35 * self.w * (x * x) * k                                  # hugs the head
        return c + sd * (x * self.w * k)[..., None] + o * (y * self.th * np.sqrt(k) * np.where(u > .8, np.sqrt(np.maximum(k, 0)), 1) * crest * g + bow)[..., None]


def root_at(z, th, sink=.002):
    """a point on the scalp: height at the ring and bearing in degrees"""
    q = np.linspace(.3, 1, 300)
    p = H.base(q, np.full(300, radians(th)))
    i = np.argmin(np.abs(p[:, 2] - z))
    n = unit((p[i] - C0) / E0 ** 2)
    return p[i] + n * (.007 - sink), n


def locks():
    """(name, path points, half width, half thickness, bone chain, seed)"""
    rng = np.random.default_rng(23)
    out = []

    def add(z, th, d, L, w, t, chain, **k):
        r, n = root_at(z, th)
        lift = k.pop('lift', .25)
        tw, full, rt = k.pop('twist', 0.), k.pop('full', .34), k.pop('root', .55)
        d = np.asarray(d, float)
        d = unit(d - n * np.dot(d, n)) + n * lift
        sd = len(out)
        out.append((path(r, d, L, seed=sd, **k), w, t, chain, sd, tw, full, rt))
    J = lambda a: float(rng.uniform(-a, a))
    az = lambda th: (sin(radians(th)), -cos(radians(th)))
    sg = lambda th: 1 if th % 360 < 180 else -1
    # ---- nape and under layer, close to the neck
    for i, th in enumerate(np.linspace(112, 248, 9)):
        add(1.560 + J(.004), th, (.15 * sg(th), .3, -1), .170 + .030 * cos(radians(th - 180)) + J(.012), .0225, .0065, 'back', off=(.004, .010), flip=17 + J(5), wave=5, lift=.1)
    # ---- long back layer from the crown
    for i, th in enumerate(np.linspace(98, 262, 10)):
        x, y = az(th)
        add(1.652 + J(.004), th, (x * .6, y, -.5), .238 + .040 * cos(radians(th - 180)) + J(.016), .0285 + J(.003), .0085, 'back', off=(.009, .021), flip=24 + J(7), wave=7, lift=.30)
        add(1.640 + J(.004), th + 8, (x * .6, y, -.5), .225 + .040 * cos(radians(th - 180)) + J(.02), .0070 + J(.002), .0045, 'back', off=(.015, .027), flip=32 + J(9), wave=10, lift=.40)
    # ---- upper back and crown: shorter, fuller, breaking into points
    for i, th in enumerate(np.linspace(80, 280, 9)):
        x, y = az(th)
        add(1.687 + J(.002), th, (x, y, -.15), .160 + J(.02), .0290 + J(.003), .0095, 'back1', off=(.014, .028), flip=30 + J(8), wave=5, lift=.35, grav=15)
        if i % 2 == 0:
            add(1.684 + J(.002), th + 9, (x, y, -.15), .150 + J(.02), .0075, .0045, 'back1', off=(.022, .038), flip=40 + J(9), wave=9, lift=.45, grav=14)
    # ---- crown points that stand off the silhouette
    for th, L in ((120, .115), (150, .125), (182, .130), (215, .120), (246, .110)):
        x, y = az(th)
        add(1.6975, th, (x, y, .02), L, .0185, .0080, 'head', off=(.018, .036), flip=30, lift=.42, grav=14)
    # ---- sides over the ears, from the parting on the left
    for s in (1, -1):
        # (the first lock falls straight down from the temple, not forwards: in profile the eye has to show in front of the hair)
        for i, th in enumerate((48, 60, 74, 88)):
            add(1.674 - .004 * i, th * s, (s * .9, (.02, .10, .30, .60)[i], -.75), .172 + .010 * i + J(.012), .0240 + J(.003), .0085, 'side', off=(.009, .019 + .002 * i), flip=(12 if i else 3) + J(4), wave=6, lift=.35, grav=18)
            add(1.668 - .004 * i, (th + 7) * s, (s * .9, (.06, .16, .40, .70)[i], -.75), .160 + .012 * i + J(.015), .0065 + J(.0015), .0042, 'side', off=(.015, .026 + .002 * i), flip=(18 if i else 6) + J(5), wave=10, lift=.45, grav=17)
    # ---- locks that frame the face
    for s, L in ((1, .200), (-1, .180)):
        add(1.655, 57 * s, (s * .85, -.06, -.55), L, .0135, .0070, 'side', off=(.010, .016), flow=(-s * 1.0, -.40, 0), flip=-5, wave=7, lift=.4, grav=15, full=.40)
        add(1.650, 64 * s, (s * .85, .00, -.60), L * .80, .0100, .0055, 'side', off=(.008, .013), flow=(-s * .5, -.35, 0), flip=8, wave=7, lift=.35, grav=16, full=.40)
    # ---- fringe, swept from the parting towards the right temple
    # (the fringe stops at the brows: the eyes of the new face are large and must stay clear)
    F_ = [(34, .128, .75, .0135, 5), (21, .110, .30, .0150, 3), (8, .106, -.25, .0165, -2), (-5, .112, -.50, .0165, -3.5), (-18, .118, -.65, .0165, -4.5), (-31, .126, -.75, .0155, -4.5), (-44, .134, -.75, .0140, -3.5)]
    for i, (th, L, sx_, w, fl) in enumerate(F_):
        add(1.690, th, (sx_ * .8 + sin(radians(th)) * .4, -1, -.05), L, w, .0075, 'head', off=(.008, .013), flow=(fl, 0, 0), flip=-1, wave=5, lift=.45, grav=17, full=.46, root=.7)
    for th, L, sx_, w, fl in ((14, .098, .05, .0070, 0), (-11, .108, -.6, .0075, -6), (-26, .126, -.8, .0065, -6), (27, .122, .6, .0060, 6), (1, .094, -.4, .0055, -4)):
        add(1.688, th, (sx_, -1, 0), L, w, .0048, 'head', off=(.012, .018), flow=(fl, 0, 0), wave=9, lift=.55, grav=17, full=.46)
    # ---- top: from the parting back over both sides, lying down on the roots
    X0 = .022
    for i, y in enumerate((-.046, -.022, .002, .026)):
        r = H.base(np.array([.955 - .004 * i]), np.array([np.arctan2(X0 + .010, -y)]))[0] + [0, 0, .004]
        out.append((path(r, (.9, .10 + .25 * i, .10), .150 + .008 * i + J(.01), off=(.012, .025), flip=22, wave=5, grav=16, seed=i), .0270, .0090, 'side', len(out), 0., .36, .7))
    for i, y in enumerate((-.052, -.032, -.010, .012, .034)):
        r = H.base(np.array([.968 - .003 * i]), np.array([np.arctan2(X0 - .006, -y)]))[0] + [0, 0, .004]
        out.append((path(r, (-1, -.18 + .22 * i, .12), .176 + .006 * i + J(.01), off=(.013, .027), flip=24, wave=5, grav=15, seed=i), .0285, .0095, 'side' if i < 3 else 'back1', len(out), 0., .36, .7))
    return out


CHAIN = {'head': None, 'back1': [(0, 'head'), (.45, 'head'), (1., 'hair_{s}1')], 'back': [(0, 'head'), (.28, 'head'), (.60, 'hair_{s}1'), (1., 'hair_{s}2')], 'side': [(0, 'head'), (.45, 'head'), (1., 'hair_{s}1')]}


def hair():
    P = []
    cap = Part('cap', 'Hair', 'hair', 'A', .9)
    surface(cap, Cap(), 0, 36, us=[0, .05, .12, .25, .40, .55, .70, .84, .94, 1.], flip=True)
    skin(cap, None, 'head')
    P.append(cap)
    for pts, w, t, ch, sd, tw, full, rt in locks():
        L = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        p = Part('lock_%02d' % sd, 'Hair', 'hair', 'A', 1.0)
        k = Lock(pts, w, t, sd * 1.7, rt, tw, full)
        us = np.linspace(0, 1, int(8 + L * 22) + 1) ** .92
        surface(p, k, 0, 8 if RES <= 1 else 10, us=us, cap0=.002)
        p.seed = sd
        if CHAIN[ch] is None:
            skin(p, None, 'head')
        else:
            e = pts[-1]
            b = ('s' + ('l' if e[0] > 0 else 'r')) if ch == 'side' else 'b' + ('l' if e[0] > .035 else 'r' if e[0] < -.035 else 'c')
            skin_u(p, [(a, q.format(s=b)) for a, q in CHAIN[ch]])
        P.append(p)
    return P


# ------------------------------------------------------------------ goggles and radio
STRAP = Loft([(0, 0, -.5), (0, 0, .5)], [(.0985, .0985, .1180, .1230)] * 2, 2.15, x=(1, 0, 0), phase=.25)


def goggles():
    M = T(0, .004, 1.6545) @ R('X', -9)                        # the strap's plane, dropping towards the back
    p = Part('goggles', 'Gear', 'strap', 'B', 1.2)
    from mechkit import Xf
    ring_band(p, Xf(STRAP, M), .488, .512, 2, 48, .0035, 'strap')
    g = Geo()
    for s in (1, -1):
        d = unit(v3(s * .34, -1, .42))
        F = frame(v3(s * .0345, -.1160, 1.6790), d, (1, 0, 0))
        g.add(lathe([(.0240, -.0180), (.0275, -.0140), (.0290, -.0040, 'rubber'), (.0290, .0000, 'bronze'), (.0300, .0015), (.0300, .0075), (.0280, .0100), (.0250, .0100), (.0240, .0070, 'visor'), (.0150, .0092), (0, .0102)], 26, F, 'leather'))
        for k in range(8):
            a = TAU * (k + .5) / 8
            g.add(cyl(.0014, .0090, .0112, .0004, 6, F @ T(.0265 * cos(a), .0265 * sin(a), 0), 'steel'))
        # vent drum and strap loop on the outside
        o = F @ T(s * .0285, 0, -.005)
        g.add(box(.010, .018, .012, .002, o, 'frame'))
        g.add(cyl(.0055, 0, .006, .001, 12, o @ R('Y', 90 * s) @ T(0, 0, .003), 'bronze'))
        a0 = xf(F, v3(s * .032, 0, -.008))
        a1 = v3(s * .085, -.062, 1.6650)
        g.add(tube([a0, a0 * .55 + a1 * .45 + v3(s * .004, -.006, 0), a1], .0050, 6, 'strap', n=6))
    g.add(tube([(.013, -.1245, 1.6800), (0, -.1268, 1.6790), (-.013, -.1245, 1.6800)], .0038, 8, 'bronze', n=6))
    g.add(box(.012, .006, .009, .0015, T(0, -.1268, 1.6790), 'frame'))
    p.geo(g)
    skin(p, None, 'head')
    return p


def radio():
    """throat and ear set over the left ear with a short whip"""
    p = Part('radio', 'Gear', 'bronze', 'B', 1.2)
    F = frame(v3(.1050, .0080, 1.5740), v3(1, -.10, .02), (0, -1, 0))
    g = lathe([(.0150, -.0100), (.0215, -.0090), (.0230, -.0050, 'rubber'), (.0230, .0000, 'ivory'), (.0245, .0010), (.0245, .0080), (.0215, .0110), (.0150, .0115), (.0140, .0095, 'bronze'), (.0100, .0095), (.0090, .0130), (.0040, .0135), (0, .0135)], 26, F, 'leather')
    for k in range(6):
        a = TAU * k / 6
        g.add(cyl(.0012, .0105, .0125, .0003, 6, F @ T(.0182 * cos(a), .0182 * sin(a), 0), 'steel'))
    o = xf(F, v3(-.014, .016, .004))
    g.add(cyl(.0042, 0, .016, .001, 10, frame(o, (0, .45, 1), (1, 0, 0)), 'frame'))
    g.add(tube([o + v3(0, .006, .014), o + v3(.002, .022, .050), o + v3(.006, .048, .098)], .0013, 6, 'steel', n=8))
    g.add(cyl(.0024, -.003, .003, .0008, 8, frame(o + v3(.006, .048, .098), (0, .5, 1), (1, 0, 0)), 'red'))
    a = [xf(F, v3(.020, -.006, .004)), v3(.099, -.034, 1.553), v3(.086, -.062, 1.528), v3(.066, -.088, 1.512), v3(.050, -.099, 1.5075)]
    g.add(tube(a, .0016, 6, 'steel', n=14))
    g.add(lathe([(0, -.005), (.0038, -.004), (.0046, 0), (.0038, .004), (0, .005)], 10, frame(a[-1], v3(-1, -.5, -.1), (0, 0, 1)), 'rubber'))
    p.geo(g)
    skin(p, None, 'head')
    return p


def build():
    P = hair() + [goggles(), radio()]
    for p in P:
        p.done()
        p.P0 = p.V.copy()
        p.V = H.fit(p.V)                                                   # the head is drawn on the board and enlarged with everything on it
    return P
