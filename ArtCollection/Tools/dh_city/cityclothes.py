"""cityclothes : the House of Cloth, where one buys clothes. The same kit, paints and habits as citynew.py.
A giant spool stands on its roof, its red thread runs through a needle as high as the house and down to the sign over the door.
Inside: figures in the windows, racks, shelves, a loom, booths to change in and a step before three mirrors, where the game puts whoever tries something on
(marks: clothes_desk, clothes_stand)."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, FILL, cabinet, counter, carpet, poster, clock, lamp, plant, case, stool, ledger, till, bolt, folded, basket, curtain, pick, CLOTH, pot
from cityhouses import foot, roof_kit, bay, sides, palm
from citynew import house as _house, inside, wall, boards, panel, daylight, chair, sofa, pew, plinth, flying_line

CATALOG = {}


def house(w, d, *kinds):
    def f(fn):
        CATALOG[fn.__name__] = dict(fn=fn, w=w, d=d, kinds=kinds, var=0)
        return fn
    return f


# ================================================================== clothes
def legs(k, top, z0, w=.085, gap=.095, y=0.):
    for s in (-1, 1):
        k.lathe([(w * .82, z0), (w * .95, .45), (w * 1.15, .74), (w * 1.05, .92)], top, (s * gap, y, 0), 10, kind='goods')
    k.lathe([(.12, .80), (.165, .88), (.155, .98)], top, (0, y, 0), 14, kind='goods', squash=.72)


def boots(k, paint, high=.30, sole='charcoal'):
    for s in (-1, 1):
        k.lathe([(.062, .05), (.060, .12), (.076, high * .8), (.088, high), (.075, high)], paint, (s * .095, 0, 0), 10, kind='goods')
        k.hull_free([(s * .095 + a * p, y, z) for a in (-1, 1) for p, y, z in ((.055, .07, .03), (.055, .07, .13), (.055, -.05, .13), (.05, -.16, .09), (.045, -.18, .03))], paint, 'goods')
        k.box((s * .095, -.05, .017), (.125, .27, .034), sole)


def torso(k, paint, hem=.90, wide=0., front=None, belt=None, collar=None, sleeves=True, cuff=None, arm=None):
    """a jacket or shirt on a figure's body: hem is how far down it hangs, wide how much it flares there"""
    P = [(.165 + wide, hem), (.160 + wide * .5, (hem + 1.05) / 2), (.140, 1.06), (.168, 1.24), (.172, 1.36), (.120, 1.45), (.058, 1.49)]
    k.lathe(P, paint, (0, 0, 0), 18, kind='goods', squash=.70)
    if front:                                                                # the strip with its buttons
        k.hull_free([(a * w, -(q * .70 + .004) - e, z) for a in (-1, 1) for w, q, z in ((.030, .162 + wide, hem + .01), (.026, .142, 1.06), (.026, .168, 1.24), (.022, .160, 1.38)) for e in (0, .008)], front, 'goods')
        [k.ball((0, -.128 - .004 * (i % 2), 1.10 + .075 * i), .011, 'bronze', 6, 4) for i in range(4)]
    if belt:
        k.lathe([(.149, 1.02), (.146, 1.085)], belt, (0, 0, 0), 18, kind='goods', cap=False, squash=.72), k.box((0, -.112, 1.052), (.055, .02, .055), 'bronze')
    if collar:
        k.lathe([(.075, 1.43), (.094, 1.50), (.082, 1.505), (.060, 1.46)], collar, (0, 0, 0), 14, kind='goods', cap=False)
    for s in (-1, 1):
        a, b, c = (s * .165, 0, 1.385), (s * .235, .01, 1.13), (s * .225, -.075, .90)
        if sleeves:
            k.ball(a, .063, paint, 10, 7, 'goods'), k.cyl(a, b, .060, paint, .052, 10, 'goods'), k.ball(b, .053, paint, 9, 6, 'goods'), k.cyl(b, c, .052, paint, .046, 10, 'goods')
            if cuff:
                k.cyl((s * .2262, -.062, .938), c, .051, cuff, .051, 10, 'goods')
            k.cyl(c, (s * .223, -.09, .86), .028, arm or 'wood2', .022, 8, 'goods' if arm else None), k.ball((s * .222, -.10, .825), .040, arm or 'wood2', 8, 6, 'goods' if arm else None, 1.25)
        else:
            k.ball(a, .052, 'wood2', 10, 7), k.cyl(a, b, .040, 'wood2', .034, 9), k.cyl(b, c, .034, 'wood2', .026, 9), k.ball((s * .222, -.095, .86), .036, 'wood2', 8, 6, None, 1.25)


def hat(k, o, style, paint, band='red'):
    x, y, z = o
    if style == 0:                                                           # a wide brim against the sun
        k.lathe([(.225, .015), (.20, 0), (.104, .02), (.098, .10), (.070, .135), (.004, .125)], paint, o, 20, kind='goods', cap=False), k.lathe([(.224, .012), (.10, .012)], paint, o, 20, kind='goods', cap=False), k.lathe([(.1055, .024), (.1030, .055)], band, o, 18, kind='goods', cap=False)
    elif style == 1:                                                         # a cap with a peak
        k.lathe([(.108, 0), (.118, .055), (.088, .105), (.004, .118)], paint, o, 16, kind='goods', cap=False), k.lathe([(.110, 0), (.112, .026)], band, o, 16, kind='goods', cap=False)
        k.hull_free([(x + a * p, y + q, z + h) for a in (-1, 1) for p, q, h in ((.085, -.07, .012), (.085, -.07, .0), (.05, -.185, -.012), (.05, -.185, -.02))], band, 'goods')
    else:                                                                    # a desert hood that falls on the shoulders
        k.lathe([(.205, -.24), (.150, -.17), (.122, -.06), (.122, .02), (.085, .09), (.004, .115)], paint, o, 16, kind='goods', cap=False, squash=.92), k.lathe([(.124, .000), (.124, .028)], band, o, 16, kind='goods', cap=False, squash=.92)


def scarf(k, paint, stripe='cream', tail=True):
    k.ring((0, -.005, 1.475), .082, .036, paint, (0, .12, 1), 16, 7, 'goods')
    if tail:
        k.box((.062, -.150, 1.30), (.085, .022, .34), paint, 'goods', R=rot(0, 0, -6)), k.box((.062, -.166, 1.18), (.088, .012, .035), stripe, 'goods', R=rot(0, 0, -6))


def figure(k, o, yaw=0., top='red', bottom='indigo', shoe='wood', **q):
    """a dressmaker's figure in full dress; faces -y. q: hem wide front belt collar cuff glove sleeves | cape hat (style, paint, band) scarf bag vest boot_high"""
    with k.push(o, yaw):
        k.lathe([(.27, 0), (.27, .025), (.24, .04)], 'wood', (0, 0, 0), 18), k.cyl((0, .10, .03), (0, .06, 1.0), .014, 'bronze', n=6)
        with k.push((0, 0, .04)):
            legs(k, bottom, .20), boots(k, shoe, q.get('high', .30))
            torso(k, top, q.get('hem', .90), q.get('wide', 0.), q.get('front'), q.get('belt'), q.get('collar'), q.get('sleeves', True), q.get('cuff'), q.get('glove'))
            if q.get('vest'):
                k.lathe([(.168, .97), (.150, 1.07), (.178, 1.24), (.180, 1.36), (.135, 1.44)], q['vest'], (0, 0, 0), 16, kind='goods', cap=False, squash=.72), [k.box((a * .075, -.128, 1.14), (.075, .03, .085), q['vest'], 'goods') for a in (-1, 1)]
            if q.get('cape'):
                k.lathe([(.335, .62), (.300, .80), (.262, 1.10), (.215, 1.36), (.135, 1.46), (.072, 1.50)], q['cape'], (0, .015, 0), 20, kind='goods', squash=.80), k.lathe([(.338, .625), (.325, .69)], q.get('hemline', 'cream'), (0, .015, 0), 20, kind='goods', cap=False, squash=.805)
            if q.get('bag'):
                k.tube([(-.14, -.03, 1.43), (.02, -.150, 1.20), (.17, -.08, .98)], .013, 'wood', 6, 'goods', False), k.box((.215, -.02, .90), (.09, .20, .16), q['bag'], 'goods'), k.box((.263, -.02, .93), (.012, .205, .09), 'wood', 'goods')
            k.cyl((0, 0, 1.46), (0, 0, 1.56), .042, 'wood2', n=10), k.lathe([(.045, 1.52), (.078, 1.60), (.088, 1.68), (.070, 1.755), (.004, 1.785)], 'wood2', (0, -.008, 0), 14, squash=1.12)
            if q.get('scarf'):
                scarf(k, *q['scarf'])
            if q.get('hat'):
                s, p, b = q['hat']
                hat(k, (0, -.005, 1.695 if s < 2 else 1.70), s, p, b)
        k.block((0, 0, .9), (.52, .42, 1.8))


OUTFITS = (
    dict(top='red', bottom='#5B4636', shoe='#6B4A30', hem=.66, wide=.07, front='cream', belt='#4A3526', collar='red', cuff='cream', glove='#6B4A30', hat=(0, 'ochre', 'red')),
    dict(top='cream', bottom='indigo', shoe='#3E3530', vest='teal', scarf=('ochre', 'red'), bag='#8A5A34'),
    dict(top='ochre', bottom='#6E6A4A', shoe='#7A5232', cape='sand', hemline='red', hat=(2, 'sand', 'red')),
    dict(top='green', bottom='#4F5136', shoe='#2F2A26', hem=.80, wide=.02, front='#5F6A40', belt='#3A2E24', collar='green', hat=(1, 'green', '#3A3F2A'), glove='#3A2E24', high=.38),
    dict(top='indigo', bottom='cream', shoe='#6B4A30', hem=.55, wide=.10, front='bronze', belt='red', collar='cream', cuff='bronze'),
    dict(top='#B98B52', bottom='#4F5D73', shoe='#5A3E28', vest='#4F5D73', hat=(1, '#4F5D73', 'ochre'), glove='ochre', scarf=('red', 'cream', False)),
    dict(top='rose', bottom='plum', shoe='#5A3E28', hem=.78, wide=.05, front='cream', collar='cream', scarf=('teal', 'cream'), bag='red'),
    dict(top='cream', bottom='#7C6A4C', shoe='#6B4A30', cape='teal', hemline='ochre', scarf=('red', 'cream', False)))


def hung(k, x, y, z, style, paint, trim='cream', turn=0.):
    """something on a hanger; the rail runs along x at z, the garment hangs across it"""
    with k.push((x, y, z), turn):
        k.ring((0, 0, -.015), .022, .005, 'steel', (1, 0, 0), 8, 4), k.cyl((0, 0, -.03), (0, 0, -.075), .005, 'steel', n=4), k.hull_free([(a, b, c) for a in (-.012, .012) for b, c in ((-.20, -.135), (0, -.07), (.20, -.135), (0, -.105))], 'wood2', 'paint')
        if style == 3:                                                       # trousers folded over it
            k.hull_free([(a, b, c) for c, t in ((-.12, .03), (-.80, .036)) for a in (-t, t) for b in (-.13, .13)], paint, 'goods')
            return
        L = (.98, .66, .60)[style]
        w = (.27, .235, .22)[style]
        k.hull_free([(a * t, b * q, c) for a in (-1, 1) for b in (-1, 1) for t, q, c in ((.020, .05, -.075), (.036, .205, -.135), (.045, .20, -.36), (.052, w, -L))], paint, 'goods')
        for s in (-1, 1):
            k.hull_free([(a * t, s * b, c) for a in (-1, 1) for t, b, c in ((.030, .175, -.125), (.038, .225, -.15), (.036, .30, -(.68 if style < 2 else .34)), (.036, .225, -(.70 if style < 2 else .36)))], paint, 'goods')
            style < 2 and k.box((0, s * .262, -.665), (.080, .082, .05), trim, 'goods', R=rot(0, 0, s * 6))
        k.box((0, 0, -L + .035), (.112, 2 * w + .006, .035), trim, 'goods') if style == 0 else None
        k.box((0, 0, -.10), (.055, .12, .035), trim, 'goods')


def rail(k, o, w, yaw=0., what=(0, 1), paints=CLOTH, h=1.62, wheels=True):
    """a clothes rail on two feet with a shelf for shoes below"""
    with k.push(o, yaw):
        for s in (-1, 1):
            k.cyl((s * w / 2, 0, .05), (s * w / 2, 0, h), .022, 'bronze', n=8), k.box((s * w / 2, 0, .06), (.06, .56, .05), 'wood'), k.ball((s * w / 2, 0, h + .03), .038, 'red', 8, 6)
        k.cyl((-w / 2, 0, h - .03), (w / 2, 0, h - .03), .018, 'bronze', n=8), k.box((0, 0, .16), (w - .06, .34, .03), 'wood2')
        n = int((w - .3) / .135)
        for i in range(n):
            if k.r.random() < .05:
                continue
            hung(k, -w / 2 + .16 + (w - .32) * (i + .5) / n, 0, h - .03, what[(i // 4) % len(what)], paints[(i // 2 + i // 5) % len(paints)], ('cream', 'ochre', 'cream', 'bronze')[(i // 3) % 4], float(k.r.uniform(-7, 7)))
        for i in range(int(w / .42)):
            shoes(k, (-w / 2 + .25 + i * .42, 0, .175), ('#6B4A30', '#3E3530', 'red', '#8A5A34')[i % 4], .20 if i % 3 else .10)
        k.block((0, 0, h / 2), (w + .06, .52, h))


def shoes(k, o, paint, high=.2, yaw=0.):
    with k.push(o, yaw):
        for s in (-1, 1):
            x = s * .062
            k.lathe([(.040, .03), (.046, high * .8), (.052, high), (.040, high)], paint, (x, .05, 0), 9, kind='goods'), k.hull_free([(x + a * p, y, z) for a in (-1, 1) for p, y, z in ((.040, .09, .015), (.042, .02, .085), (.036, -.10, .055), (.034, -.125, .012))], paint, 'goods'), k.box((x, -.015, .008), (.085, .225, .018), 'charcoal')


def _wear(k, x, y, z, room, j, i):
    """what lies on the shelves: folded shirts, hats, boots, gloves in boxes"""
    s = (i + j * 2) % 5
    if s in (0, 3):
        folded(k, (x, y, z), .32, .32, int(min(room * .8, .34) / .062), [pick(k, CLOTH) for _ in range(6)])
    elif s == 1:
        hat(k, (x, y, z + .02), int(k.r.integers(0, 2)), pick(k, ('ochre', 'sand', 'green', 'teal', 'cream')), pick(k, ('red', 'indigo', 'charcoal')))
    elif s == 2:
        shoes(k, (x, y - .02, z), pick(k, ('#6B4A30', '#3E3530', '#8A5A34', 'red')), min(.24, room * .7))
    else:
        k.box((x, y, z + .06), (.30, .28, .12), pick(k, ('red', 'teal', 'cream', 'ochre'))), k.box((x, y, z + .13), (.32, .30, .035), pick(k, ('cream', 'indigo'))), k.box((x, y - .152, z + .06), (.10, .006, .05), 'paper', 'goods')


WEAR = rooms.row(_wear, .40, .04)


# ================================================================== signs
def button(k, c, r, paint='red', rim='cream', axis=(0, -1, 0)):
    """a button as big as a wheel, sewn on with a cross of thread"""
    k.lathe([(r, 0), (r * 1.04, r * .10), (r * .98, r * .20), (r * .84, r * .20), (r * .78, r * .12), (.004, r * .12)], paint, c, 30, axis), k.lathe([(r * .975, r * .205), (r * .855, r * .205)], rim, c, 30, axis, cap=False)
    x, y, z = c
    q = r * .26
    for a in (-1, 1):
        for b in (-1, 1):
            k.lathe([(r * .125, r * .125), (.004, r * .125)], 'dark', (x + a * q, y, z + b * q), 12, axis, cap=False), k.ring((x + a * q, y - r * .125, z + b * q), r * .14, r * .025, rim, (0, 1, 0), 14, 5)
        k.cyl((x - q, y - r * .16, z + a * -q), (x + q, y - r * .16, z + a * q), r * .055, rim, n=7, kind='goods')


def spool(k, o, r, h, thread='red', turns=13):
    x, y, z = o
    k.lathe([(r, 0), (r * 1.02, h * .05), (r * .98, h * .10), (r * .62, h * .17), (r * .60, h * .83), (r * .98, h * .90), (r * 1.02, h * .95), (r, h), (r * .30, h), (r * .28, h * .97), (.01, h * .97)], 'wood2', o, 28), k.drum((x, y), r, z, z + h)
    for q in (.05, .95):
        k.ring((x, y, z + h * q), r * 1.02, h * .018, 'bronze', n=28, m=6)
    t = h * .68 / turns
    for i in range(turns):
        k.ring((x, y, z + h * .16 + t * (i + .5)), r * (.70 + .055 * math.sin(PI * (i + .5) / turns)), t * .62, thread if i % 4 else '#9C4630', (.03 * (-1) ** i, .02, 1), 28, 6, 'goods')


def needle(k, a, b, r):
    """from the point a to the head b, with an eye"""
    a, b = V(*a), V(*b)
    d = (b - a) / np.linalg.norm(b - a)
    L = np.linalg.norm(b - a)
    k.lathe([(.01, 0), (r * .55, L * .10), (r, L * .35), (r, L * .80)], 'steel', a, 12, d)
    u = V(1, 0, 0) - d * d[0]
    u /= np.linalg.norm(u)
    e = a + d * L * .885
    n = 16
    P = [e + u * math.cos(t) * r * 1.35 + d * math.sin(t) * L * .095 for t in np.linspace(0, TAU, n + 1)]
    k.tube([tuple(p) for p in P], r * .62, 'steel', 8), k.lathe([(r * 1.2, 0), (r * .8, L * .022), (.02, L * .035)], 'steel', a + d * L * .975, 10, d)
    return e


def shears(k, c, s):
    """a tailor's shears hung on a bracket, read along the street; c is their pin"""
    x, y, z = c
    for a in (-1, 1):
        with k.push(c, 90, 0, 0), k.push((0, a * .02 * s, 0), R=rot(0, a * 13, 0)):
            k.hull_free([(p * s * a, q * .022 * s, h * s) for q in (-1, 1) for p, h in ((-.07, .06), (.07, .05), (.055, -.55), (-.03, -1.05), (-.07, -.5))], 'steel', 'metal'), k.cyl((0, 0, .02 * s), (-a * .10 * s, 0, .42 * s), .055 * s, 'red', n=8), k.ring((-a * .16 * s, 0, .66 * s), .20 * s, .055 * s, 'red', (0, 1, 0), 18, 7)
    k.lathe([(.075 * s, -.08 * s), (.075 * s, .08 * s)], 'bronze', c, 12, (1, 0, 0))


def mirror(k, x, z0, w, h):
    """a tall glass in a frame; faces -y at y = 0"""
    k.box((x, -.03, z0 + h / 2), (w + .16, .06, h + .16), 'wood'), k.box((x, -.066, z0 + h / 2), (w, .012, h), '#B9C9C6', 'paint')
    for q, t in ((-.22, .07), (-.08, .03), (.25, .05)):
        k.add([(x + w * q - t, -.0735, z0 + h * .12), (x + w * q + t, -.0735, z0 + h * .12), (x + w * q + t + w * .22, -.0735, z0 + h * .90), (x + w * q - t + w * .22, -.0735, z0 + h * .90)], [(0, 1, 2, 3)], '#DCE6E2', 'goods')
    k.ring((x, -.05, z0 + h + .10), .09, .022, 'bronze', (0, 1, 0), 14, 6)


def loom(k, o, yaw=0.):
    """a floor loom with a carpet half done; the weaver sits at -y"""
    with k.push(o, yaw):
        for s in (-1, 1):
            for y in (-.55, .65):
                k.box((s * 1.1, y, 1.0), (.10, .12, 2.0), 'wood')
            k.box((s * 1.1, .05, 1.96), (.12, 1.5, .10), 'wood'), k.box((s * 1.1, .05, .55), (.10, 1.3, .10), 'wood'), k.box((s * 1.1, .05, .10), (.12, 1.5, .10), 'wood')
        k.cyl((-1.15, -.55, .78), (1.15, -.55, .78), .075, 'wood2', n=10), k.cyl((-1.15, .65, .80), (1.15, .65, .80), .11, 'cream', n=12, kind='goods'), k.box((0, .05, 1.96), (2.2, .10, .12), 'wood2'), k.box((0, -.55, 1.96), (2.3, .08, .10), 'wood2')
        for i, (p, a, b) in enumerate((('red', -.55, -.42), ('cream', -.42, -.38), ('indigo', -.38, -.24), ('ochre', -.24, -.20), ('red', -.20, -.02))):
            k.box((0, (a + b) / 2, .865), (1.9, b - a, .012), p, 'goods')
        for i in range(36):
            x = -.93 + 1.86 * i / 35
            k.cyl((x, -.02, .866), (x, .62, .90 + .012 * (i % 2)), .0045, 'cream', n=3, kind='goods')
        for y, p in ((.10, 'teal'), (.24, 'red')):
            k.box((0, y, 1.18), (2.0, .03, .05), p), k.box((0, y, .66), (2.0, .03, .05), p), [k.cyl((-.9 + .15 * i, y, .68), (-.9 + .15 * i, y, 1.16), .004, 'cream', n=3) for i in range(13)], [k.cyl((s * .6, y, 1.2), (s * .6, .05, 1.92), .007, 'charcoal', n=4) for s in (-1, 1)]
        k.box((0, -.06, 1.05), (2.06, .07, .10), 'wood2'), k.box((0, -.06, .72), (2.06, .06, .08), 'wood'), [k.box((s * 1.0, -.06, 1.42), (.05, .05, .75), 'wood') for s in (-1, 1)]
        k.box((0, -.05, .32), (1.2, .06, .04), 'wood2'), [k.box((x, -.2, .12), (.10, .7, .03), 'wood2', R=rot(0, 0, 9)) for x in (-.3, 0, .3)]
        k.block((0, .10, 1.0), (2.3, 1.3, 2.0))


def sewing(k, o, yaw=0.):
    """a treadle machine on its table; whoever works at it sits at -y"""
    with k.push(o, yaw):
        k.box((0, 0, .74), (1.25, .55, .05), 'wood2')
        for s in (-1, 1):
            k.box((s * .52, 0, .37), (.05, .46, .72), 'charcoal'), k.box((s * .52, 0, .03), (.07, .56, .05), 'charcoal')
        k.box((0, -.02, .14), (.55, .34, .03), 'charcoal'), k.ring((.40, .02, .42), .21, .018, 'charcoal', (1, 0, 0), 20, 6), k.cyl((.40, .02, .21), (.40, .02, .63), .010, 'charcoal', n=5)
        k.box((.05, .06, .785), (.62, .24, .05), 'charcoal'), k.box((.28, .06, .92), (.10, .11, .26), 'charcoal'), k.box((.04, .06, 1.03), (.52, .10, .09), 'charcoal'), k.box((-.19, .06, .93), (.08, .09, .16), 'charcoal'), k.cyl((-.19, .06, .79), (-.19, .06, .9), .008, 'steel', n=5), k.ring((.37, .06, .98), .085, .016, 'bronze', (1, 0, 0), 14, 6)
        k.box((.04, .004, 1.03), (.34, .008, .025), 'bronze'), k.lathe([(.03, 0), (.012, .02), (.012, .07), (.03, .09)], 'red', (.12, .06, 1.075), 10, kind='goods')
        k.sheet([(-.60, -.16, .775), (.18, -.16, .775)], [(-.60, -.33, .30), (.16, -.33, .32)], 'teal', 5, .02, 'goods', .012, .02), k.box((-.21, 0, .775), (.76, .33, .012), 'teal', 'goods')
        k.block((0, 0, .5), (1.25, .56, 1.0))


# ================================================================== the house
@house(26, 23, 'clothes')
def clothier(k, v):
    F = .30
    foot(k, 25.4, 22.2, 2.2, F)
    X, Y0, Y1, H = 10.4, -6.4, 9.2, 5.3
    with k.push((0, Y0, 0)):                                                 # the front: a gate between two windows as wide as a room, open to the street
        wall(k, 2 * X, H, .6, [(0, 3.4, 3.9), (-6.2, 5.6, 3.75, 1.0), (6.2, 5.6, 3.75, 1.0)], 'wall', F - .3)
        for s in (-1, 1):
            with k.push((s * 6.2, 0, 0)):
                for q in (-1, 1):
                    k.box((q * 2.86, .22, 2.375), (.20, .86, 2.95), 'wood')
                    k.box((q * .95, .25, 2.375), (.09, .16, 2.75), 'wood')
                k.box((0, .22, 3.82), (6.02, .90, .22), 'wood'), k.box((0, .02, .94), (6.3, .90, .14), 'trim'), k.box((0, .25, 3.12), (5.5, .10, .08), 'wood'), k.block((0, .25, 2.4), (5.6, .16, 2.8))
                for i in range(3):                                           # coloured panes over the crossbar
                    k.box((-1.86 + 1.86 * i, .25, 3.44), (1.72, .03, .54), ('red', 'ochre', 'teal')[i if s < 0 else 2 - i], 'lamp')
                k.box((0, -.06, .52), (5.4, .10, .56), 'teal'), [k.box((-1.8 + 1.8 * i, -.12, .52), (1.45, .05, .36), 'cream') for i in range(3)]
                k.awning(0, 4.62, 6.5, 1.9)
            k.box((s * 1.86, .10, 2.05), (.34, .92, 4.1), 'trim'), k.lathe([(.30, F), (.30, .7), (.19, .95), (.17, 3.4), (.30, 3.8), (.34, 4.15)], 'ivory', (s * 2.62, -.34, 0), 14), k.drum((s * 2.62, -.34), .24, F, 4.1), k.lathe([(.198, 1.3), (.195, 1.75)], 'red', (s * 2.62, -.34, 0), 14, cap=False)
            for q in range(4):                                               # tape round the posts, marked like a tailor's
                k.ring((s * 2.62, -.34, 2.15 + .24 * q), .182, .035, 'ochre', (.16 * s, .1, 1), 16, 5, 'goods')
            k.lathe([(.55, F - .3), (.55, .9), (.42, 1.2), (.40, H - .5), (.55, H - .1), (.62, H + .1)], 'wall3', (s * X, .25, 0), 16), k.drum((s * X, .25), .45, 0, H)
        k.box((0, .10, 4.06), (4.1, .95, .34), 'trim')
        k.board((0, -.36, 4.66), 5.2, .80, (0, 0, 4, 1))
        for s in (-1, 1):                                                    # leaves of the gate, folded back inwards
            with k.push((s * 1.66, .62, F), s * 8):
                k.box((s * -.05, .72, 1.75), (.10, 1.44, 3.45), 'red'), k.block((s * -.05, .72, 1.75), (.14, 1.44, 3.5)), [k.box((s * -.05, .72, q), (.15, 1.40, .10), 'bronze') for q in (.3, 1.4, 3.1)], k.box((s * -.05, .72, 2.25), (.13, .9, 1.2), 'glass', 'glass')
    for yaw in (90, -90):
        with k.push((0, (Y0 + Y1) / 2, 0), yaw):
            with k.push((0, -X, 0)):
                wall(k, Y1 - Y0 - 1.18, H, .6, (), 'wall2', F - .3)
                for x in (-5.4, -1.8, 1.8, 5.4):
                    k.window(x, 2.95, 1.5, 2.0, 2)
                k.vent(7.0 if yaw > 0 else -7.0, 4.5, .55)
    with k.push((0, Y1, 0), 180):
        wall(k, 2 * X, H, .6, (), 'wall2', F - .3)
        for x in (-8, -4.4, 4.4, 8):
            k.window(x, 3.2, 1.3, 1.6, 0)
        k.door(0, 1.8, 2.6, 0, 'green'), k.pipe([(-9.7, -.2, 0), (-9.7, -.2, 5.2)], .14)
        case(k, (2.4, -.8, F), 1.2, .8, .8, 'wood2'), case(k, (3.5, -.8, F), .8, .7, .6, 'red'), [bolt(k, (-2.6 - .3 * i, -.35, F + .75), .13, 1.5, CLOTH[i], 'cream', (0, .12, 1)) for i in range(4)], k.block((-3.0, -.4, F + .7), (1.3, .5, 1.4))
    # its roof is a terrace: cloth dries there, and the workshop stands on it
    k.box((0, (Y0 + Y1) / 2, H + .17), (2 * X + .1, Y1 - Y0 + .1, .34), 'wall3', solid=True), k.rbox((0, (Y0 + Y1) / 2), (2 * X + 1.0, Y1 - Y0 + 1.0), .7, H - .06, H + .42, 'trim')
    R = H + .42
    k.rail([(-X - .1, Y1, R), (-X - .1, Y0 - .1, R), (-2.6, Y0 - .1, R)], .95, False, 1.7, solid=False), k.rail([(2.6, Y0 - .1, R), (X + .1, Y0 - .1, R), (X + .1, Y1, R)], .95, False, 1.7, solid=False)
    # the crest over the gate: a button as big as a wagon's wheel in a round gable
    with k.push((0, Y0 - .15, R)):
        k.half_moon(0, 0, 2.7, 3.1, 0, .55, 'wall', 'wall', 21), k.half_moon(0, 0, 2.95, 3.35, .08, .45, 'trim', None, 21), k.hull([(2.9 * math.cos(a), y, 3.3 * math.sin(a)) for a in np.linspace(0, PI, 9) for y in (0, .5)])
        button(k, (0, -.02, 1.42), 1.12, 'red', 'cream')
        for s in (-1, 1):
            k.pod((s * 3.4, .1, .95), .24), k.cyl((s * 3.4, .1, 0), (s * 3.4, .1, .6), .05, 'charcoal', n=6)
    U = (0, 3.7)
    k.rbox(U, (14.6, 9.6), 1.6, R, R + 3.7, 'wall', solid=True), k.rbox(U, (15.3, 10.3), 1.8, R + 3.45, R + 3.95, 'trim')
    with k.push((U[0], U[1] - 4.8, R)):
        for i, x in enumerate((-5.0, -2.5, 2.5, 5.0)):
            k.window(x, 1.9, 1.5, 1.9, (4, 2, 2, 4)[i])
        k.door(0, 1.6, 2.4, 1, 'teal')
    for yaw, L in ((90, 7.3), (-90, 7.3), (180, 4.8)):
        with k.push((*U, R), yaw):
            with k.push((0, -L, 0)):
                for x in ((-2.6, 0, 2.6) if yaw != 180 else (-5, -2.5, 0, 2.5, 5)):
                    k.window(x, 1.9, 1.2, 1.6, (0, 3)[yaw == 180])
    T = R + 3.95
    k.rail([(U[0] + a * 7.2, U[1] + b * 4.7, T) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .9, True, 1.9, solid=False)
    # the spool, the needle and the thread
    S = (-1.4, 4.0, T)
    k.lathe([(3.1, 0), (3.1, .25), (2.7, .40)], 'wall3', S, 24), spool(k, (S[0], S[1], T + .40), 2.75, 4.7), k.lathe([(.55, 0), (.5, .5), (.2, .8), (.05, 1.6)], 'ivory', (S[0], S[1], T + 5.05), 12)
    e = needle(k, (7.6, -4.9, R + .1), (5.4, -3.9, R + 11.6), .20)
    k.lathe([(.62, 0), (.55, .30), (.30, .42)], 'red', (7.6, -4.9, R), 16), k.drum((7.6, -4.9), .5, R, R + .4)
    q0 = V(S[0] + 1.98, S[1] - .2, T + 3.4)
    P = [q0 + (e - q0) * t - V(0, 0, 1.5 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 13)]
    q1 = V(2.75, Y0 - .55, R - .55)
    P += [e + (q1 - e) * t - V(0, .5 * math.sin(PI * t), 1.2 * 4 * t * (1 - t)) for t in np.linspace(.07, 1, 13)]
    P += [V(2.75 - 5.5 * t, Y0 - .56, R - .55 - .28 * math.sin(PI * t)) for t in np.linspace(.12, 1, 8)]                    # along the sign, and a knot at its end
    k.tube([tuple(p) for p in P], .058, 'red', 7, 'goods'), k.ball(tuple(P[-1]), .15, 'red', 10, 7, 'goods'), [k.cyl(tuple(P[-1]), tuple(P[-1] + V(*d)), .05, 'red', .03, 6, 'goods') for d in ((-.25, 0, -.55), (.12, -.05, -.60))]
    # dyed cloth on lines across the terrace, and down from the front
    for x, y0, y1 in ((-9.6, Y0 + .6, 7.6), (-8.4, Y0 + .6, 7.6)):
        for y in (y0, y1):
            k.cyl((x, y, R), (x, y, R + 2.5), .05, 'wood', n=6)
        flying_line(k, (x, y0, R + 2.4), (x, y1, R + 2.4), 11, .35)
    k.cyl((9.4, 7.4, R), (9.4, 7.4, R + 2.5), .05, 'wood', n=6), k.cyl((9.4, -1.6, R), (9.4, -1.6, R + 2.5), .05, 'wood', n=6), flying_line(k, (9.4, -1.6, R + 2.4), (9.4, 7.4, R + 2.4), 8, .3)
    for i, (x, y) in enumerate(((-5.6, Y0 + 1.6), (-3.9, Y0 + 2.6), (4.2, Y0 + 1.8))):        # vats of dye
        k.lathe([(.55, 0), (.66, .35), (.66, .80), (.58, .80), (.58, .70), (.01, .70)], 'wood', (x, y, R), 16), k.lathe([(.575, .72), (.01, .72)], ('indigo', 'red', 'ochre')[i], (x, y, R), 14, kind='goods', cap=False), [k.ring((x, y, R + q), .665, .02, 'charcoal', n=16, m=5) for q in (.2, .62)]
    roof_kit(k, 3.0, 6.0, 5.0, 7.6, T, 2, False)
    # before the house
    k.stairs((0, -11.7, 0), 0, 6.4, F, .62)
    with k.push((-3.35, Y0 - .02, 3.15)):
        k.cyl((0, 0, .75), (0, -1.55, .75), .04, 'charcoal', n=6), k.cyl((0, 0, .20), (0, -1.0, .75), .03, 'charcoal', n=5), k.cyl((0, -1.15, .75), (0, -1.15, .45), .012, 'charcoal', n=4), shears(k, (0, -1.15, -.32), .85)
    for s in (-1, 1):
        k.cyl((s * 10.8, -10.2, F), (s * 10.8, -10.2, 4.7), .07, 'wood', n=8), k.lathe([(.22, 0), (.22, .12), (.09, .2)], 'wall3', (s * 10.8, -10.2, F), 12), k.pod((s * 10.8, -10.2, 5.0), .22), k.drum((s * 10.8, -10.2), .10, F, 4.7)
        flying_line(k, (s * 10.8, -10.2, 4.55), (s * 10.55, Y0 - .3, 5.0), 6, .15)
        with k.push((s * 7.2, -9.7, F)):
            pew(k, (0, 0, 0), 0, 2.4, 'teal', True)
        plant(k, (s * 9.6, -9.6, F), 2.4, 'teal'), k.block((s * 9.6, -9.6, F + .3), (.8, .8, .7))
    clothier_inside(k, F, X - .6, Y0 + .6, Y1 - .6, H)


def clothier_inside(k, f, X, Y0, Y1, H):
    """the room: x -X to X, the street at Y0; ceiling at H"""
    k.floor(-X, X, Y0 - 5.0, Y1, f)
    with inside(k):
        boards(k, -X, X, Y0 - .5, Y1, f, ('wood2', '#94693F', '#A07448'))
        with k.push((0, Y1, 0)):
            panel(k, 2 * X, f, 1.25, 'teal')
        for yaw in (90, -90):
            with k.push((0, (Y0 + Y1) / 2, 0), yaw):
                with k.push((0, X, 0)):
                    panel(k, Y1 - Y0, f, 1.25, 'teal')
                    for x in ((-1.8, 5.4) if yaw > 0 else (-5.4, -1.8, 1.8, 5.4)):         # the mirrors stand before one, the gloves hang over another
                        daylight(k, x, 3.05, 1.3, 1.7)
        for y in np.linspace(Y0 + .5, Y1 - .4, 6):                            # beams, and cloth drawn from one to the next
            k.box((0, y, H - .16), (2 * X, .22, .30), 'wood')
        ys = np.linspace(Y0 + .5, Y1 - .4, 6)
        for i in range(5):
            for j, x in enumerate((-6.6, 0, 6.6)):
                if (i + j) % 2 == 0:
                    k.sheet([(x - 1.5, ys[i] + .1, H - .30), (x + 1.5, ys[i] + .1, H - .30)], [(x - 1.5, ys[i + 1] - .1, H - .30), (x + 1.5, ys[i + 1] - .1, H - .30)], ('red', 'ochre', 'teal', 'rose', 'cream')[(i + 2 * j) % 5], 7, .42, 'goods', .02)
        # ---- the two windows: a stage each, three figures on it
        for s in (-1, 1):
            k.box((s * 6.2, Y0 + .62, f + .24), (5.7, 1.5, .48), 'wood', solid=True), k.box((s * 6.2, Y0 + .62, f + .49), (5.8, 1.6, .04), 'red', 'goods')
            for i in range(3):
                q = OUTFITS[(i if s < 0 else i + 3)]
                figure(k, (s * 6.2 + (i - 1) * 1.75, Y0 + .58 + .16 * (i % 2), f + .51), (-14, 0, 14)[i], **q)
            bolt(k, (s * 6.2 - .9, Y0 + .35, f + .62), .10, .8, 'teal'), bolt(k, (s * 6.2 - .9, Y0 + .57, f + .62), .10, .8, 'ochre'), basket(k, (s * 6.2 + .9, Y0 + .40, f + .51), .20, .20, fill='red')
            k.light((s * 6.2, Y0 + .9, 3.3), 5.5, 95)
            for x in (-1.8, 0, 1.8):
                k.cyl((s * 6.2 + x, Y0 + .5, H - .3), (s * 6.2 + x, Y0 + .5, 3.75), .012, 'charcoal', n=4), k.lathe([(.17, 0), (.07, .12), (.02, .16)], 'green', (s * 6.2 + x, Y0 + .5, 3.62), 14), k.lathe([(.15, .012), (.002, .012)], 'lamp', (s * 6.2 + x, Y0 + .5, 3.62), 12, kind='lamp', cap=False)
        # ---- the middle: a rug from the gate, a round table with a pyramid of folded things, rails left and right
        carpet(k, (0, -.9, f - .008), 2.6, 8.6, ('red', 'cream', 'indigo'), flat=True)
        for s, what, P in ((-1, (0, 1), ('red', 'indigo', 'cream', 'teal', 'ochre')), (1, (1, 3, 2), ('green', 'ochre', 'plum', '#8A5A34', 'cream', 'indigo'))):
            rail(k, (s * 4.7, -2.7, f), 3.0, 0, what, P), rail(k, (s * 4.7, -.6, f), 3.0, 0, what[::-1], P[::-1])
        for s in (-1, 1):
            k.lathe([(.50, 0), (.10, .08), (.09, .60), (.82, .68), (.82, .74)], 'wood2', (s * 2.15, 2.25, f), 18), k.drum((s * 2.15, 2.25), .8, f, f + .75)
            for i in range(6):
                a = TAU * i / 6
                folded(k, (s * 2.15 + .52 * math.cos(a), 2.25 + .52 * math.sin(a), f + .74), .28, .28, 3 + i % 3, [CLOTH[(i + j) % 7] for j in range(5)])
            hat(k, (s * 2.15, 2.25, f + .92), 0, ('sand', 'ochre')[s > 0], 'red'), k.lathe([(.10, 0), (.035, .03), (.03, .16), (.085, .19)], 'wood', (s * 2.15, 2.25, f + .74), 12)
        # ---- the right wall: shelves to the ceiling, boots below
        with k.push((X, 0, f), -90):
            shelves(k, -.2, 5.0, -.02, 0, 2.05, 5, WEAR, .46)
        figure(k, (X - .75, -4.0, f), -50, **OUTFITS[6])
        # ---- the left wall: gloves and belts on a board, and the mirrors with the step before them
        with k.push((-X, 0, f), 90):
            k.box((-3.3, -.04, 1.75), (2.6, .05, 1.15), 'green', 'goods'), k.box((-3.3, -.05, 2.36), (2.75, .09, .07), 'wood'), k.box((-3.3, -.05, 1.14), (2.75, .09, .07), 'wood')
            for i in range(6):
                x = -4.4 + .44 * i
                if i % 2 == 0:                                               # a pair of gloves
                    for a in (-1, 1):
                        k.hull_free([(x + a * .065 + q * .042, -.075 - t, z) for q in (-1, 1) for t in (0, .03) for z in (1.72, 1.95)], ('#6B4A30', 'ochre', 'red')[i // 2], 'goods'), [k.cyl((x + a * .065 - .03 + .02 * j, -.09, 1.73), (x + a * .065 - .034 + .023 * j, -.09, 1.62), .010, ('#6B4A30', 'ochre', 'red')[i // 2], n=5, kind='goods') for j in range(4)]
                else:                                                        # a belt in a roll, and one hanging
                    k.ring((x, -.09, 2.05), .085, .020, '#5A3E28', (0, 1, 0), 18, 5, 'goods'), k.box((x, -.085, 1.62), (.05, .012, .62), ('red', '#5A3E28', 'indigo')[i // 2], 'goods'), k.box((x, -.095, 1.90), (.075, .02, .06), 'bronze')
            cabinet(k, (-3.3, -.26, 0), 2.5, .46, .95, 4, 6, 'wood', 'bronze', 'cream'), [hat(k, (-4.1 + .55 * i, -.26, 1.0), (0, 1, 0, 1)[i], ('ochre', 'green', 'cream', 'indigo')[i], ('red', 'charcoal', 'teal', 'ochre')[i]) for i in range(4)]
        M = (-X + .06, 2.6)
        with k.push((M[0], M[1], f), 90):
            mirror(k, 0, .12, 1.15, 2.35)
            for s in (-1, 1):
                with k.push((s * .70, 0, 0), -s * 32):
                    mirror(k, s * .60, .12, 1.0, 2.2)
            k.block((0, -.15, 1.2), (3.0, .5, 2.4))
        k.lathe([(1.12, 0), (1.12, .13), (1.04, .16)], 'wood', (-X + 1.95, M[1], f), 24), k.lathe([(1.02, .165), (.01, .165)], 'red', (-X + 1.95, M[1], f), 24, kind='goods', cap=False), k.ring((-X + 1.95, M[1], f + .08), 1.13, .022, 'bronze', n=26, m=5), k.drum((-X + 1.95, M[1]), 1.08, f, f + .165)
        k.mark('clothes_stand', (-X + 1.95, M[1], f + .17), 90)
        for s in (-1, 1):
            k.lathe([(.15, 0), (.12, .05), (.03, .10), (.028, 2.0)], 'bronze', (-X + .55, M[1] + s * 1.95, f), 12), k.pod((-X + .55, M[1] + s * 1.95, f + 2.25), .17), k.block((-X + .55, M[1] + s * 1.95, f + 1), (.26, .26, 2))
        sofa(k, (-4.0, 1.35, f), -90, 1.9, 'green', 'ochre')                    # beside the line from which she is looked at before the mirrors
        k.light((-X + 2.7, M[1], 2.9), 5.0, 105)
        # ---- booths to change in, along the back on the left
        with k.push((0, Y1, f)):
            for i in range(3):
                x = -8.75 + 1.9 * i
                if i < 2:
                    k.box((x + .95, -.95, 1.15), (.07, 1.8, 2.3), 'wood2', solid=True)
                curtain(k, (x, -1.86, .02), 1.70, 2.12, ('red', 'indigo', 'red')[i], 'cream', 1 if i == 1 else 2, .22)
                k.block((x, -1.86, 1.1), (1.8, .12, 2.2)), k.box((x, -.2, .45), (1.2, .36, .06), 'wood2'), k.box((x, -.05, 1.5), (.55, .03, 1.3), '#B9C9C6'), k.pod((x, -.9, 2.75), .11)
            k.box((-3.98, -.95, 1.15), (.09, 1.9, 2.3), 'wood2', solid=True), k.box((-6.85, -1.86, 2.26), (5.85, .14, .22), 'red'), k.box((-6.85, -1.90, 2.38), (5.95, .20, .06), 'bronze'), [k.lathe([(.10, 0), (.10, .03), (.02, .04)], 'bronze', (-8.75 + 1.9 * i, -1.94, 2.26), 14, (0, -1, 0)) for i in range(3)]
            # ---- the loom in the middle of the back wall, and thread for it
            loom(k, (-1.3, -1.15, 0)), pew(k, (-1.3, -2.32, 0), 180, 1.3)
            carpet(k, (-1.3, -.03, 3.0), 2.5, 1.35, ('red', 'cream', 'teal'))
            # ---- the counter, and cloth in bolts behind it
            shelves(k, 1.4, 9.2, -.02, 0, 2.75, 5, rooms.row(rooms._cloths, .42, .03), .50), clock(k, (.75, -.03, 2.75), .24)
        with k.push((5.2, 5.4, f)):
            zc = counter(k, 0, 0, 5.2, 0, 'red', 'trim', .74)
            till(k, (-2.15, .04, zc)), ledger(k, (-1.0, .04, zc), 180), k.box((.35, 0, zc + .012), (1.15, .56, .022), 'rose', 'goods'), k.box((.45, -.14, zc + .028), (.80, .045, .010), 'ochre', 'goods'), k.cyl((.05, .12, zc + .03), (.30, .02, zc + .03), .014, 'steel', n=5), k.ring((-.02, .15, zc + .03), .045, .012, 'red', n=10, m=5), folded(k, (1.35, .02, zc), .42, .36, 5, ('teal', 'cream', 'red', 'ochre', 'indigo')), bolt(k, (2.15, -.12, zc + .11), .10, .62, 'indigo'), bolt(k, (2.15, .12, zc + .11), .10, .62, 'red'), bolt(k, (2.15, 0, zc + .30), .10, .62, 'ochre')
            k.mark('clothes_desk', (-.4, -1.2, 0), 180), k.post('sell', (-.4, 1.0, 0), 0, 'merchant', 'cloth', 'desk'), k.post('buy', (1.9, -1.25, 0), 180, 'customer', '', 'desk', True)
            for x in (-1.7, 1.7):
                lamp(k, x, 0, H - f - .3, 1.55, .17)
            k.light((0, -.2, 2.9), 6.5, 130)
        with k.push((X - .55, 1.6 + 1.2, f), -90):
            sewing(k, (-1.0, 0, 0)), stool(k, (-1.0, -.75, 0), 'red', .50), k.post('stool', (-1.0, -.75, 0), 180, 'worker', '', 'sew', False)
        # ---- people who look, and the rest of the lamps
        k.post('look', (-4.6, -1.65, f), 180, '', '', None, True), k.post('look', (4.4, -1.65, f), 0, '', '', None, True), k.post('look', (2.9, 1.3, f), 155, '', '', None, True), k.post('look', (X - 1.35, -1.6, f), 90, '', '', None, True)
        for x, y in ((-3.0, -1.6), (3.0, -1.6), (0, 1.9), (0, 5.4)):
            lamp(k, x, y, H - .3, 1.05, .19)
        k.light((0, -1.4, 3.5), 9.5, 230), k.light((-1.0, 4.4, 3.3), 7.5, 150), k.light((-6.6, 6.0, 3.0), 5, 60)
        for x, y in ((-X + .55, 5.6), (X - .55, 5.6)):
            plant(k, (x, y, f), 1.7, 'indigo'), k.block((x, y, f + .3), (.55, .55, .6))
    k.way((0, -13.6), (0, -9.4), (0, -5.4), (0, -1.2), (.9, 3.6), wide=.5), k.way((.9, 3.6), (4.6, 3.9), wide=.35)
