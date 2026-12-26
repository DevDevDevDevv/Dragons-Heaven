"""What the war machines' blasts, shots and beams, and Dragon's Fire, are drawn with: meshes, materials and Niagara systems.
The names are the ones DHBlast, DHMechWeapon, DHMech and DHDragonsFire ask for.

    import dh_blast; dh_blast.meshes(); dh_blast.materials(); dh_blast.effects()
"""
import unreal
from dhkit import *
import dh_fx
import dh_fire
import dh_night
import dh_materials as dm
from dh_fx import Sys, F, Curve, _drift, mat, SAND, PALE, DUST, ALPHA, GROW, SPEED_MIN, SPEED_MAX, FADE, FADE_FAST
from dh_fire import one, burst_cone, cone, HOT, HOT_SLOW, SMOKE, SOOT, W1
from dh_materials import M, new_material, lin, MEL, MP

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/FX/Exports/'
FXD = ROOT + '/FX'
F1, F3, F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4
BM, SM, MU = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialUsage

# ---------------------------------------------------------------------------------------------- materials
# value noise in three dimensions, for things that turn and travel and have no texture space of their own
NOISE = r'''
struct DHN
{
  float h(float3 p) { p = frac(p * 0.3183099 + float3(0.1, 0.17, 0.13)); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x)
  {
    float3 i = floor(x), f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z);
  }
  float f3(float3 x) { return n(x) * 0.55 + n(x * 2.1 + 7.3) * 0.29 + n(x * 4.3 + 3.1) * 0.16; }
};
DHN N;
'''

SMOKE_COL = r'''
// four coats of paint: sand thrown up, dust, smoke and soot; the folds between the billows a step darker
float3 c = lerp(Sand.rgb, Dust.rgb, smoothstep(0.10, 0.16, Tone));
c = lerp(c, Smoke.rgb, smoothstep(0.42, 0.50, Tone));
c = lerp(c, Soot.rgb, smoothstep(0.80, 0.90, Tone));
float n = N.f3(Lp * 5.0 + Seed * 31.0);
c = lerp(c * 0.74, c, smoothstep(0.30, 0.38, Fold + (n - 0.5) * 0.5));
c = lerp(c, c * 1.07, smoothstep(0.56, 0.60, n));
// what burns gives its own light and takes no paint
float h = Heat * 1.25 + (0.45 - Fold) * 0.35 + (n - 0.5) * 0.55 - 0.18;
return c * (1.0 - step(0.30, h) * step(0.02, Heat));
'''
SMOKE_HOT = r'''
float n = N.f3(Lp * 5.0 + Seed * 31.0);
float h = Heat * 1.25 + (0.45 - Fold) * 0.35 + (n - 0.5) * 0.55 - 0.18;
float3 c = float3(0.42, 0.095, 0.035);
c = lerp(c, float3(0.86, 0.190, 0.030), smoothstep(0.40, 0.43, h));
c = lerp(c, float3(1.00, 0.50, 0.090), smoothstep(0.58, 0.61, h));
c = lerp(c, float3(1.00, 0.86, 0.46), smoothstep(0.80, 0.84, h));
return c * step(0.30, h) * step(0.02, Heat);
'''
SMOKE_MASK = r'''
// worn through in ragged holes, the folds first
float n = N.f3(Lp * 3.6 + Seed * 17.0) * 0.8 + Fold * 0.2;
return 0.5 + (n - 0.12 - Wear * 0.80) * 4.0 + step(Wear, 0.001);
'''

WAVE_COL = r'''
float u = UV0.x, t = Age;
float n = N.f3(float3(u * 1.1, H * 1.6 - t * 1.7, Side * 3.0 + 2.0));
float s = N.f3(float3(u * 5.0, H * 0.9 - t * 2.4, 5.0));
float3 c = lerp(Low.rgb, Mid.rgb, smoothstep(0.18, 0.24, H + (n - 0.5) * 0.5));
c = lerp(c, High.rgb, smoothstep(0.58, 0.64, H + (n - 0.5) * 0.7));
// pen strokes that run up the face of it
c = lerp(c, Ink.rgb, smoothstep(0.62, 0.66, s) * (1 - smoothstep(0.55, 0.85, H)) * 0.55);
return c;
'''
WAVE_MASK = r'''
float n = N.f3(float3(UV0.x * 1.7, H * 2.1 - Age * 1.9, Prof * 4.0 + 9.0));
float top = smoothstep(0.45, 1.0, H);
// the crest is torn from the beginning, the back dissolves into dust, and all of it goes as it slows
float gone = 0.10 + top * 0.30 + Wear * Wear * 0.75 + (1 - Side) * (0.12 + 0.5 * Wear);
return 0.5 + (n - gone) * 5.0;
'''

CRATER_COL = r'''
float r = UV0.x, a = UV0.y;
float2 p = WP.xy * 0.01;
float n = N.f3(float3(p * 0.9, 1.0)), m = N.f3(float3(p * 3.3, 4.0));
float rays = N.f3(float3(cos(a) * 5.0, sin(a) * 5.0, 2.0));
float burn = V.r * (1 - Fill) + (n - 0.5) * 0.45 * step(0.02, V.r) + (rays - 0.5) * 0.7 * saturate(r - 0.3) * step(0.02, V.r);
float3 c = lerp(Sand.rgb, Deep.rgb, smoothstep(0.16, 0.22, burn));
c = lerp(c, Scorch.rgb, smoothstep(0.46, 0.52, burn));
c = lerp(c, Rim.rgb, smoothstep(0.42, 0.50, V.g + (m - 0.5) * 0.7));
c = lerp(c, Deep.rgb, smoothstep(0.66, 0.70, m) * 0.35 * saturate(V.g * 2));
float hot = Glow * V.r * 1.2 + (m - 0.5) * 0.9 - 0.42;
return c * (1 - step(0.18, hot) * step(0.01, Glow));
'''
CRATER_HOT = r'''
float m = N.f3(float3(WP.xy * 0.033, 4.0));
float hot = Glow * V.r * 1.2 + (m - 0.5) * 0.9 - 0.42;
float3 c = lerp(float3(0.55, 0.075, 0.02), float3(1.0, 0.42, 0.07), smoothstep(0.34, 0.38, hot));
c = lerp(c, float3(1.0, 0.85, 0.45), smoothstep(0.55, 0.60, hot));
return c * step(0.18, hot) * step(0.01, Glow);
'''
CRATER_MASK = r'''
float n = N.f3(float3(WP.xy * 0.011, 7.0));
return 0.5 + (V.a * 1.25 - smoothstep(0.55, 1.0, Fill) * 1.3 + (n - 0.62) * 0.9) * 3.0;
'''

BEAM = r'''
// flat light: a white heart, a coat of its colour, a thin torn edge; the glow round it falls away in two steps
float f = saturate(abs(dot(normalize(VN), normalize(Cam))));
float n = N.f3(float3(UV0.x * Len * 0.45 - T * 26.0, UV0.y * 6.0, T * 3.0));
if (Core > 0.5)
{
  float e = f + (n - 0.5) * 0.5;
  float a = smoothstep(0.16, 0.24, e) * saturate(Fade * 3.0);
  return float4(lerp(Tint.rgb, float3(1, 1, 0.94), smoothstep(0.55, 0.62, e)), a);
}
float g = f * f * (0.75 + 0.5 * n);
float a = (smoothstep(0.10, 0.75, g) * 0.42 + smoothstep(0.42, 0.50, g) * 0.16) * Fade;
return float4(Tint.rgb, a);
'''

BLADE = r'''
// what a fast blade leaves in the air: long strokes of a dry brush, whole at the point, torn away first near the hand
float n = N.f3(float3(UV0.y * 11.0, UV0.x * 1.3 + T * 3.0, 4.0)), fine = N.n(float3(UV0.y * 46.0, UV0.x * 2.0, 9.0));
float life = lerp(0.30, 1.0, smoothstep(0.0, 0.85, UV0.y)) + (n - 0.5) * 0.55 + (fine - 0.5) * 0.18;
float a = smoothstep(0.0, 0.05, life - UV0.x) * smoothstep(0.0, 0.10, UV0.y);
float rim = smoothstep(0.86, 0.90, UV0.y) * step(UV0.x, 0.75);
float3 cold = lerp(float3(0.93, 0.88, 0.74), float3(1.0, 0.98, 0.90), rim);
float3 hot = lerp(float3(1.0, 0.42, 0.13), float3(1.0, 0.86, 0.48), max(rim, step(UV0.x, 0.22)));
return float4(lerp(cold, hot, smoothstep(0.25, 0.60, Glow)), a * lerp(0.50, 0.92, rim) * (1.0 - UV0.x * 0.45));
'''

DOME_WPO = r'''
// the edge of the burst is torn: long spikes and bays, never the same from one instant to the next
float3 d = normalize(VN);
float big = N.f3(d * 3.2 + Age * 0.35), small = N.n(d * 13.0 + Age * 2.2);
float spike = pow(saturate(N.n(d * 7.0 - Age * 0.9)), 5.0);
return d * Rad * ((big - 0.5) * 0.34 + (small - 0.5) * 0.07 + spike * 0.55);
'''
DOME_COL = r'''
float3 d = normalize(VN);
float f = saturate(dot(d, normalize(Cam)));
float n = N.f3(d * 6.0 + Age * 0.8);
float e = f + (n - 0.5) * 0.7;
float3 c = lerp(float3(0.46, 0.40, 1.0), float3(1.0, 0.80, 0.42), smoothstep(0.10, 0.15, e));
c = lerp(c, float3(1.0, 0.94, 0.66), smoothstep(0.24, 0.29, e));
c = lerp(c, float3(1.0, 1.0, 0.90), smoothstep(0.52, 0.57, e - Wear * 0.5));
// as it dies the light goes out of it from the holes outward
return lerp(c, c * float3(1.0, 0.55, 0.30), smoothstep(0.45, 0.50, Wear + (0.5 - n) * 0.6));
'''
DOME_MASK = r'''
float n = N.f3(normalize(VN) * 5.0 + float3(0, 0, -Age * 0.7));
return 0.5 + (n - 0.10 - Wear * 0.82) * 5.0 + step(Wear, 0.001);
'''
HALO = r'''
float3 d = normalize(VN);
float f = abs(dot(d, normalize(Cam)));
float n = N.f3(d * 4.0 + Age * 0.5);
float g = pow(f, 1.7) * (0.7 + 0.6 * n);
float a = (smoothstep(0.02, 0.9, g) * 0.55 + smoothstep(0.34, 0.40, g) * 0.13) * pow(1 - Wear, 1.4) * 0.9;
return float4(lerp(float3(0.13, 0.10, 0.95), float3(0.55, 0.50, 1.0), smoothstep(0.35, 0.8, g)), a);
'''
SHOCK = r'''
float f = abs(dot(normalize(VN), normalize(Cam)));
float e = pow(1 - f, 5.0);
return float4(float3(1.0, 0.97, 0.86), (smoothstep(0.10, 0.9, e) * 0.35 + smoothstep(0.5, 0.6, e) * 0.25) * pow(1 - Wear, 1.5));
'''


BILLOW = r'''
// one sprite is a whole knot of billows: a dozen balls that hide one another, lit from the upper left whatever way the sprite is turned
float2 p = UV - 0.5;
float2 up = -normalize(ddy(UV) + 1e-6), side = float2(up.y, -up.x);
float a = PC.a, age = 1.0 - saturate(a * 1.6);
float top = -1, edge = 1; float2 nn = 0; float who = 0;
for (int i = 0; i < 12; ++i)
{
  float h = frac(sin((i + 1) * 12.9898 + Rnd * 78.233) * 43758.5453), k = frac(h * 57.31), m = frac(h * 131.7);
  float ang = i * 2.39996 + Rnd * 6.283;
  float ro = i == 0 ? 0.0 : (0.15 + 0.12 * k);
  float r = (i == 0 ? 0.24 : lerp(0.10, 0.185, m)) * (1.0 - 0.75 * age * k);
  float2 d = p - float2(cos(ang), sin(ang)) * ro;
  float q = dot(d, d) / (r * r);
  if (q < 1)
  {
    float z = sqrt(1 - q) * r + (i == 0 ? 0.05 : 0.09 * h);
    if (z > top) { top = z; edge = 1 - sqrt(q); nn = d / r; who = h; }
  }
}
if (top < 0) return float4(0, 0, 0, 0);
float3 n = float3(dot(nn, side), dot(nn, up), sqrt(saturate(1 - dot(nn, nn))));
float2 whole = float2(dot(p, side), dot(p, up)) * 1.5;
float l = dot(n, normalize(float3(-0.55, 0.70, 0.40))) * 0.75 + dot(whole, float2(-0.5, 0.75)) * 0.9 + (who - 0.5) * 0.16;
float3 c = lerp(PC.rgb * float3(0.70, 0.60, 0.53), PC.rgb * float3(0.88, 0.82, 0.76), smoothstep(-0.14, -0.10, l));
c = lerp(c, PC.rgb * 1.05, smoothstep(0.24, 0.28, l));
// the brush line where one ball lies over the next
c = lerp(c, PC.rgb * float3(0.56, 0.45, 0.37), (1 - smoothstep(0.025, 0.055, edge)) * 0.75);
// it is worn away ball by ball, not faded
float w = saturate(a * 2.4);
float gone = step(who * 0.75 + 0.10 * length(nn), w);
return float4(c, gone * lerp(0.80, 0.97, w));
'''
JET_WPO = r'''
float u = UV0.x;
float n = N.n(float3(u * 3.0 - T * 17.0, Seed * 9.0, T * 5.0)) - 0.5;
float r = lerp(0.62, 1.0, smoothstep(0.0, 0.16, u)) * pow(saturate(1.0 - u), 0.62) * (1.0 + n * 0.55 * u);
return normalize(VN) * Rad * (r - 1.0);
'''
JET_COL = r'''
float u = UV0.x, f = saturate(dot(normalize(VN), normalize(Cam)));
float n = N.f3(float3(u * 3.4 - T * 11.0, UV0.y * 7.0, Seed * 9.0));
float h = (1.0 - u) * 0.85 + f * 0.35 + (n - 0.5) * 0.8;
float3 c = lerp(float3(0.72, 0.10, 0.02), float3(1.0, 0.40, 0.05), smoothstep(0.42, 0.46, h));
c = lerp(c, float3(1.0, 0.74, 0.25), smoothstep(0.68, 0.72, h));
return lerp(c, float3(1.0, 0.97, 0.80), smoothstep(0.92, 0.96, h));
'''
JET_MASK = r'''
float u = UV0.x;
float n = N.f3(float3(u * 4.2 - T * 13.0, UV0.y * 8.0, Seed * 9.0 + 3.0));
return 0.5 + (n + 0.62 - u * 1.05) * 4.0;
'''

SCAR_COL = r'''
float2 p = UV * 2 - 1;
float r = length(p), a = atan2(p.y, p.x);
float n = N.f3(float3(cos(a) * 2.6, sin(a) * 2.6, 3.0)) - 0.5;
float k = r + n * 0.42;
float3 c = lerp(float3(0.030, 0.024, 0.022), float3(0.115, 0.080, 0.060), step(0.34, k));
return lerp(c, float3(0.24, 0.17, 0.12), step(0.60, k));
'''
SCAR_MASK = r'''
float2 p = UV * 2 - 1;
float r = length(p), a = atan2(p.y, p.x);
float n = N.f3(float3(cos(a) * 2.6, sin(a) * 2.6, 3.0)) - 0.5;
float lick = pow(saturate(N.f3(float3(cos(a) * 7.0, sin(a) * 7.0, 9.0))), 2.0) * 0.42;
float k = r + n * 0.42 - lick;
float grit = N.f3(float3(p * 16.0, 1.0));
float m = (1 - smoothstep(0.62, 0.66, k)) * lerp(0.90, 0.55, step(0.34, k)) * step(grit * 0.5, 1.02 - k);
return m * (1 - smoothstep(0.90, 0.99, r)) * Fade;
'''




def materials(only=None):
    assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "stop the play session first"
    dm.MPC = dm.make_mpc()
    out = {}

    def begin(name, blend=BM.BLEND_MASKED, shading=SM.MSM_DEFAULT_LIT, two=False, usage=()):
        m = new_material(name, folder=FXD, blend=blend, shading=shading, two_sided=two)
        if blend == BM.BLEND_ADDITIVE or blend == BM.BLEND_TRANSLUCENT:
            m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
        for u in usage:
            MEL.set_material_usage(m, u)
        return M(m)

    def todo(n):
        return only is None or n in only

    def data(g, i, d=0.0):
        return g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=d)

    if todo('M_DH_Smoke'):
        g = begin('M_DH_Smoke', usage=(MU.MATUSAGE_INSTANCED_STATIC_MESHES,))
        lp = g.custom('return float3(A.x, B.x, A.y);', [('A', g.uv(0)), ('B', g.uv(1))], desc='place in the mesh')
        vc = g.node(unreal.MaterialExpressionVertexColor)
        heat, wear, tone, seed = (data(g, i) for i in range(4))
        ins = [('Lp', lp), ('Fold', (vc, 'R')), ('Heat', heat), ('Seed', seed)]
        g.out(g.custom(NOISE + SMOKE_COL, ins + [('Tone', tone), ('Sand', g.vp('Sand', lin('#EFD79A'))), ('Dust', g.vp('Dust', lin('#DDC193'))), ('Smoke', g.vp('Smoke', lin('#B7A08A'))),
                                                 ('Soot', g.vp('Soot', lin('#9C8676')))], desc='smoke paint'), MP.MP_BASE_COLOR)
        g.out(g.custom(NOISE + SMOKE_HOT, ins, desc='fire inside'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom(NOISE + SMOKE_MASK, [('Lp', lp), ('Fold', (vc, 'R')), ('Wear', wear), ('Seed', seed)], out_type=F1, desc='worn away'), MP.MP_OPACITY_MASK)
        g.flat_pbr()
        out['smoke'] = g.done()

    if todo('M_DH_Clod'):
        g = begin('M_DH_Clod', blend=BM.BLEND_OPAQUE, usage=(MU.MATUSAGE_INSTANCED_STATIC_MESHES,))
        vc = g.node(unreal.MaterialExpressionVertexColor)
        g.out(g.custom('return lerp(Deep.rgb, Sand.rgb, step(0.42, T));', [('T', (vc, 'R')), ('Deep', g.vp('Deep', lin('#A97B45'))), ('Sand', g.vp('Sand', lin('#DDBB78')))], desc='clod'), MP.MP_BASE_COLOR)
        g.flat_pbr()
        out['clod'] = g.done()

    if todo('MI_DH_Chip'):                                                    # the same lumps off a wall: plaster and stone
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mi = load(FXD + '/MI_DH_Chip') if eal.does_asset_exist(FXD + '/MI_DH_Chip') else at.create_asset('MI_DH_Chip', FXD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, load(FXD + '/M_DH_Clod'))
        mel.set_material_instance_vector_parameter_value(mi, 'Deep', lin('#8A7360'))
        mel.set_material_instance_vector_parameter_value(mi, 'Sand', lin('#D8C7AB'))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
        out['chip'] = mi

    if todo('M_DH_Plate'):                                                    # torn armour: its colours stand in the mesh
        g = begin('M_DH_Plate', blend=BM.BLEND_OPAQUE, usage=(MU.MATUSAGE_INSTANCED_STATIC_MESHES,))
        vc = g.node(unreal.MaterialExpressionVertexColor)
        g.out(g.custom('return C.rgb;', [('C', vc)], desc='paint'), MP.MP_BASE_COLOR)
        g.out(g.custom('return C.rgb * float3(0.34, 0.27, 0.22);', [('C', vc)], desc='warm shade, never black'), MP.MP_EMISSIVE_COLOR)
        g.flat_pbr()
        out['plate'] = g.done()

    if todo('M_DH_Scar'):                                                     # what a blast leaves on stone and plaster: soot in the middle, a ragged edge, a few long licks
        g = begin('M_DH_Scar', blend=BM.BLEND_TRANSLUCENT)
        g.m.set_editor_property('material_domain', unreal.MaterialDomain.MD_DEFERRED_DECAL)
        fade = g.node(unreal.MaterialExpressionDecalLifetimeOpacity)
        ins = [('UV', g.uv(0)), ('Fade', fade)]
        g.out(g.custom(NOISE + SCAR_COL, ins, desc='soot'), MP.MP_BASE_COLOR)
        g.out(g.custom(NOISE + SCAR_MASK, ins, out_type=F1, desc='ragged edge'), MP.MP_OPACITY)
        out['scar'] = g.done()

    if todo('M_DH_Shot'):
        g = begin('M_DH_Shot', blend=BM.BLEND_OPAQUE)
        g.out(g.node(unreal.MaterialExpressionVertexColor), MP.MP_BASE_COLOR)
        g.flat_pbr()
        out['shot'] = g.done()

    if todo('M_DH_SandWave'):
        g = begin('M_DH_SandWave', two=True)
        vc = g.node(unreal.MaterialExpressionVertexColor)
        ins = [('UV0', g.uv(0)), ('H', (vc, 'R')), ('Side', (vc, 'G')), ('Age', g.sp('Age', 0.3))]
        g.out(g.custom(NOISE + WAVE_COL, ins + [('Low', g.vp('Low', lin('#D9B469'))), ('Mid', g.vp('Mid', lin('#ECD28D'))), ('High', g.vp('High', lin('#F8ECBE'))), ('Ink', g.vp('Ink', lin('#A97B3E')))],
                       desc='rolling sand'), MP.MP_BASE_COLOR)
        g.out(g.custom(NOISE + WAVE_MASK, ins + [('Prof', (vc, 'B')), ('Wear', g.sp('Wear', 0.0))], out_type=F1, desc='torn'), MP.MP_OPACITY_MASK)
        g.flat_pbr()
        out['wave'] = g.done()

    if todo('M_DH_Crater'):
        g = begin('M_DH_Crater')
        vc = g.node(unreal.MaterialExpressionVertexColor)
        v4 = g.custom('return float4(R, G, B, A);', [('R', (vc, 'R')), ('G', (vc, 'G')), ('B', (vc, 'B')), ('A', (vc, 'A'))], out_type=F4, desc='rings')
        fill, glow = g.sp('Fill', 0.0), g.sp('Glow', 0.0)
        g.out(g.custom(NOISE + CRATER_COL, [('UV0', g.uv(0)), ('WP', g.wp()), ('V', v4), ('Fill', fill), ('Glow', glow), ('Sand', g.vp('Sand', lin('#E6CB86'))), ('Deep', g.vp('Deep', lin('#BF9250'))),
                                            ('Scorch', g.vp('Scorch', lin('#6E4C34'))), ('Rim', g.vp('Rim', lin('#F6E7B4')))], desc='crater paint'), MP.MP_BASE_COLOR)
        g.out(g.custom(NOISE + CRATER_HOT, [('WP', g.wp()), ('V', v4), ('Glow', glow)], desc='embers'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom(NOISE + CRATER_MASK, [('WP', g.wp()), ('V', v4), ('Fill', fill)], out_type=F1, desc='ragged edge'), MP.MP_OPACITY_MASK)
        g.flat_pbr()
        out['crater'] = g.done()

    if todo('M_DH_Billow'):
        g = begin('M_DH_Billow', blend=BM.BLEND_TRANSLUCENT, shading=SM.MSM_UNLIT, two=True, usage=(MU.MATUSAGE_NIAGARA_SPRITES,))
        pc = g.node(unreal.MaterialExpressionParticleColor)
        pc4 = g.custom('return float4(C.rgb, A);', [('C', pc), ('A', (pc, 'A'))], out_type=F4, desc='paint')
        c = g.custom(BILLOW, [('UV', g.uv(0)), ('PC', pc4), ('Rnd', g.node(unreal.MaterialExpressionParticleRandom))], out_type=F4, desc='billows')
        g.out(g.custom('return S.rgb * lerp(float3(1,1,1), float3(0.86, 0.70, 0.52), Storm) * lerp(FxTint, float3(1,1,1), smoothstep(0.45, 0.80, S.r - S.b));', [('S', c), ('Storm', g.mpc('Storm')), ('FxTint', dh_night.ask(g, 'FxTint'))], desc='colour'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom('return S.a * DF;', [('S', c), ('DF', g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=35.0))], out_type=F1, desc='shape'), MP.MP_OPACITY)
        out['billow'] = g.done()

    if todo('M_DH_JetFlame'):
        g = begin('M_DH_JetFlame', shading=SM.MSM_UNLIT)
        ins = [('UV0', g.uv(0)), ('T', g.node(unreal.MaterialExpressionTime)), ('Seed', g.sp('Seed', 0.0))]
        g.out(g.custom(NOISE + JET_COL, ins + [('VN', g.vnorm()), ('Cam', g.node(unreal.MaterialExpressionCameraVectorWS))], desc='flame'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom(NOISE + JET_MASK, ins, out_type=F1, desc='torn'), MP.MP_OPACITY_MASK)
        g.out(g.custom(NOISE + JET_WPO, ins + [('VN', g.vnorm()), ('Rad', g.sp('Rad', 50.0))], desc='tongue'), MP.MP_WORLD_POSITION_OFFSET)
        out['jet'] = g.done()

    def glow(name, code, extra, blend=BM.BLEND_TRANSLUCENT, two=True):
        g = begin(name, blend=blend, shading=SM.MSM_UNLIT, two=two)
        ins = [('VN', g.vnorm()), ('Cam', g.node(unreal.MaterialExpressionCameraVectorWS))] + extra(g)
        c = g.custom(NOISE + code, ins, out_type=F4, desc=name)
        g.out(g.custom('return S.rgb;', [('S', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
        df = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=200.0 if 'Dragon' in name else 20.0)
        g.out(g.custom('return S.a * DF;', [('S', c), ('DF', df)], out_type=F1, desc='shape'), MP.MP_OPACITY)
        out[name] = g.done()

    if todo('M_DH_Beam'):
        glow('M_DH_Beam', BEAM, lambda g: [('UV0', g.uv(0)), ('T', g.node(unreal.MaterialExpressionTime)), ('Tint', g.vp('Tint', (1.0, 0.8, 0.4, 1))), ('Core', g.sp('Core', 1.0)), ('Fade', g.sp('Fade', 1.0)), ('Len', g.sp('Length', 10.0))])
    if todo('M_DH_BladeTrail'):
        glow('M_DH_BladeTrail', BLADE, lambda g: [('UV0', g.uv(0)), ('T', g.node(unreal.MaterialExpressionTime)), ('Glow', g.sp('Glow', 0.0))])
    if todo('M_DH_DragonHalo'):
        glow('M_DH_DragonHalo', HALO, lambda g: [('Age', g.sp('Age', 0.0)), ('Wear', g.sp('Wear', 0.0))])
    if todo('M_DH_DragonShock'):
        glow('M_DH_DragonShock', SHOCK, lambda g: [('Age', g.sp('Age', 0.0)), ('Wear', g.sp('Wear', 0.0))])

    if todo('M_DH_DragonDome'):
        g = begin('M_DH_DragonDome', shading=SM.MSM_UNLIT, two=True)
        cam, age, wear = g.node(unreal.MaterialExpressionCameraVectorWS), g.sp('Age', 0.0), g.sp('Wear', 0.0)
        g.out(g.custom(NOISE + DOME_COL, [('VN', g.vnorm()), ('Cam', cam), ('Age', age), ('Wear', wear)], desc='pale fire'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom(NOISE + DOME_MASK, [('VN', g.vnorm()), ('Age', age), ('Wear', wear)], out_type=F1, desc='worn away'), MP.MP_OPACITY_MASK)
        rad = g.node(unreal.MaterialExpressionObjectRadius)
        g.out(g.custom(NOISE + DOME_WPO, [('VN', g.vnorm()), ('Rad', g.custom('return R * 0.577;', [('R', rad)], out_type=F1, desc='radius')), ('Age', age)], desc='ragged'), MP.MP_WORLD_POSITION_OFFSET)
        out['dome'] = g.done()
    for k, m in out.items():
        print(k, m.get_name())
    return out


# ---------------------------------------------------------------------------------------------- meshes
MESHES = dict(SM_DH_Puff1='M_DH_Smoke', SM_DH_Puff2='M_DH_Smoke', SM_DH_Puff3='M_DH_Smoke', SM_DH_Clod='M_DH_Clod', SM_DH_Dome='M_DH_DragonDome', SM_DH_Tube='M_DH_Beam',
              SM_DH_Shell='M_DH_Shot', SM_DH_Missile='M_DH_Shot', SM_DH_MechPrint='M_DH_Track',
              SM_DH_Plate1='M_DH_Plate', SM_DH_Plate2='M_DH_Plate', SM_DH_Plate3='M_DH_Plate')


def meshes(only=None):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
                     remove_degenerates=True, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE).items():
        d.set_editor_property(k, v)
    for n, mt in MESHES.items():
        if only is not None and n not in only:
            continue
        import_file(SRC + n + '.fbx', FXD + '/Meshes', n, ui)
        m = load(FXD + '/Meshes/' + n)
        m.set_material(0, load(FXD + '/' + mt))
        eal.save_loaded_asset(m, False)
        b = m.get_bounds()
        print(n, 'middle', b.origin.to_tuple(), 'half', b.box_extent.to_tuple())


# ---------------------------------------------------------------------------------------------- effects
PALEFIRE = [(0.0, 1.0), (0.4, 0.95), (0.7, 0.7), (1.0, 0.0)]


def _burst(*a, material='M_DH_Billow', **k):
    return dh_fx._burst(*a, material=material, **k)


def grow(e, g):
    mn = e.add(dh_fx.SCALE_SIZE, 'ParticleUpdateScript')
    e.set(mn, [('Scale Sprite Size Mode', 'Uniform Curve'), ('Uniform Curve Sprite Scale', Curve([(0.0, g[0]), (0.35, g[1]), (1.0, g[2])]))])


def skirt(e, flat=0.05):
    e.set('ShapeLocation', [('Non Uniform Scale', (1.0, 1.0, flat))])
    return e


def boom(name, k, fire, smoke, debris, embers, ring=True):
    """a shell or a missile that goes off: the ink star, the ring, the fire, and the sand kicked out low. The solid billows of smoke are not here; they are meshes"""
    s = Sys(name)
    q = lambda *a: tuple(x * k for x in a)
    one(s, 'Star', 2, (0.08, 0.14), q(1300, 1900), 'M_DH_Flash')
    if ring:
        one(s, 'Shock', 1, (0.40, 0.42), q(2600, 2610), 'M_DH_Shock', grow=(0.10, 0.75, 1.0))
    skirt(_burst(s, 'Sand', smoke, (0.9, 2.0), SAND + (0.62,), q(200, 380), 170 * k, q(1300, 3200), (0, 0, 20), 2.8, (0.4, 1.4, 2.1), offset_z=-10.0 * k))
    _burst(s, 'Fireball', fire, (0.45, 1.15), W1, q(200, 430), 110 * k, q(500, 2100), (0, 0, 420), 3.4, (0.45, 1.3, 1.5), material='M_DH_FireCel', fade=HOT_SLOW, offset_z=-90.0 * k)
    _burst(s, 'Spray', debris, (0.8, 1.7), PALE + (0.95,), (10, 60, 30, 210), 120 * k, q(1300, 3400), (0, 0, -1100), 0.35, (1.0, 1.0, 0.5), streak=True, offset_z=-190.0 * k)
    _burst(s, 'Embers', embers, (0.5, 1.4), (1.0, 0.62, 0.22, 1.0), (5, 24, 12, 90), 80 * k, q(900, 3000), (0, 0, -620), 0.7, (1.0, 1.0, 0.3), streak=True, offset_z=-150.0 * k)
    return s.finish()


def blast_burst():
    s = Sys('NS_DH_BlastBurst')
    one(s, 'Star', 1, (0.05, 0.08), (230, 380), 'M_DH_Flash')
    _burst(s, 'Fire', 5, (0.14, 0.32), W1, (50, 110), 20, (150, 700), (0, 0, 200), 3.0, (0.5, 1.2, 1.2), material='M_DH_FireCel', fade=HOT, offset_z=-20.0)
    _burst(s, 'Dust', 5, (0.5, 1.1), SAND + (0.6,), (70, 150), 26, (150, 620), (0, 0, 90), 2.4, (0.5, 1.4, 2.0), offset_z=-40.0)
    _burst(s, 'Kick', 12, (0.35, 0.8), PALE + (0.95,), (6, 34, 16, 110), 16, (500, 1500), (0, 0, -980), 0.5, (1.0, 1.0, 0.5), streak=True, offset_z=-50.0)
    return s.finish()


def blast_missile():
    return boom('NS_DH_BlastMissile', 0.85, 20, 9, 34, 26)


def blast_shell():
    return boom('NS_DH_BlastShell', 1.25, 26, 12, 48, 34)


def blast_siege():
    return boom('NS_DH_BlastSiege', 2.7, 40, 20, 80, 60)


def blast_slam():
    s = Sys('NS_DH_BlastSlam')
    one(s, 'Shock', 1, (0.35, 0.36), (2200, 2210), 'M_DH_Shock', grow=(0.10, 0.75, 1.0))
    skirt(_burst(s, 'Ring', 26, (1.2, 2.4), SAND + (0.66,), (260, 520), 220, (1500, 3300), (0, 0, 20), 2.8, (0.4, 1.4, 2.3), offset_z=-8.0))
    _burst(s, 'Column', 12, (1.4, 2.6), DUST + (0.6,), (240, 460), 160, (500, 1300), (0, 0, 60), 1.8, (0.5, 1.4, 2.2), offset_z=-260.0)
    _burst(s, 'Spray', 70, (0.8, 1.6), PALE + (0.95,), (12, 80, 34, 280), 200, (1000, 2700), (0, 0, -980), 0.4, (1.0, 1.0, 0.5), streak=True, offset_z=-240.0)
    return s.finish()


PAPER = (0.97, 0.91, 0.78, 1.0)          # flat warm paper, never above 1: nothing to bloom
INK = (0.060, 0.042, 0.032, 1.0)
SPARK = (1.0, 0.74, 0.36, 1.0)
CLASH = r'''
// where steel meets steel: a cut in the paper. One long slit, one short, a small full heart; flat, with a thin line of ink round it
float2 p = UV * 2 - 1;
float2 q = abs(p);
float k = lerp(0.6, 1, saturate(PCA));
float a = 1 - smoothstep(0.0, 1.0, q.y), b = 1 - smoothstep(0.0, 0.72, q.x);
float d = max(max(0.115 * a * a * step(q.y, 1) - q.x, 0.085 * b * b * step(q.x, 0.72) - q.y), 0.20 * k - (q.x + q.y));
float2 r = abs(float2(p.x + p.y, p.x - p.y)) * 0.7071;
float c = 1 - smoothstep(0.0, 0.46, max(r.x, r.y));
d = max(d, 0.050 * c * c - min(r.x, r.y));
float w = fwidth(d) + 0.002;
float body = smoothstep(-0.012 - w, -0.012 + w, d), core = smoothstep(-w, w, d);
body *= step(max(q.x, q.y), 0.985);
return float4(lerp(float3(0.10, 0.065, 0.045), float3(0.97, 0.91, 0.78), core), body);
'''


def clash_material():
    """the heart of a clash, in flat paint"""
    m = new_material('M_DH_ClashCore', folder=FXD, blend=BM.BLEND_TRANSLUCENT, shading=SM.MSM_UNLIT, two_sided=True)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    MEL.set_material_usage(m, MU.MATUSAGE_NIAGARA_SPRITES)
    g = M(m)
    pc = g.node(unreal.MaterialExpressionParticleColor)
    c = g.custom(CLASH, [('UV', g.uv(0)), ('PCA', (pc, 'A'))], out_type=F4, desc='cut in the paper')
    g.out(g.custom('return S.rgb;', [('S', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom('return S.a;', [('S', c)], out_type=F1, desc='shape'), MP.MP_OPACITY)
    return g.done()


HARD = [(0.0, 1.0), (0.72, 1.0), (1.0, 0.0)]
AMBER, VERMILION = (0.90, 0.47, 0.10, 1.0), (0.68, 0.075, 0.025, 1.0)
KILL = r'''
// the weapon goes in: a star cut out of warm paper, amber and vermilion ink running out of it in uneven spikes, a thin dark line round all of it. Flat, nothing above 1
float2 p = UV * 2 - 1;
float r = length(p), a = atan2(p.y, p.x) / 6.28318 + 0.5;
float n = 11, i = floor(a * n), f = 1 - abs(frac(a * n) * 2 - 1);
float h = frac(sin(i * 12.9898 + 4.1) * 43758.5453), g = frac(sin(i * 78.233 + 1.7) * 24634.6345);
float len = lerp(0.50, 0.97, h) * lerp(0.75, 1, saturate(PCA));
float v = lerp(0.26, len, pow(f, 2.9)), m = lerp(0.22, len * lerp(0.55, 0.80, g), pow(f, 2.5)), c = lerp(0.165, len * 0.46, pow(f, 2.1));
float w = fwidth(r) + 0.003;
float body = 1 - smoothstep(v + 0.012 - w, v + 0.012 + w, r);
float3 col = lerp(float3(0.10, 0.045, 0.03), float3(0.68, 0.075, 0.025), 1 - smoothstep(v - 0.012 - w, v - 0.012 + w, r));
col = lerp(col, float3(0.90, 0.47, 0.10), 1 - smoothstep(m - w, m + w, r));
col = lerp(col, float3(0.97, 0.91, 0.78), 1 - smoothstep(c - w, c + w, r));
return float4(col, body * step(r, 0.985));
'''


def kill_material():
    """the star of the last blow, in flat paint"""
    m = new_material('M_DH_KillCore', folder=FXD, blend=BM.BLEND_TRANSLUCENT, shading=SM.MSM_UNLIT, two_sided=True)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    MEL.set_material_usage(m, MU.MATUSAGE_NIAGARA_SPRITES)
    g = M(m)
    pc = g.node(unreal.MaterialExpressionParticleColor)
    c = g.custom(KILL, [('UV', g.uv(0)), ('PCA', (pc, 'A'))], out_type=F4, desc='star of ink')
    g.out(g.custom('return S.rgb;', [('S', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom('return S.a;', [('S', c)], out_type=F1, desc='shape'), MP.MP_OPACITY)
    return g.done()


SLIVER = r'''
// one spark as a pen draws it: a sliver pointed at both ends, flat colour with a dark line round it
float x = abs(UV.x * 2 - 1), t = UV.y;
float hw = 0.96 * pow(saturate(4 * t * (1 - t)), 0.8);
float w = fwidth(UV.x) * 2 + 0.01;
float body = 1 - smoothstep(hw - w, hw, x), core = 1 - smoothstep(hw * 0.62 - w, hw * 0.62, x);
return float4(lerp(float3(0.10, 0.045, 0.03), PC.rgb, core), body);
'''


def spark_material():
    m = new_material('M_DH_InkSpark', folder=FXD, blend=BM.BLEND_TRANSLUCENT, shading=SM.MSM_UNLIT, two_sided=True)
    MEL.set_material_usage(m, MU.MATUSAGE_NIAGARA_SPRITES)
    g = M(m)
    pc = g.node(unreal.MaterialExpressionParticleColor)
    c = g.custom(SLIVER, [('UV', g.uv(0)), ('PC', pc)], out_type=F4, desc='sliver')
    g.out(g.custom('return S.rgb;', [('S', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom('return S.a * step(0.02, A);', [('S', c), ('A', (pc, 'A'))], out_type=F1, desc='shape'), MP.MP_OPACITY)
    return g.done()


def blast_kill_core():
    """the weapon goes in: the star stands while both stand still, thin lines of ink round it"""
    s = Sys('NS_DH_KillCore')
    one(s, 'Star', 1, (0.17, 0.18), (430, 470), 'M_DH_KillCore', grow=(1.0, 0.95, 0.7), alpha=((0.0, 1.0), (1.0, 0.4)))
    burst_cone(s, 'Amber', 9, (0.10, 0.18), AMBER, (7, 200, 13, 460), (2800, 5600), 180, 1.5, (1, 1, .4), None, streak=True, radius=110.0, fade=HARD)
    burst_cone(s, 'Ink', 9, (0.08, 0.14), INK, (5, 180, 9, 420), (3400, 6400), 180, 1.0, (1, 1, .5), None, streak=True, radius=170.0, fade=HARD)
    return s.finish()


def blast_kill_sparks():
    """what the weapon drives out ahead of itself: ink sparks in one direction"""
    s = Sys('NS_DH_KillSparks')
    burst_cone(s, 'Amber', 34, (0.28, 0.75), AMBER, (22, 130, 40, 380), (1300, 4800), 26, 1.4, (1, 1, .5), 'M_DH_InkSpark', gravity=(0, 0, -1300), streak=True, radius=22.0, fade=HARD)
    burst_cone(s, 'Vermilion', 16, (0.35, 0.85), VERMILION, (22, 110, 42, 330), (1000, 3800), 36, 1.3, (1, 1, .5), 'M_DH_InkSpark', gravity=(0, 0, -1300), streak=True, radius=22.0, fade=HARD)
    burst_cone(s, 'White', 9, (0.12, 0.26), PAPER, (20, 260, 34, 620), (3400, 6800), 14, 1.6, (1, 1, .6), 'M_DH_InkSpark', streak=True, radius=14.0, fade=HARD)
    return s.finish()


def blast_kill_end():
    """what is left of it goes up: a flat star, a few lumps of drawn fire, sand kicked out under its knees. The machine stays to be seen"""
    s = Sys('NS_DH_KillBlast')
    one(s, 'Star', 1, (0.10, 0.12), (900, 1000), 'M_DH_KillCore', grow=(0.8, 1.0, 0.6), alpha=((0.0, 1.0), (1.0, 0.4)))
    _burst(s, 'Fire', 9, (0.25, 0.60), W1, (80, 190), 60, (250, 1100), (0, 0, 380), 3.2, (0.5, 1.2, 1.1), material='M_DH_FireCel', fade=HOT)
    burst_cone(s, 'Amber', 26, (0.4, 1.0), AMBER, (18, 90, 34, 260), (1000, 3200), 180, 1.0, (1, 1, .5), 'M_DH_InkSpark', gravity=(0, 0, -1100), streak=True, radius=60.0, fade=HARD)
    burst_cone(s, 'Vermilion', 14, (0.4, 1.0), VERMILION, (18, 80, 34, 230), (900, 2600), 180, 1.0, (1, 1, .5), 'M_DH_InkSpark', gravity=(0, 0, -1100), streak=True, radius=60.0, fade=HARD)
    return s.finish()


def blast_clash():
    """a block, a parry, a blow that lands: a cut of light and sparks. No smoke: whoever fights has to see the blades"""
    s = Sys('NS_DH_Clash')
    one(s, 'Star', 1, (0.06, 0.09), (420, 560), 'M_DH_ClashCore')
    burst_cone(s, 'Sparks', 34, (0.18, 0.55), SPARK, (4, 60, 9, 210), (1200, 4600), 60, 1.4, (1, 1, .3), None, gravity=(0, 0, -900), streak=True, radius=20.0, fade=HARD)
    burst_cone(s, 'White', 10, (0.08, 0.18), PAPER, (6, 160, 12, 380), (2600, 6000), 46, 2.0, (1, 1, .5), None, streak=True, radius=20.0, fade=HARD)
    return s.finish()


def blast_clash_core():
    """both locked: the cut stands for a few pictures and throws thin lines all round, white ones and a few of ink"""
    s = Sys('NS_DH_ClashCore')
    one(s, 'Star', 1, (0.08, 0.11), (470, 560), 'M_DH_ClashCore', grow=(1.0, 0.9, 0.6), alpha=((0.0, 1.0), (1.0, 0.6)))
    burst_cone(s, 'White', 14, (0.07, 0.13), PAPER, (5, 220, 10, 520), (3200, 6500), 180, 1.5, (1, 1, .5), None, streak=True, radius=60.0, fade=HARD)
    burst_cone(s, 'Ink', 12, (0.06, 0.12), INK, (4, 180, 8, 460), (3800, 7000), 180, 1.0, (1, 1, .5), None, streak=True, radius=170.0, fade=HARD)
    return s.finish()


def blast_clash_grind():
    """steel sliding along steel: one narrow sheet of sparks the way it is turned"""
    s = Sys('NS_DH_ClashGrind')
    burst_cone(s, 'Sparks', 20, (0.16, 0.46), SPARK, (7, 80, 13, 260), (1400, 4400), 13, 1.2, (1, 1, .3), None, gravity=(0, 0, -1100), streak=True, radius=10.0, fade=HARD)
    burst_cone(s, 'White', 5, (0.07, 0.15), PAPER, (5, 140, 9, 340), (3000, 5200), 7, 1.5, (1, 1, .5), None, streak=True, radius=8.0, fade=HARD)
    return s.finish()


def sand_front():
    """dust torn off the crest of the rolling sand, carried on the way it goes"""
    s = Sys('NS_DH_SandFront').user(Size=300.0, Speed=800.0)
    for n, count, life, col, up in (('Low', 2, (0.9, 1.9), SAND + (0.55,), 0.0), ('High', 2, (1.4, 2.6), PALE + (0.42,), 0.35)):
        e = _burst(s, n, count, life, col, (100, 200), 40, (0, 1), (0, 0, 30 + 60 * up), 1.5, (0.45, 1.2, 1.9), offset_z=0.0)
        e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
        e.set('ShapeLocation', [('Sphere Radius', 'User.Size'), ('Non Uniform Scale', (0.25, 0.6, 0.2 + up))])
        e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0.15 + up)), ('Cone Angle', 24.0), ('Rotation Coordinate Space', 'Local'), ('Velocity Speed', 'User.Speed')])
    return s.finish()


def linger():
    """what hangs in the air for a long time afterwards"""
    s = Sys('NS_DH_Linger').user(Area=(3000, 3000, 400), Rate=8.0, Size=900.0)
    for n, life, col, vel in (('Dust', (5.0, 9.0), SAND + (0.20,), (30, 110, 25)), ('Haze', (6.0, 11.0), DUST + (0.14,), (45, 170, 60))):
        e = _drift(s, n, 'User.Rate', life, col, (500, 900), (100, 100, 100), 'M_DH_Dust', vel=vel)
        e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
        e.set('ShapeLocation', [('Box Size', 'User.Area')])
    return s.finish()


def trail(name, layers):
    s = Sys(name).user(Rate=90.0, Size=100.0)
    for n, material, life, col, gr, fade, up in layers:
        e = _drift(s, n, 'User.Rate', life, col, (10, 20), (14, 14, 14), material, gravity=(0, 0, up), drag=1.0, fade=fade, vel=(0, 0, 0))
        e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
        grow(e, gr)
    return s.finish()


def trails():
    trail('NS_DH_TrailShell', [('Smoke', 'M_DH_Billow', (0.5, 1.1), SMOKE + (0.45,), (0.4, 1.0, 1.7), FADE_FAST, 30), ('Glow', 'M_DH_FireCel', (0.05, 0.12), W1, (0.9, 0.7, 0.3), HOT, 0)])
    trail('NS_DH_TrailSiege', [('Smoke', 'M_DH_Billow', (1.4, 2.8), SMOKE + (0.6,), (0.5, 1.2, 2.1), FADE_FAST, 40), ('Glow', 'M_DH_FireCel', (0.12, 0.30), W1, (1.1, 0.9, 0.3), HOT, 0)])
    return trail('NS_DH_TrailMissile', [('Smoke', 'M_DH_Billow', (1.1, 2.3), PALE + (0.62,), (0.35, 1.1, 1.8), FADE_FAST, 35), ('Flame', 'M_DH_FireCel', (0.05, 0.13), W1, (1.0, 0.8, 0.3), HOT, 0)])


def muzzle_auto():
    s = Sys('NS_DH_MuzzleAuto')
    one(s, 'Star', 1, (0.04, 0.06), (210, 330), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 6, (0.05, 0.12), W1, (36, 80), (900, 3600), 8, 6.0, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT, radius=4.0)
    burst_cone(s, 'Side', 4, (0.05, 0.10), W1, (26, 54), (700, 1500), 80, 7.0, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT, radius=4.0)
    burst_cone(s, 'Smoke', 2, (0.5, 0.9), SMOKE + (0.4,), (70, 130), (200, 900), 20, 3.0, (0.6, 1.5, 2.1), 'M_DH_Billow', gravity=(30, 110, 40), radius=4.0)
    return s.finish()


def muzzle_big(name, k, tongue, smoke):
    s = Sys(name)
    q = lambda *a: tuple(x * k for x in a)
    one(s, 'Star', 2, (0.08, 0.13), q(700, 1150), 'M_DH_Flash')
    one(s, 'Shock', 1, (0.30, 0.32), q(1500, 1510), 'M_DH_Shock', grow=(0.12, 0.75, 1.0))
    burst_cone(s, 'Tongue', tongue, (0.16, 0.44), W1, q(90, 230), q(900, 6800), 11, 6.5, (0.6, 1.3, 1.4), 'M_DH_FireCel', fade=HOT)
    burst_cone(s, 'Brake', int(tongue * .7), (0.14, 0.32), W1, q(80, 170), q(1500, 3400), 86, 7.5, (0.6, 1.2, 1.3), 'M_DH_FireCel', fade=HOT)
    burst_cone(s, 'Smoke', smoke, (1.2, 2.8), SMOKE + (0.62,), q(170, 360), q(300, 3800), 26, 3.4, (0.5, 1.5, 2.3), 'M_DH_Billow', gravity=(60, 220, 70))
    burst_cone(s, 'Wash', int(smoke * .7), (0.8, 1.8), SMOKE + (0.5,), q(140, 300), q(1100, 2600), 88, 3.8, (0.5, 1.5, 2.2), 'M_DH_Billow', gravity=(40, 150, 40))
    burst_cone(s, 'Sparks', 30, (0.2, 0.6), (1.0, 0.75, 0.35, 1.0), (6, 60, 12, 180), q(2000, 7600), 18, 1.8, (1, 1, .4), None, gravity=(0, 0, -600), streak=True)
    return s.finish()


def muzzles():
    muzzle_big('NS_DH_MuzzleShell', 1.0, 22, 14)
    muzzle_big('NS_DH_MuzzleSiege', 2.3, 34, 24)
    s = Sys('NS_DH_MuzzleMissile')
    one(s, 'Star', 1, (0.05, 0.08), (260, 380), 'M_DH_Flash')
    burst_cone(s, 'Back', 8, (0.7, 1.5), PALE + (0.6,), (90, 200), (300, 1700), 38, 3.2, (0.5, 1.5, 2.3), 'M_DH_Billow', gravity=(30, 120, 60))
    burst_cone(s, 'Fire', 6, (0.08, 0.2), W1, (50, 110), (400, 1500), 24, 5.0, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT)
    s.finish()
    s = Sys('NS_DH_MuzzleBeam')
    one(s, 'Star', 3, (0.10, 0.20), (600, 1100), 'M_DH_Flash')
    one(s, 'Shock', 1, (0.30, 0.32), (1400, 1410), 'M_DH_Shock', grow=(0.12, 0.75, 1.0))
    burst_cone(s, 'Sparks', 44, (0.2, 0.6), (1.0, 0.85, 0.55, 1.0), (5, 50, 12, 190), (1500, 6000), 50, 2.0, (1, 1, .3), None, streak=True)
    return s.finish()


def beam_hit():
    s = Sys('NS_DH_BeamHit')
    one(s, 'Star', 1, (0.06, 0.10), (420, 700), 'M_DH_Flash')
    _burst(s, 'Melt', 5, (0.25, 0.6), W1, (60, 140), 24, (300, 1200), (0, 0, -500), 1.5, (0.6, 1.1, 0.8), material='M_DH_FireCel', fade=HOT, offset_z=-80.0)
    _burst(s, 'Sparks', 14, (0.3, 0.8), (1.0, 0.8, 0.45, 1.0), (5, 40, 12, 140), 14, (900, 2800), (0, 0, -980), 0.6, (1.0, 1.0, 0.3), streak=True, offset_z=-90.0)
    _burst(s, 'Dust', 4, (0.7, 1.5), SAND + (0.6,), (120, 240), 40, (300, 1000), (0, 0, 120), 2.2, (0.5, 1.4, 2.1), offset_z=-70.0)
    return s.finish()


def gather(name, tint, k):
    """threads of light that fall into the muzzle from all round, and a star that swells there"""
    s = Sys(name).user(Rate=0.0, Size=60.0)
    e = _drift(s, 'Threads', 'User.Rate', (0.18, 0.34), tint, (5 * k, 60 * k, 11 * k, 190 * k), (10, 10, 10), None, streak=True, fade=[(0.0, 0.0), (0.3, 1.0), (1.0, 1.0)], vel=(0, 0, 0))
    e.set('ShapeLocation', [('Shape Primitive', 'Sphere'), ('Sphere Radius', 330.0 * k), ('Surface Only Band Thickness', 0.15)])
    e.set('AddVelocity', [('Velocity Mode', 'From Point'), ('Velocity Speed', -1050.0 * k)])
    e = _drift(s, 'Star', 26.0, (0.05, 0.10), W1, (10, 20), (1, 1, 1), 'M_DH_Flash', fade=[(0.0, 1.0), (1.0, 0.3)], vel=(0, 0, 0))
    e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
    return s.finish()


def mech_jet():
    """the thrusters of a machine: a ragged tongue that lengthens with the throttle, and the smoke it leaves"""
    s = Sys('NS_DH_MechJet').user(Rate=20.0, Speed=1200.0, Size=60.0)
    for n, life, material, col, gr, fade, ang in (('Flame', (0.07, 0.17), 'M_DH_FireCel', W1, (1.0, 0.85, 0.35), [(0, 1.0), (0.5, 0.75), (1, 0.15)], 4.0),
                                                    ('Core', (0.03, 0.07), 'M_DH_Flash', W1, (1.0, 0.8, 0.5), [(0, 1.0), (1, 0.7)], 1.0)):
        e = _drift(s, n, 'User.Rate', life, col, (10, 20), (8, 8, 8), material, fade=fade, vel=(0, 0, 0))
        e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
        e.data(bLocalSpace=True)
        e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0)), ('Cone Angle', ang), ('Rotation Coordinate Space', 'Simulation'), ('Velocity Speed', 'User.Speed')])
        grow(e, gr)
    return s.finish()


def mech_step():
    """a heavy foot comes down: billows roll out low, grit flies"""
    s = Sys('NS_DH_MechStep')
    skirt(_burst(s, 'Ring', 13, (0.8, 1.7), SAND + (0.62,), (150, 330), 110, (260, 760), (0, 0, 40), 2.4, (0.4, 1.3, 2.0), offset_z=-20.0), 0.08)
    _burst(s, 'Kick', 22, (0.45, 0.95), PALE + (0.85,), (10, 60, 24, 190), 70, (400, 1100), (0, 0, -980), 0.6, (1.0, 1.0, 0.6), streak=True, offset_z=-90.0)
    return s.finish()


def mech_wake():
    """sand torn up behind a machine that skates on its thrusters"""
    s = Sys('NS_DH_MechWake').user(WindVelocity=(250, 930, 0), Rate=0.0, GritRate=0.0)
    e = _drift(s, 'Billows', 'User.Rate', (0.8, 1.7), SAND + (0.70,), (300, 640), (260, 260, 40), 'M_DH_Billow', gravity=(0, 0, 260), drag=0.8, fade=FADE_FAST)
    grow(e, (0.35, 1.2, 2.1))
    _drift(s, 'Plume', 'User.GritRate', (0.6, 1.3), PALE + (0.62,), (26, 190, 85, 620), (220, 220, 24), None, streak=True, gravity=(0, 0, 60), drag=0.5)
    return s.finish()


def dragon_burst():
    """the first instant of it, over the ball of light: spikes, and sand flung to the horizon"""
    s = Sys('NS_DH_DragonBurst')
    one(s, 'Star', 4, (0.16, 0.34), (22000, 42000), 'M_DH_Flash')
    one(s, 'Shock', 2, (1.1, 1.5), (36000, 46000), 'M_DH_Shock', grow=(0.08, 0.7, 1.0))
    skirt(_burst(s, 'Skirt', 46, (4.0, 7.5), SAND + (0.70,), (1500, 3200), 1200, (5000, 12000), (0, 0, 40), 0.75, (0.4, 1.4, 2.2), offset_z=-40.0), 0.03)
    _burst(s, 'Spray', 150, (2.5, 5.5), PALE + (0.95,), (50, 500, 140, 1700), 1000, (6000, 17000), (0, 0, -1500), 0.25, (1.0, 1.0, 0.5), streak=True, offset_z=-1500.0)
    _burst(s, 'Embers', 120, (2.0, 6.0), (1.0, 0.62, 0.25, 1.0), (30, 160, 80, 640), 900, (4000, 13000), (0, 0, -700), 0.4, (1.0, 1.0, 0.2), streak=True, offset_z=-1200.0)
    return s.finish()


def dragon_muzzle():
    s = Sys('NS_DH_DragonMuzzle').user(Size=1500.0)
    e = one(s, 'Star', 3, (0.10, 0.22), (1400, 2600), 'M_DH_Flash')
    one(s, 'Shock', 2, (0.45, 0.7), (4200, 5600), 'M_DH_Shock', grow=(0.08, 0.7, 1.0))
    burst_cone(s, 'Tongue', 46, (0.2, 0.6), W1, (160, 420), (2000, 13000), 10, 5.0, (0.6, 1.3, 1.4), 'M_DH_FireCel', fade=HOT, radius=40.0)
    burst_cone(s, 'Crown', 26, (0.2, 0.45), W1, (130, 330), (2600, 6400), 82, 6.0, (0.6, 1.2, 1.3), 'M_DH_FireCel', fade=HOT, radius=40.0)
    burst_cone(s, 'Smoke', 34, (1.8, 4.2), SMOKE + (0.66,), (300, 640), (500, 5200), 34, 2.6, (0.5, 1.5, 2.4), 'M_DH_Billow', gravity=(60, 230, 90), radius=60.0)
    burst_cone(s, 'Sparks', 90, (0.3, 1.0), (1.0, 0.35, 0.25, 1.0), (8, 90, 20, 360), (2500, 12000), 26, 1.4, (1, 1, .3), None, gravity=(0, 0, -500), streak=True, radius=40.0)
    return s.finish()


def dragon_gather():
    return gather('NS_DH_DragonGather', (1.0, 0.90, 0.60, 1.0), 2.4)


def beam_gather():
    return gather('NS_DH_Gather', (1.0, 0.82, 0.50, 1.0), 1.0)


EFFECTS = (blast_burst, blast_missile, blast_shell, blast_siege, blast_slam, blast_clash, blast_clash_core, blast_clash_grind, blast_kill_core, blast_kill_sparks, blast_kill_end, sand_front, linger, trails, muzzle_auto, muzzles, beam_hit, beam_gather, mech_jet, mech_step, mech_wake, dragon_burst, dragon_muzzle, dragon_gather)


def effects(only=None):
    assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "stop the play session first"
    for f in EFFECTS:
        if only is None or f.__name__ in only:
            r = f()
            print(f.__name__, str(r)[:260])
