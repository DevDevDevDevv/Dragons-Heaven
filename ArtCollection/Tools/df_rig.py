"""Dragon's Fire skeleton. Bones: (name, head, tail, parent)"""
from df_common import *


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('mount', (0, .55, -1.46), 'root')
    b('body', (0, .55, -.40), 'root')
    b('hood', HINGE, 'body')
    b('barrel', (0, 0, 0), 'body', (0, -1, 0))
    b('gate', GATE[0], 'body')
    b('pipes', (0, 3.0, -.05), 'body')
    for s, S_ in ((1, 'L'), (-1, 'R')):
        for k, y in enumerate((-.35, .10, .55)):
            b(f'fin_{k + 1}_{S_}', (s * .60, y, -.62), 'body')
    b('muzzle', (0, -MUZ, 0), 'barrel', (0, -MUZ - .4, 0))
    for i, p in enumerate(PIPES):
        b(f'jet_{i + 1}', p + PD * .84, 'pipes', p + PD * 1.2)
    b('grip_R', GRIP, 'body')
    b('grip_L', HOLD, 'body')
    return B


SHUT = dict(hood=(9, 0, 0), barrel=(0, 0, 0, 0, 1.15, 0), gate=(0, 0, 0, 0, .95, .06))
POSES = dict(rest={}, board={}, shut=SHUT, fire=dict(hood=(-5, 0, 0), barrel=(0, 0, 0, 0, .55, 0)))
CAMERA = (38, 9, 0, -.6, 0., 8.6)
LIFT = 2.6
