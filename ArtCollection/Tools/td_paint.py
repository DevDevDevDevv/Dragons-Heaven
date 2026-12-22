"""Theodolite: field green and survey cream, like an instrument case left out for years. The green has bleached to khaki and dried moss, the
cream is chalky, and red and white staff markings run over everything that is used for measuring. Number 12 of its column"""
from mkpaint import *
from mx_paint import camo, RED, INK, WHT, BLU, OCH

MOSS, KHAKI, CHALK = '#39432F', '#6E6A4C', '#8E8468'


def coat(c):
    top = lambda P: .60 + .40 * sst(4.0, 8.5, P[:, 2])
    camo(c, MOSS, on=('green',), f=.52, thr=.05, soft=.05, alpha=.80, seed=31, squash=(1., .8, 1.2), where=top)
    camo(c, KHAKI, on=('green',), f=.74, thr=.24, soft=.035, alpha=.82, seed=32, squash=(1., .8, 1.2), where=top)
    camo(c, '#84896A', on=('green',), f=1.3, thr=.31, soft=.05, alpha=.40, seed=33)                       # sun-bleached
    camo(c, CHALK, on=('ivory', 'cream'), f=.62, thr=.12, soft=.05, alpha=.70, seed=34, squash=(1., .8, 1.1))
    camo(c, '#6C6348', on=('ivory', 'cream'), f=.84, thr=.31, soft=.035, alpha=.66, seed=35, squash=(1., .8, 1.1), where=top)
    camo(c, '#632F28', on=('red',), f=.80, thr=.10, soft=.05, alpha=.72, seed=36)
    camo(c, '#3F5262', on=('blue',), f=1.1, thr=.14, soft=.05, alpha=.60, seed=37)


def markings(c):
    st, bd = c.stamp, c.band
    B = (0, 1, 0)
    # gondola: number on the wing door, boarding marks round the doorway
    st('podwing', .60, .20, text(71, 7, .040, 2), WHT, .85, up=B)
    st('podwing', .92, .55, number('12', .20), WHT, .90, seed=1)
    bd('podwing', 'u', .022, .030, RED, seed=2)
    st('podstep', .60, .16, text(72, 7, .036), WHT, .85)
    st('podstep', .50, .50, tri(.13, .12), WHT, .90, seed=3)
    bd('podstep', 'v', .95, .040, WHT, alpha=.85, seed=4)
    st('podside', .20, .72, number('12', .30), WHT, .88, seed=5)
    st('podside', .64, .40, text(73, 6, .040, 2), WHT, .82)
    st('podside', .15, .40, text(74, 5, .034, 2), WHT, .80)
    bd('podaft', 'u', .985, .050, RED, seed=6)
    st('podaft', .55, .63, text(75, 6, .038, 2), INK, .85)
    st('podaft', .55, .38, insignia(.20), RED, .90, seed=7)
    st('podaft', .30, .78, text(76, 4, .032), INK, .85)
    bd('podnose', 'u', .035, .045, RED, seed=8)
    bd('podnose', 'u', .86, .035, RED, seed=9)
    # the swing's arms are painted like a levelling staff
    for i, p in enumerate((.10, .20, .44, .62, .72, .92)):
        bd('forkL', 'u', p, .13, WHT, alpha=.86, seed=10 + i)
        bd('forkR', 'u', p, .13, WHT, alpha=.86, seed=16 + i)
    # hips
    st('hipcapL', .22, .50, number('12', .20), RED, .90, up=B, seed=22)
    st('hipcapR', .22, .50, insignia(.17), WHT, .88, up=B, seed=23)
    st('hipcapB', .30, .50, tally(14, .13), WHT, .86, up=(0, -1, 0), seed=24)
    for i, l in enumerate(('hipcapL', 'hipcapR', 'hipcapB')):
        bd(l, 'u', .95, .055, WHT if l != 'hipcapL' else RED, alpha=.88, seed=25 + i)
        st(l, .66, .20, text(77 + i, 5, .042, 2), INK if l == 'hipcapL' else WHT, .84)
    # snail shell on the right flank, shield on the left
    for i in range(4):
        l = f'snail{i}'
        if l in c.tags:
            bd(l, 'u', .955, .050, (RED, WHT, RED, WHT)[i], alpha=.86, seed=28 + i)
    st('snail0', .30, .50, text(80, 6, .046, 2), INK, .85)
    st('snail1', .46, .50, number('12', .50), WHT, .90, seed=32)
    st('snail2', .40, .50, insignia(.26), RED, .88, seed=33)
    st('snail3', .40, .50, text(81, 6, .046, 2), WHT, .82)
    st('shieldL', .20, .50, number('1', .34), WHT, .88, seed=34)
    st('shieldL', .86, .40, text(82, 7, .046, 2), WHT, .82)
    st('shieldL', .52, .10, tri(.16, .14), OCH, .90, seed=35)
    bd('shieldL', 'u', .955, .060, WHT, alpha=.85, seed=36)
    # gun
    for i, l in enumerate(('jacket0', 'jacket1')):
        bd(l, 'u', .050, .070, RED, seed=37 + i)
        bd(l, 'u', .950, .070, RED, seed=39 + i)
    bd('jacket1', 'u', .84, .070, RED, seed=41)
    st('breechcover', .14, .50, text(83, 6, .044, 2), WHT, .84, up=B)
    st('breechcover', .66, .50, tally(7, .12), WHT, .88, up=B, seed=42)
    bd('breechcover', 'u', .96, .045, WHT, alpha=.84, seed=43)
    st('mantlet', .50, .13, text(84, 5, .042, 2), WHT, .84)
    st('mantlet', .50, .88, tri(.12, .11), WHT, .88, seed=44)
    bd('mantlet', 'u', .95, .050, WHT, alpha=.85, seed=45)
    # range finder: graduated along its whole length
    for i in range(3):
        l = f'wing{i}'
        if l in c.tags:
            for j, p in enumerate((.06, .94)):
                bd(l, 'u', p, .060, (RED, WHT)[(i + j) % 2], alpha=.88, seed=46 + 2 * i + j)
            st(l, .50, .22, text(85 + i, 6, .036), INK if i % 2 else WHT, .84, up=B)
    st('wing0', .30, .56, number('12', .20), WHT, .90, up=B, seed=52)
    st('hood', .44, .50, text(88, 5, .036, 2), WHT, .84, up=B)
    bd('hood', 'u', .95, .040, WHT, alpha=.85, seed=53)
    for i, s in enumerate('RL'):
        bd('lid' + s, 'u', .955, .040, (WHT, RED)[i], alpha=.86, seed=54 + i)
        st('lid' + s, .58, .14, text(89 + i, 4, .032), (WHT, INK)[i], .84)
        st('chin' + s, .20, .50, text(91 + i, 4, .032), (INK, WHT)[i], .84)
    st('lidR', .57, .84, tri(.11, .10), OCH, .90, seed=56)
    # parasol: three leaves carry a mark, all have a red hem
    for i in range(9):
        l = f'petal{i}'
        if l not in c.tags:
            continue
        bd(l, 'u', .90, .080, RED if i % 3 else WHT, alpha=.84, seed=57 + i)
        if i % 3 == 1:
            st(l, .74, .50, (number('12', .22), insignia(.18), tri(.16, .14))[i // 3], WHT if i < 6 else INK, .84, seed=66 + i)
        else:
            st(l, .22, .50, text(93 + i, 4, .034), INK, .82)
    # staff arm
    st('armupper', .20, .50, text(102, 5, .038, 2), INK, .85)
    bd('armupper', 'u', .95, .040, RED, seed=75)
    bd('armfore', 'u', .10, .045, WHT, alpha=.85, seed=76)
    bd('armfore', 'u', .92, .045, WHT, alpha=.85, seed=77)
    # legs: height bands on the shins, so that the crew can read how deep they stand
    for i, k in enumerate('fb'):
        st('tasset' + k, .22, .50, text(103 + i, 6, .046, 2), WHT, .82)
        bd('tasset' + k, 'u', .955, .050, WHT, alpha=.85, seed=78 + i)
        st('tassetb' + k, .14, .50, tri(.15, .13), OCH, .88, seed=80 + i)
        bd('tassetb' + k, 'u', .95, .050, RED, seed=82 + i)
        st('poleyn' + k, .28, .50, number('12' if k == 'f' else '3', .20), RED, .90, seed=84 + i)
        bd('poleyn' + k, 'u', .955, .045, RED, seed=86 + i)
        for j, p in enumerate((.06, .16, .70, .94)):
            bd('greave' + k, 'u', p, .085, WHT if k == 'f' else RED, alpha=.86, seed=88 + 4 * i + j)
        st('greave' + k, .28, .50, text(105 + i, 5, .036, 2), WHT if k == 'f' else INK, .84)
    bd('instep', 'u', .93, .050, OCH, alpha=.9, seed=96)
    st('instep', .20, .50, text(107, 4, .034), INK, .85)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.50, .20, z) * 1.0                                                      # it stands in rivers and bogs for weeks
    w = np.maximum(w, sst(3.4, 1.4, z) * .48)
    w = np.maximum(w, (y < -7.2) * (z > 8.4) * .72)                                   # powder on the muzzle
    w = np.maximum(w, (y > .4) * (y < 2.6) * (z > 8.6) * (z < 9.9) * (x < .7) * .52)  # and round the breech
    w = np.maximum(w, (P[:, 0] > .55) * (y < -1.6) * (y > -3.6) * (z > 5.7) * (z < 6.7) * .42)      # boots and gloves at the door
    w = np.maximum(w, (x < .7) * (y > -2.0) * (y < -.3) * (z < 4.2) * .55)            # grease from the swing
    # baked with the gondola on the ground: it is no more worn than the rest, except round the doorway
    pod = (x < 1.6) * (y < -1.2) * (y > -4.7) * (z < 2.6)
    w = np.where(pod, np.where((P[:, 0] > .5) * (z < 1.25), .35, -.75), w)
    # round, pierced or many-windowed plates would lose all their paint
    w = np.where((x < .8) * (y < -3.4) * (y > -7.0) * (z > 8.7) * (z < 10.2), -.85, w)
    w = np.where((y > 1.2) * (z > 9.9), -.70, w)                                      # the leaves of the parasol
    return w


SKIP = ('glass',)
