using System;
using System.Collections.Generic;

namespace OttieRun
{
    public enum PickKind { Berry, Fetched, Powerup, SwarmGone }

    /// <summary>Something he got, stamped with the tick. Index is the berry or the powerup.</summary>
    public readonly struct PickEvent
    {
        public readonly int Tick, Index;
        public readonly PickKind Kind;
        public PickEvent(int tick, PickKind kind, int index) => (Tick, Kind, Index) = (tick, kind, index);
        public override string ToString() => FormattableString.Invariant($"{Tick},{Kind},{Index}");
    }

    /// <summary>
    /// What Ottie picked up. It reads where he is after each tick, and keeps its events apart from those of the simulation.
    /// Berries and fireflies change nothing about a run. The other powerups do, and RunSession and Chase see to that.
    /// </summary>
    public sealed class Basket
    {
        readonly MoveSettings set;
        readonly Pickups pickups;
        readonly int swarm, flight;
        readonly HashSet<int> taken = new HashSet<int>();
        readonly List<(int index, int tick)> flying = new List<(int index, int tick)>();
        int first, firstPowerup, seen, seenPowerup, ends = -1;

        public Pickups Pickups => pickups;
        /// <summary>Strawberries so far.</summary>
        public int Berries { get; private set; }
        public List<PickEvent> Events { get; } = new List<PickEvent>(4096);
        /// <summary>Berries that a firefly is bringing, and the tick each one arrives on.</summary>
        public IReadOnlyList<(int index, int tick)> Flying => flying;
        /// <summary>Whether he carries a ball of yarn. Never more than one.</summary>
        public bool Yarn { get; private set; }
        /// <summary>Whether a berry is gone from its place. For all that the camera can still see.</summary>
        public bool Taken(int index) => taken.Contains(index);
        /// <summary>The same for a powerup.</summary>
        public bool Used(int index) => taken.Contains(~index);

        public Basket(MoveSettings settings, Trail trail) : this(settings, trail, new Pickups(settings, trail)) { }

        /// <summary>Several can share what lies on one trail.</summary>
        public Basket(MoveSettings settings, Trail trail, Pickups pickups)
        {
            (set, this.pickups) = (settings, pickups);
            swarm = (int)Math.Round(trail.Challenge.SwarmTime * RunSim.Rate);
            flight = (int)Math.Round(settings.Pickup.Flight * RunSim.Rate);
        }

        /// <summary>Seconds until the fireflies leave, or 0 without them. Goes by RunSim.PlayTime.</summary>
        public double SwarmLeft(double playTime) => ends < 0 ? 0 : Math.Max(0, ends / (double)RunSim.Rate - playTime);

        /// <summary>Lets go of the yarn. Says whether he had any.</summary>
        internal bool Throw()
        {
            var had = Yarn;
            Yarn = false;
            return had;
        }

        /// <summary>Call once after each tick. Says which powerup he got on it, or null.</summary>
        public Power? Step(RunSim sim)
        {
            Power? got = null;
            var distance = sim.Distance();
            var called = distance;
            if (ends >= 0)
            {
                // What they have set out for they still bring.
                if (sim.Tick < ends) called = distance + sim.Speed() * set.Pickup.Flight;
                else
                {
                    ends = -1;
                    Events.Add(new PickEvent(sim.Tick, PickKind.SwarmGone, -1));
                }
            }
            for (var i = 0; i < flying.Count; i++)
            {
                if (flying[i].tick > sim.Tick) continue;
                Get(sim.Tick, PickKind.Fetched, flying[i].index);
                flying.RemoveAt(i--);
            }
            var reach = set.Pickup.Berry / 2 + set.Pickup.Reach + set.BodyDepth / 2;
            pickups.Reveal(Math.Max(called, distance + reach) + 1);
            var berries = pickups.Berries;
            for (; first < berries.Count && berries[first].Distance < distance - reach; first++) { }
            for (; seen < first && berries[seen].Distance < distance - Course.SeenBehind; seen++) taken.Remove(seen);
            for (var i = first; i < berries.Count && berries[i].Distance < Math.Max(called, distance + reach); i++)
            {
                if (taken.Contains(i)) continue;
                if (berries[i].Distance < distance + reach && Gets(sim, berries[i]))
                {
                    taken.Add(i);
                    Get(sim.Tick, PickKind.Berry, i);
                }
                else if (called > distance && berries[i].Distance > distance)
                {
                    taken.Add(i);
                    flying.Add((i, sim.Tick + flight));
                }
            }
            reach = set.Pickup.Jar / 2 + set.Pickup.Reach + set.BodyDepth / 2;
            var powerups = pickups.Powerups;
            for (; firstPowerup < powerups.Count && powerups[firstPowerup].Distance < distance - reach; firstPowerup++) { }
            for (; seenPowerup < firstPowerup && powerups[seenPowerup].Distance < distance - Course.SeenBehind; seenPowerup++) taken.Remove(~seenPowerup);
            for (var i = firstPowerup; i < powerups.Count && powerups[i].Distance < distance + reach; i++)
            {
                if (taken.Contains(~i) || !Touches(sim, powerups[i].Lane, powerups[i].Height, set.Pickup.Jar)) continue;
                // A second ball stays where it floats.
                if (powerups[i].Kind == Power.Yarn && Yarn) continue;
                taken.Add(~i);
                Events.Add(new PickEvent(sim.Tick, PickKind.Powerup, i));
                got = powerups[i].Kind;
                if (got == Power.Yarn) Yarn = true;
                else if (got == Power.Fireflies) ends = sim.Tick + swarm;
            }
            return got;
        }

        void Get(int tick, PickKind kind, int index)
        {
            Berries++;
            Events.Add(new PickEvent(tick, kind, index));
        }

        /// <summary>Whether his body, and a little more on every side, is over something this wide and high.</summary>
        bool Touches(RunSim sim, int lane, double height, double size)
        {
            var more = size / 2 + set.Pickup.Reach;
            var bottom = sim.Lift();
            var top = bottom + set.StandHeight + (set.SlideHeight - set.StandHeight) * sim.Low();
            return Math.Abs(sim.X - lane * set.LaneWidth) < set.BodyWidth / 2 + more && bottom - more < height && height < top + more;
        }

        /// <summary>On his belly every berry of his lane comes to him, also from the arcs over the logs that he knocks aside.</summary>
        bool Gets(RunSim sim, Berry berry)
        {
            var more = set.Pickup.Berry / 2 + set.Pickup.Reach;
            return sim.OnBelly ? Math.Abs(sim.X - berry.Lane * set.LaneWidth) < set.BodyWidth / 2 + more : Touches(sim, berry.Lane, berry.Height, set.Pickup.Berry);
        }
    }
}
