namespace OttieRun
{
    /// <summary>
    /// Everything that can be heard once. The files in Assets/Sound have the same names in small letters with
    /// dashes. HitWood is hit-wood.wav, or hit-wood-1.wav and so on, which take turns. To add a sound, see
    /// docs/reviews/sound.md.
    /// </summary>
    public enum Noise
    {
        Tap, Switch,
        Jump, Land, Slide, Dodge,
        HitWood, HitLeaves, HitBoulder, HitLog,
        Scramble, Drop, MossLand, MossStep,
        Luna, Pat,
        Berry, Jar, Yarn, Saved, Dewdrop, Splash, Flung, Shaken,
        // Short pieces of music. They follow the Music switch.
        GivesUp, Tag, NewBest,
    }

    /// <summary>Everything that can be felt. Buzz.mm plays them in this order.</summary>
    public enum Shake { Tap, Thud, Crash, Purr, Pats, Pass }

    /// <summary>One thing to hear or feel, some seconds from now.</summary>
    public readonly struct Cue
    {
        public readonly Noise? Noise;
        public readonly Shake? Shake;
        public readonly float After, Volume;

        Cue(Noise? noise, Shake? shake, float after, float volume) =>
            (Noise, Shake, After, Volume) = (noise, shake, after, volume);
        public Cue(Noise noise, float after = 0, float volume = 1) : this(noise, null, after, volume) { }
        public Cue(Shake shake, float after = 0) : this(null, shake, after, 1) { }

        public override string ToString() => $"{Noise?.ToString() ?? $"[{Shake}]"}";
    }
}
