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
        const float Loose = 0.08f;
        // His legs take this much longer into a slide. The faster the ground, the further a planted foot has to turn back.
        const float Sweep = 0.10f;
        // The most he is held off the ground so that a sole never touches down with a jerk.
        const float Cushion = 0.02f;
        // A second hit in the air or in a slide has him standing by the time the paw arrives.
        const double Fall = 0.3;
        // The dive leaves a run on this frame, and the way up ends on that one. Both are in the air.
        const float DiveFrom = 5;
        const int UpTo = 9;
        // Out of a jump he is in the air already, and out of a slide he is down already. The dive starts further on.
        const float InAir = 6, IsDown = 11;
        const float Dives = 0.1f;                           // Seconds to mix into it, and out of the slide
        const float Hurry = 0.15f;                          // The same when a jump or slide cuts into the way up
        const double Early = 0.1;
        const double TagSpeed = 8;                          // Meters a second as the tag clip starts to brake
        const float TagFade = 0.12f;

        enum Kind { Run, Dodge, Jump, Landing, Slide, Trip, Tag, Dive, Belly, Up }

        static readonly string[] LooseParts = { "Tail", "Arm", "Forearm", "Paw", "Finger", "Thumb" };
        static readonly string[] Legs = { "Thigh", "Shin", "Foot", "Toes" };

        sealed class Layer
        {
            public Kind Kind;
            public Clip Clip;
            public bool Mirror;
            public double Began;
            public float Fade;
            // The frame he was on at a moment. A run moves it on after each stride, so it never counts far.
            public double From, Since;
            public int Exit;        // The run frame it ends on
            public float Air;       // How much of a jump is behind him
            // Around the slide: the pose below it as it began, and the joints that then had the opposite sign in its own.
            public Quaternion[] Mine;
            public bool[] Turned;
        }

        readonly ActorMotion motion;
        readonly MoveSettings set;
        RunSim sim;                 // The run that Follow has seen last
        readonly Func<double, double> ground;
        readonly Clip idle, run, dodgeLeft, dodgeRight, jump, landing, slide, trip, tag, dive, belly, up;
        readonly List<Layer> layers = new List<Layer>();
        readonly ActorPose other, rest, start;
        readonly int[] tail, breathing;
        readonly int[] group;       // 0 for the body, 1 for the legs, 2 for the arms and tail
        readonly Quaternion[] turns;
        readonly Vector3[] shifts;
        readonly (int bone, Vector3 point)[] soles;
        int read, lane;
        bool busy;                  // In the air or sliding
        bool falls;                 // In the air, also while he is on his belly
        double hitAt = -9;
        float gap;                  // -1 or 1, the way he glances after a hit
        Hazard struck;
        double bumpAt;              // When he last ran into the side of a big log
        bool sideways;              // Whether that is what hit him
        double caughtAt = double.PositiveInfinity, tagAt = double.PositiveInfinity;
        TagSpot spot;
        Layer flying;               // The jump or fall that is still in the air
        float rise;                 // How high he is over the ground he left, as the simulation has it
        double left;                // Seconds until he lands, at the second hit

        public OttieMoves(ActorMotion motion, MoveSettings settings)
        {
            this.motion = motion;
            set = settings;
            ground = Ground;
            var info = motion.Info;
            idle = info.Clip("Idle");
            run = info.Clip("Run");
            dodgeLeft = info.Clip("Dodge left");
            dodgeRight = info.Clip("Dodge right");
            jump = info.Clip("Jump");
            landing = info.Clip("Landing");
            slide = info.Clip("Slide");
            trip = info.Clip("Trip");
            tag = info.Clip("Tag");
            (dive, belly, up) = (info.Clip("Belly dive"), info.Clip("Belly"), info.Clip("Belly up"));
            other = new ActorPose(info);
            rest = new ActorPose(info);
            start = new ActorPose(info);
            tail = Enumerable.Range(0, info.bones.Length).Where(i => info.bones[i].Contains("Tail")).ToArray();
            breathing = new[] { "DEF-Spine", "DEF-Chest" }.Select(info.Bone).Concat(tail).ToArray();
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
        /// <summary>The frame of his stride at a moment that Follow has seen, or -1 when he does anything but run.</summary>
        public float Step(double time) => Top.Kind == Kind.Run ? Frame(Top, time) : -1;
        /// <summary>Whether he is on his belly.</summary>
        public bool Lies { get; private set; }
        /// <summary>Where he comes to rest after the second hit, and on which side Luna stands.</summary>
        public TagSpot Spot => spot;

        public void Begin()
        {
            caughtAt = double.PositiveInfinity;
            layers.Clear();
            layers.Add(new Layer { Kind = Kind.Run, Clip = run });
            read = lane = 0;
            busy = falls = Lies = false;
            hitAt = bumpAt = -9;
            sideways = false;
            tagAt = double.PositiveInfinity;
            (flying, rise, left, spot) = (null, 0, 0, default);
        }

        /// <summary>Take in everything that has happened up to this moment.</summary>
        public void Follow(RunSim sim, double time)
        {
            this.sim = sim;
            for (; read < sim.Events.Count; read++)
            {
                var e = sim.Events[read];
                Settle(e.Tick * Tick);
                Use(e, sim);
            }
            Settle(time);
            if (time > caughtAt) return;
            var ahead = time - sim.Tick * Tick;
            rise = (float)(sim.Lift(ahead) - sim.Floor(ahead));
            if (flying != null) flying.Air = (float)sim.Air(ahead);
        }

        void Use(RunEvent e, RunSim sim)
        {
            var at = e.Tick * Tick;
            switch (e.Kind)
            {
                case EventKind.Dodge:
                    var clip = e.Lane < lane ? dodgeLeft : dodgeRight;
                    lane = e.Lane;
                    if (busy || Lies || Top.Kind == Kind.Up) break;
                    Push(Kind.Dodge, clip, false, at, DodgeFrom, 0.14f, clip == dodgeLeft ? 18 : 6);
                    break;
                case EventKind.Bump:
                    // The side of a log sends him back to the lane he came from.
                    (lane, bumpAt) = (e.Lane, at);
                    break;
                case EventKind.Jump:
                    busy = falls = true;
                    // Either foot can push off. The nearer one keeps the legs from crossing.
                    Push(Kind.Jump, jump, Nearer(at, TakeOff), at, TakeOff, Top.Kind == Kind.Up ? Hurry : 0.08f, 0);
                    flying = Top;
                    break;
                case EventKind.Fall:
                    falls = true;
                    if (!Lies) Drop(at);
                    break;
                case EventKind.Climb:
                    // His toes catch on the blunt end and it throws him up onto the top. On his belly the water lifts him.
                    (busy, falls, flying) = (false, false, null);
                    if (Lies) break;
                    Push(Kind.Trip, trip, Nearer(at, Snag), at, Snag, 0.1f, 0);
                    break;
                case EventKind.Slide:
                    busy = true;
                    Push(Kind.Slide, slide, Nearer(at, SlideFrom), at, SlideFrom, Top.Kind == Kind.Up ? Hurry : 0.08f, 0);
                    break;
                case EventKind.Belly:
                    // A slide under a branch goes over into this one and has no end of its own. Out of a jump he comes
                    // down on his belly.
                    (busy, Lies) = (false, true);
                    Push(Kind.Dive, dive, Nearer(at, DiveFrom), at, Top.Kind == Kind.Slide ? IsDown : Top.Kind == Kind.Jump ? InAir : 0, Dives, 0);
                    break;
                case EventKind.BellyOver:
                    Lies = false;
                    if (falls) Drop(at);
                    else Push(Kind.Up, up, Top.Mirror, at, 0, Dives, UpTo);
                    break;
                case EventKind.Land:
                    busy = falls = false;
                    if (flying != null) flying.Air = 1;
                    flying = null;
                    if (Top.Kind == Kind.Jump) Push(Kind.Landing, landing, Top.Mirror, at, 0, 0.03f, 0);
                    break;
                case EventKind.Hit:
                    hitAt = at;
                    struck = e.Hazard;
                    sideways = bumpAt == at;
                    gap = Gap(sim, e);
                    if (!busy && !(Top.Kind == Kind.Trip && Top.Began == at)) Push(Kind.Trip, trip, Nearer(at, Snag), at, Snag, 0.1f, 0);
                    break;
                case EventKind.Tagged:
                    caughtAt = at;
                    tagAt = at + TagDelay;
                    if (flying != null) flying.Air = (float)sim.Air();
                    left = Math.Min(sim.AirLeft, Fall);
                    spot = TagSpot.Find(sim, set, Braking(10));
                    break;
            }
        }

        /// <summary>He is in the air without a jump. It looks like the second half of one.</summary>
        void Drop(double at)
        {
            busy = true;
            Push(Kind.Jump, jump, Nearer(at, TakeOff), at, TakeOff + Airborne / 2, 0.12f, 0);
            flying = Top;
            flying.Air = 0.5f;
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

        void Push(Kind kind, Clip clip, bool mirror, double at, float from, float fade, int exit)
        {
            var layer = new Layer
            {
                Kind = kind, Clip = clip, Mirror = mirror, Began = at, Since = at, From = from, Fade = fade,
                Exit = (exit + (mirror ? Stride / 2 : 0)) % Stride,
            };
            if (fade > 0 && (OnBelly(layer) || layers.Any(OnBelly))) Hold(layer);
            layers.Add(layer);
        }

        static bool OnBelly(Layer layer) => layer.Kind is Kind.Dive or Kind.Belly or Kind.Up;

        /// <summary>Start whatever follows each clip that has ended by now.</summary>
        void Settle(double time)
        {
            if (time >= tagAt - Early && Top.Kind != Kind.Tag)
            {
                // His clip was made for a pat on the right shoulder. The mirror takes it on the left.
                // He is almost in it at the pat, so her paw meets his shoulder where it did in Blender.
                Push(Kind.Tag, tag, spot.Side < 0, tagAt - Early, -(float)Early * Fps, TagFade, 0);
            }
            while (Top.Kind is not (Kind.Run or Kind.Tag or Kind.Belly) && End(Top) <= time)
            {
                var done = Top;
                if (done.Kind == Kind.Jump)
                    Push(Kind.Landing, landing, done.Mirror, End(done), 0, 0.03f, 0);
                else if (done.Kind == Kind.Dive)
                    // The same layer goes on, because it may still be fading in.
                    (done.Kind, done.Clip, done.From, done.Since) = (Kind.Belly, belly, 0, End(done));
                else
                    Push(Kind.Run, run, false, End(done), done.Exit, done.Mirror ? 0.1f : 0, 0);
            }
            if (Top.Kind == Kind.Run)
                for (double end; (end = motion.Ends(run, Top.From, Top.Since, ground)) <= time;) (Top.From, Top.Since) = (0, end);
            var whole = layers.Count - 1;
            while (whole > 0 && time - layers[whole].Began < (layers[whole].Fade > 0 ? layers[whole].Fade + Loose : 0)) whole--;
            if (whole > 0) layers.RemoveRange(0, whole);
        }

        double End(Layer layer) => layer.Kind switch
        {
            // The simulation says when he lands. After the second hit it has stopped.
            Kind.Jump => layer != flying ? layer.Began : caughtAt + left,
            Kind.Dive or Kind.Up => layer.Since + (layer.Clip.frames - layer.From) / Fps,
            Kind.Slide => motion.Ends(layer.Clip, SlideEnd, layer.Began + Up(layer, set.SlideTime), ground),
            _ => motion.Ends(layer.Clip, layer.From, layer.Since, ground),
        };

        /// <summary>When his feet are back under him after a slide, counted from its start.</summary>
        double Up(Layer layer, double planned) => Math.Min(planned, Math.Max(0, caughtAt - layer.Began) + Fall);

        /// <summary>After the second hit, the rest of a slide is hurried along.</summary>
        float Hurried(Layer layer, double time, double planned)
        {
            var t = time - layer.Began;
            double hit = caughtAt - layer.Began, up = Up(layer, planned);
            if (up >= planned || t <= hit) return (float)t;
            return (float)(hit + (planned - hit) * Math.Min(1, (t - hit) / (up - hit)));
        }

        /// <summary>The frame of the clip that belongs to this moment.</summary>
        float Frame(Layer layer, double time)
        {
            switch (layer.Kind)
            {
                case Kind.Jump:
                    // The clip is in the air for exactly as long as the simulation says.
                    var landed = time <= caughtAt || layer != flying ? 0 : Mathf.Clamp01((float)((time - caughtAt) / left));
                    return TakeOff + Airborne * Mathf.Lerp(layer.Air, 1, landed);
                case Kind.Slide:
                    var stands = layer.Began + Up(layer, set.SlideTime);
                    if (time >= stands) return (float)motion.Run(layer.Clip, SlideEnd, stands, time, ground);
                    var t = Hurried(layer, time, set.SlideTime);
                    float down = (float)set.SlideDrop, up = (float)(set.SlideTime - set.SlideRise), end = (float)set.SlideTime;
                    if (t < down) return Mathf.Lerp(SlideFrom, SlideDown, t / down);
                    if (t < up) return Mathf.Lerp(SlideDown, SlideUp, (t - down) / (up - down));
                    return Mathf.Lerp(SlideUp, SlideEnd, (t - up) / (end - up));
                case Kind.Belly:
                    // It can go on for longer than a float would count well.
                    return (float)((time - layer.Since) * Fps % layer.Clip.frames);
                case Kind.Dive:
                case Kind.Up:
                case Kind.Tag:
                    return (float)(layer.From + (time - layer.Since) * Fps);
                default:
                    return (float)motion.Run(layer.Clip, layer.From, layer.Since, time, ground);
            }
        }

        /// <summary>Whether the mirrored clip starts closer to the step he is on.</summary>
        bool Nearer(double at, float entry)
        {
            var top = Top;
            if (top.Kind is Kind.Jump or Kind.Dive or Kind.Belly) return top.Mirror;
            var now = top.Kind == Kind.Run ? Frame(top, at) : top.Exit - (top.Clip.frames - Frame(top, at));
            var off = Mathf.Abs(Mathf.DeltaAngle(now * 360 / Stride, entry * 360 / Stride));
            return off > 90;
        }

        /// <summary>His pose at this moment. The height above the ground is in the root.</summary>
        public void Pose(double time, ActorPose pose)
        {
            float low = 0, height = 0, airborne = 0;
            for (var i = 0; i < layers.Count; i++)
            {
                var layer = layers[i];
                var frame = Frame(layer, time);
                var share = i == 0 ? 1 : Share(layer, time, layer.Fade);
                motion.Sample(layer.Clip, frame, layer.Mirror, i == 0 ? pose : other);
                if (i > 0) Mix(pose, layer, time, share);
                var under = ActorMotion.Between(motion.Info.low, layer.Clip, frame);
                low = Mathf.Lerp(low, under, share);
                // The clip already rises. Only the difference to the simulated height is added, so
                // his lowest point is where the collisions say it is, also while clips are mixed.
                // A jump out of a fall takes over from a clip that was already in the air.
                airborne = Mathf.Lerp(airborne, layer.Kind == Kind.Jump ? 1 : 0, share);
                if (layer.Kind == Kind.Jump) height = (layer == flying ? Rise(time) : 0) - low * airborne;
                else height = Mathf.Lerp(height, layer.Kind is Kind.Dive or Kind.Belly ? Over(Rise(time), under) : 0, share);
            }
            pose.Root = new Vector3(0, 0, height);
            if (layers.Count > 1) Ground(time, pose);
            Flinch(time, pose);
            if (time > caughtAt) Clear(time, pose);
            if (Top.Kind == Kind.Tag) Breathe(time - tagAt - Top.Clip.frames / Fps, pose);
        }

        void Mix(ActorPose pose, Layer layer, double time, float share)
        {
            ReadOnlySpan<float> shares = stackalloc float[]
            {
                share, Share(layer, time, layer.Fade + (layer.Kind == Kind.Slide ? Sweep : 0)), Share(layer, time, layer.Fade + Loose),
            };
            if (layer.Mine == null) pose.Mix(other, share, group, shares);
            else pose.Mix(other, share, group, shares, layer.Mine, layer.Turned);
        }

        /// <summary>
        /// In the slide his arms lie past his ears, more than half a turn from where they swing in a run. What he does as
        /// it begins says which way around they go, for the whole mix.
        /// </summary>
        void Hold(Layer layer)
        {
            for (var i = 0; i < layers.Count; i++)
            {
                motion.Sample(layers[i].Clip, Frame(layers[i], layer.Began), layers[i].Mirror, i == 0 ? start : other);
                if (i > 0) Mix(start, layers[i], layer.Began, Share(layers[i], layer.Began, layers[i].Fade));
            }
            motion.Sample(layer.Clip, (float)layer.From, layer.Mirror, other);
            layer.Mine = (Quaternion[])start.Turn.Clone();
            layer.Turned = other.Turn.Select((turn, i) => Quaternion.Dot(turn, start.Turn[i]) < 0).ToArray();
        }

        /// <summary>
        /// What is left of a jump when he dives out of it. The dive has a leap of its own, and he is as high as the
        /// higher of the two.
        /// </summary>
        static float Over(float rise, float leap)
        {
            if (leap <= 0) return rise;
            var more = rise - leap;
            return (more + Mathf.Sqrt(more * more + leap * leap / 4)) / 2;
        }

        static float Share(Layer layer, double time, float fade) =>
            layer.Fade > 0 ? Mathf.SmoothStep(0, 1, (float)(time - layer.Began) / fade) : 1;

        /// <summary>Two steps mixed halfway can reach lower than either. Lift him until the soles are level.</summary>
        void Ground(double time, ActorPose pose)
        {
            // In a slide his feet swing forward under him while he drops. His knees fold to let them
            // through. Lifting all of him instead would make him hop.
            if (Top.Kind == Kind.Slide)
                foreach (var toes in motion.Info.feet) Tuck(pose, toes);
            motion.Carry(pose, turns, shifts);
            var lowest = 9f;
            foreach (var (bone, point) in soles) lowest = Mathf.Min(lowest, (turns[bone] * point + shifts[bone]).z + pose.Root.z);
            var part = Mathf.Clamp01((float)(time - Top.Began) / (Top.Fade + Loose));
            var soft = Cushion * 4 * part * (1 - part);
            pose.Root.z += (-lowest + Mathf.Sqrt(lowest * lowest + soft * soft)) / 2;
        }

        /// <summary>Bend one knee until that foot is clear of the ground.</summary>
        void Tuck(ActorPose pose, int toes)
        {
            int foot = motion.Info.parents[toes], shin = motion.Info.parents[foot], thigh = motion.Info.parents[shin];
            var (a, b, c) = (pose.Turn[thigh], pose.Turn[shin], pose.Turn[foot]);
            if (Low(0) >= 0) return;
            float less = 0, more = 80;
            for (var i = 0; i < 10; i++)
            {
                var half = (less + more) / 2;
                if (Low(half) < 0) less = half;
                else more = half;
            }
            Low(more);

            float Low(float bend)
            {
                (pose.Turn[thigh], pose.Turn[shin], pose.Turn[foot]) = (a, b, c);
                pose.Bend(thigh, -bend, 0, 0);
                pose.Bend(shin, 2 * bend, 0, 0);
                pose.Bend(foot, -bend, 0, 0);
                motion.Carry(pose, turns, shifts);
                var low = 9f;
                foreach (var (bone, point) in soles)
                    if (bone == toes || bone == foot) low = Mathf.Min(low, (turns[bone] * point + shifts[bone]).z + pose.Root.z);
                return low;
            }
        }

        /// <summary>Her last bounds bring her head past his tail, so from the hit it moves to where the tag wants it.</summary>
        void Clear(double time, ActorPose pose)
        {
            motion.Sample(tag, (float)Math.Max(0, time - tagAt) * Fps, spot.Side < 0, other);
            var share = Mathf.SmoothStep(0, 1, (float)(time - caughtAt) / 0.2f);
            foreach (var bone in tail)
            {
                pose.Turn[bone] = Quaternion.Slerp(pose.Turn[bone], other.Turn[bone], share);
                pose.Shift[bone] = Vector3.Lerp(pose.Shift[bone], other.Shift[bone], share);
            }
        }

        /// <summary>He holds the last pose of the tag for as long as the result is up, so he breathes and blinks in it.</summary>
        void Breathe(double held, ActorPose pose)
        {
            if (held <= 0) return;
            var share = Mathf.SmoothStep(0, 1, (float)held / 0.8f);
            motion.Sample(idle, 0, false, rest);
            motion.Sample(idle, (float)held * Fps, false, other);
            foreach (var bone in breathing)
                pose.Turn[bone] = Quaternion.Slerp(Quaternion.identity, other.Turn[bone] * Quaternion.Inverse(rest.Turn[bone]), share) * pose.Turn[bone];
            for (var i = 0; i < pose.Shapes.Length; i++)
                pose.Shapes[i] = Mathf.Clamp01(pose.Shapes[i] + share * Mathf.Max(0, other.Shapes[i] - rest.Shapes[i]));
        }

        /// <summary>How high he is over the ground he left. After the second hit he comes out of the air by the time the clip lands.</summary>
        float Rise(double time)
        {
            if (time <= caughtAt) return rise;
            var since = Mathf.Clamp01((float)((time - caughtAt) / left));
            return rise * (1 - since * since);
        }

        /// <summary>
        /// What the stumble alone cannot say. He glances off a trunk or a boulder toward the gap, ducks under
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
            if (sideways)
            {
                // The side of a log throws him back the way he came, whichever end it has.
                pose.Bend(spine, 0, -14 * gap * force, -6 * gap * force);
                pose.Bend(chest, 0, -10 * gap * force, -6 * gap * force);
                pose.Bend(neck, 0, 12 * gap * force, 0);
                return;
            }
            switch (struck)
            {
                case Hazard.Trunk:
                case Hazard.Boulder:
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

        /// <summary>In the air, on his belly and on the way up he crosses a lane without the dodge clip, and there is room to lean.</summary>
        public bool Free => Top.Kind is Kind.Jump or Kind.Dive or Kind.Belly or Kind.Up;

        /// <summary>
        /// How far the trail still slides past after the second hit. He runs on until the pat,
        /// easing to the speed the clip brakes from. The score stopped at the hit.
        /// </summary>
        public float Braking(double sinceHit)
        {
            var speed = AtHit;
            var part = Math.Min(1, sinceHit / TagDelay);
            // The sum of the easing in Ground.
            var before = TagDelay * (speed * part + (TagSpeed - speed) * part * part * part * (1 - part / 2));
            return (float)before + (sinceHit <= TagDelay ? 0 : motion.Travel(tag, (float)(sinceHit - TagDelay) * Fps));
        }

        double AtHit => Speed(double.IsPositiveInfinity(caughtAt) ? 0 : caughtAt);

        /// <summary>How fast he runs at a moment of RunSim.PlayTime. In a slide on his belly the trail goes by faster than its pace.</summary>
        double Speed(double time) => sim.Speed(time - sim.PlayTime());

        /// <summary>Meters a second that the trail passes under him at this moment, up to the pat.</summary>
        double Ground(double time)
        {
            if (time <= caughtAt) return Speed(time);
            var part = Math.Min(1, (time - caughtAt) / TagDelay);
            return AtHit + (TagSpeed - AtHit) * part * part * (3 - 2 * part);
        }
    }
}
