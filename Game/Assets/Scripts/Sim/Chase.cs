using System;

namespace OttieRun
{
    /// <summary>
    /// Luna's rules. The first hit brings her close for a fixed time. A clean stretch sends her
    /// back. A hit in another row while she is close ends the run.
    /// </summary>
    public sealed class Chase
    {
        readonly int window;

        public bool Close { get; private set; }
        public bool Caught { get; private set; }
        /// <summary>The tick of the hit that brought her close.</summary>
        public int Since { get; private set; } = -1;

        public Chase(MoveSettings settings) => window = (int)Math.Round(settings.ChaseTime * RunSim.Rate);

        /// <summary>Call once after each tick. Game time only, so a pause cannot shake her off.</summary>
        public void Step(RunSim sim)
        {
            if (Caught) return;
            // She drops back first, so a hit on the very last tick starts a new chase.
            if (Close && sim.Tick - Since >= window)
            {
                Close = false;
                sim.Note(EventKind.Safe);
            }
            if (sim.LastHitTick != sim.Tick) return;
            if (Close)
            {
                Caught = true;
                sim.Note(EventKind.Tagged);
                return;
            }
            Close = true;
            Since = sim.Tick;
            sim.Note(EventKind.Chased);
        }
    }
}
