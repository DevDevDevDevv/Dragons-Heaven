"""fight_diag.py -- <clip[,clip]> [step] [all]
Numbers for a clip drawn with a tool: where its striking point is (ahead, to her right, up, from where the clip began), which way the beak
looks, and how far up the shaft the leading hand really is. A * marks the moments at which the game counts a hit. Without `all` only those moments and the ones where something is strained are listed."""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
import av_fight as F
a = sys.argv[sys.argv.index('--') + 1:]
dt = float(a[1]) if len(a) > 1 else .04
for n in a[0].split(','):
    c = F.clips()[n]
    at = np.array(F.TOOL[c.meta.get('tool', 'tip')])
    print('DIAG', n, 'T', c.T, c.marks, c.meta)
    for t in np.arange(0, c.T + 1e-6, dt):
        p = c.pose(t / c.T)
        if not hasattr(p, 'tool'):
            continue
        R, o = p.tool
        fwd, right = c.root(t)
        q = o + R @ at
        hl = p.world('hand_l')[1]
        s = float(np.dot(hl - o, R[:, 2]))
        off = float(np.linalg.norm((hl - o) - R[:, 2] * s))
        wr = []
        for S, sg in (('r', -1), ('l', 1)):
            G, oh = p.world('hand_' + S)
            fa = oh - p.world('lowerarm_' + S)[1]
            wr.append(np.degrees(np.arccos(np.clip(np.dot(fa / np.linalg.norm(fa), G @ (F.RG.HX * (sg, 1, 1))), -1, 1))))
        hit = '*' if c.marks.get('hit0', 9) <= t <= c.marks.get('hit1', -9) else ' '
        if len(a) < 3 and hit == ' ' and max(wr) < 31 and s > .24:
            continue
        print('DIAG %s %.2f  point ahead %.2f right %.2f up %.2f   beak (left %.2f ahead %.2f up %.2f)   left hand %.2f up, %.3f off   wrists %2.0f %2.0f'
              % (hit, t, fwd - q[1], right - q[0], q[2], R[0, 0], -R[1, 0], R[2, 0], s, off, *wr))
