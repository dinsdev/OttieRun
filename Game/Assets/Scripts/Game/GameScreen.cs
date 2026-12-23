using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>The few words and buttons over the run. It shows the game's state and never decides it.</summary>
    [RequireComponent(typeof(UIDocument))]
    public sealed class GameScreen : MonoBehaviour
    {
        VisualElement hud, card, sheet;
        VisualElement[] safe;
        Label distance, small, large, note;
        Button primary;
        Rect area;
        int shown = -1;
        bool anywhere;

        /// <summary>The one large action on whichever screen is up.</summary>
        public event Action Primary;
        public event Action Pause;

        public UIDocument Document { get; private set; }

        void OnEnable()
        {
            Document = GetComponent<UIDocument>();
            var root = Document.rootVisualElement;
            root.pickingMode = PickingMode.Ignore;
            hud = root.Q("hud");
            card = root.Q("card");
            sheet = root.Q("sheet");
            safe = new[] { root.Q("hudSafe"), root.Q("cardSafe") };
            distance = root.Q<Label>("distance");
            small = root.Q<Label>("small");
            large = root.Q<Label>("large");
            note = root.Q<Label>("note");
            primary = root.Q<Button>("primary");
            primary.clicked += () => Primary?.Invoke();
            // Before the first run a tap anywhere will do.
            card.RegisterCallback<PointerUpEvent>(_ => { if (anywhere) Primary?.Invoke(); });
            root.Q<Button>("pause").clicked += () => Pause?.Invoke();
            area = default;
        }

        public void ShowReady(int best)
        {
            Card("", "Ottie Run", best > 0 ? $"Best {best} m" : "", "Tap to run");
            large.AddToClassList("name");
            anywhere = true;
        }

        public void ShowPaused(int meters) => Card("Paused", $"{meters} m", "Ottie will wait.", "Keep running");

        public void ShowCaught(int meters, int best, bool isBest) =>
            Card("Tag! Luna got you.", $"{meters} m", isBest ? "Your best yet" : $"Best {best} m", "Run again");

        public void ShowRun() => Only(hud);

        public void ShowNothing() => Only(null);

        public void ShowMeters(int meters)
        {
            if (meters == shown) return;
            shown = meters;
            distance.text = $"{meters} m";
        }

        void Card(string above, string main, string below, string action)
        {
            Only(card);
            small.text = above;
            large.text = main;
            note.text = below;
            primary.text = action;
            small.EnableInClassList("hidden", above == "");
            note.EnableInClassList("hidden", below == "");
            large.RemoveFromClassList("name");
        }

        void Only(VisualElement layer)
        {
            anywhere = false;
            hud.EnableInClassList("hidden", layer != hud);
            card.EnableInClassList("hidden", layer != card);
        }

        void Update()
        {
            if (Screen.safeArea == area || card.panel == null) return;
            area = Screen.safeArea;
            var top = RuntimePanelUtils.ScreenToPanel(card.panel, new Vector2(0, Screen.height - area.yMax)).y;
            var bottom = RuntimePanelUtils.ScreenToPanel(card.panel, new Vector2(0, area.yMin)).y;
            foreach (var each in safe)
            {
                each.style.marginTop = top;
                each.style.marginBottom = bottom;
            }
            sheet.style.paddingTop = top + 8;
        }
    }
}
