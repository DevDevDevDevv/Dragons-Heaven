"""Do people of the city blink out while they change between figure and crowd?

    import dh_pop_test as t
    t.blink('old')      # stands still, turns every near figure into crowd and back, a picture of every single frame: pop_old_<out|in>_<nn>.png
    t.walk('old')       # walks down a street with the real key and counts frames in which somebody near is not drawn at all
"""
import unreal
import dh_play as p
import dh_city_test as c


def _frames(name, n):
    """a picture of each of the next n frames"""
    s = {'i': 0}

    def tick(dt):
        if not p.world() or s['i'] >= n:
            unreal.unregister_slate_post_tick_callback(s['h'])
            return
        p.cmd('shot filename=pop_%s_%02d_' % (name, s['i']))
        s['i'] += 1
    s['h'] = unreal.register_slate_post_tick_callback(tick)


def slow(k):
    return lambda: unreal.GameplayStatics.set_global_time_dilation(p.world(), k)


def blink(tag='new', place='bazaar', turn=0, n=9):
    crowd = c.crowd

    def swap(name, near):
        def f():
            _frames('%s_%s' % (tag, name), n)
            # two frames for comparison before the change
            s = {'k': 0}

            def tick(dt):
                s['k'] += 1
                if s['k'] == 2:
                    crowd().set_counts(near, 460)
                    unreal.unregister_slate_post_tick_callback(s['h'])
            s['h'] = unreal.register_slate_post_tick_callback(tick)
        return f
    steps = [(4.0, p.on_foot), (6.0, c.walk_to(place, turn)), (10.0, slow(.02)), (10.5, swap('out', 0)), (18.0, swap('in', 30)), (26.0, slow(1.)),
             (26.2, lambda: p.LOG.append(crowd().report())), (26.6, lambda: p.throttle(True)), (26.8, p.end)]
    c._go(steps)


def walk(tag='new', place='wheel', turn=0, secs=14.):
    """runs through the crowd with the real key; pictures of every tenth of a second in the middle of it: walk_<tag>_<nn>.png"""
    steps = [(4.0, p.on_foot), (6.0, c.walk_to(place, turn)), (9.0, p.key('W', secs))]
    steps += [(11.0 + i * .1, lambda i=i: p.cmd('shot filename=walk_%s_%02d_' % (tag, i))) for i in range(24)]
    c._go(steps + [(9.5 + secs, lambda: p.LOG.append(c.crowd().report())), (10. + secs, lambda: p.throttle(True)), (10.2 + secs, p.end)], True)
