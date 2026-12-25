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
    /// The first files in Replays were written with the stand-ins, before the finished characters
    /// went in, and the longer ones when the pace first rose. The same touches must still give the
    /// same contacts and score.
    /// </summary>
    public class ReplayTests
    {
        static string Folder => Path.Combine(Application.dataPath, "Tests/PlayMode/Replays");
        static readonly string[] Traces = { "Practice", "Phone-1", "Phone-2" };
        // A trail and the rows the pilot gets wrong on it. The last pair is always the tag.
        // The first five are from the steady game. The next three go on past the point where it is
        // hardest. Then come three with boulders, and three with big logs too. He runs into some of them.
        // The one on seed 110 hits everything there is, both ends and the side of a big log too. The last three
        // go up the steps, to 1,100, 3,500 and 5,500 m, and the last of them meets everything that is new there.
        // From rules 13 on there are strawberries and fireflies, and the files also hold everything he picked up.
        // From rules 14 on there are yarn and slides on his belly too. The yarn saves him on seed 204 while Luna is close,
        // and some of the rows he gets wrong are in a slide.
        static readonly (int rules, int seed, int[] wrong)[] Chases =
        {
            (8, 7, new[] { 1, 6, 7 }), (8, 1, new[] { 2, 3 }), (8, 3, new[] { 5, 6 }), (8, 12, new[] { 0, 5, 9, 10 }), (8, 29, new[] { 4, 9, 14, 15 }),
            (9, 5, new[] { 3, 70, 71 }), (9, 18, new[] { 20, 45, 95, 96 }), (9, 41, new[] { 110, 111 }),
            (10, 2, new[] { 10, 37, 38 }), (10, 13, new[] { 9, 60, 88, 89 }), (10, 31, new[] { 21, 112, 113 }),
            (11, 4, new[] { 37, 60, 61 }), (11, 17, new[] { 20, 50, 96, 97 }), (11, 110, new[] { 4, 12, 22, 31, 39, 47, 59, 60 }),
            (12, 53, new[] { 34, 61, 62 }), (12, 2603, new[] { 25, 90, 150, 196, 197 }), (12, 105, new[] { 48, 130, 210, 260, 300, 301 }),
            (13, 61, new[] { 27, 28 }), (13, 77, new[] { 33, 80, 133, 134 }), (13, 209, new[] { 40, 95, 160, 230, 268, 269 }),
            (14, 46, new[] { 29, 46, 47, 54, 55 }), (14, 204, new[] { 26, 28, 45, 46, 47, 83, 140, 141, 170, 171 }),
            (14, 405, new[] { 30, 46, 47, 102, 141, 142, 224, 300, 301, 302, 303 }),
        };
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
            Best.Forget();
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

        string Outcome()
        {
            var lines = game.Session.Sim.Events.Select(e => e.ToString()).Append($"meters,{game.Session.Meters}");
            // The older rules have nothing to pick up, so their files say nothing about it.
            if (game.Session.Basket is { } basket)
                lines = lines.Append($"berries,{basket.Berries}").Concat(basket.Events.Select(e => $"pick,{e}"));
            return string.Join("\n", lines);
        }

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

        /// <summary>
        /// Writes the files of one set of rules, for the runs of a new set. A file that is already there
        /// must go on giving the same result, whatever later phases add, so it is never written again.
        /// </summary>
        [UnityTest, Explicit]
        public IEnumerator Save_the_replays([Values(8, 9, 10, 11, 12, 13, 14)] int rules)
        {
            Directory.CreateDirectory(Folder);
            bool Missing(string name) => !File.Exists(Path.Combine(Folder, name + "-result.csv"));
            foreach (var name in Traces.Where(n => rules == 8 && Missing(n)))
            {
                yield return Touches(name);
                File.WriteAllText(Path.Combine(Folder, $"{name}-result.csv"), Outcome() + "\n");
            }
            foreach (var (_, seed, wrong) in Chases.Where(c => c.rules == rules && Missing($"Seed-{c.seed}")))
            {
                yield return Open();
                game.RunOn(new Trail((uint)seed, rules == 8 ? Challenge.Steady : new Challenge { Rules = rules }));
                game.Autopilot(false, wrong);
                while (game.Stage != Stage.Caught) yield return null;
                File.WriteAllText(Path.Combine(Folder, $"Seed-{seed}-log.csv"), File.ReadAllText(RunRecorder.FilePath));
                File.WriteAllText(Path.Combine(Folder, $"Seed-{seed}-result.csv"), Outcome() + "\n");
            }
        }
    }
}
