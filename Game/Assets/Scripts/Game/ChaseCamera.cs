using UnityEngine;

namespace OttieRun
{
    /// <summary>The approved Blender camera, with a short delay on lane changes and a close-up before the first run.</summary>
    [RequireComponent(typeof(Camera))]
    public sealed class ChaseCamera : MonoBehaviour
    {
        RunSettings settings;
        Camera lens;
        float opening, tag;

        public float X { get; private set; }
        public Camera Lens => lens != null ? lens : lens = GetComponent<Camera>();
        /// <summary>1 in the opening close-up and 0 once behind him.</summary>
        public float CloseUp => opening;
        /// <summary>Whether the view has settled behind Ottie.</summary>
        public bool Settled => opening <= 0;

        public void Begin(RunSettings settings, bool closeUp = false)
        {
            this.settings = settings;
            X = 0;
            opening = closeUp ? 1 : 0;
            tag = 0;
            Place();
        }

        /// <summary>Look down a little more after the tag, so the button leaves Luna's paws in view.</summary>
        public void ShowTag(float ottieX, float seconds)
        {
            tag = Mathf.Min(1, tag + seconds / 0.7f);
            Follow(ottieX, seconds);
        }

        public void Follow(float ottieX, float seconds)
        {
            var target = ottieX * settings.SideFollow;
            X = settings.FollowDelay > 0
                ? Mathf.Lerp(target, X, Mathf.Exp(-seconds / settings.FollowDelay))
                : target;
            opening = Mathf.Max(0, opening - seconds / settings.OpeningTime);
            Place();
        }

        /// <summary>
        /// Swings around Ottie from the close-up to the chase view. The angle is 180 behind him
        /// and 0 in front.
        /// </summary>
        void Place()
        {
            var t = Mathf.SmoothStep(0, 1, 1 - opening);
            var angle = Mathf.Lerp(settings.CloseUpAngle, 180, t);
            var turn = angle * Mathf.Deg2Rad;
            // It cuts the corner on the way round, to stay clear of the mushrooms on the bank,
            // and looks down a little more while it is near.
            var side = Mathf.Sin(t * Mathf.PI);
            var away = Mathf.Lerp(settings.CloseUpDistance, settings.CameraBack, t)
                * (1 - 0.25f * side);
            Lens.fieldOfView = Mathf.Lerp(settings.CloseUpFieldOfView, settings.CameraFieldOfView, t);
            transform.SetLocalPositionAndRotation(
                new Vector3(X + Mathf.Sin(turn) * away,
                    Mathf.Lerp(settings.CloseUpHeight, settings.CameraHeight, t), Mathf.Cos(turn) * away),
                Quaternion.Euler(Mathf.Lerp(settings.CloseUpPitch, settings.CameraPitch, t) + 13 * side
                    + 4 * Mathf.SmoothStep(0, 1, tag), angle - 180, 0));
        }
    }
}
