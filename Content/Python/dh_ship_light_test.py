"""Light in the airship: the rooms of dev's play test and one of each kind, by day and by night, over her shoulder, with the time of a picture and which lamps burn.
Saved/Team/turn/light.py. Pictures: Saved/Pics/li_<hour>_<place>.png. Tuning without a build: Content/DragonsHeaven/Data/ship_light.json, then 'dh.Ship light'."""
import unreal
import dh_play as p
import dh_ship_test as s

# where she stands (metres in the ship, feet) and where she looks
SPOTS = [('hold', (80, 14, 5), -20), ('stairs1', (65, 15, 5), 60), ('cargo_up', (58.5, -20, 12), 160), ('cargo_far', (30, 2, 5), 160), ('stairs2', (71.5, -5, 20), 20), ('checkpoint', (66, 6, 20), 150),
         ('gangway', (50, 0, 20), 180), ('ammo', (-14, 8, 5), 45), ('barracks', (0, 60, 26), 60), ('sickbay', (60, 20, 26), 150), ('lab', (30, 14, 32), 30), ('engine', (-40, 0, 5), 180),
         ('chapel', None, 0), ('promenade', (45, 44, 38), 60), ('archive', (-30, 0, 38), 180), ('command', (75, -8, 46), 20)]
M = {}


def _spot(name, at):
    if at:
        return at
    import json, os
    o = json.load(open(os.path.join(unreal.Paths.project_content_dir(), 'DragonsHeaven/Data/airship.json'), encoding='utf-8'))
    r = next(r for r in o['rooms'] if r['id'] == name)
    return r['box'][0] + 5, (r['box'][1] + r['box'][3]) / 2, r['z']


def look(hours=(11, 21), spots=None, gpu=('cargo_up',)):
    st, t = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour %s' % hours[0])), (.2, s.cmd('dh.Ship come')), (.3, s.cmd('r.ProfileGPU.ShowUI 0')), (.6, s.cmd('dh.Aboard ship')), (2, s.put(80, 14, 5))], 12.

    def begin():
        M.update(t=p.R['t'], n=p.R['frames'])

    def told(h, n):
        def f():
            print('LIGHT %s %s: %.1f ms a picture' % (h, n, 1000 * (p.R['t'] - M['t']) / max(p.R['frames'] - M['n'], 1)))
            s.say()
        return f
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        t += .5
        for n, at, yaw in SPOTS:
            if spots and n not in spots:
                continue
            st += [(t, s.put(*_spot(n, at), yaw=yaw)), (t + 1.4, begin), (t + 2.6, told(h, n)), (t + 2.7, p.pic('li_%s_%s' % (h, n)))]
            if h == hours[-1] and n in gpu:
                st += [(t + 3.2, s.cmd('ProfileGPU'))]
                t += 1.
            t += 3.2
    p.run(st + [(t, s.say)], watch=s.where, every=5.0)


def hit(x, y, z, yaw, name='NS_DH_HitHard'):
    """a shot on the wall before her, without a gun: the effect sprays along its own X, back at her"""
    def f():
        a = s.ship()
        at = unreal.MathLibrary.transform_location(a.get_actor_transform(), unreal.Vector(x * 100, y * 100, z * 100))
        unreal.NiagaraFunctionLibrary.spawn_system_at_location(p.world(), unreal.load_asset('/Game/DragonsHeaven/FX/' + name), at, unreal.Rotator(yaw=a.get_actor_rotation().yaw + yaw))
    return f


def aloft(hour=21, spots=('hold', 'cargo_up', 'cargo_far', 'engine', 'lab'), csv='lab'):
    """the same in flight, with the hatches shut: what was corrected, what a picture costs there, and shots on steel"""
    st, t = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour %s' % hour)), (.2, s.cmd('dh.Ship come')), (.3, s.cmd('r.ProfileGPU.ShowUI 0')), (.6, s.cmd('dh.Aboard ship')), (2, s.put(80, 14, 5)), (9, s.cmd('dh.Ship off')), (10, s.cmd('dh.Ship skip 66'))], 14.

    def begin():
        M.update(t=p.R['t'], n=p.R['frames'])

    def told(n):
        return lambda: print('ALOFT %s: %.1f ms a picture' % (n, 1000 * (p.R['t'] - M['t']) / max(p.R['frames'] - M['n'], 1)))
    for n, at, yaw in SPOTS:
        if n not in spots:
            continue
        st += [(t, s.put(*_spot(n, at), yaw=yaw)), (t + 1.6, begin), (t + 3.2, told(n)), (t + 3.3, s.say), (t + 3.4, p.pic('lf_%s' % n))]
        t += 4.
        if n == csv:
            st += [(t, s.cmd('csvprofile start')), (t + 3, s.cmd('csvprofile stop')), (t + 4, s.cmd('ProfileGPU'))]
            t += 5.
    # steel: the wall at the end of the gangway's side, three shots, seen close by
    st += [(t, s.eye(46, 0, 21.6, 90, 0, 60))]
    for k, at in enumerate((.02, .08, .2, .45)):
        st += [(t + 2 + k * 1.5, hit(46, 2.85, 21.6, -90)), (t + 2 + k * 1.5 + at, p.pic('lf_hit%d' % k))]
    p.run(st + [(t + 9, s.say), (t + 9.2, s.mine)], watch=s.where, every=5.0)


def record(hour=21):
    """which function costs what aboard, with the crew awake around her: Saved/Team/agent6/crew.utrace. Read it with Saved/Team/agent6/trace.sh"""
    out = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent6/crew.utrace'
    x = next(at for n, at, yaw in SPOTS if n == 'lab')
    p.run([(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour %s' % hour)), (.2, s.cmd('dh.Ship come')), (.6, s.cmd('dh.Aboard ship')), (2, s.put(80, 14, 5)), (9, s.cmd('dh.Ship off')), (10, s.cmd('dh.Ship skip 66')), (13, s.put(*x, yaw=30)),
           (16, s.cmd('stat namedevents')), (16.5, s.cmd('Trace.File "%s" cpu,frame' % out)), (20.5, s.cmd('Trace.Stop')), (21, s.cmd('stat namedevents')), (22, s.say), (22.1, s.cmd('dh.Aboard report'))], watch=s.where, every=5.0)


def cruise(hour=21, spots=('hold', 'cargo_far', 'checkpoint', 'lab')):
    """over the sea, where the ship stands still and the mission is played: what a picture costs in four rooms, a csv for each (Saved/Team/agent6/costs.py 5), then one docked"""
    st, t = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour %s' % hour)), (.2, s.cmd('dh.Ship come')), (.3, s.cmd('r.ProfileGPU.ShowUI 0')), (.6, s.cmd('dh.Aboard ship')), (2, s.put(80, 14, 5)),
             (9, s.cmd('csvprofile start')), (11, s.cmd('csvprofile stop')), (12, s.cmd('dh.Ship off')), (13, s.cmd('dh.Ship skip 200'))], 20.
    for n, at, yaw in SPOTS:
        if n in spots:
            st += [(t, s.put(*_spot(n, at), yaw=yaw)), (t + 2, s.cmd('csvprofile start')), (t + 4, s.cmd('csvprofile stop')), (t + 4.6, s.say), (t + 4.7, p.pic('lc_%s' % n))]
            t += 6.
    p.run(st + [(t, s.cmd('ProfileGPU')), (t + 1.5, s.cmd('dh.Aboard report'))], watch=s.where, every=5.0)


def rest(room='hold', hours=(11, 21), spots=('hold', 'checkpoint')):
    """over the sea, each view twice: with the sun and its shadow while `room` is in sight, and without (Data/ship_light.json: sky or ways). Leaves the file as it was"""
    import json, os
    path = os.path.join(unreal.Paths.project_content_dir(), 'DragonsHeaven/Data/ship_light.json')
    old = open(path, encoding='utf-8', newline='').read()

    def lay(without):
        def f():
            o = json.loads(old)
            for k in ('sky', 'ways'):
                o[k] = [r for r in o[k] if r != room]
            o['ways' if without else 'sky'].append(room)
            open(path, 'w', encoding='utf-8', newline='').write(json.dumps(o))
            unreal.SystemLibrary.execute_console_command(p.world(), 'dh.Ship light')
        return f

    def back():
        open(path, 'w', encoding='utf-8', newline='').write(old)
        unreal.SystemLibrary.execute_console_command(p.world(), 'dh.Ship light')
    st, t = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour %s' % hours[0])), (.2, s.cmd('dh.Ship come')), (.6, s.cmd('dh.Aboard ship')), (2, s.put(80, 14, 5)), (8, s.cmd('dh.Ship off')), (9, s.cmd('dh.Ship skip 200'))], 16.

    def begin():
        M.update(t=p.R['t'], n=p.R['frames'])

    def told(what):
        return lambda: print('REST %s: %.1f ms a picture' % (what, 1000 * (p.R['t'] - M['t']) / max(p.R['frames'] - M['n'], 1)))
    for h in hours:
        st.append((t, s.cmd('dh.Hour %s' % h)))
        for n, at, yaw in SPOTS:
            if n in spots:
                st.append((t, s.put(*_spot(n, at), yaw=yaw)))
                for w in (False, True):
                    what = '%s_%s_%s' % (h, n, 'without' if w else 'with')
                    st += [(t + .1, lay(w)), (t + 2.6, begin), (t + 4.2, told(what)), (t + 4.3, p.pic('lr_' + what))]
                    t += 5.
    p.run(st + [(t, back), (t + .5, s.say)], watch=s.where, every=5.0)


def spy(test, *at):
    """runs another test and listens in on it: at so many seconds after its start a csv for 4 s, the costs on the graphics card, and a recording of 3 s
    (Saved/Team/agent6/spy_<name>_<n>.utrace); read with costs.py, gpu.py and trace.sh"""
    import time
    out = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent6/spy_%s_%d.utrace'

    def go():
        k = lambda c: (lambda: unreal.SystemLibrary.execute_console_command(p.world(), c))
        todo, since, h = [], time.time(), {}
        for n, a in enumerate(at):
            todo += [(a, k('csvprofile start')), (a + 4, k('csvprofile stop')), (a + 5, k('r.ProfileGPU.ShowUI 0')), (a + 5.1, k('ProfileGPU')), (a + 5.2, lambda: print('SPY', s.ship().report() if s.ship() else 'no ship')),
                     (a + 8, k('stat namedevents')), (a + 8.3, k('Trace.File "%s" cpu,frame' % (out % (test.__name__, n)))), (a + 11.3, k('Trace.Stop')), (a + 11.6, k('stat namedevents'))]

        def tick(dt):
            if todo and time.time() - since >= todo[0][0]:
                f = todo.pop(0)[1]
                if p.world():
                    try:
                        f()
                    except Exception as e:
                        print('SPY', e)
            if not todo:
                unreal.unregister_slate_post_tick_callback(h['h'])
        h['h'] = unreal.register_slate_post_tick_callback(tick)
        return test()
    go.long = getattr(test, 'long', 200) + 20
    return go
