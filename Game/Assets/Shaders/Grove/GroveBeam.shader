// Sunbeams through the gaps in the roots. They only add light.
Shader "Ottie Run/Grove Beam"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent+20" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One, Zero One
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Beam
            #pragma fragment Fill
            #include "Grove.hlsl"
            struct Seen { float4 position : SV_POSITION; half3 color : TEXCOORD0; };
            Seen Beam(float4 place : POSITION)
            {
                float3 world = TransformObjectToWorld(place.xyz), way = world - _WorldSpaceCameraPos;
                float near = smoothstep(1, 5, length(way)) * (1 - Beyond(way));
                // One whole wave in a tile, so nothing jumps when the first tile changes.
                float shimmer = 0.85 + 0.15 * sin(_Time.y * 0.7 - world.x * 3 - (world.z - _GroveStart) * TWO_PI / 16);
                Seen f;
                f.position = TransformWorldToHClip(world);
                f.color = (half3)(float3(1, 0.76, 0.36) * place.w * near * shimmer * 0.85);
                return f;
            }
            float4 Fill(Seen f) : SV_Target { return float4(f.color, 0); }
            ENDHLSL
        }
    }
}
