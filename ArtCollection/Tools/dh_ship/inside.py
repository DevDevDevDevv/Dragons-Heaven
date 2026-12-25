"""inside.py : the rooms of the Imperial airship, one mesh a room, after the plan in airship.json.
   inside.py -- look <out.png> <room> [room ...]     pictures from inside, two of each room
   inside.py -- meshes [room,room | vents | doors | stairs]
                                                     writes the FBX files (Environment/Ship/Inside/SM_DH_S_*.fbx) and Data/ship_inside.json
All meshes of rooms, stairs and vents stand in the ship's own space, their zero is the zero of the ship."""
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
from inside_shell import *
import inside_shell as S
import inside_things as T
import inside_marks
import inside_more
import inside_third
from cloths import flag_wall

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(W)))
DATA = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data')
citykit.EXP = os.path.join(ROOT, 'ArtCollection', 'Environment', 'Ship', 'Inside')
P = json.load(open(os.environ.get('DH_PLAN') or os.path.join(DATA, 'airship.json'), encoding='utf-8'))      # DH_PLAN: a plan that is only tried
ROOMS = {r['id']: r for r in P['rooms']}
GAME = '/Game/DragonsHeaven/Ship/Inside/'

# how deep the eyes of the ship reach from the wall to the hull (Agent 6 cuts the hull there)
DEEP = dict(hold=2.2, barracksS=2.2, barracksP=2.2, promenade=2.2, command=1.4, dome=.8)
STYLE = dict(Hold='steel', Engines='steel', Service='plates', Crew='plates', Works='plates', Officers='planks', Research='plates', Command='plates', Roof='steel')
STYLE_OF = dict(command='planks', inner='tiles', galley='tiles', washS='tiles', surgery='tiles', anteroom='tiles', dome='planks', cabin='planks', gallery='planks', chart='planks', gangcommand='planks', bindery='planks', archive='planks', pantry='tiles', cold='tiles', barracksS='planks', barracksP='planks', crewhall='planks', drillP='planks', training='planks', records='planks')
PAPER = {'library', 'records', 'intel', 'bindery', 'chart', 'archive', 'training', 'adjutant', 'listening'}      # where shelves hold books and not tins
OPEN = {'roof'}                                                              # no walls: under the open sky
SHAPE = {r['id']: Shape(r) for r in P['rooms']}
GLASS = (-8.4, -56.6, 32.4, -37.4)                                          # the glass vault over the winter garden belongs to the hull
# panes from one room into the next: rooms, where, how wide, from which height above the floor, how high
VIEWS = [dict(rooms=('enginecontrol', 'engine'), x=(-60, -62), y=(0, 0), w=13., z=21.1, h=2.3),
         dict(rooms=('gangworks', 'laboratory'), x=(38.3, 38.3), y=(3, 5), w=5.0, z=33.0, h=1.9),
         dict(rooms=('gangworks', 'laboratory'), x=(28.5, 28.5), y=(3, 5), w=5.4, z=33.0, h=1.9)]

# the flag hangs in the middle of the longest wall that looks this way, so wide
FLAGS = dict(mess=('x-', 3.6), training=('x+', 3.6), command=('x+', 0), inner=('x+', 3.0), adjutant=('x-', 3.0), crewhall=('x+', 3.6), hold=('x-', 7.0), trophy=('y-', 6.0), gallery=('x-', 3.4))

class Shaft:
    """one side of a part that goes up further, where no wall of the room stands under it"""
    def __init__(self, e, z0, top):
        self.e, self.z0, self.top, self.H = e, z0, top, []


def shafts(r, sh):
    out = []
    for x0, y0, x1, y1, top in sh.up:
        C = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        for i in range(4):
            a, b = np.array(C[i]), np.array(C[(i + 1) % 4])
            m, d = (a + b) / 2, (b - a) / np.linalg.norm(b - a)
            if any(e.off(*m) < .7 and abs(e.d @ d) > .9 for e in sh.E):
                continue
            p, q = np.array(C[i - 1]), np.array(C[(i + 2) % 4])
            out.append(Shaft(Edge(100 + len(out), a, b, a - p, q - b), r['z'] + r['h'], top))
    return out


class Openings:
    """what is open in the walls of a room (in the frame of each wall), in its floor, its ceiling and its galleries"""
    def __init__(self, r):
        self.r = r
        sh = self.sh = SHAPE[r['id']]
        box, z, h = r['box'], r['z'], r['h']
        self.H = {e.i: [] for e in sh.E}                                     # (u0, u1, z0, z1, what, data), heights above the floor
        self.S = shafts(r, sh)
        self.fl, self.ce = [], [u[:4] for u in sh.up]
        self.lv = [[] for _ in r.get('levels', ())]
        for d in P['doors']:
            for me, e in ((d['a'], d['from']), (d['b'], d['to'])):
                if me == r['id']:
                    self.add(e[0], e[1], d['w'], e[2], d['h'], 'door', d)
        for s in P['stairs']:
            b = s['box']
            for d in s['doors']:
                if d['room'] == r['id'] and math.dist(d['from'][:2], d['to'][:2]) > .5:
                    self.add(d['to'][0], d['to'][1], d['w'], d['to'][2], d['h'], 'stair', (s, d))
            for q in self.S:                                                 # a stair house that stands against the upper wall brings a wall of its own
                i = 0 if abs(q.e.d[0]) < .5 else 1                           # the wall stands across this axis
                if min(abs(b[i] - q.e.a[i]), abs(b[i + 2] - q.e.a[i])) < .06 and s['floors'][0] < q.top and s['top'] > q.z0:
                    u = sorted((q.e.along(b[0], b[1]), q.e.along(b[2], b[3])))
                    if u[0] < q.e.L and u[1] > 0:
                        q.H.append((max(u[0], 0.), min(u[1], q.e.L), max(s['floors'][0], q.z0) - q.z0, min(s['top'], q.top) - q.z0, 'house', s))
            if box[0] - .4 < b[2] and b[0] < box[2] + .4 and box[1] - .4 < b[3] and b[1] < box[3] + .4:
                q = (max(b[0] - .3, box[0]), max(b[1] - .3, box[1]), min(b[2] + .3, box[2]), min(b[3] + .3, box[3]))
                if q[2] - q[0] > .3 and q[3] - q[1] > .3 and s['floors'][0] < z + h and s['top'] > z:
                    self.fl.append(q)
                    if s['top'] + .5 > z + h:
                        self.ce.append(q)
        for v in P['vents']:
            for o in v['openings']:
                if o['room'] == r['id']:
                    self.add(o['wall'][0], o['wall'][1], 1.0, o['wall'][2] + .2, .9, 'vent', (v, o))
        for w in r['windows']:
            if w['face'][0] in 'xy':
                self.add(w['at'][0], w['at'][1], w['w'], w['at'][2] - w['h'] / 2, w['h'], 'window', w)
            elif w['face'] == 'z-':
                self.fl.append((w['at'][0] - w['w'] / 2, w['at'][1] - w['h'] / 2, w['at'][0] + w['w'] / 2, w['at'][1] + w['h'] / 2, 'pane'))
        for w in P['ways']:
            if w['room'] == r['id']:
                if w['kind'] == 'ladder':
                    q = w['w'] / 2
                    self.fl.append((w['at'][0] - q, w['at'][1] - q, w['at'][0] + q, w['at'][1] + q, 'hatch'))
                else:
                    self.add(w['at'][0], w['at'][1], w['w'], w['at'][2], w['h'], 'way', w)
        for w in VIEWS:
            if r['id'] in w['rooms']:
                i = w['rooms'].index(r['id'])
                self.add(w['x'][i], w['y'][i], w['w'], w['z'], w['h'], 'view', w)
        for l in P['ladders']:
            x, y = l['at']
            q = (x - .55, y - .55, x + .55, y + .55)
            if l['a'] == r['id'] != l['b']:
                self.ce.append(q)
            if l['b'] == r['id'] != l['a']:
                self.fl.append(q + ('ladder', l))
            if r['id'] in (l['a'], l['b']):
                for i, v in enumerate(r.get('levels', ())):
                    if l['z'][0] + .1 < v['z'] < l['z'][1] + .1 and Shape(v_plan(v)).has(x, y):
                        self.lv[i].append(q + (l,))
        for l in P['lifts']:
            x, y, a, b = *l['at'], l['l'] / 2, l['w'] / 2
            q = (x - a, y - b, x + a, y + b)
            for i, n in enumerate(l['rooms']):
                if n == r['id']:
                    if i:
                        self.fl.append(q)
                    if i < len(l['rooms']) - 1:
                        self.ce.append(q)
        for q in r.get('wells', ()):
            self.fl.append(tuple(q))
        for w in P['rooms']:                                                  # a hole in the floor of the room above
            for q in w.get('wells', ()):
                m = ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
                if below(w, m) is r:
                    self.ce.append(tuple(q))
        if r.get('roof') == 'glass':
            self.ce.append(GLASS)

    def add(self, x, y, w, za, h, what, data=None):
        r, sh = self.r, self.sh
        e = sh.wall_at(x, y)
        if e.off(x, y) < 1. and za < (e.top or r['z'] + r['h']) - .5:
            L, z0 = self.H[e.i], r['z']
        else:
            q = min(self.S, key=lambda q: q.e.off(x, y)) if self.S else None
            if q is None or q.e.off(x, y) > 1.:
                print('!! %s: no wall for %s at %s' % (r['id'], what, (x, y, za)), flush=True)
                return
            e, L, z0 = q.e, q.H, q.z0
        u = e.along(x, y)
        if u - w / 2 < -.02 or u + w / 2 > e.L + .02:
            print('!! %s: %s at %s runs over the end of its wall' % (r['id'], what, (x, y, za)), flush=True)
        L.append((u - w / 2, u + w / 2, za - z0, za - z0 + h, what, data))


def v_plan(v):
    o = v['outline']
    X, Y = [q[0] for q in o], [q[1] for q in o]
    return dict(box=(min(X), min(Y), max(X), max(Y)), outline=o, holes=v['holes'])


def below(w, m):
    """the room under a well"""
    L = [r for r in P['rooms'] if r['z'] + r['h'] <= w['z'] + .01 and SHAPE[r['id']].has(*m)]
    return max(L, key=lambda r: r['z']) if L else None


def bones(L, step, holes, w=.35, ends=(.5, .5)):
    """ribs about every step metres; one that would cross an opening moves beside it, or goes"""
    n = max(1, int(round(L / step)))
    out = []
    for i in range(1, n):
        u = L * i / n
        for h in holes:
            if h[0] - w < u < h[1] + w:
                a, b = h[0] - w - .06, h[1] + w + .06
                u = a if abs(u - a) < abs(u - b) else b
        if ends[0] < u < L - ends[1] and not any(h[0] - w + .02 < u < h[1] + w - .02 for h in holes) and all(abs(u - q) > 1.2 for q in out):
            out.append(u)
    return out


def in_stair(e, u):
    x, y = e.at(u, .3)
    return any(q['box'][0] - .5 < x < q['box'][2] + .5 and q['box'][1] - .5 < y < q['box'][3] + .5 for q in P['stairs'])


def on(k, e, z):
    return k.push((e.a[0], e.a[1], z), e.yaw)


def seed_of(r):
    return sum(ord(c) * (i + 3) for i, c in enumerate(r['id'])) % 1000


def is_corridor(r):
    x0, y0, x1, y1 = r['box']
    return min(x1 - x0, y1 - y0) < 8 and max(x1 - x0, y1 - y0) > 18


def sections(r, O):
    """one line of the wall for every height that occurs in the room"""
    out = {}
    for e in O.sh.E:
        h = (e.top or r['z'] + r['h']) - r['z']
        out.setdefault(round(h, 2), []).append(e)
    S = {}
    for h, E in out.items():
        c = 1.9 if is_corridor(r) else 2.6 if h > 7.5 else 1.3
        top = max([q[3] for e in E for q in O.H[e.i] if q[4] != 'window' or h < 9] + [0])
        S[h] = Section(h, cove=max(.35, min(c, h - top - .3)))
    return S


def fill(k, what, data, w, h, z0, look, r, floor_z):
    """what stands in an opening of a wall; the middle of the opening at x = 0, z from the foot of the wall"""
    if what == 'window':
        window(k, w, h, z0, look, DEEP.get(r['id'], 1.6))
    elif what == 'view':
        window(k, w, h, z0, look, 1.0, flare=0., bars=r['id'] == data['rooms'][0])
    elif what == 'vent':
        with k.push((0, 0, z0 - .2)):
            vent_mouth(k, look)
    elif what == 'way':
        rim(k, w, h, look['rib'], z0, r=.32 if w > 5 else .16, y=-.12, second=REDS)
        shoulders(k, w, h, z0, look['rib'], y=-.06)
    if what in ('door', 'stair', 'way') and abs(z0 - floor_z) < .1:          # the swelling at the foot of the wall ends at the edges of the opening
        for e in (-1, 1):
            k.quiet += 1
            k.box((e * (w / 2 + .04), -.03, z0 + min(1.5, h) / 2), (.10, .22, min(1.5, h)), look['rib'])
            k.quiet -= 1


def flagged(r, sh):
    """the wall the flag hangs on"""
    w = FLAGS.get(r['id'])
    if not w or not w[1]:
        return None
    face = lambda e: max((('x+', e.n[0]), ('x-', -e.n[0]), ('y+', e.n[1]), ('y-', -e.n[1])), key=lambda q: q[1])[0]
    return max((e for e in sh.E if face(e) == w[0]), key=lambda e: e.L, default=None)


def shell(k, r):
    box, z, h = r['box'], r['z'], r['h']
    x0, y0, x1, y1 = box
    look = look_of(r)
    O = Openings(r)
    sh = O.sh
    corridor, tall = is_corridor(r), h > 7.5
    secs = sections(r, O)
    seed = seed_of(r)
    step = 2.6 if corridor else 6.0 if tall else 4.2
    pipes = r['zone'] not in ('Officers', 'Research') and r['id'] not in ('dome', 'command', 'cabin', 'gallery', 'garden')
    decks = [v['z'] - z for v in r.get('levels', ())]
    of = lambda e: secs[round((e.top or z + h) - z, 2)]
    for e in sh.E:
        sec = of(e)
        L = e.L
        with on(k, e, z):
            q = [a[:4] for a in O.H[e.i]]
            hi = sec.h > 7.5
            qf = q + ([(L / 2 - FLAGS[r['id']][1] / 2 - .25, L / 2 + FLAGS[r['id']][1] / 2 + .25)] if flagged(r, sh) is e else [])       # no rib before the flag
            B = [u for u in bones(L, step if L > 2 * step else max(2.4, L / 2), qf, ends=(max(.5, e.m0 * sec.c * .8), max(.5, e.m1 * sec.c * .8))) if not in_stair(e, u)]
            wall(k, L, sec, look, q, seed + e.i, cell=1.0 if hi else .8, ribs=B, rib_r=.24 if hi else .15, pipes=pipes and L > 2.5, edge=e, bands=[d for d in decks if 2 < d < sec.h - sec.c - 1.5])
            for a, b, c, d, what, data in O.H[e.i]:
                with k.push(((a + b) / 2, 0, 0)):
                    fill(k, what, data, b - a, d - c, c, look, r, 0)
            for j in range(int(L / 14)):                                     # the red signs, where the wall is free and high
                if r['zone'] in ('Hold', 'Engines', 'Works', 'Service', 'Crew') and h >= 5 and r['id'] not in ('trophy', 'chapel'):
                    u = (j + .5) * L / max(1, int(L / 14)) + .9
                    g = 3.4 if hi else 1.7
                    zz = (h - 2.6) * .5 + 1.1 if hi else 2.55
                    if not any(q_[0] - g / 2 - .3 < u < q_[1] + g / 2 + .3 for q_ in q) and all(abs(u - b) > g * .55 for b in B) and all(abs(d - zz) > g / 2 + .3 for d in decks):
                        glyph(k, (u, zz), g, seed + j * 7 + e.i, y=-.10)
    for a, b in zip(sh.E, sh.E[1:] + sh.E[:1]):                               # behind every corner a dark post, so that no light comes through where two walls meet
        if math.dist(a.b, b.a) < .01 and abs(a.d @ b.d) < .95:
            o = (a.n + b.n) / np.linalg.norm(a.n + b.n)                       # out of the room
            if a.m1 > 0:                                                      # not where a corner stands out into it
                k.quiet += 1
                k.cyl((*(a.b + o * .085), z - .05), (*(a.b + o * .085), max(a.top or 0, b.top or 0, z + h) + .05), .08, SOOT, n=8, kind='dark', cap=False)
                k.quiet -= 1
    n = len(sh.P)
    for a, b in zip(sh.E, sh.E[1:]):                                          # where a wall goes on higher
        if math.dist(a.b, b.a) < .01 and abs(a.d @ b.d) > .99 and (a.top or 0) != (b.top or 0):
            lo, up = (a, b) if (a.top or z + h) < (b.top or z + h) else (b, a)
            with on(k, lo, z):
                cheek(k, of(lo), lo.L if lo is a else 0., look['hi'][0], 1 if lo is a else -1)
    for s in O.S:
        with on(k, s.e, s.z0):
            q = [a[:4] for a in s.H]
            B = bones(s.e.L, 6.5, q, .5, (1.2, 1.2))
            sheer(k, s.e.L, s.top - s.z0, look, q, seed + s.e.i, [d + z - s.z0 for d in decks if d + z > s.z0 + .5], B, .3)
            for a, b, c, d, what, data in s.H:
                with k.push(((a + b) / 2, 0, 0)):
                    fill(k, what, data, b - a, d - c, c, look, r, -99)
            for j, u in enumerate(np.arange(5, s.e.L - 4, 11.)):
                zz = [d + z - s.z0 + 3.3 for d in decks if d + z > s.z0 + .5]
                if zz and all(abs(u - b) > 1.5 for b in B) and s.e.L > 20:
                    v = zz[j % len(zz)]
                    if not any(a[0] - 1.4 < u < a[1] + 1.4 and a[2] - 1.4 < v < a[3] + 1.4 for a in q):
                        glyph(k, (float(u), v), 2.4, seed + j, y=-.10)
    style = STYLE_OF.get(r['id'], STYLE[r['zone']])
    floor(k, box, z, look, [q[:4] for q in O.fl], seed + 7, style=style, cell=1.8 if tall else 1.4, shape=sh)
    sec = secs[round(h, 2)] if round(h, 2) in secs else Section(h, cove=1.3)
    inner = sh.inner(sec.c)                                                  # the coves carry the rest
    ceiling(k, inner.box, z + h, look, [q[:4] for q in O.ce], seed + 9, cell=2.2 if tall else 1.6, shape=inner)
    for u in sh.up:
        t = secs.get(round(u[4] - z, 2))
        c = t.c if t else 0
        near = lambda x, y: c if any(e.off(x, y) < .7 for e in sh.E) else 0.
        mx, my = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2
        q = (u[0] + near(u[0], my), u[1] + near(mx, u[1]), u[2] - near(u[2], my), u[3] - near(mx, u[3]))
        ceiling(k, q, u[4], look, [], seed + 19, cell=2.2)
        arches(k, r, look, u[:4], u[4], c or 1.2)
    beams_(k, r, O, sec, look, step, corridor)
    if r.get('roof') == 'glass':
        a, b, c, d = GLASS
        k.quiet += 1
        for p, q in (((a, b), (c, b)), ((c, b), (c, d)), ((c, d), (a, d)), ((a, d), (a, b))):
            sweep(k, [(*p, z + h), (*q, z + h)], .26, BRASS, n=9, kind='metal')
        k.quiet -= 1
    for q in O.fl:
        if len(q) > 4 and q[4] == 'pane':
            floor_eye(k, q, z, look)
        elif len(q) > 4 and q[4] == 'hatch':
            hatch(k, q, z)
        elif len(q) > 4 and q[4] == 'ladder':
            l = q[5]
            A = ROOMS[l['a']]
            well(k, l, A['z'] + A['h'], look)
            ladder_rail(k, l, z)
    for q in r.get('wells', ()):                                             # through the floor into the room below
        x0_, y0_, x1_, y1_ = q
        A = below(r, ((x0_ + x1_) / 2, (y0_ + y1_) / 2))
        za = A['z'] + A['h']
        C = [(x0_, y0_), (x0_, y1_), (x1_, y1_), (x1_, y0_)]
        for i in range(4):
            upright(k, C[i], C[(i + 1) % 4], za - .02, z, look['lo'], seed + i, cell=.8, high=.5)
            k.quiet += 1
            sweep(k, [(*C[i], za - .02), (*C[(i + 1) % 4], za - .02)], .16, look['rib'], n=8)
            sweep(k, [(*C[i], z + .02), (*C[(i + 1) % 4], z + .02)], .13, look['rib'], n=8)
            k.quiet -= 1
    for a, b, c, d in r.get('well_rails', ()):
        parapet(k, (a, b, z), (c, d, z), r)
    for i, v in enumerate(r.get('levels', ())):
        level(k, r, O, v, O.lv[i], look, seed + 31 * i)
    for f in P['flights']:
        if f['room'] == r['id']:
            flight(k, r, f, look)


def ladder_rail(k, l, z):
    """three sides of the hole; the open one lies ahead, or behind on the floors the plan names in "back". The same boxes stand in the plan's collision"""
    a = math.radians(l['yaw'] + (180 if any(abs(z - q) < .05 for q in l.get('back', ())) else 0))
    c = V(l['at'][0], l['at'][1], z)
    f = lambda u, v: tuple(c + V(math.cos(a) * u - math.sin(a) * v, math.sin(a) * u + math.cos(a) * v, 0))
    k.rail([f(-.62, -.62), f(-.62, .62)], 1.0, post=.7, solid=False), k.rail([f(.62, .62), f(-.62, .62)], 1.0, post=.7, solid=False), k.rail([f(-.62, -.62), f(.62, -.62)], 1.0, post=.7, solid=False)


def parapet(k, a, b, r):
    """a railing after the manner of its part of the ship: iron with a yellow line, or brass on turned posts"""
    a, b = V(*a), V(*b)
    L = float(np.linalg.norm(b - a))
    if L < .15:
        return
    d = (b - a) / L
    k.quiet += 1
    if r['zone'] in ('Hold', 'Engines', 'Service', 'Crew'):
        n = max(1, int(round(L / 1.7)))
        for i in range(n + 1):
            p = a + d * L * i / n
            k.cyl(tuple(p), tuple(p + [0, 0, 1.05]), .036, '#4B4644', n=6)
        k.cyl(tuple(a + [0, 0, 1.05]), tuple(b + [0, 0, 1.05]), .042, '#D9A93A', n=7)
        for q in (.38, .72):
            k.cyl(tuple(a + [0, 0, q]), tuple(b + [0, 0, q]), .022, '#6E6A64', n=5)
        m = (a + b) / 2
        k.box(tuple(m + [0, 0, .07]), (L, .03, .14), '#4B4644', 'metal', R=rot(math.degrees(math.atan2(d[1], d[0]))))
    else:
        n = max(1, int(round(L / 2.8)))
        for i in range(n + 1):
            p = a + d * L * i / n
            k.lathe([(.10, 0), (.10, .08), (.05, .14), (.075, .5), (.045, .84), (.08, .96), (.08, 1.02), (.10, 1.10), (.03, 1.17)], BRASS, tuple(p), 10, kind='metal')
        m = max(1, int(round(L / .42)))
        for i in range(m):
            p = a + d * L * (i + .5) / m
            k.lathe([(.035, .06), (.02, .3), (.045, .5), (.02, .72), (.03, .96)], '#93723A', tuple(p), 6, kind='metal', cap=False)
        k.cyl(tuple(a + [0, 0, 1.0]), tuple(b + [0, 0, 1.0]), .055, '#7C4A34', n=8)
        k.cyl(tuple(a + [0, 0, .07]), tuple(b + [0, 0, .07]), .03, BRASS, n=6)
    k.quiet -= 1


def level(k, r, O, v, holes, look, seed):
    """a gallery or a catwalk in a high room: plates above and below, beams along its edges, brackets from the wall or rods from the ceiling, railings"""
    z = v['z']
    sh = Shape(v_plan(v))
    iron = r['zone'] in ('Hold', 'Engines')
    H = [q[:4] for q in holes]
    walls = O.sh.E + [s.e for s in O.S if z > s.z0]
    at_wall = lambda x, y: any(e.off(x, y) < .35 for e in walls)
    floor(k, sh.box, z, look, H, seed, cell=1.1 if iron else 1.4, style='steel' if iron else STYLE_OF.get(r['id'], STYLE[r['zone']]), shape=sh)
    plating(k, flat(z - .25, False, sh), lines(sh.box[0], sh.box[2], 1.5, sh.marks()[0] + [q for e in H for q in (e[0], e[2])]), lines(sh.box[1], sh.box[3], 1.5, sh.marks()[1] + [q for e in H for q in (e[1], e[3])]),
            look['ceil'], seed + 3, [(a, c, b, d) for a, b, c, d in list(H) + sh.outside()], gap=.03, rise=(0, .03), snakes=.5)
    top = lambda x, y: next((u[4] for u in O.sh.up if u[0] < x < u[2] and u[1] < y < u[3]), r['z'] + r['h'])
    k.quiet += 1
    for e in sh.E:
        m = e.at(e.L / 2)
        if at_wall(*m):
            continue
        with on(k, e, z):
            quads(k, [[(e.L, 0, -.27), (0, 0, -.27), (0, 0, .02), (e.L, 0, .02)]], look['rib'] if not iron else '#5F5B57', 'metal')
        a, b = e.at(0), e.at(e.L)
        sweep(k, [(*a, z - .22), (*b, z - .22)], .15 if iron else .19, look['rib'], up=(0, 0, 1), n=8)
        if not iron:
            sweep(k, [(*a, z + .02), (*b, z + .02)], .06, BRASS, up=(0, 0, 1), n=6, kind='metal')
        n = int(e.L / 5.5)
        for i in range(n):                                                    # what carries it
            u = e.L * (i + .5) / n
            p = np.array(e.at(u))
            hit = [t for t in np.arange(.5, 5.2, .1) if at_wall(*(p - e.n * t))]
            inside = all(sh.has(*(p - e.n * t)) for t in np.arange(.2, hit[0] - .2, .2)) if hit else False
            if hit and inside:
                w = p - e.n * hit[0]
                g = min(2.2, .9 + hit[0] * .5)
                sweep(k, [(*w, z - g), (*(w + (p - w) * .35), z - g * .62), (*(w + (p - w) * .8), z - .42), (*(p - e.n * .1), z - .27)], [.20, .17, .13, .09], look['rib'], up=(e.d[0], e.d[1], 0), n=8, flat=1.3)
            elif i % 2 == 0 or n < 3:
                q = p - e.n * .12
                t = top(*q)
                if not any(a_ - .5 < q[0] < c_ + .5 and b_ - .5 < q[1] < d_ + .5 for a_, b_, c_, d_, *_ in O.ce if (a_, b_, c_, d_) not in [u[:4] for u in O.sh.up]):
                    k.cyl((*q, z - .2), (*q, t), .035, '#4B4644', n=6, cap=False)
                    k.lathe([(.12, 0), (.12, -.10), (.05, -.2)], look['rib'], (*q, t), 8)
                    k.lathe([(.09, -.3), (.09, .05), (.045, .12)], '#D9A93A' if iron else BRASS, (*q, z), 8)
    k.quiet -= 1
    for a, b, c, d in v['rails']:
        parapet(k, (a, b, z), (c, d, z), r)
    for q in holes:
        ladder_rail(k, q[4], z)


def flight(k, r, f, look):
    """steps in the open room"""
    a, b, w = V(*f['from']), V(*f['to']), f['w']
    d = b - a
    rise, run = float(d[2]), float(math.hypot(d[0], d[1]))
    yaw = math.degrees(math.atan2(d[1], d[0])) - 90
    n = max(2, int(round(rise / .185)))
    grand = r['id'] == 'trophy'
    iron = r['zone'] in ('Hold', 'Engines', 'Service')
    k.quiet += 1
    with k.push(tuple(a), yaw):                                              # climbs along +y
        side = lambda s, t0, t1, lo, hi, c, kind=None: k.add([(s * (w / 2 + q), y, zz) for q in (0, t1) for y, zz in ((-.1, lo), (run, rise + lo), (run, rise + hi), (-.1, hi))],
                                                             [f_ if s > 0 else f_[::-1] for f_ in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))], c, kind)
        if grand:                                                             # stone, a red runner, a banister as thick as a tree
            for i in range(n):
                y0, z1 = run * i / n, rise * (i + 1) / n
                k.box((0, y0 + run / n / 2 + .02, z1 - rise / n / 2), (w, run / n + .04, rise / n), ('#C9BFA8', '#BFB59D')[i % 2])
                k.box((0, y0 + run / n / 2, z1 + .008), (w * .55, run / n + .02, .016), '#8A322C', 'cloth')
                k.box((0, y0 - .008, z1 - rise / n / 2), (w * .55, .016, rise / n + .02), '#7E2B27', 'cloth')
                k.cyl((-w * .29, y0 + .01, z1 + .02), (w * .29, y0 + .01, z1 + .02), .014, BRASS, n=5)
            k.add([(x, y, zz) for x in (-w / 2, w / 2) for y, zz in ((0, 0), (run, 0), (run, rise - .1), (0, .02))], [(3, 2, 1, 0), (4, 5, 6, 7), (2, 6, 5, 1)], '#8F8672')
            for s in (-1, 1):
                side(s, 0, .34, -.1, .42, '#D8CDB8')
                sweep(k, [(s * (w / 2 + .17), y, rise * y / run + .98) for y in np.linspace(-.1, run, 5)], .11, '#7C4A34', up=(1, 0, 0), n=10)
                m = int(run / .45)
                for i in range(m):
                    y = run * (i + .5) / m
                    k.lathe([(.07, .40), (.035, .55), (.075, .68), (.035, .84), (.05, .95)], BRASS, (s * (w / 2 + .17), y, rise * y / run), 8, kind='metal', cap=False)
                k.lathe([(.26, 0), (.26, .3), (.16, .4), (.20, .9), (.12, 1.1), (.18, 1.25), (.05, 1.32)], '#7C4A34', (s * (w / 2 + .17), -.2, 0), 14)
                k.lathe([(.05, 1.32), (.17, 1.45), (.19, 1.62), (.12, 1.80), (.02, 1.86)], WARM, (s * (w / 2 + .17), -.2, 0), 14, kind='lamp')
        else:
            for i in range(n):
                y0, z1 = run * i / n, rise * (i + 1) / n
                k.box((0, y0 + run / n / 2, z1 - .025), (w - .04, run / n * 1.12, .05), '#75706A' if iron else '#8A6240', 'metal' if iron else None)
                k.box((0, y0 + .015, z1 - .012), (w - .04, .04, .03), '#D9A93A' if iron else BRASS)
            for s in (-1, 1):
                side(s, 0, .07, -.16, .16, '#55524F' if iron else look['rib'], 'metal')
                P_ = [(s * (w / 2 + .035), y, rise * y / run + 1.02) for y in np.linspace(0, run, 5)]
                sweep(k, P_, .04, '#D9A93A' if iron else BRASS, up=(1, 0, 0), n=7)
                sweep(k, [(x, y, q - .42) for x, y, q in P_], .02, '#6E6A64' if iron else BRASS, up=(1, 0, 0), n=5)
                m = max(2, int(run / 1.3))
                for i in range(m + 1):
                    y = run * i / m
                    k.cyl((s * (w / 2 + .035), y, rise * y / run), (s * (w / 2 + .035), y, rise * y / run + 1.02), .026, '#4B4644' if iron else BRASS, n=5)
    k.quiet -= 1


def arches(k, r, look, u, top, c):
    """bones under the ceiling of a part that goes up"""
    x0, y0, x1, y1 = u
    lx, ly = x1 - x0, y1 - y0
    n = max(2, int(round(max(lx, ly) / 6.5)))
    k.quiet += 1
    for i in range(1, n):
        if lx >= ly:
            x = x0 + lx * i / n
            arch(k, (x, y0 + .1), (x, y1 - .1), 0, top, look['rib'], c * .92, r=.34, power=4.)
        else:
            y = y0 + ly * i / n
            arch(k, (x0 + .1, y), (x1 - .1, y), 0, top, look['rib'], c * .92, r=.34, power=4.)
    k.quiet -= 1


def beams_(k, r, O, sec, look, step, corridor):
    """bones under the ceiling, from wall to wall or from column to column"""
    x0, y0, x1, y1 = r['box']
    z, h, c = r['z'], r['h'], sec.c
    lx, ly = x1 - x0, y1 - y0
    k.quiet += 1
    over = lambda x, y: any(a - .3 < x < d + .3 and b - .3 < y < e + .3 for a, b, d, e, *_ in O.ce)
    along_x = lx >= ly or bool(O.sh.up)
    n = max(1, int(round((lx if along_x else ly) / step)))
    for i in range(1, n):
        t = x0 + lx * i / n if along_x else y0 + ly * i / n
        for a, b in (O.sh.cross(x=t) if along_x else O.sh.cross(y=t)):
            a, b = a + .12, b - .12
            if b - a < 2.5:
                continue
            m = 3 if b - a > 30 else 1
            for j in range(m):
                p, q = a + (b - a) * j / m, a + (b - a) * (j + 1) / m
                pt = (lambda v: (t, v)) if along_x else (lambda v: (v, t))
                if any(over(*pt(p + (q - p) * g)) for g in np.linspace(0, 1, 13)):
                    continue
                arch(k, pt(p), pt(q), z, h, look['rib'], c * (.92 if m == 1 else .62), r=.13 if h < 7 else .26, power=4.5 if q - p > 9 else 3.)
    if not corridor and r['zone'] in ('Hold', 'Engines', 'Service', 'Works') and r['id'] not in ('trophy',):  # great pipes under the ceiling
        g = np.random.default_rng(int(lx * 7 + ly))
        for i in range(2 if h < 7 else 4):
            q = .16 if h < 7 else .38
            y = y0 + ly * (.2 + .6 * g.random())
            zz = z + h - q - (.35 if h < 7 else .7)
            for a, b in O.sh.cross(y=y):
                if any(over(a + (b - a) * t, y) for t in np.linspace(0, 1, 25)):
                    continue
                k.cyl((a, y, zz), (b, y, zz), q, look['pipe'], n=12, cap=False)
                for x in np.arange(a + 1.5, b - 1, 3.6):
                    k.flange((x, y, zz), (1, 0, 0), q * 1.25, look['rib'], 14)
    k.quiet -= 1


def vent_mouth(k, look):
    """the frame of a vent; its cover is a piece of its own"""
    k.quiet += 1
    for x in (-.58, .58):
        k.box((x, -.09, .65), (.14, .14, 1.12), look['rib'])
    for z in (.13, 1.17):
        k.box((0, -.09, z), (1.30, .14, .14), look['rib'])
    for x in (-.58, .58):
        for z in (.13, 1.17):
            k.lathe([(.04, 0), (.04, .02), (.015, .035)], 'bronze', (x, -.16, z), 8, (0, -1, 0))
    k.box((0, -.10, 1.38), (.44, .03, .16), '#D9A93A')
    for i in range(3):
        k.box((-.12 + i * .12, -.12, 1.38), (.05, .012, .09), SOOT, 'dark')
    k.quiet -= 1
    A = [(-.5, .2), (.5, .2), (.5, 1.1), (-.5, 1.1)]
    for (a, b), (c, d) in zip(A, A[1:] + A[:1]):                             # through the wall to the shaft
        quads(k, [[(a, -.1, b), (c, -.1, d), (c, .32, d), (a, .32, b)]], '#4E6068', 'metal')


def floor_eye(k, q, z, look):
    """a round pane in the floor: one sees the ground, or the sea"""
    x0, y0, x1, y1 = q[:4]
    c, R = ((x0 + x1) / 2, (y0 + y1) / 2), min(x1 - x0, y1 - y0) / 2
    e = np.linspace(0, TAU, 33)
    ring = lambda r, zz: np.column_stack([c[0] + r * np.cos(e), c[1] + r * np.sin(e), np.full(33, zz)])
    sq = np.column_stack([c[0] + np.clip(R * 1.6 * np.cos(e), -R, R), c[1] + np.clip(R * 1.6 * np.sin(e), -R, R), np.full(33, z)])
    a = ring(R - .25, z)
    quads(k, np.stack([a[:-1], sq[:-1], sq[1:], a[1:]], 1), look['floor'][0], 'metal')
    b = ring(R - .1, z - 1.0)
    quads(k, np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1), '#4B5A66')
    k.ring((c[0], c[1], z + .03), R - .2, .09, look['rib'], n=36, m=7)
    k.quiet += 1
    for i in range(4):
        t = math.radians(45 * i)
        d = V(math.cos(t), math.sin(t), 0) * (R - .2)
        k.box((c[0], c[1], z - .12), (2 * (R - .2), .12, .1), '#4B4644', 'dark', R=rot(45 * i))
    k.ring((c[0], c[1], z - .1), R * .42, .06, '#4B4644', n=28, m=6)
    k.quiet -= 1
    k.block((c[0], c[1], z - .1), (2 * R, 2 * R, .2))


def hatch(k, q, z):
    x0, y0, x1, y1 = q[:4]
    k.quiet += 1
    for a, b, c, d in ((x0 - .12, y0 - .12, x1 + .12, y0), (x0 - .12, y1, x1 + .12, y1 + .12), (x0 - .12, y0, x0, y1), (x1, y0, x1 + .12, y1)):
        k.box(((a + c) / 2, (b + d) / 2, z + .04), (c - a, d - b, .10), '#D9A93A')
    k.quiet -= 1
    A = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for (a, b), (c, d) in zip(A, A[1:] + A[:1]):
        quads(k, [[(a, b, z), (c, d, z), (c, d, z - .6), (a, b, z - .6)]][0:1], '#4E6068', 'metal')


def dome_room(k, r):
    """eight sides, a low wall all round with a bench along it, and nothing but ribs of brass above"""
    look = look_of(r)
    z = r['z']
    O = Openings(r)
    sh = O.sh
    x0, y0, x1, y1 = r['box']
    c = V((x0 + x1) / 2, (y0 + y1) / 2, z)
    floor(k, r['box'], z, look, [q[:4] for q in O.fl], 5, style='planks', shape=sh)
    k.quiet += 1
    for q, p in ((3.4, BRASS), (3.1, '#3E5478'), (.9, BRASS)):                 # a compass laid into the floor
        k.lathe([(q, 0), (q, .006 + (3.4 - q) * .001)], p, tuple(c), 48, kind='metal' if p == BRASS else 'paint')
    for i in range(16):
        a, R = TAU * i / 16, 3.0 if i % 4 == 0 else 2.2 if i % 2 == 0 else 1.5
        d, n = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        k.add([tuple(c + d * .5 + n * .16 + [0, 0, .012]), tuple(c + d * R + [0, 0, .012]), tuple(c + d * .5 - n * .16 + [0, 0, .012])], [(2, 1, 0)], 'cream' if i % 4 else REDS)
    for e in sh.E:
        H = [q[:2] for q in O.H[e.i] if q[4] != 'window']
        with on(k, e, z):
            for a, _, b, _ in minus((0, 0, e.L, 1), [(p, -1, q, 2) for p, q in H]):
                k.box(((a + b) / 2, .05, .55), (b - a, .34, 1.1), look['lo'][e.i % 3])
                k.box(((a + b) / 2, .02, 1.14), (b - a + .1, .50, .09), BRASS, 'metal')
                for i in range(int((b - a) / 1.1)):
                    k.box((a + .55 + i * 1.1 + .1, -.135, .56), (.86, .03, .72), look['lo'][(e.i + i + 1) % 3])
                if b - a > 3 and in_stair(e, (a + b) / 2) is False:
                    k.box(((a + b) / 2, -.42, .43), (b - a - .8, .52, .08), '#A97C4E'), k.box(((a + b) / 2, -.34, .2), (b - a - 1.2, .10, .4), '#7E5838')
    R = 13.0
    for i in range(16):
        a = TAU * (i + .5) / 16
        rr = 12.0 / math.cos(((a + PI / 8) % (PI / 4)) - PI / 8)
        pts = [tuple(c + V(math.cos(a) * (rr + (R - rr) * min(1, b * 3)) * math.cos(b), math.sin(a) * (rr + (R - rr) * min(1, b * 3)) * math.cos(b), 1.1 + 8.6 * math.sin(b))) for b in np.linspace(0, PI / 2 - .12, 14)]
        sweep(k, pts, .13, BRASS, up=(-math.sin(a), math.cos(a), 0), n=7, kind='metal')
    for b in (.35, .75, 1.15, PI / 2 - .12):
        k.ring(tuple(c + V(0, 0, 1.1 + 8.6 * math.sin(b))), R * math.cos(b), .12, BRASS, n=48, m=6, kind='metal')
    k.quiet -= 1


def rooms_round(s):
    """for each side of a stair house: the rooms its outer wall is seen from"""
    out = {}
    for q, ((ox, oy), yaw, L) in S.sides(s['box']).items():
        a = math.radians(yaw)
        for r in P['rooms']:
            if r['id'] == 'roof' or r['z'] > s['top'] or r['z'] + r['h'] < s['floors'][0]:
                continue
            m = [(ox + math.cos(a) * L * t - math.sin(a) * .7, oy + math.sin(a) * L * t + math.cos(a) * .7) for t in (.2, .5, .8)]
            if sum(SHAPE[r['id']].has(*p) for p in m) >= 2:
                out.setdefault(q, []).append((r, look_of(r)))
    return out


def ahead(l):
    """the walls before whoever climbs a ladder: (from height, to height, how far)"""
    a, out = math.radians(l['yaw']), []
    for n in dict.fromkeys((l['a'], l['b'])):
        r = ROOMS[n]
        for t in np.arange(.4, 1.5, .02):
            if not SHAPE[n].has(l['at'][0] + math.cos(a) * t, l['at'][1] + math.sin(a) * t):
                out.append((r['z'], r['z'] + r['h'], float(t)))
                break
    return out


def room(r, export=True):
    k = Kit(sum(map(ord, r['id'])))
    z = r['z']
    k.zones, k.indoor = (), 1
    if r['id'] == 'roof':
        # the platform itself belongs to the hull; here is only what stands on it and the ring that is painted
        ring(k, (-60, 0, z + .02))
    elif r['id'] == 'dome':
        dome_room(k, r)
    else:
        shell(k, r)
    carpets(k, r)
    for i, (kind, rm, x, y, zz, yaw, l, w, h) in enumerate(P['props']):
        if rm != r['id'] or kind == 'chest':                                  # chests are things of their own in the game: their lids open
            continue
        with k.push((x, y, zz), yaw):
            T.put(k, 'books_both' if kind == 'shelf' and r['id'] in PAPER else 'prep_table' if kind == 'workbench' and r['id'] in ('galley', 'pantry') else kind, l, w, h, i * 13 + 5)
    if r['id'] != 'roof':
        dress(k, r)
    k.col = []                                                               # what stands in the way comes from the boxes of the plan
    if export:
        note_lamps(k, r)                                                      # before the cutting: it goes by the pieces as they were drawn
    x0, y0, x1, y1 = r['box']
    for s in P['stairs']:                                                     # nothing of the room may be seen in a stair house that stands in it or at its edge
        b, zb, zt = s['box'], s['floors'][0], s['top']
        if b[0] < x1 + .4 and b[2] > x0 - .4 and b[1] < y1 + .4 and b[3] > y0 - .4 and zb < max([z + r['h']] + [u[4] for u in r.get('up', ())]) and zt > z:
            carve(k, (b[0] - .06, b[1] - .06, zb - .30), (b[2] + .06, b[3] + .06, zt + .06))
    n = 'SM_DH_S_' + r['id']
    return own_cloth(k).build(n, export)


LAMPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Environment', 'Ship', 'Lamps')


def note_lamps(k, r):
    """remembers where the lamps that are drawn in this room hang, how large they are and their colour: book() chooses from them the ones that give light"""
    ends = np.cumsum([len(v) for v in k.v])
    V_, L = np.concatenate(k.v), {}
    for f, c in zip(k.f, k.c):
        if abs(c[3] - KIND['lamp']) < .01:
            b = int(np.searchsorted(ends, f[0], 'right'))
            L.setdefault(b, ([], c))[0].extend(f)
    out = []
    for q, c in L.values():
        P_ = V_[sorted(set(q))]
        a, b = P_.min(0), P_.max(0)
        out.append([round(float(e), 2) for e in (a + b) / 2] + [round(float((b - a).max()), 2)] + [round(float(e), 2) for e in c[:3]])
    os.makedirs(LAMPS, exist_ok=True)
    json.dump(out, open(os.path.join(LAMPS, r['id'] + '.json'), 'w'), separators=(',', ':'))


def lamps():
    """real lights at drawn lamps: enough for every room, well apart, in the colour of its zone. Metres, as the airship reads them. The first ones stand where the plan
    wants them; then the room is filled until no spot of its floor is far from a light. In play the ten nearest are lit, without shadows."""
    drawn = {r['id']: json.load(open(os.path.join(LAMPS, r['id'] + '.json'))) for r in P['rooms'] if os.path.exists(os.path.join(LAMPS, r['id'] + '.json'))}
    out = []
    for r in P['rooms']:
        want = [l for l in P['lamps'] if l['room'] == r['id']]
        have = [q for q in drawn.get(r['id'], ()) if q[3] < 3 and q[2] > r['z'] + 1.2]
        if not want:
            continue
        o, z, h = r['outline'], r['z'], r['h']
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1]))) / 2
        n = int(np.clip(round(area / 105), len(want), 8 if h < 9 else 12))
        reach = float(np.clip(1.55 * math.sqrt(area / n) + h * .55, 11, 30))
        sh, used = Shape(r), []
        x0, y0, x1, y1 = r['box']
        G = [(x, y) for x in np.arange(x0 + 1.5, x1 - 1, 1.5) for y in np.arange(y0 + 1.5, y1 - 1, 1.5) if sh.has(x, y)]
        top = z + min(h - .9, 5.2)
        first = [[l['at'][0], l['at'][1]] for l in want]
        mid = [list(q) for q in first]
        while len(mid) < n:                                                    # the spot farthest from every light so far
            mid.append(list(max(G, key=lambda g: min(math.dist(g, m) for m in mid))))
        for _ in range(12):                                                    # and then each in the middle of what is nearest to it
            N = [min(range(n), key=lambda i: math.dist(g, mid[i])) for g in G]
            for i in range(n):
                S_ = [g for g, q in zip(G, N) if q == i]
                if S_:
                    mid[i] = [sum(q[0] for q in S_) / len(S_), sum(q[1] for q in S_) / len(S_)]
        for i, m in enumerate(mid):
            l = min(want, key=lambda l: math.dist(l['at'][:2], m))
            zz = z + h - 2.0 if r['id'] in ('cargo', 'engine', 'hold') else top if h < 9 or i % 3 else z + h - 2.0          # in the high halls every third one hangs far up; where one walks on galleries, all of them: from below they would leave whoever stands there dark
            best = min((q for q in have if math.dist(q[:2], m) < 3.2 and abs(q[2] - zz) < 2.2 and all(math.dist(q[:2], u[:2]) > 3 for u in used)), key=lambda q: math.dist(q[:2], m), default=None)
            at = [round(float(e), 2) for e in ((best[0], best[1], best[2] - .35) if best else (m[0], m[1], zz))]
            used.append(at)
            out.append(dict(room=r['id'], at=at, power=round(l['power'] * BRIGHT * DARK.get(r['zone'], 1), 2), colour='warm' if l['colour'] == 'red' and i >= len(want) else l['colour'], reach=round(reach, 1)))
        for x, y in ENDS.get(r['id'], ()):                                         # whoever stands at the end of a gallery has a light behind her too
            out.append(dict(room=r['id'], at=[x, y, 15.0], power=2.3, colour='warm', reach=18.0))
    return out


ENDS = dict(cargo=((16.5, -23.5), (57.5, -23.5), (16.5, 23.5), (57.5, 23.5)), hold=((65.0, 6.5), (84.0, -25.0), (84.0, 25.0), (104.5, -25.5), (104.5, 25.5)),
            engine=((-97.0, -7.5), (-97.0, 7.5), (-36.5, -7.5), (-36.5, 7.5)))   # ends of the galleries, metres
BRIGHT = 1.7                                                                   # how much stronger than the plan says: found by looking at the rooms in play
DARK = dict(Hold=1.6, Engines=1.6, Command=1.45, Research=1.3, Works=1.2)      # zones painted in dark colours need more


def ring(k, o):
    for a, b, c in ((6.6, 7.2, REDS), (3.0, 3.3, 'cream')):
        e = np.linspace(0, TAU, 49)
        A, B = [np.column_stack([o[0] + q * np.cos(e), o[1] + q * np.sin(e), np.full(49, o[2])]) for q in (a, b)]
        quads(k, np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1), c)


COSY = dict(crewhall=('#7E3B2C', '#4A5E6E', '#5F6B45'), wardroom=('#3F5F4A', '#7E2B27'), smoking=('#6A3E2C', '#3E5478'), cabins=('#4A5378', '#7E2B27'), guests=('#6A3E5A', '#3E5478'), cabin=('#7E2B27',),
            promenade=('#4A5378', '#7E2B27'), library=('#3E5478', '#5E3A2A'), dome=('#3E5478',), barracksS=('#6B4A34', '#4A5E6E'), barracksP=('#5F6B45', '#6B4A34'), trophy=('#7E2B27',), listening=('#4A5378',))


def rug_round(k, x, y, z, R_, a, b):
    """a round carpet: rings of two colours, a fringe that lies a little uneven"""
    n = 36
    t = np.linspace(0, TAU, n, endpoint=False)
    wob = 1 + .012 * np.sin(t * 5 + x)
    r0 = 0.
    for r1, c in ((R_ * .30, b), (R_ * .36, a), (R_ * .78, a), (R_ * .84, b), (R_ * .96, a), (R_, b)):
        O = np.column_stack([x + np.cos(t) * r1 * wob, y + np.sin(t) * r1 * wob, np.full(n, z + (.014 if r1 < R_ else .006))])
        if r0 == 0:
            k.add(O, [tuple(range(n))], c, 'cloth')
        else:
            I = np.column_stack([x + np.cos(t) * r0 * wob, y + np.sin(t) * r0 * wob, np.full(n, z + .014)])
            j = np.roll(np.arange(n), -1)
            quads(k, np.stack([I, O, O[j], I[j]], 1), c, 'cloth')
        r0 = r1


def carpets(k, r):
    """runners along the middle of the finer rooms, and coloured lines on the floors of the working ones"""
    x0, y0, x1, y1 = r['box']
    z = r['z']
    i = r['id']
    k.quiet += 1

    def cloth(a, b, c, d, P_=('#7E2B27', '#D9A93A'), zz=None):
        zz = z if zz is None else zz
        k.box(((a + c) / 2, (b + d) / 2, zz + .008), (c - a, d - b, .016), P_[0], 'cloth')
        for q in (.12, .22):
            for e, f, g, h in ((a + q, b + q, c - q, b + q + .04), (a + q, d - q - .04, c - q, d - q), (a + q, b + q, a + q + .04, d - q), (c - q - .04, b + q, c - q, d - q)):
                k.box(((e + g) / 2, (f + h) / 2, zz + .018), (g - e, h - f, .006), P_[1], 'cloth')

    def yellow(a, b, c, d, w=.12, paint='#D9A93A'):
        k.box(((a + c) / 2, (b + d) / 2, z + .006), (abs(c - a) + w, abs(d - b) + w, .012), paint)
    if i in ('gangofficers', 'gangcommand', 'gangworks', 'portraits'):
        P_ = ('#4A5378', '#C9BFA0') if i == 'gangworks' else ('#7E2B27', '#D9A93A')
        cloth(*((x0 + .3, -1.1, x1 - .3, 1.1) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2 - 1.2, y0 + .3, (x0 + x1) / 2 + 1.2, y1 - .3)), P_)
    for q in dict(gallery=[(-29, -2.6, -12.5, 2.6), (-5.5, -2.6, 11, 2.6)], wardroom=[(24.5, 8.5, 33, 26, ('#3F5F4A', '#D9A93A')), (44, 9, 56, 20)], cabin=[(20, 8, 31, 16, ('#3E5478', '#D9A93A'))],
                  command=[(63, -1.6, 85, 1.6)], promenade=[(41.5, 70, 72, 77.5, ('#4A5378', '#C9BFA0'))], trophy=[(10.0, -43.2, 14.0, -36.5), (10.0, -49.8, 14.0, -47.4), (5.6, -58.4, 18.4, -55.6, ('#7E2B27', '#D9A93A'), 35)],
                  library=[(46.5, -48, 55.5, -39.5, ('#3E5478', '#D9A93A'))], smoking=[(67.5, -53, 74.5, -47, ('#3F5F4A', '#D9A93A'))], chapel=[(37, -48.2, 66, -45.8)], intel=[(30, -20, 40, -12, ('#4A5378', '#C9BFA0'))],
                  guests=[(37, -75.2, 83, -72.8, ('#6A3E5A', '#D9A93A'))]).get(i, ()):
        cloth(*q)
    if i == 'archive':                                                        # a round carpet under the plans, a runner from the door to it
        rug_round(k, -32, 0, z, 3.3, '#7E2B27', '#D9A93A'), cloth(-28.8, -1.0, -22.4, 1.0)
    if i in COSY:                                                             # a carpet under every group of seats, round ones under the card tables
        for n_, (kind, rm, x, y, zz, yaw, l, w, h) in enumerate(P['props']):
            if rm != i or abs(zz - z) > .1 or kind not in ('round_table', 'low_table'):
                continue
            A_, B_ = COSY[i][n_ % len(COSY[i])], ('#D9A93A', '#C9BFA0', '#D8B27A')[n_ % 3]
            if kind == 'round_table':
                rug_round(k, x, y, z, max(l, w) / 2 + 1.0, A_, B_)
            else:
                pair = [q for q in P['props'] if q[1] == i and q[0] == 'sofa' and math.dist(q[2:4], (x, y)) < 1.8]
                with k.push((x, y, z), yaw):
                    cloth(-1.75, -1.75, 1.75, 1.75, (A_, B_), 0) if len(pair) > 1 else rug_round(k, 0, 0, 0, 1.7, A_, B_)
    if i in ('hold', 'cargo', 'vehicles'):
        for y in (y0 + 2.2, y1 - 2.2):
            yellow(x0 + 1, y, x1 - 1, y)
    if i == 'hold':                                                           # the mouth of the ship: stripes of warning before the ramp
        for j in range(15):
            y = -6.4 + j * .92
            k.add([(105.6, y, z + .012), (107.4, y + .9, z + .012), (107.4, y + 1.3, z + .012), (105.6, y + .4, z + .012)], [(0, 1, 2, 3)], '#D9A93A')
        k.box((110.2, 0, z - .12), (4.1, 13.3, .24), '#5D6A6C', 'metal')       # and the deck goes on to the hinge of the ramp, under the great door
        for x in (108.6, 109.2, 111.2, 111.8):
            k.box((x, 0, z + .006), (.1, 12.9, .012), '#3E4A50', 'metal')
        for y in np.arange(-6.2, 6.3, .8):
            k.box((109.55, y, z + .007), (.22, .4, .014), '#D9A93A'), k.box((110.85, y, z + .007), (.22, .4, .014), '#D9A93A')
        for a, b in ((92, -14), (92, 4)):
            for p, q in (((a, b), (a + 10, b)), ((a, b + 10), (a + 10, b + 10)), ((a, b), (a, b + 10)), ((a + 10, b), (a + 10, b + 10))):
                yellow(*p, *q, paint='cream')
    if i in ('gangway',):
        yellow(x0 + .4, 1.55, x1 - .4, 1.55), yellow(x0 + .4, -1.55, x1 - .4, -1.55)
    k.quiet -= 1


# ---------------------------------------------------------------------------------------------- what makes a room that room
def picture(k, x, z, w, h, seed):
    """a painting in a frame, in the frame of a wall"""
    g = np.random.default_rng(seed)
    k.box((x, -.07, z), (w + .16, .08, h + .16), BRASS, 'metal')
    k.box((x, -.115, z), (w, .02, h), ('#5E4A3E', '#3E5478', '#6E4A30')[seed % 3])
    if h > w:                                                                 # an emperor
        k.lathe([(w * .30, 0), (w * .22, h * .22), (w * .10, h * .30)], ('#2E3F63', '#7E2B27', '#3F5F4A')[seed % 3], (x, -.13, z - h * .46), 14, squash=.05)
        k.lathe([(w * .13, 0), (w * .13, .012)], '#D9A98A', (x, -.13, z + h * .08), 14, (0, -1, 0))
        k.lathe([(w * .15, 0), (w * .15, .010)], ('#5C4A40', '#C9BFA0', '#2B2A30')[(seed // 3) % 3], (x, -.128, z + h * .12), 14, (0, -1, 0))
        k.box((x, -.135, z - h * .2), (w * .40, .012, .04), '#D9A93A', R=rot(0, 30))
    else:                                                                     # hills, a sun, a ship
        for i in range(3):
            q = [(x - w / 2 + w * t, -.128 - .003 * i, z - h / 2) for t in (0, 1)] + [(x + w / 2 - w * t, -.128 - .003 * i, z - h * .18 - h * .1 * i + h * .12 * math.sin(t * 5 + seed + i)) for t in np.linspace(0, 1, 9)]
            k.add(q, [tuple(range(len(q)))], ('#C9A25A', '#B7793F', '#8E5230')[i])
        k.lathe([(h * .12, 0), (h * .12, .006)], '#F1DFA0', (x + w * .25, -.126, z + h * .22), 14, (0, -1, 0))


def notice(k, x, z, seed):
    g = np.random.default_rng(seed)
    k.box((x, -.07, z), (1.5, .05, 1.0), '#8A6240')
    for i in range(7):
        k.box((x - .6 + (i % 4) * .36 + g.uniform(-.04, .04), -.10, z + .22 - (i // 4) * .42), (.26, .008, .34), ('paper', '#F1ECDF', '#C9D6D2', '#E6C9A0')[int(g.integers(4))], R=rot(0, float(g.uniform(-6, 6))))


def flag(k, x, z, w, h):
    """the flag of the Empire over the end wall"""
    flag_wall(k, x, z, w, h, int(abs(x) * 10))


def dress(k, r):
    """small things on the walls and under the ceiling that tell what a room is for"""
    i = r['id']
    x0, y0, x1, y1 = r['box']
    z, h = r['z'], r['h']
    O = Openings(r)
    sh = O.sh
    look = look_of(r)
    k.quiet += 1
    face = lambda e: max((('x+', e.n[0]), ('x-', -e.n[0]), ('y+', e.n[1]), ('y-', -e.n[1])), key=lambda q: q[1])[0]
    longest = lambda side: max((e for e in sh.E if face(e) == side), key=lambda e: e.L)
    used = {}                                                                # (wall, height) -> stretches already hung with something
    things = [(x, y, l, w, yaw, hh, zz) for kind, rm, x, y, zz, yaw, l, w, hh in P['props'] if rm == i]

    def stands(e, u, w, lo):
        """something as high as this stands before the wall here"""
        x, y = e.at(u, .5)
        return any(hh + zz > z + lo and math.hypot(x - a, y - b) < .5 * max(l, ww) + w * .5 for a, b, l, ww, yaw, hh, zz in things)

    def wall_items(E, fn, step, w, lo=1.2, hi=3.4, base=0., behind=True):
        for e in E:
            if e.L < w + 1.2:
                continue
            n = max(1, int(e.L / step))
            with on(k, e, z + base):
                for j in range(n):
                    u = e.L * (j + .5) / n
                    if any(a - w / 2 - .25 < u < b + w / 2 + .25 and c < base + hi and d > base + lo for a, b, c, d, *_ in O.H[e.i]) or in_stair(e, u):
                        continue
                    if any(abs(u - q) < (w + ww) / 2 for q, ww in used.get((e.i, base), ())) or (not behind and stands(e, u, w, lo)):
                        continue
                    used.setdefault((e.i, base), []).append((u, w))
                    fn(u, j + e.i * 3)

    # lamps along the walls: sconces like buds
    def sconce(u, j, q=None):
        q = q or min(3.0, h * .55)
        k.lathe([(.10, 0), (.12, .05), (.05, .09)], 'bronze', (u, -.05, q), 10, (0, -1, 0))
        k.lathe([(.03, 0), (.12, .10), (.13, .20), (.08, .30), (.02, .33)], WARM, (u, -.22, q - .06), 12, kind='lamp')
        k.cyl((u, -.1, q), (u, -.22, q - .04), .02, 'bronze', n=6)
    H1 = [e for e in sh.E]
    X = [e for e in H1 if face(e)[0] == 'x']
    Y = [e for e in H1 if face(e)[0] == 'y']
    # first what belongs to a certain place, then pictures and papers, then the lamps in between
    if i == 'comms':                                                          # a clock for every town
        e = longest('y+')
        with on(k, e, z):
            for j in range(9):
                u = 3.0 + j * 1.05
                if any(a - .5 < u < b + .5 for a, b, *_ in O.H[e.i]):
                    continue
                k.lathe([(.34, 0), (.34, .06), (.29, .07)], 'bronze', (u, -.05, 3.2), 22, (0, -1, 0))
                k.lathe([(.28, .072), (.28, .076)], 'cream', (u, -.05, 3.2), 22, (0, -1, 0))
                a, b = j * .9, j * 2.3
                k.box((u + math.sin(a) * .08, -.135, 3.2 + math.cos(a) * .08), (.03, .01, .18), SOOT, 'dark', R=rot(0, math.degrees(a)))
                k.box((u + math.sin(b) * .1, -.137, 3.2 + math.cos(b) * .1), (.02, .01, .24), SOOT, 'dark', R=rot(0, math.degrees(b)))
                used.setdefault((e.i, 0.), []).append((u, 1.0))
    if i == 'command':                                                        # the sky under the ceiling, the rose of the winds round the chair
        g = np.random.default_rng(11)
        U = sh.up[0] if sh.up else (0, 0, 0, 0, z + h)
        N = []
        for j in range(150):
            x, y = g.uniform(x0 + 2.5, x1 - 2.5), g.uniform(y0 + 2.5, y1 - 2.5)
            up = U[0] - .5 < x < U[2] + .5 and U[1] - .5 < y < U[3] + .5
            if up and not (U[0] + 2 < x < U[2] - 2 and U[1] + 2 < y < U[3] - 2):
                continue
            zz = (U[4] if up else z + h) - .10
            b = g.random() ** 3
            k.lathe([(.05 + .12 * b, 0), (.05 + .12 * b, .02), (.01, .03)], '#F1DFA0' if j % 5 else WARM, (x, y, zz), 5 + 3 * (j % 3), (0, 0, -1), 'paint' if j % 5 else 'lamp')
            N.append((x, y, zz))
        for a in range(0, len(N) - 1, 1):
            near = min((q for q in N[a + 1:] if q[2] == N[a][2]), key=lambda q: math.dist(q, N[a]), default=None)
            if near and math.dist(near, N[a]) < 4.2:
                k.cyl(N[a], near, .012, '#D9C27A', n=4)
        c = (88, 0, z + .012)
        for a, b, p in ((3.95, 4.15, '#D9A93A'), (5.1, 5.2, '#D9A93A'), (4.15, 5.1, '#4A5378')):
            t = np.linspace(0, TAU, 65)
            A, B = [np.column_stack([c[0] + q * np.cos(t), c[1] + q * np.sin(t), np.full(65, c[2])]) for q in (a, b)]
            quads(k, np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1), p)
        for j in range(16):
            a, L_ = TAU * j / 16, (2.0, 1.0, 1.45, 1.0)[j % 4]
            C_, S_ = math.cos(a), math.sin(a)
            for s_, p in ((1, '#D9A93A'), (-1, '#8E3A2E' if j % 4 == 0 else '#C9BFA0')):
                q = [(c[0] + C_ * 5.2, c[1] + S_ * 5.2, c[2] + .004), (c[0] + C_ * (5.2 + L_), c[1] + S_ * (5.2 + L_), c[2] + .004), (c[0] + C_ * 5.2 - s_ * S_ * .34, c[1] + S_ * 5.2 + s_ * C_ * .34, c[2] + .004)]
                k.add(q, [(0, 2, 1) if s_ < 0 else (0, 1, 2)], p)
    flags = FLAGS
    if i in flags and flags[i][1]:
        s, w = flags[i]
        wall_items([longest(s)], lambda u, j: flag(k, u, min(3.2, h - 1.76 - w * .29) if h < 7 else 6.5 if i == 'hold' else 8.1, w, w * .58), 99, w + .6, 1.2 if h < 7 else 4.3 if i == 'hold' else 6.3, 3.4 if h < 7 else 8.7 if i == 'hold' else 9.9)
    if i == 'portraits':                                                      # nine emperors, and the tenth frame
        E = sorted(X, key=lambda e: -e.L)[:2]
        n = 0
        for e in E:
            with on(k, e, z):
                for j in range(5):
                    u = e.L * (j + .5) / 5
                    if any(a - .9 < u < b + .9 for a, b, *_ in O.H[e.i]):
                        continue
                    n += 1
                    if n == 10 or (e is E[-1] and j == 4):
                        k.box((u, -.07, 2.5), (1.56, .08, 2.26), BRASS, 'metal'), k.box((u, -.115, 2.5), (1.36, .02, 2.06), SOOT, 'dark')
                    else:
                        picture(k, u, 2.5, 1.4, 2.1, n * 5 + 3)
                    k.lathe([(.05, 0), (.10, .10), (.09, .18)], WARM, (u, -.34, 3.86), 10, (0, .4, -1), 'lamp')
                    used.setdefault((e.i, 0.), []).append((u, 2.0))
    if i in ('gangofficers', 'gangcommand', 'gallery', 'wardroom', 'cabin', 'library', 'smoking', 'guests', 'trophy', 'inner', 'cabins'):
        wall_items(H1, lambda u, j: picture(k, u, 2.25, .8, 1.1, j * 3 + ord(i[1])) if j % 3 else picture(k, u, 2.3, 1.5, .9, j * 3 + 1), 4.6, 1.8, behind=False)
        if i == 'trophy':
            wall_items(H1, lambda u, j: picture(k, u, 2.6, 1.5, 2.1, j * 3 + 7), 6.0, 2.2, base=6.)
    if i in ('gangcrew', 'gangway', 'crewhall', 'mess', 'kit', 'barracksS', 'barracksP', 'post4', 'checkpoint', 'laundry', 'workshop', 'drillP', 'training', 'sickbay', 'quarter'):
        wall_items(H1, lambda u, j: notice(k, u, 2.1, j + ord(i[0])), 11, 1.9, behind=False)
    if i in ('gangway', 'enginecontrol', 'pump', 'workshop', 'machines', 'tanks', 'drying', 'cable', 'smithy', 'engine', 'vehicles', 'hold', 'cargo'):
        def meters(u, j):
            import cityrooms as R
            k.box((u, -.10, 1.75), (1.3, .10, .8), '#4E5E62', 'metal')
            for q in range(3):
                R.gauge(k, (u - .40 + q * .40, -.16, 1.88), .15, (0, -1, 0))
            for q in range(5):
                k.lathe([(.035, 0), (.035, .03), (.015, .045)], (WARM, '#D9573A', '#7FBF7A')[(q + j) % 3], (u - .4 + q * .2, -.15, 1.50), 8, (0, -1, 0), 'lamp')
            k.cyl((u - .3, -.12, 1.35), (u - .3, -.12, .3), .035, look['pipe'], n=7), k.cyl((u + .3, -.12, 1.35), (u + .3, -.12, .3), .035, '#6E7F78', n=7)
        wall_items(H1, meters, 8.5, 1.6, behind=False)
    if i in ('gangway', 'gangcrew', 'gangworks', 'hold', 'cargo', 'vehicles', 'engine', 'mess', 'crewhall', 'barracksS', 'barracksP', 'supply'):
        def hose(u, j):                                                       # against fire: a reel, an axe, a red box
            k.box((u, -.12, 1.25), (.8, .2, .9), REDS), k.box((u, -.225, 1.25), (.66, .012, .76), '#C04A3C')
            k.lathe([(.26, 0), (.26, .05), (.10, .06), (.10, .09)], BRASS, (u, -.23, 1.25), 18, (0, -1, 0))
            k.box((u + .62, -.10, 1.4), (.05, .05, .9), '#A97C4E'), k.box((u + .70, -.10, 1.78), (.22, .04, .16), '#7F8E92', 'metal')
        wall_items(H1, hose, 26, 1.7, .6, 2.0, behind=False)
    if i == 'gangcrew':                                                       # the bell for the dead
        wall_items([longest('y+')], lambda u, j: (k.box((u, -.25, 2.9), (.12, .5, .12), '#7E5838'), k.lathe([(.02, 0), (.12, -.04), (.16, -.24), (.26, -.40), (.24, -.41)], BRASS, (u, -.42, 2.86), 18, kind='metal'), k.cyl((u, -.42, 2.5), (u, -.42, 1.9), .012, '#D9BC74', n=5)), 99, .9)
    if i == 'gangcommand':                                                    # a bust in a niche
        wall_items([longest('y-')], lambda u, j: (k.lathe([(.36, 0), (.32, .08), (.24, .2), (.24, 1.0), (.32, 1.1), (.32, 1.16)], '#D8CDB8', (u, -.42, 0), 16),
                                                  k.lathe([(.12, 1.16), (.10, 1.24), (.30, 1.36), (.34, 1.5), (.11, 1.62), (.10, 1.70)], BONE, (u, -.42, 0), 18, squash=.62), k.ball((u, -.42, 1.86), .17, BONE, 16, 12, sz=1.2),
                                                  k.box((u, -.61, 1.85), (.05, .07, .09), '#EDE3CB')), 99, 1.0, 0., 2.2)
    if i == 'enginecontrol':                                                  # the slanting frames round the pane over the engines
        e = longest('x-')
        with on(k, e, z):
            for a, b, c, d, what, data in O.H[e.i]:
                if what == 'view':
                    for u in np.linspace(a - .1, b + .1, 7):
                        sweep(k, [(u, -.15, c - .15), (u, -.45, (c + d) / 2), (u, -.95, d + .5)], .06, look['rib'], n=6)
                    k.cyl((a - .2, -.95, d + .5), (b + .2, -.95, d + .5), .07, look['rib'], n=7)
    if i == 'drawing':                                                        # a model of the ship under the ceiling
        c = V(20, -15, z + 3.75)
        for s in (-1, 1):
            k.ball(tuple(c + V(.2, s * .62, 0)), .42, '#6CA3B8', 18, 10, sz=.7)
        k.lathe([(.05, -1.4), (.22, -.9), (.30, 0), (.24, .9), (.06, 1.5)], '#5F8A78', tuple(c), 14, (1, 0, 0))
        for s in (-1, 1):
            k.cyl(tuple(c + V(s * .6, 0, .2)), tuple(c + V(s * .6, 0, 1.2)), .006, 'charcoal', n=4)
    if i == 'archive':                                                        # a well of light over the plans
        c = (-32, 0)
        k.ring((c[0], c[1], z + h - .9), 3.4, .16, BRASS, n=44, m=7, kind='metal')
        k.lathe([(.01, .22), (1.4, .20), (2.6, .12), (3.2, 0)], '#F3D9A0', (c[0], c[1], z + h - .85), 40, kind='lamp', cap=False)
        for j in range(12):
            a = TAU * j / 12
            sweep(k, [(c[0] + math.cos(a) * 3.4, c[1] + math.sin(a) * 3.4, z + h - .9), (c[0] + math.cos(a) * 5.6, c[1] + math.sin(a) * 5.6, z + h - .25)], [.10, .16], BONE, n=7)
        # shelves behind the railing of the ring, all round against the wall
        for e in sh.E:
            with on(k, e, 41.4):
                for u in np.arange(1.2, e.L - .8, 1.35):
                    x, y = e.at(float(u), .5)
                    if math.hypot(x + 41.3, y) < 1.8 or any(a - .9 < u < b + .9 and d > 3.4 for a, b, c_, d, *_ in O.H[e.i]):
                        continue
                    k.box((u, -.22, 1.2), (1.2, .34, 2.3), '#5E3A2C')
                    for q in range(4):
                        x_ = u - .52
                        g = np.random.default_rng(int(u * 10) + q + e.i * 50)
                        while x_ < u + .46:
                            w = float(g.uniform(.05, .11))
                            k.box((x_ + w / 2, -.40, .36 + q * .54 + .19), (w * .9, .10, float(g.uniform(.30, .40))), ('#7E2B27', '#8E6B4A', '#3E5478', '#C9BFA0', '#3F5F4A')[int(g.integers(5))])
                            x_ += w
    dim = {'hold': 9, 'cargo': 10, 'engine': 11, 'vehicles': 9, 'pump': 8, 'drying': 8}.get(i, 5.6)
    if i not in ('dome', 'ribwalk'):
        wall_items(H1, sconce, dim, .5, 2.2, 3.4)
        for v in r.get('levels', ()):                                         # and on every deck of the high rooms
            V_ = Shape(v_plan(v))
            for e, base, H in [(e, z, O.H[e.i]) for e in sh.E] + [(s.e, s.z0, s.H) for s in O.S if v['z'] > s.z0]:
                with on(k, e, v['z']):
                    n = max(1, int(e.L / 7.5))
                    for j in range(n):
                        u = e.L * (j + .5) / n
                        zz = v['z'] - base
                        if V_.has(*e.at(u, .9)) and not in_stair(e, u) and not any(a - .5 < u < b + .5 and c < zz + 3 and d > zz + 1.8 for a, b, c, d, *_ in H):
                            sconce(u, j, 2.4)
    if i == 'ribwalk':                                                        # the ribs of the ship itself, between the wall and the skin
        for e in Y + X:
            with on(k, e, z):
                for u in np.arange(1.5, e.L - .5, 3.0):
                    if not any(a - .6 < u < b + .6 for a, b, *_ in O.H[e.i]) and not in_stair(e, u):
                        sweep(k, [(u, -.1, 0), (u, -.45, 1.4), (u, -.5, 2.9), (u, -1.5, 4.7)], [.34, .24, .20, .16], BONE, up=(1, 0, 0), n=9, flat=1.4)
    k.quiet -= 1


# ---------------------------------------------------------------------------------------------- the rest
def door_shapes():
    """every shape of a passage once: (w, h, depth, kind, colours) -> name"""
    out = {}
    for d in P['doors']:
        D = round(math.dist(d['from'][:2], d['to'][:2]), 2)
        z = ROOMS[d['a']]['zone']
        out.setdefault((d['w'], d['h'], D, d['kind'], z), 'SM_DH_S_pass_%d' % len(out))
    return out


def leaf_shapes():
    out = {}
    for d in P['doors']:
        out.setdefault((d['w'], d['h'], d['kind']), 'SM_DH_S_leaf_%d' % len(out))
    for s in P['stairs']:
        for d in s['doors']:
            out.setdefault((d['w'], d['h'], 'slide'), 'SM_DH_S_leaf_%d' % len(out))
    return out


def write(ob_info, name, k):
    print('mesh %-26s %7d triangles %4d blocks  %s %s' % (name, ob_info['tris'], ob_info['col'], ob_info['lo'], ob_info['hi']), flush=True)


def bare(k):
    """without blocks: what one bumps into comes from the plan"""
    k.col, k.bits, k.zones = [], [], ()
    return own_cloth(k)


def meshes(what):
    t = time.time()
    all_ = not what
    for r in P['rooms']:
        if all_ or r['id'] in what or 'rooms' in what:
            clear()
            ob, i = room(r)
            write(i, ob.name, None)
    if all_ or 'doors' in what or 'gates' in what:
        for (w, h, D, kind, zone), n in door_shapes().items() if 'gates' not in what else ():
            clear()
            ob, i = bare(passage(w, h, D, kind, zone)).build(n)
            write(i, n, None)
        for (w, h, kind), n in leaf_shapes().items():
            if 'gates' in what and w <= 3.5:
                continue
            clear()
            if kind in ('vault', 'safe') or w > 3.5:                          # what is wider goes up in one piece (UDHShipFrame)
                ob, i = bare(leaf(w, h, kind, 0) if w <= 3.5 else lift_gate(w, h)).build(n)
                write(i, n, None)
            else:
                for s, q in ((-1, '_L'), (1, '_R')):
                    ob, i = bare(leaf(w, h, kind, s)).build(n + q)
                    write(i, n + q, None)
    if all_ or 'doors' in what or 'gates' in what:                            # what shuts the ship towards the outside, and the gates of the lifts
        for w in P['ways']:
            if w['kind'] != 'ramp':
                clear()
                ob, i = bare(floor_hatch(w['w']) if w['kind'] == 'ladder' else lift_gate(w['w'], w['h'])).build('SM_DH_S_hatch_' + w['id'])
                write(i, ob.name, None)
        for l in P['lifts']:
            clear()
            ob, i = bare(lift_gate_small(l['l'])).build('SM_DH_S_lift_' + l['id'] + '_gate')
            write(i, ob.name, None)
    if all_ or 'stairs' in what:
        for s in P['stairs']:
            clear()
            ob, i = bare(stair_house(s, rooms_round(s))).build('SM_DH_S_stair_' + s['id'])
            write(i, ob.name, None)
        for l in P['ladders']:
            ob, i = bare(ladder(l, ahead(l))).build('SM_DH_S_ladder_' + l['id'])
            write(i, ob.name, None)
    if all_ or 'stairs' in what or 'lifts' in what:
        for l in P['lifts']:
            c, m = lift_parts(l, [ROOMS[q]['z'] + ROOMS[q]['h'] for q in l['rooms']])
            for q, n in ((c, '_cage'), (m, '_car')):
                ob, i = bare(q).build('SM_DH_S_lift_' + l['id'] + n)
                write(i, ob.name, None)
    if all_ or 'vents' in what:
        for v in P['vents']:
            clear()
            ob, i = bare(vent(v, ROOMS)).build('SM_DH_S_vent_' + v['id'].replace('.', '_'))
            write(i, ob.name, None)
        ob, i = bare(grille()).build('SM_DH_S_grille')
        write(i, ob.name, None)
        clear()
        k = Kit(3)
        k.zones, k.indoor = (), 1
        inside_marks.wheel(k, 5., 2.4)
        k.col = []
        ob, i = k.build('SM_DH_S_wheel')
        write(i, ob.name, None)
    if 'nobook' not in what:
        book()
    print('done in %.0f s' % (time.time() - t), flush=True)


def book():
    """what the game needs to put it together: which piece where"""
    D, L = door_shapes(), leaf_shapes()
    cm = lambda p: dict(x=round(p[0] * 100, 1), y=round(p[1] * 100, 1), z=round(p[2] * 100, 1))
    doors = []
    for d in P['doors']:
        A, B = d['from'], d['to']
        G = round(math.dist(A[:2], B[:2]), 2)
        yaw = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])) - 90
        doors.append(dict(id=d['id'], a=d['a'], b=d['b'], at=cm([(A[i] + B[i]) / 2 for i in range(3)]), yaw=round(yaw % 360, 1), w=d['w'] * 100, h=d['h'] * 100, kind=d['kind'], passage=D[(d['w'], d['h'], G, d['kind'], ROOMS[d['a']]['zone'])],
                          leaf=L[(d['w'], d['h'], d['kind'])], lock=d['lock']['id'] if d['lock'] else ''))
    for s in P['stairs']:
        c = V((s['box'][0] + s['box'][2]) / 2, (s['box'][1] + s['box'][3]) / 2, 0)
        for d in s['doors']:
            A, B = V(*d['from']), V(*d['to'])
            n = V(1 if A[0] > c[0] else -1, 0, 0) if d['along'] == 'x' else V(0, 1 if A[1] > c[1] else -1, 0)
            yaw = math.degrees(math.atan2(n[1], n[0])) - 90
            doors.append(dict(id=d['id'], a=d['room'], b='stair.' + s['id'], at=cm(A + n * .15), yaw=round(yaw % 360, 1), w=d['w'] * 100, h=d['h'] * 100, kind='slide', passage='', leaf=L[(d['w'], d['h'], 'slide')], lock=d['lock']['id'] if d['lock'] else ''))
    for w in P['ways']:                                                       # the hatches towards the outside: one leaf each, hung by the same rule as the doors
        if w['kind'] != 'ramp':
            o = V(w['out'][0] - w['at'][0], w['out'][1] - w['at'][1], 0)
            o = o / max(np.linalg.norm(o), 1e-6)
            at = V(*w['at']) + (V(0, 0, -.14) if w['kind'] == 'ladder' else o * .34)
            doors.append(dict(id=w['id'], a=w['room'], b='out', at=cm(at), yaw=90. if abs(o[0]) > .5 else 0., w=w['w'] * 100, h=w['h'] * 100, kind='hatch', passage='', leaf='SM_DH_S_hatch_' + w['id'], lock=''))
    grilles = []
    for v in P['vents']:
        for i, o in enumerate(v['openings']):
            # the cover looks into the room: its -y is the way out of the shaft
            yaw = math.degrees(math.atan2(o['out'][1], o['out'][0])) + 90
            grilles.append(dict(net=v['id'], opening=i, room=o['room'], at=cm(o['wall']), yaw=round(yaw % 360, 1), bolted=o['bolted']))
    q = dict(note='Written by ArtCollection/Tools/dh_ship/inside.py. Centimetres in the space of the ship.', folder=GAME,
             rooms=[dict(id=r['id'], mesh='SM_DH_S_' + r['id']) for r in P['rooms']], doors=doors,
             stairs=[dict(id=s['id'], mesh='SM_DH_S_stair_' + s['id'], rooms=[d['room'] for d in s['doors']]) for s in P['stairs']],
             ladders=[dict(id=l['id'], mesh='SM_DH_S_ladder_' + l['id'], rooms=[l['a'], l['b']]) for l in P['ladders']],
             lifts=[dict(id=l['id'], cage='SM_DH_S_lift_%s_cage' % l['id'], car='SM_DH_S_lift_%s_car' % l['id'], gate='SM_DH_S_lift_%s_gate' % l['id'], rooms=l['rooms']) for l in P['lifts']],
             vents=[dict(id=v['id'], mesh='SM_DH_S_vent_' + v['id'].replace('.', '_'), rooms=sorted({o['room'] for o in v['openings']})) for v in P['vents']], grille='SM_DH_S_grille', grilles=grilles, lamps=lamps(),
             turning=[dict(room='engine', mesh='SM_DH_S_wheel', at=[-86., 0., 23.5], axis='x', per_minute=5)])
    rows = []
    for a, b in q.items():
        rows.append(' %s: %s' % (json.dumps(a), '[\n  ' + ',\n  '.join(json.dumps(e) for e in b) + ']' if isinstance(b, list) else json.dumps(b)))
    open(os.path.join(DATA, 'ship_inside.json'), 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join(rows) + '\n}\n')
    print('book: %d rooms, %d doors, %d covers, %d lights' % (len(q['rooms']), len(doors), len(grilles), len(q['lamps'])), flush=True)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


# ---------------------------------------------------------------------------------------------- pictures
def stands(r):
    """places for the camera: where a person can stand and see far, away from each other; one more on a gallery"""
    sh, z = SHAPE[r['id']], r['z']
    B = [(q[2], q[3], math.radians(q[5]), q[6] / 2, q[7] / 2) for q in P['props'] if q[1] == r['id'] and q[4] < z + 1.6 < q[4] + q[8] + .1]
    B += [((s['box'][0] + s['box'][2]) / 2, (s['box'][1] + s['box'][3]) / 2, 0, (s['box'][2] - s['box'][0]) / 2, (s['box'][3] - s['box'][1]) / 2) for s in P['stairs'] if s['floors'][0] <= z < s['top']]
    x0, y0, x1, y1 = r['box']
    o = r['outline']

    def free(x, y, g):
        c = False
        for (a, b), (d, e) in zip(o, o[1:] + o[:1]):
            if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
                c = not c
        if not c:
            return False
        for px, py, a, l, w in B:
            u, v = x - px, y - py
            if abs(u * math.cos(a) + v * math.sin(a)) < l + g and abs(-u * math.sin(a) + v * math.cos(a)) < w + g:
                return False
        return True
    n = 9
    S = [(x, y) for i in range(n) for j in range(n) for x, y in [(x0 + (x1 - x0) * (i + .5) / n, y0 + (y1 - y0) * (j + .5) / n)] if free(x, y, .7) and all(free(x + a, y + b, .1) for a, b in ((.8, 0), (-.8, 0), (0, .8), (0, -.8)))]
    best = []
    for x, y in S:
        for i in range(24):
            a, t = TAU * i / 24, 1.
            while t < 60 and free(x + math.cos(a) * t, y + math.sin(a) * t, .05):
                t += .7
            w = sum(1 for q in (-.45, -.3, .3, .45) if free(x + math.cos(a + q) * min(t, 14) * .6, y + math.sin(a + q) * min(t, 14) * .6, 0))
            best.append((min(t, 45) + w * 5, x, y, a, t))
    best.sort(reverse=True)
    out, had = [], []
    for s, x, y, a, t in best:
        if len(had) < 2 and all(math.hypot(x - u, y - v) > min(x1 - x0, y1 - y0) * .5 and math.cos(a - c) < .3 for u, v, c in had):
            had.append((x, y, a))
            t = min(t, 22)
            out.append(((x, y, z + 1.7), (x + math.cos(a) * t, y + math.sin(a) * t, z + (1.6 if r['h'] < 7 else 3.2))))
    for l in r.get('levels', ())[:1]:
        b = max(l['boxes'], key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
        al = b[2] - b[0] > b[3] - b[1]
        x, y = (b[0] + 2, (b[1] + b[3]) / 2) if al else ((b[0] + b[2]) / 2, b[1] + 2)
        out.append(((x, y, l['z'] + 1.7), ((x0 + x1) / 2, (y0 + y1) / 2, (z + l['z']) / 2)))
    return out


def shine(m):
    """the paint of the game, near enough for a trial picture"""
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    if not any(q.type == 'VERTEX_COLOR' for q in nt.nodes):
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        nt.links.new(vc.outputs[0], bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value = 1
        gt = nt.nodes.new('ShaderNodeMath')                               # lamps shine
        gt.operation = 'COMPARE'
        gt.inputs[1].default_value, gt.inputs[2].default_value = .3, .04
        nt.links.new(vc.outputs[1], gt.inputs[0])
        nt.links.new(vc.outputs[0], bs.inputs['Emission Color'])
        ml = nt.nodes.new('ShaderNodeMath')
        ml.operation = 'MULTIPLY'
        ml.inputs[1].default_value = 2.5
        nt.links.new(gt.outputs[0], ml.inputs[0])
        nt.links.new(ml.outputs[0], bs.inputs['Emission Strength'])


def look(png, ids):
    import mathutils
    sc = bpy.context.scene
    try:
        sc.render.engine = 'CYCLES'
    except TypeError:
        pass
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 12, True, 2
    sc.render.resolution_x, sc.render.resolution_y = 1120, 630
    sc.view_settings.view_transform = 'Standard'
    for i in ids:
        clear()
        r = ROOMS[i]
        t = time.time()
        ob, info = room(r, False)
        write(info, i, None)
        print('built %s %.0f s' % (i, time.time() - t), flush=True)
        shine(bpy.data.materials['M_DH_City'])
        z, h = r['z'], r['h']
        tone = dict(warm=(1, .80, .55), red=(1, .50, .36), fire=(1, .58, .28), cold=(.82, .93, 1), green=(.80, 1, .78))
        for l in P['lamps']:
            if l['room'] == i:
                q = bpy.data.lights.new('l', 'POINT')
                q.energy = (420 if h < 7 else 1900) * l['power']
                q.color, q.shadow_soft_size = tone[l['colour']], .5
                o = bpy.data.objects.new('l', q)
                o.location = (l['at'][0], -l['at'][1], l['at'][2] - .5)
                sc.collection.objects.link(o)
        wd = sc.world or bpy.data.worlds.new('w')
        sc.world = wd
        b = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND')
        b.inputs[0].default_value, b.inputs[1].default_value = (.35, .55, .85, 1), .8
        for j, (p, q) in enumerate(stands(r)):
            c = bpy.data.cameras.new('c')
            c.lens = 19
            c.clip_end = 900
            o = bpy.data.objects.new('c', c)
            sc.collection.objects.link(o)
            sc.camera = o
            fill = bpy.data.lights.new('f', 'POINT')                          # what bounces about in the game
            fill.energy, fill.color, fill.shadow_soft_size, fill.use_shadow = 160 if h < 7 else 420, (1, .93, .82), 1.5, False
            fo = bpy.data.objects.new('f', fill)
            sc.collection.objects.link(fo)
            fo.location = (p[0], -p[1], p[2] + .3)
            o.location = (p[0], -p[1], p[2])
            o.rotation_euler = (mathutils.Vector((q[0], -q[1], q[2])) - o.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = png.replace('.png', '_%s_%d.png' % (i, j))
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(fo)
        print('%s %.0f s' % (i, time.time() - t), flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'look':
        look(a[1], a[2:])
    elif a[0] == 'book':
        book()
    else:
        meshes([q for e in a[1:] for q in e.split(',')])
