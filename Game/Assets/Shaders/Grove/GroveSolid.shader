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
            #pragma multi_compile_local _ _BARK _FELT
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
            #if defined(_BARK)
                // The film's folds between roots go nearly black, with a little gray air in them.
                f.color.rgb = f.color.rgb * lerp(0.62, 1, smoothstep(0, 0.12, dot(f.color.rgb, 0.333))) + float3(0.005, 0.005, 0.010);
            #endif
                f.chart = CHART_LOW + CHART_SIZE * v.chart;
                return f;
            }

            float4 Fill(Seen f, bool front : SV_IsFrontFace) : SV_Target
            {
                float3 color = f.color.rgb;
            #if defined(_BARK)
                // The moss ends tuft by tuft, and the bark just below it is brown and lies in its shade.
                // The real sprigs are lighter than this, as in the film.
                float pile = SAMPLE_TEXTURE2D(_Moss, sampler_Moss, f.chart).r;
                float cover = smoothstep(0.25, 0.75, f.color.w + (pile - 0.48) * 1.2);
                float3 bark = SAMPLE_TEXTURE2D_BIAS(_Paint, sampler_Paint, f.chart, -0.2).rgb;
                bark.r *= Ridges(bark.gb, f.chart, f.way, 0.65);
                color *= lerp(lerp(1, float3(0.80, 0.50, 0.65), saturate(f.color.w * 4)), 1, cover);
                color *= 2 * lerp(bark.r, 0.62 * pile, cover);
            #elif defined(_FELT)
                // The chart is the cap from above. Each slice turns the picture, so the wool lies down the cap.
                float slice = TWO_PI / 14, turn = slice * round(atan2(f.chart.y, f.chart.x) / slice);
                float2x2 comb = float2x2(cos(turn), sin(turn), -sin(turn), cos(turn)) / 4;
                float2 at = mul(comb, f.chart) + turn;
                // Its light, and the paler tips that lie on it. Full sun fills the gaps between them.
                float2 wool = SAMPLE_TEXTURE2D_GRAD(_Paint, sampler_Paint, at, mul(comb, ddx(f.chart)), mul(comb, ddy(f.chart))).rg;
                wool.r = lerp(wool.r, 0.33, 0.5 * saturate(color.r - 0.3));
                // The green haze would turn a dark cap brown, so it gets lighter as the wool gets too small to see.
                float away = smoothstep(30, 60, length(f.way));
                wool = lerp(wool, float2(0.48, 0), away);
                color = 1.9 * wool.r * (color + color.r * lerp(float3(0, 0.03, 0.012), float3(0, 0.09, 0.055), wool.g));
                // Seen from the side, wool shows the shade between its strands.
                float side = dot(normalize(cross(ddx(f.way), ddy(f.way))), normalize(f.way));
                color *= lerp(0.72, 1, smoothstep(0, 0.45, abs(side)));
                // The hollow inside carries the light of the top, but no sun reaches it. A cap's faces wind
                // the other way round, so its outside counts as the back.
                color *= front ? min(1, 0.17 / max(color.r, 0.01)) : 1;
            #endif
                return Finish(Hazed(color, f.way), f.way);
            }
            ENDHLSL
        }
    }
}
