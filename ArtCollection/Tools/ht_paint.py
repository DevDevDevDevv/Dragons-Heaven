"""Breakwater: unit markings and where the desert has worn it"""
from mkpaint import *
RED, INK, WHT, BLU, OCH = '#8B4034', '#37322E', '#D8CFB9', '#51657A', '#A57F41'


def markings(c):
    st, bd = c.stamp, c.band
    F, B = (0, -1, 0), (0, 1, 0)                     # reading direction for markings on near-level plates
    # prow: red nose band, the unit's number and shield
    bd('prow', 'u', .060, .10, RED, seed=1)
    bd('prow', 'u', .089, .018, RED, seed=2)
    st('prow', .345, .30, number('08', .40), INK, .9, up=B, seed=3)
    st('prow', .36, .715, insignia(.22), RED, .92, up=B, seed=4)
    st('prow', .80, .60, text(11, 6, .050, 2), INK, .85, up=B)
    st('prow', .66, .64, text(12, 4, .045), INK, .85, up=B)
    st('prow', .455, .50, stripes(.50, .10, .10), RED, .85, up=B, seed=5)
    st('prow', .66, .18, text(13, 5, .045, 2), INK, .85, up=B)
    st('jaw', .50, .50, number('08', .24), INK, .85, seed=6)
    # flanks
    st('flank_L', .50, .70, number('08', .34), INK, .9, seed=7)
    st('flank_L', .215, .80, text(14, 6, .046, 2), INK, .85)
    st('flank_L', .80, .55, tally(13, .12), INK, .85, seed=8)
    bd('flank_L', 'u', .955, .045, BLU, seed=9)
    st('flank_R', .215, .25, text(15, 6, .046, 2), WHT, .82)
    st('flank_R', .80, .55, number('8', .20), WHT, .82, seed=10)
    st('applique', .50, .50, insignia(.17), RED, .9, seed=11)
    st('applique', .86, .50, text(16, 5, .038), INK, .85)
    # pods: each bell has its ring colour, a number and servicing text
    for k, n, col in (('FL', '1', RED), ('FR', '2', RED), ('RL', '3', BLU), ('RR', '4', BLU)):
        L = 'bell_' + k
        bd(L, 'u', .955, .052, col, seed=20 + ord(k[0]) + ord(k[1]))
        bd(L, 'u', .905, .014, col, seed=21 + ord(k[0]))
        st(L, .42, .50, number(n, .30), INK, .9, seed=22)
        st(L, .62, .50, text(17 + int(n), 5, .038), INK, .85)
        st(L, .50, .235, text(30 + int(n), 4, .038, 2), INK, .82)
        st(L, .50, .765, tri(.10, .09), RED, .85)
        st(L, .86, .50, stripes(.34, .085, .085), OCH, .85, seed=23)
    st('shoulder_FL', .30, .50, insignia(.145), RED, .92, up=(1, 0, 0), seed=24)
    st('shoulder_FL', .76, .50, number('08', .22), INK, .88, seed=25)
    bd('shoulder_FL', 'u', .955, .050, RED, seed=26)
    st('shoulder_FR', .30, .50, text(40, 5, .044, 2), WHT, .85, up=(-1, 0, 0))
    st('shoulder_FR', .76, .50, number('08', .22), WHT, .88, seed=27)
    bd('shoulder_FR', 'u', .60, .020, WHT, alpha=.85, seed=28)
    st('shoulder_RL', .80, .50, number('3', .18), WHT, .88, seed=29)
    bd('shoulder_RL', 'u', .955, .040, WHT, alpha=.85, seed=30)
    st('shoulder_RR', .80, .50, number('4', .18), INK, .88, seed=31)
    bd('shoulder_RR', 'u', .950, .050, BLU, seed=32)
    # turret
    st('cap', .78, .42, insignia(.22), RED, .92, up=B, seed=33)
    st('cap', .50, .865, number('08', .30), INK, .9, seed=34)
    st('cap', .16, .50, stripes(.48, .09, .09), RED, .85, up=B, seed=35)
    st('cap', .34, .56, text(41, 6, .046, 2), INK, .85, up=B)
    bd('cap', 'u', .972, .050, BLU, seed=36)
    bd('cheek_L', 'u', .42, .075, RED, seed=37)
    bd('cheek_L', 'u', .385, .016, RED, seed=38)
    st('cheek_L', .72, .50, text(42, 4, .042, 2), INK, .85)
    st('cheek_L', .10, .50, stripes(.18, .26, .10), RED, .85, seed=39)
    st('cheek_R', .59, .50, number('08', .22), WHT, .88, seed=40)
    st('cheek_R', .27, .50, text(43, 4, .040, 2), WHT, .82)
    bd('cheek_R', 'u', .955, .030, WHT, alpha=.85, seed=41)
    bd('mantlet', 'u', .90, .060, RED, seed=42)
    st('mantlet', .42, .25, text(44, 3, .040, 2), INK, .85)
    st('jacket', .50, .0834 * 3, text(45, 5, .030), INK, .8)
    st('rwsshield', .30, .50, tri(.07, .065), RED, .85, seed=43)
    # stern
    st('hood', .82, .50, text(46, 7, .050, 2), INK, .85, up=F)
    st('hood', .12, .50, stripes(.60, .085, .10), INK, .75, up=F, seed=44)
    st('tail', .58, .50, number('08', .26), INK, .88, seed=45)
    bd('tail', 'u', .945, .055, RED, seed=46)
    for S, col in (('L', RED), ('R', WHT)):
        bd('fin_' + S, 'u', .90, .10, col, seed=47)
        bd('fin_' + S, 'u', .845, .018, col, seed=48)
        st('fin_' + S, .36, .55, number('08', .16), INK if S == 'L' else WHT, .88, seed=49)
    st('deck', .14, .12, text(47, 3, .036), INK, .85, up=(1, 0, 0))
    st('deck', .30, .84, tri(.12, .11), RED, .85, up=(-1, 0, 0))


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.30, .62, z) * 1.0                                        # bell hems, jaw and belly run through blown sand
    w = np.maximum(w, sst(-3.9, -4.7, y) * (z < 2.1) * .85)            # leading edge
    w = np.maximum(w, sst(3.0, 3.4, x) * sst(2.5, 1.9, z) * .60)       # outer edge of the arm plates
    w = np.maximum(w, (y > 4.0) * .65)                                 # heat and grit round the nozzles
    w = np.maximum(w, (np.abs(y + 2.2) < 1.6) * (x < 1.2) * sst(2.0, 2.3, z) * (z < 2.42) * .45)     # where the crew climbs
    w = np.maximum(w, sst(3.40, 3.62, z) * .35)
    return w


SKIP = ()
