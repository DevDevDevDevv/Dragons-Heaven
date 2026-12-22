"""assembles the Courser from its modules"""
import importlib
from mechkit import Model
from tk_model import LODS, quality
NAME, SHORT = 'Mech04_Courser', 'Courser'
MODS = ('legs', 'body', 'cockpit', 'gun', 'arms', 'back')


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {}
    for k in MODS:
        importlib.import_module('cs_' + k).build(m)
    for o in {p[0] for p in m.parts}:
        if o.startswith('Head.') or (o.startswith('Cockpit.') and 'Tub' not in o):
            m.density[o] = 1.35
    quality('MASTER')
    return m
