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
    /// <summary>
    /// The ball of yarn and the slide on his belly as they are drawn. The runs are the saved ones of rules 14, so the
    /// moments are known. On seed 204 the yarn saves him while Luna is close, and seed 405 meets a boulder in a slide.
    /// </summary>
    public class PowerupViewTests
    {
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

        IEnumerator Launch()
        {
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        /// <summary>A saved run, played quickly up to this second and then at 60 frames a second.</summary>
        IEnumerator Play(int seed, double from)
        {
            yield return Launch();
            game.ReplayLog(File.ReadAllText(Path.Combine(Application.dataPath, $"Tests/PlayMode/Replays/Seed-{seed}-log.csv")));
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < from) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            yield return null;
        }

        double Now => game.Session.Sim.PlayTime(game.Session.Ahead);
        double Since(int tick) => Now - tick / (double)RunSim.Rate;
        bool InView(Vector3 at) => game.Chase.Lens.WorldToViewportPoint(at) is { z: > 0, x: > 0 and < 1, y: > 0 and < 1 };

        /// <summary>As tall as the rules say, and facing the camera from every side.</summary>
        [UnityTest]
        public IEnumerator The_models_fit_the_rules()
        {
            yield return Launch();
            Mesh[] Levels(string name) => (Mesh[])typeof(PickupField).GetField(name, System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(game.Pickups);
            foreach (var (name, mesh, most) in new[] { ("yarn", 0, 3500), ("yarn", 1, 1300), ("dewdrop", 0, 2000), ("dewdrop", 1, 400) }.Select(m => (m.Item1, Levels(m.Item1)[m.Item2], m.Item3)))
            {
                var (points, faces, space, box) = (mesh.vertices, mesh.triangles, 0f, mesh.bounds.size);
                Assert.That(points.All(p => !float.IsNaN(p.x + p.y + p.z)), name);
                Assert.That((float)game.Settings.Move.Pickup.Jar, Is.InRange(0.94f * box.x, box.y + 0.001f), $"{name} is {box}");
                for (var k = 0; k < faces.Length; k += 3)
                    space += Vector3.Dot(points[faces[k]], Vector3.Cross(points[faces[k + 1]], points[faces[k + 2]])) / 6;
                Assert.That(space, Is.GreaterThan(0.2f * box.x * box.x * box.x), name);
                Assert.That(faces.Length / 3, Is.LessThan(most), name);
            }
        }

        /// <summary>The trail shows each kind where the rules have it, and never the one that he already used.</summary>
        [UnityTest]
        public IEnumerator Every_powerup_looks_like_what_it_is()
        {
            yield return Play(204, 24);
            var seen = new HashSet<Power>();
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < 84)
            {
                yield return null;
                var (basket, distance) = (game.Session.Basket, game.Session.Sim.Distance(game.Session.Ahead));
                var ahead = basket.Pickups.Powerups.Where((p, i) => !basket.Used(i) && p.Distance > distance - 4 && p.Distance < distance + 60).ToArray();
                // A little more than what is drawn. One that he used stands behind him or right here, and does not count.
                var most = basket.Pickups.Powerups.Where((p, i) => !basket.Used(i) && p.Distance > distance - 5.3 && p.Distance < distance + 72.1).ToArray();
                var own = game.Pickups.Ball.w > 0 ? 1 : 0;
                Assert.That(game.Pickups.Jars, Is.InRange(ahead.Count(p => p.Kind == Power.Fireflies), most.Count(p => p.Kind == Power.Fireflies)), $"{game.Session.Time:F1} s");
                Assert.That(game.Pickups.Yarns - own, Is.InRange(ahead.Count(p => p.Kind == Power.Yarn), most.Count(p => p.Kind == Power.Yarn)), $"{game.Session.Time:F1} s");
                Assert.That(game.Pickups.Dewdrops, Is.InRange(ahead.Count(p => p.Kind == Power.Dewdrop), most.Count(p => p.Kind == Power.Dewdrop)), $"{game.Session.Time:F1} s");
                foreach (var each in ahead) seen.Add(each.Kind);
            }
            Assert.That(seen, Is.EquivalentTo(new[] { Power.Fireflies, Power.Yarn, Power.Dewdrop }));
        }

        /// <summary>
        /// The ball hangs on his back for as long as he has it. The hit sends it to Luna, who was already close. She
        /// plays where the camera sees both, and then she and the ball stay behind.
        /// </summary>
        [UnityTest]
        public IEnumerator The_ball_is_on_his_back_and_then_with_Luna()
        {
            yield return Play(204, 54.5);
            var (basket, chase) = (game.Session.Basket, game.Session.Chase);
            Assert.That(game.Pickups.Ball.w, Is.Zero);
            while (!basket.Yarn) yield return null;
            var got = Now;
            float far = 0, low = 9, step = 0;
            var before = (Vector3)game.Pickups.Ball;
            var hidden = 0;
            while (basket.Yarn)
            {
                Vector3 ball = game.Pickups.Ball;
                Assert.That(game.Pickups.Ball.w, Is.GreaterThan(0));
                step = Mathf.Max(step, (ball - before).magnitude);
                if (Now - got > 0.35) far = Mathf.Max(far, (ball - game.Ottie.Back).magnitude);
                low = Mathf.Min(low, ball.y - game.Pickups.Ball.w * (float)game.Settings.Move.Pickup.Jar / 2);
                if (!InView(ball)) hidden++;
                before = ball;
                yield return null;
            }
            Assert.That(chase.Fooled, Is.GreaterThan(0));
            Assert.That(chase.Close, Is.False);
            Assert.That(game.Luna.Shown, "She was close already");
            var (apart, unseen, forward, frames, paw) = (0f, 0, -9f, 0, 9f);
            // The one on the outside, away from him.
            var toes = game.Luna.Body.Info.Bone(game.Luna.Side < 0 ? "DEF-Front toes.L" : "DEF-Front toes.R");
            for (; Since(chase.Fooled) < LunaView.Plays; frames++)
            {
                Vector3 ball = game.Pickups.Ball;
                step = Mathf.Max(step, (ball - before).magnitude);
                Assert.That(ball.y, Is.GreaterThan(0.1f), "Over the ground");
                if (Since(chase.Fooled) > 0.6)
                {
                    apart = Mathf.Max(apart, (ball - game.Luna.At).magnitude);
                    forward = Mathf.Max(forward, game.Luna.At.z);
                    if (!InView(ball)) unseen++;
                    var luna = game.Luna.Body;
                    paw = Mathf.Min(paw, (luna.Place.MultiplyPoint3x4(luna.Carry(toes, luna.Motion.Head(toes))) - ball).magnitude);
                    Assert.That((ball - game.Ottie.transform.position).magnitude, Is.GreaterThan(0.7f), "Not in Ottie");
                }
                before = ball;
                yield return null;
            }
            TestContext.WriteLine($"On his back it stays {far * 1000:F0} mm from its place and {low * 1000:F0} mm over the ground, {hidden} frames out of view. "
                + $"Luna plays {apart:F2} m from it, up to {-forward:F2} m behind him, {unseen} of {frames} frames out of view. Her paw comes within {paw * 1000:F0} mm of its middle. At most {step * 1000:F0} mm a frame");
            Assert.That(far, Is.LessThan(0.06f));
            Assert.That(low, Is.GreaterThan(-0.005f));
            Assert.That(hidden, Is.Zero);
            Assert.That(apart, Is.LessThan(1.3f));
            Assert.That(forward, Is.InRange(-1.6f, -1.3f), "Up close, but not at his heels");
            Assert.That(unseen, Is.Zero);
            Assert.That(paw, Is.InRange(LunaView.BallSize - 0.03f, LunaView.BallSize + 0.07f), "She hits it, and her paw does not go into it");
            Assert.That(step, Is.LessThan(0.35f), "It never jumps");
            while (Since(chase.Fooled) < LunaView.Plays + 1.4) yield return null;
            Assert.That(game.Luna.Shown, Is.False, "She has lost him");
            Assert.That(game.Pickups.Ball.w, Is.Zero);
        }

        /// <summary>
        /// The ball can also take the blunt end of a big log in a lane at the side. She plays on the log or beside it, but
        /// she neither jumps from one to the other nor runs through it.
        /// </summary>
        [UnityTest]
        public IEnumerator Luna_plays_on_a_big_log_without_a_jump([Values(15, 24, 44)] int seed)
        {
            yield return Launch();
            var trail = new Trail((uint)seed);
            game.RunOn(trail);
            // The pilot has a ball by then, and gets these rows wrong in the lane of the log.
            var (row, lane) = seed switch { 15 => (37, -1), 24 => (34, 1), _ => (41, 1) };
            Assert.That(trail[row][lane], Is.EqualTo(Hazard.Wall));
            var (sim, set, chase) = (game.Session.Sim, game.Settings.Move, game.Session.Chase);
            game.Autopilot(false, row);
            Time.captureDeltaTime = 1 / 20f;
            while (sim.Course[sim.NextRow].Distance < trail[row].Distance) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            while (chase.Fooled < 0) yield return null;
            Assert.That(sim.Events.Where(e => e.Kind == EventKind.Hit).Select(e => (e.Row, e.Lane)).Last(), Is.EqualTo((row, lane)));
            var (x, moved, sharpest, deepest) = (float.NaN, 0f, 0f, 0f);
            // She comes from far behind here, and all that time the ball is in the picture.
            Assert.That(game.Luna.At.z, Is.LessThan(-6));
            Vector3 ball = game.Pickups.Ball;
            var thrown = 0f;
            while (Since(chase.Fooled) < LunaView.Plays + 0.5)
            {
                if (Since(chase.Fooled) < LunaView.Plays)
                {
                    Assert.That(game.Pickups.Ball.w, Is.GreaterThan(0), $"{Since(chase.Fooled):F2} s after the hit");
                    thrown = Mathf.Max(thrown, ((Vector3)game.Pickups.Ball - ball).magnitude);
                    ball = game.Pickups.Ball;
                }
                yield return null;
                var at = game.Luna.At;
                // Further back she rushes up behind the camera.
                if (!game.Luna.Shown || at.z < -5) continue;
                if (!float.IsNaN(x)) (sharpest, moved) = (Mathf.Max(sharpest, Mathf.Abs(at.x - x - moved)), at.x - x);
                x = at.x;
                var there = sim.Distance(game.Session.Ahead) + at.z;
                for (var i = sim.Course.LogNear(there); i < sim.Course.LogCount && sim.Course.Log(i).Start < there; i++)
                {
                    var log = sim.Course.Log(i);
                    if (log.End < there || log.Top(set.BigLog, there) - at.y < 0.3) continue;
                    deepest = Mathf.Max(deepest, 1.2f - Mathf.Abs(at.x - (float)(log.Lane * set.LaneWidth)));
                }
            }
            TestContext.WriteLine($"Row {row} at {trail[row].Distance:F0} m, lane {lane}. Sharpest change to the side {sharpest * 1000:F0} mm a frame, at most {deepest * 1000:F0} mm inside a log. The ball at most {thrown * 1000:F0} mm a frame");
            Assert.That(thrown, Is.LessThan(0.45f));
            Assert.That(sharpest, Is.LessThan(0.12f));
            Assert.That(deepest, Is.LessThan(0.05f));
        }

        /// <summary>
        /// He takes the hit in one lane at the side and then goes to the other. Her place with the ball is in the middle
        /// lane by then, and there is a trunk. She has to stay behind him.
        /// </summary>
        [UnityTest]
        public IEnumerator Luna_plays_around_a_trunk([Values(9, 1)] int seed)
        {
            yield return Launch();
            var trail = new Trail((uint)seed);
            game.RunOn(trail);
            var row = seed == 9 ? 155 : 68;
            Assert.That(trail[row + 1][0], Is.EqualTo(Hazard.Trunk));
            game.Autopilot(false, row);
            var (sim, set, chase) = (game.Session.Sim, game.Settings.Move, game.Session.Chase);
            Time.captureDeltaTime = 1 / 20f;
            while (sim.Course[sim.NextRow].Distance < trail[row].Distance) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            while (chase.Fooled < 0) yield return null;
            Assert.That(sim.Events.Last(e => e.Kind == EventKind.Hit).Row, Is.EqualTo(row));
            var (luna, ball, frames, beside) = (9f, 9f, 0, 0f);
            while (Since(chase.Fooled) < LunaView.Plays + 0.3)
            {
                yield return null;
                var (at, yarn) = (game.Luna.At, game.Pickups.Ball);
                if (!game.Luna.Shown || at.z < -5) continue;
                beside = Mathf.Max(beside, Mathf.Abs(yarn.x - at.x));
                var trunk = trail[row + 1].Distance - sim.Distance(game.Session.Ahead);
                // From her nose to her hips.
                if (Math.Abs(trunk - at.z) < 0.9) (luna, frames) = (Mathf.Min(luna, Mathf.Abs(at.x)), frames + 1);
                if (yarn.w > 0 && Math.Abs(trunk - yarn.z) < 0.5) ball = Mathf.Min(ball, Mathf.Abs(yarn.x));
            }
            TestContext.WriteLine($"Row {row + 1} at {trail[row + 1].Distance:F0} m. Luna passes the middle of the trunk at {luna:F2} m for {frames} frames, and the ball at {ball:F2} m");
            Assert.That(frames, Is.GreaterThan(3), "She was there");
            Assert.That(beside, Is.GreaterThan(0.4f), "With the ball");
            Assert.That(luna, Is.GreaterThan(0.95f));
            Assert.That(ball, Is.GreaterThan(0.8f));
        }

        /// <summary>
        /// On its way to his back the ball goes around his head and not through it. When he ducks it is beside his hip, where
        /// his tail does not come through it, and it stays there as he dives.
        /// </summary>
        [UnityTest]
        public IEnumerator The_ball_keeps_clear_of_his_head_and_his_tail()
        {
            yield return Launch();
            // Without a mistake he still has the ball when he comes to the dewdrop.
            game.RunOn(new Trail(204));
            game.Autopilot(false, -1);
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < 54) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            var (basket, sim, body) = (game.Session.Basket, game.Session.Sim, game.Ottie.Body);
            var bone = body.Info.Bone("DEF-Head");
            while (!basket.Yarn) yield return null;
            var (got, clear) = (Now, 9f);
            while (Now - got < 0.4)
            {
                yield return null;
                Vector4 ball = game.Pickups.Ball;
                // The middle of his head is above its joint. Only a ball in front of it for the camera can hide it. On his back it hangs below.
                var head = body.Place.MultiplyPoint3x4(body.Carry(bone, body.Motion.Head(bone))) + Vector3.up * 0.25f;
                if (ball.z < head.z) clear = Mathf.Min(clear, ((Vector2)((Vector3)ball - head)).magnitude);
            }
            // Later he ducks under a branch with it, right before the dewdrop.
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < 81) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            Assert.That(basket.Yarn);
            var (off, ducked, step) = (0f, 0, 0f);
            Vector3 last = game.Pickups.Ball;
            while (!sim.OnBelly || Since(sim.BellySince) < 0.5)
            {
                yield return null;
                Vector3 ball = game.Pickups.Ball;
                step = Mathf.Max(step, (ball - last).magnitude);
                last = ball;
                if (sim.OnBelly || sim.Pose != Pose.Slide || sim.Low() < 1 || Now - sim.Events.Last(e => e.Kind == EventKind.Slide).Tick / (double)RunSim.Rate < 0.25) continue;
                ducked++;
                off = Mathf.Max(off, Mathf.Abs(ball.x - game.Ottie.transform.localPosition.x - 0.5f));
            }
            TestContext.WriteLine($"{clear:F2} m between the middle of the ball and that of his head. {ducked} frames down, at most {off * 1000:F0} mm from its place. At most {step * 1000:F0} mm a frame");
            Assert.That(clear, Is.GreaterThan(0.25f));
            Assert.That(ducked, Is.GreaterThan(10));
            Assert.That(off, Is.LessThan(0.02f));
            Assert.That(step, Is.LessThan(0.35f));
        }

        /// <summary>
        /// A player ducks in front of anything. The ball comes to his hip from where it lay, and it leaves from his hip
        /// when a hit sends it to Luna.
        /// </summary>
        [UnityTest]
        public IEnumerator The_ball_does_not_jump_when_he_ducks([Values(3, 4, 10)] int seed)
        {
            // The seconds at which he ducks before the ball and before the hit, the row he does not get past and what is there.
            var (first, second, row, what) = seed switch
            {
                3 => (55.97, 59.38, 29, Hazard.Log),
                4 => (56.02, 58.43, 28, Hazard.Boulder),
                _ => (55.63, 59.30, 29, Hazard.Trunk),
            };
            yield return Launch();
            game.RunOn(new Trail((uint)seed));
            game.Autopilot(false, row);
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < first - 1) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            var (basket, sim, chase) = (game.Session.Basket, game.Session.Sim, game.Session.Chase);
            while (game.Session.Time < first) yield return null;
            game.Session.Add(Swipe.Down, game.Session.Time);
            while (!basket.Yarn) yield return null;
            Assert.That(sim.Low(), Is.EqualTo(1), "He is down as he takes it");
            var was = basket.Pickups.Powerups[basket.Events.Last(e => e.Kind == PickKind.Powerup).Index];
            var (lane, middle) = ((float)(was.Lane * game.Settings.Move.LaneWidth), (float)was.Height + 0.059f);
            Vector3 last = game.Pickups.Ball;
            // It moves with the trail as well, so only up and to the side count here.
            var start = new Vector2(last.x - lane, last.y - middle).magnitude;
            var (caught, thrown, ducked) = (0f, 0f, false);
            while (chase.Fooled < 0 || Since(chase.Fooled) < LunaView.Plays)
            {
                if (!ducked && game.Session.Time >= second)
                {
                    ducked = true;
                    game.Session.Add(Swipe.Down, game.Session.Time);
                }
                yield return null;
                Assert.That(game.Pickups.Ball.w, Is.GreaterThan(0));
                Vector3 ball = game.Pickups.Ball;
                var step = (ball - last).magnitude;
                if (chase.Fooled < 0) caught = Mathf.Max(caught, step);
                else thrown = Mathf.Max(thrown, step);
                if (chase.Fooled >= 0 && Since(chase.Fooled) < 1 / 60.0) Assert.That(sim.Low(), Is.EqualTo(1), "He is down as it saves him");
                last = ball;
            }
            Assert.That(sim.Events.Last(e => e.Kind == EventKind.Hit).Hazard, Is.EqualTo(what));
            TestContext.WriteLine($"{start * 1000:F0} mm from where it lay in the first frame, then at most {caught * 1000:F0} mm a frame, and {thrown * 1000:F0} mm on its way to Luna");
            Assert.That(start, Is.LessThan(0.2f));
            Assert.That(caught, Is.LessThan(0.35f));
            Assert.That(thrown, Is.LessThan(0.35f));
        }

        /// <summary>
        /// He lies on the ground for as long as nothing can hurt him, with water under him. What is drawn agrees with
        /// what the rules count, and all of it is over before the next row can hurt him.
        /// </summary>
        [UnityTest]
        public IEnumerator He_lies_in_the_water_and_all_of_it_ends_in_time([Values(204, 405)] int seed)
        {
            yield return Play(seed, seed == 204 ? 82 : 83);
            var sim = game.Session.Sim;
            Assert.That(game.Pickups.Water + game.Pickups.Drops, Is.Zero);
            while (!sim.OnBelly) yield return null;
            var from = Now;
            float sunk = 9, floats = -9, top = 0;
            var (dry, most) = (0, 0);
            var (water, drops) = (0f, 0f);
            while (sim.OnBelly)
            {
                yield return null;
                (water, drops) = (Mathf.Max(water, WaterShare()), Mathf.Max(drops, DropShare()));
                most = Mathf.Max(most, game.Pickups.Glints.Count);
                if (Now - from < 0.25 || !sim.OnBelly) continue;
                Assert.That(game.Ottie.Moves.Lies);
                if (game.Pickups.Water == 0 || game.Pickups.Drops == 0) dry++;
                var ground = (float)sim.Course.Ground(game.Settings.Move, sim.DrawnX(game.Session.Ahead), sim.Distance(game.Session.Ahead));
                if (ground > 0) continue;
                var ys = Drawn.Points(game.Ottie.Body, 4).Select(p => p.y).ToArray();
                (sunk, floats, top) = (Mathf.Min(sunk, ys.Min()), Mathf.Max(floats, ys.Min()), Mathf.Max(top, ys.Max()));
            }
            var over = Now;
            while (Now - over < SlideWater.Falls + 0.1) yield return null;
            Assert.That(game.Pickups.Water + game.Pickups.Drops, Is.Zero, "Nothing of the water is left");
            Assert.That(game.Ottie.Moves.Lies, Is.False);
            while (Now - over < HazardField.Flight) yield return null;
            Assert.That(game.Hazards.Active.All(a => a.view.Knocked < 0), "And nothing flies");
            foreach (var (_, z, view) in game.Hazards.Active.Where(a => a.view.gameObject.activeSelf))
                Assert.That((view.transform.localRotation == Quaternion.identity, view.transform.localPosition.y, z > 0 ? view.Alpha : 1), Is.EqualTo((true, 0f, 1f)), $"{view.Kind} stands");
            TestContext.WriteLine($"{over - from:F2} s. His lowest point is {sunk * 1000:F0} to {floats * 1000:F0} mm over the ground and his highest {top:F2} m. "
                + $"{dry} frames without water or drops, {most} soft shapes at most. The water covers up to {water:P1} of the screen and the drops {drops:P1}");
            // The phone has little time left for more of it.
            Assert.That(water, Is.InRange(0.01f, 0.04f));
            Assert.That(drops, Is.InRange(0.002f, 0.02f));
            Assert.That(sunk, Is.GreaterThan(-0.04f));
            Assert.That(floats, Is.LessThan(0.06f));
            Assert.That(top, Is.LessThan((float)game.Settings.Move.SlideHeight));
            Assert.That(dry, Is.Zero);
            Assert.That(most, Is.LessThan(game.Pickups.Glints.Room), "There is room for more");
        }

        /// <summary>Part of the screen that the strip of water covers.</summary>
        float WaterShare()
        {
            var (mesh, sum) = (game.Pickups.WaterMesh, 0f);
            if (game.Pickups.Water == 0) return 0;
            using var data = Mesh.AcquireReadOnlyMeshData(mesh);
            var corners = data[0].GetVertexData<(Vector3 at, Vector4 water)>();
            for (var i = 0; i < 2 * game.Pickups.Water; i += 2)
                sum += Covers(corners[i].at, corners[i + 1].at, corners[i + 2].at) + Covers(corners[i + 2].at, corners[i + 1].at, corners[i + 3].at);
            return sum;
        }

        /// <summary>The same for all drops. A place behind two of them counts twice, and each has a front and a back.</summary>
        float DropShare()
        {
            var ((mesh, all), sum) = (game.Pickups.DropPlaces, 0f);
            var (points, faces) = (mesh.vertices, mesh.triangles);
            foreach (var (place, turn) in all)
            {
                var at = points.Select(p => (Vector3)place + new Quaternion(turn.x, turn.y, turn.z, turn.w).normalized * p * place.w).ToArray();
                for (var i = 0; i < faces.Length; i += 3) sum += Covers(at[faces[i]], at[faces[i + 1]], at[faces[i + 2]]) / 2;
            }
            return sum;
        }

        /// <summary>Part of the screen under one face, cut off at its edges.</summary>
        float Covers(params Vector3[] face)
        {
            var lens = game.Chase.Lens;
            var see = lens.projectionMatrix * lens.worldToCameraMatrix;
            var shape = face.Select(p => see * new Vector4(p.x, p.y, p.z, 1)).ToList();
            foreach (var edge in new[] { new Vector4(0, 0, 1, 1), new Vector4(1, 0, 0, 1), new Vector4(-1, 0, 0, 1), new Vector4(0, 1, 0, 1), new Vector4(0, -1, 0, 1) })
            {
                var cut = new List<Vector4>();
                for (var i = 0; i < shape.Count; i++)
                {
                    var (a, b) = (shape[i], shape[(i + 1) % shape.Count]);
                    var (x, y) = (Vector4.Dot(edge, a), Vector4.Dot(edge, b));
                    if (x >= 0) cut.Add(a);
                    if (x >= 0 != y >= 0) cut.Add(Vector4.LerpUnclamped(a, b, x / (x - y)));
                }
                shape = cut;
            }
            var twice = 0f;
            for (var i = 0; i < shape.Count; i++)
            {
                var (a, b) = (shape[i] / shape[i].w, shape[(i + 1) % shape.Count] / shape[(i + 1) % shape.Count].w);
                twice += a.x * b.y - a.y * b.x;
            }
            // The screen is two wide and two high.
            return Mathf.Abs(twice) / 2 / 4;
        }

        /// <summary>Everything that the rules knock aside flies, and nothing stands in his way while it can not hurt him.</summary>
        [UnityTest]
        public IEnumerator What_he_meets_flies_aside([Values(204, 405)] int seed)
        {
            yield return Play(seed, seed == 204 ? 82 : 83);
            var (sim, move) = (game.Session.Sim, game.Settings.Move);
            while (!sim.OnBelly) yield return null;
            var (flown, inside, highest) = (new Dictionary<HazardView, (int row, int lane, Hazard kind)>(), -9f, 0f);
            while (sim.OnBelly || Since(sim.BellySince + sim.Belly.Ticks) < 0.4)
            {
                yield return null;
                var x = (float)sim.DrawnX(game.Session.Ahead);
                foreach (var (row, z, view) in game.Hazards.Active)
                {
                    var size = move.Size(view.Kind);
                    if (view.Knocked >= 0)
                    {
                        flown[view] = (row, view.Lane, view.Kind);
                        highest = Mathf.Max(highest, view.transform.localPosition.y);
                        Assert.That(z, Is.GreaterThan(0), "It stays ahead of him");
                        continue;
                    }
                    // How deep his middle is in one that still stands.
                    if (Mathf.Abs(x - view.Lane * 2) < size.SolidWidth / 2 && z > 0) inside = Mathf.Max(inside, (float)size.Depth / 2 - z);
                }
            }
            var knocked = sim.Events.Where(e => e.Kind == EventKind.Knock && e.Tick >= sim.BellySince).Select(e => (e.Row, e.Lane, e.Hazard)).ToArray();
            TestContext.WriteLine($"Knocked by the rules: {string.Join(", ", knocked)}. Flown: {string.Join(", ", flown.Values)}. Up to {highest:F1} m, his middle {inside:F2} m inside one that stood");
            Assert.That(knocked.Length, Is.GreaterThan(2));
            foreach (var each in knocked) Assert.That(flown.Values, Does.Contain((each.Row, each.Lane, each.Hazard)));
            // One that he only brushed may fly too.
            Assert.That(flown.Count, Is.InRange(knocked.Length, knocked.Length + 1));
            Assert.That(inside, Is.LessThan(0));
        }

        /// <summary>
        /// He slides over a big log with a ball beside him: up a ramp on seed 16, and into a blunt end on seed 49, where the
        /// pilot gets the rows wrong. He is held up there for a moment. The water stays under him, the ball stays beside
        /// him, and neither they nor he jump.
        /// </summary>
        [UnityTest]
        public IEnumerator He_slides_over_a_big_log_with_the_ball_beside_him([Values(16, 49)] int seed)
        {
            yield return Launch();
            game.RunOn(new Trail((uint)seed));
            if (seed == 16) game.Autopilot(false, -1);
            else game.Autopilot(false, 48, 49);
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < (seed == 16 ? 82.5 : 90)) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            var (sim, set, basket) = (game.Session.Sim, game.Settings.Move, game.Session.Basket);
            while (!sim.OnBelly) yield return null;
            Assert.That(basket.Yarn);
            float jump = 0, off = 0, sunk = 9, ahead = -9, top = 0, late = 0, waits = 0;
            Vector3 last = game.Pickups.Ball;
            while (sim.OnBelly || Since(sim.BellySince + sim.Belly.Ticks) < 0.5)
            {
                yield return null;
                Assert.That(basket.Yarn);
                Vector4 ball = game.Pickups.Ball;
                var him = game.Ottie.transform.localPosition;
                jump = Mathf.Max(jump, ((Vector3)ball - last).magnitude);
                last = ball;
                Assert.That(InView(ball), $"The ball at {game.Session.Time:F2} s");
                var (distance, lift) = (sim.Distance(game.Session.Ahead), (float)sim.Lift(game.Session.Ahead));
                (top, late) = (Mathf.Max(top, lift), Mathf.Max(late, game.Ottie.Held));
                // Held up at the face of the log, he has the ball with him and not a meter further on.
                if (game.Ottie.Held > 0.1f) waits = Mathf.Max(waits, Mathf.Abs(ball.z - him.z));
                if (!sim.OnBelly || Since(sim.BellySince) < 0.35 || sim.BellyLeft(game.Session.Ahead) < 0.1) continue;
                var steady = lift - (float)sim.Floor(game.Session.Ahead) < 0.05f && game.Ottie.Held < 0.01f;
                if (steady)
                {
                    off = Mathf.Max(off, Mathf.Abs(ball.x - him.x - 0.5f));
                    sunk = Mathf.Min(sunk, ball.y - ball.w * 0.29f - lift);
                }
                if (game.Pickups.Water == 0) continue;
                using var data = Mesh.AcquireReadOnlyMeshData(game.Pickups.WaterMesh);
                var strip = data[0].GetVertexData<(Vector3 at, Vector4 water)>();
                for (var i = 0; i < 2 * game.Pickups.Water; i += 2)
                {
                    ahead = Mathf.Max(ahead, strip[i].at.z - him.z);
                    if (strip[i].water.z > 0 || strip[i + 2].water.z > 0)
                        Assert.That(Mathf.Abs(strip[i].at.y - strip[i + 2].at.y), Is.LessThan(0.41f), "No water hangs down the face of a log");
                }
            }
            TestContext.WriteLine($"Up to {top:F2} m and held back {late:F2} m. The ball at most {jump * 1000:F0} mm a frame, {off * 1000:F0} mm from its place and {sunk * 1000:F0} mm over the ground. The water starts at most {ahead:F2} m ahead of him, and the ball is at most {waits:F2} m along the trail from him while he is held up");
            Assert.That(waits, Is.LessThan(0.45f));
            Assert.That(top, Is.GreaterThan(0.9f), "He was up there");
            Assert.That(late, seed == 49 ? Is.GreaterThan(0.75f) : Is.LessThan(0.01f));
            Assert.That(jump, Is.LessThan(0.3f));
            Assert.That(off, Is.LessThan(0.05f));
            Assert.That(sunk, Is.GreaterThan(-0.05f));
            Assert.That(ahead, Is.LessThan(0.55f));
        }

        /// <summary>
        /// The other checks read what should be drawn. This one looks at the picture beside his body, where there is
        /// water and no drop, with and without the powerups.
        /// </summary>
        [UnityTest]
        public IEnumerator The_camera_sees_the_water()
        {
            yield return Play(204, 84.5);
            Assert.That(game.Session.Sim.OnBelly);
            game.Pause();
            yield return null;
            var lens = game.Chase.Lens;
            var target = new RenderTexture(720, 1564, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            var picture = new Texture2D(720, 1564, TextureFormat.RGBA32, false);
            lens.targetTexture = target;
            var with = Look();
            game.Pickups.enabled = false;
            yield return null;
            var without = Look();
            game.Pickups.enabled = true;
            var (blue, all) = (0, 0);
            var x = game.Ottie.transform.localPosition.x;
            for (var z = -1.7f; z < -1.1f; z += 0.02f)
                for (var side = -0.25f; side <= 0.25f; side += 0.02f)
                {
                    var seen = lens.WorldToViewportPoint(new Vector3(x + side, 0.013f, z));
                    if (seen.x is < 0 or >= 1 || seen.y is < 0 or >= 1) continue;
                    var i = (int)(seen.y * 1564) * 720 + (int)(seen.x * 720);
                    all++;
                    if (with[i].b - without[i].b > 8) blue++;
                }
            TestContext.WriteLine($"{blue} of {all} points behind him are bluer");
            Assert.That(all, Is.GreaterThan(200));
            Assert.That(blue, Is.GreaterThan(all / 2));
            lens.targetTexture = null;
            target.Release();

            Color32[] Look()
            {
                lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 720, 1564), 0, 0);
                RenderTexture.active = null;
                return picture.GetPixels32();
            }
        }

        /// <summary>No joint may change speed at once when he goes down, while he slides and when he gets up.</summary>
        [UnityTest]
        public IEnumerator He_goes_down_and_up_without_a_snap([Values(46, 204, 405)] int seed)
        {
            yield return Play(seed, seed == 46 ? 83.5 : seed == 204 ? 82 : 83);
            var (sim, body) = (game.Session.Sim, game.Ottie.Body);
            while (!sim.OnBelly) yield return null;
            Vector3[] one = null, two = null;
            var (most, tip, where) = (0f, 0f, "");
            while (sim.OnBelly || Since(sim.BellySince + sim.Belly.Ticks) < 0.7)
            {
                yield return null;
                var side = Vector3.right * game.Ottie.transform.position.x;
                var now = Enumerable.Range(0, body.Info.bones.Length).Select(i => body.Place.MultiplyPoint3x4(body.Carry(i, body.Motion.Head(i))) - side).ToArray();
                for (var i = 0; two != null && i < now.Length; i++)
                {
                    var name = body.Info.bones[i];
                    var change = (now[i] - 2 * one[i] + two[i]).magnitude;
                    // A foot has to catch the ground, so it is judged against the speed that has.
                    if (name.Contains("Foot") || name.Contains("Toes")) change *= 8 / (float)sim.Speed();
                    if (name == "DEF-Tail 06") tip = Mathf.Max(tip, change);
                    else if (change > most) (most, where) = (change, $"{name} at {game.Session.Time:F2} s in {game.Ottie.Moves.Now}");
                }
                (two, one) = (one, now);
            }
            TestContext.WriteLine($"Sharpest change {most * 1000:F0} mm a frame, {where}. The tip of his tail {tip * 1000:F0} mm");
            Assert.That(most, Is.LessThan(0.2f), where);
            Assert.That(tip, Is.LessThan(0.25f), "The tip of his tail");
        }

        [UnityTest]
        public IEnumerator A_pause_stops_the_slide_and_the_ball()
        {
            foreach (var (from, name) in new[] { (57.2, "the ball"), (85.05, "the slide") })
            {
                yield return Play(204, from);
                game.Pause();
                yield return null;
                var held = (game.Pickups.Ball, game.Pickups.Water, game.Pickups.Drops, game.Pickups.Glints.Count, game.Luna.At);
                var flying = game.Hazards.Active.Where(a => a.view.Knocked >= 0).Select(a => a.view.transform.position).ToArray();
                Assert.That(name == "the ball" ? held.Ball.w > 0 : held.Water > 0 && held.Drops > 0 && flying.Length > 0, name);
                for (var i = 0; i < 60; i++) yield return null;
                Assert.That((game.Pickups.Ball, game.Pickups.Water, game.Pickups.Drops, game.Pickups.Glints.Count, game.Luna.At), Is.EqualTo(held), name);
                Assert.That(game.Hazards.Active.Where(a => a.view.Knocked >= 0).Select(a => a.view.transform.position), Is.EqualTo(flying), name);
            }
        }

        /// <summary>The clock of the run stops at the tag, and nothing of a powerup may hang in the air with it.</summary>
        [UnityTest]
        public IEnumerator The_ball_is_gone_by_the_soonest_tag()
        {
            yield return Launch();
            game.RunOn(new Trail(121));
            // The pilot gets forty rows wrong in a row at top speed. Nowhere else can a tag follow the ball so soon.
            game.Autopilot(false, Enumerable.Range(257, 40).ToArray());
            Time.captureDeltaTime = 1 / 20f;
            while (game.Session.Time < 408) yield return null;
            Time.captureDeltaTime = 1 / 60f;
            while (game.Stage != Stage.Caught) yield return null;
            var fooled = game.Session.Chase.Fooled;
            Assert.That(fooled, Is.GreaterThan(0));
            Assert.That(Since(fooled), Is.LessThan(2), "No tag comes much sooner");
            TestContext.WriteLine($"The tag comes {Since(fooled):F2} s after the hit that the ball took");
            while (game.SinceCaught < 1.5f)
            {
                Assert.That(game.Pickups.Ball.w, Is.Zero, $"{game.SinceCaught:F2} s after the tag");
                yield return null;
            }
        }

        /// <summary>The same on the saved runs, where everything is over before the tag, and in the run after it.</summary>
        [UnityTest]
        public IEnumerator Nothing_of_them_is_left_after_the_tag([Values(46, 204, 405)] int seed)
        {
            yield return Play(seed, 80);
            Time.captureDeltaTime = 1 / 20f;
            while (game.Stage != Stage.Caught) yield return null;
            while (game.SinceCaught < 1) yield return null;
            Assert.That((game.Pickups.Water, game.Pickups.Drops, game.Pickups.Ball.w), Is.EqualTo((0, 0, 0f)));
            Assert.That(game.Hazards.Active.All(a => a.view.Knocked < 0 || a.view.Alpha <= 0));
            game.Retry();
            yield return null;
            Assert.That((game.Pickups.Water, game.Pickups.Drops, game.Pickups.Ball.w), Is.EqualTo((0, 0, 0f)), "A new run starts clean");
            Assert.That(game.Hazards.Active.All(a => a.view.Knocked < 0));
        }
    }
}
