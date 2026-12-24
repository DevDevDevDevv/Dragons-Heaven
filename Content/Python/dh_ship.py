"""dh_ship.py -- the Imperial airship and its sky: imports the meshes of ArtCollection/Tools/dh_ship and makes their paints. Never while the game plays.

    import dh_ship; dh_ship.materials(); dh_ship.meshes(); dh_ship.sounds()        dh_ship.pin() makes the paint pass again (brush pinned to the ship)

M_DH_Ship is the paint of the city with one difference: everything in it that asks for the place in the world gets the place in the piece, since the ship
moves. The sky round the ship shines by itself (no light falls on it), so the paint pass leaves its colours alone and only adds haze."""
import glob
import os
import unreal
from dhkit import *
import dh_city
import dh_materials as dm
import dh_night
import dh_world_mat as wm

SRC = os.path.join(dh_city.PROJ, 'ArtCollection', 'Environment', 'Ship', 'Exports')
SHIP = ROOT + '/Ship'
MP = unreal.MaterialProperty
PS, VS = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource
SKIN = {'SM_DH_S_cloud_a': 'M_DH_ShipCloud', 'SM_DH_S_cloud_b': 'M_DH_ShipCloud', 'SM_DH_S_cloud_c': 'M_DH_ShipCloud', 'SM_DH_S_isle': 'M_DH_ShipIsle', 'SM_DH_S_sea': 'M_DH_ShipSea', 'SM_DH_S_white': 'M_DH_ShipWhite'}
SOFT = ('SM_DH_S_sea', 'SM_DH_S_white')                                       # these two are no Nanite: one is flat and huge, the other has holes that move


def _once(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('city paint changed, expected once: ' + a[:80])
    return s.replace(a, b)


def _local(g, what):
    e = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=PS.TRANSFORMPOSSOURCE_WORLD, transform_type=PS.TRANSFORMPOSSOURCE_INSTANCE)
    g.link(what, e)
    return e


def _hull():
    m = new_material('M_DH_Ship', SHIP + '/Materials')
    g = dm.M(m)
    n = g.node(unreal.MaterialExpressionTransform, transform_source_type=VS.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE)
    g.link(g.vnorm(), n)
    own = dict(N=n, WP=_local(g, g.wp()), CamPos=_local(g, g.cam()))
    ins = [(k, own.get(k, v)) for k, v in dh_city._city_inputs(g)]
    code = dh_city.CITY_CODE
    # it flies: no sand gathers at its feet, and only a little on its back
    code = _once(code, '(kind < 1.5 ? 0.25 : 0.62 + 0.30 * Settled) + skirt * (0.70 + 0.20 * Settled)', '(kind < 1.5 ? 0.25 : 0.20)')
    code = _once(code, '(1 - smoothstep(0.1, 1.2, LocalZ)) * step(-3.0, LocalZ) * 0.6', '0.0')
    e = g.custom(code, ins, desc='DH Ship Colour')
    more = []
    for name, kind in (('Own', 3), ('Nrm', 3), ('Rough', 1), ('Met', 1)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3 if kind == 3 else unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        more.append(o)
    e.set_editor_property('additional_outputs', more)
    back = g.node(unreal.MaterialExpressionTransform, transform_source_type=VS.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link((e, 'Nrm'), back)
    m.set_editor_property('tangent_space_normal', False)
    g.out((e, 'return'), MP.MP_BASE_COLOR)
    g.out((e, 'Own'), MP.MP_EMISSIVE_COLOR)
    g.flat_pbr()
    g.out((e, 'Rough'), MP.MP_ROUGHNESS)
    g.out((e, 'Met'), MP.MP_METALLIC)
    g.out(back, MP.MP_NORMAL)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()


CLOUD = r'''
float3 S = normalize(SunDir.xyz), n = normalize(N);
float4 a = Texture2DSample(PaintTex, PaintTexSampler, LP.xz * 0.01 / 90.0 + LP.y * 0.00006);
float4 b = Texture2DSample(PaintTex, PaintTexSampler, LP.xy * 0.01 / 34.0 + 0.3);
float up = saturate(LP.z / 5000.0);
float l = dot(n, S) * 0.62 + n.z * 0.34 + (up - 0.35) * 0.45 + (a.g - 0.5) * 0.42 + (b.r - 0.5) * 0.12;
float t1 = smoothstep(0.10, 0.125, l), t2 = smoothstep(0.52, 0.545, l);
float3 c = lerp(Low.rgb, Mid.rgb, t1);
c = lerp(c, Lit.rgb, t2);
c = lerp(c, Low.rgb * 0.90, smoothstep(-0.30, -0.33, l) * 0.8);
return c * lerp(CloudTint.rgb, 1, 0.0);
'''

SEA = r'''
float2 p = float2(WP.x, WP.y - Come) * 0.01;                             // metres; whatever is laid on repeats within 4000
float3 V = WP - CamPos; float dist = length(V) * 0.01; V /= dist * 100.0;
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, p / 1000.0);
float4 n2 = Texture2DSample(PaintTex, PaintTexSampler, p / 400.0 + 0.37);
float4 n3 = Texture2DSample(PaintTex, PaintTexSampler, p / float2(100.0, 250.0) + Time * float2(0.004, 0.002));
float3 c = lerp(Deep.rgb, Mid.rgb, smoothstep(0.44, 0.47, n1.g * 0.6 + n2.r * 0.4));
c = lerp(c, Pale.rgb, smoothstep(0.60, 0.63, n1.r * 0.5 + n2.g * 0.5) * 0.7);
// crests: short strokes across the wind, fewer the further off
float2 q = p / float2(40.0, 12.5);
q.x += 0.5 * fmod(abs(floor(q.y)), 2.0);
float2 qi = floor(q), qf = q - qi - 0.5;
float2 id = float2(fmod(fmod(qi.x, 100.0) + 100.0, 100.0), fmod(fmod(qi.y, 320.0) + 320.0, 320.0));
float2 r = frac(sin(float2(dot(id, float2(127.1, 311.7)), dot(id, float2(269.5, 183.3)))) * 43758.5453);
float life = sin(Time * (0.35 + 0.4 * r.y) + r.x * 40.0);
qf += (r - 0.5) * float2(0.5, 0.5);
qf.y += 0.10 * sin(qf.x * 6.0 + r.y * 6.0);
float crest = smoothstep(0.05, 0.02, abs(qf.y) + 0.10 * abs(qf.x)) * step(abs(qf.x), 0.36) * step(0.42 + 0.3 * n2.b, r.x) * smoothstep(0.1, 0.4, life);
c = lerp(c, Foam.rgb, crest * (1 - smoothstep(1500.0, 5200.0, dist)) * 0.9);
// the sun on it, broken into strokes
float3 R = reflect(V, normalize(float3((n3.rg - 0.5) * 0.22, 1)));
float sun = pow(saturate(dot(R, normalize(SunDir.xyz))), 60.0);
c = lerp(c, Foam.rgb * float3(1.05, 1.0, 0.88), smoothstep(0.25, 0.30, sun * (0.5 + n3.b)) * 0.75);
return c * CloudTint.rgb;
'''

WHITE = r'''
float3 d = WP - ObjPos;
float a = atan2(d.z, d.x) / 6.2831853;
float along = (d.y - Rush) * 0.01;
float4 n1 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 3.0, along / 400.0), 0);
float4 n2 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 7.0, along / 250.0) + 0.41, 0);
float4 n3 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 2.0, along / 1000.0) + 0.17, 0);
float tat = saturate((n1.g * 0.55 + n2.r * 0.25 + n3.b * 0.35 - 0.36) * 2.6);
Hole = step(tat, Cover * 1.12 - 0.04);
float3 c = lerp(Mid.rgb, Lit.rgb, smoothstep(0.40, 0.44, n1.r * 0.5 + n2.g * 0.2 + n3.g * 0.3 + d.z / 60000.0));
c = lerp(c, Low.rgb, smoothstep(0.62, 0.65, n1.b * 0.6 + n3.r * 0.4 - d.z / 50000.0) * 0.55);
return c * CloudTint.rgb;
'''

ISLE = r'''
float3 S = normalize(SunDir.xyz), n = normalize(N);
float4 a = Texture2DSample(PaintTex, PaintTexSampler, LP.xz * 0.01 / 70.0 + LP.y * 0.00009);
float l = dot(n, S) + (a.g - 0.5) * 0.35;
float z = LP.z * 0.01;
float3 c = lerp(Low.rgb, Mid.rgb, smoothstep(0.12, 0.15, l));
c = lerp(c, Lit.rgb, smoothstep(0.58, 0.61, l));
c = lerp(c, c * 0.82, step(0.62, frac(z / 17.0 + a.r * 0.8)) * 0.6);
c = lerp(c, float3(0.40, 0.47, 0.27), smoothstep(0.72, 0.80, n.z + (a.b - 0.5) * 0.4) * step(20.0, z) * 0.75);
c = lerp(c, float3(0.93, 0.96, 0.93), step(z + (a.r - 0.5) * 5.0, 1.2));
return c * CloudTint.rgb;
'''


def _shines(name, code, colours, extra, masked=False, many=True, hole=False):
    m = new_material(name, SHIP + '/Materials')
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    g = dm.M(m)
    ins = [(k, v(g)) for k, v in extra] + [('PaintTex', g.tobj('T_DH_PaintNoise')), ('CloudTint', dh_night.ask(g, 'CloudTint')), ('SunDir', g.mpc('SunDir'))] + [(k, g.vp(k, dm.lin(h), 'Colours')) for k, h in colours]
    e = g.custom(code, ins, desc=name)
    if hole:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', 'Hole')
        o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        e.set_editor_property('additional_outputs', [o])
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        g.out((e, 'Hole'), MP.MP_OPACITY_MASK)
        g.out((e, 'return'), MP.MP_EMISSIVE_COLOR)
    else:
        g.out(e, MP.MP_EMISSIVE_COLOR)
    if many:
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()


def materials():
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    _hull()
    lp, n = lambda g: _local(g, g.wp()), lambda g: g.vnorm()
    wp, cam, obj = lambda g: g.wp(), lambda g: g.cam(), lambda g: g.objpos()
    now = lambda g: g.node(unreal.MaterialExpressionTime)
    white = [('Lit', '#FBF6E8'), ('Mid', '#D5E3E6'), ('Low', '#9FBCCB')]
    _shines('M_DH_ShipCloud', CLOUD, white, [('LP', lp), ('N', n)])
    _shines('M_DH_ShipIsle', ISLE, [('Lit', '#D9C39A'), ('Mid', '#A98C72'), ('Low', '#5F6B7C')], [('LP', lp), ('N', n)])
    _shines('M_DH_ShipSea', SEA, [('Deep', '#1F6F86'), ('Mid', '#2F8C9C'), ('Pale', '#5FB3B2'), ('Foam', '#F2F6EA')], [('WP', wp), ('CamPos', cam), ('Time', now), ('Come', lambda g: g.sp('Come', 0.0))], many=False)
    _shines('M_DH_ShipWhite', WHITE, white, [('WP', wp), ('ObjPos', obj), ('Cover', lambda g: g.sp('Cover', 0.0)), ('Rush', lambda g: g.sp('Rush', 0.0))], many=False, hole=True)
    return [(k, s.num_pixel_shader_instructions, s.num_samplers) for k in ('M_DH_Ship', 'M_DH_ShipCloud', 'M_DH_ShipIsle', 'M_DH_ShipSea', 'M_DH_ShipWhite') for s in [mel.get_statistics(load(SHIP + '/Materials/' + k))]]


def meshes(only=None):
    ns = only or [os.path.basename(f)[:-4] for f in sorted(glob.glob(os.path.join(SRC, '*.fbx')))]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    out = []
    for n in ns:
        path = SHIP + '/Meshes/' + n
        old = load(path) if eal.does_asset_exist(path) else None
        d = old and old.get_editor_property('asset_import_data')
        if isinstance(d, unreal.FbxStaticMeshImportData):
            d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
        o = dh_city._options(False)
        soft = n in SOFT
        o.get_editor_property('static_mesh_import_data').set_editor_property('build_nanite', not soft)
        import_file(os.path.join(SRC, n + '.fbx'), SHIP + '/Meshes', n, o)
        sm = load(path)
        if not sm:
            out.append((n, 'MISSING'))
            continue
        sm.set_material(0, load(SHIP + '/Materials/' + SKIN.get(n, 'M_DH_Ship')))
        ns_ = sm.get_editor_property('nanite_settings')
        ns_.set_editor_property('enabled', not soft)
        if n not in SKIN:
            # shots and feet meet the simplified shape: it must keep its windows and doors
            ns_.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
            ns_.set_editor_property('fallback_percent_triangles', 1.0 if sm.get_num_triangles(0) < 5000 else 0.30)
        sm.set_editor_property('nanite_settings', ns_)
        sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(sm)
        b = sm.get_bounding_box()
        out.append((n, sm.get_num_triangles(0), [round(q / 100, 1) for q in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


def sounds():
    import dh_sounds
    dh_sounds.build(dh_sounds.SHIP)


def pin():
    dh_night.params()
    m = wm.make_pp_world()
    s = mel.get_statistics(load(ROOT + '/Materials/PP_DH_PaintWorld'))
    return s.num_pixel_shader_instructions, s.num_samplers
