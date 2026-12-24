// Morning sky, with the picture of the far hills and clouds.
Shader "Ottie Run/Grove Sky"
{
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Pass
        {
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Dome
            #pragma fragment Fill
            #include "Grove.hlsl"
            struct Seen { float4 position : SV_POSITION; float3 way : TEXCOORD0; };
            Seen Dome(float4 place : POSITION)
            {
                Seen f;
                f.way = mul((float3x3)UNITY_MATRIX_M, place.xyz);
                f.position = TransformObjectToHClip(place.xyz);
                return f;
            }
            float4 Fill(Seen f) : SV_Target { return float4(Horizon(f.way) * Vignette(f.position.xy), 1); }
            ENDHLSL
        }
    }
}
