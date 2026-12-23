# Phase 3 | Movement in Unity

**Approved by Din on 22 December 2026.** Ottie's stand-in runs, dodges, jumps and slides through a repeating practice trail. It plays in Unity with the arrow keys and on the iPhone with swipes. The [Unity project](../../Game) is separate from the Metal test app.

[**Watch the 29-second run**](../../Art/Review/Run/Practice.mp4). The first 19 seconds are clean. Then come three deliberate mistakes, a trunk, a log and a branch.

![A trunk, the trunk turning see-through after a hit, a jump into a branch and a clean jump over a log](../../Art/Review/Run/Moves-and-hits.png)

Everything is a simple shape at its Blender size. Luna, scoring, pause and retry start in [Phase 4](../PHASES.md#phase-4). The real grove comes in [Phase 6](../PHASES.md#phase-6).

## Try it

"Ottie Run" is installed on the iPhone 17 Pro. It starts as soon as it opens and repeats every 19 seconds. In Unity, open `Assets/Scenes/Run.unity`, press Play and use the arrow keys.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Swipe left, then right twice quickly | One lane, then straight across two | No swipe should get lost |
| Swipe outward in an outside lane | Nothing moves | The trail has edges |
| Dodge during a jump, then during a slide | He steers without stopping the move | Steering always works |
| Swipe down in mid-air | He slides as he lands | Early swipes wait their turn |
| Run into a trunk | He flashes and wobbles, the trunk turns see-through, and the run goes on | You can always see him |

## Finish checks

| Check | Result |
| --- | --- |
| [B](../PRD.md#what-the-build-needs-to-prove), one action per swipe | Passed. On the iPhone, 57 hand strokes gave 57 correct swipes. Edge swipes, two swipes 17 ms apart and a tap were tested with simulator touches. |
| Two quick swipes cross two lanes | Passed at every spacing from 0 to 0.5 s |
| Dodge during a jump or slide | Passed at every moment of both |
| Branch | Standing and jumping hit it. Sliding clears it. No jump timing gets past. |
| Log | A timed jump clears it. Running or sliding hits it. |
| Trunk | Only a dodge clears it. No jump or slide timing gets past. |
| No second swipe lost to an unfinished pose | Passed for 1,616 pairs of swipes, at gaps up to 0.83 s |
| Same touches at 30 and 60 fps | [30](../../Art/Review/Run/Trace-30fps.csv) and [60](../../Art/Review/Run/Trace-60fps.csv) fps logs are identical, 41 events each. The iPhone and the Editor agree. |

All 48 movement tests and 9 scene tests pass. Two more save the review pictures and are skipped unless asked for.

## On the iPhone

| iPhone 17 Pro, iOS 27.2.1, 1206 x 2622 | 60 fps | 30 fps |
| --- | --- | --- |
| Median frame | 16.67 ms | 33.34 ms |
| 95th percentile | 16.74 ms | 33.40 ms |
| Longest | 18.53 ms | 33.61 ms |

Saving screenshots during a run causes single frames of up to 215 ms, so these runs saved none. These are simple shapes, so this says nothing about the grove.

![Five moments of the practice run on the iPhone](../../Art/Review/Run/Phone.png)

**Hand-played runs.** Someone was playing on the phone during setup, and the app logged both runs of about 47 seconds. The first had three hits. The second cleared all 22 rows. Those runs used the first slide, 0.62 s long. Both logs are now [test](../../Game/Assets/Traces/Phone-1.csv) [traces](../../Game/Assets/Traces/Phone-2.csv) and replay exactly.

All three hits were branches. Two slides started 0.66 and 0.58 s early and ended before the branch. The third had no slide. No log or trunk was hit.

## Movement questions answered

| Question | Answer |
| --- | --- |
| When to swipe | Jump 0.54 to 0.18 s before a log. Slide 0.59 to 0.09 s before a branch. Dodge at least 0.18 s before a trunk. |
| Do the branch stems count? | No. Only the leafy part is solid, so steering out from under it is always safe. |
| How fast should the camera follow? | It trails by 0.03 s. At 0.06 s, Ottie's tail leaves the iPhone screen in a fast two-lane dodge. |
| What if he steps behind something he passed? | It turns see-through. In the practice run it hid him for at most 2 frames in a row. |
| Can a player name each move in time? | Partly. A player cleared 22 rows in a row with these shapes. No fresh reviewer has tried, and the forest will be harder to read. |

The camera and sizes match Blender. Across 15 views and 108 obstacles, no edge is off by more than 0.2% of the picture.

![The five approved stops above the same obstacles in Unity](../../Art/Review/Run/Blender-and-Unity.png)

## How it works

- **Movement.** A small [simulation](../../Game/Assets/Scripts/Sim/RunSim.cs) runs at 120 steps a second, whatever the frame rate. Each touch counts from the moment it happened.
- **Swipes.** A stroke counts after 7% of the screen width. The larger direction wins.
- **Waiting moves.** A jump or slide swiped in mid-move starts on landing. A newer one replaces it.
- **Collisions.** Each hazard has one solid, slightly smaller than it looks. The first touch uses up the whole row.
- **Trail.** The four opening rows from the [plan](../PLAN.md#opening-sequence), then the five mixed rows from the Blender grove.
- **Tuning.** Select `Assets/Settings/RunSettings.asset`. Solid sizes and timings apply on the next Play. After changing a visible size, choose Ottie Run > Rebuild Run Scene.
- **Log.** Each launch writes touches, swipes, moves and hits to `run-log.csv`, replacing the last one.

## Slide length

Din chose to try 0.72 s, up from the planned 0.62 s, on 22 December 2026. It now matches the jump.

| | 0.62 s | 0.72 s |
| --- | --- | --- |
| Slide before a branch | 0.49 to 0.09 s | 0.59 to 0.09 s |
| Room for error | 408 ms | 508 ms |
| Hits, first hand-played run | 3 | 2 |
| Hits, second hand-played run | 0 | 0 |

The hits come from replaying the same touches. The slide that began 0.58 s early now clears. The one at 0.66 s still ends too soon, and the third hit had no slide. A real player would adjust, so the next test is by hand.

Ottie's slide in Blender was animated for 0.62 s. [Phase 5](../PHASES.md#phase-5) needs to stretch it.

## Limits

- After a hit, Ottie passes through the obstacle. The stumble toward a gap needs his real animation.
- The iPhone screen is narrower than 9:16. In a fast two-lane dodge he keeps a margin of 3.2% of the width.
- The shapes, light and haze are placeholders.
- Touch delay, heat, memory and older iPhones were not measured.

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. Then, from the repository root:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
# Where Blender sees each obstacle, for the framing test
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/export_run_framing.py
# Review pictures, then the movie
mkdir -p .work/run
OTTIE_OUT="$PWD/.work/run" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter "OttieRun.Tests.Recording.Save_the_practice_run;OttieRun.Tests.Recording.Save_the_five_Blender_stops" -logFile .work/recording.log
ffmpeg -framerate 60 -start_number 1 -i .work/run/%04d.jpg -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart Art/Review/Run/Practice.mp4
```

For the iPhone, set `TEAM` to your signing team and `PHONE` to the device ID:

```sh
"$editor" -batchmode -quit -buildTarget iOS -projectPath "$PWD/Game" -executeMethod OttieRun.IosBuild.Device -logFile .work/ios.log
xcodebuild -project Game/Builds/Device/Unity-iPhone.xcodeproj -scheme Unity-iPhone -configuration Release -destination 'generic/platform=iOS' -derivedDataPath .work/ios DEVELOPMENT_TEAM="$TEAM" CODE_SIGN_STYLE=Automatic build
xcrun devicectl device install app --device "$PHONE" .work/ios/Build/Products/Release-iphoneos/OttieRun.app
# Play the recorded touches. Use 30 for the slower run.
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_TRACE":"60"}' --device "$PHONE" com.dind.ottierun
xcrun devicectl device copy from --device "$PHONE" --domain-type appDataContainer --domain-identifier com.dind.ottierun --source Documents --destination .work/phone-run
```
