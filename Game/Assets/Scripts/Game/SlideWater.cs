using System;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// The water he slides on, with its splashes. Every bit of it is worked out from where he was and when, so it stops
    /// with a pause and looks the same at any frame rate. It lies where he slid, also through a lane change and up a
    /// ramp. Toward the end of the slide it runs thin, which says that his feet are about to count again.
    ///
    /// The last of it is out of view or has fallen half a second after the slide. The first row that can hurt him comes
    /// later than that, so none of it can be left over at a tag.
    /// </summary>
    public sealed class SlideWater : IDisposable
    {
        /// <summary>Seconds before the end from which the water runs thin, and what is left of it then.</summary>
        public const float Thins = 1.2f, Thin = 0.3f;
        /// <summary>Seconds a drop is in the air at most.</summary>
        public const float Falls = 0.45f;
        /// <summary>Meters after which the pattern of the water repeats. GroveWater.shader has the same number.</summary>
        const double Repeats = 60;
        const float Half = 0.50f, Front = 0.40f, Behind = -3.4f;
        const float High = 0.013f;
        // How far behind him it is still blue.
        const float Blue = 1.5f;
        const int Step = 4, Born = 4, Many = 12;        // Ticks along the trail, ticks from drop to drop, drops in a burst
        const int Most = 64;                            // Cuts across the water
        // Drops go along with him for most of the way, or they would be behind the camera at once.
        const float Along = 0.6f;
        // The tail of one that flies, against one that is still in the water.
        const float Round = 0.3f;

        struct Corner
        {
            public Vector3 At;
            public Vector4 Water;   // Across, meters along the trail, how much there is, how near him
        }

        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4),
        };
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices;
        static readonly Bounds Everywhere = new Bounds(new Vector3(0, 0, 40), Vector3.one * 200);

        /// <summary>Draws one drop: where, how long it is in meters, how it is turned and how much tail it has. Its head is up.</summary>
        public delegate void Splashes(Vector3 at, float size, Quaternion turn, float tail);

        readonly NativeArray<Corner> corners = new NativeArray<Corner>(2 * Most, Allocator.Persistent);
        NativeArray<Corner> open;
        readonly Splashes splashes;
        int cuts;

        public Mesh Mesh { get; }
        /// <summary>Drops in the picture right now, and stretches of water, for the checks.</summary>
        public int Drops { get; private set; }
        public int Stretches => Mathf.Max(0, cuts - 1);

        public SlideWater(Splashes splashes)
        {
            this.splashes = splashes;
            open = corners;
            Mesh = new Mesh { name = "Slide water" };
            Mesh.MarkDynamic();
            Mesh.SetVertexBufferParams(2 * Most, Layout);
            Mesh.SetIndexBufferParams(6 * (Most - 1), IndexFormat.UInt16);
            var faces = new NativeArray<ushort>(6 * (Most - 1), Allocator.Temp);
            for (var i = 0; i < Most - 1; i++)
                for (var k = 0; k < 6; k++) faces[6 * i + k] = (ushort)(2 * i + (k < 3 ? k : k == 3 ? 2 : k == 4 ? 1 : 3));
            Mesh.SetIndexBufferData(faces, 0, 0, faces.Length, Quiet);
            Mesh.bounds = Everywhere;
            faces.Dispose();
        }

        public void Dispose()
        {
            corners.Dispose();
            if (Application.isPlaying) UnityEngine.Object.Destroy(Mesh);
            else UnityEngine.Object.DestroyImmediate(Mesh);
        }

        public void Clear() => (Drops, cuts) = (0, 0);

        /// <summary>A strip too small to see, so that its shader is ready before the first slide.</summary>
        public void Warm(Vector3 at)
        {
            Clear();
            Cut(at, 0.001f, 0, 0, 0);
            Cut(at + Vector3.forward * 0.001f, 0.001f, 0, 0, 0);
            Send();
        }

        /// <summary>The water at one moment, for someone who is drawn so many meters behind his place.</summary>
        public void Show(RunSim sim, MoveSettings set, double ahead, float held)
        {
            Clear();
            if (sim.Belly == null) return;
            var begun = sim.Tick - sim.BellySince + ahead * RunSim.Rate;
            if (begun < 0 || begun > sim.Belly.Ticks + Falls * RunSim.Rate) return;
            var now = new Moment(sim, set, ahead, begun, held);
            Flow(now);
            Send();
            Splash(now);
        }

        void Send()
        {
            Mesh.SetVertexBufferData(corners, 0, 0, 2 * cuts, 0, Quiet);
            Mesh.SetSubMesh(0, new SubMeshDescriptor(0, 6 * Stretches) { bounds = Everywhere, vertexCount = 2 * cuts }, Quiet);
        }

        /// <summary>One moment of a slide, and where things were some ticks before it.</summary>
        readonly struct Moment
        {
            public readonly RunSim Sim;
            public readonly MoveSettings Set;
            public readonly double Ahead, Begun, Distance;
            /// <summary>Ticks since he was where he is drawn now. More than 0 only while a blunt end holds him up.</summary>
            public readonly double Late;

            public Moment(RunSim sim, MoveSettings set, double ahead, double begun, float held)
            {
                (Sim, Set, Ahead, Begun, Distance, Late) = (sim, set, ahead, begun, sim.Distance(ahead), 0);
                while (held > 0 && Late < begun && Covered(Late) < held) Late += 0.5;
            }

            /// <summary>Whether he is in the water where he is drawn. On his way up a blunt end he is not.</summary>
            public bool Down => Sim.Lift(Ahead) < Place(Late).at.y + 0.12;

            /// <summary>Meters he has covered in the last so many ticks.</summary>
            public float Covered(double ticks)
            {
                var belly = Sim.Belly;
                var then = Sim.TrailClock(Ahead) - (ticks + belly.Gained(Begun) - belly.Gained(Begun - ticks)) / RunSim.Rate;
                return (float)(Distance - Sim.Course.Pace.Meters(then));
            }

            /// <summary>The ground under him then, seen from where he is now, and whether he was down on it.</summary>
            public (Vector3 at, bool wet) Place(double ticks)
            {
                var back = Mathf.Max(0, (float)(ticks - Ahead * RunSim.Rate));
                var whole = (int)back;
                var (near, far, part) = (Sim.Past(whole), Sim.Past(whole + 1), back - whole);
                var (x, lift) = (Mathf.Lerp((float)near.x, (float)far.x, part), Mathf.Lerp((float)near.lift, (float)far.lift, part));
                if (ticks <= Ahead * RunSim.Rate) (x, lift) = ((float)Sim.DrawnX(Ahead), (float)Sim.Lift(Ahead));
                var covered = Covered(ticks);
                var ground = (float)Sim.Course.Ground(Set, x, Distance - covered);
                return (new Vector3(x, ground, -covered), lift < ground + 0.12f);
            }

            /// <summary>How much water there was then, from 0 to 1.</summary>
            public float Water(double ticks)
            {
                var (since, left) = (Begun - ticks, Sim.Belly.Ticks - Begun + ticks);
                if (since < 0 || left <= 0) return 0;
                return Mathf.Clamp01((float)since / 10) * Mathf.Lerp(Thin, 1, (float)(left / RunSim.Rate) / Thins);
            }
        }

        void Flow(Moment now)
        {
            var start = Math.Floor(now.Distance / Repeats) * Repeats;
            // From his chest back to where the camera sees no more of it. The front is round and hidden under him.
            var (at, wet) = now.Place(now.Late);
            var full = wet ? now.Water(now.Late) : 0;
            for (var k = 0; k < 6; k++)
            {
                var turn = Mathf.PI / 12 * k;
                var z = at.z + Front * Mathf.Cos(turn);
                At(new Vector3(at.x, (float)now.Sim.Course.Ground(now.Set, at.x, now.Distance + z), z), full, Mathf.Sin(turn));
            }
            At(at, full, 1);
            var last = full > 0;
            for (var ticks = now.Late; at.z > Behind && now.Begun - ticks >= 0; ticks += Step)
            {
                var (next, down) = now.Place(ticks + Step);
                var less = down ? now.Water(ticks + Step) : 0;
                // Not down the face of a blunt end.
                if (Mathf.Abs(next.y - at.y) >= 0.4f)
                {
                    At(at, 0, 1);
                    At(next, 0, 1);
                }
                At(next, less, 1);
                last |= less > 0;
                at = next;
            }
            // All of it is behind the camera.
            if (!last) cuts = 0;

            void At(Vector3 place, float much, float wide) =>
                Cut(place + Vector3.up * High, Half * wide * (0.6f + 0.4f * much), (float)(now.Distance + place.z - start), much, Mathf.Clamp01(1 + place.z / Blue));
        }

        /// <summary>One line across the water. The strip goes from each to the next.</summary>
        void Cut(Vector3 at, float half, float along, float much, float near)
        {
            if (cuts == Most) return;
            for (var side = -1; side <= 1; side += 2)
                open[2 * cuts + (side + 1) / 2] = new Corner { At = at + Vector3.right * (side * half), Water = new Vector4(side, along, much, near) };
            cuts++;
        }

        void Splash(Moment now)
        {
            var lasts = Falls * RunSim.Rate;
            var first = (int)Math.Max(0, Math.Ceiling((now.Begun - lasts) / Born));
            for (var k = first; k * Born <= now.Begun && k * Born < now.Sim.Belly.Ticks; k++)
            {
                var ticks = now.Begun - k * Born;
                var (at, wet) = now.Place(Math.Max(ticks, now.Late));
                if (!wet || ticks < now.Late && !now.Down) continue;
                var strong = now.Water(ticks);
                for (var side = -1; side <= 1; side += 2)
                    Drop(at + new Vector3(side * 0.40f, 0, 0.3f), at.y, ticks, 7 * k + side, side, strong);
            }
            Wings(now);
            Burst(now, now.Begun, now.Sim.BellySince, Many);
            // What he knocks away sends up some more.
            for (var i = now.Sim.Events.Count - 1; i >= 0; i--)
            {
                var ago = now.Begun - (now.Sim.Events[i].Tick - now.Sim.BellySince);
                if (ago > lasts || ago > now.Begun) break;
                if (now.Sim.Events[i].Kind == EventKind.Knock) Burst(now, ago, now.Sim.Events[i].Tick, Many / 2);
            }
        }

        /// <summary>The water he pushes up at both sides. It stays with him and never stands still.</summary>
        void Wings(Moment now)
        {
            var (at, wet) = now.Place(now.Late);
            var strong = now.Water(now.Late);
            if (!wet || !now.Down || strong <= 0) return;
            var time = (float)(now.Begun / RunSim.Rate);
            for (var side = -1; side <= 1; side += 2)
                for (var k = 0; k < Wing.Length; k++)
                {
                    var (angle, size, z) = Wing[k];
                    var beat = Mathf.Sin(time * (17 + 5 * k) + 2.1f * k + side);
                    var turn = (angle + 7 * beat) * Mathf.Deg2Rad;
                    var way = new Vector3(side * Mathf.Cos(turn), Mathf.Sin(turn), -0.3f).normalized;
                    size *= strong * (1 + 0.16f * Mathf.Sin(time * (23 - 4 * k) + k - side));
                    Drops++;
                    // Its tail stays in the water at his side.
                    splashes(at + new Vector3(side * 0.24f, 0.02f, z) + way * (0.55f * size), size, Turned(way, side), 1);
                }
        }

        // How steep, how long and how far ahead of his middle each bit of a wing is: three at his hip, two at his shoulder.
        static readonly (float angle, float size, float z)[] Wing = { (16, 0.50f, -0.10f), (40, 0.66f, 0.02f), (64, 0.42f, 0.14f), (30, 0.44f, 0.36f), (60, 0.34f, 0.46f) };

        static Quaternion Turned(Vector3 way, int side) => Quaternion.FromToRotation(Vector3.up, way) * Quaternion.Euler(0, side > 0 ? 180 : 0, 0);

        void Burst(Moment now, double ticks, int number, int many)
        {
            if (ticks < 0 || ticks > Falls * RunSim.Rate) return;
            var (at, _) = now.Place(Math.Max(ticks, now.Late));
            for (var k = 0; k < many; k++)
            {
                var way = k % 2 * 2 - 1;
                Drop(at + new Vector3(way * 0.35f, 0, 0.5f), at.y, ticks, number + 13 * k, way, 1.25f);
            }
        }

        /// <summary>
        /// One drop, so many ticks after it left the ground. The number decides how big it is and how it flies. It
        /// points where it flies, so a big one rises out of the water with its tail still in it.
        /// </summary>
        void Drop(Vector3 from, float ground, double ticks, int number, int side, float strong)
        {
            var t = (float)(ticks / RunSim.Rate);
            from.z *= 1 - Along;
            var fly = new Vector2(side * (0.6f + 1.9f * Chance(number)), (2.0f + 1.5f * Chance(number + 101)) * strong);
            var at = new Vector3(from.x + fly.x * t, ground + 0.03f + fly.y * t - 6 * t * t, from.z);
            if (t >= Falls || at.y < ground) return;
            Drops++;
            var big = Chance(number + 211);
            var size = (0.16f + 0.22f * big * big) * Mathf.Min(1, strong) * (1 - 0.55f * t / Falls);
            splashes(at, size, Turned(new Vector3(fly.x, fly.y - 12 * t, -0.25f), side), Round);
        }

        /// <summary>Always the same number from 0 to 1 for the same drop.</summary>
        static float Chance(int number) => Mathf.Repeat(Mathf.Sin(number % 1000 * 12.9898f) * 437.585f, 1);
    }
}
