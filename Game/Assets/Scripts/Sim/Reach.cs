using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// Looks for a safe way through a course with the real movement and collisions. It plays
    /// every sensible answer to a row, then carries each lane and unfinished move into the next
    /// row, including the lanes a stumbling Ottie ends up in. A course passes only if every one
    /// of those has a safe answer, and if no boulder or big log runs into anything. On a big log it goes
    /// on from the top as well as from the ground beside it.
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
        // The camera is this high and this far behind him while he runs on the ground. RunSettings has the same.
        public const double Eye = 2.89, EyeBack = 5.30;

        // Ticks between the two swipes of a two-lane dodge, and between the timings tried. The last few are all tried.
        // They go on this long after the end of a big log, so one of them comes while he falls.
        const int BetweenSwipes = 12, Try = 6, Last = 6, Falling = 3;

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

        readonly bool drops;

        public Reach(MoveSettings settings, Course course, int rows, params int[] startLanes) : this(settings, course, rows, true, startLanes) { }

        /// <summary>The third says whether to try every way to leave a big log by its side as well.</summary>
        public Reach(MoveSettings settings, Course course, int rows, bool drops, params int[] startLanes)
        {
            set = settings;
            this.course = course;
            this.drops = drops;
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
            if ((course.RollsInto(row, set) ?? course.LogRunsInto(row, set) ?? Behind(row)) is string touch)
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
            var dropped = new Dictionary<object, Path>();
            foreach (var path in paths)
            {
                if (drops && course[row].Has(Hazard.Along))
                    foreach (var drop in Drops(path, ready)) dropped.TryAdd(drop.Sim.State, drop);
                while (path.Sim.Tick < ready) path.Sim.Step();
                starts.TryAdd(path.Sim.State, path);
            }
            foreach (var path in dropped.Values)
            {
                if (starts.ContainsKey(path.Sim.State)) continue;
                Checked++;
                if (Answers(path, row, contact).Any(end => !end.Sim.Events.Any(e => e.Kind == EventKind.Hit))) continue;
                Fail(path, $"Row {row} has no safe answer from lane {path.Sim.TargetLane} after he left a big log by its side");
                return paths;
            }
            var ends = new Dictionary<object, Path>();
            foreach (var path in starts.Values)
            {
                Checked++;
                var safe = false;
                foreach (var end in Answers(path, row, contact))
                {
                    safe |= !end.Sim.Events.Any(e => e.Kind == EventKind.Hit);
                    ends.TryAdd(end.Sim.State, end);
                }
                if (safe) continue;
                Fail(path, $"Row {row} has no safe answer from lane {path.Sim.TargetLane} while in {path.Sim.Pose}");
                return paths;
            }
            return ends.Values.ToList();
        }

        /// <summary>
        /// The ways to leave a big log by its side with one jump or slide before, during or after that, all of
        /// it before he can react to the row beside the log. Each swipe is tried every few ticks and at the last
        /// one. They only need a way past that row, and are not followed into the next.
        /// </summary>
        IEnumerable<Path> Drops(Path from, int ready)
        {
            var last = ready - 1;
            for (var first = from.Sim.Tick; first <= last; first = Next(first))
            {
                while (from.Sim.Tick < first) from.Sim.Step();
                if (!On(from.Sim)) continue;
                foreach (var side in new[] { Swipe.Left, Swipe.Right })
                {
                    if (Math.Abs(from.Sim.TargetLane + (side == Swipe.Left ? -1 : 1)) > 1) continue;
                    foreach (var move in new[] { Swipe.Up, Swipe.Down })
                    {
                        Path stepped = Then(from, side), moved = Then(from, move);
                        for (var second = first; second <= last; second = Next(second))
                        {
                            yield return Both(stepped, move, second);
                            if (second > first) yield return Both(moved, side, second);
                        }
                    }
                }
            }
            int Next(int tick) => tick < last ? Math.Min(last, tick + Try) : last + 1;
            Path Then(Path before, Swipe swipe)
            {
                var path = new Path { Sim = before.Sim.Fork(), From = before };
                Press(path, path.Sim.Tick, swipe);
                return path;
            }
            Path Both(Path one, Swipe swipe, int second)
            {
                while (one.Sim.Tick < second) one.Sim.Step();
                var path = Then(one, swipe);
                while (path.Sim.Tick < ready) path.Sim.Step();
                return path;
            }
        }

        /// <summary>Whether he is on a big log and means to stay in its lane.</summary>
        bool On(RunSim sim)
        {
            var distance = sim.Distance();
            for (var i = course.LogNear(distance); i < course.LogCount && course.Log(i).Start < distance; i++)
                if (course.Log(i).Lane == sim.TargetLane && course.Log(i).End > distance) return sim.Floor() > 0;
            return false;
        }

        /// <summary>What is wrong when a big log in the same lane hides a small one beyond its far end, or null.</summary>
        string Behind(int row)
        {
            if (!course[row].Has(Hazard.Log)) return null;
            var at = course[row].Distance;
            // Over the end of the big log he has to see the top of the small one, 1.5 seconds before he gets there.
            var away = at - course.Pace.Meters(course.Pace.Seconds(at) - Sight) + EyeBack;
            var needs = away * (set.BigLog.Height - set.Log.Height) / (Eye - set.Log.Height);
            for (var i = course.LogNear(at - needs); i < course.LogCount && course.Log(i).Start < at; i++)
            {
                var log = course.Log(i);
                if (course[row][log.Lane] == Hazard.Log && at - log.End < needs)
                    return $"The big log in row {log.Row} hides the small one in row {row}";
            }
            return null;
        }

        /// <summary>
        /// Every lane, with every jump or slide timing where that lane asks for one. On a big log he may also
        /// jump and slide for fun, right up to its end and as he falls off it.
        /// </summary>
        IEnumerable<Path> Answers(Path from, int row, int contact)
        {
            for (var lane = -1; lane <= 1; lane++)
            {
                yield return Answer(from, row, contact, lane, null, 0);
                if (course.LogCount > 0)
                {
                    // A big log beside him may be in the way for a moment longer.
                    for (var i = course.LogNear(from.Sim.Distance()); i < course.LogCount && course.Log(i).Start < course[row].Distance; i++)
                    {
                        var clear = At(course.Log(i).End + set.BodyDepth / 2) + 1;
                        if (clear > from.Sim.Tick && clear < contact) yield return Answer(from, row, contact, lane, null, 0, clear);
                    }
                    if (course[row][lane] == Hazard.Along)
                        // What he swipes as he runs off the end takes the longest, so none of the last moments
                        // is left out.
                        for (var tick = from.Sim.Tick; tick < End(row); tick += Math.Max(1, Math.Min(Try, End(row) - Last - tick)))
                        {
                            yield return Answer(from, row, contact, lane, Swipe.Up, tick);
                            yield return Answer(from, row, contact, lane, Swipe.Down, tick);
                        }
                }
                var hazard = course[row][lane];
                if (hazard != Hazard.Log && hazard != Hazard.Branch) continue;
                var move = hazard == Hazard.Log ? Swipe.Up : Swipe.Down;
                for (var tick = from.Sim.Tick; tick < contact; tick += Try)
                    yield return Answer(from, row, contact, lane, move, tick);
            }
        }

        /// <summary>When every solid in the row is behind him, and the big log that ends there. The next row is further off than this.</summary>
        int End(int row) => At(course[row].Distance + (course[row].Has(Hazard.Along)
            ? Math.Max(Trail.Tail, (Deepest() + set.BodyDepth) / 2) : (Deepest() + set.BodyDepth) / 2)) + 1
            + (course[row].Has(Hazard.Along) ? Falling : 0);

        Path Answer(Path from, int row, int contact, int lane, Swipe? move, int moveTick, int wait = 0)
        {
            var path = new Path { Sim = from.Sim.Fork(), From = from };
            var next = Math.Max(wait, path.Sim.Tick);
            var end = End(row);
            var seen = 0;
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
                // Once he has bumped into the side of a big log he stays where he is.
                for (; seen < path.Sim.Events.Count; seen++)
                    if (path.Sim.Events[seen].Kind == EventKind.Bump) lane = path.Sim.TargetLane;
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
