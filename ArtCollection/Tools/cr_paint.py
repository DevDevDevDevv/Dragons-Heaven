"""Carillon: mottled siege coat, battery markings and where the ground has worn it. Battery number 3, gun name in tally marks"""
from mkpaint import *
from mx_paint import camo, RED, INK, WHT, BLU, OCH


def coat(c):
    # grey-umber blotches brushed over the bone coat, heavier high up where the machine is seen against rock
    hi = lambda P: .80 + .20 * sst(2.0, 6.5, P[:, 2])
    camo(c, '#8E8570', on=('ivory',), f=.62, thr=.13, soft=.045, alpha=.80, seed=1, squash=(1., 1., .8), where=hi)
    camo(c, '#6E6A60', on=('ivory',), f=.74, thr=.31, soft=.035, alpha=.78, seed=2, squash=(1., 1., .8), where=hi)
    camo(c, '#938A72', on=('cream',), f=.90, thr=.22, soft=.05, alpha=.55, seed=3)
    camo(c, '#565B48', on=('green',), f=.85, thr=.16, soft=.05, alpha=.60, seed=4)


def markings(c):
    st, bd = c.stamp, c.band
    F, B = (0, -1, 0), (0, 1, 0)                     # reading direction for markings on near-level plates
    # hooves and mantles
    st('hoofL', .62, .50, number('3', .42), INK, .9, seed=1)
    st('hoofR', .66, .36, text(3, 5, .050, 2), INK, .85)
    bd('hoofL', 'u', .955, .060, RED, seed=2)
    bd('hoofR', 'u', .955, .060, RED, seed=3)
    for l in ('hoofsideLo', 'hoofsideRo'):
        st(l, .14, .50, text(5, 5, .040), INK, .85)
        bd(l, 'u', .960, .045, RED, seed=4)
    st('mantleL', .66, .46, number('03', .36), INK, .9, seed=5)
    st('mantleL', .62, .22, text(7, 6, .046, 2), INK, .85)
    st('mantleR', .62, .62, insignia(.24), RED, .92, seed=6)
    st('mantleR', .82, .36, text(8, 5, .046, 2), INK, .85)
    for l in ('mantleL', 'mantleR'):
        bd(l, 'u', .952, .050, OCH, seed=7, alpha=.9)
    st('haunchL', .50, .30, number('3', .30), WHT, .85, seed=8)
    st('haunchR', .48, .62, tally(17, .13), WHT, .85, seed=9)
    bd('haunchL', 'u', .90, .035, WHT, alpha=.8, seed=10)
    bd('haunchR', 'u', .90, .035, WHT, alpha=.8, seed=11)
    st('apron', .55, .50, insignia(.17), WHT, .88, seed=12)
    st('tailplate', .30, .50, text(10, 4, .045), INK, .85)
    bd('tailplate', 'u', .88, .050, RED, seed=13)
    st('poleynL', .62, .50, number('3', .20), WHT, .85, seed=14)
    st('poleynR', .62, .50, tri(.15, .13), RED, .9, seed=15)
    st('spadeL', .45, .50, stripes(.60, .16, .13), RED, .85, seed=16)
    st('spadeR', .45, .50, stripes(.60, .16, .13), RED, .85, seed=17)
    # carapace and brows
    st('carapace', .56, .52, text(20, 7, .055, 2), INK, .85, up=B)
    st('carapace', .24, .50, number('03', .50), INK, .88, seed=18)
    st('carapace', .74, .74, tri(.17, .15), RED, .88, up=B, seed=19)
    st('browR', .58, .50, number('3', .34), INK, .9, up=B, seed=20)
    bd('browR', 'u', .955, .060, RED, seed=21)
    st('browR', .22, .50, text(21, 6, .045), INK, .85, up=B)
    st('browL', .5, .82, text(22, 4, .042), WHT, .85, up=B)
    st('curtain', .22, .50, text(23, 5, .045), WHT, .82)
    st('flank', .32, .20, number('03', .24), WHT, .85, seed=22)
    st('flank', .82, .50, text(24, 5, .042, 2), WHT, .82)
    # gun
    bd('mantlet', 'u', .945, .060, RED, seed=23)
    bd('mantlet', 'u', .905, .018, RED, seed=24)
    st('mantlet', .52, .72, insignia(.21), RED, .92, seed=25)
    st('mantlet', .18, .66, text(25, 5, .045), INK, .85)
    st('mantlet', .55, .50, text(26, 4, .045), INK, .85, up=B)
    st('drumguard', .50, .20, stripes(.90, .11, .12), OCH, .88, seed=26)
    st('drumguard', .82, .46, text(27, 5, .046, 2), WHT, .85)
    # pod
    st('tub', .40, .70, number('3', .26), INK, .9, seed=27)
    st('tub', .24, .66, tri(.12, .11), RED, .9, seed=28)
    st('tub', .52, .66, text(28, 5, .038, 2), INK, .85)
    st('tub', .80, .70, text(29, 4, .038), INK, .85)
    st('tub', .24, .34, stripes(.36, .10, .10), RED, .85, seed=29)
    st('tub', .46, .34, text(30, 5, .038, 2), INK, .85)
    bd('canopy', 'u', .965, .032, RED, seed=30)
    st('canopy', .70, .50, text(31, 5, .034), INK, .85, up=B)
    st('canopy', .06, .50, stripes(.44, .055, .07), RED, .85, up=B, seed=31)
    st('crown', .55, .80, text(32, 4, .036), INK, .85)
    # arms
    st('cuffL', .28, .46, number('3', .20), INK, .9, seed=32)
    bd('cuffL', 'u', .93, .045, RED, seed=33)
    st('gauntL', .22, .50, stripes(.44, .075, .09), OCH, .88, seed=34)
    st('gauntL', .84, .50, text(33, 4, .034), INK, .85)
    st('pauldronR', .35, .46, insignia(.17), WHT, .86, seed=35)
    bd('pauldronR', 'u', .925, .040, WHT, alpha=.8, seed=36)
    st('gauntR', .60, .50, text(34, 5, .036, 2), INK, .85)
    bd('gauntR', 'u', .95, .040, RED, seed=37)
    # silos: ring colours tell the charge they hold
    bd('siloa', 'u', .905, .14, RED, seed=38)
    bd('siloa', 'u', .872, .025, RED, seed=39)
    st('siloa', .37, .60, number('1', .46), INK, .9, seed=40)
    st('siloa', .52, .30, text(35, 5, .060, 2), INK, .85)
    st('siloa', .68, .04, tri(.24, .21), RED, .9, seed=41)
    st('siloa', .40, .02, insignia(.30), RED, .9, seed=42)
    bd('silob', 'u', .905, .12, BLU, seed=43)
    bd('silob', 'u', .868, .024, BLU, seed=44)
    st('silob', .37, .40, number('2', .40), INK, .9, seed=45)
    st('silob', .50, .68, text(36, 5, .055, 2), INK, .85)
    st('silob', .68, .02, tri(.22, .19), RED, .9, seed=46)
    bd('siloc', 'u', .90, .08, WHT, alpha=.85, seed=47)
    st('siloc', .34, .02, number('3', .30), WHT, .88, seed=48)
    # steles
    bd('steleR', 'u', .92, .075, RED, seed=49)
    st('steleR', .20, .50, text(37, 6, .048, 2), INK, .85)
    st('steleR', .50, .74, number('8', .36), INK, .88, seed=50)
    st('steleR', .20, .0, text(38, 5, .048), INK, .85)
    bd('steleL', 'u', .92, .060, WHT, alpha=.85, seed=51)
    st('steleL', .24, .50, text(39, 5, .045), WHT, .85)
    st('steleL', .84, .50, tri(.12, .11), WHT, .85, seed=52)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.75, .35, z) * 1.0                                        # hooves wade
    w = np.maximum(w, sst(2.6, 2.0, z) * sst(1.2, 2.0, x) * .55)       # hems of the mantles
    w = np.maximum(w, (y > 1.9) * (z < 5.6) * .40)                     # soot round the breech and the exhausts
    w = np.maximum(w, (np.abs(P[:, 0] - .98) < .6) * (y < -1.7) * (z < 5.0) * (z > 3.6) * .55)       # where the crew climbs
    w = np.maximum(w, (P[:, 0] > 3.2) * (z < 2.7) * .75)               # the grab
    w = np.maximum(w, sst(8.2, 9.6, z) * .35)
    return w


SKIP = ('glass',)
