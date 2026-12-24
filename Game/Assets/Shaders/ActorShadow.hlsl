// The character's own soft shadow, wide like the film's large lamps. The coat reads it once a
// point in a compute pass, and the painted parts read it in their vertex shader.
#ifndef OTTIE_ACTOR_SHADOW
#define OTTIE_ACTOR_SHADOW

TEXTURE2D_SHADOW(_SelfShadow);
float4x4 _SunView;
float4 _Sun;        // Direction toward the light, shell count in w

float SelfShadow(float3 p, float3 n, int taps, float spread)
{
    float3 q = mul(_SunView, float4(p + n * 0.016 + _Sun.xyz * 0.010, 1)).xyz;
    float2 at = float2(q.x, -q.y) * 0.5 + 0.5;
#if UNITY_REVERSED_Z
    q.z = 1 - q.z;
#endif
    float sum = 0;
    for (int i = 0; i < taps; i++)
    {
        float r = sqrt((i + 0.5) / taps) * spread, a = i * 2.399963;
        sum += SAMPLE_TEXTURE2D_SHADOW(_SelfShadow, sampler_LinearClampCompare,
            float3(at + r * float2(cos(a), sin(a)), q.z));
    }
    return sum / taps;
}

#endif
