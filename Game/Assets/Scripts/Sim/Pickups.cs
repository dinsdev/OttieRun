using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>One strawberry. Height is from the trail to its middle.</summary>
    public readonly struct Berry
    {
        public readonly int Lane;
        public readonly double Distance, Height;
        public Berry(int lane, double distance, double height) => (Lane, Distance, Height) = (lane, distance, height);
        public override string ToString() => FormattableString.Invariant($"{Lane},{Distance:F3},{Height:F3}");
    }

    /// <summary>What a powerup does. A saved run counts on this order, so new ones go at the end.</summary>
    public enum Power { Fireflies, Yarn, Dewdrop }

    /// <summary>One powerup that floats over the trail.</summary>
    public readonly struct Powerup
    {
        public readonly Power Kind;
        public readonly int Lane;
        public readonly double Distance, Height;
        public Powerup(Power kind, int lane, double distance, double height) =>
            (Kind, Lane, Distance, Height) = (kind, lane, distance, height);
        public override string ToString() => FormattableString.Invariant($"{Kind},{Lane},{Distance:F3},{Height:F3}");
    }

    /// <summary>
    /// Everything there is to collect on a trail. A hidden Ottie runs the same trail with the real movement
    /// and is never hit, and the berries lie where he went. So there is a safe way to each of them, and the
    /// arcs, ramps and log tops need no rules of their own. It has dice of its own and only reads the trail, so
    /// it changes no row and decides nothing about what is fair.
    /// </summary>
    public sealed class Pickups
    {
        /// <summary>Ticks from one berry to the next, near enough. 1.5 m at 8 m/s, and the same rhythm at any speed.</summary>
        const int Every = 23;
        // A lane change has to be over for this many ticks before a berry lies in the new lane.
        const int Settled = 12;
        // Fewer than this in one lane do not read as a line.
        const int Least = 3;
        // The last berry before he has to leave a lane is behind him this many seconds before he has to decide.
        const double Early = 0.1;
        // Ticks a powerup keeps from a row that asks for something in its lane, after it and before it. It is large
        // and it glows, so it has to be gone when he looks at what comes next.
        const int Clear = 45, Ready = RunSim.Rate;
        // How many sections out of ten have berries, and how many of those reward a harder way.
        const int Lined = 7, Harder = 6;

        readonly Trail trail;
        readonly MoveSettings set;
        readonly Dice dice, slots, kinds;
        // The next kinds, in the order they come.
        readonly List<Power> bag = new List<Power>();
        readonly Walk main;
        readonly Walk[] others;
        // Room for a long run, so nothing has to be made anew on the way.
        readonly List<Berry> berries = new List<Berry>(4096);
        readonly List<int> ticks = new List<int>();
        readonly List<Powerup> powerups = new List<Powerup>();
        // Found, but another one may still come before it.
        readonly List<(int tick, Berry berry)> waiting = new List<(int tick, Berry berry)>();
        int row, section = -1;
        bool lined;
        double due;
        // Ticks between which berries lie in more than one lane, for the fireflies.
        int from = int.MaxValue, until = int.MinValue;
        double known;

        public Pickups(MoveSettings settings, Trail trail)
        {
            (set, this.trail) = (settings, trail);
            dice = new Dice(trail.Seed ^ 0xBE44135);
            slots = new Dice(trail.Seed ^ 0x7A1C0DE5);
            kinds = new Dice(trail.Seed ^ 0x51DE5EED);
            main = new Walk(settings, trail, new Guide(trail, trail.Seed ^ 0x601DB00C));
            others = new[] { new Walk(settings, trail, new Pilot(trail.Seed ^ 0x2B1D5EED)), new Walk(settings, trail, new Pilot(trail.Seed ^ 0x3C6EF372)) };
            due = trail.Challenge.FirstPowerup;
        }

        /// <summary>The ones known so far, in the order he passes them. Ask Reveal first.</summary>
        public IReadOnlyList<Berry> Berries => berries;
        public IReadOnlyList<Powerup> Powerups => powerups;

        /// <summary>The swipes of the hidden runs so far, for the checks. Played again, they get every berry without a hit.</summary>
        public IEnumerable<IReadOnlyList<(int tick, Swipe swipe)>> Ways => others.Prepend(main).Select(w => w.Swipes);

        /// <summary>Make sure that everything up to this distance is known.</summary>
        public void Reveal(double distance)
        {
            while (known < distance) Extend();
        }

        /// <summary>
        /// Let the hidden runs go on a little, for a game that reveals more all the time. So the next stretch is
        /// spread over many frames and none takes long. It changes nothing about where the berries lie.
        /// </summary>
        public void Prepare()
        {
            var ahead = At(row) + (int)(Reach.Sight * RunSim.Rate);
            main.To(Math.Min(ahead, main.Last + 6));
            foreach (var other in others) other.To(Math.Min(ahead, other.Last + 6));
        }

        static readonly Comparison<(int tick, Berry berry)> InOrder = (a, b) => a.tick != b.tick ? a.tick.CompareTo(b.tick) : a.berry.Lane.CompareTo(b.berry.Lane);

        int At(int row) => (int)Math.Round(trail.Pace.Seconds(trail[row].Distance) * RunSim.Rate);

        /// <summary>The way from one row to the next.</summary>
        void Extend()
        {
            int start = row == 0 ? RunSim.Rate : At(row - 1), end = At(row);
            var ahead = end + (int)(Reach.Sight * RunSim.Rate);
            main.To(ahead);
            foreach (var other in others) other.To(ahead);
            var now = section;
            while (now + 1 < trail.Sections.Count && trail.Sections[now + 1].FirstRow <= row) now++;
            if (now != section)
            {
                section = now;
                var pattern = trail.Sections[section].Pattern;
                // The first ones of a run, and the way up the first big log, always show where to go.
                lined = dice.Roll(10) < Lined || section == 0 || pattern == Pattern.FirstLog;
            }
            var steps = Math.Max(1, (int)Math.Round((end - start) / (double)Every));
            ticks.Clear();
            for (var k = row == 0 ? 0 : 1; k <= steps; k++) ticks.Add(start + (int)Math.Round((end - start) * k / (double)steps));
            var jar = Place(start, end);
            foreach (var tick in ticks)
            {
                var feast = tick > from && tick <= until;
                if (tick != jar) Lay(main, tick, lined || feast);
                else main.Break();
                foreach (var other in others) Lay(other, tick, feast);
            }
            row++;
            // A line that is still too short may turn out to be one.
            var first = main.Oldest;
            foreach (var other in others) first = Math.Min(first, other.Oldest);
            waiting.Sort(InOrder);
            var sure = 0;
            for (; sure < waiting.Count && waiting[sure].tick < first; sure++) berries.Add(waiting[sure].berry);
            waiting.RemoveRange(0, sure);
            known = first < int.MaxValue ? trail.Pace.Meters((first - 1) / (double)RunSim.Rate) : trail[row - 1].Distance;
            main.Forget(end - 2 * RunSim.Rate);
            foreach (var other in others) other.Forget(end - 2 * RunSim.Rate);
        }

        void Lay(Walk walk, int tick, bool wanted)
        {
            var step = walk[tick];
            // An arc that has begun is laid to its end, and none begins in the air.
            wanted = walk.Length > 0 ? wanted || step.Moves : wanted && !step.Moves;
            if (!wanted || !Open(walk, tick) || Cut(walk, tick))
            {
                walk.Break();
                return;
            }
            if (walk.Lane != step.Lane) walk.Break();
            walk.Lane = step.Lane;
            walk.Length++;
            walk.Short.Add((tick, new Berry(step.Lane, trail.Pace.Meters(tick / (double)RunSim.Rate), step.Height)));
            if (walk.Length < Least) return;
            foreach (var found in walk.Short)
                if (!Waits(found.tick, found.berry.Lane)) waiting.Add(found);
            walk.Short.Clear();
        }

        bool Waits(int tick, int lane)
        {
            foreach (var other in waiting)
                if (other.tick == tick && other.berry.Lane == lane) return true;
            return false;
        }

        /// <summary>
        /// Whether something may lie where he is on this tick. He has to be settled in his lane. And whoever
        /// follows him here must still have the time that every row leaves a person, and a little more. So no
        /// row that asks him to leave the lane may be closer than that.
        /// </summary>
        bool Open(Walk walk, int tick)
        {
            var step = walk[tick];
            for (var before = Math.Max(0, tick - Settled); before <= tick; before++)
                if (!walk[before].Still || walk[before].Lane != step.Lane) return false;
            var time = (int)Math.Round((Reach.Sight - Reach.Reaction + Early) * RunSim.Rate);
            for (var next = Math.Max(0, row - 1); At(next) < tick + time; next++)
                if (At(next) >= tick && walk[At(next)].Lane != step.Lane) return false;
            // A boulder would roll right through it.
            var distance = trail.Pace.Meters(tick / (double)RunSim.Rate);
            for (var near = Math.Max(0, row - 8); trail[near].Distance < distance + 5; near++)
                if (trail[near][step.Lane] == Hazard.Boulder) foreach (var boulder in trail.Boulders(near))
                    if (boulder.Lane == step.Lane && distance > boulder.Near - set.Boulder.Depth && distance < boulder.Far + set.Boulder.Depth) return false;
            return true;
        }

        /// <summary>Whether this is the way up of an arc, or into a dip, that has to stop before its middle.</summary>
        bool Cut(Walk walk, int tick)
        {
            var step = walk[tick];
            if (!step.Moves || At(row) <= tick || trail[row][step.Lane] is not (Hazard.Log or Hazard.Branch)) return false;
            return !Open(walk, At(row));
        }

        /// <summary>The tick of this stretch that gets a powerup, or -1.</summary>
        int Place(int start, int end)
        {
            var pattern = trail.Sections[section].Pattern;
            // One new thing at a time.
            if (due * RunSim.Rate > end || pattern == Pattern.First || pattern == Pattern.FirstLog) return -1;
            bool Asks(int row, int lane) => row >= 0 && trail[row][lane] != Hazard.None;
            foreach (var tick in ticks)
            {
                if (tick < due * RunSim.Rate || !Open(main, tick)) continue;
                var step = main[tick];
                if (step.Moves || step.Floor > 0 || tick - start < Clear && Asks(row - 1, step.Lane) || end - tick < Ready && Asks(row, step.Lane)) continue;
                var kind = Kind(tick);
                powerups.Add(new Powerup(kind, step.Lane, trail.Pace.Meters(tick / (double)RunSim.Rate), step.Height));
                // Counted from when it was due, so one that had to wait does not push back all the others.
                var c = trail.Challenge;
                due = Math.Max(due + c.PowerupEvery + (slots.Roll(2001) - 1000) / 1000.0 * c.PowerupSpread, tick / (double)RunSim.Rate + c.PowerupEvery - c.PowerupSpread);
                if (kind == Power.Fireflies) (from, until) = (tick, tick + (int)Math.Round(c.SwarmTime * RunSim.Rate));
                return tick;
            }
            return -1;
        }

        /// <summary>
        /// What the next powerup is. Up to rules 13 there are only fireflies. From then on they come in
        /// rounds of one of each. The first round has the order of Power, and the others are shuffled. The next one that fits here is taken, so
        /// never the same twice in a row, and no dewdrop where a slide would not do. The dice for it are its own, so the
        /// powerups lie where they would without the other kinds.
        /// </summary>
        Power Kind(int tick)
        {
            if (trail.Challenge.Rules < 14) return Power.Fireflies;
            var slides = Slides(tick);
            for (; ; Fill())
            {
                var at = bag.FindIndex(p => (powerups.Count == 0 || p != powerups[powerups.Count - 1].Kind) && (slides || p != Power.Dewdrop));
                if (at < 0) continue;
                var kind = bag[at];
                bag.RemoveAt(at);
                return kind;
            }
        }

        /// <summary>
        /// Whether a dewdrop may lie here. The slide has to find its end in good time, and he may not miss his first
        /// boulder or his first big log on it.
        /// </summary>
        bool Slides(int tick)
        {
            var c = trail.Challenge;
            // He may touch it a little sooner or later than the hidden run was there. Later is what can lead one row further.
            const int Touch = 12;
            var belly = Belly.Plan(trail, set, tick + Touch, row, c.BellyTime, c.BellyFaster);
            if (belly.Ticks + 2 * Touch > c.BellyMost * RunSim.Rate) return false;
            for (var i = section; i < trail.Sections.Count && trail.Sections[i].FirstRow <= belly.Last; i++)
                if (trail.Sections[i].Pattern == Pattern.First || trail.Sections[i].Pattern == Pattern.FirstLog) return false;
            return true;
        }

        void Fill()
        {
            var fresh = new List<Power>((Power[])Enum.GetValues(typeof(Power)));
            for (var i = fresh.Count - 1; i > 0 && powerups.Count > 0; i--)
            {
                var other = kinds.Roll(i + 1);
                (fresh[i], fresh[other]) = (fresh[other], fresh[i]);
            }
            bag.AddRange(fresh);
        }

        readonly struct Step
        {
            public readonly int Lane;
            public readonly double Height, Floor;
            /// <summary>Whether he goes straight on, and whether he is in a jump or a slide.</summary>
            public readonly bool Still, Moves;
            public Step(int lane, double height, double floor, bool still, bool moves) =>
                (Lane, Height, Floor, Still, Moves) = (lane, height, floor, still, moves);
        }

        /// <summary>One run along the trail that nobody sees, and the line that is being laid behind it.</summary>
        sealed class Walk
        {
            readonly RunSession session;
            readonly Pilot pilot;
            readonly MoveSettings set;
            readonly List<Step> steps = new List<Step>(2048);
            int first;

            public readonly List<(int tick, Berry berry)> Short = new List<(int tick, Berry berry)>();
            public readonly List<(int tick, Swipe swipe)> Swipes = new List<(int tick, Swipe swipe)>();
            public int Lane, Length;

            public Walk(MoveSettings settings, Trail trail, Pilot pilot)
            {
                (set, this.pilot) = (settings, pilot);
                session = new RunSession(settings, trail, 0.07, false, false);
                session.Used += (_, swipe) => Swipes.Add((session.Sim.Tick, swipe.Value));
                Note();
            }

            public Step this[int tick] => steps[tick - first];
            public int Last => first + steps.Count - 1;
            /// <summary>The tick of the first berry of a line that is still too short.</summary>
            public int Oldest => Short.Count > 0 ? Short[0].tick : int.MaxValue;

            public void Break()
            {
                Short.Clear();
                Length = 0;
            }

            public void To(int tick)
            {
                while (first + steps.Count <= tick)
                {
                    pilot.Drive(session);
                    session.Advance(1.0 / RunSim.Rate);
                    Note();
                }
            }

            void Note()
            {
                var sim = session.Sim;
                sim.Events.Clear();
                var middle = set.Pickup.Middle + (set.Pickup.LowMiddle - set.Pickup.Middle) * sim.Low();
                steps.Add(new Step(sim.TargetLane, sim.Lift() + middle, sim.Floor(), sim.X == sim.TargetX && sim.SideSpeed == 0, sim.Pose != Pose.Run));
            }

            public void Forget(int before)
            {
                var old = before - first;
                if (old < 1000) return;
                steps.RemoveRange(0, old);
                first = before;
            }
        }

        /// <summary>
        /// A pilot that picks one way through each section. Either the easy one with the fewest swipes, or
        /// one with more to do, such as the top of a big log.
        /// </summary>
        sealed class Guide : Pilot
        {
            readonly Trail trail;
            readonly Dice dice;
            int section = -1;
            bool harder;

            public Guide(Trail trail, uint seed) : base(seed) => (this.trail, dice) = (trail, new Dice(seed));

            protected override int Choose(int row, int from, int[] lanes)
            {
                var now = section;
                while (now + 1 < trail.Sections.Count && trail.Sections[now + 1].FirstRow <= row) now++;
                if (now != section)
                {
                    section = now;
                    var pattern = trail.Sections[section].Pattern;
                    // The start of a run stays easy, and the first big log shows the way up.
                    harder = dice.Roll(10) < Harder && pattern != Pattern.First || pattern == Pattern.FirstLog;
                }
                double Worth(int lane)
                {
                    var side = Math.Abs(lane - from);
                    var hazard = trail[row][lane];
                    if (!harder) return (hazard is Hazard.Log or Hazard.Branch ? -1 : 0) - side;
                    // Up on a big log first, then a jump or a slide. And rather one lane aside than straight on,
                    // or the berries would lie where someone runs who never goes out of the way for them.
                    return (hazard is Hazard.Ramp or Hazard.Along ? 3 : hazard is Hazard.Log or Hazard.Branch ? 2 : 0)
                        - (side == 0 ? 1 : side == 2 ? 0.5 : 0);
                }
                var best = lanes.Max(Worth);
                var ways = lanes.Where(l => Worth(l) == best).ToArray();
                return ways[dice.Roll(ways.Length)];
            }
        }
    }
}
