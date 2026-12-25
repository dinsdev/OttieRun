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
    /// <summary>What a player sees of the boulders. BoulderTests has their rules.</summary>
    public class BoulderViewTests
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Boulder = Hazard.Boulder;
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

        float Radius => (float)game.Settings.Move.Boulder.Height / 2;
        double Distance => game.Session.Sim.Distance(game.Session.Ahead);
        IEnumerable<(int row, float z, HazardView view)> Shown => game.Hazards.Active.Where(a => a.view.gameObject.activeSelf);
        static Transform Ball(HazardView view) => view.transform.Find("Shape");

        /// <summary>
        /// The bit of stone that touches the ground should still be there a frame later. If the turn did not
        /// match the way it covers, that bit would move along the ground.
        /// </summary>
        [UnityTest]
        public IEnumerator It_rolls_without_sliding_and_comes_out_of_the_haze()
        {
            yield return Open();
            game.RunOn(new Trail(7));
            game.Autopilot(false);
            var last = new Dictionary<HazardView, (Vector3 foot, double distance)>();
            float slid = 0, turned = 0, furthest = 0;
            int looks = 0;
            while (game.Session.Time < 46)
            {
                yield return null;
                foreach (var (row, z, view) in game.Hazards.Active.Where(a => a.view.Kind == Boulder))
                {
                    Assert.That(view.gameObject.activeSelf, Is.EqualTo(z <= HazardField.Ahead));
                    if (!view.gameObject.activeSelf) { last.Remove(view); continue; }
                    var ball = Ball(view);
                    if (last.TryGetValue(view, out var had))
                    {
                        var now = ball.TransformPoint(had.foot);
                        // Along the trail, not beside Ottie.
                        slid = Mathf.Max(slid, Mathf.Abs((float)(now.z - z + (z + Distance) - had.distance)));
                        turned += Mathf.Abs(now.y);
                        looks++;
                    }
                    else furthest = Mathf.Max(furthest, z);
                    var under = new Vector3(view.transform.position.x, 0, z);
                    last[view] = (ball.InverseTransformPoint(under), z + Distance);
                }
            }
            TestContext.WriteLine($"{looks} looks, the foot of a boulder never moved more than {slid * 1000:F2} mm along the ground. First seen up to {furthest:F1} m ahead");
            Assert.That(looks, Is.GreaterThan(500));
            Assert.That(turned, Is.GreaterThan(0.1f), "It does turn");
            Assert.That(slid, Is.LessThan(0.001f));
            Assert.That(furthest, Is.InRange(109, 110));
        }

        /// <summary>At every turn its lowest point is on the ground, and it is as big as the rules say.</summary>
        [UnityTest]
        public IEnumerator It_stays_on_the_ground_however_it_lies()
        {
            yield return Open();
            game.Hazards.Begin(game.Settings, new Course(100000, new Row(30, None, Boulder, None)));
            game.Hazards.Show(1, 8, 0, 0, 0, 1);
            var view = Shown.Single().view;
            foreach (var away in new[] { 5f, 50f, 90f })
            {
                view.Show(away);
                var points = Ball(view).GetComponent<MeshFilter>().sharedMesh.vertices;
                float low = 9, high = -9, wide = 0, top = 0;
                for (var i = 0; i < 48; i++)
                {
                    view.Roll(i * 2 * Math.PI * Radius / 48, Radius, 77);
                    var placed = points.Select(p => Ball(view).TransformPoint(p)).ToArray();
                    var y = placed.Min(p => p.y);
                    (low, high) = (Mathf.Min(low, y), Mathf.Max(high, y));
                    (wide, top) = (Mathf.Max(wide, placed.Max(p => Mathf.Abs(p.x))), Mathf.Max(top, placed.Max(p => p.y)));
                }
                TestContext.WriteLine($"From {away} m its lowest point is between {low * 100:F1} and {high * 100:F1} cm, its top at most {top:F2} m up and its side {wide:F2} m out");
                Assert.That(low, Is.GreaterThan(-0.06f));
                Assert.That(high, Is.LessThan(0.06f));
                Assert.That(wide, Is.LessThan(0.86f));
            }
        }

        /// <summary>
        /// The rule for a clear lane goes by sizes and places. This goes by what is drawn, for as far as
        /// anything is.
        /// </summary>
        [UnityTest, Timeout(300000)]
        public IEnumerator Nothing_drawn_ever_touches_one([Values(false, true)] bool flatOut)
        {
            yield return Open(20);
            var least = 99f;
            int looks = 0, boulders = 0;
            var seen = new HashSet<(uint, int, int)>();
            for (uint seed = 1; seed <= 8; seed++)
            {
                game.RunOn(new Trail(seed, flatOut ? Drawn.FlatOut : new Challenge()));
                game.Autopilot(false);
                while (game.Session.Time < 90)
                {
                    yield return null;
                    foreach (var (row, z, view) in Shown.Where(a => a.view.Kind == Boulder))
                    {
                        if (seen.Add((seed, row, view.Lane))) boulders++;
                        var ball = new Bounds(view.transform.position + Vector3.up * Radius, Vector3.one * 2 * Radius);
                        foreach (var (_, _, other) in Shown.Where(a => a.view != view))
                        {
                            var box = other.Kind == Boulder
                                ? new Bounds(other.transform.position + Vector3.up * Radius, Vector3.one * 2 * Radius)
                                : other.transform.Find("Shape").GetComponent<Renderer>().bounds;
                            looks++;
                            if (box.min.x >= ball.max.x || box.max.x <= ball.min.x) continue;
                            var gap = Mathf.Max(box.min.z - ball.max.z, ball.min.z - box.max.z);
                            least = Mathf.Min(least, gap);
                            Assert.That(gap, Is.GreaterThan(0), $"Seed {seed}, row {row}, {other.Kind} at {other.transform.position.z:F1} m");
                        }
                        // And a big log, over its whole length.
                        foreach (var log in game.Hazards.Logs.Where(l => l.Log.Lane == view.Lane))
                        {
                            looks++;
                            var near = log.transform.position.z;
                            var gap = Mathf.Max(near - ball.max.z, ball.min.z - near - (float)(log.Log.End - log.Log.Start));
                            least = Mathf.Min(least, gap);
                            Assert.That(gap, Is.GreaterThan(0), $"Seed {seed}, row {row}, the big log in row {log.Log.Row}");
                        }
                    }
                }
                Assert.That(game.Session.Sim.Hits, Is.Zero);
            }
            TestContext.WriteLine($"{boulders} boulders, {looks} looks, never closer than {least:F2} m to anything drawn");
            Assert.That(boulders, Is.GreaterThan(30));
        }

        /// <summary>
        /// Luna runs a moment behind Ottie. Where he has only just left the lane of a boulder, she must not
        /// be drawn in it.
        /// </summary>
        [UnityTest, Timeout(300000)]
        public IEnumerator None_rolls_through_Luna()
        {
            yield return Open();
            var move = game.Settings.Move;
            var worst = (room: 9f, where: "");
            float quickest = 0;
            int looks = 0;
            foreach (var speed in Drawn.Speeds)
            foreach (var lane in new[] { -1, 0, 1 })
            foreach (var to in new[] { lane - 1, lane + 1 }.Where(l => Math.Abs(l) <= 1))
            foreach (var (early, back) in new[] { (1.0, 0), (0.3, 0), (0.16, 0), (0.3, 1) })
            {
                var pace = new Pace(speed, speed, 0);
                const double hit = 3, meets = 7;
                game.RunOn(new Course(100000, new Row(pace.Meters(hit), None, Trunk, None),
                    new Row(pace.Meters(meets), lane < 0 ? Boulder : None, lane == 0 ? Boulder : None, lane > 0 ? Boulder : None)) { Pace = pace });
                if (lane != 0) game.Session.Add(lane < 0 ? Swipe.Left : Swipe.Right, 5);
                game.Session.Add(to < lane ? Swipe.Left : Swipe.Right, meets - early);
                // Straight back into the lane once the boulder has gone by him.
                if (back == 1) game.Session.Add(to < lane ? Swipe.Right : Swipe.Left, meets + 0.1);
                var where = $"{speed} m/s, boulder in lane {lane}, dodge to {to} {early} s before{(back == 1 ? " and back" : "")}";
                float? before = null;
                while (game.Session.Time < meets + 1)
                {
                    yield return null;
                    var off = game.Session.Time - meets;
                    if (off < -0.6) continue;
                    Assert.That(game.Luna.Shown, Is.True);
                    var x = game.Luna.Body.Place.GetColumn(3).x;
                    if (before is float was) quickest = Mathf.Max(quickest, Mathf.Abs(x - was) * 60);
                    before = x;
                    var ball = Shown.Where(a => a.view.Kind == Boulder).Select(a => a.view).FirstOrDefault();
                    if (ball == null || ball.transform.position.z > 1.5f || ball.Alpha <= 0) continue;
                    var middle = ball.transform.position + Vector3.up * Radius;
                    var room = Drawn.Points(game.Luna.Body, 3).Min(p => (p - middle).magnitude) - Radius;
                    looks++;
                    if (room < worst.room) worst = (room, where);
                }
                Assert.That(game.Session.Sim.Hits, Is.EqualTo(1), where);
            }
            TestContext.WriteLine($"{looks} looks. The closest a boulder came to her coat is {worst.room * 100:F0} cm, at {worst.where}. She steps aside at up to {quickest:F1} m/s");
            Assert.That(looks, Is.GreaterThan(500));
            Assert.That(worst.room, Is.GreaterThan(0), worst.where);
            Assert.That(quickest, Is.LessThan(14), "She runs there and does not jump there");
        }

        /// <summary>A boulder that hit him has faded away, so she has nothing to avoid and a trunk may stand beside it.</summary>
        [UnityTest]
        public IEnumerator One_that_hit_him_does_not_push_her_into_a_trunk()
        {
            yield return Open();
            var size = game.Settings.Move.Size(Trunk);
            float nearest = 9;
            int looks = 0;
            foreach (var speed in Drawn.Speeds)
            foreach (var (left, center, right, lane, then) in new[]
            {
                (Log, Boulder, Trunk, 0, 0), (Trunk, Boulder, Log, 0, 0), (Boulder, Trunk, None, -1, 0), (None, Trunk, Boulder, 1, 0),
                // He steps aside right after the hit.
                (None, Boulder, Trunk, 0, -1), (Trunk, Boulder, None, 0, 1),
            })
            {
                var pace = new Pace(speed, speed, 0);
                const double meets = 4;
                game.RunOn(new Course(100000, new Row(pace.Meters(meets), left, center, right)) { Pace = pace });
                if (lane != 0) game.Session.Add(lane < 0 ? Swipe.Left : Swipe.Right, 2);
                if (then != 0) game.Session.Add(then < 0 ? Swipe.Left : Swipe.Right, meets + 0.05);
                var where = $"{left} {center} {right} at {speed} m/s";
                while (game.Session.Time < meets + 1.2)
                {
                    yield return null;
                    if (!game.Luna.Shown || game.Session.Time < meets) continue;
                    var coat = Drawn.Points(game.Luna.Body, 3).ToArray();
                    foreach (var view in Shown.Select(a => a.view).Where(v => v.Alpha > 0))
                    {
                        var middle = view.transform.position;
                        if (view.Kind == Boulder)
                            Assert.That(coat.Min(p => (p - middle - Vector3.up * Radius).magnitude), Is.GreaterThan(Radius), where);
                        if (view.Kind != Trunk) continue;
                        var level = coat.Where(p => Mathf.Abs(p.z - middle.z) < size.Depth / 2).ToArray();
                        if (level.Length == 0) continue;
                        looks++;
                        nearest = Mathf.Min(nearest, level.Min(p => Mathf.Abs(p.x - middle.x)) - (float)size.Width / 2);
                        Assert.That(nearest, Is.GreaterThan(0), where);
                    }
                }
                Assert.That(game.Session.Sim.Hits, Is.EqualTo(1), where);
            }
            TestContext.WriteLine($"{looks} looks beside a trunk. Her coat stays {nearest * 100:F0} cm from it");
            Assert.That(looks, Is.GreaterThan(20));
        }

        /// <summary>The run is over, so the clock has stopped. The boulders should not stop dead.</summary>
        [UnityTest]
        public IEnumerator They_roll_to_a_stop_at_the_tag([ValueSource(typeof(Drawn), nameof(Drawn.Speeds))] double speed)
        {
            yield return Open();
            var pace = new Pace(speed, speed, 0);
            // He runs into a trunk and then a boulder. One more is on its way.
            game.RunOn(new Course(100000, new Row(pace.Meters(3), None, Trunk, None), new Row(pace.Meters(5), None, Boulder, None),
                new Row(pace.Meters(8), Boulder, None, None)) { Pace = pace });
            while (game.Stage != Stage.Caught) yield return null;
            Assert.That(game.Session.Sim.Events.Last(e => e.Kind == EventKind.Hit).Hazard, Is.EqualTo(Boulder));
            var tick = game.Session.Sim.Tick;
            var ball = Shown.Single(a => a.row == 2).view;
            var way = new List<float>();
            double At() => ball.transform.position.z + game.Session.Sim.Distance() + game.Ottie.Moves.Braking((way.Count + 0) / 60f);
            var from = At();
            for (var i = 0; i < 90; i++)
            {
                yield return null;
                way.Add(0);
                way[^1] = (float)(from - At());
            }
            var steps = way.Zip(way.Skip(1), (a, b) => (b - a) * 60).ToArray();
            TestContext.WriteLine($"It rolls on for {way[^1]:F2} m, at {steps[0]:F1} m/s at first and {steps[^1]:F2} m/s in the end");
            Assert.That(way[^1], Is.EqualTo(2.4f).Within(0.05f));
            Assert.That(steps[0], Is.EqualTo(4).Within(0.3f));
            Assert.That(steps[^1], Is.EqualTo(0).Within(0.01f));
            for (var i = 1; i < steps.Length; i++) Assert.That(steps[i], Is.LessThan(steps[i - 1] + 0.02f), "It only slows down");
            Assert.That(game.Session.Sim.Tick, Is.EqualTo(tick), "The run itself does not go on");
            Assert.That(Shown.Where(a => a.row == 1).All(a => a.view.Alpha == 0), Is.True, "The one he ran into has cleared away");
        }
    }
}
