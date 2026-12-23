"""newer than the machine they are bolted to: the same colours, less sand, fewer chips"""
from mkpaint import *
from ca_paint import PALETTE as _P, LOOK as _L, RED, INK, WHT, OCH
PALETTE = dict(_P, blue=('#8A8E88', .52, .0), cream=('#C9BFA6', .60, 0.))
LOOK = dict(_L, open=lambda P: np.ones(len(P), F32), sand=.45, chips=.045, veil=.10)


def markings(c):
    st, bd = c.stamp, c.band
    for s in 'LR':
        st('tileA' + s, .5, .5, text(3, 4, .050, 2), INK, .85)
        st('tileB' + s, .5, .5, stripes(.24, .08, .07), RED, .85, seed=3)
        st('tileG0' + s, .4, .5, number('2', .20), RED, .88, seed=5)
        st('tileP0' + s, .5, .5, insignia(.15), RED, .88, seed=6)
        st('seek', .5, .5, text(5, 5, .040), INK, .85)
        st('scoop' + s, .5, .5, stripes(.20, .07, .06), OCH, .85, seed=7)


def wear(P, N):
    return np.zeros(len(P), F32) - .08


SKIP = ('glass',)
