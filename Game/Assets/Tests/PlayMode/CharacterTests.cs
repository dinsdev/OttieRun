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
    /// The finished characters on their own. Most checks read back the points the graphics chip
    /// posed, so they cover the files, the joints and the shader together.
    /// </summary>
    public class CharacterTests
    {
        RunGame game;

        IEnumerator Launch()
        {
            Drawn.Forget();
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        /// <summary>Leave nothing running. The touch tests that follow start with their own devices.</summary>
        [UnityTearDown]
        public IEnumerator End()
        {
            Time.captureDeltaTime = 0;
            foreach (var root in SceneManager.GetActiveScene().GetRootGameObjects())
                if (root.GetComponentInChildren<RunGame>() != null) UnityEngine.Object.Destroy(root);
            yield return null;
        }

        ActorBody[] Both => new[] { game.Ottie.Body, game.Luna.Body };

        /// <summary>Stand a character at the origin in one pose of one clip, without its own path.</summary>
        static ActorPose Stand(ActorBody body, string clip, float frame, bool mirror = false)
        {
            var pose = new ActorPose(body.Info);
            body.Motion.Sample(body.Info.Clip(clip), frame, mirror, pose);
            pose.Root = Vector3.zero;
            pose.Yaw = 0;
            body.CloseUp = 0;
            body.Draw(pose, Vector3.zero, 0, 0, 0, 0);
            return pose;
        }

        [UnityTest]
        public IEnumerator Every_joint_lands_where_Blender_put_it()
        {
            yield return Launch();
            foreach (var body in Both)
            {
                var info = body.Info;
                var rows = body.Data.motion.GetData<float>().ToArray();
                var width = info.bones.Length * 8 + info.shapes.Length + 4;
                var pose = new ActorPose(info);
                var turns = new Quaternion[info.bones.Length];
                var shifts = new Vector3[info.bones.Length];
                float worst = 0;
                foreach (var clip in info.clips)
                    for (var f = 0; f < clip.frames; f += 3)
                    {
                        body.Motion.Sample(clip, f, false, pose);
                        body.Motion.Carry(pose, turns, shifts);
                        for (var b = 0; b < info.bones.Length; b++)
                        {
                            var k = (clip.start + f) * width + b * 8;
                            var q = new Quaternion(rows[k], rows[k + 1], rows[k + 2], rows[k + 3]);
                            // A point off the joint shows a wrong turn as well as a wrong place.
                            var point = body.Motion.Head(b) + new Vector3(0.05f, 0.05f, 0.05f);
                            var there = q * point + new Vector3(rows[k + 4], rows[k + 5], rows[k + 6]);
                            worst = Mathf.Max(worst, (turns[b] * point + shifts[b] - there).magnitude);
                        }
                    }
                TestContext.WriteLine($"{info.name}: worst joint {worst * 1000:F3} mm over {info.clips.Length} clips");
                Assert.That(worst, Is.LessThan(0.0005f));
            }
        }

        /// <summary>The other side of a clip is its exact mirror image, even where the body rests unevenly.</summary>
        [UnityTest]
        public IEnumerator The_mirror_swaps_left_and_right()
        {
            yield return Launch();
            foreach (var body in Both)
            {
                var info = body.Info;
                ActorPose plain = new ActorPose(info), flipped = new ActorPose(info);
                Vector3[] a = new Vector3[info.bones.Length], b = new Vector3[a.Length];
                Quaternion[] p = new Quaternion[a.Length], q = new Quaternion[a.Length];
                float worst = 0;
                foreach (var clip in info.clips)
                    for (var f = 0; f <= clip.frames; f += 7)
                    {
                        body.Motion.Sample(clip, f, false, plain);
                        body.Motion.Sample(clip, f, true, flipped);
                        Assert.That(flipped.Root.x, Is.EqualTo(-plain.Root.x).Within(1e-5f));
                        Assert.That(flipped.Yaw, Is.EqualTo(-plain.Yaw).Within(1e-5f));
                        body.Motion.Carry(plain, p, a);
                        body.Motion.Carry(flipped, q, b);
                        for (var i = 0; i < a.Length; i++)
                        {
                            var other = info.mirrorBones[i];
                            var here = q[i] * body.Motion.Head(i) + b[i];
                            var there = p[other] * body.Motion.Head(other) + a[other];
                            worst = Mathf.Max(worst, (here - new Vector3(-there.x, there.y, there.z)).magnitude);
                        }
                    }
                TestContext.WriteLine($"{info.name}: worst joint {worst * 1000:F3} mm from its mirror image");
                Assert.That(worst, Is.LessThan(0.001f));
            }
        }

        /// <summary>
        /// While a foot is down it has to slide back exactly as fast as the trail does. It takes
        /// the points that stay within a few millimeters of the ground for two frames.
        /// </summary>
        [UnityTest]
        public IEnumerator Feet_stay_planted_at_running_speed()
        {
            yield return Launch();
            foreach (var body in Both)
            {
                var run = body.Info.Clip("Run");
                List<Vector3> before = null;
                var slips = new List<float>();
                float lowest = 0;
                int grounded = 0;
                for (var f = 0; f <= run.frames; f++)
                {
                    Stand(body, "Run", f);
                    var now = Points(body);
                    lowest = Mathf.Min(lowest, now.Min(p => p.y));
                    if (before != null)
                    {
                        var down = Enumerable.Range(0, now.Count).Where(i => now[i].y < 0.004f && before[i].y < 0.004f).ToArray();
                        if (down.Length > 8)
                        {
                            grounded++;
                            // Meters over the ground in this frame, for the middle of the sole.
                            slips.Add(Median(down.Select(i => now[i].z - before[i].z + 8f / 60)));
                        }
                    }
                    before = now;
                }
                TestContext.WriteLine($"{body.Info.name}: {grounded} of {run.frames} frames with a foot down, slip up to "
                    + $"{slips.Max(Mathf.Abs) * 1000:F1} mm a frame, {slips.Average() * 1000:F1} mm on average, lowest point {lowest * 1000:F1} mm");
                Assert.That(grounded, Is.GreaterThanOrEqualTo(4));
                Assert.That(slips.Max(Mathf.Abs), Is.LessThan(0.012f));
                Assert.That(Mathf.Abs(slips.Average()), Is.LessThan(0.004f));
                Assert.That(lowest, Is.GreaterThan(-0.010f));
            }
        }

        /// <summary>
        /// The same in the running game, from the slowest to the fastest. The run is watched 240 times a
        /// second, first for him and then for her on his heels. A sole that is down has to go back with
        /// the ground. Toes drag a little as a foot lands and rolls off in the approved clips too. That may
        /// grow no more than the speed does. And the legs may not hurry.
        /// </summary>
        [UnityTest]
        public IEnumerator Feet_hold_the_ground_in_the_run()
        {
            yield return Launch();
            const Hazard T = Hazard.Trunk;
            var made = new Dictionary<string, (double drag, double rate)>();
            foreach (var speed in Paces())
            {
                Time.captureDeltaTime = 1 / 60f;
                game.RunOn(new Course(100000, new Row(speed * 3, T, T, T)) { Pace = new Pace(speed, speed, 0) });
                foreach (var body in Both)
                {
                    // The first row is the hit that brings her close. She has settled in behind him a second later.
                    var from = body == game.Ottie.Body ? 1.3 : 4.2;
                    Time.captureDeltaTime = 1 / 60f;
                    yield return Until(() => game.Session.Time >= from);
                    Time.captureDeltaTime = 1 / 240f;
                    yield return null;
                    List<Vector3> before = null;
                    var steps = new List<(double time, int points, float slip)>();
                    double at = 0;
                    while (game.Session.Time < from + 1.6)
                    {
                        yield return null;
                        var now = Points(body);
                        var meters = game.Session.Sim.Distance(game.Session.Ahead);
                        if (before != null)
                        {
                            var down = Enumerable.Range(0, now.Count).Where(i => now[i].y < 0.004f && before[i].y < 0.004f).ToArray();
                            steps.Add((game.Session.Time, down.Length, down.Length == 0 ? 0
                                : Median(down.Select(i => now[i].z - before[i].z + (float)(meters - at)))));
                        }
                        (before, at) = (now, meters);
                    }
                    // A foot is down when a good part of a sole is, and has been for a moment and stays for one.
                    var sole = steps.Max(s => s.points) * 0.4f;
                    bool Down(int i) => i >= 0 && i < steps.Count && steps[i].points > sole;
                    var slips = steps.Where((s, i) => Down(i - 1) && Down(i) && Down(i + 1)).Select(s => s.slip).ToArray();
                    var falls = steps.Skip(1).Where((s, i) => s.points > sole && steps[i].points <= sole).Select(s => s.time).ToArray();
                    Assert.That(sole, Is.GreaterThan(10));
                    Assert.That(falls.Length, Is.GreaterThan(2));
                    // The faster he runs, the shorter a foot is down. Two looks at each is still enough to judge it.
                    Assert.That(slips.Length, Is.GreaterThanOrEqualTo(falls.Length * 2));
                    // Her paws come down in groups that split as they spread, so her strides are counted instead.
                    var rate = body == game.Ottie.Body ? (falls.Length - 1) / (falls[^1] - falls[0])
                        : 1 / body.Motion.Ends(body.Info.Clip("Run"), 0, 0, _ => speed);
                    // Everything that touches, by how much of the sole does, over whole footfalls.
                    var drag = steps.Where(s => s.time >= falls[0] && s.time < falls[^1])
                        .Sum(s => Mathf.Abs(s.slip) * s.points) / (sole / 0.4f) / (falls.Length - 1);
                    // As in the check of the clips, for every 60th of a second.
                    TestContext.WriteLine($"{body.Info.name} at {speed} m/s: slips up to {slips.Max(Mathf.Abs) * 4000:F1} mm for each 60th of a second "
                        + $"with a foot down, {slips.Average() * 4000:F1} mm on average. Landing and rolling off drag {drag * 1000:F1} mm "
                        + $"a footfall. {rate:F2} {(body == game.Ottie.Body ? "steps" : "strides")} a second");
                    Assert.That(slips.Max(Mathf.Abs) * 4, Is.LessThan(0.012f));
                    Assert.That(Mathf.Abs(slips.Average()) * 4, Is.LessThan(0.004f));
                    if (speed == 8) made[body.Info.name] = (drag, rate);
                    var (slow, usual) = made[body.Info.name];
                    Assert.That(drag, Is.LessThanOrEqualTo(slow * speed / 8 * 1.1 + 0.002), "Drags more than the speed explains");
                    // Up to 13 m/s hers go a quarter faster than at the start. Behind him only her head and back
                    // are in the picture, so nobody sees them hurry.
                    Assert.That(rate, Is.LessThanOrEqualTo(usual * (body == game.Ottie.Body ? 1.2 : 1.26)), "Hurried legs");
                }
            }
        }

        // Two more between the old top speed and the new one.
        static IEnumerable<double> Paces() => Drawn.Speeds.Concat(new[] { 9.5, 12 }).OrderBy(v => v);

        static List<Vector3> Points(ActorBody body) => new[] { body.Shown.Fur, body.Shown.Bare }
            .SelectMany(part => Drawn.Rows(part).Where((_, i) => i % 4 == 0)).Select(p => body.Place.MultiplyPoint3x4(p)).ToList();

        static float Median(IEnumerable<float> all)
        {
            var list = all.OrderBy(v => v).ToArray();
            return list[list.Length / 2];
        }

        /// <summary>A loop may not jump where it starts over.</summary>
        [UnityTest]
        public IEnumerator Loops_close_without_a_jump()
        {
            yield return Launch();
            foreach (var body in Both)
                foreach (var clip in body.Info.clips.Where(c => c.loop))
                {
                    var steps = new List<float>();
                    Vector3[] before = null;
                    for (var f = -2; f < clip.frames; f++)
                    {
                        Stand(body, clip.name, f);
                        var now = Joints(body);
                        if (before != null) steps.Add(now.Zip(before, (a, b) => (a - b).magnitude).Max());
                        before = now;
                    }
                    // The first two steps cross the seam.
                    var (seam, most) = (Mathf.Max(steps[0], steps[1]), steps.Skip(2).Max());
                    TestContext.WriteLine($"{body.Info.name} {clip.name}: {seam * 1000:F1} mm at the seam, at most {most * 1000:F1} mm elsewhere");
                    Assert.That(seam, Is.LessThan(most * 1.1f));
                }
        }

        static Vector3[] Joints(ActorBody body) => Enumerable.Range(0, body.Info.bones.Length)
            .Select(i => body.Place.MultiplyPoint3x4(body.Carry(i, body.Motion.Head(i)))).ToArray();

        /// <summary>The slide folds him under a branch without leaving his tail or glasses behind.</summary>
        [UnityTest]
        public IEnumerator Tail_and_glasses_stay_attached_through_the_slide()
        {
            yield return Launch();
            var body = game.Ottie.Body;
            var info = body.Info;
            var tail = Enumerable.Range(0, info.bones.Length).Where(i => info.bones[i].Contains("Tail")).ToArray();
            Assert.That(tail.Length, Is.GreaterThan(3));
            Stand(body, "Slide", 0);
            // The frames of the glasses are the painted points that sit well in front of the head.
            var still = Drawn.Rows(body.Shown.Bare, rest: true);
            var head = info.head;
            var worn = Enumerable.Range(0, body.Shown.Bare.Rows).Where(i => Weight(body.Data.far, i, head) > 0.999f
                && still[i * 4 + 2].z < 0.09f && still[i * 4].y < ActorInfo.Point(info.ball).y - 0.02f).ToArray();
            Assert.That(worn.Length, Is.GreaterThan(100));
            float loose = 0, apart = 0, step = 0;
            Vector3[] before = null;
            for (var f = 0; f <= info.Clip("Slide").frames; f++)
            {
                Stand(body, "Slide", f);
                var now = Drawn.Rows(body.Shown.Bare);
                loose = Mathf.Max(loose, worn.Max(i => (body.Carry(head, still[i * 4]) - (Vector3)now[i * 4]).magnitude));
                apart = Mathf.Max(apart, tail.Max(i =>
                    (body.Carry(i, body.Motion.Head(i)) - body.Carry(info.parents[i], body.Motion.Head(i))).magnitude));
                var joints = tail.Select(i => body.Carry(i, body.Motion.Head(i))).ToArray();
                if (before != null) step = Mathf.Max(step, joints.Zip(before, (a, b) => (a - b).magnitude).Max());
                before = joints;
            }
            TestContext.WriteLine($"{worn.Length} points of the glasses drift {loose * 1000:F3} mm from the head. "
                + $"{tail.Length} tail joints open {apart * 1000:F3} mm and move at most {step * 1000:F0} mm in one frame of the clip");
            Assert.That(loose, Is.LessThan(0.0005f));
            Assert.That(apart, Is.LessThan(0.002f));
        }

        /// <summary>How much of a painted point follows one joint, read from the file.</summary>
        static float Weight(TextAsset file, int row, int bone)
        {
            var bytes = file.GetData<byte>();
            var head = bytes.GetSubArray(0, 64).Reinterpret<uint>(1);
            int wide = (int)head[1], size = wide == 8 ? 28 : 16;
            var at = 64 + (int)head[2] * (64 + size) + (int)head[3] * 4 + (int)head[10] * 32
                + (int)head[4] * 64 + (int)head[5] * 4 + row * size;
            // Lids, brows and lips also move on their own.
            if (bytes[at + size - 4] % 32 > 0) return 0;
            float sum = 0;
            for (var i = 0; i < wide; i++)
                if (bytes[at + i] == bone) sum += (bytes[at + wide + i * 2] | bytes[at + wide + i * 2 + 1] << 8) / 65535f;
            return sum;
        }

        /// <summary>What is drawn has to agree with what the simulation counts as a hit.</summary>
        [UnityTest]
        public IEnumerator He_is_drawn_over_the_logs_and_under_the_branches()
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            game.Replay(Trace.Read(game.Practice.text));
            float over = 1, top = 0, sunk = 0, brushed = 0;
            int airborne = 0, low = 0;
            string when = "", tail = "";
            while (game.Session.Time < 28)
            {
                yield return null;
                var sim = game.Session.Sim;
                var ahead = game.Session.Ahead;
                var ys = Drawn.Points(game.Ottie.Body, 4).Select(p => p.y).ToArray();
                // Which part of him is lowest, by the nearest joint.
                if (ys.Min() < Mathf.Min(sunk, brushed))
                {
                    var body = game.Ottie.Body;
                    var lowest = Drawn.Points(body, 4).OrderBy(p => p.y).First();
                    var near = Joints(body).Select((p, i) => (far: (p - lowest).magnitude, name: body.Info.bones[i])).Min().name;
                    if (near.Contains("Tail")) (brushed, tail) = (ys.Min(), $"{game.Ottie.Moves.Now} at {game.Session.Time:F2} s");
                    else (sunk, when) = (ys.Min(), $"{near} in {game.Ottie.Moves.Now} at {game.Session.Time:F2} s");
                }
                var lift = (float)sim.Lift(ahead);
                if (lift > 0.02f)
                {
                    airborne++;
                    over = Mathf.Min(over, ys.Min() - lift);
                }
                if (sim.Low(ahead) < 0.99) continue;
                low++;
                top = Mathf.Max(top, ys.Max());
            }
            TestContext.WriteLine($"{airborne} frames in the air, feet at least {over * 1000:F1} mm above the simulated height. "
                + $"{low} low frames, top at most {top:F3} m. Never more than {-sunk * 1000:F1} mm into the ground, {when}. The tail brushes {-brushed * 1000:F1} mm in, {tail}");
            Assert.That(airborne, Is.GreaterThan(60));
            Assert.That(low, Is.GreaterThan(60));
            Assert.That(over, Is.GreaterThan(-0.03f));
            Assert.That(top, Is.LessThan(1.0f), "Under the branch");
            Assert.That(sunk, Is.GreaterThan(-0.02f));
            Assert.That(brushed, Is.GreaterThan(-0.02f), "His tail");
        }

        /// <summary>Every change of clip in a long messy run, at the speed the player sees it.</summary>
        [UnityTest]
        public IEnumerator Nothing_snaps_when_the_clips_change([Values(false, true)] bool flatOut)
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            // The tip of his tail counts by itself, so that it can not hide what another joint does.
            const string Tip = "DEF-Tail 06";
            var moves = new Dictionary<(string clip, bool tip), (float step, float time, string joint)>();
            foreach (var seed in new[] { 1, 3, 7, 9, 12, 22, 28, 29 })
            {
                game.RunOn(new Trail((uint)seed, flatOut ? Drawn.FlatOut : new Challenge()));
                game.Autopilot(false, 1, 9);
                yield return Until(() => game.Session.Time > 0.1);
                Vector3[] one = null, two = null;
                while (game.Stage == Stage.Running && game.Session.Time < 26)
                {
                    yield return null;
                    // The simulation moves him sideways. Only what the clips add is judged here.
                    var side = Vector3.right * game.Ottie.transform.position.x;
                    var now = Joints(game.Ottie.Body).Select(p => p - side).ToArray();
                    if (two != null)
                    {
                        // How sharply any joint changes speed, in meters a frame, frame to frame. A foot
                        // has to catch the ground, so only a foot is judged against the speed that has.
                        var ground = 8 / (float)game.Session.Sim.Speed();
                        var clip = game.Ottie.Moves.Now;
                        for (var i = 0; i < now.Length; i++)
                        {
                            var name = game.Ottie.Body.Info.bones[i];
                            var change = (now[i] - 2 * one[i] + two[i]).magnitude;
                            if (name.Contains("Foot") || name.Contains("Toes")) change *= ground;
                            if (!moves.TryGetValue((clip, name == Tip), out var most) || change > most.step)
                                moves[(clip, name == Tip)] = (change, (float)game.Session.Time, name);
                        }
                    }
                    (two, one) = (one, now);
                }
            }
            foreach (var ((clip, _), most) in moves.OrderBy(m => m.Key))
                TestContext.WriteLine($"{clip}: sharpest change {most.step * 1000:F0} mm a frame at {most.time:F2} s, {most.joint}");
            Assert.That(moves.Keys.Where(k => k.tip).Select(k => k.clip), Is.SupersetOf(new[] { "Run", "Dodge left", "Dodge right", "Jump", "Landing", "Slide", "Trip" }));
            // His tail swings with his steps, and those are quickest at 13 m/s. In one dodge its tip does a little more.
            foreach (var ((clip, tip), most) in moves) Assert.That(most.step, Is.LessThan(tip && clip == "Dodge left" ? 0.21f : 0.2f), $"{most.joint}, {clip}");
        }

        static IEnumerator Until(Func<bool> done)
        {
            var end = Time.time + 60;
            while (!done())
            {
                Assert.That(Time.time, Is.LessThan(end), "Took too long");
                yield return null;
            }
        }

        /// <summary>How sharply any joint changes speed from one frame to the next, in meters a frame.</summary>
        sealed class Jolt
        {
            readonly ActorBody body;
            readonly Transform beside;
            Vector3[] one, two;
            public float Most { get; private set; }
            public string Where { get; private set; } = "";

            /// <summary>What the simulation does sideways is not the clips' doing, so it is left out.</summary>
            public Jolt(ActorBody body, Transform beside = null) => (this.body, this.beside) = (body, beside);

            public void Look(float time)
            {
                var side = beside != null ? Vector3.right * beside.position.x : Vector3.zero;
                var now = Joints(body).Select(p => p - side).ToArray();
                if (two != null)
                    for (var i = 0; i < now.Length; i++)
                        if ((now[i] - 2 * one[i] + two[i]).magnitude is var change && change > Most)
                            (Most, Where) = (change, $"{body.Info.bones[i]} at {time:F2} s");
                (two, one) = (one, now);
            }

            public override string ToString() => $"{Most * 1000:F0} mm a frame, {Where}";
        }

        /// <summary>The tap can come at any moment of the wait. Both of them leave without a jerk.</summary>
        [UnityTest]
        public IEnumerator The_opening_does_not_snap()
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            foreach (var wait in new[] { 0.3f, 1.9f, 3.4f, 4.4f, 5.2f, 6.6f })
            {
                game.FixedSeed = 1;
                game.Open();
                Jolt his = new Jolt(game.Ottie.Body, game.Ottie.transform), hers = new Jolt(game.Luna.Body);
                var before = 0f;
                for (var time = 0f; time < wait + 1.6f; time += 1 / 60f)
                {
                    if (game.Stage == Stage.Ready && time >= wait)
                    {
                        before = Mathf.Max(his.Most, hers.Most);
                        game.Primary();
                    }
                    yield return null;
                    his.Look(time - wait);
                    if (game.Luna.Shown) hers.Look(time - wait);
                }
                TestContext.WriteLine($"Tap at {wait:F1} s: {before * 1000:F0} mm while waiting. Ottie {his}. Luna {hers}");
                Assert.That(before, Is.LessThan(0.05f));
                Assert.That(his.Most, Is.LessThan(0.2f));
                Assert.That(hers.Most, Is.LessThan(0.2f));
            }
        }

        /// <summary>How far the paw presses into his fur, and how sharply she moves, in the approved clips alone.</summary>
        static (float pressed, float sharp) Approved(ActorBody luna, ActorBody ottie)
        {
            Clip pat = luna.Info.Clip("Tag"), patted = ottie.Info.Clip("Tag");
            ActorPose hers = new ActorPose(luna.Info), his = new ActorPose(ottie.Info);
            luna.CloseUp = ottie.CloseUp = 0;
            var jolt = new Jolt(luna);
            var pressed = 0f;
            for (var f = 0; f < pat.frames; f++)
            {
                luna.Motion.Sample(pat, f, false, hers);
                luna.Draw(hers, Vector3.zero, 0, 0, 0, 0);
                jolt.Look(f / 60f);
                if (f is < 21 or > 30) continue;
                ottie.Motion.Sample(patted, f - 21, false, his);
                his.Root = Vector3.zero;
                ottie.Draw(his, Vector3.zero, 0, 0, 0, 0);
                pressed = Mathf.Min(pressed, Gap(luna, ottie));
            }
            return (pressed, jolt.Most);
        }

        /// <summary>A full row after 3 seconds and one obstacle after 6, at one speed all the way.</summary>
        static Course Two(double speed, int lane, Hazard second)
        {
            const Hazard T = Hazard.Trunk, o = Hazard.None;
            return new Course(speed * 50, new Row(speed * 3, T, T, T),
                new Row(speed * 6, lane == -1 ? second : o, lane == 0 ? second : o, lane == 1 ? second : o))
            {
                Pace = new Pace(speed, speed, 0),
            };
        }

        enum Last { Run, Jump, LateJump, Slide, FromLeft, FromRight }

        /// <summary>
        /// The second hit can come while he runs, jumps, slides or has just changed lanes. Every
        /// time the paw meets his coat, presses no deeper than it did in Blender, and nothing jumps.
        /// </summary>
        [UnityTest]
        public IEnumerator The_tag_lands_whatever_he_was_doing([Values(-1, 0, 1)] int lane, [ValueSource(typeof(Drawn), nameof(Drawn.Speeds))] double speed)
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            var (pressed, sharp) = Approved(game.Luna.Body, game.Ottie.Body);
            TestContext.WriteLine($"In Blender the paw presses {-pressed * 1000:F0} mm into his fur and her sharpest move is {sharp * 1000:F0} mm a frame");
            foreach (Last last in Enum.GetValues(typeof(Last)))
            {
                var from = lane + (last == Last.FromLeft ? -1 : last == Last.FromRight ? 1 : 0);
                if (from is < -1 or > 1) continue;
                // A trunk ends a jump or slide from any height. A log only catches him early in a jump.
                var second = last == Last.LateJump ? Hazard.Log : Hazard.Trunk;
                game.RunOn(Two(speed, lane, second));
                if (from != 0) game.Session.Add(from < 0 ? Swipe.Left : Swipe.Right, 0.2);
                switch (last)
                {
                    case Last.Jump: game.Session.Add(Swipe.Up, 5.75); break;
                    case Last.LateJump: game.Session.Add(Swipe.Up, 5.86); break;
                    case Last.Slide: game.Session.Add(Swipe.Down, 5.75); break;
                    case Last.FromLeft: game.Session.Add(Swipe.Right, 5.5); break;
                    case Last.FromRight: game.Session.Add(Swipe.Left, 5.5); break;
                }
                yield return Until(() => game.Session.Time > 5);
                Jolt his = new Jolt(game.Ottie.Body, game.Ottie.transform), hers = new Jolt(game.Luna.Body);
                float since = 0, nearest = 9, deepest = 0, when = 0, tail = 0, tailAt = 0;
                while (since < 4)
                {
                    yield return null;
                    if (game.Stage == Stage.Caught) since += 1 / 60f;
                    his.Look(since);
                    hers.Look(since);
                    if (since is > 0 and < 0.5f)
                    {
                        var inside = -Clearance(Tail(game.Ottie.Body), Coat(game.Luna.Body, 3, null));
                        if (inside > tail) (tail, tailAt) = (inside, since);
                    }
                    if (since is < 0.3f or > 0.5f) continue;
                    var gap = Gap(game.Luna.Body, game.Ottie.Body);
                    if (gap < nearest) (nearest, when) = (gap, since);
                    deepest = Mathf.Min(deepest, gap);
                }
                TestContext.WriteLine($"{last} in lane {lane}: paw {nearest * 1000:F0} mm from his coat, {when:F2} s after the hit. "
                    + $"His tail {tail * 1000:F0} mm into her at {tailAt:F2} s. Ottie {his}. Luna {hers}");
                Assert.That(nearest, Is.LessThan(0.03f), $"{last}");
                Assert.That(deepest, Is.GreaterThan(pressed - 0.01f), $"{last}");
                Assert.That(tail, Is.LessThan(0.02f), $"{last}");
                Assert.That(his.Most, Is.LessThan(0.2f), $"{last}");
                Assert.That(hers.Most, Is.LessThan(sharp * 1.05f), $"{last}");
            }
        }

        /// <summary>
        /// By the time the result drops in, all of him and all of her fit across the glass, on the
        /// narrowest and the widest shape of iPhone. In a side lane his tail used to be cut off.
        /// </summary>
        [UnityTest]
        public IEnumerator The_tag_stays_on_the_glass([Values(-1, 0, 1)] int lane, [Values(0.46f, 0.562f)] float shape,
            [ValueSource(typeof(Drawn), nameof(Drawn.Speeds))] double speed)
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            game.Chase.Lens.aspect = shape;
            game.RunOn(Two(speed, lane, Hazard.Trunk));
            if (lane != 0) game.Session.Add(lane < 0 ? Swipe.Left : Swipe.Right, 0.2);
            yield return Until(() => game.Stage == Stage.Caught);
            // -1 is the left edge of the glass and 1 the right one.
            float left = 9, right = -9, leftAt = 0, rightAt = 0;
            for (var frame = 0; frame < 420; frame++)
            {
                yield return null;
                if (frame < 54 || frame % 6 != 0) continue;
                var lens = game.Chase.Lens;
                var view = lens.projectionMatrix * lens.worldToCameraMatrix;
                foreach (var point in Both.SelectMany(Points))
                {
                    var x = view.MultiplyPoint(point).x;
                    if (x < left) (left, leftAt) = (x, frame / 60f);
                    if (x > right) (right, rightAt) = (x, frame / 60f);
                }
            }
            TestContext.WriteLine($"Lane {lane}, {shape}, {speed} m/s: from {left:F3} at {leftAt:F1} s to {right:F3} at {rightAt:F1} s");
            Assert.That(left, Is.GreaterThan(-0.97f));
            Assert.That(right, Is.LessThan(0.97f));
        }

        /// <summary>Points of the coat and which way they face, near a place if one is given.</summary>
        static (Vector3 at, Vector3 out_)[] Coat(ActorBody body, int skip, Func<Vector3, bool> wanted)
        {
            var all = Drawn.Rows(body.Shown.Fur);
            var list = new List<(Vector3, Vector3)>();
            for (var i = 0; i < all.Length; i += 4 * skip)
            {
                var at = body.Place.MultiplyPoint3x4(all[i]);
                if (wanted == null || wanted(at)) list.Add((at, body.Place.MultiplyVector(all[i + 1]).normalized));
            }
            return list.ToArray();
        }

        /// <summary>Points of his tail, by where they sit on the resting body.</summary>
        static Vector3[] Tail(ActorBody ottie)
        {
            var rest = Drawn.Rows(ottie.Shown.Fur, true);
            var all = Drawn.Rows(ottie.Shown.Fur);
            return Enumerable.Range(0, all.Length / 4).Where(i => i % 6 == 0 && rest[i * 4].y > 0.3f)
                .Select(i => ottie.Place.MultiplyPoint3x4(all[i * 4])).ToArray();
        }

        /// <summary>From some points to the closest part of a coat. Below zero they are inside it.</summary>
        static float Clearance(Vector3[] points, (Vector3 at, Vector3 out_)[] coat)
        {
            var least = 9f;
            foreach (var p in points)
            {
                float best = 0.0225f, signed = 9;      // Only what is within 15 cm matters
                foreach (var (at, way) in coat)
                    if ((p - at).sqrMagnitude is var d && d < best)
                        (best, signed) = (d, Mathf.Sqrt(d) * (Vector3.Dot(p - at, way) < 0 ? -1 : 1));
                least = Mathf.Min(least, signed);
            }
            return least;
        }

        /// <summary>From the nearer front paw to his coat, below zero if it sinks in.</summary>
        static float Gap(ActorBody luna, ActorBody ottie)
        {
            var info = luna.Info;
            var paws = Enumerable.Range(0, 2).Select(i => luna.Place.MultiplyPoint3x4(
                luna.Carry(info.feet[i], ActorInfo.Point(info.feetAt, i)))).ToArray();
            Func<Vector3, bool> Within(float reach) => p => paws.Any(q => (p - q).sqrMagnitude < reach * reach);
            return Clearance(Coat(luna, 4, Within(0.1f)).Select(p => p.at).ToArray(), Coat(ottie, 2, Within(0.25f)));
        }

        [Serializable]
        class Print
        {
            public string name;
            public int bones, clips, triangles, hairs;
            public string chain, looks;
            public float height, width, length;
        }

        /// <summary>
        /// Rig, size and looks as they were when the characters were accepted into the game. Run
        /// it on a project without a Library folder to check a clean import.
        /// </summary>
        [UnityTest]
        public IEnumerator A_clean_import_keeps_the_rigs_scale_and_materials()
        {
            yield return Launch();
            foreach (var body in Both)
            {
                Stand(body, "Idle", 0);
                var points = Drawn.Points(body).ToArray();
                Vector3 min = points.Aggregate(Vector3.Min), max = points.Aggregate(Vector3.Max);
                var level = body.Shown;
                var now = new Print
                {
                    name = body.Info.name, bones = body.Info.bones.Length, clips = body.Info.clips.Length,
                    triangles = (int)(level.Fur.Mesh.GetIndexCount(0) + level.Bare.Mesh.GetIndexCount(0) + level.Eyes.Mesh.GetIndexCount(0)) / 3,
                    hairs = level.Hairs.Rows,
                    chain = string.Join(" ", body.Info.bones.Select((b, i) => $"{b}<{body.Info.parents[i]}")),
                    looks = string.Join(" | ", new[] { level.Fur, level.Bare, level.Eyes, level.Hairs }
                        .SelectMany(p => p.Look.sharedMaterials).Select(m => $"{m.name}:{m.shader.name}:{m.shader.isSupported}")),
                    height = max.y - min.y, width = max.x - min.x, length = max.z - min.z,
                };
                var path = Path.Combine(Application.dataPath, "Tests/PlayMode/Prints", $"{now.name}.json");
                if (Environment.GetEnvironmentVariable("OTTIE_SAVE") != null)
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    File.WriteAllText(path, JsonUtility.ToJson(now, true) + "\n");
                }
                var then = JsonUtility.FromJson<Print>(File.ReadAllText(path));
                TestContext.WriteLine($"{now.name}: {now.bones} joints, {now.clips} clips, {now.triangles} triangles, {now.hairs} hairs, "
                    + $"{now.width:F3} x {now.height:F3} x {now.length:F3} m");
                Assert.That(now.height, Is.EqualTo(then.height).Within(0.001f));
                Assert.That(now.width, Is.EqualTo(then.width).Within(0.001f));
                Assert.That(now.length, Is.EqualTo(then.length).Within(0.001f));
                (now.height, now.width, now.length) = (then.height, then.width, then.length);
                Assert.That(JsonUtility.ToJson(now), Is.EqualTo(JsonUtility.ToJson(then)));
                Assert.That(now.looks, Does.Not.Contain("False").And.Not.Contain("InternalError"));
            }
        }
    }
}
