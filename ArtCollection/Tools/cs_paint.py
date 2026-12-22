"""Courser: countershaded like a sea bird. Slate blue brushed in long streaks over the back, bone underneath, red on everything that
cuts the air. Number 7 of its flight; the sail carries the running hound's stripes"""
from mkpaint import *
from mx_paint import camo, RED, INK, WHT, BLU, OCH


def coat(c):
    # long wind-blown streaks, thick along the back, breaking up down the flanks
    back = lambda P: sst(5.35, 6.35, P[:, 2]) * (1. - .75 * sst(7.6, 8.8, P[:, 2]))
    legs = lambda P: sst(5.0, 4.2, P[:, 2]) * (.45 + .55 * sst(1.2, 3.4, P[:, 2]))
    sq = (1.25, .24, 1.35)
    camo(c, '#53697B', on=('ivory', 'cream'), f=.95, thr=-.09, soft=.05, alpha=.90, seed=11, squash=sq, where=back)
    camo(c, '#3F5262', on=('ivory', 'cream', 'blue'), f=1.10, thr=.20, soft=.04, alpha=.82, seed=12, squash=sq, where=back)
    camo(c, '#A79C82', on=('cream', 'ivory'), f=1.3, thr=.10, soft=.05, alpha=.55, seed=13, squash=sq, where=lambda P: 1. - back(P))
    camo(c, '#5E7282', on=('ivory', 'cream'), f=1.15, thr=.17, soft=.045, alpha=.80, seed=14, squash=(1.2, .7, .35), where=legs)
    # the sail: slanting stripes of the flight
    camo(c, '#53697B', on=('ivory',), f=1.25, thr=.16, soft=.03, alpha=.88, seed=15, squash=(.6, .55, 1.6), where=lambda P: sst(7.0, 7.5, P[:, 2]) * (P[:, 0] > 1.) * .95)


def markings(c):
    st, bd = c.stamp, c.band
    B = (0, 1, 0)
    # sail
    st('sail', .278, .60, number('7', .36), RED, .92, seed=1)
    st('sail', .13, .28, text(3, 6, .050, 2), INK, .85)
    st('sail', .665, .54, insignia(.13), RED, .90, seed=70)
    st('sail', .86, .50, tri(.15, .13), RED, .88, seed=2)
    bd('sail', 'u', .055, .045, RED, seed=3)
    bd('sailedge', 'u', .52, .10, WHT, alpha=.85, seed=4)
    bd('sailedge', 'u', .58, .030, WHT, alpha=.85, seed=5)
    # canopy, nose and back
    bd('canopy', 'u', .962, .030, RED, seed=6)
    st('canopy', .055, .50, stripes(.44, .055, .07), RED, .85, up=B, seed=7)
    st('canopy', .52, .30, text(5, 5, .034), WHT, .85)
    st('canopy', .52, .70, text(6, 5, .034), WHT, .85)
    bd('nosecap', 'u', .20, .10, RED, seed=8)
    bd('nosecap', 'u', .34, .030, RED, seed=9)
    st('nosecap', .78, .50, text(7, 4, .034), INK, .85, up=B)
    st('cowl', .20, .50, number('7', .40), WHT, .88, up=B, seed=10)
    st('cowl', .46, .50, insignia(.17), WHT, .88, up=B, seed=11)
    st('cowl', .66, .16, text(8, 6, .044, 2), WHT, .82)
    st('cowl', .66, .84, text(9, 6, .044, 2), WHT, .82)
    bd('cowl', 'u', .93, .045, RED, seed=12)
    # lower hull
    st('keelL', .20, .56, number('7', .46), INK, .9, seed=13)
    st('keelR', .20, .56, insignia(.24), RED, .92, seed=14)
    for l in ('keelL', 'keelR'):
        st(l, .66, .30, text(10, 6, .042, 2), INK, .85)
        st(l, .80, .74, tri(.12, .11), RED, .9, seed=15)
        bd(l, 'v', .06 if l == 'keelR' else .94, .045, OCH, alpha=.88, seed=16)
    st('keelfront', .30, .76, text(12, 4, .036), INK, .85)
    st('keelfront', .30, .24, text(13, 4, .036), INK, .85)
    st('doorL', .10, .55, stripes(.30, .10, .09), RED, .88, up=B, seed=17)
    st('doorR', .10, .55, stripes(.30, .10, .09), WHT, .85, up=B, seed=18)
    st('doorL', .50, .55, text(14, 5, .036), INK, .85, up=B)
    st('afterkeel', .72, .24, text(16, 5, .042, 2), INK, .85)
    st('afterkeel', .72, .76, text(17, 5, .042, 2), INK, .85)
    # gills and quarters
    st('gill1L', .55, .30, text(18, 4, .038, 2), INK, .85)
    st('gill3L', .55, .24, text(19, 4, .038), INK, .85)
    st('gill0R', .60, .74, tri(.11, .10), RED, .9, seed=19)
    st('gill2R', .55, .74, text(20, 4, .038, 2), WHT, .85)
    st('quarterL', .80, .5, stripes(.26, .10, .09), WHT, .8, seed=20)
    st('quarterR', .80, .5, stripes(.26, .10, .09), RED, .85, seed=21)
    # mask and ears: a painted eye line
    bd('mask', 'u', .74, .035, RED, seed=22)
    bd('mask', 'u', .93, .110, RED, seed=23)
    st('mask', .60, .24, text(21, 3, .026), INK, .85)
    st('mask', .60, .76, text(22, 3, .026), INK, .85)
    bd('earL', 'u', .70, .06, WHT, alpha=.85, seed=24)
    bd('earR', 'u', .70, .06, WHT, alpha=.85, seed=25)
    # legs
    st('haunchL', .74, .58, number('7', .30), INK, .9, seed=26)
    st('haunchR', .20, .60, tally(12, .12), WHT, .85, seed=27)
    st('haunchbL', .30, .5, text(23, 5, .040, 2), WHT, .85)
    st('haunchbR', .30, .5, text(24, 5, .040, 2), INK, .85)
    bd('haunchL', 'u', .955, .035, RED, seed=28)
    bd('haunchR', 'u', .955, .035, WHT, alpha=.8, seed=29)
    for i, l in enumerate(('sabreL', 'sabreR')):
        bd(l, 'u', .090, .085, RED, seed=30 + i)
        bd(l, 'u', .150, .018, RED, seed=32 + i)
        st(l, .52, .74 if i else .28, text(25 + i, 5, .036, 2), INK, .85)
        st(l, .82, .5, tri(.10, .09), RED, .88, seed=34 + i)
    st('boosterL', .28, .5, text(27, 4, .034), WHT, .85)
    st('boosterR', .28, .5, text(28, 4, .034), WHT, .85)
    for i, l in enumerate(('hockL', 'hockR')):
        st(l, .70, .5, text(29 + i, 3, .030), WHT if i == 0 else INK, .85)
    for i, l in enumerate(('instepL', 'instepR')):
        bd(l, 'u', .85, .05, WHT if i == 0 else RED, alpha=.85, seed=36 + i)
    for i, l in enumerate(('toe0L', 'toe1L', 'toe0R', 'toe1R')):
        bd(l, 'u', .80, .030, RED, alpha=.9, seed=38 + i)
    # arms and gun
    st('pauldronR', .34, .24, insignia(.16), WHT, .88, seed=42)
    bd('pauldronR', 'u', .93, .040, WHT, alpha=.8, seed=43)
    st('gauntR', .50, .5, text(31, 5, .034, 2), INK, .85)
    bd('gauntR', 'u', .90, .050, RED, seed=44)
    st('cuffL', .70, .30, number('7', .18), INK, .9, seed=45)
    bd('cuffL', 'u', .92, .045, RED, seed=46)
    st('gauntL', .82, .5, stripes(.22, .06, .07), WHT, .85, seed=47)
    bd('shroud', 'u', .955, .035, RED, seed=48)
    bd('shroud', 'u', .905, .014, WHT, alpha=.85, seed=49)
    # pods
    for l, r, s in (('cowlGreat', 1., 50), ('cowlUpper', .64, 53), ('cowlLower', .57, 56)):
        w = WHT if l == 'cowlUpper' else INK
        bd(l, 'u', .045, .050, RED, seed=s)
        bd(l, 'u', .955, .030, OCH, alpha=.9, seed=s + 1)
        for v in (.25, .75):
            st(l, .62, v, text(s, 5, .055 * max(r, .7), 2), w, .85)
            st(l, .16, v, text(s + 1, 4, .046 * max(r, .7)), w, .85)
    st('cowlGreat', .74, .25, number('7', .42), INK, .9, seed=59)
    st('cowlGreat', .74, .75, tri(.20, .18), RED, .9, seed=60)
    st('cowlUpper', .72, .75, tri(.13, .12), WHT, .88, seed=61)
    st('cowlLower', .72, .75, number('2', .20), INK, .9, seed=62)
    for l in ('finTL', 'finTR'):
        bd(l, 'u', .30, .16, WHT, alpha=.86, seed=63)
        st(l, .55, .5, number('7', .20), WHT, .86, seed=64)
        bd(l, 'u', .92, .05, WHT, alpha=.8, seed=65)
    for l in ('finBL', 'finBR'):
        bd(l, 'u', .86, .10, RED, seed=66)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.5, .25, z) * .95                                         # runs through mud and grass
    w = np.maximum(w, sst(3.2, 1.6, z) * .45)
    w = np.maximum(w, (y < -3.1) * (z < 5.9) * .60)                    # everything that meets the air first
    w = np.maximum(w, sst(2.3, 3.2, y) * (z > 5.3) * (z < 7.4) * .42)              # soot behind the nozzles
    w = np.maximum(w, (x < .55) * (z < 5.35) * (z > 4.9) * (y < -.6) * .5)       # belly doors
    w = np.maximum(w, (y > .15) * (y < .5) * (z > 9.) * .3)
    return w


SKIP = ('glass',)
