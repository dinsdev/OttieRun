using System;
using System.Collections.Generic;
using System.Linq;

namespace OttieRun
{
    /// <summary>
    /// Plays a run by itself for long checks and recordings. It never acts sooner than a person
    /// could, one second before a row, and it can be told to get some rows wrong.
    /// </summary>
    public class Pilot
    {
        const double DodgeAt = 1.0, BetweenSwipes = 0.15, MoveAt = 0.36, Ahead = 4, PastRow = 1;

        readonly Dice dice;
        readonly HashSet<int> mistakes;
        int row;
        int? from;
        // Whether he will be on top of a big log.
        bool up;

        public Pilot(uint seed, params int[] mistakes)
        {
            dice = new Dice(seed);
            this.mistakes = new HashSet<int>(mistakes);
        }

        /// <summary>One of the lanes that are open at a row, coming from another one.</summary>
        protected virtual int Choose(int row, int from, int[] lanes) => lanes[dice.Roll(lanes.Length)];

        /// <summary>Queue the swipes for every row that is coming up. Call before each Advance.</summary>
        public void Drive(RunSession session)
        {
            // This comes by on every tick, so it only sets out the work below when there is some.
            var next = session.Sim.Course;
            if (next.Pace.Seconds(next[row].Distance) < (double)session.Sim.Tick / RunSim.Rate + Ahead) Answer(session);
            else from ??= session.Sim.TargetLane;
        }

        void Answer(RunSession session)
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
                // From the ground a big log is a wall, and it cuts off the lane beyond it.
                bool Open(int l) => up || !Enumerable.Range(Math.Min(l, lane), Math.Abs(l - lane) + 1).Any(k => hazards[k] == Hazard.Along);
                var lanes = new[] { -1, 0, 1 }.Where(l => hazards[l] switch
                {
                    Hazard.None or Hazard.Ramp => !wrong && Open(l),
                    Hazard.Along => wrong != (up && Open(l)),
                    Hazard.Trunk or Hazard.Boulder or Hazard.Wall => wrong && Open(l),
                    _ => Open(l),
                }).ToArray();
                var to = Choose(row, lane, lanes);
                var was = lane;
                // Rows can be less than a second apart. He stays where he is until the last one is behind him.
                var clear = row == 0 ? 0 : Contact(row - 1) + PastRow / course.Pace.Speed(Contact(row - 1));
                for (var at = Math.Max(contact - DodgeAt, clear); lane != to; at += BetweenSwipes)
                {
                    session.Add(lane < to ? Swipe.Right : Swipe.Left, at);
                    lane += Math.Sign(to - lane);
                }
                // It pushes him back to the lane beside it.
                if (hazards[to] == Hazard.Along && !up) lane = to + Math.Sign(was - to);
                up = hazards[to] is Hazard.Ramp or Hazard.Wall || hazards[to] == Hazard.Along && up;
                if (wrong || hazards[to] is not (Hazard.Log or Hazard.Branch)) continue;
                session.Add(hazards[to] == Hazard.Log ? Swipe.Up : Swipe.Down, contact - MoveAt);
            }
            from = lane;
        }
    }
}
