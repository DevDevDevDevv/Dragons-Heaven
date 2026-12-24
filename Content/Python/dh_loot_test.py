"""Play tests of the stolen plans and what follows from them, and of searching chests, lockers and drawers. Never with the person's saved game:
dh_play begins with dh.Save 0. Pictures: Saved/Screenshots/WindowsEditor (lo_*).

    import dh_loot_test as t;  t.plans()    t.chests()    t.full()    t.pages()"""
import json
import math
import unreal
import dh_play as p
from dh_watch_test import say, press, go, books
from dh_store_test import check


def loot():
    return p.sub(unreal.DHLootSubsystem)


def data(n):
    return json.load(open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/%s.json' % n, encoding='utf8'))


def judge():
    bad = []

    def ok(what, is_, want):
        say('%s %s: %s' % ('ok   ' if is_ == want else 'WRONG', what, is_))
        if is_ != want:
            bad.append(what)
    return bad, ok


def plans_():
    bad, ok = judge()
    a, m, r, k = books()
    C = data('catalogue')
    study = {q['id']: q for q in C['research']}
    part = {q['id']: q for q in C['parts']}
    ok('the weapon is not hers', m.has_part('SpecialDragon'), False)
    a.earn(20000, 0)
    for i in ('Plate', 'Alloy', 'Gear', 'Lens', 'Notes'):
        a.give(i, 90)
    ok('no study before the head engineer is met', r.study('DragonPlans'), False)
    say('why: %s' % r.why_not_study('DragonPlans'))
    r.grant_research()
    ok('no study without the plans, however rich', r.study('DragonPlans'), False)
    say('why: %s' % r.why_not_study('DragonPlans'))
    a.give('DragonPlans', 1)
    ok('the plans are hers', a.count('DragonPlans'), 1)
    ok('and are not the weapon', m.has_part('SpecialDragon'), False)
    for n in ('DragonCowl', 'DragonBarrel', 'DragonChamber', 'SpecialDragon'):
        ok('%s cannot be built yet' % n, m.build(n), False)
        say('why: %s' % m.why_not_build(n))
    ok('the barrel is not studied before the plans', r.study('DragonBarrel'), False)
    for n in ('DragonPlans', 'DragonBarrel', 'DragonChamber'):
        before = (a.get_marks(), a.count('Notes'))
        ok('study %s' % n, r.study(n), True)
        ok('its price', (before[0] - a.get_marks(), before[1] - a.count('Notes')), (study[n]['marks'], study[n]['notes']))
        ok('not known at once', r.knows(n), False)
        k.pass_time(study[n]['time'] + 1)
        ok('known when its time is over', r.knows(n), True)
    ok('the plans stay hers', a.count('DragonPlans'), 1)
    ok('the weapon still wants its pieces', m.build('SpecialDragon'), False)
    say('why: %s' % m.why_not_build('SpecialDragon'))
    for n in ('DragonCowl', 'DragonBarrel', 'DragonChamber'):
        ok('build %s' % n, m.build(n), True)
        k.pass_time(part[n]['build'] + 1)
        ok('it is there', m.has_part(n), True)
        ok('a piece is not fitted by itself', m.fit('Castellan', n), False)
    path = []

    def way(n):
        """everything that has to be known before n, the earliest first"""
        for q in study[n].get('needs', []):
            way(q)
        if not r.knows(n) and n not in path:
            path.append(n)
    way(part['SpecialDragon']['research'])
    for n in path:
        ok('study %s' % n, r.study(n), True)
        k.pass_time(study[n]['time'] + 1)
    say('on the way to the mount: %s' % path)
    ok('the mount is known', r.knows(part['SpecialDragon']['research']), True)
    ok('now the weapon can be built', m.build('SpecialDragon'), True)
    k.pass_time(part['SpecialDragon']['build'] - 5)
    ok('it takes its time', m.has_part('SpecialDragon'), False)
    k.pass_time(6)
    ok('the weapon is hers', m.has_part('SpecialDragon'), True)
    ok('and can be fitted', m.fit('Castellan', 'SpecialDragon'), True)
    ok('it is fitted', str(m.fitted('Castellan', 'Special')), 'SpecialDragon')
    say('PLANS %s' % ('ALL GOOD' if not bad else 'WRONG: %s' % bad))


def plans():
    go([(2.6, plans_)])


def chests_():
    bad, ok = judge()
    a = books()[0]
    L = data('loot')
    known = {q['id'] for q in data('catalogue')['items']} | {'Marks'}
    ok('every item in the tables is one there is', [r['item'] for t in L['tables'] for r in t['rows'] if 'item' in r and r['item'] not in known], [])
    at = p.me().get_actor_location() + unreal.Vector(0, 0, -88)
    for i, t in enumerate(L['tables']):
        got = 0
        for j in range(4):
            n = 'test.%s.%d' % (t['id'], j)
            loot().test_chest(n, t['id'], at + unreal.Vector(5000 + 300 * i, 300 * j, 0), 0, 'None')
            for q in ('Bandage', 'Water', 'Rounds'):                          # room in her pockets: what does not go in stays in the chest
                a.give(q, -a.count(q))
            before = (a.get_marks(), {q: a.count(q) for q in known})
            ok('%s opens' % n, loot().open(n), True)
            new = {q: a.count(q) - before[1][q] for q in known if a.count(q) != before[1][q]}
            if a.get_marks() != before[0]:
                new['Marks'] = a.get_marks() - before[0]
            got += bool(new)
            allowed = {r['item'] for r in t['rows'] if 'item' in r}
            ok('and holds only what belongs there %s' % new, set(new) <= allowed, True)
            ok('it is empty then', (loot().is_empty(n), loot().open(n)), (True, False))
        ok('%s: something in at least one of four' % t['id'], got > 0, True)
    for q in L['papers']:
        ok('paper %s' % q['id'], (loot().give_paper(q['id']), loot().give_paper(q['id'])), (q['id'] != 'ShipLetter', False))      # that one lay in the chest opened by hand
    say(loot().report())
    say('CHESTS %s' % ('ALL GOOD' if not bad else 'WRONG: %s' % bad))


def front(dist=110.):
    """a chest before her feet, with a paper in it"""
    def f():
        a = p.me()
        q = a.get_actor_location()
        loot().test_chest('test.hand.1', 'Officer', q + unreal.Vector(0, 0, -88), a.get_actor_rotation().yaw, 'ShipLetter')
    return f


def chests():
    """by the book, then one by hand: the prompt, the key, the row of pictures, and nothing the second time"""
    go([(2.6, front()), (4.4, p.shot('lo_prompt')), (4.8, press('F')), (6.0, p.shot('lo_found')), (6.2, check('it is empty now', lambda: loot().is_empty('test.hand.1'))), (9.6, p.shot('lo_after')), (10.0, chests_), (11.4, p.shot('lo_row'))])


def full_():
    bad, ok = judge()
    a = books()[0]
    for q in data('catalogue')['items']:
        if q['id'] != 'DragonPlans':
            a.give(q['id'], 9999)
    at = p.me().get_actor_location() + unreal.Vector(5000, 0, -88)
    loot().test_chest('test.full.1', 'Ammunition', at, 0, 'None')
    ok('with full pockets the locker answers', loot().open('test.full.1'), True)
    ok('and keeps what is in it', loot().is_empty('test.full.1'), False)
    ok('three rounds less', a.give('Rounds', -3), True)
    n = a.count('Rounds')
    ok('now there is room', loot().open('test.full.1'), True)
    ok('they are hers', a.count('Rounds') > n, True)
    ok('and it is empty', loot().is_empty('test.full.1'), True)
    say('FULL %s' % ('ALL GOOD' if not bad else 'WRONG: %s' % bad))


def full():
    """from the fifteenth build on: a chest she can carry nothing from stays as it is"""
    go([(2.6, full_), (3.4, p.shot('lo_full'))])


def rich():
    a, m, r, k = books()
    a.earn(6000, 0)
    for i in ('Plate', 'Alloy', 'Gear', 'Lens', 'Notes'):
        a.give(i, 60)
    r.grant_research()
    a.give('DragonPlans', 1)
    for q in ('ShipTest', 'ShipOldGun', 'ShipLetter'):
        loot().give_paper(q)


def pages():
    """the plans and the papers in the inventory; the research page with the new path; the special mount with its three pieces"""
    s = [(2.6, rich), (3.4, press('I')), (6.0, p.shot('lo_inv')), (6.6, press('E')), (9.4, p.shot('lo_tree'))]
    t = 10.0
    for i, q in enumerate(('Down', 'Down', 'Down', 'Down', 'Down', 'Right', 'Down')):
        s += [(t, press(q)), (t + 1.4, p.shot('lo_tree_%d' % i))]
        t += 2.0
    go(s + [(t, press('I'))])


def boxes():
    return p.sub(unreal.DHChestSubsystem)


def crate(n, table, paper='None', box=True, turn=0):
    """a crate (or, with box=False, a drawer) before her feet"""
    def f():
        a = p.me()
        loot().test_chest(n, table, a.get_actor_location() + unreal.Vector(0, 0, -88), a.get_actor_rotation().yaw + turn, paper, box)
    return f


def opening():
    """the crate opened by hand from the first moment to the last, one of an officer with a paper in it; then one that is full of things she takes at
    once by moving on; then a drawer. Afterwards what lay in them has to be hers"""
    was = {}

    def count(k):
        def f():
            a = books()[0]
            was[k] = (a.get_marks(), {q['id']: a.count(q['id']) for q in data('catalogue')['items']})
        return f

    def hers():
        bad, ok = judge()
        ok('all three are empty', [loot().is_empty(n) for n in ('test.box.1', 'test.box.2', 'test.drawer')], [True] * 3)
        for k, m in (('0', '1'), ('1', '2'), ('2', '3')):
            new = {q: was[m][1][q] - was[k][1][q] for q in was[m][1] if was[m][1][q] != was[k][1][q]}
            ok('something came of it: %s, marks %d' % (new, was[m][0] - was[k][0]), bool(new) or was[m][0] > was[k][0], True)
        say('OPENING %s' % ('ALL GOOD' if not bad else 'WRONG: %s' % bad))
    tell = lambda: say(boxes().report())
    s = [(2.6, crate('test.box.1', 'Officer', 'ShipLetter')), (2.8, count('0')), (3.6, p.shot('ch_shut')), (4.0, press('F'))]
    s += [(4.0 + q, p.shot('ch_a%02d' % round(q * 10))) for q in (.4, .8, 1.1, 1.5, 2.0, 2.6, 3.1, 3.5, 3.8, 4.4)]
    s += [(6.3, tell), (9.4, count('1')), (9.6, p.shot('ch_open'))]
    s += [(9.8, crate('test.box.2', 'Command', turn=120)), (10.4, press('F')), (12.6, p.shot('ch_b')), (12.7, tell), (12.9, press('F')), (14.8, count('2'))]
    s += [(15.0, crate('test.drawer', 'Workshop', box=False, turn=-120)), (15.4, press('F')), (17.4, p.shot('ch_c')), (17.5, tell), (20.6, count('3')), (20.8, hers)]
    go(s)


def aboard(ids=('ship.supply.1', 'ship.armoury.1', 'ship.cargo.2', 'ship.chart.1')):
    """crates where they stand on the ship, in flight: the box is there, once, and she opens it"""
    import dh_airship_test as t
    at = {q['id']: q for q in data('airship')['chests']}
    s, c = [(2.4, t.at('Climb')), (3.0, t.safe())], 7.0
    for n in ids:
        q, k = at[n], n.split('.')[1]
        s += [(c, t.to(*q['at'], q['yaw'])), (c + 1.6, p.shot('cs_%s0' % k)), (c + 1.9, press('F')), (c + 3.0, p.shot('cs_%s1' % k)), (c + 3.9, p.shot('cs_%s2' % k)), (c + 4.0, lambda: say(boxes().report())), (c + 7.4, check('%s is empty' % n, lambda n=n: loot().is_empty(n)))]
        c += 7.8
    go(s + [(c, p.shot('cs_last'))])


aboard.long = 120
