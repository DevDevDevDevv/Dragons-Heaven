"""assembles the Whimbrel from its modules"""
import importlib
from mechkit import Model, Q
NAME, SHORT = 'Vehicle02_Whimbrel', 'Whimbrel'
MODS = ('body', 'skates', 'tail')
LODS = {
    'MASTER': dict(seg=1., res=1., bead=8, small=0., ribs=True, feats=0., tol=0., lo=5),
    'LOD0': dict(seg=.66, res=1.5, bead=4, small=.018, ribs=False, feats=.016, tol=.0020, lo=5),
    'LOD1': dict(seg=.46, res=2.5, bead=2, small=.070, ribs=False, feats=.07, tol=.0075, lo=5),
    'LOD2': dict(seg=.38, res=4.2, bead=1, small=.19, ribs=False, feats=.22, tol=.020, lo=4),
}


def quality(name):
    for k, v in LODS[name].items():
        setattr(Q, k, v)


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {'Body': 1.1, 'Tail': .95}
    for k in MODS:
        importlib.import_module('sp_' + k).build(m)
    quality('MASTER')
    return m
