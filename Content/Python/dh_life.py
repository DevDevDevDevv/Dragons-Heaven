"""What a fight would do to a player with a hundred points of health, while the one in the test cannot be hurt; and how many of the shots at her find her.

    import dh_life as l
    l.begin()        # from now on, in every picture
    l.tell('hall')   # what it was since begin() or the last tell(): hits, shots, health a second, how often she would have fallen
    l.end()
She must stand with a.safe() (a million points), and the shots counted are those of everybody with a gun within 60 m of her."""
import unreal
import dh_play as p
from dh_watch_test import say

L = {}
FULL, BACK, WAIT = 100.0, 9.0, 5.0


def _new():
    L.update(t=0.0, lost=0.0, hits=0, shots=0, life=FULL, since=99.0, falls=[], far=0.0, low=FULL)


def _tick(dt):
    me = p.me() if p.world() else None
    if not me:
        return
    v = me.get_component_by_class(unreal.DHVitalsComponent)
    if not v:
        return
    L['t'] += dt
    L['since'] += dt
    now = v.get_editor_property('health')
    if (L.get('h') or 0) > 5000 and v.get_editor_property('max_health') < 5000:
        v.set_max_health(1000000.0, True)          # a level gained has set her health anew: that is no blow
        now = 1000000.0
        L['h'] = None
        L['shown'] = FULL
    was, L['h'] = (L.get('h') or now), now
    down = was - now
    if down > 300:
        near = sorted((round((m.get_actor_location() - me.get_actor_location()).length() / 100), str(m.unit)) for m in L.get('men', []) if m)[:3]
        say('WRONG LIFE: %.0f taken from her at once, near her %s' % (down, near))
    if 0.05 < down < 5000:
        L['hits'] += 1
        L['lost'] += down
        L['life'] -= down
        L['since'] = 0.0
        L['low'] = min(L['low'], L['life'])
        if L['life'] <= 0:
            L['falls'].append(L['t'])
            L['life'] = FULL
    elif L['since'] > WAIT:
        L['life'] = min(FULL, L['life'] + BACK * dt)
    # the enemies go by how full her health is: so it looks as full to them as that of the player who is imagined here
    if now > 5000 and abs(L.get('shown', FULL) - L['life']) > 1:
        L['shown'] = L['life']
        v.set_max_health(now * FULL / max(L['life'], 1.0), False)
    at = me.get_actor_location()
    L['wait'] = L.get('wait', 0) - dt
    if L['wait'] <= 0:
        L['wait'] = .5
        L['men'] = [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m and m.vitals.is_alive() and (m.get_actor_location() - at).length() < 6000]
    for m in L.get('men', []):
        try:
            n, k = m.gun.get_loaded(), m.get_name()
        except Exception:
            continue
        old = L['guns'].get(k, n)
        L['guns'][k] = n
        if n < old:
            L['shots'] += old - n
            L['far'] += (old - n) * (m.get_actor_location() - at).length() / 100.0


def begin():
    end()
    L.clear()
    L['guns'] = {}
    _new()
    L['hook'] = unreal.register_slate_post_tick_callback(_tick)


def tell(what, tally=True):
    s, h, t = L['shots'], L['hits'], max(L['t'], .01)
    say('LIFE %s: %.0f s, %d shots from %.0f m on average, %d hits (%.0f %%), %.1f health a second, lowest %.0f, fallen %d times%s' % (
        what, t, s, L['far'] / max(s, 1), h, 100.0 * h / max(s, 1), L['lost'] / t, L['low'], len(L['falls']), ' at ' + ', '.join('%.0f' % f for f in L['falls'][:8]) if L['falls'] else ''))
    try:
        k = str(p.sub(unreal.DHCombatDirector).tally()).split('|') if tally else None
        if k:
            say('   of these %s blows and %s shots, %s from where she does not look' % (k[0], k[1], k[5]))
    except Exception as e:
        say('   no tally: %s' % e)
    r = dict(shots=s, hits=h, share=h / max(s, 1), rate=L['lost'] / t, falls=len(L['falls']))
    keep = L['guns']
    _new()
    L['guns'] = keep
    return r


def end():
    if L.get('hook'):
        unreal.unregister_slate_post_tick_callback(L['hook'])
        L['hook'] = None
