using UnityEngine;

namespace OttieRun
{
    /// <summary>The longest run on this device, in whole meters. Kept in local storage only.</summary>
    public static class Best
    {
        /// <summary>Tests use their own key so they never touch a real best.</summary>
        public static string Key = "best-meters";

        public static int Meters => PlayerPrefs.GetInt(Key, 0);

        public static void Offer(int meters)
        {
            if (meters <= Meters) return;
            PlayerPrefs.SetInt(Key, meters);
            // Written at once, because iOS can end a suspended app without telling it.
            PlayerPrefs.Save();
        }
    }
}
