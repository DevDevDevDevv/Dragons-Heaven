"""Sand under her feet: what a step throws back and what a landing pushes aside. Small, low and gone at once; the sizes are drawn here, scaling the effect does not change its pictures.
    import dh_step_fx as f; f.build()"""
from dh_fire import Sys, _burst, SAND, PALE


def step():
    """a running step: a few low wisps and grains"""
    s = Sys('NS_DH_Step', True)
    _burst(s, 'Wisp', 8, (0.2, 0.46), SAND + (0.34,), (8, 18), 13, (25, 95), (0, 0, 12), 3.2, (0.5, 1.4, 2.1), offset_z=-3.0)
    _burst(s, 'Grains', 12, (0.16, 0.34), PALE + (0.95,), (1.6, 8, 3.0, 20), 8, (110, 300), (0, 0, -820), 0.8, (1.0, 1.0, 0.4), streak=True, offset_z=-12.0)
    return s.finish()


def touch(name, k):
    """a landing: a low ring that runs outwards from under both feet, and grains thrown up with it"""
    s = Sys(name, True)
    _burst(s, 'Ring', int(12 * k), (0.22, 0.55), SAND + (0.45,), (6 * k, 14 * k), 17, (110 * k, 230 * k), (0, 0, 10), 3.4, (0.5, 1.4, 2.0), offset_z=-1.0)
    _burst(s, 'Grains', int(16 * k), (0.18, 0.42), PALE + (0.9,), (1.2, 7, 2.6, 20), 15, (150 * k, 380 * k), (0, 0, -900), 0.7, (1.0, 1.0, 0.4), streak=True, offset_z=-16.0)
    return s.finish()


def build():
    for r in (step(), touch('NS_DH_Touch', 1.0), touch('NS_DH_TouchHard', 1.7)):
        print(str(r)[:200])
