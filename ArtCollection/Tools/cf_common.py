"""Curfew, the Castellan's sword, and the rack it hangs in at his left hip. A slab of a blade with one edge, a rib of steel for a spine and
three finned heater blocks standing on it like the teeth of a wall; the elements lie in a groove along both faces.

The sword is drawn in its own frame: fist of the right hand at the origin, blade along -Y, edge down. HANG puts it into the rack, in the
Castellan's own coordinates, so that both files fit together without a transform."""
from ca_common import *
from kit import *
from mechkit import shell as shell_

CYL = {}
BD = unit(v3(.02, .80, -.60))                                     # the way the blade points in the rack: back and down
BU = unit(Z - BD * BD[2])                                         # its spine
G0 = v3(1.84, -1.25, 6.50)                                        # its grip
HANG = np.eye(4)
HANG[:3, 1], HANG[:3, 2], HANG[:3, 0], HANG[:3, 3] = -BD, BU, np.cross(-BD, BU), G0
hs = lambda x, s, z=0.: xf(HANG, (x, -s, z))                      # across (+ is towards his body), along the blade, towards the spine
GUARD, ROOT, TIP_ = .46, .74, 6.18                                # where the guard, the blade and the point are, along the blade
LEFT = -.80                                                       # where the left fist takes hold
POMMEL = -1.36
PIV = v3(1.60, .36, 5.98)                                         # the rack turns here
HOOKS = (1.66, 3.42)                                              # the two hooks it lies in


def spine(s):
    return np.interp(s, [ROOT, 1.2, 4.55, 4.75, 5.4, TIP_], [.225, .245, .275, .245, .075, -.235])


def edge(s, worn=False):
    e = np.interp(s, [ROOT, 1.30, 1.44, 2.6, 4.2, 4.9, 5.5, 5.9, TIP_], [-.255, -.255, -.365, -.415, -.475, -.468, -.400, -.318, -.243])
    for c, w, d in () if not worn else ((2.13, .05, .022), (2.92, .035, .016), (3.02, .03, .012), (3.88, .07, .026), (4.63, .04, .018), (5.21, .03, .013)):
        e = e + d * np.maximum(1 - np.abs(np.asarray(s) - c) / w, 0)      # blows it has taken
    return e


thick = lambda s: np.interp(s, [ROOT, 1.4, 4.4, TIP_], [.180, .168, .118, .034])

VIEWS = {
    'all': dict(views=[(90, 0), (-90, 0), (60, 25), (90, 60)], size=(1500, 700), target=(1.9, 1.2, 4.7), scale=8.2, cols=1),
    'hilt': dict(views=[(90, 5), (-90, 5), (40, 30), (120, -20)], size=(900, 760), target=(1.84, -1.0, 6.3), scale=3.2, cols=2),
    'hero': dict(views=[(58, 10)], size=(1700, 1300), target=(1.9, .9, 4.9), scale=8.0, cols=1),
}
