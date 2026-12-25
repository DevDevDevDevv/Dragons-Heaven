"""inside_marks.py : the landmarks of the airship, one for almost every part of it, and the furniture of its finer rooms. Same frame as in inside_things.py;
what has a front (a hearth, an altar, a chair) shows it towards +x."""
import math
import numpy as np
from citykit import TAU, PI, V, rot
import cityrooms as R
from inside_shell import plating, lines, flat, sweep, quads, upright, BONE, BRASS, SOOT, WARM, REDS
from inside_things import thing, body, STEEL, IRON, OLIVE, TIN, legs, lamps, dials

FIRE = ('#F2A03C', '#E8702E', '#F7C860')
WOOD, WOOD2, GREEN, SKIN = '#7C4A34', '#5E3A2C', '#3F5F4A', '#D9A98A'


def flames(k, c, r, n, h):
    g = np.random.default_rng(int(abs(c[0]) * 100 + n))
    for i in range(n):
        a, q = g.uniform(0, TAU), r * math.sqrt(g.random())
        x, y, hh = c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, h * g.uniform(.5, 1.1)
        k.lathe([(.02, 0), (.09 * h ** .5, hh * .25), (.06 * h ** .5, hh * .6), (.004, hh)], FIRE[i % 3], (x, y, c[2]), 6, (g.uniform(-.2, .2), g.uniform(-.2, .2), 1), 'lamp')


def chain(k, a, b, r=.05, paint='#4B4644'):
    a, b = V(*a), V(*b)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    n = max(2, int(L / (r * 5)))
    side = np.cross(d, [0, 0, 1.]) if abs(d[2]) < .9 else V(1, 0, 0)
    side = side / np.linalg.norm(side)
    oth = np.cross(d, side)
    for i in range(n):
        p = a + d * L * (i + .5) / n
        k.ring(tuple(p), r * 1.9, r * .55, paint, tuple(side if i % 2 else oth), 8, 4)


# ---------------------------------------------------------------------------------------------- the great ones
def tank_body(k, l, w, h):
    """a hover tank as it is seen from below too: a hull like a beetle, four pads, a tower, a short gun"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * l * .30, sy * w * .34, h * .20)
            k.lathe([(.35, -.42), (.92, -.38), (1.04, -.1), (.9, .22), (.4, .34)], '#6F7A55', c, 18, squash=1.1)
            k.lathe([(.78, -.40), (.55, -.30), (.1, -.28)], '#2B2A30', c, 18, kind='dark', cap=False)
            k.ring((c[0], c[1], c[2] - .38), .80, .06, '#D9A93A', n=20, m=5)
            sweep(k, [(sx * l * .16, sy * w * .16, h * .42), (sx * l * .24, sy * w * .28, h * .40), (c[0], c[1], h * .30)], [.34, .28, .22], '#5F6A48', n=9)
    k.lathe([(.4, -l * .47), (1.5, -l * .38), (1.95, -l * .10), (1.9, l * .15), (1.25, l * .38), (.35, l * .49)], '#7A8560', (0, 0, h * .48), 22, (1, 0, 0), squash=.62)
    for i, x in enumerate((-l * .28, -l * .1, l * .08, l * .24)):
        k.ring((x, 0, h * .48), (1.72, 1.98, 1.96, 1.66)[i], .07, '#5F6A48', (1, 0, 0), 26, 5)
    k.lathe([(1.25, 0), (1.32, .28), (1.0, .72), (.5, .92), (.1, .96)], '#6B7652', (-l * .06, 0, h * .66), 20)
    k.cyl((l * .06, 0, h * .78), (l * .50, 0, h * .80), .15, '#55524F', n=12), k.cyl((l * .44, 0, h * .80), (l * .54, 0, h * .80), .22, '#4B4644', n=12)
    for s in (-1, 1):
        k.lathe([(.16, 0), (.18, .10), (.12, .14)], WARM, (l * .43, s * .62, h * .46), 12, (1, 0, 0), 'lamp')
        k.box((-l * .36, s * .9, h * .62), (.9, .5, .4), '#55524F', 'metal')
    k.lathe([(.42, 0), (.42, .02)], '#3F7A4A', (l * .02, -1.34, h * .82), 18, (0, -1, .4)), k.lathe([(.22, 0), (.22, .03)], '#D9A93A', (l * .02, -1.34, h * .82), 4, (0, -1, .4))


@thing('landmark:hold')
def hanging_tank(k, l, w, h):
    """a tank on four chains under the crane at the top of the shaft"""
    tank_body(k, l, w, h)
    top = 44 - 22 - 1.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            chain(k, (sx * 1.5, sy * 1.25, h * .74), (sx * .5, sy * .5, top - 4.6), .07)
    k.box((0, 0, top - 4.4), (1.7, 1.7, .4), '#D9A93A', 'metal')
    k.lathe([(.5, 0), (.55, .3), (.3, .8), (.16, 1.0)], '#55524F', (0, 0, top - 4.2), 14)
    for s in (-1, 1):
        k.cyl((s * .22, 0, top - 3.3), (s * .22, 0, top + 1.0), .05, '#4B4644', n=6)
    # the crane itself: a bridge from wall to wall, a trolley on it
    for s in (-1, 1):
        k.box((s * 1.3, 0, top + .5), (.35, 55.9, .9), '#D9A93A', 'metal')
        for q in (-1, 1):                                                     # it rests on brackets at both walls
            k.box((s * 1.3, q * 27.6, top - .15), (.9, .7, .4), '#55524F', 'metal'), k.box((s * 1.3, q * 27.85, top - .75), (.6, .25, 1.0), '#55524F', 'metal')
        for y in np.arange(-26, 26.1, 2.0):
            k.box((s * 1.3, float(y), top + .5), (.42, .14, 1.0), '#4B4644', 'metal')
    body(k, (0, 0), (3.6, 2.6), .3, top + .95, top + 1.6, '#4E5E62', .08)
    k.cyl((-1.0, -.6, top + .3), (-1.0, .6, top + .3), .45, 'bronze', n=16), k.cyl((1.0, -.6, top + .3), (1.0, .6, top + .3), .45, 'bronze', n=16)


def wheel(k, R_, l):
    """the great wheel alone, its axis along x through its middle: it is a piece of its own so that it can turn"""
    k.ring((0, 0, 0), R_ - .35, .34, '#6A4E40', (1, 0, 0), 56, 9)
    for s in (-1, 1):
        k.lathe([(R_ - .75, s * .30), (R_ - .02, s * .30), (R_ - .02, s * .52), (R_ - .75, s * .52), (R_ - .75, s * .30)][::s], '#8A6A4C', (0, 0, 0), 56, (1, 0, 0), cap=False)
    for i in range(48):                                                       # teeth
        a = TAU * i / 48
        k.box((0, math.cos(a) * R_, math.sin(a) * R_), (.9, .26, .30), '#55433A', 'metal', R=rot(0, 0, math.degrees(a)))
    for i in range(9):                                                        # spokes bent like the legs of an insect
        a = TAU * i / 9
        P = [(0, math.cos(a + .30 * q * (1 - q) * 4) * r, math.sin(a + .30 * q * (1 - q) * 4) * r) for q, r in ((t, .7 + (R_ - 1.3) * t) for t in np.linspace(0, 1, 9))]
        sweep(k, P, np.interp(np.linspace(0, 1, 9), [0, .5, 1], [.42, .22, .30]), '#A5673A', up=(1, 0, 0), n=10, flat=1.4)
    k.lathe([(.5, -1.1), (1.05, -.9), (1.25, -.3), (1.25, .3), (1.05, .9), (.5, 1.1)], 'bronze', (0, 0, 0), 26, (1, 0, 0))
    for i in range(9):
        a = TAU * (i + .5) / 9
        for s in (-1, 1):
            k.lathe([(.12, 0), (.12, .10), (.05, .15)], '#55524F', (s * .92, math.cos(a) * .85, math.sin(a) * .85), 8, (s, 0, 0))
    for i in range(3):                                                        # weights on one side of the rim: one sees it turn
        a = TAU * i / 3
        k.box((0, math.cos(a) * (R_ - .75), math.sin(a) * (R_ - .75)), (1.3, .8, .8), REDS, R=rot(0, 0, math.degrees(a)))


@thing('landmark:engine')
def great_wheel(k, l, w, h):
    """what carries the wheel: two legs like bones, bearings, a brake. The wheel itself is hung in by the game"""
    c = h - w / 2
    for s in (-1, 1):
        for q in (-1, 1):
            sweep(k, [(s * l * .62, q * 3.5, -.6), (s * l * .60, q * 2.6, c * .35), (s * l * .52, q * 1.0, c * .78), (s * l * .50, q * .3, c)], [.55, .42, .34, .40], BONE, up=(1, 0, 0), n=11)
        k.box((s * l * .62, 0, -.80), (.8, 8.2, .55), '#5F7F88', 'metal')               # a beam across the back of the engine
        for q in (-1, 1):
            k.cyl((s * l * .62, q * 2.2, -4.6), (s * l * .62, q * 2.2, -.8), .26, '#5F7F88', n=12)      # posts down into the engine
            k.lathe([(.7, 0), (.75, .2), (.5, .5)], IRON, (s * l * .62, q * 3.5, -.55), 16)
        k.lathe([(.9, 0), (.95, .35), (.6, .5), (.2, .55)], BRASS, (s * l * .42, 0, c), 22, (s, 0, 0), 'metal')
        sweep(k, [(s * l * .58, -2.4, c * .42), (s * l * .58, 0, c * .50), (s * l * .58, 2.4, c * .42)], .22, '#B49868', up=(1, 0, 0), n=8)
        R.gauge(k, (s * l * .78, 0, c), .34, (s, 0, 0)), k.cyl((s * l * .55, 0, c), (s * l * .775, 0, c), .10, BRASS, n=9)
    k.box((0, w * .5 + .5, c - 1.2), (1.2, .7, 1.5), REDS)
    sweep(k, [(0, w * .5 + .6, c - 1.9), (0, w * .5 + 1.2, -.6), (0, w * .5 - .6, -3.4), (0, 2.6, -4.4)], .16, '#55524F', n=9)


@thing('landmark:mess')
def emperor(k, l, w, h):
    """the Emperor in iron, seven metres high, one hand held out; on it somebody has hung a ladle. He looks along +x"""
    I, D, B = '#6E6A64', '#55524F', '#7E766B'
    k.rbox((0, 0), (l, w), .2, 0, .9, '#C9BFA8', .06, solid=False), k.rbox((0, 0), (l * .92, w * .92), .2, .9, 1.05, BRASS, .02, solid=False, kind='metal')
    k.box((l / 2 + .01, 0, .5), (.03, 1.1, .4), BRASS, 'metal')
    z = 1.05
    H = h - z                                                                # about eight heads
    f = H / 8
    for s in (-1, 1):
        k.rbox((.08, s * .27), (.62, .30), .12, z, z + .22, D, .05, solid=False)
        sweep(k, [(0, s * .27, z + .1), (.02, s * .26, z + f * 1.6), (.04, s * .24, z + f * 2.2), (0, s * .20, z + f * 3.9)], [.17, .19, .17, .24], I, n=12)
        k.ring((.0, s * .26, z + f * 2.0), .20, .035, B, n=14, m=5)
    k.lathe([(.62, f * 2.5), (.56, f * 3.4), (.44, f * 4.3), (.50, f * 5.1), (.60, f * 5.9), (.50, f * 6.5), (.18, f * 6.8)], I, (0, 0, z), 22, squash=.72)      # the coat
    for i in range(6):
        k.lathe([(.05, 0), (.05, .03)], BRASS, (.36 + .02 * i, .10, z + f * (4.3 + .3 * i)), 8, (1, 0, .1))
    sweep(k, [(.30, -.42, z + f * 6.4), (.42, 0, z + f * 5.4), (.36, .38, z + f * 4.4)], .07, '#3F7A4A', up=(1, 0, 0), n=8, flat=.5)
    k.lathe([(.17, 0), (.15, f * .35)], I, (0, 0, z + f * 6.7), 12)
    k.ball((.03, 0, z + f * 7.35), .30, I, 18, 12, sz=1.25)
    sweep(k, [(.24, -.16, z + f * 7.10), (.33, 0, z + f * 7.02), (.24, .16, z + f * 7.10)], .09, D, n=8)     # a beard
    k.lathe([(.05, 0), (.08, .12), (.03, .2)], I, (.30, 0, z + f * 7.28), 8, (1, 0, -.6))
    for s in (-1, 1):
        k.box((.27, s * .11, z + f * 7.46), (.05, .12, .05), SOOT, 'dark')
        k.lathe([(.26, 0), (.20, .14), (.02, .18)], B, (0, s * .50, z + f * 6.35), 14)                       # shoulders with fringes
        for i in range(8):
            a = TAU * i / 8
            k.cyl((math.cos(a) * .22, s * .50 + math.sin(a) * .22, z + f * 6.35), (math.cos(a) * .24, s * .50 + math.sin(a) * .24, z + f * 6.15), .022, BRASS, n=5)
    for i in range(9):                                                        # a crown of leaves
        a = math.radians(-120 + 30 * i)
        k.lathe([(.01, 0), (.055, .10), (.01, .26)], BRASS, (math.cos(a) * .29, math.sin(a) * .29, z + f * 7.62), 6, (math.cos(a) * .4, math.sin(a) * .4, 1), 'metal')
    sweep(k, [(0, .52, z + f * 6.3), (-.06, .74, z + f * 5.3), (.14, .66, z + f * 4.5)], [.17, .14, .11], I, n=10)      # one hand on the sword
    k.cyl((.24, .62, z + f * 4.6), (.24, .66, z + .15), .045, STEEL, n=8), k.box((.24, .62, z + f * 4.55), (.08, .42, .07), BRASS, 'metal'), k.ball((.24, .62, z + f * 4.85), .08, BRASS, 10, 7, 'metal')
    k.ball((.18, .64, z + f * 4.5), .13, I, 12, 8)
    P = [(0, -.52, z + f * 6.3), (.34, -.72, z + f * 5.6), (.95, -.66, z + f * 5.9)]                          # the other held out over the people who eat
    sweep(k, P, [.17, .14, .10], I, n=10)
    k.ball((1.03, -.66, z + f * 5.93), .14, I, 12, 8, sz=.6)
    for i in range(4):
        k.cyl((1.10, -.75 + i * .06, z + f * 5.94), (1.27, -.77 + i * .075, z + f * 5.98), .026, I, n=6)
    k.cyl((1.16, -.66, z + f * 5.88), (1.16, -.66, z + f * 5.05), .018, TIN, n=6), k.lathe([(.02, 0), (.10, .03), (.12, .10)], TIN, (1.20, -.66, z + f * 4.95), 12), k.ring((1.16, -.66, z + f * 5.92), .05, .012, TIN, (0, 1, 0), 10, 4)


@thing('landmark:command')
def periscope(k, l, w, h):
    """a column of brass from the floor of the upper bridge to its ceiling, two handles, a ring to stand in"""
    k.lathe([(.60, 0), (.60, .08), (.50, .12), (.50, .2)], '#4B4644', n=26)
    k.lathe([(.18, .2), (.18, 1.1), (.30, 1.2), (.34, 1.35), (.34, 2.0), (.26, 2.15), (.20, 2.2), (.20, 3.1), (.26, 3.15), (.26, 3.3), (.17, 3.4), (.17, h - .5), (.34, h - .35), (.42, h)], BRASS, n=24, kind='metal')
    for z in (1.28, 2.06, 3.22):
        k.ring((0, 0, z), .36 if z < 3 else .28, .03, REDS if z < 2 else '#7C4A34', n=24, m=5)
    for s in (-1, 1):
        k.box((-.36, s * .13, 1.68), (.14, .12, .10), SOOT, 'dark'), k.lathe([(.07, 0), (.08, .05), (.05, .06)], '#4B4644', (-.42, s * .13, 1.68), 12, (-1, 0, 0))
        sweep(k, [(0, s * .30, 1.42), (-.06, s * .52, 1.36), (-.10, s * .60, 1.20)], [.045, .04, .05], '#4B4644', n=8)
        k.cyl((-.04, s * .46, 1.38), (-.1, s * .62, 1.18), .05, WOOD2, n=8)
    R.gauge(k, (-.33, 0, 1.92), .11, (-1, 0, .1))
    lamps(k, -.35, (-.2, .2), 1.48)
    k.ring((0, 0, .95), .95, .03, BRASS, n=36, m=6, kind='metal')
    for i in range(5):
        a = math.radians(-110 + 55 * i)
        k.cyl((math.cos(a) * .95, math.sin(a) * .95, 0), (math.cos(a) * .95, math.sin(a) * .95, .95), .025, BRASS, n=6)


@thing('landmark:trophy')
def giant_head(k, l, w, h):
    """the head of a machine from the other side of the sea, on a plinth"""
    k.rbox((0, 0), (l, w), .3, 0, .75, '#C9BFA8', .08, solid=False), k.rbox((0, 0), (l * .86, w * .86), .3, .75, 1.05, '#7E2B27', .04, solid=False)
    k.box((0, l / 2 + .01, .4), (1.4, .03, .36), BRASS, 'metal')
    with k.push((0, 0, 1.05), 90):                                          # it looks towards whoever comes in, at +y
        z, r = 0, 1.30
        k.lathe([(.7, 0), (.95, .3), (.75, .55)], '#4B4644', (0, 0, z), 20)
        for i in range(6):
            a = TAU * i / 6
            sweep(k, [(math.cos(a) * .55, math.sin(a) * .55, .1), (math.cos(a) * .8, math.sin(a) * .8, .35), (math.cos(a) * .7, math.sin(a) * .7, .7)], .09, '#6E7F78', n=7)
        k.lathe([(.9, .5), (1.28, .9), (1.42, 1.7), (1.30, 2.6), (.85, 3.35), (.25, 3.7), (.02, 3.74)], '#8C6B52', (-.05, 0, z), 28)
        k.lathe([(1.46, 1.55), (1.52, 1.7), (1.46, 1.86)], '#6B4F3E', (-.05, 0, z), 28, cap=False)
        for s in (-1, 1):                                                     # eyes: one shines still a little, one is broken
            k.lathe([(.36, 0), (.40, .16), (.30, .24)], '#4B4644', (1.12, s * .52, 2.12), 18, (1, s * .30, .05))
            k.lathe([(.28, .20), (.02, .28)], ('#8FC3C4', SOOT)[s > 0], (1.12, s * .52, 2.12), 18, (1, s * .30, .05), 'lamp' if s < 0 else 'dark', cap=False)
            sweep(k, [(.1, s * 1.36, 1.9), (-.3, s * 1.72, 2.5), (-1.0, s * 1.55, 3.6)], [.30, .22, .04], '#C9BFA0', n=9)
            k.lathe([(.44, 0), (.48, .12), (.30, .26)], '#6B4F3E', (0, s * 1.28, 1.75), 16, (0, s, 0))
        for i in range(7):                                                    # teeth, or a grille
            y = -.54 + .18 * i
            sweep(k, [(1.18 - abs(y) * .25, y, 1.42), (1.30 - abs(y) * .3, y, 1.15), (1.05 - abs(y) * .25, y, .85)], [.05, .07, .05], TIN, n=7)
        sweep(k, [(1.15, -.1, 3.05), (1.32, .22, 2.6), (1.30, .50, 2.5), (1.33, .72, 2.1), (1.12, .95, 1.6)], [.02, .05, .035, .05, .02], SOOT, n=6)      # the crack it died of
        k.box((-.4, 0, 3.55), (.7, .16, .5), REDS)


@thing('landmark:chapel')
def bell(k, l, w, h):
    """a bell from a village, hung in the carriage of a field gun; one rings it with a rope"""
    for s in (-1, 1):
        k.ring((0, s * w * .40, .55), .50, .06, '#5E3A2C', (0, 1, 0), 26, 6), k.lathe([(.12, -.08), (.12, .08)], '#4B4644', (0, s * w * .40, .55), 12, (0, 1, 0))
        for i in range(8):
            a = TAU * i / 8
            k.cyl((0, s * w * .40, .55), (math.cos(a) * .48, s * w * .40, .55 + math.sin(a) * .48), .035, WOOD, n=6)
        sweep(k, [(0, s * w * .28, .55), (0, s * w * .30, 1.3), (0, s * w * .20, h - .12)], [.09, .08, .07], '#55524F', n=8)
        sweep(k, [(-l * .46, s * w * .16, .12), (0, s * w * .26, .60)], .08, '#55524F', n=8)
    k.cyl((0, -w * .42, .55), (0, w * .42, .55), .06, '#4B4644', n=8), k.cyl((0, -w * .24, h - .14), (0, w * .24, h - .14), .07, WOOD2, n=8)
    k.lathe([(.03, h - .18), (.20, h - .24), (.27, h - .5), (.33, h - .85), (.47, h - 1.12), (.50, h - 1.18), (.44, h - 1.18)], BRASS, n=26, kind='metal')
    k.ring((0, 0, h - .58), .30, .02, '#93723A', n=24, m=4), k.ring((0, 0, h - 1.02), .42, .025, '#93723A', n=24, m=4)
    k.cyl((0, 0, h - .9), (0, 0, h - 1.28), .02, '#4B4644', n=5), k.ball((0, 0, h - 1.30), .08, '#4B4644', 10, 7)
    k.cyl((.30, 0, h - .16), (.34, 0, .8), .016, '#D9BC74', n=5)
    for i in range(7):                                                        # candles in shell cases round its feet
        a = TAU * i / 7 + .2
        x, y = math.cos(a) * .92, math.sin(a) * .92
        k.lathe([(.05, 0), (.05, .22), (.06, .24)], BRASS, (x, y, 0), 10, kind='metal'), k.lathe([(.03, .22), (.03, .32)], 'cream', (x, y, 0), 8), k.lathe([(.004, .32), (.018, .36), (.003, .43)], FIRE[2], (x, y, 0), 6, kind='lamp')


@thing('landmark:library')
def great_globe(k, l, w, h):
    """a globe as tall as a person, turning in a ring of brass"""
    r, zc = min(l, w) * .42, h - min(l, w) * .42 - .22
    k.lathe([(.75, 0), (.75, .08), (.35, .16), (.22, .34), (.30, .46)], WOOD, n=22)
    for i in range(4):
        a = TAU * i / 4 + PI / 4
        sweep(k, [(math.cos(a) * .4, math.sin(a) * .4, .1), (math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, .45), (math.cos(a) * r * 1.16, math.sin(a) * r * 1.16, zc)], [.08, .06, .045], WOOD, n=8)
    k.ball((0, 0, zc), r, '#6E9BAE', 36, 22)
    g = np.random.default_rng(9)
    for i in range(26):
        a, b = g.uniform(0, TAU), g.uniform(-1.1, 1.1)
        d = V(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
        q = r * g.uniform(.10, .34)
        k.lathe([(q, -q * q / r * .5), (q * .5, r * .008), (.005, r * .016)], ('#C9A25A', '#8E9B5A', '#B98A4C')[i % 3], tuple(V(0, 0, zc) + d * r), 11, tuple(d))
    k.lathe([(r * .20, -.012), (.01, .004)], '#C9D6D2', (math.cos(-.5) * r, math.sin(-.5) * r, zc + .02), 14, (math.cos(-.5), math.sin(-.5), 0))       # worn away by fingers
    k.ring((0, 0, zc), r * 1.16, .05, WOOD, n=44, m=7), k.ring((0, 0, zc), r * 1.08, .03, BRASS, (.38, 1, 0), 44, 6, 'metal')
    k.lathe([(.05, 0), (.06, .06), (.01, .14)], BRASS, (0, 0, zc + r), 10, kind='metal')


@thing('landmark:smoking')
def bear(k, l, w, h):
    """a bear on its hind legs with a tray for cards; it looks surprised, along +x"""
    F, D, L = '#6B4A34', '#57402F', '#A97C52'
    k.rbox((0, 0), (l * .8, w * .8), .2, 0, .14, WOOD2, .03, solid=False)
    z = .14
    H = h - z
    for s in (-1, 1):
        sweep(k, [(.10, s * .26, z + .05), (.0, s * .26, z + H * .16), (-.02, s * .22, z + H * .32)], [.17, .19, .25], F, n=12)
        k.rbox((.18, s * .26), (.42, .24), .1, z, z + .13, D, .05, solid=False)
        for i in range(4):
            k.lathe([(.022, 0), (.004, .08)], 'cream', (.38, s * .26 - .08 + i * .055, z + .05), 5, (1, 0, -.2))
        sweep(k, [(0, s * .40, z + H * .70), (.22, s * .52, z + H * .58), (.52, s * .26, z + H * .54)], [.17, .14, .11], F, n=11)
        k.lathe([(.10, 0), (.10, .05), (.03, .06)], F, (-.02, s * .20, z + H * .955), 12, (0.3, 0, 1)), k.lathe([(.06, .055), (.01, .065)], L, (-.02, s * .20, z + H * .955), 10, (.3, 0, 1))
        k.lathe([(.05, 0), (.05, .02)], 'cream', (.235, s * .10, z + H * .90), 12, (1, s * .3, .1)), k.lathe([(.026, .02), (.02, .03)], SOOT, (.235, s * .10, z + H * .90), 10, (1, s * .3, .1), 'dark')
        sweep(k, [(.20, s * .05, z + H * .945), (.21, s * .11, z + H * .955), (.18, s * .16, z + H * .94)], .014, D, n=5)
    k.lathe([(.34, H * .22), (.46, H * .38), (.44, H * .55), (.40, H * .70), (.24, H * .80), (.20, H * .84)], F, (0, 0, z), 22, squash=.88)
    k.lathe([(.26, 0), (.20, .04), (.02, .06)], L, (.32, 0, z + H * .45), 16, (1, 0, .05), squash=1.)
    k.ball((.02, 0, z + H * .89), .25, F, 18, 12)
    k.lathe([(.14, 0), (.12, .14), (.07, .20), (.01, .21)], L, (.18, 0, z + H * .865), 14, (1, 0, -.1)), k.ball((.395, 0, z + H * .885), .04, SOOT, 9, 7, 'dark')
    k.lathe([(.05, 0), (.05, .01)], '#7E2B27', (.345, 0, z + H * .822), 10, (1, 0, -.3))
    k.lathe([(.27, 0), (.29, .02), (.29, .035), (.26, .03)], TIN, (.62, 0, z + H * .56), 20)
    for i in range(6):
        k.box((.60 + .05 * (i % 3), -.10 + .07 * (i % 2), z + H * .575 + i * .006), (.11, .07, .004), ('cream', '#D9C6A0')[i % 2], R=rot(i * 27))


@thing('landmark:guests')
def bolted_door(k, l, w, h):
    """a door with seven bolts, all of them on this side"""
    k.box((0, 0, h / 2), (l, w * .5, h), '#6E4A34'), k.box((0, 0, h + .05), (l + .2, w * .9, .12), WOOD2)
    for s in (-1, 1):
        k.box((s * (l / 2 + .06), 0, h / 2), (.13, w * .9, h), WOOD2)
        for y in (-1, 1):
            k.box((s * l * .22, y * w * .28, h * .28), (l * .32, .02, h * .36), '#7E5838'), k.box((s * l * .22, y * w * .28, h * .74), (l * .32, .02, h * .36), '#7E5838')
        for i in range(7):
            z = .25 + i * (h - .45) / 6
            k.box((l * .30, s * w * .34, z), (.34, .05, .10), '#4B4644', 'metal'), k.cyl((l * .16, s * w * .42, z), (l * .58, s * w * .42, z), .022, STEEL, n=7), k.ball((l * .16, s * w * .46, z), .035, BRASS, 8, 6, 'metal')


@thing('landmark:garden')
def fountain(k, l, w, h):
    """a basin with old fish in it, three bowls above each other, water that has run over them for a hundred years"""
    R_ = min(l, w) / 2
    k.lathe([(R_, 0), (R_, .12), (R_ - .12, .18), (R_ - .10, .46), (R_, .52), (R_, .62), (R_ - .34, .62), (R_ - .38, .30)], '#C9BFA8', n=40, cap=False)
    k.lathe([(R_ - .36, .44), (.02, .45)], '#4F8E94', n=40, cap=False)
    for i in range(8):
        a = TAU * i / 8
        k.box((math.cos(a) * (R_ - .05), math.sin(a) * (R_ - .05), .32), (.12, .5, .26), '#5F8A78', R=rot(math.degrees(a)))
    k.lathe([(.50, .3), (.34, .6), (.22, .9), (.30, 1.05)], '#B9AE96', n=20)
    k.lathe([(.25, 1.02), (1.10, 1.16), (1.22, 1.28), (1.12, 1.27), (.2, 1.18)], '#C9BFA8', n=30, cap=False), k.lathe([(1.12, 1.25), (.02, 1.255)], '#6FA9AC', n=30, cap=False)
    k.lathe([(.18, 1.2), (.13, 1.6), (.18, 1.72), (.60, 1.80), (.68, 1.90), (.60, 1.89)], '#B9AE96', n=24, cap=False), k.lathe([(.61, 1.87), (.02, 1.875)], '#6FA9AC', n=24, cap=False)
    k.lathe([(.10, 1.86), (.06, 2.0), (.13, 2.12), (.03, h - .06), (.0, h)], BRASS, n=14, kind='metal')
    for r0, z0, r1, z1, n in ((1.20, 1.27, 1.34, .46, 14), (.67, 1.89, .82, 1.27, 9)):
        for i in range(n):
            a = TAU * (i + .3) / n
            sweep(k, [(math.cos(a) * r0, math.sin(a) * r0, z0), (math.cos(a) * r1, math.sin(a) * r1, z0 - .18), (math.cos(a) * r1 * 1.02, math.sin(a) * r1 * 1.02, z1)], [.015, .02, .028], '#C9E4E2', n=5)
    for i in range(7):                                                        # the fish
        a, q = TAU * i / 7 + .3, R_ - .72 - .3 * (i % 3) / 3
        x, y, d = math.cos(a) * q, math.sin(a) * q, a + PI / 2 + (.4 if i % 2 else -.3)
        k.lathe([(.01, -.16), (.05, -.06), (.055, .04), (.01, .16)], ('#E8702E', '#F2E6CF', '#D9573A')[i % 3], (x, y, .447), 8, (math.cos(d), math.sin(d), 0), squash=.5)
        e = V(math.cos(d), math.sin(d), 0)
        p, n_ = V(x, y, .452) - e * .15, V(-math.sin(d), math.cos(d), 0)
        k.add([tuple(p), tuple(p - e * .10 + n_ * .06), tuple(p - e * .10 - n_ * .06)], [(0, 1, 2)], ('#E8702E', '#F2E6CF', '#D9573A')[i % 3])
    for i in range(9):
        a, q = i * 2.4, R_ - .62 - .5 * ((i * 7) % 5) / 5
        k.lathe([(.15, 0), (.14, .008)], '#6F8E54', (math.cos(a) * q, math.sin(a) * q, .455), 10)


# ---------------------------------------------------------------------------------------------- furniture
@thing('hearth')
def hearth(k, l, w, h):
    k.rbox((-l * .05, 0), (l * .9, w), .1, 0, .75, '#7A5A48', .04, solid=False)
    for i in range(3):
        for j in range(9):
            k.box((l * .405, -w * .44 + (j + .5 * (i % 2)) * w * .105, .14 + i * .24), (.03, w * .095, .20), ('#8A6A54', '#6E5040', '#94735C')[(i + j) % 3])
    k.box((-.05, 0, .77), (l * .74, w * .80, .06), SOOT, 'dark')
    g = np.random.default_rng(3)
    for i in range(46):
        x, y = g.uniform(-l * .34, l * .26), g.uniform(-w * .36, w * .36)
        k.hull_free(np.random.default_rng(i).normal(size=(7, 3)) * .06 + V(x, y, .83), FIRE[i % 2] if i % 3 else '#4B3A34', 'lamp' if i % 3 else 'dark')
    flames(k, (-.1, 0, .82), w * .26, 12, .55)
    P = [(-l / 2, -w / 2, 1.75), (l * .42, -w / 2, 1.75), (l * .42, w / 2, 1.75), (-l / 2, w / 2, 1.75), (-l * .45, -w * .16, h), (0, -w * .16, h), (0, w * .16, h), (-l * .45, w * .16, h)]
    k.add(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], '#55524F', 'metal')
    k.add([(x * .97, y * .97, z - .02) for x, y, z in P[:4]], [(3, 2, 1, 0)], SOOT, 'dark')
    k.box((l * .42, 0, 1.75), (.06, w, .10), BRASS, 'metal')
    for s in (-1, 1):
        k.box((-l * .42, s * w * .46, 1.25), (.24, .2, 1.0), '#6E5040')
    k.cyl((-l * .22, 0, h - .05), (-l * .22, 0, 4.96), .42, '#55524F', n=16), k.flange((-l * .22, 0, h + .4), (0, 0, 1), .5, 'bronze', 16)
    body(k, (-l * .1, w * .42), (.8, .5), .06, .78, 1.15, WOOD2)
    for i in range(4):
        k.cyl((l * .30, -w * .3 + i * .12, .8), (l * .62, -w * .32 + i * .12, 1.0), .016, '#4B4644', n=5)


@thing('anvil')
def anvil(k, l, w, h):
    k.lathe([(.27, 0), (.24, .5), (.26, h - .32)], WOOD, n=12), k.ring((0, 0, .12), .27, .02, '#4B4644', n=14, m=4), k.ring((0, 0, h - .42), .26, .02, '#4B4644', n=14, m=4)
    k.rbox((0, 0), (.42, .30), .04, h - .32, h - .26, '#55524F', .01, solid=False), k.rbox((0, 0), (.24, .18), .05, h - .26, h - .14, '#4B4644', 0, solid=False)
    k.rbox((-.04, 0), (.56, .22), .03, h - .14, h, '#6E6A64', .01, solid=False, kind='metal')
    k.lathe([(.10, 0), (.06, .16), (.005, .28)], '#6E6A64', (.23, 0, h - .08), 12, (1, 0, .1), 'metal')
    k.cyl((-.2, .05, h + .03), (.10, -.12, h + .03), .02, WOOD, n=6), k.box((-.22, .06, h + .035), (.08, .16, .07), '#4B4644', 'metal', R=rot(-30))


@thing('altar')
def altar(k, l, w, h):
    """an ammunition chest as long as a man under a white cloth; candles in shell cases, helmets of those who are gone"""
    k.box((0, 0, (h - .06) / 2), (l * .8, w * .94, h - .06), '#6F7A55'), k.box((0, 0, h - .03), (l * .94, w, .06), WOOD2)
    k.box((.02, 0, h + .008), (l * .98, w * .72, .016), 'cream', 'cloth'), k.box((l * .49, 0, h - .22), (.016, w * .72, .46), 'cream', 'cloth')
    k.lathe([(.16, 0), (.16, .014)], REDS, (l * .50, 0, h - .22), 20, (1, 0, 0), 'cloth')
    for i in range(9):
        y = -w * .44 + w * .88 * i / 8
        q = .20 + .16 * ((i * 5) % 4) / 3
        k.lathe([(.05, 0), (.05, q), (.06, q + .02)], BRASS, (-l * .22 + .1 * (i % 2), y, h + .01), 10, kind='metal'), k.lathe([(.028, q), (.028, q + .12)], 'cream', (-l * .22 + .1 * (i % 2), y, h), 8), k.lathe([(.004, 0), (.02, .04), (.003, .11)], FIRE[2], (-l * .22 + .1 * (i % 2), y, h + q + .12), 6, kind='lamp')
    for i in range(5):
        R.helmet(k, (l * .2, -w * .28 + i * w * .14, h + .02), .12, ('#6F7A55', '#5F6A48')[i % 2])
    # behind it, on a stand of two poles: a wheel of rifles about a red eye
    for s in (-1, 1):
        k.cyl((-l * .60, s * .62, 0), (-l * .60, s * .62, h + 2.5), .05, WOOD2, n=9), k.ball((-l * .60, s * .62, h + 2.54), .08, BRASS, 10, 7), k.box((-l * .60, s * .62, .05), (.5, .16, .10), WOOD2)
    for z in (h + 1.05, h + 2.45):
        k.cyl((-l * .60, -.80, z), (-l * .60, .80, z), .04, WOOD2, n=8)
    for i in range(12):
        a = TAU * i / 12
        sweep(k, [(-l * .55, math.cos(a) * .42, h + 1.75 + math.sin(a) * .42), (-l * .55, math.cos(a) * 1.35, h + 1.75 + math.sin(a) * 1.35)], [.06, .03], '#55524F' if i % 2 else WOOD, n=6)
    k.ring((-l * .55, 0, h + 1.75), .95, .05, BRASS, (1, 0, 0), 36, 6, 'metal'), k.lathe([(.40, 0), (.36, .08), (.02, .14)], REDS, (-l * .56, 0, h + 1.75), 24, (1, 0, 0), 'lamp')


@thing('horn')
def horn(k, l, w, h):
    """an ear as tall as a person, its mouth towards -x; from its thin end two tubes come down to a stool"""
    zc = h * .60
    t = np.linspace(0, 1, 12)
    k.lathe([(.06 + (min(w, h) * .40 - .06) * (q ** 2.4), -l * .10 - l * .38 * q + l * .30 * (1 - q)) for q in t[::-1]], BRASS, (0, 0, zc), 30, (1, 0, 0), 'metal', cap=False)
    k.lathe([(.05 + (min(w, h) * .40 - .07) * (q ** 2.4), -l * .10 - l * .38 * q + l * .30 * (1 - q)) for q in t], '#7E2B27', (0, 0, zc), 30, (1, 0, 0), cap=False)
    k.ring((-l * .48, 0, zc), min(w, h) * .40, .05, BRASS, (1, 0, 0), 36, 7, 'metal')
    sweep(k, [(l * .20, 0, zc), (l * .32, 0, zc - .05), (l * .36, 0, zc - .5), (l * .34, 0, 1.35)], [.065, .06, .05, .04], BRASS, n=9, kind='metal')
    for s in (-1, 1):
        sweep(k, [(l * .34, 0, 1.40), (l * .38, s * .14, 1.36), (l * .42, s * .10, 1.22)], .022, SOOT, n=6, kind='dark')
        sweep(k, [(-l * .20, s * w * .10, zc - .35), (-l * .1, s * w * .26, .9), (-l * .16, s * w * .34, .04)], [.05, .05, .07], '#55524F', n=8)
    sweep(k, [(0, 0, zc - .14), (.05, 0, .8), (.25, 0, .04)], [.07, .06, .08], '#55524F', n=8)
    k.lathe([(.36, .24), (.36, .28)], '#4B4644', (-l * .02, 0, .5), 20), k.cyl((-l * .02, -w * .3, .78), (-l * .02, w * .3, .78), .03, '#4B4644', n=6), k.lathe([(.17, 0), (.17, .04), (.05, .05)], BRASS, (l * .16, w * .2, 1.05), 16, (1, 0, 0), 'metal'), sweep(k, [(l * .16, w * .2, 1.05), (l * .10, w * .14, .95), (.05, 0, .82)], .022, BRASS, n=6)
    k.lathe([(.18, .44), (.18, .50), (.02, .52)], '#7E2B27', (l * .40, 0, 0), 14), k.cyl((l * .40, 0, 0), (l * .40, 0, .45), .04, '#4B4644', n=8), k.lathe([(.16, 0), (.16, .03)], '#4B4644', (l * .40, 0, 0), 14)


@thing('fireplace')
def fireplace(k, l, w, h):
    x = l * .1
    for s in (-1, 1):
        k.rbox((x, s * w * .39), (l * .72, w * .20), .05, 0, h * .56, '#D8CDB8', .02, solid=False)
        sweep(k, [(l * .46, s * w * .39, .1), (l * .52, s * w * .39, h * .25), (l * .46, s * w * .39, h * .54)], [.13, .09, .12], '#E6DEC6', n=10)
        k.box((l * .05, s * w * .30, h * .25), (l * .6, .05, h * .5), '#6E5040')
    k.box((-l * .32, 0, h * .28), (.1, w * .6, h * .56), '#4B3A34')
    k.rbox((x, 0), (l * .84, w), .06, h * .56, h * .66, '#E6DEC6', .03, solid=False), k.box((l * .20, 0, h * .50), (l * .4, w * .62, h * .14), '#CDC1AB')
    k.box((-l * .15, 0, h * .83), (l * .62, w * .84, h * .34), '#E0D3B5'), k.box((l * .17, 0, h * .83), (.05, w * .52, h * .26), BRASS, 'metal'), k.box((l * .20, 0, h * .83), (.02, w * .46, h * .22), '#6E8088')
    k.box((0, 0, .04), (l * .9, w * .62, .08), '#55524F')
    for i in range(4):
        k.cyl((-.05, -.42 + i * .1, .18 + .09 * (i % 2)), (.05, .40 - i * .08, .2 + .09 * (i % 2)), .06, '#5E3A2C', n=8)
    flames(k, (0, 0, .24), .30, 9, .55)
    for i in range(5):
        k.cyl((l * .26, -.5 + i * .25, .06), (l * .26, -.5 + i * .25, .34), .018, '#4B4644', n=5)
    k.cyl((l * .26, -.56, .34), (l * .26, .56, .34), .022, BRASS, n=6)
    k.lathe([(.10, 0), (.12, .10), (.07, .26), (.10, .30)], '#3E5478', (x, w * .38, h * .66), 14), k.lathe([(.11, 0), (.13, .14), (.10, .24)], WOOD, (x, 0, h * .66), 14), k.lathe([(.08, 0), (.08, .02)], 'cream', (x + .11, 0, h * .66 + .13), 14, (1, 0, 0))


@thing('armchair', solid=False)
def armchair(k, l, w, h):
    """it looks along +x; h is how high one sits"""
    P_ = '#6E3A2C'
    k.rbox((.02, 0), (l * .78, w * .72), .1, h - .22, h, '#7E4634', .06, solid=False)
    k.rbox((0, 0), (l * .92, w * .94), .12, .10, h - .20, P_, .04, solid=False)
    k.rbox((-l * .38, 0), (l * .24, w * .92), .1, .12, 1.08, P_, .09, solid=False)
    for s in (-1, 1):
        k.rbox((-.02, s * w * .42), (l * .88, w * .18), .08, .12, h + .20, P_, .07, solid=False)
        k.lathe([(.09, 0), (.09, .015)], BRASS, (l * .43, s * w * .42, h + .11), 12, (1, 0, 0), 'metal')
        sweep(k, [(-l * .34, s * w * .40, .9), (-l * .22, s * w * .46, 1.02), (-l * .12, s * w * .44, .88)], .08, P_, n=8)
        for x in (-1, 1):
            k.lathe([(.03, 0), (.045, .12)], WOOD2, (x * l * .38, s * w * .38, 0), 8)
    for i in range(3):
        for j in range(3):
            k.lathe([(.016, 0), (.016, .01)], BRASS, (-l * .255, -.2 + .2 * j, .58 + .16 * i), 6, (1, 0, 0), 'metal')


@thing('billiard')
def billiard(k, l, w, h):
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            k.lathe([(.10, 0), (.13, .1), (.08, .24), (.14, .5), (.12, h - .2)], WOOD, (sx * l * .40, sy * w * .36, 0), 12)
    k.rbox((0, 0), (l, w), .14, h - .24, h - .04, WOOD, .03, solid=False)
    k.box((0, 0, h - .035), (l - .26, w - .26, .01), '#3F7A54', 'cloth')
    for a, b, c, d in ((-l / 2 + .07, 0, .14, w - .1), (l / 2 - .07, 0, .14, w - .1), (0, -w / 2 + .07, l - .1, .14), (0, w / 2 - .07, l - .1, .14)):
        k.box((a, b, h - .02), (c, d, .06), WOOD2)
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            k.lathe([(.065, 0), (.065, .012)], SOOT, (sx * (l / 2 - .10), sy * (w / 2 - .10), h + .005), 12, kind='dark'), k.ring((sx * (l / 2 - .10), sy * (w / 2 - .10), h + .012), .07, .012, BRASS, n=12, m=4, kind='metal')
    for i, (x, y) in enumerate(((.8, .2), (.95, .1), (.95, .3), (1.1, 0), (1.1, .2), (1.1, .4), (-.9, -.2), (.1, -.5), (-.3, .45))):
        k.ball((x, y, h), .032, ('#D9573A', '#D9A93A', '#3E5478', '#3F7A4A', 'cream', SOOT)[i % 6], 9, 7)
    k.cyl((-1.3, -.5, h + .04), (.0, -.15, h + .04), .011, '#C9A25A', n=5), k.cyl((l * .3, w / 2 - .2, h + .03), (-l * .2, w / 2 + .15, h + .06), .011, '#C9A25A', n=5)
    # a low lamp over it, three shades on a bar
    k.cyl((-1.1, 0, 2.25), (1.1, 0, 2.25), .025, BRASS, n=7)
    for x in (-.9, 0, .9):
        k.lathe([(.05, .04), (.12, 0), (.30, -.20)], GREEN, (x, 0, 2.22), 16, cap=False), k.lathe([(.28, -.19), (.02, -.14)], WARM, (x, 0, 2.22), 16, kind='lamp', cap=False)
    for x in (-.8, .8):
        k.cyl((x, 0, 2.27), (x, 0, 5.9), .012, BRASS, n=5)


@thing('orange_tree')
def orange_tree(k, l, w, h):
    r = min(l, w) / 2
    k.rbox((0, 0), (l * .82, w * .82), .06, .10, .82, '#5F8A78', .02, solid=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * l * .40, sy * w * .40, .48), (.10, .10, .96), 'cream'), k.ball((sx * l * .40, sy * w * .40, 1.02), .07, BRASS, 9, 7, 'metal')
    k.box((0, 0, .80), (l * .72, w * .72, .06), '#5E4636')
    k.box((l * .42, 0, .5), (.02, .26, .16), 'paper')
    g = k.r
    top = V(.04, -.03, h - r * 1.25)
    sweep(k, [(0, 0, .8), (.05, .03, 1.4), tuple(top)], [.075, .055, .05], '#7E5838', n=8)
    for i in range(5):
        a = TAU * i / 5
        sweep(k, [tuple(top - [0, 0, .25]), tuple(top + V(math.cos(a) * r * .5, math.sin(a) * r * .5, .25))], [.035, .015], '#7E5838', n=5)
    c = top + [0, 0, .35]
    for i in range(170):
        d = g.normal(size=3)
        d /= np.linalg.norm(d)
        p = c + d * V(r * 1.12, r * 1.12, r * 1.0) * g.uniform(.62, 1.02)
        s = g.uniform(.09, .16)
        u = np.cross(d, g.normal(size=3))
        u /= np.linalg.norm(u) + 1e-9
        v = np.cross(d, u)
        q = d * s * .25
        k.add([tuple(p - u * s), tuple(p - v * s * .45 + q), tuple(p + u * s), tuple(p + v * s * .45 + q)], [(0, 1, 2, 3)], ('#4F7A46', '#5E8A4E', '#44693F', '#6F9A58')[int(g.integers(4))])
        k.add([tuple(p - u * s), tuple(p + v * s * .45 + q), tuple(p + u * s), tuple(p - v * s * .45 + q)], [(0, 1, 2, 3)], '#44693F')
    for i in range(13):
        d = g.normal(size=3)
        d /= np.linalg.norm(d)
        k.ball(tuple(c + d * V(r, r, r * .85) * .98), .062, ('#E8902E', '#F0A63C')[i % 2], 9, 7)


@thing('planter')
def planter(k, l, w, h):
    k.rbox((0, 0), (l, w), .12, 0, h * .62, '#C9BFA8', .04, solid=False), k.rbox((0, 0), (l + .08, w + .08), .14, h * .54, h * .64, '#B9AE96', .02, solid=False)
    k.box((0, 0, h * .63), (l - .24, w - .24, .05), '#5E4636')
    g = k.r
    for i in range(int(l * 26)):
        x, y = g.uniform(-l / 2 + .2, l / 2 - .2), g.uniform(-w / 2 + .2, w / 2 - .2)
        a, L = g.uniform(0, TAU), g.uniform(.25, .62)
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0) * .035
        o = V(x, y, h * .64)
        A, B, C = o, o + d * L * .35 + [0, 0, L * .8], o + d * L * .8 + [0, 0, L * .75]
        c = ('#5E8A4E', '#4F7A46', '#7FA05C')[i % 3]
        P_ = [tuple(q) for q in (A - s * .5, A + s * .5, B + s, B - s, C)]
        k.add(P_, [(0, 1, 2, 3), (3, 2, 4)], c), k.add(P_, [(3, 2, 1, 0), (4, 2, 3)], c)
        if i % 5 == 0:
            k.ball(tuple(B + [0, 0, .06]), .045, ('#D9573A', '#F2E6CF', '#D9A93A', '#8E5A8A')[(i // 5) % 4], 7, 5)
