"""What is heard, felt and seen of blows and bullets (DHImpact): the picture is taken in the very moment something shows.

    import dh_impact_test as t
    t.fire()     # eight with guns: under fire, and the warning before a precise shot
    t.blows()    # six who strike: every blow by what strikes and what it meets, how long she is held still, how it sounds"""
import re
import unreal
import dh_play as p
import dh_fight_test as f
import dh_many_test as m
from dh_watch_test import say, go
from dh_interact_test import check
from dh_sound_test import tape

G = {}
nerves = lambda: p.sub(unreal.DHSuppression)
num = lambda what: float((re.search(what + r' (-?[\d.]+)', str(nerves().report())) or [0, 0])[1])


def watch(dt):
    if not p.world() or not p.me() or not nerves():
        return
    share = unreal.DHSuppression.get_share(p.me())
    G['top'] = max(G.get('top', 0), share)
    G['over'] = G.get('over', 0) + (dt if share > .6 else 0)
    G['all'] = G.get('all', 0) + dt
    for name, now in (('hot', share > .5), ('aimed', num('aiming') > 0)):
        G[name + '_t'] = G.get(name + '_t', 0) + dt if now else 0
        if G[name + '_t'] > (.3 if name == 'hot' else .6) and G.get(name, 0) < 3:
            G[name] = G.get(name, 0) + 1
            G[name + '_t'] = -2
            p.shot('impact_%s_%d_' % (name, G[name]))()
    if G.get('do') == 'fights':
        men = m.G.get('men', [])
        G['c'] = G.get('c', 0) + dt
        if men and G['c'] > .38:
            G['c'], G['n'] = 0, G.get('n', 0) + 1
            at = p.me().get_actor_location()
            o = min(men, key=lambda q: (q.get_actor_location() - at).length()).get_actor_location() - at
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=unreal.MathLibrary.conv_vector_to_rotator(o).yaw))
            f.fighter().press(unreal.DHFightInput.HEAVY if G['n'] % 3 == 0 else unreal.DHFightInput.LIGHT)


def run(steps, end):
    G.clear()
    go(sorted([(2.5, lambda: f.put(p.me(), 0, 0, 0)), (2.6, lambda: m.strong(True)), (2.7, lambda: G.update(hook=unreal.register_slate_post_tick_callback(watch)))] + steps
        + [(end, lambda: say(str(nerves().report()))), (end + .1, m.gone), (end + .2, lambda: (unreal.unregister_slate_post_tick_callback(G.pop('hook')), m.strong(False)))], key=lambda q: q[0]))


def fire():
    run([(6, m.lay('rifles', 8))] + tape('fire', 12)(9) + [(29.5, lambda: (say('most %.2f, over .6 for %.0f %% of the time' % (G.get('top', 0), 100 * G.get('over', 0) / max(G.get('all', 1), 1))),
        check(G.get('top', 0) > .25, 'under fire she feels it: %.2f' % G.get('top', 0)), check(num('warnings') > 0, 'warned before precise shots: %d' % num('warnings')),
        check(num('shortest') >= .85 or not num('warnings'), 'the shortest warning: %.2f s' % num('shortest'))))], 30)


def blows():
    def told():
        r = str(nerves().report()).split('|')[1]
        kinds = re.findall(r'(\w+)/(\w+) (\d+)', r)
        check(sum(int(k[2]) for k in kinds) > 8, 'blows heard: ' + r)
        check(len({k[0] for k in kinds}) > 2, 'different things strike: ' + ' '.join(sorted({k[0] for k in kinds})))
        check(len({k[1] for k in kinds}) > 1, 'they meet different things: ' + ' '.join(sorted({k[1] for k in kinds})))
        check(num('held at most') <= .19, 'held still for at most %.2f s in a second' % num('held at most'))
    run([(6, m.lay('blades', 6)), (8, lambda: G.update(do='fights'))] + tape('blows', 8)(9) + [(q, p.shot('impact_blow_%d_' % q)) for q in (11, 14, 17)] + [(21, lambda: G.update(do='')), (21.2, told)], 22)


fire.long, blows.long = 200, 200
TESTS = [fire, blows]


STAGES = (('all', ''), ('noeq', 'au.DisableSubmixEffectEQ'), ('nohold', 'au.Submix.Effects.DynamicsProcessor.Bypass'), ('noecho', 'au.DisableReverbSubmix'), ('bare', 'au.BypassAllSubmixEffects'))


def stages():
    """eight guns, recorded with one stage of the sound switched off at a time: where does it get louder than the limiter lets it?"""
    steps = [(6, m.lay('rifles', 8))]
    for k, (name, var) in enumerate(STAGES):
        t = 9 + 7 * k
        steps += tape('stage_' + name, 5)(t) + ([(t - .5, lambda v=var: p.cmd(v + ' 1')), (t + 5.5, lambda v=var: p.cmd(v + ' 0'))] if var else [])
    run(sorted(steps, key=lambda q: q[0]), 45)


stages.long = 260


def holders():
    """a limiter of our own on top, set very low (-20 dB = 0.10): which way of setting it really holds? Nothing louder than 0.12 may be left"""
    E = unreal
    made = []
    def add(**kw):
        def f():
            d = E.SubmixEffectDynamicsProcessorPreset()
            s = E.SubmixEffectDynamicsProcessorSettings()
            base = dict(dynamics_processor_type=E.SubmixEffectDynamicsProcessorType.LIMITER, peak_mode=E.SubmixEffectDynamicsPeakMode.PEAK, link_mode=E.SubmixEffectDynamicsChannelLinkMode.PEAK,
                threshold_db=-20.0, ratio=20.0, knee_bandwidth_db=0.0, look_ahead_msec=0.5, attack_time_msec=0.02, release_time_msec=120.0, input_gain_db=0.0, output_gain_db=0.0)
            base.update(kw)
            for k, v in base.items():
                s.set_editor_property(k, v)
            d.set_settings(s)
            made.append(d)
            E.AudioMixerLibrary.add_master_submix_effect(p.world(), d)
        return f
    def drop():
        if made:
            E.AudioMixerLibrary.remove_master_submix_effect(p.world(), made.pop())
    ways = (('mine', {}), ('knee', dict(knee_bandwidth_db=2.0)), ('slow', dict(attack_time_msec=1.0, look_ahead_msec=3.0)), ('average', dict(link_mode=E.SubmixEffectDynamicsChannelLinkMode.AVERAGE)),
        ('squeeze', dict(dynamics_processor_type=E.SubmixEffectDynamicsProcessorType.COMPRESSOR)))
    steps = [(6, m.lay('rifles', 8))]
    for k, (name, kw) in enumerate(ways):
        t = 9 + 5 * k
        steps += [(t - .4, add(**kw)), (t + 4.2, drop)] + tape('hold_' + name, 4)(t)
    run(sorted(steps, key=lambda q: q[0]), 36)


holders.long = 100


def layers():
    """on top of the game's own two (compressor, then limiter at -4 dB with 3 dB more put in): what is wrong with them? With one that works nothing over 0.64 is left"""
    E = unreal
    made = []
    def lay(*all):
        def f():
            for kw in all:
                d = E.SubmixEffectDynamicsProcessorPreset()
                s = E.SubmixEffectDynamicsProcessorSettings()
                base = dict(dynamics_processor_type=E.SubmixEffectDynamicsProcessorType.LIMITER, peak_mode=E.SubmixEffectDynamicsPeakMode.PEAK, link_mode=E.SubmixEffectDynamicsChannelLinkMode.PEAK,
                    threshold_db=-4.0, ratio=20.0, knee_bandwidth_db=0.0, look_ahead_msec=0.5, attack_time_msec=0.02, release_time_msec=120.0, input_gain_db=0.0, output_gain_db=0.0)
                base.update(kw)
                for k, v in base.items():
                    s.set_editor_property(k, v)
                d.set_settings(s)
                made.append(d)
                E.AudioMixerLibrary.add_master_submix_effect(p.world(), d)
        return f
    def drop():
        while made:
            E.AudioMixerLibrary.remove_master_submix_effect(p.world(), made.pop())
    squeeze = dict(dynamics_processor_type=E.SubmixEffectDynamicsProcessorType.COMPRESSOR, peak_mode=E.SubmixEffectDynamicsPeakMode.ROOT_MEAN_SQUARED, link_mode=E.SubmixEffectDynamicsChannelLinkMode.AVERAGE,
        threshold_db=-15.0, ratio=2.6, knee_bandwidth_db=8.0, look_ahead_msec=0.0, attack_time_msec=14.0, release_time_msec=190.0)
    ways = (('asis', ()), ('plain', ({},)), ('plus3', (dict(input_gain_db=3.0),)), ('both', (squeeze, dict(input_gain_db=3.0))), ('low', (dict(threshold_db=-20.0),)), ('asis2', ()))
    steps = [(6, m.lay('rifles', 8))]
    for k, (name, all) in enumerate(ways):
        t = 9 + 5 * k
        steps += [(t - .4, lay(*all)), (t + 4.2, drop)] + tape('layer_' + name, 4)(t)
    run(sorted(steps, key=lambda q: q[0]), 41)


layers.long = 110
