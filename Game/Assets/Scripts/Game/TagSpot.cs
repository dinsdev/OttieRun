using System;

namespace OttieRun
{
    /// <summary>
    /// Where the tag plays. On open trail he brakes where he is and Luna comes up on the side with more room.
    /// On a big log both stay on the top, and beside one both keep clear of its bark.
    /// </summary>
    public readonly struct TagSpot
    {
        // How far he and she reach from his middle to the side, with fur, and the side step that puts both on the top.
        const double His = 0.50, Hers = 0.95, OnTop = 0.33;

        /// <summary>1 when Luna stands to his right and -1 to his left.</summary>
        public readonly int Side;
        /// <summary>His place across the trail and the height of the ground there, once he has stopped.</summary>
        public readonly float X, Floor;
        /// <summary>Whether he gets there by way of the blunt end.</summary>
        public readonly bool Climbs;

        TagSpot(int side, double x, double floor, bool climbs) => (Side, X, Floor, Climbs) = (side, (float)x, (float)floor, climbs);

        /// <summary>1 to his right or -1 to his left. Always the side with more trail.</summary>
        public static int Roomy(double x) => x > 0.5 ? -1 : 1;

        /// <summary>
        /// Her side of a log. In a side lane that is toward the middle of the trail, or she would be off the
        /// screen. In the middle lane he keeps the side he is on.
        /// </summary>
        static int Inward(BigLog log, double x, double middle) =>
            log.Lane != 0 || Math.Abs(x - middle) < 0.05 ? Roomy(middle) : x < middle ? 1 : -1;

        /// <summary>Look at where he is at the second hit and at the way he still slides.</summary>
        public static TagSpot Find(RunSim sim, MoveSettings set, double braking)
        {
            var (course, distance, x) = (sim.Course, sim.Distance(), sim.X);
            var side = Roomy(x);
            if (course.LogCount == 0) return new TagSpot(side, x, 0, false);
            var climbs = sim.Pose == Pose.Climb;
            for (var i = course.LogNear(distance); i < course.LogCount && course.Log(i).Start < distance + braking; i++)
            {
                var log = course.Log(i);
                var middle = log.Lane * set.LaneWidth;
                if (log.End < distance || Math.Abs(x - middle) > set.BigLog.TopWidth / 2 || !climbs && !log.Ramp && sim.Lift() < set.BigLog.Height / 2) continue;
                // He stops on it, a little to one side so that she fits next to him. Near the end he slides off it.
                if (log.End < distance + braking + 1) return new TagSpot(side, x, 0, climbs);
                side = Inward(log, x, middle);
                return new TagSpot(side, middle - side * OnTop, log.Top(set.BigLog, distance + braking), climbs);
            }
            // Beside one. Each keeps his distance from the bark.
            double low = double.NegativeInfinity, high = double.PositiveInfinity;
            BigLog nearest = default;
            for (var i = course.LogNear(distance - 1); i < course.LogCount && course.Log(i).Start < distance + braking + 0.6; i++)
            {
                var log = course.Log(i);
                if (log.End < distance - 1) continue;
                var middle = log.Lane * set.LaneWidth;
                if (nearest.End <= 0 || Math.Abs(x - middle) < Math.Abs(x - nearest.Lane * set.LaneWidth)) nearest = log;
                if (x > middle) low = Math.Max(low, middle + set.BigLog.Width / 2);
                else high = Math.Min(high, middle - set.BigLog.Width / 2);
            }
            if (high - low < 2 * His)
            {
                // Two logs side by side leave no room between them. He was on his way up the nearer one.
                var middle = nearest.Lane * set.LaneWidth;
                side = Inward(nearest, x, middle);
                return new TagSpot(side, middle - side * OnTop, nearest.Top(set.BigLog, distance + braking), climbs);
            }
            var rest = Math.Min(Math.Max(x, low + His), high - His);
            bool Fits(int way) => way > 0 ? rest + Hers <= high : rest - Hers >= low;
            if (!Fits(side))
            {
                if (Fits(-side)) side = -side;
                // Between two logs. He makes room for her.
                else rest = side > 0 ? Math.Max(low + His, high - Hers) : Math.Min(high - His, low + Hers);
            }
            return new TagSpot(side, rest, 0, false);
        }
    }

    /// <summary>What the side of a big log does to the picture of someone next to it.</summary>
    public static class Bark
    {
        /// <summary>
        /// The solid part of a log is a little narrower than its bark, so a body would sink in. This moves the
        /// picture out until this much is between it and the log's middle. It does nothing to someone on top.
        /// </summary>
        public static float Clear(Course course, MoveSettings set, double x, double lift, double distance, double keep)
        {
            for (var i = course.LogNear(distance - 0.3); i < course.LogCount && course.Log(i).Start < distance + 0.3; i++)
            {
                var log = course.Log(i);
                var off = x - log.Lane * set.LaneWidth;
                if (log.End < distance - 0.3 || Math.Abs(off) >= keep || Math.Abs(off) < set.BigLog.TopWidth / 2) continue;
                var under = log.Top(set.BigLog, Math.Min(Math.Max(distance, log.Start), log.End)) - lift;
                // It grows with how far he is below the top, so nobody jumps sideways in the picture.
                var share = Math.Max(0, Math.Min(1, (under - 0.3) / 0.3));
                x += Math.Sign(off) * (keep - Math.Abs(off)) * share;
            }
            return (float)x;
        }
    }
}
