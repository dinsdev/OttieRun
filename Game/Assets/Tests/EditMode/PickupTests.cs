using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    /// <summary>Strawberries, the firefly jar and what Ottie gets of them.</summary>
    public class PickupTests
    {
        static readonly MoveSettings Set = new MoveSettings();
        // Fireflies that bring nothing, to see what he gets by himself.
        static MoveSettings Alone => new MoveSettings { Pickup = new PickupSize { Flight = 0 } };
        const int Ready = (int)((Reach.Sight - Reach.Reaction) * RunSim.Rate);

        /// <summary>Whether he got fireflies there. There are other powerups too.</summary>
        static bool Jar(Pickups pickups, PickEvent e) => e.Kind == PickKind.Powerup && pickups.Powerups[e.Index].Kind == Power.Fireflies;

        static int At(Course course, int row) => (int)Math.Round(course.Pace.Seconds(course[row].Distance) * RunSim.Rate);

        /// <summary>When the deepest thing in a row, or the big log that goes on past it, is behind him.</summary>
        static int Past(Course course, int row) => (int)Math.Round(RunSim.Rate * course.Pace.Seconds(course[row].Distance
            + (course[row].Has(Hazard.Along) ? Trail.Tail : (Set.Trunk.SolidDepth + Set.BodyDepth) / 2))) + 1;

        /// <summary>Play these swipes to the end, and call for a look before every tick.</summary>
        static void Play(RunSim sim, IReadOnlyList<(int tick, Swipe swipe)> swipes, double meters, Action look)
        {
            var next = 0;
            while (sim.Distance() < meters)
            {
                look();
                while (next < swipes.Count && swipes[next].tick <= sim.Tick) sim.Apply(swipes[next++].swipe);
                sim.Step();
            }
        }

        static Pickups Lie(Trail trail, double meters)
        {
            var pickups = new Pickups(Set, trail);
            pickups.Reveal(meters);
            return pickups;
        }

        [TestCase(1, 34)]
        [TestCase(35, 67)]
        [TestCase(68, 100)]
        public void Every_berry_of_a_hundred_long_runs_can_be_had_without_a_hit(int from, int to)
        {
            var berries = 0;
            for (var seed = from; seed <= to; seed++)
            {
                var trail = new Trail((uint)seed);
                var pickups = Lie(trail, 5600);
                var got = new HashSet<int>();
                var jars = new HashSet<int>();
                foreach (var way in pickups.Ways)
                {
                    var sim = new RunSim(Set, trail);
                    var basket = new Basket(Alone, trail, pickups);
                    Play(sim, way, 5505, () => basket.Step(sim));
                    Assert.That(sim.Hits, Is.Zero, $"Seed {seed}");
                    got.UnionWith(basket.Events.Where(e => e.Kind == PickKind.Berry).Select(e => e.Index));
                    jars.UnionWith(basket.Events.Where(e => e.Kind == PickKind.Powerup).Select(e => e.Index));
                }
                var all = pickups.Berries.Count(b => b.Distance < 5500);
                Assert.That(Enumerable.Range(0, all).Where(i => !got.Contains(i)).Select(i => pickups.Berries[i].ToString()), Is.Empty, $"Seed {seed}");
                // Nobody hits anything here, so he keeps his first ball of yarn and leaves the others.
                var ball = pickups.Powerups.ToList().FindIndex(p => p.Kind == Power.Yarn);
                Assert.That(Enumerable.Range(0, pickups.Powerups.Count(b => b.Distance < 5500)).Where(i => pickups.Powerups[i].Kind != Power.Yarn || i == ball),
                    Is.SubsetOf(jars), $"Seed {seed}");
                berries += all;
            }
            TestContext.WriteLine($"{berries:N0} berries, each picked up by a run with no hit");
        }

        /// <summary>
        /// Whoever follows a line does nothing about the next row until he has to: one second before it, the
        /// time that every row leaves a person who saw it half a second earlier. Then there has to be a way.
        /// </summary>
        [TestCase(1, 34)]
        [TestCase(35, 67)]
        [TestCase(68, 100)]
        public void A_line_never_leads_to_a_row_he_can_not_answer_in_time(int from, int to)
        {
            int rows = 0, later = 0, lines = 0, lures = 0, soonest = 1000;
            for (var seed = from; seed <= to; seed++)
            {
                var trail = new Trail((uint)seed);
                var pickups = Lie(trail, 5600);
                foreach (var way in pickups.Ways)
                {
                    var sim = new RunSim(Set, trail);
                    var basket = new Basket(Alone, trail, pickups);
                    int row = 0, last = -1000, seen = 0;
                    Play(sim, way, 5500, () =>
                    {
                        basket.Step(sim);
                        for (; seen < basket.Events.Count; seen++)
                            if (basket.Events[seen].Kind == PickKind.Berry) last = sim.Tick;
                        // The checker lets him get past the row before as well. Rows can be less than a second apart.
                        if (sim.Tick < Math.Max(At(trail, row) - Ready, row == 0 ? 0 : Past(trail, row - 1))) return;
                        // Only where a berry was just under his nose.
                        if (sim.Tick - last < RunSim.Rate / 2)
                        {
                            lines++;
                            // Another berry in this lane before the row keeps him there, so the lane itself needs an answer.
                            double now = sim.Distance(), then = trail[row].Distance;
                            var lured = pickups.Berries.Any(b => b.Lane == sim.TargetLane && b.Distance > now && b.Distance <= then);
                            if (lured) lures++;
                            if (!Answers(sim, trail, row, lured)) Assert.Fail($"Seed {seed}, row {row} from lane {sim.TargetLane}");
                            var wait = sim.Fork();
                            for (var i = 0; i < RunSim.Rate / 10; i++) wait.Step();
                            if (Answers(wait, trail, row)) later++;
                            soonest = Math.Min(soonest, At(trail, row) - sim.Tick);
                        }
                        rows++;
                        row++;
                    });
                }
            }
            TestContext.WriteLine($"{lines:N0} of {rows:N0} rows come right after a berry, all can be answered, {lures:N0} of them without leaving the lane, where the line goes on. If he starts another 0.1 s later still {100.0 * later / lines:F2}%. The least time from there to the row is {soonest / 120.0:F2} s");
        }

        /// <summary>Whether someone who does nothing before now still gets past a row.</summary>
        static bool Answers(RunSim from, Trail trail, int row, bool stay = false)
        {
            var (contact, end) = (At(trail, row), Past(trail, row));
            foreach (var lane in new[] { -1, 0, 1 }.OrderBy(l => Math.Abs(l - from.TargetLane)))
            {
                if (stay && lane != from.TargetLane) break;
                var kind = trail[row][lane];
                var moves = kind is Hazard.Log ? new[] { Swipe.Up } : kind is Hazard.Branch ? new[] { Swipe.Down } : new Swipe[0];
                foreach (var move in moves.Select(m => (Swipe?)m).DefaultIfEmpty(null))
                    for (var when = from.Tick; when < contact; when += move == null ? 1000 : 6)
                    {
                        var sim = from.Fork();
                        var (next, moved) = (from.Tick, move == null);
                        while (sim.Tick < end && sim.Hits == from.Hits)
                        {
                            if (sim.TargetLane != lane && sim.Tick >= next)
                            {
                                sim.Apply(sim.TargetLane < lane ? Swipe.Right : Swipe.Left);
                                next = sim.Tick + 12;
                            }
                            if (!moved && sim.Tick >= when) (moved, _) = (true, Do(sim, move.Value));
                            sim.Step();
                        }
                        if (sim.Hits == from.Hits) return true;
                    }
            }
            return false;
            static bool Do(RunSim sim, Swipe swipe)
            {
                sim.Apply(swipe);
                return true;
            }
        }

        /// <summary>
        /// He does not have to jump when the hidden run did. This tries every tick on which a jump or slide still
        /// clears the row, and counts how many of the berries around it he gets.
        /// </summary>
        [TestCase(Hazard.Log)]
        [TestCase(Hazard.Branch)]
        public void Any_safe_jump_or_slide_gets_most_of_the_berries(Hazard kind)
        {
            foreach (var speed in new[] { 8.0, 11, 13 })
            {
                var shares = new List<double>();
                int tries = 0, whole = 0, arcs = 0;
                for (uint seed = 1; seed <= 12; seed++)
                {
                    // One speed all the way, with the rows of a late run.
                    var trail = new Trail(seed, new Challenge { Speed = speed, ClimbSpeed = speed, ClimbAt = 1, StepsFrom = 2, EasyUntil = 3, SteepAt = 4, SteepSpeed = speed, LastAt = 5, LastSpeed = speed });
                    var pickups = Lie(trail, 1500);
                    var way = pickups.Ways.First();
                    var sim = new RunSim(Set, trail);
                    var row = 0;
                    Play(sim, way, 1300, () =>
                    {
                        if (sim.Tick < At(trail, row) - 70) return;
                        var (now, contact) = (row++, At(trail, row));
                        var lane = sim.TargetLane;
                        if (trail[now][lane] != kind) return;
                        contact = At(trail, now);
                        double near = trail.Pace.Meters((contact - 50) / 120.0), far = trail.Pace.Meters((contact + 50) / 120.0);
                        var arc = Enumerable.Range(0, pickups.Berries.Count).Where(i => pickups.Berries[i].Lane == lane && pickups.Berries[i].Distance > near && pickups.Berries[i].Distance < far).ToArray();
                        if (arc.Length < 4) return;
                        arcs++;
                        for (var at = sim.Tick; at < contact; at++)
                        {
                            var other = sim.Fork();
                            var basket = new Basket(Alone, trail, pickups);
                            while (other.Tick < contact + 60)
                            {
                                if (other.Tick == at) other.Apply(kind == Hazard.Log ? Swipe.Up : Swipe.Down);
                                other.Step();
                                basket.Step(other);
                            }
                            if (other.Events.Any(e => e.Kind == EventKind.Hit && e.Row == now) || other.Events.Any(e => e.Kind == EventKind.Dropped)) continue;
                            var got = arc.Count(i => basket.Events.Any(e => e.Kind == PickKind.Berry && e.Index == i));
                            tries++;
                            if (got == arc.Length) whole++;
                            shares.Add(got / (double)arc.Length);
                        }
                    });
                }
                TestContext.WriteLine($"{speed} m/s, {kind}: {arcs} lines, {tries:N0} safe moments. He gets {100 * shares.Average():F1}% of the berries, all of them {100.0 * whole / tries:F1}% of the time, at worst {100 * shares.Min():F0}%");
                Assert.That(arcs, Is.GreaterThan(20));
                Assert.That(shares.Min(), Is.GreaterThanOrEqualTo(0.6));
                Assert.That(shares.Average(), Is.GreaterThan(0.9));
            }
        }

        /// <summary>Berries only read the trail. The rows, the moves and the hits stay as they are without them.</summary>
        [Test]
        public void Nothing_to_collect_changes_a_run()
        {
            int met = 0, hits = 0;
            for (uint seed = 1; seed <= 20; seed++)
            {
                string Run(int rules)
                {
                    var trail = new Trail(seed, new Challenge { Rules = rules });
                    var session = new RunSession(Set, trail, 0.07, true);
                    Assert.That(session.Basket != null, Is.EqualTo(rules >= 13));
                    var pilot = new Pilot(seed, 9, 30, 60, 90, 120, 150);
                    while (!session.Over && session.Meters < 3000)
                    {
                        pilot.Drive(session);
                        session.Advance(1 / 60.0);
                    }
                    if (rules >= 13) (met, hits) = (met + session.Basket.Berries, hits + session.Sim.Hits);
                    return string.Join("\n", session.Sim.Events) + session.Sim.Tick
                        + string.Join("\n", Enumerable.Range(0, 200).Select(i => $"{trail[i].Distance} {trail[i].Left} {trail[i].Center} {trail[i].Right} {trail[i].Length}"));
                }
                Assert.That(Run(13), Is.EqualTo(Run(12)), $"Seed {seed}");
            }
            TestContext.WriteLine($"{met} berries and {hits} hits on 20 runs");
            Assert.That(met, Is.GreaterThan(5000));
            Assert.That(hits, Is.GreaterThan(60));
        }

        [Test]
        public void Only_a_new_run_has_something_to_collect()
        {
            Assert.That(new RunSession(Set, Course.Practice(), 0.07).Basket, Is.Null);
            foreach (var rules in new[] { 8, 9, 10, 11, 12 })
                Assert.That(new RunSession(Set, new Trail(1, new Challenge { Rules = rules }), 0.07).Basket, Is.Null);
            Assert.That(new Challenge().Rules, Is.EqualTo(14));
        }

        /// <summary>The count follows from the seed and the swipes, whatever the frame rate and whatever a log rounds.</summary>
        [Test]
        public void A_saved_run_gives_the_same_count_again()
        {
            for (uint seed = 1; seed <= 10; seed++)
            {
                var trail = new Trail(seed, new Challenge { FirstPowerup = 21.5, PowerupEvery = 27.25, PowerupSpread = 3.5, SwarmTime = 7.75, BellyTime = 4.5, BellyFaster = 1.2, BellyMost = 6.5 });
                var log = new List<string> { Trace.Write(trail) };
                var first = new RunSession(Set, trail, 0.07, true);
                first.Used += (_, swipe) => log.Add(Trace.Write(first.Sim.Tick, swipe.Value));
                var pilot = new Pilot(seed, 12, 13);
                while (!first.Over && first.Meters < 2000)
                {
                    pilot.Drive(first);
                    first.Advance(1 / 60.0);
                }
                var frames = new Dice(seed);
                foreach (var rate in new[] { 30, 60, 120, 0 })
                {
                    var (saved, swipes) = Trace.ReadRun(string.Join("\n", log));
                    Assert.That((saved.Challenge.BellyTime, saved.Challenge.BellyFaster, saved.Challenge.BellyMost), Is.EqualTo((4.5, 1.2, 6.5)));
                    var again = new RunSession(Set, saved, 0.07, true);
                    foreach (var (tick, swipe) in swipes) again.Add(swipe, tick / (double)RunSim.Rate);
                    while (again.Sim.Tick < first.Sim.Tick && !again.Over)
                        again.Advance(Math.Min(rate > 0 ? 1.0 / rate : 0.005 + frames.Roll(60) / 1000.0, (first.Sim.Tick - again.Sim.Tick) / (double)RunSim.Rate));
                    Assert.That(again.Basket.Events.Select(e => e.ToString()), Is.EqualTo(first.Basket.Events.Select(e => e.ToString())), $"Seed {seed} at {rate}");
                    Assert.That(again.Basket.Berries, Is.EqualTo(first.Basket.Berries).And.GreaterThan(10));
                }
            }
        }

        /// <summary>By the sizes a player sees.</summary>
        [Test]
        public void Nothing_floats_inside_an_obstacle()
        {
            var (on, over, under) = (0, 0, 0);
            for (uint seed = 1; seed <= 40; seed++)
            {
                var trail = new Trail(seed);
                var pickups = Lie(trail, 5600);
                var rows = Enumerable.Range(0, 500).Select(i => trail[i]).ToArray();
                var all = pickups.Berries.Select(b => (b.Lane, b.Distance, b.Height, size: Set.Pickup.Berry))
                    .Concat(pickups.Powerups.Select(b => (b.Lane, b.Distance, b.Height, size: Set.Pickup.Jar))).Where(b => b.Distance < 5500);
                var near = 0;
                foreach (var (lane, distance, height, size) in all.OrderBy(b => b.Distance))
                {
                    double low = height - size / 2, high = height + size / 2;
                    var ground = trail.LaneGround(Set, lane, distance);
                    Assert.That(low - ground, Is.GreaterThan(0.2), $"Seed {seed} at {distance}");
                    if (ground > 0.9) on++;
                    while (rows[near].Distance < distance - 5) near++;
                    for (var i = near; rows[i].Distance < distance + 5; i++)
                    {
                        var kind = rows[i][lane];
                        if (kind == Hazard.Boulder || Set.Size(kind) is not HazardSize solid || Math.Abs(rows[i].Distance - distance) > (solid.Depth + size) / 2) continue;
                        Assert.That(kind == Hazard.Log ? low > solid.Height : kind == Hazard.Branch && high < solid.SolidBottom, $"Seed {seed} at {distance}: {kind}");
                        if (kind == Hazard.Log) over++;
                        else under++;
                    }
                }
                for (var i = 0; i < 480; i++)
                    foreach (var boulder in trail.Boulders(i))
                        Assert.That(all.Any(b => b.Lane == boulder.Lane && b.Distance > boulder.Near - 0.98 && b.Distance < boulder.Far + 0.98), Is.False, $"Seed {seed}, boulder {i}");
            }
            TestContext.WriteLine($"{over} over small logs, {under} under branches, {on} on big logs");
            Assert.That(Math.Min(over, Math.Min(under, on)), Is.GreaterThan(500));
        }

        /// <summary>The game works them out bit by bit. That may not move one of them.</summary>
        [Test]
        public void Berries_lie_the_same_however_they_are_found()
        {
            for (uint seed = 1; seed <= 12; seed++)
            {
                Pickups once = new Pickups(Set, new Trail(seed)), slowly = new Pickups(Set, new Trail(seed));
                once.Reveal(1500);
                for (var at = 0.0; at < 1500; at += 0.2)
                {
                    slowly.Reveal(at);
                    slowly.Prepare();
                }
                var count = slowly.Berries.Count;
                Assert.That(count, Is.GreaterThan(200));
                Assert.That(slowly.Berries.Select(b => b.ToString()), Is.EqualTo(once.Berries.Take(count).Select(b => b.ToString())));
                Assert.That(slowly.Powerups.Select(p => p.ToString()), Is.EqualTo(once.Powerups.Take(slowly.Powerups.Count).Select(p => p.ToString())));
            }
        }

        [Test]
        public void Jars_keep_their_distance()
        {
            var (first, gaps) = (new List<double>(), new List<double>());
            for (uint seed = 1; seed <= 200; seed++)
            {
                var trail = new Trail(seed);
                var pickups = Lie(trail, 5000);
                var times = pickups.Powerups.Select(p => trail.Pace.Seconds(p.Distance)).ToArray();
                first.Add(times[0]);
                gaps.AddRange(times.Zip(times.Skip(1), (a, b) => b - a));
                foreach (var jar in pickups.Powerups)
                {
                    // Not while he meets his first boulder or big log.
                    var section = trail.Sections.Last(s => s.Start <= jar.Distance || s.Index == 0);
                    Assert.That(section.Index + 1 >= trail.Sections.Count || trail.Sections[section.Index + 1].Pattern != Pattern.First || jar.Distance < trail.Sections[section.Index + 1].Start);
                    Assert.That(jar.Height, Is.EqualTo(Set.Pickup.Middle), "On plain trail, so he only has to be there");
                    // It is large and it glows. So it is behind him while he still has a second for what comes next in its lane.
                    var next = 0;
                    while (trail[next].Distance <= jar.Distance) next++;
                    if (trail[next][jar.Lane] != Hazard.None)
                        Assert.That(trail.Pace.Seconds(trail[next].Distance) - trail.Pace.Seconds(jar.Distance), Is.GreaterThanOrEqualTo(0.99), $"Seed {seed} at {jar.Distance:F0} m");
                }
            }
            TestContext.WriteLine($"The first after {first.Min():F1} to {first.Max():F1} s, then every {gaps.Min():F1} to {gaps.Max():F1} s, {gaps.Average():F1} on average");
            Assert.That(first.Min(), Is.GreaterThanOrEqualTo(25));
            Assert.That(first.Max(), Is.LessThan(35));
            Assert.That(gaps.Min(), Is.GreaterThan(25.9), "The fireflies of the last one are long gone");
            Assert.That(gaps.Max(), Is.LessThan(45));
            Assert.That(gaps.Count(g => g > 40) / (double)gaps.Count, Is.LessThan(0.01), "A long wait is rare");
            Assert.That(gaps.Average(), Is.EqualTo(30).Within(1));
        }

        /// <summary>With fireflies he gets every berry of every lane, and what they set out for in time still arrives.</summary>
        [Test]
        public void Fireflies_fetch_from_every_lane_for_as_long_as_they_stay()
        {
            int fetched = 0, far = 0;
            for (uint seed = 1; seed <= 20; seed++)
            {
                var trail = new Trail(seed);
                var pickups = Lie(trail, 1500);
                var sim = new RunSim(Set, trail);
                var basket = new Basket(Set, trail, pickups);
                Play(sim, pickups.Ways.First(), 1400, () => basket.Step(sim));
                var start = basket.Events.First(e => Jar(pickups, e));
                var gone = basket.Events.First(e => e.Kind == PickKind.SwarmGone);
                Assert.That(gone.Tick - start.Tick, Is.EqualTo(8 * RunSim.Rate));
                double from = trail.Pace.Meters(start.Tick / 120.0) + 1, to = trail.Pace.Meters(gone.Tick / 120.0);
                var got = basket.Events.Where(e => e.Kind is PickKind.Berry or PickKind.Fetched).ToDictionary(e => e.Index);
                for (var i = 0; i < pickups.Berries.Count; i++)
                    if (pickups.Berries[i].Distance > from && pickups.Berries[i].Distance < to) Assert.That(got.ContainsKey(i), $"Seed {seed}, berry {i}");
                foreach (var e in got.Values.Where(e => e.Kind == PickKind.Fetched))
                {
                    fetched++;
                    Assert.That(e.Tick, Is.LessThanOrEqualTo(sim.Tick).And.GreaterThan(start.Tick));
                    if (e.Tick >= gone.Tick && e.Tick <= gone.Tick + 54) far++;
                }
                Assert.That(basket.Berries, Is.EqualTo(got.Count));
                Assert.That(got.Count, Is.EqualTo(basket.Events.Count(e => e.Kind is PickKind.Berry or PickKind.Fetched)), "Never twice");
            }
            TestContext.WriteLine($"{fetched} berries fetched, {far} of them still on their way when the first fireflies left");
            Assert.That(far, Is.GreaterThan(5));
            Assert.That(fetched, Is.GreaterThan(200));
        }

        /// <summary>A run along the way of the berries, without the jumps and slides of the rows that he gets wrong.</summary>
        static Guided Follow(Trail trail, Pickups pickups, params int[] wrong) => new Guided(trail, pickups.Ways.First(), wrong.Contains);

        /// <summary>The same from one second or two before a tick, with an empty basket and no chase. That is much quicker.</summary>
        static (RunSim sim, Basket basket) Replay(Trail trail, Pickups pickups, List<RunSim> marks, int start, int until, params int[] wrong)
        {
            var sim = marks.Last(m => m.Tick <= Math.Max(0, start - RunSim.Rate)).Fork();
            var basket = new Basket(Set, trail, pickups);
            var from = sim.Tick;
            foreach (var (tick, swipe) in pickups.Ways.First().Where(w => w.tick >= from))
            {
                while (sim.Tick < Math.Min(tick, until)) Tick(sim, basket);
                if (tick >= until) break;
                if (swipe is Swipe.Left or Swipe.Right || !wrong.Any(row => tick < At(trail, row) && tick > At(trail, row) - 60)) sim.Apply(swipe);
            }
            return (sim, basket);
        }

        static void Tick(RunSim sim, Basket basket)
        {
            sim.Step();
            basket.Step(sim);
        }

        /// <summary>Play it until the trail clock shows this many ticks. After a slide that is sooner than the ticks he has played.</summary>
        static RunSession To(Guided run, int tick)
        {
            while (Math.Round(run.Session.Sim.TrailClock() * RunSim.Rate) < tick && !run.Session.Over) run.Tick();
            return run.Session;
        }

        /// <summary>
        /// Every jar on the first 3,000 m of a trail, the tick he takes it on, and the rows with a small log or a
        /// branch in his lane less than this long before it and after it. The marks are copies of him, one a second.
        /// </summary>
        static IEnumerable<(Trail trail, Pickups pickups, List<RunSim> marks, int tick, int[] before, int[] after)> Jars(int seeds, double before, double after)
        {
            for (uint seed = 1; seed <= seeds; seed++)
            {
                var trail = new Trail(seed);
                var pickups = Lie(trail, 3200);
                var sim = new RunSim(Set, trail);
                var basket = new Basket(Set, trail, pickups);
                var asks = new List<int>();
                var marks = new List<RunSim>();
                var row = 0;
                Play(sim, pickups.Ways.First(), 3100, () =>
                {
                    basket.Step(sim);
                    if (sim.Tick % RunSim.Rate == 0) marks.Add(sim.Fork());
                    if (sim.Tick < At(trail, row)) return;
                    if (trail[row][sim.TargetLane] is Hazard.Log or Hazard.Branch) asks.Add(row);
                    row++;
                });
                foreach (var jar in basket.Events.Where(e => Jar(pickups, e) && pickups.Powerups[e.Index].Distance < 2900))
                    yield return (trail, pickups, marks, jar.Tick,
                        asks.Where(r => At(trail, r) < jar.Tick && At(trail, r) > jar.Tick - before * RunSim.Rate).ToArray(),
                        asks.Where(r => At(trail, r) > jar.Tick && At(trail, r) < jar.Tick + after * RunSim.Rate).ToArray());
            }
        }

        static int[] Got(Basket basket) => basket.Events.Where(e => e.Kind is PickKind.Berry or PickKind.Fetched).Select(e => e.Index).ToArray();

        /// <summary>He gets the jar while he still stumbles, and a hit while the fireflies are there costs none of their time.</summary>
        [Test]
        public void A_hit_takes_nothing_from_the_fireflies()
        {
            var (during, later, soonest) = (0, 0, 1000);
            foreach (var (trail, pickups, marks, tick, before, after) in Jars(60, 0.75, 7))
                foreach (var row in before.Concat(after))
                {
                    var (sim, basket) = Replay(trail, pickups, marks, Math.Min(tick, At(trail, row)), tick + 9 * RunSim.Rate, row);
                    Assert.That(sim.Hits, Is.EqualTo(1), $"Seed {trail.Seed}, row {row}");
                    var jar = basket.Events.Last(e => Jar(pickups, e));
                    Assert.That(jar.Tick, Is.EqualTo(tick));
                    Assert.That(basket.Events.Last(e => e.Kind == PickKind.SwarmGone).Tick, Is.EqualTo(tick + 8 * RunSim.Rate));
                    // Everything they pass comes, also what lay over the log that he ran into.
                    var got = new HashSet<int>(Got(basket));
                    double from = trail.Pace.Meters(tick / 120.0) + 1, to = trail.Pace.Meters(tick / 120.0 + 8);
                    for (var i = 0; pickups.Berries[i].Distance < to; i++)
                        if (pickups.Berries[i].Distance > from) Assert.That(got, Does.Contain(i), $"Seed {trail.Seed}, row {row}");
                    if (sim.LastHitTick > tick) later++;
                    else (during, soonest) = (during + 1, Math.Min(soonest, tick - sim.LastHitTick));
                }
            TestContext.WriteLine($"{during} jars taken right after a hit, the soonest {soonest / 120.0:F2} s after it, and {later} hits while the fireflies were there");
            Assert.That(during, Is.GreaterThan(20));
            Assert.That(later, Is.GreaterThan(100));
        }

        /// <summary>The run ends at the tag, and the count with it. What was still on its way does not count.</summary>
        [Test]
        public void A_tag_ends_the_fireflies_and_the_count()
        {
            var (tags, flying, later, soonest) = (0, 0, 0, 1000);
            foreach (var (trail, pickups, _, tick, before, after) in Jars(60, 300, 1.5))
            {
                if (before.Length == 0 || after.Length == 0 || At(trail, before.Last()) < tick - 4 * RunSim.Rate) continue;
                var wrong = new List<int> { before.Last(), after[0] };
                // A ball of yarn would take the first hit. So he loses it on something else right after the last one.
                var ball = pickups.Powerups.LastOrDefault(p => p.Kind == Power.Yarn && p.Distance < trail[before.Last()].Distance);
                if (ball.Kind == Power.Yarn)
                {
                    var spend = before.First(row => trail[row].Distance > ball.Distance);
                    if (spend == before.Last()) continue;
                    wrong.Add(spend);
                    later++;
                }
                var run = To(Follow(trail, pickups, wrong.ToArray()), tick + 3 * RunSim.Rate);
                Assert.That(run.Over, $"Seed {trail.Seed}, rows {string.Join(", ", wrong)}");
                var basket = run.Basket;
                var taken = basket.Events.Last(e => Jar(basket.Pickups, e)).Tick;
                var (count, events, left, way) = (basket.Berries, basket.Events.Count, basket.SwarmLeft(run.Sim.PlayTime()), basket.Flying.Count);
                Assert.That(left, Is.EqualTo(8 - (run.Sim.Tick - taken) / 120.0).Within(1e-9), "They are still there on the last picture");
                Assert.That(count, Is.EqualTo(Got(basket).Length));
                for (var i = 0; i < 1200; i++) run.Advance(1 / 60.0);
                Assert.That((basket.Berries, basket.Events.Count, basket.SwarmLeft(run.Sim.PlayTime()), basket.Flying.Count), Is.EqualTo((count, events, left, way)));
                tags++;
                if (way > 0) flying++;
                soonest = Math.Min(soonest, run.Sim.Tick - taken);
            }
            TestContext.WriteLine($"{tags} tags with fireflies, {later} of them after a ball of yarn, the soonest {soonest / 120.0:F2} s after the jar, {flying} of them with berries on their way");
            Assert.That(tags, Is.GreaterThan(10));
            Assert.That(flying, Is.GreaterThan(3));
        }

        /// <summary>
        /// On top of a big log they bring what lies beside it and down on the trail. But he gets no jar that
        /// stands beside the log, unless he comes down into its lane.
        /// </summary>
        [Test]
        public void Fireflies_work_on_top_of_a_big_log()
        {
            int up = 0, calls = 0, ends = 0, beside = 0;
            for (uint seed = 1; seed <= 180; seed++)
            {
                var trail = new Trail(seed);
                var pickups = Lie(trail, 5100);
                foreach (var way in pickups.Ways)
                {
                    var sim = new RunSim(Set, trail);
                    var basket = new Basket(Set, trail, pickups);
                    int seen = 0, called = 0;
                    Play(sim, way, 5000, () =>
                    {
                        basket.Step(sim);
                        var high = sim.Floor() > 0.9;
                        for (; seen < basket.Events.Count; seen++)
                            if (high && basket.Events[seen].Kind == PickKind.SwarmGone) ends++;
                            else if (high && basket.Events[seen].Kind == PickKind.Powerup)
                                Assert.That(sim.TargetLane, Is.EqualTo(pickups.Powerups[basket.Events[seen].Index].Lane), $"Seed {seed} at {sim.Distance()}");
                        if (high && pickups.Powerups.Any(p => p.Lane != sim.TargetLane && Math.Abs(p.Distance - sim.Distance()) < 0.05)) beside++;
                        if (!high || basket.SwarmLeft(sim.PlayTime()) <= 0) return;
                        up++;
                        for (; called < basket.Flying.Count; called++)
                            if (basket.Flying[called].tick == sim.Tick + 54) calls++;
                        called = basket.Flying.Count;
                    });
                    Assert.That(sim.Hits, Is.Zero);
                }
            }
            TestContext.WriteLine($"{up / 120.0:F0} s on big logs with fireflies, {calls} berries called from there, {ends} times they left him there, {beside} ticks beside a jar");
            Assert.That(calls, Is.GreaterThan(100));
            Assert.That(ends, Is.GreaterThan(3));
        }

        /// <summary>A new run starts with nothing, also on the same trail and also when the last one ended among fireflies.</summary>
        [Test]
        public void A_retry_starts_without_fireflies()
        {
            foreach (var (trail, pickups, _, tick, _, _) in Jars(5, 0, 0))
            {
                var fresh = To(Follow(trail, pickups), tick + 2 * RunSim.Rate);
                Assert.That(fresh.Basket.SwarmLeft(fresh.Sim.PlayTime()), Is.EqualTo(6).Within(1e-9));
                Assert.That(fresh.Basket.Berries, Is.GreaterThan(0));
                foreach (var next in new[] { trail, new Trail(trail.Seed + 100) })
                {
                    var retry = new RunSession(Set, next, 0.07, true);
                    Assert.That((retry.Basket.Berries, retry.Basket.Events.Count, retry.Basket.Flying.Count, retry.Basket.SwarmLeft(0)), Is.EqualTo((0, 0, 0, 0.0)));
                }
                var again = To(Follow(trail, pickups), tick + 2 * RunSim.Rate);
                Assert.That(again.Basket.Events, Is.EqualTo(fresh.Basket.Events));
            }
        }

        /// <summary>They stay for eight seconds of the game, however long he pauses and whatever time the frames take.</summary>
        [Test]
        public void A_pause_costs_the_fireflies_nothing()
        {
            foreach (var (trail, pickups, _, tick, _, _) in Jars(5, 0, 0))
            {
                var whole = To(Follow(trail, pickups), tick + 10 * RunSim.Rate);
                foreach (var at in new[] { 0, 1, 300, 8 * RunSim.Rate - 1, 8 * RunSim.Rate, 8 * RunSim.Rate + 20 })
                {
                    var guided = Follow(trail, pickups);
                    var run = To(guided, tick + at);
                    var (now, left, count, way) = (run.Sim.Tick, run.Basket.SwarmLeft(run.Sim.PlayTime()), run.Basket.Berries, run.Basket.Flying.ToArray());
                    // Paused, the game goes on drawing and no time passes.
                    for (var i = 0; i < 500; i++) run.Advance(0);
                    Assert.That(run.Basket.SwarmLeft(run.Sim.PlayTime()), Is.EqualTo(left));
                    Assert.That(left, Is.EqualTo(Math.Max(0, 8 - at / 120.0)).Within(1e-9));
                    Assert.That((run.Basket.Berries, run.Sim.Tick), Is.EqualTo((count, now)));
                    Assert.That(run.Basket.Flying, Is.EqualTo(way));
                    To(guided, tick + 10 * RunSim.Rate);
                    Assert.That(run.Basket.Events, Is.EqualTo(whole.Basket.Events), $"Seed {trail.Seed}, paused {at} ticks after the jar");
                }
            }
        }

        /// <summary>When they leave, each berry that is on its way still arrives, at its own time and once. None sets out after.</summary>
        [Test]
        public void The_last_berries_arrive_after_the_fireflies_leave()
        {
            var (last, none) = (0, 0);
            foreach (var (trail, pickups, marks, tick, _, _) in Jars(40, 0, 0))
            {
                var (sim, basket) = Replay(trail, pickups, marks, tick, tick + 8 * RunSim.Rate - 1);
                Assert.That(basket.SwarmLeft(sim.PlayTime()), Is.EqualTo(1 / 120.0).Within(1e-9));
                Tick(sim, basket);
                Assert.That(basket.SwarmLeft(sim.PlayTime()), Is.Zero);
                Assert.That(basket.Events.Last(e => e.Kind == PickKind.SwarmGone).Tick, Is.EqualTo(sim.Tick));
                var way = basket.Flying.ToArray();
                var count = basket.Events.Count;
                Assert.That(way, Is.All.Matches<(int index, int tick)>(b => b.tick > sim.Tick && b.tick < sim.Tick + 54));
                for (var i = 0; i < 54; i++) Tick(sim, basket);
                Assert.That(basket.Flying, Is.Empty);
                Assert.That(basket.Events.Skip(count).Where(e => e.Kind == PickKind.Fetched).Select(e => (e.Index, e.Tick)), Is.EqualTo(way));
                Assert.That(Got(basket), Is.Unique);
                last += way.Length;
                if (way.Length == 0) none++;
            }
            TestContext.WriteLine($"{last} berries arrived after the fireflies had left, {none} times there was none");
            Assert.That(last, Is.GreaterThan(100));
        }

        /// <summary>Someone who takes the way with the fewest swipes, or the one with the most berries at the next row.</summary>
        sealed class Player : Pilot
        {
            readonly Trail trail;
            readonly Pickups pickups;
            readonly bool collects;

            public Player(Trail trail, Pickups pickups, bool collects) : base(1) => (this.trail, this.pickups, this.collects) = (trail, pickups, collects);

            protected override int Choose(int row, int from, int[] lanes)
            {
                double near = row == 0 ? 0 : trail[row - 1].Distance + 2, far = trail[row].Distance + 1;
                pickups.Reveal(far);
                var ahead = pickups.Berries.SkipWhile(b => b.Distance < near).TakeWhile(b => b.Distance < far).ToArray();
                int Berries(int lane) => ahead.Count(b => b.Lane == lane);
                int Swipes(int lane) => Math.Abs(lane - from) + (trail[row][lane] is Hazard.Log or Hazard.Branch ? 1 : 0);
                // The other one decides between two that are equal.
                return lanes.OrderBy(l => collects ? -Berries(l) : Swipes(l)).ThenBy(l => collects ? Swipes(l) : -Berries(l)).First();
            }
        }

        /// <summary>No jump has to be timed for a berry, so the choice of lane has to matter. It costs a careful player some, and no hit.</summary>
        [Test]
        public void The_easy_way_misses_a_good_part_of_the_berries()
        {
            double Share(bool collects)
            {
                var (got, all) = (0, 0);
                for (uint seed = 1; seed <= 12; seed++)
                {
                    var trail = new Trail(seed);
                    var pickups = Lie(trail, 2100);
                    var player = new Player(trail, pickups, collects);
                    var session = new RunSession(Set, trail, 0.07);
                    while (session.Sim.Distance() < 2000)
                    {
                        player.Drive(session);
                        session.Advance(1.0 / RunSim.Rate);
                    }
                    Assert.That(session.Sim.Hits, Is.Zero);
                    got += session.Basket.Berries;
                    all += pickups.Berries.Count(b => b.Distance < 2000);
                }
                return got / (double)all;
            }
            double easy = Share(false), lines = Share(true);
            TestContext.WriteLine($"The easy way gets {100 * easy:F0}% of the berries, and going where the most are gets {100 * lines:F0}%");
            Assert.That(easy, Is.InRange(0.65, 0.85));
            Assert.That(lines, Is.GreaterThan(easy + 0.08));
        }

        /// <summary>
        /// Everything on the first 2,000 m of 100 seeds, boiled down to one number. A saved run needs it to stay. If a later
        /// phase lays pickups in another way, that belongs to new rules.
        /// </summary>
        [TestCase(13, 4472587310400806895UL)]
        public void Saved_seeds_keep_their_berries(int rules, ulong print)
        {
            var sum = 14695981039346656037UL;
            for (uint seed = 1; seed <= 100; seed++)
            {
                var pickups = Lie(new Trail(seed, new Challenge { Rules = rules }), 2000);
                foreach (var (kind, lane, distance, height) in pickups.Berries.Select(b => (-1, b.Lane, b.Distance, b.Height))
                    .Concat(pickups.Powerups.Select(p => ((int)p.Kind, p.Lane, p.Distance, p.Height))))
                    foreach (var part in new[] { kind, lane, (int)Math.Round(distance * 100), (int)Math.Round(height * 100) })
                        sum = (sum ^ (uint)part) * 1099511628211UL;
            }
            Assert.That(sum, Is.EqualTo(print));
        }
    }
}
