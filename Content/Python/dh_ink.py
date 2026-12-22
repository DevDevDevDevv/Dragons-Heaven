"""The hand of the open world's paint pass: pen hatching, ink and cool shadows. dh_world_mat.fast_pp_code() runs its text through repaint().

Hatching    three planes blended by the slope of the ground instead of switched. On the ground plane the strokes run down the slope: the angle is
            cut into steps, and every step has its own turn, size and place in the texture, so no two neighbouring patches repeat each other.
Ink         sepia close by, terracotta on ground and rock, indigo far off; width and strength go down with depth.
Shadows     keep the darkness ShadowTint gives them (the weather drives that) and move to a cool hue chosen per kind of surface. On sand some of
            the warm ground shows through in washes, and darker violet strokes lie inside.
Edges       of shadows on sand break into dots and dragged strokes over a band about a metre wide; close to the player's machine they stay crisp.
Machines    take a thin warm line on the edge that looks at the sun.
Retro OVA   (settings menu) flat bands on machines and small bare chips along their edges.
"""
from dhkit import *
import dh_materials as dm

COLOURS = dict(InkNear='#4A2A1C', InkGround='#7C4428', InkFar='#6E6C94',
               ShadeSand='#83849A', ShadeRock='#877C9C', ShadeMech='#6F9AA0',
               ShadeDeep='#544F72', RimColour='#FFE0A2')
NUMBERS = dict(EdgeWidth=0.75, WarmBack=0.13, RimAmount=0.80, CoolSand=0.74, CoolRock=0.30, CoolMech=0.42, InkFade=900.0, InkGroundFade=420.0, HatchTurn=1.0)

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

EDGE = r'''
// ---- the edge of a shadow on sand: how near it is comes from what lies round about, and a field of dots and strokes decides who is lit
float pxw = distM * 2.0 * tan(radians(36.0)) * px.y;      // metres a pixel spans
float3 fromPawn = WP - Anchor.xyz;
float close = Anchor.w > 1.0 ? 1 - smoothstep(Anchor.w * 0.8, Anchor.w * 1.6, length(fromPawn.xy)) : 0;
float band = 0;
[branch] if (isTerr > 0.5 && distM < 1500.0 && Storm < 0.9) {
  float rad = clamp(EdgeWidth * lerp(1.0, 0.12, close) / pxw, 1.0, 20.0);
  float flat = clamp(abs(dot(Nn, Vd)), 0.22, 1.0);
  float sum = lit, wt = 1;
  [loop] for (int e = 0; e < 6; e++) {
    float ea = e * 1.0472 + 0.35;
    float2 eu = uv + float2(cos(ea), sin(ea) * flat) * rad * ((e % 2) ? 1.0 : 0.55) * px;
    float eb2 = dot(SceneTextureLookup(eu, 5, false).rgb, float3(0.30, 0.59, 0.11));
    float ew = step(SceneTextureLookup(eu, 25, false).r, 0.5) * step(0.004, eb2);
    sum += ew * smoothstep(LitThreshold - 0.05, LitThreshold + 0.05, dot(SceneTextureLookup(eu, 14, false).rgb, float3(0.30, 0.59, 0.11)) / (max(eb2, 0.02) * SunRef) + wob);
    wt += ew;
  }
  float pl = sum / wt;
  band = saturate(4.0 * pl * (1 - pl)) * (1 - close);
  [branch] if (band > 0.01) {
    float cs = 0.075 * exp2(max(0.0, ceil(log2(max(pxw * 3.4 / 0.075, 0.001)))));       // a dot never gets smaller than a few pixels
    float2 q = WP.xy * 0.01 / cs;
    q.x += 0.5 * fmod(abs(floor(q.y)), 2.0);
    float2 qi = floor(q);
    float2 rnd = frac(sin(float2(dot(qi, float2(127.1, 311.7)), dot(qi, float2(269.5, 183.3)))) * 43758.5453);
    float dots = saturate(length(q - qi - 0.5 - (rnd - 0.5) * 0.45) * 1.25 + (rnd.x - 0.5) * 0.35);
    float drag = 1 - smoothstep(0.10, 0.75, br.g);                                      // strokes along the ripples
    float thr = lerp(0.12, 0.88, lerp(dots, drag, 0.38));
    lit = lerp(lit, smoothstep(thr - 0.13, thr + 0.13, pl), smoothstep(0.01, 0.12, band) * (1 - Storm));
  }
}
'''

BANDS = r'''
// ---- Retro OVA: a machine is three flat tones with clean edges and nothing in between
[branch] if (Retro > 0.01 && isMech > 0.5) {
  float b1 = smoothstep(LitThreshold - 0.008, LitThreshold + 0.008, L), b2 = smoothstep(LitThreshold + 0.17, LitThreshold + 0.186, L);
  float3 t3 = lerp(lerp(shC * 0.94, lerp(shC, LitTint.rgb, 0.58), b1), LitTint.rgb * 1.08, b2);
  tone = lerp(tone, t3, Retro);
  lit = lerp(lit, b1, Retro);
}
'''

RIM = r'''
// ---- machines: a thin warm line on the edge that looks at the sun, just inside the ink
[branch] if (isMech > 0.5 && distM < 900.0) {
  float3 vx = normalize(Vx), vy = normalize(Vy), sun3 = normalize(SunDir.xyz);
  float2 sw2 = float2(dot(sun3, vx), dot(sun3, vy));
  sw2 /= max(length(sw2), 0.001);
  float hgt = 1.0 / (px.y * 1080.0);
  float rw = w2 * 1.05 + clamp(0.045 / pxw, 1.1, 3.0) * hgt;
  float2 ru = uv + sw2 * rw * px;
  float gapR = SceneTextureLookup(ru, 1, false).r - depth;
  float rimR = smoothstep(60.0, 110.0, gapR - depth * 0.004) * smoothstep(-0.25, 0.25, dot(Nn, sun3));
  col = lerp(col, RimColour.rgb * (0.80 + 0.20 * saturate(lb * 3.0)), rimR * RimAmount * lerp(0.35, 1.0, lit) * (1 - 0.7 * Storm) * (1 - smoothstep(300.0, 900.0, distM)));
  // chips: bare metal where an edge has lost its paint. The noise is pinned to the player's machine, so it does not swim as the machine walks
  [branch] if (Retro > 0.01 && distM < 160.0) {
    float2 fl = fromPawn.xy * Turn.x + float2(fromPawn.y, -fromPawn.x) * Turn.y;
    float3 fp = lerp(WP, float3(fl, fromPawn.z), step(0.5, close)) * 0.01;
    float cn = Texture2DSampleLevel(PaintTex, PaintTexSampler, fp.xz * 0.21 + fp.y * 0.13, 0).g * 0.6 + Texture2DSampleLevel(PaintTex, PaintTexSampler, fp.yz * 0.55 + 0.3, 0).g * 0.4;
    float convex = dot(nR - nL, vx) + dot(nD - nU, vy);
    float chip = smoothstep(0.34, 0.66, convex) * smoothstep(0.585, 0.625, cn) * step(max(max(sL, sR), max(sU, sD)), 2.5) * step(1.5, min(min(sL, sR), min(sU, sD)));
    col = lerp(col, float3(1.0, 0.95, 0.84), chip * Retro * lerp(0.25, 0.9, lit));
    chipped = chip * Retro;
  }
}
'''

COOL = r'''
// ---- shadows turn cool: same darkness, another hue; on sand the cool grows with the depth of the shade, so ripples and gentle slopes stay warm
float crag = isTerr * (1 - smoothstep(0.70, 0.84, Nn.z));                             // cliffs of the landscape are drawn as rock
float3 coolC = isTerr * lerp(ShadeSand.rgb, ShadeRock.rgb, crag) + isRock * ShadeRock.rgb + (isMech + isCity) * ShadeMech.rgb;
coolC = lerp(coolC, ShadeDeep.rgb * 1.35, isTerr * 0.45 * smoothstep(0.40, 0.60, br.b * 0.55 + nz1.g * 0.45));         // darker washes gather in patches
coolC *= dot(shC, float3(0.30, 0.59, 0.11)) / max(dot(coolC, float3(0.30, 0.59, 0.11)), 0.01);
float coolA = (isTerr * lerp(CoolSand, CoolRock, crag) * (1 - smoothstep(LitThreshold - 0.17, LitThreshold - 0.05, Lw)) + isRock * CoolRock + (isMech + isCity) * CoolMech) * (1 - lit) * (1 - Storm * 0.75);
// the warm ground shows through the wash, here more, there less
coolA *= 1 - isTerr * WarmBack * lerp(0.55, 1.45, smoothstep(0.30, 0.70, br.r * 0.5 + nz2.g * 0.5));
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
    s = _swap(s, 'float hi = smoothstep(0.80, 0.84, L + wob * 0.6);', EDGE + 'float hi = smoothstep(0.80, 0.84, L + wob * 0.6);')
    s = _swap(s, 'tone *= 1.0 + hi * float3(0.09, 0.07, 0.01);\n', 'tone *= 1.0 + hi * float3(0.09, 0.07, 0.01);\n' + BANDS)
    s = _swap(s, 'float bw = 1 - smoothstep(600.0, 2000.0, distM);', 'float bw = (1 - smoothstep(600.0, 2000.0, distM)) * (1 - 0.8 * Retro * isMech);')
    s = _swap(s, 'float inkSil = saturate(max(eD2, eSil));', 'float chipped = 0;' + RIM + 'float inkSil = saturate(max(eD2, eSil));')
    s = _swap(s, 'col = lerp(col, lerp(col * float3(0.62, 0.56, 0.60), inkLocal, 0.35), saturate(hm));',
              '// inside a shadow on sand the strokes are violet; near its edge a second set crosses them\n'
              'hm = max(hm, isTerr * (1 - lit) * hat.g * HatchStrength * (0.22 + 0.55 * band));\n'
              'float3 inShade = lerp(lerp(col * float3(0.62, 0.56, 0.60), inkLocal, 0.35), lerp(col * float3(0.66, 0.60, 0.80), ShadeDeep.rgb, 0.45), isTerr * (1 - Storm));\n'
              'col = lerp(col, inShade, saturate(hm));\n'
              '// the shadow is deepest under the machine itself\n'
              'col *= 1 - isTerr * (1 - lit) * 0.20 * (Anchor.w > 1.0 ? 1 - smoothstep(Anchor.w * 0.10, Anchor.w * 0.65, length(fromPawn.xy)) : 0);')
    s = _swap(s, 'float ink = saturate(max(inkSil, inkFine * (0.62 + 0.38 * pres))) * LineStrength;', 'inkFine *= 1 - chipped;\nfloat ink = saturate(max(inkSil, inkFine * (0.62 + 0.38 * pres))) * LineStrength;')
    s = _cut(s, 'float4 hN = ', 'float nearW = ')
    s = _swap(s, 'float4 hat = lerp(lerp(hF, hFF, farW), hN, nearW);\n', '')
    s = _swap(s, 'float3 col = BaseColor.rgb * tone;\n', 'float3 col = BaseColor.rgb * tone;' + COOL)
    # the hatching is worked out where it is used, once it is known what lies in shadow
    s = _swap(s, 'float3 inkLocal = lerp(InkColor.rgb, col * float3(0.34, 0.26, 0.21), 0.36);',
              HATCH + 'float ground = saturate(isTerr + isRock * 0.7);\n'
              'float3 inkBase = lerp(InkNear.rgb, InkGround.rgb, ground);\n'
              'float3 inkLocal = lerp(inkBase, col * float3(0.36, 0.27, 0.27), 0.36);')
    s = _swap(s, 'float classH = lerp(0.30, 0.85, isRock)', 'float classH = lerp(0.30, 0.85, isRock) + isTerr * 0.50')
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
