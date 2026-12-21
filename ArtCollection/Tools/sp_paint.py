"""Whimbrel: unit markings and where the desert has worn it"""
from mkpaint import *
RED, INK, WHT, BLU, OCH = '#8B4034', '#37322E', '#D8CFB9', '#51657A', '#A57F41'


def markings(c):
    st, bd = c.stamp, c.band
    F, B = (0, -1, 0), (0, 1, 0)
    # bill: pale tip, number and shield on the cowl
    bd('bill', 'u', .045, .09, WHT, seed=1)
    bd('bill', 'u', .108, .012, WHT, seed=2)
    bd('bill', 'u', .548, .030, WHT, seed=3)
    st('bill', .80, .715, number('23', .20), WHT, .9, up=B, seed=4)
    st('bill', .925, .50, insignia(.13), WHT, .9, up=B, seed=5)
    st('bill', .635, .50, stripes(.16, .050, .05), WHT, .85, up=B, seed=6)
    st('bill', .80, .50, text(51, 5, .026, 2), WHT, .85, up=B)
    st('bill', .215, .50, text(52, 3, .022), WHT, .82, up=B)
    st('jaw', .45, .24, number('23', .13), INK, .88, seed=7)
    st('jaw', .45, .76, number('23', .13), INK, .88, seed=8)
    bd('jaw', 'u', .070, .10, RED, seed=9)
    bd('jaw', 'u', .62, .020, BLU, seed=10)
    # flanks
    st('side_L', .45, .60, number('23', .19), WHT, .9, seed=11)
    st('side_L', .80, .47, text(53, 6, .024, 2), WHT, .85)
    st('side_L', .18, .60, insignia(.10), WHT, .9, seed=12)
    st('side_R', .45, .60, number('23', .19), RED, .9, seed=13)
    st('side_R', .80, .47, text(54, 6, .024, 2), INK, .85)
    st('side_R', .18, .60, tally(9, .07), INK, .85, seed=14)
    bd('side_R', 'v', .975, .040, BLU, seed=15)
    # skates and their legs
    for k, n, ink, col in (('FL', '1', INK, RED), ('FR', '2', INK, RED), ('RL', '3', WHT, WHT), ('RR', '4', WHT, WHT)):
        L = 'skate_' + k
        bd(L, 'u', .205 if k[0] == 'F' else .215, .030, col, seed=20 + int(n))
        bd(L, 'u', .172, .008, col, seed=24 + int(n))
        st(L, .345, .50, number(n, .090), ink, .9, up=B, seed=28)
        for v in (.25, .75):
            st(L, .35, v, text(60 + int(n), 5, .022, 2), ink, .85)
            st(L, .80, v, tri(.050, .046), RED if ink == INK else WHT, .85)
        st(L, .90, .50, stripes(.07, .05, .04), OCH, .85, up=B, seed=29)
        bd('vane_' + k, 'u', .90, .14, WHT if k[0] == 'F' else (BLU if k == 'RL' else RED), seed=30 + int(n))
        bd('knee_' + k, 'u', .93, .06, WHT if k[0] == 'F' else BLU, seed=34 + int(n))
        st('knee_' + k, .42, .50, number(n, .075), WHT if k[0] == 'F' else INK, .88, seed=38)
    # tail ring
    bd('duct', 'u', .885, .095, RED, seed=40)
    bd('duct', 'u', .820, .014, RED, seed=41)
    st('duct', .46, .333, number('23', .26), INK, .9, up=(0, 0, 1), seed=42)
    st('duct', .46, .667, number('23', .26), INK, .9, up=(0, 0, 1), seed=43)
    st('duct', .46, .415, text(70, 4, .030, 2), INK, .85)
    for v in (.25, .75):
        st('duct', .46, v, insignia(.13), RED, .9, up=(0, 0, 1), seed=44)
        st('duct', .065, v + .05, text(71, 5, .020), INK, .85)
    st('duct', .14, .56, tri(.07, .064), RED, .85)
    st('dorsal', .48, .50, insignia(.16), WHT, .92, up=(0, 0, 1), seed=45)
    bd('dorsal', 'u', .93, .10, WHT, seed=46)
    for S, col in (('L', WHT), ('R', RED)):
        bd('rudder_' + S, 'u', .055, .09, col, seed=47)
        bd('rudder_' + S, 'u', .945, .09, col, seed=48)
        st('rudder_' + S, .60, .60, number('23', .13), WHT if S == 'L' else INK, .9, up=(0, 0, 1), seed=49)
        bd('canard_' + S, 'u', .88, .16, RED, seed=50)
    st('trim', .50, .60, stripes(.22, .05, .05), RED, .85, up=B, seed=51)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(.60, .28, z) * 1.0                                         # skates and belly run through blown sand
    w = np.maximum(w, sst(-3.1, -3.95, y) * .95)                       # the bill cuts the wind
    w = np.maximum(w, (z < .75) * sst(-2.2, -2.95, y) * .8)
    w = np.maximum(w, sst(2.55, 2.42, y) * (y > 2.35) * .6)            # front lip of the ring
    w = np.maximum(w, (np.abs(y - .02) < .45) * (x > .40) * (z > .9) * (z < 1.35) * .50)   # where the rider climbs in
    return w


SKIP = ()
