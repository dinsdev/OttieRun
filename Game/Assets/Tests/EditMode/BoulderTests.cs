using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using NUnit.Framework;
using static OttieRun.Tests.Runs;

namespace OttieRun.Tests
{
    public class BoulderTests
    {
        static readonly MoveSettings Set = new MoveSettings();
        static readonly Challenge Rising = new Challenge();

        static Course At(double speed, params Row[] rows) => new Course(100000, rows) { Pace = new Pace(speed, speed, 0) };

        static Hazard[] Lanes(Row row) => new[] { row.Left, row.Center, row.Right };

        [Test]
        public void It_reaches_its_row_when_Ottie_does()
        {
            var trail = new Trail(3);
            for (var i = 0; trail[i].Distance < 3000; i++)
                foreach (var boulder in trail.Boulders(i))
                {
                    var contact = trail.Pace.Seconds(trail[i].Distance);
                    Assert.That(trail.Place(trail[i], boulder.Lane, contact), Is.EqualTo(trail[i].Distance));
                    Assert.That(trail.Place(trail[i], boulder.Lane, contact - 2), Is.EqualTo(trail[i].Distance + 8).Within(1e-9), "4 m/s toward him");
                    Assert.That(trail.Place(trail[i], boulder.Lane, contact + 1), Is.EqualTo(trail[i].Distance - 4).Within(1e-9));
                }
        }

        /// <summary>What he does and how often the game draws must not move a boulder by a hair.</summary>
        [Test]
        public void Its_place_and_every_hit_follow_only_from_the_clock()
        {
            foreach (var seed in new uint[] { 1, 2, 3, 4 })
            {
                string Play(double frame)
                {
                    var session = new RunSession(Set, new Trail(seed), 0.07);
                    var pilot = new Pilot(seed, 14, 22, 30, 31, 45);
                    while (session.Sim.Tick < 90 * RunSim.Rate)
                    {
                        pilot.Drive(session);
                        session.Advance(frame);
                    }
                    return string.Join("\n", session.Sim.Events.Where(e => e.Tick <= 90 * RunSim.Rate));
                }
                var at60 = Play(1 / 60.0);
                Assert.That(at60, Does.Contain("Hit"));
                foreach (var frame in new[] { 1 / 120.0, 1 / 30.0, 1 / 47.0, 0.1 }) Assert.That(Play(frame), Is.EqualTo(at60));
            }
        }

        [Test]
        public void A_hit_counts_like_any_other()
        {
            var sim = Row(None, Boulder, None).Play();
            var hit = sim.Events.Single(e => e.Kind == EventKind.Hit);
            Assert.That((hit.Hazard, hit.Lane, hit.Row, sim.Hits), Is.EqualTo((Boulder, 0, 0, 1)));
            // The first brings Luna close and the second ends the run.
            var course = At(8, new Row(24, None, Boulder, None), new Row(48, None, Boulder, None));
            var session = new RunSession(Set, course, 0.07, true);
            while (!session.Over && session.Time < 20) session.Advance(1 / 60.0);
            Assert.That(session.Over);
            Assert.That(session.Sim.Hits, Is.EqualTo(2));
        }

        [Test]
        public void A_boulder_beside_a_log_leaves_the_log_to_jump()
        {
            var course = At(8, new Row(24, None, Boulder, Log));
            var jump = new RunSim(Set, course).Play((250, Swipe.Right), (317, Swipe.Up));
            Assert.That(jump.Hits, Is.Zero);
            var stay = new RunSim(Set, course).Play((250, Swipe.Right));
            Assert.That(stay.Events.Single(e => e.Kind == EventKind.Hit).Hazard, Is.EqualTo(Log));
        }

        [Test]
        public void The_lane_it_needs_gets_shorter_with_speed()
        {
            var needs = new List<double>();
            foreach (var speed in Speeds)
            {
                var course = At(speed, new Row(500, None, Boulder, None));
                var way = course.Boulders(0).Single();
                TestContext.WriteLine($"{speed} m/s: in view from {way.Far - way.Meets:F1} m beyond to {way.Meets - way.Near:F1} m before where they meet");
                // It comes into view 110 m ahead and they close in at both speeds together.
                Assert.That(way.Far - way.Meets, Is.EqualTo(4 * 110 / (speed + 4)).Within(1e-6));
                Assert.That(way.Meets - way.Near, Is.EqualTo(4 * 8 / (speed + 4)).Within(1e-6));
                needs.Add(way.Far);
            }
            Assert.That(needs, Is.Ordered.Descending);
            Assert.That(needs[0] - 500, Is.EqualTo(36.7).Within(0.05), "About the 37 m from the Phase 8 review");
        }

        [Test]
        public void The_checker_rejects_a_boulder_that_rolls_into_anything()
        {
            string Problem(double speed, params Row[] rows) => new Reach(Set, At(speed, rows), rows.Length, -1, 0, 1).Problem;
            var boulder = new Row(100, None, Boulder, None);
            // 36.7 m to roll, half a boulder and half a trunk make 38.3.
            Assert.That(Problem(8, boulder, new Row(120, None, None, Log), new Row(138.2, None, Trunk, None)),
                Is.EqualTo("The boulder in row 0 rolls into the Trunk in row 2"));
            Assert.That(Problem(8, boulder, new Row(120, None, None, Log), new Row(138.4, None, Trunk, None)), Is.Null);
            // Faster, it has less way to go.
            Assert.That(Problem(11, boulder, new Row(120, None, None, Log), new Row(138.2, None, Trunk, None)), Is.Null);
            Assert.That(Problem(11, boulder, new Row(130.8, None, Trunk, None)), Does.Contain("rolls into the Trunk"));
            foreach (var kind in new[] { Trunk, Log, Branch })
                Assert.That(Problem(8, boulder, new Row(130, None, kind, None)), Is.EqualTo($"The boulder in row 0 rolls into the {kind} in row 1"));
            // It also stays in view for a moment behind him.
            Assert.That(Problem(8, new Row(97, None, Log, None), boulder), Is.EqualTo("The boulder in row 1 rolls into the Log in row 0"));
            // Beside it there is room for anything, and another boulder in its lane keeps its distance.
            Assert.That(Problem(8, boulder, new Row(120, Trunk, None, Branch)), Is.Null);
            Assert.That(Problem(8, boulder, new Row(115, None, Boulder, None)), Is.Null);
            Assert.That(Problem(8, boulder, new Row(101, None, Boulder, None)), Is.EqualTo("The boulder in row 0 rolls into the Boulder in row 1"));
            // Wider ones would brush what stands beside them.
            var wide = new MoveSettings();
            wide.Boulder.Width = 2.4;
            Assert.That(new Reach(wide, At(8, boulder, new Row(120, Trunk, None, Branch)), 2).Problem, Does.Contain("rolls into the Trunk"));
        }

        [Test]
        public void The_checker_wants_a_way_past_it_from_every_lane()
        {
            string Problem(double speed, params Row[] rows) => new Reach(Set, At(speed, rows), rows.Length, -1, 0, 1).Problem;
            Assert.That(Problem(11, new Row(100, Trunk, Boulder, Trunk)), Does.StartWith("Row 0 has no safe answer"));
            Assert.That(Problem(11, new Row(100, Boulder, Boulder, Boulder)), Does.StartWith("Row 0 has no safe answer"));
            // One in the middle is in the way of the next row until it has reached him.
            Assert.That(Problem(11, new Row(100, None, Boulder, None), new Row(115, Log, None, Log)), Is.EqualTo("Row 1 can only be read 1.36 s ahead"));
            Assert.That(Problem(11, new Row(100, None, Boulder, None), new Row(116.5, Log, None, Log)), Is.Null);
        }

        /// <summary>
        /// Looks at every pair that can be seen, thirty times a second, from the clock alone. It shares nothing
        /// with the rule that makes the trail or the one that checks it.
        /// </summary>
        [Test, Timeout(600000)]
        public void On_a_hundred_long_runs_no_boulder_touches_anything_in_view()
        {
            long looks = 0;
            int boulders = 0;
            var least = double.PositiveInfinity;
            var problems = new List<string>();
            Parallel.For(1, 101, seed =>
            {
                var trail = new Trail((uint)seed);
                var pace = trail.Pace;
                while (trail.Sections.Count <= 100) _ = trail[trail.Sections.LastOrDefault().FirstRow + 6];
                var end = trail.Sections[100].Start;
                int first = 0, met = 0;
                var (count, near) = (0L, double.PositiveInfinity);
                for (var tick = 0; pace.Meters(tick / 30.0) < end; tick++)
                {
                    var clock = tick / 30.0;
                    var he = pace.Meters(clock);
                    while (trail[first].Distance < he - 20) first++;
                    var seen = new List<(double at, int lane, Hazard kind, int row)>();
                    for (var i = first; trail[i].Distance < he + 112; i++)
                        for (var lane = -1; lane <= 1; lane++)
                        {
                            // BigLogTests looks at the big logs the same way.
                            if (Set.Size(trail[i][lane]) == null) continue;
                            var rolled = trail[i][lane] == Boulder ? 4 * (pace.Seconds(trail[i].Distance) - clock) : 0;
                            var at = trail[i].Distance + rolled;
                            var half = Set.Size(trail[i][lane]).Depth / 2;
                            if (at + half > he - 8 && at - half < he + 110) seen.Add((at, lane, trail[i][lane], i));
                        }
                    foreach (var ball in seen.Where(s => s.kind == Boulder))
                        foreach (var other in seen.Where(s => s != ball))
                        {
                            count++;
                            var size = Set.Size(other.kind);
                            var beside = Math.Abs(other.lane - ball.lane) * Set.LaneWidth - (size.Width + 1.6) / 2;
                            var along = Math.Abs(other.at - ball.at) - (size.Depth + 1.6) / 2;
                            if (beside < 0) near = Math.Min(near, along);
                            if (beside < 0 && along < 0)
                                lock (problems) problems.Add($"Seed {seed} at {clock:F2} s: the boulder in row {ball.row} and the {other.kind} in row {other.row}");
                        }
                }
                for (var i = 0; trail[i].Distance < end; i++) met += trail.Boulders(i).Count();
                Interlocked.Add(ref looks, count);
                Interlocked.Add(ref boulders, met);
                lock (problems) least = Math.Min(least, near);
            });
            Assert.That(problems.Take(10), Is.Empty);
            TestContext.WriteLine($"{boulders} boulders on 100 runs of 100 sections, {looks} looks, never closer than {least:F2} m to anything in their lane");
            Assert.That(boulders, Is.GreaterThan(2000));
        }

        [Test]
        public void The_first_of_a_run_comes_alone_in_plain_sight()
        {
            var meets = new List<double>();
            var second = new List<double>();
            for (uint seed = 1; seed <= 3000; seed++)
            {
                var trail = new Trail(seed);
                var i = 0;
                while (!Lanes(trail[i]).Contains(Boulder)) i++;
                var at = trail.Pace.Seconds(trail[i].Distance);
                Assert.That(Lanes(trail[i]), Is.EqualTo(new[] { None, Boulder, None }), "Nothing beside it");
                Assert.That(trail.Sections.Single(s => s.FirstRow == i).Pattern, Is.SameAs(Pattern.First));
                Assert.That(at - trail.Pace.Seconds(trail[i - 1].Distance), Is.GreaterThanOrEqualTo(3), "Clear trail to watch it come");
                Assert.That(trail.Pace.Seconds(trail[i + 1].Distance) - at, Is.GreaterThan(1.5));
                var next = i + 1;
                while (!Lanes(trail[next]).Contains(Boulder)) next++;
                var lane = trail[next].Left == Boulder ? -1 : trail[next].Center == Boulder ? 0 : 1;
                Assert.That(trail.Place(trail[next], lane, at) - trail[i].Distance, Is.GreaterThan(Course.SeenAhead), "No other in view until it has reached him");
                second.Add(trail.Pace.Seconds(trail[next].Distance) - at);
                Assert.That(trail.Sections.Count(s => s.Pattern == Pattern.First), Is.EqualTo(1));
                meets.Add(trail[i].Distance);
            }
            TestContext.WriteLine($"It meets him between {meets.Min():F0} and {meets.Max():F0} m, {meets.Average():F0} on average. The second meets him {second.Min():F1} s later or more, {second.Average():F1} on average");
            Assert.That(meets.Min(), Is.GreaterThan(150));
            Assert.That(meets.Max(), Is.LessThan(230));
        }

        [Test]
        public void Later_ones_keep_coming()
        {
            // By where he meets it: 1,000 to 4,000 m, and from there on.
            var between = new[] { new List<double>(), new List<double>() };
            for (uint seed = 1; seed <= 400; seed++)
            {
                var trail = new Trail(seed);
                double last = 0;
                for (var i = 0; trail[i].Distance < 7000; i++)
                    if (trail.Boulders(i).Any())
                    {
                        var at = trail.Pace.Seconds(trail[i].Distance);
                        if (trail[i].Distance > 1000 && last > 0) between[trail[i].Distance < 4000 ? 0 : 1].Add(at - last);
                        last = at;
                    }
            }
            foreach (var some in between)
            {
                some.Sort();
                TestContext.WriteLine($"A boulder every {some.Average():F1} s on average, half within {some[some.Count / 2]:F1} s, at most {some[^1]:F0} s");
            }
            Assert.That(between[0].Average(), Is.InRange(4, 12));
            // The last steps have fewer rows with a lane to spare for one.
            Assert.That(between[1].Average(), Is.InRange(4, 13));
        }

        /// <summary>Turned to other numbers, rows wait until the boulder's lane is free instead of standing in it.</summary>
        [Test]
        public void Other_numbers_still_leave_it_a_clear_lane()
        {
            foreach (var challenge in new[]
            {
                new Challenge { BoulderSpeed = 9 }, new Challenge { BoulderSpeed = 1.5 }, new Challenge { RowTime = 1.2, ClimbRowTime = 0.8, LastRowTime = 0.7 },
                new Challenge { Speed = 5, ClimbSpeed = 14, SteepSpeed = 14, LastSpeed = 14, ClimbAt = 400, FirstBoulder = 0 },
                new Challenge { Speed = 5, ClimbSpeed = 14, SteepSpeed = 14, LastSpeed = 14, ClimbAt = 100, FirstBoulder = 0 },
                new Challenge { BoulderSpeed = 1, Ahead = 5000 }, new Challenge { BoulderSpeed = 1, Speed = 6, ClimbSpeed = 14, SteepSpeed = 14, LastSpeed = 14, ClimbAt = 50 },
            })
                for (uint seed = 1; seed <= 40; seed++)
                {
                    var trail = new Trail(seed, challenge);
                    for (var i = 0; i < 300; i++)
                    {
                        Assert.That(trail.RollsInto(i, Set), Is.Null, $"Seed {seed}");
                        foreach (var boulder in trail.Boulders(i))
                        {
                            Assert.That(boulder.Near, Is.LessThan(boulder.Meets));
                            Assert.That(boulder.Far, Is.InRange(boulder.Meets + 1, boulder.Meets + Course.SeenAhead));
                        }
                    }
                }
        }
    }
}
