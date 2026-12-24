// Her eyes. The iris sits in its own cup behind the white, as in the film model.
Shader "Ottie Run/Luna Eye"
{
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
            AlphaToMask On
            Cull Front  // Blender winds its faces the other way
            HLSLPROGRAM
            #pragma vertex SolidVertex
            #pragma fragment EyeFragment
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Actor.hlsl"
            TEXTURE2D(_Iris);
            SAMPLER(sampler_Iris);

            float4 EyeFragment(Fragment f) : SV_Target
            {
                // The model already separates the white, the iris and the painted catchlights.
                if (f.kind > 1.5) return Tone(f.color, smoothstep(0.2, 0.8, f.light.y));
                float3 n = normalize(f.normal), v = normalize(Eye() - f.at), sun = _Sun.xyz;
                bool iris = f.kind > 0.5;
                float3 color = iris ? SAMPLE_TEXTURE2D(_Iris, sampler_Iris, f.comb.xy).rgb : f.color;
                float ao = lerp(0.6, 1.0, f.light.x);
                float lit = saturate((dot(n, sun) + 0.35) / 1.35);
                float3 c = color * ao * (_Key.rgb * lit + Sky(n, f.grove));
                // The clear bulge in front mirrors the sky at its edges.
                float fresnel = 0.03 + 0.97 * pow(1 - saturate(dot(n, v)), 5.0);
                float window = smoothstep(0.955, 0.975, dot(reflect(-v, n), sun));
                c += (fresnel * 0.5 * Sky(reflect(-v, n), f.grove) + window * 0.05 * _Key.rgb) * ao;
                return Tone(c, 1);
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
