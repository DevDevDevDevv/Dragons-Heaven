"""bore.py -- inner radius of the airship's great pipes along the axis, in units of the part Ship (1 = its scale). Only prints."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import place
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(place.ART, 'Environment', 'Ship', 'Exports', 'SM_DH_S_port.fbx'))
V, F = [], []
for o in bpy.data.objects:
    if o.type == 'MESH':
        b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]
k = .01 if max(abs(v.x) for v in V) > 1000 else 1.
V = [v * k for v in V]
B = BVHTree.FromPolygons(V, F)
print('y range', round(min(v.y for v in V)), round(max(v.y for v in V)))
for s in ('pipe_1',):                                                 # the starboard side is its mirror
    for n in place.nozzles('Airship'):
        if n['bone'].startswith(s) and n['kind'] == 'Ship':
            at, q, row = Vector(n['at']), n['scale'], []
            for z in (-1., -.6, -.2, 0, .1, .2, .3, .4, .5, .6):
                h = [B.ray_cast(at + Vector((-z * q, 0, 0)), Vector((0, np.cos(a), np.sin(a))), q * 3) for a in np.arange(0, 6.28, .524)]
                d = [x[3] / q for x in h if x[0] is not None]
                row.append(f'{min(d):.2f}' if len(d) > 9 else ' -- ')
            print(n['bone'], q, *row)
