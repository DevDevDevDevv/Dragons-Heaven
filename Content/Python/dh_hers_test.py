"""What SHE achieves in a fight against many: blows begun, blows that landed, damage done, men down, and where her time goes.

    import dh_hers_test as t
    t.blades6()  t.blades8()  t.mixed8()  t.mixed12()  t.mixed16()
Everybody has his real health; she has very much, and what it costs her is counted. She is played like somebody who knows the keys: the nearest man
is attacked, a blow that comes is dodged now and then, holds and heavy blows are mixed in, a full strip is spent.
Pictures: Saved/Pics/hers_<kind><n>_<k>.png"""
import collections
import math
import unreal
import dh_play as p
import dh_fight_test as f
import dh_many_test as many
from dh_hold_test import IN, part, state
from dh_watch_test import say, go
from dh_interact_test import check

BIG = 100000.
KEYS = (IN.LIGHT, IN.LIGHT, IN.LIGHT, IN.HEAVY, IN.LIGHT, IN.LIGHT, IN.GRAB)
C = {}


def alive(m):
    try:
        return m.vitals.is_alive()
    except Exception:
        return False


def left(m):
    try:
        return max(m.vitals.get_fraction(), 0.) * m.vitals.max_health if m.vitals.is_alive() else 0.
    except Exception:
        return 0.


def tick(dt):
    if not C.get('on') or not p.world() or not p.me():
        return
    C['t'] += dt
    me, F = p.me(), f.fighter()
    C['time'][state(me)] += dt
    v = part(me, unreal.DHVitalsComponent)
    n = v.get_fraction() * v.max_health
    C['cost'] += max(C['has'] - n, 0.) if n < C['has'] and v.max_health == BIG else 0.
    if v.max_health != BIG:                                                   # a level gained sets her health anew
        v.set_max_health(BIG, True)
        n = BIG
    C['has'] = n
    b = str(F.get_blow())
    if C.get('close') and C['men'] and alive(C['men'][0]):
        q = C['men'][0]
        g = lambda: (q.get_actor_location() - me.get_actor_location()).length()
        if b != C['blow'] and b != 'None':
            C['begin'] = (C['t'], b, g(), g(), 0., left(q))
        if C.get('begin') and C['begin'][1] == b:
            a = C['begin']
            C['begin'] = a[:3] + (min(a[3], g()), max(a[4], q.get_velocity().length()), a[5])
        elif C.get('begin'):
            a = C.pop('begin')
            say('   %.1f %s: he was %.0f cm away, nearest %.0f, moved at up to %.0f cm/s, lost %.0f, is %s' % (a[0], a[1], a[2], a[3], a[4], a[5] - left(q), state(q)))
    if b != C['blow'] and b != 'None':
        C['begun'][b] += 1
    C['blow'] = b
    for i, m in enumerate(C['men']):
        n = left(m)
        if n < C['left'][i] - .01:
            C['hits'] += 1
            C['dealt'] += C['left'][i] - n
            if n <= 0:
                C['fell'].append(round(C['t'], 1))
                C['who'].append('%s %.0f' % (C['units'][i], C['t']))
        C['left'][i] = n
    men = [m for m in C['men'] if alive(m)]
    if not men:
        C['on'] = False
        return
    at = me.get_actor_location()
    m = min(men, key=lambda q: (q.get_actor_location() - at).length() + (0 if q is C['at'] else 60))
    C['at'] = m
    to = m.get_actor_location() - at
    C['far'] += dt if to.length() > 260 else 0
    p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
    if to.length() > 230:
        me.add_movement_input(to.normal(), 1.0, True)
        if to.length() > 420:
            return
    if C['t'] - C['hit'] < .3:
        return
    C['hit'] = C['t']
    comes = any((q.get_actor_location() - at).length() < 220 and part(q, unreal.DHFightComponent).is_winding() for q in men)
    C['n'] += 1
    full = p.sub(unreal.DHMomentumSubsystem).get_amount() >= 1.
    k = IN.HEAVY if full else IN.DODGE if comes and C['n'] % 3 == 0 else KEYS[C['n'] % len(KEYS)]
    C['keys'][str(k).split('.')[-1].split(':')[0]] += 1
    F.press(k)


def bout(kind, n, secs=50, close=False):
    hers = lambda: part(p.me(), unreal.DHVitalsComponent)

    def lay():
        many.gone()
        many.KIND.update({k: (lambda n, u=u: [u] * n) for k, u in ALONE.items()})
        many.KIND.setdefault('elites', ELITES)          # the other module is read anew before each run
        many.lay(kind, n)()
        for m in many.G['men']:
            m.vitals.set_max_health(REAL.get(str(m.unit), 90), True)
        hers().set_max_health(BIG, True)
        men = list(many.G['men'])
        C.pop('begin', None)
        C.update(close=close, men=men, left=[left(m) for m in men], t=0., on=True, hit=0., n=0, at=None, far=0., blow='', hits=0, dealt=0., cost=0., has=BIG, fell=[], who=[], units=[str(m.unit) for m in men], time=collections.Counter(), begun=collections.Counter(), keys=collections.Counter())

    def tell():
        C['on'] = False
        t, T = max(C['t'], .1), sum(C['time'].values()) or 1
        cost = C['cost']
        blows = sum(v for k, v in C['begun'].items())
        say('HERS %s %d: %.0f s, %d of %d down at %s; %d keys %s; %d moves begun, %d hits, %.0f damage (%.1f a second); it cost her %.1f a second' % (
            kind, n, t, len(C['fell']), len(C['men']), C['fell'], C['n'], dict(C['keys']), blows, C['hits'], C['dealt'], C['dealt'] / t, cost / t))
        say('   her time: ' + ', '.join('%s %.0f %%' % (k, 100 * v / T) for k, v in C['time'].most_common()) + '; nobody within reach %.0f %%' % (100 * C['far'] / t))
        say('   down: %s' % ', '.join(C['who']))
        say('   begun: %s' % dict(C['begun'].most_common()))
        check(len(C['fell']) >= min(3, n), '%s %d: she brings men down, %d in %.0f s' % (kind, n, len(C['fell']), t))
    hook = []
    s = [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11')), (4, lay), (4.1, lambda: hook.append(unreal.register_slate_post_tick_callback(tick)))]
    s += [(4.1 + secs * a, p.shot('hers_%s%d_%d_' % (kind, n, k))) for k, a in enumerate((.15, .4, .7))]
    go(s + [(4.1 + secs, tell), (4.4 + secs, lambda: unreal.unregister_slate_post_tick_callback(hook.pop())), (4.5 + secs, many.gone), (4.6 + secs, lambda: hers().set_max_health(100., True)), (5 + secs, p.note('end'))])


import json
import os
REAL = {v['id']: v.get('health', 90) for v in json.load(open(os.path.join(unreal.Paths.project_content_dir(), 'DragonsHeaven/Data/factions.json'), encoding='utf-8'))['units']}


def blades6():
    bout('blades', 6)
def blades8():
    bout('blades', 8)
# two of the Emperor's guards and a sergeant among ordinary men: she needs longer for them, and they do not stand for ever
ELITES = lambda n: [('Guard', 'Trooper', 'Sergeant', 'TrooperShot', 'Guard', 'Trooper', 'Officer', 'Trooper')[i % 8] for i in range(n)]


ALONE = {'trooper': 'Trooper', 'guard': 'Guard', 'raider': 'Raider'}


def alone():
    bout('trooper', 1, 20, True)
def alone_guard():
    bout('guard', 1, 20, True)
def elites5():
    bout('elites', 5, 60)
def mixed8():
    bout('mixed', 8)
def mixed12():
    bout('mixed', 12)
def mixed16():
    bout('mixed', 16)


for _t in (alone, alone_guard, elites5, blades6, blades8, mixed8, mixed12, mixed16):
    _t.long = 150
