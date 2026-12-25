using System;
using System.Collections.Generic;

namespace OttieRun
{
    /// <summary>
    /// Feeds touches and keys to the simulation at the game time they happened, then
    /// catches the simulation up to the current frame.
    /// </summary>
    public sealed class RunSession
    {
        readonly Queue<(double time, TouchSample? touch, Swipe? key)> waiting =
            new Queue<(double time, TouchSample? touch, Swipe? key)>();
        readonly SwipeRecognizer recognizer;

        public readonly RunSim Sim;
        /// <summary>Null in the practice sequence, where hits have no consequence.</summary>
        public readonly Chase Chase;
        /// <summary>What he picked up. Null where nothing lies, as in the practice sequence and in runs saved before Phase 12.</summary>
        public readonly Basket Basket;
        public double Time { get; private set; }

        /// <summary>Raised for each touch or key as it is used, with the swipe it produced.</summary>
        public event Action<TouchSample?, Swipe?> Used;

        public RunSession(MoveSettings settings, Course course, double swipeReach, bool chased = false, bool collects = true)
        {
            if (chased) Chase = new Chase(settings);
            Sim = new RunSim(settings, course);
            if (collects && course is Trail { Challenge: { Rules: >= 13 } } trail) Basket = new Basket(settings, trail);
            recognizer = new SwipeRecognizer(swipeReach);
        }

        /// <summary>Seconds between the last tick and the current frame.</summary>
        public double Ahead => Math.Max(0, Time - (double)Sim.Tick / RunSim.Rate);

        /// <summary>Whole meters run. It stops counting at the tag.</summary>
        public int Meters => (int)Math.Floor(Sim.Distance() + 1e-9);
        public bool Over => Chase != null && Chase.Caught;

        public void Add(TouchSample touch) => waiting.Enqueue((touch.Time, touch, null));
        public void Add(Swipe key, double time) => waiting.Enqueue((time, null, key));

        public void Advance(double seconds)
        {
            if (Over) return;
            Time += seconds;
            // The small allowance absorbs rounding when frame times are added up.
            var ticks = (int)Math.Floor(Time * RunSim.Rate + 1e-6);
            while (Sim.Tick < ticks)
            {
                Use((double)Sim.Tick / RunSim.Rate);
                Sim.Step();
                if (Basket?.Step(Sim) == Power.Dewdrop) Sim.Dive(((Trail)Sim.Course).Challenge.BellyTime, ((Trail)Sim.Course).Challenge.BellyFaster);
                Chase?.Step(Sim, Basket);
                if (!Over) continue;
                // Later touches and the rest of this frame no longer count.
                Time = (double)Sim.Tick / RunSim.Rate;
                ClearTouches();
                return;
            }
        }

        public void ClearTouches()
        {
            waiting.Clear();
            recognizer.Clear();
        }

        void Use(double until)
        {
            while (waiting.Count > 0 && waiting.Peek().time <= until + 1e-6)
            {
                var (_, touch, key) = waiting.Dequeue();
                var swipe = touch is TouchSample t ? recognizer.Feed(t) : key;
                Used?.Invoke(touch, swipe);
                if (swipe is Swipe s) Sim.Apply(s);
            }
        }
    }
}
