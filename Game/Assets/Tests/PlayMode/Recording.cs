using System;
using System.Collections;
using System.IO;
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

        /// <summary>The five approved stops, with the Blender obstacles in their Blender places.</summary>
        [UnityTest]
        public IEnumerator Save_the_five_Blender_stops()
        {
            var folder = Environment.GetEnvironmentVariable("OTTIE_OUT");
            Assert.That(folder, Is.Not.Null);
            yield return SceneManager.LoadSceneAsync("Run");
            var game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            game.enabled = false;
            const Hazard o = Hazard.None, T = Hazard.Trunk, L = Hazard.Log, B = Hazard.Branch;
            var route = new Course(1000, new Row(20, T, L, o), new Row(34, o, B, L), new Row(50, T, o, B),
                new Row(68, B, L, T), new Row(84, o, B, T));
            var target = new RenderTexture(1080, 1920, 24) { antiAliasing = 4 };
            game.Chase.Lens.targetTexture = target;
            var picture = new Texture2D(1080, 1920, TextureFormat.RGB24, false);
            // The first picture after loading has no materials yet.
            game.Chase.Lens.Render();
            foreach (var (name, distance) in new[]
                { ("Glade", 0), ("Approach", 16), ("First-arch", 28), ("Cathedral", 40), ("Daylight", 58) })
            {
                game.Hazards.Begin(game.Settings, route);
                game.Hazards.Show(distance, 0, 0, 0, 1);
                game.Chase.Lens.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, 1080, 1920), 0, 0);
                RenderTexture.active = null;
                File.WriteAllBytes(Path.Combine(folder, $"{name}.png"), picture.EncodeToPNG());
            }
        }
    }
}
