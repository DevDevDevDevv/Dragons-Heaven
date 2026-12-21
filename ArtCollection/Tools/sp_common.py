"""Whimbrel (desert speeder): layout shared by its modules. Metres, Z up, nose towards -Y, +X is the craft's left."""
from kit import *
from ht_common import blade

HIP = {'FL': v3(.30, -1.50, .86), 'RL': v3(.42, 1.12, .88)}              # where the skate arms leave the body
ANK = {'FL': v3(1.02, -1.78, .56), 'RL': v3(1.28, 1.34, .64)}            # where they carry the skates
for _d in (HIP, ANK):
    for _k in ('FL', 'RL'):
        _d[_k[0] + 'R'] = _d[_k] * v3(-1, 1, 1)
ENG = v3(0, 1.66, 1.16)                     # radial engine
PROP = v3(0, 2.78, 1.24)                    # ducted propeller
RUD = {1: v3(.30, 3.20, 1.24), -1: v3(-.30, 3.20, 1.24)}
YOKE = v3(0, -.74, 1.06)
GUN = v3(-.50, -.86, 1.17)                  # light gun on the right of the cowl
CYL = {}
for _k in HIP:
    _s = np.sign(HIP[_k][0])
    _h, _a = HIP[_k], ANK[_k]
    _f = _k[0] == 'F'
    CYL['damp_' + _k] = dict(pa='body', a=_h + v3(-_s * .02, .04, -.24 if _f else -.26), pb='arm_' + _k, b=v3(_s * (.66 if _f else .86), lerp(_h, _a, .52)[1], .90 if _f else .97),
                             r=.034 if _f else .040, stroke=(.80, 1.18), pin=v3(0, 1, 0), port=v3(0, 0, 1))


def put_cyl(m, name, obj):
    q = CYL[name]
    B, RD = hydraulic(q['a'], q['b'], q['r'], q['pin'], .56, 'frame', port=q['port'], ribs=2, stroke=q['stroke'])
    m.put(obj, B, name + '_a')
    m.put(obj, RD, name + '_b')
