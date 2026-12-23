"""cv_prev.py -- <out.png> <view: face|full|bust|legs> <spec;spec;...>   spec: names of pieces joined by +   quick pictures in plain colours, side by side"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy, numpy as np
import mkblend as mb, ck, cv_kit
a = sys.argv[sys.argv.index('--') + 1:]
ck.RES = cv_kit.RES
mb.reset()
specs = a[2].split(';')
step = dict(face=.36, bust=.75, full=.95, legs=.7)[a[1]]
COL = dict(skin='#D9A98A', hair='#5A4334', main='#8E6A8E', second='#E6DCC4', trim='#C99A3A', bottom='#6D7F8C', leather='#6B4430', acc='#B7573F', white='#F4EFE2', iris='#4F7F86', ink='#231C1E', mouth='#7A3A34',
           line='#A0705C', lip='#CF8674', metal='#8A8578', dark='#2E2B2A', brow='#3A2C26', gold='#C9A24C', wood='#8A6440', glass='#7FA7A8', paper='#EFE4C4', sole='#2E2622')
tot = []
for i, sp in enumerate(specs):
    n = 0
    for nm in sp.split('+'):
        nm, _, look = nm.partition('~')                                      # beard_full_m2~wide, face_f1~blink,open: with that look on it
        nm, _, lod = nm.partition('@')                                       # face_f1@2: as it is drawn further off
        for p in cv_kit.piece(nm, int(lod or 0)):
            p.done()
            V0 = p.V
            for q in filter(None, look.split(',')):
                p.V = p.V + (p.morph.get(q, V0) - V0)
            F = [list(dict.fromkeys(map(int, f))) for f in p.F]
            ok = [len(f) > 2 for f in F]
            me = bpy.data.meshes.new(p.name)
            me.from_pydata((p.V + [i * step, 0, 0]).tolist(), [], [f for f, o in zip(F, ok) if o])
            ms = sorted(set(p.M))
            for m in ms:
                mt = bpy.data.materials.get(m) or bpy.data.materials.new(m)
                mt.diffuse_color = (*mb.hexlin(COL.get(m, '#FF00FF')), 1)
                me.materials.append(mt)
            me.polygons.foreach_set('material_index', [ms.index(m) for m, o in zip(p.M, ok) if o])
            me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
            me.normals_split_custom_set_from_vertices(p.normals().tolist())
            n += sum(len(f.vertices) - 2 for f in me.polygons)
            ob = bpy.data.objects.new(p.name, me)
            bpy.context.scene.collection.objects.link(ob)
    tot.append(n)
print('TRIS', dict(zip(specs, tot)))
mb.workbench(cavity=True)
bpy.context.scene.display.shading.show_backface_culling = a[1] != 'face'
N = len(specs)
mid = (N - 1) * step / 2
V = dict(face=dict(z=1.585, h=.42, views=[(0, 0), (-38, 3), (-80, 2)]), bust=dict(z=1.42, h=.85, views=[(-20, 4), (160, 6)]), full=dict(z=.92, h=2.02, views=[(-18, 4), (160, 6)]), legs=dict(z=.48, h=1.05, views=[(-20, 5), (160, 6)]))[a[1]]
W_ = N * step
px = min(1900, int(W_ / V['h'] * 620))
mb.sheet(a[0], views=V['views'], size=(px, int(px * V['h'] / W_)), target=(mid, 0, V['z']), scale=max(W_, V['h']), cols=1)
