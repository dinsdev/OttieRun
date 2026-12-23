using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace OttieRun.Tests
{
    /// <summary>Sends device events through Unity's input system into the real scene.</summary>
    public class InputTests : InputTestFixture
    {
        RunGame game;
        Touchscreen screen;
        Keyboard keyboard;
        int touchId;

        IEnumerator Open()
        {
            screen = InputSystem.AddDevice<Touchscreen>();
            keyboard = InputSystem.AddDevice<Keyboard>();
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            game = Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
            yield return null;
        }

        // The fixture resets the input system next, so the game has to let go of it first.
        [TearDown]
        public void Close()
        {
            Time.captureDeltaTime = 0;
            if (game != null) Object.DestroyImmediate(game.gameObject);
        }

        int Count(EventKind kind) => game.Session.Sim.Events.Count(e => e.Kind == kind);

        IEnumerator Swipe(Vector2 way, int frames = 4)
        {
            var id = ++touchId;
            var from = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
            var to = from + way * (Screen.width * 0.25f);
            BeginTouch(id, from, queueEventOnly: true);
            for (var i = 1; i <= frames; i++)
            {
                yield return null;
                MoveTouch(id, Vector2.Lerp(from, to, i / (float)frames), queueEventOnly: true);
            }
            EndTouch(id, to, queueEventOnly: true);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Each_touch_swipe_gives_one_action()
        {
            yield return Open();
            yield return Swipe(Vector2.left);
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(-1));
            yield return Swipe(Vector2.right);
            yield return Swipe(Vector2.right);
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(1));
            Assert.That(Count(EventKind.Dodge), Is.EqualTo(3));
            yield return Swipe(Vector2.right);
            yield return null;
            Assert.That(Count(EventKind.Edge), Is.EqualTo(1));
            yield return Swipe(Vector2.up);
            yield return null;
            Assert.That(Count(EventKind.Jump), Is.EqualTo(1));
            yield return Swipe(Vector2.down);
            yield return Swipe(Vector2.left);
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.Zero, "Dodge in the air");
            for (var i = 0; i < 50; i++) yield return null;
            Assert.That(Count(EventKind.Slide), Is.EqualTo(1), "The slide waits for the landing");
        }

        [UnityTest]
        public IEnumerator A_flick_inside_one_frame_counts()
        {
            yield return Open();
            var from = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
            BeginTouch(1, from, queueEventOnly: true);
            MoveTouch(1, from + Vector2.right * (Screen.width * 0.05f), queueEventOnly: true);
            MoveTouch(1, from + Vector2.right * (Screen.width * 0.2f), queueEventOnly: true);
            EndTouch(1, from + Vector2.right * (Screen.width * 0.2f), queueEventOnly: true);
            yield return null;
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(1));
            Assert.That(Count(EventKind.Dodge), Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator Taps_do_nothing()
        {
            yield return Open();
            for (var i = 0; i < 5; i++) yield return Swipe(Vector2.zero, 1);
            yield return null;
            Assert.That(game.Session.Sim.Events, Is.Empty);
        }

        [UnityTest]
        public IEnumerator Arrow_keys_do_the_same()
        {
            yield return Open();
            foreach (var key in new[] { keyboard.leftArrowKey, keyboard.rightArrowKey, keyboard.rightArrowKey, keyboard.upArrowKey })
            {
                Press(key, queueEventOnly: true);
                yield return null;
                Release(key, queueEventOnly: true);
                yield return null;
            }
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(1));
            Assert.That(Count(EventKind.Dodge), Is.EqualTo(3));
            Assert.That(Count(EventKind.Jump), Is.EqualTo(1));
            for (var i = 0; i < 50; i++) yield return null;
            Press(keyboard.downArrowKey, queueEventOnly: true);
            yield return null;
            yield return null;
            Assert.That(Count(EventKind.Slide), Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator Leaving_the_app_drops_a_half_finished_swipe()
        {
            yield return Open();
            var from = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
            BeginTouch(1, from, queueEventOnly: true);
            yield return null;
            yield return null;
            game.SendMessage("OnApplicationPause", true);
            game.SendMessage("OnApplicationPause", false);
            MoveTouch(1, from + Vector2.right * (Screen.width * 0.3f), queueEventOnly: true);
            yield return null;
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.Zero);
        }
    }
}
