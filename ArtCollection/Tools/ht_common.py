"""Breakwater (hover tank): layout shared by its modules. Metres, Z up, nose towards -Y, +X is the tank's left."""
from kit import *

HUB = {'FL': v3(2.45, -2.35, 1.95), 'FR': v3(-2.45, -2.35, 1.95), 'RL': v3(2.45, 2.75, 1.95), 'RR': v3(-2.45, 2.75, 1.95)}   # lift pod gimbals
ARM = {k: v3(np.sign(h[0]) * 1.26, h[1], 1.98) for k, h in HUB.items()}                                                        # swing arm trunnions
T0 = v3(0, .15, 2.50)                       # turret ring
GP = v3(0, -1.02, 3.06)                     # main gun trunnion
RWS = v3(-.66, -.02, 3.56)                  # roof gun pintle
MUZZLE = 7.12                               # muzzle, metres along the bore from the trunnion
NOZ = {1: v3(.60, 4.84, 1.97), -1: v3(-.60, 4.84, 1.97)}    # thrust nozzles
FIN = {1: v3(1.02, 4.22, 2.02), -1: v3(-1.02, 4.22, 2.02)}  # rudder posts
CYL = {}
for _k in HUB:
    _s = np.sign(HUB[_k][0])
    for _i, _e in (('a', -.13), ('b', .13)):
        CYL[f'susp_{_k}_{_i}'] = dict(pa='hull', a=v3(_s * 1.30, HUB[_k][1] + _e, 1.20), pb=f'arm_{_k}', b=v3(_s * 1.80, HUB[_k][1] + _e, 2.07),
                                      r=.062, stroke=(.80, 1.16), pin=v3(0, 1, 0), port=v3(-_s, 0, .3))
for _s, _S in ((1, 'L'), (-1, 'R')):
    CYL[f'elev_{_S}'] = dict(pa='turret', a=v3(_s * .40, -.98, 2.76), pb='gun', b=v3(_s * .40, -1.74, 2.97), r=.055, stroke=(.88, 1.22), pin=X, port=v3(0, 0, -1))


def put_cyl(m, name, obj_a, obj_b):
    q = CYL[name]
    B, RD = hydraulic(q['a'], q['b'], q['r'], q['pin'], .56, 'frame', port=q['port'], ribs=2, stroke=q['stroke'])
    m.put(obj_a, B, f'{name}_a')
    m.put(obj_b, RD, f'{name}_b')


def blade(F, r0, r1, c0, c1, t0, t1, th=.022, mat='steel'):
    """one twisted fan blade along local X of F; chords c, pitch angles t in degrees"""
    k = 5
    P, X_, RR = [], [], []
    for i in range(k):
        a = i / (k - 1)
        an = radians(t0 + (t1 - t0) * a)
        P.append(xf(F, v3(r0 + (r1 - r0) * a, .05 * a * a, 0)))
        X_.append(F[:3, :3] @ v3(0, cos(an), sin(an)))
        RR.append((( c0 + (c1 - c0) * a) / 2, th * (1 - .45 * a)))
    return solid(Loft(P, RR, 2.0, x=np.array(X_)), 4, 8, .006, mat, share='blade')
