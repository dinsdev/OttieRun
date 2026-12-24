// The little dust a boulder leaves. Every puff starts where the boulder touches the ground, stays there
// while the boulder rolls on, rises, spreads and is gone. Only the distance rolled moves it, so it
// stops with the game.
Shader "Ottie Run/Grove Dust"
{
    Properties { _Alpha ("Alpha", Float) = 1 _Rolled ("Meters rolled", Float) = 0 }
    SubShader
    {
        // After the trail and the shade on it. Before faded obstacles, which would cut it off.
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-5" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Puff
            #pragma fragment Fill
            #include "Grove.hlsl"
            float _Alpha, _Rolled;
            // Puffs at a time, and the meters each one lasts.
            #define PUFFS 14.0
            #define LASTS 2.4
            struct Seen
            {
                float4 position : SV_POSITION;
                float4 color : TEXCOORD0;
                float2 at : TEXCOORD1;
                float3 world : TEXCOORD2;
            };

            float Chance(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            Seen Puff(float3 corner : POSITION)
            {
                // The corner is -1 or 1 each way, with the number of the puff in z.
                float turn = _Rolled / LASTS + corner.z / PUFFS, birth = floor(turn), age = turn - birth;
                // _Rolled starts again after 240 m, which is 100 puffs. So puff 100 has to look like puff 0.
                birth = fmod(birth, 100);
                float side = Chance(float2(corner.z, birth)) * 2 - 1, more = Chance(float2(birth, corner.z + 7));
                float3 from = float3(side * (0.40 + 0.95 * sqrt(age)), 0.05 + (0.16 + 0.22 * more) * sqrt(age), age * LASTS);
                float3 middle = TransformObjectToWorld(from);
                float size = (0.15 + 0.14 * more) * (0.6 + 1.9 * sqrt(age));
                float3 world = middle + (UNITY_MATRIX_V[0].xyz * corner.x + UNITY_MATRIX_V[1].xyz * corner.y) * size;
                float4 here = GroveLight(float3(middle.x, 0, middle.z));
                Seen f;
                f.world = world;
                f.position = TransformWorldToHClip(world);
                f.at = corner.xy;
                f.color.rgb = float3(0.92, 0.74, 0.53) * (1.15 * here.rgb + GROVE_OPEN * here.w * 0.85 + 0.08);
                f.color.a = _Alpha * 0.95 * saturate(age * 9) * (1 - age) * (1 - age * 0.4);
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                float soft = saturate(1 - dot(f.at, f.at));
                float3 way = f.world - _WorldSpaceCameraPos;
                // It thins out where it meets the ground, so no edge shows there.
                return float4(Hazed(f.color.rgb, way), f.color.a * soft * soft * saturate(f.world.y / 0.10) * (1 - Beyond(way)));
            }
            ENDHLSL
        }
    }
}
