using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Chooses Ottie's clips from what the simulation did. It reads the events with their exact
    /// steps, so the frame rate cannot change which clip plays or how far along it is.
    /// </summary>
    public sealed class OttieMoves
    {
        const float Fps = 60;
        const double Tick = 1.0 / RunSim.Rate;
        /// <summary>From the second hit to Luna's paw on his shoulder. Her clip pats on this frame.</summary>
        public const double TagDelay = 21 / 60.0;

        // Where the parts of each clip fall, counted from 0.
        const float DodgeFrom = 7.5f;                       // The body starts across the lane
        const float TakeOff = 15, Airborne = 43;            // The feet leave the ground on 15 and land on 58
        const float SlideFrom = 18, SlideDown = 26, SlideUp = 52, SlideEnd = 60;
        const float Snag = 16;                              // The toes catch
        const int Stride = 24;

        // His arms and tail arrive this much after the rest of him, so a quick swipe does not fling them.
        const float Loose = 0.08f, Sweep = 0.025f;

        enum Kind { Run, Dodge, Jump, Landing, Slide, Trip, Tag }

        static readonly string[] LooseParts = { "Tail", "Arm", "Forearm", "Paw", "Finger", "Thumb" };
        static readonly string[] Legs = { "Thigh", "Shin", "Foot", "Toes" };

        sealed class Layer
        {
            public Kind Kind;
            public Clip Clip;
            public bool Mirror;
            public double Began;
            public float From, Fade;
            public int Exit;        // The run frame it ends on
        }

        readonly ActorMotion motion;
        readonly MoveSettings set;
        readonly Clip run, left, right, jump, landing, slide, trip, tag;
        readonly List<Layer> layers = new List<Layer>();
        readonly ActorPose other;
        readonly int[] group;       // 0 for the body, 1 for the legs, 2 for the arms and tail
        readonly Quaternion[] turns;
        readonly Vector3[] shifts;
        readonly (int bone, Vector3 point)[] soles;
        int read, lane;
        bool busy;                  // In the air or sliding
        double hitAt = -9;
        float gap;                  // -1 or 1, the way he glances after a hit
        Hazard struck;
        double tagAt = double.PositiveInfinity;
        int tagSide = 1;

        public OttieMoves(ActorMotion motion, MoveSettings settings)
        {
            this.motion = motion;
            set = settings;
            var info = motion.Info;
            run = info.Clip("Run");
            left = info.Clip("Dodge left");
            right = info.Clip("Dodge right");
            jump = info.Clip("Jump");
            landing = info.Clip("Landing");
            slide = info.Clip("Slide");
            trip = info.Clip("Trip");
            tag = info.Clip("Tag");
            other = new ActorPose(info);
            // He has to be down in four frames when he slides. His legs sweep in just behind the drop.
            group = info.bones.Select(b => LooseParts.Any(b.Contains) ? 2 : Legs.Any(b.Contains) ? 1 : 0).ToArray();
            turns = new Quaternion[info.bones.Length];
            shifts = new Vector3[info.bones.Length];
            // The outline of each sole, on the ground in the resting pose.
            soles = info.feet.SelectMany(toes =>
            {
                var (foot, ball) = (info.parents[toes], motion.Head(toes));
                Vector3 At(float across, float back) => new Vector3(ball.x + across, ball.y + back, 0);
                return new[]
                {
                    (foot, At(-0.05f, 0.16f)), (foot, At(0.05f, 0.16f)), (foot, At(-0.07f, 0.03f)), (foot, At(0.07f, 0.03f)),
                    (toes, At(-0.08f, -0.045f)), (toes, At(0.08f, -0.045f)), (toes, At(-0.06f, -0.085f)), (toes, At(0.06f, -0.085f)),
                };
            }).ToArray();
            Begin();
        }

        /// <summary>The clip on top right now, for tests and the phone log.</summary>
        public string Now => layers[^1].Clip.name;
        public bool Mirrored => layers[^1].Mirror;

        public void Begin()
        {
            layers.Clear();
            layers.Add(new Layer { Kind = Kind.Run, Clip = run });
            read = lane = 0;
            busy = false;
            hitAt = -9;
            tagAt = double.PositiveInfinity;
        }

        /// <summary>Take in everything that has happened up to this moment.</summary>
        public void Follow(RunSim sim, double time)
        {
            for (; read < sim.Events.Count; read++)
            {
                var e = sim.Events[read];
                Settle(e.Tick * Tick);
                Use(e, sim);
            }
            Settle(time);
        }

        void Use(RunEvent e, RunSim sim)
        {
            var at = e.Tick * Tick;
            switch (e.Kind)
            {
                case EventKind.Dodge:
                    var clip = e.Lane < lane ? left : right;
                    lane = e.Lane;
                    if (busy) break;
                    Push(Kind.Dodge, clip, false, at, DodgeFrom, 0.14f, clip == left ? 18 : 6);
                    break;
                case EventKind.Jump:
                    busy = true;
                    // Either foot can push off. The nearer one keeps the legs from crossing.
                    Push(Kind.Jump, jump, Nearer(at, TakeOff), at, TakeOff, 0.08f, 0);
                    break;
                case EventKind.Slide:
                    busy = true;
                    Push(Kind.Slide, slide, Nearer(at, SlideFrom), at, SlideFrom, 0.08f, 0);
                    break;
                case EventKind.Land:
                    busy = false;
                    if (Top.Kind == Kind.Jump) Push(Kind.Landing, landing, Top.Mirror, at, 0, 0.03f, 0);
                    break;
                case EventKind.Hit:
                    hitAt = at;
                    struck = e.Hazard;
                    gap = Gap(sim, e);
                    if (!busy) Push(Kind.Trip, trip, Nearer(at, Snag), at, Snag, 0.1f, 0);
                    break;
                case EventKind.Tagged:
                    tagAt = at + TagDelay;
                    tagSide = LunaView.Side((float)sim.X);
                    break;
            }
        }

        /// <summary>The way out. An empty lane beside what he hit, or the side he is already on.</summary>
        static float Gap(RunSim sim, RunEvent hit)
        {
            var off = sim.X - hit.Lane * 2;
            if (Math.Abs(off) > 0.1) return Math.Sign(off);
            var row = sim.Course[hit.Row];
            if (hit.Lane < 1 && row[hit.Lane + 1] == Hazard.None) return 1;
            if (hit.Lane > -1 && row[hit.Lane - 1] == Hazard.None) return -1;
            return hit.Lane <= 0 ? 1 : -1;
        }

        Layer Top => layers[^1];

        void Push(Kind kind, Clip clip, bool mirror, double at, float from, float fade, int exit) => layers.Add(new Layer
        {
            Kind = kind, Clip = clip, Mirror = mirror, Began = at, From = from, Fade = fade,
            Exit = (exit + (mirror ? Stride / 2 : 0)) % Stride,
        });

        /// <summary>Start whatever follows each clip that has ended by now.</summary>
        void Settle(double time)
        {
            if (time >= tagAt && Top.Kind != Kind.Tag)
            {
                var high = Top.Kind is Kind.Jump or Kind.Slide;
                // His clip was made for a pat on the right shoulder. The mirror takes it on the left.
                Push(Kind.Tag, tag, tagSide < 0, tagAt, 0, high ? 0.25f : 0.1f, 0);
            }
            while (Top.Kind is not (Kind.Run or Kind.Tag) && End(Top) <= time)
            {
                var done = Top;
                if (done.Kind == Kind.Jump)
                    Push(Kind.Landing, landing, done.Mirror, End(done), 0, 0.03f, 0);
                else
                    Push(Kind.Run, run, false, End(done), done.Exit, done.Mirror ? 0.1f : 0, 0);
            }
            var whole = layers.FindLastIndex(l => time - l.Began >= (l.Fade > 0 ? l.Fade + Loose : 0));
            if (whole > 0) layers.RemoveRange(0, whole);
        }

        double End(Layer layer) => layer.Began + layer.Kind switch
        {
            Kind.Jump => set.JumpTime,
            Kind.Slide => set.SlideTime + (layer.Clip.frames - SlideEnd) / Fps,
            _ => (layer.Clip.frames - layer.From) / Fps,
        };

        /// <summary>The frame of the clip that belongs to this moment.</summary>
        float Frame(Layer layer, double time)
        {
            var t = (float)(time - layer.Began);
            switch (layer.Kind)
            {
                case Kind.Jump:
                    // The clip is in the air for exactly as long as the simulation says.
                    return TakeOff + Airborne * Mathf.Clamp01(t / (float)set.JumpTime);
                case Kind.Slide:
                    float down = (float)set.SlideDrop, up = (float)(set.SlideTime - set.SlideRise), end = (float)set.SlideTime;
                    if (t < down) return Mathf.Lerp(SlideFrom, SlideDown, t / down);
                    if (t < up) return Mathf.Lerp(SlideDown, SlideUp, (t - down) / (up - down));
                    if (t < end) return Mathf.Lerp(SlideUp, SlideEnd, (t - up) / (end - up));
                    return SlideEnd + (t - end) * Fps;
                default:
                    return layer.From + t * Fps;
            }
        }

        /// <summary>Whether the mirrored clip starts closer to the step he is on.</summary>
        bool Nearer(double at, float entry)
        {
            var top = Top;
            var now = top.Kind == Kind.Run ? Frame(top, at) : top.Exit - (float)(End(top) - at) * Fps;
            var off = Mathf.Abs(Mathf.DeltaAngle(now * 360 / Stride, entry * 360 / Stride));
            return off > 90;
        }

        /// <summary>His pose at this moment. The height above the ground is in the root.</summary>
        public void Pose(double time, ActorPose pose)
        {
            float low = 0, height = 0;
            for (var i = 0; i < layers.Count; i++)
            {
                var layer = layers[i];
                var frame = Frame(layer, time);
                var share = i == 0 ? 1 : Share(layer, time, layer.Fade);
                motion.Sample(layer.Clip, frame, layer.Mirror, i == 0 ? pose : other);
                if (i > 0) pose.Mix(other, share, group, stackalloc float[]
                {
                    share, Share(layer, time, layer.Fade + (layer.Kind == Kind.Slide ? Sweep : 0)), Share(layer, time, layer.Fade + Loose),
                });
                var under = ActorMotion.Between(motion.Info.low, layer.Clip, frame);
                low = Mathf.Lerp(low, under, share);
                // The clip already rises. Only the difference to the simulated height is added, so
                // his lowest point is where the collisions say it is, also while clips are mixed.
                if (layer.Kind == Kind.Jump) height = Lift(layer, time) - low * share;
                else height = Mathf.Lerp(height, 0, share);
            }
            pose.Root = new Vector3(0, 0, height);
            if (layers.Count > 1) Ground(time, pose);
            Flinch(time, pose);
        }

        static float Share(Layer layer, double time, float fade) =>
            layer.Fade > 0 ? Mathf.SmoothStep(0, 1, (float)(time - layer.Began) / fade) : 1;

        /// <summary>Two steps mixed halfway can reach lower than either. Lift him until the soles are level.</summary>
        void Ground(double time, ActorPose pose)
        {
            motion.Carry(pose, turns, shifts);
            var lowest = 0f;
            foreach (var (bone, point) in soles) lowest = Mathf.Min(lowest, (turns[bone] * point + shifts[bone]).z + pose.Root.z);
            pose.Root.z -= lowest;
        }

        float Lift(Layer jump, double time)
        {
            var t = Mathf.Clamp01((float)((time - jump.Began) / set.JumpTime));
            return 4 * (float)set.JumpHeight * t * (1 - t);
        }

        /// <summary>
        /// What the stumble alone cannot say. He glances off a trunk toward the gap, ducks under
        /// a branch and jolts if he was in the air or sliding.
        /// </summary>
        void Flinch(double time, ActorPose pose)
        {
            var since = (float)(time - hitAt);
            if (since is < 0 or > 0.7f) return;
            var force = Mathf.SmoothStep(0, 1, since / 0.08f) * Mathf.Exp(-Mathf.Max(0, since - 0.08f) * 6);
            var info = motion.Info;
            int spine = info.Bone("DEF-Spine"), chest = info.Bone("DEF-Chest"), neck = info.Bone("DEF-Neck");
            // In Blender he faces away from +Y and his right is -X, so the gap at +1 is a turn below zero.
            switch (struck)
            {
                case Hazard.Trunk:
                    pose.Bend(spine, -4 * force, -10 * gap * force, -12 * gap * force);
                    pose.Bend(chest, -4 * force, -10 * gap * force, -14 * gap * force);
                    pose.Bend(neck, 0, 8 * gap * force, -10 * gap * force);
                    break;
                case Hazard.Branch:
                    pose.Bend(spine, 14 * force, 0, 0);
                    pose.Bend(chest, 12 * force, 0, 0);
                    pose.Bend(neck, 10 * force, 0, 0);
                    break;
                default:
                    pose.Bend(spine, 8 * force, 0, 0);
                    pose.Bend(neck, -6 * force, 0, 0);
                    break;
            }
        }

        /// <summary>In the air he crosses a lane without the dodge clip, and there is room to lean.</summary>
        public bool Free => Top.Kind == Kind.Jump;

        /// <summary>
        /// How far the trail still slides past after the second hit. He runs on until the pat,
        /// then brakes. The score stopped at the hit.
        /// </summary>
        public float Braking(double sinceHit)
        {
            var before = (float)Math.Min(sinceHit, TagDelay) * (float)set.Speed;
            return sinceHit <= TagDelay ? before : before + motion.Travel(tag, (float)(sinceHit - TagDelay) * Fps);
        }
    }
}
