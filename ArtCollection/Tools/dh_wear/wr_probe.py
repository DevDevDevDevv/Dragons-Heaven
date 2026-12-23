"""which piece of her clothing every triangle of the finished model belongs to: compares the .blend with what the build scripts make"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy, numpy as np
import ck, av_build as AB
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Characters', 'Blender', 'Character01_Avocet.blend'))
P = AB.parts()
n = {}
for p in P:
    f, c = ck.tris(p.F)
    n.setdefault(AB.slot(p), []).append((p.name, len(f)))
for s, q in n.items():
    print('KIT', s, sum(a for _, a in q), q)
for i in range(3):
    o = bpy.data.objects['SK_Avocet_LOD%d' % i]
    me = o.data
    print('OBJ', o.name, len(me.polygons), [m.name for m in me.materials], 'keys', [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None)
    mi = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', mi)
    print('  ', np.bincount(mi), 'nontri', sum(len(p.vertices) != 3 for p in me.polygons))
    print('  runs', [(int(mi[a]), int(a)) for a in np.nonzero(np.concatenate([[True], mi[1:] != mi[:-1]]))[0]][:80])
