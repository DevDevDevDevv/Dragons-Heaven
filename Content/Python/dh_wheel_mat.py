"""The picture of the marked weapon on the wheel: M_DH_WheelIcon, a user interface material.

    import dh_wheel_mat; dh_wheel_mat.make()

DHWheel.cpp makes a copy of it for every weapon and hands it the weapon's picture as 'Art'. It draws a cream line round whatever is not see-through
and lifts the darkest metal a little, so that a black pistol can be read on the red slice.
Wide: how broad the line is, in parts of the picture. Lift: how much lighter the weapon becomes. Cream: the colour of the line."""
import unreal
import dhkit as k

FOLDER = k.ROOT + '/Textures/Watch'
CODE = '''
float4 c = Texture2DSample(Art, ArtSampler, UV);
float a0 = c.a, a1 = c.a;
for (int i = 0; i < 16; ++i)
{
    float s, o;
    sincos(i * 0.392699, s, o);
    a0 = max(a0, Texture2DSample(Art, ArtSampler, UV + float2(o, s) * Wide * 0.55).a);
    a1 = max(a1, Texture2DSample(Art, ArtSampler, UV + float2(o, s) * Wide).a);
}
float line_ = smoothstep(0.3, 0.7, max(a0, a1));
float body = smoothstep(0.25, 0.75, c.a);
float3 art = pow(saturate(c.rgb), 0.82) * (1 + Lift) + Lift * 0.03;
return float4(lerp(Cream, saturate(art), body), max(line_, body) * Shown);
'''


def make():
    m = k.new_material('M_DH_WheelIcon', folder=FOLDER, domain=unreal.MaterialDomain.MD_UI, blend=unreal.BlendMode.BLEND_TRANSLUCENT)
    g = k.G(m)
    art = g.node(unreal.MaterialExpressionTextureObjectParameter, parameter_name='Art', texture=unreal.load_asset(FOLDER + '/T_DH_Item_DA_SignalPistol'))
    uv = g.node(unreal.MaterialExpressionTextureCoordinate)
    shown = (g.node(unreal.MaterialExpressionVertexColor), 'A')
    c = g.custom(CODE, [('Art', art), ('UV', uv), ('Wide', g.sp('Wide', 0.036)), ('Lift', g.sp('Lift', 0.3)), ('Cream', g.vp('Cream', (0.93, 0.85, 0.68, 1))), ('Shown', shown)],
                 out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, desc='DH Wheel icon')
    rgb = g.node(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
    a = g.node(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    g.link(c, rgb)
    g.link(c, a)
    g.out(rgb, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    g.out(a, unreal.MaterialProperty.MP_OPACITY)
    g.done()
    print('made', m.get_path_name())
    return m
