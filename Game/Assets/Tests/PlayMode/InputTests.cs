using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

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
            // The app now opens on the ready screen. These checks are about swipes.
            game.Practise();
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

        /// <summary>
        /// On a phone this left the tap to keep running dead. Unity's buttons only learn where a finger
        /// is when that position changes, and they forget it when the app goes away.
        /// </summary>
        [UnityTest]
        public IEnumerator The_same_spot_counts_as_a_new_touch_after_leaving_the_app()
        {
            yield return Open();
            var heard = Vector2.zero;
            using var point = new InputAction("Point", InputActionType.PassThrough, "<Touchscreen>/touch*/position");
            point.performed += c => heard = c.ReadValue<Vector2>();
            point.Enable();
            var spot = new Vector2(Screen.width * 0.5f, Screen.height * 0.1f);
            for (var visit = 1; visit <= 3; visit++)
            {
                heard = Vector2.zero;
                BeginTouch(visit, spot, queueEventOnly: true);
                yield return null;
                yield return null;
                Assert.That(heard, Is.EqualTo(spot), $"Visit {visit}");
                EndTouch(visit, spot, queueEventOnly: true);
                yield return null;
                yield return null;
                game.SendMessage("OnApplicationFocus", false);
                game.SendMessage("OnApplicationPause", true);
                game.SendMessage("OnApplicationPause", false);
                game.SendMessage("OnApplicationFocus", true);
                yield return null;
            }
        }

        IEnumerator Tap(float across, float down) =>
            Tap(Vector2.Scale(game.Overlay.Document.rootVisualElement.worldBound.size, new Vector2(across, down)));

        IEnumerator Tap(Vector2 at)
        {
            Press(at);
            yield return null;
            Lift(at);
            yield return null;
        }

        /// <summary>
        /// The input fixture cuts UI Toolkit off from its devices, so this goes in at the panel,
        /// which still picks what is on top.
        /// </summary>
        void Press(Vector2 at)
        {
            using var down = PointerDownEvent.GetPooled(new Event { type = EventType.MouseDown, mousePosition = at });
            game.Overlay.Document.rootVisualElement.panel.visualTree.SendEvent(down);
        }

        void Lift(Vector2 at)
        {
            using var up = PointerUpEvent.GetPooled(new Event { type = EventType.MouseUp, mousePosition = at });
            game.Overlay.Document.rootVisualElement.panel.visualTree.SendEvent(up);
        }

        /// <summary>A last dodge as Luna catches Ottie is not a tap on the result.</summary>
        [UnityTest]
        public IEnumerator A_late_swipe_does_not_skip_the_result()
        {
            var key = Best.Key;
            Best.Key = "test-best";
            yield return Open();
            game.Retry();
            game.Autopilot(false, 0, 1);
            for (var i = 0; i < 1200 && game.Stage != Stage.Caught; i++) yield return null;
            var glass = game.Overlay.Document.rootVisualElement.worldBound.size;
            Vector2 low = glass * 0.7f, high = low + Vector2.down * 60;
            Press(low);
            while (!game.ResultShown) yield return null;
            Lift(low);
            yield return null;
            Assert.That(game.Stage, Is.EqualTo(Stage.Caught), "The finger was down before the result");
            Press(low);
            yield return null;
            Lift(high);
            yield return null;
            Assert.That(game.Stage, Is.EqualTo(Stage.Caught), "A swipe is not a tap");
            yield return Tap(low);
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            PlayerPrefs.DeleteKey(Best.Key);
            Best.Key = key;
        }

        /// <summary>Swiping up to go home, or down for Control Center, is not a tap.</summary>
        [UnityTest]
        public IEnumerator A_swipe_to_leave_does_not_start_or_resume_a_run()
        {
            yield return Open();
            game.Open();
            yield return null;
            var glass = game.Overlay.Document.rootVisualElement.worldBound.size;
            // Beside the paused sign. In this short, wide window the two gears cover the middle and the right.
            Vector2 low = Vector2.Scale(glass, new Vector2(0.05f, 0.7f)), high = low + Vector2.down * 60;
            foreach (var stage in new[] { Stage.Ready, Stage.Paused })
            {
                if (stage == Stage.Paused)
                {
                    game.Pause();
                    yield return null;
                }
                Press(low);
                yield return null;
                Lift(high);
                yield return null;
                Assert.That(game.Stage, Is.EqualTo(stage), "A swipe");
                var spot = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
                BeginTouch(++touchId, spot, queueEventOnly: true);
                Press(low);
                yield return null;
                CancelTouch(touchId, spot, queueEventOnly: true);
                yield return null;
                Lift(low);
                yield return null;
                Assert.That(game.Stage, Is.EqualTo(stage), "A touch that iOS took back");
                BeginTouch(++touchId, spot, queueEventOnly: true);
                CancelTouch(touchId, spot, queueEventOnly: true);
                yield return null;
                Press(low);
                Lift(low);
                yield return null;
                Assert.That(game.Stage, Is.EqualTo(stage), "The same, all in one slow frame");
                Press(low);
                yield return null;
                game.SendMessage("OnApplicationFocus", false);
                game.SendMessage("OnApplicationFocus", true);
                Lift(low);
                yield return null;
                Assert.That(game.Stage, Is.EqualTo(stage), "A finger that was down while the app was away");
                yield return Tap(low);
                Assert.That(game.Stage, Is.EqualTo(stage == Stage.Ready ? Stage.Running : Stage.Counting),
                    "A real tap still works");
            }
        }

        [UnityTest]
        public IEnumerator A_touch_that_iOS_takes_back_is_dropped()
        {
            yield return Open();
            var dropped = 0;
            using var input = new PlayerInput();
            input.Dropped += () => dropped++;
            var spot = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
            BeginTouch(1, spot, queueEventOnly: true);
            yield return null;
            EndTouch(1, spot, queueEventOnly: true);
            yield return null;
            Assert.That(dropped, Is.Zero);
            BeginTouch(2, spot, queueEventOnly: true);
            yield return null;
            CancelTouch(2, spot, queueEventOnly: true);
            yield return null;
            Assert.That(dropped, Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator A_swipe_that_starts_in_the_count_still_dodges()
        {
            yield return Open();
            game.Pause();
            game.Primary();
            var from = new Vector2(Screen.width * 0.5f, Screen.height * 0.3f);
            BeginTouch(1, from, queueEventOnly: true);
            for (var i = 0; i < 180 && game.Stage == Stage.Counting; i++) yield return null;
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            MoveTouch(1, from + Vector2.right * (Screen.width * 0.25f), queueEventOnly: true);
            yield return null;
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator Taps_start_pause_resume_and_retry()
        {
            var key = Best.Key;
            Best.Key = "test-best";
            yield return Open();
            game.Open();
            yield return null;
            yield return null;
            yield return Tap(0.5f, 0.3f);
            Assert.That(game.Stage, Is.EqualTo(Stage.Running), "A tap anywhere starts the first run");
            yield return Swipe(Vector2.left);
            yield return null;
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(-1));
            // The button drops in with the sign.
            for (var i = 0; i < 40; i++) yield return null;
            yield return Tap(game.Overlay.Document.rootVisualElement.Q("pause").worldBound.center);
            Assert.That(game.Stage, Is.EqualTo(Stage.Paused));
            var tick = game.Session.Sim.Tick;
            yield return Swipe(Vector2.right);
            yield return Tap(0.2f, 0.8f);
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting), "A tap anywhere resumes");
            yield return Tap(0.5f, 0.5f);
            Assert.That(game.Stage, Is.EqualTo(Stage.Counting), "The count can not be hurried");
            Assert.That(game.Session.Sim.Tick, Is.EqualTo(tick), "Nothing moves during the count");
            for (var i = 0; i < 180 && game.Stage == Stage.Counting; i++) yield return null;
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            Assert.That(game.Session.Sim.Tick, Is.LessThan(tick + 12));
            Assert.That(game.Session.Sim.TargetLane, Is.EqualTo(-1), "A swipe during the pause is dropped");
            game.Autopilot(false, 0, 1, 2);
            for (var i = 0; i < 1200 && !game.ResultShown; i++) yield return null;
            Assert.That(game.ResultShown, Is.True);
            yield return null;
            yield return Tap(0.5f, 0.6f);
            Assert.That(game.Stage, Is.EqualTo(Stage.Running));
            Assert.That(game.Session.Meters, Is.LessThan(2));
            PlayerPrefs.DeleteKey(Best.Key);
            Best.Key = key;
        }

        [UnityTest]
        public IEnumerator The_keyboard_works_the_buttons_too()
        {
            yield return Open();
            game.Open();
            yield return null;
            foreach (var (key, stage) in new[] { (keyboard.spaceKey, Stage.Running), (keyboard.escapeKey, Stage.Paused), (keyboard.enterKey, Stage.Counting) })
            {
                Press(key, queueEventOnly: true);
                yield return null;
                Release(key, queueEventOnly: true);
                yield return null;
                Assert.That(game.Stage, Is.EqualTo(stage));
            }
        }
    }
}
