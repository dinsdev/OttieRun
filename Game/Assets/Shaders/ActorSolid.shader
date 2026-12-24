// Painted parts. Glasses, noses, lids, claws, pads and whiskers.
Shader "Ottie Run/Actor Solid"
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
            Cull Front  // Blender winds its faces the other way
            HLSLPROGRAM
            #pragma vertex SolidVertex
            #pragma fragment SolidFragment
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Actor.hlsl"

            float4 SolidFragment(Fragment f) : SV_Target
            {
                float3 n = normalize(f.normal), v = normalize(Eye() - f.at), h = normalize(v + _Sun.xyz);
                float ao = f.light.x, gloss = f.light.y;
                float lit = saturate((dot(n, _Sun.xyz) + 0.2) / 1.2) * smoothstep(0.05, 0.5, ao) * f.light.w;
                float power = exp2(2 + 9 * gloss);
                // Capped, because a rim thinner than a pixel would sparkle.
                float fresnel = 0.04 + 0.30 * pow(1 - saturate(dot(n, v)), 5.0);
                float3 spec = (power + 8) / 25 * pow(saturate(dot(n, h)), power) * 0.04 * lit * _Key.rgb;
                spec += fresnel * gloss * Sky(reflect(-v, n), f.grove) * ao;
                return Tone(f.color * (_Key.rgb * lit + Sky(n, f.grove) * ao) + spec, 1);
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
