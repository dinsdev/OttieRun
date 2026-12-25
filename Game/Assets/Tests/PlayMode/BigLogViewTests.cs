using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>What a player sees of the big logs. BigLogTests has their rules.</summary>
    public class BigLogViewTests
    {
        RunGame game;

        IEnumerator Open(float fps = 60)
        {
            Time.captureDeltaTime = 1 / fps;
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        [TearDown]
        public void End() => Time.captureDeltaTime = 0;

        static IEnumerable<string> Ways => LogWays.Names;

        /// <summary>Play one way on or off, and look at every frame from a second before the log until it is over.</summary>
        IEnumerator Watch(string name, double speed, Action look)
        {
            var way = LogWays.Get(name, speed);
            game.RunOn(way.Course);
            foreach (var (at, swipe) in way.Swipes) game.Session.Add(swipe, way.Course.Pace.Seconds(at));
            var (from, end) = (way.Course.Pace.Seconds(LogWays.Start) - 1, way.Course.Pace.Seconds(LogWays.Start + LogWays.Long(speed)) + 1);
            var after = 0;
            while (after < 150 && (game.Stage == Stage.Caught || game.Session.Time < end))
            {
                yield return null;
                if (game.Stage == Stage.Caught) after++;
                if (game.Session.Time > from) look();
            }
            Assert.That(game.Stage == Stage.Caught, Is.EqualTo(way.Tags), name);
        }

        double Distance => game.Stage == Stage.Caught
            ? game.Session.Sim.Distance() + game.Ottie.Moves.Braking((float)Caught) : game.Session.Sim.Distance(game.Session.Ahead);
        double Caught => game.SinceCaught;

        [Test]
        public void The_checker_looks_from_where_the_camera_is()
        {
            var settings = ScriptableObject.CreateInstance<RunSettings>();
            Assert.That(settings.CameraHeight, Is.EqualTo((float)Reach.Eye));
            Assert.That(settings.CameraBack, Is.EqualTo((float)Reach.EyeBack));
        }

        /// <summary>
        /// The lowest point of his soles, over the ground right under him. On a log it has to be the same as on
        /// the trail, on the ramp as well as on the top.
        /// </summary>
        [UnityTest, Timeout(300000)]
        public IEnumerator His_feet_stay_on_the_ramp_and_the_top()
        {
            yield return Open();
            foreach (var speed in Drawn.Speeds)
            {
                var lows = new Dictionary<string, List<float>> { ["trail"] = new List<float>(), ["ramp"] = new List<float>(), ["top"] = new List<float>() };
                yield return Watch("ramp-and-end", speed, () =>
                {
                    var sim = game.Session.Sim;
                    var along = Distance - LogWays.Start;
                    if (sim.Pose != Pose.Run || sim.Lift(game.Session.Ahead) > 0 && along > LogWays.Long(speed) - 0.5) return;
                    var place = along < -0.6 ? "trail" : along > 0.6 && along < 2.4 ? "ramp" : along > 3.6 && along < LogWays.Long(speed) - 0.6 ? "top" : null;
                    if (place == null) return;
                    lows[place].Add(Drawn.Points(game.Ottie.Body).Where(p => p.y < game.Ottie.Floor + 0.35f)
                        .Min(p => p.y - (float)sim.Course.Ground(game.Settings.Move, 0, Distance + p.z)));
                });
                foreach (var (place, low) in lows) TestContext.WriteLine($"{speed} m/s on the {place}: lowest point {low.Min() * 100:F1} to {low.Max() * 100:F1} cm over the ground, {low.Count} frames");
                foreach (var place in new[] { "ramp", "top" })
                {
                    Assert.That(lows[place].Min(), Is.EqualTo(lows["trail"].Min()).Within(0.04f), place);
                    Assert.That(lows[place].Max(), Is.EqualTo(lows["trail"].Max()).Within(0.05f), place);
                }
            }
        }

        /// <summary>
        /// Neither of them is ever drawn deep inside the wood. The rules let his toes and his fur sink in a
        /// little when he bumps into it.
        /// </summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator Nobody_is_drawn_inside_the_wood([ValueSource(nameof(Ways))] string name)
        {
            yield return Open();
            foreach (var speed in Drawn.Speeds)
            {
                var worst = new Dictionary<string, (float deep, string when)> { ["Ottie"] = (0, "never"), ["Luna"] = (0, "never") };
                yield return Watch(name, speed, () =>
                {
                    var (distance, course, set) = (Distance, game.Session.Sim.Course, game.Settings.Move);
                    foreach (var (who, body) in new[] { ("Ottie", game.Ottie.Body), ("Luna", game.Luna.Body) })
                    {
                        if (who == "Luna" && !game.Luna.Shown) continue;
                        // How far each hair is inside, by the shortest way out. The strand that is 2% deepest counts.
                        var deep = Drawn.Points(body, 5).Select(p => Inside(course, set, p.x, p.y, distance + p.z)).OrderByDescending(d => d).ToArray();
                        var most = deep[deep.Length / 50];
                        if (most > worst[who].deep) worst[who] = (most, $"{distance - LogWays.Start:F2} m along at {game.Session.Time:F2} s, {game.Session.Sim.Pose}{(game.Stage == Stage.Caught ? $", {Caught:F2} s after the tag" : "")}");
                    }
                });
                foreach (var (who, (deep, when)) in worst) TestContext.WriteLine($"{name} at {speed} m/s: {who} {deep * 100:F0} cm, {when}");
                foreach (var (who, (deep, when)) in worst) Assert.That(deep, Is.LessThan(0.16f), $"{who} at {speed} m/s, {when}");
            }
        }

        static float Inside(Course course, MoveSettings set, float x, float y, double z)
        {
            var most = 0f;
            for (var i = course.LogNear(z); i < course.LogCount && course.Log(i).Start < z; i++)
            {
                var log = course.Log(i);
                if (z >= log.End) continue;
                var side = (float)set.BigLog.Width / 2 - Mathf.Abs(x - log.Lane * 2);
                var top = (float)log.Top(set.BigLog, z) - y;
                var front = log.Ramp ? 99 : (float)(z - log.Start);
                most = Mathf.Max(most, Mathf.Min(side, top, front, (float)(log.End - z)));
            }
            return most;
        }

        static Vector4 Middle(ActorBody body)
        {
            var sum = Vector3.zero;
            var count = 0;
            foreach (var p in Drawn.Points(body, 9)) (sum, count) = (sum + p, count + 1);
            return sum / count;
        }

        /// <summary>He and Luna move smoothly from frame to frame, on every way on and off.</summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator Nobody_jumps_from_one_frame_to_the_next([ValueSource(nameof(Ways))] string name)
        {
            yield return Open();
            // What a lane change on open trail looks like from one frame to the next.
            var plain = 0f;
            Vector4? before = null;
            game.RunOn(new Course(100000, new Row(500, Hazard.None, Hazard.Log, Hazard.None)));
            game.Session.Add(Swipe.Left, 1);
            game.Session.Add(Swipe.Right, 2);
            while (game.Session.Time < 3)
            {
                yield return null;
                var at = Middle(game.Ottie.Body);
                if (before is Vector4 had) plain = Mathf.Max(plain, Mathf.Abs(at.x - had.x));
                before = at;
            }
            foreach (var speed in Drawn.Speeds)
            {
                var last = new Dictionary<string, Vector3>();
                var most = new Dictionary<string, (Vector3 step, string when)>();
                yield return Watch(name, speed, () =>
                {
                    foreach (var (who, at) in new[]
                    {
                        // The middle of what is drawn, since a clip moves its own root around.
                        ("Ottie", Middle(game.Ottie.Body)), ("Luna", game.Luna.Shown ? Middle(game.Luna.Body) : default),
                        ("Camera", (Vector4)game.Chase.transform.position),
                    })
                    {
                        if (at == default) { last.Remove(who); continue; }
                        if (last.TryGetValue(who, out var was))
                        {
                            var step = new Vector3(Mathf.Abs(at.x - was.x), Mathf.Abs(at.y - was.y), Mathf.Abs(at.z - was.z));
                            most.TryGetValue(who, out var had);
                            most[who] = (Vector3.Max(had.step, step), step.y > had.step.y ? $"{Distance - LogWays.Start:F2} m along, {game.Session.Sim.Pose}{(game.Stage == Stage.Caught ? $", {Caught:F2} s after the tag" : "")}" : had.when);
                        }
                        last[who] = at;
                    }
                });
                foreach (var (who, (step, when)) in most) TestContext.WriteLine($"{name} at {speed} m/s: {who} moves at most {step.x * 100:F0} cm across, {step.y * 100:F0} up or down and {step.z * 100:F0} along in a frame, {when}");
                // A slide swiped while he falls brings him down from a meter up in a tenth of a second. That takes the same
                // time at every speed, but the frames catch another moment of it.
                Assert.That(most["Ottie"].step.y, Is.LessThan(name.EndsWith("-then-slide") ? 0.31f : 0.18f), most["Ottie"].when);
                Assert.That(most["Ottie"].step.x, Is.LessThan(plain + 0.05f), $"A plain lane change is {plain * 100:F0} cm");
                if (most.TryGetValue("Luna", out var luna)) Assert.That(luna.step.y, Is.LessThan(0.2f), luna.when);
                Assert.That(most["Camera"].step.y, Is.LessThan(0.04f));
            }
        }

        /// <summary>A bump sends him back to his lane, so the next swipe the same way is a dodge that way again.</summary>
        [UnityTest]
        public IEnumerator A_swipe_after_a_bump_plays_the_right_dodge([Values(-1, 1)] int way, [Values(Hazard.Ramp, Hazard.Wall)] Hazard end)
        {
            yield return Open();
            var course = new Course(100000, new Row(40, way < 0 ? end : Hazard.None, Hazard.None, way > 0 ? end : Hazard.None) { Length = 16 });
            game.RunOn(course);
            var swipe = way < 0 ? Swipe.Left : Swipe.Right;
            var second = course.Pace.Seconds(60);
            game.Session.Add(swipe, course.Pace.Seconds(46));
            game.Session.Add(swipe, second);
            while (game.Session.Time < second - 0.1) yield return null;
            Assert.That(game.Session.Sim.Events.Count(e => e.Kind == EventKind.Bump), Is.EqualTo(1));
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(0));
            while (game.Session.Time < second + 0.1) yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(way));
            Assert.That(game.Ottie.Moves.Now.ToLowerInvariant(), Does.Contain(way < 0 ? "left" : "right"));
        }

        /// <summary>One line a frame, to look closely at a way on or off. OTTIE_WAY picks it.</summary>
        [UnityTest, Explicit]
        public IEnumerator Write_down_every_frame()
        {
            yield return Open();
            yield return Watch(Environment.GetEnvironmentVariable("OTTIE_WAY") ?? "blunt-end", double.Parse(Environment.GetEnvironmentVariable("OTTIE_SPEED") ?? "8"), () =>
            {
                var (sim, ahead) = (game.Session.Sim, game.Session.Ahead);
                var at = game.Ottie.Body.Place.GetColumn(3);
                TestContext.WriteLine($"{Distance - LogWays.Start:F2} {sim.Pose} lift {sim.Lift(ahead):F2} floor {sim.Floor(ahead):F2} air {sim.Air(ahead):F2} drawn y {at.y:F2} z {at.z:F2} soles {Drawn.Points(game.Ottie.Body, 3).Min(p => p.y):F2} luna {(game.Luna.Shown ? $"{game.Luna.Body.Place.GetColumn(3).y:F2} {game.Luna.Body.Place.GetColumn(3).z:F2} nose {Drawn.Points(game.Luna.Body, 5).Max(p => p.z):F2}" : "")}");
            });
        }

        /// <summary>The view goes up a little on a log and never as high as the sunbeams.</summary>
        [UnityTest]
        public IEnumerator The_camera_rises_part_of_the_way()
        {
            yield return Open();
            float low = 9, high = 0;
            yield return Watch("ramp-jumps", 8, () =>
            {
                var y = game.Chase.transform.position.y;
                (low, high) = (Mathf.Min(low, y), Mathf.Max(high, y));
            });
            TestContext.WriteLine($"From {low:F2} to {high:F2} m");
            Assert.That(low, Is.EqualTo(2.89f).Within(0.005f));
            Assert.That(high, Is.InRange(3.05f, 3.10f));
        }

        /// <summary>The pieces cover exactly the length the rules give a log, without a gap, at every distance.</summary>
        [UnityTest]
        public IEnumerator It_is_drawn_as_long_and_as_high_as_the_rules_say()
        {
            yield return Open();
            var size = game.Settings.Move.BigLog;
            foreach (var kind in new[] { Hazard.Ramp, Hazard.Wall })
            foreach (var length in new[] { 14.4, 16, 19.9, 24.2, BigLogView.Piece * 7 - 0.1 })
            foreach (var away in new[] { 5, 45, 80 })
            {
                var course = new Course(100000, new Row(100, kind, Hazard.None, Hazard.None) { Length = length });
                game.Hazards.Begin(game.Settings, course);
                game.Hazards.Show((100 - away) / 8.0, 100 - away, 0, 0, 0, 1);
                var view = game.Hazards.Logs.Single();
                Assert.That(view.transform.position, Is.EqualTo(new Vector3(-2, 0, away)));
                var wide = 0f;
                var top = new List<(float z, float y)>();
                for (var i = 0; i < view.Pieces; i++)
                {
                    var shape = view.Shapes[i];
                    foreach (var p in shape.sharedMesh.vertices)
                    {
                        // The shader's cut.
                        var z = Mathf.Min(p.z, i == view.Pieces - 1 ? (float)length - i * BigLogView.Piece : 99) + i * BigLogView.Piece;
                        wide = Mathf.Max(wide, Mathf.Abs(p.x));
                        if (Mathf.Abs(p.x) < 0.45f) top.Add((z, p.y));
                    }
                }
                var end = top.Max(t => t.z);
                // Under his feet the wood is where the rules have it, within the thickness of the moss.
                var over = top.Where(t => t.y > 0.02f && t.z > 0.05f).Select(t => t.y - (float)(kind == Hazard.Ramp ? size.Rise(t.z) : size.Height)).ToArray();
                TestContext.WriteLine($"{kind} {length:F1} m at {away} m: ends at {end:F2} m, {wide:F2} m out, top {over.Max() * 100:F1} cm over the rule");
                Assert.That(end, Is.EqualTo((float)length).Within(0.02f));
                Assert.That(wide, Is.EqualTo((float)size.Width / 2).Within(0.06f));
                Assert.That(over.Max(), Is.LessThan(0.06f));
                // And nowhere is it lower. The highest point of every meter says so.
                var under = top.Where(t => t.z > 0.05f).GroupBy(t => (int)t.z).Select(g => g.Max(t => t.y - (float)(kind == Hazard.Ramp ? size.Rise(t.z) : size.Height))).ToArray();
                Assert.That(under.Min(), Is.GreaterThan(-0.03f), "Ottie would run above the wood");
            }
        }

        /// <summary>
        /// A log lasts a set time, so it gets longer with the speed. A longer one than all pieces together would
        /// end in the air under his feet.
        /// </summary>
        [UnityTest]
        public IEnumerator Every_log_fits_into_its_pieces()
        {
            yield return Open();
            var longest = 0.0;
            var where = "";
            foreach (var challenge in new[] { new Challenge(), Drawn.FlatOut })
                for (uint seed = 1; seed <= 3000; seed++)
                {
                    var trail = new Trail(seed, challenge);
                    _ = trail.Ground(game.Settings.Move, 0, 6000);
                    for (var i = 0; i < trail.LogCount; i++)
                    {
                        var log = trail.Log(i);
                        if (log.End - log.Start > longest) (longest, where) = (log.End - log.Start, $"seed {seed} at {log.Start:F0} m");
                    }
                }
            game.Hazards.Begin(game.Settings, new Course(100000, new Row(100, Hazard.Ramp, Hazard.None, Hazard.None) { Length = longest }));
            game.Hazards.Show(12, 95, 0, 0, 0, 1);
            var view = game.Hazards.Logs.Single();
            TestContext.WriteLine($"The longest on 6,000 trails is {longest:F2} m, {where}. The pieces reach {view.Shapes.Length * BigLogView.Piece:F0} m, and it uses {view.Pieces} of {view.Shapes.Length}");
            Assert.That(longest, Is.GreaterThan(22), "One as long as the last step makes them");
            Assert.That(longest, Is.LessThan(view.Shapes.Length * BigLogView.Piece - 1));
        }

        /// <summary>The run needs no more of them than are made before it starts.</summary>
        [Test]
        public void There_are_always_enough_ready()
        {
            var most = 0;
            foreach (var challenge in new[] { new Challenge(), Drawn.FlatOut })
                for (uint seed = 1; seed <= 1500; seed++)
                {
                    var trail = new Trail(seed, challenge);
                    for (var row = 0; trail[row].Distance < 6500;) row++;
                    for (int i = 0, first = 0; i < trail.LogCount; i++)
                    {
                        while (trail.Log(first).End < trail.Log(i).Start - HazardField.Ahead - 10) first++;
                        most = Math.Max(most, i - first + 1);
                    }
                }
            TestContext.WriteLine($"Never more than {most} at once on 3,000 trails");
            Assert.That(HazardField.EnoughLogs, Is.InRange(most, most + 2));
        }

        /// <summary>At the tag they stand on the same ground, side by side, and never in the wood of a log.</summary>
        [UnityTest, Timeout(300000)]
        public IEnumerator They_end_up_side_by_side_on_the_same_ground([Values("tag-on-top", "tag-at-blunt-end", "tag-beside", "tag-between", "tag-after-top", "tag-from-ramp", "tag-off-center")] string name)
        {
            yield return Open();
            yield return Watch(name, 8, () => { });
            var (his, hers) = (game.Ottie.transform.position, game.Luna.Body.Place.GetColumn(3));
            var high = name is "tag-beside" or "tag-between" or "tag-after-top" ? 0 : 1f;
            var middle = name == "tag-off-center" ? -2 : 0;
            TestContext.WriteLine($"{name}: Ottie at {his:F2} on ground {game.Ottie.Floor:F2}, Luna at {hers:F2}");
            Assert.That(game.Ottie.Floor, Is.EqualTo(high).Within(0.01f));
            Assert.That(Drawn.Points(game.Luna.Body, 5).Min(p => game.Chase.Lens.WorldToViewportPoint(p).x), Is.GreaterThan(0), "She is on the screen");
            Assert.That(Drawn.Points(game.Luna.Body, 5).Max(p => game.Chase.Lens.WorldToViewportPoint(p).x), Is.LessThan(1), "She is on the screen");
            foreach (var (who, body) in new[] { ("Ottie", game.Ottie.Body), ("Luna", game.Luna.Body) })
            {
                var low = Drawn.Points(body).Min(p => p.y);
                Assert.That(low, Is.EqualTo(high).Within(0.06f), who);
            }
            if (high > 0)
                foreach (var body in new[] { game.Ottie.Body, game.Luna.Body })
                {
                    var feet = Drawn.Points(body).Where(p => p.y < high + 0.08f).ToArray();
                    TestContext.WriteLine($"Feet from {feet.Min(p => p.x):F2} to {feet.Max(p => p.x):F2} m");
                    Assert.That(feet.Max(p => Mathf.Abs(p.x - middle)), Is.LessThan(0.80f), "Their feet are on the top");
                }
        }
    }
}
