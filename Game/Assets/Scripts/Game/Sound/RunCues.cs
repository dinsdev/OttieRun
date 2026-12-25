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
        // The run frames on which a foot comes down.
        const float Stride = 24;
        static readonly float[] Down = { 1, 13 };
        // Higher than this he is on a big log and not on the trail.
        const double OnTop = 0.2;
        // A boulder is felt this many seconds before it reaches him.
        const double Felt = 0.35;
        /// <summary>Seconds that a boulder is heard before it reaches him, and after.</summary>
        public const double Coming = 3, Gone = 0.6;

        int read, boulder, felt;
        EventKind? up;          // What took him off his feet
        float stepped;

        /// <summary>Whether Luna is close enough for the chase music.</summary>
        public bool Chased { get; private set; }
        /// <summary>Whether she gave up since the last look. The calm tune comes back on the next beat.</summary>
        public bool Relieved { get; private set; }

        public void Begin()
        {
            (read, boulder, felt, up, stepped) = (0, 0, -1, null, -1);
            Chased = Relieved = false;
        }

        /// <summary>Everything new since the last call.</summary>
        /// <param name="frame">Where he is in his stride, or -1 when he is not simply running.</param>
        public void Follow(RunSim sim, double ahead, float frame, List<Cue> into)
        {
            Relieved = false;
            for (; read < sim.Events.Count; read++) Use(sim.Events[read], sim, into);
            Step(sim.Floor(ahead) > OnTop ? frame : -1, into);
            var near = Boulder(sim, ahead);
            if (near.row <= felt || near.seconds > Felt || near.seconds < 0) return;
            felt = near.row;
            into.Add(new Cue(Shake.Pass));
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
                    up = e.Kind;
                    into.Add(new Cue(Noise.Scramble, 0.05f));
                    if (!Hits(sim, e.Tick)) into.Add(new Cue(Noise.HitLog, 0, 0.5f));
                    break;
                case EventKind.Bump:
                    // The same mistake can touch the bark twice. The second time is only a knock.
                    if (!Hits(sim, e.Tick)) into.Add(new Cue(Noise.HitLog, 0, 0.5f));
                    break;
                case EventKind.Land:
                    // A slide or a scramble ends with his feet already down.
                    if (up is EventKind.Jump or EventKind.Fall)
                        into.Add(new Cue(sim.Floor() > OnTop ? Noise.MossLand : Noise.Land));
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
        /// The boulder that reaches him next, or has just passed. Its row, its lane and the seconds until they meet,
        /// which go below 0 behind him.
        /// </summary>
        public (int row, int lane, double seconds) Boulder(RunSim sim, double ahead)
        {
            var clock = sim.Clock(ahead);
            // Rows only ever go by, so it never has to look back.
            while (sim.Course.Pace.Seconds(sim.Course[boulder].Distance) - clock < -Gone) boulder++;
            for (var row = boulder; ; row++)
            {
                var line = sim.Course[row];
                var left = sim.Course.Pace.Seconds(line.Distance) - clock;
                if (left > Coming) return (-1, 0, double.PositiveInfinity);
                if (line.Has(Hazard.Boulder))
                    return (row, line.Left == Hazard.Boulder ? -1 : line.Center == Hazard.Boulder ? 0 : 1, left);
            }
        }
    }
}
