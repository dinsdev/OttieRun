using System;
using System.Linq;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// Draws one character the way the approved iPhone test did. A compute shader poses every
    /// vertex and hair once, then a painted layer, the eyes, a few fur shells and the combed
    /// hairs read the result. The buffers stay in Blender's space. One matrix places them.
    /// </summary>
    public sealed class ActorBody : MonoBehaviour
    {
        [SerializeField] ActorData data;
        [SerializeField] ComputeShader poser;
        [SerializeField] Material solid, eyes, hairs;
        [SerializeField] Material[] fur;        // One for each shell, from the skin out
        [SerializeField] float shadowBox = 2;   // Meters covered by the character's own shadow map

        const int ShadowSize = 1024;
        // He is almost at his chase size by then, so the change to the lighter model does not show.
        const float NearUntil = 0.12f;
        /// <summary>Blender's axes in Unity. Forward -Y becomes +Z and up stays up.</summary>
        static readonly Matrix4x4 FromBlender = new Matrix4x4(
            new Vector4(-1, 0, 0, 0), new Vector4(0, 0, -1, 0), new Vector4(0, 1, 0, 0), new Vector4(0, 0, 0, 1));

        Level near, far;
        GraphicsBuffer bones, shapes;
        Vector4[] boneRows;
        Quaternion[] turns;
        Vector3[] shifts;
        Texture3D tone;
        RenderTexture shadow;
        CommandBuffer commands;
        MaterialPropertyBlock block;
        Matrix4x4 sunView;
        Vector4 towardSun;
        Vector3 hipsBefore, lag;
        bool still = true;

        public ActorData Data => data;
        public ActorInfo Info => data.Info;
        public ActorMotion Motion { get; private set; }
        /// <summary>1 for the close opening view with its own light and fuller model, 0 for the chase.</summary>
        public float CloseUp { get; set; }
        /// <summary>A brief warm flash after a hit.</summary>
        public float Flash { get; set; }
        /// <summary>Meters the ground rises for each meter ahead. The body stays upright and only its feet follow it.</summary>
        public float Slope { get; set; }
        /// <summary>
        /// How many of the four parts of the coat to draw, each a fur shell and a quarter of the
        /// hairs. All of it at once is more than the graphics chip can take on without a late frame.
        /// </summary>
        public int Coat { get; set; } = Coats;
        public const int Coats = 4;
        /// <summary>From Blender's space to the world, as last drawn.</summary>
        public Matrix4x4 Place { get; private set; }
        public Quaternion[] Turns => turns;
        public Vector3[] Shifts => shifts;
        public Level Shown => near != null && near.On ? near : far;

        void Awake() => Load();

        /// <summary>Read the files ahead of time. Later calls do nothing.</summary>
        public void Load()
        {
            if (Motion != null) return;
            Motion = new ActorMotion(Info, data.motion);
            var count = Info.bones.Length;
            turns = new Quaternion[count];
            shifts = new Vector3[count];
            // Three rows a joint. Ottie only uses two, for his dual quaternion.
            boneRows = new Vector4[count * 3];
            bones = new GraphicsBuffer(GraphicsBuffer.Target.Structured, boneRows.Length, 16);
            shapes = new GraphicsBuffer(GraphicsBuffer.Target.Structured, Mathf.Max(1, Info.shapes.Length), 4);
            far = new Level(this, "Far", data.far);
            tone = new Texture3D(33, 33, 33, UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB, 0)
            { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, name = $"{name} tone" };
            tone.SetPixelData(data.tone.GetData<byte>(), 0);
            tone.Apply(false, true);
            shadow = new RenderTexture(ShadowSize, ShadowSize, 32, RenderTextureFormat.Shadowmap)
            { name = $"{name} shadow", filterMode = FilterMode.Bilinear };
            commands = new CommandBuffer { name = $"Pose {name}" };
            block = new MaterialPropertyBlock();
        }

        void OnDestroy()
        {
            near?.Dispose();
            far?.Dispose();
            bones?.Dispose();
            shapes?.Dispose();
            commands?.Dispose();
            if (shadow != null) shadow.Release();
            foreach (var made in new UnityEngine.Object[] { shadow, tone })
                if (made != null) Destroy(made);
        }

        /// <summary>The next pose does not follow from the last one, so nothing should trail.</summary>
        public void Cut() => still = true;

        /// <summary>Pose the character and place it. Seconds since the last call and his speed move the fur tips.</summary>
        public void Draw(ActorPose pose, Vector3 at, float yaw, float roll, float seconds, float speed)
        {
            Load();
            Motion.Carry(pose, turns, shifts);
            var sideways = Quaternion.Euler(0, yaw, 0) * Quaternion.Euler(0, 0, roll);
            var root = Matrix4x4.TRS(at, sideways, Vector3.one) * FromBlender;
            if (Slope != 0)
            {
                // What is further ahead goes further up, so a planted foot does not slip.
                var leaning = Matrix4x4.identity;
                (leaning.m12, leaning.m13) = (Slope, -Slope * at.z);
                root = leaning * root;
            }
            Place = root * Matrix4x4.TRS(pose.Root, Quaternion.AngleAxis(pose.Yaw * Mathf.Rad2Deg, Vector3.forward), Vector3.one);
            transform.SetPositionAndRotation(Place.MultiplyPoint3x4(Vector3.zero), Quaternion.identity);

            for (var i = 0; i < turns.Length; i++)
            {
                var (q, t) = (turns[i], shifts[i]);
                if (Info.linear != 0)
                {
                    var m = Matrix4x4.TRS(t, q, Vector3.one);
                    for (var r = 0; r < 3; r++) boneRows[i * 3 + r] = m.GetRow(r);
                    continue;
                }
                var half = new Quaternion(t.x, t.y, t.z, 0) * q;
                boneRows[i * 3] = new Vector4(q.x, q.y, q.z, q.w);
                boneRows[i * 3 + 1] = new Vector4(half.x, half.y, half.z, half.w) * 0.5f;
            }
            bones.SetData(boneRows);
            shapes.SetData(pose.Shapes);

            var hips = Carry(Info.hips, ActorInfo.Point(Info.hipsAt));
            Lag(hips, seconds, speed);
            // The fuller model is only for the opening, and is let go once the view is behind him.
            if (CloseUp <= 0)
            {
                near?.Dispose();
                near = null;
            }
            else if (CloseUp > NearUntil) near ??= new Level(this, "Near", data.near);
            if (near != null) near.On = CloseUp > NearUntil;
            far.On = near is not { On: true };
            Uniforms(pose, hips);
            Touch(hips);
            Shown.Draw(commands);
        }

        // Soft contact on the trail. Ottie fills the first half of each list and Luna the second.
        static readonly Vector4[] Feet = new Vector4[8], Bodies = new Vector4[2];
        static readonly Vector4 Nowhere = new Vector4(0, 100, 0, 1);

        static ActorBody()
        {
            Array.Fill(Feet, Nowhere);
            Array.Fill(Bodies, Nowhere);
        }

        /// <summary>A hidden character leaves nothing on the trail.</summary>
        void OnDisable()
        {
            if (Info == null) return;
            var luna = Info.linear != 0;
            Array.Fill(Feet, Nowhere, luna ? 4 : 0, 4);
            Bodies[luna ? 1 : 0] = Nowhere;
            Tell();
        }

        static void Tell()
        {
            Shader.SetGlobalVectorArray("_GroveFeet", Feet);
            Shader.SetGlobalVectorArray("_GroveBodies", Bodies);
        }

        /// <summary>Tell the trail where his soles and hips are.</summary>
        void Touch(Vector3 hips)
        {
            var luna = Info.linear != 0;
            for (var i = 0; i < 4; i++)
                Feet[i + (luna ? 4 : 0)] = i < Info.feet.Length
                    ? With(Place.MultiplyPoint3x4(Carry(Info.feet[i], ActorInfo.Point(Info.feetAt, i))), 0.085f)
                    : Nowhere;
            Bodies[luna ? 1 : 0] = With(Place.MultiplyPoint3x4(hips) - Vector3.up * Info.hipsAt[2], luna ? 0.5f : 0.3f);
            Tell();
        }

        public Vector3 Carry(int bone, Vector3 point) => turns[bone] * point + shifts[bone];

        void Lag(Vector3 hips, float seconds, float speed)
        {
            var step = still || seconds <= 0 ? Vector3.zero : (hips - hipsBefore) / (seconds * 60);
            (hipsBefore, still) = (hips, false);
            lag = Vector3.ClampMagnitude(new Vector3(0, Mathf.Min(speed, 8) * 0.0005f, 0) - step * 0.10f, 0.006f);
        }

        static Vector4 With(Vector3 v, float w) => new Vector4(v.x, v.y, v.z, w);

        void Uniforms(ActorPose pose, Vector3 hips)
        {
            var toActor = Place.inverse;
            var lamp = RenderSettings.sun;
            var outside = lamp != null ? -lamp.transform.forward : new Vector3(-0.38f, 0.79f, -0.48f);
            // Before the run the camera looks into the sun, so a soft lamp stands beside it, as in the film.
            var beside = new Vector3(0.42f, 0.64f, 0.64f).normalized;
            var close = Mathf.SmoothStep(0, 1, CloseUp);
            var sun = toActor.MultiplyVector(Vector3.Slerp(outside, beside, close)).normalized;
            Vector4 Between(Vector3 chase, Vector3 studio) => Vector3.Lerp(chase, studio, close);
            block.SetMatrix("_ActorToWorld", Place);
            block.SetMatrix("_WorldToActor", toActor);
            // Four low shells lie under the combed hairs.
            block.SetVector("_Sun", towardSun = With(sun, fur.Length));
            block.SetVector("_Key", With(Between(new Vector3(1.91f, 1.62f, 1.07f), new Vector3(2.45f, 2.12f, 1.80f)), 0.6f));
            block.SetVector("_High", Between(new Vector3(0.62f, 0.52f, 0.46f), new Vector3(0.80f, 0.75f, 0.75f)));
            block.SetVector("_Low", Between(new Vector3(0.42f, 0.34f, 0.28f), new Vector3(0.86f, 0.75f, 0.68f)));
            CoatLight.For(Info).Set(block, close);
            // The shaders add what the grove lets through at each point of the coat.
            block.SetFloat("_Forest", 1 - close);
            block.SetVector("_Motion", lag);
            // Distant hairs are a pixel wide, so strong contrast would look wiry.
            block.SetFloat("_RootShade", Mathf.Lerp(0.97f, 0.80f, close));
            block.SetVector("_Flash", new Vector4(1, 0.72f, 0.30f, Flash));

            var head = Quaternion.Inverse(turns[Info.head]);
            block.SetVector("_Head", new Vector4(head.x, head.y, head.z, head.w));
            // Only Ottie's eyes are bent in the shader. Luna's are modeled.
            if (Info.ball is { Length: 3 })
            {
                block.SetVector("_Ball", With(ActorInfo.Point(Info.ball), Info.irisRadius));
                block.SetVector("_Radii", ActorInfo.Point(Info.radii));
                block.SetVector("_IrisAt", ActorInfo.Point(Info.iris));
            }
            block.SetVector("_Gaze", Gaze(pose));

            // A box around the body, seen from the sun.
            var middle = hips + new Vector3(0, 0, 0.15f);
            var side = Vector3.Cross(Vector3.forward, sun).normalized;
            var up = Vector3.Cross(sun, side);
            var view = Matrix4x4.identity;
            var half = shadowBox / 2;
            view.SetRow(0, With(side / half, -Vector3.Dot(side, middle) / half));
            view.SetRow(1, With(up / half, -Vector3.Dot(up, middle) / half));
            // Depth runs from 0 at the sun to 1 beyond the body.
            view.SetRow(2, With(-sun / (shadowBox * 2), 0.5f + Vector3.Dot(sun, middle) / (shadowBox * 2)));
            block.SetMatrix("_SunView", sunView = view);
            block.SetTexture("_SelfShadow", shadow);
            block.SetTexture("_Tone", tone);
            block.SetTexture("_Coat", Shown == far ? data.farCoat : data.nearCoat);
            block.SetTexture("_Iris", data.iris);
        }

        /// <summary>Which way he looks, and how far each lid has closed.</summary>
        Vector4 Gaze(ActorPose pose)
        {
            if (Info.gaze is not { Length: 4 }) return Vector4.zero;
            float Look(int i) => pose.Shapes[Info.gaze[i]];
            float Shut(int from)
            {
                var sum = 0f;
                for (var i = 0; i < 6; i++) sum += pose.Shapes[Info.blink[from + i]] * (i + 1) / 6;
                return Mathf.Min(1, sum * 1.5f);
            }
            return new Vector4((Look(1) - Look(0)) * 0.22f, (Look(3) - Look(2)) * 0.15f, Shut(0), Shut(6));
        }

        /// <summary>One density of the character. The files are read once, into the graphics chip.</summary>
        public sealed class Level : IDisposable
        {
            const uint Magic = 0x3152544F;
            readonly ActorBody body;
            readonly Part[] parts = new Part[4];
            readonly GameObject root;
            bool on = true;

            public Part Fur => parts[0];
            public Part Bare => parts[1];
            public Part Eyes => parts[2];
            public Part Hairs => parts[3];

            public bool On
            {
                get => on;
                set
                {
                    if (on == value) return;
                    on = value;
                    root.SetActive(value);
                }
            }

            public Level(ActorBody body, string name, TextAsset file)
            {
                this.body = body;
                root = new GameObject(name);
                root.transform.SetParent(body.transform, false);
                var bytes = file.GetData<byte>();
                var head = bytes.GetSubArray(0, 64).Reinterpret<uint>(1);
                if (head[0] != Magic) throw new FormatException($"{file.name} is not a character file");
                if (head[1] != body.Info.influences) throw new FormatException($"{file.name} does not match its joints");
                var at = 64;
                string[] names = { "Fur", "Bare", "Eyes", "Hairs" };
                Material[][] looks = { body.fur, new[] { body.solid }, new[] { body.eyes }, new[] { body.hairs } };
                for (var i = 0; i < 4; i++)
                    parts[i] = new Part(root.transform, names[i], looks[i], bytes, ref at, (int)head[2 + i * 2],
                        (int)head[3 + i * 2], (int)head[1], (int)head[10 + i], i == 3);
                if (at != bytes.Length) throw new FormatException($"{file.name} has a bad length");
            }

            public void Draw(CommandBuffer commands)
            {
                commands.Clear();
                var poser = body.poser;
                foreach (var part in parts)
                    part.Pose(commands, poser, body.Info.linear != 0, body.bones, body.shapes);
                commands.SetRenderTarget(body.shadow);
                commands.ClearRenderTarget(true, false, Color.clear);
                Fur.Shade(commands, body.block);
                Bare.Shade(commands, body.block);
                Fur.Light(commands, body);
                Hairs.Light(commands, body);
                Graphics.ExecuteCommandBuffer(commands);
                foreach (var part in parts) part.Show(body.block, body.Coat);
            }

            public void Dispose()
            {
                foreach (var part in parts) part?.Dispose();
                if (root != null) Destroy(root);
            }
        }

        public sealed class Part : IDisposable
        {
            readonly GraphicsBuffer rest, skins, morphs, posed;
            readonly Mesh mesh;
            readonly MeshRenderer look;
            readonly bool hair;
            readonly Material first;
            readonly Material[][] coats;
            readonly int shade;
            int coat = Coats;
            int kernel = -1;
            public readonly int Rows;

            /// <summary>The posed points, 16 numbers for a vertex and 20 for a hair.</summary>
            public GraphicsBuffer Posed => posed;
            public GraphicsBuffer Rest => rest;
            public MeshRenderer Look => look;
            public Mesh Mesh => mesh;

            public Part(Transform parent, string name, Material[] materials, NativeArray<byte> file, ref int at,
                int rows, int indices, int influences, int offsets, bool hair)
            {
                (Rows, this.hair) = (rows, hair);
                var wide = hair ? 80 : 64;
                rest = Take(file, ref at, rows, wide);
                mesh = new Mesh { name = name, indexFormat = IndexFormat.UInt32 };
                // The shaders read their own buffers. The mesh only says how the points connect.
                mesh.SetVertexBufferParams(rows * (hair ? 5 : 1), new VertexAttributeDescriptor(
                    VertexAttribute.Position, VertexAttributeFormat.UNorm8, 4));
                if (hair) indices = Ribbons(rows);
                else
                {
                    mesh.SetIndexBufferParams(indices, IndexFormat.UInt32);
                    mesh.SetIndexBufferData(file, at, 0, indices * 4, Quiet);
                    at += indices * 4;
                }
                // The hairs come in quarters, each spread over the whole body.
                var pieces = hair ? Coats : 1;
                var parts = new SubMeshDescriptor[pieces];
                for (int i = 0, from = 0; i < pieces; i++)
                {
                    parts[i] = new SubMeshDescriptor(from, hair ? Quarter(rows, i) * 9 : indices);
                    from += parts[i].indexCount;
                }
                mesh.SetSubMeshes(parts, Quiet);
                mesh.UploadMeshData(true);
                skins = Take(file, ref at, rows * (influences == 8 ? 7 : 4), 4);
                morphs = Take(file, ref at, offsets, 32);
                posed = new GraphicsBuffer(GraphicsBuffer.Target.Structured, rows, wide);
                var holder = new GameObject(name);
                holder.transform.SetParent(parent, false);
                holder.AddComponent<MeshFilter>().sharedMesh = mesh;
                look = holder.AddComponent<MeshRenderer>();
                first = materials[0];
                // Unity draws the last piece of a mesh again for each further material, which makes the shells.
                var all = hair ? Enumerable.Repeat(first, Coats).ToArray() : materials;
                coats = Enumerable.Range(0, Coats + 1)
                    .Select(n => name is "Fur" or "Hairs" ? all.Take(Mathf.Max(1, n * all.Length / Coats)).ToArray() : all).ToArray();
                look.sharedMaterials = all;
                shade = first.FindPass("SelfShadow");
                look.shadowCastingMode = name is "Fur" or "Bare" ? ShadowCastingMode.On : ShadowCastingMode.Off;
                look.receiveShadows = false;
                look.lightProbeUsage = LightProbeUsage.Off;
                look.reflectionProbeUsage = ReflectionProbeUsage.Off;
                // Roomy enough for every pose, so the camera never drops half a tail.
                look.localBounds = new Bounds(new Vector3(0, 0.8f, 0), Vector3.one * 3.4f);
            }

            const MeshUpdateFlags Quiet = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds
                | MeshUpdateFlags.DontNotifyMeshUsers;

            static int Quarter(int count, int piece) => (count + Coats - 1 - piece) / Coats;

            /// <summary>Five corners a hair, in three triangles.</summary>
            int Ribbons(int count)
            {
                var list = new NativeArray<uint>(count * 9, Allocator.Temp, NativeArrayOptions.UninitializedMemory);
                ReadOnlySpan<uint> corners = stackalloc uint[] { 0, 1, 3, 0, 3, 2, 2, 3, 4 };
                var at = 0;
                for (var piece = 0; piece < Coats; piece++)
                    for (var i = piece; i < count; i += Coats)
                        for (var k = 0; k < 9; k++)
                            list[at++] = (uint)i * 5 + corners[k];
                mesh.SetIndexBufferParams(list.Length, IndexFormat.UInt32);
                mesh.SetIndexBufferData(list, 0, 0, list.Length, Quiet);
                list.Dispose();
                return count * 9;
            }

            static GraphicsBuffer Take(NativeArray<byte> file, ref int at, int count, int wide)
            {
                var made = new GraphicsBuffer(GraphicsBuffer.Target.Structured, Mathf.Max(1, count), wide);
                if (count > 0) made.SetData(file, at, 0, count * wide);
                at += count * wide;
                return made;
            }

            public void Pose(CommandBuffer commands, ComputeShader poser, bool linear, GraphicsBuffer bones, GraphicsBuffer shapes)
            {
                if (Rows == 0) return;
                if (kernel < 0) kernel = poser.FindKernel((hair ? "Hairs" : "Vertices") + (linear ? "Linear" : "Dual"));
                commands.SetComputeIntParam(poser, "_Rows", Rows);
                commands.SetComputeBufferParam(poser, kernel, hair ? "_RestHairs" : "_RestVertices", rest);
                commands.SetComputeBufferParam(poser, kernel, "_Skins", skins);
                commands.SetComputeBufferParam(poser, kernel, "_Morphs", morphs);
                commands.SetComputeBufferParam(poser, kernel, "_Bones", bones);
                commands.SetComputeBufferParam(poser, kernel, "_Shapes", shapes);
                commands.SetComputeBufferParam(poser, kernel, hair ? "_PosedHairs" : "_PosedVertices", posed);
                commands.DispatchCompute(poser, kernel, (Rows + 63) / 64, 1, 1);
            }

            /// <summary>Store each point's share of the sun beside it, once for all shells.</summary>
            public void Light(CommandBuffer commands, ActorBody body)
            {
                if (Rows == 0) return;
                var (poser, lit) = (body.poser, body.poser.FindKernel(hair ? "HairsShade" : "VerticesShade"));
                commands.SetComputeIntParam(poser, "_Rows", Rows);
                commands.SetComputeMatrixParam(poser, "_SunView", body.sunView);
                commands.SetComputeVectorParam(poser, "_Sun", body.towardSun);
                commands.SetComputeTextureParam(poser, lit, "_SelfShadow", body.shadow);
                commands.SetComputeBufferParam(poser, lit, hair ? "_PosedHairs" : "_PosedVertices", posed);
                commands.DispatchCompute(poser, lit, (Rows + 63) / 64, 1, 1);
            }

            void Point(MaterialPropertyBlock block)
            {
                block.SetBuffer(hair ? "_Hairs" : "_Mesh", posed);
                if (!hair) block.SetBuffer("_Still", rest);
            }

            /// <summary>Into the character's own shadow map.</summary>
            public void Shade(CommandBuffer commands, MaterialPropertyBlock block)
            {
                if (Rows == 0) return;
                Point(block);
                commands.DrawMesh(mesh, Matrix4x4.identity, first, 0, shade, block);
            }

            public void Show(MaterialPropertyBlock block, int coat)
            {
                if (Rows == 0) return;
                if (this.coat != coat) look.sharedMaterials = coats[this.coat = coat];
                Point(block);
                look.SetPropertyBlock(block);
            }

            public void Dispose()
            {
                rest.Dispose();
                skins.Dispose();
                morphs.Dispose();
                posed.Dispose();
                Destroy(mesh);
            }
        }
    }
}
