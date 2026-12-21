"""assembles the Gallowglass from its modules"""
import importlib
from mechkit import Model, Q
from tk_model import LODS, quality
MODS = ('body', 'arm', 'legs', 'left')


def make(lod='MASTER'):
    quality(lod)
    m = Model('Gallowglass')
    m.density = {'Head': 1.6, 'Pavise': 1.15, 'Fist': 1.1, 'GunArm': 1.2, 'ClampArm': 1.2, 'Trunk': .85, 'Waist': .9}
    for k in MODS:
        importlib.import_module('gg_' + k).build(m)
    quality('MASTER')
    return m
