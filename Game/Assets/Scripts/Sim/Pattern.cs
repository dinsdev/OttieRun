using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>Two or three rows that belong together. The trail strings these end to end.</summary>
    public sealed class Pattern
    {
        public readonly string Name;
        public readonly bool Mirrored;
        readonly Row[] rows;

        /// <summary>Each row is three letters from left to right. T trunk, L log, B branch, . clear.</summary>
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
            new Pattern(Name, !Mirrored, rows.Select(r => new Row(0, r.Right, r.Center, r.Left)).ToArray());

        public override string ToString() => Mirrored ? $"{Name} mirrored" : Name;

        static Row Read(string lanes)
        {
            if (lanes.Length != 3) throw new ArgumentException($"A row needs three lanes: {lanes}");
            return new Row(0, Hazards[lanes[0]], Hazards[lanes[1]], Hazards[lanes[2]]);
        }

        static readonly Dictionary<char, Hazard> Hazards = new Dictionary<char, Hazard>
        {
            ['.'] = Hazard.None, ['T'] = Hazard.Trunk, ['L'] = Hazard.Log, ['B'] = Hazard.Branch,
        };

        static readonly Pattern[] Authored =
        {
            new Pattern("Weave", ".T.", "T.T"),
            new Pattern("Stairs", "T..", ".T.", "..T"),
            new Pattern("Cross over", "TT.", ".TT"),
            new Pattern("Hop then pick", "LLL", ".T."),
            new Pattern("Duck then pick", "BBB", "T.T"),
            new Pattern("Hop then duck", "LLL", "BBB"),
            new Pattern("Duck then hop", "BBB", "LLL"),
            new Pattern("Hollow log", "TLT", "L.L"),
            new Pattern("Hollow branch", "TBT", "B.B"),
            new Pattern("Grove start", "TL.", ".BL", "T.B"),
            new Pattern("Grove end", "BLT", ".BT"),
            new Pattern("Low road", "LB.", ".LB"),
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
