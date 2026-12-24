"""furniture : every piece that can be put up in a home. One mesh a piece, drawn round its own origin: on the floor under its middle, its front to -y
(its back can stand at a wall). Things for a wall hang on y = 0 and look to -y; things for a ceiling hang down from z = 0.
What is said about a piece here (name, price, what it is good for) and what is measured on it goes to Content/DragonsHeaven/Data/furniture.json:
make_homes.py writes it."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, FILL, row, cabinet, carpet, poster, clock, plant, curtain, pot, plate, case, barrel, ledger, teapot, tools, gauge, gear, helmet, basket, folded, tin, bottles, oilcan, bolt
import citynew as N
from citynew import BRICK, SLATE, CREAM, SAGE, STRAW, inside

PIECES = {}


def piece(id_, name, text, kind, price, on='Floor', front=0., top=0., use='None', start=False, lamp=None):
    def f(fn):
        PIECES[id_] = dict(fn=fn, name=name, text=text, kind=kind, price=price, on=on, front=front, top=top, use=use, start=start, lamp=lamp)
        return fn
    return f


def both(k, P, paint, kind):
    """a leaf or a stretch of cloth seen from both sides: two pieces, since a closed one would be turned outside out"""
    k.add(P, [(0, 1, 2, 3)], paint, kind), k.add(P, [(3, 2, 1, 0)], paint, kind)


def legs(k, w, d, h, paint='wood', t=.06, inset=.05):
    for a in (-1, 1):
        for b in (-1, 1):
            k.box((a * (w / 2 - inset), b * (d / 2 - inset), h / 2), (t, t, h), paint)


def pillow(k, c, w, d, paint, yaw=0., h=.13):
    """soft: thick in the middle, thin at its seams"""
    n, m = 8, 6
    with k.push(c, yaw):
        P, F = [], []
        for s in (1, -1):
            for i in range(n + 1):
                for j in range(m + 1):
                    u, v = -1 + 2 * i / n, -1 + 2 * j / m
                    e = (max(0, 1 - abs(u) ** 3.2) * max(0, 1 - abs(v) ** 3.2)) ** .55
                    pull = 1 - .06 * (1 - abs(abs(u) - abs(v)))
                    P.append((u * w / 2 * pull, v * d / 2 * pull, h / 2 + s * h / 2 * e))
        for s in (0, 1):
            o = s * (n + 1) * (m + 1)
            for i in range(n):
                for j in range(m):
                    q = (o + i * (m + 1) + j, o + (i + 1) * (m + 1) + j, o + (i + 1) * (m + 1) + j + 1, o + i * (m + 1) + j + 1)
                    F.append(q if s == 0 else q[::-1])
        k.add(P, F, paint, 'goods')


def quilt(k, x0, x1, y0, y1, z, paint, band, hang=.16, t=.05):
    """a blanket over a mattress, falling over both sides and the foot; its folds are drawn, not simulated"""
    n, m = 14, 10
    P, r = [], k.r.uniform(0, 6)
    for i in range(n + 1):
        for j in range(m + 1):
            u, v = i / n, j / m
            x, y = x0 - hang + (x1 - x0 + 2 * hang) * u, y0 - hang + (y1 - y0 + hang) * v
            over = max(x0 - x, x - x1, y0 - y, 0.)
            X, Y = min(max(x, x0 - .025), x1 + .025), max(y, y0 - .025)
            q = z + t + .012 * math.sin(x * 9 + r) * math.sin(y * 7 + r) - (over * 1.05 + .01 if over > 0 else 0)
            out = .012 * math.sin((x + y) * 17 + r) if over > 0 else 0
            P.append((X + (out if x > x1 else -out if x < x0 else 0), Y - (abs(out) if y < y0 else 0), q))
    for i in range(n):
        for j in range(m):
            q = (i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1)
            c = band if j in (m - 1, m - 2) or j == 2 else paint
            both(k, [P[e] for e in q], c, 'goods')


def lie(k, p, h):
    """somebody can lie here: p is the floor under the hips, the head is to +y"""
    k.seat(p, 0, h, 2)


# ================================================================== beds and the bedroom
def bed(k, w, paint, band, head, L=2.05, h=.42):
    k.box((0, 0, .24), (w, L, .12), 'wood'), legs(k, w, L, .20, 'wood', .09)
    k.box((0, .02, .36), (w - .06, L - .08, .16), 'cream', 'goods')
    for s in (-1, 1):
        k.box((s * (w / 2 - .02), 0, .30), (.05, L + .014, .14), 'wood2')
    head(k)
    quilt(k, -w / 2 + .03, w / 2 - .03, -L / 2 + .04, L / 2 - .50, h, paint, band)
    k.block((0, 0, h / 2), (w, L, h))


@piece('FurBedLow', 'Low bed', 'A plain frame, a wool blanket. Sleeps one, and asks for little.', 'Beds', 90, use='Bed', front=70)
def bed_low(k):
    def head(k):
        k.box((0, 1.00, .46), (1.0, .05, .44), 'wood2'), k.cyl((-.5, 1.0, .70), (.5, 1.0, .70), .035, 'wood', n=8)
    bed(k, 1.0, SLATE, CREAM, head), pillow(k, (0, .74, .44), .66, .40, 'cream')
    lie(k, (0, 0, 0), .49)


@piece('FurBedWide', 'Wide bed', 'Room for two, a carved head and three pillows.', 'Beds', 210, use='Bed', front=70)
def bed_wide(k):
    def head(k):
        k.box((0, 1.0, .58), (1.7, .06, .66), 'wood2')
        k.half_moon(0, .90, .85, .26, .97, 1.03, 'wood2'), k.half_moon(0, .93, .60, .16, .955, .97, 'teal')
        for s in (-1, 1):
            k.box((s * .85, 1.0, .52), (.10, .10, 1.04), 'wood'), k.ball((s * .85, 1.0, 1.08), .07, 'bronze', 10, 6)
    bed(k, 1.66, BRICK, STRAW, head)
    pillow(k, (-.40, .74, .44), .68, .42, 'cream', 4), pillow(k, (.40, .74, .44), .68, .42, 'cream', -3), pillow(k, (.05, .50, .50), .46, .32, SAGE, 8)
    lie(k, (-.38, 0, 0), .49), lie(k, (.38, 0, 0), .49)


@piece('FurBedCanopy', 'Canopy bed', 'Four posts and a dusty sky of cloth against the lamp light.', 'Beds', 360, use='Bed', front=70)
def bed_canopy(k):
    def head(k):
        k.box((0, 1.0, .62), (1.7, .05, .74), 'wood2')
    bed(k, 1.7, SAGE, CREAM, head)
    for a in (-1, 1):
        for b in (-1, 1):
            k.lathe([(.055, 0), (.055, .5), (.035, .56), (.045, 1.2), (.035, 1.9), (.05, 2.0), (.05, 2.08)], 'wood', (a * .84, b * 1.0, 0), 10), k.ball((a * .84, b * 1.0, 2.12), .05, 'bronze', 8, 5)
        k.box((a * .84, 0, 2.02), (.05, 2.0, .05), 'wood')
    k.box((0, 1.0, 2.02), (1.7, .05, .05), 'wood'), k.box((0, -1.0, 2.02), (1.7, .05, .05), 'wood')
    k.sheet([(-.86, -1.02, 2.05), (.86, -1.02, 2.05)], [(-.86, 1.02, 2.05), (.86, 1.02, 2.05)], CREAM, 7, .13, 'goods', .02)
    for s in (-1, 1):
        k.sheet([(s * .85, .62, 2.03), (s * .85, 1.0, 2.03)], [(s * .87, .74, .35), (s * .87, 1.0, .35)], CREAM, 6, 0, 'goods', .02, .04)
        k.block((s * .84, -1.0, 1.0), (.10, .10, 2.0)), k.block((s * .84, 1.0, 1.0), (.10, .10, 2.0))
    pillow(k, (-.40, .74, .44), .68, .42, 'cream', -4), pillow(k, (.40, .74, .44), .68, .42, 'cream', 3)
    lie(k, (-.38, 0, 0), .49), lie(k, (.38, 0, 0), .49)


@piece('FurNightstand', 'Night table', 'One drawer, and a top wide enough for a book.', 'Beds', 30, front=40, top=52)
def nightstand(k):
    legs(k, .46, .40, .50), k.box((0, 0, .50), (.50, .44, .04), 'wood2'), k.box((0, 0, .38), (.405, .345, .18), 'wood')
    k.box((0, -.19, .38), (.38, .02, .14), SLATE), k.ball((0, -.21, .38), .018, 'bronze', 8, 5), k.box((0, 0, .14), (.40, .33, .03), 'wood2')
    k.box((.06, .02, .175), (.24, .18, .04), BRICK, 'goods'), k.box((.05, .02, .21), (.22, .17, .03), 'indigo', 'goods')
    k.block((0, 0, .26), (.48, .42, .52))


@piece('FurWardrobe', 'Wardrobe', 'Two doors with slats, so that the desert can dry what hangs inside.', 'Beds', 140, front=60, use='Storage')
def wardrobe(k):
    k.box((0, 0, 1.02), (1.2, .56, 1.9), 'wood'), k.box((0, 0, .05), (1.24, .60, .10), 'soot'), k.box((0, -.01, 2.01), (1.32, .66, .09), 'wood2'), k.box((0, -.01, 2.08), (1.22, .58, .05), 'wood')
    for s in (-1, 1):
        k.box((s * .295, -.29, 1.04), (.55, .04, 1.78), 'wood2')
        for i in range(9):
            k.box((s * .295, -.312, 1.10 + .085 * i), (.42, .03, .06), SAGE, R=rot(0, 0, 18))
        k.box((s * .295, -.312, .56), (.42, .02, .62), SAGE), k.box((s * .295, -.325, .56), (.30, .015, .48), 'wood2')
        k.cyl((s * .06, -.33, .94), (s * .06, -.33, 1.14), .013, 'bronze', n=6)
    k.block((0, 0, 1.05), (1.24, .62, 2.1))


@piece('FurTrunk', 'Travel trunk', 'Iron corners and the stickers of eight harbours.', 'Storage', 55, front=50, top=50, use='Storage')
def trunk(k):
    k.box((0, 0, .22), (.92, .52, .36), BRICK), k.box((0, 0, .02), (.90, .50, .04), 'soot')
    k.box((0, 0, .44), (.94, .54, .09), BRICK)
    for x in (-.45, -.16, .16, .45):
        k.box((x, 0, .25), (.05, .552, .482), 'wood' if abs(x) < .3 else 'charcoal')
    k.box((0, -.275, .39), (.12, .03, .13), 'bronze'), [k.ring((s * .475, 0, .28), .06, .012, 'bronze', (1, 0, 0), 12, 5) for s in (-1, 1)]
    k.box((-.30, -.263, .20), (.16, .006, .11), 'cream', 'goods', R=rot(0, 7)), k.box((.30, -.263, .24), (.13, .006, .13), 'teal', 'goods', R=rot(0, -9)), k.lathe([(.05, 0), (.05, .006)], 'ochre', (.03, -.262, .17), 14, (0, -1, 0), 'goods')
    k.block((0, 0, .245), (.94, .54, .49))


@piece('FurScreen', 'Folding screen', 'Three panels with a painted dune. For dressing, or for hiding the washing.', 'Beds', 75)
def screen(k):
    for i, (x, yaw) in enumerate(((-.56, 18), (0, -18), (.56, 18))):
        with k.push((x, 0, 0), yaw):
            k.box((0, 0, .90), (.56, .025, 1.56), 'cream', 'goods')
            for s in (-1, 1):
                k.box((s * .275, 0, .88), (.04, .045, 1.76), 'wood')
            for z in (.12, .52, 1.70):
                k.box((0, 0, z), (.55, .04, .045), 'wood')
            for f in (-1, 1):
                P = [(-.25, .55), (.25, .55), (.25, .80 + .10 * (i == 1)), (.10, .92 - .1 * (i == 2)), (-.08, .80), (-.25, .88 + .08 * (i == 2))]
                k.add([(x_, f * .016, z_) for x_, z_ in P], [tuple(range(6)) if f < 0 else tuple(range(6))[::-1]], STRAW, 'goods')
                k.add([(x_, f * .018, z_ - .13) for x_, z_ in ((-.25, .69), (.25, .69), (.25, .80), (0, .90), (-.25, .78))], [tuple(range(5)) if f < 0 else tuple(range(5))[::-1]], BRICK, 'goods')
                if i == 1:
                    k.lathe([(.085, 0), (.003, .004)], BRICK, (.06, f * .016, 1.34), 18, (0, f, 0), 'goods', cap=False)
    k.block((0, 0, .9), (1.68, .24, 1.8))


@piece('FurMirror', 'Standing mirror', 'Old silver, a little clouded, tilted to flatter.', 'Beds', 65, front=60)
def mirror(k):
    for s in (-1, 1):
        k.box((s * .32, .02, .80), (.05, .05, 1.5), 'wood'), k.box((s * .32, .02, .03), (.06, .44, .06), 'wood'), k.ball((s * .32, .02, 1.57), .035, 'bronze', 8, 5)
    R = rot(0, 0, -7)
    k.box((0, 0, .95), (.58, .04, 1.34), 'wood2', R=R), k.box((0, -.022, .95), (.50, .012, 1.26), 'steel', 'metal', R=R), k.box((0, .02, .22), (.62, .04, .05), 'wood')
    k.block((0, .02, .8), (.70, .36, 1.6))


# ================================================================== to sit on, and tables
@piece('FurChair', 'Chair', 'Four legs, a cushion, no opinions.', 'Seating', 22, front=45)
def chair(k):
    N.chair(k, (0, 0, 0), 0, BRICK)


@piece('FurArmchair', 'Armchair', 'Deep, worn, and hard to leave.', 'Seating', 70, front=35)
def armchair(k):
    N.sofa(k, (0, 0, 0), 0, .98, SLATE, CREAM)


@piece('FurSofa', 'Sofa', 'For two, or for one who has walked all day.', 'Seating', 120, front=35)
def sofa(k):
    N.sofa(k, (0, 0, 0), 0, 1.85, BRICK, STRAW)


@piece('FurSofaLong', 'Long sofa', 'Three deep seats in sage green.', 'Seating', 165, front=35)
def sofa_long(k):
    N.sofa(k, (0, 0, 0), 0, 2.55, SAGE, BRICK)


@piece('FurStool', 'Stool', 'A turned seat with a round of cloth.', 'Seating', 12, front=35)
def stool(k):
    N.low_stool(k, (0, 0, 0), STRAW)


@piece('FurPouf', 'Floor cushion', 'Stuffed with something that rustles.', 'Seating', 18, front=35)
def pouf(k):
    k.lathe([(.26, 0), (.36, .06), (.38, .17), (.34, .27), (.20, .315), (.03, .30)], BRICK, n=20, kind='goods')
    for i in range(10):
        a = TAU * i / 10
        k.tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in ((.362, .06), (.382, .17), (.343, .27), (.20, .318), (.04, .306))], .007, CREAM, 4, 'goods', joint=False)
    k.ball((0, 0, .31), .035, STRAW, 10, 6, 'goods'), k.drum((0, 0), .34, 0, .30, 10), k.seat((0, 0, 0), 0, .30, True)


@piece('FurBench', 'Long bench', 'Room for three, if they like each other.', 'Seating', 35, front=45)
def bench(k):
    N.pew(k, (0, 0, 0), 0, 1.7)


@piece('FurTableLow', 'Low table', 'For tea, maps and feet.', 'Seating', 32, top=43)
def table_low(k):
    N.lowtable(k, (0, 0, 0), .48)


@piece('FurTableDining', 'Dining table', 'Two metres of old planks. Seats six.', 'Seating', 95, top=76)
def table_dining(k):
    N.longtable(k, (0, 0, 0), 0, 2.0, .86, wares=False)


@piece('FurTableRound', 'Round table', 'Nobody sits at the head of it.', 'Seating', 60, top=75)
def table_round(k):
    k.lathe([(.36, 0), (.34, .04), (.10, .10), (.07, .34), (.10, .60), (.30, .68), (.62, .70), (.62, .75), (.60, .755)], 'wood2', n=22), k.lathe([(.44, .756), (.41, .758)], 'wood', n=22, cap=False)
    k.drum((0, 0), .60, .62, .76, 12), k.drum((0, 0), .22, 0, .62, 8)


# ================================================================== work
@piece('FurDesk', 'Writing desk', 'Six drawers, a lamp and an open ledger.', 'Work', 110, front=0, top=78, use='Desk', lamp=(-.6, .0, 1.02, 3.2, 8))
def desk(k):
    with k.push((0, 0, 0), 180):                                              # the kit's desk is worked at from its +y side: the front of a piece is where one stands
        N.desk(k, (0, 0, 0), 0, 1.6, SAGE, chair_=False)
        with k.push((0, .92, 0)):
            N.chair(k, (0, 0, 0), 0, BRICK, arms=True)


@piece('FurDrafting', 'Drawing board', 'A tilted board, a lamp on an arm, and half a flying machine.', 'Work', 130, front=70, use='Desk', lamp=(.45, 0, 1.85, 3.2, 9))
def drafting(k):
    N.drafting(k, (0, 0, 0), 0, 'green')


@piece('FurWorkbench', 'Workbench', 'A vice, a drawer of screws, and a board of tools.', 'Work', 150, front=70, use='Desk')
def workbench(k):
    k.box((0, 0, .86), (1.8, .70, .08), 'wood2'), legs(k, 1.8, .70, .84, 'wood', .11, .08), k.box((0, .02, .22), (1.6, .56, .04), 'wood')
    k.box((.45, -.05, .68), (.62, .58, .22), 'wood'), [k.box((.45 + s * .155, -.35, .68), (.28, .03, .17), SAGE) for s in (-1, 1)], [k.ball((.45 + s * .155, -.375, .68), .018, 'bronze', 8, 5) for s in (-1, 1)]
    k.box((-.66, -.30, .96), (.20, .10, .12), 'charcoal'), k.box((-.66, -.40, .97), (.20, .05, .13), 'steel'), k.cyl((-.66, -.40, .93), (-.66, -.56, .93), .014, 'steel', n=6), k.cyl((-.74, -.55, .93), (-.58, -.55, .93), .009, 'steel', n=5)
    for s in (-1, 1):
        k.box((s * .82, .32, 1.22), (.06, .05, .68), 'wood')
    tools(k, (0, .32, 1.32), 1.5, .56), gear(k, (.30, .02, .905), .11, .03, 'bronze', (0, 0, 1), 11), oilcan(k, (.62, .12, .90), .05), k.box((-.18, .05, .912), (.40, .28, .008), 'paper', R=rot(-8))
    case(k, (-.40, .04, .24), .46, .36, .28, 'green'), tin(k, (.30, .1, .24), .11, .26, BRICK), tin(k, (.58, .06, .24), .09, .20, 'ochre')
    k.block((0, 0, .45), (1.8, .70, .90)), k.block((0, .33, 1.3), (1.75, .08, .85))


@piece('FurRadio', 'Radio set', 'Picks up the caravans, the garrison, and on good nights music.', 'Work', 85, on='Top', front=30, lamp=(0, -.25, .2, 1.4, 1.5))
def radio(k):
    k.box((0, 0, .16), (.56, .28, .30), 'wood2'), k.box((0, -.145, .16), (.50, .02, .25), 'charcoal'), k.box((0, 0, .32), (.58, .30, .02), 'wood')
    k.lathe([(.095, 0), (.095, .012), (.07, .02), (.004, .006)], 'bronze', (-.14, -.155, .17), 18, (0, -1, 0)), k.box((.12, -.158, .215), (.22, .012, .08), 'lamp', 'lamp'), k.box((.15, -.166, .215), (.006, .006, .07), 'red')
    for i in range(3):
        k.lathe([(.022, 0), (.020, .03)], 'cream', (.05 + .075 * i, -.155, .09), 10, (0, -1, 0))
    k.cyl((.22, .08, .33), (.30, .10, .85), .005, 'steel', n=4), k.ball((.30, .10, .86), .012, 'red', 6, 4)
    k.block((0, 0, .165), (.56, .28, .33))


# ================================================================== storage
def _books(k, x, y, z, room, j, i):
    q = x - .13
    while q < x + .12:
        w, h = k.r.uniform(.022, .045), min(room * .85, k.r.uniform(.20, .30))
        k.box((q + w / 2, y + .02, z + h / 2), (w * .92, .20, h), rooms.pick(k, (BRICK, SLATE, SAGE, STRAW, 'cream', 'indigo', 'plum')), 'goods'), k.box((q + w / 2, y - .082, z + h * .74), (w * .93, .004, .02), 'ochre', 'goods')
        q += w


def _mixed(k, x, y, z, room, j, i):
    (_books if (i + j) % 2 == 0 else rooms._pots)(k, x, y, z, room, j, i)


@piece('FurShelf', 'Bookshelf', 'Books that have been read, by the look of them.', 'Storage', 65, front=45, use='Storage')
def shelf(k):
    shelves(k, -.5, .5, .18, 0, 1.75, 5, row(_books, .30, .10), .34, solid=False), k.block((0, 0, .92), (1.06, .38, 1.84))


@piece('FurShelfWide', 'Wide shelves', 'Books below, jars above, dust everywhere.', 'Storage', 105, front=45, use='Storage')
def shelf_wide(k):
    shelves(k, -.95, .95, .19, 0, 2.0, 5, row(_mixed, .32, .08), .36, solid=False), k.block((0, 0, 1.03), (1.98, .40, 2.08))


@piece('FurCabinet', 'Chest of drawers', 'Eight drawers. One of them sticks.', 'Storage', 80, front=50, top=95, use='Storage')
def drawers(k):
    cabinet(k, (0, 0, 0), 1.05, .48, .90, 4, 2, 'wood', 'bronze', SAGE)


@piece('FurCrate', 'Crate', 'It came with the last caravan and never left.', 'Storage', 10, top=62, use='Storage')
def crate(k):
    N.crate(k, (0, 0, 0), .62)


@piece('FurBarrel', 'Water barrel', 'Sweet water, a week of it.', 'Storage', 20, top=82)
def barrel_(k):
    barrel(k, (0, 0, 0), .30, .80, 'wood', True, True), k.lathe([(.26, .765), (.01, .765)], 'wood2', n=16, cap=False), k.drum((0, 0), .30, 0, .80, 10)


@piece('FurRack', 'Coat rack', 'Six hooks, a scarf and a flying helmet.', 'Storage', 28, front=30)
def rack(k):
    k.lathe([(.24, 0), (.22, .04), (.05, .08), (.03, .20), (.03, 1.70), (.05, 1.74), (.01, 1.82)], 'wood', n=12)
    for i in range(6):
        a = TAU * i / 6
        k.tube([(0, 0, 1.62), (math.cos(a) * .16, math.sin(a) * .16, 1.66), (math.cos(a) * .21, math.sin(a) * .21, 1.76)], .013, 'bronze', 6)
    helmet(k, (-.17, -.10, 1.68), .115, SAGE)
    k.sheet([(.10, -.17, 1.70), (.22, -.10, 1.70)], [(.08, -.20, .90), (.24, -.12, .84)], BRICK, 6, 0, 'goods', .02, .03), k.box((.16, -.165, .94), (.17, .03, .05), 'cream', 'goods', R=rot(30))
    k.drum((0, 0), .16, 0, 1.8, 8)


# ================================================================== kitchen and washroom
@piece('FurStove', 'Iron stove', 'Two rings, a kettle, and a pipe for the smoke.', 'Kitchen', 120, front=65, lamp=(0, -.5, .45, 2.6, 6))
def stove(k):
    k.box((0, 0, .46), (.84, .60, .66), 'charcoal'), legs(k, .78, .54, .15, 'charcoal', .065), k.box((0, 0, .82), (.92, .68, .06), 'steel')
    k.box((-.16, -.31, .44), (.44, .03, .36), 'rust'), k.box((-.16, -.33, .42), (.30, .012, .05), 'lamp', 'lamp'), k.box((-.16, -.33, .34), (.30, .012, .03), 'lamp', 'lamp'), k.cyl((-.36, -.35, .56), (.04, -.35, .56), .013, 'bronze', n=6)
    k.box((.27, -.31, .44), (.24, .03, .36), 'gray'), k.ball((.20, -.34, .46), .02, 'bronze', 8, 5)
    for s in (-1, 1):
        k.lathe([(.15, 0), (.15, .012), (.05, .016)], 'soot', (s * .22, -.06, .85), 16)
    teapot(k, (-.22, -.06, .87), .12, BRICK), k.lathe([(.13, 0), (.14, .12), (.15, .13), (.13, .13), (.12, .02)], 'bronze', (.22, -.06, .865), 16), k.cyl((.35, -.06, .97), (.58, -.10, 1.0), .013, 'wood', n=6)
    k.cyl((.26, .20, .85), (.26, .20, 2.5), .075, 'charcoal', n=10), k.ring((.26, .20, 1.5), .08, .012, 'bronze', n=12, m=5), k.lathe([(.11, 0), (.09, .05)], 'bronze', (.26, .20, .85), 12)
    k.block((0, 0, .43), (.92, .68, .86)), k.block((.26, .20, 1.7), (.16, .16, 1.7))


@piece('FurCounter', 'Kitchen counter', 'A stone top, cupboards, and bread on a board.', 'Kitchen', 90, front=60, top=92, use='Storage')
def counter(k):
    k.box((0, .02, .46), (1.4, .54, .80), 'wood'), k.box((0, .03, .04), (1.36, .48, .08), 'soot'), k.box((0, 0, .89), (1.46, .62, .06), 'trim')
    for i in range(3):
        x = -.46 + .46 * i
        k.box((x, -.26, .40), (.41, .03, .60), SAGE), k.box((x, -.28, .40), (.28, .015, .46), 'wood2'), k.box((x, -.26, .77), (.41, .03, .11), SAGE), k.ball((x, -.285, .77), .017, 'bronze', 8, 5), k.ball((x + .15, -.285, .56), .017, 'bronze', 8, 5)
    k.box((-.38, -.05, .93), (.42, .26, .025), 'wood2'), rooms.loaf(k, (-.40, -.05, .945), .13, 12), k.box((-.20, -.10, .948), (.20, .03, .008), 'steel', R=rot(20))
    basket(k, (.42, .02, .92), .16, .13, 'ochre', 'fruit'), pot(k, (.08, .12, .92), .085, 'clay', 3)
    k.block((0, 0, .46), (1.46, .62, .92))


@piece('FurSink', 'Washing-up stand', 'A stone basin with a tap that mostly works.', 'Kitchen', 75, front=60)
def sink(k):
    k.box((0, .02, .42), (.90, .52, .72), 'wood'), k.box((0, .03, .04), (.86, .46, .08), 'soot')
    for s in (-1, 1):
        k.box((s * .215, -.25, .42), (.40, .03, .62), SLATE), k.ball((s * .06, -.275, .56), .017, 'bronze', 8, 5)
        k.box((s * .435, 0, .85), (.07, .60, .16), 'trim')
    k.box((0, -.265, .85), (.80, .07, .156), 'trim'), k.box((0, .265, .85), (.80, .07, .156), 'trim'), k.box((0, 0, .795), (.86, .52, .03), 'trim'), k.box((0, 0, .855), (.80, .46, .006), 'water', 'water')
    k.tube([(0, .28, .92), (0, .28, 1.18), (0, .08, 1.18), (0, .08, 1.10)], .018, 'bronze', 7), [k.lathe([(.03, 0), (.03, .02), (.01, .03)], BRICK if s < 0 else SLATE, (s * .13, .27, .93), 10) for s in (-1, 1)]
    k.block((0, 0, .465), (.96, .60, .93))


@piece('FurTub', 'Bathtub', 'Riveted copper. It was a fuel tank once.', 'Kitchen', 190, front=60)
def tub(k):
    P = [(.30, .10), (.37, .16), (.40, .40), (.42, .60), (.45, .62), (.44, .65), (.385, .64), (.36, .40), (.32, .20), (.01, .18)]
    n, L = 24, .42
    a = np.linspace(0, TAU, n, endpoint=False)
    V0 = [(math.cos(t) * r + (L if math.cos(t) >= 0 else -L), math.sin(t) * r * .95, z) for r, z in P for t in a]
    k.add(V0, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(P) - 1) for i in range(n)], 'bronze', 'metal')
    k.add([(math.cos(t) * .375 + (L if math.cos(t) >= 0 else -L), math.sin(t) * .355, .52) for t in a], [tuple(range(n))], 'water', 'water')
    for s in (-1, 1):
        for b in (-1, 1):
            k.lathe([(.05, 0), (.03, .05), (.05, .14)], 'charcoal', (s * .52, b * .22, 0), 8)
        k.ring((s * .10, 0, .3), .001, .001, 'charcoal') if False else None
    k.tube([(.92, .0, 0), (.92, .0, .86), (.70, .0, .86), (.70, .0, .78)], .022, 'bronze', 7), k.lathe([(.035, 0), (.035, .02), (.01, .03)], BRICK, (.92, 0, .88), 10)
    k.sheet([(-.30, -.44, .665), (.05, -.44, .665)], [(-.30, -.475, .25), (.05, -.475, .22)], CREAM, 5, 0, 'goods', .015, .012), k.box((-.125, -.483, .30), (.34, .012, .04), BRICK, 'goods')
    k.block((0, 0, .33), (1.72, .86, .66)), k.block((.92, 0, .45), (.08, .08, .9))


@piece('FurBasin', 'Washbasin', 'A bowl, a jug, a mirror that tells the truth.', 'Kitchen', 60, front=55)
def basin(k):
    legs(k, .66, .44, .74), k.box((0, 0, .76), (.72, .48, .05), 'trim'), k.box((0, .02, .22), (.58, .36, .03), 'wood2'), folded(k, (0, .02, .235), .34, .26, 3, (CREAM, BRICK, CREAM))
    k.lathe([(.08, 0), (.16, .04), (.20, .11), (.21, .12), (.19, .12), (.15, .05), (.004, .035)], 'cream', (0, -.03, .785), 20, kind='goods'), k.lathe([(.18, .09), (.003, .09)], 'water', (0, -.03, .785), 18, cap=False, kind='water')
    pot(k, (.25, .10, .785), .075, SLATE, 0), k.box((0, .215, 1.32), (.46, .035, .64), 'wood'), k.box((0, .195, 1.32), (.39, .012, .57), 'steel', 'metal'), [k.box((s * .20, .215, .92), (.035, .03, .30), 'wood') for s in (-1, 1)]
    k.block((0, 0, .40), (.72, .48, .80)), k.block((0, .215, 1.2), (.46, .05, .9))


@piece('FurPrivy', 'Privy', 'It flushes with sand. Better not to ask.', 'Kitchen', 50, front=55)
def privy(k):
    k.box((0, .26, .62), (.46, .20, .44), SAGE), k.box((0, .26, .86), (.50, .24, .04), 'wood2'), k.lathe([(.15, 0), (.13, .10), (.19, .32), (.215, .38), (.215, .41)], 'cream', (0, -.02, 0), 18), k.box((0, .16, .20), (.24, .20, .40), 'cream')
    k.lathe([(.225, 0), (.225, .035), (.20, .05), (.003, .055)], 'wood2', (0, -.02, .41), 18), k.cyl((.25, .20, .76), (.31, .20, .76), .010, 'bronze', n=6), k.ball((.32, .20, .76), .02, 'bronze', 8, 5)
    k.block((0, 0, .23), (.44, .50, .46)), k.block((0, .26, .5), (.50, .24, .76)), k.seat((0, -.02, 0), 0, .46, True)


# ================================================================== light
@piece('FurLampFloor', 'Standing lamp', 'A cloth shade the colour of evening.', 'Lights', 45, lamp=(0, 0, 1.50, 6.0, 26))
def lamp_floor(k):
    k.lathe([(.17, 0), (.16, .03), (.03, .06), (.015, .10), (.015, 1.36)], 'bronze', n=14)
    k.lathe([(.24, 1.30), (.15, 1.66)], CREAM, n=20, cap=False, kind='goods'), k.lathe([(.235, 1.305), (.145, 1.655)][::-1], 'lamp', n=20, cap=False, kind='lamp')
    k.lathe([(.246, 1.30), (.236, 1.34)], BRICK, n=20, cap=False, kind='goods'), k.lathe([(.158, 1.63), (.152, 1.66)], BRICK, n=20, cap=False, kind='goods'), k.ball((0, 0, 1.47), .055, 'lamp', 10, 6, 'lamp')
    k.drum((0, 0), .16, 0, 1.65, 8)


@piece('FurLampTable', 'Table lamp', 'A clay foot and a small warm circle.', 'Lights', 25, on='Top', lamp=(0, 0, .34, 4.0, 11))
def lamp_table(k):
    k.lathe([(.07, 0), (.10, .05), (.08, .13), (.025, .20), (.02, .26)], SLATE, n=14, kind='goods'), k.lathe([(.15, .24), (.09, .42)], CREAM, n=18, cap=False, kind='goods'), k.lathe([(.146, .245), (.086, .415)][::-1], 'lamp', n=18, cap=False, kind='lamp')
    k.ball((0, 0, .32), .035, 'lamp', 8, 5, 'lamp'), k.drum((0, 0), .12, 0, .42, 8)


@piece('FurLampHang', 'Hanging lantern', 'The long drop that hangs from every tower in the city, made small.', 'Lights', 55, on='Ceiling', lamp=(0, 0, -.95, 7.0, 34))
def lamp_hang(k):
    k.cyl((0, 0, 0), (0, 0, -.55), .012, 'charcoal', n=5), k.lathe([(.07, -.04), (.07, 0)], 'bronze', n=10), k.pod((0, 0, -.80), .20)


@piece('FurLampShade', 'Work lamp', 'A green enamel shade on a wire.', 'Lights', 30, on='Ceiling', lamp=(0, 0, -1.15, 6.0, 24))
def lamp_shade(k):
    N.shade(k, (0, 0, 0), .26, .85, SAGE)


@piece('FurLampWall', 'Wall lamp', 'A brass arm with a glass drop.', 'Lights', 30, on='Wall', lamp=(0, -.30, .05, 4.5, 14))
def lamp_wall(k):
    k.lathe([(.07, 0), (.07, .02), (.03, .04)], 'bronze', (0, 0, 0), 14, (0, -1, 0)), k.tube([(0, 0, 0), (0, -.14, -.05), (0, -.22, .02)], .012, 'bronze', 7), k.lathe([(.03, 0), (.075, .05), (.085, .13), (.05, .20), (.02, .22)], 'lamp', (0, -.22, .02), 14, kind='lamp'), k.lathe([(.05, 0), (.03, .02)], 'bronze', (0, -.22, .0), 10)


@piece('FurLantern', 'Storm lantern', 'Has seen more dunes than you have.', 'Lights', 20, on='Top', lamp=(0, 0, .16, 3.2, 8))
def lantern(k):
    k.lathe([(.09, 0), (.09, .05), (.06, .07)], BRICK, n=14), k.lathe([(.055, .07), (.075, .13), (.055, .22)], 'lamp', n=14, kind='lamp'), k.lathe([(.07, .22), (.05, .27), (.02, .29)], BRICK, n=14)
    for s in (-1, 1):
        k.cyl((s * .085, 0, .05), (s * .085, 0, .24), .006, 'charcoal', n=4)
    k.ring((0, 0, .29), .075, .006, 'charcoal', (0, 1, 0), 14, 4, arc=(0, 360)), k.drum((0, 0), .09, 0, .30, 8)


# ================================================================== rugs and things to look at
@piece('FurRugLong', 'Long rug', 'Brick and slate, bleached by somebody else\'s window.', 'Decor', 70, on='Rug')
def rug_long(k):
    carpet(k, (0, 0, .035), 1.6, 3.0, (BRICK, CREAM, SLATE), flat=True)


@piece('FurRugSmall', 'Small rug', 'To put your feet on in the morning.', 'Decor', 28, on='Rug')
def rug_small(k):
    carpet(k, (0, 0, .035), .8, 1.35, (SLATE, CREAM, BRICK), flat=True)


@piece('FurRugRound', 'Round rug', 'Braided in rings.', 'Decor', 55, on='Rug')
def rug_round(k):
    N.round_rug(k, (0, 0, .004), 1.15, (SAGE, CREAM, BRICK))


@piece('FurRugWide', 'Wide carpet', 'Fills a room, and quiets it.', 'Decor', 130, on='Rug')
def rug_wide(k):
    carpet(k, (0, 0, .035), 2.5, 3.6, (STRAW, CREAM, BRICK), flat=True)


@piece('FurTapestry', 'Wall hanging', 'The two suns over the salt flats.', 'Decor', 60, on='Wall')
def tapestry(k):
    k.cyl((-.62, -.03, .66), (.62, -.03, .66), .02, 'wood', n=8), k.box((0, -.02, 0), (1.12, .015, 1.28), CREAM, 'goods')
    for z0, z1, p in ((-.64, -.40, BRICK), (-.40, -.33, STRAW), (-.33, -.10, SLATE), (.56, .64, BRICK)):
        k.box((0, -.030, (z0 + z1) / 2), (1.12, .012, z1 - z0), p, 'goods')
    k.lathe([(.20, 0), (.003, .008)], BRICK, (-.16, -.028, .22), 24, (0, -1, 0), 'goods', cap=False), k.lathe([(.10, 0), (.003, .008)], STRAW, (.24, -.028, .36), 20, (0, -1, 0), 'goods', cap=False)
    for i in range(16):
        k.box((-.525 + .07 * i, -.02, -.70), (.014, .01, .12), 'cream', 'goods')


@piece('FurPoster', 'Flying-circus poster', 'One night only, nine years ago.', 'Decor', 15, on='Wall')
def poster_(k):
    poster(k, (0, -.03, 0), 1.3, .33, (0, 1, 4, 1))


@piece('FurClock', 'Wall clock', 'Right more often than twice a day.', 'Decor', 35, on='Wall')
def clock_(k):
    clock(k, (0, 0, 0), .20)


@piece('FurPicture', 'Framed picture', 'A walker on a ridge at first light.', 'Decor', 40, on='Wall')
def picture(k):
    k.box((0, -.02, 0), (.86, .04, .62), 'wood'), k.box((0, -.043, 0), (.76, .01, .52), '#D9C9A0', 'goods'), k.box((0, -.050, -.17), (.76, .006, .18), BRICK, 'goods'), k.box((0, -.0505, -.05), (.76, .005, .06), STRAW, 'goods')
    k.lathe([(.06, 0), (.003, .004)], 'cream', (.20, -.050, .12), 18, (0, -1, 0), 'goods', cap=False)
    for a in ((-.16, .06, .10, .09), (-.16, .13, .05, .05), (-.20, -.03, .025, .12), (-.12, -.03, .025, .12), (-.09, .07, .07, .025)):
        k.box((a[0], -.056, a[1]), (a[2], .006, a[3]), 'charcoal', 'goods')


@piece('FurModel', 'Model of a speeder', 'Every rivet. The paint is not dry in one place.', 'Decor', 45, on='Top')
def model(k):
    k.box((0, 0, .02), (.44, .20, .04), 'wood'), k.cyl((0, 0, .04), (0, 0, .14), .010, 'bronze', n=6)
    k.lathe([(.01, -.24), (.045, -.16), (.06, 0), (.05, .12), (.025, .22)], BRICK, (0, 0, .18), 14, (1, 0, 0)), k.lathe([(.035, 0), (.03, .03), (.004, .05)], 'glass', (-.05, 0, .225), 12, kind='paint')
    for s in (-1, 1):
        k.box((.08, s * .10, .18), (.12, .14, .012), 'cream'), k.lathe([(.025, -.09), (.03, 0), (.02, .09)], SLATE, (.08, s * .17, .18), 10, (1, 0, 0))
    k.box((.19, 0, .26), (.07, .010, .10), 'cream'), k.block((0, 0, .14), (.46, .36, .28))


@piece('FurVase', 'Tall vase', 'Dry grasses from beyond the wall.', 'Decor', 24)
def vase(k):
    pot(k, (0, 0, 0), .19, SLATE, 4, CREAM)
    for i in range(14):
        a, e = TAU * i / 14 + k.r.uniform(-.2, .2), k.r.uniform(.10, .30)
        k.cyl((0, 0, .5), (math.cos(a) * e, math.sin(a) * e, 1.10 + k.r.uniform(0, .25)), .006, STRAW, .003, 4, 'goods'), k.lathe([(.004, 0), (.022, .06), (.004, .17)], 'ochre', (math.cos(a) * e, math.sin(a) * e, 1.08 + k.r.uniform(0, .22)), 6, (math.cos(a) * .3, math.sin(a) * .3, 1), 'goods')
    k.drum((0, 0), .18, 0, .62, 8)


@piece('FurTeaSet', 'Tea set', 'Pot, cups, and one that does not match.', 'Decor', 18, on='Top')
def tea(k):
    k.lathe([(.22, 0), (.23, .015), (.21, .012), (.003, .010)], 'wood2', n=20), teapot(k, (0, .04, .015), .085, SLATE)
    for i, (x, y) in enumerate(((-.12, -.06), (.02, -.12), (.13, -.05))):
        k.lathe([(.022, 0), (.036, .055), (.030, .055), (.002, .02)], ('cream', 'cream', BRICK)[i], (x, y, .015), 12, kind='goods')
    k.drum((0, 0), .20, 0, .16, 8)


@piece('FurBooks', 'Pile of books', 'Held together by gravity and good intentions.', 'Decor', 14, on='Top')
def books(k):
    z = 0
    for i, (w, d, h, p) in enumerate(((.30, .22, .05, BRICK), (.27, .20, .04, SLATE), (.24, .18, .055, 'cream'), (.22, .16, .035, SAGE))):
        R = rot(((i * 47) % 30) - 15)
        k.box((0, 0, z + h / 2), (w, d, h * .96), p, 'goods', R=R), k.box((.006, -.004, z + h / 2), (w - .004, d + .002, h * .66), 'paper', 'goods', R=R)
        z += h
    k.block((0, 0, z / 2), (.28, .20, z))


# ================================================================== what grows
@piece('FurPlant', 'Leafy plant', 'Asks for a cup of water a week, and remembers.', 'Plants', 22)
def plant_(k):
    plant(k, (0, 0, 0), 1.35, BRICK), k.drum((0, 0), .24, 0, .5, 8)


@piece('FurPalm', 'Room palm', 'Nearly touches the ceiling and is proud of it.', 'Plants', 60)
def palm_(k):
    pot(k, (0, 0, 0), .26, SLATE, 0, CREAM)
    for i in range(5):
        a = TAU * i / 5
        k.tube([(math.cos(a) * .05, math.sin(a) * .05, .5), (math.cos(a) * .10, math.sin(a) * .10, .85), (math.cos(a) * .16, math.sin(a) * .16, 1.15)], .014, 'trunk', 5)
    for i in range(17):
        a, L = i * 2.4, k.r.uniform(.55, .85)
        b = V(math.cos(a) * .12, math.sin(a) * .12, .95 + .025 * i)
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        rise = k.r.uniform(.3, .75)
        P = []
        for j in range(6):
            t = j / 5
            m, w = b + d * L * t + V(0, 0, rise * t - (rise * .75 + .28) * t * t), .085 * math.sin(PI * min(1, .15 + t * .85)) ** .7
            P += [m - s * w - V(0, 0, w * .6), m, m + s * w - V(0, 0, w * .6)]
        F = []
        for j in range(5):
            for q in (0, 1):
                f = (j * 3 + q, j * 3 + q + 1, j * 3 + q + 4, j * 3 + q + 3)
                F += [f, f[::-1]]
        k.add(P, F, 'leaf' if i % 3 else 'leaf2')
    k.drum((0, 0), .27, 0, .55, 8)


@piece('FurAgave', 'Agave in a bowl', 'Sharp, patient, almost impossible to kill.', 'Plants', 18, on='Top')
def agave_(k):
    from cityhouses import agave
    pot(k, (0, 0, 0), .15, 'clay', 2, CREAM), agave(k, (0, 0, .13), .24, 14), k.drum((0, 0), .15, 0, .22, 8)


@piece('FurHerbs', 'Hanging herbs', 'Dry slowly, smell loudly.', 'Plants', 12, on='Ceiling')
def herbs(k):
    k.cyl((-.42, 0, -.45), (.42, 0, -.45), .016, 'wood', n=7), [k.cyl((s * .38, 0, 0), (s * .38, 0, -.45), .006, 'charcoal', n=4) for s in (-1, 1)]
    for i in range(5):
        rooms.herbs(k, (-.32 + .16 * i, 0, -.45), ('leaf2', 'leaf', 'ochre')[i % 3])


@piece('FurPlanter', 'Herb box', 'Mint, sage, and something that came up by itself.', 'Plants', 26, front=30)
def planter(k):
    k.box((0, 0, .34), (.95, .32, .24), 'wood2'), legs(k, .90, .28, .30), k.box((0, 0, .455), (.88, .26, .02), 'soot'), k.box((0, -.165, .34), (.99, .02, .05), BRICK)
    for i in range(9):
        x = -.38 + .095 * i
        for j in range(4):
            a = k.r.uniform(0, TAU)
            h = k.r.uniform(.10, .24)
            t = V(math.cos(a) * .07, math.sin(a) * .06, h)
            b, w = V(x, k.r.uniform(-.07, .07), .46), V(-math.sin(a), math.cos(a), 0) * .035
            both(k, [b, b + t * .55 + w, b + t, b + t * .55 - w], ('leaf', 'leaf2', 'green')[(i + j) % 3], 'leaf')
    k.block((0, 0, .24), (.95, .32, .48))
