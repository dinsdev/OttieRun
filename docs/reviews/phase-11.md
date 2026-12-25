# Phase 11 | Big logs to run on

**Waiting for Din.** Ottie can now run on top of big mossy logs. A green ramp is the way up. A pale face with rings is a wall. The shader list is recorded on the iPhone. [Fresh installs and ten minutes of frame times](#still-open) there are still to do.

[**Watch every way on and off a log, in sun and in shade**](../../Art/Review/BigLog/Big-logs.mp4). The film takes 90 seconds and shows 25 ways, in the sun at 8 m/s on the left and in the shade at 11 m/s on the right. [The plain shapes](../../Art/Review/BigLog/Plain.mp4) that the rules were built with are there too.

![Eight moments from the simulator, with ramps, blunt ends, two logs side by side and Luna on top](../../Art/Review/BigLog/Simulator.jpg)

These are from the iPhone 17 Pro simulator.

## Beside its picture

![The approved picture, then both ends in the game in the sun, in the shade, from 25 m away and from up on a log](../../Art/Review/BigLog/Picture-and-game.jpg)

From left to right: the [approved picture](../../Art/Concept/BigLog/01-big-log.png), then the game in the sun, in the shade, from 25 m away and from on top of a log. The blunt end is lower and flatter than the round one in the picture, because it has to be 1 m high and nearly a lane wide.

## How it works

| What he does | What happens |
| --- | --- |
| Runs into the ramp | He runs up and along the top. No swipe needed |
| Runs off the far end or steps off the side | He drops to the trail without a hit |
| Swipes up while he falls | He jumps at once, from the air |
| Swipes down while he falls | He drops fast, straight into the slide |
| Jumps or slides on top | The same as on the trail |
| Swipes toward the ramp from beside it | He gets on where it is still low, at its very start |
| Runs into the blunt end | A hit. He scrambles up and runs on along the top |
| Swipes into the side | A hit. He goes back to the lane he came from |
| Trips on a trunk, then touches the log that starts beside it | One hit, because [each row counts once](../PRD.md) |

- **Size.** A log is 1 m high, 1.7 m wide and takes 1.8 to 2.1 seconds to run along, at any speed. That is 16 to 22 m.
- **The first one** comes alone between 327 and 381 m, about 40 seconds into the run. It has a ramp, a trunk on each side and three clear seconds before it.
- **After that** logs come in seven patterns. Trunks, small logs, branches and boulders fill the lanes beside them. After 1,000 m one comes every 29 seconds on average. Half of those times there are two side by side. The longest wait on 1,000 runs was almost four minutes.
- **The view** goes up 20 cm with him. Any higher and it would meet the sunbeams. The forest was packed again for that height.
- **Luna** follows him up and down. At the tag both stand on the top, or both on the trail.

## Try it

In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Run about 40 seconds and stay in the middle | A green ramp between two trunks. He runs up by himself | This is where a new player learns it |
| Jump and slide up there | Both work as on the trail | The top should feel like more trail |
| Step off the side | He drops without a hit | You can always leave |
| Steer into the side of a log | A hit, and he is back in his lane | It should feel solid and fair |
| Run into a ringed face | A hit, then a scramble onto the top | You should see from far away that this one is a wall |
| Swipe up or down just after he steps or runs off | He jumps or drops at once, and still makes the next row | The two largest faults the reviews found were here |
| Get caught on top of a log | Luna tags him up there and both are on the screen | The result screen shows this for as long as you look |

Most numbers are in `Assets/Settings/RunSettings`, under **Move**, **Big Log** and under **Challenge**. The tests also need new ones in `MoveSettings.cs` and `Challenge.cs`. A new height or ramp also needs new models, and a check fails until they fit.

## Finish checks

| Check | Result |
| --- | --- |
| Every route on both heights is fair | Yes. All 4,913 joins of two patterns were tried from every lane, on the logs and beside them. 100 long runs passed as well, and the pilot played them without a hit. The checker found no trap in 1,000 trails up to 1,100 m or in 200 up to 3,000 m. That includes a side step and one swipe, tried every 0.05 seconds up to the moment he can react. A reviewer's own search of 2.9 million such pairs found none either |
| Feet stay on the ramp and the top | Yes, as closely as on the trail, within 6 cm |
| No holes in the grove from up there | None in 1,932 pictures, half from the trail and half from a log |
| The two ends look different at speed | Measured, not yet judged by Din. At 11 to 44 m, at least 55% of the near end differs in every part of the forest |
| Every log stands out | Yes. At worst 84% of a ramp and 76% of a blunt end is clearly different from what is behind it, against a limit of 75%. The blunt end only just passes, in the tile before the first arch |
| Nobody stands in the wood | Yes, on all 25 ways at two speeds, never deeper than 10 cm |
| Older saved runs end the same | Yes, all of them. A reviewer also compared 431,865 rows of older trails and 61 million moments of play under older rules and found no difference |
| Three new saved runs | Yes, seeds 4, 17 and 110. The last one hits every kind of obstacle, both ends of a big log and its side, and ends in a tag |
| [Unity checks](../PHASES.md#unity-checks) | All but one on the final code (3356891). 187 of 188 rule tests pass on the real project, and all 167 scene tests in a copy of the same files at the same time. 15 more only save films and replays. The red one was the shader list. With the list from the iPhone it passes outside Unity. The full run in Unity has not been repeated with it yet |
| Blender checks | Pass. The three log pieces are new and nothing else in the file changed |
| Simulator | The run on seed 110 hits everything and ends in a tag at 1,080 m, as planned. Then the result, a retry, a pause and the count back in. The pictures at the top are from an earlier build |
| iPhone timings within Phase 10 | **Not done.** See [below](#still-open) |

### Rows with an empty lane

Big logs make the trail fuller again. This counts every empty lane, as in Phase 9.

| Distance | Phase 9 | Phase 10 | Now |
| --- | --- | --- | --- |
| 0 to 200 m | 66% | 71% | 71% |
| 200 to 400 m | 58% | 69% | 55% |
| 400 to 600 m | 48% | 63% | 56% |
| 600 to 800 m | 35% | 50% | 43% |
| 800 to 1,000 m | 27% | 37% | 32% |
| 1,000 to 4,000 m | 25% | 34% | 32% |

Counted the Phase 10 way, without lanes that a boulder needs, full speed goes from 26% to 22 or 23%. Rows where trunks and boulders leave only one way through go from 31% to 27%. Blunt ends close lanes too, and with them it is 30%. For someone on the trail beside a log it is 36%. Rows are 1.63 seconds apart at full speed, against 1.61 before and a limit of 1.63.

### Changed checks

- **Boulders and what they touch.** The drawing check needs more than 30 boulders. Its six runs now meet only 28, because big logs took the place of some, so it plays eight.
- **Joins.** The exact count goes from 3,097 to 4,913 with the new patterns. The check runs in eight parts now, because in one piece it ran out of time in Unity. The check on gaps inside a pattern has six parts and the 100 long runs have four, for the same reason. Each part has its own exact count, they add up to the old totals, and no time limit went up.
- **Rows on the way to top speed.** The check that every row shows past the one before looked only at top speed. It missed the hidden log [below](#what-the-reviews-found), and now looks at the climb as well. The limit of 95% is the same. It failed at 87% before the fix, and now the worst shows 97%.
- **How fast he may come down.** The limit was 7.5 cm in a tick and 18 cm in a drawn frame. For a slide swiped while he falls it is 18 and 30 cm.
- **The shader list** has a check of its own. It failed until the list was [recorded on the iPhone](#the-shader-list).
- **The checker tries more.** It used to try a jump or slide on a log at every sixth moment. It now also tries the last six before he leaves the log and three more as he starts to fall. And it tries a side step off a log with one jump or slide before, during or after it.

No limit on what counts as fair or visible was changed.

## What the reviews found

Four reviewers read the work and four others tried to prove them wrong. The coordinating session then reviewed it again. These were real and are fixed:

- **A trap at the end.** Swiping up or down while he fell off the end of a log could leave no time for the next row. It was there in at least 105 of 300 trails up to 1,500 m, and the tests did not see it. There are now 1.5 seconds after a log. With that, none is left in 3,000 trails up to 1,100 m.
- **A trap off the side.** A swipe while he dropped off the side waited for the ground. Then a small log or a branch beside the big one could come too soon, and he took a hit that nothing could prevent. It could happen beside 137 of 144 logs, the very first one included. Now the swipe works at once and is over at most 0.1 seconds later than on the trail. A separate search that does not use the checker found it beside 34 of 37 logs before and none of 184 after.
- **A hidden log.** In the pattern "Over the top" the big log hid part of the small one beside it. The branch and the small log have changed places.
- **Two hits for one row.** A trunk and the log beside it could end the run together.
- **A tag between two logs** left both of them standing inside the wood.
- **Luna sank through a log** on her way down to him.
- **The wrong dodge** played after a bump into a log on his left.

## For Din to judge

These are starting values. None of them is settled.

1. **Is the wall clear at speed?** The film shows both ends. This is the one finish check only Din can answer.
2. **How often.** One every 29 seconds after 1,000 m. Din finds the game too easy, so the harder pace may want more of them.
3. **The first one** at about 350 m.
4. **How long.** At least 1.8 seconds on top. The plan said about 2.
5. **The blunt end** counts as a hit but still gets him up. A harder rule would throw him back.
6. **Leaving is free.** He can step off anywhere without a hit.
7. **The view** rises 20 cm for a 1 m log. More would mean moving the sunbeams.
8. **The fast drop.** A swipe down in the air brings him to the ground in 0.1 seconds. Is that too sudden?
9. **The height** of 1 m. He can not jump up onto the top from the trail.

## The shader list

The coordinating session recorded it on Din's iPhone on 25 December, with Din's approval, in a test app beside the game. Seed 110 ended in a tag after 112.6 seconds at 1,080 m with all eight hits, the same as in the simulator.

- **What is in it.** All 20 shaders of the game, in 43 variants. New are the boulder, its faded version, the dust and `Grove Big Log`. Two that Unity's own old screens use are gone. The game does not need them.
- **Frame times in that run** do not count, because the recording build still had the old list. One frame took 283 ms, and six in the first minute were late.
- **The graphics chip is close to its limit.** It took 14.17 ms in half of the frames and up to 16.05 ms in 95% of them, with 16.67 ms to spend. The ten minutes have to show whether that holds in the normal build.

## Still open

The iPhone has only recorded the shader list so far. The last two of these need it.

- **One slow swipe.** Someone who steps off a log and swipes sideways again in the air, toward another log, keeps his height for it. A swipe down after that can take 0.45 seconds longer than on the trail. It needs three swipes in about a tenth of a second. Neither the checker nor the reviewer tried whether that can take away the way past the next row.
- **An older trap on the trail.** Two jumps or slides in a row, both before he can react, can still leave no time for a row. It was already in the Phase 10 that Din approved.
- **A fresh install**, measured cold with the new list.
- **Ten minutes of frame times.** Phase 10 left the graphics chip about 1.4 ms of room in each frame, and the [recording](#the-shader-list) left 0.6 ms or more in 95% of them. A log is drawn in 4 m pieces, up to seven of them. A near piece has 5,700 to 7,800 triangles, where a trunk has 10,200, and there can be three or four of those at once. From 14 m on a piece has 2,000 to 3,300, and from 45 m on 300 to 900. Whether the phone keeps up has to be measured.

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. Most numbers here are printed by `BigLogTests`, `BigLogViewTests`, `GroveTests` and `Rows_come_sooner_and_leave_fewer_empty_lanes(11)`.

The model. It uses `.work/grove-10/ball-light.json` from the [Phase 10 commands](phase-10.md#reproduce). The checked draft becomes `Art/World/Grove.blend` with the fifth command.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender; W=Art/World/Grove.blend; D=.work/grove-11/Grove.blend
"$B" --factory-startup -b $W --python-exit-code 1 -P Art/Tools/build_grove_big_log.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/export_big_log_game.py
git cat-file --filters 25fb8a0:$W > .work/grove-11/Head.blend
"$B" --factory-startup -b $D --python-exit-code 1 -P Art/Tools/check_grove_big_log.py -- .work/grove-11/Head.blend
"$B" --factory-startup -b $D --python-exit-code 1 -P Art/Tools/build_grove_big_log.py -- publish
"$B" --factory-startup -b $W --python-exit-code 1 -P Art/Tools/check_grove.py
cp .work/grove-11/Big*.grove Game/Assets/Grove/Hazards/
```

The forest for the new camera height. The first command matters, because old files in `.work/grove-game` give a wrong result without an error.

```sh
"$B" --factory-startup -b $W --python-exit-code 1 -P Art/Tools/pack_grove_game.py -- see
swift Art/Tools/see_grove_game.swift .work/grove-game
"$B" --factory-startup -b $W --python-exit-code 1 -P Art/Tools/pack_grove_game.py -- pack hazards
```

The frames for the film. Run it again with `Cathedral1` and `11` for the shade.

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/logs-sun
OTTIE_TILE=Clearing OTTIE_SPEED=8 OTTIE_OUT="$PWD/.work/logs-sun" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_big_log -logFile .work/logs-sun.log
```

`Recording.Save_both_ends` saves the stills. The simulator run uses the [Phase 9 commands](phase-9.md#reproduce) with these settings:

```sh
SIMCTL_CHILD_OTTIE_PILOT=108 SIMCTL_CHILD_OTTIE_SEED=2 SIMCTL_CHILD_OTTIE_SHOTS="37.8 39.3 66.9 88.2 103.1" xcrun simctl launch --console-pty "$SIM" com.dind.ottierun
SIMCTL_CHILD_OTTIE_PILOT=130 SIMCTL_CHILD_OTTIE_SEED=110 SIMCTL_CHILD_OTTIE_WAIT=8 SIMCTL_CHILD_OTTIE_TRIPS="4 12 22 31 39 47 59 60" xcrun simctl launch --console-pty "$SIM" com.dind.ottierun
```
