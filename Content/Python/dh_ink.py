"""The hand of the open world's paint pass: pen hatching, ink and cool shadows. dh_world_mat.fast_pp_code() runs its text through repaint().

Hatching    three planes blended by the slope of the ground instead of switched. On the ground plane the strokes run down the slope: the angle is
            cut into steps, and every step has its own turn, size and place in the texture, so no two neighbouring patches repeat each other.
Ink         sepia close by, terracotta on ground and rock, indigo far off; width and strength go down with depth.
Shadows     keep the darkness ShadowTint gives them (the weather drives that) and move to a cool hue chosen per kind of surface.
"""
from dhkit import *
import dh_materials as dm

COLOURS = dict(InkNear='#4A2A1C', InkGround='#7C4428', InkFar='#6E6C94',
               ShadeSand='#7C7D9C', ShadeRock='#877C9C', ShadeMech='#6F9AA0')
NUMBERS = dict(CoolSand=0.74, CoolRock=0.30, CoolMech=0.42, InkFade=900.0, InkGroundFade=420.0, HatchTurn=1.0)

# a Custom node may not hold functions, but it may hold a struct that has them
PEN = r'''
struct DHPen {
  // strokes laid along the angle a (radians), in a flat plane; the two nearest of eight steps are mixed
  float4 Lay(Texture2D T, SamplerState S, float2 q, float a, float size, float mip) {
    float k = frac(a / 3.14159265) * 8.0;
    float i = floor(k), f = smoothstep(0.30, 0.70, k - i);
    float4 r = 0;
    [unroll] for (int j = 0; j < 2; j++) {
      float s = fmod(i + j, 8.0);
      float w = j ? f : 1 - f;
      float t = (s + 0.5) * 0.39269908 - 0.785398;          // the drawn strokes stand at 45 degrees in the texture
      float2 e = float2(cos(t), sin(t));
      float2 u = float2(dot(q, e), dot(q, float2(-e.y, e.x))) / (size * (1.0 + 0.17 * fmod(s * 3.0, 4.0))) + frac(s * float2(0.379, 0.617));
      [branch] if (w > 0.01) r += T.SampleLevel(S, u, mip) * w;
    }
    return r;
  }
} pen;
'''

HATCH = r'''
float4 hat = 0;
[branch] if (lit < 0.99 || isRock > 0.5) {
  float3 tw = pow(an, 5.0);
  tw /= tw.x + tw.y + tw.z;
  float2 wp2 = WP.xy * 0.01;
  float4 big = Texture2DSampleLevel(StreakTex, StreakTexSampler, wp2 / float2(190.0, 105.0) + 0.17, DHMIP(105.0));    // b and a are smooth, 20 and 55 m wide
  // down the slope, wandering a little; on level ground the wandering is all there is
  float2 lean = Nn.xy * 5.0 * lerp(1.0, smoothstep(25.0, 60.0, distM), isTerr) + (big.ab - 0.5) * 2.4;      // close by the normal holds ripples, not slope
  float aTop = atan2(lean.y, lean.x) + (big.b - 0.5) * 1.1 * HatchTurn;
  float aSide = 1.15 + (big.b - 0.5) * 1.8 * HatchTurn;
  float2 sway = (big.ab - 0.5) * 0.10;                   // broad and smooth: anything finer than the strokes would tear them
  float sizes[3] = {2.6, 21.0, 160.0};
  float parts[3] = {nearW, (1 - nearW) * (1 - farW), (1 - nearW) * farW};
  [loop] for (int h = 0; h < 3; h++) {
    [branch] if (parts[h] > 0.01) {
      float sz = sizes[h], mp = DHMIP(sz);
      float2 sw = sway * sz;
      float4 q = 0;
      [branch] if (tw.z > 0.04) q += tw.z * pen.Lay(HatchTex, HatchTexSampler, wp2 + sw, aTop, sz, mp);
      [branch] if (tw.x > 0.04) q += tw.x * pen.Lay(HatchTex, HatchTexSampler, WP.yz * 0.01 + sw, aSide, sz, mp);
      [branch] if (tw.y > 0.04) q += tw.y * pen.Lay(HatchTex, HatchTexSampler, WP.xz * 0.01 + sw, aSide + 0.35, sz, mp);
      hat += q * parts[h];
    }
  }
  // the pen lifts: whole patches of a shadow stay plain wash
  hat *= lerp(1.0, smoothstep(0.36, 0.58, big.b * 0.6 + nz1.r * 0.4), isTerr * 0.8);
}
'''

COOL = r'''
// ---- shadows turn cool: same darkness, another hue; on sand the cool grows with the depth of the shade, so ripples and gentle slopes stay warm
float crag = isTerr * (1 - smoothstep(0.70, 0.84, Nn.z));                             // cliffs of the landscape are drawn as rock
float3 coolC = isTerr * lerp(ShadeSand.rgb, ShadeRock.rgb, crag) + isRock * ShadeRock.rgb + (isMech + isCity) * ShadeMech.rgb;
coolC *= dot(shC, float3(0.30, 0.59, 0.11)) / max(dot(coolC, float3(0.30, 0.59, 0.11)), 0.01);
float coolA = (isTerr * lerp(CoolSand, CoolRock, crag) * (1 - smoothstep(LitThreshold - 0.17, LitThreshold - 0.05, Lw)) + isRock * CoolRock + (isMech + isCity) * CoolMech) * (1 - lit) * (1 - Storm * 0.75);
col = lerp(col, lb * coolC, coolA);
'''


def _swap(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('paint code changed, expected once: ' + a[:70])
    return s.replace(a, b)


def _cut(s, a, b):
    """drops everything from line start a up to line start b"""
    i, j = s.index(a), s.index(b)
    return s[:i] + s[j:]


def repaint(s):
    s = _cut(s, 'float4 hN = ', 'float nearW = ')
    s = _swap(s, 'float4 hat = lerp(lerp(hF, hFF, farW), hN, nearW);\n', '')
    s = _swap(s, 'float3 col = BaseColor.rgb * tone;\n', 'float3 col = BaseColor.rgb * tone;' + COOL)
    # the hatching is worked out where it is used, once it is known what lies in shadow
    s = _swap(s, 'float3 inkLocal = lerp(InkColor.rgb, col * float3(0.34, 0.26, 0.21), 0.36);',
              HATCH + 'float ground = saturate(isTerr + isRock * 0.7);\n'
              'float3 inkBase = lerp(InkNear.rgb, InkGround.rgb, ground);\n'
              'float3 inkLocal = lerp(inkBase, col * float3(0.36, 0.27, 0.27), 0.36);')
    s = _swap(s, 'float classH = lerp(0.30, 0.85, isRock)', 'float classH = lerp(0.30, 0.85, isRock) + isTerr * 0.32')
    s = _swap(s, 'float thin = lerp(1.0, 0.6, saturate(distM / 500.0));', 'float thin = lerp(1.0, 0.42, saturate(distM / 700.0));')
    # the half of an object's outline that lies on the ground belongs to the object, not to the ground
    s = _swap(s, 'ink *= lerp(1.0, 0.55, saturate(distM / 2600.0));', 'float own = 0;\n[branch] if (ink > 0.02 && ground > 0.5) {\n'
              '  own = max(max(SceneTextureLookup(uv + float2(-o2.x, 0), 25, false).r, SceneTextureLookup(uv + float2(o2.x, 0), 25, false).r),\n'
              '            max(SceneTextureLookup(uv + float2(0, -o2.y), 25, false).r, SceneTextureLookup(uv + float2(0, o2.y), 25, false).r));\n'
              '  own = step(0.5, own);\n  ground *= 1 - own;\n  inkBase = lerp(inkBase, InkNear.rgb, own);\n  inkLocal = lerp(inkLocal, inkBase, own);\n}\n'
              'ink *= lerp(1.0, 0.55, saturate(distM / 2600.0));')
    # strength: a line on the ground sinks away sooner than the outline of a machine
    s = _swap(s, 'ink *= lerp(1.0, 0.55, saturate(distM / 2600.0));',
              'float inkFade = exp(-max(distM - 40.0, 0.0) / lerp(InkFade, InkGroundFade, ground));\n'
              'ink *= lerp(0.07, 1.0, inkFade) * lerp(1.0, 0.60 + 0.25 * pres, isTerr);')
    s = _swap(s, 'float3 inkC = lerp(inkLocal, InkColor.rgb, inkSil * 0.55);', 'float3 inkC = lerp(inkLocal, inkBase, inkSil * 0.55);')
    s = _swap(s, 'inkC = lerp(inkC, hc * 0.55, saturate(distM / 3000.0) * 0.5);',
              'inkC = lerp(inkC, lerp(InkFar.rgb, hc * 0.7, Storm), smoothstep(60.0, 900.0, distM));')
    return PEN + s


def inputs(g):
    return [(k, g.vp(k, dm.lin(v))) for k, v in COLOURS.items()] + [(k, g.sp(k, v)) for k, v in NUMBERS.items()]
