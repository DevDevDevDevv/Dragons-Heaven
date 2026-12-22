"""Thresher: oxblood and bone patchwork, no two plates from the same machine. The red has gone brown in broad mottles, the bone is
stained like old tusk, and everything on the cutting arm carries warning stripes. Number 5 of its column"""
from mkpaint import *
from mx_paint import camo, RED, INK, WHT, BLU, OCH

SCAB, UMBER, BONE = '#5A2A25', '#4A4038', '#8C7F67'


def coat(c):
    top = lambda P: .55 + .45 * sst(3.2, 6.2, P[:, 2])
    camo(c, SCAB, on=('red',), f=.58, thr=.06, soft=.05, alpha=.78, seed=21, squash=(1., .8, 1.1), where=top)
    camo(c, UMBER, on=('red',), f=.80, thr=.27, soft=.035, alpha=.80, seed=22, squash=(1., .8, 1.1), where=top)
    camo(c, '#A2604C', on=('red',), f=1.2, thr=.30, soft=.05, alpha=.42, seed=23)                         # sun-bleached
    camo(c, BONE, on=('ivory', 'cream'), f=.66, thr=.12, soft=.05, alpha=.74, seed=24, squash=(1., .8, 1.1))
    camo(c, '#6B5A48', on=('ivory', 'cream'), f=.86, thr=.29, soft=.035, alpha=.76, seed=25, squash=(1., .8, 1.1), where=top)
    camo(c, '#4E5644', on=('green',), f=1.0, thr=.12, soft=.05, alpha=.65, seed=26)
    camo(c, '#3F5262', on=('blue',), f=1.1, thr=.14, soft=.05, alpha=.60, seed=27)


def markings(c):
    st, bd = c.stamp, c.band
    B = (0, 1, 0)
    # hull, nose to tail
    st('prow', .34, .50, number('5', .52), WHT, .90, up=B, seed=1)
    st('prow', .30, .30, tri(.17, .15), WHT, .85, seed=2)
    st('prow', .78, .30, text(41, 6, .048, 2), WHT, .82)
    bd('prow', 'u', .055, .060, WHT, alpha=.82, seed=3)
    st('patchA', .28, .72, text(42, 5, .040, 2), INK, .85)
    st('patchB', .72, .60, number('9', .22), BLU, .88, seed=4)                      # from another machine, number and all
    st('lame1', .50, .57, insignia(.27), WHT, .88, up=B, seed=5)
    st('lame1', .24, .30, text(43, 6, .046, 2), WHT, .82)
    st('lame2', .24, .72, tally(18, .13), WHT, .86, seed=6)
    st('lame2', .24, .22, text(44, 6, .046, 2), WHT, .82)
    st('lame3', .22, .60, text(45, 7, .050, 2), INK, .85, up=B)
    st('lame3', .50, .86, number('5', .34), INK, .9, seed=7)
    bd('lame3', 'u', .93, .050, RED, seed=8)
    st('lame4', .24, .50, text(46, 6, .046, 2), WHT, .82, up=B)
    st('lame4', .76, .62, tri(.15, .13), WHT, .85, up=B, seed=9)
    st('cheekL', .28, .50, number('5', .44), INK, .9, seed=10)
    st('cheekL', .88, .50, text(47, 6, .046, 2), INK, .85)
    st('cheekR', .28, .50, insignia(.22), WHT, .88, seed=11)
    st('cheekR', .88, .50, text(48, 6, .046, 2), WHT, .82)
    bd('chin', 'u', .10, .060, RED, seed=12)
    # lid and tail door: this is where the crew walks in
    st('lid', .20, .50, text(49, 7, .048, 2), INK, .85, up=B)
    st('lid', .62, .50, number('5', .42), RED, .90, up=(0, -1, 0), seed=13)
    bd('lid', 'u', .955, .060, RED, seed=14)
    st('lid', .80, .16, tri(.13, .12), RED, .9, seed=15)
    st('lid', .80, .84, tri(.13, .12), RED, .9, seed=16)
    st('taildoor', .54, .50, stripes(.80, .085, .10), RED, .88, seed=17)
    st('taildoor', .12, .50, text(50, 7, .046, 2), INK, .85)
    st('taildoor', .90, .50, text(51, 6, .040), INK, .85)
    for l in ('coamL', 'coamR'):
        bd(l, 'v', .5, .040, RED, alpha=.85, seed=18)
    # head and its horn
    st('skull', .30, .10, text(52, 4, .034), INK, .85)
    st('skull', .62, .32, tri(.10, .09), RED, .9, seed=19)
    bd('brow', 'u', .92, .040, WHT, alpha=.85, seed=20)
    bd('cutter', 'u', .82, .10, RED, seed=21)
    bd('cutter', 'u', .73, .040, RED, seed=22)
    # crane: warning stripes wherever it swings
    st('mast0', .22, .50, text(53, 5, .040, 2), INK, .85)
    st('mast0', .80, .50, number('5', .24), INK, .9, seed=23)
    bd('mast1', 'u', .90, .070, WHT, alpha=.85, seed=24)
    st('mastcheek', .42, .50, text(54, 6, .044, 2), INK, .85)
    bd('mastcheek', 'u', .955, .060, RED, seed=25)
    bd('mastcheek', 'u', .045, .060, RED, seed=26)
    bd('jib0', 'u', .18, .090, WHT, alpha=.86, seed=27)
    bd('jib0', 'u', .86, .090, WHT, alpha=.86, seed=28)
    st('jib1', .24, .50, insignia(.15), RED, .9, seed=29)
    st('jib1', .76, .50, text(55, 6, .042), INK, .85)
    for i, p in enumerate((.14, .82, .95)):
        bd('jib2', 'u', p, .085, RED, seed=30 + i)
    for i, l in enumerate(('guard0', 'guard1', 'guard2')):
        for j, p in enumerate((.07, .20, .33, .67, .80, .93)):
            bd(l, 'u', p, .115, WHT if i == 1 else RED, alpha=.88, seed=34 + 6 * i + j)
    # clamp arm
    bd('clampshoulder', 'u', .92, .050, WHT, alpha=.85, seed=54)
    st('clampshoulder', .22, .50, number('5', .18), WHT, .88, seed=55)
    st('clampcuff', .20, .40, text(56, 5, .038, 2), INK, .85)
    bd('clampcuff', 'u', .95, .045, RED, seed=56)
    bd('jawUpper', 'u', .90, .060, RED, seed=57)
    bd('jawLower', 'u', .90, .060, WHT, alpha=.85, seed=58)
    # shoulders of the hull: turret ring, flywheel
    st('cupolaL', .22, .50, text(57, 5, .038, 2), WHT, .82)
    bd('cupolaL', 'u', .94, .040, WHT, alpha=.8, seed=59)
    bd('cupolaR', 'u', .94, .040, WHT, alpha=.8, seed=60)
    for p in (.12, .88):
        bd('mudguard', 'u', p, .070, RED, seed=61)
    st('mudguard', .50, .50, text(58, 6, .040), INK, .85)
    st('bucket', .84, .50, text(59, 4, .034), INK, .85)
    # legs: pauldrons a b c, greaves, toes
    st('pauld0_fL', .20, .50, text(60, 7, .050, 2), WHT, .82, up=B)
    st('pauld0_fR', .20, .50, text(61, 7, .050, 2), INK, .85, up=B)
    st('pauld1_fL', .30, .24, number('5', .40), WHT, .90, seed=62)
    st('pauld1_fR', .22, .72, number('5', .40), INK, .90, seed=63)
    st('pauld0_hL', .24, .50, tri(.18, .16), RED, .9, seed=64)
    st('pauld0_hR', .20, .50, insignia(.20), WHT, .88, seed=65)
    st('pauld1_hL', .24, .30, text(62, 6, .050, 2), INK, .85)
    st('pauld1_hR', .20, .30, tally(9, .13), WHT, .86, seed=66)
    bd('pauld2_fL', 'u', .93, .075, RED, seed=67)
    bd('pauld2_fR', 'u', .93, .075, WHT, alpha=.85, seed=68)
    bd('pauld2_hL', 'u', .93, .065, WHT, alpha=.85, seed=69)
    bd('pauld2_hR', 'u', .93, .065, RED, seed=70)
    st('pauld2_fL', .22, .26, text(63, 5, .046, 2), INK, .85)
    st('pauld2_hR', .22, .74, text(64, 5, .042, 2), INK, .85)
    for i, l in enumerate(('greavefL', 'greavefR', 'greavehL', 'greavehR')):
        st(l, .44, .5, text(65 + i, 5, .044, 2), INK, .85)
        bd(l, 'u', .94, .055, OCH if i % 3 else RED, alpha=.9, seed=71 + i)
    for i, l in enumerate(('greavebfL', 'greavebfR', 'greavebhL', 'greavebhR')):
        st(l, .26, .5, stripes(.42, .10, .11), (WHT, RED, RED, WHT)[i], .86, seed=75 + i)
    for i, k in enumerate(('fL', 'fR', 'hL', 'hR')):
        for j in range(5):
            if f'toe{j}_{k}' in c.tags:
                bd(f'toe{j}_{k}', 'u', .88, .050, (RED, OCH)[(i + j) % 2] if j % 2 else WHT, alpha=.88, seed=80 + 5 * i + j)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.55, .30, z) * 1.0                                                     # stamps through whatever it has cut
    w = np.maximum(w, sst(3.1, 1.5, z) * .50)
    w = np.maximum(w, (P[:, 0] < -.7) * (P[:, 0] > -1.75) * (y < -2.6) * (z > 4.4) * .75)      # the sickle
    w = np.maximum(w, (y < -2.7) * (z < 5.0) * .62)                                  # prow, head and clamp arm
    w = np.maximum(w, (P[:, 0] > .9) * (y > -.2) * (y < 2.4) * (z > 5.7) * .55)      # soot under the exhaust comb
    w = np.maximum(w, (y > 2.4) * (z < 4.2) * .40)                                   # boots on the tail door
    return w


SKIP = ('glass',)
