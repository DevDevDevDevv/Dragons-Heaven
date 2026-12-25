"""inside_third.py : the third round: pieces for rooms that were still bare or too like each other. Same frame as in inside_more.py: what stands against a wall has the
wall at +y; what is worked at is used from -x."""
import math
import numpy as np
from citykit import TAU, PI, V, rot
from inside_shell import sweep, quads, BONE, BRASS, SOOT, WARM, REDS
from inside_things import thing, body, STEEL, IRON, legs
from inside_more import bricks, books, WOOD, WOOD2, OAK
from cloths import cover

BLUE, COWL = '#3E6C9C', '#E9E6DA'


def roll(k, a, b, r, c='#EFE6CC', end='#C9B98E'):
    """a rolled drawing with a band round it"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    k.cyl(a, b, r, c, n=9)
    d = (b - a) / np.linalg.norm(b - a)
    k.lathe([(r * .55, 0), (r * .5, .004)], end, tuple(b), 8, tuple(d))
    m = a + (b - a) * .5
    k.cyl(m - d * .02, m + d * .02, r * 1.08, (REDS, '#3E5478', '#3F7A4A')[int(k.r.integers(3))], n=9)


def bankers(k, x, y, z, yaw=0):
    """the lamp of whoever reads: a green trough on a stem of brass"""
    with k.push((x, y, z), yaw):
        k.lathe([(.10, 0), (.10, .02), (.03, .05)], BRASS, n=14, kind='metal'), k.cyl((0, 0, .04), (0, 0, .34), .014, BRASS, n=7)
        t = np.linspace(-.1, PI + .1, 8)
        for (a, b) in zip(t[:-1], t[1:]):
            p, q = (math.cos(a) * .085, .30 + math.sin(a) * .085), (math.cos(b) * .085, .30 + math.sin(b) * .085)
            Q = np.array([[(p[0], -.17, p[1]), (p[0], .17, p[1]), (q[0], .17, q[1]), (q[0], -.17, q[1])]])
            quads(k, Q[:, ::-1], '#2F7A52'), quads(k, Q * [.96, 1, 1] - [0, 0, .004], '#F4EBC8')
        k.cyl((0, -.13, .325), (0, .13, .325), .026, WARM, n=8, kind='lamp')


@thing('reading_desk')
def reading_desk(k, l, w, h):
    """one sits at -x: a slope with a drawing on it, a lamp, rolls in a tray behind, and the box with the cards of who borrowed what"""
    for s in (-1, 1):
        body(k, (.06, s * (w / 2 - .16)), (l * .78, .26), .05, 0, h - .06, WOOD, .02)
        for z in (.18, .42):
            k.box((-l * .33 + .01, s * (w / 2 - .16), z), (.02, .20, .18), WOOD2), k.ball((-l * .33 - .01, s * (w / 2 - .16), z), .018, BRASS, 8, 6)
    k.box((l * .42, 0, h * .45), (.03, w - .5, h * .55), WOOD2)
    k.rbox((0, 0), (l, w), .05, h - .06, h, OAK, .015, solid=False)
    k.box((l * .42, 0, h + .07), (.12, w * .96, .14), WOOD)                    # a tray at the back
    for i in range(5):
        y = -w * .36 + i * w * .17 + float(k.r.uniform(-.03, .03))
        roll(k, (l * .40, y - .16, h + .17 + .01 * (i % 2)), (l * .43, y + .16, h + .17), .034)
    with k.push((-.10, -w * .06, h + .075), 0, -10):
        k.box((0, 0, 0), (l * .62, w * .52, .03), WOOD)
        k.box((0, 0, .018), (l * .56, w * .47, .006), ('#5F93B4', '#EFE6CC')[int(k.r.integers(2))], 'cloth')
        P = '#F1ECDF' if k.r.random() < .5 else '#3E5478'
        for i in range(7):
            a, b = float(k.r.uniform(-.15, .15)), float(k.r.uniform(-.35, .35)) * w * .5
            k.box((a, b, .0235), (.006, float(k.r.uniform(.1, .4)), .003) if i % 2 else (float(k.r.uniform(.06, .24)), .006, .003), P)
        k.box((-l * .30, 0, .03), (.02, w * .5, .03), BRASS)
    bankers(k, l * .26, w * .30, h, 90)
    k.box((-.05, w * .36, h + .07), (.26, .18, .14), WOOD2), bricks(k, [(-.14 + i * .022, w * .36, h + .15) for i in range(9)], [(.014, .15, .05)] * 9, ['#EFE6CC', '#E3D3AE', '#EFE6CC', '#C98A6A', '#EFE6CC', '#E3D3AE', '#9FB6B0', '#EFE6CC', '#E3D3AE'])
    k.lathe([(.035, 0), (.04, .03), (.02, .05), (.02, .06)], SOOT, (-.22, w * .20, h), 10), k.cyl((-.22, w * .20, h + .04), (-.16, w * .23, h + .20), .005, '#E9E6DA', n=4)


@thing('tube_rack')
def tube_rack(k, l, w, h):
    """rolled drawings in round pigeonholes, one above another, each row with its number"""
    k.box((0, .03, h / 2), (l, w - .06, h), WOOD2)
    k.box((0, -w / 2 + .03, .07), (l + .04, .08, .14), WOOD), k.box((0, 0, h + .03), (l + .10, w + .06, .06), OAK)
    for s in (-1, 1):
        k.box((s * (l / 2 - .02), -.02, h / 2), (.08, w, h), WOOD)
    y, d = -w / 2, .20
    nx, nz = int((l - .16) / d), int((h - .30) / (d * .92))
    for j in range(nz):
        for i in range(nx - j % 2):
            x, z = -(nx - 1) * d / 2 + i * d + (d / 2 if j % 2 else 0), .27 + j * d * .92
            k.lathe([(.092, 0), (.092, .035), (.074, .035), (.074, -.01)], BRASS if (i + j) % 5 == 0 else OAK, (x, y + .005, z), 12, (0, -1, 0), cap=False)
            k.lathe([(.075, .0), (.01, .001)], SOOT, (x, y + .001, z), 12, (0, -1, 0), 'dark', cap=False)
            if k.r.random() < .72:
                q = float(k.r.uniform(.02, .16))
                c = ('#EFE6CC', '#E3D3AE', '#5F93B4', '#EFE6CC', '#D8B9A0')[int(k.r.integers(5))]
                k.cyl((x + .012, y + .01, z - .01), (x + .012, y - q, z - .01), .052, c, n=9), k.lathe([(.034, .0), (.004, .003)], '#8C7A58', (x + .012, y - q, z - .01), 8, (0, -1, 0))
                if k.r.random() < .4:
                    k.box((x + .012, y - q - .004, z - .08), (.04, .004, .06), REDS)


@thing('easel')
def easel(k, l, w, h):
    """a drawing pinned to a board on three legs; one looks at it from -x"""
    for s in (-1, 1):
        k.cyl((-l * .34, s * w * .40, 0), (.06, s * w * .12, h), .026, OAK, n=6)
    k.cyl((l * .45, 0, 0), (.06, 0, h * .92), .026, OAK, n=6), k.box((-.16, 0, h * .40), (.10, w * .9, .04), WOOD)
    with k.push((-.09, 0, h * .66), 0, 14):
        k.box((0, 0, 0), (.03, w, h * .50), WOOD2)
        blue = k.r.random() < .55
        k.box((-.018, 0, 0), (.006, w * .92, h * .46), '#4E86AC' if blue else '#EFE6CC', 'cloth')
        c = '#F1ECDF' if blue else '#7E2B27'
        a, b = w * .34, h * .05
        P = [(-a, 0), (-a * .7, b), (a * .4, b * 1.3), (a * .8, b * .5), (a, b * .5), (a, -b * .3), (a * .7, -b * .5), (-a * .6, -b * .4), (-a, 0)]     # a long body with a lip: whoever knows it knows what it is
        for (p, q), (r, s) in zip(P, P[1:]):
            n = math.hypot(r - p, s - q)
            k.box((-.023, (p + r) / 2, (q + s) / 2), (.004, n, .010), c, R=rot(0, 0, math.degrees(math.atan2(s - q, r - p))))
        for i in range(5):
            y = -a + 2 * a * i / 4
            k.box((-.023, y, -h * .12), (.004, .006, h * .05), c), k.box((-.023, y * .9, -h * .165 - .012 * (i % 2)), (.004, w * .11, .008), c)
        k.box((-.023, 0, -h * .12), (.004, 2 * a, .006), c)
        for sy in (-1, 1):
            for sz in (-1, 1):
                k.ball((-.026, sy * w * .43, sz * h * .21), .012, REDS, 7, 5)


@thing('dragon_mock')
def dragon_mock(k, l, w, h):
    """Dragon Fire in wood and plaster, as large as the real one, on trestles: the long white cowl, humped over the muzzle, the blue barrel with its flared lip, the two
    white guards bent before it, three short pipes at its tail. Its muzzle looks along -x. Chalk marks and tags: it is there to be measured."""
    zc = h * .62
    for x in (-l * .24, l * .20):                                            # trestles
        for s in (-1, 1):
            k.cyl((x - .22, s * w * .42, 0), (x, s * w * .10, zc - .28), .045, OAK, n=7), k.cyl((x + .22, s * w * .42, 0), (x, s * w * .10, zc - .28), .045, OAK, n=7)
        k.box((x, 0, zc - .27), (.22, w * .56, .08), WOOD), k.cyl((x - .16, -w * .34, .38), (x - .16, w * .34, .38), .025, OAK, n=6)
    t = np.linspace(0, 1, 13)                                                 # the cowl: a shell over the upper half, thickest above the muzzle
    X = -l * .40 + l * .86 * t
    Hh = .44 * (1 - t) ** .75 + .10 + .10 * np.exp(-((t - .10) / .10) ** 2)
    W2 = .34 * (1 - t) ** .6 + .07
    a = np.radians(np.linspace(-28, 208, 15))
    G = np.stack([np.repeat(X[:, None], 15, 1), np.cos(a)[None] * W2[:, None], zc + np.sin(a)[None] * Hh[:, None]], 2)
    N = G - np.stack([np.zeros((13, 15)), np.cos(a)[None] * .035 * np.ones((13, 1)), np.sin(a)[None] * .035 * np.ones((13, 1))], 2)
    q = lambda G: np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 4, 3)
    quads(k, q(G), COWL), quads(k, q(N)[:, ::-1], '#8C877C')
    for i in (0, -1):                                                         # its edges
        E = np.stack([G[i, :-1], G[i, 1:], N[i, 1:], N[i, :-1]], 1)
        quads(k, E if i == 0 else E[:, ::-1], '#B9B4A6')
    for j in (0, -1):
        E = np.stack([G[:-1, j], N[:-1, j], N[1:, j], G[1:, j]], 1)
        quads(k, E if j else E[:, ::-1], '#B9B4A6')
    for s in (-1, 1):                                                         # the red flash on the flank
        Z = [(-l * .20, .16), (-l * .08, .03), (-l * .05, .13), (l * .10, -.02)]
        for (x0, z0), (x1, z1) in zip(Z, Z[1:]):
            m = (x0 + x1) / 2
            f = np.interp(m, X, W2)
            k.box((m, s * (f * .985), zc + (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0), .035, .055), REDS, R=rot(0, -math.degrees(math.atan2(z1 - z0, x1 - x0))))
    k.lathe([(.12, 0), (.16, .4), (.17, l * .40), (.17, l * .56), (.23, l * .60), (.26, l * .64), (.22, l * .64), (.17, l * .60), (.15, l * .50)], BLUE, (l * .16, 0, zc - .04), 22, (-1, 0, 0), 'metal', cap=False)
    k.lathe([(.16, 0), (.01, .01)], SOOT, (-l * .34, 0, zc - .04), 18, (-1, 0, 0), 'dark', cap=False)
    k.lathe([(.05, 0), (.08, .06), (.08, l * .50), (.10, l * .52), (.07, l * .54)], '#4F7FAE', (l * .12, 0, zc - .30), 14, (-1, 0, 0), 'metal')
    for s in (-1, 1):                                                         # the guards
        C = np.array([(-l * .30, s * .30, zc - .22), (-l * .40, s * .36, zc + .02), (-l * .46, s * .34, zc + .30), (-l * .485, s * .24, zc + .32), (-l * .495, s * .17, zc + .02), (-l * .47, s * .13, zc - .30), (-l * .38, s * .10, zc - .42)])
        C = np.vstack([C[0], C, C[-1]])
        u = np.linspace(0, .999, 5)[:-1, None]
        sweep(k, np.vstack([.5 * (2 * B + (D - A) * u + (2 * A - 5 * B + 4 * D - E) * u ** 2 + (3 * B - A - 3 * D + E) * u ** 3) for A, B, D, E in zip(C, C[1:], C[2:], C[3:])]), .062, COWL, n=11)
    for i, y in enumerate((-.09, 0, .09)):
        k.cyl((l * .40, y, zc + .02), (l * (.49 - .012 * abs(i - 1)), y, zc + .06), .035, BLUE, n=9), k.lathe([(.026, 0), (.004, .002)], SOOT, (l * (.49 - .012 * abs(i - 1)), y, zc + .06), 8, (1, 0, .1), 'dark')
    for x, s in ((-l * .12, 1), (l * .06, -1), (l * .28, 1)):                # tags on strings
        f = float(np.interp(x, X, W2))
        k.cyl((x, s * f, zc - .05), (x, s * (f + .02), zc - .24), .004, '#8C7A58', n=4), k.box((x, s * (f + .02), zc - .30), (.08, .008, .12), '#EFE6CC')


@thing('ice_stack')
def ice_stack(k, l, w, h):
    """blocks of ice from the machine, half under sacks that hang down over their sides, water round their feet, the tongs on top"""
    k.box((0, 0, .05), (l, .10, .10), WOOD2)
    for s in (-1, 1):
        k.box((0, s * w * .40, .05), (l, .10, .10), WOOD2)
    for i in range(6):
        k.box((-l / 2 + l * (i + .5) / 6, 0, .125), (l / 6 - .05, w * .98, .05), OAK)
    n, m, o = max(2, int(l / .75)), max(1, int(w / .55)), max(1, int((h - .15) / .38))
    H = (h - .17) / o
    split = max(1, n // 2)                                                    # from this row on the sacks lie over it
    lay = {}
    for a in range(n):
        for b in range(m):
            for c in range(o):
                if o > 1 and c == o - 1 and a < split and (a, b) != (0, 0) and k.r.random() < .5:
                    continue
                s = float(k.r.uniform(.93, .975))
                x, y, z = -l / 2 + l * (a + .5) / n, -w / 2 + w * (b + .5) / m, .15 + H * (c + .5)
                L, W = l / n * s, w / m * s
                lay[a, b] = z + H / 2 - .01
                k.rbox((x, y), (L, W), .05, z - H / 2 + .008, z + H / 2 - .01, ('#BFE0EA', '#A9D2E2', '#D3ECF0')[int(k.r.integers(3))], .035, solid=False, kind='metal')
                for i in range(2):                                            # cracks and air in the ice, on the side one sees
                    q = float(k.r.uniform(-.3, .3)) * L
                    if b == 0:
                        k.box((x + q, y - W / 2 - .001, z + float(k.r.uniform(-.2, .2)) * H), (.012, .006, H * float(k.r.uniform(.25, .5))), '#EAF6F8', 'metal', R=rot(0, float(k.r.uniform(-35, 35))))
    top = .15 + H * o - .01
    x0 = -l / 2 + l * split / n + .02
    q = (x0 + l / 2 + .02) / 2                                                # two sacks, the second a little over the first
    cover(k, x0, x0 + q - x0 + .04, -w / 2, w / 2, top, (.15 + (h - .15) * .34, .15 + (h - .15) * .25), '#B39A6C', int(l * 100 + h * 10), '#7C6840')
    cover(k, q - .04, l / 2 + .02, -w / 2, w / 2, top + .014, (.15 + (h - .15) * .52, .15 + (h - .15) * .4), '#A58C5C', int(l * 100 + h * 10) + 1, '#7C6840')
    x, y, z = -l / 2 + l * .5 / n, -w / 2 + w * .5 / m, lay[0, 0]
    r = min(l / n, w / m) * .5
    with k.push((x, y, z + .022), 28):                                        # tongs: two bows that cross in a rivet, a grip on each, points turned in
        for s in (-1, 1):
            e = .012 * s
            sweep(k, [(-r * .92, s * r * .34, e * .3), (-r * .60, s * r * .30, e * .5), (-r * .16, 0, e), (r * .24, -s * r * .46, e * .5), (r * .62, -s * r * .44, 0), (r * .84, -s * r * .12, 0)], [.020, .020, .024, .022, .018, .006], IRON, n=7)
            k.ring((-r * 1.02, s * r * .36, 0), r * .13, .013, IRON, n=14, m=5)
        k.lathe([(.034, -.03), (.034, .03), (.02, .04)], BRASS, (-r * .16, 0, 0), 10, kind='metal')
    for a, b, d in ((-l * .33, -w * .5 - .16, .22), (l * .05, -w * .5 - .10, .16), (-l * .5 - .08, w * .1, .18)):      # water on the floor
        k.lathe([(d, .004), (d * .6, .010), (.01, .012)], '#9FC4D0', (a, b, 0), 14, kind='metal', squash=.6)


@thing('wind_tunnel')
def wind_tunnel(k, l, w, h):
    """two great horns of copper mouth to mouth; between them hangs a small ship in the draught of the fan. Looked at from the side."""
    zc, R = h * .56, h * .40
    for s in (-1, 1):
        k.lathe([(R, 0), (R * 1.02, .15), (R * .80, l * .14), (R * .62, l * .26), (R * .60, l * .33), (R * .66, l * .35), (R * .58, l * .35), (R * .54, l * .30), (R * .70, l * .14), (R * .93, .04), (R, 0)], ('#A5673A', '#8E5A3E')[s > 0], (s * l * .47, 0, zc), 28, (-s, 0, 0), 'metal', cap=False)
        for q, r in ((.02, 1.03), (.16, .80), (.32, .63)):
            k.ring((s * (l * .47 - l * q), 0, zc), R * r, .035, BRASS, (1, 0, 0), 28, 6, 'metal')
        for x in (l * .20, l * .40):
            for y in (-1, 1):
                k.cyl((s * x, y * w * .40, 0), (s * x, y * R * .45, zc - R * .50), .06, IRON, n=8)
            k.box((s * x, 0, .06), (.16, w * .90, .12), IRON)
    for i in range(6):                                                        # the fan
        with k.push((l * .40, 0, zc), 0, 0, 0, R=rot(0, 0, 60 * i)):
            k.box((0, 0, R * .42), (.05, R * .30, R * .62), '#C9B98E', R=rot(28))
    k.lathe([(.05, -.16), (.16, -.08), (.16, .12), (.10, .16)], BRASS, (l * .40, 0, zc), 14, (-1, 0, 0), 'metal')
    k.cyl((l * .40, 0, zc), (l * .47 + .12, 0, zc), .05, STEEL, n=8), body(k, (l * .47, 0), (.34, .5), .08, 0, zc * .55, '#4F6B66'), k.cyl((l * .47 + .1, 0, zc * .5), (l * .47 + .1, 0, zc), .05, '#7E2B27', n=8)
    k.lathe([(.02, -.42), (.10, -.30), (.15, 0), (.12, .28), (.03, .46)], COWL, (0, 0, zc), 14, (1, 0, 0))                    # the ship that is tried
    for s in (-1, 1):
        k.box((.10, s * .20, zc + .01), (.18, .22, .015), '#7E2B27'), k.cyl((.0, s * .02, zc + .14), (.0, s * .06, h * .98), .005, SOOT, n=4), k.box((.38, s * .06, zc + .06), (.10, .02, .12), '#7E2B27')
    k.box((0, 0, h * .985), (.9, .10, .05), IRON)
    for s in (-1, 1):
        k.cyl((s * .42, 0, h * .985), (s * l * .13, 0, zc + R * .60), .03, IRON, n=7)
    for i in range(5):                                                        # threads of wool in the wind
        k.cyl((-l * .11, -.28 + .14 * i, zc + .22 * math.sin(i * 1.9)), (l * .02, -.28 + .14 * i, zc + .22 * math.sin(i * 1.9) + .03), .006, REDS, n=4)
    k.box((0, 0, zc - R * .95), (l * .30, .5, .06), OAK), k.box((0, 0, (zc - R * .95) / 2), (.12, .12, zc - R * .95), IRON)
    for x in (-.3, 0, .3):
        k.lathe([(.10, 0), (.10, .05), (.08, .06)], BRASS, (x, -.22, zc - R * .95 + .13), 14, (0, -1, 0), 'metal'), k.lathe([(.08, 0), (.01, .001)], '#F1ECDF', (x, -.283, zc - R * .95 + .13), 14, (0, -1, 0), cap=False)
        k.box((x + .02, -.286, zc - R * .95 + .15), (.008, .004, .06), REDS)


@thing('shower_row')
def shower_row(k, l, w, h):
    """stalls along the wall: tiles, a pipe above, a rose of brass in each, a curtain before every other one"""
    n = max(2, int(l / 1.1))
    k.box((0, w / 2 - .03, h / 2), (l, .06, h), '#B9CFC8'), k.box((0, 0, .06), (l, w, .12), '#8FA8A2')
    bricks(k, [(-l / 2 + .16 + i * .30, w / 2 - .065, .30 + j * .30) for i in range(int(l / .30)) for j in range(int((h - .3) / .30))], [(.28, .012, .28)] * (int(l / .30) * int((h - .3) / .30)),
           [('#D9E6DF', '#CADCD5', '#E3EDE6')[(i * 7 + j * 3) % 3] if j != 4 else '#3E7A78' for i in range(int(l / .30)) for j in range(int((h - .3) / .30))], faces=('-y',))
    k.cyl((-l / 2, w / 2 - .14, h - .08), (l / 2, w / 2 - .14, h - .08), .04, BRASS, n=9)
    for i in range(n + 1):
        x = -l / 2 + l * i / n
        k.box((x, .04, h * .47), (.05, w - .16, h * .86), '#5F8A84'), k.box((x, .04, h * .915), (.07, w - .12, .05), BRASS)
    k.cyl((-l / 2, -w / 2 + .06, h * .90), (l / 2, -w / 2 + .06, h * .90), .018, STEEL, n=6)
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        k.cyl((x, w / 2 - .14, h - .08), (x, w / 2 - .40, h - .16), .022, BRASS, n=7), k.lathe([(.03, 0), (.11, -.07), (.11, -.09), (.02, -.092)], BRASS, (x, w / 2 - .42, h - .16), 14, kind='metal', cap=False)
        k.cyl((x, w / 2 - .10, h - .10), (x, w / 2 - .10, 1.0), .018, BRASS, n=6), k.ring((x, w / 2 - .16, 1.12), .07, .014, REDS if i % 2 else '#3E5478', (0, 1, 0), 14, 5), k.lathe([(.05, 0), (.03, .03)], SOOT, (x, 0, .12), 10)
        if k.r.random() < .55:
            a, b = x - l / n * .44, x + l / n * float(k.r.uniform(-.1, .40))
            m = 8
            X = np.linspace(a, b, m + 1)
            Y = -w / 2 + .06 + .035 * (-1) ** np.arange(m + 1)
            Q = np.array([[(X[j], Y[j], .30), (X[j + 1], Y[j + 1], .30), (X[j + 1], Y[j + 1], h * .895), (X[j], Y[j], h * .895)] for j in range(m)])
            c = ('#D9CFB4', '#A9C3BC', '#C98A6A')[int(k.r.integers(3))]
            quads(k, Q, c, 'cloth'), quads(k, Q[:, ::-1] + [0, .01, 0], c, 'cloth')


@thing('towel_rack')
def towel_rack(k, l, w, h):
    """bars with towels over them, slippers underneath"""
    for s in (-1, 1):
        k.box((s * l / 2, 0, h / 2), (.05, .06, h), OAK), k.box((s * l / 2, 0, .03), (.07, w, .06), OAK)
        for z, y in ((h * .98, 0), (h * .72, -.12), (h * .72, .12)):
            k.box((s * l / 2, y / 2, z), (.045, abs(y) + .06, .045), OAK)
    for z, y in ((h * .98, 0), (h * .72, -.12), (h * .72, .12)):
        k.cyl((-l / 2, y, z), (l / 2, y, z), .018, BRASS, n=7)
        x = -l / 2 + .06
        while x < l / 2 - .3:
            d = min(float(k.r.uniform(.28, .5)), l / 2 - .05 - x)
            c = ('#EDE6D4', '#A9C3BC', '#C98A6A', '#E3D3AE', '#8FA8B8')[int(k.r.integers(5))]
            if k.r.random() < .8:
                for s in (-1, 1):
                    q = float(k.r.uniform(.24, .42))
                    k.box((x + d / 2, y + s * .024, z - q / 2 + .02), (d, .014, q), c, 'cloth'), k.box((x + d / 2, y + s * .033, z - q + .08), (d, .004, .03), REDS if c == '#EDE6D4' else 'cream', 'cloth')
                k.box((x + d / 2, y, z + .022), (d, .06, .012), c, 'cloth')
            x += d + .05
    for i in range(int(l / .35)):
        x = -l / 2 + .2 + i * .35
        for s in (-1, 1):
            k.rbox((x + s * .055, float(k.r.uniform(-.04, .04))), (.08, .24), .035, 0, .035, OAK, .01, solid=False), k.box((x + s * .055, -.04, .05), (.085, .06, .03), '#7E2B27', 'cloth')


@thing('kit_pile')
def kit_pile(k, l, w, h):
    """a counter where new men are clothed: folded coats, belts in coils, helmets, a row of boots below, the list on a nail"""
    legs(k, l, w, h * .74, OAK, .07), k.rbox((0, 0), (l, w), .04, h * .74, h * .79, WOOD, .015, solid=False), k.box((0, 0, .22), (l - .1, w - .1, .04), WOOD2)
    n = int(l / .48)
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        m, c = int(k.r.integers(2, 6)), ('#5F7352', '#7E2B27', '#4A5378', '#8C7A58')[int(k.r.integers(4))]
        for j in range(m):
            k.rbox((x + float(k.r.uniform(-.015, .015)), -w * .20), (.38, .30), .04, h * .79 + .06 * j, h * .79 + .06 * j + .054, c, .018, solid=False, kind='cloth')
        if i % 3 == 0:
            z = h * .79 + .06 * m
            k.lathe([(.15, 0), (.145, .03), (.12, .10), (.05, .15), (.01, .155)], ('#6F7A55', '#8E9A96')[i % 2], (x, -w * .20, z), 16)
        k.ring((x, w * .24, h * .79 + .03), .09, .025, '#6E4A30', n=14, m=5), k.box((x + .09, w * .24, h * .79 + .03), (.03, .06, .05), BRASS)
    for i in range(int(l / .26)):
        x = -l / 2 + .16 + i * .26
        for s in (-1, 1):
            k.rbox((x + s * .05, -w * .16), (.08, .24), .035, .24, .30, SOOT, .015, solid=False), k.cyl((x + s * .05, -w * .08, .28), (x + s * .05, -w * .08, .52), .045, '#4A3A34', n=8)
    k.box((l / 2 + .01, 0, h * .62), (.012, .22, .30), '#EFE6CC', 'cloth')


@thing('valve_tree')
def valve_tree(k, l, w, h):
    """pipes as thick as a leg that go up and over, each with a wheel, a glass and a tag; one works at them from -y"""
    n = max(3, int(l / .55))
    C = ('#A5673A', '#5F7F88', '#8E4E2C', '#6F8A7E')
    k.box((0, .10, .08), (l, w * .7, .16), '#6E6A64')
    for x in (-l * .40, 0, l * .40):                                          # the saddles the lower pipe lies in
        k.box((x, .12, .23), (.16, .30, .30), '#55524F')
    for z in (.42, h - .22):
        k.cyl((-l / 2, .12, z), (l / 2, .12, z), .13, C[1 if z < 1 else 0], n=12, kind='metal')
        for s in (-1, 1):
            k.lathe([(.18, 0), (.18, .05), (.13, .07)], BRASS, (s * (l / 2 - .02), .12, z), 14, (s, 0, 0), 'metal')
    for i in range(n):
        x, c = -l / 2 + l * (i + .5) / n, C[i % 4]
        k.cyl((x, .12, .42), (x, .12, h - .22), .075, c, n=10, kind='metal')
        for z in (.62, h - .46):
            k.ring((x, .12, z), .09, .025, BRASS, n=14, m=5)
        z = 1.05 + .22 * (i % 3)
        k.ball((x, .12, z), .13, c, 12, 8, 'metal'), k.cyl((x, .10, z), (x, -w * .38, z), .025, STEEL, n=7)
        k.ring((x, -w * .38, z), .16, .024, REDS if i % 2 else '#D9A93A', (0, 1, 0), 20, 6)
        for q in range(4):
            a = TAU * q / 4 + i
            k.cyl((x, -w * .38, z), (x + math.cos(a) * .16, -w * .38, z + math.sin(a) * .16), .012, REDS if i % 2 else '#D9A93A', n=5)
        if i % 2 == 0:
            zz = h - .72
            k.lathe([(.10, 0), (.10, .06), (.085, .07)], BRASS, (x, .05, zz), 14, (0, -1, 0), 'metal'), k.lathe([(.085, .0), (.01, .001)], '#F1ECDF', (x, -.021, zz), 14, (0, -1, 0), cap=False), k.box((x + .02, -.026, zz + .02), (.008, .004, .07), REDS)
        k.box((x + .06, -w * .1, z - .22), (.09, .006, .12), 'cream', 'cloth')


@thing('wall_bars')
def wall_bars(k, l, w, h):
    """bars to climb and hang from, a mat on the floor before them"""
    n = max(2, int(l / 1.05))
    for i in range(n + 1):
        k.box((-l / 2 + l * i / n, w / 2 - .12, h / 2), (.06, .16, h), OAK)
    for j in range(int((h - .3) / .20)):
        k.cyl((-l / 2, w / 2 - .20, .25 + j * .20), (l / 2, w / 2 - .20, .25 + j * .20), .020, '#C99A62', n=7)
    k.cyl((-l / 2, -w * .12, h - .06), (l / 2, -w * .12, h - .06), .022, '#C99A62', n=7)
    for i in range(n + 1):
        k.box((-l / 2 + l * i / n, w * .12, h - .04), (.05, w * .62, .05), OAK)
    k.rbox((0, -w * .20), (l * .96, w * .56), .05, 0, .07, '#4A5378', .02, solid=False, kind='cloth')
    sweep(k, [(l * .22, -w * .12, h - .06), (l * .23, -w * .12, h * .5), (l * .20, -w * .14, .10)], .022, '#C9B98E', n=7), k.ball((l * .20, -w * .14, .14), .055, '#C9B98E', 9, 7)
