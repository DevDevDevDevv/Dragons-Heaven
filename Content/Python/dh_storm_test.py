"""The storm, looked at from far off, from close by and from inside.
    import dh_storm_test as s; s.comes()          the wall at several distances, against the wind; pictures <name>_<n>
    s.inside('square')                            in the middle of it, four ways round
    s.crosses()                                   it comes, passes and leaves for real, ten times as fast"""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_sky_test as t
import dh_gfx_test as g

say = w.say
WIND = 74.9                                                       # the way it goes; it comes from the other side
FACE = WIND - 180.0


def fps(word):
    return lambda: say('%s: %.1f fps  %s' % (word, 1.0 / max(1e-4, unreal.GameplayStatics.get_world_delta_seconds(p.world())), t.sky().report()))


def comes(name='st', spot='desert', hour=9.5, preset=None, far=(2900, 1700, 900, 420, 140), look=(0, 5), gap=3.6, over=False):
    """look: degrees off the middle of the wall, and up. over: the same, but seen from behind"""
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour))]
    if preset is not None:
        s.append((0.5, lambda: g.g_preset(preset)))
    k = 3.0
    s += [(1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, g.turn((FACE + look[0], look[1])))]
    for i, d in enumerate(far):
        s += [(k, (lambda d: lambda: p.cmd('dh.Storm 1 %s' % d))(d)), (k + gap - .7, fps('%s %d' % (name, d))), (k + gap - .6, p.shot('%s_%d' % (name, i)))]
        k += gap
    w.go(s + [(k, lambda: p.cmd('dh.Storm 0')), (k + .1, g._back), (k + .5, lambda: say('STORM OVER'))])


def inside(name='si', spot='square', hour=11, preset=None, looks=((0, 2), (90, 2), (180, 4), (270, -8)), gap=2.6, deep=-1500):
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour)), (0.6, lambda: p.cmd('dh.Storm 1 %s' % deep))]
    if preset is not None:
        s.append((0.5, lambda: g.g_preset(preset)))
    k = 4.5
    s += [(1, t.stand(spot)), (2.5, t.stand(spot))]
    for i, a in enumerate(looks):
        s += [(k, g.turn(a)), (k + gap - .7, fps('%s %d' % (name, i))), (k + gap - .6, p.shot('%s_%d' % (name, i)))]
        k += gap
    w.go(s + [(k, lambda: p.cmd('dh.Storm 0')), (k + .1, g._back), (k + .5, lambda: say('STORM OVER'))])
