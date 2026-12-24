"""dh_sea.py -- the sea in the engine: the brushes that draw the waves, the paint of the water, the rain, the net. Never while the game plays.

    import dh_sea; dh_sea.materials(); dh_sea.meshes()

The text of every shader stands in ArtCollection/Tools/dh_sea/sea.hlsl, the waves in waves.py beside it; the page study.py shows the same without the engine.
What the game sets every frame: DHSea.cpp."""
import importlib
import json
import os
import re
import sys
import unreal
from dhkit import *
import dh_city
import dh_materials as dm
import dh_night

HERE = os.path.join(dh_city.PROJ, 'ArtCollection', 'Tools', 'dh_sea')
sys.path.insert(0, HERE) if HERE not in sys.path else None
import waves
importlib.reload(waves)
SEA = ROOT + '/Sea'
MP = unreal.MaterialProperty
F1, F2, F3, F4 = (getattr(unreal.CustomMaterialOutputType, 'CMOT_FLOAT%d' % i) for i in (1, 2, 3, 4))


def parts():
    p = re.split(r'(?m)^//# (\w+)$', open(os.path.join(HERE, 'sea.hlsl'), encoding='utf-8').read())
    d = dict(zip(p[1::2], p[2::2]))
    # the pictures of the waves are read with the sampler of the ground: it looks along slanting surfaces
    return {k: re.sub(r'\b([AB][012])Sampler\b', 'Material.Wrap_WorldGroupSettings', v) for k, v in d.items()}


def _plain(name, many=False):
    m = new_material(name, SEA)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    return m, dm.M(m)


def _picture(g, name):
    return g.node(unreal.MaterialExpressionTextureObjectParameter, parameter_name=name, texture=dm.tex('T_DH_PaintNoise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, group='Pictures')


def _more(e, outs):
    o_ = []
    for n, t in outs:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', n)
        o.set_editor_property('output_type', t)
        o_.append(o)
    e.set_editor_property('additional_outputs', o_)


def brushes():
    P = parts()['FIELD']
    for b, (side, short, long, many, power) in enumerate(waves.BANDS):
        n = len(waves.table(b))
        code = waves.text(b) + '\n' + P.replace('WINDWAVES', str(many)).replace('NUM', str(n))
        for what in ('Move', 'Slope'):
            m, g = _plain('M_DH_Sea%s%d' % (what, b))
            m.set_editor_property('allow_negative_emissive_color', True)
            uv = g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=0)
            ins = [('UV', uv), ('Now', g.sp('Now', 0)), ('Wind', g.sp('Wind', 11)), ('Swell', g.sp('Swell', 1.8)), ('High', g.sp('High', 1.35)), ('Chop', g.sp('Chop', 1.25)), ('Side', g.const(side))]
            if what == 'Move':
                c = 'float Before = 0.0, Stay = 0.0, Breaks = 0.5;\n' + code + '\nreturn D;'
            else:
                ins += [('Stay', g.sp('Stay', 0.99)), ('Breaks', g.sp('Breaks', 0.76)), ('Old', _picture(g, 'Old'))]
                c = 'float Before = Texture2DSampleLevel(Old, OldSampler, UV, 0).z;\n' + code + '\nreturn float3(S, white);'
            g.out(g.custom(c, ins, desc='DH Sea ' + what), MP.MP_EMISSIVE_COLOR)
            g.done()


TURN = 'float2 along = Turn.xy, across = float2(-Turn.y, Turn.x);\n'
LS = '\n#define L0 %.1f\n#define L1 %.1f\n#define L2 %.1f\n' % tuple(b[0] for b in waves.BANDS)
OFF = '\n#undef L0\n#undef L1\n#undef L2\n'

# Everything of the sea is put 22 km away along the line of sight, near before far: beyond 22 km the paint pass leaves a picture alone, as it does the sky, and does
# not lay the haze of the desert over the water. On the screen nothing moves by that.
PLACE = TURN + r'''
float3 p = float3(At + Slip + Heave.xy, Heave.z);
float3 d = ObjPos + float3(along * p.x + across * p.y, p.z) * 100.0 - CamPos;
float l = max(length(d), 1.0);
return CamPos + d / l * (2203000.0 + 22000.0 * l / (l + 300000.0)) - WP;
'''


def water():
    P = parts()
    look = json.load(open(os.path.join(HERE, 'states.json'), encoding='utf-8'))['water']
    m, g = _plain('M_DH_Sea')
    m.set_editor_property('two_sided', True)
    noise, wp, cam, obj = g.tobj('T_DH_PaintNoise'), g.wp(), g.cam(), g.objpos()
    bare = g.node(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    # what a vector parameter gives without its name is three numbers: the fourth is asked for by itself
    four = lambda name, d: (lambda v: g.custom('return float4(V, A);', [('V', v), ('A', (v, 'A'))], F4, name))(g.vp(name, d))
    turn, hangs, flow, ship = g.vp('Turn', (1, 0, 0, 0)), g.vp('Hangs', (0, 0, 370, 0)), four('Flow', (0, 0, 0, 0)), four('Ship', (0, 0, 1, 0))
    A = [('A%d' % b, _picture(g, 'A%d' % b)) for b in range(3)]
    B = [('B%d' % b, _picture(g, 'B%d' % b)) for b in range(3)]
    lift = g.custom('float2 Net = (WP.xy - ObjPos.xy) / 100000.0;\nfloat3 Eye = Hangs;' + LS + P['RING'] + 'float2 X = at - FlowNow.xy;\n' + P['HEAVE'] + OFF + 'At = at;\nreturn heave;',
                    [('WP', bare), ('ObjPos', obj), ('Hangs', hangs), ('FlowNow', flow), ('Coarse', g.sp('Coarse', 1)), ('Noise', noise)] + A, desc='DH Sea Lift')
    _more(lift, [('At', F2)])
    place = lambda slip: g.custom(PLACE, [('WP', bare), ('ObjPos', obj), ('CamPos', cam), ('Turn', turn), ('At', (lift, 'At')), ('Heave', (lift, 'return')), ('Slip', slip)], desc='DH Sea Place')
    none = g.node(unreal.MaterialExpressionConstant2Vector, r=0.0, g=0.0)
    # a frame ago the same water lay where the flight has carried it away from since
    was = g.custom('return FlowNow.zw;', [('FlowNow', flow)], F2, 'DH Sea Slip')
    sw = g.node(unreal.MaterialExpressionPreviousFrameSwitch)
    g.link(place(none), sw, 'Current Frame')
    g.link(place(was), sw, 'Previous Frame')
    g.out(sw, MP.MP_WORLD_POSITION_OFFSET)
    vi = g.node(unreal.MaterialExpressionVertexInterpolator)
    g.link((lift, 'return'), vi)
    code = TURN + r'''
float3 v = normalize(WP - CamPos);
float3 V = float3(dot(v.xy, along), dot(v.xy, across), v.z);
float3 e = (CamPos - ObjPos) * 0.01;
float3 Eye = float3(dot(e.xy, along), dot(e.xy, across), e.z);
float3 SunDir = float3(dot(SunAt.xy, along), dot(SunAt.xy, across), SunAt.z);
float3 D = Heave;
float Up = Heave.z;
float Dist = min((Eye.z - Up) / max(-V.z, 0.00001), 200000.0);
float2 Flow = FlowNow.xy;
float2 X = Eye.xy + V.xy * Dist - Heave.xy - Flow;
float3 SunColour = float3(1.0, 0.922, 0.716) * HazeSun * 1.15;
''' + LS + P['LIGHT'] + P['PAINT'] + OFF + 'return max(c, 0.0);'
    ins = [('WP', wp), ('CamPos', cam), ('ObjPos', obj), ('Turn', turn), ('FlowNow', flow), ('Heave', vi), ('Noise', noise), ('SunAt', g.mpc('SunDir')), ('Loss', g.vp('Loss', (.004, .006, .006, 0))), ('Ship', ship)] + B
    ins += [(k, g.sp(k, d)) for k, d in (('Wind', 11), ('Heavy', 2), ('Gloom', 0), ('Clear', 15000), ('ShipHigh', -100000))]
    ins += [('Haze', g.mpc('HazeColor')), ('HazeSun', g.mpc('HazeSunColor')), ('Zenith', g.mpc('SkyZenith')), ('SkyMid', g.mpc('SkyMid')), ('Horizon', g.mpc('SkyHorizon')), ('Glow', g.mpc('SunGlow')), ('Day', dh_night.ask(g, 'CloudTint'))]
    ins += [(k, g.vp(k, dm.lin(h), 'Colours')) for k, h in look.items()]
    g.out(g.custom(code, ins, desc='DH Sea Paint'), MP.MP_EMISSIVE_COLOR)
    g.done()


def rain():
    P = parts()
    m, g = _plain('M_DH_SeaRain')
    # thin washes over the picture, not things in it: the paint pass would draw ink round every drop
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('two_sided', True)
    e = g.custom('float3 V = normalize(WP - CamPos), Rt = ResolvedView.ViewRight, Up = ResolvedView.ViewUp, Fw = ResolvedView.ViewForward;\nfloat2 Aft = AftAt.xy;\n' + P['RAIN'] + 'Drawn = drawn;\nreturn c;', [('WP', g.wp()), ('CamPos', g.cam()), ('AftAt', g.vp('Aft', (0, 1, 0, 0))), ('Falls', g.sp('Falls', 0)), ('Wet', g.sp('Wet', 1)), ('Near', g.sp('Near', 0)), ('Haze', g.mpc('HazeColor')), ('Day', dh_night.ask(g, 'CloudTint'))], desc='DH Sea Rain')
    _more(e, [('Drawn', F1)])
    g.out((e, 'return'), MP.MP_EMISSIVE_COLOR)
    g.out((e, 'Drawn'), MP.MP_OPACITY)
    g.done()


# as the water: beyond the 22 km from which on the paint pass leaves a picture alone, behind the sea and before the dome of the sky
ABOVE = '''
float3 d = WP - CamPos;
return d / max(length(d), 1.0) * 2229000.0 - d;
'''


def ceil():
    """the lid of cloud over a storm; the egg of the white shell wears it, hung round the eye"""
    P = parts()
    look = json.load(open(os.path.join(HERE, 'states.json'), encoding='utf-8'))['ceil']
    m, g = _plain('M_DH_SeaCeil')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)
    wp, cam = g.wp(), g.cam()
    bare = g.node(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    g.out(g.custom(ABOVE, [('WP', bare), ('CamPos', cam)], desc='DH Sea Above'), MP.MP_WORLD_POSITION_OFFSET)
    code = 'float3 v = normalize(WP - CamPos);\n' + TURN + 'float3 V = float3(dot(v.xy, along), dot(v.xy, across), v.z);\nfloat2 At = AtNow.xy, FlashAt = FlashNow.xy;\n' + P['CEIL'] + 'Drawn = drawn;\nreturn max(c, 0.0);'
    ins = [('WP', wp), ('CamPos', cam), ('Turn', g.vp('Turn', (1, 0, 0, 0))), ('AtNow', g.vp('At', (0, 0, 0, 0))), ('FlashNow', g.vp('FlashAt', (3000, 0, 0, 0))), ('Noise', g.tobj('T_DH_PaintNoise'))]
    ins += [(k, g.sp(k, d)) for k, d in (('High', 800), ('Cover', 1), ('Flash', 0))]
    ins += [('Haze', g.mpc('HazeColor')), ('HazeSun', g.mpc('HazeSunColor')), ('Day', dh_night.ask(g, 'CloudTint'))] + [(k, g.vp(k, dm.lin(h), 'Colours')) for k, h in look.items()]
    e = g.custom(code, ins, desc='DH Sea Ceil')
    _more(e, [('Drawn', F1)])
    g.out((e, 'return'), MP.MP_EMISSIVE_COLOR)
    g.out((e, 'Drawn'), MP.MP_OPACITY_MASK)
    g.done()


def pane():
    """rain on the inside of the ship's windows; the mesh of the panes wears it while it rains"""
    P = parts()
    m, g = _plain('M_DH_SeaPane')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    PS, VS, VT = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    lp = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=PS.TRANSFORMPOSSOURCE_WORLD, transform_type=PS.TRANSFORMPOSSOURCE_INSTANCE)
    g.link(g.wp(), lp)
    n = g.node(unreal.MaterialExpressionTransform, transform_source_type=VS.TRANSFORMSOURCE_WORLD, transform_type=VT.TRANSFORM_INSTANCE)
    g.link(g.vnorm(), n)
    e = g.custom('float3 Q = LP * 0.01;\n' + P['PANE'] + 'Drawn = drawn;\nreturn c;', [('LP', lp), ('N', n), ('Falls', g.sp('Falls', 0)), ('Wet', g.sp('Wet', 1)), ('Haze', g.mpc('HazeColor')), ('Day', dh_night.ask(g, 'CloudTint'))], desc='DH Sea Pane')
    _more(e, [('Drawn', F1)])
    g.out((e, 'return'), MP.MP_EMISSIVE_COLOR)
    g.out((e, 'Drawn'), MP.MP_OPACITY_MASK)
    g.done()


def materials():
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    brushes()
    water()
    rain()
    pane()
    ceil()
    return stats()


def stats():
    out = []
    for k in ['M_DH_Sea', 'M_DH_SeaRain', 'M_DH_SeaPane', 'M_DH_SeaCeil'] + ['M_DH_Sea%s%d' % (w, b) for w in ('Move', 'Slope') for b in range(3)]:
        s = mel.get_statistics(load(SEA + '/' + k))
        out.append((k, s.num_pixel_shader_instructions, s.num_vertex_shader_instructions, s.num_samplers))
    return out


def meshes():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    out = []
    for n in ('SM_DH_SeaNet', 'SM_DH_SeaNetWide'):
        o = dh_city._options(False)
        o.get_editor_property('static_mesh_import_data').set_editor_property('build_nanite', False)
        import_file(os.path.join(dh_city.PROJ, 'ArtCollection', 'Environment', 'Sea', 'Exports', n + '.fbx'), SEA, n, o)
        sm = load(SEA + '/' + n)
        sm.set_material(0, load(SEA + '/M_DH_Sea'))
        ns = sm.get_editor_property('nanite_settings')
        ns.set_editor_property('enabled', False)
        sm.set_editor_property('nanite_settings', ns)
        eal.save_loaded_asset(sm)
        b = sm.get_bounding_box()
        out.append((n, sm.get_num_triangles(0), round(b.max.x), round(b.max.y), round(b.max.z, 2)))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


# ---------------------------------------------------------------------------------------------- a look at it without the game
T = {}


def trial(shots, up=11660.0, size=256, isles=True):
    """The sea in the editor's world, high above the land, drawn once for each picture: [(name, state, eye above the water, yaw, pitch, fov, seconds)]. Pictures in
    Saved/Pics. Everything it makes is thrown away again."""
    import math
    import dh_scene as ds
    ds.SCRATCH = os.path.join(dh_city.PROJ, 'Saved', 'Pics')
    RL, ML = unreal.RenderingLibrary, unreal.MaterialLibrary
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    book = json.load(open(os.path.join(dh_city.PROJ, 'Content', 'DragonsHeaven', 'Data', 'sea.json'), encoding='utf-8'))
    states = {s['id']: s for s in book['states']}

    def picture():
        t = RL.create_render_target2d(w, size, size, unreal.TextureRenderTargetFormat.RTF_RGBA16F, unreal.LinearColor(0, 0, 0, 0), True)
        t.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP)
        t.set_editor_property('address_y', unreal.TextureAddress.TA_WRAP)
        return t

    dyn_ = lambda n: ML.create_dynamic_material_instance(w, load(ROOT + n))
    dyn = lambda n: ML.create_dynamic_material_instance(w, load(SEA + '/' + n))
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_object(load(SEA + '/SM_DH_SeaNet'), unreal.Vector(0, 0, up * 100), unreal.Rotator(), True)
    out, extra = [], []
    try:
        c = a.static_mesh_component
        spawn = lambda n, x, y, z, big, m: (lambda q: (extra.append(q), q.set_actor_scale3d(unreal.Vector(big, big, big)), q.static_mesh_component.set_editor_property('cast_shadow', False), m and q.static_mesh_component.set_material(0, m), q)[-1])(
            unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_object(load(ROOT + '/Ship/Meshes/' + n), unreal.Vector(x * 100, y * 100, z * 100), unreal.Rotator(), True))
        rocks = dyn_('/Ship/Materials/M_DH_ShipIsle') if isles else None
        if isles:
            for n, x, y, big in (('SM_DH_S_isle', 1500, 500, 1.6), ('SM_DH_S_isle_b', 2600, -700, 2.6), ('SM_DH_S_isle_c', 900, -420, 1.2), ('SM_DH_S_isle', 6400, 2600, 4.5)):
                spawn(n, x, y, up, big, rocks)
        lid = dyn('M_DH_SeaCeil') if eal.does_asset_exist(SEA + '/M_DH_SeaCeil') else None
        over = spawn('SM_DH_S_white', 0, 0, up + 300, 10., lid) if lid else None
        c.set_editor_property('bounds_scale', 26.0)
        c.set_editor_property('cast_shadow', False)
        look = dyn('M_DH_Sea')
        c.set_material(0, look)
        T.clear()
        T.update(A=[picture() for _ in range(3)], B=[picture() for _ in range(6)], look=look)
        for name, state, high, yaw, pitch, fov, secs in shots:
            s = states[state]
            turn, now, dt = 0, 40.0 + secs, 0.25
            for step in range(24):
                now += dt
                for b in range(3):
                    for what in ('Move', 'Slope'):
                        m = T.get((what, b)) or T.setdefault((what, b), dyn('M_DH_Sea%s%d' % (what, b)))
                        for k, x in (('Now', now), ('Wind', s['wind']), ('Swell', s['swell']), ('High', s['high']), ('Chop', s['chop']), ('Stay', math.exp(-dt / s['stay'])), ('Breaks', s['breaks'])):
                            m.set_scalar_parameter_value(k, x)
                        if what == 'Move':
                            RL.draw_material_to_render_target(w, T['A'][b], m)
                        else:
                            m.set_texture_parameter_value('Old', T['B'][2 * b + turn])
                            RL.draw_material_to_render_target(w, T['B'][2 * b + 1 - turn], m)
                turn = 1 - turn
            t = math.radians(book['windTo'])
            peak = 7.593 / max(s['wind'] ** 2, .5)
            loss = [sum((h * s['high'] * k * math.exp(-.625 * (peak / k) ** 2)) ** 2 * .5 for k, h in zip(q['number'], q['height'])) for q in book['bands']]
            for k, x in (('Turn', (math.cos(t), math.sin(t), 0, 0)), ('Hangs', (0, 0, high, 0)), ('Flow', (0, 0, 0, 0)), ('Loss', loss + [0]), ('Ship', (0, 0, 1, 0))):
                look.set_vector_parameter_value(k, unreal.LinearColor(*x))
            for k, x in (('Wind', s['wind']), ('Heavy', math.hypot(s['swell'], .021 * s['wind'] ** 2) * s['high'] * .5), ('Gloom', s['gloom']), ('Clear', s['clear']), ('ShipHigh', high - 30.), ('Coarse', 1.)):
                look.set_scalar_parameter_value(k, x)
            for b in range(3):
                look.set_texture_parameter_value('A%d' % b, T['A'][b])
                look.set_texture_parameter_value('B%d' % b, T['B'][2 * b + turn])
            if rocks:
                rocks.set_scalar_parameter_value('Gloom', s['gloom']), rocks.set_scalar_parameter_value('Clear', s['clear'])
            if over:
                over.set_actor_hidden_in_game(s['gloom'] < .12), over.set_is_temporarily_hidden_in_editor(s['gloom'] < .12)
                over.set_actor_location(unreal.Vector(0, 0, (up + high) * 100), False, True)
                for k, x in (('High', 1150. - high), ('Cover', s['gloom']), ('Flash', 0.)):
                    lid.set_scalar_parameter_value(k, x)
                lid.set_vector_parameter_value('Turn', unreal.LinearColor(math.cos(t), math.sin(t), 0, 0))
            out.append(ds.off(name, 0, 0, up + high, yaw, pitch, fov, above_ground=False))
    finally:
        for q in extra:
            q.destroy_actor()
        a.destroy_actor()
        T.clear()
    return out


def second():
    """the second round, 24 December: lighter storm water, thin rain, the lid of cloud, clouds that know of the storm, three rocks with surf. Two or three minutes, not in play"""
    import dh_ship
    importlib.reload(dh_ship)
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    water(), rain(), ceil()
    print('SEA', stats()[:4])
    try:
        print('SHIP', dh_ship.materials(['M_DH_ShipCloud', 'M_DH_ShipIsle']))
    finally:
        dh_ship.ONLY.clear()
    print('ISLES', dh_ship.meshes(['SM_DH_S_isle', 'SM_DH_S_isle_b', 'SM_DH_S_isle_c']))
