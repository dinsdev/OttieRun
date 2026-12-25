using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    /// <summary>A run along the way of the berries, which gets every powerup. Rows can be got wrong on purpose.</summary>
    sealed class Guided
    {
        static readonly MoveSettings Set = new MoveSettings();
        public readonly RunSession Session;
        public readonly Trail Trail;
        readonly IReadOnlyList<(int tick, Swipe swipe)> way;
        readonly Func<int, bool> wrong;
        int next;

        public Guided(Trail trail, double meters, Func<int, bool> wrong = null, bool chased = true) : this(trail, Way(trail, meters), wrong, chased) { }

        public Guided(Trail trail, IReadOnlyList<(int tick, Swipe swipe)> way, Func<int, bool> wrong = null, bool chased = true)
        {
            (Trail, this.way, this.wrong) = (trail, way, wrong ?? (_ => false));
            Session = new RunSession(Set, trail, 0.07, chased);
        }

        static IReadOnlyList<(int tick, Swipe swipe)> Way(Trail trail, double meters)
        {
            var pickups = new Pickups(Set, trail);
            pickups.Reveal(meters + 200);
            return pickups.Ways.First();
        }

        public static int At(Course course, int row) => (int)Math.Round(course.Pace.Seconds(course[row].Distance) * RunSim.Rate);

        /// <summary>The row that a jump or slide on this tick of the trail clock is for.</summary>
        int For(int tick)
        {
            var row = Session.Sim.NextRow;
            while (At(Trail, row) < tick) row++;
            return row;
        }

        public void Tick()
        {
            var sim = Session.Sim;
            for (; next < way.Count && way[next].tick <= sim.TrailClock() * RunSim.Rate + 1e-6; next++)
                if (way[next].swipe is Swipe.Left or Swipe.Right || !wrong(For(way[next].tick))) Session.Add(way[next].swipe, sim.PlayTime());
            Session.Advance(1.0 / RunSim.Rate);
        }

        public Guided To(double meters, Action look = null)
        {
            while (Session.Sim.Distance() < meters && !Session.Over)
            {
                Tick();
                look?.Invoke();
            }
            return this;
        }

        /// <summary>The powerups he got so far.</summary>
        public IEnumerable<(int tick, Power kind)> Got => Session.Basket.Events.Where(e => e.Kind == PickKind.Powerup)
            .Select(e => (e.Tick, Session.Basket.Pickups.Powerups[e.Index].Kind));

        public int[] Ticks(EventKind kind) => Session.Sim.Events.Where(e => e.Kind == kind).Select(e => e.Tick).ToArray();
    }

    /// <summary>
    /// Goes for the powerups and makes mistakes on every kind of obstacle. Without yarn he waits until Luna is gone again
    /// before the next one. With it, or on the way to it, he also makes one while she is close.
    /// </summary>
    sealed class Careless : Pilot
    {
        readonly RunSession session;
        readonly Trail trail;
        readonly Dice dice;
        readonly int[] tried;
        readonly int often;
        int last = -1, before = -1;
        bool wrong;

        /// <summary>
        /// The runs share a count of what he ran into on purpose, so every kind gets its turn. In every third run he
        /// hardly makes a mistake, and still has his ball when the next one comes.
        /// </summary>
        public Careless(Trail trail, RunSession session, int[] tried) : base(trail.Seed) =>
            (this.trail, this.session, this.tried, dice, often) = (trail, session, tried, new Dice(trail.Seed ^ 0xCA2E1E55), trail.Seed % 3 == 0 ? 60 : 6);

        double At(int row) => row < 0 ? -99 : trail.Pace.Seconds(trail[row].Distance);

        IEnumerable<Powerup> Between(double from, double to)
        {
            var pickups = session.Basket.Pickups;
            pickups.Reveal(trail.Pace.Meters(to));
            return pickups.Powerups.Where(p => p.Distance > trail.Pace.Meters(from) && p.Distance < trail.Pace.Meters(to));
        }

        protected override bool Wrong(int row)
        {
            // A slide moves the trail along faster than her six seconds go by.
            var gone = At(row) - At(last) > 9;
            var ball = Between(At(row), At(row) + 2).Any(p => p.Kind == Power.Yarn);
            var caught = last >= 0 && Between(At(last), At(row)).Any(p => p.Kind == Power.Yarn);
            var held = session.Basket.Yarn && last < session.Sim.NextRow;
            // After two in a row he has no ball left for a third.
            var twice = At(row) - At(before) < 9;
            // He is not often beside a big log with a ramp, so then he takes the chance.
            var ramp = new[] { -1, 0, 1 }.Any(l => trail[row][l] == Hazard.Along && Kind(row, l) == (int)Hazard.Ramp);
            wrong = gone ? dice.Roll(often > 6 ? often : ball || ramp ? 2 : often) == 0
                : (held || caught) && !twice && dice.Roll(ramp ? 1 : often / 3) == 0;
            if (wrong) (before, last) = (last, row);
            return wrong;
        }

        /// <summary>What is there. For a big log that goes on, what its near end is.</summary>
        int Kind(int row, int lane)
        {
            while (trail[row][lane] == Hazard.Along) row--;
            return (int)trail[row][lane];
        }

        protected override int Choose(int row, int from, int[] lanes)
        {
            if (lanes.Length == 0) return from;
            if (wrong)
            {
                var into = lanes.OrderBy(l => tried[Kind(row, l)]).First();
                tried[Kind(row, into)]++;
                return into;
            }
            // He goes to a lane one second before its row.
            foreach (var p in Between(At(row) - 0.7, At(row + 1) - 0.9))
                if (lanes.Contains(p.Lane)) return p.Lane;
            return base.Choose(row, from, lanes);
        }
    }

    /// <summary>
    /// The rules of the yarn, of Luna and of the fireflies, written down a second time and as plainly as possible. It
    /// only hears what he ran into and which powerup he got.
    /// </summary>
    sealed class Referee
    {
        const int Chase = 6 * RunSim.Rate, Swarm = 8 * RunSim.Rate;
        readonly RunSession session;
        int events, picks, near, close = -1, swarm = -1, lastHit = -999;

        public bool Ball;
        /// <summary>What a ball took for him, and whether Luna was close.</summary>
        public readonly List<(Hazard into, bool close)> Saved = new List<(Hazard into, bool close)>();
        /// <summary>Balls he got after an earlier one was gone, and balls that he left because he had one.</summary>
        public int Again, Left;
        public bool Tagged;

        public Referee(RunSession session) => this.session = session;

        /// <summary>Call after each tick. Says what is wrong, or null.</summary>
        public string Look()
        {
            var (sim, basket, chase) = (session.Sim, session.Basket, session.Chase);
            var had = Ball;
            for (; picks < basket.Events.Count; picks++)
            {
                if (basket.Events[picks].Kind != PickKind.Powerup) continue;
                var kind = basket.Pickups.Powerups[basket.Events[picks].Index].Kind;
                if (kind == Power.Fireflies) swarm = sim.Tick;
                if (kind != Power.Yarn) continue;
                if (Ball) return "a second ball";
                Ball = true;
                if (Saved.Count > 0) Again++;
            }
            // He runs right through the middle of it.
            for (; near < basket.Pickups.Powerups.Count && basket.Pickups.Powerups[near].Distance <= sim.Distance(); near++)
            {
                var p = basket.Pickups.Powerups[near];
                if (Math.Abs(sim.X - p.Lane * sim.LaneWidth) > 0.3 || sim.Lift() > 0.3 || sim.Tick - lastHit < 60) continue;
                var got = basket.Events.Any(e => e.Kind == PickKind.Powerup && e.Index == near);
                if (!got && !(p.Kind == Power.Yarn && had)) return $"he did not get the {p.Kind}";
                if (!got) Left++;
            }
            if (close >= 0 && sim.Tick - close >= Chase) close = -1;
            EventKind? said = null;
            for (; events < sim.Events.Count; events++)
            {
                var e = sim.Events[events];
                if (e.Kind is EventKind.Fooled or EventKind.Chased or EventKind.Tagged)
                {
                    if (said != e.Kind) return $"{e.Kind} instead of {said?.ToString() ?? "nothing"}";
                    said = null;
                }
                if (e.Kind != EventKind.Hit) continue;
                lastHit = sim.Tick;
                if (Ball)
                {
                    Saved.Add((e.Hazard, close >= 0));
                    (Ball, close, said) = (false, -1, EventKind.Fooled);
                }
                else if (close >= 0) (Tagged, said) = (true, EventKind.Tagged);
                else (close, said) = (sim.Tick, EventKind.Chased);
            }
            if (said != null) return $"no {said} for a hit";
            if (basket.Yarn != Ball) return Ball ? "the ball is gone" : "a ball from nowhere";
            if (chase.Close != close >= 0) return close >= 0 ? "Luna is not close" : "Luna is close";
            if (session.Over != Tagged) return Tagged ? "the run goes on" : "the run is over";
            var left = swarm < 0 ? 0 : Math.Max(0, (swarm + Swarm - sim.Tick) / (double)RunSim.Rate);
            if (Math.Abs(basket.SwarmLeft(sim.PlayTime()) - left) > 1e-6) return $"fireflies for {basket.SwarmLeft(sim.PlayTime()):F2} s instead of {left:F2}";
            return null;
        }
    }

    /// <summary>Which powerups come, and the ball of yarn.</summary>
    public class PowerupTests
    {
        static readonly MoveSettings Set = new MoveSettings();

        [Test]
        public void Powerups_lie_where_the_jars_lay_and_all_kinds_come_equally_often()
        {
            var kinds = Enum.GetValues(typeof(Power)).Length;
            var counts = new int[kinds];
            var apart = 0;
            for (uint seed = 1; seed <= 100; seed++)
            {
                IReadOnlyList<Powerup> Lie(int rules)
                {
                    var pickups = new Pickups(Set, new Trail(seed, new Challenge { Rules = rules }));
                    pickups.Reveal(5600);
                    return pickups.Powerups;
                }
                var (now, jars) = (Lie(14), Lie(13));
                Assert.That(jars.All(p => p.Kind == Power.Fireflies));
                Assert.That(now.Select(p => (p.Lane, p.Distance, p.Height)), Is.EqualTo(jars.Select(p => (p.Lane, p.Distance, p.Height))));
                Assert.That(now.Take(2).Select(p => p.Kind), Is.EqualTo(new[] { Power.Fireflies, Power.Yarn }));
                Assert.That(now.Zip(now.Skip(1), (a, b) => a.Kind == b.Kind), Has.None.True, "Never the same twice in a row");
                foreach (var each in now) counts[(int)each.Kind]++;
                for (var kind = 0; kind < kinds; kind++)
                {
                    var at = Enumerable.Range(0, now.Count).Where(i => (int)now[i].Kind == kind).ToArray();
                    apart = Math.Max(apart, at.Zip(at.Skip(1), (a, b) => b - a).DefaultIfEmpty(0).Max());
                }
            }
            TestContext.WriteLine($"{string.Join(", ", counts.Select((c, i) => $"{(Power)i} {c}"))}. At most {apart} powerups from one to the next of its kind");
            Assert.That(counts.Min(), Is.GreaterThan(0.8 * counts.Max()));
            Assert.That(apart, Is.LessThanOrEqualTo(2 * kinds));
        }

        /// <summary>The ball of yarn on each trail, when he gets it and when he passes the rows that ask for a jump or slide after it.</summary>
        static IEnumerable<(uint seed, int ball, int[] asks)> Balls(int seeds)
        {
            for (uint seed = 1; seed <= seeds; seed++)
            {
                var run = new Guided(new Trail(seed), 900);
                var (ball, asks, row) = (-1, new List<int>(), 0);
                run.To(900, () =>
                {
                    var sim = run.Session.Sim;
                    if (ball < 0 && run.Session.Basket.Yarn) ball = sim.Tick;
                    for (; row < sim.NextRow; row++)
                        if (ball >= 0 && run.Trail[row][sim.TargetLane] is Hazard.Log or Hazard.Branch) asks.Add(row);
                });
                Assert.That(run.Session.Sim.Hits, Is.Zero);
                if (ball >= 0 && asks.Count > 3) yield return (seed, ball, asks.ToArray());
            }
        }

        [Test]
        public void The_next_hit_costs_him_the_yarn_and_not_the_run()
        {
            var tried = 0;
            foreach (var (seed, ball, asks) in Balls(40))
            {
                // Three in a row. The first takes the ball, the second brings Luna close and the third is the tag.
                var three = asks.Take(3).ToArray();
                var trail = new Trail(seed);
                if (Guided.At(trail, three[2]) - Guided.At(trail, three[1]) > 700) continue;
                var run = new Guided(trail, 1200, three.Contains).To(1200);
                var hits = run.Ticks(EventKind.Hit);
                Assert.That(hits.Length, Is.EqualTo(3), $"Seed {seed}");
                Assert.That(run.Ticks(EventKind.Fooled), Is.EqualTo(new[] { hits[0] }), $"Seed {seed}");
                Assert.That(run.Session.Chase.Fooled, Is.EqualTo(hits[0]));
                Assert.That(run.Ticks(EventKind.Chased), Is.EqualTo(new[] { hits[1] }), $"Seed {seed}");
                Assert.That(run.Ticks(EventKind.Tagged), Is.EqualTo(new[] { hits[2] }), $"Seed {seed}");
                tried++;
            }
            TestContext.WriteLine($"{tried} runs");
            Assert.That(tried, Is.GreaterThan(15));
        }

        [Test]
        public void Yarn_saves_him_while_Luna_is_close()
        {
            var tried = 0;
            for (uint seed = 1; seed <= 200 && tried < 15; seed++)
            {
                // A hit shortly before the ball, then one after it while she is still there.
                var plain = new Guided(new Trail(seed), 900);
                var (ball, asks, row) = (-1, new List<int>(), 0);
                plain.To(900, () =>
                {
                    var sim = plain.Session.Sim;
                    if (ball < 0 && plain.Session.Basket.Yarn) ball = sim.Tick;
                    for (; row < sim.NextRow; row++)
                        if (plain.Trail[row][sim.TargetLane] is Hazard.Log or Hazard.Branch) asks.Add(row);
                });
                int When(int r) => Guided.At(plain.Trail, r);
                var before = asks.Where(r => When(r) < ball - 60).DefaultIfEmpty(-1).Last();
                var after = asks.Where(r => When(r) > ball + 10).DefaultIfEmpty(-1).First();
                if (ball < 0 || before < 0 || after < 0 || When(after) - When(before) > 680) continue;
                var run = new Guided(new Trail(seed), 1000, r => r == before || r == after).To(1000);
                var hits = run.Ticks(EventKind.Hit);
                Assert.That(hits.Length, Is.EqualTo(2), $"Seed {seed}");
                Assert.That(hits[1] - hits[0], Is.LessThan(720));
                Assert.That(run.Ticks(EventKind.Chased), Is.EqualTo(new[] { hits[0] }));
                Assert.That(run.Ticks(EventKind.Fooled), Is.EqualTo(new[] { hits[1] }));
                Assert.That(run.Session.Over, Is.False, $"Seed {seed}");
                Assert.That(run.Session.Chase.Close, Is.False);
                Assert.That(run.Ticks(EventKind.Safe), Is.Empty, "She is gone for the yarn, not because six seconds are over");
                tried++;
            }
            Assert.That(tried, Is.EqualTo(15));
        }

        /// <summary>
        /// A hundred runs of 5,000 m with mistakes on everything there is. On every tick the yarn, Luna and the fireflies
        /// are as the referee says. Runs that end in a tag before that are checked as well, but do not count.
        /// </summary>
        [Test]
        public void Yarn_keeps_its_rules_on_a_hundred_long_runs_with_mistakes()
        {
            var (runs, tags, again, left) = (0, 0, 0, 0);
            var tried = new int[Enum.GetValues(typeof(Hazard)).Length];
            var saved = new List<(Hazard into, bool close)>();
            for (uint seed = 1; runs < 100; seed++)
            {
                Assert.That(seed, Is.LessThan(400), "Too many runs end early");
                var trail = new Trail(seed);
                var session = new RunSession(Set, trail, 0.07, true);
                var (pilot, referee) = (new Careless(trail, session, tried), new Referee(session));
                while (session.Sim.Distance() < 5000 && !session.Over)
                {
                    pilot.Drive(session);
                    session.Advance(1.0 / RunSim.Rate);
                    if (referee.Look() is string wrong) Assert.Fail($"Seed {seed}, tick {session.Sim.Tick}: {wrong}");
                }
                if (session.Over) tags++;
                else runs++;
                (again, left) = (again + referee.Again, left + referee.Left);
                saved.AddRange(referee.Saved);
            }
            var kinds = new[] { Hazard.Log, Hazard.Branch, Hazard.Trunk, Hazard.Boulder, Hazard.Ramp, Hazard.Wall };
            TestContext.WriteLine($"{runs} runs, and {tags} more with a tag. A ball took {string.Join(", ", kinds.Select(k => $"{saved.Count(s => s.into == k)} {k} ({saved.Count(s => s.into == k && s.close)} with Luna close)"))}. "
                + $"{again} balls after an earlier one was gone, {left} left alone");
            foreach (var kind in kinds)
            {
                Assert.That(saved.Count(s => s.into == kind), Is.GreaterThan(3), $"{kind}");
                // Too rare beside a ramp. Not one of these runs has it.
                if (kind != Hazard.Ramp) Assert.That(saved.Any(s => s.into == kind && s.close), $"{kind} with Luna close");
            }
            Assert.That(Math.Min(again, left), Is.GreaterThan(50));
        }

        /// <summary>
        /// For the fireflies berries lie in every lane, as many as when nothing but jars came. The other powerups have
        /// no more berries around them than any other place.
        /// </summary>
        [Test]
        public void Only_fireflies_have_more_berries_around_them_and_as_many_as_before()
        {
            var (berries, stretches) = (new int[Enum.GetValues(typeof(Power)).Length], new int[Enum.GetValues(typeof(Power)).Length]);
            for (uint seed = 1; seed <= 60; seed++)
            {
                var (now, jars) = (new Pickups(Set, new Trail(seed)), new Pickups(Set, new Trail(seed, new Challenge { Rules = 13 })));
                var pace = new Trail(seed).Pace;
                now.Reveal(4200);
                jars.Reveal(4200);
                foreach (var p in now.Powerups.Where(p => p.Distance < 4000))
                {
                    string[] Around(Pickups pickups) => pickups.Berries.Where(b => b.Distance > p.Distance && b.Distance < pace.Meters(pace.Seconds(p.Distance) + 7.9)).Select(b => b.ToString()).ToArray();
                    var around = Around(now);
                    berries[(int)p.Kind] += around.Length;
                    stretches[(int)p.Kind]++;
                    if (p.Kind == Power.Fireflies) Assert.That(around, Is.EqualTo(Around(jars)), $"Seed {seed} at {p.Distance:F0} m");
                }
            }
            var average = berries.Zip(stretches, (b, s) => b / (double)s).ToArray();
            TestContext.WriteLine($"Berries in the 8 s after one: {string.Join(", ", average.Select((a, i) => $"{(Power)i} {a:F1}"))}");
            Assert.That(average[0], Is.GreaterThan(1.5 * average.Skip(1).Max()));
        }

        [Test]
        public void He_carries_one_ball_and_a_second_stays_where_it_is()
        {
            var (left, others) = (0, 0);
            for (uint seed = 1; seed <= 30; seed++)
            {
                var run = new Guided(new Trail(seed), 3500).To(3500);
                var powerups = run.Session.Basket.Pickups.Powerups;
                var met = Enumerable.Range(0, powerups.Count).Where(i => powerups[i].Distance < 3490).ToArray();
                var got = run.Session.Basket.Events.Where(e => e.Kind == PickKind.Powerup).Select(e => e.Index).ToArray();
                var balls = met.Where(i => powerups[i].Kind == Power.Yarn).ToArray();
                // He is never hit, so he keeps the first one.
                Assert.That(got.Where(i => powerups[i].Kind == Power.Yarn), Is.EqualTo(balls.Take(1)), $"Seed {seed}");
                Assert.That(got.Where(i => powerups[i].Kind != Power.Yarn), Is.EqualTo(met.Where(i => powerups[i].Kind != Power.Yarn)), "It keeps no other one from him");
                Assert.That(run.Session.Basket.Yarn, Is.EqualTo(balls.Length > 0));
                (left, others) = (left + Math.Max(0, balls.Length - 1), others + got.Length - 1);
            }
            TestContext.WriteLine($"{left} second balls left alone, {others} other powerups taken");
            Assert.That(Math.Min(left, others), Is.GreaterThan(30));
        }

        [Test]
        public void A_new_run_starts_without_yarn()
        {
            var (seed, _, _) = Balls(5).First();
            var trail = new Trail(seed);
            Assert.That(new Guided(trail, 900).To(900).Session.Basket.Yarn, Is.True);
            Assert.That(new RunSession(Set, trail, 0.07, true).Basket.Yarn, Is.False);
        }

        [Test]
        public void A_dewdrop_starts_a_slide_that_ends_in_good_time_wherever_it_lies()
        {
            var (slides, shortest, longest, next) = (0, int.MaxValue, 0, double.MaxValue);
            for (uint seed = 1; seed <= 40; seed++)
            {
                var run = new Guided(new Trail(seed), 5500);
                var began = -1;
                var known = new Pickups(Set, new Trail(seed));
                known.Reveal(6000);
                run.To(5500, () =>
                {
                    var sim = run.Session.Sim;
                    if (sim.OnBelly && began < 0)
                    {
                        began = sim.Tick;
                        Assert.That(run.Got.Last(), Is.EqualTo((sim.Tick, Power.Dewdrop)), "On the tick he touches it");
                        // With today's numbers this can not fail: both come before the first dewdrop. It is here for whoever changes them.
                        foreach (var section in run.Trail.Sections.Where(s => s.Pattern == Pattern.First || s.Pattern == Pattern.FirstLog))
                            Assert.That(section.FirstRow, Is.LessThan(sim.NextRow).Or.GreaterThan(sim.Belly.Last), "He does not miss his first boulder or big log");
                    }
                    if (sim.OnBelly || began < 0) return;
                    (slides, shortest, longest) = (slides + 1, Math.Min(shortest, sim.Tick - began), Math.Max(longest, sim.Tick - began));
                    var pace = run.Trail.Pace;
                    var after = known.Powerups.Where(p => p.Distance > sim.Distance()).Select(p => pace.Seconds(p.Distance) - sim.TrailClock()).DefaultIfEmpty(99).First();
                    next = Math.Min(next, after);
                    began = -1;
                });
                Assert.That(run.Session.Sim.Hits, Is.Zero, $"Seed {seed}. The way of the berries is as safe after a slide");
                var fireflies = run.Got.Where(g => g.kind == Power.Fireflies).Select(g => g.tick).ToArray();
                foreach (var (tick, kind) in run.Got.Where(g => g.kind != Power.Fireflies))
                    Assert.That(fireflies.Any(f => f < tick && tick < f + new Challenge().SwarmTime * RunSim.Rate), Is.False, "Two powerups never work at once, apart from the yarn he carries");
            }
            TestContext.WriteLine($"{slides} slides of {shortest / 120.0:F2} to {longest / 120.0:F2} s. The next powerup is at least {next:F1} s off after one");
            Assert.That(slides, Is.GreaterThan(80));
            Assert.That(shortest, Is.GreaterThanOrEqualTo(4 * RunSim.Rate));
            Assert.That(longest, Is.LessThanOrEqualTo(6 * RunSim.Rate));
            Assert.That(next, Is.GreaterThan(15));
        }

        /// <summary>The fireflies stay eight seconds, and bring every berry they pass, however many slides came before them.</summary>
        [Test]
        public void Fireflies_do_as_much_after_a_slide()
        {
            var (after, berries) = (0, 0);
            for (uint seed = 1; seed <= 30; seed++)
            {
                var run = new Guided(new Trail(seed), 5500).To(5500);
                var (basket, slides, pace) = (run.Session.Basket, run.Ticks(EventKind.BellyOver), run.Trail.Pace);
                var got = basket.Events.Where(e => e.Kind is PickKind.Berry or PickKind.Fetched).Select(e => e.Index).ToHashSet();
                foreach (var (tick, _) in run.Got.Where(g => g.kind == Power.Fireflies && g.tick < run.Session.Sim.Tick - 9 * RunSim.Rate))
                {
                    Assert.That(basket.Events.First(e => e.Kind == PickKind.SwarmGone && e.Tick > tick).Tick, Is.EqualTo(tick + 8 * RunSim.Rate), $"Seed {seed}");
                    if (slides.Length == 0 || slides[0] > tick) continue;
                    after++;
                    var from = basket.Pickups.Powerups[basket.Events.First(e => e.Kind == PickKind.Powerup && e.Tick == tick).Index].Distance;
                    for (var i = 0; i < basket.Pickups.Berries.Count; i++)
                    {
                        var berry = basket.Pickups.Berries[i];
                        if (berry.Distance < from + 1 || berry.Distance > pace.Meters(pace.Seconds(from) + 7.8)) continue;
                        berries++;
                        Assert.That(got, Does.Contain(i), $"Seed {seed}, berry {i}");
                    }
                }
            }
            TestContext.WriteLine($"{after} jars after a slide, {berries} berries");
            Assert.That(after, Is.GreaterThan(50));
        }

        [Test]
        public void Luna_keeps_her_time_in_a_slide()
        {
            var tried = 0;
            for (uint seed = 1; seed <= 150; seed++)
            {
                // The rows that ask for a jump or slide before the first dewdrop.
                var plain = new Guided(new Trail(seed), 2500);
                var (drop, asks, row) = (-1, new List<int>(), 0);
                plain.To(2500, () =>
                {
                    var sim = plain.Session.Sim;
                    if (drop < 0 && sim.OnBelly) drop = sim.Tick;
                    for (; row < sim.NextRow; row++)
                        if (drop < 0 && plain.Trail[row][sim.TargetLane] is Hazard.Log or Hazard.Branch) asks.Add(row);
                });
                if (drop < 0 || asks.Count < 3) continue;
                // Two mistakes shortly before it. The first costs him the yarn, the second brings Luna close.
                var two = asks.Skip(asks.Count - 2).ToArray();
                var run = new Guided(new Trail(seed), 2500, two.Contains).To(2500);
                var (chased, belly) = (run.Ticks(EventKind.Chased), run.Ticks(EventKind.Belly));
                if (belly.Length == 0 || chased.Length == 0 || chased[0] > belly[0] || belly[0] - chased[0] > 600) continue;
                tried++;
                Assert.That(run.Session.Over, Is.False);
                // Six seconds of the player's time, though the trail goes by faster.
                Assert.That(run.Ticks(EventKind.Safe).First() - chased[0], Is.EqualTo(720), $"Seed {seed}");
            }
            TestContext.WriteLine($"{tried} slides with Luna close");
            Assert.That(tried, Is.GreaterThan(5));
        }

        [Test]
        public void A_run_with_every_powerup_can_be_rebuilt_at_any_frame_rate()
        {
            for (uint seed = 1; seed <= 6; seed++)
            {
                var asks = new HashSet<int> { 40, 71, 72, 120, 121, 170 };
                var run = new Guided(new Trail(seed), 3000, asks.Contains, false);
                var swipes = new List<(double time, Swipe swipe)>();
                run.Session.Used += (_, swipe) => swipes.Add((run.Session.Sim.PlayTime(), swipe.Value));
                run.To(3000);
                Assert.That(run.Got.Select(g => g.kind).Distinct().Count(), Is.EqualTo(3));
                foreach (var frame in new[] { 1 / 30.0, 1 / 60.0, 1 / 144.0, 0.1 })
                {
                    var again = new RunSession(Set, new Trail(seed), 0.07);
                    foreach (var (time, swipe) in swipes) again.Add(swipe, time);
                    while (again.Sim.Tick < run.Session.Sim.Tick) again.Advance(Math.Min(frame, (run.Session.Sim.Tick - again.Sim.Tick) / (double)RunSim.Rate));
                    Assert.That(again.Sim.Events.Select(e => (e.Tick, e.Kind, e.Lane, e.Row)), Is.EqualTo(run.Session.Sim.Events.Select(e => (e.Tick, e.Kind, e.Lane, e.Row))));
                    Assert.That(again.Basket.Events, Is.EqualTo(run.Session.Basket.Events));
                    Assert.That(again.Sim.Distance(), Is.EqualTo(run.Session.Sim.Distance()));
                }
            }
        }
    }
}
