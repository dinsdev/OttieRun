using System;
using System.Collections.Generic;

namespace OttieRun
{
    /// <summary>
    /// Says what a run sounds and feels like. It only reads what the simulation did, the way OttieMoves does, so
    /// it can not change a run or a replay. Every rule about which moment makes which sound is in this file.
    /// </summary>
    public sealed class RunCues
    {
        /// <summary>How long after the thud her growl and the purr come.</summary>
        const float Growl = 0.15f;
        // After the thud of a hit that the ball takes, and from the dewdrop until he is down in the water.
        const float Spring = 0.08f, Dives = 0.1f;
        // The run frames on which a foot comes down.
        const float Stride = 24;
        static readonly float[] Down = { 1, 13 };
        // Higher than this he is on a big log and not on the trail.
        const double OnTop = 0.2;
        // A boulder is felt this many seconds before it reaches him.
        const double Felt = 0.35;
        /// <summary>Seconds that a boulder is heard before it reaches him, and after.</summary>
        public const double Coming = 3, Gone = 0.6;

        int read, picked, boulder, felt;
        EventKind? up;          // What took him off his feet
        float stepped;
        bool belly;             // On his belly, or on his way down to it

        /// <summary>Whether Luna is close enough for the chase music.</summary>
        public bool Chased { get; private set; }
        /// <summary>Whether she gave up since the last look. The calm tune comes back on the next beat.</summary>
        public bool Relieved { get; private set; }
        /// <summary>Whether he slides through the water, and not still falls toward it.</summary>
        public bool Wet => belly && up is not (EventKind.Jump or EventKind.Fall);

        public void Begin()
        {
            (read, picked, boulder, felt, up, stepped) = (0, 0, 0, -1, null, -1);
            Chased = Relieved = belly = false;
        }

        /// <summary>Everything new since the last call.</summary>
        /// <param name="frame">Where he is in his stride, or -1 when he is not simply running.</param>
        public void Follow(RunSim sim, double ahead, float frame, List<Cue> into)
        {
            Relieved = false;
            for (; read < sim.Events.Count; read++) Use(sim.Events[read], sim, into);
            Step(sim.Floor(ahead) > OnTop ? frame : -1, into);
            for (var row = boulder; ; row++)
            {
                var left = Left(sim, row, ahead);
                if (left > Felt) break;
                if (row <= felt || left < 0 || !sim.Course[row].Has(Hazard.Boulder)) continue;
                felt = row;
                into.Add(new Cue(Shake.Pass));
            }
        }

        /// <summary>What he picked up since the last call. A berry counts as one whether he or a firefly got it.</summary>
        public void Pick(Basket basket, List<Cue> into)
        {
            for (; picked < basket.Events.Count; picked++)
                switch (basket.Events[picked].Kind)
                {
                    case PickKind.Berry:
                    case PickKind.Fetched:
                        into.Add(new Cue(Noise.Berry));
                        break;
                    case PickKind.Powerup:
                        into.Add(new Cue(basket.Pickups.Powerups[basket.Events[picked].Index].Kind switch
                        {
                            Power.Yarn => Noise.Yarn,
                            Power.Dewdrop => Noise.Dewdrop,
                            _ => Noise.Jar,
                        }));
                        into.Add(new Cue(Shake.Tap));
                        break;
                }
        }

        void Use(RunEvent e, RunSim sim, List<Cue> into)
        {
            switch (e.Kind)
            {
                case EventKind.Dodge:
                    into.Add(new Cue(Noise.Dodge));
                    break;
                case EventKind.Jump:
                    up = e.Kind;
                    into.Add(new Cue(Noise.Jump));
                    break;
                case EventKind.Slide:
                    up = e.Kind;
                    into.Add(new Cue(Noise.Slide));
                    break;
                case EventKind.Fall:
                    up = e.Kind;
                    into.Add(new Cue(Noise.Drop));
                    break;
                case EventKind.Climb:
                    // On his belly the water lifts him, and his paws have nothing to do. It splashes if he came flying.
                    if (!belly) into.Add(new Cue(Noise.Scramble, 0.05f));
                    else if (up is EventKind.Jump or EventKind.Fall) into.Add(new Cue(Noise.Splash));
                    up = e.Kind;
                    if (!Hits(sim, e.Tick)) into.Add(new Cue(Noise.HitLog, 0, 0.5f));
                    break;
                case EventKind.Bump:
                    // The same mistake can touch the bark twice. The second time is only a knock.
                    if (!Hits(sim, e.Tick)) into.Add(new Cue(Noise.HitLog, 0, 0.5f));
                    break;
                case EventKind.Land:
                    // A slide or a scramble ends with his feet already down.
                    if (up is EventKind.Jump or EventKind.Fall)
                        into.Add(new Cue(belly ? Noise.Splash : sim.Floor() > OnTop ? Noise.MossLand : Noise.Land));
                    up = null;
                    break;
                case EventKind.Hit:
                    into.Add(new Cue(e.Hazard switch
                    {
                        Hazard.Branch => Noise.HitLeaves,
                        Hazard.Boulder => Noise.HitBoulder,
                        Hazard.Ramp or Hazard.Wall => Noise.HitLog,
                        _ => Noise.HitWood,
                    }));
                    into.Add(new Cue(e.Hazard == Hazard.Boulder ? Shake.Crash : Shake.Thud));
                    break;
                case EventKind.Chased:
                    Chased = true;
                    into.Add(new Cue(Noise.Luna, Growl));
                    into.Add(new Cue(Shake.Purr, Growl));
                    break;
                case EventKind.Safe:
                    Chased = false;
                    Relieved = true;
                    into.Add(new Cue(Noise.GivesUp));
                    break;
                case EventKind.Fooled:
                    into.Add(new Cue(Noise.Saved, Spring));
                    // She plays with the ball. Whether she was close or not, she is not after him now.
                    if (Chased) Relieved = true;
                    Chased = false;
                    break;
                case EventKind.Belly:
                    belly = true;
                    // Out of a jump he splashes when he lands.
                    if (Wet) into.Add(new Cue(Noise.Splash, Dives));
                    break;
                case EventKind.Knock:
                    // It is felt no more than a jump is. A thud would say that he was hurt.
                    into.Add(new Cue(Noise.Flung));
                    break;
                case EventKind.BellyOver:
                    belly = false;
                    into.Add(new Cue(Noise.Shaken));
                    break;
                case EventKind.Tagged:
                    into.Add(new Cue(Noise.Tag, (float)OttieMoves.TagDelay));
                    into.Add(new Cue(Noise.Pat, (float)OttieMoves.TagDelay));
                    into.Add(new Cue(Shake.Pats, (float)OttieMoves.TagDelay));
                    break;
            }
        }

        /// <summary>Whether a hit counted on this tick. It is noted just after the climb or the bump that caused it.</summary>
        bool Hits(RunSim sim, int tick)
        {
            for (var i = read + 1; i < sim.Events.Count && sim.Events[i].Tick == tick; i++)
                if (sim.Events[i].Kind == EventKind.Hit) return true;
            return false;
        }

        /// <summary>His feet are only heard on the moss of a big log, so the player can tell he is up there.</summary>
        void Step(float frame, List<Cue> into)
        {
            if (frame >= 0 && stepped >= 0)
            {
                var moved = (frame - stepped + Stride) % Stride;
                foreach (var down in Down)
                    if (moved < Stride / 2 && moved > 0 && (down - stepped + Stride) % Stride is var left && left > 0 && left <= moved)
                        into.Add(new Cue(Noise.MossStep));
            }
            stepped = frame;
        }

        /// <summary>
        /// The boulder that is heard most. Its row, its lane and the seconds until they meet, which go below 0
        /// behind him. Two can come close together, and then the next takes over from the one that has passed.
        /// </summary>
        public (int row, int lane, double seconds) Boulder(RunSim sim, double ahead)
        {
            // Rows only ever go by, so it never has to look back.
            while (Left(sim, boulder, ahead) < -Gone) boulder++;
            var best = (row: -1, lane: 0, seconds: double.PositiveInfinity);
            for (var row = boulder; ; row++)
            {
                var left = Left(sim, row, ahead);
                if (left > Coming) return best;
                var line = sim.Course[row];
                if (!line.Has(Hazard.Boulder) || best.row >= 0 && Loud(left) <= Loud(best.seconds)) continue;
                best = (row, line.Left == Hazard.Boulder ? -1 : line.Center == Hazard.Boulder ? 0 : 1, left);
            }
        }

        /// <summary>From 0 to 1. A boulder swells while it comes closer, and is gone soon after it has passed.</summary>
        public static float Loud(double seconds)
        {
            var left = Math.Max(0, seconds >= 0 ? 1 - seconds / Coming : 1 + seconds / Gone);
            return (float)(left * left);
        }

        static double Left(RunSim sim, int row, double ahead) =>
            sim.Course.Pace.Seconds(sim.Course[row].Distance) - sim.TrailClock(ahead);
    }
}
