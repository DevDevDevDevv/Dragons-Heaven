"""pokes.py: what of one room, passage, stair house or shaft stands in another room. pokes.py -- [room,room]
A line each: whose mesh, where it reaches in, how many square metres, from where to where."""
import os
import sys
W = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [W, os.path.join(os.path.dirname(W), 'dh_city')]
import json
import math
import bpy
import numpy as np
from mathutils import Matrix
from inside import P, ROOMS, SHAPE, citykit, DATA

B = json.load(open(os.path.join(DATA, 'ship_inside.json'), encoding='utf-8'))
G = .12                                                                       # so much may reach over


def spaces():
    out = []
    for s in P['stairs']:
        b = s['box']
        out.append(('stair ' + s['id'], lambda x, y, b=b: (b[0] + G < x) & (x < b[2] - G) & (b[1] + G < y) & (y < b[3] - G), s['floors'][0] + G, s['top'] - G))
    for l in P['lifts']:
        x, y, a, b = *l['at'], l['l'] / 2, l['w'] / 2
        zz = [ROOMS[q]['z'] for q in l['rooms']]
        out.append(('lift ' + l['id'], lambda X, Y, x=x, y=y, a=a, b=b: (abs(X - x) < a - G) & (abs(Y - y) < b - G), min(zz) + .3, max(zz) + 2.6))
    for r in P['rooms']:
        if r['id'] in ('roof',):
            continue
        sh, b = SHAPE[r['id']], r['box']
        def f(x, y, sh=sh, b=b):
            m = (b[0] + G < x) & (x < b[2] - G) & (b[1] + G < y) & (y < b[3] - G)
            for i in np.nonzero(m)[0]:
                m[i] = all(sh.has(x[i] + dx, y[i] + dy) for dx, dy in ((G, G), (-G, G), (G, -G), (-G, -G)))
            return m
        out.append((r['id'], f, r['z'] + G, r['z'] + r['h'] - G))
    return out


def load(n, M=None):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.fbx(filepath=os.path.join(citykit.EXP, n + '.fbx'))
    o = next(o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('UCX'))
    m = o.data
    C, A = np.empty(len(m.polygons) * 3), np.empty(len(m.polygons))
    m.polygons.foreach_get('center', C), m.polygons.foreach_get('area', A)
    X = np.array((M or Matrix()) @ o.matrix_world)
    C = C.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
    return C * [1, -1, 1], A * abs(np.linalg.det(X[:3, :3])) ** (2 / 3)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    want = set(a[0].split(',')) if a else None
    S = spaces()
    J = [(r['id'], r['mesh'], None, {r['id']}) for r in B['rooms'] if r['id'] != 'roof']
    for d in B['doors']:
        if d['passage']:
            J.append(('door ' + d['id'], d['passage'], Matrix.Translation((d['at']['x'] / 100, -d['at']['y'] / 100, d['at']['z'] / 100)) @ Matrix.Rotation(-math.radians(d['yaw']), 4, 'Z'), set()))
    J += [('stair ' + s['id'], s['mesh'], None, {'stair ' + s['id']}) for s in B['stairs']]
    n = 0
    for who, mesh, M, own in J:
        if want and who not in want:
            continue
        C, A = load(mesh, M)
        for name, f, z0, z1 in S:
            if name in own:
                continue
            m = (C[:, 2] > z0) & (C[:, 2] < z1)
            if not m.any():
                continue
            i = np.nonzero(m)[0]
            i = i[f(C[i, 0], C[i, 1])]
            if len(i) and A[i].sum() > (.25 if who.startswith('stair') or who.startswith('door') else .08):
                p, q = C[i].min(0), C[i].max(0)
                n += 1
                print('POKE %-26s in %-16s %6.2f m2  %s .. %s' % (who, name, A[i].sum(), [round(float(v), 1) for v in p], [round(float(v), 1) for v in q]), flush=True)
    print(n, 'places')
