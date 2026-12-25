// Strawberries, jars, yarn and drops of water. All of one kind are one draw, and every copy has its own place, turn and size.
// They turn, so the light on them is worked out here like that on the boulder. They have to be found at a
// glance, so they never get as dark as the shade they float in.
Shader "Ottie Run/Grove Pickup"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Place
            #pragma fragment Fill
            #define _GROVE_FAR
            #include "Grove.hlsl"
            #include "GroveBallLight.hlsl"
            // PickupField.Most has the same number.
            #define MOST 160
            float4 _At[MOST];       // The middle, and the size in w
            float4 _Turn[MOST];     // How it is turned, as a quaternion. A shorter one also shortens the tail of a drop
            // A soft lamp up on the left behind the camera, as in the approved pictures. The sun is ahead.
            #define LAMP float3(-0.46, 0.68, -0.57)

            struct Point { float3 place : POSITION; float4 dye : COLOR; float4 faces : TEXCOORD0; /* What its edge looks like in w */ float4 own : TEXCOORD2; };
            struct Seen
            {
                float4 position : SV_POSITION;
                float4 dye : TEXCOORD0;     // How it shines in w
                float4 way : TEXCOORD1;     // How open the point is in w
                float4 faces : TEXCOORD2;   // The share of the sun that gets here in w
                float3 around : TEXCOORD3;
                float4 glow : TEXCOORD4;    // Its edge: 1 for the jar's glass, a half for a pale edge in its own color, 0 for none
            };

            float3 Turned(float3 p, float4 turn)
            {
                return p + 2 * cross(turn.xyz, cross(turn.xyz, p) + turn.w * p);
            }

            Seen Place(Point v, uint copy : SV_InstanceID)
            {
                float4 at = _At[copy];
                float tail = length(_Turn[copy]);
                float4 turn = _Turn[copy] / tail;
                float3 place = v.place;
                // Everything but a flying drop has a turn of length 1 and stays as it is.
                if (tail < 0.99 && place.y < 0.1) place.y = 0.1 + (place.y - 0.1) * tail;
                float3 world = at.xyz + Turned(place * at.w, turn);
                float3 faces = Turned(normalize(v.faces.xyz * 2 - 1), turn);
                float4 here = GroveLight(at.xyz);
                float3 sky = 1.45 * lerp(here.rgb, dot(here.rgb, 0.333), 0.7);
                Seen f;
                f.way = float4(world - _WorldSpaceCameraPos, v.own.a);
                f.position = TransformWorldToHClip(world);
                f.dye = float4(v.dye.rgb * v.dye.rgb, v.dye.a);
                f.faces = float4(faces, here.w);
                float3 around = Ball(BALL_SKY, faces) * sky + Ball(BALL_BOUNCE, faces) * GROVE_OPEN * here.w;
                // The soil's orange light would turn the leaves yellow.
                around = lerp(around, dot(around, float3(0.3, 0.5, 0.2)), 0.6);
                f.around = (around * 0.9 + 0.34 + 0.30 * saturate(dot(faces, LAMP))) * v.own.a;
                f.glow = float4(Light8(v.own.rgb), v.faces.w);
                return f;
            }

            float4 Fill(Seen f) : SV_Target
            {
                float3 n = normalize(f.faces.xyz), v = -normalize(f.way.xyz);
                float3 sun = GROVE_OPEN * f.faces.w * saturate((dot(n, GROVE_SUN) + 0.25) / 1.25) * 0.8;
                float3 color = f.dye.rgb * (f.around + sun) + f.glow.rgb;
                float edge = 1 - saturate(dot(n, v));
                // Seen from the side, glass is thick and pale. So is water, and wool has light in its fuzz.
                float glass = saturate(f.glow.w * 4 - 3);
                color += saturate(f.glow.w * 2) * smoothstep(0.45, 0.95, edge) * lerp(f.dye.rgb * 0.45 + 0.10, float3(0.62, 0.50, 0.20), glass);
                float shine = pow(saturate(dot(n, normalize(LAMP + v))), 50) + 0.2 * pow(edge, 4);
                color += f.dye.w * shine * (0.55 + 0.35 * f.faces.w) * f.way.w;
                return Finish(Hazed(color, f.way.xyz), f.way.xyz);
            }
            ENDHLSL
        }
    }
}
