using UnityEngine;

namespace OttieRun
{
    /// <summary>One reusable 16 m piece of ground and scenery.</summary>
    public sealed class TrailSection : MonoBehaviour
    {
        [SerializeField] Scenery kind;
        public Scenery Kind => kind;
    }
}
