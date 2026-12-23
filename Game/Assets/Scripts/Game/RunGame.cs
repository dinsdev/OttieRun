using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>Runs one endless practice: input, then simulation, then everything drawn.</summary>
    public sealed class RunGame : MonoBehaviour
    {
        [SerializeField] RunSettings settings;
        [SerializeField] OttieView ottie;
        [SerializeField] ChaseCamera chase;
        [SerializeField] HazardField hazards;
        [SerializeField] TrailView trail;
        [SerializeField] TextAsset practice;

        // A long stall slows the run down instead of throwing Ottie down the trail.
        const float LongestFrame = 0.1f;

        PlayerInput input;
        RunRecorder recorder;
        bool replaying;

        public RunSession Session { get; private set; }
        public RunSettings Settings => settings;
        public HazardField Hazards => hazards;
        public ChaseCamera Chase => chase;
        public OttieView Ottie => ottie;
        public TextAsset Practice => practice;

        void Awake()
        {
            Application.targetFrameRate = 60;
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            input = new PlayerInput();
            Restart();
        }

        void OnDestroy()
        {
            recorder?.Dispose();
            input.Dispose();
        }

        /// <summary>Back to the start of the practice sequence.</summary>
        public void Restart()
        {
            recorder?.Dispose();
            Session = new RunSession(settings.Move, Course.Practice(), settings.SwipeReach);
            recorder = new RunRecorder(Session);
            replaying = false;
            input.Clear();
            hazards.Begin(settings, Session.Sim.Course);
            chase.Begin(settings);
            Draw(0);
        }

        /// <summary>Start again with recorded touches in place of the player.</summary>
        public void Replay(IEnumerable<TouchSample> touches)
        {
            Restart();
            replaying = true;
            foreach (var touch in touches) Session.Add(touch);
        }

        void Update()
        {
            var seconds = Mathf.Min(Time.deltaTime, LongestFrame);
            if (replaying) input.Clear();
            else input.Send(Session, Time.unscaledTimeAsDouble, seconds);
            Session.Advance(seconds);
            recorder.Write();
            Draw(seconds);
        }

        void Draw(float seconds)
        {
            var sim = Session.Sim;
            var ahead = Session.Ahead;
            var x = (float)sim.DrawnX(ahead);
            var distance = sim.Distance(ahead);
            ottie.Show(sim, ahead);
            chase.Follow(x, seconds);
            trail.Show(distance);
            hazards.Show(distance, x, (float)sim.TargetX, chase.X, seconds);
        }

        void OnApplicationPause(bool paused) => DropTouches();
        void OnApplicationFocus(bool focused) => DropTouches();

        void DropTouches()
        {
            recorder?.Flush();
            if (replaying) return;
            input?.Clear();
            Session?.ClearTouches();
        }
    }
}
