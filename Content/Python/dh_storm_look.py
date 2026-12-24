"""What the paint pass makes of the ground while a storm comes on: the same places with parts of it switched off. temp() builds the pass with switches in it,
looks() photographs, dh_world_mat.make_pp_world() puts the real one back."""
import importlib
import unreal
import dh_play as p, dh_storm, dh_storm_test as s, dh_gfx_test as g, dh_watch_test as w


def temp():
    import dh_world_mat as m
    importlib.reload(dh_storm)
    importlib.reload(m)
    dh_storm.GROUNDS = dh_storm.GROUNDS.replace('lb > 0.004 && isMech', 'lb > 0.004 && !(DebugMode > 0.05 && DebugMode < 0.15) && isMech')
    dh_storm.OVER = dh_storm.OVER + '\nif (DebugMode > 0.15 && DebugMode < 0.25) col = float3(underWall, veil, lit);\nif (DebugMode > 0.25 && DebugMode < 0.35) col = float3(DustColor.rgb) * 0.7;\nif (DebugMode > 0.35 && DebugMode < 0.45) col = BaseColor.rgb;\n'
    m.make_pp_world()


def mode(v):
    c = unreal.load_asset('/Game/DragonsHeaven/Materials/MPC_DH_Weather')
    return lambda: unreal.MaterialLibrary.set_scalar_parameter_value(p.world(), c, 'DebugMode', v)


def looks(name='sl', at=(250, -120, -1560), hour=11, deep=1500, modes=(0, .1, .2, .3, .4)):
    t = s.t
    q = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour)), (1, t.stand('desert')), (2.5, t.stand('desert')), (2.6, g.turn((s.FACE, 5)))]
    k = 4.
    for i, a in enumerate(at):
        q += [(k, lambda: p.cmd('dh.StormSpeed 0')), (k + .1, lambda a=a: p.cmd('dh.Storm 1 %s %s' % (a, deep))), (k + 2.4, lambda: s.say(t.sky().report()))]
        for j, v in enumerate(modes):
            q += [(k + 2.5 + j * .7, mode(v)), (k + 2.9 + j * .7, p.shot('%s_%d_%d' % (name, i, j)))]
        k += 3 + len(modes) * .7
        q.append((k - .1, mode(0)))
    q += [(k, lambda: p.cmd('dh.Storm 0')), (k + .1, lambda: p.cmd('dh.StormSpeed 1')), (k + .2, g._back), (k + .3, lambda: p.cmd('dh.DaySpeed 1')), (k + .5, lambda: s.say('LOOKS OVER'))]
    w.go(q)
