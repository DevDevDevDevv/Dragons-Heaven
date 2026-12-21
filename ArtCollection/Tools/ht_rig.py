"""Breakwater: skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from ht_common import *
from ht_gun import GM


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float)), p))
    b('root', (0, 0, 0), None)
    b('hull', (0, 0, 1.40), 'root')
    for k in HUB:
        b('arm_' + k, ARM[k], 'hull')
        b('pod_' + k, HUB[k], 'arm_' + k)
        b('fan_' + k, HUB[k] - Z * .63, 'pod_' + k)
        b('lift_' + k, HUB[k] - Z * 1.40, 'pod_' + k)                  # socket: where the air leaves
    b('turret', T0, 'hull')
    b('gun', GP, 'turret')
    b('barrel', GP - Y * 1.0, 'gun')
    b('muzzle_main', xf(GM, v3(0, 0, MUZZLE)), 'barrel')
    b('eject_main', xf(GM, v3(0, .2, -1.1)), 'gun')
    b('rws_yaw', RWS, 'turret')
    b('rws_pitch', RWS + Z * .29, 'rws_yaw')
    b('muzzle_rws', RWS + v3(0, -1.19, .29), 'rws_pitch')
    for s, S in ((1, 'L'), (-1, 'R')):
        b('snout_' + S, (s * .56, -4.58, 1.19), 'hull')
        b('muzzle_snout_' + S, (s * .59, -5.30, 1.17), 'snout_' + S)
        b('fin_' + S, FIN[s], 'hull')
        b('thrust_' + S, NOZ[s], 'hull')
    b('lantern_light', (1.10, 2.20, 3.30), 'turret')
    for n, q in CYL.items():
        b(n + '_a', q['a'], q['pa'])
        b(n + '_b', q['b'], q['pb'])
    return B


SOCKETS = ['muzzle_main', 'eject_main', 'muzzle_rws', 'muzzle_snout_L', 'muzzle_snout_R', 'thrust_L', 'thrust_R', 'lantern_light'] + ['lift_' + k for k in HUB]
