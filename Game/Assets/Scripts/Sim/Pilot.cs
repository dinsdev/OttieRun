using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// Plays a run by itself for long checks and recordings. It never acts sooner than a person
    /// could, one second before a row, and it can be told to get some rows wrong.
    /// </summary>
    public sealed class Pilot
    {
        const double DodgeAt = 1.0, BetweenSwipes = 0.15, MoveAt = 0.36, Ahead = 4;

        readonly Dice dice;
        readonly HashSet<int> mistakes;
        int row;
        int? from;

        public Pilot(uint seed, params int[] mistakes)
        {
            dice = new Dice(seed);
            this.mistakes = new HashSet<int>(mistakes);
        }

        /// <summary>Queue the swipes for every row that is coming up. Call before each Advance.</summary>
        public void Drive(RunSession session)
        {
            var course = session.Sim.Course;
            // Seconds from the start until he reaches a row.
            double Contact(int row) => course.Pace.Seconds(course[row].Distance);
            // The player may have moved him before the pilot took over.
            var lane = from ?? session.Sim.TargetLane;
            for (; Contact(row) < (double)session.Sim.Tick / RunSim.Rate + Ahead; row++)
            {
                var hazards = course[row];
                var contact = Contact(row);
                var wrong = mistakes.Contains(row);
                var lanes = new[] { -1, 0, 1 }.Where(l =>
                    wrong ? hazards[l] != Hazard.None : hazards[l] != Hazard.Trunk && hazards[l] != Hazard.Boulder).ToArray();
                var to = lanes[dice.Roll(lanes.Length)];
                for (var at = contact - DodgeAt; lane != to; at += BetweenSwipes)
                {
                    session.Add(lane < to ? Swipe.Right : Swipe.Left, at);
                    lane += Math.Sign(to - lane);
                }
                if (wrong || hazards[to] == Hazard.None) continue;
                session.Add(hazards[to] == Hazard.Log ? Swipe.Up : Swipe.Down, contact - MoveAt);
            }
            from = lane;
        }
    }
}
