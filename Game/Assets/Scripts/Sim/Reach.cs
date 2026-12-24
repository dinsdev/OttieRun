using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// Looks for a safe way through a course with the real movement and collisions. It plays
    /// every sensible answer to a row, then carries each lane and unfinished move into the next
    /// row, including the lanes a stumbling Ottie ends up in. A course passes only if every one
    /// of those has a safe answer, and if no boulder rolls into anything.
    /// </summary>
    public sealed class Reach
    {
        /// <summary>Seconds of clear view a row needs before Ottie gets there. That is 12 m at 8 m/s.</summary>
        public const double Sight = 1.5;
        /// <summary>Seconds kept for a person to react once a row can be read.</summary>
        public const double Reaction = 0.5;
        // Meters a passed center trunk, or a branch, has to be behind him before the camera sees past it.
        // A boulder in the middle is lower and hides nothing once it has reached him.
        const double TrunkBehind = 4, BranchBehind = 2, BoulderBehind = 0;

        // Ticks between the two swipes of a two-lane dodge, and between the timings tried.
        const int BetweenSwipes = 12, Try = 6;

        sealed class Path
        {
            public RunSim Sim;
            public Path From;
            public List<(int tick, Swipe swipe)> Swipes = new List<(int tick, Swipe swipe)>();
        }

        /// <summary>Null when the course is fair.</summary>
        public string Problem { get; private set; }
        /// <summary>The swipes that led to the problem.</summary>
        public List<(int tick, Swipe swipe)> Steps { get; private set; } = new List<(int tick, Swipe swipe)>();
        /// <summary>Lanes and moves checked, added up over every row.</summary>
        public int Checked { get; private set; }

        readonly MoveSettings set;
        readonly Course course;

        public Reach(MoveSettings settings, Course course, int rows, params int[] startLanes)
        {
            set = settings;
            this.course = course;
            if (startLanes.Length == 0) startLanes = new[] { 0 };
            var paths = startLanes.Select(Start).ToList();
            for (var row = 0; row < rows && Problem == null; row++) paths = Cross(paths, row);
        }

        Path Start(int lane)
        {
            var path = new Path { Sim = new RunSim(set, course) };
            if (lane != 0) Press(path, 0, lane < 0 ? Swipe.Left : Swipe.Right);
            return path;
        }

        /// <summary>
        /// Meters he has to be past a row before the next one is in clear view, or null for a row that
        /// hides nothing.
        /// </summary>
        public static double? Hides(Row row) => row.Center == Hazard.Trunk ? TrunkBehind
            : row.Left == Hazard.Branch || row.Center == Hazard.Branch || row.Right == Hazard.Branch ? BranchBehind
            : row.Center == Hazard.Boulder ? BoulderBehind
            : (double?)null;

        /// <summary>The tick on which he has run this far.</summary>
        int At(double meters) => Ticks(course.Pace.Seconds(meters));
        static int Ticks(double seconds) => (int)Math.Round(seconds * RunSim.Rate);

        List<Path> Cross(List<Path> paths, int row)
        {
            var contact = At(course[row].Distance);
            var readable = course.Pace.Seconds(course[row].Distance) - Sight;
            if (course.RollsInto(row, set) is string touch)
            {
                Fail(paths[0], touch);
                return paths;
            }
            if (row > 0 && Hides(course[row - 1]) is double hides)
            {
                var clear = course.Pace.Seconds(course[row - 1].Distance + hides);
                if (clear > readable + 1e-6)
                {
                    Fail(paths[0], $"Row {row} can only be read {readable + Sight - clear:F2} s ahead");
                    return paths;
                }
            }
            var ready = Ticks(readable + Reaction);
            // Most moves are over by the time he can react, so many paths have become the same.
            var starts = new Dictionary<object, Path>();
            foreach (var path in paths)
            {
                while (path.Sim.Tick < ready) path.Sim.Step();
                starts.TryAdd(path.Sim.State, path);
            }
            var ends = new Dictionary<object, Path>();
            foreach (var path in starts.Values)
            {
                Checked++;
                var safe = false;
                foreach (var end in Answers(path, row, contact))
                {
                    safe |= !end.Sim.Events.Any(e => e.Kind == EventKind.Hit && e.Row == row);
                    ends.TryAdd(end.Sim.State, end);
                }
                if (safe) continue;
                Fail(path, $"Row {row} has no safe answer from lane {path.Sim.TargetLane} while in {path.Sim.Pose}");
                return paths;
            }
            return ends.Values.ToList();
        }

        /// <summary>Every lane, with every jump or slide timing where that lane asks for one.</summary>
        IEnumerable<Path> Answers(Path from, int row, int contact)
        {
            for (var lane = -1; lane <= 1; lane++)
            {
                yield return Answer(from, row, contact, lane, null, 0);
                var hazard = course[row][lane];
                if (hazard != Hazard.Log && hazard != Hazard.Branch) continue;
                var move = hazard == Hazard.Log ? Swipe.Up : Swipe.Down;
                for (var tick = from.Sim.Tick; tick < contact; tick += Try)
                    yield return Answer(from, row, contact, lane, move, tick);
            }
        }

        Path Answer(Path from, int row, int contact, int lane, Swipe? move, int moveTick)
        {
            var path = new Path { Sim = from.Sim.Fork(), From = from };
            var next = path.Sim.Tick;
            // Until every solid in the row is behind him. The next row is further off than this.
            var end = At(course[row].Distance + (Deepest() + set.BodyDepth) / 2) + 1;
            while (path.Sim.Tick < end)
            {
                var tick = path.Sim.Tick;
                if (path.Sim.TargetLane != lane && tick >= next)
                {
                    Press(path, tick, path.Sim.TargetLane < lane ? Swipe.Right : Swipe.Left);
                    next = tick + BetweenSwipes;
                }
                if (move is Swipe s && tick == moveTick) Press(path, tick, s);
                path.Sim.Step();
            }
            return path;
        }

        double Deepest() => Math.Max(Math.Max(set.Trunk.SolidDepth, set.Boulder.SolidDepth), Math.Max(set.Log.SolidDepth, set.Branch.SolidDepth));

        static void Press(Path path, int tick, Swipe swipe)
        {
            path.Swipes.Add((tick, swipe));
            path.Sim.Apply(swipe);
        }

        void Fail(Path path, string problem)
        {
            Problem = problem;
            for (var p = path; p != null; p = p.From) Steps.InsertRange(0, p.Swipes);
        }

        /// <summary>The seed, sections, problem and swipes, in the same form as a run log.</summary>
        public string Report()
        {
            var lines = new List<string> { $"# {Problem ?? "No problem found"}" };
            if (course is Trail trail)
            {
                lines.Add(Trace.Write(trail));
                lines.AddRange(trail.Sections.Select(s => s.ToString()));
            }
            lines.AddRange(Steps.Select(s => Trace.Write(s.tick, s.swipe)));
            return string.Join("\n", lines) + "\n";
        }
    }
}
