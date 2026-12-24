// Roots, trunks, stems and caps. Blender's light sits on the points and the grain comes from paint.
Shader "Ottie Run/Grove Solid"
{
    Properties
    {
        _Paint ("Bark or felt", 2D) = "grey" {}
        _Moss ("Moss", 2D) = "grey" {}
    }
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
            #pragma vertex Solid
            #pragma fragment Fill
            #pragma multi_compile_local_fragment _ _GROVE_FAR
            #pragma multi_compile_local_fragment _ _BARK _FELT
            #include "Grove.hlsl"
            TEXTURE2D(_Paint); SAMPLER(sampler_Paint);
            TEXTURE2D(_Moss); SAMPLER(sampler_Moss);

            struct Point { float4 place : POSITION; float4 light : COLOR; float2 chart : TEXCOORD0; };
            struct Seen
            {
                float4 position : SV_POSITION;
                float4 color : TEXCOORD0;   // Moss cover in w
                float3 way : TEXCOORD1;
                float2 chart : TEXCOORD2;
            };

            Seen Solid(Point v)
            {
                float3 world = TransformObjectToWorld(v.place.xyz);
                Seen f;
                f.way = world - _WorldSpaceCameraPos;
                f.position = TransformWorldToHClip(world);
                f.color = float4(Light8(v.light.rgb), v.place.w);
                f.chart = CHART_LOW + CHART_SIZE * v.chart;
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                float3 color = f.color.rgb;
            #if defined(_BARK)
                // Fine and faint, since a strong pattern here looks like scales.
                float pile = lerp(0.47, SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart * 6.3).r, 0.22);
                float3 bark = SAMPLE_TEXTURE2D_BIAS(_Paint, sampler_Paint, f.chart, -0.4).rgb;
                bark.r *= Ridges(bark.gb, f.chart, f.way, 1);
                color *= 2 * lerp(bark.r, pile, f.color.w);
            #elif defined(_FELT)
                // Its light, and the paler strands that lie on it.
                float2 wool = SAMPLE_TEXTURE2D(_Paint, sampler_Paint, f.chart / 4).rg;
                color = 1.9 * wool.r * (color + color.r * lerp(float3(0, 0.03, 0.012), float3(0, 0.09, 0.055), wool.g));
            #endif
                return Finish(Hazed(color, f.way), f.way, f.position.xy);
            }
            ENDHLSL
        }
    }
}
