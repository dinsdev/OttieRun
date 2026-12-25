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
        /// <summary>Meters a second at the start and at the most.</summary>
        public double Speed = 8, TopSpeed = 11;
        /// <summary>Meters until everything is as hard as it gets.</summary>
        public double TopAt = 1000;
        /// <summary>Seconds from one row to the next, in the middle of the mix, at the start and at the hardest.</summary>
        public double RowTime = 2, LeastRowTime = 1.3;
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
        /// The phase whose patterns and spacing it uses. Raise it with any change that would give a
        /// seed another trail, and keep the old way for lower numbers. Then saved runs stay the same.
        /// It belongs to the code, so the settings do not hold it.
        /// </summary>
        [NonSerialized] public int Rules = 11;

        /// <summary>
        /// The first build. It never gets harder. Runs saved back then name only a seed and still
        /// need the trail it gave.
        /// </summary>
        public static Challenge Steady => new Challenge { TopSpeed = 8, TopAt = double.PositiveInfinity, Rules = 8 };

        public Pace Pace() => new Pace(Speed, TopSpeed, TopAt);

        public Challenge Copy() => (Challenge)MemberwiseClone();

        /// <summary>0 at the start and 1 once everything is as hard as it gets.</summary>
        public double Climbed(double meters) => meters < TopAt ? meters / TopAt : 1;

        /// <summary>Whether the trail may use a pattern this far in.</summary>
        public bool Allows(Pattern pattern, double meters) => pattern.Since <= Rules && pattern.Fits(Climbed(meters))
            && (!pattern.Rolls || meters >= FirstBoulder) && (!pattern.Rides || meters >= FirstLog);

        /// <summary>Whether a trail this far in is ready for its first boulder.</summary>
        public bool Teaches(double meters) => Pattern.First.Since <= Rules && meters >= FirstBoulder;

        /// <summary>Whether a trail this far in is ready for its first big log.</summary>
        public bool TeachesLogs(double meters) => Pattern.FirstLog.Since <= Rules && meters >= FirstLog;

        /// <summary>Seconds between rows here, before the mix and any extra room.</summary>
        public double RowTimeAt(double meters) => RowTime + (LeastRowTime - RowTime) * Climbed(meters);

        // The mix that keeps the rhythm from settling. 14, 16 and 18 m at the start.
        static readonly double[] Mix = { 0.875, 1, 1.125 };
        const double Extra = 0.1;
        // He may swipe while he falls off the end of a big log. That jump starts when he lands, and it has to be
        // over in time for the next row.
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
            var times = Mix.Select(m => m * usual).Where(t => t >= least).ToArray();
            return times.Length > 1 ? times : new[] { least, least + Extra };
        }

        /// <summary>Where the next row stands, a set time after this one. Rounded up to 5 cm so a log reads well.</summary>
        public static double Next(Row row, double time, Pace pace) =>
            Math.Ceiling(pace.Meters(pace.Seconds(row.Distance) + time) * 20 - 1e-6) / 20;
    }
}
