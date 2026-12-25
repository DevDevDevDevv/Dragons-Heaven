"""cityarms : the Gunsmith's, where weapons are sold. The same kit, paints and habits as cityjoiner.py.
A revolver as long as a wagon lies over the gate, cartridges as high as a room stand beside it. Inside: the long guns on the left wall, the
step in the light where the game puts the piece one looks at (arms_stand), what is swung and thrust on the right wall, sidearms and bombs behind
the counter (arms_desk), a barred store on the left and the gunsmith's own bench on the right.
The real weapons are hung up by the game (DHGunShow) at the marks arms_peg_<kind>_<n>: a new one is in the shop by itself. What is drawn here are
old pieces in the racks, in the glass cases and in the windows."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, cabinet, counter, carpet, poster, clock, lamp, plant, case, stool, ledger, till, scales, tray, tin, row, barrel, helmet, gear, bench, oilcan, tools, ladder
from cityhouses import foot, palm, crates
from citynew import inside, wall, boards, panel, daylight, pew, shade, tiles

CATALOG = {}
BRASS, COPPER, GUN, WALNUT, FELT = '#C79A48', '#B8673C', '#5E6266', '#6E452B', '#4F6B52'
PEGS = '#B4C6A2'                                                             # pale, so that dark steel and walnut stand out on it in the game's own light


def house(w, d, *kinds):
    def f(fn):
        CATALOG[fn.__name__] = dict(fn=fn, w=w, d=d, kinds=kinds, var=0)
        return fn
    return f


# ================================================================== what is shot, and what shoots
def cartridge(k, o, r, h, axis=(0, 0, 1), n=18, tip=COPPER):
    k.lathe([(r * 1.08, 0), (r * 1.08, h * .025), (r * .90, h * .04), (r * .90, h * .055), (r, h * .075), (r, h * .60), (r * .70, h * .69), (r * .70, h * .76)], BRASS, o, n, axis, 'metal')
    k.lathe([(r * .66, h * .755), (r * .66, h * .83), (r * .56, h * .90), (r * .34, h * .965), (r * .02, h)], tip, o, n, axis, 'metal', cap=False)


def slab(k, P, t, paint, kind='metal', y=0.):
    """a convex plate standing in x and z, t thick"""
    k.hull_free([(x, y + s * t / 2, z) for x, z in P for s in (-1, 1)], paint, kind)


def revolver(k, o, s=1., yaw=0., lit=False, n=24):
    """muzzle towards +x; twelve units long, the drum about the origin"""
    with k.push(o, yaw):
        S = lambda P: [(x * s, z * s) for x, z in P]
        ax = (1, 0, 0)
        for x0, x1, z0, z1, t in ((-.45, 3.45, 1.02, 1.36, .62), (-.45, 3.45, -1.42, -1.08, .70), (3.0, 3.75, -1.42, 1.36, .78), (-.85, 0., -1.42, 1.28, .86)):
            k.box(((x0 + x1) / 2 * s, 0, (z0 + z1) / 2 * s), ((x1 - x0) * s, t * s, (z1 - z0) * s), GUN, 'metal')
        k.lathe([(.86 * s, .02 * s), (1.05 * s, .10 * s), (1.05 * s, 2.72 * s), (.96 * s, 2.86 * s)], '#747A7E', (0, 0, 0), n, ax, 'metal')
        for i in range(6):                                                   # flutes, notches and the noses of six bullets
            a = TAU * i / 6 + PI / 2
            c, d = math.cos(a), math.sin(a)
            k.cyl((1.35 * s, 1.02 * s * math.cos(a + PI / 6), 1.02 * s * math.sin(a + PI / 6)), (2.88 * s, 1.02 * s * math.cos(a + PI / 6), 1.02 * s * math.sin(a + PI / 6)), .19 * s, 'charcoal', n=8)
            k.lathe([(.20 * s, 0), (.16 * s, .07 * s), (.02 * s, .13 * s)], COPPER, (2.85 * s, .64 * s * c, .64 * s * d), 8, ax, 'metal', cap=False)
        B = .62
        k.lathe([(.50 * s, 3.6 * s), (.50 * s, 4.1 * s), (.42 * s, 4.25 * s), (.40 * s, 8.9 * s), (.47 * s, 9.0 * s), (.47 * s, 9.4 * s), (.27 * s, 9.42 * s), (.27 * s, 9.1 * s)], GUN, (0, 0, B * s), 8 if n > 12 else 6, ax, 'metal', cap=False)
        k.lathe([(.27 * s, 9.12 * s), (.004, 9.12 * s)], 'lamp' if lit else 'dark', (0, 0, B * s), 12, ax, 'lamp' if lit else None, cap=False)
        k.box((6.3 * s, 0, (B + .46) * s), (5.4 * s, .20 * s, .14 * s), GUN, 'metal'), slab(k, S([(8.3, 1.14), (9.1, 1.14), (9.05, 1.52), (8.85, 1.52)]), .12 * s, BRASS)
        k.cyl((3.7 * s, 0, -.12 * s), (7.0 * s, 0, -.12 * s), .20 * s, '#747A7E', n=8, kind='metal'), k.ball((7.05 * s, 0, -.12 * s), .24 * s, BRASS, 8, 6, 'metal')
        for x in (3.95, 8.6):
            k.lathe([(.53 * s, x * s), (.53 * s, (x + .14) * s)], BRASS, (0, 0, B * s), 14, ax, 'metal', cap=True)
        # the grip: walnut between straps, a brass medal in it
        for A in ([(-.85, .95), (-.85, -1.42), (-1.9, -1.55), (-1.75, .35)], [(-.95, -1.42), (-1.9, -1.55), (-2.65, -3.0), (-1.35, -3.0)], [(-2.65, -3.0), (-1.35, -3.0), (-1.55, -4.05), (-3.05, -4.05)]):
            slab(k, S(A), .80 * s, WALNUT, 'paint'), slab(k, S([(x * .985 - .02, z) for x, z in A]), .30 * s, GUN)
        slab(k, S([(-1.50, -4.0), (-3.12, -4.0), (-3.2, -4.32), (-1.45, -4.32)]), .92 * s, BRASS)
        for q in (-1, 1):
            k.lathe([(.27 * s, 0), (.27 * s, .05 * s), (.12 * s, .07 * s)], BRASS, (-1.75 * s, q * .40 * s, -1.9 * s), 14, (0, q, 0), 'metal')
        slab(k, S([(-.95, 1.0), (-1.55, .95), (-2.0, 1.75), (-1.55, 1.85), (-1.1, 1.45)]), .26 * s, '#747A7E')                # the hammer
        k.ring((.75 * s, 0, -1.95 * s), .80 * s, .085 * s, BRASS, (0, 1, 0), 20, 6, 'metal'), slab(k, S([(.62, -1.42), (.92, -1.42), (.86, -2.1), (.55, -2.45), (.50, -2.35), (.66, -2.0)]), .14 * s, '#747A7E')


def longgun(k, o, yaw=0., pitch=0., L=1.15, kind=0, roll=0.):
    """an old piece: 0 a bolt gun, 1 a pump gun, 2 one with two barrels. The muzzle towards +x, the hand's place at the origin"""
    W = (WALNUT, '#8A5A34', '#5A3A28')[kind]
    with k.push(o, yaw, pitch, roll):
        slab(k, [(-.36, -.02), (-.36, -.15), (-.05, -.045), (.0, .02), (-.10, .035)], .036, W, 'paint'), slab(k, [(-.36, -.01), (-.375, -.01), (-.375, -.155), (-.36, -.155)], .04, 'charcoal')
        slab(k, [(-.06, .035), (.20, .045), (.20, -.03), (-.02, -.035)], .040, GUN)
        if kind == 2:
            for s in (-1, 1):
                k.cyl((.18, s * .014, .022), (L - .38, s * .014, .022), .0145, GUN, n=8, kind='metal')
            slab(k, [(.18, .0), (.46, .0), (.44, -.035), (.18, -.045)], .046, W, 'paint')
        else:
            k.cyl((.18, 0, .022), (L - .36, 0, .022), .014, GUN, .011, 8, 'metal'), k.box((L - .39, 0, .046), (.018, .006, .022), 'charcoal')
            if kind == 1:
                k.cyl((.18, 0, -.012), (L - .46, 0, -.012), .0125, 'charcoal', n=7), k.cyl((.30, 0, -.012), (.50, 0, -.012), .026, W, n=9)
            else:
                slab(k, [(.18, .012), (L - .62, .010), (L - .64, -.022), (.18, -.045)], .040, W, 'paint'), k.cyl((.08, 0, .03), (.075, -.075, .015), .006, '#8E9296', n=5), k.ball((.075, -.08, .013), .013, '#8E9296', 7, 5)
        k.ring((.035, 0, -.055), .030, .004, GUN, (0, 1, 0), 12, 4, 'metal'), k.cyl((.035, 0, -.03), (.03, 0, -.065), .004, 'charcoal', n=4)


def box_of(k, o, w, d, h, paint):
    """cartridges by the box, a label on its front"""
    x, y, z = o
    k.box((x, y, z + h / 2), (w, d, h), paint, 'goods'), k.box((x, y - d / 2 - .003, z + h * .5), (w * .62, .006, h * .5), 'cream', 'goods')


BOXES = ('red', 'ochre', FELT, 'indigo', 'red', BRASS, 'cream')


def _ammo(k, x, y, z, room, j, i):
    s = (i * 5 + j * 3) % 7
    if s < 5:
        p = BOXES[(j * 2 + i // 3) % 7]
        for q in range(max(1, min(4, int(room / .115)) - (i + j) % 3)):
            box_of(k, (x + .006 * ((q * 7 + i) % 3 - 1), y, z + .105 * q), .19, .24, .10, p)
    elif s == 5:
        tin(k, (x, y, z), .085, min(.24, room * .8), 'red' if j % 2 else FELT, BRASS)
    else:
        for q in range(3):
            cartridge(k, (x - .06 + .06 * q, y, z), .024, min(.24, room * .85), n=8)


def glasscase(k, o, w=1.9, d=.86, yaw=0.):
    """a case with a pane over it: two old sidearms and what goes in them, on felt"""
    with k.push(o, yaw):
        k.box((0, 0, .40), (w, d, .76), WALNUT, 'paint', solid=True), k.box((0, 0, .05), (w + .06, d + .06, .10), 'charcoal'), k.block((0, 0, .5), (w, d, 1.0))
        for s in (-1, 1):
            for i in range(2):
                k.box(((i - .5) * w * .48, s * (d / 2 + .012), .42), (w * .42, .03, .50), 'red' if s < 0 else 'wood2'), k.ball(((i - .5) * w * .48, s * (d / 2 + .04), .52), .02, 'bronze', 8, 5)
        k.box((0, 0, .795), (w - .05, d - .05, .02), FELT, 'cloth')
        for a in (-1, 1):
            for b in (-1, 1):
                k.box((a * (w / 2 - .02), b * (d / 2 - .02), .89), (.04, .04, .22), BRASS, 'metal')
            k.box((a * (w / 2 - .02), 0, 1.0), (.045, d, .04), BRASS, 'metal'), k.box((0, a * (d / 2 - .02), 1.0), (w, .045, .04), BRASS, 'metal'), k.box((0, a * (d / 2 - .012), .79), (w, .03, .05), BRASS, 'metal')
        with k.push((-w * .30, .06, .826), 0, 0, -90):                       # they lie on their sides, bore to the right
            revolver(k, (0, 0, 0), .030, 0, n=12)
        with k.push((w * .16, .10, .826), 0, 0, -90):
            revolver(k, (0, 0, 0), .023, 0, n=12)
        for i in range(9):
            cartridge(k, (-w * .34 + .055 * i, -d * .36, .806), .013 + .0016 * i, .05 + .011 * i, n=8)
        k.box((w * .30, -d * .30, .812), (.24, .12, .014), 'cream', 'goods')


def standrack(k, o, n=6, yaw=0., both=False):
    """old long guns standing in a row, butts in a trough, a chain through them"""
    with k.push(o, yaw):
        L = n * .20 + .12
        k.box((0, 0, .09), (L, .46 if both else .34, .18), 'wood'), k.box((0, 0, .19), (L - .08, .30, .02), FELT, 'cloth')
        for s in (-1, 1):
            k.box((s * (L / 2 - .03), 0, .60), (.06, .10, 1.2), 'wood'), k.ball((s * (L / 2 - .03), 0, 1.24), .045, BRASS, 9, 6, 'metal')
        k.box((0, 0, .92), (L, .07, .07), 'wood')
        for i in range(n):
            x = -L / 2 + .16 + .20 * i
            longgun(k, (x, -.075, .585), 90, -86, 1.18 + .10 * (i % 3), (0, 1, 0, 2, 0, 1)[i % 6])
        k.block((0, 0, .75), (L, .5, 1.5))


def target(k, o, r, stand=True, seed=0):
    """rings on a board that has been shot at; faces -y"""
    x, y, z = o
    for i, p in enumerate(('cream', 'charcoal', 'cream', 'charcoal', 'red')):
        k.lathe([(r * (1 - .2 * i), .004 * i), (.004, .004 * i)], p, (x, y, z), 28, (0, -1, 0), 'goods', cap=False)
    k.lathe([(r * 1.03, -.05), (r * 1.03, .002), (r * .98, .002)], 'wood', (x, y, z), 28, (0, -1, 0))
    q = np.random.default_rng(seed)
    for i in range(7):
        a, d = q.uniform(0, TAU), r * q.uniform(.05, .8)
        k.lathe([(r * .030, .022), (.002, .022)], 'dark', (x + math.cos(a) * d, y, z + math.sin(a) * d), 7, (0, -1, 0), cap=False)


def grille(k, x0, x1, z0, z1, y=0., step=.22, r=.016):
    """iron bars in the wall frame"""
    n = max(2, int(round((x1 - x0) / step)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        k.cyl((x, y, z0), (x, y, z1), r, 'charcoal', n=6)
    for z in (z0 + .04, z0 + (z1 - z0) * .5, z1 - .04):
        k.box(((x0 + x1) / 2, y, z), (x1 - x0 + .06, .05, .05), 'charcoal')


def pegboard(k, x, z, w, h, paint=PEGS):
    k.box((x, -.045, z), (w, .09, h), paint, 'goods')                          # thicker than the rail of the panelling behind it
    for s in (-1, 1):
        k.box((x + s * (w / 2 + .04), -.055, z), (.10, .11, h + .19), 'wood'), k.box((x, -.05, z + s * (h / 2 + .04)), (w + .17, .10, .09), 'wood')


def peg(k, kind, n, x, z, half, out=.13):
    """two brass hooks and a tag; the weapon lies across them. In the frame of the wall"""
    for s in (-1, 1):
        k.cyl((x + s * half, -.06, z - .055), (x + s * half, -out - .05, z - .055), .009, BRASS, n=6, kind='metal'), k.ball((x + s * half, -out - .055, z - .045), .015, BRASS, 7, 5, 'metal')
    k.box((x + half + .10, -.078, z - .10), (.10, .012, .055), 'cream', 'goods')
    k.mark('arms_peg_%s_%d' % (kind, n), (x, -out, z), 0)


# ================================================================== the house
@house(21.4, 18.4, 'arms')
def gunsmith(k, v):
    F = .30
    foot(k, 21.4, 18.4, 2.0, F)
    X, Y0, Y1, H = 9.4, -4.6, 9.0, 5.0
    W = 5.55
    with k.push((0, Y0, 0)):                                                 # the front: a gate, and a barred window on each side of it
        wall(k, 2 * X, H, .6, [(0, 3.2, 3.6), (-W, 4.6, 3.45, 1.15), (W, 4.6, 3.45, 1.15)], 'wall', F - .3)
        for s in (-1, 1):
            with k.push((s * W, 0, 0)):
                for q in (-1, 1):
                    k.box((q * 2.38, .20, 2.30), (.20, .84, 2.70), 'charcoal')
                k.box((0, .20, 3.52), (5.0, .88, .22), 'charcoal'), k.box((0, .02, 1.08), (5.2, .90, .14), 'trim'), k.block((0, .25, 2.3), (4.7, .16, 2.5))
                grille(k, -2.2, 2.2, 1.17, 3.40, -.02, .30, .02)
                for i in range(3):                                           # below the sill: iron plates with bolts
                    k.box((-1.55 + 1.55 * i, -.05, .60), (1.42, .10, .74), ('indigo', '#59628A', 'indigo')[i]), [k.ball((-1.55 + 1.55 * i + a * .60, -.11, .60 + b * .26), .035, 'bronze', 7, 5) for a in (-1, 1) for b in (-1, 1)]
                k.awning(0, 4.30, 5.2, 1.5, .62)
            # cartridges as high as a room: one pair at the gate, one at the corners
            for x, r, h in ((s * 2.15, .40, 5.3), (s * X, .52, 6.7)):
                k.lathe([(r * 1.35, F - .3), (r * 1.35, F + .22), (r * 1.18, F + .34)], 'wall3', (x, -.42, 0), 18), cartridge(k, (x, -.42, F + .34), r, h - .64, n=22), k.drum((x, -.42), r * 1.05, 0, h * .8)
                k.lathe([(r * 1.012, F + 1.9), (r * 1.012, F + 2.25)], 'red', (x, -.42, 0), 22, cap=False)
        k.box((0, .10, 3.78), (4.6, .95, .36), 'trim')
        k.board((0, -.42, 4.42), 4.0, .98, (4, 1, 4, 1))
        for s in (-1, 1):                                                    # leaves of the gate, iron on oak, folded back inwards
            with k.push((s * 1.56, .62, F), s * 8):
                k.box((s * -.05, .70, 1.62), (.12, 1.40, 3.2), 'wood'), k.block((s * -.05, .70, 1.62), (.16, 1.40, 3.2)), [k.box((s * -.05, .70, q), (.17, 1.36, .14), 'charcoal') for q in (.3, 1.6, 2.9)]
                [k.ball((s * -.14, .2 + .33 * i, q), .03, 'bronze', 6, 4) for i in range(4) for q in (.3, 1.6, 2.9)]
    for yaw in (90, -90):
        with k.push((0, (Y0 + Y1) / 2, 0), yaw):
            with k.push((0, -X, 0)):
                wall(k, Y1 - Y0 - 1.18, H, .6, (), 'wall2', F - .3)
                for x in (-4.6, 0, 4.6):
                    k.window(x, 3.98, 1.5, .72, 0)
                    grille(k, x - .7, x + .7, 3.64, 4.32, -.20, .28, .016)
                k.vent(5.6 if yaw > 0 else -5.6, 2.6, .55)
                for i in range(4):
                    k.box((-5.4 + 3.6 * i, -.06, 1.15), (.22, .16, 1.7), 'wall3')
    with k.push((0, Y1, 0), 180):
        wall(k, 2 * X, H, .6, (), 'wall2', F - .3)
        for x in (-6.4, -3.4, 3.4):
            k.window(x, 3.98, 1.4, .72, 0), grille(k, x - .65, x + .65, 3.64, 4.32, -.20, .28, .016)
        k.door(0, 1.7, 2.5, 0, 'indigo'), k.pipe([(-8.7, -.2, 0), (-8.7, -.2, 4.9)], .14)
        case(k, (2.2, -.7, F), 1.1, .7, .6, 'green'), case(k, (3.3, -.7, F), .8, .6, .5, 'red'), case(k, (2.3, -.7, F + .6), .9, .6, .45, 'wood2')
    # the roof: a terrace behind a parapet
    k.box((0, (Y0 + Y1) / 2, H + .17), (2 * X + .1, Y1 - Y0 + .1, .34), 'wall3', solid=True), k.rbox((0, (Y0 + Y1) / 2), (2 * X + .9, Y1 - Y0 + .9), .6, H - .06, H + .42, 'trim')
    R = H + .42
    for s in (-1, 1):
        k.box((s * 6.6, Y0 - .05, R + .28), (4.4, .34, .56), 'wall2'), k.box((s * 6.6, Y0 - .05, R + .60), (4.6, .44, .10), 'trim')
        k.rail([(s * (X + .05), Y0 + .5, R), (s * (X + .05), Y1, R)], .95, False, 1.8, solid=False)
    k.rail([(-X, Y1, R), (X, Y1, R)], .95, False, 1.8, solid=False)
    # the sign one sees from the bazaar: the revolver on its two iron trestles, a lantern in its muzzle
    s, zc = .66, R + 3.32
    x0 = -2.2
    k.box((0, Y0 + .05, R + .16), (9.6, 1.3, .32), 'wall3'), k.box((0, Y0 + .05, R + .35), (9.8, 1.4, .08), 'trim')
    revolver(k, (x0, Y0 + .02, zc), s, 0, True, 28)
    for x, z in ((x0 + 3.35 * s, zc - 1.40 * s), (x0 + 7.9 * s, zc + .17 * s)):
        for b in (-1, 1):
            k.cyl((x, Y0 + .02 + b * .12, z), (x, Y0 + .02 + b * .52, R + .35), .06, 'charcoal', n=7), k.cyl((x, Y0 + .02 + b * .12, z), (x - .55, Y0 + .02 + b * .40, R + .35), .045, 'charcoal', n=6)
        k.box((x, Y0 + .02, z + .02), (.34, .56, .10), 'charcoal')
    k.hull([(x0 + a, Y0 + b, z) for a in (-2.0 * s, 9.4 * s) for b in (-.35, .4) for z in (R, zc + 1.0 * s)])
    # the upper floor, where he lives
    U = (-1.0, 3.6)
    k.rbox(U, (10.4, 7.6), 1.4, R, R + 3.3, 'wall', solid=True), k.rbox(U, (11.0, 8.2), 1.6, R + 3.1, R + 3.6, 'trim')
    with k.push((U[0], U[1] - 3.8, R)):
        for i, x in enumerate((-3.2, 0, 3.2)):
            k.window(x, 1.75, 1.3, 1.6, (2, 4, 2)[i])
    for yaw, L in ((90, 5.2), (-90, 5.2), (180, 3.8)):
        with k.push((*U, R), yaw):
            with k.push((0, -L, 0)):
                for x in (-1.9, 1.9):
                    k.window(x, 1.75, 1.2, 1.5, (0, 3)[yaw == 180])
                if yaw == -90:
                    k.door(0, 1.3, 2.3, 0, 'red')
    T = R + 3.6
    k.lathe([(1.9, T), (1.9, T + 2.3)], 'clay2', (U[0] - 2.4, U[1] + .8, 0), 24, kind='wall'), k.drum((U[0] - 2.4, U[1] + .8), 1.9, T, T + 2.4)          # the powder tower: brick, hooped, a light copper hat that may fly off
    for q in (.35, 1.2, 2.05):
        k.ring((U[0] - 2.4, U[1] + .8, T + q), 1.93, .05, 'charcoal', n=28, m=6)
    k.lathe([(2.25, T + 2.25), (2.25, T + 2.42), (1.3, T + 3.4), (.35, T + 4.3), (.30, T + 4.7), (.44, T + 4.75), (.05, T + 5.5)], 'teal', (U[0] - 2.4, U[1] + .8, 0), 24)
    k.around((U[0] - 2.4, U[1] + .8, 0), 1.9, T + 1.55, 6, lambda i: k.box((0, -.03, 0), (.42, .12, .30), 'dark'))
    k.rail([(U[0] + a, U[1] + b, T) for a, b in ((.4, -3.7), (5.1, -3.7), (5.1, 3.7), (.4, 3.7))], .9, False, 1.9, solid=False)
    # the forge's chimney, black at its mouth
    C = (7.0, 6.6)
    k.rbox(C, (1.5, 1.5), .15, R, R + 5.2, 'clay2', solid=True), k.rbox(C, (1.9, 1.9), .15, R + 4.7, R + 5.0, 'wall3'), k.rbox(C, (1.52, 1.52), .15, R + 5.0, R + 5.5, 'soot')
    for a in (-.36, .36):
        k.lathe([(.26, 0), (.22, .7), (.27, .75), (.18, .75), (.17, .3)], 'soot', (C[0] + a, C[1], R + 5.5), 12)
    # a range on the roof: rings on a wall of sandbags
    with k.push((7.3, 2.1, R), -90 + 180):
        for j in range(4):
            for i in range(4 - j % 2):
                k.lathe([(.05, -.42), (.20, -.30), (.22, 0), (.20, .30), (.05, .42)], ('sand', 'cloth2')[(i + j) % 2], (-1.35 + .45 * (j % 2) + .9 * i, .25, .20 + .34 * j), 10, (1, 0, 0), 'goods', squash=.85)
        target(k, (0, -.10, 1.45), .75, seed=3), k.block((0, .2, .75), (3.7, .6, 1.5))
    # before the house: steps, a target on an iron arm that is read along the street, a pew, a palm
    k.stairs((0, -9.9, 0), 0, 6.0, F, .62)
    with k.push((-3.05, Y0 - .02, 3.70)):
        k.cyl((0, 0, .72), (0, -1.75, .72), .045, 'charcoal', n=6), k.cyl((0, 0, .10), (0, -1.1, .72), .03, 'charcoal', n=5)
        for yaw in (90, -90):
            with k.push((0, -1.15, .06), yaw):
                target(k, (0, -.03, 0), .50, seed=abs(yaw))
        for a in (-.25, .25):
            k.cyl((0, -1.15 + a, .72), (0, -1.15 + a, .48), .012, 'charcoal', n=4)
    for s in (-1, 1):
        with k.push((s * 6.2, -8.2, F)):
            pew(k, (0, 0, 0), 0, 2.2, 'indigo', True)
        k.cyl((s * 9.4, -8.6, F), (s * 9.4, -8.6, 4.2), .07, 'charcoal', n=8), k.lathe([(.22, 0), (.22, .12), (.09, .2)], 'wall3', (s * 9.4, -8.6, F), 12), k.pod((s * 9.4, -8.6, 4.5), .22), k.drum((s * 9.4, -8.6), .10, F, 4.2)
        plant(k, (s * 8.4, -8.3, F), 2.2, 'indigo'), k.block((s * 8.4, -8.3, F + .3), (.8, .8, .7))
    for i, (x, y) in enumerate(((3.5, -6.0), (4.15, -5.75))):                # kegs by the window
        barrel(k, (x, y, F), .30 - .03 * i, .80 - .1 * i, 'wood'), k.drum((x, y), .3, F, F + .8)
    gunsmith_inside(k, F, X - .6, Y0 + .6, Y1 - .6, H)


def gunsmith_inside(k, f, X, Y0, Y1, H):
    """the room: x -8.8 to 8.8, the street at Y0 -4.0, the back wall at Y1 8.4"""
    k.floor(-X, X, Y0 - 4.6, Y1, f)
    with inside(k):
        tiles(k, -X, X, Y0 - .5, Y1, f, 1.25, ('#8E857A', '#9A9084', '#82796E'))
        boards(k, -1.35, 1.35, Y0 - .5, 3.7, f + .006, ('wood', '#7E5838', '#94693F'), .27)      # planks where everybody walks
        with k.push((0, Y1, 0)):
            panel(k, 2 * X, f, 1.3, 'indigo')
        for yaw in (90, -90):
            with k.push((0, (Y0 + Y1) / 2, 0), yaw):
                with k.push((0, X, 0)):
                    panel(k, Y1 - Y0, f, 1.3, 'indigo')
                    for x in (-4.6, 0, 4.6):
                        daylight(k, x, 3.98, 1.4, .66)
        for y in np.linspace(Y0 + .5, Y1 - .4, 6):
            k.box((0, y, H - .16), (2 * X, .24, .32), 'wood')
        for x in (-4.6, 4.6):                                                # posts bound with iron carry the beams
            for y in (Y0 + .5 + (Y1 - Y0 - .9) * .4,):
                k.box((x, y, (f + H) / 2), (.30, .30, H - f), 'wood', solid=True), [k.box((x, y, z), (.34, .34, .10), 'charcoal') for z in (f + .3, 2.4, H - .5)], [k.cyl((x + s * .15, y, H - 1.0), (x + s * .95, y, H - .3), .06, 'wood', n=5) for s in (-1, 1)]

        # ---- the two windows: a stage each
        for s in (-1, 1):
            k.box((s * 5.55, Y0 + .55, f + .30), (4.6, 1.3, .60), 'wood', solid=True), k.box((s * 5.55, Y0 + .55, f + .615), (4.7, 1.4, .03), 'red', 'goods')
            k.light((s * 5.55, Y0 + .9, 3.1), 5.0, 90)
            for x in (-1.3, 1.3):
                shade(k, (s * 5.55 + x, Y0 + .5, H - .3), .17, 1.05, 'charcoal')
        with k.push((-5.55, Y0 + .55, f + .63)):                             # long guns like the rays of a sun, a drum of shells before them
            for i in range(5):
                a = -90 + (i - 2) * 24
                longgun(k, (.30 * math.sin(math.radians((i - 2) * 24)), .22, .42), 0, a, 1.25, (0, 2, 1, 2, 0)[i])
            k.lathe([(.34, 0), (.34, .30), (.30, .34)], 'charcoal', (0, .22, 0), 20), k.ring((0, .22, .18), .35, .018, BRASS, n=22, m=5, kind='metal')
            for i in range(6):
                cartridge(k, (-1.9 + .20 * i, -.1 + .12 * (i % 2), 0), .045 + .008 * i, .30 + .07 * i, n=12)
            for i in range(6):
                cartridge(k, (.90 + .20 * i, -.1 + .12 * (i % 2), 0), .085 - .008 * i, .65 - .07 * i, n=12)
        with k.push((5.55, Y0 + .55, f + .63)):                              # helmets on posts, kegs, a revolver on a cushion
            for i, x in enumerate((-1.7, -1.05)):
                k.lathe([(.14, 0), (.05, .04), (.04, .62 - .18 * i), (.10, .66 - .18 * i)], 'wood', (x, .12, 0), 12), helmet(k, (x, .12, .66 - .18 * i), .15, ('green', 'ochre')[i])
            k.box((.15, -.05, .10), (1.05, .62, .20), 'plum', 'cloth'), k.box((.15, -.05, .22), (.92, .50, .06), 'rose', 'cloth')
            with k.push((-.02, .02, .30), 0, 0, -62):
                revolver(k, (0, 0, 0), .062, 0, n=18)
            barrel(k, (1.35, .22, 0), .24, .58, 'wood'), barrel(k, (1.85, .10, 0), .19, .44, 'wood2'), tray(k, (1.05, -.30, 0), .50, .34, 'wood2'), [cartridge(k, (.90 + .075 * i, -.38 + .08 * j, .05), .022, .13, n=8) for i in range(5) for j in range(3)]

        # ---- the left wall: long guns, real ones on the pegs, drawers of cartridges under them
        with k.push((-X, 0, f), 90):
            pegboard(k, .2, 2.18, 6.4, 1.92)
            k.box((.2, -.075, 2.18), (.06, .03, 1.92), 'wood')
            for c, kind in ((-1.45, 'rifle'), (1.85, 'shotgun')):
                for i in range(4):
                    peg(k, kind, i, c, 2.88 - .44 * i, .24)
            cabinet(k, (.2, -.24, 0), 6.2, .46, .96, 4, 14, 'wood', 'bronze', 'wood2')
            for i in range(9):
                box_of(k, (-2.7 + .22 * (i % 5) + (4.0 if i > 4 else 0), -.24, .99), .19, .22, .10, BOXES[i % 7])
            k.light((.2, -1.9, 2.9), 6.5, 210)
            for x in (-1.6, 1.8):
                shade(k, (x, -1.25, H - f - .3), .20, .85, 'charcoal')
        standrack(k, (-5.35, -1.35, f), 6, 0), standrack(k, (-5.35, 1.15, f), 6, 0)

        # ---- the step in the light, a wall of its own behind it: here lies whatever one looks at
        S = (X - 2.05, -1.0)
        with k.push((X, S[1], f), -90):
            k.box((0, -.05, 1.62), (3.5, .10, 2.7), 'cream', 'goods'), k.box((0, -.08, 3.02), (3.8, .16, .14), 'wood'), [k.box((s * 1.80, -.07, 1.5), (.14, .14, 3.0), 'wood') for s in (-1, 1)]
            for i, p in enumerate(('#D8C49A', 'cream', '#D8C49A', '#C98A78')):
                k.lathe([(1.20 - .32 * i, .001 * i), (.004, .001 * i)], p, (0, -.103, 1.70), 34, (0, -1, 0), 'goods', cap=False)
        k.lathe([(1.02, 0), (1.02, .12), (.95, .15)], 'wood', (*S, f), 30), k.lathe([(.93, .152), (.01, .152)], '#8E857A', (*S, f), 30, cap=False), k.ring((*S, f + .07), 1.03, .02, 'bronze', n=32, m=5)
        k.lathe([(.44, .15), (.44, .20), (.20, .28), (.15, .45), (.15, .74), (.24, .84), (.52, .90), (.54, .95)], GUN, (*S, f), 24, kind='metal'), k.lathe([(.52, .955), (.01, .955)], FELT, (*S, f), 24, kind='cloth', cap=False), k.ring((*S, f + .93), .545, .016, BRASS, n=26, m=5, kind='metal')
        k.drum(S, 1.0, f, f + .15), k.drum(S, .54, f, f + .96)
        k.mark('arms_stand', (*S, f + .96), -90)
        k.light((S[0] - 1.3, S[1], 2.9), 5.5, 220)
        for s in (-1, 1):
            shade(k, (S[0] - .7, S[1] + s * 1.0, H - .3), .20, .75, 'red')

        # ---- the right wall behind it: what is swung and thrust
        with k.push((X, 0, f), -90):
            pegboard(k, -2.75, 1.98, 3.3, 2.34, '#E6C68C')
            for i in range(5):
                peg(k, 'melee', i, -2.75, 2.92 - .46 * i, .42, .16)
            k.box((-2.75, -.22, .30), (3.2, .42, .60), 'wood', solid=True), k.box((-2.75, -.22, .62), (3.3, .48, .05), 'trim')
            k.light((-2.75, -1.8, 2.9), 5.5, 180)
            shade(k, (-2.75, -1.2, H - f - .3), .20, .85, 'charcoal')

        # ---- glass cases left and right of the way
        glasscase(k, (-2.55, .15, f), 1.9, .86, 90), glasscase(k, (2.75, .15, f), 1.9, .86, -90)
        carpet(k, (0, -.2, f + .004), 2.0, 4.6, ('red', 'cream', 'indigo'), flat=True)

        # ---- the counter, and behind it sidearms on felt, bombs on their shelf, cartridges to the ceiling
        with k.push((0, Y1, f)):
            k.box((0, -.03, 3.06), (5.9, .06, .10), 'wood')
            for c, kind in ((-1.42, 'pistol'), (1.42, 'revolver')):
                pegboard(k, c, 2.18, 2.5, 1.32)
                for i in range(4):
                    peg(k, kind, i, c + (i % 2 - .5) * 1.20, 2.55 - .62 * (i // 2), .055, .11)
            cabinet(k, (0, -.26, 0), 5.7, .50, .92, 4, 12, 'wood', 'bronze', 'wood2')
            k.box((0, -.20, 1.17), (5.6, .36, .04), 'wood'), [k.box((x, -.20, 1.07), (.05, .32, .20), 'wood') for x in (-2.75, -1.4, 1.4, 2.75)]
            for i in range(4):
                x = -.84 + .56 * i
                k.lathe([(.12, 0), (.12, .015), (.07, .03)], BRASS, (x, -.22, 1.19), 14, kind='metal'), k.mark('arms_peg_grenade_%d' % i, (x, -.22, 1.22), 0)
            for i in range(5):
                for s in (-1, 1):
                    _ammo(k, s * (1.35 + .30 * i), -.20, 1.19, .28, i, i + (s > 0) * 2)
            for s in (-1, 1):
                a, b = (3.05, 4.55)
                shelves(k, min(s * a, s * b), max(s * a, s * b), -.02, 0, 3.1, 6, row(_ammo, .235, .04), .46)
            clock(k, (0, -.04, 3.62), .32)
            for s in (-1, 1):                                                # two old pieces crossed over the clock
                longgun(k, (s * -.62, -.12, 3.28), 0 if s > 0 else 180, -30, 1.6, 2)
            k.light((0, -1.5, 2.9), 6.0, 210)
        with k.push((0, 4.75, f)):
            zc = counter(k, 0, 0, 6.0, 0, 'indigo', 'trim', .74)
            till(k, (-2.45, .04, zc)), ledger(k, (-1.55, .02, zc), 180), scales(k, (2.45, .10, zc)), tin(k, (2.80, -.12, zc), .06, .13, 'red')
            k.box((.40, -.02, zc + .010), (1.70, .56, .018), FELT, 'cloth')    # one lies open on the cloth, being cleaned
            with k.push((.15, .06, zc + .045), 8, 0, -90):
                revolver(k, (0, 0, 0), .034, 0, n=14)
            for i in range(6):
                cartridge(k, (.95 + .06 * i, -.16, zc + .02), .015, .085, n=8)
            k.cyl((.75, .17, zc + .03), (1.20, .10, zc + .03), .008, 'steel', n=5), k.ball((1.20, .10, zc + .03), .018, 'cream', 7, 5), oilcan(k, (1.40, .14, zc + .02), .045, 'red')
            k.mark('arms_desk', (-.2, -1.15, 0), 180), k.post('sell', (-.2, .98, 0), 0, 'merchant', 'parts', 'desk'), k.post('buy', (1.75, -1.2, 0), 180, 'customer', '', 'desk', True)
            for x in (-1.9, 0, 1.9):
                shade(k, (x, -.05, H - f - .3), .22, 1.15, 'green')
            k.light((0, -.4, 2.7), 6.5, 130)

        # ---- the store on the left: behind bars, what nobody may touch
        G = (-X, -4.75, 5.15)                                                # from, to, its front
        with k.push((0, G[2], f)):
            grille(k, -X + .05, -6.95, 0, 2.9, 0, .16, .014), grille(k, -5.75, G[1], 0, 2.9, 0, .16, .014)
            with k.push((-6.95, 0, 0), 0):                                   # its door, shut, with a lock as big as a hand
                grille(k, .06, 1.12, .04, 2.6, -.04, .15, .014), k.box((1.02, -.08, 1.15), (.20, .08, .26), 'bronze'), k.box((1.02, -.13, 1.12), (.025, .02, .07), 'dark')
            k.box((-6.77, 0, 2.93), (2 * (X - 6.77), .10, .10), 'charcoal'), k.block(((-X + G[1]) / 2, 0, 1.5), (X + G[1], .12, 3.0))
        with k.push((G[1], 0, f), 90):
            grille(k, G[2], Y1 - .05, 0, 2.9, 0, .16, .014), k.box(((G[2] + Y1) / 2, 0, 2.93), (Y1 - G[2], .10, .10), 'charcoal'), k.block(((G[2] + Y1) / 2, 0, 1.5), (Y1 - G[2], .12, 3.0))
        for x, y, w, d, h, p in ((-8.1, 7.7, 1.1, .8, .6, 'green'), (-8.15, 7.75, .95, .7, .5, 'green'), (-6.9, 7.8, .9, .8, .7, 'wood2'), (-8.2, 6.7, .9, .8, .5, 'red')):
            case(k, (x, y, f + (.6 if (x, y) == (-8.15, 7.75) else 0)), w, d, h, p)
        for i, (x, y) in enumerate(((-5.45, 7.85), (-6.05, 7.9), (-5.7, 7.35))):
            barrel(k, (x, y, f), .28, .74, ('wood', 'wood2', 'wood')[i]), k.lathe([(.12, .745), (.004, .745)], 'red', (x, y, f), 12, kind='goods', cap=False)
        for i in range(4):
            cartridge(k, (-8.5 + .30 * i, 5.75, f), .11, .95 - .12 * (i % 2), n=14)
        k.block((-7.0, 7.6, f + .5), (3.4, 1.5, 1.0)), lamp(k, -6.7, 6.4, H - .3, 1.3, .17), k.light((-6.7, 6.4, 2.9), 4.2, 70)

        # ---- the gunsmith's own corner on the right: bench, forge, wheel
        with k.push((7.0, Y1, f)):
            bench(k, (0, -.02, 0), 3.0, 'indigo'), tools(k, (0, -.04, 2.0), 2.9, 1.15)
            k.post('work', (-.1, -1.85, 0), 180, 'worker', '', 'bench', False)
            shade(k, (0, -1.0, H - f - .3), .24, 1.2, 'green'), k.light((0, -1.5, 2.7), 5.0, 110)
        with k.push((X, 4.85, f), -90):                                      # the forge under its hood
            k.box((0, -.55, .42), (1.5, 1.0, .84), 'clay2', solid=True), k.box((0, -.55, .87), (1.6, 1.1, .08), 'charcoal'), k.box((0, -.55, .925), (.95, .60, .04), 'dark')
            for i in range(14):
                k.ball((-.36 + .12 * (i % 7), -.42 - .22 * (i // 7) - .03 * (i % 3), .95), .055, 'lamp' if i % 3 == 0 else 'red' if i % 3 == 1 else 'soot', 7, 5, 'lamp' if i % 3 == 0 else 'goods')
            k.hull_free([(a * .85, y, 1.95) for a in (-1, 1) for y in (-1.15, -.02)] + [(a * .30, y, 2.75) for a in (-1, 1) for y in (-.62, -.02)], 'charcoal', 'metal'), k.box((0, -.32, 3.6), (.56, .56, 1.8), 'charcoal'), k.box((0, -.58, 1.95), (1.76, 1.18, .07), 'bronze')
            k.light((0, -1.3, 1.5), 3.4, 55)
        with k.push((5.35, 5.35, f), 40):                                    # a grindstone in its trough
            for s in (-1, 1):
                k.cyl((s * .20, -.30, 0), (s * .16, 0, .78), .030, 'wood', n=6), k.cyl((s * .20, .30, 0), (s * .16, 0, .78), .030, 'wood', n=6)
            k.lathe([(.32, -.055), (.34, -.04), (.34, .04), (.32, .055)], 'steel', (0, 0, .78), 24, (1, 0, 0)), k.cyl((-.30, 0, .78), (.30, 0, .78), .018, 'charcoal', n=6), k.box((0, 0, .36), (.24, .62, .16), 'rust'), k.block((0, 0, .55), (.6, .75, 1.1))

        # ---- people who look, and the lamps over the way
        k.post('look', (-6.9, -.1, f), 90 + 180, '', '', None, True), k.post('look', (-6.7, 2.6, f), 90 + 180, '', '', None, True), k.post('look', (X - 1.5, 2.3, f), 90, '', '', None, True), k.post('look', (1.55, .3, f), 90, '', '', None, True)
        for x, y in ((0, -2.2), (0, 1.2), (-6.9, -2.2)):
            lamp(k, x, y, H - .3, 1.0, .19)
        k.light((0, -1.0, 3.3), 9.0, 240), k.light((0, 2.6, 3.2), 6.5, 130)
    k.way((0, -10.8), (0, -7.6), (0, -4.0), (0, -.8), (0, 2.7), wide=.5), k.way((0, 2.7), (1.6, 3.2), wide=.35), k.way((0, 2.7), (-3.7, 3.2), (-6.9, 2.6), wide=.4), k.way((0, 2.7), (4.4, 3.0), (7.2, 2.4), wide=.35)
