"""Play tests without hands: a list of (seconds, what to do) that presses keys, looks about, takes pictures and writes down numbers.

    import dh_play as p
    p.begin()                       # starts Play in the viewport
    p.run([(0, p.board(1)), (2, p.key('W', 3)), (3, p.shot('walk')), ...])
    p.done()                        # True when the list is at its end;  p.LOG has the numbers
"""
import json
import unreal
import dh_scene as ds

R = {'h': None, 'steps': [], 't': 0.0, 'i': 0, 'watch': None, 'every': 0.25, 'next': 0.0, 'frames': 0, 'worst': 0.0, 'slow': 0}
LOG = []
BACK = {}


def world():
    return ds.pie_world()


def pc():
    return unreal.GameplayStatics.get_player_controller(world(), 0)


def me():
    return pc().get_controlled_pawn()


SUBS = {}


def sub(cls):
    """a subsystem of the running world. Remembered: the search goes through every object there is, 11 ms, and tests ask in every picture"""
    w = world()
    o, of = SUBS.get(cls, (None, None))
    try:
        if o and of == w and o.get_outer() == w:
            return o
    except Exception:
        pass                                                # it went with its world
    for o in unreal.ObjectIterator(cls):
        if o.get_outer() == w:
            SUBS[cls] = (o, w)
            return o


def bench():
    return sub(unreal.DHCombatTestSubsystem)


def on_foot():
    """out of whatever the player is in"""
    p = me()
    if isinstance(p, (unreal.DHMech, unreal.DHHoverVehicle)):
        p.leave()
    elif not isinstance(p, unreal.DHAvocet):
        sub(unreal.DHMechSubsystem).climb_out()



def cmd(c):
    unreal.SystemLibrary.execute_console_command(world(), c, pc())


def title(on, save=False):
    """the main menu at the start of play; tests go without it, and end() puts it back"""
    unreal.SystemLibrary.execute_console_command(None, 'dh.Title %d' % on)
    unreal.SystemLibrary.execute_console_command(None, 'dh.Save %d' % (save or on))           # tests neither read nor write her saved game


def begin(menu=False, save=False):
    if BACK.get('h'):                                       # a test that names its own file must not have the name taken away while it begins
        unreal.unregister_slate_post_tick_callback(BACK.pop('h'))
    title(menu, save)
    s = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not s.is_in_play_in_editor():
        s.editor_request_begin_play()


def end():
    stop()
    title(1)
    unreal.SystemLibrary.execute_console_command(None, 'dh.DaySpeed 1')                             # tests stop the clock; the person's own game must not stand still after them
    unreal.SystemLibrary.execute_console_command(None, 'dh.StormSpeed 1')
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    if BACK.get('h'):
        unreal.unregister_slate_post_tick_callback(BACK.pop('h'))

    def back(dt):
        # her own save file is named again only when play is over: whatever is still written while it ends belongs to the test
        if not world():
            unreal.unregister_slate_post_tick_callback(BACK.pop('h'))
            unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DragonsHeaven')
    BACK['h'] = unreal.register_slate_post_tick_callback(back)


def throttle(on):
    """the editor slows down when it is not in front; off for tests, on again afterwards"""
    o = unreal.get_default_object(unreal.load_class(None, '/Script/UnrealEd.EditorPerformanceSettings'))
    o.set_editor_property('bThrottleCPUWhenNotForeground', on)


# ---------------------------------------------------------------- things a step can be
def key(names, secs=0.12):
    def f():
        e = [{'key': {'keyName': n}, 'value': {'x': 1.0, 'y': 0.0, 'z': 0.0}} for n in names.split('+')]
        r = unreal.ToolsetRegistry.execute_tool('InputToolset.InputToolset', 'ApplyInput', json.dumps({'request': {'entries': e, 'durationSeconds': secs}}))
        if str(r.error):
            LOG.append('key %s: %s' % (names, str(r.error)[:200]))
        R.setdefault('keep', []).append(r)
    return f


def shot(name):
    return lambda: cmd('shot showui filename=%s' % name)


def look(yaw=None, pitch=None, by=0.0):
    def f():
        r = pc().get_control_rotation()
        pc().set_control_rotation(unreal.Rotator(roll=0, pitch=r.pitch if pitch is None else pitch, yaw=(r.yaw if yaw is None else yaw) + by))
    return f


def look_at(find, up=0.0):
    """find: a function that gives an actor or a place"""
    def f():
        a = find()
        if a is None:
            LOG.append('nothing to look at')
            return
        at = a if isinstance(a, unreal.Vector) else a.get_actor_location()
        eye = unreal.GameplayStatics.get_player_camera_manager(world(), 0).get_camera_location()
        d = unreal.MathLibrary.find_look_at_rotation(eye, at + unreal.Vector(0, 0, up))
        pc().set_control_rotation(d)
    return f


def board(kind):
    return lambda: bench().board_mech(kind)


def mech(kind, role):
    return lambda: LOG.append('spawned %s' % bench().spawn_mech(kind, role))


def do(f):
    return f


def note(what=None):
    def f():
        LOG.append('%.2f %s %s' % (R['t'], what or '', state()))
    return f


def state(p=None):
    p = p or me()
    l, v = p.get_actor_location(), p.get_velocity()
    s = '%s at (%d, %d, %d) %d cm/s up %d' % (p.get_name()[:18], l.x, l.y, l.z, (v.x ** 2 + v.y ** 2) ** .5, v.z)
    if isinstance(p, unreal.DHMech):
        s += ' energy %.0f heat %.0f hp %.0f %s' % (p.get_energy() * 100, p.get_heat(), p.health.health, 'ground' if p.character_movement.is_moving_on_ground() else 'air')
    return s


# ---------------------------------------------------------------- the runner
def _tick(dt):
    if not world():
        return stop()
    R['t'] = unreal.GameplayStatics.get_time_seconds(world()) - R['from'] if R.get('from') is not None else R['t'] + dt
    R['frames'] += 1
    R['worst'] = max(R['worst'], dt)
    R['slow'] += dt > 0.05
    if R.get('follow'):
        try:
            R['follow'](False)
        except Exception:
            R['follow'] = None
    while R['i'] < len(R['steps']) and R['steps'][R['i']][0] <= R['t']:
        f = R['steps'][R['i']][1]
        R['i'] += 1
        try:
            f()
        except Exception as ex:
            LOG.append('%.2f step %d: %s' % (R['t'], R['i'], str(ex)[:300]))
    if R['watch'] and R['t'] >= R['next']:
        R['next'] = R['t'] + R['every']
        try:
            LOG.append('%.2f %s' % (R['t'], R['watch']()))
        except Exception as ex:
            LOG.append(str(ex)[:200])
    if R['i'] >= len(R['steps']):
        stop()


def run(steps, watch=None, every=0.25, game=False):
    """game=True counts the seconds of the game instead of the wall's: pictures hold the editor up, the game then waits with it"""
    stop()
    R['from'] = unreal.GameplayStatics.get_time_seconds(world()) if game else None
    del LOG[:]
    R.update(steps=sorted(steps, key=lambda s: s[0]), t=0.0, i=0, watch=watch, every=every, next=0.0, frames=0, worst=0.0, slow=0, keep=[])
    R['h'] = unreal.register_slate_post_tick_callback(_tick)


def stop():
    if R['h']:
        unreal.unregister_slate_post_tick_callback(R['h'])
        R['h'] = None


def done():
    return R['h'] is None


def report():
    print('%s  %.1f s  %.1f fps  worst frame %.0f ms  %d frames over 50 ms' % ('finished' if done() else 'running', R['t'], R['frames'] / max(R['t'], .001), R['worst'] * 1000, R['slow']))
    for l in LOG:
        print(l)


# ---------------------------------------------------------------- a camera that is not the player's
def view(around=None, yaw=180.0, dist=2200.0, high=200.0, fov=50.0, up=0.0):
    """looks at the player's machine from outside; yaw 0 is from behind, 180 from the front, against the way it faces"""
    def f(first=True):
        a = around() if around else me()
        at = a.get_actor_location() + unreal.Vector(0, 0, up)
        d = unreal.Rotator(roll=0, pitch=0, yaw=a.get_actor_rotation().yaw + yaw).get_forward_vector()
        eye = at - d * dist + unreal.Vector(0, 0, high)
        rot = unreal.MathLibrary.find_look_at_rotation(eye, at)
        c = R.get('eye')
        if not c or R.get('eye_world') != world():
            c = unreal.GameplayStatics.get_all_actors_of_class(world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            R['eye'], R['eye_world'] = c, world()
        c.set_actor_location_and_rotation(eye, rot, False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        if first:
            pc().set_view_target_with_blend(c)
            R['follow'] = f
    return f


def view_off():
    R['follow'] = None
    pc().set_view_target_with_blend(me())


def hi():
    cmd('HighResShot 1600x900')


def pic(name, w=1280, h=900):
    """a picture of the game alone, whatever shape the editor's window has"""
    return lambda: cmd('HighResShot %dx%d filename="%s"' % (w, h, unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Pics/' + name + '.png'))
