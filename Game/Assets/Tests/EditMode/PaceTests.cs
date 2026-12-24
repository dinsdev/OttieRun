using System;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class PaceTests
    {
        static readonly Pace Rising = new Challenge().Pace();

        [Test]
        public void It_starts_at_8_reaches_11_at_1000_m_and_holds()
        {
            double At(double meters) => Rising.Speed(Rising.Seconds(meters));
            Assert.That(At(0), Is.EqualTo(8));
            Assert.That(At(1000), Is.EqualTo(11).Within(1e-9));
            Assert.That(At(5000), Is.EqualTo(11));
            for (var m = 0; m < 1000; m += 10) Assert.That(At(m + 10), Is.GreaterThan(At(m)));
            foreach (var m in new[] { 0, 250, 500, 750, 1000, 2000 })
                TestContext.WriteLine($"{m} m: {At(m):F2} m/s, reached after {Rising.Seconds(m):F1} s");
        }

        [Test]
        public void Time_and_distance_undo_each_other()
        {
            foreach (var pace in new[] { Rising, Pace.Steady, new Pace(11, 11, 0) })
                for (var t = 0.0; t < 700; t += 0.37)
                    Assert.That(pace.Seconds(pace.Meters(t)), Is.EqualTo(t).Within(1e-9));
        }

        [Test]
        public void Distance_grows_by_the_speed_with_no_jump_where_it_levels_off()
        {
            const double Dt = 1.0 / RunSim.Rate;
            for (var tick = 0; tick < 150 * RunSim.Rate; tick++)
            {
                var way = Rising.Meters((tick + 1) * Dt) - Rising.Meters(tick * Dt);
                Assert.That(way / Dt, Is.EqualTo(Rising.Speed((tick + 0.5) * Dt)).Within(1e-3), $"Tick {tick}");
            }
        }

        [Test]
        public void The_steady_pace_is_the_old_sum_to_the_last_bit()
        {
            // Saved replays compare every tick, so close is not enough.
            var old = Challenge.Steady.Pace();
            for (var tick = 0; tick < 100000; tick++)
            {
                var t = tick * (1.0 / RunSim.Rate);
                Assert.That(Pace.Steady.Meters(t), Is.EqualTo(t * 8));
                Assert.That(old.Meters(t), Is.EqualTo(t * 8));
            }
        }

        [Test]
        public void The_simulation_runs_at_the_pace_of_its_course()
        {
            var sim = new RunSim(new MoveSettings(), new Trail(1));
            while (sim.Distance() < 1200) sim.Step();
            Assert.That(sim.Speed(), Is.EqualTo(11));
            Assert.That(sim.Tick / (double)RunSim.Rate, Is.EqualTo(Rising.Seconds(1200)).Within(0.01));
            Assert.That(Course.Practice().Pace, Is.SameAs(Pace.Steady));
        }

        /// <summary>Later phases add patterns. A saved run must never meet one.</summary>
        [Test]
        public void A_saved_run_meets_only_patterns_from_its_own_phase()
        {
            for (uint seed = 1; seed <= 50; seed++)
                foreach (var challenge in new[] { new Challenge { Rules = 11 }, new Challenge { Rules = 10 }, new Challenge { Rules = 9 }, new Challenge { Rules = 8 }, Challenge.Steady })
                {
                    var trail = new Trail(seed, challenge);
                    while (trail.Sections.Count < 150) _ = trail[trail.Sections.LastOrDefault().FirstRow + 5];
                    Assert.That(trail.Sections.Max(s => s.Pattern.Since), challenge.Rules > 8 ? Is.EqualTo(challenge.Rules) : Is.Zero);
                }
            Assert.That(Pattern.All.Select(p => p.Since), Is.Ordered, "New patterns go at the end");
        }

        /// <summary>
        /// The first 300 rows of 200 seeds, boiled down to one number for each set of rules. Never change a
        /// number that is here. If it fails, something changed the trail of runs that are already saved.
        /// </summary>
        [TestCase(8, 8097699232570770315UL)]
        [TestCase(9, 12163666127490495799UL)]
        [TestCase(10, 6555744017367248375UL)]
        [TestCase(11, 16567780980269862847UL)]
        public void Saved_seeds_keep_their_trails(int rules, ulong print)
        {
            var challenge = rules == 8 ? Challenge.Steady
                : new Challenge { Speed = 8, TopSpeed = 11, TopAt = 1000, RowTime = 2, LeastRowTime = 1.3, Rules = rules,
                    BoulderSpeed = 4, FirstBoulder = 150, FirstBoulderTime = 3, FirstLog = 300, FirstLogTime = 3, LogTime = 1.8 };
            var sum = 14695981039346656037UL;
            for (uint seed = 1; seed <= 200; seed++)
            {
                var trail = new Trail(seed, challenge);
                for (var i = 0; i < 300; i++)
                {
                    var row = trail[i];
                    foreach (var part in new[] { (int)Math.Round(row.Distance * 100), (int)row.Left, (int)row.Center, (int)row.Right })
                        sum = (sum ^ (uint)part) * 1099511628211UL;
                    if (row.Length > 0) sum = (sum ^ (uint)Math.Round(row.Length * 100)) * 1099511628211UL;
                }
            }
            Assert.That(sum, Is.EqualTo(print));
        }

        /// <summary>Numbers turned while a run is up wait for the next run. The log would not know about them.</summary>
        [Test]
        public void A_run_keeps_the_numbers_it_started_with()
        {
            var numbers = new Challenge();
            var trail = new Trail(3, numbers);
            _ = trail[4];
            (numbers.LeastRowTime, numbers.TopAt) = (1.5, 600);
            for (var i = 0; i < 100; i++) Assert.That(trail[i], Is.EqualTo(new Trail(3)[i]));
        }

        [Test]
        public void A_run_can_be_at_its_hardest_from_the_start()
        {
            var trail = new Trail(1, new Challenge { Speed = 11, TopSpeed = 11, TopAt = 0 });
            Assert.That(trail[200].Distance, Is.GreaterThan(3000));
        }

        [Test]
        public void A_pace_that_makes_no_sense_is_refused()
        {
            Assert.Throws<ArgumentException>(() => new Pace(0, 8, 100));
            Assert.Throws<ArgumentException>(() => new Pace(8, 7, 100));
            Assert.Throws<ArgumentException>(() => new Pace(8, 9, 0));
        }

        /// <summary>A log keeps the numbers it was played with, so tuning the game cannot spoil it.</summary>
        [Test]
        public void A_log_rebuilds_its_own_trail()
        {
            var other = new Trail(5, new Challenge { Speed = 7.5, TopSpeed = 12.25, TopAt = 640, RowTime = 1.9, LeastRowTime = 1.21, Rules = 8 });
            foreach (var trail in new[] { other, new Trail(5), new Trail(5, Challenge.Steady),
                new Trail(5, new Challenge { Rules = 9 }), new Trail(5, new Challenge { BoulderSpeed = 5.5, FirstBoulder = 90, FirstBoulderTime = 2.6 }) })
            {
                var again = Trace.ReadRun(Trace.Write(trail)).trail;
                for (var i = 0; i < 300; i++) Assert.That(again[i], Is.EqualTo(trail[i]));
                Assert.That(again.Pace.Meters(200), Is.EqualTo(trail.Pace.Meters(200)));
                Assert.That(again.Roll, Is.EqualTo(trail.Roll));
            }
            // Before Phase 9 a log named only its seed.
            var old = Trace.ReadRun("seed,7\nswipe,12,Up\n");
            Assert.That(old.trail.Pace.Speed(500), Is.EqualTo(8));
            Assert.That(string.Join(" | ", Enumerable.Range(0, 16).Select(i => old.trail[i].Distance)),
                Is.EqualTo(string.Join(" | ", Enumerable.Range(0, 16).Select(i => new Trail(7, Challenge.Steady)[i].Distance))));
            Assert.That(old.trail.Sections.Take(6).Select(s => s.ToString()), Is.EqualTo(new[]
            {
                "section,0,24,0,Duck then pick mirrored", "section,1,54,2,Grove end mirrored", "section,2,86,4,Cross over",
                "section,3,118,6,Stairs", "section,4,168,9,Low road", "section,5,204,11,Duck then hop mirrored",
            }));
            Assert.That(Trace.ReadRun("swipe,12,Up").trail, Is.Null);
        }
    }
}
