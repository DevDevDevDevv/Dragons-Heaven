"""hang.py -- <machine> <bone x,y,z in metres or -> <radius> <height>: where a nozzle can hang. Looks for upright round spaces of that size, open to below, with something solid
right above to bolt it to. Prints the best places, x ahead, y left, z up, metres, with the bone that moves the metal above."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); sys.path[:0] = [W, HERE]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import place
who, rad, tall = (a := sys.argv[sys.argv.index('--') + 1:])[0], float(a[1]), float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(place.ART, *place.MACHINES[who]['fbx'].split('/')))
me = next(o for o in bpy.data.objects if o.type == 'MESH')
V = np.array([me.matrix_world @ v.co for v in me.data.vertices])
if np.ptp(V[:, 2]) > 50:
    V *= .01
polys = [tuple(p.vertices) for p in me.data.polygons]
t = BVHTree.FromPolygons([Vector(v) for v in V], polys)
names = {g.index: g.name for g in me.vertex_groups}


def bone(poly):
    w = {}
    for i in polys[poly]:
        for g in me.data.vertices[i].groups:
            w[names[g.group]] = w.get(names[g.group], 0) + g.weight
    return max(w, key=w.get) if w else '?'


ring_ = [(r * np.cos(q), r * np.sin(q)) for r in (0, rad * .5, rad) for q in np.linspace(0, 2 * np.pi, 1 if r == 0 else 10, endpoint=False)]
out = []
for x in np.arange(-3.2, 1.6, .2):
    for y in np.arange(0, 2.6, .2):
        for z in np.arange(V[:, 2].max() * .25, V[:, 2].max() * .75, .15):
            if t.find_nearest(Vector((x, y, z)), rad + .04)[0] is not None or t.find_nearest(Vector((x, y, z + tall - rad)), rad)[0] is not None:
                continue
            down = [t.ray_cast(Vector((x + a_, y + b, z)), Vector((0, 0, -1)), 60) for a_, b in ring_]
            free = np.mean([h[0] is None for h in down])
            up = [t.ray_cast(Vector((x + a_, y + b, z)), Vector((0, 0, 1)), tall + .45) for a_, b in ring_]
            held = np.mean([h[0] is not None for h in up])
            if free > .85 and held > .55:
                h = next(h for h in up if h[0] is not None)
                out.append((round(held, 2), round(free, 2), round(x, 2), round(y, 2), round(z, 2), round(float(np.mean([h[3] for h in up if h[0] is not None])), 2), bone(h[2])))
best = {}
for o in sorted(out, key=lambda o: (-o[0], o[5])):
    best.setdefault((o[2], o[3]), o)
for o in list(best.values())[:40]:
    print('held %s free %s at x %s y %s z %s, metal %s m above, bone %s' % o)
print(len(out), 'places')
