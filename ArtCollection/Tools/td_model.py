"""assembles the Theodolite from its modules"""
import importlib
from mechkit import Model
from tk_model import LODS, quality
NAME, SHORT = 'Mech06_Theodolite', 'Theodolite'
MODS = ('legs', 'body', 'gun', 'head', 'back', 'arms', 'cockpit')


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.density = {}
    for k in MODS:
        importlib.import_module('td_' + k).build(m)
    for o in {p[0] for p in m.parts}:
        if o.startswith('Head.') or o.startswith('Cockpit.'):
            m.density[o] = 1.35
    quality('MASTER')
    return m
