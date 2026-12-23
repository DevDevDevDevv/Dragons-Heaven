"""Rides on the ring line, to look at and to measure.

    import dh_tram_test as t
    t.p.begin()
    t.ride()                    # waits at a stop, walks in, rides to the next one, walks out; t.p.report() tells where the rider was in the carriage
    t.look()                    # the stations and trains from outside
"""
import math
import unreal
import dh_play as p
import dh_city
import dh_city_test as c

CX, CY = dh_city.CX, dh_city.CY


def trains():
    return sorted(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHTram), key=lambda t: t.get_editor_property('first'))


def line():
    return c.sub(unreal.DHTramLine)


def car(t, i=0):
    return [x for x in t.get_components_by_class(unreal.StaticMeshComponent) if x.get_name() == 'Car%d' % i][0].get_world_transform()


def stop(i):
    s = dh_city.plan()['stops'][i]
    return unreal.Transform(unreal.Vector((CX + s['px']) * 100, (CY + s['py']) * 100, s['pz'] * 100), unreal.Rotator(roll=0, pitch=0, yaw=s['yaw'])), s


def put(at, to):
    a = p.me()
    a.set_actor_hidden_in_game(False)
    a.set_actor_location(at, False, True)
    yaw = math.degrees(math.atan2(to.y - at.y, to.x - at.x))
    a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
    p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))
    p.pc().set_view_target_with_blend(a)


def door(t, i, k, out):
    """a place before a doorway: out > 0 metres from the middle of the carriage towards the platform it stands at"""
    f = car(t, i)
    s = stop(t.get_next_stop() if t.get_at_stop() < 0 else t.get_at_stop())[0]
    side = 1 if unreal.MathLibrary.inverse_transform_location(f, s.transform_location(unreal.Vector(430, 0, 1042))).x > 0 else -1
    return unreal.MathLibrary.transform_location(f, unreal.Vector(side * out * 100, (-310, 210)[k], 160))


def where(t):
    def f():
        a = p.me()
        v = unreal.MathLibrary.inverse_transform_location(car(t), a.get_actor_location())
        l = line()
        p.LOG.append('%5.1f along %6.1f pace %5.0f open at %2d next %d | in the carriage (%5.0f %5.0f %4.0f) aboard %s platform %d walks %.0f' % (
            p.R['t'], t.get_along() / 100, t.get_pace(), t.get_at_stop(), t.get_next_stop(), v.x, v.y, v.z, bool(l.get_ridden()), l.get_platform(), a.get_velocity().length()))
    return f


def ride(first=0, name='ride', extra=(), secs=70.):
    t = trains()[0]
    f, s = stop(first)

    def wait():
        put(f.transform_location(unreal.Vector(560, -140, 1042 + 100)), f.transform_location(unreal.Vector(0, 300, 1042)))

    def come():
        t.set_along((s['d'] - 40.) * 100)
    say = where(t)
    turn = lambda k, o: lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=(lambda d: math.degrees(math.atan2(d.y, d.x)))(door(t, 0, k, o) - p.me().get_actor_location())))
    walk = lambda k, o, secs: lambda: (turn(k, o)(), p.key('W', secs)())
    steps = [(4.0, p.on_foot), (6.0, wait), (7.0, p.shot(name + '_a')), (7.5, come), (12.0, p.shot(name + '_b')), (23.0, lambda: put(door(t, 0, 1, 4.1), door(t, 0, 1, 0))), (24.6, p.shot(name + '_c')),
             (25.6, walk(1, 0, .95)), (27.4, p.shot(name + '_d')), (28.0, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=car(t).rotation.rotator().yaw - 60))), (29.5, p.shot(name + '_e')),
             (44.0, p.shot(name + '_f')), (47.0, lambda: p.look(by=150)()), (48.0, p.shot(name + '_g')), (50.0, p.key('W', .3)), (51.0, p.key('SpaceBar', .1)), (51.4, p.shot(name + '_h'))]
    steps += [(24 + i, say) for i in range(int(secs - 24))] + list(extra)
    c._go(steps + [(secs + .5, lambda: p.throttle(True))], game=True)


def look(name='tram', at=((0, (22, -16, 13.5), (3, 0, 11.5), 62), (0, (3.6, -11.5, 12.2), (2, 8, 11.6), 75), (7, (18, 20, 3), (3, 0, 11), 70)), bring=True):
    """(stop, eye, aim, field of view) in the station's own measure"""
    steps, t0 = [], 6.0
    for i, (k, eye, to, fov) in enumerate(at):
        f, s = stop(k)
        e, g = (f.transform_location(unreal.Vector(*[q * 100 for q in v])) for v in (eye, to))

        def go(e=e, g=g, fov=fov, d=s['d']):
            c.stand(((e.x / 100, e.y / 100, 2), (g.x / 100, g.y / 100, 2), fov))()
            cam = p.R['eye']
            cam.set_actor_location_and_rotation(e, unreal.MathLibrary.find_look_at_rotation(e, g), False, True)
            if bring:
                trains()[0].set_along((d - 18.) * 100)
        steps += [(t0, go), (t0 + 7.0, p.shot('%s_%d' % (name, i)))]
        t0 += 8.0
    c._go(steps + [(t0, lambda: p.throttle(True))])
