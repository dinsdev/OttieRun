using System.Collections.Generic;
using System.Linq;

namespace OttieRun.Tests
{
    /// <summary>Short runs for the movement and collision tests.</summary>
    static class Runs
    {
        public const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Branch = Hazard.Branch,
            Boulder = Hazard.Boulder;

        /// <summary>The start, the end of the old climb, two speeds between and the fastest a run gets.</summary>
        public static readonly double[] Speeds = { 8, 9.5, 11, 12.5, new Challenge().Pace().Top };

        /// <summary>A trail with one row at 24 m and nothing else for a long way.</summary>
        public static RunSim Row(Hazard left, Hazard center, Hazard right) =>
            new RunSim(new MoveSettings(), new Course(100000, new Row(24, left, center, right)));

        public static RunSim Clear() => Row(None, None, None);

        public static void Go(this RunSim sim, int ticks)
        {
            for (var i = 0; i < ticks; i++) sim.Step();
        }

        /// <summary>Play swipes at fixed ticks until the row is well behind.</summary>
        public static RunSim Play(this RunSim sim, params (int tick, Swipe swipe)[] swipes)
        {
            var next = 0;
            while (sim.Tick < 480)
            {
                while (next < swipes.Length && swipes[next].tick <= sim.Tick) sim.Apply(swipes[next++].swipe);
                sim.Step();
            }
            return sim;
        }

        public static int Count(this RunSim sim, EventKind kind) => sim.Events.Count(e => e.Kind == kind);

        /// <summary>The longest unbroken stretch of ticks for which a swipe clears the row.</summary>
        public static (int first, int last) Window(Hazard kind, Swipe swipe)
        {
            var clear = new List<int>();
            for (var tick = 200; tick < 420; tick++)
                if (Row(None, kind, None).Play((tick, swipe)).Hits == 0) clear.Add(tick);
            return clear.Count == 0 ? (0, -1) : (clear.First(), clear.Last());
        }
    }
}
