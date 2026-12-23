using System;
using System.Collections.Generic;

namespace OttieRun
{
    public enum TouchKind { Down, Move, Up, Cancel }

    /// <summary>One finger position. X and Y are both measured in screen widths.</summary>
    public readonly struct TouchSample
    {
        public readonly double Time;
        public readonly TouchKind Kind;
        public readonly int Finger;
        public readonly double X, Y;

        public TouchSample(double time, TouchKind kind, int finger, double x, double y)
        {
            Time = time;
            Kind = kind;
            Finger = finger;
            X = x;
            Y = y;
        }
    }

    /// <summary>Turns each finger stroke into at most one swipe, as soon as it has gone far enough.</summary>
    public sealed class SwipeRecognizer
    {
        readonly double reach;
        readonly Dictionary<int, (double x, double y, bool done)> strokes =
            new Dictionary<int, (double x, double y, bool done)>();

        public SwipeRecognizer(double reach) => this.reach = reach;

        public Swipe? Feed(TouchSample s)
        {
            if (s.Kind == TouchKind.Down)
            {
                strokes[s.Finger] = (s.X, s.Y, false);
                return null;
            }
            // A finger that was already down before a pause has no start, so it is ignored.
            if (!strokes.TryGetValue(s.Finger, out var from)) return null;
            if (s.Kind != TouchKind.Move) strokes.Remove(s.Finger);
            if (s.Kind == TouchKind.Cancel || from.done) return null;
            double dx = s.X - from.x, dy = s.Y - from.y;
            if (dx * dx + dy * dy < reach * reach) return null;
            if (s.Kind == TouchKind.Move) strokes[s.Finger] = (from.x, from.y, true);
            if (Math.Abs(dx) >= Math.Abs(dy)) return dx < 0 ? Swipe.Left : Swipe.Right;
            return dy < 0 ? Swipe.Down : Swipe.Up;
        }

        /// <summary>Forget every finger, for a pause or a new run.</summary>
        public void Clear() => strokes.Clear();
    }
}
