// The painted sign in the opening. Its picture already holds the light, so it only shares the view.
Shader "Ottie Run/Grove Sign"
{
    Properties { _Picture ("Picture", 2D) = "white" {} }
    SubShader
    {
        // After everything solid, so fur, leaves and grass in front keep their own soft edges.
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-30" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha, Zero One
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Board
            #pragma fragment Fill
            #include "Grove.hlsl"
            TEXTURE2D(_Picture); SAMPLER(sampler_Picture);

            struct Point { float3 place : POSITION; float3 chart : TEXCOORD0; half4 light : COLOR; };
            struct Seen { float4 position : SV_POSITION; float3 chart : TEXCOORD0; half4 light : TEXCOORD1; };

            Seen Board(Point v)
            {
                Seen f;
                f.position = TransformObjectToHClip(v.place);
                f.chart = v.chart;
                f.light = v.light;
                return f;
            }

            half4 Fill(Seen f) : SV_Target
            {
                // The picture is sharp enough for the largest iPhone. Four looks inside each pixel
                // keep the bark calm on small ones.
                float2 at = f.chart.xy / f.chart.z, x = ddx(at), y = ddy(at);
                half4 sum = 0;
                const float2 spots[4] = { float2(0.125, 0.375), float2(-0.375, 0.125), float2(0.375, -0.125), float2(-0.125, -0.375) };
                for (int i = 0; i < 4; i++)
                {
                    half4 c = SAMPLE_TEXTURE2D(_Picture, sampler_Picture, at + spots[i].x * x + spots[i].y * y);
                    sum += half4(c.rgb * c.a, c.a) / 4;
                }
                return half4(sum.rgb * f.light.rgb * Vignette(f.position.xy), sum.a) * f.light.a;
            }
            ENDHLSL
        }
    }
}
