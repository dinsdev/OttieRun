using System;
using System.IO;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Writes the latest run to run-log.csv: the trail's seed, every touch, the swipe it
    /// became, what Ottie did, what he hit and what he picked up. The seed and swipes are enough to replay it.
    /// The run before it is kept beside it.
    /// </summary>
    public sealed class RunRecorder : IDisposable
    {
        const float FlushEvery = 1;
        readonly RunSession session;
        readonly StreamWriter file;
        readonly Trail trail;
        int written, picked, sections;
        float flushed;

        public static string FilePath => Path.Combine(Application.persistentDataPath, "run-log.csv");
        static string PreviousPath => Path.Combine(Application.persistentDataPath, "run-log-previous.csv");

        public RunRecorder(RunSession session)
        {
            this.session = session;
            if (File.Exists(FilePath)) File.Copy(FilePath, PreviousPath, true);
            file = new StreamWriter(FilePath, false);
            trail = session.Sim.Course as Trail;
            file.WriteLine("# touch,seconds,kind,finger,x,y (screen widths)");
            file.WriteLine("# swipe,tick,direction");
            file.WriteLine("# event,tick,kind,lane,row,hazard (120 ticks per second)");
            file.WriteLine("# pick,tick,kind,number of the berry or powerup");
            file.WriteLine("# challenge,speed,climbs to (m/s),by (m),row time,row time after the climb (s),rules,boulder speed (m/s),first boulder after (m),clear time before it (s),first big log after (m),clear time before it (s),least length of one (s),leaves the climb at (m),easy until (m),row time (s),first step ends at (m),speed,row time,last step ends at (m),speed,row time,meters ahead,a swipe waits from (s before the end),first powerup after (s),every (s),sooner or later by (s),fireflies stay (s),a slide on his belly takes at least (s),the trail goes by faster in it (times),none lies where it would take longer than (s)");
            file.WriteLine("# section,number,start in meters,first row,pattern");
            if (trail != null) file.WriteLine(Trace.Write(trail));
            session.Used += Note;
        }

        void Note(TouchSample? touch, Swipe? swipe)
        {
            Write();
            if (touch is TouchSample t) file.WriteLine(Trace.Write(t));
            if (swipe is Swipe s) file.WriteLine(Trace.Write(session.Sim.Tick, s));
        }

        public void Write()
        {
            for (; trail != null && sections < trail.Sections.Count; sections++) file.WriteLine(trail.Sections[sections]);
            var events = session.Sim.Events;
            for (; written < events.Count; written++) file.WriteLine($"event,{events[written]}");
            for (; picked < session.Basket?.Events.Count; picked++) file.WriteLine($"pick,{session.Basket.Events[picked]}");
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
