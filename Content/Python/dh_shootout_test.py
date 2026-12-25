"""Whoever has a gun gets behind something, looks out, shoots and goes back, instead of running at her (DHFighterShoot.cpp). On the flying ship.

    import dh_shootout_test as s
    s.cargo()       # among the crates: they see her, she stands in the open, then she hides, then one of them is hit
    s.research()    # among tables and door corners
Every half second everybody with a gun near her is written down as mood|tactic|what he hides behind|its height|how much he ducks|seconds since he saw her|firing.
Pictures: so_*.png"""
import collections
import unreal
import dh_play as p
import dh_airship_test as a
import dh_life as life
from dh_watch_test import say, go
from dh_interact_test import check

V = unreal.Vector
G = {}


def men(far=4500.0):
    me = p.me().get_actor_location()
    out = []
    for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter):
        if m and m.vitals.is_alive() and not m.get_editor_property('hidden') and str(m.unit) in ('Trooper', 'TrooperShot', 'Sergeant', 'Guard', 'Officer', 'Captain'):
            d = (m.get_actor_location() - me).length()
            if d < far:
                out.append((d / 100.0, m))
    return sorted(out, key=lambda q: q[0])


def fresh():
    G.clear()
    G.update(time=collections.Counter(), low=0, high=0, fired=0, was={}, near=99.0, outs=0, run=0)


def look(tag):
    def f():
        for d, m in men():
            r = str(m.brain.report()).split('|')
            G['time'][(tag, r[0], r[1])] += 1
            k = m.get_name()
            old = G['was'].get(k, ('', '', 99.0))
            if r[1] == 'out' and old[1] != 'out':
                G['outs'] += 1
                G[r[2]] += 1
            G['fired'] += int(r[6]) and r[1] == 'out'
            # of their own will nobody comes closer than four metres
            if r[0] in ('shooting', 'searching') and d < old[2] - .3:
                G['near'] = min(G['near'], d)
            G['was'][k] = (r[0], r[1], d)
    return f


def lines(tag):
    def f():
        say('%s: %s' % (tag, '; '.join('%s %.0f m %s' % (m.unit, d, m.brain.report()) for d, m in men()[:9])))
    return f


def turn():
    """she looks at whoever hides or shoots nearest to her"""
    best = [(0 if '|out|' in str(m.brain.report()) else 1 if '|in|' in str(m.brain.report()) else 2, d, m) for d, m in men()]
    if best:
        m = min(best, key=lambda q: q[:2])[2]
        eye = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location()
        p.pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, m.get_actor_location()))


def hit():
    for d, m in men():
        if '|out|' in str(m.brain.report()):
            unreal.GameplayStatics.apply_damage(m, 12.0, p.pc(), p.me(), unreal.DamageType)
            G['hit'] = m
            say('hit while he is out: ' + str(m.brain.report()))
            return
    say('nobody was out just then')


def workers():
    """who has no weapon keeps down"""
    me, out = p.me().get_actor_location(), []
    for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter):
        if m and m.vitals.is_alive() and not m.get_editor_property('hidden') and str(m.unit) in ('Technician', 'Steward', 'Medic') and (m.get_actor_location() - me).length() < 4000:
            q = m.get_component_by_class(unreal.DHSensesComponent)
            out.append('%s %.0f m %s %s' % (m.unit, (m.get_actor_location() - me).length() / 100, str(q.report()).split(':')[1][:14] if q else '-', m.brain.report()))
    say('without weapons: ' + '; '.join(out[:9]))


def before():
    """she steps out in plain sight, nine metres before the nearest guard who looks into the open: he has to notice her"""
    me = p.me()
    for d, m in men(6000):
        eye, on = m.get_actor_location() + V(0, 0, 60), m.get_actor_forward_vector()
        for far in (900, 700, 500):
            at = eye + on * far
            free = not unreal.SystemLibrary.line_trace_single(p.world(), eye, at, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [m, me], unreal.DrawDebugTrace.NONE, True)
            down = unreal.SystemLibrary.line_trace_single(p.world(), at, at - V(0, 0, 230), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [m, me], unreal.DrawDebugTrace.NONE, True)
            if free and down:
                me.set_actor_location(at + V(0, 0, 0), False, True)
                G['was'] = {}
                G['he'] = m
                say('%d cm before %s %s, light %.2f' % (far, m.unit, m.get_name(), a.hush().light_at(at)))
                return
    say('no guard looks into the open')


def noticed():
    m = G.get('he')
    q = m and m.get_component_by_class(unreal.DHSensesComponent)
    if q:
        check(str(m.brain.report()).split('|')[0] == 'shooting' or q.get_mood() == unreal.DHAlarm.ALERTED, 'he noticed her within four seconds: %s | light %.2f' % (q.report(), a.hush().light_at(p.me().get_actor_location())))


def moved(*to):
    def f():
        a.to(*to)()
        G['was'] = {}
    return f


def ducks():
    m = G.get('hit')
    if m:
        r = str(m.brain.report())
        check('|back|' in r or '|in|' in r or not m.vitals.is_alive(), 'hit, he goes back behind it: ' + r)


def tell(room):
    def f():
        T = collections.Counter()
        for (tag, mood, tac), n in G['time'].items():
            T[tag + ' ' + mood + ' ' + tac] += n
        say('%s: %s' % (room, ', '.join('%s %d' % q for q in T.most_common(14))))
        shoots = sum(n for (_, mood, _t), n in G['time'].items() if mood == 'shooting')
        kept = sum(n for (_, mood, tac), n in G['time'].items() if mood == 'shooting' and tac in ('in', 'out', 'back'))
        check(G['outs'] >= 4 and G['fired'] >= 2, '%s: came out to shoot %d times (%d over something low, %d round a corner), seen firing %d times' % (room, G['outs'], G['low'], G['high'], G['fired']))
        check(shoots and kept > .4 * shoots, '%s: behind something %d of %d looks' % (room, kept, shoots))
        check(G['near'] > 4.0, '%s: nobody came nearer than %.1f m by himself' % (room, G['near']))
    return f


def bout(room, open_, hidden):
    s = [(2.4, a.at('Climb')), (2.8, a.safe()), (3.6, a.to(*open_)), (4.0, fresh), (4.4, lambda: check(a.ship().holds(a.i.feet()), '%s: %s, %d people with guns near' % (room, a.ship().to_ship(a.i.feet()) if hasattr(a.ship(), 'to_ship') else '', len(men()))))]
    t = 5.0
    while t < 50:
        s.append((t, look('seen' if t < 28 else 'hidden')))
        t += .5
    s += [(6.0 + 2 * k, turn) for k in range(11)] + [(q, lines('she stands there')) for q in (8.0, 14.0, 20.0, 26.0)]
    s += [(q, p.shot('so_%s_%d' % (room, q))) for q in (12.3, 16.3, 20.3, 24.3)]
    s += [(22.1, hit), (22.8, ducks), (28.0, moved(*hidden)), (32.0, lines('she hides')), (36.0, lines('she hides')), (44.0, lines('she hides')), (44.4, p.shot('so_%s_hides' % room)), (19.0, workers), (27.0, workers), (43.0, workers), (50.5, tell(room))]
    if room == 'cargo':
        s += [(5.2, before), (9.2, noticed)]
    go(sorted(s, key=lambda q: q[0]))


def cargo():
    bout('cargo', OPEN['cargo'], HIDDEN['cargo'])


def research():
    bout('research', OPEN['research'], HIDDEN['research'])


def aim():
    """How often they hit her and what it costs: she stands in the open, by the old way (dh.EnemyAim 0) and by the new."""
    R = {}

    def told(name):
        return lambda: R.__setitem__(name, life.tell(name))

    def judge():
        old, new = R['old'], R['stands']
        check(new['shots'] >= 20 and .12 < new['share'] < .42, 'standing in the open one shot in %.1f hits her' % (1 / max(new['share'], .01)))
        check(new['rate'] < .5 * old['rate'] / .65, 'health a second: %.1f before, %.1f now' % (old['rate'] / .65, new['rate']))
    s = [(2.4, a.at('Climb')), (2.8, a.safe()), (3.6, a.to(*OPEN['cargo'])), (4.2, before), (5.0, lambda: p.cmd('dh.EnemyAim 0')), (12.0, life.begin), (30.0, told('old')),
         (30.1, lambda: p.cmd('dh.EnemyAim 1')), (32.0, told('between')), (56.0, told('stands')), (56.2, judge), (56.4, life.end)]
    s += [(6.0 + 2 * k, turn) for k in range(24)]
    s += [(q, p.shot('so_aim_%d' % q)) for q in (40.3,)] + [(q, lines('distances')) for q in (12.0, 30.5, 55.0)]
    go(sorted(s, key=lambda q: q[0]))
aim.long = 110


def running():
    """The same while she runs to and fro across the longest free way there is where she stands."""
    R = {'gone': 0.0}

    def way():
        me = p.me()
        at, best = me.get_actor_location(), None
        for deg in range(0, 180, 15):
            d = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, deg))
            free = []
            for q in (1, -1):
                h = unreal.SystemLibrary.sphere_trace_single(p.world(), at, at + d * (700 * q), 32, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [me], unreal.DrawDebugTrace.NONE, True)
                free.append((h.to_tuple()[3] if h else 700.0) - 45)
            if best is None or sum(free) > best[0]:
                best = (sum(free), d, free)
        R.update(d=best[1], free=best[2], side=1)
        say('she runs to and fro over %.1f m' % (best[0] / 100))

    def run(dt):
        me = p.me() if p.world() else None
        if not me or 'd' not in R:
            return
        me.add_movement_input(R['d'] * R['side'], 1.0, True)
        here = a.i.feet()
        ship = a.ship().get_actor_transform().inverse_transform_location(here)
        if R.get('was'):
            step = (ship - R['was'])
            R['gone'] += step.length()
            R['out'] = R.get('out', 0) + step.dot(a.ship().get_actor_transform().inverse_transform_rotation(R['d'].rotator()).get_forward_vector())
            if R['out'] > max(R['free'][0], 60) or R['out'] < -max(R['free'][1], 60):
                R['side'] = -1 if R['out'] > 0 else 1
        R['was'] = ship

    def start():
        way()
        life.begin()
        R['h'] = unreal.register_slate_post_tick_callback(run)

    def stop():
        unreal.unregister_slate_post_tick_callback(R['h'])
        r = life.tell('runs')
        life.end()
        say('she ran %.0f m in 24 s' % (R['gone'] / 100))
        check(R['gone'] > 6000 and r['share'] < .15, 'running, one shot in %.1f hits her, %.1f health a second' % (1 / max(r['share'], .01), r['rate']))
    s = [(2.4, a.at('Climb')), (2.8, a.safe()), (3.6, a.to(*OPEN['cargo'])), (4.2, before), (12.0, start), (36.0, stop)]
    s += [(5.0 + 2 * k, turn) for k in range(3)] + [(20.3, p.shot('so_run'))]
    go(sorted(s, key=lambda q: q[0]))
running.long = 70


OPEN = {'cargo': (36, -8, 5, 0), 'research': (8, -6, 38, 90)}
HIDDEN = {'cargo': (48.5, 24, 5, 180), 'research': (0, 25, 38, 270)}
cargo.long = research.long = 100
TESTS = [cargo, research, aim, running]
