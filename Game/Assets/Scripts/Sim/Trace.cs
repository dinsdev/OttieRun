using System;
using System.Collections.Generic;
using System.Globalization;

namespace OttieRun
{
    /// <summary>
    /// Reads and writes run logs as text, so a run can be repeated. The practice sequence needs
    /// the touches. A normal run needs its seed and swipes.
    /// </summary>
    public static class Trace
    {
        const string Tag = "touch", SwipeTag = "swipe", SeedTag = "seed", ChallengeTag = "challenge";

        public static string Write(int tick, Swipe swipe) => FormattableString.Invariant($"{SwipeTag},{tick},{swipe}");

        /// <summary>The seed and the numbers it was played with, one line each. Together they rebuild the trail.</summary>
        public static string Write(Trail trail)
        {
            var c = trail.Challenge;
            return FormattableString.Invariant($"{SeedTag},{trail.Seed}\n")
                + FormattableString.Invariant($"{ChallengeTag},{c.Speed},{c.TopSpeed},{c.TopAt},{c.RowTime},{c.LeastRowTime},{c.Rules}")
                + (c.Rules < 10 ? "" : FormattableString.Invariant($",{c.BoulderSpeed},{c.FirstBoulder},{c.FirstBoulderTime}"))
                + (c.Rules < 11 ? "" : FormattableString.Invariant($",{c.FirstLog},{c.FirstLogTime},{c.LogTime}"));
        }

        public static string Write(TouchSample s) => FormattableString.Invariant(
            $"{Tag},{s.Time:F6},{s.Kind},{s.Finger},{s.X:F6},{s.Y:F6}");

        /// <summary>Pick out the touch lines. Every other line in a run log is skipped.</summary>
        public static List<TouchSample> Read(string text)
        {
            var samples = new List<TouchSample>();
            foreach (var line in text.Split('\n'))
            {
                var p = line.Trim().Split(',');
                if (p[0] != Tag) continue;
                samples.Add(new TouchSample(
                    Number(p[1]), (TouchKind)Enum.Parse(typeof(TouchKind), p[2]),
                    int.Parse(p[3], CultureInfo.InvariantCulture), Number(p[4]), Number(p[5])));
            }
            return samples;
        }

        /// <summary>
        /// The trail, or null without a seed, and every swipe, whether it came from a finger, a key or the
        /// pilot. A log from before Phase 9 has no challenge line and gets the steady trail it was played on.
        /// </summary>
        public static (Trail trail, List<(int tick, Swipe swipe)> swipes) ReadRun(string text)
        {
            uint? seed = null;
            var challenge = Challenge.Steady;
            var swipes = new List<(int tick, Swipe swipe)>();
            foreach (var line in text.Split('\n'))
            {
                var p = line.Trim().Split(',');
                if (p[0] == SeedTag) seed = uint.Parse(p[1], CultureInfo.InvariantCulture);
                if (p[0] == ChallengeTag)
                {
                    challenge = new Challenge
                    {
                        Speed = Number(p[1]), TopSpeed = Number(p[2]), TopAt = Number(p[3]),
                        RowTime = Number(p[4]), LeastRowTime = Number(p[5]),
                        Rules = int.Parse(p[6], CultureInfo.InvariantCulture),
                    };
                    // Before Phase 10 there were no boulders to write down.
                    if (p.Length > 7)
                        (challenge.BoulderSpeed, challenge.FirstBoulder, challenge.FirstBoulderTime) = (Number(p[7]), Number(p[8]), Number(p[9]));
                    // And before Phase 11 no big logs.
                    if (p.Length > 10) (challenge.FirstLog, challenge.FirstLogTime, challenge.LogTime) = (Number(p[10]), Number(p[11]), Number(p[12]));
                }
                if (p[0] == SwipeTag)
                    swipes.Add((int.Parse(p[1], CultureInfo.InvariantCulture), (Swipe)Enum.Parse(typeof(Swipe), p[2])));
            }
            return (seed is uint s ? new Trail(s, challenge) : null, swipes);
        }

        static double Number(string s) => double.Parse(s, CultureInfo.InvariantCulture);
    }
}
