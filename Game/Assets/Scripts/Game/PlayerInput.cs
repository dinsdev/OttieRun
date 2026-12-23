using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.EnhancedTouch;

namespace OttieRun
{
    /// <summary>
    /// Collects finger positions and arrow keys with the time each one happened. Every
    /// touch update is kept, so a flick that starts and ends inside one frame still counts.
    /// </summary>
    public sealed class PlayerInput : IDisposable
    {
        readonly List<(double time, TouchSample? touch, Swipe key)> events =
            new List<(double time, TouchSample? touch, Swipe key)>();
        readonly InputActionMap keys = new InputActionMap("Run");
        readonly bool merging;

        public PlayerInput()
        {
            merging = InputSystem.settings.disableRedundantEventsMerging;
            InputSystem.settings.disableRedundantEventsMerging = true;
            EnhancedTouchSupport.Enable();
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerDown += Down;
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerMove += Move;
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerUp += Up;
            Bind(Swipe.Left, "<Keyboard>/leftArrow");
            Bind(Swipe.Right, "<Keyboard>/rightArrow");
            Bind(Swipe.Up, "<Keyboard>/upArrow");
            Bind(Swipe.Down, "<Keyboard>/downArrow");
            keys.Enable();
        }

        public void Dispose()
        {
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerDown -= Down;
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerMove -= Move;
            UnityEngine.InputSystem.EnhancedTouch.Touch.onFingerUp -= Up;
            EnhancedTouchSupport.Disable();
            keys.Dispose();
            InputSystem.settings.disableRedundantEventsMerging = merging;
        }

        /// <summary>Hand over what arrived since the last frame, on the run's own clock.</summary>
        public void Send(RunSession session, double frameStart, double frameTime)
        {
            var now = session.Time + frameTime;
            foreach (var (time, touch, key) in events)
            {
                var at = Math.Max(session.Time, Math.Min(now, now - (frameStart - time)));
                if (touch is TouchSample t) session.Add(new TouchSample(at, t.Kind, t.Finger, t.X, t.Y));
                else session.Add(key, at);
            }
            events.Clear();
        }

        public void Clear() => events.Clear();

        void Bind(Swipe swipe, string path)
        {
            var action = keys.AddAction(swipe.ToString(), InputActionType.Button, path);
            action.performed += c => events.Add((c.time, null, swipe));
        }

        void Down(Finger finger) => Note(finger, TouchKind.Down);
        void Move(Finger finger) => Note(finger, TouchKind.Move);

        void Up(Finger finger) => Note(finger,
            finger.lastTouch.phase == UnityEngine.InputSystem.TouchPhase.Canceled
                ? TouchKind.Cancel : TouchKind.Up);

        void Note(Finger finger, TouchKind kind)
        {
            var touch = finger.lastTouch;
            var at = touch.screenPosition / Screen.width;
            events.Add((touch.time,
                new TouchSample(touch.time, kind, finger.index, at.x, at.y), default));
        }
    }
}
