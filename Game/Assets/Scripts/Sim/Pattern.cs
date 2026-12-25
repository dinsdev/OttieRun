using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>Two to five rows that belong together. The trail strings these end to end.</summary>
    public sealed class Pattern
    {
        public readonly string Name;
        public readonly bool Mirrored;
        /// <summary>
        /// The phase that added it. A saved run gets only the patterns its own phase knew. So add
        /// new ones at the end with their phase, and leave the rows and the climb of these alone.
        /// </summary>
        public int Since;
        /// <summary>The part of the climb it belongs to, from 0 at the start to 1 at the hardest.</summary>
        public double From, Until = double.PositiveInfinity;
        readonly Row[] rows;

        /// <summary>
        /// Each row is three letters from left to right. T trunk, L log, B branch, O boulder, . clear. A big
        /// log starts with R for a ramp or W for a wall and goes on past the next row, which has = there.
        /// </summary>
        public Pattern(string name, params string[] rows) : this(name, false, rows.Select(Read).ToArray())
        {
            for (var i = 0; i < rows.Length; i++)
                for (var lane = 0; lane < 3; lane++)
                    if ((i > 0 && rows[i - 1][lane] is 'R' or 'W') != (rows[i][lane] == '=') || i == rows.Length - 1 && rows[i][lane] is 'R' or 'W')
                        throw new ArgumentException($"{name} has a big log that does not go on for one row");
            // Between two of them he would be pushed from one to the other.
            if (rows.Any(r => r.Contains("WW"))) throw new ArgumentException($"{name} has two blunt ends side by side");
        }

        Pattern(string name, bool mirrored, Row[] rows)
        {
            Name = name;
            Mirrored = mirrored;
            this.rows = rows;
        }

        public int Count => rows.Length;
        public Row this[int index] => rows[index];

        /// <summary>The same rows with left and right swapped.</summary>
        public Pattern Mirror() =>
            new Pattern(Name, !Mirrored, rows.Select(r => new Row(0, r.Right, r.Center, r.Left)).ToArray())
            {
                Since = Since, From = From, Until = Until,
            };

        /// <summary>Whether it is used this far into the climb.</summary>
        public bool Fits(double climbed) => climbed >= From && climbed < Until;

        /// <summary>Whether it has a boulder.</summary>
        public bool Rolls => rows.Any(r => r.Has(Hazard.Boulder));

        /// <summary>Whether it has a big log.</summary>
        public bool Rides => rows.Any(r => r.Has(Hazard.Along));

        public override string ToString() => Mirrored ? $"{Name} mirrored" : Name;

        static Row Read(string lanes)
        {
            if (lanes.Length != 3) throw new ArgumentException($"A row needs three lanes: {lanes}");
            return new Row(0, Hazards[lanes[0]], Hazards[lanes[1]], Hazards[lanes[2]]);
        }

        static readonly Dictionary<char, Hazard> Hazards = new Dictionary<char, Hazard>
        {
            ['.'] = Hazard.None, ['T'] = Hazard.Trunk, ['L'] = Hazard.Log, ['B'] = Hazard.Branch,
            ['O'] = Hazard.Boulder, ['R'] = Hazard.Ramp, ['W'] = Hazard.Wall, ['='] = Hazard.Along,
        };

        /// <summary>The first boulder of every run. It comes alone, in the middle where he can not miss it.</summary>
        public static readonly Pattern First = new Pattern("First boulder", ".O.", "T..", "..T") { Since = 10 };

        /// <summary>The first big log of every run, with a trunk on both sides. He only has to stay in the middle.</summary>
        public static readonly Pattern FirstLog = new Pattern("First big log", "TRT", "L=L") { Since = 11 };

        static readonly Pattern[] Authored =
        {
            new Pattern("Weave", ".T.", "T.T") { Until = 0.5 },
            new Pattern("Stairs", "T..", ".T.", "..T") { Until = 0.5 },
            new Pattern("Cross over", "TT.", ".TT") { Until = 0.8 },
            new Pattern("Hop then pick", "LLL", ".T."),
            new Pattern("Duck then pick", "BBB", "T.T"),
            new Pattern("Hop then duck", "LLL", "BBB"),
            new Pattern("Duck then hop", "BBB", "LLL"),
            new Pattern("Hollow log", "TLT", "L.L"),
            new Pattern("Hollow branch", "TBT", "B.B"),
            new Pattern("Grove start", "TL.", ".BL", "T.B"),
            new Pattern("Grove end", "BLT", ".BT"),
            new Pattern("Low road", "LB.", ".LB"),
            // No empty lane, but every lane has an answer.
            new Pattern("Hedge", "LBL", "BLB") { Since = 9, From = 0.2 },
            new Pattern("Log pile", "LLB", "TLL") { Since = 9, From = 0.2 },
            new Pattern("Side doors", "LTL", "TLB") { Since = 9, From = 0.35 },
            // One way through, with a move at the end of it.
            new Pattern("Narrow hop", "TLT", "LLL") { Since = 9, From = 0.5 },
            new Pattern("Two doors", "TLT", "BTL", "TLB") { Since = 9, From = 0.5 },
            new Pattern("Drum roll", "LLL", "BLB", "LLL") { Since = 9, From = 0.65 },
            new Pattern("Far hop", "LTT", "TLT", "TTL") { Since = 9, From = 0.65 },
            new Pattern("Zigzag", "LTT", "TTB") { Since = 9, From = 0.8 },
            new Pattern("Needle", "TLT", "TBT", "LLL") { Since = 9, From = 0.8 },
            // Boulders. One comes into view about 35 m beyond where it meets him, so for two rows after
            // it there may be nothing in its lane but another boulder.
            new Pattern("Step aside", ".O.", "L.B", "T.T") { Since = 10, Until = 0.8 },
            new Pattern("Side swipe", "O..", ".TL", ".BT") { Since = 10, Until = 0.8 },
            new Pattern("Two by two", "O.O", ".L.", ".T.") { Since = 10, Until = 0.8 },
            new Pattern("Roll and hop", "LOL", "B.B", "T.T") { Since = 10, From = 0.2 },
            new Pattern("Cross roll", "O.T", ".TO", ".B.", "TL.") { Since = 10, From = 0.35 },
            new Pattern("Last gap", "TOL", "B.T", "LTB") { Since = 10, From = 0.5 },
            new Pattern("Pincer", "OLO", ".T.", "LBL") { Since = 10, From = 0.5 },
            new Pattern("Rockslide", ".O.", "LOB", "TOL", "B.T", "LTB") { Since = 10, From = 0.65 },
            // Big logs. A log cuts off the lane beyond it, so next to one every lane has to have its own answer.
            new Pattern("High road", "RBT", "=LT") { Since = 11, From = 0.2 },
            new Pattern("Over the top", "RLB", "=BL") { Since = 11, From = 0.2, Until = 0.8 },
            new Pattern("Log and a half", "R.T", "=BT") { Since = 11, From = 0.2, Until = 0.8 },
            new Pattern("Wrong end", "WTL", "=BT") { Since = 11, From = 0.5, Until = 0.9 },
            new Pattern("Two ends", "WTR", "=L=") { Since = 11, From = 0.5 },
            new Pattern("Twin logs", "WRT", "==B", "TOL", "B.T", "LTB") { Since = 11, From = 0.65 },
            new Pattern("Passing place", "RTL", "=LO", "TB.", "LT.") { Since = 11, From = 0.65 },
        };

        /// <summary>Every authored pattern followed by its mirror image. All are equally likely.</summary>
        public static readonly IReadOnlyList<Pattern> All =
            Authored.SelectMany(p => new[] { p, p.Mirror() }).ToArray();

        /// <summary>
        /// Whether one pattern may follow another. A pattern never follows itself or its mirror,
        /// and the same row never comes twice in a row.
        /// </summary>
        public static bool MayFollow(Pattern before, Pattern next)
        {
            Row last = before[before.Count - 1], first = next[0];
            return before.Name != next.Name
                && (last.Left != first.Left || last.Center != first.Center || last.Right != first.Right);
        }
    }
}
