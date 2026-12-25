using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using Unity.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace OttieRun.Tests
{
    /// <summary>
    /// What a run sounds and feels like. The rules are checked on the simulation alone, and the player, the
    /// switches and the settings sign in the real scene.
    /// </summary>
    public class SoundTests
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Branch = Hazard.Branch, Boulder = Hazard.Boulder;
        RunGame game;
        string realBest, realSwitches;
        readonly List<Noise> heard = new List<Noise>();
        readonly List<Shake> felt = new List<Shake>();
        RunSound Sound => game.Sound;

        [SetUp]
        public void Begin()
        {
            (realBest, realSwitches) = (Best.Key, Switches.Key);
            (Best.Key, Switches.Key) = ("test-best", "test-");
            Best.Forget();
            Switches.Forget();
            heard.Clear();
            felt.Clear();
            Buzz.Felt += felt.Add;
        }

        [TearDown]
        public void End()
        {
            Buzz.Felt -= felt.Add;
            Buzz.Pretend = null;
            Calm.Pretend = null;
            Best.Forget();
            Switches.Forget();
            (Best.Key, Switches.Key) = (realBest, realSwitches);
            Time.captureDeltaTime = 0;
            if (glass == null) return;
            game.Overlay.Document.panelSettings.targetTexture = null;
            glass.Release();
            glass = null;
        }

        // The rules

        static readonly Noise[] Powerups = { Noise.Yarn, Noise.Saved, Noise.Dewdrop, Noise.Splash, Noise.Flung, Noise.Shaken };

        /// <summary>Every cue of a run with these rows and swipes, with the second it was asked for.</summary>
        static List<(double at, Cue cue)> Listen(Course course, double until, params (double at, Swipe swipe)[] swipes)
        {
            var session = new RunSession(new MoveSettings(), course, 0.1, true);
            foreach (var (at, swipe) in swipes) session.Add(swipe, at);
            var cues = new RunCues();
            cues.Begin();
            var all = new List<(double, Cue)>();
            var fresh = new List<Cue>();
            while (session.Time < until && !session.Over)
            {
                session.Advance(1 / 60.0);
                fresh.Clear();
                cues.Follow(session.Sim, session.Ahead, -1, fresh);
                all.AddRange(fresh.Select(cue => (session.Time, cue)));
            }
            return all;
        }

        static string Names(IEnumerable<(double at, Cue cue)> cues) => string.Join(" ", cues.Select(e => e.cue));
        static Course One(Hazard kind) => new Course(100000, new Row(24, None, kind, None));

        [Test]
        public void Every_move_has_its_own_sound()
        {
            Assert.That(Names(Listen(One(None), 2, (0.5, Swipe.Left))), Is.EqualTo("Dodge"));
            Assert.That(Names(Listen(One(None), 3, (0.5, Swipe.Up))), Is.EqualTo("Jump Land"));
            Assert.That(Names(Listen(One(None), 3, (0.5, Swipe.Down))), Is.EqualTo("Slide"), "His feet never left the ground");
            Assert.That(Names(Listen(One(None), 2, (0.2, Swipe.Left), (0.8, Swipe.Left))), Is.EqualTo("Dodge"), "Nothing at the edge");
        }

        /// <summary>
        /// From rules 12 on, a jump or slide that is swiped too early during another one does nothing. The player
        /// must not hear or feel a move that never comes.
        /// </summary>
        [Test]
        public void A_swipe_that_does_nothing_is_silent([Values(Swipe.Up, Swipe.Down)] Swipe first, [Values(Swipe.Up, Swipe.Down)] Swipe second)
        {
            var move = new MoveSettings();
            var ahead = new Challenge().SwipeAhead;
            var lasts = first == Swipe.Up ? move.JumpTime : move.SlideTime;
            string With(params (double, Swipe)[] swipes) => Names(Listen(new Course(100000, new Row(200, None, None, None)) { SwipeAhead = ahead }, 4, swipes));
            var once = With((0.5, first));
            for (var after = 0.05; after < lasts - ahead - 0.02; after += 0.05)
                Assert.That(With((0.5, first), (0.5 + after, second)), Is.EqualTo(once), $"{after:F2} s into it");
            var next = second == Swipe.Up ? "Jump Land" : "Slide";
            Assert.That(With((0.5, first), (0.5 + lasts - ahead / 2, second)), Is.EqualTo($"{once} {next}"), "One that waits is heard once, when it starts");
        }

        [TestCase(Trunk, "HitWood [Thud]")]
        [TestCase(Log, "HitWood [Thud]")]
        [TestCase(Branch, "HitLeaves [Thud]")]
        [TestCase(Boulder, "[Pass] HitBoulder [Crash]")]
        public void Each_hazard_has_its_own_hit_and_then_Luna_comes(Hazard kind, string hit)
        {
            var cues = Listen(One(kind), 3.5);
            Assert.That(Names(cues), Is.EqualTo(hit + " Luna [Purr]"));
            Assert.That(cues.Last().cue.After, Is.EqualTo(0.15f), "The growl waits for the thud");
        }

        [Test]
        public void Luna_gives_up_after_six_seconds_and_a_second_hit_ends_it()
        {
            Assert.That(Names(Listen(One(Trunk), 12)), Does.EndWith("Luna [Purr] GivesUp"));
            var cues = Listen(new Course(100000, new Row(24, None, Trunk, None), new Row(48, None, Trunk, None)), 12);
            Assert.That(Names(cues), Is.EqualTo("HitWood [Thud] Luna [Purr] HitWood [Thud] Tag Pat [Pats]"));
            Assert.That(cues.Last().cue.After, Is.EqualTo((float)OttieMoves.TagDelay), "They wait until she reaches him");
        }

        [Test]
        public void He_lands_softly_on_moss_and_plainly_on_the_trail()
        {
            string On(string name) => Names(Listen(LogWays.Get(name, 8).Course, 18, LogWays.Get(name, 8).Swipes.Select(e => (e.at / 8, e.swipe)).ToArray()));
            Assert.That(On("ramp-jumps"), Does.Contain("Jump MossLand"));
            Assert.That(On("ramp-and-end"), Does.EndWith("Drop Land"));
        }

        static IEnumerable<string> Ways => LogWays.Names;

        /// <summary>Every way on and off a big log. A touch of the bark is always heard, and only a hit is felt.</summary>
        [Test]
        public void A_big_log_sounds_right([ValueSource(nameof(Ways))] string name, [Values(8, 11, 14)] double speed)
        {
            var way = LogWays.Get(name, speed);
            var pace = way.Course.Pace;
            var session = new RunSession(new MoveSettings(), way.Course, 0.1, true);
            foreach (var (at, swipe) in way.Swipes) session.Add(swipe, pace.Seconds(at));
            var cues = new RunCues();
            cues.Begin();
            var all = new List<Cue>();
            while (session.Time < pace.Seconds(LogWays.Start + LogWays.Long(speed)) + 2 && !session.Over)
            {
                session.Advance(1 / 60.0);
                cues.Follow(session.Sim, session.Ahead, -1, all);
            }
            TestContext.WriteLine(string.Join(" ", all));
            var events = session.Sim.Events;
            int Of(params EventKind[] kinds) => events.Count(e => kinds.Contains(e.Kind));
            int Heard(params Noise[] noises) => all.Count(cue => cue.Noise is Noise noise && noises.Contains(noise));
            Assert.That(Heard(Noise.Scramble), Is.EqualTo(Of(EventKind.Climb)));
            Assert.That(Heard(Noise.Drop), Is.EqualTo(Of(EventKind.Fall)));
            Assert.That(all.Count(cue => cue.Shake is Shake.Thud or Shake.Crash), Is.EqualTo(Of(EventKind.Hit)));
            var ticks = events.Where(e => e.Kind is EventKind.Hit or EventKind.Climb or EventKind.Bump).Select(e => e.Tick).Distinct().Count();
            Assert.That(Heard(Noise.HitLog, Noise.HitWood, Noise.HitLeaves, Noise.HitBoulder), Is.EqualTo(ticks), "One knock each");
        }

        [Test]
        public void The_chase_is_not_heard_after_the_yarn_has_saved_him()
        {
            // On this saved run she is close when a hit costs him the yarn.
            var (trail, swipes) = Trace.ReadRun(Saved(204));
            var session = new RunSession(new MoveSettings(), trail, 0.1, true);
            foreach (var (tick, swipe) in swipes) session.Add(swipe, tick / (double)RunSim.Rate);
            var cues = new RunCues();
            cues.Begin();
            var (all, saved) = (new List<Cue>(), 0);
            while (!session.Over && session.Sim.Distance() < 1200)
            {
                session.Advance(1 / 60.0);
                cues.Follow(session.Sim, session.Ahead, -1, all);
                Assert.That(cues.Chased, Is.EqualTo(session.Chase.Close), "Heard for exactly as long as she is close");
                if (cues.Relieved && session.Chase.Fooled >= 0) saved++;
            }
            Assert.That(session.Sim.Events.Count(e => e.Kind == EventKind.Fooled), Is.EqualTo(1));
            Assert.That(saved, Is.EqualTo(1));
        }

        [Test]
        public void His_feet_are_heard_on_moss_and_not_on_the_trail()
        {
            var way = LogWays.Get("ramp-and-end", 8);
            var sim = new RunSim(new MoveSettings(), way.Course);
            var cues = new RunCues();
            cues.Begin();
            var on = new List<Cue>();
            var off = new List<Cue>();
            var time = 0.0;
            while (sim.TrailClock() < way.Course.Pace.Seconds(LogWays.Start) + 1.7)
            {
                sim.Step();
                if (sim.Tick % 2 != 0) continue;
                cues.Follow(sim, 0, (float)(sim.PlayTime() * 36 % 24), sim.Floor() > 0.2 ? on : off);
                if (sim.Floor() > 0.2) time += 1 / 60.0;
            }
            Assert.That(off, Is.Empty);
            Assert.That(on.All(cue => cue.Noise == Noise.MossStep && cue.Volume == 1));
            Assert.That(on.Count, Is.EqualTo(time * 3).Within(1.01), "Two feet in every stride of 24 frames");
        }

        [Test]
        public void A_boulder_swells_until_it_reaches_him()
        {
            Assert.That(RunCues.Loud(3), Is.Zero);
            Assert.That(RunCues.Loud(0), Is.EqualTo(1));
            Assert.That(RunCues.Loud(-0.6), Is.Zero.Within(1e-6f));
            for (var left = 2.9; left > 0; left -= 0.1) Assert.That(RunCues.Loud(left - 0.1), Is.GreaterThan(RunCues.Loud(left)));

            var course = new Course(100000, new Row(24, Trunk, None, None), new Row(56, None, None, Boulder), new Row(100, None, Trunk, None));
            var sim = new RunSim(new MoveSettings(), course);
            var cues = new RunCues();
            cues.Begin();
            var met = course.Pace.Seconds(56);
            for (var i = 0; i < 1400; i++)
            {
                sim.Step();
                var (row, lane, seconds) = cues.Boulder(sim, 0);
                var left = met - sim.TrailClock();
                var near = left <= RunCues.Coming && left >= -RunCues.Gone;
                Assert.That(row, Is.EqualTo(near ? 1 : -1), $"{left:F2} s before");
                if (near) Assert.That((lane, seconds), Is.EqualTo((1, left)));
            }
        }

        /// <summary>Two in a row late in a run. The second is heard while the first still rolls away.</summary>
        [Test]
        public void The_second_of_two_boulders_is_heard_in_time()
        {
            var course = new Course(100000, new Row(110, Boulder, None, None), new Row(122, None, None, Boulder)) { Pace = new Pace(11, 11, 0) };
            var sim = new RunSim(new MoveSettings(), course);
            var cues = new RunCues();
            cues.Begin();
            var all = new List<Cue>();
            var last = 0f;
            while (sim.TrailClock() < course.Pace.Seconds(122))
            {
                sim.Step();
                cues.Follow(sim, 0, -1, all);
                var (row, _, seconds) = cues.Boulder(sim, 0);
                var loud = row < 0 ? 0 : RunCues.Loud(seconds);
                Assert.That(loud, Is.EqualTo(last).Within(0.04f), "It never jumps");
                last = loud;
                if (course.Pace.Seconds(122) - sim.TrailClock() < 0.85) Assert.That(row, Is.EqualTo(1));
            }
            Assert.That(all.Count(cue => cue.Shake == Shake.Pass), Is.EqualTo(2));
        }

        // The player

        /// <summary>The scene as it opens, with the loading picture already gone when a run is started.</summary>
        IEnumerator Launch(bool opening = false)
        {
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            Sound.Heard += heard.Add;
            yield return null;
            if (!opening) yield break;
            yield return Until(() => !game.Overlay.Loading);
            yield return Seconds(1.2f);
        }

        static IEnumerator Until(Func<bool> done, float seconds = 60)
        {
            var end = Time.time + seconds;
            while (!done())
            {
                Assert.That(Time.time, Is.LessThan(end), "Took too long");
                yield return null;
            }
        }

        static IEnumerator Seconds(float seconds)
        {
            var end = Time.time + seconds;
            while (Time.time < end) yield return null;
        }

        [UnityTest]
        public IEnumerator Every_sound_is_there_and_loaded_before_the_first_tap()
        {
            yield return Launch(true);
            Assert.That(Sound.Ready, Is.True);
            var book = Book();
            foreach (Noise noise in Enum.GetValues(typeof(Noise)))
            {
                Assert.That(book.Clips(noise), Is.Not.Empty, $"{noise}");
                foreach (var clip in book.Clips(noise)) Assert.That(clip.loadState, Is.EqualTo(AudioDataLoadState.Loaded), clip.name);
            }
            Assert.That((book.chase.samples, book.pace.samples), Is.EqualTo((book.calm.samples, book.calm.samples)), "They stay in step");
            Assert.That(book.calm.samples / (double)book.calm.frequency, Is.EqualTo(128 * 0.4), "32 bars of four beats");
        }

        SoundBook Book() => (SoundBook)typeof(RunSound)
            .GetField("book", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(Sound);

        [UnityTest]
        public IEnumerator The_tune_follows_the_chase()
        {
            yield return Launch(true);
            Assert.That(Sound.Tune, Is.EqualTo(0.25f).Within(0.01f), "Soft under the opening");
            Assert.That(Sound.Open, Is.Zero, "And muffled");
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(false, 1);
            yield return Until(() => game.Session.Chase.Close);
            Assert.That(Sound.Tune, Is.EqualTo(0.6f).Within(0.01f));
            Assert.That(Sound.Open, Is.EqualTo(1));
            yield return Seconds(0.12f);
            Assert.That(Sound.Near, Is.EqualTo(1), "The chase is there with the thud");
            Assert.That(Voice("Pace").volume, Is.Zero, "It has drums of its own");
            yield return Until(() => !game.Session.Chase.Close);
            Assert.That(heard, Has.Member(Noise.GivesUp));
            yield return Seconds(0.1f);
            Assert.That(Sound.Tune, Is.EqualTo(0.3f).Within(0.01f), "It makes room for the short tune");
            yield return Seconds(0.65f);
            Assert.That(Sound.Near, Is.Zero, "Calm again by the next beat");
            yield return Seconds(1.2f);
            Assert.That(Sound.Tune, Is.EqualTo(0.6f).Within(0.01f));
            var (calm, chase, pace) = Sound.At;
            Assert.That(chase, Is.EqualTo(calm).Within(4096), "Side by side");
            Assert.That(pace, Is.EqualTo(calm).Within(4096), "Side by side");
            Assert.That(felt.Take(2), Is.EqualTo(new[] { Shake.Thud, Shake.Purr }));
        }

        [UnityTest]
        public IEnumerator The_drums_join_in_as_he_gets_faster()
        {
            yield return Launch();
            foreach (var (speed, top, drums) in new[] { (8.0, 8.0, 0f), (11, 11, 0), (11, 13, 0), (12, 13, 0.5f), (13, 13, 1) })
            {
                game.RunOn(new Course(100000, new Row(5000, None, None, None)) { Pace = new Pace(speed, top, top > speed ? 1e6 : 0) });
                yield return Seconds(0.2f);
                Assert.That(Sound.Drums, Is.EqualTo(drums).Within(0.01f), $"{speed} m/s in a run that reaches {top}");
            }
        }

        /// <summary>The pace of a real run. Nothing joins in before 900 m, and they are all there at the last step.</summary>
        [UnityTest]
        public IEnumerator The_drums_swell_over_a_whole_run()
        {
            yield return Launch();
            var last = 0f;
            foreach (var meters in new[] { 0, 500, 900, 1000, 2000, 3000, 4000, 5000, 6000 })
            {
                var pace = new Challenge { Ahead = meters }.Pace();
                game.RunOn(new Course(100000, new Row(5000, None, None, None)) { Pace = pace });
                yield return Seconds(0.2f);
                TestContext.WriteLine($"{meters} m, {pace.Speed(0):F2} m/s, drums {Sound.Drums:F2}");
                if (meters <= 900) Assert.That(Sound.Drums, Is.Zero, $"{meters} m");
                else if (meters < 5000) Assert.That(Sound.Drums, Is.GreaterThan(last + 0.1f), $"{meters} m");
                else Assert.That(Sound.Drums, Is.EqualTo(1).Within(1e-4f), $"{meters} m");
                last = Sound.Drums;
            }
        }

        /// <summary>His real stride gets faster with the run. Each foot is still heard once, evenly, on top of a log.</summary>
        [UnityTest]
        public IEnumerator His_feet_keep_time_on_moss([Values(8, 11, 13)] double speed)
        {
            yield return Launch();
            var steps = new List<double>();
            Sound.Heard += noise => { if (noise == Noise.MossStep) steps.Add(game.Session.Time); };
            var course = LogWays.Get("ramp-and-end", speed).Course;
            game.RunOn(course);
            yield return Until(() => game.Session.Time > course.Pace.Seconds(LogWays.Start + LogWays.Long(speed)) + 1);
            var gaps = steps.Zip(steps.Skip(1), (a, b) => b - a).ToArray();
            TestContext.WriteLine($"{speed} m/s: {steps.Count} steps, {string.Join(" ", gaps.Select(gap => $"{gap:F3}"))} s apart");
            Assert.That(steps.Count, Is.GreaterThanOrEqualTo(5));
            Assert.That(gaps.Max() - gaps.Min(), Is.LessThan(0.05), "None is missed and none is heard twice");
        }

        [UnityTest]
        public IEnumerator A_pause_or_a_call_holds_everything_still()
        {
            yield return Launch();
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(false, 1);
            yield return Until(() => game.Session.Chase.Close);
            Assert.That(heard, Has.No.Member(Noise.Luna));
            heard.Clear();
            felt.Clear();
            // What iOS does for a call or the app switcher.
            game.SendMessage("OnApplicationFocus", false);
            game.SendMessage("OnApplicationPause", true);
            // iOS draws no more frames now, so it has to be still already.
            Assert.That(Sound.Open, Is.Zero);
            Assert.That(Sound.GetComponentsInChildren<AudioSource>().Where(source => source.isPlaying && !source.loop), Is.Empty);
            yield return Seconds(2);
            Assert.That(heard, Is.Empty, "The growl waits, and leaving makes no sound of its own");
            Assert.That(felt, Is.Empty);
            Assert.That(Sound.Open, Is.Zero, "The tune goes on, muffled");
            Assert.That(Sound.Tune, Is.EqualTo(0.4f).Within(0.01f));
            game.SendMessage("OnApplicationPause", false);
            game.SendMessage("OnApplicationFocus", true);
            yield return Seconds(1);
            Assert.That(heard, Is.Empty, "Only a tap goes on");
            game.Primary();
            Assert.That((heard.Single(), felt.Single()), Is.EqualTo((Noise.Tap, Shake.Tap)));
            yield return Until(() => game.Stage == Stage.Running);
            yield return Seconds(0.2f);
            Assert.That(heard, Has.Member(Noise.Luna));
            Assert.That(felt, Has.Member(Shake.Purr));
            Assert.That(Sound.Near, Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator Half_a_growl_stays_away_once_sounds_are_off()
        {
            yield return Launch();
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(false, 1);
            yield return Until(() => heard.Contains(Noise.Luna));
            yield return Seconds(0.2f);
            game.Pause();
            yield return Seconds(0.2f);
            Switches.Set(Switch.Sounds, false);
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            yield return null;
            var playing = Sound.GetComponentsInChildren<AudioSource>().Where(source => source.isPlaying).Select(source => source.name);
            Assert.That(playing, Is.EquivalentTo(new[] { "Calm", "Chase", "Pace" }));
        }

        AudioSource Voice(string name) => Sound.GetComponentsInChildren<AudioSource>().Single(source => source.name == name);

        /// <summary>The app goes away while she growls. The growl holds still, and goes on from there after the tap.</summary>
        [UnityTest]
        public IEnumerator Half_a_growl_waits_while_the_app_is_away()
        {
            yield return Launch();
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(false, 1);
            yield return Until(() => heard.Contains(Noise.Luna));
            yield return Seconds(0.2f);
            var growl = Sound.GetComponentsInChildren<AudioSource>().Single(source => source.clip == Book().Clips(Noise.Luna)[0]);
            Assert.That(growl.isPlaying, Is.True);
            game.SendMessage("OnApplicationFocus", false);
            game.SendMessage("OnApplicationPause", true);
            Assert.That(growl.isPlaying, Is.False);
            var at = growl.timeSamples;
            Assert.That(at, Is.Positive);
            yield return Seconds(1);
            game.SendMessage("OnApplicationPause", false);
            game.SendMessage("OnApplicationFocus", true);
            yield return Seconds(0.5f);
            Assert.That((growl.isPlaying, growl.timeSamples), Is.EqualTo((false, at)));
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            yield return null;
            yield return null;
            Assert.That(growl.isPlaying, Is.True);
            Assert.That(growl.timeSamples, Is.GreaterThanOrEqualTo(at));
            Assert.That(heard.Count(noise => noise == Noise.Luna), Is.EqualTo(1), "It is the same growl");
        }

        /// <summary>A call that is only a banner. The app stays in front, so only the sound is told.</summary>
        [UnityTest]
        public IEnumerator A_call_in_a_banner_pauses_the_run()
        {
            yield return Launch();
            game.RunOn(new Course(100000, new Row(5000, None, None, None)));
            yield return Seconds(0.5f);
            heard.Clear();
            Buzz.PretendCall(true);
            yield return null;
            yield return null;
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused));
            Assert.That(heard, Is.Empty);
            yield return Seconds(1);
            var before = Sound.At.calm;
            Buzz.PretendCall(false);
            yield return null;
            yield return null;
            Assert.That(Mathf.Abs(Sound.At.calm - before), Is.GreaterThan(48000), "The loops were started again, whatever they say");
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused), "Only a tap goes on");
        }

        /// <summary>Unity may say that a loop plays while the phone holds it still.</summary>
        [UnityTest]
        public IEnumerator A_loop_that_stands_still_is_started_again()
        {
            yield return Launch();
            // In real time, because a test frame is much shorter than it says.
            Time.captureDeltaTime = 0;
            game.RunOn(new Course(100000, new Row(5000, None, None, None)));
            yield return Seconds(1);
            var calm = Voice("Calm");
            calm.pitch = 0;
            yield return Seconds(0.1f);
            var stuck = calm.timeSamples;
            Assert.That((calm.isPlaying, stuck > 0), Is.EqualTo((true, true)));
            yield return Until(() => calm.timeSamples != stuck, 10);
        }

        void Say(Noise noise) => typeof(RunSound)
            .GetMethod("Play", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(Sound, new object[] { new Cue(noise) });

        /// <summary>Strawberries come up to ten times a second. They may not cut her growl or a hit.</summary>
        [UnityTest]
        public IEnumerator Small_sounds_never_cut_the_growl_or_a_hit()
        {
            yield return Launch();
            game.enabled = false;
            Say(Noise.Luna);
            Say(Noise.HitWood);
            var big = Sound.GetComponentsInChildren<AudioSource>().Where(source => source.isPlaying && !source.loop).ToArray();
            var clips = big.Select(source => source.clip).ToArray();
            Assert.That(big.Length, Is.EqualTo(2));
            for (var i = 0; i < 40; i++) Say(Noise.Slide);
            for (var i = 0; i < 40; i++)
            {
                Say(Noise.Berry);
                Sound.Show(Mood.Running, 0.1f);
            }
            Assert.That(heard.Count(noise => noise == Noise.Berry), Is.EqualTo(40));
            Assert.That(big.Select(source => source.clip), Is.EqualTo(clips));
            Assert.That(big.All(source => source.isPlaying));
            Assert.That(Sound.GetComponentsInChildren<AudioSource>().Count(source => source.isPlaying && source.name.StartsWith("Voice")), Is.EqualTo(10), "And every voice is used");
            for (var i = 0; i < 12; i++) Say(Noise.HitWood);
            Assert.That(heard.Count(noise => noise == Noise.HitWood), Is.EqualTo(13), "A hit is always heard");
        }

        /// <summary>
        /// A soft pop for each berry but never a buzz of them, one tap to feel for the jar and none for a berry. The
        /// fireflies are heard for as long as they stay, softer as they leave, and not behind a pause or a switch.
        /// </summary>
        [UnityTest]
        public IEnumerator Berries_and_fireflies_are_heard()
        {
            yield return Launch();
            game.FixedSeed = 209;
            game.Retry();
            game.Autopilot(false, -1);
            felt.Clear();
            var times = new List<float>();
            void Note(Noise noise) { if (noise == Noise.Berry) times.Add(Time.time); }
            Sound.Heard += Note;
            var loop = Voice("Fireflies");
            yield return Until(() => heard.Contains(Noise.Jar));
            Assert.That(felt.Count(shake => shake == Shake.Tap), Is.EqualTo(1));
            var before = game.Session.Basket.Berries;
            yield return Seconds(1);
            Assert.That(game.Session.Basket.Berries, Is.GreaterThan(before + 3));
            Assert.That(felt.Count(shake => shake == Shake.Tap), Is.EqualTo(1), "Berries are not felt");
            Assert.That(loop.isPlaying && loop.volume == 1);
            game.Pause();
            yield return Seconds(0.5f);
            Assert.That(loop.isPlaying, Is.False, "Behind a pause");
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            yield return Seconds(0.5f);
            Assert.That(loop.isPlaying && loop.volume == 1);
            Switches.Set(Switch.Sounds, false);
            yield return Seconds(0.1f);
            Assert.That(loop.isPlaying, Is.False, "Behind the switch");
            Switches.Set(Switch.Sounds, true);
            var last = 1f;
            double Left() => game.Session.Basket.SwarmLeft(game.Session.Sim.PlayTime(game.Session.Ahead));
            yield return Until(() => Left() < 2.9);
            for (; Left() > 0; last = loop.volume)
            {
                yield return null;
                Assert.That(loop.volume, Is.LessThanOrEqualTo(last));
            }
            yield return Seconds(0.3f);
            Assert.That(loop.isPlaying, Is.False, "They have left");
            Sound.Heard -= Note;
            Assert.That(times.Zip(times.Skip(1), (a, b) => b - a).Min(), Is.GreaterThan(0.066f));
            var got = game.Session.Basket.Berries;
            TestContext.WriteLine($"{times.Count} pops for {got} berries");
            Assert.That(times.Count, Is.InRange(got * 0.6, got));

            // Leaving in the middle of a swarm says nothing, and neither does the next run.
            // The next jar can be minutes away, behind yarn and dewdrops. The first one is not.
            game.Retry();
            game.Autopilot(false, -1);
            yield return Until(() => Left() > 6);
            yield return Seconds(0.5f);
            game.SendMessage("OnApplicationFocus", false);
            Assert.That(loop.volume, Is.Zero);
            game.Retry();
            yield return Seconds(1);
            Assert.That(loop.isPlaying, Is.False);
        }

        /// <summary>The water runs for as long as he slides, thinner at the end, and not behind a pause, a switch or a new run.</summary>
        [UnityTest]
        public IEnumerator The_water_of_a_slide_is_heard()
        {
            yield return Launch();
            game.ReplayLog(Saved(204));
            var water = Voice("Water");
            Time.captureDeltaTime = 1 / 20f;
            yield return Until(() => game.Session.Sim.OnBelly, 240);
            Time.captureDeltaTime = 1 / 60f;
            yield return Seconds(0.5f);
            Assert.That(heard, Has.Member(Noise.Dewdrop).And.Member(Noise.Splash));
            Assert.That((water.isPlaying, water.volume), Is.EqualTo((true, 1f)));
            Switches.Set(Switch.Sounds, false);
            yield return null;
            yield return null;
            Assert.That(water.isPlaying, Is.False);
            Switches.Set(Switch.Sounds, true);
            yield return Seconds(0.1f);
            Assert.That(water.isPlaying);
            game.Pause();
            yield return Seconds(0.5f);
            Assert.That(water.isPlaying, Is.False, "Behind a pause");
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            yield return Seconds(0.3f);
            Assert.That(water.isPlaying);
            yield return Until(() => game.Session.Sim.BellyLeft() < 0.1);
            Assert.That(water.volume, Is.InRange(0.8f * SlideWater.Thin, 1.5f * SlideWater.Thin));
            yield return Seconds(0.3f);
            Assert.That(water.isPlaying, Is.False, "He is up again");

            // Leaving in the middle of a slide, and the next run.
            game.ReplayLog(Saved(204));
            Time.captureDeltaTime = 1 / 20f;
            yield return Until(() => game.Session.Sim.OnBelly, 240);
            yield return Seconds(0.5f);
            Assert.That(water.isPlaying);
            game.SendMessage("OnApplicationFocus", false);
            Assert.That(water.volume, Is.Zero);
            game.Retry();
            yield return Seconds(0.5f);
            Assert.That(water.isPlaying, Is.False);
        }

        // The balance that Din approved on 24 December 2026, in dB against each clip's own file: first the preview,
        // and in the last lines the boulder and big log sounds as they are in the film, and the berry and the powerups,
        // which are a proposal.
        static readonly (Noise noise, float level)[] Approved =
        {
            (Noise.Tap, 0), (Noise.Jump, 0), (Noise.Land, 0), (Noise.Slide, 0), (Noise.Dodge, 0), (Noise.HitWood, 0),
            (Noise.HitLeaves, 0), (Noise.Luna, 0), (Noise.Pat, 0), (Noise.GivesUp, -4), (Noise.Tag, 0), (Noise.NewBest, 0),
            (Noise.Switch, 0), (Noise.HitBoulder, 0), (Noise.HitLog, 0), (Noise.Scramble, 0), (Noise.Drop, 0), (Noise.MossLand, 0), (Noise.MossStep, 0),
            (Noise.Berry, 0), (Noise.Jar, 0),
            (Noise.Yarn, 0), (Noise.Saved, 0), (Noise.Dewdrop, 0), (Noise.Splash, 0), (Noise.Flung, 0), (Noise.Shaken, 0),
        };
        const float ApprovedForest = 0, ApprovedTune = -4.4f, ApprovedOpening = -12.2f;

        /// <summary>RunCues may ask for a softer sound, which the check of the levels below does not see.</summary>
        [Test]
        public void Only_a_knock_that_does_not_count_is_softer()
        {
            var all = new List<Cue>();
            foreach (var kind in new[] { Trunk, Log, Branch, Boulder })
            {
                all.AddRange(Listen(One(kind), 12).Select(e => e.cue));
                all.AddRange(Listen(new Course(100000, new Row(24, None, kind, None), new Row(48, None, kind, None)), 12).Select(e => e.cue));
            }
            all.AddRange(Listen(One(None), 4, (0.5, Swipe.Left), (1, Swipe.Up), (2.5, Swipe.Down)).Select(e => e.cue));
            foreach (var name in LogWays.Names)
            {
                var way = LogWays.Get(name, 8);
                all.AddRange(Listen(way.Course, 20, way.Swipes.Select(e => (e.at / 8, e.swipe)).ToArray()).Select(e => e.cue));
            }
            // The side of the same big log twice. Only the first time counts.
            all.AddRange(Listen(LogWays.Get("into-side", 8).Course, 20, ((LogWays.Start - 6) / 8, Swipe.Left),
                (LogWays.Start / 8 + 0.4, Swipe.Right), (LogWays.Start / 8 + 1.1, Swipe.Right)).Select(e => e.cue));
            foreach (var cue in all.Where(cue => cue.Noise != null))
                Assert.That(cue.Volume, cue.Noise == Noise.HitLog ? Is.EqualTo(1).Or.EqualTo(0.5f) : Is.EqualTo(1), $"{cue}");
            // Two are not from a run. The steps need his stride and what he picks up a trail, which other checks have.
            var others = new[] { Noise.Tap, Noise.Switch, Noise.NewBest, Noise.MossStep, Noise.Berry, Noise.Jar }.Concat(Powerups).ToArray();
            Assert.That(all.Select(cue => cue.Noise).OfType<Noise>().Distinct(), Is.EquivalentTo(Enum.GetValues(typeof(Noise)).Cast<Noise>().Except(others)));
            Assert.That(all.Any(cue => cue.Noise == Noise.HitLog && cue.Volume == 0.5f));
        }

        static string Saved(int seed) =>
            System.IO.File.ReadAllText(System.IO.Path.Combine(Application.dataPath, $"Tests/PlayMode/Replays/Seed-{seed}-log.csv"));

        /// <summary>
        /// The yarn and the dewdrop on three saved runs, in a run and out of a jump. Each thing that happens is heard once,
        /// what he knocks aside does not feel like a hit, and nothing of the slide goes on after it.
        /// </summary>
        [Test]
        public void The_yarn_and_the_slide_are_heard_when_they_happen()
        {
            var landed = 0;
            foreach (var seed in new[] { 204, 405, 46 })
            {
                var (trail, swipes) = Trace.ReadRun(Saved(seed));
                var (session, cues, fresh) = (new RunSession(new MoveSettings(), trail, 0.07, true), new RunCues(), new List<Cue>());
                foreach (var (tick, swipe) in swipes) session.Add(swipe, (double)tick / RunSim.Rate);
                cues.Begin();
                var (all, wet) = (new List<(int tick, Cue cue)>(), new List<int>());
                while (!session.Over && session.Time < 300)
                {
                    session.Advance(1 / 60.0);
                    fresh.Clear();
                    cues.Follow(session.Sim, session.Ahead, -1, fresh);
                    cues.Pick(session.Basket, fresh);
                    all.AddRange(fresh.Select(cue => (session.Sim.Tick, cue)));
                    if (cues.Wet) wet.Add(session.Sim.Tick);
                }
                var events = session.Sim.Events;
                var got = session.Basket.Events.Where(e => e.Kind == PickKind.Powerup).ToLookup(e => session.Basket.Pickups.Powerups[e.Index].Kind, e => e.Tick);
                void Same(Noise noise, IEnumerable<int> ticks) =>
                    Assert.That(all.Where(a => a.cue.Noise == noise).Select(a => a.tick), Is.EqualTo(ticks).Within(1), $"Seed {seed}, {noise}");
                IEnumerable<int> Ticks(EventKind kind) => events.Where(e => e.Kind == kind).Select(e => e.Tick);
                Same(Noise.Jar, got[OttieRun.Power.Fireflies]);
                Same(Noise.Yarn, got[OttieRun.Power.Yarn]);
                Same(Noise.Dewdrop, got[OttieRun.Power.Dewdrop]);
                Same(Noise.Saved, Ticks(EventKind.Fooled));
                Same(Noise.Flung, Ticks(EventKind.Knock));
                Same(Noise.Shaken, Ticks(EventKind.BellyOver));
                Assert.That(got[OttieRun.Power.Dewdrop].Any(), $"Seed {seed}");
                foreach (var from in Ticks(EventKind.Belly))
                {
                    var to = Ticks(EventKind.BellyOver).First(tick => tick > from);
                    var during = all.Where(a => a.tick > from && a.tick < to).ToArray();
                    // None of these slides goes over a big log, where he could fall into the water once more.
                    Assert.That(all.Where(a => a.tick >= from && a.tick < to).Count(a => a.cue.Noise == Noise.Splash), Is.EqualTo(1), $"Seed {seed}");
                    Assert.That(during.Select(a => a.cue.Noise), Has.None.EqualTo(Noise.Land).And.None.EqualTo(Noise.MossLand).And.None.EqualTo(Noise.HitWood));
                    Assert.That(during.Select(a => a.cue.Shake), Has.None.EqualTo(Shake.Thud).And.None.EqualTo(Shake.Crash));
                    Assert.That(wet.Count(tick => tick > from && tick < to), Is.GreaterThan((to - from) / 2 * 0.8f));
                    Assert.That(wet.Any(tick => tick > to && tick < to + 60), Is.False);
                    if (wet.Any(tick => Math.Abs(tick - from) <= 2)) continue;
                    landed++;
                    var down = events.First(e => e.Kind == EventKind.Land && e.Tick >= from).Tick;
                    Assert.That(wet.Any(tick => tick >= from && tick < down - 2), Is.False, "Nothing rushes while he is in the air");
                }
            }
            TestContext.WriteLine($"{landed} slides out of a jump");
            Assert.That(landed, Is.GreaterThan(0));
        }

        /// <summary>
        /// On seed 49 he slides into a blunt end. The water lifts him, so his paws are not heard on the bark, and he comes
        /// down with a splash on the other side.
        /// </summary>
        [Test]
        public void He_does_not_scramble_up_a_log_on_his_belly()
        {
            var (session, pilot, cues, fresh) = (new RunSession(new MoveSettings(), new Trail(49), 0.07, true), new Pilot(49, 48, 49), new RunCues(), new List<Cue>());
            cues.Begin();
            var heard = new List<(bool belly, Noise? noise)>();
            while (session.Time < 97)
            {
                pilot.Drive(session);
                session.Advance(1 / 60.0);
                fresh.Clear();
                cues.Follow(session.Sim, session.Ahead, -1, fresh);
                heard.AddRange(fresh.Select(cue => (session.Sim.OnBelly, cue.Noise)));
            }
            var events = session.Sim.Events;
            int from = events.Last(e => e.Kind == EventKind.Belly).Tick, to = events.Last(e => e.Kind == EventKind.BellyOver).Tick;
            Assert.That(events.Count(e => e.Kind == EventKind.Climb && e.Tick > from && e.Tick < to), Is.EqualTo(1), "He goes up a blunt end");
            Assert.That(events.Count(e => e.Kind == EventKind.Fall && e.Tick > from && e.Tick < to), Is.EqualTo(1), "And off the log");
            Assert.That(heard.Where(h => h.belly).Select(h => h.noise), Has.None.EqualTo(Noise.Scramble));
            Assert.That(heard.Count(h => h.belly && h.noise == Noise.Splash), Is.EqualTo(2), "As he dives and as he comes down");
        }

        /// <summary>After the growl has passed the tune makes room for a flourish. After the yarn there is none, so it goes on as loud.</summary>
        [UnityTest]
        public IEnumerator The_yarn_brings_the_calm_tune_back_without_a_dip()
        {
            yield return Launch();
            game.ReplayLog(Saved(204));
            Time.captureDeltaTime = 1 / 20f;
            yield return Until(() => game.Session.Time > 55, 240);
            Time.captureDeltaTime = 1 / 60f;
            yield return Until(() => game.Session.Chase.Close);
            yield return Seconds(1);
            var before = Sound.Tune;
            Assert.That(before, Is.GreaterThan(0));
            Assert.That(Sound.Near, Is.EqualTo(1), "The tune of the chase");
            yield return Until(() => game.Session.Chase.Fooled >= 0);
            var least = before;
            for (var i = 0; i < 180; i++)
            {
                yield return null;
                least = Mathf.Min(least, Sound.Tune);
            }
            Assert.That(heard, Has.Member(Noise.Saved).And.No.Member(Noise.GivesUp));
            Assert.That(Sound.Near, Is.Zero, "The calm one again");
            Assert.That(least, Is.EqualTo(before).Within(0.001f));
        }

        /// <summary>
        /// Listens to what Unity really puts out and compares it with the files. Everything may be softer or
        /// louder together, but nothing may move against the rest.
        /// </summary>
        [UnityTest]
        public IEnumerator Everything_is_as_loud_as_in_the_preview()
        {
            yield return Launch(true);
            game.enabled = false;
            var whole = 20 * Mathf.Log10(AudioListener.volume);
            var levels = new List<(string name, float level, float wanted)>();
            var took = new List<float>();
            AudioRenderer.Start();
            try
            {
                yield return Take(1, Mood.Silent);
                var from = Voice("Forest").timeSamples;
                yield return Take(2, Mood.Silent);
                levels.Add(("Forest", Power(took) - Power(Samples(Book().forest, from, took.Count / 2)), ApprovedForest));
                Voice("Forest").mute = true;
                yield return Take(1, Mood.Opening);
                from = Voice("Calm").timeSamples;
                yield return Take(1.5f, Mood.Opening);
                levels.Add(("the opening", Power(took) - Power(Samples(Book().calm, from, took.Count / 2)), ApprovedOpening));
                foreach (var (near, clip, name) in new[] { (0f, Book().calm, "Calm"), (1, Book().chase, "Chase") })
                {
                    yield return Take(1, Mood.Running, near);
                    from = Voice(name).timeSamples;
                    yield return Take(1.5f, Mood.Running, near);
                    levels.Add((name, Power(took) - Power(Samples(clip, from, took.Count / 2)), ApprovedTune));
                }
                yield return Take(0.5f, Mood.Silent);
                foreach (var (noise, level) in Approved)
                {
                    Say(noise);
                    var clip = Sound.GetComponentsInChildren<AudioSource>().Single(source => source.isPlaying && !source.loop).clip;
                    yield return Take(clip.length + 0.1f, Mood.Silent);
                    levels.Add(($"{noise}", Power(took) - Power(Samples(clip, 0, took.Count / 2, false)), level));
                }
            }
            finally
            {
                AudioRenderer.Stop();
            }
            foreach (var (name, level, wanted) in levels) TestContext.WriteLine($"{name}: {level - whole:F1} dB, approved {wanted:F1}");
            foreach (var (name, level, wanted) in levels) Assert.That(level - whole, Is.EqualTo(wanted).Within(0.7f), name);

            IEnumerator Take(float seconds, Mood mood, float near = 0)
            {
                took.Clear();
                var field = typeof(RunSound).GetField("near", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                for (var end = Time.time + seconds; Time.time < end;)
                {
                    // Show eases it back a little, which one more frame of the chase makes up for.
                    field.SetValue(Sound, near > 0 ? 1.2f : 0);
                    Sound.Show(mood, 1 / 60f);
                    yield return null;
                    using var part = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.Temp);
                    Assert.That(AudioRenderer.Render(part), Is.True);
                    took.AddRange(part);
                }
            }
        }

        /// <summary>Part of a clip with two channels, around its end or with silence after it.</summary>
        static List<float> Samples(AudioClip clip, int from, int count, bool around = true)
        {
            Assert.That(clip.channels, Is.EqualTo(2), $"{clip.name} would play 3 dB softer");
            var all = new float[clip.samples * 2];
            Assert.That(clip.GetData(all, 0), Is.True);
            return Enumerable.Range(from * 2, count * 2).Select(i => around ? all[i % all.Length] : i < all.Length ? all[i] : 0).ToList();
        }

        static float Power(List<float> samples) => 10 * Mathf.Log10((float)samples.Average(each => (double)each * each) + 1e-12f);

        /// <summary>A call or new headphones can end everything that plays. The game has to start it again itself.</summary>
        [UnityTest]
        public IEnumerator The_tune_comes_back_after_the_phone_stopped_it()
        {
            yield return Launch();
            game.RunOn(new Course(100000, new Row(5000, None, None, None)));
            yield return Seconds(0.5f);
            foreach (var source in Sound.GetComponentsInChildren<AudioSource>()) source.Stop();
            yield return null;
            yield return null;
            var playing = Sound.GetComponentsInChildren<AudioSource>().Where(source => source.isPlaying).Select(source => source.name);
            Assert.That(playing, Is.EquivalentTo(new[] { "Calm", "Chase", "Pace", "Forest" }));

            // And the fireflies, when they are out.
            game.RunOn(new Trail(209));
            game.Autopilot(false, -1);
            yield return Until(() => heard.Contains(Noise.Jar));
            yield return Seconds(1);
            foreach (var source in Sound.GetComponentsInChildren<AudioSource>()) source.Stop();
            yield return null;
            yield return null;
            Assert.That(playing, Is.SupersetOf(new[] { "Calm", "Chase", "Pace", "Forest", "Fireflies" }));
        }

        [UnityTest]
        public IEnumerator The_tag_ends_the_tune_and_a_new_run_starts_it_further_on()
        {
            yield return Launch();
            Best.Offer(1);
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(true, 1, 2);
            yield return Until(() => game.Stage == Stage.Caught);
            heard.Clear();
            yield return Seconds(0.1f);
            Assert.That(Sound.Tune, Is.Zero);
            Assert.That(heard, Is.Empty, "She is not there yet");
            yield return Until(() => game.ResultShown);
            Assert.That(heard, Is.EquivalentTo(new[] { Noise.Tag, Noise.Pat }));
            Assert.That(felt.Last(), Is.EqualTo(Shake.Pats));
            yield return Seconds(0.6f);
            Assert.That(heard.Last(), Is.EqualTo(Noise.NewBest));
            var before = -1;
            for (var run = 0; run < 5; run++)
            {
                game.Retry();
                yield return null;
                yield return null;
                var part = Sound.At.calm / (Book().calm.samples / 4);
                if (before >= 0) Assert.That(part, Is.EqualTo((before + 1) % 4), "Eight bars further on");
                before = part;
                Assert.That(Sound.Near, Is.Zero);
            }
        }

        [UnityTest]
        public IEnumerator Each_switch_only_turns_off_its_own()
        {
            yield return Launch();
            foreach (var off in new Switch?[] { null, Switch.Music, Switch.Sounds, Switch.Vibration })
            {
                Switches.Forget();
                if (off is Switch which) Switches.Set(which, false);
                heard.Clear();
                felt.Clear();
                game.FixedSeed = 5;
                game.Retry();
                game.Autopilot(false, 1);
                yield return Until(() => heard.Contains(Noise.GivesUp) || game.Session.Time > 16);
                yield return null;
                var loops = Sound.GetComponentsInChildren<AudioSource>().Where(source => source.loop && source.isPlaying).Select(source => source.name).ToList();
                Assert.That(loops.Contains("Calm"), Is.EqualTo(off != Switch.Music), $"{off}");
                Assert.That(loops.Contains("Forest"), Is.EqualTo(off != Switch.Sounds), $"{off}");
                Assert.That(heard.Contains(Noise.GivesUp), Is.EqualTo(off != Switch.Music), $"{off}");
                Assert.That(heard.Contains(Noise.Luna), Is.EqualTo(off != Switch.Sounds), $"{off}");
                Assert.That(felt.Count > 0, Is.EqualTo(off != Switch.Vibration), $"{off}");
            }
        }

        [UnityTest]
        public IEnumerator The_players_own_music_silences_ours_and_not_the_sounds()
        {
            yield return Launch();
            Buzz.Pretend = true;
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(false, 1);
            yield return Until(() => !game.Session.Chase.Close && game.Session.Sim.Events.Any(e => e.Kind == EventKind.Safe));
            var playing = Sound.GetComponentsInChildren<AudioSource>().Where(source => source.isPlaying).Select(source => source.name).ToList();
            Assert.That(playing, Has.No.Member("Calm").And.No.Member("Piece"));
            Assert.That(playing, Has.Member("Forest"));
            Assert.That(heard, Has.Member(Noise.Luna).And.No.Member(Noise.GivesUp));
            Buzz.Pretend = false;
            yield return null;
            yield return null;
            Assert.That(Sound.GetComponentsInChildren<AudioSource>().Single(source => source.name == "Calm").isPlaying, Is.True, "Back when theirs stops");
        }

        // The settings

        RenderTexture glass;

        /// <summary>The window of a test run is small and wide, and there the sign leaves no room beside it.</summary>
        IEnumerator OnPhone()
        {
            glass = new RenderTexture(1206, 2622, 24);
            game.Overlay.Document.panelSettings.targetTexture = glass;
            game.Overlay.Clear = () => new Rect(0, 102 / 2622f, 1, 1 - 288 / 2622f);
            yield return Seconds(0.1f);
        }

        VisualElement Root => game.Overlay.Document.rootVisualElement;

        IEnumerator Tap(string name) => Tap(Root.Q(name).worldBound.center);

        /// <summary>Goes in at the panel, which picks what is on top.</summary>
        IEnumerator Tap(Vector2 at)
        {
            var tree = Root.panel.visualTree;
            using (var down = PointerDownEvent.GetPooled(new Event { type = EventType.MouseDown, mousePosition = at })) tree.SendEvent(down);
            yield return null;
            using (var up = PointerUpEvent.GetPooled(new Event { type = EventType.MouseUp, mousePosition = at })) tree.SendEvent(up);
            yield return null;
        }

        [UnityTest]
        public IEnumerator The_gear_opens_the_settings_and_never_starts_a_run()
        {
            yield return Launch(true);
            yield return OnPhone();
            yield return Tap("gear");
            Assert.That((game.Stage, game.Choosing), Is.EqualTo((Stage.Ready, true)));
            yield return Seconds(0.8f);
            foreach (Switch which in Enum.GetValues(typeof(Switch)))
            {
                yield return Tap(which.ToString().ToLowerInvariant());
                Assert.That(Switches.On(which), Is.False);
                yield return Tap(which.ToString().ToLowerInvariant());
                Assert.That(Switches.On(which), Is.True);
            }
            Assert.That(felt, Is.EqualTo(new[] { Shake.Tap }), "Turning vibration on can be felt");
            yield return Tap("vibration");
            var board = Root.Q("settingsSign").worldBound;
            yield return Tap(new Vector2(board.center.x, board.yMin + 40));
            Assert.That(game.Choosing, Is.True, "A tap on the wood does not close it");
            yield return Tap(new Vector2(200, board.yMax + 120));
            Assert.That((game.Stage, game.Choosing), Is.EqualTo((Stage.Ready, false)), "Back to the opening, not into a run");
            felt.Clear();
            yield return Tap(new Vector2(200, board.yMax + 120));
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            Assert.That(felt, Is.Empty, "Vibration stayed off");
        }

        [UnityTest]
        public IEnumerator The_trail_sign_makes_room_and_comes_back()
        {
            yield return Launch(true);
            var part = game.Sign.transform.GetComponentsInChildren<MeshRenderer>().First(each => each.name.ToLowerInvariant().Contains("sign"));
            var up = part.transform.position.y;
            game.Choose();
            yield return Seconds(0.5f);
            Assert.That(part.enabled, Is.False);
            game.Primary();
            yield return null;
            // Straight into a run, while the sign is still on its way up.
            game.Primary();
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            yield return Seconds(0.4f);
            Assert.That(part.transform.position.y, Is.EqualTo(up).Within(0.001f));
        }

        [UnityTest]
        public IEnumerator A_touch_that_iOS_takes_back_flips_no_switch()
        {
            yield return Launch(true);
            yield return OnPhone();
            game.Choose();
            yield return Seconds(0.8f);
            var at = Root.Q("music").worldBound.center;
            var tree = Root.panel.visualTree;
            using (var down = PointerDownEvent.GetPooled(new Event { type = EventType.MouseDown, mousePosition = at })) tree.SendEvent(down);
            yield return null;
            game.Overlay.DropTouch();
            yield return null;
            yield return null;
            using (var lift = PointerUpEvent.GetPooled(new Event { type = EventType.MouseUp, mousePosition = at })) tree.SendEvent(lift);
            yield return null;
            Assert.That(Switches.On(Switch.Music), Is.True);
            yield return Tap("music");
            Assert.That(Switches.On(Switch.Music), Is.False, "A real tap still works");
        }

        [UnityTest]
        public IEnumerator A_paused_run_stays_paused_behind_the_settings()
        {
            yield return Launch(true);
            yield return OnPhone();
            game.Retry();
            yield return Seconds(1);
            game.Pause();
            yield return Seconds(1);
            var tick = game.Session.Sim.Tick;
            yield return Tap("pausedGear");
            Assert.That((game.Stage, game.Choosing), Is.EqualTo((Stage.Paused, true)));
            yield return Seconds(1);
            yield return Tap("music");
            Assert.That(Sound.GetComponentsInChildren<AudioSource>().Single(source => source.name == "Calm").isPlaying, Is.False, "At once");
            game.SendMessage("OnApplicationFocus", false);
            game.SendMessage("OnApplicationFocus", true);
            Assert.That(game.Choosing, Is.True, "Leaving the app keeps the sign up");
            game.Primary();
            Assert.That((game.Stage, game.Choosing), Is.EqualTo((Stage.Paused, false)), "Space goes back first");
            Assert.That(game.Session.Sim.Tick, Is.EqualTo(tick));
            game.Primary();
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting));
        }

        // The runs

        /// <summary>The same trail and mistakes with everything on, and with everything off.</summary>
        [UnityTest]
        public IEnumerator Sound_never_changes_a_run()
        {
            yield return Launch();
            var runs = new List<string>();
            foreach (var on in new[] { true, false })
            {
                foreach (Switch which in Enum.GetValues(typeof(Switch))) Switches.Set(which, on);
                UnityEngine.Random.InitState(3);
                game.FixedSeed = 23;
                game.Retry();
                // A ball of yarn may take some of them for him, so he keeps running into things.
                game.Autopilot(false, Enumerable.Range(39, 40).Prepend(12).ToArray());
                yield return Until(() => game.Stage == Stage.Caught, 200);
                runs.Add(string.Join("\n", game.Session.Sim.Events) + game.Session.Meters + UnityEngine.Random.value);
            }
            Assert.That(runs[0], Is.EqualTo(runs[1]));
        }
    }
}
