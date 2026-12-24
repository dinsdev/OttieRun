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
            Assert.That(sunk, Is.GreaterThan(-0.025f));
            Assert.That(brushed, Is.GreaterThan(-0.045f), "Only the fur of his tail");
        }

        /// <summary>Every change of clip in a long messy run, at the speed the player sees it.</summary>
        [UnityTest]
        public IEnumerator Nothing_snaps_when_the_clips_change()
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            var moves = new Dictionary<string, (float step, float time, string joint)>();
            foreach (var seed in new[] { 1, 3, 7, 12, 29 })
            {
                game.FixedSeed = seed;
                game.Retry();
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
                        // How sharply any joint changes speed, in meters a frame, frame to frame.
                        var jolt = 0f;
                        var joint = "";
                        for (var i = 0; i < now.Length; i++)
                            if ((now[i] - 2 * one[i] + two[i]).magnitude is var change && change > jolt)
                                (jolt, joint) = (change, game.Ottie.Body.Info.bones[i]);
                        var clip = game.Ottie.Moves.Now;
                        if (!moves.TryGetValue(clip, out var most) || jolt > most.step) moves[clip] = (jolt, (float)game.Session.Time, joint);
                    }
                    (two, one) = (one, now);
                }
            }
            foreach (var (clip, most) in moves.OrderBy(m => m.Key))
                TestContext.WriteLine($"{clip}: sharpest change {most.step * 1000:F0} mm a frame at {most.time:F2} s, {most.joint}");
            Assert.That(moves.Keys, Is.SupersetOf(new[] { "Run", "Dodge left", "Dodge right", "Jump", "Landing", "Slide", "Trip" }));
            // The simulation has him down four frames after the swipe, so the slide is the one sharp move.
            Assert.That(moves["Slide"].step, Is.LessThan(0.24f));
            Assert.That(moves.Where(m => m.Key != "Slide").Max(m => m.Value.step), Is.LessThan(0.16f));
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

        /// <summary>The paw meets him on either side of the trail, and stays out of him.</summary>
        [UnityTest]
        public IEnumerator The_tag_lands_on_either_side()
        {
            yield return Launch();
            Time.captureDeltaTime = 1 / 60f;
            var sides = new HashSet<int>();
            foreach (var seed in Enumerable.Range(1, 6))
            {
                game.FixedSeed = seed;
                game.Retry();
                game.Autopilot(false, 1 + seed % 3, 2 + seed % 3);
                yield return Until(() => game.Stage == Stage.Caught);
                var side = LunaView.Side((float)game.Session.Sim.X);
                float nearest = 9, at = 0, since = 0;
                while (since < 0.5f)
                {
                    yield return null;
                    since += 1 / 60f;
                    if (since is < 0.3f or > 0.5f) continue;
                    var gap = Gap(game.Luna.Body, game.Ottie.Body);
                    if (gap < nearest) (nearest, at) = (gap, since);
                }
                TestContext.WriteLine($"Seed {seed} at {game.Session.Sim.X:F2} m, side {side}: paw {nearest * 1000:F0} mm from his coat, {at:F2} s after the hit");
                Assert.That(nearest, Is.LessThan(0.03f));
                sides.Add(side);
            }
            Assert.That(sides, Is.EquivalentTo(new[] { -1, 1 }));
        }

        /// <summary>From the nearer front paw to the closest point of his coat.</summary>
        static float Gap(ActorBody luna, ActorBody ottie)
        {
            var info = luna.Info;
            var paws = Enumerable.Range(0, 2).Select(i => luna.Place.MultiplyPoint3x4(
                luna.Carry(info.feet[i], ActorInfo.Point(info.feetAt, i)))).ToArray();
            Vector3[] Near(ActorBody body, float reach, int skip) => Drawn.Rows(body.Shown.Fur)
                .Where((_, i) => i % (4 * skip) == 0).Select(p => body.Place.MultiplyPoint3x4(p))
                .Where(p => paws.Any(q => (p - q).sqrMagnitude < reach * reach)).ToArray();
            Vector3[] fur = Near(luna, 0.1f, 4), coat = Near(ottie, 0.2f, 2);
            var best = 9f;
            foreach (var p in fur)
                foreach (var q in coat) best = Mathf.Min(best, (p - q).sqrMagnitude);
            return Mathf.Sqrt(best);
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
