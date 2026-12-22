"""Curfew: the paints of the Castellan, worn to the metal where hands and other blades have been"""
from mkpaint import *
from ca_paint import PALETTE as _P, LOOK as _L, RED, INK, WHT, OCH
from cf_common import HANG, spine, edge, xf
PALETTE = dict(_P, chrome=('#B4B0A5', .36, .60))                  # the ground edge is kept bright by the sand it is driven through


def sheltered(P):
    """nothing settles on the ground edge, little on the flat of the blade"""
    q = xf(np.linalg.inv(HANG), P)
    s = -q[:, 1]
    k = (q[:, 2] - edge(np.clip(s, 1.3, 6.1))) / (spine(np.clip(s, 1.3, 6.1)) - edge(np.clip(s, 1.3, 6.1)))
    on = sst(1.30, 1.55, s) * (np.abs(q[:, 0]) < .14)
    return np.where(on > 0, 1 - on * (.96 - .55 * sst(.38, .55, k)), 1.).astype(F32)


LOOK = dict(_L, open=sheltered, sand=.45, chips=.095)


def markings(c):
    st, bd = c.stamp, c.band
    st('cheekO', .36, .5, number('01', .15), RED, .90, seed=1)
    st('cheekI', .34, .5, text(2, 6, .036, 2), INK, .84)
    bd('cheekO', 'u', .06, .040, INK, seed=2)
    bd('cheekI', 'u', .06, .040, RED, seed=3)
    st('cheekO', .80, .40, tally(4, .07), INK, .86, seed=4)
    st('heater1', .5, .5, text(5, 4, .030), WHT, .84)
    st('heater2', .5, .30, stripes(.20, .07, .06), OCH, .85, seed=6)
    st('heater3', .5, .5, text(7, 4, .028), WHT, .82)


def wear(P, N):
    return np.zeros(len(P), F32) - .15


SKIP = ('glass',)
