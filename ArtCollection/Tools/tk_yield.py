"""Armour that gets out of the way: smallest opening of each hinged shell that clears the limbs, frame by frame."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils.bvhtree import BVHTree
import mkclip
from tk_model import make

SHELL_R = ('paulR', 'guardR')


class Yield:
    def __init__(self, lod='LOD1'):
        self.m = make(lod)
        G = self.G = mkclip.Groups(self.m)
        self.lab = mkclip.labels(self.m)
        self.tree = {}
        self.part = {}

    def sub(self, b, keep=None, drop=()):
        """faces of bone b whose label passes"""
        k = (b, keep, drop)
        if k not in self.part:
            F = [f for f, l in zip(self.G.F[b], self.lab[b]) if (keep is None or l in keep) and l not in drop]
            V = self.G.V[b]
            used = np.unique(np.concatenate([np.asarray(f) for f in F]))
            re = np.full(len(V), -1)
            re[used] = np.arange(len(used))
            F = [[int(re[i]) for i in f] for f in F]
            P = V[used]
            self.part[k] = (P, F, BVHTree.FromPolygons(P.tolist(), F), P.min(0), P.max(0))
        return self.part[k]

    def touch(self, A, Da, B, Db):
        """number of contacts between part A posed by Da=(R,t) and part B posed by Db"""
        R = Db[0].T @ Da[0]
        t = Db[0].T @ (Da[1] - Db[1])
        Q = A[0] @ R.T + t
        if (Q.min(0) > B[4]).any() or (Q.max(0) < B[3]).any():
            return 0
        return len(BVHTree.FromPolygons(Q.tolist(), A[1]).overlap(B[2]))

    def need(self, shell, pose_of, obstacles, D, n, grid, tol=0, frames=None):
        """smallest angle of `grid` (then refined) at which the shell clears every obstacle. Also returns leftovers"""
        out, left = np.zeros(n), np.zeros(n, int)
        for i in (range(n) if frames is None else frames):
            obs = [(p, (D[b][0][i], D[b][1][i])) for b, p in obstacles]

            def hit(a):
                Da = pose_of(i, a)
                return sum(self.touch(shell, Da, p, d) for p, d in obs)
            prev, best = None, None
            for a in grid:
                h = hit(a)
                if h <= tol:
                    best = a
                    break
                if prev is None or h < prev[1]:
                    prev = (a, h)
            if best is None:
                out[i], left[i] = prev
                continue
            if best > grid[0]:
                lo, hi = grid[list(grid).index(best) - 1], best
                for _ in range(3):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if hit(mid) <= tol else (mid, hi)
                best = hi
            out[i] = best
        return out, left


def smooth_max(need, reach=5, sig=2.5, loop=False, margin=1.2):
    """envelope that never dips below the need: opens early, closes late, moves softly"""
    n = len(need)
    x = np.asarray(need, float)
    x = np.where(x > 0, x + margin, x)
    if loop:
        y = np.concatenate([x[:-1]] * 3)
        off = n - 1
    else:
        y = np.concatenate([np.full(30, x[0]), x, np.full(30, x[-1])])
        off = 30
    m = np.array([y[max(0, i - reach):i + reach + 1].max() for i in range(len(y))])
    t = np.arange(-int(sig * 3), int(sig * 3) + 1)
    k = np.exp(-.5 * (t / sig) ** 2)
    k /= k.sum()
    s = np.convolve(np.pad(m, len(t) // 2, mode='edge'), k, 'valid')
    r = s[off:off + n].copy()
    if loop:
        r[-1] = r[0]
    return r


def soft(x, loop=False, sig=1.2):
    """light smoothing of a per-frame curve"""
    t = np.arange(-4, 5)
    k = np.exp(-.5 * (t / sig) ** 2)
    k /= k.sum()
    x = np.asarray(x, float)
    if loop:
        y = np.concatenate([x[-5:-1], x, x[1:5]])
    else:
        y = np.pad(x, 4, mode='edge')
    return np.convolve(y, k, 'valid')


def tables(Y):
    """how far the shoulder shields must open for arm poses, to plan the animations"""
    from mkanim import Clip, ry
    import tk_pose as tp
    sws, abs_, els = (-30, 0, 25, 50, 75), (0, 12, 25, 40), (0, 35, 70)
    P = [(s, a, e) for e in els for a in abs_ for s in sws]
    c = Clip('t', len(P) - 1)
    for S in 'LR':
        c[f'{S}a_sw'], c[f'{S}a_ab'], c[f'{S}a_el'] = np.array(P).T
    p = tp.Pose(c)
    p.rams()
    for S in 'LR':
        sh = Y.sub(f'pauldron_{S}')
        obs = [(f'forearm_{S}', Y.sub(f'forearm_{S}')), (f'hand_{S}', Y.sub(f'hand_{S}')), (f'upperarm_{S}', Y.sub(f'upperarm_{S}'))]
        if S == 'L':
            obs.append(('ram_L', Y.sub('ram_L')))
        else:
            obs.append(('autogun_R', Y.sub('autogun_R')))
        h = tp.HEAD[f'pauldron_{S}']
        s = 1 if S == 'L' else -1

        def pose_of(i, a):
            D = tp.delta((np.eye(3)[None], np.zeros((1, 3))), h, ry(-s * np.array([a])))
            return D[0][0], D[1][0]
        n, l = Y.need(sh, pose_of, obs, p.D, len(P), (0, 5, 10, 15, 20, 25, 30, 36, 44, 52))
        print('shield', S, 'rows: elbow, opening-out; columns: swing', sws)
        k = 0
        for e in els:
            for a in abs_:
                print('   el', e, 'ab', a, [f'{n[k + j]:.0f}' + (f'*{l[k + j]}' if l[k + j] else '') for j in range(len(sws))])
                k += len(sws)


if __name__ == '__main__':
    import time
    t = time.time()
    Y = Yield()
    print('built', round(time.time() - t, 1))
    tables(Y)
    print('time', round(time.time() - t, 1))
