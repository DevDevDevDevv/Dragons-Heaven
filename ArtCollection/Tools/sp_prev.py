"""sp_prev.py -- <modules,comma> <out.png> <view set>"""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, bpy
a = sys.argv[sys.argv.index('--') + 1:]
mb.reset()
m = Model('Whimbrel')
for k in a[0].split(','):
    importlib.import_module('sp_' + k).build(m)
mb.build(m, pack_uv=False)
mb.workbench()
V = {
    'all': dict(views=[(-35, 14), (35, 10), (90, 3), (0, 3), (180, 6), (150, 22)], size=(1100, 620), target=(0, -.3, 1.1), scale=8.6, cols=2),
    'big': dict(views=[(-38, 12), (140, 16)], size=(1500, 860), target=(0, -.3, 1.05), scale=7.6, cols=1),
    'side': dict(views=[(90, 2), (-90, 2), (0, 89)], size=(1500, 560), target=(0, -.3, 1.1), scale=8.4, cols=1),
    'bill': dict(views=[(-40, 14), (40, 8), (-20, -15), (10, 50)], size=(1000, 700), target=(0, -2.1, .9), scale=3.6, cols=2),
    'cock': dict(views=[(-60, 35), (60, 25), (170, 40), (-90, 5)], size=(1000, 760), target=(0, .1, 1.2), scale=2.6, cols=2),
    'skate': dict(views=[(55, 14), (-30, 14), (90, 3), (50, -30)], size=(1000, 700), target=(1.0, -1.8, .6), scale=2.6, cols=2),
    'rskate': dict(views=[(55, 14), (130, 14), (90, 3), (50, -30)], size=(1000, 700), target=(1.1, 1.3, .7), scale=3.0, cols=2),
    'tail': dict(views=[(150, 14), (90, 4), (180, 4), (40, 20)], size=(1000, 800), target=(0, 2.3, 1.2), scale=3.2, cols=2),
    'sil': dict(views=[(-35, 10), (90, 2), (0, 3), (20, 70)], size=(1000, 560), target=(0, -.3, 1.1), scale=8.6, cols=2),
}[a[2]]
if a[2] == 'sil':
    mb.workbench(color='SINGLE', cavity=False, shadow=False)
    d = bpy.context.scene.display.shading
    d.light, d.single_color, d.show_object_outline = 'FLAT', (.02, .02, .02), False
    bpy.context.scene.world.color = (.8, .8, .8)
mb.sheet(a[1], **V)
