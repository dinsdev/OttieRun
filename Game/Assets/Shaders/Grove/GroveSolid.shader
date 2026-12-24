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
                centroid float4 color : TEXCOORD0;   // Moss cover in w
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
                // The moss ends tuft by tuft, and the bark just below it is brown and lies in its shade.
                // The real sprigs are lighter than this, as in the film.
                float pile = SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart).r;
                float cover = smoothstep(0.25, 0.75, f.color.w + (pile - 0.48) * 1.2);
                color *= lerp(lerp(1, float3(0.80, 0.50, 0.65), saturate(f.color.w * 4)), 1, cover);
                color *= 2 * lerp(SAMPLE_TEXTURE2D(_Paint, sampler_Paint, f.chart).r, 0.62 * pile, cover);
            #elif defined(_FELT)
                color *= 2 * SAMPLE_TEXTURE2D(_Paint, sampler_Paint, f.chart).r;
            #endif
                return Finish(Hazed(color, f.way), f.way, f.position.xy);
            }
            ENDHLSL
        }
    }
}
