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
                    // From the trail, and from the top of a big log.
                    foreach (var floor in new[] { 0, (float)game.Settings.Move.BigLog.Height })
                    {
                        game.Chase.Follow((pictures / 2 % 3 - 1) * 2, floor, 10);
                        game.Scenery.Show(distance, lens.transform.position.z, false);
                        var seen = eye.Look();
                        pictures++;
                        var before = holes;
                        // Everything under the horizon, which sits above the middle of the picture.
                        for (var i = 0; i < seen.Length / 2; i++)
                            if (seen[i].r > 240 && seen[i].g < 16 && seen[i].b > 240) holes++;
                        if (holes > before) TestContext.WriteLine($"{holes - before} at {distance:F2} m on seed {seed}, {wide}x{tall}, floor {floor}");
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
        /// looks. At top speed and on the way there, 1.5 seconds before every kind of row, each obstacle shows past the closest row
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
            var pairs = new Dictionary<string, (Row before, Row next, Row[] logs, Pace pace)>();
            // From the start of five steps, where the patterns, the speed and the gaps are their own.
            var steps = new[] { 500, 1000, 2000, 3500, new Challenge().LastAt };
            var counts = new int[steps.Length];
            // Some patterns stop on the way to the first step, so what only comes there is added at its own speed.
            var flat = new HashSet<string>();
            for (uint run = 0; run < 60 * (steps.Length + 1); run++)
            {
                var part = (int)run / 60;
                var climb = part == steps.Length;
                var trail = new Trail(run % 60 + 1, climb ? new Challenge() : new Challenge { Ahead = steps[part] });
                // The first one is short, so that the steps after it do not count for it.
                for (var i = 1; trail[i].Distance < (climb ? 1100 : part == 0 ? 800 : 2500); i++)
                {
                    Row a = trail[i - 1], b = trail[i];
                    // A big log can begin a few rows before and still be there. What lies beyond the next row hides nothing.
                    var logs = Enumerable.Range(Math.Max(0, i - 8), Math.Min(i, 8)).Select(k => trail[k])
                        .Where(r => r.Length > 0 && r.Distance + r.Length > b.Distance - 25).Select(r => new Row(r.Distance, r.Left, r.Center, r.Right)
                            { Length = Math.Min(r.Length, b.Distance - r.Distance) }).ToArray();
                    if (a.Length > 0) a = new Row(a.Distance, a.Left, a.Center, a.Right) { Length = Math.Min(a.Length, b.Distance - a.Distance) };
                    var name = string.Concat(logs.Where(r => r.Distance < a.Distance).Select(r => $"{r.Left} {r.Center} {r.Right}, "))
                        + $"{a.Left} {a.Center} {a.Right}, then {b.Left} {b.Center} {b.Right}";
                    double Apart(Row x, Row y) => trail.Pace.Seconds(y.Distance) - trail.Pace.Seconds(x.Distance);
                    if (climb && flat.Contains(name)) continue;
                    if (!climb) flat.Add(name);
                    name += climb ? ", on the way" : $", from {steps[part]} m";
                    if (!pairs.ContainsKey(name) && !climb) counts[part]++;
                    if (!pairs.TryGetValue(name, out var had) || Apart(a, b) < Apart(had.before, had.next))
                        pairs[name] = (a, b, logs.Where(r => r.Distance < a.Distance).ToArray(), trail.Pace);
                }
            }
            TestContext.WriteLine(string.Join(", ", counts.Select((c, i) => $"{c} from {steps[i]} m")));
            Assert.That(counts.Min(), Is.GreaterThan(200), "Every step has its own");
            using var eye = new Eye(lens, 302, 656);
            Pace pace = null;
            List<(float share, string where)> early = new List<(float, string)>(), late = new List<(float, string)>();
            var least = 9.0;
            foreach (var (name, (before, next, logs, own)) in pairs)
            {
                pace = own;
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

            // Every pattern has to be among them, also the ones that stop before top speed.
            foreach (var pattern in Pattern.All.Where(p => p.Since >= 11 && p.Count > 1))
                Assert.That(pairs.Keys.Any(k => k.Contains($"{pattern[0].Left} {pattern[0].Center} {pattern[0].Right}, then {pattern[1].Left} {pattern[1].Center} {pattern[1].Right}")
                    || k.Contains($"{pattern[0].Right} {pattern[0].Center} {pattern[0].Left}, then {pattern[1].Right} {pattern[1].Center} {pattern[1].Left}")), $"{pattern} was drawn");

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
                    game.Chase.Follow(from * 2, (float)front_.LaneGround(game.Settings.Move, from, here), 10);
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
            // 1.5 and 2.5 seconds before contact at the start. At top speed 1.5 seconds are 20 m, and 26 m for a
            // boulder, which comes toward him. 33 m is 2.5 seconds.
            const int Far = 33;
            var distances = new[] { 12, 20, 26, Far };
            var worst = new Dictionary<(Hazard kind, bool far), (float share, float contrast, string where)>();
            var edges = new Dictionary<Hazard, (float step, string where)>();
            var pictures = 0;
            // The two ends of a big log are not obstacles of the same kind, so each counts by itself.
            var kinds = Kinds.Append(Hazard.Ramp).Append(Hazard.Wall).ToArray();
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
                        foreach (var kind in kinds)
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
                            if (!worst.TryGetValue((kind, ahead == Far), out var least) || share < least.share)
                                worst[(kind, ahead == Far)] = (share, contrast / body, $"{tile} {into} m in, {ahead} m ahead, lane {lane} from lane {from}, {screen}");
                        }
                    }
                    yield return null;
                }
            }
            foreach (var ((kind, _), (share, contrast, where)) in worst.OrderBy(w => w.Key.far))
                TestContext.WriteLine($"{kind}: at worst {share:P0} of it stands out, by {contrast:F0} of 255 on average. {where}");
            foreach (var kind in kinds)
                TestContext.WriteLine($"{kind}: the faintest outline steps by {edges[kind].step:F0} of 255. {edges[kind].where}");
            TestContext.WriteLine($"{pictures} pictures");
            foreach (var kind in kinds)
            {
                Assert.That(worst[(kind, false)].share, Is.GreaterThan(0.75f), $"{kind}, {worst[(kind, false)].where}");
                // Further away than he has to read it, in the haze.
                Assert.That(worst[(kind, true)].share, Is.GreaterThan(0.6f), $"{kind}, {worst[(kind, true)].where}");
                Assert.That(edges[kind].step, Is.GreaterThan(20), $"{kind}, {edges[kind].where}");
            }
        }

        /// <summary>
        /// One end is a way up and the other a wall, so a glance has to be enough. Both are drawn at the same place
        /// in every tile, and the pixels of the near end are compared. Whether he can tell them apart at speed is
        /// for a person to say.
        /// </summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator The_two_ends_of_a_big_log_look_different_in_every_tile()
        {
            yield return Open();
            game.Retry();
            game.enabled = false;
            game.Ottie.gameObject.SetActive(false);
            var lens = game.Chase.Lens;
            var least = new Dictionary<int, (float share, string where)>();
            var (_, wide, tall) = Screens[1];
            using var eye = new Eye(lens, wide * 2, tall * 2);
            foreach (var tile in Enum.GetValues(typeof(Scenery)).Cast<Scenery>())
            {
                var (plan, index) = Find(tile);
                game.Scenery.Begin(plan);
                // 1, 1.5, 2.5 and 4 seconds, at the end of the old climb and at top speed.
                foreach (var ahead in new[] { 11, 13, 16, 20, 27, 33, 44, 52 })
                foreach (var into in new[] { 3, 11 })
                for (var lane = -1; lane <= 1; lane++)
                {
                    var at = index * 16.0 + into;
                    game.Chase.Follow(0, 0, 10);
                    game.Scenery.Show(at - ahead, lens.transform.position.z, false);
                    game.Scenery.gameObject.SetActive(true);
                    game.Hazards.gameObject.SetActive(false);
                    var empty = eye.Look();
                    game.Hazards.gameObject.SetActive(true);
                    var (ramp, wall) = (See(Hazard.Ramp), See(Hazard.Wall));
                    int body = 0, off = 0;
                    for (var i = 0; i < ramp.Length; i++)
                    {
                        if (Off(ramp[i], empty[i]) <= 16 && Off(wall[i], empty[i]) <= 16) continue;
                        body++;
                        if (Off(ramp[i], wall[i]) > 32) off++;
                    }
                    var share = off / (float)Mathf.Max(1, body);
                    if (body > 40 && (!least.TryGetValue(ahead, out var had) || share < had.share)) least[ahead] = (share, $"{tile} {into} m in, lane {lane}");

                    // Only the first 4 m, because the rest is the same log.
                    Color32[] See(Hazard end)
                    {
                        game.Hazards.Begin(game.Settings, One(at, end, lane, null, 4));
                        game.Hazards.Show((at - ahead) / 8, at - ahead, 0, 0, game.Chase.X, 1);
                        return eye.Look();
                    }
                }
                yield return null;
            }
            foreach (var (ahead, (share, where)) in least) TestContext.WriteLine($"{ahead} m ahead at least {share:P0} of the near end differs, {where}");
            foreach (var (ahead, (share, where)) in least) Assert.That(share, Is.GreaterThan(0.4f), $"{ahead} m ahead, {where}");

            static int Off(Color32 a, Color32 b) => Mathf.Max(Mathf.Abs(a.r - b.r), Mathf.Abs(a.g - b.g), Mathf.Abs(a.b - b.b));
        }

        /// <summary>The pieces come from Blender and the numbers from the rules. This holds one against the other, at every level of detail.</summary>
        [UnityTest]
        public IEnumerator A_big_log_looks_as_big_as_the_rules_say()
        {
            yield return Open();
            var size = game.Settings.Move.BigLog;
            foreach (var end in new[] { Hazard.Ramp, Hazard.Wall })
            {
                game.Hazards.Begin(game.Settings, One(100, end, 0));
                foreach (var ahead in new[] { 5.0, 25, 60 })
                {
                    game.Hazards.Show(1, 100 - ahead, 0, 0, 0, 1);
                    var view = game.Hazards.Logs.Single();
                    var top = Enumerable.Repeat(-9f, 8).ToArray();
                    float wide = 0, low = 9;
                    foreach (var piece in view.Shapes.Take(view.Pieces))
                        foreach (var p in piece.sharedMesh.vertices)
                        {
                            wide = Mathf.Max(wide, Mathf.Abs(p.x));
                            low = Mathf.Min(low, p.y);
                            var along = p.z + piece.transform.localPosition.z;
                            if (Mathf.Abs(p.x) > 0.4f || along < 0) continue;
                            // How far the wood or moss stands above the rule for the ground there.
                            var rule = end == Hazard.Wall ? size.Height : size.Rise(along);
                            var part = Mathf.Min(7, (int)(along / 0.5f));
                            top[part] = Mathf.Max(top[part], p.y - (float)rule);
                        }
                    TestContext.WriteLine($"{end} {ahead} m ahead: {wide * 2:F2} m wide, from {low:F3} m, above the rule by {string.Join(" ", top.Select(t => $"{t * 100:F1}"))} cm");
                    Assert.That(wide * 2, Is.EqualTo((float)size.Width).Within(0.10f));
                    Assert.That(low, Is.EqualTo(0).Within(0.01f));
                    // A plain piece far away has no point in some of these stretches.
                    Assert.That(top.Where(t => t > -9), Is.All.InRange(-0.05f, 0.06f));
                }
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
