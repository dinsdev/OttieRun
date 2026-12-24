using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>The Blender grove in the game. Its joins, its ground and how clearly it shows the obstacles.</summary>
    public class GroveTests
    {
        // The shapes of screen the game can meet, from an iPhone SE to an iPhone 17 Pro.
        static readonly (string name, int wide, int tall)[] Screens = { ("9:16", 360, 640), ("iPhone 17 Pro", 302, 656) };
        static readonly Hazard[] Kinds = { Hazard.Trunk, Hazard.Log, Hazard.Branch, Hazard.Boulder };
        RunGame game;

        IEnumerator Open()
        {
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        /// <summary>Leave nothing running. The touch tests that follow start with their own devices.</summary>
        [UnityTearDown]
        public IEnumerator End()
        {
            foreach (var root in SceneManager.GetActiveScene().GetRootGameObjects())
                if (root.GetComponentInChildren<RunGame>() != null) UnityEngine.Object.Destroy(root);
            yield return null;
        }

        /// <summary>One row with one obstacle, far enough along to be placed in any tile.</summary>
        static Course One(double at, Hazard kind, int lane, Pace pace = null, double length = 16) => new Course(100000, new Row(at,
            lane < 0 ? kind : Hazard.None, lane == 0 ? kind : Hazard.None, lane > 0 ? kind : Hazard.None)
            { Length = kind == Hazard.Ramp || kind == Hazard.Wall ? length : 0 })
        { Pace = pace ?? Pace.Steady };

        [UnityTest]
        public IEnumerator Every_pair_of_tiles_was_lit_side_by_side()
        {
            yield return Open();
            var map = game.Scenery.Map;
            Assert.That(map.tiles.Select(t => t.Replace(" ", "")), Is.EqualTo(Enum.GetNames(typeof(Scenery))));
            var lit = new HashSet<string>(map.joins.Select(j => j.Replace(" ", "")));
            var met = new HashSet<string>();
            for (uint seed = 0; seed < 500; seed++)
            {
                var plan = new SceneryPlan(seed);
                for (var i = -12; i < 60; i++) met.Add($"{plan[i]}>{plan[i + 1]}");
            }
            Assert.That(met.Except(lit), Is.Empty);
            Assert.That(lit.Except(met), Is.Empty, "Lit but never used");
        }

        [UnityTest]
        public IEnumerator Nothing_behind_the_ground_shows_through()
        {
            yield return Open();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            game.Hazards.gameObject.SetActive(false);
            var lens = game.Chase.Lens;
            lens.clearFlags = CameraClearFlags.SolidColor;
            lens.backgroundColor = Color.magenta;
            int pictures = 0, holes = 0;
            foreach (var (_, wide, tall) in Screens)
            {
                using var eye = new Eye(lens, wide * 2, tall * 2);
                foreach (uint seed in new uint[] { 1, 2, 3 })
                {
                    game.Scenery.Begin(new SceneryPlan(seed));
                    // A step that meets each join at many distances from the camera.
                    for (var distance = 0.0; distance < 220; distance += 1.37)
                    {
                        game.Chase.Follow((pictures % 3 - 1) * 2, 0, 10);
                        game.Scenery.Show(distance, lens.transform.position.z, false);
                        var seen = eye.Look();
                        pictures++;
                        var before = holes;
                        // Everything under the horizon, which sits above the middle of the picture.
                        for (var i = 0; i < seen.Length / 2; i++)
                            if (seen[i].r > 240 && seen[i].g < 16 && seen[i].b > 240) holes++;
                        if (holes > before) TestContext.WriteLine($"{holes - before} at {distance:F2} m on seed {seed}, {wide}x{tall}");
                        if (holes > before && before == 0 && Environment.GetEnvironmentVariable("OTTIE_OUT") is string folder) eye.Save(Path.Combine(folder, "hole.png"));
                    }
                }
            }
            TestContext.WriteLine($"{pictures} pictures, {holes} empty pixels");
            Assert.That(holes, Is.Zero);
        }

        [UnityTest]
        public IEnumerator Obstacles_look_as_big_as_the_rules_say()
        {
            yield return Open();
            foreach (var kind in Kinds)
            {
                game.Hazards.Begin(game.Settings, One(4, kind, 0));
                game.Hazards.Show(0.5, 0, 0, 0, 0, 1);
                var size = game.Settings.Move.Size(kind);
                foreach (var away in new[] { 5f, 50f, 90f })
                {
                    var view = game.Hazards.Active.Single().view;
                    view.Show(away);
                    var box = view.GetComponentInChildren<MeshFilter>().sharedMesh.bounds;
                    TestContext.WriteLine($"{kind} at {away} m is {box.size.x:F2} x {box.size.y:F2} x {box.size.z:F2} m, rules {size.Width:F2} x {size.Height:F2} x {size.Depth:F2}");
                    Assert.That(box.size.x, Is.EqualTo((float)size.Width).Within(0.10f), $"{kind} width at {away} m");
                    Assert.That(box.max.y, Is.EqualTo((float)size.Height).Within(0.08f), $"{kind} height at {away} m");
                    Assert.That(Mathf.Abs(box.center.x), Is.LessThan(0.06f), $"{kind} center at {away} m");
                }
            }
        }

        /// <summary>
        /// The checker lets a row stand close behind logs and side trunks, because they do not hide it. This
        /// looks. At top speed, 1.5 seconds before every kind of row, each obstacle shows past the closest row
        /// that may stand before it. Someone still in the lane of a trunk then sees less, but has to be out of
        /// it when he gets there. So it looks again at that moment, which leaves him more than a second.
        /// </summary>
        [UnityTest, Timeout(300000)]
        public IEnumerator Every_row_shows_past_the_one_before()
        {
            yield return Open();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            game.Luna.gameObject.SetActive(false);
            game.Scenery.gameObject.SetActive(false);
            var lens = game.Chase.Lens;
            (lens.clearFlags, lens.backgroundColor) = (CameraClearFlags.SolidColor, Color.black);
            // Every two rows that follow each other, as close as they come.
            var pairs = new Dictionary<string, (Row before, Row next, Row[] logs)>();
            for (uint seed = 1; seed <= 60; seed++)
            {
                var trail = new Trail(seed, Drawn.FlatOut);
                for (var i = 1; i < 250; i++)
                {
                    Row a = trail[i - 1], b = trail[i];
                    // A big log can begin a few rows before and still be there. What lies beyond the next row hides nothing.
                    var logs = Enumerable.Range(Math.Max(0, i - 8), Math.Min(i, 8)).Select(k => trail[k])
                        .Where(r => r.Length > 0 && r.Distance + r.Length > b.Distance - 25).Select(r => new Row(r.Distance, r.Left, r.Center, r.Right)
                            { Length = Math.Min(r.Length, b.Distance - r.Distance) }).ToArray();
                    if (a.Length > 0) a = new Row(a.Distance, a.Left, a.Center, a.Right) { Length = Math.Min(a.Length, b.Distance - a.Distance) };
                    var name = string.Concat(logs.Where(r => r.Distance < a.Distance).Select(r => $"{r.Left} {r.Center} {r.Right}, "))
                        + $"{a.Left} {a.Center} {a.Right}, then {b.Left} {b.Center} {b.Right}";
                    if (!pairs.TryGetValue(name, out var had) || b.Distance - a.Distance < had.next.Distance - had.before.Distance)
                        pairs[name] = (a, b, logs.Where(r => r.Distance < a.Distance).ToArray());
                }
            }
            using var eye = new Eye(lens, 302, 656);
            var pace = Drawn.FlatOut.Pace();
            List<(float share, string where)> early = new List<(float, string)>(), late = new List<(float, string)>();
            var least = 9.0;
            foreach (var (name, (before, next, logs)) in pairs)
            {
                var contact = pace.Seconds(next.Distance) - pace.Seconds(before.Distance);
                var trunk = Enumerable.Range(-1, 3).Any(l => before[l] == Hazard.Trunk);
                Look(before, next, Reach.Sight, name, early, false, logs);
                if (trunk && contact < Reach.Sight)
                {
                    least = Math.Min(least, contact);
                    Look(before, next, contact, name, late, false, logs);
                }
                yield return null;
            }
            foreach (var seen in new[] { early, late })
            {
                seen.Sort((a, b) => a.share.CompareTo(b.share));
                TestContext.WriteLine($"{pairs.Count} pairs of rows, {seen.Count} views, {seen.Count(s => s.share > 0.99f) / (float)seen.Count:P0} of them all clear. "
                    + $"The worst shows {seen[0].share:P0}. {seen[0].where}");
                Assert.That(seen[0].share, Is.GreaterThan(0.95f), seen[0].where);
            }
            TestContext.WriteLine($"Whoever leaves a trunk's lane at the last moment still sees the next row {least:F2} s ahead");
            Assert.That(pairs.Count, Is.GreaterThan(200));
            Assert.That(late.Count, Is.GreaterThan(200));
            Assert.That(least, Is.GreaterThan(1.1));

            // It has to be able to tell. A log right behind a center trunk can not be seen.
            var hidden = new List<(float share, string where)>();
            Look(new Row(100, Hazard.None, Hazard.Trunk, Hazard.None), new Row(102, Hazard.None, Hazard.Log, Hazard.None), 1.5, "hidden", hidden, true);
            Assert.That(hidden.Min(h => h.share), Is.LessThan(0.5f));

            // The part of each obstacle that shows this many seconds ahead, from every lane that a trunk does not fill.
            void Look(Row before, Row next, double ahead, string name, List<(float, string)> seen, bool all = false, params Row[] logs)
            {
                var here = pace.Meters(pace.Seconds(next.Distance) - ahead);
                foreach (var from in new[] { -1, 0, 1 })
                {
                    if (before[from] == Hazard.Trunk && !all) continue;
                    var front_ = new Course(100000, logs.Append(before).ToArray()) { Pace = pace };
                    game.Chase.Follow(from * 2, (float)front_.Ground(game.Settings.Move, from, here), 10);
                    var front = See(front_);
                    for (var lane = -1; lane <= 1; lane++)
                    {
                        if (next[lane] == Hazard.None || next[lane] == Hazard.Along) continue;
                        var alone = See(One(next.Distance, next[lane], lane, pace, 4));
                        int body = 0, clear = 0;
                        for (var i = 0; i < alone.Length; i++)
                        {
                            if (!Lit(alone[i])) continue;
                            body++;
                            if (!Lit(front[i])) clear++;
                        }
                        if (body >= 40) seen.Add((clear / (float)body, $"{name}, {ahead:F2} s ahead, lane {lane} from lane {from}"));
                    }

                    Color32[] See(Course course)
                    {
                        game.Hazards.Begin(game.Settings, course);
                        game.Hazards.Show(pace.Seconds(here), here, from * 2, from * 2, game.Chase.X, 1);
                        return eye.Look();
                    }
                }
            }

            static bool Lit(Color32 c) => c.r + c.g + c.b >= 12;
        }

        /// <summary>
        /// Supports PRD check E, which still needs a person's eye. In every tile, in the open and under the
        /// roots, each obstacle is drawn with and without the forest. The share that changes the picture is
        /// not hidden by foliage. The step in color across its left and right outline shows that it does not
        /// melt into what is around it.
        /// </summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator Every_obstacle_stands_out_in_every_tile()
        {
            yield return Open();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            var lens = game.Chase.Lens;
            // 1.5 and 2.5 seconds before contact.
            var distances = new[] { 12, 20 };
            var worst = new Dictionary<Hazard, (float share, float contrast, string where)>();
            var edges = new Dictionary<Hazard, (float step, string where)>();
            var pictures = 0;
            foreach (var (screen, wide, tall) in Screens)
            {
                using var eye = new Eye(lens, wide, tall);
                foreach (var tile in Enum.GetValues(typeof(Scenery)).Cast<Scenery>())
                {
                    // Any trail that has this tile a little way in.
                    var (plan, index) = Find(tile);
                    game.Scenery.Begin(plan);
                    foreach (var into in new[] { 3, 8, 13 })
                    foreach (var ahead in distances)
                    foreach (var from in new[] { -1, 0, 1 })
                    {
                        var at = index * 16.0 + into;
                        game.Chase.Follow(from * 2, 0, 10);
                        game.Scenery.Show(at - ahead, lens.transform.position.z, false);
                        game.Hazards.gameObject.SetActive(false);
                        game.Scenery.gameObject.SetActive(true);
                        var empty = eye.Look();
                        foreach (var kind in Kinds)
                        for (var lane = -1; lane <= 1; lane++)
                        {
                            game.Hazards.gameObject.SetActive(true);
                            game.Hazards.Begin(game.Settings, One(at, kind, lane));
                            game.Hazards.Show((at - ahead) / 8, at - ahead, from * 2, from * 2, game.Chase.X, 1);
                            // The dust beside a boulder is thin on purpose and not part of what has to stand out.
                            foreach (var dust in game.Hazards.GetComponentsInChildren<Renderer>().Where(r => r.name == "Dust")) dust.enabled = false;
                            var full = eye.Look();
                            // The obstacle alone, against black.
                            game.Scenery.gameObject.SetActive(false);
                            (lens.clearFlags, lens.backgroundColor) = (CameraClearFlags.SolidColor, Color.black);
                            var alone = eye.Look();
                            game.Scenery.gameObject.SetActive(true);
                            lens.clearFlags = CameraClearFlags.Skybox;
                            pictures += 2;
                            int body = 0, clear = 0;
                            float contrast = 0;
                            for (var i = 0; i < full.Length; i++)
                            {
                                if (alone[i].r + alone[i].g + alone[i].b < 12) continue;
                                body++;
                                var off = Mathf.Max(Mathf.Abs(full[i].r - empty[i].r), Mathf.Abs(full[i].g - empty[i].g), Mathf.Abs(full[i].b - empty[i].b));
                                contrast += off;
                                if (off > 16) clear++;
                            }
                            // Lanes can lie outside a narrow picture. What is in the frame has to be clear.
                            if (body < 40) continue;
                            var share = clear / (float)body;
                            var step = Outline(full, alone, wide, tall);
                            if (!edges.TryGetValue(kind, out var soft) || step < soft.step)
                                edges[kind] = (step, $"{tile} {into} m in, {ahead} m ahead, lane {lane} from lane {from}, {screen}");
                            if (!worst.TryGetValue(kind, out var least) || share < least.share)
                                worst[kind] = (share, contrast / body, $"{tile} {into} m in, {ahead} m ahead, lane {lane} from lane {from}, {screen}");
                        }
                    }
                    yield return null;
                }
            }
            foreach (var kind in Kinds)
                TestContext.WriteLine($"{kind}: at worst {worst[kind].share:P0} of it stands out, by {worst[kind].contrast:F0} of 255 on average. {worst[kind].where}");
            foreach (var kind in Kinds)
                TestContext.WriteLine($"{kind}: the faintest outline steps by {edges[kind].step:F0} of 255. {edges[kind].where}");
            TestContext.WriteLine($"{pictures} pictures");
            foreach (var kind in Kinds)
            {
                Assert.That(worst[kind].share, Is.GreaterThan(0.75f), $"{kind}, {worst[kind].where}");
                Assert.That(edges[kind].step, Is.GreaterThan(20), $"{kind}, {edges[kind].where}");
            }
        }

        /// <summary>Mean difference between three pixels inside and three outside, at both ends of every row.</summary>
        static float Outline(Color32[] full, Color32[] alone, int wide, int tall)
        {
            float sum = 0;
            var ends = 0;
            for (var y = 0; y < tall; y++)
            {
                bool Body(int x) => alone[y * wide + x].r + alone[y * wide + x].g + alone[y * wide + x].b >= 12;
                int left = 0, right = wide - 1;
                while (left < wide && !Body(left)) left++;
                while (right > left && !Body(right)) right--;
                if (right - left < 6) continue;
                if (left >= 4) Add(left, 1);
                if (right < wide - 4) Add(right, -1);

                void Add(int x, int inward)
                {
                    Vector3 inside = default, outside = default;
                    for (var i = 1; i <= 3; i++)
                    {
                        inside += Tone(full[y * wide + x + i * inward]);
                        outside += Tone(full[y * wide + x - i * inward]);
                    }
                    var off = (inside - outside) / 3;
                    sum += Mathf.Max(Mathf.Abs(off.x), Mathf.Abs(off.y), Mathf.Abs(off.z));
                    ends++;
                }
            }
            return ends == 0 ? 255 : sum / ends;

            static Vector3 Tone(Color32 c) => new Vector3(c.r, c.g, c.b);
        }

        static (SceneryPlan plan, int index) Find(Scenery tile)
        {
            for (uint seed = 1; ; seed++)
            {
                var plan = new SceneryPlan(seed);
                for (var i = 2; i < 30; i++) if (plan[i] == tile) return (plan, i);
            }
        }

        /// <summary>Takes pictures through the chase camera and puts it back afterward.</summary>
        sealed class Eye : IDisposable
        {
            readonly Camera lens;
            readonly RenderTexture target;
            readonly Texture2D picture;

            public Eye(Camera lens, int wide, int tall)
            {
                this.lens = lens;
                target = new RenderTexture(wide, tall, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
                picture = new Texture2D(wide, tall, TextureFormat.RGBA32, false);
                lens.targetTexture = target;
                lens.enabled = false;
                lens.Render();
            }

            public Color32[] Look()
            {
                lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                RenderTexture.active = null;
                return picture.GetPixels32();
            }

            public void Save(string path) => File.WriteAllBytes(path, picture.EncodeToPNG());

            public void Dispose()
            {
                lens.targetTexture = null;
                lens.enabled = true;
                target.Release();
                UnityEngine.Object.Destroy(target);
                UnityEngine.Object.Destroy(picture);
            }
        }
    }
}
