using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class PracticeTests
    {
        static List<TouchSample> Touches() => Trace.Read(File.ReadAllText("Assets/Traces/Practice.csv"));

        /// <summary>Play the recorded touches with frame lengths chosen by the caller.</summary>
        static List<string> Play(Func<int, double> frame)
        {
            var session = new RunSession(new MoveSettings(), Course.Practice(), 0.07);
            foreach (var touch in Touches()) session.Add(touch);
            for (var i = 0; session.Time < 29 - 1e-6; i++) session.Advance(Math.Min(frame(i), 29 - session.Time));
            return session.Sim.Events.Select(e => e.ToString()).ToList();
        }

        [Test]
        public void The_opening_matches_the_plan()
        {
            var course = Course.Practice();
            var set = new MoveSettings();
            Assert.That(Enumerable.Range(0, 4).Select(i => course[i].Distance / set.Speed), Is.EqualTo(new[] { 3.0, 5, 7, 9 }));
            for (var i = 1; i <= course.RowsPerLap * 2; i++)
            {
                var gap = course[i].Distance - course[i - 1].Distance;
                Assert.That(gap, Is.GreaterThanOrEqualTo(course[i - 1].Center == Hazard.Trunk ? 16 : 14), $"Row {i}");
            }
        }

        [Test]
        public void One_trace_gives_the_same_run_at_any_frame_rate()
        {
            var expected = Play(_ => 1.0 / 60);
            Assert.That(Play(_ => 1.0 / 30), Is.EqualTo(expected), "30 fps");
            Assert.That(Play(_ => 1.0 / 120), Is.EqualTo(expected), "120 fps");
            Assert.That(Play(_ => 1.0 / 57.3), Is.EqualTo(expected), "Uneven to the ticks");
            var random = new Random(3);
            Assert.That(Play(_ => random.NextDouble() * 0.09), Is.EqualTo(expected), "Random frame lengths");
        }

        [Test]
        public void The_trace_clears_one_lap_then_makes_three_mistakes()
        {
            var events = Play(_ => 1.0 / 60);
            Assert.That(events.Count(e => e.Contains("Clear")), Is.EqualTo(10));
            Assert.That(events.Where(e => e.Contains("Hit")).Select(e => e.Substring(e.IndexOf(',') + 1)),
                Is.EqualTo(new[] { "Hit,0,9,Trunk", "Hit,0,10,Log", "Hit,0,11,Branch" }));
        }

        /// <summary>
        /// Two runs played by hand on an iPhone 17 Pro, when the slide lasted 0.62 s. The logs
        /// hold touches and results. The same touches are then tried with today's slide.
        /// </summary>
        [TestCase("Phone-1", 28, 3)]
        [TestCase("Phone-2", 29, 0)]
        public void A_run_recorded_on_the_phone_replays_exactly(string name, int strokes, int hits)
        {
            var text = File.ReadAllText($"Assets/Traces/{name}.csv");
            var lines = text.Split('\n').Where(l => l.StartsWith("event,")).Select(l => l.Substring(6).Trim()).ToList();
            var touches = Trace.Read(text);
            var last = int.Parse(lines.Last().Split(',')[0]);
            foreach (var fps in new[] { 30, 60 })
            {
                var session = new RunSession(new MoveSettings { SlideTime = 0.62 }, Course.Practice(), 0.07);
                var swipes = 0;
                session.Used += (_, swipe) => swipes += swipe == null ? 0 : 1;
                foreach (var touch in touches) session.Add(touch);
                // A swipe is noted on the tick before its first step, so go a little past the end.
                while (session.Sim.Tick < last + 8) session.Advance(1.0 / fps);
                var events = session.Sim.Events.Where(e => e.Tick <= last).Select(e => e.ToString()).ToList();
                Assert.That(events, Is.EqualTo(lines), $"{fps} fps");
                Assert.That(swipes, Is.EqualTo(strokes));
                Assert.That(session.Sim.Hits, Is.EqualTo(hits));
            }
            var now = new RunSession(new MoveSettings(), Course.Practice(), 0.07);
            foreach (var touch in touches) now.Add(touch);
            while (now.Sim.Tick < last + 8) now.Advance(1.0 / 60);
            var struck = now.Sim.Events.Where(e => e.Kind == EventKind.Hit && e.Tick <= last);
            TestContext.WriteLine($"Same touches today: hits [{string.Join("; ", struck)}]");
            Assert.That(struck.Count(), Is.LessThanOrEqualTo(hits));
        }

        [Test]
        public void A_touch_survives_being_written_and_read()
        {
            var touches = Touches();
            var again = Trace.Read(string.Join("\n", touches.Select(Trace.Write)));
            Assert.That(again, Is.EqualTo(touches));
            Assert.That(touches.Count, Is.EqualTo(190));
        }
    }
}
