"""Play tests of the story director, with the small story TestStory out of stories.json: order, facts said early, the clock, going back
after a fall, and all of it again after a new start. In a file of its own; the player's is not touched.

    import dh_story_test as t
    t.order()                           # one state after another, facts said before their time
    t.fall()                            # she dies: dark, back to the checkpoint, on her feet
    t.write(), then t.read()            # half way through, and taken up in a second play"""
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, go
from dh_interact_test import check, V

TOLD = {}


def story():
    return p.sub(unreal.DHStorySubsystem)


def st(want):
    return lambda: check(str(story().state()) == want, 'state %s, wanted %s: %s' % (story().state(), want, story().report()))


def tell(fact):
    return lambda: story().say(fact)


def begin():
    check(story().begin('TestStory'), 'begun')


def order():
    def clock():
        s = story().seconds_left()
        check(0 < s < 6, '%.1f seconds left' % s)
    go([(2.4, begin), (2.6, st('One')), (2.8, tell('Gamma')), (3.0, tell('Alpha')), (3.2, st('One')), (3.4, tell('Beta')), (3.8, st('Two')), (4.4, clock), (4.5, p.shot('story_clock')),
        # the clock runs out: TimeUp is said by itself, and Gamma was said long ago, so Three is over as soon as it begins
        (10.6, st('Four')), (10.8, tell('Delta')), (11.4, lambda: check(str(story().story()) == 'None', 'over: ' + story().report()))])


def fall():
    H = {}

    def where():
        H['at'] = p.me().get_actor_location()

    def away():
        p.me().set_actor_location(H['at'] + V(600, 0, 30), False, True)

    def die():
        unreal.GameplayStatics.apply_damage(p.me(), 9999, None, None, unreal.DamageType)

    def back():
        d = (p.me().get_actor_location() - H['at']).length()
        check(d < 150 and p.me().vitals.is_alive(), 'on her feet again, %.0f cm from the checkpoint: %s' % (d, story().report()))
    go([(2.4, begin), (2.6, tell('Alpha')), (2.7, tell('Beta')), (3.2, st('Two')), (3.3, where), (4.6, tell('TimeUp')), (5.0, st('Three')), (5.1, where), (5.8, away), (6.6, die), (8.2, p.shot('story_dark')), (13.0, back), (13.2, st('Three')), (13.4, p.shot('story_back'))])


def write():
    def off():
        # not where every play begins, so that the place tells something
        p.me().set_actor_location(p.me().get_actor_location() + V(600, 0, 30), False, True)

    def half():
        story().note()
        TOLD['at'] = p.me().get_actor_location()
        say(story().report())
    i._saved([(3.0, begin), (3.2, tell('Alpha')), (3.3, tell('Beta')), (3.8, st('Two')), (4.0, tell('TimeUp')), (4.4, st('Three')), (4.6, tell('Extra')), (4.7, off), (6.4, half), (11.0, st('Three'))])


def read():
    def again():
        check(story().has('Extra') and story().has('Alpha'), 'what was said is known: ' + story().report())
        d = (p.me().get_actor_location() - TOLD['at']).length() if 'at' in TOLD else -1
        check(d < 200, '%.0f cm from where she stood' % d)
    i._saved([(5.0, st('Three')), (5.2, again), (5.6, tell('Gamma')), (6.0, st('Four')), (6.2, tell('Delta')), (6.8, lambda: check(str(story().story()) == 'None', 'over: ' + story().report()))])
