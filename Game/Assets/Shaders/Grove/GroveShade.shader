// The shade of a tree out of view, on the trail under the tap line. It only takes light away.
Shader "Ottie Run/Grove Shade"
{
    Properties { _Shade ("Shade", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-11" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend DstColor Zero, Zero One
            ZWrite Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Patch
            #pragma fragment Fill
            #include "Grove.hlsl"
            TEXTURE2D(_Shade); SAMPLER(sampler_Shade);
            struct Seen { float4 position : SV_POSITION; float2 chart : TEXCOORD0; float3 world : TEXCOORD1; };
            Seen Patch(float3 place : POSITION, float2 chart : TEXCOORD0)
            {
                Seen f;
                f.world = TransformObjectToWorld(place);
                f.position = TransformWorldToHClip(f.world);
                f.chart = chart;
                return f;
            }
            half4 Fill(Seen f) : SV_Target
            {
                half3 left = SAMPLE_TEXTURE2D(_Shade, sampler_Shade, f.chart).rgb;
                // Only sun can be shaded. Where the grove's own trees already do it, nothing changes.
                return half4(lerp(1, left, saturate(GroveLight(f.world).w)), 1);
            }
            ENDHLSL
        }
    }
}
