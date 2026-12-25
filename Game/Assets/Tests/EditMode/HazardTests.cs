using System;
using System.Linq;
using NUnit.Framework;
using static OttieRun.Tests.Runs;

namespace OttieRun.Tests
{
    public class HazardTests
    {
        // The row's middle reaches Ottie at tick 360. These start halfway through each move.
        const int Contact = 360, JumpAt = Contact - 43, SlideAt = Contact - 43, DodgeAt = Contact - 60;

        [TestCase(Hazard.Trunk, null, 1)]
        [TestCase(Hazard.Trunk, Swipe.Up, 1)]
        [TestCase(Hazard.Trunk, Swipe.Down, 1)]
        [TestCase(Hazard.Trunk, Swipe.Left, 0)]
        [TestCase(Hazard.Trunk, Swipe.Right, 0)]
        [TestCase(Hazard.Log, null, 1)]
        [TestCase(Hazard.Log, Swipe.Up, 0)]
        [TestCase(Hazard.Log, Swipe.Down, 1)]
        [TestCase(Hazard.Log, Swipe.Left, 0)]
        [TestCase(Hazard.Branch, null, 1)]
        [TestCase(Hazard.Branch, Swipe.Up, 1)]
        [TestCase(Hazard.Branch, Swipe.Down, 0)]
        [TestCase(Hazard.Branch, Swipe.Right, 0)]
        [TestCase(Hazard.Boulder, null, 1)]
        [TestCase(Hazard.Boulder, Swipe.Up, 1)]
        [TestCase(Hazard.Boulder, Swipe.Down, 1)]
        [TestCase(Hazard.Boulder, Swipe.Left, 0)]
        [TestCase(Hazard.Boulder, Swipe.Right, 0)]
        public void Each_hazard_asks_for_its_own_move(Hazard kind, Swipe? move, int hits)
        {
            var sim = Row(None, kind, None);
            if (move is Swipe s)
                sim.Play((s == Swipe.Up ? JumpAt : s == Swipe.Down ? SlideAt : DodgeAt, s));
            else sim.Play();
            Assert.That(sim.Hits, Is.EqualTo(hits));
            Assert.That(sim.Count(EventKind.Clear), Is.EqualTo(1 - hits));
        }

        [Test]
        public void No_jump_or_slide_timing_beats_a_trunk_or_a_boulder_and_no_jump_beats_a_branch()
        {
            foreach (var (kind, move) in new[]
                { (Hazard.Trunk, Swipe.Up), (Hazard.Trunk, Swipe.Down), (Hazard.Branch, Swipe.Up), (Hazard.Log, Swipe.Down),
                  (Hazard.Boulder, Swipe.Up), (Hazard.Boulder, Swipe.Down) })
            {
                var (first, last) = Window(kind, move);
                Assert.That(last, Is.LessThan(first), $"{move} cleared a {kind}");
            }
        }

        [Test]
        public void Timing_windows_are_fair()
        {
            foreach (var (kind, move, least) in new[]
                { (Hazard.Log, Swipe.Up, 0.25), (Hazard.Branch, Swipe.Down, 0.25) })
            {
                var (first, last) = Window(kind, move);
                for (var tick = first; tick <= last; tick++)
                    Assert.That(Row(None, kind, None).Play((tick, move)).Hits, Is.Zero, "The window has a hole");
                var size = (last - first + 1) / (double)RunSim.Rate;
                TestContext.WriteLine($"{kind}: {move} from {Early(first):F3} to {Early(last):F3} s before the middle, {size * 1000:F0} ms");
                Assert.That(size, Is.GreaterThan(least));
            }
            var late = Window(Hazard.Trunk, Swipe.Left).last;
            TestContext.WriteLine($"Trunk: dodge at least {Early(late):F3} s before the middle");
            Assert.That(Early(late), Is.LessThan(0.25));
            late = Window(Hazard.Boulder, Swipe.Left).last;
            TestContext.WriteLine($"Boulder: dodge at least {Early(late):F3} s before the middle");
            Assert.That(Early(late), Is.LessThan(0.25));
        }

        static double Early(int tick) => (Contact - tick) / (double)RunSim.Rate;

        [Test]
        public void Steering_out_from_under_a_branch_never_hits_the_stems()
        {
            for (var at = SlideAt - 20; at <= SlideAt + 86; at++)
                foreach (var way in new[] { Swipe.Left, Swipe.Right })
                    Assert.That(Row(None, Branch, None).Play(Order((SlideAt, Swipe.Down), (at, way))).Hits,
                        Is.Zero, $"{way} at {at}");
        }

        [Test]
        public void Steering_in_the_air_can_still_hit_the_next_lane()
        {
            Assert.That(Row(None, Log, None).Play((JumpAt, Swipe.Up), (JumpAt + 20, Swipe.Left)).Hits, Is.Zero);
            var sim = Row(Trunk, Log, None).Play((JumpAt, Swipe.Up), (JumpAt + 20, Swipe.Left));
            Assert.That(sim.Events.Single(e => e.Kind == EventKind.Hit).Hazard, Is.EqualTo(Hazard.Trunk));
        }

        [Test]
        public void Crossing_the_middle_lane_hits_what_stands_there()
        {
            var hits = 0;
            for (var at = Contact - 120; at <= Contact; at++)
            {
                var sim = Row(None, Trunk, None).Play((10, Swipe.Left), (at, Swipe.Right), (at + 8, Swipe.Right));
                hits += sim.Hits;
                // He is past the middle well before the trunk or still beside it well after.
                if (at < Contact - 60 || at > Contact - 1) Assert.That(sim.Hits, Is.Zero, $"Crossing at {at}");
            }
            TestContext.WriteLine($"{hits} of 121 crossings met the trunk");
            Assert.That(hits, Is.GreaterThan(15));
        }

        [Test]
        public void A_row_counts_once_even_when_two_solids_are_touched()
        {
            // Standing between two trunks for the whole row touches both.
            for (var at = Contact - 40; at <= Contact + 20; at++)
            {
                var sim = Row(Trunk, Trunk, Trunk).Play((at, Swipe.Left));
                Assert.That(sim.Hits, Is.EqualTo(1));
                Assert.That(sim.Count(EventKind.Hit), Is.EqualTo(1));
            }
        }

        [Test]
        public void A_full_row_of_logs_or_branches_has_no_gap()
        {
            foreach (var kind in new[] { Log, Branch })
                for (var at = Contact - 60; at <= Contact + 20; at++)
                    Assert.That(Row(kind, kind, kind).Play((at, Swipe.Right)).Hits, Is.EqualTo(1), $"{kind} at {at}");
        }

        [Test]
        public void One_tick_cannot_step_over_a_solid()
        {
            var set = new MoveSettings();
            foreach (var kind in new[] { Trunk, Log, Branch, Boulder })
            {
                var size = set.Size(kind);
                var closing = new Challenge().Pace().Top + (kind == Boulder ? new Challenge().BoulderSpeed : 0);
                Assert.That(closing / RunSim.Rate * 4, Is.LessThan(size.SolidDepth + set.BodyDepth));
                Assert.That(size.SolidWidth, Is.LessThanOrEqualTo(size.Width));
                Assert.That(size.SolidDepth, Is.LessThanOrEqualTo(size.Depth));
            }
        }

        static (int, Swipe)[] Order(params (int tick, Swipe swipe)[] swipes) =>
            swipes.OrderBy(s => s.tick).Select(s => (s.tick, s.swipe)).ToArray();
    }
}
