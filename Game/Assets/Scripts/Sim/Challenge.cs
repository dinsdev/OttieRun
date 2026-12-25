using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// How a run gets harder. Speed and rows change together over the same stretch and then stay.
    /// The trail reads these, so a seed gives the same run only while they are the same.
    /// </summary>
    [Serializable]
    public class Challenge
    {
        /// <summary>Meters a second at the start, and what it climbs to.</summary>
        public double Speed = 8, ClimbSpeed = 11;
        /// <summary>Meters that the climb takes. Up to rules 11 everything stays as it is after that.</summary>
        public double ClimbAt = 1000;
        /// <summary>Seconds from one row to the next, in the middle of the mix, at the start and at the end of the climb.</summary>
        public double RowTime = 2, ClimbRowTime = 1.3;
        /// <summary>
        /// From rules 12 on the run leaves the climb here and gets harder every 500 m. Before this it is
        /// the run of rules 11, row for row.
        /// </summary>
        public double StepsFrom = 500;
        /// <summary>By here most of the easy patterns are gone, and rows are this many seconds apart.</summary>
        public double EasyUntil = 700, EasyRowTime = 1.5;
        /// <summary>The end of the first step, the steepest: meters, meters a second and seconds between rows.</summary>
        public double SteepAt = 1000, SteepSpeed = 11.3, SteepRowTime = 1.28;
        /// <summary>
        /// The end of the last step. Speed and rows get there evenly and then stay. This is the one number
        /// for the fastest a run gets.
        /// </summary>
        public double LastAt = 5000, LastSpeed = 13, LastRowTime = 1.04;
        /// <summary>
        /// From rules 12 on a jump or slide swiped during another one waits only when it comes this many seconds
        /// or less before the end of that one. An earlier swipe does nothing. With 1 every swipe waits, as it did
        /// up to rules 11. A proposal, for Din to try on the phone.
        /// </summary>
        public double SwipeAhead = 0.2;
        /// <summary>Starts a run as hard as it is after this many meters. For looking at one step, never for a real run.</summary>
        public double Ahead = 0;
        /// <summary>Meters a second that boulders roll toward him.</summary>
        public double BoulderSpeed = 4;
        /// <summary>
        /// The first pattern to start after this many meters is one boulder on its own, and others may
        /// follow once it has passed. He gets this many clear seconds to watch it come.
        /// </summary>
        public double FirstBoulder = 150, FirstBoulderTime = 3;
        /// <summary>
        /// The same for the first big log. It meets him after this many meters, with this many clear seconds before it.
        /// </summary>
        public double FirstLog = 300, FirstLogTime = 3;
        /// <summary>
        /// The least seconds from the near end of a big log to the far end, at any speed. A first row that hides
        /// the next one makes it a little longer.
        /// </summary>
        public double LogTime = 1.8;
        /// <summary>
        /// Seconds into a run until the first powerup, seconds from one to the next and how much sooner or later
        /// that may be. Then how long the fireflies stay. Two are never there at once.
        /// </summary>
        public double FirstPowerup = 25, PowerupEvery = 30, PowerupSpread = 4, SwarmTime = 8;
        /// <summary>
        /// A slide on his belly takes at least this many seconds, and the trail clock runs this many times faster in it. No
        /// dewdrop lies where the slide would find no end within BellyMost seconds.
        /// </summary>
        public double BellyTime = 4, BellyFaster = 1.25, BellyMost = 6;
        /// <summary>
        /// Which patterns and spacing it uses. Up to 11 this is also the phase, and later ones are not. Raise it with any change that would give a
        /// seed another trail, and keep the old way for lower numbers. Then saved runs stay the same.
        /// It belongs to the code, so the settings do not hold it.
        /// </summary>
        [NonSerialized] public int Rules = 14;

        /// <summary>
        /// The first build. It never gets harder. Runs saved back then name only a seed and still
        /// need the trail it gave.
        /// </summary>
        public static Challenge Steady => new Challenge { ClimbSpeed = 8, ClimbAt = double.PositiveInfinity, Rules = 8 };

        /// <summary>A run that is at its hardest from the first meter.</summary>
        public static Challenge Hardest => new Challenge { Ahead = new Challenge().LastAt };

        const double StepLength = 500;

        public Pace Pace()
        {
            if (Rules < 12) return new Pace(Speed, ClimbSpeed, ClimbAt);
            if (!(SteepAt < LastAt && LastAt < double.PositiveInfinity && Ahead >= 0 && Ahead < double.PositiveInfinity))
                throw new ArgumentException("The last step has to end after the first, and a run can not start before its start");
            var steps = new List<(double, double)>();
            var leave = new Pace(Speed, ClimbSpeed, ClimbAt);
            var first = leave.Speed(leave.Seconds(StepsFrom));
            steps.Add((EasyUntil, Between(EasyUntil, StepsFrom, first, SteepAt, SteepSpeed)));
            for (var at = SteepAt; at < LastAt; at += StepLength) steps.Add((at, Between(at, SteepAt, SteepSpeed, LastAt, LastSpeed)));
            steps.Add((LastAt, LastSpeed));
            return new Pace(Speed, ClimbSpeed, ClimbAt, StepsFrom, steps.ToArray()).After(Ahead);
        }

        /// <summary>The value at a distance on a straight line from one distance to another.</summary>
        static double Between(double at, double from, double first, double to, double last) =>
            first + (last - first) * (at - from) / (to - from);

        public Challenge Copy() => (Challenge)MemberwiseClone();

        /// <summary>0 at the start and 1 at the end of the climb.</summary>
        double Climbed(double meters) => meters < ClimbAt ? meters / ClimbAt : 1;

        /// <summary>Whether a run this far in, counted from a real start, has left the climb.</summary>
        bool Steps(double real) => Rules >= 12 && real >= StepsFrom;

        /// <summary>
        /// How often a pattern comes this far in, compared with the others. 0 keeps it out, and before the
        /// steps all the others count the same.
        /// </summary>
        public double Weight(Pattern pattern, double meters)
        {
            if (pattern.Since > Rules || pattern.Rolls && meters < FirstBoulder || pattern.Rides && meters < FirstLog) return 0;
            var real = meters + Ahead;
            if (!Steps(real)) return pattern.Since < 12 && pattern.Fits(Climbed(real)) ? 1 : 0;
            // The late patterns of the climb all come at once.
            if (real < pattern.Starts || pattern.Since < 12 && !pattern.Fits(Climbed(real)) && !pattern.Late) return 0;
            var often = pattern.Often;
            return real < EasyUntil ? Between(real, StepsFrom, often[0], EasyUntil, often[1])
                : real < SteepAt ? Between(real, EasyUntil, often[1], SteepAt, often[2])
                : real < LastAt ? Between(real, SteepAt, often[2], LastAt, often[3])
                : often[3];
        }

        /// <summary>Whether the trail may use a pattern this far in.</summary>
        public bool Allows(Pattern pattern, double meters) => Weight(pattern, meters) > 0;

        /// <summary>Whether patterns come with their weights here. Up to rules 11 and before the steps they are all alike.</summary>
        public bool Weighs(double meters) => Steps(meters + Ahead);

        /// <summary>Whether a trail this far in is ready for its first boulder.</summary>
        public bool Teaches(double meters) => Pattern.First.Since <= Rules && meters >= FirstBoulder;

        /// <summary>Whether a trail this far in is ready for its first big log.</summary>
        public bool TeachesLogs(double meters) => Pattern.FirstLog.Since <= Rules && meters >= FirstLog;

        // After this many rows with nowhere to rest, a breather comes.
        const int Tiring = 32;

        /// <summary>Whether a trail owes him a breather after this many rows without the same lane free twice in a row.</summary>
        public bool Tires(double meters, int rows) => Steps(meters + Ahead) && rows >= Tiring;

        /// <summary>Seconds between rows here, before the mix and any extra room.</summary>
        public double RowTimeAt(double meters)
        {
            var real = meters + Ahead;
            if (!Steps(real)) return RowTime + (ClimbRowTime - RowTime) * Climbed(real);
            return real < EasyUntil ? Between(real, StepsFrom, RowTime + (ClimbRowTime - RowTime) * Climbed(StepsFrom), EasyUntil, EasyRowTime)
                : real < SteepAt ? Between(real, EasyUntil, EasyRowTime, SteepAt, SteepRowTime)
                : real < LastAt ? Between(real, SteepAt, SteepRowTime, LastAt, LastRowTime)
                : LastRowTime;
        }

        // The mix that keeps the rhythm from settling. 14, 16 and 18 m at the start.
        static readonly double[] Mix = { 0.875, 1, 1.125 };
        const double Extra = 0.1, LastExtra = 0.04;
        // On the steps rows come close enough for these to matter. A trunk or a boulder at the side hides the next
        // row in its lane until he has left it, and every swipe takes a hand some time.
        const double AfterTrunk = 1.12, OneSwipe = 0.9, MoreSwipes = 0.2;
        // He may swipe while he falls off the end of a big log. That jump or slide has to be over in time for
        // the next row.
        const double AfterLog = 1.50;

        /// <summary>
        /// Every time the trail may leave after a row. A row that hides the next one needs more
        /// room, so a time too short for that gives way to the least that is fair. A row that a big log
        /// goes on past waits for most of the log.
        /// </summary>
        public IReadOnlyList<double> TimesAfter(Row row, Pace pace, Row next = default)
        {
            var usual = RowTimeAt(row.Distance);
            var hides = Reach.Hides(row);
            var least = hides is double past ? Reach.Sight + pace.Seconds(row.Distance + past) - pace.Seconds(row.Distance) : 0;
            if (row.Has(Hazard.Along)) least = Math.Max(least, AfterLog);
            if (next.Has(Hazard.Along))
                return new[] { Math.Max(least, LogTime - Trail.Tail / pace.Speed(pace.Seconds(row.Distance) + LogTime)) };
            var (floor, extra) = (0.0, Extra);
            if (Steps(row.Distance + Ahead))
            {
                floor = OneSwipe + MoreSwipes * (Swipes(row, next) - 1);
                if (row.Has(Hazard.Trunk) || row.Has(Hazard.Boulder)) floor = Math.Max(floor, AfterTrunk);
                extra = Between(Math.Min(LastAt, Math.Max(SteepAt, row.Distance + Ahead)), SteepAt, Extra, LastAt, LastExtra);
            }
            var times = Mix.Select(m => Math.Max(floor, m * usual)).Where(t => t >= least).ToArray();
            return times.Length > 1 ? times : new[] { least, least + extra };
        }

        /// <summary>The most swipes the next row can ask for from any lane he may be in, by the shortest way.</summary>
        static int Swipes(Row row, Row next)
        {
            static bool Shut(Hazard h) => h is Hazard.Trunk or Hazard.Boulder or Hazard.Wall or Hazard.Along;
            var most = 1;
            for (var lane = -1; lane <= 1; lane++)
            {
                if (Shut(row[lane]) && row[lane] != Hazard.Along) continue;
                var least = int.MaxValue;
                for (var to = -1; to <= 1; to++)
                    if (!Shut(next[to]))
                        least = Math.Min(least, Math.Abs(to - lane) + (next[to] is Hazard.Log or Hazard.Branch ? 1 : 0));
                if (least < int.MaxValue) most = Math.Max(most, least);
            }
            return most;
        }

        /// <summary>Where the next row stands, a set time after this one. Rounded up to 5 cm so a log reads well.</summary>
        public static double Next(Row row, double time, Pace pace) =>
            Math.Ceiling(pace.Meters(pace.Seconds(row.Distance) + time) * 20 - 1e-6) / 20;
    }
}
