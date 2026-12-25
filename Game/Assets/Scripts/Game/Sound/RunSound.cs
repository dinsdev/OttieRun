using System;
using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>What the player hears around the run itself.</summary>
    public enum Mood { Silent, Opening, Running, Waiting }

    /// <summary>
    /// Plays the music, the sounds and the vibration. RunCues says what happens and this says how it is played.
    /// The calm tune, the chase tune and the light drums always run side by side, so any of them can take over
    /// in the middle of a bar.
    /// </summary>
    public sealed class RunSound : MonoBehaviour
    {
        [SerializeField] SoundBook book;

        // The tune: 150 beats a minute, and a new run starts it eight bars further on.
        const float Beat = 0.4f;
        const int Parts = 4;
        const double Lead = 0.05;               // Seconds for all three to start on the same sample
        // How loud, from 0 to 1. The clips are already level with each other on a phone.
        const float Playing = 0.6f, Hinted = 0.4f, Held = 0.4f, UnderFlourish = 0.3f;
        const float Muffled = 1200, Clear = 22000;   // Highest pitch that gets through, in hertz
        // Seconds. The chase hides under the thud, the calm comes back softly.
        const float ToChase = 0.08f, ToCalm = 0.25f, Stop = 0.05f, FadeIn = 1, ToRun = 0.3f;
        const float Flourish = 1.2f, AfterFlourish = 0.6f;
        // The speed at which the light drums start to join in, and where they are all there, in meters a second.
        const float DrumsFrom = 8.5f, DrumsAt = 14;
        const float DrumsInChase = 0.35f;       // The chase has drums of its own
        const float RollOut = 1.2f;             // A boulder rolls on this long after the tag
        const float PieceFade = 0.3f;           // A short tune makes room for the next thing
        const float Across = 4, Slower = 1.5f;  // How fast the rumble may change sides and pitch, a second
        const int Voices = 10;

        AudioSource calm, chase, pace, forest, boulder, piece, click;
        AudioLowPassFilter[] filters;
        AudioSource[] voices;
        readonly RunCues cues = new RunCues();
        readonly List<Cue> fresh = new List<Cue>();
        readonly List<(float left, Cue cue)> waiting = new List<(float left, Cue cue)>();
        readonly int[] turn = new int[Enum.GetValues(typeof(Noise)).Length];
        float near, drums, tune, air, open, ease, duck, rumble, side, pitch = 1, back = -1, pieceFade = 1;
        int part, voice;
        bool frozen, fresher, sounded;
        Noise playing;

        /// <summary>Raised for each sound that is really played, for the checks.</summary>
        public event Action<Noise> Heard;

        /// <summary>Whether every clip can start without a wait.</summary>
        public bool Ready => book == null || book.Loaded;

        /// <summary>How much of the chase is heard, how much of the light drums, and how loud the tune is. For the checks.</summary>
        public float Near => near;
        public float Drums => drums;
        public float Tune => tune * duck;
        /// <summary>How loud the nearest boulder is, and how clear the tune, from 0 to 1.</summary>
        public float Rumble => rumble;
        public float Open => open;
        /// <summary>Where the three loops are, in samples.</summary>
        public (int calm, int chase, int pace) At => (calm.timeSamples, chase.timeSamples, pace.timeSamples);

        static bool Music => Switches.On(Switch.Music) && !Buzz.OtherMusic;
        static bool Sounds => Switches.On(Switch.Sounds);

        void Awake()
        {
            calm = Source("Calm", book.calm, true);
            chase = Source("Chase", book.chase, true);
            pace = Source("Pace", book.pace, true);
            filters = Array.ConvertAll(new[] { calm, chase, pace }, loop => loop.gameObject.AddComponent<AudioLowPassFilter>());
            forest = Source("Forest", book.forest, true);
            boulder = Source("Boulder", book.boulder, true);
            piece = Source("Piece", null, false);
            click = Source("Click", null, false);
            voices = new AudioSource[Voices];
            for (var i = 0; i < Voices; i++) voices[i] = Source($"Voice {i}", null, false);
            duck = 1;
            Buzz.Prepare();
        }

        AudioSource Source(string name, AudioClip clip, bool loop)
        {
            var source = new GameObject(name).AddComponent<AudioSource>();
            source.transform.SetParent(transform, false);
            (source.clip, source.loop, source.playOnAwake, source.spatialBlend) = (clip, loop, false, 0);
            // No doppler, no rooms. Everything is mixed as it is.
            source.bypassReverbZones = true;
            (source.volume, source.priority) = (0, loop ? 0 : 128);
            return source;
        }

        /// <summary>A new run is laid out. Whatever the last one still had to say is dropped.</summary>
        /// <param name="again">Whether it follows another run, so the tune starts from a new spot.</param>
        public void Begin(bool again)
        {
            cues.Begin();
            waiting.Clear();
            Freeze(false);
            foreach (var each in voices) each.Stop();
            piece.Stop();
            Buzz.Stop();
            (near, back, duck, ease, rumble, drums) = (0, -1, 1, 0, 0, 0);
            fresher |= again;
        }

        /// <summary>A tap on something that is not the run, such as a sign or a button.</summary>
        public void Click(Noise noise)
        {
            var clips = book.Clips(noise);
            if (!Sounds || clips.Length == 0) return;
            click.clip = clips[0];
            click.volume = 1;
            click.Play();
            Heard?.Invoke(noise);
        }

        /// <summary>The result is up and it is the longest run so far.</summary>
        public void Celebrate(float after) => waiting.Add((after, new Cue(Noise.NewBest)));

        /// <summary>Listen to a run up to what is drawn now.</summary>
        public void Follow(RunSim sim, double ahead, float stride)
        {
            fresh.Clear();
            cues.Follow(sim, ahead, stride, fresh);
            foreach (var cue in fresh)
                if (cue.After > 0) waiting.Add((cue.After, cue));
                else Play(cue);
            if (cues.Relieved)
            {
                // Whatever is left of this beat.
                back = Beat - (calm.clip == null ? 0 : calm.timeSamples / (float)calm.clip.frequency % Beat);
                ease = Flourish + AfterFlourish;
            }
            if (cues.Chased) (back, ease) = (-1, 0);
            var (row, lane, seconds) = cues.Boulder(sim, ahead);
            rumble = row < 0 ? 0 : RunCues.Loud(seconds);
            drums = Mathf.InverseLerp(DrumsFrom, DrumsAt, (float)sim.Speed(ahead));
            if (row < 0) return;
            side = Mathf.Clamp((float)(lane * sim.LaneWidth - sim.DrawnX(ahead)) / 8, -0.5f, 0.5f);
            // Lower once it rolls away from him.
            pitch = Mathf.Lerp(1.06f, 0.9f, Mathf.InverseLerp(0.15f, -0.3f, (float)seconds));
        }

        /// <summary>Mix everything for one drawn frame.</summary>
        public void Show(Mood mood, float seconds)
        {
            var goes = mood is Mood.Running or Mood.Silent;
            // Before anything goes on, so that half a growl does not come back after its switch is off.
            if (sounded && !Sounds)
                foreach (var each in voices) each.Stop();
            sounded = Sounds;
            Freeze(mood == Mood.Waiting);
            if (goes) Wait(seconds);
            if (mood != Mood.Running) rumble = mood == Mood.Waiting ? 0 : Mathf.MoveTowards(rumble, 0, seconds / RollOut);

            if (back >= 0 && goes) back -= seconds;
            var chased = cues.Chased || back > 0;
            near = Mathf.MoveTowards(near, chased ? 1 : 0, seconds / (chased ? ToChase : ToCalm));
            if (goes) ease = Mathf.Max(0, ease - seconds);
            duck = Mathf.Lerp(1, UnderFlourish / Playing, Mathf.Clamp01(ease / AfterFlourish));

            var target = mood switch { Mood.Opening => Hinted, Mood.Running => Playing, Mood.Waiting => Held, _ => 0 };
            tune = Mathf.MoveTowards(tune, target, seconds * Playing / (target == 0 ? Stop : mood == Mood.Opening ? FadeIn : ToRun));
            open = Mathf.MoveTowards(open, mood == Mood.Running ? 1 : 0, seconds / ToRun);
            Loops(target > 0);
            Mix();
            air = Mathf.MoveTowards(air, 1, seconds / FadeIn);
            Level(forest, Sounds ? air : 0);
            var quiet = boulder.volume <= 0;
            boulder.panStereo = quiet ? side : Mathf.MoveTowards(boulder.panStereo, side, seconds * Across);
            boulder.pitch = quiet ? pitch : Mathf.MoveTowards(boulder.pitch, pitch, seconds * Slower);
            Level(boulder, Sounds ? rumble : 0);
            // Her relief is over when he runs into the next thing, and the tag makes room for a new best.
            var over = cues.Chased && playing == Noise.GivesUp;
            foreach (var (left, cue) in waiting) over |= cue.Noise == Noise.NewBest && left < PieceFade;
            if (over) pieceFade = Mathf.MoveTowards(pieceFade, 0, seconds / PieceFade);
            if (piece.isPlaying) piece.volume = Music ? pieceFade : 0;
        }

        void Loops(bool wanted)
        {
            var music = Music;
            // Everything stops when a phone call or new headphones reset the sound, so it is asked each time.
            if (wanted && music && (fresher || !calm.isPlaying || !chase.isPlaying || !pace.isPlaying)) StartTune();
            else if (calm.isPlaying && (!music || tune <= 0 && !wanted))
                foreach (var loop in new[] { calm, chase, pace }) loop.Stop();
        }

        /// <summary>
        /// The app goes away, and iOS stops drawing at once. So everything holds still here and now, and it comes
        /// back the way a paused run sounds.
        /// </summary>
        public void Leave(bool paused)
        {
            Freeze(true);
            Buzz.Stop();
            if (!paused) return;
            (open, tune, rumble) = (0, Mathf.Min(tune, Held), 0);
            boulder.volume = 0;
            Mix();
        }

        void Mix()
        {
            var level = Music ? tune * duck : 0;
            calm.volume = level * Mathf.Cos(near * Mathf.PI / 2);
            chase.volume = level * Mathf.Sin(near * Mathf.PI / 2);
            pace.volume = level * drums * Mathf.Lerp(1, DrumsInChase, near);
            // Evenly by ear, which is not evenly in hertz.
            var cutoff = Muffled * Mathf.Pow(Clear / Muffled, open);
            foreach (var filter in filters) (filter.enabled, filter.cutoffFrequency) = (open < 1, cutoff);
        }

        void StartTune()
        {
            fresher = false;
            var at = AudioSettings.dspTime + Lead;
            foreach (var loop in new[] { calm, chase, pace })
            {
                if (loop.clip == null) continue;
                loop.Stop();
                loop.timeSamples = loop.clip.samples / Parts * part;
                loop.PlayScheduled(at);
            }
            part = (part + 1) % Parts;
        }

        static void Level(AudioSource loop, float volume)
        {
            loop.volume = volume;
            if (loop.clip == null || volume > 0 == loop.isPlaying) return;
            if (volume > 0) loop.Play();
            else loop.Stop();
        }

        /// <summary>Hold the sounds of the run still while it waits. A growl goes on where it was.</summary>
        void Freeze(bool still)
        {
            if (frozen == still) return;
            frozen = still;
            foreach (var each in voices)
                if (still) each.Pause();
                else each.UnPause();
            if (still)
            {
                piece.Pause();
                Buzz.Stop();
            }
            else piece.UnPause();
        }

        void Wait(float seconds)
        {
            for (var i = waiting.Count - 1; i >= 0; i--)
            {
                var (left, cue) = waiting[i];
                if (left - seconds > 0) waiting[i] = (left - seconds, cue);
                else
                {
                    waiting.RemoveAt(i);
                    Play(cue);
                }
            }
        }

        void Play(Cue cue)
        {
            if (cue.Shake is Shake shake) Buzz.Play(shake);
            if (cue.Noise is not Noise noise) return;
            var clips = book.Clips(noise);
            var music = noise >= Noise.GivesUp;
            if (clips.Length == 0 || !(music ? Music : Sounds)) return;
            AudioSource source;
            if (music)
            {
                (source, pieceFade, playing) = (piece, 1, noise);
                source.volume = 1;
            }
            else
            {
                source = voices[voice];
                voice = (voice + 1) % Voices;
                source.volume = cue.Volume;
            }
            source.clip = clips[turn[(int)noise]++ % clips.Length];
            source.Play();
            Heard?.Invoke(noise);
        }
    }
}
