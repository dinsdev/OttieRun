using System;
using UnityEngine;

namespace OttieRun
{
    /// <summary>Every clip in the game. RunSceneBuilder fills it from the files in Assets/Sound by their names.</summary>
    public sealed class SoundBook : ScriptableObject
    {
        [Serializable]
        public struct Page
        {
            public string noise;
            [Tooltip("They take turns, so nothing repeats at once.")]
            public AudioClip[] clips;
        }

        [Header("Loops")]
        public AudioClip calm, chase, pace, forest, boulder, fireflies, water;
        [Header("Heard once")]
        public Page[] pages;

        AudioClip[][] byNoise;

        public AudioClip[] Clips(Noise noise)
        {
            if (byNoise == null)
            {
                byNoise = new AudioClip[Enum.GetValues(typeof(Noise)).Length][];
                foreach (var page in pages)
                    if (Enum.TryParse<Noise>(page.noise, out var which)) byNoise[(int)which] = page.clips;
            }
            return byNoise[(int)noise] ?? Array.Empty<AudioClip>();
        }

        void OnValidate() => byNoise = null;

        /// <summary>False while any clip still loads. One that can not be loaded stays silent and holds nothing up.</summary>
        public bool Loaded
        {
            get
            {
                foreach (var loop in new[] { calm, chase, pace, forest, boulder, fireflies, water })
                    if (Waits(loop)) return false;
                foreach (var page in pages)
                    foreach (var clip in page.clips)
                        if (Waits(clip)) return false;
                return true;
            }
        }

        static bool Waits(AudioClip clip)
        {
            if (clip == null) return false;
            if (clip.loadState == AudioDataLoadState.Unloaded) clip.LoadAudioData();
            return clip.loadState == AudioDataLoadState.Loading;
        }
    }
}
