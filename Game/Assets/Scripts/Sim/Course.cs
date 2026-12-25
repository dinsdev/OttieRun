using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// What stands in one lane of a row. The last three are a big log he can run on. Its near end is a ramp
    /// or a wall, and Along is where it goes on past the row.
    /// </summary>
    public enum Hazard { None, Trunk, Log, Branch, Boulder, Ramp, Wall, Along }

    /// <summary>
    /// One line of hazards across the trail, by distance from the start. A boulder is still on its
    /// way there. It meets Ottie at this distance. A big log has its near end here.
    /// </summary>
    [Serializable]
    public struct Row
    {
        public double Distance;
        public Hazard Left, Center, Right;
        /// <summary>Meters to the far end of the big logs that start here.</summary>
        public double Length;

        public Row(double distance, Hazard left, Hazard center, Hazard right)
        {
            Distance = distance;
            Left = left;
            Center = center;
            Right = right;
            Length = 0;
        }

        /// <summary>Whether any lane has this.</summary>
        public bool Has(Hazard kind) => Left == kind || Center == kind || Right == kind;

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

    /// <summary>One big log. The far end is always blunt, since he only ever sees it from behind.</summary>
    public readonly struct BigLog
    {
        public readonly int Row, Lane;
        public readonly double Start, End;
        /// <summary>Whether he can run up the near end.</summary>
        public readonly bool Ramp;

        public BigLog(int row, int lane, double start, double end, bool ramp)
        {
            Row = row;
            Lane = lane;
            Start = start;
            End = end;
            Ramp = ramp;
        }

        /// <summary>Height of its top at a distance from the start of the run, and 0 before and after it.</summary>
        public double Top(BigLogSize size, double distance) => distance < Start || distance > End ? 0
            : Ramp ? size.Rise(distance - Start) : size.Height;
    }

    /// <summary>A fixed list of rows that repeats after a set distance. Trail is the endless one.</summary>
    public class Course
    {
        readonly Row[] rows;
        readonly BigLog[] logs;
        public readonly double Lap;
        /// <summary>How fast he runs here. A fixed list of rows keeps the steady speed it was laid out for.</summary>
        public Pace Pace { get; set; } = Pace.Steady;

        /// <summary>Meters a second that boulders roll toward him. Challenge has the number for a trail.</summary>
        public double Roll { get; set; } = 4;

        /// <summary>
        /// Seconds before a jump or slide ends from which on the next one waits for it. A swipe made earlier does
        /// nothing. Here every one waits. Challenge has the number for a trail.
        /// </summary>
        public double SwipeAhead { get; set; } = double.PositiveInfinity;

        /// <summary>Hazards are drawn from this far ahead of Ottie, past the haze, to this far behind him, past the camera.</summary>
        public const double SeenAhead = 110, SeenBehind = 8;

        protected Course() { }

        /// <summary>The big logs that start in one row.</summary>
        protected static IEnumerable<BigLog> LogsOf(Row row, int index)
        {
            for (var lane = -1; lane <= 1; lane++)
                if (row[lane] == Hazard.Ramp || row[lane] == Hazard.Wall)
                    yield return new BigLog(index, lane, row.Distance, row.Distance + row.Length, row[lane] == Hazard.Ramp);
        }

        public Course(double lap, params Row[] rows)
        {
            Lap = lap;
            this.rows = rows;
            logs = rows.SelectMany((row, i) => LogsOf(row, i)).ToArray();
            longest = logs.Length == 0 ? 0 : logs.Max(l => l.End - l.Start);
        }

        /// <summary>How long the longest big log is.</summary>
        protected double longest;

        /// <summary>
        /// Big logs from the start of the run on, counting on through every lap. A trail counts the ones it has
        /// made so far, so ask LogNear first.
        /// </summary>
        public virtual int LogCount => logs.Length == 0 ? 0 : int.MaxValue;
        public virtual BigLog Log(int index)
        {
            var (log, lap) = (logs[index % logs.Length], index / logs.Length);
            return new BigLog(log.Row + lap * rows.Length, log.Lane, log.Start + lap * Lap, log.End + lap * Lap, log.Ramp);
        }

        /// <summary>Make sure that everything up to this distance is known.</summary>
        protected virtual void Reveal(double distance) { }

        /// <summary>The first big log that may reach this far.</summary>
        public int LogNear(double distance)
        {
            Reveal(distance);
            int low = 0, high = LogCount;
            while (low < high)
            {
                var middle = low + (high - low) / 2;
                if (Log(middle).Start < distance - longest) low = middle + 1;
                else high = middle;
            }
            return low;
        }

        /// <summary>
        /// Height of the ground he could stand on, by where it is across and along the trail. It is 0 on the
        /// trail itself. It follows from the trail alone, so anything may ask at any time.
        /// </summary>
        public double Ground(MoveSettings set, double x, double distance) => Ground(set, x, distance, LogNear(distance));

        /// <summary>The same for a caller that knows which log to start with.</summary>
        internal double Ground(MoveSettings set, double x, double distance, int from)
        {
            double left = 0, right = 0;
            for (var i = from; i < LogCount; i++)
            {
                var log = Log(i);
                if (log.Start > distance) break;
                var top = log.Top(set.BigLog, distance);
                if (top <= 0) continue;
                var off = x - log.Lane * set.LaneWidth;
                if (Math.Abs(off) <= set.BigLog.TopWidth / 2) return top;
                if (Math.Abs(off) >= set.LaneWidth) continue;
                if (off > 0) left = top;
                else right = top;
            }
            // Two logs side by side hold him over the narrow crack between them.
            return Math.Min(left, right);
        }

        /// <summary>The height of a whole lane, measured along its middle.</summary>
        public double LaneGround(MoveSettings set, int lane, double distance) => Ground(set, lane * set.LaneWidth, distance);

        /// <summary>How steep the ground is there, in meters up for each meter along, averaged over this far both ways.</summary>
        public double Slope(MoveSettings set, double x, double distance, double around)
        {
            Reveal(distance + around);
            for (var i = LogNear(distance - around); i < LogCount && Log(i).Start < distance + around; i++)
            {
                var log = Log(i);
                if (log.Ramp && Math.Abs(x - log.Lane * set.LaneWidth) <= set.BigLog.TopWidth / 2 && distance < log.End)
                    return (set.BigLog.Rise(distance + around - log.Start) - set.BigLog.Rise(distance - around - log.Start)) / (2 * around);
            }
            return 0;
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
        /// the same clock that Ottie's distance comes from, RunSim.TrailClock.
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
                for (var i = LogNear(boulder.Near - 2 * ball.Depth); i < LogCount && Log(i).Start < boulder.Far + ball.Depth; i++)
                {
                    var log = Log(i);
                    if (Math.Abs(log.Lane - boulder.Lane) * set.LaneWidth < (set.BigLog.Width + ball.Width) / 2
                        && log.Start < boulder.Far + ball.Depth / 2 && log.End > boulder.Near - ball.Depth / 2)
                        return $"The boulder in row {boulder.Row} rolls into the big log in row {log.Row}";
                }
            }
            return null;
        }

        /// <summary>Null when the big logs that start in a row have their lane to themselves, or what is in the way.</summary>
        public string LogRunsInto(int index, MoveSettings set)
        {
            foreach (var log in LogsOf(this[index], index))
            {
                if (log.End - log.Start < (log.Ramp ? set.BigLog.Ramp : 0) + 1) return $"The big log in row {index} is too short";
                for (var other = Math.Max(0, index - 1); other <= index + 1 || this[other].Distance < log.End + 2; other++)
                {
                    var (row, kind) = (this[other], this[other][log.Lane]);
                    if (other == index || kind == Hazard.None) continue;
                    if (kind == Hazard.Along)
                    {
                        if (other > index && row.Distance > log.End) return $"The big log in row {index} ends before row {other}";
                        continue;
                    }
                    // Boulders move, so RollsInto has them.
                    if (kind == Hazard.Boulder) continue;
                    var clear = kind == Hazard.Ramp || kind == Hazard.Wall
                        ? row.Distance > log.End || row.Distance + row.Length < log.Start
                        : Math.Max(log.Start - row.Distance, row.Distance - log.End) >= set.Size(kind).Depth / 2;
                    if (!clear) return $"The big log in row {index} runs into the {kind} in row {other}";
                }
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
