using System;
using System.Collections.Generic;

namespace OttieRun
{
    public enum Swipe { Left, Right, Up, Down }
    public enum Pose { Run, Jump, Slide }
    public enum EventKind { Dodge, Edge, Jump, Slide, Held, Dropped, Land, Hit, Clear, Chased, Safe, Tagged }

    /// <summary>Something the simulation decided, stamped with the tick it happened on.</summary>
    public readonly struct RunEvent : IEquatable<RunEvent>
    {
        public readonly int Tick, Lane, Row;
        public readonly EventKind Kind;
        public readonly Hazard Hazard;

        public RunEvent(int tick, EventKind kind, int lane, int row = -1, Hazard hazard = Hazard.None)
        {
            Tick = tick;
            Kind = kind;
            Lane = lane;
            Row = row;
            Hazard = hazard;
        }

        public bool Equals(RunEvent other) => ToString() == other.ToString();
        public override bool Equals(object other) => other is RunEvent e && Equals(e);
        public override int GetHashCode() => ToString().GetHashCode();

        public override string ToString() =>
            FormattableString.Invariant($"{Tick},{Kind},{Lane},{Row},{Hazard}");
    }

    /// <summary>
    /// Ottie's movement and collisions. It advances in fixed ticks of game time, so the
    /// drawn frame rate cannot change where he goes or what he touches.
    /// </summary>
    public sealed class RunSim
    {
        public const int Rate = 120;
        const double Dt = 1.0 / Rate;
        const double Tiny = 1e-9;

        readonly MoveSettings set;
        readonly double limit, kick;
        readonly int jumpTicks, slideTicks;
        double step;
        int poseTick, nextRow;
        bool spent;
        Swipe? held;
        // Where Ottie has just been, one entry a tick.
        (double x, double lift)[] path = new (double x, double lift)[128];

        public readonly Course Course;
        public List<RunEvent> Events { get; private set; } = new List<RunEvent>();

        public int Tick { get; private set; }
        public double X { get; private set; }
        public int TargetLane { get; private set; }
        public Pose Pose { get; private set; }
        public int Hits { get; private set; }
        public int LastHitTick { get; private set; } = -1;

        public RunSim(MoveSettings settings, Course course)
        {
            set = settings;
            Course = course;
            limit = set.LaneWidth / (set.CrossTime - set.CrossRamp) * Dt;
            kick = limit / Math.Max(1, Math.Round(set.CrossRamp * Rate));
            jumpTicks = Ticks(set.JumpTime);
            slideTicks = Ticks(set.SlideTime);
        }

        /// <summary>
        /// A copy that can be played on without changing this one. It starts with no events and keeps no
        /// past, because the checker makes millions of them.
        /// </summary>
        public RunSim Fork()
        {
            var copy = (RunSim)MemberwiseClone();
            copy.Events = new List<RunEvent>();
            copy.path = null;
            return copy;
        }

        /// <summary>Everything that decides what happens next, apart from the trail and the time.</summary>
        public (double x, double step, int lane, Pose pose, int tick, Swipe? held) State =>
            (X, step, TargetLane, Pose, Pose == Pose.Run ? 0 : poseTick, held);

        /// <summary>Where Ottie was a number of ticks ago, up to about a second.</summary>
        public (double x, double lift) Past(int ticks) =>
            path[Math.Max(0, Tick - Math.Min(ticks, path.Length - 1)) % path.Length];

        static int Ticks(double seconds) => (int)Math.Round(seconds * Rate);

        // A drawn frame can fall between two ticks. These take the leftover time in seconds.
        /// <summary>
        /// Seconds into the run. Ottie's distance and every boulder come from this one clock, so they
        /// always meet where the trail says.
        /// </summary>
        public double Clock(double ahead = 0) => Tick * Dt + ahead;
        public double Distance(double ahead = 0) => Course.Pace.Meters(Clock(ahead));
        /// <summary>Meters a second along the trail.</summary>
        public double Speed(double ahead = 0) => Course.Pace.Speed(Clock(ahead));
        public double DrawnX(double ahead) => X + step * ahead * Rate;
        public double SideSpeed => step * Rate;
        public double TargetX => TargetLane * set.LaneWidth;
        public double LaneWidth => set.LaneWidth;
        /// <summary>The first row he has not passed yet.</summary>
        public int NextRow => nextRow;

        /// <summary>Height of Ottie's lowest point.</summary>
        public double Lift(double ahead = 0)
        {
            if (Pose != Pose.Jump) return 0;
            var t = Math.Min(1, (poseTick + ahead * Rate) / jumpTicks);
            return 4 * set.JumpHeight * t * (1 - t);
        }

        /// <summary>0 when upright and 1 when fully down in the slide.</summary>
        public double Low(double ahead = 0)
        {
            if (Pose != Pose.Slide) return 0;
            var t = poseTick * Dt + ahead;
            var end = slideTicks * Dt;
            return Math.Max(0, Math.Min(1, Math.Min(t / set.SlideDrop, (end - t) / set.SlideRise)));
        }

        /// <summary>One recognized swipe. It takes effect on the next tick.</summary>
        public void Apply(Swipe swipe)
        {
            if (swipe == Swipe.Left || swipe == Swipe.Right)
            {
                var lane = TargetLane + (swipe == Swipe.Left ? -1 : 1);
                if (Math.Abs(lane) > 1)
                {
                    Note(EventKind.Edge);
                    return;
                }
                TargetLane = lane;
                Note(EventKind.Dodge);
            }
            else if (Pose == Pose.Run)
            {
                Begin(swipe);
            }
            else
            {
                // Wait for the ground. A newer jump or slide replaces the one waiting.
                if (held != null) Note(EventKind.Dropped);
                held = swipe;
                Note(EventKind.Held);
            }
        }

        public void Step()
        {
            Tick++;
            MoveSideways();
            if (Pose != Pose.Run && ++poseTick >= (Pose == Pose.Jump ? jumpTicks : slideTicks))
            {
                Pose = Pose.Run;
                Note(EventKind.Land);
                if (held is Swipe next)
                {
                    held = null;
                    Begin(next);
                }
            }
            if (path != null) path[Tick % path.Length] = (X, Lift());
            Touch();
        }

        void Begin(Swipe swipe)
        {
            Pose = swipe == Swipe.Up ? Pose.Jump : Pose.Slide;
            poseTick = 0;
            Note(swipe == Swipe.Up ? EventKind.Jump : EventKind.Slide);
        }

        /// <summary>Head for the target lane as fast as allowed, braking to stop exactly on it.</summary>
        void MoveSideways()
        {
            var left = TargetX - X;
            var d = Math.Abs(left);
            var want = 0.0;
            if (d > Tiny)
            {
                // Braking over n ticks from speed s covers n * s - kick * n * (n - 1) / 2.
                var n = Math.Max(1, (int)Math.Ceiling((Math.Sqrt(1 + 8 * d / kick) - 1) / 2 - 1e-6));
                want = Math.Sign(left) * Math.Min(limit, d / n + kick * (n - 1) / 2);
            }
            step = Math.Max(step - kick, Math.Min(step + kick, want));
            X += step;
            if (Math.Abs(TargetX - X) < Tiny && Math.Abs(step) <= kick + Tiny) X = TargetX;
        }

        /// <summary>The first solid touched uses up its whole row.</summary>
        void Touch()
        {
            var row = Course[nextRow];
            var (clock, distance) = (Clock(), Distance());
            var passed = true;
            for (var lane = -1; lane <= 1; lane++)
            {
                var size = set.Size(row[lane]);
                if (size == null) continue;
                var offset = distance - Course.Place(row, lane, clock);
                var reach = (size.SolidDepth + set.BodyDepth) / 2;
                if (offset < reach) passed = false;
                if (spent || Math.Abs(offset) >= reach) continue;
                if (!Overlaps(size, lane)) continue;
                spent = true;
                Hits++;
                LastHitTick = Tick;
                Events.Add(new RunEvent(Tick, EventKind.Hit, lane, nextRow, row[lane]));
            }
            if (!passed) return;
            if (!spent) Events.Add(new RunEvent(Tick, EventKind.Clear, TargetLane, nextRow));
            spent = false;
            nextRow++;
        }

        bool Overlaps(HazardSize size, int lane)
        {
            var bottom = Lift();
            var top = bottom + set.StandHeight + (set.SlideHeight - set.StandHeight) * Low();
            return Math.Abs(X - lane * set.LaneWidth) < (size.SolidWidth + set.BodyWidth) / 2
                && bottom < size.SolidTop && top > size.SolidBottom;
        }

        internal void Note(EventKind kind) => Events.Add(new RunEvent(Tick, kind, TargetLane));
    }
}
