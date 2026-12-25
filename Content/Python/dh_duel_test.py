"""Machine against machine at arm's length: every case that has to be right, one after the other, each with its own check.
    import dh_duel_test as d; d.rules()     d.looks('Tollkeeper')     d.minds()     d.hers()
Each begins and ends play by itself. dh.DuelClash 0 never, 1 always, -1 as the file says."""
import unreal
import dh_play as p
import dh_watch_test as w

KIND = dict(Carillon=0, Courser=1, Thresher=2, Theodolite=3, Castellan=4, Tollkeeper=5)
AT = (0.0, -40000.0)
M = {}
S = {}


def say(ok, what):
    p.LOG.append('%.1f %s %s' % (p.R['t'], 'ok' if ok else 'WRONG', what))


def tell(what):
    p.LOG.append('%.1f %s' % (p.R['t'], what))


def ground(x, y):
    r = unreal.SystemLibrary.line_trace_single(p.world(), unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    return r.to_tuple()[4].z if r else 0.0


def away():
    """she stands well aside and cannot be hurt"""
    x, y = AT[0] - 1500, AT[1] - 3800
    p.me().set_actor_location(unreal.Vector(x, y, ground(x, y) + 120), False, True)
    p.bench().set_invulnerable(True)


def clear():
    for m in M.values():
        try:
            m.destroy_actor()
        except Exception:
            pass
    M.clear()
    S.clear()


def put(a, b, gap=1050, puppets=True, hulls=None):
    """a friend and an enemy, face to face, their middles so far apart; hulls: so far from hull to hull instead"""
    def f():
        clear()
        for i, (k, role) in enumerate(((a, 2), (b, 1))):
            m = p.bench().spawn_mech(KIND[k], role)
            x = AT[0] + (gap / 2.0) * (-1 if i == 0 else 1)
            half = m.capsule_component.get_scaled_capsule_half_height()
            m.set_actor_location_and_rotation(unreal.Vector(x, AT[1], ground(x, AT[1]) + half + 20), unreal.Rotator(roll=0, pitch=0, yaw=0 if i == 0 else 180), False, True)
            m.duel.set_editor_property('bPuppet', puppets)
            M['ab'[i]] = m
        if hulls is not None:
            near(M['a'], M['b'], hulls)
    return f


def near(a, b, hulls):
    """b comes so near to a along x that so much is left between the hulls"""
    d = sum(m.capsule_component.get_scaled_capsule_radius() for m in (a, b)) + hulls
    l = a.get_actor_location()
    half = b.capsule_component.get_scaled_capsule_half_height()
    b.set_actor_location(unreal.Vector(l.x + d, l.y, ground(l.x + d, l.y) + half + 20), False, True)
    tell('%.0f from middle to middle' % d)


def heal():
    for m in M.values():
        m.health.set_editor_property('health', m.health.max_health)


def bid(who, what, secs):
    return lambda: M[who].duel.bid(what, secs)


def count(who, what):
    return M[who].duel.count_of(what)


def hp(who):
    return M[who].health.health


def state(who):
    return str(M[who].duel.get_state()).split('.')[-1].split(':')[0]


WORDS = ('hit', 'hitheavy', 'washit', 'blocked', 'wasblocked', 'broke', 'wasbroken', 'parried', 'wasparried', 'missed', 'flinched', 'tired', 'met', 'clash', 'clashwon', 'clashlost', 'clashdraw', 'press', 'finish')


def mark(tag):
    def f():
        S[tag] = {(q, n): count(q, n) for q in M for n in WORDS}
        S[tag].update({(q, 'hp'): hp(q) for q in M})
    return f


def since(tag, who, what):
    return (hp(who) if what == 'hp' else count(who, what)) - S[tag][(who, what)]


def note():
    if 'a' in M:
        tell('%s | %s' % (M['a'].duel.say(), M['b'].duel.say()))


def clash(v):
    return lambda: p.cmd('dh.DuelClash %s' % v)


def cam(yaw=90, dist=2600, high=260, up=40, fov=46):
    return p.view(around=lambda: M['a'], yaw=yaw, dist=dist, high=high, up=up, fov=fov)


# ---------------------------------------------------------------- the cases: (seconds it takes, steps from its own zero)
def fists(a, b, gap=1000):
    def steps():
        return 9, [(0, put(a, b, gap)), (0.1, clash(0)), (1.8, mark('0')), (2, bid('a', 'strike', 4.0)), (3, note), (4.5, note),
                   (6.6, lambda: say(since('0', 'b', 'washit') > 0 and since('0', 'b', 'hp') < 0, '%s strikes %s: %d blows, %.0f of its health' % (a, b, since('0', 'b', 'washit'), since('0', 'b', 'hp')))),
                   (6.7, lambda: say(since('0', 'a', 'hp') == 0, 'nothing came back from a machine that only stands'))]
    return steps


def block(a, b):
    def steps():
        return 9, [(0, put(a, b, 1000)), (0.1, clash(0)), (1.6, bid('b', 'guard', 5)), (2.2, mark('0')), (2.4, bid('a', 'strike', 2.2)), (3.2, note),
                   (5.4, lambda: say(since('0', 'b', 'blocked') > 0, '%s keeps out the blows of %s: %d blocked, %d through, %.0f health' % (b, a, since('0', 'b', 'blocked'), since('0', 'b', 'washit'), since('0', 'b', 'hp')))),
                   (5.5, lambda: say(M['b'].duel.get_guard() < 0.95, 'and it costs: %.2f of its strength left' % M['b'].duel.get_guard()))]
    return steps


def tire(b):
    def steps():
        return 16, [(0, put('Tollkeeper', b, 1000)), (0.1, clash(0)), (1.6, bid('b', 'guard', 14)), (2.2, mark('0')), (2.4, bid('a', 'strike', 12)),
                    (15, lambda: say(since('0', 'b', 'tired') + since('0', 'b', 'wasbroken') > 0, '%s cannot hold its guard for ever: tired %d, broken %d' % (b, since('0', 'b', 'tired'), since('0', 'b', 'wasbroken'))))]
    return steps


def broken(a, b):
    def steps():
        def look():
            S.setdefault('states', set()).add(state('b'))
        return 12, [(0, put(a, b, 1000)), (0.1, clash(0)), (1.6, bid('b', 'guard', 8)), (2.2, mark('0')), (2.4, bid('a', 'heavy', 1.4))] + [(3 + i * .25, look) for i in range(30)] + [
            (7.4, note), (10.8, lambda: say(since('0', 'b', 'wasbroken') > 0 and 'BROKEN' in S['states'], '%s breaks the guard of %s: %s, %.0f health' % (a, b, sorted(S['states']), since('0', 'b', 'hp')))),
            (11, lambda: say(state('b') != 'BROKEN', 'and it finds its feet again: ' + state('b')))]
    return steps


def parry(a, b):
    def steps():
        return 10, [(0, put(a, b, 1000)), (0.1, clash(0)), (1.8, mark('0')), (1.9, bid('b', 'parry', 6)), (2, bid('a', 'strike', 2.5)), (3, note), (3.6, note),
                    (6.5, lambda: say(since('0', 'b', 'parried') > 0 and since('0', 'a', 'wasparried') > 0, '%s turns the blow of %s aside: %d, health %.0f' % (b, a, since('0', 'b', 'parried'), since('0', 'b', 'hp'))))]
    return steps


def missed(b):
    def steps():
        return 6, [(0, put('Tollkeeper', b, 1000)), (1.8, mark('0')), (2, bid('b', 'guard', 0.1)), (3.4, lambda: say(since('0', 'b', 'missed') > 0, '%s guards at nothing and is open for it' % b))]
    return steps


def locked(a, b, who, later=0.0):
    """who: a or b pushes and should win; empty: nobody does. later: how long the quicker one waits with its blow"""
    def steps():
        def push():
            if who and state(who) == 'CLASH':
                M[who].duel.bid('mash', .3)

        def over():
            r = {q: tuple(since('0', q, n) for n in ('clashwon', 'clashlost', 'clashdraw')) for q in 'ab'}
            tell('%s and %s, won lost drawn: %s' % (a, b, r))
            say(since('0', 'a', 'clash') > 0, '%s and %s lock' % (a, b))
            if who:
                say(r[who][0] > 0, 'the one that pushes wins: ' + who)
        s = [(0, put(a, b, 1000)), (0.1, clash(1)), (1.8, mark('0')), (2 + later, bid('a', 'strike', .5)), (2, bid('b', 'strike', .5))]
        s += [(2.4 + i * .2, push) for i in range(34)]
        return 13, s + [(3.4, note), (4.4, note), (5.4, note), (9.6, over), (9.7, clash(-1)), (11.6, lambda: say(all(state(q) in ('FREE', 'GUARD') for q in 'ab'), 'both are themselves again'))]
    return steps


def play(cases):
    t, s = 3.0, [(2.4, away)]
    for c in cases:
        n, steps = c()
        s += [(t + at, f) for at, f in steps]
        t += n
    w.go(sorted(s + [(t, clash(-1)), (t + .1, clear)], key=lambda x: x[0]))


def rules():
    play([fists('Tollkeeper', 'Carillon'), fists('Courser', 'Tollkeeper'), fists('Castellan', 'Castellan'), fists('Castellan', 'Tollkeeper'), fists('Thresher', 'Castellan', 1250), fists('Theodolite', 'Courser'), fists('Carillon', 'Tollkeeper')])


def guards():
    play([block('Tollkeeper', 'Castellan'), block('Castellan', 'Tollkeeper'), block('Courser', 'Carillon'), tire('Courser'), broken('Tollkeeper', 'Castellan'), broken('Castellan', 'Tollkeeper'), broken('Carillon', 'Courser')])


def parries():
    play([parry('Castellan', 'Castellan'), parry('Tollkeeper', 'Tollkeeper'), parry('Castellan', 'Tollkeeper'), parry('Courser', 'Theodolite'), missed('Tollkeeper'), missed('Castellan')])


def clashes():
    play([locked('Castellan', 'Castellan', 'a'), locked('Tollkeeper', 'Tollkeeper', 'b'), locked('Castellan', 'Tollkeeper', 'a'), locked('Courser', 'Carillon', '', .42), locked('Thresher', 'Castellan', 'b')])


rules.long, guards.long, parries.long, clashes.long = 110, 130, 100, 120


# ---------------------------------------------------------------- pictures of a clash from the side, pair by pair
class Middle:
    """the place between the two, for the camera"""
    def get_actor_location(self):
        return (M['a'].get_actor_location() + M['b'].get_actor_location()) * 0.5

    def get_actor_rotation(self):
        return M['a'].get_actor_rotation()


def bound():
    pairs = [('Castellan', 'Castellan'), ('Tollkeeper', 'Tollkeeper'), ('Castellan', 'Tollkeeper'), ('Courser', 'Theodolite'), ('Thresher', 'Carillon')]
    def side():
        # from the side, on the middle between the two
        p.view(around=Middle, yaw=78, dist=2300, high=260, up=60, fov=54)()
    s, t = [(2.4, away)], 3.0
    for i, (a, b) in enumerate(pairs):
        s += [(t, put(a, b, 1050, hulls=330)), (t + .1, clash(1)), (t + 1.4, side), (t + 1.8, bid('a', 'lock', 1))]
        s += [(t + 2.0 + k * .1, p.pic('duel_bound_%d_%d' % (i, k))) for k in range(3)] + [(t + 2.6 + k * .55, p.pic('duel_bound_%d_%d' % (i, k + 3))) for k in range(7)]
        s += [(t + 2.4 + k * .2, bid('a', 'mash', .3)) for k in range(18)]
        t += 9
    w.go(sorted(s + [(t, clash(-1)), (t + .1, clear)], key=lambda x: x[0]))


bound.long = 150


# ---------------------------------------------------------------- minds against each other, nobody told what to do
def minds(pairs=(('Castellan', 'Tollkeeper'), ('Courser', 'Carillon'), ('Tollkeeper', 'Thresher'), ('Thresher', 'Theodolite'))):
    # not Theodolite and Courser: both like their distance and never come within reach of each other
    s, t = [(2.4, away)], 3.0
    for i, (a, b) in enumerate(pairs):
        def tally(a=a, b=b):
            for q, n in (('a', a), ('b', b)):
                tell('%s: %s' % (n, ', '.join('%s %d' % (x, since('0', q, x)) for x in WORDS if since('0', q, x))))
            say(sum(since('0', q, x) for q in 'ab' for x in ('washit', 'blocked', 'wasparried')) > (1 if b == 'Theodolite' else 4), '%s and %s fight hand to hand by themselves' % (a, b))
        s += [(t, put(a, b, 1600, False)), (t + .1, clash(-1)), (t + 1.6, mark('0')), (t + 5, cam())] + [(t + 3 + k * 3, heal) for k in range(12)]
        s += [(t + 6 + k * 7, p.pic('duel_minds_%d_%d' % (i, k))) for k in range(5)] + [(t + 40, tally)]
        t += 42
    w.go(sorted(s + [(t, clear)], key=lambda x: x[0]))


minds.long = 200


# ---------------------------------------------------------------- pictures of every movement, held still at points of it
STILLS = ('guard 0.5', 'charge 1', 'heavy .27', 'heavy .4', 'parry .3', 'missed .4', 'deflected .15', 'deflected .4', 'flinch .15', 'flinch .42', 'broken .06', 'broken .34', 'broken .6', 'clash 0', 'clash .5', 'clash 1', 'won .28', 'lost .1', 'lost .48', 'parted .3')
CHAIN = dict(Tollkeeper=('jab .26', 'jab .47', 'hook .28', 'hook .47', 'uppercut .32', 'uppercut .5', 'uppercut .6'), Carillon=('swipe .3', 'swipe .5', 'back .28', 'back .49'),
             Courser=('slashR .24', 'slashR .48', 'slashL .24', 'slashL .48', 'stab .26', 'stab .46'), Thresher=('over .32', 'over .5', 'across .32', 'across .57', 'back .28', 'back .55'),
             Theodolite=('sweep .28', 'sweep .49', 'back .28', 'back .49', 'thrust .28', 'thrust .46'))


def looks(kind, only=None, yaw=125, dist=2300, up=0):
    def hand():
        return next(c for c in M['a'].get_components_by_class(unreal.DHMechFists) if str(c.get_name()) != 'Jaws')

    def show(x):
        n, at = x.split()
        return lambda: hand().show(n, float(at))
    s, t = [(2.4, away), (3, put(kind, 'Tollkeeper', 3400)), (4.5, cam(yaw, dist, 260, up, 44))], 5.2
    for i, x in enumerate(only or CHAIN[kind] + STILLS):
        s += [(t, show(x)), (t + .55, p.pic('duel_%s_%02d' % (kind, i)))]
        t += .8
    w.go(s + [(t, lambda: hand().show('None', 0)), (t + .3, clear)])


looks.long = 90
SWORD = ['11 .3', '11 .43', '11 .53', '11 .66', '6 1', '7 .2', '7 .4', '9 .5', '13 .22', '13 .5', '14 .4', '15 .15', '15 .4', '16 .15', '16 .42', '17 .05', '17 .13', '17 .3', '17 .48', '18 0', '18 .5', '18 1', '19 .28', '20 .1', '20 .48', '21 .3']


def sword(yaw=125, tag='Castellan'):
    """the same for the Castellan and his blade; the numbers are those of EDHSwordMove"""
    def hand():
        return M['a'].get_components_by_class(unreal.DHMechSword)[0]

    def show(x):
        n, at = x.split()
        return lambda: hand().show(int(n), float(at))
    s, t = [(2.4, away), (3, put('Castellan', 'Tollkeeper', 3400)), (4.5, cam(yaw, 2700, 260, 0, 46))], 6.0
    for i, x in enumerate(SWORD):
        s += [(t, show(x)), (t + .55, p.pic('duel_%s_%02d' % (tag, i)))]
        t += .8
    w.go(s + [(t, lambda: hand().show(-1, 0)), (t + .3, clear)])


sword.long = 190


# ---------------------------------------------------------------- she sits in one herself: keys, view, meter, the way back
def hers(kind='Castellan', foe='Tollkeeper', every=.16, whole=True):
    """whole: with the other keys and with pictures, which slow the thumb down; else only the struggle"""
    def seat():
        p.me().set_actor_location(unreal.Vector(AT[0], AT[1], ground(*AT) + 700), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-3, yaw=0))

    def there():
        m = p.bench().spawn_mech(KIND[foe], 1)
        x, y = p.me().get_actor_location().x + 1080, p.me().get_actor_location().y
        half = m.capsule_component.get_scaled_capsule_half_height()
        m.set_actor_location_and_rotation(unreal.Vector(x, y, ground(x, y) + half + 20), unreal.Rotator(roll=0, pitch=0, yaw=180), False, True)
        m.duel.set_editor_property('bPuppet', True)
        if 'b' in M:
            M['b'].destroy_actor()
        M.update(a=p.me(), b=m)
        near(p.me(), m, 330)
        p.bench().set_invulnerable(True)

    def eye(tag):
        def f():
            c = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0)
            S[tag] = (c.get_fov_angle(), (c.get_camera_location() - p.me().get_actor_location()).length(), unreal.GameplayStatics.get_global_time_dilation(p.world()))
            tell('%s: angle %.0f, %.0f cm away, clock %.2f' % ((tag,) + S[tag]))
        return f

    def same():
        a, b = S['before'], S['after']
        say(abs(a[0] - b[0]) < 1.5 and abs(a[1] - b[1]) < 220 and abs(b[2] - 1) < .01, 'her own view and the clock are back')

    def struggled():
        r = tuple(since('1', 'a', n) for n in ('clashwon', 'clashlost', 'clashdraw'))
        say(since('1', 'a', 'clash') > 0 and sum(r) > 0, 'a clash with the key: won %d, lost %d, drawn %d' % r + ', %d presses counted' % since('1', 'a', 'press'))
    face = p.look_at(lambda: M['b'], 100)
    s = [(2.4, seat), (3.4, p.board(KIND[kind])), (5, seat), (7, there), (8.4, face), (8.5, clash(0)), (9, eye('before')), (9, mark('0')),
         (9.2, p.key('E', .12)), (9.75, p.shot('duel_her_blow')), (10.4, p.key('E', .12)), (11, note), (13, lambda: say(since('0', 'b', 'washit') > 0, 'her blows land with the key: %d' % since('0', 'b', 'washit'))),
         (13.4, face), (13.5, p.key('E', 1.4)), (14.6, p.shot('duel_her_charge')), (15.2, p.shot('duel_her_heavy')), (17, lambda: say(since('0', 'a', 'hitheavy') > 0, 'held and let go: the great blow')),
         (18, face), (18.4, p.key('R', 1.6)), (19.4, p.shot('duel_her_guard')), (19.5, lambda: say(state('a') == 'GUARD', 'the guard is up with the key: ' + state('a'))),
         (21.4, there), (22.0, face), (22.3, clash(1)), (22.4, mark('1')), (22.6, bid('a', 'lock', 1))]
    s = s if whole else [x for x in s if x[0] < 8 or 8.9 < x[0] < 9.05 and x[1] is s[5][1] or x[0] > 21]
    s += [(22.8 + i * every, p.key('E', every * .45)) for i in range(int(4.3 / every))]
    s += [(22.7 + i * .5, p.shot('duel_her_clash%d' % i)) for i in range(9)] if whole else [(24.4, p.pic('duel_her_push')), (25.4, p.pic('duel_her_push2'))]
    s += [(23.6, eye('in it')), (24, note), (25, note)]
    s += [(29.5, struggled), (30, clash(-1)), (31, face), (31.8, eye('after')), (32, same), (32.2, p.key('W', 1.5)),
          (33.2, lambda: say(p.me().get_velocity().length() > 150, 'and she walks again: %.0f' % p.me().get_velocity().length())), (34.4, M.clear)]
    w.go(sorted(s, key=lambda x: x[0]))


hers.long = 80


def push():
    """she presses as fast as a thumb can, seven times a second, against one of her own weight: this has to be won"""
    hers(every=.14, whole=False)


push.long = 80


FIN = {'Tollkeeper': (125, 2500, 60), 'Carillon': (125, 2600, 60), 'Courser': (125, 2300, 0), 'Thresher': (-125, 3300, 200), 'Theodolite': (125, 2700, 150)}


def ends():
    """the finishing blow of each, stopped at seven moments"""
    s, t = [(2.4, away)], 3.0
    at = (.1, .18, .25, .3, .36, .5, .7)
    for k, (yaw, dist, up) in FIN.items():
        hand = lambda: next(c for c in M['a'].get_components_by_class(unreal.DHMechFists) if str(c.get_name()) != 'Jaws')
        s += [(t, put(k, 'Tollkeeper', 3400)), (t + 1.2, cam(yaw, dist, 260, up, 44))]
        s += [(t + 2 + i * .7, lambda x=x: hand().show('finish', x)) for i, x in enumerate(at)] + [(t + 2.5 + i * .7, p.pic('duel_end_%s_%d' % (k, i))) for i in range(len(at))]
        t += 7.4
    blade = lambda: M['a'].get_components_by_class(unreal.DHMechSword)[0]
    s += [(t, put('Castellan', 'Tollkeeper', 3400)), (t + 1.2, cam(125, 2700, 260, 0, 46))]
    s += [(t + 2 + i * .7, lambda x=x: blade().show(12, x)) for i, x in enumerate(at)] + [(t + 2.5 + i * .7, p.pic('duel_end_Castellan_%d' % i)) for i in range(len(at))]
    w.go(s + [(t + 8, clear)])


ends.long = 160


def open_then(it, who):
    """as soon as that one stands with its guard broken, the other charges to the full"""
    return lambda: state(it) == 'BROKEN' and M[who].duel.bid('heavy', 1.15)


def finish(kinds=('Castellan', 'Tollkeeper', 'Courser')):
    """the whole of it: the guard broken by a great blow, then the finishing blow on the one that stands open"""
    s, t = [(2.4, away)], 3.0
    for k in kinds:
        s += [(t, put(k, 'Tollkeeper', hulls=300)), (t + 1.2, lambda: p.view(around=Middle, yaw=80, dist=2300, high=260, up=60, fov=54)()), (t + 1.6, mark('0')), (t + 1.7, bid('b', 'guard', 3.4)), (t + 2.4, bid('a', 'heavy', 1.3))]
        s += [(t + 2.6 + i * .1, open_then('b', 'a')) for i in range(45)] + [(t + 5.2 + i * .3, p.pic('duel_fin_%s_%02d' % (k, i))) for i in range(9)]
        s += [(t + 10, lambda k=k: say(since('0', 'a', 'finish') > 0 and since('0', 'b', 'washit') > 0, '%s ends it: guard broken %d, finishing blow %d, %d of its health' % (k, since('0', 'a', 'broke'), since('0', 'a', 'finish'), since('0', 'b', 'hp'))))]
        t += 11
    w.go(sorted(s, key=lambda x: x[0]) + [(t, clear)])


finish.long = 120
TESTS = [rules, guards, parries, clashes, hers, minds]


# ---------------------------------------------------------------- one great blow on a guard, looked at closely
def close():
    s, t = [(2.4, away)], 3.0
    for a, b in (('Tollkeeper', 'Castellan'), ('Tollkeeper', 'Castellan'), ('Carillon', 'Castellan'), ('Castellan', 'Tollkeeper')):
        s += [(t, put(a, b, 1000)), (t + .1, clash(0)), (t + 1.6, bid('b', 'guard', 6)), (t + 2.2, mark('0')), (t + 2.4, bid('a', 'heavy', 1.4))] + [(t + 2.6 + i * .2, note) for i in range(14)]
        t += 7
    w.go(sorted(s + [(t, clash(-1)), (t + .1, clear)], key=lambda x: x[0]))


close.long = 60


def count_ends(kinds=('Castellan', 'Courser', 'Thresher', 'Castellan', 'Courser')):
    """the finishing blows without pictures, with every number written down"""
    s, t = [(2.4, away)], 3.0
    for k in kinds:
        s += [(t, put(k, 'Tollkeeper', hulls=300)), (t + 1.2, cam()), (t + 1.6, mark('0')), (t + 1.7, bid('b', 'guard', 3.4)), (t + 2.4, bid('a', 'heavy', 1.3))]
        s += [(t + 2.6 + i * .1, open_then('b', 'a')) for i in range(45)] + [(t + 3.4 + i * .15, note) for i in range(28)]
        s += [(t + 8, lambda k=k: say(since('0', 'a', 'finish') > 0 and since('0', 'b', 'washit') > 0, '%s ends it: guard broken %d, finishing blow %d, %d of its health' % (k, since('0', 'a', 'broke'), since('0', 'a', 'finish'), since('0', 'b', 'hp'))))]
        t += 9
    w.go(sorted(s, key=lambda x: x[0]) + [(t, clear)])


count_ends.long = 90


def aim(moves=('8 .28', '8 .42', '12 .31', '12 .45')):
    """does the blade point at the middle of the other one? From above and from behind, with the place of the blade written down"""
    blade = lambda: M['a'].get_components_by_class(unreal.DHMechSword)[0]

    def where(x):
        def f():
            a, b, m = M['a'], M['b'], M['a'].mesh
            o, r = a.get_actor_location(), a.get_actor_transform()
            for n in ('edge_1', 'edge_2'):
                v = r.inverse_transform_location(m.get_socket_location(n))
                tell('%s %s: %.0f ahead, %.0f to the right, %.0f up; the other one %.0f ahead' % (x, n, v.x, v.y, v.z, (b.get_actor_location() - o).length()))
        return f
    s, t = [(2.4, away), (3, put('Castellan', 'Tollkeeper', hulls=120)), (4.2, lambda: p.view(around=Middle, yaw=10, dist=1500, high=1500, up=0, fov=60)())], 5.0
    for i, x in enumerate(moves):
        n, at = x.split()
        s += [(t, lambda n=n, at=at: blade().show(int(n), float(at))), (t + .7, where(x)), (t + .75, p.pic('duel_aim_%d' % i))]
        t += 1.2
    w.go(s + [(t, clear)])


aim.long = 40
