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


def paint(q):
    p = q.part
    n = p.name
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
