"""mprev.py <short> <modules,comma|all> <outname> <view set[,view set]> [pose ...]  - clay previews, posed through the machine's rig.
Several poses or view sets give several sheets: <outname>_<pose>_<view>.png"""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, bpy, mechpose as mp
a = sys.argv[sys.argv.index('--') + 1:]
short, mods, out, vs = a[:4]
poses = a[4:] or ['rest']
C, RG = importlib.import_module(short + '_common'), importlib.import_module(short + '_rig')
MODS = importlib.import_module(short + '_model').MODS if mods == 'all' else mods.split(',')
sets = vs.split(',')
for i, pn in enumerate(poses):
    t0 = time.time()
    mb.reset()
    m = Model(short)
    for k in MODS:
        importlib.import_module(f'{short}_{k}').build(m)
    mp.apply(m, RG.bones(), C.CYL, RG.POSES[pn], getattr(RG, 'IK', ()))
    mb.build(m, pack_uv=False)
    P = np.concatenate([g.pos() for o, g, b in m.parts])
    print('PREV', pn, 'bounds', P.min(0).round(2), P.max(0).round(2))
    for v in sets:
        if v.startswith('sil'):
            mb.workbench(color='SINGLE', cavity=False, shadow=False)
            sh = bpy.context.scene.display.shading
            sh.light = 'FLAT'
            sh.single_color = (.02, .02, .02)
            sh.show_object_outline = False
            bpy.context.scene.world.color = (.8, .8, .8)
        else:
            mb.workbench()
        mb.sheet(os.path.join(W, out + (f'_{pn}' if len(poses) > 1 else '') + (f'_{v}' if len(sets) > 1 else '') + '.png'), **C.VIEWS[v])
    print('PREV', pn, 'done', round(time.time() - t0, 1), 's')
