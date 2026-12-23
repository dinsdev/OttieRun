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
        public double Time { get; private set; }

        /// <summary>Raised for each touch or key as it is used, with the swipe it produced.</summary>
        public event Action<TouchSample?, Swipe?> Used;

        public RunSession(MoveSettings settings, Course course, double swipeReach)
        {
            Sim = new RunSim(settings, course);
            recognizer = new SwipeRecognizer(swipeReach);
        }

        /// <summary>Seconds between the last tick and the current frame.</summary>
        public double Ahead => Math.Max(0, Time - (double)Sim.Tick / RunSim.Rate);

        public void Add(TouchSample touch) => waiting.Enqueue((touch.Time, touch, null));
        public void Add(Swipe key, double time) => waiting.Enqueue((time, null, key));

        public void Advance(double seconds)
        {
            Time += seconds;
            // The small allowance absorbs rounding when frame times are added up.
            var ticks = (int)Math.Floor(Time * RunSim.Rate + 1e-6);
            while (Sim.Tick < ticks)
            {
                Use((double)Sim.Tick / RunSim.Rate);
                Sim.Step();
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
