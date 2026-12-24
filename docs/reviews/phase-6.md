# Phase 6 | The grove in the game

**Approved by Din on 24 December 2026.** The run now goes through the finished Blender forest, with the finished Ottie and Luna. It holds 60 fps on the iPhone 17 Pro for ten minutes. Din then played it by hand, and so did a [new player](#new-player-test). He reported no issues.

[**Watch the 30-second chase**](../../Art/Review/Final/Game.mp4). It has the same moves, hits and distance as the [Phase 5 film](../../Art/Review/Characters/Game.mp4).

![The title, the first strides, a slide, Luna close behind under the roots and in the sun, and the tag](../../Art/Review/Final/Game.png)

The approved Blender stops are above. The same five places in the live game are below.

![Five approved Blender stops above the same five stops in the game](../../Art/Review/Final/Film-and-game.png)

## Try it

The final build is on the iPhone 17 Pro. In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Turn on Airplane Mode, then open the app | It starts and plays as usual | It has to work offline |
| Play a few runs by hand | Every trunk, log and branch reads clearly, in the sun and under the roots | A picture test cannot judge how it feels at speed |
| Hit one obstacle and look at the next row | Luna closes in low and never covers it | You need that row to escape |
| Leave the app in the middle of a run and come back | He waits until you tap Keep running | A phone call never costs a run |
| Beat your best, close the app and open it again | The new best is on the title | It has to survive a relaunch |

Din did these steps on 24 December 2026 and reported no issues. The Mac cannot film the phone's screen over Wi-Fi, so the film above comes from Unity and the phone has pictures only.

![Five moments photographed on the iPhone 17 Pro](../../Art/Review/Final/Phone.png)

## Finish checks

These are the checks in the [brief](../PRD.md#what-the-build-needs-to-prove).

| Check | Result |
| --- | --- |
| A, a new player's whole loop offline | Passed, as reported by Din. He played it on the iPhone in Airplane Mode, and a new player played it with no issues. The same steps also work in the simulator. |
| B, one action for each swipe | Passed in Unity with simulated touches. Din also played by hand and found no issues. |
| C, every join can be survived | Passed. The rules are unchanged since [Phase 4](phase-4.md#finish-checks) and its checks pass again. |
| D, counting, ten retries and the best | Passed in Unity. The best also survived closing and reopening the app, in the simulator and in Din's check on the iPhone. |
| E, everything reads in time | Passed by measurement, in all ten kinds of scenery, from all three lanes, 12 m and 20 m ahead. At least 80% of every obstacle stands out from what is behind it. Din approved the phase. |
| F, ten minutes on an iPhone | Passed, as [below](#on-the-iphone) |

All 70 rule tests and 44 scene tests pass. Five more only save review pictures and are skipped unless asked for. A fresh clone with no Unity cache passes the same 44.

The title, tag and pause screens fit the smallest iPhone shape, and the title and run fit the tallest. Nothing sits under the Dynamic Island or the home indicator.

![The title and tag on an iPhone SE and the run on an iPhone 18 Pro Max, in the simulator](../../Art/Review/Final/Shapes.png)

## On the iPhone

The app played itself for ten minutes on an iPhone 17 Pro with iOS 27.2.1, at the full 1206 x 2622. It ran 4,800 m and took 42 hits on purpose, so Luna was on screen for half of the time.

| Measure | Minute 2 | Minute 10 |
| --- | --- | --- |
| Median frame | 16.66 ms | 16.66 ms |
| 95th percentile | 17.04 ms | 17.06 ms |
| Longest frame | 18.64 ms | 20.26 ms |
| Late frames | 0 | 0 |
| Graphics chip, average | 15.31 ms | 15.27 ms |
| Memory | 139 MB | 139 MB |
| Obstacles and trail pieces made | 46 and 13 | 46 and 13 |

A frame at 60 fps lasts 16.7 ms. Over the ten minutes **one frame in about 36,000 was late**, in minute 9, at 28 ms. There were no crashes or errors, and iOS never reported the phone as hot.

**There is more room than 15 ms suggests.** The phone slows its graphics chip to save power until the work just fits. In one run the same view took about 7 ms at full speed and 17 ms a moment later at the lower speed. A sudden jump in work can still cause a late frame, because the chip needs about a third of a second to speed up.

The final build differs from the ten-minute one in two small ways: how a hair mesh is set up, and which lane the automatic player starts from. It then played for a minute on its first launch after installing, with no late frames.

## How it works

- **Ten tiles of forest.** Each is 16 m of the approved grove. The film's light is stored in them, so the shade is the same as in Blender. Every pair the game can join was lit side by side.
- **Leaves by distance.** Near plants keep their full shape. Distant ones are simpler, and anything the camera can never see is left out.
- **Shade that follows.** Ottie, Luna and the obstacles pick up sun and shade from the spot they are on.
- **The look and the rules are separate.** The forest never decides a hit. The same replays still give the same distance and tag.

## Fixed along the way

- **A pause on the first run.** The first run after an install stopped for 0.27 to 0.32 seconds while the phone prepared its shaders. That now happens while the title is up. It held even when the run began three seconds after opening. This is probably the unexplained 182 ms frame from [Phase 5](phase-5.md#on-the-iphone).
- **A stutter when Luna arrived.** Nearly every hit cost one late frame, 37 in ten minutes. Her coat now fills in over the first half second as she rushes up.
- **Obstacles made during a run.** The count crept up from 31 to 34. A full set is now made before the first run.
- **A test that failed at random.** The automatic player assumed Ottie started in the center lane, so one test failed on about 8% of trails. The game itself was right.
- **From the fresh review.** Four reviewers and four verifiers found flaws in shadows, leaves and tests. The confirmed ones are fixed. One was Luna's shadow staying on the trail after a retry.

Two older tests changed. One allowed at most 24 obstacles in the practice run. It now requires that none are made after the start. The saved list of character materials now names the hair four times, because the hair is drawn in quarters.

## Limits

- **Soil and coat.** The ground is slightly softer than in the film. Ottie's coat looks smoother, with an orange band at the nape in the shade.
- **Luna from behind** is very dark under the roots.
- **Passing a trunk.** Its leaves can fill a lower corner for a moment.
- **Other phones.** Only the iPhone 17 Pro has been timed. An older one may need fewer leaves. There is one setting for that.
- **Size.** The app is 243 MB. The forest is about 73 MB of the project.
- **Shader list.** After a change to a shader, material or mesh, [record it again](#rebuild-it) or the first-run pause can return.
- **Old stand-ins.** The simple shapes from Phases 3 and 4 are still in `Game/Assets/Prefabs` and `Game/Assets/Materials`. The game no longer uses them.

## New player test

**Done on 24 December 2026.** Din had a new player try the game and reported, "All looks good. No issues at all." He gave no notes for the separate steps. They stay here for the next new player.

Hand the phone to someone who has not seen the game. Say only, "This is a running game." Then watch and note where they stop to think.

1. Do they start without help?
2. Do they find left, right, jump and slide? Which one takes longest?
3. After the first hit, do they notice Luna and keep going?
4. After the tag, do they tap Run again without asking?
5. Ask them to pause and carry on.
6. Close the app, open it again and ask what their best was.

## Rebuild it

Run the [Unity checks](../PHASES.md#unity-checks) first. Then, from the repository root:

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
# The forest, from the approved Blender file. Each step needs a fresh Blender.
for step in meshes bake hazards far; do
  "$B" --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/export_grove_game.py -- $step
done
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/pack_grove_game.py -- see
swift Art/Tools/see_grove_game.swift .work/grove-game
"$B" --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/pack_grove_game.py -- pack hazards paint
"$editor" -batchmode -quit -projectPath "$PWD/Game" -executeMethod OttieRun.RunSceneBuilder.Build -logFile .work/scene.log
# The boulder has its own export, in reviews/phase-10.md
# The film
mkdir -p .work/final
OTTIE_STEP=1 OTTIE_OUT="$PWD/.work/final" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_chase -logFile .work/final.log
ffmpeg -framerate 60 -i .work/final/%04d.jpg -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -movflags +faststart Art/Review/Final/Game.mp4
```

Build and install for the iPhone with the [Phase 3 commands](phase-3.md#reproduce). With the phone unlocked, this plays the ten minutes above and saves `frames.txt`:

```sh
trips=$(seq -s ' ' 2 7 320 | sed 's/ $//')
xcrun devicectl device process launch --console --terminate-existing --environment-variables "{\"OTTIE_PILOT\":\"600\",\"OTTIE_SEED\":\"2\",\"OTTIE_WAIT\":\"5\",\"OTTIE_TRIPS\":\"$trips\"}" --device "$PHONE" com.dind.ottierun
xcrun devicectl device copy from --device "$PHONE" --domain-type appDataContainer --domain-identifier com.dind.ottierun --source Documents --destination .work/phone-run
```

To record the shader list again, build with `OttieRun.IosBuild.Recorder`, which writes to `Game/Builds/Recorder`. Install that build and launch it with this. Then copy `iPhone.graphicsstate` from the phone into `Game/Assets/Settings` and rebuild the scene.

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_PILOT":"60","OTTIE_SEED":"1","OTTIE_WAIT":"8","OTTIE_TRIPS":"2 14 24 25","OTTIE_STATES":"1"}' --device "$PHONE" com.dind.ottierun
```
