"""inside_more.py : what fills the rooms between their landmarks, and what stands at the station. Same frame as in inside_things.py. What stands against a wall has the
wall at +y and shows its front to -y; busts and suits of armour look along +x."""
import math
import numpy as np
from citykit import TAU, PI, V, rot, hexrgb
import cityrooms as R
from inside_shell import plating, lines, flat, sweep, quads, BONE, BRASS, SOOT, WARM, REDS
from cloths import flag_on
from inside_things import thing, body, STEEL, IRON, OLIVE, TIN, GLASSY, legs, lamps, dials

WOOD, WOOD2, OAK = '#7C4A34', '#5E3A2C', '#A97C4E'
BOOKS = ('#A33A2E', '#4A5378', '#C9963F', '#3F7A4A', '#E9DEBE', '#6E4A30', '#7E2B27', '#3E5478', '#8C7A58')
FACES = {'-x': (0, 4, 7, 3), '+x': (1, 2, 6, 5), '-y': (0, 1, 5, 4), '+y': (3, 7, 6, 2), '-z': (0, 3, 2, 1), '+z': (4, 5, 6, 7)}


def bricks(k, C, S, colours, kind='paint', faces=('-x', '+x', '-y', '+y', '+z')):
    """many boxes in one go: middles (n, 3), sizes (n, 3), one colour each"""
    C, S = np.asarray(C, float).reshape(-1, 3), np.asarray(S, float).reshape(-1, 3) / 2
    if not len(C):
        return
    U = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
    P = C[:, None] + U[None] * S[:, None]
    c = np.array([hexrgb(q) if isinstance(q, str) else q for q in colours], float).reshape(-1, 3)
    if len(c) == 1:
        c = np.repeat(c, len(C), 0)
    for f in faces:
        quads(k, P[:, list(FACES[f])], c, kind)


def books(k, x0, x1, y, z, depth, high, tones=BOOKS, skip=.06, front=-1):
    """a row of books on a board: their backs towards -y (front=-1) or +y"""
    g, x, C, S, T, B = k.r, x0, [], [], [], []
    while x < x1 - .04:
        t = float(g.uniform(.045, .115))
        t = min(t, x1 - x)
        if g.random() > skip:
            q, d = float(g.uniform(.62, .92)) * high, depth * float(g.uniform(.82, .98))
            C.append((x + t / 2, y + front * (d - depth) / 2, z + q / 2)), S.append((t - .008, d, q)), T.append(tones[int(g.integers(len(tones)))])
            if g.random() < .35:
                B.append((x + t / 2, y + front * (d - depth / 2 + .002), z + q * .72))
        x += t
    f = ('-y' if front < 0 else '+y',)
    bricks(k, C, S, T, faces=f + ('-x', '+x', '+z'))
    bricks(k, B, [(.03, .006, .05)] * len(B), [BRASS] * len(B), 'metal', f)


# ---------------------------------------------------------------------------------------------- against the walls
@thing('bookcase')
def bookcase(k, l, w, h):
    k.box((0, w / 2 - .02, h / 2), (l, .04, h), '#4B2E24')
    n, m = max(3, int(h / .42)), max(1, int(round(l / 1.25)))
    for i in range(m + 1):
        k.box((-l / 2 + .03 + (l - .06) * i / m, 0, h / 2), (.06, w, h), WOOD)
    k.rbox((0, 0), (l + .10, w + .06), .04, h - .10, h, WOOD, .02, solid=False), k.box((0, 0, .06), (l, w, .12), WOOD2)
    for j in range(n):
        z = .12 + (h - .24) * j / n
        k.box((0, 0, z), (l, w - .02, .035), '#8C4A36')
        for i in range(m):
            a, b = -l / 2 + .07 + (l - .06) * i / m, -l / 2 - .01 + (l - .06) * (i + 1) / m
            u = k.r.random()
            if u < .80:
                books(k, a, b if u > .2 else a + (b - a) * .7, -.02, z + .02, w * .72, (h - .24) / n - .06)
            elif u < .9:
                k.lathe([(.07, 0), (.11, .08), (.05, .20), (.07, .24)], ('#3E5478', '#5F8A78', '#C9963F')[int(k.r.integers(3))], ((a + b) / 2, -.03, z + .02), 12)
            else:
                k.box(((a + b) / 2, 0, z + .11), ((b - a) * .7, w * .6, .18), '#8C7A58'), k.box(((a + b) / 2, -w * .3 - .004, z + .11), (.16, .01, .08), 'paper')
    for i in range(m + 1):
        k.lathe([(.035, 0), (.035, .02), (.01, .03)], BRASS, (-l / 2 + .03 + (l - .06) * i / m, -w / 2, h - .2), 8, (0, -1, 0), 'metal')


@thing('books_both')
def books_both(k, l, w, h):
    n, m = max(4, int(h / .40)), max(1, int(round(l / 1.2)))
    for i in range(m + 1):
        k.box((-l / 2 + .03 + (l - .06) * i / m, 0, h / 2), (.06, w, h), WOOD)
    k.box((0, 0, h / 2), (l, .03, h), '#4B2E24'), k.rbox((0, 0), (l + .08, w + .08), .05, h - .08, h, WOOD, .02, solid=False), k.box((0, 0, .06), (l, w, .12), WOOD2)
    for j in range(n):
        z = .12 + (h - .22) * j / n
        k.box((0, 0, z), (l, w - .02, .035), '#8C4A36')
        for i in range(m):
            a, b = -l / 2 + .07 + (l - .06) * i / m, -l / 2 - .01 + (l - .06) * (i + 1) / m
            for s in (-1, 1):
                books(k, a, b if k.r.random() < .75 else a + (b - a) * .66, s * w * .25, z + .02, w * .40, (h - .22) / n - .06, front=s)
    for s in (-1, 1):
        k.box((s * (l / 2 + .012), 0, h * .72), (.02, w * .5, .22), BRASS, 'metal'), k.box((s * (l / 2 + .024), 0, h * .72), (.01, w * .38, .14), 'cream')


@thing('sacks')
def sacks(k, l, w, h):
    g = k.r
    n = int(l / .56)
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        s = 1 + float(g.uniform(-.08, .08))
        if g.random() < .45:
            R.sack(k, (x, -w * .18, 0), .24 * s, .62 * s, ('ochre', 'cream', 'rust')[int(g.integers(3))])
        else:
            for j in range(2):
                k.lathe([(.05, -.34), (.17, -.27), (.20, 0), (.17, .27), (.05, .34)], ('#C9B48C', '#B8A078', '#D3C3A0')[int(g.integers(3))], (x, -w * .16, .17 + j * .29), 12, (float(g.uniform(-.2, .2)), 1, 0), squash=.86)
        for j in range(max(1, int((h - .1) / .3))):
            k.lathe([(.05, -.40), (.19, -.31), (.22, 0), (.19, .31), (.05, .40)], ('#C9B48C', '#B8A078', '#D3C3A0', '#A8926C')[int(g.integers(4))], (x + (.12 if j % 2 else 0), w * .22, .17 + j * .29), 12, (1, float(g.uniform(-.25, .25)), 0), squash=.82)
    k.lathe([(.13, 0), (.13, .008)], REDS, (0, -w * .02, h * .46), 16, (0, -1, .1))


@thing('barrels')
def barrels(k, l, w, h):
    g, n = k.r, max(2, int(l / .74))
    for i in range(n):
        x, r = -l / 2 + l * (i + .5) / n, min(l / n / 2 - .03, .36)
        p = ('#6F7A55', '#7E4634', '#5F7F88', '#C9963F')[int(g.integers(4))]
        y = float(g.uniform(-.1, .1)) * w
        if g.random() < .3:
            R.barrel(k, (x, y, 0), r, h * .78, WOOD, tap=g.random() < .5)
            continue
        k.lathe([(r * .94, 0), (r, .03), (r, h * .76), (r * .94, h * .79), (r * .86, h * .79), (r * .86, h * .76), (.01, h * .76)], p, (x, y, 0), 18)
        for z in (.26, .52):
            k.ring((x, y, h * z), r, .022, p, n=18, m=4)
        k.lathe([(.05, 0), (.05, .04)], BRASS, (x + r * .5, y, h * .76), 8), k.lathe([(r + .003, h * .56), (r + .003, h * .70)], ('cream', REDS)[int(g.integers(2))], (x, y, 0), 18, cap=False)
    if n > 2 and g.random() < .6:
        k.lathe([(.05, .0), (.05, .02), (.14, .05), (.14, .22)], TIN, (0, 0, h * .8), 14, cap=False)


@thing('gas_bottles')
def gas_bottles(k, l, w, h):
    n = max(3, int(l / .34))
    k.box((0, 0, .04), (l, w, .08), IRON, 'metal')
    P = ('#A33A2E', '#5F8A78', '#C9963F', '#4A5378', '#B9B7AC')
    for i in range(n):
        x, c = -l / 2 + l * (i + .5) / n, P[int(k.r.integers(5))]
        q = h * float(k.r.uniform(.86, .98))
        k.lathe([(.13, .08), (.14, .12), (.14, q * .80), (.06, q * .93), (.05, q)], c, (x, 0, 0), 14), k.lathe([(.145, q * .52), (.145, q * .60)], 'cream', (x, 0, 0), 14, cap=False)
        k.lathe([(.05, 0), (.03, .06)], BRASS, (x, 0, q), 8, kind='metal'), k.ring((x, 0, q + .05), .05, .011, REDS, n=10, m=4)
    for z in (h * .32, h * .66):
        k.cyl((-l / 2, -.17, z), (l / 2, -.17, z), .016, '#4B4644', n=5)
    for s in (-1, 1):
        k.box((s * l / 2, 0, h * .4), (.05, w * .8, h * .8), IRON, 'metal')


@thing('rope_coils')
def rope_coils(k, l, w, h):
    g, x = k.r, -l / 2 + .32
    while x < l / 2 - .2:
        r, m = float(g.uniform(.24, .34)), int(g.integers(3, 6))
        c = ('#C9B48C', '#A8926C', '#8E4E2C', '#4B4644')[int(g.integers(4))]
        for j in range(m):
            k.ring((x + float(g.uniform(-.02, .02)), float(g.uniform(-.02, .02)) - w * .12, .055 + j * .10), r, .052, c, n=20, m=6)
        x += r * 2 + .12
    k.box((0, w * .42, h + .28), (l, .05, .14), WOOD)
    for s in (-1, 1):                                                         # what the board with the pegs stands on
        k.box((s * (l / 2 - .08), w * .42 + .05, (h + .36) / 2), (.09, .07, h + .36), WOOD), k.box((s * (l / 2 - .08), w * .42 - .06, .04), (.09, .34, .08), WOOD)
    for i in range(int(l / .45)):
        x = -l / 2 + .22 + i * .45
        k.cyl((x, w * .42, h + .28), (x, w * .20, h + .34), .02, IRON, n=6)
        k.ring((x, w * .24, h + .08), .17, .03, ('#C9B48C', '#8E4E2C')[i % 2], (0, 1, .15), 18, 5)


@thing('switchboard')
def switchboard(k, l, w, h):
    """a wall of switches, dials and lamps; cables out of its top"""
    k.box((0, 0, h / 2), (l, w * .8, h), '#4F6B74', 'metal'), k.box((0, 0, .07), (l + .03, w * .86, .14), IRON)
    n, g = max(2, int(round(l / .75))), k.r
    y = -w * .4
    for i in range(n):
        x, b = -l / 2 + l * (i + .5) / n, l / n - .07
        k.box((x, y - .012, h * .56), (b, .025, h * .76), ('#6B8C8E', '#7F9A94', '#5F7F88')[int(g.integers(3))], 'metal')
        u = int(g.integers(4))
        if u == 0:
            R.gauge(k, (x, y - .03, h * .78), b * .34)
            for j in range(4):
                k.lathe([(.03, 0), (.03, .02), (.012, .035)], (WARM, '#D9573A', '#7FBF7A')[int(g.integers(3))], (x - b * .3 + b * .2 * j, y - .025, h * .60), 8, (0, -1, 0), 'lamp')
            for j in range(3):
                k.box((x - b * .26 + b * .26 * j, y - .04, h * .44), (.05, .05, .13), SOOT, 'dark'), k.cyl((x - b * .26 + b * .26 * j, y - .05, h * .44), (x - b * .26 + b * .26 * j, y - .15, h * (.47 if g.random() < .5 else .41)), .016, REDS, n=6)
        elif u == 1:
            for a in range(3):
                for c in range(3):
                    R.gauge(k, (x + (a - 1) * b * .31, y - .03, h * (.82 - .14 * c)), b * .13)
            k.box((x, y - .03, h * .38), (b * .8, .02, h * .1), SOOT, 'dark')
        elif u == 2:                                                          # sockets with cords
            for a in range(5):
                for c in range(6):
                    k.lathe([(.022, 0), (.022, .012)], BRASS, (x + (a - 2) * b * .18, y - .025, h * (.86 - .065 * c)), 7, (0, -1, 0), 'metal')
            for c in range(4):
                p, q = (x + (int(g.integers(5)) - 2) * b * .18, h * (.86 - .065 * int(g.integers(6)))), (x + (int(g.integers(5)) - 2) * b * .18, h * .40)
                sweep(k, [(p[0], y - .03, p[1]), ((p[0] + q[0]) / 2, y - .13, (p[1] + q[1]) / 2 - .12), (q[0], y - .05, q[1])], .013, (REDS, '#D9A93A', SOOT, '#3E5478')[c], n=5)
            k.box((x, y - .06, h * .37), (b, .12, .05), WOOD)
        else:                                                                 # great levers
            for a in (-1, 1):
                k.box((x + a * b * .24, y - .03, h * .62), (.09, .03, h * .34), '#D9D2BE'), k.box((x + a * b * .24, y - .05, h * .62), (.035, .03, h * .28), SOOT, 'dark')
                z = h * (.72 if g.random() < .6 else .52)
                k.cyl((x + a * b * .24, y - .03, h * .62), (x + a * b * .24, y - .20, z), .02, STEEL, n=6), k.ball((x + a * b * .24, y - .21, z), .045, REDS, 9, 7)
            R.gauge(k, (x, y - .03, h * .87), b * .16)
        k.box((x, y - .03, h * .955), (b * .6, .012, .06), 'cream')
    for i in range(int(l / .5)):
        x = -l / 2 + .25 + i * .5
        sweep(k, [(x, 0, h - .02), (x + .05, .06, h + .18), (x + .02, w * .42, h + .42)], .035, ('#4B4644', '#7E4634')[i % 2], n=6)


@thing('generator')
def generator(k, l, w, h):
    k.box((0, 0, .12), (l, w * .92, .24), IRON, 'metal')
    k.lathe([(.35, -l * .40), (h * .36, -l * .36), (h * .39, -l * .1), (h * .36, l * .12), (.3, l * .16)], '#5F7F88', (0, 0, h * .50), 22, (1, 0, 0))
    for i in range(6):
        k.ring((-l * .32 + i * l * .075, 0, h * .50), h * .385, .03, '#4F6B74', (1, 0, 0), 24, 5)
    k.lathe([(h * .24, l * .14), (h * .27, l * .18), (h * .27, l * .30), (h * .14, l * .34), (h * .14, l * .38)], '#8A6A4C', (0, 0, h * .50), 18, (1, 0, 0))
    k.ring((l * .41, 0, h * .50), h * .30, .07, '#7E4634', (1, 0, 0), 26, 7)
    for i in range(5):
        a = TAU * i / 5
        k.cyl((l * .41, 0, h * .5), (l * .41, math.cos(a) * h * .28, h * .5 + math.sin(a) * h * .28), .035, '#7E4634', n=6)
    k.lathe([(.10, 0), (.10, .5)], BRASS, (l * .41, 0, h * .5), 10, (1, 0, 0), 'metal') if False else k.lathe([(.10, -.06), (.10, .08), (.03, .1)], BRASS, (l * .41, 0, h * .5), 10, (1, 0, 0), 'metal')
    body(k, (-l * .1, 0), (l * .3, w * .4), .08, h * .84, h * .99, '#4F6B74', .04)
    for s in (-1, 1):
        k.box((-l * .1, s * w * .34, h * .22), (l * .5, .10, h * .24), '#55524F', 'metal')
        sweep(k, [(l * .18, s * w * .2, h * .74), (l * .05, s * w * .42, h * .80), (-l * .3, s * w * .44, h * .55), (-l * .42, s * w * .30, .2)], .05, BRASS, n=7, kind='metal')
        R.gauge(k, (-l * .1 + s * .3, -w * .20, h * .92), .10)
    k.lathe([(h * .20, 0), (h * .19, .02)], REDS, (-l * .37, 0, h * .5), 20, (-1, 0, 0))


@thing('drawers')
def drawers(k, l, w, h):
    k.box((0, 0, h / 2), (l, w, h), WOOD), k.rbox((0, 0), (l + .06, w + .04), .03, h - .02, h + .02, WOOD2, .01, solid=False), k.box((0, 0, .04), (l * .92, w * .9, .08), WOOD2)
    n, m = max(2, int(round(h / .27))), 2 if l > 1 else 1
    for j in range(n):
        for i in range(m):
            x, z = -l / 2 + l * (i + .5) / m, .1 + (h - .14) * (j + .5) / n
            k.box((x, -w / 2 - .008, z), (l / m - .06, .02, (h - .14) / n - .04), '#8C5A40'), k.lathe([(.022, 0), (.026, .02), (.01, .035)], BRASS, (x, -w / 2 - .015, z), 8, (0, -1, 0), 'metal')
    u = k.r.random()
    if u < .3:
        k.lathe([(.05, 0), (.09, .1), (.04, .26), (.06, .30)], '#3E5478', (l * .25, 0, h + .02), 12), k.ball((l * .25, 0, h + .40), .10, '#D9573A', 9, 7)
    elif u < .6:
        k.box((-l * .2, .05, h + .15), (.24, .03, .28), BRASS, 'metal', R=rot(0, 0, 12)), k.box((-l * .2, .035, h + .15), (.19, .03, .23), 'cream', R=rot(0, 0, 12)), k.box((-l * .2, .03, h + .14), (.08, .03, .12), '#4A5378', R=rot(0, 0, 12))
    else:
        books(k, -l * .3, l * .15, 0, h + .02, .2, .26)


@thing('piano')
def piano(k, l, w, h):
    k.box((0, w * .22, h / 2), (l, w * .5, h), WOOD2), k.rbox((0, w * .2), (l + .06, w * .58), .04, h - .03, h + .03, WOOD, .01, solid=False)
    k.box((0, -w * .18, h * .52), (l * .98, w * .44, .10), WOOD), k.box((0, -w * .20, h * .56), (l * .86, w * .30, .02), 'cream')
    n = int(l * .86 / .036)
    bricks(k, [(-l * .43 + .036 * (i + 1), -w * .14, h * .575) for i in range(n) if i % 7 not in (2, 6)], [(.018, w * .18, .022)] * sum(i % 7 not in (2, 6) for i in range(n)), [SOOT] * sum(i % 7 not in (2, 6) for i in range(n)), 'dark')
    for s in (-1, 1):
        sweep(k, [(s * l * .44, -w * .34, .03), (s * l * .44, -w * .28, h * .25), (s * l * .44, -w * .34, h * .48)], [.05, .035, .05], WOOD, n=8)
        k.lathe([(.03, 0), (.03, .12), (.05, .13)], BRASS, (s * l * .36, -w * .06, h * .84), 8, (0, -1, .4), 'metal'), k.lathe([(.02, 0), (.02, .1), (.002, .15)], 'cream', (s * l * .36, -w * .18, h * .90), 7)
    k.box((0, -w * .06, h * .80), (.5, .02, .30), 'paper', R=rot(0, 0, 10)), k.box((0, -w * .035, h * .30), (l * .8, .02, h * .32), '#7E2B27')
    k.lathe([(.05, .02), (.07, .10), (.06, .14)], GLASSY, (l * .3, .1, h + .03), 10)


@thing('helmets')
def helmets(k, l, w, h):
    """boards of pegs with helmets, caps and packs"""
    k.box((0, w * .40, h * .62), (l, .06, h * .74), OAK)
    for s in (-1, 1):
        k.box((s * (l / 2 - .04), w * .1, h / 2), (.08, w * .7, h), WOOD)
    k.box((0, 0, .30), (l, w * .9, .05), WOOD)
    n = int(l / .42)
    for j, z in enumerate((h * .52, h * .80)):
        k.box((0, w * .08, z - .02), (l, w * .5, .035), WOOD)
        for i in range(n):
            if k.r.random() < .85:
                R.helmet(k, (-l / 2 + l * (i + .5) / n, w * .02, z), .125, ('#6F7A55', '#5F6A48', '#7A855E')[int(k.r.integers(3))])
    for i in range(int(l / .55)):
        x = -l / 2 + .3 + i * .55
        body(k, (x, -.02), (.40, .28), .08, .33, .80, ('#8C7A58', '#6F7A55')[i % 2], .06), k.box((x, -.17, .52), (.26, .05, .20), '#7D6A4E'), k.lathe([(.07, -.2), (.09, -.15), (.09, .15), (.07, .2)], '#A8926C', (x, -.02, .86), 10, (1, 0, 0))


@thing('washtubs')
def washtubs(k, l, w, h):
    n = max(2, int(round(l / 1.0)))
    k.box((0, w * .44, h * 1.02), (l, .06, h * .8), '#C9D2CB')
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        a = l / n - .12
        k.rbox((x, 0), (a, w * .84), .10, h * .42, h * .92, '#D8D9CE', .04, solid=False), k.box((x, -.02, h * .925), (a - .16, w * .62, .02), '#6FA9AC')
        for s in (-1, 1):
            k.box((x + s * a * .34, 0, h * .21), (.08, w * .5, h * .42), IRON, 'metal')
        sweep(k, [(x, w * .42, h * 1.22), (x, w * .20, h * 1.30), (x, w * .10, h * 1.16)], .022, BRASS, n=7, kind='metal')
        for s in (-1, 1):
            k.cyl((x + s * .12, w * .42, h * 1.2), (x + s * .12, w * .36, h * 1.2), .03, REDS if s < 0 else '#3E5478', n=8)
        if k.r.random() < .5:
            k.box((x, -w * .36, h * .80), (a * .5, .03, h * .3), ('cream', '#C97A5A', '#7F98A4')[int(k.r.integers(3))], 'cloth')
    k.cyl((-l / 2, w * .40, h * 1.42), (l / 2, w * .40, h * 1.42), .03, BRASS, n=8)


@thing('stretcher')
def stretcher(k, l, w, h):
    for s in (-1, 1):
        k.cyl((-l / 2, s * w * .38, h - .08), (l / 2, s * w * .38, h - .08), .025, OAK, n=7)
        k.cyl((-l * .34, s * w * .36, .12), (l * .30, s * w * .36, h - .08), .018, TIN, n=6), k.cyl((l * .34, s * w * .36, .12), (-l * .30, s * w * .36, h - .08), .018, TIN, n=6)
        for x in (-1, 1):
            k.ring((x * l * .34, s * w * .36, .09), .07, .022, SOOT, (0, 1, 0), 14, 5)
    k.box((0, 0, h - .06), (l * .82, w * .72, .03), '#D8CDB8', 'cloth'), k.box((l * .02, 0, h - .02), (l * .5, w * .74, .06), '#7F98A4', 'cloth'), body(k, (-l * .33, 0), (.3, w * .5), .08, h - .05, h + .05, 'cream', .04)


@thing('trolley')
def trolley(k, l, w, h):
    for z in (.24, h - .06):
        k.box((0, 0, z), (l * .9, w * .94, .035), TIN, 'metal')
        for s in (-1, 1):
            k.box((0, s * w * .46, z + .04), (l * .9, .02, .08), TIN, 'metal')
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * l * .42, sy * w * .42, .10), (sx * l * .42, sy * w * .42, h), .018, STEEL, n=6), k.ring((sx * l * .42, sy * w * .42, .065), .05, .018, SOOT, (0, 1, 0), 12, 5)
    k.cyl((l * .49, -w * .4, h + .04), (l * .49, w * .4, h + .04), .02, REDS, n=6)
    for i in range(7):
        x, y, z = float(k.r.uniform(-.36, .36)) * l, float(k.r.uniform(-.3, .3)) * w, (.26, h - .04)[int(k.r.integers(2))]
        u = k.r.random()
        if u < .4:
            k.lathe([(.05, 0), (.05, .12), (.02, .17), (.025, .2)], ('#7FC3A8', '#C94F3F', '#D9C25A', '#6FA8C9')[int(k.r.integers(4))], (x, y, z), 9)
        elif u < .7:
            k.box((x, y, z + .06), (.22, .15, .12), ('#A33A2E', '#8C7A58', '#6F7A55')[int(k.r.integers(3))])
        else:
            k.lathe([(.03, 0), (.09, .06), (.10, .07)], 'cream', (x, y, z), 12)


# ---------------------------------------------------------------------------------------------- small things
@thing('stool', solid=False)
def stool(k, l, w, h):
    k.lathe([(l * .42, h - .06), (l * .46, h - .02), (l * .4, h + .02), (.01, h + .03)], REDS, n=14), k.cyl((0, 0, .04), (0, 0, h - .05), .03, STEEL, n=8), k.lathe([(l * .42, 0), (l * .40, .03), (.05, .07)], IRON, n=12), k.ring((0, 0, h * .35), l * .28, .014, BRASS, n=14, m=4)


@thing('low_table')
def low_table(k, l, w, h):
    k.rbox((0, 0), (l, w), .10, h - .06, h, WOOD, .02, solid=False), k.rbox((0, 0), (l * .86, w * .82), .08, h - .001, h + .006, '#8C5A40', 0, solid=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sweep(k, [(sx * l * .38, sy * w * .36, h - .05), (sx * l * .43, sy * w * .42, h * .45), (sx * l * .38, sy * w * .37, .02)], [.035, .025, .03], WOOD2, n=7)
    u = k.r.random()
    if u < .5:
        R.teapot(k, (-l * .15, 0, h), .09, 'teal'), k.lathe([(.025, 0), (.04, .05)], 'cream', (l * .12, .08, h), 9), k.lathe([(.025, 0), (.04, .05)], 'cream', (l * .18, -.10, h), 9)
    elif u < .8:
        k.lathe([(.06, 0), (.10, .02), (.105, .035)], BRASS, (0, 0, h), 12, kind='metal'), k.cyl((0, .02, h + .04), (.12, .05, h + .05), .012, '#6E4A30', n=5), k.box((-l * .25, 0, h + .015), (.2, .28, .03), '#4A5378', R=rot(20))
    else:
        k.box((0, 0, h + .02), (.36, .36, .03), OAK)
        bricks(k, [((i - 3.5) * .042, (j - 3.5) * .042, h + .037) for i in range(8) for j in range(8) if (i + j) % 2], [(.042, .042, .004)] * 32, [SOOT] * 32, faces=('+z',))
        for i in range(10):
            k.lathe([(.014, 0), (.008, .03), (.012, .045)], ('cream', '#7E2B27')[i % 2], ((int(k.r.integers(8)) - 3.5) * .042, (int(k.r.integers(8)) - 3.5) * .042, h + .038), 7)


@thing('lamp_stand')
def lamp_stand(k, l, w, h):
    k.lathe([(l * .42, 0), (l * .42, .03), (.05, .07)], BRASS, n=16, kind='metal'), k.cyl((0, 0, .05), (0, 0, h - .30), .02, BRASS, n=8)
    k.lathe([(l * .46, h - .42), (l * .30, h - .10), (l * .16, h)], '#C9573A', n=18, cap=False), k.lathe([(l * .15, h - .005), (l * .29, h - .11), (l * .44, h - .41)], WARM, n=18, kind='lamp', cap=False)
    k.ball((0, 0, h - .26), .07, WARM, 10, 7, 'lamp'), k.cyl((0, 0, h - .32), (0, 0, h - .06), .012, BRASS, n=6)
    for a in (0, 60, 120):                                                    # the wires that carry the shade
        c, s = math.cos(math.radians(a)) * l * .235, math.sin(math.radians(a)) * l * .235
        k.cyl((-c, -s, h - .06), (c, s, h - .06), .006, BRASS, n=4)


@thing('dummy')
def dummy(k, l, w, h):
    """a man of sacking to fight with"""
    k.cyl((0, 0, 0), (0, 0, h * .55), .06, WOOD, n=8), k.lathe([(.32, 0), (.32, .05), (.08, .10)], IRON, n=14)
    k.lathe([(.14, h * .42), (.21, h * .52), (.19, h * .62), (.25, h * .74), (.20, h * .82), (.08, h * .85)], '#C9B48C', n=16, squash=.8), k.ball((0, 0, h * .92), .13, '#C9B48C', 14, 9, sz=1.15)
    k.cyl((0, -.42, h * .76), (0, .42, h * .76), .055, '#B8A078', n=8)
    for z in (h * .50, h * .66):
        k.ring((0, 0, z), .20, .02, '#8E4E2C', n=16, m=4)
    k.lathe([(.11, 0), (.11, .01)], REDS, (.20, 0, h * .70), 14, (1, 0, 0)), k.lathe([(.05, 0), (.05, .02)], 'cream', (.20, 0, h * .70), 12, (1, 0, 0))
    for i in range(5):
        k.box((.19, float(k.r.uniform(-.14, .14)), h * float(k.r.uniform(.48, .78))), (.03, .12, .012), SOOT, R=rot(0, 0, 0) @ rot(0, 0, float(k.r.uniform(-50, 50))))


@thing('bust')
def bust(k, l, w, h):
    """one of the great men of the Empire on his column, along +x"""
    r, zc = min(l, w) * .42, h - .62
    M = ('#D9D0BC', '#8A6A4C', '#6E7F78')[int(k.r.integers(3))]
    k.rbox((0, 0), (l * .92, w * .92), .04, 0, .14, '#C9BFA8', .02, solid=False), k.lathe([(r * .8, .14), (r * .62, .24), (r * .56, zc * .5), (r * .62, zc - .12), (r * .86, zc)], '#B9AE96', n=16), k.box((r * .60, 0, zc * .62), (.02, .20, .12), BRASS, 'metal')
    k.lathe([(.12, 0), (.10, .05), (.13, .08)], M, (0, 0, zc), 14)
    k.lathe([(.12, .06), (.24, .14), (.25, .24), (.12, .33), (.07, .37)], M, (0, 0, zc), 18, squash=1.25)
    k.lathe([(.07, .32), (.065, .42)], M, (.01, 0, zc), 10), k.ball((.02, 0, zc + .50), .10, M, 16, 10, sz=1.25)
    k.lathe([(.02, 0), (.028, .04), (.01, .07)], M, (.10, 0, zc + .485), 7, (1, 0, -.6))
    if k.r.random() < .6:
        sweep(k, [(.10, -.06, zc + .44), (.13, 0, zc + .41), (.10, .06, zc + .44)], .025, M, n=6)
    if k.r.random() < .5:
        k.lathe([(.115, 0), (.12, .05), (.08, .12), (.01, .13)], M, (0, 0, zc + .54), 14), k.box((.11, 0, zc + .555), (.10, .16, .015), M)
    else:
        sweep(k, [(-.02, -.09, zc + .52), (-.05, 0, zc + .60), (-.02, .09, zc + .52)], .05, M, n=7)
    for i in range(3):
        k.lathe([(.022, 0), (.022, .012)], BRASS, (.19, -.08 + .05 * i, zc + .20), 7, (1, 0, .2), 'metal')


@thing('armour')
def armour(k, l, w, h):
    """a flyer's pressure suit of the old wars, empty, on a stand; it looks along +x"""
    T = (('#7F8E92', '#5F7F88'), ('#8A6A4C', '#6B4F3E'), ('#6F8A7E', '#4F6B62'))[int(k.r.integers(3))]
    f = (h - .12) / 2.2
    k.rbox((0, 0), (l * .9, w * .9), .1, 0, .12, WOOD2, .02, solid=False)
    z = .12
    for s in (-1, 1):
        body(k, (.05 * f, s * .16 * f), (.34 * f, .19 * f), .06, z, z + .13 * f, T[1], .04)
        k.lathe([(.10 * f, .08 * f), (.115 * f, .35 * f), (.09 * f, .52 * f), (.13 * f, .60 * f), (.14 * f, .85 * f), (.12 * f, 1.0 * f)], T[0], (0, s * .15 * f, z), 14)
        k.ring((0, s * .15 * f, z + .54 * f), .105 * f, .025 * f, T[1], n=14, m=5)
        k.lathe([(.15 * f, 0), (.19 * f, .07 * f), (.12 * f, .17 * f), (.01, .19 * f)], T[1], (0, s * .33 * f, z + 1.50 * f), 14, (0, s, .5))
        sweep(k, [(0, s * .36 * f, z + 1.52 * f), (.03, s * .42 * f, z + 1.22 * f), (.14 * f, s * .36 * f, z + .98 * f)], [.085 * f, .08 * f, .07 * f], T[0], n=11), k.ball((.17 * f, s * .35 * f, z + .93 * f), .075 * f, SOOT, 11, 8, 'dark')
        sweep(k, [(-.14 * f, s * .12 * f, z + 1.35 * f), (-.24 * f, s * .20 * f, z + 1.62 * f), (-.05 * f, s * .19 * f, z + 1.76 * f)], .028 * f, '#7E4634', n=7)
    k.lathe([(.19 * f, .95 * f), (.21 * f, 1.08 * f), (.18 * f, 1.18 * f), (.27 * f, 1.42 * f), (.25 * f, 1.58 * f), (.14 * f, 1.66 * f)], T[0], (0, 0, z), 20, squash=1.25)
    k.lathe([(.17 * f, 1.62 * f), (.19 * f, 1.68 * f), (.16 * f, 1.72 * f)], BRASS, (0, 0, z), 18, kind='metal'), k.ball((0, 0, z + 1.88 * f), .20 * f, T[0], 20, 13, sz=1.05)
    k.lathe([(.125 * f, 0), (.14 * f, .03 * f), (.11 * f, .055 * f)], BRASS, (.15 * f, 0, z + 1.88 * f), 18, (1, 0, 0), 'metal'), k.lathe([(.108 * f, .05 * f), (.01, .07 * f)], '#2F4E58', (.15 * f, 0, z + 1.88 * f), 18, (1, 0, 0), 'dark', cap=False)
    k.box((.22 * f, 0, z + 1.36 * f), (.08 * f, .24 * f, .17 * f), T[1]), R.gauge(k, (.27 * f, 0, z + 1.37 * f), .055 * f, (1, 0, 0)), k.lathe([(.05 * f, 0), (.05 * f, .012)], REDS, (.25 * f, .15 * f, z + 1.52 * f), 12, (1, .3, .2))


# ---------------------------------------------------------------------------------------------- the station
@thing('container')
def container(k, l, w, h):
    n = max(1, int(round(h / 2.6)))
    for j in range(n):
        c, d = (('#7E4634', '#6E3A2C'), ('#5F7F88', '#4F6B74'), ('#6F7A55', '#5F6A48'), ('#B98A3C', '#9C7230'))[int(k.r.integers(4))]
        z, q = h * j / n, h / n
        k.box((0, 0, z + q / 2), (l - .10, w - .10, q - .08), c)
        for x in np.arange(-l / 2 + .35, l / 2 - .2, .36):
            for s in (-1, 1):
                k.box((x, s * (w / 2 - .05), z + q / 2), (.17, .09, q - .36), d)
        for y in np.arange(-w / 2 + .35, w / 2 - .2, .36):
            k.box((-l / 2 + .05, y, z + q / 2), (.09, .17, q - .36), d)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box((sx * (l / 2 - .07), sy * (w / 2 - .07), z + q / 2), (.15, .15, q), IRON, 'metal')
            for zz in (z + .08, z + q - .08):
                k.box((sx * (l / 2 - .07), 0, zz), (.15, w, .16), IRON, 'metal'), k.box((0, sx * (w / 2 - .07), zz), (l, .15, .16), IRON, 'metal')
        for y in (-w * .30, -w * .14, w * .14, w * .30):
            k.cyl((l / 2 + .02, y, z + .2), (l / 2 + .02, y, z + q - .2), .028, STEEL, n=6), k.box((l / 2 + .05, y, z + q * .42), (.05, .16, .05), BRASS, 'metal')
        k.box((l / 2 - .02, 0, z + q / 2), (.03, .03, q - .3), SOOT, 'dark')
        k.lathe([(q * .20, 0), (q * .20, .02)], REDS, (l * .18, -w / 2 - .005, z + q * .56), 22, (0, -1, 0)), k.lathe([(q * .10, 0), (q * .10, .03)], 'cream', (l * .18, -w / 2 - .005, z + q * .56), 16, (0, -1, 0))


@thing('crates')
def crates(k, l, w, h):
    from inside_things import THINGS
    n = max(1, int(round(l / 1.6)))
    for i in range(n):
        a = l / n - .08
        k.push((-l / 2 + l * (i + .5) / n, 0, 0), float(k.r.uniform(-4, 4)))
        THINGS['crate'][0](k, a, w * .92, h * float(k.r.uniform(.72, 1.0)) if i else h)
        k.pop()


@thing('barrier_block')
def barrier_block(k, l, w, h):
    k.add([(x * l / 2, y * w / 2 * q, z) for x in (-1, 1) for y, q, z in ((-1, 1, 0), (-1, .95, h * .22), (-1, .42, h * .55), (-1, .32, h), (1, .32, h), (1, .42, h * .55), (1, .95, h * .22), (1, 1, 0))],
          [tuple(range(8)), tuple(range(15, 7, -1))] + [(i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8) for i in range(8)], '#C9BFA8', 'wall')
    for i in range(int(l / .9)):
        x = -l / 2 + .5 + i * .9
        for s in (-1, 1):
            k.box((x, s * w * .175, h * .80), (.42, .02, h * .22), (REDS, '#D9A93A')[i % 2], R=rot(0, 0, 0))


@thing('fuel_tank')
def fuel_tank(k, l, w, h):
    r = min(l, w) / 2
    k.lathe([(r * .97, 0), (r, .3), (r, h * .82), (r * .8, h * .93), (r * .3, h), (.01, h)], '#C9BFA8', n=36)
    for z in np.linspace(.3, h * .82, 5):
        k.ring((0, 0, float(z)), r, .07, '#8E9B94', n=36, m=5)
    k.lathe([(r + .01, h * .50), (r + .01, h * .62)], REDS, n=36, cap=False)
    for i in range(12):
        a = TAU * i / 12
        k.box((math.cos(a) * r, math.sin(a) * r, h * .41), (.12, .12, h * .82), '#B3A98F', R=rot(math.degrees(a)))
    R.ladder(k, (0, -r - .2, 0), h * .86, 0, 0)
    k.lathe([(.4, 0), (.4, .3), (.45, .34), (.02, .4)], '#7E4634', (0, r * .3, h * .95), 16)
    sweep(k, [(r * .7, -r * .75, h * .7), (r * .95, -r * 1.0, h * .4), (r * .95, -r * 1.02, .3)], .14, '#8E4E2C', n=9), R.gauge(k, (r * .35, -r * .97, 1.6), .18)


@thing('fuel_wall')
def fuel_wall(k, l, w, h):
    k.box((0, 0, h / 2), (l, w, h), '#C9BFA8', 'wall'), k.box((0, 0, h + .05), (l + .1, w + .12, .1), '#B3A98F', 'wall')


@thing('flag')
def flagpole(k, l, w, h):
    k.lathe([(.5, 0), (.5, .2), (.2, .35)], '#C9BFA8', n=18), k.cyl((0, 0, .2), (0, 0, h), .10, STEEL, .05, 10), k.ball((0, 0, h + .1), .16, BRASS, 12, 8, 'metal')
    W_, H_ = min(5.4, h * .45), min(3.6, h * .30)
    z0 = h - .3 - H_ / 2
    for s in (-1, 1):                                                         # the same flag from both sides
        def f(u, v, e, s=s):
            q = u / W_ + .5
            return (.06 + q * W_, math.sin(q * 7) * .22 * q + s * (.012 + e), z0 + v - .25 * q * q)
        flag_on(k, f, W_, H_, back=s > 0, e=.008)
    for z in (z0 - H_ * .47, z0 + H_ * .47):
        k.ring((0, 0, z), .13, .02, BRASS, n=12, m=5)


@thing('watch_tower')
def watch_tower(k, l, w, h):
    """a shaft like a stalk, a shell on top one stands in: the floor of the shell is at h, its rim a metre higher, the hat 2.7 m above the floor"""
    C, n = 1.60, 7                                                            # half the thickness of the shaft, rows of plates
    g = np.random.default_rng(int(h * 10))
    for i in range(4):
        with k.push((0, 0, 0), 90 * i):
            quads(k, [[(-C, -C + .03, 0), (C, -C + .03, 0), (C, -C + .03, h - .3), (-C, -C + .03, h - .3)]], '#4A4540', 'wall')
            for j in range(n):
                z0, z1 = (h - .3) * j / n + .03, (h - .3) * (j + 1) / n
                q = -C + 2 * C * (.35 + .3 * g.random())
                for x0, x1 in ((-C + .02, q - .02), (q + .02, C - .02)):
                    c = '#6E9488' if j == 0 else ['#E9DFC8', '#E2D7BE', '#EFE6D1', '#DDD1B6'][g.integers(4)] if j != 3 else '#B4472E'
                    k.box(((x0 + x1) / 2, -C, (z0 + z1) / 2), (x1 - x0, .06, z1 - z0 - .03), c, 'wall')
            sweep(k, [(-C - .5, -C - .5, 0), (-C - .06, -C - .06, h * .22), (-C, -C, h * .7), (-C - .55, -C - .55, h - .25)], [.24, .17, .14, .20], BONE, n=9)
    k.box((0, -C - .05, 1.05), (.95, .06, 2.1), '#7E4634'), k.box((.30, -C - .10, 1.0), (.06, .06, .18), BRASS, 'metal'), k.lathe([(.16, 0), (.16, .08), (.06, .12)], WARM, (0, -C - .06, 2.45), 12, (0, -1, 0), 'lamp')
    for z in (h * .45, h * .66):
        k.lathe([(.34, 0), (.36, .07), (.27, .12)], BRASS, (0, -C - .03, z), 18, (0, -1, 0), 'metal'), k.lathe([(.27, .08), (.01, .10)], 'glass', (0, -C - .03, z), 18, (0, -1, 0), 'glass', cap=False)
    k.lathe([(1.7, -.95), (2.45, -.35), (2.62, -.12), (2.62, .02), (.02, .02)], '#7E4634', (0, 0, h), 28), k.rbox((0, 0), (5, 5), .9, h - .12, h + .02, '#6B6660', .04, solid=False)
    # the rim: a shell with four openings one can look out of
    t = np.radians(np.linspace(0, 360, 41))
    R_ = lambda a: 2.44 * (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5)
    for r, s_ in ((0, 1), (-.16, -1)):
        q = np.array([[(math.cos(u) * (R_(u) + r) * f0, math.sin(u) * (R_(u) + r) * f0, h + z0), (math.cos(v) * (R_(v) + r) * f0, math.sin(v) * (R_(v) + r) * f0, h + z0), (math.cos(v) * (R_(v) + r) * f1, math.sin(v) * (R_(v) + r) * f1, h + z1), (math.cos(u) * (R_(u) + r) * f1, math.sin(u) * (R_(u) + r) * f1, h + z1)]
                       for f0, f1, z0, z1 in ((.97, 1.01, -.05, .45), (1.01, .99, .45, 1.0)) for u, v in zip(t[:-1], t[1:])])
        quads(k, q if s_ > 0 else q[:, ::-1], '#5F8A78' if s_ > 0 else '#8E6A4A', 'wall')
    tube_ = [(math.cos(u) * (R_(u) - .08), math.sin(u) * (R_(u) - .08), h + 1.0) for u in t]
    for a_, b_ in zip(tube_[:-1], tube_[1:]):
        k.cyl(a_, b_, .07, BRASS, n=6)
    for i in range(4):
        c, s_ = math.cos(PI / 4 + i * PI / 2), math.sin(PI / 4 + i * PI / 2)
        sweep(k, [(c * 2.72, s_ * 2.72, h + .9), (c * 2.60, s_ * 2.60, h + 1.9), (c * 2.2, s_ * 2.2, h + 2.75)], [.10, .07, .09], BONE, n=7)
    k.lathe([(2.95, -.04), (3.0, .05), (2.1, .50), (.8, .84), (.02, .92)], '#7E4634', (0, 0, h + 2.7), 26), k.lathe([(2.93, -.02), (.02, .10)], '#6B8C8E', (0, 0, h + 2.7), 26, cap=False)
    k.ball((0, 0, h + 2.62), .16, WARM, 11, 8, 'lamp'), k.lathe([(.06, 0), (.03, 1.2)], STEEL, (0, 0, h + 3.5), 7), k.ball((0, 0, h + 4.75), .11, '#D9573A', 10, 7, 'lamp')
    k.box((-1.6, 0, h + .40), (.9, .5, .05), WOOD), k.box((-1.6, 0, h + .2), (.5, .3, .4), '#5F7F88')


@thing('gantry')
def gantry(k, l, w, h):
    """a bridge of iron for cranes, over the road of the ship"""
    n = max(2, int(l / 9))
    for i in range(n + 1):
        x = -l / 2 + l * i / n
        for s in (-1, 1):
            sweep(k, [(x, s * w * .48, 0), (x, s * w * .38, h * .5), (x, s * w * .30, h - .6)], [.34, .22, .26], BONE, up=(1, 0, 0), n=9)
        k.cyl((x, -w * .32, h - .5), (x, w * .32, h - .5), .16, '#7E8C80', n=8)
    for s in (-1, 1):
        k.box((0, s * w * .30, h - .3), (l, .3, .5), '#5F7F88', 'metal'), k.cyl((-l / 2, s * w * .30, h + .75), (l / 2, s * w * .30, h + .75), .03, BRASS, n=6)
        for x in np.arange(-l / 2, l / 2 + .1, 2.2):
            k.cyl((float(x), s * w * .30, h - .1), (float(x), s * w * .30, h + .75), .03, BRASS, n=5)
    k.box((0, 0, h - .06), (l, w * .56, .08), '#55524F', 'metal')


@thing('mooring_mast')
def mooring_mast(k, l, w, h):
    """a tower like the leg of a crab that holds the ship by hoses and ropes; its arm reaches along +x"""
    k.rbox((0, 0), (l, w), .6, 0, .7, '#C9BFA8', .12, solid=False)
    zt = h * .86
    for sx in (-1, 1):
        for sy in (-1, 1):
            sweep(k, [(sx * l * .40, sy * w * .40, .4), (sx * l * .30, sy * w * .28, h * .30), (sx * l * .16, sy * w * .14, h * .62), (sx * l * .20, sy * w * .18, zt)], [.42, .26, .20, .26], BONE, n=10)
    for j in range(9):
        z = .7 + (zt - 1) * (j + .5) / 9
        q = np.interp(z / h, [0, .30, .62, .86], [.40, .30, .16, .20])
        for s in (-1, 1):
            k.cyl((-l * q, s * w * q * .95, z), (l * q, s * w * q * .95, z + h * .05), .07, '#8E4E2C', n=6), k.cyl((s * l * q, -w * q * .95, z), (s * l * q, w * q * .95, z + h * .05), .07, '#8E4E2C', n=6)
    k.lathe([(l * .20, 0), (l * .36, .5), (l * .40, 1.2), (l * .34, 1.9), (l * .15, 2.5), (.05, 2.7)], '#5F8A78', (0, 0, zt), 22)
    for i in range(7):
        a = TAU * i / 7
        k.lathe([(.26, 0), (.26, .06), (.1, .1)], WARM, (math.cos(a) * l * .39, math.sin(a) * l * .39, zt + 1.1), 12, (math.cos(a), math.sin(a), 0), 'lamp')
    k.cyl((0, 0, zt + 2.6), (0, 0, h + 1.6), .06, IRON, n=6), k.ball((0, 0, h + 1.6), .16, '#D9573A', 10, 7, 'lamp')
    A = l * 1.6                                                               # the arm: three joints, a claw at its end
    sweep(k, [(l * .2, 0, zt + .3), (A * .45, 0, zt + 1.5), (A * .85, 0, zt - .2), (A, 0, zt - 1.6)], [.55, .40, .34, .24], '#7E4634', up=(0, 1, 0), n=11)
    for q, z in ((A * .45, zt + 1.5), (A * .85, zt - .2)):
        k.lathe([(.56, -.5), (.62, -.3), (.62, .3), (.56, .5)], BRASS, (q, 0, z), 18, (0, 1, 0), 'metal')
    for a in range(3):
        c, s = math.cos(TAU * a / 3), math.sin(TAU * a / 3)
        sweep(k, [(A, 0, zt - 1.6), (A + .5 * c, .6 * s, zt - 2.2), (A + .25 * c, .3 * s, zt - 3.0)], [.18, .14, .05], BONE, n=7)
    for s, c in ((-.5, '#8E4E2C'), (0, SOOT), (.5, '#5F7F88')):                # hoses from the arm to the ground
        sweep(k, [(A * .8, s * .5, zt - .4), (A * .72, s, zt - 6), (l * .62, s * 1.6, 3), (l * .55, s * 2.2, .7)], .13, c, n=8)
    R.ladder(k, (0, -w * .5 - .1, .6), h * .30, 0, 10)
    k.lathe([(.9, 0), (1.0, .12), (.7, .2)], REDS, (0, -w * .40, h * .16), 24, (0, -1, .1)), k.lathe([(.4, .1), (.4, .26), (.1, .3)], 'cream', (0, -w * .40, h * .16), 18, (0, -1, .1))


@thing('mech_bay', solid=False)
def mech_bay(k, l, w, h):
    """a stand for a machine as tall as a house: two claws, bridges at the height of its knees and shoulders. Open towards +x"""
    k.rbox((0, 0), (l, w), 1.2, 0, .05, '#8B7F6C', .02, solid=False, kind='wall')
    for s in (-1, 1):
        for x in (-l * .40, -l * .02):
            sweep(k, [(x, s * w * .46, 0), (x + .1, s * w * .47, h * .4), (x, s * w * .42, h * .78), (x + (.5 if x > -1 else 0), s * w * .22, h * .99)], [.42, .28, .26, .16], BONE, n=10)
        for z in (h * .30, h * .66):
            k.box((-l * .20, s * w * .40, z), (l * .52, 1.3, .14), '#55524F', 'metal')
            for x in np.linspace(-l * .44, l * .04, 6):
                k.cyl((float(x), s * w * .34, z), (float(x), s * w * .34, z + 1.0), .03, BRASS, n=5)
            k.cyl((-l * .45, s * w * .34, z + 1.0), (l * .05, s * w * .34, z + 1.0), .04, BRASS, n=6)
        sweep(k, [(-l * .30, s * w * .42, h * .62), (-l * .12, s * w * .28, h * .60), (0, s * w * .20, h * .56)], [.2, .16, .22], '#7E4634', n=9), k.lathe([(.42, -.2), (.46, 0), (.42, .2)], IRON, (0, s * w * .19, h * .56), 16, (0, 1, 0), 'metal')
        for z in (h * .25, h * .5):
            lamps_ = (-l * .02 + .3, s * w * .45, z)
            k.lathe([(.22, 0), (.22, .1), (.08, .16)], WARM, lamps_, 12, (1, 0, 0), 'lamp')
    k.box((-l * .42, 0, h * .30), (1.4, w * .82, .14), '#55524F', 'metal'), k.box((-l * .42, 0, h * .66), (1.4, w * .82, .14), '#55524F', 'metal')
    for z in (h * .30, h * .66):
        k.cyl((-l * .36, -w * .34, z + 1), (-l * .36, w * .34, z + 1), .04, BRASS, n=6)
    k.lathe([(1.1, 0), (1.2, .15), (.8, .22)], REDS, (-l * .40, 0, h * .84), 26, (1, 0, 0)), k.lathe([(.45, .1), (.45, .3), (.1, .34)], 'cream', (-l * .40, 0, h * .84), 20, (1, 0, 0))
    sweep(k, [(-l * .40, -w * .42, h * .80), (-l * .42, 0, h * .97), (-l * .40, w * .42, h * .80)], [.24, .32, .24], BONE, up=(1, 0, 0), n=9)
    R.ladder(k, (-l * .47, w * .36, 0), h * .66, 90, 0)
    # tools and a rack of shells at the back
    for i in range(5):
        k.cyl((-l * .40, -w * .24 + i * .5, .05), (-l * .40, -w * .24 + i * .5, 1.9), .16, ('#C9963F', '#B08A4A')[i % 2], .10, 10, 'metal')


@thing('lamp_post')
def lamp_post(k, l, w, h):
    k.lathe([(.26, 0), (.24, .4), (.12, .6)], '#C9BFA8', n=14, kind='wall'), sweep(k, [(0, 0, .4), (0, 0, h * .8), (.25, 0, h * .96), (.9, 0, h)], [.09, .07, .06, .05], '#5F7F88', n=8)
    k.lathe([(.1, .1), (.42, -.07), (.44, -.04), (.08, .18)], '#7E4634', (1.0, 0, h - .06), 18, cap=False), k.ball((1.0, 0, h - .08), .15, WARM, 11, 8, 'lamp'), k.lathe([(.075, 0), (.075, .25)], REDS, (0, 0, h * .35), 10)


@thing('guard_hut')
def guard_hut(k, l, w, h):
    """a round box for one guard, open towards +x"""
    a0, a1 = 48, 312
    for r, s in ((l * .50, 1), (l * .44, -1)):
        t = np.radians(np.linspace(a0, a1, 23))
        for z0, z1, c in ((0, h * .30, '#6E9488' if s > 0 else '#7E4634'), (h * .30, h * .34, REDS), (h * .34, h * .86, '#E9DFC8')):
            q = np.array([[(math.cos(a) * r, math.sin(a) * r, z0), (math.cos(b) * r, math.sin(b) * r, z0), (math.cos(b) * r, math.sin(b) * r, z1), (math.cos(a) * r, math.sin(a) * r, z1)] for a, b in zip(t[:-1], t[1:])])
            quads(k, q if s > 0 else q[:, ::-1], c, 'wall')
    for a in (a0, a1):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        sweep(k, [(c * l * .47, s * l * .47, 0), (c * l * .50, s * l * .50, h * .4), (c * l * .46, s * l * .46, h * .88)], [.12, .08, .11], BONE, n=8)
    k.lathe([(l * .60, 0), (l * .62, .08), (l * .42, .42), (l * .14, .62), (.02, .7)], '#7E4634', (0, 0, h * .85), 24), k.lathe([(l * .60, .01), (.01, .05)], '#6B8C8E', (0, 0, h * .85), 24, cap=False)
    k.ball((0, 0, h * .85 - .1), .13, WARM, 10, 7, 'lamp'), k.box((-l * .30, 0, h * .36), (.3, l * .5, .05), WOOD)
    for s in (-1, 1):
        k.lathe([(.26, 0), (.28, .05), (.20, .08)], BRASS, (0, s * l * .5, h * .60), 16, (0, s, 0), 'metal'), k.lathe([(.2, .03), (.01, .05)], 'glass', (0, s * l * .5, h * .60), 16, (0, s, 0), 'glass', cap=False)


@thing('pipe_run')
def pipe_run(k, l, w, h):
    """three thick pipes on saddles, a wheel to shut them: something to crouch behind"""
    for x in np.linspace(-l * .42, l * .42, max(2, int(l / 3.4))):
        k.box((float(x), 0, h * .16), (.5, w * .9, h * .32), '#C9BFA8', 'wall')
    for y, z, r, c in ((-w * .24, h * .48, h * .22, '#8E4E2C'), (w * .24, h * .48, h * .22, '#5F7F88'), (0, h * .80, h * .17, '#6E7F78')):
        k.cyl((-l / 2, y, z), (l / 2, y, z), r, c, n=14)
        for x in np.arange(-l / 2 + .2, l / 2, 2.1):
            k.flange((float(x), y, z), (1, 0, 0), r * 1.22, 'bronze', 14)
    x = l * .2
    k.cyl((x, 0, h * .9), (x, 0, h * 1.12), .05, BRASS, n=8), k.ring((x, 0, h * 1.12), .3, .035, REDS, n=18, m=6), R.gauge(k, (-l * .2, -w * .30, h * .85), .13)


@thing('platform')
def platform(k, l, w, h):
    """a low step of planks and iron on which goods are set down"""
    k.box((0, 0, h * .4), (l, w, h * .8), '#5F7F88', 'metal')
    n = int(w / .42)
    bricks(k, [(0, -w / 2 + w * (i + .5) / n, h * .9) for i in range(n)], [(l, w / n - .03, h * .2)] * n, [('#A97C4E', '#9C7146', '#B58856')[i % 3] for i in range(n)])
    for s in (-1, 1):
        for i in range(int(l / 1.1)):
            k.box((-l / 2 + .55 + i * 1.1, s * (w / 2 + .01), h * .42), (.5, .03, h * .5), ('#D9A93A', SOOT)[i % 2])
        for x in (-1, 1):
            k.box((x * (l / 2 - .1), s * (w / 2 - .1), h * .5), (.24, .24, h * 1.02), IRON, 'metal')


@thing('radar')
def radar(k, l, w, h):
    """a great ear turned to the sky"""
    k.lathe([(l * .30, 0), (l * .30, .5), (l * .18, .9), (l * .12, h * .45), (l * .16, h * .5)], '#C9BFA8', n=20, kind='wall'), k.lathe([(l * .20, 0), (l * .24, .2), (l * .1, .7)], '#7E4634', (0, 0, h * .5), 18)
    d, c = (.72, 0, .69), (.2, 0, h * .66)
    k.lathe([(.2, -.5), (l * .30, -.15), (l * .46, .5), (l * .52, .95)], '#E2D7BE', c, 30, d, cap=False), k.lathe([(l * .52, .95), (l * .44, .55), (l * .28, -.05), (.05, -.3)], '#6E9488', c, 30, d, cap=False)
    q = V(*c) + V(*d) * .95
    k.ring(tuple(q), l * .52, .07, BRASS, d, 36, 6, 'metal')
    for i in range(3):
        a = TAU * i / 3
        u, v = V(-.69, 0, .72), V(0, 1, 0)
        p = q + (u * math.cos(a) + v * math.sin(a)) * l * .5
        k.cyl(tuple(p), tuple(V(*c) + V(*d) * 2.6), .05, IRON, n=6)
    k.ball(tuple(V(*c) + V(*d) * 2.6), .24, REDS, 14, 9)


@thing('helm')
def helm(k, l, w, h):
    """one of the two wheels of the ship: whoever steers stands behind it (-x) and looks ahead (+x)"""
    k.rbox((0, 0), (l, w * .8), .2, 0, .12, '#6E4630', .03, solid=False)
    sweep(k, [(.12, 0, .1), (.20, 0, h * .30), (.10, 0, h * .62)], [.30, .17, .20], '#8A5A38', up=(0, 1, 0), n=12), k.lathe([(.20, 0), (.20, .5), (.13, .56)], BRASS, (-.16, 0, h * .58), 16, (1, 0, 0), 'metal')
    r = h * .40
    c = (-.14, 0, h * .58)
    k.ring(c, r * .74, .055, '#8A5A38', (1, 0, 0), 30, 8), k.ring((c[0] - .05, 0, c[2]), r * .74, .02, BRASS, (1, 0, 0), 30, 5)
    for i in range(8):
        a = TAU * i / 8 + .2
        q = [(c[0], math.cos(a) * r * t, c[2] + math.sin(a) * r * t) for t in (.12, .60, .76, .84, 1.0)]
        for (p0, p1, r0, r1) in ((q[0], q[1], .035, .045), (q[2], q[3], .02, .045), (q[3], q[4], .045, .028)):
            k.cyl(p0, p1, r0, '#A06A42', r1, 8)
    k.lathe([(.16, 0), (.12, .07), (.02, .09)], BRASS, (c[0] - .02, 0, c[2]), 18, (-1, 0, 0), 'metal')
    for s in (-1, 1):                                                         # the telegraph to the engines, the compass
        k.lathe([(.14, 0), (.10, .1), (.07, .5), (.07, 1.0), (.10, 1.08)], BRASS, (.10, s * w * .42, .0), 14, kind='metal')
        if s < 0:
            k.lathe([(.24, -.09), (.26, -.05), (.26, .05), (.24, .09)], BRASS, (.10, s * w * .42, 1.28), 22, (0, 1, 0), 'metal'), k.lathe([(.22, .095), (.02, .096)], 'cream', (.10, s * w * .42, 1.28), 22, (0, 1, 0), cap=False), k.box((-.02, s * w * .42 + .11, 1.40), (.05, .03, .30), REDS, R=rot(0, 30))
        else:
            k.lathe([(.18, 0), (.24, .10), (.24, .16), (.17, .30), (.02, .34)], BRASS, (.10, s * w * .42, 1.08), 20, kind='metal'), k.lathe([(.10, 0), (.10, .05), (.02, .06)], WARM, (-.12, s * w * .42, 1.24), 12, (-1, 0, .3), 'lamp')


@thing('prep_table')
def prep_table(k, l, w, h):
    """the cooks' table: thick boards, a dinner for four hundred half cut up, pans below"""
    r = k.r
    k.rbox((0, 0), (l, w), .05, h - .10, h, '#B98A58', .015, solid=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * (l / 2 - .12), sy * (w / 2 - .12), (h - .1) / 2), (.11, .11, h - .1), '#8C5A40')
    k.box((0, 0, .26), (l - .16, w - .16, .05), '#8C5A40')
    for x in np.arange(-l / 2 + .45, l / 2 - .3, .62):                         # pans and pots on the shelf below
        q = float(r.uniform(.15, .22))
        c = ('#B9693C', STEEL, '#3E4A50')[int(r.integers(3))]
        k.lathe([(q * .9, 0), (q, .03), (q, q * 1.1), (q * .92, q * 1.1), (q * .9, .05)], c, (x, 0, .285), 14, kind='metal')
    x = -l / 2 + .42
    while x < l / 2 - .3:
        u, y = r.random(), float(r.uniform(-.12, .12))
        if u < .30:                                                           # a board, a knife, what is being cut
            k.rbox((x, y), (.52, .34), .03, h, h + .03, '#D8B27A', .008, solid=False)
            c = ('#C9552E', '#5E8A46', '#D9A93A')[int(r.integers(3))]
            for j in range(5):
                k.lathe([(.035, 0), (.045, .012), (.035, .024)], c, (x - .15 + j * .055, y + .06, h + .035), 9, (.5, 0, 1))
            k.box((x + .05, y - .09, h + .04), (.24, .045, .006), STEEL, 'metal', R=rot(12)), k.box((x + .21, y - .056, h + .045), (.11, .03, .022), '#5E3A2A', R=rot(12))
            x += .62
        elif u < .52:                                                         # loaves
            for j in range(3):
                k.lathe([(.02, -.17), (.075, -.12), (.088, 0), (.075, .12), (.02, .17)], ('#C98A4A', '#B97A3C', '#D69A58')[j], (x + j * .02, y - .2 + j * .2, h + .075), 12, (1, .15, 0))
            x += .50
        elif u < .74:                                                         # a bowl of oranges or greens
            k.lathe([(.08, 0), (.17, .07), (.20, .13), (.18, .13), (.10, .04)], ('cream', '#3E5478', '#B9693C')[int(r.integers(3))], (x, y, h), 16)
            c = ('#E08A2E', '#6E9A4A', '#C9402E')[int(r.integers(3))]
            for j in range(6):
                a = j * TAU / 5
                k.ball((x + (.09 * math.cos(a) if j < 5 else 0), y + (.09 * math.sin(a) if j < 5 else 0), h + (.14 if j < 5 else .20)), .052, c, 10, 7)
            x += .46
        else:                                                                 # a tall pot with a ladle
            k.lathe([(.13, 0), (.14, .02), (.14, .24), (.15, .25), (.13, .25), (.12, .03)], ('#B9693C', STEEL)[int(r.integers(2))], (x, y, h), 16, kind='metal')
            for s_ in (-1, 1):
                k.ring((x + s_ * .155, y, h + .19), .035, .009, IRON, (0, 1, 0), 10, 5)
            k.cyl((x, y, h + .08), (x + .13, y, h + .42), .011, STEEL, n=6)
            x += .42


@thing('boxing_ring')
def boxing_ring(k, l, w, h):
    """where the crew settles its quarrels: boards on a frame, canvas with the sign of the company, three ropes. The block ends at the canvas, one sees over it"""
    k.rbox((0, 0), (l, w), .06, h - .10, h, '#D8CBA8', .02, solid=False)
    k.box((0, 0, (h - .1) / 2), (l - .16, w - .16, h - .1), '#6E2B26')
    for s in (-1, 1):                                                         # planks before the frame, laced cloth
        for i in range(6):
            t = -l / 2 + l * (i + .5) / 6
            k.box((t, s * (w / 2 - .06), (h - .14) / 2), (l / 6 - .05, .05, h - .16), ('#8E3A2E', '#7C3228')[i % 2])
            k.box((s * (l / 2 - .06), t, (h - .14) / 2), (.05, w / 6 - .05, h - .16), ('#7C3228', '#8E3A2E')[i % 2])
    k.lathe([(1.05, 0), (1.05, .006)], REDS, (0, 0, h), 36), k.lathe([(.80, 0), (.80, .009)], '#D8CBA8', (0, 0, h), 36), k.lathe([(.32, 0), (.32, .012)], REDS, (0, 0, h), 24)
    a, b = l / 2 - .28, w / 2 - .28
    C = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for i, (x, y) in enumerate(C):
        k.cyl((x, y, h), (x, y, h + 1.32), .055, IRON, n=10), k.ball((x, y, h + 1.36), .075, BRASS, 12, 8)
        c = ('#B5382C', 'cream', '#2F5A8C', 'cream')[i]
        ix, iy = -math.copysign(.13, x), -math.copysign(.13, y)
        k.rbox((x + ix, y + iy), (.20, .20), .07, h + .30, h + 1.24, c, .03, solid=False)
    for z, c in ((.42, '#B5382C'), (.80, 'cream'), (1.18, '#2F5A8C')):
        for (x, y), (u, v) in zip(C, C[1:] + C[:1]):
            P = [(x + (u - x) * t, y + (v - y) * t, h + z - .05 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
            for p, q in zip(P, P[1:]):
                k.cyl(p, q, .020, c, n=6)
    for i in range(3):                                                        # the steps up to it
        x, z = l / 2 + .16 + .125 * (2 - i), h * (i + 1) / 4 - .03
        k.box((x, 0, z), (.25 * (3 - i), .9, .05), WOOD)
        for s in (-1, 1):                                                     # and what they stand on
            k.box((x + .125 * (3 - i) - .04, s * .38, z / 2), (.06, .06, z), WOOD)
    for s in (-1, 1):
        k.box((l / 2 + .07, s * .38, h * .375), (.06, .06, h * .75), WOOD)
    k.lathe([(.12, 0), (.15, .22), (.13, .22), (.11, .03)], STEEL, (-a + .42, -b - .16 + .5, h), 14, kind='metal')


@thing('vault_horse')
def vault_horse(k, l, w, h):
    """a leather body on four splayed legs, two grips on its back"""
    k.lathe([(.05, -l * .5), (w * .34, -l * .47), (w * .40, -l * .3), (w * .40, l * .3), (w * .34, l * .47), (.05, l * .5)], '#8A4E30', (0, 0, h - w * .42), 16, (1, 0, 0))
    for x in (-l * .30, l * .30):
        k.ring((x, 0, h - w * .42), w * .41, .022, '#5E3222', (1, 0, 0), 18, 5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * l * .34, sy * w * .18, h - w * .6), (sx * l * .44, sy * w * .52, .03), .04, '#A9784A', n=8), k.lathe([(.06, 0), (.05, .04)], SOOT, (sx * l * .44, sy * w * .52, 0), 10)
        x = sx * l * .14
        k.cyl((x, -w * .24, h - .06), (x, -w * .20, h + .10), .018, STEEL, n=6), k.cyl((x, w * .24, h - .06), (x, w * .20, h + .10), .018, STEEL, n=6), k.cyl((x, -w * .21, h + .10), (x, w * .21, h + .10), .024, WOOD2, n=8)


@thing('anvil')
def anvil(k, l, w, h):
    """an anvil on a banded block of oak, a hammer and glowing work on it, tongs leaning"""
    b = h - .34
    k.lathe([(.30, 0), (.32, .04), (.29, b * .5), (.30, b)], WOOD, n=16)
    for z in (.10, b - .10):
        k.lathe([(.315, z - .03), (.325, z), (.315, z + .03)], IRON, n=18, cap=False)
    k.box((0, 0, b + .04), (.42, .26, .08), '#3A4146', 'metal'), k.box((0, 0, b + .14), (.24, .14, .14), '#3A4146', 'metal'), k.box((-.04, 0, h - .07), (.58, .19, .14), '#4A5359', 'metal')
    k.lathe([(.085, 0), (.07, .12), (.012, .30)], '#4A5359', (.25, 0, h - .075), 12, (1, 0, .12), kind='metal')
    k.box((-.08, 0, h + .012), (.34, .05, .024), '#FF9A3C', 'lamp'), k.box((.12, 0, h + .012), (.08, .045, .022), '#C2412A')
    k.cyl((-.22, .06, h + .05), (-.50, .16, h + .03), .016, OAK, n=6), k.box((-.20, .055, h + .05), (.07, .15, .07), IRON, 'metal', R=rot(-20))
    for s in (-1, 1):
        k.cyl((.30, -.20 + s * .03, .02), (.26 + s * .02, -.27 + s * .02, .62), .011, IRON, n=5)

