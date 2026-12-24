using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun.Tests
{
    /// <summary>Every way on and off a big log, one by one, for the films and for the checks of what they show.</summary>
    static class LogWays
    {
        const Hazard None = Hazard.None, Trunk = Hazard.Trunk, Log = Hazard.Log, Ramp = Hazard.Ramp, Wall = Hazard.Wall;

        /// <summary>Where the big log begins, in a tile that can be sunny or dark, and how long one is that lasts 1.8 seconds.</summary>
        public const double Start = 113;
        public static double Long(double speed) => 1.8 * speed;

        public sealed class Way
        {
            public Course Course;
            public (double at, Swipe swipe)[] Swipes;
            public bool Tags;
        }

        static readonly Dictionary<string, Func<double, Way>> Ways = new Dictionary<string, Func<double, Way>>
        {
            ["ramp-and-end"] = v => One(v, Ramp),
            ["ramp-jumps"] = v => One(v, Ramp, (Start - 1, Swipe.Up), (Start + 0.95 * v, Swipe.Up)),
            ["ramp-slide"] = v => One(v, Ramp, (Start + 4, Swipe.Down)),
            ["jump-off-end"] = v => One(v, Ramp, (Start + Long(v) - 0.6, Swipe.Up)),
            ["off-left"] = v => One(v, Ramp, (Start + 0.9 * v, Swipe.Left)),
            ["off-right"] = v => One(v, Ramp, (Start + 0.9 * v, Swipe.Right)),
            ["jump-off-side"] = v => One(v, Ramp, (Start + 0.8 * v, Swipe.Up), (Start + 0.85 * v, Swipe.Left)),
            // The foot of the ramp is low enough to step onto, and a jump reaches further up it.
            ["on-from-side"] = v => One(v, Ramp, (Start - 6, Swipe.Left), (Start - 0.05 * v, Swipe.Right)),
            ["jump-on-from-side"] = v => One(v, Ramp, (Start - 6, Swipe.Left), (Start - 0.15 * v, Swipe.Up), (Start, Swipe.Right)),
            // The top is too high to jump onto from the trail.
            ["jump-into-side"] = v => One(v, Ramp, (Start - 6, Swipe.Left), (Start + 0.6 * v, Swipe.Up), (Start + 0.7 * v, Swipe.Right)),
            ["into-side"] = v => One(v, Ramp, (Start - 6, Swipe.Left), (Start + 0.7 * v, Swipe.Right)),
            ["blunt-end"] = v => One(v, Wall),
            ["blunt-end-jump"] = v => One(v, Wall, (Start - 0.36 * v, Swipe.Up)),
            ["blunt-end-late-jump"] = v => One(v, Wall, (Start - 0.05 * v, Swipe.Up)),
            ["two-logs"] = v => new Way
            {
                Course = At(v, new Row(Start, None, Ramp, Ramp) { Length = Long(v) }),
                Swipes = new[] { (Start + 0.6 * v, Swipe.Right), (Start + 1.1 * v, Swipe.Left) },
            },
            ["tag-on-top"] = v => Tagged(v, new Row(Start, None, Ramp, None) { Length = 26 }, new Row(Start + 12, None, Trunk, None)),
            ["tag-at-blunt-end"] = v => Tagged(v, new Row(Start, None, Wall, None) { Length = 26 }),
            ["tag-beside"] = v => Tagged(v, new Row(Start, None, None, Wall) { Length = 26 }, new Row(Start + 8, None, Trunk, None)),
            ["tag-between"] = v => Tagged(v, new Row(Start, Wall, None, Wall) { Length = 26 }, new Row(Start + 8, None, Trunk, None)),
        };

        public static IEnumerable<string> Names => Ways.Keys;
        public static Way Get(string name, double speed) => Ways[name](speed);

        static Course At(double speed, params Row[] rows) => new Course(100000, rows) { Pace = new Pace(speed, speed, 0) };

        static Way One(double speed, Hazard end, params (double, Swipe)[] swipes) => new Way
        {
            Course = At(speed, new Row(Start, None, end, None) { Length = Long(speed) }),
            Swipes = swipes,
        };

        /// <summary>A trunk makes Luna close in first, so the next hit ends the run.</summary>
        static Way Tagged(double speed, params Row[] rows) => new Way
        {
            Course = At(speed, rows.Prepend(new Row(Start - 20, None, Trunk, None)).ToArray()),
            Swipes = Array.Empty<(double, Swipe)>(),
            Tags = true,
        };
    }
}
