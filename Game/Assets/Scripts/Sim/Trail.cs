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
            System.FormattableString.Invariant($"section,{Index},{Start},{FirstRow},{Pattern}");
    }

    /// <summary>
    /// An endless trail chosen from a seed. The patterns, their odds and the mix of gaps never
    /// change with distance. Rows are made as they are asked for.
    /// </summary>
    public sealed class Trail : Course
    {
        /// <summary>Clear ground at the start, so the first contact comes at 3 seconds.</summary>
        public const double ClearStart = 24;

        // A decision about every two seconds at 8 m/s.
        static readonly double[] Gaps = { 14, 16, 18 };
        // A center trunk he has just passed hides the next center hazard at 14 m.
        static readonly double[] AfterCenterTrunk = { 16, 18 };

        // Patterns seen this recently wait their turn.
        const int Rest = 3;

        readonly Dice dice;
        readonly List<Row> rows = new List<Row>();
        readonly List<Section> sections = new List<Section>();
        public readonly uint Seed;

        public Trail(uint seed)
        {
            Seed = seed;
            dice = new Dice(seed);
        }

        /// <summary>The sections made so far.</summary>
        public IReadOnlyList<Section> Sections => sections;

        public static IReadOnlyList<double> GapsAfter(Row row) =>
            row.Center == Hazard.Trunk ? AfterCenterTrunk : Gaps;

        public override Row this[int index]
        {
            get
            {
                while (rows.Count <= index) Extend();
                return rows[index];
            }
        }

        void Extend()
        {
            var choices = Pattern.All.Where(p => sections.Count == 0
                || Pattern.MayFollow(sections[sections.Count - 1].Pattern, p)
                && !sections.Skip(sections.Count - Rest).Any(s => s.Pattern.Name == p.Name)).ToArray();
            var pattern = choices[dice.Roll(choices.Length)];
            for (var i = 0; i < pattern.Count; i++)
            {
                var row = pattern[i];
                if (rows.Count == 0) row.Distance = ClearStart;
                else
                {
                    var before = rows[rows.Count - 1];
                    var gaps = GapsAfter(before);
                    row.Distance = before.Distance + gaps[dice.Roll(gaps.Count)];
                }
                if (i == 0) sections.Add(new Section(sections.Count, rows.Count, row.Distance, pattern));
                rows.Add(row);
            }
        }
    }

    public enum Scenery { Glade, Roots }

    /// <summary>
    /// What stands beside each 16 m of trail. It has its own dice, so the same glade can carry
    /// any pattern of hazards.
    /// </summary>
    public sealed class SceneryPlan
    {
        readonly Dice dice;
        readonly List<Scenery> pieces = new List<Scenery>();

        public SceneryPlan(uint seed) => dice = new Dice(seed ^ 0x5CE7E9A1);

        /// <summary>Numbers below zero are behind the start.</summary>
        public Scenery this[int index]
        {
            get
            {
                if (index < 0) return Scenery.Glade;
                while (pieces.Count <= index)
                {
                    // Two to four open pieces, then two or three under the roots.
                    var open = 2 + dice.Roll(3);
                    for (var i = 0; i < open; i++) pieces.Add(Scenery.Glade);
                    var roots = 2 + dice.Roll(2);
                    for (var i = 0; i < roots; i++) pieces.Add(Scenery.Roots);
                }
                return pieces[index];
            }
        }
    }
}
