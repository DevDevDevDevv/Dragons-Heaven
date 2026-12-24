"""wr_probe.py: how far the watch must stand off the left wrist, bare, in each glove and under the longest sleeves: the numbers `wrist` of the item book.
The strap is an oval of wp_watch.WEAR at wp_watch.seat(); 4.6 in the book means the strap as it was made."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
import wr_wear as W, av_build as AB, wp_watch as WP
A, at, _ = WP.seat()
a = np.array(J['lowerarm'], float)
axis = a + A[:, 0] * np.dot(at - a, A[:, 0])
off = (at - axis) @ A                                              # shrinks with the watch (ADHAvocet::SeatWatch)
X = {'bare': W.bare, 'her gauntlet': lambda: [p for p in AB.parts() if p.name.split('_')[0] in ('gauntlet', 'bracer', 'palm')]}
for g in ('WorkGloves', 'HandWraps', 'LinenShirt', 'HighNeck', 'ServiceShirt', 'WorkTop', 'FieldCoat', 'DusterCoat', 'LeatherJacket'):
    X[g] = getattr(W, g)
for n, f in X.items():
    C = []
    for p in f():
        V = p.done().V
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):              # along the edges too: the wrist has few rings
            if p.F.shape[1] > j:
                for t in np.linspace(0, 1, 6)[:-1]:
                    C.append(V[p.F[:, i]] * (1 - t) + V[p.F[:, j]] * t)
    Q = (np.concatenate(C) - axis) @ A
    Q = Q[(np.abs(Q[:, 0]) < .011) & (np.linalg.norm(Q[:, 1:], axis=1) < .09)]
    if not len(Q):
        print('WRIST', n, 'does not reach the watch')
        continue
    best = next((s for s in np.arange(.5, 2, .005) if ((np.abs((Q[:, 1] - off[1] * s) / (WP.WEAR[0] * s)) ** 2.15 + np.abs((Q[:, 2] - off[2] * s) / (WP.WEAR[1] * s)) ** 2.15) <= 1).mean() > .985), 9)
    print('WRIST %-14s across %.1f..%.1f  deep %.1f..%.1f  share %.3f  wrist %.2f' % (n, *(Q[:, 1].min() * 100, Q[:, 1].max() * 100, Q[:, 2].min() * 100, Q[:, 2].max() * 100), best, best * 4.6))
