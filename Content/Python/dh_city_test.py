"""Pictures and frame costs of the city from fixed places, the same ones before and after a change.

    import dh_city_test as c
    c.measure('before')         # begins play if need be; c.p.done() is True at the end, then c.report('before')
    c.take('before')            # pictures: Saved/Screenshots/WindowsEditor/city_<name>_<view>.png
Numbers come from the engine's own CSV profiler (Saved/Profiling/CSV) and are kept in Saved/CityBench/<name>.json"""
import csv
import glob
import json
import math
import os
import unreal
import dh_play as p
import dh_looks as dl

SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
OUT = SAVED + 'CityBench/'
# name: eye (x, y in metres, height over the ground), looks at (x, y, height), field of view
VIEWS = dict(
    plain=((250, -30, 9), (880, 30, 60), 70),              # the city from the desert, as the game begins to show it
    gate=((800, 24, 2.2), (1000, 32, 18), 75),             # about to walk in
    avenue=((930, 30, 2.2), (1440, 40, 30), 75),           # just inside, down the middle
    plaza=((1350, 10, 2.2), (1500, 60, 16), 80),
    north=((1290, -210, 2.2), (1500, -260, 14), 80),
    south=((1300, 250, 2.2), (1560, 210, 14), 80),
    above=((1080, -330, 190), (1440, 60, 0), 75),
    dunes=((35, 12, 2.6), (400, -90, 0), 70),              # nothing of the city: the old desert must not get slower
)
COLS = ['FrameTime', 'GameThreadTime', 'RenderThreadTime', 'RHIThreadTime', 'GPUTime', 'RHI/DrawCalls', 'RHI/PrimitivesDrawn', 'MemoryFreeMB', 'PhysicalUsedMB', 'GPUMem/LocalUsedMB']


def ground(x, y):
    i, j = int(x - 1400 + 560), int(y - 30 + 560)
    if 0 <= i < 1120 and 0 <= j < 1120:                                  # inside the walls: the walking height, never a roof
        with open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Environment/City/city_walk.r16', 'rb') as f:
            f.seek((j * 1120 + i) * 2)
            return int.from_bytes(f.read(2), 'little') / 256 - 64
    w = p.world()
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, y * 100, 3000), unreal.Vector(x * 100, y * 100, -3000), unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                 unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn), unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z / 100 if hit else 5.0


def stand(v):
    (x, y, h), (tx, ty, th), fov = v

    def f():
        c = p.R.get('eye')
        if not c or p.R.get('eye_world') != p.world():
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            p.R['eye'], p.R['eye_world'] = c, p.world()
        p.me().set_actor_hidden_in_game(True)
        p.me().set_actor_location(unreal.Vector(x * 100 - 300, y * 100, (ground(x - 3, y) + 1.2) * 100), False, True)    # streaming and the crowd follow the player
        eye = unreal.Vector(x * 100, y * 100, (ground(x, y) + h) * 100)
        rot = unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(tx * 100, ty * 100, (5.0 + th) * 100))
        c.set_actor_location_and_rotation(eye, rot, False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        p.pc().set_view_target_with_blend(c)
    return f


def _go(steps, game=False):
    def go(dt=0.0):
        if p.world() and p.me():
            unreal.unregister_slate_post_tick_callback(go.h)
            p.run(steps, game=game)
    p.throttle(False)
    p.begin()
    go.h = unreal.register_slate_post_tick_callback(go)


def take(name, views=None, settle=4.0, first=6.0):
    steps, t = [], first
    for k in (views or VIEWS):
        steps += [(t, dl.calm(0)), (t, stand(VIEWS[k])), (t + settle, (lambda k: lambda: p.cmd('HighResShot 1600x900 filename=city_%s_%s' % (name, k)))(k))]
        t += settle + 1.5
    _go(steps + [(t, lambda: p.throttle(True))])


def measure(name, views=None, secs=5.0, first=8.0, settle=4.0):
    os.makedirs(OUT, exist_ok=True)
    got = {}
    steps, t = [(1, lambda: p.cmd('t.MaxFPS 0')), (1, lambda: p.cmd('r.VSync 0')), (1, lambda: p.cmd('r.GPUCsvStatsEnabled 1'))], first
    seen = lambda: set(glob.glob(SAVED + 'Profiling/CSV/**/*.csv', recursive=True))

    def start(k):
        def f():
            got['old'] = seen()
            p.cmd('csvprofile start')
        return f

    def stop(k):
        return lambda: p.cmd('csvprofile stop')

    def keep(k):
        def f():
            new = seen() - got['old']
            got[k] = max(new, key=os.path.getmtime) if new else None
        return f
    for k in (views or VIEWS):
        steps += [(t, dl.calm(0)), (t, stand(VIEWS[k])), (t + settle, start(k)), (t + settle + secs, stop(k)), (t + settle + secs + 1.5, keep(k))]
        t += settle + secs + 1.8

    def end():
        got.pop('old', None)
        json.dump({k: read(f) for k, f in got.items() if f}, open(OUT + name + '.json', 'w'), indent=1)
        for f in got.values():
            if f:
                os.remove(f)
        p.throttle(True)
    _go(steps + [(t, end)])


def read(f):
    rows = list(csv.reader(open(f, encoding='utf8', errors='replace')))
    head = rows[0]
    out = {'frames': len(rows) - 3}
    for i, h in enumerate(head):
        v = []
        for r in rows[2:-2]:
            try:
                v.append(float(r[i]))
            except Exception:
                pass
        if v and max(v) > 0:
            v.sort()
            out[h] = [round(v[len(v) // 2], 3), round(v[int(len(v) * .95)], 3), round(sum(v) / len(v), 3)]
    return out


def report(*names):
    for n in names:
        d = json.load(open(OUT + n + '.json'))
        print(n)
        for k, r in d.items():
            g = lambda c: r.get(c, [0, 0])[0]
            print('  %-8s %5.1f fps  frame %5.1f (95%%: %5.1f)  game %5.1f  render %5.1f  rhi %5.1f  gpu %5.1f ms  draws %5d  tris %4.1fM  mem %5d MB' % (
                k, 1000 / max(g('FrameTime'), .01), g('FrameTime'), r.get('FrameTime', [0, 0])[1], g('GameThreadTime'), g('RenderThreadTime'), g('RHIThreadTime'), g('GPUTime'), g('RHI/DrawCalls'),
                g('RHI/PrimitivesDrawn') / 1e6, g('PhysicalUsedMB')))


# ---------------------------------------------------------------------------------------------- the quarters at eye level
STREETS = dict(bazaar=('Lantern Bazaar', 20), market=('Market Hall', 26), wheel=('Wheel Square', 20), assembly=('Assembly Square', 24), cistern=('Cistern Square', 24), terrace=('Terrace Square', 22),
               parade=('Parade Ground', 26), works=('Works Yard', 24), caravan=('Caravan Yard', 24), oldwell=('Old Well', 20), palms=('Palm Garden', 22), stairs=('North Stairs', 24), inn=('Wheel Inn', 14))


def book():
    return json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Environment/City/city_plan.json'))


def streets(which=None, turn=0):
    """views from the walking net near each place, 1.7 m above the paving, so that nobody ever looks out of a wall"""
    b = book()
    out = {}
    for k in which or STREETS:
        n, far = STREETS[k]
        q = next(q for q in b['poi'] if q['n'] == n)
        near = sorted(b['nodes'], key=lambda v: abs(((v[0] - q['x']) ** 2 + (v[1] - q['y']) ** 2) ** .5 - far))
        x, y = near[turn][0], near[turn][1]
        VIEWS['s_' + k] = out['s_' + k] = ((1400 + x, 30 + y, 1.75), (1400 + q['x'], 30 + q['y'], ground(1400 + q['x'], 30 + q['y']) - 5 + 2.2), 82)
    return out


def crowd():
    for x in unreal.ObjectIterator(unreal.DHCrowdSubsystem):
        if x.get_outer() == p.world():
            return x


def figures():
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHCivilian) if not a.get_editor_property('hidden')]


def portrait(k, far=2.4, h=1.45, fov=45, side=25, aim=None):
    """the camera in front of the k-th of the people nearby"""
    def f():
        a = figures()
        if not a:
            return
        a = a[k % len(a)]
        at, yaw = a.get_actor_location(), a.get_actor_rotation().yaw + side
        r = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        eye = unreal.Vector(at.x + r.x * far * 100, at.y + r.y * far * 100, at.z - 84 + h * 100)
        c = p.R['eye']
        c.set_actor_location_and_rotation(eye, unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(at.x, at.y, at.z - 84 + (aim or h) * 100)), False, True)
        c.camera_component.set_editor_property('field_of_view', fov)
    return f


def people(name, view='s_bazaar', ks=range(6), far=2.4, h=1.45, fov=45, side=25, aim=None):
    if view[:2] == 's_':
        streets([view[2:]])
    steps, t = [(5.0, dl.calm(0)), (5.0, stand(VIEWS[view]))], 8.5
    for k in ks:
        steps += [(t, portrait(k, far, h, fov, side, aim)), (t + .35, (lambda k: lambda: p.cmd('HighResShot 800x900 filename=who_%s_%d' % (name, k)))(k))]
        t += 1.1
    _go(steps)


def walk_to(place, turn=0, back=0.):
    """puts the player, whatever they are in, on the walking net near a place, looking at it"""
    def f():
        v = streets([place], turn)['s_' + place]
        (x, y, up), to, _ = v
        a = p.me()
        a.set_actor_hidden_in_game(False)
        a.set_actor_location(unreal.Vector(x * 100, y * 100, ground(x, y) * 100 + 100 + (900 if isinstance(a, unreal.DHMech) or 'Mech' in a.get_name() else 0)), False, True)
        yaw = math.degrees(math.atan2(to[1] - y, to[0] - x))
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))
        p.pc().set_view_target_with_blend(a)
    return f


def talk(place='bazaar', turn=0, name='talk', keys=('1', '2')):
    """on foot in the street: the prompt, the view gliding up to the face, the balloon being written, the numbered answers, an answer picked with its key, goodbye"""
    say = lambda s: p.LOG.append('%.1f %s' % (p.R['t'], s))
    shot = lambda k: p.shot('%s_%d' % (name, k))
    words = dict(zip('12345', ('One', 'Two', 'Three', 'Four', 'Five')))
    steps = [(4.0, p.on_foot), (7.0, walk_to(place, turn)), (10.5, shot(0)), (11.0, lambda: say(crowd().talk_to_nearest())), (11.35, shot(1)), (12.3, shot(2)), (16.0, shot(3)),
             (16.1, lambda: say('waiting %s' % crowd().is_waiting_for_answer()))]
    t = 16.6
    for i, k in enumerate(keys):
        steps += [(t, lambda k=k: say('key %s: %s' % (k, ui('PressKey', Key=words[k])))), (t + 1.0, shot(4 + 2 * i)), (t + 5.5, shot(5 + 2 * i)), (t + 5.6, lambda: say('waiting %s' % crowd().is_waiting_for_answer()))]
        t += 6.0
    _go(steps + [(t, lambda: say(crowd().ask(unreal.DHTalkTopic.FAREWELL))), (t + 2.6, shot(4 + 2 * len(keys))), (t + 3, lambda: say(crowd().report())), (t + 3.2, lambda: p.throttle(True))])


def sub(cls):
    return next((s for s in unreal.ObjectIterator(cls) if s.get_world() == p.world()), None)


def maps(place='bazaar', turn=0, goal='The Cistern'):
    """on foot in the street: the small map, the big one with a place chosen, the desert sheet, and the pin back on the small one"""
    say = lambda s: p.LOG.append(str(s))
    m = lambda: sub(unreal.DHMapSubsystem)
    shot = lambda n: (lambda: p.cmd('shot showui filename=map_%d' % n))
    _go([(5.0, p.on_foot), (8.0, walk_to(place, turn)), (13.0, shot(0)), (14.0, lambda: m().open_map()), (15.5, shot(1)), (16.5, lambda: say(m().pick(goal))), (18.0, shot(2)),
         (19.0, lambda: m().close_map()), (20.5, shot(3)), (21.5, lambda: m().lend_mouse(True)), (22.5, shot(4)), (23.5, lambda: m().lend_mouse(False)),
         (24.0, lambda: say(sub(unreal.DHCityAmbience).report())), (24.5, lambda: say(crowd().report())), (25.0, lambda: p.throttle(True))])


def spot_views(kind, n=4, name='', far=3.6, h=1.5, side=35, fov=55, near=None, skip=0):
    """views of places where people stay: the camera stands a few steps off, in front of where the person looks"""
    b, out, last = book(), [], []
    q0 = next(q for q in b['poi'] if q['n'] == near) if near else None
    for s in sorted(b['spots'], key=lambda s: math.hypot(s['x'] - q0['x'], s['y'] - q0['y'])) if q0 else b['spots']:
        if s['k'] != kind or (name and s['s'] != name) or any(math.hypot(s['x'] - a, s['y'] - c) < (12 if near else 60) for a, c in last):
            continue
        last.append((s['x'], s['y']))
        if len(last) <= skip:
            continue
        a = math.radians(s['yaw'] + side)
        x, y = 1400 + s['x'], 30 + s['y']
        k = '%s%s_%d' % (kind, name, len(out))
        VIEWS[k] = ((x + far * math.cos(a), y + far * math.sin(a), h), (x, y, ground(x, y) - 5 + .95 + s['h'] * .3), fov)
        out.append(k)
        if len(out) >= n:
            break
    return out


def flee(place='bazaar', turn=0):
    """people in the street when a shot falls: before, one, two and four seconds after, and once it is quiet again"""
    say = lambda s: p.LOG.append(str(s))
    shot = lambda n: (lambda: p.cmd('HighResShot 1200x675 filename=flee_%d' % n))
    at = lambda: p.me().get_actor_location()
    _go([(5.0, p.on_foot), (8.0, walk_to(place, turn)), (13.0, shot(0)), (13.6, lambda: crowd().alarm(at(), 3200.0)), (14.4, shot(1)), (15.8, shot(2)), (18.0, shot(3)), (18.2, lambda: say(crowd().report())),
         (34.0, shot(4)), (34.3, lambda: p.throttle(True))])


def levels(name, view, sets, secs=3.0, settle=2.5, first=8.0):
    """the same view again and again, each time with something changed: sets is a list of (label, function)"""
    global VIEWS
    v = VIEWS[view]
    for label, f in sets:
        VIEWS[label] = v
    keep = globals()['stand']

    def with_change(at):
        label = next((l for l, f in sets if VIEWS.get(l) is at and l == with_change.next[0]), None)
        with_change.next.append(with_change.next.pop(0))
        g, f = keep(at), dict(sets)[label]
        return lambda: (g(), f())
    with_change.next = [l for l, f in sets]
    globals()['stand'] = with_change
    try:
        measure(name, [l for l, f in sets], secs, first, settle)
    finally:
        globals()['stand'] = keep


def cells(f):
    """does something to every batch of the city"""
    for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHCityCell):
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            f(c)


def old_ways():
    """what was there before the city still works: the walker, the pilot's guns, the big machines, the speeder; then in through the gate on foot"""
    say = lambda s: p.LOG.append('%.1f %s' % (p.R['t'], s))
    foes = lambda: ['%s %.2f' % (a.get_name()[:14], a.vitals.get_health_share() if hasattr(a.vitals, 'get_health_share') else a.vitals.health) for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if a != p.me()]
    mechs = lambda: ['%s %.0f' % (a.get_name()[:18], a.health.health) for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHMech)]

    def ride():
        c = [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHHoverVehicle) if not a.is_wrecked()]
        c.sort(key=lambda a: a.get_distance_to(p.me()))
        say('boards %s of %d' % (c[0].get_name(), len(c)))
        c[0].board(p.pc())

    _go([(4.0, p.note('walker')), (4.2, p.key('W', 2.5)), (6.5, p.note('walker walks')), (6.6, p.shot('old_0')),
         (7.5, p.on_foot), (10.5, p.note('on foot')), (10.6, lambda: p.bench().spawn(0, 1)), (12.0, p.key('Two')), (13.0, p.key('T')), (13.5, lambda: say(foes())),
         (14.0, p.key('RightMouseButton', 4.0))] + [(14.8 + .5 * i, p.key('LeftMouseButton', .1)) for i in range(6)] + [
         (16.4, p.shot('old_1')), (18.5, lambda: say(foes())), (18.7, p.key('One')), (19.0, lambda: p.bench().remove_all()),
         (20.0, p.board(4)), (23.0, p.note('castellan')), (23.1, p.mech(1, 1)), (24.0, p.key('W', 2.5)), (26.0, p.key('T'))] + [(26.5 + .6 * i, p.key('LeftMouseButton', .4)) for i in range(5)] + [
         (28.0, p.shot('old_2')), (30.0, lambda: say(mechs())), (30.2, p.note('castellan')), (30.5, lambda: p.bench().remove_all()), (31.0, p.on_foot), (34.0, p.note('on foot again')),
         (34.2, ride), (36.0, p.key('W', 3.0)), (38.6, p.note('speeder')), (38.7, p.shot('old_3')), (40.0, p.on_foot), (43.0, p.note('off the speeder')), (43.2, lambda: say(crowd().report())), (43.5, lambda: p.throttle(True))])


def ui(tool, **a):
    """the engine's own hand for clicks and keys on the interface"""
    r = unreal.ToolsetRegistry.execute_tool('SlateInspectorToolset.SlateInspectorToolset', tool, json.dumps(a))
    p.R.setdefault('keep', []).append(r)
    if str(r.error):
        return 'ERROR ' + str(r.error)
    v = json.loads(str(r.value) or '{}')
    return v.get('returnValue', v) if isinstance(v, dict) else v


def clicks(place='bazaar', goal='Cistern Square'):
    """the maps with a real mouse: Tab, a click on the small map, a click on a place in the list of the big one, Enter marks it, Esc"""
    import re
    say = lambda s: p.LOG.append('%.1f %s' % (p.R['t'], str(s)[:260]))
    m = lambda: sub(unreal.DHMapSubsystem)
    lines = lambda: ui('Snapshot', Ref='', MaxDepth=80).splitlines()
    is_open = lambda: any('Cistern Baths' in l for l in lines())

    def hit(kind, at=None):
        h = [l for l in lines() if kind in l]
        r = re.search(r'ref=([^\]\s]+)', h[0]) if h else None
        say('%s: %s -> %s %s' % (kind, h[0].strip()[:90] if h else 'not on the screen', ui('Click', Ref=r.group(1), **({'Params': {'Position': {'X': at[0], 'Y': at[1]}}} if at else {})) if r else '', ui('LastRefusal')))

    def focus():
        h = next(l for l in lines() if 'viewport' in l)
        say('focus %s' % ui('Focus', Ref=re.search(r'ref=([^\]\s]+)', h).group(1)))

    _go([(5.0, p.on_foot), (8.0, walk_to(place)), (12.0, focus), (13.0, lambda: say(ui('PressKey', Key='Tab'))), (14.0, lambda: say('mouse lent %s' % m().has_mouse())),
         (14.5, lambda: hit('viewport', (.064, .139))), (16.0, lambda: say('map open %s' % is_open())), (16.5, p.shot('click_0')),
         (17.5, lambda: hit('button "' + goal)), (19.0, p.shot('click_1')), (20.0, lambda: say(ui('PressKey', Key='Enter'))), (21.0, lambda: say(ui('PressKey', Key='Escape'))),
         (22.5, lambda: say('map open %s' % is_open())), (23.0, p.shot('click_2')), (24.0, lambda: p.throttle(True))])


def stroll(place='wheel', turn=0, secs=9., n=12):
    """a walk through the street on the W key, a picture every so often: do people change as they come near?"""
    steps = [(5.0, p.on_foot), (8.0, walk_to(place, turn)), (12.0, lambda: p.key('W', secs)())]
    steps += [(12.2 + i * secs / n, p.shot('stroll_%02d' % i)) for i in range(n)]
    _go(steps + [(12.4 + secs, lambda: p.LOG.append(crowd().report())), (12.6 + secs, lambda: p.throttle(True))])


def brawl(place='bazaar', n=3, secs=12.):
    """three enemies in the middle of a busy square, fought with the real mouse buttons, people all round"""
    import dh_fight_test as f
    (x, y, _), _, _ = streets([place])['s_' + place]

    def begin():
        f.SPOT = (x, y)
        f.stage(n, 260)()

    steps = [(3.0, p.on_foot), (6.0, begin), (7.0, f.place(260, 50)), (10.0, f.place(260, 50)), (10.2, lambda: p.bench().set_ai(True))]
    keys = ['LeftMouseButton'] * 3 + ['E'] + ['LeftMouseButton'] * 4 + ['E']
    steps += [(10.6 + i * .33, p.key(keys[i % len(keys)], .06)) for i in range(int(secs / .33))]
    steps += [(11.2 + i * 1.3, p.shot('brawl_%d' % i)) for i in range(8)] + [(11.2 + i * 2, f.say) for i in range(int(secs / 2))]
    _go(steps + [(11 + secs, lambda: p.LOG.append(crowd().report())), (11.3 + secs, lambda: p.throttle(True))])


def later(places=('wheel', 'cistern', 'assembly'), turns=(0, 1), wait=90., fast=4.):
    """are the squares still full once everybody has gone about their day for a while? Pictures at once and after wait * fast seconds"""
    say = lambda: p.LOG.append(crowd().report())
    steps, t = [(5.0, p.on_foot)], 8.0
    for k in (0, 1):
        for q in places:
            for u in turns:
                steps += [(t, walk_to(q, u)), (t + 4, p.shot('later_%d_%s_%d' % (k, q, u)))]
                t += 5
        steps.append((t, say))
        if not k:
            steps += [(t + .2, lambda: p.cmd('slomo %g' % fast)), (t + .2 + wait, say), (t + .3 + wait, lambda: p.cmd('slomo 1'))]
            t += wait + 1
    _go(steps + [(t + .5, lambda: p.throttle(True))])


def faces(ks=(0, 4, 9, 14), fars=(1.8, 3.0, 4.5, 7.0, 11.0, 18.0), view='s_bazaar', fov=80):
    """the same faces from near to far, with the game's own lens: face_<person>_<n>.png, 1600 x 900, the face in the middle"""
    if view[:2] == 's_':
        streets([view[2:]])
    steps, t = [(4.0, dl.calm(0)), (4.0, stand(VIEWS[view]))], 7.5
    for k in ks:
        who = []

        def pick(k=k, who=who):
            a = [f for f in figures() if f.get_velocity().length() < 5] or figures()
            who.append(a[k % len(a)])

        def go(far, who=who):
            a = who[0]
            at, yaw = a.get_actor_location(), a.get_actor_rotation().yaw + 14
            r = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0, pitch=0, yaw=yaw))
            eye = unreal.Vector(at.x + r.x * far * 100, at.y + r.y * far * 100, at.z - 84 + 158)
            c = p.R['eye']
            c.set_actor_location_and_rotation(eye, unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(at.x, at.y, at.z - 84 + 155)), False, True)
            c.camera_component.set_editor_property('field_of_view', fov)
        steps.append((t, pick))
        for i, far in enumerate(fars):
            steps += [(t + .05, lambda far=far, go=go: go(far)), (t + .45, lambda k=k, i=i: p.cmd('HighResShot 1600x900 filename=face_%d_%d' % (k, i)))]
            t += .95
    _go(steps + [(t + .5, lambda: p.throttle(True))])


def motion(speed='run', n=12, side=90, dist=330, gap=.045, first=2.2, start=(930, 30), yaw=0., name='', view='gait'):
    """the player on foot along the avenue with the real keys, seen from beside: speed is walk, run or sprint. gait_<speed>_<nn>.png"""
    beat = dict(walk=.98, run=.66, sprint=.56)[speed] * (n + 1) / n                        # every picture a little later in the step than the one before
    keys = dict(walk=['W', 'LeftControl'], run=['W'], sprint=['W', 'LeftShift'])[speed]

    def go():
        a = p.me()
        a.set_actor_location(unreal.Vector(start[0] * 100, start[1] * 100, ground(*start) * 100 + 95), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))

    def beside():
        c = p.R['eye']
        a = p.me()
        at = a.get_actor_location()
        r = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0, pitch=0, yaw=a.get_actor_rotation().yaw + side))
        c.set_actor_location_and_rotation(unreal.Vector(at.x + r.x * dist, at.y + r.y * dist, at.z + 10), unreal.Rotator(roll=0, pitch=-2, yaw=a.get_actor_rotation().yaw + side + 180), False, True)
        c.camera_component.set_editor_property('field_of_view', 50)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        p.pc().set_view_target_with_blend(c)
        a.set_actor_hidden_in_game(False)

    def eye():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        p.R['eye'], p.R['eye_world'] = c, p.world()

    steps = [(3.0, p.on_foot), (6.0, eye), (6.2, go)] + [(8.0, p.key(k, first + 1.4 + n * beat)) for k in keys]
    for i in range(n):
        q = 8.0 + first + i * beat
        steps += [(q, beside), (q + .001, lambda i=i: p.cmd('shot filename=%s%s_%02d_' % (view, name or speed, i)))]
    _go(steps + [(8.0 + first + n * beat + .1, lambda: p.LOG.append('%s %.0f' % (speed, p.me().get_velocity().length())))], True)


def fronts(names, far=(11., 20.), name='front', fov=62, turn=0, gap=2.6, up=.42):
    """each kind of house from the street in front of it, as a walker sees it: <name>_<house>.png. turn picks another place"""
    b = book()
    spots = {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            n = c.static_mesh.get_name().replace('SM_DH_C_', '') if c.static_mesh else ''
            if n in names:
                box = c.static_mesh.get_bounding_box()
                for i in range(c.get_instance_count()):
                    spots.setdefault(n, []).append((c.get_instance_transform(i, True), box))
    steps, t = [(3.5, dl.calm(0))], 4.0
    for n in names:
        best = []
        for q, box in spots.get(n, []):
            half = max(box.max.x - box.min.x, box.max.y - box.min.y) / 200
            at, f = q.translation, unreal.MathLibrary.quat_rotator(q.rotation).get_right_vector() if hasattr(unreal.Rotator, 'get_right_vector') else q.transform_vector(unreal.Vector(0, 1, 0))
            for v in b['nodes']:
                x, y = 1400 + v[0] - at.x / 100, 30 + v[1] - at.y / 100
                d = (x * x + y * y) ** .5
                if half * .75 + far[0] < d < half * .75 + far[1]:
                    best.append((-(x * f.x + y * f.y) / d, v[0] + 1400, v[1] + 30, at, box))
        best.sort(key=lambda r: r[0])
        if not best:
            print('no place for', n)
            continue
        s, x, y, at, box = best[min(turn, len(best) - 1)]
        VIEWS['f_' + n] = ((x, y, 1.7), (at.x / 100, at.y / 100, (box.max.z / 100) * up), fov)
        steps += [(t, stand(VIEWS['f_' + n])), (t + gap - .5, lambda n=n: p.cmd('HighResShot 1600x900 filename=%s_%s' % (name, n)))]
        t += gap
    _go(steps + [(t + .3, lambda: p.throttle(True))])
    return len(steps) // 2, t


def through_gate(start=(838, 30), secs=16., n=5):
    """the walker goes in through the gate on the W key: where it is every two seconds, and pictures"""
    def go():
        a = p.me()
        a.set_actor_location(unreal.Vector(start[0] * 100, start[1] * 100, ground(*start) * 100 + 900), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=0))

    def where():
        at = p.me().get_actor_location()
        p.LOG.append('%s (%.0f, %.0f, %.0f)' % (p.me().get_name()[:18], at.x / 100, at.y / 100, at.z / 100))
    steps = [(4.0, go), (8.0, lambda: p.key('W', secs)())]
    steps += [(8.2 + i * secs / 8, where) for i in range(9)] + [(9.0 + i * secs / n, p.shot('gatewalk_%d' % i)) for i in range(n)]
    _go(steps + [(8.8 + secs, lambda: p.throttle(True))])


ROOMS = dict(
    row0=('shop_row_a', (-6.4, -7.4, 1.75), (-8.2, -1.0, 1.3), 75), row1=('shop_row_a', (1.4, -7.4, 1.75), (-.3, -1.0, 1.3), 75), row2=('shop_row_a', (9.3, -7.4, 1.75), (7.5, -1.0, 1.3), 75), row3=('shop_row_b', (9.3, -7.4, 1.75), (7.5, -1.0, 1.3), 75),
    in0=('shop_row_a', (-5.6, -3.4, 1.7), (-9.6, -.4, 1.3), 88), in1=('shop_row_a', (2.3, -3.4, 1.7), (-1.7, -.4, 1.3), 88), in2=('shop_row_a', (10.1, -3.4, 1.7), (6.1, -.4, 1.3), 88), in3=('shop_row_b', (10.1, -3.4, 1.7), (6.1, -.4, 1.3), 88),
    corner=('shop_corner', (1.5, -9.0, 1.75), (0, 0, 1.7), 75), workshop=('workshop', (4.5, -9.5, 1.8), (-2, 2, 1.8), 80), workshop2=('workshop', (-8, -5, 1.8), (6, 4, 1.4), 80), hangar=('hangar', (6, -12, 2.0), (-3, 8, 5), 80), market=('market_hall', (0, -9, 1.8), (-9, 2, 2), 80), market2=('market_hall', (-4, 0, 1.8), (-16, 1, 2.6), 80),
    inn=('inn', (3.5, -12, 1.8), (-1, -5, 2), 75))


def rooms(names=None, name='room', which=0, gap=3.2):
    """into the open shops and halls, from places given in each house's own measure (metres, y runs into the house)"""
    P = [b for b in json.load(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'ArtCollection/Environment/City/city_plan.json')))['buildings']]
    steps, t = [(3.5, dl.calm(0))], 4.5
    for n in names or ROOMS:
        m, eye, to, fov = ROOMS[n]
        L = [b for b in P if b['m'] == m]
        b = L[which % len(L)]
        f = unreal.Transform(unreal.Vector((1400 + b['x']) * 100, (30 + b['y']) * 100, b['z'] * 100), unreal.Rotator(roll=0, pitch=0, yaw=b['yaw']))
        e, g = (f.transform_location(unreal.Vector(*[q * 100 for q in v])) for v in (eye, to))

        def go(e=e, g=g, fov=fov):
            stand(((e.x / 100, e.y / 100, 2), (g.x / 100, g.y / 100, 2), fov))()
            p.R['eye'].set_actor_location_and_rotation(e, unreal.MathLibrary.find_look_at_rotation(e, g), False, True)
        steps += [(t, go), (t + gap - .5, lambda n=n: p.cmd('HighResShot 1600x900 filename=%s_%s' % (name, n)))]
        t += gap
    _go(steps + [(t + .3, lambda: p.throttle(True))])
    return t


def sitters(kinds=('STOOL', 'SIT'), n=2, name='sitter'):
    """steps up from behind to people who sit, and speaks to them: their faces must be seen, not their backs"""
    say = lambda s: p.LOG.append('%.1f %s' % (p.R['t'], s))
    H = {'used': set()}

    def near(kind):
        def f():
            d = unreal.load_asset('/Game/DragonsHeaven/City/DA_DH_City')
            k, o = getattr(unreal.DHSpot, kind), p.me().get_actor_location()
            for i, s in sorted(((i, s) for i, s in enumerate(d.spots) if s.kind == k and i not in H['used'] and crowd().is_spot_taken(i)), key=lambda x: (x[1].at - o).length()):
                H['used'].add(i)
                r = math.radians(s.yaw)
                q = s.at - unreal.Vector(math.cos(r), math.sin(r), 0) * 120
                p.me().set_actor_location(q + unreal.Vector(0, 0, 110), False, True)
                p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=s.yaw), True)
                p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=s.yaw))
                return say('%s %d' % (kind, i))
            say('nobody sits on a %s' % kind)
        return f
    steps, t = [(4.0, p.on_foot), (7.0, walk_to('bazaar'))], 10.0
    for kind in kinds:
        for i in range(n):
            steps += [(t, near(kind)), (t + 2.5, lambda: say(crowd().talk_to_nearest())), (t + 5.5, p.shot('%s_%s_%d' % (name, kind.lower(), i))), (t + 6, lambda: say(crowd().ask(unreal.DHTalkTopic.FAREWELL)))]
            t += 9.5
    _go(steps + [(t, lambda: p.throttle(True))])
