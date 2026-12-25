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
                Pace = from == 0 ? pace : new Pace(pace.Speed(pace.Seconds(from)), challenge.TopSpeed, Math.Max(0, challenge.TopAt - from)),
            };
        }

        // From the slowest to the fastest, with a stop wherever the patterns change and one far beyond.
        // The last of an early pattern can meet the first of a late one, so there is a stop just before that.
        static readonly double[] Stretches = { 0, 100, 130, 160, 200, 300, 350, 480, 500, 650, 780, 800, 900, 1000, 3000 };

        /// <summary>The patterns that are picked, and the first boulder, which comes by itself.</summary>
        static readonly Pattern[] Every = Pattern.All.Append(Pattern.First).Append(Pattern.FirstLog).ToArray();

        /// <summary>Whether a trail may start a pattern when its last row was this far in.</summary>
        static bool May(Challenge challenge, Pattern pattern, double here) => pattern == Pattern.First
            ? challenge.Teaches(here) && here < challenge.FirstBoulder + 60
            : pattern == Pattern.FirstLog ? challenge.TeachesLogs(here) && here < challenge.FirstLog + 80
            : challenge.Allows(pattern, here);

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
        static readonly int[] Joins = { 673, 671, 614, 575, 597, 595, 578, 610 };
        // And how many of them are from before the boulders.
        static readonly int[] Old = { 187, 184, 152, 187, 214, 215, 212, 179 };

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
            var tried = new HashSet<string>();
            // One by one, because a few of them take most of the time.
            var pairs = firsts.SelectMany(b => Every.Where(p => Pattern.MayFollow(b, p)).Select(n => (b, n))).ToArray();
            Parallel.ForEach(Partitioner.Create(pairs, true), pair =>
            {
                var (before, next) = pair;
                var met = false;
                var rows = Rows(before).Concat(Rows(next)).ToArray();
                foreach (var from in kind == "steady" ? new[] { 0.0 } : Stretches)
                {
                    // The first was chosen up to a gap earlier, and the next one on its last row.
                    var last = Join(challenge, from, rows, (_, times) => times.Min())[before.Count - 1];
                    last.Distance += from;
                    if (!May(challenge, before, from) && !May(challenge, before, from + Trail.ClearStart)
                        || !May(challenge, next, last.Distance)) continue;
                    met = true;
                    // Every time the trail may leave at the join, with the shortest inside each pattern.
                    for (var i = 0; i < challenge.TimesAfter(last, challenge.Pace(), next[0]).Count; i++)
                    {
                        var course = Join(challenge, from, rows, (row, times) => row != before.Count - 1 ? times.Min()
                            : next == Pattern.First ? challenge.FirstBoulderTime : next == Pattern.FirstLog ? challenge.FirstLogTime : times[i]);
                        // Steps off a log are the same whatever the time between the patterns, so once is enough.
                        var reach = new Reach(Set, course, rows.Length, i == 0, -1, 0, 1);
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
                if (!met) return;
                Interlocked.Increment(ref joins);
                if (before.Since < 10 && next.Since < 10) Interlocked.Increment(ref old);
                lock (tried) tried.Add($"{before} then {next}");
            });
            Assert.That(problems, Is.Empty);
            TestContext.WriteLine($"{firsts.Length} of {Every.Length} patterns, {joins} joins, {old} of them from before the boulders, {courses} joins with gaps, {states} lanes and moves, rows at least {least:F2} s apart");
            if (kind == "steady") Assert.That((old, joins), Is.EqualTo((508, 508)));
            else
            {
                Assert.That((joins, old), Is.EqualTo((Joins[part], Old[part])));
                Assert.That((Joins.Sum(), Old.Sum()), Is.EqualTo((4913, 1530)));
            }
            // Nothing that real trails do may be missing from that.
            for (uint seed = 1; seed <= 3000; seed++)
            {
                var trail = new Trail(seed, challenge);
                for (var i = 0; trail[i].Distance < 1100; i++) { }
                for (var i = 1; i < trail.Sections.Count; i++)
                    if (firsts.Contains(trail.Sections[i - 1].Pattern)) Assert.That(tried, Does.Contain($"{trail.Sections[i - 1].Pattern} then {trail.Sections[i].Pattern}"));
                // A boulder's lane can run on past the next pattern, so whole trails are looked at too.
                for (var i = 0; part == 0 && trail[i].Distance < 1100; i++) Assert.That(trail.RollsInto(i, Set), Is.Null, $"Seed {seed}");
            }
            if (kind == "steady") Assert.That(courses, Is.EqualTo(1440), "Nothing changed for old runs");
        }

        // Every pattern with every gap inside it, in six parts, and how many courses each part tries.
        static readonly int[] Gaps = { 1347, 1167, 753, 1338, 1167, 780 };

        [Test]
        public void Every_pattern_works_with_every_gap_inside_it([Range(0, 5)] int part)
        {
            var problems = new List<string>();
            var courses = 0;
            var some = Part(part, Gaps.Length);
            var all = new List<(Pattern pattern, string kind, double from, int[] picks)>();
            foreach (var pattern in some)
            {
                IEnumerable<int[]> gaps = new[] { new int[0] };
                for (var i = 1; i < pattern.Count; i++) gaps = gaps.SelectMany(g => new[] { 0, 1, 2 }.Select(n => g.Append(n).ToArray())).ToArray();
                foreach (var kind in new[] { "steady", "rising" })
                    foreach (var from in kind == "steady" ? new[] { 0.0 } : Stretches.Where(s => May(Pick(kind), pattern, s)))
                        all.AddRange(gaps.Select(picks => (pattern, kind, from, picks)));
            }
            Parallel.ForEach(Partitioner.Create(all, true), one =>
            {
                var (pattern, kind, from, picks) = one;
                var course = Join(Pick(kind), from, Rows(pattern), (i, times) => times[Math.Min(picks[i], times.Count - 1)]);
                var reach = new Reach(Set, course, pattern.Count, -1, 0, 1);
                Interlocked.Increment(ref courses);
                if (reach.Problem == null) return;
                lock (problems) problems.Add($"{pattern}, {kind}, from {from} m: {reach.Problem}");
            });
            Assert.That(problems, Is.Empty);
            TestContext.WriteLine($"{some.Length} of {Every.Length} patterns, {courses} courses");
            Assert.That(courses, Is.EqualTo(Gaps[part]));
        }

        // The rising ones take longer, so they come in four parts of 25.
        [TestCase("steady", 1, 100)]
        [TestCase("rising", 1, 25)]
        [TestCase("rising", 26, 50)]
        [TestCase("rising", 51, 75)]
        [TestCase("rising", 76, 100)]
        public void A_hundred_seeded_runs_of_a_hundred_sections_have_a_safe_route(string kind, int first, int last)
        {
            int rows = 0, states = 0, played = 0;
            var problems = new List<string>();
            Parallel.For(first, last + 1, seed =>
            {
                var trail = new Trail((uint)seed, Pick(kind));
                var count = RowsIn(trail, 100);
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
                if (session.Sim.Hits > 0 || session.Sim.Count(EventKind.Clear) < count)
                    lock (problems) problems.Add($"The pilot hit something on seed {seed}");
                Interlocked.Increment(ref played);
                Interlocked.Add(ref rows, count);
                Interlocked.Add(ref states, reach.Checked);
            });
            Assert.That(problems, Is.Empty);
            Assert.That(played, Is.EqualTo(last - first + 1));
            TestContext.WriteLine($"{played} seeds, {played * 100:N0} sections, {rows} rows, {states} lanes and moves, all played with no hits");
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
