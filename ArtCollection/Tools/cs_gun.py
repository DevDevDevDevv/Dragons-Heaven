"""Courser's carbine: a long recoiling autocannon in a wrist gimbal, fed from a flat pan drum on its back"""
from cs_common import *

at = lambda z, y=0., x=0.: frame(gp(z, y, x), GA, GM[:3, 0])      # Z along the bore, X towards the hull


def build(m):
    side = GM[:3, 0]
    up = GM[:3, 1]
    # receiver: a waisted casting with trunnions, breech cover, butt with its buffer
    g = solid(Loft([gp(-1.12, -.02), gp(-.92, -.01), gp(-.30, .0), gp(.40, .0), gp(.92, .0), gp(1.08, .0)], [(.13, .15), (.165, .20), (.175, .215), (.165, .19), (.15, .165), (.12, .13)], 3.4, x=side), 16, 20, .03, 'frame')
    for e in (-1, 1):
        F = frame(gp(0, 0, e * .165), side * e, up)
        g.add(lathe([(.15, -.03), (.15, .03), (.115, .05), (.10, .05), (.095, .085), (.0, .085)], 22, F, 'bronze'))
        g.add(bolt_ring(F @ T(0, 0, .03), .132, 8, .010))
    for z in (-.78, -.55, .28, .50, .72):
        g.add(solid(Loft([gp(z - .03), gp(z + .03)], [(.185, .222)] * 2, 3.4, x=side), 2, 22, .010, 'steel'))
    g.add(box(.05, .24, .56, .012, at(-.36, .02, -.185), 'steel'))    # ejection port with its deflector
    g.add(box(.02, .15, .40, .006, at(-.36, .02, -.212), 'dark'))
    g.add(prism([(0, 0), (.16, 0), (.10, .10)], .22, .008, at(-.12, -.09, -.20) @ R('Y', -90), 'frame'))
    m.put('Weapons.Carbine_Receiver', g, 'gun')
    g = lathe([(.07, -1.16), (.105, -1.20), (.105, -1.62), (.085, -1.66), (.085, -1.70, 'chrome'), (.06, -1.70, 'chrome'), (.06, -1.86, 'chrome'), (.10, -1.88), (.10, -1.94), (.0, -1.94)], 20, at(0), 'frame')
    for k in range(6):
        g.add(ring(.10, .118, -1.58 + .062 * k, -1.555 + .062 * k, .004, 20, at(0), 'steel'))
    B = Arch([gp(-1.96, .22), gp(-2.03, .08), gp(-2.04, -.14), gp(-1.98, -.34)], side, [.08, .115, .115, .07], [.02, .05, .05, .02], n=2.4, out=-GA)
    g.add(shell(B, .035, .08, .3, bead=.026, mat='rubber', mat_in='rubber'))
    for y in (-.13, .13):
        g.add(tube([gp(-1.05, y), gp(-1.5, y * 1.15), gp(-1.95, y * 1.1)], .022, 8, 'steel', smooth=False))
    m.put('Weapons.Carbine_Butt', g, 'gun')
    # pan drum: turned disc with pressed ribs, hub lock, carrying handle, feed throat
    D = frame(gp(-.12, .27), up, GA)
    g = lathe([(0, -.03), (.12, -.05), (.12, .0), (.40, .0), (.445, .02), (.46, .05), (.46, .20), (.445, .235), (.40, .25), (.16, .27), (.15, .30, 'bronze'), (.09, .32, 'bronze'), (.075, .30, 'dark'), (0, .30, 'dark')], 40, D, 'cream')
    for k in range(16):
        q = D @ R('Z', 22.5 * k)
        g.add(box(.20, .030, .022, .008, q @ T(.29, 0, .256), 'cream'))
        g.add(box(.020, .038, .13, .006, q @ T(.462, 0, .125), 'steel'))
    g.add(ring(.40, .425, .245, .268, .006, 40, D, 'red'))
    g.add(tube(xf(D, [(-.17, 0, .28), (-.17, 0, .36), (.17, 0, .36), (.17, 0, .28)]), .014, 8, 'steel', smooth=False))
    m.put('Weapons.Carbine_Drum', g, 'gun')
    # shroud: a perforated jacket over the barrel, gas tube beneath
    S_ = Loft([gp(1.02), gp(1.20), gp(2.20), gp(2.62), gp(2.70)], [(.145, .155), (.150, .160), (.135, .145), (.125, .130), (.118, .122)], 2.5, x=side, y=up, phase=.25)
    f = [feat('hole', u, v, .19, .070, .034, lip=.010) for v in (.10, .25, .40, .60, .75, .90) for u in ((.20, .42, .64, .84) if v in (.10, .40, .60, .90) else (.31, .53, .74))]
    g = shell(S_, .018, .075, 0, closed=True, bead=.016, mat='green', label='shroud', feats=f)
    for z in (1.10, 2.66):
        g.add(ring(.10, .172, z - .035, z + .035, .008, 24, at(0), 'frame'))
    g.add(tube([gp(.90, -.20), gp(1.2, -.215), gp(2.6, -.20), gp(2.75, -.12)], .032, 10, 'steel', collars=[0, .4, .75]))
    m.put('Weapons.Carbine_Shroud_Armor', g, 'gun')
    # barrel: stepped tube and a big slotted brake, slides back when it fires
    g = lathe([(.0, .70), (.085, .70), (.085, 1.5), (.074, 1.6), (.074, 2.9), (.066, 3.0), (.060, 3.66), (.075, 3.70), (.075, 3.76)], 22, at(0), 'steel')
    for k in range(9):
        g.add(ring(.070, .092, 2.86 + .040 * k, 2.880 + .040 * k, .003, 20, at(0), 'frame'))
    P = [(.050, 3.74), (.098, 3.76), (.110, 3.80)]
    for k in range(4):
        z = 3.86 + .125 * k
        P += [(.112, z), (.112, z + .045), (.080, z + .058), (.080, z + .092), (.112, z + .105)]
    P += [(.108, MUZ - .03), (.095, MUZ), (.045, MUZ), (.042, MUZ - .35, 'dark'), (0, MUZ - .35, 'dark')]
    g.add(lathe(P, 24, at(0), 'frame'))
    g.add(prism([(0, 0), (.16, 0), (.05, .10), (0, .10)], .020, .004, at(3.70, .070) @ R('Y', -90) @ T(0, 0, -.010), 'steel'))
    m.put('Weapons.Carbine_Barrel', g, 'gun_recoil')
    # sight: long telescope on the hull side with a cable home
    F = at(.20, .30, .27)
    g = lathe([(.03, -.52), (.052, -.50), (.052, -.36), (.040, -.33), (.040, .10), (.062, .16), (.066, .44), (.056, .45), (.050, .38, 'lens'), (0, .39, 'lens')], 18, F, 'frame')
    for z in (-.20, .06):
        g.add(ring(.038, .060, z - .02, z + .02, .004, 18, F, 'bronze'))
        g.add(beam(xf(F, (0, 0, z)), gp(.20 + z, .13, .12), (.026, .030), x=GA, nu=2, nv=8, cap=.005))
    g.add(tube([xf(F, (0, 0, -.52)), gp(-.62, .30, .30), gp(-.86, .16, .26), gp(-.92, .06, .16)], .018, 7, 'hosered', rib=.022))
    m.put('Weapons.Carbine_Sight', g, 'gun')
