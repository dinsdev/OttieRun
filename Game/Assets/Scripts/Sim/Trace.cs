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
        const string Tag = "touch", SwipeTag = "swipe", SeedTag = "seed";

        public static string Write(int tick, Swipe swipe) => FormattableString.Invariant($"{SwipeTag},{tick},{swipe}");
        public static string WriteSeed(uint seed) => FormattableString.Invariant($"{SeedTag},{seed}");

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

        /// <summary>The trail's seed and every swipe, whether it came from a finger, a key or the pilot.</summary>
        public static (uint? seed, List<(int tick, Swipe swipe)> swipes) ReadRun(string text)
        {
            uint? seed = null;
            var swipes = new List<(int tick, Swipe swipe)>();
            foreach (var line in text.Split('\n'))
            {
                var p = line.Trim().Split(',');
                if (p[0] == SeedTag) seed = uint.Parse(p[1], CultureInfo.InvariantCulture);
                if (p[0] == SwipeTag)
                    swipes.Add((int.Parse(p[1], CultureInfo.InvariantCulture), (Swipe)Enum.Parse(typeof(Swipe), p[2])));
            }
            return (seed, swipes);
        }

        static double Number(string s) => double.Parse(s, CultureInfo.InvariantCulture);
    }
}
