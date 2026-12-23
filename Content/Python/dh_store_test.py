"""Play tests of the House of Cloth and of the inventory in the watch. Never with the person's saved game: dh_play begins with dh.Save 0.
Pictures go to Saved/Screenshots/WindowsEditor, words to the log.

    import dh_store_test as t;  t.rules()    t.shop()    t.pages()    t.house()"""
import json
import unreal
import dh_play as p
import dh_watch_test as w
from dh_watch_test import say, press, go, books


def shop_():
    return p.sub(unreal.DHBoutiqueSubsystem)


def robe():
    g = unreal.GameplayStatics.get_game_instance(p.world())
    return next(o for o in unreal.ObjectIterator(unreal.DHWardrobe) if o.get_outer() == g)


def book():
    return json.load(open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/clothing.json', encoding='utf8'))


def mark(name):
    return next(m for m in unreal.load_asset('/Game/DragonsHeaven/City/DA_DH_City').get_editor_property('marks') if str(m.get_editor_property('name')) == name)


def stand(name, back=0., side=0.):
    def f():
        m = mark(name)
        r = unreal.Rotator(roll=0, pitch=0, yaw=m.get_editor_property('yaw'))
        at = m.get_editor_property('at') - r.get_forward_vector() * back + r.get_right_vector() * side + unreal.Vector(0, 0, 100)
        p.me().set_actor_location(at, False, True)
        p.me().set_actor_rotation(r, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=r.yaw))
    return f


def now(what=''):
    return lambda: say('%s: %s marks | %s' % (what, books()[0].get_marks(), shop_().report()))


def rules():
    """buying, wearing, taking off, outfits: what is allowed and what is not, with the money counted"""
    bad = []

    def ok(what, is_, want):
        say('%s %s: %s' % ('ok  ' if is_ == want else 'BAD ', what, is_))
        if is_ != want:
            bad.append(what)

    def f():
        me, r, s = books()[0], robe(), shop_()
        B = book()['garments']
        sale = [g for g in B if not g.get('bStart')]
        say('%d garments, %d for sale' % (len(B), len(sale)))
        ok('a thing of hers is not sold', s.buy(B[0]['id'], 0, False), False)
        ok('nor what there is not', s.buy('Nonsense', 0, False), False)
        if not sale:
            return say('nothing is for sale yet')
        me.pay(me.get_marks())
        g = max(sale, key=lambda q: q['marks'])
        ok('no money, no goods', s.buy(g['id'], 0, False), False)
        say('why: %s' % s.why_not_buy(g['id']))
        me.earn(g['marks'] + 5, 0)
        n = min(1, len(g['tints']) - 1)
        ok('bought', s.buy(g['id'], n, False), True)
        ok('marks left', me.get_marks(), 5)
        ok('owned', r.owns(g['id']), True)
        ok('not put on unasked', r.is_worn(g['id']), False)
        ok('its colour', r.tint_of(g['id']), n)
        me.earn(5000, 0)
        ok('not twice', s.buy(g['id'], 0, False), False)
        ok('nothing taken for it', me.get_marks(), 5005)
        spent = 0
        for q in sale:
            if q['id'] != g['id']:
                me.earn(q['marks'], 0)
                spent += 1
                if not s.buy(q['id'], 0, True) or not r.is_worn(q['id']):
                    ok('buy and wear ' + q['id'], False, True)
        ok('marks after buying the other %d' % spent, me.get_marks(), 5005)
        ok('all of it owned', len(r.get_owned()), len(B))
        r.save_outfit(5)
        a = sorted(str(x) for x in r.worn_all())
        for q in B:
            if q.get('bStart'):
                r.wear(q['id'], 0)
        ok('her own things again', all(r.is_worn(q['id']) for q in B if q.get('bStart')), True)
        ok('outfit 6 on', r.wear_outfit(5), True)
        ok('outfit is what was worn', sorted(str(x) for x in r.worn_all()), a)
        say('RULES %s' % ('ALL GOOD' if not bad else 'BAD: %s' % bad))
    go([(3.0, f), (4.0, p.shot('st_rules'))])


def shop(marks=2000):
    """to the desk, F, look, colour, buy and wear, own things, out again; then the mirrors"""
    s = [(2.4, lambda: books()[0].earn(marks, 0)), (2.6, stand('clothes_desk')), (5.0, now('at the desk')), (5.2, p.shot('st_desk')), (5.6, press('F')), (7.4, now('open')), (7.6, p.shot('st_open')),
         (8.0, press('Right')), (9.2, now('second')), (9.4, p.shot('st_second')), (9.6, press('C')), (10.6, p.shot('st_colour')), (10.8, press('Enter')), (11.8, now('bought')), (12.0, p.shot('st_bought')),
         (12.2, press('E')), (12.8, press('Right')), (13.0, press('Down')), (14.2, p.shot('st_rack')), (14.4, press('X')), (14.8, press('X')), (15.8, p.shot('st_turned')), (16.0, press('Q')), (16.3, press('Q')), (17.3, now('own')), (17.5, p.shot('st_own')),
         (17.8, press('Escape')), (19.4, now('out')), (19.6, p.shot('st_out')), (20.0, stand('clothes_stand')), (21.6, now('mirrors')), (21.8, p.shot('st_mirror')), (22.2, press('F')), (24.0, p.shot('st_mirror_open')), (24.4, press('Escape')), (25.8, now('end'))]
    go(s)


def pages(inside=False):
    """the inventory: every shelf, trying on, wearing, taking off, the view of herself coming and going"""
    s = [(2.4, lambda: [robe().give(g['id']) for g in book()['garments']]), (3.4, press('I')), (5.4, now('watch'))]
    s += [(5.6, press('Q')), (7.0, now('inventory')), (7.2, p.shot('in_clothes')), (7.4, press('Right')), (8.6, now('tried')), (8.8, p.shot('in_tried')), (9.0, press('Enter')), (10.0, now('worn')), (10.2, p.shot('in_worn')),
          (10.4, press('Down')), (10.7, press('Down')), (11.0, press('Right')), (11.3, press('C')), (12.3, p.shot('in_outer')), (12.5, press('Down')), (12.7, press('Down')), (13.7, p.shot('in_feet')),
          (14.0, press('Two')), (15.2, now('weapons')), (15.4, p.shot('in_weapons')), (15.6, press('Down')), (16.6, p.shot('in_weapon2')), (16.8, press('Three')), (18.0, p.shot('in_items')), (18.2, press('Four')), (19.2, p.shot('in_equip')),
          (19.4, press('Down')), (20.2, p.shot('in_machine')), (20.4, press('Down')), (20.6, press('Down')), (20.8, press('Down')), (21.8, p.shot('in_part')), (22.0, press('One')), (23.2, now('clothes again')), (23.4, p.shot('in_again')),
          (23.6, press('I')), (25.0, now('closed')), (25.2, p.shot('in_end'))]
    go(s)


def house():
    """the building: from the square, through the door, and round inside; how fast it is"""
    import dh_city_test as ct
    s = [(2.6, stand('clothes_desk', 300)), (5.4, p.shot('ho_in')), (5.8, p.look(by=90)), (6.6, p.shot('ho_in2')), (6.8, p.look(by=90)), (7.6, p.shot('ho_in3')), (7.8, p.look(by=90)), (8.6, p.shot('ho_in4'))]

    def out(x, y, tx, ty, up=0.):
        def f():                                                  # city metres; the city's middle is at (1400, 30) m
            X, Y = 100 * (1400 + x), 100 * (30 + y)
            p.me().set_actor_location(unreal.Vector(X, Y, mark('clothes_desk').get_editor_property('at').z + 160), False, True)
            p.look_at(lambda: unreal.Vector(100 * (1400 + tx), 100 * (30 + ty), mark('clothes_desk').get_editor_property('at').z + 300 + up))()
        return f
    s += [(9.0, out(-118.6, 74, -118.6, 57)), (11.6, p.shot('ho_front')), (12.0, out(-104, 70, -118.6, 57)), (14.0, p.shot('ho_side')), (14.4, out(-118.6, 62, -118.6, 45)), (15.6, p.shot('ho_door')), (15.8, p.key('W', 2.2)), (18.4, now('walked in')), (18.6, p.shot('ho_walked'))]
    go(s)
