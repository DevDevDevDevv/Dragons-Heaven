"""static pose probe: knee, ankle and elbow angles of a pose (deltas on the stand)"""
import numpy as np
import gg_rig as RG, rigkit as rk, gg_clips as CL
from gg_common import *
CLD = rk.cloud_cache('gg')[0]
ang = lambda u, v: float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


def solve(P, extra=None, n=3):
    c = CL.stand(CL.Clip('probe', n))
    Q = dict(P); Q.update(extra or {})
    for k, v in Q.items():
        c[k] = c[k] + v
    return RG.finish(c, CLD)


def knees(P, extra=None):
    p = solve(P, extra)
    out = []
    for S, m in (('L', v3(1, 1, 1)), ('R', v3(-1, 1, 1))):
        pt = lambda b, x: rk.put(p.D[b], x)[1]
        hip, kne, ank = pt('thigh_' + S, HIP * m), pt('shin_' + S, KNE * m), pt('foot_' + S, ANK * m)
        out.append(ang(hip - kne, ank - kne))
    return out


if __name__ == '__main__':
    for pz in (-.70, -.80, -.86, -.90, -.95, -1.0, -1.08, -1.16):
        print('DOWN pz %.2f  knee L %.1f R %.1f' % ((pz,) + tuple(knees(CL.DOWN, dict(pz=pz)))))
    for pz in (-.60, -.70, -.75, -.80, -.89):
        print('DEAD pz %.2f  knee L %.1f R %.1f' % ((pz,) + tuple(knees(CL.DEAD, dict(pz=pz)))))
