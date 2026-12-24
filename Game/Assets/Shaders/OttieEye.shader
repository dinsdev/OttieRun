// One surface for each eye. The bulge bends the view onto a flat iris behind it.
Shader "Ottie Run/Ottie Eye"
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
            #pragma fragment EyeFragment
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Actor.hlsl"
            TEXTURE2D(_Iris);
            SAMPLER(sampler_Iris);

            float4 EyeFragment(Fragment f) : SV_Target
            {
                // Work in the resting head with the gaze undone. The iris is painted there.
                float side = f.rest.x < 0 ? -1 : 1;
                float3 flip = float3(side, 1, 1);
                float cy = cos(_Gaze.x * side), sy = sin(_Gaze.x * side), cp = cos(_Gaze.y), sp = sin(_Gaze.y);
                // Metal builds this from columns, so the rows here are its transpose.
                float3x3 back = mul(float3x3(1, 0, 0, 0, cp, -sp, 0, sp, cp), float3x3(cy, sy, 0, -sy, cy, 0, 0, 0, 1));
                float3 p = f.rest * flip;
                float3 world = normalize(f.normal), toEye = normalize(Eye() - f.at);
                float3 n = mul(back, Turn(_Head, world) * flip);
                float3 v = mul(back, Turn(_Head, toEye) * flip);
                float3 sun = mul(back, Turn(_Head, _Sun.xyz) * flip);
                float3 lidded = _Ball.xyz + mul((p - _Ball.xyz) / _Radii.xyz, back) * _Radii.xyz;
                float radius = _Ball.w;

                float from = distance(p.xz, _IrisAt.xz) / radius;
                float3 porcelain = float3(0.90, 0.80, 0.71);
                float corner = smoothstep(0.66, 1.0, abs(lidded.x - _Ball.x) / 0.072);
                porcelain = lerp(porcelain, float3(0.66, 0.32, 0.24), 0.62 * corner);

                float3 ray = refract(-v, n, 1 / 1.33);
                float travel = max(0.0, (_IrisAt.y - p.y) / max(ray.y, 0.2));
                float2 q = ((p + ray * travel).xz - _IrisAt.xz) / radius;
                // Unity stores the picture with its first row at the bottom, so z keeps its sign.
                float3 inner = SAMPLE_TEXTURE2D(_Iris, sampler_Iris, q / 2.12 + 0.5).rgb;
                // Light entering the bulge pools on the far side of the iris.
                float pool = saturate(0.75 + 0.55 * dot(q, -sun.xz));
                inner *= 0.65 + 0.75 * pool;
                float inside = 1 - smoothstep(0.97, 1.07, max(length(q), from * 0.93));
                float3 color = lerp(porcelain * lerp(0.55, 1.0, smoothstep(0.98, 1.16, from)), inner, inside);

                float shut = side > 0 ? _Gaze.z : _Gaze.w;
                // The very top only shows while the lid swings down. Give it the lid's brown.
                float above = lidded.z - _Ball.z;
                color = lerp(color, float3(0.30, 0.09, 0.03), shut * smoothstep(0.022, 0.032, above));

                // The lid shades the top of the ball.
                float shade = lerp(0.55, 1.0, 1 - smoothstep(0.004, 0.034, above));
                float lit = saturate((dot(n, sun) + 0.35) / 1.35);
                float3 c = color * shade * (_Key.rgb * lit + Sky(world, f.grove));

                float fresnel = 0.03 + 0.97 * pow(1 - saturate(dot(n, v)), 5.0);
                float window = smoothstep(0.955, 0.975, dot(reflect(-v, n), sun));
                c += fresnel * Sky(reflect(-toEye, world), f.grove) * shade + window * 0.05 * _Key.rgb * shade;
                // The same small painted catchlight as the film model.
                float2 spark = f.rest.xz - float2(side * _IrisAt.x - 0.013, _IrisAt.z + 0.016);
                c = lerp(c, float3(1.0, 0.95, 0.85), 1 - smoothstep(0.85, 1.05, length(spark / float2(0.0060, 0.0066))));
                return Tone(c, 1);
            }
            ENDHLSL
        }
    }
}
