"""On something that moves: what a ship in flight asks of cover, falls, takedowns and bodies, tried before there is a ship.

    import dh_moving_test as m; m.cover()      also m.fallen(), m.bodies(), m.shots()

A deck 40 by 40 m hangs 90 m over the main avenue and goes ahead at 10 m a second, swaying a little. It is one of the invisible walls from
the edge of the world, borrowed for as long as play lasts, and so are the things on it."""
import math
import unreal
import dh_play as p
import dh_watch_test as w
import dh_cover_test as c
import dh_ship_test as s
from dh_storm_test import say

HIGH = 9000.0
D = {}


def block(i, x, y, z, sx, sy, sz):
    """middle and size in cm, from the middle of the top of the deck"""
    a = c.walls()[i]
    m = a.static_mesh_component
    m.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.set_actor_hidden_in_game(False)
    m.set_editor_property('hidden_in_game', False)
    m.set_visibility(True)
    m.set_collision_profile_name('BlockAll')
    m.set_material(0, unreal.load_asset('/Engine/BasicShapes/BasicShapeMaterial'))
    a.set_actor_scale3d(unreal.Vector(sx / 100, sy / 100, sz / 100))
    a.set_actor_location_and_rotation(unreal.Vector(D['x'] + x, D['y'] + y, D['z'] + z), unreal.Rotator(), False, True)
    return a


def sail(dt):
    if not p.world() or not D.get('deck'):
        unreal.unregister_slate_post_tick_callback(D['h'])
        D['h'] = None
        return
    now = unreal.GameplayStatics.get_time_seconds(p.world())
    t, D['t'] = now - D.get('t', now), now
    if t <= 0:
        return
    D['age'] += t
    v = min(D['age'] / 4.0, 1.0) * D['speed']
    a = D['deck'].get_actor_location()
    D['then'] = D['deck'].get_actor_transform()      # where it was in the frame that has just been played: she has not been carried any further yet
    D['deck'].set_actor_location_and_rotation(unreal.Vector(a.x + v * t, a.y, a.z + math.cos(D['age'] * .5) * 20 * t), unreal.Rotator(roll=0, pitch=0, yaw=6 * math.sin(D['age'] * .3)), False, False)


def deck(speed=1000.):
    def f():
        c.clear()
        D.update(x=c.AT[0] * 100, y=c.AT[1] * 100, z=c.base() + HIGH, speed=speed, age=0.0)
        D.pop('t', None)
        D.pop('then', None)
        d = block(0, 0, 0, -30, 4000, 4000, 60)
        low, tall = block(1, 150, 0, 52, 30, 520, 105), block(2, -400, 500, 130, 30, 420, 260)
        rule = unreal.AttachmentRule.KEEP_WORLD
        for a in (low, tall):
            a.attach_to_actor(d, '', rule, rule, rule, False)
        D['deck'], D['low'], D['tall'] = d, low, tall
        p.me().set_actor_location(unreal.Vector(D['x'], D['y'], D['z'] + 100), False, True)
        p.me().set_actor_rotation(unreal.Rotator(), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=0))
        D['h'] = unreal.register_slate_post_tick_callback(sail)
    return f


def on(a):
    """where somebody is, in the measures of the deck, cm"""
    q = D.get('then') or D['deck'].get_actor_transform()
    q.scale3d = unreal.Vector(1, 1, 1)
    return unreal.MathLibrary.inverse_transform_location(q, a.get_actor_location())


def mark(k, a=None):
    return lambda: D.__setitem__(k, on(a() if a else p.me()))


def still(k, most, what, a=None):
    def f():
        v = on(a() if a else p.me()) - D[k]
        say('%s  %s: moved %.0f cm on the deck, %.0f down' % ('ok   ' if v.length() < most else 'WRONG', what, v.length(), -v.z))
    return f


def way(what):
    return lambda: say('%s: the deck has gone %.0f m, she is at %s on it' % (what, (D['deck'].get_actor_location().x - D['x']) / 100, [round(q) for q in on(p.me()).to_tuple()]))


def cover(name='mc'):
    w.go([(2.0, deck()), (6.0, way('stands')), (6.1, mark('a')), (9.0, still('a', 25, 'she stands')), (9.2, p.key('Q')), (10.6, c.rep('behind the low one')), (10.7, c.expect('behind it', c.back_to('in low'))), (10.8, mark('b')), (10.9, p.shot(name + '_low')),
          (16.0, still('b', 12, 'she sits')), (16.1, c.expect('still behind it', c.back_to('in low'))), (16.2, p.key('RightMouseButton', 1.4)), (17.2, c.rep('looks over')), (17.25, p.shot(name + '_peek')), (17.3, c.expect('looks over it', lambda: 'peeks' in c.cover().report())),
          (18.6, p.key('D', 1.0)), (20.0, c.rep('along it')), (20.1, c.expect('along it', c.back_to('in low'))), (20.4, p.key('Q')), (21.4, c.expect('out by the key', lambda: not c.cover().is_in())), (21.6, way('over')), (22, lambda: say('over'))])


def fallen():
    """she falls in a fight and wakes up on the deck, and one who goes over the side comes back to it"""
    def die():
        unreal.GameplayStatics.apply_damage(p.me(), 9999, None, None, unreal.DamageType)

    def back(what):
        return lambda: say('%s  %s: %s, health %.0f' % ('ok   ' if abs(on(p.me()).z - 92) < 60 and p.me().vitals.is_alive() else 'WRONG', what, [round(q) for q in on(p.me()).to_tuple()], p.me().vitals.health))
    w.go([(2.0, deck()), (6.0, mark('a')), (7.0, die), (9.0, p.shot('mf_down')), (9.1, way('down'))] + [(10 + i, way('...')) for i in range(6)] + [(17, back('awake on the deck')), (17.5, p.shot('mf_up')), (18, lambda: say('over'))])


def bodies():
    """soldiers taken down on the roof of the airship in flight stay where they lie, are carried along and come to themselves. This needs the real
    ship: limbs that hang loose belong to physics, and it is the ship that takes them with it, no deck of the test does"""
    up = [(2.0, lambda: p.cmd('dh.Ship come')), (4.0, s.put(-68, 0, 72)), (5.0, lambda: p.cmd('dh.Ship off')), (6.0, lambda: p.cmd('dh.Ship skip 30')), (7.0, lambda: D.__setitem__('deck', s.ship()))]
    late = 6.0
    def men():
        b = p.bench()
        b.set_ai(False)
        b.spawn(0, 3)
        D['men'] = [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter)]
        q = D['deck'].get_actor_transform()
        q.scale3d = unreal.Vector(1, 1, 1)
        for i, a in enumerate(D['men']):
            a.set_actor_location(unreal.MathLibrary.transform_location(q, unreal.Vector(-6000, -500 + 400 * i, 7296)), False, True)
        say('%d soldiers' % len(D['men']))
    man = lambda i: lambda: D['men'][i]
    t_ = [(5.0, men), (7.0, mark('m0', man(0))), (7.0, mark('m1', man(1))), (7.0, mark('m2', man(2))), (9.0, still('m0', 25, 'a soldier stands', man(0))),
         (9.2, lambda: say('taken down: %s %s' % (D['men'][0].subdue(p.me(), False), D['men'][1].subdue(p.me(), True)))), (9.4, p.shot('mb_down')),
         (12.0, mark('l0', man(0))), (12.0, mark('l1', man(1))), (12.1, p.shot('mb_lies')), (16.0, still('l0', 40, 'the first lies', man(0))), (16.0, still('l1', 40, 'the second lies', man(1))),
         (16.2, lambda: say('%s  the first comes to himself' % ('ok   ' if D['men'][0].rise() else 'WRONG'))), (16.25, lambda: p.bench().set_ai(False)), (16.3, lambda: say('%s  the dead one does not' % ('ok   ' if not D['men'][1].rise() else 'WRONG'))),
         (17.5, mark('m0', man(0))), (17.6, p.shot('mb_up')), (20.0, still('m0', 25, 'and stands on the deck', man(0))), (20.2, lambda: say('over'))]
    # where the bodies themselves are, not only their actors
    for t in (12.2, 14.0, 15.9):
        t_.append((t, lambda: say('hips: %s' % [[round(q) for q in unreal.MathLibrary.inverse_transform_location(D['deck'].get_actor_transform(), a.mesh.get_socket_location('pelvis')).to_tuple()] for a in D['men'][:2]])))
    t_.append((15.8, lambda: say('the ship makes %.0f m/s' % (s.ship().get_pace() / 100))))
    w.go(sorted(up + [(t + late, f) for t, f in t_], key=lambda x: x[0]))


TESTS = [cover, fallen, bodies]


# ------------------------------------------------------------------ is it her, or is it only read at the wrong moment?
def _spread(name, rows):
    """rows: (seconds of the frame, where she is on what carries her). Says how far she truly went, and whether that hangs on the length of the frames"""
    if len(rows) < 20:
        say('WRONG %s: only %d frames read' % (name, len(rows)))
        return
    span = [max(r[1][k] for r in rows) - min(r[1][k] for r in rows) for k in range(3)]
    ms = [r[0] * 1000 for r in rows]
    say('%s  %s: %d frames of %.0f to %.0f ms, she went at most %.1f / %.1f / %.1f cm on it' % ('ok   ' if max(span) < 6 else 'WRONG', name, len(rows), min(ms), max(ms), *span))


def honest(name='mh'):
    """sits behind the low one of the moving deck, read before the deck is moved on: then she and the deck are of the same frame"""
    T = {'rows': [], 'on': False}

    def start():
        T['on'] = True
        real = globals()['sail']

        def first(dt):
            if T['on'] and p.world() and D.get('deck'):
                D['then'] = None
                T['rows'].append((dt, on(p.me()).to_tuple()))
            real(dt)
        unreal.unregister_slate_post_tick_callback(D['h'])
        D['h'] = unreal.register_slate_post_tick_callback(first)

    def stop():
        T['on'] = False
        _spread('the moving deck, 10 m/s', T['rows'])
    w.go([(2.0, deck()), (9.2, p.key('Q')), (10.6, c.rep('behind the low one')), (12.0, start), (13.5, lambda: p.cmd('t.MaxFPS 18')), (15.5, lambda: p.cmd('t.MaxFPS 0')), (17.5, stop), (18.0, p.shot(name))])


def aboard(name='ma', state='Climb'):
    """the same on the real airship in the air: behind the nearest thing of the hold that hides her"""
    import dh_airship_test as a
    import dh_shootout_test as so
    T = {'rows': [], 'h': None}

    def near():
        me = p.me()
        at = me.get_actor_location() - unreal.Vector(0, 0, 35)
        best = None
        for deg in range(0, 360, 10):
            d = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, deg))
            h = unreal.SystemLibrary.line_trace_single(p.world(), at, at + d * 1500, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [me], unreal.DrawDebugTrace.NONE, True)
            if h and abs(h.to_tuple()[7].z) < .3 and (best is None or h.to_tuple()[3] < best[0]):
                best = (h.to_tuple()[3], d)
        if not best:
            say('WRONG nothing to hide behind there')
            return
        T['d'] = best[1]
        say('the nearest thing is %.0f cm away' % best[0])
        me.set_actor_location(me.get_actor_location() + best[1] * max(best[0] - 60, 0), False, True)
        r = best[1].rotator()
        me.set_actor_rotation(r, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=r.yaw))

    def read(dt):
        if p.world() and p.me() and a.ship():
            q = a.ship().get_actor_transform()
            T['rows'].append((dt, unreal.MathLibrary.inverse_transform_location(q, p.me().get_actor_location()).to_tuple(), q.translation))

    def start():
        T['h'] = unreal.register_slate_post_tick_callback(read)

    def stop():
        unreal.unregister_slate_post_tick_callback(T['h'])
        R = T['rows']
        if len(R) > 2:
            say('the ship goes %.0f m/s' % ((R[-1][2] - R[0][2]).length() / 100 / max(sum(r[0] for r in R[1:]), .01)))
        _spread('the airship in the air', R)
        c.expect('still behind it', lambda: c.cover().is_in())()
    w.go([(2.4, a.at(state)), (2.8, a.safe()), (3.6, a.to(*so.OPEN['cargo'])), (5.0, near), (6.0, p.key('Q')), (7.6, c.rep('behind it')), (8.0, start), (10.0, lambda: p.cmd('t.MaxFPS 18')), (12.0, lambda: p.cmd('t.MaxFPS 0')), (14.0, stop), (14.2, p.shot(name))])
