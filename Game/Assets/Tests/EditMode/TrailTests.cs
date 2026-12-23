using System;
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
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Branch = Hazard.Branch;
        static readonly MoveSettings Set = new MoveSettings();

        /// <summary>Two patterns with chosen gaps, starting on clear ground.</summary>
        static Course Join(IReadOnlyList<Row> rows, IReadOnlyList<double> gaps)
        {
            var placed = rows.ToArray();
            placed[0].Distance = Trail.ClearStart;
            for (var i = 1; i < placed.Length; i++) placed[i].Distance = placed[i - 1].Distance + gaps[i - 1];
            return new Course(100000, placed);
        }

        static Row[] Rows(Pattern p) => Enumerable.Range(0, p.Count).Select(i => p[i]).ToArray();

        /// <summary>Put the failing seed, sections and swipes where the next person can find them.</summary>
        static string Save(Reach reach, string name)
        {
            Directory.CreateDirectory("Logs");
            var path = Path.Combine("Logs", $"Failed-route-{name}.csv");
            File.WriteAllText(path, reach.Report());
            return $"{reach.Problem}. Saved to Game/{path}";
        }

        [Test]
        public void Every_allowed_join_has_a_safe_route_from_all_three_lanes()
        {
            int joins = 0, courses = 0, states = 0;
            var problems = new List<string>();
            Parallel.ForEach(Pattern.All, before =>
            {
                foreach (var next in Pattern.All.Where(p => Pattern.MayFollow(before, p)))
                {
                    Interlocked.Increment(ref joins);
                    var rows = Rows(before).Concat(Rows(next)).ToArray();
                    // Every gap the trail may put at the join, with the shortest inside each pattern.
                    foreach (var join in Trail.GapsAfter(rows[before.Count - 1]))
                    {
                        var gaps = rows.Take(rows.Length - 1).Select((r, i) =>
                            i == before.Count - 1 ? join : Trail.GapsAfter(r).Min()).ToArray();
                        var reach = new Reach(Set, Join(rows, gaps), rows.Length, -1, 0, 1);
                        if (reach.Problem != null)
                            lock (problems) problems.Add($"{before} then {next} at {join} m: {reach.Report()}");
                        Interlocked.Increment(ref courses);
                        Interlocked.Add(ref states, reach.Checked);
                    }
                }
            });
            Assert.That(problems, Is.Empty);
            TestContext.WriteLine($"{Pattern.All.Count} patterns, {joins} joins, {courses} joins with gaps, {states} lanes and moves");
            Assert.That(joins, Is.GreaterThan(400));
        }

        [Test]
        public void Every_pattern_works_with_every_gap_inside_it()
        {
            foreach (var pattern in Pattern.All)
            {
                var rows = Rows(pattern);
                IEnumerable<double[]> all = new[] { new double[0] };
                foreach (var row in rows.Take(rows.Length - 1))
                    all = all.SelectMany(g => Trail.GapsAfter(row).Select(n => g.Append(n).ToArray())).ToArray();
                foreach (var gaps in all)
                    Assert.That(new Reach(Set, Join(rows, gaps), rows.Length, -1, 0, 1).Problem, Is.Null, $"{pattern}");
            }
        }

        [Test]
        public void A_hundred_seeded_runs_of_a_hundred_sections_have_a_safe_route()
        {
            int rows = 0, states = 0, played = 0;
            var problems = new List<string>();
            Parallel.For(1, 101, seed =>
            {
                var trail = new Trail((uint)seed);
                var count = RowsIn(trail, 100);
                var reach = new Reach(Set, trail, count);
                if (reach.Problem != null)
                    lock (problems) problems.Add(Save(reach, $"seed-{seed}"));
                // Then play it through once, start to finish, as one unbroken run.
                var session = new RunSession(Set, trail, 0.07, true);
                var pilot = new Pilot(Set, (uint)seed);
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
            Assert.That(played, Is.EqualTo(100));
            TestContext.WriteLine($"100 seeds, 10,000 sections, {rows} rows, {states} lanes and moves, all played with no hits");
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
            var (seed, swipes) = Trace.ReadRun(File.ReadAllText(path));
            File.Delete(path);
            Assert.That(seed, Is.EqualTo(4u));
            Assert.That(swipes, Is.EqualTo(reach.Steps));
            // The saved file is enough to stand Ottie in front of the same row again.
            var again = new RunSim(broken, new Trail(seed.Value));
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
        public void The_mix_stays_the_same_from_start_to_finish()
        {
            var early = new Mix();
            var late = new Mix();
            for (uint seed = 1; seed <= 200; seed++)
            {
                var trail = new Trail(seed);
                for (var i = 1; i < 400; i++)
                {
                    var gap = trail[i].Distance - trail[i - 1].Distance;
                    Assert.That(Trail.GapsAfter(trail[i - 1]), Does.Contain(gap));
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
            Assert.That(late.Gap / Set.Speed, Is.EqualTo(2).Within(0.1), "A decision about every two seconds");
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
