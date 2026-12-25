// Everything soft around what he picks up: fireflies, their trails, sparks, glows and the dark patches on
// the ground. One draw holds them all. Each corner says how far it is from the middle of its shape, how fast
// the shape fades and how much of what is behind it goes missing. With none missing it only adds light.
Shader "Ottie Run/Grove Glint"
{
    SubShader
    {
        // After the trail and the shade on it. Before faded obstacles, which would cut it off.
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-4" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha, Zero One
            Cull Off
            ZWrite Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Corner
            #pragma fragment Fill
            #include "Grove.hlsl"
            struct Seen { float4 position : SV_POSITION; float4 color : TEXCOORD0; float3 at : TEXCOORD1; };

            Seen Corner(float3 world : POSITION, float4 color : COLOR, float4 at : TEXCOORD0)
            {
                float3 way = world - _WorldSpaceCameraPos;
                Seen f;
                f.position = TransformWorldToHClip(world);
                f.color = color * (1 - Haze(way).a) * (1 - Beyond(way));
                f.at = at.xyz;
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                return f.color * pow(saturate(1 - dot(f.at.xy, f.at.xy)), f.at.z);
            }
            ENDHLSL
        }
    }
}
