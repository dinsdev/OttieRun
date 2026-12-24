// The honey soil. The forest's shade is baked, and the characters and obstacles add their own.
Shader "Ottie Run/Grove Trail"
{
    Properties
    {
        _Earth ("Soil color, moss in alpha", 2D) = "white" {}
        _Lean ("Lean of the ruts to the sun", 2D) = "grey" {}
        _Soil ("Color of the grain, and its lean to the sun", 2D) = "grey" {}
        _Moss ("Moss", 2D) = "grey" {}
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry+20" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Floor
            #pragma fragment Fill
            #pragma multi_compile_local_fragment _ _GROVE_FAR
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #include "Grove.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            TEXTURE2D(_Earth); SAMPLER(sampler_Earth);
            TEXTURE2D(_Lean); SAMPLER(sampler_Lean);
            TEXTURE2D(_Soil); SAMPLER(sampler_Soil);
            TEXTURE2D(_Moss); SAMPLER(sampler_Moss);
            // Where each sole and body is, with its reach in w. Ottie has the first half.
            float4 _GroveFeet[8], _GroveBodies[2];

            struct Point { float4 place : POSITION; float4 dye : COLOR; };
            struct Seen
            {
                float4 position : SV_POSITION;
                float3 dye : TEXCOORD0;
                float3 world : TEXCOORD1;
                nointerpolation float2 sunny : TEXCOORD2;   // How much sun reaches each character
            };

            Seen Floor(Point v)
            {
                Seen f;
                f.world = TransformObjectToWorld(v.place.xyz);
                f.position = TransformWorldToHClip(f.world);
                f.dye = v.dye.rgb * v.dye.rgb;
                f.sunny = float2(GroveLight(float3(_GroveBodies[0].x, 0, _GroveBodies[0].z)).w,
                    GroveLight(float3(_GroveBodies[1].x, 0, _GroveBodies[1].z)).w);
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                float3 way = f.world - _WorldSpaceCameraPos;
                float2 p = float2(f.world.x, f.world.z - _GroveStart);
                float2 at = float2((p.x + 3) / 6, p.y / 16);
                float4 earth = SAMPLE_TEXTURE2D(_Earth, sampler_Earth, at);
                // Half a repeat over, so every grain lies where the film has it.
                float4 grain = SAMPLE_TEXTURE2D(_Soil, sampler_Soil, p / 2 + float2(0.5, 0));
                float3 ground = lerp(f.dye, earth.rgb, 0.90) * 2 * grain.rgb;
                float3 green = f.dye * 2 * SAMPLE_TEXTURE2D(_Moss, sampler_Moss, p * 0.75).r;
                float3 base = lerp(ground, green, earth.a);
                // Tiny slopes toward and away from the low sun.
                float lean = SAMPLE_TEXTURE2D(_Lean, sampler_Lean, at).r + grain.a - 1;
                float slope = clamp(1 - 2 * lean, 0.45, 1.7);

                float3 spot = GroveSpot(f.world);
                float4 lit = SAMPLE_TEXTURE2D_ARRAY_GRAD(_GroveLight, sampler_GroveLight, spot.xy, spot.z,
                    ddx(p) / float2(6.4, 16), ddy(p) / float2(6.4, 16));
                float3 sky = lit.rgb * lit.rgb * GROVE_BRIGHT;
                float open = lit.a;
            #if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
                float4 cast = TransformWorldToShadowCoord(f.world);
                open *= lerp(MainLightRealtimeShadow(cast), 1, GetMainLightShadowFade(f.world));
            #endif
                // The lamps under the roots come in low as well, so the grain shows there too.
                float3 light = sky * lerp(1, slope, 0.6) + GROVE_OPEN * open * slope;

                if (dot(way.xz, way.xz) < 144)
                {
                    float feet = 0, hips = 0;
                    for (int i = 0; i < 8; i++)
                    {
                        float up = max(0, _GroveFeet[i].y);
                        float2 d = (f.world.xz - _GroveFeet[i].xz) / (_GroveFeet[i].w * float2(1, 1.45) * (1 + up * 4));
                        feet = max(feet, exp(-dot(d, d)) * exp(-up * 9));
                    }
                    for (int k = 0; k < 2; k++)
                    {
                        float2 from = f.world.xz - _GroveBodies[k].xz;
                        // A little back and to the right, away from the sun.
                        float2 near = (from - float2(0.09, -0.07)) / float2(0.36, _GroveBodies[k].w > 0.4 ? 0.62 : 0.30);
                        // Under the roots a low lamp throws a longer shadow, from behind his tail to ahead on the right.
                        from = (from - float2(0.11, -0.07)) / _GroveBodies[k].w;
                        float across = dot(from, float2(0.77, -0.64)), along = dot(from, float2(0.64, 0.77)) / 2.9;
                        // Dark most of the way out, then a soft edge. It fades as a whole when he runs into the sun.
                        float far = across * across + along * along;
                        float shade = lerp(0.68 * exp(-far * far), 0.55 * exp(-dot(near, near)), f.sunny[k]);
                        hips = max(hips, shade * exp(-max(0, _GroveBodies[k].y) * 1.5));
                    }
                    // In the sun his real shadow does most of this.
                    light *= (1 - 0.60 * feet) * (1 - lerp(1, 0.45, open) * hips);
                }
                return Finish(Hazed(base * (light + 0.10), way), way);
            }
            ENDHLSL
        }
    }
}
