using System;
using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Every letter that is cut into wood, drawn once by build_ui_letters.py. Words are made by
    /// laying the pictures side by side, on the screen and on the sign in the grove.
    /// </summary>
    public sealed class Letters : ScriptableObject
    {
        [Serializable]
        public sealed class Glyph
        {
            public string letter;
            [Tooltip("Pixels in the picture, from its top left.")]
            public float x, y, w, h;
            [Tooltip("Points from the pen to the left edge, and from the baseline up to the top edge.")]
            public float left, top, advance;
        }

        [Serializable]
        public sealed class Kern { public string pair; public float by; }

        /// <summary>One depth of cut. Small letters need a different one, so each size range has its own.</summary>
        [Serializable]
        public sealed class Style
        {
            public string name;
            public float size, cap, space, digit;
            public Glyph[] glyphs;
            public Kern[] kerns;
        }

        /// <summary>One letter in points, with zero on the baseline and y pointing down.</summary>
        public readonly struct Placed
        {
            public readonly Rect Area, Chart;
            public Placed(Rect area, Rect chart) => (Area, Chart) = (area, chart);
        }

        public Texture2D picture;
        public float pixels;
        public int width, height;
        public Style[] styles;

        public Style Find(string name) => Array.Find(styles, s => s.name == name)
            ?? throw new ArgumentException($"No engraved letters are called {name}");

        /// <summary>
        /// Lay out one line and return its width. Even digits all take the same room, so a distance
        /// that counts up does not shiver.
        /// </summary>
        public float Lay(string words, Style style, float size, bool even, List<Placed> into)
        {
            into.Clear();
            float pen = 0, scale = size / style.size;
            var last = '\0';
            foreach (var letter in words)
            {
                if (letter == ' ')
                {
                    pen += style.space * scale;
                    last = letter;
                    continue;
                }
                var glyph = Array.Find(style.glyphs, g => g.letter[0] == letter)
                    ?? throw new ArgumentException($"{style.name} has no {letter}");
                var fixedRoom = even && char.IsDigit(letter);
                if (!fixedRoom) pen += Closer(style, last, letter) * scale;
                var room = fixedRoom ? style.digit : glyph.advance;
                var left = pen + (glyph.left + (room - glyph.advance) / 2) * scale;
                into.Add(new Placed(
                    new Rect(left, -glyph.top * scale, glyph.w / pixels * scale, glyph.h / pixels * scale),
                    new Rect(glyph.x / width, 1 - (glyph.y + glyph.h) / height, glyph.w / width, glyph.h / height)));
                pen += room * scale;
                last = letter;
            }
            return pen;
        }

        static float Closer(Style style, char a, char b)
        {
            foreach (var kern in style.kerns)
                if (kern.pair[0] == a && kern.pair[1] == b) return kern.by;
            return 0;
        }
    }
}
