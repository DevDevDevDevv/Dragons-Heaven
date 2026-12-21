# executed by av_tex.py when the kit is the trooper's (tp_build): how each of his materials is painted.
# The painter's hand is Avocet's - cloth, leather, enamel and metal come from av_paint.py - only the colours and the markings are the Empire's
exec(compile(open(os.path.join(W, 'av_paint.py'), encoding='utf8').read(), 'av_paint.py', 'exec'))
import math, tp_body

GREEN, INDIGO, OCHRE, DEEP, CREAM = '#384E40', '#303B60', '#B8923E', '#2A3D33', '#CFC3A0'


def sun(R):
    """the Empire's mark: a disc inside a ring of eight rays"""
    rays = [mp.tri(R * .30, R * .40).at(-R * .74 * math.sin(a), R * .74 * math.cos(a), math.degrees(a)) for a in np.arange(8) * math.pi / 4]
    return mp.union(mp.disc(R * .36), *rays)


def chevrons(w, h, n=2):
    """rank: bars pointing up"""
    t = h * .22
    one = (mp.rect(w * .62, t).at(-w * .23, 0, 32) | mp.rect(w * .62, t).at(w * .23, 0, -32))
    return mp.union(*[one.at(0, (i - (n - 1) / 2) * h * .46) for i in range(n)])


def part_of(q, k):
    s = Px()
    for a_, b_ in q.__dict__.items():
        setattr(s, a_, b_[k] if isinstance(b_, np.ndarray) else b_)
    return s


def glass(q):
    """the mask's glasses, lit from inside: amber, brightest low down, with a pale glint"""
    c = mix(flat(q, '#B8601E'), flat(q, '#FFC65A'), sst(.30, -.25, q.N[:, 2]))
    return c, np.full(len(q.u), .12, np.float32), 0., None


def paint(q):
    p = q.part
    n = p.name
    mats = set(np.unique(q.mat))
    sd = sum(map(ord, n)) % 97
    root = n.split('_')[0]
    # ---- cloth
    if p.mat == 'coat':
        c, r, m, b = cloth(q, GREEN, sd, .0032, .9)
        if root == 'coat':
            x = (q.v - tp_body.CLOSE) * .95
            s = stitch(q, x + .0050, q.x) + stitch(q, x + .0150, q.x)
            for v0 in (.0, .5, .75):
                e = (((q.v - v0 + .5) % 1) - .5) * .95
                w = sst(.02, .10, q.u) * sst(.80, .72, q.u)
                s = s + (stitch(q, e - .0050, q.x) + stitch(q, e + .0050, q.x)) * w
                c = mix(c, c * .62, np.exp(-(e / .0011) ** 2) * w * .85)
            c = mix(c, flat(q, '#A9B08A'), np.clip(s, 0, 1) * .65)
        if root == 'sleeve':
            e = (q.v - .75) * .38
            c = mix(c, flat(q, '#A9B08A'), (stitch(q, e - .004, q.x) + stitch(q, e + .004, q.x)) * .6)
            c = mix(c, c * .62, np.exp(-(e / .0011) ** 2) * .85)
            d = (1 - q.u) * .48                                                                  # the cuff: indigo, piped in cream
            k = sst(.062, .060, d)
            c = mix(c, c * (lin(INDIGO) / lin(GREEN)), k * .92)
            c = mix(c, flat(q, CREAM), sst(.0020, .0012, np.abs(d - .064)) * .8)
        if root == 'skirt':
            c, out, e = hem(q, c, '#A9B08A', .010)
            d = (1 - q.u) * np.ptp(p.C[..., 0])                                                  # a broad indigo border above the hem, piped in cream
            k = sst(.058, .056, d) * sst(.022, .024, d) * out
            c = mix(c, c * (lin(INDIGO) / lin(GREEN)), k * .92)
            for a_ in (.0195, .0605):
                c = mix(c, flat(q, CREAM), sst(.0019, .0011, np.abs(d - a_)) * .8 * out)
            c = np.where(out[:, None], c, mix(c * .70, flat(q, INDIGO) * .8, .45))                  # the lining
        if root == 'collar':
            c, out, e = hem(q, c, CREAM, .006)
            L = np.ptp(p.C[..., 1]) / 2                                                           # collar patches in indigo at the throat
            v = np.where(out, q.v * 2, .5)
            k = sst(.046, .044, np.minimum(v, 1 - v) * L) * sst(.004, .006, e) * out
            c = mix(c, c * (lin(INDIGO) / lin(GREEN)), k * .92)
            c = np.where(out[:, None], c, c * .6)
        return c, r, m, b
    if p.mat == 'trouser':
        c, r, m, b = cloth(q, INDIGO, sd, .0026, 1.15)
        if root == 'leg':
            vo = np.where(q.v > .5, q.v - 1, q.v) * .50
            c = mix(c, c * .66, np.exp(-(vo / .0011) ** 2) * .85)
            c = mix(c, flat(q, '#BFA35A'), sst(.0150, .0138, np.abs(vo)) * sst(.0040, .0052, np.abs(vo)) * .80 * sst(-.6, -.1, fbm(q.P, 50., 3, 7)))      # the stripe down the leg
        return c, r, m, b
    if p.mat == 'hood':
        c, r, m, b = cloth(q, '#30322E', sd, .0020, .30, .80)
        return c, r, m, b
    if p.mat == 'glove':
        return leather(q, '#34261E', sd, '#6B5038', .8)
    if p.mat == 'leather' and p.group == 'Cloth':
        c, r, m, b = leather(q, '#33251D', sd, '#6A503A', .7)
        if root == 'boot':
            c = mix(c, flat(q, '#A88A5E'), stitch(q, np.abs((q.v - .75) * .36) - .0085, q.x) * (q.chart == 0) * .7)
        return c, r, m, b
    if p.mat == 'rubber' and p.group == 'Cloth':
        c = flat(q, '#2A2725') * (1 + .15 * fbm(q.P, 40., 3, 2))[:, None]
        return mix(c, flat(q, '#8E7350'), sst(.030, .004, q.P[:, 2]) * .55 + .12), .9, 0., None
    # ---- plates: enamel that chips at the rim, with the unit's markings
    if p.mat in ('plate', 'plate2') and root in ('breast', 'back', 'pauldron', 'vambrace', 'knee', 'greave', 'mask') and mats <= {p.mat}:
        c, r, m, b = armour(q, {'plate': OCHRE, 'plate2': DEEP}[p.mat], sd)
        e, out, v = edge(q)
        L, Wd = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
        c0 = c.copy()
        INK_ = '#2E2B26'
        if root in ('breast', 'back'):                             # u runs upwards here, and v from his left to his right
            X, Y = -(v - .5) * Wd, (q.u - .5) * L
            if root == 'breast':
                c = stamp(q, c, sun(.052), X, Y - .040, DEEP, .92, 1)
                c = stamp(q, c, mp.rect(.24, .0070), X, Y + .046, DEEP, .88, 2)
                c = stamp(q, c, mp.text(41, 5, .0075), X + .060, Y + .028, INK_, .85, 3)
            else:
                c = stamp(q, c, mp.rect(.26, .0070), X, Y + .090, DEEP, .88, 4)
        else:
            X, Y = (v - .5) * Wd * (-1 if n.endswith('_r') else 1), -(q.u - .5) * L
            if n == 'pauldron_1':
                c = stamp(q, c, mp.number('14', .044), X, Y + .006, DEEP, .92, 5)
                c = stamp(q, c, mp.rect(.26, .0060), X, Y + .046, DEEP, .88, 6)
            if n == 'pauldron_1_r':
                c = stamp(q, c, chevrons(.062, .050), X, Y + .004, DEEP, .92, 7)
                c = stamp(q, c, mp.rect(.26, .0060), X, Y + .046, DEEP, .88, 8)
            if n.startswith('pauldron_2'):
                c = stamp(q, c, mp.rect(.30, .0050), X, Y - .020, OCHRE, .85, 9)
            if root == 'knee':
                c = stamp(q, c, mp.disc(.011), X, Y - .010, DEEP, .9, 10)
            if root == 'greave':
                c = stamp(q, c, mp.rect(.0090, .16), X, Y, DEEP, .86, 11)
            if root == 'vambrace':
                c = stamp(q, c, mp.stripes(.070, .014, .0130, 45), X, Y + .050, DEEP, .85, 12)
        return np.where(out[:, None], c, c0), r, m, b
    if root == 'toecap':
        c, r, m, b = armour(q, '#8F8A80', sd, False)
        return c, np.full(len(q.u), .46, np.float32), .75, b
    # ---- everything else by the material of each face
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    MET = {'steel': ('#8C877C', .45, .85), 'frame': ('#4F5049', .58, .55), 'bronze': ('#9A7A42', .42, .80), 'chrome': ('#B0ADA4', .25, .95), 'dark': ('#2B2C29', .70, .30)}
    LEA = {'leather': '#4E3424', 'strap': '#3A2618', 'belt': '#4A2F20', 'liner': '#3F3328'}
    PAI = {'plate': OCHRE, 'plate2': DEEP}
    for m in mats:
        k = q.mat == m
        s = part_of(q, k)
        if m in MET:
            o = metal(s, *MET[m], sd)
        elif m in LEA:
            o = leather(s, LEA[m], sd, '#8A6A48', .9)
            L = np.ptp(p.C[..., 0])
            if np.ptp(s.u) > .5 and L > .012 and p.nc == 1:                                      # straps: a line of stitches along each edge
                e = np.minimum(np.clip(s.u, 0, 1), 1 - np.clip(s.u, 0, 1)) * L
                o = (mix(o[0], flat(s, '#B8935E'), stitch(s, e - .0034, s.y, .0046, .0006) * .75), o[1], o[2], None)
        elif m == 'canvas':
            o = cloth(s, '#8E8460', sd, .0028)
        elif m == 'lens':
            o = glass(s)
        elif m in ('hose', 'rubber'):
            o = (shade(s, flat(s, '#2B2927') * (1 + .12 * fbm(s.P, 60., 3, 5))[:, None]), .80, 0., None)
        else:
            o = armour(s, PAI.get(m, '#888888'), sd, False)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    if root == 'helmet' and n == 'helmet':
        # the company's number on both sides, a green stripe along the comb
        k = q.mat == 'plate'
        L, Cc = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1])
        Y = (q.u - .50) * L
        for vo, sd_ in ((((q.v + .5) % 1) - .5, 21), (q.v - .5, 22)):
            c = np.where(k[:, None], stamp(q, c, mp.number('14', .042), -vo * Cc, Y, DEEP, .92, sd_), c)
        st = sst(.0085, .0070, np.abs(q.P[:, 0])) * sst(1.665, 1.680, q.P[:, 2]) * k * sst(-.60, -.30, fbm(q.P, 60., 3, 31))
        c = mix(c, flat(q, DEEP), st * .9)
    return c, r, me_, None
