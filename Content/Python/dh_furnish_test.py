"""Play tests of owning furniture and homes, of the Joiner's House and of the furniture page in the watch. Never with the person's saved game:
dh_play begins with dh.Save 0. Pictures go to Saved/Screenshots/WindowsEditor, words to the log.

    import dh_furnish_test as t;  t.rules()    t.shop()    t.pieces()    t.house()    t.closed()"""
import json
import unreal
import dh_play as p
from dh_watch_test import say, press, go, books
from dh_store_test import mark, stand, check


def room():
    return p.sub(unreal.DHShowroomSubsystem)


def store():
    g = unreal.GameplayStatics.get_game_instance(p.world())
    return next(o for o in unreal.ObjectIterator(unreal.DHFurnishings) if o.get_outer() == g)


def data(n):
    return json.load(open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/%s.json' % n, encoding='utf8'))


def now(what=''):
    return lambda: say('%s: %s | %s' % (what, room().report(), store().report()))


def rules_():
    bad = []

    def ok(what, is_, want):
        say('%s %s: %s' % ('ok   ' if is_ == want else 'WRONG', what, is_))
        if is_ != want:
            bad.append(what)
    me, s = books()[0], store()
    P, H = data('furniture')['pieces'], data('homes')['homes']
    sale = [q for q in P if not q.get('bStart')]
    say('%d pieces, %d for sale, %d homes' % (len(P), len(sale), len(H)))
    ok('what there is not is not sold', s.buy('Nonsense', 1), False)
    ok('and leaves nothing behind', me.count('Nonsense'), 0)
    me.pay(me.get_marks())
    g = max(sale, key=lambda q: q['price'])
    ok('no money, no goods', s.buy(g['id'], 1), False)
    say('why: %s' % s.why_not_buy(g['id'], 1))
    me.earn(g['price'] + 5, 0)
    ok('bought', s.buy(g['id'], 1), True)
    ok('marks left', me.get_marks(), 5)
    ok('put by', s.free(g['id']), 1)
    ok('it lies with her other things', me.count(g['id']), 1)
    ok('put up', s.placed(g['id']), True)
    ok('none left to put up', (s.free(g['id']), s.placed(g['id'])), (0, False))
    ok('what is put up is not sold', s.sell(g['id']), False)
    s.taken_back(g['id'])
    ok('taken back', s.free(g['id']), 1)
    ok('sold', s.sell(g['id']), True)
    ok('for half', me.get_marks(), 5 + g['price'] // 2)
    ok('not twice', s.sell(g['id']), False)
    me.pay(me.get_marks())
    for q in sale:
        me.earn(2 * q['price'], 0)
        if not s.buy(q['id'], 2) or s.free(q['id']) != 2:
            ok('buy two of ' + q['id'], False, True)
    ok('two of everything, and every mark counted', me.get_marks(), 0)
    me.earn(100000, 0)
    c = min(sale, key=lambda q: q['price'])
    ok('as many as there is room for', s.buy(c['id'], 97), True)
    ok('no more than that', s.buy(c['id'], 1), False)
    say('why: %s' % s.why_not_buy(c['id'], 1))
    me.pay(me.get_marks())
    for h in H:
        ok('%s is hers from the start' % h['id'], s.owns_home(h['id']), bool(h.get('bStart')))
    h = next(q for q in H if not q.get('bStart'))
    ok('no money, no house', s.buy_home(h['id']), False)
    me.earn(h['price'] + 1, 0)
    ok('the house bought', (s.buy_home(h['id']), s.owns_home(h['id']), me.get_marks()), (True, True, 1))
    me.earn(h['price'], 0)
    ok('not twice', (s.buy_home(h['id']), me.get_marks()), (False, h['price'] + 1))
    say('RULES %s' % ('ALL GOOD' if not bad else 'WRONG: %s' % bad))


def rules():
    go([(3.0, rules_), (4.0, p.shot('fu_rules'))])


def shop(only=False):
    """to the counter, F, look, turn, buy, sell, the shelves, out; then the page in the watch"""
    M = lambda: books()[0].get_marks()
    H = {}
    s = [(2.4, lambda: books()[0].pay(M())), (2.5, lambda: books()[0].earn(500, 0)), (2.6, stand('furniture_desk')), (5.0, now('at the counter')), (5.2, p.shot('fu_desk')), (5.6, press('F')), (7.4, now('open')),
         (7.5, check('the shop is open and something stands on the step', lambda: room().is_up() and str(room().shown()) != 'None')), (7.6, p.shot('fu_open')),
         (8.0, press('Right')), (8.4, press('Right')), (9.4, p.shot('fu_canopy')), (9.6, press('Left')), (9.8, press('Left')), (10.0, press('Enter')), (11.0, check('bought and paid', lambda: store().free('FurBedLow') == 1 and M() == 410)), (11.2, p.shot('fu_bought')),
         (11.4, press('Enter')), (11.9, check('two of them', lambda: store().free('FurBedLow') == 2 and M() == 320)), (12.0, press('R')), (12.8, check('one sold for half', lambda: store().free('FurBedLow') == 1 and M() == 365)),
         (13.0, press('E')), (13.4, press('E')), (14.6, p.shot('fu_seats')), (14.8, press('X')), (15.0, press('X')), (16.0, p.shot('fu_turned')), (16.2, press('E')), (17.2, p.shot('fu_work')), (17.4, press('E')), (18.4, p.shot('fu_storage')),
         (18.6, press('E')), (18.9, press('E')), (20.0, p.shot('fu_lights')), (20.2, press('E')), (21.4, p.shot('fu_decor')), (21.6, press('E')), (22.6, p.shot('fu_plants')), (22.8, press('E')), (24.0, p.shot('fu_own')),
         (24.2, check('her own shelf shows the bed', lambda: str(room().shown()) == 'FurBedLow')), (24.4, press('Escape')), (25.6, now('out')), (25.7, check('the shop is shut again and the step is empty', lambda: not room().is_up() and str(room().shown()) == 'None')), (25.8, p.shot('fu_out')),
         (26.2, press('I')), (28.0, press('Q')), (28.2, press('One')), (29.0, press('Five')), (30.4, p.shot('fu_watch_home')), (30.6, press('Enter')), (31.0, p.shot('fu_watch_led')), (31.2, press('Down')), (32.2, p.shot('fu_watch_bed')), (32.4, press('I')), (33.8, now('end'))]
    return s if only else go(s)


def pieces(every=1):
    """every piece once on the step, as the shop shows it"""
    P = [q['id'] for q in data('furniture')['pieces'] if not q.get('bStart')][::every]
    s, t = [(2.6, stand('furniture_desk')), (5.0, lambda: say(room().open_shop()))], 7.0
    for i in P:
        s += [(t, lambda i=i: room().show(i)), (t + .9, p.shot('fp_' + i))]
        t += 1.2
    go(s + [(t, press('Escape')), (t + 1, now('end'))])


def house():
    """the building: from the street through the gate to the counter, round about, and how fast it is there"""
    C = {}

    def at(x, y, tx, ty):
        def f():                                                  # city metres; the city's middle is at (1400, 30) m
            z = mark('furniture_desk').get_editor_property('at').z
            p.me().set_actor_location(unreal.Vector(100 * (1400 + x), 100 * (30 + y), z + 160), False, True)
            p.look_at(lambda: unreal.Vector(100 * (1400 + tx), 100 * (30 + ty), z + 260))()
        return f

    def count(name):
        def f():
            C[name] = (p.R['t'], unreal.SystemLibrary.get_frame_count())
        return f

    def told(name):
        return lambda: say('%s: %.1f frames a second' % (name, (unreal.SystemLibrary.get_frame_count() - C[name][1]) / max(p.R['t'] - C[name][0], .01)))
    s = [(2.6, at(-64, 84, -75, 54)), (6.0, p.shot('fh_street')), (6.2, count('street')), (8.2, told('street')), (8.4, at(-70.6, 66.2, -75, 54)), (10.4, p.shot('fh_gate')), (10.6, p.key('W', 2.4)), (13.4, now('walked in')), (13.6, p.shot('fh_in')),
         (13.8, count('inside')), (15.8, told('inside'))]
    t = 16.0
    for i in range(4):
        s += [(t, p.look(by=90)), (t + .9, p.shot('fh_round%d' % i))]
        t += 1.1
    go(s + [(t, stand('furniture_desk')), (t + 2.4, p.shot('fh_desk')), (t + 2.6, now('end'))])


def closed():
    """at night the shop is shut and says when it opens; the gamepad in the open one"""
    s = [(2.4, lambda: p.cmd('dh.DaySpeed 0')), (2.6, lambda: p.cmd('dh.Hour 23.5')), (2.8, stand('furniture_desk')), (6.0, p.shot('fn_desk')), (6.4, press('F')), (8.0, check('the closed shop does not open', lambda: not room().is_up())), (8.2, p.shot('fn_note')),
         (9.0, lambda: p.cmd('dh.Hour 12')), (9.2, lambda: books()[0].earn(1000, 0)), (11.0, press('F')), (13.0, press('Gamepad_RightShoulder')), (13.6, press('Gamepad_DPad_Right')), (14.4, press('Gamepad_FaceButton_Bottom')),
         (15.2, check('the gamepad buys', lambda: books()[0].get_marks() < 1250)), (15.4, press('Gamepad_FaceButton_Right')), (17.0, check('the gamepad leaves', lambda: not room().is_up())), (17.2, lambda: p.cmd('dh.DaySpeed 1'))]
    go(s)
