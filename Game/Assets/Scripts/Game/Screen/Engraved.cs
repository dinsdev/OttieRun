using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// A line of letters cut into the wood behind it, in the middle of its box. Unity's own labels
    /// have no inner shadow, so they would look printed on.
    /// </summary>
    [UxmlElement]
    public sealed partial class Engraved : VisualElement
    {
        static readonly List<Letters.Placed> line = new List<Letters.Placed>();
        static readonly ushort[] Corners = { 0, 1, 2, 2, 3, 0 };

        Letters letters;
        string words = "";
        float size = 40;

        [UxmlAttribute] public string Cut { get; set; } = "line";
        [UxmlAttribute] public bool Even { get; set; }
        /// <summary>Begin at the left edge of the box and not in the middle.</summary>
        [UxmlAttribute] public bool Start { get; set; }
        [UxmlAttribute] public string Words { get => words; set => Change(ref words, value); }
        /// <summary>The font size in points.</summary>
        [UxmlAttribute] public float Size { get => size; set => Change(ref size, value); }
        public Letters Letters { set => Change(ref letters, value); }

        public Engraved()
        {
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        /// <summary>How wide these words are at this size.</summary>
        public float Wide => letters.Lay(words, letters.Find(Cut), size, Even, line);

        void Change<T>(ref T field, T value)
        {
            if (EqualityComparer<T>.Default.Equals(field, value)) return;
            field = value;
            MarkDirtyRepaint();
        }

        void Draw(MeshGenerationContext to)
        {
            if (letters == null || string.IsNullOrEmpty(words)) return;
            var style = letters.Find(Cut);
            var wide = letters.Lay(words, style, size, Even, line);
            var box = contentRect;
            var pen = new Vector2(Start ? box.xMin : box.center.x - wide / 2, box.center.y + style.cap * size / style.size / 2);
            var mesh = to.Allocate(line.Count * 4, line.Count * 6, letters.picture);
            for (var i = 0; i < line.Count; i++)
            {
                var (at, chart) = (line[i].Area, line[i].Chart);
                Corner(at.xMin, at.yMax, chart.xMin, chart.yMin);
                Corner(at.xMin, at.yMin, chart.xMin, chart.yMax);
                Corner(at.xMax, at.yMin, chart.xMax, chart.yMax);
                Corner(at.xMax, at.yMax, chart.xMax, chart.yMin);
                foreach (var corner in Corners) mesh.SetNextIndex((ushort)(i * 4 + corner));
            }

            void Corner(float x, float y, float u, float v) => mesh.SetNextVertex(new Vertex
            {
                position = new Vector3(pen.x + x, pen.y + y, Vertex.nearZ),
                tint = Color.white,
                uv = new Vector2(u, v),
            });
        }
    }
}
