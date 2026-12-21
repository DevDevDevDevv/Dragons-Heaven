"""Test driver: steers the player mech along waypoints during play and records position, speed, ground contact and frame time."""
import unreal
import dh_scene as ds

S = {'h': None, 'pts': [], 'i': 0, 'log': [], 'boost': True, 'frames': 0, 't': 0.0, 'air': 0.0, 'worst': 0.0}


def _tick(dt):
    w = ds.pie_world()
    if not w:
        return stop()
    p = unreal.GameplayStatics.get_player_pawn(w, 0)
    if not p or S['i'] >= len(S['pts']):
        return stop()
    l = p.get_actor_location()
    x, y = S['pts'][S['i']]
    d = unreal.Vector(x * 100 - l.x, y * 100 - l.y, 0)
    if d.length() < 1500:
        S['i'] += 1
        return
    p.add_movement_input(d.normal(), 1.0, False)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    r = pc.get_control_rotation()
    want = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(0, 0, 0), d)
    want.pitch = -8.0
    pc.set_control_rotation(unreal.MathLibrary.r_interp_to(r, want, dt, 1.5))
    S['frames'] += 1
    S['t'] += dt
    S['worst'] = max(S['worst'], dt)
    if not p.character_movement.is_moving_on_ground():
        S['air'] += dt
    if S['frames'] % 30 == 0:
        S['log'].append((round(l.x / 100), round(l.y / 100), round(l.z / 100, 1), round(p.get_velocity().length() / 100, 1)))


def go(pts, boost=True):
    stop()
    S.update(pts=list(pts), i=0, log=[], frames=0, t=0.0, air=0.0, worst=0.0)
    p = unreal.GameplayStatics.get_player_pawn(ds.pie_world(), 0)
    p.set_editor_property('AutoBoost', boost)
    S['h'] = unreal.register_slate_post_tick_callback(_tick)


def stop():
    if S['h']:
        unreal.unregister_slate_post_tick_callback(S['h'])
        S['h'] = None


def report():
    t = max(S['t'], 1e-3)
    print('waypoint %d/%d  %.0f s  %.1f fps  worst frame %.0f ms  airborne %.1f s' % (S['i'], len(S['pts']), t, S['frames'] / t, S['worst'] * 1000, S['air']))
    print(S['log'][::max(1, len(S['log']) // 12)])
