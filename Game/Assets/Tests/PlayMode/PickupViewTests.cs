using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace OttieRun.Tests
{
    /// <summary>The strawberries, jars and fireflies as they are drawn, and the counts on the signs.</summary>
    public class PickupViewTests
    {
        // The pilot meets its first jar here after 28.6 seconds.
        const int JarSeed = 209;
        RunGame game;
        string realBest;
        VisualElement Root => game.Overlay.Document.rootVisualElement;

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
            Calm.Pretend = null;
            Time.captureDeltaTime = 0;
        }

        IEnumerator Launch(float fps = 60)
        {
            Time.captureDeltaTime = 1 / fps;
            yield return SceneManager.LoadSceneAsync("Run");
            game = Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        IEnumerator Until(System.Func<bool> done, float seconds = 90)
        {
            for (var end = Time.time + seconds; !done();)
            {
                Assert.That(Time.time, Is.LessThan(end), "It took too long");
                yield return null;
            }
        }

        IEnumerator Run(int seed, bool counts, params int[] mistakes)
        {
            yield return Launch();
            game.FixedSeed = seed;
            game.Retry();
            game.Autopilot(counts, mistakes);
            yield return null;
        }

        bool Up(string name)
        {
            for (var each = Root.Q(name); each != null; each = each.parent)
                if (each.resolvedStyle.display == DisplayStyle.None) return false;
            return true;
        }

        string Words(string name) => Root.Q<Engraved>(name).Words;

        void Click(string name)
        {
            Vector2 at = Root.Q(name).worldBound.center;
            using var down = PointerDownEvent.GetPooled(new Event { type = EventType.MouseDown, mousePosition = at });
            Root.panel.visualTree.SendEvent(down);
            using var up = PointerUpEvent.GetPooled(new Event { type = EventType.MouseUp, mousePosition = at });
            Root.panel.visualTree.SendEvent(up);
        }

        /// <summary>Drawn where the rules have them, never twice, and gone once he has them.</summary>
        [UnityTest]
        public IEnumerator Every_berry_in_view_is_drawn_until_he_has_it()
        {
            yield return Run(JarSeed, false, -1);
            var (most, most2, worst) = (0, 0, 0f);
            for (var frame = 0; game.Session.Time < 60; frame++)
            {
                yield return null;
                var (basket, distance) = (game.Session.Basket, game.Session.Sim.Distance(game.Session.Ahead));
                var left = basket.Pickups.Berries.Select((b, i) => (b, i)).Where(p => p.b.Distance > distance - 5 && p.b.Distance < distance + 60 && !basket.Taken(p.i)).ToArray();
                var drawn = game.Pickups.Places.ToList();
                (most, most2) = (Mathf.Max(most, drawn.Count), Mathf.Max(most2, game.Pickups.Glints.Count));
                if (frame % 7 != 0) continue;
                foreach (var (b, i) in left)
                {
                    var near = drawn.Min(d => Vector3.Distance(d, new Vector3(b.Lane * 2, (float)b.Height, (float)(b.Distance - distance))));
                    worst = Mathf.Max(worst, near);
                }
                // The rest are on their way to him, just got there or still growing far away.
                var rest = drawn.Count(d => d.z > 1.5f && d.z < 60) - left.Count(p => p.b.Distance - distance > 1.5);
                Assert.That(rest, Is.InRange(0, basket.Flying.Count), $"{game.Session.Time:F2} s");
            }
            TestContext.WriteLine($"At most {most} berries and {most2} soft shapes at once, {game.Session.Basket.Berries} berries in the end");
            Assert.That(worst, Is.LessThan(0.05f), "They only bob a little");
            Assert.That(most2, Is.LessThan(game.Pickups.Glints.Room), "There is room for more");
        }

        [Test]
        public void There_is_room_for_all_the_berries_of_any_trail()
        {
            var most = 0;
            for (uint seed = 1; seed <= 150; seed++)
            {
                var pickups = new Pickups(new MoveSettings(), new Trail(seed));
                pickups.Reveal(1500);
                var at = pickups.Berries.Select(b => b.Distance).ToArray();
                for (int i = 0, k = 0; i < at.Length; i++)
                {
                    while (at[i] - at[k] > PickupField.Ahead + 6) k++;
                    most = Mathf.Max(most, i - k + 1);
                }
            }
            TestContext.WriteLine($"{most} at once");
            Assert.That(most, Is.LessThan(PickupField.Most), "And some are on their way to him too");
        }

        /// <summary>As big as the rules think they are, simpler with distance, and facing the camera from every side.</summary>
        [UnityTest]
        public IEnumerator The_models_fit_the_rules()
        {
            yield return Launch();
            var rules = game.Settings.Move.Pickup;
            Mesh[] Levels(string name) => (Mesh[])typeof(PickupField).GetField(name, System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(game.Pickups);
            foreach (var (name, size, most) in new[] { ("berry", rules.Berry, new[] { 1400, 400, 100 }), ("jar", rules.Jar, new[] { 3200, 700 }) })
            {
                var levels = Levels(name);
                Assert.That(levels.Length, Is.EqualTo(most.Length));
                for (var i = 0; i < levels.Length; i++)
                {
                    var mesh = levels[i];
                    Assert.That(mesh.triangles.Length / 3, Is.LessThan(most[i]), $"{name} {i}");
                    var box = mesh.bounds.size;
                    Assert.That(size, Is.InRange(0.94 * box.x, box.y), $"{name} {i} is {box}, so its size is not between its width and its height");
                    // The space inside comes out above zero only when the outsides of the faces look out.
                    var (points, faces, space) = (mesh.vertices, mesh.triangles, 0f);
                    for (var k = 0; k < faces.Length; k += 3)
                        space += Vector3.Dot(points[faces[k]], Vector3.Cross(points[faces[k + 1]], points[faces[k + 2]])) / 6;
                    Assert.That(space, Is.GreaterThan(0.2f * box.x * box.x * box.x), $"{name} {i}");
                }
            }
        }

        [UnityTest]
        public IEnumerator Fireflies_come_and_leave_one_by_one([Values(false, true)] bool calm)
        {
            Calm.Pretend = calm;
            yield return Run(JarSeed, false, -1);
            yield return Until(() => game.Session.Basket.Events.Any(e => e.Kind == PickKind.Powerup));
            var swarm = new Dictionary<int, int>();
            var came = game.Session.Basket.Events.First(e => e.Kind == PickKind.Powerup).Tick;
            while (game.Session.Sim.Tick < came + 9.5 * RunSim.Rate)
            {
                yield return null;
                var left = 8 - (game.Session.Sim.Clock(game.Session.Ahead) - came / (double)RunSim.Rate);
                // One more flies with each berry on its way.
                swarm[(int)System.Math.Floor(left * 10)] = game.Pickups.Flies - game.Session.Basket.Flying.Count - (game.Pickups.Jars > 0 ? 5 : 0);
            }
            Assert.That(swarm.Where(s => s.Key is > 31 and < 75).Select(s => s.Value), Is.All.EqualTo(10));
            var last = swarm.Where(s => s.Key is <= 31 and >= -9).OrderByDescending(s => s.Key).Select(s => s.Value).ToArray();
            TestContext.WriteLine(string.Join(" ", last));
            Assert.That(last.Zip(last.Skip(1), (a, b) => a - b), Is.All.InRange(0, 1), "One at a time, and none comes back");
            Assert.That(last[^1], Is.Zero);
            Assert.That(swarm[10], Is.InRange(3, 7), "About half of them are left in the last second");
        }

        [UnityTest]
        public IEnumerator A_pause_with_the_button_freezes_everything_and_a_retry_starts_at_zero()
        {
            yield return Run(JarSeed, false, 25, 26);
            yield return Until(() => game.Session.Basket.Flying.Count > 0 && game.Session.Basket.Events.Any(e => e.Kind == PickKind.Powerup));
            Click("pause");
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused));
            yield return null;
            string Picture() => string.Join(" ", game.Pickups.Places.Select(p => p.ToString("F4"))) + $" {game.Pickups.Flies} {game.Pickups.Glints.Count} {game.Session.Basket.Berries}";
            var before = Picture();
            for (var i = 0; i < 90; i++) yield return null;
            Assert.That(Picture(), Is.EqualTo(before));
            var left = game.Session.Basket.SwarmLeft(game.Session.Sim.Clock());
            Click("tap");
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting));
            yield return Until(() => game.Stage == Stage.Running);
            Assert.That(game.Session.Basket.SwarmLeft(game.Session.Sim.Clock()), Is.EqualTo(left).Within(0.03), "The pause cost the fireflies nothing");
            yield return Until(() => game.ResultShown);
            var got = game.Session.Basket.Berries;
            Assert.That(got, Is.GreaterThan(20));
            Assert.That(Words("resultBerries"), Is.EqualTo($"{got}"));
            yield return null;
            yield return null;
            Click("tap");
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            yield return null;
            Assert.That((game.Session.Basket.Berries, Words("berries"), game.Pickups.Flies), Is.EqualTo((0, "0", 0)));
        }

        /// <summary>The tag stops the count. A berry on its way hangs in the air and does not count.</summary>
        [UnityTest]
        public IEnumerator The_tag_stops_berries_on_their_way()
        {
            // The first wrong row comes just after the jar.
            yield return Launch();
            for (var row = 14; row < 24; row++)
            {
                game.FixedSeed = JarSeed;
                game.Retry();
                game.Autopilot(true, row, row + 1);
                yield return Until(() => game.Stage == Stage.Caught);
                if (game.Session.Basket.Flying.Count > 0) break;
            }
            var (flying, got) = (game.Session.Basket.Flying.Count, game.Session.Basket.Berries);
            Assert.That(flying, Is.GreaterThan(0));
            yield return Until(() => game.SinceCaught > 1.2f);
            Assert.That((game.Session.Basket.Flying.Count, game.Session.Basket.Berries, Best.Berries), Is.EqualTo((flying, got, got)));
            Assert.That(game.Pickups.Flies, Is.EqualTo(flying), "The swarm has left");
            Assert.That((Words("berries"), Words("resultBerries")), Is.EqualTo(($"{got}", $"{got}")));
        }

        [UnityTest]
        public IEnumerator Both_counts_are_right_after_a_restart()
        {
            yield return Run(61, true, 12, 13);
            Assert.That(Up("tag"), Is.False, "No best yet");
            Assert.That(Up("berryTag"), Is.True);
            Assert.That(Root.Q("berryTag").resolvedStyle.top, Is.EqualTo(51.36f).Within(0.5f), "Under the board");
            var seen = new HashSet<string>();
            while (game.Stage != Stage.Caught)
            {
                yield return null;
                Assert.That(Words("berries"), Is.EqualTo($"{game.Session.Basket.Berries}"));
                seen.Add(Words("berries"));
            }
            yield return Until(() => game.ResultShown);
            var (meters, berries) = (game.Session.Meters, game.Session.Basket.Berries);
            Assert.That(seen.Count, Is.EqualTo(berries + 1), "It counted every one");
            Assert.That((Best.Meters, Best.Berries), Is.EqualTo((meters, berries)));
            Assert.That(Words("resultMost"), Is.EqualTo($"Best {berries}"));

            // A new start of the app reads both from the iPhone again.
            yield return Launch();
            Assert.That((Best.Meters, Best.Berries), Is.EqualTo((meters, berries)));
            game.FixedSeed = 61;
            game.Retry();
            game.Autopilot(true, 3, 4);
            yield return null;
            Assert.That(Words("best"), Is.EqualTo($"Best {meters} m"));
            Assert.That(Root.Q("berryTag").resolvedStyle.top, Is.EqualTo(90.06f).Within(0.5f), "Under the best");
            yield return Until(() => game.ResultShown);
            var fewer = game.Session.Basket.Berries;
            Assert.That(fewer, Is.InRange(1, berries - 1));
            Assert.That((Best.Meters, Best.Berries), Is.EqualTo((meters, berries)));
            Assert.That((Words("resultBerries"), Words("resultMost")), Is.EqualTo(($"{fewer}", $"Best {berries}")));
        }

        [UnityTest]
        public IEnumerator Practice_has_no_berries_and_no_sign_for_them()
        {
            yield return Launch();
            game.Practise();
            yield return null;
            yield return null;
            Assert.That(Up("berryTag"), Is.False);
            Assert.That((game.Pickups.Berries, game.Pickups.Jars, game.Pickups.Glints.Count), Is.EqualTo((0, 0, 0)));
        }

        [UnityTest]
        public IEnumerator One_of_each_is_drawn_behind_the_loading_picture()
        {
            yield return Launch();
            yield return null;
            Assert.That(game.Overlay.Loading, Is.True);
            Assert.That((game.Pickups.Berries, game.Pickups.Jars, game.Pickups.Glints.Count), Is.EqualTo((3, 2, 1)));
            var lens = game.Chase.Lens;
            foreach (var at in game.Pickups.Places)
            {
                var seen = lens.WorldToViewportPoint(at);
                Assert.That(seen.x is > 0 and < 1 && seen.y is > 0 and < 1 && seen.z > 0, "The camera looks at it");
            }
            yield return Until(() => !game.Overlay.Loading);
            yield return null;
            Assert.That(game.Pickups.Places.All(p => p.w == 1 || p.z > 60), Is.True, "And the real ones after it");
        }

        /// <summary>What finding out where the berries lie costs, since it plays hidden runs ahead of him.</summary>
        [UnityTest]
        public IEnumerator Looking_ahead_never_takes_long()
        {
            yield return Run(JarSeed, false, -1);
            Time.captureDeltaTime = 1 / 60f;
            var watch = new System.Diagnostics.Stopwatch();
            var times = new List<double>();
            var pickups = new Pickups(game.Settings.Move, new Trail(77, game.Settings.Challenge));
            for (var at = 72.0; at < 3000; at += 0.15)
            {
                watch.Restart();
                pickups.Reveal(at);
                pickups.Prepare();
                times.Add(watch.Elapsed.TotalMilliseconds);
            }
            var first = times[0];
            times.Sort();
            TestContext.WriteLine($"First {first:F2} ms, then 99 of 100 frames under {times[(int)(times.Count * 0.99)]:F2} ms, worst {times[^2]:F2} ms");
            Assert.That(times[^2], Is.LessThan(4), "On this Mac");
        }
    }
}
