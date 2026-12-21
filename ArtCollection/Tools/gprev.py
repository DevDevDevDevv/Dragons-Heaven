"""gprev.py <short> <modules,comma> <outname> <view set> [lod]  - quick clay previews of any machine's modules"""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, bpy
a = sys.argv[sys.argv.index('--') + 1:]
short, mods, out, vs = a[0], a[1].split(','), a[2], a[3]
t0 = time.time()
mb.reset()
m = Model(short)
for k in mods:
    importlib.import_module(f'{short}_{k}').build(m)
print('PREV model', round(time.time() - t0, 1), 's', {k: v for k, v in m.tris().items()}, 'total', sum(m.tris().values()))
mb.build(m, pack_uv=False)
V = importlib.import_module(f'{short}_common').VIEWS[vs]
if vs.startswith('sil'):
    mb.workbench(color='SINGLE', cavity=False, shadow=False)
    sh = bpy.context.scene.display.shading
    sh.light = 'FLAT'
    sh.single_color = (.02, .02, .02)
    sh.show_object_outline = False
    bpy.context.scene.world.color = (.8, .8, .8)
else:
    mb.workbench()
mb.sheet(os.path.join(W, out + '.png'), **V)
print('PREV done', round(time.time() - t0, 1), 's')
