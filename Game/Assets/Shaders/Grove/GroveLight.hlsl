// What the grove's light does to anything on the trail. The characters use this part too.
#ifndef OTTIE_GROVE_LIGHT
#define OTTIE_GROVE_LIGHT

#define GROVE_BRIGHT 6.0
// The film's sun. 54 degrees high and 37 degrees to the left, ahead of Ottie.
#define GROVE_SUN float3(-0.35374, 0.80902, 0.46942)
// Its light on open ground, measured in Blender.
#define GROVE_OPEN float3(1.545, 1.313, 0.865)

TEXTURE2D_ARRAY(_GroveLight);
SAMPLER(sampler_GroveLight);
float _GroveSlices[16];  // The layer for each tile in view, from the last one behind
float _GroveStart;       // Where the first of them begins

float3 GroveSpot(float3 world)
{
    float along = (world.z - _GroveStart) / 16, tile = clamp(floor(along), 0, 15);
    return float3(clamp(world.x, -2.85, 2.85) / 6.4 + 0.5, saturate(along - tile), _GroveSlices[(int)tile]);
}

/// Sky light on the ground below, and in w the share of the sun that gets through to a point.
float4 GroveLight(float3 world)
{
    float3 sky = GroveSpot(world);
    // Follow the sun's ray down to the trail, where the shade was recorded.
    float3 sun = GroveSpot(world - GROVE_SUN / GROVE_SUN.y * max(0, world.y));
    float3 coded = SAMPLE_TEXTURE2D_ARRAY_LOD(_GroveLight, sampler_GroveLight, sky.xy, sky.z, 3).rgb;
    return float4(coded * coded * GROVE_BRIGHT,
        SAMPLE_TEXTURE2D_ARRAY_LOD(_GroveLight, sampler_GroveLight, sun.xy, sun.z, 1).a);
}

/// The film grade, then the grove scene's own view transform, Khronos PBR Neutral.
float3 Develop(float3 c)
{
    c = pow(max(c * float3(1.12, 1.03, 0.88) + float3(-0.001, 0.001, 0.004), 0), float3(1.01, 1.02, 1.03));
    float low = min(c.r, min(c.g, c.b));
    c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
    float peak = max(c.r, max(c.g, c.b));
    if (peak < 0.76) return c;
    float fresh = 1 - 0.0576 / (peak + 0.24 - 0.76);
    c *= fresh / peak;
    return saturate(lerp(c, fresh, 1 - 1 / (0.15 * (peak - fresh) + 1)));
}

float Vignette(float2 pixel)
{
    float2 d = (pixel / _ScaledScreenParams.xy - float2(0.5, 0.55)) * float2(0.8, 1);
    return 1 - 0.32 * smoothstep(0.30, 0.75, length(d));
}
#endif
