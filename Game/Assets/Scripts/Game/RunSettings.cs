using UnityEngine;

namespace OttieRun
{
    /// <summary>Everything worth tuning by feel, in one asset.</summary>
    [CreateAssetMenu(menuName = "Ottie Run/Run Settings")]
    public sealed class RunSettings : ScriptableObject
    {
        [Tooltip("Movement, body and hazard sizes. Collisions use the solid sizes at once. "
            + "After changing a visible size, run Ottie Run > Rebuild Run Scene.")]
        public MoveSettings Move = new MoveSettings();

        [Tooltip("How far a finger travels before it counts as a swipe, in screen widths.")]
        public double SwipeReach = 0.07;

        [Header("Camera, from the approved Blender grove")]
        public float CameraHeight = 2.89f;
        public float CameraBack = 5.30f;
        public float CameraPitch = 5.5f;
        public float CameraFieldOfView = 61.93f;
        [Tooltip("Share of Ottie's sideways move that the camera copies.")]
        public float SideFollow = 0.625f;
        [Tooltip("Seconds the camera trails behind a lane change.")]
        public float FollowDelay = 0.03f;

        [Header("Hazards between Ottie and the camera")]
        public float FadedAlpha = 0.10f;
        public float FadeTime = 0.08f;
    }
}
