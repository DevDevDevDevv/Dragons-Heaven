import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mechkit import *
import mkblend as mb, bpy
mb.reset()
m = Model('test')
a = Arch([(0, .6, 0), (0, .9, 1.2), (0, .3, 2.2), (0, -.8, 2.3), (0, -1.5, 1.7)], (1, 0, 0),
         [(.7, .7), (1.2, 1.0), (1.4, 1.2), (1.3, 1.1), (.8, .8)], [(.3, .3), (.8, .6), (1., .8), (.7, .6), (.4, .4)], n=2.3, out=(0, .2, 1))
g = shell(a, .06, .16, .45, su=[(.62, .035, .03)], sv=[], feats=[
    feat('hole', .3, .5, .8, .7, .22, lip=.07), feat('hatch', .78, .32, .3, .24), feat('plate', .5, .18, .26, .2, h=.03),
    feat('recess', .78, .66, .22, .3, d=.05, mat='dark')] + slots(.5, .84, 3, .11, .06, .26, 'u'),
    bead=.055, mat='ivory', label='t')
m.put('shell', g, 'x')
l = Loft([(3, 0, 0), (3, .1, 1), (3, 0, 2.1)], [(.5, .7), (.35, .45), (.42, .4)], n=2.6)
m.put('loft', shell(l, .05, .15, 0, su=[(.5, .03, .03)], feats=[feat('hatch', .25, .3, .25, .3)], bead=.045, closed=True, mat='blue'), 'x')
B, R_ = hydraulic((5, 0, 0), (5, .3, 2.2), .13)
m.put('hyd', B, 'x'); m.put('hyd', R_, 'x')
m.put('hyd', tube([(5.5, 0, 0), (5.7, .3, .7), (5.5, 0, 1.4), (5.9, 0, 2.1)], .06, 10, rib=.06, collars=[0, 1]), 'x')
m.put('hyd', box(.5, .4, .6, .04, T(6.5, 0, .5)), 'x')
m.put('hyd', prism(link2d((0, 0), .2, (0, .9), .13, .6), .12, .015, T(7.2, 0, .3) @ R('X', 90)), 'x')
m.put('hyd', spring((6.5, 0, 1), (6.5, 0, 2), .16, .03), 'x')
m.put('hyd', lens(frame((7.2, -.2, 1.8), (0, -1, 0)), .2), 'x')
m.put('hyd', bolt(T(7.2, 0, 2.4), .08), 'x')
o = mb.build(m)
mb.workbench()
mb.sheet(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prev_test.png'), [(0, 12), (150, 20)], size=(1100, 620), target=(3.2, 0, 1.2), scale=9.6, cols=1)
