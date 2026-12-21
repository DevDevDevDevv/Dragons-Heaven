"""Clipping test: which rigid groups cut into each other in a pose, beyond what already touches at rest."""
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree


class Groups:
    def __init__(self, model):
        """one triangle set per rigid bone, in rest space. Skinned hoses are left out (they bend)"""
        self.V, self.F = {}, {}
        for o, g, b in model.parts:
            if isinstance(b, dict):
                continue
            P = g.pos()
            if not len(P):
                continue
            base = sum(len(v) for v in self.V.get(b, []))
            self.V.setdefault(b, []).append(P)
            self.F.setdefault(b, []).extend([[i + base for i in f] for f in g.F])
        self.V = {b: np.concatenate(v) for b, v in self.V.items()}
        self.base = None

    def trees(self, ob):
        T = {}
        for b, P in self.V.items():
            pb = ob.pose.bones[b]
            M = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
            Q = P @ M[:3, :3].T + M[:3, 3]
            T[b] = (BVHTree.FromPolygons(Q.tolist(), self.F[b]), Q.min(0), Q.max(0), Q)
        return T

    def hits(self, ob):
        T = self.trees(ob)
        ks = list(T)
        H = {}
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                A, B = T[a], T[b]
                if (A[1] > B[2]).any() or (B[1] > A[2]).any():
                    continue
                ov = A[0].overlap(B[0])
                if ov:
                    H[(a, b)] = len(ov)
        lo = min(float(t[1][2]) for t in T.values())
        return H, lo, T


def short(b):
    return b.replace('hyd_', '~')


def report(G, ob, frames, names=None, top=14, skip=(), min_new=3):
    sc = bpy.context.scene
    if G.base is None:
        a = ob.animation_data.action if ob.animation_data else None
        if ob.animation_data:
            ob.animation_data.action = None
        for pb in ob.pose.bones:
            pb.matrix_basis.identity()
        bpy.context.view_layer.update()
        G.base = G.hits(ob)[0]
        if a:
            ob.animation_data.action = a
            ob.animation_data.action_slot = a.slots[0]
    worst = {}
    for f in frames:
        sc.frame_set(int(f))
        H, lo, _ = G.hits(ob)
        L = []
        for k, n in H.items():
            d = n - G.base.get(k, 0)
            if d >= min_new and not any(s in k[0] or s in k[1] for s in skip):
                L.append((d, k))
                if d > worst.get(k, (0, 0))[0]:
                    worst[k] = (d, f)
        if names:
            L.sort(reverse=True)
            print(f'  [{names[f]}] lowest z {lo:.2f} ' + ', '.join(f'{short(a)}x{short(b)}:{d}' for d, (a, b) in L[:top]))
    return worst


def labels(model):
    """name of every face per bone: armour label or material"""
    out = {}
    for o, g, b in model.parts:
        if isinstance(b, dict) or not len(g.pos()):
            continue
        L = []
        for c, mt in zip(g.C, g.M):
            n = next((t['label'] for t in g.tags if t['chart'] <= c < t['chart'] + t.get('n', 8)), None)
            L.append(n or mt)
        out.setdefault(b, []).extend(L)
    return out


def who(G, lab, T, a, b, top=6):
    """which pieces of bone a touch which pieces of bone b, and where (world)"""
    from collections import defaultdict
    H = defaultdict(list)
    for i, j in T[a][0].overlap(T[b][0]):
        H[(lab[a][i], lab[b][j])].append(T[a][3][G.F[a][i]].mean(0))
    r = sorted(H.items(), key=lambda q: -len(q[1]))[:top]
    f = lambda p: ' '.join(f'{c}{lo:.2f}..{hi:.2f}' for c, lo, hi in zip('xyz', np.min(p, 0), np.max(p, 0)))
    return '; '.join(f'{x}/{y}:{len(p)} [{f(p)}]' for (x, y), p in r)
