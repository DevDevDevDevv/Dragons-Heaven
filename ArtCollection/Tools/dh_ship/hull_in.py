"""Does the hull reach into a passage, a stair house, a ladder's or lift's shaft, a vent or a room? Blender: run.ps1 'dh_ship\\hull_in.py'
The hull is solid as it is drawn, so whatever reaches in stops her."""
import bpy, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
A, J = (json.load(open(os.path.join(D, f), encoding='utf-8')) for f in ('airship.json', 'ship.json'))


def points(name, at, st=.08):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '..', '..', 'Environment', 'Ship', 'Exports', name + '.fbx'))
    o = [q for q in set(bpy.data.objects) - old if q.type == 'MESH'][0]
    m = o.data
    m.calc_loop_triangles()
    M = np.array(o.matrix_world)
    V = ((np.array([v.co[:] for v in m.vertices]) @ M[:3, :3].T + M[:3, 3]) * [1, -1, 1]) + np.array(at)
    return V[np.array([t.vertices[:] for t in m.loop_triangles])]


def inside(T, lo, hi, st=.08):
    """points of the triangles that lie in a box"""
    lo, hi = np.array(lo), np.array(hi)
    t = T[((T.min(1) < hi) & (T.max(1) > lo)).all(1)]
    out = []
    for q in t:
        n = max(2, int(max(np.linalg.norm(q[0] - q[1]), np.linalg.norm(q[1] - q[2]), np.linalg.norm(q[2] - q[0])) / st))
        n = min(n, 260)
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij')
        k = i + j <= n
        u, w = i[k] / n, j[k] / n
        p = q[0] * u[:, None] + q[1] * w[:, None] + q[2] * (1 - u - w)[:, None]
        out.append(p[((p > lo) & (p < hi)).all(1)])
    return np.concatenate(out) if out else np.zeros((0, 3))


B = []
for n, a, b, w, h in [(d['id'], d['from'], d['to'], d['w'], d['h']) for d in A['doors']] + [(d['id'], d['in'], d['to'], d['w'], d['h']) for s in A['stairs'] for d in s['doors']]:
    x = [min(a[i], b[i]) - (0 if abs(a[i] - b[i]) > .05 else w / 2 - .12) for i in (0, 1)]
    y = [max(a[i], b[i]) + (0 if abs(a[i] - b[i]) > .05 else w / 2 - .12) for i in (0, 1)]
    B.append(('door ' + n, x + [a[2] + .08], y + [a[2] + h - .25]))
for s in A['stairs']:
    b = s['box']
    B.append(('stairs ' + s['id'], [b[0] + .1, b[1] + .1, s['floors'][0] + .08], [b[2] - .1, b[3] - .1, s['top'] - .1]))
for l in A['ladders']:
    x, y = l['at'][:2]
    B.append(('ladder ' + l['id'], [x - .45, y - .45, l['z'][0] + .08], [x + .45, y + .45, l['z'][1] + 1.8]))
for l in A['lifts']:
    x, y = l['at'][:2]
    z = [r['z'] for r in A['rooms'] if r['id'] in l['rooms']]
    B.append(('lift ' + l['id'], [x - l['l'] / 2 + .1, y - l['w'] / 2 + .1, min(z) + .08], [x + l['l'] / 2 - .1, y + l['w'] / 2 - .1, max(z) + 2.3]))
for v in A['vents']:
    P = v['points']
    for a, b in zip(P, P[1:]):
        B.append(('vent ' + v['id'], [min(a[i], b[i]) - .35 for i in (0, 1)] + [min(a[2], b[2]) + .08], [max(a[i], b[i]) + .35 for i in (0, 1)] + [max(a[2], b[2]) + .7]))
bad = 0
for q in J['pieces']:
    if not q['solid']:
        continue
    T = points(q['mesh'], q['at'])
    for n, lo, hi in B:
        p = inside(T, lo, hi)
        if len(p) > 3:
            bad += 1
            print('IN %-10s %-28s %6d points %s .. %s' % (q['mesh'][8:], n, len(p), p.min(0).round(2).tolist(), p.max(0).round(2).tolist()), flush=True)
print(bad, 'places where the hull reaches in')
