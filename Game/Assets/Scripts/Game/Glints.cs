using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// Soft shapes in one mesh that is written anew for each frame. Later ones lie over earlier ones, so
    /// begin with what is on the ground. See GroveGlint.shader.
    /// </summary>
    public sealed class Glints : System.IDisposable
    {
        struct Corner
        {
            public Vector3 At;
            public Color32 Color;
            public Vector4 Shape;   // Across, along, how fast it fades, and nothing
        }

        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4),
        };
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices;
        // Everything is near the player. Not worth measuring each time.
        static readonly Bounds Everywhere = new Bounds(new Vector3(0, 0, 40), Vector3.one * 200);

        readonly NativeArray<Corner> corners;
        NativeArray<Corner> open;
        int used;
        Vector3 eye, right, up;

        public Mesh Mesh { get; }
        /// <summary>Squares in this frame, and the most there is room for.</summary>
        public int Count => used / 4;
        public int Room => corners.Length / 4;

        public Glints(int most)
        {
            corners = new NativeArray<Corner>(most * 4, Allocator.Persistent);
            open = corners;
            Mesh = new Mesh { name = "Glints" };
            Mesh.MarkDynamic();
            Mesh.SetVertexBufferParams(most * 4, Layout);
            Mesh.SetIndexBufferParams(most * 6, IndexFormat.UInt16);
            var faces = new NativeArray<ushort>(most * 6, Allocator.Temp);
            for (var i = 0; i < most; i++)
                for (var k = 0; k < 6; k++) faces[6 * i + k] = (ushort)(4 * i + (k < 3 ? k : k == 3 ? 2 : k == 4 ? 1 : 3));
            Mesh.SetIndexBufferData(faces, 0, 0, faces.Length, Quiet);
            Mesh.bounds = Everywhere;
            faces.Dispose();
        }

        public void Dispose()
        {
            corners.Dispose();
            if (Application.isPlaying) Object.Destroy(Mesh);
            else Object.DestroyImmediate(Mesh);
        }

        public void Begin(Transform camera)
        {
            used = 0;
            (eye, right, up) = (camera.position, camera.right, camera.up);
        }

        public void End()
        {
            Mesh.SetVertexBufferData(corners, 0, 0, used, 0, Quiet);
            Mesh.SetSubMesh(0, new SubMeshDescriptor(0, used / 4 * 6) { bounds = Everywhere, vertexCount = used }, Quiet);
        }

        /// <summary>Light that lies over what is there, or with cover a color that hides it.</summary>
        static Color32 Tint(Color color, float strength, float cover) => new Color(
            color.r * strength, color.g * strength, color.b * strength, cover * strength);

        void Square(Vector3 middle, Vector3 across, Vector3 along, Color32 color, float fades)
        {
            if (used + 4 > corners.Length) return;
            for (var k = 0; k < 4; k++)
            {
                float a = k % 2 * 2 - 1, b = k / 2 * 2 - 1;
                open[used++] = new Corner { At = middle + across * a + along * b, Color = color, Shape = new Vector4(a, b, fades, 0) };
            }
        }

        /// <summary>A round one that faces the camera.</summary>
        public void Dot(Vector3 at, float size, Color color, float strength, float cover, float fades) =>
            Square(at, right * size, up * size, Tint(color, strength, cover), fades);

        /// <summary>A long one that faces the camera, turned by this many radians from upright to the right.</summary>
        public void Petal(Vector3 at, float wide, float length, float turn, Color color, float strength, float cover, float fades)
        {
            float sin = Mathf.Sin(turn), cos = Mathf.Cos(turn);
            Square(at, (right * cos - up * sin) * wide, (right * sin + up * cos) * length, Tint(color, strength, cover), fades);
        }

        /// <summary>One that lies on the ground. The far edge may be higher or lower than the near one.</summary>
        public void Patch(Vector3 at, float size, float rise, Color color, float strength, float cover, float fades) =>
            Square(at, Vector3.right * size, new Vector3(0, rise, size), Tint(color, strength, cover), fades);

        /// <summary>One stretch of a trail, as wide and as bright at each end as it says.</summary>
        public void Streak(Vector3 from, Vector3 to, float wideFrom, float wideTo, Color color, float strengthFrom, float strengthTo, float cover) =>
            Stretch(from, to, Vector3.Cross(to - from, from - eye).normalized, wideFrom, wideTo, color, strengthFrom, strengthTo, cover, 1.2f);

        /// <summary>The same, but it lies flat on the ground instead of facing the camera.</summary>
        public void Flow(Vector3 from, Vector3 to, float wideFrom, float wideTo, Color color, float strengthFrom, float strengthTo, float cover, float fades) =>
            Stretch(from, to, new Vector3(from.z - to.z, 0, to.x - from.x).normalized, wideFrom, wideTo, color, strengthFrom, strengthTo, cover, fades);

        void Stretch(Vector3 from, Vector3 to, Vector3 side, float wideFrom, float wideTo, Color color, float strengthFrom, float strengthTo, float cover, float fades)
        {
            if (used + 4 > corners.Length) return;
            var (first, last) = (Tint(color, strengthFrom, cover), Tint(color, strengthTo, cover));
            for (var k = 0; k < 4; k++)
            {
                float a = k % 2 * 2 - 1;
                open[used++] = k < 2
                    ? new Corner { At = from + side * (a * wideFrom), Color = first, Shape = new Vector4(a, 0, fades, 0) }
                    : new Corner { At = to + side * (a * wideTo), Color = last, Shape = new Vector4(a, 0, fades, 0) };
            }
        }
    }
}
