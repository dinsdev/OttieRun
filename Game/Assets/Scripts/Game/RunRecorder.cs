using System;
using System.IO;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Writes the latest run to run-log.csv: every touch, the swipe it became, what Ottie
    /// did and what he hit. The touch lines can be replayed as a trace.
    /// </summary>
    public sealed class RunRecorder : IDisposable
    {
        const float FlushEvery = 1;
        readonly RunSession session;
        readonly StreamWriter file;
        int written;
        float flushed;

        public static string FilePath => Path.Combine(Application.persistentDataPath, "run-log.csv");

        public RunRecorder(RunSession session)
        {
            this.session = session;
            file = new StreamWriter(FilePath, false);
            file.WriteLine("# touch,seconds,kind,finger,x,y (screen widths)");
            file.WriteLine("# swipe,tick,direction");
            file.WriteLine("# event,tick,kind,lane,row,hazard (120 ticks per second)");
            session.Used += Note;
        }

        void Note(TouchSample? touch, Swipe? swipe)
        {
            Write();
            if (touch is TouchSample t) file.WriteLine(Trace.Write(t));
            if (swipe is Swipe s) file.WriteLine(FormattableString.Invariant($"swipe,{session.Sim.Tick},{s}"));
        }

        public void Write()
        {
            var events = session.Sim.Events;
            for (; written < events.Count; written++) file.WriteLine($"event,{events[written]}");
            if (Time.unscaledTime - flushed > FlushEvery) Flush();
        }

        public void Flush()
        {
            flushed = Time.unscaledTime;
            file.Flush();
        }

        public void Dispose()
        {
            session.Used -= Note;
            file.Dispose();
        }
    }
}
