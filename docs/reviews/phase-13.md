# Phase 13 | Yarn ball and belly slide

**Approved by Din on 25 December 2026**, with the finished game on the iPhone: "Accept Phase 13! All looks good". Din did not answer the [questions](#for-din-to-judge) one by one, so everything stays as it is. Two more things lie on the trail now. A ball of yarn takes the next hit for Ottie and gives Luna something to play with. A dewdrop sends him sliding on his belly, faster than he runs, and nothing can hurt him until he is up again. It was also [measured on the iPhone](#on-the-iphone).

[**Watch the film, with sound**](../../Art/Review/Powerups/Yarn-and-slide.mp4). It takes 45 seconds and has seven parts:

| From | What happens | Light |
| --- | --- | --- |
| 0:00 | He gets the yarn while Luna is right behind him, and hits a trunk | Sun, then roots |
| 0:06 | The yarn at about 10 m/s, with Luna far behind | Roots, then sun |
| 0:11 | The yarn at almost 12 m/s. A second hit at the end brings Luna close | Sun, then roots |
| 0:16 | A slide with logs and a branch flying aside | Sun, then roots |
| 0:23 | A slide with the yarn beside him and boulders around him | Roots, then sun |
| 0:31 | The same later in a run, at 12 to 15 m/s | Sun, then roots |
| 0:38 | A slide into the blunt end of a big log and over the top | Sun, then roots |

The mistakes are made on purpose by the pilot, and the best distance on the sign is made up. An [earlier film](../../Art/Review/Powerups/Plain-shapes.mp4) shows the same rules with plain shapes.

![The approved slide beside the game, in the open and under roots, straight and in a lane change](../../Art/Review/Powerups/Slide-and-picture.jpg)

The [approved slide](../../Art/Concept/Powerups/08-game-slide.png) and four moments of the game. Four things still differ. Din approved the slide with them:

- His arms go out to the sides instead of up beside his head.
- The white glitter on the water is wavier.
- The splash has fewer and plainer drops.
- No leaves or drops fly off a log he knocks aside.

![The approved yarn picture beside three moments of the game, and the yarn and the dewdrop beside their pictures](../../Art/Review/Powerups/Yarn-and-picture.jpg)

The [approved yarn moment](../../Art/Concept/Powerups/06-game-yarn.png), then Luna with the ball in the game. In the picture she has stopped. In the game she runs along and bats it, because at this speed she would be out of view at once. Below are the [yarn](../../Art/Concept/Powerups/02-yarn-ball.png) and the [dewdrop](../../Art/Concept/Powerups/04-dewdrop.png) on the trail.

The dive and the way up are in [ten moments](../../Art/Review/Powerups/Dive-and-get-up.jpg).

## How it works

| What | How |
| --- | --- |
| Getting the yarn | He carries it on his back, small, until he needs it. When he ducks or slides it is beside his hip. He can only carry one. A second stays where it is |
| The next hit | He stumbles and flashes as always, but the ball goes to Luna. The hit does not count toward the tag. If she was close, she is not after him any more |
| Luna and the ball | She comes up beside him, bats the ball for about 1.5 seconds and then drops back |
| Getting the dewdrop | He dives forward and slides at 1.25 times his speed, for at least 4 seconds |
| In the slide | He can change lanes. Jumping and ducking wait until he is up. Logs, trunks, branches and boulders in his lane fly aside. A blunt end lifts him onto the big log, and its side sends him back to his lane |
| The end | Only just after a row, never on or beside a big log. He is back at his usual speed 1.5 seconds before the next row, so it comes at the pace he knows |
| How the end shows | The water gets thinner, the splash smaller and the sound softer |
| Berries in a slide | All in his own lane come to him, at any height. Those in other lanes stay |
| With each other | He keeps the yarn through a slide, floating beside him. Fireflies go on for their full 8 seconds |
| Where they lie | Where the jars of Phase 12 lay. The first three are a jar, a yarn and a dewdrop, and the dewdrop can come later if its place does not suit a slide. After that they are mixed, each about as often |
| Sound and vibration | [Seven new sounds](sound.md#sound-and-vibration) and one light tap for each powerup. Knocking something aside is heard but not felt, so it is never taken for a hit |

This is **rules 14**. Runs saved under rules 8 to 13 play as before.

## Try it

In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Run over a pink ball | It hangs on his back | You should see at any moment that he has it |
| Run into something | The ball flies to Luna, she plays and drops back | It should be clear that the yarn saved him |
| Do the same with Luna close | No tag, and her ears leave the sign | This is when the yarn is worth the most |
| Run over a blue drop and do nothing | He slides through everything in his lane | It should feel strong and safe |
| Change lanes in the slide | He and the water swing over | He has to be easy to steer |
| Wait for the end | The water thins, he gets up, then the next row comes | Nobody should be caught out by it |
| Pause in the slide | He, the water, the drops and the sound all stop | |

How long and how fast he slides is in `Assets/Settings/RunSettings` as **Belly Time**, **Belly Faster** and **Belly Most**. How long Luna plays is `Plays` in [LunaView.cs](../../Game/Assets/Scripts/Game/LunaView.cs). A change to the first three moves what lies on the trail, so the tests need new numbers then.

## Finish checks

| Check | Result |
| --- | --- |
| The yarn keeps its rules on 100 long runs | Yes. On 100 full runs and 74 more that ended in a tag, the ball took 464 hits from every kind of obstacle, 104 of them with Luna close. None of those 104 was on a ramp. None of the 464 counted toward a tag |
| The slide keeps its rules on 100 long trails | Yes. 99,686 slides on 100 trails, begun while running, jumping, falling, climbing, changing lanes and just after a hit. He was never hit in one |
| No slide ends in a hit he could not avoid | Yes. Every one of those slides ends with a way past the next row, and at least 0.78 seconds until he can touch it. Another check tried 565,966 lanes and moves at the 7,563 rows where a slide may end, from 8 to 13 m/s, and found no bad one. It does find them when a slide ends 0.05 seconds late |
| The slides a player gets | 198 real dewdrops gave slides of 4.00 to 5.85 seconds, and the next powerup is at least 19 seconds away |
| The poses join cleanly | Yes. No joint changes its speed by more than 154 mm from one frame to the next when he dives, slides and gets up. The limit is 200 mm |
| His other movements are unchanged | Yes. Every old frame of Ottie and Luna is the same, byte for byte |
| Older saved runs end the same | Yes, all under rules 8 to 13 |
| Replays with powerups | Three new saved runs, seeds 46, 204 and 405, end the same at any frame rate |
| Nothing stays after a tag | Yes, also when the tag comes 1.8 seconds after the ball was used |
| Berries and powerups do not hide an obstacle | Better than in Phase 12. In the better of two views every obstacle shows at least 73%, up from 56%. See [below](#what-pickups-cover) |
| Cost of a frame | Up to three more draws in a slide: the water, the drops and the ball. The water covers at most 2.2% of the screen and the drops 0.9%. Nothing covers the whole screen |
| Garbage | 2,743 bytes a frame with pickups and 2,653 without, measured in Unity on this Mac |
| [Unity checks](../PHASES.md#unity-checks) | The coordinating session ran both full sets. PlayMode on `37236e6`, the last change to the game: 354 of 354 pass, and the 8 that only run when asked for pass too. The 14 recordings were left out, because they save pictures and test nothing. Before that all 346 passed on `ce28f52` and all 351 on `ef36e69`. EditMode on `ce28f52`: 326 of 327 pass, and the one that failed was `ShaderListTests`. With the new shader list, on `78585b8`, all 327 pass |
| Shaders | `Ottie Run/Grove Water` is new and `Ottie Run/Grove Pickup` has changed. Both are in the [list from the iPhone](#the-shader-list), recorded again after this phase (78585b8), and so is `Ottie Run/Grove Glint` from Phase 12. `ShaderListTests` passes with it |
| iPhone timings within Phase 12 | **Not quite.** Phase 12 was not measured on its own, so this is against Phase 11. In ten minutes 7 of 35,987 frames were late, and the longest took 33 ms. Phase 11 had none. Nothing froze, and the graphics chip is about as busy as then. See [below](#ten-minutes-with-slides) |
| Din can say what each pickup does after seeing it once | Din approved the phase, but did not say what each pickup does in their own words |

### What pickups cover

The same six whole runs and the same test as in [Phase 12](phase-12.md#what-berries-cover), 10,510 views of 5,255 obstacles. The limits are tighter now, so it cannot get worse again without a test failing.

| | Phase 12 | Now | Limit before | Limit now |
| --- | --- | --- | --- | --- |
| Least in the better view of an obstacle | 56% | 73% | 50% | 65% |
| Obstacles with less than 75% in their better view | 6 | 2 | 12 | 5 |
| Views with less than 75% | 99 | 61 | 130 | 80 |
| Views with less than 50% | 3 | 1 | 5 | 3 |
| Least in a single view | 33% | 49% | 25% | 40% |

The likely reason is that yarn and dewdrops bring no swarm of flying berries, and before this phase every powerup was a jar. He slides for only about 4% of the time in these runs, so a test of its own measures how much the water covers.

## What the reviews found

The coordinating session read the rules, and independent reviewers read the rules, the drawing, the sound and the tests. Nobody found a fault in the rules. Everything they did find is fixed, and the tests that were missing exist now:

- **The ball blinked out for a tenth of a second** at the hit, at almost every save where Luna was far behind. The film with Luna close did not show it.
- **At the blunt end of a big log** the water, the splash and the ball ran on ahead while he was held up. They wait with him now.
- **Beside a big log** the ball jumped up a meter. It stays at his height.
- **Luna jumped into big logs and ran through trunks** while she played with the ball. The first fix only looked at the ball. In about one play in twenty she still went through a trunk, when he had crossed to the other side of the trail since the hit. She now stays on his path when anything stands between it and her place.
- **The ball went through his head** on its way to his back and looked like a cap. It swings around his side now.
- **His tail came through the ball** when he ducked under a branch. It slips beside his hip there, as in the belly slide.
- **The ball jumped when he ducked.** A hit in a duck threw it from his back while it was at his hip, half a meter in one frame, and a ball he took in a duck appeared at his hip at once. The pilot never ducks there, but a player does. It comes to his hip and leaves from there now, and a test ducks by hand to check it.
- **The tune got quiet after the yarn** as if a flourish was coming, and he scratched at bark while sliding up a log.
- **The slide did not look like its picture.** He sat up with his tail over his back, the water was wide and milky, and the drops were angular. All three were built again.
- **Tests that could not fail.** Seven ways to break the drawing and the sound went unnoticed. A later review found three fixes without a test of their own: the tune after the yarn, the scratching on bark and the trunk. All of these were then broken on purpose, one after the other or together, and a test fails for each now. The same was done with 13 faults in the rules.
- **The film had the wrong sound.** The sound of its first part ran under all seven. It is joined again, and each part was compared with its own recording.

### Known and left as it is

- **A hop into the slide.** If he takes a dewdrop in the middle of a duck, he hops up about 30 cm before he lies down. It takes about five frames and a badly timed duck.
- **Water across a gap.** When he changes lanes between two big logs in a slide, the water spans the gap like a ribbon for about 0.3 seconds.

## For Din to judge

Each has a value in the game now, which is what I recommend.

1. **What does each pickup do?** Watch the film once and say it in your own words, before reading the table above. This is a finish check that no test can answer.
2. **The ball on his back.** Small and pink. No approved picture shows how he carries it.
3. **Luna and the yarn.** She runs along and bats it for 1.5 seconds. In the picture she stops.
4. **The speed of the slide.** 1.25 times. More looks wilder and leaves less time to steer.
5. **The end of the slide.** Thinner water, a smaller splash and a softer sound. There is no sign or timer.
6. **Berries in a slide.** All in his lane come to him. Otherwise he would miss every arc, because he cannot jump.
7. **The first three powerups** are a jar, a yarn and a dewdrop, so each is met alone once.
8. **Where a dewdrop may lie.** Never where the slide would take over 6 seconds, or take the first boulder or the first big log away from a new player.
9. **Luna close when a slide begins.** Her 6 seconds go on, so a slide often shakes her off.
10. **How close is the slide to its picture?** There are [four differences](../../Art/Review/Powerups/Slide-and-picture.jpg): his arms, the glitter, the splash and the missing leaves. I would leave all four until you have seen it in motion. Then the arms first, because they need no more from the graphics chip. More drops and leaves do.
11. **The sounds.** Seven new ones, made without Codex by a [script](../../Art/Tools/build_pickup_sounds.py). The dewdrop and the running water are notes and noise only, and the others mix those with clips you know. Nobody has listened to them, only measured them.
12. **No vibration** when he knocks something aside. One thud would feel like a hit.

## On the iPhone

**The first three steps are done.** The coordinating session did them on Din's iPhone 17 Pro with iOS 27.2.1 on 25 December 2026. They cover Phases 12 and 13 and replace the first three in [Phase 12](phase-12.md#on-the-iphone). They used a test app beside the game, with Low Power Mode off.

| Step | Result |
| --- | --- |
| [Shader list](#the-shader-list), one recording for both phases | Done. Every shader of the game is in it |
| [Fresh installs](#fresh-installs) with the whole first run | Done. No freeze at a first jar, yarn or slide, and one slow frame that is not explained |
| [Ten minutes](#ten-minutes-with-slides) with seven slides | Done. No freeze, but 7 late frames where Phase 11 had none |
| Install the game over the last build | Installed over the Phase 12 build at 14:23, and its saved file is still there. Nobody has reported whether the best distance and the best berry count still show |
| Din plays until each powerup came at least twice, with sound and vibration on. 10 to 15 minutes | Din approved the phase with the finished game on the phone. How often each powerup came was not written down |

The runs below were worked out with the game's own rules on the Mac, and on the phone they came out the same.

### The shader list

The recording check that is in the game can do all of it in one run, so no code has to change. Use a build from `OttieRun.IosBuild.Recorder` and these settings:

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_PILOT":"130","OTTIE_SEED":"1297","OTTIE_WAIT":"8","OTTIE_TRIPS":"4 12 20 26 35 43 53 54 55 56","OTTIE_STATES":"1"}' --device "$PHONE" com.dind.ottierun.fresh
```

The run ends by itself with a tag. With loading, the opening and the result sign it takes about two minutes. Do not stop it early, because the list is only saved at the end.

| Second of the run | What it shows |
| --- | --- |
| 27 to 35 | The jar and its fireflies |
| 43 | He runs on top of a big log |
| 55 | The yarn, then the ball on his back |
| 71 | The yarn takes a hit, and Luna plays with it |
| 85 to 90 | A slide with its water. A branch and a log fly aside |
| 101 | The tag, at 976 m |

He also runs into a trunk, a log, a branch, a boulder, a ramp and the blunt end of a big log. `PILOT DONE` should say 976 m and 8 hits. If it says anything else, the run was a different one and the list may lack something.

**Done on 25 December 2026** by the coordinating session, with Low Power Mode off. The run was the one above: 976 m, 8 hits and a tag after 101.4 seconds. The list has 46 entries instead of 43. Grove Glint, Grove Pickup and Grove Water are new and nothing is gone.

Copy `iPhone.graphicsstate` from the phone into `Game/Assets/Settings`, [as in Phase 6](phase-6.md#rebuild-it).

### Fresh installs

They play another seed than the list was recorded on. So a shader that the list lacks can show up as a late frame. This run has all the same things in it and ends in a tag after 103 seconds, at 994 m. Each install takes about two and a half minutes to play.

```sh
'{"OTTIE_FIRST":"1","OTTIE_SEED":"1347","OTTIE_TRIPS":"3 9 18 27 37 44 56 57 58 59"}'
```

The jar comes at 27 seconds, the yarn at 54, the hit it takes at 56 and the slide at 89 to 93.

**Done on 25 December 2026** by the coordinating session, with Low Power Mode off:

| Install | Loaded after | Longest frame in the run | Late frames in the run | Where |
| --- | --- | --- | --- | --- |
| 1 | 5.91 s | 29.1 ms | 1 | 28.9 s, 243 m, two seconds after the jar |
| 2 | 5.53 s | 24.0 ms | 0 | 98.7 s, 944 m |
| 3 | 5.57 s | 28.5 ms | 2 | 72.9 s, 659 m, and 89.0 s, 828 m, just into the slide |
| 5 | 5.51 s | 29.1 ms | 2 | 29.7 s, 250 m, and 62.0 s, 550 m |
| 6 | 5.55 s | 18.1 ms | 0 | |

Installs 5 and 6 were added at Din's wish. Install 4 lost its connection to the Mac before it had a result, so it does not count. In all runs whose connection is known the phone was on Wi-Fi and not on the cable, and its log went to the Mac that way while it played.

Nothing froze at a first jar, yarn or slide. No late frame came at the same place twice, so nothing points to a shader that the list lacks. In each install 95% of the frames took 17.05 ms or less. The heat went from Nominal to Fair. Loading took 5.5 to 5.9 seconds, against 5.3 to 5.5 in Phase 11.

**One frame of 65 ms is not explained.** It came in install 2, 4.5 seconds into the short second run after the result, at 36 m. The four other installs, the three of Phase 11 and the ten minutes had no frame like it. Install 5 had one late frame of 29.6 ms in its second run, at 10 m. The five installs here play exactly the same first meters, and so does the first run of each, so it is not something that the game always does at that place. Din may have touched the phone around then and is not sure. Nothing in the game's own code is due at that moment either:

- No row, berry, swipe or vibration comes within 0.4 seconds of it, only his footsteps. The last stretch of trail was laid out 1.7 seconds before.
- The best is not saved in this check. The run log is written about once a second, but not in that frame.
- All sounds are loaded before the first run.
- Clearing up memory is spread over many frames, and the scripts held under 10 MB in the ten minutes.

So the phone doing something else for a moment is more likely, as in Phase 10, but that is not proven. If it comes again, a recording with Instruments would show who held up the frame.

### Ten minutes with slides

Seed 4 of the earlier phases has only four slides now, and none in the last three minutes, when the game is fastest. Seed 3 has seven, 33 seconds in all, with a mistake on every eighth row:

```sh
trips=$(seq -s ' ' 4 8 399 | sed 's/ $//')
"{\"OTTIE_PILOT\":\"600\",\"OTTIE_SEED\":\"3\",\"OTTIE_WAIT\":\"5\",\"OTTIE_TRIPS\":\"$trips\"}"
```

It should last the whole time, with 7,249 m and 47 hits. The slides begin after 89, 147, 205, 295, 452, 506 and 592 seconds.

**Done on 25 December 2026** by the coordinating session, on the code of `37236e6` with the new shader list. It went as worked out: 7,249 m and 47 hits, 600.0 seconds played in 600.0.

| Minute | Slide | 95% of frames within | Longest frame | Late frames | Graphics chip, average | Graphics chip, 95% within |
| --- | --- | --- | --- | --- | --- | --- |
| Opening | | 17.14 ms | 17.78 ms | 0 | 9.58 ms | 9.77 ms |
| 1 | No | 17.20 ms | 29.40 ms | 1 | 13.34 ms | 16.28 ms |
| 2 | Yes | 17.15 ms | 33.15 ms | 3 | 14.98 ms | 16.60 ms |
| 3 | Yes | 17.14 ms | 18.40 ms | 0 | 14.62 ms | 16.31 ms |
| 4 | Yes | 17.07 ms | 28.69 ms | 1 | 14.98 ms | 16.16 ms |
| 5 | Yes | 17.08 ms | 28.50 ms | 1 | 14.76 ms | 16.23 ms |
| 6 | No | 17.12 ms | 18.06 ms | 0 | 14.71 ms | 16.17 ms |
| 7 | No | 17.05 ms | 18.41 ms | 0 | 14.93 ms | 16.08 ms |
| 8 | Yes | 17.15 ms | 18.48 ms | 0 | 14.51 ms | 16.14 ms |
| 9 | Yes | 17.05 ms | 18.25 ms | 0 | 15.02 ms | 16.16 ms |
| 10 | Yes | 17.12 ms | 28.79 ms | 1 | 14.74 ms | 16.14 ms |

**A little less even than Phase 11, and no freeze.** 7 of 35,987 frames were late, and the longest took 33.15 ms. Phase 11 had no late frame, and its longest took 21.3 ms.

- **Slides.** The minutes with a slide are no less even than those without, apart from minute 2. The chip times say little about what a slide costs, because at 60 frames a second the phone [slows its graphics chip](film-look.md#ten-minutes) until the work just fits. Two minutes at 120 frames a second in a build from `OttieRun.IosBuild.Timing` would show it. That is not done.
- **When the late frames come.** The check gives the place of the longest frame in each minute only. Together with the installs, 11 late frames have a known place. Five of them come 0.3 to 0.7 seconds after a hit or the start of a slide, although only about 3% of a run falls that soon after one. That fits what [Phase 6](phase-6.md) found: after a sudden jump in work the chip needs about a third of a second to speed up. It is not proven, and it does not explain the others.
- **Memory** is flat at 194 MB, against 141 MB in Phase 11. Most of the 53 MB more is probably the sound, which came after Phase 11. Its 63 files are unpacked when the game loads and take 42 MB as plain sound. The rest was not split up.
- **Heat** was Fair at the start and went no further. Low Power Mode was off, and the battery stood at 50% at both ends.

If it gets too tight one day, the drops go first (`Wing` in [SlideWater.cs](../../Game/Assets/Scripts/Game/SlideWater.cs)) and then the length of the water (`Behind`).

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. Most numbers here are printed by `PowerupTests`, `BellyTests`, `PowerupViewTests` and `PickupViewTests`.

The new movements are made in Blender from code. The character files are only read, and only the movements are written:

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_game.py -- motion
"$blender" --factory-startup -b --python-exit-code 1 -P Art/Tools/export_pickups_game.py
uv run Art/Tools/build_pickup_sounds.py
```

[luna_yarn.py](../../Art/Tools/luna_yarn.py) makes Luna's movement. This writes it into the game:

```sh
"$blender" --factory-startup -b Art/Characters/Luna.blend --python-exit-code 1 -P Art/Tools/export_luna_game.py -- motion
```

Open the project once after that, so Unity takes in the new files. After new sounds choose **Ottie Run > Rebuild Sound Book**.

The film. Each part is one run of this, with the values from the table:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/yarn
OTTIE_SOUND=1 OTTIE_STEP=2 OTTIE_SEED=204 OTTIE_FROM=53.5 OTTIE_TO=59.5 OTTIE_WRONG=26,28,45,46,47,83,140,141,170,171 OTTIE_OUT="$PWD/.work/yarn" "$editor" -batchmode -buildTarget iOS -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_a_stretch -logFile .work/yarn.log
uv run Art/Tools/sound_film.py .work/yarn .work/yarn.mp4
```

| Part | Seed | From | To | Wrong rows |
| --- | --- | --- | --- | --- |
| 1 | 204 | 53.5 | 59.5 | 26,28,45,46,47,83,140,141,170,171 |
| 2 | 405 | 59 | 64 | 30,46,47,102,141,142,224,300,301,302,303 |
| 3 | 381 | 197.5 | 203 | 120,121,122 |
| 4 | 46 | 83 | 90 | 29,46,47,54,55 |
| 5 | 204 | 81.5 | 89.3 | -1 |
| 6 | 405 | 235 | 242 | 30,46,47,102,141,142,224,300,301,302,303 |
| 7 | 49 | 90 | 97 | 48,49 |

The parts are then joined with `ffmpeg`.
