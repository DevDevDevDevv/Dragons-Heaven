"""The shade by day, dialled back (dev, 26 December 2026: the blue was too strong for a hot day). dh_world_mat.fast_pp_code() runs its text through paint().

Ground      sand, rock and paving: the wash in the shade has less colour and is dusty slate instead of violet.
Built       walls and roofs: the shade goes toward the wall's own colour and is a little deeper, so that it reads as shade and not as a second paint. Machines half as much.
Deep        creases, eaves, the inside of arches keep the full blue (near by; from afar the paint cannot tell a crease from a slope), and so does everything that looks down.
Warm        shade that the evening sun has coloured already is left alone.
Night       is not touched: everything here is multiplied with the day, which is 0 once Night is 1. Aboard the airship and in the hall of the guild nothing changes either.

The numbers are parameters of PP_DH_PaintWorld: DayFade (how much colour goes), DaySlate (how far the ground turns to slate), DayOwn (how far walls turn to their own
colour), DayDepth (how much light the shade of walls loses), DayDeep (how much of the blue creases keep)."""
from dhkit import *
import dh_materials as dm

NUMBERS = dict(DayFade=0.28, DaySlate=0.72, DayOwn=0.52, DayDepth=0.22, DayDeep=1.0)

DAY = r'''
// ---- by day the shade is dusty, not blue; only deep places keep the full colour
float day7 = (1 - smoothstep(0.0, 0.5, Night)) * (1 - 0.6 * Storm) * step(Calm, 0.001) * (Ride.w > 1.0 && length(WP - Ride.xyz) < Ride.w ? 0.0 : 1.0);
[branch] if (day7 > 0.01 && lb >= 0.004) {
  float shade7 = day7 * (1 - lit) * (1 - glow) * (1 - saturate(lampP * 2.0)) * (1 - DayDeep * max(smoothstep(0.35, 0.90, max(crease, wide)) * (1 - smoothstep(15.0, 45.0, distM)), smoothstep(0.45, 0.85, -Nn.z) * (1 - smoothstep(40.0, 90.0, distM))));   // the second: what looks down, under eaves, awnings and arches
  shade7 *= smoothstep(0.25, 0.65, col.b / max(col.r, 0.001));                     // what the low sun has made warm stays as warm as it is
  float level7 = smoothstep(0.55, 0.80, Nn.z + stroke * 0.12);
  float land7 = saturate(isTerr + isRock + isCity * level7), wall7 = isCity * (1 - level7) + isMech * 0.5;
  float lum7 = dot(col, float3(0.30, 0.59, 0.11));
  float3 slate7 = DaySlateColour.rgb / max(dot(DaySlateColour.rgb, float3(0.30, 0.59, 0.11)), 0.01);
  slate7 = lerp(slate7, float3(1, 1, 1), 0.42 * isTerr);                                  // next to yellow sand grey looks blue by itself
  float3 dust7 = lerp(lerp(lum7.xxx, col, 1 - DayFade), slate7 * lum7, DaySlate);
  float3 own7 = lerp(col, BaseColor.rgb * lum7 / max(lb, 0.004), DayOwn);
  own7 = lerp(own7, dot(own7, float3(0.30, 0.59, 0.11)).xxx, DayFade * 0.6) * (1 - DayDepth);
  col = lerp(col, dust7, shade7 * land7);
  col = lerp(col, own7, shade7 * wall7);
}
'''


def paint(s):
    k = 'if (lb < 0.004) col = scene;'
    i = s.rindex(k)
    s = s[:i] + DAY + s[i:]
    # the pen strokes inside a shadow on sand go the same way; at night to the bit as before
    a, b = 'lerp(col * float3(0.66, 0.60, 0.80), ShadeDeep.rgb * lerp(1.0, 0.22, Night), 0.45)', 1
    if s.count(a) != b:
        raise RuntimeError('paint code changed: the strokes in the shade')
    return s.replace(a, 'lerp(col * lerp(float3(0.66, 0.60, 0.80), float3(0.64, 0.63, 0.70), day7), lerp(ShadeDeep.rgb * lerp(1.0, 0.22, Night), col * 0.62, 0.6 * day7), 0.45)')


def inputs(g):
    return [('DaySlateColour', g.vp('DaySlateColour', dm.lin('#808A94')))] + [(k, g.sp(k, v)) for k, v in NUMBERS.items()]
