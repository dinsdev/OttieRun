using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// A big log he can run on. One piece has the near end, a ramp or a blunt end, and as many equal pieces as
    /// it needs carry on from there. The shader cuts the last one off at the far end, which nobody can see.
    /// </summary>
    public sealed class BigLogView : MonoBehaviour
    {
        [SerializeField] MeshFilter[] pieces;
        [SerializeField] Mesh[] ramp, blunt, middle;
        [Tooltip("The dark patch on the ground, for the near end and for the far one.")]
        [SerializeField] Renderer underNear, underFar;
        [SerializeField] Material underRamp, underBlunt;

        /// <summary>Meters along the trail that every piece covers, and how far its bark may stand out in front.</summary>
        public const float Piece = 4;
        // The camera is this far from a piece when it changes to a simpler one.
        const float Middle = 14, Far = 45;

        static readonly int Length = Shader.PropertyToID("_Length");
        MaterialPropertyBlock block;
        Renderer[] looks;

        public BigLog Log { get; private set; }
        /// <summary>The pieces in use, for the checks.</summary>
        public int Pieces { get; private set; }
        public MeshFilter[] Shapes => pieces;

        public void Begin(BigLog log, MoveSettings set)
        {
            Log = log;
            looks ??= System.Array.ConvertAll(pieces, p => p.GetComponent<Renderer>());
            block ??= new MaterialPropertyBlock();
            var length = (float)(log.End - log.Start);
            Pieces = Mathf.Min(pieces.Length, Mathf.CeilToInt(length / Piece - 0.001f));
            for (var i = 0; i < pieces.Length; i++)
            {
                looks[i].enabled = i < Pieces;
                pieces[i].transform.localPosition = Vector3.forward * (i * Piece);
                block.SetFloat(Length, i == Pieces - 1 ? length - i * Piece : 99);
                looks[i].SetPropertyBlock(block);
            }
            underNear.sharedMaterial = log.Ramp ? underRamp : underBlunt;
            // Each patch covers half of it. Seen from its own end, the picture runs out along the log and then stays the same.
            foreach (var (under, end, way) in new[] { (underNear, 0f, 1f), (underFar, length, -1f) })
            {
                block.SetFloat(Length, length / 2);
                under.SetPropertyBlock(block);
                under.transform.localPosition = new Vector3(0, 0.004f, end);
                under.transform.localScale = new Vector3(1, 1, way);
            }
            transform.localPosition = new Vector3(log.Lane * (float)set.LaneWidth, 0, 0);
            gameObject.SetActive(true);
        }

        /// <summary>Put it where it is for someone who has run this far, with the camera this many meters behind him.</summary>
        public void Show(double distance, float cameraBack)
        {
            var z = (float)(Log.Start - distance);
            var at = transform.localPosition;
            transform.localPosition = new Vector3(at.x, 0, z);
            for (var i = 0; i < Pieces; i++)
            {
                var away = z + i * Piece + cameraBack;
                var level = away < Middle ? 0 : away < Far ? 1 : 2;
                var shape = (i > 0 ? middle : Log.Ramp ? ramp : blunt)[level];
                if (pieces[i].sharedMesh != shape) pieces[i].sharedMesh = shape;
            }
        }
    }
}
