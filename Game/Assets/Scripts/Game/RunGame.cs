using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    public enum Stage { Ready, Running, Paused, Counting, Caught }

    /// <summary>
    /// The whole loop. Ready, run, pause, tag and retry, with input first, then the simulation,
    /// then everything drawn. Nothing drawn can change the distance or the chase.
    /// </summary>
    public sealed class RunGame : MonoBehaviour
    {
        [SerializeField] RunSettings settings;
        [SerializeField] OttieView ottie;
        [SerializeField] LunaView luna;
        [SerializeField] ChaseCamera chase;
        [SerializeField] HazardField hazards;
        [SerializeField] PickupField pickups;
        [SerializeField] TrailView trail;
        [SerializeField] OpeningSign sign;
        [SerializeField] GameScreen screen;
        [SerializeField] RunSound sound;
        [SerializeField] TextAsset practice;
        [Tooltip("What the iPhone has to compile before it can draw the run. DeviceCheck records it.")]
        [SerializeField] GraphicsStateCollection states;
        [Tooltip("Plays this trail every time. 0 picks a new one for each run.")]
        [SerializeField] int seed;

        // A long stall slows the run down instead of throwing Ottie down the trail.
        const float LongestFrame = 0.1f;
        // The tag plays before the result covers the sky.
        const float ResultAfter = 0.9f;
        // How long 3, 2 and 1 each stay before a paused run moves again.
        const float Beat = 0.65f;
        // From the result to the stamp of Luna's paw on it, and with it the tune for a new best.
        const float StampAfter = 0.43f;
        // The distance sign comes in once the trail sign has swung out of view.
        const float SignAfter = 0.25f;

        PlayerInput input;
        RunRecorder recorder;
        Pilot pilot;
        bool replaying, counts, resultShown, ran;
        float clock;
        int bestBefore;

        public Stage Stage { get; private set; }
        public RunSession Session { get; private set; }
        public RunSettings Settings => settings;
        public HazardField Hazards => hazards;
        public PickupField Pickups => pickups;
        public TrailView Scenery => trail;
        public ChaseCamera Chase => chase;
        public OttieView Ottie => ottie;
        public LunaView Luna => luna;
        public OpeningSign Sign => sign;
        public GameScreen Overlay => screen;
        public RunSound Sound => sound;
        /// <summary>The settings sign is up, in place of the one that was there. Nothing moves on behind it.</summary>
        public bool Choosing { get; private set; }
        public TextAsset Practice => practice;
        /// <summary>The trail being run, or null in the practice sequence.</summary>
        public Trail Trail => Session.Sim.Course as Trail;
        public bool ResultShown => resultShown;
        /// <summary>Seconds since the second hit, for the checks.</summary>
        public float SinceCaught => Stage == Stage.Caught ? clock : 0;
        /// <summary>The trail to play from now on. 0 picks a new one for each run.</summary>
        public int FixedSeed { get => seed; set => seed = value; }

        void Awake()
        {
            Application.targetFrameRate = 60;
            // Compile the shaders in the background while the title is up. Otherwise the first run
            // after an install stops for a third of a second.
            var compiling = states != null && states.runtimePlatform == Application.platform;
            if (compiling) states.WarmUp();
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            input = new PlayerInput();
            input.Primary += () => { if (!screen.Loading) Primary(); };
            input.Pause += PressPause;
            input.Dropped += screen.DropTouch;
            screen.Primary += Primary;
            screen.Pause += PressPause;
            screen.Settings += Choose;
            screen.Flip += Flip;
            screen.Ready = () => (!compiling || states.isWarmedUp) && sound.Ready;
            // Ottie's hello starts when he can be seen.
            screen.Revealed += () => clock = 0;
        }

        void Start()
        {
            // A check may already have started a run of its own.
            if (Session == null) Open();
        }

        void OnDestroy()
        {
            recorder?.Dispose();
            input.Dispose();
        }

        /// <summary>The first thing a player sees. Ottie waits, Luna crouches.</summary>
        public void Open()
        {
            Prepare(NextTrail(), true);
            chase.Begin(settings, true);
            luna.Begin(true);
            sign.Begin(true, Best.Meters);
            (Stage, Choosing) = (Stage.Ready, false);
            screen.ShowReady();
            // The close-up looks the other way, at tiles the run would hide.
            trail.Show(0, chase.transform.position.z, true);
            DrawReady(0, 0);
        }

        /// <summary>Straight into a fresh run from clear ground, with no close-up.</summary>
        public void Retry()
        {
            Prepare(NextTrail(), true);
            Run();
        }

        /// <summary>The repeating practice sequence. Luna stays away and the best is not touched.</summary>
        public void Practise()
        {
            Prepare(Course.Practice(), false);
            Run();
        }

        /// <summary>The practice sequence with recorded touches in place of the player.</summary>
        public void Replay(IEnumerable<TouchSample> touches)
        {
            Practise();
            replaying = true;
            foreach (var touch in touches) Session.Add(touch);
        }

        /// <summary>A chased run over rows that a check laid out itself. The best is not touched.</summary>
        public void RunOn(Course course)
        {
            Prepare(course, true);
            replaying = true;
            counts = false;
            Run();
        }

        /// <summary>
        /// Let the pilot play the run that is up now, getting the named rows wrong. Its runs
        /// leave the best alone unless a check asks for it.
        /// </summary>
        public void Autopilot(bool counts, params int[] mistakes)
        {
            pilot = new Pilot(Trail.Seed, mistakes);
            replaying = true;
            this.counts = counts;
        }

        /// <summary>Play a saved run log again from its seed and swipes.</summary>
        public void ReplayLog(string log)
        {
            var (saved, swipes) = Trace.ReadRun(log);
            Prepare(saved ?? throw new ArgumentException("The log has no seed"), true);
            replaying = true;
            counts = false;
            foreach (var (tick, swipe) in swipes) Session.Add(swipe, (double)tick / RunSim.Rate);
            Run();
        }

        public void Pause()
        {
            if (Stage != Stage.Running && Stage != Stage.Counting) return;
            Stage = Stage.Paused;
            DropTouches();
            SaveBest();
            screen.ShowPaused(Session.Meters);
        }

        /// <summary>A call or the app switcher pauses without a sound. A finger on the button gets one.</summary>
        void PressPause()
        {
            if (Stage is Stage.Running or Stage.Counting) sound.Click(Noise.Tap);
            Pause();
        }

        /// <summary>Whatever the tap line says right now. A count can not be hurried.</summary>
        public void Primary()
        {
            if (Choosing)
            {
                sound.Click(Noise.Tap);
                GoBack();
                return;
            }
            switch (Stage)
            {
                case Stage.Ready: Run(); break;
                case Stage.Paused: Count(); break;
                case Stage.Caught when resultShown: Retry(); break;
                default: return;
            }
            sound.Click(Noise.Tap);
            Buzz.Play(Shake.Tap);
        }

        /// <summary>Put up the settings sign. Only the opening and a paused run have the button for it.</summary>
        public void Choose()
        {
            if (Choosing || screen.Loading || Stage != Stage.Ready && Stage != Stage.Paused) return;
            Choosing = true;
            sound.Click(Noise.Tap);
            screen.ShowSettings();
        }

        void GoBack()
        {
            Choosing = false;
            if (Stage == Stage.Ready) screen.ShowReady();
            else screen.ShowPaused(Session.Meters);
        }

        void Flip(Switch which)
        {
            if (!Choosing) return;
            Switches.Set(which, !Switches.On(which));
            screen.ShowSwitches();
            sound.Click(Noise.Switch);
            // So the player feels what it does.
            if (which == Switch.Vibration) Buzz.Play(Shake.Tap);
        }

        Trail NextTrail() =>
            new Trail(seed != 0 ? (uint)seed : (uint)UnityEngine.Random.Range(1, int.MaxValue), settings.Challenge);

        void Prepare(Course course, bool chased)
        {
            recorder?.Dispose();
            Session = new RunSession(settings.Move, course, settings.SwipeReach, chased);
            recorder = new RunRecorder(Session);
            pilot = null;
            replaying = resultShown = Choosing = false;
            counts = chased;
            clock = 0;
            bestBefore = Best.Meters;
            input.Clear();
            hazards.Begin(settings, course);
            pickups.Begin(settings, Session, chase.transform);
            trail.Begin(new SceneryPlan(Trail?.Seed ?? 0));
            chase.Begin(settings);
            ottie.Begin(settings.Move, course.Pace);
            luna.Begin(false);
            luna.Settings = settings.Move;
            sign.Begin(false, 0);
            sound.Begin(ran);
            ran = false;
            screen.ShowMeters(0);
            screen.ShowBerries(0);
            screen.ShowLuna(false);
            Draw(0);
        }

        /// <summary>Start or carry on. A finger already on the glass belongs to the tap.</summary>
        void Run()
        {
            DropTouches();
            Stage = Stage.Running;
            ran = true;
            // The first run swings away from the trail sign, and two signs at once would be a muddle.
            // The camera knows how far it has swung, even after a pause in the middle.
            var swung = (1 - chase.CloseUp) * settings.OpeningTime;
            screen.ShowRun(bestBefore, Session.Basket != null, Mathf.Max(0, SignAfter - swung));
        }

        void Count()
        {
            Stage = Stage.Counting;
            clock = 0;
            screen.ShowCount(3);
        }

        void CountDown()
        {
            input.Clear();
            if (clock < 3 * Beat)
            {
                screen.ShowCount(3 - (int)(clock / Beat));
                return;
            }
            Run();
            input.Rest();
        }

        void Update()
        {
            var seconds = Mathf.Min(Time.deltaTime, LongestFrame);
            clock += seconds;
            // A call that is only a banner leaves the game in front, and iOS tells nobody but the sound.
            if (Buzz.CallCame()) Interrupt(true);
            switch (Stage)
            {
                case Stage.Ready:
                    input.Clear();
                    DrawReady(clock, seconds);
                    break;
                case Stage.Paused:
                    input.Clear();
                    break;
                case Stage.Counting:
                    CountDown();
                    break;
                case Stage.Running:
                    Advance(seconds);
                    break;
                case Stage.Caught:
                    input.Clear();
                    DrawTag(seconds);
                    break;
            }
            // It also comes back up when a run starts right after the settings.
            sign.Sink(Choosing && Stage == Stage.Ready, seconds);
            sound.Show(Stage switch
            {
                Stage.Ready => screen.Loading ? Mood.Silent : Mood.Opening,
                Stage.Running => Mood.Running,
                Stage.Caught => Mood.Silent,
                _ => Mood.Waiting,
            }, seconds);
        }

        void Advance(float seconds)
        {
            if (replaying) input.Clear();
            else input.Send(Session, Time.unscaledTimeAsDouble, seconds);
            pilot?.Drive(Session);
            Session.Advance(seconds);
            recorder.Write();
            screen.ShowMeters(Session.Meters);
            screen.ShowBerries(Session.Basket?.Berries ?? 0);
            screen.ShowLuna(Session.Chase is { Close: true });
            Draw(seconds);
            // Last, and only from what has happened, so nothing heard can change the run.
            sound.Follow(Session.Sim, Session.Ahead, ottie.Moves.Step(Session.Sim.PlayTime(Session.Ahead)), Session.Basket);
            if (!Session.Over) return;
            Stage = Stage.Caught;
            clock = 0;
            SaveBest();
            recorder.Flush();
            screen.ShowNothing();
        }

        void SaveBest()
        {
            if (!counts) return;
            Best.Offer(Session.Meters);
            // The count is over once Luna has him. A berry still on its way does not get there.
            Best.OfferBerries(Session.Basket?.Berries ?? 0);
        }

        void DrawReady(float time, float seconds)
        {
            Light();
            ottie.ShowReady(time, seconds);
            luna.ShowReady(time, seconds);
            if (screen.Loading) pickups.Warm();
            else pickups.Show(Session.Sim, Session.Sim.PlayTime(), 0, Vector3.zero);
        }

        /// <summary>Both characters change to their lighter model and the sun as the view swings away.</summary>
        void Light() => ottie.Body.CloseUp = luna.Body.CloseUp = chase.CloseUp;

        void DrawTag(float seconds)
        {
            Light();
            ottie.ShowTag(Session.Sim, clock, seconds);
            // The score has stopped. He still needs room to brake, so the trail slides on under him.
            var distance = Session.Sim.Distance() + ottie.Moves.Braking(clock);
            luna.ShowTag(Session.Sim, ottie.Moves.Spot, distance, clock, seconds);
            chase.ShowTag(ottie.transform.localPosition.x, ottie.Floor, seconds);
            trail.Show(distance, chase.transform.position.z, chase.CloseUp > 0);
            hazards.ShowTag(Session.Sim.TrailClock(), distance, clock, seconds);
            pickups.Show(Session.Sim, Session.Sim.PlayTime(), distance, ottie.transform.localPosition, clock);
            if (resultShown || clock < ResultAfter) return;
            resultShown = true;
            var isBest = counts && Session.Meters > bestBefore;
            screen.ShowCaught(Session.Meters, Best.Meters, isBest, Session.Basket?.Berries ?? -1, Best.Berries);
            if (isBest) sound.Celebrate(StampAfter);
        }

        void Draw(float seconds)
        {
            var sim = Session.Sim;
            var ahead = Session.Ahead;
            var x = (float)sim.DrawnX(ahead);
            var distance = sim.Distance(ahead);
            Light();
            ottie.Show(sim, ahead, seconds);
            luna.ShowRun(Session, ahead, seconds);
            chase.Follow(x, (float)sim.Floor(ahead), seconds);
            trail.Show(distance, chase.transform.position.z, chase.CloseUp > 0);
            sign.Place(distance);
            hazards.Show(sim.TrailClock(ahead), distance, x, (float)sim.TargetX, chase.X, seconds);
            pickups.Show(sim, sim.PlayTime(ahead), distance, new Vector3(x, (float)sim.Lift(ahead), 0));
        }

        // A call, a notification or the app switcher. Only a tap starts the run again.
        void OnApplicationPause(bool paused) => Interrupt(paused);
        void OnApplicationFocus(bool focused) => Interrupt(!focused);

        void Interrupt(bool away)
        {
            recorder?.Flush();
            if (away)
            {
                Pause();
                sound.Leave(Stage == Stage.Paused);
            }
            input?.Reset();
            screen.DropTouch();
            DropTouches();
        }

        void DropTouches()
        {
            input?.Clear();
            if (!replaying) Session?.ClearTouches();
        }
    }
}
