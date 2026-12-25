using System;

namespace OttieRun
{
    /// <summary>
    /// One slide on his belly, planned to its last tick when he gets the dewdrop. While it lasts nothing can hurt him.
    /// The trail clock runs faster, so he and every boulder still meet where the trail says. It goes on for at least a set
    /// time and then ends right after a row. By then the clock has long been normal again: it is so for all of the time in
    /// which he can see the first row that counts. That is why a row after a slide is as fair as any other, and why
    /// the checker does not have to know about slides.
    ///
    /// The clock gains whole ticks. So after a slide a run is, to the last bit, one that started that much earlier.
    /// </summary>
    public sealed class Belly
    {
        // Ticks to get faster, and the same to slow down again.
        const int Ease = 30;

        /// <summary>What the trail clock showed at the start, in ticks.</summary>
        public readonly int From;
        /// <summary>The last row that can not hurt him.</summary>
        public readonly int Last;
        /// <summary>Ticks that the clock runs faster, ticks that it gains in that time and ticks until the slide is over.</summary>
        public readonly int Fast, Gain, Ticks;

        Belly(int from, int last, int fast, int gain, int ticks) => (From, Last, Fast, Gain, Ticks) = (from, last, fast, gain, ticks);

        /// <summary>
        /// Whether a slide may end after this row. Not while a big log goes on, and not beside the near end of one. He
        /// would come out of it up there, or right next to its side.
        /// </summary>
        public static bool MayEnd(Course course, int row) => !course[row].Has(Hazard.Along) && !course[row + 1].Has(Hazard.Along);

        /// <summary>A slide that starts now. Next is the first row that he has not passed.</summary>
        public static Belly Plan(Course course, MoveSettings set, int from, int next, double least, double faster)
        {
            var deepest = Math.Max(Math.Max(set.Trunk.SolidDepth, set.Boulder.SolidDepth), Math.Max(set.Log.SolidDepth, set.Branch.SolidDepth));
            for (var row = next; ; row++)
            {
                if (!MayEnd(course, row)) continue;
                var contact = course.Pace.Seconds(course[row].Distance);
                // Every solid of the row is behind him then.
                var over = Tick(course.Pace.Seconds(course[row].Distance + (deepest + set.BodyDepth) / 2)) + 1;
                var normal = (int)Math.Floor(Math.Min(contact, course.Pace.Seconds(course[row + 1].Distance) - Reach.Sight) * RunSim.Rate);
                // How long it takes to cover that much trail when it gains this much a tick, apart from both ends.
                var fast = (int)Math.Ceiling((normal - from + (faster - 1) * Ease) / faster);
                if (fast < 2 * Ease) continue;
                var gain = normal - from - fast;
                if (fast + over - normal >= least * RunSim.Rate) return new Belly(from, row, fast, gain, fast + over - normal);
            }
        }

        static int Tick(double seconds) => (int)Math.Round(seconds * RunSim.Rate);

        /// <summary>How many ticks the trail clock has gained this many ticks in.</summary>
        public double Gained(double ticks)
        {
            if (ticks <= 0) return 0;
            if (ticks >= Fast) return Gain;
            var most = Gain / (double)(Fast - Ease);
            if (ticks < Ease) return most * ticks * ticks / (2 * Ease);
            var left = Fast - ticks;
            return left < Ease ? Gain - most * left * left / (2 * Ease) : most * (ticks - Ease / 2.0);
        }

        /// <summary>How many times faster than usual the trail clock runs.</summary>
        public double Rate(double ticks)
        {
            if (ticks <= 0 || ticks >= Fast) return 1;
            return 1 + Gain / (double)(Fast - Ease) * Math.Min(1, Math.Min(ticks, Fast - ticks) / Ease);
        }

        /// <summary>How many ticks in the clock shows this many ticks more than at the start. The other way around from Gained.</summary>
        public double After(double trailTicks)
        {
            if (trailTicks <= 0) return trailTicks;
            if (trailTicks >= Fast + Gain) return trailTicks - Gain;
            double low = 0, high = Fast;
            for (var i = 0; i < 50; i++)
            {
                var middle = (low + high) / 2;
                if (middle + Gained(middle) < trailTicks) low = middle;
                else high = middle;
            }
            return high;
        }
    }
}
