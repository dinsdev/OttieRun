// The soft dark patch where an obstacle keeps the sky off the ground.
Shader "Ottie Run/Grove Under"
{
    Properties { _Under ("Open sky", 2D) = "white" {} _Alpha ("Alpha", Float) = 1 _Depth ("Depth", Float) = 1 _Length ("Length", Float) = 99 }
    SubShader
    {
        // After the trail and before the characters could ever stand on it in the queue's order.
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-10" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend DstColor Zero, Zero One
            ZWrite Off
            // The far half of a big log's patch is turned around.
            Cull Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Patch
            #pragma fragment Fill
            #include "Grove.hlsl"
            TEXTURE2D(_Under); SAMPLER(sampler_Under);
            float _Alpha, _Depth, _Length;
            struct Seen { float4 position : SV_POSITION; float2 chart : TEXCOORD0; float share : TEXCOORD1; };
            Seen Patch(float3 place : POSITION, float2 chart : TEXCOORD0)
            {
                place.z = min(place.z, _Length);
                float3 world = TransformObjectToWorld(place), way = world - _WorldSpaceCameraPos;
                float4 here = GroveLight(world);
                float sky = dot(here.rgb, 0.333), sun = dot(GROVE_OPEN, 0.333) * here.w;
                Seen f;
                f.position = TransformWorldToHClip(world);
                f.chart = chart;
                // Only the sky's share of the light goes missing, and the haze covers it with distance.
                f.share = _Alpha * sky / max(sky + sun, 0.01) * (1 - Haze(way).a) * (1 - Beyond(way));
                return f;
            }
            float4 Fill(Seen f) : SV_Target
            {
                return float4(lerp(1, pow(SAMPLE_TEXTURE2D(_Under, sampler_Under, f.chart).r, _Depth).xxx, f.share), 1);
            }
            ENDHLSL
        }
    }
}
