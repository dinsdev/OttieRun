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
                var left = 8 - (game.Session.Sim.PlayTime(game.Session.Ahead) - came / (double)RunSim.Rate);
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
            var left = game.Session.Basket.SwarmLeft(game.Session.Sim.PlayTime());
            Click("tap");
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting));
            yield return Until(() => game.Stage == Stage.Running);
            Assert.That(game.Session.Basket.SwarmLeft(game.Session.Sim.PlayTime()), Is.EqualTo(left).Within(0.03), "The pause cost the fireflies nothing");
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

        /// <summary>The tag stops the count. A berry on its way goes out where it is and does not count.</summary>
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
            Assert.That(game.Pickups.Flies, Is.Zero, "The swarm has left, and so have those with a berry");
            var chest = game.Ottie.transform.position + new Vector3(0, 0.7f, 0.2f);
            Assert.That(game.Pickups.Places.Count(p => Vector3.Distance(p, chest) < 0.9f), Is.Zero, "Nothing hangs on him");
            Assert.That((Words("berries"), Words("resultBerries")), Is.EqualTo(($"{got}", $"{got}")));
        }

        /// <summary>
        /// Something he got just before the tag, or before a pause, does not hang on him. The sparks and the light
        /// of a jar go on after the tag. In a pause they stand still, and finish after it.
        /// </summary>
        [UnityTest]
        public IEnumerator Nothing_he_got_sticks_to_him()
        {
            yield return Launch();
            // Berries that still lie ahead of him shrink away before they get this near.
            int Close() => game.Pickups.Places.Count(p => Mathf.Abs(p.x - game.Ottie.transform.position.x) < 0.5f && p.z is > -0.4f and < 0.38f);
            var (sparks, shrinking) = (0, 0);
            for (var seed = 1; seed <= 60 && (sparks < 3 || shrinking < 2); seed++)
            {
                game.FixedSeed = seed;
                game.Retry();
                game.Autopilot(true, 3, 4);
                yield return Until(() => game.Stage == Stage.Caught);
                var (basket, tick) = (game.Session.Basket, game.Session.Sim.Tick);
                var last = basket.Events.Where(e => e.Kind != PickKind.SwarmGone).Select(e => (tick - e.Tick) / (double)RunSim.Rate).DefaultIfEmpty(9).Min();
                if (last > 0.29) continue;
                sparks++;
                if (last < 0.15) shrinking++;
                var got = basket.Berries;
                yield return Until(() => game.SinceCaught > 1);
                Assert.That(game.Pickups.Sparks, Is.Zero, $"Seed {seed}, a second after the tag");
                Assert.That(Close(), Is.Zero, $"Seed {seed}");
                Assert.That(basket.Berries, Is.EqualTo(got));
            }
            TestContext.WriteLine($"{sparks} tags just after a berry, {shrinking} with the berry still there");
            Assert.That((sparks, shrinking), Is.GreaterThanOrEqualTo((3, 2)));

            yield return Run(61, false, -1);
            yield return Until(() => game.Pickups.Sparks > 0);
            game.Pause();
            yield return null;
            var held = game.Pickups.Sparks;
            for (var i = 0; i < 60; i++) yield return null;
            Assert.That(game.Pickups.Sparks, Is.EqualTo(held).And.GreaterThan(0));
            game.Primary();
            yield return Until(() => game.Stage == Stage.Running);
            var clock = game.Session.Time;
            yield return Until(() => game.Pickups.Sparks == 0);
            TestContext.WriteLine($"Done {game.Session.Time - clock:F2} s after the pause");
        }

        [UnityTest]
        public IEnumerator Both_counts_are_right_after_a_restart()
        {
            yield return Run(61, true, 12, 13);
            Assert.That(Up("tag"), Is.False, "No best yet");
            Assert.That(Up("berryTag"), Is.True);
            Assert.That(Root.Q("berryTag").resolvedStyle.top, Is.EqualTo(51.36f).Within(0.5f), "Under the board");
            // iOS can end an app that is paused and gone from the screen without a word, so a pause saves already.
            yield return Until(() => game.Session.Basket.Berries > 5);
            Assert.That(Best.Berries, Is.Zero);
            game.Pause();
            var held = game.Session.Basket.Berries;
            Assert.That(Best.Berries, Is.EqualTo(held), "Saved by the pause");
            game.Primary();
            var seen = new HashSet<string>(Enumerable.Range(0, held + 1).Select(n => $"{n}"));
            var hop = 1f;
            while (game.Stage != Stage.Caught)
            {
                yield return null;
                Assert.That(Words("berries"), Is.EqualTo($"{game.Session.Basket.Berries}"));
                seen.Add(Words("berries"));
                hop = Mathf.Max(hop, Root.Q("berryIcon").resolvedStyle.scale.value.x);
            }
            yield return Until(() => game.ResultShown);
            var (meters, berries) = (game.Session.Meters, game.Session.Basket.Berries);
            Assert.That(held, Is.InRange(1, berries));
            Assert.That(hop, Is.GreaterThan(1.05f), "The berry on the sign hops with each one");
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
            // The ball near, far and alone, the dewdrop near and far, the strip of water and a drop of it.
            Assert.That((game.Pickups.Yarns, game.Pickups.Dewdrops, game.Pickups.Water, game.Pickups.DropPlaces.all.Count()), Is.EqualTo((3, 2, 1, 1)));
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

        /// <summary>
        /// The other checks read what should be drawn. This one looks at the picture, with and without it: the red
        /// of a berry and the dark spot under it, the jar with its light, and the fireflies around him.
        /// </summary>
        [UnityTest]
        public IEnumerator The_camera_sees_all_of_it()
        {
            yield return Run(JarSeed, false, -1);
            var lens = game.Chase.Lens;
            var target = new RenderTexture(720, 1564, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            var picture = new Texture2D(720, 1564, TextureFormat.RGBA32, false);
            lens.targetTexture = target;
            lens.enabled = false;
            Color32[] with = null, without = null;
            var jars = game.Session.Basket.Pickups.Powerups;
            double Away() => jars[0].Distance - game.Session.Sim.Distance(game.Session.Ahead);

            yield return Until(() => jars.Count > 0 && Away() < 9);
            yield return Both();
            var jar = game.Pickups.JarPlaces.Single(p => p.z < 12);
            Assert.That(jar.x, Is.EqualTo(jars[0].Lane * 2).Within(0.001));
            Assert.That(jar.y, Is.EqualTo(jars[0].Height).Within(0.051));
            Assert.That(jar.z, Is.EqualTo(Away()).Within(0.01));
            Assert.That(Change(jar, 14), Is.GreaterThan(40), "The jar");
            TestContext.WriteLine($"The jar changes {Change(jar, 14):F0}");
            Assert.That(Light(with, jar + new Vector4(0, 0, 0.4f), 60) - Light(without, jar + new Vector4(0, 0, 0.4f), 60), Is.GreaterThan(5), "Its light");
            // The jar and its light may lie over those behind it.
            var near = game.Pickups.Places.Where(p => p.z is > 3 and < 20 && !(Mathf.Abs(p.x - jar.x) < 1 && p.z > jar.z - 2)).ToArray();
            Assert.That(near.Length, Is.GreaterThan(3));
            var reds = new List<float>();
            foreach (var berry in near)
            {
                // Its seeds are yellow, so a few points around the middle.
                var (x, y) = On(berry);
                var red = 0f;
                for (var j = -3; j <= 3; j++)
                    for (var i = -3; i <= 3; i++) red += (with[(y + j) * 720 + x + i].r - with[(y + j) * 720 + x + i].g) / 49f;
                reds.Add(red);
                TestContext.WriteLine($"{berry}: red {red:F0}, changes {Change(berry, 3):F0}");
                // Behind the leaves of a branch nothing changes at all.
                if (Change(berry, 3) > 5) Assert.That(red, Is.GreaterThan(20), $"A red berry at {berry}");
            }
            Assert.That(reds.Count(red => red > 60), Is.GreaterThan(3));
            yield return Until(() => game.Session.Basket.SwarmLeft(game.Session.Sim.PlayTime()) is > 0 and < 6.5);
            yield return Both();
            var spots = game.Pickups.Places.Where(p => p.y < 0.8f && p.z is > 3 and < 20)
                .Select(p => On(new Vector3(p.x, 0.01f, p.z))).Select(p => (a: with[p.y * 720 + p.x], b: without[p.y * 720 + p.x]))
                // Darker but of the same color. A berry in front of the place would turn it red.
                .Where(c => Mathf.Abs(c.a.g / (float)c.a.r - c.b.g / (float)c.b.r) < 0.08f).Select(c => c.a.r - c.b.r).Append(0).ToArray();
            Assert.That(spots.Min(), Is.LessThan(-8), "The dark spot under one");
            var chest = game.Ottie.transform.position + new Vector3(0, 0.7f, 0);
            var at = On(chest);
            var bright = 0;
            for (var y = at.y - 180; y < at.y + 180; y++)
                for (var x = Mathf.Max(0, at.x - 180); x < Mathf.Min(720, at.x + 180); x++)
                    if (with[y * 720 + x].g - without[y * 720 + x].g > 110) bright++;
            TestContext.WriteLine($"{near.Length} berries, {reds.Count(red => red > 60)} red, darkest spot {spots.Min()}, {bright} bright points around him");
            Assert.That(bright, Is.GreaterThan(150), "The fireflies");
            lens.targetTexture = null;
            target.Release();

            // The same moment twice, the second time with nothing of the pickups in it.
            IEnumerator Both()
            {
                game.Pause();
                yield return null;
                yield return null;
                with = Look();
                game.Pickups.enabled = false;
                yield return null;
                without = Look();
                game.Pickups.enabled = true;
                game.Primary();
            }

            Color32[] Look()
            {
                lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 720, 1564), 0, 0);
                RenderTexture.active = null;
                return picture.GetPixels32();
            }

            (int x, int y) On(Vector3 place)
            {
                var seen = lens.WorldToViewportPoint(place);
                return ((int)(seen.x * 720), (int)(seen.y * 1564));
            }

            float Light(Color32[] all, Vector4 place, int around)
            {
                var (x, y) = On(place);
                var sum = 0f;
                for (var j = -around; j <= around; j++)
                    for (var i = -around; i <= around; i++)
                    {
                        var c = all[(y + j) * 720 + Mathf.Clamp(x + i, 0, 719)];
                        sum += (c.r + c.g + c.b) / 3f;
                    }
                return sum / (2 * around + 1) / (2 * around + 1);
            }

            float Change(Vector4 place, int around)
            {
                var (x, y) = On(place);
                var sum = 0f;
                for (var j = -around; j <= around; j++)
                    for (var i = -around; i <= around; i++)
                    {
                        var (a, b) = (with[(y + j) * 720 + x + i], without[(y + j) * 720 + x + i]);
                        sum += Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b);
                    }
                return sum / (2 * around + 1) / (2 * around + 1);
            }
        }

        /// <summary>
        /// Berries lie in front of what he has to answer, so they may not hide it. Six whole runs, from the start to
        /// a good way past the last step, where rows are closest and he is fastest. Everything in the next row is drawn
        /// with and without what there is to collect, 1.5 and 1 second before he gets there. Of a big log only the near
        /// end counts, the ramp or half a meter at the blunt one, because berries belong on the top.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Berries_do_not_hide_an_obstacle()
        {
            const double Steep = 1000, Last = 5000, End = 6000;
            const float Blunt = 0.5f;
            var views = new List<(float share, string kind, int part, string where)>();
            // The better view of each. A berry that a firefly brings can pass in front of one for a moment.
            var better = new Dictionary<string, float>();
            var small = 0;
            foreach (var seed in new[] { 1, 2, 3, 4, 77, JarSeed })
            {
                yield return Launch(30);
                game.FixedSeed = seed;
                game.Retry();
                game.Autopilot(false, -1);
                var lens = game.Chase.Lens;
                var target = new RenderTexture(302, 656, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
                var picture = new Texture2D(302, 656, TextureFormat.RGBA32, false);
                lens.targetTexture = target;
                lens.enabled = false;
                var course = game.Session.Sim.Course;
                // In the order they come. Two rows can be closer than half a second, and then the views of both mix.
                var moments = new List<(double at, int row, double ahead)>();
                for (var row = 0; course[row].Distance < End; row++)
                    foreach (var ahead in new[] { 1.5, 1.0 })
                        if (course.Pace.Seconds(course[row].Distance) - ahead is var at && at > 0) moments.Add((at, row, ahead));
                moments.Sort();
                foreach (var (at, row, ahead) in moments)
                {
                    yield return Until(() => game.Session.Sim.TrailClock(game.Session.Ahead) >= at);
                    Assert.That(game.Stage, Is.EqualTo(Stage.Running));
                    // Only what stands in this row, against black.
                    game.enabled = false;
                    var away = new[] { game.Scenery.gameObject, game.Ottie.gameObject, game.Luna.gameObject }
                        .Concat(game.Hazards.Logs.Select(log => log.gameObject)).Concat(game.Hazards.Active.Select(a => a.view.gameObject))
                        .Where(thing => thing.activeSelf).ToArray();
                    foreach (var thing in away) thing.SetActive(false);
                    var (flags, color) = (lens.clearFlags, lens.backgroundColor);
                    (lens.clearFlags, lens.backgroundColor) = (CameraClearFlags.SolidColor, Color.black);
                    foreach (var (_, _, view) in game.Hazards.Active.Where(a => a.row == row).ToArray())
                    {
                        view.gameObject.SetActive(true);
                        yield return Compare(view.Kind.ToString(), view.Lane);
                        view.gameObject.SetActive(false);
                    }
                    foreach (var log in game.Hazards.Logs.Where(l => l.Log.Row == row).ToArray())
                    {
                        log.gameObject.SetActive(true);
                        var end = log.Shapes[0].GetComponent<Renderer>();
                        var rest = log.GetComponentsInChildren<Renderer>().Where(r => r.enabled && r != end).ToArray();
                        foreach (var part in rest) part.enabled = false;
                        MaterialPropertyBlock whole = new MaterialPropertyBlock(), near = new MaterialPropertyBlock();
                        end.GetPropertyBlock(whole);
                        near.SetFloat("_Length", log.Log.Ramp ? (float)game.Settings.Move.BigLog.Ramp : Blunt);
                        end.SetPropertyBlock(near);
                        yield return Compare(log.Log.Ramp ? "Ramp" : "Blunt end", log.Log.Lane);
                        end.SetPropertyBlock(whole);
                        foreach (var part in rest) part.enabled = true;
                        log.gameObject.SetActive(false);
                    }
                    (lens.clearFlags, lens.backgroundColor) = (flags, color);
                    foreach (var thing in away) thing.SetActive(true);
                    game.enabled = true;

                    IEnumerator Compare(string kind, int lane)
                    {
                        game.Pickups.enabled = false;
                        yield return null;
                        var alone = Look();
                        game.Pickups.enabled = true;
                        yield return null;
                        var with = Look();
                        int body = 0, clear = 0;
                        for (var i = 0; i < alone.Length; i++)
                        {
                            var (a, b) = (alone[i], with[i]);
                            if (a.r + a.g + a.b < 12) continue;
                            body++;
                            if (Mathf.Max(Mathf.Abs(a.r - b.r), Mathf.Abs(a.g - b.g), Mathf.Abs(a.b - b.b)) <= 16) clear++;
                        }
                        // Outside the picture, or nearly.
                        if (body < 40) { small++; yield break; }
                        var meters = course[row].Distance;
                        var name = $"{kind} on seed {seed} at {meters:F0} m, lane {lane}";
                        better[name] = Mathf.Max(better.TryGetValue(name, out var had) ? had : 0, clear / (float)body);
                        views.Add((clear / (float)body, kind, meters < Steep ? 0 : meters < Last ? 1 : 2,
                            $"{name}, {ahead} s ahead, {at:F1} s into the run"));
                    }
                }
                lens.targetTexture = null;
                target.Release();
                Object.Destroy(target);
                Object.Destroy(picture);

                Color32[] Look()
                {
                    lens.Render();
                    RenderTexture.active = target;
                    picture.ReadPixels(new Rect(0, 0, 302, 656), 0, 0);
                    RenderTexture.active = null;
                    return picture.GetPixels32();
                }
            }
            TestContext.WriteLine($"{views.Count} views of {better.Count} obstacles, {small} more hardly in the picture");
            var parts = new[] { "Up to 1,000 m", "1,000 to 5,000 m", "From 5,000 m on" };
            foreach (var part in views.GroupBy(v => v.part).OrderBy(g => g.Key)) Tell(parts[part.Key], part.ToList());
            foreach (var kind in views.GroupBy(v => v.kind).OrderBy(g => g.Key)) Tell(kind.Key, kind.ToList());
            foreach (var kind in views.Where(v => v.part == 2).GroupBy(v => v.kind).OrderBy(g => g.Key)) Tell(kind.Key + " from 5,000 m on", kind.ToList());
            views.Sort((a, b) => a.share.CompareTo(b.share));
            foreach (var (share, _, _, where) in views.Take(12)) TestContext.WriteLine($"{share:P0} {where}");
            TestContext.WriteLine($"In the better of its two views {better.Values.Count(b => b < 0.75f)} obstacles show less than three quarters, {better.Values.Count(b => b < 0.8f)} less than four fifths. "
                + string.Join("; ", better.OrderBy(b => b.Value).Take(6).Select(b => $"{b.Value:P0} {b.Key}")));
            Assert.That(views.Count(v => v.share < 1), Is.GreaterThan(50), "Some do have berries in front");
            Assert.That(views.Select(v => v.kind).Distinct(), Is.SupersetOf(new[] { "Trunk", "Log", "Branch", "Boulder", "Ramp", "Blunt end" }));
            Assert.That(views.Count(v => v.part == 2), Is.GreaterThan(1000), "At top speed");
            // A berry may pass in front for a moment, so the better view of each counts most. Measured on rules 14 with
            // the slides, their water and the ball of yarn, in the same order: 73%, 2, 61, 1 and 49%. Rules 13 had more
            // fireflies, and there it was 56%, 6, 99, 3 and 33%.
            var least = better.OrderBy(b => b.Value).First();
            Assert.That(least.Value, Is.GreaterThan(0.65f), $"The better view of {least.Key}");
            Assert.That(better.Values.Count(b => b < 0.75f), Is.LessThanOrEqualTo(5), "Obstacles that never show three quarters");
            Assert.That(views.Count(v => v.share < 0.75f), Is.LessThanOrEqualTo(80), "Views with less than three quarters");
            Assert.That(views.Count(v => v.share < 0.5f), Is.LessThanOrEqualTo(3), "Views with less than half");
            Assert.That(views[0].share, Is.GreaterThanOrEqualTo(0.4f), views[0].where);

            static void Tell(string what, List<(float share, string kind, int part, string where)> some) =>
                TestContext.WriteLine($"{what}: {some.Count} views, {some.Count(v => v.share > 0.9f) / (float)some.Count:P0} show nine tenths, "
                    + $"{some.Count(v => v.share < 0.75f)} less than three quarters, the least {some.Min(v => v.share):P0}");
        }

        /// <summary>Memory that is used once and thrown away has to be cleaned up some day, which costs a frame.</summary>
        [UnityTest]
        public IEnumerator Berries_leave_hardly_any_garbage()
        {
            yield return Launch();
            var each = new List<double>();
            foreach (var rules in new[] { 12, 13 })
            {
                game.RunOn(new Trail(JarSeed, new Challenge { Rules = rules }));
                game.Autopilot(false, -1);
                yield return Until(() => game.Session.Time > 20);
                using var memory = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Memory, "GC Allocated In Frame");
                var (sum, frames) = (0L, 0);
                for (; game.Session.Time < 50; frames++)
                {
                    yield return null;
                    sum += memory.LastValue;
                }
                each.Add(sum / (double)frames);
            }
            TestContext.WriteLine($"{each[0]:F0} bytes a frame without berries, {each[1]:F0} with them");
            Assert.That(each[1] - each[0], Is.LessThan(200));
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
