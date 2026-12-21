"""prev.py <modules,comma> <outname> <view set>  - quick region previews"""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, bpy
a = sys.argv[sys.argv.index('--') + 1:]
mods, out, vs = a[0].split(','), a[1], a[2]
mb.reset()
m = Model('Tollkeeper')
for k in mods:
    importlib.import_module('tk_' + k).build(m)
mb.build(m, pack_uv=False)
mb.workbench()
V = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 4), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(560, 700), target=(0, -.2, 5.6), scale=13.6, cols=4),
    'torso': dict(views=[(0, 2), (40, 10), (180, 5), (145, 12)], size=(900, 900), target=(0, 0, 7.2), scale=4.6, cols=2),
    'head': dict(views=[(0, 0), (45, 8), (90, 0), (-45, 8)], size=(800, 900), target=(0, -1.8, 6.6), scale=3.2, cols=2),
    'armL': dict(views=[(0, 2), (60, 8), (120, 8), (-50, 5)], size=(700, 1000), target=(2.6, 0, 5.4), scale=7.0, cols=4),
    'armR': dict(views=[(0, 2), (-60, 8), (-120, 8), (50, 5)], size=(700, 1000), target=(-2.5, 0, 5.4), scale=7.0, cols=4),
    'handL': dict(views=[(0, 2), (60, 8), (150, 8), (-60, 5)], size=(700, 800), target=(2.7, -.6, 3.1), scale=2.3, cols=4),
    'gun': dict(views=[(0, 2), (-60, 8), (-140, 8), (90, 2)], size=(600, 1100), target=(-1.8, .8, 9.2), scale=6.6, cols=4),
    'legs': dict(views=[(0, 4), (40, 10), (90, 4), (180, 4), (-40, 10), (210, 15)], size=(760, 900), target=(0, 0, 2.6), scale=5.9, cols=3),
    'foot': dict(views=[(0, 10), (45, 25), (90, 5), (200, 15)], size=(800, 600), target=(1.38, -.2, .7), scale=3.4, cols=2),
    'waist': dict(views=[(0, 0), (45, 8), (180, 5), (120, 10)], size=(850, 850), target=(0, .2, 5.0), scale=3.2, cols=2),
    'mast': dict(views=[(0, 2), (60, 8), (150, 8), (90, 2)], size=(600, 800), target=(1.2, .4, 9.4), scale=3.6, cols=4),
    'big': dict(views=[(-32, 9), (148, 12)], size=(1000, 1400), target=(0, -.1, 6.6), scale=14.6, cols=2),
    'sil': dict(views=[(0, 3), (-35, 8), (90, 3), (145, 8)], size=(520, 740), target=(0, -.1, 6.6), scale=14.6, cols=4),
    'pin': dict(views=[(-38, 4), (-62, -12), (-15, -25), (-80, 10)], size=(800, 800), target=(2.7, .1, 7.0), scale=3.9, cols=2),
    'under': dict(views=[(0, -35), (60, -30), (180, -35), (-60, -60)], size=(850, 850), target=(0, 0, 5.6), scale=8.0, cols=2),
    'shoL': dict(views=[(20, 12), (75, 25), (-30, 20), (160, 25)], size=(800, 700), target=(2.6, .1, 7.6), scale=3.4, cols=2),
}[vs]
if vs == 'sil':
    import bpy as _b
    mb.workbench(color='SINGLE', cavity=False, shadow=False)
    _b.context.scene.display.shading.light = 'FLAT'
    _b.context.scene.display.shading.single_color = (.02, .02, .02)
    _b.context.scene.display.shading.show_object_outline = False
    _b.context.scene.world.color = (.8, .8, .8)
mb.sheet(os.path.join(W, out + '.png'), **V)
