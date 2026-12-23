"""What stands in the streets: lamps, seats, stalls, plants, wagons, signs, the elevated tram and the bridges."""
from citykit import *
from cityhouses import CATALOG, table, crates, palm, agave, stall_body, foot

PROPS = {}


def prop(n=1, far=120, col=True):
    """far: metres at which it is no longer drawn (0: always)"""
    def f(fn):
        for i in range(n):
            PROPS[fn.__name__ + ('_' + 'abcd'[i] if n > 1 else '')] = dict(fn=fn, var=i, far=far)
        return fn
    return f


@prop(far=260)
def lamp(k, v):
    """street lamp: a stalk with the city's drop hanging from a ring"""
    k.lathe([(.34, -.4), (.34, .25), (.20, .5), (.12, .9), (.10, 4.6)], 'charcoal', n=10)
    k.drum((0, 0), .2, -.4, 5.6, 6)
    k.ring((0, 0, 1.0), .16, .05, 'bronze', n=10, m=5)
    k.ring((0, -.55, 4.75), .62, .06, 'bronze', (1, 0, 0), 18, 6)
    k.cyl((0, -.55, 5.37), (0, -.55, 5.1), .03, 'charcoal', n=4)
    k.pod((0, -.55, 4.45), .30)


@prop(far=300)
def lamp_twin(k, v):
    """avenue lamp: two lanterns and a banner"""
    k.lathe([(.55, -.5), (.55, .35), (.30, .7), (.2, 1.4), (.15, 7.8), (.3, 8.0), (.05, 9.0)], 'charcoal', n=12)
    k.drum((0, 0), .32, -.5, 8, 6)
    for z in (1.4, 6.2):
        k.ring((0, 0, z), .24, .07, 'bronze', n=12, m=5)
    for s in (-1, 1):
        k.tube([(0, 0, 6.8), (s * .8, 0, 7.5), (s * 1.6, 0, 7.4), (s * 1.8, 0, 6.9)], .07, 'bronze', 6)
        k.pod((s * 1.8, 0, 6.0), .42)
    k.cyl((0, -.2, 5.6), (0, -1.5, 5.6), .05, 'charcoal', n=5)
    k.sheet([(0, -.25, 5.55), (0, -1.45, 5.55)], [(0, -.25, 2.9), (0, -1.45, 3.2)], 'cloth', 6, 0, wave=.04)


@prop(2, 110)
def bench(k, v):
    if v == 0:
        for s in (-.8, .8):
            k.rbox((s, 0), (.35, .5), .1, -.2, .40, 'wall3', .04, solid=False)
        for i in range(4):
            k.box((0, -.21 + .14 * i, .44), (2.3, .11, .07), 'wood2')
        for i in range(3):
            k.box((0, .30 + .03 * i, .62 + .15 * i), (2.3, .05, .11), 'wood2')
        for s in (-.8, .8):
            k.box((s, .30, .66), (.07, .08, .55), 'charcoal')
        k.block((0, 0, .2), (2.3, .6, .5))
    else:                                                                    # a stone ring seat round a plant
        k.lathe([(1.55, -.3), (1.5, .38), (1.6, .42), (1.6, .5), (1.05, .52), (1.05, .75), (.95, .78), (.9, .62)], 'wall3', n=20)
        k.lathe([(.92, .62), (.1, .66)], 'soot', n=16, cap=False)
        k.drum((0, 0), 1.55, -.3, .5, 10)
        palm(k, (0, 0, .5), 4.2, .5, 10)


@prop(3, 130)
def planter(k, v):
    if v == 0:
        k.lathe([(.62, -.2), (.85, .55), (.92, .6), (.92, .72), (.78, .72), (.74, .6), (.1, .62)], 'clay', n=16)
        k.drum((0, 0), .8, -.2, .7, 8), agave(k, (0, 0, .6), 1.1)
    elif v == 1:
        k.rbox((0, 0), (3.4, 1.0), .35, -.2, .58, 'wall3', .06), k.box((0, 0, .58), (3.1, .72, .06), 'soot')
        for i, x in enumerate((-1.2, -.4, .4, 1.2)):
            agave(k, (x, 0, .56), .7, 9) if i % 2 else k.ball((x, 0, .85), .42, 'leaf', 8, 6)
    else:                                                                    # a column cactus in a tub
        k.lathe([(.7, -.2), (.62, .7), (.7, .74), (.6, .78), (.1, .7)], 'teal', n=14), k.drum((0, 0), .7, -.2, .75, 8)
        for x, y, h, r in ((0, 0, 2.9, .24), (.36, .1, 1.7, .17), (-.3, .2, 2.1, .17), (.05, -.34, 1.2, .15)):
            k.lathe([(r * .8, .6), (r, 1.0), (r, .6 + h * .9), (r * .6, .6 + h), (.02, .6 + h * 1.04)], 'leaf', (x, y, 0), 9, kind='leaf')


@prop(2, 260)
def palms(k, v):
    k.lathe([(1.2, -.3), (1.15, .3), (1.0, .32), (.95, .2), (.1, .22)], 'wall3', n=16), k.drum((0, 0), 1.1, -.3, .3, 8)
    palm(k, (0, 0, .1), 7.6, .9, 12), k.drum((0, 0), .22, 0, 6, 6)
    if v:
        palm(k, (.3, .3, .1), 5.6, -1.3, 10)


@prop(4, 150)
def stall(k, v):
    stall_body(k, v)


@prop(2, 130)
def crate(k, v):
    crates(k, (0, 0, -.03), 5 if v == 0 else 3)
    if v:
        k.lathe([(.36, 0), (.42, .3), (.42, .7), (.36, 1.0)], 'green', (1.3, .9, 0), 12), k.lathe([(.36, 0), (.42, .3), (.42, .7), (.36, 1.0)], 'red', (.4, 1.4, 0), 12)


@prop(far=110)
def jars(k, v):
    for x, y, s, c in ((0, 0, 1, 'clay'), (.75, .2, .8, 'clay2'), (-.6, .35, .7, 'cream'), (.2, .75, .62, 'teal'), (-.2, -.6, .55, 'clay')):
        k.lathe([(.22 * s, 0), (.42 * s, .45 * s), (.36 * s, .85 * s), (.17 * s, 1.02 * s), (.2 * s, 1.12 * s), (.14 * s, 1.12 * s), (.12 * s, 1.0 * s)], c, (x, y, 0), 12)
    k.drum((0, .1), .8, 0, .9, 6)


@prop(far=110)
def tables(k, v):
    """two tables under a big sunshade"""
    table(k, (-1.0, 0, 0)), table(k, (1.1, .5, 0))
    k.cyl((0, .2, 0), (0, .2, 2.7), .05, 'wood', n=6)
    for i in range(8):
        a, b = TAU * i / 8, TAU * (i + 1) / 8
        q = V(0, .2, 2.95)
        k.sheet([q, q], [q + [2.2 * math.cos(a), 2.2 * math.sin(a), -.6], q + [2.2 * math.cos(b), 2.2 * math.sin(b), -.6]], 'cloth', 2, 0)


@prop(3, 160)
def sign(k, v):
    if v == 0:                                                               # a board on two legs, read from both sides
        for s in (-1.5, 1.5):
            k.cyl((s, 0, -.3), (s, 0, 3.6), .08, 'charcoal', n=6, solid=True)
        k.box((0, 0, 2.5), (3.4, .12, 2.0), 'charcoal'), k.quad((0, -.075, 2.5), 3.2, 1.8, 'paper', 'sign', (0, 6, 4, 2), True, .15)
    elif v == 1:                                                             # direction post with arms
        k.lathe([(.22, -.3), (.2, .2), (.08, .4), (.07, 3.3), (.14, 3.4), (.02, 3.8)], 'charcoal', n=8), k.drum((0, 0), .15, -.3, 3.4, 6)
        for i, a in enumerate((20, 130, 250)):
            with k.push((0, 0, 2.9 - .42 * i), a):
                k.box((.75, 0, 0), (1.3, .07, .32), ('teal', 'red', 'blue')[i]), k.quad((.75, -.045, 0), 1.1, .24, 'paper', 'sign', ((0, 0, 4, 1), (4, 0, 4, 1), (0, 1, 4, 1))[i], True, .09)
    else:                                                                    # round pillar pasted with bills
        k.lathe([(.8, -.3), (.8, .3), (.66, .4), (.66, 3.0), (.85, 3.1), (.85, 3.3), (.5, 3.7), (.1, 4.2)], 'teal', n=18), k.drum((0, 0), .75, -.3, 3.4, 8)
        for i in range(6):
            with k.push((0, 0, 0), 60 * i):
                with k.push((0, -.69, 0)):
                    k.quad((0, 0, 1.6 + .3 * (i % 2)), .62, 1.3, 'paper', 'sign', (i, 3, 1, 2))


@prop(far=700)
def billboard(k, v):
    for s in (-3.6, 0, 3.6):
        k.cyl((s, .3, -.5), (s, .3, 9.4), .16, 'charcoal', n=7, solid=True), k.cyl((s, .3, 7.5), (s, 2.6, -.3), .1, 'charcoal', n=6)
    k.box((0, 0, 7.2), (9.4, .25, 4.8), 'bronze'), k.quad((0, -.14, 7.2), 9.0, 4.4, 'paper', 'sign', (4, 6, 4, 2)), k.box((0, -.7, 4.5), (9.4, 1.0, .12), 'charcoal')
    for s in (-3, 0, 3):
        k.cyl((s, 0, 9.6), (s, -1.2, 10.0), .04, 'charcoal', n=4), k.pod((s, -1.2, 9.6), .2)


@prop(far=300)
def banner(k, v):
    k.lathe([(.4, -.4), (.35, .3), (.12, .6), (.08, 7.2), (.2, 7.4), (.02, 8.0)], 'charcoal', n=8), k.drum((0, 0), .2, -.4, 7, 6)
    k.cyl((0, 0, 7.0), (1.5, 0, 7.0), .04, 'bronze', n=5)
    k.sheet([(.1, 0, 6.95), (1.45, 0, 6.95)], [(.1, .1, 2.6), (1.45, .25, 2.9)], 'cloth', 8, 0, wave=.05)


@prop(2, 900)
def fountain(k, v):
    if v == 0:                                                               # water in a square is the greatest luxury there is here
        k.lathe([(7.4, -.6), (7.2, .5), (7.4, .6), (7.4, .8), (6.4, .85), (6.4, .4)], 'wall2', n=32), k.lathe([(6.5, .55), (.1, .56)], 'water', n=32, cap=False)
        for i in range(12):
            a, b = TAU * i / 12, TAU * (i + 1) / 12
            k.hull([(math.cos(q) * r, math.sin(q) * r, z) for q in (a, b) for r in (6.4, 7.35) for z in (-.6, .8)])
        k.lathe_house([(2.0, -.2), (1.4, .9), (.9, 2.4), (2.6, 3.0), (2.8, 3.3), (.7, 3.4), (.55, 5.2), (1.5, 5.6), (1.6, 5.8), (.4, 5.9), (.3, 7.4)], 'wall', n=20)
        k.lathe([(2.45, 3.25), (.7, 3.36)], 'water', n=20, cap=False), k.ring((0, 0, 8.6), 1.3, .16, 'teal', (0, 1, 0), 24, 6), k.pod((0, 0, 8.4), .5)
        for i in range(8):
            a = TAU * i / 8
            k.tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in ((2.7, 3.2), (3.1, 2.8), (3.4, 1.9), (3.5, .5))], .09, 'water', 6, None, False)
    else:                                                                    # a public tap
        k.rbox((0, .4), (1.6, .7), .25, -.3, 2.0, 'wall2', .15), k.lathe([(.7, -.2), (.7, .5), (.78, .55), (.6, .6), (.55, .4), (.05, .4)], 'teal', (0, -.4, 0), 14)
        k.cyl((0, .1, 1.2), (0, -.35, 1.2), .06, 'bronze'), k.cyl((0, -.35, 1.22), (0, -.35, 1.0), .05, 'bronze'), k.cyl((0, -.35, 1.02), (0, -.35, .42), .022, 'water', n=5), k.lathe([(.6, .5), (.05, .505)], 'water', (0, -.4, 0), 14, cap=False), k.drum((0, -.4), .7, -.2, .5, 8)


@prop(far=0)
def sunwheel(k, v):
    """the monument: a wheel of one of the old machines, set upright and hung with lanterns; everybody meets under it"""
    k.lathe_house([(7.5, -.6), (7.4, .35), (5.6, .4), (5.5, .8), (3.8, .85), (3.7, 1.3)], 'wall3', n=30)
    for s in (-1, 1):
        k.prism([(s * 2.8 - 1.3, -1.6), (s * 2.8 + 1.3, -1.6), (s * 2.8 + 1.0, 1.6), (s * 2.8 - 1.0, 1.6)], 1.2, 7.5, 'wall', .3, foot=.6)
    with k.push((0, 0, 12.6)):
        k.ring((0, 0, 0), 8.6, .95, 'rust', (0, 1, 0), 44, 8, 'metal'), k.ring((0, 0, 0), 7.2, .32, 'teal', (0, 1, 0), 40, 6), k.ring((0, 0, 0), 2.6, .45, 'bronze', (0, 1, 0), 24, 6)
        k.lathe([(1.0, -1.7), (1.8, -1.2), (1.9, 1.2), (1.0, 1.7)], 'red', (0, 0, 0), 18, (0, -1, 0))
        for i in range(10):
            a = TAU * i / 10
            d = V(math.cos(a), 0, math.sin(a))
            if i != 7:
                k.cyl(d * 1.7, d * 8, .30, 'bronze', .20)
        for i in range(20):
            a = TAU * i / 20
            k.box((math.cos(a) * 9.5, 0, math.sin(a) * 9.5), (.9, 2.4, .8), 'charcoal', R=rot(0, math.degrees(-a), 0))
        for a in (200, 230, 250, 290, 310, 340):
            q = math.radians(a)
            x, z = math.cos(q) * 7.0, math.sin(q) * 7.0
            k.cyl((x, 0, z), (x, 0, z - 1.0), .03, 'charcoal', n=4), k.pod((x, 0, z - 1.7), .36)


@prop(far=130)
def notice(k, v):
    k.box((0, 0, 1.5), (2.4, .12, 1.5), 'wood')
    for s in (-1.15, 1.15):
        k.box((s, 0, 1.0), (.12, .16, 2.6), 'wood2')
    k.box((0, -.1, 2.42), (2.8, .7, .1), 'teal', R=rot(0, 0, 14))
    for i in range(4):
        k.quad((-.84 + .56 * i, -.075, 1.5 + .06 * (-1) ** i), .48, 1.0, 'paper', 'sign', (i, 3, 1, 2))
    k.block((0, 0, 1), (2.4, .3, 2.4))


@prop(far=170)
def rack(k, v):
    """washing and dyed cloth drying"""
    for s in (-2.4, 2.4):
        k.cyl((s, 0, -.2), (s, 0, 2.5), .06, 'wood', n=6, solid=True)
    k.cyl((-2.4, 0, 2.4), (2.4, 0, 2.4), .025, 'charcoal', n=4)
    for i, c in enumerate(('indigo', 'rose', 'ochre', 'cream', 'teal')):
        x = -2.1 + i * .88
        k.sheet([(x, 0, 2.4), (x + .74, 0, 2.4)], [(x, .06, .7 + .2 * (i % 2)), (x + .74, .1, .7 + .2 * (i % 2))], c, 5, 0, 'goods', wave=.05)


@prop(2, 200)
def canopy(k, v):
    """cloth stretched over a lane from house to house"""
    w = 8 if v == 0 else 11
    for i in range(3):
        y = -3.4 + i * 3.4
        k.sheet([(-w / 2, y - 1.35, 5.6 + .4 * (i % 2)), (-w / 2, y + 1.35, 5.6 + .4 * (i % 2))], [(w / 2, y - 1.35, 5.9 - .3 * (i % 2)), (w / 2, y + 1.35, 5.9 - .3 * (i % 2))], 'cloth', 8, .5)
        for s in (-1.35, 1.35):
            k.cyl((-w / 2 - .5, y + s, 5.8), (w / 2 + .5, y + s, 5.9), .02, 'charcoal', n=4)
    for i in range(5):
        x = -w * .4 + w * .2 * i
        k.cyl((x, -1.7, 5.4), (x, -1.7, 4.9), .02, 'charcoal', n=4), k.pod((x, -1.7, 4.5), .2)


@prop(far=400)
def arch(k, v):
    """a gate over a street where one quarter ends and the next begins"""
    for s in (-1, 1):
        k.lathe_house([(1.5, -.5), (1.4, .8), (1.0, 1.4), (.95, 6.2), (1.35, 6.8), (1.35, 7.6), (.9, 8.0), (.8, 9.4), (1.2, 9.8), (.2, 12.0), (.05, 13.6)], 'wall', (s * 7.4, 0, 0), 16)
        k.ring((s * 7.4, 0, 7.2), 1.4, .14, 'teal', n=16), k.pod((s * 5.4, 0, 5.2), .45), k.cyl((s * 6.4, 0, 6.4), (s * 5.4, 0, 6.3), .08, 'bronze')
    k.box((0, 0, 7.2), (13.6, .9, 1.3), 'wall2', solid=True), k.box((0, 0, 8.0), (14, 1.2, .3), 'trim'), k.board((0, -.5, 7.2), 8, 1.1, (0, 0, 4, 1))
    with k.push((0, 0, 0), 180):
        k.board((0, -.5, 7.2), 8, 1.1, (4, 0, 4, 1))
    k.ring((0, 0, 8.0), 3.2, .28, 'teal', (0, 1, 0), 21, 6, arc=(0, 180)), k.ring((0, 0, 8.0), 1.7, .2, 'red', (0, 1, 0), 15, 6, arc=(0, 180))


@prop(far=0)
def bridge(k, v):
    """a covered footbridge with stairs on both sides: it can be walked"""
    L, h, w = 17., 6.2, 3.4
    k.box((0, 0, h - .2), (L, w, .4), 'wall2', solid=True), k.box((0, 0, h - .55), (L - .6, w * .6, .4), 'charcoal')
    for s in (-1, 1):
        k.rail([(-L / 2, s * w / 2, h), (L / 2, s * w / 2, h)] if s < 0 else [(-L / 2 + 3.6, s * w / 2, h), (L / 2 - 3.6, s * w / 2, h)], 1.05, False, 1.7)
        k.rbox((s * (L / 2 + .4), 0), (1.6, w + .6), .5, -.6, h + 3.2, 'wall', .15, solid=False), k.block((s * (L / 2 + .4), 0, (h + 2.6) / 2), (1.6, w + .6, h + 3.8))
        k.stairs((s * (L / 2 - 1.8), w / 2 + 9.2, 0), 180, 2.8, h, 9.2)
        k.pod((s * 5, -w / 2 - .4, h + 2.4), .3)
    with k.push((0, 0, 0), 90):
        k.vault(-w / 2 - .4, w / 2 + .4, -L / 2, L / 2, h + 2.6, 1.2, 'teal', 8, t=.15, solid=False)
    for x in np.linspace(-L / 2 + .3, L / 2 - .3, 6):
        for s in (-1, 1):
            k.cyl((x, s * (w / 2 + .1), h), (x, s * (w / 2 + .1), h + 2.7), .08, 'bronze', n=6)


@prop(far=0)
def tram_leg(k, v):
    """a pier of the elevated tram"""
    k.lathe_house([(1.5, -1), (1.3, .6), (.8, 1.4), (.7, 7.2), (1.2, 8.4), (1.6, 8.9)], 'wall3', n=14)
    k.box((0, 0, 9.1), (4.6, 1.4, .5), 'bronze'), k.ring((0, 0, 4), .76, .1, 'teal', n=14)


@prop(far=0)
def tram_beam(k, v):
    """ten metres of its track, along Y"""
    for s in (-1.5, 1.5):
        k.box((s, 0, 9.55), (.42, 10.2, .5), 'charcoal'), k.box((s, 0, 9.85), (.16, 10.2, .14), 'steel')
    for y in np.arange(-4.5, 5, 1.5):
        k.box((0, y, 9.5), (3.0, .22, .2), 'bronze')
    k.box((0, 0, 9.3), (.5, 10.2, .26), 'bronze')


@prop(far=0)
def tram_car(k, v):
    """a carriage of the tram: rounded like a loaf, with a brass nose at both ends; its wheels stand at height 0"""
    P = [(-1.45, 0), (-1.75, .8), (-1.7, 2.1), (-1.2, 2.9), (0, 3.15), (1.2, 2.9), (1.7, 2.1), (1.75, .8), (1.45, 0)]
    ys = (-5.6, -5.2, -4.2, 4.2, 5.2, 5.6)
    sc = (.55, .82, 1, 1, .82, .55)
    Q = np.array([(x * s, y, .4 + (z - 1.3) * (.35 + .65 * s) + 1.3 * (.8 + .2 * s)) for y, s in zip(ys, sc) for x, z in P])
    n = len(P)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)] + [tuple(range(n)), tuple(5 * n + j for j in range(n))[::-1]]
    k.add(Q, F, 'red'), k.box((0, 0, .55), (3.62, 8.6, .5), 'cream'), k.box((0, 0, 3.5), (1.6, 6.4, .3), 'charcoal')
    for s in (-1, 1):
        with k.push((s * 1.74, 0, 0), 90 * s):
            for x in np.arange(-3.6, 3.7, 1.2):
                k.window(x, 1.95, .86, 1.0, 0, 'cream')
        with k.push((0, s * 5.66, 0), 0 if s < 0 else 180):
            k.lathe([(.46, 0), (.40, .25), (.1, .3)], 'bronze', (0, 0, 1.1), 14, (0, -1, 0)), k.lathe([(.24, .3), (.24, .34)], 'lamp', (0, 0, 1.1), 10, (0, -1, 0)), k.quad((0, .1, 2.2), 1.2, .7, 'glass', 'glass')
        for y in (-3.2, 3.2):
            k.lathe([(.42, -.12), (.42, .12)], 'charcoal', (s * 1.5, y, .3), 12, (1, 0, 0))
    k.block((0, 0, 1.8), (3.5, 11, 3.0))


@prop(far=0)
def station(k, v):
    """a stop of the tram: a platform at track height with stairs, a vaulted roof and a clock. The track runs along Y at x = 0"""
    for y in (-10, 0, 10):
        k.lathe_house([(1.3, -.6), (1.0, .8), (.8, 1.6), (.8, 8.4), (1.5, 9.2)], 'wall', (4.2, y, 0), 14)
    k.box((4.2, 0, 9.5), (4.2, 26, .6), 'wall2', solid=True), k.box((2.2, 0, 9.85), (.3, 26, .12), 'red')
    k.rail([(6.2, -12.8, 9.8), (6.2, -3.5, 9.8)], 1.05, False, 2), k.rail([(6.2, -.5, 9.8), (6.2, 12.6, 9.8)], 1.05, False, 2)
    for y in (-9, -3, 3, 9):
        k.cyl((5.6, y, 9.8), (5.6, y, 13.2), .14, 'bronze', solid=True), k.cyl((5.6, y, 12.4), (3.2, y, 13.9), .1, 'bronze')
    k.vault(2.0, 6.8, -11.5, 11.5, 13.1, 1.5, 'teal', 9, t=.2, solid=False)
    for y in (-6, 0, 6):
        k.pod((3.6, y, 12.8), .26)
    k.stairs((9.4, 12.6, 0), 180, 2.8, 9.8, 13.2, 'wall3'), k.box((8.55, -1.95, 9.65), (4.5, 2.9, .3), 'wall2', solid=True)
    k.rbox((3.6, 0), (3.4, 9), .8, -.4, 3.4, 'wall', .1)
    with k.push((1.9, 0, 0), -90):
        k.board((0, -.05, 2.9), 6, .7, (4, 1, 4, 1)), k.door(-2.6, 1.3, 2.3, 0, 'red'), k.window(1.4, 1.7, 2.6, 1.0, 0)
    with k.push((4.2, -13.1, 11.6)):
        k.ring((0, 0, 0), .8, .12, 'bronze', (0, 1, 0), 18, 6), k.lathe([(.7, 0), (.7, .08)], 'ivory', (0, .05, 0), 16, (0, -1, 0)), k.box((.1, -.08, .2), (.07, .04, .6), 'charcoal', R=rot(0, 20, 0)), k.cyl((0, 0, -.8), (0, 0, -2), .06, 'charcoal')


@prop(2, 420)
def hauler(k, v):
    """a wagon that floats a hand above the sand: a cab, a bed and three lift pods a side"""
    c = ('teal', 'ochre')[v]
    k.rbox((0, 0), (2.7, 8.4), .5, .75, 1.35, 'charcoal', .1), k.rbox((0, -2.9), (2.6, 2.6), .8, 1.3, 3.1, c, .35)
    with k.push((0, -4.18, 0)):
        k.quad((0, -.06, 2.35), 1.9, .8, 'glass', 'glass'), k.lathe([(.26, 0), (.22, .16)], 'lamp', (-.85, 0, 1.5), 10, (0, -1, 0)), k.lathe([(.26, 0), (.22, .16)], 'lamp', (.85, 0, 1.5), 10, (0, -1, 0)), k.box((0, -.05, 1.1), (2.4, .3, .3), 'bronze')
    for s in (-1, 1):
        with k.push((s * 1.3, -2.9, 0), 90 * s):
            k.quad((0, -.05, 2.35), 1.3, .75, 'glass', 'glass')
        for y in (-2.8, .2, 3.0):
            k.lathe([(.32, -.45), (.52, -.25), (.52, .2), (.2, .45)], 'red' if v else 'ivory', (s * 1.45, y, .72), 12), k.lathe([(.30, -.46), (.30, -.44)], 'lamp', (s * 1.45, y, .72), 10)
    k.box((0, 1.4, 1.42), (2.6, 5.4, .14), 'wood')
    if v == 0:
        for s in (-1, 1):
            k.box((s * 1.28, 1.4, 1.95), (.08, 5.4, .95), 'wood2')
        crates(k, (-.2, .3, 1.5)), k.lathe([(.4, 0), (.46, .5), (.4, 1.1)], 'blue', (.6, 2.9, 1.5), 12), k.lathe([(.4, 0), (.46, .5), (.4, 1.1)], 'blue', (-.5, 3.1, 1.5), 12)
    else:
        k.lathe([(.5, -2.5), (1.1, -2.2), (1.1, 2.2), (.5, 2.5)], 'ivory', (0, 1.4, 2.5), 16, (0, 1, 0)), k.ring((0, 0.2, 2.5), 1.12, .08, 'red', (0, 1, 0), 18), k.ring((0, 2.6, 2.5), 1.12, .08, 'red', (0, 1, 0), 18)
    k.block((0, 0, 1.6), (3.2, 8.6, 2.8))


@prop(2, 200)
def skiff(k, v):
    """a small open flyer for two, parked on its skids"""
    c = ('red', 'cream')[v]
    k.lathe([(.05, -2.3), (.45, -1.6), (.62, -.4), (.6, .8), (.34, 1.7), (.2, 2.1)], c, (0, 0, .85), 14, (0, 1, 0), squash=1.0)
    k.box((0, .2, 1.36), (.72, 1.5, .24), 'soot'), k.box((0, .95, 1.62), (.7, .16, .6), 'soot'), k.sheet([(-.4, -.62, 1.3), (.4, -.62, 1.3)], [(-.3, -.4, 1.85), (.3, -.4, 1.85)], 'glass', 2, 0, 'paint', .02)
    for s in (-1, 1):
        k.lathe([(.2, -.7), (.30, -.4), (.30, .5), (.16, .8)], 'teal' if v else 'ivory', (s * .95, .3, .7), 12, (0, 1, 0)), k.cyl((s * .4, .3, .85), (s * .95, .3, .7), .08, 'charcoal'), k.cyl((s * .55, -1.2, .06), (s * .55, 1.4, .06), .06, 'charcoal', n=6), k.cyl((s * .55, -.6, .06), (s * .3, -.6, .6), .04, 'charcoal', n=5), k.cyl((s * .55, .9, .06), (s * .3, .9, .6), .04, 'charcoal', n=5)
    k.lathe([(.14, 0), (.12, .06)], 'lamp', (0, -2.05, .98), 8, (0, -1, .1)), k.tube([(-.3, -.5, 1.5), (0, -.58, 1.6), (.3, -.5, 1.5)], .03, 'bronze', 5)
    k.block((0, 0, .7), (2.2, 4.2, 1.4))


@prop(far=150)
def cart(k, v):
    k.box((0, 0, .85), (1.3, 2.2, .1), 'wood')
    for s in (-1, 1):
        k.box((s * .64, 0, 1.1), (.06, 2.2, .42), 'wood2'), k.ring((s * .78, .2, .55), .5, .05, 'charcoal', (1, 0, 0), 16, 5), k.cyl((s * .5, -1.1, .85), (s * .42, -2.3, 1.0), .04, 'wood', n=5)
        for i in range(6):
            a = TAU * i / 6
            k.cyl((s * .78, .2, .55), (s * .78, .2 + math.cos(a) * .48, .55 + math.sin(a) * .48), .03, 'wood', n=4)
    for i in range(5):
        k.ball((-.35 + .35 * (i % 3), -.6 + .5 * (i // 2), 1.05), .24, ('fruit', 'melon', 'cream')[i % 3], 8, 6, 'goods')
    k.block((0, 0, .7), (1.6, 2.3, 1.2))


@prop(far=300)
def pole(k, v):
    """a pole that carries the wires; the wires themselves are drawn from pole to pole by the layout"""
    k.lathe([(.26, -.6), (.2, .4), (.14, 9.2), (.03, 9.8)], 'wood', n=8), k.drum((0, 0), .2, -.5, 8, 6)
    for z in (8.2, 7.4):
        k.box((0, 0, z), (2.4, .14, .14), 'charcoal')
        for s in (-1.05, -.6, .6, 1.05):
            k.lathe([(.07, 0), (.10, .08), (.05, .2)], 'teal', (s, 0, z + .06), 7)
    k.lathe([(.28, 0), (.34, .1), (.34, .8), (.28, .9)], 'gray', (.42, 0, 5.4), 10), k.tube([(.42, 0, 6.3), (.3, 0, 7.4)], .03, 'charcoal', 4)


@prop(far=300)
def wire(k, v):
    """one bay of wires, a metre long along Y: the layout stretches it"""
    for x, z in ((-1.05, 8.45), (-.6, 8.45), (.6, 8.45), (1.05, 8.45), (.6, 7.65)):
        p = [(x, t - .5, z - .9 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 7)]
        for a, b in zip(p[:-1], p[1:]):
            k.add([(a[0] - .025, a[1], a[2]), (a[0] + .025, a[1], a[2]), (a[0], a[1], a[2] + .05), (b[0] - .025, b[1], b[2]), (b[0] + .025, b[1], b[2]), (b[0], b[1], b[2] + .05)], [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], 'charcoal')


@prop(far=140)
def barrier(k, v):
    """a barrier of the garrison"""
    k.prism([(-1.7, -.35), (1.7, -.35), (1.7, .35), (-1.7, .35)], -.2, 1.0, 'wall3', .1, foot=.18)
    for i in range(4):
        k.box((-1.2 + .8 * i, -.37, .66), (.36, .06, .3), 'red', R=rot(0, 20, 0))


@prop(far=130)
def bollard(k, v):
    k.lathe([(.24, -.3), (.22, .1), (.16, .2), (.15, .8), (.24, .9), (.2, 1.05), (.04, 1.2)], 'bronze', n=10), k.drum((0, 0), .2, -.2, 1.1, 6)


@prop(2, 220)
def pipes(k, v):
    """a run of pipe along the street, or a vent that stands up out of it"""
    if v == 0:
        k.pipe([(-5, 0, .55), (5, 0, .55)], .3, 'bronze', 2.4), k.pipe([(-5, .7, .4), (5, .7, .4)], .18, 'green', 2.4), k.block((0, .2, .4), (10, 1.3, .9))
        for x in (-4, 0, 4):
            k.box((x, .3, .1), (.4, 1.6, .5), 'wall3')
    else:
        k.lathe([(.8, -.3), (.75, .3), (.45, .5), (.45, 2.4), (.8, 2.8), (.8, 3.2), (.3, 3.5)], 'bronze', n=14), k.drum((0, 0), .6, -.3, 3.2, 8), k.tube([(.3, 0, .8), (1.4, 0, .8), (1.4, 0, -.3)], .2, 'green', 8)


@prop(far=130)
def rug(k, v):
    """rugs laid out for sale, or to sit on"""
    for i, (x, y, a, c) in enumerate(((0, 0, 4, 'red'), (1.9, .5, -8, 'indigo'), (-1.8, .3, 12, 'ochre'))):
        k.box((x, y, .035 + .008 * i), (1.6, 2.5, .05), c, 'goods', R=rot(a)), k.box((x, y, .045 + .008 * i), (1.1, 2.0, .05), 'cream', 'goods', R=rot(a)), k.box((x, y, .055 + .008 * i), (.7, 1.5, .05), c, 'goods', R=rot(a))
    for i in range(5):
        k.lathe([(.16, 0), (.16, 1.7)], ('teal', 'rose', 'red', 'ochre', 'indigo')[i], (-1.4 + .36 * i, 1.75, .17), 8, (1, 0, 0), 'goods')
