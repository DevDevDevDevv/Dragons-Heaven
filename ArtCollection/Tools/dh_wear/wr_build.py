"""wr_build.py -- <garment+garment...|all>     garments as FBX on her skeleton (after wr_tex.py): Characters/Clothing/Exports/SK_Wear_<name>.fbx"""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
import wr_wear as W, wr_mesh as M
a = sys.argv[sys.argv.index('--') + 1:]
rig, obs = open_her()
arm, T = out_rig(rig)
for g in W.NAMES if a[0] == 'all' else a[0].split('+'):
    P = W.build(g)
    UV = pickle.load(open(os.path.join(WORK, g + '.uv'), 'rb'))
    o = M.assemble(P, 'SK_Wear_' + g, lambda p: ('W_Skin_' if g == 'Skin' else 'W_Glass_' if p.mat == 'glass' else 'W_Dye_') + p.region, UV)
    if hasattr(P[0], 'hair'):
        h = M.pressed(obs[0], P[0].hair)
        for m in list(h.modifiers):
            h.modifiers.remove(m)
        while len(h.data.uv_layers) > 1:
            h.data.uv_layers.remove(h.data.uv_layers[-1])
        h.data.uv_layers[0].name = 'UVMap'
        h.data.uv_layers.new(name='Metres')
        h.data.materials.clear()
        h.data.materials.append(material('W_Hair_Hat'))
        h.data.polygons.foreach_set('material_index', np.zeros(len(h.data.polygons), np.int32))
        for q in bpy.context.selected_objects:
            q.select_set(False)
        o.select_set(True)
        h.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
        # whatever order the join left, no point may hang on more than four bones
    n = [len(v.groups) for v in o.data.vertices]
    print(g, len(o.data.polygons), 'tris', [m.name for m in o.data.materials], 'bones a point at most', max(n), flush=True)
    export(o, arm, T, os.path.join(WEAR, 'Exports', 'SK_Wear_%s.fbx' % g))
    bpy.data.objects.remove(o)
