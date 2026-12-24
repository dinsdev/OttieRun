// The mossy banks and the hills behind them.
Shader "Ottie Run/Grove Bank"
{
    Properties { _Moss ("Moss", 2D) = "grey" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry+30" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Bank
            #pragma fragment Fill
            #pragma multi_compile_local_fragment _ _GROVE_FAR
            #include "Grove.hlsl"
            TEXTURE2D(_Moss); SAMPLER(sampler_Moss);

            struct Point { float4 place : POSITION; float4 light : COLOR; };
            struct Seen { float4 position : SV_POSITION; float3 color : TEXCOORD0; float3 way : TEXCOORD1; float2 chart : TEXCOORD2; };

            Seen Bank(Point v)
            {
                float3 world = TransformObjectToWorld(v.place.xyz);
                Seen f;
                f.way = world - _WorldSpaceCameraPos;
                f.position = TransformWorldToHClip(world);
                f.color = Light8(v.light.rgb);
                // Every tile starts on a whole repeat, so the pile runs through each join.
                f.chart = float2(sign(world.x) * (abs(world.x) + world.y), world.z - _GroveStart) / 4;
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                // Near the camera real sprigs stand here, so the painted ones lie in their shade.
                float near = lerp(1, 0.22, saturate((length(f.way) - 9) / 31));
                float pile = max(0.1, SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart * 3).r * 1.9 - 0.52);
                float3 color = f.color * 2 * lerp(0.5, pile, near);
                color *= lerp(1, SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart * 0.75 + float2(0.37, 0)).r, 0.45) / 0.775;
                return Finish(Hazed(color, f.way), f.way, f.position.xy);
            }
            ENDHLSL
        }
    }
}
