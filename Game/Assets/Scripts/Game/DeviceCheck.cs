using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Repeatable checks for a phone or simulator. Launch the app with OTTIE_TRACE set to a
    /// frame rate to play the recorded touches, and OTTIE_SHOTS to save screenshots too.
    /// iOS gives Unity no launch arguments, so these are environment variables.
    /// </summary>
    public sealed class DeviceCheck : MonoBehaviour
    {
        // Just before the opening's four moves, then one mixed row.
        static readonly float[] Shots = { 1.5f, 3.5f, 5.5f, 7.6f, 13.2f };
        const float Seconds = 29;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (!int.TryParse(Environment.GetEnvironmentVariable("OTTIE_TRACE"), out var fps)) return;
            Application.targetFrameRate = fps;
            var check = new GameObject("Device check").AddComponent<DeviceCheck>();
            check.StartCoroutine(check.Run(Environment.GetEnvironmentVariable("OTTIE_SHOTS") != null));
        }

        IEnumerator Run(bool shots)
        {
            var game = FindAnyObjectByType<RunGame>();
            yield return new WaitForSeconds(1);
            game.Replay(Trace.Read(game.Practice.text));
            var frames = new List<float>();
            var next = 0;
            while (game.Session.Time < Seconds)
            {
                yield return null;
                frames.Add(Time.unscaledDeltaTime * 1000);
                if (shots && next < Shots.Length && game.Session.Time >= Shots[next])
                    ScreenCapture.CaptureScreenshot($"shot-{++next}.png");
            }
            frames.Sort();
            var summary = FormattableString.Invariant(
                $"frames,{frames.Count},median {frames[frames.Count / 2]:F2} ms,")
                + FormattableString.Invariant(
                $"p95 {frames[frames.Count * 95 / 100]:F2} ms,longest {frames[^1]:F2} ms,")
                + $"{Screen.width}x{Screen.height},{SystemInfo.deviceModel},{SystemInfo.operatingSystem}";
            File.WriteAllText(Path.Combine(Application.persistentDataPath, "frames.txt"), summary);
            Debug.Log($"TRACE DONE hits {game.Session.Sim.Hits} {summary}");
            yield return new WaitForSeconds(1);
            Application.Quit();
        }
    }
}
