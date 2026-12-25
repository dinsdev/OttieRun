using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// The trail sign on the bank behind Ottie before the first run, and the leaf shade that keeps
    /// the white tap line readable. Both belong to the trail and leave with it.
    ///
    /// The approved picture is laid onto a board beside the trail from where the opening camera
    /// waits, like chalk art on a pavement. So it looks exactly as painted at rest, and turns like
    /// the long board it is when the camera swings away. Every place below is therefore a point on
    /// a 402 by 874 iPhone, from its top left.
    /// </summary>
    public sealed class OpeningSign : MonoBehaviour
    {
        [SerializeField] RunSettings settings;
        [SerializeField] Letters letters;
        [SerializeField] MeshFilter sign, shadow, arrow, words, plants;

        // The pictures, with their soft edges.
        static readonly Rect Board = new Rect(34.6f, 63.2f, 360, 335.45f), Plank = new Rect(240.6f, 268.6f, 152.73f, 56.36f);
        // Each post's edges, and how far below the picture it carries on.
        static readonly Rect LeftPost = new Rect(66.1f, 0, 46.1f, 84), RightPost = new Rect(301.4f, 0, 46.8f, 122);
        // Where the posts stand on the bank, in meters across and along the trail.
        static readonly Vector2 LeftFoot = new Vector2(-3.35f, -11.2f), RightFoot = new Vector2(-3.25f, -4.4f);
        // The middle of the plank's bare wood, its tilt in degrees and how far it stands off the post.
        static readonly Vector2 Carved = new Vector2(312, 296.9f);
        const float Tilt = -3.9f, Off = 0.12f, Lean = 0.1f;
        // The posts lose the light on their way down into the leaves.
        const float Dusk = 250, Night = 450;
        static readonly Color Dim = new Color(0.30f, 0.32f, 0.24f);
        // Leaf colors as the grove stores them. Zero in alpha keeps a leaf at any distance.
        static readonly Color Lit = new Color(0.225f, 0.295f, 0.09f, 0), Green = new Color(0.155f, 0.23f, 0.075f, 0),
            Deep = new Color(0.085f, 0.135f, 0.06f, 0);
        // Meters run once even the shade is behind the camera.
        const double Passed = 14;
        // Meters it goes down into the leaves to make room for the settings, and the seconds that takes.
        const float Down = 5.5f, SinkTime = 0.28f;

        /// <summary>What the grove's leaf shader reads. How far the breeze moves a point is in place.w.</summary>
        struct Tip
        {
            public Vector4 Place;
            public Color Light;
            public Vector4 Arm;
        }

        readonly List<Letters.Placed> placed = new List<Letters.Placed>();
        readonly List<Vector3> points = new List<Vector3>(), chart = new List<Vector3>();
        readonly List<Color> light = new List<Color>();
        readonly List<Tip> tips = new List<Tip>();
        readonly List<int> faces = new List<int>();
        Vector3 eye, ahead, across, down, face;
        float sunk;

        /// <param name="best">The arrow stays away until there is one.</param>
        public void Begin(bool shown, int best)
        {
            gameObject.SetActive(shown);
            if (!shown) return;
            sunk = 0;
            Lower();
            Look();
            Fill(sign, Boards);
            Fill(plants, Grow);
            foreach (var part in new[] { shadow, arrow, words }) part.gameObject.SetActive(best > 0);
            if (best > 0)
            {
                Fill(shadow, Shade);
                Fill(arrow, () => Picture(Plank, Plank, Off, _ => Color.white));
                Fill(words, () => Carve($"Best {best} m", best < 1000 ? 22 : best < 10000 ? 21 : 19));
            }
            Place(0);
        }

        /// <summary>Slide back with the trail, and go for good once it is behind the camera.</summary>
        public void Place(double distance)
        {
            if (!gameObject.activeSelf) return;
            transform.localPosition = new Vector3(0, 0, -(float)distance);
            if (distance > Passed) gameObject.SetActive(false);
        }

        /// <summary>
        /// Down into the leaves while the settings are up, and back again. The shade under the tap line stays.
        /// </summary>
        public void Sink(bool away, float seconds)
        {
            var goal = away ? 1 : 0;
            if (sunk == goal) return;
            sunk = Calm.Motion ? goal : Mathf.MoveTowards(sunk, goal, seconds / SinkTime);
            Lower();
        }

        void Lower()
        {
            var at = new Vector3(0, -Down * sunk * sunk, 0);
            foreach (var part in new[] { sign, shadow, arrow, words, plants })
            {
                part.transform.localPosition = at;
                part.GetComponent<Renderer>().enabled = sunk < 1;
            }
        }

        void OnDestroy()
        {
            foreach (var part in new[] { sign, shadow, arrow, words, plants }) Destroy(part.sharedMesh);
        }

        /// <summary>The view that ChaseCamera waits in before the first run.</summary>
        void Look()
        {
            var turn = settings.CloseUpAngle * Mathf.Deg2Rad;
            eye = new Vector3(Mathf.Sin(turn) * settings.CloseUpDistance, settings.CloseUpHeight,
                Mathf.Cos(turn) * settings.CloseUpDistance);
            var view = Quaternion.Euler(settings.CloseUpPitch, settings.CloseUpAngle - 180, 0);
            var point = Mathf.Tan(settings.CloseUpFieldOfView * Mathf.Deg2Rad / 2) / 437;
            (ahead, across, down) = (view * Vector3.forward, view * Vector3.right * point, view * Vector3.down * point);
            var along = RightFoot - LeftFoot;
            // It leans over the trail a little, out of the bushes, or stray leaves would cut through it.
            face = new Vector3(along.y, -Lean * along.magnitude, -along.x).normalized;
        }

        /// <summary>Follow the ray through a point of the screen to the board, or to this far in front of it.</summary>
        Vector3 Reach(Vector2 screen, float off, out float depth)
        {
            var ray = ahead + (screen.x - 201) * across + (screen.y - 437) * down;
            var foot = new Vector3(LeftFoot.x, 0, LeftFoot.y) + face * off;
            depth = Vector3.Dot(foot - eye, face) / Vector3.Dot(ray, face);
            return eye + ray * depth;
        }

        void Fill(MeshFilter part, Action draw)
        {
            points.Clear();
            chart.Clear();
            light.Clear();
            tips.Clear();
            faces.Clear();
            draw();
            var mesh = part.sharedMesh;
            if (mesh == null) part.sharedMesh = mesh = new Mesh { name = part.name };
            mesh.Clear();
            if (tips.Count == 0)
            {
                mesh.SetVertices(points);
                mesh.SetUVs(0, chart);
                mesh.SetColors(light);
            }
            else
            {
                mesh.SetVertexBufferParams(tips.Count, new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 4),
                    new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4),
                    new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4));
                mesh.SetVertexBufferData(tips, 0, 0, tips.Count);
            }
            mesh.SetTriangles(faces, 0);
            mesh.RecalculateBounds();
        }

        void Boards()
        {
            Color Fade(float y) => Color.Lerp(Color.white, Dim, Mathf.InverseLerp(Dusk, Night, y));
            Picture(Board, new Rect(Board.x, Board.y, Board.width, Dusk - Board.y), 0, Fade);
            Picture(Board, new Rect(Board.x, Dusk, Board.width, Board.yMax - Dusk), 0, Fade);
            // The picture ends above the leaves. Its last stretch of bark, turned over, reaches the ground.
            foreach (var post in new[] { LeftPost, RightPost })
                Picture(Board, new Rect(post.x, Board.yMax, post.width, post.height), 0, Fade);
        }

        /// <summary>What the arrow keeps the sun off, on the post behind it. Faint copies make a soft edge.</summary>
        void Shade()
        {
            foreach (var fall in new[] { 1.5f, 3.5f, 5.5f, 7.5f, 9.5f, 11.5f })
            {
                var cast = new Rect(Plank.x + fall * 0.4f, Plank.y + fall, Plank.width, Plank.height);
                var post = new Rect(RightPost.x + 1.3f, cast.y, RightPost.width - 3.6f, cast.height);
                Picture(cast, post, 0, _ => new Color(0, 0, 0, 0.13f));
            }
        }

        /// <summary>The part of a picture inside a box. Below its end the picture runs back up.</summary>
        void Picture(Rect whole, Rect box, float off, Func<float, Color> shade)
        {
            Corner(box.xMin, box.yMin);
            Corner(box.xMax, box.yMin);
            Corner(box.xMax, box.yMax);
            Corner(box.xMin, box.yMax);
            Face();
            void Corner(float x, float y) => Add(new Vector2(x, y),
                new Vector2((x - whole.x) / whole.width, Mathf.Abs(1 - (y - whole.y) / whole.height)), off, shade(y));
        }

        void Carve(string line, float size)
        {
            var style = letters.Find("small");
            var wide = letters.Lay(line, style, size, false, placed);
            var turn = Quaternion.Euler(0, 0, Tilt);
            foreach (var letter in placed)
            {
                Corner(letter.Area.xMin, letter.Area.yMin, letter.Chart.xMin, letter.Chart.yMax);
                Corner(letter.Area.xMax, letter.Area.yMin, letter.Chart.xMax, letter.Chart.yMax);
                Corner(letter.Area.xMax, letter.Area.yMax, letter.Chart.xMax, letter.Chart.yMin);
                Corner(letter.Area.xMin, letter.Area.yMax, letter.Chart.xMin, letter.Chart.yMin);
                Face();
            }
            void Corner(float x, float y, float u, float v) => Add(Carved + (Vector2)(turn
                * new Vector3(x - wide / 2, y + style.cap * size / style.size / 2, 0)), new Vector2(u, v), Off, Color.white);
        }

        /// <summary>The place in the picture is kept times the depth, so it stays straight on a board that leads away.</summary>
        void Add(Vector2 screen, Vector2 uv, float off, Color shade)
        {
            points.Add(Reach(screen, off, out var depth));
            chart.Add(new Vector3(uv.x * depth, uv.y * depth, depth));
            light.Add(shade);
        }

        void Face()
        {
            var a = points.Count - 4;
            foreach (var i in new[] { 0, 1, 2, 0, 2, 3 }) faces.Add(a + i);
        }

        /// <summary>Grass and a leafy sprig at each foot, so the posts grow out of the bank.</summary>
        void Grow()
        {
            var dice = new System.Random(3);
            Tuft(new Vector2(60, 440), new Vector2(119, 455), 1);
            Tuft(new Vector2(293, 462), new Vector2(356, 474), 1.5f);
            Sprig(new Vector2(105, 447), new Vector2(116, 372), 1);
            Sprig(new Vector2(66, 440), new Vector2(60, 398), 0.85f);
            Sprig(new Vector2(343, 470), new Vector2(331, 371), 1.25f);
            Sprig(new Vector2(304, 462), new Vector2(296, 410), 1);

            float Roll(float low, float high) => Mathf.Lerp(low, high, (float)dice.NextDouble());

            void Tuft(Vector2 from, Vector2 to, float size)
            {
                for (var i = 0; i < 46; i++)
                {
                    var root = Vector2.Lerp(from, to, Roll(0, 1)) + new Vector2(0, Roll(-4, 5) * size);
                    var tip = root + new Vector2(Roll(-9, 9), -Roll(10, 27)) * size;
                    var (wide, off) = (new Vector2(Roll(1.3f, 2.2f) * size, 0), Roll(0.05f, 0.3f));
                    Triangle(off, (root - wide, Deep, 0), (root + wide, Deep, 0), (tip, Color.Lerp(Deep, Lit, Roll(0.3f, 0.85f)), 0.1f));
                }
            }

            void Sprig(Vector2 root, Vector2 top, float size)
            {
                Vector2 Along(float t) => Vector2.Lerp(root, top, t) + new Vector2(Mathf.Sin(t * 5) * 3 * size, 0);
                const int leaves = 6;
                for (var i = 0; i < leaves; i++)
                {
                    float t = (i + 1f) / leaves, side = i % 2 == 0 ? 1 : -1;
                    Vector2 low = Along(i / (float)leaves), at = Along(t), thin = new Vector2(0.7f * size, 0);
                    Triangle(0.2f, (low - thin, Deep, 0), (low + thin, Green, 0), (at, Green, 0));
                    var turn = i == leaves - 1 ? Roll(-0.4f, 0.4f) : side * Roll(1.1f, 2f);
                    var way = new Vector2(Mathf.Sin(turn), -Mathf.Cos(turn) * 0.8f) * size * Mathf.Lerp(18, 11, t) * Roll(0.8f, 1.2f);
                    var over = new Vector2(-way.y, way.x);
                    // Folded along the middle, with the half toward the sun brighter.
                    if (over.x > 0) over = -over;
                    Half(at, way, over, 0.2f + i * 0.02f, Green, Lit);
                    Half(at, way, -over, 0.2f + i * 0.02f, Deep, Green);
                }
            }

            // Round near the stalk and pointed at the end.
            void Half(Vector2 at, Vector2 way, Vector2 over, float off, Color low, Color high)
            {
                var last = (at + way * 0.06f + over * 0.16f, low, 0.02f);
                foreach (var (along, wide) in new[] { (0.24f, 0.33f), (0.48f, 0.34f), (0.74f, 0.2f), (1f, 0f) })
                {
                    var next = (at + way * along + over * wide, Color.Lerp(low, high, 0.4f + along * 0.6f), 0.1f * along);
                    Triangle(off, (at, low, 0), last, next);
                    last = next;
                }
            }

            void Triangle(float off, params (Vector2 at, Color light, float sway)[] corners)
            {
                foreach (var (at, color, sway) in corners)
                {
                    Vector4 place = Reach(at, off, out _);
                    place.w = sway;
                    faces.Add(tips.Count);
                    tips.Add(new Tip { Place = place, Light = color });
                }
            }
        }
    }
}
