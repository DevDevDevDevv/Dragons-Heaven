"""wr_tex.py -- <garment+garment...> [size factor]     paints garments
Every garment is painted four times: without dye, and with each of its three dyes at full strength. What the dyes add goes into <name>_B (main, second, trim), the rest into <name>_A;
the game puts A + B.r Main + B.g Second + B.b Trim together, so a garment can have any colour. Also <name>_ORM, <name>_N and the chart coordinates <name>.uv in WORK"""
import os, sys, time, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
from mathutils.bvhtree import BVHTree
import ck, mkblend as mb, mkpaint as mp, wr_wear as W, av_hair, av_head, av_body
from mkpaint import sst, hexs
a = sys.argv[sys.argv.index('--') + 1:]
BSCALE = 1.8
BIG = dict(LongSkirt=2048, MidiSkirt=2048, **{n: 2048 for n in 'LinenShirt RolledShirt WrapBlouse HighNeck ServiceShirt WorkTop StraightTrousers WideTrousers CargoTrousers WorkTrousers DesertPoncho DusterCoat LeatherJacket FieldCoat WorkVest Pack'.split()})
_c = {}


def keep(f):
    """noise on the same points is worked out once, though a garment is painted four times"""
    def g(P, fr, *r, **k):
        key = (f.__name__, id(P), len(P), str(fr), str(r), str(k))
        if P is not _c.get('P'):
            return f(P, fr, *r, **k)
        if key not in _c:
            _c[key] = f(P, fr, *r, **k)
        return _c[key]
    return g


fbm, noise = keep(mp.fbm), keep(mp.noise)
exec(compile(open(os.path.join(TOOLS, 'av_paint.py'), encoding='utf8').read(), 'av_paint.py', 'exec'))
C1 = 'cloth'
KIND = dict(WideHat=dict(main='straw'), FieldCap={}, Headset=dict(main='paint', second='paint', trim='paint'), HighNeck=dict(main='knit', second='knit'), WorkTop=dict(main='canvas', second='quilt'), LinenShirt=dict(main='linen'), RolledShirt={}, ServiceShirt=dict(main='canvas'),
            CargoTrousers=dict(main='canvas'), WorkTrousers=dict(main='canvas', second='quilt', trim='web'), WideTrousers=dict(main='linen'), LowShoes=dict(main='leather', second='leather'), AnkleBoots=dict(main='leather'), FieldBoots=dict(main='leather', second='leather'),
            Sandals=dict(main='leather', second='leather'), WorkBoots=dict(main='canvas', second='paint', trim='web'), WorkGloves=dict(main='leather', second='canvas', trim='web'), HandWraps=dict(main='linen'), DusterCoat=dict(main='canvas', second='canvas'), LeatherJacket=dict(main='leather', second='knit'),
            FieldCoat=dict(main='canvas', second='canvas'), WorkVest=dict(main='quilt', second='canvas', trim='shine'), ShortScarf=dict(main='linen'), Necklace=dict(main='paint', second='paint'), LeatherBelt=dict(main='leather', second='leather'), Sash=dict(main='silk'), ToolBelt=dict(main='web', second='canvas', trim='paint'),
            RoundGlasses=dict(main='metal', second='metal'), WorkVisor=dict(main='paint', trim='paint'), DustMask=dict(main='linen'), Satchel=dict(main='leather', second='leather'), Pack=dict(main='canvas', second='leather', trim='quilt'), HeadWrap=dict(main='linen', second='linen'), DesertPoncho=dict(main='wool', second='wool', trim='wool'))
PANEL = 'pocket flap epaulette lapel knee_pad pad end knot mask vest stripe sash_end0 sash_end1'.split()


def fabric(kind, q, col, sd):
    """one kind of stuff in one colour. Everything in here must stay proportional to the colour plus something fixed"""
    d = .45
    if kind in ('cloth', 'silk'):
        c, r, m, b = cloth(q, col, sd, .0024, d if kind == 'cloth' else .15, .92 if kind == 'cloth' else .55)
    elif kind == 'linen':
        c, r, m, b = cloth(q, col, sd, .0034, d)
        s = noise(q.P, (300, 300, 24), sd + 40) * .5 + noise(q.P, (24, 24, 300), sd + 41) * .5                        # uneven yarn
        c = c * (1 + .10 * s)[:, None]
    elif kind == 'canvas':
        c, r, m, b = cloth(q, col, sd, .0030, d)
        c = c * (1 + .05 * np.sin((q.x + q.y) * 2 * np.pi / .0042))[:, None]                                                   # twill
    elif kind == 'wool':
        c, r, m, b = cloth(q, col, sd, .0048, d)
        c = c * (1 + .09 * noise(q.P, 240., sd + 44))[:, None]
    elif kind == 'knit':
        c, r, m, b = cloth(q, col, sd, .0040, d * .6)
        w = np.cos(q.y * 2 * np.pi / .0095)                                                                      # ribs
        c = c * (1 + .17 * np.clip(w, -1, .6))[:, None]
        b = np.stack([0 * w, np.sin(q.y * 2 * np.pi / .0095) * .30], 1) + b
    elif kind == 'quilt':
        c, r, m, b = cloth(q, col, sd, .0026, d)
        f = q.x / .024
        g = np.abs(f % 1 - .5) * 2                                                                             # stitched in channels
        c = mix(c, c * .62, sst(.86, .99, g) * .9)
        c = mix(c, c * 1.10 + .02, sst(.6, .0, g) * .5)
        b = np.stack([-np.sin(f * 2 * np.pi) * .28, 0 * f], 1) + b
    elif kind == 'web':                                                                                      # woven strap
        c, r, m, b = cloth(q, col, sd, .0020, d)
        c = c * (1 + .10 * np.sign(np.sin(q.y * 2 * np.pi / .0050)) * np.sign(np.sin(q.x * 2 * np.pi / .0050)))[:, None]
    elif kind == 'shine':                                                                                    # the reflecting band
        c = flat(q, col) * (1 + .04 * np.sign(np.sin((q.x + q.y) * 2 * np.pi / .006)) * np.sign(np.sin((q.x - q.y) * 2 * np.pi / .006)))[:, None]
        c = mix(c, c * .62, sst(.0, .55, fbm(q.P, 24., 3, sd)) * .35)
        return shade(q, c), np.full(len(q.u), .35, np.float32), .15, None
    elif kind == 'straw':
        c = flat(q, col)
        k = q.x / .0056
        row = np.floor(k)
        g = np.abs(k % 1 - .5) * 2                                                                             # braids laid in rings
        t = np.sin((q.y / .0060 + row * .5) * 2 * np.pi + (k % 1) * 3)
        c = c * (1 + .10 * t + .10 * mp.hash01(row.astype(np.int64) & 255, 3) - .05 + .07 * fbm(q.P, 30., 3, sd))[:, None]
        c = mix(c, c * .52, sst(.70, 1., g) * .85)
        b = np.stack([-np.sin(k * 2 * np.pi) * .30, .10 * np.cos((q.y / .0060 + row * .5) * 2 * np.pi)], 1)
        return shade(q, c), np.full(len(q.u), .85, np.float32), 0., b
    elif kind == 'leather':
        c = flat(q, col)
        c = c * (1 + .14 * fbm(q.P, 14., 3, sd))[:, None]
        g = noise(q.P, 420., sd + 3)
        c = c * (1 + .05 * g)[:, None]
        rr = np.clip(q.h / .12, -1, 1)
        sc = sst(.10, .65, fbm(q.P, (46, 46, 30), 3, sd + 5))
        c = mix(c, c * 1.45 + .07, np.clip(np.clip(rr, 0, 1) * .8 + sc * .30, 0, .85))
        c = mix(c, c * .50, np.clip(-rr, 0, 1) * .8)
        k = sst(.22, .0, q.P[:, 2]) * (.25 + .5 * sst(-.2, .6, fbm(q.P, 12., 3, sd + 8)))
        c = mix(c, flat(q, '#B09066'), np.clip(k, 0, .42))
        bump = np.stack([noise(q.P, 380., sd + 31), noise(q.P, 380., sd + 32)], 1) * .05
        return shade(q, c), np.clip(.56 + .12 * g + .1 * sc, .35, .9), 0., bump
    elif kind == 'metal':
        return metal(q, col, .40, .80, sd)
    else:                                                                                                    # paint on something hard
        c, r, m, b = armour(q, col, sd, False)
        return c, np.clip(r - .12, .25, .9), m, b
    return c, r, m, b


def seams(g, q, c, dye, sd):
    """what is sewn: lines, stitches and marks, by the name of the piece"""
    p = q.part
    n = p.name.split('_x')[0].replace('_r', '')
    thread = lambda k: c_ + (dye['trim'] * .85 + .06 - c_) * k[:, None]
    line = lambda d, w=.0011: np.exp(-(d / w) ** 2)
    L, Wd = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1])
    c_ = c
    two = g in ('ServiceShirt', 'WorkTop', 'CargoTrousers', 'WorkTrousers', 'FieldCoat', 'LeatherJacket', 'DusterCoat')
    if n == 'torso':
        for v0 in (.0, .5):
            e = ((q.v - v0 + .5) % 1 - .5) * .88
            c_ = mix(c_, c_ * .66, line(e) * sst(.86, .80, q.u) * .8)
            c_ = thread((stitch(q, e - .0045, q.x) + (stitch(q, e + .0045, q.x) if two else 0)) * sst(.86, .80, q.u) * .55)
        if g not in ('HighNeck', 'WrapBlouse', 'WorkTop'):                                                          # the yoke across the shoulders
            back = sst(.10, .14, np.abs(((q.v - .25 + .5) % 1) - .5))
            e = (q.u - .775 - .03 * np.cos((q.v - .75) * 4 * np.pi)) * L
            c_ = mix(c_, c_ * .64, line(e) * back * .85)
            c_ = thread(stitch(q, e - .0045, q.y) * back * .6)
        if g == 'LeatherJacket':
            for u0 in (.46,):
                e = (q.u - u0 - .05 * np.abs(((q.v - .75 + .5) % 1) - .5)) * L
                bk = sst(.24, .22, np.abs(((q.v - .75 + .5) % 1) - .5))
                c_ = mix(c_, c_ * .60, line(e, .0014) * bk * .9)
    elif n in ('sleeve',):
        e = (q.v - .75) * .38
        c_ = mix(c_, c_ * .66, line(e) * .8)
        c_ = thread(stitch(q, e - .0042, q.x) * .55)
    elif n in ('leg', 'legs_in', 'hem') and g not in ('MidiSkirt',):
        vo = np.where(q.v > .5, q.v - 1, q.v) * .50
        c_ = mix(c_, c_ * .66, line(vo) * .85)
        if two:
            c_ = thread((stitch(q, vo - .0048, q.x) + stitch(q, vo + .0048, q.x)) * .65)
        else:
            c_ = thread(stitch(q, vo - .0042, q.x) * .5)
        vi = (q.v - .5) * .50
        c_ = mix(c_, c_ * .74, line(vi) * .7)
        if n == 'leg' and g in ('StraightTrousers', 'CargoTrousers', 'WideTrousers', 'WorkTrousers'):
            e = ((vo - .070) * .5 + (q.u - .115) * .75 * .87)                                              # the slanted mouth of a pocket
            k = sst(.034, .030, np.abs(vo - .045)) * sst(.0, .008, vo - .004)
            c_ = mix(c_, c_ * .55, line(e, .0014) * k * .9)
            c_ = thread(stitch(q, e - .0060, q.y) * k * .7)
    if n == 'hem' and g not in ('WideTrousers',):
        e = (1 - q.u) * L
        c_ = thread(stitch(q, e - .022, q.y) * .6)
        c_ = mix(c_, c_ * .74, line(e - .0245, .0010) * .6)
    if n in PANEL and p.nc == 1:
        e, out, v = edge(q)
        al = np.where(np.minimum(q.u, 1 - q.u) * L < np.minimum(v, 1 - v) * Wd / 2, q.y, q.x)
        c_ = mix(c_, c_ * 1.15 + .02, sst(.0030, .0005, e) * .7)
        c_ = mix(c_, c_ * .74, sst(.0014, .0004, np.abs(e - .0085)) * .55 * out)
        c_ = thread(stitch(q, e - .0060, al) * out * .7)
    elif n in ('cuff', 'band', 'rib', 'collar', 'strap', 'strap2', 'belt', 'sash', 'tie', 'ankle', 'strap_far') and p.nc == 1 and L > .012 and KIND.get(g, {}).get('second') != 'knit':
        e = np.minimum(np.clip(q.u, 0, 1), 1 - np.clip(q.u, 0, 1)) * L
        c_ = thread(stitch(q, e - .0045, q.y) * .6)
        c_ = mix(c_, c_ * 1.12 + .02, sst(.0025, .0004, e) * .5)
    elif n in ('front_band', 'placket'):
        e = np.minimum(q.v % 1, 1 - q.v % 1) * Wd
        c_ = thread(stitch(q, e - .0040, q.x) * .5)
    if g == 'DesertPoncho' and n == 'cape':                                                             # woven borders
        d = (.80 - q.u) * L
        z_ = np.abs((q.v * 46) % 1 - .5) * .030
        T_, S_ = dye['trim'] * .92, dye['second'] * .92
        for a_, w, D in ((.020, .0060, T_), (.040, .0022, S_), (.066, .0022, S_), (.078, .0050, T_)):
            c_ = c_ + (D * q.lum - c_) * sst(w + .0006, w - .0006, np.abs(d - a_))[:, None] * .9
        c_ = c_ + (T_ * q.lum - c_) * sst(.0030, .0018, np.abs(d - .045 - z_ * .55))[:, None] * .9
        e = (1 - q.u) * L
        fr_ = sst(.030, .026, e) * sst(.55, .75, np.abs(((q.y / .0058) % 1) - .5) * 2)                              # and a fringe drawn at the edge
        c_ = mix(c_, c_ * .55, fr_)
        c_ = c_ + (T_ * q.lum - c_) * sst(.0030, .0022, np.abs(e - .034))[:, None] * .9
    if g in ('LongSkirt', 'MidiSkirt') and n in ('skirt',):
        d = ((.87 if g == 'LongSkirt' else .94) - q.u) * L
        S_ = dye['second'] * .92
        for a_, w in ((.012, .0040), (.024, .0016)):
            c_ = c_ + (S_ * q.lum - c_) * sst(w + .0006, w - .0006, np.abs(d - a_))[:, None] * .9
        v_ = (q.v * (9 if g == 'LongSkirt' else 8)) % 1
        c_ = mix(c_, c_ * .74, line((v_ - .5) * .11) * sst(-.02, .02, d) * .7)
    if g in ('ShortScarf', 'HeadWrap') and n == 'end':
        d = (1 - q.u) * L
        for a_, w in ((.012, .0020), (.052, .0020), (.060, .0012)):
            c_ = c_ + (dye['trim'] * q.lum * .9 - c_) * sst(w + .0005, w - .0005, np.abs(d - a_))[:, None] * .85
    if g == 'DustMask':
        c_ = thread(stitch(q, (q.u - .5) * L, q.y) * .5)
    return c_


HARD = {'steel': ('#8C877C', .45, .85), 'frame': ('#5F5B55', .58, .55), 'bronze': ('#A8863F', .40, .80)}


def paint_g(g, q, dye):
    p = q.part
    sd = sum(map(ord, p.name.split('_')[0])) % 97
    n_ = len(q.u)
    c, r, me_, bump = np.zeros((n_, 3), np.float32), np.zeros(n_, np.float32), np.zeros(n_, np.float32), np.zeros((n_, 2), np.float32)
    P_all = q.P
    for m in np.unique(q.mat):
        k = q.mat == m
        s = Px()
        if k.all():
            s.__dict__.update(q.__dict__)
        else:
            for a_, b_ in q.__dict__.items():
                setattr(s, a_, b_[k] if isinstance(b_, np.ndarray) else b_)
            kk = (id(P_all), m)
            s.P = _c.setdefault(('sub', kk), s.P)
        _c['P'] = s.P
        s.lum = np.ones((len(s.u), 1), np.float32)
        if m in dye:
            kd = KIND.get(g, {}).get(m, C1)
            o = fabric(kd, s, dye[m], sd)
            s.lum = fabric(kd, s, np.ones(3), sd)[0].mean(1, keepdims=True) - fabric(kd, s, np.zeros(3), sd)[0].mean(1, keepdims=True)
            o = (seams(g, s, o[0], dye, sd), *o[1:])
        elif m in HARD:
            o = metal(s, *HARD[m], sd)
        elif m == 'skin':
            t = flat(s, SKIN)
            o = (t * mix(flat(s, '#FFFFFF'), flat(s, SH_K), sst(.56, .48, s.ao) * .8), .58, 0., None)
        elif m == 'sole':
            t = flat(s, '#2E2A27') * (1 + .15 * fbm(s.P, 40., 3, 2))[:, None]
            o = (mix(t, flat(s, '#8E7350'), sst(.030, .004, s.P[:, 2]) * .45 + .08), .9, 0., None)
        elif m == 'strap' or m == 'leather':
            o = fabric('leather', s, '#52341F' if m == 'strap' else '#7A4A30', sd)
        elif m == 'lining':
            o = cloth(s, '#3A3430', sd, .0026, .3)
        elif m == 'glass':
            o = (mix(flat(s, '#C4742A'), flat(s, '#6E3A18'), np.clip(.5 - s.u, 0, 1)), .10, 0., None)
        elif m == 'lamp':
            o = (flat(s, '#FFC05A'), .3, 0., None)
        elif m == 'rubber':
            o = (shade(s, flat(s, '#2B2927')), .85, 0., None)
        else:
            t = {'cord': '#D8CBA8', 'horn': '#4A3A2C'}[m]
            o = (shade(s, flat(s, t) * (1 + .12 * fbm(s.P, 60., 2, sd))[:, None]), .7, 0., None)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
        if o[3] is not None:
            bump[k] = o[3]
    return c, r, me_, bump


def relief(p):
    """master normals, and how strongly the surface bulges (+) or folds in (-) at each vertex"""
    N, E = p.normals(), np.concatenate([p.F[:, [i, (i + 1) % 4]] for i in range(4)])
    E = np.concatenate([E, E[:, ::-1]])
    d = p.V[E[:, 1]] - p.V[E[:, 0]]
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-7
    n = len(p.V)
    w = np.bincount(E[ok, 0], minlength=n)
    h = np.bincount(E[ok, 0], -np.sum(d[ok] * N[E[ok, 0]], 1) / L[ok], n) / np.maximum(w, 1)
    for _ in range(2):
        h = (h + np.bincount(E[:, 0], h[E[:, 1]], n)) / (1 + np.bincount(E[:, 0], minlength=n))
    return N, h


def one(g, SIZE):
    t0 = time.time()
    G = W.build(g, 1., False)
    by = {p.name: p for p in G}
    twin = {}
    for p in G:                                                             # a right piece shares the paint of the left one
        q = by.get(p.name.replace('_r', '', 1)) if '_r' in p.name else None
        if q is not None and q is not p and q.nc == p.nc and len(q.F) == len(p.F) and abs(np.ptp(q.C[..., 0]) - np.ptp(p.C[..., 0])) < 1e-6:
            twin[p.name] = q.name
    lay, R, key = {}, [], []
    for p in G:
        if p.name in twin:
            continue
        mn, mx = np.full((p.nc, 2), 1e9), np.full((p.nc, 2), -1e9)
        for c in range(4):
            np.minimum.at(mn, p.K, p.C[:, c])
            np.maximum.at(mx, p.K, p.C[:, c])
        for k in range(p.nc):
            if mx[k, 0] >= mn[k, 0]:
                R.append(np.maximum((mx[k] - mn[k]) * p.dens, .0008))
                key.append((p.name, k, mn[k], p.dens))
    pad = 12 / SIZE
    sc, pos, rot = mb.pack(R, pad)
    for (n, k, m, d), q, r in zip(key, pos, rot):
        lay[n, k] = (m, d * sc, q + pad / 2, bool(r))

    def to_uv(p, C):
        out = np.zeros_like(C)
        n = twin.get(p.name, p.name)
        for k in range(p.nc):
            f = p.K == k
            if f.any() and (n, k) in lay:
                m, s, q, r = lay[n, k]
                c = (C[f] - m) * s
                out[f] = (c[..., ::-1] if r else c) + q
        return out
    for p in G:
        p.T = to_uv(p, p.C)
    pickle.dump({p.name: p.T for p in G}, open(os.path.join(WORK, g + '.uv'), 'wb'))
    # shade: from the pieces of the garment itself, and from a body under it
    regs = {p.region for p in G}
    trees = {}

    def tree(region):                                                       # of two parts that are never seen together, neither shades the other
        other = 'Tail' if region == 'Body' else region[:-3] if region.endswith('Alt') else region + 'Alt'     # a shirt that is tucked in has no tail
        other = other if other in regs else None
        if other not in trees:
            Q = [p for p in G if p.region != other]
            off = np.cumsum([0] + [len(p.V) for p in Q])
            Fa = [[int(i) + o for i in dict.fromkeys(f)] for p, o in zip(Q, off) for f in p.F.tolist()]
            trees[other] = BVHTree.FromPolygons(np.concatenate([p.V for p in Q]).tolist(), [f for f in Fa if len(f) > 2])
        return trees[other]
    i = np.arange(24) + .5
    ph = i * 2.399963
    DIRS = np.stack([np.sqrt(i / 24) * np.cos(ph), np.sqrt(i / 24) * np.sin(ph), np.sqrt(1 - i / 24)], 1)
    P_ = [p for p in G if p.name not in twin]
    for p in P_:
        p.N = p.normals()
        tt = ck.unit(np.cross(p.N, np.where(np.abs(p.N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])))
        bb = np.cross(p.N, tt)
        O = p.V + p.N * .0012
        D = tt[:, None] * DIRS[None, :, :1] + bb[:, None] * DIRS[None, :, 1:2] + p.N[:, None] * DIRS[None, :, 2:]
        ao, reach, bvh = np.empty(len(O)), .14, tree(p.region)
        for j in range(len(O)):
            s, o = 0., O[j].tolist()
            for d in D[j].tolist():
                h = bvh.ray_cast(o, d, reach)[3]
                s += 1. if h is None else min(1., h / reach) ** 1.5 * .8
            ao[j] = s / 24
        p.ao = ao
        f, k = ck.tris(p.F)
        p.tf, p.tk = f, k
        vi = p.F[f[:, None], k]
        me = bpy.data.meshes.new(p.name)
        me.from_pydata(p.V.tolist(), [], vi.tolist())
        me.uv_layers.new(name='UV').data.foreach_set('uv', p.T[f[:, None], k].reshape(-1, 2).astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(vi), bool))
        me.normals_split_custom_set(p.N[vi].reshape(-1, 3).tolist())
        me.calc_tangents()
        t, s = np.empty(len(me.loops) * 3), np.empty(len(me.loops))
        me.loops.foreach_get('tangent', t)
        me.loops.foreach_get('bitangent_sign', s)
        p.tan, p.sg = t.reshape(-1, 3, 3), s.reshape(-1, 3)
        bpy.data.meshes.remove(me)
    MASTER = {p.name: p for p in W.build(g, 3., False)}
    n = SIZE * SIZE
    A_, B_, orm, nrm, mask = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, bool)
    I3 = np.zeros(3, np.float32), np.ones(3, np.float32)
    for p in P_:
        f, k = p.tf, p.tk
        vi = p.F[f[:, None], k]
        pix, idx, (P, N, uv, C, ao, Tn, sg) = ck.raster(SIZE, p.T[f[:, None], k] * SIZE, p.P0[vi], p.N[vi], p.U[f[:, None], k], p.C[f[:, None], k], p.ao[vi][..., None], p.tan, p.sg[..., None])
        if not len(pix):
            continue
        q = Px()
        q.part, q.P, q.u, q.v, q.x, q.y, q.ao = p, P, uv[:, 0], uv[:, 1], C[:, 0], C[:, 1], ao[:, 0]
        q.chart, q.mat = p.K[f][idx], p.M[f][idx]
        Nm, h = ck.unit(N), np.zeros(len(pix), np.float32)
        m = MASTER.get(p.name)
        if m is not None and m.nc == p.nc:
            mN, mh = relief(m)
            mC, live = m.C.copy(), np.zeros(p.nc, bool)
            for c in range(p.nc):
                a_, s = p.K == c, m.K == c
                if not s.any() or not a_.any() or np.ptp(p.U[a_][..., 0]) < 1e-9:
                    continue
                live[c] = True
                for ax in (0, 1):
                    us, ii = np.unique(p.U[a_][..., ax].ravel(), return_index=True)
                    mC[s, :, ax] = np.interp(m.U[s][..., ax], us, p.C[a_][..., ax].ravel()[ii])
            mf, mk = ck.tris(m.F)
            a_ = live[m.K[mf]]
            if a_.any():
                mf, mk = mf[a_], mk[a_]
                mv = m.F[mf[:, None], mk]
                px2, _, (n2, h2) = ck.raster(SIZE, to_uv(m, mC)[mf[:, None], mk] * SIZE, mN[mv], mh[mv][..., None])
                if len(px2):
                    at = np.minimum(np.searchsorted(px2, pix), len(px2) - 1)
                    hit = px2[at] == pix
                    hit &= np.sum(n2[at] * N, 1) > .2
                    Nm[hit] = ck.unit(n2[at[hit]])
                    h[hit] = h2[at[hit], 0]
        q.N, q.h = Nm.astype(np.float32), h
        _c.clear()
        dy = lambda on: {d: I3[1] if d == on else I3[0] for d in ('main', 'second', 'trim')}
        c, r, me_, bump = paint_g(g, q, dy(None))
        A_[pix] = c
        for j, d in enumerate(('main', 'second', 'trim')):
            B_[pix, j] = (paint_g(g, q, dy(d))[0] - c).mean(1) / BSCALE
        Bt = np.cross(N, Tn) * np.sign(sg)
        ts = ck.unit(np.stack([np.sum(Nm * Tn, 1), np.sum(Nm * Bt, 1), np.sum(Nm * N, 1)], 1))
        ts[:, 2] = np.maximum(ts[:, 2], .12)
        ts[:, :2] += bump
        mask[pix] = True
        orm[pix] = np.stack([np.clip(q.ao * 1.12, 0, 1), r, me_], 1)
        nrm[pix] = ck.unit(ts) * .5 + .5
    for nm, arr in (('A', A_), ('B', B_), ('ORM', orm), ('N', nrm)):
        im = mp.fill(arr.reshape(SIZE, SIZE, 3), mask.reshape(SIZE, SIZE))
        mp.save_png(f'{WEAR}/Textures/T_Wear_{g}_{nm}.png', (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))
    print('TEX', g, SIZE, len(R), 'charts', round(SIZE * sc / 1000, 2), 'px/mm, filled', round(float(mask.mean()), 2), 'most dye', round(float(B_.max() * BSCALE), 2), round(time.time() - t0), 's', flush=True)


for g in a[0].split('+'):
    one(g, int(BIG.get(g, 1024) * (float(a[1]) if len(a) > 1 else 1)))
