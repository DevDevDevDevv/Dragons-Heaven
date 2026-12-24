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


# ---------------------------------------------------------------- one that passes over
S = {}


def _begin(name, turned):
    S.clear()
    S.update(name=name, last=None, left=[], seen=[], worst=dict(loom=0., storm=0.), turned=turned, at=0., most=0., was=None)


def _look(marks):
    """five times a second: how much of it there is, whether anything jumps, and a picture at each distance"""
    def f():
        k = t.sky()
        now, storm, loom, front = p.R['t'], k.get_storm(), k.get_loom(), k.get_front()
        if S['last']:
            dt = max(abs(front - S['last'][3]), 1.) / 100.                        # by the way it has come, not by the clock: a slow frame is no jump
            for n, a, b in (('storm', storm, S['last'][1]), ('loom', loom, S['last'][2])):
                if abs(a - b) / dt > S['worst'][n]:
                    S['worst'][n] = abs(a - b) / dt
                    S['where_' + n] = front
        S['last'] = (now, storm, loom, front)
        S['most'] = max(S['most'], storm)
        while S['i'] < len(marks) and front <= marks[S['i']]:
            i, S['i'] = S['i'], S['i'] + 1
            fps('%s %d, front %.0f' % (S['name'], i, front))()
            p.shot('%s_%02d' % (S['name'], i))()
        if S['turned'] and front < S['turned']:
            S['turned'] = 0
            g.turn((WIND, 4))()
    return f


def check(ok, what):
    say('%s %s' % ('ok    ' if ok else 'WRONG ', what))


def crosses(name='sx', spot='desert', hour=11, preset=None, deep=1500, far=800, pace=3, face=(0, 5), marks=(650, 250, 70, 10, -40, -120, -260, -700, -1300, -1500, -1700, -2000), then=()):
    """it comes, goes over her and leaves, <pace> times as fast as it does in play; she looks at it as it comes and after it as it goes"""
    end = 4 + (far + deep + 560) / (24. * pace)
    s = [(0.2, lambda: _begin(name, -deep * .5)), (0.25, lambda: S.update(i=0)), (0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour))]
    if preset is not None:
        s.append((0.5, lambda: g.g_preset(preset)))
    s += [(1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, g.turn((FACE + face[0], face[1]))), (3.9, lambda: p.cmd('dh.StormSpeed %s' % pace)), (4, lambda: p.cmd('dh.Storm 1 %s %s' % (far, deep)))]
    s += [(4.2 + .2 * i, _look(marks)) for i in range(int((end - 4.2) / .2))] + list(then)
    s += [(end, lambda: check(S['most'] > .95, 'it was all there: %.2f' % S['most'])),
          (end + .02, lambda: check(t.sky().get_storm() < .02, 'and has gone over: %.2f' % t.sky().get_storm())),
          (end + .04, lambda: check(max(S['worst'].values()) < .5, 'nothing jumps: the storm changes by at most %.2f in 100 m (front %.0f m), the light before it by %.2f (front %.0f m)' % (S['worst']['storm'], S.get('where_storm', 0), S['worst']['loom'], S.get('where_loom', 0)))),
          (end + .06, lambda: say(t.sky().report())), (end + .1, lambda: p.cmd('dh.StormSpeed 25')), (end + 9, lambda: check(t.sky().get_front() > 99999, 'its wall has fallen apart behind her: %s' % t.sky().report())),
          (end + 9.1, lambda: p.cmd('dh.StormSpeed 1')), (end + 9.2, g._back), (end + 9.4, lambda: p.cmd('dh.DaySpeed 1')), (end + 9.6, lambda: say('STORM OVER'))]
    w.go(sorted(s, key=lambda a: a[0]))


def march(kind=5):
    """a mech that walks against the storm is slower than one that walks with it, and both are as fast as ever when it is calm"""
    got = {}

    def go(yaw):
        return lambda: g.turn((yaw, -3))()

    def take(n):
        def f():
            v = p.me().get_velocity()
            got[n] = (v.x ** 2 + v.y ** 2) ** .5
        return f
    s = [(0.3, t.stand('desert')), (1.6, t.stand('desert')), (2, p.board(kind))]
    k = 6.
    for n, yaw, on in (('calm against', FACE, 0), ('calm with', WIND, 0), ('storm against', FACE, 1), ('storm with', WIND, 1)):
        if n == 'storm against':
            s += [(k, lambda: p.cmd('dh.StormSpeed 0')), (k + .1, lambda: p.cmd('dh.Storm 1 -1500 6000')), (k + .9, p.shot('sm_a'))]
            k += 1
        s += [(k, go(yaw)), (k + .3, p.key('W', 3.4)), (k + 3.3, take(n))]
        k += 4.4
    s += [(k, lambda: say('speeds, cm/s: %s' % {a: round(b) for a, b in got.items()})),
          (k + .1, lambda: check(.70 < got['storm against'] / max(got['calm against'], 1.) < .90, 'against the storm it walks at %.0f %% of its speed' % (100 * got['storm against'] / max(got['calm against'], 1.)))),
          (k + .2, lambda: check(.93 < got['storm with'] / max(got['calm with'], 1.) < 1.07, 'with it at %.0f %%' % (100 * got['storm with'] / max(got['calm with'], 1.)))),
          (k + .3, lambda: p.cmd('dh.Storm 0')), (k + .4, lambda: p.cmd('dh.StormSpeed 1')), (k + .6, lambda: say('MARCH OVER'))]
    w.go(s)
