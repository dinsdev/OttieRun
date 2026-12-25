using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>Plays the whole loop in Run.unity. Ready, run, pause, tag, retry and relaunch.</summary>
    public class LoopTests
    {
        const float Phone = 1206 / 2622f;
        RunGame game;
        string realBest;

        [SetUp]
        public void Begin()
        {
            realBest = Best.Key;
            Best.Key = "test-best";
            Best.Forget();
        }

        [TearDown]
        public void End()
        {
            Best.Forget();
            Best.Key = realBest;
            Time.captureDeltaTime = 0;
        }

        /// <summary>Loading the scene again is what a relaunch does, short of ending the app.</summary>
        IEnumerator Launch(float fps = 60)
        {
            Time.captureDeltaTime = 1 / fps;
            yield return SceneManager.LoadSceneAsync("Run");
            game = Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        IEnumerator Until(System.Func<bool> done, float seconds = 60)
        {
            var end = Time.time + seconds;
            while (!done())
            {
                Assert.That(Time.time, Is.LessThan(end), "Took too long");
                yield return null;
            }
        }

        IEnumerator Seconds(float seconds)
        {
            var end = Time.time + seconds;
            while (Time.time < end) yield return null;
        }

        int Count(EventKind kind) => game.Session.Sim.Events.Count(e => e.Kind == kind);

        [UnityTest]
        public IEnumerator The_view_settles_before_the_first_row_can_be_read()
        {
            yield return Launch();
            Assert.That(game.Stage, Is.EqualTo(Stage.Ready));
            Assert.That(game.Luna.Shown, Is.True);
            yield return Seconds(1);
            Assert.That(game.Session.Time, Is.Zero, "Nothing moves before the tap");
            game.Primary();
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            yield return Until(() => game.Chase.Settled);
            TestContext.WriteLine($"Settled {game.Session.Time:F2} s after the tap");
            Assert.That(game.Session.Time, Is.LessThan(game.Trail.Pace.Seconds(game.Trail[0].Distance) - Reach.Sight));
            Assert.That(game.Trail.Pace.Seconds(game.Trail[0].Distance), Is.EqualTo(3).Within(0.02));
            yield return Seconds(0.2f);
            Assert.That(game.Luna.Shown, Is.False, "Luna starts out of sight");
        }

        [UnityTest]
        public IEnumerator Leaving_the_app_freezes_the_run_until_a_tap()
        {
            yield return Launch();
            game.FixedSeed = 5;
            game.Retry();
            game.Autopilot(true, 1);
            yield return Until(() => game.Session.Chase.Close);
            yield return Seconds(1);
            game.SendMessage("OnApplicationPause", true);
            var tick = game.Session.Sim.Tick;
            var since = game.Session.Chase.Since;
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused));
            Assert.That(Best.Meters, Is.EqualTo(game.Session.Meters), "iOS may end the app while it is away");
            // Longer than the whole chase, and coming back to the app is not enough.
            yield return Seconds(4);
            game.SendMessage("OnApplicationPause", false);
            game.SendMessage("OnApplicationFocus", true);
            yield return Seconds(4);
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused));
            Assert.That(game.Session.Sim.Tick, Is.EqualTo(tick));
            Assert.That(game.Session.Chase.Close, Is.True);
            game.Primary();
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting));
            yield return Seconds(1);
            game.SendMessage("OnApplicationFocus", false);
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused), "Leaving during the count pauses again");
            var tapped = Time.time;
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            Assert.That(Time.time - tapped, Is.EqualTo(1.95f).Within(0.05f), "Three beats");
            Assert.That(game.Session.Sim.Tick, Is.LessThan(tick + 4), "Nothing moves during the count");
            yield return Until(() => !game.Session.Chase.Close);
            var safe = game.Session.Sim.Events.Single(e => e.Kind == EventKind.Safe).Tick;
            Assert.That(safe - since, Is.EqualTo(720), "Six seconds of running");
            game.SendMessage("OnApplicationFocus", false);
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused), "Losing focus pauses too");
        }

        [UnityTest]
        public IEnumerator Ten_retries_each_start_clean()
        {
            yield return Launch();
            game.Primary();
            game.Autopilot(true, 2, 3);
            var meters = new List<int>();
            for (var i = 0; i < 10; i++)
            {
                yield return Until(() => game.Stage == Stage.Caught);
                Assert.That(Count(EventKind.Tagged), Is.EqualTo(1));
                Assert.That(Count(EventKind.Hit), Is.EqualTo(2));
                var stopped = game.Session.Sim.Tick;
                game.Primary();
                Assert.That(game.Stage, Is.EqualTo(Stage.Caught), "A tap during the tag does not skip it");
                yield return Until(() => game.ResultShown);
                Assert.That(game.Session.Sim.Tick, Is.EqualTo(stopped), "The distance is frozen");
                Assert.That(Count(EventKind.Tagged), Is.EqualTo(1));
                meters.Add(game.Session.Meters);
                Assert.That(Best.Meters, Is.EqualTo(meters.Max()));

                game.Primary();
                Assert.That(game.Stage, Is.EqualTo(Stage.Running), "No menu and no close-up");
                Assert.That(game.Chase.Settled, Is.True);
                Assert.That(game.Session.Meters, Is.Zero);
                Assert.That(game.Session.Sim.Hits, Is.Zero);
                Assert.That(game.Session.Chase.Close || game.Session.Chase.Caught, Is.False);
                Assert.That(game.Session.Sim.X, Is.Zero);
                Assert.That(game.Session.Sim.TargetLane, Is.Zero);
                Assert.That(game.Luna.Shown, Is.False);
                Assert.That(game.Hazards.Active.Min(a => a.z), Is.EqualTo(24).Within(0.001f), "Clear ground");
                game.Autopilot(true, 2, 3);
                yield return Seconds(2.2f);
                Assert.That(game.Session.Sim.Hits, Is.Zero);
                Assert.That(Shader.GetGlobalVectorArray("_GroveBodies")[1].y, Is.GreaterThan(50), "Luna's shade left with her");
                Assert.That(Shader.GetGlobalVectorArray("_GroveBodies")[0].y, Is.LessThan(2), "Ottie keeps his");
            }
            TestContext.WriteLine($"Distances {string.Join(", ", meters)} m, best {Best.Meters} m");
        }

        [UnityTest]
        public IEnumerator The_best_survives_a_relaunch_and_only_goes_up()
        {
            yield return Launch();
            game.FixedSeed = 3;
            game.Retry();
            game.Autopilot(true, 5, 6);
            yield return Until(() => game.ResultShown);
            var first = game.Session.Meters;
            Assert.That(first, Is.GreaterThan(80));
            Assert.That(Best.Meters, Is.EqualTo(first));
            yield return Launch();
            Assert.That(Best.Meters, Is.EqualTo(first));
            game.Retry();
            game.Autopilot(true, 0, 1);
            yield return Until(() => game.ResultShown);
            Assert.That(game.Session.Meters, Is.LessThan(first));
            Assert.That(Best.Meters, Is.EqualTo(first));
        }

        [UnityTest]
        public IEnumerator A_saved_log_replays_to_the_same_tag_at_30_and_60_fps()
        {
            yield return Launch();
            game.FixedSeed = 7;
            game.Retry();
            game.Autopilot(false, 1, 6, 7);
            yield return Until(() => game.Stage == Stage.Caught);
            var log = System.IO.File.ReadAllText(RunRecorder.FilePath);
            var events = game.Session.Sim.Events.ToArray();
            var picks = game.Session.Basket.Events.ToArray();
            Assert.That(picks, Is.Not.Empty);
            foreach (var fps in new[] { 30, 60 })
            {
                yield return Launch(fps);
                game.ReplayLog(log);
                yield return Until(() => game.Stage == Stage.Caught);
                Assert.That(game.Session.Sim.Events, Is.EqualTo(events), $"{fps} fps");
                Assert.That(game.Session.Basket.Events, Is.EqualTo(picks), $"{fps} fps");
            }
            Assert.That(log, Does.Contain("seed,7").And.Contain("challenge,8,11,1000,2,1.3,14,4,150,3,300,3,1.8,500,700,1.5,1000,11.3,1.28,5000,13,1.04,0,0.2,25,30,4,8,4,1.25,6").And.Contain("section,3,"));
        }

        /// <summary>Checks the whole picture the player gets while Luna is near.</summary>
        [UnityTest]
        public IEnumerator Luna_stays_below_his_feet_and_clear_of_the_next_row([Values(false, true)] bool flatOut)
        {
            yield return Launch();
            float highest = 0, room = 1, leastSeen = 1;
            int frames = 0;
            var lanes = new HashSet<int>();
            for (var seed = 1; seed <= 12; seed++)
            {
                game.RunOn(new Trail((uint)seed, flatOut ? Drawn.FlatOut : new Challenge()));
                game.Autopilot(false, 1);
                game.Chase.Lens.aspect = Phone;
                yield return Until(() => game.Session.Chase.Close);
                yield return Seconds(0.5f);
                while (game.Session.Chase.Close)
                {
                    yield return null;
                    var luna = Drawn.Seen(game.Chase.Lens, game.Luna.Body);
                    var feet = game.Chase.Lens.WorldToViewportPoint(new Vector3(game.Ottie.transform.position.x, 0, 0)).y;
                    highest = Mathf.Max(highest, luna.yMax);
                    leastSeen = Mathf.Min(leastSeen, luna.yMax);
                    room = Mathf.Min(room, feet - luna.yMax);
                    lanes.Add(Mathf.RoundToInt((float)game.Session.Sim.X));
                    foreach (var (_, z, view) in game.Hazards.Active.Where(a => a.z > 1.5f))
                        Assert.That(Seen(view.GetComponentsInChildren<Renderer>()).yMin, Is.GreaterThan(luna.yMax));
                    frames++;
                }
                yield return Seconds(1.4f);
                Assert.That(game.Luna.Shown, Is.False, "Gone again after a clean stretch");
            }
            TestContext.WriteLine($"{frames} frames. Luna reaches {leastSeen * 100:F1} to {highest * 100:F1}% up the screen, "
                + $"at least {room * 100:F1}% below his feet");
            Assert.That(leastSeen, Is.GreaterThan(0.06f), "Enough of her shows to be a warning");
            Assert.That(room, Is.GreaterThan(0.01f));
            Assert.That(lanes, Is.SupersetOf(new[] { -2, 0, 2 }));
        }

        Rect Seen(Renderer[] parts)
        {
            Vector2 min = Vector2.positiveInfinity, max = Vector2.negativeInfinity;
            foreach (var part in parts)
            {
                // The mesh points, since a box around a turned capsule is far too large.
                var mesh = part.GetComponent<MeshFilter>().sharedMesh;
                foreach (var point in Points(mesh))
                {
                    var p = game.Chase.Lens.WorldToViewportPoint(part.transform.TransformPoint(point));
                    if (p.z < game.Chase.Lens.nearClipPlane) continue;
                    min = Vector2.Min(min, p);
                    max = Vector2.Max(max, p);
                }
            }
            return Rect.MinMaxRect(min.x, min.y, max.x, max.y);
        }

        static readonly Dictionary<Mesh, Vector3[]> points = new Dictionary<Mesh, Vector3[]>();

        static Vector3[] Points(Mesh mesh)
        {
            if (!points.TryGetValue(mesh, out var all))
                points[mesh] = all = mesh.vertices.Where((_, i) => i % 5 == 0).ToArray();
            return all;
        }

        /// <summary>
        /// Every check of fairness uses the numbers in Challenge.cs. The game uses the ones in its settings. If
        /// this fails after tuning, bring Challenge.cs up to date and run the rule tests on the new numbers.
        /// </summary>
        [UnityTest]
        public IEnumerator The_game_plays_the_numbers_that_the_rule_tests_check()
        {
            yield return Launch();
            Assert.That(Trace.Write(new Trail(1, game.Settings.Challenge)), Is.EqualTo(Trace.Write(new Trail(1))));
            Assert.That(JsonUtility.ToJson(game.Settings.Move), Is.EqualTo(JsonUtility.ToJson(new MoveSettings())));
            Assert.That(Trace.Write(game.Trail), Is.EqualTo(Trace.Write(new Trail(game.Trail.Seed))));
        }

        [Test]
        public void Enough_hazards_are_made_before_the_run_for_any_trail()
        {
            var most = new Dictionary<Hazard, int>();
            for (uint seed = 1; seed <= 3000; seed++)
            {
                var trail = new Trail(seed);
                var seen = new Dictionary<Hazard, int> { [Hazard.Trunk] = 0, [Hazard.Log] = 0, [Hazard.Branch] = 0, [Hazard.Boulder] = 0 };
                // Nine minutes of rows, with everything that can be out at the same moment.
                for (int first = 0, last = 0; trail[first].Distance < 6500; last++)
                {
                    for (; trail[last].Distance - trail[first].Distance > HazardField.Ahead + HazardField.Behind; first++)
                        for (var lane = -1; lane <= 1; lane++)
                            if (seen.ContainsKey(trail[first][lane])) seen[trail[first][lane]]--;
                    for (var lane = -1; lane <= 1; lane++)
                        if (seen.ContainsKey(trail[last][lane])) seen[trail[last][lane]]++;
                    foreach (var (kind, count) in seen) most[kind] = Mathf.Max(count, most.GetValueOrDefault(kind));
                }
            }
            TestContext.WriteLine(string.Join(", ", most.Select(m => $"{m.Key} {m.Value}")));
            foreach (var (kind, count) in most) Assert.That(HazardField.Enough(kind), Is.GreaterThanOrEqualTo(count), $"{kind}");
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator Ten_minutes_reuse_the_same_objects_and_leave_no_gaps()
        {
            yield return Launch(20);
            game.FixedSeed = 11;
            game.Retry();
            game.Autopilot(false);
            var minutes = new List<string>();
            var made = new List<int>();
            float slowest = 99, quickest = 0;
            int mostHazards = 0, mostSections = 0, fewestSections = int.MaxValue;
            while (game.Session.Time < 600)
            {
                yield return null;
                var distance = game.Session.Sim.Distance(game.Session.Ahead);
                mostHazards = Mathf.Max(mostHazards, game.Hazards.Active.Count);
                mostSections = Mathf.Max(mostSections, game.Scenery.Active.Count);
                fewestSections = Mathf.Min(fewestSections, game.Scenery.Active.Count);
                var speed = (float)game.Session.Sim.Speed();
                (slowest, quickest) = (Mathf.Min(slowest, speed), Mathf.Max(quickest, speed));
                var expected = game.Scenery.Active.First().index;
                foreach (var (index, view) in game.Scenery.Active)
                {
                    Assert.That(index, Is.EqualTo(expected++), "A piece of trail is missing");
                    Assert.That(view.transform.position.z, Is.EqualTo(index * 16 - distance).Within(0.001));
                }
                Assert.That(game.Scenery.Active.First().index * 16 - distance, Is.LessThan(-16));
                Assert.That(expected * 16 - distance, Is.GreaterThanOrEqualTo(HazardField.Ahead));
                if (game.Session.Time < 60 * (minutes.Count + 1)) continue;
                made.Add(game.Hazards.transform.childCount + game.Scenery.transform.childCount);
                minutes.Add($"{game.Hazards.transform.childCount}+{game.Scenery.transform.childCount}");
            }
            TestContext.WriteLine($"{game.Session.Meters} m, {game.Trail.Sections.Count} sections, {Count(EventKind.Clear)} rows, {game.Session.Sim.Hits} hits, {slowest:F1} to {quickest:F1} m/s");
            TestContext.WriteLine($"Active at once: at most {mostHazards} hazards, {fewestSections} to {mostSections} trail pieces");
            TestContext.WriteLine($"Hazards and pieces made by the end of each minute: {string.Join(", ", minutes)}");
            Assert.That(game.Session.Sim.Hits, Is.Zero);
            Assert.That(mostHazards, Is.LessThanOrEqualTo(27));
            Assert.That(mostSections, Is.LessThanOrEqualTo(13));
            Assert.That(made.Last(), Is.LessThanOrEqualTo(80));
            Assert.That(made, Has.All.EqualTo(made[0]), "The pools never grow during a run");
        }
    }
}
