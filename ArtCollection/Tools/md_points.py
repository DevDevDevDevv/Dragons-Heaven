"""md_points.py [out.json]: where a hand or a blade meets each of the six machines. Casts lines from the front through the drawn hull (as the game has it, at rest)
and writes the point, the bone it belongs to and how thick the machine is there. Read by mechduel.py for the last blow: both machines are held together at these points."""
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(W, '..', 'Mecha', 'Exports')
# side (y, right is plus) and height of the lines, in cm
AIM = dict(Tollkeeper=dict(R=(178, 770), L=(-178, 770), Core=(0, 640)), Carillon=dict(R=(200, 560), L=(-200, 560), Core=(0, 480)), Courser=dict(R=(105, 610), L=(-105, 610), Core=(0, 560)),
           Thresher=dict(R=(150, 480), L=(-150, 480), Core=(0, 470)), Theodolite=dict(R=(130, 800), L=(-130, 800), Core=(0, 690)), Castellan=dict(R=(160, 900), L=(-160, 900), Core=(0, 780)))
out = {}
for m, aims in AIM.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(E, f'SK_{m}_LOD1.fbx'))
    J = json.load(open(os.path.join(E, f'SK_{m}.json')))['bones']
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    # which way the file lies: fitted to the bones the game knows
    names = [b.name for b in arm.data.bones if b.name in J]
    A = np.array([list(arm.matrix_world @ arm.data.bones[n].head_local) + [1.] for n in names])
    G = np.array([J[n]['at'] for n in names])
    X, *_ = np.linalg.lstsq(A, G, rcond=None)
    err = np.abs(A @ X - G).max()
    V, F, B = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        k = len(V)
        g = {v.index: v.name for v in o.vertex_groups}
        M = np.array(o.matrix_world)
        co = np.array([list(v.co) + [1.] for v in o.data.vertices]) @ M.T
        V += [tuple(p) for p in co @ X]
        for v in o.data.vertices:
            B.append(g[max(v.groups, key=lambda q: q.weight).group] if v.groups else 'root')
        F += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
    T = BVHTree.FromPolygons(V, F)
    print(f'{m}: fit {err:.2f} cm, {len(V)} points, front {max(v[0] for v in V):.0f} back {min(v[0] for v in V):.0f} top {max(v[2] for v in V):.0f}')

    def cast(y, z):
        hits, x = [], 2000.
        while len(hits) < 60:
            p, n, i, d = T.ray_cast(Vector((x, y, z)), Vector((-1, 0, 0)))
            if p is None:
                break
            hits.append((p.x, B[F[i][0]]))
            x = p.x - .5
        return hits
    zs = range(int(aims['Core'][1]) + 330, int(aims['Core'][1]) - 240, -45)
    ys = range(-280, 281, 40)
    print('   z\\y ' + ''.join(f'{y:>15}' for y in ys))
    for z in zs:
        print(f'{z:>6} ' + ''.join((lambda h: f"{h[0][0]:>5.0f} {h[0][1][:9]:<9}" if h else ' ' * 15)(cast(y, z)) for y in ys))
    out[m] = {}
    for k, (y, z) in aims.items():
        h = cast(y, z)
        out[m][k] = dict(At=[round(h[0][0], 1), y, z], Bone=h[0][1], Back=round(h[-1][0], 1)) if h else None
    print('  ', out[m])
json.dump(out, open(os.path.join(W, 'md_points.json'), 'w'), indent=1)
