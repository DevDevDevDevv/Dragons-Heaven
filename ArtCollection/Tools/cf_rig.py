"""Curfew's skeleton, in the Castellan's coordinates: the whole hangs on his pelvis. Bones: (name, head, tail, parent)"""
from cf_common import *


def bones():
    B = []
    b = lambda n, h, p, t: B.append((n, np.asarray(h, float), np.asarray(t, float), p))
    b('root', (0, 0, 0), None, (0, .35, 0))
    b('rack', PIV, 'root', PIV + Z * .35)
    for i, s in enumerate(HOOKS):
        b(f'latch_{i + 1}', hs(.215, s, .075), 'rack', hs(-.10, s, .075))
    b('sword', G0, 'root', G0 + BD * .5)
    b('grip_L', hs(0, LEFT), 'sword', hs(0, LEFT + .3))
    b('edge_1', hs(0, 1.5, -.3), 'sword', hs(0, 1.8, -.3))        # the trail is drawn between these two
    b('edge_2', hs(0, 6.0, -.28), 'sword', hs(0, 6.18, -.28))
    return B


POSES = dict(rest={}, board={}, free=dict(rack=(0, 0, 0), latch_1=(0, 80, 0), latch_2=(0, 80, 0), sword=(0, 0, 0, 1.2, 0, 1.0)))
CAMERA = (58, 10, 1.9, .9, 4.9, 8.0)
LIFT = 0.
