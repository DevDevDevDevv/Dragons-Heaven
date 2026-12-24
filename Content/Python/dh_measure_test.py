"""How fast the game runs on each graphics preset when much happens at once, and what ray tracing gives and costs there.
The person's own choices are put back at the end of every scene.

    import dh_measure_test as m, dh_chain
    dh_chain.go([lambda: m.scene('fight'), lambda: m.scene('storm'), lambda: m.scene('all'), lambda: m.scene('town'), m.costs])

fight    in the Castellan against walkers and speeders, by day
storm    in the middle of a sandstorm in the desert
all      the same storm, a band of raiders fighting her, and the fullest outfit
town     the storm over the city square, with its people
costs()  the scene 'all' on Maximum: one thing after another is switched off, and what that saves is what it costs
Pictures ms_<scene>_<row>: the rows are the presets, then Maximum without ray tracing."""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_sky_test as t
import dh_gfx_test as g
import dh_convoy_test as c
import dh_perf_test as q
import dh_bench as b
import dh_stage4_test as f

say = w.say
ROWS = (('Fast', 0, None), ('Painted', 1, None), ('High', 2, None), ('Maximum', 3, 1), ('Maximum, rays off', 3, 0))


def _enemies(*gangs):
    return lambda: [say(f.force().test(x, a, True)) for x, a in gangs]


def _strong():
    h = p.me().health
    h.set_editor_property('max_health', 90000.)
    h.repair(90000.)


def _worn():
    import dh_wear_test as wear
    names = sorted(wear.OUTFITS, key=lambda o: -len(wear.OUTFITS[o].split('+')))
    say('wears %s' % names[0])
    wear.wear(names[0])()


def _set(name):
    """steps that set a scene, and the second at which it stands"""
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % (9.5 if name == 'fight' else 11))), (0.5, lambda: p.cmd('t.MaxFPS 0'))]
    if name == 'fight':
        return s + [(1, t.stand('desert')), (2.5, t.stand('desert')), (3, f.tough(90000.)), (4, p.board(4)), (6.4, _strong), (6.5, g.turn((150, -4))), (7, _enemies(('WalkerPair', 120.), ('Scouts', 90.)))], 10.
    s += [(1, t.stand('square' if name == 'town' else 'dune' if name == 'all' else 'desert')), (2.5, t.stand('square' if name == 'town' else 'dune' if name == 'all' else 'desert')), (2.6, g.turn((30, 2) if name == 'town' else (150, 1))), (3, g.storm(1))]
    if name == 'all':
        s += [(3.2, _worn), (3.4, f.tough(90000.)), (3.6, c.call(130, 5)), (7, c.hurt)]
    return s, 9.


def _off(at):
    return [(at, lambda: c.bands().clear()), (at + .05, g.storm(0)), (at + .1, g._back), (at + .7, g.calm), (at + .8, lambda: p.cmd('dh.DaySpeed 1'))]


def scene(name, rows=ROWS, each=5.0):
    s, at = _set(name)
    S = {}

    def begin():
        S.update(t=p.R['t'], n=p.R['frames'])
        p.R['worst'] = 0.

    def told(what):
        def h():
            say('MEASURED %s, %s: %.1f fps, worst frame %.0f ms' % (name, what, (p.R['frames'] - S['n']) / max(p.R['t'] - S['t'], .01), p.R['worst'] * 1000))
        return h
    for i, (what, preset, rays) in enumerate(rows):
        s += [(at, (lambda k: lambda: g.gfx().apply_preset(k))(preset))]
        if rays is not None:
            s += [(at + .1, (lambda r: lambda: g.gfx().set_option('RayTracing', r))(rays))]
        s += [(at + 2.2, begin), (at + each - .3, told(what)), (at + each - .25, p.shot('ms_%s_%d' % (name, i)))]
        at += each + .3
    w.go(sorted(s + _off(at), key=lambda a: a[0]) + [(at + 1.2, lambda: say('SCENE OVER'))])


def costs(name='all', preset=3, secs=75):
    s, at = _set(name)
    s += [(at, lambda: g.gfx().apply_preset(preset)), (at + 3, lambda: b.run(q.rows()))]
    at += 3 + secs
    s += [(at, lambda: [say('COST %6.1f ms  %s' % (ms, n)) for n, ms in b.B['out']]), (at + .1, b.stop)]
    w.go(sorted(s + _off(at + .3), key=lambda a: a[0]) + [(at + 1.6, lambda: say('COSTS OVER'))])


def passes(name='all', preset=3, at=(3., 8., 13., 40.)):
    """what the graphics card does in the scene, pass by pass: the engine's own list in the log, taken at several moments"""
    s, k = _set(name)
    s += [(k, lambda: g.gfx().apply_preset(preset)), (k + .1, lambda: p.cmd('r.ProfileGPU.ShowUI 0')), (k + .15, lambda: p.cmd('r.ProfileGPU.ThresholdPercent 1'))]
    for a in at:
        s += [(k + a - .1, lambda: say('PASSES at %.1f, %.0f ms a frame, %s' % (p.R['t'], 1000 * unreal.GameplayStatics.get_world_delta_seconds(p.world()), c.bands().report()))), (k + a, lambda: p.cmd('ProfileGPU'))]
    k += at[-1] + 1.5
    w.go(sorted(s + _off(k), key=lambda a: a[0]) + [(k + 1.2, lambda: say('PASSES OVER'))])
