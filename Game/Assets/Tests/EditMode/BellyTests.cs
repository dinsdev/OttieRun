using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    /// <summary>The slide on his belly: what it does, and that nothing after it is less fair than without it.</summary>
    public class BellyTests
    {
        static readonly MoveSettings Set = new MoveSettings();
        const int Rate = RunSim.Rate;
        static readonly double Deep = (Set.Trunk.SolidDepth + Set.BodyDepth) / 2;

        static int Trail_(RunSim sim) => (int)Math.Round(sim.TrailClock() * Rate);
        static int At(Course course, double meters) => (int)Math.Round(course.Pace.Seconds(meters) * Rate);
        static void Dive(RunSim sim) => sim.Dive(new Challenge().BellyTime, new Challenge().BellyFaster);

        /// <summary>
        /// Whether someone gets past a row who does nothing before he has seen it for half a second. Every lane, and
        /// every sixth tick for a jump or slide. It is a search of its own, not the checker.
        /// </summary>
        static bool Answers(RunSim from, Course course, int row)
        {
            var ready = At(course, course[row].Distance) - (int)((Reach.Sight - Reach.Reaction) * Rate);
            var start = from.Fork();
            while (Trail_(start) < ready) start.Step();
            int contact = At(course, course[row].Distance), end = At(course, course[row].Distance + (course[row].Has(Hazard.Along) ? Trail.Tail : Deep)) + 1;
            foreach (var lane in new[] { -1, 0, 1 }.OrderBy(l => Math.Abs(l - start.TargetLane)))
            {
                var move = course[row][lane] switch { Hazard.Log => Swipe.Up, Hazard.Branch => Swipe.Down, _ => (Swipe?)null };
                for (var when = Trail_(start); when < contact; when += move == null ? 1000 : 6)
                {
                    var (sim, next, moved) = (start.Fork(), start.Tick, move == null);
                    while (Trail_(sim) < end && sim.Hits == start.Hits)
                    {
                        if (sim.TargetLane != lane && sim.Tick >= next)
                        {
                            sim.Apply(sim.TargetLane < lane ? Swipe.Right : Swipe.Left);
                            next = sim.Tick + 12;
                        }
                        if (!moved && Trail_(sim) >= when)
                        {
                            sim.Apply(move.Value);
                            moved = true;
                        }
                        sim.Step();
                    }
                    if (sim.Hits == start.Hits) return true;
                }
            }
            return false;
        }

        /// <summary>
        /// A trail with nothing on it up to and with one row, and the same after it. Along without a big log is nothing,
        /// but he passes such a row where it is. A row of None counts as passed at once.
        /// </summary>
        sealed class Emptied : Course
        {
            readonly Trail trail;
            readonly int last;
            int gone;

            public Emptied(Trail trail, int last)
            {
                (this.trail, this.last, Pace, Roll, SwipeAhead, longest) = (trail, last, trail.Pace, trail.Roll, trail.SwipeAhead, 200);
                Reveal(last == int.MaxValue ? 0 : trail[last + 8].Distance);
            }

            protected override void Reveal(double distance)
            {
                if (last == int.MaxValue) return;
                trail.LogNear(distance);
                while (gone < trail.LogCount && trail.Log(gone).Row <= last) gone++;
            }

            public override int LogCount => last == int.MaxValue ? 0 : trail.LogCount - gone;
            public override BigLog Log(int index) => trail.Log(index + gone);
            public override Row this[int index] => index <= last ? new Row(trail[index].Distance, Hazard.Along, Hazard.Along, Hazard.Along) : trail[index];
        }

        /// <summary>
        /// The end of a slide against a run that never had one, at the same place of the trail and with the same steering.
        /// From there on both get the same swipes at random, good and bad, for five rows. Every tick has to be the same to the last bit.
        /// </summary>
        static int SameAsNormal(RunSim slid, List<int> lanes, RunSim idle, Trail trail, Dice dice, Func<string> where)
        {
            var end = Trail_(slid);
            Assert.That(slid.TrailClock(), Is.EqualTo(end * (1.0 / Rate)), "Whole ticks, to the last bit");
            var normal = idle;
            Assert.That(idle.Tick, Is.LessThan(end - lanes.Count));
            while (idle.Tick < end - 2000) idle.Step();
            normal = idle.Fork();
            while (normal.Tick < end - lanes.Count) normal.Step();
            normal = normal.Fork(new Emptied(trail, slid.Belly.Last));
            foreach (var lane in lanes)
            {
                while (normal.TargetLane != lane) normal.Apply(normal.TargetLane < lane ? Swipe.Right : Swipe.Left);
                normal.Step();
            }
            slid = slid.Fork();
            slid.Events.Clear();
            normal.Events.Clear();
            var ahead = slid.Tick - normal.Tick;
            var past = slid.NextRow + 5;
            while (true)
            {
                Assert.That((slid.X, slid.SideSpeed, slid.TargetLane, slid.Pose, slid.Lift(), slid.Floor(), slid.Low(), slid.Distance(), slid.Speed(), slid.NextRow, slid.State.held),
                    Is.EqualTo((normal.X, normal.SideSpeed, normal.TargetLane, normal.Pose, normal.Lift(), normal.Floor(), normal.Low(), normal.Distance(), normal.Speed(), normal.NextRow, normal.State.held)), () => $"{where()}, {slid.Tick - ahead - end} ticks after the end");
                if (slid.NextRow >= past) break;
                if (dice.Roll(40) == 0)
                {
                    var swipe = (Swipe)dice.Roll(4);
                    slid.Apply(swipe);
                    normal.Apply(swipe);
                }
                slid.Step();
                normal.Step();
            }
            Assert.That(slid.Events.Select(e => (e.Tick - ahead, e.Kind, e.Lane, e.Row, e.Hazard)), Is.EqualTo(normal.Events.Select(e => (e.Tick, e.Kind, e.Lane, e.Row, e.Hazard))), where);
            return slid.Events.Count;
        }

        /// <summary>What he is doing when the slide begins.</summary>
        static string Doing(RunSim sim, Course course)
        {
            var distance = sim.Distance();
            var beside = false;
            for (var i = course.LogNear(distance); i < course.LogCount && course.Log(i).Start < distance; i++)
            {
                if (course.Log(i).End < distance) continue;
                if (sim.Floor() <= 0.02) beside = true;
                else if (sim.Pose == Pose.Run) return course.Log(i).Ramp && distance < course.Log(i).Start + Set.BigLog.Ramp ? "on a ramp" : "on a big log";
            }
            if (sim.Pose == Pose.Climb) return "in a scramble";
            if (sim.State.held != null) return "while a swipe waits";
            if (sim.Pose == Pose.Jump) return sim.Air() >= 0.5 && sim.Floor() > 0.02 ? "falling off a big log" : "in a jump";
            if (sim.Pose == Pose.Slide) return "in a slide";
            if (sim.LastHitTick >= 0 && sim.Tick - sim.LastHitTick < 60) return "just after a hit";
            return beside ? "beside a big log" : sim.X != sim.TargetX ? "in a lane change" : "running";
        }

        /// <summary>
        /// Real runs along the whole trail with random mistakes and random swipes, so he gets into every state there is. From
        /// each of them slides begin all the time. In a slide he steers at random up to its last tick. Then the first
        /// row that counts needs an answer.
        /// </summary>
        [TestCase(1, 20)]
        [TestCase(21, 40)]
        [TestCase(41, 60)]
        [TestCase(61, 80)]
        [TestCase(81, 100)]
        public void Every_slide_ends_with_time_for_the_next_row(int from, int to)
        {
            var began = new SortedDictionary<string, int>();
            var (slides, inLane, least, longest, compared) = (0, 0, 10000, 0, 0);
            for (var seed = from; seed <= to; seed++)
            {
                var trail = new Trail((uint)seed);
                var dice = new Dice((uint)seed ^ 0xD1FE);
                // The pilot of an older run, which has no slides of its own.
                var run = new RunSession(Set, trail, 0.07, false, false);
                var pilot = new Pilot((uint)seed, Enumerable.Range(0, 700).Where(_ => dice.Roll(6) == 0).ToArray());
                var next = 200;
                var lanes = new List<int>();
                // Someone who runs the same trail with nothing on it, for the comparison.
                var idle = new RunSim(Set, new Emptied(trail, int.MaxValue));
                while (run.Sim.Distance() < 6000)
                {
                    pilot.Drive(run);
                    if (dice.Roll(150) == 0) run.Add((Swipe)dice.Roll(4), run.Time);
                    run.Sim.Events.Clear();
                    run.Advance(1.0 / Rate);
                    // More often where it is rare to be.
                    var doing = Doing(run.Sim, trail);
                    if (run.Sim.Tick < next && !(doing is not ("running" or "in a jump" or "in a slide" or "in a lane change") && dice.Roll(12) == 0)) continue;
                    next = run.Sim.Tick + 90 + dice.Roll(60);
                    began[doing] = began.TryGetValue(doing, out var count) ? count + 1 : 1;
                    var sim = run.Sim.Fork();
                    Dive(sim);
                    string Where() => $"Seed {seed}, {doing} at {run.Sim.Distance():F1} m, slides from tick {run.Sim.Tick} to after row {sim.Belly.Last}";
                    var hits = sim.Hits;
                    var (steers, late) = (dice.Roll(3), dice.Roll(26));
                    lanes.Clear();
                    for (var tick = 0; sim.OnBelly; tick++)
                    {
                        Assert.That(tick, Is.LessThan(sim.Belly.Ticks), Where());
                        // Sometimes all the time, sometimes once and so late that he is still on his way at the end.
                        if (steers == 1 && dice.Roll(20) == 0 || steers == 2 && sim.Belly.Ticks - tick == late) sim.Apply((Swipe)dice.Roll(steers == 1 ? 4 : 2));
                        lanes.Add(sim.TargetLane);
                        sim.Step();
                    }
                    slides++;
                    Assert.That(sim.Hits, Is.EqualTo(hits), Where());
                    Assert.That(sim.Tick - run.Sim.Tick, Is.EqualTo(sim.Belly.Ticks).And.AtLeast(4 * Rate), Where());
                    Assert.That(sim.NextRow, Is.EqualTo(sim.Belly.Last + 1), Where());
                    Assert.That(sim.Floor(), Is.Zero, Where());
                    Assert.That((sim.Pose, sim.Low(), sim.State.held), Is.EqualTo((Pose.Run, 0.0, (Swipe?)null)), Where());
                    if (sim.X != sim.TargetX) inLane++;
                    longest = Math.Max(longest, sim.Belly.Ticks);
                    var row = sim.NextRow;
                    // A machine finds an answer in a quarter of a second. So the time that a person has is asked for by itself: from
                    // the end to the first touch he can get back on his feet on the screen, and he sees the row at the usual
                    // pace for as long as any other.
                    var left = At(trail, trail[row].Distance - Deep) - Trail_(sim);
                    Assert.That(left / (double)Rate, Is.GreaterThan(0.75), Where());
                    var contact = trail.Pace.Seconds(trail[row].Distance);
                    Assert.That(sim.PlayTimeAt(contact) - sim.PlayTimeAt(contact - Reach.Sight), Is.EqualTo(Reach.Sight).Within(1e-9), Where());
                    least = Math.Min(least, left);
                    if (!Answers(sim, trail, row)) Assert.Fail($"{Where()}: no way past row {row} from lane {sim.TargetLane}, x {sim.X:F2}, in {sim.Pose}");
                    if (slides % 10 == 0) compared += SameAsNormal(sim, lanes, idle, trail, dice, Where);
                }
            }
            TestContext.WriteLine($"{slides:N0} slides, {inLane:N0} of them end in the middle of a lane change. The longest takes {longest / 120.0:F2} s. At least {least / 120.0:F3} s from the end to the first touch of the next row. {compared:N0} hits, jumps and the rest after them are the same as in a normal run");
            TestContext.WriteLine(string.Join(", ", began.Select(b => $"{b.Key} {b.Value}")));
            Assert.That(began.Keys, Is.SupersetOf(new[] { "on a big log", "on a ramp", "beside a big log", "falling off a big log", "in a jump", "in a slide", "in a scramble", "while a swipe waits", "just after a hit", "in a lane change" }));
        }

        /// <summary>
        /// The checker as it is, from the empty row at the end of a slide over the next three rows, from every lane. The
        /// steady speeds go beyond what a run gets to on the way there.
        /// </summary>
        [TestCase(0, 14)]
        [TestCase(8, 8)]
        [TestCase(11, 8)]
        [TestCase(13, 8)]
        public void The_checker_finds_every_end_of_a_slide_fair(double speed, int seeds)
        {
            var (ends, all, looked) = (0, 0, 0);
            for (uint seed = 1; seed <= seeds; seed++)
            {
                var trail = new Trail(seed, speed == 0 ? new Challenge()
                    : new Challenge { Speed = speed, ClimbSpeed = speed, ClimbAt = 1, StepsFrom = 2, EasyUntil = 3, SteepAt = 4, SteepSpeed = speed, LastAt = 5, LastSpeed = speed });
                for (var last = 2; trail[last].Distance < (speed == 0 ? 6000 : 2500); last++)
                {
                    all++;
                    if (!Belly.MayEnd(trail, last)) continue;
                    ends++;
                    // Rows with nothing before the end, then the real ones. A fixed list, so big logs come along with their length.
                    var rows = Enumerable.Range(last - 1, 6).Select(i => i <= last ? new Row(trail[i].Distance, Hazard.None, Hazard.None, Hazard.None) : trail[i])
                        .Append(new Row(trail[last + 5].Distance + 400, Hazard.None, Hazard.None, Hazard.None)).ToArray();
                    var course = new Course(1e6, rows) { Pace = trail.Pace, Roll = trail.Roll, SwipeAhead = trail.SwipeAhead };
                    var check = new Reach(Set, course, 5, -1, 0, 1);
                    Assert.That(check.Problem, Is.Null, $"Seed {seed}, slide ends after row {last} at {trail[last].Distance:F0} m");
                    looked += check.Checked;
                }
            }
            TestContext.WriteLine($"{ends:N0} of {all:N0} rows can be the last one of a slide, {looked:N0} lanes and moves checked");
            Assert.That(ends, Is.GreaterThan(all / 2));
        }

        /// <summary>A slide that begins somewhere on a trail, with a run before it that made no mistake.</summary>
        static RunSession Before(Trail trail, double meters, uint pilotSeed = 1)
        {
            var run = new RunSession(Set, trail, 0.07, false, false);
            var pilot = new Pilot(pilotSeed);
            while (run.Sim.Distance() < meters)
            {
                pilot.Drive(run);
                run.Advance(1.0 / Rate);
            }
            return run;
        }

        [Test]
        public void The_trail_only_ever_goes_on_and_both_clocks_agree()
        {
            var fastest = 0.0;
            for (uint seed = 1; seed <= 20; seed++)
            {
                var trail = new Trail(seed);
                foreach (var meters in new[] { 90, 700, 2600, 5200 })
                {
                    var sim = Before(trail, meters + 13 * seed).Sim;
                    // Two of them, so what one has gained is still there in the next.
                    for (var twice = 0; twice < 2; twice++)
                    {
                        var (clock, behind) = (sim.TrailClock(), sim.TrailClock() - sim.PlayTime());
                        Dive(sim);
                        Assert.That(sim.TrailClock(), Is.EqualTo(clock), "Nothing jumps at the start");
                        var last = (sim.TrailClock(), sim.Distance(), sim.Speed());
                        for (var tick = 0; tick < sim.Belly.Ticks + 200; tick++)
                        {
                            // Between two ticks a frame sees the way to the next one.
                            foreach (var part in new[] { 0, 0.25, 0.5, 0.75, 1 })
                            {
                                var now = (sim.TrailClock(part / Rate), sim.Distance(part / Rate), sim.Speed(part / Rate));
                                // Two ways to the same tick may differ in the last bit.
                                Assert.That(now.Item1, Is.GreaterThan(last.Item1 - 1e-9));
                                Assert.That(now.Item2, Is.GreaterThan(last.Item2 - 1e-9));
                                Assert.That(Math.Abs(now.Item3 - last.Item3), Is.LessThan(0.05), "He gets faster and slower smoothly");
                                Assert.That(sim.PlayTimeAt(now.Item1), Is.EqualTo(sim.PlayTime(part / Rate)).Within(1e-9));
                                fastest = Math.Max(fastest, now.Item3 / trail.Pace.Speed(now.Item1));
                                last = now;
                            }
                            var before = sim.TrailClock(1.0 / Rate);
                            sim.Step();
                            Assert.That(sim.TrailClock(), Is.EqualTo(before).Within(1e-9), "The last frame before a tick and the first after it");
                        }
                        Assert.That(sim.TrailClock() - sim.PlayTime(), Is.EqualTo(behind + sim.Belly.Gain / (double)Rate).Within(1e-9));
                        Assert.That(sim.Speed(), Is.EqualTo(trail.Pace.Speed(sim.TrailClock())), "As fast as usual again");
                    }
                }
            }
            TestContext.WriteLine($"At most {fastest:F3} times as fast as usual");
            Assert.That(fastest, Is.InRange(1.2, 1.2501));
        }

        [Test]
        public void He_knocks_aside_what_stands_in_his_lane_and_nothing_hurts_him()
        {
            var knocked = new SortedDictionary<Hazard, int>();
            var (turned, climbed, rows) = (0, 0, 0);
            for (uint seed = 1; seed <= 60; seed++)
            {
                var trail = new Trail(seed);
                foreach (var meters in new[] { 400, 1500, 3000, 4500 })
                {
                    var sim = Before(trail, meters + 7 * seed, seed).Sim;
                    sim.Events.Clear();
                    var (first, hits) = (sim.NextRow, sim.Hits);
                    var dice = new Dice(seed);
                    Dive(sim);
                    // Every lane he was in while a row went by.
                    var met = new HashSet<(int row, int lane)>();
                    while (sim.OnBelly)
                    {
                        if (dice.Roll(60) == 0) sim.Apply((Swipe)dice.Roll(2));
                        var row = sim.NextRow;
                        sim.Step();
                        if (sim.X == sim.TargetX && sim.Lift() == 0 && Math.Abs(sim.Distance() - trail.Place(trail[row], sim.TargetLane, sim.TrailClock())) < 0.2) met.Add((row, sim.TargetLane));
                    }
                    var knocks = sim.Events.Where(e => e.Kind == EventKind.Knock).ToArray();
                    foreach (var knock in knocks)
                    {
                        Assert.That(trail[knock.Row][knock.Lane], Is.EqualTo(knock.Hazard));
                        knocked[knock.Hazard] = knocked.TryGetValue(knock.Hazard, out var n) ? n + 1 : 1;
                    }
                    Assert.That(knocks.Select(k => (k.Row, k.Lane)), Is.Unique, "Each one flies off once");
                    Assert.That(met.Where(m => trail[m.row][m.lane] is Hazard.Trunk or Hazard.Log or Hazard.Branch or Hazard.Boulder), Is.SubsetOf(knocks.Select(k => (k.Row, k.Lane))));
                    Assert.That(sim.Hits, Is.EqualTo(hits));
                    Assert.That(sim.Events.Any(e => e.Kind == EventKind.Hit), Is.False);
                    // Every row counts once, as cleared or as knocked aside.
                    var past = sim.Events.Where(e => e.Kind is EventKind.Clear or EventKind.Knock).Select(e => e.Row).Distinct().OrderBy(r => r).ToArray();
                    Assert.That(past, Is.EqualTo(Enumerable.Range(first, sim.NextRow - first)).Or.EqualTo(Enumerable.Range(first + 1, sim.NextRow - first - 1)));
                    (turned, climbed, rows) = (turned + sim.Events.Count(e => e.Kind == EventKind.Bump), climbed + sim.Events.Count(e => e.Kind == EventKind.Climb), rows + past.Length);
                }
            }
            TestContext.WriteLine($"{rows} rows, {string.Join(", ", knocked.Select(k => $"{k.Key} {k.Value}"))}, {turned} times turned back at the side of a big log, {climbed} times carried up a blunt end");
            Assert.That(knocked.Keys, Is.EquivalentTo(new[] { Hazard.Trunk, Hazard.Log, Hazard.Branch, Hazard.Boulder }));
            Assert.That(Math.Min(turned, climbed), Is.GreaterThan(3));
        }

        [Test]
        public void He_steers_in_the_slide_but_does_not_jump_or_duck_until_it_is_over()
        {
            var moves = 0;
            for (uint seed = 1; seed <= 60; seed++)
            {
                var trail = new Trail(seed);
                var sim = Before(trail, 900 + 40 * seed).Sim;
                Dive(sim);
                while (sim.Belly.Ticks - (sim.Tick - sim.BellySince) > 1)
                {
                    sim.Events.Clear();
                    sim.Apply(sim.Tick % 2 == 0 ? Swipe.Up : Swipe.Down);
                    Assert.That(sim.Events.Select(e => e.Kind), Is.EqualTo(new[] { EventKind.Dropped }));
                    sim.Step();
                }
                // On the very last tick to the side.
                foreach (var side in new[] { Swipe.Left, Swipe.Right })
                {
                    var lane = sim.TargetLane + (side == Swipe.Left ? -1 : 1);
                    if (Math.Abs(lane) > 1) continue;
                    var turned = sim.Fork();
                    turned.Apply(side);
                    turned.Step();
                    Assert.That(turned.OnBelly, Is.False);
                    Assert.That(turned.TargetLane, Is.EqualTo(lane));
                    Assert.That(Answers(turned, trail, turned.NextRow), Is.True, $"Seed {seed} to the {side}");
                }
                sim.Step();
                Assert.That(sim.Events.Last().Kind, Is.EqualTo(EventKind.BellyOver));
                foreach (var (swipe, pose) in new[] { (Swipe.Up, Pose.Jump), (Swipe.Down, Pose.Slide) })
                {
                    var after = sim.Fork();
                    after.Apply(swipe);
                    Assert.That(after.Pose, Is.EqualTo(pose), "At once");
                    moves++;
                }
            }
            TestContext.WriteLine($"{moves} swipes right after a slide work at once");
        }

        [Test]
        public void Turning_at_the_end_of_a_slide_next_to_a_big_log_is_safe()
        {
            var (ends, turns, bumped, climbed) = (0, 0, 0, 0);
            for (uint seed = 1; seed <= 60; seed++)
            {
                var trail = new Trail(seed);
                var run = new RunSession(Set, trail, 0.07, false, false);
                var pilot = new Pilot(seed);
                var c = trail.Challenge;
                while (run.Sim.Distance() < 6000)
                {
                    pilot.Drive(run);
                    run.Advance(1.0 / Rate);
                    if (run.Sim.Tick % 60 != 0 || run.Sim.Tick < 300) continue;
                    // Only where a big log begins in the first row after the slide.
                    var next = trail[Belly.Plan(trail, Set, run.Sim.Tick, run.Sim.NextRow, c.BellyTime, c.BellyFaster).Last + 1];
                    if (!next.Has(Hazard.Ramp) && !next.Has(Hazard.Wall)) continue;
                    ends++;
                    var sim = run.Sim.Fork();
                    Dive(sim);
                    // From every lane to every lane, on each of the last ticks and right after them.
                    while (sim.Tick - sim.BellySince < sim.Belly.Ticks - 60) sim.Step();
                    foreach (var start in new[] { -1, 0, 1 })
                    {
                        var there = sim.Fork();
                        while (there.TargetLane != start) there.Apply(there.TargetLane < start ? Swipe.Right : Swipe.Left);
                        for (var i = 0; i < 40; i++) there.Step();
                        foreach (var side in new[] { Swipe.Left, Swipe.Right })
                        {
                            if (Math.Abs(start + (side == Swipe.Left ? -1 : 1)) > 1) continue;
                            for (var wait = 0; wait <= 24; wait += 4)
                            {
                                var turned = there.Fork();
                                for (var i = 0; i < wait; i++) turned.Step();
                                turned.Apply(side);
                                while (turned.OnBelly || turned.X != turned.TargetX) turned.Step();
                                Assert.That(turned.Hits, Is.EqualTo(sim.Hits));
                                turns++;
                                Assert.That(Answers(turned, trail, turned.NextRow), Is.True, $"Seed {seed}, from lane {start} to the {side} {20 - wait} ticks before the end after row {turned.Belly.Last}");
                                // And with nothing more from him it goes as in any run: up the ramp, or against the end of the log.
                                var idle = turned.Fork();
                                while (idle.NextRow <= turned.NextRow) idle.Step();
                                (bumped, climbed) = (bumped + (idle.Hits > turned.Hits ? 1 : 0), climbed + (idle.Floor() > 0.5 ? 1 : 0));
                            }
                        }
                    }
                }
            }
            TestContext.WriteLine($"{ends} slides end right before a big log, {turns:N0} turns there. Without another swipe {climbed:N0} of them lead up a log and {bumped:N0} into something");
            Assert.That(ends, Is.GreaterThan(100));
        }

        [Test]
        public void Berries_of_his_lane_come_to_him_at_any_height()
        {
            var (got, high) = (0, 0);
            for (uint seed = 1; seed <= 60; seed++)
            {
                var run = new Guided(new Trail(seed), 2500);
                var (since, ended, from) = (-1.0, false, 0);
                run.To(2500, () =>
                {
                    var sim = run.Session.Sim;
                    if (sim.OnBelly && since < 0) (since, from) = (sim.Distance(), sim.Tick);
                    if (since < 0 || sim.OnBelly) return;
                    if (!ended)
                    {
                        var berries = run.Session.Basket.Pickups.Berries;
                        var line = Enumerable.Range(0, berries.Count).Where(i => berries[i].Distance > since + 3 && berries[i].Distance < sim.Distance() - 1).ToArray();
                        var mine = run.Session.Basket.Events.Where(e => e.Kind == PickKind.Berry && e.Tick >= from).Select(e => e.Index).ToHashSet();
                        // The way goes on through the berries, so he is in their lane.
                        foreach (var i in line.Where(mine.Contains))
                        {
                            got++;
                            if (berries[i].Height > 0.9) high++;
                        }
                        Assert.That(line, Is.SubsetOf(mine), $"Seed {seed}");
                    }
                    ended = true;
                });
            }
            TestContext.WriteLine($"{got} berries, {high} of them from arcs over what he knocked aside");
            Assert.That(high, Is.GreaterThan(20));
        }

        /// <summary>
        /// Here he does not follow the berries. He changes lanes at random as long as the slide lasts. What he slides over
        /// comes to him, and what he passes in another lane stays where it is.
        /// </summary>
        [Test]
        public void Berries_of_the_other_lanes_stay()
        {
            var (got, stayed) = (0, 0);
            // How far to the side of his middle a berry still touches him, and how far ahead of it or behind.
            double side = Set.BodyWidth / 2 + Set.Pickup.Berry / 2 + Set.Pickup.Reach, along = Set.BodyDepth / 2 + Set.Pickup.Berry / 2 + Set.Pickup.Reach;
            for (uint seed = 1; seed <= 100; seed++)
            {
                var run = new Guided(new Trail(seed), 2500);
                var (session, dice) = (run.Session, new Dice(seed));
                var sim = session.Sim;
                while (!sim.OnBelly && sim.Distance() < 2500) run.Tick();
                if (!sim.OnBelly) continue;
                var (from, began, berries) = (sim.Distance() + along, sim.Tick, session.Basket.Pickups.Berries);
                // The nearest he comes to each berry while it is beside him.
                var nearest = new Dictionary<int, double>();
                while (true)
                {
                    if ((sim.Tick - began) % 50 == 10) session.Add(dice.Roll(2) == 0 ? Swipe.Left : Swipe.Right, sim.PlayTime());
                    session.Advance(1.0 / Rate);
                    if (!sim.OnBelly) break;
                    for (var i = 0; i < berries.Count; i++)
                        if (Math.Abs(berries[i].Distance - sim.Distance()) < along)
                            nearest[i] = Math.Min(nearest.TryGetValue(i, out var near) ? near : 9, Math.Abs(sim.X - berries[i].Lane * Set.LaneWidth));
                }
                var his = session.Basket.Events.Where(e => e.Tick >= began && e.Kind is PickKind.Berry or PickKind.Fetched).Select(e => e.Index).ToHashSet();
                foreach (var (i, near) in nearest)
                {
                    if (berries[i].Distance < from || berries[i].Distance > sim.Distance() - along) continue;
                    Assert.That(his.Contains(i), Is.EqualTo(near < side), $"Seed {seed}, berry {i}, {near:F2} m to the side");
                    if (near < side) got++;
                    else stayed++;
                }
            }
            TestContext.WriteLine($"{got} berries of his lane came to him, {stayed} of other lanes stayed");
            Assert.That(Math.Min(got, stayed), Is.GreaterThan(100));
        }
    }
}
