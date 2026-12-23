"""Play tests one after another, each in a session of its own.
    import dh_chain; dh_chain.go([lambda: t.day('street'), lambda: t.storm()])        prints CHAIN OVER at the end"""
import unreal
import dh_play as p

Q = {'h': None, 'left': [], 'wait': 0.0, 'n': 0}


def _tick(dt):
    if p.world() or not p.done():
        Q['wait'] = 0.0
        return
    Q['wait'] += dt
    if Q['wait'] < 3.0:
        return
    Q['wait'] = -6.0                                             # play begins a moment after it is asked for
    if not Q['left']:
        stop()
        print('CHAIN OVER')
        return
    Q['n'] += 1
    print('CHAIN %d' % Q['n'])
    try:
        Q['left'].pop(0)()
    except Exception as e:
        print('CHAIN %d failed: %s' % (Q['n'], e))


def go(tests):
    stop()
    Q.update(left=list(tests), wait=2.0, n=0)
    Q['h'] = unreal.register_slate_post_tick_callback(_tick)


def stop():
    if Q['h']:
        unreal.unregister_slate_post_tick_callback(Q['h'])
        Q['h'] = None


def inside(test, pictures=True):
    """for tests that expect play to be on already: begins it, runs the test, prints what it wrote, ends play.   dh_chain.go([inside(lambda: tram.ride())])"""
    def f():
        T = {'t': 0.0, 'on': False}
        p.throttle(False)
        p.begin()

        def step(dt):
            if not p.world() or not unreal.GameplayStatics.get_player_controller(p.world(), 0) or not p.me():
                return
            T['t'] += dt
            if not T['on'] and T['t'] > 3.0:
                T['on'] = True
                try:
                    test()
                except Exception as e:
                    print('INSIDE failed: %s' % e)
            elif T['on'] and p.done() and T['t'] > 5.0:
                unreal.unregister_slate_post_tick_callback(T['h'])
                p.report()
                p.throttle(True)
                p.LOG.clear()
                p.end()
        T['h'] = unreal.register_slate_post_tick_callback(step)
    return f
