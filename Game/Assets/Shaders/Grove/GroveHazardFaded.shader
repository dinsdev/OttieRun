// An obstacle between Ottie and the camera. Its nearest surface is found first, so the back
// of the wood never shows through the front.
Shader "Ottie Run/Grove Hazard Faded"
{
    Properties { _Paint ("Bark", 2D) = "grey" {} _Moss ("Moss", 2D) = "grey" {} _Alpha ("Alpha", Float) = 1 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent" }
        Pass
        {
            Name "Nearest"
            Tags { "LightMode" = "SRPDefaultUnlit" }
            ColorMask 0
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Hazard
            #pragma fragment Nothing
            #include "GroveHazard.hlsl"
            float4 Nothing() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Hazard
            #pragma fragment Fill
            #include "GroveHazard.hlsl"
            float4 Fill(Seen f) : SV_Target { return float4(Wood(f), _Alpha); }
            ENDHLSL
        }
    }
}
