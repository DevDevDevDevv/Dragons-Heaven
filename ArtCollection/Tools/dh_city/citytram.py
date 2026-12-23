"""The tram: carriages one can walk through, the bellows between them, sliding doors, the track, its arch over the avenue, and the stops.
Everything here stands on the same measures as DHTram.cpp: the rail is at z 0 of a carriage, its floor at 0.50, the platform's top level with it."""
from citykit import *

TRAM = {}
RAIL, FLOOR = 9.92, .50                                 # height of the rail over the paving; of the floor over the rail
DOORS, DW = (-3.1, 2.1), 1.5                            # middles of the doorways along a carriage, and how wide they are
W, WI = 1.78, 1.64                                      # half a carriage, outside and inside
Y0, Y1 = -5.85, 4.95                                    # the walk-through end, and where the nose begins
POSTER, GUILD = (0, 6, 4, 2), (4, 6, 4, 2)


def part(fn):
    TRAM[fn.__name__] = dict(fn=fn, var=0, far=0)
    return fn


def bench(k, y0, y1, s):
    """a slatted bench along the wall on side s"""
    L, m = y1 - y0, (y0 + y1) / 2
    for i in range(5):
        k.box((s * (1.57 - .10 * i), m, .955 - (.012 if i in (0, 4) else 0)), (.082, L, .035), 'wood2' if i % 2 else 'wood')
    for i in range(4):
        k.box((s * (WI - .035 - .012 * (3 - i)), m, 1.06 + .105 * i), (.03, L, .078), 'wood2' if i % 2 else 'wood', R=rot(0, s * 6))
    k.box((s * 1.36, m, .925), (.50, L - .1, .03), 'bronze')
    for y in np.linspace(y0 + .12, y1 - .12, max(2, int(L / 1.1) + 1)):
        k.box((s * 1.18, y, .71), (.045, .05, .42), 'bronze'), k.box((s * 1.40, y, .52), (.46, .05, .04), 'bronze')
    for y in (y0 + .05, y1 - .05):
        k.tube([(s * 1.60, y, 1.42), (s * 1.38, y, 1.30), (s * 1.17, y, 1.22), (s * 1.13, y, 1.02), (s * 1.18, y, .92)], .017, 'bronze', 5)
    k.block((s * 1.37, m, .73), (.52, L, .46)), k.block((s * 1.58, m, 1.2), (.10, L, .5))


@part
def tram_car(k, v):
    """half a train: a rounded brass nose at +Y, the way through to the other half at -Y"""
    k.zones = ()
    mid, long = (Y0 + Y1) / 2, Y1 - Y0
    k.box((0, mid, .27), (2.7, long - .3, .30), 'charcoal'), k.box((0, mid, .455), (2 * W - .04, long, .07), 'wood')
    for i in range(15):                                                     # boards of the floor
        k.box((-1.54 + .22 * i, mid, .495), (.205, long - .04, .012), ('wood', 'wood2', 'wood')[i % 3])
    k.block((0, mid, .36), (2 * W, long, .28))
    for y in (-3.9, 3.9):
        k.box((0, y, .12), (2.5, 2.3, .20), 'soot')
        for s in (-1, 1):
            for e in (-.72, .72):
                k.lathe([(.225, -.09), (.225, .05), (.17, .08), (.07, .10)], 'steel', (s * 1.5, y + e, .225), 16, (s, 0, 0))
            k.box((s * 1.63, y, .24), (.10, 1.9, .14), 'bronze'), k.ball((s * 1.70, y, .24), .09, 'bronze', 8, 5)
    # the sides: a red apron, a brass belt, open windows, a cream fascia
    seg = [(Y0, DOORS[0] - DW / 2), (DOORS[0] + DW / 2, DOORS[1] - DW / 2), (DOORS[1] + DW / 2, Y1)]
    for s in (-1, 1):
        for a, b in seg:
            m, L = (a + b) / 2, b - a
            k.box((s * (W - .035), m, .84), (.07, L, 1.12), 'red'), k.box((s * (WI + .025), m, .96), (.05, L - .02, .92), 'cream')
            k.box((s * W, m, .60), (.05, L, .10), 'bronze'), k.box((s * W, m, 1.22), (.036, L - .16, .05), 'ochre')
            k.box((s * (W - .06), m, 1.43), (.20, L + .02, .075), 'bronze')                 # the sill one leans on
            n = max(1, int(round(L / .95)))
            for i in range(n + 1):
                k.box((s * (W - .07), a + .05 + (L - .10) * i / n, 1.95), (.13, .10, .99), 'red' if i in (0, n) else 'bronze')
            for i in range(n):                                              # rounded upper corners, a bar across, a blind rolled up or half down
                y0, y1 = a + .10 + (L - .10) * i / n, a + (L - .10) * (i + 1) / n
                for y, e in ((y0, 1), (y1, -1)):
                    k.hull_free([(s * (W - .02 - q), y + e * d, 2.45 - h) for q in (0, .09) for d, h in ((0, 0), (.20, 0), (.06, .06), (0, .20))], 'cream', 'paint')
                k.cyl((s * (W - .07), y0, 1.64), (s * (W - .07), y1, 1.64), .016, 'bronze', n=6)
                h = (.10, .34, .10, .10, .22)[int(k.r.integers(5))]
                k.cyl((s * (WI - .03), y0, 2.42), (s * (WI - .03), y1, 2.42), .035, 'wood', n=8), k.box((s * (WI - .02), (y0 + y1) / 2, 2.42 - h / 2), (.012, y1 - y0 - .03, h), 'ochre', 'cloth')
            k.block((s * (W - .08), m, 1.75), (.16, L, 2.6))
        k.box((s * (W - .05), mid, 2.77), (.10, long, .66), 'cream'), k.box((s * (WI + .01), mid, 2.77), (.03, long - .1, .62), 'wall2')
        k.box((s * (W + .01), mid, 2.50), (.05, long, .07), 'bronze'), k.box((s * (W + .02), mid, 3.09), (.10, long + .1, .09), 'bronze')
        k.block((s * (W - .08), mid, 2.88), (.16, long, .60))
        for d in DOORS:                                                     # the doorway: posts, a step of ribbed brass, the rail the leaves hang from, a lamp
            for e in (-1, 1):
                k.box((s * (W - .07), d + e * (DW / 2 + .02), 1.55), (.16, .07, 2.1), 'bronze')
                k.cyl((s * 1.36, d + e * (DW / 2 + .08), .50), (s * 1.36, d + e * (DW / 2 + .08), 3.12), .024, 'bronze', n=8)
                k.box((s * 1.49, d + e * (DW / 2 + .08), 1.05), (.28, .035, 1.05), 'teal')   # a screen beside the bench, against the draught
            k.box((s * (W - .02), d, .478), (.20, DW, .05), 'bronze')
            for i in range(4):
                k.box((s * (W - .09 + .05 * i), d, .505), (.018, DW - .08, .008), 'charcoal')
            k.box((s * (W + .075), d, 2.585), (.08, DW * 2 + .1, .09), 'charcoal'), k.box((s * (W + .075), d, .50), (.08, DW * 2 + .1, .035), 'charcoal')
            k.lathe([(.07, 0), (.06, .03)], 'lamp', (s * (W + .03), d, 2.80), 10, (s, 0, 0))
        for y, c in ((-4.85, (4, 1, 4, 1)), (-.50, POSTER), (3.9, GUILD)):   # painted boards over the windows
            w = 1.5 if c[3] == 1 else .84
            with k.push((s * (WI - .008), y, 2.79), -90 * s):
                k.box((0, 0, 0), (w + .07, .02, .46), 'charcoal'), k.quad((0, -.014, 0), w, .39, 'paper', 'sign', c)
        k.cyl((s * .74, Y0 + .25, 2.66), (s * .74, Y1 - .15, 2.66), .02, 'bronze', n=6)     # a rail with straps
        for y in np.arange(Y0 + .5, Y1 - .3, .62):
            if int(round(y * 10)) % 3:
                k.box((s * .74, y, 2.56), (.028, .035, .20), 'soot'), k.ring((s * .74, y, 2.41), .065, .011, 'wood2', (0, 1, 0), 10, 4)
        for y in (Y0 + .28, -.5, Y1 - .18):
            k.cyl((s * .74, y, 2.66), (s * .74, y, 3.42), .016, 'bronze', n=5)
        bench(k, Y0 + .16, DOORS[0] - DW / 2 - .16, s), bench(k, DOORS[0] + DW / 2 + .16, DOORS[1] - DW / 2 - .16, s), bench(k, DOORS[1] + DW / 2 + .16, Y1 - .10, s)
    # the roof: a shallow barrel, brass ribs, lamps in glass drops, a lantern of slats along the ridge
    k.vault(-W, W, Y0, Y1 + .06, 3.10, .52, 'cream', 12, 'paint', t=.07, solid=False)
    k.hull([(x, y, z) for y in (Y0, Y1) for x, z in ((-W, 3.14), (W, 3.14), (-1.2, 3.58), (1.2, 3.58))])
    for y in np.linspace(Y0 + .3, Y1 - .3, 8):
        k.tube([(-math.cos(a) * (W - .085), y, 3.10 + math.sin(a) * .435) for a in np.linspace(.05, PI - .05, 11)], .026, 'bronze', 5, joint=False)
    k.box((0, -.45, 3.68), (1.15, 8.6, .20), 'charcoal'), k.box((0, -.45, 3.80), (1.35, 8.9, .06), 'red')
    for y in np.arange(-4.4, 3.7, .42):
        for s in (-1, 1):
            k.box((s * .585, y, 3.68), (.03, .28, .10), 'bronze')
    for y in (-4.5, -1.8, .9, 3.6):
        k.lathe([(.08, -.07), (.17, -.03), (.17, .02)], 'bronze', (0, y, 3.545), 12), k.lathe([(.02, -.29), (.09, -.26), (.13, -.19), (.12, -.13), (.05, -.07)], 'lamp', (0, y, 3.545), 12)
    # the partition of the driver's stand
    k.box((0, Y1 - .02, 1.80), (2 * WI + .06, .08, 2.65), 'wall2'), k.box((0, Y1 - .07, 1.0), (2 * WI, .03, 1.0), 'teal'), k.box((0, Y1 - .08, 1.52), (2 * WI, .05, .06), 'bronze')
    k.half_moon(0, 3.10, WI + .06, .46, Y1 - .06, Y1 + .02, 'wall2')
    with k.push((0, Y1 - .07, 0)):
        k.board((.72, -.02, 2.06), 1.30, .65, POSTER), k.box((-.72, -.02, 1.52), (.92, .05, 1.96), 'red'), k.box((-.72, -.05, 1.98), (.60, .03, .66), 'glass', 'dark')
        for z in (1.62, 2.34):
            k.box((-.72, -.055, z), (.68, .04, .05), 'bronze')
        for x in (-1.05, -.39):
            k.box((x, -.055, 1.98), (.05, .04, .76), 'bronze')
        k.ball((-.36, -.09, 1.45), .04, 'bronze', 8, 5), k.lathe([(.10, 0), (.10, .03), (.03, .05)], 'ivory', (0, -.02, 2.72), 14, (0, -1, 0))
    # the nose: rounded in plan, leaning back, a wide dark windscreen, a lamp in a brass collar, a bumper
    P = [(-W, .30), (-W, 1.40), (-W, 2.50), (-W, 3.10), (-1.45, 3.42), (-.75, 3.58), (0, 3.62), (.75, 3.58), (1.45, 3.42), (W, 3.10), (W, 2.50), (W, 1.40), (W, .30)]
    n = len(P)
    ys = ((Y1, 1, 1), (5.45, .97, .995), (5.85, .86, .975), (6.15, .67, .94), (6.31, .42, .90), (6.36, .12, .87))
    m = len(ys)
    Q = np.array([(x * a, y - .34 * max(0, (z - 1.45) / 2.2) ** 1.3 * (y - Y1) / 1.4, .30 + (z - .30) * b) for y, a, b in ys for x, z in P])
    for lo, hi, c, kd in ((0, 1, 'red', None), (1, 2, 'glass', 'dark'), (2, 3, 'cream', None), (3, 9, 'cream', None), (9, 10, 'cream', None), (10, 11, 'glass', 'dark'), (11, 12, 'red', None)):
        k.add(Q, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(lo, hi)], c, kd)
    e = (m - 1) * n
    for a, b, c, kd in ((0, 1, 'red', None), (1, 2, 'glass', 'dark'), (2, 3, 'cream', None)):
        k.add(Q, [(e + a, e + b, e + 12 - b, e + 12 - a)], c, kd)
    k.add(Q, [tuple(e + j for j in range(3, 10))], 'cream')
    for lv, r in ((1, .045), (2, .035)):                                    # brass round the windscreen, and posts in it
        k.tube([Q[i * n + lv] for i in range(m)] + [Q[i * n + 12 - lv] for i in range(m)][::-1], r, 'bronze', 6)
    for i in (2, 4):
        for a, b in ((1, 2), (11, 10)):
            k.cyl(Q[i * n + a], Q[i * n + b], .035, 'bronze', n=6)
    k.lathe([(.36, 0), (.34, .12), (.27, .16), (.25, .10)], 'bronze', (0, 6.28, 1.02), 18, (0, 1, 0), cap=False), k.lathe([(.26, .06), (.20, .13), (.004, .165)], 'lamp', (0, 6.28, 1.02), 14, (0, 1, 0))
    k.tube([(x * W * .99, y, .42) for x, y in ((-1, 5.0), (-.97, 5.5), (-.86, 5.92), (-.66, 6.24), (-.36, 6.42), (0, 6.47), (.36, 6.42), (.66, 6.24), (.86, 5.92), (.97, 5.5), (1, 5.0))], .10, 'bronze', 8)
    k.box((0, 5.98, 3.16), (1.5, .30, .34), 'charcoal'), k.box((0, 6.13, 3.16), (1.36, .03, .24), 'ochre', 'lamp')
    k.hull([(x, y, z) for z in (.3, 3.5) for x, y in ((-W, Y1 - .06), (W, Y1 - .06), (W * .9, 5.8), (-W * .9, 5.8), (W * .45, 6.36), (-W * .45, 6.36))])
    # the end with the way through
    for s in (-1, 1):
        k.box((s * 1.225, Y0 + .04, 1.75), (1.07, .10, 2.7), 'red'), k.box((s * 1.18, Y0 + .10, 1.72), (.92, .04, 2.6), 'wall2'), k.box((s * .70, Y0 + .05, 1.56), (.07, .16, 2.12), 'bronze')
        k.block((s * 1.23, Y0 + .06, 1.8), (1.08, .14, 2.7))
    k.box((0, Y0 + .04, 2.86), (1.46, .10, .52), 'red'), k.box((0, Y0 + .10, 2.86), (1.46, .04, .50), 'wall2'), k.box((0, Y0 + .05, 2.62), (1.46, .16, .07), 'bronze'), k.block((0, Y0 + .06, 2.9), (1.46, .14, .55))
    k.half_moon(0, 3.09, W - .02, .48, Y0, Y0 + .08, 'red')
    for s in (-1, 1):
        with k.push((s * 1.17, Y0 + .13, 2.05), 180):
            k.board((0, 0, 0), .78, .39, GUILD if s > 0 else POSTER)


@part
def tram_door(k, v):
    """one leaf of a door; it slides along Y on the outside of the wall. Its middle is at 0"""
    k.zones = ()
    w = DW / 2 + .015
    k.box((0, 0, .955), (.06, w, .87), 'teal'), k.box((0, 0, 2.47), (.06, w, .16), 'teal'), k.box((0, 0, 1.43), (.075, w, .07), 'bronze'), k.box((0, 0, .56), (.075, w, .08), 'bronze')
    for s in (-1, 1):
        k.box((0, s * (w / 2 - .045), 1.93), (.06, .09, .94), 'teal'), k.box((s * .034, 0, .98), (.012, w - .20, .58), 'ochre'), k.box((s * .040, 0, .98), (.012, w - .26, .52), 'teal')
        k.cyl((s * .055, .22, 1.10), (s * .055, .22, 1.36), .016, 'bronze', n=6)
    for z in (1.66, 1.90):
        k.cyl((0, -w / 2 + .08, z), (0, w / 2 - .08, z), .014, 'bronze', n=6)
    k.block((0, 0, 1.53), (.08, w, 2.06))


@part
def tram_joint(k, v):
    """bellows between the two halves: one walks through on a plate of steel"""
    k.zones = ()
    k.box((0, 0, .47), (1.46, 1.36, .05), 'steel')
    for i in range(6):
        k.box((-.55 + .22 * i, 0, .497), (.03, 1.2, .008), 'charcoal')
    R = [(-.80, .30), (-.80, 2.58), (-.66, 2.74), (.66, 2.74), (.80, 2.58), (.80, .30)]
    ys = np.linspace(-.52, .52, 9)
    for i in range(1, 9):
        g = lambda p, q: (p[0] * (1 + q / .8), p[1] + (q if p[1] > 2 else 0))
        o0, o1 = (0, .11) if i % 2 else (.11, 0)
        for a, b in zip(R[:-1], R[1:]):
            A = [(g(a, o0), ys[i - 1]), (g(b, o0), ys[i - 1]), (g(b, o1), ys[i]), (g(a, o1), ys[i])]
            for t in (0, .02):
                k.add([(p[0] * (1 - t), y, p[1]) for p, y in A], [(0, 1, 2, 3) if t else (3, 2, 1, 0)], 'soot' if i % 2 else 'charcoal', 'dark')
    for s in (-1, 1):
        k.block((s * .84, 0, 1.6), (.14, 1.3, 2.4)), k.cyl((s * .70, -.62, 1.40), (s * .70, .62, 1.40), .018, 'bronze', n=6)
    k.block((0, 0, .40), (1.6, 1.4, .195)), k.block((0, 0, 2.82), (1.6, 1.3, .16)), k.box((0, 0, .24), (.30, 1.5, .16), 'charcoal')


@part
def tram_leg(k, v):
    """a pier of the elevated track, from the paving to its underside"""
    k.lathe_house([(1.5, -1), (1.3, .6), (.8, 1.4), (.7, 7.2), (1.2, 8.4), (1.6, 8.9)], 'wall3', n=14)
    k.box((0, 0, 9.1), (4.6, 1.4, .5), 'bronze', solid=True), k.ring((0, 0, 4), .76, .1, 'teal', n=14)
    for s in (-1, 1):
        k.cyl((s * .7, 0, 7.4), (s * 2.1, 0, 8.95), .12, 'bronze', n=8)


@part
def tram_beam(k, v):
    """ten metres of its track, along Y"""
    for s in (-1.5, 1.5):
        k.box((s, 0, 9.55), (.42, 10.12, .5), 'charcoal'), k.box((s, 0, 9.85), (.16, 10.12, .14), 'steel'), k.box((s * 1.24, 0, 9.42), (.10, 10.12, .34), 'bronze')
    for y in np.arange(-4.5, 5, 1.5):
        k.box((0, y, 9.5), (3.0, .22, .2), 'bronze')
    k.box((0, 0, 9.3), (.5, 10.12, .26), 'bronze'), k.box((0, 0, 9.63), (1.1, 10.12, .06), 'wood')      # a gangboard for whoever keeps the track
    k.block((0, 0, 9.5), (3.7, 10.1, .62))


@part
def tram_arch(k, v):
    """carries the track over Gate Avenue: two bronze bows with hangers, four stone towers beside the road. The track runs along Y; the paving is five metres below 0"""
    B, X = 19., 3.7

    def top(y):
        return 9.6 + 9.0 * (1 - (y / B) ** 2)
    for y in (-B, B):
        for x in (-X, X):
            k.lathe_house([(1.9, -7.5), (1.75, -4.2), (1.25, -3.2), (1.1, 6.6), (1.55, 8.4), (1.55, 9.0), (1.2, 9.4), (1.1, 12.2), (1.45, 12.7)], 'wall', (x, y, 0), 16)
            k.ring((x, y, -3.1), 1.34, .12, 'bronze', n=16), k.ring((x, y, 3.0), 1.22, .10, 'teal', n=16), k.ring((x, y, 9.0), 1.60, .13, 'bronze', n=16)
            k.dome((x, y, 12.7), 1.40, 1.5, 'teal', 6, n=16)
            with k.push((x, y, 0), 90 if x > 0 else -90):
                k.pod((0, -1.75, 6.2), .34), k.cyl((0, -1.1, 7.4), (0, -1.75, 7.2), .05, 'charcoal', n=5), k.cyl((0, -1.75, 7.2), (0, -1.75, 6.8), .03, 'charcoal', n=4)
        k.box((0, y, 8.75), (2 * X, 1.5, .8), 'wall3', solid=True), k.box((0, y, 9.2), (2 * X, 1.0, .16), 'bronze')
    for s in (-1, 1):
        A = [np.array((s * X, y, top(y))) for y in np.linspace(-B + .6, B - .6, 23)]
        for a, b in zip(A[:-1], A[1:]):
            d = b - a
            L, R = np.linalg.norm(d) + .17, rot(0, 0, math.degrees(math.atan2(d[2], d[1])))
            k.box((a + b) / 2, (.46, L, .62), 'bronze', R=R), k.box((a + b) / 2 + [0, 0, .36], (.62, L, .10), 'red', R=R)
        k.box((s * X, 0, 9.35), (.40, 2 * B - 2, .56), 'bronze'), k.block((s * X, 0, 9.4), (.5, 2 * B - 2, .7))
        for y in np.linspace(-15.2, 15.2, 9):
            k.cyl((s * X, y, 9.5), (s * X, y, top(y) - .25), .055, 'charcoal', n=6), k.lathe([(.16, 0), (.16, .14)], 'teal', (s * X, y, 9.62), 8)
        k.rail([(s * (X - .32), -B + 1.6, 9.62), (s * (X - .32), B - 1.6, 9.62)], 1.0, False, 2.0)
        with k.push((s * (X + .32), 0, top(0) + .3), 90 * s):              # a sun on each face, over the middle of the road
            k.lathe([(1.5, 0), (1.5, .16), (1.3, .22)], 'bronze', (0, 0, 0), 28, (0, -1, 0)), k.lathe([(1.26, .20), (1.2, .26)], 'ivory', (0, 0, 0), 28, (0, -1, 0)), k.lathe([(.62, .25), (.5, .42), (.2, .5)], 'ochre', (0, 0, 0), 20, (0, -1, 0))
            for i in range(12):
                a = TAU * i / 12
                k.hull_free([(math.cos(a + e) * r, -q, math.sin(a + e) * r) for q in (.24, .32) for r, e in ((.72, -.13), (.72, .13), (1.14, 0))], 'red' if i % 2 else 'ochre', 'paint')
    for y in np.linspace(-15.2, 15.2, 9):
        k.box((0, y, 9.02), (2 * X + .3, .34, .34), 'bronze')
    for y in np.linspace(-11.4, 11.4, 7):                                   # ties between the bows, high over the carriages
        if top(y) > 15.5:
            k.cyl((-X, y, top(y)), (X, y, top(y)), .13, 'bronze', n=8)


@part
def station(k, v):
    """a stop: the platform is level with the floor of a carriage. The track runs along Y at x = 0"""
    T, X0, X1, E = RAIL + FLOOR, 1.98, 6.70, 13.2
    k.zones = ((-.2, 3.2), (T - .2, T + 2.4))
    MX = (X0 + X1) / 2
    for y in (-10, 0, 10):                                                  # piers beside the street, arms that carry the platform over it
        k.lathe_house([(1.0, -.6), (.9, .7), (.62, 1.5), (.56, 7.2), (.95, 8.9), (.95, 9.5)], 'wall', (6.45, y, 0), 14)
        k.ring((6.45, y, 1.5), .68, .07, 'bronze', n=14), k.ring((6.45, y, 5.2), .60, .06, 'teal', n=14)
        k.box((4.45, y, 9.72), (4.7, .42, .42), 'charcoal'), k.tube([(6.1, y, 7.5), (4.6, y, 8.5), (2.6, y, 9.55)], .13, 'bronze', 8), k.ring((5.5, y, 8.95), .34, .045, 'bronze', (0, 1, 0), 14, 5)
    k.box((MX, 0, T - .25), (X1 - X0, 2 * E, .50), 'wall2', solid=True)
    k.box((X0 + .12, 0, T - .12), (.30, 2 * E + .02, .30), 'red'), k.box((X0 + .62, 0, T + .004), (.34, 2 * E - .2, .012), 'ochre'), k.box((X1 - .1, 0, T - .16), (.34, 2 * E + .04, .36), 'trim')
    for i in range(13):                                                     # slabs
        for x in (3.72, 5.42):
            k.box((x, -12.15 + 2.025 * i, T + .004), (1.62, 1.94, .012), ('wall2', 'stone', 'wall3')[(i * 2 + (x > 4)) % 3])
    LY0, LY1 = -7.15, -3.85                                                 # where the stairs arrive
    ML = (LY0 + LY1) / 2
    k.rail([(X1 - .1, -E + .1, T), (X1 - .1, LY0, T)], 1.1, False, 1.5), k.rail([(X1 - .1, LY1, T), (X1 - .1, E - .1, T)], 1.1, False, 1.5)
    for s in (-1, 1):
        k.rail([(X0 + .5, s * (E - .1), T), (X1 - .1, s * (E - .1), T)], 1.1, False, 1.3)
    # the roof
    for y in (-11.6, -7.7, -3.3, 2.0, 7.0, 11.6):
        k.lathe([(.20, 0), (.20, .16), (.11, .26), (.09, 2.2), (.16, 2.75), (.20, 2.85)], 'bronze', (6.2, y, T), 12), k.drum((6.2, y), .16, T, T + 2.9, 6)
        k.tube([(6.2, y, T + 2.0), (5.5, y, T + 2.75), (4.5, y, T + 3.15)], .055, 'bronze', 6), k.box((4.65, y, T + 3.20), (5.0, .12, .12), 'charcoal')
    k.vault(2.15, 7.15, -12.7, 12.7, T + 3.22, 1.25, 'teal', 14, t=.14, solid=False)
    k.hull([(x, y, z) for y in (-12.7, 12.7) for x, z in ((2.15, T + 3.22), (7.15, T + 3.22), (3.2, T + 4.2), (6.1, T + 4.2))])
    for y in np.linspace(-12.7, 12.7, 9):
        k.tube([(4.65 - math.cos(a) * 2.53, y, T + 3.22 + math.sin(a) * 1.29) for a in np.linspace(0, PI, 13)], .07, 'bronze', 6, joint=False)
    for x in (2.15, 7.15):
        k.box((x, 0, T + 3.20), (.22, 25.6, .20), 'bronze')
    for s in (-1, 1):                                                       # the ends are fans of coloured panes
        for i in range(7):
            a0, a1 = PI * (i + .08) / 7, PI * (i + .92) / 7
            k.hull_free([(4.65 - math.cos(a) * 2.3 * r, s * 12.62 + d, T + 3.30 + math.sin(a) * 1.08 * r) for d in (-.03, .03) for a, r in ((a0, .36), (a1, .36), (a1, 1), (a0, 1))], ('ochre', 'rose', 'ivory')[i % 3], 'paint')
        k.tube([(4.65 - math.cos(a) * .72, s * 12.62, T + 3.30 + math.sin(a) * .34) for a in np.linspace(0, PI, 9)], .04, 'bronze', 5, joint=False)
    for y in (-9.7, -5.5, -.6, 4.5, 9.4):
        k.cyl((4.3, y, T + 3.2), (4.3, y, T + 2.98), .02, 'charcoal', n=4), k.pod((4.3, y, T + 2.62), .20)
    for y in (-8.7, 7.2):                                                   # name boards hang along the platform; their words are set in the game
        k.box((3.35, y, T + 2.52), (.10, 3.5, .56), 'charcoal'), k.box((3.35, y, T + 2.52), (.13, 3.34, .42), 'ivory')
        for e in (-1.4, 1.4):
            k.cyl((3.35, y + e, T + 2.8), (3.35, y + e, T + 3.6), .025, 'bronze', n=5)
    # a clock with two faces
    k.cyl((3.35, 0, T + 3.0), (3.35, 0, T + 4.2), .035, 'bronze', n=6), k.ring((3.35, 0, T + 2.62), .42, .06, 'bronze', (0, 1, 0), 22, 6)
    for s in (-1, 1):
        k.lathe([(.40, 0), (.40, .05)], 'ivory', (3.35, 0, T + 2.62), 20, (0, s, 0))
        k.box((3.35, s * .062, T + 2.72), (.035, .015, .24), 'charcoal'), k.box((3.43, s * .062, T + 2.60), (.18, .015, .035), 'charcoal', R=rot(0, 18))
        for i in range(12):
            a = TAU * i / 12
            k.box((3.35 + math.cos(a) * .33, s * .057, T + 2.62 + math.sin(a) * .33), (.03, .012, .03), 'charcoal')
    # benches, posters, pots, a brass machine for tickets
    for y in (-.6, 4.5, 9.3):
        for i in range(5):
            k.box((5.55 + .10 * i, y, T + .46), (.08, 1.9, .035), 'wood2' if i % 2 else 'wood')
        for i in range(4):
            k.box((6.06 + .02 * i, y, T + .60 + .11 * i), (.03, 1.9, .085), 'wood2' if i % 2 else 'wood')
        for e in (-.8, 0, .8):
            k.box((5.62, y + e, T + .22), (.05, .05, .44), 'bronze'), k.box((6.02, y + e, T + .48), (.05, .05, .96), 'bronze'), k.box((5.82, y + e, T + .42), (.46, .05, .04), 'bronze')
        k.block((5.8, y, T + .24), (.58, 1.9, .48)), k.block((6.08, y, T + .7), (.12, 1.9, .5))
    for y, c in ((-10.0, POSTER), (6.95, GUILD), (2.1, POSTER)):
        with k.push((6.42, y, T + 1.55), -90):
            k.board((0, 0, 0), 1.9, .95, c)
            k.block((0, .03, -.05), (2.06, .16, 1.15))
            with k.push((0, .07, 0), 180):
                k.quad((0, -.03, 0), 1.9, .95, 'paper', 'sign', c)
        for e in (-.9, .9):
            k.cyl((6.46, y + e, T), (6.46, y + e, T + 2.1), .03, 'charcoal', n=5)
    for y in (-12.4, 12.4):
        k.lathe([(.26, 0), (.42, .30), (.46, .52), (.40, .56)], 'clay', (5.7, y, T), 14), k.drum((5.7, y), .46, T, T + .56, 8)
        for i in range(9):
            a = TAU * i / 9 + .3
            k.hull_free([(5.7 + math.cos(a) * r - math.sin(a) * e, y + math.sin(a) * r + math.cos(a) * e, T + z) for r, e, z in ((.08, .07, .5), (.08, -.07, .5), (.30, .06, .82), (.30, -.06, .82), (.52, 0, 1.02 + .2 * (i % 2)), (.2, 0, .56))], 'leaf' if i % 2 else 'leaf2', 'leaf')
    k.rbox((5.75, -11.35), (.5, .62), .08, T, T + 1.42, 'teal', .05), k.lathe([(.22, 0), (.20, .05)], 'ivory', (5.49, -11.35, T + 1.12), 14, (-1, 0, 0)), k.box((5.49, -11.35, T + .74), (.02, .30, .12), 'dark'), k.box((5.48, -11.35, T + .55), (.10, .34, .04), 'bronze')
    # the stairs: a flight to the street between brass rails, a landing on two feet
    SX, SW, FY, RUN = 9.4, 2.8, 12.7, 16.55
    k.stairs((SX, FY, 0), 180, SW, T, RUN, 'wall3')
    for s in (-1, 1):
        a, b = np.array((SX + s * (SW / 2 + .14), FY + .2, .24)), np.array((SX + s * (SW / 2 + .14), FY - RUN, T + .22))
        for i in range(13):
            p = a + (b - a) * i / 12
            k.cyl(p, p + [0, 0, .86], .035, 'charcoal', n=5)
            if i in (0, 12):
                k.lathe([(.12, 0), (.14, .1), (.08, .95), (.13, 1.02), (.02, 1.16)], 'bronze', p - [0, 0, .04], 10)
        for q in (.86, .46):
            k.cyl(a + [0, 0, q], b + [0, 0, q], .038 if q > .5 else .024, 'bronze', n=6)
        k.hull([p + [e, 0, q] for p in (a, b) for e in (-.06, .06) for q in (-.3, .92)])
    k.box((8.63, ML, T - .16), (4.6, LY1 - LY0, .32), 'wall2', solid=True), k.box((8.63, ML, T - .36), (4.2, LY1 - LY0 - .5, .16), 'charcoal'), k.box((8.7, ML, T + .004), (3.9, LY1 - LY0 - .3, .012), 'stone')
    k.rail([(X1 - .1, LY0 + .06, T), (10.86, LY0 + .06, T)], 1.1, False, 1.4), k.rail([(10.86, LY0 + .06, T), (10.86, LY1 + .1, T)], 1.1, False, 1.4), k.rail([(X1 - .1, LY1 - .06, T), (SX - SW / 2 - .2, LY1 - .06, T)], 1.1, False, 1.2)
    k.lathe_house([(.62, 3.6), (.34, 4.2), (.32, 8.6), (.62, 9.9)], 'wall', (10.35, -6.4, 0), 12), k.lathe_house([(.62, 3.6), (.34, 4.2), (.32, 8.6), (.62, 9.9)], 'wall', (8.2, -6.4, 0), 12)
    k.lathe_house([(.62, -.6), (.50, .6), (.34, 1.2), (.32, 4.0), (.62, 5.0)], 'wall', (SX, 3.6, 0), 12)
    # tickets are sold under the landing; the feet of the landing stand on that house
    C = (9.3, -7.9)
    k.rbox(C, (3.7, 5.0), .7, -.5, 3.3, 'wall', .1), k.rbox(C, (4.2, 5.5), .8, 3.3, 3.66, 'teal', .1)
    with k.push((C[0], C[1] + 2.5, 0), 180):
        k.door(-1.0, 1.0, 2.2, 0, 'red'), k.window(.7, 1.75, 1.1, 1.0, 0)
    with k.push((C[0] - 1.85, C[1], 0), -90):
        k.board((0, -.05, 2.72), 2.6, .62, (4, 1, 4, 1)), k.window(-.9, 1.7, 1.2, 1.0, 0), k.window(.9, 1.7, 1.2, 1.0, 0), k.box((0, -.20, 1.06), (3.4, .40, .07), 'wood')
    with k.push((C[0], C[1] - 2.5, 0)):
        k.vent(.6, 2.2), k.window(-.7, 1.7, .9, 1.1, 0)
    with k.push((C[0] + 1.85, C[1], 0), 90):
        k.window(-1.1, 1.7, .9, 1.1, 0), k.window(1.1, 1.7, .9, 1.1, 0)
