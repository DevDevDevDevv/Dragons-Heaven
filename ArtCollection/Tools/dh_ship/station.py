"""station.py : the station the airship stands on. Ground, wall, gates, six buildings with their insides, and what stands about.
run.ps1 'dh_ship\\station.py' "look OUT.png [view ...]" | "meshes [name ...]" | "book"
Everything lies where airship.json (made by plan.py) says; collision is that of the plan. Metres, x east, y south, 0 0 the middle, z 0 the ground."""
import json
import math
import os
import sys
import time

W = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [W, os.path.join(os.path.dirname(W), 'dh_city')]
import bpy
import numpy as np
import citykit
from citykit import Kit, TAU, PI, V, rot
import cityrooms as R
from inside_shell import plating, lines, flat, sweep, quads, upright, glyph, rim, leaf, own_cloth, BONE, BRASS, SOOT, WARM, REDS
import inside_things as T
import inside_marks
import inside_more
import inside_third
from inside_things import STEEL, IRON

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(W)))
DATA = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data')
citykit.EXP = os.path.join(ROOT, 'ArtCollection', 'Environment', 'Ship', 'Station')
P = json.load(open(os.environ.get('DH_PLAN') or os.path.join(DATA, 'airship.json'), encoding='utf-8'))      # DH_PLAN: a plan that is only tried
S = P['station']
GAME = '/Game/DragonsHeaven/Ship/Station/'
HX, HY = S['half']
TW = .25                                                                      # how thick a house wall is in the plan
OUT = ['#E9DFC8', '#E2D7BE', '#EFE6D1', '#DDD1B6']                            # whitewash
FOOT = ['#6E9488', '#648A7E', '#7A9F92', '#5F8478']                           # its painted foot
LOOKS = dict(gatehouse=dict(lo=['#7E4634', '#8A5240'], hi=['#E0D3B5', '#D5C7A5'], floor=['#8B7F6C', '#837762'], ceil=['#C6BC9F', '#BDB396'], line=REDS),
             barracks=dict(lo=['#5F7F88', '#6A8A92'], hi=['#E2D6B8', '#DACDAE'], floor=['#7A6350', '#826B57'], ceil=['#CDBF9C', '#C4B592'], line='#D9A93A'),
             post=dict(lo=['#3E5478', '#465D82'], hi=['#D8CCAA', '#CFC29E'], floor=['#8A6240', '#7E5838'], ceil=['#DDD0B0', '#D5C7A5'], line=REDS),
             works=dict(lo=['#6F7A55', '#7A855E'], hi=['#CFC5A9', '#C4BA9E'], floor=['#6B6560', '#625C58'], ceil=['#8E8B7E', '#989587'], line='#D9A93A'),
             store=dict(lo=['#8A6A4C', '#7E5F44'], hi=['#CDC1A2', '#C2B696'], floor=['#7A7266', '#726A5E'], ceil=['#8C7F68', '#847760'], line='#3F7A4A'),
             pumps=dict(lo=['#5F8A8E', '#547E84'], hi=['#D5DAD2', '#CBD2CC'], floor=['#62696C', '#5A6164'], ceil=['#AEB9B6', '#A5B1AF'], line=REDS))
SIDES = ((0, lambda b: (b[0], b[1]), lambda b: b[2] - b[0]), (90, lambda b: (b[2], b[1]), lambda b: b[3] - b[1]), (180, lambda b: (b[2], b[3]), lambda b: b[2] - b[0]), (-90, lambda b: (b[0], b[3]), lambda b: b[3] - b[1]))


def on_side(b, i, x, y):
    """how far along side i of a box a point lies, or nothing if it is not on it"""
    x0, y0, x1, y1 = b
    if abs((y - y0, x - x1, y - y1, x - x0)[i]) > .3:
        return None
    u = (x - x0, y - y0, x1 - x, y1 - y)[i]
    return u if -.1 < u < (x1 - x0, y1 - y0)[i % 2] + .1 else None


def jamb(k, w, h, y0, y1, paint, t=.12):
    """the inside of an opening in a thick wall, its middle at x 0"""
    for s in (-1, 1):
        k.box((s * (w / 2 + t / 2), (y0 + y1) / 2, h / 2), (t, y1 - y0, h), paint)
    k.box((0, (y0 + y1) / 2, h + t / 2), (w + 2 * t, y1 - y0, t), paint)


def lamp_iron(k, x, z, y=-.1):
    """a lamp with a hat on an iron arm, on a wall"""
    sweep(k, [(x, y, z), (x, y - .5, z + .35), (x, y - .95, z + .15)], .045, IRON, n=7)
    k.lathe([(.12, .10), (.40, -.08), (.42, -.06), (.14, .16), (.05, .22)], '#5F8A78', (x, y - .95, z - .05), 16, cap=False), k.ball((x, y - .95, z - .06), .13, WARM, 11, 8, 'lamp')


def eye(k, x, z, r, y=-.08):
    """a round window that stands a little out of a wall whose face there is at y"""
    k.push((0, y, 0))
    k.lathe([(r * 1.30, -.1), (r * 1.34, .10), (r * 1.14, .20), (r * 1.0, .16), (r * 1.0, .02)], '#B9AE96', (x, 0, z), 24, (0, -1, 0), 'wall', cap=False)
    t = np.linspace(0, TAU, 25)[:-1]
    k.k += 1
    k.size(2 * r, 2 * r)
    k.add([(x + math.cos(a) * r, -.03, z + math.sin(a) * r) for a in t], [tuple(range(24))], 'glass', 'glass', [[(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in t]])
    k.size()
    k.box((x, -.07, z), (.05, .06, 2 * r), IRON), k.box((x, -.07, z), (2 * r, .06, .05), IRON)
    k.pop()


def hood(k, x, z, y, r=.95):
    """half a shell over a window, against the wall"""
    a = np.linspace(PI, TAU, 13)
    prof = [(r * .97, -.02), (r, .05), (r * .80, .28), (.02, .46)]
    for up, c in ((1, '#7E4634'), (-1, '#6B8C8E')):
        G = np.array([[(x + math.cos(t) * q, y + math.sin(t) * q * .8, z + w - (0 if up > 0 else .04)) for t in a] for q, w in prof])
        q = np.stack([G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]], 2).reshape(-1, 4, 3)
        quads(k, q if up > 0 else q[:, ::-1], c, 'paint')


def pane(k, x, z, r):
    """the same window from the room: a ring and the pale day behind it"""
    k.lathe([(r * 1.28, -.05), (r * 1.28, .07), (r * 1.06, .10), (r * 1.0, .04), (r, .0)], BRASS, (x, 0, z), 24, (0, -1, 0), 'metal', cap=False)
    k.lathe([(r, .02), (.01, .021)], '#CFE0E2', (x, 0, z), 24, (0, -1, 0), 'paint', cap=False)
    k.box((x, -.05, z), (.05, .05, 2 * r), IRON), k.box((x, -.05, z), (2 * r, .05, .05), IRON)


def inner(k, b, M, holes, eyes, i, h):
    """what hangs on the walls inside: seen from the room at -y, x along the wall from its left end"""
    import inside as I
    citykit.EXP = os.path.join(ROOT, 'ArtCollection', 'Environment', 'Ship', 'Station')
    n = b['id']
    free = lambda x, g: g < x < M - g and not any(a - g < x < c + g for a, c in holes)
    for x, z, r in eyes:
        pane(k, x, z, r)
    X = sorted(x for x, z, r in eyes)
    gaps = [(p + q) / 2 for p, q in zip(X, X[1:]) if q - p > 4]
    for j, x in enumerate(gaps):
        if n == 'post' and free(x, 1.0):                                      # long flags between the windows
            z = 5.1
            k.box((x, -.10, z), (1.5, .025, 3.6), ('#3F7A4A', '#3E5478', '#7E2B27')[(i + j) % 3], 'cloth'), k.cyl((x - .9, -.12, z + 1.82), (x + .9, -.12, z + 1.82), .04, BRASS, n=8)
            k.lathe([(.46, 0), (.46, .014)], '#D9A93A', (x, -.115, z + .5), 26, (0, -1, 0), 'cloth'), k.lathe([(.30, .01), (.30, .02)], '#3E5478', (x, -.115, z + .5), 22, (0, -1, 0), 'cloth')
            for q in (-.6, .6):
                k.box((x + q, -.115, z), (.06, .012, 3.5), '#D9A93A', 'cloth')
        elif n == 'barracks' and free(x, 1.1):
            I.notice(k, x, 2.3, i * 9 + j) if j % 3 == 0 else None
            if j % 3 == 1:                                                    # pennants on a cord
                for q in range(7):
                    k.add([(x - 1.5 + q * .5, -.09, 4.0 - .10 * math.sin(q * .5)), (x - 1.12 + q * .5, -.09, 4.0 - .10 * math.sin(q * .5 + .4)), (x - 1.31 + q * .5, -.09, 3.5)], [(0, 2, 1)], ('#D9A93A', '#3F7A4A', '#3E5478', REDS)[q % 4], 'cloth')
            if j % 3 == 2:
                glyph(k, (x, 4.4), 1.5, i + j * 3, y=-.06)
        elif n in ('store', 'works') and free(x, 1.6):
            glyph(k, (x, h * .52), 2.2, i * 5 + j, y=-.06) if (i + j) % 2 == 0 else I.notice(k, x, 2.4, i * 7 + j)
        elif n == 'pumps' and free(x, .8):
            for q, c in ((-.35, '#8E4E2C'), (0, '#5F7F88'), (.35, '#6E7F78')):
                k.cyl((x + q, -.22, 0), (x + q, -.22, h - .1), .11, c, n=10), k.flange((x + q, -.22, 1.9), (0, 0, 1), .16, 'bronze', 10)
            R.gauge(k, (x, -.36, 1.7), .13)
        elif n == 'gatehouse' and free(x, .8):
            I.notice(k, x, 2.0, i + j)
    if n in ('works', 'pumps', 'store'):                                      # a pipe along the wall, over the doors
        z = h * .80
        k.cyl((.2, -.28, z), (M - .2, -.28, z), .14, '#8E4E2C', n=10, cap=False), k.cyl((.2, -.24, z - .4), (M - .2, -.24, z - .4), .08, '#5F7F88', n=8, cap=False)
        for x in np.arange(1.2, M - 1, 3.3):
            k.flange((float(x), -.28, z), (1, 0, 0), .19, 'bronze', 10), k.box((float(x), -.13, z - .2), (.10, .26, .7), IRON)
    if n == 'post':
        for x, w in ((M * .5, 1.7),):
            if free(x, 1.4) and i == 0:                                       # the map of the coast, over the consoles
                k.box((x, -.08, 3.0), (3.4, .06, 2.0), BRASS, 'metal'), k.box((x, -.12, 3.0), (3.2, .02, 1.8), '#6E9AA8')
                g = np.random.default_rng(5)
                k.add([(x - 1.6, -.135, 2.1)] + [(x - 1.6 + 3.2 * t, -.135, 2.75 + .5 * math.sin(t * 7) * t + .1 * g.random()) for t in np.linspace(0, 1, 15)] + [(x + 1.6, -.135, 2.1)], [tuple(range(17))[::-1]], '#D9B878')


# ---------------------------------------------------------------------------------------------- the ground
def ground():
    k = Kit(1)
    k.quiet, k.zones = 1, ()
    a, b = HX + 4, HY + 4
    tone = ['#CDBE9A', '#C6B793', '#D3C5A2', '#BFB08C']
    plating(k, flat(0, True), lines(-a, a, 3.6), lines(-b, b, 3.6), tone, 7, (), gap=.045, rise=(0,), snakes=.25, sink=.05, kind='wall', dark='#7E7055')
    # its edges fall to the sand
    for x, y, l, yaw in ((0, -b, 2 * a, -90), (0, b, 2 * a, 90), (-a, 0, 2 * b, 180), (a, 0, 2 * b, 0)):
        with k.push((x, y, 0), yaw):
            f = lambda u, w: (np.stack([w, u, -4.2 * (w / 17.)], 1), np.broadcast_to([.24, 0, .97], (len(u), 3)).copy())
            plating(k, lambda u, w: f(u, w), lines(-l / 2, l / 2, 3.6), lines(0, 17, 2.9), ['#D9C79C', '#D3C094', '#DFCEA6'], 8, (), gap=.05, rise=(0,), snakes=.3, sink=.05, kind='wall', dark='#9A8A66')
    for sx in (-1, 1):                                                        # the four corners between them
        for sy in (-1, 1):
            Q = [(sx * a, sy * b, 0), (sx * (a + 17), sy * b, -4.2), (sx * (a + 12), sy * (b + 12), -4.2), (sx * a, sy * (b + 17), -4.2)]
            k.add(Q, [(0, 1, 2, 3) if sx * sy > 0 else (3, 2, 1, 0)], '#D9C79C', 'wall')
    z = .012

    def strip(p, q, w, paint):
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / np.linalg.norm(q - p)
        n = np.array([-d[1], d[0]]) * w / 2
        quads(k, [[(*(p - n), z), (*(q - n), z), (*(q + n), z), (*(p + n), z)]], paint, 'paint')

    def ring_(c, r, w, paint, n=72, a0=0, a1=360):
        t = np.radians(np.linspace(a0, a1, n + 1))
        A, B = np.column_stack([c[0] + np.cos(t) * (r - w / 2), c[1] + np.sin(t) * (r - w / 2), np.full(n + 1, z)]), np.column_stack([c[0] + np.cos(t) * (r + w / 2), c[1] + np.sin(t) * (r + w / 2), np.full(n + 1, z)])
        quads(k, np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1), paint, 'paint')
    red, yel, pale = '#B4604A', '#D3A54A', '#EADFC2'
    # the berth of the ship: a long oval drawn round her shadow, marks for her four feet, a line down the middle
    for s in (-1, 1):
        strip((s * 31, -96), (s * 31, 92), .7, red), strip((s * 28.6, -96), (s * 28.6, 92), .22, pale)
    ring_((0, 92), 31, .7, red, 40, 0, 180), ring_((0, -96), 31, .7, red, 40, 180, 360), ring_((0, 92), 28.6, .22, pale, 40, 0, 180), ring_((0, -96), 28.6, .22, pale, 40, 180, 360)
    for y in np.arange(-126, 118, 8.):
        strip((0, y), (0, y + 4.4), .5, yel)
    # roads: from the gate to the ramp round both sides of the yard, from the cargo gate to the bridge
    for p, q in (((-7, 218), (-7, 160)), ((7, 218), (7, 160)), ((-158, -36), (-34, -36)), ((-158, -44), (-112, -44)), ((46, 156), (46, -150)), ((-50, -160), (50, -160))):
        n = int(math.dist(p, q) / 5)
        for i in range(n):
            u, v = np.array(p, float), np.array(q, float)
            strip(u + (v - u) * i / n, u + (v - u) * (i + .55) / n, .24, pale)
    for i in range(12):                                                       # stripes before the ramp and the gate
        strip((-10 + i * 1.8, -136.5), (-10 + i * 1.8, -139.5), .8, yel if i % 2 else red), strip((-7 + i * 1.27, 211), (-7 + i * 1.27, 213), .6, yel if i % 2 else red)
    for x, y, r in ((-100, -190, 11), (100, -190, 11), (-72, 196, 9), (92, 130, 9)):          # places for machines
        ring_((x, y), r, .5, yel, 48), ring_((x, y), r - 1.4, .18, pale, 48)
        for q in range(4):
            c, s = math.cos(q * PI / 2), math.sin(q * PI / 2)
            strip((x + c * r * .4, y + s * r * .4), (x + c * r * .75, y + s * r * .75), .5, yel)
    g = np.random.default_rng(3)
    for i in range(46):                                                       # drains, stains of oil, patches
        x, y = float(g.uniform(-HX + 6, HX - 6)), float(g.uniform(-HY + 6, HY - 6))
        u = g.random()
        if u < .4:
            quads(k, [[(x - .6, y - .6, z), (x + .6, y - .6, z), (x + .6, y + .6, z), (x - .6, y + .6, z)]], IRON, 'metal')
            quads(k, [[(x - .5, y - .5 + j * .2, z * 1.5), (x + .5, y - .5 + j * .2, z * 1.5), (x + .5, y - .42 + j * .2, z * 1.5), (x - .5, y - .42 + j * .2, z * 1.5)] for j in range(5)], SOOT, 'dark')
        else:
            t = np.linspace(0, TAU, 11)[:-1]
            r = float(g.uniform(.6, 2.2)) * (1 + .22 * np.sin(t * 3 + i))
            k.add(np.column_stack([x + np.cos(t) * r, y + np.sin(t) * r * .8, np.full(10, z * .9)]).tolist(), [tuple(range(10))], ('#9C8D6E', '#A89877', '#8E8064')[i % 3], 'wall')
    return k


# ---------------------------------------------------------------------------------------------- the outer wall
def shell_wall(k, L, h, t, seed, tones=OUT, feet=FOOT, lean=.5, holes=(), bones=(), both=True):
    """a thick wall along x from 0 to L, its middle at y 0, seen from both sides, wider at its foot"""
    prof = lambda w: t / 2 + lean * min(1., max(0., 1 - w / h)) ** 2.2 + .10 * math.exp(-((w - h + .35) / .22) ** 2)
    pv = np.vectorize(prof)
    for s in (-1, 1) if both else (-1,):
        def at(u, w):
            u = u if s < 0 else L - u
            d = (pv(w + .05) - pv(w - .05)) / .1
            n = np.stack([np.zeros(len(w)), np.full(len(w), float(s)), -d], 1)
            return np.stack([u, s * pv(w), w], 1), n / np.linalg.norm(n, axis=1)[:, None]
        H = [(a, b, c, d) if s < 0 else (L - b, L - a, c, d) for a, b, c, d in holes]
        U = lines(0, L, 1.5, [q for e in H for q in e[:2]])
        for j, (za, zb, tn) in enumerate(((0, 1.1, feet), (1.1, 1.3, [REDS]), (1.3, h, tones))):
            plating(k, at, U, lines(za, zb, .95, [q for e in H for q in e[2:] if za < q < zb], .05), tn, seed + s + j * 3, H, rise=(0, .02, .05) if j != 1 else (.03,), gap=.03, sink=.05, kind='wall', snakes=.6)
    quads(k, [[(0, -prof(h), h), (L, -prof(h), h), (L, prof(h), h), (0, prof(h), h)]], '#B9AE96', 'wall')
    for u in bones:
        for s in (-1, 1) if both else (-1,):
            z = np.linspace(-.1, h + .35, 11)
            sweep(k, np.column_stack([np.full(11, u), s * (pv(np.clip(z, 0, h)) + .02), z]), .30 - .12 * np.linspace(0, 1, 11), BONE, up=(1, 0, 0), n=8, kind='paint', flat=1.2)


def wall_piece():
    k = Kit(2)
    k.quiet, k.zones = 1, ()
    shell_wall(k, 12, S['wall'], .8, 5, bones=(0, 6), lean=.0)
    for x in (1.5, 4.5, 7.5, 10.5):                                           # wire on iron horns
        sweep(k, [(x, 0, 6), (x, -.25, 6.5), (x, -.6, 6.75)], .04, IRON, n=6)
    for y, z in ((-.18, 6.4), (-.42, 6.62), (-.6, 6.76)):
        k.cyl((0, y, z), (12, y, z), .012, '#4B4644', n=4, cap=False)
    return k


def gate_piece(w, h, wide):
    """two towers like the claws of a crab and a bow over them; opening w, along x, its middle at 0; wide: from the middle to where the wall begins"""
    k = Kit(int(w))
    k.quiet, k.zones = 1, ()
    for s in (-1, 1):
        c = s * (w / 2 + 1.0)
        k.lathe([(1.05, 0), (1.15, .5), (.98, 2.2), (.92, h * .7), (1.12, h), (1.28, h + .5), (1.1, h + 1.0), (.5, h + 1.6), (.1, h + 1.75)], '#E2D7BE', (c, 0, 0), 26, kind='wall')
        k.lathe([(1.16, .0), (1.18, .5), (1.05, 1.15)], '#6E9488', (c, 0, 0), 26, cap=False, kind='paint'), k.ring((c, 0, 1.2), 1.03, .07, REDS, n=26, m=5)
        for i in range(7):
            a = TAU * i / 7
            sweep(k, [(c + math.cos(a) * 1.1, math.sin(a) * 1.1, .0), (c + math.cos(a) * .98, math.sin(a) * .98, h * .55), (c + math.cos(a) * 1.25, math.sin(a) * 1.25, h + .3)], [.14, .09, .12], BONE, n=7)
        for q in (-1, 1):
            k.lathe([(.5, 0), (.52, .1), (.3, .18), (.02, .2)], REDS, (c, q * .98, h * .72), 20, (0, q, 0))
            k.lathe([(.18, 0), (.16, .12), (.02, .16)], WARM, (c, q * 1.1, h * .72), 14, (0, q, 0), 'lamp')
        k.cyl((c, 0, h + 1.6), (c, 0, h + 4.4), .05, IRON, n=7), k.ball((c, 0, h + 4.4), .10, '#D9573A', 9, 7, 'lamp')
        if wide > w / 2 + 2:
            L = wide - w / 2 - 1.9
            with k.push((s * (w / 2 + 1.9) if s > 0 else -wide, 0, 0)):
                shell_wall(k, L, S['wall'], .8, 40 + s, lean=.0)
    t = np.linspace(-1, 1, 23)
    for y in (-.55, .55):
        sweep(k, np.column_stack([t * (w / 2 + 1.0), np.full(23, y), h + .4 + 1.9 * (1 - np.abs(t) ** 2.4)]), .34 - .10 * (1 - np.abs(t)), BONE, up=(0, 1, 0), n=10)
    sweep(k, np.column_stack([t * (w / 2 + 1.0), np.zeros(23), h + .1 + 1.5 * (1 - np.abs(t) ** 2.4)]), .28, '#5F8A78', up=(0, 1, 0), n=9)
    for i in range(1, 12):
        q = -1 + 2 * i / 12
        z = h + 1.9 * (1 - abs(q) ** 2.4)
        k.cyl((q * (w / 2 + 1), -.55, z + .4), (q * (w / 2 + 1), .55, z + .4), .07, '#7E8C80', n=6)
    for y in (-.62, .62):
        k.lathe([(1.1, 0), (1.14, .1), (.8, .16), (.8, .06)], BRASS, (0, y, h + 2.4), 26, (0, 1 if y > 0 else -1, 0), 'metal', cap=False), k.lathe([(.8, .05), (.3, .14), (.01, .18)], REDS, (0, y, h + 2.4), 24, (0, 1 if y > 0 else -1, 0), cap=False)
    return k


def pipe_piece(q):
    """the water pipe through the wall: from the pump house to the sand, as high as somebody who stoops"""
    k = Kit(9)
    k.quiet, k.zones = 1, ()
    a, b, y, w, h = q['to'][0], q['out'][0], q['at'][1], q['w'], q['h']
    r = .5 * w
    n = 26
    X = np.arange(a, b + .01, 1.)
    # outside: a ribbed worm of iron; inside: a dark tunnel with a wet floor
    line = lambda g: np.array([(math.copysign(abs(math.cos(t)) ** .7, math.cos(t)) * (r + g), h / 2 + math.copysign(abs(math.sin(t)) ** .7, math.sin(t)) * (h / 2 + g)) for t in np.linspace(0, TAU, n + 1)])
    A, B = line(.22), line(0)
    for i in range(len(X) - 1):
        e = .10 if i % 3 == 0 else 0
        C = A + (A - [0, h / 2]) * e
        quads(k, np.array([[(X[i], y + C[j, 0], C[j, 1]), (X[i], y + C[j + 1, 0], C[j + 1, 1]), (X[i + 1], y + C[j + 1, 0], C[j + 1, 1]), (X[i + 1], y + C[j, 0], C[j, 1])] for j in range(n)]), ('#8E4E2C', '#7E4634', '#A5603A')[i % 3], 'metal')
        quads(k, np.array([[(X[i], y + B[j, 0], B[j, 1]), (X[i], y + B[j + 1, 0], B[j + 1, 1]), (X[i + 1], y + B[j + 1, 0], B[j + 1, 1]), (X[i + 1], y + B[j, 0], B[j, 1])] for j in range(n)])[:, ::-1], '#4F6B66' if B[0, 1] < 2 else SOOT, 'paint')
    for x, s in ((a, -1), (b, 1)):
        Q = np.array([[(x, y + A[j, 0], A[j, 1]), (x, y + A[j + 1, 0], A[j + 1, 1]), (x, y + B[j + 1, 0], B[j + 1, 1]), (x, y + B[j, 0], B[j, 1])] for j in range(n)])
        quads(k, Q if s > 0 else Q[:, ::-1], '#6E3A2C', 'metal')
    quads(k, [[(a, y - r * .8, .03), (b, y - r * .8, .03), (b, y + r * .8, .03), (a, y + r * .8, .03)]], '#5C8E92', 'paint')
    for x in np.arange(a + 3, b, 6.):
        for s in (-1, 1):
            k.box((x, y + s * (r + .35), .5), (.5, .5, 1.2), '#C9BFA8', 'wall')
    k.lathe([(.6, 0), (.6, .25), (.3, .4)], '#C9BFA8', (b - 3, y, h + .2), 18), k.ring((b - 3, y, h + 1.0), .42, .05, REDS, n=20, m=6), k.cyl((b - 3, y, h + .4), (b - 3, y, h + 1.0), .07, BRASS, n=8)
    return k


def gap_piece(q):
    """where the wall has cracked beside the tanks: rubble that leaves just the width of a person"""
    k = Kit(17)
    k.quiet, k.zones = 1, ()
    g = np.random.default_rng(6)
    for i in range(34):
        s = 1 if i % 2 else -1
        c = V(s * float(g.uniform(1.0, 3.2)), float(g.uniform(-1.6, 1.6)), 0)
        r = float(g.uniform(.18, .55))
        k.hull_free(g.normal(size=(9, 3)) * r * .55 + c + [0, 0, r * .3], ('#D5C9AE', '#C9BD9F', '#B9AD90')[i % 3], 'wall')
    for s in (-1, 1):
        for z, d in ((1.2, .0), (2.9, .10), (4.6, -.05), (5.7, .16)):          # broken edges
            k.hull_free(g.normal(size=(10, 3)) * [.10, .26, .42] + V(s * (.98 + d), 0, z), '#CDC1A5', 'wall')
        for j in range(3):
            z = 1.6 + j * 1.5
            sweep(k, [(s * 1.05, .1 - j * .1, z), (s * .72, .15, z + .15), (s * .62, .3, z - .1)], .018, '#8E4E2C', n=5)
    return k


# ---------------------------------------------------------------------------------------------- buildings
def house(b):
    k = Kit(sum(map(ord, b['id'])))
    k.zones = ()
    k.quiet = 1
    B, h, look = b['box'], b['h'], LOOKS[b['id']]
    seed = len(b['id']) * 7
    H = [[], [], [], []]
    for d in S['doors']:
        if d['building'] == b['id']:
            for i in range(4):
                u = on_side(B, i, *d['at'])
                if u is not None and (d['along'] == 'x') == (i % 2 == 1):
                    H[i].append((u, d['w'], d['h'], 'door'))
    for q in S['gates']:
        if q['kind'] == 'pipe' and abs(q['to'][0] - B[2]) < 3 and B[1] < q['at'][1] < B[3]:
            H[1].append((q['at'][1] - B[1], q['w'], q['h'], 'pipe'))
    grand = b['id'] in ('store', 'works')
    for i, (yaw, o, ln) in enumerate(SIDES):
        L = ln(B)
        holes = [(u - w / 2, u + w / 2, 0, t) for u, w, t, _ in H[i]]
        n = max(2, int(round(L / 6.2)))
        rib = [L * j / n for j in range(1, n)]
        rib = [u for u in rib if not any(a - .5 < u < c + .5 for a, c, _, t in holes)]
        with k.push((*o(B), 0), yaw):
            # outside
            f = lambda w: .02 + .55 * np.clip(1 - w / (h * .55), 0, 1) ** 2.2
            low = max([t for _, _, t, _ in H[i]] + [0])

            def at(u, w):
                near = np.ones(len(u))
                for a, c, _, t in holes:                                      # no swelling where a door is
                    near = np.minimum(near, np.clip(np.maximum(a - .3 - u, u - c - .3) / 1.2, 0, 1))
                y = f(w) * near
                n_ = np.stack([np.zeros(len(u)), np.full(len(u), -1.), .3 * np.clip(1 - w / (h * .55), 0, 1) * near], 1)
                return np.stack([u, -y, w], 1), n_ / np.linalg.norm(n_, axis=1)[:, None]
            U = lines(0, L, 1.25, [q for e in holes for q in e[:2]])
            for j, (za, zb, tn) in enumerate(((0, 1.35, FOOT), (1.35, 1.55, [REDS if b['id'] != 'barracks' else '#D9A93A']), (1.55, h + .7, OUT))):
                plating(k, at, U, lines(za, zb, .8, [q[3] for q in holes if za < q[3] < zb], .05), tn, seed + i + j * 5, holes, rise=(0, .02, .05, .08) if j != 1 else (.03,), gap=.03, sink=.05, kind='wall', snakes=.6)
            for u in rib:
                z = np.linspace(-.1, h + 1.0, 13)
                q = np.linspace(0, 1, 13)
                sweep(k, np.column_stack([np.full(13, u), -f(np.clip(z, 0, h)) - .06, z]), .34 - .14 * q + .05 * np.exp(-((q - .25) / .08) ** 2), BONE, up=(1, 0, 0), n=9, flat=1.2)
            sweep(k, [(-.2, -.1, h + .55), (L / 2, -.1, h + .55), (L + .2, -.1, h + .55)], .26, '#5F8A78', up=(0, 1, 0), n=9)
            sweep(k, [(-.1, 0, -.1), (-.12, -.0, h * .5), (-.05, 0, h + 1.2)], [.55, .36, .42], BONE, up=(1, 0, 0), n=11)      # the corner
            # openings
            for u, w, t, what in H[i]:
                with k.push((u, 0, 0)):
                    jamb(k, w, t, -.12, TW + .05, '#B9AE96')
                    if what == 'door':
                        rim(k, w, t, BONE, r=.16 if w < 4 else .30, y=-.16, corner=.3), rim(k, w, t, BONE, r=.10 if w < 4 else .2, y=TW + .10, corner=.3)
                        if w > 4:
                            k.lathe([(.44, 0), (.44, w)], '#6E7F78', (-w / 2, .55, t + .5), 18, (1, 0, 0)), glyph(k, (0, t + 1.7), 1.7, seed + 3, y=-.12)
                            for s in (-1, 1):
                                lamp_iron(k, s * (w / 2 + .9), t * .9)
                        else:
                            k.lathe([(.5, 0), (.54, .08), (.36, .14)], REDS, (0, -.06, t + .75), 18, (0, -1, 0)), k.lathe([(.26, .10), (.2, .2), (.02, .24)], WARM, (0, -.06, t + .75), 16, (0, -1, 0), 'lamp')
                            k.box((0, -.9, -.02), (w + 1.2, 1.6, .10), '#B9AE96', 'wall')
            # eyes, signs, pipes
            free = [q for q in (L * (j + .5) / n for j in range(n)) if not any(a - 1.4 < q < c + 1.4 for a, c, _, t in holes)]
            eyes = []
            zw = {'store': 7.4, 'post': 6.9, 'gatehouse': 3.1, 'barracks': 4.6, 'works': 4.6, 'pumps': 3.8}[b['id']]
            for j, q in enumerate(free):
                if b['id'] == 'gatehouse' or j % 4 != 3:
                    eye(k, q, zw, .62 if not grand else .8, -float(f(zw)) - .07)
                    eyes.append((q, zw, .62 if not grand else .8))
                    if b['id'] == 'post':
                        eyes.append((q, 2.6, .5))
                        eye(k, q, 2.6, .5, -float(f(2.6)) - .07)
                    hood(k, q, zw + .92, -float(f(zw + 1)) - .04) if not grand else None
                elif j % 4 == 3:
                    glyph(k, (q, h * .62), min(2.6, h * .32), seed + j * 5 + i, y=-.14)
            for j, q in enumerate(free[1::3]):
                x = q + L / n * .36
                sweep(k, [(x, -.75, .0), (x, -.62, 1.4), (x, -.24, h * .6), (x, -.24, h + .3), (x, .3, h + .9)], .11, ('#8E4E2C', '#6E7F78')[j % 2], n=8)
                k.flange((x, -.24, h * .72), (0, 0, 1), .16, 'bronze', 10)
            if b['id'] == 'barracks' and i == 1:                              # washing on a line
                sweep(k, [(2, -1.6, 2.6), (6, -1.6, 2.4), (10, -1.6, 2.6)], .015, SOOT, n=4), k.cyl((2, -1.6, 0), (2, -1.6, 2.7), .04, IRON, n=6), k.cyl((10, -1.6, 0), (10, -1.6, 2.7), .04, IRON, n=6)
                for j in range(6):
                    k.box((2.9 + j * 1.15, -1.6, 2.0), (.8, .02, .75), ('cream', '#6F7A55', '#C97A5A')[j % 3], 'cloth')
        # inside, seen from the room; no sand lies there
        k.indoor = 1
        x0, y0, x1, y1 = B[0] + TW, B[1] + TW, B[2] - TW, B[3] - TW
        p, q = (((x1, y0), (x0, y0)), ((x1, y1), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)))[i]
        M = math.dist(p, q)
        hin = [(M - (c - TW), M - (a - TW), 0, t) for a, c, _, t in holes]
        for j, (za, zb, tn) in enumerate(((0, 1.4, look['lo']), (1.4, 1.5, [look['line']]), (1.5, h, look['hi']))):
            upright(k, p, q, za, zb, tn, seed + 20 + i + j * 5, [(c, d, e - za, f - za) for c, d, e, f in hin if f > za + .01], 1.1, .7, rise=(.0, .012, .026) if j != 1 else (.02,))
        with k.push((*p, 0), yaw + 180):
            inner(k, b, M, [(a, c) for a, c, _, _ in hin], [(M - (u - TW), z, r) for u, z, r in eyes], i, h)
        k.indoor = 0
    k.indoor = 1
    x0, y0, x1, y1 = B[0] + TW, B[1] + TW, B[2] - TW, B[3] - TW
    fl = ['planks', 'plates'][b['id'] in ('store', 'works', 'pumps', 'gatehouse')]
    if fl == 'planks':
        plating(k, flat(.02, True), lines(x0, x1, 2.6), lines(y0, y1, .28), look['floor'], seed + 30, (), gap=.008, rise=(0,), snakes=0, sink=.015)
    else:
        plating(k, flat(.02, True), lines(x0, x1, 2.), lines(y0, y1, 2.), look['floor'], seed + 30, (), gap=.02, rise=(0,), snakes=.3, sink=.015, kind='wall')
    plating(k, flat(h, False), lines(x0, x1, 2.2), lines(y0, y1, 2.2), look['ceil'], seed + 31, (), gap=.03, rise=(0, .03, .08), snakes=.6)
    if b['id'] == 'post':                                                     # runners between the doors and the table of maps
        for a, c, d, e in ((x0 + .4, 184.9, 78.2, 187.1), (82.2, 184.9, x1 - .4, 187.1), (79.1, y0 + .4, 81.3, 183.4), (79.1, 188.6, 81.3, y1 - 1.2)):
            k.box(((a + d) / 2, (c + e) / 2, .035), (d - a, e - c, .02), '#7E2B27', 'cloth')
            for q in (.14, .24):
                for f0, g0, f1, g1 in ((a + q, c + q, d - q, c + q + .04), (a + q, e - q - .04, d - q, e - q), (a + q, c + q, a + q + .04, e - q), (d - q - .04, c + q, d - q, e - q)):
                    k.box(((f0 + f1) / 2, (g0 + g1) / 2, .047), (f1 - f0, g1 - g0, .006), '#D9A93A', 'cloth')
    if b['id'] in ('store', 'works'):                                         # lanes
        for q in np.arange(y0 + 3, y1 - 2, 8.):
            k.box(((x0 + x1) / 2, float(q), .028), (x1 - x0 - 5, .12, .012), '#D9A93A')
    # beams under the ceiling, on bones along the walls
    along = (x1 - x0) >= (y1 - y0)
    La, Lb = (x1 - x0, y1 - y0) if along else (y1 - y0, x1 - x0)
    m = max(2, int(round(La / 6.)))
    for j in range(1, m):
        t = La * j / m
        q = np.linspace(0, 1, 19)
        drop = min(1.6, h * .2)
        z = h - .12 - drop * np.abs(2 * q - 1) ** 3.5
        pts = np.column_stack([np.full(19, x0 + t), y0 + .15 + (Lb - .3) * q, z]) if along else np.column_stack([x0 + .15 + (Lb - .3) * q, np.full(19, y0 + t), z])
        sweep(k, pts, .20 + .10 * np.abs(2 * q - 1) ** 2, BONE if b['id'] != 'post' else BRASS, up=(1, 0, 0) if along else (0, 1, 0), n=8)
        if Lb > 24:
            for s in (1 / 3, 2 / 3):
                x, y = (x0 + t, y0 + Lb * s) if along else (x0 + Lb * s, y0 + t)
                k.cyl((x, y, h - .1), (x, y, h - 1.4), .02, IRON, n=5), k.lathe([(.1, .2), (.46, -.02), (.5, 0), (.08, .3)], '#5F8A78', (x, y, h - 1.7), 18, cap=False), k.ball((x, y, h - 1.66), .15, WARM, 11, 8, 'lamp')
        else:
            x, y = (x0 + t, (y0 + y1) / 2) if along else ((x0 + x1) / 2, y0 + t)
            k.cyl((x, y, h - .1), (x, y, h - 1.2), .02, IRON, n=5), k.lathe([(.1, .2), (.46, -.02), (.5, 0), (.08, .3)], '#5F8A78', (x, y, h - 1.5), 18, cap=False), k.ball((x, y, h - 1.46), .15, WARM, 11, 8, 'lamp')
    k.indoor = 0
    roof(k, b, seed)
    return k


def roof(k, b, seed):
    """a flat roof with a rim, and on it what makes each house one of its own"""
    x0, y0, x1, y1 = b['box']
    h, id_, g = b['h'] + .4, b['id'], np.random.default_rng(seed)
    plating(k, flat(h, True), lines(x0, x1, 2.4), lines(y0, y1, 2.4), ['#C9BD9F', '#C0B495', '#D2C7AA'], seed + 40, (), gap=.03, rise=(0, .02, .05), snakes=.5, kind='wall')
    for (ax, ay), (bx, by) in zip(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), ((x1, y0), (x1, y1), (x0, y1), (x0, y0))):
        upright(k, (bx + (.3 if by == y0 and ay == y0 and False else 0), by), (ax, ay), h, h + .35, ['#D2C7AA'], seed + 50, (), 3., .4, kind='wall')
    cx, cy, lx, ly = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0

    def shell(x, y, r, ry, z, paint='#5F8A78'):                                 # a beetle's back
        t = np.linspace(0, PI / 2, 8)
        k.push((x, y, h), 0)
        k.lathe([(r * math.cos(a), z * math.sin(a)) for a in t[:-1]] + [(.02, z)], paint, (0, 0, 0), 28, squash=ry / r)
        for i in range(5):
            a = -PI / 2 + PI * (i + .5) / 5
            sweep(k, [(math.cos(e) * r * 1.01, math.sin(a) * ry * math.cos(e) * .0 + math.sin(a) * ry * .92 * abs(math.cos(e)) ** .3, z * math.sin(e) * math.cos(a) ** .5 + .03) for e in np.linspace(.05, PI - .05, 13)], .09, BONE, n=6)
        k.pop()

    def funnel(x, y, r, z, paint='#8E4E2C'):
        k.lathe([(r * 1.3, 0), (r, .3), (r, z), (r * 1.25, z + .2), (r * 1.25, z + .5), (r * .9, z + .5), (r * .85, z)], paint, (x, y, h), 18), k.lathe([(r + .01, z * .6), (r + .01, z * .75)], REDS, (x, y, h), 18, cap=False)

    def scoop(x, y, yaw, s=1.):
        k.push((x, y, h), yaw)
        sweep(k, [(0, 0, 0), (0, 0, 1.1 * s), (.25 * s, 0, 1.7 * s), (.9 * s, 0, 1.9 * s)], [.42 * s, .40 * s, .46 * s, .62 * s], '#6B8C8E', n=14)
        k.lathe([(.60 * s, 0), (.1, -.2)], SOOT, (.91 * s, 0, 1.9 * s), 14, (1, 0, .15), 'dark')
        k.pop()
    if id_ == 'gatehouse':
        shell(cx, cy, 4.6, 4.6, 2.2, '#7E4634'), k.cyl((cx, cy, h + 2), (cx, cy, h + 5), .05, IRON, n=7), k.ball((cx, cy, h + 5), .12, '#D9573A', 9, 7, 'lamp'), scoop(x1 - 1.6, y0 + 1.6, 0)
    elif id_ == 'barracks':
        for i in range(4):
            shell(cx, y0 + ly * (i + .5) / 4, lx * .30, ly * .095, 1.9, ('#5F8A78', '#6B9480')[i % 2])
        for y in (y0 + 3, cy, y1 - 3):
            funnel(x0 + 3, y, .45, 2.6), scoop(x1 - 3, y + 2, 0)
    elif id_ == 'post':
        k.lathe([(8, 0), (8.4, .5), (8.2, 2.6), (8.8, 3.0), (7.6, 3.5), (.02, 5.2)], '#D9CFB4', (cx, cy - 4, h), 30, kind='wall')
        k.lathe([(8.32, 1.0), (8.32, 2.2)], 'glass', (cx, cy - 4, h), 30, kind='glass', cap=False)
        for i in range(15):
            a = TAU * i / 15
            k.box((cx + math.cos(a) * 8.33, cy - 4 + math.sin(a) * 8.33, h + 1.6), (.2, .35, 1.5), BONE, R=rot(math.degrees(a)))
        # the mast of the radio
        for i in range(3):
            a = TAU * i / 3 + .4
            sweep(k, [(cx + math.cos(a) * 1.8 + 6, cy + 10 + math.sin(a) * 1.8, h), (cx + 6 + math.cos(a) * .5, cy + 10 + math.sin(a) * .5, h + 9), (cx + 6, cy + 10, h + 18)], [.16, .11, .06], '#8E4E2C', n=7)
        for j in range(6):
            r = 1.5 * (1 - j / 7)
            k.ring((cx + 6, cy + 10, h + 2 + j * 2.4), r, .05, '#8E4E2C', n=14, m=4)
        for z, r in ((13, 1.5), (15, 1.1), (16.6, .8)):
            k.ring((cx + 6, cy + 10, h + z), r, .04, BRASS, (0, 1, .2), 22, 5, 'metal')
        k.ball((cx + 6, cy + 10, h + 18.2), .16, '#D9573A', 10, 8, 'lamp'), funnel(x0 + 4, y1 - 4, .5, 2.2)
        # the balcony that sees the yard: on brackets, over the heads of those who talk below
        for i in range(5):
            y = 186 + i * 3.0
            sweep(k, [(x0, y, 3.2), (x0 - 1.4, y, 4.2), (x0 - 2.6, y, 4.75)], [.2, .15, .12], BONE, n=8)
        k.box((x0 - 1.4, 192, 4.9), (2.8, 14, .18), '#8A6240', 'wall')
        for i in range(15):
            k.cyl((x0 - 2.7, 185.2 + i * .97, 5), (x0 - 2.7, 185.2 + i * .97, 6), .03, BRASS, n=5)
        k.cyl((x0 - 2.7, 185, 6), (x0 - 2.7, 199, 6), .05, BRASS, n=7), k.cyl((x0 - 2.7, 185, 6), (x0, 185, 6), .05, BRASS, n=7), k.cyl((x0 - 2.7, 199, 6), (x0, 199, 6), .05, BRASS, n=7)
    elif id_ == 'works':
        for i in range(3):                                                    # saw teeth of glass towards the north
            a = x0 + lx * i / 3 + .8
            b_ = a + lx / 3 - 1.6
            Q = [(a, y0 + 2, h), (b_, y0 + 2, h), (a, y0 + 2, h + 3), (a, y1 - 2, h), (b_, y1 - 2, h), (a, y1 - 2, h + 3)]
            k.add(Q, [(0, 1, 2), (5, 4, 3)], '#D9CFB4', 'wall'), k.add(Q, [(1, 4, 5, 2)], '#7E4634', 'metal'), k.add(Q, [(0, 2, 5, 3)], 'glass', 'glass')
            for j in range(7):
                y = y0 + 2 + (ly - 4) * j / 6
                k.cyl((a - .03, y, h), (a - .03, y, h + 3), .06, BONE, n=6), k.cyl((b_, y, h + .05), (a, y, h + 3.05), .08, '#8E4E2C', n=6)
        funnel(x1 - 2.4, y1 - 3, .6, 5.0)
    elif id_ == 'store':
        for i in range(6):
            shell(cx, y0 + ly * (i + .5) / 6, lx * .44, ly * .076, 3.2, ('#6B8C8E', '#5F7F88')[i % 2])
        for y in (y0 + 8, cy, y1 - 8):
            scoop(x1 - 2.2, y + 6, 0, 1.3), scoop(x0 + 2.2, y, 180, 1.3)
    else:
        for x, y in ((cx - 6, cy - 6), (cx + 5, cy + 5)):
            k.lathe([(4.4, 0), (4.6, .4), (4.5, 3.2), (3.4, 4.6), (1.0, 5.2), (.02, 5.25)], '#6FA0A0', (x, y, h), 28, kind='metal')
            for z in (.6, 1.8, 3.0):
                k.ring((x, y, h + z), 4.6, .08, '#4F7A7C', n=30, m=5)
        for q in (-.5, .5):
            sweep(k, [(cx - 6, cy + q * 2, h + 1.4), (cx, cy + q * 3, h + 2.4), (cx + 5, cy + 2 + q, h + 1.4)], .3, '#8E4E2C', n=10)


# ---------------------------------------------------------------------------------------------- what stands about
def simple(kind, l, w, h, seed, indoor=0):
    k = Kit(seed)
    k.quiet, k.zones, k.indoor = 1, (), indoor
    T.put(k, kind, l, w, h, seed)
    k.col = []
    return k


def gangway(n, w, kind):
    """a way that climbs along x from 0 to n, to the height of the hold; its middle at y 0"""
    k = Kit(int(n))
    k.quiet, k.zones = 1, ()
    D = 5.
    L = math.hypot(n, D)
    a = math.degrees(math.atan2(D, n))
    k.push((0, 0, 0), 0, -a)
    plating(k, flat(0, True), lines(0, L, 1.2), lines(-w / 2, w / 2, 1.1), ['#7A7266', '#6E665B', '#857C6F'], 3, (), gap=.02, rise=(0, .01), snakes=.2, kind='metal')
    k.box((L / 2, 0, -.14), (L, w - .2, .2), '#5F7F88', 'metal')
    for i in range(int(L / .55)):
        k.box((i * .55 + .3, 0, .012), (.06, w - .5, .03), IRON, 'metal')
    for s in (-1, 1):
        k.box((L / 2, s * w / 2, -.05), (L, .16, .42), '#5F7F88', 'metal')
        for i in range(int(L / 2.4) + 1):
            x = min(i * 2.4, L)
            sweep(k, [(x, s * w / 2, 0), (x, s * (w / 2 + .10), .55), (x, s * w / 2, 1.07)], [.07, .05, .045], BONE, n=7)
            k.lathe([(.075, -.05), (.075, .05)], BRASS, (x, s * w / 2, 1.1), 10, (1, 0, 0), 'metal')
        k.cyl((0, s * w / 2, 1.1), (L, s * w / 2, 1.1), .05, BRASS, n=8), k.cyl((0, s * (w / 2 + .09), .58), (L, s * (w / 2 + .09), .58), .025, BRASS, n=6)
        for x in (0, L):                                                      # the rail ends in a knob
            k.ball((x, s * w / 2, 1.1), .075, BRASS, 10, 7, 'metal')
        k.box((L / 2, s * (w / 2 - .06), .10), (L, .025, .16), '#D9A93A', 'metal')      # a board along the feet
        for i in range(int(L / 4.8)):                                         # lamps in cages, outside on every second post, below the hand rail
            x, y = i * 4.8 + 2.4, s * (w / 2 + .27)
            k.cyl((x, s * (w / 2 + .08), .80), (x, y, .86), .022, IRON, n=6), k.lathe([(.03, .10), (.09, .05), (.10, .03), (.10, 0)], IRON, (x, y, .78), 12, kind='metal')
            k.lathe([(.02, -.24), (.06, -.21), (.075, -.10), (.06, 0)], WARM, (x, y, .78), 12, kind='lamp')
            for j in range(6):
                a = TAU * j / 6
                sweep(k, [(x + .095 * math.cos(a), y + .095 * math.sin(a), .79), (x + .10 * math.cos(a), y + .10 * math.sin(a), .66), (x + .03 * math.cos(a), y + .03 * math.sin(a), .52)], .007, IRON, n=4)
            k.ring((x, y, .67), .10, .007, IRON, n=12, m=4)
    k.pop()
    for i in range(1, int(n / 8) + 1):                                        # legs under it
        x = i * n / (int(n / 8) + 1)
        z = D * x / n
        for s in (-1, 1):
            sweep(k, [(x, s * (w / 2 + .5), 0), (x, s * w * .42, z * .6), (x, s * w * .46, z - .2)], [.16, .10, .12], '#7E8C80', n=8)
        if z > 1.6:
            k.cyl((x, -w * .45, z * .55), (x, w * .45, z * .55), .06, '#7E8C80', n=6)
    return k


def roller(w, h):
    """a rolled door, its middle at 0, as the leaves of the ship lie"""
    k = Kit(int(w * 10))
    k.quiet, k.zones = 1, ()
    n = int(h / .42)
    for i in range(n):
        z = -h / 2 + h * (i + .5) / n
        k.box((0, 0, z), (w, .14, h / n - .03), ('#8E4E2C', '#7E4634')[i % 2], 'metal'), k.box((0, 0, z), (w, .08, h / n), IRON, 'metal')
    for s in (-1, 1):
        k.lathe([(h * .22, 0), (h * .22, .02), (h * .16, .02), (h * .16, 0)], 'cream', (0, s * .08, 0), 30, (0, s, 0), cap=False), k.lathe([(h * .09, 0), (h * .09, .025)], REDS, (0, s * .075, 0), 22, (0, s, 0))
        for x in (-w * .36, w * .36):
            k.box((x, s * .09, -h / 2 + .9), (.5, .06, .08), BRASS, 'metal')
    k.box((0, 0, -h / 2 + .06), (w, .2, .12), '#D9A93A', 'metal')
    return k


def searchlight():
    k = Kit(4)
    k.quiet, k.zones = 1, ()
    k.lathe([(.05, -.50), (.36, -.42), (.52, -.10), (.56, .42), (.60, .48), (.52, .50), (.48, .42)], '#5F7F88', (0, 0, 0), 26, (1, 0, 0), 'metal', cap=False)
    k.lathe([(.50, .38), (.3, .30), (.01, .24)], WARM, (0, 0, 0), 26, (1, 0, 0), 'lamp', cap=False)
    for i in range(5):
        k.box((.46, -.36 + .18 * i, 0), (.02, .02, 2 * math.sqrt(max(.01, .25 - (-.36 + .18 * i) ** 2))), IRON, 'metal')
    for s in (-1, 1):
        k.lathe([(.12, 0), (.12, .10)], BRASS, (0, s * .53, 0), 12, (0, s, 0), 'metal'), sweep(k, [(0, s * .64, 0), (0, s * .62, -.4), (0, s * .2, -.72), (0, 0, -.78)], .06, IRON, n=7)
    for i in range(4):
        k.ring((-.10 + i * .12, 0, 0), .55, .025, '#4F6B74', (1, 0, 0), 26, 5)
    k.cyl((0, 0, -.76), (0, 0, -1.4), .09, IRON, n=10), k.lathe([(.34, 0), (.30, .08), (.1, .12)], IRON, (0, 0, -1.4), 16)
    k.box((-.45, 0, .1), (.10, .7, .06), REDS)
    return k


def camera():
    """an eye on an arm: it looks along +x"""
    k = Kit(5)
    k.quiet, k.zones = 1, ()
    k.lathe([(.04, -.30), (.13, -.26), (.17, -.05), (.15, .16), (.19, .22), (.19, .30), (.12, .30), (.10, .2)], '#5F7F88', (0, 0, 0), 20, (1, 0, 0), 'metal', cap=False)
    k.lathe([(.12, .24), (.07, .29), (.01, .31)], '#D9573A', (0, 0, 0), 18, (1, 0, 0), 'lamp', cap=False)
    k.lathe([(.22, .18), (.24, .36), (.20, .36), (.19, .2)], IRON, (0, 0, 0), 20, (1, 0, 0), 'metal', arc=(0, 180), cap=False)
    for s in (-1, 1):
        k.lathe([(.05, 0), (.05, .04)], BRASS, (0, s * .16, 0), 10, (0, s, 0), 'metal')
    k.ring((-.05, 0, 0), .165, .02, BRASS, (1, 0, 0), 20, 5), k.cyl((-.05, 0, -.14), (-.05, 0, -.42), .035, IRON, n=8), sweep(k, [(-.28, 0, .02), (-.42, 0, -.1), (-.3, 0, -.4)], .02, SOOT, n=5)
    return k


# ---------------------------------------------------------------------------------------------- which piece where
def runs():
    """the outer wall between its openings: from, to, along which side"""
    out = []
    for yaw, fix, half, side in ((0, -HY, HX, 'n'), (90, HX, HY, 'e'), (180, HY, HX, 's'), (-90, -HX, HY, 'w')):
        cuts = []
        for q in S['gates']:
            x, y = q['at']
            if (side == 'n' and abs(y + HY) < 1) or (side == 's' and abs(y - HY) < 1):
                c = x
            elif (side == 'e' and abs(x - HX) < 1) or (side == 'w' and abs(x + HX) < 1):
                c = y
            else:
                continue
            cuts.append((c, q['w'] / 2 + (2.0 if q['kind'] == 'gate' else 0.)))
        a = -half - .4
        for c, d in sorted(cuts) + [(half + .4, 0)]:
            if c - d - a > .3:
                out.append((yaw, fix, a, c - d))
            a = c + d
    return out


def plan():
    """every mesh with the places where it stands: name, part, [[x, y, z, yaw, scale along x]], how to draw it"""
    L = {}

    def put(name, make, x, y, z=0., yaw=0., s=1., part='Station'):
        L.setdefault(name, dict(part=part, at=[], make=make))['at'].append([round(x * 100, 1), round(y * 100, 1), round(z * 100, 1), round(yaw % 360, 2), round(s, 4)])
    put('ground', ground, 0, 0)
    for yaw, fix, a, b in runs():
        n = max(1, round((b - a) / 12))
        l = (b - a) / n
        for i in range(n):
            u = a + i * l                                                    # the piece runs along its x from its beginning
            p = {0: (u, fix), 90: (fix, u), 180: (u + l, fix), -90: (fix, u + l)}[yaw]
            put('wall', wall_piece, *p, 0, yaw, l / 12)
    for q in S['gates']:
        x, y = q['at']
        yaw = 0 if abs(abs(y) - HY) < 1 else 90
        if q['kind'] == 'gate':
            put('gate_%d' % q['w'], lambda q=q: gate_piece(q['w'], 6.4 if q['w'] > 10 else 5.4, q['w'] / 2 + 2), x, y, 0, yaw)
        elif q['kind'] == 'pipe':
            put('pipe', lambda q=q: pipe_piece(q), 0, 0)
        else:
            put('gap', lambda q=q: gap_piece(q), x, y, 0, yaw)
    for b in S['buildings']:
        put('house_' + b['id'], lambda b=b: house(b), 0, 0)
    seen = {}
    for kind, _, x, y, z, yaw, l, w, h in S['props']:
        if kind == 'mech_side':                                               # belongs to its back
            continue
        if kind == 'mech_back':
            a = math.radians(yaw)
            kind, x, y, l, w = 'mech_bay', x + 3.7 * math.cos(a), y + 3.7 * math.sin(a), 9, 11
        room = int(any(b['box'][0] < x < b['box'][2] and b['box'][1] < y < b['box'][3] for b in S['buildings']))
        key = (kind, l, w, h, room)
        n = seen[key] = seen.get(key, -1) + 1
        many = dict(container=4, crates=3, crate=3, crate_big=3).get(kind, 2 if kind in ('shelf', 'bookcase', 'bunk', 'table') else 1)
        name = '%s_%s_%d%s' % (kind, '_'.join(str(q).replace('.', '') for q in (l, w, h)), n % many, '_in' * room)
        put(name, lambda k=kind, l=l, w=w, h=h, n=n % many, r_=room: simple(k, l, w, h, 11 + n * 17, r_), x, y, z, yaw)
    for w in P['ways_in'] if 'ways_in' in P else P.get('ways', []):
        if w['kind'] in ('bridge', 'gantry'):
            a, b = (w['at'][1], -w['at'][0]), (w['out'][1], -w['out'][0])
            n = math.dist(a, b) - w.get('lip', 0)
            put('gangway_' + w['id'], lambda n=n, w=w: gangway(n, w['w'], w['kind']), b[0], b[1], 0, math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])), 1., 'Gangways')
    return L


def write(i, n):
    print('mesh %-30s %7d triangles  %s %s' % (n, i['tris'], i['lo'], i['hi']), flush=True)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def meshes(what):
    L = plan()
    for n, q in L.items():
        if not what or any(n.startswith(e) for e in what):
            clear()
            k = q['make']()
            k.col = []
            ob, i = own_cloth(k).build('SM_DH_T_' + n)
            write(i, ob.name)
    for n, f in dict(searchlight=searchlight, camera=camera, **{'roller_%d' % d['w']: (lambda d=d: roller(d['w'], d['h'])) for d in S['doors'] if d['w'] > 3.5}).items():
        if not what or any(n.startswith(e) for e in what):
            clear()
            ob, i = f().build('SM_DH_T_' + n)
            write(i, ob.name)
    for w, h in sorted({(d['w'], d['h']) for d in S['doors'] if d['w'] <= 3.5}):
        for s, q in ((-1, '_L'), (1, '_R')):
            n = 'leaf_%d_%d%s' % (w * 10, h * 10, q)
            if not what or any(n.startswith(e) for e in what):
                clear()
                ob, i = leaf(w, h, 'slide', s).build('SM_DH_T_' + n)
                write(i, ob.name)


def lamps():
    """what shines, for the few real lights near her; metres in the space of the station, as in ship_inside.json"""
    out = [dict(room='yard', at=[x, y, z], power=.8, colour='warm', reach=16) for x, y, z in S['lights']]
    for kind, _, x, y, z, yaw, l, w, h in S['props']:
        if kind == 'lamp_post':
            a = math.radians(yaw)
            out.append(dict(room='yard', at=[round(x + math.cos(a), 2), round(y + math.sin(a), 2), round(h - .4, 2)], power=.7, colour='warm', reach=15))
    for b in S['buildings']:
        x0, y0, x1, y1 = b['box']
        nx, ny = max(1, round((x1 - x0) / 13)), max(1, round((y1 - y0) / 13))
        out += [dict(room=b['id'], at=[round(x0 + (x1 - x0) * (i + .5) / nx, 2), round(y0 + (y1 - y0) * (j + .5) / ny, 2), round(b['h'] - 2.2, 2)], power=round(.95 + .75 * b['light'], 2), colour='warm' if b['id'] != 'pumps' else 'cold', reach=19) for i in range(nx) for j in range(ny)]
    return out


def book():
    L = plan()
    doors = []
    for d in S['doors']:
        doors.append(dict(id=d['id'], leaf='SM_DH_T_roller_%d' % d['w'] if d['w'] > 3.5 else 'SM_DH_T_leaf_%d_%d' % (d['w'] * 10, d['h'] * 10)))
    q = dict(note='Written by ArtCollection/Tools/dh_ship/station.py. Centimetres in the space of the station; at: x, y, z, yaw, scale along x.', folder=GAME,
             pieces=[dict(mesh='SM_DH_T_' + n, part=e['part'], at=e['at']) for n, e in L.items()], doors=doors, searchlight='SM_DH_T_searchlight', camera='SM_DH_T_camera', lamps=lamps())
    rows = [' %s: %s' % (json.dumps(a), '[\n  ' + ',\n  '.join(json.dumps(e) for e in b) + ']' if isinstance(b, list) else json.dumps(b)) for a, b in q.items()]
    open(os.path.join(DATA, 'ship_station.json'), 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join(rows) + '\n}\n')
    print('book of the station: %d meshes, %d pieces, %d doors, %d lamps' % (len(L), sum(len(e['at']) for e in L.values()), len(doors), len(q['lamps'])), flush=True)


VIEWS = dict(barracks2=((-135.4, 189, 1.8), (-116, 168, 1.6)), works2=((-25, 184, 1.8), (6, 176, 1.8)), post2=((95, 174, 1.8), (72, 194, 2)), store2=((-115, -40, 1.8), (-146, -38, 2)), pumps2=((141, 114, 1.8), (120, 134, 2)), tower=((-139, -196, 2), (-150, -210, 7)), gate=((14, 246, 3), (-14, 170, 7)), masts=((60, 90, 2), (110, -60, 14)), stands=((-60, -205, 2), (-150, -160, 7)), above=((230, 330, 150), (0, 0, 0)), yard=((36, 214, 2), (70, 150, 5)), cargo=((-60, -120, 5), (-150, -20, 5)), fuel=((90, -110, 4), (140, 40, 6)), post=((30, 150, 3), (84, 190, 7)),
             store=((-133, -45.5, 1.8), (-125, 0, 3)), works=((8, 193, 1.8), (-24, 170, 2.5)), barracks=((-116, 184, 1.8), (-146, 164, 2.5)), post_in=((65, 201, 1.8), (92, 174, 3)), pumps=((121, 137, 1.8), (142, 116, 2.5)))


def look(png, views):
    import mathutils
    sc = bpy.context.scene
    L = plan()
    for n, q in L.items():
        t = time.time()
        k = q['make']()
        k.col = []
        ob, i = own_cloth(k).build('T_' + n, False)
        for j, (x, y, z, yaw, s) in enumerate(q['at']):
            o = ob if not j else bpy.data.objects.new(ob.name + str(j), ob.data)
            if j:
                sc.collection.objects.link(o)
            o.location, o.rotation_euler, o.scale = (x / 100, -y / 100, z / 100), (0, 0, -math.radians(yaw)), (s, 1, 1)
        print('%-28s %7d triangles x %d  %.1f s' % (n, i['tris'], len(q['at']), time.time() - t), flush=True)
    import inside
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 14, True, 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.view_settings.view_transform = 'Standard'
    inside.shine(bpy.data.materials['M_DH_City'])
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
    sun.data.energy, sun.data.color, sun.rotation_euler = 3.2, (1, .90, .74), (math.radians(52), 0, math.radians(35))
    sc.collection.objects.link(sun)
    wd = sc.world or bpy.data.worlds.new('w')
    sc.world = wd
    b = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND')
    b.inputs[0].default_value, b.inputs[1].default_value = (.42, .62, .88, 1), .9
    for e in lamps():
        (x, y, z), s = e['at'], e['power']
        q = bpy.data.lights.new('l', 'POINT')
        q.energy, q.color, q.shadow_soft_size = 900 * s, (1, .8, .55), .5
        o = bpy.data.objects.new('l', q)
        o.location = (x, -y, z)
        sc.collection.objects.link(o)
    for v in views or VIEWS:
        p, q = VIEWS[v]
        c = bpy.data.cameras.new('c')
        c.lens, c.clip_end = 22, 3000
        o = bpy.data.objects.new('c', c)
        sc.collection.objects.link(o)
        sc.camera = o
        o.location = (p[0], -p[1], p[2])
        o.rotation_euler = (mathutils.Vector((q[0], -q[1], q[2])) - o.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = png.replace('.png', '_%s.png' % v)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'look':
        look(a[1], a[2:])
    elif a[0] == 'book':
        book()
    else:
        meshes([q for e in a[1:] for q in e.split(',')])
