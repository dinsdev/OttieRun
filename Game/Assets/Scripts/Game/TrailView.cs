using System;
using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Moves 16 m pieces toward the camera so Ottie stays near the origin, and reuses each one
    /// once it is behind.
    /// </summary>
    public sealed class TrailView : MonoBehaviour
    {
        public const double Section = 16;
        // Enough to fill the look back at Luna before the start.
        const double Behind = 64;

        [SerializeField] TrailSection glade, roots;

        readonly Dictionary<Scenery, Stack<TrailSection>> spare = new Dictionary<Scenery, Stack<TrailSection>>();
        readonly Queue<(int index, TrailSection view)> active = new Queue<(int index, TrailSection view)>();
        SceneryPlan plan;
        int next;

        public IReadOnlyCollection<(int index, TrailSection view)> Active => active;

        public void Begin(SceneryPlan plan)
        {
            if (this.plan == null)
                foreach (var placed in GetComponentsInChildren<TrailSection>(true)) Store(placed);
            this.plan = plan;
            while (active.Count > 0) Store(active.Dequeue().view);
            next = (int)Math.Floor(-Behind / Section);
        }

        public void Show(double distance)
        {
            while (active.Count > 0 && (active.Peek().index + 1) * Section < distance - Behind)
                Store(active.Dequeue().view);
            for (; next * Section < distance + HazardField.Ahead; next++)
                active.Enqueue((next, Take(plan[next])));
            foreach (var (index, view) in active)
                view.transform.localPosition = new Vector3(0, 0, (float)(index * Section - distance));
        }

        TrailSection Take(Scenery kind)
        {
            var view = spare.TryGetValue(kind, out var stack) && stack.Count > 0
                ? stack.Pop() : Instantiate(kind == Scenery.Roots ? roots : glade, transform);
            view.gameObject.SetActive(true);
            return view;
        }

        void Store(TrailSection view)
        {
            view.gameObject.SetActive(false);
            if (!spare.TryGetValue(view.Kind, out var stack)) spare[view.Kind] = stack = new Stack<TrailSection>();
            stack.Push(view);
        }
    }
}
