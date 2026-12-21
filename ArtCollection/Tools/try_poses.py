import json, os
import tk_pose as tp, tk_anim as ta, tk_motion as mo
VIEWS = [(-40, 12), (90, 4), (160, 14), (0, 6)]
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tk_seat.json')))
SIZE = (470, 400)
SCALE = 12
TARGET = (0, -.2, 2.6)
NAMES = list(D)
POSES = [(n, {}) for n in NAMES]
def post(c, Y):
    L = list(D.values())
    for k in {k for d in L for k in d}:
        c[k] = [d.get(k, 0) for d in L]
    c.meta['guard'] = True
    ta.guard(c, Y)
