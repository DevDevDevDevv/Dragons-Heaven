import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mechkit import *
import numpy as np
def closed(g):
    from collections import Counter
    c = Counter()
    for f in g.F:
        for a, b in zip(f, f[1:] + f[:1]): c[(a, b)] += 1
    return all(c[(b, a)] == n for (a, b), n in c.items()), len(g.F), g.ntri()
def vol(g):
    P = g.pos(); v = 0
    for f in g.F:
        for i in range(1, len(f) - 1): v += np.dot(P[f[0]], np.cross(P[f[i]], P[f[i + 1]])) / 6
    return v
for tol in (0., .02):
    Q.tol = tol
    b = box(.4, .3, .2, .03, None, 'frame', taper=(.7, .8), shift=(.05, 0))
    p = prism(link2d((0, 0), .2, (0, .4), .12, .9, 8), .1, .02)
    print(tol, 'box', closed(b), round(vol(b), 5), len(b.charts), 'prism', closed(p), round(vol(p), 5), len(p.charts))
