"""Only the speeder may be ridden in the city.

    import dh_streets_test as t
    t.parked()      # a mech in the city offers nothing; the same one outside is boarded with F
    t.gate()        # the tank and a mech ride at the gate and are stopped before it; the speeder rides through
"""
import math
import unreal
import dh_play as p
import dh_city_test as c

REACH = 55500.0
MID = (140000.0, 3000.0)


def away(a=None):
    at = (a or p.me()).get_actor_location()
    return math.hypot(at.x - MID[0], at.y - MID[1])


def check(ok, what):
    p.LOG.append('%s %s' % ('ok   ' if ok else 'WRONG', what))
    print(p.LOG[-1])


def kind():
    return p.me().get_class().get_name()


def put(a, x, y, up, yaw=0.):
    a.set_actor_location(unreal.Vector(x * 100, y * 100, c.ground(x, y) * 100 + up), False, True)
    a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
    p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw))


def find(cls):
    q = [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), cls) if not a.get_editor_property('ai_enabled')]
    return q[0] if q else None


def call(what):
    """asks for a machine as the watch does; says what was answered"""
    def f():
        p.LOG.append('%s: %s' % (what, p.sub(unreal.DHDeliverySubsystem).call(what)))
        print(p.LOG[-1])
    return f


def beside(cls, gap=520.):
    """her next to it, looking at it"""
    def f():
        m = find(cls)
        if not m:
            return check(False, 'no %s has come' % cls.__name__)
        at = m.get_actor_location()
        put(p.me(), at.x / 100 - gap / 100, at.y / 100, 100, 0)
    return f


def finish():
    print('STREETS ' + ' | '.join(l for l in p.LOG if 'step' in l))
    p.throttle(True)
    p.end()


def parked():
    """a mech is called in the city: it stands there and cannot be boarded; called outside, it can"""
    mech = unreal.DHCastellan

    def square():
        (x, y, up), to, _ = c.streets(['bazaar'], 0)['s_bazaar']
        put(p.me(), x, y, 100, math.degrees(math.atan2(to[1] - y, to[0] - x)))

    c._go([(4.0, p.on_foot), (6.0, square), (8.0, call('Castellan')), (30.0, beside(mech)), (32.0, p.shot('st_parked')),
           (32.2, lambda: check(unreal.DHStreetsSubsystem.forbids(find(mech)), 'a mech in the city is not to be ridden')),
           (32.5, p.key('F')), (33.8, lambda: check('Avocet' in kind(), 'F beside it in the city: still on foot (%s)' % kind())),
           (34.0, lambda: find(mech).board(p.pc())), (34.6, lambda: check('Avocet' in kind(), 'nor by any other way')),
           (35.0, lambda: put(p.me(), 790, 30, 100, 180)), (37.0, call('Castellan')), (58.0, beside(mech)), (60.0, p.shot('st_outside')),
           (60.1, lambda: check(not unreal.DHStreetsSubsystem.forbids(find(mech)), 'outside the gate it may be')),
           (60.5, p.key('F')), (61.8, lambda: check('Castellan' in kind(), 'F beside it outside: aboard (%s)' % kind())), (62.0, finish)], True)


def gate():
    """W held down towards the gate, in the tank, in a mech, on a speeder"""
    def held(what):
        def f():
            a = away()
            check(-200 < a - REACH < 700 and p.sub(unreal.DHStreetsSubsystem).is_held(), '%s stands before the gate, %.1f m from the line (%s)' % (what, (a - REACH) / 100, kind()))
        return f

    def start(x):
        return lambda: put(p.me(), x, 30, 700, 0)

    T = {}

    def tank():
        p.bench().set_ai(False)                                  # hers: one the computer drives lets nobody in
        T['v'] = p.bench().spawn_vehicle(0)
        T['v'].board(p.pc()) if T['v'] else check(False, 'no tank has come')

    def parked_tank():
        """the same tank set down behind the gate, she beside it"""
        put(T['v'], 900, 30, 250, 0)
        put(p.me(), 893, 30, 100, 0)
        check(unreal.DHStreetsSubsystem.forbids(T['v']), 'a tank in the city is not to be ridden')
        check(not T['v'].get_editor_property('ai_enabled'), 'nobody else drives it')
        T['v'].board(p.pc())
    w = p.key
    c._go([(4.0, lambda: put(p.me(), 760, 30, 100, 180)), (5.0, tank), (6.5, lambda: check('Tank' in kind(), 'aboard the tank (%s)' % kind())), (7.0, start(800)), (8.5, w('W', 11.5)), (20.0, held('the tank')), (20.1, p.shot('st_gate_tank')),
           (20.5, w('F')), (21.8, lambda: check('Avocet' in kind(), 'she climbs out of the tank (%s)' % kind())), (22.0, parked_tank), (22.8, lambda: check('Avocet' in kind(), 'and does not get back in inside the city')), (22.9, lambda: T['v'].destroy_actor()),
           (23.0, lambda: put(p.me(), 780, 60, 100, 180)), (24.0, call('Castellan')), (45.0, beside(unreal.DHCastellan)), (46.0, w('F')), (47.5, lambda: check('Castellan' in kind(), 'aboard the mech (%s)' % kind())),
           (48.0, start(800)), (50.0, w('W', 12.)), (50.2, w('LeftShift', 11.)), (61.5, held('the mech at full speed')), (61.6, p.shot('st_gate_mech')),
           (62.5, w('F')), (64.0, lambda: check('Avocet' in kind(), 'she climbs down (%s)' % kind())),
           (64.5, lambda: put(p.me(), 780, 0, 100, 180)), (65.0, call('Whimbrel')), (82.0, beside(unreal.DHSpeeder, 260.)), (83.0, w('F')), (84.5, lambda: check('Speeder' in kind(), 'aboard the speeder (%s)' % kind())),
           (85.0, start(815)), (87.0, w('W', 9.)), (96.5, lambda: check(away() < REACH - 1500 and 'Speeder' in kind(), 'the speeder rides in, %.0f m past the line' % ((REACH - away()) / 100))), (96.6, p.shot('st_gate_speeder')), (98.0, finish)], True)
