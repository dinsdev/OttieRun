using System;

namespace OttieRun
{
    /// <summary>
    /// How fast the run goes. Everything that needs the speed asks here. It rises by the same
    /// amount every second until he has run a set distance, then holds. Time and distance each
    /// give the other exactly, so no frame rate or rounding can build up a difference.
    /// </summary>
    public sealed class Pace
    {
        readonly double start, top, gain, climb, full;

        /// <summary>The speed of the practice sequence and of every run saved before Phase 9.</summary>
        public static readonly Pace Steady = new Pace(8, 8, 0);

        /// <summary>Speeds in meters a second, and the meters it takes to get from one to the other.</summary>
        public Pace(double start, double top, double climb)
        {
            if (!(start > 0) || !(top >= start) || !(climb >= 0) || top > start && climb == 0)
                throw new ArgumentException($"A run can not go from {start} to {top} m/s over {climb} m");
            this.start = start;
            this.top = top;
            this.climb = climb;
            gain = top > start ? (top * top - start * start) / (2 * climb) : 0;
            full = gain > 0 ? (top - start) / gain : 0;
        }

        /// <summary>Meters run after this many seconds. Before the start it goes on at the first speed.</summary>
        public double Meters(double seconds)
        {
            if (gain == 0 || seconds < 0) return seconds * start;
            return seconds < full
                ? (start + gain / 2 * seconds) * seconds
                : climb + (seconds - full) * top;
        }

        /// <summary>Seconds it takes to run this many meters.</summary>
        public double Seconds(double meters)
        {
            if (gain == 0) return meters / start;
            return meters < climb
                ? 2 * meters / (start + Math.Sqrt(start * start + 2 * gain * meters))
                : full + (meters - climb) / top;
        }

        /// <summary>Meters a second after this many seconds.</summary>
        public double Speed(double seconds) => Math.Min(top, start + gain * seconds);
    }
}
