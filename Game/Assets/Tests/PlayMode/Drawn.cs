using System.Collections.Generic;
using UnityEngine;

namespace OttieRun.Tests
{
    /// <summary>Reads back the points the graphics chip just posed, so checks see what the player sees.</summary>
    static class Drawn
    {
        /// <summary>A trail that is as fast and as hard from its first step as others are after the last one.</summary>
        public static Challenge FlatOut => Challenge.Hardest;

        /// <summary>
        /// The start, the end of the old climb and the fastest a run gets. What is drawn is looked at in all of
        /// them, since a clip that fits at one speed can come apart at another.
        /// </summary>
        public static readonly double[] Speeds = { 8, 11, new Challenge().Pace().Top };

        static readonly Dictionary<GraphicsBuffer, Vector4[]> rows = new Dictionary<GraphicsBuffer, Vector4[]>();

        /// <summary>Every row of one part as fours of numbers. The position comes first. The array is reused.</summary>
        public static Vector4[] Rows(ActorBody.Part part, bool rest = false)
        {
            var buffer = rest ? part.Rest : part.Posed;
            if (!rows.TryGetValue(buffer, out var all)) rows[buffer] = all = new Vector4[part.Rows * buffer.stride / 16];
            buffer.GetData(all);
            return all;
        }

        /// <summary>World positions of the coat, the painted parts, the eyes and both ends of every hair.</summary>
        public static IEnumerable<Vector3> Points(ActorBody body, int skip = 1)
        {
            var (place, level) = (body.Place, body.Shown);
            foreach (var part in new[] { level.Fur, level.Bare, level.Eyes, level.Hairs })
            {
                if (part.Rows == 0) continue;
                var wide = part == level.Hairs ? 5 : 4;
                var all = Rows(part);
                for (var i = 0; i < all.Length; i += wide * skip)
                {
                    yield return place.MultiplyPoint3x4(all[i]);
                    if (wide == 5) yield return place.MultiplyPoint3x4(all[i + 2]);
                }
            }
        }

        /// <summary>The part of the picture a character covers, from 0 to 1 each way.</summary>
        public static Rect Seen(Camera lens, ActorBody body, int skip = 1)
        {
            Vector2 min = Vector2.positiveInfinity, max = Vector2.negativeInfinity;
            var toClip = lens.projectionMatrix * lens.worldToCameraMatrix;
            foreach (var point in Points(body, skip))
            {
                var p = toClip * new Vector4(point.x, point.y, point.z, 1);
                if (p.w < lens.nearClipPlane) continue;
                var at = new Vector2(p.x, p.y) / p.w * 0.5f + new Vector2(0.5f, 0.5f);
                min = Vector2.Min(min, at);
                max = Vector2.Max(max, at);
            }
            return Rect.MinMaxRect(min.x, min.y, max.x, max.y);
        }

        public static void Forget() => rows.Clear();
    }
}
