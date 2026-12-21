"""gg_env.py: what the great hand sweeps under the pavise, in the pavise's own coordinates (s along the forearm from the elbow,
f off its front face, o to the outside), over every frame of every clip. Blender-free."""
import sys, numpy as np
import rigkit as rk, gg_clips as CL
from gg_common import *
import gg_rig as RG
np.set_printoptions(precision=2, suppress=True, linewidth=250)
CLD = rk.cloud_cache('gg')[0]
HAND = ('g_hand', 'claw_in_a', 'claw_in_b', 'claw_out_a', 'claw_out_b', 'thumb_a', 'thumb_b', 'g_ram')
B = np.stack([FA, TOPF, OUTF])
S = np.arange(.3, 4.6, .15); O = np.arange(-1.05, 1.06, .15)
env = {}
tot = np.full((len(S), len(O)), -9.)
for cn, fn in CL.CLIPS.items():
    c = fn(); p = RG.finish(c, CLD)
    Rp, tp = p.D['pavise']
    E = np.full((len(S), len(O)), -9.)
    for b in HAND:
        P = CLD[b][::max(1, len(CLD[b]) // 500)]
        Rb, tb = p.D[b]
        Wd = np.einsum('nij,pj->npi', Rb, P) + tb[:, None, :]
        L = np.einsum('nji,npj->npi', Rp, Wd - tp[:, None, :])          # into the pavise's rest space
        Q = (L - GE) @ B.T
        i = np.clip(np.round((Q[..., 0] - S[0]) / .15).astype(int), 0, len(S) - 1)
        j = np.clip(np.round((Q[..., 2] - O[0]) / .15).astype(int), 0, len(O) - 1)
        ok = (Q[..., 0] > S[0] - .07) & (Q[..., 0] < S[-1] + .07) & (np.abs(Q[..., 2]) < 1.12)
        np.maximum.at(E, (i[ok], j[ok]), Q[..., 1][ok])
    env[cn] = E
    tot = np.maximum(tot, E)
    print(f'{cn:14s} pav {c["pav"].min():.2f}..{c["pav"].max():.2f}  highest the hand comes under the shield, per s (max over o): ' + ' '.join(f'{S[i]:.2f}:{E[i].max():.2f}' for i in range(len(S)) if E[i].max() > .2))
np.save('gg_env.npy', dict(S=S, O=O, tot=tot, env=env), allow_pickle=True)
# the pavise's own inner face on the same grid
PV = (CLD['pavise'] - GE) @ B.T
i = np.round((PV[:, 0] - S[0]) / .15).astype(int); j = np.round((PV[:, 2] - O[0]) / .15).astype(int)
ok = (i >= 0) & (i < len(S)) & (j >= 0) & (j < len(O)) & (PV[:, 1] > .38)
IN = np.full((len(S), len(O)), 9.)
np.minimum.at(IN, (i[ok], j[ok]), PV[:, 1][ok])
print('o    ', O)
for i in range(len(S)):
    if tot[i].max() > .2:
        print(f's {S[i]:.2f} hand', np.where(tot[i] > -5, tot[i], np.nan))
        print(f'       shield', np.where(IN[i] < 5, IN[i], np.nan))
