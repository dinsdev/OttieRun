using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// Repeatable checks for a phone or simulator. OTTIE_TRACE set to a frame rate plays the
    /// recorded practice touches, and OTTIE_SHOTS saves screenshots too. OTTIE_PILOT set to a
    /// number of seconds plays one long run on the trail in OTTIE_SEED. It is clean unless
    /// OTTIE_TRIPS lists rows to get wrong, which brings Luna in. OTTIE_WAIT times the opening for
    /// that many seconds first. OTTIE_LEAVES thins the forest
    /// to a share such as 0.6. OTTIE_FPS asks for another frame rate. At 120, in a build from
    /// IosBuild.Timing, the graphics chip stays at full speed and its time shows the true cost.
    /// OTTIE_SCREENS photographs every screen, from loading to a new best.
    /// OTTIE_LAUNCH prints how long a launch takes. OTTIE_STATES records which shaders the phone needs, for the title
    /// screen to prepare. Record them again after a change to a shader, material or mesh layout.
    /// iOS gives Unity no launch arguments, so these are environment variables.
    /// </summary>
    public sealed class DeviceCheck : MonoBehaviour
    {
        // Just before the opening's four moves, then one mixed row.
        static readonly float[] Shots = { 1.5f, 3.5f, 5.5f, 7.6f, 13.2f };
        const float Seconds = 29;

        static GraphicsStateCollection states;

        static string Setting(string name) => Environment.GetEnvironmentVariable(name);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (Setting("OTTIE_STATES") != null)
            {
                states = new GraphicsStateCollection();
                states.BeginTrace();
            }
            var opened = FindAnyObjectByType<RunGame>();
            if (Setting("OTTIE_LAUNCH") != null)
                opened.Overlay.Revealed += () => Debug.Log(FormattableString.Invariant(
                    $"LAUNCH the grove shows {Time.realtimeSinceStartup:F2} s after Unity started"));
            if (Setting("OTTIE_SCREENS") != null)
            {
                var check = new GameObject("Device check").AddComponent<DeviceCheck>();
                check.StartCoroutine(check.Screens());
            }
            else if (int.TryParse(Setting("OTTIE_TRACE"), out var fps))
            {
                Application.targetFrameRate = fps;
                var check = new GameObject("Device check").AddComponent<DeviceCheck>();
                check.StartCoroutine(check.Trace(Setting("OTTIE_SHOTS") != null));
            }
            else if (int.TryParse(Setting("OTTIE_PILOT"), out var seconds))
            {
                var check = new GameObject("Device check").AddComponent<DeviceCheck>();
                check.StartCoroutine(check.Pilot(seconds));
            }
        }

        IEnumerator Screens()
        {
            var game = FindAnyObjectByType<RunGame>();
            game.FixedSeed = 1;
            // A best of its own, so the arrow, the tag and the result line show on a new phone too.
            Best.Key = "screens-best";
            Best.Offer(240);
            yield return new WaitForSeconds(1);
            yield return Save("loading");
            game.Open();
            while (game.Overlay.Loading) yield return null;
            yield return new WaitForSeconds(3);
            yield return Save("opening");
            game.Primary();
            // The first mistake brings Luna in and the next two let her catch him.
            game.Autopilot(false, 2, 7, 8);
            while (!game.Session.Chase.Close) yield return null;
            yield return new WaitForSeconds(1);
            yield return Save("luna");
            game.Pause();
            yield return new WaitForSeconds(1);
            yield return Save("paused");
            game.Primary();
            yield return new WaitForSeconds(0.4f);
            yield return Save("count");
            while (!game.ResultShown) yield return null;
            yield return new WaitForSeconds(1);
            yield return Save("caught");
            game.Overlay.ShowCaught(game.Session.Meters, Best.Meters, true);
            yield return new WaitForSeconds(1);
            yield return Save("best");
            game.Overlay.ShowCaught(game.Session.Meters, 0, false);
            yield return new WaitForSeconds(1);
            yield return Save("no-best");
            PlayerPrefs.DeleteKey(Best.Key);
            yield return Finish("SCREENS DONE");

            IEnumerator Save(string name)
            {
                ScreenCapture.CaptureScreenshot($"screen-{name}.png");
                yield return null;
                yield return null;
            }
        }

        IEnumerator Trace(bool shots)
        {
            var game = FindAnyObjectByType<RunGame>();
            yield return new WaitForSeconds(1);
            game.Replay(OttieRun.Trace.Read(game.Practice.text));
            var frames = new List<float>();
            var next = 0;
            while (game.Session.Time < Seconds)
            {
                yield return null;
                frames.Add(Time.unscaledDeltaTime * 1000);
                if (shots && next < Shots.Length && game.Session.Time >= Shots[next])
                    ScreenCapture.CaptureScreenshot($"shot-{++next}.png");
            }
            yield return Finish($"TRACE DONE hits {game.Session.Sim.Hits} {Summary(frames)}");
        }

        IEnumerator Pilot(int seconds)
        {
            var game = FindAnyObjectByType<RunGame>();
            yield return new WaitForSeconds(1);
            if (int.TryParse(Setting("OTTIE_FPS"), out var fps)) Application.targetFrameRate = fps;
            if (float.TryParse(Setting("OTTIE_LEAVES"), NumberStyles.Float, CultureInfo.InvariantCulture, out var leaves))
                game.Scenery.Density = leaves;
            game.FixedSeed = int.TryParse(Setting("OTTIE_SEED"), out var seed) ? seed : 1;
            var minutes = new List<string>();
            List<float> frames = new List<float>(8000), chips = new List<float>(8000);
            var timing = new FrameTiming[1];
            int next = 0, near = 0, minute = 1;
            if (float.TryParse(Setting("OTTIE_WAIT"), NumberStyles.Float, CultureInfo.InvariantCulture, out var wait))
            {
                // The close-up with both fuller models, and then the swing in the first minute.
                game.Open();
                while (game.Overlay.Loading) yield return null;
                yield return new WaitForSeconds(0.5f);
                for (var end = Time.unscaledTime + wait; Time.unscaledTime < end;)
                {
                    yield return null;
                    Measure();
                }
                minutes.Add($"opening,{Summary(frames)},{Chip()}");
                frames.Clear();
                chips.Clear();
                game.Primary();
            }
            else game.Retry();
            game.Autopilot(false, (Setting("OTTIE_TRIPS") ?? "").Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray());
            var shots = Setting("OTTIE_SHOTS")?.Split(' ').Select(s => float.Parse(s, CultureInfo.InvariantCulture)).ToArray();
            var started = Time.unscaledTime;
            while (game.Session.Time < seconds && game.Stage == Stage.Running)
            {
                yield return null;
                Measure();
                if (game.Luna.Shown) near++;
                if (next < shots?.Length && game.Session.Time >= shots[next])
                    ScreenCapture.CaptureScreenshot($"shot-{++next}.png");
                if (game.Session.Time < Math.Min(seconds, 60 * minute)) continue;
                minutes.Add(FormattableString.Invariant($"minute {minute++},{Summary(frames)},")
                    + Chip() + FormattableString.Invariant($"Luna near in {near},")
                    + $"active {game.Hazards.Active.Count}+{game.Scenery.Active.Count},"
                    + $"made {game.Hazards.transform.childCount}+{game.Scenery.transform.childCount},"
                    + $"memory {Profiler.GetTotalAllocatedMemoryLong() >> 10} KB,scripts {Profiler.GetMonoUsedSizeLong() >> 10} KB");
                frames.Clear();
                chips.Clear();
                near = 0;
            }
            minutes.Add(FormattableString.Invariant(
                $"PILOT DONE {game.Stage},{game.Session.Meters} m,hits {game.Session.Sim.Hits},")
                + FormattableString.Invariant($"{game.Session.Time:F1} s played in {Time.unscaledTime - started:F1} s,")
                + $"{Screen.width}x{Screen.height},{SystemInfo.deviceModel},{SystemInfo.operatingSystem}");
            // Let a tag play out, so its screen is recorded too.
            if (states != null) yield return new WaitForSeconds(4);
            yield return Finish(string.Join("\n", minutes));

            void Measure()
            {
                frames.Add(Time.unscaledDeltaTime * 1000);
                FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, timing) == 0) return;
                chips.Add((float)timing[0].gpuFrameTime);
            }
            string Chip()
            {
                if (chips.Count == 0) return "graphics chip not timed,";
                chips.Sort();
                return FormattableString.Invariant($"graphics chip mean {chips.Average():F2} ms, median {chips[chips.Count / 2]:F2} ms,")
                    + FormattableString.Invariant($"p95 {chips[chips.Count * 95 / 100]:F2} ms, most {chips[^1]:F2} ms,");
            }
        }

        static string Summary(List<float> frames)
        {
            var worst = frames.IndexOf(frames.Max());
            // Long enough for the screen to repeat a picture.
            var late = frames.Count(f => f > 25);
            frames.Sort();
            return FormattableString.Invariant($"frames {frames.Count},median {frames[frames.Count / 2]:F2} ms,")
                + FormattableString.Invariant($"p95 {frames[frames.Count * 95 / 100]:F2} ms,longest {frames[^1]:F2} ms at frame {worst},late {late}");
        }

        static IEnumerator Finish(string result)
        {
            File.WriteAllText(Path.Combine(Application.persistentDataPath, "frames.txt"), result);
            Debug.Log(result);
            if (states != null)
            {
                states.EndTrace();
                states.SaveToFile(Path.Combine(Application.persistentDataPath, "iPhone.graphicsstate"));
                Debug.Log($"STATES {states.variantCount} variants, {states.totalGraphicsStateCount} states");
            }
            yield return new WaitForSeconds(1);
            Application.Quit();
        }
    }
}
