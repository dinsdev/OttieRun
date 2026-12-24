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
    /// <summary>Plays Run.unity with recorded touches and checks what the camera sees.</summary>
    public class SceneTests
    {
        const float Portrait = 9 / 16f, Phone = 1206 / 2622f;
        RunGame game;

        IEnumerator Open(float fps)
        {
            Time.captureDeltaTime = 1 / fps;
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            // Game time comes from captureDeltaTime, so the test need not wait for real time.
            Application.targetFrameRate = -1;
            yield return null;
            // The app now opens on the ready screen. These checks are about movement.
            game.Practise();
        }

        [TearDown]
        public void Slow() => Time.captureDeltaTime = 0;

        List<TouchSample> Practice() => Trace.Read(game.Practice.text);

        [UnityTest]
        public IEnumerator The_same_touches_give_the_same_run_at_30_and_60_fps()
        {
            var runs = new Dictionary<int, string[]>();
            foreach (var fps in new[] { 30, 60 })
            {
                yield return Open(fps);
                game.Replay(Practice());
                while (game.Session.Time < 28.9) yield return null;
                runs[fps] = game.Session.Sim.Events.Where(e => e.Tick < 3460).Select(e => e.ToString()).ToArray();
                if (Environment.GetEnvironmentVariable("OTTIE_OUT") is string folder)
                    File.WriteAllLines(Path.Combine(folder, $"events-{fps}fps.csv"), runs[fps]);
            }
            Assert.That(runs[30], Is.EqualTo(runs[60]));
            Assert.That(runs[60].Count(e => e.Contains("Hit")), Is.EqualTo(3));
        }

        [Serializable] class Views { public View[] views; }
        [Serializable] class View { public string stop; public int lane; public Seen[] hazards; }
        [Serializable] class Seen { public string kind; public int lane; public float ahead, left, right, bottom, top; }

        [UnityTest]
        public IEnumerator The_camera_matches_the_Blender_views()
        {
            yield return Open(60);
            var file = Path.Combine(Application.dataPath, "Tests/PlayMode/BlenderFraming.json");
            var views = JsonUtility.FromJson<Views>(File.ReadAllText(file)).views;
            game.enabled = false;
            var lens = game.Chase.Lens;
            lens.aspect = Portrait;
            float worst = 0;
            foreach (var view in views)
            {
                game.Chase.Follow(view.lane * 2, 0, 10);
                foreach (var seen in view.hazards)
                {
                    var size = game.Settings.Move.Size((Hazard)Enum.Parse(typeof(Hazard), seen.kind));
                    var at = new Bounds(new Vector3(seen.lane * 2, (float)size.Height / 2, seen.ahead),
                        new Vector3((float)size.Width, (float)size.Height, (float)size.Depth));
                    var box = Seen01(lens, at);
                    foreach (var off in new[] { box.xMin - seen.left, box.xMax - seen.right, box.yMin - seen.bottom, box.yMax - seen.top })
                        worst = Mathf.Max(worst, Mathf.Abs(off));
                }
            }
            TestContext.WriteLine($"{views.Length} views, {views.Sum(v => v.hazards.Length)} obstacles, worst edge {worst * 100:F2}% of the picture");
            Assert.That(views.Length, Is.EqualTo(15));
            Assert.That(worst, Is.LessThan(0.01f));
        }

        [UnityTest]
        public IEnumerator Ottie_stays_in_frame_through_the_fastest_lane_changes()
        {
            // The saved delay has to pass. The others show how much room there is to change it.
            yield return Open(60);
            var saved = game.Settings.FollowDelay;
            foreach (var delay in new[] { saved, 0, 0.06f, 0.09f, 0.12f })
            foreach (var aspect in new[] { Portrait, Phone })
            {
                yield return Open(60);
                game.Settings.FollowDelay = delay;
                game.Chase.Lens.aspect = aspect;
                float least = 1f, tip = 1f;
                // Out to the left, then two lanes across and two back as fast as two swipes allow.
                foreach (var (swipe, frames) in new[]
                    { (Swipe.Left, 30), (Swipe.Right, 1), (Swipe.Right, 40), (Swipe.Left, 1), (Swipe.Left, 40) })
                {
                    game.Session.Add(swipe, game.Session.Time);
                    yield return Watch(frames);
                }
                game.Settings.FollowDelay = saved;
                TestContext.WriteLine($"Delay {delay:F2} s, aspect {aspect:F3}: smallest margin {least * 100:F1}%, with his whole tail {tip * 100:F1}%");
                if (delay == saved) Assert.That(least, Is.GreaterThan(0.03f), $"Aspect {aspect}");
                if (delay == saved) Assert.That(tip, Is.GreaterThan(0), $"The tip of his tail, aspect {aspect}");

                IEnumerator Watch(int frames)
                {
                    for (var i = 0; i < frames; i++)
                    {
                        yield return null;
                        // The film Ottie with fur, 0.928 m wide and 1.195 m tall.
                        var at = game.Ottie.transform.position;
                        var box = Seen01(game.Chase.Lens, new Bounds(at + Vector3.up * 0.5975f, new Vector3(0.928f, 1.195f, 0.5f)));
                        least = Mathf.Min(least, box.xMin, 1 - box.xMax, box.yMin);
                        if (delay != saved) continue;
                        var seen = Drawn.Seen(game.Chase.Lens, game.Ottie.Body, 2);
                        tip = Mathf.Min(tip, seen.xMin, 1 - seen.xMax);
                    }
                }
            }
        }

        [UnityTest]
        public IEnumerator Nothing_he_passed_hides_him_and_hazards_are_reused()
        {
            yield return Open(60);
            game.Replay(Practice());
            int frames = 0, behind = 0, hidden = 0, streak = 0, longest = 0, most = 0;
            // One full set is made before the run.
            var made = game.Hazards.transform.childCount;
            while (game.Session.Time < 28.9)
            {
                yield return null;
                frames++;
                most = Mathf.Max(most, game.Hazards.transform.childCount);
                var x = game.Ottie.transform.position.x;
                var blocked = false;
                foreach (var (_, z, view) in game.Hazards.Active)
                    blocked |= game.Hazards.Hides(view, z, x, game.Chase.X) && view.Alpha > 0.5f;
                if (game.Hazards.Active.Any(a => game.Hazards.Hides(a.view, a.z, x, game.Chase.X))) behind++;
                if (blocked) hidden++;
                streak = blocked ? streak + 1 : 0;
                longest = Mathf.Max(longest, streak);
            }
            TestContext.WriteLine($"{frames} frames, {behind} with something in the way, {hidden} before it had faded, at most {longest} in a row, {most} hazards made");
            Assert.That(longest, Is.LessThanOrEqualTo(4));
            Assert.That(most, Is.EqualTo(made), "None are made during the run");
            var kinds = new[] { Hazard.Trunk, Hazard.Log, Hazard.Branch, Hazard.Boulder };
            Assert.That(made, Is.EqualTo(kinds.Sum(HazardField.Enough) + HazardField.EnoughLogs));
        }

        static Rect Seen01(Camera lens, Bounds b)
        {
            Vector2 min = Vector2.positiveInfinity, max = Vector2.negativeInfinity;
            for (var i = 0; i < 8; i++)
            {
                var corner = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1));
                Vector2 p = lens.WorldToViewportPoint(corner);
                min = Vector2.Min(min, p);
                max = Vector2.Max(max, p);
            }
            return Rect.MinMaxRect(min.x, min.y, max.x, max.y);
        }
    }
}
