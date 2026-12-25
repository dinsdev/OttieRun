using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>One pattern placed on a trail, so a bad join can be named and rebuilt.</summary>
    public readonly struct Section
    {
        public readonly int Index, FirstRow;
        public readonly double Start;
        public readonly Pattern Pattern;

        public Section(int index, int firstRow, double start, Pattern pattern)
        {
            Index = index;
            FirstRow = firstRow;
            Start = start;
            Pattern = pattern;
        }

        public override string ToString() =>
            FormattableString.Invariant($"section,{Index},{Start},{FirstRow},{Pattern}");
    }

    /// <summary>
    /// An endless trail chosen from a seed. It gets faster, closer and harder the way its
    /// challenge says. Rows are made as they are asked for.
    /// </summary>
    public sealed class Trail : Course
    {
        /// <summary>Clear ground at the start, so the first contact comes after just under 3 seconds.</summary>
        public const double ClearStart = 24;

        // Patterns seen this recently wait their turn.
        const int Rest = 3;

        readonly Dice dice;
        readonly List<Row> rows = new List<Row>();
        readonly List<Section> sections = new List<Section>();
        public readonly uint Seed;

        /// <summary>Meters from the middle of a boulder to the middle of the deepest thing it may not touch, a trunk.</summary>
        public const double Apart = 1.65;
        /// <summary>Meters a big log goes on past the middle of its last row, so it covers the deepest thing beside it.</summary>
        public const double Tail = 1.5;
        readonly List<BigLog> logs = new List<BigLog>();
        // Where the last big log in each lane ends.
        readonly double[] ends = { double.NegativeInfinity, double.NegativeInfinity, double.NegativeInfinity };
        // Where the last boulder in each lane came into view.
        readonly double[] rolls = { double.NegativeInfinity, double.NegativeInfinity, double.NegativeInfinity };
        bool taught, taughtLogs;
        // The number of rows when the last two had the same lane free.
        int rested;
        // Seconds into the run until which only the first boulder may be in view.
        double alone;

        // A copy, so numbers changed during a run wait for the next one.
        public readonly Challenge Challenge;

        public Trail(uint seed) : this(seed, new Challenge()) { }

        public Trail(uint seed, Challenge challenge)
        {
            Seed = seed;
            Challenge = challenge.Copy();
            Pace = Challenge.Pace();
            Roll = Challenge.BoulderSpeed;
            if (Challenge.Rules >= 12) SwipeAhead = Challenge.SwipeAhead;
            dice = new Dice(seed);
        }

        /// <summary>The sections made so far.</summary>
        public IReadOnlyList<Section> Sections => sections;

        public override Row this[int index]
        {
            get
            {
                while (rows.Count <= index) Extend();
                return rows[index];
            }
        }

        public override int LogCount => logs.Count;
        public override BigLog Log(int index) => logs[index];

        protected override void Reveal(double distance)
        {
            while (rows.Count == 0 || rows[rows.Count - 1].Distance < distance) Extend();
        }

        Pattern Pick(double here)
        {
            var choices = Pattern.All.Where(p => Challenge.Allows(p, here) && !(p.Rolls && Pace.Seconds(here) < alone) && (sections.Count == 0
                || Pattern.MayFollow(sections[sections.Count - 1].Pattern, p)
                && !sections.Skip(sections.Count - Rest).Any(s => s.Pattern.Name == p.Name))).ToArray();
            if (!Challenge.Weighs(here)) return choices[dice.Roll(choices.Length)];
            if (Challenge.Tires(here, rows.Count - rested) && Pace.Seconds(here) >= alone)
                return Pattern.MayFollow(sections[sections.Count - 1].Pattern, Pattern.Breather) ? Pattern.Breather : Pattern.OtherBreather;
            var weights = choices.Select(p => Challenge.Weight(p, here)).ToArray();
            var at = dice.Roll(1000000) / 1e6 * weights.Sum();
            for (var i = 0; i < choices.Length; i++)
                if ((at -= weights[i]) < 0) return choices[i];
            return choices[choices.Length - 1];
        }

        void Extend()
        {
            var here = rows.Count == 0 ? 0 : rows[rows.Count - 1].Distance;
            var first = !taught && Challenge.Teaches(here);
            taught |= first;
            var ride = !first && !taughtLogs && Challenge.TeachesLogs(here);
            taughtLogs |= ride;
            var pattern = first ? Pattern.First : ride ? Pattern.FirstLog : Pick(here);
            for (var i = 0; i < pattern.Count; i++)
            {
                var row = pattern[i];
                if (rows.Count == 0) row.Distance = ClearStart;
                else
                {
                    var before = rows[rows.Count - 1];
                    var times = Challenge.TimesAfter(before, Pace, row);
                    row.Distance = Challenge.Next(before, first && i == 0 ? Challenge.FirstBoulderTime : ride && i == 0 ? Challenge.FirstLogTime : times[dice.Roll(times.Count)], Pace);
                }
                // The patterns leave a boulder enough room at most speeds. Where they do not, the row waits.
                for (var lane = -1; lane <= 1; lane++)
                    if (row[lane] != Hazard.None && row[lane] != Hazard.Boulder && row.Distance < rolls[lane + 1] + Apart)
                        row.Distance = Math.Ceiling((rolls[lane + 1] + Apart) * 20) / 20;
                // A boulder leaves the view a little way behind him, and a big log in its lane has to end before that.
                for (var lane = -1; lane <= 1; lane++)
                    if (row[lane] == Hazard.Boulder && Rolls(row.Distance).near < ends[lane + 1] + Apart)
                        row.Distance = Math.Ceiling((ends[lane + 1] + Apart + row.Distance - Rolls(row.Distance).near) * 20) / 20;
                for (var lane = -1; lane <= 1; lane++)
                    if (row[lane] == Hazard.Boulder) rolls[lane + 1] = Rolls(row.Distance).far;
                if (first && i == 0) alone = Pace.Seconds(row.Distance) + SeenAhead / (Challenge.Speed + Roll);
                if (i == 0) sections.Add(new Section(sections.Count, rows.Count, row.Distance, pattern));
                rows.Add(row);
                for (var lane = -1; lane <= 1 && rows.Count > 1; lane++)
                    if (row[lane] == Hazard.None && rows[rows.Count - 2][lane] == Hazard.None) rested = rows.Count;
                if (!row.Has(Hazard.Along)) continue;
                // It is as long as the way from the row it starts in to this one, and a little more.
                var start = rows[rows.Count - 2];
                start.Length = row.Distance + Tail - start.Distance;
                rows[rows.Count - 2] = start;
                longest = Math.Max(longest, start.Length);
                foreach (var log in LogsOf(start, rows.Count - 2))
                {
                    logs.Add(log);
                    ends[log.Lane + 1] = log.End;
                }
            }
        }
    }

    /// <summary>
    /// The 16 m tiles of the grove, in the order Blender lit them. The numbers mark copies of a
    /// tile that were lit in front of different neighbors.
    /// </summary>
    public enum Scenery
    {
        Exit1, Clearing, Glade1, Approach, Cathedral1, Daylight1, Cathedral2, Daylight2, Exit2, Glade2,
    }

    /// <summary>
    /// What stands beside each 16 m of trail. It has its own dice, so the same glade can carry
    /// any pattern of hazards. Open tiles and root tunnels take turns, and every pair is one that
    /// Blender lit side by side.
    /// </summary>
    public sealed class SceneryPlan
    {
        // The way to the first glade. It could go round forever, though only the last four are seen.
        static readonly Scenery[] Before =
        {
            Scenery.Glade1, Scenery.Approach, Scenery.Cathedral1, Scenery.Daylight1,
            Scenery.Cathedral2, Scenery.Daylight2, Scenery.Exit1, Scenery.Clearing,
        };

        readonly Dice dice;
        readonly List<Scenery> pieces = new List<Scenery> { Scenery.Glade1 };

        public SceneryPlan(uint seed) => dice = new Dice(seed ^ 0x5CE7E9A1);

        /// <summary>Numbers below zero are behind the start.</summary>
        public Scenery this[int index]
        {
            get
            {
                if (index < 0) return Before[((index % Before.Length) + Before.Length) % Before.Length];
                while (pieces.Count <= index)
                {
                    // Out of a glade, under the roots for two or four tiles, then out through one or
                    // two open tiles to the next glade.
                    pieces.Add(Scenery.Approach);
                    pieces.Add(Scenery.Cathedral1);
                    if (dice.Roll(2) == 0)
                    {
                        pieces.Add(Scenery.Daylight1);
                        pieces.Add(Scenery.Cathedral2);
                    }
                    pieces.Add(Scenery.Daylight2);
                    if (dice.Roll(2) == 0)
                    {
                        pieces.Add(Scenery.Exit1);
                        pieces.Add(Scenery.Clearing);
                        pieces.Add(Scenery.Glade1);
                    }
                    else
                    {
                        pieces.Add(Scenery.Exit2);
                        pieces.Add(Scenery.Glade2);
                    }
                }
                return pieces[index];
            }
        }
    }
}
