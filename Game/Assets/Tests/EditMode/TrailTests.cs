using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class TrailTests
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Branch = Hazard.Branch,
            Boulder = Hazard.Boulder;
        static readonly MoveSettings Set = new MoveSettings();

        /// <summary>The trail from before Phase 9 and the one that gets harder.</summary>
        static Challenge Pick(string name) => name == "steady" ? Challenge.Steady : new Challenge();

        /// <summary>
        /// Rows some way into a run, each at a time its trail may leave after the one before. The
        /// caller picks which.
        /// </summary>
        static Course Join(Challenge challenge, double from, IReadOnlyList<Row> rows, Func<int, IReadOnlyList<double>, double> pick)
        {
            var pace = challenge.Pace();
            var placed = rows.ToArray();
            placed[0].Distance = from + Trail.ClearStart;
            for (var i = 1; i < placed.Length; i++)
            {
                placed[i].Distance = Challenge.Next(placed[i - 1], pick(i - 1, challenge.TimesAfter(placed[i - 1], pace, placed[i])), pace);
                placed[i - 1].Length = 0;
                // A row waits where a boulder still needs one of its lanes, as on a trail.
                var before = new Course(100000, placed.Take(i).ToArray()) { Pace = pace };
                foreach (var boulder in Enumerable.Range(0, i).SelectMany(before.Boulders).ToArray())
                    if (placed[i][boulder.Lane] != None && placed[i][boulder.Lane] != Boulder)
                        placed[i].Distance = Math.Max(placed[i].Distance, Math.Ceiling((boulder.Far + Trail.Apart) * 20) / 20);
                if (placed[i].Has(Hazard.Along)) placed[i - 1].Length = placed[i].Distance + Trail.Tail - placed[i - 1].Distance;
            }
            // Leave out the empty way there. The pace starts at the speed he would have here by then.
            for (var i = 0; i < placed.Length; i++) placed[i].Distance -= from;
            return new Course(100000, placed)
            {
                Pace = pace.After(from),
                SwipeAhead = challenge.Rules < 12 ? double.PositiveInfinity : challenge.SwipeAhead,
            };
        }

        // From the slowest to the fastest, with a stop wherever the patterns change and at every step.
        // The last of an early pattern can meet the first of a late one, so there is a stop just before that.
        // Nothing changes after 5,000 m.
        static readonly double[] Stretches =
        {
            0, 100, 130, 160, 200, 300, 350, 480, 500, 600, 700, 850, 980, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000,
        };

        /// <summary>The patterns that are picked, and the ones that the trail puts in by itself.</summary>
        static readonly Pattern[] Every = Pattern.All.Concat(new[] { Pattern.First, Pattern.FirstLog, Pattern.Breather, Pattern.OtherBreather }).ToArray();

        /// <summary>Whether a trail may start a pattern when its last row was this far in.</summary>
        static bool May(Challenge challenge, Pattern pattern, double here) => pattern == Pattern.First
            ? challenge.Teaches(here) && here < challenge.FirstBoulder + 60
            : pattern == Pattern.FirstLog ? challenge.TeachesLogs(here) && here < challenge.FirstLog + 80
            : pattern == Pattern.Breather || pattern == Pattern.OtherBreather ? challenge.Tires(here, 1000)
            : challenge.Allows(pattern, here);

        /// <summary>
        /// The last row of a pattern when it was chosen this far in, or null when it can not be. It was chosen up to
        /// a gap earlier, and the next pattern is chosen on this row.
        /// </summary>
        static Row? Last(Challenge challenge, Pattern before, double from)
        {
            if (!May(challenge, before, from) && !May(challenge, before, from + Trail.ClearStart)) return null;
            var last = Join(challenge, from, Rows(before), (_, times) => times.Min())[before.Count - 1];
            last.Distance += from;
            return last;
        }

        static double[] Stops(string kind) => kind == "steady" ? new[] { 0.0 } : Stretches;

        static Row[] Rows(Pattern p) => Enumerable.Range(0, p.Count).Select(i => p[i]).ToArray();

        /// <summary>Put the failing seed, sections and swipes where the next person can find them.</summary>
        static string Save(Reach reach, string name)
        {
            Directory.CreateDirectory("Logs");
            var path = Path.Combine("Logs", $"Failed-route-{name}.csv");
            File.WriteAllText(path, reach.Report());
            return $"{reach.Problem}. Saved to Game/{path}";
        }

        // Those with big logs and the longest ones take most of the time, so each part gets its share of them.
        static Pattern[] Part(int part, int parts) => Every.OrderByDescending(p => Rows(p).Count(r => r.Has(Hazard.Along)))
            .ThenByDescending(p => p.Count).Where((_, i) => i % parts == part).ToArray();

        // How many joins begin with each part of the patterns. Together that is every allowed one.
        static readonly int[] Joins = { 987, 990, 977, 950, 949, 982, 1027, 1007 };
        // And how many of them are from before the steps.
        static readonly int[] Old = { 667, 687, 676, 605, 543, 621, 628, 590 };
        // The lanes and moves it looks at in each part. A check that stops early would look at fewer.
        static readonly int[] JoinStates = { 3085396, 2894787, 2496232, 2383801, 1966882, 1989406, 3558454, 3742232 };

        // In parts, because the rising ones are long in Unity.
        [Timeout(600000)]
        [TestCase("steady", 0)]
        [TestCase("rising", 0)]
        [TestCase("rising", 1)]
        [TestCase("rising", 2)]
        [TestCase("rising", 3)]
        [TestCase("rising", 4)]
        [TestCase("rising", 5)]
        [TestCase("rising", 6)]
        [TestCase("rising", 7)]
        public void Every_allowed_join_has_a_safe_route_from_all_three_lanes(string kind, int part)
        {
            var firsts = kind == "steady" ? Every : Part(part, Joins.Length);
            var challenge = Pick(kind);
            var least = 9.0;
            int joins = 0, old = 0, courses = 0, states = 0;
            var problems = new List<string>();
            // One by one, because a few of them take most of the time.
            var starts = firsts.SelectMany(b => Stops(kind).Select(from => (b, from))).ToArray();
            var met = new HashSet<(Pattern, Pattern)>();
            Parallel.ForEach(Partitioner.Create(starts, true), start =>
            {
                var (before, from) = start;
                if (!(Last(challenge, before, from) is Row last)) return;
                var pace = challenge.Pace();
                // The rows of the first pattern are the same whatever follows, so they are played once. A course
                // with big logs keeps track of more, so it has its own.
                var played = new Dictionary<bool, Reach>();
                foreach (var next in Every.Where(n => Pattern.MayFollow(before, n) && May(challenge, n, last.Distance)))
                {
                    lock (met) met.Add((before, next));
                    var rows = Rows(before).Concat(Rows(next)).ToArray();
                    // Every time the trail may leave at the join, with the shortest inside each pattern.
                    for (var i = 0; i < challenge.TimesAfter(last, pace, next[0]).Count; i++)
                    {
                        var course = Join(challenge, from, rows, (row, times) => row != before.Count - 1 ? times.Min()
                            : next == Pattern.First ? challenge.FirstBoulderTime : next == Pattern.FirstLog ? challenge.FirstLogTime : times[i]);
                        var logs = course.LogCount > 0;
                        if (!played.TryGetValue(logs, out var reach)) played[logs] = reach = new Reach(Set, course, before.Count, true, -1, 0, 1);
                        // Steps off a log are the same whatever the time between the patterns, so once is enough.
                        if (reach.Problem == null) reach = new Reach(reach, course, rows.Length, drops: i == 0);
                        lock (problems)
                        {
                            if (reach.Problem != null) problems.Add($"{before} then {next} from {from} m, time {i}: {reach.Report()}");
                            for (var row = 1; row < rows.Length; row++)
                                least = Math.Min(least, course.Pace.Seconds(course[row].Distance) - course.Pace.Seconds(course[row - 1].Distance));
                        }
                        Interlocked.Increment(ref courses);
                        Interlocked.Add(ref states, reach.Checked);
                    }
                }
            });
            joins = met.Count;
            old = met.Count(m => m.Item1.Since < 12 && m.Item2.Since < 12);
            Assert.That(problems, Is.Empty);
            TestContext.WriteLine($"{firsts.Length} of {Every.Length} patterns, {joins} joins, {old} of them from before the steps, {courses} joins with gaps, {states} lanes and moves, rows at least {least:F2} s apart");
            if (kind == "steady") Assert.That((old, joins), Is.EqualTo((508, 508)));
            else
            {
                Assert.That((joins, old), Is.EqualTo((Joins[part], Old[part])));
                Assert.That((Joins.Sum(), Old.Sum()), Is.EqualTo((7869, 5017)));
            }
            Assert.That(states, Is.EqualTo(kind == "steady" ? 18816 : JoinStates[part]), "Lanes and moves");
            if (kind == "steady") Assert.That(courses, Is.EqualTo(1440), "Nothing changed for old runs");
        }

        /// <summary>The check above is only worth something if it tries every join that a run can have.</summary>
        [TestCase("steady", 1000)]
        [TestCase("rising", 1000)]
        public void Real_trails_have_no_join_that_the_check_leaves_out(string kind, int seeds)
        {
            var challenge = Pick(kind);
            var tried = new HashSet<string>(Every.SelectMany(b => Stops(kind).Select(from => (b, last: Last(challenge, b, from))))
                .Where(p => p.last != null).SelectMany(p => Every.Where(n => Pattern.MayFollow(p.b, n) && May(challenge, n, p.last.Value.Distance))
                    .Select(n => $"{p.b} then {n}")));
            var met = new HashSet<string>();
            var problems = new List<string>();
            Parallel.For(1, seeds + 1, seed =>
            {
                var trail = new Trail((uint)seed, challenge);
                var rows = 0;
                while (trail[rows].Distance < 5700) rows++;
                var joins = Enumerable.Range(1, trail.Sections.Count - 1).Select(i => $"{trail.Sections[i - 1].Pattern} then {trail.Sections[i].Pattern}").ToArray();
                // A boulder's lane can run on past the next pattern, so whole trails are looked at too.
                var rolls = Enumerable.Range(0, rows).Select(i => trail.RollsInto(i, Set)).FirstOrDefault(p => p != null);
                lock (met)
                {
                    met.UnionWith(joins);
                    if (rolls != null) problems.Add($"Seed {seed}: {rolls}");
                }
            });
            TestContext.WriteLine($"{met.Count} joins on {seeds} trails, {tried.Count} tried");
            Assert.That(met.Except(tried), Is.Empty);
            Assert.That(problems, Is.Empty);
        }

        // Every pattern with every gap inside it, in six parts, and how many courses each part tries.
        static readonly int[] Gaps = { 3840, 2877, 2097, 1935, 1542, 2685 };
        // The lanes and moves it looks at in each part. A check that stops early would look at fewer.
        static readonly int[] GapStates = { 837697, 843503, 241097, 202549, 42033, 72258 };

        [Test]
        public void Every_pattern_works_with_every_gap_inside_it([Range(0, 5)] int part)
        {
            var problems = new List<string>();
            int courses = 0, states = 0;
            var some = Part(part, Gaps.Length);
            var all = some.SelectMany(pattern => new[] { "steady", "rising" }.SelectMany(kind =>
                Stops(kind).Where(from => kind == "steady" || May(Pick(kind), pattern, from)).Select(from => (pattern, kind, from)))).ToArray();
            Parallel.ForEach(Partitioner.Create(all, true), one =>
            {
                var (pattern, kind, from) = one;
                var challenge = Pick(kind);
                Go(null, new int[0]);

                // Courses that begin with the same gaps share those rows.
                void Go(Reach before, int[] picks)
                {
                    var course = Join(challenge, from, Rows(pattern), (i, times) => i < picks.Length ? times[Math.Min(picks[i], times.Count - 1)] : times[0]);
                    var whole = picks.Length == pattern.Count - 1;
                    var reach = before == null ? new Reach(Set, course, 1, !whole, -1, 0, 1) : new Reach(before, course, picks.Length + 1, !whole);
                    if (whole)
                    {
                        Interlocked.Increment(ref courses);
                        Interlocked.Add(ref states, reach.Checked);
                    }
                    if (reach.Problem != null)
                        lock (problems) problems.Add($"{pattern}, {kind}, from {from} m, gaps {string.Join(" ", picks)}: {reach.Problem}");
                    else if (!whole)
                        for (var pick = 0; pick < 3; pick++) Go(reach, picks.Append(pick).ToArray());
                }
            });
            Assert.That(problems, Is.Empty);
            TestContext.WriteLine($"{some.Length} of {Every.Length} patterns, {courses} courses, {states} lanes and moves");
            Assert.That(courses, Is.EqualTo(Gaps[part]));
            Assert.That(states, Is.EqualTo(GapStates[part]), "Lanes and moves");
        }

        /// <summary>
        /// The joins and gaps above go on from rows that were played before. Going on has to find the same thing
        /// wrong as playing it all from the start, and look at just as much. Each course here has two rows that every
        /// check gets past, and what is wrong comes after them.
        /// </summary>
        [TestCase("fair", null)]
        [TestCase("too close", "Row 2 has no safe answer")]
        [TestCase("too close later", "Row 3 has no safe answer")]
        [TestCase("all shut", "Row 2 has no safe answer")]
        [TestCase("hidden", "Row 3 can only be read")]
        [TestCase("boulder too late", "rolls into the Trunk in row 3")]
        [TestCase("fair, with a big log", null)]
        [TestCase("branch after a big log", "Row 4 has no safe answer")]
        [TestCase("ramp into a trunk", "The big log in row 2 runs into the Trunk in row 3")]
        [TestCase("ramp behind a shut row", "Row 2 has no safe answer")]
        public void Going_on_finds_what_a_whole_check_finds(string kind, string wrong)
        {
            const double Speed = 11;
            const Hazard Ramp = Hazard.Ramp, Along = Hazard.Along;
            Row At(double seconds, Hazard left, Hazard center, Hazard right, double length = 0) => new Row(seconds * Speed, left, center, right) { Length = length * Speed };
            Course Of(params Row[] rows) => new Course(100000, rows) { Pace = new Pace(Speed, Speed, 0) };
            Row one = At(3, None, Log, None), two = At(4.5, Log, None, None);
            Course Go(params Row[] rest) => Of(new[] { one, two }.Concat(rest).ToArray());
            var fair = Go(At(6, None, Trunk, None), At(8, Log, Log, Log));
            // A big log from 6 s to 8 s with a row beside it.
            Course Big(params Row[] rest) => Go(new[] { At(6, None, Ramp, None, 2 + Trail.Tail / Speed), At(8, Log, Along, Log) }.Concat(rest).ToArray());
            var course = kind switch
            {
                "fair" => fair,
                "too close" => Go(At(4.7, Trunk, Trunk, Log)),
                "too close later" => Go(At(6, None, Log, None), At(6.2, Branch, Branch, Branch)),
                "all shut" => Go(At(6, Trunk, Trunk, Trunk)),
                "hidden" => Go(At(6, None, Trunk, None), At(7.6, Log, Log, Log)),
                "boulder too late" => Go(At(6, None, None, Boulder), At(7.5, None, None, Trunk)),
                "fair, with a big log" => Big(At(10, None, Trunk, None)),
                "branch after a big log" => Big(At(9.02, Trunk, Branch, Trunk)),
                "ramp into a trunk" => Go(At(6, None, Ramp, None, 2), At(7.5, None, Trunk, None), At(8, Log, Along, Log)),
                "ramp behind a shut row" => Go(At(6, Trunk, Trunk, Trunk), At(8, None, Ramp, None, 2 + Trail.Tail / Speed), At(10, Log, Along, Log)),
                _ => throw new ArgumentException(kind),
            };
            var rows = course.RowsPerLap;
            var whole = new Reach(Set, course, rows, -1, 0, 1);
            // What was played before is from a fair course with the same start.
            var before = new Reach(Set, course.LogCount > 0 ? Big(At(10, None, Trunk, None)) : fair, 2, true, -1, 0, 1);
            Assert.That(before.Problem, Is.Null);
            var after = new Reach(before, course, rows);
            TestContext.WriteLine($"{whole.Checked} lanes and moves, {before.Checked} of them before. {whole.Problem ?? "Fair"}");
            Assert.That(whole.Problem, wrong == null ? (NUnit.Framework.Constraints.IResolveConstraint)Is.Null : Does.Contain(wrong));
            Assert.That(after.Problem, Is.EqualTo(whole.Problem));
            Assert.That(after.Checked, Is.EqualTo(whole.Checked));
            if (wrong == null) Assert.That(after.Checked, Is.GreaterThan(before.Checked));
        }

        /// <summary>
        /// He steps off a big log by its side and jumps or slides before or after that, all of it before he can
        /// react to what stands beside the log. That is the tightest thing on the trail, and the checker tries
        /// only every sixth moment of it. This tries every tick and shares nothing with it. One of the two swipes
        /// comes at the very last moment, since the earlier ones leave more time.
        /// </summary>
        [Test]
        public void The_last_moment_to_drop_off_a_log_leaves_time()
        {
            const int Early = 84, Late = 3;
            var least = (spare: 99, where: "");
            var cases = 0;
            var all = Pattern.All.Where(p => Rows(p).Any(r => r.Has(Hazard.Along)))
                .SelectMany(p => Stretches.Where(from => May(Pick("rising"), p, from)).Select(from => (p, from))).ToArray();
            Parallel.ForEach(Partitioner.Create(all, true), one =>
            {
                var (pattern, from) = one;
                var course = Join(Pick("rising"), from, Rows(pattern), (_, times) => times.Min());
                for (var row = 0; row < pattern.Count; row++)
                    for (var log = -1; log <= 1; log++)
                    {
                        if (course[row][log] != Hazard.Along) continue;
                        var react = (int)Math.Round((course.Pace.Seconds(course[row].Distance) - Reach.Sight + Reach.Reaction) * RunSim.Rate);
                        // From the moment he is on the log.
                        var up = new RunSim(Set, course);
                        if (log != 0) up.Apply(log < 0 ? Swipe.Left : Swipe.Right);
                        while (up.Tick < react - Early || up.Floor() < 0.99) up.Step();
                        Assert.That(up.Tick, Is.LessThan(react - Late), "Some of it is before he can react");
                        var spare = -1;
                        while (spare < 12 && Gets_by_all(up, react + spare + 1, course[row].Distance, Late)) spare++;
                        Interlocked.Increment(ref cases);
                        lock (all) if (spare < least.spare) least = (spare, $"{pattern} from {from} m");
                    }
            });
            TestContext.WriteLine($"{cases} rows beside a big log. He could react {least.spare / (double)RunSim.Rate:F3} s later and still get by, at least. {least.where}");
            Assert.That(cases, Is.GreaterThan(150));
            Assert.That(least.spare, Is.GreaterThanOrEqualTo(0), least.where);
        }

        /// <summary>Whether he gets by the row after every pair of swipes, when he may swipe again from this tick on.</summary>
        static bool Gets_by_all(RunSim up, int react, double row, int late)
        {
            var tried = new HashSet<object>();
            // What helped the last time nearly always helps again.
            (int lane, Swipe? move, int wait) helped = (0, null, 0);
            foreach (var side in new[] { Swipe.Left, Swipe.Right })
            {
                if (Math.Abs(up.TargetLane + (side == Swipe.Left ? -1 : 1)) > 1) continue;
                foreach (var move in new[] { Swipe.Up, Swipe.Down })
                    foreach (var (one, two) in new[] { (side, move), (move, side) })
                        for (var first = up.Tick; first < react; first++)
                            for (var second = Math.Max(first, react - late); second < react; second++)
                            {
                                var sim = up.Fork();
                                while (sim.Tick < first) sim.Step();
                                sim.Apply(one);
                                while (sim.Tick < second) sim.Step();
                                sim.Apply(two);
                                while (sim.Tick < react) sim.Step();
                                if (tried.Add(sim.State) && !Gets_by(sim, row, ref helped)) return false;
                            }
            }
            return true;
        }

        static bool Gets_by(RunSim from, double row, ref (int lane, Swipe? move, int wait) helped)
        {
            if (Works(from, row, helped)) return true;
            for (var lane = -1; lane <= 1; lane++)
                foreach (var move in new Swipe?[] { null, Swipe.Up, Swipe.Down })
                    for (var wait = 0; wait < (move == null ? 1 : RunSim.Rate); wait += 2)
                        if (Works(from, row, (lane, move, wait)))
                        {
                            helped = (lane, move, wait);
                            return true;
                        }
            return false;
        }

        static bool Works(RunSim from, double row, (int lane, Swipe? move, int wait) answer)
        {
            var sim = from.Fork();
            var next = sim.Tick;
            while (sim.Distance() < row + 1.5)
            {
                if (sim.TargetLane != answer.lane && sim.Tick >= next)
                {
                    sim.Apply(sim.TargetLane < answer.lane ? Swipe.Right : Swipe.Left);
                    next = sim.Tick + 12;
                }
                if (answer.move is Swipe swipe && sim.Tick == from.Tick + answer.wait) sim.Apply(swipe);
                sim.Step();
                if (sim.Hits > from.Hits) return false;
            }
            return true;
        }

        // The rising ones take longer, so they come in four parts of 25. They go on until well after the last step.
        [TestCase("steady", 1, 100)]
        [TestCase("rising", 1, 25)]
        [TestCase("rising", 26, 50)]
        [TestCase("rising", 51, 75)]
        [TestCase("rising", 76, 100)]
        public void A_hundred_long_seeded_runs_have_a_safe_route(string kind, int first, int last)
        {
            var sections = kind == "steady" ? 100 : 120;
            int rows = 0, states = 0, played = 0, slid = 0;
            var problems = new List<string>();
            Parallel.For(first, last + 1, seed =>
            {
                var trail = new Trail((uint)seed, Pick(kind));
                var count = RowsIn(trail, sections);
                if (kind == "rising") Assert.That(trail[count - 1].Distance, Is.GreaterThan(trail.Challenge.LastAt + 300));
                var reach = new Reach(Set, trail, count);
                if (reach.Problem != null)
                    lock (problems) problems.Add(Save(reach, $"seed-{seed}"));
                // Then play it through once, start to finish, as one unbroken run.
                var session = new RunSession(Set, trail, 0.07, true);
                var pilot = new Pilot((uint)seed);
                var end = trail[count - 1].Distance + 4;
                while (session.Sim.Distance() < end && !session.Over)
                {
                    pilot.Drive(session);
                    session.Advance(1.0 / 60);
                }
                // Every row went by without a hit. In a slide on his belly he knocks things aside instead, and only there.
                var events = session.Sim.Events;
                var past = events.Where(e => e.Kind is EventKind.Clear or EventKind.Knock).Select(e => e.Row).ToHashSet();
                if (session.Sim.Hits > 0 || !Enumerable.Range(0, count).All(past.Contains))
                    lock (problems) problems.Add($"The pilot hit something on seed {seed}");
                var slides = events.Where(e => e.Kind == EventKind.Belly)
                    .Zip(events.Where(e => e.Kind == EventKind.BellyOver).Select(e => e.Tick).Append(int.MaxValue), (belly, over) => (from: belly.Tick, to: over)).ToArray();
                if (events.Any(e => e.Kind == EventKind.Knock && !slides.Any(s => e.Tick > s.from && e.Tick <= s.to)) || (kind == "steady") != (slides.Length == 0))
                    lock (problems) problems.Add($"Something was knocked aside outside a slide on seed {seed}, or there was none");
                Interlocked.Add(ref slid, slides.Length);
                Interlocked.Increment(ref played);
                Interlocked.Add(ref rows, count);
                Interlocked.Add(ref states, reach.Checked);
            });
            Assert.That(problems, Is.Empty);
            Assert.That(played, Is.EqualTo(last - first + 1));
            TestContext.WriteLine($"{played} seeds, {played * sections:N0} sections, {rows} rows, {states} lanes and moves, all played with no hits and {slid} slides on his belly");
        }

        static int RowsIn(Trail trail, int sections)
        {
            var row = 0;
            while (trail.Sections.Count <= sections) _ = trail[row++];
            return trail.Sections[sections].FirstRow;
        }

        [Test]
        public void The_checker_rejects_unfair_trails()
        {
            Course Rows(params Row[] rows) => new Course(100000, rows);
            var wall = new Reach(Set, Rows(new Row(24, None, Trunk, None), new Row(40, Trunk, Trunk, Trunk)), 2);
            Assert.That(wall.Problem, Does.StartWith("Row 1 has no safe answer"));
            Assert.That(wall.Steps, Is.Not.Empty, "The swipes that led there are kept");
            var hidden = new Reach(Set, Rows(new Row(24, None, Trunk, None), new Row(38, None, Log, None)), 2);
            Assert.That(hidden.Problem, Is.EqualTo("Row 1 can only be read 1.25 s ahead"));
            // Landing from the log leaves no time to get under a branch.
            var tight = new Reach(Set, Rows(new Row(24, Log, Log, Log), new Row(27.5, Branch, Branch, Branch)), 2);
            Assert.That(tight.Problem, Does.Contain("no safe answer"));
            // Two trunks close together, with the only gap two lanes away.
            var cross = new Reach(Set, Rows(new Row(24, None, Trunk, Trunk), new Row(25.8, Trunk, Trunk, None)), 2);
            Assert.That(cross.Problem, Is.Not.Null);

            // At full speed the same 1.5 seconds need 16.5 m, so what was enough room before is not now.
            Course Fast(params Row[] rows) => new Course(100000, rows) { Pace = new Pace(11, 11, 0) };
            Assert.That(new Reach(Set, Fast(new Row(33, None, Trunk, None), new Row(49, None, Log, None)), 2).Problem,
                Is.EqualTo("Row 1 can only be read 1.09 s ahead"));
            Assert.That(new Reach(Set, Fast(new Row(33, None, Trunk, None), new Row(53.5, None, Log, None)), 2).Problem, Is.Null);
            // A branch hides what is behind it for a shorter way.
            Assert.That(new Reach(Set, Fast(new Row(33, Branch, None, None), new Row(51.4, None, Log, None)), 2).Problem,
                Is.EqualTo("Row 1 can only be read 1.49 s ahead"));
            Assert.That(new Reach(Set, Fast(new Row(33, Branch, None, None), new Row(51.5, None, Log, None)), 2).Problem, Is.Null);
            Assert.That(new Reach(Set, Fast(new Row(33, Log, Log, Log), new Row(38, Branch, Branch, Branch)), 2).Problem,
                Does.Contain("no safe answer"));
        }

        [Test]
        public void A_failed_route_is_saved_with_its_seed_and_swipes()
        {
            // A slide too short for any branch makes an ordinary seed fail.
            var broken = new MoveSettings { SlideTime = 0.05 };
            var trail = new Trail(4);
            var reach = new Reach(broken, trail, RowsIn(trail, 30));
            Assert.That(reach.Problem, Is.Not.Null);
            var path = Path.Combine("Logs", "Failed-route-self-test.csv");
            Assert.That(Save(reach, "self-test"), Does.Contain("Failed-route-self-test"));
            var (saved, swipes) = Trace.ReadRun(File.ReadAllText(path));
            File.Delete(path);
            Assert.That(saved.Seed, Is.EqualTo(4u));
            Assert.That(swipes, Is.EqualTo(reach.Steps));
            // The saved file is enough to stand Ottie in front of the same row again.
            var again = new RunSim(broken, saved);
            foreach (var (tick, swipe) in swipes)
            {
                while (again.Tick < tick) again.Step();
                again.Apply(swipe);
            }
            Assert.That(again.TargetLane, Is.InRange(-1, 1));
            Assert.That(swipes, Is.Not.Empty);
        }

        [Test]
        public void A_seed_always_gives_the_same_trail()
        {
            string First(uint seed)
            {
                var trail = new Trail(seed);
                _ = trail[60];
                return string.Join(" | ", trail.Sections.Take(6));
            }
            for (uint seed = 0; seed < 20; seed++) Assert.That(First(seed), Is.EqualTo(First(seed)));
            Assert.That(Enumerable.Range(0, 200).Select(s => First((uint)s)).Distinct().Count(), Is.GreaterThan(195));
            // Written down so a change to the patterns or the dice cannot slip by unnoticed.
            TestContext.WriteLine(First(7));
        }

        [Test]
        public void The_steady_mix_stays_the_same_from_start_to_finish()
        {
            var early = new Mix();
            var late = new Mix();
            for (uint seed = 1; seed <= 200; seed++)
            {
                var trail = new Trail(seed, Challenge.Steady);
                for (var i = 1; i < 400; i++)
                {
                    var gap = trail[i].Distance - trail[i - 1].Distance;
                    Assert.That(trail[i - 1].Center == Trunk ? new[] { 16.0, 18 } : new[] { 14.0, 16, 18 }, Does.Contain(gap));
                    (i <= 200 ? early : late).Add(trail[i], gap);
                }
                Assert.That(trail[0].Distance, Is.EqualTo(Trail.ClearStart));
                for (var i = 1; i < trail.Sections.Count; i++)
                {
                    var recent = trail.Sections.Skip(Math.Max(0, i - 3)).Take(Math.Min(3, i)).Select(s => s.Pattern.Name);
                    Assert.That(recent, Does.Not.Contain(trail.Sections[i].Pattern.Name));
                }
            }
            TestContext.WriteLine($"First 200 rows: {early}");
            TestContext.WriteLine($"Next 200 rows: {late}");
            Assert.That(late.Gap, Is.EqualTo(early.Gap).Within(0.05));
            for (var i = 0; i < 4; i++) Assert.That(late.Share(i), Is.EqualTo(early.Share(i)).Within(0.01));
            Assert.That(late.Gap / 8, Is.EqualTo(2).Within(0.1), "A decision about every two seconds");
        }

        /// <summary>
        /// The tables in the reviews come from here. A boulder's lane has to stay empty for a while. The limits
        /// were set before there were boulders, so they leave out a lane that is empty only for that.
        /// </summary>
        [TestCase(9)]
        [TestCase(10)]
        [TestCase(11)]
        public void Rows_come_sooner_and_leave_fewer_empty_lanes(int rules)
        {
            var ends = new[] { 200.0, 400, 600, 800, 1000, 2000, 4000 };
            var stretches = ends.Select(_ => (times: new List<double>(), open: 0, any: 0, one: 0, rolls: 0)).ToArray();
            var speeds = new Challenge { Rules = rules };
            for (uint seed = 1; seed <= 300; seed++)
            {
                var trail = new Trail(seed, speeds);
                var lately = new List<Rolling>();
                Assert.That(trail[0].Distance, Is.EqualTo(Trail.ClearStart), "The start stays clear");
                for (var i = 1; trail[i].Distance < ends[^1]; i++)
                {
                    var row = trail[i];
                    ref var s = ref stretches[Array.FindIndex(ends, e => row.Distance < e)];
                    s.times.Add(trail.Pace.Seconds(row.Distance) - trail.Pace.Seconds(trail[i - 1].Distance));
                    var lanes = new[] { row.Left, row.Center, row.Right };
                    lately.AddRange(trail.Boulders(i));
                    lately.RemoveAll(b => b.Far < row.Distance);
                    if (lanes.Contains(None)) s.any++;
                    if (Enumerable.Range(-1, 3).Any(lane => row[lane] == None && !lately.Any(b => b.Lane == lane))) s.open++;
                    if (lanes.Count(l => l is Trunk or Boulder) == 2) s.one++;
                    if (lanes.Contains(Boulder)) s.rolls++;
                    Assert.That(lanes.Count(l => l is Trunk or Boulder), Is.LessThan(3));
                }
                for (var i = 1; i < trail.Sections.Count; i++)
                    Assert.That(trail.Sections.Skip(Math.Max(0, i - 3)).Take(Math.Min(3, i)).Select(s => s.Pattern.Name),
                        Does.Not.Contain(trail.Sections[i].Pattern.Name));
            }
            var from = 0.0;
            for (var i = 0; i < ends.Length; from = ends[i++])
            {
                var (times, open, any, one, rolls) = stretches[i];
                times.Sort();
                var pace = speeds.Pace();
                TestContext.WriteLine($"{from} to {ends[i]} m: {pace.Speed(pace.Seconds(from)):F1} to {pace.Speed(pace.Seconds(ends[i])):F1} m/s, "
                    + $"rows {times.Average():F2} s apart, from {times[0]:F2} to {times[^1]:F2}, an empty lane in {100.0 * any / times.Count:F0}%, "
                    + $"one that no boulder needs in {100.0 * open / times.Count:F0}%, "
                    + $"one way through in {100.0 * one / times.Count:F0}%, a boulder in {100.0 * rolls / times.Count:F0}%");
            }
            for (var i = 1; i < 5; i++)
            {
                Assert.That(stretches[i].times.Average(), Is.LessThan(stretches[i - 1].times.Average()));
                Assert.That(Open(i), Is.LessThan(Open(i - 1)));
            }
            Assert.That(stretches[0].times.Average(), Is.EqualTo(2).Within(0.1), "The start is as easy as it was");
            Assert.That(Open(0), Is.GreaterThan(0.6));
            Assert.That(Open(5), Is.LessThan(0.3));
            // Rows after a center trunk or a branch need more room than the 1.3 seconds that others work with.
            Assert.That(stretches[5].times.Average(), Is.EqualTo(1.6).Within(0.03));
            Assert.That(stretches[5].times[0], Is.InRange(1.1, 1.2));
            // Once it has climbed it stays the same.
            Assert.That(stretches[6].times.Average(), Is.EqualTo(stretches[5].times.Average()).Within(0.02));
            Assert.That(Open(6), Is.EqualTo(Open(5)).Within(0.02));

            double Open(int i) => (double)stretches[i].open / stretches[i].times.Count;
        }

        sealed class Mix
        {
            readonly int[] lanes = new int[4];
            int rows;
            double gaps;
            public double Gap => gaps / rows;
            public double Share(int hazard) => lanes[hazard] / (3.0 * rows);

            public void Add(Row row, double gap)
            {
                rows++;
                gaps += gap;
                for (var lane = -1; lane <= 1; lane++) lanes[(int)row[lane]]++;
            }

            public override string ToString() => $"mean gap {Gap:F2} m, lanes "
                + string.Join(", ", Enumerable.Range(0, 4).Select(i => $"{(Hazard)i} {Share(i) * 100:F1}%"));
        }

        /// <summary>
        /// Every 500 m has to be harder than the 500 m before in all four ways, and the first step is the
        /// biggest. A lane that is empty only for a boulder does not count as empty.
        /// </summary>
        [Test]
        public void Every_step_is_harder_than_the_one_before()
        {
            const int Seeds = 1000, Steps = 12;
            const double Long = 500;
            var challenge = new Challenge();
            var all = Enumerable.Range(0, Steps).Select(_ => new Step()).ToArray();
            Parallel.For(1, Seeds + 1, seed =>
            {
                var trail = new Trail((uint)seed, challenge);
                var pace = trail.Pace;
                var lately = new List<Rolling>();
                var mine = Enumerable.Range(0, Steps).Select(_ => new Step()).ToArray();
                var swipes = new Swipes();
                for (var i = 0; trail[i].Distance < Steps * Long; i++)
                {
                    var row = trail[i];
                    var step = mine[(int)(row.Distance / Long)];
                    lately.AddRange(trail.Boulders(i));
                    lately.RemoveAll(b => b.Far < row.Distance);
                    if (Enumerable.Range(-1, 3).Any(lane => row[lane] == None && !lately.Any(b => b.Lane == lane))) step.Open++;
                    step.Swipes += swipes.Cross(row);
                    if (i == 0) continue;
                    var gap = pace.Seconds(row.Distance) - pace.Seconds(trail[i - 1].Distance);
                    step.Rows++;
                    step.Time += gap;
                    step.Least = Math.Min(step.Least, gap);
                }
                lock (all) for (var i = 0; i < Steps; i++) all[i].Add(mine[i]);
            });
            var paces = challenge.Pace();
            double Speed(int i) => paces.Speed(paces.Seconds((i + 1) * Long));
            for (var i = 0; i < Steps; i++)
                TestContext.WriteLine($"{i * Long} to {(i + 1) * Long} m: {Speed(i):F2} m/s at the end, rows {all[i].Gap:F3} s apart and never under {all[i].Least:F2}, "
                    + $"a lane that is really free in {100 * all[i].Free:F1}%, at least {all[i].PerMinute:F1} swipes a minute");
            for (var i = 1; i <= 10; i++)
            {
                if (i < 10) Assert.That(Speed(i), Is.GreaterThan(Speed(i - 1)));
                Assert.That(all[i].Gap, Is.LessThan(all[i - 1].Gap), $"Rows from {i * Long} m");
                Assert.That(all[i].Free, Is.LessThan(all[i - 1].Free), $"Free lanes from {i * Long} m");
                Assert.That(all[i].PerMinute, Is.GreaterThan(all[i - 1].PerMinute), $"Swipes from {i * Long} m");
                if (i == 1) continue;
                Assert.That(all[i - 1].Gap - all[i].Gap, Is.LessThan(all[0].Gap - all[1].Gap));
                Assert.That(all[i - 1].Free - all[i].Free, Is.LessThan(all[0].Free - all[1].Free));
                Assert.That(all[i].PerMinute - all[i - 1].PerMinute, Is.LessThan(all[1].PerMinute - all[0].PerMinute));
            }
            // Playable to the end. One jump straight after another needs about 0.88 s.
            Assert.That(all.Min(s => s.Least), Is.GreaterThan(0.9));
            // And then it stays.
            Assert.That(all[11].Gap, Is.EqualTo(all[10].Gap).Within(0.01));
            Assert.That(all[11].PerMinute, Is.EqualTo(all[10].PerMinute).Within(1));
        }

        sealed class Step
        {
            public int Rows, Open, Swipes;
            public double Time, Least = 9;
            public double Gap => Time / Rows;
            public double Free => (double)Open / Rows;
            public double PerMinute => 60 * Swipes / Time;

            public void Add(Step other)
            {
                Rows += other.Rows;
                Open += other.Open;
                Swipes += other.Swipes;
                Time += other.Time;
                Least = Math.Min(Least, other.Least);
            }
        }

        /// <summary>The fewest swipes that get through a trail, row by row, from whichever lane is best.</summary>
        sealed class Swipes
        {
            const int Never = 1 << 20;
            // By lane, on the ground and on a big log.
            int[] ground = { 1, 0, 1 }, top = { Never, Never, Never };
            int least;

            /// <summary>How many more the best way through needs now.</summary>
            public int Cross(Row row)
            {
                int[] nextGround = { Never, Never, Never }, nextTop = { Never, Never, Never };
                for (var to = 0; to < 3; to++)
                {
                    var here = row[to - 1];
                    if (here is Trunk or Boulder or Hazard.Wall) continue;
                    if (here == Hazard.Along)
                    {
                        nextTop[to] = top[to];
                        continue;
                    }
                    var cost = Never;
                    for (var from = 0; from < 3; from++)
                    {
                        cost = Math.Min(cost, top[from] + Math.Abs(to - from));
                        // From the ground a big log cuts off what is beyond it.
                        if (!Enumerable.Range(Math.Min(from, to), Math.Abs(from - to) + 1).Any(lane => row[lane - 1] == Hazard.Along))
                            cost = Math.Min(cost, ground[from] + Math.Abs(to - from));
                    }
                    if (here == Hazard.Ramp) nextTop[to] = cost;
                    else nextGround[to] = cost + (here is Log or Branch ? 1 : 0);
                }
                (ground, top) = (nextGround, nextTop);
                var before = least;
                least = Math.Min(ground.Min(), top.Min());
                return least - before;
            }
        }

        /// <summary>Din chose to keep the first 500 m. The steps may not change a single row there.</summary>
        [Test]
        public void The_first_500_m_are_the_ones_of_rules_11()
        {
            Pace now = new Challenge().Pace(), then = new Challenge { Rules = 11 }.Pace();
            for (var m = 0.0; m <= 500; m += 0.05) Assert.That(now.Seconds(m), Is.EqualTo(then.Seconds(m)));
            var soonest = double.PositiveInfinity;
            var longer = 0;
            for (uint seed = 1; seed <= 3000; seed++)
            {
                Trail trail = new Trail(seed), old = new Trail(seed, new Challenge { Rules = 11 });
                var i = 0;
                for (; old[i].Distance < 500; i++)
                {
                    Row a = trail[i], b = old[i];
                    Assert.That((a.Distance, a.Left, a.Center, a.Right), Is.EqualTo((b.Distance, b.Left, b.Center, b.Right)), $"Seed {seed}, row {i}");
                    // One that begins just before 500 m can end a little later, because its far end is past it.
                    if (a.Length == b.Length) continue;
                    Assert.That(a.Length, Is.EqualTo(b.Length).Within(0.051), $"Seed {seed}, row {i}");
                    longer++;
                }
                while (trail[i].Equals(old[i])) i++;
                soonest = Math.Min(soonest, trail[i].Distance);
            }
            TestContext.WriteLine($"The first row that differs in 3,000 runs is at {soonest:F1} m, {longer} big logs from just before 500 m end 5 cm later");
        }

        /// <summary>From 500 m on, a row that hides the next one or asks for more swipes leaves more time.</summary>
        [Test]
        public void Rows_leave_time_for_what_they_ask()
        {
            static bool Shut(Hazard h) => h is Trunk or Boulder or Hazard.Wall;
            // The swipes from this lane to the nearest way through the next row.
            static int Asks(Row next, int lane) => Enumerable.Range(-1, 3).Where(to => !Shut(next[to]) && next[to] != Hazard.Along)
                .Select(to => Math.Abs(to - lane) + (next[to] is Log or Branch ? 1 : 0)).DefaultIfEmpty(0).Min();
            var least = new[] { 9.0, 9, 9, 9 };
            var hidden = 9.0;
            for (uint seed = 1; seed <= 1000; seed++)
            {
                var trail = new Trail(seed);
                for (var i = 1; trail[i].Distance < 6500; i++)
                {
                    Row a = trail[i - 1], b = trail[i];
                    if (a.Distance < 500) continue;
                    var time = trail.Pace.Seconds(b.Distance) - trail.Pace.Seconds(a.Distance);
                    if (a.Has(Trunk) || a.Has(Boulder)) hidden = Math.Min(hidden, time);
                    var most = Enumerable.Range(-1, 3).Where(lane => !Shut(a[lane])).Max(lane => Asks(b, lane));
                    least[most] = Math.Min(least[most], time);
                }
            }
            TestContext.WriteLine($"At least {hidden:F3} s after a trunk or a boulder, {least[1]:F3} s for one swipe, {least[2]:F3} for two and {least[3]:F3} for three");
            Assert.That(hidden, Is.GreaterThan(1.119));
            Assert.That(least[1], Is.GreaterThan(0.899));
            Assert.That(least[2], Is.GreaterThan(1.099));
            Assert.That(least[3], Is.GreaterThan(1.299).And.LessThan(2));
        }

        /// <summary>He is never kept busy for too long. Whoever takes every free row gets one in time.</summary>
        [Test]
        public void After_a_long_time_without_a_rest_a_breather_comes()
        {
            int breathers = 0, most = 0;
            for (uint seed = 1; seed <= 500; seed++)
            {
                var trail = new Trail(seed);
                var rested = 0;
                for (var i = 1; trail[i].Distance < 6000; i++)
                {
                    if (Enumerable.Range(-1, 3).Any(lane => trail[i][lane] == None && trail[i - 1][lane] == None)) rested = i;
                    else if (trail[i].Distance > 500) most = Math.Max(most, i - rested);
                }
                breathers += trail.Sections.Count(s => s.Pattern == Pattern.Breather || s.Pattern == Pattern.OtherBreather);
                Assert.That(trail.Sections.Where(s => s.Start < 500).All(s => s.Pattern.Since < 12));
            }
            TestContext.WriteLine($"{breathers} breathers on 500 runs of 6,000 m, at most {most} rows without the same lane free twice in a row");
            Assert.That(breathers, Is.GreaterThan(500));
            Assert.That(most, Is.LessThanOrEqualTo(40));
        }

        [Test]
        public void Doing_nothing_does_not_get_far()
        {
            var meters = Enumerable.Range(1, 200).Select(seed =>
            {
                var session = new RunSession(Set, new Trail((uint)seed), 0.07, true);
                while (!session.Over && session.Time < 600) session.Advance(0.1);
                return session.Meters;
            }).OrderBy(m => m).ToArray();
            TestContext.WriteLine($"Without a swipe: median {meters[100]} m, best of 200 {meters[199]} m");
            Assert.That(meters[199], Is.LessThan(400));
        }
    }
}
