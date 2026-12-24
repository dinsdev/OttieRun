// The coat's low shells. Every layer samples the same strands from the resting skin.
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
                f.rest = _Still[id].at.xyz;
                f.at = v.at.xyz + n * lift * _Key.w * h + (comb + _Motion.xyz * lift * 60) * h * h * 0.9;
                f.position = Clip(f.at);
                f.normal = n;
                f.color = v.color.rgb;
                f.strand = normalize(n * lift * 0.6 + comb);
                f.grove = Grove(v.at.xyz);
                f.light = float4(v.normal.w, v.color.w, h, Sunlight(v.at.xyz, n, f.grove, 28, 0.036));
                return f;
            }

            float4 FurFragment(Fragment f) : SV_Target
            {
                float2 hair = SAMPLE_TEXTURE3D(_Strands, sampler_Strands, f.rest / _Motion.w).rg;
                float height = f.light.z, cover = 1;
                if (height > 0)
                {
                    float edge = hair.r - (0.18 + 0.62 * height);
                    cover = saturate(edge / max(fwidth(edge), 0.02) + 0.5);
                    clip(cover - 0.06);
                }
                // Under combed hairs the shells are only a soft underlay.
                float tint = 0.92 + 0.16 * hair.g;
                float depth = lerp(0.80, 1.02, sqrt(height));
                return Tone(FurLight(f, tint * depth), cover);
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
