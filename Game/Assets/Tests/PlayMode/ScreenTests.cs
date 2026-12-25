using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace OttieRun.Tests
{
    /// <summary>The signs, the loading picture and the words, on every size of iPhone.</summary>
    public class ScreenTests
    {
        RunGame game;
        string realBest;
        RenderTexture glass;
        VisualElement Root => game.Overlay.Document.rootVisualElement;

        [SetUp]
        public void Begin()
        {
            realBest = Best.Key;
            Best.Key = "test-best";
            Best.Forget();
        }

        [TearDown]
        public void End()
        {
            Best.Forget();
            Best.Key = realBest;
            Calm.Pretend = null;
            Time.captureDeltaTime = 0;
            if (game != null) game.Overlay.Document.panelSettings.targetTexture = null;
            if (glass != null) glass.Release();
        }

        IEnumerator Launch()
        {
            Time.captureDeltaTime = 1 / 60f;
            yield return SceneManager.LoadSceneAsync("Run");
            game = Object.FindAnyObjectByType<RunGame>();
            Application.targetFrameRate = -1;
        }

        IEnumerator Seconds(float seconds)
        {
            var end = Time.time + seconds;
            while (Time.time < end) yield return null;
        }

        bool Up(string name)
        {
            for (var each = Root.Q(name); each != null; each = each.parent)
                if (each.resolvedStyle.display == DisplayStyle.None) return false;
            return true;
        }

        [UnityTest]
        public IEnumerator Honey_fills_once_and_waits_for_the_iPhone()
        {
            yield return Launch();
            var ready = false;
            game.Overlay.Ready = () => ready;
            var honey = Root.Q("honey");
            var last = 0f;
            for (var end = Time.time + 4; Time.time < end;)
            {
                yield return null;
                var now = honey.resolvedStyle.width;
                Assert.That(now, Is.GreaterThanOrEqualTo(last), "It never goes back");
                last = now;
            }
            var full = honey.parent.resolvedStyle.width;
            Assert.That(last / full, Is.InRange(0.8f, 0.97f), "It waits near the end");
            Assert.That(game.Overlay.Loading, Is.True);
            ready = true;
            var since = Time.time;
            while (game.Overlay.Loading) yield return null;
            Assert.That(Time.time - since, Is.LessThan(0.6f));
            Assert.That(game.Stage, Is.EqualTo(Stage.Ready));
        }

        [UnityTest]
        public IEnumerator Loading_takes_two_seconds_and_a_bit()
        {
            yield return Launch();
            var since = Time.time;
            while (game.Overlay.Loading) yield return null;
            TestContext.WriteLine($"The grove shows after {Time.time - since:F2} s");
            Assert.That(Time.time - since, Is.InRange(2, 2.6f));
            while (Up("loading"))
            {
                Assert.That(Root.Q("line").resolvedStyle.opacity, Is.LessThan(0.05f), "The words wait for the grove");
                yield return null;
            }
            Assert.That(Time.time - since, Is.LessThan(3));
            yield return Seconds(0.6f);
            Assert.That(Root.Q("line").resolvedStyle.opacity, Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator Best_stays_hidden_until_there_is_one()
        {
            yield return Launch();
            game.Retry();
            yield return null;
            yield return null;
            Assert.That(Up("tag"), Is.False);
            Best.Offer(240);
            game.Retry();
            yield return null;
            Assert.That(Up("tag"), Is.True);
            Assert.That(Root.Q<Engraved>("best").Words, Is.EqualTo("Best 240 m"));
        }

        /// <summary>The name stands in the grove, and leaves with the trail before the distance drops in.</summary>
        [UnityTest]
        public IEnumerator The_trail_sign_greets_the_player_and_leaves()
        {
            yield return Launch();
            yield return null;
            var arrow = game.Sign.transform.Find("Arrow").gameObject;
            Assert.That(game.Sign.gameObject.activeInHierarchy, Is.True);
            Assert.That(arrow.activeSelf, Is.False, "There is no best yet");
            Best.Offer(240);
            game.Open();
            Assert.That(arrow.activeInHierarchy, Is.True);
            yield return Seconds(4);
            Assert.That(Up("line"), Is.True);
            game.Primary();
            game.Autopilot(false);
            yield return Seconds(0.2f);
            Assert.That(Up("runSign"), Is.False, "One sign at a time");
            yield return Seconds(0.2f);
            Assert.That(Up("runSign"), Is.True);
            Assert.That(Up("line"), Is.False, "Tap to run has left");
            yield return Seconds(2.5f);
            Assert.That(game.Sign.gameObject.activeSelf, Is.False);
            game.Retry();
            yield return null;
            yield return null;
            Assert.That(game.Sign.gameObject.activeSelf, Is.False, "A retry goes straight to the run");
            Assert.That(Up("runSign"), Is.True);
        }

        [UnityTest]
        public IEnumerator A_pause_right_after_the_first_tap_still_shows_one_sign_at_a_time()
        {
            yield return Launch();
            yield return null;
            game.Open();
            game.Primary();
            yield return Seconds(0.1f);
            game.Pause();
            game.Primary();
            while (game.Stage != Stage.Running) yield return null;
            yield return Seconds(0.08f);
            Assert.That(Up("runSign"), Is.False, "The trail sign is still in view");
            yield return Seconds(0.2f);
            Assert.That(Up("runSign"), Is.True);
        }

        [UnityTest]
        public IEnumerator The_distance_keeps_its_size_and_place_while_digits_roll()
        {
            yield return Launch();
            var meters = Root.Q<Engraved>("meters");
            foreach (var group in new[] { Enumerable.Range(100, 900), Enumerable.Range(1000, 3000) })
            {
                var seen = new HashSet<(float, float)>();
                foreach (var each in group)
                {
                    game.Overlay.ShowMeters(each);
                    seen.Add((meters.Size, Mathf.Round(meters.Wide * 100)));
                }
                Assert.That(seen.Count, Is.EqualTo(1), $"{group.First()} on");
            }
        }

        [UnityTest]
        public IEnumerator Reduce_Motion_swaps_signs_at_once_and_keeps_words_solid()
        {
            yield return Launch();
            Calm.Pretend = true;
            game.Retry();
            yield return null;
            Assert.That(Root.Q("runSign").resolvedStyle.translate.y, Is.Zero);
            game.Pause();
            yield return null;
            yield return null;
            Assert.That(Up("runSign"), Is.False);
            Assert.That(Root.Q("pausedSign").resolvedStyle.translate.y, Is.Zero);
            for (var end = Time.time + 4; Time.time < end;)
            {
                yield return null;
                Assert.That(Root.Q("words").resolvedStyle.opacity, Is.EqualTo(0.9f).Within(0.001f));
            }
        }

        /// <summary>White words need 3 to 1 on the sand, which takes three quarters of full white.</summary>
        [UnityTest]
        public IEnumerator The_tap_line_breathes_but_stays_bright()
        {
            yield return Launch();
            Calm.Pretend = false;
            yield return null;
            while (game.Overlay.Loading || Root.Q("line").resolvedStyle.opacity < 1) yield return null;
            float low = 1, high = 0;
            for (var end = Time.time + 4; Time.time < end;)
            {
                yield return null;
                var now = Root.Q("words").resolvedStyle.opacity;
                (low, high) = (Mathf.Min(low, now), Mathf.Max(high, now));
            }
            Assert.That(low, Is.EqualTo(0.75f).Within(0.01f));
            Assert.That(high, Is.EqualTo(0.9f).Within(0.01f));
        }

        [UnityTest]
        public IEnumerator A_result_with_no_best_sits_in_the_middle_of_the_wood()
        {
            yield return Launch();
            yield return null;
            game.enabled = false;
            var number = Root.Q<Engraved>("resultMeters");
            game.Overlay.ShowCaught(157, 240, false);
            yield return null;
            yield return null;
            var (size, middle) = (number.Size, number.layout.center.y);
            game.Overlay.ShowCaught(157, 0, false);
            yield return null;
            yield return null;
            Assert.That(number.Size, Is.EqualTo(size));
            Assert.That(number.layout.center.y, Is.GreaterThan(middle + 8));
            Assert.That(Root.Q<Engraved>("resultNote").Words, Is.Empty);
            game.Overlay.ShowCaught(157, 240, false);
            yield return null;
            yield return null;
            Assert.That((number.Size, number.layout.center.y), Is.EqualTo((size, middle)), "Back to its usual place");
        }

        /// <summary>Pixels and the clear part of the screen, from Apple's published sizes.</summary>
        static readonly (string name, int wide, int tall, float top, float bottom, int points)[] Phones =
        {
            ("SE", 750, 1334, 40, 0, 375), ("13 mini", 1080, 2340, 150, 102, 375), ("16e", 1170, 2532, 141, 102, 390),
            ("17 Pro", 1206, 2622, 186, 102, 402), ("Air", 1260, 2736, 204, 102, 420), ("17 Pro Max", 1320, 2868, 186, 102, 440),
        };

        [UnityTest]
        public IEnumerator Everything_fits_on([ValueSource(nameof(Phones))] (string name, int wide, int tall, float top, float bottom, int points) phone)
        {
            yield return Launch();
            glass = new RenderTexture(phone.wide, phone.tall, 24);
            game.Overlay.Document.panelSettings.targetTexture = glass;
            game.Overlay.Clear = () => new Rect(0, phone.bottom / phone.tall, 1, 1 - (phone.top + phone.bottom) / phone.tall);
            Calm.Pretend = true;
            Best.Offer(12345);
            var tall = 402f * phone.tall / phone.wide;
            // The island and the notch both stay inside these.
            float top = 402 * phone.top / phone.wide, bottom = tall - 402 * phone.bottom / phone.wide;

            game.Retry();
            game.Overlay.ShowMeters(12345);
            yield return null;
            yield return null;
            game.Overlay.ShowBerries(1234);
            Check("meters", "best", "berries", "berryIcon");
            game.Overlay.ShowBerries(888);
            Check("berries");
            var pause = Root.Q("pause").worldBound;
            Large("pause", 44);
            Assert.That(pause.xMax, Is.LessThanOrEqualTo(402));
            game.Pause();
            yield return null;
            yield return null;
            Check("pausedMeters", "words");
            Check("pausedGear");
            Large("pausedGear", 44);
            game.Choose();
            yield return null;
            yield return null;
            Settings();
            game.Primary();
            yield return null;
            game.Primary();
            yield return null;
            yield return null;
            Check("count");
            game.Open();
            yield return Seconds(4);
            Check("gear", "words");
            Large("gear", 44);
            Assert.That(Root.Q("gear").worldBound.xMin, Is.GreaterThan(Root.Q("words").worldBound.xMax), "Beside the tap line");
            game.Choose();
            yield return null;
            yield return null;
            Settings();
            game.Primary();
            // The count would go on under a result that only this check asked for.
            game.enabled = false;
            foreach (var (other, best) in new[] { (12345, true), (12345, false), (0, false) })
            {
                game.Overlay.ShowCaught(12345, other, best, 1234, 8888);
                yield return null;
                yield return null;
                Check(best ? "resultHoney" : "resultMeters", "resultNote", "words", "resultIcon", "resultBerries", "resultMost");
                var (plank, icon, now, most) = (Root.Q("resultTag").worldBound, Root.Q("resultIcon").worldBound, Root.Q("resultBerries").worldBound, Root.Q("resultMost").worldBound);
                Assert.That(icon.xMin - plank.xMin, Is.EqualTo(plank.xMax - most.xMax).Within(0.6f), "In the middle of its plank");
                Assert.That(icon.xMin - plank.xMin, Is.GreaterThan(14 + 8), "Clear of the rim");
                Assert.That(icon.xMax <= now.xMin && now.xMax < most.xMin, Is.True, "Side by side");
                Assert.That(Root.Q("words").worldBound.yMin, Is.GreaterThan(plank.yMax), "The line is under the sign");
            }

            void Settings()
            {
                Check("settingsSign", "words");
                var last = 0f;
                foreach (var name in new[] { "music", "sounds", "vibration" })
                {
                    Check(name);
                    Large(name, 44);
                    var row = Root.Q(name);
                    Assert.That(row.worldBound.yMin, Is.GreaterThanOrEqualTo(last - 0.5f), "One under the other");
                    last = row.worldBound.yMax;
                    var word = row.Q<Engraved>();
                    Assert.That(word.worldBound.xMin + word.Wide, Is.LessThan(row.Q(className: "switch").worldBound.xMin), name);
                }
                // The bark is about 16 of these. The rest is clear wood under the last switch.
                var switched = Root.Q("vibration").Q(className: "switch").worldBound.yMax;
                Assert.That(Root.Q("settingsSign").worldBound.yMax - switched, Is.GreaterThanOrEqualTo(30));
                Assert.That(Root.Q("words").worldBound.yMin, Is.GreaterThan(Root.Q("settingsSign").worldBound.yMax), "The line is under the sign");
            }

            void Large(string name, float least)
            {
                // The panel is always 402 units wide. A finger needs real points, and small iPhones have fewer.
                var box = Root.Q(name).worldBound;
                Assert.That(Mathf.Min(box.width, box.height) * phone.points / 402, Is.GreaterThanOrEqualTo(least), name);
            }

            void Check(params string[] names)
            {
                foreach (var name in names)
                {
                    var each = Root.Q(name);
                    var box = each.worldBound;
                    var wide = each is Engraved cut ? cut.Wide : box.width;
                    Assert.That(wide, Is.LessThanOrEqualTo(box.width + 0.5f), $"{name} is wider than its wood");
                    Assert.That(box.yMin, Is.GreaterThanOrEqualTo(top - 0.5f), $"{name} is under the camera");
                    Assert.That(box.yMax, Is.LessThanOrEqualTo(bottom + 0.5f), $"{name} is under the home bar");
                    Assert.That(box.xMin, Is.GreaterThanOrEqualTo(0), name);
                    Assert.That(box.xMax, Is.LessThanOrEqualTo(402.5f), name);
                }
            }
        }
    }
}
