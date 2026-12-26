"""The engines in play: every machine stands, boosts and drives, by day and at night, near and far, always the same course, so that two builds can be laid side by side.
    import dh_engine_test as e; e.mechs('old')      e.cars('old')      e.ship('old')      e.fixed('Castellan')      e.report()
Pictures: Saved/Pics/en_<tag>_<machine>_<d|n>_<what>.png. fixed() holds the engines at one thrust while the machine stands, for tuning Data/engines.json without a build."""
import unreal
import dh_play as p
from dh_watch_test import say, go

NAMES = ('Carillon', 'Courser', 'Thresher', 'Theodolite', 'Castellan', 'Tollkeeper')
AT = (0, -40000, 700)
H = {}
# what, yaw, distance, height of the eye, field of view, up: 0 is from straight behind; shares of the machine's height
SEEN = dict(back=(20, 2.6, .25, 42, .05), low=(-38, 2.0, -.30, 46, -.12), near=(-12, 1.25, .22, 40, .15), far=(30, 8., .6, 42, 0.), top=(-28, 1.7, .55, 44, .38))


def engines(a=None):
    a = a or p.me()
    c = getattr(unreal, 'DHEngineComponent', None)
    q = a.get_components_by_class(c) if c and a else []
    return q[0] if q else None


def told(what):
    def f():
        e = engines()
        p.LOG.append('%s: %s' % (what, e.report() if e else 'no engines'))
    return f


def hold(x):
    def f():
        e = engines()
        if e:
            e.set_editor_property('Hold', x)
    return f


def tall():
    a = p.me()
    return a.get_actor_bounds(False)[1].z * 2 if not isinstance(a, unreal.DHMech) else a.capsule_component.get_scaled_capsule_half_height() * 2


def eye(what, size=None):
    def f():
        y, d, h, fov, up = SEEN[what]
        t = size or tall()
        p.view(yaw=y, dist=d * t, high=h * t, fov=fov, up=up * t)()
    return f


def pic(tag, name, hour, what):
    return p.pic('en_%s_%s_%s_%s' % (tag, name, 'd' if 6 < hour < 18 else 'n', what), 1290, 600)


def there(at=AT, yaw=0):
    def f():
        p.me().set_actor_location(unreal.Vector(*at), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-3, yaw=yaw))
    return f


def clock(h):
    return [(0, lambda: p.cmd('dh.DaySpeed 0')), (.1, lambda: p.cmd('dh.StormSpeed 0')), (.2, lambda: p.cmd('dh.Hour %s' % h))]


def course(tag, name, hour, t, size=None, key='W+LeftShift'):
    """it stands, then it drives hard for three and a half seconds and is looked at all the while"""
    s = [(t, eye('near', size)), (t + .5, pic(tag, name, hour, 'idle')), (t + .8, p.key(key, 4.2)), (t + .9, eye('back', size)), (t + 1.8, pic(tag, name, hour, 'back')), (t + 1.8, told(name))]
    for i, w in enumerate(('low', 'near', 'far')):
        s += [(t + 2.2 + i * .8, eye(w, size)), (t + 2.6 + i * .8, pic(tag, name, hour, w))]
    return s + [(t + 5.2, p.view_off)], t + 5.4


def mechs(tag='new', which=range(6), hours=(11, 22)):
    s, t = clock(hours[0]), 2.5
    for i in which:
        s += [(t, p.on_foot), (t + 1.0, there()), (t + 2.0, p.board(i)), (t + 5.5, there())]
        t += 7.5
        for h in hours:
            s += [(t, lambda h=h: p.cmd('dh.Hour %s' % h)), (t + .1, there())]
            q, t = course(tag, NAMES[i], h, t + 1.6)
            s += q
        s += [(t, lambda: p.cmd('dh.Hour %s' % hours[0]))]
    go(s + [(t, lambda: say('over'))])
mechs.long = 330


def cars(tag='new', hours=(11, 22)):
    s, t = clock(hours[0]), 2.5
    for k, name, size in ((1, 'Whimbrel', 330), (0, 'Breakwater', 620)):
        def bring(k=k):
            p.bench().set_ai(False)
            H['v'] = p.bench().spawn_vehicle(k)
            H['v'].board(p.pc())

        def start():
            H['v'].set_actor_location(unreal.Vector(*AT), False, True)
            H['v'].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0), True)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))
        s += [(t, p.on_foot), (t + 1, there()), (t + 2.2, bring), (t + 4.2, start)]
        t += 6.5
        for h in hours:
            s += [(t, lambda h=h: p.cmd('dh.Hour %s' % h)), (t + .1, start)]
            q, t = course(tag, name, h, t + 1.8, size)
            s += q
        s += [(t, lambda: p.cmd('dh.Hour %s' % hours[0]))]
    go(s + [(t, lambda: say('over'))])
cars.long = 90


def out(at, look, fov):
    """an eye that hangs on the airship, metres along, across and up in its own axes"""
    def f():
        s = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHAirship)[0]
        t = s.get_actor_transform()
        a, b = (unreal.MathLibrary.transform_location(t, unreal.Vector(*[q * 100 for q in v])) for v in (at, look))
        p.view()()
        c = p.R['eye']
        p.R['follow'] = None
        c.camera_component.set_editor_property('field_of_view', fov)
        c.set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, b), False, True)
    return f


def ship(tag='new', hours=(11, 22), extra=()):
    s, t = clock(hours[0]) + [(.4, lambda: p.cmd('dh.Ship come'))], 6.0
    for h in hours:
        s += [(t, lambda h=h: p.cmd('dh.Hour %s' % h))]
        t += 1.5
        for n, at, look, fov in (('tail', (-290, 120, 62), (-130, 0, 30), 50), ('pipes', (-205, 92, 38), (-135, 62, 34), 46), ('under', (-190, 40, 4), (-125, 60, 34), 52), ('far', (-900, 700, 160), (-60, 0, 30), 40)):
            s += [(t, out(at, look, fov)), (t + 1.2, pic(tag, 'Airship', h, n))]
            t += 1.8
    s += [(t, lambda: [p.LOG.append(engines(a).report() if engines(a) else 'no engines') for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHAirship)]), (t + .1, p.view_off)]
    go(s + [(t + .3, lambda: say('over'))])
ship.long = 90


def fixed(names, tag='set', thrusts=(0., 1.), hours=(11, 22), eyes=('back', 'low', 'near'), at=AT, yaw=0, walk=False):
    """mechs, one after the other, that stand still with their engines held: for tuning; engines.json is read again before every row"""
    s, t = clock(hours[0]), 2.5
    for name in [names] if isinstance(names, str) else names:
        s += [(t, p.on_foot), (t + 1, there(at, yaw)), (t + 2, p.board(NAMES.index(name))), (t + 5.5, there(at, yaw))]
        t += 7.
        for h in hours:
            s += [(t, lambda h=h: p.cmd('dh.Hour %s' % h)), (t + .1, lambda: p.cmd('dh.Engines'))]
            t += 1.5
            for x in thrusts:
                s += [(t, hold(x))]
                t += 1.6
                for w in eyes:
                    s += [(t, eye(w)), (t + .5, pic(tag, name, h, '%s%d' % (w, x * 100)))]
                    t += .9
        s += [(t, told(name)), (t + .1, hold(-1.))]
        if walk:
            s += [(t + .2, p.key('W', 2.5)), (t + .3, eye('low')), (t + 1.3, pic(tag, name, 11, 'walk1')), (t + 1.8, pic(tag, name, 11, 'walk2')), (t + 2.3, pic(tag, name, 11, 'walk3'))]
            t += 2.6
        s += [(t + .2, p.view_off), (t + .3, lambda: p.cmd('dh.Hour %s' % hours[0]))]
        t += .5
    go(s + [(t, lambda: say('over'))])
fixed.long = 170


def walkers(names=('Theodolite',), tag='walk', at=AT):
    """walking and then boosting by day, from low behind: do the pods keep clear of the legs"""
    s, t = clock(11), 2.5
    for name in names:
        s += [(t, p.on_foot), (t + 1, there(at)), (t + 2, p.board(NAMES.index(name))), (t + 5.5, there(at)), (t + 7, eye('low')), (t + 7.1, p.key('W', 5.))]
        s += [(t + 8.2 + .35 * i, pic(tag, name, 11, 'step%d' % i)) for i in range(6)]
        s += [(t + 12.5, p.view_off)]
        t += 13.
    go(s + [(t, lambda: say('over'))])


def cost(name='Castellan', what='back'):
    """the card's own times with the engines at full thrust: no light, painted light, painted and real; read with Saved/Team/agent6/gpuab.py"""
    s = clock(11) + [(1, there()), (2, p.board(NAMES.index(name))), (5.5, there()), (6, lambda: p.cmd('r.ProfileGPU.ShowUI 0')), (6.1, lambda: p.cmd('r.ProfileGPU.ThresholdPercent 0')), (7, eye(what))]
    t, M = 7.5, {}
    for n, x, m in (('rest', 0., 2), ('none', 1., 0), ('painted', 1., 1), ('both', 1., 2), ('none2', 1., 0), ('both2', 1., 2)):
        s += [(t, hold(x)), (t + .1, (lambda m: lambda: p.cmd('dh.EngineLights %d' % m))(m)), (t + 1.8, lambda: M.update(t=p.R['t'], n=p.R['frames'])),
              (t + 4.2, (lambda n: lambda: print('ENGINECOST %s %.2f ms a picture' % (n, 1000 * (p.R['t'] - M['t']) / max(p.R['frames'] - M['n'], 1))))(n)),
              (t + 4.3, (lambda n: lambda: print('AB %s base' % n))(n)), (t + 4.4, lambda: p.cmd('ProfileGPU'))]
        t += 5.
    go(s + [(t, lambda: p.cmd('dh.EngineLights 2')), (t + .1, hold(-1.)), (t + .2, p.view_off), (t + .3, lambda: say('over'))])
