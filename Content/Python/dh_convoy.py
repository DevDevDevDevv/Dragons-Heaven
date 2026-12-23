"""The long dust behind fast machines, and the bands that ride about the desert (DHDust.cpp, DHConvoys.cpp).

M_DH_Cloud   one cloud: a square that turns to the eye, grows, rises, drifts with the wind and thins out with its age. Data of an instance:
             0 born, 1 lasts (s), 2 how wide it gets (cm), 3 a number of its own, 4 how thick, 5-7 its place
SM_DH_Cloud  the square

    import dh_convoy; dh_convoy.build()"""
from dhkit import *
import dh_materials as dm
import dh_night

FX = ROOT + '/FX'

PLACE = r'''
float age = max(Time - Born, 0), k = saturate(age / max(Lasts, 0.1));
float grow = lerp(0.14, 1.0, 1 - pow(1 - k, 2.6));
// far off they stand higher than they would: a bank of dust on the horizon is the first that is seen of a band
float away = smoothstep(500.0, 1500.0, length(CamPos.xy - float2(X, Y)) * 0.01);
float wide = Size * grow * (1 + 0.2 * away), high = wide * lerp(0.80, 0.62, k) * (1 + 0.95 * away);
float3 P = float3(X, Y, Z);
P.xy += WindDir.xy * age * (90.0 + 60.0 * Own) * smoothstep(0.0, 0.25, k);
P.z += high * 0.36 + Size * 0.26 * (1 - exp(-3.2 * k)) * (1 + 1.4 * away);
float3 v = normalize(CamPos - P), r = normalize(cross(float3(0, 0, 1), v)), u = cross(v, r);
P += r * (UV.x - 0.5) * wide + u * (0.5 - UV.y) * high;
return (k >= 1 || age <= 0) ? float3(X, Y, Z - 5000) - WP : P - WP;
'''

COMMON = r'''
float age = max(Time - Born, 0), k = saturate(age / max(Lasts, 0.1));
float2 p = UV * 2 - 1;
if (frac(Own * 7.0) > 0.5) p.x = -p.x;
// a piece of the storm's billows, another one for each cloud, seen with half closed eyes
float2 bq = float2(Own * 5.7, 0.52) + (p * 0.5 + 0.5) * float2(0.085, 0.34) + float2(age * 0.0006, 0);
float4 b1 = Texture2DSampleBias(StormTex, StormTexSampler, bq, 1.6), b2 = Texture2DSampleLevel(StormTex, StormTexSampler, bq, 5.0);
float open = b1.b * 0.5 + b2.b * 0.5;
'''

COLOUR = COMMON + r'''
float3 at = float3(X, Y, Z);
float d = length(at - CamPos) * 0.01;
float3 v = normalize(CamPos - at), r = normalize(cross(float3(0, 0, 1), v)), u = cross(v, r), s = normalize(SunDir.xyz);
if (frac(Own * 7.0) > 0.5) p.x = -p.x;
float2 n = ((b1.rg * 0.45 + b2.rg * 0.55) * 2 - 1) * 0.75 + float2(p.x, -p.y) * 0.62;
n = clamp(n, -0.72, 0.72);
float3 N = float3(n, sqrt(saturate(1 - dot(n, n))));
float up = 0.5 - p.y * 0.5;
// the sky's light first, then the sun's: three soft edged tones, as on the storm's wall
float sky = N.y * 0.45 + open * 0.55 + up * 0.42 - 0.18;
float3 c = lerp(DustD.rgb, DustC.rgb, smoothstep(0.10, 0.34, sky));
c = lerp(c, DustB.rgb, smoothstep(0.42, 0.62, sky) * 0.85);
float nl = dot(N, float3(dot(s, r), dot(s, u), dot(s, v))) + (open - 0.55) * 0.5 + (up - 0.4) * 0.25;
float sun = smoothstep(0.03, 0.14, s.z);
c = lerp(c, DustB.rgb, smoothstep(0.10, 0.26, nl) * sun * 0.8);
c = lerp(c, DustA.rgb, smoothstep(0.40, 0.56, nl) * sun * 0.92);
c *= FxTint.rgb * lerp(float3(1, 1, 1), LitTint.rgb, 0.35);
// seen against the sun its edges shine
float front = dot(s, v);
c += HazeSunColor.rgb * FxTint.rgb * pow(saturate(-front), 3.0) * 0.5 * smoothstep(0.45, 0.95, length(p));
// and it keeps its own light and shade, or it would be lost in the pale ground behind it
float away = smoothstep(500.0, 1500.0, d);
c = lerp(c, c * lerp(float3(0.60, 0.555, 0.53), float3(1.08, 1.09, 1.10), smoothstep(0.16, 0.66, sky + 0.35 * nl)), away);
float fog = min(1 - exp(-d * HazeDensity), lerp(0.62, 0.20, away));
return lerp(c, lerp(HazeColor.rgb, HazeSunColor.rgb, pow(saturate(-front), 4.0) * 0.6), fog);
'''

COVER = COMMON + r'''
float edge = 0.80 + (open - 0.55) * 0.75 + (b2.a - 0.5) * 0.15;
float soft = lerp(0.20, 0.50, k);
float a = 1 - smoothstep(edge - soft, edge + 0.10, length(p));
// it wears thin from the edges inward, and in holes
a = saturate(a * lerp(1.0, 0.50, k) - (1 - open) * 0.45 * k) * (1 - smoothstep(0.62, 1.0, k));
float3 at = float3(X, Y, Z);
float d = length(at - CamPos);
// the eye is not to stick in one, and near by it must stay possible to see who is in there
a *= smoothstep(600.0, 3400.0, d) * lerp(0.62, 1.0, smoothstep(5000.0, 16000.0, d)) * smoothstep(0.0, 0.7, age);
// inside the storm, and behind its wall, there is no telling this dust from the other
float al = dot(at.xy, March.xy) * 0.01;
a *= 1 - Wall * (dot(CamPos.xy, March.xy) * 0.01 > March.z && al < March.z ? 1.0 : 0.0);
// far off it is seen through more of itself
float away = smoothstep(50000.0, 150000.0, d);
return saturate(a * lerp(1.0, 1.45, away) * lerp(Thick, max(Thick, 0.92), away) * (1 - 0.75 * Storm)) * DF;
'''


def _data(g):
    return [(k, g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=v))
            for i, (k, v) in enumerate((('Born', 0.), ('Lasts', 60.), ('Size', 1000.), ('Own', 0.3), ('Thick', 1.), ('X', 0.), ('Y', 0.), ('Z', 0.)))]


def material():
    dm.MPC = load(ROOT + '/Materials/MPC_DH_Weather')
    m = dm.new_material('M_DH_Cloud', folder=FX, blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    g = dm.M(m)
    cam, now, uv, data = g.node(unreal.MaterialExpressionCameraPositionWS), g.node(unreal.MaterialExpressionTime), g.uv(0), _data(g)
    wp = g.node(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    base = [('UV', uv), ('CamPos', cam), ('Time', now)] + data
    MP = unreal.MaterialProperty
    g.out(g.custom(PLACE, base + [('WP', wp), ('WindDir', g.mpc('WindDir'))], desc='turns to the eye, grows, drifts'), MP.MP_WORLD_POSITION_OFFSET)
    storm = g.tobj('T_DH_StormWall', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    tones = [(k, g.vp(k, dm.lin(h), 'Dust')) for k, h in (('DustA', '#FDEBC4'), ('DustB', '#E4C592'), ('DustC', '#CFAA79'), ('DustD', '#AA886A'))]
    g.out(g.custom(COLOUR, base + tones + [('StormTex', storm), ('FxTint', dh_night.ask(g, 'FxTint'))] +
                   [(k, g.mpc(k)) for k in ('SunDir', 'LitTint', 'HazeColor', 'HazeSunColor', 'HazeDensity')], desc='three flat tones'), MP.MP_EMISSIVE_COLOR)
    fade = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=260.0)
    g.out(g.custom(COVER, base + [('StormTex', storm), ('DF', fade), ('Storm', g.mpc('Storm')), ('Wall', dh_night.ask(g, 'Wall')), ('March', dh_night.ask(g, 'March'))],
                   out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='thins out'), MP.MP_OPACITY)
    unreal.MaterialEditingLibrary.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    return g.done()


def mesh():
    path = FX + '/Meshes/SM_DH_Cloud'
    if not eal.does_asset_exist(path):
        eal.duplicate_asset('/Engine/BasicShapes/Plane', path)
    s = load(path)
    s.set_material(0, load(FX + '/M_DH_Cloud'))
    # a flat square on the ground counts as hidden by the ground from far off: it is to count as high as the cloud gets
    s.set_editor_property('positive_bounds_extension', unreal.Vector(0, 0, 110))
    s.set_editor_property('negative_bounds_extension', unreal.Vector(0, 0, 4))
    b = s.get_editor_property('body_setup')
    if b:
        b.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    eal.save_loaded_asset(s)
    return s


def build():
    material()
    return mesh()
