// Written by Art/Tools/export_boulder_game.py from the white ball lit in Blender.
#ifndef OTTIE_GROVE_BALL_LIGHT
#define OTTIE_GROVE_BALL_LIGHT
static const float3 BALL_SKY[9] =
{
    float3(0.7778, 0.6546, 0.5709),
    float3(0.3031, 0.4061, 0.4687),
    float3(-0.0085, -0.0047, -0.0021),
    float3(-0.0006, -0.0004, -0.0004),
    float3(0.0013, 0.0007, 0.0003),
    float3(0.0766, 0.0417, 0.0133),
    float3(0.0209, 0.0146, 0.0079),
    float3(0.0005, 0.0001, -0.0002),
    float3(0.0621, 0.0438, 0.0248),
};
static const float3 BALL_BOUNCE[9] =
{
    float3(0.2365, 0.1259, 0.0498),
    float3(-0.1172, -0.0574, -0.0211),
    float3(0.0705, 0.0372, 0.0149),
    float3(-0.0598, -0.0316, -0.0127),
    float3(0.1480, 0.0775, 0.0297),
    float3(-0.0272, -0.0119, -0.0041),
    float3(0.0495, 0.0276, 0.0112),
    float3(0.0169, 0.0097, 0.0036),
    float3(0.1304, 0.0734, 0.0301),
};

/// Light on a white ball where it faces this way, as a share of the light on open ground.
float3 Ball(float3 c[9], float3 n)
{
    return max(0, c[0] + c[1] * n.y + c[2] * n.z + c[3] * n.x + c[4] * n.x * n.y + c[5] * n.y * n.z
        + c[6] * (3 * n.z * n.z - 1) + c[7] * n.x * n.z + c[8] * (n.x * n.x - n.y * n.y));
}
#endif
