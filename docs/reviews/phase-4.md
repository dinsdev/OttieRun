# Phase 4 | Endless chase

**Approved by Din on 22 December 2026.** The game now runs from the first tap to the tag and back again. The trail never ends, Luna chases, and your best distance is saved. Ottie, Luna and the forest are still simple stand-ins.

[**Watch the 30-second chase**](../../Art/Review/Run/Chase.mp4). Ottie hits a trunk, Luna closes in and he shakes her off. Two more mistakes and she tags him. Then he runs again.

![A hit, Luna close behind, clear of her, close again, the tag and the retry](../../Art/Review/Run/Chase.png)

## Try it

The new build is installed on the iPhone 17 Pro. In Unity, open `Assets/Scenes/Run.unity` and press Play. Use the arrow keys to move, Space for the big button and Escape to pause.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Tap anywhere on the opening screen | The view swings behind Ottie before the first obstacle | One tap starts a run |
| Hit one obstacle, then run clean for 6 seconds | Luna closes in, then falls back | One mistake can be fixed |
| Hit another obstacle while she is close | One tag, your distance and Run again | Two mistakes end the run |
| Tap Run again | A new trail with 24 m of clear ground | Retry is quick and fair |
| Pause, or leave the app and come back | He waits until you tap Keep running | A phone call never costs a run |
| Close the app and open it again | Your best is still there | It has to survive a relaunch |

![Opening, running, paused and tagged on the iPhone 17 Pro simulator](../../Art/Review/Run/Screens.png)

## Finish checks

| Check | Result |
| --- | --- |
| [C](../PRD.md#what-the-build-needs-to-prove), every join | Passed. 508 joins between 24 patterns, at every allowed gap, make 1,440 cases. Each has a safe route from all three lanes and every move Ottie could still be finishing. |
| C, long runs | Passed. 100 seeds of 100 sections, 21,691 rows, all have a safe route. An automatic player also ran every one without a hit. |
| C, fixed difficulty | Passed. The first 200 rows and the next 200 match to within 0.1% for each obstacle and have the same average gap, 16.2 m. Speed never changes. |
| [D](../PRD.md#what-the-build-needs-to-prove), one hit per row | Passed for a long overlap and for two obstacles in one row on successive frames |
| D, escape | Passed. A hit one step before 6 seconds is a tag. A hit at exactly 6 seconds starts a new chase. A step is 1/120 of a second. |
| D, one tag | Passed. Two mistakes give one tag, on the same step at every frame rate tested. Pausing never runs down the 6 seconds. |
| D, ten retries | Passed. Distance and chase reset each time. The first row is always 24 m away. |
| D, best distance | Passed. It survived closing and reopening the app on the simulator. |
| Ten-minute automated run | Passed. 4,800 m, 294 rows and no hits in Unity. At most 21 obstacles and 12 trail pieces were active. |

All 70 rule tests and 19 scene tests pass. The Phase 3 movement tests are unchanged. Its swipe and scene tests now start on the practice trail, because the game opens on the new screen. Three more only save review pictures and are skipped unless asked for.

**Scenery is reused.** The Unity check runs faster than real time and made its last new object in the eighth minute. The iPhone app also ran for a full ten minutes in real time on the simulator. It covered 4,800 m with no hits and made its last new object by the seventh minute. Memory grew by 43 KB, from 88,049 to 88,092 KB.

## Replay a run

The movie is **seed 7**. Its [log](../../Art/Review/Run/Chase-log.csv) lists every move and hit. To play the same trail, select `Run` in the scene, set Seed to 7 and press Play. Zero gives a new trail every time.

Every run writes its seed and touches to `run-log.csv`, and keeps the one before it. A test proves a log replays to the same end. If a route ever fails, the test saves its seed and swipes to `Game/Logs`.

## How it works

- **Trail.** [Twelve short patterns](../../Game/Assets/Scripts/Sim/Pattern.cs) and their mirror images, two or three rows each. A [seed](../../Game/Assets/Scripts/Sim/Trail.cs) picks the order and the gaps of 14, 16 or 18 m. A pattern waits at least three turns before it returns.
- **Fairness.** The [checker](../../Game/Assets/Scripts/Sim/Reach.cs) plays the real movement code. He sees a row 12 m away and needs half a second to react.
- **Scenery.** Glades and root arches are chosen separately, so any pattern can appear in either.
- **Chase.** The [rules](../../Game/Assets/Scripts/Sim/Chase.cs) count time in game steps, never animation. Luna follows the path Ottie took.
- **Practice trail.** The Phase 3 sequence stays as a test.

## Fixed along the way

After leaving the app, "Keep running" could stop working. Unity forgets where the last touch was when the app goes away, and it ignores a new touch on exactly the same spot. The game now clears the touch position itself. The same taps that failed on the simulator now work, and a new test fails without the fix.

## Limits

- **Not yet run on the iPhone.** The build installed, but the phone was locked. Phase 4 has no frame times, heat or memory from a real phone.
- No full run played by hand has been checked. Whether 6 seconds feels right is Din's call.
- Keep running starts at once, with no countdown.
- Luna leaves the screen for about a third of a second when Ottie dodges, because she follows his path. Her tap lands on his side.
- After a hit, Ottie still passes through the obstacle. When tagged, he stops dead. His stumble and braking arrive in [Phase 5](../PHASES.md#phase-5).

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. Then, from the repository root:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/chase
OTTIE_OUT="$PWD/.work/chase" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_chase -logFile .work/chase.log
ffmpeg -framerate 60 -start_number 1 -i .work/chase/%04d.jpg -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart Art/Review/Run/Chase.mp4
```

Build and install for the iPhone with the [Phase 3 commands](phase-3.md#reproduce). With the phone unlocked, this plays ten minutes by itself and saves frame times, object counts and memory:

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_PILOT":"600","OTTIE_SEED":"1"}' --device "$PHONE" com.dind.ottierun
xcrun devicectl device copy from --device "$PHONE" --domain-type appDataContainer --domain-identifier com.dind.ottierun --source Documents --destination .work/phone-run
```
