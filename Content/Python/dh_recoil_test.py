"""How each gun throws her arms, how it flashes and what flies out of it: from the side, at a fifth of the speed.
    import dh_recoil_test as r; r.kick()      pictures Saved/Pics/kick_<gun>_0..5"""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_arsenal_test as a

GUNS = ['SignalPistol', 'Courier', 'Marshal', 'Dromedary', 'DustGun', 'Sweeper', 'Longreach', 'Levy']


def slow(x):
    return lambda: unreal.GameplayStatics.set_global_time_dilation(p.world(), x)


def kick(names=GUNS):
    s, t = [], .4
    for n in names:
        s += [(t, lambda n=n: a.ar().grant(n)), (t + .15, a.draw(n)), (t + 1.6, p.key('RightMouseButton', 4.6)), (t + 2.2, p.view(yaw=96, dist=270, high=12, up=38, fov=46)), (t + 2.55, slow(.2)),
              (t + 2.7, p.pic('kick_%s_0' % n)), (t + 2.9, p.key('LeftMouseButton', .25))]
        s += [(t + 3.0 + i * .22, p.pic('kick_%s_%d' % (n, i + 1))) for i in range(6)]
        s += [(t + 4.6, slow(1)), (t + 4.8, p.view_off)]
        t += 6.4
    w.go(s + [(t, slow(1))])


kick.long = 90
