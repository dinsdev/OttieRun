using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Stand-ins for the ball of yarn and the dewdrop until their models come from Blender. They are as tall as the
    /// rules say and use the material of the berry and the jar, so nothing around them changes with the models.
    /// </summary>
    static class PlainShapes
    {
        const int Around = 28, Rings = 18;

        /// <summary>A pink ball. The two shades show which way it turns.</summary>
        public static Mesh Yarn(float size) => Turned("Plain yarn", size, 0.12f, Vector3.zero,
            along => (Mathf.Sin(along * Mathf.PI), -Mathf.Cos(along * Mathf.PI)),
            (along, around) => Mathf.Sin(18 * along + 2 * around) > 0 ? new Color(0.96f, 0.27f, 0.56f) : new Color(0.80f, 0.14f, 0.42f));

        /// <summary>A blue drop with its point up. A little light of its own keeps it blue in the shade.</summary>
        public static Mesh Dewdrop(float size) => Turned("Plain dewdrop", size, 1, new Vector3(0.02f, 0.10f, 0.20f),
            along => (0.82f * Mathf.Sin(along * Mathf.PI) * Mathf.Pow(Mathf.Max(0, Mathf.Cos(along * Mathf.PI / 2)), 0.8f), -Mathf.Cos(along * Mathf.PI)),
            (along, _) => Color.Lerp(new Color(0.10f, 0.45f, 0.88f), new Color(0.55f, 0.86f, 0.98f), along));

        /// <summary>A shape turned on a lathe. The outline goes from its lowest point at 0 to its highest at 1.</summary>
        static Mesh Turned(string name, float size, float shine, Vector3 glow, System.Func<float, (float wide, float high)> outline, System.Func<float, float, Color> color)
        {
            List<Vector3> places = new List<Vector3>();
            List<Color32> dyes = new List<Color32>();
            List<Vector4> faces = new List<Vector4>(), own = new List<Vector4>();
            var corners = new List<int>();
            const float Little = 0.01f;
            for (var ring = 0; ring <= Rings; ring++)
            {
                var along = ring / (float)Rings;
                var (wide, high) = outline(along);
                var (below, above) = (outline(Mathf.Max(0, along - Little)), outline(Mathf.Min(1, along + Little)));
                // At both tips the outline has no width, so it looks straight down or up.
                var slant = ring == 0 ? Vector2.down : ring == Rings ? Vector2.up : new Vector2(above.high - below.high, below.wide - above.wide).normalized;
                for (var step = 0; step <= Around; step++)
                {
                    var turn = step * 2 * Mathf.PI / Around;
                    var way = new Vector3(Mathf.Sin(turn), 0, Mathf.Cos(turn));
                    places.Add((way * wide + Vector3.up * high) * size / 2);
                    var face = (way * slant.x + Vector3.up * slant.y) * 0.5f + Vector3.one * 0.5f;
                    faces.Add(new Vector4(face.x, face.y, face.z, 0));
                    // GrovePickup.shader squares the color, and reads how it shines from the last number.
                    var dye = color(along, turn);
                    dyes.Add(new Color(dye.r, dye.g, dye.b, shine));
                    own.Add(new Vector4(glow.x, glow.y, glow.z, 1));
                    if (ring == Rings || step == Around) continue;
                    var at = ring * (Around + 1) + step;
                    if (ring > 0) corners.AddRange(new[] { at, at + 1, at + Around + 1 });
                    if (ring < Rings - 1) corners.AddRange(new[] { at + 1, at + Around + 2, at + Around + 1 });
                }
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(places);
            mesh.SetColors(dyes);
            mesh.SetUVs(0, faces);
            mesh.SetUVs(2, own);
            mesh.SetTriangles(corners, 0);
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
