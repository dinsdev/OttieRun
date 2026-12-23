using System;
using System.IO;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class ChaseTests
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk;
        const int Window = 720;

        /// <summary>A chased run past walls of trunks at the given distances.</summary>
        static RunSession Walls(params double[] distances) => new RunSession(new MoveSettings(),
            new Course(100000, distances.Select(d => new Row(d, Trunk, Trunk, Trunk)).ToArray()), 0.07, true);

        static int[] Ticks(RunSession s, EventKind kind) =>
            s.Sim.Events.Where(e => e.Kind == kind).Select(e => e.Tick).ToArray();

        static RunSession Go(RunSession s, double seconds)
        {
            for (var i = 0; i < seconds * 60; i++) s.Advance(1.0 / 60);
            return s;
        }

        [Test]
        public void The_first_hit_brings_Luna_close_and_a_clean_stretch_sends_her_back()
        {
            var s = Go(Walls(24), 20);
            var hit = Ticks(s, EventKind.Hit).Single();
            Assert.That(Ticks(s, EventKind.Chased), Is.EqualTo(new[] { hit }));
            Assert.That(Ticks(s, EventKind.Safe), Is.EqualTo(new[] { hit + Window }));
            Assert.That(s.Chase.Close, Is.False);
            Assert.That(s.Over, Is.False);
        }

        [Test]
        public void A_long_overlap_with_one_row_counts_once()
        {
            // He runs right through the trunk. That is 22 ticks of contact in a row.
            var s = Go(Walls(24), 5);
            Assert.That(s.Sim.Hits, Is.EqualTo(1));
            Assert.That(s.Over, Is.False);
        }

        [Test]
        public void Two_solids_in_one_row_on_following_frames_count_once()
        {
            // Step from one trunk into its neighbor at every moment of the contact.
            for (var at = 340; at <= 372; at++)
            {
                var s = Walls(24);
                s.Add(Swipe.Left, at / 120.0);
                Go(s, 5);
                Assert.That(Ticks(s, EventKind.Hit).Length, Is.EqualTo(1), $"Swipe at tick {at}");
                Assert.That(s.Over, Is.False, $"Swipe at tick {at}");
            }
        }

        [Test]
        public void A_second_hit_in_another_row_ends_the_run_with_exactly_one_tag()
        {
            // The plan's example. Contacts at 3 and 5 seconds, with more rows after them.
            var s = Go(Walls(24, 40, 56, 72), 20);
            var hits = Ticks(s, EventKind.Hit);
            Assert.That(hits.Length, Is.EqualTo(2));
            Assert.That(Ticks(s, EventKind.Tagged), Is.EqualTo(new[] { hits[1] }));
            Assert.That(s.Over, Is.True);
            Assert.That(s.Sim.Tick, Is.EqualTo(hits[1]), "Everything stops on that tick");
            Assert.That(s.Meters, Is.EqualTo((int)(hits[1] / 120.0 * 8)));
        }

        // 48 m is exactly six seconds. One tick is a fifteenth of a meter.
        [TestCase(-1, true)]
        [TestCase(0, false)]
        [TestCase(1, false)]
        public void The_chase_ends_on_the_exact_tick(int late, bool caught)
        {
            var s = Go(Walls(24, 72 + late / 15.0), 10);
            var hits = Ticks(s, EventKind.Hit);
            Assert.That(hits[1] - hits[0], Is.EqualTo(Window + late));
            Assert.That(s.Over, Is.EqualTo(caught));
            // Otherwise the late hit starts a new chase with a full six seconds.
            Assert.That(Ticks(s, EventKind.Chased), Is.EqualTo(caught ? new[] { hits[0] } : hits));
            if (!caught) Assert.That(Ticks(s, EventKind.Safe)[0], Is.EqualTo(hits[0] + Window));
        }

        [Test]
        public void A_pause_cannot_run_out_the_chase()
        {
            var plain = Walls(24, 60);
            var paused = Walls(24, 60);
            Go(plain, 12);
            Go(paused, 5);
            Assert.That(paused.Chase.Close, Is.True);
            // A pause is time the session never hears about. Only its touches are dropped.
            paused.Add(new TouchSample(5, TouchKind.Down, 0, 0.5, 0.5));
            paused.ClearTouches();
            paused.Add(new TouchSample(5, TouchKind.Move, 0, 0.9, 0.5));
            Go(paused, 7);
            Assert.That(paused.Sim.Events, Is.EqualTo(plain.Sim.Events));
            Assert.That(paused.Over, Is.True);
        }

        [TestCase(1.0 / 30)]
        [TestCase(1.0 / 60)]
        [TestCase(1.0 / 57.3)]
        [TestCase(0.1)]
        public void The_tag_lands_on_the_same_tick_at_any_frame_rate(double frame)
        {
            var s = Walls(24, 40);
            while (s.Time < 12 && !s.Over) s.Advance(frame);
            Assert.That(s.Sim.Tick, Is.EqualTo(590));
            Assert.That(s.Meters, Is.EqualTo(39));
            Assert.That(s.Ahead, Is.Zero);
        }

        [Test]
        public void The_practice_sequence_has_no_chase()
        {
            var s = new RunSession(new MoveSettings(), Walls(24, 40, 56).Sim.Course, 0.07);
            Go(s, 12);
            Assert.That(s.Sim.Hits, Is.EqualTo(3));
            Assert.That(s.Over, Is.False);
        }

        [Test]
        public void A_run_can_be_rebuilt_from_its_seed_and_swipes()
        {
            var set = new MoveSettings();
            for (uint seed = 1; seed <= 20; seed++)
            {
                var first = new RunSession(set, new Trail(seed), 0.07, true);
                var log = new StringWriter();
                log.WriteLine(Trace.WriteSeed(seed));
                first.Used += (_, swipe) => log.WriteLine(Trace.Write(first.Sim.Tick, swipe.Value));
                var pilot = new Pilot(set, seed, 3, 9, 10);
                while (!first.Over)
                {
                    pilot.Drive(first);
                    first.Advance(1.0 / 60);
                }
                Assert.That(first.Sim.Events.Where(e => e.Kind == EventKind.Hit).Select(e => e.Row), Is.EqualTo(new[] { 3, 9, 10 }));
                var (saved, swipes) = Trace.ReadRun(log.ToString());
                var again = new RunSession(set, new Trail(saved.Value), 0.07, true);
                foreach (var (tick, swipe) in swipes) again.Add(swipe, tick / 120.0);
                while (!again.Over) again.Advance(1.0 / 30);
                Assert.That(again.Sim.Events, Is.EqualTo(first.Sim.Events), $"Seed {seed}");
                Assert.That(again.Meters, Is.EqualTo(first.Meters));
            }
        }
    }
}
