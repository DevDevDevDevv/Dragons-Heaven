"""Dragon's Fire: the cannon from the film stills. A long white cowl, humped over the muzzle and drawn out to a slim tail; under it a deep blue
barrel with a bevelled lip and a blue belly; two fat white tubes bent into a gate ahead of the muzzle; three short pipes at the tail.

Drawn as a machine carries it, 8 m long, bore along -Y at z 0. A person carries the same gun at 3/8 of the size.
As modelled it is ready to fire. Shut (pose 'shut') the hood is down, the barrel in and the gate drawn back."""
from kit import *

CYL = {}
HINGE = v3(0, -1.0, 1.30)                                         # the hood tips about the panel line behind it
MUZ = 4.60                                                        # lip of the barrel, ahead of the origin
HOOD = Arch([(0, -4.02, 1.26), (0, -3.30, 1.50), (0, -2.10, 1.50), (0, -1.02, 1.31)], X, [1.02, 1.10, 1.04, .91], [2.00, 2.16, 2.16, 2.06], n=[3.0, 2.7, 2.6, 2.6], out=(0, 0, 1), amax=90)
BODY = Arch([(0, -.98, 1.30), (0, .40, 1.05), (0, 1.75, .68), (0, 2.90, .32), (0, 3.36, .16)], X, [.90, .78, .58, .36, .24], [2.05, 1.66, 1.12, .66, .44], n=[2.6, 2.6, 2.5, 2.3, 2.2], out=(0, 0, 1), amax=90)
GATE = [(.40, -1.55, -1.12), (.58, -2.60, -1.27), (.74, -3.60, -1.30), (.83, -4.00, -1.16), (.86, -4.12, -.80), (.86, -4.14, 0.), (.83, -4.12, .52), (.66, -4.08, .80), (.34, -4.05, .90), (0, -4.04, .92)]
PIPES = [v3(.19, 3.02, .02), v3(-.19, 3.02, .02), v3(0, 2.98, -.27)]
PD = unit(v3(0, 1, .10))
GRIP = v3(0, 2.33, .90)                                           # the rear handle, over the tail
HOLD = v3(1.05, .62, .12)                                        # and the one on the left flank
SPINE = v3(0, .55, -1.02)                                         # where a machine's cradle takes hold
