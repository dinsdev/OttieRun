using System;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class MoveTests
    {
        static int TicksToSettle(RunSim sim)
        {
            var from = sim.Tick;
            while (sim.X != sim.TargetX || sim.SideSpeed != 0)
            {
                sim.Step();
                Assert.That(sim.Tick - from, Is.LessThan(120), "Never settled on the lane");
            }
            return sim.Tick - from;
        }

        [Test]
        public void One_lane_takes_about_a_fifth_of_a_second()
        {
            var sim = Runs.Clear();
            sim.Apply(Swipe.Left);
            var seconds = TicksToSettle(sim) / (double)RunSim.Rate;
            TestContext.WriteLine($"One lane {seconds:F3} s");
            Assert.That(sim.X, Is.EqualTo(-2));
            Assert.That(seconds, Is.EqualTo(0.20).Within(0.02));
        }

        [Test]
        public void Two_quick_swipes_cross_two_lanes_at_any_spacing()
        {
            for (var gap = 0; gap <= 60; gap++)
            {
                var sim = Runs.Clear();
                sim.Apply(Swipe.Left);
                TicksToSettle(sim);
                sim.Apply(Swipe.Right);
                sim.Go(gap);
                sim.Apply(Swipe.Right);
                TicksToSettle(sim);
                Assert.That(sim.X, Is.EqualTo(2), $"{gap} ticks apart");
                Assert.That(sim.Count(EventKind.Dodge), Is.EqualTo(3));
            }
        }

        [Test]
        public void A_dodge_can_be_reversed_at_any_moment()
        {
            for (var gap = 0; gap <= 40; gap++)
            {
                var sim = Runs.Clear();
                sim.Apply(Swipe.Right);
                sim.Go(gap);
                sim.Apply(Swipe.Left);
                TicksToSettle(sim);
                Assert.That(sim.X, Is.EqualTo(0), $"{gap} ticks apart");
            }
        }

        [Test]
        public void An_outward_swipe_at_the_edge_stays_in_bounds()
        {
            foreach (var (swipe, x) in new[] { (Swipe.Left, -2), (Swipe.Right, 2) })
            {
                var sim = Runs.Clear();
                for (var i = 0; i < 4; i++) sim.Apply(swipe);
                TicksToSettle(sim);
                Assert.That(sim.X, Is.EqualTo(x));
                Assert.That(sim.Count(EventKind.Dodge), Is.EqualTo(1));
                Assert.That(sim.Count(EventKind.Edge), Is.EqualTo(3));
            }
        }

        [Test]
        public void Random_steering_never_leaves_the_trail()
        {
            var random = new Random(7);
            var sim = Runs.Clear();
            for (var i = 0; i < 20000; i++)
            {
                sim.Apply((Swipe)random.Next(4));
                sim.Go(random.Next(30));
                Assert.That(Math.Abs(sim.X), Is.LessThanOrEqualTo(2 + 1e-9));
            }
            TicksToSettle(sim);
        }

        [Test]
        public void Jump_and_slide_last_their_planned_time()
        {
            foreach (var (swipe, seconds) in new[] { (Swipe.Up, 0.72), (Swipe.Down, 0.72) })
            {
                var sim = Runs.Clear();
                sim.Apply(swipe);
                var top = 0.0;
                while (sim.Pose != Pose.Run)
                {
                    sim.Step();
                    top = Math.Max(top, sim.Lift());
                }
                Assert.That(sim.Tick / (double)RunSim.Rate, Is.EqualTo(seconds).Within(1.0 / RunSim.Rate));
                Assert.That(top, Is.EqualTo(swipe == Swipe.Up ? 0.69 : 0).Within(0.001));
            }
        }

        [Test]
        public void Dodges_work_at_every_moment_of_a_jump_or_slide()
        {
            foreach (var (move, ticks) in new[] { (Swipe.Up, 86), (Swipe.Down, 86) })
                for (var at = 0; at <= ticks; at++)
                {
                    var sim = Runs.Clear();
                    sim.Apply(move);
                    sim.Go(at);
                    sim.Apply(Swipe.Left);
                    var pose = sim.Pose;
                    sim.Step();
                    Assert.That(sim.X, Is.LessThan(0), "The dodge starts on the next tick");
                    if (at < ticks - 1) Assert.That(sim.Pose, Is.EqualTo(pose), "The pose carries on");
                    TicksToSettle(sim);
                    Assert.That(sim.X, Is.EqualTo(-2));
                }
        }

        [Test]
        public void No_second_swipe_is_lost_to_an_unfinished_pose()
        {
            var tried = 0;
            foreach (Swipe first in Enum.GetValues(typeof(Swipe)))
                foreach (Swipe second in Enum.GetValues(typeof(Swipe)))
                    for (var gap = 0; gap <= 100; gap++)
                    {
                        var sim = Runs.Clear();
                        sim.Apply(first);
                        sim.Go(gap);
                        var before = sim.Events.Count;
                        sim.Apply(second);
                        sim.Go(200);
                        var expected = second switch
                        {
                            Swipe.Up => EventKind.Jump,
                            Swipe.Down => EventKind.Slide,
                            _ => first == second ? EventKind.Edge : EventKind.Dodge,
                        };
                        var after = sim.Events.Skip(before).Count(e => e.Kind == expected);
                        Assert.That(after, Is.EqualTo(1), $"{first} then {second} after {gap} ticks");
                        tried++;
                    }
            TestContext.WriteLine($"{tried} pairs of swipes");
        }

        /// <summary>
        /// On a run of today a jump or slide waits only when it is swiped in the last fifth of a second of the
        /// move before. An earlier one does nothing. A test above holds what older runs and the practice trail do.
        /// </summary>
        [Test]
        public void A_swipe_waits_only_near_the_end_of_a_move(
            [Values(Swipe.Up, Swipe.Down)] Swipe first, [Values(Swipe.Up, Swipe.Down)] Swipe second)
        {
            var (ends, waits) = (86, (int)Math.Round(new Challenge().SwipeAhead * RunSim.Rate));
            Assert.That(waits, Is.EqualTo(24));
            for (var at = 0; at < ends; at++)
            {
                // The first row is 60 m in, so nothing else happens here.
                var sim = new RunSim(new MoveSettings(), new Trail(1));
                sim.Apply(first);
                sim.Go(at);
                sim.Apply(second);
                sim.Go(ends - at);
                var began = at >= ends - waits;
                Assert.That(sim.Pose, Is.EqualTo(!began ? Pose.Run : second == Swipe.Up ? Pose.Jump : Pose.Slide), $"After {at} ticks");
                Assert.That(sim.Count(EventKind.Held), Is.EqualTo(began ? 1 : 0));
                Assert.That(sim.Count(EventKind.Dropped), Is.EqualTo(began ? 0 : 1));
            }
        }

        [Test]
        public void A_dodge_works_at_any_time_and_the_newest_waiting_swipe_wins()
        {
            var sim = new RunSim(new MoveSettings(), new Trail(1));
            sim.Apply(Swipe.Up);
            sim.Go(10);
            sim.Apply(Swipe.Down);
            sim.Apply(Swipe.Left);
            Assert.That(sim.TargetLane, Is.EqualTo(-1), "A dodge works at any time");
            sim.Go(60);
            sim.Apply(Swipe.Up);
            sim.Apply(Swipe.Down);
            sim.Go(16);
            Assert.That(sim.Pose, Is.EqualTo(Pose.Slide), "The newer one still takes the place of the one that waits");
        }

        /// <summary>Up to rules 11 every swipe waits, however early, and with 1 second so does every one today.</summary>
        [Test]
        public void Older_runs_and_a_full_second_let_every_swipe_wait()
        {
            foreach (var challenge in new[] { Challenge.Steady, new Challenge { Rules = 9 }, new Challenge { Rules = 11 }, new Challenge { SwipeAhead = 1 } })
                for (var at = 0; at < 86; at++)
                {
                    var sim = new RunSim(new MoveSettings(), new Trail(1, challenge));
                    sim.Apply(Swipe.Up);
                    sim.Go(at);
                    sim.Apply(Swipe.Down);
                    sim.Go(86 - at);
                    Assert.That(sim.Pose, Is.EqualTo(Pose.Slide), $"Rules {challenge.Rules} after {at} ticks");
                }
        }

        [Test]
        public void The_newest_waiting_move_wins()
        {
            var sim = Runs.Clear();
            sim.Apply(Swipe.Up);
            sim.Go(10);
            sim.Apply(Swipe.Up);
            sim.Apply(Swipe.Down);
            sim.Go(80);
            Assert.That(sim.Pose, Is.EqualTo(Pose.Slide));
            Assert.That(sim.Count(EventKind.Dropped), Is.EqualTo(1));
        }
    }
}
