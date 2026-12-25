// The water he slides on. One strip lies on the trail where he slid. It is deep blue around him and runs clear
// behind him, with sunlight glittering along both sides. Its pattern belongs to the ground, so it slides past with the trail.
Shader "Ottie Run/Grove Water"
{
    SubShader
    {
        // Right after the trail and the shade on it, and under everything that Grove Glint draws.
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-5" }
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
            #pragma vertex Place
            #pragma fragment Fill
            #include "Grove.hlsl"
            #include "GroveBallLight.hlsl"
            // The pattern repeats after this many meters. SlideWater.Repeats has the same number.
            #define WAVE(k) (6.2831853 * (k) / 60)

            struct Seen
            {
                float4 position : SV_POSITION;
                float4 at : TEXCOORD0;      // From -1 to 1 across, meters along the trail, how much water, how near him
                float4 light : TEXCOORD1;      // The light in w, and in x meters ahead of him
            };

            Seen Place(float3 world : POSITION, float4 at : TEXCOORD0)
            {
                Seen f;
                f.position = TransformWorldToHClip(world);
                f.at = at;
                f.light = GroveLight(world);
                f.light.x = world.z;
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                float u = f.at.x, s = f.at.y, much = f.at.z, near = f.at.w;
                // Both sides have their own waves, and in the middle one turns into the other.
                float side = 1.7 * smoothstep(-0.35, 0.35, -u);
                // Two slow waves that bend the edge, and quick ones that break up the light.
                float bend = sin(s * WAVE(13) + side) + 0.6 * sin(s * WAVE(31) - 2 * side);
                // Fine ripples run along with him, a little slower. If they lay still they would only flicker past.
                float z = f.light.x, gone = s - z;
                float quick = sin(z * 41 + gone * WAVE(37) + side + 3 * u) + 0.8 * sin(z * 67 - gone * WAVE(23) - 2 * side - 5 * u);
                float broken = sin(s * WAVE(47) + side) + 0.8 * sin(s * WAVE(83) - 2 * side);
                float out_ = abs(u) / (0.86 + 0.06 * bend);
                float inside = smoothstep(1, 0.72, out_);
                // Sunlight glitters in a thin broken line along each side, and the sky lies broad and pale in the middle.
                float glitter = smoothstep(0.055, 0.01, abs(abs(u) - 0.60 - 0.05 * bend - 0.040 * quick)) * smoothstep(-0.6, 0.7, broken + 0.5 * quick);
                float sky = smoothstep(0.26, 0.12, abs(u - 0.05 * bend - 0.07 * quick)) * saturate(0.75 + 0.30 * broken);
                // Where he pushes through it, it is churned white and blue.
                float churned = near * near * smoothstep(0.45, 0.95, out_ + 0.12 * quick);
                float sun = 0.45 + 0.55 * f.light.w;
                float3 blue = lerp(float3(0.36, 0.50, 1.00), float3(0.03, 0.42, 1.05), near) * sun;
                float white = saturate(0.95 * glitter + 0.55 * churned);
                float cover = saturate(lerp(0.10 + 0.50 * saturate(sky), 0.66, near) + 0.85 * white) * inside * much;
                float3 color = Develop(lerp(blue, float3(0.90, 1.04, 1.14) * sun * 1.3, white));
                return float4(color * cover, cover);
            }
            ENDHLSL
        }
    }
}
