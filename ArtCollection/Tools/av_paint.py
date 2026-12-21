# executed by av_tex.py: how each material of the character is painted. Colours are sRGB values, as on a palette


class Px:
    pass


lin = lambda c: hexs(c)
gauss_ = lambda x, w: np.exp(-(x / w) ** 2)
ROT = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))[0].astype(np.float32)


def mix(a, b, k):
    k = np.asarray(k, np.float32)
    return a + (b - a) * (k[:, None] if k.ndim else k)


def flat(q, c):
    return np.broadcast_to(lin(c) if isinstance(c, str) else c, (len(q.u), 3)).astype(np.float32).copy()


def edge(q):
    """metres to the nearest border of a two-sided panel, and whether this is the outside"""
    p = q.part
    Lx, Ly = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
    out = q.v < .5
    v = np.where(out, q.v * 2, 2 - 2 * q.v)
    e = np.minimum(np.minimum(q.u, 1 - q.u) * Lx, np.minimum(v, 1 - v) * Ly)
    return np.maximum(e, 0), out, v


def shade(q, c, deep=.55, tint='#8A6050'):
    """ink in the recesses: warm and dark, the way shadows are drawn on a cel"""
    k = 1 - sst(.15, .80, q.ao)
    return c * mix(flat(q, '#FFFFFF'), mix(flat(q, tint), flat(q, '#FFFFFF'), deep), k)


def stitch(q, d, along, pitch=.0052, w=.0007):
    """mask of a line of stitches at signed distance d, running along a coordinate in metres"""
    s = np.abs((along / pitch) % 1 - .5) * 2
    return sst(w * 1.5, w * .6, np.abs(d)) * sst(.72, .60, s)


def cloth(q, col, seed=0, weave=.0022, dust=1., rough=.92):
    c = flat(q, col)
    c *= (1 + .10 * fbm(q.P, 7., 3, seed))[:, None]
    c = mix(c, c + .06, sst(.2, .9, q.N[:, 2]) * .5)                                           # bleached where the sun falls
    r = np.clip(q.h / .12, -1, 1)                                                             # ridges rub pale, valleys hold the dye
    c = mix(c, c * 1.22 + .035, np.clip(r, 0, 1) ** .8 * .85)
    c = mix(c, c * .60, np.clip(-r, 0, 1) ** .8 * .80)
    c *= (1 + .045 * noise(q.P, (60, 60, 9), seed + 4) + .03 * noise(q.P, 160., seed + 9))[:, None]
    wv = np.sin(q.x * 2 * np.pi / weave) * np.sin(q.y * 2 * np.pi / weave)
    c *= (1 + .035 * wv)[:, None]
    k = sst(.75, .05, q.P[:, 2]) * .55 + .12                                                  # sand below the knee, in folds and hems
    k = k * (.5 + .9 * sst(-.3, .6, fbm(q.P, 11., 3, seed + 21))) * (.6 + .6 * sst(.8, .3, q.ao))
    c = mix(c, flat(q, '#B8986A'), np.clip(k * dust, 0, .62))
    bump = np.stack([np.cos(q.x * 2 * np.pi / weave), np.cos(q.y * 2 * np.pi / weave)], 1) * .035
    return shade(q, c), np.full(len(q.u), rough, np.float32), 0., bump


def hem(q, c, col='#E8DDC4', w=.010):
    e, out, v = edge(q)
    p = q.part
    along = np.where(np.minimum(q.u, 1 - q.u) * np.ptp(p.C[..., 0]) < np.minimum(v, 1 - v) * np.ptp(p.C[..., 1]) / 2, q.y, q.x)
    c = mix(c, c * 1.18 + .03, sst(.0035, .0005, e) * .8)                                       # rubbed rim
    c = mix(c, c * .72, sst(.0016, .0004, np.abs(e - w)) * .75)
    s = stitch(q, e - w + .0030, along)
    return mix(c, flat(q, col) * .85, s * .8), out, e


def leather(q, col, seed=0, worn='#A87B52', wear=1.):
    c = flat(q, col)
    c *= (1 + .16 * fbm(q.P, 14., 3, seed))[:, None]
    g = noise(q.P, 420., seed + 3)
    c *= (1 + .05 * g)[:, None]
    r = np.clip(q.h / .12, -1, 1)
    sc = sst(.10, .65, fbm(q.P, (46, 46, 30), 3, seed + 5))
    c = mix(c, flat(q, worn), np.clip(np.clip(r, 0, 1) * .75 + sc * .28, 0, .8) * wear)
    c = mix(c, c * .50, np.clip(-r, 0, 1) * .8)
    k = sst(.40, .0, q.P[:, 2]) * (.35 + .6 * sst(-.2, .6, fbm(q.P, 12., 3, seed + 8)))
    c = mix(c, flat(q, '#B09066'), np.clip(k, 0, .55))
    bump = np.stack([noise(q.P, 380., seed + 31), noise(q.P, 380., seed + 32)], 1) * .05
    return shade(q, c), np.clip(.62 + .12 * g + .1 * sc, .4, .9), 0., bump


def armour(q, col, seed=0, plate=True):
    c = flat(q, col)
    c *= (1 + .07 * fbm(q.P, 8., 3, seed))[:, None]
    c = mix(c, c * 1.06 + .03, sst(.0, .9, q.N[:, 2]) * .6)
    e, out = np.full(len(q.u), .05), np.ones(len(q.u), bool)
    if plate:
        e, out, v = edge(q)
        c = mix(c, c * .70, sst(.0011, .0003, np.abs(e - .0085)) * .65 * out)                     # engraved line inside the rim
    n1, n2 = fbm(q.P, 70., 3, seed + 3), fbm(q.P, 16., 2, seed + 4)
    rim = n1 * .5 + n2 * .35 + sst(.0065, .0, e) * .62 - .50
    chip = np.maximum(sst(.0, .08, rim), sst(.0, .05, n1 * .7 + n2 * .55 - .64))                  # flakes along the rim, a few inside
    under = mix(flat(q, '#5B4B40'), flat(q, '#8C857A'), sst(.0, .5, fbm(q.P, 120., 2, seed + 6)))
    c = mix(c, c * 1.12 + .03, sst(-.05, .0, rim) * .6)
    c = mix(c, under, chip)
    scr = sst(.60, .78, noise(q.P @ ROT, (260, 22, 22), seed + 12)) * sst(.0, .5, n2)                # fine scratches
    c = mix(c, c * 1.18 + .04, scr * .5)
    grime = sst(.78, .30, q.ao) * .7 + sst(.1, .8, fbm(q.P, (40, 40, 10), 3, seed + 14)) * .22
    c = mix(c, flat(q, '#6E5638'), np.clip(grime, 0, .7) * .55)
    c = np.where(out[:, None], c, mix(flat(q, '#4A4239'), c, .15))
    return shade(q, c), np.clip(.60 + .12 * n2 - .12 * chip, .3, .9).astype(np.float32), (chip * .55 * out).astype(np.float32), None


def metal(q, col, rough, met, seed=0):
    c = flat(q, col)
    n = fbm(q.P, 90., 3, seed)
    c *= (1 + .22 * n)[:, None]
    c = mix(c, c * 1.35 + .05, sst(.75, 1., q.ao) * sst(.1, .5, n) * .6)
    c = mix(c, flat(q, '#4A3522'), sst(.75, .25, q.ao) * .65)
    return shade(q, c), np.clip(rough + .16 * n, .2, .95).astype(np.float32), met, None


def stamp(q, c, sh, x, y, col, k=.92, seed=0):
    """a painted mark: a shape in metres at local coordinates x, y, a little worn"""
    m = sst(.0005, -.0005, sh(x, y)) * k * sst(-.62, -.35, fbm(q.P, 60., 3, 70 + seed))
    return mix(c, flat(q, col), m)


# ------------------------------------------------------------------ face
INK = '#1E1B22'
SKIN, SKIN_SH = '#E2AE8B', '#D28665'          # a face is painted in two flat tones, light and shadow; in the game it carries its own light (M_DH_Face)
SH_K = lin(SKIN_SH) / lin(SKIN)
_HAIR = None
_FR_L = ck.unit(np.array([[-.22 + a, -.80, .56 + b] for a, b in ((-.012, -.012), (.012, -.012), (-.012, .012), (.012, .012))]))


def fringe(q):
    """the shadow that hair and goggles throw on the face, drawn once the way a cel painter fixes it: light from over the viewer's left shoulder"""
    global _HAIR
    x, y, z = q.P.T
    s = np.zeros(len(x), np.float32)
    k = np.nonzero((y < -.005) & (z > 1.500))[0]
    if not len(k):
        return s
    if _HAIR is None:
        Q = [p for p in G if p.group == 'Hair' or p.name.startswith('goggles')]
        o_ = np.cumsum([0] + [len(p.V) for p in Q])
        F_ = [[int(i) + o for i in dict.fromkeys(f)] for p, o in zip(Q, o_) for f in p.F.tolist()]
        _HAIR = BVHTree.FromPolygons(np.concatenate([p.V for p in Q]).tolist(), [f for f in F_ if len(f) > 2])
    O = (av_head.fit(q.P[k]) + q.N[k] * .002).tolist()
    cast, hit = _HAIR.ray_cast, np.zeros(len(k), np.float32)
    for d in _FR_L.tolist():
        hit += np.fromiter((cast(o, d, .11)[3] is not None for o in O), np.float32, len(O))
    s[k] = hit / len(_FR_L)
    return s


def skin(q):
    x, y, z = q.P.T
    n = q.part.name
    H = av_head
    c = flat(q, SKIN)
    rough = np.full(len(x), .58, np.float32)
    if n.startswith('ear'):
        # the ears sit under the hair: the flat shadow tone of the skin, a step darker in the hollow
        return c * SH_K * mix(flat(q, '#FFFFFF'), flat(q, '#D2A898'), sst(.80, .45, q.ao)), rough, 0., None
    if n == 'neck':
        return c * SH_K * mix(flat(q, '#FFFFFF'), flat(q, '#E9D2C6'), sst(1.47, 1.43, z)), rough, 0., None           # the neck lies in the shadow of the head
    ax = np.abs(x)
    g = lambda cx, cz, wx, wz: np.exp(-((ax - cx) / wx) ** 2 - ((z - cz) / wz) ** 2)
    front = sst(.02, -.03, y)
    # painted the way a cel painter does a face: one flat skin colour, a few small marks, and shadow in one flat tone with a clean edge
    # blush: a soft warm patch under each eye crossed by three short pen strokes
    bz = H.EZ - .0305
    bl = g(.0440, bz, .0150, .0068) * front
    c = mix(c, flat(q, '#EC917E'), np.clip(bl * .50, 0, 1))
    hx = ((ax - .0440) + (z - bz) * .55) / .0040
    hatch = np.exp(-(((hx % 1) - .5) / .10) ** 2) * (np.abs(ax - .0440) < .0060) * (np.abs(z - bz + .25 * (ax - .044)) < .0022)
    c = mix(c, flat(q, '#C25A4C'), hatch * front * .80)
    # nose: no outline, only the small hooked shadow under the tip on the side away from the light
    xn = -x                                                                    # the light comes from the viewer's left, so the mark sits to the right of the tip
    hook = np.exp(-((z - (H.NZ - .0042) + 50. * (xn + .0030) ** 2) / .00078) ** 2) * sst(-.0076, -.0060, xn) * sst(.0016, 0., xn)
    side = np.exp(-((xn + .0066 - .25 * (z - H.NZ)) / .00066) ** 2) * sst(H.NZ - .0052, H.NZ - .0038, z) * sst(H.NZ + .0046, H.NZ + .0012, z)
    c = mix(c, flat(q, '#8C4636'), np.clip(hook + side * .9, 0, 1) * front * .95)
    # under the mouth line a tiny stroke for the lower lip
    c = mix(c, flat(q, '#C27466'), np.exp(-((z - (H.MZ - .0046)) / .00045) ** 2) * np.exp(-(ax / .0030) ** 2.5) * front * .60)
    sh = np.maximum(fringe(q), sst(-.52, -.64, q.N[:, 2]) * sst(1.535, 1.525, z))                        # under the hair, and under the jaw
    if n.startswith('lid'):
        # line work round the eye, in the eye's own drawing frame: a outwards from the nose, b up
        a, b = (q.u - .5) * .1, (q.v - .5) * .1
        ph, row = H.lid_ring(a, b)
        sh = sh * sst(1.20, 1.50, row)                    # no shadow on the part of the lid that moves: stretched over the shut eye it would smear
    c = c * mix(flat(q, '#FFFFFF'), flat(q, SH_K), sh)
    if n.startswith('lid'):
        k = a / H.EW
        ac = np.clip(a, -H.EW, H.EW)
        low, top = H.lid_low(ac), H.lid_top(ac)
        w = .00028 + .00034 * sst(-.2, .9, k)
        ln = sst(w, w * .35, np.abs(low - .00045 - b)) * sst(-.60, -.15, k) * sst(1.08, .99, np.abs(k)) * (b < low + .0012)
        c = mix(c, flat(q, INK), ln * .92)
        for k0, dk, L in ((.82, .22, .0032), (.60, .13, .0025)):                       # two short lower lashes at the outer end
            a0 = k0 * H.EW
            b0 = H.lid_low(np.array([a0]))[0] - .0006
            t = (low - .0006 - b) / L
            st = np.exp(-(((a - a0) - dk * (b0 - b)) / .00038) ** 2) * sst(0., .1, t) * sst(1., .6, t)
            c = mix(c, flat(q, INK), st * .9)
        # the fold of the lid, drawn inside the band that comes down whole, so it stays one clean line over the shut eye
        phd = np.degrees(ph)
        fold = np.exp(-((row - .68) / .05) ** 2) * sst(26., 52., phd) * sst(166., 138., phd)
        c = mix(c, flat(q, '#8A4A3C'), fold * .60)
        return c, rough, 0., None
    c = mix(c, flat(q, '#2C4248'), sst(-.004, .008, z - av_hair.hairline(np.arctan2(x, -y))) * .9)
    # ink in the recesses only away from the drawn face: under the jaw and behind the ears
    return mix(shade(q, c, .86, '#C07A64'), c, front * sst(1.475, 1.495, z)), rough, 0., None


def eye(q):
    H = av_head
    s = 1 if q.part.name.endswith('l') else -1
    a, b = (q.u - .5) * .1, (q.v - .5) * .1               # the eye's drawing frame: a outwards from the nose, b up
    if q.part.name.startswith('eyew'):
        c = flat(q, '#F4F0E7')
        top = H.lid_top(np.clip(a, -H.EW, H.EW))
        c = mix(c, flat(q, '#AAB3C6'), sst(.0064, .0056, top - b))                       # the lid's shadow: a flat band with a clean edge
        return c, np.full(len(a), .5, np.float32), 0., None
    X, Z = (a - H.IA) / H.IRX, (b - H.IB) / H.IRZ
    r = np.hypot(X, Z)
    c = flat(q, '#D9871B')
    c = mix(c, flat(q, '#F7C861'), sst(.74, .80, np.hypot(X, Z - .30)))                # a crescent of light low in the iris
    c = mix(c, flat(q, '#8A3F10'), sst(.02, .10, Z + .10 * X * X - .16))               # the upper half in the lid's shadow
    c = mix(c, flat(q, '#1C0D08'), sst(1.04, .96, np.hypot(X / .46, (Z - .10) / .50)))  # pupil
    c = mix(c, flat(q, '#26130B'), sst(.86, .90, r))                                   # outline
    # the drawn highlights sit on the same side in both eyes: a big tilted one up towards the light, a small one low on the other side
    wx = a * s - H.IA * s
    hx, hz = wx + .0040, b - H.IB - .0062
    h1 = np.hypot((hx * .94 + hz * .34) / .0037, (hz * .94 - hx * .34) / .0052)
    h2 = np.hypot((wx - .0046) / .0021, (b - H.IB + .0078) / .0021)
    c = c * mix(flat(q, '#FFFFFF'), flat(q, '#C9B6B0'), fringe(q))
    c = mix(c, flat(q, '#FFFDF6'), np.maximum(sst(1.05, .95, h1), sst(1.08, .92, h2)))
    return c, np.full(len(a), .3, np.float32), 0., None


def hair(q):
    p = q.part
    sd = getattr(p, 'seed', 0)
    W_ = np.ptp(p.C[..., 1])
    u = np.clip(q.u, 0, 1)
    if p.name == 'cap':
        c = flat(q, '#2A474F') * (1 + .22 * noise(np.stack([q.v * 190, u * 2.0, u * 0], 1).astype(np.float32), 1., 3))[:, None]
        return shade(q, c, .5, '#5A6A78'), np.full(len(u), .62, np.float32), 0., None
    c = flat(q, '#35606A') * float(1 + np.random.default_rng(100 + sd).uniform(-.09, .09))
    c = mix(c, c * .60, sst(.28, .0, u) * .85)                                                 # dark roots
    c = mix(c, flat(q, '#5B8F95'), sst(.55, 1., u) * .42)                                        # sun-bleached ends
    a = q.v * 2 * np.pi                                                                        # strands: long strokes that run with the lock
    st = np.stack([np.cos(a) * W_ * 150, np.sin(a) * W_ * 150, u * 2.2 + sd], 1).astype(np.float32)
    s1, s2 = noise(st, 1., sd), noise(st * np.array([2.7, 2.7, 1.4], np.float32), 1., sd + 3)
    c *= (1 + .16 * s1 + .10 * s2)[:, None]
    c = mix(c, c * .52, sst(.42, .72, -s1) * .55)
    c = mix(c, c * 1.18, np.clip(q.h / .30, 0, 1) * .5)
    # the drawn band of light round the crown, with a toothed edge
    d = q.P - av_hair.C0
    el = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    tooth = 5.5 * np.abs(((q.v * 5 + sd * .37) % 1) - .5) * 2 + 3 * s1
    band = sst(36 + tooth, 38.5 + tooth, el) * sst(51 - tooth * .5, 49 - tooth * .5, el) * sst(-.2, .35, q.N[:, 2] + .25)
    c = mix(c, flat(q, '#A9D0CC'), band * .62)
    band2 = sst(.0, 2., el - 8 - tooth) * sst(0., 2., 15 - tooth * .6 - el) * sst(.0, .4, np.abs(d[:, 0]) / .1 + q.N[:, 2])
    c = mix(c, flat(q, '#7FB2B2'), band2 * .30)
    bump = np.zeros((len(u), 2), np.float32)
    bump[:, 1] = .22 * s1 + .12 * s2
    return shade(q, c, .50, '#5A6A78'), np.clip(.46 + .10 * s2, .3, .7).astype(np.float32), 0., bump


# ------------------------------------------------------------------ clothes by name
def paint(q):
    p = q.part
    n = p.name
    mats = set(np.unique(q.mat))
    sd = sum(map(ord, n)) % 97
    if p.mat == 'eye':
        return eye(q)
    if p.group == 'Head':
        if p.mat == 'lash':
            return flat(q, INK), .6, 0., None
        if p.mat == 'brow':
            return flat(q, '#22363C'), .6, 0., None
        if p.mat == 'mouth':                                                           # a line of ink that opens on a dark inside
            c = mix(flat(q, '#8A3530'), flat(q, '#C96A5C'), sst(.55, .80, q.v) * sst(.42, .20, np.abs(q.u - .5)))
            return mix(c, flat(q, '#3A1617'), np.maximum(sst(.20, .12, q.v), sst(.80, .88, q.v))), .6, 0., None
        return skin(q)
    if p.group == 'Hair':
        return hair(q)
    root = n.split('_')[0]
    if p.mat == 'jacket' and p.group == 'Cloth':
        c, r, m, b = cloth(q, '#913E31', sd, .0030, .8)
        if root == 'jacket':
            x = (q.v - av_body.close_line(q.u)) * .88
            s = stitch(q, x - .0045, q.x) + stitch(q, x + .0060, q.x)
            for v0 in (.085, .415, .60, .90):
                e = (q.v - v0 - .012 * np.sin(q.u * 4)) * .88
                w = sst(.02, .12, q.u) * sst(.80, .72, q.u)
                s = s + (stitch(q, e - .0050, q.x) + stitch(q, e + .0050, q.x)) * w
                c = mix(c, c * .62, np.exp(-(e / .0011) ** 2) * w * .85)
            c = mix(c, flat(q, '#D9B98C'), np.clip(s, 0, 1) * .75)
        if root == 'sleeve':
            e = (q.v - .75) * .38
            c = mix(c, flat(q, '#D9B98C'), (stitch(q, e - .004, q.x) + stitch(q, e + .004, q.x)) * .7)
            c = mix(c, c * .62, np.exp(-(e / .0011) ** 2) * .85)
        return c, r, m, b
    if p.mat == 'trouser':
        c, r, m, b = cloth(q, '#B09A70', sd, .0026, 1.1)
        if root == 'leg':
            L, Wd = .75, .50
            vo = np.where(q.v > .5, q.v - 1, q.v) * Wd
            c = mix(c, c * .66, np.exp(-(vo / .0011) ** 2) * .85)
            c = mix(c, flat(q, '#6E5A3C'), (stitch(q, vo - .0048, q.x) + stitch(q, vo + .0048, q.x)) * .75)
            # the sewn-on knee patch, one shade darker
            du = np.minimum((q.u - .5075) * L, (.7075 - q.u) * L)
            dv = np.minimum((q.v - .065) * Wd, (.435 - q.v) * Wd)
            e, al = np.minimum(du, dv), np.where(du < dv, q.y, q.x)
            c = mix(c, c * np.array([.80, .78, .74], np.float32), sst(-.0005, .0005, e) * .9)
            c = mix(c, flat(q, '#5C4A32'), (stitch(q, e - .0045, al) + stitch(q, e - .0085, al)) * .8)
            # faded unit stripes down the outside
            c = mix(c, flat(q, '#8C4636'), sst(.0125, .0115, np.abs(vo)) * sst(.0062, .0072, np.abs(vo)) * .62 * sst(-.5, .0, fbm(q.P, 50., 3, 7)))
        return c, r, m, b
    if p.mat == 'scarf':
        c, r, m, b = cloth(q, '#D9C290', sd, .0040, .5)
        if n in ('scarf_end', 'scarf_tail'):
            c, out, e = hem(q, c, '#A8794A', .006)
            d = (1 - q.u) * np.ptp(p.C[..., 0])
            for a_, w in ((.030, .0070), (.046, .0030), (.056, .0015)):
                c = mix(c, flat(q, '#8F3F33'), sst(w + .0005, w - .0005, np.abs(d - a_)) * .80)
            v = np.where(q.v < .5, q.v * 2, 2 - 2 * q.v)
            zig = np.abs((v * 7) % 1 - .5) * .020
            c = mix(c, flat(q, '#4F6A77'), sst(.0016, .0008, np.abs(d - .072 - zig)) * .85)
        else:
            c = mix(c, flat(q, '#8F3F33'), sst(.05, .03, np.abs(((q.v * 3 + .2) % 1) - .5)) * .45)
        return c, r, m, b
    if p.mat == 'blue' and p.group == 'Cloth':
        c, r, m, b = cloth(q, '#5E7C92', sd, .0030, 1.0)
        c, out, e = hem(q, c, '#D8CBA8', .011)
        c = mix(c, flat(q, '#C9BB98'), sst(.0022, .0014, np.abs(e - .019)) * .62 * out)
        c = np.where(out[:, None], c, mix(c * .72, flat(q, '#7A5A45') * .8, .35))
        if n in ('tail_l', 'tabard'):
            L, w = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
            X, Y = (np.where(out, q.v * 2, .5) - .5) * w, -(q.u - (.66 if n == 'tail_l' else .70)) * L
            c = np.where(out[:, None], stamp(q, c, mp.insignia(.036 if n == 'tail_l' else .026), X, Y, '#D8CBA8', .85, 3), c)
        return c, r, m, b
    if p.mat == 'ivory' and p.group == 'Cloth':                                                  # the stiff yoke
        c, r, m, b = cloth(q, '#D3C6A6', sd, .0024, .6)
        c, out, e = hem(q, c, '#8F3F33', .009)
        c = mix(c, flat(q, '#93463A'), sst(.0030, .0022, np.abs(e - .0165)) * .85 * out)
        w = (.262 + np.where(out, q.v * 2, .5) * 1.030) % 1
        for v0 in (.5, 1.0, 0.):                                                              # shoulder seams
            c = mix(c, c * .70, np.exp(-((w - v0) * 1.2 / .0012) ** 2) * .8 * out)
        return np.where(out[:, None], c, c * .6), r, m, b
    if p.mat == 'glove':
        return leather(q, '#5B3B28', sd, '#94683F', .9)
    if p.mat == 'leather' and p.group == 'Cloth':
        c, r, m, b = leather(q, '#7A4A30', sd, '#B08256', 1.)
        if root == 'boot':
            c = mix(c, flat(q, '#D0AE7C'), stitch(q, np.abs((q.v - .75) * .36) - .0085, q.x) * (q.chart == 0) * .7)
        return c, r, m, b
    if p.mat == 'rubber' and p.group == 'Cloth':
        c = flat(q, '#2E2A27') * (1 + .15 * fbm(q.P, 40., 3, 2))[:, None]
        return mix(c, flat(q, '#8E7350'), sst(.030, .004, q.P[:, 2]) * .55 + .12), .9, 0., None
    # ---- gear
    if p.mat in ('ivory', 'red') and root in ('pauldron', 'bracer', 'knee', 'greave') and mats <= {p.mat}:
        c, r, m, b = armour(q, {'ivory': '#D2C5A8', 'red': '#A0483A'}[p.mat], sd)
        e, out, v = edge(q)
        L, Wd = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
        X, Y = (v - .5) * Wd, -(q.u - .5) * L
        c0 = c.copy()
        RED_, INK_ = '#9C4436', '#3C3630'
        if n == 'pauldron_1':
            c = stamp(q, c, mp.number('23', .040), X, Y + .004, RED_, .92, 1)
            c = stamp(q, c, mp.rect(.30, .0060), X, Y + .0385, RED_, .88, 2)
            c = stamp(q, c, mp.text(31, 5, .0065), X - .052, Y + .018, INK_, .85, 3)
        if n == 'pauldron_3':
            c = stamp(q, c, mp.stripes(.060, .012, .0120, 45), X, Y, INK_, .85, 4)
        if n == 'bracer':
            c = stamp(q, c, mp.rect(.0100, .40), Y - .048, X, RED_, .88, 5)
            c = stamp(q, c, mp.text(33, 4, .0075, 2), X - .052, Y, INK_, .85, 6)
        if n == 'knee':
            c = stamp(q, c, mp.insignia(.026), X, Y - .012, RED_, .9, 7)
        if root == 'knee' and p.mat == 'red':
            c = stamp(q, c, mp.rect(.0100, .20), X, Y, '#D8CBA8', .88, 8)
        if root == 'greave':
            c = stamp(q, c, mp.tri(.022, .020), X, Y + .030, '#4F6A77', .88, 9)
            c = stamp(q, c, mp.rect(.20, .0050), X, Y - .058, RED_, .85, 10)
        return np.where(out[:, None], c, c0), r, m, b
    if root == 'toecap':
        c, r, m, b = armour(q, '#8F8A80', sd, False)
        return c, np.full(len(q.u), .46, np.float32), .75, b
    if root == 'armband':
        c, r, m, b = cloth(q, '#B0483A', sd, .0028)
        return mix(c, flat(q, '#D8CBA8'), sst(.0050, .0042, np.abs(q.u - .5) * np.ptp(p.C[..., 0])) * .85), r, m, b
    # everything else by the material of each face
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    MET = {'steel': ('#8C877C', .45, .85), 'frame': ('#5F5B55', .58, .55), 'bronze': ('#9A7A42', .42, .80), 'chrome': ('#B0ADA4', .25, .95), 'dark': ('#2E2C2A', .70, .30)}
    LEA = {'leather': '#7A4A30', 'strap': '#52341F', 'belt': '#653D26'}
    PAI = {'ivory': '#D2C5A8', 'cream': '#C4B594', 'red': '#A0483A', 'blue': '#5E7C92', 'green': '#75805C'}
    for m in mats:
        k = q.mat == m
        s = Px()
        for a_, b_ in q.__dict__.items():
            setattr(s, a_, b_[k] if isinstance(b_, np.ndarray) else b_)
        if m in MET:
            o = metal(s, *MET[m], sd)
        elif m in LEA:
            o = leather(s, LEA[m], sd, '#A87B52', .9)
            L = np.ptp(p.C[..., 0])
            if np.ptp(s.u) > .5 and L > .012 and p.nc == 1 and n != 'strap':                 # straps: a line of stitches along each edge
                e = np.minimum(np.clip(s.u, 0, 1), 1 - np.clip(s.u, 0, 1)) * L
                if n == 'belt_end':
                    e = np.minimum(np.abs(s.v - .5), np.minimum(s.v, 1 - s.v)) * np.ptp(p.C[..., 1])
                o = (mix(o[0], flat(s, '#C9A46E'), stitch(s, e - .0034, s.x if n == 'belt_end' else s.y, .0046, .0006) * .75), o[1], o[2], None)
        elif m in ('canvas', 'scarf'):
            o = cloth(s, '#9A8961', sd, .0028)
        elif m in ('visor', 'amber'):
            o = (mix(flat(s, '#C4812F'), flat(s, '#7A4416'), sst(.0, .9, np.clip(-s.N[:, 2], 0, 1)) * .5 + .2), .10, 0., None)
        elif m == 'lens':
            o = (flat(s, '#4A2A20'), .10, 0., None)
        elif m == 'rubber':
            o = (shade(s, flat(s, '#2B2927')), .85, 0., None)
        else:
            o = armour(s, PAI.get(m, '#888888'), sd, False)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    return c, r, me_, None
