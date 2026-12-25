using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// The carved signs over the run and the one white line that says what a tap does. It shows
    /// the game's state and never decides it.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    public sealed class GameScreen : MonoBehaviour
    {
        [SerializeField] Letters letters;

        // A finger that slides further than this was swiping, not tapping. In points.
        const float Slip = 24;
        const float Bright = 0.9f, Dim = 0.75f, Breath = 3.5f;
        const float Gone = 0.15f;
        const string Opening = "Tap to run", Back = "Tap to go back";
        const float StampAfter = 0.3f, StampTime = 0.13f;
        // The strawberry on the sign grows a little with each one, and is back at its size after this many seconds.
        const float HopTime = 0.18f, Hop = 0.16f;
        // One row for each switch, in the order of Switch. The peg slides this far, in points and in seconds.
        static readonly string[] Rows = { "music", "sounds", "vibration" };
        const float Travel = 68.44f, SlideTime = 0.12f;

        VisualElement root, tap, line, lunaHead, lunaPaws, bestTag, paw, bestPaw;
        VisualElement resultPlain, resultBest, berryTag, berryIcon, resultTag, resultIcon;
        Label words;
        Engraved meters, best, berries, pausedMeters, resultMeters, resultHoney, resultNote, resultBerries, resultMost, count;
        Hung run, button, paused, result, log, settings;
        VisualElement gear;
        // The peg of each switch, its moss, and how far along it is from 0 to 1.
        (VisualElement peg, VisualElement moss, float at)[] switches;
        Loading loading;
        Rect area;
        float tall;
        Vector2 pressed;
        int shown, picked, finger = -1, counted, droppedAt = -1, downAt;
        float breath, appear, appearTime, peek, peekSpeed, stamp, hop;
        bool lunaClose, silent, greeting;

        /// <summary>The one large action on whichever screen is up.</summary>
        public event Action Primary;
        public event Action Pause;
        /// <summary>The button with the gear.</summary>
        public event Action Settings;
        /// <summary>A tap on the row of one switch.</summary>
        public event Action<Switch> Flip;
        /// <summary>The loading picture is about to let the grove show through.</summary>
        public event Action Revealed;

        public UIDocument Document { get; private set; }
        /// <summary>The loading picture still covers the grove, so nothing can be tapped.</summary>
        public bool Loading => loading.Covers;
        /// <summary>Whether everything the first run needs is ready to draw.</summary>
        public Func<bool> Ready { get; set; } = () => true;
        /// <summary>The part of the screen clear of the camera and the home bar, from 0 to 1.</summary>
        public Func<Rect> Clear { get; set; } = () => new Rect(
            Screen.safeArea.x / Screen.width, Screen.safeArea.y / Screen.height,
            Screen.safeArea.width / Screen.width, Screen.safeArea.height / Screen.height);

        void OnEnable()
        {
            Document = GetComponent<UIDocument>();
            root = Document.rootVisualElement;
            root.pickingMode = PickingMode.Ignore;
            root.Query<Engraved>().ForEach(each => each.Letters = letters);
            tap = root.Q("tap");
            line = root.Q("line");
            words = root.Q<Label>("words");
            line.usageHints = UsageHints.DynamicTransform;
            meters = root.Q<Engraved>("meters");
            best = root.Q<Engraved>("best");
            bestTag = root.Q("tag");
            berries = root.Q<Engraved>("berries");
            berryTag = root.Q("berryTag");
            berryIcon = root.Q("berryIcon");
            resultTag = root.Q("resultTag");
            resultIcon = root.Q("resultIcon");
            resultBerries = root.Q<Engraved>("resultBerries");
            resultMost = root.Q<Engraved>("resultMost");
            pausedMeters = root.Q<Engraved>("pausedMeters");
            resultMeters = root.Q<Engraved>("resultMeters");
            resultHoney = root.Q<Engraved>("resultHoney");
            resultNote = root.Q<Engraved>("resultNote");
            resultPlain = root.Q("resultPlain");
            resultBest = root.Q("resultBest");
            paw = root.Q("paw");
            bestPaw = root.Q("bestPaw");
            count = root.Q<Engraved>("count");
            lunaHead = root.Q("lunaHead");
            lunaPaws = root.Q("lunaPaws");
            foreach (var moving in new[] { lunaHead, lunaPaws, paw, bestPaw, berryIcon })
                moving.usageHints = UsageHints.DynamicTransform;
            run = new Hung(root.Q("runSign"), 280);
            button = new Hung(root.Q("pause"), 220);
            paused = new Hung(root.Q("pausedSign"), 340);
            result = new Hung(root.Q("resultSign"), 380);
            log = new Hung(root.Q("countSign"), 280);
            settings = new Hung(root.Q("settingsSign"), 420);
            gear = root.Q("gear");
            switches = Array.ConvertAll(Rows, name =>
            {
                var peg = root.Q(name).Q("peg");
                peg.usageHints = UsageHints.DynamicTransform;
                return (peg, root.Q(name).Q("moss"), 1f);
            });
            loading = new Loading(root.Q("loading"));

            tap.RegisterCallback<PointerDownEvent>(e =>
            {
                if (finger < 0) (finger, pressed) = (e.pointerId, e.position);
            });
            tap.RegisterCallback<PointerUpEvent>(e =>
            {
                if (e.pointerId != finger) return;
                finger = -1;
                if (droppedAt == Time.frameCount) return;
                if (Vector2.Distance(pressed, e.position) < Slip) Primary?.Invoke();
            });
            tap.RegisterCallback<PointerCancelEvent>(_ => DropTouch());
            root.Q<Button>("pause").clicked += () => Pause?.Invoke();
            // iOS takes a touch back when the player leaves. Its end must not flip a switch, even some frames later.
            root.RegisterCallback<PointerDownEvent>(_ => downAt = Time.frameCount, TrickleDown.TrickleDown);
            foreach (var name in new[] { "gear", "pausedGear" })
                root.Q<Button>(name).clicked += () => { if (droppedAt < downAt) Settings?.Invoke(); };
            foreach (Switch which in Enum.GetValues(typeof(Switch)))
                root.Q<Button>(Rows[(int)which]).clicked += () => { if (droppedAt < downAt) Flip?.Invoke(which); };
            root.RegisterCallback<GeometryChangedEvent>(_ => Place());
            area = default;
            (shown, picked) = (-1, -1);
            Say(null);
        }

        /// <summary>The name and the best stand in the grove itself, so only the tap line is here.</summary>
        public void ShowReady()
        {
            Swap(null);
            Say(Opening, 0.5f);
        }

        /// <summary>The settings sign, in place of whatever sign was up.</summary>
        public void ShowSettings()
        {
            var over = greeting;
            Swap(settings);
            Say(Back);
            // The line stays where it was on the screen underneath.
            line.EnableInClassList("bare", over);
            greeting = over;
            for (var i = 0; i < switches.Length; i++) switches[i].at = -1;
            Slide(100);
        }

        /// <summary>The pegs move to where the switches are now.</summary>
        public void ShowSwitches()
        {
            if (Calm.Motion) Slide(100);
        }

        void Slide(float seconds)
        {
            for (var i = 0; i < switches.Length; i++)
            {
                var (peg, moss, at) = switches[i];
                var goal = Switches.On((Switch)i) ? 1 : 0;
                if (at == goal) continue;
                at = Mathf.MoveTowards(at, goal, seconds / SlideTime);
                switches[i].at = at;
                var eased = Mathf.SmoothStep(0, 1, at);
                peg.style.translate = new Translate(Travel * eased, 0);
                moss.style.opacity = eased;
            }
        }

        public void ShowPaused(int distance)
        {
            pausedMeters.Words = $"{distance} m";
            Swap(paused);
            Say("Tap to keep running");
        }

        /// <summary>3, 2 or 1, on a slice of log where the paused sign was.</summary>
        public void ShowCount(int number)
        {
            if (counted == number) return;
            if (counted == 0) { Swap(log); Say(null); }
            else log.Knock(number % 2 == 0 ? 55 : -55);
            counted = number;
            count.Words = number.ToString();
        }

        /// <param name="got">The berries of this run, or -1 where there are none to get.</param>
        /// <param name="most">The most in one run.</param>
        public void ShowCaught(int distance, int bestDistance, bool isBest, int got = -1, int most = 0)
        {
            resultTag.EnableInClassList("hidden", got < 0);
            if (got >= 0) LayBerries(got, most);
            var (now, other) = isBest ? (resultHoney, resultMeters) : (resultMeters, resultHoney);
            (now.Words, other.Words) = ($"{distance} m", "");
            now.Size = Fit(distance, 92, 82);
            // With no best to show below it, the number moves to the middle of the free wood. A real
            // first run is always a new best, so only runs that do not count end here.
            now.EnableInClassList("alone", !isBest && bestDistance == 0);
            (resultNote.Words, resultNote.Size) = isBest ? ("New best!", 40)
                : (bestDistance > 0 ? $"Best {bestDistance} m" : "", 30);
            resultPlain.EnableInClassList("hidden", isBest);
            resultBest.EnableInClassList("hidden", !isBest);
            stamp = Calm.Motion ? StampAfter + StampTime : 0;
            Stamp();
            Swap(result);
            Say("Tap to run again");
        }

        /// <summary>
        /// Forget the finger that is down. iOS takes a touch back when the player leaves the app,
        /// and Unity's interface hears that as a normal lift. In a slow frame it can hear the
        /// whole touch only after iOS took it back, so lifts in the same frame do not count either.
        /// </summary>
        public void DropTouch() => (finger, droppedAt) = (-1, Time.frameCount);

        /// <summary>Strawberry, count and best side by side, in the middle of the plank.</summary>
        void LayBerries(int got, int most)
        {
            const float icon = 26.36f, gap = 1, between = 13, plank = 229.7f;
            resultBerries.Words = $"{got}";
            resultMost.Words = most > 0 ? $"Best {most}" : "";
            float now = resultBerries.Wide, best = most > 0 ? between + resultMost.Wide : 0;
            var at = (plank - icon - gap - now - best) / 2;
            resultIcon.style.left = at;
            Box(resultBerries, at + icon + gap, now);
            Box(resultMost, at + icon + gap + now + between, best - between);

            static void Box(Engraved each, float left, float wide) =>
                (each.style.left, each.style.width) = (left, Mathf.Max(0, wide));
        }

        /// <param name="bestDistance">Hidden until there is one.</param>
        /// <param name="collects">Whether there are berries to get.</param>
        /// <param name="after">Seconds to wait, so the trail sign has left before this one drops in.</param>
        public void ShowRun(int bestDistance, bool collects = true, float after = 0)
        {
            loading.Skip();
            best.Words = $"Best {bestDistance} m";
            best.Size = Fit(bestDistance, 19, 19);
            bestTag.EnableInClassList("hidden", bestDistance == 0);
            berryTag.EnableInClassList("hidden", !collects);
            berryTag.EnableInClassList("alone", bestDistance == 0);
            Swap(run, after);
            button.Drop(after);
            Say(null);
        }

        public void ShowNothing()
        {
            Swap(null);
            Say(null);
        }

        public void ShowMeters(int distance)
        {
            if (distance == shown) return;
            shown = distance;
            meters.Size = Fit(distance, 43, 36);
            meters.Words = $"{distance} m";
        }

        public void ShowBerries(int count)
        {
            if (count == picked) return;
            hop = count > picked && count > 0 && !Calm.Motion ? 1 : 0;
            picked = count;
            berries.Size = count < 1000 ? 23 : 19;
            berries.Words = $"{count}";
            Jump(0);
        }

        void Jump(float seconds)
        {
            hop = Mathf.Max(0, hop - seconds / HopTime);
            berryIcon.style.scale = new Scale(Vector2.one * (1 + Hop * hop * hop));
        }

        /// <summary>Luna peeks over the distance sign for as long as she is close behind.</summary>
        public void ShowLuna(bool close)
        {
            if (close == lunaClose) return;
            lunaClose = close;
            run.Rest = close ? 4 : 0;
        }

        // Smaller only when a digit is added, so the size never changes while one rolls over.
        static float Fit(int distance, float three, float four) =>
            distance < 1000 ? three : distance < 10000 ? four : four * 0.84f;

        void Swap(Hung up, float after = 0)
        {
            counted = 0;
            foreach (var sign in new[] { run, button, paused, result, log, settings })
                if (sign != up) sign.Lift();
            up?.Drop(after);
        }

        /// <summary>
        /// A new line starts with no finger down, so one that was still dodging when Luna caught
        /// Ottie can not skip the result. With no text the old line fades out by itself.
        /// </summary>
        void Say(string text, float fade = 0.2f)
        {
            DropTouch();
            silent = text == null;
            tap.EnableInClassList("hidden", silent);
            if (silent) return;
            (words.text, breath, appear, appearTime) = (text, 0, 0, fade);
            greeting = text == Opening;
            line.RemoveFromClassList("hidden");
            // The opening has leaf shade on the trail itself.
            line.EnableInClassList("bare", text == Opening);
            line.style.opacity = 0;
            area = default;
        }

        void Update()
        {
            Place();
            var seconds = Mathf.Min(Time.deltaTime, 0.05f);
            if (loading.Up)
            {
                var covered = loading.Covers;
                loading.Move(seconds, Ready());
                if (covered && !loading.Covers) Revealed?.Invoke();
            }
            run.Move(seconds);
            button.Move(seconds);
            paused.Move(seconds);
            result.Move(seconds);
            log.Move(seconds);
            settings.Move(seconds);
            Slide(seconds);
            Breathe(seconds);
            Peek(seconds);
            if (hop > 0) Jump(seconds);
            if (stamp >= StampAfter + StampTime) return;
            stamp += seconds;
            Stamp();
            if (stamp >= StampAfter + StampTime) result.Knock(14);
        }

        void Breathe(float seconds)
        {
            // The button comes and goes with "Tap to run".
            var greets = words.text == Opening && (!silent || appear > 0);
            gear.EnableInClassList("hidden", !greets);
            gear.pickingMode = silent ? PickingMode.Ignore : PickingMode.Position;
            if (greets) gear.style.opacity = loading.Up ? 0 : appear;
            if (loading.Up) return;
            appear = Mathf.Clamp01(appear + (silent ? -seconds / Gone : seconds / appearTime));
            line.EnableInClassList("hidden", silent && appear <= 0);
            if (silent && appear <= 0) return;
            if (appear >= 1) breath += seconds;
            var dim = Calm.Motion ? 0 : (1 - Mathf.Cos(breath / Breath * 2 * Mathf.PI)) / 2;
            line.style.opacity = appear;
            words.style.opacity = Mathf.Lerp(Bright, Dim, dim);
        }

        /// <summary>Her head comes up first and her paws hook over the board just after it.</summary>
        void Peek(float seconds)
        {
            var target = lunaClose ? 1 : 0;
            if (Calm.Motion) (peek, peekSpeed) = (target, 0);
            for (var steps = Mathf.CeilToInt(seconds * 240); steps > 0; steps--)
            {
                peekSpeed += (150 * (target - peek) - 17 * peekSpeed) / 240;
                peek += peekSpeed / 240;
            }
            lunaHead.visible = lunaPaws.visible = peek > 0.01f;
            lunaHead.style.translate = new Translate(0, 46 * Mathf.Max(0, 1 - peek));
            var hook = Mathf.Clamp01((peek - 0.45f) / 0.5f);
            lunaPaws.style.translate = new Translate(0, 16 * (1 - hook));
            lunaPaws.style.opacity = hook;
        }

        void Stamp()
        {
            var part = Mathf.Clamp01((stamp - StampAfter) / StampTime);
            foreach (var each in new[] { paw, bestPaw })
            {
                each.style.opacity = part;
                each.style.scale = new Scale(Vector2.one * Mathf.Lerp(1.7f, 1, part * part));
            }
        }

        /// <summary>
        /// Everything is measured from the safe area, so it lands where it was drawn on an iPhone
        /// 17 Pro and stays clear of the camera and the home bar on the others.
        /// </summary>
        void Place()
        {
            var (now, height) = (Clear(), root.layout.height);
            if (!(height > 0) || (now == area && height == tall)) return;
            (area, tall) = (now, height);
            float top = (1 - area.yMax) * tall, bottom = area.yMin * tall;
            Top("runSign", top + 41);
            Top("pause", top + 59);
            Top("pausedSign", Mathf.Max(12, top + 27));
            Top("countSign", Mathf.Max(12, top + 27));
            Top("resultSign", Mathf.Max(12, top + 8));
            Top("settingsSign", Mathf.Max(8, top + 1));
            root.Q("gear").style.bottom = bottom + 81 - 34;
            // To the middle of the line. The paused one keeps its place on the path ahead of Ottie.
            line.style.bottom = words.text switch
            {
                Opening => bottom + 81,
                Back when greeting => bottom + 81,
                Back => tall * 0.363f,
                "Tap to keep running" => tall * 0.363f,
                _ => Mathf.Max(28, bottom + 10),
            };
            root.Q("loadingWords").style.bottom = Mathf.Max(64, bottom + 67);
        }

        void Top(string name, float points) => root.Q(name).style.top = points;
    }
}
