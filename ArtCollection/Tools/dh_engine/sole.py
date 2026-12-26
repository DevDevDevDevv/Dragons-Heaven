"""sole.py -- how much air there is under the feet of Carillon and Tollkeeper: rays from the foot jets down, on a small grid. Only prints."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import place
for who, jets in (('Carillon', ('jet_1', 'jet_2')), ('Tollkeeper', ('jet_6', 'jet_7'))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(place.ART, *place.MACHINES[who]['fbx'].split('/')))
    me = next(o for o in bpy.data.objects if o.type == 'MESH')
    V = [me.matrix_world @ v.co for v in me.data.vertices]
    k = .01 if max(v.z for v in V) > 50 else 1.
    V = [v * k for v in V]
    B = BVHTree.FromPolygons(V, [p.vertices[:] for p in me.data.polygons])
    lo = min(v.z for v in V)
    for n in place.nozzles(who):
        if n['bone'] in jets:
            at = np.array(n['at'])
            print(who, n['bone'], 'at', at.round(2), 'way', np.round(n['way'], 2), 'ground', round(lo, 2))
            for y in np.arange(-.9, .91, .3):       # up from the ground: height of the first metal over it
                r = []
                for x in np.arange(-.9, .91, .3):
                    h = B.ray_cast(Vector((at[0] + x, at[1] + y, lo - .01)), Vector((0, 0, 1)))
                    r.append('  -- ' if h[0] is None else f'{h[0].z - lo:5.2f}')
                print('   y %+.1f' % y, *r)
