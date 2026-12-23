"""The civilian kit: every piece by name.  face_*, hair_*, beard_<kind>_<face>, top_*, legs_*, gear_*"""
from cv_head import *
import ck, cv_head, cv_hair

RES = .7
NAMES = dict(eyew='white', iris='iris', lash='ink', brow='brow', mouth='mouth')


def piece(n, lod=0):
    """lod: how coarse, faces only"""
    k, _, r = n.partition('_')
    ck.RES = (1., .6, .4, .3)[lod] if k == 'face' else RES
    if k == 'face':
        P = cv_head.build(r, lod)
        for p in P:
            m = NAMES.get(p.name.split('_')[0])
            if m:
                p.mat = m
                p.M = np.full(len(p.F), m)
    elif k == 'hair':
        P = cv_hair.build(r)
    elif k == 'beard':
        kind, _, f = r.partition('_')
        P = cv_head.beard(f, kind)
    else:
        import cv_wear
        P = cv_wear.build(n)
    ck.RES = RES
    return [ck.outward(p.done()) for p in P]
