Shader "Ottie Run/Grove Hazard"
{
    Properties { _Paint ("Bark", 2D) = "grey" {} _Moss ("Moss", 2D) = "grey" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Hazard
            #pragma fragment Fill
            #define _GROVE_FAR
            #include "GroveHazard.hlsl"
            float4 Fill(Seen f) : SV_Target { return float4(Wood(f), 1); }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Cast
            #pragma fragment Nothing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float4 Cast(float3 place : POSITION) : SV_POSITION
            {
                return ApplyShadowClamping(TransformWorldToHClip(TransformObjectToWorld(place)));
            }
            float4 Nothing() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
