"""The same pictures of the desert again and again, to compare a change of materials with what was there before.

    import dh_looks as l
    l.take('before')            # begins play if need be; l.p.done() is True at the end
Pictures land in Saved/Screenshots/WindowsEditor as looks_<name>_<view>.png."""
import unreal
import dh_play as p

# name: where the eye is from the place play begins (cm ahead, right, up from the ground there), where it looks (yaw, pitch), field of view, storm
VIEWS = dict(
    dunes=((3500, 1200, 260), (20, -10), 70, 0),
    ridge=((0, 0, 1500), (290, -4), 60, 0),
    shade=((850, -2600, 220), (285, -9), 65, 0),
    sky=((3500, 1200, 300), (200, 14), 80, 0),
    noon=((3500, 1200, 500), (110, 4), 70, 0),
    storm=((0, 0, 1500), (290, -4), 60, 1),
)


def weather():
    for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor):
        if 'WorldWeather' in a.get_class().get_name():
            return a


def calm(storm):
    def f():
        w = weather()
        for k, v in dict(AutoCycle=False, Storm=float(storm), TargetStorm=float(storm)).items():
            w.set_editor_property(k, v)
    return f


def stand(v):
    """holds the camera at a view until the next one"""
    (x, y, z), (yaw, pitch), fov, _ = v

    def f(first=True):
        if 'home' not in p.R or p.R.get('home_world') != p.world():
            p.R['home'], p.R['home_world'] = p.me().get_actor_location(), p.world()
        o = p.R['home']
        c = p.R.get('eye')
        if not c or p.R.get('eye_world') != p.world():
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            p.R['eye'], p.R['eye_world'] = c, p.world()
        at = unreal.Vector(o.x + x, o.y + y, 0)
        hit = unreal.SystemLibrary.line_trace_single(p.world(), unreal.Vector(at.x, at.y, o.z + 6000), unreal.Vector(at.x, at.y, o.z - 9000), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [p.me()], unreal.DrawDebugTrace.NONE, True)
        g = hit.to_tuple()[4].z if hit else o.z - 90
        c.set_actor_location_and_rotation(unreal.Vector(at.x, at.y, g + z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        p.pc().set_view_target_with_blend(c)
    return f


def picture(name):
    return lambda: p.cmd('HighResShot 1600x900 filename=looks_%s' % name)


def take(name, views=None, settle=3.0, first=5.0):
    p.throttle(False)
    steps, t = [], first
    for k, v in (views or VIEWS).items():
        steps += [(t, calm(v[3])), (t, stand(v)), (t + settle, picture('%s_%s' % (name, k)))]
        t += settle + 1.2
    steps += [(t, lambda: p.throttle(True))]

    def go(dt=0.0):
        if p.world() and p.me():
            unreal.unregister_slate_post_tick_callback(go.h)
            p.run(steps)
    p.begin()
    go.h = unreal.register_slate_post_tick_callback(go)


def measure(name, secs=5.0, first=6.0):
    """frames per second at every view, nothing else going on"""
    p.throttle(False)
    steps, t, got = [], first, {}

    def begin(k):
        return lambda: got.update({k: (p.R['frames'], unreal.SystemLibrary.get_platform_time_seconds())})

    def end(k):
        def f():
            n, s = got[k]
            print('FPS %s %s %.1f' % (name, k, (p.R['frames'] - n) / (unreal.SystemLibrary.get_platform_time_seconds() - s)))
        return f
    for k, v in VIEWS.items():
        steps += [(t, calm(v[3])), (t, stand(v)), (t + 2.5, begin(k)), (t + 2.5 + secs, end(k))]
        t += 2.6 + secs
    steps += [(t, calm(0)), (t, lambda: p.throttle(True)), (t, lambda: print('FPS end'))]

    def go(dt=0.0):
        if p.world() and p.me():
            unreal.unregister_slate_post_tick_callback(go.h)
            p.run(steps)
    p.begin()
    go.h = unreal.register_slate_post_tick_callback(go)
