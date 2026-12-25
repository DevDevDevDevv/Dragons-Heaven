"""Eight, twelve and sixteen enemies at once: whether a fight against many is hard and still fair (UDHCombatDirector). On the main avenue.

    import dh_many_test as m
    m.mixed8() m.mixed12() m.mixed16()     # rifles, a gunner, a marksman and blades together
    m.rifles()    # twelve with guns only
    m.blades()    # twelve who strike only
For every number she first stands, then walks and rolls, then fights back. She cannot die; dh_life says what a player with 100 points would have gone through."""
import collections
import math
import unreal
import dh_play as p
import dh_fight_test as f
import dh_life as life
import dh_watch_test as w
import dh_interact_test as it

# written down at once as well: whatever ends a test early, what was counted stays
BOOK = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent4/many.txt'


def note(text):
    with open(BOOK, 'a', encoding='utf-8') as f_:
        f_.write(text + '\n')


def say(text):
    w.say(text)
    note(text)


def check(good, text):
    it.check(good, text)
    note(('ok ' if good else 'WRONG ') + text)

GUNS = ['Trooper', 'Trooper', 'TrooperShot', 'Gunner', 'Guard', 'Sergeant', 'Trooper', 'TrooperShot']
BLADES = ['Raider', 'Bruiser', 'Heron', 'Raider', 'Loafer', 'Bruiser']
KIND = {'mixed': lambda n: [(GUNS if i % 2 else BLADES)[(i // 2) % (len(GUNS) if i % 2 else len(BLADES))] for i in range(n)],
        'rifles': lambda n: [GUNS[i % len(GUNS)] for i in range(n)], 'blades': lambda n: [BLADES[i % len(BLADES)] for i in range(n)]}
G = {}
turns = lambda: p.sub(unreal.DHCombatDirector)


def feet(x, y, z):
    h = unreal.SystemLibrary.line_trace_single(p.world(), unreal.Vector(x, y, z + 250), unreal.Vector(x, y, z - 500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, G.get('men', []) + [p.me()], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4] if h else None


def lay(kind, n):
    def go():
        gone()
        f.put(p.me(), 0, 0, 0)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))
        at = p.me().get_actor_location()
        G['home'] = at
        for i, unit in enumerate(KIND[kind](n)):
            gun = unit in GUNS
            a = math.radians((-115 + 230 * (i + .5) / n))
            for d in ((1500, 1200, 900, 650) if gun else (650, 500)):
                g = feet(at.x + d * math.cos(a), at.y + d * math.sin(a), at.z)
                if g and abs(g.z - at.z) < 160:
                    break
            if not g:
                continue
            m = p.sub(unreal.DHForceSubsystem).spawn(unit, g, math.degrees(a) + 180, i)
            if m:
                m.vitals.set_editor_property('team', 7)          # all on one side, whatever they are
                m.vitals.set_max_health(4000, True)              # none of them falls: the number stays what it is said to be
                G['men'].append(m)
        say('%s: %d of %d stand' % (kind, len(G['men']), n))
    return go


def gone():
    for m in G.get('men', []):
        try:
            m.destroy_actor()
        except Exception:
            pass
    G['men'] = []


def _tick(dt):
    if not p.world() or not p.me() or 'S' not in G:
        return
    S, me, D = G['S'], p.me(), turns()
    S['t'] += dt
    for k in range(4):
        n = D.count_turns(me, k)
        S['most'][k] = max(S['most'][k], n)
        S['sum'][k] += n * dt
    aim = D.count_turns(me, 1) + D.count_turns(me, 2)
    S['aims'] = max(S['aims'], aim)
    S['press'] += D.pressure(me) * dt
    at = me.get_actor_location()
    for m in G['men']:
        k = m.get_name()
        r = str(m.brain.report()).split('|')
        d = (m.get_actor_location() - at).length()
        S['mood'][(r[0], r[1]) if r[0] == 'shooting' else r[0]] += dt
        slow = m.get_velocity().length() < 25
        busy = r[0] in ('attacking', 'shooting') or str(m.combat.get_state()).split('.')[-1][:4] not in ('FREE', '<DHC')
        S['still'][k] = S['still'].get(k, 0) + dt if slow and not busy else 0
        S['stood'] = max(S['stood'], S['still'][k])
        gun = str(m.unit) in GUNS
        if gun and d < 220 and G['do'] == 'stands':
            S['came'].add(k)
        S['near'][k] = d
    do = G['do']
    if do == 'moves':
        a = S['t'] * .9
        me.add_movement_input(unreal.Vector(math.cos(a), math.sin(a), 0), 1.0, True)
        if S['t'] - S.get('roll', 0) > 2.2:
            S['roll'] = S['t']
            f.fighter().press(unreal.DHFightInput.DODGE)
    elif do == 'fights' and G['men'] and S['t'] - S.get('hit', 0) > .38:
        S['hit'] = S['t']
        m = min(G['men'], key=lambda q: (q.get_actor_location() - at).length())
        to = m.get_actor_location() - at
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
        if to.length() > 260:
            me.add_movement_input(to.normal(), 1.0, True)
        S['n'] = S.get('n', 0) + 1
        f.fighter().press(unreal.DHFightInput.HEAVY if S['n'] % 4 == 0 else unreal.DHFightInput.LIGHT)


def phase(do):
    def go():
        G['do'] = do
        G['S'] = dict(t=0.0, most=[0] * 4, sum=[0.0] * 4, aims=0, press=0.0, mood=collections.Counter(), still={}, stood=0.0, came=set(), near={})
        turns().tally()
        life.begin()
    return go


def tell(kind, n, do):
    def go():
        S = G.pop('S')
        r = life.tell('%s %d, she %s' % (kind, n, do), False)
        note('--- %s %d, she %s: %d shots, %d hits, %.1f health a second, fallen %d times' % (kind, n, do, r['shots'], r['hits'], r['rate'], r['falls']))
        life.end()
        t = max(S['t'], .1)
        b, s, both, two, held, unseen = [int(x) for x in str(turns().tally()).split('|')]
        say('   turns at once, most %s, on average %s; pressure %.2f; %s' % (S['most'], ' '.join('%.1f' % (x / t) for x in S['sum']), S['press'] / t, turns().report(p.me())))
        say('   found her: %d blows, %d shots; blow and shot of two within .5 s: %d; two blows within .33 s: %d; from where she does not look: %d' % (b, s, both, two, unseen))
        T = sum(S['mood'].values()) or 1
        say('   they: ' + ', '.join('%s %.0f %%' % ('/'.join(k) if isinstance(k, tuple) else k, 100 * v / T) for k, v in S['mood'].most_common(9)))
        check(S['most'][0] <= 4 and S['aims'] <= 2 and S['most'][2] <= 1, '%s %d %s: at most %d strike, %d aim well, %d careful' % (kind, n, do, S['most'][0], S['aims'], S['most'][2]))
        check(both + two <= max(2, .12 * (b + s)), '%s %d %s: %d of %d hits came together with one of somebody else' % (kind, n, do, both + two, b + s))
        check(S['stood'] < 2.0, '%s %d %s: nobody stood about for longer than %.1f s' % (kind, n, do, S['stood']))
        check(not S['came'], '%s %d %s: %d with guns came up to her of their own will' % (kind, n, do, len(S['came'])))
        if do != 'stands':
            check(r['rate'] < 9, '%s %d %s: %.1f health a second' % (kind, n, do, r['rate']))
        check(b + s > 0, '%s %d %s: they are a danger, %d hits' % (kind, n, do, b + s))
    return go


def bout(kind, counts):
    st, t = [(.3, lambda: f.put(p.me(), 0, 0, 0)), (.4, lambda: strong(True)), (.5, lambda: G.update(do='', hook=unreal.register_slate_post_tick_callback(_tick)))], 7.0
    for n in counts:
        st += [(t, lay(kind, n))]
        t += 3
        for do, long in (('stands', 11), ('moves', 12), ('fights', 14)):
            st += [(t, phase(do)), (t + long * .6, p.shot('many_%s_%d_%s_' % (kind, n, do))), (t + long, tell(kind, n, do)), (t + long + .1, lambda: G.update(do=''))]
            t += long + .4
        st += [(t, gone)]
        t += 1
    st += [(t, lambda: (unreal.unregister_slate_post_tick_callback(G.pop('hook')), strong(False)))]
    f._go(sorted(st, key=lambda q: q[0]) + [(t + .5, lambda: None)], game=False)


def strong(on):
    v = p.me().get_component_by_class(unreal.DHVitalsComponent)
    v.set_max_health(1000000.0 if on else 100.0, True)


def mixed8():
    bout('mixed', (8,))
def mixed12():
    bout('mixed', (12,))
def mixed16():
    bout('mixed', (16,))
def rifles():
    bout('rifles', (12,))
def blades():
    bout('blades', (12,))
def close():
    """she stays within arm's reach of a rifleman, then of the gunner, then of a guard: what do they do, and do they keep their guns? At last the gun is taken from one of them"""
    G['men'], G['seen'] = [], collections.Counter()

    def one(unit):
        def go():
            gone()
            f.put(p.me(), 0, 0, 0)
            at = p.me().get_actor_location()
            m = p.sub(unreal.DHForceSubsystem).spawn(unit, feet(at.x + 180, at.y, at.z), 180, 3)
            G['men'] = [m]
            m.vitals.set_editor_property('team', 7)
            m.vitals.set_max_health(4000, True)
            G['men'], G['seen'], G['was'], G['unit'], G['far'] = [m], collections.Counter(), '', unit, 0.0
        return go

    def tick(dt):
        if not p.world() or not G['men'] or 'unit' not in G:
            return
        m, me = G['men'][0], p.me()
        b = str(m.get_component_by_class(unreal.DHFightComponent).get_blow())
        if b != G['was'] and b != 'None':
            G['seen'][b] += 1
        G['was'] = b
        to = m.get_actor_location() - me.get_actor_location()
        G['far'] = max(G['far'], to.length())
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
        if G.get('rob') and to.length() < 150 and unreal.DHGrappleSubsystem.do(me, m, 'Disarm'):
            G['rob'] = False
            G['seen'].clear()
            say('his gun is taken, %.1f m off' % (to.length() / 100))
        if to.length() > 130:
            me.add_movement_input(to.normal(), 1.0, True)

    def read(robbed=False):
        def go():
            u, seen = G['unit'], dict(G['seen'])
            say('--- %s crowded%s: %s, never further off than %.1f m' % (u, ', his gun taken' if robbed else '', seen, G['far'] / 100))
            check(sum(seen.values()) >= 2, '%s%s defends himself, %d times' % (u, ' without his gun' if robbed else '', sum(seen.values())))
        return go

    def rob():
        G['seen'].clear()
        G['rob'] = True
    st, t = [(.3, lambda: f.put(p.me(), 0, 0, 0)), (.4, lambda: strong(True)), (.5, lambda: G.update(hook=unreal.register_slate_post_tick_callback(tick)))], 1.0
    for u in ('Trooper', 'Gunner', 'Guard'):
        st += [(t, one(u)), (t + 6, p.shot('many_close_%s_' % u)), (t + 11, read())]
        t += 11.5
    st += [(t, one('Trooper')), (t + 1.5, rob), (t + 9, p.shot('many_robbed_')), (t + 14, lambda: check(not G.get('rob'), 'she has got his gun')), (t + 14.1, read(True)), (t + 14.3, gone), (t + 14.4, lambda: (unreal.unregister_slate_post_tick_callback(G.pop('hook')), strong(False)))]
    f._go(st + [(t + 15, lambda: None)], game=False)


def spear():
    """a man with a staff, then one with a blade: from how far do they strike while she stands, and does the spear man push her off when she crowds him?"""
    G['men'] = []

    def one(unit, crowd):
        def go():
            gone()
            f.put(p.me(), 0, 0, 0)
            at = p.me().get_actor_location()
            m = p.sub(unreal.DHForceSubsystem).spawn(unit, feet(at.x + 420, at.y, at.z), 180, 3)
            m.vitals.set_editor_property('team', 7)
            m.vitals.set_max_health(4000, True)
            G.update(men=[m], from_=[], was='', unit=unit, crowd=crowd, lost=0, has=None, apart=[])
            if crowd == 'pair':                       # both from the same side: do they part?
                n = p.sub(unreal.DHForceSubsystem).spawn(unit, feet(at.x + 420, at.y + 140, at.z), 180, 3)
                n.vitals.set_editor_property('team', 7)
                n.vitals.set_max_health(4000, True)
                G['men'].append(n)
        return go

    def tick(dt):
        if not p.world() or not G['men'] or 'from_' not in G:
            return
        m, me = G['men'][0], p.me()
        to = m.get_actor_location() - me.get_actor_location()
        b = str(m.get_component_by_class(unreal.DHFightComponent).get_blow())
        if b != G['was'] and b != 'None':
            G['from_'].append((b, round(to.length() / 100, 2)))
            if G['crowd'] == 'pair':
                w = G['men'][1].get_actor_location() - me.get_actor_location()
                G['apart'].append(round(math.degrees(math.acos(max(-1, min(1, (to.x * w.x + to.y * w.y) / max(math.hypot(to.x, to.y) * math.hypot(w.x, w.y), 1)))))))
        G['was'] = b
        n = me.get_component_by_class(unreal.DHVitalsComponent).get_editor_property('health')
        G['lost'] += 1 if G['has'] is not None and n < G['has'] - .1 else 0
        G['has'] = n
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
        if G['crowd'] is True and to.length() > 100:
            me.add_movement_input(to.normal(), 1.0, True)

    def read():
        say('--- %s, she %s: %d hits, blows from %s' % (G['unit'], 'crowds him' if G['crowd'] else 'stands', G['lost'], G['from_']))
        first = [d for b, d in G['from_'] if b.endswith('Light_1')]
        if G['crowd'] == 'pair':
            say('   the two stand apart by %s degrees whenever the first strikes' % G['apart'])
            check(G['apart'] and sorted(G['apart'])[len(G['apart']) // 2] > 90, 'they come from two sides')
        elif G['crowd']:
            check(any('Shove' in b for b, d in G['from_']), 'he pushes her off')
        else:
            check(first and max(first) > (1.6 if G['unit'] == 'Heron' else 1.5), 'he strikes from further off than an arm: %s' % first)
            check(G['lost'] >= 1, 'and it reaches her, %d hits' % G['lost'])
    st, t = [(.3, lambda: f.put(p.me(), 0, 0, 0)), (.4, lambda: strong(True)), (.5, lambda: G.update(hook=unreal.register_slate_post_tick_callback(tick)))], 1.0
    for u, c in (('Heron', False), ('Heron', True), ('Raider', False), ('Heron', 'pair')):
        st += [(t, one(u, c)), (t + 7, p.shot('many_%s_%s_' % (u, c))), (t + 14, read)]
        t += 14.5
    st += [(t, gone), (t + .1, lambda: (unreal.unregister_slate_post_tick_callback(G.pop('hook')), strong(False)))]
    f._go(st + [(t + 1, lambda: None)], game=False)


# the clock of a test goes slower than the one on the wall when the picture rate is low: 50 s take 90
TESTS = [mixed8, mixed12, mixed16, rifles, blades, close, spear]
for _t in TESTS:
    _t.long = 170
