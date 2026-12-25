using System;
using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// A character's pose. Each joint holds its turn and its shift against its parent, so two
    /// poses can be mixed without shortening a limb. Everything is in Blender's space.
    /// </summary>
    public sealed class ActorPose
    {
        public readonly Quaternion[] Turn;
        public readonly Vector3[] Shift;
        public readonly float[] Shapes;
        /// <summary>How the clip moves over the ground: sideways, backward and up, in meters.</summary>
        public Vector3 Root;
        /// <summary>Radians about the vertical.</summary>
        public float Yaw;

        readonly Quaternion[] turns;

        public ActorPose(ActorInfo info)
        {
            turns = new Quaternion[info.bones.Length];
            Turn = new Quaternion[info.bones.Length];
            Shift = new Vector3[info.bones.Length];
            Shapes = new float[info.shapes.Length];
        }

        /// <summary>Move toward another pose. 0 leaves this one alone and 1 copies the other.</summary>
        public void Mix(ActorPose to, float share) => Mix(to, share, null, default);

        /// <summary>The same, with groups of joints that each follow at their own share.</summary>
        public void Mix(ActorPose to, float share, int[] group, ReadOnlySpan<float> shares)
        {
            if (share <= 0) return;
            for (var i = 0; i < Turn.Length; i++)
            {
                var part = group == null ? share : shares[group[i]];
                Turn[i] = Quaternion.Slerp(Turn[i], to.Turn[i], part);
                Shift[i] = Vector3.Lerp(Shift[i], to.Shift[i], part);
            }
            for (var i = 0; i < Shapes.Length; i++) Shapes[i] = Mathf.Lerp(Shapes[i], to.Shapes[i], share);
            Root = Vector3.Lerp(Root, to.Root, share);
            Yaw = Mathf.Lerp(Yaw, to.Yaw, share);
        }

        /// <summary>
        /// The same for joints that swing past half a turn while two clips are mixed. The short way around would then
        /// change sides and a hand would jump. So each joint keeps to the side it started on: `mine` is this pose at the
        /// start of the mix, and `turned` says which joints of the other then had the opposite sign. Inside a clip no
        /// sign ever changes, so that holds for the whole mix.
        /// </summary>
        public void Mix(ActorPose to, float share, int[] group, ReadOnlySpan<float> shares, Quaternion[] mine, bool[] turned)
        {
            if (share <= 0) return;
            for (var i = 0; i < Turn.Length; i++)
                turns[i] = Around(Quaternion.Dot(Turn[i], mine[i]) < 0 ? Minus(Turn[i]) : Turn[i], turned[i] ? Minus(to.Turn[i]) : to.Turn[i], shares[group[i]]);
            Mix(to, share, group, shares);
            for (var i = 0; i < Turn.Length; i++) Turn[i] = turns[i];
        }

        /// <summary>The same turn, written the other way.</summary>
        static Quaternion Minus(Quaternion q) => new Quaternion(-q.x, -q.y, -q.z, -q.w);

        /// <summary>From one to the other without a look at which way is shorter.</summary>
        static Quaternion Around(Quaternion a, Quaternion b, float part)
        {
            var dot = Quaternion.Dot(a, b);
            // Almost the same, or almost a whole turn apart, which is the same too.
            if (dot > 0.999f || dot < -0.95f) return Quaternion.Slerp(a, b, part);
            var angle = Mathf.Acos(dot);
            var (more, less) = (Mathf.Sin(part * angle), Mathf.Sin((1 - part) * angle));
            return new Quaternion(less * a.x + more * b.x, less * a.y + more * b.y, less * a.z + more * b.z, less * a.w + more * b.w).normalized;
        }

        /// <summary>Turn one joint further, about the axes of the resting character.</summary>
        public void Bend(int bone, float forward, float roll, float yaw) =>
            Turn[bone] = Quaternion.AngleAxis(yaw, Vector3.forward) * Quaternion.AngleAxis(roll, Vector3.up)
                * Quaternion.AngleAxis(forward, Vector3.right) * Turn[bone];
    }

    /// <summary>Reads a character's baked clips. The same frame always gives the same pose.</summary>
    public sealed class ActorMotion
    {
        readonly ActorInfo info;
        readonly float[] rows;
        readonly int width, bones;
        readonly Vector3[] heads, fixShift;
        readonly Quaternion[] fixTurn;
        readonly Quaternion[] turn, turnB;
        readonly Vector3[] shift, shiftB;

        public ActorInfo Info => info;

        public ActorMotion(ActorInfo info, TextAsset file)
        {
            this.info = info;
            bones = info.bones.Length;
            width = bones * 8 + info.shapes.Length + 4;
            rows = file.GetData<float>().ToArray();
            if (rows.Length % width != 0) throw new System.FormatException($"{info.name}'s motion has a bad length");
            turn = new Quaternion[bones];
            turnB = new Quaternion[bones];
            shift = new Vector3[bones];
            shiftB = new Vector3[bones];
            heads = new Vector3[bones];
            fixTurn = new Quaternion[bones];
            fixShift = new Vector3[bones];
            for (var i = 0; i < bones; i++) heads[i] = ActorInfo.Point(info.heads, i);
            for (var i = 0; i < bones; i++) Straighten(i);
        }

        public Vector3 Head(int bone) => heads[bone];
        /// <summary>The largest correction the mirror needs, in degrees and meters.</summary>
        public (float turn, float shift) Uneven(int bone) =>
            (Quaternion.Angle(Quaternion.identity, fixTurn[bone]), (heads[bone] - Flip(heads[info.mirrorBones[bone]])).magnitude);

        static Vector3 Flip(Vector3 v) => new Vector3(-v.x, v.y, v.z);
        static Quaternion Flip(Quaternion q) => new Quaternion(q.x, -q.y, -q.z, q.w);

        /// <summary>
        /// A mirrored pose is exact only where the resting body is symmetric. Ottie's tail rests
        /// to one side, so it first has to be laid over its own mirror image.
        /// </summary>
        void Straighten(int bone)
        {
            fixTurn[bone] = Quaternion.identity;
            var other = info.mirrorBones[bone];
            if (info.turns is { Length: > 0 })
            {
                Quaternion Rest(int i) => new Quaternion(info.turns[i * 4], info.turns[i * 4 + 1], info.turns[i * 4 + 2], info.turns[i * 4 + 3]);
                var straight = Flip(Rest(other)) * Quaternion.Inverse(Rest(bone));
                var rolled = Flip(Rest(other)) * new Quaternion(0, 1, 0, 0) * Quaternion.Inverse(Rest(bone));
                fixTurn[bone] = Quaternion.Angle(Quaternion.identity, straight) < Quaternion.Angle(Quaternion.identity, rolled)
                    ? straight : rolled;
            }
            fixShift[bone] = Flip(heads[other]) - fixTurn[bone] * heads[bone];
        }

        /// <summary>The clip at a frame, which may fall between two of the baked ones.</summary>
        public void Sample(Clip clip, float frame, bool mirror, ActorPose pose)
        {
            frame = clip.loop ? Mathf.Repeat(frame, clip.frames) : Mathf.Clamp(frame, 0, clip.frames);
            var whole = Mathf.Min((int)frame, clip.frames - 1);
            var part = frame - whole;
            int a = (clip.start + whole) * width, b = a + width;
            Joints(a, mirror, turn, shift);
            Joints(b, mirror, turnB, shiftB);
            for (var i = 0; i < bones; i++)
            {
                turn[i] = Quaternion.Slerp(turn[i], turnB[i], part);
                shift[i] = Vector3.Lerp(shift[i], shiftB[i], part);
            }
            for (var i = 0; i < bones; i++)
            {
                var parent = info.parents[i];
                var at = turn[i] * heads[i] + shift[i];
                if (parent < 0)
                {
                    pose.Turn[i] = turn[i];
                    pose.Shift[i] = at - heads[i];
                    continue;
                }
                var back = Quaternion.Inverse(turn[parent]);
                pose.Turn[i] = back * turn[i];
                pose.Shift[i] = back * (at - shift[parent]) - heads[i];
            }
            var shapes = bones * 8;
            for (var i = 0; i < pose.Shapes.Length; i++)
            {
                var from = shapes + (mirror ? info.mirrorShapes[i] : i);
                pose.Shapes[i] = Mathf.Lerp(rows[a + from], rows[b + from], part);
            }
            var root = shapes + pose.Shapes.Length;
            float Way(int i) => Mathf.Lerp(rows[a + root + i], rows[b + root + i], part);
            var side = mirror ? -1 : 1;
            pose.Root = new Vector3(Way(0) * side, Way(1), 0);
            pose.Yaw = Way(2) * side;
        }

        /// <summary>One of the numbers Blender kept for each frame, such as the lowest point.</summary>
        public static float Between(float[] list, Clip clip, float frame)
        {
            frame = Mathf.Clamp(frame, 0, clip.frames);
            var whole = Mathf.Min((int)frame, clip.frames - 1);
            return Mathf.Lerp(list[clip.start + whole], list[clip.start + whole + 1], frame - whole);
        }

        /// <summary>How far the clip has carried the character along the ground by this frame.</summary>
        public float Travel(Clip clip, float frame)
        {
            frame = Mathf.Clamp(frame, 0, clip.frames);
            var whole = Mathf.Min((int)frame, clip.frames - 1);
            var at = (clip.start + whole) * width + width - 1;
            return Mathf.Lerp(rows[at], rows[at + width], frame - whole);
        }

        // Every running clip was made over ground that passes at this speed.
        const double Made = 8;
        readonly Dictionary<string, bool[]> treads = new Dictionary<string, bool[]>();

        /// <summary>
        /// For each step from one baked frame to the next, whether a foot is on the ground. It is
        /// when it lies low and moves back as fast as the trail.
        /// </summary>
        public bool[] Tread(Clip clip)
        {
            if (treads.TryGetValue(clip.name, out var down)) return down;
            down = treads[clip.name] = new bool[clip.frames];
            for (var f = 0; f < down.Length; f++)
                for (var i = 0; i < info.feet.Length; i++)
                {
                    Vector3 before = Foot(f, i), after = Foot(f + 1, i);
                    down[f] |= after.z - ActorInfo.Point(info.feetAt, i).z < 0.012f && (after.y - before.y) * 60 > Made * 0.9;
                }
            return down;

            Vector3 Foot(int frame, int foot)
            {
                var k = (clip.start + frame) * width + info.feet[foot] * 8;
                return new Quaternion(rows[k], rows[k + 1], rows[k + 2], rows[k + 3]) * ActorInfo.Point(info.feetAt, foot)
                    + new Vector3(rows[k + 4], rows[k + 5], rows[k + 6]);
            }
        }

        /// <summary>
        /// Seconds for one step between baked frames when the ground passes at this speed. With a
        /// foot down the clip keeps up with the ground, so nothing slides. In the air it keeps its own
        /// speed, so more speed gives longer bounds instead of hurried legs.
        /// </summary>
        double Beat(Clip clip, bool[] down, int step, double speed)
        {
            bool Down(int i) => clip.loop ? down[(i + down.Length) % down.Length] : i >= 0 && i < down.Length && down[i];
            var quick = speed / Made;
            // The step on either side of a footfall goes halfway, so the legs do not change speed at once.
            var rate = Down(step) ? quick : Down(step - 1) || Down(step + 1) ? (1 + quick) / 2 : 1;
            return 1 / (60 * rate);
        }

        /// <summary>The frame a running clip has reached, from one frame at one time to another time.</summary>
        public double Run(Clip clip, double frame, double since, double time, Func<double, double> speed)
        {
            var down = Tread(clip);
            while (true)
            {
                if (frame >= clip.frames)
                {
                    if (!clip.loop) return clip.frames;
                    frame -= clip.frames;
                }
                var step = (int)frame;
                var beat = Beat(clip, down, step, speed(since));
                var next = since + (step + 1 - frame) * beat;
                if (next > time) return frame + (time - since) / beat;
                (frame, since) = (step + 1, next);
            }
        }

        /// <summary>When a running clip that is on one frame at one time comes to its end.</summary>
        public double Ends(Clip clip, double frame, double since, Func<double, double> speed)
        {
            var down = Tread(clip);
            for (var step = (int)frame; step < clip.frames; step++)
            {
                since += (step + 1 - frame) * Beat(clip, down, step, speed(since));
                frame = step + 1;
            }
            return since;
        }

        void Joints(int row, bool mirror, Quaternion[] turn, Vector3[] shift)
        {
            for (var i = 0; i < bones; i++)
            {
                var k = row + (mirror ? info.mirrorBones[i] : i) * 8;
                var q = new Quaternion(rows[k], rows[k + 1], rows[k + 2], rows[k + 3]);
                var t = new Vector3(rows[k + 4], rows[k + 5], rows[k + 6]);
                if (mirror)
                {
                    q = Flip(q);
                    t = Flip(t) + q * fixShift[i];
                    q *= fixTurn[i];
                }
                (turn[i], shift[i]) = (q, t);
            }
        }

        /// <summary>
        /// Carry every joint down from the hips. Each result moves a point of the resting body to
        /// its place in the pose.
        /// </summary>
        public void Carry(ActorPose pose, Quaternion[] turns, Vector3[] shifts)
        {
            for (var i = 0; i < bones; i++)
            {
                var parent = info.parents[i];
                var q = pose.Turn[i];
                var at = heads[i] + pose.Shift[i];
                if (parent >= 0)
                {
                    q = turns[parent] * q;
                    at = turns[parent] * at + shifts[parent];
                }
                turns[i] = q;
                shifts[i] = at - q * heads[i];
            }
        }
    }
}
