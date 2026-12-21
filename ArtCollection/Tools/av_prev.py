"""av_prev.py -- <modules,comma> <out.png> <view set> [res]: quick studio pictures of the character in plain colours"""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, ck
a = sys.argv[sys.argv.index('--') + 1:]
COL = dict(skin='#D9A98A', mouth='#7A3A34', lid='#B57F68', eye='#F0EBDD', lash='#1E1B22', brow='#22383E', teeth='#EDE6D6', hair='#35555C', hair2='#2C474E', jacket='#93483A', ivory='#CFC4AC', trouser='#A89873', leather='#6B4430',
           glove='#4E3527', suit='#34383C', blue='#5B7085', scarf='#C9B98F', canvas='#8C7F60', steel='#7B776E', bronze='#7A6643', dark='#2B2A29', frame='#5D5A55', visor='#A8702F', amber='#A8702F', red='#87493D', rubber='#232221',
           lens='#3A2219', hose='#3C3835', hosered='#6D3A30', chrome='#A09D95', inner='#6B665C', cream='#B2A68B', green='#6A6F58', strap='#4A3226', belt='#5A3A28',
           coat='#44604B', hood='#2A2C2A', plate='#C2A14E', plate2='#33483B', liner='#3A342C', indigo='#2F4166', hosed='#2E2C2A')
V = {
    'face': dict(views=[(0, 0), (-38, 2), (-90, 0), (-150, 5)], size=(700, 800), target=(0, 0, 1.575), scale=.36, cols=4),
    'head': dict(views=[(0, 0), (-35, 3), (-90, 0)], size=(900, 1000), target=(0, -.02, 1.590), scale=.34, cols=3, dist=1.2, clip=2.4),
    'eyes': dict(views=[(0, 0), (-35, 3)], size=(1200, 800), target=(0, -.06, 1.585), scale=.19, cols=2, dist=1.2, clip=2.4),
    'close': dict(views=[(0, 0), (-32, 3)], size=(1000, 1000), target=(0, -.05, 1.555), scale=.20, cols=2),
    'bust': dict(views=[(-30, 4), (0, 2), (70, 6), (180, 4)], size=(800, 800), target=(0, 0, 1.47), scale=.70, cols=2),
    'full': dict(views=[(-28, 5), (0, 3), (90, 3), (180, 4)], size=(620, 1050), target=(0, .02, .88), scale=1.98, cols=4),
    'pair': dict(views=[(-28, 5), (150, 6)], size=(900, 1250), target=(0, .02, .89), scale=1.95, cols=2),
    'torso': dict(views=[(-28, 5), (25, 5), (90, 5), (180, 5)], size=(900, 900), target=(0, 0, 1.18), scale=.85, cols=2),
    'legs': dict(views=[(-28, 8), (30, 8), (90, 5), (180, 5)], size=(800, 1000), target=(0, 0, .48), scale=1.10, cols=2),
    'hand': dict(views=[(60, 10), (-60, 10), (120, 10), (0, -10)], size=(800, 800), target=(.56, -.03, .95), scale=.34, cols=2),
}[a[2]]
ck.RES = float(a[3]) if len(a) > 3 else 2
t0 = time.time()
mb.reset()
tot = 0
for mod in a[0].split(','):
    for p in importlib.import_module(mod if '_' in mod else 'av_' + mod).build():
        p.done()
        me = bpy.data.meshes.new(p.name)
        F = [list(dict.fromkeys(map(int, f))) for f in p.F]
        ok = [len(f) > 2 for f in F]
        me.from_pydata(p.V.tolist(), [], [f for f, o in zip(F, ok) if o])
        ms = sorted(set(p.M))
        for m in ms:
            mt = bpy.data.materials.get(m) or bpy.data.materials.new(m)
            c = mb.hexlin(COL.get(m, '#FF00FF'))
            mt.diffuse_color = (*c, 1)
            mt.roughness = .5
            me.materials.append(mt)
        me.polygons.foreach_set('material_index', [ms.index(m) for m, o in zip(p.M, ok) if o])
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        tot += sum(len(f.vertices) - 2 for f in me.polygons)
        ob = bpy.data.objects.new(p.name, me)
        bpy.context.scene.collection.objects.link(ob)
print('TRIS', tot, round(time.time() - t0, 1), 's')
mb.workbench(cavity=True)
bpy.context.scene.display.shading.show_backface_culling = False
mb.sheet(a[1], **V)
