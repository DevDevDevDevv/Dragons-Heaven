"""Momentum (DHMomentum.h): what fills the strip and what empties it, on the level spot near where she begins.

    import dh_momentum_test as t
    t.rules()           # what each feat is worth, said to it directly; the strip and the sign over somebody, pictures
    t.fight()           # the same from a real fight: blows that land, a blow slipped, a blow beaten aside, a blow taken
Pictures: Saved/Screenshots/WindowsEditor/mo_*.png. Numbers: Content/DragonsHeaven/Data/momentum.json"""
import json
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, go
from dh_interact_test import check
from dh_sneak_test import stand, guard, H

M, F, IN = unreal.DHMomentumSubsystem, unreal.DHFeat, unreal.DHFightInput
WORTH = json.load(open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/momentum.json', encoding='utf-8'))
S = {}
GUARD = 'RightMouseButton'         # the pawn asks the key itself every frame: a guard raised by name would be down again at once


def mo():
    return p.sub(M)


def fighter(a=None):
    return (a or p.me()).get_component_by_class(unreal.DHFightComponent)


def vitals(a=None):
    return (a or p.me()).get_component_by_class(unreal.DHVitalsComponent)


def to(x):
    return lambda: mo().set_amount(x)


def feed(feat, *names):
    def f():
        for n in names:
            M.feed(p.me(), feat, n, H.get('g'))
    return f


def was():
    S['was'] = mo().get_amount()


def won(least, most, what):
    def f():
        d = mo().get_amount() - S['was']
        check(least - .012 <= d <= most + .012, '%s: %+.3f, meant %.3f to %.3f | %s' % (what, d, least, most, mo().report()))
        was()
    return f


def blow(stagger, damage=1.0):
    def f():
        h = unreal.DHHit()
        h.set_editor_property('damage', damage)
        h.set_editor_property('stagger', stagger)
        h.set_editor_property('direction', p.me().get_actor_forward_vector() * -1.0)
        vitals().apply_hit(h)
    return f


def rules():
    w, a = WORTH, WORTH['again']
    s = [(2.4, i.clear), (2.8, stand()), (3.0, guard('g', 160, 0, 180)), (3.1, lambda: H['g'].set_editor_property('ai_enabled', False)), (3.4, to(0)), (3.5, was)]
    # one frame each: nothing sinks between the question and the answer
    for k, (what, do, least, most) in enumerate((
            ('four different blows', feed(F.BLOW, 'Light', 'Heavy', 'Shove', 'Grab'), 4 * w['blow'], 4 * w['most']),
            ('the same blow four times more', feed(F.BLOW, 'Grab', 'Grab', 'Grab', 'Grab'), 4 * w['blow'] * w['same'], 4 * w['blow'] * w['same']),
            ('a dodge', feed(F.DODGE, 'Light_1'), w['dodge'], w['dodge']),
            ('a second and a third dodge', feed(F.DODGE, 'Light_2', 'Heavy'), w['dodge'] * (a + a * a), w['dodge'] * (a + a * a)))):
        s += [(3.6 + .3 * k, do), (3.6 + .3 * k, won(least, most, what))]
    s += [(5.0, to(0)), (5.0, was), (5.0, feed(F.COUNTER, 'Parry')), (5.0, won(w['counter'], w['counter'], 'a counter')),
          (5.1, feed(F.ENVIRONMENT, 'Wall')), (5.1, won(w['environment'], w['environment'], 'a wall')),
          (5.2, lambda: M.feed(H['g'], F.COUNTER, 'Parry', p.me())), (5.2, won(0, 0, 'what somebody else does')),
          (5.3, p.look(yaw=0, pitch=-8)), (6.0, p.shot('mo_some')),
          (6.4, lambda: check(not M.is_full(p.me()) and not M.spend(p.me(), H['g']), 'not enough yet, nothing is spent')),
          (6.6, to(1)), (6.6, lambda: check(M.is_full(p.me()) and M.share(p.me()) == 1.0 and M.share(H['g']) == 0.0, 'full, and hers alone'))]
    s += [(6.7 + .03 * k, lambda: M.mark(p.me(), H['g'])) for k in range(50)] + [(7.6, p.shot('mo_full'))]
    s += [(8.4, was), (8.4, blow(.5)), (8.4, won(-w['flinch'], -w['flinch'], 'a flinch')),
          (9.6, blow(1.2)), (9.6, won(-w['stagger'], -w['stagger'], 'a stagger')),
          (12.0, to(1)), (12.0, lambda: check(M.spend(p.me(), H['g']) and mo().get_amount() == 0.0 and not M.spend(p.me(), H['g']), 'spent once, and then empty')),
          (12.5, to(.5)), (12.5 + w['rest'] - .4, lambda: check(abs(mo().get_amount() - .5) < .001, 'it stays a while: %.3f' % mo().get_amount())),
          (12.5 + w['rest'] + 2.5, lambda: check(.5 - w['sink'] * 3 < mo().get_amount() < .5 - w['sink'] * 1.8, 'and then sinks: %.3f' % mo().get_amount())),
          (12.5 + w['rest'] + 2.6, lambda: say(mo().report()))]
    go(s)


def fight():
    """her blows by her own key, his by name and at a known moment"""
    him = lambda move: (lambda: check(fighter(H['g']).attack(move, p.me()), 'he strikes: ' + move))
    press = lambda k: (lambda: fighter().press(k))

    def whole():
        for a in (p.me(), H['g']):
            vitals(a).heal(10000)

    def more(what, field):
        def f():
            r = mo().report()
            n = int(r.split(field + ' ')[1].split(',')[0].split('|')[0])
            check(n > S.get(field, 0) and mo().get_amount() > S['was'], '%s | %s' % (what, r))
            S[field] = n
            was()
        return f

    def at(d):
        def f():
            a = p.me().get_actor_location()
            H['g'].set_actor_location(a + unreal.Vector(d, 0, 0), False, True)
            i.turn(0)()
        return f
    s = [(2.4, i.clear), (2.8, stand()), (3.0, guard('g', 130, 0, 180)), (3.1, lambda: H['g'].set_editor_property('ai_enabled', False)), (3.2, lambda: vitals(H['g']).set_max_health(4000, True)), (3.4, to(0)), (3.5, was),
         (4.0, press(IN.LIGHT)), (5.0, more('a light blow lands', 'blows')),
         (5.6, at(130)), (5.8, press(IN.HEAVY)), (7.2, more('a heavy one after it', 'blows')), (7.3, p.shot('mo_blows'))]
    # he strikes, she is gone when it arrives: tried at three moments, one of them is right whatever the clip's timing is now
    for k, late in enumerate((.02, .10, .18)):
        t0 = 10.0 + 2.6 * k
        s += [(t0, whole), (t0, at(105)), (t0 + .4, him('Heavy')), (t0 + .4 + late, press(IN.DODGE))]
    s += [(17.6, more('a blow slipped', 'dodges'))]
    for k, late in enumerate((.10, .20, .30)):
        t0 = 18.4 + 2.6 * k
        s += [(t0, whole), (t0, stand()), (t0 + .1, at(105)), (t0 + .6, him('Heavy')), (t0 + .6 + late, p.key(GUARD, .8))]
    s += [(26.0, more('a blow beaten aside', 'counters')), (26.2, p.shot('mo_parry')), (27.0, lambda: say(mo().report()))]
    go(s)
