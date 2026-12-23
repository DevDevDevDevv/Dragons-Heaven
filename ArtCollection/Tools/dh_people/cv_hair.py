"""Civilians: hair and headgear. All of it is laid on Avocet's skull, which every face shares above the brow, so any style fits any head."""
from cv_head import *
import av_hair as A
import av_head as H
from av_hair import path, Lock, root_at, C0, E0, hairline
from contextlib import contextmanager

sgn = lambda th: 1 if (th % 360) < 180 else -1
az = lambda th: (sin(radians(th)), -cos(radians(th)))
BACK = [(0, 'head'), (.28, 'head'), (.60, 'hair_{s}1'), (1., 'hair_{s}2')]
SIDE = [(0, 'head'), (.45, 'head'), (1., 'hair_{s}1')]


class Shell(Surf):
    """a close cap of hair: thickness by bearing and height, combed in ridges, with its own lower edge"""
    sgn = 1

    def __init__(self, line, thick, comb=0., ridges=0., seed=0., puff=0., to=None, strands=34):
        self.line, self.thick, self.comb, self.r, self.seed, self.puff, self.to, self.n = line, thick, comb, ridges, seed, puff, to, strands
        th = np.radians(np.linspace(-180, 180, 181))
        q = np.linspace(.05, 1, 400)
        self.th, self.t0 = th, np.array([np.interp(line(abs(np.degrees(h))), H.base(q, np.full(400, h))[:, 2], q) for h in th])

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        th = (v - .5) * TAU
        t0 = np.interp(th, self.th, self.t0)
        t = t0 + (1 - t0) * u
        p = H.base(t, th)
        n = unit((p - C0) / E0 ** 2)
        d = np.abs(np.degrees(th))
        k = self.thick(d, u) * sm(0, .13, u)
        w = np.sin(d * self.r * .105 + u * self.comb + self.seed)
        k = k * (1 + .22 * np.sign(w) * np.abs(w) ** .7 * sm(.02, .2, u) * sm(1., .8, u)) if self.r else k
        if self.to is not None:                                              # combed towards a tie: furrows that all run to it
            ax = unit(self.to - C0)
            e1 = unit(np.cross(ax, v3(1, 0, 0)))
            e2 = np.cross(ax, e1)
            q = p - self.to
            a = np.arctan2(q @ e2, q @ e1)
            r = np.linalg.norm(q, axis=-1)
            w = np.abs(np.sin(a * self.n / 2 + 1.5 * np.sin(a * 3 + self.seed)))
            k = k * (1 - .38 * (1 - w) ** 3 * sm(.02, .06, r) * sm(0, .06, u)) + .006 * sm(.055, .015, r)
        if self.puff:                                                        # curls: a surface of small round lumps
            a = 9.
            c = np.sin(p[..., 0] * 170 + 2.1 * np.sin(p[..., 2] * 95)) * np.sin(p[..., 1] * 170 + 1.7) + np.sin(p[..., 2] * 175 + 2 * np.sin(p[..., 0] * 110)) * .8
            k = k + self.puff * np.clip(c, -.6, 1.4) * sm(0, .1, u)
        return p + n * (k - .0012)[..., None]


def shell(name, line, thick, nu=(0, .03, .08, .16, .27, .40, .54, .68, .82, .93, 1.), nv=36, mat='hair', **k):
    p = Part(name, 'Hair', mat, 'A', .9)
    surface(p, Shell(line, thick, **k), 0, nv, us=list(nu), flip=True)
    skin(p, None, 'head')
    return p


class Set:
    """a head of locks"""

    def __init__(self, seed):
        self.P, self.rng, self.i = [], np.random.default_rng(seed), 0

    def J(self, a):
        return float(self.rng.uniform(-a, a))

    def lock(self, z, th, d, L, w, t, chain=None, lift=.25, twist=0., full=.34, root=.55, nv=6, seg=16, **k):
        r, n = root_at(z, th)
        d = np.asarray(d, float)
        d = unit(d - n * np.dot(d, n)) + n * lift
        self.free(path(r, d, L, seed=self.i, **k), w, t, chain, twist, full, root, nv, seg)

    def free(self, pts, w, t, chain=None, twist=0., full=.34, root=.55, nv=6, seg=16, mat='hair'):
        L = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        p = Part('lock_%02d' % self.i, 'Hair', mat, 'A', 1.0)
        us = np.linspace(0, 1, int(5 + L * seg) + 1) ** .92
        surface(p, Lock(pts, w, t, self.i * 1.7, root, twist, full), 0, nv / ck_res(), us=us, cap0=.002)
        if chain is None:
            skin(p, None, 'head')
        else:
            e = pts[-1]
            b = ('s' + ('l' if e[0] > 0 else 'r')) if chain is SIDE else 'b' + ('l' if e[0] > .035 else 'r' if e[0] < -.035 else 'c')
            skin_u(p, [(a, q.format(s=b)) for a, q in chain])
        self.i += 1
        self.P.append(p)


def ck_res():
    import ck
    return ck.RES


def out(P):
    """from the drawing board to the size of the head"""
    for p in P:
        p.done()
        if not getattr(p, 'sized', False):
            p.V = H.fit(p.V)
            p.sized = True
    return P


LINE = lambda *z: (lambda a: np.interp(a, [0, 20, 42, 56, 66, 76, 90, 105, 125, 180], z))
CROP = LINE(1.6480, 1.6470, 1.6400, 1.6260, 1.5960, 1.5680, 1.5790, 1.5640, 1.5330, 1.5240)
NORM = LINE(1.6480, 1.6470, 1.6380, 1.6220, 1.5920, 1.5640, 1.5700, 1.5560, 1.5200, 1.5040)
HIGH = LINE(1.6560, 1.6540, 1.6440, 1.6300, 1.6060, 1.5800, 1.5860, 1.5760, 1.5500, 1.5400)


def fringe(S, rows, L=1., w=1., z=1.690):
    for th, l, sx, wd, fl in rows:
        S.lock(z, th, (sx * .8 + sin(radians(th)) * .4, -1, -.05), l * L, wd * w, .0075, off=(.008, .013), flow=(fl, 0, 0), flip=-1, wave=5, lift=.45, grav=17, full=.46, root=.7)


SWEPT = [(34, .118, .75, .0165, 5), (17, .100, .10, .0185, 1), (-2, .108, -.40, .0195, -3), (-20, .116, -.65, .0190, -4.5), (-40, .128, -.75, .0175, -3.5)]
BLUNT = [(44, .118, .35, .0165, .8), (28, .108, .22, .0170, .5), (13, .103, .08, .0170, .2), (-2, .102, 0, .0170, 0), (-17, .104, -.10, .0170, -.3), (-31, .109, -.24, .0170, -.6), (-46, .120, -.36, .0165, -.8)]


# ---------------------------------------------------------------------------------------------- styles
def crop():
    """clipped short, a little longer on top"""
    P = [shell('cap', CROP, lambda d, u: .0045 + .0125 * sm(.25, .85, u) + .004 * sm(50, 0, d), ridges=2.0, comb=3.)]
    S = Set(3)
    fringe(S, SWEPT, .56, .95, z=1.684)
    for th in (70, 110, 150, 190, 230, 270):
        x, y = az(th)
        S.lock(1.690, th, (x, y, -.4), .066, .0210, .0070, off=(.010, .013), lift=.12, grav=19, full=.42, root=.7)
    return P + S.P


def sidepart():
    """parted on the left and combed over"""
    P = [shell('cap', CROP, lambda d, u: .0070 + .0080 * sm(.2, .8, u), ridges=1.4, comb=2.)]
    S = Set(4)
    for i, th in enumerate((40, 24, 8, -8)):
        S.lock(1.688 - .001 * i, th, (-1.5, -.55 + .15 * i, -.1), .118 + .010 * i, .0220, .0090, off=(.012, .015), flow=(-5, 0, 0), wave=3, lift=.16, grav=14, full=.46, root=.8)
    for i, th in enumerate((-60, -95, -135, 175, 130, 90)):
        x, y = az(th)
        S.lock(1.690, th, (x - .5, y, -.3), .088, .0240, .0080, off=(.011, .014), lift=.12, grav=19, full=.45, root=.75)
    for s in (1, -1):
        S.lock(1.640, 62 * s, (s * .4, .05, -1), .066, .0150, .0060, off=(.004, .005), lift=.1, grav=18)
    return P + S.P


def spiky():
    """a crest of stiff points"""
    P = [shell('cap', NORM, lambda d, u: .0075 + .006 * u)]
    S = Set(5)
    for z, ths, L in ((1.690, np.linspace(0, 315, 8), .100), (1.655, np.linspace(70, 290, 8), .105), (1.615, np.linspace(92, 268, 7), .090)):
        for i, th in enumerate(ths):
            x, y = az(th)
            k = 1. if z > 1.68 else .75
            S.lock(z, th + S.J(7), (x, y + .15, 1.1 * k), L + S.J(.014), .0230, .0125, off=(.010, .045), lift=1.15, grav=3.5, flip=8, full=.30, root=.85)
    fringe(S, [(36, .092, .7, .0150, 3), (18, .080, .30, .0150, 2), (-1, .088, -.30, .0160, -2), (-20, .086, -.5, .0155, -3), (-38, .098, -.6, .0145, -3)])
    for s in (1, -1):
        S.lock(1.640, 62 * s, (s * .7, -.1, -1), .085, .0130, .0060, off=(.007, .010), lift=.3, grav=16)
    return P + S.P


def swept():
    """combed straight back"""
    return [shell('cap', CROP, lambda d, u: .0075 + .0150 * sm(.05, .35, u) * sm(100, 30, d) + .006 * u, to=v3(0, .125, 1.560), strands=30, nv=58)]


def curls():
    """a round cloud of curls"""
    return [shell('cap', LINE(1.6420, 1.6410, 1.6300, 1.6120, 1.5860, 1.5640, 1.5660, 1.5520, 1.5260, 1.5160), lambda d, u: .030 + .012 * sm(0, .5, u) + .004 * sm(80, 180, d), puff=.0058, nv=54,
                  nu=(0, .02, .05, .10, .16, .23, .30, .38, .46, .54, .62, .70, .78, .85, .91, .96, 1.))]


def ringlets():
    """short loose curls falling where they like"""
    P = [shell('cap', NORM, lambda d, u: .013 + .010 * u, puff=.0040, nv=46, nu=(0, .03, .07, .13, .20, .28, .37, .46, .56, .66, .76, .86, .94, 1.))]
    S = Set(8)
    for z, ths, L in ((1.688, np.linspace(-150, 180, 9), .085), (1.655, np.linspace(-160, 160, 13), .080), (1.610, np.linspace(78, 282, 9), .080)):
        for th in ths:
            x, y = az(th)
            S.lock(z, th + S.J(8), (x + S.J(.7), y, -.5), L * (.72 if abs(((th + 180) % 360) - 180) < 40 else 1.) + S.J(.01), .0145, .0110, off=(.019, .026), flip=9, wave=30, lift=.15, grav=20, full=.45, root=.7, seg=30)
    return P + S.P


def topknot():
    """drawn up into a knot on the crown, the sides shaved close"""
    P = [shell('cap', HIGH, lambda d, u: .0025 + .0085 * sm(.10, .24, u), to=v3(0, .062, 1.722), strands=26, nv=54)]
    S = Set(9)
    knot = v3(0, .062, 1.722)
    k = Part('knot', 'Hair', 'hair', 'A', 1.)
    surface(k, Disp(Loft([knot + v3(0, 0, -.012), knot + v3(0, .001, .006), knot + v3(0, .003, .026), knot + v3(0, .004, .040)], [(.018, .018), (.027, .027), (.025, .025), (.010, .010)], 2.), lambda u, v: .0030 * np.sin(v * TAU * 3 + u * 9)), 7, 14, cap0=.003, cap1=.005)
    skin(k, None, 'head')
    b = Part('tie', 'Hair', 'trim', 'A', 1.)
    surface(b, Loft([knot + v3(0, 0, -.014), knot + v3(0, 0, -.006)], [(.0225, .0225), (.0225, .0225)], 2.), 1, 14, cap0=.002, cap1=.002)
    skin(b, None, 'head')
    return P + S.P + [k, b]


def bald():
    """a ring of hair round a bare crown"""
    up = LINE(1.6480, 1.6470, 1.6380, 1.6220, 1.5960, 1.5680, 1.5790, 1.5640, 1.5330, 1.5240)

    class Ring(Surf):
        sgn = 1

        def __init__(self, s=1):
            self.lo = Shell(up, None)

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            th = radians(70) + v * radians(220)
            q = np.linspace(.05, 1, 300)
            d = np.degrees(np.where(th > pi, TAU - th, th))
            z0, z1 = up(d), np.interp(d, [70, 90, 130, 180], [1.604, 1.632, 1.640, 1.634])
            z = z0 + (z1 - z0) * u
            t = H.t_of_z(z)
            for _ in range(14):
                p, pt = H.base(t, th), H.base(t + 1e-4, th)
                t = np.clip(t + (z - p[..., 2]) / np.maximum(pt[..., 2] - p[..., 2], 1e-7) * 1e-4, .2, .95)
            p = H.base(t, th)
            n = unit((p - C0) / E0 ** 2)
            w = np.sin(d * .55 + u * 3)
            return p + n * (-.001 + .0125 * np.sin(np.clip(u, 0, 1) * pi) ** .55 * sm(0, .06, np.minimum(v, 1 - v)) * (1 + .2 * w))[..., None]
    p = Part('ring', 'Hair', 'hair', 'A', 1.)
    R_ = Ring()
    us, vs = np.array([0, .12, .3, .5, .7, .88, 1.]), np.linspace(0, 1, 31)
    g = R_.P(*np.meshgrid(us, vs, indexing='ij'))
    p.grid(g, us, vs, False)
    p.done()
    c = p.V[p.F].mean(1) - C0
    if np.sum(c * np.cross(p.V[p.F[:, 2]] - p.V[p.F[:, 0]], p.V[p.F[:, 3]] - p.V[p.F[:, 1]])) < 0:
        p.F, p.C, p.U = p.F[:, ::-1].copy(), p.C[:, ::-1].copy(), p.U[:, ::-1].copy()
    p.fixed = True
    skin(p, None, 'head')
    return [p]


def pixie():
    """short and soft, longer before the ears"""
    P = [shell('cap', NORM, lambda d, u: .010 + .009 * u)]
    S = Set(11)
    fringe(S, SWEPT, .92, 1.05)
    for z, ths, L in ((1.690, np.linspace(70, 290, 8), .115), (1.655, np.linspace(84, 276, 9), .090)):
        for th in ths:
            x, y = az(th)
            S.lock(z, th + S.J(4), (x, y, -.2), L + S.J(.010), .0215, .0090, off=(.013, .016), flip=4, wave=5, lift=.12, grav=20)
    for s in (1, -1):
        S.lock(1.668, 50 * s, (s * .9, -.05, -.7), .125, .0150, .0070, off=(.009, .010), flow=(-s * .8, -.35, 0), flip=-4, wave=5, lift=.35, grav=16, full=.42)
        S.lock(1.660, 72 * s, (s * .9, .05, -.7), .100, .0190, .0075, off=(.010, .012), flip=4, wave=5, lift=.35, grav=16)
    return P + S.P


def bob():
    """cut straight at the jaw, with a full fringe"""
    P = [shell('cap', NORM, lambda d, u: .012 + .008 * u)]
    S = Set(12)
    fringe(S, BLUNT)
    for i, th in enumerate(np.linspace(52, 308, 15)):
        x, y = az(th)
        S.lock(1.664, th, (x, y * .9, -.35), .172 + .010 * (i % 2), .0235, .0105, off=(.013, .021), flip=-9, wave=3, lift=.4, grav=18, full=.62, root=.8)
    return P + S.P


def long_():
    """straight and long, parted in the middle"""
    P = [shell('cap', NORM, lambda d, u: .010 + .007 * u)]
    S = Set(13)
    for s in (1, -1):
        for i, (th, L, fy) in enumerate(((9, .150, -.5), (24, .180, -.40), (40, .215, -.25), (56, .250, 0))):
            S.lock(1.692, s * th, (s * 1.1, -.55 + .3 * i, .0), L, .0180, .0075, SIDE, off=(.009, .013), flow=(s * (2.2 - i), fy, 0), flip=0, wave=3, lift=.35, grav=17, full=.5, root=.75)
    for i, th in enumerate(np.linspace(74, 286, 13)):
        x, y = az(th)
        S.lock(1.668, th, (x, y, -.4), .330 + .030 * cos(radians(th - 180)) + S.J(.012), .0265, .0095, BACK, off=(.010, .017), flip=2, wave=4, lift=.35, grav=20, full=.55, root=.75)
    for th in (110, 145, 180, 215, 250):
        x, y = az(th)
        S.lock(1.690, th, (x, y, -.4), .180, .0290, .0085, off=(.014, .018), lift=.12, grav=20, full=.5, root=.8)
    return P + S.P


def wavy():
    """to the shoulders, in waves, swept to one side"""
    P = [shell('cap', NORM, lambda d, u: .012 + .009 * u)]
    S = Set(14)
    fringe(S, SWEPT, 1.05)
    for i, th in enumerate(np.linspace(56, 304, 14)):
        x, y = az(th)
        S.lock(1.666, th, (x, y, -.3), .235 + S.J(.018), .0250, .0110, BACK if 105 < th < 255 else SIDE, off=(.013, .028), flip=24, wave=22, lift=.4, grav=16, full=.55, root=.75, seg=24)
    for i, th in enumerate(np.linspace(80, 280, 7)):
        x, y = az(th)
        S.lock(1.690, th, (x, y, -.4), .150 + S.J(.015), .0270, .0095, off=(.020, .026), flip=6, wave=16, lift=.12, grav=20, full=.5, root=.8, seg=22)
    return P + S.P


def _tie(at, ax, r, mat='trim'):
    b = Part('tie', 'Hair', mat, 'A', 1.)
    a = unit(np.asarray(ax, float))
    surface(b, Loft([at - a * .006, at + a * .006], [(r, r)] * 2, 2., x=np.cross(a, v3(.3, .5, .9))), 1, 12, cap0=.003, cap1=.003)
    skin(b, None, 'head')
    return b


def ponytail():
    P = [shell('cap', NORM, lambda d, u: .0070 + .007 * u, to=v3(0, .116, 1.640), nv=58)]
    S = Set(15)
    to = v3(0, .116, 1.640)
    for i in range(7):
        a = i / 7 * TAU
        S.free(path(to + v3(cos(a) * .008, .004, sin(a) * .008), (cos(a) * .45, 1, .35 + .3 * sin(a)), .270 + S.J(.02), off=(.020, .030), flip=8, wave=7, grav=16, seed=i), .0190, .0110, BACK, 0., .5, .7, 6, 18)
    for s in (1, -1):
        S.lock(1.655, 50 * s, (s * .9, -.1, -.8), .135, .0085, .0050, SIDE, off=(.009, .012), flow=(-s * .4, -.3, 0), wave=7, lift=.4, grav=16)
    fringe(S, [(24, .098, .5, .0125, 4), (4, .092, -.3, .0140, -2), (-16, .102, -.6, .0130, -4)])
    return P + S.P + [_tie(to + v3(0, .006, .001), (0, 1, .2), .0165)]


def bun():
    P = [shell('cap', NORM, lambda d, u: .0070 + .007 * u, to=v3(0, .104, 1.602), nv=58)]
    S = Set(16)
    to = v3(0, .104, 1.602)
    k = Part('bun', 'Hair', 'hair', 'A', 1.)
    o = to + v3(0, .022, 0)
    ax = unit(v3(0, 1, .05))
    surface(k, Disp(Loft([o - ax * .026, o - ax * .012, o + ax * .010, o + ax * .026], [(.026, .026), (.043, .043), (.040, .040), (.016, .016)], 2., x=(1, 0, 0)), lambda u, v: .0035 * np.sin(v * TAU * 2 + u * 12)), 8, 18, cap0=.003, cap1=.006)
    skin(k, None, 'head')
    pin = Part('pin', 'Hair', 'trim', 'A', 1.)
    surface(pin, Loft([o + v3(-.062, .004, .030), o + v3(.062, .004, -.022)], [(.0024, .0024), (.0032, .0032)], 2., x=(0, 1, 0)), 1, 6, cap0=.004, cap1=.004)
    skin(pin, None, 'head')
    for s in (1, -1):
        S.lock(1.660, 46 * s, (s, -.15, -.7), .118, .0100, .0055, off=(.009, .011), flow=(-s * .5, -.3, 0), wave=6, lift=.4, grav=16)
    return P + S.P + [k, pin]


def braids():
    """two plaits over the shoulders"""
    P = [shell('cap', NORM, lambda d, u: .0070 + .006 * u, ridges=1.2)]
    S = Set(17)
    fringe(S, BLUNT, .97)
    for s in (1, -1):
        to = v3(s * .070, .058, 1.545)
        c = Crv([to, to + v3(s * .012, -.018, -.050), to + v3(s * .012, -.062, -.105), to + v3(s * .002, -.090, -.180), to + v3(-s * .004, -.098, -.250)])
        p = Part('plait', 'Hair', 'hair', 'A', 1.)
        L_ = Loft(c(np.linspace(0, 1, 9)), [(.0210, .0200), (.0185, .0170)] + [(.0150, .0135)] * 5 + [(.0125, .0115), (.0060, .0060)], 2., x=(1, 0, 0))
        surface(p, Disp(L_, lambda u, v: .0042 * np.abs(np.sin(u * pi * 8.5 + (np.abs(((v * 2) % 1) - .5) * 2.4))) - .002), 0, 10, us=np.linspace(0, 1, 35), cap0=.004, cap1=.004)
        skin_u(p, [(0, 'head'), (.25, 'neck_01'), (.55, 'spine_03'), (1, 'spine_03')])
        P += [p, _tie(c(np.array([.92]))[0], (0, -.1, -1), .0145)]
    return P + S.P


# ---------------------------------------------------------------------------------------------- headgear, with the hair that shows beneath it
def _under(S, long=False):
    for s in (1, -1):
        S.lock(1.628, 58 * s, (s * .4, -.12, -1), .085 if not long else .16, .0125, .0060, None if not long else SIDE, off=(.005, .008), lift=.2, grav=17, wave=5)
        S.lock(1.616, 68 * s, (s * .4, .02, -1), .060 if not long else .15, .0150, .0060, None if not long else SIDE, off=(.005, .008), lift=.2, grav=17, wave=5)


def turban():
    """a long cloth wound round the head, one end hanging behind"""
    P = [shell('cap', LINE(1.648, 1.647, 1.638, 1.622, 1.602, 1.580, 1.584, 1.570, 1.534, 1.524), lambda d, u: .005 + 0 * u)]
    S = Set(21)
    _under(S)
    C_ = [(0, .004, 1.610), (0, .005, 1.632), (0, .008, 1.660), (0, .012, 1.688), (0, .016, 1.712), (0, .018, 1.726)]
    R_ = [(.086, .086, .106, .106), (.099, .099, .119, .118), (.102, .102, .120, .122), (.088, .088, .102, .108), (.056, .056, .064, .070), (.020, .020, .022, .026)]
    tilt = lambda p: p + np.stack([0 * p[..., 0], 0 * p[..., 0], -.20 * (p[..., 1] - .005)], -1)

    def wraps(u, v):
        a = v * TAU
        q = u * 5.2 + .55 * np.sin(a) + .30 * np.sin(2 * a + 1)
        w = np.abs((q % 1) - .5) * 2
        return -.0105 * w ** 2.2 + .0035 + .0020 * np.sin(a * 5 + u * 9)
    B_ = Loft(C_, R_, 2.05, x=(1, 0, 0), y=(0, -1, 0))

    class Tilted(Surf):
        sgn = B_.sgn
        P = lambda self, u, v: tilt(D_.P(u, v))
        N = Disp.N
    D_ = Disp(B_, wraps)
    p = Part('turban', 'Hair', 'acc', 'A', 1.)
    surface(p, Tilted(), 0, 44, us=np.linspace(0, 1, 27), cap1=.004, cap0=-1)
    skin(p, None, 'head')
    j = Part('jewel', 'Hair', 'gold', 'A', 1.)
    surface(j, Loft([v3(0, -.118, 1.6665), v3(0, -.128, 1.6690), v3(0, -.1335, 1.6700)], [(.0085, .0105), (.0080, .0100), (.0030, .0040)], 2., x=(1, 0, 0)), 3, 10, cap1=.002)
    skin(j, None, 'head')
    import av_body as B
    q = [(.020, .118, 1.610), (.026, .134, 1.580), (.030, .140, 1.520), (.034, .150, 1.450), (.036, .160, 1.380)]
    t = Part('turban_tail', 'Hair', 'acc', 'A', 1.)
    panel(t, B.fix_out(B.Strip(q, [.016, .024, .030, .034, .036], (1, .1, 0), 2., .007), (0, 0, 1.5)), 12, 6, t=.004, hem=.001)
    skin_u(t, [(0, 'head'), (.35, 'head'), (.7, 'hair_bc1'), (1, 'hair_bc2')])
    return P + S.P + [p, j, t]


def headscarf():
    """a cloth over the hair, wound round the throat"""
    S = Set(22)
    ang = lambda v: (v - .5) * radians(286) + pi

    class Hood(Surf):
        """from the edge that frames the face, over the head, down onto the shoulders"""
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            th = v * TAU                                                       # 0 at the crown in front, round the face
            fx, fz = np.where(np.cos(th) > 0, .0815 + .0075 * np.cos(th), .0815) * np.sin(th), np.where(np.cos(th) > 0, 1.590 + .070 * np.cos(th), 1.590 + .122 * np.cos(th))
            fy = np.where(np.cos(th) > 0, -.070 - .026 * np.cos(th), -.070 + .004 * np.cos(th))
            F_ = np.stack([fx, fy, fz], -1)
            bx, bz = .098 * np.sin(th), 1.600 + np.where(np.cos(th) > 0, .114, .135) * np.cos(th)
            M_ = np.stack([bx, np.full(u.shape, .012), bz], -1)
            E_ = np.stack([.080 * np.sin(th), np.full(u.shape, .098), 1.596 + np.where(np.cos(th) > 0, .078, .100) * np.cos(th)], -1)
            Z_ = np.stack([.012 * np.sin(th), np.full(u.shape, .126), 1.590 + .012 * np.cos(th)], -1)
            w = [np.maximum(0, 1 - np.abs(u * 3 - k)) for k in range(4)]
            k_ = np.clip(u, 0, 1) * 3
            i = np.minimum(np.floor(k_), 2)
            f = k_ - i
            Q_ = [F_, M_, E_, Z_]
            G = lambda j: sum(np.where((j == n)[..., None], Q_[n], 0) for n in range(4))
            a, b = G(i), G(i + 1)
            m0, m1 = (G(np.minimum(i + 1, 3)) - G(np.maximum(i - 1, 0))) / 2, (G(np.minimum(i + 2, 3)) - G(i)) / 2
            f = f[..., None]
            p = a * (2 * f ** 3 - 3 * f ** 2 + 1) + m0 * (f ** 3 - 2 * f ** 2 + f) + b * (-2 * f ** 3 + 3 * f ** 2) + m1 * (f ** 3 - f ** 2)
            n = unit((p - C0) / E0 ** 2)
            return p + n * (.0028 * np.sin(th * 7 + u * 6) * sm(.1, .5, u) * sm(1, .8, u) + .003)[..., None]
        N = Disp.N
    p = Part('hood', 'Hair', 'acc', 'A', 1.)
    us, vs = np.array([-.045, 0, .06, .14, .23, .32, .42, .52, .62, .72, .82, .91, 1.]), np.linspace(0, 1, 35)
    H_ = Hood()
    g = H_.P(*np.meshgrid(np.maximum(us, 0), vs[:-1], indexing='ij'))
    g[0] = g[1] + (C0 + v3(0, -.02, -.01) - g[1]) * .10                     # the edge turned in
    p.grid(g, us, vs, True)
    p.done()
    c = p.V[p.F].mean(1) - C0
    if np.sum(c * np.cross(p.V[p.F[:, 2]] - p.V[p.F[:, 0]], p.V[p.F[:, 3]] - p.V[p.F[:, 1]])) < 0:
        p.F, p.C, p.U = p.F[:, ::-1].copy(), p.C[:, ::-1].copy(), p.U[:, ::-1].copy()
    p.fixed = True
    z = p.V[:, 2]
    k = sm(1.500, 1.460, z)
    p.W = dict(head=1 - .6 * k, neck_01=.6 * k)
    out(S.P + [p])
    # the winding at the throat is modelled at the body's size
    import av_body as B
    R_ = []
    for nm, rx, rf, rb, zf, zb, r, sd in (('wind1', .074, .070, .074, 1.432, 1.462, (.022, .030), 1.3), ('wind2', .092, .092, .088, 1.402, 1.436, (.024, .028), 4.1)):
        a = np.linspace(0, TAU, 14) + pi
        c_, s_ = np.cos(a), np.sin(a)
        pts = np.stack([s_ * rx, .016 - np.where(c_ > 0, c_ * rf, c_ * rb), zf + (zb - zf) * (1 - c_) / 2], 1)
        q = Part(nm, 'Hair', 'acc', 'A', 1.)
        surface(q, B.Roll(pts, [r] * 14, sd), 30, 12)
        B.skin_ring(q)
        q.sized = True
        R_.append(q)
    return S.P + [p] + R_


def cap_():
    """a workman's cap with a short peak"""
    P = [shell('cap', CROP, lambda d, u: .006 + 0 * u, ridges=1.8)]
    S = Set(23)
    _under(S)
    B_ = Loft([(0, .002, 1.628), (0, .002, 1.652), (0, .006, 1.668), (0, .012, 1.690), (0, .014, 1.712), (0, .012, 1.722)],
              [(.0935, .0935, .1130, .1120), (.0945, .0945, .1140, .1130), (.1100, .1100, .1290, .1270), (.1120, .1120, .1260, .1300), (.0860, .0860, .0960, .1020), (.0200, .0200, .0220, .0220)], 2.1, x=(1, 0, 0), y=(0, -1, 0))
    c = Part('crown', 'Hair', 'acc', 'A', 1.)
    surface(c, Disp(B_, lambda u, v: .0022 * np.abs(np.sin(v * TAU * 4)) ** .5 * sm(.35, .5, u) - .0012), 0, 32, us=[0, .10, .2, .27, .34, .42, .52, .62, .72, .82, .92, 1.], cap1=.003, cap0=-1)
    skin(c, None, 'head')
    b = Part('band', 'Hair', 'leather', 'A', 1.)
    ring_band(b, B_, .03, .17, 1, 32, .0026)
    skin(b, None, 'head')

    class Peak(Surf):
        sgn = 1

        def P(self, u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            a = (v - .5) * radians(128)
            r = 1 + u * .50 * np.cos(a * 1.25)
            return np.stack([np.sin(a) * .0960 * (1 + u * .10), -np.cos(a) * .1150 * r, 1.6345 - .020 * u * np.cos(a) - .012 * np.sin(a) ** 2 * (1 - u)], -1)
        N = Disp.N
    k = Part('peak', 'Hair', 'leather', 'A', 1.)
    import av_body as B
    panel(k, B.fix_out(Peak(), (0, -.10, 1.5)), 4, 14, t=.0035, hem=.0008)
    skin(k, None, 'head')
    return P + S.P + [c, b, k]


def sunhat():
    """a wide straw cone against the noon sun"""
    P = [shell('cap', NORM, lambda d, u: .007 + 0 * u)]
    S = Set(24)
    _under(S, True)
    for th in (120, 150, 180, 210, 240):
        x, y = az(th)
        S.lock(1.625, th, (x, y, -.8), .150, .0240, .0085, BACK, off=(.008, .014), flip=10, wave=8, lift=.25, grav=17)
    B_ = Loft([(0, -.004, 1.628), (0, -.002, 1.640), (0, 0, 1.658), (0, .004, 1.684), (0, .008, 1.714), (0, .010, 1.744), (0, .010, 1.756)], [(.262, .262), (.232, .232), (.176, .176), (.118, .118), (.078, .078), (.034, .034), (.010, .010)], 2., x=(1, 0, 0), y=(0, -1, 0))
    c = Part('straw', 'Hair', 'paper', 'A', 1.)
    surface(c, Disp(B_, lambda u, v: .0020 * np.abs(np.sin(u * pi * 9)) + .0035 * np.sin(v * TAU * 3 + 1) * sm(.4, 0, u)), 0, 40, us=np.linspace(0, 1, 20), cap1=.004)
    lining = Loft([(0, -.004, 1.6275), (0, -.002, 1.6370), (0, 0, 1.652), (0, .004, 1.672), (0, .006, 1.690)], [(.262, .262), (.230, .230), (.172, .172), (.108, .108), (.030, .030)], 2., x=(1, 0, 0), y=(0, -1, 0))
    l = Part('lining', 'Hair', 'paper', 'A', 1.)
    g = lining.P(*np.meshgrid(np.linspace(0, 1, 6), np.linspace(0, 1, 41)[:-1], indexing='ij'))
    l.grid(g, np.linspace(0, 1, 6), np.linspace(0, 1, 41), True)
    l.done()
    if np.sum(np.cross(l.V[l.F[:, 2]] - l.V[l.F[:, 0]], l.V[l.F[:, 3]] - l.V[l.F[:, 1]])[:, 2]) > 0:
        l.F, l.C, l.U = l.F[:, ::-1].copy(), l.C[:, ::-1].copy(), l.U[:, ::-1].copy()
    l.fixed = True
    b = Part('band', 'Hair', 'acc', 'A', 1.)
    ring_band(b, B_, .56, .66, 1, 30, .0030)
    for q in (c, l, b):
        skin(q, None, 'head')
    return P + S.P + [c, l, b]


def hood():
    """a close felt cap with ear flaps and goggles pushed up on it, as the haulers wear"""
    P = [shell('cap', CROP, lambda d, u: .005 + 0 * u)]
    S = Set(25)
    fringe(S, [(20, .075, .5, .0150, 4), (-2, .072, -.4, .0165, -3), (-22, .080, -.7, .0150, -5)], z=1.678)
    f = shell('felt', LINE(1.6540, 1.6500, 1.6330, 1.6040, 1.5480, 1.5080, 1.5000, 1.5020, 1.5080, 1.5080), lambda d, u: .0145 + .004 * u, mat='leather', nv=40)
    G = [A.goggles()]
    for q in G:
        q.done()
        m = q.M.astype('<U16')
        q.M = np.where(np.isin(m, ['lens', 'amber', 'visor']), 'glass', np.where(np.isin(m, ['steel', 'bronze', 'chrome', 'frame', 'dark']), 'metal', 'dark'))
        q.mat = q.M[0]
    return P + S.P + [f], G


STYLES = dict(crop=crop, sidepart=sidepart, spiky=spiky, swept=swept, curls=curls, ringlets=ringlets, topknot=topknot, bald=bald, pixie=pixie, bob=bob, long=long_, wavy=wavy, ponytail=ponytail, bun=bun, braids=braids,
              turban=turban, headscarf=headscarf, cap=cap_, sunhat=sunhat, hauler=hood)


def build(name):
    r = STYLES[name]()
    if isinstance(r, tuple):
        a, g = r
        return out(a) + out(g)
    return out(r)
