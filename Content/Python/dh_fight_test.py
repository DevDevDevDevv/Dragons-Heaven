"""Play tests of fighting on foot, with no hands on the keys.

    import dh_fight_test as f
    f.chain('L L L L')       # a chain of blows on someone who stands there, seen from the side, a picture every few hundredths of a second
    f.reach()                # from how far each blow still lands, before and after a step
    f.crowd()                # three enemies at once, all of them fighting
"""
import math
import unreal
import dh_play as p

IN = unreal.DHFightInput
SPOT = (1060., 34.)                 # metres: the main avenue


def fighter():
    return p.me().get_component_by_class(unreal.DHFightComponent)


def foes():
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if a.get_component_by_class(unreal.DHVitalsComponent).get_fraction() > 0]


def ground(x, y):
    import dh_city_test as t
    return t.ground(x, y) * 100


def put(a, x, y, yaw):
    """cm from the spot"""
    X, Y = SPOT[0] * 100 + x, SPOT[1] * 100 + y
    a.set_actor_location(unreal.Vector(X, Y, ground(X / 100, Y / 100) + 92), False, True)
    a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)


def stage(n, dist, spread=0.):
    def f():
        p.me().set_actor_hidden_in_game(False)
        b = p.bench()
        b.remove_all()
        b.set_ai(False)
        b.spawn(0, n)
        put(p.me(), 0, 0, 0)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=0))
    return f


def place(dist, spread=40.):
    def f():
        fs = foes()
        for i, a in enumerate(fs):
            t = math.radians((i - (len(fs) - 1) / 2) * spread)
            put(a, dist * math.cos(t), dist * math.sin(t), 180 + math.degrees(t))
        put(p.me(), 0, 0, 0)
    return f


def eye(x=60, y=-330, z=20, tx=70, tz=0, fov=42):
    def f():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        X, Y = SPOT[0] * 100, SPOT[1] * 100
        g = ground(*SPOT) + 92
        at = unreal.Vector(X + x, Y + y, g + z)
        c.set_actor_location_and_rotation(at, unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(X + tx, Y, g + tz)), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        p.pc().set_view_target_with_blend(c)
    return f


def _go(steps, game=True):
    def go(dt=0.0):
        if p.world() and p.me():
            unreal.unregister_slate_post_tick_callback(go.h)
            p.run(steps, game=game)
    p.throttle(False)
    p.begin()
    go.h = unreal.register_slate_post_tick_callback(go)


def say():
    p.LOG.append('%s' % [(round(a.get_component_by_class(unreal.DHVitalsComponent).get_fraction(), 2), round(a.get_distance_to(p.me()))) for a in
                         unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter)])


def ready(n, dist, spread=40.):
    return [(3.0, p.on_foot), (6.0, stage(n, dist)), (7.0, place(dist, spread)), (8.0, place(dist, spread))]


def chain(keys='L L L L', dist=150., n=1, gap=.24, t1=1.5, dt=.07, name='blow'):
    press = lambda k: (lambda: fighter().press(IN.LIGHT if k == 'L' else IN.HEAVY))
    s = ready(n, dist) + [(8.2, eye())]
    s += [(9.0 + i * gap, press(k)) for i, k in enumerate(keys.split())]
    N = int(t1 / dt)
    s += [(9.0 + i * dt, (lambda i: lambda: p.cmd('HighResShot 640x420 filename=%s_%02d' % (name, i)))(i)) for i in range(N)]
    s += [(9.0 + t1 + .3, say), (9.0 + t1 + .4, lambda: p.throttle(True))]
    _go(s)


def reach(moves=('Light_1', 'Light_2', 'Light_3', 'Light_4', 'Heavy', 'Heavy_Up', 'Heavy_Fwd'), far=(130, 150, 170, 190, 210)):
    """a table of what lands from where"""
    s, t = ready(1, 150), 9.0
    s.append((8.5, lambda: p.bench().set_enemy_health(100000.)))
    got = {}

    def go(m, d):
        def f():
            place(d)()
            v = foes()[0].get_component_by_class(unreal.DHVitalsComponent)
            got['h'] = v.get_editor_property('health')
            fighter().attack(m, foes()[0])
        return f

    def see(m, d):
        def f():
            v = foes()[0].get_component_by_class(unreal.DHVitalsComponent)
            got.setdefault(m, []).append((d, round(got['h'] - v.get_editor_property('health'))))
        return f
    for m in moves:
        for d in far:
            s += [(t, place(d)), (t + .1, go(m, d)), (t + .85, see(m, d))]
            t += 1.6
    s.append((t, lambda: p.LOG.append(str({k: v for k, v in got.items() if k != 'h'}))))
    s.append((t + .1, lambda: p.throttle(True)))
    _go(s)


def crowd(n=3, secs=12.):
    """as a player: the camera behind, everyone fighting"""
    s = ready(n, 260, 50) + [(8.3, lambda: p.bench().set_ai(True))]
    seq = [IN.LIGHT, IN.LIGHT, IN.LIGHT, IN.HEAVY, IN.LIGHT, IN.LIGHT, IN.LIGHT, IN.LIGHT, IN.HEAVY]
    for i in range(int(secs / .33)):
        s.append((9 + i * .33, (lambda k: lambda: fighter().press(k))(seq[i % len(seq)])))
    s += [(9.6 + i * 1.1, p.shot('fight_%d' % i)) for i in range(6)]
    s += [(9.6 + i * 2, say) for i in range(int(secs / 2))] + [(9 + secs, lambda: p.throttle(True))]
    _go(s)
