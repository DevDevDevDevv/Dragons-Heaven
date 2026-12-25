"""The two ways of the airship mission through an EMPTY ship: whoever is aboard is taken out all the time, so whatever still holds her is the ship.

    import dh_empty_ship_test as e
    e.main()        # from the hold to the archive, about 3 minutes
    e.escape()      # out of the shaft to the roof, about 100 seconds
A place where she is held prints HOLDS with what stands there (actor, part, where it was touched)."""
import math
import unreal
import dh_airship_test as t
import dh_interact_test as i
import dh_play as p
import dh_whole_test as w
from dh_watch_test import say

PEOPLE = [getattr(unreal, n) for n in ('DHFighter', 'DHCivilian') if hasattr(unreal, n)]


def _empty():
    n = 0
    for c in PEOPLE:
        for q in unreal.GameplayStatics.get_all_actors_of_class(p.world(), c):
            if q != p.me():
                q.destroy_actor()
                n += 1
    return n


def _before(on):
    """what stands before her, all round, a hand's breadth away"""
    me, seen = p.me(), {}
    c = me.get_actor_location()
    for k in range(12):
        a = math.radians(k * 30)
        h = unreal.SystemLibrary.sphere_trace_single_by_profile(p.world(), c, c + unreal.Vector(math.cos(a) * 45, math.sin(a) * 45, 0), 28, 'Pawn', False, [me],
                                                               unreal.DrawDebugTrace.NONE, True)
        if h:
            b = h.to_tuple()
            who, part, at = b[9], b[10], b[5]
            q = unreal.MathLibrary.inverse_transform_location(on.get_actor_transform(), at)
            seen['%s.%s' % (who and who.get_name(), part and part.get_name())] = '%.1f %.1f %.1f' % (q.x / 100, q.y / 100, q.z / 100)
    return seen


def _alone(steps):
    out, clock, was, still, told = 0, 0.0, None, 0.0, False
    last = p.R['t']
    for n in steps:
        dt, last = p.R['t'] - last, p.R['t']
        clock -= dt
        if clock <= 0:
            out, clock = out + _empty(), .3
        me = w.local(t.ship())
        still = still + dt if was and math.dist(me, was) < .012 else 0.0
        if still > 1.1 and not told:
            say('HOLDS at %.1f %.1f %.1f: %s' % (me + (_before(t.ship()),)))
        told, was = still > 1.1, me
        yield n
    say('%d people taken out on the way' % out)


def _run(where, name, longest):
    def play():
        t.safe()()
        way = w.way_of(name)
        if where == 'Escape':                           # she is still in the shaft: out with F, and on from where she comes out
            yield ('in the shaft', lambda: t.vents().is_inside(), 10)
            yield 1.0
            i.press('F')()
            yield ('out of the shaft', lambda: not t.vents().is_inside(), 10)
            me = w.local(t.ship())
            k = min(range(len(way)), key=lambda n: math.dist(me, way[n]))
            way = [list(me)] + way[k:]
        else:
            t.to(*(list(way[0]) + [0])[:4])()
        _empty()
        yield 1.0
        for n in _alone(w.walk(t.ship, way, name)):
            yield n
    w.drive(play, lambda s: t.go([(2.4, t.at(where))] + [(q[0] + 2, q[1]) for q in s]), longest)


def main():
    _run('Climb', 'main', 280)
main.long = 330


def escape():
    _run('Escape', 'escape', 150)
escape.long = 190
