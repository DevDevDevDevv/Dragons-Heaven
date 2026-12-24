"""Shooting and blows on the flying airship, by the player's own keys.

    import dh_ship_fight_test as f; f.climb()      also f.cruise(), f.melee(), f.calls()

climb and cruise: a soldier who does not move stands 18 m off on the roof; she sights with the mouse, no lock, and fires five times while the ship climbs or
flies. Every shot must land. melee: a soldier held by the lock 3.4 m off, one press must reach him, with fists and with the hook. calls: nothing comes aboard."""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_ship_test as s
from dh_storm_test import say

D = {}
DOWN = []


def arms():
    return p.me().get_component_by_class(unreal.DHArmsComponent)


def ok(what, right, more=''):
    say('%s  %s  %s' % ('ok   ' if right else 'WRONG', what, more))


def up(skip, x=-68, y=0, z=72):
    return [(2.0, lambda: p.cmd('dh.Ship come')), (4.0, s.put(x, y, z)), (5.0, lambda: p.cmd('dh.Ship off')), (6.0, lambda: p.cmd('dh.Ship skip %g' % skip))]


def man(dx, dy=0., health=100000.):
    """one soldier with his brain off, dx ahead of her in the ship's measures, cm"""
    def f():
        b = p.bench()
        b.set_ai(False)
        b.spawn(0, 1)
        a = [q for q in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if q.get_component_by_class(unreal.DHVitalsComponent).is_alive()]
        me = p.me().get_actor_location()
        a = sorted(a, key=lambda q: (q.get_actor_location() - me).length())
        D['man'] = a[0]
        way = p.me().get_actor_forward_vector()
        side = p.me().get_actor_right_vector()
        a[0].set_actor_location_and_rotation(me + way * dx + side * dy, unreal.MathLibrary.make_rot_from_x(way * -1), False, True)
        b.set_enemy_health(health)
        D['left'] = life()
    return f


def life():
    return D['man'].get_component_by_class(unreal.DHVitalsComponent).get_editor_property('health')


def draw(gun):
    def f():
        c = list(arms().get_editor_property('carried'))
        n = [i for i, q in enumerate(c) if q and q.get_editor_property('gun') == gun]
        say('she carries %s' % [q.get_name() for q in c if q])
        if not n:
            ok('something to %s with' % ('shoot' if gun else 'strike'), False)
            return
        arms().draw(n[0])
    return f


def lost(what, least=1.):
    def f():
        a, D['left'] = D['left'], life()
        ok(what, a - D['left'] >= least, 'took %.0f, %.0f cm off, the ship makes %.0f m/s' % (a - D['left'], (D['man'].get_actor_location() - p.me().get_actor_location()).length(), s.ship().get_pace() / 100 if s.ship() else 0))
    return f


def shots(skip, name):
    aim = p.look_at(lambda: D['man'], 15.)
    t = up(skip) + [(9.0, man(1800.)), (9.5, draw(True)), (11.5, p.key('RightMouseButton', 17.0)), (14.0, p.shot(name + '_aim'))]
    t += [(11.6 + 0.1 * i, aim) for i in range(165)]
    for i in range(5):
        at = 13.0 + i * 3.0
        t += [(at, p.key('LeftMouseButton')), (at + 0.15, p.shot('%s_shot%d' % (name, i))), (at + 0.9, lost('shot %d lands' % (i + 1)))]
    t.append((29.0, lambda: say('over')))
    w.go(sorted(t, key=lambda q: q[0]))


def climb():
    shots(6, 'sf_climb')


def cruise():
    shots(30, 'sf_cruise')


def blow(at, off, what, keys, least, name, pic=True):
    """she is set off cm from the soldier, holds him with the lock and strikes once"""
    def stand():
        a = D['man'].get_actor_location()
        q = D['man'].get_actor_forward_vector()
        p.me().set_actor_location_and_rotation(a + q * off, unreal.MathLibrary.make_rot_from_x(q * -1), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=p.me().get_actor_rotation().yaw))
        D['left'] = life()
    return [(at, stand), (at + 0.6, lock), (at + 1.2, p.key(keys)), (at + 3.0, lost(what, least))] + ([(at + 1.45, p.shot(name))] if pic else [])      # the picture makes one long frame in the middle of the run


def lock():
    k = p.me().get_component_by_class(unreal.DHLockOnComponent)
    if not k.get_target():
        k.toggle()
    ok('held by the lock', bool(k.get_target()))


def melee(skip=30):
    L, H = 'LeftMouseButton', 'F'
    t = up(skip) + [(9.0, man(340.)), (9.2, lambda: arms().draw(-1))]
    t += blow(10.0, 200, 'a fist from 2 m', L, 5, 'sf_fist2') + blow(14.0, 340, 'a fist from 3.4 m', L, 5, 'sf_fist3')
    t += [(17.5, draw(False))]
    t += blow(19.5, 200, 'the hook from 2 m', L, 25, 'sf_hook2') + blow(23.5, 340, 'the hook from 3.4 m', L, 25, 'sf_hook3') + blow(27.5, 390, 'the hook from 3.9 m', L, 25, 'sf_hook4')
    t += blow(31.5, 700, 'nobody is reached from 7 m', L, 0, 'sf_hook7')
    t.append((35.0, lambda: say('over')))
    w.go(sorted(t, key=lambda q: q[0]))


def calls():
    def ask(want):
        def f():
            d = p.sub(unreal.DHDeliverySubsystem)
            for m in ('Castellan', 'Whimbrel'):
                r = d.call(m)
                say('call for %s: %s' % (m, r))
                if want:
                    ok('refused aboard', r is None)      # a refusal comes to Python as None
        return f
    w.go(sorted(up(30) + [(1.7, ask(False)), (8.0, ask(True)), (9.0, lambda: say('over'))], key=lambda q: q[0]))


def rush(skip=30, off=340):
    """fists from 3.4 m, five times, with what her feet do while she runs in: a blow must not be lost at a raised strip"""
    def see():
        q = p.me()
        gap = (D['man'].get_actor_location() - q.get_actor_location())
        say('  gap %.0f  %s  %.0f cm/s' % (unreal.Vector(gap.x, gap.y, 0).length(), 'stands' if q.get_component_by_class(unreal.CharacterMovementComponent).is_moving_on_ground() else 'AIR', q.get_velocity().length()))
    t = up(skip) + [(9.0, man(340.)), (9.2, lambda: arms().draw(-1))]
    for i in range(5):
        at = 10.0 + 4.0 * i
        t += blow(at, off + 10 * i, 'a fist from %.1f m' % ((off + 10 * i) / 100.), 'LeftMouseButton', 5, 'sf_rush%d' % i, i % 2 == 0)
        t += [(at + 1.25 + 0.05 * k, see) for k in range(14)]
    t.append((31.0, lambda: say('over')))
    w.go(sorted(t, key=lambda q: q[0]))


TESTS = [climb, cruise, melee, calls]
