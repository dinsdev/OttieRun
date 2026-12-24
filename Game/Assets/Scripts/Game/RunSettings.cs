using UnityEngine;

namespace OttieRun
{
    /// <summary>Everything worth tuning by feel, in one asset.</summary>
    [CreateAssetMenu(menuName = "Ottie Run/Run Settings")]
    public sealed class RunSettings : ScriptableObject
    {
        [Tooltip("Movement, body and hazard sizes. Collisions use the solid sizes at once. "
            + "Visible sizes come from Blender. To change one, export and pack the obstacles or the boulder again.")]
        public MoveSettings Move = new MoveSettings();

        [Tooltip("Speed and rows from the start to the hardest part. The tests check these numbers for fairness, "
            + "so run them after a change. Old run logs keep the numbers they were played with.")]
        public Challenge Challenge = new Challenge();

        [Tooltip("How far a finger travels before it counts as a swipe, in screen widths.")]
        public double SwipeReach = 0.07;

        // see_grove_game.swift drops everything these views cannot see. After changing the camera or
        // the close-up, change it there too and pack the grove again.
        [Header("Camera, from the approved Blender grove")]
        public float CameraHeight = 2.89f;
        public float CameraBack = 5.30f;
        public float CameraPitch = 5.5f;
        public float CameraFieldOfView = 61.93f;
        [Tooltip("Share of Ottie's sideways move that the camera copies.")]
        public float SideFollow = 0.625f;
        [Tooltip("Seconds the camera trails behind a lane change.")]
        public float FollowDelay = 0.03f;
        [Tooltip("Share of the height of a big log that the camera goes up with him. Above 0.2 it meets the sunbeams.")]
        public float RiseFollow = 0.20f;
        [Tooltip("Seconds the camera takes to go most of that way.")]
        public float RiseDelay = 0.15f;

        [Header("Close-up before the first run")]
        [Tooltip("Degrees around Ottie. 0 is straight in front of him.")]
        public float CloseUpAngle = 25;
        public float CloseUpDistance = 4.2f;
        public float CloseUpHeight = 1.0f;
        public float CloseUpPitch = 2;
        public float CloseUpFieldOfView = 46;
        [Tooltip("Seconds from the tap until the view has settled behind him.")]
        public float OpeningTime = 1.2f;

        [Header("Hazards between Ottie and the camera")]
        public float FadedAlpha = 0.10f;
        public float FadeTime = 0.08f;
    }
}
