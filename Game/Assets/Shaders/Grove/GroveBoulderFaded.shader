// A boulder between Ottie and the camera, drawn like the other faded obstacles.
Shader "Ottie Run/Grove Boulder Faded"
{
    Properties { _Paint ("Grain", 2D) = "grey" {} _Moss ("Moss", 2D) = "grey" {} _Alpha ("Alpha", Float) = 1 }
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
            #pragma vertex Boulder
            #pragma fragment Nothing
            #include "GroveBoulder.hlsl"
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
            #pragma vertex Boulder
            #pragma fragment Fill
            #include "GroveBoulder.hlsl"
            float4 Fill(Seen f) : SV_Target { return float4(Stone(f), _Alpha); }
            ENDHLSL
        }
    }
}
