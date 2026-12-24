// Real film hairs, each a thin ribbon that turns to the camera.
Shader "Ottie Run/Actor Hair"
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
            Cull Off
            AlphaToMask On
            HLSLPROGRAM
            #pragma vertex HairVertex
            #pragma fragment HairFragment
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Actor.hlsl"

            Fragment HairVertex(uint id : SV_VertexID)
            {
                Hair v = _Hairs[id / 5];
                uint corner = id % 5;
                float along = corner < 2 ? 0 : corner < 4 ? 0.67 : 1;
                float3 p = corner < 2 ? v.root.xyz : corner < 4 ? v.middle.xyz : v.tip.xyz;
                float3 tangent = normalize(corner < 2 ? v.middle.xyz - v.root.xyz : v.tip.xyz - v.middle.xyz);
                float3 across = normalize(cross(tangent, Eye() - p));
                // Never thinner than a pixel or so. A finer hair covers less of it instead.
                float depth = mul(UNITY_MATRIX_VP, mul(_ActorToWorld, float4(p, 1))).w;
                float pixel = 1.6 * depth / abs(UNITY_MATRIX_P._m11 * _ScreenParams.y);
                float wide = max(v.root.w, pixel);
                float side = corner == 4 ? 0 : ((corner & 1) ? 0.5 : -0.5) * (corner < 2 ? 1 : 0.78);
                Fragment f = (Fragment)0;
                f.at = p + across * side * wide + _Motion.xyz * along * along * 0.4;
                f.position = Clip(f.at);
                f.normal = v.normal.xyz;
                f.color = v.color.rgb * v.tip.w;
                f.strand = tangent;
                f.grove = Grove(v.root.xyz);
                f.light = float4(v.middle.w, 1 - v.normal.w, along, v.color.w * Shade(v.root.xyz, f.grove));
                float turned = abs(dot(normalize(f.normal), normalize(Eye() - p)));
                f.kind = v.root.w / wide * (1 - along * Outline(turned));
                // One bright hair on a dull coat would look like wire.
                f.color = FurLight(f, lerp(_RootShade, 1.05, along), 0.3);
                return f;
            }

            float4 HairFragment(Fragment f) : SV_Target
            {
                return Tone(f.color, saturate(f.kind));
            }
            ENDHLSL
        }
    }
}
