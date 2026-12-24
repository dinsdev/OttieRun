using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>Places the hazards near Ottie, reuses them, and clears his view of anything he passed.</summary>
    public sealed class HazardField : MonoBehaviour
    {
        [SerializeField] HazardView trunk, log, branch, boulder;

        public const float Ahead = (float)Course.SeenAhead;     // Past the haze
        public const float Behind = (float)Course.SeenBehind;   // Past the camera
        const float HalfOttie = 0.46f;      // Half his width with fur and tail
        const float RollOut = 1.2f;         // Seconds a boulder takes to come to rest after the tag

        static readonly Hazard[] Kinds = { Hazard.Trunk, Hazard.Log, Hazard.Branch, Hazard.Boulder };

        readonly Dictionary<Hazard, Stack<HazardView>> spare = new Dictionary<Hazard, Stack<HazardView>>();
        readonly List<(int row, float z, HazardView view)> active = new List<(int row, float z, HazardView view)>();
        RunSettings settings;
        Course course;
        int nextRow;

        public IReadOnlyList<(int row, float z, HazardView view)> Active => active;

        /// <summary>One more than 12,000 trails ever showed of a kind at once, so a run does not have to make any.</summary>
        public static int Enough(Hazard kind) => kind switch
        {
            Hazard.Log => 21, Hazard.Branch => 16, Hazard.Boulder => 7, _ => 15,
        };

        public void Begin(RunSettings settings, Course course)
        {
            if (spare.Count == 0)
                foreach (var kind in Kinds)
                    for (var i = 0; i < Enough(kind); i++) Store(Make(kind));
            this.settings = settings;
            this.course = course;
            nextRow = 0;
            foreach (var (_, _, view) in active) Store(view);
            active.Clear();
        }

        /// <summary>Draw them for a moment of the run. The clock and the distance both come from RunSim.</summary>
        public void Show(double clock, double distance, float ottieX, float targetX, float cameraX, float seconds)
        {
            while (course[nextRow].Distance < distance + Ahead)
            {
                for (var lane = -1; lane <= 1; lane++)
                    if (course[nextRow][lane] != Hazard.None)
                        active.Add((nextRow, 0, Take(course[nextRow][lane], lane)));
                nextRow++;
            }
            for (var i = active.Count - 1; i >= 0; i--)
            {
                var (row, _, view) = active[i];
                var z = Place(row, view, clock, distance);
                if (z < -Behind)
                {
                    Store(view);
                    active.RemoveAt(i);
                    continue;
                }
                active[i] = (row, z, view);
                view.Show(z + settings.CameraBack);
                // Start early when Ottie is about to step behind something.
                var hides = Hides(view, z, ottieX, cameraX)
                    || Hides(view, z, targetX, targetX * settings.SideFollow);
                // Wholly behind him it can no longer stop him, and even faint leaves would lie over his coat.
                // A log only hides him for a moment, so it stays faint.
                var size = settings.Move.Size(view.Kind);
                var past = view.Kind != Hazard.Log
                    && z + (float)(size.Depth + settings.Move.BodyDepth) / 2 < 0;
                // A boulder that rolled into him stays gone when he steps aside, or it would come back in Luna's way.
                hides |= view.Kind == Hazard.Boulder && past && view.Alpha <= 0;
                view.Fade(Mathf.MoveTowards(view.Alpha, !hides ? 1 : past ? 0 : settings.FadedAlpha,
                    seconds / settings.FadeTime));
                if (view.Kind == Hazard.Boulder) view.Dust(course.Roll * clock, 1, z + settings.CameraBack);
            }
        }

        /// <summary>Put one where it is at this moment. Gives the meters from Ottie to its middle.</summary>
        float Place(int row, HazardView view, double clock, double distance)
        {
            var at = course.Place(course[row], view.Lane, clock);
            var z = (float)(at - distance);
            view.transform.localPosition = new Vector3(view.Lane * (float)settings.Move.LaneWidth, 0, z);
            if (view.Kind != Hazard.Boulder) return z;
            // Its row is still a long way off when it comes into view, or the other way around.
            view.gameObject.SetActive(z <= Ahead);
            view.Roll(course[row].Distance - at, (float)settings.Move.Boulder.Height / 2, (row * 137 + view.Lane * 97) % 360);
            return z;
        }

        /// <summary>
        /// After the second hit. Whatever he runs into or past while braking clears away, so
        /// nothing stands in front of the tag. The rows ahead stay solid. The clock has stopped, so boulders
        /// roll out from where they were.
        /// </summary>
        public void ShowTag(double clock, double distance, float sinceHit, float seconds)
        {
            var slowing = Mathf.Min(sinceHit, RollOut);
            clock += slowing - slowing * slowing / (2 * RollOut);
            for (var i = 0; i < active.Count; i++)
            {
                var (row, _, view) = active[i];
                var z = Place(row, view, clock, distance);
                active[i] = (row, z, view);
                var reached = z - (float)settings.Move.Size(view.Kind).Depth / 2 < 0.4f;
                view.Fade(Mathf.MoveTowards(view.Alpha, reached ? 0 : 1, seconds / settings.FadeTime));
                if (view.Kind == Hazard.Boulder) view.Dust(course.Roll * clock, 1 - slowing / RollOut, z + settings.CameraBack);
            }
        }

        /// <summary>Whether a hazard stands on the line from the camera to any part of Ottie.</summary>
        public bool Hides(HazardView view, float z, float ottieX, float cameraX)
        {
            var size = settings.Move.Size(view.Kind);
            var near = z - (float)size.Depth / 2;
            if (near >= 0 || z + size.Depth / 2 < -settings.CameraBack) return false;
            // 0 at Ottie and 1 at the camera, at the hazard's far and near faces.
            var from = Mathf.Clamp01(-(z + (float)size.Depth / 2) / settings.CameraBack);
            var to = Mathf.Clamp01(-near / settings.CameraBack);
            if (settings.CameraHeight * from > size.Height) return false;
            var x = view.Lane * (float)settings.Move.LaneWidth;
            var half = (float)size.Width / 2 + HalfOttie * (1 - from);
            float a = Mathf.Lerp(ottieX, cameraX, from) - x, b = Mathf.Lerp(ottieX, cameraX, to) - x;
            return Mathf.Min(a, b) < half && Mathf.Max(a, b) > -half;
        }

        HazardView Take(Hazard kind, int lane)
        {
            var view = spare[kind].Count > 0 ? spare[kind].Pop() : Make(kind);
            view.Lane = lane;
            view.Fade(1);
            view.gameObject.SetActive(true);
            return view;
        }

        HazardView Make(Hazard kind)
        {
            var view = Instantiate(kind switch
            {
                Hazard.Trunk => trunk, Hazard.Log => log, Hazard.Branch => branch, _ => boulder,
            }, transform);
            view.Kind = kind;
            return view;
        }

        void Store(HazardView view)
        {
            view.gameObject.SetActive(false);
            if (!spare.TryGetValue(view.Kind, out var stack)) spare[view.Kind] = stack = new Stack<HazardView>();
            stack.Push(view);
        }
    }
}
