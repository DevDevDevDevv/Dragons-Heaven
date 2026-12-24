"""Play tests of the map of a place with several floors (DHDeckMap, SDHDeckMap), without the place itself: the player is only said to stand in it.
Never with the person's saved game: dh_play begins with dh.Save 0. Pictures: Saved/Screenshots/WindowsEditor (dm_*).

    import dh_deckmap_test as t;  t.plan()    t.look()    t.escape()"""
import json
import unreal
import dh_play as p
from dh_watch_test import say, press, go
from dh_loot_test import judge, loot


def deck():
    return p.sub(unreal.DHDeckMap)


def sheet():
    return p.sub(unreal.DHMapSubsystem)


def ship():
    return json.load(open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/airship.json', encoding='utf8'))


def inside(r):
    """a point that is surely in the room: the middle of it, or of what is left of it beside its cut corners"""
    x0, y0, x1, y1 = r['box']
    o = r.get('outline') or [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]

    def holds(x, y):
        c = False
        for i in range(len(o)):
            (ax, ay), (bx, by) = o[i], o[i - 1]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                c = not c
        return c
    for u, v in ((.5, .5), (.25, .5), (.75, .5), (.5, .25), (.5, .75), (.25, .25), (.75, .75), (.25, .75), (.75, .25)):
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
        if holds(x, y):
            return unreal.Vector(x, y, r['z'])
    return unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, r['z'])


def unlock(*locks):
    return lambda: [p.sub(unreal.DHLockSubsystem).set_open(k, True) for k in locks]


def stand(room, yaw=0.):
    return lambda: deck().test_at('airship', inside(next(r for r in ship()['rooms'] if r['id'] == room)), yaw)


def saw(*rooms):
    return lambda: [deck().test_seen(r) for r in rooms]


def empty(*rooms):
    """opens every chest of these rooms, far away from here"""
    def f():
        for i, c in enumerate(q for q in ship()['chests'] if q['room'] in rooms):
            loot().test_chest(c['id'], c['table'], p.me().get_actor_location() + unreal.Vector(6000 + 200 * i, 0, 0), 0, 'None')
            loot().open(c['id'])
    return f


def show(view, d=0, turn=-28.):
    return lambda: sheet().show_deck(view, d, turn)


def told(what=''):
    return lambda: say('%s %s' % (what, deck().report()))


BAD, OK = None, None


def begin():
    global BAD, OK
    BAD, OK = judge()
    deck().test_at('airship', unreal.Vector(74, 10, 5), 0.)
    deck().forget()


def expect(what, *words):
    return lambda: OK(what, [w for w in words if w not in deck().report()], [])


def over(name):
    return lambda: (deck().test_at('None', unreal.Vector(), 0.), say('%s %s' % (name, 'ALL GOOD' if not BAD else 'WRONG: %s' % BAD)))


def plan():
    """every room is found where the plan has it, and only she herself uncovers it"""
    s, t = [(2.6, begin), (3.4, expect('in the hold, on the first floor', 'on 1, deck 1, room hold')), (3.5, told()),
            (3.6, lambda: OK('only the hold is entered', 'entered 1 done 0' in deck().report() or 'entered 0 done 1' in deck().report(), True)),
            (3.7, lambda: OK('there is more than that', 'unknown 0' in deck().report(), False))], 3.8
    for i, r in enumerate(ship()['rooms']):
        s += [(t, stand(r['id'])), (t + .1, expect(r['id'], 'room %s,' % r['id']))]
        t += .16
    s += [(t + .6, told('all rooms:')), (t + .7, expect('nothing is hidden any more', 'unknown 0 seen 0')), (t + .8, over('PLAN'))]
    go(s)


def look():
    """as it grows: nothing but the hold, then half the ship, one deck, the whole, turned; then the sheet closes by itself and N shows the desert"""
    go([(2.6, begin), (3.6, p.shot('dm_small_first')), (4.0, press('N')), (5.6, show(1)), (7.0, p.shot('dm_first')), (7.4, show(0)), (8.8, p.shot('dm_first_deck')),
        (9.0, saw('cargo', 'supply', 'vehicles', 'checkpoint', 'gangway', 'workshop', 'mess', 'galley', 'kit', 'crewhall', 'barracksP', 'gangcrew', 'sickbay', 'gangworks', 'trophy', 'laboratory', 'engine', 'enginecontrol', 'library', 'smoking', 'portraits', 'promenade', 'inner', 'v.hold', 'v.galley')),
        (9.1, empty('supply', 'mess', 'kit', 'gangway', 'library')), (9.2, stand('trophy', -60.)), (9.4, show(1, 4)), (11.4, p.shot('dm_whole')), (11.6, show(1, 1, 24.)), (13.2, p.shot('dm_whole_turned')),
        (13.4, show(0, 1)), (15.0, p.shot('dm_deck1')), (15.2, show(0, 3)), (16.8, p.shot('dm_deck3')), (17.0, show(0, 5)), (18.6, p.shot('dm_deck5')), (18.8, told()),
        (19.0, lambda: deck().test_at('None', unreal.Vector(), 0.)), (20.0, lambda: OK('the sheet has closed by itself', sheet().show_deck(1, 0, 0.), False)), (20.4, press('N')), (22.2, p.shot('dm_desert')), (22.6, press('N')),
        (23.0, over('LOOK'))])


def escape():
    """what the mission wants: the archive only once she has found it, and the way to the roof when the ship comes down"""
    go([(2.6, begin), (2.8, lambda: deck().test_story('Climb')), (3.4, expect('the archive is not marked yet', 'goal - ')), (3.5, saw('anteroom')), (4.1, expect('its door has been found: it is marked', 'goal archive')), (4.2, told()),
        (4.3, saw('research', 'gangofficers', 'archive', 'inner', 'towerfoot', 'gallery', 'gangcommand', 'chart', 'cabin', 'pantry', 'garden')), (4.4, stand('archive')), (4.6, lambda: deck().test_story('Escape')), (5.4, expect('the roof is the goal', 'goal roof')), (5.5, told()),
        (5.6, p.shot('dm_small_escape')), (6.0, press('N')), (7.0, show(1, 6)), (9.0, p.shot('dm_escape')), (9.2, show(0, 5)), (10.8, p.shot('dm_escape_deck')),
        # the hatch over the archive is open now: a way that can be walked is drawn, and it goes on being drawn from the next floor
        (11.0, unlock('ship.hatch')), (11.8, lambda: OK('there is a way to the roof', 'way 0' in deck().report(), False)), (11.9, told()), (12.0, show(1, 6)), (13.8, p.shot('dm_escape_way')),
        (14.0, stand('towerfoot')), (14.8, lambda: OK('and from the foot of the tower too', 'way 0' in deck().report(), False)), (14.9, told()), (15.0, press('N')), (16.0, p.shot('dm_small_way')), (16.6, over('ESCAPE'))])


def aboard():
    """on the ship itself, as far as it stands: the map must say the room the plan has there, and turn with the ship. Needs a ship in the world"""
    global BAD, OK
    BAD, OK = judge()
    H = {}

    def find():
        a = unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHAirship)
        H['ship'] = a
        OK('there is a ship', bool(a), True)
        if a:
            deck().begin('airship', a.get_editor_property('root_component'))
            deck().forget()

    def put(r):
        def f():
            if H.get('ship'):
                q = inside(r)
                p.me().set_actor_location(H['ship'].get_actor_transform().transform_position(unreal.Vector(q.x * 100, q.y * 100, q.z * 100 + 120)), False, True)
        return f
    s, t = [(2.6, find)], 4.0
    for r in [q for q in ship()['rooms'] if q['id'] in ('hold', 'engine', 'mess', 'crewhall', 'trophy', 'archive', 'garden', 'command', 'roof')]:
        s += [(t, put(r)), (t + 1.2, lambda r=r: OK(r['id'], 'room %s,' % r['id'] in deck().report() and 'on 1' in deck().report(), True)), (t + 1.3, p.shot('dm_on_' + r['id']))]
        t += 2.0
    go(s + [(t, press('N')), (t + 2.5, p.shot('dm_on_map')), (t + 3, press('N')), (t + 4, over('ABOARD'))])


def ride(on=True):
    """goes along with somebody else's play tests on the real ship and costs no time of its own: it begins no play and touches nothing.
    Says what the map says whenever the part of the story, the goal or the room changes, and WRONG when she stands in one room of the
    plan and the map shows another. Write it at the top of a list in Saved/Team/turn:  import dh_deckmap_test; dh_deckmap_test.ride()"""
    import re
    import time
    if getattr(p, 'RIDE', None):                                                     # kept there, because this file is loaded anew by every run
        unreal.unregister_slate_post_tick_callback(p.RIDE)
        p.RIDE = None
    if not on:
        return
    R = [(r['id'], r['z'], r.get('outline') or [[r['box'][0], r['box'][1]], [r['box'][2], r['box'][1]], [r['box'][2], r['box'][3]], [r['box'][0], r['box'][3]]]) for r in ship()['rooms']]
    H = dict(next=0., last=None, room=None, since=0., told=set(), seen=0)

    def well_in(o, x, y, clear=.8):
        c = False
        for i in range(len(o)):
            (ax, ay), (bx, by) = o[i], o[i - 1]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                c = not c
            k = max(0., min(1., ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-6)))
            if (ax + k * (bx - ax) - x) ** 2 + (ay + k * (by - ay) - y) ** 2 < clear * clear:
                return False
        return c

    def tick(dt):
        if time.time() < H['next']:
            return
        H['next'] = time.time() + .5
        try:
            w, me = p.world(), p.me()
            if not w or not me:
                H.update(last=None, room=None)
                return
            s = str(deck().report())
            state = str(p.sub(unreal.DHStorySubsystem).state())
            goal = s.split(', way')[0]
            on_, room = 'on 1' in s, (re.search(r'room ([^,]+),', s) or [0, '-'])[1]
            if (state, goal, on_) != H['last']:
                H['last'] = (state, goal, on_)
                say('MAP in %s: %s' % (state, s.split('; decks')[0]))
            a = unreal.GameplayStatics.get_actor_of_class(w, unreal.DHAirship) if on_ else None
            if not a:
                H['room'] = None
                return
            q = a.get_actor_transform().inverse_transform_position(me.get_actor_location())
            x, y, z = q.x / 100, q.y / 100, q.z / 100 - .9
            there = [i for i, f, o in R if -.5 < z - f < .8 and well_in(o, x, y)]
            if len(there) != 1:
                H['room'] = None
            elif there[0] != H['room']:
                H.update(room=there[0], since=time.time())
            elif time.time() - H['since'] > 1.4 and (there[0], room) not in H['told']:       # long enough in it for the map to know
                H['told'].add((there[0], room))
                H['seen'] += there[0] == room
                say('%s MAP in %s: she stands in %s, the map shows %s (%d rooms right so far)' % ('ok   ' if there[0] == room else 'WRONG', state, there[0], room, H['seen']))
        except Exception as e:
            if str(e) not in H['told']:
                H['told'].add(str(e))
                say('MAP, could not look: %s' % str(e)[:200])
    p.RIDE = unreal.register_slate_post_tick_callback(tick)
    print('MAP rides along')
