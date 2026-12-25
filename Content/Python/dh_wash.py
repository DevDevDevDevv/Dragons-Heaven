"""M_DH_ClashWash: while two machines strike against each other the far desert steps back like a thin wash on paper, and the machines get a painted light edge.
A blendable of its own, put on the camera by DHMechDuel only for that moment; the paint pass and its numbers are not touched.
Much 0..1: from 40 m on the colour goes thin, full at 150 m. Rim 0..1: one flat step of paper white on the outline of stencil 2, no glow.
Build: import dh_wash; dh_wash.make()"""
import unreal
import dh_materials as dm

CODE = r'''
float2 uv = GetDefaultSceneTextureUV(Parameters, 25);
float3 col = SceneColor.rgb;
float depth = Depth.r;
float own = step(1.5, Stencil.r) * step(Stencil.r, 2.5) * step(CDepth.r, depth * 1.002 + 6.0);
float3 paper = Paper.rgb / max(Exposure, 0.01);                           // the display pass multiplies by it again
// ---- the wash: thinner colour and a little paper, its front edge uneven like a brush that ran dry
float4 n = Texture2DSampleLevel(PaintTex, PaintTexSampler, ScreenUV * float2(1.78, 1.0) * 1.7, 0);
float far = smoothstep(4000.0, 15000.0, depth * (1.0 + (n.b - 0.5) * 0.35)) * saturate(Much) * (1 - own);
float l = dot(col, float3(0.30, 0.59, 0.11));
col = lerp(col, l * float3(1.04, 1.0, 0.91), far * Dull);
col = lerp(col, paper, far * Veil);
// ---- the painted edge: a pixel of the machine that has something else beside it, wider towards the light above
float4 size = GetSceneTextureViewSize(25);
float2 px = size.zw * (size.y / 1080.0) * Width * (0.75 + n.g * 0.6);
float edge = 0;
const float2 dir[6] = { float2(0, -1.35), float2(-0.9, -0.9), float2(0.9, -0.9), float2(-0.7, 0), float2(0.7, 0), float2(0, 0.45) };
[loop] for (int i = 0; i < 6; i++)
{
  float2 q = uv + dir[i] * px;
  float s = SceneTextureLookup(q, 25, false).r;
  edge = max(edge, 1 - step(1.5, s) * step(s, 2.5));
}
col = lerp(col, paper, own * edge * saturate(Rim) * 0.85);
return col;
'''


def make():
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    S = unreal.SceneTextureId
    m = dm.new_material('M_DH_ClashWash', folder=dm.ROOT + '/FX', domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_DOF)
    g = dm.M(m)
    st = lambda sid: g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=sid)
    paper = g.node(unreal.MaterialExpressionVectorParameter, parameter_name='Paper', default_value=unreal.LinearColor(0.80, 0.70, 0.52, 1))
    c = g.custom(CODE,
                 [('SceneColor', st(S.PPI_POST_PROCESS_INPUT0)), ('Depth', st(S.PPI_SCENE_DEPTH)), ('Stencil', st(S.PPI_CUSTOM_STENCIL)), ('CDepth', st(S.PPI_CUSTOM_DEPTH)),
                  ('ScreenUV', g.node(unreal.MaterialExpressionScreenPosition)), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('Exposure', g.mpc('Exposure')), ('Paper', paper),
                  ('Much', g.sp('Much', 0.0)), ('Rim', g.sp('Rim', 0.0)), ('Dull', g.sp('Dull', 0.5)), ('Veil', g.sp('Veil', 0.28)), ('Width', g.sp('Width', 2.6))], desc='DH Clash Wash')
    g.out(c, dm.MP.MP_EMISSIVE_COLOR)
    return g.done()
