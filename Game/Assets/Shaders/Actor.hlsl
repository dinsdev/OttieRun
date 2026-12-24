// Shared by every part of a character. This is the approved iPhone test's shading, unchanged,
// in Blender's space. Only the camera and the sun are brought into that space.
#ifndef OTTIE_ACTOR
#define OTTIE_ACTOR
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
#include "Grove/GroveLight.hlsl"

struct Vertex { float4 at, normal, color, comb; };     // Lift, shade, gloss and kind sit in w
struct Hair { float4 root, middle, tip, normal, color; };  // Width, shade and tone sit in w

StructuredBuffer<Vertex> _Mesh, _Still;
StructuredBuffer<Hair> _Hairs;

float4x4 _ActorToWorld, _WorldToActor, _SunView;
float4 _Sun;        // Direction toward the light, shell count in w
float4 _Key;        // Its color, shell height scale in w
float4 _High, _Low; // Sky and ground light
float4 _Back, _Glow;
float4 _Motion;     // Lag of the fur tips, strand block size in w
float4 _Flash;
float4 _Head, _Ball, _Radii, _IrisAt, _Gaze;
float _RootShade;
float _Forest;      // 1 on the trail, where the grove lights him, and 0 in the opening close-up
float4 _Velvet;     // Color balance of Luna's dark coat, which is lit the way her film material is, 1 in w

TEXTURE2D_SHADOW(_SelfShadow);
TEXTURE3D(_Tone);
TEXTURE3D(_Strands);
SAMPLER(sampler_Strands);

struct Fragment
{
    float4 position : SV_POSITION;
    float3 at : TEXCOORD0;
    float3 rest : TEXCOORD1;
    float3 normal : TEXCOORD2;
    float3 color : TEXCOORD3;
    float3 strand : TEXCOORD4;
    float4 light : TEXCOORD5;   // Shade, gloss, height and the share of the sun that arrives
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

// Soft live shadow, wide like the film's large lamps.
float Sunlight(float3 p, float3 n, float4 grove, int taps, float spread)
{
    float3 q = mul(_SunView, float4(p + n * 0.016 + _Sun.xyz * 0.010, 1)).xyz;
    float2 at = float2(q.x, -q.y) * 0.5 + 0.5;
#if UNITY_REVERSED_Z
    q.z = 1 - q.z;
#endif
    float sum = 0;
    for (int i = 0; i < taps; i++)
    {
        float r = sqrt((i + 0.5) / taps) * spread, a = i * 2.399963;
        sum += SAMPLE_TEXTURE2D_SHADOW(_SelfShadow, sampler_LinearClampCompare,
            float3(at + r * float2(cos(a), sin(a)), q.z));
    }
    return sum / taps * Shade(p, grove);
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

float3 FurLight(Fragment f, float shade)
{
    float3 n = normalize(f.normal), v = normalize(Eye() - f.at);
    float3 t = normalize(f.strand), sun = _Sun.xyz;
    float ao = f.light.x, height = f.light.z;
    float wrap = saturate((dot(n, sun) + 0.30) / 1.30) * smoothstep(0.05, 0.6, ao) * f.light.w;
    // Two highlights shifted along each hair. A pale one toward the tip, a tinted one toward the root.
    float3 h = normalize(v + sun);
    float a = dot(normalize(t + n * 0.10), h), b = dot(normalize(t - n * 0.16), h);
    float pale = pow(saturate(1 - a * a), 40.0), warm = pow(saturate(1 - b * b), 10.0);
    // Light from behind glows through the thin edge of the coat.
    float edge = pow(1 - saturate(dot(n, v)), 1.6);
    float behind = saturate(dot(n, _Back.xyz) * 0.7 + 0.3) * smoothstep(0.1, 0.7, ao);
    float through = edge * behind * lerp(0.35, 1.0, height);
    // Fur passes bounced light around, so its folds never go black.
    float fill = lerp(0.30, 1.0, ao);
    // Light bounces between strands, so dark coats absorb more than their pigment.
    float grey = dot(f.color, float3(0.3, 0.6, 0.1));
    float3 c = f.color * pow(max(grey, 0.01) / 0.50, 0.30) * shade, glint = c;
    if (_Velvet.w > 0)
    {
        // Velvet is deepest where it faces the camera and opens toward the turn of the form.
        // The very edge catches the blue of the sky, but not on the undersides.
        float turn = 1 - saturate(dot(n, v)), tip = lerp(0.1, 1, smoothstep(0.15, 1.0, height));
        c = f.color * _Velvet.rgb * lerp(0.8, 1.14, smoothstep(0.1, 0.9, turn)) * shade;
        c = lerp(c, float3(0.223, 0.235, 0.716), tip * 0.34 * smoothstep(0.76, 1.0, turn) * smoothstep(0.03, 0.4, ao)
            * saturate(n.z * 2 + 1));
        glint = c * float3(1.7, 1.75, 2.2);
    }
    float3 light = _Key.rgb * wrap + Sky(n, f.grove) * fill;
    return c * light + _Key.rgb * wrap * height * (pale * 0.030 * (1 - 0.7 * _Velvet.w) + warm * 0.30 * glint)
         // Hardly any light gets through her coat, and it stays blue.
         + (_Glow.rgb + (float3(9.0, 7.2, 4.4) * f.grove.w + f.grove.rgb * 1.5) * _Forest) * through * (_Velvet.w > 0 ? c * 0.12 : c + 0.05);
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
    f.light = float4(v.normal.w, v.color.w, 0, Sunlight(f.at, f.normal, f.grove, 28, 0.034));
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
