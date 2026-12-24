"""win_test.py: which way the faces of one window look; the room lies at -y, in the mesh at +y. run.ps1 'dh_ship\\win_test.py' "x" """
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, inside, mathutils
from inside_shell import window
from citykit import Kit, hexrgb
look = dict(lo=('#FF0000', '#00FF00'), rib='#FF00FF')
k = Kit()
window(k, 4., 3., 1., look, 1.6, bars=False)
o = k.build('try', export=False) or bpy.data.objects[-1]
me = o.data if hasattr(o, 'data') else bpy.data.meshes['try']
col = me.color_attributes['Col'].data
T = {}
for f in me.polygons:
    c = tuple(round(v, 1) for v in col[f.loop_start].color_srgb[:3])
    d = f.center - mathutils.Vector((0, f.center.y, 2.5))
    T.setdefault(c, []).append((round(f.normal.dot(d.normalized()), 1), round(f.normal.y, 1)))
for c, q in T.items():
    print('WIN', c, len(q), 'outward from the axis: mean %.2f' % (sum(a for a, _ in q) / len(q)), 'toward the room: mean %.2f' % (sum(b for _, b in q) / len(q)))
