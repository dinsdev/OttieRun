using UnityEngine;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// A sign that hangs from the top of the screen. It drops into place, swings once and is pulled
    /// back up. With Reduce Motion on it is simply there or gone.
    /// </summary>
    sealed class Hung
    {
        // Settles in a third of a second with one small bounce.
        const float Pull = 260, Drag = 21, TiltPull = 170, TiltDrag = 9;
        const float LeaveTime = 0.16f;

        readonly VisualElement sign;
        readonly float above;
        float y, speed, tilt, tiltSpeed, left, wait;
        bool shown;

        /// <summary>The angle it comes to rest at, in degrees.</summary>
        public float Rest { get; set; }

        /// <param name="above">How far up it has to go to be out of sight, in points.</param>
        public Hung(VisualElement sign, float above)
        {
            (this.sign, this.above) = (sign, above);
            sign.usageHints = UsageHints.DynamicTransform;
            Hide();
        }

        /// <param name="after">Seconds to stay away first.</param>
        public void Drop(float after = 0)
        {
            if (shown) return;
            (shown, wait) = (true, after);
            if (wait <= 0) Appear();
        }

        void Appear()
        {
            sign.RemoveFromClassList("hidden");
            (y, speed, tilt, tiltSpeed) = Calm.Motion ? (0f, 0f, Rest, 0f) : (-above, 0f, Rest - 4, 0f);
            Place();
        }

        public void Lift()
        {
            if (!shown) return;
            (shown, left) = (false, 0);
            if (Calm.Motion || wait > 0) Hide();
        }

        public void Hide()
        {
            (shown, left, wait) = (false, LeaveTime, 0);
            sign.AddToClassList("hidden");
        }

        /// <summary>A knock, in degrees a second.</summary>
        public void Knock(float turn) { if (!Calm.Motion) tiltSpeed += turn; }

        public void Move(float seconds)
        {
            if (!shown)
            {
                if (left >= LeaveTime) return;
                left += seconds;
                if (left >= LeaveTime) { Hide(); return; }
                var part = left / LeaveTime;
                y = -above * part * part;
                Place();
                return;
            }
            if (wait > 0)
            {
                wait -= seconds;
                if (wait > 0) return;
                Appear();
            }
            if (Calm.Motion) (y, speed, tilt, tiltSpeed) = (0, 0, Rest, 0);
            // Small steps, so a slow frame cannot throw it off.
            for (var steps = Mathf.CeilToInt(seconds * 240); steps > 0; steps--)
            {
                const float step = 1 / 240f;
                speed += (-Pull * y - Drag * speed) * step;
                y += speed * step;
                tiltSpeed += (TiltPull * (Rest - tilt) - TiltDrag * tiltSpeed) * step;
                tilt += tiltSpeed * step;
            }
            Place();
        }

        void Place()
        {
            sign.style.translate = new Translate(0, y);
            sign.style.rotate = new Rotate(tilt);
        }
    }
}
