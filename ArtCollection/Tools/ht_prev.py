"""ht_prev.py -- <modules,comma> <out.png> <view set>"""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, bpy
a = sys.argv[sys.argv.index('--') + 1:]
mb.reset()
m = Model('Breakwater')
for k in a[0].split(','):
    importlib.import_module('ht_' + k).build(m)
mb.build(m, pack_uv=False)
mb.workbench()
V = {
    'all': dict(views=[(-35, 14), (35, 10), (90, 3), (0, 3), (180, 6), (150, 22)], size=(1100, 620), target=(0, -1.0, 1.9), scale=14.5, cols=2),
    'pod': dict(views=[(40, 12), (90, 5), (60, 45), (40, -30)], size=(900, 760), target=(2.3, -2.35, 1.6), scale=3.6, cols=2),
    'hull': dict(views=[(-35, 14), (20, 4), (140, 25), (0, 60)], size=(1000, 700), target=(0, 0, 1.7), scale=10.8, cols=2),
    'prow': dict(views=[(0, 6), (-40, 14)], size=(1000, 760), target=(0, -4.0, 1.5), scale=4.6, cols=2),
    'rear': dict(views=[(180, 12), (140, 22)], size=(1000, 760), target=(0, 3.4, 2.0), scale=5.4, cols=2),
    'turret': dict(views=[(-35, 14), (35, 10), (180, 10), (90, 5), (-90, 5), (0, 60)], size=(900, 640), target=(0, -.2, 3.1), scale=5.0, cols=3),
    'gun': dict(views=[(-50, 12), (90, 2), (-30, 25)], size=(1500, 560), target=(0, -4.2, 3.0), scale=8.6, cols=1),
    'big': dict(views=[(-34, 10), (145, 16)], size=(1500, 900), target=(0, -1.3, 1.9), scale=13.2, cols=1),
    'sil': dict(views=[(-35, 10), (90, 2), (0, 3), (20, 70)], size=(1000, 560), target=(0, -1.0, 1.9), scale=14.5, cols=2),
}[a[2]]
if a[2] == 'sil':
    mb.workbench(color='SINGLE', cavity=False, shadow=False)
    d = bpy.context.scene.display.shading
    d.light, d.single_color, d.show_object_outline = 'FLAT', (.02, .02, .02), False
    bpy.context.scene.world.color = (.8, .8, .8)
mb.sheet(a[1], **V)
