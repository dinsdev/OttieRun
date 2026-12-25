using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using NUnit.Framework;
using Unity.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>
    /// Saves the review pictures. Set OTTIE_OUT to a folder and run with
    /// -testFilter OttieRun.Tests.Recording. It is skipped in normal test runs.
    /// </summary>
    [Explicit]
    public class Recording
    {
        // Part of the run to save, so several copies can work side by side.
        static double From => double.Parse(Environment.GetEnvironmentVariable("OTTIE_FROM") ?? "0");
        static double To => double.Parse(Environment.GetEnvironmentVariable("OTTIE_TO") ?? "28.9");

        [UnityTest, Timeout(600000)]
        public IEnumerator Save_the_practice_run()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            game.Overlay.gameObject.SetActive(false);
            var target = new RenderTexture(720, 1280, 24) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            game.Chase.Lens.enabled = false;
            game.Chase.Lens.Render();
            game.Replay(Trace.Read(game.Practice.text));
            var picture = new Texture2D(720, 1280, TextureFormat.RGB24, false);
            while (game.Session.Time < To)
            {
                yield return null;
                if (game.Session.Time < From) continue;
                game.Chase.Lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 720, 1280), 0, 0);
                RenderTexture.active = null;
                var frame = Mathf.RoundToInt((float)game.Session.Time * 60);
                File.WriteAllBytes(Path.Combine(folder, $"{frame:D4}.jpg"), picture.EncodeToJPG(95));
            }
            Time.captureDeltaTime = 0;
        }

        /// <summary>
        /// The whole loop on one fixed trail. The opening, an escape, a tag, the result and a
        /// retry. Set OTTIE_STEP to save only every so many frames.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Save_the_chase()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            var step = int.Parse(Environment.GetEnvironmentVariable("OTTIE_STEP") ?? "1");
            var best = Best.Key;
            Best.Key = "recording-best";
            Best.Forget();
            Best.Offer(96);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, 720, 1564);
            var frame = 0;
            game.FixedSeed = ChaseSeed;
            game.Open();
            yield return null;
            try
            {
                // Loading, then the opening for as long as it takes to read.
                yield return Film(() => frame >= 420);
                game.Primary();
                game.Autopilot(true, EscapeRow, TagRow, TagRow + 1);
                yield return Film(() => game.Stage == Stage.Caught);
                var caught = frame;
                yield return Film(() => frame >= caught + 210);
                File.WriteAllText(Path.Combine(folder, "chase-log.csv"), string.Join("\n",
                    game.Session.Sim.Events.Select(e => $"event,{e}").Prepend(Trace.Write(game.Trail))
                        .Append($"meters,{game.Session.Meters}")));
                game.FixedSeed = ChaseSeed + 1;
                game.Primary();
                game.Autopilot(false);
                var again = frame;
                yield return Film(() => frame >= again + 330);
            }
            finally
            {
                Time.captureDeltaTime = 0;
                Best.Forget();
                Best.Key = best;
            }

            IEnumerator Film(Func<bool> done)
            {
                while (!done())
                {
                    yield return null;
                    if (frame++ % step != 0) continue;
                    phone.Save(Path.Combine(folder, $"{frame / step:D4}.jpg"));
                }
            }
        }

        /// <summary>
        /// From OTTIE_FROM to OTTIE_TO seconds of one run on OTTIE_SEED, as the pilot plays it. OTTIE_WRONG are
        /// the rows it gets wrong, so that Luna shows up. The way there is played quickly. With OTTIE_SPEED the
        /// rows are the hardest there are and the speed stays the same all the way. OTTIE_STEP as above. With
        /// OTTIE_SOUND it also saves what the player hears and feels, for Art/Tools/sound_film.py.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Save_a_stretch()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            var loud = Environment.GetEnvironmentVariable("OTTIE_SOUND") != null;
            var best = Best.Key;
            if (loud)
            {
                // A best of its own, so both signs have something to show.
                Best.Key = "recording-best";
                Best.Offer(1250);
                Best.OfferBerries(268);
            }
            Time.captureDeltaTime = 1 / 20f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, 720, 1564);
            var step = int.Parse(Environment.GetEnvironmentVariable("OTTIE_STEP") ?? "1");
            var challenge = new Challenge();
            if (Environment.GetEnvironmentVariable("OTTIE_SPEED") is string held)
            {
                challenge.Speed = challenge.ClimbSpeed = challenge.SteepSpeed = challenge.LastSpeed = double.Parse(held);
                challenge.Ahead = challenge.LastAt;
            }
            game.RunOn(new Trail(uint.Parse(Environment.GetEnvironmentVariable("OTTIE_SEED") ?? "1"), challenge));
            game.Autopilot(loud, (Environment.GetEnvironmentVariable("OTTIE_WRONG") ?? "-1").Split(',').Select(int.Parse).ToArray());
            while (game.Session.Time < From - 1) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            while (game.Session.Time < From) yield return null;
            using var wave = loud ? new BinaryWriter(File.Create(Path.Combine(folder, "sound.f32"))) : null;
            var (saved, notes) = (0, new StringBuilder());
            Action<Shake> feel = shake => notes.AppendLine($"{saved / 60f:F2},[{shake}]");
            Buzz.Felt += feel;
            if (loud) AudioRenderer.Start();
            try
            {
                // The clock stops at the tag. Two and a half seconds more show all of it, and with sound four.
                for (var after = 0; game.Session.Time < To && after < (loud ? 240 : 150); saved++)
                {
                    yield return null;
                    if (loud)
                    {
                        var sound = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.Temp);
                        Assert.That(AudioRenderer.Render(sound), Is.True);
                        foreach (var sample in sound) wave.Write(sample);
                        sound.Dispose();
                    }
                    if (game.Stage == Stage.Caught) after++;
                    if (saved % step == 0) phone.Save(Path.Combine(folder, $"{saved / step:D4}.jpg"));
                }
            }
            finally
            {
                if (loud)
                {
                    AudioRenderer.Stop();
                    Best.Forget();
                    Best.Key = best;
                }
                Buzz.Felt -= feel;
            }
            notes.AppendLine($"{saved / 60f:F2},end");
            if (loud) File.WriteAllText(Path.Combine(folder, "heard.csv"), notes.ToString());
            TestContext.WriteLine($"Ends at {game.Session.Meters} m, {game.Session.Sim.Speed():F1} m/s, {game.Session.Sim.Hits} hits");
            Time.captureDeltaTime = 0;
        }

        /// <summary>
        /// Berries and jars close up on the trail, to lay beside their approved pictures. A berry every five
        /// seconds and every jar, between OTTIE_FROM and OTTIE_TO on OTTIE_SEED.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Save_the_pickups()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            Time.captureDeltaTime = 1 / 30f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
            game.RunOn(new Trail(uint.Parse(Environment.GetEnvironmentVariable("OTTIE_SEED") ?? "1")));
            game.Autopilot(false, -1);
            var lens = new GameObject("Close").AddComponent<Camera>();
            lens.CopyFrom(game.Chase.Lens);
            lens.enabled = false;
            var view = lens.targetTexture = new RenderTexture(900, 900, 24) { antiAliasing = 4 };
            var picture = new Texture2D(900, 900, TextureFormat.RGBA32, false);
            lens.Render();
            var (berries, jars) = (game.Session.Basket.Pickups.Berries, game.Session.Basket.Pickups.Powerups);
            var (nextBerry, nextJar) = (From, 0);
            while (game.Session.Time < To)
            {
                yield return null;
                if (game.Session.Time < From) continue;
                var at = game.Session.Sim.Distance(game.Session.Ahead);
                Vector3 Place(int lane, double height, double distance) => new Vector3(lane * 2, (float)height, (float)(distance - at));
                for (; nextJar < jars.Count && jars[nextJar].Distance < at + 4; nextJar++)
                    if (jars[nextJar].Distance > at + 3) Save("jar", Place(jars[nextJar].Lane, jars[nextJar].Height, jars[nextJar].Distance), 17);
                var near = berries.FirstOrDefault(b => b.Distance > at + 2.5);
                if (game.Session.Time < nextBerry || near.Distance > at + 4 || near.Distance == 0) continue;
                nextBerry = game.Session.Time + 5;
                Save("berry", Place(near.Lane, near.Height, near.Distance), 11);
            }
            view.Release();

            void Save(string name, Vector3 at, float angle)
            {
                var from = at + new Vector3(0.1f, 0.9f, -3.2f);
                lens.transform.SetPositionAndRotation(from, Quaternion.LookRotation(at + Vector3.up * 0.04f - from));
                lens.fieldOfView = angle;
                lens.Render();
                Read(view, picture);
                File.WriteAllBytes(Path.Combine(folder, $"{name}-{game.Session.Time:F0}.png"), picture.EncodeToPNG());
            }
        }

        /// <summary>
        /// Eight seconds after the start and after every 500 m of one run on OTTIE_SEED, as the pilot plays it,
        /// up to where a run stops getting harder. The way from one to the next is played quickly.
        /// </summary>
        [UnityTest, Timeout(1800000)]
        public IEnumerator Save_the_steps()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, 720, 1564);
            game.RunOn(new Trail(uint.Parse(Environment.GetEnvironmentVariable("OTTIE_SEED") ?? "1")));
            game.Autopilot(false, -1);
            var pace = game.Session.Sim.Course.Pace;
            for (var step = 0; step <= new Challenge().LastAt; step += 500)
            {
                // The first tree is 60 m in.
                var from = step == 0 ? 4 : pace.Seconds(step);
                Time.captureDeltaTime = 1 / 20f;
                while (game.Session.Time < from - 1) yield return null;
                Time.captureDeltaTime = 1 / 60f;
                while (game.Session.Time < from) yield return null;
                for (var frame = 0; frame < 480; frame++)
                {
                    yield return null;
                    phone.Save(Path.Combine(folder, $"{step:D4}-{frame:D3}.jpg"));
                }
                TestContext.WriteLine($"{step} m: {game.Session.Sim.Speed():F1} m/s at the end, {game.Session.Sim.Hits} hits");
            }
            Time.captureDeltaTime = 0;
        }

        /// <summary>
        /// Every way on and off a big log. OTTIE_WAY picks one of LogWays, OTTIE_TILE the piece of forest it
        /// happens in and OTTIE_SPEED the speed.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Save_the_big_log()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            var tile = Enum.Parse<Scenery>(Environment.GetEnvironmentVariable("OTTIE_TILE") ?? "Glade1");
            var speed = double.Parse(Environment.GetEnvironmentVariable("OTTIE_SPEED") ?? "8");
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, 720, 1564);
            foreach (var name in (Environment.GetEnvironmentVariable("OTTIE_WAY") ?? string.Join(",", LogWays.Names)).Split(','))
            {
                var way = LogWays.Get(name, speed);
                game.RunOn(way.Course);
                // The trail that has this tile where the log begins.
                uint seed = 1;
                while (new SceneryPlan(seed)[(int)(LogWays.Start / 16)] != tile && seed < 1000) seed++;
                Assert.That(seed, Is.LessThan(1000), $"{tile} never comes at {LogWays.Start} m");
                game.Scenery.Begin(new SceneryPlan(seed));
                foreach (var (at, swipe) in way.Swipes) game.Session.Add(swipe, way.Course.Pace.Seconds(at));
                var from = way.Course.Pace.Seconds(LogWays.Start) - 1.6;
                while (game.Session.Time < from) yield return null;
                var frame = 0;
                for (var end = way.Course.Pace.Seconds(LogWays.Start + LogWays.Long(speed)) + 1.1;
                    game.Session.Time < end && !(game.Stage == Stage.Caught && frame > 240); frame++)
                {
                    yield return null;
                    phone.Save(Path.Combine(folder, $"{name}-{frame:D4}.jpg"));
                    // After the tag the clock of the run stands still.
                    if (game.Stage == Stage.Caught) end = double.PositiveInfinity;
                }
                TestContext.WriteLine($"{name}: {string.Join(" ", game.Session.Sim.Events.Select(e => e.Kind))}");
            }
            Time.captureDeltaTime = 0;
        }

        /// <summary>
        /// Every screen on one iPhone, to lay beside its approved picture. OTTIE_WIDE and OTTIE_TALL
        /// set the pixels, OTTIE_TOP and OTTIE_BOTTOM what the camera and the home bar take.
        /// </summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator Save_the_screens()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            int Number(string name, int other) => int.Parse(Environment.GetEnvironmentVariable(name) ?? $"{other}");
            var best = Best.Key;
            var switches = Switches.Key;
            (Best.Key, Switches.Key) = ("recording-best", "recording-");
            Best.Forget();
            Switches.Forget();
            Best.Offer(240);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, Number("OTTIE_WIDE", 1206), Number("OTTIE_TALL", 2622),
                Number("OTTIE_TOP", 186), Number("OTTIE_BOTTOM", 102));
            game.FixedSeed = Number("OTTIE_SEED", ChaseSeed);
            game.Open();
            try
            {
                yield return Wait(1.2f);
                Save("loading");
                yield return Wait(3);
                Save("opening");
                // The dimmest moment of the tap line.
                while (UnityEngine.UIElements.UQueryExtensions.Q(game.Overlay.Document.rootVisualElement, "words")
                    .resolvedStyle.opacity > 0.751f) yield return null;
                Save("opening-dim");
                game.Choose();
                yield return Wait(1);
                Save("settings-opening");
                Switches.Set(Switch.Sounds, false);
                yield return Wait(0.5f);
                Save("settings-off");
                Switches.Set(Switch.Sounds, true);
                game.Primary();
                yield return Wait(0.8f);
                game.Primary();
                game.Autopilot(true, EscapeRow, TagRow, TagRow + 1);
                while (!game.Session.Chase.Close)
                {
                    if (game.Session.Meters == 14) Save("run");
                    yield return null;
                }
                yield return Wait(0.8f);
                Save("luna");
                game.Pause();
                yield return Wait(1);
                Save("paused");
                game.Choose();
                yield return Wait(1);
                Save("settings-paused");
                game.Primary();
                yield return Wait(1);
                game.Primary();
                yield return Wait(0.5f);
                Save("count");
                while (!game.ResultShown) yield return null;
                yield return Wait(1);
                Save("caught");
                game.Overlay.ShowCaught(252, 252, true, 64, 64);
                yield return Wait(1);
                Save("best");
                game.Overlay.ShowCaught(8888, 8888, true, 2888, 2888);
                yield return Wait(1);
                Save("best-long");
                game.Overlay.ShowCaught(2888, 8888, false, 888, 2888);
                yield return Wait(1);
                Save("caught-long");
                game.Overlay.ShowCaught(157, 0, false, 31, 31);
                yield return Wait(1);
                Save("caught-no-best");
                game.Overlay.ShowCaught(2888, 0, false, 888, 888);
                yield return Wait(1);
                Save("caught-no-best-long");
            }
            finally
            {
                Time.captureDeltaTime = 0;
                Best.Forget();
                Switches.Forget();
                (Best.Key, Switches.Key) = (best, switches);
            }

            void Save(string name) => phone.Save(Path.Combine(folder, $"{name}.png"));

            IEnumerator Wait(float seconds)
            {
                for (var end = Time.time + seconds; Time.time < end;) yield return null;
            }
        }

        /// <summary>
        /// Look for one run that lets everything be heard once: a hit in the leaves, an escape, a boulder that
        /// rolls past, a big log, a hit on wood and a tag. It prints the seeds and rows for Save_the_sound.
        /// </summary>
        [Test, Timeout(900000)]
        public void Find_a_run_for_the_sound()
        {
            var found = 0;
            for (var seed = 1; seed < 4000 && found < 12; seed++)
            {
                var trail = new Trail((uint)seed);
                int At(double time)
                {
                    var row = 0;
                    while (trail.Pace.Seconds(trail[row].Distance) < time) row++;
                    return row;
                }
                var second = At(43);
                while (second < At(50) && !(trail[second + 1].Has(Hazard.Boulder) && !trail[second].Has(Hazard.Boulder))) second++;
                if (second == At(50)) continue;
                foreach (var first in Enumerable.Range(3, 4).Where(row => trail[row].Has(Hazard.Branch)))
                {
                    var session = new RunSession(new MoveSettings(), trail, 0.1, true);
                    var pilot = new Pilot((uint)seed, first, second, second + 1);
                    var onTop = 0;
                    while (!session.Over && session.Time < 58)
                    {
                        pilot.Drive(session);
                        session.Advance(1 / 60.0);
                        if (session.Sim.Floor() > 0.9) onTop++;
                    }
                    var events = session.Sim.Events;
                    var hits = events.Where(e => e.Kind == EventKind.Hit).Select(e => e.Hazard).ToArray();
                    int Count(EventKind kind) => events.Count(e => e.Kind == kind);
                    if (!session.Over || onTop < 60 || hits.Length != 3 || hits[0] != Hazard.Branch) continue;
                    if (hits[1] is not (Hazard.Trunk or Hazard.Log) || hits[2] != Hazard.Boulder) continue;
                    found++;
                    TestContext.WriteLine($"{seed}:{first},{second},{second + 1} ends at {session.Time:F0} s, {session.Meters} m, " +
                        $"{onTop / 60f:F1} s on logs, {Count(EventKind.Jump)} jumps, {Count(EventKind.Slide)} slides, {Count(EventKind.Climb)} scrambles");
                }
            }
            Assert.That(found, Is.Positive);
        }

        /// <summary>
        /// The opening, the settings and one whole run, as pictures and with what the player hears. The sound is
        /// what Unity plays, one picture's worth at a time. OTTIE_RUN is a line from Find_a_run_for_the_sound.
        /// At the end come the sounds of boulders and big logs alone. OTTIE_STEP keeps only every so many pictures.
        /// </summary>
        [UnityTest, Timeout(1800000)]
        public IEnumerator Save_the_sound()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            var step = int.Parse(Environment.GetEnvironmentVariable("OTTIE_STEP") ?? "2");
            var run = Environment.GetEnvironmentVariable("OTTIE_RUN").Split(':', ',').Select(int.Parse).ToArray();
            var (best, switches) = (Best.Key, Switches.Key);
            (Best.Key, Switches.Key) = ("recording-best", "recording-");
            Best.Forget();
            Switches.Forget();
            Best.Offer(240);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            using var phone = new Phone(game, 720, 1564);
            using var wave = new BinaryWriter(File.Create(Path.Combine(folder, "sound.f32")));
            var notes = new StringBuilder();
            var frame = 0;
            game.Sound.Heard += noise => notes.AppendLine($"{frame / 60f:F2},{noise}");
            Action<Shake> feel = shake => notes.AppendLine($"{frame / 60f:F2},[{shake}]");
            Buzz.Felt += feel;
            game.FixedSeed = run[0];
            game.Open();
            AudioRenderer.Start();
            try
            {
                yield return Film(() => !game.Overlay.Loading);
                yield return Wait(3.2f);
                game.Choose();
                yield return Wait(1.6f);
                foreach (var name in new[] { "music", "music", "vibration", "vibration" })
                {
                    Press(name);
                    yield return Wait(1.1f);
                }
                game.Primary();
                yield return Wait(1.6f);
                game.Primary();
                game.Autopilot(true, run[1], run[2], run[3]);
                yield return Film(() => game.Session.Time > 6);
                game.Pause();
                yield return Wait(1.8f);
                game.Primary();
                yield return Film(() => game.Stage == Stage.Caught);
                yield return Wait(5);
                game.Primary();
                // Not into the first row, or its hit is cut off.
                yield return Wait(2.4f);
                notes.AppendLine($"{frame / 60f:F2},end");
                yield return Alone();
                notes.AppendLine($"{frame / 60f:F2},end");
                File.WriteAllText(Path.Combine(folder, "heard.csv"), notes.ToString());
            }
            finally
            {
                AudioRenderer.Stop();
                Buzz.Felt -= feel;
                Time.captureDeltaTime = 0;
                Best.Forget();
                Switches.Forget();
                (Best.Key, Switches.Key) = (best, switches);
            }

            // What Din has not heard yet: boulders and big logs, with no music and no forest around them.
            IEnumerator Alone()
            {
                Switches.Set(Switch.Music, false);
                Switches.Set(Switch.Vibration, false);
                game.Sound.GetComponentsInChildren<AudioSource>().Single(source => source.name == "Forest").mute = true;
                foreach (var (name, course, from, until) in new[]
                {
                    ("A boulder rolls past", new Course(100000, new Row(45, Hazard.None, Hazard.None, Hazard.Boulder)) { Pace = new Pace(10, 10, 0) }, 1.2, 5.4),
                    ("On a big log and off its end", LogWays.Get("ramp-and-end", 10).Course, 10.9, 14.4),
                })
                {
                    game.RunOn(course);
                    // Not filmed, so the film goes straight to it.
                    while (game.Session.Time < from) yield return Skip();
                    notes.AppendLine($"{frame / 60f:F2},#{name}");
                    yield return Film(() => game.Session.Time > until);
                }
                game.enabled = false;
                var play = typeof(RunSound).GetMethod("Play", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                foreach (var (name, noise, times, apart) in new[]
                {
                    ("Hits a boulder", Noise.HitBoulder, 2, 1.3f), ("Hits a big log", Noise.HitLog, 3, 0.9f),
                    ("Scrambles up", Noise.Scramble, 3, 0.9f), ("Lands on moss", Noise.MossLand, 3, 0.7f),
                    ("Steps on moss", Noise.MossStep, 8, 0.33f), ("Drops off the end", Noise.Drop, 2, 0.9f),
                })
                {
                    notes.AppendLine($"{frame / 60f:F2},#{name}");
                    yield return Wait(0.5f);
                    for (var i = 0; i < times; i++)
                    {
                        play.Invoke(game.Sound, new object[] { new Cue(noise) });
                        yield return Wait(apart);
                    }
                }
            }

            IEnumerator Skip()
            {
                yield return null;
                var sound = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.Temp);
                AudioRenderer.Render(sound);
                sound.Dispose();
            }

            void Press(string name)
            {
                var button = UnityEngine.UIElements.UQueryExtensions.Q(game.Overlay.Document.rootVisualElement, name);
                var tree = button.panel.visualTree;
                var at = new Event { type = EventType.MouseDown, mousePosition = button.worldBound.center };
                using (var down = UnityEngine.UIElements.PointerDownEvent.GetPooled(at)) tree.SendEvent(down);
                at.type = EventType.MouseUp;
                using (var up = UnityEngine.UIElements.PointerUpEvent.GetPooled(at)) tree.SendEvent(up);
            }

            IEnumerator Wait(float seconds)
            {
                var end = frame + Mathf.RoundToInt(seconds * 60);
                yield return Film(() => frame >= end);
            }

            IEnumerator Film(Func<bool> done)
            {
                while (!done())
                {
                    yield return null;
                    var sound = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.Temp);
                    Assert.That(AudioRenderer.Render(sound), Is.True);
                    foreach (var sample in sound) wave.Write(sample);
                    sound.Dispose();
                    if (frame++ % step == 0) phone.Save(Path.Combine(folder, $"{frame / step:D4}.jpg"));
                }
            }
        }

        /// <summary>
        /// The paused and tagged screens at many places on many trails, to measure the white words.
        /// Each comes with and without them.
        /// </summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator Save_the_words()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            Calm.Pretend = true;
            using var phone = new Phone(game, 603, 1311);
            var words = UnityEngine.UIElements.UQueryExtensions.Q(game.Overlay.Document.rootVisualElement, "words");
            try
            {
                for (var seed = 1; seed <= 6; seed++)
                {
                    game.FixedSeed = seed;
                    game.Retry();
                    game.Autopilot(false, 5, 6);
                    foreach (var time in new[] { 2, 4, 6, 8 })
                    {
                        while (game.Session.Time < time && game.Stage == Stage.Running) yield return null;
                        if (game.Stage != Stage.Running) break;
                        game.Pause();
                        yield return Both($"paused-{seed}-{time}");
                        game.Primary();
                        while (game.Stage == Stage.Counting) yield return null;
                    }
                    while (!game.ResultShown) yield return null;
                    yield return Both($"caught-{seed}");
                }
            }
            finally
            {
                Calm.Pretend = null;
                Time.captureDeltaTime = 0;
            }

            IEnumerator Both(string name)
            {
                for (var i = 0; i < 20; i++) yield return null;
                phone.Save(Path.Combine(folder, $"{name}.png"));
                words.visible = false;
                yield return null;
                yield return null;
                phone.Save(Path.Combine(folder, $"{name}-bare.png"));
                words.visible = true;
            }
        }

        /// <summary>Draws the grove and the signs as an iPhone would, whatever size the Editor's window has.</summary>
        sealed class Phone : IDisposable
        {
            readonly RunGame game;
            readonly RenderTexture view, signs;
            readonly Texture2D below, above;

            public Phone(RunGame game, int wide, int tall, float top = 0.071f, float bottom = 0.039f)
            {
                this.game = game;
                if (top > 1) (top, bottom) = (top / tall, bottom / tall);
                view = new RenderTexture(wide, tall, 24) { antiAliasing = 4 };
                signs = new RenderTexture(wide, tall, 24);
                below = new Texture2D(wide, tall, TextureFormat.RGBA32, false);
                above = new Texture2D(wide, tall, TextureFormat.RGBA32, false);
                game.Chase.Lens.targetTexture = view;
                game.Chase.Lens.enabled = false;
                var panel = game.Overlay.Document.panelSettings;
                panel.targetTexture = signs;
                panel.clearColor = true;
                panel.colorClearValue = Color.clear;
                game.Overlay.Clear = () => new Rect(0, bottom, 1, 1 - top - bottom);
                // The first picture after loading has no materials yet.
                game.Chase.Lens.Render();
            }

            public void Dispose()
            {
                var panel = game.Overlay.Document.panelSettings;
                panel.targetTexture = null;
                panel.clearColor = false;
                view.Release();
                signs.Release();
            }

            public void Save(string path)
            {
                game.Chase.Lens.Render();
                Read(view, below);
                Read(signs, above);
                var under = below.GetPixels32();
                var over = above.GetPixels32();
                // The panel saves its color already multiplied by its opacity, and the iPhone mixes light.
                for (var i = 0; i < under.Length; i++)
                {
                    var (a, b) = (over[i], under[i]);
                    if (a.a == 0) continue;
                    var clear = 1 - a.a / 255f;
                    under[i] = new Color32(Mix(a.r, b.r), Mix(a.g, b.g), Mix(a.b, b.b), 255);
                    byte Mix(byte top, byte bottom) =>
                        Shown[Mathf.Min(4095, (int)((Light[top] + Light[bottom] * clear) * 4095))];
                }
                below.SetPixels32(under);
                File.WriteAllBytes(path, path.EndsWith("png") ? below.EncodeToPNG() : below.EncodeToJPG(95));
            }

            static readonly float[] Light = Enumerable.Range(0, 256).Select(i => Mathf.GammaToLinearSpace(i / 255f)).ToArray();
            static readonly byte[] Shown = Enumerable.Range(0, 4096)
                .Select(i => (byte)Mathf.RoundToInt(Mathf.LinearToGammaSpace(i / 4095f) * 255)).ToArray();
        }

        // The trail in the review movie, the row he gets wrong first, and the pair that ends the run.
        const int ChaseSeed = 7, EscapeRow = 1, TagRow = 6;

        static void Read(RenderTexture from, Texture2D to)
        {
            RenderTexture.active = from;
            to.ReadPixels(new Rect(0, 0, from.width, from.height), 0, 0);
            RenderTexture.active = null;
        }

        /// <summary>The resting body, which is how the Blender stills hold it.</summary>
        static ActorPose Rest(ActorBody body)
        {
            var pose = new ActorPose(body.Info);
            Array.Fill(pose.Turn, Quaternion.identity);
            return pose;
        }

        /// <summary>
        /// Single poses from fixed cameras on a plain ground, to lay beside the approved pictures.
        /// OTTIE_POSES lists actor/clip/frame/view, with /mirror after it for the other side.
        /// </summary>
        [UnityTest]
        public IEnumerator Save_poses()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            yield return null;
            game.enabled = false;
            game.Overlay.gameObject.SetActive(false);
            game.Hazards.gameObject.SetActive(false);
            game.Scenery.gameObject.SetActive(false);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            floor.GetComponent<Renderer>().sharedMaterial =
                new Material(Shader.Find("Universal Render Pipeline/Simple Lit")) { color = new Color(0.86f, 0.84f, 0.82f) };
            var lens = game.Chase.Lens;
            lens.backgroundColor = new Color(0.83f, 0.81f, 0.80f);
            var wide = int.Parse(Environment.GetEnvironmentVariable("OTTIE_WIDE") ?? "603");
            var tall = int.Parse(Environment.GetEnvironmentVariable("OTTIE_TALL") ?? "1311");
            var target = new RenderTexture(wide, tall, 24) { antiAliasing = 4 };
            lens.targetTexture = target;
            lens.enabled = false;
            lens.Render();
            var picture = new Texture2D(wide, tall, TextureFormat.RGB24, false);
            var n = 0;
            foreach (var line in Environment.GetEnvironmentVariable("OTTIE_POSES").Split(','))
            {
                var p = line.Split('/');
                var body = p[0] == "Luna" ? game.Luna.Body : game.Ottie.Body;
                game.Luna.gameObject.SetActive(p[0] == "Luna");
                game.Ottie.gameObject.SetActive(p[0] != "Luna");
                var pose = Rest(body);
                if (p[1] != "Rest") body.Motion.Sample(body.Info.Clip(p[1]), float.Parse(p[2]), p.Length > 4, pose);
                pose.Root = Vector3.zero;
                pose.Yaw = 0;
                // Where the camera stands and looks in Blender, and its vertical field of view.
                var (eye, aim, fov) = p[3] switch
                {
                    "Side" => (new Vector3(-3.6f, -2.6f, 0.95f), new Vector3(0, 0, 0.62f), 36f),
                    "Front" => (new Vector3(1.341f, -3.811f, 1.05f), new Vector3(0.1f, 0, 0.58f), 36f),
                    "Face" => (new Vector3(-0.55f, -2.6f, 1.02f), new Vector3(0, 0, 0.86f), 26f),
                    // The film's own flat cameras. A minus sign marks the width they cover.
                    "Behind" => (new Vector3(0.183f, 9.212f, 4.527f), new Vector3(0.11f, 5.551f, 2.916f), -1.76f),
                    "Portrait" => (new Vector3(5.816f, -8.077f, 1.505f), new Vector3(3.489f, -4.846f, 1.118f), -1.44f),
                    "Profile" => (new Vector3(-9.998f, 0.028f, 0.736f), new Vector3(-5.999f, 0.028f, 0.656f), -1.38f),
                    "LunaFace" => (new Vector3(0.75f, -2.4f, 0.95f), new Vector3(0, -0.25f, 0.76f), 26f),
                    _ => (new Vector3(0, 5.3f, 2.89f), new Vector3(0, 0.0244f, 2.382f), 61.93f),
                };
                body.CloseUp = p[3] is "Chase" or "Behind" or "Profile" ? 0 : 1;
                lens.orthographic = fov < 0;
                if (fov < 0) lens.orthographicSize = -fov / 2;
                else lens.fieldOfView = fov;
                lens.transform.position = new Vector3(-eye.x, eye.z, -eye.y);
                lens.transform.LookAt(new Vector3(-aim.x, aim.z, -aim.y));
                body.Cut();
                body.Draw(pose, Vector3.zero, 0, 0, 0, 0);
                // A model that was only just switched on has nothing to draw until the next frame.
                yield return null;
                body.Draw(pose, Vector3.zero, 0, 0, 0, 0);
                lens.Render();
                Read(target, picture);
                File.WriteAllBytes(Path.Combine(folder, $"{n++:D3}.png"), picture.EncodeToPNG());
            }
        }

        /// <summary>The five approved stops, with the Blender obstacles in their Blender places.</summary>
        [UnityTest]
        public IEnumerator Save_the_five_Blender_stops()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            const Hazard o = Hazard.None, T = Hazard.Trunk, L = Hazard.Log, B = Hazard.Branch;
            var route = new Course(1000, new Row(20, T, L, o), new Row(34, o, B, L), new Row(50, T, o, B),
                new Row(68, B, L, T), new Row(84, o, B, T));
            game.RunOn(route);
            game.enabled = false;
            // He stands as he does in the Blender stills.
            game.Ottie.Body.Cut();
            game.Ottie.Body.Draw(Rest(game.Ottie.Body), Vector3.zero, 0, 0, 0, 0);
            // A trail whose tiles come in the film's order.
            uint seed = 1;
            while (new SceneryPlan(seed)[3] != Scenery.Daylight2 || new SceneryPlan(seed)[4] != Scenery.Exit1) seed++;
            game.Scenery.Begin(new SceneryPlan(seed));
            var target = new RenderTexture(1080, 1920, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            var picture = new Texture2D(1080, 1920, TextureFormat.RGB24, false);
            game.Scenery.Show(0, game.Chase.transform.position.z, false);
            // The first picture after loading has no materials yet.
            game.Chase.Lens.Render();
            foreach (var (name, distance) in new[]
                { ("Glade", 0), ("Approach", 16), ("First-arch", 28), ("Cathedral", 40), ("Daylight", 58) })
            {
                game.Hazards.Begin(game.Settings, route);
                game.Hazards.Show(distance / 8, distance, 0, 0, 0, 1);
                game.Scenery.Show(distance, game.Chase.transform.position.z, false);
                game.Chase.Lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 1080, 1920), 0, 0);
                RenderTexture.active = null;
                File.WriteAllBytes(Path.Combine(folder, $"{name}.png"), picture.EncodeToPNG());
            }
        }

        /// <summary>A ramp beside a blunt end in sunny and shady tiles, at the distances a player sees them from.</summary>
        [UnityTest]
        public IEnumerator Save_both_ends()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            const int wide = 720, tall = 1564;
            var target = new RenderTexture(wide, tall, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            game.Chase.Lens.enabled = false;
            game.Chase.Lens.Render();
            var picture = new Texture2D(wide, tall, TextureFormat.RGB24, false);
            foreach (var tile in new[] { Scenery.Glade1, Scenery.Clearing, Scenery.Cathedral1, Scenery.Approach })
            {
                var plan = new SceneryPlan(1);
                var index = 6;
                while (plan[index] != tile) index++;
                var at = index * 16 + 4.0;
                var course = new Course(100000, new Row(at, Hazard.Ramp, Hazard.None, Hazard.Wall) { Length = 18 });
                game.Scenery.Begin(plan);
                foreach (var ahead in new[] { -6, 1, 5, 12, 25, 45 })
                {
                    // At -6 he stands on the left one.
                    var x = ahead < 0 ? -2f : 0;
                    game.Hazards.Begin(game.Settings, course);
                    game.Chase.Follow(x, (float)course.Ground(game.Settings.Move, x, at - ahead), 10);
                    game.Hazards.Show(course.Pace.Seconds(at - ahead), at - ahead, x, x, game.Chase.X, 1);
                    game.Scenery.Show(at - ahead, game.Chase.transform.position.z, false);
                    game.Chase.Lens.Render();
                    Read(target, picture);
                    File.WriteAllBytes(Path.Combine(folder, $"{tile}-{ahead}.png"), picture.EncodeToPNG());
                }
            }
        }

        /// <summary>One boulder in sunny and shady tiles, near and far, at four turns each.</summary>
        [UnityTest]
        public IEnumerator Save_the_boulder()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            const int size = 720;
            var target = new RenderTexture(size, size * 16 / 9, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            game.Chase.Lens.enabled = false;
            game.Chase.Lens.Render();
            var picture = new Texture2D(size, size * 16 / 9, TextureFormat.RGB24, false);
            foreach (var tile in new[] { Scenery.Glade1, Scenery.Clearing, Scenery.Cathedral1, Scenery.Approach })
            {
                var plan = new SceneryPlan(1);
                var index = 6;
                while (plan[index] != tile) index++;
                var at = index * 16 + 7.0;
                var course = new Course(100000, new Row(at, Hazard.None, Hazard.Boulder, Hazard.None));
                game.Scenery.Begin(plan);
                foreach (var ahead in new[] { 3, 12 })
                for (var turn = 0; turn < 4; turn++)
                {
                    var rolled = turn * Math.PI * game.Settings.Move.Boulder.Height / 4;
                    var distance = at - rolled - ahead;
                    game.Hazards.Begin(game.Settings, course);
                    game.Hazards.Show(course.Pace.Seconds(at) + rolled / course.Roll, distance, 0, 0, 0, 1);
                    game.Scenery.Show(distance, game.Chase.transform.position.z, false);
                    game.Chase.Lens.Render();
                    Read(target, picture);
                    File.WriteAllBytes(Path.Combine(folder, $"{tile}-{ahead}-{turn}.png"), picture.EncodeToPNG());
                }
            }
        }
    }
}
