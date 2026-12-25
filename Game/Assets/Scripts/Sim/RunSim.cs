using System;
using System.Collections.Generic;

namespace OttieRun
{
    public enum Swipe { Left, Right, Up, Down }
    /// <summary>In a jump or a fall he is in Jump. Climb is the scramble up the blunt end of a big log.</summary>
    public enum Pose { Run, Jump, Slide, Climb }
    public enum EventKind { Dodge, Edge, Jump, Slide, Held, Dropped, Land, Hit, Clear, Chased, Safe, Tagged, Fall, Climb, Bump, Fooled, Belly, Knock, BellyOver }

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
        // A ramp never rises more than this in one tick, and a landing may end this far under the ground.
        const double Snap = 0.06;
        // Ticks it takes to get level with something he stepped onto.
        const int LevelTicks = 10;
        // A big log that let him on keeps him while its top is at most this far above him.
        const double StillOn = 0.40;

        readonly MoveSettings set;
        readonly double limit, kick;
        readonly int jumpTicks, slideTicks, lateTicks;
        double step;
        int poseTick, nextRow;
        bool spent;
        // The lanes of the next row that he has knocked something out of, a bit each.
        int knocked;
        Swipe? held;
        // His lowest point, the height of what is under him, and the height his jump is measured from.
        double height, ground, from;
        bool falling;
        // How much faster than usual he comes down, from which tick on and how far along the jump that was.
        double quick = 1, quickAt;
        int quickFrom = int.MaxValue;
        // How far he still has to come up after a step, and for how many ticks.
        double below;
        int level;
        double phase;
        // The blunt end he is scrambling up, from which height and for how long.
        int climbs, climbTicks;
        double climbFrom;
        // The first big log that is not behind him, the one that let him on, which ones from the first on have
        // had their hit, a bit each, and whether the last hit was on one.
        int nextLog, on = -1, spentLogs;
        bool hitLog;
        // Ticks that the trail clock is ahead of the play time after all slides on his belly before the last one, the last
        // one, and the tick it began on.
        int lead, bellyFrom;
        Belly belly;
        // Where Ottie has just been, one entry a tick.
        (double x, double lift, double floor)[] path = new (double x, double lift, double floor)[128];

        public Course Course { get; private set; }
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
            lateTicks = Math.Max(1, Ticks(set.BigLog.Late));
        }

        /// <summary>
        /// A copy that can be played on without changing this one. It starts with no events and keeps no
        /// past, because the checker makes millions of them. It can go on along another course, if that is the
        /// same up to here.
        /// </summary>
        public RunSim Fork(Course course = null)
        {
            var copy = (RunSim)MemberwiseClone();
            if (course != null) copy.Course = course;
            copy.Events = new List<RunEvent>();
            copy.path = null;
            return copy;
        }

        /// <summary>Everything that decides what happens next, apart from the trail and the time.</summary>
        public (double x, double step, int lane, Pose pose, int tick, Swipe? held, (double, double, double, int, int, int, int, double, double) height) State =>
            (X, step, TargetLane, Pose, Pose == Pose.Run ? 0 : poseTick, held, Course.LogCount == 0 ? default
                : (Math.Round(height, 6), Pose == Pose.Jump ? Math.Round(from, 6) : Pose == Pose.Climb ? Math.Round(climbFrom, 6) : 0,
                    level > 0 ? Math.Round(below, 6) : 0, level * 2 + (falling && Pose == Pose.Jump ? 1 : 0),
                    on, spentLogs, Recent ? LastHitTick * 2 + (hitLog ? 1 : 0) : -1,
                    Pose == Pose.Jump ? Math.Round(quick, 6) : 1, Pose == Pose.Jump && quick > 1 ? Math.Round(Passed(poseTick), 6) : 0));

        /// <summary>Whether the row he is at has had its hit. In the middle of a row this counts as well.</summary>
        internal bool Spent => spent;

        /// <summary>Whether another hit would still be part of the same mistake.</summary>
        bool Recent => LastHitTick >= 0 && Tick - LastHitTick <= set.BigLog.OneMistake * Rate;

        /// <summary>Where Ottie was a number of ticks ago, up to about a second.</summary>
        public (double x, double lift, double floor) Past(int ticks) =>
            path[Math.Max(0, Tick - Math.Min(ticks, path.Length - 1)) % path.Length];

        static int Ticks(double seconds) => (int)Math.Round(seconds * Rate);

        // A drawn frame can fall between two ticks. These take the leftover time in seconds.

        // There are two clocks. Ask yourself whether something belongs to a place on the trail or to the player's time.
        //
        // TrailClock says where things are. Course.Pace turns it into meters, and back:
        //   - Ottie's distance, his speed, the score and how hard the run is
        //   - boulders, when a row or a pickup is reached, how close a boulder sounds and how loud the light drums are
        //   - the pilot, which plans by rows
        // PlayTime says how long something lasts. It is the ticks, so a pause stops it and nothing else does:
        //   - jumps, slides, lane changes, scrambles and every pose
        //   - how long Luna stays close and how long fireflies stay, berries in flight, sparks and flashes
        //   - swipes and touches, and everything in the run log
        // Luna needs both. She runs over a place on the trail, and does what Ottie did there some ticks ago. PlayTimeAt
        // goes from one clock to the other. The checker and the hidden runs behind the berries never slide on their
        // belly, so for them both clocks show the same.

        /// <summary>
        /// Seconds of trail behind him, at the pace of the course. Ottie's distance and every boulder come from
        /// this one clock, so they always meet where the trail says.
        /// </summary>
        public double TrailClock(double ahead = 0) => belly == null ? Tick * Dt + ahead
            : Tick - bellyFrom >= belly.Fast ? (Tick + lead + belly.Gain) * Dt + ahead
            : (Tick + lead + belly.Gained(Tick - bellyFrom + ahead * Rate)) * Dt + ahead;
        /// <summary>Seconds he has been running. For everything that lasts a set time.</summary>
        public double PlayTime(double ahead = 0) => Tick * Dt + ahead;
        /// <summary>The play time at which the trail clock shows this.</summary>
        public double PlayTimeAt(double trailClock) => belly == null ? trailClock
            : (bellyFrom + belly.After(trailClock * Rate - bellyFrom - lead)) * Dt;

        public double Distance(double ahead = 0) => Course.Pace.Meters(TrailClock(ahead));
        /// <summary>Meters a second along the trail.</summary>
        public double Speed(double ahead = 0) => Course.Pace.Speed(TrailClock(ahead)) * (belly == null ? 1 : belly.Rate(Tick - bellyFrom + ahead * Rate));

        /// <summary>Whether he slides on his belly. Nothing can hurt him.</summary>
        public bool OnBelly => belly != null && Tick - bellyFrom < belly.Ticks;
        /// <summary>Seconds until that is over, or 0.</summary>
        public double BellyLeft(double ahead = 0) => OnBelly ? Math.Max(0, (bellyFrom + belly.Ticks - Tick) * Dt - ahead) : 0;
        /// <summary>The last slide on his belly, or null, and the tick it began on.</summary>
        public Belly Belly => belly;
        public int BellySince => bellyFrom;
        public double DrawnX(double ahead) => X + step * ahead * Rate;
        public double SideSpeed => step * Rate;
        public double TargetX => TargetLane * set.LaneWidth;
        public double LaneWidth => set.LaneWidth;
        /// <summary>The first row he has not passed yet.</summary>
        public int NextRow => nextRow;

        /// <summary>Height of Ottie's lowest point.</summary>
        public double Lift(double ahead = 0)
        {
            if (ahead == 0) return height;
            var under = Under(DrawnX(ahead), Distance(ahead));
            var rise = under - ground is > 0 and <= Snap ? under - ground : 0;
            switch (Pose)
            {
                case Pose.Jump:
                    var air = from + rise + Arc(poseTick + ahead * Rate) - Short(ahead * Rate);
                    return under - air is > 0 and <= Snap || quick > 1 && air < under && Math.Abs(under - ground) <= Snap ? under : Math.Max(0, air);
                case Pose.Climb:
                    return Climbed(poseTick + ahead * Rate);
                default:
                    return ground + rise - Short(ahead * Rate);
            }
        }

        /// <summary>How far he is still under where he should be after stepping onto something.</summary>
        double Short(double ticks = 0)
        {
            var t = Math.Max(0, level - ticks) / LevelTicks;
            return level == 0 ? 0 : below * t * t * (3 - 2 * t);
        }

        /// <summary>
        /// The ground he moves over. It follows ramps, scrambles and falls, and leaves out how high he is in a jump.
        /// </summary>
        public double Floor(double ahead = 0)
        {
            var lift = Lift(ahead);
            return Pose == Pose.Jump && !falling ? Math.Min(from, lift) : lift;
        }

        /// <summary>
        /// How far along he is in the air, from 0 at take-off to 1 on the ground. A fall starts at a half. It
        /// slows down when there is further to go than after a jump on the trail.
        /// </summary>
        public double Air(double ahead = 0) => Pose != Pose.Jump ? 1 : Math.Min(1, phase + ahead * Rate * (1 - phase) / Left());

        /// <summary>Seconds until he lands if the ground stays as it is. A jump off a log can end about 0.1 seconds sooner.</summary>
        public double AirLeft => Pose == Pose.Jump ? Left() / Rate : 0;

        /// <summary>Where the blunt end stands that he is scrambling up right now, or null.</summary>
        public double? Scrambles => Pose == Pose.Climb ? Course.Log(climbs).Start : (double?)null;

        /// <summary>Ticks until the move he is in ends.</summary>
        double Remains => Pose switch
        {
            Pose.Climb => climbTicks - poseTick,
            Pose.Slide => slideTicks - poseTick,
            _ => Left(),
        };

        /// <summary>Ticks until he lands if the ground stays as it is.</summary>
        double Left()
        {
            var drop = from - Under(TargetX, Distance());
            var t = drop <= -set.JumpHeight ? 0.5 : (1 + Math.Sqrt(1 + drop / set.JumpHeight)) / 2;
            return Math.Max(1, (t * jumpTicks - Passed(poseTick)) / quick);
        }

        /// <summary>How far along a jump he is, in ticks of a jump on the trail.</summary>
        double Passed(double ticks) => ticks <= quickFrom ? ticks : quickAt + (ticks - quickFrom) * quick;

        /// <summary>Come down in this many ticks at most.</summary>
        void Hurry(double within)
        {
            var usual = Left();
            if (usual <= within) return;
            (quickAt, quickFrom) = (Passed(poseTick), poseTick);
            quick *= usual / within;
        }

        /// <summary>Height of a jump this many ticks in. It goes on below 0 where the ground is lower than at take-off.</summary>
        double Arc(double ticks)
        {
            var t = Passed(ticks) / jumpTicks;
            return 4 * set.JumpHeight * t * (1 - t);
        }

        double Climbed(double ticks)
        {
            var log = Course.Log(climbs);
            var t = Math.Min(1, ticks / climbTicks);
            return climbFrom + (log.Top(set.BigLog, Math.Max(Distance(), log.Start)) - climbFrom) * t * t * (3 - 2 * t);
        }

        double Under(double x, double distance) => Course.LogCount == 0 ? 0 : Course.Ground(set, x, distance, nextLog);

        /// <summary>0 when upright and 1 when fully down in the slide.</summary>
        public double Low(double ahead = 0)
        {
            // For the rules he is up again at once when the slide ends, long before the next row.
            if (OnBelly) return Math.Min(1, ((Tick - bellyFrom) * Dt + ahead) / set.SlideDrop);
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
            else if (OnBelly)
            {
                // There is nothing to jump or duck. It does not wait for the end either. The next row is so far off then
                // that a jump right away would come too early, and he would land in front of it.
                Note(EventKind.Dropped);
            }
            else if (Pose == Pose.Run || falling && Pose == Pose.Jump && swipe == Swipe.Up)
            {
                // Off a big log he can jump from the air. It takes the place of a slide that waits.
                if (held != null) Note(EventKind.Dropped);
                held = null;
                Begin(swipe);
            }
            else
            {
                // Too early to be meant for what comes after this move. Off a big log it works at once, below. When one
                // waits already and he bumps into a log, there is more time left again, and the newer one still counts.
                if (held == null && !(falling && Pose == Pose.Jump) && Remains > Course.SwipeAhead * Rate + Tiny)
                {
                    Note(EventKind.Dropped);
                    return;
                }
                // Wait for the ground. A newer jump or slide replaces the one waiting.
                if (held != null) Note(EventKind.Dropped);
                held = swipe;
                Note(EventKind.Held);
                // Off a big log he drops straight into the slide.
                if (falling && Pose == Pose.Jump) Hurry(lateTicks);
            }
        }

        public void Step()
        {
            Tick++;
            MoveSideways();
            MeetLogs();
            MoveUp();
            if (path != null) path[Tick % path.Length] = (X, height, Floor());
            Touch();
            if (belly != null && Tick - bellyFrom == belly.Ticks) Note(EventKind.BellyOver);
        }

        /// <summary>He got a dewdrop. A jump or fall goes on to the ground, and everything else gives way to the slide.</summary>
        public void Dive(double least, double faster)
        {
            if (OnBelly) return;
            if (belly != null) lead += belly.Gain;
            // Counted from here on the clock shows whole ticks again.
            belly = Belly.Plan(Course, set, Tick + lead, nextRow, least, faster);
            bellyFrom = Tick;
            if (held != null) Note(EventKind.Dropped);
            held = null;
            if (Pose == Pose.Slide) (Pose, poseTick) = (Pose.Run, 0);
            Note(EventKind.Belly);
        }

        void Begin(Swipe swipe)
        {
            Pose = swipe == Swipe.Up ? Pose.Jump : Pose.Slide;
            poseTick = 0;
            // A swipe in the middle of a step still gives a whole jump.
            (from, falling, phase, quick, quickFrom) = (height + Short(), false, 0, 1, int.MaxValue);
            Note(swipe == Swipe.Up ? EventKind.Jump : EventKind.Slide);
        }

        /// <summary>Follow the ground, a jump, a fall or a scramble for one tick.</summary>
        void MoveUp()
        {
            var before = ground;
            ground = Under(X, Distance());
            switch (Pose)
            {
                case Pose.Climb:
                    height = Climbed(++poseTick);
                    var log = Course.Log(climbs);
                    var over = ground >= height - Snap;
                    // One that began high up is over before the top is under his feet. He waits for it.
                    if (!over && (Math.Abs(X - log.Lane * set.LaneWidth) >= Beside || poseTick >= climbTicks && Distance() > log.Start)) Fall();
                    else if (over && poseTick >= climbTicks) Land();
                    return;
                case Pose.Jump:
                    poseTick++;
                    // A ramp under him carries the whole jump up with it.
                    if (ground - before is > 0 and <= Snap) from += ground - before;
                    if (path != null) phase += (1 - phase) / (Left() + 1);
                    if (level > 0) level--;
                    var up = from + Arc(poseTick);
                    if (poseTick * 2 < jumpTicks)
                    {
                        // On the way up something can come under him from the side that he still has to step onto.
                        if (up < ground)
                        {
                            Rise(ground - up);
                            from += ground - up;
                            up = ground;
                        }
                        height = up - Short();
                        return;
                    }
                    height = up - Short();
                    if (up <= ground + Tiny)
                    {
                        // A quick drop goes a long way in one tick. It still ends on the ground.
                        if (quick > 1 && Math.Abs(ground - before) <= Snap) height = Math.Max(height, ground);
                        Land();
                    }
                    else if (!falling && quick == 1 && ground < from - Snap) Hurry(Math.Max(0, jumpTicks - poseTick) + lateTicks);
                    return;
            }
            if (ground < height - Snap)
            {
                Fall();
                return;
            }
            Level();
            if (Pose == Pose.Slide && ++poseTick >= slideTicks) Land();
        }

        /// <summary>Stand on the ground, or come up to it after a step.</summary>
        void Level()
        {
            if (ground - height > Snap && level == 0) Rise(ground - height);
            if (level > 0) level--;
            height = Math.Max(ground - Short(), Math.Min(height, ground));
        }

        void Rise(double up) => (below, level) = (Short() + up, LevelTicks);

        /// <summary>The ground is gone. This is a jump from its highest point on.</summary>
        void Fall()
        {
            Pose = Pose.Jump;
            poseTick = jumpTicks / 2;
            (quick, quickFrom) = (1, int.MaxValue);
            (from, falling, phase) = (height - Arc(poseTick), true, 0.5);
            level = 0;
            Note(EventKind.Fall);
        }

        void Land()
        {
            Pose = Pose.Run;
            // Still beside the top after a scramble, he falls on the next tick.
            if (ground >= height - Snap) Level();
            Note(EventKind.Land);
            if (held is Swipe next)
            {
                held = null;
                Begin(next);
            }
        }

        /// <summary>From the middle of a big log to the middle of an Ottie who touches its side.</summary>
        double Beside => (set.BigLog.SolidWidth + set.BodyWidth) / 2;

        /// <summary>The blunt end and the sides of the big logs around him.</summary>
        void MeetLogs()
        {
            if (Course.LogCount == 0) return;
            var distance = Distance();
            // What his chest is about to be over.
            var under = Under(X, distance + set.BodyDepth / 2);
            for (; nextLog < Course.LogCount && Course.Log(nextLog).End < distance - 1; nextLog++) spentLogs >>= 1;
            var early = Speed() * set.BigLog.ClimbEarly;
            for (var i = nextLog; i < Course.LogCount; i++)
            {
                var log = Course.Log(i);
                // Meters until his chest is at its near end.
                var until = log.Start - set.BodyDepth / 2 - distance;
                if (until > early) break;
                var off = X - log.Lane * set.LaneWidth;
                if (Math.Abs(off) >= Beside || distance - set.BodyDepth / 2 > log.End)
                {
                    if (on == i) on = -1;
                    continue;
                }
                var up = log.Top(set.BigLog, Math.Max(distance, log.Start)) - height;
                // Once it has let him on it does not push him off, even where a ramp rises faster than he can step.
                if (Pose == Pose.Climb || on == i && up <= StillOn) continue;
                var most = Pose == Pose.Jump && poseTick * 2 >= jumpTicks ? set.BigLog.StepFalling : set.BigLog.Step;
                if (up <= most)
                {
                    if (until <= 0) on = i;
                    continue;
                }
                if (!log.Ramp && until > -4 * Snap && (TargetLane == log.Lane && until > -2 * Snap || under - height > most))
                {
                    (Pose, poseTick, climbs, on, climbFrom, level) = (Pose.Climb, 0, i, i, height, 0);
                    climbTicks = Math.Max(1, Ticks(set.BigLog.ClimbTime * (set.BigLog.Height - height) / set.BigLog.Height
                        // Already against it, he has no run at it left to use.
                        * (until > 0 ? 1 : 0.5)));
                    Note(EventKind.Climb);
                    Hit(i);
                }
                else if (until <= 0 && step * off < 0)
                {
                    // He stops at the bark and goes back to the lane he came from.
                    X -= step;
                    step = 0;
                    TargetLane = log.Lane + Math.Sign(off);
                    Note(EventKind.Bump);
                    Hit(i);
                }
            }
        }

        /// <summary>One log is one mistake, however often he touches it, and so is everything else in its row.</summary>
        void Hit(int log)
        {
            // On his belly the water carries him up the blunt end, and off the side it only turns him back.
            if (OnBelly) return;
            var bit = 1 << log - nextLog;
            if ((spentLogs & bit) != 0) return;
            spentLogs |= bit;
            if (Recent) return;
            var hit = Course.Log(log);
            hitLog = true;
            Count(hit.Lane, hit.Row, hit.Ramp ? Hazard.Ramp : Hazard.Wall);
        }

        void Count(int lane, int row, Hazard hazard)
        {
            if (row == nextRow) spent = true;
            // Each row counts only once, so the big logs that start in it have had their hit too.
            for (var i = nextLog; i < Course.LogCount && Course.Log(i).Row <= row; i++)
                if (Course.Log(i).Row == row) spentLogs |= 1 << i - nextLog;
            Hits++;
            LastHitTick = Tick;
            Events.Add(new RunEvent(Tick, EventKind.Hit, lane, row, hazard));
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
            var (clock, distance) = (TrailClock(), Distance());
            var passed = true;
            for (var lane = -1; lane <= 1; lane++)
            {
                var size = set.Size(row[lane]);
                if (size == null)
                {
                    // MeetLogs has the big ones. The row still has to go by.
                    if (row[lane] != Hazard.None && distance < row.Distance + set.BodyDepth / 2) passed = false;
                    continue;
                }
                var offset = distance - Course.Place(row, lane, clock);
                var reach = (size.SolidDepth + set.BodyDepth) / 2;
                if (offset < reach) passed = false;
                if (spent && !OnBelly || Math.Abs(offset) >= reach) continue;
                if (!Overlaps(size, lane)) continue;
                spent = true;
                if (OnBelly)
                {
                    // Each one flies off once. A hit counts only once for the whole row.
                    if ((knocked & 1 << lane + 1) != 0) continue;
                    knocked |= 1 << lane + 1;
                    Events.Add(new RunEvent(Tick, EventKind.Knock, lane, nextRow, row[lane]));
                    continue;
                }
                if (hitLog && Recent) continue;
                hitLog = false;
                Count(lane, nextRow, row[lane]);
            }
            if (!passed) return;
            if (!spent) Events.Add(new RunEvent(Tick, EventKind.Clear, TargetLane, nextRow));
            (spent, knocked) = (false, 0);
            nextRow++;
        }

        bool Overlaps(HazardSize size, int lane)
        {
            var bottom = Lift();
            var top = bottom + set.StandHeight + (set.SlideHeight - set.StandHeight) * Low();
            return Math.Abs(X - lane * set.LaneWidth) < (size.SolidWidth + set.BodyWidth) / 2
                // He would fit under a branch. But on his belly he knocks whatever is in his way aside.
                && bottom < size.SolidTop && (top > size.SolidBottom || OnBelly);
        }

        internal void Note(EventKind kind) => Events.Add(new RunEvent(Tick, kind, TargetLane));
    }
}
