"""What a picture costs, in play: import dh_perf_test as q; q.go('square', 12)
Every line of the answer switches one thing off: the milliseconds it saves are what it costs."""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_bench as b
import dh_sky_test as t

cv = unreal.SystemLibrary.get_console_variable_float_value


def rows():
    r = [('all of it', [], [])]
    for name, var, off in (('half the pixels each way', 'r.ScreenPercentage', 50), ('bounce light', 'r.DynamicGlobalIlluminationMethod', 0), ('reflections', 'r.ReflectionMethod', 0), ('corner shading', 'r.AmbientOcclusionLevels', 0)):
        r.append((name, ['%s %s' % (var, off)], ['%s %s' % (var, cv(var))]))
    for name, flag in (('shadows', 'DynamicShadows'), ('things set down many times', 'InstancedStaticMeshes'), ('figures', 'SkeletalMeshes'), ('the paint', 'PostProcessMaterial'), ('fog', 'Fog'), ('volumetric fog', 'VolumetricFog'), ('see-through things', 'Translucency'), ('particles', 'Niagara'), ('light', 'Lighting'), ('the whole picture', 'Rendering')):
        r.append(('- ' + name, ['ShowFlag.%s 0' % flag], ['ShowFlag.%s 2' % flag]))
    return r + [('all of it again', [], [])]


def go(spot='square', hour=12, extra=()):
    n = len(rows.__code__.co_consts) and 17 + len(extra)
    secs = 12 + n * 4.5
    w.go([(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (0.7, lambda: p.cmd('t.MaxFPS 0')), (1, t.stand(spot)), (4, t.stand(spot)), (8, lambda: b.run(rows() + list(extra))),
          (secs, lambda: [t.say('%s %s  %6.1f ms  %s' % (spot, hour, ms, nm)) for nm, ms in b.B['out']]), (secs + .3, lambda: p.cmd('stat none')), (secs + .5, lambda: p.cmd('dh.DaySpeed 1'))])


def gpu(spot='desert', hour=12):
    """what the graphics card does in one picture, pass by pass, in the log"""
    w.go([(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (0.7, lambda: p.cmd('r.ProfileGPU.ShowUI 0')), (1, t.stand(spot)), (4, t.stand(spot)), (9, lambda: p.cmd('ProfileGPU')), (12, lambda: t.say('GPU OVER')), (12.5, lambda: p.cmd('dh.DaySpeed 1'))])


def presets(spot='square', hour=12, which=(0, 1, 2, 3), extra_step=None):
    """frames per second with each of the menu's four presets; the person's own choices are put back afterwards"""
    g = lambda: unreal.GameplayStatics.get_game_instance(p.world()).get_subsystem(unreal.DHGraphicsSubsystem) if hasattr(unreal.GameInstance, "get_subsystem") else next(o for o in unreal.ObjectIterator(unreal.DHGraphicsSubsystem) if o.get_outer() == unreal.GameplayStatics.get_game_instance(p.world()))
    kept, S = {}, {}
    names = ('Fast', 'Painted', 'High', 'Maximum')

    def keep():
        for k in KEYS:
            kept[k] = g().get_option(k)
        t.say('kept %s' % kept)

    def back():
        for k, v in kept.items():
            g().set_option(k, v)
        t.say('put back: %s' % all(g().get_option(k) == v for k, v in kept.items()))
    s, at = [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (1, t.stand(spot)), (4, t.stand(spot)), (4.5, keep)], 5.
    for i in which:
        s += [(at, (lambda i: lambda: g().apply_preset(i))(i)), (at + 4, lambda: S.update(t=p.R['t'], n=p.R['frames'])),
              (at + 9, (lambda i: lambda: t.say('%s %s %s: %.1f fps' % (spot, hour, names[i], (p.R['frames'] - S['n']) / (p.R['t'] - S['t']))))(i)), (at + 9.1, p.pic('preset_%s_%d' % (spot, i)))]
        at += 10.5
    w.go(s + [(at, back), (at + 1, lambda: p.cmd('dh.DaySpeed 1'))])


KEYS = ('Resolution', 'AntiAlias', 'FrameLimit', 'VSync', 'ShowRate', 'RayTracing', 'BounceLight', 'Reflections', 'Shadows', 'ShadowDistance', 'VirtualShadows', 'ContactShadows', 'Occlusion', 'Filtering', 'Textures', 'Sand', 'Bloom', 'MotionBlur', 'Retro')
