// Shared by every part of a character. The painted parts and eyes keep the approved iPhone
// test's shading, and the coat's light is fitted to the film. All of it works in Blender's
// space. Only the camera and the sun are brought into that space.
#ifndef OTTIE_ACTOR
#define OTTIE_ACTOR
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
#include "Grove/GroveLight.hlsl"
#include "ActorShadow.hlsl"

// Lift, shade, gloss and kind sit in w. The coat's color holds its place in the painted picture
// and its share of the sun instead.
struct Vertex { float4 at, normal, color, comb; };
struct Hair { float4 root, middle, tip, normal, color; };  // Width, shade, tone and the sun's share in w

StructuredBuffer<Vertex> _Mesh, _Still;
StructuredBuffer<Hair> _Hairs;

float4x4 _ActorToWorld, _WorldToActor;
float4 _Key;        // Its color, shell height scale in w
float4 _High, _Low; // Sky and ground light
// The coat's own light, fitted to the film. Sky and ground, what the grove adds to each, the
// sun, the film's soft lamp behind the camera and the rim.
float4 _FurHigh, _FurSky, _FurLow, _FurGround, _FurKey, _FurLamp, _FurRim;
float4 _Motion;     // Lag of the fur tips
float4 _Flash;
float4 _Head, _Ball, _Radii, _IrisAt, _Gaze;
float _RootShade;
float _Forest;      // 1 on the trail, where the grove lights him, and 0 in the opening close-up

TEXTURE3D(_Tone);
TEXTURE2D(_Coat);
SAMPLER(sampler_Coat);

struct Fragment
{
    float4 position : SV_POSITION;
    float3 at : TEXCOORD0;
    float3 rest : TEXCOORD1;
    float3 normal : TEXCOORD2;
    float3 color : TEXCOORD3;
    float3 strand : TEXCOORD4;
    float4 light : TEXCOORD5;   // Shade, gloss, height and the share of the sun that arrives.
                                // The coat has no gloss and holds its share of the rim there
    float3 comb : TEXCOORD6;    // Only the eyes read this
    float kind : TEXCOORD7;
    float4 grove : TEXCOORD8;   // The grove's sky light where he runs, and its sunlight in w
};

float3 Eye() { return mul(_WorldToActor, float4(GetCameraPositionWS(), 1)).xyz; }
float4 Clip(float3 at) { return mul(UNITY_MATRIX_VP, mul(_ActorToWorld, float4(at, 1))); }
float3 Turn(float4 q, float3 v) { return v + 2 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

// Sky and ground light. On the trail it is the approved iPhone grove test's mix, which adds the
// film's two soft lamps to what the forest lets through.
float3 Sky(float3 n, float4 grove)
{
    float3 high = _High.rgb + grove.rgb * 0.95 * _Forest;
    float3 low = _Low.rgb + (grove.rgb + GROVE_OPEN * grove.w) * float3(0.50, 0.34, 0.18) * _Forest;
    return lerp(low, high, smoothstep(-0.8, 0.8, n.z));
}

// The grove's light at a point on the coat.
float4 Grove(float3 p) { return GroveLight(mul(_ActorToWorld, float4(p, 1)).xyz); }

// What the forest and the obstacles keep off the coat. The point moves toward the sun first, past
// the character's own body, because its own shadow is already in the finer map below.
float Shade(float3 p, float4 grove)
{
    float open = lerp(1, grove.w, _Forest);
#if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
    float3 at = mul(_ActorToWorld, float4(p + _Sun.xyz * 1.3, 1)).xyz;
    open *= lerp(lerp(0.45, 0, _Forest), 1, MainLightRealtimeShadow(TransformWorldToShadowCoord(at)));
#endif
    return open;
}

// The film scene's own color transform, sampled from a cube with a log2 scale.
float4 Tone(float3 c, float cover)
{
    // A hit is a burst of warm light, so his darks stay dark and he stands out from the trail.
    c *= 1 + _Flash.rgb * _Flash.a * 2;
    // The run shares the grove's grade. The close-up keeps the character film's own.
    if (_Forest >= 1) return float4(Develop(c), cover);
    float3 x = saturate((log2(max(c, 1e-5)) + 10) / 14);
    float3 film = SAMPLE_TEXTURE3D_LOD(_Tone, sampler_LinearClamp, x * (32.0 / 33) + 0.5 / 33, 0).rgb;
    if (_Forest > 0) film = lerp(film, Develop(c), _Forest);
    return float4(film, cover);
}

// How far the coat has turned to its outline, where layers and hair tips fade away softly.
float Outline(float facing) { return smoothstep(0.8, 0.4, facing); }

// Toward the film's soft lamp, which stands behind the camera.
#define LAMP float3(-0.1907, 0.8583, 0.4768)

// Shine is how much of the lamp a strand throws back.
float3 FurLight(Fragment f, float shade, float shine)
{
    float3 n = normalize(f.normal), v = normalize(Eye() - f.at), sun = _Sun.xyz;
    float ao = f.light.x, height = f.light.z;
    float3 high = _FurHigh.rgb + f.grove.rgb * _FurSky.rgb;
    float3 low = _FurLow.rgb + (f.grove.rgb + GROVE_OPEN * f.grove.w) * _FurGround.rgb;
    // Fur wraps the light around its edge, and passes it on inside folds, so neither goes black.
    float wrap = saturate((dot(n, sun) + 0.3) / 1.3) * f.light.w;
    float edge = 1 - saturate(dot(n, v));
    // Light from behind comes through the thin fur at the outline, though not from below or
    // inside a fold. Out of the sun it changes with the place.
    float rim = ao * edge * edge * edge * edge * saturate(n.z * 2 + 1.4) * lerp(1, f.grove.w, _FurRim.w);
    float3 lamp = _FurLamp.rgb * lerp(_FurLamp.w, 1, f.grove.w) * saturate((dot(n, LAMP) + 0.2) / 1.2);
    float3 light = lerp(low, high, smoothstep(-0.8, 0.8, n.z)) + _FurKey.rgb * wrap + lamp
        + _FurRim.rgb * rim * f.light.y;
    // A soft shine runs across the hairs, a little off the true angle on each one.
    float3 strand = normalize(f.strand + n * 0.1);
    float a = dot(strand, normalize(v + sun)), b = dot(strand, normalize(v + LAMP));
    light += _FurKey.rgb * pow(saturate(1 - a * a), 12) * wrap * height * 0.3;
    // Where no sun arrives, the soft lamp is what shines, though not up from below. Pale fur
    // stays matt.
    light += lamp * pow(saturate(1 - b * b), 12) * shine * saturate(n.z * 2)
        * saturate(1.6 - 4 * f.color.b) * _FurSky.w * (1 - f.grove.w);
    return f.color * shade * pow(max(ao, 0.02), _FurHigh.w) * light;
}

// Painted parts and eyes have no layers and no hairs.
Fragment SolidVertex(uint id : SV_VertexID)
{
    Vertex v = _Mesh[id];
    Fragment f = (Fragment)0;
    f.at = v.at.xyz;
    f.rest = _Still[id].at.xyz;
    f.position = Clip(f.at);
    f.normal = v.normal.xyz;
    f.color = v.color.rgb;
    f.grove = Grove(f.at);
    f.light = float4(v.normal.w, v.color.w, 0, SelfShadow(f.at, f.normal, 28, 0.034) * Shade(f.at, f.grove));
    f.comb = _Still[id].comb.xyz;
    f.kind = v.comb.w;
    return f;
}

// The character's own shadow map. The sun looks at a box around the body.
float4 SelfShadowVertex(uint id : SV_VertexID) : SV_POSITION
{
    float4 q = mul(_SunView, float4(_Mesh[id].at.xyz, 1));
#if UNITY_REVERSED_Z
    q.z = 1 - q.z;
#endif
    return float4(q.xyz, 1);
}

float4 Nothing() : SV_Target { return 0; }

// The shadow on the trail.
float3 _LightDirection;

float4 CastVertex(uint id : SV_VertexID) : SV_POSITION
{
    float3 at = mul(_ActorToWorld, float4(_Mesh[id].at.xyz, 1)).xyz;
    float3 normal = normalize(mul((float3x3)_ActorToWorld, _Mesh[id].normal.xyz));
    float4 position = TransformWorldToHClip(ApplyShadowBias(at, normal, _LightDirection));
    return ApplyShadowClamping(position);
}

float4 DepthVertex(uint id : SV_VertexID) : SV_POSITION { return Clip(_Mesh[id].at.xyz); }

#endif
