"""Taking cover, tried in the game (DHCoverComponent).

    import dh_cover_test as c, dh_chain
    dh_chain.go([c.low, c.high, c.round_it, c.leaving, c.survey, c.under_fire])

low()         behind something low: along it, a look over it, a shot over it, the gun loaded down there
high()        behind something high: along it, a look round its end, a shot from either end
round_it()    round an outer and an inner corner
leaving()     every way out of it: the key, a jump, a dodge, walking off, a blow, the wall taken away
survey()      forty places in the city, whatever stands there: does she find something, and does she sit right behind it
under_fire()  soldiers shoot at her: what hits her behind the wall and what hits her in the open

The walls of the first four are the invisible ones from the edge of the world, borrowed for as long as play lasts."""
import math
import random
import unreal
import dh_play as p
import dh_watch_test as w
import dh_fight_test as f
from dh_storm_test import say

AT = (1060., 34.)                                                      # metres: the main avenue, as in dh_fight_test
KEEP = {}


def cover():
    return p.me().get_component_by_class(unreal.DHCoverComponent)


def walls():
    return sorted([a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.StaticMeshActor) if a.get_actor_label().startswith('DH_Edge_')], key=lambda a: a.get_actor_label())


def base():
    return f.ground(*AT)


def wall(i, x, y, long, high, thick=30., yaw=0.):
    """cm from the spot: the middle of a wall that runs along y"""
    a = walls()[i]
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.set_actor_hidden_in_game(False)
    c.set_editor_property('hidden_in_game', False)
    c.set_visibility(True)
    c.set_collision_profile_name('BlockAll')
    c.set_material(0, unreal.load_asset('/Engine/BasicShapes/BasicShapeMaterial'))
    a.set_actor_scale3d(unreal.Vector(thick / 100, long / 100, (high + 60) / 100))
    a.set_actor_location_and_rotation(unreal.Vector(AT[0] * 100 + x, AT[1] * 100 + y, base() + high / 2 - 30), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)


def her(x, y, yaw=0., pitch=-6.):
    def g():
        f.put(p.me(), x, y, yaw)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    return g


def clear():
    b = p.bench()
    b.remove_all()
    p.on_foot()


def rep(what):
    return lambda: say('%s: %s | at %.0f %.0f | %s' % (what, cover().report(), p.me().get_actor_location().x - AT[0] * 100, p.me().get_actor_location().y - AT[1] * 100, p.me().report_view()[:60]))


def expect(what, test):
    """one line that says ok or WRONG"""
    def g():
        try:
            ok = test()
        except Exception as e:
            ok = 'error %s' % e
        say('%s  %s%s' % ('ok   ' if ok is True else 'WRONG', what, '' if ok is True else '   ' + cover().report()))
    return g


def back_to(phase):
    return lambda: cover().report().startswith(phase)


def gun(name='Repeater'):
    """hers from now on"""
    import dh_wheel_test as wh
    wh.of_game(unreal.DHPlayerProgress).give_weapon(name)


def draw(name='Repeater'):
    """into her hand, whatever was there"""
    def g():
        a = p.me().get_component_by_class(unreal.DHArmsComponent)
        names = [str(x.get_name()) if x else '' for x in a.get_editor_property('carried')]
        say('carries %s, draws %s: %s' % (names, name, a.draw(next((i for i, n in enumerate(names) if name in n), -1))))
    return g


def rounds():
    return p.me().get_component_by_class(unreal.DHGunComponent).get_loaded()


def mark(k, v):
    return lambda: KEEP.__setitem__(k, v())


def low(name='cl', armed=True):
    s = [(2.0, clear), (2.2, lambda: wall(0, 150, 0, 520, 105)), (2.4, her(0, 0)), (3.0, p.key('Q')), (3.3, p.shot(name + '_going')), (4.2, rep('low')), (4.25, expect('behind it', back_to('in low'))),
         (4.3, expect('head under the top', lambda: p.me().mesh.get_socket_location('head').z - p.me().get_actor_location().z + 92 < 116)), (4.4, p.shot(name + '_in')),
         (4.8, p.key('D', 1.0)), (5.4, p.shot(name + '_go')), (5.5, rep('to the right')), (6.2, p.key('A', 1.6)), (7.2, rep('to the left')), (7.3, p.shot(name + '_left')),
         (8.2, p.key('RightMouseButton', 1.2)), (9.0, rep('looks over')), (9.05, p.shot(name + '_peek')), (9.1, expect('looks', lambda: 'peeks' in cover().report()))]
    t = 10.
    s += [(t, gun)] + [(t + .4, draw()), (t + 2., rep('gun in hand')), (t + 2.05, p.shot(name + '_gun')),
          (t + 2.4, p.key('RightMouseButton', 1.6)), (t + 3.4, rep('aims over')), (t + 3.45, p.shot(name + '_aim')), (t + 3.5, expect('ready to shoot', lambda: cover().is_ready())),
          (t + 5., expect('down again', lambda: not cover().is_ready() and cover().is_in())), (t + 5.1, mark('n', rounds)), (t + 5.2, p.key('LeftMouseButton')), (t + 5.9, p.shot(name + '_fire')),
          (t + 6., expect('one shot from cover', lambda: rounds() < KEEP['n'])), (t + 8., rep('after the shot')), (t + 8.05, expect('down after it', lambda: cover().is_in() and not cover().is_ready())),
          (t + 8.2, p.key('R')), (t + 9., rep('loading')), (t + 9.05, p.shot(name + '_load')), (t + 11., p.key('Q')), (t + 11.6, expect('out by the key', lambda: not cover().is_in()))]
    w.go(s + [(t + 12., lambda: say('over'))])


def high(name='ch'):
    s = [(2.0, clear), (2.2, lambda: wall(0, 150, 0, 420, 260)), (2.4, her(20, 60)), (3.0, p.key('Q')), (4.2, rep('high')), (4.25, expect('behind it', back_to('in high'))), (4.4, p.shot(name + '_in')),
         (4.8, p.key('D', 1.2)), (5.5, p.shot(name + '_go')), (5.6, rep('to the right')), (6.4, p.key('RightMouseButton', 2.6)), (8.6, rep('looks round')), (8.65, p.shot(name + '_peek')),
         (8.7, expect('looks round the end', lambda: 'peeks' in cover().report()))]
    t = 9.6
    s += [(t, gun), (t + .4, draw()), (t + 2., p.shot(name + '_gun')), (t + 2.1, rep('gun')), (t + 2.4, p.key('RightMouseButton', 1.8)), (t + 3.6, rep('out at the right')), (t + 3.65, p.shot(name + '_aim_r')),
          (t + 3.7, expect('out and ready', lambda: cover().report().startswith('out') and cover().is_ready())), (t + 5.4, expect('back behind it', back_to('in high'))),
          (t + 5.6, p.key('A', 2.6)), (t + 8.4, rep('at the left end')), (t + 8.6, p.key('RightMouseButton', 1.8)), (t + 9.8, rep('out at the left')), (t + 9.85, p.shot(name + '_aim_l')),
          (t + 9.9, expect('out and ready', lambda: cover().report().startswith('out') and cover().is_ready())), (t + 11.6, expect('back behind it', back_to('in high'))), (t + 11.7, p.shot(name + '_back'))]
    w.go(s + [(t + 12.4, lambda: say('over'))])


def round_it(name='cr'):
    """a block with an outer corner at its right, and a wall that stands across at its left"""
    s = [(2.0, clear), (2.2, lambda: wall(0, 250, 0, 300, 260, 230)), (2.3, lambda: wall(1, 60, -165, 260, 260, 30, 90)), (2.4, her(20, 0)), (3.0, p.key('Q')), (4.2, rep('behind it')),
         (4.4, p.key('D', 3.4)), (6.0, p.shot(name + '_a')), (7.9, rep('round the outer corner')), (7.95, p.shot(name + '_b')),
         (8.0, expect('on the next side', lambda: cover().is_in() and p.me().get_actor_location().y - AT[1] * 100 > 150)),
         (8.4, her(20, -20)), (8.8, lambda: cover().leave()), (9.2, p.key('Q')), (10.2, p.key('A', 3.0)), (13.4, rep('round the inner corner')), (13.45, p.shot(name + '_c')),
         (13.5, expect('along the wall across', lambda: cover().is_in() and p.me().get_actor_location().x - AT[0] * 100 < 90))]
    w.go(s + [(14.2, lambda: say('over'))])


def leaving(name='ce'):
    s = [(2.0, clear), (2.2, lambda: wall(0, 150, 0, 520, 105))]
    t = 2.6
    for what, do in (('the key', p.key('Q')), ('a jump', p.key('SpaceBar')), ('a dodge', p.key('LeftAlt')), ('walking off', p.key('S', .7)), ('a blow', p.key('LeftMouseButton')), ('no wall any more', lambda: wall(0, 150, 0, 520, -80)),
                     ('climbing into nothing', lambda: cover().leave())):
        s += [(t, lambda: wall(0, 150, 0, 520, 105)), (t + .1, her(0, 0)), (t + .5, p.key('Q')), (t + 1.7, expect('in, before %s' % what, lambda: cover().is_in())), (t + 1.8, do), (t + 2.9, expect('out by %s' % what, lambda: not cover().is_in()))]
        t += 3.6
    s += [(t, lambda: wall(0, 150, 0, 520, 105)), (t + .1, her(0, 0, 0)), (t + .4, p.key('W', .8)), (t + 1.6, p.key('S', 1.)), (t + 2.3, lambda: say('turns again as she walks: yaw %.0f' % p.me().get_actor_rotation().yaw)), (t + 2.6, her(-900, 0)), (t + 3.2, p.key('Q')),
          (t + 4., expect('nothing to hide behind', lambda: not cover().is_in()))]
    w.go(s + [(t + 4.4, lambda: say('over'))])


def survey(n=40, seed=3, name='cs', where=None):
    """places of the city, found by looking for walls from the streets"""
    r = random.Random(seed)
    got = {'none': 0, 'in': 0, 'bad': [], 'why': [], 'off': [], 'low': 0, 'high': 0}
    s, t = [(2.0, clear)], 2.6

    def go():
        x, y, yaw = 1060 + r.uniform(-260, 300), 34 + r.uniform(-220, 220), r.uniform(0, 360)
        X, Y = x * 100, y * 100
        d = unreal.Rotator(roll=0, pitch=0, yaw=yaw).get_forward_vector()
        g = f.ground(x, y)
        a = unreal.Vector(X, Y, g + 60)
        h = unreal.SystemLibrary.line_trace_single(p.world(), a, a + d * 4000, unreal.TraceTypeQuery.ECC_VISIBILITY, False, unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Pawn), unreal.DrawDebugTrace.NONE, True)
        KEEP['spot'] = None
        if h and not h.to_tuple()[1]:                                             # (not from inside a house)
            at = h.to_tuple()[4]
            KEEP['on'] = next((str(x.get_name()) + '/' + (str(x.static_mesh.get_name()) if hasattr(x, 'static_mesh') and x.static_mesh else '') for x in h.to_tuple() if isinstance(x, unreal.PrimitiveComponent)), '?')
            q = at - d * 120
            p.me().set_actor_location(unreal.Vector(q.x, q.y, f.ground(q.x / 100, q.y / 100) + 96), False, True)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))
            KEEP['spot'] = (round(q.x / 100, 1), round(q.y / 100, 1), round(yaw))

    def ask():
        if KEEP['spot']:                                                          # only where a wall stands before her once she has come down on her feet
            m = p.me()
            a = m.get_actor_location() - unreal.Vector(0, 0, 32)
            d = unreal.Rotator(roll=0, pitch=0, yaw=p.pc().get_control_rotation().yaw).get_forward_vector()
            h = unreal.SystemLibrary.line_trace_single(p.world(), a, a + d * 185, unreal.TraceTypeQuery.ECC_VISIBILITY, False, unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Pawn), unreal.DrawDebugTrace.NONE, True)
            if not m.character_movement.is_moving_on_ground() or not h or h.to_tuple()[1]:
                KEEP['spot'] = None
        KEEP['took'] = KEEP['spot'] and cover().take()
        KEEP['why'] = cover().report()[:80]

    def see(i):
        def g():
            if not KEEP['spot']:
                return
            c, l = cover(), cover().report()
            if not KEEP['took']:
                got['none'] += 1
                got['why'].append((KEEP['spot'], KEEP['on'], KEEP['why']))
                p.shot('%s_%02dn' % (name, i))()
                return
            off = float(l.split(' off ')[1].split()[0])
            good = l.startswith('in') and 30 < off < 140
            got['off'].append(round(off))
            got['in'] += good
            got['low' if ' low ' in l else 'high'] += 1
            if not good:
                got['bad'].append((KEEP['spot'], l))
            if i % 5 == 0 or not good:
                p.shot('%s_%02d' % (name, i))()
            c.leave() if False else None
        return g
    for i in range(n):
        s += [(t, lambda: cover().leave()), (t + .05, go), (t + .6, ask), (t + 1.7, see(i))]
        t += 1.9

    def tell():
        say('of %d places: nothing to hide behind %d, taken %d (low %d, high %d), wrong %d' % (n, got['none'], got['in'], got['low'], got['high'], len(got['bad'])))
        say('stood off %s' % got['off'])
        for b in got['why']:
            say('none at %s on %s: %s' % b)
        for b in got['bad'][:12]:
            say('WRONG %s %s' % b)
    w.go(s + [(t, tell), (t + .2, lambda: say('over'))])


def under_fire(name='cf', secs=8., group='Garrison', away=17.):
    """soldiers with rifles: what she loses in so many seconds behind the wall, and in the open at the same place"""
    force = lambda: p.sub(unreal.DHForceSubsystem)
    v = lambda: p.me().get_component_by_class(unreal.DHVitalsComponent)
    hp = lambda: v().get_editor_property('health')

    def come():
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=0))
        v().set_max_health(3000., True)
        force().test(group, away, True)

    def look(what):
        return lambda: say('%s: lost %.0f so far, %s, they stand %s cm away' % (what, KEEP['a'] - hp(), cover().report()[:60], [round(a.get_distance_to(p.me())) for a in f.foes()]))
    s, t = [(2.0, clear)], 2.2
    for what, high in (('behind the wall', 112), ('in the open', -80)):
        s += [(t, lambda h=high: wall(0, 150, 0, 520, h)), (t + .2, her(60, 0)), (t + .6, p.key('Q')), (t + 1.6, come), (t + 1.8, mark('a', hp)), (t + 1.8 + secs / 2, look(what)), (t + 2. + secs / 2, p.shot('%s_%d' % (name, high > 0))),
              (t + 1.8 + secs, look(what)), (t + 2. + secs, lambda: force().clear()), (t + 2.2 + secs, lambda: cover().leave())]
        t += secs + 4.
    w.go(s + [(t, lambda: say('over'))])
