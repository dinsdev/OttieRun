using System;
using System.Collections.Generic;
using System.Linq;
// The tick, the swipe he makes on it, whether the row has had its hit, and RunSim.State.
using Key = System.ValueTuple<int, OttieRun.Swipe?, bool, (double, double, int, OttieRun.Pose, int, OttieRun.Swipe?, (double, double, double, int, int, int, int, double, double))>;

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

        // How many rows it has looked at, and every way he can be after the last of them.
        readonly int rows;
        readonly List<Path> paths;
        // Whether another one goes on from here. If not, one safe answer to the last row is enough.
        readonly bool more;

        public Reach(MoveSettings settings, Course course, int rows, params int[] startLanes) : this(settings, course, rows, false, startLanes) { }

        /// <summary>The fourth says whether another check will go on after these rows.</summary>
        public Reach(MoveSettings settings, Course course, int rows, bool more, params int[] startLanes)
        {
            (set, this.course, this.rows, this.more, drops) = (settings, course, rows, more, true);
            if (startLanes.Length == 0) startLanes = new[] { 0 };
            paths = startLanes.Select(Start).ToList();
            for (var row = 0; row < rows && Problem == null; row++) paths = Cross(paths, row);
        }

        /// <summary>
        /// Goes on after another check, on a course that has the same rows up to there and big logs only if that
        /// one has some. What stands on the course is looked at from the first row again. The last says whether
        /// to try every way to leave a big log by its side as well.
        /// </summary>
        public Reach(Reach before, Course course, int rows, bool more = false, bool drops = true)
        {
            if (before.Problem != null || !before.more || rows < before.rows || before.course.LogCount == 0 != (course.LogCount == 0))
                throw new ArgumentException("There is nothing to go on from");
            for (var row = 0; row < before.rows; row++)
            {
                Row now = course[row], then = before.course[row];
                // A big log that starts in the last of them may end sooner or later.
                if (now.Distance != then.Distance || (now.Left, now.Center, now.Right) != (then.Left, then.Center, then.Right)
                    || row < before.rows - 1 && now.Length != then.Length) throw new ArgumentException($"Row {row} is not the same");
            }
            (set, this.course, this.rows, this.more, this.drops) = (before.set, course, rows, more, drops);
            Checked = before.Checked;
            paths = before.paths.Select(p => new Path { Sim = p.Sim.Fork(course), From = p }).ToList();
            for (var row = 0; row < before.rows && Problem == null; row++)
                if (Wrong(row) is string wrong) Fail(paths[0], wrong);
            for (var row = before.rows; row < rows && Problem == null; row++) paths = Cross(paths, row);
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

        /// <summary>What is wrong with a row whatever he does: something runs into it, or he sees it too late. Or null.</summary>
        string Wrong(int row)
        {
            if ((course.RollsInto(row, set) ?? course.LogRunsInto(row, set) ?? Behind(row)) is string touch) return touch;
            if (row == 0 || !(Hides(course[row - 1]) is double hides)) return null;
            var readable = course.Pace.Seconds(course[row].Distance) - Sight;
            var clear = course.Pace.Seconds(course[row - 1].Distance + hides);
            return clear > readable + 1e-6 ? $"Row {row} can only be read {readable + Sight - clear:F2} s ahead" : null;
        }

        List<Path> Cross(List<Path> paths, int row)
        {
            var contact = At(course[row].Distance);
            if (Wrong(row) is string wrong)
            {
                Fail(paths[0], wrong);
                return paths;
            }
            var ready = Ticks(course.Pace.Seconds(course[row].Distance) - Sight + Reaction);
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
            // Many of them soon run the same way, so what is known from one is used for the others.
            var known = new Known();
            foreach (var path in dropped.Values)
            {
                if (starts.ContainsKey(path.Sim.State)) continue;
                Checked++;
                if (Answers(path, row, contact, known).Any(answer => answer.safe)) continue;
                Fail(path, $"Row {row} has no safe answer from lane {path.Sim.TargetLane} after he left a big log by its side");
                return paths;
            }
            // Those ways were not kept, so they have to be played again.
            known.Clear();
            var ends = new Dictionary<object, Path>();
            foreach (var path in starts.Values)
            {
                Checked++;
                var any = false;
                foreach (var (safe, end) in Answers(path, row, contact, known))
                {
                    any |= safe;
                    if (row == rows - 1 && !more)
                    {
                        if (any) break;
                    }
                    else if (end != null) ends.TryAdd(end.Sim.State, end);
                }
                if (any) continue;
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
        /// jump and slide for fun, right up to its end and as he falls off it. The timings share the way to them.
        /// Each one comes with whether it is safe and how it ends, or null when another one has ended that way.
        /// </summary>
        IEnumerable<(bool safe, Path end)> Answers(Path from, int row, int contact, Known known)
        {
            var end = End(row);
            for (var lane = -1; lane <= 1; lane++)
            {
                yield return new Answer(from, lane).Finish(end, known);
                if (course.LogCount > 0)
                {
                    // A big log beside him may be in the way for a moment longer.
                    for (var i = course.LogNear(from.Sim.Distance()); i < course.LogCount && course.Log(i).Start < course[row].Distance; i++)
                    {
                        var clear = At(course.Log(i).End + set.BodyDepth / 2) + 1;
                        if (clear > from.Sim.Tick && clear < contact) yield return new Answer(from, lane, clear).Finish(end, known);
                    }
                    if (course[row][lane] == Hazard.Along)
                    {
                        var along = new Answer(from, lane);
                        // What he swipes as he runs off the end takes the longest, so none of the last moments
                        // is left out.
                        for (var tick = from.Sim.Tick; tick < end; tick += Math.Max(1, Math.Min(Try, end - Last - tick)))
                        {
                            along.To(tick);
                            yield return along.Finish(end, known, Swipe.Up);
                            yield return along.Finish(end, known, Swipe.Down);
                        }
                    }
                }
                var hazard = course[row][lane];
                if (hazard != Hazard.Log && hazard != Hazard.Branch) continue;
                var move = hazard == Hazard.Log ? Swipe.Up : Swipe.Down;
                var way = new Answer(from, lane);
                for (var tick = from.Sim.Tick; tick < contact; tick += Try)
                {
                    way.To(tick);
                    yield return way.Finish(end, known, move);
                }
            }
        }

        /// <summary>When every solid in the row is behind him, and the big log that ends there. The next row is further off than this.</summary>
        int End(int row) => At(course[row].Distance + (course[row].Has(Hazard.Along)
            ? Math.Max(Trail.Tail, (Deepest() + set.BodyDepth) / 2) : (Deepest() + set.BodyDepth) / 2)) + 1
            + (course[row].Has(Hazard.Along) ? Falling : 0);

        /// <summary>
        /// Whether he is hit from a tick on, by how he is on that tick and what he swipes then. It is only for
        /// one row, and for someone who has made all his other swipes.
        /// </summary>
        sealed class Known : Dictionary<Key, bool> { }

        /// <summary>He goes to a lane, one swipe after another, and may be asked to jump or slide on the way.</summary>
        sealed class Answer
        {
            // Ticks between two looks at whether another one has gone on the same way.
            const int Look = 12;

            readonly Path path;
            readonly int hits;
            int lane, next, seen;

            public Answer(Path from, int lane, int wait = 0)
            {
                path = new Path { Sim = from.Sim.Fork(), From = from };
                (this.lane, next, hits) = (lane, Math.Max(wait, path.Sim.Tick), path.Sim.Hits);
            }

            Answer(Answer other)
            {
                path = new Path { Sim = other.path.Sim.Fork(), From = other.path.From };
                path.Swipes.AddRange(other.path.Swipes);
                (lane, next, hits) = (other.lane, other.next, other.hits);
            }

            public void To(int end)
            {
                while (path.Sim.Tick < end)
                {
                    Turn();
                    path.Sim.Step();
                    // Once he has bumped into the side of a big log he stays where he is.
                    for (; seen < path.Sim.Events.Count; seen++)
                        if (path.Sim.Events[seen].Kind == EventKind.Bump) lane = path.Sim.TargetLane;
                }
            }

            /// <summary>
            /// Goes on to the end, with this swipe now if there is one. The answer itself stays where it is. A swipe
            /// to the side on the same tick comes first.
            /// </summary>
            public (bool safe, Path end) Finish(int end, Known known, Swipe? move = null)
            {
                // What to write down once it is clear how this one ends.
                var looks = new List<(int hits, Key key)>();
                var other = this;
                while (true)
                {
                    var sim = other.path.Sim;
                    // How long a scramble takes is not part of how he is.
                    if (sim.TargetLane == other.lane && sim.Pose != Pose.Climb && sim.Tick < end)
                    {
                        var key = (sim.Tick, move, sim.Spent, sim.State);
                        if (known.TryGetValue(key, out var hit)) return Done(sim.Hits, hit, null);
                        looks.Add((sim.Hits, key));
                    }
                    if (other == this) other = new Answer(this);
                    if (move is Swipe swipe)
                    {
                        other.Turn();
                        Press(other.path, other.path.Sim.Tick, swipe);
                        move = null;
                    }
                    if (other.path.Sim.Tick >= end) return Done(other.path.Sim.Hits, false, other.path);
                    other.To(Math.Min(end, (other.path.Sim.Tick / Look + 1) * Look));
                }

                (bool, Path) Done(int now, bool later, Path last)
                {
                    foreach (var look in looks) known[look.key] = later || now > look.hits;
                    return (!later && now == hits, last);
                }
            }

            void Turn()
            {
                var tick = path.Sim.Tick;
                if (path.Sim.TargetLane == lane || tick < next) return;
                Press(path, tick, path.Sim.TargetLane < lane ? Swipe.Right : Swipe.Left);
                next = tick + BetweenSwipes;
            }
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
