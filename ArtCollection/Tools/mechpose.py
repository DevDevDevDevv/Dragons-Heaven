"""mechpose.py : forward kinematics on a machine that is still numbers. Poses are {bone: (rx, ry, rz[, tx, ty, tz])}: degrees about the
world axes through the bone's head at rest (X first, then Y, then Z), then a shift in metres, all carried by the parent.
Cylinder halves hyd_<name>_a / _b are re-aimed at each other afterwards, exactly as the constraints in the .blend do it."""
from mechkit import *


def local(q, h):
    q = tuple(q) + (0,) * (6 - len(q))
    h = np.asarray(h, float)
    return T(*(h + v3(*q[3:]))) @ R('Z', q[2]) @ R('Y', q[1]) @ R('X', q[0]) @ T(*(-h))


def world(bones, pose):
    W = {}
    for n, h, t, p in bones:
        L = local(pose[n], h) if n in pose else np.eye(4)
        W[n] = (W[p] if p else np.eye(4)) @ L
    return W


def solve(W, bones, IK):
    """two-bone chains whose end rides on another bone: (upper, lower, end at rest, bone it rides on). The elbow keeps to its rest side"""
    H = {n: (np.asarray(h, float), p) for n, h, t, p in bones}
    kids = {}
    for n, h, t, p in bones:
        kids.setdefault(p, []).append(n)
    for up, lo, end, on, *tip in IK:
        P = W[H[up][1]]
        S, E, G = H[up][0], H[lo][0], np.asarray(end, float)
        s, g = xf(P, S), xf(W[on], G)
        a, b = np.linalg.norm(E - S), np.linalg.norm(G - E)
        d = g - s
        D = np.linalg.norm(d)
        if D > (a + b) * .9999:
            print(f'POSE {up}: target {D - a - b:.3f} m out of reach')
            D = (a + b) * .9999
        d = unit(d)
        e0 = P[:3, :3] @ (E - S)
        pole = unit(e0 - d * np.dot(e0, d))
        if len(tip) > 1:                                         # the joint looks at a control of its own
            q = xf(W[tip[1]], H[tip[1]][0]) - s
            pole = unit(q - d * np.dot(q, d))
        k = (a * a + D * D - b * b) / (2 * D)
        e = s + d * k + pole * np.sqrt(max(a * a - k * k, 0))
        n0, n1 = np.cross(E - S, G - E), np.cross(e - s, g - e)
        for bn, o0, z0, o1, z1 in ((up, S, E - S, s, e - s), (lo, E, G - E, e, g - e)):
            old = W[bn]
            W[bn] = frame(o1, z1, n1) @ np.linalg.inv(frame(o0, z0, n0))
            todo = [c for c in kids.get(bn, []) if c != lo]
            step = W[bn] @ np.linalg.inv(old)
            while todo:
                c = todo.pop()
                W[c] = step @ W[c]
                todo += kids.get(c, [])
        for t_, c_ in (tip[0] if tip else ()):                   # the parts below it keep the attitude of their own controls
            step = W[c_] @ np.linalg.inv(W[t_])
            todo = [t_]
            while todo:
                c = todo.pop()
                W[c] = step @ W[c]
                todo += kids.get(c, [])
    return W


def aim(W, CYL):
    out = {}
    for n, q in CYL.items():
        a, b = xf(W[q['pa']], q['a']), xf(W[q['pb']], q['b'])
        F0 = frame(q['a'], q['b'] - q['a'], q['pin'])
        d = b - a
        for S, o, M in (('a', a, W[q['pa']]), ('b', b, W[q['pb']])):
            F1 = frame(o, d, M[:3, :3] @ q['pin'])
            F = F0.copy()
            F[:3, 3] = q['a'] if S == 'a' else q['b']
            out[f'hyd_{n}_{S}'] = F1 @ np.linalg.inv(F)
        r = np.linalg.norm(d) / np.linalg.norm(q['b'] - q['a'])
        lo, hi = q.get('stroke') or (.75, 1.25)
        if not lo - .01 <= r <= hi + .01:
            print(f'POSE ram {n}: length ratio {r:.2f} outside {lo}-{hi}')
    return out


def apply(m, bones, CYL, pose, IK=()):
    W = solve(world(bones, pose), bones, IK)
    W.update(aim(W, CYL))
    I = np.eye(4)
    for o, g, b in m.parts:
        if isinstance(b, str):
            if b not in W:
                raise KeyError(f'{o} rides on unknown bone {b}')
            if not np.allclose(W[b], I):
                g.xf(W[b])
        else:
            P, N = g.pos(), g.nrm()
            P1, N1 = np.zeros_like(P), np.zeros_like(P)
            for k, w in b.items():
                P1 += xf(W[k], P) * w[:, None]
                N1 += (N @ W[k][:3, :3].T) * w[:, None]
            g.V, g.VN = [P1], [unit(N1)]
    return W
