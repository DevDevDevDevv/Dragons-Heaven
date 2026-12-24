"""Walks through the Imperial airship and its station, before and after they are beautiful. The way is the one of the plan.

    import dh_aboard_test as a
    a.look()            # pictures of the station and of the great rooms, and what is there
    a.walk('main')      # she goes the whole main way to the archive, in the pace of a run; every place where she sticks is named
    a.walk('escape')    # and so for each route of airship.json: engineers, starboard, above, escape, escapeport, escapeladder
    a.walk('cargo')     # and the ways into the station: cargo, pipe, gap, gate, front
    a.ways(), a.inways()    # all of them, one test each, for the shared run
    a.lifts()           # up and down on both lifts
    a.people()          # who is there, who walks, who is stuck, for a minute in the busiest rooms
Pictures: Saved/Screenshots/WindowsEditor/ship_*.png"""
import json
import math
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, go
from dh_interact_test import check

PLAN = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Content/DragonsHeaven/Data/airship.json', encoding='utf-8'))
ROOM = {r['id']: r for r in PLAN['rooms']}
PLACE = {q['id']: q for q in PLAN['places']}
V = unreal.Vector
W = {}


def ship():
    return unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHAirship)


def station():
    return unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHStation)


def part(on, cls):
    return on.get_component_by_class(cls) if on else None


def world(x, y, z, on=None):
    return unreal.MathLibrary.transform_location((on or ship()).get_actor_transform(), V(x * 100, y * 100, z * 100))


def local(on=None):
    a = p.me().get_actor_location()
    q = unreal.MathLibrary.inverse_transform_location((on or ship()).get_actor_transform(), a)
    return q.x / 100, q.y / 100, q.z / 100 - .96


def put(x, y, z, yaw=0.0, pitch=-6.0, on=None):
    def f():
        o = on() if on else ship()
        y0 = o.get_actor_rotation().yaw
        p.me().set_actor_location(world(x, y, z + 1.0, o), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=y0 + yaw))
    return f


def build(what='all'):
    return [(1.6, i.clear), (2.0, lambda: p.cmd('dh.Aboard ' + what)), (2.4, put(72, -6, 5))]


def told():
    for on in (station(), ship()):
        f, c = part(on, unreal.DHShipFrame), part(on, unreal.DHShipCrew)
        say('%s | %s' % (f.report() if f else 'no frame', c.report() if c else 'no crew'))


def stands(name, z):
    def f():
        x, y, h = local()
        check(abs(h - z) < .5, 'stands in %s: %.1f %.1f %.1f, floor %.1f' % (name, x, y, h, z))
    return f


VIEWS = [('hold', 66, -6, 5, 0, 8), ('hold_above', 88, 24, 32, -60, -30), ('cargo', 18, -24, 5, 40, 0), ('engine', -40, -22, 5, 160, 6), ('engine_above', -66, 0, 32, 180, -28), ('mess', -26, -24, 20, 40, -4), ('crewhall', 10, 20, 26, -150, -6),
         ('drawing', 6, -10, 32, -20, -6), ('trophy', 12, -40, 32, -90, 6), ('library', 40, -50, 38, 20, -4), ('research', -8, 0, 38, 90, -4), ('archive', -24, 0, 38, 180, 4), ('command', 72, 0, 46, 0, -2), ('garden', 12, -40, 46, -90, 4),
         ('promenade', 40, 60, 38, 20, -4), ('dome', 56, 57, 66, 0, -6), ('roof', -70, 0, 72, 0, -8)]


def look():
    s = build()
    t = 6.0
    for n, x, y, z, yaw, pitch in VIEWS:
        s += [(t, put(x, y, z, yaw, pitch)), (t + 1.3, stands(n, z)), (t + 1.4, p.shot('ship_' + n))]
        t += 2.2
    st = PLAN['station']
    for n, x, y, yaw in (('station_gate', 0, st['half'][1] - 20, -90), ('station_middle', -st['half'][0] * .5, 0, 0)):
        s += [(t, put(x, y, 0, yaw, 0, station)), (t + 1.4, p.shot('ship_' + n))]
        t += 2.2
    go(s + [(t, told), (t + .4, p.note('end'))])


def walk(which, crew=False, pace=1.5):
    """she runs along the points of a route; a ladder or a lift on the way is taken for granted. Without crew nobody stops her: then only the ship itself can"""
    route = next((r for r in PLAN['routes'] if r['id'] == which), None)
    on = ship if route else station
    route = route or next(r for r in PLAN['station']['routes'] if r['id'] == which)
    P = route.get('walk') or route['points']            # the station's have no heights: she stands on what is there
    W.update(at=1, stuck=0.0, last=None, sticks=[], jumps=0, done=False, t=0.0, far=0.0)

    def step(dt):
        if W['done'] or not p.world() or not on():
            return
        me = p.me()
        x, y, z = local(on())
        while W['at'] < len(P) and math.dist((x, y), P[W['at']][:2]) < .55 and (len(P[W['at']]) < 3 or abs(z - P[W['at']][2]) < 1.2):
            W['at'] += 1
        if W['at'] >= len(P):
            W['done'] = True
            return
        a, b = [(list(q) + [z])[:3] for q in (P[W['at'] - 1], P[W['at']])]
        W['t'] += dt
        if math.dist(a[:2], b[:2]) < .3 and abs(a[2] - b[2]) > 1:                                # straight up or down: a ladder, a lift
            W['jumps'] += 1
            if any(math.dist(b[:2], q['at']) < 1 for q in PLAN.get('lifts', ())) and W['at'] + 1 < len(P):     # its plate stayed below: out through the gate at once
                W['at'] += 1
                b = (list(P[W['at']]) + [b[2]])[:3]
            me.set_actor_location(world(b[0], b[1], b[2] + 1.0, on()), False, True)
            W['at'] += 1
            return
        d = world(*b, on()) - me.get_actor_location()
        n = math.hypot(d.x, d.y) or 1
        me.add_movement_input(V(d.x / n, d.y / n, 0), 1.0, True)
        me.get_movement_component().set_editor_property('max_walk_speed', 620)
        yaw = math.degrees(math.atan2(d.y, d.x))
        r = p.pc().get_control_rotation()
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=r.yaw + max(-6, min(6, (yaw - r.yaw + 180) % 360 - 180))))
        if W['last'] and math.dist((x, y, z), W['last']) < .012:
            W['stuck'] += dt
        else:
            W['stuck'] = max(0.0, W['stuck'] - dt)
        W['far'] += math.dist((x, y, z), W['last']) if W['last'] else 0
        W['last'] = (x, y, z)
        if W['stuck'] > 1.5:
            r = next((q['id'] for q in PLAN['rooms'] if q['box'][0] <= x <= q['box'][2] and q['box'][1] <= y <= q['box'][3] and q['z'] - 1 < z < q['z'] + q['h']), 'between rooms')
            W['sticks'].append('%s at %.1f %.1f %.1f on the way to %.1f %.1f %.1f' % (r, x, y, z, *b))
            W['stuck'] = 0.0
            me.set_actor_location(world(b[0], b[1], b[2] + 1.0, on()), False, True)
            W['at'] += 1

    def alone():
        c = part(on(), unreal.DHShipCrew)
        if c and not crew:
            c.set_component_tick_enabled(False)

    def begin():
        p.cmd('slomo %.2f' % pace)
        W['h'] = unreal.register_slate_post_tick_callback(step)

    def end():
        unreal.unregister_slate_post_tick_callback(W['h'])
        p.cmd('slomo 1')
        for q in W['sticks']:
            check(False, '%s sticks in %s' % (which, q))
        check(W['done'], '%s: %d of %d points, %.0f m of %.0f in %.0f s, %d ladders or lifts' % (which, W['at'], len(P), W['far'], route['length'], W['t'], W['jumps']))
        told()
    secs = route['length'] / (4.6 * pace) + 12
    a = (list(P[0]) + [0])[:3]
    s = build('ship' if on == ship else 'station') + [(2.05, alone), (3.4, put(*a, on=on)), (4.6, begin)]
    s += [(4.6 + k * secs / 7, p.shot('ship_walk_%s_%d' % (which, k))) for k in range(1, 7)]
    go(s + [(4.6 + secs, end), (5.0 + secs, p.note('end'))])


def _named(which):
    f = lambda: walk(which)
    f.long = 220 if any(r['id'] == which for r in PLAN['routes']) else 110
    return f


def ways():
    return [_named(r['id']) for r in PLAN['routes']]


def inways():
    return [_named(r['id']) for r in PLAN['station']['routes']]


def lifts():
    s, t = build('ship'), 4.0
    for k, l in enumerate(PLAN['lifts']):
        x, y = l['at']
        s += [(t, put(x, y, l['floors'][0], -90))]
        t += 1.0
        for n, z in enumerate(l['floors'][1:], 1):
            ride = (z - l['floors'][n - 1]) / l['speed'] + 3.5
            s += [(t, (lambda k=k, n=n: part(ship(), unreal.DHShipFrame).call_lift(k, n))), (t + ride, stands('%s lift' % l['id'], z))]
            t += ride + .2
        s += [(t, p.shot('ship_lift_%d' % k))]
        t += .6
    go(s + [(t, told), (t + .3, p.note('end'))])


def people():
    s, t = build(), 5.0
    for n, x, y, z in (('mess', -26, -24, 20), ('crewhall', 10, 20, 26), ('research', -8, 0, 38), ('command', 72, 0, 46), ('hold', 66, -6, 5)):
        s += [(t, put(x, y, z, 30)), (t + 9, p.shot('ship_people_' + n)), (t + 10, told)]
        t += 11
    go(s + [(t, p.note('end'))])
