"""gg_wrist.py: how the great hand sits against the forearm in every clip (pitch about the outer axis, + = back of the hand
toward the shield; yaw; roll), the elbow's interior angle, and where the forearm points. Blender-free."""
import numpy as np
import rigkit as rk, gg_clips as CL
from gg_common import *
import gg_rig as RG
CLD = rk.cloud_cache('gg')[0]
for cn, fn in CL.CLIPS.items():
    c = fn(); p = RG.finish(c, CLD)
    Rf, Rh, Ru = p.D['g_fore'][0], p.D['g_hand'][0], p.D['g_upper'][0]
    Q = np.einsum('nji,njk->nik', Rf, Rh)                      # hand in the forearm's frame
    ha = np.einsum('nij,j->ni', Q, HA)
    pit = np.degrees(np.arctan2(ha @ TOPF, ha @ FA)) - np.degrees(np.arctan2(HA @ TOPF, HA @ FA))
    yaw = np.degrees(np.arcsin(np.clip(ha @ OUTF, -1, 1))) - np.degrees(np.arcsin(HA @ OUTF))
    ou = np.einsum('nij,j->ni', Q, OUTF)
    rol = np.degrees(np.arctan2(ou @ TOPF, ou @ OUTF))
    fa = np.einsum('nij,j->ni', Rf, FA); ua = np.einsum('nij,j->ni', Ru, UA)
    el = 180 - np.degrees(np.arccos(np.clip((fa * ua).sum(1), -1, 1)))
    ft = np.degrees(np.arcsin(-fa[:, 2]))
    print(f'{cn:14s} wrist pitch {pit.min():6.1f}..{pit.max():5.1f}  yaw {yaw.min():6.1f}..{yaw.max():5.1f}  roll {rol.min():6.1f}..{rol.max():5.1f} | elbow {el.min():5.1f}..{el.max():5.1f} | forearm below level {ft.min():4.1f}..{ft.max():4.1f} | pav {c["pav"].max():.2f} cl_a {c["cl_a"].min():.0f}..{c["cl_a"].max():.0f} cl_b {c["cl_b"].min():.0f}..{c["cl_b"].max():.0f} fk {c["g_fk"].max():.1f}')
