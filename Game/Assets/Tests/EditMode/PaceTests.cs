using System;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class PaceTests
    {
        static readonly Pace Rising = new Challenge().Pace();

        [Test]
        public void It_starts_at_8_gets_faster_up_to_5000_m_and_holds()
        {
            double At(double meters) => Rising.Speed(Rising.Seconds(meters));
            Assert.That(At(0), Is.EqualTo(8));
            Assert.That(At(500), Is.EqualTo(9.618).Within(1e-3), "Where it leaves the old climb");
            Assert.That(At(1000), Is.EqualTo(11.3).Within(1e-9));
            Assert.That(At(5000), Is.EqualTo(13).Within(1e-9));
            Assert.That(At(20000), Is.EqualTo(13).And.EqualTo(Rising.Top));
            for (var m = 0; m < 5000; m += 10) Assert.That(At(m + 10), Is.GreaterThan(At(m)));
            for (var m = 0; m <= 6000; m += 500)
                TestContext.WriteLine($"{m} m: {At(m):F2} m/s, reached after {Rising.Seconds(m):F1} s");
        }

        /// <summary>Every run saved up to Phase 11 was played on this one.</summary>
        [Test]
        public void The_climb_of_rules_11_is_what_it_was()
        {
            var pace = new Challenge { Rules = 11 }.Pace();
            Assert.That((pace.Speed(0), pace.Top, pace.Speed(pace.Seconds(5000))), Is.EqualTo((8.0, 11.0, 11.0)));
            // The sum as it was written before there were steps, to the last bit.
            const double Gain = (11.0 * 11 - 8.0 * 8) / 2000, Full = (11.0 - 8) / Gain;
            for (var tick = 0; tick < 60000; tick++)
            {
                var t = tick * (1.0 / RunSim.Rate);
                var meters = t < Full ? (8 + Gain / 2 * t) * t : 1000 + (t - Full) * 11;
                Assert.That(pace.Meters(t), Is.EqualTo(meters));
                Assert.That(pace.Seconds(meters), Is.EqualTo(meters < 1000 ? 2 * meters / (8 + Math.Sqrt(64 + 2 * Gain * meters)) : Full + (meters - 1000) / 11));
                Assert.That(pace.Speed(t), Is.EqualTo(Math.Min(11, 8 + Gain * t)));
            }
        }

        [Test]
        public void One_number_sets_the_fastest_it_gets()
        {
            foreach (var top in new[] { 12.0, 13, 14 })
            {
                var pace = new Challenge { LastSpeed = top }.Pace();
                Assert.That(pace.Top, Is.EqualTo(top));
                Assert.That(pace.Speed(pace.Seconds(3000)), Is.EqualTo((11.3 + top) / 2).Within(1e-9), "Halfway up the later steps");
                Assert.That(pace.Speed(pace.Seconds(800)), Is.EqualTo(Rising.Speed(Rising.Seconds(800))), "The first step stays");
            }
        }

        [Test]
        public void A_run_can_start_further_in()
        {
            foreach (var ahead in new[] { 300.0, 700, 2600, 5000, 9000 })
            {
                var later = Rising.After(ahead);
                for (var t = 0.0; t < 500; t += 0.7)
                {
                    Assert.That(later.Meters(t), Is.EqualTo(Rising.Meters(t + Rising.Seconds(ahead)) - ahead).Within(1e-8));
                    Assert.That(later.Seconds(later.Meters(t)), Is.EqualTo(t).Within(1e-9));
                    Assert.That(later.Speed(t), Is.EqualTo(Rising.Speed(t + Rising.Seconds(ahead))).Within(1e-9));
                }
            }
            var hardest = Challenge.Hardest.Pace();
            Assert.That((hardest.Speed(0), hardest.Top), Is.EqualTo((Rising.Top, Rising.Top)));
        }

        [Test]
        public void Time_and_distance_undo_each_other()
        {
            foreach (var pace in new[] { Rising, Pace.Steady, new Pace(Rising.Top, Rising.Top, 0), Rising.After(2300) })
                for (var t = 0.0; t < 700; t += 0.37)
                    Assert.That(pace.Seconds(pace.Meters(t)), Is.EqualTo(t).Within(1e-9));
        }

        [Test]
        public void Distance_grows_by_the_speed_with_no_jump_where_it_levels_off()
        {
            const double Dt = 1.0 / RunSim.Rate;
            for (var tick = 0; tick < 600 * RunSim.Rate; tick++)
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
            while (sim.Distance() < 5200) sim.Step();
            Assert.That(sim.Speed(), Is.EqualTo(Rising.Top));
            Assert.That(sim.Tick / (double)RunSim.Rate, Is.EqualTo(Rising.Seconds(5200)).Within(0.01));
            Assert.That(Course.Practice().Pace, Is.SameAs(Pace.Steady));
        }

        /// <summary>Later phases add patterns. A saved run must never meet one.</summary>
        [Test]
        public void A_saved_run_meets_only_patterns_from_its_own_phase()
        {
            for (uint seed = 1; seed <= 50; seed++)
                foreach (var challenge in new[] { new Challenge { Rules = 12 }, new Challenge { Rules = 11 }, new Challenge { Rules = 10 }, new Challenge { Rules = 9 }, new Challenge { Rules = 8 }, Challenge.Steady })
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
        [TestCase(11, 7839734432629497302UL)]
        [TestCase(12, 5410958675214640775UL)]
        // Rules 13 only add something to pick up.
        [TestCase(13, 5410958675214640775UL)]
        public void Saved_seeds_keep_their_trails(int rules, ulong print)
        {
            var challenge = rules == 8 ? Challenge.Steady
                : new Challenge { Speed = 8, ClimbSpeed = 11, ClimbAt = 1000, RowTime = 2, ClimbRowTime = 1.3, Rules = rules,
                    BoulderSpeed = 4, FirstBoulder = 150, FirstBoulderTime = 3, FirstLog = 300, FirstLogTime = 3, LogTime = 1.8,
                    StepsFrom = 500, EasyUntil = 700, EasyRowTime = 1.5, SteepAt = 1000, SteepSpeed = 11.3, SteepRowTime = 1.28,
                    LastAt = 5000, LastSpeed = 13, LastRowTime = 1.04 };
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
            (numbers.ClimbRowTime, numbers.ClimbAt, numbers.LastSpeed, numbers.LastRowTime) = (1.5, 600, 14, 0.9);
            for (var i = 0; i < 200; i++) Assert.That(trail[i], Is.EqualTo(new Trail(3)[i]));
        }

        [Test]
        public void A_run_can_be_at_its_hardest_from_the_start()
        {
            var trail = new Trail(1, Challenge.Hardest);
            Assert.That(trail[200].Distance, Is.GreaterThan(3500));
            Assert.That(trail.Pace.Speed(0), Is.EqualTo(Rising.Top));
        }

        [Test]
        public void A_pace_that_makes_no_sense_is_refused()
        {
            Assert.Throws<ArgumentException>(() => new Pace(0, 8, 100));
            Assert.Throws<ArgumentException>(() => new Pace(8, 7, 100));
            Assert.Throws<ArgumentException>(() => new Pace(8, 9, 0));
            Assert.Throws<ArgumentException>(() => new Pace(8, 11, 1000, 500, (400, 12)), "Back to a place he has passed");
            Assert.Throws<ArgumentException>(() => new Pace(8, 11, 1000, 500, (700, 9)), "Slower than he is by then");
            foreach (var wrong in new[] { new Challenge { LastAt = 1000 }, new Challenge { LastAt = 900 }, new Challenge { SteepAt = 5000 },
                new Challenge { LastAt = double.PositiveInfinity }, new Challenge { Ahead = -100 }, new Challenge { Ahead = double.NaN }, new Challenge { Ahead = double.PositiveInfinity } })
                Assert.Throws<ArgumentException>(() => new Trail(1, wrong));
        }

        /// <summary>A log keeps the numbers it was played with, so tuning the game cannot spoil it.</summary>
        [Test]
        public void A_log_rebuilds_its_own_trail()
        {
            var other = new Trail(5, new Challenge { Speed = 7.5, ClimbSpeed = 12.25, ClimbAt = 640, RowTime = 1.9, ClimbRowTime = 1.21, Rules = 8 });
            foreach (var trail in new[] { other, new Trail(5), new Trail(5, Challenge.Steady),
                new Trail(5, new Challenge { Rules = 9 }), new Trail(5, new Challenge { Rules = 11 }), new Trail(5, new Challenge { Ahead = 3000, SwipeAhead = 0.35 }),
                new Trail(5, new Challenge { StepsFrom = 450, EasyUntil = 650, EasyRowTime = 1.55, SteepAt = 900, SteepSpeed = 11.2, SteepRowTime = 1.31, LastAt = 4400, LastSpeed = 13.5, LastRowTime = 1.1 }),
                new Trail(5, new Challenge { BoulderSpeed = 5.5, FirstBoulder = 90, FirstBoulderTime = 2.6 }) })
            {
                var again = Trace.ReadRun(Trace.Write(trail)).trail;
                for (var i = 0; i < 400; i++) Assert.That(again[i], Is.EqualTo(trail[i]));
                Assert.That(again.Pace.Meters(200), Is.EqualTo(trail.Pace.Meters(200)));
                Assert.That(again.Roll, Is.EqualTo(trail.Roll));
                Assert.That(again.SwipeAhead, Is.EqualTo(trail.SwipeAhead));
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
