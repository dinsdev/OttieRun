// The coat's low shells. Every layer cuts the same strands out of the painted coat.
Shader "Ottie Run/Actor Fur"
{
    Properties { _Layer ("Shell, 0 at the skin", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        HLSLINCLUDE
        #pragma target 4.5
        ENDHLSL
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Front  // Blender winds its faces the other way
            AlphaToMask On
            HLSLPROGRAM
            #pragma vertex FurVertex
            #pragma fragment FurFragment
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Actor.hlsl"
            float _Layer;

            Fragment FurVertex(uint id : SV_VertexID)
            {
                Vertex v = _Mesh[id];
                Fragment f = (Fragment)0;
                float h = _Sun.w > 1 ? _Layer / (_Sun.w - 1) : 0;
                float lift = v.at.w;
                float3 n = v.normal.xyz, comb = v.comb.xyz;
                // Lean the hairs, but never so far that the layers pull apart.
                comb *= min(1.0, lift * 1.9 * _Key.w / max(length(comb), 1e-5));
                f.at = v.at.xyz + n * lift * _Key.w * h + (comb + _Motion.xyz * lift * 60) * h * h * 0.9;
                f.position = Clip(f.at);
                f.normal = n;
                f.color.xy = v.color.xy;  // Its place in the painted coat
                f.strand = normalize(n * lift * 0.6 + comb);
                f.grove = Grove(v.at.xyz);
                f.light = float4(v.normal.w, v.color.w, h, v.color.z * Shade(v.at.xyz, f.grove));
                return f;
            }

            float4 FurFragment(Fragment f) : SV_Target
            {
                // Every film hair is combed into this picture, and its opacity is how high they stand.
                // From afar it is read a little softer, so strands finer than a pixel do not sparkle.
                float4 coat = SAMPLE_TEXTURE2D_BIAS(_Coat, sampler_Coat, f.color.xy, 0.5 * _Forest);
                float height = f.light.z, cover = 1;
                if (height > 0)
                {
                    float edge = coat.a - (0.18 + 0.62 * height);
                    cover = saturate(edge / max(fwidth(edge), 0.02) + 0.5);
                    // Where the coat turns away, the layers thin out evenly into a soft outline.
                    float turned = abs(dot(normalize(f.normal), normalize(Eye() - f.at)));
                    cover = lerp(cover, 1 - height, Outline(turned));
                    clip(cover - 0.06);
                }
                f.color = coat.rgb;
                return Tone(FurLight(f, lerp(0.92, 1.04, sqrt(height)), 0.6 + 0.4 * height), cover);
            }
            ENDHLSL
        }
        Pass
        {
            Name "SelfShadow"
            Tags { "LightMode" = "SelfShadow" }
            ColorMask 0
            Cull Off
            HLSLPROGRAM
            #pragma vertex SelfShadowVertex
            #pragma fragment Nothing
            #include "Actor.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0
            Cull Off
            HLSLPROGRAM
            #pragma vertex CastVertex
            #pragma fragment Nothing
            #include "Actor.hlsl"
            ENDHLSL
        }
    }
}
