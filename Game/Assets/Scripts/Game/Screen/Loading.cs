using UnityEngine;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// The first picture Unity draws. It is the splash picture in exactly the same place, so the
    /// app opens without a jump. Honey fills the branch, then the grove shows through.
    /// </summary>
    sealed class Loading
    {
        const float WordsIn = 0.2f, Fill = 2, WordsOut = 0.15f, Cross = 0.35f;
        // Where the honey waits if the iPhone is still compiling, and the longest it waits.
        const float Wait = 0.86f, Longest = 8;
        // LaunchCover.mm still shows the splash over the first few pictures Unity draws.
        const int Hidden = 5;

        readonly VisualElement cover, words, honey;
        float clock, filled, leaving;
        int drawn;

        /// <summary>Up, with the grove still hidden behind it.</summary>
        public bool Covers { get; private set; } = true;
        /// <summary>Up, or on its way out.</summary>
        public bool Up { get; private set; } = true;

        public Loading(VisualElement cover)
        {
            this.cover = cover;
            words = cover.Q("loadingWords");
            honey = cover.Q("honey");
            Draw();
        }

        public void Skip()
        {
            Covers = Up = false;
            cover.AddToClassList("hidden");
        }

        public void Move(float seconds, bool ready)
        {
            if (!Up || ++drawn <= Hidden) return;
            clock += seconds;
            if (clock > WordsIn) filled += seconds / Fill;
            if (!ready && clock < Longest) filled = Mathf.Min(filled, Wait);
            if (filled >= 1) leaving += seconds;
            Covers = leaving < WordsOut;
            if (leaving >= WordsOut + Cross) Skip();
            else Draw();
        }

        void Draw()
        {
            words.style.opacity = Mathf.Min(clock / WordsIn, 1 - leaving / WordsOut);
            honey.style.width = Length.Percent(100 * Mathf.SmoothStep(0, 1, filled));
            cover.style.opacity = 1 - Mathf.SmoothStep(0, 1, (leaving - WordsOut) / Cross);
        }
    }
}
