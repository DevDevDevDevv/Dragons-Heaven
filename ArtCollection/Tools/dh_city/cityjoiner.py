"""cityjoiner : the Joiner's House, where one buys furniture for a home. The same kit, paints and habits as cityclothes.py, two doors from it.
A chair for a giant sits over the gate. Inside: a bedroom and a sitting room set up in the windows, chairs on pegs, lamps over one's head, the
joiner's bench among his planks, the counter, and a round stand in the light where the game puts the piece one looks at (marks: furniture_desk,
furniture_stand)."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, cabinet, counter, carpet, poster, clock, lamp, plant, case, stool, ledger, till, folded, basket, pot, plate, row, tray, tin
from cityhouses import foot, palm, crates
from citynew import inside, wall, boards, panel, daylight, chair, sofa, pew, lowtable, longtable, shade

CATALOG = {}
RED, CREAM, BLUE = '#A9624A', '#E6D8BC', '#66738A'                         # rugs that have lain in the sun
PLANK = ('wood', 'wood2', '#A07448', '#7E5838', '#B58A58')


def house(w, d, *kinds):
    def f(fn):
        CATALOG[fn.__name__] = dict(fn=fn, w=w, d=d, kinds=kinds, var=0)
        return fn
    return f


# ================================================================== what he makes
def bed(k, o, yaw=0., w=1.6, paint='red', cover='indigo'):
    """head at +y, foot towards -y"""
    with k.push(o, yaw):
        for s in (-1, 1):
            k.box((s * (w / 2 - .04), 0, .30), (.08, 2.0, .16), 'wood')
            for y, h in ((-1.0, .55), (1.0, 1.05)):
                k.lathe([(.05, 0), (.05, h - .1), (.07, h - .06), (.045, h), (.06, h + .05), (.01, h + .09)], 'wood', (s * (w / 2), y, 0), 10)
        k.hull_free([(x, y, z) for y in (.97, 1.03) for x, z in ((-w / 2, .3), (w / 2, .3), (w / 2, .95), (w * .28, 1.18), (-w * .28, 1.18), (-w / 2, .95))], 'wood2', 'paint')
        k.lathe([(.16, 0), (.13, .02), (.01, .03)], 'bronze', (0, .965, .90), 14, (0, -1, 0)), k.box((0, -1.0, .38), (w, .05, .26), 'wood2')
        k.rbox((0, 0), (w - .06, 1.94), .08, .36, .56, 'cream', kind='goods', solid=False), k.rbox((0, -.28), (w + .02, 1.42), .10, .44, .62, paint, kind='goods', solid=False)
        k.box((0, .33, .625), (w + .03, .22, .02), 'cream', 'goods'), k.box((0, -.55, .625), (w + .03, .16, .015), cover, 'goods'), k.box((0, -.80, .625), (w + .03, .07, .015), 'ochre', 'goods')
        for s in (-1, 1):
            k.rbox((s * w * .24, .72), (w * .40, .40), .08, .56, .69, ('cream', cover)[s > 0], kind='goods', solid=False)
        k.block((0, 0, .32), (w, 2.05, .62)), k.block((0, 1.0, .6), (w, .1, 1.1))


def wardrobe(k, o, yaw=0., paint='teal', w=1.3, h=2.1):
    with k.push(o, yaw):
        k.box((0, 0, h / 2 + .06), (w, .58, h - .1), 'wood', solid=True), k.box((0, 0, h + .06), (w + .12, .68, .09), 'wood'), k.box((0, 0, .06), (w + .05, .62, .12), 'wood')
        k.half_moon(0, h + .1, w * .32, .26, -.30, -.22, 'wood2')
        for s in (-1, 1):
            k.box((s * w * .24, -.30, h / 2 + .08), (w * .44, .03, h - .34), paint), k.box((s * w * .24, -.32, h * .70), (w * .31, .02, h * .34), 'cream', 'goods'), k.box((s * w * .24, -.32, h * .29), (w * .31, .02, h * .26), 'wood2'), k.ball((s * .05, -.34, h * .5), .024, 'bronze', 8, 5)
            k.lathe([(.09, 0), (.02, .02)], 'red', (s * w * .24, -.33, h * .70), 12, (0, -1, 0), 'goods')


def nightstand(k, o, yaw=0., paint='red'):
    with k.push(o, yaw):
        k.box((0, 0, .27), (.44, .40, .50), 'wood', solid=True), k.box((0, 0, .54), (.50, .46, .04), 'wood2')
        for z in (.18, .39):
            k.box((0, -.205, z), (.37, .02, .17), paint), k.ball((0, -.225, z), .018, 'bronze', 7, 5)
        bedlamp(k, (0, 0, .56))


def bedlamp(k, o, paint='ochre'):
    x, y, z = o
    k.lathe([(.08, 0), (.05, .03), (.03, .08), (.055, .14), (.02, .20), (.015, .28)], 'bronze', o, 12), k.lathe([(.15, .24), (.09, .42)], paint, o, 14, kind='goods', cap=False), k.ball((x, y, z + .32), .05, 'lamp', 10, 6, 'lamp')


def standlamp(k, o, paint='red', h=1.7):
    x, y, z = o
    k.lathe([(.17, 0), (.14, .03), (.03, .06), (.02, .5), (.035, .55), (.018, .6), (.018, h - .2)], 'bronze', o, 12), k.lathe([(.27, h - .32), (.24, h - .28), (.13, h)], paint, o, 16, kind='goods', cap=False), k.lathe([(.25, h - .30), (.01, h - .30)], 'lamp', o, 14, kind='lamp', cap=False), k.block((x, y, z + h / 2), (.3, .3, h))


def screen(k, o, yaw=0., P=('teal', 'cream', 'red'), h=1.75):
    """a folding screen of three leaves"""
    with k.push(o, yaw):
        for i, (x, a) in enumerate(((-.62, 24), (0, -24), (.62, 24))):
            with k.push((x, 0, 0), a):
                k.box((0, 0, h / 2 + .05), (.64, .03, h - .1), P[i], 'goods')
                for s in (-1, 1):
                    k.box((s * .33, 0, h / 2), (.045, .045, h), 'wood'), k.box((0, 0, h / 2 + s * (h / 2 - .06)), (.64, .045, .06), 'wood')
                k.lathe([(.17, 0), (.15, .012), (.01, .014)], ('ochre', 'red', 'ochre')[i], (0, -.016, h * .66), 18, (0, -1, 0), 'goods')
        k.block((0, 0, h / 2), (1.9, .4, h))


def armchair(k, o, yaw=0., paint='ochre'):
    sofa(k, o, yaw, 1.05, paint, 'red')


def planks(k, x, y, z, L, n, tilt=0.):
    """boards standing against a wall at y, leaning"""
    for i in range(n):
        w, h = k.r.uniform(.16, .30), L * k.r.uniform(.82, 1.)
        k.box((x, y - .22 - .02 * (i % 3), z + h / 2), (w, .035, h), PLANK[int(k.r.integers(5))], R=rot(0, 0, -4 - k.r.random() * 2)), k.box((x, y - .235 - .02 * (i % 3), z + h * .93), (w * .98, .037, .05), ('red', 'teal', 'cream')[i % 3], R=rot(0, 0, -4)) if i % 4 == 0 else None
        x += w + .02
    return x


def plane(k, o, yaw=0.):
    with k.push(o, yaw):
        k.box((0, 0, .035), (.07, .30, .06), 'wood2'), k.box((0, .02, .09), (.05, .025, .10), 'steel', R=rot(0, 0, 30)), k.box((0, .10, .09), (.03, .05, .08), 'red'), k.ball((0, -.10, .08), .026, 'wood', 8, 5)


def saw(k, c, s=1., paint='red'):
    """hangs on a wall that faces -y"""
    x, y, z = c
    k.hull_free([(x + a * s, y - t, z + b * s) for t in (.01, .02) for a, b in ((-.07, -.05), (-.07, .06), (.55, .03), (.55, -.02))], 'steel', 'metal'), k.box((x - .13 * s, y - .02, z), (.12 * s, .035, .15 * s), paint), k.box((x - .13 * s, y - .02, z), (.05 * s, .04, .07 * s), 'soot')


def clamp(k, c, h=.6):
    x, y, z = c
    k.box((x, y - .03, z), (.025, .03, h), 'steel'), k.box((x, y - .09, z + h / 2 - .04), (.03, .15, .04), 'red'), k.box((x, y - .09, z - h / 4), (.03, .15, .04), 'red'), k.cyl((x, y - .14, z - h / 2), (x, y - .14, z - h / 4 + .12), .012, 'bronze', n=6), k.cyl((x - .05, y - .14, z - h / 2), (x + .05, y - .14, z - h / 2), .012, 'wood', n=5)


def workbench(k, o, yaw=0., w=2.6):
    with k.push(o, yaw):
        k.box((0, 0, .84), (w, .80, .12), 'wood2', solid=True), k.box((0, 0, .24), (w - .5, .62, .06), 'wood')
        for s in (-1, 1):
            for y in (-.30, .30):
                k.box((s * (w / 2 - .18), y, .40), (.13, .13, .78), 'wood')
        k.block((0, 0, .42), (w, .8, .84))
        k.box((-w / 2 - .06, -.2, .80), (.09, .34, .20), 'wood'), k.cyl((-w / 2 - .30, -.2, .78), (-w / 2, -.2, .78), .025, 'steel', n=8), k.cyl((-w / 2 - .27, -.2, .64), (-w / 2 - .27, -.2, .92), .014, 'wood', n=6)
        k.box((.15, .02, .925), (1.5, .24, .04), 'wood'), plane(k, (.55, .02, .945), 90), k.box((-.75, .16, .92), (.30, .06, .03), 'red'), k.box((-.95, -.18, .915), (.035, .28, .02), 'steel'), k.box((-.85, -.30, .915), (.24, .035, .02), 'wood')
        for i in range(14):                                                 # shavings, on the bench and under it
            a, r_, low = k.r.uniform(0, TAU), k.r.uniform(.1, .9), i % 3 > 0
            k.ring((.55 + math.cos(a) * r_ * (1 if low else .5), (-.65 if low else 0) + math.sin(a) * r_ * .32, .035 if low else .93), .028, .007, ('ochre', '#D9B684', 'cream')[i % 3], (math.cos(a), math.sin(a), .3), 8, 4, 'goods')
        tin(k, (-1.05, .26, .90), .06, .13, 'teal'), [k.cyl((-1.05 + .02 * q, .26, .95), (-1.05 + .05 * q, .26 + .02 * q, 1.2), .009, 'wood', n=5) for q in (-1, 0, 1)]


def bandsaw(k, o, yaw=0.):
    with k.push(o, yaw):
        k.box((0, 0, .36), (.62, .52, .72), 'green', solid=True), k.box((.26, .05, 1.35), (.16, .24, 1.4), 'green'), k.box((0, 0, .98), (.80, .70, .06), 'steel'), k.block((0, 0, 1.1), (.7, .6, 2.2))
        for z in (.62, 1.95):
            k.lathe([(.34, 0), (.34, .10), (.28, .12), (.05, .12)], 'red', (-.02, -.02, z), 20, (0, -1, 0)), k.lathe([(.10, .12), (.01, .15)], 'bronze', (-.02, -.02, z), 12, (0, -1, 0))
        k.box((-.34, -.08, 1.3), (.02, .02, 1.2), 'steel'), k.box((0, .04, 2.05), (.75, .16, .5), 'green')


def pegs(k, x0, x1, z, n, paint='wood'):
    """chairs on a rail of pegs, on a wall that faces -y at y = 0"""
    k.box(((x0 + x1) / 2, -.03, z), (x1 - x0, .06, .14), paint)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        for s in (-.12, .12):
            k.cyl((x + s, -.04, z), (x + s, -.18, z + .03), .016, 'bronze', n=6)
        p = ('red', 'teal', 'ochre', 'indigo', 'green')[i % 5]
        with k.push((x, -.24, z - .60)):                                     # hung by its back, the seat to the room
            for s in (-.2, .2):
                k.box((s, 0, .28), (.045, .045, .94), 'wood'), k.box((s, -.40, -.0), (.045, .045, .42), 'wood')
            k.box((0, -.20, .22), (.46, .46, .05), 'wood'), k.box((0, -.20, .25), (.42, .42, .04), p, 'goods'), k.box((0, -.03, .60), (.40, .03, .22), p, 'goods'), k.box((0, -.03, .42), (.40, .025, .04), 'wood')


def _lamps(k, x, y, z, room, j, i):
    p = ('ochre', 'red', 'teal', 'cream', 'rose')[(i * 2 + j) % 5]
    if j % 2 == 0:
        bedlamp(k, (x, y, z), p)
    else:
        rooms.pot(k, (x, y, z), min(room / 3.2, .15), rooms.pick(k, rooms.CLAY), int(k.r.integers(5)), 'cream')


def _home(k, x, y, z, room, j, i):
    """what goes with a house: cushions, bowls, boxes, a clock"""
    q = (i + 2 * j) % 4
    if q == 0:
        k.rbox((x, y), (.34, .30), .07, z, z + .13, rooms.pick(k, rooms.CLOTH), kind='goods', solid=False), k.rbox((x, y), (.32, .28), .07, z + .13, z + .25, rooms.pick(k, rooms.CLOTH), kind='goods', solid=False)
    elif q == 1:
        rooms.pot(k, (x, y, z), min(room / 3.4, .15), rooms.pick(k, rooms.CLAY), int(k.r.integers(5)), 'cream')
    elif q == 2:
        k.box((x, y, z + .10), (.32, .24, .20), ('teal', 'red', 'indigo')[j % 3]), k.box((x, y, z + .21), (.34, .26, .03), 'wood2'), k.ball((x, y - .14, z + .13), .018, 'bronze', 7, 5)
    else:
        folded(k, (x, y, z), .34, .28, 4, [rooms.CLOTH[(i + q_) % 7] for q_ in range(4)])


def great_chair(k, o, s):
    """over the gate, for whoever comes by who is as tall as the houses; faces -y"""
    with k.push(o):
        for x in (-1, 1):
            k.lathe([(.20 * s, 0), (.13 * s, .10 * s), (.10 * s, .9 * s), (.14 * s, 1.0 * s), (.12 * s, 2.0 * s)], 'wood', (x * .95 * s, -.95 * s, 0), 12)
            k.lathe([(.17 * s, 0), (.12 * s, 2.1 * s), (.11 * s, 4.7 * s), (.18 * s, 4.8 * s), (.20 * s, 5.0 * s), (.03 * s, 5.2 * s)], 'wood', (x * .95 * s, .95 * s, 0), 12)
            k.box((x * .95 * s, 0, .75 * s), (.12 * s, 1.9 * s, .16 * s), 'wood2')
        k.box((0, -.95 * s, .95 * s), (1.9 * s, .12 * s, .16 * s), 'wood2'), k.box((0, .95 * s, 1.0 * s), (1.9 * s, .12 * s, .16 * s), 'wood2')
        k.rbox((0, 0), (2.35 * s, 2.35 * s), .15 * s, 1.95 * s, 2.20 * s, 'wood', solid=False), k.rbox((0, -.03 * s), (2.12 * s, 2.05 * s), .30 * s, 2.18 * s, 2.48 * s, 'red', .08 * s, kind='goods', solid=False)
        k.hull_free([(x * s, y * s, z * s) for y in (.88, 1.06) for x, z in ((-1.0, 3.95), (1.0, 3.95), (1.0, 4.55), (.55, 4.95), (-.55, 4.95), (-1.0, 4.55))], 'wood2', 'paint')
        k.box((0, .97 * s, 3.0 * s), (1.9 * s, .12 * s, .20 * s), 'wood2')
        for x in (-.5, 0, .5):
            k.lathe([(.09 * s, 3.05 * s), (.15 * s, 3.4 * s), (.08 * s, 3.55 * s), (.12 * s, 3.95 * s)], ('teal', 'ochre', 'teal')[int(x * 2 + 1)], (x * s, .97 * s, 0), 10)
        k.lathe([(.34 * s, 0), (.30 * s, .06 * s), (.02 * s, .08 * s)], 'ochre', (0, .88 * s, 4.45 * s), 20, (0, -1, 0)), k.lathe([(.15 * s, .06 * s), (.02 * s, .12 * s)], 'red', (0, .88 * s, 4.45 * s), 16, (0, -1, 0))


# ================================================================== the house
@house(24, 20, 'furniture')
def joiner(k, v):
    F, X, Y0, Y1, H = .30, 9.6, -5.6, 8.0, 4.7
    foot(k, 23.4, 19.2, 2.0, F)
    with k.push((0, Y0, 0)):                                                 # the front: a gate between two windows, each a room of a home
        wall(k, 2 * X, H, .6, [(0, 3.4, 3.6), (-5.7, 5.4, 3.5, .75), (5.7, 5.4, 3.5, .75)], 'wall', F - .3)
        for s in (-1, 1):
            with k.push((s * 5.7, 0, 0)):
                for q in (-1, 1):
                    k.box((q * 2.76, .22, 2.12), (.22, .88, 2.9), 'wood')
                for q in (-.92, .92):
                    k.box((q, .25, 2.12), (.09, .16, 2.75), 'wood')
                k.box((0, .22, 3.58), (5.9, .92, .24), 'wood'), k.box((0, .02, .70), (6.1, .92, .14), 'trim'), k.box((0, .25, 2.90), (5.4, .10, .08), 'wood'), k.block((0, .25, 2.1), (5.4, .16, 2.8))
                for i in range(6):                                           # small panes over the crossbar, some of them coloured
                    k.box((-2.28 + .91 * i, .25, 3.20), (.84, .03, .50), ('ochre', 'teal', 'cream', 'rose', 'ochre', 'teal')[i if s < 0 else 5 - i], 'lamp')
                for i in range(5):                                           # turned posts below the sill
                    k.lathe([(.05, .05), (.10, .16), (.05, .28), (.10, .42), (.06, .60)], 'wood2', (-2.2 + 1.1 * i, -.10, F - .25), 10)
                k.awning(0, 4.30, 6.2, 1.7)
            # the posts of the gate: legs of a table, turned
            k.box((s * 1.88, .10, 1.95), (.36, .94, 3.9), 'trim')
            k.lathe([(.34, F), (.34, .62), (.20, .74), (.32, 1.05), (.36, 1.45), (.24, 1.85), (.30, 1.98), (.20, 2.12), (.17, 3.2), (.30, 3.45), (.34, 3.9)], ('red', 'red')[0], (s * 2.52, -.36, 0), 16), k.drum((s * 2.52, -.36), .28, F, 3.9)
            [k.ring((s * 2.52, -.36, q), r, .03, 'ochre', n=18, m=5) for q, r in ((.66, .29), (1.92, .29), (3.36, .25))]
            k.box((s * X, .25, (H + .2) / 2), (1.0, 1.1, H + .2), 'wall3', solid=True), k.box((s * X, .25, H + .32), (1.25, 1.35, .28), 'trim')
        k.box((0, .10, 3.78), (4.2, .98, .36), 'trim'), k.board((0, -.38, 4.36), 5.0, .78, (0, 0, 4, 1))
        for s in (-1, 1):                                                    # leaves of the gate, folded back
            with k.push((s * 1.66, .62, F), s * 8):
                k.box((s * -.05, .72, 1.62), (.10, 1.44, 3.2), 'teal'), k.block((s * -.05, .72, 1.62), (.14, 1.44, 3.24)), [k.box((s * -.05, .72, q), (.15, 1.40, .10), 'wood') for q in (.3, 1.3, 2.9)], k.box((s * -.05, .72, 2.1), (.13, .9, 1.1), 'glass', 'glass')
    for yaw in (90, -90):
        with k.push((0, (Y0 + Y1) / 2, 0), yaw):
            with k.push((0, -X, 0)):
                wall(k, Y1 - Y0 - .2, H, .6, (), 'wall2', F - .3)
                for x in (-4.4, 0, 4.4):
                    k.window(x, 2.75, 1.5, 1.9, 2)
                for x in (-6.4, -2.2, 2.2, 6.4):                             # timber posts stand out of the plaster
                    k.box((x, -.06, H / 2), (.26, .20, H), 'wood')
                k.box((0, -.06, H - .16), (Y1 - Y0, .22, .28), 'wood')
    with k.push((0, Y1, 0), 180):
        wall(k, 2 * X, H, .6, (), 'wall2', F - .3)
        for x in (-7, -3.6, 3.6, 7):
            k.window(x, 2.9, 1.3, 1.5, 0)
        k.door(0, 1.8, 2.5, 0, 'green')
        for i in range(3):                                                   # timber laid up to season
            for j in range(4 - i):
                k.box((-6.2 + .0 * j, -.42, F + .12 + .16 * (i * 1.2 + j * .0) + .0), (3.4, .60, .10), PLANK[(i + j) % 5]) if j == 0 else None
        k.block((-6.2, -.42, F + .3), (3.4, .6, .6)), case(k, (3.4, -.6, F), 1.1, .8, .8, 'wood2'), case(k, (4.6, -.6, F), .8, .7, .6, 'teal')
    # the roof: one great barrel of painted boards, ribs over it, the gable half a wheel of coloured glass
    k.box((0, (Y0 + Y1) / 2, H + .14), (2 * X + .2, Y1 - Y0 + .2, .28), 'trim', solid=True)
    k.vault(-X - .1, X + .1, Y0 + .2, Y1 - .2, H + .26, 4.6, 'green', 14, ends='wall', solid=True)
    th = np.linspace(0, PI, 15)
    for y in np.linspace(Y0 + .5, Y1 - .5, 5):
        k.tube([(-(X + .16) * math.cos(a), y, H + .26 + 4.66 * math.sin(a)) for a in th], .13, 'wood', 6, joint=False)
    for yaw, y in ((0, Y0 + .45), (180, Y1 - .45)):                          # each gable has half a wheel of coloured glass
        with k.push((0, y, H + .9), yaw):
            k.half_moon(0, 0, 3.5, 3.0, -.22, .1, 'trim', None, 21), k.half_moon(0, .12, 3.15, 2.68, -.28, .1, 'glass', 'glass', 21)
            for i in range(9):
                a = PI * (i + .5) / 9
                P_ = lambda r, q: (r * math.cos(q), -.32, .12 + r * .85 * math.sin(q))
                k.hull_free([(x_, y_ + t, z_) for t in (0, .05) for x_, y_, z_ in (P_(1.35, a - .13), P_(1.35, a + .13), P_(2.95, a + .14), P_(2.95, a - .14))], ('ochre', 'rose', 'teal')[i % 3], 'lamp')
            k.half_moon(0, .12, 1.1, .95, -.36, -.2, 'red', None, 15), k.box((0, -.28, .06), (7.2, .22, .16), 'wood')
    for s in (-1, 1):                                                        # lights in the roof
        for y in (-1.6, 2.4, 5.6):
            a = PI / 2 - s * .62
            with k.push((math.cos(a) * (X + .1), y, H + .26 + 4.6 * math.sin(a)), 0):
                k.box((0, 0, 0), (1.5, 1.3, .34), 'wood2', R=rot(0, 27 * s, 0)), k.box((s * .06, 0, .10), (1.2, 1.02, .22), 'glass', 'glass', R=rot(0, 27 * s, 0))
    # over the gate: a stout balcony, and the chair on it
    R = H + .42
    for s in (-1, 1):
        k.hull_free([(s * 2.3 + a, y, z) for a in (-.16, .16) for y, z in ((Y0 + .1, H - .2), (Y0 + .1, R), (Y0 - 1.5, R), (Y0 - 1.5, R - .3))], 'wood', 'paint')
    k.rbox((0, Y0 + .55), (6.4, 5.0), .5, R, R + .36, 'wall3', solid=True), k.rbox((0, Y0 + .55), (6.8, 5.4), .6, R + .30, R + .52, 'trim')
    great_chair(k, (0, Y0 + .75, R + .52), 1.42), k.block((0, Y0 + .75, R + 3.6), (3.2, 3.2, 6.4))
    for s in (-1, 1):
        k.pod((s * 2.75, Y0 - 1.3, R + 1.2), .26), k.cyl((s * 2.75, Y0 - 1.3, R + .5), (s * 2.75, Y0 - 1.3, R + .95), .05, 'charcoal', n=6)
    k.lathe([(.44, 0), (.44, 1.2), (.60, 1.25), (.60, 1.5), (.30, 1.55)], 'wall3', (6.3, 5.6, H + 3.4), 14), k.lathe([(.5, 0), (.05, .5)], 'rust', (6.3, 5.6, H + 5.2), 12), [k.cyl((6.3 + math.cos(a) * .35, 5.6 + math.sin(a) * .35, H + 4.9), (6.3 + math.cos(a) * .35, 5.6 + math.sin(a) * .35, H + 5.25), .03, 'charcoal', n=5) for a in (0, 2, 4)]
    # before the house
    k.stairs((0, -10.0, 0), 0, 6.0, F, .60)
    for s in (-1, 1):
        k.cyl((s * 10.3, -8.6, F), (s * 10.3, -8.6, 4.5), .07, 'wood', n=8), k.lathe([(.22, 0), (.22, .12), (.09, .2)], 'wall3', (s * 10.3, -8.6, F), 12), k.pod((s * 10.3, -8.6, 4.8), .22), k.drum((s * 10.3, -8.6), .10, F, 4.5)
        plant(k, (s * 8.9, -8.2, F), 2.3, ('ochre', 'teal')[s > 0]), k.block((s * 8.9, -8.2, F + .3), (.8, .8, .7))
    # some of it stands out on the step: two chairs at a table, a rocking bench, a barrow of legs to be turned
    lowtable(k, (-6.2, -7.9, F), .5, 'red'), chair(k, (-7.1, -7.9, F), 90, 'ochre'), chair(k, (-5.3, -7.9, F), -90, 'teal'), rooms.teapot(k, (-6.2, -7.9, F + .43), .10, 'bronze')
    with k.push((6.2, -8.0, F)):
        pew(k, (0, 0, 0), 0, 2.4, 'ochre', True), k.box((.6, .02, .53), (.42, .36, .12), 'red', 'goods')
    joiner_inside(k, F, X - .6, Y0 + .6, Y1 - .6, H)


def joiner_inside(k, f, X, Y0, Y1, H):
    """the room: x -X to X, the street at Y0 (-5.0), the back wall at Y1 (7.4); ceiling at H"""
    k.floor(-X, X, Y0 - 5.0, Y1, f)
    with inside(k):
        boards(k, -X, X, Y0 - .5, Y1, f, ('wood2', '#94693F', '#A07448'))
        with k.push((0, Y1, 0)):
            panel(k, 2 * X, f, 1.2, 'green')
        for yaw in (90, -90):
            with k.push((0, (Y0 + Y1) / 2, 0), yaw):
                with k.push((0, X, 0)):
                    panel(k, Y1 - Y0, f, 1.2, 'green')
                    for x in ((-4.4,) if yaw > 0 else (-4.4, 0, 4.4)):
                        daylight(k, x, 2.85, 1.3, 1.5)
        ys = np.linspace(Y0 + .4, Y1 - .3, 6)
        for y in ys:                                                         # beams with braces at the walls
            k.box((0, y, H - .16), (2 * X, .24, .30), 'wood')
            for s in (-1, 1):
                k.hull_free([(s * x, y + a, z) for a in (-.09, .09) for x, z in ((X, H - .3), (X, H - 1.1), (X - .12, H - 1.1), (X - 1.0, H - .3))], 'wood', 'paint')
        # ---- the left window: a bedroom
        with k.push((-5.8, -2.9, f)):
            carpet(k, (0, -.1, -.008), 3.4, 2.7, (BLUE, CREAM, RED), flat=True)
            bed(k, (.0, .15, .01), -90, 1.6, 'red', 'indigo'), nightstand(k, (-1.0, 1.32, .01), -90 + 180, 'teal')
            wardrobe(k, (-2.75, -1.1, 0), 90, 'teal'), basket(k, (1.75, -1.15, 0), .24, .26, fill='ochre'), screen(k, (.75, 1.72, 0), 0)
            k.light((0, 0, 2.6), 5.5, 105)
        # ---- the right window: a sitting room
        with k.push((5.8, -2.9, f)):
            carpet(k, (0, 0, -.008), 3.6, 2.8, (RED, CREAM, BLUE), flat=True)
            sofa(k, (.35, 1.05, .01), 0, 2.2, 'teal', 'ochre'), lowtable(k, (.2, -.15, .01), .48, 'wood2'), armchair(k, (2.0, -.35, .01), 74, 'ochre'), armchair(k, (-1.45, -.35, .01), -74, 'rose')
            rooms.teapot(k, (.2, -.15, .44), .10, 'red'), standlamp(k, (-1.25, 1.2, 0), 'red'), plant(k, (2.35, 1.3, 0), 1.5, 'indigo'), k.block((2.35, 1.3, .3), (.5, .5, .6))
            k.light((0, 0, 2.6), 5.5, 105)
        # ---- the stand, in the light on the left: a low round floor of its own with a plain wall behind it, so that only the piece is looked at
        S = (-X + 2.45, 3.35)
        with k.push((-X, S[1], f), 90):
            k.box((0, -.05, 1.75), (4.6, .10, 3.0), 'cream', 'goods'), k.box((0, -.08, .32), (4.6, .08, .12), 'wood'), k.box((0, -.08, 3.30), (4.9, .16, .14), 'wood')
            for s in (-1, 1):
                k.box((s * 2.34, -.07, 1.62), (.14, .14, 3.2), 'wood')
            k.lathe([(1.12, 0), (1.12, .02), (1.02, .02)], 'ochre', (0, -.10, 1.75), 32, (0, -1, 0), 'goods', cap=False), k.lathe([(.98, 0), (.01, 0)], 'rose', (0, -.105, 1.75), 32, (0, -1, 0), 'goods', cap=False)      # a painted sun
        k.lathe([(1.95, 0), (1.95, .12), (1.88, .15)], 'wood', (*S, f), 32), k.lathe([(1.86, .152), (.01, .152)], '#B58A58', (*S, f), 32, cap=False), k.ring((*S, f + .07), 1.96, .02, 'bronze', n=34, m=5), k.drum(S, 1.90, f, f + .152)
        k.mark('furniture_stand', (*S, f + .155), 90)
        k.light((S[0] + 1.6, S[1], 2.9), 5.5, 165)
        for s in (-1, 1):                                                    # two workshop lamps turned on it
            shade(k, (S[0] + .9, S[1] + s * 1.5, H - .3), .24, .75, 'red')
        # ---- the back wall: chairs on their pegs on the left, lamps and what goes with a house behind the counter
        with k.push((0, Y1, f)):
            pegs(k, -8.8, -1.5, 2.72, 7), pegs(k, -8.8, -1.5, 1.55, 7), k.block((-5.15, -.35, 1.2), (7.2, .62, 2.4))
            shelves(k, .4, 6.4, -.02, 0, 2.7, 5, lambda k_, a, b, y, z, room, j: (row(_lamps, .40, .05) if j in (2, 3) else row(_home, .44, .05))(k_, a, b, y, z, room, j), .48)
            clock(k, (-.55, -.03, 3.0), .30)
        with k.push((3.4, 4.5, f)):
            zc = counter(k, 0, 0, 4.6, 0, 'green', 'trim', .72)
            till(k, (-1.85, .04, zc)), ledger(k, (-.8, .04, zc), 180), bedlamp(k, (1.95, .1, zc), 'red'), k.box((.55, .02, zc + .010), (.90, .50, .018), 'paper'), k.cyl((.25, -.10, zc + .03), (.80, .02, zc + .03), .010, 'red', n=5), k.box((.95, .14, zc + .02), (.035, .30, .015), 'wood')
            chair_s = .32                                                    # a chair as big as a hand: the pattern he works from
            with k.push((1.42, .02, zc)):
                for a in (-1, 1):
                    for b in (-1, 1):
                        k.box((a * .07, b * .07, .08 if b < 0 else .17), (.018, .018, .16 if b < 0 else .34), 'wood')
                k.box((0, 0, .165), (.17, .17, .02), 'red', 'goods'), k.box((0, .07, .28), (.14, .015, .08), 'red', 'goods')
            k.mark('furniture_desk', (-.3, -1.15, 0), 180), k.post('sell', (-.3, .95, 0), 0, 'merchant', 'jars', 'desk'), k.post('buy', (1.7, -1.2, 0), 180, 'customer', '', 'desk', True)
            for x in (-1.5, 1.5):
                lamp(k, x, 0, H - f - .3, 1.35, .17)
            k.light((0, -.2, 2.8), 6.5, 130)
        # ---- the right side: the joiner's own corner
        with k.push((X, 0, f), -90):
            planks(k, -7.2, 0, 0, 3.0, 7), k.block((-6.3, -.25, 1.5), (2.0, .4, 3.0))
            k.box((-2.3, -.04, 2.15), (3.0, .05, 1.25), 'wood2'), k.box((-2.3, -.05, 2.82), (3.1, .09, .08), 'wood')
            for i in range(4):
                saw(k, (-3.45 + .06 * i, -.07, 2.62 - .26 * i), 1.0 + .12 * (i % 2), ('red', 'teal', 'ochre', 'red')[i])
            for i in range(5):
                clamp(k, (-2.15 + .28 * i, -.05, 2.25), .55 + .08 * (i % 3))
        workbench(k, (X - 1.0, 2.3, f), -90), bandsaw(k, (X - .7, 4.75, f), -90)
        with k.push((X - 2.35, 3.3, f), 25):                                 # a chair that is not one yet: no seat, clamps across it
            for x in (-.2, .2):
                k.box((x, -.19, .22), (.045, .045, .44), '#D9B684'), k.box((x, .20, .47), (.045, .045, .94), '#D9B684')
            for z in (.40, .15):
                k.box((0, -.19, z), (.40, .035, .05), '#D9B684'), k.box((0, .20, z), (.40, .035, .05), '#D9B684'), [k.box((x, 0, z), (.035, .38, .05), '#D9B684') for x in (-.2, .2)]
            k.box((0, -.24, .40), (.62, .03, .03), 'steel'), [k.box((s * .27, -.24, .40), (.04, .10, .10), 'red') for s in (-1, 1)], k.block((0, 0, .45), (.5, .5, .9))
        k.post('work', (X - 1.85, 2.3, f), 90, 'worker', '', 'bench', False)
        crates(k, (X - 1.2, .2, f), 3)
        # ---- a table laid for four, on the way to the counter
        with k.push((5.6, .75, f), 90):
            longtable(k, (0, 0, 0), 0, 2.0, .9, 'wood2')
            for i, (x, y, a) in enumerate(((-.5, .78, 0), (.5, .78, 0), (-.5, -.78, 180), (.5, -.78, 180))):
                chair(k, (x, y, 0), a, ('red', 'ochre', 'teal', 'red')[i])
        # ---- lamps for sale, over the middle, and a rug on the way to the counter
        carpet(k, (0, -.4, f - .008), 2.2, 5.6, (RED, CREAM, BLUE), flat=True)
        for i, (x, y) in enumerate(((-1.7, -2.7), (1.7, -2.7), (-1.9, -.2), (1.9, -.2), (0, -1.5), (0, 1.3))):
            h_ = (1.15, 1.3, 1.45, 1.2, .95, 1.1)[i]
            if i % 3 == 0:
                k.cyl((x, y, H - .3), (x, y, H - h_), .012, 'charcoal', n=4), k.ball((x, y, H - h_ - .2), .26, 'lamp', 16, 10, 'lamp', .82), [k.ring((x, y, H - h_ - .2 + q), r, .014, 'wood', n=18, m=5) for q, r in ((0, .265), (.12, .22), (-.12, .22))]
            elif i % 3 == 1:
                shade(k, (x, y, H - .3), .32, h_ - .45, ('teal', 'ochre')[i // 3])
            else:
                lamp(k, x, y, H - .3, h_ - .3, .19)
        k.light((0, -1.0, 3.2), 9.0, 200), k.light((X - 2.0, 2.6, 2.9), 5.5, 95), k.light((-3.4, 6.2, 3.2), 5.5, 80)
        # ---- people who look
        k.post('look', (-3.1, -1.5, f), 60, '', '', None, True), k.post('look', (3.0, -1.7, f), -60, '', '', None, True), k.post('look', (-2.2, 5.9, f), 0, '', '', None, True)
    k.way((0, -11.8), (0, -8.4), (0, -4.6), (0, -1.0), (1.2, 2.7), wide=.5), k.way((1.2, 2.7), (3.1, 3.1), wide=.35), k.way((0, -1.0), (-2.6, .9), wide=.4)
