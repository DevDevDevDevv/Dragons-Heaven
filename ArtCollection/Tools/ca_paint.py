"""Castellan: sand coat over an older olive one, plates from other machines, command markings. Machine 1 of the keep.
Paint classes keep their names but not their colours here: ivory = sandy beige, cream = weathered off-white, blue = dusty grey,
green = faded olive, red = muted red-brown"""
from mkpaint import *
from mx_paint import camo
import palette
PALETTE = dict(palette.PALETTE,
               ivory=('#B39B70', .68, 0.), cream=('#BDB195', .66, 0.), green=('#6B6B4F', .68, 0.), blue=('#7D786B', .68, 0.), red=('#784534', .68, 0.),
               inner=('#625A4C', .76, .1), frame=('#524E48', .56, .55), steel=('#6F6A60', .50, .80), hosered=('#66402F', .78, 0.))


def sheltered(P):
    """the cabin is swept out and has a door: little sand in it, more on the floor by the sill"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    cab = (x < .575) * (y > -1.24) * (y < .55) * (z > 7.03) * (z < 9.05)
    roof = (x < .60) * (y <= -.95) * (y > -2.5) * (z > 8.62) * (z < 9.02)
    near = sst(.0, -1.2, y) * sst(7.25, 7.10, z)
    return np.where(cab, .10 + .45 * near, np.where(roof, .15, 1.))


LOOK = dict(open=sheltered, dust='#B79E74', mud='#8A744F', grime='#4A3D2D', rust='#7A4A2B', primer='#6B4433', chip='#57524A', sand=.85, chips=.075, veil=.15)
RED, INK, WHT, OCH, OLV = '#873F2E', '#332E29', '#DDD5C0', '#A97F3C', '#62644A'


def coat(c):
    # broad brown and olive strokes over the sand, heavier high up, where the machine stands against rock
    hi = lambda P: .55 + .45 * sst(2.5, 7.5, P[:, 2])
    camo(c, '#80664A', on=('ivory',), f=.46, thr=.11, soft=.030, alpha=.84, seed=11, squash=(1., 1., 1.5), where=hi)
    camo(c, '#68694C', on=('ivory',), f=.52, thr=.24, soft=.028, alpha=.80, seed=12, squash=(1., 1., 1.4), where=hi)
    camo(c, '#97886A', on=('cream',), f=.60, thr=.17, soft=.04, alpha=.66, seed=13)
    camo(c, '#8E805E', on=('green',), f=.75, thr=.25, soft=.045, alpha=.55, seed=14)
    camo(c, '#6C695F', on=('blue',), f=.80, thr=.18, soft=.05, alpha=.55, seed=15)


def markings(c):
    st, bd = c.stamp, c.band
    F, B = (0, -1, 0), (0, 1, 0)                                  # reading direction on near-level plates
    # feet and shins: height bands low down, unit number on the left shin
    for i, S in enumerate('LR'):
        bd('toei' + S, 'u', .93, .045, OCH, seed=1 + i, alpha=.85)
        bd('toeo' + S, 'u', .93, .045, OCH, seed=3 + i, alpha=.85)
        st('instep' + S, .30, .50, text(1 + i, 5, .046, 2), INK, .82, up=B)
        st('heel' + S, .55, .30, text(3 + i, 4, .050), INK if S == 'L' else WHT, .80)
        bd('heel' + S, 'u', .92, .055, WHT, alpha=.78, seed=5 + i)
        st('greave' + S, .80, .50, text(5 + i, 6, .048, 2), INK, .84)
        st('calfo' + S, .30, .50, text(7 + i, 5, .046, 2), WHT if S == 'L' else INK, .82)
        st('calfi' + S, .30, .50, text(9 + i, 4, .046), INK, .80)
        st('cheek' + S, .50, .50, text(11 + i, 4, .040), WHT if S == 'L' else INK, .82)
        st('tail' + S, .80, .30, text(13 + i, 5, .042, 2), INK, .82)
        bd('tail' + S, 'u', .93, .040, WHT if S == 'L' else RED, alpha=.8, seed=7 + i)
    st('greaveL', .35, .50, number('01', .42), RED, .90, seed=9)
    st('greaveR', .35, .50, stripes(.50, .17, .14), RED, .85, seed=10)
    bd('greaveL', 'u', .955, .060, RED, seed=11)
    bd('greaveR', 'u', .955, .060, RED, seed=12)
    st('kneeL', .55, .50, number('1', .24), WHT, .88, seed=13)
    st('kneeR', .55, .50, tri(.17, .15), RED, .90, seed=14)
    st('cuisseL', .78, .30, text(15, 6, .046, 2), INK, .84)
    st('cuisseR', .74, .50, number('01', .28), INK, .86, seed=15)
    # hips
    st('tassetL', .30, .50, insignia(.17), RED, .90, seed=16)
    st('tassetR', .62, .40, number('7', .26), WHT, .86, seed=17)
    st('tassetbL', .55, .50, text(16, 5, .040, 2), INK, .84)
    st('tassetbR', .50, .50, stripes(.20, .08, .08), RED, .85, seed=18)
    st('fork', .45, .50, insignia(.12), WHT, .86, seed=19)
    st('skirtL', .28, .50, number('01', .24), WHT, .86, seed=20)
    st('skirtR', .80, .50, text(17, 6, .050, 2), INK, .84)
    bd('skirtL', 'u', .93, .050, WHT, alpha=.8, seed=21)
    bd('skirtR', 'u', .93, .050, RED, seed=22)
    st('belt', .50, .30, text(18, 5, .036), INK, .82)
    st('beltrear', .50, .75, text(19, 5, .040), INK, .82)
    # chest: the command number on the right breast, warnings round the hatch
    st('breastR', .66, .55, number('1', .30), INK, .90, seed=23)
    st('breastR', .84, .40, text(20, 6, .042, 2), INK, .84)
    st('breastL', .20, .55, text(21, 5, .042, 2), INK, .84)
    st('breastlowR', .55, .35, tally(23, .14), INK, .86, seed=24)
    st('breastlowL', .55, .35, text(22, 6, .044, 2), WHT, .82)
    bd('breastlowR', 'u', .06, .045, RED, seed=25)
    bd('breastlowL', 'u', .06, .045, WHT, alpha=.8, seed=26)
    st('flankL', .45, .50, number('01', .26), INK, .84, seed=27)
    st('flankR', .45, .50, text(23, 6, .046, 2), INK, .82)
    st('scapL', .40, .50, text(24, 6, .046, 2), INK, .84)
    st('scapR', .40, .50, insignia(.17), INK, .82, seed=28)
    st('deckL', .55, .30, number('01', .30), INK, .86, up=B, seed=29)
    st('deckR', .55, .70, tri(.20, .18), RED, .88, up=B, seed=30)
    st('neckdeck', .70, .50, text(25, 7, .034), INK, .84, up=B)
    st('collar', .60, .50, text(26, 5, .036), WHT, .84)
    st('hatchup', .82, .24, text(27, 4, .036, 2), INK, .84)
    st('hatchup', .50, .20, tri(.11, .10), RED, .88, seed=31)
    bd('hatchup', 'u', .965, .034, OCH, seed=32)
    st('hatchlo', .45, .30, stripes(.34, .08, .09), OCH, .88, seed=33)
    st('hatchlo', .45, .75, text(28, 5, .036), INK, .84)
    for k in range(3):
        st(f'belly{k}', .50, .32, text(29 + k, 4, .032), INK, .80)
    # helmet
    st('skull', .62, .50, number('1', .17), INK, .86, seed=34)
    st('brow', .45, .30, text(32, 5, .028), WHT, .86)
    st('brow', .45, .72, tri(.09, .08), OCH, .90, seed=35)
    bd('brow', 'u', .93, .026, WHT, alpha=.82, seed=36)
    st('chin', .30, .50, text(33, 4, .024), INK, .84)
    st('tailguard', .30, .50, text(34, 5, .034), INK, .84)
    bd('bladeL', 'u', .82, .10, RED, seed=37)
    bd('bladeR', 'u', .80, .08, WHT, alpha=.85, seed=38)
    # shoulders: insignia on the fin, bars of rank on the square plate, the dome in broad bands
    st('fin', .62, .40, insignia(.15), WHT, .92, seed=39)
    bd('fin', 'u', .93, .050, WHT, alpha=.85, seed=40)
    st('pauldL', .62, .50, number('01', .42), INK, .90, seed=41)
    st('pauldL', .25, .30, text(35, 6, .046, 2), INK, .84)
    bd('pauldL', 'u', .955, .055, RED, seed=42)
    st('pauldlowL', .55, .50, stripes(.46, .13, .13), WHT, .84, seed=43)
    st('pauldR', .42, .50, insignia(.30), RED, .90, seed=44)
    st('pauldR', .84, .30, text(36, 6, .046, 2), INK, .84)
    bd('pauldR', 'u', .64, .070, WHT, alpha=.86, seed=45)
    bd('pauldR', 'u', .945, .045, RED, seed=46)
    st('pauldlowR', .50, .30, text(37, 5, .046, 2), INK, .84)
    st('uarmL', .60, .50, text(38, 4, .040, 2), INK, .82)
    st('uarmR', .60, .50, text(39, 4, .040, 2), INK, .82)
    st('gauntL', .72, .60, number('1', .30), INK, .88, seed=47)
    bd('gauntL', 'u', .94, .050, RED, seed=48)
    st('gauntR', .72, .60, tri(.18, .16), RED, .88, seed=49)
    bd('gauntR', 'u', .94, .050, WHT, alpha=.85, seed=50)
    st('gauntR', .20, .50, text(40, 5, .042, 2), INK, .84)
    # shield: the keep
    st('shield', .28, .50, number('01', .40), WHT, .90, seed=51)
    st('shield', .80, .50, stripes(.60, .16, .15), OCH, .86, seed=52)
    st('shield', .62, .24, tally(12, .12), WHT, .84, seed=53)
    st('boss', .50, .50, tri(.12, .11), WHT, .90, seed=54)
    # pack
    st('pack', .20, .30, number('01', .30), INK, .86, seed=55)
    st('pack', .80, .60, text(41, 7, .046, 2), INK, .84)
    st('pack', .16, .72, tri(.17, .15), RED, .88, seed=56)
    st('packtop', .55, .50, text(42, 6, .042, 2), INK, .82, up=F)
    for i, S in enumerate('LR'):
        bd('petal' + S, 'u', .90, .040, RED if S == 'L' else OCH, seed=57 + i)
        st('petal' + S, .45, .50, text(43 + i, 4, .036), INK, .82)
        bd('vane' + S, 'u', .90, .10, WHT if S == 'R' else RED, alpha=.86, seed=59 + i)
        st('vane' + S, .30, .50, number('1' if S == 'L' else '2', .20), INK if S == 'L' else WHT, .86, seed=61 + i)
        # each gun has its own number and ring colour, for the loaders
        st('saddle' + S, .40, .20, number('1' if S == 'L' else '2', .24), INK if S == 'L' else WHT, .88, seed=63 + i)
        st('saddle' + S, .75, .50, text(45 + i, 6, .036, 2), INK if S == 'L' else WHT, .84, up=F)
        st('drum' + S, .50, .24, stripes(.18, .07, .08), OCH, .88, seed=65 + i)
        st('drum' + S, .50, .70, text(47 + i, 4, .038, 2), WHT if S == 'L' else INK, .84)
        bd('jacket' + S, 'u', .92, .085, RED if S == 'L' else OLV, seed=67 + i)
        bd('jacket' + S, 'u', .84, .030, RED if S == 'L' else OLV, seed=69 + i)


def wear(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = sst(1.7, .30, z) * 1.0                                          # the feet wade in sand and gravel
    w = np.maximum(w, sst(3.2, 1.4, z) * .55)                           # hems of the greaves
    w = np.maximum(w, (x > 2.2) * (z < 6.6) * .45)                      # forearms, hands and the shield
    w = np.maximum(w, (P[:, 0] > 2.7) * (z < 7.0) * .62)
    w = np.maximum(w, (x > 1.75) * (z > 7.7) * (z < 9.6) * .34)         # shoulders take the knocks
    w = np.maximum(w, (y > 1.2) * (z < 7.7) * (z > 6.4) * .55)          # soot over the thrusters
    w = np.maximum(w, (x < .8) * (y < -.7) * (z > 6.7) * (z < 7.6) * .42)      # boots at the door
    w = np.maximum(w, (y < -1.6) * (z > 10.4) * .55)                    # the guns, towards the muzzle
    w = np.where((x < .75) * (z > 9.2) * (z < 10.8) * (y < .9) * (y > -1.0), np.minimum(w, .05) - .15, w)      # the helmet is looked after
    return w


SKIP = ('glass',)
