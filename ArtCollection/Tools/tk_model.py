"""assembles the Tollkeeper from its modules"""
import importlib
from mechkit import Model, Q
MODS = ('torso', 'head', 'arms', 'gun', 'lower')
LODS = {
    'MASTER': dict(seg=1., res=1., bead=8, small=0., ribs=True, feats=0., tol=0., lo=5),
    'LOD0': dict(seg=.68, res=1.5, bead=4, small=.060, ribs=False, feats=.07, tol=.0045, lo=5),
    'LOD1': dict(seg=.50, res=2.3, bead=2, small=.16, ribs=False, feats=.30, tol=.016, lo=5),
    'LOD2': dict(seg=.40, res=4., bead=1, small=.38, ribs=False, feats=.55, tol=.040, lo=4),
}


def quality(name):
    for k, v in LODS[name].items():
        setattr(Q, k, v)


def make(lod='MASTER'):
    quality(lod)
    m = Model('Tollkeeper')
    m.density = {'Head': 1.7, 'Neck': .9, 'Hand_L': 1.15, 'Hand_R': 1.15, 'TorsoFrame': .80, 'Waist': .9, 'Mast': 1.2}
    for k in MODS:
        importlib.import_module('tk_' + k).build(m)
    quality('MASTER')
    return m
