# Phase 9 | Rising pace and tougher rows

**Approved by Din on 25 December 2026**, after playing it on the iPhone. A run now starts at the old speed and gets faster and fuller for its first 1,000 meters. Then it stays there. Din has played it on the iPhone, together with [Phase 10](phase-10.md#on-the-iphone). It [keeps 60 frames a second](phase-10.md#the-ten-minutes) there for ten minutes.

[**Watch 12 seconds of the start beside 12 seconds after 1,000 m**](../../Art/Review/Pace/Early-and-late.mp4). Both come from the same run. The pilot gets one row wrong in each, so Luna shows up.

![The start of a run above and the same run after 1,000 m below, two seconds apart](../../Art/Review/Pace/Early-and-late.png)

## How it climbs

Measured over 300 trails.

| Distance | Speed | Average time between rows | Shortest to longest | Rows with an empty lane | Rows with one way through |
| --- | --- | --- | --- | --- | --- |
| 0 to 200 m | 8.0 to 8.7 m/s | 2.01 s | 1.64 to 2.24 s | 66% | 23% |
| 200 to 400 m | 8.7 to 9.3 m/s | 1.89 s | 1.52 to 2.11 s | 58% | 20% |
| 400 to 600 m | 9.3 to 9.9 m/s | 1.77 s | 1.40 to 2.04 s | 48% | 20% |
| 600 to 800 m | 9.9 to 10.5 m/s | 1.71 s | 1.27 to 2.01 s | 35% | 24% |
| 800 to 1,000 m | 10.5 to 11.0 m/s | 1.64 s | 1.15 to 1.99 s | 27% | 30% |
| After 1,000 m | 11.0 m/s | 1.60 s | 1.14 to 1.97 s | 25% | 31% |

A clean run reaches 500 m in 57 seconds, 1,000 m in 1:45 and 2,000 m in 3:16.

**The average stops at 1.6 seconds, not 1.3.** The trail aims for 1.3, but a center trunk or a branch hides what comes next, so the row after it gets more room. Going lower would mean loosening the fairness check.

**Nine new patterns** use the same trunks, logs and branches. Three without an empty lane arrive from 200 m, two that leave one way through from 500 m, and the hardest four from 650 and 800 m. The three easiest old patterns leave at 500 and 800 m.

## Try it

In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Play the first 200 m | It feels like the game you know | A new player should not notice a change |
| Keep going to 500 m and beyond | It is clearly faster, and you jump and slide more than you dodge | This is the point of the phase |
| Get caught a few times after 800 m | You can say what you did wrong each time | Hard is fine. Unfair is not |
| Watch Ottie's feet at top speed | Longer bounds, not a blur of legs. Nothing slides | The legs only speed up a little |
| Swipe down late at top speed | He is under the branch in time | Slides are as long in seconds as before, so they cover more ground |
| Start again after a long run | It is slow and friendly again | Every run climbs from the start |

To change how it feels, select `Assets/Settings/RunSettings` and open **Challenge**. It holds the first and top speed, the distance of the climb and both row times. Run the rule tests afterwards. One of them fails until the same numbers are in `Challenge.cs`, because the fairness tests read them there.

## Finish checks

| Check | Result |
| --- | --- |
| Every join has a safe route | Yes. All 1,530 joins, tried from the slowest to the fastest speed, with every gap the trail may leave and from every lane |
| 100 long seeded runs have a safe route | Yes, 100 sections each. The pilot also played all of them without a hit |
| Same half second to react | Yes. The check was not loosened. It got stricter, because it now knows that a branch hides the row behind it |
| Old replays end at the same distance | Yes, all five chases and three recorded practice runs, on the same step |
| Feet hold the ground at the lowest and highest speed | Yes, [measured below](#feet-and-stride) |
| [Unity checks](../PHASES.md#unity-checks) | All 85 rule tests and 86 scene tests pass |
| Simulator | Opening, run, tag, retry, pause and resume work. A pilot run went 1,492 m with no errors |
| Ten minutes on the iPhone | Yes, timed [together with Phase 10](phase-10.md#the-ten-minutes). One late frame in 36,000, and the phone stayed cool |
| Din plays it and settles the numbers | Played on 24 December 2026, with the boulders in. The numbers are still open |

The ten-minute run in Unity went 6,442 m without a hit and never made a new obstacle after the start. The old one went 4,800 m in the same time.

![The game in the iPhone 17 Pro simulator at 81, 531, 1,074 and 1,437 m](../../Art/Review/Pace/Simulator.png)

## Feet and stride

Playing the run faster to match the ground would give Ottie 6.9 steps a second at the top. That looks frantic. So the legs keep up with the ground while a foot is down, and take their own time in the air.

| | 8 m/s | 9.5 m/s | 11 m/s |
| --- | --- | --- | --- |
| Ottie, steps a second | 5.00 | 5.29 | 5.53 |
| Luna, strides a second | 2.00 | 2.17 | 2.32 |
| Ottie, most slip with a foot down, per 60th of a second | 0.0 mm | 0.0 mm | 0.0 mm |
| Luna, the same | 0.8 mm | 1.2 mm | 1.5 mm |
| Ottie, toes dragging as each foot lands and rolls off | 35 mm | 40 mm | 45 mm |

The toes already dragged in the approved run. It grows with the speed and no faster.

**A test limit that is looser than it reads.** The test for snapping joints, `Nothing_snaps_when_the_clips_change`, allows a change of 200 mm from one frame to the next. Feet have to catch ground that moves faster, so it first multiplies their change by 8 and divides it by the speed. At 11 m/s the real limit for feet and toes is therefore 275 mm. Without that scaling the sharpest change at 11 m/s is **226 mm**, a toe going into a slide. Of 49,664 foot and toe readings at that speed, 73 are over 200 mm, all in slides and landings. Near 8 m/s the sharpest is 204 mm, in the same move. So it is 11% sharper while the ground is 38% faster. This was measured on 24 December 2026 while building Phase 10. It was not judged by eye.

Two smaller changes. His legs take 0.10 seconds to sweep into a slide, where it was 0.06, because at top speed they snapped. The approved game did that now and then too. And Ottie brakes over a longer stretch when Luna tags him at speed.

## Limits

- **At the tag at top speed**, Luna's paws slip about 40 cm in all over her last steps. At 8 m/s it is about 28.
- **The best of 849 m came from the easy trail.** It survived the update on the iPhone. Din has since run 1,542 m on the harder one, so that question has answered itself.
- **The numbers are the proposed ones.** Only a pilot has played them, and it never misjudges a row.
- **The simulator says nothing about the iPhone's speed.** More obstacles are on screen than before, so the ten minutes matter.
- An independent review found gaps in the tests, not in the trail. They are closed.

## Still open

Din settles the numbers. After playing a fresh install on 24 December 2026 they said: **"Game looks good! I do have one little request. The game feels too easy once you've played it a couple times like I did. I feel like we could make the game progressively harder every 500m. Maybe more obstacles or just faster. Around 5000m it should be playable but hard to keep up."**

Today the pace stops rising at 1,000 m. The harder pace becomes its own step after Phase 11.

## Reproduce

**Use commit `809c0cd` for the film and the simulator run.** Since [Phase 10](phase-10.md), seed 8 gives a trail with boulders in it.

Run the [Unity checks](../PHASES.md#unity-checks) first. The table comes from the test `Rows_come_sooner_and_leave_fewer_empty_lanes(9)`, and the feet from `Feet_hold_the_ground_in_the_run`. The film:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/early .work/late
film() { OTTIE_SEED=8 OTTIE_FROM=$2 OTTIE_TO=$3 OTTIE_WRONG=$4 OTTIE_OUT="$PWD/.work/$1" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_a_stretch -logFile ".work/$1.log"; }
film early 1.5 13.5 1
film late 106.5 118.5 61
ffmpeg -framerate 60 -i .work/early/%04d.jpg -framerate 60 -i .work/late/%04d.jpg -filter_complex "[0]pad=iw+16:ih:0:0:white[a];[a][1]hstack" -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart Art/Review/Pace/Early-and-late.mp4
```

The simulator run, with the simulator's ID in `SIM`:

```sh
"$editor" -batchmode -quit -buildTarget iOS -projectPath "$PWD/Game" -executeMethod OttieRun.IosBuild.Simulator -logFile .work/sim.log
xcodebuild -project Game/Builds/Simulator/Unity-iPhone.xcodeproj -scheme Unity-iPhone -configuration Release -destination "id=$SIM" -derivedDataPath .work/ios-sim build
xcrun simctl install "$SIM" .work/ios-sim/Build/Products/Release-iphonesimulator/OttieRun.app
SIMCTL_CHILD_OTTIE_PILOT=150 SIMCTL_CHILD_OTTIE_SEED=8 SIMCTL_CHILD_OTTIE_TRIPS=61 xcrun simctl launch --console-pty "$SIM" com.dind.ottierun
```

For the iPhone, build and install with the [Phase 3 commands](phase-3.md#reproduce) and time ten minutes with the [Phase 6 command](phase-6.md#rebuild-it).
