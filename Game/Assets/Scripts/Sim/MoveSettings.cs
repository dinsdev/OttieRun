using System;

namespace OttieRun
{
    /// <summary>Starting values from PLAN.md. The speed is in Challenge. All lengths are meters and all times seconds.</summary>
    [Serializable]
    public class MoveSettings
    {
        public double LaneWidth = 2;

        // One lane takes about CrossTime, including a ramp up and down.
        public double CrossTime = 0.20;
        public double CrossRamp = 0.05;

        // Measured in Blender: Ottie's lowest point clears the 42 cm log by 26.6 cm.
        public double JumpTime = 0.72;
        public double JumpHeight = 0.69;

        public double SlideTime = 0.72;
        public double SlideDrop = 0.06;
        public double SlideRise = 0.12;

        // Luna stays close this long after a hit. A second hit inside it ends the run.
        public double ChaseTime = 6;

        // The solid body is smaller than the fur. Paws, tail and frames never count.
        public double BodyWidth = 0.50;
        public double BodyDepth = 0.36;
        public double StandHeight = 1.10;
        public double SlideHeight = 0.90;

        public HazardSize Trunk = new HazardSize
        {
            Width = 1.70, Depth = 1.60, Height = 2.60,
            SolidWidth = 1.30, SolidDepth = 1.10, SolidBottom = 0, SolidTop = 2.60,
        };
        public HazardSize Log = new HazardSize
        {
            Width = 1.80, Depth = 0.42, Height = 0.42,
            SolidWidth = 1.60, SolidDepth = 0.34, SolidBottom = 0, SolidTop = 0.40,
        };
        // Only the leafy bough is solid. The stems at each side never count as a hit.
        public HazardSize Branch = new HazardSize
        {
            Width = 2.00, Depth = 1.03, Height = 2.30,
            SolidWidth = 1.70, SolidDepth = 0.70, SolidBottom = 1.00, SolidTop = 2.30,
        };

        // Too tall to jump at any moment. The solid is a box, so its corners are cut off for fairness.
        public HazardSize Boulder = new HazardSize
        {
            Width = 1.60, Depth = 1.60, Height = 1.60,
            SolidWidth = 1.20, SolidDepth = 1.10, SolidBottom = 0, SolidTop = 1.50,
        };

        public BigLogSize BigLog = new BigLogSize();

        public PickupSize Pickup = new PickupSize();

        /// <summary>The box of an obstacle that stands in one place. A big log has none. See BigLogSize.</summary>
        public HazardSize Size(Hazard kind) => kind switch
        {
            Hazard.Trunk => Trunk,
            Hazard.Log => Log,
            Hazard.Branch => Branch,
            Hazard.Boulder => Boulder,
            _ => null,
        };
    }

    /// <summary>
    /// A log he can run on. How long one is depends on the trail. These are proposals from the Phase 8
    /// review, for Din to settle.
    /// </summary>
    [Serializable]
    public class BigLogSize
    {
        public double Width = 1.70, Height = 1.00;
        /// <summary>Meters along the trail that the ramp takes. It is straight, with a curve this long at both ends.</summary>
        public double Ramp = 3, Curve = 0.6;
        /// <summary>The solid sides, and how much of the top holds him up.</summary>
        public double SolidWidth = 1.50, TopWidth = 1.50;
        /// <summary>He gets onto anything this much higher than his feet without a swipe, and a little more while he falls.</summary>
        public double Step = 0.20, StepFalling = 0.30;
        /// <summary>Seconds it takes to scramble up the blunt end, and how long before he reaches it he starts.</summary>
        public double ClimbTime = 0.20, ClimbEarly = 0.10;
        /// <summary>A hit on a log and one on a row beside it count once when they are this many seconds apart or less.</summary>
        public double OneMistake = 0.75;
        /// <summary>
        /// A swipe while he falls off works at once. That move, and a jump that ends lower than it began, is over at
        /// most this many seconds later than the same swipe on the trail. He comes down faster for it, so leaving a
        /// log never costs him the time for the next row. The exception is a second side step toward another log
        /// before he lands. He keeps his height for that one, and then the move can take up to 0.45 seconds longer.
        /// </summary>
        public double Late = 0.10;

        /// <summary>Height of the top, this many meters past the near end of a log that starts with a ramp.</summary>
        public double Rise(double along)
        {
            if (along <= 0) return 0;
            if (along >= Ramp) return Height;
            var slope = Height / (Ramp - Curve);
            if (along < Curve) return slope * along * along / (2 * Curve);
            if (along <= Ramp - Curve) return slope * (along - Curve / 2);
            var left = Ramp - along;
            return Height - slope * left * left / (2 * Curve);
        }
    }

    /// <summary>Everything that floats to be picked up. Proposals from the powerup pictures, for Din to settle.</summary>
    [Serializable]
    public class PickupSize
    {
        /// <summary>How tall a strawberry and a powerup are.</summary>
        public double Berry = 0.35, Jar = 0.65;
        /// <summary>From his feet to the middle of a berry while he runs, and while he is down in a slide.</summary>
        public double Middle = 0.65, LowMiddle = 0.45;
        /// <summary>He gets whatever comes this close to his body. More forgives more.</summary>
        public double Reach = 0.15;
        /// <summary>Seconds a firefly takes to bring a berry.</summary>
        public double Flight = 0.45;
    }

    /// <summary>The size a player sees, and the simpler solid used for collisions.</summary>
    [Serializable]
    public class HazardSize
    {
        public double Width, Depth, Height;
        public double SolidWidth, SolidDepth, SolidBottom, SolidTop;
    }
}
