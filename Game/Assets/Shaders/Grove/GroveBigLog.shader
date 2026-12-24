// The big log he can run on. It is lit like the other obstacles, and like the trail it takes the shadows
// of whoever is on it. One piece is drawn over and over and cut off where the log ends.
Shader "Ottie Run/Grove Big Log"
{
    Properties { _Paint ("Bark", 2D) = "grey" {} _Moss ("Moss", 2D) = "grey" {} _Length ("Length", Float) = 99 }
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
            #pragma vertex Wooden
            #pragma fragment Fill
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #define _GROVE_FAR
            #define MOSS_DEPTH 0.7
            #include "GroveHazard.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float _Length;
            // Where each sole and body is, with its reach in w. Ottie has the first half.
            float4 _GroveFeet[8], _GroveBodies[2];

            struct Lit
            {
                float4 position : SV_POSITION;
                float4 sky : TEXCOORD0;     // Moss cover in w
                float4 way : TEXCOORD1;     // Bark in w
                float2 chart : TEXCOORD2;
                float3 sun : TEXCOORD3;
            };

            Lit Wooden(Point v)
            {
                v.place.z = min(v.place.z, _Length);
                float3 world = TransformObjectToWorld(v.place);
                float4 here = GroveLight(world);
                float3 around = 1.45 * lerp(here.rgb, dot(here.rgb, 0.333), 0.5);
                Lit f;
                f.position = TransformWorldToHClip(world);
                f.sky = float4(Light8(v.sky.rgb) * around + Light8(v.own.rgb), v.sky.a);
                f.sun = Light8(v.sun.rgb) * GROVE_OPEN;
                f.way = float4(world - _WorldSpaceCameraPos, v.sun.a);
                f.chart = CHART_LOW + CHART_SIZE * v.chart;
                return f;
            }

            float4 Fill(Lit f) : SV_Target
            {
                float3 world = f.way.xyz + _WorldSpaceCameraPos;
                float open = GroveLight(world).w;
            #if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
                // Its own shade is baked. A hand's width toward the sun, only the shadows of others are left.
                float4 cast = TransformWorldToShadowCoord(world + 0.12 * GROVE_SUN);
                open *= lerp(MainLightRealtimeShadow(cast), 1, GetMainLightShadowFade(world));
            #endif
                float dark = 1;
                if (dot(f.way.xz, f.way.xz) < 144)
                {
                    float feet = 0, hips = 0;
                    for (int i = 0; i < 8; i++)
                    {
                        // Nothing for someone who stands on the trail beside it.
                        float up = _GroveFeet[i].y - world.y, held = smoothstep(-0.30, -0.12, up);
                        up = max(0, up);
                        float2 d = (world.xz - _GroveFeet[i].xz) / (_GroveFeet[i].w * float2(1, 1.45) * (1 + up * 4));
                        feet = max(feet, held * exp(-dot(d, d)) * exp(-up * 9));
                    }
                    for (int k = 0; k < 2; k++)
                    {
                        float up = _GroveBodies[k].y - world.y, held = smoothstep(-0.30, -0.12, up);
                        float2 d = (world.xz - _GroveBodies[k].xz - float2(0.09, -0.07)) / float2(0.36, _GroveBodies[k].w > 0.4 ? 0.62 : 0.30);
                        hips = max(hips, held * 0.55 * exp(-dot(d, d)) * exp(-max(0, up) * 1.5));
                    }
                    dark = (1 - 0.60 * feet) * (1 - lerp(1, 0.45, open) * hips);
                }
                Seen s;
                s.position = f.position;
                s.color = float4((f.sun * open + f.sky.rgb) * dark, f.sky.w);
                s.way = f.way;
                s.chart = f.chart;
                return float4(Wood(s), 1);
            }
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
            float _Length;
            float4 Cast(float3 place : POSITION) : SV_POSITION
            {
                place.z = min(place.z, _Length);
                return ApplyShadowClamping(TransformWorldToHClip(TransformObjectToWorld(place)));
            }
            float4 Nothing() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
