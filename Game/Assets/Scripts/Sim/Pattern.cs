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

        /// <summary>Each row is three letters from left to right. T trunk, L log, B branch, O boulder, . clear.</summary>
        public Pattern(string name, params string[] rows) : this(name, false, rows.Select(Read).ToArray()) { }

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
        public bool Rolls => rows.Any(r => r.Left == Hazard.Boulder || r.Center == Hazard.Boulder || r.Right == Hazard.Boulder);

        public override string ToString() => Mirrored ? $"{Name} mirrored" : Name;

        static Row Read(string lanes)
        {
            if (lanes.Length != 3) throw new ArgumentException($"A row needs three lanes: {lanes}");
            return new Row(0, Hazards[lanes[0]], Hazards[lanes[1]], Hazards[lanes[2]]);
        }

        static readonly Dictionary<char, Hazard> Hazards = new Dictionary<char, Hazard>
        {
            ['.'] = Hazard.None, ['T'] = Hazard.Trunk, ['L'] = Hazard.Log, ['B'] = Hazard.Branch,
            ['O'] = Hazard.Boulder,
        };

        /// <summary>The first boulder of every run. It comes alone, in the middle where he can not miss it.</summary>
        public static readonly Pattern First = new Pattern("First boulder", ".O.", "T..", "..T") { Since = 10 };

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
