"""joint angle ranges over all clips: what the actuators really have to cover"""
import numpy as np
import gg_rig as RG, rigkit as rk, gg_clips as CL
from gg_common import *
CLD = rk.cloud_cache('gg')[0]
ang = lambda u, v: np.degrees(np.arccos(np.clip(np.einsum('ni,ni->n', u, v) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))
rows = {}
for nm, fn in CL.CLIPS.items():
    c = fn()
    p = RG.finish(c, CLD)
    P = lambda b, x: rk.put(p.D[b], x)
    for S, m in (('L', v3(1, 1, 1)), ('R', v3(-1, 1, 1))):
        hip, kne, ank, bal = P('thigh_' + S, HIP * m), P('shin_' + S, KNE * m), P('foot_' + S, ANK * m), P('foot_' + S, BALL * m)
        # hip flexion: thigh direction against the pelvis' own down axis, in the pelvis frame
        Rp = p.D['pelvis'][0]
        th = np.einsum('nji,nj->ni', Rp, kne - hip)                       # thigh vector in pelvis space
        flex = np.degrees(np.arctan2(-th[:, 1], -th[:, 2]))               # 0 = straight down, + = knee forward
        abd = np.degrees(np.arcsin(th[:, 0] * m[0] / np.linalg.norm(th, axis=1)))   # + = knee outward
        rows.setdefault('hip flex ' + S, []).append((nm, flex.min(), flex.max()))
        rows.setdefault('hip abd ' + S, []).append((nm, abd.min(), abd.max()))
        k = ang(hip - kne, ank - kne)
        rows.setdefault('knee ' + S, []).append((nm, k.min(), k.max()))
        a = ang(kne - ank, bal - ank)
        rows.setdefault('ankle ' + S, []).append((nm, a.min(), a.max()))
    gs, ge, gw, gk = P('g_upper', GS), P('g_fore', GE), P('g_hand', GW), P('g_hand', GK)
    e = ang(gs - ge, gw - ge)
    rows.setdefault('elbow', []).append((nm, e.min(), e.max()))
    w = ang(ge - gw, gk - gw)
    rows.setdefault('wrist', []).append((nm, w.min(), w.max()))
    Rc = p.D['chest'][0]
    ua = np.einsum('nji,nj->ni', Rc, ge - gs)
    sw = np.degrees(np.arctan2(-ua[:, 1], -ua[:, 2])); ab = np.degrees(np.arcsin(-ua[:, 0] / np.linalg.norm(ua, axis=1)))
    rows.setdefault('shoulder swing', []).append((nm, sw.min(), sw.max()))
    rows.setdefault('shoulder abd', []).append((nm, ab.min(), ab.max()))
for k, v in rows.items():
    lo = min(v, key=lambda t: t[1]); hi = max(v, key=lambda t: t[2])
    rest = v[0]
    print(f'{k:15s} {lo[1]:7.1f} ({lo[0]}) .. {hi[2]:7.1f} ({hi[0]})   idle {rest[1]:.1f}..{rest[2]:.1f}')
    if len(__import__("sys").argv) > 1:
        for t in v:
            print(f'      {t[0]:14s} {t[1]:7.1f} .. {t[2]:7.1f}')
