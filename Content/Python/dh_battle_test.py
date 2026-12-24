"""The machines of the airship station: guard, the machine that fetches her, the fight, losing, a new beginning, winning.
    import dh_battle_test as b; b.guard()      also b.fight(), b.lose(), b.wreck(), b.win(); each begins and ends play by itself"""
import json
import unreal
import dh_play as p
import dh_watch_test as w

# cm; the middle of the station, from the plan of the ship; the posts are measured along the axes of the world
MID, YAW = tuple(v * 100.0 for v in json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + 'DragonsHeaven/Data/airship.json', encoding='utf-8'))['station']['at'][:2]), 0.0
S = {'z': 0.0, 'spots': {}, 'seen': [], 'won': 0}


def say(ok, what):
    p.LOG.append('%.1f %s %s' % (p.R['t'], 'ok' if ok else 'WRONG', what))


def B():
    return p.sub(unreal.DHMechBattle)


def state():
    return str(B().get_state()).split('.')[-1].split(':')[0].upper()


def ground(x, y):
    r = unreal.SystemLibrary.line_trace_single(p.world(), unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    return r.to_tuple()[4].z if r else None


def there(x, y):
    """x to the east and y to the south of the middle of the station, m"""
    r = unreal.Rotator(roll=0, pitch=0, yaw=YAW)
    v = r.get_forward_vector() * (x * 100) + r.get_right_vector() * (y * 100)
    return MID[0] + v.x, MID[1] + v.y


def hang(x=0, y=-60):
    """over the place until the desert has come in"""
    def f():
        a, b = there(x, y)
        p.me().character_movement.disable_movement()
        p.me().set_actor_location(unreal.Vector(a, b, 9000), False, True)
        S['at'] = (a, b)
    return f


def down():
    z = ground(*S['at'])
    say(z is not None, 'there is ground at the station: %s' % z)
    S['z'] = z or 0.0
    p.me().set_actor_location(unreal.Vector(S['at'][0], S['at'][1], S['z'] + 100), False, True)
    p.me().character_movement.set_movement_mode(unreal.MovementMode.MOVE_FALLING)


def deploy():
    x, y = MID
    say(B().deploy('AirshipStation', unreal.Vector(x, y, ground(x, y) or S['z']), YAW), 'deployed: ' + state())


def note(tag=''):
    def f():
        m = p.me()
        line = '%.1f %s %s, hers %.0f' % (p.R['t'], tag, B().report(), m.health.health if hasattr(m, 'health') and hasattr(m, 'weapons') else m.vitals.health if hasattr(m, 'vitals') else -1)
        p.LOG.append(line)
        print('NOTE ' + line)                                        # also at once: a test that is cut off keeps what it saw
    return f


def hers():
    """on foot or aboard, the figure herself"""
    return unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHAvocet)[0]


def hurt(who, much, by=None):
    unreal.GameplayStatics.apply_damage(who, much, None, by, unreal.DamageType)


def begin_words():
    return [(2, hang()), (7, down), (8, deploy)]


def stand(kind='extraction'):
    """her machine beside her"""
    def f():
        a, b = there(25, -60)
        say(B().send_extraction(unreal.Vector(a, b, ground(a, b)), YAW), 'her machine is sent')
    return f


def board():
    m = B().get_extraction()
    say(bool(m) and B().is_extraction_there(), 'her machine is there: %s' % (m and m.get_name()))
    if m:
        m.board(p.pc())
    say(B().is_aboard(), 'she is aboard')


# ---------------------------------------------------------------- the tests
def guard():
    def first():
        S['spots'] = {m.get_name(): m.get_actor_location() for m in B().get_machines()}
        say(len(S['spots']) == 5, '%d machines stand there' % len(S['spots']))

    def second():
        far = [(m.get_actor_location() - S['spots'][m.get_name()]).length() for m in B().get_machines() if m.get_name() in S['spots']]
        say(bool(far) and max(far) < 300, 'nobody has left his post: %s cm' % [round(d) for d in far])
        say(hers().vitals.health == hers().vitals.max_health, 'nobody has shot at her: %.0f' % hers().vitals.health)
        say(state() == 'GUARD', state())

    def strike():
        m = B().get_machines()[0]
        S['hit'] = m
        hurt(m, 200, hers())

    def third():
        say(state() == 'GUARD', 'struck, and still on guard: ' + B().report())

    def begin():
        say(B().begin(), 'begins')
        say(not B().begin(), 'and not twice')
    w.go(begin_words() + [(15, first), (16, note('guard')), (17, p.shot('battle_guard')), (28, second), (29, strike), (34, third), (62, note('later')), (62.2, begin), (64, note('fight')), (66, note('fight'))])


def pilot(on=True):
    """an unremarkable pilot: looks at the nearest, holds the trigger, goes round"""
    def nearest():
        a = p.me().get_actor_location()
        m = [x for x in B().get_machines() if not x.is_wrecked()]
        return min(m, key=lambda x: (x.get_actor_location() - a).length(), default=None)

    def f():
        t = nearest()
        if t and isinstance(p.me(), unreal.DHMech):
            eye = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location()
            at = t.get_actor_location() + t.get_velocity() * 0.35
            p.pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, at))
    return f


def fight(secs=330):
    keys = []
    t = 26.0
    while t < secs:
        keys += [(t + i * .1, pilot()) for i in range(40)]
        k = 'LeftMouseButton+' + ('A' if int(t / 4) % 2 else 'D') + ('+W' if int(t / 4) % 3 == 0 else '')
        keys += [(t, p.key(k, 3.4)), (t + 1.2, p.key('RightMouseButton', .5)), (t + 2.4, p.key('Q', .2)), (t + 3.6, p.key('E', .2))]
        t += 4.0
    ends = {'told': False}

    def look():
        if state() in ('WON', 'LOST') and not ends['told']:
            ends['told'] = True
            say(True, 'over: ' + B().report())
            p.R['steps'][:] = [(p.R['t'] + 1 + k * .3, x[1]) for k, x in enumerate(p.R['steps'][-2:])]           # on to the end
            p.R['i'] = 0
    steps = (begin_words() + [(10, stand()), (24, board), (25.5, lambda: say(B().begin(), 'begins'))] + keys + [(27 + i * 3, note()) for i in range(int((secs - 27) / 3))] + [(28 + i * 1.5, look) for i in range(int((secs - 28) / 1.5))]
         + [(40, p.shot('battle_1')), (55, p.shot('battle_2')), (80, p.shot('battle_3')), (110, p.shot('battle_4'))])
    w.go(sorted(steps, key=lambda x: x[0]))


fight.long = 420


def lose():
    def die():
        hers().vitals.set_editor_property('health', 1.0)
        hurt(hers(), 500, B().get_machines()[0])

    def again():
        say(B().retry(), 'back to the beginning: ' + state())
        say(B().count_standing() == 5, '%d stand' % B().count_standing())
    w.go(begin_words() + [(14, stand()), (15, lambda: say(B().begin(), 'begins')), (15.5, lambda: hurt(B().get_machines()[1], 99999)), (18, note('before')), (19, die), (20, lambda: say(state() == 'LOST', 'she has fallen: ' + state())), (24, again),
                          (30, note('after')), (30.2, lambda: say(state() == 'GUARD' and len(B().get_machines()) == 5, 'all are back on guard')), (42, lambda: say(B().is_extraction_there(), 'and her machine too')), (43, lambda: say(B().begin(), 'begins once more')), (45, note('again'))])


def wreck():
    def gone():
        hurt(p.me(), 99999, B().get_machines()[0])
    w.go(begin_words() + [(10, stand()), (24, board), (25, lambda: say(B().begin(), 'begins')), (27, gone), (29, lambda: say(not B().is_aboard() and state() == 'FIGHT', 'on foot, the fight goes on: %.0f' % hers().vitals.health)),
                          (40, note('waiting')), (62, note('waiting')), (63, lambda: say(hers().vitals.is_alive(), 'she lives: %.0f' % hers().vitals.health)), (63.5, board), (66, note('aboard'))])


def win():
    def hit(i):
        return lambda: [hurt(m, 99999, p.me()) for m in B().get_machines()[:i]]
    w.go(begin_words() + [(10, stand()), (24, board), (25, lambda: say(B().begin(), 'begins')), (28, hit(2)), (30, note('two less')), (30.5, lambda: say('joined' in B().report().split('|')[4], 'the reserve has joined')),
                          (33, hit(5)), (35, lambda: say(state() == 'WON', 'won: ' + B().report())), (36, lambda: say(not B().begin() and not B().retry(), 'and it stays so')), (40, p.shot('battle_won'))])


TESTS = [guard, wreck, lose, win]
