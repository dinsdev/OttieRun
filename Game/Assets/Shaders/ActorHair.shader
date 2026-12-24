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
                float side = corner == 4 ? 0 : ((corner & 1) ? 0.5 : -0.5) * (corner < 2 ? 1 : 0.78);
                Fragment f = (Fragment)0;
                f.rest = v.root.xyz;
                f.at = p + across * side * v.root.w + _Motion.xyz * along * along * 0.4;
                f.position = Clip(f.at);
                f.normal = v.normal.xyz;
                f.color = v.color.rgb * v.tip.w;
                f.strand = tangent;
                f.grove = Grove(v.root.xyz);
                f.light = float4(v.middle.w, 0, along, Sunlight(v.root.xyz, v.normal.xyz, f.grove, 10, 0.036));
                return f;
            }

            float4 HairFragment(Fragment f) : SV_Target
            {
                return Tone(FurLight(f, lerp(_RootShade, 1.08, f.light.z)), 1);
            }
            ENDHLSL
        }
    }
}
