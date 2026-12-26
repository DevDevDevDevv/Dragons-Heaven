"""room.py -- : how much room there is inside every nozzle. For each jet bone, in steps along the way it blows: the nearest and the farthest surface round the axis, cm."""
import bpy, json, os, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for f in sys.argv[sys.argv.index('--') + 1:] or ['Carillon', 'Courser', 'Theodolite', 'Castellan', 'Tollkeeper', 'Thresher']:
    J = json.load(open(os.path.join(W, 'Mecha', 'Exports', f'SK_{f}.json')))['bones']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(W, 'Mecha', 'Exports', f'SK_{f}_LOD0.fbx'))
    ob = next(o for o in bpy.data.objects if o.type == 'MESH')
    M = ob.matrix_world
    V = [M @ v.co for v in ob.data.vertices]
    lo, hi = np.min(V, 0), np.max(V, 0)
    k = 100 if hi[2] - lo[2] < 50 else 1
    t = BVHTree.FromPolygons([v * k for v in V], [tuple(p.vertices) for p in ob.data.polygons])
    print('==', f, 'box', np.round(np.array(lo) * k), np.round(np.array(hi) * k))
    names = [n for n in J if n.startswith('jet_')] + (['hull'] if f == 'Theodolite' else [])
    for n in names:
        a, b = (np.array(J[n][q], float) for q in ('at', 'to'))
        if n == 'hull':
            a = a + [-60, 0, -70]
            b = a + np.array([-.35, 0, -.94]) * 30
        flip = np.array([1, -1, 1])                 # Unreal's Y is Blender's -Y
        a, b = a * flip, b * flip
        d = (b - a) / np.linalg.norm(b - a)
        x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); x /= np.linalg.norm(x)
        y = np.cross(d, x)
        row = []
        for s in (-90, -70, -50, -40, -30, -20, -14, -8, -3, 0, 5, 15, 40):
            r = []
            for i in range(24):
                w = 2 * np.pi * i / 24
                h = t.ray_cast(Vector(a + d * s), Vector(x * np.cos(w) + y * np.sin(w)), 250)
                r.append(h[3] if h[0] else 999)
            r = np.sort(r)
            row.append(f'{s}:{r[0]:.0f}/{r[12]:.0f}/{r[-1]:.0f}')
        down = t.ray_cast(Vector(a - d * 0.5), Vector(-d), 300)
        out = t.ray_cast(Vector(a + d * 0.5), Vector(d), 1000)
        print(n, 'back', down[3] and round(down[3]), 'out', out[3] and round(out[3]), ' '.join(row))
