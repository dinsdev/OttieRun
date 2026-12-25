using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using NUnit.Framework;

namespace OttieRun.Tests
{
    /// <summary>Every way on and off a big log, and what the checker and the pilot make of them.</summary>
    public class BigLogTests
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Branch = Hazard.Branch,
            Boulder = Hazard.Boulder, Ramp = Hazard.Ramp, Wall = Hazard.Wall, Along = Hazard.Along;
        static readonly MoveSettings Set = new MoveSettings();
        static readonly double[] Speeds = Runs.Speeds;

        // The big log starts here and is this long unless a test says otherwise.
        const double Start = 60, Long = 20;

        static Course At(double speed, params Row[] rows)
        {
            for (var i = 0; i < rows.Length; i++)
                if (rows[i].Length == 0 && (rows[i].Has(Ramp) || rows[i].Has(Wall))) rows[i].Length = Long;
            return new Course(100000, rows) { Pace = new Pace(speed, speed, 0) };
        }

        static Course One(double speed, Hazard left, Hazard center, Hazard right) => At(speed, new Row(Start, left, center, right));

        /// <summary>The tick on which he has run this far.</summary>
        static int When(Course course, double meters) => (int)Math.Round(course.Pace.Seconds(meters) * RunSim.Rate);

        /// <summary>Play until he is this far, with swipes given by the distance they are made at.</summary>
        static RunSim Run(Course course, double until, params (double at, Swipe swipe)[] swipes)
        {
            var sim = new RunSim(Set, course);
            On(sim, until, null, swipes);
            return sim;
        }

        static void On(RunSim sim, double until, Action<RunSim> look, params (double at, Swipe swipe)[] swipes)
        {
            var next = 0;
            while (sim.Distance() < until)
            {
                while (next < swipes.Length && swipes[next].at <= sim.Distance()) sim.Apply(swipes[next++].swipe);
                sim.Step();
                look?.Invoke(sim);
            }
        }

        static int First(RunSim sim, EventKind kind) => sim.Events.First(e => e.Kind == kind).Tick;

        [Test]
        public void The_ground_follows_from_place_and_distance_alone()
        {
            var course = At(8, new Row(Start, Ramp, None, Wall));
            double Ground(double x, double along) => course.Ground(Set, x, Start + along);
            Assert.That(Ground(-2, -0.01), Is.Zero);
            Assert.That(Ground(-2, 1.5), Is.EqualTo(0.5).Within(1e-9), "Halfway up the ramp");
            Assert.That(Ground(-2, 3), Is.EqualTo(1).Within(1e-12), "It meets the top exactly");
            Assert.That(Ground(-2, 2.999999), Is.EqualTo(1).Within(1e-6));
            Assert.That(Ground(2, 0.01), Is.EqualTo(1), "The blunt end has its full height at once");
            Assert.That(Ground(2, Long), Is.EqualTo(1));
            Assert.That(Ground(2, Long + 0.01), Is.Zero);
            Assert.That(Ground(0, 10), Is.Zero);
            Assert.That((Ground(-1.26, 10), Ground(-1.24, 10)), Is.EqualTo((1.0, 0.0)));
            Assert.That(course.LaneGround(Set, -1, Start + 10), Is.EqualTo(1), "By lane");
            // It never drops on the way up and never gets steeper than a runner can take.
            for (var s = 0.0; s < 3; s += 0.01)
                Assert.That(Set.BigLog.Rise(s + 0.01) - Set.BigLog.Rise(s), Is.InRange(0, 0.0042));
            // Two side by side hold him over the crack between them. The lower one counts.
            var twins = At(8, new Row(Start, Wall, Ramp, None));
            Assert.That(twins.Ground(Set, -1.0, Start + 10), Is.EqualTo(1));
            Assert.That(twins.Ground(Set, -1.0, Start + 1.5), Is.EqualTo(0.5).Within(1e-9));
        }

        [Test]
        public void A_trail_tells_the_ground_anywhere_in_any_order()
        {
            var (far, near) = (new Trail(5), new Trail(5));
            var spots = Enumerable.Range(0, 6000).Select(i => i * 0.7).ToArray();
            var forward = spots.Select(s => near.Ground(Set, 0, s)).ToArray();
            var backward = spots.Reverse().Select(s => far.Ground(Set, 0, s)).Reverse().ToArray();
            Assert.That(backward, Is.EqualTo(forward));
            Assert.That(forward.Count(g => g > 0), Is.GreaterThan(40));
        }

        [Test]
        public void He_runs_up_the_ramp_and_off_the_end_without_a_hit([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Ramp, None);
            var sim = new RunSim(Set, course);
            On(sim, Start + Long, s =>
            {
                if (s.Distance() <= Start + Long) Assert.That(s.Lift(), Is.EqualTo(course.Ground(Set, 0, s.Distance())).Within(1e-9), "His feet stay on it");
            });
            Assert.That(sim.Count(EventKind.Land), Is.Zero);
            On(sim, Start + Long + 15, null);
            Assert.That(sim.Hits, Is.Zero);
            Assert.That(sim.Count(EventKind.Clear), Is.EqualTo(1));
            Assert.That(First(sim, EventKind.Land) - First(sim, EventKind.Fall), Is.EqualTo(52).Within(1), "0.43 s for one meter");
            Assert.That(sim.Lift(), Is.Zero);
        }

        [Test]
        public void A_jump_lasts_as_long_on_a_ramp_and_on_the_top_as_on_the_trail([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Ramp, None);
            for (var at = Start - 8; at < Start + Long - 0.72 * speed - 0.1; at += 0.13)
            {
                var sim = Run(course, at + speed, (at, Swipe.Up));
                Assert.That(First(sim, EventKind.Land) - First(sim, EventKind.Jump), Is.EqualTo(86), $"Jump at {at - Start:F2}");
                Assert.That(sim.Hits, Is.Zero);
            }
        }

        [Test]
        public void A_jump_off_the_end_and_a_slide_over_it_both_come_down_safely([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Ramp, None);
            var jump = Run(course, Start + Long + 15, (Start + Long - 0.2, Swipe.Up));
            Assert.That(First(jump, EventKind.Land) - First(jump, EventKind.Jump), Is.InRange(97, 99), "0.1 s longer than on the trail");
            Assert.That(jump.Hits, Is.Zero);
            var slide = Run(course, Start + Long + 15, (Start + Long - 2, Swipe.Down));
            Assert.That((slide.Hits, slide.Count(EventKind.Fall)), Is.EqualTo((0, 1)));
        }

        [Test]
        public void A_swipe_while_he_falls_off_works_at_once([ValueSource(nameof(Speeds))] double speed, [Values] bool today)
        {
            var course = One(speed, None, Ramp, None);
            // On the trail an early swipe may do nothing. In a fall every swipe counts.
            if (today) course.SwipeAhead = new Challenge().SwipeAhead;
            foreach (var side in new[] { false, true })
                for (var wait = 1; wait < 45; wait++)
                    foreach (var swipe in new[] { Swipe.Up, Swipe.Down })
                    {
                        var sim = new RunSim(Set, course);
                        On(sim, Start + Long - (side ? 8 : 0.1), null);
                        if (side) sim.Apply(Swipe.Left);
                        while (sim.Count(EventKind.Fall) == 0) sim.Step();
                        for (var i = 0; i < wait; i++) sim.Step();
                        var (tick, height) = (sim.Tick, sim.Lift());
                        sim.Apply(swipe);
                        double highest = 0, steepest = 0;
                        while (sim.Pose != Pose.Run)
                        {
                            var before = sim.Lift();
                            sim.Step();
                            highest = Math.Max(highest, sim.Lift());
                            steepest = Math.Max(steepest, before - sim.Lift());
                            Assert.That(sim.Lift(), Is.GreaterThanOrEqualTo(0));
                        }
                        var name = $"{swipe} {wait} ticks into the fall, by the side {side}";
                        // A jump and a slide take 86 ticks on the trail.
                        Assert.That(sim.Tick - tick, Is.InRange(86, 86 + 13), name);
                        Assert.That(highest, swipe == Swipe.Up ? Is.EqualTo(height + Set.JumpHeight).Within(0.001) : Is.LessThan(height), name);
                        Assert.That(steepest, Is.LessThan(0.18), name);
                        Assert.That(sim.Count(swipe == Swipe.Up ? EventKind.Jump : EventKind.Slide), Is.EqualTo(1), name);
                        Assert.That((sim.Hits, sim.Lift()), Is.EqualTo((0, 0.0)), name);
                    }
        }

        [Test]
        public void The_checker_finds_a_drop_off_the_side_that_takes_too_long()
        {
            // With a drop as slow as any other fall he can not get past the log beside the big one.
            Reach With(double late, uint seed)
            {
                var set = new MoveSettings();
                set.BigLog.Late = late;
                return new Reach(set, new Trail(seed), 25);
            }
            Assert.That(With(9, 3).Problem, Does.EndWith("after he left a big log by its side"));
            for (uint seed = 1; seed <= 20; seed++) Assert.That(With(Set.BigLog.Late, seed).Problem, Is.Null, $"Seed {seed}");

            // The swipes that showed it first.
            foreach (var swipe in new[] { Swipe.Down, Swipe.Up })
            {
                var trail = new Trail(2);
                var sim = new RunSim(Set, trail);
                while (sim.Tick < 4701) sim.Step();
                sim.Apply(Swipe.Left);
                while (sim.Tick < 4736) sim.Step();
                sim.Apply(swipe);
                var hits = sim.Hits;
                while (sim.Pose != Pose.Run) sim.Step();
                Assert.That(trail[18].Left, Is.EqualTo(Log));
                sim.Apply(Swipe.Up);
                while (sim.NextRow <= 18) sim.Step();
                Assert.That(sim.Hits, Is.EqualTo(hits), $"{swipe}, then a jump as soon as he is on his feet");
            }
        }

        [Test]
        public void He_can_leave_by_the_side_without_a_hit([ValueSource(nameof(Speeds))] double speed)
        {
            foreach (var kind in new[] { Ramp, Wall })
                foreach (var way in new[] { Swipe.Left, Swipe.Right })
                    for (var at = 4.0; at < Long; at += 0.31)
                    {
                        var sim = kind == Ramp ? Run(One(speed, None, Ramp, None), Start + Long + 12, (Start + at, way))
                            : Run(One(speed, None, Wall, None), Start + Long + 12, (Start + at, way));
                        Assert.That(sim.Hits, Is.EqualTo(kind == Ramp ? 0 : 1), "Only the blunt end cost him anything");
                        Assert.That((sim.Lift(), sim.TargetLane, sim.Pose), Is.EqualTo((0.0, way == Swipe.Left ? -1 : 1, Pose.Run)));
                    }
        }

        [Test]
        public void He_can_turn_back_on_top_at_any_moment_before_he_drops([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Ramp, None);
            int kept = 0, bumped = 0;
            for (var wait = 1; wait <= 60; wait++)
            {
                var sim = new RunSim(Set, course);
                sim.Go(When(course, Start + 5));
                sim.Apply(Swipe.Right);
                sim.Go(wait);
                sim.Apply(Swipe.Left);
                sim.Go(70);
                if (sim.Hits == 0)
                {
                    Assert.That(sim.Lift(), Is.EqualTo(1).Within(1e-9), $"Back on top after {wait} ticks");
                    Assert.That(bumped, Is.Zero, "Late swipes are the ones that bump");
                    kept++;
                }
                else
                {
                    Assert.That((sim.TargetLane, sim.Hits), Is.EqualTo((1, 1)));
                    bumped++;
                }
            }
            TestContext.WriteLine($"{speed} m/s: back on top up to {kept} ticks after he left");
            Assert.That(kept, Is.InRange(20, 40));
        }

        [Test]
        public void The_side_is_one_hit_and_puts_him_back_in_his_lane([ValueSource(nameof(Speeds))] double speed)
        {
            foreach (var kind in new[] { Ramp, Wall })
            {
                var course = One(speed, None, kind, None);
                for (var at = Start + 2; at < Start + Long - 4; at += 0.37)
                {
                    var sim = new RunSim(Set, course);
                    var deepest = double.PositiveInfinity;
                    On(sim, Start + Long + 8, s =>
                    {
                        if (s.Distance() > Start && s.Distance() < Start + Long) deepest = Math.Min(deepest, Math.Abs(s.X));
                    }, (Start - 10, Swipe.Right), (at, Swipe.Left));
                    Assert.That((sim.Hits, sim.TargetLane, sim.X), Is.EqualTo((1, 1, 2.0)), $"{kind} at {at - Start:F2}");
                    Assert.That(sim.Count(EventKind.Bump), Is.EqualTo(1));
                    Assert.That(deepest, Is.GreaterThanOrEqualTo(1), "His body never gets into the wood");
                    var hit = sim.Events.Single(e => e.Kind == EventKind.Hit);
                    Assert.That((hit.Lane, hit.Row, hit.Hazard), Is.EqualTo((0, 0, kind)));
                    // Again and again into the same log is still one mistake.
                    var stubborn = Run(course, Start + Long, (Start - 10, Swipe.Right), (at, Swipe.Left), (at + 0.3 * speed, Swipe.Left), (at + speed, Swipe.Left));
                    Assert.That(stubborn.Hits, Is.EqualTo(1));
                }
            }
        }

        [Test]
        public void The_foot_of_the_ramp_lets_him_on_from_the_side([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Ramp, None);
            double last = double.NaN;
            var bumped = false;
            for (var at = Start - 6; at < Start + 3; at += 0.02)
            {
                var sim = new RunSim(Set, course);
                var low = 0.0;
                On(sim, Start + 9, s => low = Math.Max(low, course.Ground(Set, s.X, s.Distance()) - s.Lift()), (Start - 15, Swipe.Right), (at, Swipe.Left));
                if (sim.Count(EventKind.Bump) == 0)
                {
                    Assert.That(bumped, Is.False, "Once it is too high it stays too high");
                    Assert.That(sim.Hits, Is.Zero);
                    Assert.That(sim.Lift(), Is.EqualTo(1).Within(1e-9));
                    Assert.That(low, Is.LessThan(0.31), "He steps up no more than this");
                    last = at - Start;
                }
                else bumped = true;
            }
            TestContext.WriteLine($"{speed} m/s: a swipe up to {-last:F2} m before the ramp still gets him on");
            Assert.That(last, Is.InRange(-0.6, 0.1));
        }

        [Test]
        public void The_blunt_end_is_one_hit_and_leaves_him_on_top([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Wall, None);
            var sim = Run(course, Start + 6);
            Assert.That((sim.Hits, sim.Lift(), sim.Pose), Is.EqualTo((1, 1.0, Pose.Run)));
            Assert.That(sim.Events.Single(e => e.Kind == EventKind.Hit).Hazard, Is.EqualTo(Wall));
            // Whatever he is doing when he gets there.
            for (var before = 0; before < 130; before++)
                foreach (var swipe in new[] { Swipe.Up, Swipe.Down })
                {
                    var busy = new RunSim(Set, course);
                    busy.Go(When(course, Start) - before);
                    busy.Apply(swipe);
                    busy.Go(before + 30);
                    Assert.That(busy.Hits, Is.EqualTo(1), $"{swipe} {before} ticks before: a jump does not reach the top");
                    On(busy, Start + Long - 0.1, null);
                    Assert.That((busy.Hits, busy.Lift()), Is.EqualTo((1, 1.0)));
                }
        }

        /// <summary>Swipes into or out of the lane of a blunt end, at every moment around it.</summary>
        [Test]
        public void Nothing_near_the_blunt_end_costs_more_than_one_hit([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, None, Wall, None);
            var seen = new HashSet<string>();
            for (var from = -1; from <= 1; from++)
                foreach (var way in new[] { Swipe.Left, Swipe.Right })
                    for (var tick = -60; tick < 60; tick++)
                        foreach (var jump in new int?[] { null, -30, -15, -5, 5 })
                        {
                            var sim = new RunSim(Set, course);
                            if (from != 0) sim.Apply(from < 0 ? Swipe.Left : Swipe.Right);
                            var (at, up) = (When(course, Start) + tick, When(course, Start) + tick + (jump ?? 9999));
                            var last = 0.0;
                            while (sim.Distance() < Start + Long + 12)
                            {
                                if (sim.Tick == at) sim.Apply(way);
                                if (sim.Tick == up) sim.Apply(Swipe.Up);
                                sim.Step();
                                if (sim.Lift() - last > 0.14) Assert.Fail($"He rose {sim.Lift() - last:F2} m in one tick");
                                last = sim.Lift();
                                Inside(sim, course);
                            }
                            Assert.That(sim.Hits, Is.LessThan(2));
                            Assert.That(sim.Lift(), Is.Zero.Or.GreaterThan(0));
                            seen.Add(string.Join(" ", sim.Events.Where(e => e.Kind is EventKind.Climb or EventKind.Bump or EventKind.Fall or EventKind.Hit).Select(e => e.Kind)));
                        }
            TestContext.WriteLine($"{speed} m/s: " + string.Join(", ", seen.Select(s => s == "" ? "nothing" : s)));
        }

        /// <summary>
        /// He may be on a log, over it or beside it. The middle of his body never runs along inside it. When
        /// he drops onto the edge he is up to 0.45 m under the top, and out of it again within a tenth of a second.
        /// </summary>
        static void Inside(RunSim sim, Course course)
        {
            var under = course.Ground(Set, sim.X, sim.Distance());
            if (sim.Pose == Pose.Climb || under - sim.Lift() < 0.45) return;
            Assert.Fail($"At {sim.Distance() - Start:F2} m he is {under - sim.Lift():F2} m inside the wood in {sim.Pose}, x {sim.X:F2}");
        }

        [Test]
        public void Any_swipes_at_all_keep_him_out_of_the_wood_and_off_a_second_hit([Values] bool today)
        {
            var hits = 0;
            Parallel.For(0, 3000, seed =>
            {
                var random = new Random(seed);
                var speed = 8 + 5 * random.NextDouble();
                var kinds = new[] { None, Ramp, Wall };
                Row first;
                do first = new Row(Start, kinds[random.Next(3)], kinds[random.Next(3)], kinds[random.Next(3)]);
                while (!first.Has(Ramp) && !first.Has(Wall));
                var course = At(speed, first);
                if (today) course.SwipeAhead = new Challenge().SwipeAhead;
                var sim = new RunSim(Set, course);
                var last = 0.0;
                var under = 0;
                while (sim.Distance() < Start + Long + 12)
                {
                    if (random.Next(14) == 0) sim.Apply((Swipe)random.Next(4));
                    sim.Step();
                    if (sim.Lift() - last > 0.14) Assert.Fail($"Seed {seed}: he rose {sim.Lift() - last:F2} m in one tick");
                    // A swipe while he falls brings him down faster than a jump does.
                    if (last - sim.Lift() > 0.18) Assert.Fail($"Seed {seed}: he dropped {last - sim.Lift():F2} m in one tick");
                    last = sim.Lift();
                    Inside(sim, course);
                    under = sim.Pose != Pose.Climb && course.Ground(Set, sim.X, sim.Distance()) - sim.Lift() > 0.01 ? under + 1 : 0;
                    if (under > 12) Assert.Fail($"Seed {seed}: under the top for {under} ticks");
                    if (Math.Abs(sim.X) > 2 + 1e-9) Assert.Fail($"Seed {seed} left the trail");
                }
                Interlocked.Add(ref hits, sim.Hits);
                // They start in one row, so they are one mistake, however many of them he touches.
                Assert.That(sim.Hits, Is.LessThan(2), $"Seed {seed}");
                Assert.That(sim.Lift(), Is.GreaterThanOrEqualTo(0));
            });
            TestContext.WriteLine($"{hits} hits in 3,000 runs");
        }

        /// <summary>
        /// He is about to land on a big log and a swipe waits. Then he bumps into its side instead, and has further
        /// to fall. A newer swipe is early again, but it still takes the place of the one that waits.
        /// </summary>
        [Test]
        public void The_newest_swipe_wins_after_a_bump([ValueSource(nameof(Speeds))] double speed,
            [Values(Swipe.Up, Swipe.Down)] Swipe waits, [Values(Swipe.Up, Swipe.Down)] Swipe newest)
        {
            var early = 0;
            var ahead = new Challenge().SwipeAhead;
            for (var dodge = 0; dodge < 80; dodge++)
                for (var wait = dodge; wait < 86; wait++)
                {
                    var course = One(speed, Wall, None, None);
                    course.SwipeAhead = ahead;
                    var sim = Run(course, Start + 3);
                    sim.Apply(Swipe.Up);
                    sim.Go(dodge);
                    sim.Apply(Swipe.Left);
                    sim.Go(wait - dodge);
                    sim.Apply(waits);
                    while (sim.Pose == Pose.Jump && sim.Count(EventKind.Bump) == 0) sim.Step();
                    // If he lands on the same tick, the one that waited has already begun.
                    if (sim.Pose != Pose.Jump || sim.Count(EventKind.Held) == 0 || sim.Count(EventKind.Land) > 0 || sim.AirLeft <= ahead + 0.01) continue;
                    early++;
                    sim.Apply(newest);
                    while (sim.Count(EventKind.Land) == 0) sim.Step();
                    Assert.That(sim.Pose, Is.EqualTo(newest == Swipe.Up ? Pose.Jump : Pose.Slide), $"Dodge after {dodge} ticks, the first after {wait}");
                }
            TestContext.WriteLine($"{early} times");
            Assert.That(early, Is.GreaterThan(0));
        }

        /// <summary>However high he is when he meets the blunt end, he goes up once and comes down once.</summary>
        [Test]
        public void A_scramble_that_begins_in_the_air_ends_on_the_top([ValueSource(nameof(Speeds))] double speed)
        {
            for (var before = 0.0; before < 0.8; before += 0.01)
            {
                var course = One(speed, None, Wall, None);
                var sim = new RunSim(Set, course);
                var last = 0.0;
                On(sim, Start + Long - 1, s =>
                {
                    for (var part = 0.0; part < 1; part += 0.25)
                    {
                        var lift = s.Lift(part / RunSim.Rate);
                        Assert.That(Math.Abs(lift - last), Is.LessThan(0.08), $"Jump {before:F2} s before, {s.Distance() - Start:F2} m along");
                        last = lift;
                    }
                }, (Start - before * speed, Swipe.Up));
                Assert.That(sim.Count(EventKind.Fall), Is.Zero, $"Jump {before:F2} s before");
                Assert.That((sim.Lift(), sim.Hits), Is.EqualTo((1.0, sim.Count(EventKind.Climb))));
            }
        }

        /// <summary>A bump sends him back to where he came from, and what is there comes too soon for a person to answer.</summary>
        [Test]
        public void A_bump_and_what_he_meets_before_he_can_react_count_once([ValueSource(nameof(Speeds))] double speed)
        {
            foreach (var kind in new[] { Trunk, Log, Branch })
            {
                var second = Start + 1.14 * speed;
                var course = At(speed, new Row(Start, Wall, None, None), new Row(second, Along, kind, None));
                var worst = 0;
                for (var tick = When(course, Start + 2); tick < When(course, second) + 20; tick++)
                {
                    var sim = new RunSim(Set, course);
                    sim.Go(tick);
                    sim.Apply(Swipe.Left);
                    // Half a second after the bump he does the right thing.
                    while (sim.Distance() < second + 6)
                    {
                        sim.Step();
                        var bump = sim.Events.FindIndex(e => e.Kind == EventKind.Bump);
                        if (bump < 0 || sim.Tick != sim.Events[bump].Tick + 60) continue;
                        sim.Apply(kind == Trunk ? Swipe.Right : kind == Log ? Swipe.Up : Swipe.Down);
                    }
                    worst = Math.Max(worst, sim.Hits);
                }
                Assert.That(worst, Is.EqualTo(1), $"{kind}");
            }
        }

        [Test]
        public void A_hit_on_a_log_does_not_shield_him_from_the_next_row([ValueSource(nameof(Speeds))] double speed)
        {
            var course = At(speed, new Row(Start, Wall, None, None), new Row(Start + 1.14 * speed, Along, Trunk, None));
            var sim = Run(course, Start + 15, (Start + 0.3, Swipe.Left));
            Assert.That(sim.Hits, Is.EqualTo(2), "He had most of a second");
        }

        /// <summary>Whoever trips on the trunk beside a log and then runs into the log has made one mistake.</summary>
        [Test]
        public void A_trunk_and_the_log_beside_it_count_once([ValueSource(nameof(Speeds))] double speed, [Values(Ramp, Wall)] Hazard end)
        {
            var course = One(speed, None, end, Trunk);
            for (var tick = When(course, Start + 1); tick < When(course, Start + Long); tick += 3)
            {
                var sim = new RunSim(Set, course);
                sim.Apply(Swipe.Right);
                sim.Go(tick);
                Assert.That(sim.Hits, Is.EqualTo(1));
                sim.Apply(Swipe.Left);
                sim.Go(60);
                Assert.That(sim.Hits, Is.EqualTo(1), $"Swiped {sim.Distance() - Start:F1} m along");
            }
        }

        /// <summary>A jump out over the edge and back again does not carry him up through the wood for nothing.</summary>
        [Test]
        public void Nobody_gets_up_the_blunt_end_without_a_hit([Values(0, 1)] int lane)
        {
            const double speed = 9.5;
            var course = lane == 0 ? One(speed, None, Wall, None) : One(speed, None, None, Wall);
            var face = When(course, Start);
            var ready = new RunSim(Set, course);
            if (lane == 0) ready.Apply(Swipe.Left);
            ready.Go(face - 100);
            int free = 0, all = 0;
            for (var jump = -84; jump < -20; jump++)
                for (var over = -45; over < -8; over++)
                    for (var back = over + 6; back < 0; back++)
                    {
                        var sim = ready.Fork();
                        while (sim.Tick < face + 12)
                        {
                            if (sim.Tick == face + jump) sim.Apply(Swipe.Up);
                            if (sim.Tick == face + over) sim.Apply(Swipe.Right);
                            if (sim.Tick == face + back) sim.Apply(Swipe.Left);
                            sim.Step();
                            var under = course.Ground(Set, sim.X, sim.Distance()) - sim.Lift();
                            if (sim.Hits == 0) Assert.That(under, Is.LessThan(Set.BigLog.StepFalling + 0.03), $"Jump {jump}, over {over}, back {back}");
                        }
                        all++;
                        if (sim.Hits == 0) free++;
                    }
            TestContext.WriteLine($"{free} of {all} without a hit, all of them past the log or above its edge");
        }

        [Test]
        public void Big_logs_are_written_down_whole_and_never_blunt_side_by_side()
        {
            Assert.That(() => new Pattern("Good", "RWT", "==L"), Throws.Nothing);
            foreach (var rows in new[] { new[] { "=TT", "T.T" }, new[] { "R..", "T.." }, new[] { "..R" }, new[] { ".WW", ".==" } })
                Assert.That(() => new Pattern("Bad", rows), Throws.ArgumentException, string.Join(" ", rows));
        }

        [Test]
        public void He_crosses_from_one_top_to_the_other_with_two_swipes([ValueSource(nameof(Speeds))] double speed)
        {
            var course = One(speed, Ramp, None, Ramp);
            var last = 0;
            for (var between = 1; between < 50; between++)
            {
                var sim = new RunSim(Set, course);
                sim.Apply(Swipe.Left);
                sim.Go(When(course, Start + 6));
                sim.Apply(Swipe.Right);
                sim.Go(between);
                sim.Apply(Swipe.Right);
                sim.Go(60);
                if (sim.Hits > 0) continue;
                Assert.That((sim.Lift(), sim.TargetLane), Is.EqualTo((1.0, 1)));
                Assert.That(last, Is.EqualTo(between - 1), "Every quicker one works too");
                last = between;
            }
            TestContext.WriteLine($"{speed} m/s: the second swipe may come {last} ticks after the first");
            Assert.That(last, Is.GreaterThanOrEqualTo(24), "Until he has settled in the middle lane");
        }

        [Test]
        public void The_checker_tells_apart_who_is_on_top_and_who_is_not()
        {
            var course = One(8, Ramp, None, None);
            RunSim Jumper(bool top)
            {
                var sim = new RunSim(Set, course);
                if (top) sim.Apply(Swipe.Left);
                sim.Go(When(course, Start + 8));
                sim.Apply(Swipe.Up);
                if (top) sim.Apply(Swipe.Right);
                sim.Go(40);
                return sim;
            }
            var (high, low) = (Jumper(true), Jumper(false));
            Assert.That((high.X, high.TargetLane, high.Pose), Is.EqualTo((low.X, low.TargetLane, low.Pose)));
            Assert.That(high.Lift() - low.Lift(), Is.EqualTo(1).Within(1e-9));
            Assert.That(high.State, Is.Not.EqualTo(low.State));
        }

        static string Problem(double speed, params Row[] rows) => new Reach(Set, At(speed, rows), rows.Length, -1, 0, 1).Problem;

        [Test]
        public void The_checker_follows_him_on_top_and_beside_it()
        {
            Row Tail(double at, Hazard left, Hazard center, Hazard right) => new Row(at, left, center, right);
            // The only way is over the top.
            Assert.That(Problem(8, new Row(Start, Trunk, Ramp, Trunk), Tail(Start + 16, Trunk, Along, Trunk)), Does.StartWith("Row 1 has no safe answer"),
                "Someone who stumbled past a trunk has no way");
            Assert.That(Problem(8, new Row(Start, Trunk, Ramp, Trunk), Tail(Start + 16, Log, Along, Log)), Is.Null);
            // A log across the middle cuts the trail in two, so each side needs its own answer.
            Assert.That(Problem(8, new Row(Start, None, Wall, None), Tail(Start + 16, Trunk, Along, None)), Does.StartWith("Row 1 has no safe answer from lane -1"));
            Assert.That(Problem(8, new Row(Start, Wall, None, None), Tail(Start + 16, Along, Trunk, None)), Is.Null);
            Assert.That(Problem(8, new Row(Start, Wall, Wall, Wall)), Does.StartWith("Row 0 has no safe answer"));
        }

        /// <summary>
        /// A jump swiped as he runs off the end starts when he has landed. There has to be time to land from
        /// that one too, and the trail leaves it.
        /// </summary>
        [Test]
        public void The_checker_tries_a_swipe_as_he_falls_off_the_end([ValueSource(nameof(Speeds))] double speed, [Values(Log, Branch)] Hazard kind)
        {
            var along = new Row(Start + 1.8 * speed, Log, Along, Log);
            Row After(double time) => kind == Log ? new Row(along.Distance + time * speed, Trunk, Log, Trunk) : new Row(along.Distance + time * speed, Trunk, Branch, Trunk);
            string With(double time) => Problem(speed, new Row(Start, None, Ramp, None) { Length = 1.8 * speed + Trail.Tail }, along, After(time));
            // The faster he runs, the sooner he may meet it. These are only just too soon at the fastest it stands for.
            Assert.That(With(kind == Log ? 1.10 : speed <= 11 ? 1.05 : 1.02), Does.StartWith("Row 2 has no safe answer"));
            var challenge = new Challenge { Speed = speed, ClimbSpeed = speed, SteepSpeed = speed, LastSpeed = speed };
            Assert.That(With(challenge.TimesAfter(along, challenge.Pace()).Min()), Is.Null);
        }

        [Test]
        public void The_checker_rejects_a_log_that_runs_into_anything()
        {
            Row Of(double length, double at, Hazard left, Hazard center, Hazard right) => new Row(at, left, center, right) { Length = length };
            Assert.That(Problem(8, new Row(Start, None, Ramp, None), new Row(Start + 15, None, Trunk, None)), Is.EqualTo("The big log in row 0 runs into the Trunk in row 1"));
            Assert.That(Problem(8, new Row(Start, None, Ramp, None), new Row(Start + 30, None, Trunk, None)), Is.Null);
            Assert.That(Problem(8, Of(3.5, Start, None, Ramp, None)), Does.Contain("too short"));
            Assert.That(Problem(8, Of(12, Start, None, Ramp, None), new Row(Start + 16, None, Along, None)), Does.Contain("ends before row 1"));
            // A boulder may never share its lane with a log, however far the log reaches.
            Assert.That(Problem(8, Of(20, Start, None, Ramp, None), new Row(Start + 21, None, Boulder, None)), Is.EqualTo("The boulder in row 1 rolls into the big log in row 0"));
            Assert.That(Problem(8, Of(20, Start, None, Ramp, None), new Row(Start + 26, None, Boulder, None)), Is.Null);
            Assert.That(Problem(8, new Row(Start - 30, None, Boulder, None), Of(20, Start, None, Ramp, None)), Does.Contain("rolls into the big log"));
            // From above he has to see the small log beyond the far end 1.5 s before he gets there.
            Assert.That(Problem(11, Of(20, Start, None, Ramp, None), new Row(Start + 24, None, Log, None)), Is.EqualTo("The big log in row 0 hides the small one in row 1"));
            Assert.That(Problem(11, Of(20, Start, None, Ramp, None), new Row(Start + 35, None, Log, None)), Is.Null);
        }

        /// <summary>
        /// Looks at every log and boulder of long runs from the clock and the sizes alone, and at what he can stand on.
        /// </summary>
        [Test, Timeout(600000)]
        public void On_a_hundred_long_runs_every_log_has_its_lane_to_itself()
        {
            int logs = 0, ramps = 0;
            double shortest = double.PositiveInfinity, longest = 0;
            var problems = new List<string>();
            Parallel.For(1, 101, seed =>
            {
                var trail = new Trail((uint)seed);
                _ = trail.Ground(Set, 0, 6300);
                for (var i = 0; i < trail.LogCount && trail.Log(i).Start < 6000; i++)
                {
                    var log = trail.Log(i);
                    var time = trail.Pace.Seconds(log.End) - trail.Pace.Seconds(log.Start);
                    lock (problems)
                    {
                        logs++;
                        if (log.Ramp) ramps++;
                        (shortest, longest) = (Math.Min(shortest, time), Math.Max(longest, time));
                        if (log.Start < trail.Challenge.FirstLog) problems.Add($"Seed {seed}: a log at {log.Start} m");
                    }
                    var beside = (Set.BigLog.Width + 0) / 2;
                    for (var row = Math.Max(0, log.Row - 6); trail[row].Distance < log.End + 60; row++)
                        for (var lane = -1; lane <= 1; lane++)
                        {
                            var kind = trail[row][lane];
                            if (kind is None or Ramp or Wall or Along) continue;
                            var size = Set.Size(kind);
                            if (Math.Abs(lane - log.Lane) * 2 >= beside + size.Width / 2) continue;
                            // A boulder moves, so look at it thirty times a second while either is in view.
                            var (from, to) = kind == Boulder
                                ? (trail.Pace.Seconds(Math.Max(0, log.Start - 110)), trail.Pace.Seconds(log.End + 8)) : (0.0, 0.0);
                            for (var clock = from; clock <= to; clock += 1 / 30.0)
                            {
                                var (at, he) = (trail.Place(trail[row], lane, clock), trail.Pace.Meters(clock));
                                if (kind == Boulder && (at > he + Course.SeenAhead || at < he - Course.SeenBehind)) continue;
                                if (at + size.Depth / 2 > log.Start && at - size.Depth / 2 < log.End)
                                    lock (problems) problems.Add($"Seed {seed}: {kind} of row {row} in the log of row {log.Row}");
                            }
                        }
                }
            });
            Assert.That(problems.Take(5), Is.Empty);
            TestContext.WriteLine($"{logs} logs, {ramps} with a ramp, {shortest:F2} to {longest:F2} s long");
            Assert.That(shortest, Is.GreaterThan(1.79));
            Assert.That(longest, Is.LessThan(2.3));
        }

        [Test]
        public void The_first_big_log_comes_with_time_to_look_and_only_one_thing_to_do()
        {
            for (uint seed = 1; seed <= 300; seed++)
            {
                var trail = new Trail(seed);
                _ = trail.Ground(Set, 0, 900);
                var first = trail.Log(0);
                Assert.That((first.Lane, first.Ramp), Is.EqualTo((0, true)), $"Seed {seed}");
                Assert.That(first.Start, Is.InRange(300, 420));
                var before = trail[first.Row - 1].Distance;
                Assert.That(trail.Pace.Seconds(first.Start) - trail.Pace.Seconds(before), Is.GreaterThanOrEqualTo(3 - 1e-9));
                Assert.That(trail.Sections.Count(s => s.Pattern == Pattern.FirstLog), Is.EqualTo(1));
            }
        }

        [Test]
        public void A_log_of_the_run_rebuilds_the_big_logs_too()
        {
            var trail = new Trail(12, new Challenge { FirstLog = 200, FirstLogTime = 4, LogTime = 1.7 });
            var (again, _) = Trace.ReadRun(Trace.Write(trail));
            _ = trail.Ground(Set, 0, 3000);
            _ = again.Ground(Set, 0, 3000);
            Assert.That(again.LogCount, Is.EqualTo(trail.LogCount).And.GreaterThan(5));
            for (var i = 0; i < trail.LogCount; i++)
                Assert.That((again.Log(i).Start, again.Log(i).End, again.Log(i).Lane), Is.EqualTo((trail.Log(i).Start, trail.Log(i).End, trail.Log(i).Lane)));
        }
    }
}
