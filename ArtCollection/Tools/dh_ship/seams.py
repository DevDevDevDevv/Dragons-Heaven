"""Can one see out of the ship where nothing is drawn? Blender: run.ps1 'dh_ship\\seams.py' ["stairs"|"rooms"]
Walks through every doorway and stair house (and every room) of the drawn meshes and looks all round; a line of sight that meets nothing is a hole."""
import bpy, sys, os, json, math, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
A, J = json.load(open(os.path.join(D, 'airship.json'), encoding='utf-8')), json.load(open(os.path.join(D, 'ship_inside.json'), encoding='utf-8'))
F = os.path.join(HERE, '..', '..', 'Environment', 'Ship', 'Inside')
what = (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or ['stairs']
V, T = [], []
n = 0


def bring(name, at=(0, 0, 0), yaw=0.):
    global n
    p = os.path.join(F, name + '.fbx')
    if not os.path.exists(p):
        return print('no', name)
    if name not in bring.known:
        old = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=p)
        new = set(bpy.data.objects) - old
        o = [q for q in new if q.type == 'MESH'][0]
        m = o.data
        m.calc_loop_triangles()
        M = np.array(o.matrix_world)
        v = np.array([w.co[:] for w in m.vertices]) @ M[:3, :3].T + M[:3, 3]
        bring.known[name] = (v * [1, -1, 1], np.array([t.vertices[:] for t in m.loop_triangles]))
        for q in new:
            bpy.data.objects.remove(q)
    v, t = bring.known[name]
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    V.append(np.column_stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]]) + np.array(at))
    T.append(t + n)
    n += len(v)


bring.known = {}
for r in A['rooms']:
    bring('SM_DH_S_' + r['id'])
for s in A['stairs']:
    bring('SM_DH_S_stair_' + s['id'])
for d in J['doors']:
    if d['passage']:
        bring(d['passage'], (d['at']['x'] / 100, d['at']['y'] / 100, d['at']['z'] / 100), d['yaw'])
v = np.concatenate(V)
B = BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, q)) for q in np.concatenate(T)])
print(len(v), 'corners', flush=True)
N = 220
g = np.pi * (3 - math.sqrt(5))
ALL = [Vector((math.cos(g * i) * math.sqrt(1 - (1 - 2 * (i + .5) / N) ** 2), math.sin(g * i) * math.sqrt(1 - (1 - 2 * (i + .5) / N) ** 2), 1 - 2 * (i + .5) / N)) for i in range(N)]


def look(name, P, far=140.):
    out = [(p, d) for p in P for d in ALL if B.ray_cast(Vector(p), d, far)[0] is None]
    if out:
        c = collections.Counter(tuple(round(q, 1) for q in p) for p, d in out)
        print('HOLE %-16s %4d of %5d lines of sight meet nothing; most from %s towards %s' % (name, len(out), len(P) * N, c.most_common(1)[0][0], [round(q, 2) for q in out[len(out) // 2][1]]), flush=True)
    return len(out)


bad = 0
if 'floor' in what:                                                          # straight down, every two centimetres, over the floor of every doorway
    down = Vector((0, 0, -1))
    for q, a, b, w in [(d['id'], d['from'], d['to'], d['w']) for d in A['doors']] + [(d['id'], d['from'], d['to'], d['w']) for s in A['stairs'] for d in s['doors']]:
        L = math.dist(a[:2], b[:2])
        e = np.array([(b[0] - a[0]) / L, (b[1] - a[1]) / L])
        miss = []
        for u in np.arange(-1., L + 1., .02):
            for t in np.arange(-w / 2 + .06, w / 2 - .05, .04):
                x, y = a[0] + e[0] * u - e[1] * t, a[1] + e[1] * u + e[0] * t
                if B.ray_cast(Vector((x, y, a[2] + .25)), down, .9)[0] is None:
                    miss.append((round(float(u), 2), round(float(t), 2)))
        if miss:
            bad += 1
            m = np.array(miss)
            print('FLOOR %-18s %5.0f cm2 open, along %.2f..%.2f of %.2f, across %.2f..%.2f of +-%.2f' % (q, len(miss) * 8, *(m[:, 0].min(), m[:, 0].max()), L, *(m[:, 1].min(), m[:, 1].max()), w / 2), flush=True)
if 'stairs' in what:
    for q, a, b in [(d['id'], d['from'], d['to']) for d in A['doors']] + [(d['id'], d['in'], d['to']) for s in A['stairs'] for d in s['doors']]:
        L = max(2, int(math.dist(a[:2], b[:2]) / .3))
        bad += look(q, [[a[k] + (b[k] - a[k]) * i / L + (h if k == 2 else 0) for k in range(3)] for i in range(L + 1) for h in (.4, 1.3, 2.2)]) > 0
    for s in A['stairs']:
        x0, y0, x1, y1 = s['box']
        bad += look('stair.' + s['id'], [(x, y, z) for z in np.arange(s['floors'][0] + 1.7, s['top'], 1.5) for x in (x0 + .9, (x0 + x1) / 2, x1 - .9) for y in (y0 + 1.6, y1 - 1.6)]) > 0
if 'rooms' in what:
    for r in A['rooms']:
        if r['use'] == 'open':
            continue
        b, o = r['box'], r['outline']
        P = [(x, y, r['z'] + h) for x in np.arange(b[0] + 1.3, b[2], 4.) for y in np.arange(b[1] + 1.3, b[3], 4.) for h in (.6, 1.7, r['h'] - .7)
             if sum(((p[1] > y) != (q[1] > y)) and x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1] + 1e-9) + p[0] for p, q in zip(o, o[1:] + o[:1])) % 2]
        bad += look(r['id'], P) > 0
print(bad, 'places with holes')
