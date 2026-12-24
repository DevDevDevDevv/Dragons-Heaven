"""wr_face.py: where the mouth and the nose lie on her painted skin. Prints what dh_character.FACE needs: the place of each on the sheet, and how
many units of the sheet one metre of the face takes, across and up (M_DH_Face draws both again, never thinner than the picture can show)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
import av_head as H, av_build as AB
rig, obs = open_her()
for o in obs[:1]:
    m = o.data
    m.calc_loop_triangles()
    V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    U = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2)
    L = np.array([t.loops for t in m.loop_triangles]); T = np.array([t.vertices for t in m.loop_triangles]); S = np.array([t.material_index for t in m.loop_triangles])
    names = [x.name for x in m.materials]
    print('FACE', o.name, names[:4])
    if o is obs[0]:                                                   # the mouth card: ink low on the face
        for i, n in enumerate(names):
            C = V[T[S == i]].mean(1)
            k = (np.abs(C[:, 0]) < .02) & (C[:, 1] < -.05) & (C[:, 2] > 1.49) & (C[:, 2] < 1.55)
            if k.any():
                print('FACE slot', n, k.sum(), 'x %.4f..%.4f z %.4f..%.4f' % (C[k][:, 0].min(), C[k][:, 0].max(), C[k][:, 2].min(), C[k][:, 2].max()))
    sk = [i for i, n in enumerate(names) if n.endswith('Skin')][0]
    for what, bz in (('mouth', H.MZ), ('nose', H.NZ - .0030)):
        p = H.fit(np.array([0, -.09, bz]))
        C = V[T[S == sk]]
        q = U[L[S == sk]]
        k = (np.abs(C[:, :, 0]).max(1) < .022) & (np.abs(C[:, :, 2] - p[2]).max(1) < .012) & (C[:, :, 1].max(1) < -.05) & (np.abs(q[:, :, 0] - .326).max(1) < .05) & (q[:, :, 1].max(1) < .3)
        X, Y = C[k].reshape(-1, 3), U[L[S == sk][k]].reshape(-1, 2)
        A = np.stack([X[:, 0], X[:, 2] - p[2], np.ones(len(X))], 1)
        s, r, *_ = np.linalg.lstsq(A, Y, rcond=None)
        print('FACE %s z %.4f  tris %d  uv (%.5f, %.5f)  a metre across (%.4f, %.4f)  up (%.4f, %.4f)  off by at most %.5f' % (what, p[2], k.sum(), s[2, 0], 1 - s[2, 1], s[0, 0], -s[0, 1], s[1, 0], -s[1, 1], np.abs(A @ s - Y).max()))
