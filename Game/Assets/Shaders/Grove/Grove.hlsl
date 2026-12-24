// Shared by everything in the grove. The light was worked out in Blender. This adds the film's
// haze and grade, as in the approved iPhone test, and hands far tiles over to the horizon picture.
#ifndef OTTIE_GROVE
#define OTTIE_GROVE
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "GroveLight.hlsl"

// These match Art/Tools/pack_grove_game.py.
#define REACH 2.4
#define CHART_LOW -8.0
#define CHART_SIZE 32.0
// Meters in one repeat of the bark.
#define BARK_SIZE 2.0

float4 _GroveEdge;      // Where tiles fade into the horizon, ahead from and to, then behind
float _GroveLeaves;     // Share of the leaves to draw

// TrailSection.Share holds the same line, to skip whole parts that would be empty.
#define GROVE_SHARE(away) (clamp(1 - ((away) - 14) / 40, 0.12, 1) * _GroveLeaves)

TEXTURE2D(_GroveFront);
TEXTURE2D(_GroveWide);

float3 Light8(float3 coded) { return coded * coded * GROVE_BRIGHT; }

/// Haze color, and how thick it is in w.
float4 Haze(float3 way)
{
    float t = smoothstep(11, 112, abs(way.z));
    float3 hue = lerp(float3(0.34, 0.60, 0.42), float3(0.66, 0.96, 0.84), t);
    float warm = 0.7 * smoothstep(0.62, 1.0, dot(normalize(way), GROVE_SUN));
    return float4(lerp(hue, float3(1.35, 1.12, 0.62), warm), t * 0.86);
}

float3 Hazed(float3 color, float3 way)
{
    float4 haze = Haze(way);
    return Develop(lerp(color, haze.rgb, haze.a));
}

float3 Sky(float3 way)
{
    float3 low = float3(0.62, 0.95, 1.02), mid = float3(0.30, 0.70, 1.12), high = float3(0.055, 0.30, 0.92);
    float3 c = way.y < 0.16 ? lerp(low, mid, saturate(way.y / 0.16)) : lerp(mid, high, saturate((way.y - 0.16) / 0.30));
    c = lerp(c, float3(2.2, 1.75, 0.95), 0.85 * smoothstep(0.74, 1.0, dot(way, GROVE_SUN)));
    return Develop(c);
}

/// The sky with the hills, trees and clouds that stand beyond the last tile.
float3 Horizon(float3 way)
{
    way = normalize(way);
    float3 sky = Sky(way);
    float2 at = float2(atan2(way.x, abs(way.z)), asin(way.y)) * (180 / PI);
    float v = saturate((at.y + 8) / 48);
    float4 far = abs(at.x) < 31.5
        ? SAMPLE_TEXTURE2D_LOD(_GroveFront, sampler_LinearClamp, float2((at.x + 32) / 64, v), 0)
        : SAMPLE_TEXTURE2D_LOD(_GroveWide, sampler_LinearClamp, float2((at.x + 90) / 180, v), 0);
    return lerp(sky, far.rgb, far.a * smoothstep(40, 38, at.y));
}

float Beyond(float3 way)
{
    return way.z > 0 ? smoothstep(_GroveEdge.x, _GroveEdge.y, way.z) : smoothstep(_GroveEdge.z, _GroveEdge.w, -way.z);
}

/// The last step for every surface. Only distant tiles pay for the horizon.
float4 Finish(float3 color, float3 way, float2 pixel)
{
#if defined(_GROVE_FAR)
    float gone = Beyond(way);
    if (gone > 0) color = lerp(color, Horizon(way), gone);
#endif
    return float4(color, 1);
}

/// How bark catches the sun on its own ridges. The picture holds their lean along the chart, and
/// the step from one pixel to the next says which way the chart lies on the surface.
float Ridges(float2 lean, float2 chart, float3 way, float depth)
{
    float3 step = ddy(way);
    float rise = dot(lean * 2 - 1, ddy(chart)) * BARK_SIZE;
    return clamp(1 - depth * rise * dot(step, GROVE_SUN) / max(dot(step, step), 1e-9), 0.6, 1.45);
}

/// A light breeze. Tall crowns move slowly and grass flutters.
float3 Breeze(float3 p, float reach)
{
    float t = _Time.y;
    float2 wind = float2(sin(t * 1.3 + p.x * 0.5 - p.z * 0.35) + 0.5 * sin(t * 2.9 - p.z * 1.7 + p.y * 2.0),
                         cos(t * 1.1 - p.z * 0.45) + 0.5 * sin(t * 3.3 + p.x * 2.3));
    wind *= 0.055 * reach + 0.012 * min(reach * 12, 1);
    return float3(wind.x, 0, wind.y);
}
#endif
