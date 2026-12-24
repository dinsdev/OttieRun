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
        // The last places hold how dark the folds of the coat are, how much the lamp shines on the
        // strands in the shade, how strong the lamp is there beside the sun, and how much of the rim
        // comes from the grove's sun. A rim below zero grows in the shade.
        static readonly CoatLight Ottie = new CoatLight(
            new[]
            {
                new Vector4(0.557f, 0.281f, 0.090f, 0.50f), new Vector4(0.326f, 0.212f, 0.130f, 2.4f),
                new Vector4(0.005f, 0.002f, 0.036f), new Vector4(0.317f, 0.200f, 0.043f),
                new Vector4(1.579f, 1.001f, 0.405f), new Vector4(0.512f, 0.263f, 0.139f, 1.15f),
                new Vector4(2.400f, 1.188f, 0.324f, 0.8f),
            },
            new[]
            {
                new Vector4(0.640f, 0.281f, 0.155f, 0.75f), Vector4.zero,
                new Vector4(0.912f, 0.364f, 0.149f), Vector4.zero,
                new Vector4(1.376f, 0.653f, 0.227f), new Vector4(0, 0, 0, 1),
                new Vector4(1.200f, 0.720f, 0.342f),
            });

        static readonly CoatLight Luna = new CoatLight(
            new[]
            {
                new Vector4(0, 0, 0, 0.22f), new Vector4(0.323f, 0.365f, 1.420f),
                new Vector4(0.125f, 0.203f, 0.461f), new Vector4(0.040f, 0.020f, 0.090f),
                new Vector4(0.460f, 0.570f, 1.350f), new Vector4(0.055f, 0.090f, 0.320f, 4.2f),
                new Vector4(0.075f, 0.120f, 0.320f, -2),
            },
            new[]
            {
                new Vector4(0.23f, 0.25f, 0.92f, 0.45f), Vector4.zero,
                new Vector4(0.22f, 0.24f, 0.70f), Vector4.zero,
                new Vector4(0.36f, 0.38f, 0.86f), new Vector4(0, 0, 0, 1),
                new Vector4(0.25f, 0.37f, 0.74f),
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
