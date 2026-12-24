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

        public HazardSize Size(Hazard kind) => kind switch
        {
            Hazard.Trunk => Trunk,
            Hazard.Log => Log,
            Hazard.Branch => Branch,
            Hazard.Boulder => Boulder,
            _ => null,
        };
    }

    /// <summary>The size a player sees, and the simpler solid used for collisions.</summary>
    [Serializable]
    public class HazardSize
    {
        public double Width, Depth, Height;
        public double SolidWidth, SolidDepth, SolidBottom, SolidTop;
    }
}
