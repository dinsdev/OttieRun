using System;
using System.Collections;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>
    /// Saves the review pictures. Set OTTIE_OUT to a folder and run with
    /// -testFilter OttieRun.Tests.Recording. It is skipped in normal test runs.
    /// </summary>
    [Explicit]
    public class Recording
    {
        // Part of the run to save, so several copies can work side by side.
        static double From => double.Parse(Environment.GetEnvironmentVariable("OTTIE_FROM") ?? "0");
        static double To => double.Parse(Environment.GetEnvironmentVariable("OTTIE_TO") ?? "28.9");

        [UnityTest, Timeout(600000)]
        public IEnumerator Save_the_practice_run()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            game.Overlay.gameObject.SetActive(false);
            var target = new RenderTexture(720, 1280, 24) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            game.Chase.Lens.enabled = false;
            game.Chase.Lens.Render();
            game.Replay(Trace.Read(game.Practice.text));
            var picture = new Texture2D(720, 1280, TextureFormat.RGB24, false);
            while (game.Session.Time < To)
            {
                yield return null;
                if (game.Session.Time < From) continue;
                game.Chase.Lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 720, 1280), 0, 0);
                RenderTexture.active = null;
                var frame = Mathf.RoundToInt((float)game.Session.Time * 60);
                File.WriteAllBytes(Path.Combine(folder, $"{frame:D4}.jpg"), picture.EncodeToJPG(95));
            }
            Time.captureDeltaTime = 0;
        }

        /// <summary>
        /// The whole loop on one fixed trail. The opening, an escape, a tag, the result and a
        /// retry. Set OTTIE_STEP to save only every so many frames.
        /// </summary>
        [UnityTest, Timeout(900000)]
        public IEnumerator Save_the_chase()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            var step = int.Parse(Environment.GetEnvironmentVariable("OTTIE_STEP") ?? "1");
            var best = Best.Key;
            Best.Key = "recording-best";
            PlayerPrefs.DeleteKey(Best.Key);
            Best.Offer(96);
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            var view = new RenderTexture(720, 1564, 24) { antiAliasing = 4 };
            var words = new RenderTexture(720, 1564, 24);
            game.Chase.Lens.targetTexture = view;
            game.Chase.Lens.enabled = false;
            var panel = game.Overlay.Document.panelSettings;
            panel.targetTexture = words;
            panel.clearColor = true;
            panel.colorClearValue = Color.clear;
            var picture = new Texture2D(720, 1564, TextureFormat.RGBA32, false);
            var over = new Texture2D(720, 1564, TextureFormat.RGBA32, false);
            var frame = 0;
            game.FixedSeed = ChaseSeed;
            game.Open();
            // The first picture after loading has no materials yet.
            game.Chase.Lens.Render();
            yield return null;
            try
            {
                yield return Film(() => frame >= 312);
                game.Primary();
                game.Autopilot(true, EscapeRow, TagRow, TagRow + 1);
                yield return Film(() => game.Stage == Stage.Caught);
                var caught = frame;
                yield return Film(() => frame >= caught + 210);
                File.WriteAllText(Path.Combine(folder, "chase-log.csv"), string.Join("\n",
                    game.Session.Sim.Events.Select(e => $"event,{e}").Prepend(Trace.WriteSeed(game.Trail.Seed))
                        .Append($"meters,{game.Session.Meters}")));
                game.FixedSeed = ChaseSeed + 1;
                game.Primary();
                game.Autopilot(false);
                var again = frame;
                yield return Film(() => frame >= again + 330);
            }
            finally
            {
                panel.targetTexture = null;
                panel.clearColor = false;
                Time.captureDeltaTime = 0;
                PlayerPrefs.DeleteKey(Best.Key);
                Best.Key = best;
            }

            IEnumerator Film(Func<bool> done)
            {
                while (!done())
                {
                    yield return null;
                    if (frame++ % step != 0) continue;
                    game.Chase.Lens.Render();
                    Read(view, picture);
                    Read(words, over);
                    var below = picture.GetPixels32();
                    var above = over.GetPixels32();
                    // The panel saves its color already multiplied by its opacity.
                    for (var i = 0; i < below.Length; i++)
                    {
                        var a = above[i];
                        if (a.a == 0) continue;
                        var clear = 255 - a.a;
                        below[i] = new Color32((byte)Mathf.Min(255, a.r + below[i].r * clear / 255),
                            (byte)Mathf.Min(255, a.g + below[i].g * clear / 255),
                            (byte)Mathf.Min(255, a.b + below[i].b * clear / 255), 255);
                    }
                    picture.SetPixels32(below);
                    File.WriteAllBytes(Path.Combine(folder, $"{frame / step:D4}.jpg"), picture.EncodeToJPG(95));
                }
            }
        }

        // The trail in the review movie, the row he gets wrong first, and the pair that ends the run.
        const int ChaseSeed = 7, EscapeRow = 1, TagRow = 6;

        static void Read(RenderTexture from, Texture2D to)
        {
            RenderTexture.active = from;
            to.ReadPixels(new Rect(0, 0, from.width, from.height), 0, 0);
            RenderTexture.active = null;
        }

        /// <summary>
        /// Single poses from fixed cameras on a plain ground, to lay beside the approved pictures.
        /// OTTIE_POSES lists actor/clip/frame/view, with /mirror after it for the other side.
        /// </summary>
        [UnityTest]
        public IEnumerator Save_poses()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            yield return null;
            game.enabled = false;
            game.Overlay.gameObject.SetActive(false);
            game.Hazards.gameObject.SetActive(false);
            game.Scenery.gameObject.SetActive(false);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            floor.GetComponent<Renderer>().sharedMaterial =
                new Material(Shader.Find("Universal Render Pipeline/Simple Lit")) { color = new Color(0.86f, 0.84f, 0.82f) };
            var lens = game.Chase.Lens;
            lens.backgroundColor = new Color(0.83f, 0.81f, 0.80f);
            var wide = int.Parse(Environment.GetEnvironmentVariable("OTTIE_WIDE") ?? "603");
            var tall = int.Parse(Environment.GetEnvironmentVariable("OTTIE_TALL") ?? "1311");
            var target = new RenderTexture(wide, tall, 24) { antiAliasing = 4 };
            lens.targetTexture = target;
            lens.enabled = false;
            lens.Render();
            var picture = new Texture2D(wide, tall, TextureFormat.RGB24, false);
            var n = 0;
            foreach (var line in Environment.GetEnvironmentVariable("OTTIE_POSES").Split(','))
            {
                var p = line.Split('/');
                var body = p[0] == "Luna" ? game.Luna.Body : game.Ottie.Body;
                game.Luna.gameObject.SetActive(p[0] == "Luna");
                game.Ottie.gameObject.SetActive(p[0] != "Luna");
                var clip = body.Info.Clip(p[1]);
                var pose = new ActorPose(body.Info);
                body.Motion.Sample(clip, float.Parse(p[2]), p.Length > 4, pose);
                pose.Root = Vector3.zero;
                pose.Yaw = 0;
                // Where the camera stands and looks in Blender, and its vertical field of view.
                var (eye, aim, fov) = p[3] switch
                {
                    "Side" => (new Vector3(-3.6f, -2.6f, 0.95f), new Vector3(0, 0, 0.62f), 36f),
                    "Front" => (new Vector3(1.341f, -3.811f, 1.05f), new Vector3(0.1f, 0, 0.58f), 36f),
                    "Face" => (new Vector3(-0.55f, -2.6f, 1.02f), new Vector3(0, 0, 0.86f), 26f),
                    // The film's own flat cameras. A minus sign marks the width they cover.
                    "Behind" => (new Vector3(0.183f, 9.212f, 4.527f), new Vector3(0.11f, 5.551f, 2.916f), -1.76f),
                    "Portrait" => (new Vector3(5.816f, -8.077f, 1.505f), new Vector3(3.489f, -4.846f, 1.118f), -1.44f),
                    "Profile" => (new Vector3(-9.998f, 0.028f, 0.736f), new Vector3(-5.999f, 0.028f, 0.656f), -1.38f),
                    "LunaFace" => (new Vector3(0.75f, -2.4f, 0.95f), new Vector3(0, -0.25f, 0.76f), 26f),
                    _ => (new Vector3(0, 5.3f, 2.89f), new Vector3(0, 0.0244f, 2.382f), 61.93f),
                };
                body.CloseUp = p[3] is "Chase" or "Behind" or "Profile" ? 0 : 1;
                lens.orthographic = fov < 0;
                if (fov < 0) lens.orthographicSize = -fov / 2;
                else lens.fieldOfView = fov;
                lens.transform.position = new Vector3(-eye.x, eye.z, -eye.y);
                lens.transform.LookAt(new Vector3(-aim.x, aim.z, -aim.y));
                body.Cut();
                body.Draw(pose, Vector3.zero, 0, 0, 0, 0);
                lens.Render();
                Read(target, picture);
                File.WriteAllBytes(Path.Combine(folder, $"{n++:D3}.png"), picture.EncodeToPNG());
            }
        }

        /// <summary>The five approved stops, with the Blender obstacles in their Blender places.</summary>
        [UnityTest]
        public IEnumerator Save_the_five_Blender_stops()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            const Hazard o = Hazard.None, T = Hazard.Trunk, L = Hazard.Log, B = Hazard.Branch;
            var route = new Course(1000, new Row(20, T, L, o), new Row(34, o, B, L), new Row(50, T, o, B),
                new Row(68, B, L, T), new Row(84, o, B, T));
            game.RunOn(route);
            game.enabled = false;
            // A trail whose tiles come in the film's order.
            uint seed = 1;
            while (new SceneryPlan(seed)[3] != Scenery.Daylight2 || new SceneryPlan(seed)[4] != Scenery.Exit1) seed++;
            game.Scenery.Begin(new SceneryPlan(seed));
            var target = new RenderTexture(1080, 1920, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            var picture = new Texture2D(1080, 1920, TextureFormat.RGB24, false);
            game.Scenery.Show(0, game.Chase.transform.position.z, false);
            // The first picture after loading has no materials yet.
            game.Chase.Lens.Render();
            foreach (var (name, distance) in new[]
                { ("Glade", 0), ("Approach", 16), ("First-arch", 28), ("Cathedral", 40), ("Daylight", 58) })
            {
                game.Hazards.Begin(game.Settings, route);
                game.Hazards.Show(distance, 0, 0, 0, 1);
                game.Scenery.Show(distance, game.Chase.transform.position.z, false);
                game.Chase.Lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 1080, 1920), 0, 0);
                RenderTexture.active = null;
                File.WriteAllBytes(Path.Combine(folder, $"{name}.png"), picture.EncodeToPNG());
            }
        }
    }
}
