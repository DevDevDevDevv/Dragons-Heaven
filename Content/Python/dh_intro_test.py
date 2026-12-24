"""Play tests of the head engineer, whom one has to find once before research opens: the mark over them, the pointer on both maps, the talk, and that
all of it is gone afterwards. Never with the person's saved game: dh_play begins with dh.Save 0. Pictures: Saved/Screenshots/WindowsEditor (in_*).

    import dh_intro_test as t;  t.meet()    t.shut()"""
import math
import unreal
import dh_play as p
from dh_watch_test import say, press, go, books
from dh_store_test import mark, check


def intro():
    return p.sub(unreal.DHIntroductionSubsystem)


def crowd():
    return p.sub(unreal.DHCrowdSubsystem)


def rep():
    say(intro().report())


def off(back, side=0., up=95., pitch=2.):
    """metres in front of the desk and to its side, looking at the engineer"""
    def f():
        m = mark('research_desk')
        a = math.radians(m.yaw)
        w = intro().where()
        x = m.at.x - math.cos(a) * back * 100 - math.sin(a) * side * 100
        y = m.at.y - math.sin(a) * back * 100 + math.cos(a) * side * 100
        p.me().set_actor_location(unreal.Vector(x, y, m.at.z + up), False, True)
        yaw = math.degrees(math.atan2(w.y - y, w.x - x))
        p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    return f


def knows():
    return 'due 0' in intro().report()


def meet():
    """from the street, from the hall, at the desk; the map; the first talk; and what is left of it afterwards"""
    noon = [(.5, lambda: p.cmd('dh.DaySpeed 0')), (.6, lambda: p.cmd('dh.Hour 12'))]
    s = noon + [(2.4, rep), (2.5, check('research is closed at first', lambda: not knows())), (2.6, off(40., 0., 160.)), (6.6, p.shot('in_street')), (7.2, off(9., -2.)), (10.4, p.shot('in_hall')),
                (11.0, press('N')), (13.0, p.shot('in_map')), (13.6, press('N')), (15.0, off(0.)), (18.0, p.shot('in_desk')),
                (18.6, press('F')), (19.2, lambda: say('F at the desk')), (21.5, p.shot('in_talk')), (28.0, p.shot('in_talk2')),
                (28.3, lambda: say('offers: %s' % crowd().offers())), (28.4, check('they talk, and there is something to say', lambda: len(crowd().offers()) > 0)), (28.6, press('Escape')), (29.2, press('Escape')), (33.0, rep), (33.1, check('research is open after the talk', knows)), (33.4, p.shot('in_after')),
                (34.0, press('F')), (36.4, p.shot('in_drawings')), (37.0, press('Escape')), (38.6, press('N')), (40.4, p.shot('in_map2')), (41.0, press('N')), (42.0, off(9., -2.)), (44.0, p.shot('in_hall2')), (44.6, lambda: p.cmd('dh.DaySpeed 1'))]
    go(s)


def shut():
    """at night the house is shut: the mark says when it opens. Then the page in the watch that shows the way"""
    s = [(.5, lambda: p.cmd('dh.DaySpeed 0')), (.6, lambda: p.cmd('dh.Hour 23.5')), (2.4, rep), (2.6, off(9., -2.)), (6.4, p.shot('in_night')),
         (7.0, press('I')), (9.6, press('E')), (12.6, p.shot('in_page')), (13.2, press('I')), (14.4, lambda: intro().lead()), (15.0, p.shot('in_led')), (15.4, lambda: p.cmd('dh.DaySpeed 1'))]
    go(s)
