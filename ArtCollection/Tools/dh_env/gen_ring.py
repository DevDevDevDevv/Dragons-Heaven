"""Mountain ring beyond the playable landscape, from the same height field (run inside Blender).
Split into four sides so each can be culled on its own. No collision is needed: the map edge is blocked."""
import os, sys, traceback
import numpy as np
HERE = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Tools\dh_env'
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import importlib
import gen_world as W
importlib.reload(W)
_src = open(os.path.join(HERE, 'gen_terrain.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('\nrun()')]
T = {'__name__': 'gt'}
exec(compile(_src, 'gen_terrain.py', 'exec'), T)
LOGF = os.path.join(W.OUT, 'ring_log.txt')


def build():
    os.makedirs(W.OUT, exist_ok=True)
    H = W.HALF
    inner = np.arange(-H, H + 1, 32.0)
    out = [H]
    s = 32.0
    while out[-1] < 10400.0:
        s = min(s * 1.045, 130.0)
        out.append(out[-1] + s)
    out = np.array(out[1:])
    ax = np.concatenate([-out[::-1], inner, out])
    X, Y = np.meshgrid(ax, ax)
    d = W.world(X, Y)
    z = d['z'].copy()
    gy, gx = np.gradient(d['zrock'], ax, ax)
    rock = W.sstep(0.34, 0.62, np.hypot(gx, gy))
    edge = np.maximum(np.abs(X), np.abs(Y))
    z = np.where(edge <= H + 0.5, z - 0.6, z)
    n = len(ax)
    idx = np.arange(n * n).reshape(n, n)
    cx = 0.5 * (ax[:-1] + ax[1:])
    CX, CY = np.meshgrid(cx, cx)
    sides = {'W': (CX < -H), 'E': (CX > H), 'N': (CY < -H) & (np.abs(CX) <= H), 'S': (CY > H) & (np.abs(CX) <= H)}
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)
    V = np.stack([X, -Y, z], -1).reshape(-1, 3)
    uvs = [np.stack([X / 100.0, Y / 100.0], -1), np.stack([d['slip'], d['crest']], -1), np.stack([rock, d['windward']], -1), np.stack([d['gravel'], d['wadi']], -1)]
    rep = []
    for k, m in sides.items():
        f = q[m]
        used, inv = np.unique(f, return_inverse=True)
        f = inv.reshape(f.shape)
        v = V[used]
        a, b, c = v[f[0, 0]], v[f[0, 1]], v[f[0, 2]]
        if np.cross(b - a, c - a)[2] < 0:
            f = f[:, ::-1]
        name = 'SM_DH_Ring_' + k
        T['new_mesh_object'](name, v, f, [u.reshape(-1, 2)[used] for u in uvs], smooth=True)
        T['export']([name], name + '.fbx')
        rep.append((name, len(v), len(f), float(v[:, 2].min()), float(v[:, 2].max())))
    open(LOGF, 'w').write(repr(rep))


try:
    open(LOGF, 'w').write('running')
    build()
except Exception:
    open(LOGF, 'w').write(traceback.format_exc())
