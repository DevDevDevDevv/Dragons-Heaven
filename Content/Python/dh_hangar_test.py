"""Play tests of the pages Mech and Upgrades. Never with the person's saved game: dh_play begins with dh.Save 0.
Pictures go to Saved/Screenshots/WindowsEditor (hg_*), words to the log.

    import dh_hangar_test as t;  t.mech()    t.tree()    t.wide()"""
import unreal
import dh_play as p
import dh_watch_test as w
from dh_watch_test import say, press, go, books
from dh_store_test import check


def bay():
    return p.sub(unreal.DHHangarSubsystem)


def rich():
    """enough of everything, and the first projects known"""
    a, m, r, _ = books()
    a.earn(6000, 0)
    for i in ('Plate', 'Alloy', 'Gear', 'Lens', 'Notes'):
        a.give(i, 40)
    r.grant_research()
    say('%d marks, %s' % (a.get_marks(), {i: a.count(i) for i in ('Plate', 'Alloy', 'Gear', 'Lens', 'Notes')}))


def mech():
    """the machine as a whole, the others, the bench, two slots and parts, fitting and upgrading; and the way back"""
    H = {}

    def eye():
        H['at'] = p.pc().get_view_target()

    m = lambda: books()[1]
    s = [(2.6, rich), (3.0, eye), (3.4, press('I')), (6.6, check('the bay is open on the page Mech', lambda: bay().is_open())), (7.6, p.shot('hg_mech')),
         (9.0, press('Right')), (10.6, p.shot('hg_speeder')), (12.0, press('Right')), (13.6, p.shot('hg_tank')), (15.0, press('Right')), (16.6, p.shot('hg_toll')), (18.0, press('Right')),
         (19.6, press('Enter')), (21.6, p.shot('hg_armour')), (23.0, press('Down')), (24.6, p.shot('hg_armour2')),
         (26.0, press('Right')), (26.6, press('Right')), (28.6, p.shot('hg_jets')), (30.0, press('Right')), (30.6, press('Right')), (31.2, press('Down')), (33.2, p.shot('hg_cannons')),
         (34.6, press('Right')), (36.6, p.shot('hg_forearm')), (38.0, press('Right')), (40.0, p.shot('hg_rockets')), (41.4, press('Right')), (43.4, p.shot('hg_blade')),
         (44.4, lambda: H.update(lv=m().level_of('BladeGarrison'))), (44.6, press('R')), (45.4, check('R upgrades the sword', lambda: m().level_of('BladeGarrison') == H['lv'] + 1)),
         (46.4, press('Right')), (48.4, p.shot('hg_sensors')), (49.8, press('Right')), (51.8, p.shot('hg_special')),
         (53.0, press('Escape')), (54.6, check('one step back, not out', lambda: bay().is_open())), (55.0, p.shot('hg_back')),
         (56.4, press('Q')), (58.4, check('the inventory has the view again', lambda: not bay().is_open())), (58.6, p.shot('hg_inv')), (60.0, press('E')), (62.0, check('and the bay comes back', lambda: bay().is_open())),
         (62.4, press('I')), (64.4, check('closing the watch gives the view back', lambda: not bay().is_open() and p.pc().get_view_target() == H['at'])), (64.6, p.shot('hg_out'))]
    go(s)


def tree():
    """the projects, one of them begun"""
    r = lambda: books()[2]
    s = [(2.6, rich), (3.4, press('I')), (6.0, press('E')), (8.6, check('the bay is open on the page Upgrades', lambda: bay().is_open())), (9.0, p.shot('hg_tree')),
         (10.4, press('Down')), (12.4, p.shot('hg_tree2')), (13.8, press('Right')), (15.8, p.shot('hg_tree3')), (17.0, press('Left')), (17.6, press('Up')), (18.4, press('Enter')),
         (19.4, lambda: say('study: %s' % r().why_not_study('Composite'))), (20.0, p.shot('hg_begun')), (21.6, press('Escape')), (23.6, check('Escape closes it', lambda: not bay().is_open()))]
    go(s)


def fit():
    """with the gamepad: a part is researched, built on the bench, fitted and raised; then the machine that is not hers yet"""
    a, m, r, k = [lambda i=i: books()[i] for i in range(4)]
    A, B = 'Gamepad_FaceButton_Bottom', 'Gamepad_FaceButton_Right'
    s = [(2.6, rich), (3.0, lambda: r().study('Composite')), (3.2, lambda: k().pass_time(200)), (3.4, check('it is researched', lambda: r().knows('Composite'))),
         (3.6, press('I')), (6.4, press(A)), (7.4, press('Gamepad_DPad_Down')), (9.0, p.shot('hg_canbuild')), (9.4, press(A)), (10.4, check('the workshop has begun', lambda: str(m().why_not_build('ArmourComposite')) != '')), (10.6, p.shot('hg_building')),
         (11.0, lambda: k().pass_time(200)), (12.0, check('it is built', lambda: m().has_part('ArmourComposite'))), (12.4, press(A)), (13.4, check('it is fitted', lambda: str(m().fitted('Castellan', 'Armour')) == 'ArmourComposite')), (14.0, p.shot('hg_fitted')),
         (14.4, press('Gamepad_FaceButton_Left')), (15.4, check('and raised', lambda: m().level_of('ArmourComposite') == 1)), (15.8, press(B)), (17.8, p.shot('hg_worn')), (18.2, press('Gamepad_DPad_Right')), (18.8, press('Gamepad_DPad_Right')), (20.4, p.shot('hg_buy')),
         (20.8, press(A)), (21.8, check('the hover tank is hers', lambda: m().owns('Breakwater'))), (22.4, p.shot('hg_bought')), (23.0, press('Gamepad_LeftTrigger')), (23.6, press('Gamepad_LeftTrigger')), (25.0, p.shot('hg_turned')), (25.4, press(B)), (27.0, check('B closes it', lambda: not bay().is_open()))]
    go(s)
