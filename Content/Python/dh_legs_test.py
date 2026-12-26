"""Avocet on foot, measured in every frame: jumps, landings, turns, reversals, starts, stops, dunes, and how it goes with a fight.
    import dh_legs_test as l; l.flat() | l.drops() | l.dunes() | l.fight()          (each a part of a turn: TESTS = [l.flat, ...])
Rows are kept in Saved/Team/agent5/legs/<part>.json, so that two builds can be laid side by side. Pictures only with l.PICS = True: legs_<part>_<name>."""
import json
import math
import os
import unreal
import dh_play as p
import dh_duel_test as d
from dh_watch_test import go

OUT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent5/legs/'
FLAT = (0, -40000)
PICS = False
TAG = ''
R = []


def _row():
    a = p.me()
    if not a:
        return
    v, at = a.get_velocity(), a.get_actor_location()
    m = a.character_movement
    say = a.report_legs() if hasattr(a, 'report_legs') else ''
    R.append((round(unreal.GameplayStatics.get_time_seconds(p.world()), 4), at.x, at.y, at.z, v.x, v.y, v.z, a.get_actor_rotation().yaw, int(m.is_falling()), a.mesh.get_socket_location('head').z - at.z, say,
              unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location().z))


def _part(name, at, course, tell, long, up=0., first=(), yaw=0.):
    H = {}

    def tick(dt):
        if not p.world():
            unreal.unregister_slate_post_tick_callback(H.pop('t'))
        elif H.get('on'):
            _row()

    def seat():
        a = p.me()
        a.set_actor_location(unreal.Vector(at[0], at[1], d.ground(*at) + 90 + up), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))

    def on():
        R.clear()
        H.update(on=True, t0=unreal.GameplayStatics.get_time_seconds(p.world()))

    def off():
        H['on'] = False
        rows = [(round(r[0] - H['t0'], 4),) + r[1:] for r in R]
        os.makedirs(OUT, exist_ok=True)
        json.dump(rows, open(OUT + name + TAG + '.json', 'w'))
        try:
            tell(rows)
        except Exception as e:
            p.LOG.append('WRONG the sum of %s: %r' % (name, e))
    H['t'] = unreal.register_slate_post_tick_callback(tick)
    s = [(1.9, p.on_foot), (2.4, seat)] + list(first) + [(3.9, on)]
    for q in course:
        t, what = q[0] + 4., q[1]
        s.append((t, what if callable(what) else p.key(what, q[2])))
        if PICS and len(q) > 3:
            s += [(t + b, p.pic('legs_%s_%s' % (name, n))) for n, b in q[3]]
    go(sorted(s + [(4. + long, off)], key=lambda x: x[0]))


def _flights(rows):
    """every stretch in the air: when, how long, how high, how far, what she came down with"""
    o, i = [], 0
    while i < len(rows):
        if rows[i][8] and i:
            j = i
            while j < len(rows) - 1 and rows[j][8]:
                j += 1
            a, b = rows[i - 1], rows[j]
            z = [r[3] for r in rows[i - 1:j + 1]]
            o.append((a[0], b[0] - a[0], max(z) - a[3], max(z) - b[3], math.hypot(b[1] - a[1], b[2] - a[2]), min(r[6] for r in rows[i:j + 1]), z.index(max(z)) and rows[i - 1 + z.index(max(z))][0] - a[0]))
            i = j
        i += 1
    return o


def _speed(r):
    return math.hypot(r[4], r[5])


def _off(a, b):
    return (b - a + 180) % 360 - 180


def ok(good, text):
    p.LOG.append(('ok    ' if good else 'WRONG ') + text)


def flat():
    """walks, runs, sprints, stops, turns, turns right round, jumps standing, running, sprinting"""
    c = [(.2, 'W+LeftControl', 1.2), (2.2, 'W', 1.4, [('stop', 1.5)]), (4.6, 'W+LeftShift', 1.8, [('sprintstop', 1.95)]), (7.4, 'S', .9, [('turnback', .12)]), (8.36, 'W', .9, [('pivot', .1), ('pivot2', .22)]), (9.32, 'D', .8), (10.16, 'A', .8, [('pivot3', .12)]),
         (12., 'SpaceBar', .1, [('up', .14), ('top', .34), ('down', .56), ('land', .72)]), (13.6, 'W', 1.9), (14.6, 'SpaceBar', .1, [('runup', .14), ('runtop', .32), ('runland', .64)]), (16.6, 'W+LeftShift', 2.4), (18., 'SpaceBar', .1, [('sprinttop', .3), ('sprintland', .64)]),
         (20., 'SpaceBar', .1), (20.62, 'SpaceBar', .1)]

    def tell(rows):
        for t, long, up, down, far, v, rise in _flights(rows):
            p.LOG.append('JUMP at %.2f: %.2f s in the air (%.2f up), %.0f cm high, %.0f cm down, %.0f cm far, down with %.0f cm/s' % (t, long, rise, up, down, far, -v))
        for n, a, b in (('walk', .2, 2.1), ('run', 2.2, 4.5), ('sprint', 4.6, 7.75)):
            q = [r for r in rows if a <= r[0] < b]
            if len(q) < 20:
                ok(False, '%s: too few pictures' % n)
                continue
            top = max(map(_speed, q))
            up = next(r[0] for r in q if _speed(r) > .9 * top) - q[0][0]
            last = max(i for i, r in enumerate(q) if _speed(r) > .97 * top)
            end = next((i for i in range(last, len(q)) if _speed(q[i]) < 8), None)
            if end is None:
                ok(False, '%s: never stands' % n)
                continue
            way = math.hypot(q[end][1] - q[last][1], q[end][2] - q[last][2])
            h = [r[9] for r in q[end:]]
            p.LOG.append('PACE %s: %.0f cm/s after %.2f s; stands after %.2f s and %.0f cm, head goes %.1f cm after that' % (n, top, up, q[end][0] - q[last][0], way, max(h) - min(h)))
        for n, a, b in (('right round from standing', 7.4, 8.3), ('reversal S to W', 8.36, 9.3), ('W to D', 9.32, 10.1), ('reversal D to A', 10.16, 11.)):
            q = [r for r in rows if a <= r[0] < b]
            if len(q) < 20:
                continue
            to = q[-6][7]
            e = next((r[0] - q[0][0] for r in q if abs(_off(r[7], to)) < 12), -1)
            rate = max(abs(_off(q[i][7], q[i + 1][7])) / max(q[i + 1][0] - q[i][0], .001) for i in range(len(q) - 1))
            aside = sum(1 for r in q if _speed(r) > 120 and abs(_off(r[7], math.degrees(math.atan2(r[5], r[4])))) > 75) / len(q)
            z = next((r[0] - q[0][0] for r in q if r[0] - q[0][0] > .1 and _speed(r) > .85 * max(map(_speed, q[len(q) // 2:]))), -1)
            p.LOG.append('TURN %s: faces there after %.2f s, at most %.0f deg/s, at pace after %.2f s, %.0f %% of it sideways or backwards' % (n, e, rate, z, 100 * aside))
        last = [r[10] for r in rows if r[10]]
        p.LOG.append('AT THE END %s' % (last[-1] if last else 'no legs'))
    _part('flat', FLAT, c, tell, 22.)


def drops():
    """comes down from 1.5, 3, 6 and 11 m, standing and running"""
    def lift(up):
        def f():
            a = p.me()
            at = a.get_actor_location()
            a.set_actor_location(unreal.Vector(at.x, at.y, d.ground(at.x, at.y) + 90 + up), False, True)
        return f
    c = [(.2, lift(150)), (2., lift(300)), (4., lift(600), 0, [('fall', .5), ('heavy', .78), ('heavy2', 1.)]), (6.6, lift(1100)), (9.4, 'W+LeftShift', 2.6), (10.4, lift(300), 0, [('deeprun', .62)]), (12.6, 'W+LeftShift', 2.8), (13.6, lift(600), 0, [('hardrun', .8)])]

    def tell(rows):
        for t, long, up, down, far, v, rise in _flights(rows):
            q = [r for r in rows if r[0] >= t + long]
            lost = next((r[0] - q[0][0] for r in q if _speed(r) > 420), None)
            said = next((r[10] for r in q if ' land ' in r[10]), '')
            p.LOG.append('DROP at %.2f: %.0f cm in %.2f s, down with %.0f cm/s%s; %s' % (t, down, long, -v, ', at a run again after %.2f s' % lost if lost is not None and t > 9 else '', said[said.find('land'):said.find('turn')]))
            cam = [r[11] - r[3] for r in q[:60]]
            p.LOG.append('     the view gives %.1f cm' % (cam[-1] - min(cam) if cam else 0))
        ok(len(_flights(rows)) >= 6, 'came down from every height')
    _part('drops', FLAT, c, tell, 17.)


def dunes():
    """runs and sprints over the ground as it lies, across it and back, jumps on it"""
    c = [(.2, 'W', 4.), (4.4, 'W+LeftShift', 4.), (8.6, 'S', 3.), (11.8, 'D+LeftShift', 3.), (13., 'SpaceBar', .1), (15., 'A', 2.)]

    def tell(rows):
        air = _flights(rows)
        short = [f for f in air if f[2] < 40]
        z = [r[3] for r in rows]
        ok(len(short) < 4, 'off the ground without a jump %d times, %.2f s in all; the ground goes %.0f cm up and down' % (len(short), sum(f[1] for f in short), max(z) - min(z)))
        far = math.hypot(rows[-1][1] - rows[0][1], rows[-1][2] - rows[0][2])
        slow = [r for r in rows if 1. < r[0] < 4 and _speed(r) < 250]
        ok(not slow, 'held up while running straight in %d pictures' % len(slow))
        p.LOG.append('DUNES ends %.0f cm from the start' % far)
    _part('dunes', (9000, -52000), c, tell, 17.5)


def fight():
    """strikes out of a run, dodges, jumps and strikes, stops beside somebody, with a gun and without"""
    def foe():
        a = p.me()
        at = a.get_actor_location()
        x, y = at.x + 420, at.y
        f = p.bench().spawn_fighter(0) if hasattr(p.bench(), 'spawn_fighter') else None
        if f:
            f.set_actor_location(unreal.Vector(x, y, d.ground(x, y) + 90), False, True)
        p.bench().set_invulnerable(True)
    c = [(.2, 'W', .7), (.8, 'LeftMouseButton', .1), (2.2, 'W+LeftShift', 1.), (2.9, 'LeftAlt', .1), (4.4, 'W', 1.2), (4.9, 'SpaceBar', .1), (5.2, 'LeftMouseButton', .1), (6.6, 'S', .8), (7.5, 'Two', .1), (8.6, 'W', 1.6), (9., 'RightMouseButton', 1.4), (9.5, 'LeftMouseButton', .1), (11., 'W+LeftShift', 1.2), (11.6, 'SpaceBar', .1), (13., 'One', .1)]

    def tell(rows):
        ok(max(map(_speed, rows)) < 1100, 'fastest %.0f cm/s' % max(map(_speed, rows)))
        ok(_speed(rows[-1]) < 10 and not rows[-1][8], 'stands at the end')
        for f in _flights(rows):
            p.LOG.append('JUMP at %.2f: %.2f s, %.0f cm high' % (f[0], f[1], f[2]))
    _part('fight', FLAT, c, tell, 15., first=[(3., foe)])


for f in (flat, drops, dunes, fight):
    f.long = 75
