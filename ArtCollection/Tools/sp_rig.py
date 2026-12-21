"""Whimbrel: skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from sp_common import *


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .2, 0) if t is None else np.asarray(t, float)), p))
    b('root', (0, 0, 0), None)
    b('body', (0, 0, .85), 'root')
    for k in HIP:
        b('arm_' + k, HIP[k], 'body')
        b('skate_' + k, ANK[k] + v3(0, 0, .02), 'arm_' + k)
        b('lift_' + k, (ANK[k][0], -2.02 if k[0] == 'F' else 1.28, .24), 'skate_' + k)      # socket: middle of the keel
    b('prop_a', (0, 2.685, 1.24), 'body')
    b('prop_b', (0, 2.880, 1.24), 'body')
    for s, S in ((1, 'L'), (-1, 'R')):
        b('rudder_' + S, RUD[s], 'body')
        b('pipe_' + S, (s * .533, 3.46, .46), 'body')
    b('trim', (0, 3.215, 1.228), 'body')
    b('yoke', YOKE, 'body')
    b('gun', GUN, 'body')
    b('muzzle_gun', GUN + v3(-.045, -1.66, .015), 'gun')
    b('eject_gun', GUN + v3(-.12, .06, .02), 'gun')
    b('seat', (0, .36, .98), 'body')
    b('lantern_light', (.36, 1.24, 1.84), 'body')
    for n, q in CYL.items():
        b(n + '_a', q['a'], q['pa'])
        b(n + '_b', q['b'], q['pb'])
    return B


SOCKETS = ['muzzle_gun', 'eject_gun', 'pipe_L', 'pipe_R', 'seat', 'lantern_light'] + ['lift_' + k for k in HIP]
