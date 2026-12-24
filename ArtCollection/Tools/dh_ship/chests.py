"""chests.py : the strong boxes she opens, as a box and a lid of their own, and small models of what lies in them.
   chests.py -- look <out.png>      all of it in one picture
   chests.py -- meshes              writes SM_DH_S_chest_<a|b|c>, .._lid_<a|b|c> and SM_DH_S_find_<item> beside the rooms (Environment/Ship/Inside)
The box: its middle on the floor, opened from +x, L deep, W wide, H high, as plan.py places it. The lid: its zero is the hinge at the back edge, so the game
only has to turn it. A find lies on its own zero. Item names are those of catalogue.json; Marks, Cloth (a garment) and Paper besides.
Read by DHChest.cpp: L, HINGE and TRAY stand there too."""
import math
import os
import sys
W_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [W_, os.path.join(os.path.dirname(W_), 'dh_city')]
import bpy
import numpy as np
import citykit
from citykit import Kit, PI, TAU, V, rot
from inside_shell import sweep, BONE, BRASS, SOOT, WARM, REDS

citykit.EXP = os.path.join(citykit.ROOT, 'ArtCollection', 'Environment', 'Ship', 'Inside')
L, W, H = .6, 1., .7
WALL, T = H * .62, .032
HINGE = (-L / 2, 0., H * .635)
TRAY = .285                                                                  # how high above the floor the things lie: she and the view look down on them
PAINTS = dict(a=('#6F7A55', '#5E684A'), b=('#7C4A34', '#683D2B'), c=('#5F7386', '#4F6172'))
LINING, LINING2 = '#C2A77C', '#A98C63'
INK = '#3A302B'


def kit(seed=7):
    k = Kit(seed)
    k.zones, k.indoor, k.quiet = (), 1, 1
    return k


def box(which):
    k = kit()
    c, c2 = PAINTS[which]
    # four walls of two boards each, a floor, and the tray with its lining
    for s in (-1, 1):
        for z, h, q in ((.02 + WALL * .25, WALL * .49, c), (.02 + WALL * .74, WALL * .47, c2)):
            k.box((s * (L / 2 - T / 2), 0, z - .01), (T, W, h), q)
            k.box((0, s * (W / 2 - T / 2), z - .01), (L - 2 * T, T, h), q)
    k.box((0, 0, .02), (L - .01, W - .01, .04), c2)
    k.box((0, 0, TRAY - .01), (L - 2 * T, W - 2 * T, .02), LINING, 'goods')
    for s in (-1, 1):                                                         # the lining goes up the walls and is folded over the edge
        k.box((s * (L / 2 - T - .006), 0, (TRAY + WALL) / 2), (.012, W - 2 * T, WALL - TRAY), LINING2, 'goods')
        k.box((0, s * (W / 2 - T - .006), (TRAY + WALL) / 2), (L - 2 * T - .02, .012, WALL - TRAY), LINING2, 'goods')
    for s in (-1, 1):                                                         # an iron rim, corners, runners
        k.box((s * (L / 2 - T / 2), 0, WALL), (T + .012, W + .012, .02), 'bronze')
        k.box((0, s * (W / 2 - T / 2), WALL), (L - 2 * T, T + .012, .02), 'bronze')
        for q in (-1, 1):
            k.box((s * (L / 2 - .02), q * (W / 2 - .02), .05), (.07, .07, .10), 'bronze')
        k.box((0, s * W * .34, .012), (L + .03, .06, .024), INK)
        k.box((L / 2 + .006, s * W * .34, WALL / 2), (.03, .09, WALL - .03), 'bronze')
        k.box((-L / 2 - .006, s * W * .34, WALL / 2), (.03, .09, WALL - .03), 'bronze')
        for z in (.09, WALL - .07):
            k.lathe([(.017, 0), (.014, .010)], BRASS, (L / 2 + .02, s * W * .34, z), 8, (1, 0, 0), 'metal')
        k.ring((0, s * (W / 2 + .02), H * .42), .07, .014, 'bronze', (0, 1, 0), 12, 5, arc=(180, 360))
        k.cyl((-L / 2 - .014, s * W * .34 - .05, HINGE[2] - .006), (-L / 2 - .014, s * W * .34 + .05, HINGE[2] - .006), .015, BRASS, n=8, kind='metal')
    k.box((L / 2 + .014, 0, WALL - .055), (.034, .16, .09), BRASS, 'metal')    # the lower half of the lock
    k.lathe([(.018, 0), (.018, .008)], SOOT, (L / 2 + .031, 0, WALL - .065), 8, (1, 0, 0), 'dark')
    return k


def lid(which):
    """zero is the hinge; closed it lies over +x"""
    k = kit()
    c, c2 = PAINTS[which]
    n, up = 9, H * .34
    a = np.linspace(0, PI, n)

    def arc(r, h, y):
        return [(L / 2 - math.cos(q) * r, y, .004 + math.sin(q) * h) for q in a]
    for j in range(4):                                                        # four staves along the curve would be straight lines: the boards run across, so the lid is cut in width
        y0, y1 = -W / 2 + W * j / 4, -W / 2 + W * (j + 1) / 4 - (.004 if j < 3 else 0)
        P = arc(L / 2, up, y0) + arc(L / 2, up, y1) + arc(L / 2 - T, up - T, y0) + arc(L / 2 - T, up - T, y1)
        F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1) for i in range(n - 1)]
        F += [(i, 2 * n + i, 2 * n + i + 1, i + 1) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]
        F += [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
        k.add(P, F, (c, c2)[j % 2])
    P = arc(L / 2 - T - .003, up - T - .003, -W / 2 + T) + arc(L / 2 - T - .003, up - T - .003, W / 2 - T)      # the lining under it, seen from below
    k.add(P, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], LINING2, 'goods')
    for s in (-1, 1):
        y0, y1 = s * (W / 2 + .003), s * (W / 2 - T)
        P = arc(L / 2 + .001, up + .001, y0) + arc(L / 2 - T, up - T, y1)
        k.add(P, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [(n - 1, 2 * n - 1, n, 0)], c2)
        k.box((L / 2, y0 - s * T / 2, .006), (L, T, .014), 'bronze')
        P = [(x, y, z) for y in (s * W * .34 - .045, s * W * .34 + .045) for r in (.016, -.002) for x, _, z in arc(L / 2 + r, up + r, 0)]
        k.add(P, [(i, i + 1, 2 * n + i + 1, 2 * n + i) for i in range(n - 1)] + [(n + i, 3 * n + i, 3 * n + i + 1, n + i + 1) for i in range(n - 1)]
              + [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]
              + [(0, 2 * n, 3 * n, n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)], 'bronze')
    k.box((L - T / 2, 0, .010), (T + .012, W, .020), 'bronze')
    k.box((T / 2, 0, .010), (T + .012, W, .020), 'bronze')
    k.box((L + .020, 0, .030), (.026, .11, .11), BRASS, 'metal')               # the hasp, and what the hands take hold of
    k.box((L + .036, 0, -.020), (.012, .05, .05), BRASS, 'metal')
    k.cyl((L + .045, -.03, .055), (L + .045, .03, .055), .010, INK, n=8)
    return k


# ---------------------------------------------------------------------------------------------- what lies in it
FINDS = {}


def find(f):
    FINDS[f.__name__] = f
    return f


@find
def Bandage(k):
    """a roll of linen with its end hanging out, and a tin of salve"""
    for i, r in enumerate((.062, .052, .040, .026)):
        k.cyl((-.075 - .001 * i, -.03, .062), (.055 + .002 * i, -.03, .062), r, ('#F1E9D4', '#DACDAF')[i % 2], n=16, kind='goods')
    k.box((-.01, .055, .008), (.128, .11, .008), '#F1E9D4', 'goods', R=rot(0, 0, -5))
    k.box((-.01, -.03, .1245), (.035, .034, .003), REDS), k.box((-.01, -.03, .125), (.012, .054, .003), REDS)
    k.lathe([(.040, 0), (.042, .012), (.042, .030), (.038, .036)], '#3F7A4A', (.120, .02, 0), 16)
    k.lathe([(.028, .036), (.028, .039)], '#F1E9D4', (.120, .02, 0), 14, kind='goods')


@find
def Water(k):
    """a flat round flask in felt, its cap on a chain"""
    k.lathe([(.03, -.034), (.078, -.030), (.094, -.012), (.094, .012), (.078, .030), (.03, .034)], '#5F7386', (0, 0, .100), 20, (0, 1, 0), 'goods')
    k.ring((0, 0, .100), .095, .007, '#7C4A34', (0, 1, 0), 22, 5)
    k.cyl((0, 0, .185), (0, 0, .222), .020, 'steel', n=12, kind='metal'), k.lathe([(.027, .218), (.027, .240), (.020, .248), (.001, .250)], BRASS, n=12, kind='metal')
    k.lathe([(.036, 0), (.030, .004)], BRASS, (0, -.034, .100), 14, (0, -1, 0), 'metal')
    sweep(k, [(.085, 0, .14), (.13, 0, .10), (.12, .02, .02), (.06, .05, .010), (-.04, .06, .010)], [.007] * 5, '#7C4A34', n=5)


@find
def Rounds(k):
    """a leather pouch, open, with cartridges in it, and two beside it"""
    k.rbox((0, 0), (.17, .085), .025, 0, .100, '#7C4A34', .008, solid=False)
    k.rbox((0, 0), (.182, .097), .028, .078, .092, '#5E3726', .003, solid=False)
    for i in range(5):
        for j in (-1, 1):
            x = -.060 + .030 * i
            k.cyl((x, j * .019, .09), (x, j * .019, .134), .0125, BRASS, n=9, kind='metal')
            k.lathe([(.0115, 0), (.009, .014), (.003, .024)], '#A5533A', (x, j * .019, .134), 9)
    for y, t in ((-.085, 12), (-.115, -16)):
        with k.push((0, y, .013), t):
            k.cyl((-.045, 0, 0), (.018, 0, 0), .0125, BRASS, n=9, kind='metal'), k.lathe([(.0115, 0), (.009, .016), (.003, .028)], '#A5533A', (.018, 0, 0), 9, (1, 0, 0))


@find
def Plate(k):
    """two plates of a mech, cut out, with rivets"""
    for z, t, c in ((.012, -8, '#6F8088'), (.040, 11, '#8E9EA4')):
        with k.push((0, 0, z), t):
            k.prism([(-.125, -.075), (.080, -.075), (.125, -.030), (.125, .075), (-.085, .075), (-.125, .040)], -.011, .011, c, .004, 'metal', solid=False)
            for x, y in ((-.100, -.052), (.066, -.052), (.102, .052), (-.074, .052)):
                k.lathe([(.011, .010), (.008, .017)], BRASS, (x, y, 0), 8, kind='metal')
            if z > .02:
                k.box((.0, .0, .0125), (.16, .022, .003), REDS)


@find
def Alloy(k):
    """three light bars, stacked"""
    for i, (y, z) in enumerate(((-.040, 0), (.040, 0), (.0, .044))):
        w, h, l = .034, .042, .098
        P = [(sx * (l - (.010 if q else 0)), y + sy * (w - (.010 if q else 0)), z + q * h) for q in (0, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        k.add(P, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(a, (a + 1) % 4, 4 + (a + 1) % 4, 4 + a) for a in range(4)], ('#A9C6CE', '#B8D2D8', '#CFE3E4')[i], 'metal')
    k.box((0, 0, .0865), (.05, .026, .002), '#4F7480')


@find
def Gear(k):
    """a drive gear lying on a smaller one"""
    for (x, y, z), R, n, h, c in (((.055, .045, 0), .066, 11, .026, '#8E7446'), ((-.012, -.008, .027), .098, 15, .030, BRASS)):
        P = []
        for i in range(n):
            for a, r in ((-.32, R * .84), (-.20, R), (.20, R), (.32, R * .84)):
                q = TAU * (i + a) / n
                P.append((x + r * math.cos(q), y + r * math.sin(q)))
        k.prism(P, z, z + h, c, .003, 'metal', solid=False)
        k.lathe([(R * .62, h), (R * .60, h + .004), (R * .34, h + .004), (R * .34, h + .012), (R * .20, h + .012)], '#6E5A38', (x, y, z), 18, kind='metal')
        k.lathe([(R * .19, h + .013), (R * .01, h + .0135)], SOOT, (x, y, z), 10, kind='dark')


@find
def Lens(k):
    """a ground lens in its brass ring, leaning on a cloth"""
    with k.push((0, 0, .092), 0, -16):
        k.ring((0, 0, 0), .078, .012, BRASS, (1, 0, 0), 26, 7, 'metal')
        k.lathe([(.002, -.022), (.030, -.019), (.056, -.011), (.073, 0), (.056, .011), (.030, .019), (.002, .022)], '#8FD0D2', n=22, axis=(1, 0, 0))
        k.lathe([(.012, .021), (.002, .0225)], '#F4FBF2', (.0, .024, .026), 10, (1, 0, 0), 'lamp')
        for q in (0, 120, 240):
            a = math.radians(q + 90)
            k.box((0, .084 * math.cos(a), .084 * math.sin(a)), (.03, .018, .018), '#6E5A38', 'metal')
    k.rbox((-.012, 0), (.13, .16), .04, 0, .012, '#7E2B27', .004, solid=False, kind='goods')


@find
def Notes(k):
    """a thick notebook with a strap, loose sheets and a pencil"""
    k.box((0, 0, .008), (.150, .205, .006), '#4A5E6E'), k.box((.003, 0, .028), (.138, .192, .034), '#EADFC0', 'goods'), k.box((0, 0, .048), (.150, .205, .006), '#4A5E6E')
    k.box((-.073, 0, .028), (.008, .205, .044), '#3C4D5B')
    k.box((.012, .012, .0535), (.13, .175, .003), '#F1E9D4', 'goods', R=rot(9))
    k.box((0, -.055, .029), (.156, .020, .053), '#7C4A34')
    k.box((.02, .025, .0565), (.075, .0035, .002), INK, R=rot(9)), k.box((.02, .045, .0565), (.06, .0035, .002), INK, R=rot(9)), k.box((.01, .065, .0565), (.07, .0035, .002), REDS, R=rot(9))
    k.cyl((-.05, .02, .063), (.045, .075, .063), .006, '#D9A93A', n=6)


@find
def Orders(k):
    """folded orders with the seal of the Empire, bound with a ribbon"""
    for i in range(3):
        k.box((.004 * i, -.004 * i, .006 + .009 * i), (.135, .205, .007), ('#D8C9A2', '#E4D6B4', '#EFE5C8')[i], 'goods', R=rot(4 * i - 3))
    k.box((0, 0, .030), (.146, .022, .006), REDS, 'goods', R=rot(5)), k.box((0, 0, .0305), (.022, .215, .006), REDS, 'goods', R=rot(5))
    k.lathe([(.034, .030), (.036, .036), (.030, .042), (.022, .042), (.021, .038), (.002, .038)], '#8E2A22', n=14)
    k.lathe([(.010, .038), (.006, .043)], '#C24A38', n=6)


@find
def Marks(k):
    """coins: two stacks and some beside them"""
    r = np.random.default_rng(4)
    for x, y, n in ((-.035, -.02, 7), (.035, .015, 4), (-.01, .055, 2), (.075, -.045, 1), (-.085, .035, 1), (.02, -.075, 1)):
        for i in range(n):
            a, b = r.normal(0, .0022, 2)
            k.lathe([(.029, 0), (.031, .002), (.031, .007), (.028, .009)], ('#D9A93A', '#C2933A', '#E3BC58')[int(r.integers(3))], (x + a, y + b, .0095 * i), 14, kind='metal')
        k.lathe([(.018, .0092), (.017, .0102)], '#8E6B2A', (x + a, y + b, .0095 * (n - 1)), 6, kind='metal')


@find
def Cloth(k):
    """a garment, folded, with a belt round it"""
    for i, (z, c) in enumerate(((.0, '#8E7A54'), (.028, '#A58D62'), (.056, '#B79E70'))):
        k.rbox((0, .004 * i), (.215 - .012 * i, .275 - .012 * i), .035, z, z + .027, c, .010, solid=False, kind='goods')
    k.box((0, .02, .043), (.223, .034, .092), '#5E3726'), k.box((.0, .02, .090), (.044, .050, .006), BRASS, 'metal')
    k.prism([(-.055, -.13), (.055, -.13), (.075, -.05), (0, -.075), (-.075, -.05)], .080, .094, '#7E6A46', .004, 'goods', solid=False)


@find
def Paper(k):
    """a sheet with writing, rolled at its ends"""
    k.box((0, 0, .012), (.17, .20, .003), '#EFE5C8', 'goods')
    for s in (-1, 1):
        k.cyl((-.088, s * .105, .016), (.088, s * .105, .016), .015, '#E0D2AC', n=10, kind='goods'), k.cyl((-.0885, s * .105, .016), (.0885, s * .105, .016), .008, '#B79E70', n=8, kind='goods')
    for i in range(6):
        k.box((-.006 + .010 * (i % 2), -.062 + .024 * i, .0145), (.115 - .03 * (i == 5), .005, .002), INK if i else REDS)


def names():
    out = {}
    for q in PAINTS:
        out['SM_DH_S_chest_' + q] = lambda q=q: box(q)
        out['SM_DH_S_chest_lid_' + q] = lambda q=q: lid(q)
    for n, f in FINDS.items():
        def one(f=f):
            k = kit()
            f(k)
            return k
        out['SM_DH_S_find_' + n] = one
    return out


def look(path):
    import mathutils
    import inside as I
    k = kit(3)
    k.box((1.2, 0, -.05), (9, 9, .1), '#6E665C')
    k.build('floor', False)

    def put(n, at, R=rot()):
        o = names()[n]().build(n, False)
        o = o if hasattr(o, 'location') else bpy.data.objects[n]
        M = np.eye(4)
        S = np.diag([1, -1, 1.])
        M[:3, :3], M[:3, 3] = S @ R @ S, S @ np.asarray(at, float)
        o.matrix_world = mathutils.Matrix(M.tolist())
        o.name = n + '.'
    lie = ['Bandage', 'Rounds', 'Gear', 'Lens', 'Notes', 'Marks']
    for i, (q, a) in enumerate((('a', 0), ('b', 104), ('c', 60))):
        x = i * 1.25
        R = rot(-90)
        put('SM_DH_S_chest_' + q, (x, 0, 0), R)
        put('SM_DH_S_chest_lid_' + q, R @ np.array(HINGE) + (x, 0, 0), R @ rot(0, -a))
        if i == 1:
            for j, n in enumerate(lie):
                put('SM_DH_S_find_' + n, R @ np.array((-.11 + .22 * (j % 2), -.31 + .31 * (j // 2), TRAY)) + (x, 0, 0), R @ rot(20 * j - 40))
    for j, n in enumerate(FINDS):
        put('SM_DH_S_find_' + n, (-.55 + .335 * j, -.95, 0), rot(-60))
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 24, True, 2
    sc.render.resolution_x, sc.render.resolution_y = 1700, 1000
    sc.view_settings.view_transform = 'Standard'
    m = bpy.data.materials['M_DH_City']
    I.shine(m)
    m.use_backface_culling = True
    for at, e in (((-.5, -3, 3), 150), ((3.2, -2, 2.4), 90)):
        q = bpy.data.lights.new('l', 'POINT')
        q.energy, q.color, q.shadow_soft_size = e, (1, .9, .75), .3
        o = bpy.data.objects.new('l', q)
        o.location = (at[0], -at[1], at[2])
        sc.collection.objects.link(o)
    wd = bpy.data.worlds.new('w')
    sc.world = wd
    b = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND')
    b.inputs[0].default_value, b.inputs[1].default_value = (.5, .6, .75, 1), .6
    c = bpy.data.cameras.new('c')
    c.lens = 42
    o = bpy.data.objects.new('c', c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location = (1.25, 3.9, 2.5)
    o.rotation_euler = (mathutils.Vector((1.25, .35, .16)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'look':
        look(a[1])
    else:
        for n, f in names().items():
            if len(a) > 1 and not any(q in n for q in a[1].split(',')):
                continue
            k = f()
            k.col = []
            k.build(n)
            print(n, sum(len(q) - 2 for q in k.f), 'triangles')
