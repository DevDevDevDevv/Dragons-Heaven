"""Avocet, the courier: head.
An anime head in the manner of late-1980s cel animation. One smooth skull without sockets; the features are thin cards that lie on
the face, the way a cel painter lays them on a drawing: eye whites, irises that slide, lids that close, lashes, brows, the mouth."""
from ck import *

HS = 1.10                                   # the head is drawn at this size on the board, then enlarged about the top of the neck
PIV = v3(0, .012, 1.455)


def fit(P, k=None):
    """from the drawing board to its final size"""
    P = np.asarray(P, float)
    return PIV + (P - PIV) * (HS if k is None else np.asarray(k)[..., None])


def board(P):
    return PIV + (np.asarray(P, float) - PIV) / HS


EZ = 1.5630                                 # height of the eyes
NZ = 1.5355                                 # tip of the nose
MZ = 1.5110                                 # line of the mouth
# profile rings from the throat to the crown: front (y, z), side (x, y, z), back (y, z), roundness of the front and of the back
RINGS = [
    # under the jaw the rings step inwards and stay level: seen from the front they hide behind the jaw, which gives the face
    # a closed outline, round cheeks running into a small chin, with the neck set back beneath it
    ((-.0210, 1.4390), (.0300, .012, 1.4520), (.046, 1.456), 2.0, 2.0),          # ends inside the neck
    ((-.0340, 1.4690), (.0365, .010, 1.4780), (.056, 1.474), 2.0, 2.0),          # top of the throat
    ((-.0520, 1.4715), (.0415, .008, 1.4950), (.063, 1.492), 2.0, 2.0),
    ((-.0690, 1.4735), (.0490, .006, 1.5080), (.071, 1.510), 2.05, 2.0),
    ((-.0818, 1.4750), (.0575, .003, 1.5180), (.078, 1.526), 2.1, 2.0),          # chin and the line of the jaw
    ((-.0856, 1.4855), (.0680, .001, 1.5300), (.085, 1.541), 2.25, 2.05),
    ((-.0868, 1.4975), (.0735, .000, 1.5410), (.090, 1.555), 2.45, 2.1),
    ((-.0886, MZ), (.0765, -.001, 1.5520), (.094, 1.567), 2.6, 2.2),             # mouth
    ((-.0914, 1.5260), (.0780, -.002, 1.5640), (.0975, 1.580), 2.75, 2.3),
    ((-.0935, 1.5445), (.0795, -.002, 1.5790), (.1005, 1.594), 2.85, 2.4),
    ((-.0945, 1.5650), (.0802, -.002, 1.5950), (.1020, 1.610), 2.8, 2.4),        # eyes
    ((-.0972, 1.5900), (.0804, -.002, 1.6115), (.1015, 1.626), 2.6, 2.25),       # brow
    ((-.0995, 1.6300), (.0790, -.001, 1.6380), (.0970, 1.648), 2.3, 2.15),
    ((-.0830, 1.6660), (.0690, .000, 1.6690), (.0810, 1.673), 2.1, 2.1),
    ((-.0520, 1.6905), (.0450, .001, 1.6915), (.0520, 1.6920), 2.0, 2.0),
    ((-.0200, 1.6995), (.0180, .001, 1.6998), (.0220, 1.6998), 2.0, 2.0),
    ((-.0010, 1.7010), (.0005, .001, 1.7010), (.0030, 1.7010), 2.0, 2.0),
]
_t = np.linspace(0, 1, len(RINGS))
_F, _S, _B = (Crv([r[k] for r in RINGS], _t) for k in range(3))
_nf, _nb = (Crv([r[k] for r in RINGS], _t, True) for k in (3, 4))
_tz = np.linspace(0, 1, 800)
_fz = np.maximum.accumulate(_F(_tz)[:, 1])
T_CHIN = 4 / (len(RINGS) - 1)
CEN = v3(0, .006, 1.570)


def t_of_z(z):
    return np.interp(z, _fz, _tz)


def base(t, th):
    """head without features. th = 0 at the front, +90 degrees on the left ear"""
    t, th = np.broadcast_arrays(np.asarray(t, float), np.asarray(th, float))
    F, S_, B = _F(t), _S(t), _B(t)
    c, s = np.cos(th), np.sin(th)
    n = np.where(c >= 0, _nf(t), _nb(t))
    side = np.abs(s) ** (2 / np.maximum(n, 1.9))
    e = np.where(c >= 0, .30 * np.clip(2.1 - n, 0, 1) + .02, .02)                  # blunts the ridge down the middle of a pointed chin
    g = (np.sqrt(side * side + e * e) - e) / (np.sqrt(1 + e * e) - e)
    k = np.maximum(1 - g ** n, 0) ** (1 / n)
    E = np.where((c >= 0)[..., None], F, B)
    return np.stack([S_[..., 0] * side * np.sign(s), S_[..., 1] + (E[..., 0] - S_[..., 1]) * k, S_[..., 2] + (E[..., 1] - S_[..., 2]) * k], -1)


def features(P):
    """what little relief a drawn face has: the point of a nose, full cheeks, a level plane for the eyes"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax = np.abs(x)
    f = sm(-.040, -.070, y)
    up = z >= NZ
    d = .0058 * gauss(ax, .0040 + .0030 * sm(NZ + .004, NZ - .004, z)) * np.where(up, np.exp(-(np.abs(z - NZ) / .0105) ** 1.5), np.exp(-((NZ - z) / .0042) ** 2))
    d = d - .0012 * gauss(ax - .038, .030) * gauss(z - EZ, .022)
    d = d + .0016 * gauss(ax - .047, .020) * gauss(z - 1.5270, .016)
    d = d + .0006 * gauss(ax, .0080) * gauss(z - (MZ - .0050), .0040)
    out = P.copy()
    out[..., 1] -= d * f
    out[..., 2] -= .0038 * gauss(ax, .0165) * sm(1.4950, 1.4770, z) * sm(-.045, -.075, y)      # the chin: a small soft point at the foot of a round face
    return out


MW = .0095                                  # half width of the mouth


def pose(P, m):
    """expressions as movements of the finished surface and of whatever lies on it: m = dict of amounts"""
    x, y, z = P[..., 0].copy(), P[..., 1].copy(), P[..., 2].copy()
    ax, z0, f = np.abs(x), P[..., 2], sm(-.035, -.065, P[..., 1])
    if m.get('open'):                       # the chin drops; the mouth itself is opened by its card
        k = m['open'] * f * sm(MZ - .0015, MZ - .0110, z0) * sm(.058, .026, ax)
        z, y = z - .0040 * k, y + .0012 * k
    if m.get('smile'):
        k = m['smile'] * f * gauss(z0 - MZ, .0090)
        c = np.where(ax < MW, (ax / MW) ** 2, np.exp(-((ax - MW) / .0100) ** 2))
        z = z + .0028 * k * c
        x = x + np.sign(x) * .0012 * k * np.clip(ax / MW, 0, 1) * np.exp(-(np.maximum(ax - MW, 0) / .012) ** 2)
        z = z + .0010 * m['smile'] * f * gauss(ax - .040, .016) * gauss(z0 - 1.5330, .0090)
    if m.get('brow'):                       # set brows: the inner ends come down and together
        k = m['brow'] * f * gauss(z0 - (EZ + .0385), .0085)
        z = z - .0042 * k * sm(.032, .014, ax) + .0008 * k * sm(.042, .058, ax)
        x = x - np.sign(x) * .0012 * k * sm(.032, .014, ax)
    return np.stack([x, y, z], -1)


def head(t, th, m=None):
    P = features(base(t, th))
    return pose(P, m) if m else P


def normal(t, th):
    e = 1e-4
    p, pt, ph = head(t, th), head(np.asarray(t) + e, th), head(t, np.asarray(th) + e)
    n = unit(np.cross((pt - p) / e, (ph - p) / e))
    return np.where((np.sum(n * (p - CEN), -1) < 0)[..., None], -n, n)


PROXY_C, PROXY_R = v3(0, .012, 1.560), v3(.086, .110, .120)


def shade_n(V, N):
    """anime shading: the front of the face takes the normals of a smooth egg, so light and shadow fall in clean shapes
    (as in cel-shaded games) instead of picking out the nose and the cheeks. V on the drawing board"""
    E = unit((V - PROXY_C) / PROXY_R ** 2)
    w = .92 * sm(-.030, -.070, V[..., 1]) * sm(1.470, 1.488, V[..., 2]) * sm(.076, .056, np.abs(V[..., 0])) * sm(-.62, -.18, N[..., 2])       # not under the jaw: that keeps its own shadow
    return unit(N * (1 - w[..., None]) + E * w[..., None])


class Fixed:
    """shading normals that were worked out when the part was made"""

    def __init__(self, N):
        self.N = np.asarray(N, float).reshape(-1, 3)

    def __call__(self, V, N):
        return self.N


# ------------------------------------------------------------------ drawing on the face
_GT, _GH = np.meshgrid(np.linspace(T_CHIN, t_of_z(1.630), 90), np.radians(np.linspace(-78, 78, 157)), indexing='ij')
_GP = head(_GT, _GH).reshape(-1, 3)
_GT, _GH = _GT.ravel(), _GH.ravel()
FRONT = (v3(0, 0, 0), v3(1, 0, 0), v3(0, 0, 1))


def solve(fr, a, b):
    """(t, th) of the face points that lie a sideways and b up from the origin of a drawing frame (origin, right, up)"""
    O, r, up = fr
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    sh = a.shape
    a, b = a.ravel(), b.ravel()
    A, B = (_GP - O) @ r, (_GP - O) @ up
    tt, hh = np.empty(len(a)), np.empty(len(a))
    for i in range(0, len(a), 400):
        j = np.argmin((A[None] - a[i:i + 400, None]) ** 2 + (B[None] - b[i:i + 400, None]) ** 2, axis=1)
        tt[i:i + 400], hh[i:i + 400] = _GT[j], _GH[j]
    e = 1e-4
    for _ in range(8):
        p, pt, ph = head(tt, hh), head(tt + e, hh), head(tt, hh + e)
        j11, j12, j21, j22 = (pt - p) @ r / e, (ph - p) @ r / e, (pt - p) @ up / e, (ph - p) @ up / e
        f1, f2 = a - (p - O) @ r, b - (p - O) @ up
        det = j11 * j22 - j12 * j21
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        tt = tt + np.clip((f1 * j22 - f2 * j12) / det, -.02, .02)
        hh = hh + np.clip((j11 * f2 - j21 * f1) / det, -.06, .06)
    return tt.reshape(sh), hh.reshape(sh)


def on_face(fr, a, b, h=0., m=None):
    """the face at (a, b) of a drawing frame, lifted h off the skin: points and shading normals"""
    tt, hh = solve(fr, a, b)
    N = normal(tt, hh)
    return head(tt, hh, m) + N * (np.zeros(tt.shape) + h)[..., None], shade_n(head(tt, hh), N)


def card(name, mat, dens, P, N, A, B, closed=False):
    """a thin sheet lying on the face. P, N (nu, nv, 3) points and shading normals; A, B (nu, nv) its place on the drawing in metres"""
    p = Part(name, 'Head', mat, 'A', dens)
    nu, nv = P.shape[:2]
    b = p.verts(P)
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if closed else nv - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    j1 = (j + 1) % nv
    q = [(i, j), (i + 1, j), (i + 1, j1), (i, j1)]
    Pc = np.concatenate([P, P[:, :1]], 1) if closed else P
    if np.sum(np.cross(Pc[1:, :-1] - Pc[:-1, :-1], Pc[:-1, 1:] - Pc[:-1, :-1]) * N[:-1, :Pc.shape[1] - 1]) < 0:
        q = q[::-1]                                                         # wound so that the sheet looks out of the face
    F = b + np.stack([a_ * nv + c for a_, c in q], 1)
    D = np.stack([A, B], -1).reshape(-1, 2)[F - b]
    p.faces(F, D, D / .1 + .5)
    p.done()
    p.proxy, p.fixed = Fixed(N), True
    return p


def disc(n):
    """a square grid bent into a round one: radius 0..1 and bearing of every point"""
    g = np.linspace(-1, 1, 2 * (n // 2) + 1)
    p, q = np.meshgrid(g, g, indexing='ij')
    wide = np.abs(p) >= np.abs(q)
    r = np.where(wide, p, q)
    ph = np.where(wide, (pi / 4) * q / np.where(p == 0, 1, p), pi / 2 - (pi / 4) * p / np.where(q == 0, 1, q))
    x, y = r * np.cos(ph), r * np.sin(ph)
    return np.hypot(x, y), np.arctan2(y, x)


# ------------------------------------------------------------------ the eye, drawn in its own frame: a outwards from the nose, b up
EC = .0385                                  # centre of the left eye
EW, ET, EB, TILT = .0222, .0238, .0182, .0012   # half width, height above and below the corner line, how much the outer corner is raised
PSI = radians(12)                           # the drawing of each eye is turned this far outwards
IA, IB, IRX, IRZ = -.0006, .0030, .0142, .0205  # iris: centre and half axes
LOOK_A, LOOK_B = .0026, .0012               # how far the iris travels to look fully sideways, and fully up or down


def _frame():
    t, h = solve(FRONT, EC, EZ)
    return head(t, h), v3(cos(PSI), sin(PSI), 0), v3(0, 0, 1)


EYE_F = _frame()
EYE = fit(EYE_F[0] + v3(-sin(PSI), cos(PSI), 0) * .15)       # the pivot the iris swings about: far behind, so that it slides


def eye_line(ph):
    """(a, b) on the edge of the eye: 0 at the outer corner, 90 degrees on top, 180 at the nose"""
    c, s = np.cos(ph), np.sin(ph)
    a = EW * np.sign(c) * np.abs(c) ** .85
    top = ET * np.abs(s) ** .70 * (1 - .10 * c)
    low = -EB * np.abs(s) ** .80 * (1 + .06 * c)
    return a, np.where(s >= 0, top, low) + TILT * c


def _ph(a, up):
    c = np.sign(a) * np.clip(np.abs(a) / EW, 0, 1) ** (1 / .85)
    return np.arccos(c) * (1 if up else -1)


def lid_top(a):
    return eye_line(_ph(np.asarray(a, float), True))[1]


def lid_low(a):
    return eye_line(_ph(np.asarray(a, float), False))[1]


def lid_shut(a):
    """the line the shut eye draws: the lower edge of the eye, but its two steep ends are cut off so that the line runs out level instead of turning up"""
    a = np.clip(np.asarray(a, float), -EW, EW)
    return np.minimum(lid_low(a), -EB * (.42 + .68 * (1 - (a / EW) ** 2)) + TILT * a / EW)


def lid_drop(a, ph=None):
    """how far the edge of the lid travels at a when the eye shuts: the upper lid down onto the closed line, and the corners of the lower lid down to its ends"""
    a = np.clip(np.asarray(a, float), -EW, EW)
    up = lid_shut(a) - .0003 - lid_top(a)
    return up if ph is None else np.where(np.sin(ph) > 1e-9, up, lid_shut(a) - lid_low(a))


def eye_white():
    r, ph = disc(n_(8))
    a, b = eye_line(ph)
    a, b = a * r * 1.12, b * r * 1.12
    P, N = on_face(EYE_F, a, b, .00020)
    return card('eyew_l', 'eye', 5., P, N, a, b)


def iris():
    r, ph = disc(n_(8))
    a, b = IA + r * IRX * np.cos(ph), IB + r * IRZ * np.sin(ph)
    P, N = on_face(EYE_F, a, b, .00045)
    p = card('iris_l', 'eye', 9., P, N, a, b)
    # The gaze: the iris is laid on the face anew a little to each side, so it keeps its height over the white of the eye wherever she looks.
    # Turning it with a bone cannot do that. The face is not round under the eye, and a turned iris sank up to a millimetre, under the white.
    # look_l and look_r are named for the way SHE looks (her left is +x), so the left eye's iris goes outwards for look_l.
    for name, da, db in (('look_l', LOOK_A, 0.), ('look_r', -LOOK_A, 0.), ('look_u', 0., LOOK_B), ('look_d', 0., -LOOK_B)):
        p.morph[name] = on_face(EYE_F, a + da, b + db, .00045)[0].reshape(-1, 3)
    return p


LID_F = np.array([0, .16, .32, .48, .64, .80, .88, .96, 1.04, 1.12, 1.26, 1.44, 1.66, 1.90])           # rows of the lid, from the edge of the eye outwards
LID_H = np.array([.00085] * 9 + [.00078, .00062, .00040, .00018, .00002])    # high over the eye so that the shut lid clears it, then sinking gently into the skin so that no rim shows
# how much of the lid's travel each row takes. The band up to .80 carries the drawn fold and comes down whole, so the fold stays a clean line over the shut eye.
# Above it the travel is shared out over several rows: one long quad would cut straight across the curve of the face and let the eye show through.
LID_K = np.array([1., 1., 1., 1., 1., 1., .8, .6, .4, .2, 0., 0., 0., 0.])


def lid_m(ph):
    """how far one row of the lid ring lies from the edge of the eye at bearing ph"""
    return .0046 + .0040 * np.maximum(np.sin(ph), 0) ** 1.5


_LT = np.linspace(0, TAU, 1441)


def lid_ring(a, b):
    """a point of the eye's drawing in the lid's own terms: its bearing round the eye, and its row (0 on the edge of the eye, as in LID_F)"""
    e = eye_line(_LT)
    ang = np.unwrap(np.arctan2(e[1], e[0]))
    ph = np.interp((np.arctan2(b, a) - ang[0]) % TAU + ang[0], ang, _LT)
    return ph, (np.hypot(a, b) - np.hypot(*eye_line(ph))) / lid_m(ph)


def lid():
    """the skin round the eye as a ring: its inner edge is the outline of the eye, and the upper half comes down to shut it"""
    n = n_(40, 8)
    ph = np.linspace(0, TAU, n, endpoint=False)
    a0, b0 = eye_line(ph)
    L = np.hypot(a0, b0)
    M = lid_m(ph)
    a = a0[None] * (1 + LID_F[:, None] * (M / L)[None])
    b = b0[None] * (1 + LID_F[:, None] * (M / L)[None])
    h = np.repeat(LID_H[:, None], n, 1)
    P, N = on_face(EYE_F, a, b, h)
    p = card('lid_l', 'skin', 5., P, N, a, b, True)
    shut = on_face(EYE_F, a, b + lid_drop(a0, ph)[None] * LID_K[:, None], h)[0]
    return p, shut.reshape(-1, 3)


LASH_H = .00105


def lash():
    """the heavy upper line of the eye, drawn as a flat band that lies on the lid, with three lashes at the outer end"""
    out = []
    n = n_(22)
    ph = np.radians(np.linspace(172, -12, n + 1))
    a0, b0 = eye_line(ph)
    L = np.hypot(a0, b0)
    T_ = np.interp(np.degrees(ph), [-12, 0, 20, 50, 90, 130, 155, 172], [.0002, .0020, .0038, .0044, .0040, .0030, .0016, .0002])
    rows = np.array([-.0006, .35, 1.])                                     # from just inside the edge of the eye to the top of the band
    k = np.where(rows[:, None] < 0, rows[:, None] / L[None], rows[:, None] * (T_ / L)[None])
    a, b = a0[None] * (1 + k), b0[None] * (1 + k)
    dz = lid_drop(a0, ph)
    out.append((a, b, a, b + dz[None]))
    for d0, ln, lean in ((9, .0058, 22), (25, .0068, 28), (43, .0050, 34)):
        f = radians(d0)
        e = np.array(eye_line(np.array([f, f + .02])))
        base_ = e[:, 0] * (1 + float(np.interp(d0, [0, 20, 50], [.0020, .0038, .0044])) * .7 / np.hypot(*e[:, 0]))
        tang = unit(np.append(e[:, 1] - e[:, 0], 0))[:2]
        dr = unit(np.append(e[:, 0], 0))[:2]
        dr = np.array([dr[0] * cos(radians(lean)) - dr[1] * sin(radians(lean)), dr[0] * sin(radians(lean)) + dr[1] * cos(radians(lean))])
        s = np.linspace(0, 1, n_(3) + 1)
        w = .00125 * (1 - s) ** 1.2 + .00006
        ab = []
        for shut in (0, 1):
            # open, the lashes sweep up and out; shut, they ride down with the lid and hang out and down from the closed line
            d_ = unit(np.array([dr[0] + .35, -.55 * abs(dr[1]) - .30, 0]))[:2] if shut else dr
            o_ = base_ + np.array([0, float(lid_drop(np.array([e[0, 0]]), np.array([f]))[0]) * shut])
            c = o_[None] + d_[None] * (s * ln * (.8 if shut else 1.))[:, None] + np.array([0, -.0005 if shut else .0006])[None] * (s ** 2)[:, None]
            t_ = np.array([-d_[1], d_[0]]) if shut else tang
            if t_ @ tang < 0:
                t_ = -t_
            ab += [np.stack([c[:, 0] - t_[0] * w, c[:, 0] + t_[0] * w], 1), np.stack([c[:, 1] - t_[1] * w, c[:, 1] + t_[1] * w], 1)]
        out.append(tuple(ab))
    P = []
    for i, (a, b, a1, b1) in enumerate(out):
        Q, N = on_face(EYE_F, a, b, LASH_H)
        q = card('lash_l', 'lash', 2., Q, N, a, b)
        q.morph['blink'] = on_face(EYE_F, a1, b1, LASH_H)[0].reshape(-1, 3)
        P.append(q)
    return join(P, 'lash_l', 'lash', 2.)


def join(parts, name, mat, dens):
    """several sheets as one part with a chart each"""
    p = Part(name, 'Head', mat, 'A', dens)
    N, M = [], {}
    for q in parts:
        b = p.verts(q.V)
        p.faces(q.F + b, q.C, q.U)
        N.append(q.proxy.N)
        for k, v in q.morph.items():
            M.setdefault(k, []).append(v)
    p.done()
    p.proxy, p.fixed = Fixed(np.concatenate(N)), True
    p.morph = {k: np.concatenate(v) for k, v in M.items()}
    return p


BROW = Crv([(-.0200, .0350), (-.0085, .0394), (.0085, .0406), (.0260, .0362)])


def brow():
    """thin, high and tapered, as they were drawn"""
    s = np.linspace(0, 1, n_(10) + 1)
    c = BROW(s)
    t = unit(np.concatenate([np.gradient(c, axis=0), np.zeros((len(s), 1))], 1))[:, :2]
    w = np.interp(s, [0, .08, .30, .70, 1.], [.00070, .00115, .00110, .00070, .00008])
    a = np.stack([c[:, 0] + t[:, 1] * w, c[:, 0] - t[:, 1] * w], 1)
    b = np.stack([c[:, 1] - t[:, 0] * w, c[:, 1] + t[:, 0] * w], 1)
    P, N = on_face(EYE_F, a, b, .00040)
    return card('brow_l', 'brow', 2., P, N, a, b)


MOUTH_S = np.array([0, .14, .5, .86, 1.])     # rows of the mouth from the upper edge to the lower


def mouth(op=0.):
    """the mouth is a drawn line: a sliver of ink that opens into a small dark shape"""
    x = MW * np.linspace(-1, 1, n_(10) + 1)
    e = np.sqrt(np.maximum(1 - (x / MW) ** 2, .0016))
    top, bot = .00045 * e, -.00045 * e - op * .0085 * e ** 1.3
    d = (.00030 if op else .00043) * e                   # shut, the dark rim is all there is to see: one solid line
    z = np.stack([top, top - d, (top + bot) / 2, bot + d, bot])
    X = np.repeat(x[None], 5, 0)
    P, N = on_face(FRONT, X, MZ + z, .00040)
    if op:
        return P.reshape(-1, 3)
    p = card('mouth', 'mouth', 4., P, N, X, np.repeat(MOUTH_S[:, None] * .005, len(x), 1))
    p.U = np.stack([p.C[..., 0] / (2 * MW) + .5, p.C[..., 1] / .005], -1)
    return p


# ------------------------------------------------------------------ skin
TH = np.radians([0, 2.2, 4.6, 7.4, 11, 15, 19.5, 24.5, 30, 36, 42.5, 49.5, 57, 65, 74, 84, 95, 107, 120, 134, 149, 164.5, 180])
TH = np.concatenate([-TH[:0:-1], TH])                                  # seam at the back
ZR = [1.4775, 1.4800, 1.4825, 1.4855, 1.4915, 1.4975, 1.5035, 1.5080, MZ, 1.5140, 1.5185, 1.5235,
      1.5285, 1.5325, NZ, 1.5385, 1.5430, 1.5500, 1.5570, 1.5640, 1.5710, 1.5780, 1.5850, 1.5920, 1.6000, 1.6100, 1.6220, 1.6360, 1.6500, 1.6620]
TR = np.unique(np.round(np.concatenate([np.linspace(0, T_CHIN, 13), [T_CHIN - .006, T_CHIN + .004], t_of_z(np.array(ZR)), [.885, .915, .945, .975, 1.]]), 5))
CX = .074                                                                # chart: metres per radian


def prof_y(t):
    q = np.linspace(0, 1, 300)
    p = head(q, np.zeros(300))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return np.interp(t, q, L)


def face():
    tr, th = refine(TR), refine(TH)
    p = Part('face', 'Head', 'skin', 'A', 2.8)
    t, h = np.meshgrid(tr, th[:-1], indexing='ij')
    p.grid(head(t, h), tr, th / TAU + .5, True, x=prof_y(tr), y=th * CX)
    p.done()
    p.proxy = lambda V, N: shade_n(board(V), N)
    return p


def ear(s):
    p = Part('ear_' + ('l' if s > 0 else 'r'), 'Head', 'skin', 'A', 1.6)
    na = n_(22)
    a = np.linspace(0, TAU, na + 1)[:-1]
    # outline in the ear's own plane: x forward, y up
    R_ = .0165 + .0080 * np.maximum(np.sin(a), 0) ** 1.5 + .0030 * gauss(((a - radians(150) + pi) % TAU) - pi, .7) + .0060 * np.maximum(-np.sin(a), 0) ** 3
    ex, ez = R_ * np.cos(a) * .74, R_ * np.sin(a)
    r = np.array([0, .22, .45, .62, .76, .88, .97, 1.0, .90, .72]) if RES < 2 else np.interp(np.linspace(0, 9, 37), np.arange(10), [0, .22, .45, .62, .76, .88, .97, 1.0, .90, .72])
    h = np.interp(np.linspace(0, 9, len(r)), np.arange(10), [-.0010, -.0006, .0026, .0062, .0056, .0078, .0098, .0078, .0025, -.0035])
    front = gauss(((a + pi) % TAU) - pi, .55)                          # the rim dies away where the ear meets the cheek
    P = []
    for rr, hh in zip(r, h):
        bump = hh * (1 - .55 * front * (rr > .7))
        P.append(np.stack([ex * rr + .0035 * (1 - min(rr, 1)), ez * rr - .0035 * (1 - min(rr, 1)), bump], 1))
    P = np.stack(P)
    nz = unit(v3(1, -.30, .04))                                         # looks outwards and a little forward
    fw = unit(v3(0, -1, .10) - nz * np.dot(v3(0, -1, .10), nz))
    up = np.cross(nz, fw)
    W = v3(.0760, .0130, 1.5560) + P[..., :1] * fw + P[..., 1:2] * up + P[..., 2:] * nz
    W[..., 0] *= s
    p.grid(W, np.linspace(0, 1, len(r)), np.linspace(0, 1, na + 1), True, flip=s < 0)
    return p.done()


NECK = Loft([(0, .026, 1.365), (0, .021, 1.405), (0, .015, 1.440), (0, .011, 1.470), (0, .012, 1.505)],
            [(.0540, .0540, .048, .052), (.0450, .0450, .042, .046), (.0365, .0365, .038, .0420), (.0360, .0360, .037, .0450), (.0350, .0350, .033, .049)], 2.1, x=(1, 0, 0), phase=.25)


def neck():
    def h(u, v):
        x = NECK.P(u, v)
        # the two cords that run from behind the ear to the collar bones, and the hollow between them
        a = np.abs(x[..., 0])
        c = .004 + .028 * sm(1.39, 1.48, x[..., 2])
        return .0014 * gauss(a - c, .0065) * (x[..., 1] < .0) * sm(1.49, 1.44, x[..., 2])
    p = Part('neck', 'Head', 'skin', 'A', 1.5)
    surface(p, Disp(NECK, h), 10, 28)
    return p.done()


def squash(P):
    """kept for the scripts that still ask for it: the head is now drawn at its true proportions"""
    return P


def left(p):
    """the same card on the right eye"""
    q = mirror(p, p.name[:-2] + '_r')
    q.proxy, q.fixed = Fixed(p.proxy.N * [-1, 1, 1]), True
    if 'look_l' in q.morph:                 # both eyes look the same way: what was outwards for the left eye is inwards for the right
        q.morph['look_l'], q.morph['look_r'] = q.morph['look_r'], q.morph['look_l']
    return q


def build():
    f = face()
    Ld, shut = lid()
    Ld.morph['blink'] = shut
    cards = [eye_white(), iris(), Ld, lash(), brow()]
    Mo = mouth()
    Mo.morph['open'] = mouth(1.)
    for p in [f, Mo] + cards:
        for q in ('open', 'smile', 'brow'):
            if q not in p.morph:
                p.morph[q] = pose(p.V, {q: 1.})
    P = [f, neck(), Mo, ear(1), ear(-1)]
    for p in cards:
        P += [p, left(p)]
    for p in P:
        n, z = p.name, p.V[:, 2]
        if p.W:
            continue
        if n in ('face', 'neck'):
            h = sm(1.425, 1.495, z) if n == 'neck' else np.where(p.V[:, 1] > -.045, sm(1.425, 1.495, z), 1.)
            c = sm(1.425, 1.385, z) * (n == 'neck')
            p.W = dict(head=h * (1 - c), neck_01=(1 - h) * (1 - c), spine_03=c)
        else:
            skin(p, None, 'head')
    for p in P:                                          # painters use the drawing board, the model the final size
        p.P0 = p.V.copy()
        k = None if p.name != 'neck' else 1 + (HS - 1) * sm(1.425, 1.468, p.V[:, 2])
        kk = (lambda X: fit(X, k))
        p.V = kk(p.V)
        p.morph = {q: kk(v) for q, v in p.morph.items()}
    return P
