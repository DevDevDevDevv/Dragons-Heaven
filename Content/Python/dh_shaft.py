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

# the box of a whole room, +-50 in its own space, its axes those of the ship. Its back is drawn, and the way of the eye through it is added up in ten steps, as far as the next
# solid thing. Every step goes back along the ray of the sun to the ceiling: only what comes in through the panes is light
CODE = r'''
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
for (int i = 0; i < 10; i++) {
  float3 p = (LC + d * lerp(t0, t1, (i + 0.5) / 10.0)) / 50.0 * Half.xyz;
  float under = Half.z - p.z;
  float2 c = p.xy + Dir.xy * under / min(Dir.z, -0.05);
  float2 e = smoothstep(0, 1, saturate((Half.xy - Edge - abs(c)) / 140.0 + 0.5));
  // paler towards the floor, and not even: slow broad streaks along the rays
  float streak = 0.66 + 0.34 * sin(c.x * 0.013 + 1.3 * sin(c.y * 0.009 + Time * 0.05));
  sum += e.x * e.y * lerp(1.0, 0.25, saturate(under / (2 * Half.z))) * streak;
}
return Tint.rgb * Strength * sum / 10.0 * min(way / 700.0, 1.5);
'''


# One sun for a whole room, from far outside. LV is the place in the space of the light (its z along the rays); from it the place in the room, and from there back along the
# ray to the ceiling: what stands there decides, glass, a bar between two panes or the solid edge. The further the ray has come, the softer
SUN = r'''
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
return e.x * e.y * (1 - Bars * b.x) * (1 - Bars * b.y) + W.x * 1e-20;
'''


def sun():
    """M_DH_ShipSun; the place of a point in the world is asked for only so that the engine draws this one at full size and not into its small atlas"""
    m = new_material('M_DH_ShipSun', PATH, domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    g = dm.M(m)
    v = lambda n, x: (n, g.vp(n, x))
    e = g.custom(SUN, [('LV', g.node(unreal.MaterialExpressionLightVector)), ('W', g.wp()), v('At', (0, 0, 0, 0)), v('Dir', (0, 0, -1, 0)), v('Right', (0, 1, 0, 0)), v('Up', (1, 0, 0, 0)), v('Half', (700, 1100, 500, 0)),
                       v('Cell', (165, 330, 0, 0)), ('Edge', g.sp('Edge', 90)), ('Wide', g.sp('Wide', 12)), ('Bars', g.sp('Bars', .9)), ('Soft', g.sp('Soft', .015))], desc='DH Ship Sun')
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
                        ('Side', g.node(unreal.MaterialExpressionTwoSidedSign)), ('Time', g.node(unreal.MaterialExpressionTime)), ('Strength', g.sp('Strength', 0.1)), ('Tint', g.vp('Tint', (1, .94, .8, 1))), ('Half', g.vp('Half', (700, 1100, 250, 0))), ('Dir', g.vp('Dir', (-.7, .3, -.65, 0))), ('Edge', g.sp('Edge', 90))], desc='DH Ship Shaft')
    g.out(e, MP.MP_EMISSIVE_COLOR)
    g.done()
    s = unreal.MaterialEditingLibrary.get_statistics(m)
    return m.get_path_name(), s.num_pixel_shader_instructions, sun()
