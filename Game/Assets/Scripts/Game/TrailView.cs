using UnityEngine;

namespace OttieRun
{
    /// <summary>Slides matching 16 m sections toward the camera so Ottie stays near the origin.</summary>
    public sealed class TrailView : MonoBehaviour
    {
        public const double Section = 16;

        public void Show(double distance) =>
            transform.localPosition = new Vector3(0, 0, -(float)(distance % Section));
    }
}
