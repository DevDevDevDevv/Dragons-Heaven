"""Tollkeeper paint job: markings, wear map, texture export.   python tk_paint.py <size> [outdir]"""
import os, sys, pickle, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
from mkpaint import *
from palette import PALETTE, MATS
from tk_model import make

RED, INK, WHT, BLU, OCH = '#8B4034', '#37322E', '#D8CFB9', '#51657A', '#A57F41'


def markings(c):
    st, bd = c.stamp, c.band
    # ---- left pauldron: the toll-house shield
    st('paulL', .475, .54, insignia(.47), RED, .95, seed=1)
    st('paulL', .680, .56, number('17', .25), INK, .92, seed=2)
    st('paulL', .770, .52, tally(27, .125), INK, .85, seed=3)
    st('paulL', .40, .80, text(11, 6, .052, 2), INK, .85)
    bd('paulL', 'u', .955, .055, RED, seed=4)
    bd('paulL', 'u', .930, .014, RED, seed=5)
    st('paulL2', .80, .34, text(12, 5, .05), WHT, .85)
    st('paulL2', .22, .34, stripes(.42, .085, .10), WHT, .80, seed=6)
    st('paulR', .51, .54, insignia(.185), WHT, .88, seed=7)
    st('paulR', .735, .50, number('17', .15), WHT, .88, seed=8)
    # ---- cowl
    bd('cowl', 'u', .4585, .050, BLU, seed=9)
    bd('cowl', 'u', .4445, .014, BLU, seed=10)
    st('cowl', .235, .168, number('17', .34), INK, .88, seed=11)
    st('cowl', .315, .755, insignia(.25), RED, .90, seed=12)
    st('cowl', .205, .745, text(13, 7, .05, 3), INK, .85)
    st('cowl', .600, .375, text(14, 4, .045), INK, .85)
    for v in (.44, .56):
        st('cowl', .515, v, tri(.11, .10), RED, .9)
    st('cowl', .56, .80, number('3', .16), RED, .85, seed=41)
    st('cowl', .36, .30, text(31, 5, .042, 2), INK, .8)
    st('mantle', .64, .24, text(15, 6, .050, 2), INK, .85)
    st('mantle', .76, .62, number('3', .20), RED, .9, seed=13)
    st('mantle', .42, .80, stripes(.30, .07, .075), INK, .75)
    st('brow', .50, .905, text(16, 5, .045), WHT, .85)
    st('brow', .52, .105, stripes(.26, .12, .10, -45), WHT, .82, seed=14)
    # ---- chest
    bd('brL', 'u', .345, .022, WHT, alpha=.85, seed=15)
    st('brL', .47, .20, text(17, 5, .045, 2), WHT, .82)
    st('brL', .80, .60, tri(.09, .08), WHT, .8)
    bd('brR', 'u', .20, .022, WHT, alpha=.85, seed=16)
    st('brR', .56, .74, text(18, 4, .045, 2), WHT, .82)
    # ---- mask: three strokes under the turret, ringed beak
    st('crown', .78, .80, union(rect(.034, .27).at(-.062, -.01), rect(.034, .21).at(0, .01), rect(.034, .15).at(.062, .03)), RED, .92, seed=17)
    bd('crown', 'u', .935, .030, RED, seed=18)
    bd('beak', 'u', .800, .060, RED, seed=19)
    bd('beak', 'u', .752, .014, RED, seed=20)
    st('cheek', .80, .5, disc(.016), INK, .8)
    # ---- arms
    st('uaL', .30, .50, text(19, 4, .038), WHT, .85)
    bd('uaL', 'u', .80, .030, WHT, alpha=.85, seed=21)
    st('uaR', .20, .42, text(20, 4, .038), INK, .85)
    bd('uaR', 'u', .86, .060, RED, seed=22)
    bd('vambL', 'u', .880, .085, BLU, seed=23)
    bd('vambL', 'u', .925, .016, BLU, seed=24)
    st('vambL', .70, .735, text(21, 6, .046, 2), INK, .85)
    st('vambL', .30, .83, number('17', .15), INK, .88, seed=25)
    st('vambL2', .56, .50, tally(9, .115), INK, .85, seed=26)
    st('gaitR', .72, .50, stripes(.34, .085, .085), RED, .88, seed=27)
    st('guardR', .34, .50, text(22, 4, .042), WHT, .8)
    st('handback', .26, .50, insignia(.055), RED, .9, obj='Hand_L', wobble=.0015)
    st('handback', .26, .50, number('17', .045), INK, .9, obj='Hand_R', wobble=.0015)
    # ---- hips and legs
    st('tasset', .60, .50, insignia(.150), RED, .92, seed=28)
    st('tasset', .83, .50, stripes(.40, .07, .085), INK, .78, seed=29)
    st('skirtL', .875, .50, stripes(.62, .12, .13), RED, .88, seed=30)
    st('skirtL', .235, .50, text(23, 7, .050, 2), INK, .85)
    st('skirtL', .44, .62, number('17', .19), INK, .88, seed=31)
    st('skirtR', .62, .50, number('17', .26), WHT, .86, seed=32)
    st('skirtR', .42, .72, text(24, 5, .046, 2), WHT, .8)
    bd('thighpl', 'u', .58, .024, WHT, alpha=.85, seed=33)
    st('thighpl', .50, .74, text(25, 4, .036, 2), WHT, .82)
    st('kneecap', .22, .50, tri(.10, .09), INK, .8, obj='Shin_L')
    st('kneecap', .22, .50, tri(.10, .09), WHT, .8, obj='Shin_R')
    bd('bellL', 'u', .915, .075, RED, seed=34)
    bd('bellL', 'u', .845, .015, RED, seed=35)
    st('bellL', .400, .490, number('17', .17), INK, .88, seed=36)
    st('bellL', .38, .245, text(26, 6, .046, 3), INK, .85)
    bd('greaveL', 'u', .060, .030, BLU, seed=42)
    st('shinplL', .56, .50, text(27, 4, .042), INK, .85)
    st('greaveR1', .22, .50, text(28, 5, .042), INK, .85)
    bd('bellR', 'u', .930, .075, RED, seed=37)
    st('bellR', .420, .80, number('17', .20), INK, .88, seed=38)
    st('bellR', .400, .37, text(29, 6, .046, 2), INK, .85)
    st('bellR', .80, .26, stripes(.42, .085, .095), OCH, .85, seed=39)
    for i in range(len(c.tags.get('scute', []))):
        st('scute', .34, .24, number(str(i + 1), .060), INK, .85, which=i, wobble=.0015)
    for i in range(len(c.tags.get('tailsc', []))):
        st('tailsc', .42, .26, number(str(i + 1), .065), INK, .85, which=i, wobble=.0015)
    st('spade', .80, .50, stripes(.60, .10, .105), RED, .88, seed=40)
    bd('heel', 'u', .84, .035, RED, alpha=.85)
    bd('toe_2', 'u', .80, .030, RED, alpha=.85)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.35, .25, z) * 1.0                                   # feet and bell hems
    w = np.maximum(w, sst(3.95, 3.5, z) * (x > 2.15) * .95)        # hands
    w = np.maximum(w, sst(3.10, 3.45, x) * .55)                    # shoulder flanks
    w = np.maximum(w, sst(6.2, 5.3, z) * (y < -2.0) * .8)          # beak tip
    w = np.maximum(w, (P[:, 0] > 2.2) * sst(5.4, 4.4, z) * .65)    # the ramming arm
    w = np.maximum(w, (y > 1.9) * sst(2.6, 1.3, z) * 1.0)          # spade
    w = np.maximum(w, sst(8.3, 8.9, z) * .35)                      # top of the cowl
    return w


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(W, 'tex')
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    m = make()
    lay = pickle.load(open(os.path.join(W, 'layout.pkl'), 'rb'))['layout']
    print('model', round(time.time() - t0), 's', flush=True)
    for k in 'AB':
        c = Canvas(W, k, m, lay, size)
        if c.tags:
            markings(c)
            print('missed', sorted(c.missed))
        c.detail(rivets=(k == 'A'), dashes=1.0 if k == 'A' else .4, skip=('claw', 'tip', 'ph', 'nasal', 'nasal2'))
        c.composite(PALETTE, MATS, wear)
        n = c.object_normals()
        t = time.time()
        m1 = c.mask
        save_png(f'{out}/TK_{k}_base.png', np.rint(fill(c.base, m1)).astype(np.uint8))
        save_png(f'{out}/TK_{k}_orm.png', np.rint(fill(c.orm, m1)).astype(np.uint8))
        save_png(f'{out}/TK_{k}_objn.png', np.rint((fill(n, m1) * .5 + .5).clip(0, 1) * 65535).astype(np.uint16), 2)
        save_png(f'{out}/TK_{k}_height.png', np.rint(((fill(c.h, m1) + .004) / .012).clip(0, 1) * 65535).astype(np.uint16), 2)
        if c.emi.any():
            save_png(f'{out}/TK_{k}_emit.png', c.emi)
        print(f'SAVE {k} {time.time() - t:.0f}s', flush=True)
        del c, n
    print('total', round(time.time() - t0), 's')


if __name__ == '__main__':
    main()
