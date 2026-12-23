using UnityEngine;

namespace OttieRun
{
    /// <summary>The approved Blender camera, with a short delay on lane changes.</summary>
    [RequireComponent(typeof(Camera))]
    public sealed class ChaseCamera : MonoBehaviour
    {
        RunSettings settings;

        public float X { get; private set; }
        public Camera Lens { get; private set; }

        public void Begin(RunSettings settings)
        {
            this.settings = settings;
            Lens = GetComponent<Camera>();
            X = 0;
            Place();
        }

        public void Follow(float ottieX, float seconds)
        {
            var target = ottieX * settings.SideFollow;
            X = settings.FollowDelay > 0
                ? Mathf.Lerp(target, X, Mathf.Exp(-seconds / settings.FollowDelay))
                : target;
            Place();
        }

        void Place()
        {
            Lens.fieldOfView = settings.CameraFieldOfView;
            transform.SetLocalPositionAndRotation(
                new Vector3(X, settings.CameraHeight, -settings.CameraBack),
                Quaternion.Euler(settings.CameraPitch, 0, 0));
        }
    }
}
