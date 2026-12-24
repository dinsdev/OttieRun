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
    /// The files in Replays were written with the stand-ins, before the finished characters
    /// went in. The same touches must still give the same contacts and score.
    /// </summary>
    public class ReplayTests
    {
        static string Folder => Path.Combine(Application.dataPath, "Tests/PlayMode/Replays");
        static readonly string[] Traces = { "Practice", "Phone-1", "Phone-2" };
        // A trail and the rows the pilot gets wrong on it. The last pair is always the tag.
        static readonly (int seed, int[] wrong)[] Chases =
            { (7, new[] { 1, 6, 7 }), (1, new[] { 2, 3 }), (3, new[] { 5, 6 }), (12, new[] { 0, 5, 9, 10 }), (29, new[] { 4, 9, 14, 15 }) };
        RunGame game;
        string realBest;

        [SetUp]
        public void Begin()
        {
            realBest = Best.Key;
            Best.Key = "test-best";
            Time.captureDeltaTime = 1 / 60f;
        }

        [TearDown]
        public void End()
        {
            PlayerPrefs.DeleteKey(Best.Key);
            Best.Key = realBest;
            Time.captureDeltaTime = 0;
        }

        IEnumerator Open()
        {
            yield return SceneManager.LoadSceneAsync("Run");
            game = UnityEngine.Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        string Outcome() => string.Join("\n",
            game.Session.Sim.Events.Select(e => e.ToString()).Append($"meters,{game.Session.Meters}"));

        static string Read(string name) => File.ReadAllText(Path.Combine(Folder, name)).Trim();

        IEnumerator Touches(string name)
        {
            yield return Open();
            var touches = Trace.Read(File.ReadAllText(Path.Combine(Application.dataPath, $"Traces/{name}.csv")));
            var end = touches[^1].Time + 1.5;
            game.Replay(touches);
            while (game.Session.Time < end) yield return null;
        }

        [UnityTest]
        public IEnumerator Recorded_touches_hit_the_same_things([ValueSource(nameof(Traces))] string name)
        {
            yield return Touches(name);
            Assert.That(Outcome(), Is.EqualTo(Read($"{name}-result.csv")));
        }

        [UnityTest]
        public IEnumerator A_whole_chase_ends_at_the_same_step_and_score([ValueSource(nameof(Seeds))] int seed)
        {
            yield return Open();
            game.ReplayLog(Read($"Seed-{seed}-log.csv"));
            while (game.Stage != Stage.Caught) yield return null;
            Assert.That(Outcome(), Is.EqualTo(Read($"Seed-{seed}-result.csv")));
        }

        static IEnumerable<int> Seeds() => Chases.Select(c => c.seed);

        /// <summary>Writes the files again. Only do this after a change to the rules, never for a change of looks.</summary>
        [UnityTest, Explicit]
        public IEnumerator Save_the_replays()
        {
            Directory.CreateDirectory(Folder);
            foreach (var name in Traces)
            {
                yield return Touches(name);
                File.WriteAllText(Path.Combine(Folder, $"{name}-result.csv"), Outcome() + "\n");
            }
            foreach (var (seed, wrong) in Chases)
            {
                yield return Open();
                game.FixedSeed = seed;
                game.Retry();
                game.Autopilot(false, wrong);
                while (game.Stage != Stage.Caught) yield return null;
                File.WriteAllText(Path.Combine(Folder, $"Seed-{seed}-log.csv"), File.ReadAllText(RunRecorder.FilePath));
                File.WriteAllText(Path.Combine(Folder, $"Seed-{seed}-result.csv"), Outcome() + "\n");
            }
        }
    }
}
