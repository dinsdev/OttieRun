using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// The light on one character's coat, for the run and for the opening close-up. The numbers
    /// were fitted to film pictures, region by region, together with the look in the exporters.
    /// </summary>
    public sealed class CoatLight
    {
        static readonly int[] Names =
        {
            Shader.PropertyToID("_FurHigh"), Shader.PropertyToID("_FurSky"),
            Shader.PropertyToID("_FurLow"), Shader.PropertyToID("_FurGround"),
            Shader.PropertyToID("_FurKey"), Shader.PropertyToID("_FurLamp"),
            Shader.PropertyToID("_FurRim"),
        };

        // Sky and what the grove adds to it, ground and the same, sun, lamp behind the camera, rim.
        // The power in the first row's last place says how dark the folds of the coat are.
        static readonly CoatLight Ottie = new CoatLight(
            new[]
            {
                new Vector4(0.348f, 0.156f, 0.050f, 0.50f), new Vector4(0.204f, 0.118f, 0.072f),
                new Vector4(0.003f, 0.001f, 0.020f), new Vector4(0.198f, 0.111f, 0.024f),
                new Vector4(0.987f, 0.556f, 0.225f), new Vector4(0.320f, 0.146f, 0.077f),
                new Vector4(0.003f, 0.003f, 0),
            },
            new[]
            {
                new Vector4(0.520f, 0.205f, 0.112f, 0.75f), Vector4.zero,
                new Vector4(0.740f, 0.265f, 0.108f), Vector4.zero,
                new Vector4(1.120f, 0.475f, 0.165f), Vector4.zero,
                new Vector4(0.600f, 0.340f, 0.170f),
            });

        static readonly CoatLight Luna = new CoatLight(
            new[]
            {
                new Vector4(0, 0, 0, 0.22f), new Vector4(0.323f, 0.365f, 1.420f),
                new Vector4(0.125f, 0.203f, 0.461f), new Vector4(0.100f, 0.020f, 0),
                new Vector4(0.552f, 0.556f, 1.105f), new Vector4(0.048f, 0.107f, 0.268f),
                new Vector4(0.060f, 0.120f, 0.240f),
            },
            new[]
            {
                new Vector4(0.23f, 0.25f, 0.92f, 0.45f), Vector4.zero,
                new Vector4(0.22f, 0.24f, 0.70f), Vector4.zero,
                new Vector4(0.36f, 0.38f, 0.86f), Vector4.zero,
                new Vector4(0.20f, 0.30f, 0.60f),
            });

        readonly Vector4[] run, studio;

        CoatLight(Vector4[] run, Vector4[] studio) => (this.run, this.studio) = (run, studio);

        public static CoatLight For(ActorInfo info) => info.velvet == 0 ? Ottie : Luna;

        public void Set(MaterialPropertyBlock block, float close)
        {
            for (var i = 0; i < Names.Length; i++)
                block.SetVector(Names[i], Vector4.Lerp(run[i], studio[i], close));
        }
    }
}
