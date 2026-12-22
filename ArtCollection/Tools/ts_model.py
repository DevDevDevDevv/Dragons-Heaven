"""assembles the Thresher from its modules"""
import importlib
from mechkit import Model
from tk_model import LODS, quality
NAME, SHORT = 'Mech05_Thresher', 'Thresher'
MODS = ('legs', 'body', 'cockpit', 'boom', 'arms', 'back')


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {}
    for k in MODS:
        importlib.import_module('ts_' + k).build(m)
    for o in {p[0] for p in m.parts}:
        if o.startswith('Head.') or (o.startswith('Cockpit.') and 'Lid_Armor' not in o):
            m.density[o] = 1.35
    quality('MASTER')
    return m
