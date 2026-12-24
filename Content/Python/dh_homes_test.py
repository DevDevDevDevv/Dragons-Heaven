"""Play tests of the homes: going in and out, the rooms as they are furnished, arranging them, and what is written down about them.
Never with the person's saved game: dh_play begins with dh.Save 0, and write()/read() use a file of their own.

    import dh_homes_test as t
    t.visit()                   # every home: by the key through the door, a look round, the rules, out again
    t.look('HomeCourt')         # pictures of all rooms of one
    t.arrange()                 # the sheet in her own home: new piece, wrong places, turning, moving, putting by
    t.buy()                     # a home that is not hers yet: the sheet offers it, she buys it, and may arrange it
    t.write(), then t.read()    # moved furniture is there again in the next play
    t.live()                    # sits, sleeps in her own bed"""
import json
import math
import time
import os
import unreal
import dh_play as p
from dh_watch_test import say, press, go, books

V = unreal.Vector
D = {}


def data():
    if not D:
        with open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/homes.json', encoding='utf-8') as f:
            q = json.load(f)
        D['homes'] = {h['id']: h for h in q['homes']}
        D['shells'] = {s['id']: s for s in q['shells']}
    return D


def homes():
    return p.sub(unreal.DHHomesSubsystem)


def sheet():
    return p.sub(unreal.DHFurnishSubsystem)


def store():
    g = unreal.GameplayStatics.get_game_instance(p.world())
    return next(o for o in unreal.ObjectIterator(unreal.DHFurnishings) if o.get_outer() == g)


def check(ok, what):
    say('%s %s' % ('ok' if ok else 'WRONG', what))


def line(home):
    return next((l for l in homes().report().split('\n') if l.startswith(home + ' ')), '')


def frame(home):
    h = data()['homes'][home]
    return unreal.Transform(V(h['at']['x'], h['at']['y'], h['at']['z']), unreal.Rotator(roll=0, pitch=0, yaw=h['yaw']))


def world(home, x, y, z):
    return unreal.MathLibrary.transform_location(frame(home), V(x, y, z))


def local():
    """where her feet are in the frame of a home"""
    a = p.me()
    return a.get_actor_location() - V(0, 0, a.capsule_component.get_scaled_capsule_half_height())


def put(home, inside):
    return lambda: check(homes().test_go(home, inside), '%s: she stands %s' % (home, 'inside' if inside else 'before the door'))


def stand(home, x, y, yaw, pitch=-6):
    """in a room, looking some way, in the frame of the home"""
    def f():
        s = data()['shells'][data()['homes'][home]['shell']]
        a = p.me()
        a.set_actor_location(world(home, x, y, s['rooms'][0]['floor'] + 4) + V(0, 0, a.capsule_component.get_scaled_capsule_half_height()), False, True)
        w = data()['homes'][home]['yaw'] + yaw
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=w), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=w))
    return f


def door_yaw(home):
    return data()['homes'][home]['yaw'] + 90


def swung(home):
    q = line(home)
    return float(q.split('door ')[1].split()[0].rstrip(',')) if 'door ' in q else -1.


def visit(only=None, pics=True):
    """before the door, F, walk in, look, walk out"""
    s, t = [], 3.0
    for h in (only or list(data()['homes'])):
        many = len(data()['shells'][data()['homes'][h]['shell']]['pieces'])

        def opened(h=h):
            check(swung(h) > .95, 'the door is open: ' + line(h))

        def inside(h=h):
            check(str(homes().inside()) == h, 'inside: %s' % homes().inside())

        def full(h=h, many=many):
            q = line(h)
            check('%d pieces up, 0 to come' % many in q, '%d pieces wanted: %s' % (many, q))

        def rules(h=h):
            r = homes().test_rules(h)
            check('WRONG' not in r and r.split(' ')[1] == r.split(' ')[3], r)

        def outside(h=h):
            check(str(homes().inside()) == 'None', 'outside again: %s' % homes().inside())
        s += [(t, put(h, False)), (t + 3.0, p.shot('home_%s_door' % h)), (t + 3.4, press('F')), (t + 4.6, opened), (t + 4.7, p.shot('home_%s_open' % h)), (t + 4.8, p.key('W', 1.5)),
              (t + 7.2, inside), (t + 7.3, full), (t + 7.4, rules), (t + 7.6, p.shot('home_%s_in' % h)), (t + 8.0, p.look(by=180)), (t + 8.6, p.key('W', 2.2)), (t + 11.4, outside)]
        t += 11.8
    go([q for q in s if pics or 'shot' not in getattr(q[1], '__qualname__', '')])


def look(home, high=0):
    """all rooms of one home, from four sides each"""
    sh = data()['shells'][data()['homes'][home]['shell']]
    s, t = [(3.0, put(home, True))], 6.0
    for i, r in enumerate(sh['rooms']):
        x, y = r['at']['x'], r['at']['y']
        u, v = (r['round'] * .55,) * 2 if r['round'] else (r['half']['x'] * .75, r['half']['y'] * .75)
        for j, (a, b) in enumerate(((-1, -1), (1, 1))):
            yaw = math.degrees(math.atan2(-b * v, -a * u))
            s += [(t, stand(home, x + a * u, y + b * v, yaw)), (t + 1.2, p.shot('room_%s_%d%d' % (home, i, j)))]
            t += 1.8
    go(s)


def spots(home, piece, yaws=(0, 90, 180, 270), step=40, most=0):
    """free places for a piece, found by the rules themselves; with most it stops at so many, which is much quicker"""
    s = data()['shells'][data()['homes'][home]['shell']]
    out = []
    for r in s['rooms']:
        u = r['round'] or r['half']['x']
        v = r['round'] or r['half']['y']
        for i in range(int(-u), int(u), step):
            for j in range(int(-v), int(v), step):
                q = V(r['at']['x'] + i, r['at']['y'] + j, r['floor'])
                for w in yaws:
                    if not str(homes().test_why_not(home, piece, q, w)):
                        out.append((q, w))
                        if most and len(out) >= most:
                            return out
                        break
    return out


def arrange(home='HomeGate', piece='FurChair', pics=True):
    N = {}
    shell = data()['shells'][data()['homes'][home]['shell']]
    door, fl = shell['door'], shell['rooms'][0]['floor']
    before = lambda: int(line(home).split(' pieces up')[0].split()[-1])

    def rich():
        books()[0].earn(3000, 0)
        check(store().buy(piece, 2), 'two %s bought' % piece)
        N['n'], N['free'] = before(), store().free(piece)

    def opened():
        check(sheet().is_up(), 'the sheet is open: ' + sheet().report())

    def new():
        check(sheet().take_new(piece), 'a new one in hand: ' + sheet().report())

    def wrong():
        for what, at, yaw in (('before the door', V(door['x'] + shell['doorSize']['x'] / 2, door['y'] + 90, fl), 0), ('in the wall', V(0, -(shell['rooms'][0]['round'] or 600) - 20, fl), 0),
                              ('outside', V(2500, 0, fl), 0), ('in the air', V(0, 60, fl + 120), 0)):
            why = str(sheet().test_at(at, yaw))
            check(why != '', '%s: "%s"' % (what, why))
            check(not sheet().put_down(), 'and it is not set down %s' % what)
        q = shell['pieces'][0 if shell['pieces'][0]['id'] != 'FurRugLong' else 1]
        why = str(sheet().test_at(V(q['at']['x'], q['at']['y'], fl), 0))
        check(why != '', 'in the %s: "%s"' % (q['id'], why))

    def right():
        N['spots'] = spots(home, piece)
        check(len(N['spots']) > 3, '%d free places for it' % len(N['spots']))
        q, w = N['spots'][len(N['spots']) // 2]
        why = str(sheet().test_at(q, w))
        check(why == '', 'at %s: "%s"' % (q, why))
        N['at'] = q

    def down():
        check(sheet().put_down(), 'set down: ' + sheet().report())
        check(store().free(piece) == N['free'] - 1, 'one less put by: %d' % store().free(piece))

    def stands():
        check(before() == N['n'] + 1, 'one piece more: ' + line(home))

    def pick():
        check(sheet().test_pick(N['at']), 'taken up again: ' + sheet().report())
        sheet().rotate(3)
        far = max(N['spots'], key=lambda s: (s[0] - N['at']).length())
        why = str(sheet().test_at(far[0], far[1]))
        check(why == '' and sheet().put_down(), 'moved to %s turned %d: %s' % (far[0], far[1], sheet().report()))
        N['at'] = far[0]

    def by():
        check(sheet().test_pick(N['at']) and sheet().put_by(), 'put by: ' + sheet().report())
        check(store().free(piece) == N['free'], 'both put by again: %d' % store().free(piece))

    def one_that_came():
        """a piece the home came with goes to what is put by, and what stood on it does not hang in the air"""
        q = next(q for q in shell['pieces'] if q['id'] in ('FurNightstand', 'FurCabinet'))
        n, had = before(), store().free(q['id'])
        check(sheet().test_pick(V(q['at']['x'], q['at']['y'], q['at']['z'])), 'the %s that was here: %s' % (q['id'], sheet().report()))
        check(sheet().put_by(), 'put by with what stood on it: %d pieces of %d' % (before(), n))
        check(store().free(q['id']) == had + 1, 'and it is hers: %d' % store().free(q['id']))

    def grid():
        on = sheet().has_grid()
        sheet().set_grid(not on)
        check(sheet().has_grid() != on, 'the grid can be switched')
        sheet().set_grid(on)

    def shut():
        check(not sheet().is_up(), 'the sheet is shut: ' + sheet().report())
        check(isinstance(p.me(), unreal.DHAvocet) and not p.me().get_editor_property('hidden'), 'and she stands in the room again')
    s = [(3.0, put(home, True)), (6.0, rich), (6.4, press('B')), (7.6, opened), (7.8, p.shot('fit_open')), (8.2, new), (8.4, wrong), (9.2, p.shot('fit_wrong')), (9.6, right), (10.2, p.shot('fit_right')),
         (10.6, down), (11.0, stands), (11.2, p.shot('fit_down')), (11.6, pick), (12.0, p.shot('fit_moved')), (12.4, stands), (12.6, by), (13.4, one_that_came), (13.8, grid), (14.0, p.shot('fit_end')),
         (14.4, press('Escape')), (15.6, shut), (16.0, lambda: say(homes().test_rules(home)))]
    go(s)


def buy(home='HomeBazaar'):
    price = data()['homes'][home]['price']

    def poor():
        books()[0].pay(books()[0].get_marks())
        check(not store().owns_home(home), 'not hers yet: ' + line(home))

    def opened():
        check(sheet().is_up(), 'the sheet offers it: ' + sheet().report())

    def cannot():
        check(not store().buy_home(home), 'no money, no house: "%s"' % store().why_not_buy_home(home))

    def buys():
        books()[0].earn(price, 0)
        check(store().buy_home(home) and store().owns_home(home), 'bought for %d' % price)

    def hers():
        check('hers' in line(home), line(home))
        books()[0].earn(500, 0)
        check(store().buy('FurChair', 1) and sheet().is_up() and sheet().take_new('FurChair'), 'and may be arranged at once: ' + sheet().report())
        sheet().let_go()
    go([(3.0, put(home, True)), (6.0, poor), (6.4, press('B')), (7.6, opened), (7.8, p.shot('buy_home')), (8.2, cannot), (8.4, buys), (9.4, hers), (9.8, p.shot('buy_home_done')), (10.4, press('Escape')), (11.4, lambda: say(line(home)))])


def _saved(steps):
    """a saved game in a file of its own; the name of hers goes back as soon as play has begun"""
    unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DHTestRooms')
    was = p.begin
    p.begin = lambda: was(save=True)
    try:
        go([(1.0, lambda: unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DragonsHeaven'))] + steps)
    finally:
        p.begin = was


KEPT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Homes/kept.json'


def write(home='HomeGate', piece='FurStool'):
    f = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'SaveGames/DHTestRooms.sav'
    os.path.isfile(f) and os.remove(f)

    def lay():
        books()[0].earn(3000, 0)
        check(store().buy(piece, 1) and sheet().take_new(piece), 'one %s in hand' % piece)
        q, w = spots(home, piece)[3]
        check(str(sheet().test_at(q, w)) == '' and sheet().put_down(), 'set down at %s' % q)
        gone = next(q for q in data()['shells'][data()['homes'][home]['shell']]['pieces'] if q['id'] == 'FurPouf')
        check(sheet().test_pick(V(gone['at']['x'], gone['at']['y'], gone['at']['z'])) and sheet().put_by(), 'the pouf is put by')
        json.dump([q.x, q.y, q.z, int(line(home).split(' pieces up')[0].split()[-1])], open(KEPT, 'w'))
    _saved([(3.0, put(home, True)), (6.0, press('B')), (7.4, lay), (8.4, press('Escape')), (10.0, lambda: say(line(home))), (13.0, lambda: check(os.path.isfile(f), 'written down'))])


def read(home='HomeGate', piece='FurStool'):
    def there():
        x, y, z, n = json.load(open(KEPT))
        check('%d pieces up, 0 to come' % n in line(home), '%d pieces wanted: %s' % (n, line(home)))
        q = world(home, x, y, z)
        near = [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFurniture) if (a.get_actor_location() - q).length() < 8]
        check(len(near) == 1, 'the stool stands where it was put: %d' % len(near))
        check(store().free('FurPouf') == 1 and store().free(piece) == 0, 'the pouf is still put by, the stool is not')
    _saved([(3.0, put(home, True)), (7.0, there), (7.2, p.shot('home_kept'))])


def live(home='HomeGate'):
    """what a home is for: a chair, and a bed of her own"""
    sh = data()['shells'][data()['homes'][home]['shell']]
    rest = lambda: p.me().rest
    sofa = next(q for q in sh['pieces'] if q['id'] == 'FurSofa')
    bed = next(q for q in sh['pieces'] if q['id'].startswith('FurBed'))
    sky = lambda: p.sub(unreal.DHSkySubsystem)

    def before(q, far):
        a = math.radians(q['yaw'] - 90)
        return stand(home, q['at']['x'] + math.cos(a) * far, q['at']['y'] + math.sin(a) * far, q['yaw'] + 90, -18)
    s = [(3.0, put(home, True)), (6.0, before(sofa, 95)), (6.6, press('F')), (10.4, lambda: check(rest().is_settled(), 'on her sofa: ' + rest().report())), (10.6, p.shot('live_sofa')), (11.0, press('F')),
         (13.4, lambda: check(not rest().is_resting(), 'up again')), (13.6, lambda: sky().set_hour(21.5)), (14.0, before(bed, 165)), (14.6, press('F')), (18.6, p.shot('live_sheet')), (19.4, press('Enter')),
         (22.8, lambda: check(rest().is_lying(), 'in her own bed: ' + rest().report())), (23.0, p.shot('live_bed')), (29.4, p.shot('live_city')), (40.4, p.shot('live_morning')), (40.6, lambda: check(abs(sky().get_hour() - 6.75) < .2, 'slept until %.2f' % sky().get_hour())),
         (43.4, press('F')), (46.0, lambda: check(not rest().is_resting() and str(homes().inside()) == home, 'up in the morning, in %s' % homes().inside()))]
    go(s)


# ---- the rules of a place in every home, whoever owns it
def _hit(home, a, b):
    """where a line between two places of the home meets its walls, in the home's own numbers"""
    f = frame(home)
    t = lambda q: unreal.MathLibrary.transform_location(f, q)
    h = unreal.SystemLibrary.line_trace_single(p.world(), t(a), t(b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p.me()], unreal.DrawDebugTrace.NONE, True)
    return unreal.MathLibrary.inverse_transform_location(f, h.to_tuple()[4]) if h else None


def _rules(home):
    sh = data()['shells'][data()['homes'][home]['shell']]
    why = lambda piece, q, w=0: str(homes().test_why_not(home, piece, q, w))
    say(homes().test_rules(home))
    d, fl = sh['door'], sh['rooms'][0]['floor']
    n = why('FurChair', V(d['x'] + sh['doorSize']['x'] / 2, d['y'] + 90, fl))
    check(n != '', '%s, a chair in the way in: "%s"' % (home, n))
    n = why('FurChair', V(3000, 0, fl))
    check(n != '', '%s, a chair in the street: "%s"' % (home, n))
    bad = 0
    for q in sh['pieces']:
        if q['id'].startswith('FurRug') or abs(q['at']['z'] - fl) > 5:
            continue
        bad += why('FurCrate', V(q['at']['x'], q['at']['y'], fl)) == ''
    check(bad == 0, '%s, a crate inside what stands there: allowed %d times' % (home, bad))
    r = sh['rooms'][0]
    n = why('FurChair', V(r['at']['x'], r['at']['y'], fl + 130))
    check(n != '', '%s, a chair in the air: "%s"' % (home, n))
    for piece in ('FurChair', 'FurTableRound', 'FurBedWide', 'FurRugSmall'):
        k = len(spots(home, piece, step=90, most=3))
        check(k > 0 or piece == 'FurBedWide', '%s, room for %s: %s' % (home, piece, 'yes' if k else 'no'))
    wall, up, seen = 0, 0, 0
    for r in sh['rooms']:
        c = V(r['at']['x'], r['at']['y'], r['floor'] + 175)
        for i in range(24):
            a = math.radians(i * 15 + 4)
            q = _hit(home, c, c + V(math.cos(a), math.sin(a), 0) * 1500)
            if q is None:
                continue
            seen += 1
            wall += any(why('FurClock', q, math.degrees(a) - 90 + t) == '' for t in (0, -30, 30, -15, 15)) or any(why('FurLampWall', q, w) == '' for w in (0, 90, 180, 270))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                b = V(r['at']['x'] + i * 90, r['at']['y'] + j * 90, r['floor'] + 120)
                q = _hit(home, b, b + V(0, 0, 900))
                up += q is not None and why('FurLampHang', q) == ''
    check(wall > 0, '%s, a clock or a lamp finds %d places on the walls of %d looked at' % (home, wall, seen))
    check(up > 0, '%s, a lantern finds %d places under the ceiling' % (home, up))


def cost(home='HomeGate', many=120):
    """how long one question to the rules takes, which the furnishing mode asks in every frame"""
    def f():
        r = data()['shells'][data()['homes'][home]['shell']]['rooms'][0]
        h = homes()
        for piece in ('FurChair', 'FurTableRound', 'FurClock'):
            t, free = time.perf_counter(), 0
            for i in range(many):
                a = i * 2.4
                q = V(r['at']['x'] + math.cos(a) * 20 * (i % 14), r['at']['y'] + math.sin(a) * 20 * (i % 14), r['floor'])
                free += str(h.test_why_not(home, piece, q, 0)) == ''
            ms = (time.perf_counter() - t) * 1000 / many
            check(ms < 1.0, '%s: one question takes %.2f ms, %d of %d places are free' % (piece, ms, free, many))
    go([(3.0, put(home, True)), (8.0, f)])


def rules_all():
    s, t = [], 3.0
    for home in data()['homes']:
        s += [(t, put(home, True)), (t + 5.0, lambda home=home: _rules(home)), (t + 5.6, p.shot('rules_' + home))]
        t += 6.4
    go(s)
