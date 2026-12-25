"""M_DH_ShipShaft: the sunlit air under the panes of a vault aboard (DHShipLight.cpp hangs one in every room the sun shines into).
M_DH_ShipSun: the panes, the bars between them and the solid edge of the ceiling, as the sun projects them into the room.

    import dh_shaft; dh_shaft.build()        never while the game plays
"""
import unreal
import dh_materials as dm
from dhkit import new_material

MP = unreal.MaterialProperty
PS = unreal.MaterialPositionTransformSource
PATH = '/Game/DragonsHeaven/Ship/Materials'

# The panes of a ceiling, for the light on things and for the light in the air: some are blinded with canvas, the others not all equally clean, and round one place in the room
# (Focus: x, y, how far, how much less there is outside) the light is strongest. Shut: how much a blinded pane takes, the share of such panes, two numbers for chance
PANE = r'''
struct DHPane {
  float One(float2 id, float4 Shut) {
    float h = frac(sin(dot(id + Shut.zw * 37.0, float2(12.9898, 78.233))) * 43758.5453), k = frac(h * 17.31);
    return h < Shut.y ? 1 - Shut.x : lerp(1 - 0.35 * Shut.x, 1, k);
  }
  float Near(float2 p, float4 Focus) {
    float2 d = (p - Focus.xy) / max(Focus.z, 1);
    return lerp(1 - Focus.w, 1, exp(-dot(d, d)));
  }
} pane;
'''

# the box of a whole room, +-50 in its own space, its axes those of the ship. Its back is drawn, and the way of the eye through it is added up in ten steps, as far as the next
# solid thing. Every step goes back along the ray of the sun to the ceiling: only what comes in through the panes is light
CODE = PANE + r'''
if (Side > 0) return 0;
float3 d = LP - LC;
float3 iv = 1.0 / (d + step(abs(d), 1e-4) * 1e-3);
float3 a = (-50.0 - LC) * iv, b = (50.0 - LC) * iv;
float3 lo = min(a, b), hi = max(a, b);
float t0 = max(max(lo.x, max(lo.y, lo.z)), 0.0);
float t1 = min(min(hi.x, min(hi.y, hi.z)), Scene / max(Pixel, 1.0));
if (t1 <= t0) return 0;
float way = length(WP - Cam) * (t1 - t0);
float sum = 0;
float2 pg = Half.xy - Edge, ps = 2 * pg / max(round(2 * pg / Cell.xy), 1);
float mean = 1 - Shut.x * lerp(0.175, 1, Shut.y);
for (int i = 0; i < 14; i++) {
  float3 p = (LC + d * lerp(t0, t1, (i + 0.5) / 14.0)) / 50.0 * Half.xyz;
  float under = Half.z - p.z;
  float2 c = p.xy + Dir.xy * under / min(Dir.z, -0.05);
  float2 e = smoothstep(0, 1, saturate((Half.xy - Edge - abs(c)) / 140.0 + 0.5));
  // paler towards the floor, and not even: slow broad streaks along the rays
  float streak = 0.66 + 0.34 * sin(c.x * 0.013 + 1.3 * sin(c.y * 0.009 + Time * 0.05));
  // under every pane a ray of its own, soft at its sides
  float2 cell = (c + pg) / ps, in2 = 0.5 - abs(frac(cell) - 0.5);
  float ray = lerp(mean, pane.One(floor(cell), Shut), smoothstep(0.0, 0.22, min(in2.x, in2.y)));
  sum += e.x * e.y * ray * pane.Near(p.xy, Focus) * lerp(1.0, 0.25, saturate(under / (2 * Half.z))) * streak;
}
// fine dust: one grain in every third cell of a lattice that rests in the room; it shines only where the sun falls on it
float motes = 0;
[branch] if (Motes > 0.001) {
  float3 P0 = LC / 50.0 * Half.xyz, dn = normalize(d * Half.xyz);
  float whole = length(d / 50.0 * Half.xyz), end = min(t1 * whole, 1300.0), from = max(t0 * whole, 50.0);
  float px = length(fwidth(dn)) * 0.6;
  const float C = 95.0;
  float3 P = (P0 + dn * from) / C, ci = floor(P), st = sign(dn), inv = 1.0 / max(abs(dn), 1e-4);
  float3 tm = lerp(P - ci, ci + 1 - P, step(0, dn)) * inv;
  [loop] for (int k = 0; k < 18; k++) {
    float3 h = frac(sin(float3(dot(ci, float3(127.1, 311.7, 74.7)), dot(ci, float3(269.5, 183.3, 246.1)), dot(ci, float3(113.5, 271.9, 124.6)))) * 43758.5453);
    [branch] if (frac(h.x * 7.77) < 0.55) {
      float3 q = (ci + 0.18 + 0.64 * h + 0.16 * sin(Time * (0.10 + 0.16 * h.yzx) + h.zxy * 6.283)) * C;
      float3 v = q - P0;
      float at = dot(v, dn);
      if (at > from && at < end) {
        float r = max(0.20 + 0.25 * h.y, at * px);
        float2 qc = q.xy + Dir.xy * (Half.z - q.z) / min(Dir.z, -0.05);
        float lit = pane.One(floor((qc + pg) / ps), Shut) * step(max(abs(qc.x) - pg.x, abs(qc.y) - pg.y), 0);
        motes += saturate(1.4 - length(v - dn * at) / r) * lit * smoothstep(50, 170, at) * (1 - smoothstep(700, 1300, at)) * (0.55 + 0.45 * sin(Time * (0.7 + h.z) + h.x * 40));
      }
    }
    float m = min(tm.x, min(tm.y, tm.z));
    if (m * C + from > end) break;
    float3 s3 = step(tm, m);
    ci += st * s3;
    tm += inv * s3;
  }
}
return Tint.rgb * (Strength * sum / 14.0 * min(way / 700.0, 1.5) + Motes * motes) + HazeTint.rgb * Haze * saturate(way / 2600.0);
'''


# One sun for a whole room, from far outside. LV is the place in the space of the light (its z along the rays); from it the place in the room, and from there back along the
# ray to the ceiling: what stands there decides, glass, a bar between two panes or the solid edge. The further the ray has come, the softer
SUN = PANE + r'''
float3 q = At.xyz + LV.z * Dir.xyz + LV.y * Right.xyz + LV.x * Up.xyz;          // from the middle of the floor, in the axes of the ship
if (any(abs(q.xy) > Half.xy + 120) || q.z < -60 || q.z > Half.z + 40) return W.x * 1e-20;
float far = max(Half.z - q.z, 0) / max(-Dir.z, 0.05);
float2 c = q.xy + Dir.xy * (Half.z - q.z) / min(Dir.z, -0.05);
float soft = 2 + far * Soft;
float2 g = Half.xy - Edge;
float2 e = saturate((g - abs(c)) / soft + 0.5);
float2 n = max(round(2 * g / Cell.xy), 1), s = 2 * g / n;
float2 d = abs(frac((c + g) / s + 0.5) - 0.5) * s;                              // to the next bar
float2 b = saturate((min(d + soft * 0.5, Wide * 0.5) - max(d - soft * 0.5, -Wide * 0.5)) / soft);
return e.x * e.y * (1 - Bars * b.x) * (1 - Bars * b.y) * pane.One(floor((c + g) / s), Shut) * pane.Near(q.xy, Focus) + W.x * 1e-20;
'''


def sun():
    """M_DH_ShipSun; the place of a point in the world is asked for only so that the engine draws this one at full size and not into its small atlas"""
    m = new_material('M_DH_ShipSun', PATH, domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    g = dm.M(m)
    v = lambda n, x: (n, g.vp(n, x))
    e = g.custom(SUN, [('LV', g.node(unreal.MaterialExpressionLightVector)), ('W', g.wp()), v('At', (0, 0, 0, 0)), v('Dir', (0, 0, -1, 0)), v('Right', (0, 1, 0, 0)), v('Up', (1, 0, 0, 0)), v('Half', (700, 1100, 500, 0)),
                       v('Cell', (165, 330, 0, 0)), ('Shut', (g.vp('Shut', (0, 0, 0, 0)), 'RGBA')), ('Focus', (g.vp('Focus', (0, 0, 1000, 0)), 'RGBA')), ('Edge', g.sp('Edge', 90)), ('Wide', g.sp('Wide', 12)), ('Bars', g.sp('Bars', .9)), ('Soft', g.sp('Soft', .015))], desc='DH Ship Sun')
    g.out(e, MP.MP_EMISSIVE_COLOR)
    g.done()
    return m.get_path_name()


def build():
    # drawn after the paint pass, or the paint would divide it out again
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    m = new_material('M_DH_ShipShaft', PATH)
    for k, v in dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, disable_depth_test=True,
                     translucency_pass=unreal.MaterialTranslucencyPass.MTP_AFTER_DOF).items():
        m.set_editor_property(k, v)
    g = dm.M(m)

    def own(what):
        e = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=PS.TRANSFORMPOSSOURCE_WORLD, transform_type=PS.TRANSFORMPOSSOURCE_LOCAL)
        g.link(what, e)
        return e
    e = g.custom(CODE, [('LP', own(g.wp())), ('LC', own(g.cam())), ('WP', g.wp()), ('Cam', g.cam()), ('Scene', g.node(unreal.MaterialExpressionSceneDepth)), ('Pixel', g.node(unreal.MaterialExpressionPixelDepth)),
                        ('Side', g.node(unreal.MaterialExpressionTwoSidedSign)), ('Time', g.node(unreal.MaterialExpressionTime)), ('Strength', g.sp('Strength', 0.1)), ('Tint', g.vp('Tint', (1, .94, .8, 1))), ('Half', g.vp('Half', (700, 1100, 250, 0))), ('Dir', g.vp('Dir', (-.7, .3, -.65, 0))), ('Edge', g.sp('Edge', 90)), ('Cell', g.vp('Cell', (240, 240, 0, 0))), ('Shut', (g.vp('Shut', (0, 0, 0, 0)), 'RGBA')), ('Focus', (g.vp('Focus', (0, 0, 1000, 0)), 'RGBA')),
                        ('Haze', g.sp('Haze', 0)), ('Motes', g.sp('Motes', 0)), ('HazeTint', g.vp('HazeTint', (1, .94, .8, 1)))], desc='DH Ship Shaft')
    g.out(e, MP.MP_EMISSIVE_COLOR)
    g.done()
    s = unreal.MaterialEditingLibrary.get_statistics(m)
    return m.get_path_name(), s.num_pixel_shader_instructions, sun()
