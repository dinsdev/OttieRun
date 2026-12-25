using System;
using System.Collections.Generic;

namespace OttieRun
{
    /// <summary>
    /// How fast the run goes. Everything that needs the speed asks here. It rises by the same
    /// amount every second until he has run a set distance, then goes on to the next speed the same
    /// way, or holds after the last. Time and distance each give the other exactly, so no frame rate
    /// or rounding can build up a difference.
    /// </summary>
    public sealed class Pace
    {
        /// <summary>One stretch with the same gain, from a distance and the time he gets there.</summary>
        readonly struct Leg
        {
            public readonly double Meters, Seconds, Speed, Gain;
            public Leg(double meters, double seconds, double speed, double gain) => (Meters, Seconds, Speed, Gain) = (meters, seconds, speed, gain);
        }

        readonly Leg[] legs;

        /// <summary>The speed of the practice sequence and of every run saved before Phase 9.</summary>
        public static readonly Pace Steady = new Pace(8, 8, 0);

        /// <summary>Speeds in meters a second, and the meters it takes to get from one to the other.</summary>
        public Pace(double start, double top, double climb) : this(start, top, climb, double.PositiveInfinity) { }

        /// <summary>
        /// The same climb, but he leaves it after some meters. From there on he goes to each speed in turn, by the
        /// distance given with it, and then holds the last one.
        /// </summary>
        public Pace(double start, double top, double climb, double leave, params (double meters, double speed)[] steps)
        {
            if (!(start > 0) || !(top >= start) || !(climb >= 0) || top > start && climb == 0)
                throw new ArgumentException($"A run can not go from {start} to {top} m/s over {climb} m");
            var gain = top > start ? (top * top - start * start) / (2 * climb) : 0;
            var legs = new List<Leg> { new Leg(0, 0, start, gain) };
            if (gain > 0 && climb <= leave) legs.Add(new Leg(climb, (top - start) / gain, top, 0));
            this.legs = legs.ToArray();
            if (steps.Length == 0) return;
            var (at, time, speed) = (leave, Seconds(leave), Speed(Seconds(leave)));
            if (legs[legs.Count - 1].Meters >= leave) legs.RemoveAt(legs.Count - 1);
            foreach (var step in steps)
            {
                if (!(step.meters > at) || !(step.speed >= speed))
                    throw new ArgumentException($"A run can not go from {speed} m/s at {at} m to {step.speed} m/s at {step.meters} m");
                gain = (step.speed * step.speed - speed * speed) / (2 * (step.meters - at));
                legs.Add(new Leg(at, time, speed, gain));
                time += 2 * (step.meters - at) / (speed + step.speed);
                (at, speed) = step;
            }
            legs.Add(new Leg(at, time, speed, 0));
            this.legs = legs.ToArray();
        }

        Pace(Leg[] legs) => this.legs = legs;

        /// <summary>The fastest it gets, in meters a second.</summary>
        public double Top => legs[legs.Length - 1].Speed;

        /// <summary>The pace of a run that starts as fast as this one is after some meters.</summary>
        public Pace After(double meters)
        {
            if (meters == 0) return this;
            var seconds = Seconds(meters);
            var rest = new List<Leg> { new Leg(0, 0, Speed(seconds), By(meters).Gain) };
            foreach (var leg in legs)
                if (leg.Meters > meters) rest.Add(new Leg(leg.Meters - meters, leg.Seconds - seconds, leg.Speed, leg.Gain));
            return new Pace(rest.ToArray());
        }

        Leg By(double meters)
        {
            var i = 0;
            while (i + 1 < legs.Length && meters >= legs[i + 1].Meters) i++;
            return legs[i];
        }

        int At(double seconds)
        {
            var i = 0;
            while (i + 1 < legs.Length && seconds >= legs[i + 1].Seconds) i++;
            return i;
        }

        /// <summary>Meters run after this many seconds. Before the start it goes on at the first speed.</summary>
        public double Meters(double seconds)
        {
            if (seconds < 0) return seconds * legs[0].Speed;
            var leg = legs[At(seconds)];
            var t = seconds - leg.Seconds;
            return leg.Meters + (leg.Speed + leg.Gain / 2 * t) * t;
        }

        /// <summary>Seconds it takes to run this many meters.</summary>
        public double Seconds(double meters)
        {
            var leg = By(meters);
            var way = meters - leg.Meters;
            return leg.Seconds + (leg.Gain == 0 ? way / leg.Speed : 2 * way / (leg.Speed + Math.Sqrt(leg.Speed * leg.Speed + 2 * leg.Gain * way)));
        }

        /// <summary>Meters a second after this many seconds.</summary>
        public double Speed(double seconds)
        {
            var i = At(seconds);
            var speed = legs[i].Speed + legs[i].Gain * (seconds - legs[i].Seconds);
            return i + 1 < legs.Length ? Math.Min(legs[i + 1].Speed, speed) : speed;
        }
    }
}
