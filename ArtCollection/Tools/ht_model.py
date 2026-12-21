"""assembles the Breakwater from its modules"""
import importlib
from mechkit import Model, Q
NAME, SHORT = 'Vehicle01_Breakwater', 'Breakwater'
MODS = ('hull', 'pods', 'turret', 'gun')
LODS = {
    'MASTER': dict(seg=1., res=1., bead=8, small=0., ribs=True, feats=0., tol=0., lo=5),
    'LOD0': dict(seg=.66, res=1.5, bead=4, small=.055, ribs=False, feats=.04, tol=.0050, lo=5),
    'LOD1': dict(seg=.46, res=2.5, bead=2, small=.17, ribs=False, feats=.16, tol=.018, lo=5),
    'LOD2': dict(seg=.38, res=4.2, bead=1, small=.42, ribs=False, feats=.50, tol=.045, lo=4),
}


def quality(name):
    for k, v in LODS[name].items():
        setattr(Q, k, v)


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {'Hull': .92, 'Turret': 1.1, 'Gun': 1.1}
    for k in MODS:
        importlib.import_module('ht_' + k).build(m)
    quality('MASTER')
    return m
