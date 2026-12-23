# executed by av_tex.py when the kit is a weapon's (wp_build): how the salvage hook is painted.
# The painter's hand is Avocet's - leather, cloth and metal come from av_paint.py - so what she carries looks like what she wears
exec(compile(open(os.path.join(W, 'av_paint.py'), encoding='utf8').read(), 'av_paint.py', 'exec'))
import wp_hook as WH

RED, CREAM, SAND = '#93483A', '#CFC4AC', '#B8986A'


def part_of(q, k):
    s = Px()
    for a_, b_ in q.__dict__.items():
        setattr(s, a_, b_[k] if isinstance(b_, np.ndarray) else b_)
    return s


def along(q, b):
    """a bump that runs along the chart's first coordinate, whichever way the chart was laid into the atlas"""
    z = np.zeros_like(b)
    return np.stack([z, b] if lay[q.part.name, 0][3] else [b, z], 1).astype(np.float32)


def wood(q, seed):
    """ash, oiled by years of hands: long grain, dark pores, pale where it is held, and her red band between the grips"""
    z = q.P[:, 2]
    c = flat(q, '#80634A')
    g = fbm(q.P, (150., 150., 4.), 3, seed)
    c *= (1 + .17 * g)[:, None]
    c = mix(c, c * .66, sst(.30, .80, noise(q.P, (520., 520., 20.), seed + 2)) * .45)                      # pores
    c = mix(c, flat(q, '#B59669'), sst(.15, .80, fbm(q.P, (26., 26., 5.), 2, seed + 5)) * .30)            # rubbed pale
    k = sst(.742, .745, z) * sst(.900, .897, z)                                                        # the band, flaking
    worn = sst(-.60, -.15, fbm(q.P, 55., 3, 17))
    c = mix(c, flat(q, RED) * (1 + .10 * g)[:, None], k * worn * .93)
    for a_ in (.7545, .8875):
        c = mix(c, flat(q, CREAM), sst(.0030, .0022, np.abs(z - a_)) * worn * .85)
    for a_ in (.408, .652, 1.008, 1.252):                                                              # grime gathers against the grips
        c = mix(c, c * .58, np.exp(-((z - a_) / .016) ** 2) * .7)
    c = mix(c, c * .62, sst(1.44, 1.60, z) * .35)                                                      # and soot under the head
    c = mix(c, flat(q, SAND), np.clip(sst(.42, .10, z) * (.35 + .5 * sst(-.3, .6, fbm(q.P, 14., 3, seed + 8))), 0, .6))
    r = np.clip(.52 + .14 * g + .2 * k, .3, .9).astype(np.float32)
    return shade(q, c), r, 0., along(q, np.zeros(len(z)))


def cord(q, seed):
    """tarred cord wound close, turn beside turn"""
    pitch = .0044
    s = (q.x / pitch) % 1
    rise = np.sin(np.pi * s)
    c = flat(q, '#7C6A4C') * (1 + .12 * fbm(q.P, 30., 3, seed))[:, None]
    c *= (.50 + .50 * rise ** .6)[:, None]
    c *= (1 + .10 * noise(q.P, 900., seed + 3))[:, None]                                               # the lay of the fibres
    hand = np.exp(-((q.P[:, 2] - WH.GRIP) / .060) ** 2)
    c = mix(c, flat(q, '#4A3C2C'), hand * .55)                                                         # black where her hand lives
    r = np.clip(.86 - .22 * hand, .4, .95).astype(np.float32)
    return shade(q, c), r, 0., along(q, -np.cos(np.pi * s) * .30)


def strap(q, seed):
    """a leather strap wound slantwise up the shaft, each turn lapping the last"""
    pitch, circ = .024, max(float(np.ptp(q.part.C[..., 1])), 1e-4)
    s = ((q.x + q.y * pitch / circ) / pitch) % 1
    c, r, m, b = leather(q, '#5E3D2A', seed, '#A87B52', 1.1)
    lap = sst(.10, .0, s)
    c = mix(c, c * .45, lap * .85)                                                                     # the shadow under each lap
    c = mix(c, c * 1.25 + .03, sst(.10, .16, s) * sst(.26, .16, s) * .55)                              # and the rubbed edge beside it
    return c, r, m, along(q, (sst(.0, .10, s) - sst(.10, .20, s)) * .22)


def iron(q, seed, col='#5C5A56'):
    """iron left black from the forge: scale in broad dull patches, rust where water stands"""
    c = flat(q, col)
    n = fbm(q.P, 70., 3, seed)
    c *= (1 + .09 * n)[:, None]
    c = mix(c, c * .78, sst(.15, .70, fbm(q.P, 22., 2, seed + 3)) * .45)
    rust = np.clip(sst(.45, .85, fbm(q.P, 48., 3, seed + 9)) * .6 + sst(.62, .30, q.ao) * .5, 0, 1)
    c = mix(c, flat(q, '#74482C'), rust * .42)
    return shade(q, c, .70), np.clip(.62 + .14 * n + .12 * rust, .3, .95).astype(np.float32), .82, None


def forged(q, seed):
    """the same iron, ground bright along its edges and at the point"""
    c, r, m, b = iron(q, seed)
    e = sst(.035, .15, q.h)
    scr = sst(.55, .80, noise(q.P @ ROT, (300., 30., 30.), seed + 12))
    c = mix(c, flat(q, '#BDB7A8'), np.clip(e * .85 + scr * .16, 0, .9))
    return c, np.clip(r - .28 * e, .2, .95).astype(np.float32), m, None


def rag(q, seed):
    """a strip of her scarf's cloth, grey with grease"""
    c, r, m, b = cloth(q, '#8C7B5A', seed, .0024, .4)
    c = mix(c, flat(q, '#4E463C'), sst(-.3, .6, fbm(q.P, 38., 3, seed + 40)) * .70)
    return c, r, m, b


# ------------------------------------------------------------------ the signal pistol
import wp_pistol as WG
PISTOL = ('frame', 'guard', 'grip', 'butt', 'barrel', 'forend', 'forend_iron', 'shell')


def in_gun(P):
    """where a point of the pistol is in the gun's own axes: along the bore, across, up"""
    return P @ WG.RT.T + WG.GRIP


def walnut(q, seed, grain):
    """oiled walnut, dark, with a figure that runs the length of the piece and a shine where the palm sits"""
    A = np.asarray(grain, np.float32)
    A = np.stack([np.cross(A, (0, 1, 0)), np.cross(A, np.cross(A, (0, 1, 0))), A], 1)
    G = q.P @ A
    c = flat(q, '#5B3A26')
    g = fbm(G, (190., 190., 9.), 3, seed)
    f = fbm(G, (60., 60., 6.), 2, seed + 4)
    c *= (1 + .20 * g)[:, None]
    c = mix(c, flat(q, '#2E1C13'), sst(.25, .85, f) * .55)                                             # the dark streaks of the figure
    c = mix(c, c * .62, sst(.40, .85, noise(G, (700., 700., 40.), seed + 2)) * .40)                    # pores
    worn = sst(.02, .12, q.h) * .5 + sst(.2, .8, fbm(q.P, 34., 2, seed + 7)) * .25
    c = mix(c, flat(q, '#8A6242'), np.clip(worn, 0, .6))                                               # rubbed pale on the swell
    r = np.clip(.46 + .16 * g - .16 * worn, .22, .8).astype(np.float32)
    return shade(q, c), r, 0., None


def blued(q, seed, band=None):
    """gun steel, blued once and long since worn grey along every edge; rust in the corners"""
    c = flat(q, '#33363C')
    n = fbm(q.P, 120., 3, seed)
    c *= (1 + .10 * n)[:, None]
    e = np.clip(sst(.02, .10, q.h) * .85 + sst(.62, .86, noise(q.P @ ROT, (420., 40., 40.), seed + 12)) * .14, 0, .9)
    rust = np.clip(sst(.50, .88, fbm(q.P, 80., 3, seed + 9)) * .35 + sst(.55, .25, q.ao) * .45, 0, 1)
    c = mix(c, flat(q, '#6A4630'), rust * .38)
    if band is not None:
        # her red, painted round the muzzle so she knows her own in a heap of salvage; chipped
        worn = sst(-.55, -.05, fbm(q.P, 150., 3, 23))
        c = mix(c, flat(q, RED) * (1 + .08 * n)[:, None], band * worn * .95)
        e *= 1 - band * worn * .7
    c = mix(c, flat(q, '#A9A69E'), e)
    return shade(q, c, .62), np.clip(.40 + .14 * n + .22 * rust - .16 * e, .18, .95).astype(np.float32), .9, None


def brass(q, seed):
    """a cast brass frame: brown in the hollows where nobody polishes, yellow where hands and holster rub"""
    c = flat(q, '#8E6F35')
    n = fbm(q.P, 100., 3, seed)
    c *= (1 + .14 * n)[:, None]
    c = mix(c, flat(q, '#4B3A22'), np.clip(sst(.80, .30, q.ao) * .75 + sst(.2, .8, fbm(q.P, 40., 2, seed + 3)) * .28, 0, .85))
    e = sst(.02, .09, q.h)
    c = mix(c, flat(q, '#C8A558'), e * .80)
    return shade(q, c, .60), np.clip(.50 + .16 * n - .20 * e, .2, .9).astype(np.float32), .88, None


def pistol(q):
    p = q.part
    n = p.name
    sd = sum(map(ord, n)) % 97
    if n == 'grip':
        return walnut(q, 31, (0, 0, 1))
    if n == 'forend':
        return walnut(q, 37, WG.BORE)
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    for m in set(np.unique(q.mat)):
        k = q.mat == m
        s = part_of(q, k)
        if m == 'brass':
            o = brass(s, sd)
        elif m == 'bore':
            o = (flat(s, '#0C0B0B'), np.full(len(s.u), .9, np.float32), .5)
        elif m == 'card':
            # a card tube dyed red, scuffed, with a pale band of print round it
            x = (s.P - WG.SHELL_AT)[:, 0]
            cc = flat(s, '#8E2F26') * (1 + .12 * fbm(s.P, 260., 3, 5))[:, None]
            cc = mix(cc, flat(s, CREAM), sst(.0030, .0020, np.abs(x - .006)) * .8)
            cc = mix(cc, flat(s, '#5A2A22'), sst(.1, .8, fbm(s.P, 90., 2, 8)) * .4)
            o = (shade(s, cc), np.full(len(s.u), .82, np.float32), 0.)
        elif m == 'wad':
            o = (shade(s, flat(s, '#B9A887') * (1 + .15 * fbm(s.P, 300., 2, 3))[:, None]), np.full(len(s.u), .9, np.float32), 0.)
        else:
            band = None
            if n == 'barrel':
                x = in_gun(s.P)[:, 0]
                band = sst(.1175, .1185, x) * sst(.1300, .1290, x)
            o = blued(s, sd, band)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    return c, r, me_, None


# ------------------------------------------------------------------ her watch
def dial(q):
    """cream enamel gone the colour of tea, minutes and hours in ink, a red arc for the bad hours of noon, and a small dial of its own below"""
    x, y = q.P[:, 0], q.P[:, 1]
    d, a = np.hypot(x, y), np.degrees(np.arctan2(x, y)) % 360                                          # clockwise from twelve
    c = flat(q, '#EFE3C6') * (1 + .05 * fbm(q.P, 160., 3, 4))[:, None]
    c = mix(c, flat(q, '#B99C6A'), np.clip(sst(.0150, .0205, d) * .45 + sst(.35, .9, fbm(q.P, 70., 3, 9)) * .25, 0, .6))
    ink = np.zeros(len(d), np.float32)
    turn = lambda n: np.abs((a / (360 / n) + .5) % 1 - .5) * (360 / n) * np.pi / 180 * d                # metres to the nearest of n marks
    ink = np.maximum(ink, sst(.00026, .00016, turn(60)) * sst(.0176, .0177, d) * sst(.0193, .0192, d))
    ink = np.maximum(ink, sst(.00070, .00055, turn(12)) * sst(.0152, .0154, d) * sst(.0193, .0192, d))
    ink = np.maximum(ink, sst(.00125, .00110, turn(4)) * sst(.0134, .0136, d) * sst(.0193, .0192, d))
    ink = np.maximum(ink, sst(.00018, .00010, np.abs(d - .0194)))
    ink = np.maximum(ink, sst(.00016, .00009, np.abs(d - .0128)) * .7)
    noon = sst(.0166, .0167, d) * sst(.0175, .0174, d) * ((a > 330) | (a < 30))
    X, Y = x, y + .0092                                                                                # the small one
    e, b = np.hypot(X, Y), np.degrees(np.arctan2(X, Y)) % 360
    small = np.abs((b / 45 + .5) % 1 - .5) * 45 * np.pi / 180 * e
    inside = e < .0052
    ink = np.where(inside, sst(.00028, .00018, small) * sst(.0032, .0033, e), ink)
    c = np.where(inside[:, None], c * .93, c)
    c = mix(c, flat(q, '#A33B2A'), noon * .92)
    # eight rays round the post: the sun her people swear by
    ray = sst(.00042, .00026, np.abs(np.abs((a / 45 + .5) % 1 - .5) * 45 * np.pi / 180 * d)) * sst(.0034, .0036, d) * sst(.0062, .0060, d) * ~inside
    c = mix(c, flat(q, '#9A7434'), ray * .85)
    c = mix(c, flat(q, '#241C19'), ink * .93)
    return c, np.full(len(d), .34, np.float32), 0., None


def watch(q):
    p = q.part
    n = p.name
    sd = sum(map(ord, n)) % 97
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    bump = None
    for m in set(np.unique(q.mat)):
        k = q.mat == m
        s = part_of(q, k)
        if m == 'dial':
            o = dial(s)
        elif m == 'brass':
            o = brass(s, sd)
        elif m == 'bore':
            o = (flat(s, '#14110F'), np.full(len(s.u), .9, np.float32), 0.)
        elif m == 'red':
            e = sst(.03, .11, s.h)
            o = (shade(s, mix(flat(s, '#A8382A') * (1 + .08 * fbm(s.P, 200., 2, 3))[:, None], flat(s, '#D8C6A4'), e * .35)), np.full(len(s.u), .38, np.float32), 0.)
        elif m == 'green':
            # the green of the instrument box on her bracer: enamel over brass, bare along the edges
            e = np.clip(sst(.02, .10, s.h) * .9 * sst(-.5, .1, fbm(s.P, 170., 3, 12)), 0, .9)
            o = (shade(s, mix(flat(s, '#4C5B43') * (1 + .10 * fbm(s.P, 110., 3, 6))[:, None], flat(s, '#B4934F'), e)), (.52 - .14 * e).astype(np.float32), (.8 * e).astype(np.float32))
        elif m == 'leather':
            s.P = s.P + np.array((0, 0, 1.), np.float32)                                                # (the sand on her boots is not for her wrist)
            w = .0098 if n == 'strap' else .0082 if n == 'strap_end' else .0108
            x = np.abs(s.P[:, 0])
            o = leather(s, '#5A3826' if n != 'keeper0' else '#4E3022', sd, '#9C704A', .8)
            cc = mix(o[0], o[0] * .55, sst(w - .0008, w, x) * .5)
            if n.startswith('strap'):
                ang = np.arctan2(s.P[:, 1], s.P[:, 2] - 1.) * .035
                cc = mix(cc, flat(s, '#D9C7A0'), stitch(s, x - (w - .0020), ang, .0034, .00034) * .9)
            o = (cc, o[1], 0.)
        else:
            o = blued(s, sd)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    return c, r, me_, bump


# ------------------------------------------------------------------ what the others carry: raiders, gangs, the Empire
def enamel(q, col, seed, bare='#8C877C', most=.9):
    """paint over steel, knocked off along the edges, a rusty line round every chip"""
    n = fbm(q.P, 120., 3, seed)
    c = flat(q, col) * (1 + .10 * n)[:, None]
    e = np.clip(sst(.02, .10, q.h) * .8 + sst(.45, .75, fbm(q.P, 95., 3, seed + 5)) * .8, 0, 1)
    c = mix(c, flat(q, '#5A3A26'), sst(.10, .45, e) * .8)
    c = mix(c, flat(q, bare), sst(.45, .60, e) * most)
    k = sst(.45, .60, e)
    return shade(q, c, .6), np.clip(.46 + .10 * n - .06 * k, .2, .9).astype(np.float32), (.85 * k).astype(np.float32), None


def pipe(q, seed):
    """hydraulic pipe: what is left of a machine's grey paint, a stripe of its yellow, rust everywhere else"""
    c, r, m, b = enamel(q, '#66706C', seed, '#7A746A', .7)
    z = q.P[:, 2]
    c = mix(c, flat(q, '#B8923E'), sst(.770, .772, z) * sst(.860, .858, z) * sst(-.5, -.1, fbm(q.P, 80., 3, 12)) * .9)
    c = mix(c, flat(q, '#6A3A22'), sst(.0, .5, fbm(q.P, 34., 4, seed + 3)) * .7)
    return c, r, m, None


def lacquer(q, seed):
    z = q.P[:, 2]
    c = flat(q, '#1C171A') * (1 + .10 * fbm(q.P, 120., 2, seed))[:, None]
    for a_, w in ((.690, .006), (.704, .002), (.970, .006), (.956, .002), (1.290, .006), (1.304, .002)):
        c = mix(c, flat(q, '#C99A45'), sst(w, w * .8, np.abs(z - a_)) * sst(-.6, -.2, fbm(q.P, 90., 3, 5)) * .95)
    c = mix(c, flat(q, '#7A2622'), sst(.745, .747, z) * sst(.915, .913, z) * .95)
    worn = sst(.35, .7, fbm(q.P, 60., 3, 21))
    return shade(q, mix(c, flat(q, '#6A4A34'), worn * .6)), np.clip(.24 + .35 * worn, .2, .9).astype(np.float32), 0., None


def arms(q):
    p = q.part
    n = p.name
    sd = sum(map(ord, n)) % 97
    if n == 'cord':
        return cord(q, sd)
    if n == 'wrap':
        return strap(q, sd)
    if n == 'grip' and AB.SHORT == 'Repeater':
        t = np.abs(((q.P[:, 2]) / .0042) % 1 - .5) * 2
        c = flat(q, '#26262A') * (.75 + .5 * sst(.2, .5, t))[:, None]
        return shade(q, mix(c, flat(q, '#5A564E'), sst(.03, .12, q.h) * .4)), np.full(len(q.u), .72, np.float32), 0., None
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    for m in set(np.unique(q.mat)):
        k = q.mat == m
        s = part_of(q, k)
        if m == 'walnut':
            o = walnut(s, 31, (0, 0, 1) if n == 'grip' else WG.BORE)
            o = (o[0] * 1.15 + .012, np.clip(o[1] + .2, 0, .95), 0.)
        elif m == 'canvas':
            col = dict(DustGun='#8E3A2A', Reaver='#8E3A2A', WardStaff='#B0382C').get(AB.SHORT, '#8C7B5A')
            o = cloth(s, col, sd, .0024, .8)
        elif m == 'brass':
            o = brass(s, sd)
        elif m == 'bore':
            o = (flat(s, '#0C0B0B'), np.full(len(s.u), .9, np.float32), .5)
        elif m == 'iron':
            o = iron(s, sd, '#645C52')
        elif m == 'forged':
            o = forged(s, sd)
            if AB.SHORT == 'Reaver':
                # still the green of the machine it came out of, behind the ground edge
                g_ = sst(-.2, .2, fbm(s.P, 40., 3, 7)) * sst(.060, .040, s.P[:, 0]) * .75
                o = (mix(o[0], flat(s, '#4E6A60'), g_), np.clip(o[1] + .1 * g_, 0, 1), o[2] * (1 - g_ * .7))
            else:
                o = (o[0] * 1.35, np.clip(o[1] - .15, .15, 1), o[2])
        elif m == 'pipe':
            o = pipe(s, sd)
        elif m == 'lacquer':
            o = lacquer(s, sd)
        elif m == 'green':
            o = enamel(s, '#38483A', sd)
        elif m == 'ochre':
            o = enamel(s, '#C08A34', sd)
            if n == 'panels':
                # the sun in eight rays, on each side
                G = in_gun(s.P)
                X, Y = G[:, 0] + .0270, G[:, 2] - .0008
                d, a = np.hypot(X, Y), np.degrees(np.arctan2(X, Y)) % 360
                ray = np.abs((a / 45 + .5) % 1 - .5) * 45 * np.pi / 180 * d
                k_ = np.maximum(sst(.0026, .0022, d), sst(.0008, .0005, ray) * sst(.0034, .0036, d) * sst(.0064, .0061, d)) * (np.abs(G[:, 1]) > .017)
                o = (mix(o[0], flat(s, '#26352B'), k_ * .95), o[1], o[2])
        else:
            o = blued(s, sd)
            if AB.SHORT == 'DustGun':
                ru = sst(-.1, .5, fbm(s.P, 60., 4, sd))
                o = (mix(o[0], flat(s, '#6A4630'), ru * .6), np.clip(o[1] + .25 * ru, 0, .95), o[2])
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    return c, r, me_, None


def paint(q):
    p = q.part
    n = p.name
    if AB.SHORT == 'Watch':
        return watch(q)
    if AB.SHORT in ('DustGun', 'Repeater', 'Reaver', 'WardStaff') and n != 'shell':
        return arms(q)
    if AB.SHORT in ('SignalPistol', 'DustGun'):
        return pistol(q)
    sd = sum(map(ord, n)) % 97
    if n.startswith('shaft'):
        return wood(q, 11)
    if n == 'cord':
        return cord(q, sd)
    if n == 'wrap':
        return strap(q, sd)
    if n == 'rag':
        return rag(q, sd)
    if n in ('spike', 'hook', 'claw', 'socket', 'boss'):
        return forged(q, sd)
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    for m in set(np.unique(q.mat)):
        k = q.mat == m
        s = part_of(q, k)
        if m == 'canvas':
            o = rag(s, sd)
        elif m == 'bronze':
            o = metal(s, '#9A7A42', .42, .80, sd)
        else:
            o = iron(s, sd)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    return c, r, me_, None
