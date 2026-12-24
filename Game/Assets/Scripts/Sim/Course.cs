using System;
using System.Collections.Generic;

namespace OttieRun
{
    public enum Hazard { None, Trunk, Log, Branch, Boulder }

    /// <summary>
    /// One line of hazards across the trail, by distance from the start. A boulder is still on its
    /// way there. It meets Ottie at this distance.
    /// </summary>
    [Serializable]
    public struct Row
    {
        public double Distance;
        public Hazard Left, Center, Right;

        public Row(double distance, Hazard left, Hazard center, Hazard right)
        {
            Distance = distance;
            Left = left;
            Center = center;
            Right = right;
        }

        /// <summary>Lane is -1 for left, 0 for center and 1 for right.</summary>
        public Hazard this[int lane] => lane < 0 ? Left : lane == 0 ? Center : Right;
    }

    /// <summary>The part of a lane that the middle of one boulder rolls over while it can be seen.</summary>
    public readonly struct Rolling
    {
        public readonly int Row, Lane;
        /// <summary>Where it meets Ottie, where it leaves the view behind him and where it came into view.</summary>
        public readonly double Meets, Near, Far;

        public Rolling(int row, int lane, double meets, double near, double far)
        {
            Row = row;
            Lane = lane;
            Meets = meets;
            Near = near;
            Far = far;
        }
    }

    /// <summary>A fixed list of rows that repeats after a set distance. Trail is the endless one.</summary>
    public class Course
    {
        readonly Row[] rows;
        public readonly double Lap;
        /// <summary>How fast he runs here. A fixed list of rows keeps the steady speed it was laid out for.</summary>
        public Pace Pace { get; set; } = Pace.Steady;

        /// <summary>Meters a second that boulders roll toward him. Challenge has the number for a trail.</summary>
        public double Roll { get; set; } = 4;

        /// <summary>Hazards are drawn from this far ahead of Ottie, past the haze, to this far behind him, past the camera.</summary>
        public const double SeenAhead = 110, SeenBehind = 8;

        protected Course() { }

        public Course(double lap, params Row[] rows)
        {
            Lap = lap;
            this.rows = rows;
        }

        public int RowsPerLap => rows.Length;

        /// <summary>Row by number, counting on through every lap.</summary>
        public virtual Row this[int index]
        {
            get
            {
                var row = rows[index % rows.Length];
                row.Distance += index / rows.Length * Lap;
                return row;
            }
        }

        /// <summary>
        /// Where the middle of a hazard is, this many seconds into the run. Only a boulder moves. It gets
        /// to its row just when Ottie does at the pace of the course, so the clock is all it needs. Pass
        /// the same clock that Ottie's distance comes from, RunSim.Clock.
        /// </summary>
        public double Place(Row row, int lane, double clock) => row[lane] == Hazard.Boulder
            ? row.Distance + Roll * (Pace.Seconds(row.Distance) - clock)
            : row.Distance;

        /// <summary>The boulders of one row and the stretch each one uses. Nothing else may stand there.</summary>
        public IEnumerable<Rolling> Boulders(int index)
        {
            var row = this[index];
            if (row.Left != Hazard.Boulder && row.Center != Hazard.Boulder && row.Right != Hazard.Boulder) yield break;
            var (near, far) = Rolls(row.Distance);
            for (var lane = -1; lane <= 1; lane++)
                if (row[lane] == Hazard.Boulder)
                    yield return new Rolling(index, lane, row.Distance, near, far);
        }

        /// <summary>
        /// How far the middle of a boulder rolls while it is in view, for one that meets him here. The faster
        /// he runs, the shorter that is.
        /// </summary>
        protected (double near, double far) Rolls(double meets)
        {
            if (Roll <= 0) return (meets, meets);
            var contact = Pace.Seconds(meets);
            // He slows for nothing, so the boulder only ever comes closer. Halving finds the moment it is this far ahead.
            double When(double ahead)
            {
                double early = contact - SeenAhead / Roll, late = contact + SeenBehind / Roll;
                for (var i = 0; i < 60; i++)
                {
                    var middle = (early + late) / 2;
                    if (meets + Roll * (contact - middle) - Pace.Meters(middle) > ahead) early = middle;
                    else late = middle;
                }
                return late;
            }
            return (meets + Roll * (contact - When(-SeenBehind)), meets + Roll * (contact - When(SeenAhead)));
        }

        /// <summary>
        /// Null when the boulders of a row touch nothing while they can be seen, or what they roll into. It
        /// goes by the sizes a player sees, which are larger than the solid ones.
        /// </summary>
        public string RollsInto(int index, MoveSettings set)
        {
            foreach (var boulder in Boulders(index))
            {
                var ball = set.Boulder;
                for (var other = index; other >= 0; other--)
                    if (Meets(boulder, ball, other, set) is string before) return before;
                    else if (this[other].Distance < boulder.Near - 2 * ball.Depth) break;
                for (var other = index + 1; ; other++)
                    if (Meets(boulder, ball, other, set) is string after) return after;
                    else if (this[other].Distance > boulder.Far + 2 * ball.Depth) break;
            }
            return null;
        }

        string Meets(Rolling boulder, HazardSize ball, int index, MoveSettings set)
        {
            var row = this[index];
            for (var lane = -1; lane <= 1; lane++)
            {
                if (index == boulder.Row && lane == boulder.Lane) continue;
                var size = set.Size(row[lane]);
                if (size == null || Math.Abs(lane - boulder.Lane) * set.LaneWidth >= (size.Width + ball.Width) / 2) continue;
                var reach = (size.Depth + ball.Depth) / 2;
                // Two boulders roll at the same speed, so they always stay this far apart.
                var clear = row[lane] == Hazard.Boulder
                    ? Math.Abs(Place(row, lane, 0) - Place(this[boulder.Row], boulder.Lane, 0)) >= reach
                    : row.Distance >= boulder.Far + reach || row.Distance <= boulder.Near - reach;
                if (!clear) return $"The boulder in row {boulder.Row} rolls into the {row[lane]} in row {index}";
            }
            return null;
        }

        /// <summary>
        /// The opening from PLAN.md, with contacts at 3, 5, 7 and 9 seconds, then the five
        /// mixed rows from the finished Blender grove, moved 68 m along the trail.
        /// </summary>
        public static Course Practice()
        {
            const Hazard o = Hazard.None, T = Hazard.Trunk, L = Hazard.Log, B = Hazard.Branch;
            return new Course(152,
                new Row(24, o, T, o),
                new Row(40, L, L, L),
                new Row(56, B, B, B),
                new Row(72, T, o, T),
                new Row(88, T, L, o),
                new Row(102, o, B, L),
                new Row(118, T, o, B),
                new Row(136, B, L, T),
                new Row(152, o, B, T));
        }
    }
}
