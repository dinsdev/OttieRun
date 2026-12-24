// The boulder. It turns, so its light can not be stored in it like that of the other obstacles.
// Each point keeps its own color, which way it faces and how open it is. The sun is worked out here,
// and the light from the sky and from sunny soil around it comes from a white ball lit in Blender.
#ifndef OTTIE_GROVE_BOULDER
#define OTTIE_GROVE_BOULDER
#include "Grove.hlsl"
#include "GroveBallLight.hlsl"
TEXTURE2D(_Paint); SAMPLER(sampler_Paint);
TEXTURE2D(_Moss); SAMPLER(sampler_Moss);
float _Alpha;
#define COOL 0.8
#define PALE float3(0.90, 1.0, 1.22)
#define DARK 0.84
#define LIGHT 1.62

struct Point { float3 place : POSITION; float4 dye : COLOR; float4 faces : TEXCOORD0; float4 own : TEXCOORD2; float2 chart : TEXCOORD1; };
struct Seen
{
    float4 position : SV_POSITION;
    float4 dye : TEXCOORD0;     // Moss cover in w
    float4 way : TEXCOORD1;     // Stone grain in w
    float2 chart : TEXCOORD2;
    float4 faces : TEXCOORD3;   // The share of the sun that gets here in w
    float4 around : TEXCOORD4;  // Light from everywhere but the sun, and in w how open the point is
};

Seen Boulder(Point v)
{
    float3 world = TransformObjectToWorld(v.place);
    float3 faces = normalize(mul((float3x3)UNITY_MATRIX_M, v.faces.xyz * 2 - 1));
    float4 here = GroveLight(world);
    // As for the other obstacles. The trail records light from above, and this also gets it from the sides.
    float3 sky = 1.45 * lerp(here.rgb, dot(here.rgb, 0.333), 0.5);
    Seen f;
    f.way = float4(world - _WorldSpaceCameraPos, v.dye.a);
    f.position = TransformWorldToHClip(world);
    f.dye = float4(v.dye.rgb * v.dye.rgb, v.faces.a);
    f.chart = CHART_LOW + CHART_SIZE * v.chart;
    f.faces = float4(faces, here.w);
    float3 around = Ball(BALL_SKY, faces) * sky + Ball(BALL_BOUNCE, faces) * GROVE_OPEN * here.w;
    // Next to the orange trail the stone has to look cool, as in the approved picture. So the stone, not
    // the moss, gives up most of the soil's color. The side away from the light is darker than in the bake, which
    // shows the flat faces and that it turns.
    float gray = dot(around, float3(0.3, 0.5, 0.2));
    around = lerp(around, gray * PALE, COOL * v.dye.a);
    around *= lerp(DARK, LIGHT, 0.5 + 0.5 * dot(faces, GROVE_SUN));
    f.around = float4(around * v.own.a + Light8(v.own.rgb), v.own.a);
    return f;
}

float3 Stone(Seen f)
{
    float pile = lerp(0.5, SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart * 6.3).r, 0.5);
    float speck = SAMPLE_TEXTURE2D(_Paint, sampler_Paint, f.chart).r;
    float grain = lerp(1, 2 * speck, 0.55 * f.way.w) * lerp(1, 2 * pile, f.dye.w);
    // On flat ground the sun comes in at an angle, and its light was measured there.
    float3 sun = GROVE_OPEN * f.faces.w * saturate(dot(normalize(f.faces.xyz), GROVE_SUN)) / GROVE_SUN.y * lerp(1, f.around.w, 0.5);
    sun = lerp(sun, dot(sun, float3(0.3, 0.5, 0.2)) * PALE, 0.55 * COOL * f.way.w);
    return Finish(Hazed(f.dye.rgb * grain * (f.around.rgb + sun), f.way.xyz), f.way.xyz).rgb;
}
#endif
