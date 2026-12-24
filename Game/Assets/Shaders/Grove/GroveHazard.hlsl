// Trunk, log and branch. Blender lit each one by the sun alone and by the sky alone, so the two
// can be mixed for the spot where it stands, in the open or under the roots. The faint light of
// its own is the same everywhere.
#ifndef OTTIE_GROVE_HAZARD
#define OTTIE_GROVE_HAZARD
#include "Grove.hlsl"
TEXTURE2D(_Paint); SAMPLER(sampler_Paint);
TEXTURE2D(_Moss); SAMPLER(sampler_Moss);
float _Alpha;
// How much of the moss picture shows. A big log is seen from closer and from above.
#ifndef MOSS_DEPTH
#define MOSS_DEPTH 0.22
#endif

struct Point { float3 place : POSITION; float4 sun : COLOR; float4 sky : TEXCOORD0; float4 own : TEXCOORD2; float2 chart : TEXCOORD1; };
struct Seen
{
    float4 position : SV_POSITION;
    float4 color : TEXCOORD0;   // Moss cover in w
    float4 way : TEXCOORD1;     // Bark in w
    float2 chart : TEXCOORD2;
};

Seen Hazard(Point v)
{
    float3 world = TransformObjectToWorld(v.place);
    float4 here = GroveLight(world);
    // The trail records light from above. Something that stands on it also gets light from the
    // sides, and the trail's own warm bounce is already in its picture.
    float3 around = 1.45 * lerp(here.rgb, dot(here.rgb, 0.333), 0.5);
    // Under the roots the trail between two lamps is dim and blue, but a trunk's crown, marked in
    // own.a, still stands in their light.
    float crown = v.own.a * smoothstep(0.95, 1.2, here.b / max(here.r, 0.01)) * (1 - here.w);
    around = lerp(around, 1.45 * dot(here.rgb, 0.333) * float3(2.0, 3.0, 3.7), crown);
    Seen f;
    f.way = float4(world - _WorldSpaceCameraPos, v.sun.a);
    f.position = TransformWorldToHClip(world);
    f.color = float4(Light8(v.sun.rgb) * GROVE_OPEN * here.w + Light8(v.sky.rgb) * around + Light8(v.own.rgb), v.sky.a);
    f.chart = CHART_LOW + CHART_SIZE * v.chart;
    return f;
}

float3 Wood(Seen f)
{
    float pile = lerp(0.47, SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart * 6.3).r, MOSS_DEPTH);
    float3 bark = SAMPLE_TEXTURE2D(_Paint, sampler_Paint, f.chart).rgb;
    bark.r *= Ridges(bark.gb, f.chart, f.way.xyz, 0.4);
    float grain = 2 * lerp(bark.r, pile, f.color.w);
    float3 color = Hazed(f.color.rgb * lerp(1, grain, f.way.w), f.way.xyz);
    return Finish(color, f.way.xyz).rgb;
}
#endif
