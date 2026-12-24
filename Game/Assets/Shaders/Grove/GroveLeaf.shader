// Leaves, grass and flowers. All the work is per point, so a leaf costs almost nothing to fill.
Shader "Ottie Run/Grove Leaf"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry+10" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Leaf
            #pragma fragment Fill
            #pragma multi_compile_local_fragment _ _GROVE_FAR
            #include "Grove.hlsl"

            struct Point { float4 place : POSITION; float4 light : COLOR; float4 arm : TEXCOORD0; };
            struct Seen
            {
                float4 position : SV_POSITION;
                centroid half3 color : TEXCOORD0;
                nointerpolation half3 corner : TEXCOORD2;
                float3 way : TEXCOORD1;
            };

            Seen Leaf(Point v)
            {
                float3 p = mul((float3x3)UNITY_MATRIX_M, v.place.xyz), at = UNITY_MATRIX_M._m03_m13_m23;
                float away = abs(p.z + at.z - _WorldSpaceCameraPos.z);
                // Fewer leaves with distance. The ones that stay grow, so a crown keeps its mass.
                float share = GROVE_SHARE(away);
                float size = saturate((share * 1.06 - v.light.a) / 0.06) * lerp(1, min(1.9, rsqrt(share)), v.arm.w);
                p -= v.arm.xyz * REACH * (1 - size);
                float3 world = p + Breeze(p, v.place.w) + at;
                Seen f;
                f.way = world - _WorldSpaceCameraPos;
                f.position = TransformWorldToHClip(world);
                f.color = f.corner = (half3)Hazed(Light8(v.light.rgb), f.way);
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                // A sprig seen from its edge is thinner than a pixel, and its color can run far past its
                // corners there. Held near one of them, it never leaves a black dot.
                return Finish(clamp(f.color, 0.3 * f.corner, 3 * f.corner + 0.1), f.way, f.position.xy);
            }
            ENDHLSL
        }
    }
}
