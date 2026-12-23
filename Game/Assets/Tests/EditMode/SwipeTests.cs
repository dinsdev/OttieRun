using System.Collections.Generic;
using NUnit.Framework;

namespace OttieRun.Tests
{
    public class SwipeTests
    {
        SwipeRecognizer recognizer;
        readonly List<Swipe> swipes = new List<Swipe>();

        [SetUp]
        public void Begin()
        {
            recognizer = new SwipeRecognizer(0.07);
            swipes.Clear();
        }

        void Feed(TouchKind kind, double x, double y, int finger = 0)
        {
            if (recognizer.Feed(new TouchSample(0, kind, finger, x, y)) is Swipe s) swipes.Add(s);
        }

        [TestCase(-0.2, 0, Swipe.Left)]
        [TestCase(0.2, 0, Swipe.Right)]
        [TestCase(0, 0.2, Swipe.Up)]
        [TestCase(0, -0.2, Swipe.Down)]
        [TestCase(-0.2, 0.15, Swipe.Left)]
        [TestCase(0.15, 0.2, Swipe.Up)]
        [TestCase(0.15, -0.2, Swipe.Down)]
        public void The_larger_direction_wins(double dx, double dy, Swipe expected)
        {
            Feed(TouchKind.Down, 0.5, 0.8);
            for (var i = 1; i <= 10; i++) Feed(TouchKind.Move, 0.5 + dx * i / 10, 0.8 + dy * i / 10);
            Feed(TouchKind.Up, 0.5 + dx, 0.8 + dy);
            Assert.That(swipes, Is.EqualTo(new[] { expected }));
        }

        [Test]
        public void One_stroke_never_gives_two_swipes()
        {
            Feed(TouchKind.Down, 0.5, 0.8);
            Feed(TouchKind.Move, 0.3, 0.8);
            Feed(TouchKind.Move, 0.9, 0.8);
            Feed(TouchKind.Move, 0.9, 1.6);
            Feed(TouchKind.Up, 0.1, 0.1);
            Assert.That(swipes, Is.EqualTo(new[] { Swipe.Left }));
        }

        [Test]
        public void Taps_and_small_slips_do_nothing()
        {
            Feed(TouchKind.Down, 0.5, 0.8);
            Feed(TouchKind.Up, 0.5, 0.8);
            Feed(TouchKind.Down, 0.5, 0.8);
            Feed(TouchKind.Move, 0.54, 0.84);
            Feed(TouchKind.Up, 0.54, 0.84);
            Assert.That(swipes, Is.Empty);
        }

        [Test]
        public void A_flick_with_no_moves_between_counts()
        {
            Feed(TouchKind.Down, 0.5, 0.8);
            Feed(TouchKind.Up, 0.5, 1.0);
            Assert.That(swipes, Is.EqualTo(new[] { Swipe.Up }));
        }

        [Test]
        public void Two_fingers_are_two_strokes()
        {
            Feed(TouchKind.Down, 0.2, 0.8, 0);
            Feed(TouchKind.Down, 0.8, 0.8, 1);
            Feed(TouchKind.Move, 0.8, 1.0, 1);
            Feed(TouchKind.Move, 0.0, 0.8, 0);
            Assert.That(swipes, Is.EqualTo(new[] { Swipe.Up, Swipe.Left }));
        }

        [Test]
        public void A_canceled_or_cleared_stroke_is_forgotten()
        {
            Feed(TouchKind.Down, 0.5, 0.8);
            Feed(TouchKind.Cancel, 0.9, 0.8);
            Feed(TouchKind.Down, 0.5, 0.8);
            recognizer.Clear();
            Feed(TouchKind.Move, 0.9, 0.8);
            Feed(TouchKind.Up, 0.9, 0.8);
            Assert.That(swipes, Is.Empty);
        }
    }
}
