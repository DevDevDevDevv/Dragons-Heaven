"""Dragon's Fire: chalk white over deep blue, one red flash on each flank, black where it is hollow. Fought with, not neglected"""
from mkpaint import *
from mx_paint import RED, INK
import palette
PALETTE = dict(palette.PALETTE, ivory=('#D9D8D1', .50, 0.), cream=('#CFCBBE', .55, 0.), blue=('#233F7C', .42, .15), dark=('#141519', .75, .2), frame=('#4E525A', .5, .6))


def poly(pts):
    """any outline, as a signed distance"""
    P = np.asarray(pts, F32)

    def f(x, y):
        d = np.full(x.shape, 1e9, F32)
        ins = np.zeros(x.shape, bool)
        for a, b in zip(P, np.roll(P, -1, 0)):
            e = b - a
            wx, wy = x - a[0], y - a[1]
            t = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, np.hypot(wx - e[0] * t, wy - e[1] * t))
            c = (a[1] <= y) != (b[1] <= y)
            with np.errstate(divide='ignore', invalid='ignore'):
                ins ^= c & (x < a[0] + (y - a[1]) / np.where(e[1] == 0, 1e-9, e[1]) * e[0])
        return np.where(ins, -d, d)
    return Sh(f, float(np.hypot(P[:, 0], P[:, 1]).max()))


FLASH = [(x * 1.35, y * 1.35) for x, y in ((.18, .56), (.38, .33), (.30, .06), (.09, -.08), (.18, -.23), (.05, -.53), (-.34, 0.), (.07, .21))]




def hatch(n, w, pitch, seed):
    """the short pen strokes the film leaves on its white armour"""
    r = np.random.default_rng(seed)
    return union(*[rect(w * r.uniform(.55, 1.), .016).at(r.uniform(-.2, .2) * w, (i - (n - 1) / 2) * pitch, r.uniform(-6, 6)) for i in range(n)])


LOOK = dict(lift=9.)


def markings(c):
    st, bd = c.stamp, c.band
    for v in (.17, .83):
        o, pi_, tg = c.tags['body'][0]
        s = 1 if tg['surf'].P(np.array([.3]), np.array([v]))[0][0] > 0 else -1         # the flash points at the muzzle on either flank
        st('body', .17, v, poly([(x * s, y) for x, y in FLASH][::s]), '#B3261C', .98, seed=3, free=False, wobble=.002)
    for i, (l, u, v, n, w) in enumerate((('hood', .16, .34, 5, .26), ('hood', .22, .64, 4, .20), ('hood', .30, .20, 6, .16), ('hood', .34, .82, 5, .18), ('hood', .62, .42, 3, .16), ('hood', .80, .10, 5, .14),
                                         ('hood', .74, .92, 4, .16), ('hood', .55, .06, 4, .14), ('body', .10, .40, 4, .16), ('body', .36, .72, 5, .18), ('body', .52, .28, 4, .14), ('body', .66, .60, 5, .14), ('body', .88, .35, 4, .10),
                                         ('body', .74, .10, 4, .12), ('body', .40, .06, 4, .14))):
        st(l, u, v, hatch(n, w, .055, i), INK, .92, rot=(-12, 8, 20)[i % 3], seed=i)


def wear(P, N):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    w = sst(-3.9, -4.5, y) * 1.7                                   # scorched only at the mouth and the tail pipes
    w = np.maximum(w, sst(3.2, 3.7, y) * 1.6)
    return w - 1.9


SKIP = ('glass',)
