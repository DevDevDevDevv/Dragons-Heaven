"""Is the picture still the same? Fixed places, fixed hour, in play: to compare before and after a change of the paint.
    import dh_same_test as t; t.take('before')   ... t.take('after')      pictures: Saved/Pics/same_<tag>_<n>.png"""
import unreal
import dh_play as p

R = {}


def _go(tag):
    s = [(0, lambda: p.cmd('dh.Hour 15')), (.2, lambda: p.cmd('dh.Storm 0')), (.3, lambda: R.update(at=p.me().get_actor_location()))]
    for i, yaw in enumerate((0, 90, 180, 270)):
        t = 3 + i * 2.5
        s += [(t, p.look(yaw, -3)), (t + 2, p.pic('same_%s_%d' % (tag, i)))]
    t = 14
    s += [(t, lambda: p.me().set_actor_location(R['at'] + unreal.Vector(0, 0, 0), False, True)), (t + .5, lambda: p.cmd('dh.Hour 15')), (t + 1, p.look(35, -10)), (t + 3, p.pic('same_%s_4' % tag)), (t + 5, lambda: (unreal.log('SAME TEST DONE ' + tag), p.end()))]
    p.run(s)


def take(tag):
    p.throttle(False)
    p.begin()
    R['n'] = 0

    def wait(dt):
        if p.world() and p.me() and unreal.GameplayStatics.get_time_seconds(p.world()) > 6:
            unreal.unregister_slate_post_tick_callback(R['h'])
            _go(tag)
    R['h'] = unreal.register_slate_post_tick_callback(wait)
