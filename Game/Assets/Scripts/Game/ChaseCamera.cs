using UnityEngine;

namespace OttieRun
{
    /// <summary>The approved Blender camera, with a short delay on lane changes and a close-up before the first run.</summary>
    [RequireComponent(typeof(Camera))]
    public sealed class ChaseCamera : MonoBehaviour
    {
        RunSettings settings;
        Camera lens;
        float opening, tag, aside, up;

        // After the tag his tail reaches this far past him, this far ahead of the camera, in meters.
        const float TailReach = 0.87f, TailAhead = 5.2f;
        // How much of the way to the edge of the glass it may take up.
        const float Fill = 0.93f;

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
            (tag, aside, up) = (0, 0, 0);
            Place();
        }

        /// <summary>
        /// Look down a little more after the tag, so Luna's paws stay in view, and toward his lane.
        /// </summary>
        public void ShowTag(float ottieX, float floor, float seconds)
        {
            tag = Mathf.Min(1, tag + seconds / 0.7f);
            aside = ottieX - X;
            Follow(ottieX, floor, seconds);
        }

        /// <summary>
        /// Degrees to turn so his whole tail is on the glass. He stands to one side of the view in
        /// a side lane, and a tall iPhone would cut it off. It turns and does not slide over, because
        /// the grove has only the leaves that can be seen from the middle of the trail.
        /// </summary>
        float Aside()
        {
            var glass = Fill * Mathf.Tan(Lens.fieldOfView * Mathf.Deg2Rad / 2) * Lens.aspect;
            var over = Mathf.Atan((Mathf.Abs(aside) + TailReach) / TailAhead) - Mathf.Atan(glass);
            return Mathf.Max(0, over) * Mathf.Rad2Deg * Mathf.Sign(aside);
        }

        /// <summary>
        /// Floor is the ground he runs over. The view goes up part of the way with him, so the roots and the
        /// sunbeams above keep their distance, and it leaves his jumps out.
        /// </summary>
        public void Follow(float ottieX, float floor, float seconds)
        {
            var rise = floor * settings.RiseFollow;
            up = settings.RiseDelay > 0 ? Mathf.Lerp(rise, up, Mathf.Exp(-seconds / settings.RiseDelay)) : rise;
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
            var tagged = Mathf.SmoothStep(0, 1, tag);
            var away = Mathf.Lerp(settings.CloseUpDistance, settings.CameraBack, t)
                * (1 - 0.25f * side);
            Lens.fieldOfView = Mathf.Lerp(settings.CloseUpFieldOfView, settings.CameraFieldOfView, t);
            transform.SetLocalPositionAndRotation(
                new Vector3(X + Mathf.Sin(turn) * away,
                    Mathf.Lerp(settings.CloseUpHeight, settings.CameraHeight + up, t), Mathf.Cos(turn) * away),
                Quaternion.Euler(Mathf.Lerp(settings.CloseUpPitch, settings.CameraPitch, t) + 13 * side
                    + 4 * tagged, angle - 180 + (tagged > 0 ? Aside() * tagged : 0), 0));
        }
    }
}
