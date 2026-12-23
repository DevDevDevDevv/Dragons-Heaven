"""Civilians: ten faces. Avocet's head is drawn by a script; here the same script is given other measurements: jaw, chin, eyes,
nose, mouth, brows, and the lines that years draw. Everything above the brow stays as it was, so every hairstyle fits every head."""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from ck import *

BASE = dict(sex='f', jaw=1., cheek=1., chin=0., point=0., ec=.0385, ew=.0222, et=.0238, eb=.0182, tilt=.0012, lash=1., flick=True,
            brow=1., browy=0., browa=0., nose=.0058, nosew=1., nz=1.5355, line=0., mw=.0095, mz=1.5110, curve=0., lip=0., full=1., age=0., marks='')
FACES = dict(
    f1=dict(lip=.6),
    f2=dict(jaw=.93, chin=.0025, ew=.0225, et=.0192, eb=.0140, tilt=.0040, brow=1.15, browy=-.0015, browa=.0030, nose=.0066, mw=.0100, lip=.9, line=.4),
    f3=dict(jaw=1.07, cheek=1.03, chin=-.0015, ec=.0395, ew=.0218, et=.0232, eb=.0190, tilt=-.0008, nose=.0048, mw=.0088, curve=.0008, lip=.3, full=1.6, marks='freckles', brow=1.2),
    f4=dict(jaw=1.0, chin=.0015, ew=.0212, et=.0150, eb=.0118, tilt=-.0010, lash=.8, brow=.9, browy=-.004, nose=.0070, mw=.0112, lip=.6, line=.7, age=.8, full=.5),
    f5=dict(jaw=1.03, chin=.0010, ew=.0226, et=.0186, eb=.0160, tilt=.0018, brow=1.5, browy=-.002, nose=.0064, nosew=1.45, line=.5, mw=.0118, lip=1.3, full=1.1),
    m1=dict(sex='m', jaw=1.07, chin=.0030, ew=.0208, et=.0176, eb=.0136, tilt=.0010, lash=.8, flick=False, brow=2.0, browy=-.0050, nose=.0078, line=.6, mw=.0116, mz=1.5100, full=.6),
    m2=dict(sex='m', jaw=1.17, cheek=1.02, chin=.0055, point=-.3, ew=.0200, et=.0140, eb=.0106, tilt=.0012, lash=.85, flick=False, brow=2.8, browy=-.0095, browa=.0035, nose=.0094, nosew=1.2, line=.9, mw=.0135, mz=1.5085, curve=-.0006, full=.3),
    m3=dict(sex='m', jaw=.99, chin=.0100, point=.2, ew=.0206, et=.0142, eb=.0122, tilt=-.0016, lash=.8, flick=False, brow=1.7, browy=-.0055, browa=-.0020, nose=.0110, nz=1.5325, line=1., mw=.0122, mz=1.5055, full=.2),
    m4=dict(sex='m', jaw=1.08, cheek=.985, chin=.0060, ew=.0196, et=.0116, eb=.0094, tilt=-.0014, lash=.7, flick=False, brow=2.6, browy=-.0100, browa=-.0016, nose=.0112, nosew=1.25, nz=1.5325, line=1., mw=.0128, mz=1.5070, curve=-.0004, age=1., full=.0),
    m5=dict(sex='m', jaw=1.13, cheek=1.03, chin=.0020, ec=.0395, ew=.0208, et=.0156, eb=.0130, tilt=.0004, lash=.85, flick=False, brow=2.4, browy=-.0070, nose=.0074, nosew=1.7, line=.8, mw=.0140, lip=.9, curve=.0006, full=.9),
)

EXTRA = r'''
def _thin(q, k, even=False):
    """every k-th line of the grid, the last one always; even: the same on both sides of the nose"""
    if even:
        h = _thin(q[q >= 0], k)
        return np.concatenate([-h[:0:-1], h])
    return np.unique(np.concatenate([q[::k], q[-1:]]))


def _warp(R, f):
    out = []
    for i, (F, S_, B_, nf, nb) in enumerate(R):
        j = np.interp(i, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [0, 0, .5, .8, 1, 1, 1, .9, .55, .25, 0])        # share of the jaw's change
        c = np.interp(i, [6, 8, 9, 10], [0, 1, .6, 0])
        d = np.interp(i, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [0, .2, .6, .9, 1, .9, .7, .45, .15, 0]) * f['chin']
        k = 1 + (f['jaw'] - 1) * j + (f['cheek'] - 1) * c
        out.append(((F[0] - .15 * d, F[1] - d), (S_[0] * k, S_[1], S_[2] - .7 * d), B_, nf - .25 * f['point'] * (3 <= i <= 6) + (.25 if f['sex'] == 'm' and 4 <= i <= 6 else 0), nb))
    return out


def stroke(name, fr, pts, w, mat='line', h=.00030, n=7, closed_end=True):
    """a drawn line on the face: pts (a, b) of the drawing, w its half width along the way"""
    c = Crv(np.asarray(pts, float))
    s = np.linspace(0, 1, n)
    q = c(s)
    t = np.gradient(q, axis=0)
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    ww = np.interp(s, np.linspace(0, 1, len(w)), w) * BOLD ** .75
    a = np.stack([q[:, 0] + t[:, 1] * ww, q[:, 0] - t[:, 1] * ww], 1)
    b = np.stack([q[:, 1] - t[:, 0] * ww, q[:, 1] + t[:, 0] * ww], 1)
    P, N = on_face(fr, a, b, h * (3 if LOD else 1))
    return card(name, mat, 2., P, N, a, b)


def strokes(f):
    """(part, on both sides) for everything drawn on the face besides eyes, brows and mouth"""
    out = []
    if f['line']:                                                           # the shadow side of the nose, and its foot
        k = f['line']
        out.append((stroke('nose_foot', FRONT, [(-.0042 * f['nosew'], NZ - .0050), (0, NZ - .0062), (.0042 * f['nosew'], NZ - .0050)], [.0001, .0005 + .0003 * k, .0001]), False))
        if k > .55:
            out.append((stroke('nose_side', FRONT, [(.0052, NZ + .0200), (.0050 + .0010 * f['nosew'], NZ + .0090), (.0066 * f['nosew'], NZ - .0010), (.0050 * f['nosew'], NZ - .0042)], [.0001, .0004, .0009 * k, .0002]), False))
    if f['lip']:
        k = f['lip']
        x = np.linspace(-1, 1, 9)
        w = MW * .74
        up = np.stack([MZ - .0010 - 0 * x, MZ - .0010 - (.0030 + .0012 * k) * np.maximum(1 - np.abs(x) ** 2.2, 0)], 1)
        P, N = on_face(FRONT, np.stack([x * w, x * w * .86], 1), up + (f['curve'] * x ** 2)[:, None], .00026)
        out.append((card('lip', 'lip', 2., P, N, np.stack([x * w] * 2, 1), up), False))
    if f['age']:
        k = f['age']
        out.append((stroke('fold_l', FRONT, [(.0150, NZ - .0010), (.0205, NZ - .0110), (.0215, MZ + .0010)], [.0001, .00055 * k, .0001]), True))
        out.append((stroke('bag_l', EYE_F, [(-EW * .75, -EB - .0050), (0, -EB - .0080), (EW * .7, -EB - .0052)], [.0001, .00045 * k, .0001]), True))
        out.append((stroke('crow1_l', EYE_F, [(EW + .0040, .0010), (EW + .0105, .0042)], [.0004 * k, .0001], n=3), True))
        out.append((stroke('crow2_l', EYE_F, [(EW + .0040, -.0030), (EW + .0110, -.0046)], [.0004 * k, .0001], n=3), True))
        if k > .9:
            for z, w in ((1.6130, .021), (1.6215, .017)):
                out.append((stroke('brow_line', FRONT, [(-w, z), (0, z + .0014), (w, z)], [.0001, .00045, .0001]), False))
    if f['marks'] == 'freckles':
        rng = np.random.default_rng(5)
        for i in range(9):
            a, b, r = .018 + .026 * rng.random(), NZ + .0030 + .0100 * rng.random(), .0006 + .0004 * rng.random()
            out.append((stroke('freckle%d_l' % i, FRONT, [(a - r, b), (a, b), (a + r, b)], [.0002, r, .0002], n=3), True))
    return out


def beard(f, kind):
    """a shell of hair over jaw and chin that follows this very face"""
    if kind == 'full':
        th = np.radians(np.linspace(-93, 93, n_(32) + 1))
        d = np.abs(np.degrees(th))
        z1 = np.interp(d, [0, 9, 13, 22, 40, 62, 78, 93], [MZ - .0065, MZ - .0062, MZ + .0040, MZ + .0125, MZ + .0165, 1.5340, 1.5560, 1.5900])
        z0 = np.interp(d, [0, 20, 50, 75, 93], [1.4716, 1.4726, 1.4790, 1.4890, 1.5080]) - f['chin'] * np.interp(d, [0, 60], [1, 0])
        lng, thick = .024, .0085
    else:
        th = np.radians(np.linspace(-17, 17, n_(10) + 1))
        d = np.abs(np.degrees(th))
        z1 = np.interp(d, [0, 8, 17], [MZ - .0070, MZ - .0080, MZ - .0170])
        z0 = np.interp(d, [0, 17], [1.4725, 1.4790]) - f['chin']
        lng, thick = .020, .0070
    s = np.array([0, .10, .28, .50, .72, .90, 1.])
    P, U = [], []
    for u in s:
        z = z0 + (z1 - z0) * u
        t = np.array([np.interp(q, _fz, _tz) for q in z])
        # height on the side of the head is reached at another ring than in front: search it
        for _ in range(12):
            e = 1e-4
            p, pt = head(t, th), head(t + e, th)
            t = np.clip(t + (z - p[:, 2]) / np.where(np.abs(pt[:, 2] - p[:, 2]) < 1e-9, 1e-9, (pt[:, 2] - p[:, 2])) * e, .16, .9)
        p, N = head(t, th), normal(t, th)
        k = np.sin(np.clip(u, 0, 1) * pi) ** .6 * np.interp(d, [0, 60, 93] if kind == 'full' else [0, 17], [1, .55, .25] if kind == 'full' else [1, .4])
        rid = 1 + .28 * np.sin(np.degrees(th) * .9 + 2.5 * u)
        q = p + N * (.0004 + thick * k * rid)[:, None]
        q[:, 2] -= lng * k * (1 - u) ** 1.0 * np.interp(d, [0, 25, 60], [1, .55, .0]) * rid
        q[:, 1] -= .006 * k * np.interp(d, [0, 40], [1, 0])
        P.append(q)
    p = Part('beard', 'Hair', 'hair', 'A', 1.)
    P = np.stack(P)
    p.grid(P, s, np.linspace(0, 1, len(th)), False)
    P2 = [p]
    for sgn in (1, -1):                                                      # the moustache: two sweeps from under the nose
        c = [(sgn * .0006, NZ - .0085), (sgn * .0070, NZ - .0100), (sgn * (MW + .0035), MZ + .0030), (sgn * (MW + .0090), MZ - .0070)]
        cc = Crv(np.asarray(c))(np.linspace(0, 1, 7))
        w = np.array([.0022, .0040, .0046, .0044, .0034, .0020, .0003])
        A = np.stack([cc[:, 0]] * 5, 1)
        off = np.array([-1, -.55, 0, .55, 1.])
        B_ = cc[:, 1:2] + off[None] * w[:, None]
        Q, N = on_face(FRONT, A, B_, 0.)
        Q = Q + N * (.0004 + .0042 * np.sqrt(np.maximum(1 - off ** 2, 0))[None] * (w / .0046)[:, None])[..., None]
        m = Part('mous%d' % (sgn > 0), 'Hair', 'hair', 'A', 1.)
        m.grid(Q, np.linspace(0, 1, 7), off, False, flip=sgn < 0)
        P2.append(m)
    for p in P2:
        p.done()
        c = p.V[p.F].mean(1) - v3(0, .01, 1.52)
        n = np.cross(p.V[p.F[:, 2]] - p.V[p.F[:, 0]], p.V[p.F[:, 3]] - p.V[p.F[:, 1]])
        if np.sum(c * n) < 0:
            p.F, p.C, p.U = p.F[:, ::-1].copy(), p.C[:, ::-1].copy(), p.U[:, ::-1].copy()
        p.fixed = True
        for q, m in SHAPES.items():
            p.morph[q] = pose(p.V, m)
        skin(p, None, 'head')
        p.V = fit(p.V)
        p.morph = {q: fit(v) for q, v in p.morph.items()}
    return P2


# what a face can do: the shapes of speech, and of what is felt
SHAPES = dict(open=dict(open=1.), wide=dict(open=.45, smile=.55), round=dict(open=.62), smile=dict(smile=1.), brow=dict(brow=1.))


def mouth_as(op, w):
    """the open mouth, drawn wider or narrower: ee and oo"""
    global MW
    k = MW
    MW = k * w
    try:
        return mouth(op)
    finally:
        MW = k


def build_civil(f):
    F = face()
    Ld, shut = lid()
    Ld.morph['blink'] = shut
    cards = [eye_white(), iris(), Ld, lash(), brow()] if LOD < 3 else [eye_white(), iris(), lash(), brow()]
    Mo = mouth()
    Mo.morph['open'] = mouth_as(1.15, 1.22)
    Mo.morph['wide'], Mo.morph['round'] = mouth_as(.46, 1.42), mouth_as(.66, .66)
    st = strokes(f) if LOD < 2 else [q for q in strokes(f) if q[0].name in ('nose_side', 'fold_l')]
    for p in [F, Mo] + cards + [s for s, _ in st]:
        for q, m in SHAPES.items():
            if q not in p.morph:
                p.morph[q] = pose(p.V, m)
    P = [F, neck(), Mo, ear(1), ear(-1)]
    for p in cards:
        P += [p, left(p)]
    for p, both in st:
        P += [p, left(p)] if both else [p]
    for p in P:
        z = p.V[:, 2]
        if p.name in ('face', 'neck'):
            h = sm(1.425, 1.495, z) if p.name == 'neck' else np.where(p.V[:, 1] > -.045, sm(1.425, 1.495, z), 1.)
            c = sm(1.425, 1.385, z) * (p.name == 'neck')
            p.W = dict(head=h * (1 - c), neck_01=(1 - h) * (1 - c), spine_03=c)
        else:
            skin(p, None, 'head')
    for p in P:
        p.P0 = p.V.copy()
        k = None if p.name != 'neck' else 1 + (HS - 1) * sm(1.425, 1.468, p.V[:, 2])
        kk = (lambda X, k=k: fit(X, k))
        p.V = kk(p.V)
        p.morph = {q: kk(v) for q, v in p.morph.items()}
    return P
'''


# Faces seen from further off are drawn anew, not thinned out: (every n-th row and column of the skin, how much higher the drawing floats over
# the coarser skin, how much bolder its lines are, how much larger the iris). A thinned face swallowed its eyes and brows three steps away.
LODS = ((1, 1., 1., 1.), (2, 3., 1.9, 1.02), (3, 5., 3.1, 1.08), (4, 8., 5., 1.16))


def module(name, lod=0):
    """Avocet's head script with this face's numbers"""
    f = dict(BASE, **FACES[name])
    step, lift, bold, big = LODS[lod]
    s = open(os.path.join(os.path.dirname(HERE), 'av_head.py'), encoding='utf8').read()

    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, (a, s.count(a))
        s = s.replace(a, b)
    e = (f['et'] + f['eb']) / .042
    sub("NZ = 1.5355 ", "NZ = %.5f " % f['nz'])
    sub("MZ = 1.5110 ", "MZ = %.5f " % f['mz'])
    sub("_t = np.linspace(0, 1, len(RINGS))", "RINGS = _warp(RINGS, FC)\n_t = np.linspace(0, 1, len(RINGS))")
    sub("d = .0058 * gauss(ax, .0040 + .0030", "d = %.5f * gauss(ax, %.5f + .0030" % (f['nose'], .0040 * f['nosew']))
    sub("d = d + .0016 * gauss(ax - .047", "d = d + %.5f * gauss(ax - .047" % (.0016 * f['full'] - .0012 * f['age']))
    sub("MW = .0095 ", "MW = %.5f " % f['mw'])
    sub("EC = .0385 ", "EC = %.5f " % f['ec'])
    sub("EW, ET, EB, TILT = .0222, .0238, .0182, .0012", "EW, ET, EB, TILT = %.5f, %.5f, %.5f, %.5f" % (f['ew'], f['et'], f['eb'], f['tilt']))
    sub("IA, IB, IRX, IRZ = -.0006, .0030, .0142, .0205", "IA, IB, IRX, IRZ = -.0006, %.5f, %.5f, %.5f" % (.0030 * e, .0142 * e ** .62 * big, .0205 * e ** .86 * big))
    sub("[.0002, .0020, .0038, .0044, .0040, .0030, .0016, .0002])", "np.array([.0002, .0020, .0038, .0044, .0040, .0030, .0016, .0002]) * %.3f)" % (f['lash'] * bold ** .45))
    if lod:
        sub("tr, th = refine(TR), refine(TH)", "tr, th = _thin(TR, %d), _thin(TH, %d, True)" % (step, step))
        sub("+ N * (np.zeros(tt.shape) + h)[..., None], shade_n", "+ N * (np.zeros(tt.shape) + h * %.2f)[..., None], shade_n" % lift)
        sub("    n = n_(22)\n    ph = np.radians(np.linspace(172, -12, n + 1))", "    n = %d\n    ph = np.radians(np.linspace(172, -12, n + 1))" % (0, 12, 8, 6)[lod])
        sub("na = n_(22)", "na = %d" % (0, 12, 8, 6)[lod])
        sub("r = np.array([0, .22, .45, .62, .76, .88, .97, 1.0, .90, .72]) if RES < 2 else", "r = np.array(%s) if RES < 2 else" % (0, [0, .45, .76, .97, .72], [0, .76, .97, .72], [0, .97, .72])[lod])
        sub("h = np.interp(np.linspace(0, 9, len(r)), np.arange(10), [-", "h = np.interp(%s, np.arange(10), [-" % (0, [0, 2, 4, 6, 9], [0, 4, 6, 9], [0, 6, 9])[lod])
        sub("def lid_m(ph):", "LID_F, LID_H, LID_K = LID_F[%s], LID_H[%s], LID_K[%s]\n\n\ndef lid_m(ph):" % (([0, 3, 6, 9, 11, 13],) * 3 if lod < 2 else ([0, 5, 9, 13],) * 3))
    if lod or not f['flick']:
        sub("in ((9, .0058, 22), (25, .0068, 28), (43, .0050, 34)):", "in ():")
    # a bolder line than hers: it has to read from across a street
    sub("top, bot = .00045 * e, -.00045 * e - op", "top, bot = %.5f * e ** .8, -%.5f * e ** .8 - op" % (.00095 * bold ** .8, .00095 * bold ** .8))
    sub("d = (.00030 if op else .00043) * e ", "d = (.00060 if op else %.5f) * e ** .8 " % (.00092 * bold ** .8))
    b, a, w = f['browy'], f['browa'], f['brow']
    sub("BROW = Crv([(-.0200, .0350), (-.0085, .0394), (.0085, .0406), (.0260, .0362)])",
        "BROW = Crv([(-.0200, %.5f), (-.0085, %.5f), (.0085, %.5f), (.0260, %.5f)])" % (.0350 + b - a, .0394 + b - a * .4, .0406 + b + a * .4, .0362 + b + a))
    sub("[.00070, .00115, .00110, .00070, .00008])", "np.array([.00070, .00115, .00110, .00070, .00008]) * %.3f)" % (w * bold ** (.9 if w < 1.6 else .62)))
    sub("P, N = on_face(FRONT, X, MZ + z, .00040)", "P, N = on_face(FRONT, X, MZ + z + %.5f * (X / MW) ** 2, .00040)" % f['curve'])
    head_, tail_ = s.split("EZ = 1.5630", 1)
    x = EXTRA.split("\n\ndef stroke", 1)
    m = types.ModuleType('cv_head_' + name)
    m.__file__ = __file__
    m.FC, m.LOD, m.BOLD = f, lod, bold
    src = head_ + x[0] + "\n\n\nEZ = 1.5630" + tail_ + "\n\ndef stroke" + x[1]
    exec(compile(src, 'cv_head_' + name, 'exec'), m.__dict__)
    return m


_M = {}


def get(name, lod=0):
    if (name, lod) not in _M:
        _M[name, lod] = module(name, lod)
    return _M[name, lod]


def build(name, lod=0):
    m = get(name, lod)
    return m.build_civil(m.FC)


def beard(name, kind):
    m = get(name)
    return m.beard(m.FC, kind)
