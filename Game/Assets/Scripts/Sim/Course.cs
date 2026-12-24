using System;

namespace OttieRun
{
    public enum Hazard { None, Trunk, Log, Branch }

    /// <summary>One line of hazards across the trail, by distance from the start.</summary>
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

    /// <summary>A fixed list of rows that repeats after a set distance. Trail is the endless one.</summary>
    public class Course
    {
        readonly Row[] rows;
        public readonly double Lap;
        /// <summary>How fast he runs here. A fixed list of rows keeps the steady speed it was laid out for.</summary>
        public Pace Pace { get; set; } = Pace.Steady;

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
