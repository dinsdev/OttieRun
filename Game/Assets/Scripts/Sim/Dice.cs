namespace OttieRun
{
    /// <summary>
    /// Small seeded random numbers. Written out here so a seed gives the same trail on every
    /// device and Unity version, which System.Random does not promise.
    /// </summary>
    public sealed class Dice
    {
        ulong state;

        public Dice(uint seed) => state = seed;

        /// <summary>A whole number from 0 up to, but not including, sides.</summary>
        public int Roll(int sides)
        {
            // SplitMix64
            state += 0x9E3779B97F4A7C15;
            var z = state;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EB;
            z ^= z >> 31;
            return (int)(((z >> 32) * (ulong)sides) >> 32);
        }
    }
}
